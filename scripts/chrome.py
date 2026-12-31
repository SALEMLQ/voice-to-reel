"""Drives a headless Chrome over a private pipe (no port, no extra packages)."""
import base64, json, os, pathlib, shutil, subprocess, sys, tempfile, time


def find():
    for p in [os.environ.get("CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
              "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", *map(shutil.which, ["google-chrome", "chromium", "chromium-browser"])]:
        if p and pathlib.Path(p).exists(): return p
    sys.exit("Chrome was not found. Install Google Chrome or set CHROME=/path/to/chrome")


class Chrome:
    def __init__(self, w=1080, h=1920, scale=1, files=True):
        r1, w1 = os.pipe(); r2, w2 = os.pipe(); self.dir = tempfile.mkdtemp(prefix="voice-to-reel-")

        def wire(): a, b = os.dup(r1), os.dup(w2); os.dup2(a, 3); os.dup2(b, 4)
        for f in (r1, w2): os.set_inheritable(f, True)
        self.p = subprocess.Popen([find(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--remote-debugging-pipe", "--force-color-profile=srgb", "--no-first-run",
                                   *(["--allow-file-access-from-files"] if files else []), "--user-data-dir=" + self.dir, "about:blank"], preexec_fn=wire, close_fds=False, stderr=subprocess.DEVNULL)
        os.close(r1); os.close(w2); self.w = w1; self.r = os.fdopen(r2, "rb", 0); self.buf = b""; self.n = 0; self.sid = None
        t = next(x for x in self("Target.getTargets")["targetInfos"] if x["type"] == "page")["targetId"]
        self.sid = self("Target.attachToTarget", targetId=t, flatten=True)["sessionId"]; self("Page.enable"); self.size(w, h, scale)

    def __call__(self, method, **params):
        self.n += 1; d = {"id": self.n, "method": method, "params": params}
        if self.sid: d["sessionId"] = self.sid
        x = json.dumps(d).encode() + b"\0"
        while x: x = x[os.write(self.w, x):]
        while True:
            while b"\0" not in self.buf:
                q = self.r.read(1 << 20)
                if not q: raise EOFError("Chrome closed")
                self.buf += q
            a, self.buf = self.buf.split(b"\0", 1); j = json.loads(a)
            if j.get("id") == self.n:
                if "error" in j: raise RuntimeError(j["error"])
                return j["result"]

    def size(self, w, h, scale=1): self("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=scale, mobile=False)

    def js(self, code):
        r = self("Runtime.evaluate", expression=code, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r: e = r["exceptionDetails"]; raise RuntimeError((e.get("exception", {}).get("description") or e["text"])[:700])
        return r["result"].get("value")

    def go(self, url, wait=0.0):
        self("Page.navigate", url=url); end = time.time() + 30
        while time.time() < end:
            time.sleep(.05)
            if self.js("location.href!=='about:blank'&&document.readyState==='complete'"): break
        time.sleep(wait); self.js("document.fonts.ready.then(()=>1)")

    def shot(self, quality=None):
        k = {"format": "jpeg", "quality": quality} if quality else {"format": "png"}
        return base64.b64decode(self("Page.captureScreenshot", **k)["data"])

    def close(self):
        try: self("Browser.close")
        except Exception: pass
        try: self.p.wait(5)
        except subprocess.TimeoutExpired: self.p.kill()
        shutil.rmtree(self.dir, ignore_errors=True)
