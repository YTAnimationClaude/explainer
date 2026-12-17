// Episode 014 — The Ants Who Farm.
// The picture comes from Blender (blender/ep014.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const ZT = CUT - 1;            // the ant trail on the forest floor
const G1 = [-3.0, -5.2], G2 = [3.0, -8.8], G3 = [-2.2, -12.6], D = [5.0, -19.5];

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    // ---------- hook: an ant on the rainforest floor
    label('l-food', 'food?', [-13.5, 2.0, ZT], T('hook', 'food') - 0.1, T('hook', 'leaves') - 0.2, 'mid', -4);

    // ---------- it can't digest leaves
    stamp('x-digest', ICON.x, [-13.1, 1.9, ZT], T('digest', 'can') - 0.1, T('fungus') - 0.1, 0.9);
    label('l-digest', "can't digest leaves", { x: 0.5, y: 0.15 }, T('digest', 'digest') - 0.1, T('fungus') - 0.1, 'mid');

    // ---------- cut, carry home, chew, grow a fungus
    label('l-cut', 'snip!', [-12.9, 1.8, ZT], T('fungus', 'cut') - 0.05, T('fungus', 'carry') - 0.1, 'mid', -6);
    label('l-home', 'home ↓', [-10.6, 1.6, ZT], T('fungus', 'home') - 0.1, T('fungus', 'chew') - 0.25, 'mid', -4);
    label('l-mush', 'leaf mush', [G1[0], G1[1] + 1.7, CUT], T('fungus', 'mush') - 0.15, T('fungus', 'grow') - 0.1, 'mid', -4);
    label('l-fungus', 'fungus', [G1[0], G1[1] + 1.7, CUT], T('fungus', 'fungus') - 0.1, T('fungus', 'fungus', 1) - 0.15, 'mid', -4);
    label('l-eats', 'fungus eats leaves', [G1[0], G1[1] + 1.7, CUT], T('fungus', 'fungus', 1) - 0.05, T('fungus', 'eat', 1) - 0.2, 'mid', -4);
    label('l-anteat', 'ants eat fungus', [G1[0], G1[1] + 1.7, CUT], T('fungus', 'eat', 1) - 0.1, T('t_fungus') + 0.2, 'mid', -4);
    stamp('c-farm', ICON.check, [G2[0] + 2.6, G2[1] + 1.6, CUT], T('t_fungus', 'fungus') - 0.1, T('air') - 0.1, 0.8);
    label('l-garden', 'fungus gardens', [G2[0], G2[1] + 1.7, CUT], T('t_fungus', 'fungus') - 0.1, T('air') - 0.1, 'small', -4);

    // ---------- millions of ants, no fresh air
    label('l-millions', 'millions of ants', [-7.6, -3.2, CUT], T('air', 'millions') - 0.1, T('air', 'runs') - 0.1, 'mid', -4);
    label('l-stale', 'stale air', [G1[0], G1[1] + 1.9, CUT], T('air', 'fresh') - 0.1, T('chimney') - 0.15, 'mid', -4);
    stamp('x-stale', ICON.x, [G1[0] + 2.4, G1[1] + 1.9, CUT], T('air', 'air') - 0.1, T('chimney') - 0.15, 0.75);

    // ---------- chimneys: warm stale air out of the top, fresh air in at the sides
    label('l-chimney', 'chimney', [0.0, 6.8, CUT - 1.6], T('chimney', 'chimneys') - 0.1, T('chimney', 'warm') - 0.1, 'mid', -4);
    stamp('a-warm1', ICON.arrow('#ff8a3d', 1), [-1.1, 9.0, CUT - 1.6], T('chimney', 'warm') - 0.1, T('t_chimney') - 0.4, 0.6, -8);
    stamp('a-warm2', ICON.arrow('#ff8a3d', 1), [1.1, 9.4, CUT - 1.6], T('chimney', 'stale') - 0.1, T('t_chimney') - 0.4, 0.6, 8);
    label('l-warm', 'warm, stale air out', [3.9, 7.4, CUT - 1.6], T('chimney', 'warm') - 0.1, T('chimney', 'fresh') - 0.15, 'small', -4);
    stamp('a-cool1', ICON.arrow('#4fb3f0', 1), [-5.9, 5.3, CUT - 1.3], T('chimney', 'fresh') - 0.1, T('t_chimney') - 0.4, 0.55, 145);
    stamp('a-cool2', ICON.arrow('#4fb3f0', 1), [5.9, 5.3, CUT - 1.3], T('chimney', 'air', 1) - 0.1, T('t_chimney') - 0.4, 0.55, -145);
    label('l-cool', 'fresh air in', [-4.6, 7.4, CUT - 1.6], T('chimney', 'fresh') - 0.1, T('t_chimney') - 0.4, 'small', 4);

    // ---------- old fungus and rubbish carry disease
    label('l-old', 'old fungus', [G3[0] + 1.0, G3[1] + 1.8, CUT], T('trash', 'fungus') + 0.35, T('trash', 'rubbish') - 0.1, 'mid', -4);
    label('l-rubbish', 'rubbish', [G3[0] + 1.0, G3[1] + 1.8, CUT], T('trash', 'rubbish') - 0.05, T('trash', 'disease') - 0.1, 'mid', -4);
    label('l-disease', 'disease!', [G3[0] + 1.0, G3[1] + 1.8, CUT], T('trash', 'disease') - 0.1, T('dump', 'special') - 0.15, 'mid', -4);
    stamp('x-disease', ICON.x, [G3[0] + 3.1, G3[1] + 0.6, CUT], T('trash', 'disease') - 0.05, T('dump', 'special') - 0.15, 0.8);

    // ---------- special ants take it far away to the dump room, and never come back
    label('l-special', 'trash ants', [G3[0] + 1.0, G3[1] + 1.8, CUT], T('dump', 'special') - 0.1, T('dump', 'far') - 0.2, 'mid', -4);
    label('l-far', 'far away ↓', [5.4, -15.0, CUT], T('dump', 'away') - 0.1, T('dump', 'separate') - 0.1, 'mid', -4);
    label('l-dump', 'dump room', [D[0], D[1] - 2.3, CUT], T('dump', 'dump') - 0.1, T('t_dump') - 0.1, 'mid', -4);
    stamp('x-back', ICON.x, [1.0, -14.0, CUT], T('dump', 'never') - 0.1, T('t_dump') - 0.4, 0.75);
    label('l-never', 'never come back', { x: 0.5, y: 0.15 }, T('dump', 'never') - 0.1, T('t_dump') - 0.4, 'mid');

    // ---------- payoff
    big('n-millions', 'millions of ants', { x: 0.5, y: 0.13 }, T('payoff', 'millions'), T('payoff', 'and') - 0.1, 0.85);
    big('n-40', '40 tonnes<small>of soil dug out</small>', { x: 0.5, y: 0.13 }, T('payoff', 'forty') - 0.1, T('reframe') - 0.15, 0.9);

    // ---------- reframe: not a hole, a farm with a sewer
    label('l-anthill', 'anthill', [-4.2, 2.9, CUT], T('reframe', 'anthill') - 0.1, T('reframe', 'it') - 0.1, 'mid', -4);
    label('l-hole', 'a hole?', [-8.6, 2.4, ZT], T('reframe', 'hole') - 0.1, T('reframe', 'it') - 0.1, 'mid', 4);
    stamp('x-hole', ICON.x, [-9.4, 0.7, ZT], T('reframe', 'hole') - 0.05, T('reframe', 'it') - 0.1, 0.7);
    label('l-farm', 'farm', [G2[0], G2[1] + 1.8, CUT], T('reframe', 'farm') - 0.1, LOOP - 0.1, 'mid', -4);
    label('l-sewer', 'sewer', [D[0], D[1] - 2.3, CUT], T('reframe', 'sewer') - 0.1, LOOP - 0.05, 'mid', -4);
  }

  return {
    update,
    titles: {
      'fungus farm': { color: '#9ad35a', dark: '#4a7f24' },
      'chimney': { color: '#ff8a3d', dark: '#a8481a' },
      'trash room': { color: '#b59ad6', dark: '#5e4a85' },
    },
  };
}
