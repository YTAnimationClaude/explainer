// Episode 016 — The Wall Made With Rice (the Great Wall).
// The picture comes from Blender (blender/ep016.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const WW = 4, WH = 4, XH = 0;
const TWH = 10;
const TX = [-84, -60, -36, -12, 12, 36, 60, 84, 108, 132, 156];
const TA = [10.2, 11.0, 9.8, 10.6, 10.4, 11.2, 9.9, 10.8, 10.2, 11.0, 10.1];
// the same ground as blender/ep016.py
const H = (x) => 3 + TX.reduce((s, c, i) => s + TA[i] * Math.exp(-(((x - c) / 8.5) ** 2)), 0);
const zc = (x) => 1 + 0.9 * Math.sin(x / 9 + 0.7);
const plat = (x, z) => 2.6 + 1.8 * Math.sin(x / 23 + z / 17) + 1.0 * Math.sin(x / 11 - z / 13);
const hgt = (x, z) => {
  const dz = z - zc(x);
  if (dz >= 0) return H(x) * Math.exp(-((dz / 10.5) ** 2));
  const p = plat(x, z);
  return p + (H(x) - p) * Math.exp(-((dz / 9) ** 2));
};
const YB = hgt(XH, CUT);                 // ground line of the wall section on the cut face
const TOP = (x) => H(x) + TWH + 1.1;     // top of a watchtower's beacon

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    // ---------- hook: an army far away, and a wall
    label('l-army', 'army', [-46, plat(-46, -95) + 14, -95], T('hook', 'army') - 0.1, T('crack') - 0.2, 'mid', -4);
    label('l-wall', 'the wall', [-22, H(-22) + WH + 9, zc(-22) + 2], T('hook', 'wall') - 0.1, T('crack') - 0.2, 'mid', -4);

    // ---------- cracks and rain
    stamp('x-crack', ICON.x, [XH + 2.6, YB + WH + 1.6, CUT], T('crack', 'crack') - 0.1, T('rice') - 0.1, 0.9);
    label('l-crack', 'cracks', [XH + 5.6, H(6) + WH + 1.4, zc(6) + 2.2], T('crack', 'crack') - 0.05, T('rice') - 0.1, 'mid', -4);
    label('l-mortar', 'mortar', [XH - 3.6, YB + 2.2, CUT], T('crack', 'mortar') - 0.15, T('rice') - 0.1, 'mid', -4);
    label('l-wash', 'washed out', [XH - 3.6, YB + 3.5, CUT], T('crack', 'away') - 0.1, T('rice') - 0.1, 'small', -4);

    // ---------- sticky rice in the lime
    label('l-rice', 'sticky rice soup', [XH - 0.7, YB + WH + 3.4, CUT - 1.3], T('rice', 'sticky') - 0.1, T('rice', 'mix') - 0.1, 'mid', -4);
    label('l-lime', '+ lime', [XH - 3.4, YB + 4.4, CUT], T('rice', 'lime') - 0.1, T('rice', 'sets') - 0.1, 'mid', -4);
    stamp('c-hard', ICON.check, [XH + 3.1, YB + 4.4, CUT], T('rice', 'harder') - 0.1, T('t_rice') - 0.2, 0.75);
    label('l-hard', 'harder', [XH + 3.1, YB + 5.8, CUT], T('rice', 'harder') - 0.1, T('t_rice') - 0.2, 'mid', -4);
    stamp('c-dry', ICON.check, [XH - 3.3, YB + 3.4, CUT], T('rice', 'water') - 0.15, T('t_rice') - 0.2, 0.75);
    label('l-dry', 'keeps water out', [XH - 3.3, YB + 4.8, CUT], T('rice', 'water') - 0.15, T('t_rice') - 0.2, 'small', -4);

    // ---------- one soldier can't see far
    label('l-one', 'one soldier', [-20, H(-20) + WH + 3.4, zc(-20) + 1], T('see', 'soldier') + 0.3, T('see', 'far') - 0.3, 'mid', -4);
    stamp('x-see', ICON.x, [-29.5, H(-20) + WH + 4.2, zc(-20) + 2.6], T('see', 'see') - 0.05, T('see', 'away') + 0.2, 0.8);
    label('l-far', 'army, far away', [-46, plat(-46, -95) + 14, -95], T('see', 'army') - 0.1, T('towers') - 0.1, 'mid', -4);

    // ---------- watchtowers on every hilltop
    label('l-tower', 'watchtower', [-12, TOP(-12) + 3.5, zc(-12)], T('towers', 'watchtowers') + 0.3, T('towers', 'every', 1) - 0.1, 'mid', -4);
    label('l-next', 'sees the next one', [0, TOP(0) + 9.5, zc(0) + 3.2], T('towers', 'next') - 0.3, T('t_towers') - 0.4, 'mid', -4);

    // ---------- kilometres apart, no phones
    label('l-km', '← kilometres →', [0, 26, zc(0) + 3], T('far', 'kilometres') - 0.1, T('smoke') - 0.1, 'mid');
    stamp('x-phone', ICON.x, [0, 31.5, zc(0) + 3], T('far', 'no') - 0.1, T('smoke') - 0.1, 0.8);
    label('l-phone', 'no phones', [0, 35.5, zc(0) + 3], T('far', 'no') - 0.1, T('smoke') - 0.1, 'mid', -4);

    // ---------- the beacon
    label('l-enemy', 'enemy!', [-32, plat(-32, -34) + 14, -34], T('smoke', 'enemy') - 0.1, T('smoke', 'light') - 0.1, 'mid', -4);
    label('l-fire', 'beacon fire', [-12, TOP(-12) + 6.5, zc(-12) + 2], T('smoke', 'fire') - 0.1, T('smoke', 'smoke') - 0.15, 'mid', -4);
    label('l-day', 'smoke by day', [-6, TOP(-12) + 8.5, zc(-12) + 2], T('smoke', 'smoke') - 0.1, T('smoke', 'flames') - 0.15, 'mid', -4);
    label('l-night', 'flames by night', [-6, TOP(-12) + 8.5, zc(-12) + 2], T('smoke', 'flames') - 0.1, T('smoke', 'message') - 0.2, 'mid', -4);
    label('l-jump', 'tower → tower → tower', { x: 0.5, y: 0.14 }, T('smoke', 'jumps') - 0.1, T('smoke', 'faster') - 0.15, 'mid');
    label('l-horse', 'too slow!', [19, hgt(19, CUT - 1) + 16, CUT - 1], T('smoke', 'faster') - 0.1, T('t_smoke') - 0.4, 'mid', -4);

    // ---------- payoff
    big('n-km', '21,000 km', { x: 0.5, y: 0.12 }, T('payoff', 'twenty') - 0.1, T('payoff', 'that') - 0.1, 1.0);
    big('n-half', '½ the world', { x: 0.5, y: 0.12 }, T('payoff', 'halfway') - 0.1, T('reframe') - 0.15, 1.0);

    // ---------- reframe
    label('l-just', 'just a wall?', { x: 0.5, y: 0.12 }, T('reframe', 'wall') - 0.1, T('reframe', 'telephone') - 0.2, 'mid');
    label('l-line', 'telephone line', [24, 27.5, zc(24) + 3.4], T('reframe', 'telephone') - 0.1, T('reframe', 'made') + 0.1, 'mid', -4);
  }

  return {
    update,
    titles: {
      'rice glue': { color: '#fff1c9', dark: '#a8863a' },
      'lookout': { color: '#7fbf5a', dark: '#3f6f2a' },
      'smoke signal': { color: '#ff8a2a', dark: '#9a3f12' },
    },
  };
}
