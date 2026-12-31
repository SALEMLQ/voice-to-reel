'use strict';
/* voice-to-reel drawing engine: 1080x1920 canvas, every frame is a pure function of time.
   A project's reel.js calls REEL({...}); references/scenes.md documents everything here. */
const ERR = [], WARN = new Set();
addEventListener('error', e => ERR.push(e.message + ' @' + (e.filename || '').split('/').pop() + ':' + e.lineno));
const W = 1080, H = 1920, SAFE = { l: 50, r: 1030, t: 230, b: 1500 };
let c, NOW = 0, R = null;

/* ---- time and numbers ---- */
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = x => 1 - Math.pow(1 - clamp(x), 4);                       // fast start, soft landing
const smooth = x => { x = clamp(x); return x * x * (3 - 2 * x); };
const mix = (a, b, k) => a + (b - a) * k;
const pop = t => t <= 0 ? 0 : 1 - Math.exp(-t * 9) * Math.cos(t * 16);  // overshoots a little, then settles
const shake = (t, a = 18) => t < 0 || t > .5 ? [0, 0] : [Math.sin(t * 95) * a * (1 - t * 2), Math.cos(t * 78) * a * .7 * (1 - t * 2)];

/* ---- theme ---- */
const C = { bg0: '#f6f8fb', bg1: '#e3e9f2', text: '#1f2a44', mute: '#5b6784', accent: '#4660bd', good: '#2c7a58', bad: '#b5503a',
  card: '#fbfcfe', edge: '#c8d1e1', chip: '#d9e1f0', mark: '#ffe08a', buddy: '#e3a94b' };

/* ---- words ---- */
const RTL = /[\u0590-\u08FF]/, clean = s => s.replace(/[\u064b-\u0652\u0640]/g, '').replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/[^\p{L}\p{N}% ]/gu, '').toLowerCase();
/* time at which words are spoken: cue('two words') or cue('word', 2) for the second time it is said */
function cue(s, nth = 1) {
  const all = CAPS.flatMap(k => k.w), q = clean(s).split(' ').filter(Boolean);
  for (let i = 0; i <= all.length - q.length; i++) if (q.every((w, j) => clean(all[i + j][1]) === w) && !--nth) return all[i][0];
  ERR.push(`cue: "${s}" is not in the captions`); return 0;
}
/* for a scene's sfx list: a sound at the moment some words are spoken, plus an offset */
const said = (s, plus = 0, nth = 1) => ({ abs: cue(s, nth) + plus });
const font = (z, w = 700) => { c.font = `${w} ${z}px Reel`; c.letterSpacing = '0px'; };
const width = (s, z, w = 700) => { font(z, w); return c.measureText(s).width; };
function put(s, x, y, col) {           // one run of text; reports anything that leaves the screen's safe area
  c.direction = RTL.test(s) ? 'rtl' : 'ltr'; c.fillStyle = col;
  const w = c.measureText(s).width, l = c.textAlign === 'center' ? x - w / 2 : c.textAlign === 'right' ? x - w : x, m = c.getTransform();
  const a = m.transformPoint(new DOMPoint(l, y)), b = m.transformPoint(new DOMPoint(l + w, y));
  if (c.globalAlpha > .5 && !put.quiet && (Math.min(a.x, b.x) < 20 || Math.max(a.x, b.x) > W - 20 || a.y < 150 || a.y > 1640)) WARN.add(`${NOW.toFixed(1)}s "${s}" is outside the safe area`);
  c.fillText(s, x, y);
}
/* words of a line in screen order; runs of Latin words inside Arabic keep their own order */
function order(ws, rtl) {
  if (!rtl) return ws.map((_, i) => i);
  const o = []; for (let i = 0; i < ws.length;) { let j = i; while (j < ws.length && !RTL.test(ws[j]) && /[A-Za-z]/.test(ws[j])) j++; if (j > i) { for (let k = j - 1; k >= i; k--) o.push(k); i = j; } else o.push(i++); }
  return o;                                                              // from the right edge to the left
}
/* where each word goes: returns [{s,i,x(right or left edge),w}] centred on 0 */
function lay(ws, z, wt = 700, rtl = RTL.test(ws.join(' '))) {
  font(z, wt); const sp = z * .27, w = ws.map(s => c.measureText(s).width), tot = w.reduce((a, b) => a + b, 0) + sp * (ws.length - 1); let x = rtl ? tot / 2 : -tot / 2; const out = [];
  for (const i of order(ws, rtl)) { out.push({ s: ws[i], i, x: rtl ? x - w[i] : x, w: w[i] }); x += (rtl ? -1 : 1) * (w[i] + sp); }
  return { words: out, tot };
}
/* title('text\nsecond line', y, size, t, {hi:[word numbers], col, weight, x, max, out, under}) : words rise one after another */
function title(s, y, z, t, o = {}) {
  if (t < 0) return; const wt = o.weight || 700, X = o.x ?? W / 2, max = o.max || 960, gone = o.out ? smooth((t - o.out) / .25) : 0; if (gone >= 1) return;
  const lines = s.split('\n').map(l => l.split(' ')); let big = Math.max(...lines.map(l => lay(l, z, wt).tot)); const z0 = z; if (big > max) z *= max / big;
  if (z < z0 * .6) WARN.add(`${NOW.toFixed(1)}s title "${s}" had to shrink a lot: split it into lines`);
  let n = 0; lines.forEach((ws, li) => { const L = lay(ws, z, wt), Y = y + li * z * 1.32;
    for (const q of L.words) { const d = t - (n + q.i) * (o.step ?? .07), k = ease(d / .45); if (k <= 0) continue; font(z, wt); c.globalAlpha = smooth(d / .18) * (1 - gone); c.textAlign = 'left'; put(q.s, X + q.x, Y + (1 - k) * z * .55 - gone * z * .3, (o.hi || []).includes(n + q.i) ? (o.hiCol || C.accent) : (o.col || C.text)); }
    if (o.under && li === lines.length - 1) { const k = smooth((t - .35) / .4); if (k > 0) { c.globalAlpha = 1 - gone; const e = RTL.test(s) ? [X + L.tot / 2, X + L.tot / 2 - L.tot * k] : [X - L.tot / 2, X - L.tot / 2 + L.tot * k]; line([[e[0], Y + z * .34], [e[1], Y + z * .34]], C.accent, Math.max(6, z * .08)); } }
    n += ws.length; }); c.globalAlpha = 1;
}
/* text(...) : plain still text */
function text(s, x, y, z, col = C.text, o = {}) { const L = lay(s.split(' '), z, o.weight || 700), dx = o.align === 'right' ? -L.tot / 2 : o.align === 'left' ? L.tot / 2 : 0; c.textAlign = 'left'; for (const q of L.words) { font(z, o.weight || 700); put(q.s, x + dx + q.x, y, col); } return L.tot; }

/* ---- shapes ---- */
const path = (x, y, w, h, r) => { c.beginPath(); c.roundRect(x, y, w, h, r); };
const line = (p, col, w) => { c.beginPath(); p.forEach((q, i) => c[i ? 'lineTo' : 'moveTo'](q[0], q[1])); c.strokeStyle = col; c.lineWidth = w; c.stroke(); };
const dot = (x, y, r, col, o = 1) => { const a = c.globalAlpha; c.globalAlpha = a * o; c.beginPath(); c.arc(x, y, Math.max(0, r), 0, 7); c.fillStyle = col; c.fill(); c.globalAlpha = a; };
const shadow = (b = 46, o = .2) => { c.shadowColor = `rgba(31,42,68,${o})`; c.shadowBlur = b; c.shadowOffsetY = b * .35; };
const flat = () => { c.shadowColor = 'transparent'; };
function box(x, y, w, h, r = 34, col = C.card, edge = C.edge) { shadow(); c.fillStyle = col; path(x, y, w, h, r); c.fill(); flat(); if (edge) { c.lineWidth = 3; c.strokeStyle = edge; c.stroke(); } }
/* group(x, y, {t, from:'up|down|left|right|pop', rot, scale}, draw) : an entrance for anything; draw with (0,0) at x,y */
function group(x, y, o, draw) {
  const t = o.t ?? 1; if (t <= 0) return; const k = ease(t / .4), d = (1 - k) * 420, f = o.from || 'pop', s = (f === 'pop' ? pop(t) : 1) * (o.scale || 1);
  c.save(); c.translate(x + (f === 'left' ? -d : f === 'right' ? d : 0), y + (f === 'up' ? d : f === 'down' ? -d : 0)); c.rotate((o.rot || 0) * k); c.scale(s, s); c.globalAlpha *= smooth(t / .14); draw(); c.restore();
}
/* pill('text', x, y, size, t, {bg, col}) : a label that pops in */
function pill(s, x, y, z, t, o = {}) { group(x, y, { t, from: 'pop', rot: o.rot }, () => { const w = lay(s.split(' '), z).tot + z * 1.3; shadow(26, .22); c.fillStyle = o.bg || C.text; path(-w / 2, -z * .95, w, z * 1.9, z * .55); c.fill(); flat(); text(s, 0, z * .34, z, o.col || C.card); }); }
/* stamp('text', x, y, size, t) : slams down at an angle */
function stamp(s, x, y, z, t, o = {}) { if (t <= 0) return; const k = ease(t / .16), col = o.col || C.bad; c.save(); c.translate(x, y); c.rotate(o.rot ?? -.14); c.scale(mix(2.4, 1, k), mix(2.4, 1, k)); c.globalAlpha = k; const w = lay(s.split(' '), z).tot + z * 1.1; c.fillStyle = C.card; path(-w / 2, -z * .92, w, z * 1.84, z * .28); c.fill(); c.lineWidth = z * .11; c.strokeStyle = col; c.stroke(); text(s, 0, z * .34, z, col); c.restore(); }
/* mark(x, y, r, t, ok) : a check or a cross in a circle */
function mark(x, y, r, t, ok = true) { if (t <= 0) return; const s = pop(t), k = smooth((t - .1) / .25); c.save(); c.translate(x, y); c.scale(s, s); dot(0, 0, r, ok ? C.good : C.bad); c.lineCap = 'round'; const w = r * .18; if (ok) { const a = clamp(k * 2), b = clamp(k * 2 - 1); if (a) line([[-.42 * r, .02 * r], [mix(-.42, -.1, a) * r, mix(.02, .34, a) * r]], C.card, w); if (b) line([[-.1 * r, .34 * r], [mix(-.1, .46, b) * r, mix(.34, -.32, b) * r]], C.card, w); } else if (k) { const q = .32 * r * k; line([[-q, -q], [q, q]], C.card, w); line([[q, -q], [-q, q]], C.card, w); } c.restore(); }
function burst(x, y, t, col = C.accent) { if (t < 0 || t > 1.2) return; for (let i = 0; i < 26; i++) { const a = i * 2.399, v = (150 + (i * 73) % 260) * ease(t); dot(x + Math.cos(a) * v, y + Math.sin(a) * v * .8 + t * t * 70, (4 + i % 4 * 2.4) * (1 - t / 1.2), col, .85 * (1 - t / 1.2)); } }
/* counter(from, to, k) : a number that runs; k goes 0..1 */
const counter = (a, b, k, f = v => Math.round(v).toLocaleString('en-US')) => f(mix(a, b, ease(k)));
/* bars([{label, value, col}], x, y, w, h, t) */
function bars(L, x, y, w, h, t, fmt = v => v) { const m = Math.max(...L.map(q => q.value)), g = w / L.length; L.forEach((q, i) => { const k = ease((t - i * .25) / .7); if (k <= 0) return; const X = x + g * (RTL.test(L[0].label) ? L.length - 1 - i : i) + g * .18, B = g * .64, T = h * q.value / m * k; c.fillStyle = q.col || C.accent; path(X, y - T, B, T, [18, 18, 0, 0]); c.fill(); text(String(fmt(q.value * k)), X + B / 2, y - T - 26, 58, q.col || C.accent); text(q.label, X + B / 2, y + 62, 42, C.mute, { weight: 500 }); }); line([[x, y], [x + w, y]], C.edge, 5); }
/* chart([v0, v1, ...], x, y, w, h, k) : a line that draws itself; k 0..1. Returns the tip */
function chart(v, x, y, w, h, k, col = C.accent) { const a = Math.min(...v), b = Math.max(...v), P = [], u = clamp(k) * (v.length - 1); for (let i = 0; i <= Math.floor(u); i++) P.push([x + w * i / (v.length - 1), y + h - h * (v[i] - a) / (b - a || 1)]); const i = Math.floor(u), f = u - i; if (i < v.length - 1) P.push([x + w * u / (v.length - 1), y + h - h * (mix(v[i], v[i + 1], f) - a) / (b - a || 1)]); c.lineJoin = c.lineCap = 'round'; if (P.length > 1) line(P, col, 12); const e = P[P.length - 1]; dot(e[0], e[1], 19, C.text); return e; }

/* ---- pictures: files in the project's img/ folder ---- */
const IMG = {};
function photo(name, x, y, w, t, o = {}) {           // {from, rot, crop:[x,y,w,h], r, frame:false, zoom:[from,to,seconds], hl:[[delay, [x,y,w,h], ...]]}; crop and hl in image pixels
  const I = IMG[name]; if (!I) { ERR.push(`photo: "${name}" is not listed in images`); return y; }
  const [a, b, cw, ch] = o.crop || [0, 0, I.width, I.height], h = w * ch / cw, s = w / cw;
  group(x + w / 2, y + h / 2, { t, from: o.from || 'up', rot: o.rot }, () => { c.translate(-w / 2, -h / 2); if (o.frame !== false) box(0, 0, w, h, o.r ?? 34); c.save(); if (o.frame !== false) { path(0, 0, w, h, o.r ?? 34); c.clip(); }
    c.imageSmoothingQuality = 'high'; if (o.zoom) { const k = mix(o.zoom[0], o.zoom[1], smooth(t / o.zoom[2])); c.translate(w / 2, h / 2); c.scale(k, k); c.translate(-w / 2, -h / 2); } c.drawImage(I, a, b, cw, ch, 0, 0, w, h);
    for (const [d, ...L] of o.hl || []) L.forEach((q, i) => { const k = smooth((t - d - i * .2) / .28); if (k <= 0) return; c.globalCompositeOperation = 'multiply'; c.fillStyle = C.mark; const X = (q[0] - a - 4) * s, Y = (q[1] - b - 2) * s, B = (q[2] + 8) * s; path(o.rtl ? X + B * (1 - k) : X, Y, B * k, (q[3] + 4) * s, 6); c.fill(); c.globalCompositeOperation = 'source-over'; });
    c.restore(); }); return y + h;
}

/* ---- props ---- */
/* buddy(x, y, r, t, mood) : a small round character. moods: ok happy sad shock mad cool */
function buddy(x, y, r, t, mood = 'ok', look = 0) {
  group(x, y, { t, from: 'pop' }, () => { const n = NOW, by = Math.sin(n * 3) * r * .05, sq = 1 + Math.sin(n * 3) * .025; c.translate(mood === 'shock' ? Math.sin(n * 60) * r * .02 : 0, by); c.lineCap = 'round';
    for (const s of [-1, 1]) line([[s * r * .3, r * .8], [s * r * .34, r * 1.18 - by]], C.text, r * .13);
    const arm = mood === 'happy' ? -.7 + Math.sin(n * 12) * .15 : mood === 'shock' ? -.55 : mood === 'mad' ? .1 : .35; for (const s of [-1, 1]) line([[s * r * .85, r * .15], [s * r * 1.3, r * .15 + arm * r * .7]], C.text, r * .13);
    c.save(); c.scale(1 / sq, sq); c.fillStyle = C.buddy; path(-r, -r * .92, 2 * r, r * 1.88, r * .82); c.fill(); c.globalAlpha *= .25; c.fillStyle = '#fff'; c.beginPath(); c.ellipse(-r * .45, -r * .55, r * .25, r * .14, -.6, 0, 7); c.fill(); c.restore();
    const blink = n % 3.1 > 2.97 ? .12 : 1, lx = look * r * .12; for (const s of [-1, 1]) { const ex = s * r * .36, ey = -r * .12; if (mood === 'happy') { c.beginPath(); c.arc(ex, ey + r * .06, r * .15, Math.PI, 0); c.strokeStyle = C.text; c.lineWidth = r * .1; c.stroke(); } else { c.fillStyle = '#fff'; c.beginPath(); c.ellipse(ex, ey, r * (mood === 'shock' ? .27 : .22), r * (mood === 'shock' ? .32 : .25) * blink, 0, 0, 7); c.fill(); if (blink === 1) dot(ex + lx, ey + (mood === 'sad' ? r * .07 : 0), r * (mood === 'shock' ? .08 : .12), C.text); }
      if (mood === 'mad' || mood === 'sad') { const u = mood === 'mad' ? 1 : -1; line([[ex + s * r * .2, ey - r * (.38 + .1 * u)], [ex - s * r * .16, ey - r * (.38 - .1 * u)]], C.text, r * .1); } }
    if (mood === 'cool') { c.fillStyle = C.text; path(-r * .68, -r * .3, r * .6, r * .36, r * .1); c.fill(); path(r * .08, -r * .3, r * .6, r * .36, r * .1); c.fill(); line([[-r * .7, -r * .24], [r * .7, -r * .24]], C.text, r * .08); }
    c.strokeStyle = C.text; c.lineWidth = r * .1; c.beginPath(); if (mood === 'sad' || mood === 'mad') c.arc(0, r * .62, r * .2, Math.PI + .4, -.4); else if (mood === 'shock') c.ellipse(0, r * .46, r * .11, r * .16, 0, 0, 7); else c.arc(0, r * .28, r * (mood === 'happy' ? .27 : .2), .3, Math.PI - .3); c.stroke(); });
}
/* laptop / phone: draw(w, h) paints inside the screen, (0,0) is its top left corner */
function laptop(x, y, w, t, draw) { const h = w * .62; group(x, y, { t, from: 'up' }, () => { c.translate(-w / 2, -h / 2); shadow(); c.fillStyle = C.text; path(-20, -20, w + 40, h + 40, 32); c.fill(); flat(); c.fillStyle = '#c1cadc'; path(-84, h + 18, w + 168, 36, [8, 8, 24, 24]); c.fill(); path(0, 0, w, h, 16); c.fillStyle = C.card; c.fill(); c.clip(); draw && draw(w, h); }); }
function phone(x, y, w, t, draw) { const h = w * 1.95; group(x, y, { t, from: 'up' }, () => { c.translate(-w / 2, -h / 2); shadow(); c.fillStyle = C.text; path(-16, -16, w + 32, h + 32, 64); c.fill(); flat(); path(0, 0, w, h, 50); c.fillStyle = C.card; c.fill(); c.clip(); draw && draw(w, h); c.fillStyle = C.text; path(w / 2 - 60, 16, 120, 30, 15); c.fill(); }); }
/* cursor(from, to, t, {click}) : moves for .7 s, then clicks */
function cursor(a, b, t, o = {}) { if (t <= 0) return; const k = smooth(t / .7), x = mix(a[0], b[0], k), y = mix(a[1], b[1], k), q = t - .7; if (q > 0 && q < .45) { c.globalAlpha = .6 * (1 - q / .45); c.beginPath(); c.arc(x, y, 20 + q * 160, 0, 7); c.strokeStyle = C.accent; c.lineWidth = 7; c.stroke(); c.globalAlpha = 1; } const s = (o.size || 2.4) * (q > -.06 && q < .1 ? .86 : 1); c.save(); c.translate(x, y); c.scale(s, s); c.beginPath(); [[0, 0], [0, 34], [9, 26], [15, 40], [22, 37], [16, 23], [28, 23]].forEach((p, i) => c[i ? 'lineTo' : 'moveTo'](...p)); c.closePath(); c.fillStyle = C.text; c.strokeStyle = '#fff'; c.lineWidth = 2.5; c.fill(); c.stroke(); c.restore(); }
function glass(x, y, r) { c.save(); c.translate(x, y); c.save(); c.rotate(.75); c.fillStyle = C.text; path(r * .95, -r * .16, r * 1.1, r * .32, r * .15); c.fill(); c.restore(); dot(0, 0, r, C.accent, .12); c.beginPath(); c.arc(0, 0, r, 0, 7); c.lineWidth = r * .16; c.strokeStyle = C.text; c.stroke(); c.restore(); }
/* followCard(t, tap) : profile card whose button is pressed at `tap` seconds */
function followCard(t, tap = 1.4, o = {}) {
  const y = o.y || 560, on = t > tap, L = R.lang === 'ar' ? ['متابعة', 'تتابعه'] : ['Follow', 'Following'];
  group(540, y + 290, { t, from: 'up' }, () => { c.translate(-540, -(y + 290)); box(130, y, 820, 580, 46); const r = 96, cy = y + 160; if (IMG[R.avatar]) { c.save(); c.beginPath(); c.arc(540, cy, r, 0, 7); c.clip(); c.drawImage(IMG[R.avatar], 540 - r, cy - r, r * 2, r * 2); c.restore(); } else buddy(540, cy, 74, 1, on ? 'happy' : 'ok'); c.beginPath(); c.arc(540, cy, r + 22, -1.57, -1.57 + 6.29 * smooth((t - .2) / .7)); c.lineWidth = 9; c.strokeStyle = C.accent; c.stroke();
    text(R.handle || '@you', 540, y + 355, 66); if (R.bio) text(R.bio, 540, y + 418, 38, C.mute, { weight: 500 }); const s = Math.abs(t - tap) < .1 ? .94 : 1; c.save(); c.translate(540, y + 498); c.scale(s, s); c.fillStyle = on ? C.chip : C.accent; path(-330, -50, 660, 100, 30); c.fill(); text(L[+on], 0, 17, 48, on ? C.text : C.card); c.restore(); burst(540, y + 498, t - tap); }); cursor([880, y + 800], [600, y + 505], t - tap + .7);
}

/* ---- background, captions, transitions ---- */
function background(t) { const g = c.createRadialGradient(W * .55, H * .4, 0, W * .55, H * .4, H * .75); g.addColorStop(0, C.bg0); g.addColorStop(1, C.bg1); c.fillStyle = g; c.fillRect(0, 0, W, H); c.fillStyle = C.mute; c.globalAlpha = .12; const s = 96, ox = t * 9 % s, oy = t * 5 % s; for (let x = -s + ox; x < W + s; x += s) for (let y = -s + oy; y < H + s; y += s) c.fillRect(x, y, 4, 4); c.globalAlpha = 1; }
function captions(t) {
  if (R.captions === false) return; let k = CAPS.findIndex((q, i) => t >= q.a - .04 && t < Math.min(q.b + .35, (CAPS[i + 1]?.a ?? 1e9) - .04)); if (k < 0) return;
  const q = CAPS[k], y = R.captionY || 1420, ws = q.w.map(w => w[1]); let z = 66, L = lay(ws, z); if (L.tot > 880) { z *= 880 / L.tot; L = lay(ws, z); } const e = ease((t - q.a + .04) / .16), now = q.w.reduce((a, w, i) => t >= w[0] - .03 ? i : a, 0);
  c.save(); c.translate(540, y + (1 - e) * 16); c.globalAlpha = .35 + .65 * e; shadow(30, .16); c.fillStyle = C.card; path(-L.tot / 2 - 46, -z * 1.08, L.tot + 92, z * 1.76, 32); c.fill(); flat(); c.textAlign = 'left'; for (const w of L.words) { font(z); put(w.s, w.x, z * .12, w.i === now ? C.accent : C.text); } c.restore();
}
const TRANS = {                                            // clip the new scene; k 0..1
  cut: k => { path(0, 0, k < .5 ? 0 : W, H, 0); c.clip(); },
  wipe: k => { const x = W * (1 - smooth(k)); path(x, 0, W - x, H, 0); c.clip(); },
  dot: k => { c.beginPath(); c.arc(540, 860, 1250 * smooth(k), 0, 7); c.clip(); },
  strips: k => { c.beginPath(); for (let i = 0; i < 6; i++) { const w = W * smooth(k * 1.6 - i * .12); c.rect(i % 2 ? 0 : W - w, i * 320, w, 321); } c.clip(); },
  slide: k => c.translate(0, H * (1 - smooth(k))),
  zoom: k => { const s = mix(.6, 1, ease(k)); c.globalAlpha = smooth(k * 1.6); c.translate(540, 900); c.scale(s, s); c.translate(-540, -900); },
  card: k => { const e = ease(k); c.translate(1180 * (1 - e), 120 * (1 - e)); c.rotate(.12 * (1 - e)); shadow(80, .3); c.fillStyle = C.card; c.fillRect(0, 0, W, H); flat(); },
};
const TSFX = { wipe: ['whoosh', -12], dot: ['bubble', -10], strips: ['shuffle', -13], slide: ['swipe', -8], zoom: ['whoosh', -14], card: ['deal', -9] };
const TD = .44;                                          // a transition is centred on the scene's `at`; the scene's own clock starts with it
const t0 = i => i ? R.scenes[i].at - TD / 2 : R.scenes[i].at;
function scene(i, t) { const s = R.scenes[i]; c.save(); c.lineCap = 'butt'; c.globalAlpha = 1; (s.background || background)(t); c.save(); s.draw(t - t0(i), x => t - x); c.restore(); c.restore(); }
function frame(t) {
  NOW = t; c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; const S = R.scenes; let i = 0; while (i < S.length - 1 && t >= S[i + 1].at - TD / 2) i++;
  const k = i ? (t - S[i].at + TD / 2) / TD : 1, how = S[i].in || 'wipe';
  if (k < 1) { put.quiet = true; c.save(); if (how === 'slide') c.translate(0, -H * smooth(k)); if (how === 'zoom') { const s = 1 + .35 * smooth(k); c.translate(540, 900); c.scale(s, s); c.translate(-540, -900); } scene(i - 1, t); c.restore(); c.save(); TRANS[how](k); scene(i, t); c.restore(); if (how === 'wipe') { c.fillStyle = C.accent; c.fillRect(W * (1 - smooth(k)) - 9, 0, 18, H); } put.quiet = false; }
  else scene(i, t);
  captions(t);
}

/* ---- entry ---- */
function REEL(o) { R = { lang: 'ar', images: {}, scenes: [], ...o }; Object.assign(C, R.theme || {}); }
async function setup() {
  const el = document.getElementById('c'); el.width = W; el.height = H; c = el.getContext('2d'); if (!R) { ERR.push('reel.js did not call REEL({...})'); return report(); }
  await Promise.all([700, 500].map(w => document.fonts.load(`${w} 60px Reel`, 'سA0')));
  await Promise.all(Object.entries(R.images).map(([k, f]) => new Promise(ok => { const I = new Image(); I.onload = () => { IMG[k] = I; ok(); }; I.onerror = () => { ERR.push(`cannot open image ${f}`); ok(); }; I.src = PROJECT + '/' + f; })));
  if (typeof R.scenes === 'function') R.scenes = R.scenes(); R.scenes.forEach((s, i) => { if (typeof s.at !== 'number') ERR.push(`scene ${i} has no "at"`); if (i && s.at <= R.scenes[i - 1].at) ERR.push(`scene ${i} starts before the scene in front of it`); if (s.in && !TRANS[s.in]) ERR.push(`unknown transition "${s.in}"`); });
  return report();
}
function report() {
  const sfx = []; R?.scenes.forEach?.((s, i) => { const q = TSFX[s.in || 'wipe']; if (i && q) sfx.push([s.at - TD / 2, ...q]); for (const [t, n, g = -11, cut] of s.sfx || []) sfx.push([typeof t === 'number' ? t0(i) + t : t.abs, n, g, cut]); });
  return { errors: ERR, warnings: [...WARN], end: R?.end, scenes: R?.scenes.map?.(s => ({ at: s.at, in: s.in || 'wipe', name: s.name })), sfx, music: R?.music, musicOff: R?.musicOff };
}
const cover = () => { NOW = 0; c.setTransform(1, 0, 0, 1, 0, 0); background(0); if (R.cover) R.cover(); else frame(1.2); return report(); };
