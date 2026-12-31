# Sound: recording and repair

## Recording advice to give
A hand's width from the mouth, a small soft room, phone on silent, one test sentence first. Say a spoiled line again from its beginning, after a short breath: the last take is used. Check that the external microphone is really the selected input, because a Mac often stays on the built-in one.

If asked to open a recorder, open it and stop there. The person presses record.

## Reading voice.py
| It prints | Meaning |
|---|---|
| recording below about -40 LUFS | too far away or the wrong microphone; repair works but hiss may show |
| peak 0 dBFS | distorted at the source; only recording again fixes it |
| tone lifts of +12 or more on the high bands | a dull recording; if the result is harsh, use `--tone .6` or `--lift 8` |
| CHECK join | a cut lands on sound: move `start` or `end` by 0.05 to 0.15 |

- Watery or robotic voice: `--isolate basic`, or `off` for a clean room.
- Rushed: `--pause .45`. Slow: `--pause .2`. One take can have its own `"pause"` in `takes.json`, for the pause before it.
- Compare with the person's earlier voice, not with a radio voice. If they say it sounds wrong, that is the answer, whatever the numbers say.

You cannot hear. Trust the transcript of the finished voice for missing words, the meters for level, and the person for how it sounds.

Final mix: about -14 LUFS, peaks under -1 dBFS, music about 16 dB under the voice.
