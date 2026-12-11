// Episode 008 — Lifting Ships Over a Mountain.
// The picture comes from Blender (blender/ep008.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right along the canal, y up, z toward the camera, cut plane z = CUT).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const ZB = CUT - 3.2;
const MAPX = 520;
const XA = [-28, -23, -18, -13];

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    label('l-atl', 'Atlantic', [-35.0, 4.2, CUT], 0.3, T('long') - 0.15, 'mid');
    big('n-km', '13,000 km', { x: 0.5, y: 0.12 }, T('long', 'thirteen') - 0.1, T('cut') - 0.1, 0.95);
    label('l-sa', 'South America', [MAPX + 7.0, -19.0, CUT], T('long', 'south') - 0.1, T('cut') - 0.1, 'mid');
    label('l-panama', 'Panama', [MAPX - 1.5, 6.6, CUT], T('cut', 'narrowest') - 0.1, T('hills') - 0.15, 'mid', -4);
    label('l-atl2', 'Atlantic', [MAPX + 8.5, 9.5, CUT], T('long', 'way') - 0.1, T('hills') - 0.15, 'small');
    label('l-pac2', 'Pacific', [MAPX - 9.0, -1.0, CUT], T('long', 'way') - 0.1, T('hills') - 0.15, 'small');

    label('l-hills', 'hills', [0.0, 20.0, ZB - 14], T('hills', 'hills') - 0.1, T('locks') - 0.1, 'mid', -4);
    label('l-dig', 'dig it all away?', { x: 0.5, y: 0.12 }, T('hills', 'digging') - 0.1, T('locks') - 0.2, 'mid');
    stamp('x-dig', ICON.x, [-2.0, 9.0, CUT], T('hills', 'too') - 0.1, T('locks', 'lift') - 0.3, 1.2);
    label('l-locks', 'locks', [-20.5, 9.8, CUT], T('locks', 'locks') - 0.1, T('lift') - 0.2, 'mid', -4);

    label('l-gates', 'gates close', [XA[0] - 0.5, 5.2, CUT], T('lift', 'gates') - 0.1, T('lift', 'pours') - 0.1, 'mid');
    label('l-pours', 'water pours in', [-24.0, -3.4, CUT], T('lift', 'pours') - 0.1, T('lift', 'step') - 0.1, 'mid');
    big('n-26', '26 m up', { x: 0.5, y: 0.12 }, T('lift', 'twenty-six') - 0.1, T('water') - 0.1, 1.0);

    label('l-dam', 'dam', [-11.6, 12.4, ZB - 8], T('lake', 'dam') - 0.1, T('t_lake') - 0.1, 'mid', -4);
    label('l-lake', 'lake', [-3.0, 10.6, ZB - 10], T('lake', 'lake') - 0.1, T('t_lake') - 0.1, 'mid', -4);

    label('l-pump', 'pumps', [-31.0, 6.0, ZB - 2], T('pumps', 'pumping') - 0.1, T('gravity') - 0.1, 'mid', -4);
    stamp('x-pump', ICON.x, [-31.0, 4.5, ZB - 2], T('pumps', 'fortune') - 0.1, T('gravity', 'pump') + 0.3, 1.1);
    label('l-grav', 'gravity ↓', [-11.0, 1.0, CUT], T('gravity', 'flows') - 0.1, T('gravity', 'rain') - 0.2, 'mid');
    label('l-rain', 'rain', [-1.0, 14.5, CUT - 6], T('gravity', 'rain') - 0.1, T('t_gravity') - 0.1, 'mid', -4);

    big('n-litres', '200,000,000 litres', { x: 0.5, y: 0.12 }, T('payoff', 'two') - 0.1, T('payoff', 'more') - 0.1, 0.75);
    label('l-per', 'per ship', { x: 0.5, y: 0.18 }, T('payoff', 'litres') - 0.1, T('payoff', 'more') - 0.1, 'mid');
    big('n-ships', '10,000+ ships a year', { x: 0.5, y: 0.12 }, T('payoff', 'ten') - 0.1, T('reframe') - 0.1, 0.75);
  }

  return {
    update,
    titles: {
      'water step': { color: '#4fa6e0', dark: '#1f5f94' },
      'lake on top': { color: '#7fbf5a', dark: '#3f6f2a' },
      'free gravity': { color: '#bfe6ff', dark: '#3f7fae' },
    },
  };
}
