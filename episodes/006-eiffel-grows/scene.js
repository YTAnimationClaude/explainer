// Episode 006 — The Tower That Grows in Summer.
// The picture comes from Blender (blender/ep006.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const HB = 5.8;
const ZC = CUT - HB;

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    // ---------- hook
    label('l-place', 'Paris, 1889', { x: 0.5, y: 0.1 }, 0.2, T('hook', 'have') - 0.1, 'mid');

    // ---------- a solid tower sinks
    label('l-solid', 'solid iron', [3.2, 14.0, ZC], T('heavy', 'solid') - 0.1, T('heavy', 'sink') - 0.1, 'mid', -4);
    stamp('x-sink', ICON.x, [3.0, 4.5, CUT], T('heavy', 'sink') - 0.1, T('lattice') - 0.1, 0.9);
    label('l-sink', 'sinks!', [3.0, 3.2, CUT], T('heavy', 'sink'), T('lattice') - 0.1, 'mid', -4);

    // ---------- the lattice
    label('l-bars', 'thin iron bars', [-5.0, 7.0, CUT], T('lattice', 'thin') - 0.1, T('lattice', 'mostly') - 0.4, 'mid');
    big('n-air', 'mostly air', { x: 0.5, y: 0.1 }, T('lattice', 'mostly') - 0.1, T('t_lattice') - 0.2, 0.85);

    // ---------- wind and the curve
    label('l-hard', 'strongest wind up high', { x: 0.5, y: 0.1 }, T('wind', 'hardest') - 0.1, T('legs') - 0.2, 'mid');
    stamp('x-bend', ICON.x, [15.5, 27.0, ZC], T('wind', 'bend') - 0.1, T('legs') + 0.6, 1.0);
    label('l-curve', 'curved legs', [-6.4, 10.5, CUT + 0.7], T('legs', 'curve') - 0.1, T('t_legs') + 0.6, 'mid', -4);

    // ---------- rust and paint
    label('l-rust', 'rust', [-5.6, 7.5, CUT], T('rust', 'rust') - 0.1, T('paint') - 0.1, 'mid', -4);
    big('n-seven', 'every 7 years', { x: 0.5, y: 0.1 }, T('paint', 'seven') - 0.1, T('paint', 'sixty') - 0.2, 0.85);
    big('n-sixty', '60 tonnes of paint', { x: 0.5, y: 0.1 }, T('paint', 'sixty') - 0.1, T('t_paint') - 0.1, 0.8);

    // ---------- the summer stretch
    label('l-longer', '↔ a little longer', [-5.4, 6.4, CUT], T('hot', 'every') - 0.1, T('grow') - 0.2, 'mid');
    big('n-grow', '+15 cm', { x: 0.5, y: 0.1 }, T('grow', 'fifteen') - 0.1, T('t_grow') - 0.1, 1.0);
    label('l-lean', 'leans away from the sun', { x: 0.5, y: 0.165 }, T('grow', 'leans') - 0.1, T('t_grow') - 0.1, 'mid');

    // ---------- payoff
    big('n-pieces', '18,000 iron pieces', { x: 0.5, y: 0.1 }, T('payoff', 'eighteen') - 0.1, T('payoff', 'two') - 0.15, 0.8);
    big('n-rivets', '2,500,000 rivets', { x: 0.5, y: 0.1 }, T('payoff', 'two') - 0.1, T('payoff', 'melted') - 0.1, 0.8);
    label('l-melt', 'melted down…', { x: 0.5, y: 0.1 }, T('payoff', 'melted') - 0.1, T('payoff', 'six') - 0.2, 'mid');
    big('n-six', 'only 6 cm deep', { x: 0.5, y: 0.1 }, T('payoff', 'six') - 0.1, T('reframe') - 0.1, 0.85);
  }

  return {
    update,
    titles: {
      lattice: { color: '#b07a4c', dark: '#5a3a22' },
      curve: { color: '#ff9a3c', dark: '#a6541a' },
      'paint coat': { color: '#9a6a42', dark: '#4a2f1c' },
      'summer stretch': { color: '#ffcc3d', dark: '#a87a12' },
    },
  };
}
