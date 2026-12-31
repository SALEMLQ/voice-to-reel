# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "soundfile",
#   "mlx-whisper; sys_platform == 'darwin' and platform_machine == 'arm64'",
#   "faster-whisper; sys_platform != 'darwin' or platform_machine != 'arm64'"]
# ///
"""Step 1. Transcribe a recording on this computer and suggest which takes to keep.

uv run listen.py PROJECT RECORDING [--lang ar]   -> work/raw.wav, work/words.json, work/takes.json
uv run listen.py PROJECT --final [--lang ar]     -> work/final-words.json (words of the finished voice)
"""
import argparse, difflib, json, pathlib, platform, re, shutil, subprocess, sys
import numpy as np, soundfile as sf

ap = argparse.ArgumentParser()
ap.add_argument("project"); ap.add_argument("recording", nargs="?")
ap.add_argument("--lang", default=None, help="ar, en, ... (default: detect)")
ap.add_argument("--final", action="store_true")
ap.add_argument("--gap", type=float, default=.35, help="silence that separates two segments, seconds")
a = ap.parse_args()
work = pathlib.Path(a.project).expanduser() / "work"; work.mkdir(parents=True, exist_ok=True)


def ff(*x): subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, x)], check=True)


def transcribe(wav):
    ff("-i", wav, "-ac", 1, "-ar", 16000, work / "t16.wav"); f = str(work / "t16.wav")
    if platform.system() == "Darwin" and platform.machine() == "arm64":
        import mlx_whisper
        r = mlx_whisper.transcribe(f, path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language=a.lang,
                                   word_timestamps=True, condition_on_previous_text=False)
        return [[round(float(w["start"]), 2), round(float(w["end"]), 2), w["word"].strip()] for s in r["segments"] for w in s["words"]]
    from faster_whisper import WhisperModel
    segs, _ = WhisperModel("large-v3-turbo", compute_type="int8").transcribe(f, language=a.lang, word_timestamps=True, condition_on_previous_text=False)
    return [[round(w.start, 2), round(w.end, 2), w.word.strip()] for s in segs for w in s.words]


def speech(wav, gap):
    """Stretches of speech measured from the sound itself: Whisper's word times drift, energy does not."""
    x, sr = sf.read(wav); x = x if x.ndim == 1 else x.mean(1); h = sr // 100; n = len(x) // h; m = h * 3
    win = np.hanning(m); f = np.fft.rfftfreq(m, 1 / sr); band = (f > 120) & (f < 9000); X = np.pad(x, (0, m))
    db = np.array([10 * np.log10((np.abs(np.fft.rfft(X[i*h:i*h+m] * win))[band] ** 2).sum() / 1e6 + 1e-14) for i in range(n)])
    floor = np.percentile(db[db > -120], 6); on = np.convolve(db, np.ones(3) / 3, "same") > floor + 8
    runs, i = [], 0
    while i < n:
        j = i
        while j < n and on[j] == on[i]: j += 1
        if on[i] and j - i >= 5: runs.append([i / 100, j / 100])
        i = j
    out = []
    for s, e in runs:
        if out and s - out[-1][1] < gap: out[-1][1] = e
        else: out.append([s, e])
    return out


def norm(t):
    t = re.sub(r"[\u064b-\u0652\u0640]", "", t.lower())
    return re.sub(r"[^\w\s]", "", t.translate(str.maketrans("أإآىة", "ااايه"))).split()


def same_line(p, q):
    """Is p an earlier attempt at q? Compare p with the opening of q, because a failed take often stops early."""
    p, q = norm(p), norm(q)
    if len(p) < 2 or len(q) < 2: return 0.0
    k = len(p); return max(difflib.SequenceMatcher(None, " ".join(p), " ".join(q[:n])).ratio() for n in {max(2, k - 1), k, k + 1, k + 2})


if a.final:
    W = transcribe(work / "voice.wav"); json.dump(W, open(work / "final-words.json", "w"), ensure_ascii=False)
    print(len(W), "words\n" + " ".join(f"{s:.2f}:{t}" for s, _, t in W)); sys.exit()
if not a.recording: ap.error("give the recording")
src = pathlib.Path(a.recording).expanduser(); keep = work / ("raw" + src.suffix.lower())
if src.resolve() != keep.resolve(): keep.unlink(missing_ok=True); shutil.copyfile(src, keep)          # the original is never touched
if keep.suffix != ".wav": ff("-i", keep, "-vn", "-ac", 1, "-ar", 48000, "-c:a", "pcm_f32le", work / "raw.wav")
else: ff("-i", keep, "-ac", 1, "-ar", 48000, "-c:a", "pcm_f32le", work / "raw48.wav"); (work / "raw48.wav").replace(work / "raw.wav")
W = transcribe(work / "raw.wav"); json.dump(W, open(work / "words.json", "w"), ensure_ascii=False)
seg = speech(work / "raw.wav", a.gap); words = [[] for _ in seg]
for w in W:                                   # each word belongs to the stretch it overlaps most, or else the nearest
    over = [min(w[1], e) - max(w[0], s) for s, e in seg]; words[int(np.argmax(over))].append(w[2])
raw, sr = sf.read(work / "raw.wav"); T = []
for (s, e), ws in zip(seg, words):
    why = ""
    if len(ws) < 1.9 * (e - s) and e - s > .6:  # Whisper skips repeated lines: hear this stretch again on its own
        sf.write(work / "one.wav", np.pad(raw[int(max(0, s-.15)*sr):int((e+.15)*sr)], sr // 2), sr); again = [w[2] for w in transcribe(work / "one.wav")]
        if len(again) > len(ws): ws = again
    T.append({"start": s, "end": e, "text": " ".join(ws), "keep": True, "why": why})
for i, t in enumerate(T):
    if not t["text"]: t["keep"] = False; t["why"] = "no words heard (a breath, a click, or a word Whisper missed: check before dropping)"; continue
    for j in range(i + 1, min(i + 9, len(T))):
        if T[j]["text"] and same_line(t["text"], T[j]["text"]) > .72:
            t["keep"] = False; t["why"] = f"said again at {T[j]['start']:.2f}"; break
for i, t in enumerate(T):                     # a good line that ends in the first words of the next one: a restart inside the take
    nx = next((q for q in T[i+1:] if q["keep"]), None)
    if t["keep"] and nx:
        p, q = norm(t["text"]), norm(nx["text"])
        if any(len(p) > k + 1 and difflib.SequenceMatcher(None, " ".join(p[-k:]), " ".join(q[:k])).ratio() > .75 for k in (2, 3)): t["why"] = "LOOK: its last words are the opening of the next take; move end before them"
json.dump(T, open(work / "takes.json", "w"), ensure_ascii=False, indent=1)
for i, t in enumerate(T): print(f"{i:3d} {'KEEP' if t['keep'] else ' -- '} {t['start']:7.2f}-{t['end']:7.2f}  {t['text']}" + (f"   [{t['why']}]" if t["why"] else ""))
print(f"\nkept {sum(t['end']-t['start'] for t in T if t['keep']):.1f}s of {T[-1]['end'] if T else 0:.1f}s. This is a suggestion: read it, then edit keep/start/end in {work/'takes.json'}")
