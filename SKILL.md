---
name: voice-to-reel
description: Turns a voice recording alone, with no camera footage, into a finished vertical reel (1080x1920) with retakes removed, the sound repaired, animated scenes, transitions, sound effects, word-by-word captions and a cover. Use it whenever someone has recorded or is about to record their voice and wants a Reel, Short or TikTok from it, says "I recorded, now edit it", wants a faceless or voice-only video, wants motion graphics on narration, or asks to clean up and cut a voice take for a video. Works in Arabic (right to left) and English. يحوّل تسجيل صوت فقط إلى ريل كامل بمونتاج وموشن جرافيك وانتقالات ومؤثرات وكابشن. استخدمها عند «سجلت»، «منتج الصوت»، «سو لي ريلز من صوتي»، «فيديو بدون وجه».
---

# Voice to reel

The person records their voice. You do everything else: choose the takes, repair the sound, design scenes that follow the words, animate, add sound, check and deliver. Reply in the person's language and dialect.

Everything runs on their computer. The original recording is copied, never changed.

## Before the first run

Needs `uv`, `ffmpeg` and Google Chrome (`which uv ffmpeg`). `uv` fetches the Python packages by itself. The first transcription downloads a speech model of about 1.6 GB: say so and get a yes first if it is not there yet. Full sound repair needs a Mac with Xcode's command line tools; elsewhere a simpler denoiser is used.

Below, `$S` is this skill's `scripts` folder and `$P` a new folder for this reel, for example `~/Movies/reels/<topic>`.

## The six steps

**1. Listen.** `uv run $S/listen.py $P recording.m4a --lang ar`

This prints each stretch of speech, marked KEEP or dropped with a reason. People repeat a line until it comes out right, so the **last** good take is normally the one. Read the list as an editor: does the kept text read as one complete talk, with nothing missing and nothing twice? Then correct `keep`, `start` and `end` in `$P/work/takes.json`. A line marked LOOK holds a restart inside it: move its `end` to just before the restart.

Keep the takes in the order they were spoken. A reel stitched from sentences picked here and there sounds chopped, and viewers hear it at once.

**2. Repair the voice.** `uv run $S/voice.py $P`, then `uv run $S/listen.py $P --final --lang ar`

Read the final words against the takes you kept. If a word is missing, or a CHECK line reports sound on a cut, adjust `takes.json` and run again. `references/sound.md` covers bad microphones and unnatural results.

**3. Captions.** Write `$P/captions.txt`: what was really said, spelled properly in the speaker's own dialect, one caption per line, 2 to 4 words each. Then `python3 $S/captions.py $P`. It takes the times from the voice, and names any word you missed or that it could not hear.

**4. Design, then write `$P/reel.js`.** Read `references/direction.md` before planning, and `references/scenes.md` for the drawing kit. `examples/demo/reel.js` is a complete reel to learn from. Plan a scene for every idea, 3 to 7 seconds each, with cues taken from words (`cue('...')`) so that pictures land with the voice.

If the reel states facts, names companies or reports news, check them first and show the real source: `python3 $S/capture.py URL $P/img/name.png --selector ... --mark "words"`. Never draw an invented post, quote, chart or screenshot as if it were real.

**5. Look before rendering.** `python3 $S/render.py $P --sheet`, open `$P/work/sheet.jpg`, and really look. Add `--sheet 1.2,4.5,9` for exact moments, and look at every scene at its fullest. Check for text covered by objects, anything on top of the captions, empty screens, words cut at the edge, and pictures that do not match the words at that moment. Fix, and look again until it is clean. This costs seconds and catches nearly everything.

**6. Render and finish.**

```bash
python3 $S/render.py $P
uv run $S/finish.py $P $P/reel.mp4
python3 $S/render.py $P --cover $P/cover.jpg
```

`finish.py` mixes the sound and checks size, length, loudness, black and frozen moments. Fix every PROBLEM it prints. Add `--small 10` when an upload has a size limit.

## Deliver

Give the video, the cover and a short post text: a hook, one or two plain sentences, a question, sources if there are any, and at most five hashtags. State what you checked. You cannot hear, so say that the measurements are fine and ask them to listen once.

Do not publish anything unless they ask for that post in particular. A yes to one post does not cover the next.

When they ask for a change, edit `reel.js` or `takes.json` and rerun only the steps after it. If they reject a style (colours, a character, a type of joke), remember it for their next reel.
