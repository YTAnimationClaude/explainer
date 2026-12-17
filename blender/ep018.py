# Episode 018 — The Beehive Air Conditioner. Blender build.
# A meadow with flowers and one big old tree, its trunk sliced open toward the camera: wood in section, and inside it a
# hollow (a dark cave in the wood) with a door through the right wall near the floor. A toy bee flies in. Wax is
# precious: it eats a big drop of honey and makes one tiny flake. The comb grows down from the ceiling, hexagon cells
# (circles leave gaps, hexagons don't), honey fills the top cells, the brood (larvae, capped cells) sits low in the
# middle. Hot summer: orange sky, big sun, the thermometer on the cut wood climbs, the babies go pink. Bees fly in with
# water drops, spread them on the comb, line up in the door and fan (wing blur, air arrows), the drops dry, the hive
# cools. Winter: snow, blue cold; the bees huddle in a ball around the queen, shiver, the middle glows warm, the rings
# turn (taking turns outside). Payoff: the thermometer stays at 35 whatever the season; a person stands by the tree.
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
# The trunk's axis is x = 0; its cut face sits a hair in front of the cut plane (ZF).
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
from backdrop import MB  # noqa: E402
from kit import *      # noqa: E402,F401,F403
from base import CUT, TEX, cam  # noqa: E402
from timeline import clamp01, lerp, ease, ramp, pop, win, pop_win, CameraRig  # noqa: E402

INK = '#241a13'
C = dict(
    grass='#9fcf6a', snow='#f2f6fb', soil='#b68a5c', line='#8a6a44',
    bark='#7b5638', barkRidge='#4a3020', wood='#efcf98', heart='#e2b878', grain='#c99c60', rot='#a7743f',
    cave='#7a5233', caveBack='#6a452a', caveHot='#b9532c', caveCold='#5b6680', tunnel='#4a2f1c',
    leaf='#6fb45a', leaf2='#82c566', trunk='#7a5236', snowLeaf='#e8eff6',
    wall='#ffe08a', rim='#d9962c', cell='#f2b748', honey='#f49a12', honeyHi='#fff0b8',
    cap='#e7c487', capHi='#f6e2b2', larva='#fffaf0', larvaHot='#ff9384',
    beeY='#ffc93c', beeK='#2f2a33', thorax='#f0a830', wing='#eef8ff', queen='#f7a92a', gold='#ffd23f',
    water='#5fb6ea', air='#c9efff', glow='#ff9a3c', glowCore='#ffd23f',
    therm='#fbfbf6', red='#e8343f', blue='#4a8fe0',
    card='#5a3a22', cardRim='#fff3d6',
)

R = 5.4                      # trunk radius
TOP = 24.0                   # trunk top (hidden in the crown)
ZF = CUT + 0.02              # the trunk's cut face
RI = 4.3                     # hollow half width
H0 = 3.0                     # hollow floor
YD = 6.2                     # door bottom (the door goes through the right wall, level with the brood)
HD = YD + 1.5                # door top
YA = 12.0                    # where the hollow's arch starts
AR = 3.5                     # arch height
ZB = CUT - 3.0               # the hollow's back wall
DD = 0.9                     # door tunnel depth (the half we see)
ZCF = CUT - 1.55             # front face of the comb
ZBEE = ZCF + 0.45            # bees sitting on the comb
CW = 3.0                     # comb half width
CS = 9.0                     # comb straight sides end here, then the round bottom
CBOT = 5.8                   # comb bottom
CT = YA + AR                 # comb group origin (top of the hollow)
HR = 0.34                    # hex cell radius (centre to corner)
TX, TY0, TY1 = 4.82, 9.1, 14.6   # thermometer on the right rim: x, bulb centre, tube top
CLX, CLY = 0.0, 10.0         # the winter cluster's centre


def arch(x):
    u = clamp01(abs(x) / RI)
    return YA + AR * math.sqrt(max(0.0, 1 - u * u))


def hollow_outline():
    """The hollow's outline on the cut face, counter-clockwise, starting at the door top: up the right wall, over the
    arch, down the left wall, along the floor to the door's foot. The last (closing) side is the door."""
    pts = [(RI, HD), (RI, YA)]
    n = 40
    for i in range(1, n):
        a = math.pi * i / n
        pts.append((RI * math.cos(a), YA + AR * math.sin(a)))
    pts += [(-RI, YA), (-RI, H0), (RI, H0), (RI, YD)]
    return pts


def comb_outline(cw, cbot, cs, top_lift=0.12, n=48):
    pts = []
    xs = [cw - 2 * cw * i / 24 for i in range(25)]
    for x in reversed(xs):                       # top edge, left to right, following the ceiling
        pts.append((x, arch(x) + top_lift))
    for i in range(1, n):                        # round bottom, right to left
        a = -math.pi * i / n
        pts.append((cw * math.cos(a), cs + (cs - cbot) * math.sin(a)))
    return pts[:1] + pts[1:]


def inside(pts, x, y):
    c = False
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def hexagon(cx, cy, r, z, rot=math.pi / 2):
    return [(cx + r * math.cos(rot + k * math.pi / 3), cy + r * math.sin(rot + k * math.pi / 3), z) for k in range(6)]


def rrect(cx, cy, w, h, r, z, n=6):
    pts = []
    for qx, qy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + qx + r * math.cos(a), cy + qy + r * math.sin(a), z))
    return pts


def extrude(pts, z0, z1, mat, name='slab'):
    """A flat solid from a convex outline: back face at z0, front face at z1."""
    bm = bmesh.new()
    back = [bm.verts.new((x, y, z0)) for x, y in pts]
    front = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((back[i], back[j], front[j], front[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit._bm_obj(name, bm, mat)


def vis(o, k, sx=None):
    if k > 0.002:
        scale(o, k) if sx is None else scale(o, *sx(k))
    else:
        scale(o, 0)


def recenter(o, c):
    o.data.transform(Matrix.Translation((-c[0], -c[1], -c[2])))
    o.location = c
    return o


def bake_join(objs, M, name):
    for o in objs:
        o.matrix_basis = M @ o.matrix_basis
    return kit.join(*objs, name=name)


def catmull_at(keys, t):
    """Position on a smooth path through timed keys [(t, (x, y, z)), ...] (holds at both ends)."""
    if t <= keys[0][0]:
        return Vector(keys[0][1])
    if t >= keys[-1][0]:
        return Vector(keys[-1][1])
    for i in range(len(keys) - 1):
        if keys[i][0] <= t < keys[i + 1][0]:
            break
    t0, t1 = keys[i][0], keys[i + 1][0]
    u = (t - t0) / (t1 - t0)
    P1, P2 = Vector(keys[i][1]), Vector(keys[i + 1][1])
    P0 = Vector(keys[i - 1][1]) if i > 0 else P1
    P3 = Vector(keys[i + 2][1]) if i + 2 < len(keys) else P2
    if P1 == P2:
        return P1.copy()
    if P0 == P1:
        P0 = P1 + (P1 - P2)
    if P3 == P2:
        P3 = P2 + (P2 - P1)
    return 0.5 * ((2 * P1) + (-P0 + P2) * u + (2 * P0 - 5 * P1 + 4 * P2 - P3) * u * u + (-P0 + 3 * P1 - 3 * P2 + P3) * u ** 3)


# ---------------------------------------------------------------- ground and sky
def build_stage():
    import backdrop as bd
    out = {}
    before = set(bpy.data.objects)
    gM = toon(C['grass'], tex=TEX('grass'), name='grass')
    out['grassM'] = gM
    xs = breaks((-400, -80, 10), (-80, 120, 1.0), (120, 400, 10))
    out['ground'] = sheet(xs, breaks((-30, CUT, 1.0)), lambda x, z: (x, 0.0, z), gM, uv=lambda x, z: (x / 9, z / 9))
    out['far'] = sheet(xs, breaks((-300, -28, 6.0)), lambda x, z: (x, 0.05, z), gM, uv=lambda x, z: (x / 9, z / 9), line=False)
    YBOT = -60.0
    faceM = toon(C['soil'], tex=TEX('soil'), flat=True, name='soilFace')
    out['face'] = sheet(xs, breaks((0, 1, 0.05)), lambda x, v: (x, YBOT * (1 - v), CUT), faceM, uv=lambda x, v: (x / 8, YBOT * (1 - v) / 8))
    mb = bd.MB()
    xf = breaks((-200, 200, 0.5))
    edgeM = toon('#5d8f3a', flat=True, name='grassEdge')
    out['edgeM'] = edgeM
    mb.stroke([(x, -0.05) for x in xf[::4]], 0.1, CUT + 0.02, edgeM, steps=200, round_ends=False)
    L1 = lambda x: -7.0 + 0.3 * math.sin(x * 0.21 + 1)
    pts = [(x, L1(x)) for x in xf]
    for i in range(0, len(pts) - 1, 40):
        mb.stroke(pts[i:i + 41], 0.07, CUT + 0.02, C['line'], steps=160, round_ends=False)
    rootM = toon(C['trunk'], flat=True, name='roots')
    for pts_ in ([(-4.4, -0.35), (-5.8, -1.4), (-7.8, -2.0), (-9.2, -3.4)],
                 ([(-2.0, -0.35), (-2.6, -2.0), (-3.6, -3.8)]),
                 ([(1.4, -0.35), (1.9, -1.9), (1.4, -3.6), (2.1, -4.8)]),
                 ([(4.2, -0.35), (5.6, -1.3), (7.6, -1.8), (9.0, -3.0)])):
        mb.stroke(pts_, 0.5, CUT + 0.02, INK, taper=0.8, steps=40)
        mb.stroke(pts_, 0.38, CUT + 0.03, rootM, taper=0.85, steps=40)
    mb.obj('soilLines')
    r = random.Random(18)
    mb = bd.MB()
    for i in range(300):
        x, y = -110 + 230 * r.random(), -58 + 57 * r.random()
        if abs(x) < 10.0 and y > -5.5:
            continue
        rad = 0.12 + 0.2 * r.random()
        sd = r.randrange(999)
        mb.oval(x, y, CUT + 0.03, rad + 0.05, rad * 0.7 + 0.05, INK, seed=sd, wob=0.06)
        mb.oval(x, y, CUT + 0.033, rad, rad * 0.7, r.choice(('#efe3cf', '#e2d3bb', '#d6c4a6')), seed=sd, wob=0.06)
    mb.obj('pebbles')
    bd._stash([o for o in bpy.data.objects if o not in before])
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
    d1 = bd.waves(81, 60)
    hillM = toon('#b9d3a8', flat=True, name='farHill')
    hang(bd.curtain('hills_far', xs, lambda x: 5.0 + 3.5 * d1(x), -260, hillM, toon('#6f8f62', flat=True, name='farHillInk'), 0.3))
    mb = bd.MB()
    r = random.Random(38)
    fms = [toon(c, flat=True, name='farTree%d' % i) for i, c in enumerate(('#7fb766', '#8cc271', '#74ad5d'))]
    x = -300.0
    while x < 300:
        rr = 3.0 + 2.5 * r.random()
        y = 2.5 + 2.0 * r.random()
        mb.oval(x, y, -150, rr + 0.35, rr * 1.1 + 0.35, '#4f7a45', seg=24)
        mb.oval(x, y, -149.9, rr, rr * 1.1, r.choice(fms), seg=24)
        mb.face([(x - 0.4, 0, -150.1), (x + 0.4, 0, -150.1), (x + 0.4, y, -150.1), (x - 0.4, y, -150.1)], '#6d5038')
        x += rr * 1.3 + 1.0 * r.random()
    hang(mb.obj('forest'))
    sky_ = dict(sun=bd._sun(), clouds=bd._clouds()[:3], hillM=hillM, treeMs=fms)
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky_


def build_trees():
    lM, l2M, tM = toon(C['leaf'], name='leaf'), toon(C['leaf2'], name='leaf2'), toon(C['trunk'], name='bgTrunk')
    rr = random.Random(4)
    for i, (x, z) in enumerate(((-19, CUT - 12), (-29, CUT - 20), (-40, CUT - 15), (-12, CUT - 26), (22, CUT - 14), (36, CUT - 22), (50, CUT - 16))):
        h = 5.0 + 3.0 * rr.random()
        at(cyl(0.45, 0.55, h, tM, seg=10), x, h / 2, z)
        at(ball(2.6 + rr.random(), lM if i % 2 else l2M, sy=1.05, seg=18), x, h + 1.6, z)
    for (x, y, z, rad, m) in ((-5.0, 25.5, CUT - 3.6, 5.6, lM), (5.0, 26.0, CUT - 3.6, 5.6, l2M), (0.0, 30.5, CUT - 4.2, 6.0, lM),
                              (-9.4, 23.4, CUT - 4.5, 3.6, l2M), (9.4, 23.6, CUT - 4.5, 3.6, lM), (0.0, 24.6, CUT - 1.6, 4.4, l2M)):
        at(ball(rad, m, sy=0.95, seg=28), x, y, z)
    return [lM, l2M]


def build_flowers():
    """Meadow flowers left and right of the tree, merged into one mesh (stems and heads)."""
    r = random.Random(11)
    stemM = toon('#5d9a3e', name='stem')
    cols = [toon(c, name='petal%d' % i) for i, c in enumerate(('#ffffff', '#f7a1c4', '#b9a2f0', '#ff8f6b', '#fff08a'))]
    midM = toon('#ffc93c', name='flowerMid')
    objs = []
    n = 0
    while n < 70:
        side = -1 if r.random() < 0.5 else 1
        x = side * (R + 1.0 + 24 * r.random() ** 1.3)
        z = CUT - 0.4 - 9.0 * r.random()
        if 5.6 < x < 9.2 and z > CUT - 2.2:          # the person's spot
            continue
        h = 0.5 + 0.45 * r.random()
        s = 0.8 + 0.5 * r.random()
        objs.append(at(cyl(0.04, 0.05, h, stemM, seg=6), x, h / 2, z))
        pm = r.choice(cols)
        for k in range(5):
            a = 2 * math.pi * k / 5 + r.random()
            objs.append(at(ball(0.15 * s, pm, sz=0.45, seg=8), x + 0.17 * s * math.cos(a), h + 0.17 * s * math.sin(a), z))
        objs.append(at(ball(0.11 * s, midM, sz=0.6, seg=8), x, h, z + 0.05))
        n += 1
    return kit.join(*objs, name='flowers')


# ---------------------------------------------------------------- the tree in section
def build_trunk():
    out = {}
    bm = bmesh.new()
    n = 36
    ys = sorted(set([-0.3, YD, HD, TOP] + [y for y in breaks((-0.3, TOP, 2.0))]))
    rings = []
    for y in ys:
        ring = []
        for k in range(n + 1):
            a = math.pi * k / n
            ring.append(bm.verts.new((R * math.cos(a), y, -R * math.sin(a))))
        rings.append(ring)
    for j in range(len(ys) - 1):
        ym = (ys[j] + ys[j + 1]) / 2
        for k in range(n):
            if k < 2 and YD < ym < HD:              # the door goes through here
                continue
            bm.faces.new((rings[j][k], rings[j][k + 1], rings[j + 1][k + 1], rings[j + 1][k]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('trunk')
    bm.to_mesh(me)
    bm.free()
    o = kit._obj('trunk', me, [toon(C['bark'], name='bark')])
    for p in me.polygons:
        p.use_smooth = True
    o.location = (0, 0, ZF)
    out['bark'] = o

    # ---- the cut face: wood everywhere except the hollow and the door
    mb = MB()
    woodM = toon(C['wood'], flat=True, name='woodFace')
    z = ZF
    mb.face([(-R, -0.3, z), (R, -0.3, z), (R, H0, z), (-R, H0, z)], woodM)
    mb.face([(-R, H0, z), (-RI, H0, z), (-RI, YA, z), (-R, YA, z)], woodM)
    mb.face([(RI, H0, z), (R, H0, z), (R, YD, z), (RI, YD, z)], woodM)
    mb.face([(RI, HD, z), (R, HD, z), (R, YA, z), (RI, YA, z)], woodM)
    xs = breaks((-R, R, 0.2), extra=(-RI, RI))
    yb = lambda x: arch(x) if abs(x) < RI else YA
    for a, b in zip(xs, xs[1:]):
        mb.face([(a, yb(a), z), (b, yb(b), z), (b, TOP, z), (a, TOP, z)], woodM)
    o = mb.obj('cutFace')
    # decals: a darker band of old rotten wood round the hollow, the grain, bark rims, knots, the hollow's ink
    mb = MB()
    zz = ZF + 0.015
    hp = hollow_outline()

    def offset(pts, d):
        res = []
        m = len(pts)
        for i in range(m):
            ax, ay = pts[i - 1]
            bx, by = pts[(i + 1) % m]
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy) or 1
            res.append((pts[i][0] + dy / L * d, pts[i][1] - dx / L * d))
        return res
    outer = offset(hp, 0.45)
    for i in range(len(hp) - 1):
        j = i + 1
        mb.face([(hp[i][0], hp[i][1], zz), (hp[j][0], hp[j][1], zz), (outer[j][0], outer[j][1], zz), (outer[i][0], outer[i][1], zz)], C['rot'])
    zg = ZF + 0.03
    ysg = breaks((-0.2, TOP - 0.1, 0.5))
    for x0, ph in ((-5.0, 0.4), (-4.75, 1.4), (4.75, 2.2), (5.0, 3.1)):
        pts = [(x0 + 0.05 * math.sin(y * 0.8 + ph), y) for y in ysg if not (x0 > 0 and YD - 0.2 < y < HD + 0.2)]
        if x0 > 0:
            lo = [p for p in pts if p[1] < YD]
            hi = [p for p in pts if p[1] > HD]
            for seg_ in (lo, hi):
                if len(seg_) > 1:
                    mb.stroke(seg_, 0.06, zg, C['grain'], steps=len(seg_) * 2, round_ends=False)
        else:
            mb.stroke(pts, 0.06, zg, C['grain'], steps=len(pts) * 2, round_ends=False)
    for yy, x0, x1 in ((1.0, -3.8, 3.8), (2.0, -4.2, 4.2), (17.5, -4.0, 4.2), (19.5, -4.6, 4.4), (21.5, -4.3, 4.5)):
        pts = [(x, yy + 0.08 * math.sin(x * 1.3 + yy)) for x in breaks((x0, x1, 0.4))]
        mb.stroke(pts, 0.06, zg, C['grain'], steps=len(pts) * 2, round_ends=False)
    zb = ZF + 0.05
    for sg in (-1, 1):
        xo, xi = sg * (R + 0.03), sg * (R - 0.4)
        for a, b in zip(ysg, ysg[1:]):
            if sg > 0 and YD - 0.01 < (a + b) / 2 < HD + 0.01:
                continue
            wa = 0.05 * math.sin(a * 3.1 + sg)
            wb = 0.05 * math.sin(b * 3.1 + sg)
            mb.face([(xi + wa, a, zb), (xo, a, zb), (xo, b, zb), (xi + wb, b, zb)], C['bark'])
        pts = [(xi + 0.05 * math.sin(y * 3.1 + sg), y) for y in ysg]
        if sg > 0:
            for seg_ in ([p for p in pts if p[1] <= YD], [p for p in pts if p[1] >= HD]):
                mb.stroke(seg_, 0.07, zb + 0.012, C['barkRidge'], steps=len(seg_) * 2, round_ends=False)
        else:
            mb.stroke(pts, 0.07, zb + 0.012, C['barkRidge'], steps=len(pts) * 2, round_ends=False)
    for kx, ky in ((-2.6, 18.6), (2.4, 1.4)):
        mb.oval(kx, ky, zg + 0.012, 0.42, 0.24, C['grain'], seg=18)
        mb.oval(kx, ky, zg + 0.022, 0.24, 0.12, '#9c7040', seg=14)
    # ink round the hollow and the door
    dense = []
    for (ax, ay), (bx, by) in zip(hp, hp[1:]):
        m = max(1, int(math.hypot(bx - ax, by - ay) / 0.25))
        dense += [(ax + (bx - ax) * i / m, ay + (by - ay) * i / m) for i in range(m)]
    dense.append(hp[-1])
    mb.stroke(dense, 0.14, ZF + 0.045, INK, steps=len(dense) * 2, round_ends=False)
    mb.stroke([(RI, YD), (R + 0.05, YD)], 0.12, ZF + 0.075, INK, steps=2)
    mb.stroke([(RI, HD), (R + 0.05, HD)], 0.12, ZF + 0.075, INK, steps=2)
    mb.obj('woodDecals')

    # ---- inside the hollow: floor, side walls, arch ceiling and the back wall (one mesh, its corners inked)
    caveM = toon(C['cave'], name='cave')
    backM = toon(C['caveBack'], flat=True, name='caveBack')
    out['caveM'], out['backM'] = caveM, backM
    bm = bmesh.new()
    prof = hp
    z0, z1 = CUT + 0.005, ZB
    for i in range(len(prof)):
        (ax, ay), (bx, by) = prof[i], prof[(i + 1) % len(prof)]
        za = CUT - DD if i == len(prof) - 1 else z0          # the closing side is the door: its front part is open
        vs = [bm.verts.new(p) for p in ((ax, ay, za), (bx, by, za), (bx, by, z1), (ax, ay, z1))]
        bm.faces.new(vs)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('cave')
    bm.to_mesh(me)
    bm.free()
    cave = kit._obj('cave', me, [caveM])
    back = kit.slab([(x, y) for x, y in prof], backM, z=ZB + 0.002)
    out['cave'] = cave
    # back-wall texture: soft dark streaks
    mb = MB()
    r = random.Random(3)
    for i in range(16):
        x = -3.8 + 7.6 * r.random()
        y0 = H0 + 0.5 + 9 * r.random()
        mb.stroke([(x, y0), (x + 0.1 * r.random(), y0 + 1.0 + 1.5 * r.random())], 0.07, ZB + 0.02, '#5c3a22', steps=4)
    mb.obj('caveStreaks')
    # the door tunnel: floor, ceiling and back wall (the far half of a round hole through the wood)
    tM = toon(C['tunnel'], flat=True, name='tunnel')
    fM = toon(C['heart'], name='doorFloor')
    xe = math.sqrt(R * R - DD * DD) + 0.06
    poly([(RI - 0.01, YD, CUT - DD), (xe, YD, CUT - DD), (xe, HD, CUT - DD), (RI - 0.01, HD, CUT - DD)], tM)
    poly([(RI - 0.01, YD, ZF), (R + 0.02, YD, ZF), (xe, YD, CUT - DD), (RI - 0.01, YD, CUT - DD)], fM)
    poly([(RI - 0.01, HD, ZF), (R + 0.02, HD, ZF), (xe, HD, CUT - DD), (RI - 0.01, HD, CUT - DD)], fM)
    # a landing board under the door outside, and a little shelf of wood inside it
    lM = toon(C['heart'], name='ledge')
    at(box(2.7, 0.2, 1.3, [lM]), R + 1.3, YD - 0.115, CUT - 0.45)
    at(box(1.4, 0.2, 1.1, [lM]), RI - 0.68, YD - 0.115, CUT - 0.5)
    return out


# ---------------------------------------------------------------- the combs
def build_comb():
    """Front comb (big, facing the camera) and a back comb peeking out behind it. Everything hangs from G (origin at the
    top of the hollow) so the comb can grow down from the ceiling."""
    out = {}
    G = group(name='comb')
    G.location = (0, CT, 0)
    out['G'] = G

    def hang(o):
        o.parent = G
        o.location = (o.location[0], o.location[1] - CT, o.location[2])
        return o
    wallM = toon(C['wall'], name='combWall')
    # back comb
    bpts = comb_outline(3.75, CBOT - 0.6, CS - 0.4)
    hang(extrude(bpts, ZB + 0.5, ZB + 0.95, toon('#efc66a', name='backComb'), 'backComb'))
    mb = MB()
    zc = ZB + 0.97
    rows = int((CT - CBOT + 1) / (1.5 * HR)) + 2
    for row in range(rows):
        y = CBOT - 0.6 + row * 1.5 * HR
        for col in range(-12, 13):
            x = col * math.sqrt(3) * HR + (row % 2) * math.sqrt(3) * HR / 2
            if all(inside(bpts, px, py) for px, py, _ in hexagon(x, y, HR + 0.05, 0)):
                mb.face(hexagon(x, y, HR * 0.86, zc), '#c98a2c')
                mb.face(hexagon(x, y, HR * 0.72, zc + 0.012), '#dea23e')
    hang(mb.obj('backCells'))
    # front comb
    pts = comb_outline(CW, CBOT, CS)
    out['outline'] = pts
    hang(extrude(pts, ZCF - 0.45, ZCF, wallM, 'frontComb'))
    cells = []
    for row in range(rows):
        y = CBOT + 0.25 + row * 1.5 * HR
        for col in range(-10, 11):
            x = col * math.sqrt(3) * HR + (row % 2) * math.sqrt(3) * HR / 2
            if all(inside(pts, px, py) for px, py, _ in hexagon(x, y, HR + 0.06, 0)):
                cells.append((x, y))
    out['cells'] = cells
    mb = MB()
    for x, y in cells:
        mb.face(hexagon(x, y, HR * 0.86, ZCF + 0.02), C['rim'])
        mb.face(hexagon(x, y, HR * 0.72, ZCF + 0.035), C['cell'])
        mb.oval(x - 0.07, y + 0.08, ZCF + 0.045, 0.08, 0.05, '#f8cf72', seg=8)
    hang(mb.obj('cells'))
    # which cell holds what
    brood = [(x, y) for x, y in cells if y < 10.3 and abs(x) < 2.35 and y > 6.3]
    honey = [(x, y) for x, y in cells if y > 11.0]
    r = random.Random(7)
    capped = [c for c in brood if r.random() < 0.5]
    open_ = [c for c in brood if c not in capped]
    out['brood'], out['honeyCells'] = brood, honey
    # honey: five bands, top first
    out['honey'] = []
    ys = sorted(set(round(y, 3) for _, y in honey), reverse=True)
    nb = 5
    per = max(1, math.ceil(len(ys) / nb))
    for b in range(nb):
        rowset = set(ys[b * per:(b + 1) * per])
        mb = MB()
        any_ = False
        for x, y in honey:
            if round(y, 3) in rowset:
                mb.face(hexagon(x, y, HR * 0.78, ZCF + 0.06), C['honey'])
                mb.oval(x - 0.08, y + 0.1, ZCF + 0.075, 0.1, 0.055, C['honeyHi'], seg=10, rot=0.4)
                any_ = True
        if any_:
            out['honey'].append(hang(mb.obj('honey')))
    # brood: caps and larvae
    mb = MB()
    for x, y in capped:
        mb.face(hexagon(x, y, HR * 0.8, ZCF + 0.06), C['cap'])
        mb.oval(x - 0.03, y + 0.04, ZCF + 0.075, HR * 0.45, HR * 0.4, C['capHi'], seg=14)
    out['caps'] = hang(mb.obj('caps'))
    larvaM = toon(C['larva'], flat=True, name='larva')
    out['larvaM'] = larvaM
    mb = MB()
    for x, y in open_:
        arc = [(x + 0.15 * math.cos(a), y + 0.15 * math.sin(a)) for a in [math.radians(d) for d in range(200, -100, -25)]]
        mb.stroke(arc, 0.17, ZCF + 0.06, INK, steps=24)
        mb.stroke(arc, 0.11, ZCF + 0.072, larvaM, steps=24)
        mb.oval(arc[0][0], arc[0][1], ZCF + 0.084, 0.035, 0.035, INK, seg=8)
    out['larvae'] = hang(mb.obj('larvae'))
    # the nursery glow (payoff)
    mb = MB()
    ring = [(0.05 + 2.75 * math.cos(a), 8.3 + 2.35 * math.sin(a)) for a in [2 * math.pi * i / 64 for i in range(65)]]
    mb.stroke(ring, 0.24, ZCF + 0.1, INK, steps=130, round_ends=False)
    mb.stroke(ring, 0.14, ZCF + 0.115, '#ff6a3d', steps=130, round_ends=False)
    out['nursery'] = hang(mb.obj('nursery'))
    return out


# ---------------------------------------------------------------- toy bees
def bee_mats():
    return dict(y=toon(C['beeY'], name='beeY'), k=toon(C['beeK'], name='beeK'), th=toon(C['thorax'], name='beeThorax'),
                wing=toon(C['wing'], name='beeWing'), eyeW=toon('#ffffff', name='eyeWhite'),
                pupil=toon('#1e1a18', flat=True, name='pupil'), q=toon(C['queen'], name='queenY'), gold=toon(C['gold'], name='crown'),
                blur=toon('#ffffff', flat=True, alpha=0.45, name='wingBlur'))


def bee_parts(M, fx=1, queen=False):
    """Bee parts in the bee frame: origin = body centre, head toward +x (fx = -1 mirrors), eye toward +z.
    Returns (parts, wings) where wings = [(obj with its origin at the hinge, hinge, base angle)]."""
    P = []
    L = 1.85 if queen else 1.3
    ax = -0.38 - (0.3 if queen else 0.0)
    a = 0.5 * L
    P.append(at(ball(0.5, M['q'] if queen else M['y'], sx=L, seg=24), fx * ax, 0, 0))
    for u in ((0.25, -0.12, -0.5) if queen else (0.05, -0.3)):
        rr = 0.5 * math.sqrt(max(0.0, 1 - (u / a) ** 2)) + 0.025
        P.append(at(cyl(rr, rr, 0.16, M['k'], seg=24), fx * (ax + u), 0, 0, rot=(0, 0, math.pi / 2)))
    P.append(at(cone(0.09, 0.26, M['k'], seg=10), fx * (ax - a - 0.06), 0, 0, rot=(0, 0, fx * math.pi / 2)))
    P.append(at(ball(0.34, M['th'], seg=20), fx * 0.28, 0.04, 0))
    P.append(at(ball(0.3, M['k'], seg=20), fx * 0.66, 0.1, 0))
    P.append(at(ball(0.16, M['eyeW'], sz=0.55, seg=16), fx * 0.74, 0.19, 0.2))
    P.append(at(ball(0.085, M['pupil'], sz=0.4, seg=12, line=False, shadow=False), fx * 0.79, 0.17, 0.28))
    for dz in (0.07, -0.07):
        P.append(tube([(fx * 0.72, 0.34, dz), (fx * 0.86, 0.64, dz * 1.3), (fx * 1.05, 0.76, dz * 1.5)], 0.03, M['k'], steps=8, seg=6))
        P.append(at(ball(0.06, M['k'], seg=8), fx * 1.05, 0.76, dz * 1.5))
    for lx in (0.1, 0.28, 0.46):
        P.append(tube([(fx * lx, -0.2, 0.16), (fx * (lx + 0.06), -0.38, 0.2), (fx * (lx - 0.03), -0.52, 0.2)], 0.035, M['k'], steps=6, seg=6))
    if queen:
        P.append(at(cyl(0.17, 0.17, 0.1, M['gold'], seg=16), fx * 0.64, 0.42, 0))
        for k in range(3):
            P.append(at(cone(0.06, 0.16, M['gold'], seg=8), fx * (0.64 + 0.12 * (k - 1)), 0.55, 0.06))
    wings = []
    for hz, base in ((0.1, 0.55), (-0.08, 0.95)):
        w = ball(0.42, M['wing'], sx=0.5, sy=1.0, sz=0.1, seg=16)
        w.data.transform(Matrix.Translation((0, 0.38, 0)))
        wings.append((w, (fx * 0.2, 0.3, hz), fx * base))
    return P, wings


class Bee:
    """A hero bee: an empty with the parts; flapping wings and a wing blur."""

    def __init__(self, M, queen=False, s=0.8):
        self.root = group(name='queen' if queen else 'bee')
        self.s = s
        parts, wings = bee_parts(M, 1, queen)
        for p in parts:
            p.parent = self.root
        self.parts = parts
        self.abdomen = parts[0]
        self.wings = []
        for w, hinge, base in wings:
            w.parent = self.root
            w.location = hinge
            w.rotation_euler = (0, 0, base)
            self.wings.append((w, base))
        bl = no_line(no_shadow(ball(0.8, M['blur'], sx=0.6, sy=1.0, sz=0.05, seg=20)))
        bl.data.transform(Matrix.Translation((0, 0.5, 0)))
        bl.parent = self.root
        bl.location = (0.2, 0.3, 0.16)
        bl.rotation_euler = (0, 0, 0.7)
        self.blur = bl
        self.drop = no_shadow(ball(0.24, toon(C['water'], name='water'), sy=1.15, seg=16))
        self.drop.parent = self.root
        self.drop.location = (0.25, -0.7, 0.15)
        self.flake = None

    def set(self, pos, face=1, k=1.0, flap=0.0, fan=False, t=0.0, drop=False):
        if k <= 0.002:
            scale(self.root, 0)
            return
        scale(self.root, face * self.s * k, self.s * k, self.s * k)
        self.root.location = pos
        if fan:
            amp, rate = 0.55, 7.5
        else:
            amp, rate = 0.45 * flap, 5.0
        ph = math.sin(2 * math.pi * rate * t)
        for i, (w, base) in enumerate(self.wings):
            w.rotation_euler = (0, 0, base + amp * ph * (1 if i == 0 else 0.8) - (0.3 if fan else 0.0) * (1 - ph) * 0.5)
        show(self.blur, fan)
        show(self.drop, drop)


def crowd_bees(M, spots, name):
    """Merged bees for the comb: spots [(x, y, z, angle, fx, s)]. One mesh, origin at the spots' centre."""
    objs_all = []
    for (x, y, z, ang, fx, s) in spots:
        parts, wings = bee_parts(M, fx)
        for w, hinge, base in wings:
            w.location = hinge
            w.rotation_euler = (0, 0, base)
        objs = parts + [w for w, _, _ in wings]
        Mx = Matrix.Translation((x, y, z)) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Scale(s, 4)
        for o in objs:
            o.matrix_basis = Mx @ o.matrix_basis
        objs_all += objs
    o = kit.join(*objs_all, name=name)
    cx = sum(sp[0] for sp in spots) / len(spots)
    cy = sum(sp[1] for sp in spots) / len(spots)
    cz = sum(sp[2] for sp in spots) / len(spots)
    return recenter(o, (cx, cy, cz))


def ring_bees(M, n, rad, s, z, ph=0.0, dz=0.0, name='ring'):
    """Bees on a ring round the origin, heads in. One mesh, origin at the ring's centre."""
    objs_all = []
    for i in range(n):
        a = ph + 2 * math.pi * i / n
        parts, wings = bee_parts(M, 1)
        for w, hinge, base in wings:
            w.location = hinge
            w.rotation_euler = (0, 0, base)
        objs = parts + [w for w, _, _ in wings]
        zz = z + (dz if i % 2 else -dz)
        Mx = Matrix.Translation((rad * math.cos(a), rad * math.sin(a), zz)) @ Matrix.Rotation(a + math.pi, 4, 'Z') @ Matrix.Scale(s, 4)
        for o in objs:
            o.matrix_basis = Mx @ o.matrix_basis
        objs_all += objs
    return kit.join(*objs_all, name=name)


# ---------------------------------------------------------------- props
def arrow_obj(name, color, L=1.5, w=0.3, head=0.6, hw=0.42, ink=0.07):
    """A flat arrow pointing +x, origin at its middle."""
    mb = MB()
    for d, col, zz in ((ink, INK, 0.0), (0.0, color, 0.01)):
        mb.face([(-L / 2 - d, -w / 2 - d, zz), (L / 2 - head + 0.02, -w / 2 - d, zz), (L / 2 - head + 0.02, w / 2 + d, zz), (-L / 2 - d, w / 2 + d, zz)], col)
        mb.face([(L / 2 - head - d * 0.6, -hw - d * 1.6, zz), (L / 2 + d * 1.9, 0, zz), (L / 2 - head - d * 0.6, hw + d * 1.6, zz)], col)
    return mb.obj(name)


def build_props(M):
    P = {}
    # the thermometer on the right rim of the cut wood
    mb = MB()
    zt = ZF + 0.08
    mb.oval(TX, TY0, zt, 0.46, 0.46, INK, seg=28)
    mb.stroke([(TX, TY0), (TX, TY1)], 0.5, zt, INK, steps=2)
    mb.oval(TX, TY0, zt + 0.01, 0.38, 0.38, C['therm'], seg=28)
    mb.stroke([(TX, TY0), (TX, TY1)], 0.34, zt + 0.01, C['therm'], steps=2)
    for i in range(9):
        y = TY0 + 0.75 + i * (TY1 - TY0 - 1.0) / 8
        mb.stroke([(TX + 0.07, y), (TX + 0.17, y)], 0.035, zt + 0.02, '#8a7a6a', steps=2)
    mb.obj('thermometer')
    colM = toon(C['red'], flat=True, name='thermRed')
    P['thermM'] = colM
    mb = MB()
    mb.oval(0, 0, 0, 0.29, 0.29, colM, seg=24)
    P['bulb'] = mb.obj('thermBulb')
    P['bulb'].location = (TX, TY0, zt + 0.03)
    mb = MB()
    mb.face([(-0.08, 0, 0), (0.08, 0, 0), (0.08, 1, 0), (-0.08, 1, 0)], colM)
    P['col'] = mb.obj('thermCol')
    P['col'].location = (TX, TY0, zt + 0.045)
    # the big honey drop and the wax flakes (the wax beat)
    hM = toon(C['honey'], name='honeyDrop')
    drop = ball(0.85, hM, seg=28)
    tip = at(cone(0.58, 0.85, hM, seg=28), 0, 0.93, 0)
    hl = at(ball(0.19, toon(C['honeyHi'], flat=True), sx=0.7, sz=0.3, seg=10, line=False, shadow=False), -0.34, 0.3, 0.76)
    P['honey'] = group(drop, tip, hl, name='honeyDrop')
    fl = MB()
    fpts = [(0.5 * math.cos(a) * (1 + 0.08 * math.sin(3 * a)), 0.42 * math.sin(a)) for a in [2 * math.pi * i / 6 + 0.3 for i in range(6)]]
    fl.face([(x * 1.15, y * 1.15, 0) for x, y in fpts], INK)
    fl.face([(x, y, 0.01) for x, y in fpts], '#fff6d6')
    fl.oval(-0.12, 0.08, 0.02, 0.12, 0.07, '#ffffff', seg=10)
    P['flake'] = fl.obj('waxFlake')
    fl = MB()
    fl.face([(x * 1.25 * 0.36, y * 1.25 * 0.36, 0) for x, y in fpts], INK)
    fl.face([(x * 0.36, y * 0.36, 0.01) for x, y in fpts], '#fff6d6')
    P['tiny'] = fl.obj('tinyFlake')
    # circles vs hexagons cards
    P['cards'] = []
    for kind, cx in (('circle', -1.85), ('hex', 1.85)):
        mb = MB()
        mb.face(rrect(0, 0, 3.4, 3.4, 0.4, 0.0), INK)
        mb.face(rrect(0, 0, 3.26, 3.26, 0.34, 0.01), C['cardRim'])
        mb.face(rrect(0, 0, 2.96, 2.96, 0.24, 0.02), C['card'])
        if kind == 'circle':
            rc = 0.56
            for i, (dx, dy) in enumerate([(0, 0)] + [(2 * rc * math.cos(a), 2 * rc * math.sin(a)) for a in [math.pi / 6 + k * math.pi / 3 for k in range(6)]]):
                mb.oval(dx, dy, 0.03, rc, rc, '#c98d2a', seg=28)
                mb.oval(dx, dy, 0.04, rc - 0.07, rc - 0.07, C['cell'], seg=28)
        else:
            rh = 0.62
            for dx, dy in [(0, 0)] + [(math.sqrt(3) * rh * math.cos(a), math.sqrt(3) * rh * math.sin(a)) for a in [k * math.pi / 3 for k in range(6)]]:
                mb.face(hexagon(dx, dy, rh, 0.03), '#c98d2a')
                mb.face(hexagon(dx, dy, rh - 0.08, 0.04), C['cell'])
        o = mb.obj('card_' + kind)
        o.location = (cx, 11.4, CUT + 0.6)
        P['cards'].append(o)
    # water drops spread on the comb
    wM = toon(C['water'], name='water')
    rr = random.Random(21)
    spots = []
    for (sx, sy) in ((-1.2, 8.4), (0.9, 9.6), (1.4, 7.2)):
        for j in range(5):
            spots.append((sx - 0.9 + 1.8 * rr.random(), sy - 0.8 + 1.6 * rr.random()))
    P['drops'] = []
    for x, y in spots:
        d = no_shadow(ball(0.13, wM, sy=1.1, seg=12))
        d.location = (x, y, ZCF + 0.2)
        P['drops'].append(d)
    # air arrows: travel over the wet comb, down to the door and out
    P['air'] = [arrow_obj('air', C['air']) for _ in range(6)]
    for o in P['air']:
        no_shadow(o)
    P['air_paths'] = [
        kit._catmull([(-2.4, 13.4), (-1.4, 11.8), (0.0, 10.4), (1.8, 8.6), (3.3, 7.25), (5.0, 6.95), (7.6, 7.3), (9.0, 7.9)], 160),
        kit._catmull([(1.6, 13.8), (2.3, 11.8), (1.0, 9.6), (2.4, 7.9), (4.0, 7.05), (5.6, 6.95), (8.2, 7.5), (9.4, 8.3)], 160),
    ]
    # snow
    mb = MB()
    sM = toon('#ffffff', flat=True, name='flake')
    r = random.Random(5)
    for band in (0, 1):
        for i in range(140):
            x, y = -22 + 44 * r.random(), -4 + 34 * r.random() + 34 * band
            rad = 0.1 + 0.12 * r.random()
            mb.oval(x, y, 0, rad + 0.03, rad + 0.03, '#9fb3c8', seg=8)
            mb.oval(x, y, 0.01, rad, rad, sM, seg=8)
    P['snow'] = mb.obj('snow')
    P['snow'].location = (0, 0, CUT + 2.2)
    # the cluster's warm glow
    mb = MB()
    mb.oval(0, 0, 0, 3.3, 3.3, toon('#ff5a1f', flat=True, alpha=0.45, name='glowHalo'), seg=48)
    mb.oval(0, 0, 0.02, 2.6, 2.6, toon(C['glow'], flat=True, alpha=0.6, name='glowMid'), seg=48)
    P['glow'] = no_line(mb.obj('clusterGlow'))
    P['glow'].location = (CLX, CLY, ZCF + 0.12)
    mb = MB()
    mb.oval(0, 0, 0, 2.5, 2.5, toon('#ff8a2a', flat=True, alpha=0.12, name='glowFront'), seg=48)
    P['glowF'] = no_shadow(no_line(mb.obj('clusterGlowFront')))
    P['glowF'].location = (CLX, CLY, ZBEE + 1.0)
    return P


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')

    rig = CameraRig()
    key = rig.key
    HOOK = cam(1.0, 13.0, 24, 6)
    WIDE = cam(1.2, 11.0, 17, 6)
    COMB = cam(0.4, 10.4, 10.5, 5)
    key(0, 0.01, HOOK)
    key(T('hook', 'already') - 0.7, 1.3, cam(1.2, 9.6, 14, 5))
    key(T('wax') - 0.15, 1.1, cam(0.2, 9.2, 7.6, 4))
    key(T('hex', 'build') - 0.3, 1.2, COMB)
    key(T('hex', 'fit') - 0.3, 0.9, cam(0.3, 10.8, 10.2, 4))
    key(T('hex', 'hold') - 0.2, 0.9, COMB)
    key(T('t_hex') - 0.25, 1.1, WIDE)
    key(T('hot', 'babies') - 0.4, 1.0, cam(1.3, 8.3, 8.8, 4))
    key(T('fan', 'bees') - 0.1, 1.1, cam(2.8, 8.6, 11.5, 5))
    key(T('fan', 'line') - 0.2, 1.0, cam(4.0, 6.4, 9.0, 4))
    key(T('fan', 'drying') - 0.25, 1.1, cam(1.6, 8.2, 11.5, 5))
    key(T('t_fan') - 0.25, 1.1, WIDE)
    key(T('cold', 'cold') - 0.3, 1.1, cam(0.8, 9.8, 11.5, 5))
    key(T('huddle', 'huddle') - 0.3, 1.1, cam(0.6, 9.0, 9.0, 4))
    key(T('t_huddle') - 0.25, 1.1, WIDE)
    key(T('payoff', 'bees') - 0.3, 1.1, cam(1.6, 8.5, 10.5, 5))
    key(T('payoff', 'just') - 0.45, 1.1, cam(3.8, 8.6, 15.0, 6))
    key(T('reframe') - 0.1, 1.2, cam(2.4, 9.4, 14.0, 5))
    key(LOOP - 0.15, 0.8, HOOK)

    stage = build_stage()
    sky_ = dict(sun=None, clouds=[], hillM=None, treeMs=[])
    try:
        if os.environ.get('EP_BARE'):
            raise RuntimeError('bare mode')
        sky_ = build_far()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print('[ep018] far scenery not used:', repr(e))
    leafMs = build_trees()
    flowers = build_flowers()
    TR = build_trunk()
    CB = build_comb()
    M = bee_mats()
    P = build_props(M)

    # ---- bees: five heroes, merged crowds on the comb, the winter cluster and the queen
    heroes = [Bee(M, s=0.85)] + [Bee(M, s=0.8) for _ in range(3)]
    crowd_spots = [
        [(-1.8, 13.6, ZBEE, 0.25, 1, 0.72), (1.15, 14.0, ZBEE, -0.15, -1, 0.72), (2.05, 11.9, ZBEE, 0.35, -1, 0.7)],
        [(-2.25, 10.0, ZBEE, 0.9, 1, 0.7), (2.3, 9.3, ZBEE, -0.9, -1, 0.7)],
        [(-1.7, 6.9, ZBEE, 1.1, 1, 0.68), (0.4, 6.4, ZBEE, -0.3, -1, 0.66)],
    ]
    crowd = [crowd_bees(M, sp, 'crowd%d' % i) for i, sp in enumerate(crowd_spots)]
    outer = ring_bees(M, 11, 2.05, 0.66, 0.0, ph=0.2, dz=0.12, name='ringOut')
    inner = ring_bees(M, 6, 1.12, 0.62, 0.25, ph=0.5, dz=0.0, name='ringIn')
    for o in (outer, inner):
        o.location = (CLX, CLY, ZBEE + 0.1)
    queen = Bee(M, queen=True, s=0.9)

    import figures
    saved = dict(figures.PAL)
    figures.PAL.update(robe='#e0526b', trim='#ffffff', turban='#ffd23f', turban2='#f2c230', trouser='#3f6fb0')
    man = figures.make_man()
    figures.PAL.update(saved)

    # ---- timings
    t_wax = T('wax', 'wax')
    t_eat, t_little = T('wax', 'eat'), T('wax', 'little')
    t_build = T('hex', 'build')
    t_honey = T('hex', 'honey')
    t_hot, t_babies, t_cook = T('hot', 'hot'), T('hot', 'babies'), T('hot', 'cook')
    t_bring = T('fan', 'bring')
    t_line, t_fan, t_dry, t_cools = T('fan', 'line'), T('fan', 'fan'), T('fan', 'drying'), T('fan', 'cools')
    t_winter, t_freeze = T('cold', 'winter'), T('cold', 'freeze')
    t_huddle, t_ball, t_queen = T('huddle', 'huddle'), T('huddle', 'ball'), T('huddle', 'queen')
    t_shiver, t_heat, t_turns = T('huddle', 'shiver'), T('huddle', 'heat'), T('huddle', 'taking')
    t_sum, t_win2, t_bees2 = T('payoff', 'summer'), T('payoff', 'winter'), T('payoff', 'bees')
    t_nurs, t_just = T('payoff', 'nursery'), T('payoff', 'just')
    t_air = T('reframe', 'air')

    P0 = (-8.5, 6.2, CUT + 1.0)
    SEAT = (-0.4, 12.2, ZBEE)
    b0_keys = [
        (0.0, P0), (1.0, (-5.0, 8.2, CUT + 1.4)), (2.0, (-1.2, 9.4, CUT + 1.5)), (2.8, (3.6, 6.6, CUT + 1.1)),
        (3.5, (7.2, YD + 0.75, CUT + 0.1)), (4.05, (4.7, YD + 0.62, CUT - 0.45)), (4.65, (2.2, 8.0, CUT - 0.75)), (5.3, (-0.6, 9.3, CUT - 0.75)),
        (t_build + 0.1, (-0.6, 9.3, CUT - 0.75)), (t_build + 0.9, SEAT),
    ]
    SLOTS = [(3.5, YD + 0.44, CUT - 0.36), (4.7, YD + 0.44, CUT - 0.55), (5.9, YD + 0.44, CUT - 0.36), (7.1, YD + 0.44, CUT - 0.6)]
    SPOTS = [(-1.2, 8.4), (0.9, 9.6), (1.4, 7.2)]
    carry_keys = []
    for i in range(3):
        dt = 0.3 * i
        sx, sy = SPOTS[i]
        a = T('fan', 'bees') + dt
        carry_keys.append([
            (a, (10.5, 8.0 + 0.5 * i, CUT - 0.2)), (a + 0.6, (7.4, YD + 0.7, CUT - 0.35)), (a + 1.0, (4.7, YD + 0.62, CUT - 0.45)),
            (a + 1.4, (2.4, 7.8, CUT - 0.8)), (a + 1.85, (sx, sy, ZBEE)), (a + 2.9, (sx + 0.5, sy - 0.25, ZBEE)),
            (t_line - 0.1 + 0.12 * i, (sx + 0.5, sy - 0.25, ZBEE)), (t_line + 0.75 + 0.12 * i, (2.6, 7.6, CUT - 0.5)),
            (t_line + 1.05 + 0.12 * i, SLOTS[i + 1]),
        ])
    b0_line = [(t_line - 0.2, SEAT), (t_line + 0.6, (1.8, 8.0, CUT - 0.5)), (t_line + 1.0, SLOTS[0])]
    drop_t = []
    for i in range(3):
        a = T('fan', 'bees') + 0.3 * i + 1.85
        for j in range(5):
            drop_t.append(a + 0.2 * j)
    rr = random.Random(9)
    drop_dry = [t_dry + 0.15 + 1.2 * rr.random() for _ in P['drops']]

    def heat_env(t):
        return ramp(t, t_hot - 0.1, 0.8) * (1 - ramp(t, t_cools - 0.2, 1.0))

    def winter(t):
        w = ramp(t, t_winter - 0.1, 0.8)
        if t > t_sum - 0.1:
            w = 1 - ramp(t, t_sum - 0.1, 0.35)
        if t > t_win2 - 0.1:
            w = ramp(t, t_win2 - 0.1, 0.35)
        if t > t_bees2 - 0.2:
            w = 1 - ramp(t, t_bees2 - 0.2, 0.5)
        return w

    def therm(t):
        lv = 0.6
        lv += 0.32 * ramp(t, t_hot, t_cook - t_hot + 0.3)
        lv -= 0.32 * ramp(t, t_cools - 0.3, 1.0)
        lv -= 0.42 * ramp(t, T('cold', 'cold') - 0.2, t_freeze - T('cold', 'cold') + 0.6)
        lv += 0.42 * ramp(t, t_heat - 0.2, 1.2)
        return lv

    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = 1 - ramp(t, LOOP, 0.3, ease.in_)
        he = heat_env(t)
        wi = winter(t)

        # ---------- sky, sun, seasons
        top = mix_hex(mix_hex('#8ed0f4', '#ff9f5a', he), '#a9bed3', wi)
        hor = mix_hex(mix_hex('#e6f6fc', '#ffe3a8', he), '#eef3f8', wi)
        sky(top, hor)
        if he > 0.01:
            tint('#ffd6ae', he * 0.2)
        else:
            tint('#d6e5ff', wi * 0.22)
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 55
            s_ = 1 + 0.75 * he - 0.3 * wi
            sky_['sun'].scale = (s_, s_, s_)
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.4 + i * 0.15)
            show(c, he < 0.5)
        set_color(stage['grassM'], mix_hex(C['grass'], C['snow'], wi))
        set_color(stage['edgeM'], mix_hex('#5d8f3a', '#c9d6e3', wi))
        for m_, c_ in zip(leafMs, (C['leaf'], C['leaf2'])):
            set_color(m_, mix_hex(c_, C['snowLeaf'], wi))
        if sky_['hillM']:
            set_color(sky_['hillM'], mix_hex('#b9d3a8', '#e3ebf2', wi))
            for m_, c_ in zip(sky_['treeMs'], ('#7fb766', '#8cc271', '#74ad5d')):
                set_color(m_, mix_hex(c_, '#dfe8ef', wi))
        fk = 1 - wi
        if fk > 0.4:
            scale(flowers, 1, fk, 1)
        else:
            scale(flowers, 0)
        if wi > 0.05:
            scale(P['snow'], 1)
            P['snow'].location = (0, -((t * 1.6) % 34.0), CUT - 6.5)
        else:
            scale(P['snow'], 0)

        # ---------- inside the hive: heat and cold
        lv = therm(t)
        hot_in = clamp01((lv - 0.6) / 0.32)
        cold_in = clamp01((0.6 - lv) / 0.42)
        glow_k = ramp(t, t_heat - 0.2, 0.8) * (1 - ramp(t, t_bees2 - 0.2, 0.4))
        set_color(TR['caveM'], mix_hex(mix_hex(C['cave'], C['caveHot'], hot_in * 0.8), C['caveCold'], cold_in * 0.8))
        set_color(TR['backM'], mix_hex(mix_hex(C['caveBack'], '#a5482a', hot_in * 0.8), '#4f5a72', cold_in * 0.8))
        scale(P['col'], 1, (TY1 - TY0 - 0.25) * lv, 1)
        set_color(P['thermM'], mix_hex(C['red'], C['blue'], clamp01(cold_in * 1.4)))
        set_color(CB['larvaM'], mix_hex(C['larva'], C['larvaHot'], hot_in))
        frost = ramp(t, t_freeze - 0.3, 0.8) * (1 - ramp(t, t_heat - 0.2, 0.8))
        set_color(M['y'], mix_hex(C['beeY'], '#cfe0f0', frost * 0.75))
        set_color(M['th'], mix_hex(C['thorax'], '#b9cde2', frost * 0.75))

        # ---------- the comb grows down from the ceiling, and goes at the loop
        gk = ramp(t, t_build - 0.05, 1.3, ease.out) * live
        if gk > 0.002:
            scale(CB['G'], 1, gk, 1)
        else:
            scale(CB['G'], 0)
        for i, o in enumerate(CB['honey']):
            show(o, gk > 0.002 and t > t_honey - 0.15 + 0.17 * i)
        brood_on = gk > 0.002 and t > t_babies - 0.1
        show(CB['caps'], brood_on)
        show(CB['larvae'], brood_on)
        show(CB['nursery'], gk > 0.002 and win(t, t_nurs - 0.15, T('reframe') - 0.1, 0.2, 0.2) > 0.5)

        # ---------- the wax beat: a precious flake, a big honey drop eaten, one tiny flake
        fk = pop_win(t, t_wax - 0.05, t_eat - 0.25, 0.35)
        if fk > 0.002:
            P['flake'].location = (0.95, 9.4, CUT - 0.6)
            P['flake'].rotation_euler = (0, 0, 0.15 * math.sin(t * 2.0))
            scale(P['flake'], fk * 1.15)
        else:
            scale(P['flake'], 0)
        hk = pop(t, t_eat - 0.15, 0.35) * (1 - ramp(t, T('wax', 'make') - 0.1, 0.25, ease.in_))
        eaten = ramp(t, T('wax', 'lot') - 0.1, T('wax', 'make') - T('wax', 'lot'), ease.lin)
        if hk > 0.002:
            P['honey'].location = (1.4 - 0.25 * eaten, 8.6 - 0.2 * eaten, CUT - 0.75)
            scale(P['honey'], hk * (1.0 - 0.75 * eaten))
        else:
            scale(P['honey'], 0)
        tk = pop_win(t, t_little - 0.15, T('hex', 'build') - 0.2, 0.35)

        # ---------- heroes
        def face_of(keys, t, default=1):
            a = catmull_at(keys, t - 0.04)
            b = catmull_at(keys, t + 0.04)
            dx = b[0] - a[0]
            if abs(dx) < 0.01:
                return None
            return 1 if dx > 0 else -1

        # B0: flies in, eats honey, sits on the comb, fans at the door, joins the cluster; back at P0 for the loop
        b0 = heroes[0]
        if t >= LOOP - 0.05:
            b0.set(Vector(P0) + Vector((0, 0.1 * math.sin(t * 5), 0)), 1, 1.35 * pop(t, LOOP - 0.05, 0.4), flap=1, t=t)
        elif t < t_line - 0.2:
            pos = catmull_at(b0_keys, t)
            sitting = t > t_build + 0.9
            f = face_of(b0_keys, t)
            if f is None:
                f = -1 if sitting else 1
            if not sitting:
                pos = pos + Vector((0, 0.08 * math.sin(t * 5.0), 0))
            bulge = 1 + 0.25 * eaten * (1 - ramp(t, t_little, 1.0))
            b0.abdomen.scale = (1 + 0.5 * (bulge - 1), bulge, bulge)
            for st in b0.parts[1:3]:
                st.scale = (bulge, 1, bulge)
            b0.set(pos, f, lerp(1.35, 1.0, ramp(t, 3.0, 0.9)), flap=0 if sitting else 1, t=t)
        else:
            pos = catmull_at(b0_line, t)
            f = face_of(b0_line, t)
            at_door = t > t_line + 1.0
            k = 1 - ramp(t, t_huddle - 0.1, 0.3, ease.in_)
            b0.set(pos, -1 if (at_door or f is None) else f, k, flap=0 if at_door else 1,
                   fan=at_door and t_fan - 0.15 < t < t_winter + 0.3, t=t)
        if tk > 0.002 and t < t_line - 0.2:
            P['tiny'].location = b0.root.location + Vector((-0.25, -0.6, 0.4))
            scale(P['tiny'], tk)
        else:
            scale(P['tiny'], 0)
        # B1..B3: water carriers, then fanners; two of them fan again for the reframe
        for i in range(3):
            b = heroes[i + 1]
            keys = carry_keys[i]
            a0 = keys[0][0]
            if t_air - 0.4 < t and i < 2:
                k = pop(t, t_air - 0.3 + 0.12 * i, 0.35) * live
                b.set(Vector(SLOTS[i + 2]), -1, k, fan=True, t=t + 0.07 * i)
                continue
            if t < a0 or t > t_huddle + 0.3:
                b.set((0, 0, 0), 1, 0)
                continue
            pos = catmull_at(keys, t)
            f = face_of(keys, t)
            at_door = t > keys[-1][0]
            on_comb = keys[4][0] <= t <= keys[6][0]
            if f is None:
                f = -1 if at_door else 1
            k = pop(t, a0, 0.3) * (1 - ramp(t, t_huddle - 0.05 + 0.05 * i, 0.3, ease.in_))
            if not (at_door or on_comb):
                pos = pos + Vector((0, 0.07 * math.sin(t * 5.0 + i), 0))
            b.set(pos, f, k, flap=0 if (on_comb or at_door) else 1, fan=at_door and t_fan - 0.1 < t < t_winter + 0.3,
                  t=t + 0.05 * i, drop=t < keys[4][0])

        # ---------- crowd and cluster
        for i, o in enumerate(crowd):
            k = pop(t, t_build + 0.5 + 0.25 * i, 0.35)
            k *= 1 - ramp(t, t_huddle - 0.1 + 0.08 * i, 0.3, ease.in_)
            if t > t_bees2 - 0.3:
                k = pop(t, t_bees2 - 0.2 + 0.15 * i, 0.35) * live
            k *= 1 - ramp(t, LOOP - 0.2, 0.2, ease.in_)     # gone before the comb retracts (they're not parented to it)
            vis(o, k)
        ck = pop(t, t_huddle + 0.05, 0.4) * (1 - ramp(t, t_bees2 - 0.3, 0.3, ease.in_))
        ik = pop(t, t_ball - 0.2, 0.4) * (1 - ramp(t, t_bees2 - 0.3, 0.3, ease.in_))
        qk = pop(t, t_ball - 0.05, 0.4) * (1 - ramp(t, t_bees2 - 0.3, 0.3, ease.in_))
        sh = ramp(t, t_shiver - 0.1, 0.3) * (1 - ramp(t, t_bees2 - 0.5, 0.3))
        jx = sh * 0.035 * math.sin(t * 2 * math.pi * 9.0)
        jy = sh * 0.03 * math.sin(t * 2 * math.pi * 7.0 + 1.0)
        turn = max(0.0, t - t_turns + 0.1)
        turn_e = turn if turn > 0.6 else turn * turn / 1.2
        vis(outer, ck)
        outer.location = (CLX + jx, CLY + jy, ZBEE + 0.1)
        outer.rotation_euler = (0, 0, -0.45 * turn_e)
        vis(inner, ik)
        inner.location = (CLX - jy, CLY + jx, ZBEE + 0.1)
        inner.rotation_euler = (0, 0, 0.6 * turn_e)
        bump = 1 + 0.25 * math.sin(math.pi * clamp01((t - t_queen + 0.1) / 0.5))
        queen.set(Vector((CLX - 0.05 + jy, CLY + 0.05 + jx, ZBEE + 0.45)), 1, qk * bump, t=t)
        gl = glow_k * (1 + 0.04 * math.sin(t * 6.0))
        vis(P['glow'], gl)
        vis(P['glowF'], gl)

        # ---------- circles vs hexagons
        for i, o in enumerate(P['cards']):
            vis(o, pop_win(t, T('hex', 'fit') - 0.15 + 0.2 * i, T('hex', 'hold') - 0.15, 0.35))

        # ---------- water drops: spread on the comb, then they dry
        for i, d in enumerate(P['drops']):
            k = pop(t, drop_t[i], 0.3) * (1 - ramp(t, drop_dry[i], 0.7, ease.inOut))
            vis(d, k)

        # ---------- air: arrows sweep over the comb and out of the door
        ak = max(win(t, t_fan + 0.2, t_winter + 0.2, 0.3, 0.3), win(t, t_air - 0.1, LOOP + 0.1, 0.3, 0.3))
        for i, o in enumerate(P['air']):
            path = P['air_paths'][i % 2]
            u = ((t * 0.32) + i / 6.0 + (0.08 if i % 2 else 0.0)) % 1.0
            n = len(path)
            j = min(n - 2, int(u * (n - 1)))
            (x0, y0), (x1, y1) = path[j], path[j + 1]
            env = math.sin(math.pi * u) ** 0.6
            k = ak * env
            if k > 0.05:
                o.location = (x0, y0, CUT - 0.2 + 0.01 * i)
                o.rotation_euler = (0, 0, math.atan2(y1 - y0, x1 - x0))
                scale(o, k)
            else:
                scale(o, 0)

        # ---------- the person (just like you)
        mk = pop(t, t_just - 0.15, 0.35) * live
        if mk > 0.002:
            man.root.location = (7.4, 0.0, CUT - 1.0)
            man.root.rotation_euler = (0, -0.45, 0)
            scale(man.root, 1.5 * mk)
            man.pose('cheer' if t > T('payoff', 'you') - 0.1 and t < T('reframe') else 'idle', t)
        else:
            scale(man.root, 0)

    return update, rig
