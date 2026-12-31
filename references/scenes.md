# The drawing kit

`reel.js` calls `REEL({...})` once. `CAPS` (from step 3) is already loaded, so `cue()` works at the top of the file. Every frame is drawn from the time alone: no timers, no `Math.random()`, no state kept between frames. Frames are rendered in parallel and out of order.

```js
const at = { but: cue('but wait') };
REEL({
  lang: 'ar',                         // language of the follow button: 'ar' or 'en'
  end: 42.6,                          // length of work/voice.wav, which voice.py prints
  handle: 'name', bio: 'one line',    // follow card; avatar: 'key of an image' replaces the character
  theme: { accent: '#4660bd' },       // bg0 bg1 text mute accent good bad card edge chip mark buddy
  images: { post: 'img/post.png' },   // files in the project folder
  music: 'music.mp3',                 // optional, needs the rights; lowered under the voice, looped if short
  musicOff: [[12.1, 13.4]],           // silence for a turn
  cover() { title('...', 480, 150, 9); },
  scenes: [
    { name: 'hook', at: 0, draw(t, s) { ... }, sfx: [[.5, 'pop', -12]] },
    { name: 'turn', at: at.but, in: 'zoom', draw(t, s) { ... }, sfx: [[said('price', .1), 'stamp', -9]] },
  ],
});
```

- `t` is seconds since the scene began to appear. `s(x)` is seconds since moment `x` of the whole reel, so `s(cue('price'))` starts something exactly on that word. Anything given a negative time is simply not drawn yet.
- `in`: `cut wipe dot strips slide zoom card`. Default `wipe`.
- `sfx`: `[time, name, dB, seconds to keep]`. A plain number counts from the scene's start; `said('words', offset, nth)` lands on speech.
- `cue('words', 2)` finds the second time those words are said. The words must match `captions.txt`.

Sounds: `whoosh swipe bubble shuffle deal impact subdrop riser tap drop pop chime success error stamp click softclick typing lock clunk knock`. A file `sfx/name.wav` or `.mp3` in the project adds or replaces one.

## Words
| Call | Does |
|---|---|
| `title('two\nlines', y, size, t, {hi:[word numbers], under, out, x, col, max})` | words rise one by one; `hi` counts from 0 across lines; shrinks to fit |
| `text(s, x, y, size, col, {align, weight})` | plain text |
| `pill(s, x, y, size, t, {bg, col, rot})` | label that pops in |
| `stamp(s, x, y, size, t, {col, rot})` | slams down |

Arabic and English mix correctly in one line. Never split a line into letters: that breaks Arabic joining.

## Things
| Call | Does |
|---|---|
| `buddy(x, y, r, t, mood, look)` | the character: `ok happy sad shock mad cool`; look -1 left to 1 right |
| `phone(x, y, w, t, (w,h)=>{})`, `laptop(...)` | device; draw inside its screen |
| `photo(key, x, y, w, t, {crop, rot, from, zoom, hl, rtl})` | real image; `hl: [[delay, [x,y,w,h], ...]]` in image pixels, as `capture.py` prints them |
| `bars([{label, value, col}], x, y, w, h, t, fmt)`, `chart(values, x, y, w, h, k)` | data |
| `counter(from, to, k)` | returns a running number for `text` |
| `mark(x, y, r, t, ok)`, `burst(x, y, t, col)`, `cursor([x,y], [x,y], t)`, `glass(x, y, r)` | check or cross, confetti, pointer, magnifier |
| `followCard(t, tap, {y})` | profile card whose button is pressed at `tap` |

## Building your own
`group(x, y, {t, from:'pop|up|down|left|right', rot, scale}, () => {...})` gives anything an entrance, with (0,0) at x,y. `box(x, y, w, h, r, fill)`, `path`, `line([[x,y],...], col, width)`, `dot(x, y, r, col)`, `shadow()` and `flat()` draw. `ease smooth pop shake mix clamp` shape time (0 to 1). `c` is the canvas context, `C` the colours, `NOW` the time in the reel.

Most memorable scenes are built this way from the subject itself. The kit is a start, not a limit. Put new helpers at the top of `reel.js`.

## When it fails
`render.py` stops on a script error, a missing image or a cue that is not in the captions, and names it. "Outside the safe area" is a warning: look at that moment. Text you slide in from the edge on purpose may trigger it.
