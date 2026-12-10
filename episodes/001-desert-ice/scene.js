// Episode 001 — Free Ice in the Desert (the Persian yakhchal).
// One continuous cutaway diorama; every animation is a pure function of time,
// keyed to words of the narration through T(lineId, word).
import {
  THREE, rng, clamp01, lerp, ease, ramp, pop, win, popWin, lerpColor, setS, mat, flat, glass,
  oneShape, soft, noOutline, at, group, box, ball, cyl, cone, poly, slab, ribbon, ribbonReveal, speckle, clump, marks, bricks, peak, capsule, flecks, streaks, iceMats,
} from '/engine/kit.js';
import { ICON } from '/engine/overlay.js';

const CUT = 6; // z of the cutaway plane
const PI = Math.PI;
const C = {
  sand: '#f6dfa2', sandDark: '#e8c680', dune1: '#f7e3ad', dune2: '#f9eac0', dune3: '#fbf0d2', wood: '#c08752',
  soil: '#99603b', deep: '#875231', pitBack: '#b88252', pitSide: '#a57045', pitFloor: '#c18e5a', pitInk: '#5e3a20',
  pebble: ['#cdbfae', '#b9aa99', '#ddd1c1'], crack: '#4b2d1b',
  water: '#86cdf2', iceWhite: '#eaf8ff',
  mudOut: '#b9834f', mudIn: '#b17a45', mudCut: '#c4905a', sarOut: '#f0dbb6', sarIn: '#d9bd92', sarCut: '#f6e6c6',
  robe: '#5b8fd6', skin: '#f0c49a', turban: '#fdf8ec', dark: '#4a3122', red: '#d9573f', belt: '#5a3b26', blush: '#f2998a',
  rock: '#c9b196', rockFar: '#d3c3a6', snow: '#ffffff', shrub: '#78b858', shrub2: '#6aac4e', shrubFar: '#97cb77', palm: '#62b050', trunk: '#b0733f', house: '#ecc38a',
  goat: '#f7efe2', horn: '#8c6f4c', straw: '#f0cf62', wall: '#e3c595', tunnel: '#5d3f28', aquifer: '#9bd3ef',
};
const SKY = {
  day: ['#8ed0f4', '#e6f6fc'], noon: ['#9ad6f5', '#fff3d6'], night: ['#0f1a3e', '#34477f'], dawn: ['#9fc2e8', '#ffd9b8'], rain: ['#8fa6b5', '#d5dcdc'],
};

const surf = (x) => (x >= -26 ? 0 : x >= -70 ? (-26 - x) * (10 / 44) : 10); // ground height
const tun = (x) => 0.1 + (-27.3 - x) * 0.06; // qanat tunnel height

export function build({ stage, ui, T }) {
  const S = stage.scene;
  const R = rng(7);
  stage.hemi.intensity = 0.9 * PI; // nearly flat: form comes from ink lines, not lighting
  stage.hemi.groundColor.set('#efe4d2');
  stage.key.intensity = 0.13 * PI;

  // ------------------------------------------------------------------ cues
  const LOOP = T('loop');
  const END = T.duration;

  // ------------------------------------------------------------------ camera
  // The camera looks down into the diorama (like looking into a model on a table).
  const FOV = 48, HALF_W = Math.tan((FOV / 2) * (PI / 180)) * (1080 / 1920);
  const cam = (cx, cy, w, tilt = 20, side = 0) => {
    const d = w / 2 / HALF_W, tr = (tilt * PI) / 180;
    return { p: [cx + side * d, cy + Math.sin(tr) * d, CUT + Math.cos(tr) * d], l: [cx, cy, CUT], fov: FOV };
  };
  const key = (at_, dur, c) => ({ at: at_, dur, ...c });
  // Framing rule: the subject fills the frame and the ground line sits about two thirds down.
  const HOOK = cam(-0.9, -1.0, 9.6, 30, 0.2);
  const WIDE = cam(0.5, 6.4, 26, 12);
  stage.setCamera([
    key(0, 0.01, HOOK),
    key(T('hook', 'fill') - 0.2, 1.4, cam(-0.2, -1.4, 9.2, 26, 0.1)),
    key(T('melt') - 0.1, 1.6, cam(0, -1.2, 9.4, 30)),
    key(T('dome') - 0.2, 1.5, cam(0, 4.4, 17.5, 16)),
    key(T('t_dome') - 0.5, 1.3, WIDE),
    key(T('mud') - 0.1, 1.3, cam(-2.2, 5.0, 16.5, 14)),
    key(T('mix') - 0.3, 1.2, cam(12.3, 1.5, 10.4, 22)),
    key(T('hard') - 0.2, 1.3, cam(0, 4.6, 17.5, 16)),
    key(T('t_sarooj') - 0.5, 1.2, WIDE),
    key(T('warm') - 0.1, 1.2, cam(0, 3.6, 16.5, 14)),
    key(T('hole') - 0.1, 1.2, cam(0, 8.6, 13.5, 10)),
    key(T('air', 'cold') - 0.5, 1.5, cam(0, 1.6, 15.5, 16)),
    key(T('t_vent') - 0.5, 1.2, WIDE),
    key(T('dry') - 0.1, 1.6, cam(-6, 2.6, 26, 18)),
    key(T('tunnel') - 0.2, 1.6, cam(-33, 7.5, 23, 12)),
    key(T('tunnel', 'mountains') - 0.9, 2.0, cam(-64, 11.5, 29, 10)),
    key(T('tunnel', 'water') - 0.2, 2.6, cam(-40, 8.0, 25, 12)),
    key(T('tunnel', 'under') - 0.2, 2.0, cam(-20, 4.6, 23, 20)),
    key(T('t_qanat') - 0.5, 1.3, cam(-24, 7.5, 52, 11)),
    key(T('hot') - 0.1, 1.4, cam(-14.6, 4.2, 16.5, 28)),
    key(T('wall') - 0.1, 1.2, cam(-14.6, 5.0, 18.5, 24)),
    key(T('night') - 0.2, 1.6, cam(-14.6, 8.5, 22, 8)),
    key(T('night', 'dawn') - 0.4, 1.4, cam(-14.6, 4.2, 16.5, 28)),
    key(T('t_wall') - 0.5, 1.3, cam(-9, 6.0, 32, 12)),
    key(T('carry') - 0.1, 1.2, cam(-9, 4.2, 26, 22)),
    key(T('carry', 'pit') - 0.5, 1.3, cam(0, -0.4, 13, 22)),
    key(T('drip') - 0.1, 1.2, cam(0.4, -2.6, 9.5, 12)),
    key(T('trench') - 0.1, 1.2, cam(1.3, -4.2, 8, 8)),
    key(T('persia') - 0.3, 1.5, cam(-7, 6.0, 38, 12)),
    key(T('persia', 'eating') - 0.3, 1.4, cam(2, 3.6, 26, 16)),
    key(T('reframe') - 0.2, 1.4, cam(0, 4.8, 20, 14)),
    key(LOOP - 0.15, 0.8, HOOK),
  ]);

  // ------------------------------------------------------------------ ground + cut face
  const sandTex = marks('#ffffff', 'rgba(214,170,90,0.5)', 4, { count: 30, ring: 0.1, len: 7, vertical: false, width: 2.4 });
  const sandM = mat(C.sand, { map: sandTex });
  const uvXZ = (x, y, z) => [x / 9, z / 9];
  const quadXZ = (x0, x1, z0, z1, y, m, uv = uvXZ) => poly([[x0, y, z1], [x1, y, z1], [x1, y, z0], [x0, y, z0]], m, { uv });
  const ground = oneShape(group(
    quadXZ(-26, 260, -420, 2.5, 0, sandM), quadXZ(-26, -3, 2.5, CUT, 0, sandM), quadXZ(3, 260, 2.5, CUT, 0, sandM),
    poly([[-70, 10, CUT], [-26, 0, CUT], [-26, 0, -420], [-70, 10, -420]], sandM, { uv: uvXZ }),
    quadXZ(-340, -70, -420, CUT, 10, sandM),
  ));
  S.add(ground);

  const soilTex = flecks(C.soil, 3);
  soilTex.repeat.set(1 / 8, 1 / 8);
  const face = slab([[-340, 10], [-70, 10], [-26, 0], [-3, 0], [-3, -4.5], [3, -4.5], [3, 0], [260, 0], [260, -90], [-340, -90]], flat('#ffffff', { map: soilTex }), CUT);
  S.add(face);
  const deepPts = [];
  for (let x = -340; x <= 260; x += 1.5) deepPts.push([x, -11.5 + 1.1 * Math.sin(x * 0.11) + 0.5 * Math.sin(x * 0.29 + 1)]);
  deepPts.push([260, -90], [-340, -90]);
  S.add(noOutline(slab(deepPts, flat(C.deep), CUT + 0.02)));
  const deepLine = [];
  for (let x = -110; x <= 70; x += 3) deepLine.push([x, -11.5 + 1.1 * Math.sin(x * 0.11) + 0.5 * Math.sin(x * 0.29 + 1)]);
  S.add(noOutline(ribbon(deepLine, 0.1, C.crack, CUT + 0.03, 240)));
  // sandy top layer along the cut, with a wavy hand-drawn underside
  const topStrip = (x0, x1) => {
    const up = [], dn = [];
    for (let x = x0; x <= x1 + 1e-6; x += 0.5) { up.push([x, surf(x)]); dn.push([x, surf(x) - 0.36 - 0.07 * Math.sin(x * 2.3) - 0.05 * Math.sin(x * 5.1 + 1)]); }
    return slab([...up, ...dn.reverse()], flat(C.sandDark), CUT + 0.025);
  };
  S.add(topStrip(-95, -3), topStrip(3, 60));

  // pit walls: lighter than the cut face, covered in little pen marks
  const pitTex = (base, seed) => { const t = marks(base, C.pitInk, seed, { count: 70, ring: 0.5, len: 7, width: 2.4 }); return flat('#ffffff', { map: t }); };
  const pitBack = poly([[-3, -4.5, 2.5], [3, -4.5, 2.5], [3, 0, 2.5], [-3, 0, 2.5]], pitTex(C.pitBack, 11), { uv: (x, y) => [x / 5, y / 5] });
  const pitL = poly([[-3, -4.5, CUT], [-3, -4.5, 2.5], [-3, 0, 2.5], [-3, 0, CUT]], pitTex(C.pitSide, 12), { uv: (x, y, z) => [z / 5, y / 5] });
  const pitR = poly([[3, -4.5, 2.5], [3, -4.5, CUT], [3, 0, CUT], [3, 0, 2.5]], pitTex(C.pitSide, 13), { uv: (x, y, z) => [z / 5, y / 5] });
  const pitFloor = quadXZ(-3, 3, 2.5, CUT, -4.5, pitTex(C.pitFloor, 14), (x, y, z) => [x / 5, z / 5]);
  S.add(pitBack, pitL, pitR, pitFloor);
  [[-1.6, 4.9, 0.34], [-1.0, 5.2, 0.26], [1.7, 4.4, 0.3], [0.6, 5.3, 0.22], [2.2, 5.2, 0.24]].forEach(([x, z, r], i) => S.add(at(ball(r, C.pebble[i % 3], 1.3, 0.4, 1), x, -4.46, z)));

  // pebbles, cracks and worms in the cut face
  for (let i = 0; i < 170; i++) {
    const x = -78 + R() * 112, y = -1.2 - Math.pow(R(), 0.7) * 22, r = 0.2 + R() * 0.36;
    if (Math.abs(x) < 3.9 && y > -6.6) continue;
    if (x < -24 && Math.abs(y - tun(x)) < 1.6) continue;
    const p = ball(r, C.pebble[i % 3], 1 + R() * 0.5, 0.7 + R() * 0.3, 0.45);
    p.rotation.z = (R() - 0.5) * 1.2;
    S.add(at(p, x, y, CUT));
  }
  // roots: dark hand-drawn lines that fork
  for (const x0 of [-17.5, -10.6, -5.6, 5.4, 9.4, 14.8, 21, -48, -36]) {
    const lim = (x) => (x0 < 0 && x0 > -8 ? Math.min(x, -3.5) : x0 > 0 && x0 < 8 ? Math.max(x, 3.5) : x);
    let x = x0, y = surf(x0) - 0.34;
    const pts = [[x, y]];
    for (let k = 0; k < 6; k++) { x = lim(x + (R() - 0.5) * 1.0); y -= 0.5 + R() * 0.8; pts.push([x, y]); }
    S.add(noOutline(ribbon(pts, 0.14, C.crack, CUT + 0.03, 24)));
    const b0 = pts[2], dir = R() > 0.5 ? 1 : -1;
    S.add(noOutline(ribbon([b0, [lim(b0[0] + 0.5 * dir), b0[1] - 0.7], [lim(b0[0] + 0.7 * dir), b0[1] - 1.7]], 0.1, C.crack, CUT + 0.03, 12)));
  }
  [[-5.4, -3.6], [4.9, -6.2], [-11, -7.5], [9.5, -2.8]].forEach(([x, y], i) => {
    const pts = Array.from({ length: 9 }, (_, k) => [x + k * 0.22, y + Math.sin(k * 1.5 + i) * 0.16]);
    S.add(ribbon(pts, 0.2, flat('#f29aa6', { side: THREE.DoubleSide }), CUT + 0.05, 24));
  });

  // ------------------------------------------------------------------ backdrop
  const dunes = [[C.dune1, -95, 30, 0.16, 12], [C.dune2, -175, 55, 0.15, 10], [C.dune3, -290, 90, 0.15, 8]];
  dunes.forEach(([col, z, r, sy, n], row) => {
    const rowG = group();
    S.add(rowG);
    for (let i = 0; i < n; i++) {
      const x = -330 + (i + 0.5 + (R() - 0.5) * 0.5) * (660 / n);
      if (row === 0 && x < -40) continue;
      rowG.add(at(ball(r * (0.8 + R() * 0.5), col, 1.6, sy * (0.75 + R() * 0.6), 0.6), x, -1.5, z));
    }
    soft(oneShape(rowG));
  });
  const mountain = (x, z, r, h, col, base = 0, seed = 1) => {
    const cap = peak(r, h, C.snow, seed, 0, 0.26, h * 0.1);
    cap.scale.set(1.03, 1, 1.03); cap.position.y = 0.3;
    return at(group(soft(peak(r, h, col, seed)), soft(cap)), x, base, z);
  };
  S.add(mountain(-104, -34, 44, 56, '#cdb79d', 9, 2), mountain(-152, -70, 56, 72, '#c2ab92', 9, 5), mountain(-76, -92, 46, 48, '#d6c3ab', 9, 8));
  [[-280, 70], [-200, 96], [-120, 64], [-40, 84], [40, 60], [120, 92], [200, 66], [280, 86]].forEach(([x, h], i) => S.add(mountain(x, -405, h * 1.05, h, i % 2 ? '#b4c2e8' : '#a8b8e2', -4, i * 1.7 + 1)));

  const sun = noOutline(group(ball(13, flat('#ffe680')), ball(19, glass('#fff3b8', 0.4)), ball(26, glass('#fff3b8', 0.18))));
  const moon = noOutline(group(ball(9, flat('#f6f3e2')), ball(13, glass('#dfe6ff', 0.22))));
  S.add(sun, moon);
  const clouds = [[-70, 118, 9, 11], [40, 140, 7, 12], [120, 92, 6, 13], [-160, 150, 8, 14]].map(([x, y, s, seed]) => {
    const c = soft(clump('#fffaf0', seed, 5, 1.5, 1));
    c.scale.set(s, s * 0.8, s * 0.3);
    c.userData.x0 = x;
    return at(c, x, y, -395);
  });
  S.add(...clouds);

  // fence + rows of round bushes, like a garden wall behind the site
  const fence = group(at(box(92, 0.2, 0.14, C.wood), 20, 1.2, -6.5), at(box(92, 0.2, 0.14, C.wood), 20, 0.62, -6.5));
  for (let x = -24; x <= 66; x += 4.5) fence.add(at(box(0.3, 1.6, 0.3, C.wood), x, 0.8, -6.5));
  S.add(fence);
  const bush = (x, z, r, col) => at(ball(r, col, 1.2, 0.86, 0.9), x, r * 0.22, z);
  for (let x = -23; x < 70; x += 4.2 + R() * 1.6) S.add(bush(x, -9.5 - R() * 1.5, 1.7 + R() * 0.9, R() > 0.5 ? C.shrub : C.shrub2));
  for (let x = -20; x < 90; x += 8 + R() * 5) S.add(bush(x, -30 - R() * 6, 3 + R() * 1.6, R() > 0.5 ? C.shrub : C.shrubFar));
  for (let x = -10; x < 120; x += 15 + R() * 10) S.add(bush(x, -62 - R() * 10, 5 + R() * 2.5, C.shrubFar));
  [[-34, -6, 1.3], [-45, -10, 1.5], [-56, -4, 1.1], [17.5, 1.5, 0.8], [27, 2.5, 0.9]].forEach(([x, z, r], i) => S.add(at(ball(r, i % 2 ? C.shrub : C.shrub2, 1.2, 0.86, 0.9), x, surf(x) + r * 0.22, z)));
  [[6.5, -2, 0.6], [26, 0.2, 0.7], [-31, 1, 0.5], [20, -3, 0.9], [-52, -3, 0.9], [12, 4.8, 0.35], [-12.5, 5.2, 0.3]].forEach(([x, z, s]) => S.add(at(ball(s, '#d8c6a8', 1.3, 0.7, 1), x, surf(x) + s * 0.2, z)));

  // dry grass tufts along the cut edge
  for (let i = 0; i < 22; i++) {
    const x = -24 + R() * 54;
    if (Math.abs(x) < 7.2 || (x > -22 && x < -8)) continue;
    const g = group();
    for (let k = 0; k < 4; k++) { const b = at(cone(0.07, 0.55 + R() * 0.35, '#a9b256', 5), 0, 0.3, 0); const piv = group(b); piv.rotation.z = (k - 1.5) * 0.3; g.add(piv); }
    S.add(at(oneShape(g), x, 0, 5.75));
  }

  // date palms
  const palm = (x, z, h, seed) => {
    const g = group();
    let px = 0;
    for (let k = 0; k < 5; k++) { const seg = at(cyl(0.3 - k * 0.02, 0.36 - k * 0.02, h / 5 + 0.05, C.trunk, 10), px, (k + 0.5) * (h / 5), 0); px += 0.12 * Math.sin(seed + k * 0.6); g.add(seg); }
    const crown = at(group(), px, h, 0);
    for (let i = 0; i < 8; i++) {
      const f = group(at(ball(1, i % 2 ? C.palm : '#4c9a42', 1.25, 0.13, 0.42), 1.25, 0, 0), at(ball(1, i % 2 ? C.palm : '#4c9a42', 1.0, 0.12, 0.36), 2.9, -0.55, 0));
      f.children[1].rotation.z = -0.55;
      f.rotation.set(0, (i / 8) * PI * 2 + seed, 0.18);
      crown.add(oneShape(f));
    }
    crown.add(at(ball(0.42, '#e58a2e', 1, 1.3, 1), 0.3, -0.5, 0.3), at(ball(0.36, '#e58a2e', 1, 1.3, 1), -0.35, -0.55, -0.1), at(ball(0.5, C.trunk), 0, 0, 0));
    g.add(crown);
    return at(g, x, 0, z);
  };
  S.add(palm(21, -3.5, 7.5, 1), palm(25.5, -8.5, 9.5, 2.4), palm(13.5, -12, 8.5, 4), palm(-15, -13, 9, 5.5), palm(38, -14, 8, 0.4));

  // a little mud-brick village with a wind tower
  const house = (x, z, w, h, d, domed) => {
    const g = group(at(box(w, h, d, C.house), 0, h / 2, 0), noOutline(at(box(w * 0.22, h * 0.5, 0.1, flat('#6b4526')), w * 0.15, h * 0.25, d / 2 + 0.03)), noOutline(at(box(w * 0.14, h * 0.16, 0.1, flat('#6b4526')), -w * 0.25, h * 0.62, d / 2 + 0.03)));
    if (domed) g.add(at(ball(w * 0.36, '#efc991', 1, 0.8, 1), 0, h, 0));
    return at(g, x, 0, z);
  };
  S.add(house(34, -44, 9, 5.5, 7, true), house(46, -50, 8, 6.5, 7, false), house(22, -52, 7, 5, 6, true), house(58, -42, 7, 4.6, 6, true));
  S.add(at(group(at(box(2.6, 12, 2.6, '#ddab6c'), 0, 6, 0), ...[-0.7, 0, 0.7].map((dx) => noOutline(at(box(0.36, 2.6, 0.1, flat('#6b4526')), dx, 10, 1.33)))), 46, 0, -50));

  // ------------------------------------------------------------------ person ("you"): egg body, ball head, capsule arms
  const YOU_S = 1.0;
  const you = (() => {
    const g = group();
    const tunic = mat(C.robe), skin = mat(C.skin), trousers = mat('#6b4a33');
    const legs = oneShape(group(at(cyl(0.2, 0.21, 0.5, trousers, 14), -0.23, 0.25, 0), at(cyl(0.2, 0.21, 0.5, trousers, 14), 0.23, 0.25, 0)));
    const body = at(ball(0.6, tunic, 1, 1.22, 0.92), 0, 1.08, 0);
    const belt = at(cyl(0.535, 0.5, 0.17, C.belt, 26), 0, 0.68, 0); belt.scale.z = 0.92;
    const head = at(ball(0.45, skin), 0, 2.06, 0.02);
    const nose = at(ball(0.075, '#e9b386'), 0, 2.02, 0.47);
    const face = noOutline(group(
      at(ball(0.05, flat('#2a1c12')), -0.17, 2.12, 0.43), at(ball(0.05, flat('#2a1c12')), 0.17, 2.12, 0.43),
      at(ball(0.1, flat(C.blush), 1, 0.8, 0.3), -0.27, 1.96, 0.365), at(ball(0.1, flat(C.blush), 1, 0.8, 0.3), 0.27, 1.96, 0.365)));
    // turban: three wraps so the ink line draws the folds
    const cloth = mat(C.turban);
    const w1 = at(ball(0.54, cloth, 1, 0.62, 1), 0, 2.36, 0), w2 = at(ball(0.47, cloth, 1, 0.6, 1), 0.05, 2.5, -0.02), w3 = at(ball(0.3, cloth, 1, 0.7, 1), -0.08, 2.66, 0);
    w1.rotation.z = 0.16; w2.rotation.z = -0.24; w3.rotation.z = 0.2;
    const band = at(ball(0.11, C.red), 0.3, 2.5, 0.36);
    const arm = (sx) => {
      const a = group(at(capsule(0.15, 0.42, tunic), 0, -0.34, 0), at(ball(0.17, skin), 0, -0.74, 0));
      a.position.set(sx * 0.56, 1.52, 0);
      a.rotation.z = sx * 0.6;
      return a;
    };
    const armL = arm(-1), armR = arm(1);
    const grip = at(cyl(0.045, 0.045, 0.42, '#b98a52', 8), 0, 0.82, 0); grip.rotation.z = PI / 2;
    const tool = group(at(cyl(0.055, 0.055, 2.5, '#c59a62', 8), 0, -0.45, 0), grip, at(box(0.5, 0.6, 0.09, '#aeb7c1'), 0, -1.95, 0));
    tool.position.set(0.62, 1.1, 0.62);
    g.add(legs, body, belt, head, nose, face, w1, w2, w3, band, armL, armR, tool);
    g.userData = { armL, armR, tool };
    S.add(g);
    return g;
  })();
  const stops = [
    { t: -1, x: -4.35, z: 4.3, dig: 1, ry: 0.85 },
    { t: T('dome') - 0.3, x: -7.3, z: 4.6, ry: 0.5 },
    { t: T('mix') - 0.5, x: 8.7, z: 4.0, ry: 0.95, dig: 0.6 },
    { t: T('warm') - 0.2, x: -7.0, z: 4.6, ry: 0.5 },
    { t: T('tunnel') - 0.4, x: -24.6, z: 4.6, ry: -0.7, dig: 1 },
    { t: T('tunnel', 'water') + 0.6, x: -21.9, z: 5.0, ry: 0.3 },
    { t: T('carry') - 0.2, x: -7.6, z: 5.1, ry: -0.5, dig: 1 },
    { t: T('carry', 'bury'), x: -7.6, z: 5.1, ry: 0.5 },
    { t: LOOP - 0.1, x: -4.35, z: 4.3, dig: 1, ry: 0.85 },
  ];

  const dirtPile = oneShape(group(at(ball(1.0, C.pitSide, 1.3, 0.55, 1), 0, 0, 0), at(ball(0.6, C.pitBack, 1.2, 0.6, 1), 0.9, 0, 0.3)));
  S.add(at(dirtPile, -6.9, 0.05, 3.6));
  const clods = Array.from({ length: 4 }, (_, i) => { const m = ball(0.17 + (i % 2) * 0.06, C.pitSide); m.userData.ph = i / 4; S.add(m); return m; });

  // ------------------------------------------------------------------ ice blocks in the pit
  const blocks = [];
  const ICE = [iceMats(1), iceMats(2), iceMats(3)];
  for (let L = 0; L < 3; L++) for (let r = 0; r < 2; r++) for (let c = 0; c < 3; c++) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(1.8, 1.16, 1.46), ICE[(L * 2 + r + c) % 3]);
    const i = blocks.length;
    m.rotation.y = (R() - 0.5) * 0.09;
    blocks.push({ m, home: [-1.95 + c * 1.95 + (R() - 0.5) * 0.08, -4.5 + 0.6 + L * 1.2, 3.35 + r * 1.6], i, src: [-19.6 + (i % 6) * 2.0, 0.75, -0.3 + Math.floor(i / 6) * 2.0] });
    S.add(m);
  }
  // meltwater: a blobby cartoon puddle with a white glint
  const wet = flat(C.water);
  const puddle = at(group(
    oneShape(group(at(cyl(1, 1, 0.1, wet, 30), 0, 0, 0), at(cyl(0.62, 0.62, 0.1, wet, 24), 0.95, 0, 0.5), at(cyl(0.55, 0.55, 0.1, wet, 24), -0.9, 0, -0.45))),
    noOutline(at(ball(0.3, flat('#ffffff'), 1.5, 0.05, 0.32), -0.25, 0.07, 0.3)), noOutline(at(ball(0.12, flat('#ffffff'), 1.2, 0.05, 0.5), 0.45, 0.07, 0.45))), 0, -4.44, 4.2);
  puddle.children[0].scale.set(2.5, 1, 1.25); puddle.children[1].scale.x = 2.2; puddle.children[2].scale.x = 2.2;
  const straw = at(box(5.96, 0.55, 3.46, mat(C.straw, { map: marks('#ffffff', 'rgba(170,120,30,0.6)', 8, { count: 60, ring: 0, len: 16, vertical: false, width: 2.2 }) })), 0, -0.62, 4.25);
  S.add(puddle, straw);

  // ------------------------------------------------------------------ the dome (back half; the front is cut away)
  const ringTex = bricks(5); ringTex.repeat.set(4.5, 1);
  const outM = mat(C.mudOut, { map: ringTex }), inM = mat(C.mudIn, { side: THREE.BackSide, map: ringTex }), cutM = mat(C.mudCut), topM = mat(C.mudOut);
  const dome = at(group(), 0, 0, CUT);
  S.add(dome);
  const NR = 8, HR = 1.3, DH = NR * HR;
  const Rof = (y) => 1.2 + 5.1 * Math.pow(1 - y / DH, 0.7), thick = (y) => 1.5 - 0.9 * (y / DH);
  const rings = [], innerProfile = [];
  for (let i = 0; i < NR; i++) {
    const y0 = i * HR, y1 = y0 + HR;
    const Rb = Rof(y0), Rt = Rof(y1) + 0.22, rb = Rb - thick(y0), rt = Rt - thick(y1);
    const g = group();
    const half = (a, b, m) => at(new THREE.Mesh(new THREE.CylinderGeometry(a, b, HR, 40, 1, true, PI / 2, PI), m), 0, y0 + HR / 2, 0);
    const led = new THREE.Mesh(new THREE.RingGeometry(rt, Rt, 40, 1, 0, PI), topM);
    led.rotation.x = -PI / 2; led.position.y = y1;
    g.add(half(Rt, Rb, outM), half(rt, rb, inM), led,
      poly([[-Rb, y0, 0], [-rb, y0, 0], [-rt, y1, 0], [-Rt, y1, 0]], cutM),
      poly([[rb, y0, 0], [Rb, y0, 0], [Rt, y1, 0], [rt, y1, 0]], cutM));
    rings.push(g); dome.add(g);
    innerProfile.push({ y0, y1, rb, rt });
  }
  oneShape(dome);
  const ventCap = group(
    at(new THREE.Mesh(new THREE.CylinderGeometry(0.05, 1.45, 1.3, 40, 1, true, PI / 2, PI), outM), 0, DH + 0.65, 0),
    poly([[-1.45, DH, 0], [1.45, DH, 0], [0.05, DH + 1.3, 0], [-0.05, DH + 1.3, 0]], cutM));
  oneShape(ventCap);
  const capPivot = at(group(ventCap), 0, 0, CUT);
  S.add(capPivot);
  // tinted "air" panes over the cut opening
  const airPts = [];
  innerProfile.forEach((p) => airPts.push([-p.rb, p.y0], [-p.rt, p.y1]));
  [...innerProfile].reverse().forEach((p) => airPts.push([p.rt, p.y1], [p.rb, p.y0]));
  const airUp = slab(airPts, glass('#ff7a45', 0), 0.03);
  dome.add(airUp);
  const airPit = slab([[-3, -4.5], [3, -4.5], [3, 0], [-3, 0]], glass('#ff7a45', 0), CUT + 0.01);
  S.add(airPit);
  // crumbs for the "crumbles in the rain" beat
  const crumbs = [[-5.6, 2.4], [-4.3, 5.4], [4.9, 3.9], [3.2, 7.2], [-2.9, 8.1], [5.6, 1.6]].map(([x, y], i) => {
    const m = box(0.5 + (i % 3) * 0.12, 0.4, 0.4, C.mudCut);
    m.userData = { x, y, vx: (x > 0 ? 1 : -1) * (0.6 + (i % 2) * 0.5) };
    S.add(m);
    return m;
  });
  const rainCloud = clump('#8b929b', 41, 5, 1.5, 1.25);
  rainCloud.scale.set(2.6, 2.0, 1.2);
  S.add(rainCloud);
  const drops = Array.from({ length: 22 }, (_, i) => {
    const d = noOutline(box(0.07, 0.75, 0.07, flat('#8ec3ee')));
    d.userData = { ox: (R() - 0.5) * 12, oz: (R() - 0.5) * 2, ph: R() };
    S.add(d);
    return d;
  });

  // ------------------------------------------------------------------ mixing station + goat
  const station = at(group(
    at(box(3.5, 0.75, 1.9, C.wood), 0, 0.72, 0),
    at(box(0.32, 0.4, 1.7, '#9a683d'), -1.3, 0.2, 0), at(box(0.32, 0.4, 1.7, '#9a683d'), 1.3, 0.2, 0)), 11.6, 0, 3.4);
  const mixM = mat(C.mudOut);
  station.add(at(box(3.1, 0.14, 1.5, mixM), 0, 1.08, 0));
  S.add(station);
  const ingredients = [
    { word: 'lime', label: 'lime', mesh: at(cone(0.55, 0.7, '#fbfbf4', 14), 0, 0, 0) },
    { word: 'ash', label: 'ash', mesh: at(cone(0.55, 0.6, '#8d8d8d', 14), 0, 0, 0) },
    { word: 'egg', label: 'egg whites', mesh: oneShape(group(at(ball(0.3, '#fff5df', 1, 1.3, 1), -0.25, 0, 0), at(ball(0.3, '#fff5df', 1, 1.3, 1), 0.3, 0.05, 0))) },
    { word: 'goat', label: 'goat hair', mesh: oneShape(group(at(ball(0.26, C.goat), -0.18, 0, 0), at(ball(0.3, C.goat), 0.14, 0.08, 0), at(ball(0.22, C.goat), 0, -0.14, 0.1))) },
  ];
  ingredients.forEach((g, i) => { g.x = 10.4 + i * 0.8; S.add(g.mesh); });
  const goat = (() => {
    const g = group();
    const wool = mat(C.goat), dk = mat('#6d5642');
    const body = oneShape(group(at(ball(0.85, wool, 1.2, 0.82, 0.78), 0, 1.25, 0), at(ball(0.5, wool), 0.78, 1.4, 0), at(ball(0.5, wool), -0.62, 1.45, 0), at(ball(0.45, wool), 0.1, 1.82, 0), at(ball(0.4, wool), -0.2, 0.95, 0.2)));
    const head = oneShape(group(at(ball(0.44, wool, 1.1, 1, 0.92), -1.2, 2.05, 0), at(ball(0.27, wool, 1.15, 0.85, 0.9), -1.58, 1.9, 0)));
    const nosetip = noOutline(at(ball(0.07, flat('#e59a94'), 1, 0.8, 1.6), -1.86, 1.93, 0));
    const beard = at(cone(0.12, 0.42, wool, 8), -1.5, 1.52, 0); beard.rotation.z = PI;
    const ears = [-1, 1].map((sd) => { const e = at(ball(0.2, '#ecd9c6', 1.5, 0.5, 0.7), -0.92, 2.12, sd * 0.42); e.rotation.set(0, sd * 0.5, 0.5); return e; });
    const horns = [-1, 1].map((sd) => { const h = at(cone(0.1, 0.55, C.horn, 8), -1.0, 2.58, sd * 0.2); h.rotation.z = -0.65; return h; });
    const eye = group(at(ball(0.14, flat('#ffffff')), -1.3, 2.14, 0.34), noOutline(at(ball(0.075, flat('#1e140c')), -1.36, 2.13, 0.45)), noOutline(at(ball(0.028, flat('#ffffff')), -1.39, 2.17, 0.51)));
    const legs = [-0.6, -0.28, 0.42, 0.74].map((x, i) => oneShape(group(at(cyl(0.11, 0.1, 0.8, '#e6dac6', 10), x, 0.5, i % 2 ? 0.28 : -0.28), at(cyl(0.12, 0.13, 0.2, dk, 10), x, 0.1, i % 2 ? 0.28 : -0.28))));
    const tail = at(ball(0.18, wool, 1, 1, 1), 1.1, 1.62, 0);
    g.add(...legs, body, head, nosetip, beard, ...ears, ...horns, eye, tail);
    g.rotation.y = 0.35;
    S.add(at(g, 15.7, 0, 3.6));
    return g;
  })();

  // ------------------------------------------------------------------ qanat
  const aqPts = [];
  for (let a = 0; a < 28; a++) { const th = (a / 28) * PI * 2; aqPts.push([-86 + Math.cos(th) * 15 * (1 + 0.08 * Math.sin(th * 3)), 3.1 + Math.sin(th) * 3.3]); }
  const aquifer = slab(aqPts, flat(C.aquifer), CUT + 0.03);
  const tunnelPts = [[-27.3, tun(-27.3)], [-73, tun(-73)]];
  const tunnelR = ribbon(tunnelPts, 1.05, C.tunnel, CUT + 0.04, 80);
  const waterR = ribbon([[-73, tun(-73) - 0.26], [-27.3, tun(-27.3) - 0.26]], 0.44, C.water, CUT + 0.06, 80);
  S.add(aquifer, tunnelR, noOutline(waterR));
  const shafts = [-34, -41, -48, -55, -62, -69].map((x) => {
    const h = surf(x) - tun(x);
    const sh = group(at(box(0.7, h, 0.05, flat(C.tunnel)), 0, -h / 2, 0));
    sh.position.set(x, surf(x), CUT + 0.04);
    const mound = oneShape(group(at(ball(0.95, C.sandDark, 1, 0.42, 1), 0, 0, 0), noOutline(at(cyl(0.36, 0.36, 0.1, flat(C.tunnel), 14), 0, 0.38, 0))));
    mound.position.set(x, surf(x), CUT - 1.1);
    S.add(sh, mound);
    return { sh, mound, x };
  });
  const outlet = oneShape(group(at(box(0.3, 0.9, 0.9, C.rock), -0.5, 0.45, 0), at(box(0.3, 0.9, 0.9, C.rock), 0.5, 0.45, 0), at(box(1.5, 0.3, 1.0, C.rock), 0, 1.0, 0)));
  S.add(at(outlet, -26.6, 0, 3.2));
  const channel = at(group(at(box(6.4, 0.08, 0.7, C.water), 3.2, 0.05, 0)), -26.9, 0, 3.2);
  S.add(channel);

  // basin / pools / shade wall
  const curb = (w, d, x, z) => at(box(w, 0.5, d, C.wall), x, 0.25, z);
  const basin = at(group(at(box(12.5, 0.1, 6.5, '#b98a57'), 0, 0.05, 0), oneShape(group(curb(12.9, 0.4, 0, -3.25), curb(12.9, 0.4, 0, 3.25), curb(0.4, 6.5, -6.25, 0), curb(0.4, 6.5, 6.25, 0)))), -14.6, 0, 1.7);
  const waterTex = streaks(3); waterTex.repeat.set(2, 1);
  const waterM = flat(C.water, { map: waterTex });
  const basinWater = at(group(at(box(12.1, 0.1, 6.1, waterM), 6.05, 0, 0)), -6.05, 0.33, 0);
  const dividers = group(at(box(0.32, 0.5, 6.1, C.wall), -2.05, 0.25, 0), at(box(0.32, 0.5, 6.1, C.wall), 2.05, 0.25, 0));
  basin.add(basinWater, dividers);
  S.add(basin);
  const wallTex = bricks(9); wallTex.repeat.set(1, 2.5);
  const wallSegs = Array.from({ length: 6 }, (_, i) => {
    const m = at(box(2.26, 5, 1.0, mat(i % 2 ? C.wall : '#d4b481', { map: wallTex })), -21.4 + 1.13 + i * 2.26, 2.5, -2.6);
    S.add(m);
    return m;
  });
  const shadowM = glass('#27304f', 0.3);
  const shadow = at(group(at(new THREE.Mesh(new THREE.PlaneGeometry(13.6, 7.4), shadowM), 0, 0, 3.7)), -14.6, 0.56, -2.1);
  shadow.children[0].rotation.x = -PI / 2;
  S.add(shadow);

  // trench in the pit floor
  const trench = at(group(at(box(1.7, 1.0, 0.06, flat('#7d5330')), 0, -0.5, 0)), 2.0, -4.5, CUT + 0.03);
  const trenchWaterM = flat(C.water);
  const trenchWater = at(group(at(box(1.5, 0.8, 0.05, trenchWaterM), 0, 0.4, 0)), 2.0, -5.45, CUT + 0.05);
  const meltStrip = at(group(at(box(5.9, 0.3, 0.3, C.water), 0, 0.15, 0)), 0, -4.5, 5.82);
  S.add(trench, noOutline(trenchWater), meltStrip);
  const drips = Array.from({ length: 5 }, (_, i) => { const d = ball(0.13, C.water, 0.85, 1.25, 0.85); d.userData = { x: -2.2 + i * 1.1, ph: i * 0.23 }; S.add(d); return d; });

  // dessert
  const dessert = oneShape(group(at(ball(1.0, '#3fb7c9', 1, 0.6, 1), 0, 0.75, 0), at(cyl(0.45, 0.6, 0.3, '#3fb7c9', 16), 0, 0.15, 0)));
  const scoops = group(at(ball(0.5, '#fff7ea'), -0.35, 1.35, 0), at(ball(0.5, '#ffd9e2'), 0.4, 1.38, 0), at(ball(0.48, '#fff7ea'), 0, 1.8, 0));
  const dessertG = at(group(dessert, scoops), 8.6, 0, 4.6);
  dessertG.scale.setScalar(1.25);
  S.add(dessertG);

  // ------------------------------------------------------------------ per-frame update
  const col = new THREE.Color();
  const mix3 = (a, b, k) => [lerpColor(new THREE.Color(), a[0], b[0], k), lerpColor(new THREE.Color(), a[1], b[1], k)];
  const present = (t, t0, t1 = LOOP) => popWin(t, t0, t1);
  const STAR = `<svg width="54" height="54" viewBox="0 0 54 54"><path d="M27 2 L32 22 L52 27 L32 32 L27 52 L22 32 L2 27 L22 22 Z" fill="#fff" stroke="#3a2a1e" stroke-width="3" stroke-linejoin="round"/></svg>`;
  const CRACK = `<svg width="90" height="120" viewBox="0 0 90 120"><path d="M40 4 L52 30 L34 52 L56 80 L42 116 M52 30 L74 40 M34 52 L12 62" fill="none" stroke="#3a2a1e" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></svg>`;

  function update(t) {
    // ---------- sky, sun, night
    const nightA = win(t, T('night', 'clear') - 0.5, T('night', 'dawn') + 0.2, 1.1, 1.2);
    const nightB = win(t, T('trench', 'next') - 0.2, T('trench', 'freezes') + 1.0, 0.7, 0.8);
    const night = Math.max(nightA, nightB);
    const noon = win(t, T('melt', 'noon') - 0.3, T('dome'), 0.8, 0.8) + win(t, T('hot') - 0.2, T('wall'), 0.8, 0.8);
    const rain = win(t, T('mud', 'crumbles') - 0.6, T('mix') + 0.1, 0.6, 0.6);
    const dawn = win(t, T('night', 'dawn') - 0.2, T('t_wall') + 0.3, 0.9, 1.2);
    let sky = mix3(SKY.day, SKY.noon, noon);
    sky = [sky[0].lerp(col.set(SKY.rain[0]), rain * 0.9), sky[1].lerp(col.set(SKY.rain[1]), rain * 0.9)];
    sky = [sky[0].lerp(col.set(SKY.dawn[0]), dawn * (1 - night)), sky[1].lerp(col.set(SKY.dawn[1]), dawn * (1 - night))];
    sky = [sky[0].lerp(col.set(SKY.night[0]), night), sky[1].lerp(col.set(SKY.night[1]), night)];
    stage.skyU.top.value.copy(sky[0]); stage.skyU.horizon.value.copy(sky[1]);
    stage.skyU.stars.value = night;
    stage.postU.tint.value.set('#7d92dc').lerp(col.set('#aab4c0'), rain > night ? 1 : 0);
    stage.postU.tintAmt.value = Math.max(night * 0.62, rain * 0.35);
    const cp = stage.camera.position;
    sun.position.set(cp.x * 0.85 + 62, lerp(92, -60, night) + noon * 6, -400);
    sun.scale.setScalar(1 + noon * 0.55 + 0.03 * Math.sin(t * 3));
    moon.position.set(cp.x * 0.85 - 38, lerp(-60, 108, night), -400);
    clouds.forEach((c, i) => { c.position.x = cp.x * 0.8 + c.userData.x0 + t * (0.5 + i * 0.15); });

    // ---------- you
    let a = stops[0], b = null;
    for (const s of stops) { if (t >= s.t) a = s; }
    const idx = stops.indexOf(a);
    const prev = stops[Math.max(0, idx - 1)];
    const mv = idx === 0 ? 1 : clamp01((t - a.t) / 0.5);
    const far = Math.hypot(a.x - prev.x, a.z - prev.z) > 6;
    let px, pz, sc = 1, hopY = 0;
    if (far) { sc = mv < 0.5 ? 1 - ease.in(mv * 2) : pop(mv, 0.5, 0.5); px = mv < 0.5 ? prev.x : a.x; pz = mv < 0.5 ? prev.z : a.z; }
    else { const e = ease.inOut(mv); px = lerp(prev.x, a.x, e); pz = lerp(prev.z, a.z, e); hopY = Math.sin(e * PI) * 0.9; }
    const dig = (mv >= 1 ? a.dig || 0 : 0);
    const swing = Math.sin(t * 7.5);
    you.position.set(px, surf(px) + hopY, pz);
    you.rotation.set((a.dig ? 0.1 : 0) + 0.06 * swing * dig, a.ry + 0.08 * Math.sin(t * 1.3), 0);
    setS(you, YOU_S * sc);
    you.userData.tool.rotation.x = -0.72 - 0.22 * swing * dig;
    you.userData.tool.visible = (a.dig || 0) > 0;
    you.userData.armR.rotation.x = (a.dig ? -1.0 : 0.12 * Math.sin(t * 2.2)) - 0.2 * swing * dig;
    you.userData.armR.rotation.z = a.dig ? 0.1 : 0.6;
    you.userData.armL.rotation.x = (a.dig ? -0.35 : -0.12 * Math.sin(t * 2.2));

    const digging = (t < T('hook', 'fill') - 0.3 || t > LOOP + 0.3) ? 1 : 0;
    clods.forEach((m) => {
      const u = (t * 1.19 + m.userData.ph) % 1;
      m.position.set(lerp(-3.9, -6.6, u), 0.6 + Math.sin(u * PI) * 2.6, 4.4 - u * 0.6);
      setS(m, digging * (u < 0.92 ? 1 : 0));
    });
    setS(dirtPile, t < T('dome') - 0.3 ? 1 - ramp(t, T('dome') - 0.6, 0.3) : ramp(t, LOOP + 0.2, 0.3));

    // ---------- ice blocks
    const meltK = ramp(t, T('melt', 'sun'), T('melt', 'puddle') - T('melt', 'sun') + 0.3, ease.inOut);
    const firstGone = t > T('dome') + 0.8;
    for (const bl of blocks) {
      const { m, home, i, src } = bl;
      if (t < T('carry', 'break') - 0.2) {
        // first fill: drop in, then melt
        const t0 = T('hook', 'fill') + 0.15 + i * 0.075;
        const k = ramp(t, t0, 0.55, ease.outBounce);
        const sy = 1 - meltK;
        m.position.set(home[0], lerp(home[1] + 12, lerp(home[1], -4.5 + 0.6 * sy + (home[1] + 3.9) * sy * 0.98, meltK), k) , home[2]);
        setS(m, t >= t0 && !firstGone ? 1 - ease.in(meltK) * 0.96 : 0, Math.max(0.003, sy), 1 - ease.in(meltK) * 0.96);
      } else if (t < LOOP) {
        // harvest: pop up in the pools, then fly into the pit
        const born = pop(t, T('carry', 'break') + (i % 6) * 0.04, 0.3);
        const t0 = T('carry', 'haul') + i * 0.085;
        const k = ramp(t, t0, 0.75, ease.inOut);
        const s = lerp(0.62, 1, k) * born;
        m.position.set(lerp(src[0], home[0], k), lerp(src[1], home[1], k) + Math.sin(k * PI) * 6.5, lerp(src[2], home[2], k));
        m.rotation.z = Math.sin(k * PI) * 0.5;
        setS(m, s, s * (k > 0 ? 1 : 0.5), s);
      } else {
        m.rotation.z = 0;
        m.position.set(...home);
        setS(m, 1 - ramp(t, LOOP, 0.25, ease.in));
      }
    }
    setS(puddle, meltK * (1 - ramp(t, T('dome') + 0.3, 0.5)), 1, meltK);
    setS(straw, present(t, T('carry', 'straw') - 0.1), present(t, T('carry', 'straw') - 0.1), 1);

    // ---------- dome
    const domeGone = ramp(t, LOOP, 0.28, ease.in);
    rings.forEach((g, i) => {
      const t0 = T('dome', 'build') + i * 0.16;
      const k = ramp(t, t0, 0.5, ease.outBounce);
      g.position.y = (1 - k) * 9;
      g.visible = t >= t0 && domeGone < 0.99;
    });
    setS(dome, 1 - domeGone);
    const capIn = ramp(t, T('dome', 'build') + NR * 0.16, 0.5, ease.outBounce);
    const capOut = ramp(t, T('hole', 'hole') - 0.15, 1.0, ease.in);
    capPivot.position.set(capOut * 9, (1 - capIn) * 9 + Math.sin(capOut * PI * 0.6) * 5 - capOut * 2, CUT - capOut * 4);
    capPivot.rotation.z = -capOut * 2.2;
    capPivot.visible = t >= T('dome', 'build') + NR * 0.16 && capOut < 1;
    // mud -> sarooj
    const hardK = ramp(t, T('hard', 'sets') , 1.2);
    const soak = win(t, T('mud', 'soaks'), T('mud', 'crumbles') + 0.2, 0.5, 0.5);
    lerpColor(outM.color, C.mudOut, C.sarOut, hardK);
    lerpColor(inM.color, C.mudIn, C.sarIn, hardK);
    lerpColor(cutM.color, C.mudCut, C.sarCut, hardK).lerp(col.set('#f08a55'), soak * 0.55);
    topM.color.copy(outM.color);
    // air panes
    const warmK = ramp(t, T('warm', 'air'), 1.0);
    const ventK = ramp(t, T('air', 'rises'), 1.4);
    const coldK = ramp(t, T('air', 'cold'), 1.4);
    const airEnd = 1 - ramp(t, T('dry') - 0.2, 0.8);
    airUp.material.opacity = 0.34 * warmK * (1 - ventK * 0.75) * airEnd;
    airPit.material.opacity = (0.34 * warmK * (1 - coldK) + 0.4 * coldK) * airEnd;
    lerpColor(airPit.material.color, '#ff7a45', '#2f9bff', coldK);

    // rain + crumbs
    const rainOn = win(t, T('mud', 'crumbles') - 0.7, T('mix') + 0.2, 0.5, 0.5);
    rainCloud.position.set(lerp(22, 0.5, ramp(t, T('mud', 'crumbles') - 1.0, 1.1, ease.out)) - ramp(t, T('mix'), 0.9, ease.in) * 26, 16.5, CUT - 1);
    rainCloud.visible = t > T('mud', 'crumbles') - 1.1 && t < T('mix') + 1;
    drops.forEach((d) => {
      const y = 15 - ((t * 1.9 + d.userData.ph) % 1) * 15.5;
      d.position.set(rainCloud.position.x + d.userData.ox, y, CUT - 1 + d.userData.oz);
      d.visible = rainOn > 0.5;
    });
    crumbs.forEach((m, i) => {
      const dt = t - (T('mud', 'crumbles') + i * 0.12);
      const u = m.userData;
      m.visible = dt > 0 && dt < 1.4 && t < T('mix');
      if (m.visible) { m.position.set(u.x + u.vx * dt * 1.6, Math.max(0.2, u.y + 1.5 * dt - 9 * dt * dt), CUT + 0.4); m.rotation.z = dt * 5 * (i % 2 ? 1 : -1); }
    });

    // ---------- mixing station
    const stOn = popWin(t, T('mix') - 0.4, T('t_sarooj') + 1.3);
    setS(station, stOn);
    lerpColor(mixM.color, C.mudOut, C.sarOut, ramp(t, T('mix', 'lime'), T('hard') - T('mix', 'lime')));
    ingredients.forEach((g) => {
      const t0 = T('mix', g.word) - 0.12;
      const inK = pop(t, t0, 0.32);
      const fall = ramp(t, t0 + 0.75, 0.4, ease.in);
      const y = lerp(4.3, 1.1, fall) + Math.sin(t * 4 + g.x) * 0.08 * (1 - fall);
      g.mesh.position.set(lerp(g.x, 11.6, fall), y, 3.4);
      setS(g.mesh, inK * (1 - fall) * 1.7);
      const lk = popWin(t, t0 + 0.05, t0 + 0.62, 0.22);
      if (lk > 0) ui.tag('ing-' + g.word, g.label, [11.6, 5.9, 3.4], { cls: 'mid', s: lk });
    });
    const bleat = win(t, T('mix', 'goat') - 0.1, T('mix', 'goat') + 0.9, 0.1, 0.2);
    goat.position.y = Math.abs(Math.sin((t - T('mix', 'goat')) * 9)) * 0.55 * bleat;
    goat.rotation.z = Math.sin(t * 2.1) * 0.03;
    setS(goat, present(t, T('mix') - 0.2));

    // ---------- qanat
    const digK = ramp(t, T('tunnel', 'dig'), T('tunnel', 'sloping') - T('tunnel', 'dig') + 0.4, ease.inOut);
    ribbonReveal(tunnelR, digK * (1 - domeGone));
    shafts.forEach(({ sh, mound, x }) => {
      const reach = (-27.3 - x) / (73 - 27.3);
      const k = pop(t, T('tunnel', 'dig') + reach * (T('tunnel', 'sloping') - T('tunnel', 'dig') + 0.4), 0.3) * (1 - domeGone);
      setS(sh, 1, k, 1);
      setS(mound, k);
    });
    setS(aquifer, present(t, T('tunnel', 'mountains') - 0.6));
    const flowK = ramp(t, T('tunnel', 'water') - 0.2, T('tunnel', 'all') - T('tunnel', 'water') + 0.2, ease.inOut);
    ribbonReveal(waterR, flowK * (1 - domeGone));
    setS(outlet, present(t, T('tunnel', 'dig') - 0.1));
    const chanK = ramp(t, T('tunnel', 'all'), 0.6) * (1 - domeGone);
    setS(channel, chanK, 1, 1);
    setS(basin, present(t, T('tunnel', 'under') - 0.2));
    // basin water: fills, freezes at night, harvested, refills
    const fillK = ramp(t, T('tunnel', 'all') + 0.5, 0.9, ease.out);
    const harvested = t > T('carry', 'break') - 0.05 ? 1 - ramp(t, T('drip'), 1.2, ease.out) : 0;
    setS(basinWater, Math.max(0.003, fillK * (1 - harvested)), 1, 1);
    const frozen = ramp(t, T('night', 'dawn') - 0.5, 1.4) * (t < T('carry', 'break') ? 1 : 0);
    lerpColor(waterM.color, C.water, C.iceWhite, frozen);
    setS(dividers, present(t, T('wall', 'pools') - 0.15, LOOP));
    wallSegs.forEach((m, i) => {
      const k = t < LOOP ? pop(t, T('wall', 'build') + i * 0.13, 0.4) : 1 - domeGone;
      m.position.y = 2.5 * k;
      setS(m, 1, k, 1);
    });
    const shK = ramp(t, T('wall', 'shade') - 0.5, 0.8, ease.out) * (1 - night) * (1 - domeGone);
    setS(shadow, 1, 1, Math.max(0.003, shK));
    shadow.visible = shK > 0.01;

    // ---------- melt + trench
    const dripOn = win(t, T('drip') , T('trench', 'drains') + 0.6, 0.2, 0.4);
    drips.forEach((d) => {
      const u = (t * 1.25 + d.userData.ph) % 1;
      d.position.set(d.userData.x, lerp(-1.4, -4.3, u * u), 5.85);
      setS(d, dripOn > 0.5 ? 1 - u * 0.3 : 0);
    });
    const stripK = ramp(t, T('drip', 'melts') - 0.5, 1.3) * (1 - ramp(t, T('trench', 'drains'), 1.2));
    setS(meltStrip, 1, Math.max(0.003, stripK), 1);
    meltStrip.visible = stripK > 0.01;
    setS(trench, 1, present(t, T('trench', 'trench') - 0.15), 1);
    const twK = ramp(t, T('trench', 'drains'), 1.1) * (1 - domeGone);
    setS(trenchWater, 1, Math.max(0.003, twK), 1);
    trenchWater.visible = twK > 0.01;
    lerpColor(trenchWaterM.color, C.water, C.iceWhite, ramp(t, T('trench', 'freezes') - 0.1, 0.6));

    // ---------- dessert
    setS(dessertG, 1.25 * present(t, T('persia', 'frozen') - 0.1));
    dessertG.rotation.y = Math.sin(t * 1.5) * 0.25;

    // ================= overlay =================
    // hook: sparkle on the ice
    const spark = popWin(t, T('hook', 'freezer') - 0.1, T('melt') + 0.1, 0.3);
    if (spark > 0) { ui.tag('sp1', STAR, [-1.9, 0.5, CUT], { cls: 'icon', s: spark * (0.9 + 0.15 * Math.sin(t * 9)), rot: t * 40 }); ui.tag('sp2', STAR, [2.2, -0.4, CUT], { cls: 'icon', s: spark * 0.65, rot: -t * 50 }); }
    stamp('x-melt', ICON.x, [0, -2.6, CUT], T('melt', 'puddle'), T('dome'));
    // dome numbers
    numTag('ft60', '60 ft<small>tall</small>', [5.7, 8.4, CUT], T('dome', 'sixty') - 0.1, T('t_dome') - 0.3, 0.85);
    numTag('ft6', '6 ft<small>thick</small>', [-5.9, 5.4, CUT], T('dome', 'six', 1) - 0.1, T('t_dome') - 0.3, 0.7);
    // mud: heat arrows soaking in, cracks, X
    const hk = win(t, T('mud', 'soaks') - 0.1, T('mud', 'crumbles'), 0.2, 0.3);
    for (let i = 0; i < 3; i++) {
      const u = ((t * 0.8 + i / 3) % 1);
      if (hk > 0) ui.tag('heat' + i, ICON.arrow('#ff6b3d'), [-9.5 + u * 4.2, 9.5 - i * 2.4 - u * 2.6, CUT], { cls: 'icon', s: hk * (1 - u * 0.4), rot: 122, o: 1 - u * 0.7 });
    }
    [[-5.4, 2.6, -12], [4.4, 5.0, 14], [-3.3, 7.6, 30]].forEach(([x, y, r], i) => {
      const k = popWin(t, T('mud', 'crumbles') + i * 0.14, T('hard', 'sets') + 0.3, 0.2);
      if (k > 0) ui.tag('crack' + i, CRACK, [x, y, CUT], { cls: 'icon', s: k * 0.8, rot: r });
    });
    stamp('x-mud', ICON.x, [0, 4.4, CUT], T('mud', 'rain'), T('mix') - 0.1);
    // hard: heat bounces off, check
    const bk = win(t, T('hard', 'heat') - 0.1, T('t_sarooj') - 0.2, 0.2, 0.3);
    for (let i = 0; i < 3; i++) {
      const u = ((t * 0.9 + i / 3) % 1);
      const inn = u < 0.5, v = inn ? u * 2 : (u - 0.5) * 2;
      if (bk > 0) ui.tag('bnc' + i, ICON.arrow('#ff6b3d'), inn ? [-11 + v * 4.4, 10.5 - i * 2.4 - v * 2.6, CUT] : [-6.6 - v * 3.4, 7.9 - i * 2.4 + v * 3.2, CUT], { cls: 'icon', s: bk * 0.9, rot: inn ? 122 : -48, o: inn ? 1 : 1 - v * 0.8 });
    }
    stamp('ok-hard', ICON.check, [0, 4.6, CUT], T('hard', 'barely') + 0.3, T('t_sarooj') - 0.3);
    // warm: gauge
    const gk = popWin(t, T('warm', 'air') - 0.2, T('t_vent') - 0.4, 0.3);
    if (gk > 0) {
      const level = lerp(lerp(22, 88, warmK), 16, coldK);
      ui.tag('gauge', `<div class="gauge"><i style="height:${level.toFixed(1)}%;background:${level > 50 ? '#e8343f' : '#4aa8ff'}"></i></div>`, { x: 0.86, y: 0.44 }, { cls: 'icon', s: gk });
    }
    // vent arrows
    const up = win(t, T('air', 'hot') - 0.1, T('air', 'cold') + 0.5, 0.2, 0.4);
    for (let i = 0; i < 3; i++) {
      const u = ((t * 0.75 + i / 3) % 1);
      if (up > 0) ui.tag('hot' + i, ICON.arrow('#ff6b3d'), [Math.sin((u + i) * 5) * 0.35, 4.5 + u * 10.5, CUT], { cls: 'icon', s: up * 0.9, o: Math.min(1, u * 5) * (1 - Math.max(0, u - 0.75) * 4) });
    }
    const dn = win(t, T('air', 'cold') - 0.1, T('t_vent') - 0.3, 0.2, 0.3);
    for (let i = 0; i < 3; i++) {
      const u = ((t * 0.7 + i / 3) % 1);
      if (dn > 0) ui.tag('cold' + i, ICON.arrow('#4aa8ff'), [-2 + i * 2, 4.2 - u * 6.5, CUT], { cls: 'icon', s: dn * 0.85, rot: 180, o: Math.min(1, u * 5) * (1 - Math.max(0, u - 0.75) * 4) });
    }
    label('l-hot', 'hot', [2.6, 10.6, CUT], T('air', 'hot'), T('air', 'cold') + 0.4, 'caps');
    label('l-cold', 'cold', [0, -5.4, CUT], T('air', 'sinks'), T('t_vent') - 0.3, 'caps');
    // dry
    stamp('x-dry', ICON.x, [0, -1.6, CUT], T('dry', 'no'), T('tunnel') - 0.1);
    // qanat labels
    label('l-gw', 'groundwater', [-86, 3.1, CUT], T('tunnel', 'mountains') - 0.2, T('tunnel', 'under'), 'caps');
    label('l-shaft', 'air shafts', [-48, surf(-48) + 2.6, CUT], T('tunnel', 'sloping'), T('tunnel', 'under'), 'small');
    // hot pools
    stamp('x-hot', ICON.x, [-14.6, 1.2, 1.7], T('hot', 'freeze'), T('wall') - 0.1);
    const shim = win(t, T('hot', 'days') - 0.2, T('wall'), 0.2, 0.3);
    for (let i = 0; i < 3; i++) {
      const u = ((t * 0.9 + i / 3) % 1);
      if (shim > 0) ui.tag('shim' + i, ICON.arrow('#ff6b3d'), [-18.5 + i * 3.9, 9.5 - u * 6.5, 1.7], { cls: 'icon', s: shim * 0.85, rot: 180, o: Math.min(1, u * 5) * (1 - Math.max(0, u - 0.7) * 3.3) });
    }
    label('l-shade', 'shade', [-14.6, 0.9, 3.4], T('wall', 'shade'), T('night') + 0.2, 'caps');
    // night: heat leaving to the sky
    const rad = win(t, T('night', 'lose') - 0.1, T('night', 'dawn') - 0.2, 0.2, 0.4);
    for (let i = 0; i < 4; i++) {
      const u = ((t * 0.6 + i / 4) % 1);
      if (rad > 0) ui.tag('rad' + i, ICON.arrow('#ffb24a'), [-19.3 + i * 3.2, 1.5 + u * 15, 1.7], { cls: 'icon', s: rad * 0.85, o: Math.min(1, u * 5) * (1 - Math.max(0, u - 0.7) * 3.3) });
    }
    const isp = popWin(t, T('night', 'ice') - 0.15, T('carry') , 0.3);
    if (isp > 0) [[-18.5, 0.5], [-14.4, 3.3], [-10.6, 1.0]].forEach(([x, z], i) => ui.tag('isp' + i, STAR, [x, 0.9, z], { cls: 'icon', s: isp * (0.7 + 0.2 * Math.sin(t * 8 + i * 2)), rot: t * 40 * (i % 2 ? 1 : -1) }));
    label('l-straw', 'straw', [0, 0.9, CUT], T('carry', 'straw') + 0.1, T('drip') - 0.1, 'caps');
    label('l-trench', 'trench', [4.3, -4.9, CUT], T('trench', 'trench'), T('persia') - 0.3, 'caps');
    // payoff
    const lp = popWin(t, T('persia', 'loop') - 0.3, T('persia', 'eating') - 0.2, 0.4);
    if (lp > 0) ui.tag('loop', ICON.loop, { x: 0.5, y: 0.36 }, { cls: 'icon', s: lp * 0.78, rot: (t - T('persia')) * 22 });
    numTag('bc', '400 BC', { x: 0.5, y: 0.36 }, T('persia', 'four') - 0.1, T('persia', 'eating') - 0.1, 1.15);
    label('l-dessert', 'frozen dessert', [8.6, 4.3, 4.6], T('persia', 'frozen') + 0.1, T('reframe') - 0.1, 'small');
    ['no power', 'no fuel', 'no moving parts'].forEach((txt, i) => {
      const w = ['power', 'fuel', 'moving'][i];
      const k = popWin(t, T('reframe', w) - 0.25, LOOP - 0.05, 0.3);
      if (k > 0) ui.tag('no' + i, `<span style="color:#e8343f">✕</span> ${txt.slice(3)}`, { x: 0.5, y: 0.13 + i * 0.062 }, { cls: 'badge', s: k * 1.45, rot: [-3, 2, -2][i] });
    });

    function stamp(key_, html, where, t0, t1) { const k = popWin(t, t0, t1, 0.3); if (k > 0) ui.tag(key_, html, where, { cls: 'icon', s: k * 1.25, rot: -6 }); }
    function label(key_, text, where, t0, t1, cls) { const k = popWin(t, t0, t1, 0.28); if (k > 0) ui.tag(key_, text, where, { cls, s: k }); }
    function numTag(key_, html, where, t0, t1, s = 1) { const k = popWin(t, t0, t1, 0.35); if (k > 0) ui.tag(key_, html, where, { cls: 'big', s: k * s }); }
  }

  return {
    update,
    titles: {
      'ice house': { color: '#35a9f2', dark: '#17629f' },
      sarooj: { color: '#f6b35c', dark: '#a9641c' },
      vent: { color: '#ff7d5c', dark: '#b23c20' },
      qanat: { color: '#22b8a6', dark: '#0f6f63' },
      'shade wall': { color: '#8f74f2', dark: '#4a369f' },
    },
  };
}
