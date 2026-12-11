// Episode 003 — Venice Stands on a Forest.
// The picture comes from Blender (blender/ep003.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const Z = CUT + 0.2;
const WALL = -5.9;          // left house wall (section)
const POLE = [-15, 0, CUT - 2.2];
const WX = 13;              // the well

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.1, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };
    const arrow = (key, color, where, t0, t1, rot = 0, s = 0.8) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, ICON.arrow(color), where, { cls: 'icon', s: k * s, rot }); };

    // ---------- hook and the sinking house
    label('l-islands', 'little islands', { x: 0.5, y: 0.25 }, T('hook', 'plenty') - 0.1, T('sink') - 0.1, 'mid');
    label('l-soft', 'soft mud', { x: 0.5, y: 0.74 }, T('sink', 'soft') - 0.1, T('piles') - 0.2, 'mid');
    arrow('a-sink', '#ff6b3d', [6.2, 5.0, Z], T('sink', 'sinks') - 0.1, T('piles') - 0.2, 180);

    // ---------- the piles reach the hard clay
    label('l-clay', 'hard clay', [3.6, -10.4, Z], T('piles', 'hard') - 0.1, T('t_piles') - 0.2, 'mid');
    label('l-thousands', 'thousands of them', { x: 0.5, y: 0.2 }, T('piles', 'thousands') - 0.1, T('t_piles') - 0.3, 'mid');

    // ---------- rot: a pole in the air rots
    label('l-fungus', 'fungus', [POLE[0] + 2.2, 3.4, POLE[2]], T('rot', 'rots') - 0.1, T('rot', 'mush') + 0.4, 'mid', -4);
    stamp('x-mush', ICON.x, [POLE[0], 2.0, POLE[2]], T('rot', 'mush') - 0.1, T('mud') - 0.1, 0.9);

    // ---------- the mud seal: no air down there
    label('l-wet', 'wet mud', [-6.2, -3.2, Z], T('mud', 'wet') - 0.1, T('t_mud') - 0.2, 'mid');
    label('l-noair', 'no air', { x: 0.42, y: 0.52 }, T('mud', 'no') - 0.1, T('t_mud') - 0.2, 'mid');
    stamp('x-fungus', ICON.x, { x: 0.6, y: 0.52 }, T('mud', 'fungus') - 0.1, T('t_mud') - 0.2, 0.8);
    stamp('ok-strong', ICON.check, [3.2, -4.0, Z], T('mud', 'strong') - 0.1, T('t_mud') + 1.0, 0.9, 0);

    // ---------- salt climbs the bricks, the stone base stops it
    label('l-salt', 'salt water', [WALL - 2.8, 1.6, Z], T('salt', 'salt') - 0.1, T('stone') - 0.1, 'mid');
    arrow('a-salt', '#35a9f2', [WALL, 2.8, Z + 0.1], T('salt', 'creeps') - 0.1, T('salt', 'crumbles') + 0.6, 0, 0.7);
    label('l-istrian', 'Istrian stone', [WALL + 3.0, -0.1, Z], T('stone', 'white') - 0.1, T('t_stone') + 1.0, 'mid');
    stamp('ok-stone', ICON.check, [WALL, 2.4, Z + 0.1], T('stone', 'out') - 0.2, T('t_stone') + 1.0, 0.8, 0);

    // ---------- water everywhere, none to drink
    stamp('x-drink', ICON.x, { x: 0.5, y: 0.28 }, T('drink', 'drink') - 0.1, T('square') - 0.1, 0.9);
    label('l-salty', 'salty', { x: 0.5, y: 0.35 }, T('drink', 'drink'), T('square') - 0.1, 'mid');

    // ---------- the square is a funnel over a sand filter and a clay tank
    label('l-funnel', 'the square is a funnel', { x: 0.5, y: 0.2 }, T('square', 'funnel') - 0.1, T('square', 'grates') - 0.1, 'mid');
    label('l-grate', 'grate', [9.0, 2.1, Z], T('square', 'grates') - 0.1, T('well') - 0.1, 'small');
    label('l-grate2', 'grate', [17.0, 2.1, Z], T('square', 'grates') - 0.1, T('well') - 0.1, 'small');
    label('l-sand', 'clean sand', [10.2, -1.4, Z], T('square', 'sand') - 0.1, T('well') - 0.1, 'small');
    label('l-tank', 'clay tank', [15.8, -3.0, Z], T('square', 'clay') - 0.1, T('well') - 0.1, 'small');
    label('l-fresh', 'fresh water', [WX - 3.6, 2.8, Z], T('well', 'fresh') - 0.1, T('t_well') + 0.9, 'mid', -4);

    // ---------- payoff: Santa Maria della Salute
    label('l-salute', 'Santa Maria della Salute', { x: 0.5, y: 0.1 }, T('payoff', 'santa') - 0.1, T('payoff', 'some') - 0.2, 'mid');
    big('n-million', '1,000,000+', { x: 0.5, y: 0.16 }, T('payoff', 'million') - 0.1, T('payoff', 'some') - 0.2, 1.0);
    big('n-years', '1000+ years', { x: 0.5, y: 0.2 }, T('payoff', 'thousand') - 0.1, T('reframe') - 0.1, 0.9);

    // ---------- reframe
    stamp('x-float', ICON.x, { x: 0.5, y: 0.2 }, T('reframe', 'floating') - 0.1, T('reframe', 'standing') - 0.1, 0.9);
    label('l-float', 'floating', { x: 0.5, y: 0.27 }, T('reframe', 'floating') - 0.1, T('reframe', 'standing') - 0.1, 'mid');
  }

  return {
    update,
    titles: {
      forest: { color: '#c98a4b', dark: '#7a4b22' },
      'mud seal': { color: '#8f9aa6', dark: '#4b5561' },
      'stone base': { color: '#d8d2c4', dark: '#6b6458' },
      cistern: { color: '#35a9f2', dark: '#17629f' },
    },
  };
}
