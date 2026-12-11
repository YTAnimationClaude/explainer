// Episode 007 — Why an Igloo Is Warm.
// The picture comes from Blender (blender/ep007.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const R = 4.0, HD = 4.5;

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    label('l-place', 'the Arctic', { x: 0.5, y: 0.1 }, 0.2, T('hook', 'have') - 0.1, 'mid');
    label('l-freeze', 'freezing', { x: 0.5, y: 0.14 }, T('cold', 'freezing') - 0.1, T('cold', 'so') - 0.1, 'mid', -4);
    label('l-trapped', 'trapped air', [-3.7, 3.1, CUT + 0.1], T('air', 'trapped') - 0.1, T('air', 'best') - 0.4, 'mid');

    stamp('x-fall', ICON.x, [0, HD + 2.2, CUT], T('build', 'fall') - 0.1, T('spiral') - 0.1, 1.0);
    label('l-slant', 'slanted', [-2.6, 4.0, CUT + 0.2], T('spiral', 'slant') - 0.1, T('spiral', 'rising') - 0.4, 'mid', -8);
    label('l-key', 'last block', [1.8, HD + 1.8, CUT], T('spiral', 'last') - 0.1, T('t_spiral') - 0.1, 'mid', -4);

    label('l-warmout', 'warm air out!', [R + 3.2, 3.4, CUT + 0.3], T('door', 'warm') - 0.1, T('tunnel') - 0.1, 'mid', -4);
    label('l-lower', 'lower than the floor', [7.0, -2.5, CUT + 0.3], T('tunnel', 'lower') - 0.1, T('tunnel', 'cold') - 0.1, 'mid');
    label('l-sinks', 'cold air sinks', [7.0, 2.6, CUT + 0.3], T('tunnel', 'heavy') - 0.1, T('t_tunnel') - 0.1, 'mid');

    label('l-rises', 'warm air rises', [-0.6, 4.0, CUT + 0.4], T('bench', 'warm') - 0.1, T('bench', 'hole') - 0.1, 'mid');
    label('l-vent', 'air hole', [1.9, HD + 1.6, CUT], T('bench', 'hole') - 0.1, T('t_bench') - 0.1, 'mid', -4);

    big('n-out', '−40°C', { x: 0.5, y: 0.11 }, T('payoff', 'minus') - 0.1, T('reframe') - 0.1, 0.9);
    label('l-out', 'outside', { x: 0.5, y: 0.18 }, T('payoff', 'outside') - 0.1, T('reframe') - 0.1, 'mid');
    big('n-in', '≈ 0°C', [0.4, 3.3, CUT + 0.4], T('payoff', 'zero') - 0.1, T('reframe') - 0.1, 0.8);
    label('l-in', 'inside', [0.4, 4.6, CUT + 0.4], T('payoff', 'inside') - 0.1, T('reframe') - 0.1, 'mid');
  }

  return {
    update,
    titles: {
      'snow blanket': { color: '#dff0ff', dark: '#5a7f9e' },
      spiral: { color: '#bfe3f2', dark: '#3f6f8e' },
      'cold trap': { color: '#4fa6e8', dark: '#1f5f94' },
      'warm shelf': { color: '#ff9a3c', dark: '#a6541a' },
    },
  };
}
