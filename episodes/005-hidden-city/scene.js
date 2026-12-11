// Episode 005 — The City Under Your Feet (Derinkuyu).
// The picture comes from Blender (blender/ep005.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const Z = CUT + 0.2;
const FY = (k) => -3.0 - 3.0 * k;   // floor of level k (as in ep005.py)
const SHX = 8.6;                    // the air shaft
const WELLX = -1.6;

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    // ---------- hook: a cellar in soft rock
    label('l-place', 'Cappadocia, Turkey', { x: 0.5, y: 0.12 }, 0.2, T('hook', 'have') - 0.1, 'small');

    // ---------- raiders find the cellar
    label('l-raiders', 'raiders!', [-7.5, 2.9, CUT - 1], T('raid', 'raiders') - 0.1, T('raid', 'find') - 0.1, 'mid', -4);
    label('l-found', 'found you!', [-1.0, 2.6, CUT - 1], T('raid', 'find'), T('deep') - 0.1, 'mid', -4);

    // ---------- floor under floor
    label('l-stable', 'stable', [1.4, FY(1) + 1.95, Z], T('deep', 'stables') - 0.1, T('deep', 'kitchens') + 0.3, 'mid');
    label('l-kitchen', 'kitchen', [-1.6, FY(2) + 1.95, Z], T('deep', 'kitchens') - 0.1, T('deep', 'wine') + 0.3, 'mid');
    label('l-wine', 'wine press', [-2.6, FY(3) + 2.05, Z], T('deep', 'wine') - 0.1, T('deep', 'church') + 0.2, 'mid');
    label('l-church', 'church', [-2.6, FY(4) + 2.35, Z], T('deep', 'church') - 0.1, T('deep', 'until') + 0.4, 'mid');
    big('n-floors', '18 floors', { x: 0.5, y: 0.075 }, T('deep', 'eighteen') - 0.1, T('t_deep') - 0.1, 0.95);
    label('l-depth', 'about 85 m deep', { x: 0.5, y: 0.125 }, T('deep', 'floors'), T('t_deep') - 0.1, 'mid');

    // ---------- out of air
    label('l-stale', 'stale air', [0.8, FY(3) + 1.2, CUT + 1.3], T('air', 'soon') - 0.1, T('shaft') - 0.1, 'mid', -4);

    // ---------- the air shaft
    label('l-shaft', 'air shaft', [SHX - 2.6, 1.6, CUT - 0.5], T('shaft', 'shafts') - 0.1, T('shaft', 'fresh') - 0.2, 'mid');
    label('l-fresh', 'fresh air ↓', [SHX - 2.7, -4.6, Z], T('shaft', 'fresh') - 0.1, T('shaft', 'stale') - 0.2, 'mid');
    label('l-out', 'stale air ↑', [SHX - 2.9, 2.4, CUT - 0.5], T('shaft', 'stale') - 0.1, T('t_shaft') - 0.1, 'mid');

    // ---------- the rolling stone door
    label('l-follow', 'raiders', [-15.5, 2.8, CUT - 0.6], T('follow', 'raiders') - 0.1, T('door', 'huge') - 0.3, 'mid', -4);
    label('l-door', 'rolling stone door', [-4.6, FY(1) + 3.05, Z], T('door', 'round') - 0.1, T('t_door') + 0.4, 'mid');
    stamp('x-door', ICON.x, [-9.4, FY(1) + 3.0, Z], T('door', 'only') - 0.1, T('t_door') + 0.4, 0.9);
    stamp('ok-door', ICON.check, [-2.2, FY(1) + 1.9, Z], T('door', 'inside') - 0.2, T('t_door') + 0.4, 0.9, 0);

    // ---------- the siege and the well
    label('l-siege', 'siege', [-12.3, 3.2, CUT - 1], T('water', 'siege') - 0.1, T('water', 'need') - 0.2, 'mid', -4);
    label('l-weeks', 'weeks…', [-9.0, 3.6, CUT - 1], T('water', 'weeks') - 0.1, T('water', 'need') - 0.2, 'small', 4);
    label('l-well', 'well', [WELLX + 1.6, FY(7) - 2.0, Z], T('well', 'wells') - 0.1, T('well', 'where') - 0.2, 'mid');
    label('l-water', 'underground water', [WELLX + 1.0, -30.3, Z], T('well', 'bottom') - 0.1, T('well', 'where') - 0.2, 'mid');
    stamp('x-reach', ICON.x, [-9.2, 3.4, CUT - 1], T('well', 'raiders') - 0.1, T('t_well') - 0.1, 0.9);

    // ---------- payoff
    big('n-people', '20,000 people', { x: 0.5, y: 0.075 }, T('payoff', 'twenty') - 0.1, T('payoff', 'then') - 0.1, 0.85);
    label('l-animals', '+ their animals', { x: 0.5, y: 0.125 }, T('payoff', 'animals') - 0.1, T('payoff', 'then') - 0.1, 'mid');
    label('l-forgot', 'forgotten…', { x: 0.5, y: 0.1 }, T('payoff', 'forgotten') - 0.1, T('payoff', 'nineteen') - 0.3, 'mid');
    big('n-1963', '1963', { x: 0.5, y: 0.14 }, T('payoff', 'nineteen') - 0.1, T('payoff', 'found') - 0.1, 1.0);
    label('l-tunnel', 'a tunnel!', [4.8, -4.3, Z], T('payoff', 'tunnel') - 0.1, T('reframe') - 0.1, 'mid', -4);

    // ---------- reframe
    label('l-name', 'Derinkuyu, Turkey', { x: 0.5, y: 0.09 }, T('reframe', 'whole') - 0.1, LOOP - 0.1, 'mid');
  }

  return {
    update,
    titles: {
      'deep city': { color: '#d9a66b', dark: '#6e4a2a' },
      'air shaft': { color: '#7cc4f0', dark: '#2f6c94' },
      'stone door': { color: '#cfc0a6', dark: '#6b5d48' },
      'hidden well': { color: '#5fb2e6', dark: '#245f86' },
    },
  };
}
