# Episode 014 — The Ants Who Farm (leafcutter ants). Blender build.
# The rainforest floor sliced open toward the camera: leaf litter everywhere, a trail of toy-like leafcutter ants
# carrying leaf pieces into a hole, and under the earth mound the nest in section: fungus-garden chambers, the
# chimney channels (warm stale air out of the top, fresh air in at the sides) and, deep down and off to the right,
# the separate dump room where the trash ants take the old fungus. Pure function of time.
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
# Depth order on the cut face: layers +0.01, mound section +0.012, layer lines +0.02, roots +0.03, pebbles +0.04/+0.05,
# tunnels +0.04/+0.05, chambers +0.06/+0.07, chamber details +0.08/+0.09, air chevrons +0.12.
# 3D things on the face stand in front of it: small ants at CUT + 0.3, hero ants at CUT + 0.45, fungus at CUT + 0.5.
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit  # noqa: E402
from kit import *      # noqa: E402,F401,F403
from base import CUT, TEX, cam  # noqa: E402
from timeline import clamp01, lerp, ease, ramp, pop, win, pop_win, CameraRig  # noqa: E402

INK = '#241a13'
C = dict(
    floor='#a8825a', trail='#c49c6c', soil='#b9845a', humus='#7d5638', deep='#c99a6a', line='#8f6244',
    mound='#d49c62', moundCut='#dcaa74', moundDark='#5a3a24',
    tunnel='#5e3d27', room='#6d4830', roomFloor='#553722', stale='#5b5d4c',
    fungus='#f7f2e4', fungus2='#ebe3cc', mush='#6c9a3a', leafBit='#8cc84f',
    ant='#cf5a32', antDark='#9c3f22', antLeg='#8e3a20', trashAnt='#8f84b6', trashAntDark='#5f5686',
    leaf='#7cc04f', leaf2='#9ccf55', leafDead='#d2a64a', leafBrown='#b7773e', rib='#4f8a32',
    warm='#ff8a3d', cool='#4fb3f0',
    trash='#9a8a68', trash2='#76674e', rubbish='#5d5245', germ='#9ad44f', germ2='#6fae3a',
    trunk='#8d6648', trunk2='#7a573c', canopy='#4f9a4a', canopy2='#64b257', fern='#6dbb5a', fern2='#86c868',
    eyeW='#ffffff', pupil='#2a211c',
)

# ---------------------------------------------------------------- layout (on the cut face)
MR, MRZ, MH = 8.5, 6.0, 3.6          # the mound: half width, depth behind the cut, height
ZT = CUT - 1.0                       # the ant trail on the forest floor
HOLE = -10.6                         # x of the nest entrance on the trail
CH = dict(                           # chambers: cx, cy, rx, ry
    G1=(-3.0, -5.2, 2.3, 1.2),
    G2=(3.0, -8.8, 2.3, 1.2),
    G3=(-2.2, -12.6, 2.3, 1.2),
    E1=(-7.4, -9.4, 1.5, 0.85),
    E2=(-6.2, -17.2, 1.4, 0.8),
    D=(5.0, -19.5, 2.7, 1.4),
)
GARDENS = ('G1', 'G2', 'G3', 'E1')
TUNNELS = [                          # ant tunnels (always there): polylines, width
    ([(HOLE, -0.55), (-8.6, -2.2), (-4.8, -4.8)], 0.95),
    ([(-0.9, -5.6), (1.0, -8.4)], 0.85),
    ([(1.0, -9.5), (-0.5, -12.2)], 0.85),
    ([(-5.0, -5.8), (-6.8, -8.8)], 0.8),
    ([(-4.2, -13.2), (-5.7, -16.6)], 0.8),
    ([(-0.2, -13.0), (2.2, -15.0), (3.0, -17.6), (3.6, -18.9)], 1.0),
]
ENT = TUNNELS[0][0]
DUMP = [(-1.0, -13.4), (-0.2, -13.1), (2.2, -15.0), (3.0, -17.6), (3.6, -19.0), (4.3, -20.2)]
CHANNELS = [                         # air channels, built with the chimneys
    [(0.0, 3.25), (0.0, -2.8)], [(0.0, -2.8), (-1.4, -4.2)], [(0.0, -2.8), (2.2, -7.7)],
    [(-5.8, 1.6), (-4.2, -4.0)], [(5.8, 1.6), (4.3, -7.8)],
]
WARM = [(-1.4, -4.3), (0.0, -2.8), (0.0, 3.2), (0.0, 7.6)]
COOL_L = [(-7.6, 4.4), (-5.8, 1.6), (-4.2, -4.0)]
COOL_R = [(7.6, 4.4), (5.8, 1.6), (4.3, -7.8)]


def mound_y(x):
    u = (x / MR) ** 2
    return MH * (1 - u) - 0.12 * u


def mound3(x, z):
    v2 = (x / MR) ** 2 + ((CUT - z) / MRZ) ** 2
    return MH * (1 - v2) - 0.12 * v2


def floor_y(name):
    cx, cy, rx, ry = CH[name]
    return cy - 0.8 * ry


def chamber_pts(cx, cy, rx, ry, n=28, grow=0.0):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        s = math.sin(a)
        y = (ry + grow) * s if s > 0 else (0.8 * ry + grow) * s
        x = (rx + grow) * math.cos(a) * (1 - 0.06 * max(0.0, -s))
        pts.append((cx + x, cy + y))
    return pts


def path_len(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def path_at(pts, u):
    """Point and direction at fraction u (0..1) along a polyline."""
    L = path_len(pts)
    d = clamp01(u) * L
    for a, b in zip(pts, pts[1:]):
        s = math.dist(a, b)
        if d <= s or b is pts[-1]:
            k = d / s if s else 0
            return (lerp(a[0], b[0], k), lerp(a[1], b[1], k)), ((b[0] - a[0]) / s, (b[1] - a[1]) / s)
        d -= s
    return pts[-1], (1, 0)


def seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy or 1
    k = clamp01(((p[0] - ax) * dx + (p[1] - ay) * dy) / L2)
    return math.hypot(p[0] - ax - k * dx, p[1] - ay - k * dy)


def near_nest(x, y, pad=0.6):
    for pts, w in TUNNELS:
        for a, b in zip(pts, pts[1:]):
            if seg_dist((x, y), a, b) < w / 2 + pad:
                return True
    for pts in CHANNELS:
        for a, b in zip(pts, pts[1:]):
            if seg_dist((x, y), a, b) < 0.3 + pad:
                return True
    for cx, cy, rx, ry in CH.values():
        if ((x - cx) / (rx + pad)) ** 2 + ((y - cy) / (ry + pad)) ** 2 < 1:
            return True
    return False


# ---------------------------------------------------------------- drawing helpers
def band(mb, pts, w, z, col, ink=0.07):
    """A tunnel: an ink band with a fill band on top (round joints and ends)."""
    for ww, c, zz in ((w + 2 * ink, INK, z), (w, col, z + 0.01)):
        for a, b in zip(pts, pts[1:]):
            mb.stroke([a, b], ww, zz, c, steps=2, round_ends=True)


def chamber(mb, name, z, col, floor_col):
    cx, cy, rx, ry = CH[name]
    mb.face([(x, y, z) for x, y in chamber_pts(cx, cy, rx, ry, grow=0.08)], INK)
    mb.face([(x, y, z + 0.01) for x, y in chamber_pts(cx, cy, rx, ry)], col)
    fy = floor_y(name)
    mb.face([(cx - rx * 0.8, fy - 0.02, z + 0.02), (cx + rx * 0.8, fy - 0.02, z + 0.02),
             (cx + rx * 0.72, fy + 0.14, z + 0.02), (cx - rx * 0.72, fy + 0.14, z + 0.02)], floor_col)


def sb_ball(sb, x, y, z, r, mat, sx=1.0, sy=1.0, sz=1.0, seg=12, **kw):
    tb = bmesh.new()
    bmesh.ops.create_uvsphere(tb, u_segments=seg, v_segments=max(4, seg // 2), radius=r)
    sb.take(tb, mat, M=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((sx, sy, sz, 1)), **kw)


def sb_cone(sb, base, tip, r, mat, seg=8, **kw):
    b, t = Vector(base), Vector(tip)
    d = t - b
    tb = bmesh.new()
    bmesh.ops.create_cone(tb, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=0.0005, depth=d.length)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    sb.take(tb, mat, M=Matrix.Translation((b + t) / 2) @ q.to_matrix().to_4x4(), smooth=False, **kw)


def leaf_outline(L, W, n=10):
    """A pointed leaf along +x from the origin (base) to (L, 0)."""
    top = [(L * i / n, W / 2 * math.sin(math.pi * i / n) ** 0.8 * (1 - 0.25 * i / n)) for i in range(n + 1)]
    return top + [(x, -y) for x, y in reversed(top[1:-1])]


def half_dome(mat, seg=36, rings=12, name='mound'):
    """The mound behind the cut plane: an elliptic dome sliced through its middle, apex closed."""
    bm = bmesh.new()
    lay = bm.loops.layers.uv.new('UVMap')
    apex = bm.verts.new((0.0, mound3(0.0, CUT), CUT))
    R = []
    for j in range(1, rings + 1):
        v = j / rings
        row = []
        for i in range(seg + 1):
            a = math.pi * i / seg
            x, z = MR * v * math.cos(a), CUT - MRZ * v * math.sin(a)
            row.append(bm.verts.new((x, mound3(x, z), z)))
        R.append(row)
    uvf = lambda co: (co.x / 6, co.z / 6)
    faces = []
    for i in range(seg):
        faces.append(bm.faces.new((apex, R[0][i + 1], R[0][i])))
    for a, b in zip(R, R[1:]):
        for i in range(seg):
            faces.append(bm.faces.new((a[i], a[i + 1], b[i + 1], b[i])))
    for f in faces:
        f.smooth = True
        for loop in f.loops:
            loop[lay].uv = uvf(loop.vert.co)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return kit._obj(name, me, mat)


# ---------------------------------------------------------------- stage: forest floor, soil face, nest
def build_stage():
    import backdrop as bd
    out = {}
    fM = toon(C['floor'], tex=TEX('soil'), name='floor')
    xs = breaks((-400, -80, 10), (-80, 120, 1.0), (120, 400, 10))
    out['ground'] = sheet(xs, breaks((-40, CUT, 1.0)), lambda x, z: (x, 0.0, z), fM, uv=lambda x, z: (x / 7, z / 7))
    out['far'] = sheet(xs, breaks((-300, -38, 6.0)), lambda x, z: (x, 0.05, z), fM, uv=lambda x, z: (x / 7, z / 7), line=False)
    YB = -60.0
    faceM = toon(C['soil'], tex=TEX('soil'), flat=True, name='soilFace')
    out['face'] = sheet(xs, breaks((0, 1, 0.05)), lambda x, v: (x, YB * (1 - v), CUT), faceM, uv=lambda x, v: (x / 8, YB * (1 - v) / 8))
    before = set(bpy.data.objects)
    mb = bd.MB(uv=lambda x, y, z: (x / 8, y / 8))
    humM = toon(C['humus'], tex=TEX('soil'), flat=True, name='humus')
    deepM = toon(C['deep'], tex=TEX('soil'), flat=True, name='deepSoil')
    mcM = toon(C['moundCut'], tex=TEX('soil'), flat=True, name='moundCut')
    L1 = lambda x: -0.9 + 0.12 * math.sin(x * 0.37) + 0.06 * math.sin(x * 1.1 + 1)
    L2 = lambda x: -27.0 + 0.35 * math.sin(x * 0.19 + 2)
    xf = breaks((-200, 200, 0.5))
    for a, b in zip(xf, xf[1:]):
        mb.face([(a, L1(a), CUT + 0.01), (b, L1(b), CUT + 0.01), (b, 0.0, CUT + 0.01), (a, 0.0, CUT + 0.01)], humM)
        mb.face([(a, YB, CUT + 0.01), (b, YB, CUT + 0.01), (b, L2(b), CUT + 0.01), (a, L2(a), CUT + 0.01)], deepM)
    xm = breaks((-MR + 0.02, MR - 0.02, 0.25))
    for a, b in zip(xm, xm[1:]):
        mb.face([(a, 0.0, CUT + 0.012), (b, 0.0, CUT + 0.012), (b, mound_y(b), CUT + 0.012), (a, mound_y(a), CUT + 0.012)], mcM)
    mb.obj('layers')
    out['moundCutM'] = mcM
    # layer lines, the mound's section edge, roots
    mb = bd.MB()
    for f in (L1, L2):
        pts = [(x, f(x)) for x in xf]
        for i in range(0, len(pts) - 1, 40):
            mb.stroke(pts[i:i + 41], 0.07, CUT + 0.02, C['line'], steps=160, round_ends=False)
    mb.stroke([(x, mound_y(x) - 0.02) for x in xm], 0.07, CUT + 0.02, '#9a6a40', steps=120, round_ends=False)
    r = random.Random(14)
    for k in range(26):
        x0 = r.choice((-1, 1)) * (9.5 + 30 * r.random())
        if k < 6:
            x0 = -12.0 - 1.1 * k - 0.4 * r.random()
        pts = [(x0, -0.3)]
        x, y = x0, -0.3
        for s in range(5):
            x += (r.random() - 0.5) * 1.2
            y -= 0.6 + 0.6 * r.random()
            if near_nest(x, y, 0.5):
                break
            pts.append((x, y))
        if len(pts) > 2:
            mb.stroke(pts, 0.16, CUT + 0.03, '#8a5a34', taper=0.8, steps=20)
    mb.obj('lines_roots')
    # pebbles, kept off the nest
    mb = bd.MB()
    for i in range(520):
        x, y = -90 + 180 * r.random(), -58 + 57 * r.random()
        if near_nest(x, y, 0.9) or -1.3 < y:
            continue
        rad = 0.1 + 0.18 * r.random()
        sd = r.randrange(999)
        mb.oval(x, y, CUT + 0.04, rad + 0.05, rad * 0.7 + 0.05, INK, seed=sd, wob=0.06)
        mb.oval(x, y, CUT + 0.05, rad, rad * 0.7, r.choice(('#efe0c8', '#e2cfb2', '#d6bf9e')), seed=sd, wob=0.06)
    mb.obj('pebbles')
    bd._stash([o for o in bpy.data.objects if o not in before])
    out.update(build_litter())
    return out


def build_litter():
    """The forest floor's leaf litter: flat leaves on a jittered grid in four height levels (neighbours never share
    a level, so no two overlapping leaves are coplanar). The ant trail is swept clean."""
    import backdrop as bd
    before = set(bpy.data.objects)
    r = random.Random(3)
    mb = bd.MB()
    cols = (C['leaf'], C['leaf2'], C['leafDead'], C['leafBrown'], '#8fbf5a', '#b8b04a', C['leaf'])
    cell = 1.25
    for i in range(-36, 30):
        for j in range(0, 27):
            x = i * cell + (r.random() - 0.5) * 0.5
            z = CUT - 0.35 - j * cell + (r.random() - 0.5) * 0.4
            L = 0.9 + 0.7 * r.random()
            if z + L / 2 > CUT - 0.1:
                continue
            if x < HOLE + 0.6 and abs(z - ZT) < 0.6 + L / 2:
                continue                                   # the trail
            if (x / (MR + 0.6)) ** 2 + ((CUT - z) / (MRZ + 0.6)) ** 2 < 1:
                continue                                   # under the mound
            if abs(x - HOLE) < 1.6 and abs(z - ZT) < 1.6:
                continue
            lvl = (i % 2) * 2 + (j % 2)
            y0 = 0.02 + 0.03 * lvl
            a = r.random() * math.tau
            ca, sa = math.cos(a), math.sin(a)
            pts = [(px - L / 2, py) for px, py in leaf_outline(L, L * (0.36 + 0.12 * r.random()))]
            P = lambda px, py, e=0.0: (x + (px * ca - py * sa) * (1 + e), z + (px * sa + py * ca) * (1 + e))
            mb.face([(u, y0, v) for u, v in (P(px, py, 0.09) for px, py in pts)][::-1], INK)
            mb.face([(u, y0 + 0.01, v) for u, v in (P(px, py) for px, py in pts)][::-1], r.choice(cols))
            (u0, v0), (u1, v1) = P(-L / 2 + 0.05, 0), P(L / 2 - 0.1, 0)
            nx, nz = -(v1 - v0), (u1 - u0)
            d = math.hypot(nx, nz) or 1
            nx, nz = nx / d * 0.025, nz / d * 0.025
            mb.face([(u0 - nx, y0 + 0.02, v0 - nz), (u1 - nx, y0 + 0.02, v1 - nz), (u1 + nx, y0 + 0.02, v1 + nz), (u0 + nx, y0 + 0.02, v0 + nz)][::-1], '#6b5a2e')
    # the trail: a paler band of swept soil
    mb.face([(-60, 0.012, ZT + 0.5), (HOLE, 0.012, ZT + 0.5), (HOLE, 0.012, ZT - 0.5), (-60, 0.012, ZT - 0.5)], C['trail'])
    o = mb.obj('litter')
    bd._stash([o for o in bpy.data.objects if o not in before])
    return {}


def build_nest():
    import backdrop as bd
    P = {}
    tunM = toon(C['tunnel'], tex=TEX('soil'), flat=True, name='tunnel')
    roomM = toon(C['room'], tex=TEX('soil'), flat=True, name='room')
    dumpM = toon(C['room'], tex=TEX('soil'), flat=True, name='dumpRoom')
    P['roomM'], P['tunM'], P['dumpM'] = roomM, tunM, dumpM
    mb = bd.MB(uv=lambda x, y, z: (x / 5, y / 5))
    for pts, w in TUNNELS:
        band(mb, pts, w, CUT + 0.04, tunM)
    for name in CH:
        chamber(mb, name, CUT + 0.06, dumpM if name == 'D' else roomM, C['roomFloor'])
    P['nest'] = mb.obj('nest')
    # the 3D mound behind the cut, with a few small holes
    mM = toon(C['mound'], tex=TEX('soil'), name='mound')
    P['moundM'] = mM
    P['mound'] = half_dome(mM)
    hM = toon(C['moundDark'], name='moundHole')
    for x, z in ((-3.2, CUT - 3.0), (2.8, CUT - 3.6), (-5.6, CUT - 3.2), (4.6, CUT - 1.8)):
        at(ball(0.32, hM, sy=0.35, sz=0.8, seg=14), x, mound3(x, z) - 0.02, z)
    # the entrance on the trail: a rim of dug soil round a dark hole
    sb = bd.SB(t=0.05)
    sb.bun(0.95, 0.24, 0.8, toon(C['mound'], name='rim'), at=(HOLE, -0.06, ZT))
    sb_ball(sb, HOLE, 0.215, ZT, 0.42, toon('#3a2618', name='holeDark'), sy=0.16, sz=0.75, seg=16, t=0.0)
    P['hole'] = sb.obj('entrance')
    return P


def build_chimneys(tunM):
    """Turrets on the mound and the air channels drawn on the section (both pop on 'chimneys')."""
    import backdrop as bd
    P = {}
    tM = toon(C['mound'], tex=TEX('soil'), name='turret')
    dM = toon('#3a2618', flat=True, name='turretHole')
    P['turrets'] = []
    for x, z, h, rb in ((0.0, CUT - 1.6, 2.8, 1.5), (-5.8, CUT - 1.3, 1.5, 1.0), (5.8, CUT - 1.3, 1.5, 1.0)):
        y = mound3(x, z) - 0.15
        sb = bd.SB(t=0.06)
        rt = rb * 0.48
        prof = [(rb, 0.0), (rb * 0.85, h * 0.25), (rt * 1.15, h * 0.8), (rt * 1.25, h), (rt * 0.8, h + 0.02), (0.0, h + 0.02)]
        sb.lathe(prof, tM, seg=20)
        mb = bd.MB()
        mb.face([(rt * 0.85 * math.cos(a), h + 0.035, -rt * 0.85 * math.sin(a)) for a in (2 * math.pi * i / 16 for i in range(16))], dM)
        g = group(sb.obj('turret'), mb.obj('turretTop'), name='turret')
        g.location = (x, y, z)
        g['y0'] = y
        P['turrets'].append(g)
    # channels on the face (narrow tunnels), one object that grows down from the top
    mb = bd.MB(uv=lambda x, y, z: (x / 5, y / 5))
    for pts in CHANNELS:
        band(mb, pts, 0.55, CUT + 0.04, tunM, ink=0.06)
    o = mb.obj('channels')
    o.data.transform(Matrix.Translation((0, -3.6, 0)))
    o.location = (0, 3.6, 0)
    P['channels'] = o
    # air chevrons
    P['warm'], P['cool'] = [], []
    for kind, col, n in (('warm', C['warm'], 7), ('cool', C['cool'], 10)):
        for i in range(n):
            mb = bd.MB()
            v = [(-0.28, -0.36), (0.16, 0.0), (-0.28, 0.36)]
            mb.stroke(v, 0.32, 0.0, INK, steps=8)
            mb.stroke(v, 0.18, 0.01, col, steps=8)
            P[kind].append(mb.obj(f'{kind}{i}'))
    return P


# ---------------------------------------------------------------- the forest behind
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
    xs = breaks((-700, 700, 2.0))
    d1, d2 = bd.waves(141, 14, n=5), bd.waves(142, 9, n=5)
    bumps = lambda x, s, w: abs(math.sin(x / w + s)) ** 0.6
    hang(bd.curtain('jungle_far', xs, lambda x: 16.0 + 4.0 * d1(x) + 3.0 * bumps(x, 0.3, 7.0), -230, toon('#8cc49a', flat=True), toon('#4f7f5e', flat=True), 0.35))
    hang(bd.curtain('jungle_near', xs, lambda x: 9.0 + 3.0 * d2(x) + 2.6 * bumps(x, 1.1, 4.0), -140, toon('#6fae6c', flat=True), toon('#3f6f45', flat=True), 0.3))
    sky = dict(sun=None, clouds=bd._clouds()[:3])
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky


def build_trees():
    """Big rainforest trunks with buttress roots, ferns and bushes, all one inked mesh (no Freestyle)."""
    import backdrop as bd
    before = set(bpy.data.objects)
    r = random.Random(7)
    sb = bd.SB(t=0.08)
    trM, tr2M = toon(C['trunk'], tex=TEX('sticks'), name='trunk'), toon(C['trunk2'], name='buttress')
    cM, c2M = toon(C['canopy'], name='canopy'), toon(C['canopy2'], name='canopy2')
    spots = [(-44, -20), (-30, -28), (-20, -14), (-8, -24), (6, -16), (17, -27), (28, -13), (40, -22), (-56, -12),
             (-36, -44), (-14, -40), (12, -46), (34, -40), (52, -32), (-64, -34), (64, -18)]
    for x, z in spots:
        z = CUT + z
        rad = 1.0 + 0.6 * r.random()
        H = 40.0
        prof = [(rad * 2.3, 0.0), (rad * 1.45, 0.7), (rad * 1.1, 2.0), (rad, 5.0), (rad * 0.9, H)]
        sb.lathe(prof, trM, seg=16, at=(x, -0.05, z), uv=(2.0, 0.12))
        for k in range(4):
            a = k * math.pi / 2 + r.random() * 0.6
            sb.box(rad * 2.6, 2.2, 0.35, tr2M, at=(x + math.cos(a) * rad * 1.2, 0.6, z - math.sin(a) * rad * 1.2), ry=a, rz=0.0)
        for k in range(3):
            sb.bun(5 + 3 * r.random(), 3.5, 5 + 3 * r.random(), r.choice((cM, c2M)), at=(x + (r.random() - 0.5) * 6, 21 + 6 * r.random() + 3 * k, z))
    fM, f2M = toon(C['fern'], name='fern'), toon(C['fern2'], name='fern2')
    for i in range(110):
        x = -70 + 140 * r.random()
        z = CUT - 14.0 - 24 * r.random()
        if abs(x) < MR + 3 and z > CUT - MRZ - 4:
            continue
        s = 1.0 + 1.6 * r.random()
        sb.bun(s * 1.3, s * 0.9, s, r.choice((fM, f2M)), at=(x, 0.0, z))
    sb.obj('trees')
    bd._stash([o for o in bpy.data.objects if o not in before])


# ---------------------------------------------------------------- ants
class Ant:
    """A toy leafcutter ant: big head with googly eyes, antennae, mandibles, six legs in two tripods (shape rig).
    Faces +x, origin on the ground under the thorax, about 1.1 long. A leaf piece can be held up in its jaws."""
    NECK = (0.16, 0.44)

    def __init__(self, col=C['ant'], dark=C['antDark'], leg=C['antLeg'], leaf=True, name='ant'):
        bM, dM, lM = toon(col), toon(dark), toon(leg)
        eM, pM = toon(C['eyeW']), toon(C['pupil'], flat=True)
        torso = join(at(ball(0.25, bM, sx=1.3, sy=0.95, seg=16), -0.5, 0.38, 0),
                     at(ball(0.075, dM, seg=10), -0.2, 0.35, 0),
                     at(ball(0.13, bM, sx=1.55, sy=1.05, seg=14), -0.02, 0.38, 0),
                     at(cone(0.05, 0.16, dM, seg=8), 0.02, 0.53, 0.0, rot=(0, 0, 0.4)), name=f'{name}_torso')
        hc = Vector((0.36, 0.52, 0.0))
        parts = [at(ball(0.28, bM, sx=1.0, sy=0.95, sz=1.05, seg=18), *hc)]
        for s in (1, -1):
            parts.append(at(cone(0.06, 0.22, dM, seg=8), 0.63, 0.38, 0.09 * s, rot=(0, 0, -1.85)))
            parts.append(tube([(0.42, 0.76, 0.1 * s), (0.46, 1.0, 0.2 * s), (0.74, 1.08, 0.3 * s)], 0.025, dM, steps=10, seg=6))
            parts.append(at(ball(0.045, dM, seg=8), 0.75, 1.08, 0.3 * s))
            d = Vector((0.55, 0.4, 0.73 * s)).normalized()
            parts.append(at(ball(0.115, eM, sz=0.75, seg=14), *(hc + d * 0.23)))
            parts.append(at(ball(0.055, pM, seg=10), *(hc + d * 0.33 + Vector((0.02, -0.01, 0)))))
        head = join(*parts, name=f'{name}_head')
        legs = []
        for k, (hx, dx) in enumerate(((0.08, 0.32), (-0.02, 0.02), (-0.12, -0.32))):
            for s in (1, -1):
                pts = [(hx, 0.3, 0.07 * s), (hx + dx * 0.5, 0.44, 0.3 * s), (hx + dx, 0.03, 0.44 * s)]
                legs.append((k, s, tube(pts, 0.035, lM, steps=12, seg=6)))
        tA = join(*[o for k, s, o in legs if (k % 2 == 0) == (s == 1)], name=f'{name}_tA')
        tB = join(*[o for k, s, o in legs if (k % 2 == 0) != (s == 1)], name=f'{name}_tB')
        self.root = group(name=name)
        self.body = group(name=f'{name}_body')
        self.body.parent = self.root
        torso.parent = self.body
        self.hp = group(name=f'{name}_neck')
        self.hp.parent = self.body
        self.hp.location = (*self.NECK, 0)
        head.parent = self.hp
        head.location = (-self.NECK[0], -self.NECK[1], 0)
        tA.parent = self.root
        tB.parent = self.root
        self.tA, self.tB = tA, tB
        self.leaf = None
        if leaf:
            pts = []
            for i in range(15):
                a = math.pi * i / 14
                pts.append((0.6 * math.cos(a), 0.62 * math.sin(a) * (1 + 0.15 * math.sin(3 * a))))
            c, s_ = math.cos(0.45), math.sin(0.45)
            pts = [(x * c - y * s_, x * s_ + y * c) for x, y in pts]
            lf = slab(pts, toon(C['leaf2'], name=f'{name}_leaf'), 0.0)
            lf.parent = self.hp
            lf.location = (0.7 - self.NECK[0], 0.42 - self.NECK[1], 0.0)
            self.leaf = lf

    def place(self, x, y, z, yaw, s):
        self.root.location = (x, y, z)
        self.root.rotation_euler = (0, yaw, 0)
        scale(self.root, s)

    def pose(self, mode, t, carry=0.0):
        self.tA.location = self.tB.location = (0, 0, 0)
        self.body.location = (0, 0, 0)
        self.body.rotation_euler = (0, 0, 0)
        hp = [0.0, 0.0, 0.0]
        if mode == 'walk':
            ph = t * 12.0
            a = 0.07 * math.sin(ph)
            self.tA.location = (a, 0.05 * max(0.0, math.cos(ph)), 0)
            self.tB.location = (-a, 0.05 * max(0.0, -math.cos(ph)), 0)
            self.body.location = (0, 0.015 * abs(math.sin(ph)), 0)
            hp[2] = 0.05 * math.sin(ph * 0.5)
        elif mode == 'idle':
            hp[1] = 0.22 * math.sin(t * 1.6)
            hp[2] = 0.07 * math.sin(t * 2.3)
        elif mode == 'bite':
            hp[2] = -0.42 * (0.5 + 0.5 * math.sin(t * 13.0))
        elif mode == 'shake':
            hp[1] = 0.5 * math.sin(t * 15.0)
            hp[2] = -0.1
        elif mode == 'chew':
            hp[2] = -0.25 - 0.2 * (0.5 + 0.5 * math.sin(t * 10.0))
        elif mode == 'eat':
            self.body.rotation_euler = (0, 0, -0.12)
            hp[2] = -0.35 - 0.22 * (0.5 + 0.5 * math.sin(t * 11.0))
        self.hp.rotation_euler = hp
        if self.leaf is not None:
            if carry > 0.01:
                scale(self.leaf, carry)
            else:
                scale(self.leaf, 0)


def small_ant_mesh(kind):
    """A small ant (about 1.1 long before scaling) with its ink as geometry; kind 'plain' | 'leaf' | 'trash'."""
    import backdrop as bd
    sb = bd.SB(t=0.05)
    col, dark = (C['trashAnt'], C['trashAntDark']) if kind.startswith('trash') else (C['ant'], C['antDark'])
    bM, dM = toon(col), toon(dark)
    sb_ball(sb, -0.5, 0.38, 0, 0.25, bM, sx=1.3, sy=0.95, seg=12)
    sb_ball(sb, -0.02, 0.38, 0, 0.13, bM, sx=1.55, sy=1.05, seg=10)
    sb_ball(sb, 0.36, 0.52, 0, 0.28, bM, seg=14)
    for s in (1, -1):
        d = Vector((0.55, 0.4, 0.73 * s)).normalized()
        sb_ball(sb, *(Vector((0.36, 0.52, 0)) + d * 0.23), 0.11, toon(C['eyeW'], name='sa_eye'), sz=0.75, seg=10, t=0.025)
        sb_ball(sb, *(Vector((0.38, 0.51, 0)) + d * 0.33), 0.055, toon(C['pupil'], flat=True, name='sa_pupil'), seg=8, t=0.0)
        sb.tube([(0.42, 0.76, 0.1 * s), (0.46, 1.0, 0.2 * s), (0.74, 1.08, 0.3 * s)], [0.03, 0.025], dM, seg=5, steps=8, t=0.02)
        for hx, dx in ((0.08, 0.32), (-0.02, 0.02), (-0.12, -0.32)):
            sb.tube([(hx, 0.3, 0.07 * s), (hx + dx * 0.5, 0.44, 0.3 * s), (hx + dx, 0.03, 0.42 * s)], [0.04, 0.035], dM, seg=5, steps=8, t=0.025)
    if kind == 'leaf':
        mb = bmesh.new()
        pts = []
        for i in range(13):
            a = math.pi * i / 12
            pts.append((0.55 * math.cos(a), 0.6 * math.sin(a)))
        c, s_ = math.cos(0.45), math.sin(0.45)
        pts = [(0.7 + x * c - y * s_, 0.42 + x * s_ + y * c) for x, y in pts]
        vs = [mb.verts.new((x, y, -0.03)) for x, y in pts] + [mb.verts.new((x, y, 0.03)) for x, y in reversed(pts)]
        n = len(pts)
        mb.faces.new(vs[:n])
        mb.faces.new(vs[n:])
        for i in range(n):
            j = (i + 1) % n
            mb.faces.new((vs[i], vs[j], vs[2 * n - 1 - j], vs[2 * n - 1 - i]))
        sb.take(mb, toon(C['leaf2'], name='sa_leaf'), smooth=False, t=0.04)
    if kind == 'trash':                                   # ('trash0': a trash ant with empty jaws)
        sb_ball(sb, 0.78, 0.62, 0, 0.26, toon(C['trash'], name='sa_trash'), sy=0.85, seg=10)
    o = sb.obj(f'smallAnt_{kind}', shadow=False)
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    return me


def new_small(data, name):
    o = bpy.data.objects.new(name, data)
    K.noline.objects.link(o)
    o.parent = K.root
    return o


def face_along(o, x, y, z, dx, dy, s, bob=0.0):
    """Stand a small ant on a tunnel path (side view), its feet toward the tunnel floor."""
    n = (dy, -dx)
    if n[1] > 0:
        n = (-n[0], -n[1])
    o.location = (x + n[0] * 0.2, y + n[1] * 0.2 + bob, z)
    if dx >= 0:
        o.rotation_euler = (0, 0, math.atan2(dy, dx))
    else:
        o.rotation_euler = (0, math.pi, math.atan2(-dy, -dx))
    scale(o, s)


def build_crowd():
    """'Millions of ants': small ants packed along every tunnel and chamber floor, as one mesh."""
    import backdrop as bd
    sb = bd.SB(t=0.035)
    bM = toon(C['ant'], name='crowdAnt')
    dM = toon(C['antDark'], name='crowdDark')
    r = random.Random(11)

    def ant(x, y, ang, s, flip):
        ca, sa = math.cos(ang), math.sin(ang)
        f = -1 if flip else 1
        for px, py, rad, sx in ((-0.5, 0.38, 0.25, 1.3), (-0.02, 0.38, 0.13, 1.5), (0.36, 0.52, 0.28, 1.0)):
            px *= f
            sb_ball(sb, x + (px * ca - py * sa) * s, y + (px * sa + py * ca) * s, CUT + 0.25, rad * s, bM, sx=sx, seg=8)
        for hx in (0.25, -0.2):
            hx *= f
            a = (x + (hx * ca - 0.3 * sa) * s, y + (hx * sa + 0.3 * ca) * s)
            b = (x + ((hx + 0.15 * f) * ca - 0.0 * sa) * s, y + ((hx + 0.15 * f) * sa) * s)
            sb.tube([(a[0], a[1], CUT + 0.3), (b[0], b[1], CUT + 0.36)], [0.05 * s], dM, seg=4, steps=2, t=0.02)
    for pts, w in TUNNELS[1:]:
        for a, b in zip(pts, pts[1:]):
            L = math.dist(a, b)
            dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            n = (dy, -dx) if dy <= 0 else (-dy, dx)
            k = 0.35
            while k < L - 0.3:
                flip = r.random() < 0.5
                ang = math.atan2(dy, dx) if not flip else math.atan2(dy, dx)
                ant(a[0] + dx * k + n[0] * 0.18, a[1] + dy * k + n[1] * 0.18, ang, 0.5, flip)
                k += 0.55 + 0.2 * r.random()
    for name in ('G2', 'G3', 'E1', 'E2'):
        cx, cy, rx, ry = CH[name]
        fy = floor_y(name)
        for side in (-1, 1):
            for k in range(2):
                ant(cx + side * (rx * 0.62 - 0.55 * k), fy + 0.05, 0.0, 0.5, side < 0)
    # on the mound and round the entrance (out in the open, small)
    for k in range(10):
        x = -7.0 + 14.0 * r.random()
        ant(x, mound_y(x) + 0.02, -0.6 * x / MR, 0.45, r.random() < 0.5)
    o = sb.obj('crowd', shadow=False)
    return o


# ---------------------------------------------------------------- nest contents
def build_gardens():
    import backdrop as bd
    P = {}
    fM, f2M = toon(C['fungus'], name='fungus'), toon(C['fungus2'], name='fungus2')
    r = random.Random(21)
    P['fungus'] = {}
    for name in GARDENS:
        cx, cy, rx, ry = CH[name]
        fy = floor_y(name)
        sb = bd.SB(t=0.05)
        W = rx * (0.66 if name != 'G3' else 0.42)
        H = ry * 1.35
        n = int(44 * W / 1.5)
        for i in range(n):
            u = r.random() * 2 - 1
            top = H * (1 - u * u) ** 0.5
            rad = 0.2 + 0.2 * r.random()
            y = r.random() ** 0.5 * top
            sb_ball(sb, u * W, max(rad * 0.6, y - rad * 0.4), CUT + 0.5 + (r.random() - 0.5) * 0.15, rad, r.choice((fM, fM, f2M)), sz=0.8, seg=10)
        for i in range(int(n * 0.5)):                     # little knobs on top (the food bodies)
            u = r.random() * 1.8 - 0.9
            h = H * (1 - u * u) ** 0.5 - 0.12
            sb_ball(sb, u * W, h + 0.05, CUT + 0.62, 0.08 + 0.05 * r.random(), fM, seg=8, t=0.03)
        o = sb.obj(f'fungus_{name}')
        o.location = (cx + (0.55 if name == 'G3' else 0.0) * -rx, fy + 0.1, 0)
        P['fungus'][name] = o
    # the leaf pieces brought home, and the green mush they are chewed into (in G1)
    cx, cy, rx, ry = CH['G1']
    fy = floor_y('G1')
    sb = bd.SB(t=0.05)
    lM = toon(C['leafBit'], name='leafBits')
    for i in range(14):
        sb_ball(sb, (r.random() - 0.5) * 2.2, 0.18 + 0.35 * r.random(), CUT + 0.4 + 0.2 * r.random(), 0.26, lM, sx=1.0, sy=0.35, sz=0.9, seg=8)
    P['bits'] = sb.obj('leafPile')
    P['bits'].location = (cx, fy + 0.05, 0)
    sb = bd.SB(t=0.05)
    mM = toon(C['mush'], name='mush')
    for i in range(16):
        u = r.random() * 2 - 1
        sb_ball(sb, u * 1.4, 0.15 + 0.35 * (1 - u * u) * r.random(), CUT + 0.42 + 0.15 * r.random(), 0.3, mM, sy=0.7, seg=10)
    P['mush'] = sb.obj('mush')
    P['mush'].location = (cx, fy + 0.05, 0)
    # stale air: grey squiggles in every chamber
    mb = bd.MB()
    for name in GARDENS:
        cx, cy, rx, ry = CH[name]
        for k in (-1, 0, 1):
            x0 = cx + k * rx * 0.5
            pts = [(x0 + 0.18 * math.sin(i * 1.6), cy + 0.1 + 0.22 * i) for i in range(5)]
            mb.stroke(pts, 0.16, 0.0, INK, steps=16)
            mb.stroke(pts, 0.08, 0.01, '#c9c9b4', steps=16)
    P['stink'] = mb.obj('stink')
    P['stink'].location = (0, 0, CUT + 0.6)
    return P


def build_trash():
    import backdrop as bd
    P = {}
    r = random.Random(31)
    tM, t2M, rM = toon(C['trash'], name='trash'), toon(C['trash2'], name='trash2'), toon(C['rubbish'], name='rubbish')
    cx, cy, rx, ry = CH['G3']
    fy = floor_y('G3')
    sb = bd.SB(t=0.05)
    for i in range(14):
        u = r.random() * 2 - 1
        sb_ball(sb, u * 0.9, 0.18 + 0.5 * (1 - u * u) * r.random(), CUT + 0.45 + 0.15 * r.random(), 0.26 + 0.1 * r.random(), r.choice((tM, t2M)), sy=0.8, seg=10)
    P['old'] = sb.obj('oldFungus')
    P['old'].location = (cx + rx * 0.45, fy + 0.04, 0)
    sb = bd.SB(t=0.04)
    for i in range(7):
        x = (r.random() - 0.5) * 2.0
        sb.box(0.22 + 0.15 * r.random(), 0.14, 0.2, rM, at=(x, 0.1, CUT + 0.75 + 0.1 * r.random()), rz=r.random(), ry=r.random())
    P['rubbish'] = sb.obj('rubbish')
    P['rubbish'].location = (cx + rx * 0.45, fy + 0.02, 0)
    # the dump pile (in D)
    cx, cy, rx, ry = CH['D']
    fy = floor_y('D')
    sb = bd.SB(t=0.05)
    for i in range(26):
        u = r.random() * 2 - 1
        sb_ball(sb, u * 1.9, 0.18 + 0.9 * (1 - u * u) * r.random(), CUT + 0.45 + 0.2 * r.random(), 0.28 + 0.12 * r.random(), r.choice((tM, t2M, rM)), sy=0.8, seg=10)
    P['pile'] = sb.obj('dumpPile')
    P['pile'].location = (cx + 0.4, fy + 0.02, 0)
    # germs: green spiky balls with eyes
    P['germs'] = []
    gM, g2M = toon(C['germ'], name='germ'), toon(C['germ2'], name='germ2')
    eM, pM = toon(C['eyeW'], name='germEye'), toon(C['pupil'], flat=True, name='germPupil')
    for i in range(5):
        sb = bd.SB(t=0.03)
        sb_ball(sb, 0, 0, 0, 0.2, gM, seg=12)
        for k in range(9):
            a = 2 * math.pi * k / 9 + 0.3
            d = Vector((math.cos(a), math.sin(a), 0.35 * math.sin(3 * a)))
            sb_cone(sb, d * 0.15, d * 0.33, 0.06, g2M, seg=6, t=0.02)
        for s in (-1, 1):
            sb_ball(sb, 0.08 * s, 0.05, 0.15, 0.065, eM, seg=8, t=0.015)
            sb_ball(sb, 0.08 * s, 0.04, 0.2, 0.032, pM, seg=6, t=0.0)
        P['germs'].append(sb.obj(f'germ{i}', shadow=False))
    # dug-out soil pellets flying up out of the entrance (payoff)
    P['pellets'] = []
    for i in range(5):
        sb = bd.SB(t=0.04)
        sb_ball(sb, 0, 0, 0, 0.3, toon(C['mound'], name='pellet'), seg=10)
        P['pellets'].append(sb.obj(f'pellet{i}', shadow=False))
    return P


def build_props():
    """The big hero leaf beside the trail, and the leaves that come fluttering down on 'leaves everywhere'."""
    P = {}
    lM = toon(C['leaf'], name='heroLeaf')
    pts = leaf_outline(1.9, 0.95, 14)
    hero = slab([(x - 0.95, y) for x, y in pts], lM, 0.0)
    hero.location = (-12.7, 0.2, CUT - 1.75)
    hero.rotation_euler = (-math.pi / 2, 2.6, 0.0)
    P['hero'] = hero
    P['fall'] = []
    cols = (C['leaf'], C['leaf2'], C['leafDead'], '#8fbf5a', C['leaf'], C['leafBrown'], C['leaf2'])
    spots = [(-16.2, CUT - 2.3), (-11.0, CUT - 2.8), (-15.0, CUT - 4.4), (-12.6, CUT - 4.6), (-17.6, CUT - 5.2),
             (-10.2, CUT - 4.6), (-14.0, CUT - 6.6)]
    for i, (x, z) in enumerate(spots):
        L = 1.4 + 0.3 * (i % 3)
        o = slab([(x_ - L / 2, y) for x_, y in leaf_outline(L, L * 0.48, 12)], toon(cols[i], name=f'fall{i}'), 0.0)
        o['x'], o['z'], o['y'] = x, z, 0.2 + 0.025 * i
        o['yaw'] = 0.9 * i + 0.4
        P['fall'].append(o)
    return P


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')

    rig = CameraRig()
    key = rig.key
    HOOK = cam(-13.3, 3.0, 6.2, 32)
    WIDE = cam(-0.4, -7.8, 22, 8)
    key(0, 0.01, HOOK)
    key(T('fungus', 'carry') - 0.25, 1.1, cam(-9.8, -0.6, 10, 22))
    key(T('fungus', 'chew') - 0.35, 1.2, cam(-3.0, -6.0, 6.8, 10))
    key(T('t_fungus') - 0.25, 1.3, WIDE)
    key(T('air', 'runs') - 0.3, 1.2, cam(-0.8, -6.4, 13, 10))
    key(T('chimney') - 0.1, 1.2, cam(0.0, 0.6, 15, 14))
    key(T('t_chimney') - 0.25, 1.3, cam(0.0, -3.6, 19, 9))
    key(T('trash', 'old') - 0.2, 1.2, cam(-1.7, -13.2, 8.2, 10))
    key(T('dump', 'trash') - 0.1, 1.4, cam(1.4, -14.6, 12.5, 10))
    key(T('t_dump') - 0.25, 1.3, WIDE)
    key(T('payoff', 'dig') - 0.3, 1.2, cam(-4.2, -0.4, 15, 14))
    key(T('reframe') - 0.15, 1.2, WIDE)
    key(LOOP - 0.2, 1.1, HOOK)

    stage = build_stage()
    sky_ = dict(sun=None, clouds=[])
    try:
        if os.environ.get('EP_BARE'):
            raise RuntimeError('bare mode')
        sky_ = build_far()
        build_trees()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print('[ep014] far scenery not used:', repr(e))
    N = build_nest()
    CHM = build_chimneys(N['tunM'])
    G = build_gardens()
    TR = build_trash()
    PR = build_props()
    crowd = build_crowd()
    heroes = [Ant(name=f'ant{i}', leaf=i < 4) for i in range(6)]
    sm = {k: small_ant_mesh(k) for k in ('plain', 'leaf', 'trash', 'trash0')}
    leaf_ants = [new_small(sm['leaf'], f'leafAnt{i}') for i in range(6)]
    walkers = [new_small(sm['plain'], f'walker{i}') for i in range(4)]
    trash_ants = [new_small(sm['trash'], f'trashAnt{i}') for i in range(4)]

    rr = random.Random(5)

    def trail_ant(a, i, t, x0, t0, speed=2.0):
        """Walk along the trail toward the hole and sink into it."""
        x = x0 + max(0.0, t - t0) * speed
        if x > HOLE + 0.25:
            scale(a.root, 0)
            return
        y = 0.03
        s = 1.0
        if x > HOLE - 0.55:
            k = (x - (HOLE - 0.55)) / 0.8
            y -= 0.7 * k
            s *= 1 - 0.6 * k
        a.place(x, y, ZT + 0.05 * math.sin(i * 2.1), 0.0, s)
        a.pose('walk' if t > t0 else 'idle', t + i * 0.3, carry=1.0)

    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = 1 - ramp(t, LOOP, 0.3, ease.in_)
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.4 + i * 0.15)
        sky('#9fd6c6', '#eef7df')

        # ---------- the forest floor: leaves come fluttering down on "leaves everywhere"
        for i, o in enumerate(PR['fall']):
            t0 = T('hook', 'leaves') - 0.15 + 0.12 * i
            u = clamp01((t - t0) / 0.8)
            if t < t0 or live < 0.02:
                scale(o, 0)
                continue
            e = ease.out(u)
            fl = (1 - u)
            o.location = (o['x'] + 0.5 * math.sin(u * 7 + i) * fl, lerp(o['y'] + 3.2, o['y'], e), o['z'])
            o.rotation_euler = (-math.pi / 2 + 0.5 * math.sin(u * 9 + i) * fl, o['yaw'] + 1.2 * fl, 0.35 * math.cos(u * 8 + i) * fl)
            scale(o, live)

        # ---------- the hero ant on the forest floor
        a0 = heroes[0]
        k0 = pop(t, T('hook', 'ant') - 0.05, 0.35) * live
        tw = T('fungus', 'carry')
        if k0 < 0.002:
            scale(a0.root, 0)
        elif t < tw:
            yaw = -0.8
            mode = 'idle'
            if t > T('digest', 'can') - 0.2:
                yaw = lerp(-0.8, 0.35, ramp(t, T('digest', 'can') - 0.2, 0.4))
            if T('digest', 'digest') - 0.05 < t < T('digest', 'not') - 0.1:
                mode = 'bite'
            elif T('digest', 'not') - 0.1 <= t < T('digest', 'little') + 0.45:
                mode = 'shake'
            elif T('fungus', 'cut') - 0.1 < t < T('fungus', 'cut') + 0.55:
                mode = 'bite'
            if t > T('fungus', 'cut') + 0.6:
                yaw = lerp(0.35, 0.0, ramp(t, T('fungus', 'cut') + 0.6, 0.4))
            a0.place(-13.9, 0.03, ZT, yaw, 1.0 * k0)
            a0.pose(mode, t, carry=pop(t, T('fungus', 'cut') + 0.3, 0.35))
        else:
            trail_ant(a0, 0, t, -13.9, tw)
        for i in (1, 2, 3):
            a = heroes[i]
            t0 = T('fungus', 'cut') - 0.1
            if t < t0 or live < 0.02:
                scale(a.root, 0)
                continue
            trail_ant(a, i, t, -18.2 - 1.45 * (i - 1), t0)

        # ---------- hero ants in the first garden: chew the leaves, eat the fungus
        cx, cy, rx, ry = CH['G1']
        fy = floor_y('G1')
        for j, a in enumerate(heroes[4:]):
            k_ = pop(t, T('fungus', 'chew') - 0.3 + 0.15 * j, 0.35) * live
            if k_ < 0.002:
                scale(a.root, 0)
                continue
            side = -1 if j == 0 else 1
            x = cx + side * 1.75
            yaw = (-0.35 if side < 0 else math.pi + 0.35)
            mode = 'idle'
            if T('fungus', 'chew') - 0.1 < t < T('fungus', 'grow') - 0.2:
                mode = 'chew'
            elif T('fungus', 'eat', 1) - 0.15 < t < T('t_fungus') + 0.3:
                mode = 'eat'
            dx = 0.25 * ramp(t, T('fungus', 'eat', 1) - 0.4, 0.3) * (1 - ramp(t, T('t_fungus') + 0.3, 0.4))
            a.place(x - side * dx, fy + 0.12, CUT + 0.8, yaw, 0.85 * k_)
            a.pose(mode, t + j * 0.7)

        # ---------- leaves -> mush -> fungus in G1, and the other gardens
        bits = pop(t, T('fungus', 'home') - 0.2, 0.4) * (1 - ramp(t, T('fungus', 'chew'), T('fungus', 'mush') - T('fungus', 'chew') + 0.3))
        scale(G['bits'], bits * live) if bits * live > 0.01 else scale(G['bits'], 0)
        mush = ramp(t, T('fungus', 'chew') + 0.1, T('fungus', 'mush') - T('fungus', 'chew') + 0.2, ease.out) * (1 - ramp(t, T('fungus', 'fungus', 1), T('fungus', 'leaves', 1) - T('fungus', 'fungus', 1) + 0.4))
        mk = mush * live
        if mk > 0.01:
            scale(G['mush'], 0.6 + 0.4 * mk, mk, 1)
        else:
            scale(G['mush'], 0)
        for name, o in G['fungus'].items():
            if name == 'G1':
                fk = 0.45 * pop(t, T('fungus', 'grow') - 0.05, 0.5) + 0.55 * ramp(t, T('fungus', 'fungus', 1) - 0.1, T('fungus', 'leaves', 1) - T('fungus', 'fungus', 1) + 0.5)
            else:
                fk = pop(t, T('t_fungus', 'fungus') - 0.3 + 0.18 * ('G2', 'E1', 'G3').index(name), 0.45)
            fk *= live
            if fk > 0.01:
                scale(o, 0.5 + 0.5 * fk, fk, 1)
            else:
                scale(o, 0)

        # ---------- traffic: leaf carriers down the entrance tunnel, workers between the gardens
        for i, o in enumerate(leaf_ants):
            t0 = T('fungus', 'carry') - 0.2
            if t < t0 or live < 0.02:
                scale(o, 0)
                continue
            u = ((t - t0) * 0.16 + i / len(leaf_ants)) % 1.0
            (x, y), (dx, dy) = path_at(ENT, u)
            k = min(1.0, u / 0.05, (1 - u) / 0.05) * pop(t, t0 + 0.1 * i, 0.3)
            face_along(o, x, y, CUT + 0.3, dx, dy, 0.55 * k * live, bob=0.02 * abs(math.sin(t * 12 + i)))
        loop_path = [(-0.8, -6.0), (1.2, -9.2), (1.0, -10.3), (-0.6, -13.4)]
        for i, o in enumerate(walkers):
            t0 = T('fungus', 'chew') - 0.3
            if t < t0 or live < 0.02:
                scale(o, 0)
                continue
            u = ((t - t0) * 0.12 + i / len(walkers)) % 2.0
            back = u > 1.0
            u = 2.0 - u if back else u
            (x, y), (dx, dy) = path_at(loop_path, u)
            if back:
                dx, dy = -dx, -dy
            k = min(1.0, u / 0.04, (1 - u) / 0.04) if 0 < u < 1 else 0.0
            face_along(o, x, y, CUT + 0.3, dx, dy, 0.55 * max(0.0, k) * live, bob=0.02 * abs(math.sin(t * 12 + i)))

        # ---------- millions of ants
        show(crowd, T('air', 'millions') - 0.05 < t and live > 0.5)

        # ---------- stale air, then the chimneys
        stale = ramp(t, T('air', 'fresh') - 0.2, 0.8) * (1 - ramp(t, T('chimney', 'fresh'), T('chimney', 'sides') - T('chimney', 'fresh') + 0.3))
        set_color(N['roomM'], mix_hex(C['room'], C['stale'], stale))
        sk = stale * live
        G['stink'].location = (0, 0.12 * math.sin(t * 3.0), CUT + 1.05)
        show(G['stink'], sk > 0.4)
        for j, g in enumerate(CHM['turrets']):
            k_ = pop(t, T('chimney', 'chimneys') - 0.1 + 0.2 * j, 0.4) * live
            if k_ > 0.002:
                scale(g, k_)
            else:
                scale(g, 0)
        chk = ramp(t, T('chimney', 'chimneys') - 0.05, 0.7, ease.out) * live
        scale(CHM['channels'], 1, chk, 1) if chk > 0.01 else scale(CHM['channels'], 0)
        wk = win(t, T('chimney', 'warm') - 0.15, T('trash', 'old'), 0.3, 0.4) * live
        for i, o in enumerate(CHM['warm']):
            u = ((t - T('chimney', 'warm')) * 0.26 + i / len(CHM['warm'])) % 1.0
            (x, y), (dx, dy) = path_at(WARM, u)
            s = wk * min(1.0, u / 0.08, (1 - u) / 0.12)
            if s > 0.02:
                o.location = (x + 0.12 * math.sin(t * 5 + i) * (y > 3.4), y, CUT + 0.12)
                o.rotation_euler = (0, 0, math.atan2(dy, dx))
                scale(o, s)
            else:
                scale(o, 0)
        ck_ = win(t, T('chimney', 'fresh') - 0.15, T('trash', 'old'), 0.3, 0.4) * live
        for i, o in enumerate(CHM['cool']):
            pth = COOL_L if i % 2 == 0 else COOL_R
            u = ((t - T('chimney', 'fresh')) * 0.24 + (i // 2) / (len(CHM['cool']) // 2)) % 1.0
            (x, y), (dx, dy) = path_at(pth, u)
            s = ck_ * min(1.0, u / 0.1, (1 - u) / 0.1)
            if s > 0.02:
                o.location = (x, y, CUT + 0.12)
                o.rotation_euler = (0, 0, math.atan2(dy, dx))
                scale(o, s)
            else:
                scale(o, 0)

        # ---------- old fungus, rubbish and germs in the bottom garden
        cx3, cy3, rx3, ry3 = CH['G3']
        fy3 = floor_y('G3')
        gone = [ramp(t, T('dump', 'trash') + 0.25 * i, 0.5) for i in range(4)]
        ok = pop(t, T('trash', 'fungus') - 0.25, 0.4) * (1 - 0.85 * sum(gone[:2]) / 2) * live
        scale(TR['old'], ok, ok * (1 - 0.3 * (1 - ok)), 1) if ok > 0.01 else scale(TR['old'], 0)
        rk = pop(t, T('trash', 'rubbish') - 0.1, 0.35) * (1 - sum(gone[2:]) / 2) * live
        scale(TR['rubbish'], rk) if rk > 0.01 else scale(TR['rubbish'], 0)
        arrive = T('dump', 'room') + 0.1
        for i, g in enumerate(TR['germs']):
            if i < 3:
                k_ = pop_win(t, T('trash', 'disease') - 0.1 + 0.12 * i, T('dump', 'away') + 0.2 * i, 0.35) * live
                gx, gy = cx3 + rx3 * 0.45 + (i - 1) * 0.75, fy3 + 1.15 + 0.25 * (i % 2)
            else:
                k_ = pop(t, T('dump', 'dump') + 0.15 * (i - 3), 0.35) * live
                cxd, cyd, rxd, ryd = CH['D']
                gx, gy = cxd + 0.4 + (i - 3.5) * 1.5, floor_y('D') + 1.75 + 0.2 * (i % 2)
            if k_ > 0.01:
                g.location = (gx + 0.08 * math.sin(t * 3.1 + i), gy + 0.1 * math.sin(t * 4.3 + i * 2), CUT + 0.95)
                g.rotation_euler = (0, 0, 0.3 * math.sin(t * 2.0 + i))
                scale(g, k_)
            else:
                scale(g, 0)

        # ---------- the special trash ants carry it all down to the dump room, and stay there
        for i, o in enumerate(trash_ants):
            k_ = pop(t, T('dump', 'special') - 0.1 + 0.12 * i, 0.35) * live
            if k_ < 0.01:
                scale(o, 0)
                continue
            t0 = T('dump', 'far') - 0.35 + 0.4 * i
            u = clamp01((t - t0) / 2.4)
            o.data = sm['trash0'] if t < T('dump', 'carry') + 0.1 * i else sm['trash']
            if t < t0:
                x = cx3 + rx3 * 0.2 + 0.45 * i
                face_along(o, x, fy3 + 0.38, CUT + 0.3, -1.0 if i % 2 else 1.0, 0.0, 0.75 * k_, bob=0.02 * abs(math.sin(t * 6 + i)))
            elif u < 1:
                (x, y), (dx, dy) = path_at(DUMP, u)
                face_along(o, x, y, CUT + 0.3, dx, dy, 0.75 * k_, bob=0.02 * abs(math.sin(t * 12 + i)))
            else:
                cxd = CH['D'][0]
                fyd = floor_y('D')
                ph = (t - t0 - 2.4) * 0.35 + i * 0.7
                x = cxd - 1.0 + 0.9 * i + 0.35 * math.sin(ph * 3)
                face_along(o, x, fyd + 0.38, CUT + 0.3, 1.0 if math.cos(ph * 3) > 0 else -1.0, 0.0, 0.75 * k_, bob=0.02 * abs(math.sin(t * 8 + i)))
        pk = ramp(t, arrive - 0.6, 1.4, ease.out) * live
        scale(TR['pile'], 0.5 + 0.5 * pk, pk, 1) if pk > 0.01 else scale(TR['pile'], 0)

        # ---------- payoff: dug-out soil flies out of the entrance onto the mound
        pw = win(t, T('payoff', 'dig') - 0.2, T('reframe') + 0.2, 0.3, 0.3) * live
        for i, o in enumerate(TR['pellets']):
            u = ((t - T('payoff', 'dig')) * 0.9 + i / 5) % 1.0
            if pw > 0.02 and t > T('payoff', 'dig') - 0.2:
                x = lerp(HOLE + 0.1, -6.4 + 0.5 * i, u)
                z = lerp(ZT, CUT - 1.8 - 0.4 * i, u)
                y = 0.3 + 3.2 * math.sin(u * math.pi) + lerp(0, mound3(-6.4 + 0.5 * i, CUT - 1.8 - 0.4 * i), u)
                o.location = (x, y, z)
                scale(o, pw * min(1.0, (1 - u) / 0.15, u / 0.05 + 0.2))
            else:
                scale(o, 0)
        glow_ = win(t, T('payoff', 'forty') - 0.2, T('reframe') - 0.1, 0.4, 0.4)
        set_color(N['moundM'], mix_hex(C['mound'], '#f2bf7a', glow_))
        set_color(stage['moundCutM'], mix_hex(C['moundCut'], '#f6c98a', glow_))
        # reframe: the farm and the sewer light up
        fh = win(t, T('reframe', 'farm') - 0.15, LOOP, 0.3, 0.3)
        if stale < 0.01:
            set_color(N['roomM'], mix_hex(C['room'], '#7d5a3a', fh))
        set_color(N['dumpM'], mix_hex(C['room'], '#6a5a44', win(t, T('reframe', 'sewer') - 0.15, LOOP, 0.3, 0.3)))

    return update, rig
