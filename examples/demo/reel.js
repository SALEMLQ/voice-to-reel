// Demo: six scenes that use most of the kit. Times come from the spoken words through cue().
const at = { phone: cue('هل'), count: cue('أنا عديتها'), clock: cue('يعني'), fix: cue('الحل'), work: cue('وخلصت'), out: cue('جربها') };
REEL({
  lang: 'ar', end: +(CAPS.at(-1).b + .5).toFixed(2), handle: 'your_name', bio: 'تجارب قصيرة كل أسبوع',
  cover() { title('كم مرة\nتفتح جوالك؟', 430, 150, 9, { hi: [2, 3] }); phone(540, 1110, 370, 9, (w, h) => { c.fillStyle = C.accent; c.fillRect(0, 0, w, h); text('90', w / 2, h / 2 + 60, 190, C.card); }); buddy(860, 1420, 110, 9, 'shock'); },
  scenes: [
    { name: 'hook', at: 0, draw(t, s) {
        title('كم مرة تفتح\nجوالك؟', 340, 124, t + .6, { hi: [3] });
        phone(540, 955, 370, t + .5, (w, h) => { for (let i = 0; i < 7; i++) { const k = ease((t - .5 - i * .32) / .35); if (k > 0) { c.fillStyle = i % 2 ? C.chip : '#cfd9ee'; path(24 + (1 - k) * 300, 72 + i * 88, w - 48, 76, 20); c.fill(); dot(w - 66 + (1 - k) * 300, 110 + i * 88, 20, C.accent); } } });
        buddy(200, 1180, 100, t + .3, t > 1.7 ? 'shock' : 'ok', 1); stamp('مرة ثانية؟', 760, 1230, 58, s(cue('في اليوم')));
      }, sfx: [[0, 'impact', -11], ...[0, 1, 2, 3, 4, 5, 6].map(i => [.5 + i * .32, 'pop', -13]), [said('في اليوم'), 'stamp', -9]] },
    { name: 'count', at: at.count, in: 'slide', draw(t, s) {
        title('أنا عديتها', 400, 128, t); const q = s(cue('وطلعت')), k = clamp(q / 1.1);
        group(540, 860, { t: t - .2, from: 'pop' }, () => { box(-330, -230, 660, 460, 60); text(q > 0 ? counter(0, 90, k) : '0', 0, 95, 270, q > 1 ? C.bad : C.accent); });
        if (q > 1) pill('مرة في يوم واحد', 540, 1185, 56, q - 1); burst(540, 860, q - 1.05, C.bad); buddy(880, 1210, 84, t - .3, q > 1 ? 'sad' : 'ok', -1);
      }, sfx: [[.2, 'drop', -9], [said('وطلعت'), 'typing', -15, .9], [said('وطلعت', 1.05), 'error', -13]] },
    { name: 'clock', at: at.clock, in: 'dot', draw(t) {
        title('كل 10 دقائق', 400, 128, t + .1, { hi: [1, 2], under: true }); const x = 540, y = 880, r = 290 * pop(t), a = t * 2.6;
        shadow(); dot(x, y, r + 26, C.text); flat(); dot(x, y, r, C.card); c.fillStyle = 'rgba(70,96,189,.2)'; c.beginPath(); c.moveTo(x, y); c.arc(x, y, r * .92, -1.57, -1.57 + Math.min(6.28, a)); c.fill();
        for (let i = 0; i < 12; i++) { const q = i * Math.PI / 6; line([[x + Math.cos(q) * r * .84, y + Math.sin(q) * r * .84], [x + Math.cos(q) * r * .94, y + Math.sin(q) * r * .94]], C.mute, 9); }
        c.lineCap = 'round'; line([[x, y], [x + Math.sin(a) * r * .74, y - Math.cos(a) * r * .74]], C.accent, 16); line([[x, y], [x + Math.sin(a / 12) * r * .46, y - Math.cos(a / 12) * r * .46]], C.text, 20); dot(x, y, 20, C.text);
      }, sfx: [0, 1, 2, 3, 4].map(i => [.25 + i * .5, 'tap', -14, .3]) },
    { name: 'fix', at: at.fix, in: 'zoom', draw(t, s) {
        title('الحل؟', 400, 170, t + .1, { hi: [0] }); const d = s(cue('حطيت')), k = smooth(d / 1.3), x = mix(300, 790, k);
        if (d > -.3) { box(620, 560, 340, 620, 26, '#dfe6f3'); pill('الغرفة الثانية', 790, 1240, 44, d + .1); if (d > 1.5) { const g = ease((d - 1.5) / .35); c.fillStyle = C.accent; path(960 - 340 * g, 560, 340 * g, 620, 20); c.fill(); if (g > .9) dot(660, 880, 18, C.card); } }
        if (d <= 1.5 || d < 1.85) { c.save(); if (d > 1.5) { c.beginPath(); c.rect(0, 0, 960 - 340 * ease((d - 1.5) / .35), H); c.clip(); } phone(x, 880 - Math.sin(k * Math.PI) * 170, 170, t, (w, h) => { c.fillStyle = C.accent; c.fillRect(0, 0, w, h); text('zzz', w / 2, h / 2, 60, C.card); }); c.restore(); }
        buddy(270, 1190, 100, t, d > 1.7 ? 'cool' : 'happy', 1);
      }, sfx: [[.1, 'chime', -14], [said('حطيت'), 'swipe', -9], [said('حطيت', 1.55), 'lock', -7]] },
    { name: 'work', at: at.work, in: 'card', draw(t, s) {
        title('نصف الوقت', 400, 140, t, { hi: [0] }); bars([{ label: 'مع الجوال', value: 100, col: C.bad }, { label: 'بدونه', value: 50, col: C.good }], 170, 1160, 740, 520, t - .3, v => Math.round(v) + '%'); mark(355, 700, 62, s(cue('نصف')) - .2); burst(355, 700, s(cue('نصف')) - .2, C.good);
      }, sfx: [[.35, 'whoosh', -15], [said('نصف', .2), 'success', -11]] },
    { name: 'follow', at: at.out, in: 'strips', draw(t, s) { title('جربها اليوم', 400, 128, t, { hi: [0] }); followCard(t - .2, cue('وتابعني') - at.out + .12, { y: 540 }); },
      sfx: [[.25, 'drop', -10], [said('وتابعني', .1), 'click', -6], [said('وتابعني', .15), 'chime', -11]] },
  ],
});
