// Episode 013 — How a Submarine Sinks and Rises.
// The picture comes from Blender (blender/ep013.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT, sea surface y = 0).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const FLOAT = -0.9;     // hull centre when floating
const DEEP1 = -15;      // where it waits before blowing the tanks
const DEEP2 = -32;      // the deep dive
const YD = -21;         // the square and the circle

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    // ---------- hook: the sea, and a boat
    label('l-sea', 'the sea', [8.0, -8.0, CUT], T('hook', 'sea') - 0.1, T('hook', 'already') - 0.1, 'mid', -4);
    label('l-boat', 'a boat', [0.0, FLOAT + 6.6, CUT], T('hook', 'boat') - 0.1, T('floats', 'floats') - 0.2, 'mid', -4);

    // ---------- a boat floats
    label('l-floats', 'floats', [0.0, FLOAT - 3.4, CUT], T('floats', 'floats') - 0.1, T('tanks') - 0.1, 'mid');
    stamp('a-float1', ICON.arrow('#3cc24f', 0.6), [-4.5, FLOAT - 3.6, CUT], T('floats', 'floats') - 0.05, T('tanks') - 0.1, 0.55, 0);
    stamp('a-float2', ICON.arrow('#3cc24f', 0.6), [4.5, FLOAT - 3.6, CUT], T('floats', 'floats') + 0.05, T('tanks') - 0.1, 0.55, 0);

    // ---------- tanks, valves, seawater, heavy
    label('l-tank1', 'tank', [-3.5, FLOAT + 2.9, CUT], T('tanks', 'tanks') - 0.1, T('tanks', 'open') - 0.1, 'mid', -4);
    label('l-tank2', 'tank', [3.5, FLOAT + 2.9, CUT], T('tanks', 'tanks'), T('tanks', 'open') - 0.1, 'mid', 4);
    label('l-empty', 'empty', [0.0, FLOAT - 3.2, CUT], T('tanks', 'empty') - 0.1, T('tanks', 'open') - 0.1, 'small');
    label('l-valve', 'valves open', [3.6, FLOAT + 4.6, CUT], T('tanks', 'valves') - 0.1, T('tanks', 'heavy') - 0.1, 'small', -4);
    label('l-water', 'seawater in', [-3.6, FLOAT + 4.4, CUT], T('tanks', 'seawater') - 0.1, T('tanks', 'heavy') - 0.1, 'mid', 4);
    label('l-heavy', 'heavy ↓', [0.0, FLOAT + 6.0, CUT], T('tanks', 'heavy') - 0.05, T('t_tanks') - 0.45, 'mid');

    // ---------- now come back up
    label('l-up', 'back up?', [0.0, DEEP1 + 6.4, CUT], T('up', 'need') - 0.1, T('air', 'blast') - 0.1, 'mid', -4);
    stamp('a-up', ICON.arrow('#3cc24f', 0.6), [-5.0, DEEP1 + 5.4, CUT], T('up', 'up') - 0.1, T('air', 'blast') - 0.1, 0.6, 0);

    // ---------- compressed air pushes the water out
    label('l-air', 'compressed air', [0.0, DEEP1 - 3.6, CUT], T('air', 'compressed') - 0.1, T('air', 'push') - 0.1, 'mid');
    label('l-out', 'water out', [0.0, DEEP1 - 3.6, CUT], T('air', 'push') - 0.05, T('air', 'submarine') - 0.1, 'mid');
    label('l-rise', 'up like a bubble', { x: 0.5, y: 0.13 }, T('air', 'rises') - 0.1, T('t_air') - 0.45, 'mid');

    // ---------- deep water squeezes: every 10 m another sky
    const marks = [T('squeeze', 'every', 1), T('squeeze', 'ten'), T('squeeze', 'metres') + 0.15, T('squeeze', 'down')];
    marks.forEach((m, k) => label('l-d' + k, `${10 * (k + 1)} m`, [-12.2, -10 * (k + 1) + 1.8, CUT], m, T('squeeze', 'weight') - 0.25, 'mid'));
    label('l-squeeze', 'squeeze!', { x: 0.5, y: 0.13 }, T('squeeze', 'squeezes') + 0.1, T('squeeze', 'every', 1) - 0.1, 'mid');
    big('n-sky', '+1 sky<small>of weight every 10 m</small>', { x: 0.5, y: 0.13 }, T('squeeze', 'sky') - 0.1, T('round') - 0.1, 0.9);

    // ---------- square box vs round tube
    label('l-box', 'box', [-5.6, YD - 5.0, CUT], T('round', 'make') - 0.05, T('round', 'circle') - 0.1, 'mid', -4);
    label('l-round', 'round', [5.6, YD - 5.0, CUT], T('round', 'round') - 0.05, T('round', 'circle') - 0.1, 'mid', 4);
    label('l-even', 'even push', [5.6, YD - 5.0, CUT], T('round', 'evenly') - 0.05, T('t_round') - 0.1, 'mid', 4);
    stamp('x-box', ICON.x, [-5.6, YD, CUT], T('round', 'evenly') - 0.05, T('payoff', 'submarines') - 0.1, 1.0);
    stamp('c-round', ICON.check, [5.6, YD, CUT], T('round', 'around') - 0.1, T('payoff', 'submarines') - 0.1, 1.0);

    // ---------- months under water, oxygen from seawater
    big('n-months', 'months', { x: 0.5, y: 0.13 }, T('payoff', 'underwater') - 0.1, T('payoff', 'make') - 0.2, 1.0);
    label('l-o2', 'seawater → O₂', [-3.6, DEEP2 + 5.0, CUT], T('payoff', 'oxygen') - 0.1, T('reframe') - 0.1, 'mid', -4);

    // ---------- not a boat: a fish with lungs of air
    stamp('x-boat', ICON.x, [-3.5, DEEP2, CUT], T('reframe', 'boat') - 0.1, T('reframe', 'fish') - 0.1, 1.0);
    stamp('c-fish', ICON.check, [4.6, DEEP2 + 9.6, CUT + 1], T('reframe', 'fish') - 0.05, T('reframe', 'lungs') + 0.05, 0.9);
    label('l-lungs', 'lungs of air', { x: 0.5, y: 0.13 }, T('reframe', 'lungs') - 0.1, LOOP - 0.1, 'mid');
  }

  return {
    update,
    titles: {
      'ballast tank': { color: '#4aa3f0', dark: '#1f4f8a' },
      'air push': { color: '#8fe0ff', dark: '#2f7fa8' },
      'pressure hull': { color: '#ff7a45', dark: '#a8361a' },
    },
  };
}
