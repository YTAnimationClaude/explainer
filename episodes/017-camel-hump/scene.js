// Episode 017 — The Camel's Hump Isn't Water.
// The picture comes from Blender (blender/ep017.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
// The camel stands at x = 0 (its middle plane z = ZC) and faces +x; its head is around (3.95, 6.8).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const ZC = CUT - 2.3;            // the camel's middle plane
const ZF = ZC + 1.2;             // its near side (the X-ray windows)
const HUMP = [-0.35, 4.9, ZF];   // middle of the hump X-ray
const NOSE = [5.2, 6.4, ZC + 0.65];   // middle of the nose X-ray
const EYE = [4.1, 7.0, ZC + 0.6];
const NOSTRIL = [6.05, 6.5, ZC + 0.4];
const POOL = [6.2, 0.0, CUT - 1.35];

const DROP = (s = 1) => `<svg width="${86 * s}" height="${112 * s}" viewBox="0 0 86 112"><path d="M43 8 C58 34 76 52 76 72 A33 33 0 0 1 10 72 C10 52 28 34 43 8 Z" fill="#4fa8ea" stroke="#fff" stroke-width="9" stroke-linejoin="round"/><path d="M43 8 C58 34 76 52 76 72 A33 33 0 0 1 10 72 C10 52 28 34 43 8 Z" fill="none" stroke="#2a3a4a" stroke-width="3"/><ellipse cx="30" cy="70" rx="7" ry="11" fill="#bfe6ff"/></svg>`;
const NO = (inner) => `<div style="position:relative;display:inline-block;padding:0 34px 30px 0">${inner}<div style="position:absolute;right:-6px;bottom:-8px;transform:scale(0.62);transform-origin:100% 100%">${ICON.x}</div></div>`;

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    // ---------- hook: the desert, sand, no water
    label('l-desert', 'the desert', { x: 0.5, y: 0.12 }, T('hook', 'desert') - 0.1, T('hook', 'already') - 0.1, 'mid');
    label('l-sand', 'sand: plenty', [-2.0, -2.6, CUT], T('hook', 'plenty') - 0.1, T('hook', 'no') - 0.1, 'mid', -4);
    stamp('x-water0', NO(DROP(0.9)), { x: 0.5, y: 0.14 }, T('hook', 'water') - 0.1, T('energy') - 0.1, 1.0, 0);

    // ---------- long walks, nothing to eat
    label('l-walks', 'long walks', [1.0, 9.6, ZC], T('energy', 'long') - 0.1, T('energy', 'nothing') - 0.1, 'mid', -4);
    label('l-food', 'no food', { x: 0.5, y: 0.13 }, T('energy', 'nothing') - 0.1, T('fat') - 0.1, 'mid');
    stamp('x-food', ICON.x, { x: 0.5, y: 0.21 }, T('energy', 'nothing') - 0.05, T('fat') - 0.1, 0.8, 0);

    // ---------- the hump is fat, not water; burnt, it goes floppy
    label('l-hump', 'hump', [-0.35, 7.2, ZF], T('fat', 'hump') - 0.1, T('fat', 'fat', 1) - 0.1, 'mid', -4);
    label('l-fat', 'fat', [-0.35, 7.2, ZF], T('fat', 'fat', 1) - 0.1, T('fat', 'when') - 0.1, 'mid', -4);
    stamp('x-water1', NO(DROP(0.8)), [-2.3, 7.3, ZF], T('fat', 'not') - 0.1, T('fat', 'when') - 0.1, 1.0, 0);
    stamp('c-fat', ICON.check, [1.6, 6.6, ZF], T('fat', 'fat', 1) - 0.05, T('fat', 'when') - 0.1, 0.8, 0);
    label('l-nofood', 'no food', [-0.35, 7.4, ZF], T('fat', 'food') - 0.1, T('fat', 'burn') - 0.1, 'mid', -4);
    label('l-burn', 'burns fat', [-0.35, 7.4, ZF], T('fat', 'burn') - 0.1, T('fat', 'floppy') - 0.15, 'mid', -4);
    label('l-floppy', 'floppy!', [-0.35, 6.6, ZF], T('fat', 'floppy') - 0.1, T('t_fat') - 0.1, 'mid', 6);

    // ---------- breathing out loses water
    label('l-breath', 'breath out', [5.9, 8.0, ZC], T('breath', 'breathe') - 0.05, T('nose') - 0.1, 'mid', -4);
    stamp('d-lost', DROP(0.55), [5.0, 5.3, ZC], T('breath', 'lose') - 0.1, T('nose') - 0.1, 1.0, 0);
    label('l-lost', 'water lost', [6.6, 5.2, ZC], T('breath', 'lose') - 0.05, T('nose') - 0.1, 'small', -3);

    // ---------- the nose is a maze that cools the breath and catches the water
    label('l-xnose', 'inside the nose', [5.7, 7.55, NOSE[2]], T('nose', 'nose') - 0.05, T('nose', 'maze') - 0.1, 'mid', -3);
    label('l-maze', 'a maze', [5.7, 7.55, NOSE[2]], T('nose', 'maze') - 0.05, T('nose', 'cools') - 0.1, 'mid', -3);
    label('l-cool', 'cools the breath', [5.7, 7.55, NOSE[2]], T('nose', 'cools') - 0.05, T('nose', 'catches') - 0.1, 'mid', -3);
    label('l-catch', 'catches water', [5.7, 7.55, NOSE[2]], T('nose', 'catches') - 0.05, T('t_nose') - 0.1, 'mid', -3);
    stamp('c-catch', ICON.check, [6.55, 6.95, NOSE[2]], T('nose', 'escape') - 0.1, T('t_nose') - 0.1, 0.7, 0);

    // ---------- sand in the face
    label('l-wind', 'wind ←', [4.6, 9.0, ZC + 1.6], T('sand', 'wind') - 0.05, T('sand', 'face') - 0.1, 'mid', -3);
    stamp('x-face', ICON.x, [6.2, 8.2, ZC + 0.6], T('sand', 'face') - 0.05, T('lids') - 0.1, 0.8, 0);

    // ---------- lashes, the third eyelid, nostrils that close
    label('l-lash', '2 rows of lashes', [4.4, 8.55, EYE[2]], T('lids', 'two') - 0.05, T('lids', 'see') - 0.15, 'mid', -3);
    label('l-third', 'see-through eyelid', [4.4, 8.55, EYE[2]], T('lids', 'see') - 0.05, T('lids', 'nostrils') - 0.3, 'mid', -3);
    label('l-nostril', 'nostrils shut', [5.9, 7.75, NOSTRIL[2]], T('lids', 'close') - 0.1, T('t_lids') - 0.1, 'mid', -3);
    stamp('c-nostril', ICON.check, [6.75, 6.55, NOSTRIL[2]], T('lids', 'close') + 0.05, T('t_lids') - 0.1, 0.7, 0);

    // ---------- the oasis: about 100 litres in 10 minutes
    label('l-oasis', 'water!', [POOL[0], 2.9, POOL[2]], T('payoff', 'water') - 0.05, T('payoff', 'drink') - 0.1, 'mid', -4);
    big('n-100', '100 L', [5.2, 9.8, POOL[2]], T('payoff', 'hundred') - 0.1, T('reframe') - 0.1, 1.1);
    label('l-10', 'in 10 minutes', [5.2, 8.3, POOL[2]], T('payoff', 'ten') - 0.1, T('reframe') - 0.1, 'mid', -3);

    // ---------- reframe: not a water tank, a packed lunch
    stamp('x-tank', NO(DROP(0.8)), [-2.3, 7.3, ZF], T('reframe', 'water') - 0.1, T('reframe', 'packed') - 0.1, 1.0, 0);
    label('l-lunch', 'packed lunch', [-0.35, 7.4, ZF], T('reframe', 'packed') - 0.05, LOOP - 0.1, 'mid', -4);
    stamp('c-lunch', ICON.check, [1.9, 6.6, ZF], T('reframe', 'lunch') - 0.05, LOOP - 0.1, 0.8, 0);
  }

  return {
    update,
    titles: {
      'packed lunch': { color: '#ffd23f', dark: '#a87a12' },
      'water trap': { color: '#4fb3f0', dark: '#1f6fa8' },
      'sand shield': { color: '#f2a33a', dark: '#9a5a12' },
    },
  };
}
