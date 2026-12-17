// Episode 009 — Why the Leaning Tower Didn't Fall.
// The picture comes from Blender (blender/ep009.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
import { popWin, clamp01 } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const ZC = CUT - 3.9 - 0.45;

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };
    const year = (a, b, t0, t1) => Math.round(a + (b - a) * clamp01((t - t0) / (t1 - t0)));

    // ---------- hook
    label('l-place', 'Pisa, Italy', { x: 0.5, y: 0.1 }, 0.2, T('hook', 'have') - 0.1, 'mid');

    // ---------- soft clay, shallow foundation
    label('l-clay', 'soft, wet clay', [6.0, -6.0, CUT], T('clay', 'soft') - 0.1, T('lean') - 0.1, 'mid', -4);
    label('l-found', 'foundation', [-2.5, -0.75, CUT], T('clay', 'foundation') - 0.1, T('lean') - 0.1, 'mid', -4);
    big('n-3m', 'only 3 m deep', { x: 0.5, y: 0.1 }, T('clay', 'three') - 0.1, T('lean') - 0.1, 0.9);

    // ---------- three floors, then it tips
    label('l-three', '3 floors', [7.0, 9.0, ZC], T('lean', 'three') - 0.1, T('lean', 'one') - 0.1, 'mid', -4);
    label('l-sink', 'sinks ↓', [6.5, -3.0, CUT], T('lean', 'sink') - 0.1, T('war') - 0.1, 'mid', -4);
    stamp('x-tip', ICON.x, [6.0, 11.0, ZC], T('lean', 'tips') - 0.1, T('war') - 0.1, 1.0);

    // ---------- the war and the hundred-year pause
    big('n-war', 'war!', { x: 0.5, y: 0.1 }, T('war', 'war') - 0.1, T('war', 'nobody') - 0.2, 1.0);
    const y0 = T('war', 'nobody'), y1 = T('war', 'years') + 0.4;
    big('n-year', String(year(1178, 1272, y0, y1)), { x: 0.5, y: 0.1 }, y0 - 0.1, T('squeeze') - 0.1, 1.0);
    label('l-100', 'almost 100 years', { x: 0.5, y: 0.17 }, T('war', 'hundred') - 0.1, T('squeeze') - 0.1, 'mid');

    // ---------- the clay squeezed firm
    label('l-heavy', 'heavy stone ↓', [0.0, 3.0, CUT], T('squeeze', 'heavy') - 0.1, T('squeeze', 'water') - 0.2, 'mid', -4);
    label('l-water', 'water squeezed out', [0.0, -8.2, CUT], T('squeeze', 'water') - 0.1, T('squeeze', 'firm') - 0.1, 'mid', -4);
    label('l-firm', 'firm ground', [0.0, -8.2, CUT], T('squeeze', 'firm') - 0.1, T('t_pause') - 0.1, 'mid', -4);
    stamp('c-firm', ICON.check, [4.0, -5.0, CUT], T('squeeze', 'firm') - 0.1, T('t_pause') - 0.1, 1.0);

    // ---------- still crooked, then the banana
    label('l-crooked', 'still crooked', [7.0, 12.0, ZC], T('back', 'crooked') - 0.1, T('banana', 'cheat') - 0.1, 'mid', -4);
    label('l-straight', 'straight up', [-2.6, 27.0, CUT], T('back', 'still') - 0.1, T('banana', 'cheat') - 0.1, 'small');
    label('l-taller', 'taller on the low side', [9.0, 20.0, ZC], T('banana', 'taller') - 0.1, T('banana', 'top') - 0.1, 'mid', -4);
    stamp('c-top', ICON.check, [5.0, 30.5, ZC], T('banana', 'points') - 0.1, T('t_banana') - 0.1, 1.0);

    // ---------- the lean grows, the tower is closed
    big('n-year2', String(year(1372, 1990, T('worse', 'lean'), T('worse', 'nineteen'))), { x: 0.5, y: 0.1 }, T('worse', 'growing') - 0.05, T('worse', 'four') - 0.1, 1.0);
    label('l-every', 'a little every year', { x: 0.5, y: 0.17 }, T('worse', 'little') - 0.1, T('worse', 'four') - 0.1, 'mid');
    big('n-4m', 'top 4 m out', { x: 0.5, y: 0.1 }, T('worse', 'four') - 0.1, T('worse', 'close') - 0.1, 1.0);
    big('n-closed', 'closed!', { x: 0.5, y: 0.1 }, T('worse', 'close') - 0.1, T('dig') - 0.1, 1.0);

    // ---------- the gentle dig
    stamp('x-push', ICON.x, [7.0, 12.0, ZC], T('dig', 'pushing') - 0.1, T('dig', 'engineers') - 0.1, 1.0);
    label('l-push', 'push it back?', [7.0, 15.0, ZC], T('dig', 'pushing') - 0.1, T('dig', 'engineers') - 0.1, 'mid', -4);
    label('l-high', 'high side', [-4.0, 3.2, CUT], T('dig', 'high') - 0.1, T('dig', 'drill') - 0.1, 'mid', -4);
    label('l-drill', 'drill', [-7.4, -2.6, CUT], T('dig', 'drill') - 0.1, T('settle') - 0.1, 'mid', -4);
    label('l-bucket', 'one bucket at a time', [-14.6, 2.6, CUT - 0.6], T('dig', 'one') - 0.1, T('settle') - 0.1, 'mid', -4);
    label('l-down', 'high side sinks ↓', [-5.0, 8.0, CUT], T('settle', 'high') - 0.1, T('settle', 'until') - 0.1, 'mid', -4);

    // ---------- payoff
    big('n-45', '45 cm straighter', { x: 0.5, y: 0.1 }, T('payoff', 'straighter') - 0.1, T('payoff', 'but') - 0.1, 0.9);
    label('l-notall', 'but not all the way', { x: 0.5, y: 0.1 }, T('payoff', 'not') - 0.1, T('payoff', 'because') - 0.1, 'mid');
    label('l-just', 'just a tower…', { x: 0.5, y: 0.1 }, T('payoff', 'straight', 1) - 0.1, T('reframe') - 0.2, 'mid');
    big('n-800', '800 years', { x: 0.5, y: 0.1 }, T('reframe', 'eight') - 0.1, LOOP - 0.1, 1.0);
  }

  return {
    update,
    titles: {
      'lucky break': { color: '#7fbf5a', dark: '#3f6f2a' },
      'banana tower': { color: '#ffd23f', dark: '#a87a12' },
      'gentle dig': { color: '#f2a33a', dark: '#9a5a12' },
    },
  };
}
