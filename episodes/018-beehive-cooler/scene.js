// Episode 018 — The Beehive Air Conditioner.
// The picture comes from Blender (blender/ep018.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
// The hollow in the trunk spans x = -4.3..4.3, y = 3..15.5; the comb's front face is z = CUT - 1.55 and hangs down to
// y = 5.8; the brood sits low in its middle (around y = 8.3); the door is in the right wall at y = 6.2..7.7; the
// thermometer stands on the cut wood at x = 4.82, y = 9.1..14.6; the winter cluster is centred at (0, 10).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const ZCF = CUT - 1.55;          // comb front
const ZBEE = ZCF + 0.45;         // bees on the comb
const TX = 4.82, TY0 = 9.1, TY1 = 14.6;

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    // ---------- hook: a hollow tree is a ready-made home
    label('l-hollow', 'hollow tree', [0.0, 17.2, CUT], T('hook', 'hollow') - 0.1, T('hook', 'already') - 0.1, 'mid', -4);
    label('l-home', 'home!', [0.0, 12.6, CUT - 1.0], T('hook', 'home') - 0.1, T('wax') - 0.1, 'mid', -4);

    // ---------- wax is precious: lots of honey makes a tiny bit of wax
    label('l-wax', 'wax', [0.95, 10.55, CUT - 0.6], T('wax', 'wax') - 0.05, T('wax', 'eat') - 0.3, 'mid', -4);
    label('l-precious', 'precious!', [0.95, 11.7, CUT - 0.6], T('wax', 'precious') - 0.1, T('wax', 'eat') - 0.3, 'mid', 4);
    label('l-lots', 'lots of honey', [1.4, 10.7, CUT - 0.75], T('wax', 'lot') - 0.1, T('wax', 'make') - 0.1, 'mid', -4);
    label('l-little', 'a tiny bit of wax', [-0.6, 6.3, CUT - 0.4], T('wax', 'little') - 0.1, T('hex', 'build') - 0.3, 'mid', 4);

    // ---------- hexagons: no gaps, most honey, least wax
    label('l-hex', 'hexagons', [0.0, 4.9, ZCF], T('hex', 'hexagons') - 0.1, T('hex', 'fit') - 0.2, 'mid', -4);
    stamp('x-gaps', ICON.x, [-1.85, 11.4, CUT + 0.6], T('hex', 'gaps') - 0.1, T('hex', 'hold') - 0.15, 0.9);
    label('l-gaps', 'gaps', [-1.85, 13.7, CUT + 0.6], T('hex', 'gaps') - 0.1, T('hex', 'hold') - 0.15, 'mid', -4);
    stamp('c-hex', ICON.check, [1.85, 11.4, CUT + 0.6], T('hex', 'gaps') + 0.15, T('hex', 'hold') - 0.15, 0.9);
    label('l-nogaps', 'no gaps', [1.85, 13.7, CUT + 0.6], T('hex', 'no') - 0.1, T('hex', 'hold') - 0.15, 'mid', 4);
    label('l-most', 'most honey', [0.0, 12.9, ZBEE + 0.3], T('hex', 'most') - 0.1, T('t_hex') - 0.45, 'mid', -4);
    label('l-least', 'least wax', [0.0, 4.9, ZCF], T('hex', 'least') - 0.1, T('t_hex') - 0.45, 'mid', 4);

    // ---------- a hot summer day: the babies would cook
    label('l-hot', 'too hot!', [TX - 1.3, TY1 - 0.3, CUT], T('hot', 'hot') - 0.05, T('fan') - 0.1, 'mid', -4);
    label('l-babies', 'babies', [0.0, 4.4, ZCF], T('hot', 'babies') - 0.1, T('fan') - 0.1, 'mid', -4);
    for (let i = 0; i < 3; i++) {
      stamp('h-cook' + i, ICON.arrow('#ff4a3d', i % 2 ? -1 : 1), [-1.3 + 1.3 * i, 10.9, ZBEE + 0.4], T('hot', 'cook') - 0.1 + 0.08 * i, T('fan', 'bees') - 0.1, 0.55, 0);
    }

    // ---------- water, tiny drops, fanning at the door, drying cools the hive
    label('l-water', 'water', [6.4, 10.2, CUT - 0.3], T('fan', 'water') - 0.1, T('fan', 'spread') - 0.05, 'mid', -4);
    label('l-drops', 'tiny drops', [-0.4, 12.8, ZBEE + 0.4], T('fan', 'drops') - 0.15, T('fan', 'line') - 0.1, 'mid', -4);
    label('l-fan', 'fanning!', [6.8, 9.5, CUT], T('fan', 'fan') - 0.1, T('fan', 'drying') - 0.2, 'mid', -4);
    label('l-dry', 'drops dry', [-0.4, 12.8, ZBEE + 0.4], T('fan', 'drying') + 0.25, T('fan', 'cools') - 0.1, 'mid', -4);
    label('l-cool', 'cool', [TX, TY1 + 0.9, CUT], T('fan', 'cools') - 0.1, T('t_fan') - 0.45, 'mid', -4);
    stamp('c-cool', ICON.check, [0.0, 8.3, ZBEE + 0.4], T('fan', 'cools') - 0.05, T('t_fan') - 0.45, 0.9);

    // ---------- winter: the cold could freeze them all
    label('l-freeze', 'freezing!', [TX, TY1 + 0.9, CUT], T('cold', 'freeze') - 0.1, T('huddle', 'huddle') - 0.1, 'mid', -4);
    stamp('x-freeze', ICON.x, [0.0, 10.5, ZBEE + 0.4], T('cold', 'freeze') - 0.05, T('huddle', 'huddle') - 0.1, 0.9);

    // ---------- the heater ball: huddle round the queen, shiver, take turns outside
    label('l-queen', 'queen', [0.0, 13.15, ZBEE + 0.5], T('huddle', 'queen') - 0.1, T('huddle', 'shiver') - 0.1, 'mid', -4);
    label('l-shiver', 'shiver!', [0.0, 13.15, ZBEE + 0.5], T('huddle', 'shiver') - 0.1, T('huddle', 'heat') - 0.15, 'mid', 4);
    label('l-heat', 'heat', [0.0, 13.15, ZBEE + 0.5], T('huddle', 'heat') - 0.1, T('huddle', 'taking') - 0.15, 'mid', -4);
    for (let i = 0; i < 3; i++) {
      stamp('h-heat' + i, ICON.arrow('#ff6a3d', i % 2 ? -1 : 1), [-1.0 + 1.0 * i, 11.9, ZBEE + 1.0], T('huddle', 'heat') - 0.1 + 0.08 * i, T('huddle', 'taking') - 0.15, 0.5, 0);
    }
    stamp('loop-turns', ICON.loop, [0.0, 10.0, ZBEE + 1.0], T('huddle', 'taking') - 0.1, T('t_huddle') - 0.45, 0.95, 0);
    label('l-turns', 'take turns', [0.0, 13.6, ZBEE + 0.5], T('huddle', 'taking') - 0.1, T('t_huddle') - 0.45, 'mid', -4);

    // ---------- payoff: the nursery stays at 35 degrees, just like you
    label('l-nursery', 'nursery', [0.0, 11.25, ZBEE + 0.5], T('payoff', 'nursery') - 0.1, T('reframe') - 0.2, 'mid', -4);
    big('n-35', '35 °C', { x: 0.5, y: 0.13 }, T('payoff', 'thirty') - 0.1, T('reframe') - 0.2, 1.1);
    label('l-you', 'you: 37 °C', [7.4, 3.7, CUT - 1.0], T('payoff', 'just') - 0.05, LOOP - 0.1, 'mid', 4);

    // ---------- reframe: not a nest, a sweet factory with air conditioning
    label('l-nest', 'nest?', [0.0, 16.6, CUT], T('reframe', 'beehive') - 0.05, T('reframe', 'it') - 0.1, 'mid', -4);
    stamp('x-nest', ICON.x, [0.0, 12.4, ZBEE + 0.5], T('reframe', 'isn') - 0.1, T('reframe', 'it') - 0.1, 0.9);
    label('l-factory', 'sweet factory', [0.0, 16.6, CUT], T('reframe', 'sweet') - 0.1, LOOP - 0.1, 'mid', -4);
    label('l-ac', 'air conditioning', [6.8, 9.5, CUT], T('reframe', 'air') - 0.1, LOOP - 0.1, 'mid', 4);
  }

  return {
    update,
    titles: {
      'honeycomb': { color: '#ffb627', dark: '#a8650a' },
      'air conditioner': { color: '#5bc0eb', dark: '#1f6f99' },
      'heater ball': { color: '#ff6a3d', dark: '#9a2f12' },
    },
  };
}
