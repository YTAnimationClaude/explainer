// Episode 004 — The Pyramid's Secret Tricks.
// The picture comes from Blender (blender/ep004.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const Z = CUT + 0.2;
const KC = [0.45, 4.75, Z];       // King's Chamber
const ASC = [-4.6, 1.05, Z];      // middle of the ascending passage

const CAR = (c) => `<svg width="120" height="64" viewBox="0 0 120 64"><g stroke="#2e2218" stroke-width="5" stroke-linejoin="round">
  <path d="M8 44 V30 Q10 24 18 23 L34 21 L46 8 H82 L98 22 Q112 24 112 34 V44 Z" fill="${c}"/>
  <path d="M50 13 H64 V22 H41 Z M70 13 H80 L92 22 H70 Z" fill="#dff1ff"/>
  <circle cx="32" cy="46" r="10" fill="#3a3a44"/><circle cx="90" cy="46" r="10" fill="#3a3a44"/></g></svg>`;
const LOCK = `<svg width="110" height="130" viewBox="0 0 110 130"><g stroke="#2e2218" stroke-width="7" stroke-linejoin="round">
  <path d="M28 58 V38 a27 27 0 0 1 54 0 V58" fill="none" stroke-linecap="round"/>
  <rect x="10" y="56" width="90" height="66" rx="12" fill="#f2c230"/>
  <path d="M55 80 v18" stroke-linecap="round"/><circle cx="55" cy="80" r="6" fill="#2e2218"/></g></svg>`;
const STAR = `<svg width="60" height="60" viewBox="0 0 60 60"><path d="M30 2 L36 24 L58 30 L36 36 L30 58 L24 36 L2 30 L24 24 Z"
  fill="#fffbe6" stroke="#e8c33a" stroke-width="3" stroke-linejoin="round"/></svg>`;

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.1, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    // ---------- a block weighs as much as two cars; the sledge digs in
    stamp('car1', CAR('#ff6b3d'), { x: 0.3, y: 0.22 }, T('heavy', 'two') - 0.1, T('heavy', 'sledge') - 0.1, 2.3, 0);
    stamp('car2', CAR('#35a9f2'), { x: 0.7, y: 0.22 }, T('heavy', 'cars') - 0.1, T('heavy', 'sledge') - 0.1, 2.3, 0);
    label('l-tonnes', 'about 2.5 tonnes', { x: 0.5, y: 0.31 }, T('heavy', 'cars'), T('heavy', 'sledge') - 0.1, 'mid');
    stamp('x-dig', ICON.x, { x: 0.68, y: 0.36 }, T('heavy', 'digs') - 0.1, T('wet', 'water') - 0.1, 0.9);
    label('l-stuck', 'stuck!', { x: 0.68, y: 0.42 }, T('heavy', 'digs'), T('wet', 'water') - 0.1, 'mid', -4);

    // ---------- wet sand
    label('l-water', 'water', { x: 0.62, y: 0.33 }, T('wet', 'water') - 0.1, T('wet', 'firm') - 0.1, 'mid');
    stamp('ok-firm', ICON.check, { x: 0.5, y: 0.3 }, T('wet', 'firm') - 0.1, T('wet', 'half') - 0.2, 0.9, 0);
    big('n-half', '½ the pullers', { x: 0.5, y: 0.26 }, T('wet', 'half') - 0.1, T('t_wet') - 0.2, 0.8);

    // ---------- the straight ramp outgrows the pyramid
    label('l-ramp', 'straight ramp', { x: 0.62, y: 0.3 }, T('high', 'straight') - 0.1, T('high', 'soon') - 0.2, 'mid');
    label('l-bigger', 'longer than the pyramid!', { x: 0.5, y: 0.25 }, T('high', 'bigger') - 0.1, T('ramp') - 0.1, 'mid');

    // ---------- the ramp hidden inside
    label('l-think', 'some scientists think', { x: 0.5, y: 0.22 }, T('ramp', 'scientists') - 0.1, T('ramp', 'winding') - 0.1, 'small');
    label('l-inner', 'ramp inside', { x: 0.5, y: 0.27 }, T('ramp', 'inside') - 0.1, T('t_ramp') - 0.2, 'mid');

    // ---------- gold and robbers
    label('l-gold', 'gold', [KC[0] - 0.6, KC[1] + 2.0, Z], T('rob', 'gold') - 0.1, T('plug') - 0.1, 'mid', -4);
    label('l-robbers', 'robbers', [-14.2, 3.0, CUT - 1], T('rob', 'robbers') - 0.1, T('plug') - 0.1, 'mid', -4);

    // ---------- the plugs
    label('l-granite', 'granite plugs', [ASC[0] - 0.8, ASC[1] + 1.4, Z], T('plug', 'granite') - 0.1, T('t_plug') + 0.9, 'mid');
    stamp('lock', LOCK, [ASC[0] - 2.0, ASC[1] + 3.4, Z], T('plug', 'jam') - 0.1, T('t_plug') + 0.9, 1.8, -8);

    // ---------- the white coat
    label('l-lime', 'polished white limestone', { x: 0.5, y: 0.2 }, T('shine', 'white') - 0.1, T('t_shine') - 0.2, 'mid');
    for (let i = 0; i < 4; i++) {
      const k = popWin(t, T('shine', 'shining') - 0.1 + i * 0.25, T('t_shine') + 0.6, 0.25);
      const tw = 0.75 + 0.25 * Math.sin(t * 9 + i * 1.7);
      const at = [[5.5, 8.2, CUT - 2], [8.6, 4.4, CUT - 3], [2.4, 11.8, CUT - 1], [-4.0, 9.0, CUT - 1.6]][i];
      if (k > 0) ui.tag('star' + i, STAR, at, { cls: 'icon', s: k * tw * 1.9, rot: t * 20 });
    }

    // ---------- payoff
    big('n-blocks', '2,300,000', { x: 0.5, y: 0.17 }, T('payoff', 'million') - 0.1, T('payoff', 'almost') - 0.1, 1.0);
    label('l-blocks', 'blocks', { x: 0.5, y: 0.235 }, T('payoff', 'blocks') - 0.1, T('payoff', 'almost') - 0.1, 'mid');
    big('n-years', '~3,800 years', { x: 0.5, y: 0.17 }, T('payoff', 'thousand') - 0.1, T('reframe') - 0.1, 0.9);
    label('l-tallest', 'tallest building on Earth', { x: 0.5, y: 0.235 }, T('payoff', 'tallest') - 0.1, T('reframe') - 0.1, 'mid');

    // ---------- reframe: a safe the size of a mountain
    stamp('lock2', LOCK, [ASC[0] - 2.0, ASC[1] + 3.4, Z], T('reframe', 'safe') - 0.1, LOOP - 0.1, 2.0, -8);
  }

  return {
    update,
    titles: {
      'wet sand': { color: '#c98a4b', dark: '#7a4b22' },
      'secret ramp': { color: '#ff9a3c', dark: '#a6541a' },
      plug: { color: '#c48f86', dark: '#6e3f3a' },
      'white coat': { color: '#f4f0e6', dark: '#7d7466' },
    },
  };
}
