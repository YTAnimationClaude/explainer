// kit.js — small building blocks shared by every episode:
// deterministic random, easing, timeline helpers and toy-like primitives.
import * as THREE from 'three';
export { THREE };

// ---------- deterministic random ----------
export function rng(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ---------- easing + timeline (everything is a pure function of time) ----------
export const clamp01 = (x) => Math.min(1, Math.max(0, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const ease = {
  lin: (x) => x,
  in: (x) => x * x * x,
  out: (x) => 1 - Math.pow(1 - x, 3),
  inOut: (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
  outBack: (x) => 1 + 2.70158 * Math.pow(x - 1, 3) + 1.70158 * Math.pow(x - 1, 2),
  outBounce: (x) => {
    const n = 7.5625, d = 2.75;
    if (x < 1 / d) return n * x * x;
    if (x < 2 / d) return n * (x -= 1.5 / d) * x + 0.75;
    if (x < 2.5 / d) return n * (x -= 2.25 / d) * x + 0.9375;
    return n * (x -= 2.625 / d) * x + 0.984375;
  },
};
/** 0 -> 1 starting at t0 over dur seconds. */
export const ramp = (t, t0, dur, e = ease.inOut) => e(clamp01((t - t0) / dur));
/** 0 -> 1 with an overshoot: things "pop" in. */
export const pop = (t, t0, dur = 0.38) => (t < t0 ? 0 : ease.outBack(clamp01((t - t0) / dur)));
/** 1 inside [t0, t1], easing in/out at the edges. */
export const win = (t, t0, t1, fin = 0.25, fout = 0.25) =>
  Math.min(ramp(t, t0, fin, ease.out), 1 - ramp(t, t1 - fout, fout, ease.in));
/** pop in at t0, pop out at t1 */
export const popWin = (t, t0, t1, d = 0.38) => (t < t1 ? pop(t, t0, d) : 1 - ramp(t, t1, 0.22, ease.in));

export function lerpColor(target, a, b, k) {
  _ca.set(a); _cb.set(b);
  target.copy(_ca).lerp(_cb, clamp01(k));
  return target;
}
const _ca = new THREE.Color(), _cb = new THREE.Color();

/** scale helper that also hides the object when it is fully collapsed */
export function setS(obj, k, sy = k, sz = k) {
  const vis = Math.abs(k) > 0.002 && Math.abs(sy) > 0.002 && Math.abs(sz) > 0.002;
  obj.visible = vis;
  if (vis) obj.scale.set(k, sy, sz);
  return obj;
}

// ---------- materials ----------
export const mat = (color, opts = {}) => new THREE.MeshLambertMaterial({ color, ...opts });
export const flat = (color, opts = {}) => new THREE.MeshBasicMaterial({ color, ...opts });
/** translucent, never outlined (water, glass, shadows, tints) */
export function glass(color, opacity = 0.4, opts = {}) {
  return new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false, side: THREE.DoubleSide, ...opts });
}

// ---------- outline ids ----------
let _oid = 1;
/** everything under obj is outlined as one shape (no internal seams) */
export function oneShape(obj, id = ++_oid + 1000) {
  obj.traverse((o) => { o.userData.oid = id; });
  return obj;
}
/** silhouette only: no ink where the shape creases or intersects itself */
export function soft(obj) {
  obj.traverse((o) => { o.userData.soft = true; });
  return obj;
}
export function noOutline(obj) {
  obj.traverse((o) => { o.userData.noOutline = true; });
  return obj;
}

// ---------- primitives ----------
const asMat = (c) => (c && c.isMaterial ? c : mat(c));
export const at = (o, x, y, z) => { o.position.set(x, y, z); return o; };
export const group = (...kids) => { const g = new THREE.Group(); kids.forEach((k) => k && g.add(k)); return g; };

export const box = (w, h, d, color) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), asMat(color));
export function ball(r, color, sx = 1, sy = 1, sz = 1) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(r, 28, 18), asMat(color));
  m.scale.set(sx, sy, sz);
  return m;
}
export const cyl = (rTop, rBot, h, color, seg = 24) => new THREE.Mesh(new THREE.CylinderGeometry(rTop, rBot, h, seg), asMat(color));
export const cone = (r, h, color, seg = 24) => new THREE.Mesh(new THREE.ConeGeometry(r, h, seg), asMat(color));

/** arbitrary flat polygon from 3D points (fan-triangulated, convex). opts.uv = (x,y,z) => [u,v] */
export function poly(points, color, opts = {}) {
  const pos = [], uv = [];
  for (let i = 1; i < points.length - 1; i++) for (const q of [points[0], points[i], points[i + 1]]) {
    pos.push(...q);
    if (opts.uv) uv.push(...opts.uv(...q));
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  if (opts.uv) g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.computeVertexNormals();
  const m = asMat(color);
  if (opts.double) m.side = THREE.DoubleSide;
  return new THREE.Mesh(g, m);
}

/** flat 2D outline (array of [x,y]) standing in the XY plane at depth z */
export function slab(pts, color, z = 0, holes = []) {
  const s = new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x, y)));
  holes.forEach((h) => s.holes.push(new THREE.Path(h.map(([x, y]) => new THREE.Vector2(x, y)))));
  const m = new THREE.Mesh(new THREE.ShapeGeometry(s, 16), asMat(color));
  m.position.z = z;
  return m;
}

/** ribbon along a 2D path in the XY plane; reveal it with ribbonReveal(mesh, k) */
export function ribbon(pts, width, color, z = 0, steps = 60) {
  // resample evenly so that reveal speed is constant
  const lens = [0];
  for (let i = 1; i < pts.length; i++) lens.push(lens[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const total = lens[lens.length - 1];
  const sample = (d) => {
    let i = 1;
    while (i < pts.length - 1 && lens[i] < d) i++;
    const k = (d - lens[i - 1]) / Math.max(1e-6, lens[i] - lens[i - 1]);
    const dx = pts[i][0] - pts[i - 1][0], dy = pts[i][1] - pts[i - 1][1];
    const L = Math.hypot(dx, dy) || 1;
    return { x: lerp(pts[i - 1][0], pts[i][0], k), y: lerp(pts[i - 1][1], pts[i][1], k), nx: -dy / L, ny: dx / L };
  };
  const pos = [];
  const hw = width / 2;
  let a = sample(0);
  for (let s = 1; s <= steps; s++) {
    const b = sample((total * s) / steps);
    const A1 = [a.x + a.nx * hw, a.y + a.ny * hw, 0], A2 = [a.x - a.nx * hw, a.y - a.ny * hw, 0];
    const B1 = [b.x + b.nx * hw, b.y + b.ny * hw, 0], B2 = [b.x - b.nx * hw, b.y - b.ny * hw, 0];
    pos.push(...A2, ...B2, ...B1, ...A2, ...B1, ...A1);
    a = b;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, color && color.isMaterial ? color : flat(color, { side: THREE.DoubleSide }));
  m.position.z = z;
  m.userData.steps = steps;
  m.userData.sample = (k) => sample(total * clamp01(k));
  return m;
}
export function ribbonReveal(mesh, k) {
  const n = Math.round(mesh.userData.steps * clamp01(k));
  mesh.geometry.setDrawRange(0, n * 6);
  mesh.visible = n > 0;
}

/** speckled, tileable canvas texture (soil, sand, mud...) */
export function speckle(base, dots, seed = 1, size = 256, count = 140) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d');
  g.fillStyle = base;
  g.fillRect(0, 0, size, size);
  const r = rng(seed);
  for (let i = 0; i < count; i++) {
    const x = r() * size, y = r() * size, w = 1.5 + r() * 4.5, h = w * (0.45 + r() * 0.5), rot = (r() - 0.5) * 0.8;
    g.fillStyle = dots[Math.floor(r() * dots.length)];
    for (const ox of [-size, 0, size]) for (const oy of [-size, 0, size]) {
      g.beginPath();
      g.ellipse(x + ox, y + oy, w, h, rot, 0, Math.PI * 2);
      g.fill();
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  return t;
}

/** puffy cloud / bush: a clump of spheres outlined as one silhouette */
export function clump(color, seed = 1, n = 5, spread = 1.6, r0 = 1) {
  const r = rng(seed), g = new THREE.Group(), m = mat(color);
  for (let i = 0; i < n; i++) {
    const k = i / (n - 1) - 0.5;
    const b = ball(r0 * (0.75 + r() * 0.45 - Math.abs(k) * 0.5), m);
    b.position.set(k * spread * 2, r() * 0.35 * r0, (r() - 0.5) * 0.3);
    g.add(b);
  }
  return oneShape(g);
}

function tile(size, draw) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d');
  draw(g, c);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  return t;
}

/** hand-drawn surface marks: short pen dashes and little oval rings (tileable) */
export function marks(base, ink, seed = 1, { size = 256, count = 46, ring = 0.3, len = 9, vertical = true, width = 2.6 } = {}) {
  return tile(size, (g) => {
    g.fillStyle = base; g.fillRect(0, 0, size, size);
    const r = rng(seed);
    g.lineCap = 'round';
    for (let i = 0; i < count; i++) {
      const x = r() * size, y = r() * size, isRing = r() < ring, a = (vertical ? Math.PI / 2 : 0) + (r() - 0.5) * 0.7, L = len * (0.6 + r() * 0.8), w = 3 + r() * 3.5;
      for (const ox of [-size, 0, size]) for (const oy of [-size, 0, size]) {
        g.strokeStyle = ink; g.lineWidth = width;
        g.beginPath();
        if (isRing) { g.ellipse(x + ox, y + oy, w, w * 0.62, a, 0, Math.PI * 2); g.globalAlpha = 0.28; g.fillStyle = ink; g.fill(); g.globalAlpha = 1; }
        else { g.moveTo(x + ox - Math.cos(a) * L / 2, y + oy - Math.sin(a) * L / 2); g.lineTo(x + ox + Math.cos(a) * L / 2, y + oy + Math.sin(a) * L / 2); }
        g.stroke();
      }
    }
  });
}

/** staggered brick courses, drawn light so the material colour tints them */
export function bricks(seed = 1, { size = 256, cols = 2, rows = 2, line = 'rgba(110,70,35,0.3)' } = {}) {
  return tile(size, (g) => {
    const r = rng(seed), bw = size / cols, bh = size / rows;
    for (let j = 0; j < rows; j++) for (let i = -1; i <= cols; i++) {
      const x = i * bw + (j % 2 ? bw / 2 : 0), v = 232 + Math.floor(r() * 23);
      g.fillStyle = `rgb(${v},${v - 3},${v - 9})`;
      g.fillRect(x, j * bh, bw, bh);
      g.strokeStyle = line; g.lineWidth = 2.4;
      g.strokeRect(x, j * bh, bw, bh);
    }
  });
}

/** a soft, round-shouldered mountain. peak(r,h,col,seed,0,0.3,wob) gives just its snowy top with a wavy hem. */
export function peak(r, h, color, seed = 1, k0 = 0, k1 = 1, wob = 0) {
  const pts = [], N = 16;
  for (let i = N; i >= 0; i--) {
    const k = k0 + ((k1 - k0) * i) / N;
    pts.push(new THREE.Vector2(Math.max(0.01, r * (0.5 * k + 0.5 * Math.sqrt(k))), h * (1 - k)));
  }
  const g = new THREE.LatheGeometry(pts, 56);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), z = p.getZ(i), y = p.getY(i), a = Math.atan2(z, x);
    const f = 1 + 0.14 * Math.sin(a * 3 + seed) + 0.06 * Math.sin(a * 5 + seed * 2.3);
    const depth = (h - y) / (h * (k1 - k0)); // 0 at the top ring, 1 at the bottom ring
    p.setX(i, x * f); p.setZ(i, z * f);
    if (wob) p.setY(i, y - wob * depth * depth * (0.5 + 0.5 * Math.sin(a * 7 + seed * 3)));
  }
  g.computeVertexNormals();
  return new THREE.Mesh(g, asMat(color));
}

export const capsule = (r, len, color) => new THREE.Mesh(new THREE.CapsuleGeometry(r, len, 6, 16), asMat(color));

/** soft mottled earth: little lighter and darker flecks, no outlines (tileable) */
export function flecks(base, seed = 1, { size = 256, count = 80 } = {}) {
  return tile(size, (g) => {
    g.fillStyle = base; g.fillRect(0, 0, size, size);
    const r = rng(seed);
    for (let i = 0; i < count; i++) {
      const x = r() * size, y = r() * size, w = 3 + r() * 6, h = w * (0.7 + r() * 0.6);
      g.fillStyle = r() < 0.55 ? 'rgba(255,225,190,0.15)' : 'rgba(60,25,5,0.13)';
      for (const ox of [-size, 0, size]) for (const oy of [-size, 0, size]) g.fillRect(x + ox, y + oy, w, h);
    }
  });
}

/** diagonal light streaks for water and glass; near-white so the material colour shows through */
export function streaks(seed = 1, { size = 256, base = 0.88, n = 3 } = {}) {
  return tile(size, (g) => {
    const v = Math.round(base * 255);
    g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(0, 0, size, size);
    const r = rng(seed);
    g.fillStyle = '#ffffff';
    for (let i = 0; i < n; i++) {
      const x = r() * size, y = r() * size, w = 7 + r() * 12, L = 60 + r() * 70;
      for (const ox of [-size, 0, size]) for (const oy of [-size, 0, size]) {
        g.beginPath(); g.moveTo(x + ox, y + oy); g.lineTo(x + ox + w, y + oy); g.lineTo(x + ox + w - L * 0.55, y + oy + L); g.lineTo(x + ox - L * 0.55, y + oy + L); g.closePath(); g.fill();
      }
    }
  });
}

/** six face materials for a hand-drawn ice block: frosty top, glassy sides with shine marks */
export function iceMats(seed = 1) {
  const face = (top, bot, k) => {
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const g = c.getContext('2d'), r = rng(seed * 7 + k);
    const gr = g.createLinearGradient(0, 0, 0, 128); gr.addColorStop(0, top); gr.addColorStop(1, bot);
    g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
    g.strokeStyle = 'rgba(90,165,220,0.38)'; g.lineWidth = 5; g.lineJoin = 'round'; g.strokeRect(12, 12, 104, 104);
    if (k < 2) {
      const para = (x, y, w, L) => { g.beginPath(); g.moveTo(x, y); g.lineTo(x + w, y); g.lineTo(x + w - L * 0.5, y + L); g.lineTo(x - L * 0.5, y + L); g.closePath(); g.fill(); };
      g.fillStyle = 'rgba(255,255,255,0.85)';
      const x0 = 50 + r() * 26;
      para(x0, 20, 13, 56); para(x0 + 24, 20, 6, 40);
      g.strokeStyle = 'rgba(255,255,255,0.9)'; g.lineWidth = 3; g.lineCap = 'round';
      const cx = 84 + r() * 14;
      g.beginPath(); g.moveTo(cx, 110); g.lineTo(cx + 8, 92); g.lineTo(cx - 2, 80); g.stroke();
      g.fillStyle = 'rgba(255,255,255,0.75)';
      for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(22 + r() * 30, 78 + r() * 30, 2.5 + r() * 2.5, 0, 7); g.fill(); }
    }
    const t = new THREE.CanvasTexture(c); t.anisotropy = 8;
    return new THREE.MeshBasicMaterial({ map: t });
  };
  const side = face('#bfe5fa', '#9dd2f1', 0), front = face('#d8f2fe', '#b4e1f8', 1), top = face('#f5fcff', '#e6f6fe', 2);
  return [side, side, top, top, front, front];
}
