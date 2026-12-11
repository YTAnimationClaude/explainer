// Episode 002 — The Beaver's Front Door (the beaver lodge).
// The picture comes from Blender (blender/ep002.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
import { clamp01, lerp, ramp, popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const LX = -11;                       // lodge centre
const DOOR = [-1.9, -3.75, CUT + 0.1];  // underwater door (tunnel exit)
const LAND = [-17.8, -1.3, 4.6];       // the land door the wolf tries
const TOP = [LX, 3.6, CUT - 1.2];      // the bare top of the lodge

const FRIDGE = `<svg width="96" height="132" viewBox="0 0 96 132"><g stroke="#2e2218" stroke-width="6" stroke-linejoin="round">
  <rect x="8" y="6" width="80" height="120" rx="12" fill="#eaf6ff"/><path d="M8 50 H88" fill="none"/>
  <path d="M22 22 V36 M22 64 V86" stroke-linecap="round"/></g>
  <g fill="#7fc6ee"><circle cx="66" cy="92" r="5"/><circle cx="56" cy="104" r="4"/></g></svg>`;
const SAT = `<svg width="150" height="110" viewBox="0 0 150 110"><g stroke="#2e2218" stroke-width="5" stroke-linejoin="round">
  <rect x="4" y="34" width="44" height="30" fill="#4aa8ff"/><rect x="102" y="34" width="44" height="30" fill="#4aa8ff"/>
  <path d="M48 49 H102" fill="none"/><rect x="58" y="30" width="34" height="38" rx="6" fill="#f2f2f2"/>
  <path d="M75 68 V86 M62 96 Q75 80 88 96" fill="none" stroke-linecap="round"/></g>
  <g stroke="#fff" stroke-width="2.5" opacity="0.8"><path d="M26 34 V64 M4 49 H48 M124 34 V64 M102 49 H146"/></g></svg>`;
const BUBBLES = `<svg width="70" height="110" viewBox="0 0 70 110"><g fill="#dff4ff" stroke="#2e2218" stroke-width="4">
  <circle cx="34" cy="90" r="14"/><circle cx="20" cy="52" r="10"/><circle cx="44" cy="22" r="13"/></g>
  <g fill="#fff"><circle cx="29" cy="85" r="4"/><circle cx="39" cy="17" r="4"/></g></svg>`;

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.1, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    // ---------- the wolf walks in; then the only door is underwater
    stamp('x-land', ICON.x, [LAND[0], LAND[1] + 1.6, LAND[2]], T('wolf', 'in') - 0.1, T('door', 'only') - 0.1, 0.9);
    stamp('ok-land', ICON.check, [LAND[0], LAND[1] + 1.6, LAND[2]], T('door', 'only'), T('breath') + 0.4, 0.9, 0);
    label('l-door', 'underwater door ↓', [DOOR[0] - 2.2, 0.0, DOOR[2]], T('door', 'underwater') - 0.1, T('breath') - 0.1, 'mid');
    label('l-door2', 'underwater door ↓', [DOOR[0] - 2.2, 0.0, DOOR[2]], T('t_door') - 0.1, T('t_door') + 1.2, 'mid');
    stamp('bubbles', BUBBLES, [-18.6, 1.4, 4.6], T('breath', 'hold') - 0.1, T('t_door') - 0.2, 1.8, 0);

    // ---------- winter: the ice could seal the door
    label('l-ice', 'ice', [-6.0, -3.0, CUT + 0.1], T('freeze', 'ice') - 0.1, T('dam') - 0.1, 'mid');
    stamp('x-ice', ICON.x, [DOOR[0], DOOR[1] + 0.2, DOOR[2]], T('freeze', 'shut') - 0.1, T('dam') - 0.1, 0.8);

    // ---------- the dam: about three feet of water
    big('n-3ft', '3 ft', { x: 0.5, y: 0.3 }, T('dam', 'three') - 0.1, T('dam', 'too') - 0.2, 1.1);
    label('l-1m', 'about 1 metre', { x: 0.5, y: 0.37 }, T('dam', 'feet') + 0.1, T('dam', 'too') - 0.2, 'small');
    stamp('ok-door', ICON.check, [DOOR[0], DOOR[1] + 0.2, DOOR[2]], T('dam', 'bottom') - 0.1, T('t_dam') + 1.0, 0.8, 0);
    label('l-ice2', 'ice', [-6.0, -1.6, CUT + 0.1], T('dam', 'too') + 0.2, T('t_dam') + 1.0, 'small');

    // ---------- plaster
    label('l-mud', 'mud', [LX + 5.6, 1.6, CUT - 2.4], T('mud', 'mud') - 0.1, T('mud', 'winter'), 'mid', -4);
    label('l-concrete', 'frozen hard', [LX - 2.0, 5.0, CUT - 1.0], T('mud', 'concrete') - 0.2, T('t_mud') + 1.0, 'mid', -4);

    // ---------- air: sealed in, then the chimney
    stamp('x-air', ICON.x, [LX + 1.9, 1.9, CUT], T('air', 'no') - 0.1, T('top', 'top') - 0.2, 0.75);
    label('l-air', 'no fresh air', [LX, 2.6, CUT], T('air', 'fresh') - 0.1, T('top', 'top') - 0.2, 'small');
    for (let i = 0; i < 3; i++) {
      const k = popWin(t, T('top', 'warm') - 0.1 + i * 0.15, T('t_vent') + 0.9, 0.3);
      const u = ((t - T('top', 'warm')) * 0.5 + i / 3) % 1;
      if (k > 0) ui.tag('warm' + i, ICON.arrow('#ff6b3d'), [TOP[0] - 1.2 + i * 1.2, TOP[1] + 0.8 + u * 3.2, TOP[2]], { cls: 'icon', s: k * 0.75, o: Math.min(1, u * 5) * (1 - Math.max(0, u - 0.7) * 3.3) });
    }
    for (let i = 0; i < 2; i++) {
      const k = popWin(t, T('top', 'fresh') - 0.1 + i * 0.15, T('t_vent') + 0.9, 0.3);
      const u = ((t - T('top', 'fresh')) * 0.5 + i / 2) % 1;
      const sx = i ? 1 : -1;
      if (k > 0) ui.tag('fresh' + i, ICON.arrow('#4aa8ff'), [TOP[0] + sx * (4.2 - u * 1.6), TOP[1] + 3.6 - u * 2.6, TOP[2]], { cls: 'icon', s: k * 0.7, rot: 180 + sx * 35, o: Math.min(1, u * 5) * (1 - Math.max(0, u - 0.7) * 3.3) });
    }
    label('l-warm', 'warm air out', [TOP[0] + 2.8, TOP[1] + 5.2, TOP[2]], T('top', 'warm') - 0.1, T('t_vent') - 0.2, 'small');
    label('l-fresh', 'fresh air in', [TOP[0] - 3.6, TOP[1] + 4.4, TOP[2]], T('top', 'fresh') - 0.1, T('t_vent') - 0.2, 'small');

    // ---------- the pantry
    stamp('x-eat', ICON.x, { x: 0.5, y: 0.3 }, T('ice', 'nothing') - 0.1, T('cache') - 0.2, 0.9);
    label('l-eat', 'nothing to eat', { x: 0.5, y: 0.37 }, T('ice', 'nothing'), T('cache') - 0.2, 'mid');
    stamp('fridge', FRIDGE, [2.2, 0.8, CUT + 0.3], T('cache', 'fridge') - 0.2, T('t_cache') - 0.3, 1.7, 6);
    label('l-cold', 'cold water keeps them fresh', { x: 0.5, y: 0.3 }, T('cache', 'cold') - 0.1, T('grab') - 0.1, 'small');

    // ---------- payoff: the longest dam
    label('canada', 'Canada', { x: 0.5, y: 0.2 }, T('payoff', 'canada') - 0.1, T('reframe') - 0.1, 'mid');
    big('n-850', '850 m', { x: 0.5, y: 0.26 }, T('payoff', 'half') - 0.1, T('reframe') - 0.1, 1.1);
    label('l-mile', 'about half a mile', { x: 0.5, y: 0.33 }, T('payoff', 'mile') - 0.1, T('reframe') - 0.1, 'small');
    stamp('sat', SAT, { x: 0.78, y: 0.12 }, T('payoff', 'satellite') - 0.2, T('reframe') - 0.1, 1, -12);

    // ---------- reframe: the fortress, named part by part
    label('r-moat', 'moat', [8.0, 0.6, CUT + 0.1], T('reframe', 'moat') - 0.1, LOOP - 0.1, 'mid');
    label('r-pantry', 'pantry', [1.8, 2.6, CUT + 0.4], T('reframe', 'pantry') - 0.1, LOOP - 0.1, 'mid');
    label('r-door', 'underwater door ↓', [DOOR[0] - 2.2, 0.2, DOOR[2]], T('reframe', 'underwater') - 0.1, LOOP - 0.1, 'mid');
  }

  return {
    update,
    titles: {
      'front door': { color: '#35a9f2', dark: '#17629f' },
      dam: { color: '#c98a4b', dark: '#7a4b22' },
      plaster: { color: '#8f9aa6', dark: '#4b5561' },
      chimney: { color: '#ff7d5c', dark: '#b23c20' },
      pantry: { color: '#5ec46a', dark: '#2f7d3c' },
    },
  };
}
