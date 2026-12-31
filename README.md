# voice-to-reel

A skill for [Claude Code](https://claude.com/claude-code): **you record your voice, it makes the reel.** No camera and no editing app.

![Stills from the demo reel](docs/preview.jpg)

It removes spoiled takes, repairs the sound, animates scenes that follow your words, adds transitions, sound effects and word-by-word captions, then checks the finished 1080x1920 video. Arabic (right to left) and English.

## بالعربي

**سجّل صوتك بس، والباقي على Claude:** يشيل الجمل اللي عدتها وياخذ آخر محاولة، ينظف الصوت، يصمم مشاهد متحركة تمشي مع كلامك، ويضيف الانتقالات والمؤثرات والكابشن والغلاف.

بعد التثبيت، افتح Claude Code واكتب:

> سجلت صوتي في ملف recording.m4a، سو لي منه ريلز

التسجيل والمونتاج كلها على جهازك، والملف الأصلي ما يتغير.

## Install

You need a Mac with [Google Chrome](https://www.google.com/chrome/), [uv](https://docs.astral.sh/uv/) and [ffmpeg](https://ffmpeg.org/).

```bash
git clone https://github.com/SALEMLQ/voice-to-reel ~/.claude/skills/voice-to-reel
```

Then open Claude Code and say: *I recorded my voice in recording.m4a, make a reel from it.*

The first run downloads a speech model of about 1.6 GB. Apple's voice isolation needs Xcode's command line tools (`xcode-select --install`); without them a simpler denoiser is used.

## How it works

| Step | Tool | Result |
|---|---|---|
| 1 | `scripts/listen.py` | transcript, with repeated takes found |
| 2 | `scripts/voice.py` | one clean, even voice track |
| 3 | `scripts/captions.py` | captions timed to each word |
| 4 | `reel.js`, written by Claude | the scenes, drawn with `engine/engine.js` |
| 5 | `scripts/render.py` | preview sheet, video and cover |
| 6 | `scripts/finish.py` | final mix and checks |

`scripts/capture.py` photographs a public web page, for showing a real headline or post in a scene.

Try it without recording anything (Mac, with the Arabic voice "Majed"): `sh examples/demo/run.sh`

## Limits

- Tested on an Apple silicon Mac only. Linux and Intel Macs have fallbacks in the code that have not been tried. Windows is not supported.
- Claude cannot hear the result: listen once before you post.
- It makes one reel in one style well. For editing camera footage, use an editing app.

## Licence

Code: MIT. Sounds and font: see [THIRD-PARTY.md](THIRD-PARTY.md).
