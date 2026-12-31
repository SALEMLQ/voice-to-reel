"""Step 4. Draw the reel.
python3 render.py PROJECT --sheet [t1,t2,...]   stills on one image: work/sheet.jpg (default: 24, evenly spread)
python3 render.py PROJECT --at 12.4 out.jpg     one full-size frame
python3 render.py PROJECT --cover out.jpg       the cover
python3 render.py PROJECT                       every frame: work/video.mp4 + work/plan.json
"""
import argparse, json, os, pathlib, subprocess, sys, tempfile
from urllib.parse import quote
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from chrome import Chrome

ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--sheet", nargs="?", const="auto"); ap.add_argument("--at", nargs=2); ap.add_argument("--cover")
ap.add_argument("--fps", type=int, default=30); ap.add_argument("--part", nargs=4, help=argparse.SUPPRESS); a = ap.parse_args()
P = pathlib.Path(a.project).expanduser().resolve(); work = P / "work"; page = pathlib.Path(__file__).resolve().parent.parent / "engine/page.html"


def start():
    c = Chrome(); c.go(page.as_uri() + "?" + quote(str(P))); return c, c.js("setup()")


def check(plan):
    for w in plan["warnings"]: print("warning:", w)
    if plan["errors"]: print("\n".join("ERROR: " + e for e in dict.fromkeys(plan["errors"]))); sys.exit(1)
    if not plan["end"]: sys.exit("ERROR: reel.js needs end: the length of work/voice.wav in seconds")


def stills(c, times, out):
    for i, t in enumerate(times): c.js(f"frame({t})"); (out / f"{i:03d}.jpg").write_bytes(c.shot(90))


if a.part:
    s, e, k, d = int(a.part[0]), int(a.part[1]), int(a.part[2]), pathlib.Path(a.part[3]); c, _ = start()
    f = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(a.fps), "-i", "-", "-vf", "scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                          "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709", "-r", str(a.fps), str(d / f"p{k:02d}.mp4")], stdin=subprocess.PIPE)
    for i in range(s, e): c.js(f"frame({i / a.fps})"); f.stdin.write(c.shot(96))
    f.stdin.close(); r = f.wait(); q = c.js("report()"); c.close(); (d / f"p{k:02d}.json").write_text(json.dumps([q["errors"], q["warnings"]])); sys.exit(r)

work.mkdir(exist_ok=True); c, plan = start()
try:
    check(plan)
    if a.cover: q = c.js("cover()"); check(q); pathlib.Path(a.cover).write_bytes(c.shot(95)); print(a.cover)
    elif a.at: c.js(f"frame({float(a.at[0])})"); check(c.js("report()")); pathlib.Path(a.at[1]).write_bytes(c.shot(95)); print(a.at[1])
    elif a.sheet:
        n = 24; ts = [plan["end"] * (i + .5) / n for i in range(n)] if a.sheet == "auto" else [float(x) for x in a.sheet.split(",")]
        with tempfile.TemporaryDirectory() as d:
            stills(c, ts, pathlib.Path(d)); col = min(8, len(ts)); row = -(-len(ts) // col)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "1", "-i", d + "/%03d.jpg", "-vf", f"scale=270:-1,tile={col}x{row}:padding=6:color=white", "-frames:v", "1", "-q:v", "3", str(work / "sheet.jpg")], check=True)
        check(c.js("report()")); print(work / "sheet.jpg", " ".join(f"{t:.1f}" for t in ts))
finally: c.close()
if not (a.cover or a.at or a.sheet):
    N = round(plan["end"] * a.fps); k = max(2, min(8, (os.cpu_count() or 4) - 2))
    with tempfile.TemporaryDirectory() as d:
        ps = [subprocess.Popen([sys.executable, __file__, str(P), "--fps", str(a.fps), "--part", str(N * i // k), str(N * (i + 1) // k), str(i), d]) for i in range(k)]; codes = [p.wait() for p in ps]
        if any(codes): sys.exit(f"ERROR: a part failed {codes}")
        for i in range(k): e, w = json.loads(pathlib.Path(d, f"p{i:02d}.json").read_text()); plan["errors"] += e; plan["warnings"] += w
        plan["warnings"] = sorted(set(plan["warnings"])); check(plan)
        pathlib.Path(d, "l.txt").write_text("".join(f"file 'p{i:02d}.mp4'\n" for i in range(k)))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", d + "/l.txt", "-c", "copy", str(work / "video.mp4")], check=True)
    print(work / "video.mp4", N, "frames")
(work / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1))
