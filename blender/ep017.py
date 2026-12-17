# Episode 017 — The Camel's Hump Isn't Water. Blender build.
# A toy camel (one hump) on a sliced-open desert: dunes behind, sand strata in the cut face below. It walks a long way
# with nothing to eat (the ground scrolls under it), an X-ray window on its hump shows yellow fat, not water; the fat
# burns and the hump goes floppy. Each breath out puffs away a little water; an X-ray of the nose shows the coiled
# maze that cools the breath and catches the drops. Wind blows sand in its face: two rows of long lashes, a see-through
# third eyelid sweeping across, nostrils pinching to slits. It finally finds an oasis pool (cut open in the face too),
# drinks it down while its body swells, and the hump plumps back up: a packed lunch.
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
# The camel stands still at x = 0 (z = ZC) the whole time and faces +x; when it walks, the whole stage (ground, cut
# face, bushes, oasis) slides toward -x. Everything on the stage repeats every PER units in x and the two walks add up
# to exactly PER, so the last frame matches frame 0.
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
    sand='#f3d79b', top='#efcf8e', s1='#e6bd78', s2='#dcae69', s3='#cf9f5c', s4='#c18f51', bed='#d0a25f',
    line='#b48550', fur='#e2b06e', fur2='#d29a58', muzzle='#f0cf98', pad='#8a6142', hair='#b77d43',
    dark='#3a2418', lash='#2e1f15', lash2='#6b4a30', third='#cdeeff', nostril='#4a2e1f',
    fat='#ffd23f', fatPale='#f4e6b6', blob='#fff3a6', hide='#c8904f', muscle='#e07b6f',
    flesh='#f4b4aa', coil='#d25e6c', air='#fff4ee', warm='#ff8a3d', cool='#4fb3f0', drop='#3d9be9',
    puff='#f2f8fc', water='#5fb6ea', waterHi='#a9e0fb', wet='#c79a5e', basin='#b58a52',
    twig='#9a7652', rock='#d9c2a0', streak='#b8843f', grain='#a8742f',
)

PER = 20.0                  # the stage repeats every PER units in x
D1, D2 = 11.0, 9.0          # the two walks (D1 + D2 = PER)
ZC = CUT - 2.3              # the camel's middle plane
HS = 1.3                    # head scale
PX = 6.2                    # where the pool ends up (world x) once the camel reaches it
PZ = CUT - 1.35             # pool centre (plan)
RXP, RZP, DP = 3.0, 1.9, 2.3  # pool bowl radii and depth (elliptic paraboloid, cut by the plane z = CUT)
TAU = 2 * math.pi

RZm = lambda a: Matrix.Rotation(a, 4, 'Z')
RXm = lambda a: Matrix.Rotation(a, 4, 'X')
TR = lambda *v: Matrix.Translation(Vector(v))


def ss(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def trap(t, t0, t1, D, acc=0.45):
    """Distance along a trapezoid speed profile (D over [t0, t1]) and the normalised speed."""
    T_ = t1 - t0
    vmax = D / (T_ - acc)
    u = t - t0
    if u <= 0:
        return 0.0, 0.0
    if u >= T_:
        return D, 0.0
    if u < acc:
        return 0.5 * vmax / acc * u * u, u / acc
    if u < T_ - acc:
        return 0.5 * vmax * acc + vmax * (u - acc), 1.0
    w = T_ - u
    return D - 0.5 * vmax / acc * w * w, w / acc


def outlined(mb, pts, color, z, ink=0.06, dz=0.01):
    """A flat shape with an ink rim (the same polygon pushed out from its centre, behind)."""
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    big = []
    for x, y in pts:
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy) or 1
        big.append((x + dx / d * ink, y + dy / d * ink, z))
    mb.face(big, INK)
    mb.face([(x, y, z + dz) for x, y in pts], color)


def stadium(cx, cy, L, h, n=10):
    r = h / 2
    pts = []
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * i / n
        pts.append((cx + L / 2 - r + r * math.cos(a), cy + r * math.sin(a)))
    for i in range(n + 1):
        a = math.pi / 2 + math.pi * i / n
        pts.append((cx - L / 2 + r + r * math.cos(a), cy + r * math.sin(a)))
    return pts


class Dyn:
    """One flat n-gon whose corners are rewritten every frame (pool water). No Freestyle line."""

    def __init__(self, name, n, color):
        bm = bmesh.new()
        vs = [bm.verts.new((math.cos(TAU * i / n), 0, math.sin(TAU * i / n))) for i in range(n)]
        bm.faces.new(vs)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        self.o = kit._obj(name, me, toon(color, flat=True, name=name + 'M'), line=False, shadow=False)
        self.n = n

    def set(self, pts):
        vs = self.o.data.vertices
        for i in range(self.n):
            vs[i].co = pts[min(i, len(pts) - 1)]
        self.o.data.update()


# ---------------------------------------------------------------- the stage (slides in x)
def dune_y(x, z):
    a = ss((CUT - 7.0 - z) / 13.0)
    w = TAU * x / PER
    b = ss((CUT - 16.0 - z) / 22.0)
    return a * (1.5 + 1.3 * math.sin(w + 0.16 * z)) + b * (2.6 + 2.2 * math.sin(w + 0.11 * z + 2.0))


def L1(x):
    w = TAU * x / PER
    return -1.5 + 0.3 * math.sin(w + 0.4)


def L2(x):
    w = TAU * x / PER
    return -4.6 + 0.55 * math.sin(w + 2.0) + 0.2 * math.sin(2 * w)


def L3(x):
    w = TAU * x / PER
    return -9.0 + 0.7 * math.sin(w + 4.1) + 0.25 * math.sin(3 * w + 1)


def L4(x):
    w = TAU * x / PER
    return -15.0 + 0.6 * math.sin(w + 1.1)


def build_stage():
    import backdrop as bd
    kids = []
    X0, X1 = -100.0, 120.0
    xs = breaks((-420, X0, 10), (X0, X1, 1.0), (X1, 420, 10))
    gM = toon(C['sand'], tex=TEX('sand'), name='sandTop')
    zs = breaks((-70, -30, 4.0), (-30, CUT, 1.0))
    kids.append(sheet(xs, zs, lambda x, z: (x, dune_y(x, z), z), gM, uv=lambda x, z: (x / 10, z / 10)))
    YB = -45.0
    faceM = toon(C['bed'], tex=TEX('soil'), flat=True, name='sandFace')
    kids.append(sheet(xs, breaks((0, 1, 0.05)), lambda x, v: (x, YB * (1 - v), CUT), faceM, uv=lambda x, v: (x / 10, YB * (1 - v) / 10)))
    before = set(bpy.data.objects)
    # sand strata on the cut face (a sliced dune): bands, cross-bedding, a few pebbles; all repeat every PER
    mb = bd.MB(uv=lambda x, y, z: (x / 10, y / 10))
    mats = [toon(C[k], tex=TEX('soil'), flat=True, name='strat' + k) for k in ('top', 's1', 's2', 's3', 's4')]
    xf = breaks((-80, 100, 0.5))
    fs = [lambda x: 0.0, L1, L2, L3, L4, lambda x: YB + 1]
    for a, b in zip(xf, xf[1:]):
        for k in range(5):
            top, bot = fs[k], fs[k + 1]
            mb.face([(a, bot(a), CUT + 0.01), (b, bot(b), CUT + 0.01), (b, top(b), CUT + 0.01), (a, top(a), CUT + 0.01)], mats[k])
    kids.append(mb.obj('strata'))
    mb = bd.MB()
    for f in (L1, L2, L3, L4):
        pts = [(x, f(x)) for x in xf]
        for i in range(0, len(pts) - 1, 40):
            mb.stroke(pts[i:i + 41], 0.06, CUT + 0.02, C['line'], steps=160, round_ends=False)
    mb.stroke([(x, -0.04) for x in xf[::4]], 0.06, CUT + 0.02, '#c9a062', steps=200, round_ends=False)
    # cross-bedding: slanted thin lines inside the bands, like old buried dunes
    r = random.Random(17)
    marks = []
    for i in range(9):
        x = PER * r.random()
        k = r.randrange(1, 4)
        marks.append((x, k, 1.2 + 1.4 * r.random(), r.random()))
    pebs = []
    for i in range(14):
        x, y = PER * r.random(), -2.0 - 40 * r.random()
        if -1.0 > y > -2.4:
            continue
        rad = 0.1 + 0.16 * r.random()
        pebs.append((x, y, rad, r.randrange(999), r.choice(('#efe3cf', '#e2d3bb', '#f6ead6'))))
    for rep in range(-4, 6):
        ox = rep * PER
        for x, k, L, u in marks:
            xa = x + ox
            fa, fb = fs[k], fs[k + 1]
            for j in range(4):
                y0 = lerp(fb(xa), fa(xa), 0.2 + 0.18 * j)
                mb.stroke([(xa + j * 0.45, y0), (xa + j * 0.45 + L * 0.55, y0 + 0.08 + 0.5 * L * (0.35 + 0.2 * u))], 0.045, CUT + 0.02, C['line'], steps=6)
        for x, y, rad, sd, col in pebs:
            mb.oval(x + ox, y, CUT + 0.03, rad + 0.05, rad * 0.7 + 0.05, INK, seed=sd, wob=0.06)
            mb.oval(x + ox, y, CUT + 0.035, rad, rad * 0.7, col, seed=sd, wob=0.06)
    kids.append(mb.obj('strataLines'))
    bd._stash([o for o in bpy.data.objects if o not in before])
    # dry, leafless bushes and a few stones on the sand (nothing to eat), repeating every PER
    tw = toon(C['twig'], name='twig')
    rk = toon(C['rock'], name='rock')
    parts = []
    rr = random.Random(5)
    for rep in range(-3, 5):
        ox = rep * PER
        for bx, bz, s in ((3.0, CUT - 6.0, 1.0), (13.2, CUT - 4.6, 0.8)):
            x = bx + ox
            for k in range(6):
                a = -0.9 + 1.8 * k / 5 + 0.15 * rr.random()
                h = (0.9 + 0.5 * rr.random()) * s
                pts = [(x, 0.0, bz), (x + 0.35 * h * math.sin(a), 0.5 * h, bz + 0.15 * math.cos(k)),
                       (x + 0.8 * h * math.sin(a), 0.95 * h, bz + 0.3 * math.cos(k * 1.7))]
                parts.append(tube(pts, [0.07 * s, 0.05 * s, 0.02 * s], tw, steps=8, seg=6))
                pts2 = [pts[1], (pts[1][0] + 0.35 * h * math.sin(a + 0.8), pts[1][1] + 0.35 * h, pts[1][2])]
                parts.append(tube(pts2, [0.035 * s, 0.015 * s], tw, steps=4, seg=5))
        for sx_, sz_, sr in ((8.2, CUT - 3.4, 0.35), (16.8, CUT - 7.5, 0.5), (0.6, CUT - 8.5, 0.42)):
            parts.append(at(ball(sr, rk, sx=1.5, sy=0.6, sz=1.0, seg=12), sx_ + ox, sr * 0.25, sz_))
    kids.append(kit.join(*parts, name='bushes'))
    world = group(*kids, name='world')
    return world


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
    d1, d2 = bd.waves(71, 70), bd.waves(72, 46)
    hang(bd.curtain('dunes_far', xs, lambda x: 7.0 + 4.0 * d1(x), -260, toon('#f6e0b0', flat=True), toon('#c9a26a', flat=True), 0.3))
    hang(bd.curtain('dunes_near', xs, lambda x: 3.5 + 2.6 * d2(x), -180, toon('#f0cf8c', flat=True), toon('#b88a52', flat=True), 0.3))
    sun = bd._sun()
    sun.scale = (1.35, 1.35, 1.35)
    sky_ = dict(sun=sun, clouds=bd._clouds()[:1])
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky_


# ---------------------------------------------------------------- the oasis (on the stage, far right until the end)
def build_oasis(stage):
    import backdrop as bd
    P = {}
    ox = PX + PER                         # stage-local x of the pool centre
    g = group(name='oasis')
    g.parent = stage
    g.location = (ox, 0, PZ)
    zc = CUT - PZ                         # the cut plane in the oasis frame

    def ell(s, y, n=40):
        pts = []
        for i in range(n):
            a = TAU * i / n
            pts.append((RXP * s * math.cos(a), y, min(RZP * s * math.sin(a), zc - 0.004)))
        return pts
    mb = bd.MB()
    mb.face(ell(1.06, 0.03), INK)
    mb.face(ell(1.0, 0.05), C['wet'])
    rim = mb.obj('poolRim')
    rim.parent = g
    P['water'] = Dyn('poolWater', 40, C['water'])
    P['water'].o.parent = g
    P['ell'] = ell
    # in section: the bowl's profile on the cut face
    q = (zc / RZP) ** 2
    hw = RXP * math.sqrt(1 - q)
    dep = DP * (1 - q)
    P['hw'], P['dep'] = hw, dep
    prof = lambda x: -dep * (1 - (x / hw) ** 2)
    xs = [hw * (-1 + 2 * i / 30) for i in range(31)]
    mb = bd.MB()
    ink = [(x * 1.035, prof(x) - 0.07, zc + 0.05) for x in xs]
    ink[0], ink[-1] = (-hw * 1.035, 0.0, zc + 0.05), (hw * 1.035, 0.0, zc + 0.05)
    mb.face(ink, INK)
    mb.face([(x, prof(x), zc + 0.06) for x in xs], C['basin'])
    sec = mb.obj('poolSection')
    sec.parent = g
    P['prof'] = prof
    P['secW'] = Dyn('poolSecWater', 32, C['water'])
    P['secW'].o.parent = g
    P['secL'] = Dyn('poolSecLine', 4, C['waterHi'])
    P['secL'].o.parent = g
    P['zc'] = zc
    # palms and reeds behind the pool
    sb = bd.SB(0.07)
    for x, z, h, lean, sc in ((2.6, -3.4, 6.2, -0.08, 1.0), (-1.4, -5.4, 5.0, 0.07, 0.9), (5.0, -6.2, 4.2, 0.1, 0.8)):
        bd._palm(sb, x, z, h, lean, seed=int(x * 13 + z), s=sc)
    palms = sb.obj('oasisPalms', shadow=True)
    palms.parent = g
    reedM = toon('#6fae4a', name='reed')
    reeds = []
    for i in range(9):
        a = TAU * (0.55 + 0.4 * i / 8)
        x, z = RXP * 1.05 * math.cos(a), RZP * 1.05 * math.sin(a)
        for k in range(3):
            h = 0.7 + 0.25 * ((i * 3 + k) % 4)
            reeds.append(tube([(x + 0.1 * k, 0.0, z), (x + 0.1 * k + 0.05 * (k - 1), h * 0.6, z), (x + 0.1 * k + 0.14 * (k - 1), h, z)],
                              [0.05, 0.035, 0.01], reedM, steps=6, seg=5))
    rd = kit.join(*reeds, name='reeds')
    rd.parent = g
    P['g'] = g
    P['ox'] = ox
    return P


# ---------------------------------------------------------------- the camel
def _limb(*a, **k):
    from figures import _limb as L
    return L(*a, **k)


class Camel:
    """Origin on the ground under the middle of the body, faces +x. ~8.5 long, ~7.5 tall."""

    def __init__(self):
        from animals import Leg, eye as goggle
        fur, fur2, muz, pad = toon(C['fur'], name='camelFur'), toon(C['fur2'], name='camelFur2'), toon(C['muzzle'], name='camelMuzzle'), toon(C['pad'], name='camelPad')
        self.TC = Vector((0.0, 3.75, 0.0))
        trunk = _limb('cm_trunk', [(-2.35, 3.6, 0), (-1.5, 3.72, 0), (0.0, 3.75, 0), (1.3, 3.72, 0), (2.1, 3.8, 0)],
                      [0.72, 1.02, 1.08, 1.04, 0.82], fur, n=16, seg=26, flat=0.88)
        chest = at(ball(0.62, fur, sx=1.0, sy=1.05, sz=0.9, seg=20), 2.0, 3.35, 0)
        self.trunk = kit.join(trunk, chest, name='cm_body')
        for pl in self.trunk.data.polygons:
            pl.use_smooth = True
        # tail with a dark tuft
        tail = tube([(-2.85, 3.85, 0), (-3.1, 3.4, 0), (-3.15, 2.85, 0)], [0.1, 0.08, 0.06], fur2, steps=10, seg=8)
        tuft = at(ball(0.16, toon(C['hair'], name='hair'), sx=0.8, sy=1.4, sz=0.8, seg=12), -3.15, 2.72, 0)
        self.tail = group(tail, tuft, name='cm_tail')
        # the hump, on a pivot at its base (deflates and flops over)
        self.hump_home = Vector((-0.35, 4.55, 0))
        self.hump_mesh = at(ball(1.3, fur, sx=1.12, sy=1.05, sz=0.8, seg=32), 0, 0.35, 0)
        self.hump = group(self.hump_mesh, name='cm_hump')
        # the neck (pivot at its base) and the head at its end
        self.neck_home = Vector((1.75, 4.0, 0))
        neck = _limb('cm_neck', [(-0.25, 0.0, 0), (0.7, -0.25, 0), (1.45, 0.35, 0), (1.85, 1.45, 0), (2.0, 2.45, 0), (2.15, 2.85, 0)],
                     [0.8, 0.6, 0.48, 0.42, 0.4, 0.38], fur, n=16, seg=20, flat=0.88)
        self.head_home = Vector((2.2, 2.8, 0))
        self.head = self._head(fur, fur2, muz, goggle)
        self.neck = group(neck, self.head, name='cm_neck')
        # legs: long, with knobbly knees and wide flat pads
        self.legs = []
        for x, z, front in ((1.45, 0.55, True), (-1.55, 0.55, False), (1.45, -0.55, True), (-1.55, -0.55, False)):
            leg = Leg('cm_leg', (x, 2.9, z), 1.32, 1.3, 0.2, 0.15, fur2 if z < 0 else fur, pad, 0.3, paw_sx=1.45,
                      thigh_r=0.34 if front else 0.44)
            knee = at(ball(0.25, fur2 if z < 0 else fur, sx=1.0, sy=1.15, sz=0.9, seg=14), 0.03, 0, 0)
            knee.parent = leg.lower
            self.legs.append((leg, front, z > 0))
        sole = self.legs[0][0].sole(0, 0)
        for leg, _, _ in self.legs:
            leg.hip.y += -sole + 0.02
        self.body = group(self.trunk, self.tail, self.hump, self.neck, *[l.root for l, _, _ in self.legs], name='cm_bodyg')
        self.root = group(self.body, name='camel')
        self.pose(0.0)

    def _head(self, fur, fur2, muz, goggle):
        kids = []
        skull = at(ball(0.6, fur, sx=1.1, sy=0.92, sz=0.85, seg=28), 0, 0, 0)
        snout = _limb('cm_snout', [(0.15, -0.08, 0), (0.8, -0.24, 0), (1.32, -0.36, 0)], [0.5, 0.43, 0.37], fur, n=10, seg=20, flat=0.85)
        lip = at(ball(0.36, muz, sx=1.0, sy=0.9, sz=0.85, seg=20), 1.48, -0.4, 0)
        self.jaw = at(ball(0.24, muz, sx=1.25, sy=0.68, sz=0.9, seg=16), 1.28, -0.74, 0)
        self.jaw_home = self.jaw.matrix_basis.copy()
        kids += [skull, snout, lip, self.jaw]
        mouth = tube([(1.05, -0.64, 0.3), (1.4, -0.66, 0.28), (1.75, -0.58, 0.12)], 0.025, toon(C['dark'], flat=True, name='mouthLine'), steps=8, seg=6, shadow=False)
        kids.append(no_line(mouth))
        for sg in (1, -1):
            kids.append(at(ball(0.13, fur2, sx=0.8, sy=1.3, sz=0.6, seg=12), -0.42, 0.5, sg * 0.28))
        kids.append(at(ball(0.2, toon(C['hair'], name='hair'), sx=1.4, sy=0.7, sz=1.0, seg=14), -0.15, 0.5, 0))
        # the near eye: googly, a heavy lid, two rows of lashes, the see-through third eyelid
        ex, ey, ez = 0.12, 0.17, 0.44
        self.eye_pos = Vector((ex, ey, ez))
        e = goggle(0.21, 1, iris='#8a5a30')
        e.location = (ex, ey, ez)
        kids.append(e)
        e2 = goggle(0.21, -1, iris='#8a5a30')
        e2.location = (ex, ey, -ez)
        kids.append(e2)
        lid = at(ball(0.235, fur, sx=1.05, sy=0.62, sz=0.72, seg=18), ex - 0.01, ey + 0.13, ez - 0.02)
        kids.append(lid)
        lashM, lash2M = toon(C['lash'], flat=True, name='lash'), toon(C['lash2'], flat=True, name='lash2')
        self.lashes = []
        for row, (n, L, rr, dz, m, dy) in enumerate(((7, 0.36, 0.25, 0.1, lashM, 0.0), (6, 0.3, 0.27, 0.04, lash2M, 0.05))):
            for i in range(n):
                f = i / (n - 1)
                phi = math.radians(lerp(150, 20, f)) + (0.08 if row else 0.0)
                bx, by = ex + rr * math.cos(phi) * 0.9, ey + 0.06 + dy + rr * 0.55 * math.sin(phi)
                dx, dyv = math.cos(phi) * 0.7, 0.75 + 0.25 * math.sin(phi)
                pts = [(0, 0, 0), (dx * L * 0.5, dyv * L * 0.55, 0.02), (dx * L * 1.0 + 0.04, dyv * L * 0.85, 0.05)]
                o = no_line(no_shadow(tube(pts, [0.022, 0.016, 0.005], m, steps=8, seg=6)))
                o.location = (bx, by, ez + dz)
                kids.append(o)
                self.lashes.append((o, row))
        import backdrop as bd
        mb = bd.MB()
        th = [(-0.43 + 0.215 + 0.215 * math.cos(TAU * i / 24), 0.215 * math.sin(TAU * i / 24), 0) for i in range(24)]
        mb.face(th, toon(C['third'], flat=True, alpha=0.62, name='thirdLid'))
        mb.stroke([(-0.43 + 0.215 + 0.215 * math.cos(a), 0.215 * math.sin(a)) for a in [math.pi / 2 + math.pi * i / 10 for i in range(11)]],
                  0.03, 0.01, '#7fb9d6', steps=30)
        self.third = mb.obj('third')
        self.third.location = (ex + 0.215, ey, ez + 0.17)
        kids.append(self.third)
        # the nostril (a slit that pinches shut)
        self.nostril = at(ball(0.11, toon(C['nostril'], flat=True, name='nostril'), sx=1.6, sy=0.9, sz=0.3, seg=14, line=False, shadow=False), 1.6, -0.22, 0.3)
        self.nostril.rotation_euler = (0, -0.5, -0.35)
        self.nostril_home = self.nostril.matrix_basis.copy()
        kids.append(self.nostril)
        return group(*kids, name='cm_head')

    def pose(self, t, walk_ph=0.0, walk_k=0.0, deflate=0.0, flop=0.0, jig=0.0, neck=0.0, nod=0.0, swell=0.0,
             lash=0.0, third=0.0, shut=0.0, chew=0.0, idle=(0.0, 0.0, 0.0)):
        A = 0.3 * walk_k
        s = math.sin(walk_ph)
        Lg = 2.62
        dy = -Lg * (1 - math.cos(A * s)) + 0.04 * walk_k * abs(math.sin(walk_ph)) - 0.04 * walk_k
        self.body.matrix_basis = TR(0, dy, 0)
        self.trunk.matrix_basis = TR(*self.TC) @ Matrix.Diagonal((1 + 0.05 * swell, 1 + 0.14 * swell, 1 + 0.16 * swell, 1)) @ TR(*(-self.TC))
        hb = self.hump_home + Vector((0, 0.1 * swell, 0))
        self.hump.matrix_basis = (TR(*hb) @ RZm(0.22 * flop + jig) @ RXm(0.75 * flop) @
                                  Matrix.Diagonal((1 + 0.1 * deflate, 1 - 0.5 * deflate, 1 - 0.1 * deflate, 1)))
        for leg, front, near in self.legs:
            ph = walk_ph if near else walk_ph + math.pi
            a = A * math.sin(ph)
            sw = max(0.0, math.cos(ph))
            kn = -(0.95 if front else 0.75) * walk_k * sw
            leg.set(a + (0.0 if front else 0.02), kn)
        ib, it, ie = idle
        self.neck.matrix_basis = TR(*self.neck_home) @ RZm(neck + 0.03 * ib - 0.04 * walk_k * math.sin(2 * walk_ph))
        self.head.matrix_basis = TR(*self.head_home) @ RZm(nod - 0.6 * neck + 0.04 * it) @ Matrix.Scale(HS, 4)
        self.tail.matrix_basis = TR(-2.85, 3.85, 0) @ Matrix.Rotation(0.25 * ie, 4, 'X') @ RZm(-0.1 * ie) @ TR(2.85, -3.85, 0)
        self.jaw.matrix_basis = TR(0, 0, 0.04 * chew) @ self.jaw_home
        for o, row in self.lashes:
            k = 0.62 + 0.55 * lash if row == 0 else 1.15 * lash
            scale(o, k) if k > 0.01 else scale(o, 0)
        if third > 0.01:
            scale(self.third, third, 1, 1)
        else:
            scale(self.third, 0)
        self.nostril.matrix_basis = self.nostril_home @ Matrix.Diagonal((1 + 0.15 * shut, 1 - 0.85 * shut, 1, 1))
        return self


def build_xray_hump(cm):
    """A flat section of the hump on its near side: hide, yellow fat with pale blobs, the back muscle at the bottom."""
    import backdrop as bd
    g = group(name='xHump')
    g.parent = cm.hump
    g.location = (0, 0.35, 1.13)
    rx, ry = 1.456 * 0.9, 1.365 * 0.9
    yb = -0.6
    a0 = math.asin(max(-1.0, yb / ry))
    arc = lambda sx, sy, n=40: [(sx * math.cos(a), sy * math.sin(a)) for a in [a0 + (math.pi - 2 * a0) * i / n for i in range(n + 1)]][::-1]
    mb = bd.MB()
    outlined(mb, arc(rx, ry), C['hide'], 0.0, ink=0.07)
    mb.obj('xHumpRim').parent = g
    mb = bd.MB()
    fatM = toon(C['fat'], flat=True, name='fatM')
    inner = [(x, max(y, yb + 0.28)) for x, y in arc(rx - 0.14, ry - 0.14)]
    mb.face([(x, y, 0.022) for x, y in inner], fatM)
    xl = lambda y: (rx - 0.06) * math.sqrt(max(0.0, 1 - (y / (ry - 0.06)) ** 2))
    y0_, y1_ = yb + 0.03, yb + 0.26
    mb.face([(-xl(y0_), y0_, 0.022), (xl(y0_), y0_, 0.022), (xl(y1_), y1_, 0.022), (-xl(y1_), y1_, 0.022)], C['muscle'])
    mb.obj('xHumpFat').parent = g
    mb = bd.MB()
    r = random.Random(4)
    for x, y, rr in ((-0.55, 0.05, 0.2), (0.0, 0.3, 0.24), (0.5, 0.0, 0.2), (-0.25, -0.3, 0.17), (0.3, -0.33, 0.16), (-0.8, -0.32, 0.13),
                     (0.82, -0.3, 0.13), (-0.1, 0.72, 0.17), (0.4, 0.58, 0.14), (-0.5, 0.5, 0.14)):
        sd = r.randrange(99)
        mb.oval(x, y + 0.1, 0.0, rr + 0.03, rr * 0.85 + 0.03, '#e8b52a', seed=sd, wob=0.08, seg=16)
        mb.oval(x, y + 0.1, 0.01, rr, rr * 0.85, C['blob'], seed=sd, wob=0.08, seg=16)
        mb.oval(x - rr * 0.35, y + 0.1 + rr * 0.35, 0.02, rr * 0.25, rr * 0.18, '#ffffff', seg=8)
    blobs = mb.obj('xHumpBlobs')
    bl = group(blobs, name='xBlobs')
    bl.parent = g
    bl.location = (0, 0, 0.034)
    return dict(g=g, fatM=fatM, blobs=bl)


def build_xray_nose(cm):
    """A flat section of the snout: the coiled passages (a maze) the breath winds through, drops caught on the walls."""
    import backdrop as bd
    g = group(name='xNose')
    g.parent = cm.head
    Z = 0.5
    g.location = (0, 0, Z)
    mb = bd.MB()
    win_ = stadium(0.96, -0.3, 1.18, 0.78, n=10)
    outlined(mb, win_, C['flesh'], 0.0, ink=0.05, dz=0.012)
    path = [(0.44, -0.12), (0.6, -0.5), (0.78, -0.12), (0.96, -0.5), (1.14, -0.12), (1.32, -0.5), (1.5, -0.25)]
    mb.stroke(path, 0.15, 0.024, INK, steps=120)
    mb.stroke(path, 0.1, 0.034, C['air'], steps=120)
    for cx, cy, up in ((0.6, -0.12, 1), (0.96, -0.12, 1), (1.32, -0.14, 1), (0.78, -0.5, -1), (1.14, -0.5, -1)):
        pts = []
        for i in range(30):
            u = i / 29
            a = TAU * 1.7 * u + (0 if up > 0 else math.pi)
            rr = 0.11 * (1 - 0.8 * u)
            pts.append((cx + rr * math.cos(a), cy + up * 0.02 + rr * math.sin(a) * 0.9))
        mb.stroke(pts, 0.03, 0.044, C['coil'], steps=60)
    mb.obj('xNosePanel').parent = g
    dots = []
    for i in range(7):
        m = toon(C['warm'], flat=True, name=f'breathDot{i}')
        d = no_line(no_shadow(ball(0.05, m, sz=0.3, seg=10)))
        d.parent = g
        dots.append((d, m))
    drops = []
    for x, y in ((0.52, -0.32), (0.7, -0.3), (0.88, -0.28), (1.06, -0.32), (1.24, -0.28), (1.42, -0.36)):
        mbd = bd.MB()
        mbd.oval(0, 0, 0.0, 0.07, 0.09, INK, seg=12)
        mbd.oval(0, 0, 0.01, 0.05, 0.07, C['drop'], seg=12)
        mbd.oval(-0.015, 0.02, 0.018, 0.015, 0.02, '#ffffff', seg=8)
        o = mbd.obj('caught')
        o.parent = g
        o.location = (x, y, 0.06)
        drops.append(o)
    pl = []
    for i in range(1, len(path)):
        pl.append(math.dist(path[i - 1], path[i]))
    return dict(g=g, path=path, seg=pl, dots=dots, drops=drops)


def along(path, seg, u):
    tot = sum(seg)
    d = clamp01(u) * tot
    for i, L in enumerate(seg):
        if d <= L or i == len(seg) - 1:
            k = clamp01(d / L)
            (x0, y0), (x1, y1) = path[i], path[i + 1]
            return lerp(x0, x1, k), lerp(y0, y1, k)
        d -= L


def build_puffs(cm):
    """Breath clouds leaving the nostril (head frame), each with a little blue drop of lost water."""
    pM = toon(C['puff'], name='puff')
    dM = toon(C['drop'], name='puffDrop')
    out = []
    for i in range(4):
        p = ball(0.32, pM, sx=1.25, sy=0.9, sz=0.8, seg=16)
        p.parent = cm.head
        d = no_shadow(ball(0.1, dM, sx=0.9, sy=1.25, sz=0.6, seg=10))
        d.parent = cm.head
        out.append((p, d))
    return out


def build_sand():
    """Wind-blown sand: bundles of tapered streaks with grains, drifting toward -x."""
    import backdrop as bd
    out = []
    r = random.Random(11)
    for i in range(22):
        mb = bd.MB()
        L = 1.2 + 1.0 * r.random()
        for k in range(3):
            dy = (k - 1) * 0.16
            l = L * (1 - 0.25 * abs(k - 1))
            mb.stroke([(0.2 * abs(k - 1), dy), (l * 0.5, dy + 0.05), (l, dy)], 0.075, 0.0, C['streak'], taper=0.85, steps=12)
        for k in range(4):
            mb.oval(L * (0.15 + 0.25 * k) + 0.1, -0.25 + 0.5 * r.random(), 0.01, 0.045, 0.045, C['grain'], seg=8)
        o = mb.obj('sand')
        y = 4.2 + 4.6 * r.random() if i % 2 else 0.6 + 8.4 * r.random()
        out.append((o, -6.0 + 22 * r.random(), y, ZC + (1.6 if i % 3 else -1.4) + 0.3 * r.random(), 8 + 4 * r.random()))
    return out


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')
    E0, E1 = T('energy', 'need') - 0.05, T('energy', 'eat') + 0.45
    W0, W1 = T('payoff') + 0.1, T('payoff', 'water') + 0.05

    # head (world, upright): about (3.95, 6.8); eye (4.07, 6.97); nostril (5.55, 6.58)
    rig = CameraRig()
    key = rig.key
    HOOK = cam(1.3, 3.2, 11.4, 6)
    WIDE = cam(1.3, 3.6, 12.6, 6)
    key(0, 0.01, HOOK)
    key(T('energy') - 0.1, 1.0, cam(1.3, 3.4, 12.2, 6))
    key(T('fat', 'store') - 0.15, 1.1, cam(1.4, 4.3, 10.0, 10))
    key(T('t_fat') - 0.25, 1.0, WIDE)
    key(T('breath', 'time') + 0.3, 1.1, cam(4.3, 5.2, 7.4, 6))
    key(T('nose', 'nose') - 0.2, 1.1, cam(5.1, 6.75, 4.2, 2))
    key(T('t_nose') - 0.25, 1.0, WIDE)
    key(T('sand', 'face') - 0.6, 1.1, cam(4.6, 5.9, 6.4, 4))
    key(T('lids', 'two') - 0.4, 1.1, cam(4.45, 7.15, 3.4, 2))
    key(T('lids', 'nostrils') - 0.35, 1.0, cam(5.1, 6.85, 3.9, 2))
    key(T('t_lids') - 0.25, 1.0, WIDE)
    key(T('payoff', 'water') - 0.3, 1.2, cam(3.4, 2.7, 13.5, 10))
    key(T('reframe') - 0.05, 1.1, cam(1.2, 3.9, 10.8, 8))
    key(LOOP - 0.15, 0.8, HOOK)

    world = build_stage()
    sky_ = dict(sun=None, clouds=[])
    try:
        if os.environ.get('EP_BARE'):
            raise RuntimeError('bare mode')
        sky_ = build_far()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print('[ep017] far scenery not used:', repr(e))
    O = build_oasis(world)
    cm = Camel()
    cm.root.location = (0, 0, ZC)
    XH = build_xray_hump(cm)
    XN = build_xray_nose(cm)
    puffs = build_puffs(cm)
    sand = build_sand()
    fatCol = XH['fatM']

    STRIDE = 4 * 2.62 * math.sin(0.3)
    nod_p, tail_p, chew_p = duration / 19, duration / 13, duration / 60

    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = 1 - ramp(t, LOOP, 0.3, ease.in_)
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 45
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * 0.3

        # ---------- wind and sand
        gust = win(t, T('hook', 'plenty') - 0.1, T('hook', 'and') + 0.3, 0.3, 0.5)
        storm = win(t, T('sand', 'wind') - 0.15, T('t_lids') + 0.2, 0.4, 0.6)
        sk = max(gust * 0.55, storm)
        sky(mix_hex('#7cc3ee', '#c9b48a', storm * 0.55), mix_hex('#fde6b8', '#f2d29a', storm * 0.6))
        tint('#f0c890', 0.18 * storm)
        for i, (o, x0, y0, z0, sp) in enumerate(sand):
            if sk * (1.0 if i < 12 or storm > 0.3 else 0.0) < 0.02:
                scale(o, 0)
                continue
            x = 16.0 - ((16.0 - x0 + sp * t) % 24.0)
            o.location = (x, y0 + 0.15 * math.sin(t * 3 + i), z0)
            scale(o, sk)

        # ---------- the walks: the stage slides under the camel
        d1, v1 = trap(t, E0, E1, D1)
        d2, v2 = trap(t, W0, W1, D2)
        world.location = (-(d1 + d2), 0, 0)
        walk_k = max(v1, v2)
        walk_ph = TAU * (d1 + d2) / STRIDE

        # ---------- the hump: fat, burnt, floppy; plumps back up for the packed lunch
        burn = ramp(t, T('fat', 'burn') - 0.1, T('fat', 'floppy') - T('fat', 'burn') + 0.1, ease.inOut)
        plump = pop(t, T('reframe', 'hump') - 0.1, 0.6)   # re-inflate as the X-ray comes back, so it faces the camera
        deflate = burn * (1 - plump)
        f0 = T('fat', 'floppy') - 0.15
        flop = ramp(t, f0, 0.45, ease.outBack) * (1 - plump)
        u = t - f0
        jig = 0.22 * math.sin(u * 13) * math.exp(-u * 2.6) if u > 0 else 0.0
        if 0 < t - T('reframe', 'packed') < 1.5:
            v = t - T('reframe', 'packed')
            jig += 0.1 * math.sin(v * 14) * math.exp(-v * 3.0)
        if walk_k > 0:
            jig += 0.04 * walk_k * math.sin(2 * walk_ph) * (1 + deflate)
        xr = max(pop_win(t, T('fat', 'fat') - 0.1, T('t_fat') + 0.9, 0.4),
                 pop_win(t, T('reframe', 'hump') - 0.1, LOOP, 0.4)) * live
        scale(XH['g'], xr) if xr > 0.002 else scale(XH['g'], 0)
        full = 1 - burn + plump * burn
        set_color(fatCol, mix_hex(C['fatPale'], C['fat'], full))
        if xr > 0.002:
            scale(XH['blobs'], 0.3 + 0.7 * full)

        # ---------- drinking: neck down, body swells, pool level drops
        dr0, dr1 = T('payoff', 'drink') - 0.45, T('payoff', 'minutes') + 0.6
        down = win(t, dr0, T('reframe') + 0.2, 0.6, 0.7)
        sip = T('payoff', 'drink') - 0.05
        lvl = ramp(t, sip, dr1 - sip, ease.inOut)
        swell = lvl * (1 - ramp(t, T('reframe', 'it') - 0.1, LOOP - T('reframe', 'it') + 0.1, ease.inOut))
        gulp = 0.03 * math.sin((t - sip) * 9) * win(t, sip, dr1, 0.2, 0.2)

        # ---------- the face: lashes grow, the third lid sweeps, nostrils pinch shut
        lash = ramp(t, T('lids', 'two') - 0.1, 0.5, ease.outBack) * live
        third = 0.0
        for c0 in (T('lids', 'see') - 0.05, T('lids', 'eyelid') + 0.05):
            third = max(third, win(t, c0, c0 + 0.75, 0.25, 0.3))
        shut = win(t, T('lids', 'close') - 0.12, T('t_lids', 'shield') + 0.6, 0.2, 0.3)

        cm.pose(t, walk_ph=walk_ph, walk_k=walk_k, deflate=deflate, flop=flop, jig=jig,
                neck=-1.42 * down, nod=-0.25 * down + gulp, swell=swell, lash=lash, third=third, shut=shut,
                chew=math.sin(TAU * t / chew_p) * (1 - down),
                idle=(math.sin(TAU * t / nod_p), math.sin(TAU * t / nod_p * 1.0 + 1.3), math.sin(TAU * t / tail_p)))

        # ---------- breath puffs (with a drop of lost water each) out of the nostril
        b0, b1 = T('breath', 'breathe') - 0.1, T('nose') + 0.2
        e0 = T('nose', 'escape') - 0.3
        for i, (p, d) in enumerate(puffs):
            k = 0.0
            if b0 < t < b1:
                ph = (t - b0) / 1.1 - i * 0.25
                cyc = ph % 1.0 if ph > 0 else -1
            elif e0 < t < e0 + 2.0:
                ph = (t - e0) / 1.3 - i * 0.22
                cyc = ph if 0 < ph < 1 else -1
            else:
                cyc = -1
            if cyc >= 0:
                k = math.sin(math.pi * min(1.0, cyc * 1.15)) if cyc < 0.87 else 0.0
                p.location = (1.9 + 1.1 * cyc, -0.3 - 0.35 * cyc + 0.1 * (i % 2), 0.35)
                scale(p, max(0.001, (0.45 + 0.9 * cyc) * k))
                dk = k * (b0 < t < b1) * ramp(t, T('breath', 'lose') - 0.2, 0.3)
                if dk > 0.05:
                    d.location = (1.9 + 1.1 * cyc, -0.3 - 0.35 * cyc + 0.1 * (i % 2), 0.35 + 0.3 * (0.45 + 0.9 * cyc))
                    scale(d, dk)
                else:
                    scale(d, 0)
            else:
                scale(p, 0)
                scale(d, 0)

        # ---------- X-ray of the nose: breath winds through the maze, cools, leaves its water on the walls
        nk = pop_win(t, T('nose', 'nose') - 0.05, T('t_nose') + 0.4, 0.4)
        scale(XN['g'], nk) if nk > 0.002 else scale(XN['g'], 0)
        flow = win(t, T('nose', 'maze') - 0.2, T('t_nose') + 0.2, 0.2, 0.2)
        coolk = ramp(t, T('nose', 'cools') - 0.1, 0.6)
        for i, (dot, m) in enumerate(XN['dots']):
            u_ = ((t * 0.55) + i / len(XN['dots'])) % 1.0
            if flow * nk > 0.05:
                x, y = along(XN['path'], XN['seg'], u_)
                dot.location = (x, y, 0.09)
                scale(dot, flow, flow, 1)
                set_color(m, mix_hex(C['warm'], C['cool'], clamp01(u_ * 1.6) * coolk + (1 - coolk) * 0.0))
            else:
                scale(dot, 0)
        for i, o in enumerate(XN['drops']):
            k = pop(t, T('nose', 'catches') - 0.1 + 0.16 * i, 0.3) * nk
            scale(o, k) if k > 0.01 else scale(o, 0)

        # ---------- the oasis: slides in on the second walk, the pool goes down as the camel drinks
        ok_ = (1.0 if t > W0 - 0.2 else 0.0) * live
        if ok_ > 0.002:
            scale(O['g'], ok_)
            s = math.sqrt(max(0.02, 1 - 0.78 * lvl))
            O['water'].set(O['ell'](s, 0.07))
            yw = -0.04 - 0.62 * O['dep'] * lvl
            hw, dep, prof, zc = O['hw'], O['dep'], O['prof'], O['zc']
            xw = hw * math.sqrt(max(0.0, 1 - (-yw) / dep))
            pts = [(-xw + 2 * xw * i / 31, prof(-xw + 2 * xw * i / 31), zc + 0.07) for i in range(32)]
            pts[0] = (-xw, yw, zc + 0.07)
            pts[-1] = (xw, yw, zc + 0.07)
            O['secW'].set(pts)
            O['secL'].set([(-xw, yw - 0.04, zc + 0.08), (xw, yw - 0.04, zc + 0.08), (xw, yw + 0.04, zc + 0.08), (-xw, yw + 0.04, zc + 0.08)])
        else:
            scale(O['g'], 0)

    return update, rig
