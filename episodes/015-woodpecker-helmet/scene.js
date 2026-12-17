// Episode 015 — The Woodpecker's Crash Helmet.
// The picture comes from Blender (blender/ep015.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
// The trunk's cut face is x = -3.5..3.5; the woodpecker clings to its right side, its head centre at (4.9, 13.05).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const HX = 4.92, HY = 13.05;     // head centre
const BX = 3.62, BY = 13.0;      // beak tip

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    // ---------- hook: bugs inside a tree, and a hammer
    label('l-bugs', 'bugs', [-1.6, 15.4, CUT], T('hook', 'bugs') - 0.05, T('hook', 'already') - 0.2, 'mid', -4);
    label('l-hammer', 'hammer', [BX - 0.4, BY + 1.7, CUT + 0.5], T('hook', 'hammer') - 0.1, T('hook', 'face') - 0.1, 'mid', -4);
    label('l-face', 'your face!', [BX - 0.4, BY + 1.7, CUT + 0.5], T('hook', 'face') - 0.05, T('shake') - 0.1, 'mid', -4);

    // ---------- thousands of hits would rattle the brain
    big('n-1000', '1000s<small>of hits a day</small>', { x: 0.5, y: 0.12 }, T('shake', 'thousands') - 0.1, T('shake', 'rattle') - 0.2, 0.9);
    stamp('x-brain', ICON.x, [HX + 1.05, HY + 0.95, CUT + 0.6], T('shake', 'brain') - 0.1, T('skull', 'skull') + 0.2, 0.8);

    // ---------- the crash helmet: spongy bone, a small tight brain
    label('l-sponge', 'spongy bone', [HX - 0.2, HY + 1.25, CUT + 0.6], T('skull', 'spongy') - 0.1, T('skull', 'and') - 0.05, 'mid', -4);
    label('l-small', 'small brain', [HX - 0.2, HY + 1.25, CUT + 0.6], T('skull', 'small') - 0.1, T('skull', 'so', 1) - 0.1, 'mid', -4);
    label('l-tight', 'packed tight', [HX + 0.1, HY - 2.1, CUT + 0.6], T('skull', 'packed') - 0.1, T('skull', 'so', 1) - 0.1, 'small', 4);
    label('l-slosh', 'no slosh', [HX - 0.2, HY + 1.25, CUT + 0.6], T('skull', 'slosh') - 0.15, T('t_skull') - 0.45, 'mid', -4);
    stamp('c-brain', ICON.check, [HX + 1.05, HY + 0.95, CUT + 0.6], T('skull', 'slosh') - 0.1, T('t_skull') - 0.45, 0.8);

    // ---------- the bugs hide deep in their tunnels
    label('l-deep', 'deep tunnel', [0.6, 13.4, CUT], T('deep', 'deep') - 0.1, T('tongue') - 0.1, 'mid', -4);
    label('l-grub', 'grub', [-1.6, 12.2, CUT], T('deep', 'bugs') - 0.1, T('tongue') - 0.1, 'small', 4);

    // ---------- the tongue wraps round the skull, the barbed tip harpoons the grub
    label('l-tongue', 'tongue', [HX + 0.1, HY + 1.25, CUT + 0.6], T('tongue', 'tongue') - 0.05, T('tongue', 'and') - 0.2, 'mid', -4);
    label('l-wraps', 'wraps round the skull', [HX - 0.1, HY - 2.1, CUT + 0.6], T('tongue', 'wraps') - 0.05, T('tongue', 'and') - 0.2, 'small', 3);
    label('l-barbs', 'tiny barbs', [-0.6, 13.0, CUT], T('tongue', 'barbs') - 0.1, T('tongue', 'harpoon') - 0.05, 'mid', -4);
    label('l-harpoon', 'harpoon!', [0.8, 13.4, CUT], T('tongue', 'harpoon') - 0.05, T('t_tongue') - 0.45, 'mid', -4);

    // ---------- hang on: two toes forward, two back, the tail like a stool leg
    label('l-hang', 'hang on!', [2.9, 14.0, CUT], T('grip', 'side') - 0.1, T('toes') - 0.2, 'mid', -4);
    label('l-fwd', '2 toes ↑', [2.6, 11.8, CUT], T('toes', 'forward') - 0.1, T('t_toes') - 0.45, 'mid', -3);
    label('l-back', '2 toes ↓', [2.6, 10.45, CUT], T('toes', 'back') - 0.1, T('t_toes') - 0.45, 'mid', -3);
    label('l-tail', 'stiff tail', [2.6, 8.4, CUT], T('toes', 'tail') - 0.1, T('t_toes') - 0.45, 'mid', -3);

    // ---------- payoff: twenty a second, and nobody is quite sure how
    big('n-20', '20<small>pecks a second</small>', { x: 0.5, y: 0.12 }, T('payoff', 'twenty') - 0.1, T('payoff', 'scientists') - 0.15, 1.0);
    label('q-1', '?', [HX + 1.0, HY + 1.0, CUT + 0.6], T('payoff', 'argue') - 0.1, T('reframe') - 0.1, 'big', 8);
    label('q-2', '?', [HX - 0.3, HY + 1.35, CUT + 0.6], T('payoff', 'exactly') - 0.1, T('reframe') - 0.1, 'big', -8);

    // ---------- reframe
    stamp('x-beak', ICON.x, [BX - 0.2, BY + 1.3, CUT + 0.6], T('reframe', 'isn') - 0.05, T('reframe', 'it') - 0.1, 0.75);
    label('l-jack', 'jackhammer', [BX - 0.3, BY + 1.5, CUT + 0.6], T('reframe', 'jackhammer') - 0.1, LOOP - 0.1, 'mid', -4);
    label('l-belt', 'seatbelt', [5.9, 13.0, CUT + 0.8], T('reframe', 'seatbelt') - 0.05, LOOP - 0.1, 'mid', 4);
  }

  return {
    update,
    titles: {
      'crash helmet': { color: '#ff5a4f', dark: '#9a231c' },
      'harpoon tongue': { color: '#f2708c', dark: '#9a2f4a' },
      'tripod': { color: '#ffd23f', dark: '#a87a12' },
    },
  };
}
