"""Photograph a public page for the reel: a headline, a post, a document.
python3 capture.py URL out.png [--selector "article h1"] [--mark "exact words" ...] [--width 700] [--wait 3]

Prints the pixel boxes of the marked words, ready for photo(..., {hl: [[delay, [x,y,w,h], ...]]}).
Open the image afterwards: consent banners, logins and layout changes are common, and only a real, legible source belongs in the reel.
"""
import argparse, json, pathlib, struct, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from chrome import Chrome
ap = argparse.ArgumentParser(); ap.add_argument("url"); ap.add_argument("out"); ap.add_argument("--selector"); ap.add_argument("--mark", action="append", default=[]); ap.add_argument("--width", type=int, default=700)
ap.add_argument("--height", type=int, default=1400); ap.add_argument("--wait", type=float, default=3); ap.add_argument("--scale", type=int, default=3); a = ap.parse_args()
if not a.url.startswith(("https://", "http://")): sys.exit("give a web address")
c = Chrome(a.width, a.height, a.scale, files=False)
try:
    c.go(a.url, a.wait)
    r = c.js("""(async (sel, marks) => { const e = sel ? document.querySelector(sel) : document.documentElement; if (!e) return null; if (sel) { e.style.scrollMarginTop = '12px'; e.scrollIntoView({block: 'start', behavior: 'instant'}); } await new Promise(z => setTimeout(z, 900));
      // floating bars and buttons would sit on top of the text
      for (const n of document.querySelectorAll('body *')) if (/fixed|sticky/.test(getComputedStyle(n).position) && !n.contains(e) && !e.contains(n)) n.style.setProperty('opacity', '0', 'important');
      await new Promise(z => setTimeout(z, 400));
      const b = sel ? e.getBoundingClientRect() : {x: 0, y: 0, width: innerWidth, height: innerHeight}, w = document.createTreeWalker(e, 4), nodes = []; let all = ''; while (w.nextNode()) { nodes.push([w.currentNode, all.length]); all += w.currentNode.data; }
      const spot = i => { let k = nodes.length - 1; while (k && nodes[k][1] > i) k--; return [nodes[k][0], i - nodes[k][1]]; };
      return {box: [b.x, b.y, b.width, b.height], marks: marks.map(m => { const i = all.indexOf(m); if (i < 0) return null; const g = document.createRange(), p = spot(i), q = spot(i + m.length - 1); g.setStart(...p); g.setEnd(q[0], q[1] + 1);
        const L = []; for (const z of g.getClientRects()) { const o = L.find(v => Math.abs(v[1] - z.y) < 4); if (o) { const x2 = Math.max(o[0] + o[2], z.right); o[0] = Math.min(o[0], z.x); o[2] = x2 - o[0]; } else L.push([z.x, z.y, z.width, z.height]); } return L.map(v => [v[0] - b.x, v[1] - b.y, v[2], v[3]]); })}; })(%s, %s)""" % (json.dumps(a.selector), json.dumps(a.mark)))
    if not r: sys.exit(f"nothing on the page matches {a.selector}")
    x, y, w, h = r["box"]; x, y = max(0, x), max(0, y); w = min(w, a.width - x); h = min(h, a.height - y); k = a.scale
    # crop the plain viewport picture: asking Chrome for a clipped region shifts the page by a few pixels
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "png", "-i", "-", "-vf", f"crop={round(w*k)}:{round(h*k)}:{round(x*k)}:{round(y*k)}:exact=1", "-frames:v", "1", "-update", "1", a.out], input=c.shot(), check=True)
    png = pathlib.Path(a.out).read_bytes()
    print(a.out, "x".join(map(str, struct.unpack(">II", png[16:24]))), "pixels")
    for m, L in zip(a.mark, r["marks"]): print(json.dumps(m, ensure_ascii=False), "->", json.dumps([[round(v * a.scale) for v in q] for q in L]) if L else "NOT FOUND on the page")
finally: c.close()
