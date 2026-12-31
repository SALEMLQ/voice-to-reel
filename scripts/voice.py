# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "soundfile"]
# ///
"""Step 2. Join the kept takes and repair the sound.   uv run voice.py PROJECT

work/takes.json + work/raw.wav -> work/voice.wav (48 kHz mono, about -15 LUFS)
Isolation (Apple's on macOS, a plain denoiser elsewhere) -> tone balance -> even level -> limiter.
"""
import argparse, json, pathlib, platform, shutil, subprocess
import numpy as np, soundfile as sf
from scipy.signal import fftconvolve, firwin2

ap = argparse.ArgumentParser(); ap.add_argument("project")
ap.add_argument("--isolate", choices=["auto", "apple", "basic", "off"], default="auto")
ap.add_argument("--pause", type=float, default=.30, help="longest pause kept between two takes, seconds")
ap.add_argument("--tone", type=float, default=.95, help="0 = leave the tone alone, 1 = full correction")
ap.add_argument("--lift", type=float, default=15, help="most dB any band may be raised")
a = ap.parse_args(); here = pathlib.Path(__file__).parent; work = pathlib.Path(a.project).expanduser() / "work"


def ff(*x): subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, x)], check=True)


def meter(f):
    o = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[-1]
    return float(o.split("I:")[1].split()[0]), float(o.split("Peak:")[1].split()[0])


raw, sr = sf.read(work / "raw.wav"); lufs, peak = meter(work / "raw.wav"); print(f"recording: {lufs:.1f} LUFS, peak {peak:.1f} dBFS")
if peak > -.2: print("WARNING: the recording touches the ceiling and may be distorted; that cannot be repaired")
if lufs < -45: print("WARNING: very quiet recording: check that the right microphone was selected")
# a healthy level into the isolator, without clipping
ff("-i", work / "raw.wav", "-af", f"highpass=f=60,volume={min(-3-peak, -20-lufs):.2f}dB", "-c:a", "pcm_f32le", work / "in.wav")
x, _ = sf.read(work / "in.wav"); mode = a.isolate
if mode == "auto": mode = "apple" if platform.system() == "Darwin" and shutil.which("swiftc") else "basic"
if mode == "apple":
    try:
        exe = work / "isolate"
        if not exe.exists(): subprocess.run(["swiftc", "-O", "-suppress-warnings", str(here / "isolate.swift"), "-o", str(exe)], check=True)
        subprocess.run([str(exe), str(work / "in.wav"), str(work / "iso.wav"), "100"], check=True, stdout=subprocess.DEVNULL)
        ff("-i", work / "iso.wav", "-c:a", "pcm_f32le", work / "iso2.wav"); y, _ = sf.read(work / "iso2.wav")
        if len(y) < len(x) * .9 or not np.isfinite(y).all(): raise RuntimeError("the isolated file is incomplete")
        # the effect delays the sound: measure the delay on the loudest five seconds and take it out
        w = min(5 * sr, len(x)); e = np.convolve(x[::480] ** 2, np.ones(w // 480), "valid"); s = int(np.argmax(e)) * 480
        n = 2 ** 20; c = np.fft.irfft(np.fft.rfft(y[s:s+w], n) * np.conj(np.fft.rfft(x[s:s+w], n))); lag = int(np.argmax(c)); lag = lag if lag < n // 2 else lag - n
        if not 0 <= lag < sr // 4: raise RuntimeError(f"implausible delay {lag}")
        x = np.pad(y[lag:], (0, max(0, len(x) - len(y) + lag)))[:len(x)]
    except (subprocess.CalledProcessError, RuntimeError) as err: print("Apple isolation failed, using the plain denoiser:", err); mode = "basic"
if mode == "basic":
    ff("-i", work / "in.wav", "-af", "afftdn=nr=14:nf=-50:tn=1", "-c:a", "pcm_f32le", work / "iso.wav"); x, _ = sf.read(work / "iso.wav")
print("isolation:", mode)
if not np.isfinite(x).all() or np.sqrt((x ** 2).mean()) < 1e-4: raise SystemExit("ERROR: the voice came out empty; try --isolate basic, or off")

# --- join: takes stay in recorded order; pauses are kept but never longer than --pause (a take may set its own "pause" before it)
T = [t for t in json.load(open(work / "takes.json")) if t["keep"]]; F = int(.012 * sr); up = np.sin(np.linspace(0, np.pi / 2, F)); out = np.zeros(0); where = []
loud = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, "same")); limit = np.sqrt((x ** 2).mean()) * .35


def quiet(a, b, usual):
    """If another word sits in the pause a..b (a take trimmed inside speech), cut at the quietest point instead."""
    z = loud[int(a * sr):int(b * sr):48]; return a + int(np.argmin(z)) * 48 / sr if len(z) and z.max() > limit * 1.5 and int(np.argmin(z)) else usual


for i, t in enumerate(T):
    before = min(t.get("pause", a.pause), max(0, t["start"] - T[i-1]["end"])) if i else .12
    after = min(T[i+1].get("pause", a.pause), max(0, T[i+1]["start"] - t["end"])) if i + 1 < len(T) else 1.0
    s = max(0, t["start"] - before * (.4 if i else 1)); e = min(len(x) / sr, t["end"] + after * (.6 if i + 1 < len(T) else .5))
    s = quiet(s, t["start"], s); e = quiet(t["end"], e, e)
    q = x[int(s * sr):int(e * sr)].copy(); q[:F] *= up; q[-F:] *= up[::-1]
    if len(out): k = len(out) - F; out = np.concatenate([out, np.zeros(len(q) - F)]); out[k:k+len(q)] += q
    else: k = 0; out = q
    where.append([round(s, 3), round(e, 3), round(k / sr, 3)])
json.dump(where, open(work / "map.json", "w"))

# --- tone: move the long-term spectrum toward a clear, close voice
C = np.array([80,100,125,160,200,250,315,400,500,630,800,1000,1250,1600,2000,2500,3150,4000,5000,6300,8000,10000,12500,16000])
goal = np.array([-13,-9,-5,-3,-2,-1.5,-1.5,-1.5,-2,-4,-6,-7.5,-9,-10.5,-11.5,-12.5,-13.5,-15,-16.5,-17.5,-19,-21.5,-25,-31.])
fr = np.lib.stride_tricks.sliding_window_view(out, 4096)[::2048]; e = (fr ** 2).mean(1); P = (np.abs(np.fft.rfft(fr * np.hanning(4096), axis=1)) ** 2)[e > np.percentile(e, 50)].mean(0); f = np.fft.rfftfreq(4096, 1 / sr)
D = goal - np.array([10 * np.log10(P[(f >= c / 1.122) & (f < c * 1.122)].sum() + 1e-20) for c in C]); D -= D[4:14].mean()
D = np.clip(np.convolve(np.pad(D, 1, "edge"), [.25, .5, .25], "valid") * a.tone, -8, a.lift); D[C < 100] = np.minimum(D[C < 100], 0); D[-1] = min(D[-1], D[-2] - 4)
print("tone (dB):", " ".join(f"{c}:{d:+.0f}" for c, d in zip(C, D) if abs(d) >= 2) or "already balanced")
h = firwin2(4097, np.concatenate([[0, 40], C, [20000, sr / 2]]), 10 ** (np.concatenate([[-30, -20], D, [D[-1] - 10, -40]]) / 20), fs=sr); y = fftconvolve(out, h)[2048:2048+len(out)]

# --- level: every phrase equally loud, silence left alone
b = 2400; e = np.sqrt(np.convolve(y ** 2, np.ones(sr // 2) / (sr // 2), "same")[::b]); t = np.percentile(e, 60); w = np.hanning(15)[1:-1]
G = np.clip(np.where(e > t * .12, (t / np.maximum(e, 1e-9)) ** .6, 1.), .55, 1.9); G = np.convolve(np.pad(G, 6, "edge"), w / w.sum(), "valid")
y *= np.interp(np.arange(len(y)), np.arange(len(G)) * b, G); y *= .12 / np.sqrt((y ** 2).mean()); sf.write(work / "eq.wav", y, sr, subtype="FLOAT")
ff("-i", work / "eq.wav", "-af", "deesser=i=0.35:m=0.5:f=0.5,acompressor=threshold=-20dB:ratio=2.5:attack=10:release=140,aexciter=freq=6000:ceil=15000:amount=1:drive=4,acompressor=threshold=-12dB:ratio=3:attack=3:release=60", "-c:a", "pcm_f32le", work / "p.wav")
ff("-i", work / "p.wav", "-af", f"volume={-15-meter(work/'p.wav')[0]:.2f}dB,aresample=192000,alimiter=limit=0.76:attack=2:release=60:level=0,aresample=48000", "-ac", 1, "-c:a", "pcm_s24le", work / "voice.wav")
lufs, peak = meter(work / "voice.wav"); print(f"voice.wav: {len(out)/sr:.2f}s, {lufs:.1f} LUFS, peak {peak:.1f} dBFS")
# a cut that lands on sound usually clips a word: report it
v, _ = sf.read(work / "voice.wav"); ref = np.sqrt((v ** 2).mean())
for i in range(1, len(where)):
    k = int(where[i][2] * sr); r = np.sqrt((v[max(0, k-240):k+240] ** 2).mean())
    if r > ref * .35: print(f"CHECK join {i} at {k/sr:.2f}s: there is sound on the cut (raw {where[i-1][1]:.2f} -> {where[i][0]:.2f}); move start/end in takes.json")
