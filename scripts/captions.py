"""Step 3. Time the captions.   python3 captions.py PROJECT

captions.txt (what is really said, spelled right, one caption per line) + work/final-words.json -> caps.js
Whisper gives the times; the text is yours. Words that Whisper misheard get their time from their neighbours.
"""
import difflib, json, pathlib, re, sys

P = pathlib.Path(sys.argv[1]).expanduser(); W = json.load(open(P / "work/final-words.json"))
lines = [l.split() for l in (P / "captions.txt").read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("//")]


def norm(t):
    t = re.sub(r"[\u064b-\u0652\u0640]", "", t.lower()).translate(str.maketrans("أإآىة", "ااايه"))
    return re.sub(r"[^\w%]", "", t)


mine = [(i, w) for i, l in enumerate(lines) for w in l]; A = [norm(w) for _, w in mine]; B = [norm(w[2]) for w in W]; n, m = len(A), len(B)
# align the two word lists; two words match better the more letters they share
sim = lambda p, q: 1.0 if p == q else difflib.SequenceMatcher(None, p, q).ratio()
S = [[0.0] * (m + 1) for _ in range(n + 1)]
for i in range(1, n + 1): S[i][0] = -.4 * i
for j in range(1, m + 1): S[0][j] = -.4 * j
for i in range(1, n + 1):
    for j in range(1, m + 1): S[i][j] = max(S[i-1][j-1] + 2 * sim(A[i-1], B[j-1]) - .8, S[i-1][j] - .4, S[i][j-1] - .4)
at = [None] * n; i, j = n, m; heard = set()
while i and j:
    q = sim(A[i-1], B[j-1])
    if abs(S[i][j] - (S[i-1][j-1] + 2 * q - .8)) < 1e-9:
        if q >= .5: at[i-1] = [W[j-1][0], W[j-1][1]]; heard.add(j-1)
        i -= 1; j -= 1
    elif abs(S[i][j] - (S[i-1][j] - .4)) < 1e-9: i -= 1
    else: j -= 1
miss = [k for k in range(n) if at[k] is None]; k = 0
if len(miss) > n * .4: sys.exit(f"ERROR: {len(miss)} of {n} words were not heard in the voice. Is captions.txt for this recording, and does work/voice.wav sound right?")
while k < n:                                   # share the free time between neighbours, by word length
    if at[k]: k += 1; continue
    e = k
    while e < n and at[e] is None: e += 1
    t0 = at[k-1][1] if k else W[0][0]; t1 = at[e][0] if e < n else W[-1][1]
    if t1 - t0 < .12 * (e - k):                # no room: borrow from the word before
        if k: t0 = (at[k-1][0] + at[k-1][1]) / 2; at[k-1][1] = t0
        t1 = max(t1, t0 + .05 * (e - k))
    L = [len(A[z]) + 1 for z in range(k, e)]; u = t0
    for z in range(k, e): d = (t1 - t0) * L[z-k] / sum(L); at[z] = [u, u + d]; u += d
    k = e
for k in range(1, n): at[k][0] = max(at[k][0], at[k-1][0] + .02); at[k][1] = max(at[k][1], at[k][0] + .05)
C, k = [], 0
for l in lines:
    q = at[k:k+len(l)]; C.append({"a": round(q[0][0], 2), "b": round(q[-1][1], 2), "w": [[round(t[0], 2), w] for t, w in zip(q, l)]}); k += len(l)
(P / "caps.js").write_text("const CAPS = " + json.dumps(C, ensure_ascii=False, indent=0) + ";\n", encoding="utf-8")
for c in C: print(f"{c['a']:6.2f}-{c['b']:6.2f}  {' '.join(w for _, w in c['w'])}")
print(f"\n{len(C)} captions, {n} words, {len(miss)} timed from their neighbours:", " ".join(mine[z][1] for z in miss) or "none")
x = [W[j][2] for j in range(m) if j not in heard]
if x: print("heard by Whisper but not in captions.txt (missing words or mishearings):", " ".join(x))
for c in C:
    if len(c["w"]) > 5: print("long caption, split it:", " ".join(w for _, w in c["w"]))
