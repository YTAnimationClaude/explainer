# backdrop.py — everything behind the action for episode 001 (a Persian desert oasis), and the soil dressing.
#
#   build_backdrop() -> {'sun', 'moon', 'clouds', 'stars'}      dress_soil()
#
# How the depth is staged (authoring space: x right, y up, z toward the camera):
#   z  -4.5 .. -9  on the base ground: small tufts and stones, the fence (z -6.4), the shrub row (z -8.8)
#   z -12 .. -28   LAND, my own sheet that replaces the base ground from here back (the base ground's
#                  far part is sunk out of sight at build time): the oasis plain with pools, palms,
#                  the village and paler shrubs, ending in a low dune crest at z = -27.5.
#   behind that    the world falls away. The near mountains (left) stand behind the crest; dune ridges
#                  and the far lilac range are upright "flats" (theatre style) below the horizon line,
#                  so a camera looking down 30 degrees still sees layered ridges and a strip of sky.
#                  The flats hang on one empty (FAR) that a driver tips up as the camera levels out,
#                  so wide shots get a tall mountain band instead of an empty sky.
#   z -389 .. -440 clouds, sun, moon, stars.
# Ink: nothing here uses Freestyle. Solid things carry an inverted-hull outline, flats and soil decals
# carry their ink as geometry, so lines thin out with distance and nothing can show through. Everything
# except LAND sits in the collection 'Backdrop', flagged indirect-only: Freestyle skips such meshes
# when it loads the scene (saves about 0.9 s per still), EEVEE renders them as usual (Blender 5.3).
# Set SKIP_FREESTYLE = False if a later Blender stops rendering that collection.
# Textures: blender/tex/bd_*.png, made by tex_backdrop.py.
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
from kit import *
from base import C, CUT, TEX, surf, tun

HERE = os.path.dirname(os.path.abspath(__file__))
BT = lambda n: os.path.join(HERE, 'tex', 'bd_' + n + '.png')
INK = '#241a13'
ZH = -30.0          # hinge line of the far world
PHI = 0.135         # how far (radians) the far world tips up for a level camera
ZL0 = -14.0         # where LAND takes over from the base ground

P = dict(
    dune1='#f0cf8c', dune1b='#f4d99c', dune2='#f6e0b0', dune3='#f8ead0',
    inkDune='#6e4f30', inkFar='#6f6689',
    mtn='#c5bce0', mtn2='#d9d3ee', snow='#ffffff', mtnShade='#b3a9d4',
    sun='#ffe169', sunCore='#fff0a0', halo='#fff7cf', moon='#fdf6da', crater='#e8dfbd',
    cloud='#fdf7ea', cloudShade='#eadfc8',
    bush=['#78b858', '#6aac4e', '#86c063', '#72b455'], bushFar=['#97cb77', '#a3d184', '#8cc46f'],
    tamarisk='#a9c58f', wood='#c08752', woodDark='#a9713f',
    rock='#e8cdb0', rockInk='#8a7466',
)


# ----------------------------------------------------------------- small helpers
def _ss(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def waves(seed, base=60.0, n=4, gain=0.5):
    """Smooth repeatable 1D noise in -1..1 (a few summed sines)."""
    r = random.Random(seed)
    parts, amp, tot = [], 1.0, 0.0
    for i in range(n):
        parts.append((2 * PI / (base / (1.9 ** i) * (0.8 + 0.4 * r.random())), r.random() * 2 * PI, amp))
        tot += amp
        amp *= gain
    return lambda x: sum(a * math.sin(k * x + p) for k, p, a in parts) / tot


class MB:
    """A mesh assembled face by face from flat-colour pieces -> one object (no ink line by default)."""

    def __init__(self, uv=None):
        self.bm = bmesh.new()
        self.mats = []
        self.uvf = uv                                   # f(x, y, z) -> (u, v), for textured pieces
        self.lay = self.bm.loops.layers.uv.new('UVMap') if uv else None

    def mi(self, m):
        m = toon(m, flat=True) if isinstance(m, str) else m
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def face(self, pts, m):
        if len(pts) < 3:
            return None
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f.material_index = self.mi(m)
        if self.lay:
            for loop in f.loops:
                loop[self.lay].uv = self.uvf(*loop.vert.co)
        return f

    def oval(self, cx, cy, z, rx, ry, m, seg=20, rot=0.0, wob=0.0, seed=0):
        r = random.Random(seed)
        ph = r.random() * 6
        c, s = math.cos(rot), math.sin(rot)
        pts = []
        for i in range(seg):
            a = 2 * PI * i / seg
            k = 1 + wob * math.sin(a * 3 + ph) + wob * 0.6 * math.sin(a * 5 + ph * 2)
            px, py = rx * k * math.cos(a), ry * k * math.sin(a)
            pts.append((cx + px * c - py * s, cy + px * s + py * c, z))
        return self.face(pts, m)

    def stroke(self, pts, width, z, m, taper=0.0, steps=None, round_ends=True):
        """A drawn line through 2D points (smooth, optional taper toward the end)."""
        c = kit._catmull(pts, steps or max(8, len(pts) * 6))
        n = len(c)
        L, Rr = [], []
        for i, (x, y) in enumerate(c):
            ax, ay = c[max(0, i - 1)]
            bx, by = c[min(n - 1, i + 1)]
            dx, dy = bx - ax, by - ay
            d = math.hypot(dx, dy) or 1
            w = width / 2 * (1 - taper * i / (n - 1))
            L.append((x - dy / d * w, y + dx / d * w, z))
            Rr.append((x + dy / d * w, y - dx / d * w, z))
        for i in range(n - 1):
            self.face([L[i], Rr[i], Rr[i + 1], L[i + 1]], m)
        if round_ends:
            self.oval(c[0][0], c[0][1], z, width / 2, width / 2, m, seg=10)
            we = width / 2 * (1 - taper)
            if we > 0.01:
                self.oval(c[-1][0], c[-1][1], z, we, we, m, seg=10)

    def obj(self, name, line=False, shadow=False):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        o = kit._obj(name, me, None, line=line, shadow=shadow)
        for m in self.mats:
            me.materials.append(m)
        return o


def hull_ink(color=INK, name='bd_hull_ink'):
    """Ink for inverted-hull outlines: only its inside faces are drawn."""
    m = bpy.data.materials.get(name)
    if not m:
        m = toon(color, flat=True, double=False, name=name)
        m.use_backface_culling = True
    return m


def lit(color, tex=None, repeat=(1, 1), shade=0.8):
    return toon(color, tex=tex, repeat=repeat, shade=shade)


class SB:
    """Solid shapes that carry their own outline as an 'inverted hull' (a slightly larger inside-out copy in ink),
    all in one mesh. No Freestyle: the line is real geometry, so it thins out with distance like a drawn one."""

    def __init__(self, t=0.06):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new('UVMap')
        self.mats = []
        self.t = t

    def mi(self, m):
        m = lit(m) if isinstance(m, str) else m
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def take(self, tb, mat, t=None, k=1.0, smooth=True, M=None, warp=None, ink=None):
        """Move a temporary bmesh in, plus its hull (offset t*k along vertex normals, flipped)."""
        if M is not None:
            tb.transform(M)
        if warp:
            for v in tb.verts:
                v.co = warp(v.co)
        bmesh.ops.recalc_face_normals(tb, faces=tb.faces)
        tb.normal_update()
        t = self.t if t is None else t
        uvl = tb.loops.layers.uv.active
        i = self.mi(mat)
        vm = {v: self.bm.verts.new(v.co) for v in tb.verts}
        for f in tb.faces:
            nf = self.bm.faces.new([vm[v] for v in f.verts])
            nf.material_index = i
            nf.smooth = smooth
            if uvl:
                for a, b in zip(nf.loops, f.loops):
                    a[self.uv].uv = b[uvl].uv
        if t > 0:
            j = self.mi(ink or hull_ink())
            hm = {v: self.bm.verts.new(v.co + v.normal * (t * k)) for v in tb.verts}
            for f in tb.faces:
                nf = self.bm.faces.new([hm[v] for v in reversed(f.verts)])
                nf.material_index = j
                nf.smooth = True
        tb.free()

    def face(self, pts, mat, smooth=False):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f.material_index = self.mi(mat)
        f.smooth = smooth
        return f

    def box(self, w, h, d, mat, at=(0, 0, 0), rz=0.0, ry=0.0, **kw):
        tb = bmesh.new()
        bmesh.ops.create_cube(tb, size=1.0)
        lay = tb.loops.layers.uv.new('UVMap')
        for f in tb.faces:                       # texture in real units (one tile = 3 units), per box side
            n = f.normal
            for loop in f.loops:
                c = loop.vert.co
                loop[lay].uv = ((c.z * d, c.y * h) if abs(n.x) > 0.5 else (c.x * w, c.z * d) if abs(n.y) > 0.5 else (c.x * w, c.y * h))
                loop[lay].uv = (loop[lay].uv[0] / 3 + at[0] * 0.37, loop[lay].uv[1] / 3 + at[2] * 0.21)
        M = Matrix.Translation(at) @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Diagonal((w, h, d, 1))
        kw.setdefault('k', 1.732)
        kw.setdefault('smooth', False)
        self.take(tb, mat, M=M, **kw)

    def lathe(self, profile, mat, seg=20, at=(0, 0, 0), sc=(1, 1, 1), ry=0.0, uv=None, **kw):
        """profile [(radius, y)] bottom to top, spun around Y. uv=(u_repeat, v_per_unit) adds texture coordinates."""
        tb = bmesh.new()
        lay = tb.loops.layers.uv.new('UVMap') if uv else None
        rings = []
        for r, y in profile:
            rings.append([tb.verts.new((0, y, 0))] if r < 1e-5 else
                         [tb.verts.new((r * math.cos(2 * PI * i / seg), y, -r * math.sin(2 * PI * i / seg))) for i in range(seg)])
        for a, (ra, rb) in enumerate(zip(rings, rings[1:])):
            if len(ra) == 1 and len(rb) == 1:
                continue
            for i in range(seg):
                j = (i + 1) % seg
                if len(ra) == 1:
                    f, q = tb.faces.new((ra[0], rb[i], rb[j])), ((i + .5, a), (i, a + 1), (i + 1, a + 1))
                elif len(rb) == 1:
                    f, q = tb.faces.new((ra[i], rb[0], ra[j])), ((i, a), (i + .5, a + 1), (i + 1, a))
                else:
                    f, q = tb.faces.new((ra[i], rb[i], rb[j], ra[j])), ((i, a), (i, a + 1), (i + 1, a + 1), (i + 1, a))
                if lay:
                    for loop, (ui, vi) in zip(f.loops, q):
                        loop[lay].uv = (ui / seg * uv[0], profile[min(vi, len(profile) - 1)][1] * uv[1])
        M = Matrix.Translation(at) @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Diagonal((*sc, 1))
        self.take(tb, mat, M=M, **kw)

    def bun(self, rx, h, rz, mat, at=(0, 0, 0), seg=20, ry=0.0, **kw):
        """A round shrub / boulder: a dome whose rim tucks under, so its outline closes along the ground."""
        prof = [(0, 0), (0.6, 0), (0.86, 0)] + [(0.86 + 0.14 * math.cos(a), 0.12 + 0.12 * math.sin(a)) for a in (-PI / 4, 0)]
        n = 8
        prof += [(math.cos(PI / 2 * i / n) ** 0.92, 0.12 + 0.88 * math.sin(PI / 2 * i / n)) for i in range(1, n + 1)]
        t = self.t if kw.get('t') is None else kw['t']
        self.lathe(prof, mat, seg, (at[0], at[1] + t + 0.02, at[2]), (rx, h, rz), ry, **kw)

    def tube(self, pts, radii, mat, seg=10, steps=14, **kw):
        c = kit._catmull(pts, steps)
        n = len(c)
        rad = []
        for i in range(n):
            f = i / (n - 1) * (len(radii) - 1)
            a = int(math.floor(f))
            b = min(len(radii) - 1, a + 1)
            rad.append(radii[a] + (radii[b] - radii[a]) * (f - a))
        tb = bmesh.new()
        rings = []
        prev = None
        for i in range(n):
            p = Vector(c[i])
            tg = (Vector(c[min(n - 1, i + 1)]) - Vector(c[max(0, i - 1)])).normalized()
            nr = (prev if prev is not None else Vector((0, 0, 1)))
            nr = nr - tg * nr.dot(tg)
            if nr.length < 1e-4:
                nr = Vector((1, 0, 0)) - tg * tg.x
            nr.normalize()
            prev = nr
            bn = tg.cross(nr)
            rings.append([tb.verts.new(p + (nr * math.cos(2 * PI * k / seg) + bn * math.sin(2 * PI * k / seg)) * rad[i]) for k in range(seg)])
        for a, b in zip(rings, rings[1:]):
            for k in range(seg):
                j = (k + 1) % seg
                tb.faces.new((a[k], a[j], b[j], b[k]))
        tb.faces.new(rings[0])
        tb.faces.new(list(reversed(rings[-1])))
        self.take(tb, mat, **kw)

    def obj(self, name, shadow=True):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        o = kit._obj(name, me, None, line=False, shadow=shadow)
        for m in self.mats:
            me.materials.append(m)
        return o


def glow(color, name):
    """Plain emission that ignores the global tint (moon, stars stay bright at night)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value = srgb(color)
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def _drive(o, path, index, expr):
    """Driver fed by the camera and its target (authoring-space locations)."""
    fc = o.driver_add(path, index)
    d = fc.driver
    d.type = 'SCRIPTED'
    for name, ob, i in (('cy', K.cam, 1), ('cz', K.cam, 2), ('ty', K.target, 1), ('tz', K.target, 2)):
        v = d.variables.new()
        v.name = name
        v.type = 'SINGLE_PROP'
        v.targets[0].id = ob
        v.targets[0].data_path = f'location[{i}]'
    d.expression = expr
    return fc


# ----------------------------------------------------------------- the land behind the fence
_cz = waves(21, 46, 3)
_ch = waves(22, 38, 3)


def crest_z(x):
    """Plan position of the dune crest that ends the plain."""
    return -27.5 + 1.8 * _cz(x)


def crest_h(x):
    return 0.75 + 0.55 * _ch(x) + 0.5 * _ss((-40 - x) / 30)


def _rise(v):
    t = max(0.0, (v - 0.6) / 0.4)
    return (t * t * (3 - 2 * t)) ** 1.5


LIFT = 0.05     # LAND lies this much above the base ground, so the seam hides under it
_zl = [ZL0]


def land_y(x, z):
    """Height of the plain at (x, z), valid from the base ground back to the dune crest."""
    zc = crest_z(x)
    v = (z - _zl[0]) / (zc - _zl[0])
    return surf(x) + LIFT + crest_h(x) * _rise(min(1.0, max(0.0, v)))


def _find_ground():
    for o in K.root.children:
        if o.type == 'MESH' and o.name.startswith('sheet'):
            zs = [v.co.z for v in o.data.vertices]
            if min(zs) < -100 and max(zs) <= CUT + 1e-3:
                return o
    return None


def _sink_base_ground(ground):
    """base.py's ground is flat sand to z = -200. Push everything behind z = ZL far down: LAND replaces it."""
    if ground is None:
        print('bd WARNING: base ground not found, the far plain will fight with it')
        return ZL0
    rows = sorted(set(round(v.co.z, 3) for v in ground.data.vertices))
    zl = min(rows, key=lambda z: abs(z - ZL0))
    for v in ground.data.vertices:
        if v.co.z < zl - 1e-3:
            v.co.y = -150.0
    ground.data.update()
    return zl


def _land(zl):
    _zl[0] = zl
    xs = breaks((-430, -110, 8), (-110, 62, 2), (62, 340, 8))
    vs = [-1.0, 0.0, 0.2, 0.4, 0.6, 0.66, 0.72, 0.78, 0.84, 0.9, 0.95, 1.0, 1.05, 1.15, 1.4, 2.0]

    def pos(x, v):
        zc, h, s = crest_z(x), crest_h(x), surf(x) + LIFT
        if v < 0:
            return (x, s, zl + 2.0)             # overlaps the base ground a little: hides its edge
        if v <= 1:
            return (x, s + h * _rise(v), zl + (zc - zl) * v)
        u = (v - 1) * 40
        return (x, s + h - 0.85 * u, zc - u)

    o = sheet(xs, vs, pos, toon(C['sand'], tex=TEX('sand')), uv=lambda x, v: (x / 9, pos(x, v)[2] / 9), line=False)
    # the crest gets its ink as a thin upright band (thicker where it is farther away)
    mb = MB()
    top = []
    for x in breaks((-430, 340, 1.0)):
        zc = crest_z(x)
        top.append((x, surf(x) + LIFT + crest_h(x), zc, 0.04 + 0.0026 * -zc))
    for a, b in zip(top, top[1:]):
        mb.face([(a[0], a[1] - 0.03, a[2]), (b[0], b[1] - 0.03, b[2]), (b[0], b[1] + b[3], b[2]), (a[0], a[1] + a[3], a[2])], INK)
    mb.obj('land_crest')
    return o


# ----------------------------------------------------------------- far flats: dune ridges and mountains
def curtain(name, xs, crest, z, body, ink, w, depth=260.0, snow=None, snowM=None):
    """An upright flat with a drawn top edge. crest(x) -> y. snow(x) -> height of the snow line."""
    mb = MB()
    pts = [(x, crest(x)) for x in xs]
    n = len(pts)
    out = []
    for i, (x, y) in enumerate(pts):
        ax, ay = pts[max(0, i - 1)]
        bx, by = pts[min(n - 1, i + 1)]
        dx, dy = bx - ax, by - ay
        d = math.hypot(dx, dy) or 1
        out.append((x - dy / d * w, y + dx / d * w))
    rows = (0.0, 2.0, 6.0, 16.0, 45.0, depth)
    for i in range(n - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        mb.face([(x0, y0, z), (x1, y1, z), (out[i + 1][0], out[i + 1][1], z), (out[i][0], out[i][1], z)], ink)
        s0, s1 = y0, y1
        if snow:
            s0, s1 = min(y0, snow(x0)), min(y1, snow(x1))
            if y0 - s0 > 1e-4 or y1 - s1 > 1e-4:
                mb.face([(x0, s0, z), (x1, s1, z), (x1, y1, z), (x0, y0, z)], snowM)
        for a, b in zip(rows, rows[1:]):
            mb.face([(x0, s0 - b, z), (x1, s1 - b, z), (x1, s1 - a, z), (x0, s0 - a, z)], body)
    return mb.obj(name)


def _peaks(seed, x0, x1, gap, h0, h1, width, base, lift=None):
    """A mountain skyline: the smooth upper envelope of rounded cones."""
    r = random.Random(seed)
    pk = []
    x = x0
    while x < x1:
        pk.append((x, h0 + (h1 - h0) * r.random() ** 1.3, width * (0.75 + 0.6 * r.random())))
        x += gap * (0.6 + 0.8 * r.random())

    def f(x):
        best = base
        for px, h, wd in pk:
            v = h * (1 - (math.sqrt((x - px) ** 2 + (0.16 * wd) ** 2) - 0.16 * wd) / wd)
            best = max(best, base + v)
        return best + (lift(x) if lift else 0.0)
    return f


def _far(far):
    def hang(o):
        o.parent = far
        o.location = (0, 0, -ZH)
        return o

    # dune ridges, two overlapping flats per layer so crests cross like hand-drawn hills
    w1a, w1b, w2a, w2b, w3 = waves(1, 90, 3), waves(2, 70, 3), waves(3, 120, 3), waves(4, 100, 3), waves(5, 150, 3)
    xs = breaks((-420, 330, 2.0))
    hang(curtain('dune1a', xs, lambda x: -4.6 + 1.0 * w1a(x), -58, P['dune1'], P['inkDune'], 0.15))
    hang(curtain('dune1b', xs, lambda x: -6.4 + 1.3 * w1b(x + 17), -66, P['dune1b'], P['inkDune'], 0.17))
    xs = breaks((-520, 420, 3.0))
    hang(curtain('dune2a', xs, lambda x: -9.4 + 1.6 * w2a(x), -100, P['dune2'], P['inkDune'], 0.22))
    hang(curtain('dune2b', xs, lambda x: -12.4 + 2.0 * w2b(x), -112, P['dune2'], P['inkDune'], 0.24))
    xs = breaks((-640, 520, 4.0))
    hang(curtain('dune3', xs, lambda x: -17.5 + 2.2 * w3(x), -160, P['dune3'], P['inkDune'], 0.3))

    # far mountains: higher toward the left, where the water comes from
    lift = lambda x: 16 * _ss((-40 - x) / 160)
    xs = breaks((-760, 640, 3.0))
    zig = lambda x, s: 3.0 * abs(((x + s) / 9.0) % 2 - 1) + 1.6 * abs(((x + s) / 3.7) % 2 - 1)
    m1 = _peaks(11, -780, 660, 62, 9, 21, 46, -52, lift)
    m2 = _peaks(12, -780, 660, 80, 12, 30, 60, -54, lift)
    hang(curtain('mtn_front', xs, m1, -340, P['mtn'], P['inkFar'], 0.62, snow=lambda x: -40.5 + lift(x) + zig(x, 0), snowM=P['snow']))
    hang(curtain('mtn_back', xs, m2, -372, P['mtn2'], P['inkFar'], 0.66, snow=lambda x: -36.0 + lift(x) + zig(x, 5), snowM=P['snow']))


# ----------------------------------------------------------------- sky things
def _disc(mb, x, y, z, r, m, seg=48):
    mb.oval(x, y, z, r, r, m, seg=seg)


def _gate(g, kids):
    """Sun and moon shrink away once the episode parks them low (y < -24), so they can never peek between far peaks."""
    inner = group(*kids, name='gate')
    inner.parent = g
    for i in range(3):
        d = inner.driver_add('scale', i).driver
        d.type = 'SCRIPTED'
        v = d.variables.new()
        v.name, v.type = 'py', 'SINGLE_PROP'
        v.targets[0].id, v.targets[0].data_path = g, 'location[1]'
        d.expression = 'clamp((py+34)/10,0.001,1)'
    return g


def _sun():
    mb = MB()
    _disc(mb, 0, 0, 0, 11.5, P['sun'])
    _disc(mb, -1.2, 1.2, 0.2, 8.4, P['sunCore'])
    core = mb.obj('sun_disc')
    rings = []
    for r, a, dz in ((16.5, 0.5, -0.4), (21.5, 0.28, -0.8)):
        mb = MB()
        _disc(mb, 0, 0, dz, r, toon(P['halo'], flat=True, alpha=a, name=f'halo{r}'))
        rings.append(mb.obj('sun_halo'))
    g = group(name='sun')
    g.location = (62, 92, -400)
    return _gate(g, [core] + rings)


def _moon():
    M1, M2 = glow(P['moon'], 'bd_moon'), glow(P['crater'], 'bd_crater')
    mb = MB()
    _disc(mb, 0, 0, 0, 9.5, M1)
    for x, y, r in ((-3.2, 2.6, 2.0), (2.8, -1.2, 2.6), (-1.4, -4.6, 1.5), (3.6, 4.4, 1.2), (-5.6, -1.6, 1.0)):
        _disc(mb, x, y, 0.2, r, M2, seg=24)
    core = mb.obj('moon_disc')
    mb = MB()
    _disc(mb, 0, 0, -0.4, 14.0, toon('#cfd9ff', flat=True, alpha=0.22, name='moon_halo'))
    g = group(name='moon')
    g.location = (-38, -300, -402)      # parked out of sight until the episode raises it
    return _gate(g, [core, mb.obj('moon_halo')])


CLOUD_SHAPES = (      # bumps as (x, y, radius) in units of the cloud's width
    ((-0.27, 0.11, 0.16), (0.0, 0.2, 0.21), (0.26, 0.1, 0.15)),
    ((-0.31, 0.09, 0.13), (-0.1, 0.2, 0.19), (0.13, 0.16, 0.17), (0.33, 0.07, 0.12)),
    ((-0.2, 0.13, 0.17), (0.12, 0.19, 0.2), (0.32, 0.07, 0.12)),
    ((-0.3, 0.08, 0.13), (-0.08, 0.17, 0.17), (0.17, 0.2, 0.2), (0.35, 0.06, 0.1)),
)


def _cloud(shape, w, seed=0):
    """A puffy outlined cloud about w wide: round bumps on a flat belly, one ink shape behind, a shaded underside
    and a short pen arc where two bumps meet."""
    r = random.Random(seed)
    mb = MB()
    lw = 0.6
    puffs = [(0.0, 0.0, w * 0.45, w * 0.115)] + [(x * w, y * w, rad * w, rad * w * 0.96) for x, y, rad in CLOUD_SHAPES[shape]]
    for px, py, rx, ry in puffs:
        mb.oval(px, py, 0, rx + lw, ry + lw, INK, seg=40)
    for px, py, rx, ry in puffs:
        mb.oval(px, py, 0.3, rx, ry, P['cloud'], seg=40)
    bx, by, brx, bry = puffs[0]
    mb.oval(bx, by, 0.5, brx, bry, P['cloudShade'], seg=40)               # belly shade, mostly covered again
    mb.oval(bx - 0.02 * w, by + bry * 0.6, 0.7, brx * 0.97, bry * 1.25, P['cloud'], seg=40)
    for px, py, rx, ry in puffs[1:]:
        mb.oval(px, py, 0.9, rx * 0.94, ry * 0.94, P['cloud'], seg=40)
    top = puffs[1:]
    for (ax, ay, ar, _), (cx, cy, cr, _) in zip(top, top[1:]):           # pen arcs: the lower bump's edge runs on inside
        lo, hi = ((ax, ay, ar), (cx, cy, cr)) if ay < cy else ((cx, cy, cr), (ax, ay, ar))
        sgn = 1 if hi[0] > lo[0] else -1
        a0 = PI / 2 - sgn * 0.95
        arc = [(lo[0] + lo[2] * math.cos(a0 - sgn * 0.17 * k), lo[1] + lo[2] * math.sin(a0 - sgn * 0.17 * k)) for k in range(5)]
        if r.random() < 0.8:
            mb.stroke(arc, lw * 0.8, 1.1, INK, taper=0.6, steps=12)
    return mb.obj('cloud')


def _clouds():
    out = []
    for i, (x0, y, w, shape) in enumerate(((-88, 86, 44, 1), (-30, 58, 30, 0), (34, 64, 36, 3), (92, 50, 40, 2), (-150, 68, 34, 0))):
        c = _cloud(shape, w, seed=i)
        c.location = (x0, y, -392 + i * 1.6)
        c['x0'] = x0
        out.append(c)
    return out


def _stars():
    r = random.Random(5)
    mb = MB()
    m = glow('#fff9d8', 'bd_star')
    for _ in range(190):
        x, y = -360 + 660 * r.random(), -95 + 270 * r.random()
        s = 0.7 + 1.3 * r.random() ** 2
        if r.random() < 0.6:
            mb.oval(x, y, 0, s * 0.55, s * 0.55, m, seg=8)
        else:
            k = 0.28
            mb.face([(x + s * 1.5 * math.cos(a) * (1 if i % 2 == 0 else k), y + s * 1.5 * math.sin(a) * (1 if i % 2 == 0 else k), 0)
                     for i, a in enumerate(PI / 4 * j + PI / 2 for j in range(8))], m)
    o = mb.obj('stars')
    o.location = (0, 0, -440)
    show(o, False)
    return o


# ----------------------------------------------------------------- near scenery
def _fence(x0=-104.0, x1=64.0, z=-6.4, step=2.45, t=0.05):
    """Post-and-rail fence along the back of the action strip (follows the slope)."""
    sb = SB(t)
    r = random.Random(3)
    wood, rail = lit(P['wood']), lit('#c99160')
    posts = []
    x = x0
    while x <= x1:
        posts.append((x, surf(x)))
        x += step * (0.94 + 0.12 * r.random())
    for i, (x, y) in enumerate(posts):
        h = 1.24 + 0.12 * r.random()
        sb.box(0.21, h, 0.21, wood, at=(x, y + h / 2 - 0.04, z), rz=(r.random() - 0.5) * 0.07)
        if i:
            px, py = posts[i - 1]
            L, a = math.hypot(x - px, y - py), math.atan2(y - py, x - px)
            for hh in (0.47, 0.95):
                sb.box(L, 0.16, 0.08, rail, at=((x + px) / 2, (y + py) / 2 + hh + (r.random() - 0.5) * 0.03, z - 0.13), rz=a)
    return sb.obj('fence')


def _bush_row():
    """The row of round shrubs behind the fence, like the hedge row in the reference."""
    sb = SB(0.055)
    r = random.Random(11)
    x = -103.0
    while x < 64:
        rad = 1.0 + 0.7 * r.random()
        if r.random() < 0.14:
            x += 1.2 + 2.2 * r.random()        # a gap now and then
        z = -8.8 + (r.random() - 0.5) * 0.9
        cx = x + rad * 1.1
        sb.bun(rad * (1.1 + 0.2 * r.random()), rad * (1.0 + 0.4 * r.random()), rad * 0.95, r.choice(P['bush']), at=(cx, surf(cx), z))
        x += rad * (1.75 + 0.45 * r.random())
    return sb.obj('bush_row')


def _plain_bushes():
    """Paler, bigger shrub clumps out on the plain."""
    sb = SB(0.075)
    r = random.Random(5)
    spots = [(-4.6, -20.6, 1.9), (-2.3, -19.5, 1.25), (4.5, -23.2, 2.1), (9.6, -16.6, 1.45),
             (-27.2, -19.0, 2.0), (-29.8, -20.4, 1.45), (-37.5, -17.6, 1.7), (-24.6, -23.4, 1.5),
             (27.5, -17.0, 1.9), (30.0, -18.3, 1.35), (37.5, -21.0, 2.2), (45.0, -16.8, 1.6), (52.0, -21.5, 2.0), (59.0, -17.6, 1.5),
             (-48.0, -19.0, 1.9), (-50.4, -20.2, 1.3), (-56.0, -16.8, 1.5), (-63.0, -21.0, 2.1),
             (-80.0, -20.0, 1.8), (-92.0, -17.0, 1.4), (-71.0, -23.5, 1.6)]
    for x, z, rad in spots:
        sb.bun(rad * 1.2, rad * (0.85 + 0.25 * r.random()), rad, r.choice(P['bushFar']), at=(x, land_y(x, z), z), seg=18)
    return sb.obj('plain_bushes')


def _ground_bits():
    """Small things on the sand: dry tufts and stones along the fence, reeds by the pool, tufts on the plain."""
    r = random.Random(17)
    mb = MB()
    sb = SB(0.04)
    stone = ('#cfc1b0', '#bdae9d', '#ddd2c3')
    x = -102.0
    while x < 63:
        z = -4.5 - 1.5 * r.random()
        k = r.random()
        if k < 0.55:
            tuft(mb, x, surf(x), z, 0.36 + 0.3 * r.random(), r)
        elif k < 0.85:
            rad = 0.14 + 0.16 * r.random()
            sb.bun(rad * 1.3, rad * 0.8, rad, r.choice(stone), at=(x, surf(x), z), seg=10)
        x += 1.6 + 4.2 * r.random()
    for x, z, sc in ((-20.6, -16.3, 0.9), (-19.7, -16.1, 0.7), (-11.4, -16.5, 0.85), (-9.3, -17.6, 1.0), (-8.6, -18.0, 0.7), (-21.8, -19.6, 0.8),
                     (30.6, -19.4, 0.8), (36.9, -20.3, 0.9)):
        tuft(mb, x, land_y(x, z), z, sc, r, dry=False)
    for _ in range(46):
        x, z = -100 + 162 * r.random(), -14.8 - 7.0 * r.random()
        if abs(x + 15.5) < 8.5 and abs(z + 18.4) < 3.6 or abs(x - 33.5) < 5 and abs(z + 20.6) < 2.4 or 11.0 < x < 27.5:
            continue
        if r.random() < 0.7:
            tuft(mb, x, land_y(x, z), z, 0.4 + 0.35 * r.random(), r)
        else:
            rad = 0.2 + 0.25 * r.random()
            sb.bun(rad * 1.3, rad * 0.8, rad, r.choice(stone), at=(x, land_y(x, z), z), seg=10, t=0.06)
    return mb.obj('tufts'), sb.obj('stones')


def _blob_xz(mb, cx, y, cz, rx, rz, m, seed=0, wob=0.1, seg=40, rot=0.0):
    r = random.Random(seed)
    ph = r.random() * 6
    c, s = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(seg):
        a = 2 * PI * i / seg
        k = 1 + wob * math.sin(a * 2 + ph) + wob * 0.7 * math.sin(a * 3 + ph * 2) + wob * 0.4 * math.sin(a * 5 + ph * 3)
        px, pz = rx * k * math.cos(a), rz * k * math.sin(a)
        pts.append((cx + px * c - pz * s, y, cz + px * s + pz * c))
    return mb.face(pts, m)


def _pool(cx, cz, rx, rz, seed):
    """Pale oasis pool: a flat blob with a damp rim and two light streaks."""
    mb = MB()
    y = land_y(cx, cz)
    _blob_xz(mb, cx, y + 0.02, cz, rx + 0.5, rz + 0.42, '#d7bb7c', seed)
    _blob_xz(mb, cx, y + 0.04, cz, rx + 0.14, rz + 0.2, '#7fb7d6', seed)
    _blob_xz(mb, cx, y + 0.06, cz, rx, rz, '#a9def3', seed)
    for dx, dz, w in ((-0.25, -0.25, 0.3), (0.3, 0.35, 0.2)):
        _blob_xz(mb, cx + dx * rx, y + 0.08, cz + dz * rz, rx * w, rz * 0.09, '#dff4fb', seed + 3, wob=0.05, seg=16)
    return mb.obj('pool')


def _frond(sb, top, th, L, droop, W, leaf, t):
    N = 9
    dirv = Vector((math.cos(th), 0, math.sin(th)))
    lat = Vector((-math.sin(th), 0, math.cos(th)))
    ink = toon(INK, flat=True)
    rows = []
    for i in range(N + 1):
        u = i / N
        mid = top + dirv * (L * u) + Vector((0, L * (0.5 * u - 0.78 * droop * u * u), 0))
        w = W * max(0.1, math.sin(PI * u ** 0.75) ** 0.6) * (1.0 if i % 2 else 0.8)
        dn = Vector((0, -0.32, 0))
        rows.append((mid, mid + (lat + dn) * w, mid - (lat - dn) * w, mid + (lat + dn) * (w + t), mid - (lat - dn) * (w + t)))
    for a, b in zip(rows, rows[1:]):
        sb.face([a[0], b[0], b[1], a[1]], leaf)
        sb.face([a[2], b[2], b[0], a[0]], leaf)
        sb.face([a[1], b[1], b[3], a[3]], ink)
        sb.face([a[4], b[4], b[2], a[2]], ink)
    e = rows[-1]
    tip = e[0] + dirv * (t * 1.4) + Vector((0, -t, 0))
    sb.face([e[3], e[1], e[0], e[2], e[4], tip], ink)


def _palm(sb, x, z, h, lean=0.0, seed=0, s=1.0):
    """Date palm: a ringed trunk that leans a little, a crown of drooping fronds, a bunch of dates."""
    r = random.Random(seed)
    y0 = land_y(x, z)
    t = sb.t
    nseg = max(4, round(h / (0.62 * s)))
    r0, r1 = 0.34 * s, 0.22 * s
    prof = [(r0 * 1.35, -0.3)]
    for i in range(nseg):
        a, b = i / nseg, (i + 1) / nseg
        ra = r0 + (r1 - r0) * a
        prof += [(ra * 0.86, a * h + 0.02), (ra * 1.14, b * h)]
    prof.append((0.0, h + 0.05))
    bend = lambda co: Vector((co.x + lean * h * max(0.0, (co.y - y0) / h) ** 1.7, co.y, co.z))
    sb.lathe(prof, lit(C['trunk']), seg=10, at=(x, y0, z), warp=bend)
    top = Vector((x + lean * h, y0 + h, z))
    n = 8
    greens = (lit('#62b050'), lit('#55a446'), lit('#6fba5a'))
    for k in range(n):
        th = 2 * PI * (k + 0.5 * r.random()) / n
        _frond(sb, top + Vector((0, 0.1 * s, 0)), th, (2.25 + 0.6 * r.random()) * s, 0.85 + 0.35 * r.random(), 0.42 * s, greens[k % 3], t)
    for k in range(3):                       # short upright fronds in the middle
        th = 2 * PI * (k + r.random()) / 3
        _frond(sb, top + Vector((0, 0.15 * s, 0)), th, 1.3 * s, 0.25, 0.3 * s, greens[2], t)
    for dx, dz in ((0.3, 0.25), (-0.28, 0.2)):
        sb.lathe([(0, -0.2), (0.17, -0.1), (0.2, 0.05), (0.12, 0.2), (0, 0.24)], lit('#e9953c'), seg=8, at=(top.x + dx * s, top.y - 0.35 * s, top.z + dz * s), sc=(s, s * 1.4, s))


def _palms():
    sb = SB(0.07)
    for x, z, h, lean, sc in ((-25.6, -16.6, 7.0, 0.07, 1.0), (-22.6, -21.2, 5.4, -0.1, 0.9), (-7.4, -22.0, 2.7, 0.1, 0.62),
                              (11.6, -15.6, 6.6, -0.06, 1.0), (26.0, -21.5, 7.2, 0.09, 1.0), (28.6, -16.2, 5.0, -0.12, 0.85),
                              (17.6, -24.6, 6.0, 0.05, 0.9), (41.0, -19.0, 6.4, 0.05, 1.0),
                              (-44.0, -17.0, 6.2, 0.08, 1.0), (-58.5, -20.0, 5.4, -0.08, 0.9), (-41.0, -21.0, 4.4, -0.05, 0.8)):
        _palm(sb, x, z, h, lean, seed=int(x * 7 + z), s=sc)
    return sb.obj('palms', shadow=False)


def _arch(x, y, z, w, h, n=8):
    pts = [(x - w / 2, y, z), (x + w / 2, y, z)]
    pts += [(x + w / 2 * math.cos(PI * i / n), y + h - w / 2 + w / 2 * math.sin(PI * i / n), z) for i in range(n + 1)]
    return pts


def _village(x0=12.0, z0=-21.0):
    """A handful of mud-brick houses with domes and a wind tower (badgir)."""
    sb = SB(0.07)
    wall, wall2, roof, dark = lit(C['house'], tex=BT('mud')), lit('#e2b77c'), lit('#f4dcae'), toon('#6a4a30', flat=True)

    def house(x, z, w, h, d, dome=0.0, door=0.0, wins=()):
        y = land_y(x, z)
        sb.box(w, h + 0.4, d, wall, at=(x, y + h / 2 - 0.2, z))
        sb.box(w + 0.26, 0.3, d + 0.26, wall2, at=(x, y + h + 0.1, z))
        if dome:
            n = 7
            sb.lathe([(dome * math.cos(PI / 2 * i / n), dome * 0.92 * math.sin(PI / 2 * i / n)) for i in range(n + 1)], roof, seg=18, at=(x, y + h + 0.24, z))
        f = z + d / 2 + 0.03
        if door is not None:
            sb.face(_arch(x + door, y, f, 0.85, 1.55), dark)
        for wx, wy in wins:
            sb.face(_arch(x + wx, y + wy, f, 0.42, 0.62, 5), dark)

    house(x0 + 2.4, z0 + 1.6, 4.4, 2.5, 3.4, dome=1.55, door=-0.9, wins=((1.1, 1.3),))
    house(x0 + 7.4, z0 - 1.2, 3.4, 3.5, 3.0, door=None, wins=((-0.8, 2.2), (0.6, 2.2)))
    house(x0 + 11.6, z0 + 2.4, 3.8, 2.2, 3.2, dome=1.3, door=0.8, wins=((-1.0, 1.15),))
    house(x0 + 5.6, z0 - 4.0, 3.0, 2.3, 2.6, dome=1.1, door=None)
    # wind tower
    tx, tz = x0 + 9.7, z0 - 0.4
    ty = land_y(tx, tz)
    sb.box(1.5, 6.4, 1.5, wall, at=(tx, ty + 3.0, tz))
    sb.box(1.85, 0.3, 1.85, wall2, at=(tx, ty + 6.3, tz))
    sb.box(1.75, 0.2, 1.75, wall2, at=(tx, ty + 4.5, tz))
    for dx in (-0.45, 0.0, 0.45):
        sb.face([(tx + dx - 0.14, ty + 4.75, tz + 0.78), (tx + dx + 0.14, ty + 4.75, tz + 0.78), (tx + dx + 0.14, ty + 6.0, tz + 0.78), (tx + dx - 0.14, ty + 6.0, tz + 0.78)], dark)
    # low garden wall in front
    wx0, wx1, wz = x0 - 0.4, x0 + 14.2, z0 + 4.6
    n = 6
    for i in range(n):
        a, b = wx0 + (wx1 - wx0) * i / n, wx0 + (wx1 - wx0) * (i + 1) / n
        if i == 2:
            continue                          # gateway
        cx = (a + b) / 2
        sb.box(b - a - 0.06, 1.0, 0.4, wall2, at=(cx, land_y(cx, wz) + 0.42, wz))
    return sb.obj('village')


def _mountain(sb, cx, cz, H, R, seed, y0=-8.0, sx=1.2, sz=0.85, snow=0.6, sxr=1.0):
    """A big soft peak with a wobbly outline and a scalloped snow cap. H is measured from y0 (below the horizon)."""
    r = random.Random(seed)
    ph = [r.random() * 6.283 for _ in range(4)]
    wob = lambda th: 0.5 * math.sin(2 * th + ph[0]) + 0.3 * math.sin(3 * th + ph[1]) + 0.2 * math.sin(5 * th + ph[2])
    seg, e = 84, 0.2
    k = math.sqrt(1 + e * e)

    def pt(th, u, push=0.0):
        """u = 0 at the foot, 1 at the top. A hyperbola profile: straight flanks, rounded summit."""
        q = k - u * (k - e)                                   # sqrt((r/R)^2 + e^2)
        ridge = (1 - abs(math.sin(3.5 * th + ph[3]))) + 0.5 * (1 - abs(math.sin(5.5 * th + ph[0])))
        rr = R * math.sqrt(max(0.0, q * q - e * e)) * (1 + 0.1 * wob(th) * (1 - 0.5 * u) + 0.2 * (ridge - 0.6) * (1 - u) ** 0.6) + push
        c = math.cos(th)
        return Vector((cx + rr * c * sx * (1 - (1 - sxr) * max(0.0, c)), y0 + H * u, cz - rr * math.sin(th) * sz))

    def cone(u0f, push, n_rows):
        tb = bmesh.new()
        lay = tb.loops.layers.uv.new('UVMap')
        rings, us = [], []
        for j in range(n_rows + 1):
            ring, uu = [], []
            for i in range(seg):
                th = 2 * PI * i / seg
                u0 = u0f(th)
                uu.append(u0 + (0.97 - u0) * (j / n_rows) ** 0.8)
                ring.append(tb.verts.new(pt(th, uu[-1], push)))
            rings.append(ring)
            us.append(uu)
        apex = tb.verts.new((cx, y0 + H + push * 0.5, cz))
        tile = lambda i, u: (i / seg * round(R / 2.4), u * H / 15)
        for a, (ra, rb) in enumerate(zip(rings, rings[1:])):
            for i in range(seg):
                j = (i + 1) % seg
                f = tb.faces.new((ra[i], rb[i], rb[j], ra[j]))
                for loop, (ii, jj) in zip(f.loops, ((i, a), (i, a + 1), (i + 1, a + 1), (i + 1, a))):
                    loop[lay].uv = tile(ii, us[jj][ii % seg])
        for i in range(seg):
            f = tb.faces.new((rings[-1][i], apex, rings[-1][(i + 1) % seg]))
            for loop, (ii, uu) in zip(f.loops, ((i, 0.97), (i + 0.5, 1.0), (i + 1, 0.97))):
                loop[lay].uv = tile(ii, uu)
        return tb

    sb.take(cone(lambda th: 0.0, 0.0, 10), lit(P['rock'], tex=BT('rock'), shade=0.86), t=0.26)
    zig = lambda th: snow + 0.06 * abs(((th * 6 / PI) % 2) - 1) + 0.04 * abs(((th * 15 / PI + 0.4) % 2) - 1) + 0.03 * wob(th * 2)
    sb.take(cone(lambda th: zig(th) - 0.3 / H, 0.12, 1), toon(P['rockInk'], flat=True), t=0)     # drawn edge under the snow
    sb.take(cone(zig, 0.2, 5), lit(P['snow'], shade=0.92), t=0.14)


def _mountains():
    """The near range on the left, where the qanat starts. It stands behind the dune crest."""
    sb = SB(0.26)
    _mountain(sb, -136, -92, 92, 58, 1, snow=0.6, sxr=0.8)     # right foot pulled in: it must stay out of the hook's corner
    _mountain(sb, -172, -64, 66, 40, 3, snow=0.68)
    _mountain(sb, -93, -64, 56, 31, 2, snow=0.7)
    return sb.obj('near_mountains')


# ----------------------------------------------------------------- public
SKIP_FREESTYLE = True


def _stash(objs, name='Backdrop'):
    """Move objects into a collection flagged 'indirect only'. EEVEE draws such objects normally, but Freestyle
    does not load them at all, so the scenery costs no line-drawing time (it has no Freestyle lines anyway)."""
    if not SKIP_FREESTYLE:
        return
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        K.scene.collection.children.link(col)
        K.scene.view_layers[0].layer_collection.children[name].indirect_only = True
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)


def build_backdrop(ground=None):
    """Build all scenery behind the action. Returns {'sun', 'moon', 'clouds', 'stars'}."""
    before = set(bpy.data.objects)
    zl = _sink_base_ground(ground or _find_ground())
    land = _land(zl)
    far = group(name='far')
    far.location = (0, 0, ZH)
    _far(far)
    # tip the far world up as the camera tilts toward level: 0 at a 30 degree look-down, PHI at 12 degrees
    _drive(far, 'rotation_euler', 0, f'{PHI}*clamp((0.5236-atan2(cy-ty,cz-tz))/0.3142,0,1.2)')
    _fence()
    _bush_row()
    _plain_bushes()
    _pool(-15.5, -18.4, 6.6, 2.3, 4)
    _pool(33.5, -20.6, 3.6, 1.3, 9)
    _palms()
    _village()
    _mountains()
    _ground_bits()
    out = dict(sun=_sun(), moon=_moon(), clouds=_clouds(), stars=_stars())
    # the land sheet stays a normal object: it hides the folded edge of the base ground from Freestyle
    _stash([o for o in bpy.data.objects if o not in before and o is not land])
    return out


# ----------------------------------------------------------------- the cutaway face
SHAFTS = (-34, -41, -48, -55, -62, -69)


def soil_free(x, y, pad=0.0):
    """True where the cutaway face may be decorated (outside the pit, trench, tunnel, shafts and aquifer)."""
    if y > surf(x) - pad:
        return False
    if abs(x) < 3.7 + pad and y > -6.9 - pad:
        return False
    if -75 - pad < x < -26 + pad and abs(y - tun(x)) < 1.7 + pad:
        return False
    if any(abs(x - sx) < 0.75 + pad for sx in SHAFTS) and y > tun(x) - 1.7 - pad:
        return False
    if -103 - pad < x < -70 + pad and -0.8 - pad < y < 7 + pad:
        return False
    return True


_dw, _dw2 = waves(31, 17, 3), waves(32, 23, 3)
deep_y = lambda x: 0.72 * surf(x) - 9.3 + 0.6 * _dw(x)          # the hand-drawn line between the soil layers
deep2_y = lambda x: 0.6 * surf(x) - 21.5 + 0.9 * _dw2(x)


def _layers(X0, X1):
    Z = CUT + 0.012
    mb = MB(uv=lambda x, y, z: (x / 8, y / 8))
    deep = toon(C['deep'], tex=TEX('soil'), flat=True)
    deeper = toon('#7b4a2c', tex=TEX('soil'), flat=True)
    xs = breaks((X0, X1, 1.0))
    for a, b in zip(xs, xs[1:]):
        mb.face([(a, deep2_y(a), Z), (b, deep2_y(b), Z), (b, deep_y(b), Z), (a, deep_y(a), Z)], deep)
        mb.face([(a, -60.5, Z), (b, -60.5, Z), (b, deep2_y(b), Z), (a, deep2_y(a), Z)], deeper)
    mb.obj('soil_layers')
    mb = MB()
    for f, w in ((deep_y, 0.065), (deep2_y, 0.06)):
        pts = [(x, f(x)) for x in xs]
        for i in range(0, len(pts) - 1, 40):
            mb.stroke(pts[i:i + 41], w, CUT + 0.02, C['crack'], steps=160, round_ends=False)
    return mb.obj('soil_lines')


def _pebbles(X0, X1, YB):
    r = random.Random(77)
    mb = MB()
    tones = [('#cfc1b0', '#a99885'), ('#bdae9d', '#978673'), ('#ddd2c3', '#b5a593'), ('#c9b7a2', '#a08c76'), ('#b3a79c', '#8e8176')]
    n = 0
    x = X0
    while x < X1:
        y = surf(x) - 0.9
        while y > YB:
            depth = surf(x) - y
            grow = 1 + 0.9 * min(1.0, max(0.0, (depth - 8) / 14))     # deep ones are only seen in wide shots: bigger, fewer
            if r.random() < (0.72 if depth < 10 else 0.5 if depth < 18 else 0.4):
                cx, cy = x + r.random() * 3.0, y - r.random() * 2.6
                k = r.choice((1, 1, 1, 2, 2, 3))
                big = (0.24 + 0.34 * r.random() ** 1.4) * grow
                for j in range(k):
                    rad = big * (1.0 if j == 0 else 0.6 + 0.35 * r.random())
                    ang = r.random() * 6.283
                    px = cx + (0 if j == 0 else math.cos(ang) * big * 1.5)
                    py = cy + (0 if j == 0 else math.sin(ang) * big * 1.1)
                    if not soil_free(px, py, rad + 0.25):
                        continue
                    asp = 0.62 + 0.3 * r.random()
                    rot = (r.random() - 0.5) * 1.4
                    light, dark = r.choice(tones)
                    z = CUT + 0.03 + j * 0.02
                    sd = r.randrange(999)
                    lw = 0.055 * (0.6 + 0.4 * grow)
                    mb.oval(px, py, z, rad + lw, rad * asp + lw, INK, rot=rot, wob=0.05, seed=sd)
                    mb.oval(px, py, z + 0.005, rad, rad * asp, dark, rot=rot, wob=0.05, seed=sd)
                    mb.oval(px - rad * 0.1, py + rad * 0.12, z + 0.01, rad * 0.86, rad * asp * 0.82, light, rot=rot, wob=0.05, seed=sd)
                    if r.random() < 0.6:
                        mb.oval(px - rad * 0.3, py + rad * asp * 0.34, z + 0.015, rad * 0.26, rad * asp * 0.17, '#f3ece2', rot=rot + 0.5, seg=10)
                    n += 1
            y -= 3.0
        x += 3.3
    return mb.obj('pebbles'), n


def _root(mb, r, x0, depth, width, z):
    """A dark root from the surface: wanders down, forks, tapers."""
    def walk(x, y, length, w, lean):
        pts = [(x, y)]
        d = 0.0
        while d < length:
            step = 0.55 + 0.35 * r.random()
            x += lean * step + (r.random() - 0.5) * 0.55
            y -= step
            d += step
            if not soil_free(x, y, 0.25):
                break
            pts.append((x, y))
        if len(pts) >= 3:
            mb.stroke(pts, w, z, C['crack'], taper=0.8)
        return pts
    main = walk(x0, surf(x0) + 0.02, depth, width, (r.random() - 0.5) * 0.5)
    for _ in range(r.choice((1, 1, 2))):
        if len(main) > 3:
            bx, by = main[r.randrange(1, len(main) - 1)]
            walk(bx, by, depth * (0.3 + 0.3 * r.random()), width * 0.62, r.choice((-1, 1)) * (0.35 + 0.4 * r.random()))


def _roots(X0, X1):
    r = random.Random(41)
    mb = MB()
    z = CUT + 0.024
    x = X0
    while x < X1:
        if soil_free(x, surf(x) - 0.4, 0.3) and soil_free(x, surf(x) - 1.6, 0.3):
            _root(mb, r, x, 2.6 + 3.6 * r.random(), 0.11 + 0.06 * r.random(), z)
        x += 2.2 + 4.6 * r.random()
    for x0 in (-4.75, 4.5):                     # one each side of the pit, where the opening shot looks
        _root(mb, r, x0, 5.2, 0.15, z)
    # root hairs just under the surface
    x = X0
    while x < X1:
        if soil_free(x, surf(x) - 0.5, 0.15):
            L = 0.16 + 0.34 * r.random()
            dx = (r.random() - 0.5) * 0.2
            y = surf(x) - 0.2
            mb.stroke([(x, y), (x + dx * 0.5, y - L * 0.5), (x + dx, y - L)], 0.04, z, C['crack'], taper=0.6, steps=4, round_ends=False)
        x += 0.35 + 0.9 * r.random()
    return mb.obj('roots')


def _worms(X0, X1):
    r = random.Random(9)
    mb = MB()
    spots = [(-5.6, -3.4), (4.9, -2.2), (-4.3, -8.4), (6.5, -6.0)]
    x = X0
    while x < X1:
        spots.append((x + r.random() * 6, surf(x) - 1.6 - r.random() * 7.5))
        x += 7.5
    k = 0
    for cx, cy in spots:
        L, a = 1.1 + 0.6 * r.random(), (r.random() - 0.5) * 1.2
        amp, ph = 0.16 + 0.08 * r.random(), r.random() * 6
        pts = []
        for i in range(9):
            t = i / 8 - 0.5
            lx, ly = t * L, amp * math.sin(t * 9 + ph)
            pts.append((cx + lx * math.cos(a) - ly * math.sin(a), cy + lx * math.sin(a) + ly * math.cos(a)))
        if not all(soil_free(px, py, 0.3) for px, py in pts):
            continue
        z = CUT + 0.1 + (k % 3) * 0.02
        k += 1
        mb.stroke(pts, 0.3, z, '#8e3f52', steps=32)
        mb.stroke(pts, 0.2, z + 0.006, '#f4a3ad', steps=32)
        mb.stroke([pts[1], pts[2], pts[3]], 0.05, z + 0.012, '#fbd0d4', steps=8)
    return mb.obj('worms')


def _fringe(X0, X1):
    """The sandy top layer seen in section, with a ragged lower edge."""
    r = random.Random(13)
    mb = MB()
    z = CUT + 0.05
    step = 0.22
    run = []

    def flush():
        if len(run) > 1:
            for (xa, ya), (xb, yb) in zip(run, run[1:]):
                mb.face([(xa, ya - 0.07, z), (xb, yb - 0.07, z), (xb, surf(xb) + 0.01, z), (xa, surf(xa) + 0.01, z)], '#6f4226')
                mb.face([(xa, ya, z + 0.01), (xb, yb, z + 0.01), (xb, surf(xb) + 0.01, z + 0.01), (xa, surf(xa) + 0.01, z + 0.01)], C['sandDark'])
        run.clear()
    x = X0
    i = 0
    while x < X1:
        if soil_free(x, surf(x) - 0.6, 0.1):
            d = 0.2 + 0.05 * math.sin(x * 1.3) + (0.16 * r.random() if i % 2 else 0.0)
            run.append((x, surf(x) - d))
        else:
            flush()
        x += step
        i += 1
    flush()
    return mb.obj('fringe')


def tuft(mb, x, y, z, s, r, dry=True):
    """A small clump of grass blades standing in the XY plane (drawn outline behind each blade)."""
    cols = ('#c9b05a', '#b39a48', '#a8a04e') if dry else ('#6fae4e', '#5c9c43', '#84bd5e')
    n = r.choice((4, 5, 6))
    for i in range(n):
        a = (i / (n - 1) - 0.5) * 1.5 + (r.random() - 0.5) * 0.2
        L = s * (0.7 + 0.5 * r.random()) * (1 - 0.35 * abs(a))
        w = s * 0.11
        bx = x + (i / (n - 1) - 0.5) * s * 0.5
        tip = (bx + math.sin(a) * L, y + math.cos(a) * L)
        zz = z + i * 0.012
        e = 0.035
        mb.face([(bx - w - e, y - 0.02, zz), (bx + w + e, y - 0.02, zz), (tip[0] + math.sin(a) * e * 2, tip[1] + e * 2, zz)], '#4a4320')
        mb.face([(bx - w, y, zz + 0.006), (bx + w, y, zz + 0.006), (tip[0], tip[1], zz + 0.006)], cols[i % 3])


def _edge_tufts():
    """Dry grass at the cut edge, only where nothing in the episode stands."""
    r = random.Random(21)
    mb = MB()
    spans = [(18.6, 44.0), (-29.6, -27.4), (-100.0, -74.0)] + [(m - 1.3, m + 1.3) for m in (-37.5, -44.5, -51.5, -58.5, -65.5)]
    for a, b in spans:
        x = a + r.random() * 1.2
        while x < b:
            tuft(mb, x, surf(x), CUT - 0.12 - 0.5 * r.random(), 0.42 + 0.3 * r.random(), r)
            x += 1.1 + 2.6 * r.random()
    return mb.obj('edge_tufts')


def dress_soil():
    """Decorate the cutaway face: soil layers under hand-drawn lines, pebbles, roots, worms, sandy fringe, tufts."""
    before = set(bpy.data.objects)
    X0, X1 = -112.0, 48.0
    _layers(-345.0, 265.0)
    _, n = _pebbles(X0, X1, -40.0)
    _roots(X0, X1)
    _worms(X0, X1)
    _fringe(X0, X1)
    _edge_tufts()
    _stash([o for o in bpy.data.objects if o not in before])
