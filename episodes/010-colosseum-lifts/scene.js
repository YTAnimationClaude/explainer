// Episode 010 — The Colosseum's Secret Elevators.
// The picture comes from Blender (blender/ep010.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const Z0 = CUT - 3;
// a point on the outer wall at angle th (s = 1), pushed `off` out from it
const wall = (th, y, off = 0) => {
  const a = 20, b = 16.6, c = Math.cos(th), s = Math.sin(th);
  const nx = b * c, nz = a * s, ln = Math.hypot(nx, nz);
  return [a * c + off * nx / ln, y, Z0 + b * s + off * nz / ln];
};
const ARCH = k => 2 * Math.PI * k / 80 + Math.PI / 80;

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    // ---------- hook
    label('l-place', 'Rome, 80 AD', { x: 0.5, y: 0.1 }, 0.2, T('hook', 'already') - 0.1, 'mid');
    label('l-arena', 'arena', [0.0, 0.6, Z0 + 2.5], T('hook', 'arena') - 0.1, T('boring') + 0.2, 'mid', -4);

    // ---------- boring
    label('l-gate', 'gate', [-6.6, 3.2, Z0 - 3.8], T('boring', 'gate') - 0.1, T('under') - 0.1, 'mid', -4);
    stamp('x-boring', ICON.x, [-2.0, 3.8, Z0 + 1.0], T('boring', 'boring') - 0.1, T('under') - 0.1, 1.0);

    // ---------- the hypogeum
    label('l-under', 'under the floor', [0.0, -0.3, CUT], T('under', 'under') - 0.1, T('under', 'tunnels') - 0.1, 'mid', -4);
    label('l-tunnels', 'tunnels', [-5.6, -3.2, CUT - 3.6], T('under', 'tunnels') - 0.1, T('lift') - 0.1, 'small', -4);
    label('l-cages', 'cages', [-4.3, -4.0, CUT - 1.9], T('under', 'cages') - 0.1, T('lift') - 0.1, 'small', -4);
    big('n-dark', 'in the dark', { x: 0.5, y: 0.12 }, T('under', 'hidden') - 0.1, T('lift') - 0.1, 0.8);

    // ---------- the lift
    label('l-lift', 'wooden lift', [1.5, -0.9, CUT - 1.5], T('lift', 'elevators') - 0.1, T('lift', 'men') - 0.1, 'mid', -4);
    label('l-wheel', 'capstan', [4.6, -3.4, CUT - 1.9], T('lift', 'giant') - 0.1, T('lift', 'ropes') - 0.1, 'mid', -4);
    label('l-ropes', 'ropes pull ↑', [1.5, -1.0, CUT - 0.5], T('lift', 'ropes') - 0.1, T('lift', 'trapdoor') - 0.1, 'mid', -4);
    label('l-trap', 'trapdoor', [-1.2, 1.0, CUT - 1.5], T('lift', 'trapdoor') - 0.1, T('t_lift') - 0.4, 'mid', -4);

    // ---------- the sun
    big('n-50k', '50,000 people', { x: 0.5, y: 0.12 }, T('sun', 'people') - 0.1, T('sun', 'bake') - 0.2, 0.9);
    stamp('h-1', ICON.arrow('#ff6b3d', 1), [-8.0, 9.0, Z0 - 8.0], T('sun', 'bake') - 0.3, T('roof', 'cloth') - 0.1, 0.8, 0);
    stamp('h-2', ICON.arrow('#ff6b3d', -1), [0.0, 11.5, Z0 - 12.0], T('sun', 'bake') - 0.15, T('roof', 'cloth') - 0.1, 0.8, 0);
    stamp('h-3', ICON.arrow('#ff6b3d', 1), [8.0, 9.0, Z0 - 8.0], T('sun', 'bake') - 0.0, T('roof', 'cloth') - 0.1, 0.8, 0);
    label('l-bake', 'too hot!', [0.0, 4.5, Z0 + 1.0], T('sun', 'bake') - 0.1, T('roof') - 0.1, 'mid', -4);

    // ---------- the cloth roof
    label('l-sailors', 'sailors', [-18.6, 17.4, CUT - 0.9], T('roof', 'sailors') - 0.1, T('roof', 'pull') - 0.1, 'mid', -4);
    label('l-cloth', 'cloth roof', [0.0, 15.0, Z0 - 10.0], T('roof', 'cloth') - 0.1, T('t_roof') - 0.4, 'mid', -4);
    label('l-shade', 'shade', [0.0, 5.0, Z0 + 1.0], T('roof', 'on') - 0.1, T('t_roof') - 0.4, 'small', -4);

    // ---------- one door, eighty arches
    stamp('x-door', ICON.x, wall(ARCH(41), 5.2, 1.0), T('exit', 'squeeze') - 0.1, T('doors') - 0.1, 1.0);
    label('l-one', 'one door?', wall(ARCH(41), 6.8, 1.0), T('exit', 'one') - 0.1, T('doors') - 0.1, 'mid', -4);
    big('n-80', '80 arches', { x: 0.5, y: 0.12 }, T('doors', 'eighty') - 0.1, T('doors', 'ticket') - 0.1, 1.0);
    // one number only: the arches near the label sit edge-on in this shot, so five numbers piled up into one blob
    label('l-n43', 'arch 44 ↓', wall(ARCH(43), 4.6, 0.4), T('doors', 'every') - 0.1, T('t_doors') - 0.4, 'mid', -4);
    label('l-ticket', 'your ticket: 44', { x: 0.5, y: 0.13 }, T('doors', 'ticket') - 0.1, T('t_doors') - 0.4, 'mid');

    // ---------- payoff and reframe
    big('n-15', '~15 minutes', { x: 0.5, y: 0.12 }, T('payoff', 'fifteen') - 0.1, T('payoff', 'faster') - 0.1, 1.0);
    label('l-faster', 'faster than many stadiums', { x: 0.5, y: 0.12 }, T('payoff', 'faster') - 0.1, T('reframe') - 0.1, 'mid');
    big('n-machine', 'a stage machine', { x: 0.5, y: 0.12 }, T('reframe', 'giant') - 0.1, LOOP - 0.1, 0.9);
  }

  return {
    update,
    titles: {
      'surprise lift': { color: '#f2a33a', dark: '#9a5a12' },
      'sky sail': { color: '#e0624a', dark: '#8a2e1e' },
      'numbered door': { color: '#5bc0eb', dark: '#2a6f8f' },
    },
  };
}
