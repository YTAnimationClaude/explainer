// Episode 011 — A River on Stilts (the Roman aqueduct).
// The picture comes from Blender (blender/ep011.py); this page only adds labels, marks and title-card colours,
// pinned to world points of that scene (x right, y up, z toward the camera, cutaway plane z = CUT).
import { popWin } from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6;
const chan = (x) => 12.0 - 0.04 * (x + 50.0);   // channel floor
const TOP = 1.6 + 0.45;                          // channel floor to cover top (HI + HC)

export function build({ ui, T }) {
  const LOOP = T('loop');

  function update(t) {
    const stamp = (key, html, where, t0, t1, s = 1.0, rot = -6) => { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key, html, where, { cls: 'icon', s: k * s, rot }); };
    const label = (key, text, where, t0, t1, cls = 'small', rot = 0) => { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key, text, where, { cls, s: k, rot }); };
    const big = (key, html, where, t0, t1, s = 1) => { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key, html, where, { cls: 'big', s: k * s }); };

    // ---------- hook: the city, the spring
    label('l-city', 'your city', [70.0, 17.0, CUT - 5.5], 0.2, T('hook', 'already') - 0.2, 'mid', -4);
    label('l-spring', 'spring', [-52.0, 19.6, CUT - 1.0], T('hook', 'spring') - 0.1, T('pumps', 'water') - 0.1, 'mid', -4);

    // ---------- no pumps, only downhill
    stamp('x-pump', ICON.x, [-45.5, 19.0, CUT - 1.5], T('pumps', 'pumps') - 0.1, T('pumps', 'water') - 0.1, 1.0);
    label('l-pump', 'no pumps', [-45.5, 21.8, CUT - 1.5], T('pumps', 'no') - 0.1, T('pumps', 'water') - 0.1, 'mid', -4);
    label('l-down', 'only downhill ↘', [-34.0, 18.5, CUT - 0.5], T('pumps', 'downhill') - 0.1, T('slope', 'stone') - 0.2, 'mid', -4);

    // ---------- the gently sloping stone channel
    label('l-chan', 'stone channel ↓', [-40.0, 16.4, CUT], T('slope', 'channel') - 0.1, T('slope', 'slopes') - 0.1, 'mid', -4);
    label('l-level', 'level', [-44.0, chan(-45) + 1.35, CUT], T('slope', 'slopes') - 0.1, T('slope', 'for') - 0.1, 'small');
    big('n-cm', 'a few cm per 100 m', { x: 0.5, y: 0.12 }, T('slope', 'few') - 0.1, T('slope', 'for') - 0.1, 0.8);
    label('l-km', 'for kilometres…', { x: 0.5, y: 0.12 }, T('slope', 'kilometres') - 0.1, T('t_slope') - 0.5, 'mid');

    // ---------- the valley in the way
    stamp('x-spill', ICON.x, [-5.0, 8.0, CUT], T('valley', 'way') - 0.15, T('arches', 'stack') - 0.1, 1.0);
    label('l-valley', 'deep valley', [7.0, 2.0, CUT - 1.0], T('valley', 'valley') - 0.05, T('arches', 'stack') - 0.1, 'mid', -4);

    // ---------- arches on arches
    label('l-t1', 'arches', [17.6, 0.6, CUT - 0.1], T('arches', 'arches') - 0.1, T('arches', 'carry') - 0.1, 'small', -4);
    label('l-t2', 'on arches', [17.6, 6.0, CUT - 0.2], T('arches', 'top') - 0.1, T('arches', 'carry') - 0.1, 'small', -4);
    label('l-carry', 'channel →', [3.0, chan(3) + TOP + 2.2, CUT], T('arches', 'channel') - 0.1, T('t_arches') - 0.5, 'mid', -4);

    // ---------- mud and the clog
    label('l-mud', 'mud & sand', [41.0, 12.9, CUT], T('mud', 'mud') - 0.1, T('tank') - 0.1, 'mid', -4);
    stamp('x-clog', ICON.x, [48.5, chan(48.5) + 0.8, CUT], T('mud', 'clog') - 0.1, T('tank', 'tanks') - 0.1, 0.9);

    // ---------- the settling tank
    label('l-slow', 'slows down', [43.5, chan(43.5) - 1.3, CUT], T('tank', 'slows') - 0.1, T('tank', 'dirt') - 0.1, 'mid', -4);
    label('l-sink', 'dirt sinks ↓', [43.5, chan(43.5) - 2.2, CUT], T('tank', 'dirt') - 0.1, T('tank', 'clean') - 0.1, 'mid', -4);
    label('l-clean', 'clean water →', [47.6, 12.9, CUT], T('tank', 'clean') - 0.1, T('t_tank') - 0.45, 'mid', -4);
    stamp('c-clean', ICON.check, [48.8, chan(48.8) + 0.5, CUT], T('tank', 'flows') - 0.1, T('t_tank') - 0.45, 0.9);

    // ---------- payoff
    big('n-mil', '1,000,000 m³', { x: 0.5, y: 0.1 }, T('payoff', 'million') - 0.1, T('payoff', 'some') - 0.2, 0.9);
    label('l-day', 'of water a day', { x: 0.5, y: 0.17 }, T('payoff', 'day') - 0.1, T('payoff', 'some') - 0.2, 'mid');
    label('l-still', 'still working', [10.0, chan(10) + TOP + 2.3, CUT], T('payoff', 'still') - 0.1, T('reframe') - 0.1, 'mid', -4);
    stamp('c-still', ICON.check, [18.0, chan(18) + TOP + 2.0, CUT], T('payoff', 'work') - 0.1, T('reframe') - 0.1, 0.9);

    // ---------- reframe: not a road, a river
    stamp('x-people', ICON.x, [1.5, chan(1.5) + TOP + 3.6, CUT - 1.3], T('reframe', 'people') - 0.1, T('reframe', 'it') - 0.1, 0.9);
    label('l-river', 'river', [10.0, chan(10) + TOP + 1.8, CUT], T('reframe', 'river') - 0.1, LOOP - 0.1, 'mid', -4);
    label('l-stilts', 'stilts', [20.5, 2.5, CUT - 0.2], T('reframe', 'stilts') - 0.1, LOOP - 0.1, 'mid', -4);
  }

  return {
    update,
    titles: {
      'gentle slope': { color: '#7fbf5a', dark: '#3f6f2a' },
      'water bridge': { color: '#5fb6ea', dark: '#2a6f9a' },
      'settling tank': { color: '#d9a066', dark: '#8a5a2a' },
    },
  };
}
