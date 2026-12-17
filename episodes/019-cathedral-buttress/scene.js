// Episode 019 — The Church With Stone Crutches.
// The picture comes from Blender (blender/ep019.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
// The cathedral is cut across its nave at z = CUT; its end wall (windows, rose) is at z = ZB.
import { popWin, clamp01 } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const ZB = CUT - 24;

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };
    const year = (a, b, t0, t1) => Math.round(a + (b - a) * clamp01((t - t0) / (t1 - t0)));

    // ---------- hook: the dream, and a stack of stone
    label('l-heaven', 'reach for heaven ↑', [0, 36.5, CUT - 4], T('hook', 'heaven') - 0.15, T('hook', 'already') - 0.05, 'mid', -3);
    label('l-stack', 'a stack of stone', [0, 6.2, CUT - 3.2], T('hook', 'stack') - 0.1, T('dark', 'thick') - 0.1, 'mid', -3);

    // ---------- the old way: thick walls, tiny windows, dark
    label('l-thick', 'thick walls', [-5.7, 9.4, CUT], T('dark', 'thick') - 0.05, T('dark', 'tiny') - 0.1, 'mid', -4);
    label('l-tiny', 'tiny windows', [0, 8.6, ZB], T('dark', 'tiny') - 0.05, T('dark', 'inside') - 0.1, 'mid', -3);
    label('l-dark', 'dark inside', [0, 10.0, CUT - 8], T('dark', 'dark') - 0.15, T('arch', 'so') + 0.1, 'mid', -3);
    stamp('x-dark', ICON.x, [3.2, 12.0, CUT - 8], T('dark', 'dark') - 0.1, T('arch', 'so') + 0.1, 0.9);

    // ---------- pointed arches, weight down the ribs
    label('l-pointed', 'pointed arches', [0, 26.4, CUT], T('arch', 'pointed') - 0.1, T('arch', 'push') - 0.2, 'mid', -3);
    label('l-weight', 'weight ↓', [0, 20.6, CUT], T('arch', 'weight') - 0.1, T('arch', 'ribs') - 0.2, 'mid', -3);
    label('l-ribs', 'thin stone ribs', [0, 20.6, CUT], T('arch', 'ribs') - 0.15, T('t_arch') - 0.6, 'mid', -3);
    stamp('c-ribs', ICON.check, [4.6, 23.6, CUT], T('arch', 'ribs') - 0.05, T('t_arch') - 0.6, 0.75);

    // ---------- the roof pushes out, the walls lean
    label('l-heavy', 'heavy stone roof', [0, 30.6, CUT], T('push', 'heavy') - 0.1, T('push', 'thin') - 0.1, 'mid', -3);
    label('l-out', 'pushes out', [0, 23.6, CUT - 1], T('push', 'outward') - 0.1, T('push', 'thin') - 0.1, 'mid', -3);
    stamp('x-fall', ICON.x, [0, 18.5, CUT - 2], T('push', 'fall') - 0.1, T('fly') - 0.1, 1.0);

    // ---------- stone arms outside push back
    label('l-arms', 'stone arms', [7.8, 25.6, CUT], T('fly', 'arms') - 0.1, T('fly', 'push') - 0.1, 'mid', -4);
    stamp('c-back', ICON.check, [0, 18.5, CUT - 2], T('fly', 'push') - 0.05, T('t_fly') - 0.3, 1.0);
    label('l-crutch', 'like crutches', [-7.8, 25.6, CUT], T('fly', 'crutches') - 0.1, T('t_fly') - 0.3, 'mid', 4);

    // ---------- the walls carry nothing: glass
    label('l-carry', 'weight goes outside', [0, 28.6, CUT], T('glass', 'barely') - 0.1, T('glass', 'most') - 0.1, 'mid', -3);
    label('l-glass', 'glass!', [0, 19.0, ZB], T('glass', 'glass') - 0.1, T('windows', 'stained') - 0.1, 'mid', -3);

    // ---------- stained glass, the light pours in
    label('l-stained', 'stained glass', [0, 26.4, CUT], T('windows', 'stained') - 0.1, T('windows', 'light') - 0.1, 'mid', -3);
    label('l-rose', 'rose window', [0, 23.2, ZB], T('windows', 'windows') - 0.05, T('windows', 'light') - 0.1, 'small', 0);
    label('l-every', 'every colour', [0, 26.4, CUT], T('windows', 'every') - 0.1, T('t_windows') - 0.65, 'mid', -3);

    // ---------- two hundred years
    const y0 = T('payoff', 'took'), y1 = T('payoff', 'finished');
    big('n-year', String(year(1220, 1420, y0, y1)), { x: 0.5, y: 0.09 }, y0 - 0.05, T('reframe') - 0.2, 1.0);
    label('l-200', '200 years', { x: 0.5, y: 0.165 }, T('payoff', 'two') - 0.1, T('payoff', 'people') - 0.1, 'mid');
    label('l-never', 'never saw it finished', { x: 0.5, y: 0.165 }, T('payoff', 'never') - 0.1, T('reframe') - 0.2, 'mid');

    // ---------- reframe
    label('l-skel', 'a stone skeleton…', { x: 0.5, y: 0.11 }, T('reframe', 'stone') - 0.1, LOOP - 0.1, 'mid');
    label('l-light', '…made of light', { x: 0.5, y: 0.17 }, T('reframe', 'made') - 0.1, LOOP - 0.1, 'mid');
  }

  return {
    update,
    titles: {
      'pointed arch': { color: '#ffb02e', dark: '#a8620e' },
      'flying buttress': { color: '#7fbf5a', dark: '#3f6f2a' },
      'wall of light': { color: '#5bb8f0', dark: '#2a5f9a' },
    },
  };
}
