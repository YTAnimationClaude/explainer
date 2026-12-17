# Episode 012 — The Well With 3,500 Steps (Chand Baori, Rajasthan). Blender build.
# A desert village with a plain well: a narrow shaft, rope and bucket, water at the bottom. The water table sinks and
# the rope gets too short; the hole is dug wider (the dirt fill vanishes floor by floor, revealing 13 terraces), the
# left wall is lined with a staircase, the village crowds in, thousands of zigzag steps appear on three sides with
# tiny people everywhere, the hot sun on top, the cool shaded bottom (terraces tinted orange to blue, a thermometer
# that rides down), the payoff (13 floors) and the reframe: the pit flips up into a palace.
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
# The pit is a square inverted stepped pyramid centred on x = 0 and on the cut plane (its front half is cut away).
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit  # noqa: E402
from kit import *      # noqa: E402,F401,F403
from base import CUT, TEX, cam  # noqa: E402
from timeline import clamp01, lerp, ease, ramp, pop, win, pop_win, CameraRig  # noqa: E402

INK = '#241a13'
C = dict(
    sand='#f3d7a0', sandTop='#ecc68c', soil='#c9925d', rock='#b47d52', wet='#9dbfdc', wetLine='#4f7fa8',
    dirt='#cf9a64', shaft='#a8754a', stone='#efca94', coping='#f6dcb0', tread='#fff6e2', stepFace='#b67a43',
    water='#5fb6ea', waterTop='#9fd8f5', wood='#b07a4a', rope='#e7cf96', bucket='#7f8f9f',
    hot='#ff9f52', cool='#86c0f0', glass='#f4fbff', red='#e8433f', blue='#4f9fe8', gold='#ffd23f',
    house=('#f1d3a1', '#e9c08a', '#f6e2bd', '#9ec3e6', '#f0c79b'), roof='#e2b57c', door='#6b4a35',
    leaf='#8fb85a', trunk='#8a5a36', palace='#f4cf98', palace2='#eac084', arch='#7a4f36',
)

H = 1.6                     # height of one floor
S = 0.9                     # how far each floor steps in
NF = 13                     # floors
WB = 2.4                    # half width of the pool basin at the bottom
W = [WB + (NF - k) * S for k in range(NF + 1)]     # W[k] = half width of floor k (W[13] = basin)
Y = [-k * H for k in range(NF + 1)]                 # Y[k] = top of floor k
YB = -22.6                  # basin floor
ZB = [CUT - w for w in W]   # back wall of floor k
FZ = CUT + 0.02             # the pit's front edges stand a hair in front of the soil face
NST = 3                     # steps per floor in a flight
RR, HH = S / NST, H / NST   # step run and rise
DF = 1.2                    # how far the flights reach back from the cut
SX, SZ = 1.2, 2.3           # the old well shaft: half width, depth back from the cut
YW0, YW1, YW2, YWP = -7.0, -14.0, -21.2, -21.2     # water table: hook, first drop, second drop, pool
E = 0.06


def rot(o, x=0.0, y=0.0, z=0.0):
    o.rotation_mode = 'ZYX'
    o.rotation_euler = (x, y, z)
    return o


def in_pit(x, y):
    if y >= 0:
        return False
    if y > Y[NF]:
        return abs(x) < W[int(-y // H)]
    if y > YB:
        return abs(x) < WB
    return False


# ---------------------------------------------------------------- a small mesh builder with shared corners
class Mesh:
    def __init__(self, origin=(0, 0, 0), uvs=2.5):
        self.bm = bmesh.new()
        self.V = {}
        self.uv = self.bm.loops.layers.uv.new('UVMap')
        self.o = origin
        self.uvs = uvs

    def v(self, p):
        key = tuple(round(c, 4) for c in p)
        if key not in self.V:
            self.V[key] = self.bm.verts.new(tuple(key[i] - self.o[i] for i in range(3)))
        return self.V[key]

    def face(self, pts, mi=0, normal=None):
        f = self.bm.faces.new([self.v(p) for p in pts])
        f.material_index = mi
        f.normal_update()
        if normal is not None and f.normal.dot(Vector(normal)) < 0:
            f.normal_flip()
        ax = max(range(3), key=lambda i: abs(f.normal[i]))
        for loop in f.loops:
            co = loop.vert.co + Vector(self.o)
            u, v = (co.z, co.y) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)
            loop[self.uv].uv = (u / self.uvs, v / self.uvs)
        return f

    def grid_xy(self, xs, ys, z, mi, hole=None, normal=(0, 0, 1)):
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(ys, ys[1:]):
                if hole and hole((a + b) / 2, (c + d) / 2):
                    continue
                self.face([(a, c, z), (b, c, z), (b, d, z), (a, d, z)], mi, normal)

    def grid_xz(self, xs, zs, y, mi, hole=None):
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(zs, zs[1:]):
                if hole and hole((a + b) / 2, (c + d) / 2):
                    continue
                self.face([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], mi, (0, 1, 0))

    def obj(self, name, mats, **kw):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        o = kit._obj(name, me, mats, **kw)
        o.location = self.o
        return o


def cuts(a, b, step, extra=()):
    return breaks((a, b, step), extra=[v for v in extra if a <= v <= b])


# ---------------------------------------------------------------- stage
def build_stage():
    import backdrop as bd
    out = {}
    gM = toon(C['sand'], tex=TEX('sand'), name='ground')
    hw = W[0] + 0.05
    xs = breaks((-400, -80, 10), (-80, 80, 1.0), (80, 400, 10), extra=(-hw, hw))
    zs = breaks((-30, CUT, 1.0), extra=(CUT - hw,))
    out['ground'] = sheet(xs, zs, lambda x, z: (x, 0.0, z), gM, solid=lambda x, z: not (abs(x) < hw and z > CUT - hw),
                          uv=lambda x, z: (x / 9, z / 9))
    out['far'] = sheet(breaks((-400, 400, 10)), breaks((-300, -28, 6.0)), lambda x, z: (x, 0.05, z), gM,
                       uv=lambda x, z: (x / 9, z / 9), line=False)
    out['gM'] = gM
    # the soil face with the pit's stepped hole (no ink: the pit's own edges draw the outline)
    sandM = toon(C['sandTop'], tex=TEX('soil'), flat=True, name='faceSand')
    soilM = toon(C['soil'], tex=TEX('soil'), flat=True, name='faceSoil')
    rockM = toon(C['rock'], tex=TEX('soil'), flat=True, name='faceRock')
    out['soilM'] = soilM
    fx = breaks((-400, -60, 10), (-60, 60, 0.9), (60, 400, 10), extra=[s * w for w in W for s in (-1, 1)])
    fy = breaks((-70, -30, 2.0), (-30, 0, 0.8), extra=Y + [YB, -2.0, -27.0])
    m = Mesh()
    mat = lambda yc: 0 if yc > -2.0 else (1 if yc > -27.0 else 2)
    for a, b in zip(fx, fx[1:]):
        for c, d in zip(fy, fy[1:]):
            if in_pit((a + b) / 2, (c + d) / 2):
                continue
            m.face([(a, c, CUT), (b, c, CUT), (b, d, CUT), (a, d, CUT)], mat((c + d) / 2), (0, 0, 1))
    out['face'] = m.obj('soilFace', [sandM, soilM, rockM], line=False)
    # proper soil uvs (x/8, y/8) so the fill plugs match seamlessly
    me = out['face'].data
    uvl = me.uv_layers[0].data
    for p in me.polygons:
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uvl[li].uv = (co.x / 8, co.y / 8)
    # strata lines and pebbles on the face
    mb = bd.MB()
    r = random.Random(12)
    for yy, col in ((-2.0, '#b98552'), (-27.0, '#7f9fc2')):
        pts = [(x, yy + 0.12 * math.sin(x * 0.7) + 0.08 * math.sin(x * 1.9 + 1)) for x in breaks((-120, 120, 0.5))]
        seg = []
        for p in pts:
            if in_pit(p[0], p[1] + 0.3) or in_pit(p[0], p[1] - 0.3) or abs(p[0]) < W[1] + 0.5 and yy > -3:
                if len(seg) > 1:
                    mb.stroke(seg, 0.09, CUT + 0.045, col, steps=len(seg) * 2, round_ends=False)
                seg = []
            else:
                seg.append(p)
        if len(seg) > 1:
            mb.stroke(seg, 0.09, CUT + 0.045, col, steps=len(seg) * 2, round_ends=False)
    for i in range(520):
        x, y = -110 + 220 * r.random(), -60 + 59 * r.random()
        if any(in_pit(x + dx, y + dy) for dx in (-0.7, 0, 0.7) for dy in (-0.7, 0, 0.7)):
            continue
        if 14.6 < x < 16.4 and y > -22:          # keep the floor gauge clear
            continue
        rad = 0.1 + 0.18 * r.random()
        sd = r.randrange(999)
        mb.oval(x, y, CUT + 0.045, rad + 0.05, rad * 0.7 + 0.05, INK, seed=sd, wob=0.06)
        mb.oval(x, y, CUT + 0.048, rad, rad * 0.7, r.choice(('#efe3cf', '#e2d3bb', '#d6c4a6')), seed=sd, wob=0.06)
    mb.obj('pebbles')
    return out


def build_far():
    import backdrop as bd
    before = set(bpy.data.objects)
    far = group(name='far')
    far.location = (0, 0, bd.ZH)
    bd._drive(far, 'rotation_euler', 0, f'{bd.PHI}*clamp((0.5236-atan2(cy-ty,cz-tz))/0.3142,0,1.2)')

    def hang(o):
        o.parent = far
        o.location = (0, 0, -bd.ZH)
        return o
    xs = breaks((-700, 700, 3.0))
    d1, d2 = bd.waves(71, 70), bd.waves(72, 40)
    hang(bd.curtain('dunes_far', xs, lambda x: 4.0 + 3.5 * d1(x), -262, toon('#f6e0b0', flat=True), toon('#c9a26a', flat=True), 0.3))
    hang(bd.curtain('dunes_near', xs, lambda x: 1.6 + 2.2 * d2(x), -200, toon('#f0cf8c', flat=True), toon('#b88a52', flat=True), 0.3))
    # a hill fort far away on the left
    mb = bd.MB()
    fx, fy, fz = -120, 3.0, -230
    mb.face([(fx - 30, fy - 3, fz), (fx + 26, fy - 3, fz), (fx + 22, fy + 6, fz), (fx - 26, fy + 6, fz)], '#e3b47a')
    for i in range(7):
        x = fx - 24 + i * 7.6
        mb.face([(x, fy + 6, fz + 0.2), (x + 5, fy + 6, fz + 0.2), (x + 5, fy + 9, fz + 0.2), (x, fy + 9, fz + 0.2)], '#e9be86')
        mb.oval(x + 2.5, fy + 9, fz + 0.3, 2.5, 1.8, '#e9be86', seg=16)
    hang(mb.obj('fort'))
    sky = dict(sun=bd._sun(), clouds=bd._clouds()[:3])
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky


def build_village():
    """Flat-roofed houses around the well, a little domed pavilion and khejri trees."""
    r = random.Random(4)
    dM = toon(C['door'], flat=True, name='door')
    roofM = toon(C['roof'], name='roof')
    spots = [(-31, -14, 6, 4.2), (-23, -20, 5, 3.4), (-14, -24, 6, 4.8), (-5, -22, 4.5, 3.2), (5, -24, 5.5, 4.0),
             (14, -21, 5, 3.6), (24, -17, 6, 4.4), (33, -12, 5, 3.4), (-29.5, -4, 4.5, 3.0), (28, -4, 5, 3.6),
             (-38, -6, 5, 3.8), (39, -3, 4.5, 3.2)]
    out = []
    for i, (x, z, w, h) in enumerate(spots):
        d = 3.2 + r.random() * 1.2
        col = C['house'][i % len(C['house'])]
        wM = toon(col, tex=TEX('plaster'), name=f'house{i}')
        parts = [at(box(w, h, d, wM), x, h / 2 + 0.01, z), at(box(w + 0.3, 0.32, d + 0.3, roofM), x, h + 0.16, z)]
        fz = z + d / 2 + 0.03
        dw = 0.9
        parts.append(no_line(poly([(x - 0.6 - dw / 2, 0.02, fz), (x - 0.6 + dw / 2, 0.02, fz), (x - 0.6 + dw / 2, 1.7, fz), (x - 0.6 - dw / 2, 1.7, fz)], dM)))
        parts.append(no_line(poly([(x + 1.0, h - 1.6, fz), (x + 1.6, h - 1.6, fz), (x + 1.6, h - 0.9, fz), (x + 1.0, h - 0.9, fz)], dM)))
        if i % 3 == 1:
            parts.append(at(kit.dome(1.0, roofM, seg=16), x + w / 4, h + 0.3, z))
        out.append(join(*parts, name='house'))
    # a small domed pavilion (chhatri) on the right
    pM = toon(C['coping'], name='chhatri')
    cx, cz = 20.0, -9.0
    pav = [at(box(3.4, 0.4, 3.4, pM), cx, 0.2, cz)]
    for dx in (-1.3, 1.3):
        for dz in (-1.3, 1.3):
            pav.append(at(cyl(0.16, 0.16, 2.4, pM, seg=8), cx + dx, 1.6, cz + dz))
    pav.append(at(box(3.6, 0.35, 3.6, pM), cx, 2.95, cz))
    pav.append(at(kit.dome(1.5, toon('#f2c27e', name='chhatriDome'), seg=20), cx, 3.12, cz))
    out.append(join(*pav, name='chhatri'))
    # khejri trees
    lM, tM = toon(C['leaf'], name='leaf'), toon(C['trunk'], name='trunk')
    for x, z, s in ((-19.5, -7.0, 1.0), (-35, -18, 1.2), (30, -22, 1.1), (19, -15, 0.9), (-9, -30, 1.0), (37, -7, 1.0)):
        tr = at(cyl(0.18 * s, 0.26 * s, 2.6 * s, tM, seg=8), x, 1.3 * s, z)
        cr = at(ball(1.6 * s, lM, sy=0.55, seg=16), x, 2.9 * s, z)
        out.append(join(tr, cr, name='tree'))
    return out


# ---------------------------------------------------------------- the pit
def build_pit():
    """One mesh: 13 terraces (riser + ledge each), the basin, and a coping ring round the top.
    Material k = floor k (0..13), 14 = coping."""
    m = Mesh(uvs=2.4)
    for k in range(NF + 1):
        w, top = W[k], (0.03 if k == 0 else Y[k])
        bot = Y[k + 1] if k < NF else YB
        zb = ZB[k]
        wi = W[k + 1] if k < NF else None
        zi = ZB[k + 1] if k < NF else None
        # back riser
        bot_pts = [(-w, bot, zb)] + ([(-wi, bot, zb), (wi, bot, zb)] if wi else []) + [(w, bot, zb)]
        m.face(bot_pts + [(w, top, zb), (-w, top, zb)], k, (0, 0, 1))
        # side risers
        for s in (-1, 1):
            zz = [zb] + ([zi] if zi else []) + [FZ]
            m.face([(s * w, bot, z) for z in zz] + [(s * w, top, FZ), (s * w, top, zb)], k, (-s, 0, 0))
        # ledge (floor of the basin for k = 13)
        if wi:
            for s in (-1, 1):
                m.face([(s * w, bot, zb), (s * wi, bot, zb), (s * wi, bot, zi), (s * w, bot, zi)], k, (0, 1, 0))
                m.face([(s * w, bot, zi), (s * wi, bot, zi), (s * wi, bot, FZ), (s * w, bot, FZ)], k, (0, 1, 0))
            m.face([(-wi, bot, zb), (wi, bot, zb), (wi, bot, zi), (-wi, bot, zi)], k, (0, 1, 0))
        else:
            m.face([(-w, bot, zb), (w, bot, zb), (w, bot, FZ), (-w, bot, FZ)], k, (0, 1, 0))
    # coping
    w, c = W[0], W[0] + 0.15
    for s in (-1, 1):
        m.face([(s * c, 0.03, ZB[0] - 0.15), (s * w, 0.03, ZB[0] - 0.15), (s * w, 0.03, ZB[0]), (s * w, 0.03, FZ), (s * c, 0.03, FZ)], 14, (0, 1, 0))
    m.face([(-w, 0.03, ZB[0] - 0.15), (w, 0.03, ZB[0] - 0.15), (w, 0.03, ZB[0]), (-w, 0.03, ZB[0])], 14, (0, 1, 0))
    dirt = toon(C['dirt'], tex=TEX('pit_side'), name='pitDirt')
    stones = [toon(C['stone'], tex=TEX('bricks'), name=f'floor{k}') for k in range(NF + 1)]
    cop = toon(C['coping'], tex=TEX('bricks'), name='coping')
    o = m.obj('pit', stones + [cop])
    return o, dirt, stones


def build_fills(soilM, gM):
    """The plain well before it is dug wider: per floor a plug of dirt (lid + front face, no ink) with the narrow
    shaft through it. Plug k is removed when floor k is dug out."""
    lidM = toon(C['dirt'], tex=TEX('pit_side'), name='lidDirt')
    shM = toon(C['shaft'], tex=TEX('pit_side'), name='shaftWall')
    inkM = toon(INK, flat=True, name='ink')
    fills = []
    for k in range(NF + 1):
        ext = 0.2 if k == 0 else 0.06
        w = W[k] + ext
        top = 0.045 if k == 0 else Y[k] + 0.03
        bot = (Y[k + 1] if k < NF else YB) - 0.1
        m = Mesh(origin=(0, top, CUT + 0.03), uvs=8)
        shaft = lambda x, z: abs(x) < SX and z > CUT - SZ
        xs = cuts(-w, w, 1.0, (-SX, SX))
        zs = cuts(ZB[k] - ext, CUT + 0.03, 1.0, (CUT - SZ,))
        m.grid_xz(xs, zs, top, 1, hole=shaft)
        ys = cuts(bot, top, 0.8)
        m.grid_xy(xs, ys, CUT + 0.03, 0, hole=lambda x, y: abs(x) < SX)
        # shaft walls
        sb = max(bot, -22.55)
        for s in (-1, 1):
            m.face([(s * SX, sb, CUT - SZ), (s * SX, sb, CUT + 0.03), (s * SX, top, CUT + 0.03), (s * SX, top, CUT - SZ)], 2, (-s, 0, 0))
        m.face([(-SX, sb, CUT - SZ), (SX, sb, CUT - SZ), (SX, top, CUT - SZ), (-SX, top, CUT - SZ)], 2, (0, 0, 1))
        if k == NF:
            m.face([(-SX, -22.55, CUT - SZ), (SX, -22.55, CUT - SZ), (SX, -22.55, CUT + 0.03), (-SX, -22.55, CUT + 0.03)], 2, (0, 1, 0))
        # ink: the shaft's front edges, its back corners, and the rim on the ground
        lw = 0.09
        for s in (-1, 1):
            x0 = s * SX
            m.face([(x0 - lw / 2, sb, CUT + 0.036), (x0 + lw / 2, sb, CUT + 0.036), (x0 + lw / 2, top, CUT + 0.036), (x0 - lw / 2, top, CUT + 0.036)], 3, (0, 0, 1))
            xb = s * (SX - 0.04)
            m.face([(xb - 0.035, sb, CUT - SZ + 0.01), (xb + 0.035, sb, CUT - SZ + 0.01), (xb + 0.035, top, CUT - SZ + 0.01), (xb - 0.035, top, CUT - SZ + 0.01)], 3, (0, 0, 1))
        if k == 0:
            yl = top + 0.008
            m.face([(-SX - lw, yl, CUT - SZ - lw), (SX + lw, yl, CUT - SZ - lw), (SX + lw, yl, CUT - SZ), (-SX - lw, yl, CUT - SZ)], 3, (0, 1, 0))
            for s in (-1, 1):
                m.face([(s * SX, yl, CUT - SZ), (s * (SX + lw), yl, CUT - SZ), (s * (SX + lw), yl, CUT + 0.036), (s * SX, yl, CUT + 0.036)], 3, (0, 1, 0))
        top_mat = gM if k == 0 else lidM
        o = m.obj(f'fill{k}', [soilM, top_mat, shM, inkM], line=False)
        # the ground-level lid uses the ground's uvs
        me = o.data
        uvl = me.uv_layers[0].data
        for p in me.polygons:
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co + o.location
                if p.material_index == 1:
                    uvl[li].uv = (co.x / 9, co.z / 9) if k == 0 else (co.x / 4, co.z / 4)
                elif p.material_index == 0:
                    uvl[li].uv = (co.x / 8, co.y / 8)
        fills.append(o)
    return fills


def build_flights():
    """Stair flights along the side walls at the cut: per floor and side a solid flight of NST steps going from the
    top of the riser down to the next floor. Their front faces sit in front of the pit's edges."""
    stM = toon(C['coping'], tex=TEX('bricks'), name='flight')
    L, R = [], []
    for k in range(NF):
        zf = CUT + (0.04 if k % 2 == 0 else 0.055)
        wk, wn, yk, yn = W[k], W[k + 1], Y[k], Y[k + 1]
        prof = [(wk + E, yk)]
        for j in range(NST):
            prof += [(wk - (j + 1) * RR, yk - j * HH), (wk - (j + 1) * RR, yk - (j + 1) * HH if j < NST - 1 else yn - E)]
        prof.append((wk + E, yn - E))
        for s, out in ((1, R), (-1, L)):
            m = Mesh(origin=(0, yn - E, CUT), uvs=1.6)
            P = [(s * x, y) for x, y in prof]
            fr = [(x, y, zf) for x, y in P]
            bk = [(x, y, CUT - DF) for x, y in P]
            m.face(fr, 0, (0, 0, 1))
            m.face(bk[::-1], 0, (0, 0, -1))
            n = len(P)
            for i in range(n):
                a, b = i, (i + 1) % n
                m.face([fr[a], fr[b], bk[b], bk[a]], 0)
            bmesh.ops.recalc_face_normals(m.bm, faces=m.bm.faces)
            out.append(m.obj(f'flight{k}', [stM]))
    return L, R


def build_zigzag():
    """The criss-cross flights on the back wall of every floor (decals in front of the back riser)."""
    import backdrop as bd
    out = []
    for k in range(NF):
        zb = ZB[k] + 0.03
        y0, y1 = Y[k + 1] + 0.07, Y[k] - 0.07
        hh = y1 - y0
        fw, bw, n = 1.05, 0.5, 6
        sx, dy = (fw - bw) / (n - 1), hh / n
        npair = int((2 * W[k] - 0.3) // (2 * fw))
        xs0 = -npair * fw
        ym = (y0 + y1) / 2
        mb = bd.MB()
        for p in range(npair):
            xs = xs0 + p * 2 * fw
            for i in range(n):
                for left in (xs + i * sx, xs + 2 * fw - i * sx - bw):
                    a, b = left, left + bw
                    c, d = y0 + i * dy, y0 + (i + 1) * dy
                    mb.face([(a, c - ym, 0), (b, c - ym, 0), (b, d - 0.3 * dy - ym, 0), (a, d - 0.3 * dy - ym, 0)], C['stepFace'])
                    mb.face([(a, d - 0.3 * dy - ym, 0), (b, d - 0.3 * dy - ym, 0), (b, d - ym, 0), (a, d - ym, 0)], C['tread'])
                    mb.face([(a, d - 0.025 - ym, 0.006), (b, d - 0.025 - ym, 0.006), (b, d + 0.02 - ym, 0.006), (a, d + 0.02 - ym, 0.006)], INK)
        o = mb.obj(f'zig{k}')
        o.location = (0, ym, zb)
        out.append(o)
    return out


def person(x, y, z, col, r):
    skin = toon(r.choice(('#f0c49a', '#d9a273', '#c68c5e')))
    body = at(cyl(0.11, 0.2, 0.6, toon(col), seg=8), x, y + 0.3, z)
    head = at(ball(0.14, skin, seg=10), x, y + 0.72, z)
    parts = [body, head]
    if r.random() < 0.4:
        parts.append(at(ball(0.12, toon('#d9a531'), sy=0.8, seg=8), x, y + 0.92, z))
    return parts


def set_origin_y(o, y):
    for v in o.data.vertices:
        v.co.y -= y
    o.location = (0, y, 0)


def seg_line(mb, pts, w, z, col):
    """A straight-segment ink line through 2D points (no smoothing), with square joints."""
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d * w / 2, dx / d * w / 2
        ex, ey = dx / d * w / 2, dy / d * w / 2
        mb.face([(ax - nx - ex, ay - ny - ey, z), (bx - nx + ex, by - ny + ey, z), (bx + nx + ex, by + ny + ey, z), (ax + nx - ex, ay + ny - ey, z)], col)


SARI = ('#e85a8a', '#f39a2b', '#f6c945', '#d9433f', '#2fa7a0', '#8e5bc8', '#4f86d9', '#f6efe2', '#7cc05c')


def tread(k, j, s):
    """(x, y) of the middle of step j (0..NST-1) of floor k's flight on side s."""
    return s * (W[k] - (j + 0.5) * RR), Y[k] - j * HH


def build_crowd():
    r = random.Random(77)
    floors = []
    for k in range(NF):
        parts = []
        yk = Y[k + 1] + 0.02
        n = max(1, int(2 * W[k + 1] / 2.0))
        for i in range(n):
            x = -W[k + 1] + 0.6 + (2 * W[k + 1] - 1.2) * (i + 0.2 + 0.6 * r.random()) / n
            parts += person(x, yk, (ZB[k] + ZB[k + 1]) / 2 + (r.random() - 0.5) * 0.2, r.choice(SARI), r)
        for s in (-1, 1):
            for i in range(2):
                z = ZB[k] + 0.9 + (CUT - DF - 0.6 - ZB[k] - 0.9) * (i + 0.2 + 0.6 * r.random()) / 2
                parts += person(s * (W[k] + W[k + 1]) / 2, yk, z, r.choice(SARI), r)
            j = r.randrange(NST)
            tx, ty = tread(k, j, s)
            parts += person(tx, ty + 0.02, CUT - 0.6, r.choice(SARI), r)
        o = join(*parts, name=f'crowd{k}')
        set_origin_y(o, Y[k + 1])
        floors.append(o)
    # the village at the rim, and a single queue down the left staircase
    parts = []
    for i in range(34):
        x = -15.4 - 6.0 * r.random()
        z = CUT - 0.6 - 9.0 * r.random()
        parts += person(x, 0.02, z, r.choice(SARI), r)
    for k in range(4):
        for j in range(NST):
            tx, ty = tread(k, j, -1)
            parts += person(tx, ty + 0.02, CUT - 0.6, r.choice(SARI), r)
    rim = join(*parts, name='crowdRim')
    return floors, rim


def build_well():
    """The old well's parapet, frame, pulley, rope and bucket (one group, pivot at the shaft)."""
    stM, wM = toon(C['coping'], tex=TEX('bricks'), name='parapet'), toon(C['wood'], name='wood')
    zc = CUT - SZ / 2
    parts = [at(box(2 * SX + 0.8, 0.7, 0.4, [stM]), 0, 0.4, CUT - SZ - 0.2)]
    for s in (-1, 1):
        parts.append(at(box(0.4, 0.68, SZ + 0.04, [stM]), s * (SX + 0.2), 0.39, CUT - SZ / 2 + 0.01))
        parts.append(at(cyl(0.11, 0.13, 3.2, wM, seg=8), s * (SX + 0.2), 2.3, zc))
    parts.append(at(cyl(0.09, 0.09, 2 * SX + 1.0, wM, seg=8), 0, 3.75, zc, rot=(0, 0, math.pi / 2)))
    parts.append(at(cyl(0.38, 0.38, 0.16, toon('#8a5a36', name='pulley'), seg=16), 0, 3.4, zc, rot=(math.pi / 2, 0, 0)))
    ropeM = toon(C['rope'], name='rope')
    yb = -7.1
    parts.append(at(cyl(0.045, 0.045, 3.4 - (yb + 0.35), ropeM, seg=6), -0.36, (3.4 + yb + 0.35) / 2, zc))
    bM = toon(C['bucket'], name='bucket')
    parts.append(at(cyl(0.42, 0.33, 0.62, bM, seg=14), -0.36, yb, zc))
    parts.append(at(cyl(0.045, 0.045, 0.5, ropeM, seg=6), -0.36, yb + 0.55, zc))
    g = group(*parts, name='well')
    pivot = group(g, name='wellPivot')
    pivot.location = (0, 0, zc)
    g.location = (0, 0, -zc)
    return pivot


def build_water():
    """The water body: a box from the shaft floor up to the water table (front face at the cut)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 2
        v.co.z = v.co.z - 0.5      # z in -1..0
        v.co.y = v.co.y + 0.5      # y in 0..1
    # authoring space: x right, y up, z toward camera (cube is symmetric so the axis swap does not matter here)
    o = kit._bm_obj('water', bm, toon(C['water'], name='water'))
    o.location = (0, -22.55, CUT + 0.04)
    return o


def build_bands():
    """Wet soil below the water table on the cut face. A: around the shaft (scaled to the level), B: around the pool."""
    import backdrop as bd
    wM = toon(C['wet'], tex=TEX('soil'), flat=True, name='wetSoil')
    out = {}
    for name, gap, top in (('A', SX - 0.01, 60.0), ('B', WB - 0.01, YWP + 60.0)):
        m = Mesh(origin=(0, -60.0, CUT + 0.035), uvs=8)
        xs_l = breaks((-120, -gap, 2.0))
        xs_r = breaks((gap, 120, 2.0))
        ys = breaks((-60, -60 + top, 2.0))
        for xs in (xs_l, xs_r):
            m.grid_xy(xs, ys, CUT + 0.035, 0)
        o = m.obj('band' + name, [wM], line=False)
        me = o.data
        uvl = me.uv_layers[0].data
        for p in me.polygons:
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co + o.location
                uvl[li].uv = (co.x / 8, co.y / 8)
        out[name] = o
        mb = bd.MB()
        for xa, xb in ((-120, -gap), (gap, 120)):
            pts = [(x, 0.06 * math.sin(x * 1.3)) for x in breaks((xa, xb, 0.4))]
            mb.stroke(pts, 0.14, 0.0, C['wetLine'], steps=len(pts) * 2, round_ends=False)
        ln = mb.obj('bandLine' + name)
        ln.location = (0, top - 60.0, CUT + 0.04)
        out['line' + name] = ln
    m = Mesh(origin=(0, -60.0, CUT + 0.035), uvs=8)
    m.grid_xy(breaks((-WB - 0.05, WB + 0.05, 1.0)), breaks((-60, YB, 2.0)), CUT + 0.035, 0)
    o = m.obj('bandFoot', [wM], line=False)
    me = o.data
    uvl = me.uv_layers[0].data
    for p in me.polygons:
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co + o.location
            uvl[li].uv = (co.x / 8, co.y / 8)
    return out


def build_thermo():
    gM = toon(C['glass'], name='thermoGlass')
    rM = toon(C['red'], flat=True, name='thermoRed')
    tube = at(cyl(0.3, 0.3, 3.4, gM, seg=16), 0, 2.2, 0)
    cap = at(ball(0.3, gM, seg=16), 0, 3.9, 0)
    bulb = at(ball(0.55, rM, seg=18), 0, 0.55, 0)
    col = no_line(cyl(0.13, 0.13, 1.0, rM, seg=10))
    colg = group(col, name='thermoCol')
    col.location = (0, 0.5, 0.22)
    colg.location = (0, 0.6, 0)
    ticks = [no_line(at(box(0.22, 0.05, 0.05, [toon(INK, flat=True)]), -0.16, 1.4 + 0.45 * i, 0.29)) for i in range(6)]
    g = group(tube, cap, bulb, colg, *ticks, name='thermo')
    no_shadow(g)
    return g, colg, rM


def build_heat():
    import backdrop as bd
    waves = []
    for i in range(7):
        mb = bd.MB()
        pts = [(0.32 * math.sin(v * 2.6 + i), v) for v in [j * 0.2 for j in range(15)]]
        mb.stroke(pts, 0.24, 0.0, C['hot'], steps=48)
        o = mb.obj('heat')
        waves.append(o)
    cool = []
    for i in range(4):
        mb = bd.MB()
        pts = [(u, 0.18 * math.sin(u * 3.0 + i)) for u in [j * 0.2 for j in range(10)]]
        mb.stroke(pts, 0.14, 0.0, '#e9f6ff', steps=40)
        cool.append(mb.obj('coolAir'))
    return waves, cool


def build_gauge():
    import backdrop as bd
    mb = bd.MB()
    x = 15.5
    pts = [(0, 0.0), (0, Y[NF])]
    mb.stroke(pts, 0.34, -0.004, INK, steps=2)
    mb.stroke(pts, 0.2, 0.0, C['gold'], steps=2)
    for k in range(NF + 1):
        mb.face([(-0.45, Y[k] - 0.09, 0.002), (0.45, Y[k] - 0.09, 0.002), (0.45, Y[k] + 0.09, 0.002), (-0.45, Y[k] + 0.09, 0.002)], INK)
        mb.face([(-0.38, Y[k] - 0.04, 0.004), (0.38, Y[k] - 0.04, 0.004), (0.38, Y[k] + 0.04, 0.004), (-0.38, Y[k] + 0.04, 0.004)], C['gold'])
    o = mb.obj('gauge')
    o.location = (x, 0.0, CUT + 0.07)
    return o


def build_palace():
    """The pit's outline turned into a palace: stacked arcades, narrowing upward, a pavilion on top.
    Built pointing up (y >= 0) around a pivot on the ground line; it starts flipped down over the pit."""
    import backdrop as bd
    mb = bd.MB()
    yt = -Y[NF]
    dome = [(1.9 * math.cos(math.pi * j / 16), yt + 1.8 + 1.6 * math.sin(math.pi * j / 16)) for j in range(17)]
    for k in range(NF):
        w, y0, y1 = W[k], -Y[k], -Y[k + 1]
        mb.face([(-w, y0, 0), (w, y0, 0), (w, y1, 0), (-w, y1, 0)], C['palace'] if k % 2 == 0 else C['palace2'])
    mb.face([(-WB, yt, 0), (WB, yt, 0), (WB, yt + 1.8, 0), (-WB, yt + 1.8, 0)], C['palace'])
    mb.face([(px, py, 0) for px, py in dome], C['gold'])
    left = [(-WB, yt + 1.8), (-WB, yt)]
    for k in range(NF - 1, -1, -1):
        left += [(-W[k], -Y[k + 1]), (-W[k], -Y[k])]
    left = list(reversed(left))
    right = [(-x, y) for x, y in reversed(left)]
    for side in (1, -1):              # details on both faces so it reads when flipped
        dz = 0.012 * side
        for k in range(NF):
            w, y0, y1 = W[k], -Y[k], -Y[k + 1]
            n = max(1, int(2 * w / 1.25))
            for i in range(n):
                cx = -w + (i + 0.5) * 2 * w / n
                aw, ah = 0.5, 1.0
                pts = [(cx - aw / 2, y0 + 0.2), (cx + aw / 2, y0 + 0.2)]
                pts += [(cx + aw / 2 * math.cos(math.pi * j / 8), y0 + 0.2 + ah - aw / 2 + aw / 2 * math.sin(math.pi * j / 8)) for j in range(9)]
                mb.face([(px, py, dz) for px, py in pts], C['arch'])
            seg_line(mb, [(-w, y1), (w, y1)], 0.09, dz * 1.4, INK)
        for cx in (-1.2, 0.0, 1.2):
            pts = [(cx - 0.3, yt + 0.2), (cx + 0.3, yt + 0.2)] + [(cx + 0.3 * math.cos(math.pi * j / 8), yt + 1.1 + 0.3 * math.sin(math.pi * j / 8)) for j in range(9)]
            mb.face([(px, py, dz) for px, py in pts], C['arch'])
        seg_line(mb, [(0, yt + 3.35), (0, yt + 4.2)], 0.12, dz, INK)
        seg_line(mb, left, 0.16, dz * 1.8, INK)
        seg_line(mb, right, 0.16, dz * 1.8, INK)
        seg_line(mb, [(-W[0], 0.0), (W[0], 0.0)], 0.16, dz * 1.8, INK)
        seg_line(mb, dome, 0.12, dz * 1.8, INK)
    o = mb.obj('palace')
    pivot = group(o, name='palacePivot')
    pivot.location = (0, 0, CUT + 0.12)
    return pivot


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')

    rig = CameraRig()
    key = rig.key
    HOOK = cam(0.0, -6.5, 21, 10)
    WIDE = cam(0.0, -5.0, 36, 12)
    key(0, 0.01, HOOK)
    key(T('drop', 'water') - 0.3, 1.2, cam(0.0, -9.0, 17, 8))
    key(T('steps', 'dig') - 0.3, 1.3, cam(0.0, -7.0, 34, 12))
    key(T('steps', 'walk') - 0.6, 1.2, cam(-3.5, -16.0, 15, 10))
    key(T('t_steps') - 0.3, 1.3, WIDE)
    key(T('crowd') - 0.1, 1.2, cam(-8.0, -4.0, 23, 14))
    key(T('zigzag', 'build') - 0.2, 1.3, cam(0.0, -8.0, 32, 16))
    key(T('t_zigzag') - 0.3, 1.2, WIDE)
    key(T('heat') - 0.1, 1.2, cam(9.0, 3.0, 22, 8))
    key(T('cool', 'go') - 0.2, 1.6, cam(1.5, -13.5, 18, 10))
    key(T('t_cool') - 0.3, 1.2, WIDE)
    key(T('payoff', 'thirty') - 0.4, 1.2, cam(0.0, -8.0, 37, 14))
    key(T('reframe') - 0.1, 1.4, cam(0.0, 2.5, 42, 10))
    key(LOOP - 0.15, 0.8, HOOK)

    stage = build_stage()
    sky_ = dict(sun=None, clouds=[])
    try:
        if os.environ.get('EP_BARE'):
            raise RuntimeError('bare mode')
        sky_ = build_far()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print('[ep012] far scenery not used:', repr(e))
    build_village()
    pit, dirtM, stoneMs = build_pit()
    fills = build_fills(stage['soilM'], stage['gM'])
    flL, flR = build_flights()
    zig = build_zigzag()
    crowd, rim = build_crowd()
    well = build_well()
    water = build_water()
    bands = build_bands()
    bandA_co = [tuple(v.co) for v in bands['A'].data.vertices]
    bandA_y = [None]
    thermo, tcol, tcolM = build_thermo()
    heat, coolair = build_heat()
    gauge = build_gauge()
    palace = build_palace()
    import backdrop as bd
    pile = at(kit.dome(1.0, toon(C['dirt'], name='pile'), seg=16), -18.6, 0.01, CUT - 3.6)
    pile.scale = (1, 1, 1)
    clods = [no_shadow(ball(0.22, toon(C['dirt']), seg=10)) for _ in range(4)]

    import figures
    saved = dict(figures.PAL)
    figures.PAL.update(robe='#f6efe2', trim='#d9433f', turban='#e8433f', turban2='#f6c945', trouser='#f6efe2')
    m0 = figures.make_man()
    figures.PAL.update(saved)
    figures.PAL.update(robe='#e85a8a', trim='#f6c945', turban='#f39a2b', turban2='#ffd23f', trouser='#8e5bc8')
    m1 = figures.make_man()
    figures.PAL.update(saved)
    pot = at(ball(0.3, toon('#d9a531', name='pot'), sy=0.85, seg=14), 0, 2.75, 0)
    pot.parent = m1.root

    def place(m, x, y, z, face, s):
        m.root.location = (x, y, z)
        rot(m.root, 0, face, 0)
        scale(m.root, s)

    FS = 0.62
    dig0 = T('steps', 'wider') - 0.1          # floor k is dug out at dig0 + DK * k
    DK = 0.085
    line0 = T('steps', 'walls') - 0.1         # the left wall is lined with stairs, floor by floor
    LK = 0.14
    walk0, walk1 = T('steps', 'all') - 0.1, T('steps', 'wherever') + 0.2
    W7 = 7

    def floor_dug(k):
        return dig0 + DK * k

    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = 1 - ramp(t, LOOP, 0.3, ease.in_)
        back = ramp(t, LOOP, 0.35, ease.out)           # the old well returns for the loop
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 55
            hs = 1 + 0.45 * win(t, T('heat', 'top') - 0.2, T('cool', 'go'), 0.6, 0.8)
            sky_['sun'].scale = (hs, hs, hs)
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.4 + i * 0.15)
        hot = win(t, T('heat', 'up') - 0.2, T('cool', 'go') + 0.2, 0.6, 0.8)
        sky(mix_hex('#8ed0f4', '#f7c27c', hot), mix_hex('#e6f6fc', '#fff0c9', hot))
        tint('#ffd2a0', hot * 0.22)

        # ---------- the old well: fills, frame, water
        for k, f in enumerate(fills):
            td = floor_dug(k)
            s = 1 - ramp(t, td, 0.32, ease.in_)
            if t > LOOP:
                s = back
            if s > 0.01:
                f.scale = (s, 1, s)
                show(f, True)
            else:
                show(f, False)
        wk = 1 - ramp(t, T('steps', 'dig') - 0.1, 0.35, ease.in_)
        if t > LOOP:
            wk = pop(t, LOOP, 0.4)
        scale(well, wk) if wk > 0.01 else scale(well, 0)

        # water table
        yw = YW0
        yw = lerp(yw, YW1, ramp(t, T('drop', 'sinks') - 0.1, T('drop', 'deeper', 1) - T('drop', 'sinks') - 0.2))
        yw = lerp(yw, YW2, ramp(t, T('drop', 'deeper', 1) - 0.1, 1.0))
        if t > LOOP:
            yw = lerp(YW2, YW0, back)
        pool = t > floor_dug(NF) + 0.2 and t < LOOP + 0.15
        wide = ramp(t, floor_dug(NF), 0.4) if t < LOOP else 1 - back
        hx = lerp(SX - 0.02, WB - 0.02, wide)
        dd = lerp(SZ + 0.02, WB + 0.02, wide)
        water.scale = (hx, yw + 22.55, dd)
        show(bands['A'], not pool)
        show(bands['lineA'], not pool)
        show(bands['B'], pool)
        show(bands['lineB'], pool)
        # move the band's vertices (not the object's scale) and keep its UVs pinned to the world, so the soil
        # texture stays put while the water table sinks (a scaled object drags its texture along: it swims)
        if bandA_y[0] != yw:
            bandA_y[0] = yw
            me_a = bands['A'].data
            k_ = (yw + 60) / 60
            for v, (x0, y0, z0) in zip(me_a.vertices, bandA_co):
                v.co = (x0, y0 * k_, z0)
            uvl = me_a.uv_layers[0].data
            for li, lp in enumerate(me_a.loops):
                co = me_a.vertices[lp.vertex_index].co
                uvl[li].uv = (co.x / 8, (co.y - 60.0) / 8)
            me_a.update()
        bands['lineA'].location[1] = yw

        # ---------- the pit: dirt when dug, stone once lined
        me = pit.data
        temp = win(t, T('cool', 'deep') - 0.2, T('t_cool') + (T('payoff') - T('t_cool')) + 1.0, 1.2, 0.6)
        for k in range(NF + 1):
            lined = t > line0 + LK * min(k, NF - 1) + 0.1
            want = stoneMs[k] if lined else dirtM
            if me.materials[k] != want:
                me.materials[k] = want
            tk = clamp01(temp * 1.6 - 0.05 * k) if temp > 0 else 0
            set_color(stoneMs[k], mix_hex(C['stone'], mix_hex(C['hot'], C['cool'], k / NF), 0.6 * tk))

        # ---------- flights: the left staircase, then the right one with the zigzag
        for k in range(NF):
            a = pop(t, line0 + LK * k, 0.3) * live
            scale(flL[k], 1, a, 1) if a > 0.01 else scale(flL[k], 0)
            b = pop(t, T('zigzag', 'three') - 0.15 + 0.05 * k, 0.3) * live
            scale(flR[k], 1, b, 1) if b > 0.01 else scale(flR[k], 0)
            z_ = ramp(t, T('zigzag', 'thousands') - 0.1 + 0.11 * k, 0.4, ease.out) * live
            scale(zig[k], z_, 1, 1) if z_ > 0.01 else scale(zig[k], 0)

        # ---------- digging: the man digs at the rim, dirt flies onto a pile
        dk = win(t, T('steps', 'dig') - 0.2, line0 + 0.6, 0.2, 0.3)
        pk = ramp(t, dig0, floor_dug(NF) - dig0 + 0.3, ease.out) * (1 - ramp(t, T('crowd') - 0.3, 0.3))
        if pk > 0.01:
            pile.scale = (0.6 + 1.4 * pk, 0.3 + 1.2 * pk, 0.6 + 1.0 * pk)
            show(pile, True)
        else:
            show(pile, False)
        for i, c in enumerate(clods):
            u = ((t - dig0) / 0.55 + i / len(clods)) % 1.0
            on = dig0 < t < floor_dug(NF) + 0.3
            if on:
                c.location = (lerp(-5.0 + 1.5 * i, -18.0, u), 1.0 + 7.0 * math.sin(u * math.pi), CUT - 1.5 - 1.5 * u)
                scale(c, 1)
            else:
                scale(c, 0)

        # ---------- m0: at the well, digging, on top in the heat, at the bottom in the cool
        if t < T('steps', 'dig') - 0.2 or t > LOOP:
            k_ = 1.0 if t < LOOP else pop(t, LOOP + 0.05, 0.35)
            place(m0, 3.2, 0.0, CUT - 1.15, -1.1, FS * k_)
            m0.pose('idle', t)
        elif dk > 0.01:
            place(m0, -15.6, 0.0, CUT - 1.4, 1.0, FS * dk)
            m0.pose('dig', t)
        elif T('heat') - 0.2 < t < T('cool', 'go') + 0.2:
            k_ = pop_win(t, T('heat') - 0.2, T('cool', 'go'), 0.35)
            place(m0, 15.2, 0.0, CUT - 1.6, -0.35, FS * k_)
            m0.pose('idle', t)
        elif T('cool', 'bottom') - 0.3 < t < T('payoff', 'thirty'):
            k_ = pop_win(t, T('cool', 'bottom') - 0.3, T('payoff', 'thirty') - 0.3, 0.35)
            place(m0, 1.0, Y[NF] + 0.02, ZB[NF] - 0.45, -0.2, FS * k_)
            m0.pose('cheer' if t > T('cool', 'cooler') else 'idle', t)
        else:
            scale(m0.root, 0)

        # ---------- m1: walks down the new staircase to the water
        if walk0 - 0.3 < t < T('crowd') + 0.3:
            s_ = clamp01((t - walk0) / (walk1 - walk0)) * (NST * (NF - W7) - 1)
            i_ = int(s_)
            f_ = s_ - i_
            k_ = W7 + i_ // NST
            j_ = i_ % NST
            x0, y0 = tread(k_, j_, -1)
            drop = HH * clamp01((f_ - 0.55) / 0.45) ** 2 if i_ < NST * (NF - W7) - 1 else 0
            x = x0 + RR * f_
            y = y0 - drop + 0.02
            kk = pop_win(t, walk0 - 0.3, T('crowd') + 0.1, 0.3)
            walking = walk0 < t < walk1
            place(m1, x, y, CUT - 0.55, 1.25 if walking else 0.3, FS * kk)
            m1.pose('walk' if walking else 'idle', t)
        else:
            scale(m1.root, 0)

        # ---------- the crowd
        rk = pop_win(t, T('crowd', 'whole') - 0.1, T('zigzag', 'hundreds') + 0.2, 0.35) * live
        if rk > 0.5:              # cut, not squash: a squashed crowd collapses into a solid ink bar
            scale(rim, 1)
            rim.location = (0.08 * math.sin(t * 7.0), 0, 0)
        else:
            scale(rim, 0)
        for k, o in enumerate(crowd):
            ck = pop(t, T('zigzag', 'hundreds') - 0.1 + 0.05 * k, 0.3) * live
            if ck > 0.01:
                scale(o, 1, ck, 1)
                ph = t * 1.6 + k * 1.3
                o.location = (0.22 * math.sin(ph) * (1 if k % 2 else -1), Y[k + 1], 0)
            else:
                scale(o, 0)

        # ---------- heat: thermometer, haze; cool air at the bottom
        th = pop_win(t, T('heat', 'top') - 0.1, T('t_cool') + 1.6, 0.35) * live
        if th > 0.01:
            u = ramp(t, T('cool', 'deep') - 0.2, T('cool', 'bottom') - T('cool', 'deep') + 0.4)
            thermo.location = (lerp(17.6, 4.6, u), lerp(0.25, Y[NF] + 0.6, u), CUT + 0.9)
            scale(thermo, th)
            lvl = 0.25 + 0.7 * ramp(t, T('heat', 'forty') - 0.2, 0.8) - 0.45 * ramp(t, T('cool', 'cooler') - 0.3, 0.8)
            scale(tcol, 1, lvl * 2.8, 1)
            set_color(tcolM, mix_hex(C['red'], C['blue'], ramp(t, T('cool', 'cooler') - 0.3, 0.8)))
        else:
            scale(thermo, 0)
        hz = win(t, T('heat', 'top') - 0.1, T('cool', 'go') + 0.3, 0.4, 0.4)
        for i, o in enumerate(heat):
            if hz > 0.01:
                u = (t * 0.55 + i * 0.37) % 1.0
                o.location = (2.0 + 2.6 * i, 0.6 + 2.2 * u, CUT - 2.5 - (i % 3) * 1.5)
                k_ = hz * math.sin(u * math.pi)
                scale(o, k_) if k_ > 0.01 else scale(o, 0)
            else:
                scale(o, 0)
        ca = win(t, T('cool', 'water') - 0.1, T('t_cool') + 1.4, 0.4, 0.4)
        for i, o in enumerate(coolair):
            if ca > 0.01:
                o.location = (-1.9 + 0.35 * math.sin(t * 1.4 + i * 1.7), Y[NF] + 0.6 + 0.55 * i, CUT - 0.4 - 0.4 * (i % 2))
                scale(o, ca)
            else:
                scale(o, 0)

        # ---------- payoff gauge
        gk = ramp(t, T('payoff', 'thirteen') - 0.1, T('payoff', 'deep') - T('payoff', 'thirteen') + 0.2, ease.out) * \
            (1 - ramp(t, T('reframe') - 0.2, 0.3))
        scale(gauge, 1, gk, 1) if gk > 0.01 else scale(gauge, 0)

        # ---------- the palace flips up
        pk_ = pop(t, T('reframe', 'upside') - 0.15, 0.35) * live
        if pk_ > 0.01:
            scale(palace, pk_)
            fl = ramp(t, T('reframe', 'palace') - 0.3, 0.8)
            palace.rotation_euler = (math.pi * (1 - fl), 0, 0)
        else:
            scale(palace, 0)

    return update, rig
