// Episode 012 — The Well With 3,500 Steps (Chand Baori).
// The picture comes from Blender (blender/ep012.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    // ---------- hook: a desert village, a well with water at the bottom
    label('l-place', 'Rajasthan, India', { x: 0.5, y: 0.1 }, 0.3, T('hook', 'have') - 0.1, 'mid');
    label('l-water', 'water', [3.2, -15.5, CUT], T('hook', 'water') - 0.1, T('drop', 'sinks') - 0.1, 'mid', -4);

    // ---------- dry season: the water sinks, the rope is too short
    big('n-dry', 'dry season', { x: 0.5, y: 0.12 }, T('drop', 'dry') - 0.1, T('drop', 'rope') - 0.2, 0.9);
    label('l-sinks', 'sinks ↓', [3.4, -17.0, CUT], T('drop', 'sinks') - 0.1, T('drop', 'rope') - 0.1, 'mid', -4);
    stamp('x-rope', ICON.x, [1.0, -7.1, CUT - 1.15], T('drop', 'too') - 0.1, T('steps', 'dig') - 0.1, 0.9);
    label('l-rope', 'rope too short', [0.0, -3.6, CUT], T('drop', 'rope') - 0.1, T('steps', 'dig') - 0.1, 'mid', -4);

    // ---------- dig it wider, line the wall with stairs
    label('l-wider', '← wider →', [0.0, -3.0, CUT], T('steps', 'wider') - 0.1, T('steps', 'line') - 0.1, 'mid');
    label('l-stairs', 'stairs', [-11.5, -6.0, CUT + 0.5], T('steps', 'stairs') - 0.1, T('steps', 'walk') - 0.4, 'mid', -4);
    stamp('c-water', ICON.check, [-0.8, -15.0, CUT], T('steps', 'wherever') - 0.1, T('t_steps') - 0.2, 0.9);

    // ---------- everyone at once: a jam on the one staircase
    label('l-all', 'everyone at once', [-14.5, 3.0, CUT - 4.0], T('crowd', 'needs') - 0.1, T('zigzag', 'build') - 0.2, 'mid', -4);
    stamp('x-jam', ICON.x, [-11.0, -3.5, CUT], T('crowd', 'same') - 0.1, T('zigzag', 'build') - 0.1, 1.0);

    // ---------- thousands of zigzag steps on three sides
    big('n-steps', 'thousands of steps', { x: 0.5, y: 0.12 }, T('zigzag', 'thousands') - 0.1, T('zigzag', 'three') - 0.2, 0.85);
    big('n-sides', '3 sides', { x: 0.5, y: 0.12 }, T('zigzag', 'three') - 0.1, T('zigzag', 'hundreds') - 0.2, 0.9);
    stamp('c-once', ICON.check, [9.0, -4.0, CUT], T('zigzag', 'up') - 0.1, T('t_zigzag') - 0.1, 1.0);

    // ---------- hot on top, cool at the bottom
    big('n-45', '45 °C', { x: 0.5, y: 0.12 }, T('heat', 'forty') + 0.05, T('cool', 'go') - 0.1, 1.1);
    label('l-shade', 'shade', [-1.5, -13.0, CUT - 3.0], T('cool', 'shaded') - 0.1, T('cool', 'water') - 0.1, 'mid', -4);
    label('l-air', 'cool air', [0.0, -24.2, CUT], T('cool', 'cools') - 0.1, T('cool', 'several') - 0.1, 'mid', -4);
    stamp('c-cool', ICON.check, [5.8, -15.0, CUT + 0.9], T('cool', 'cooler') - 0.1, T('t_cool') - 0.1, 0.9);

    // ---------- payoff
    label('l-name', 'Chand Baori', { x: 0.5, y: 0.1 }, T('t_cool') + 2.7, T('payoff', 'thirty') - 0.15, 'mid');
    big('n-3500', '~3,500 steps', { x: 0.5, y: 0.12 }, T('payoff', 'thirty') - 0.1, T('payoff', 'thirteen') - 0.15, 1.0);
    big('n-13', '13 floors', { x: 0.5, y: 0.12 }, T('payoff', 'thirteen') - 0.1, T('payoff', 'more') - 0.15, 1.0);
    big('n-1000', '1,000+ years', { x: 0.5, y: 0.12 }, T('payoff', 'more') - 0.1, T('reframe') - 0.15, 1.0);

    // ---------- reframe: not a well, an upside-down palace
    stamp('x-well', ICON.x, [0.0, -16.0, CUT], T('reframe', 'isn') - 0.1, T('reframe', 'upside') - 0.2, 1.0);
    label('l-palace', 'upside-down palace', [0.0, 27.0, CUT], T('reframe', 'palace') - 0.1, LOOP - 0.1, 'mid', -3);
  }

  return {
    update,
    titles: {
      'staircase well': { color: '#f2a33a', dark: '#9a5a12' },
      'zigzag': { color: '#e85a8a', dark: '#8f2a52' },
      'cool room': { color: '#5bc0eb', dark: '#2a6f9a' },
    },
  };
}
