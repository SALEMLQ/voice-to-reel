# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""Step 5. Mix voice + effects + optional music, join with the picture, and check the result.
uv run finish.py PROJECT OUT.mp4 [--small 10]    --small also writes OUT-small.mp4 under that many MB, for uploads with a limit
"""
import argparse, json, pathlib, subprocess, sys
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("out"); ap.add_argument("--small", type=float); ap.add_argument("--music-level", type=float, default=-30, help="dB under full scale, before ducking")
a = ap.parse_args(); P = pathlib.Path(a.project).expanduser().resolve(); work = P / "work"; plan = json.load(open(work / "plan.json")); SR = 48000; N = round(plan["end"] * SR); out = pathlib.Path(a.out).expanduser()
SFX = pathlib.Path(__file__).resolve().parent.parent / "engine/sfx"


def run(*x, **k): return subprocess.run(["ffmpeg", "-hide_banner", *map(str, x)], capture_output=True, check=True, **k)
def read(f, ch=2): return np.frombuffer(run("-v", "error", "-i", f, "-ar", SR, "-ac", ch, "-f", "f32le", "-").stdout, np.float32).reshape(-1, ch).astype(float)
def meter(f): o = run("-i", f, "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-").stderr.decode().split("Summary:")[-1]; return float(o.split("I:")[1].split()[0]), float(o.split("Peak:")[1].split()[0])


v = read(work / "voice.wav", 1)[:, 0]
if len(v) > N + SR // 5: print(f"WARNING: the voice is {len(v)/SR:.2f}s but reel.js ends at {plan['end']}s: the end of the voice is cut")
v = np.pad(v[:N], (0, max(0, N - len(v)))); fx = np.zeros((N, 2)); bank = {}
for t, name, db, cut in [(q + [None])[:4] for q in plan["sfx"]]:
    f = next((q for q in [P / "sfx" / f"{name}.wav", P / "sfx" / f"{name}.mp3", SFX / f"{name}.flac"] if q.exists()), None)
    if not f: sys.exit(f"ERROR: no sound called '{name}'. Built in: {', '.join(sorted(q.stem for q in SFX.glob('*.flac')))}")
    s = bank.setdefault(name, read(f))
    if cut: s = s[:int(cut * SR)].copy(); m = min(len(s), int(.12 * SR)); s[-m:] *= np.linspace(1, 0, m)[:, None]
    i = int(max(0, t) * SR); s = s[:max(0, N - i)]; fx[i:i+len(s)] += s * 10 ** ((db - 6) / 20)
mu = np.zeros((N, 2))
if plan.get("music"):
    m = read(P / plan["music"]); q = int(1.5 * SR); mu = m[:N].copy()
    while len(mu) < N and len(m) > 2 * q: u = np.linspace(0, np.pi / 2, q)[:, None]; mu[-q:] = mu[-q:] * np.cos(u) + m[:q] * np.sin(u); mu = np.concatenate([mu, m[q:]])[:N]   # loop with a crossfade
    mu = np.pad(mu, ((0, N - len(mu)), (0, 0))) * 10 ** (a.music_level / 20) / max(1e-6, np.sqrt((m ** 2).mean())); t = np.arange(N) / SR
    for s, e in plan.get("musicOff") or []: mu *= (1 - .9 * np.clip(np.minimum((t - s) / .12, (e - t) / .12), 0, 1))[:, None]
    en = np.sqrt(np.convolve(v ** 2, np.ones(2400) / 2400, "same")[::480]); g = np.ones(len(en)); y = 1.0
    for i, q in enumerate(np.where(en > .02, .62, 1.)): y += (q - y) * (.16 if q < y else .025); g[i] = y                            # quieter while the voice speaks
    mu *= np.interp(np.arange(N), np.arange(len(g)) * 480, g)[:, None]
x = v[:, None] + fx + mu; f = int(.12 * SR); x[-f:] *= np.linspace(1, 0, f)[:, None]
run("-v", "error", "-y", "-f", "f32le", "-ar", SR, "-ac", 2, "-i", "-", "-c:a", "pcm_f32le", work / "pre.wav", input=x.astype(np.float32).tobytes())
run("-v", "error", "-y", "-i", work / "pre.wav", "-af", f"volume={-14.2-meter(work/'pre.wav')[0]:.2f}dB,aresample=192000,alimiter=limit=0.82:attack=2:release=60:level=0,aresample=48000", "-c:a", "pcm_s24le", work / "mix.wav")
run("-v", "error", "-y", "-i", work / "video.mp4", "-i", work / "mix.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-t", plan["end"], out)

# --- checks on the finished file
bad = []; probe = lambda f: json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,nb_frames:format=duration,size", "-of", "json", str(f)], capture_output=True, text=True).stdout)
q = probe(out); vs = next(s for s in q["streams"] if s["codec_type"] == "video"); lufs, peak = meter(out)
print(f"{out}: {vs['width']}x{vs['height']}, {float(q['format']['duration']):.2f}s, {int(q['format']['size'])/1e6:.1f} MB, {lufs:.1f} LUFS, peak {peak:.1f} dBFS")
if (vs["width"], vs["height"]) != (1080, 1920): bad.append("size is not 1080x1920")
if abs(float(q["format"]["duration"]) - plan["end"]) > .1: bad.append("length differs from reel.js")
if not -15.5 < lufs < -13: bad.append("loudness is off -14 LUFS")
if peak > -1: bad.append("peak above -1 dBFS")
o = run("-i", out, "-vf", "scale=270:-2,blackdetect=d=0.1,freezedetect=n=0.0004:d=1.5", "-an", "-f", "null", "-").stderr.decode()
bad += [l.split("] ")[-1].strip() for l in o.splitlines() if "black_start" in l or "freeze_start" in l]
if a.small and out.stat().st_size <= a.small * 1e6: print(f"already under {a.small:g} MB, no small copy needed")
elif a.small:
    s = out.with_name(out.stem + "-small.mp4"); br = int(a.small * 1e6 * 8 * .94 / plan["end"] / 1000) - 132; log = str(work / "pass")
    if br < 600: bad.append(f"--small leaves only {br} kbit/s for the picture; expect visible damage")
    for n, tail in ((1, ["-an", "-f", "null", "/dev/null"]), (2, ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", s])): run("-v", "error", "-y", "-i", out, "-c:v", "libx264", "-preset", "medium", "-b:v", f"{br}k", "-maxrate", f"{br*3}k", "-bufsize", f"{br*5}k", "-pass", n, "-passlogfile", log, *tail)
    print(f"{s}: {s.stat().st_size/1e6:.1f} MB"); bad += ["the small copy is over the limit"] if s.stat().st_size > a.small * 1e6 else []
print("\n".join("PROBLEM: " + b for b in bad) or "checks: all passed"); sys.exit(bool(bad))
