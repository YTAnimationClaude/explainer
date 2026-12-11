# Episode 002 — The Beaver's Front Door (the beaver lodge), Blender build.
# One continuous cutaway diorama of a pond: the cut runs along the stream, so the section shows the water,
# the lodge (chamber, tunnel, underwater door), the dam and the pantry. Every animation is a pure function
# of time, keyed to words of the narration through T(line_id, word).
#
# Authoring space as in episode 1: x right, y up, z toward the camera, cutaway plane z = CUT.
# Depth order on the cut face (front to back): decals +0.03 .. sections +0.02 .. soil face 0 .. ice -0.01 .. water -0.02.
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
    grass='#a9d47f', grassDark='#6fae4e', snow='#f3f7fb', autumnGrass='#cfcf86',
    soil='#99603b', silt='#5e3d26', crack='#4b2d1b',
    water='#7fc6ee', waterTop='#b4e2f8', ice='#e9f7ff', iceEdge='#9fd0ee',
    lodge='#94603a', lodgeCut='#8a5734', lodgeIn='#6b4529', bed='#e3bd84', stick='#a87443', stickDark='#7a4e2b', endGrain='#e2bd88',
    plaster='#6f5a49', frost='#d6dde2', mudPatch='#6d472c',
    dam='#97663d', damMud='#7b5233', stone=['#b9b2a8', '#a7a096', '#cfc8bd'],
    leaf='#8cc45e', leaf2='#79b552', autumn='#f2a03c', autumn2='#e2703a', pine='#3f8f5a', pine2='#4fa266', pine3='#62b475', trunk='#8a5a35',
    hill1='#8fc46c', hill2='#a5d083', hill3='#bddfa1', hill4='#cfe7bd', hillInk='#4e6e3a', far='#c5bce0', far2='#d9d3ee',
    stale='#8fbf3a', reed='#7aa84e', cattail='#7a4b2b',
)
SKY = dict(day=('#8ed0f4', '#e6f6fc'), winter=('#a9c3da', '#eef3f8'), autumn=('#93c6ec', '#fbe6c8'), dusk=('#7d8fc7', '#f6c9a8'))

# ---------------------------------------------------------------- the land
BED = -4.6        # pond floor
W0, W1 = -2.6, -1.0   # pond level before / after the dam
D1 = -4.0         # downstream level after the dam
ICE = 1.4         # ice thickness
LX = -11.0        # lodge centre
RB, LH = 7.4, 8.0  # lodge base radius, height (top at BED + LH = 3.4)
CF, CHH, CRX, CRZ = -0.4, 2.2, 3.0, 2.5   # chamber floor, height, half width, half depth
DX = 13.0         # dam centre
DT = -0.5         # dam crest
TW = 1.3          # tunnel width


def _ss(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def g(x):
    """Ground height along the stream (and at the cut)."""
    if x <= -24:
        return 0.0
    if x <= -17:
        return BED * _ss((x + 24) / 7)
    if x <= 16:
        return BED
    if x <= 22:
        return lerp(BED, -4.2, _ss((x - 16) / 6))
    if x <= 40:
        return -4.2
    if x <= 46:
        return lerp(-4.2, 0.0, _ss((x - 40) / 6))
    return 0.0


def h(x, z):
    """Ground height anywhere: the stream valley runs along x and closes at the back bank (z = -9 .. -13)."""
    return lerp(g(x), 0.0, _ss((-9 - z) / 4)) if z < -9 else g(x)


def lodge_r(y):
    """Radius of the lodge's outside at height y."""
    s = clamp01((y - BED) / LH) ** (1 / 0.95)
    return RB * max(0.0, math.cos(math.asin(min(1.0, s)))) ** 0.75


def lodge_y(r):
    """Height of the lodge's outside at radius r from its axis."""
    c = clamp01(r / RB) ** (1 / 0.75)
    return BED + LH * math.sin(math.acos(c)) ** 0.95


def outline(a):
    """Lodge section outline, a in [0, pi]: right base -> top -> left base."""
    c, s = math.cos(a), math.sin(a)
    return (LX + RB * math.copysign(abs(c) ** 0.75, c), BED + LH * s ** 0.95)


def tunnel_centre():
    return [(LX + 1.5, CF + 0.6), (LX + 1.5, CF - 0.5), (LX + 2.3, -1.6), (LX + 3.6, -2.75), (LX + 5.4, -3.5), (LX + 7.4, -3.8), (LX + 9.2, -3.8)]


def offset_walls(pts, w, steps=60):
    c = kit._catmull(pts, steps)
    up, lo = [], []
    n = len(c)
    for i, (x, y) in enumerate(c):
        ax, ay = c[max(0, i - 1)]
        bx, by = c[min(n - 1, i + 1)]
        dx, dy = bx - ax, by - ay
        d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d * w / 2, dx / d * w / 2
        up.append((x + nx, y + ny))
        lo.append((x - nx, y - ny))
    # moving down-right the left normal points up-right: `up` is the roof side, `lo` the floor side
    return c, up, lo


def inside_lodge(x, y):
    return BED - 0.01 <= y <= lodge_y(abs(x - LX)) and abs(x - LX) <= RB


def clip_wall(wall):
    """Keep the part of a wall polyline between the chamber floor (y <= CF) and the lodge outline; end points exact."""
    out = []
    for i in range(len(wall) - 1):
        (x0, y0), (x1, y1) = wall[i], wall[i + 1]
        if y0 > CF >= y1:                                   # crossing the floor line: start here
            k = (y0 - CF) / (y0 - y1)
            out = [(lerp(x0, x1, k), CF)]
        if out and y1 <= CF:
            if inside_lodge(x1, y1):
                out.append((x1, y1))
            else:                                           # crossing the outline: bisect the exit point
                a, b = (x0, y0), (x1, y1)
                for _ in range(30):
                    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                    if inside_lodge(*m):
                        a = m
                    else:
                        b = m
                out.append(a)
                break
    return out


def point_in(poly, x, y):
    ins = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            ins = not ins
    return ins


# ---------------------------------------------------------------- mesh helpers
def rot(o, x=0.0, y=0.0, z=0.0):
    o.rotation_mode = 'ZYX'
    o.rotation_euler = (x, y, z)
    return o


def half_lathe(profile, mat, seg=32, name='half', **kw):
    """Spin [(r, y)] (bottom to top) over the back half only (z <= 0): the front is cut away."""
    bm = bmesh.new()
    lay = bm.loops.layers.uv.new('UVMap')
    rings = []
    for r, y in profile:
        rings.append([bm.verts.new((r * math.cos(math.pi * i / seg), y, -r * math.sin(math.pi * i / seg))) for i in range(seg + 1)])
    for j, (a, b) in enumerate(zip(rings, rings[1:])):
        for i in range(seg):
            f = bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
            for loop, (u, v) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                loop[lay].uv = (u / seg * 4.0, profile[min(v, len(profile) - 1)][1] / 2.5)
            f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return kit._obj(name, me, mat, **kw)


def stick_obj(p, d, L, r, mat, seg=7):
    """A stick (cylinder) centred at p along direction d."""
    o = cyl(r, r * 1.08, L, mat, seg=seg)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 1, 0)).rotation_difference(Vector(d).normalized())
    o.location = p
    return o


def ellipse_pts(cx, cy, rx, ry, n=24, wob=0.0, seed=0):
    r = random.Random(seed)
    ph = r.random() * 6
    return [(cx + rx * (1 + wob * math.sin(3 * a + ph)) * math.cos(a), cy + ry * (1 + wob * math.sin(3 * a + ph)) * math.sin(a))
            for a in (2 * math.pi * i / n for i in range(n))]


def oriented_disc(center, normal, rx, ry, mat, z_lift=0.0, **kw):
    """A flat oval facing `normal`, centred at `center`."""
    pts = [(x, y, 0.0) for x, y in ellipse_pts(0, 0, rx, ry, 28)]
    o = poly(pts, mat, **kw)
    n = Vector(normal).normalized()
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(n)
    o.location = Vector(center) + n * z_lift
    return o


# ---------------------------------------------------------------- the stage
def build_stage(R):
    out = {}
    grassM = toon(C['grass'], tex=TEX('grass'), name='grass')
    xs = breaks((-340, -60, 8), (-60, 60, 1.0), (60, 260, 8), extra=(-24, -17, 16, 22, 40, 46))
    zs = breaks((-24, -13, 1.0), (-13, CUT, 0.5))
    out['ground'] = sheet(xs, zs, lambda x, z: (x, h(x, z), z), grassM, uv=lambda x, z: (x / 7, z / 7))
    # the far field has no ink: it lies a hair above the near ground and covers the near ground's back edge
    zf = breaks((-170, -22, 8))
    xf = breaks((-340, 260, 8))
    out['far'] = sheet(xf, zf, lambda x, z: (x, h(x, z) + 0.05, z), grassM, uv=lambda x, z: (x / 7, z / 7), line=False)
    YB = -60.0
    soilM = toon(C['soil'], tex=TEX('soil'), flat=True)
    vs = breaks((0, 1, 0.04))
    out['face'] = sheet(xs, vs, lambda x, v: (x, YB + (g(x) - YB) * v, CUT), soilM, uv=lambda x, v: (x / 8, (YB + (g(x) - YB) * v) / 8))
    out['grassM'] = grassM
    return out


def dress_soil():
    """Soil layers, pebbles, roots and worms in the cut face (episode 1's dressing, pointed at this land)."""
    import backdrop as bd
    lodge_poly = [outline(math.pi * i / 40) for i in range(41)]

    def free(x, y, pad=0.0):
        if y > g(x) - pad:
            return False
        return True
    bd.surf = g
    bd.soil_free = free
    before = set(bpy.data.objects)
    X0, X1 = -112.0, 70.0
    bd._layers(-345.0, 265.0)
    bd._pebbles(X0, X1, -40.0)
    bd._roots(X0, X1)
    bd._worms(X0, X1)
    # top of the cut: a grass band on dry land, a dark silt band under the pond
    mb = bd.MB()
    z = CUT + 0.05
    x = X0
    step = 0.25
    r = random.Random(13)
    grassBand = toon(C['grassDark'], flat=True, name='grassBand')
    while x < X1:
        a, b = x, x + step
        wet = g(a) < W0 + 0.6 and g(b) < W0 + 0.6
        col = C['silt'] if wet else grassBand
        d0, d1 = 0.22 + 0.06 * math.sin(a * 1.7), 0.22 + 0.06 * math.sin(b * 1.7)
        if not wet:
            d0 += 0.1 * r.random()
        mb.face([(a, g(a) - d0 - 0.06, z), (b, g(b) - d1 - 0.06, z), (b, g(b) + 0.01, z), (a, g(a) + 0.01, z)], INK)
        mb.face([(a, g(a) - d0, z + 0.01), (b, g(b) - d1, z + 0.01), (b, g(b) + 0.01, z + 0.01), (a, g(a) + 0.01, z + 0.01)], col)
        x = b
    mb.obj('fringe')
    # grass tufts along the dry cut edge
    mb = bd.MB()
    x = X0
    while x < X1:
        if g(x) > W1 + 0.3:
            bd.tuft(mb, x, g(x), CUT - 0.12 - 0.5 * r.random(), 0.42 + 0.3 * r.random(), r, dry=False)
        x += 1.3 + 2.4 * r.random()
    mb.obj('tufts')
    bd._stash([o for o in bpy.data.objects if o not in before])
    return grassBand


def build_forest(R):
    """Hills, pines, leafy trees, bushes, reeds, sky things. Returns handles for the seasons."""
    import backdrop as bd
    before = set(bpy.data.objects)
    mats = {}
    far = group(name='far')
    far.location = (0, 0, bd.ZH)
    bd._drive(far, 'rotation_euler', 0, f'{bd.PHI}*clamp((0.5236-atan2(cy-ty,cz-tz))/0.3142,0,1.2)')

    def hang(o):
        o.parent = far
        o.location = (0, 0, -bd.ZH)
        return o
    hill_ink = toon(C['hillInk'], flat=True, name='hillInk')
    w = [bd.waves(i + 40, 70 + i * 20, 3) for i in range(5)]
    layers = [('hill1', -58, -1.2, 1.6, 2.0), ('hill2', -70, -3.6, 2.2, 2.0), ('hill3', -105, -8.0, 3.0, 3.0), ('hill4', -150, -13.0, 3.4, 4.0)]
    for i, (key, z, base, amp, step) in enumerate(layers):
        m = toon(C[key], flat=True, name=key)
        mats[key] = m
        xs = breaks((-520 - i * 80, 420 + i * 80, step))
        crest = (lambda ww, b, a: (lambda x: b + a * ww(x)))(w[i], base, amp)
        hang(bd.curtain(key, xs, crest, z, m, hill_ink, 0.16 + 0.05 * i))
        # a line of pines standing on the crest (flat cut-outs with an ink rim)
        mb = bd.MB()
        r = random.Random(60 + i)
        pm = toon(C['pine'] if i < 2 else '#6aa77e', flat=True, name=f'pineFlat{i}')
        mats[f'pineFlat{i}'] = pm
        x = xs[0]
        while x < xs[-1]:
            if r.random() < 0.55:
                th = (2.2 + 2.6 * r.random()) * (1 + i * 0.45)
                tw = th * 0.42
                y0 = crest(x) - 0.3 * (1 + i)
                lw = 0.12 * (1 + i * 0.6)
                mb.face([(x - tw - lw, y0, z + 0.02), (x + tw + lw, y0, z + 0.02), (x, y0 + th + lw * 2, z + 0.02)], hill_ink)
                mb.face([(x - tw, y0 + lw, z + 0.03), (x + tw, y0 + lw, z + 0.03), (x, y0 + th, z + 0.03)], pm)
            x += (1.6 + 2.2 * r.random()) * (1 + i * 0.5)
        hang(mb.obj(f'pineline{i}'))
    lift = lambda x: 6 * bd._ss((-60 - x) / 160)
    xs = breaks((-760, 640, 3.0))
    zig = lambda x, s: 3.0 * abs(((x + s) / 9.0) % 2 - 1) + 1.6 * abs(((x + s) / 3.7) % 2 - 1)
    m1 = bd._peaks(11, -780, 660, 62, 8, 18, 46, -52, lift)
    m2 = bd._peaks(12, -780, 660, 80, 10, 24, 60, -54, lift)
    hang(bd.curtain('mtn_front', xs, m1, -340, bd.P['mtn'], bd.P['inkFar'], 0.62, snow=lambda x: -40.5 + lift(x) + zig(x, 0), snowM=bd.P['snow']))
    hang(bd.curtain('mtn_back', xs, m2, -372, bd.P['mtn2'], bd.P['inkFar'], 0.66, snow=lambda x: -36.0 + lift(x) + zig(x, 5), snowM=bd.P['snow']))

    # near trees: pines and leafy trees behind the back bank, bushes along it
    sb = bd.SB(0.07)
    r = random.Random(17)
    leafM = [toon(C['leaf'], name='leafA'), toon(C['leaf2'], name='leafB')]
    mats['leaf'] = leafM
    pineM = [toon(C['pine'], name='pineA'), toon(C['pine2'], name='pineB'), toon(C['pine3'], name='pineC')]
    trunkM = toon(C['trunk'])
    spots = []
    for _ in range(140):
        x, z = -110 + 220 * r.random(), -16 - 34 * r.random() ** 1.3
        if any(math.hypot(x - a, (z - b) * 1.6) < 3.6 for a, b in spots):
            continue
        spots.append((x, z))
        y0 = h(x, z)
        if r.random() < 0.62:
            H = 5.5 + 4.5 * r.random()
            sb.lathe([(0.35, 0), (0.3, H * 0.3)], trunkM, seg=10, at=(x, y0 - 0.1, z))
            for k in range(3):
                rb_ = H * (0.34 - k * 0.07)
                yb = y0 + H * (0.22 + k * 0.22)
                ht = H * (0.42 - k * 0.04)
                sb.lathe([(0, 0), (rb_, 0), (rb_ * 0.92, ht * 0.08), (0.0, ht)], pineM[(k + int(x)) % 3], seg=14, at=(x, yb, z))
        else:
            H = 3.2 + 2.2 * r.random()
            sb.tube([(x, y0 - 0.1, z), (x + 0.2, y0 + H * 0.5, z), (x - 0.1, y0 + H, z)], [0.38, 0.3, 0.22], trunkM, seg=10, steps=8)
            m = leafM[r.randrange(2)]
            for dx, dy, s in ((0, 0, 1.0), (-1.1, -0.6, 0.72), (1.1, -0.5, 0.7)):
                sb.bun(2.2 * s, 2.0 * s, 2.0 * s, m, at=(x + dx, y0 + H - 0.4 + dy, z + 0.3), seg=16)
    # bushes along the back bank, clear of the action
    for i in range(36):
        x = -60 + i * 3.4 + r.random() * 1.5
        z = -13.4 - r.random() * 1.6
        if -26 < x < 18 and r.random() < 0.4:
            continue
        rad = 1.1 + 0.7 * r.random()
        sb.bun(rad * 1.2, rad, rad, leafM[i % 2], at=(x, h(x, z), z), seg=16)
    sb.obj('forest')
    # reeds and cattails on the left bank and the far right bank (inside the valley, out of the action)
    sb = bd.SB(0.035)
    reedM, tailM = toon(C['reed']), toon(C['cattail'])
    for cx, cz, n in ((-22.2, -6.5, 7), (-23.0, -2.0, 6), (-21.6, 1.2, 5), (41.5, -4.0, 7), (42.2, 1.0, 6)):
        for k in range(n):
            x, z = cx + (r.random() - 0.5) * 1.6, cz + (r.random() - 0.5) * 1.4
            y0 = h(x, z) - 0.05
            H = 2.2 + 1.6 * r.random()
            lean = (r.random() - 0.5) * 0.5
            sb.tube([(x, y0, z), (x + lean * 0.5, y0 + H * 0.6, z), (x + lean, y0 + H, z)], [0.07, 0.06, 0.04], reedM, seg=6, steps=6)
            if k % 2 == 0:
                sb.lathe([(0.0, 0.0), (0.16, 0.12), (0.17, 0.6), (0.0, 0.75)], tailM, seg=10, at=(x + lean * 0.8, y0 + H * 0.82, z))
    sb.obj('reeds')
    sky = dict(sun=bd._sun(), moon=bd._moon(), clouds=bd._clouds(), stars=bd._stars())
    bd._stash([o for o in bpy.data.objects if o not in before])
    sky['mats'] = mats
    return sky


# ---------------------------------------------------------------- the lodge
def build_lodge(R):
    L = {}
    g_ = group(name='lodge')
    g_.location = (LX, BED, 0)          # pivot at the pond floor so it can grow out of the water
    L['g'] = g_

    def add_(o, world=True):
        if world:
            o.location = (o.location[0] - LX, o.location[1] - BED, o.location[2])
        o.parent = g_
        return o
    # the outside (back half), textured with woven sticks
    prof = []
    for i in range(25):
        a = (math.pi / 2) * i / 24
        prof.append((RB * math.cos(a) ** 0.75 if i < 24 else 0.0, LH * math.sin(a) ** 0.95))
    outM = toon(C['lodge'], tex=TEX('sticks'), name='lodgeOut')
    shell = half_lathe(prof, outM, seg=36, name='lodge_shell')
    shell.location = (0, 0, CUT - 0.01)
    add_(shell, world=False)
    # sticks on the outside
    stM, stD = toon(C['stick'], name='stickA'), toon(C['stickDark'], name='stickB')
    sticks = []
    r = random.Random(5)
    for i in range(190):
        a = 0.04 + 1.42 * r.random() ** 0.85
        th = 0.06 + (math.pi - 0.12) * r.random()
        rr, yy = RB * math.cos(a) ** 0.75, LH * math.sin(a) ** 0.95
        p = Vector((rr * math.cos(th), yy, CUT - 0.01 - rr * math.sin(th)))
        nrm = Vector((math.cos(a) * math.cos(th), math.sin(a) * 1.3, -math.cos(a) * math.sin(th))).normalized()
        t1 = nrm.cross(Vector((0, 1, 0)))
        if t1.length < 1e-3:
            t1 = Vector((1, 0, 0))
        t1.normalize()
        t2 = nrm.cross(t1)
        ang = r.random() * math.pi
        d = t1 * math.cos(ang) + t2 * math.sin(ang) * 0.8
        L_ = 1.4 + 2.2 * r.random()
        rad = 0.08 + 0.07 * r.random()
        if p.z + abs(d.z) * L_ / 2 > CUT - 0.05:     # keep sticks behind the cut plane
            continue
        sticks.append(stick_obj(p + nrm * rad * 0.35, d, L_, rad, stM if i % 3 else stD))
    stick_mesh = kit.join(*sticks, name='lodge_sticks')
    add_(stick_mesh, world=False)
    L['sticks'] = stick_mesh
    # chamber (back half of an ellipsoid, seen from inside), and its floor of wood shavings
    chprof = [(CRX * math.cos(b), CHH * math.sin(b)) for b in (math.pi / 2 * i / 12 for i in range(13))]
    chprof[-1] = (0.0, CHH)
    inM = toon(C['lodgeIn'], tex=TEX('sticks'), name='lodgeIn')
    ch = half_lathe(chprof, inM, seg=28, name='chamber')
    ch.location = (0, CF - BED, CUT - 0.02)
    ch.scale = (1, 1, CRZ / CRX)
    add_(ch, world=False)
    floor = poly([(CRX * math.cos(t) * 0.995, 0.0, -CRZ * math.sin(t) * 0.995) for t in (math.pi * i / 28 for i in range(29))],
                 toon(C['bed'], tex=TEX('straw')), uv=lambda x, y, z: (x / 2, z / 2))
    floor.location = (0, CF - BED + 0.015, CUT - 0.03)
    add_(floor, world=False)
    # the section: the lodge cut open, with the chamber and the tunnel as one indentation
    cen, up, lo = offset_walls(tunnel_centre(), TW)
    U, Lw = clip_wall(up), clip_wall(lo)
    L['tunnel'] = (cen, up, lo)
    outer = [outline(math.pi * i / 120) for i in range(121)]             # right base -> top -> left base
    E2, E1 = U[-1], Lw[-1]
    # right side from the base up to the door's floor edge, then the tunnel, chamber, tunnel, then on round the top
    right_low = [p for p in outer if p[0] > LX and p[1] < E1[1]]
    upper = [p for p in outer if not (p[0] > LX and p[1] < E2[1])]
    left_cut = [p for p in upper if p[1] >= g(p[0]) - 0.02]
    chamber_arc = [(LX + CRX * math.cos(b), CF + CHH * math.sin(b)) for b in (math.pi * (1 - i / 40) for i in range(41))]   # left -> top -> right
    M1, M2 = Lw[0], U[0]
    poly2 = []
    xl = left_cut[-1][0]
    xs_b = breaks((xl, LX + RB, 0.4))
    poly2 += [(x, max(BED, g(x))) for x in xs_b]                         # bottom, left to right, hugging the bank
    poly2 += right_low
    poly2 += [E1] + list(reversed(Lw))                                   # tunnel floor side, from the door up to the mouth
    poly2 += [(LX - CRX, CF)]                                            # chamber floor to the left wall
    poly2 += chamber_arc[1:]                                             # chamber arc over to the right wall
    poly2 += [M2] + U[1:]                                                # tunnel roof side down to the door
    poly2 += [p for p in left_cut]                                       # outline from the door's roof edge round to the left
    cutM = toon(C['lodgeCut'], tex=TEX('soil'), flat=True, name='lodgeCut')
    sec = slab(poly2, cutM, CUT + 0.02, uv_scale=6)
    add_(sec)
    L['poly'] = poly2
    # stick ends and stick lengths in the section
    bd = __import__('backdrop')
    mb = bd.MB()
    r = random.Random(8)
    tun_poly = [M1] + Lw[1:] + list(reversed(U[1:])) + [M2]
    holes = lambda x, y, pad: (((x - LX) / (CRX + pad)) ** 2 + ((y - CF) / (CHH + pad)) ** 2 < 1 and y > CF - pad) or \
        min(math.hypot(x - cx, y - cy) for cx, cy in cen) < TW / 2 + pad
    for i in range(420):
        x, y = LX - RB + 2 * RB * r.random(), BED + LH * r.random()
        rad = 0.11 + 0.1 * r.random()
        if not point_in(poly2, x, y) or holes(x, y, rad + 0.15) or y < g(x) + 0.2:
            continue
        if not point_in(poly2, x + rad * 2, y) or not point_in(poly2, x - rad * 2, y) or not point_in(poly2, x, y + rad * 2):
            continue
        if r.random() < 0.6:
            mb.oval(x, y, CUT + 0.03, rad + 0.045, rad * 0.85 + 0.045, INK, seg=14, seed=i)
            mb.oval(x, y, CUT + 0.035, rad, rad * 0.85, C['endGrain'], seg=14, seed=i)
            mb.oval(x, y, CUT + 0.04, rad * 0.35, rad * 0.3, C['stickDark'], seg=8)
        else:
            ang = r.random() * math.pi
            Ls = 0.7 + 1.1 * r.random()
            pts = [(x - math.cos(ang) * Ls / 2, y - math.sin(ang) * Ls / 2), (x + math.cos(ang) * Ls / 2, y + math.sin(ang) * Ls / 2)]
            if all(point_in(poly2, px, py) and not holes(px, py, 0.2) for px, py in pts):
                mb.stroke(pts, 0.24, CUT + 0.03, INK, steps=4)
                mb.stroke(pts, 0.15, CUT + 0.035, C['stick'], steps=4)
    ends = mb.obj('lodge_ends')
    add_(ends)
    # plugs that hide the tunnel until it is chewed: chunks of tunnel quads, each with its own stick ends
    steps_in = [i for i in range(len(cen) - 1) if inside_lodge(*cen[i]) and inside_lodge(*cen[i + 1]) and cen[i][1] <= CF + 0.01]
    plugs = []
    rp = random.Random(12)
    for c0 in range(0, len(steps_in), 3):
        ids = steps_in[c0:c0 + 3]
        mbp = bd.MB(uv=lambda x, y, z: (x / 6, y / 6))
        for i in ids:
            mbp.face([(*up[i], CUT + 0.025), (*lo[i], CUT + 0.025), (*lo[i + 1], CUT + 0.025), (*up[i + 1], CUT + 0.025)], cutM)
        for i in ids:
            for _ in range(1 if rp.random() < 0.55 else 0):
                k = rp.random()
                cx, cy = lerp(cen[i][0], cen[i + 1][0], k), lerp(cen[i][1], cen[i + 1][1], k)
                nx, ny = up[i][0] - cen[i][0], up[i][1] - cen[i][1]
                f = (rp.random() - 0.5) * 1.1
                x, y = cx + nx * f, cy + ny * f
                rad = 0.11 + 0.08 * rp.random()
                mbp.oval(x, y, CUT + 0.03, rad + 0.045, rad * 0.85 + 0.045, INK, seg=14, seed=i)
                mbp.oval(x, y, CUT + 0.035, rad, rad * 0.85, C['endGrain'], seg=14, seed=i)
                mbp.oval(x, y, CUT + 0.04, rad * 0.35, rad * 0.3, C['stickDark'], seg=8)
        q = mbp.obj('plug')
        add_(q)
        plugs.append(q)
    L['plugs'] = plugs
    # the back of the tunnel (seen through the hole above the water)
    tb = slab([M1] + Lw[1:] + [(E1[0] + 0.6, E1[1]), (E2[0] + 0.6, E2[1])] + list(reversed(U[1:])) + [M2], toon('#4a301e', flat=True), CUT - 0.4, line=False)
    add_(tb)
    # stale air pane over the chamber
    staleM = toon(C['stale'], flat=True, alpha=0.0, name='stale')
    pane = no_shadow(slab([(LX + CRX * math.cos(b), CF + CHH * math.sin(b)) for b in (math.pi * i / 40 for i in range(41))], staleM, CUT + 0.025, line=False))
    add_(pane)
    L['staleM'], L['pane'] = staleM, pane
    # the land door on the left flank (a dark hole with an arch of sticks), and the mud that later plugs it
    yd, dz = -1.45, 1.6
    rd = lodge_r(yd)
    dxd = -math.sqrt(rd * rd - dz * dz)
    pd = Vector((LX + dxd, yd, CUT - dz))
    nd = Vector((dxd, 1.2, -dz)).normalized()
    hole = oriented_disc(pd, nd, 0.85, 0.72, toon('#2e1d12', flat=True), z_lift=0.22)
    add_(hole)
    L['door_pos'] = pd
    plugM = toon(C['mudPatch'], tex=TEX('plaster'), name='plug')
    plug = oriented_disc(pd, nd, 1.05, 0.92, plugM, z_lift=0.26)
    pg = group(plug, name='plugG')
    add_(pg)
    L['doorplug'] = pg
    # the stick ramp from the bank to the land door
    ramp_sticks = []
    for k in range(6):
        y0 = W0 + 0.05 + 0.06 * k
        z0 = CUT - dz + 0.9 - k * 0.36
        ramp_sticks.append(stick_obj((pd.x - 1.6, y0, z0), (1, 0.12, 0.1 * (k - 3) / 3), 3.4, 0.11, stM if k % 2 else stD))
    rmp = kit.join(*ramp_sticks, name='ramp')
    add_(rmp)
    L['ramp'] = rmp
    # plaster: courses of mud over the outside (back half) and a band along the section outline
    plM = toon(C['plaster'], tex=TEX('plaster'), name='plaster')
    L['plasterM'] = plM
    bands = []
    cuts = [0.0, 0.25, 0.5, 0.75, 1.0, 1.22, math.pi / 2]
    for i in range(len(cuts) - 1):
        a0, a1 = max(0.0, cuts[i] - 0.03), cuts[i + 1]
        pr = []
        for k in range(9):
            a = lerp(a0, a1, k / 8)
            rr, yy = RB * math.cos(a) ** 0.75, LH * math.sin(a) ** 0.95
            dlt = 0.5 + 0.015 * (i % 2)
            pr.append((max(0.0, rr + dlt * math.cos(a)) if a < math.pi / 2 - 1e-4 else 0.0, yy + dlt * math.sin(a)))
        b = half_lathe(pr, plM, seg=36, name=f'plaster{i}')
        b.location = (0, 0, CUT - 0.012)
        add_(b, world=False)
        bands.append(b)
    L['bands'] = bands
    capx = RB * math.cos(1.22) ** 0.75
    mb = bd.MB()
    mb2 = bd.MB()
    side = [p for p in left_cut if abs(p[0] - LX) >= capx - 0.25]
    capp = [p for p in left_cut if abs(p[0] - LX) <= capx + 0.25]
    lefts = [p for p in side if p[0] < LX]
    rights = [p for p in side if p[0] > LX]
    for pts, m_ in ((list(reversed(lefts)), mb), (capp, mb2), (rights, mb), (right_low, mb)):
        pts = [p for p in pts if p[1] >= max(g(p[0]), BED) - 0.01]
        if len(pts) > 2:
            m_.stroke(pts, 0.56, CUT + 0.045, INK, steps=len(pts) * 2)
            m_.stroke(pts, 0.4, CUT + 0.05, plM, steps=len(pts) * 2)
    L['band_side'] = add_(mb.obj('plaster_sec'))
    L['band_cap'] = add_(mb2.obj('plaster_cap'))
    L['capx'] = capx
    return L


# ---------------------------------------------------------------- the dam
def build_dam(R):
    D = {}
    g_ = group(name='dam')
    g_.location = (DX, BED, 0)
    bw, tw_ = 2.9, 0.95
    top = DT - BED
    damM = toon(C['dam'], tex=TEX('sticks'), name='damM')
    D['M'] = damM
    zb = -13.0
    pts = [(-bw, -0.1), (bw, -0.1), (tw_, top), (-tw_, top)]
    faces = []
    for (x0, y0), (x1, y1) in zip(pts[1:] + pts[:1], pts[2:] + pts[:2]):
        pass
    # three outer faces (downstream slope, crest, upstream slope) as quads from z = CUT back to zb
    for (x0, y0), (x1, y1) in (((bw, -0.1), (tw_, top)), ((tw_, top), (-tw_, top)), ((-tw_, top), (-bw, -0.1))):
        o = poly([(x0, y0, CUT - 0.01), (x1, y1, CUT - 0.01), (x1, y1, zb), (x0, y0, zb)], damM, uv=lambda x, y, z: ((x + z) / 3, y / 3))
        o.parent = g_
        faces.append(o)
    # sticks on the crest and the slopes
    r = random.Random(31)
    sts = []
    stM, stD = toon(C['stick'], name='stickA'), toon(C['stickDark'], name='stickB')
    for i in range(90):
        z = CUT - 0.6 - (CUT - zb - 1.2) * r.random()
        u = r.random()
        if u < 0.4:
            x, y = lerp(-tw_, tw_, r.random()), top + 0.08
        elif u < 0.7:
            k = r.random()
            x, y = lerp(tw_, bw, k), lerp(top, 0, k) + 0.08
        else:
            k = r.random()
            x, y = lerp(-tw_, -bw, k), lerp(top, 0, k) + 0.08
        a_ = (r.random() - 0.5) * 0.9
        slope_ = 0.0 if u < 0.4 else (0.45 if u < 0.7 else -0.45)
        d = (math.cos(a_), -slope_ * math.cos(a_) + 0.08 * (r.random() - 0.5), math.sin(a_))
        L_ = 1.1 + 1.1 * r.random()
        if z + abs(d[2]) * L_ / 2 > CUT - 0.1:
            continue
        sts.append(stick_obj((x, y, z), d, L_, 0.09 + 0.05 * r.random(), stM if i % 3 else stD))
    sm = kit.join(*sts, name='dam_sticks')
    sm.parent = g_
    # section: mud with stick ends, stones along the base
    secM = toon(C['damMud'], tex=TEX('soil'), flat=True, name='damCut')
    D['secM'] = secM
    lump = lambda x: 0.12 * math.sin(x * 4.1) + 0.08 * math.sin(x * 7.3 + 1)
    spts = [(-bw, -0.1), (bw, -0.1)] + [(lerp(bw, tw_, k / 10), lerp(0, top, k / 10) + lump(k)) for k in range(1, 11)] + \
        [(lerp(tw_, -tw_, k / 6), top + lump(k + 3)) for k in range(1, 6)] + [(lerp(-tw_, -bw, k / 10), lerp(top, 0, k / 10) + lump(k + 9)) for k in range(0, 10)]
    sec = slab(spts, secM, CUT + 0.02, uv_scale=6)
    sec.parent = g_
    bd = __import__('backdrop')
    mb = bd.MB()
    for i in range(70):
        x, y = lerp(-bw, bw, r.random()), top * r.random()
        if not point_in(spts, x, y) or not point_in(spts, x + 0.4, y + 0.3) or not point_in(spts, x - 0.4, y + 0.3) or y < 0.8:
            continue
        rad = 0.11 + 0.09 * r.random()
        mb.oval(x, y, CUT + 0.03, rad + 0.045, rad * 0.85 + 0.045, INK, seg=14, seed=i)
        mb.oval(x, y, CUT + 0.035, rad, rad * 0.85, C['endGrain'], seg=14, seed=i)
    sec_ends = mb.obj('dam_ends')
    sec_ends.parent = g_
    mb = bd.MB()
    for i, x in enumerate([-2.3, -1.4, -0.5, 0.5, 1.4, 2.25, -1.85, 0.0, 1.85]):
        y = 0.45 if i < 6 else 1.15
        rad = 0.5 if i < 6 else 0.4
        mb.oval(x, y, CUT + 0.04 + i * 0.003, rad + 0.06, rad * 0.72 + 0.06, INK, seg=18, seed=i, wob=0.06)
        mb.oval(x, y, CUT + 0.042 + i * 0.003, rad, rad * 0.72, C['stone'][i % 3], seg=18, seed=i, wob=0.06)
        mb.oval(x - rad * 0.3, y + rad * 0.25, CUT + 0.044 + i * 0.003, rad * 0.25, rad * 0.14, '#f3ece2', seg=10)
    stones = mb.obj('dam_stones')
    stones.parent = g_
    D.update(g=g_, faces=faces, sticks=sm, sec=sec, ends=sec_ends, stones=stones, top=top)
    return D


# ---------------------------------------------------------------- water and ice
def build_water():
    Wt = {}
    wM = toon(C['water'], tex=TEX('streaks'), flat=True, name='waterTop')
    Wt['M'] = wM
    zb = -13.2

    def plane(x0, x1, name):
        o = poly([(x0, 0, CUT), (x1, 0, CUT), (x1, 0, zb), (x0, 0, zb)], wM, uv=lambda x, y, z: (x / 9, z / 9), shadow=False)
        g_ = group(o, name=name)
        return g_
    Wt['full'] = plane(-26, 48, 'water_full')
    Wt['up'] = plane(-26, DX, 'water_up')
    Wt['down'] = plane(DX, 48, 'water_down')
    rectM = toon(C['water'], flat=True, name='waterSec')
    topM = toon(C['waterTop'], flat=True, name='waterSecTop')

    def rect(x0, x1, name):
        a = slab([(x0, 0), (x1, 0), (x1, 1), (x0, 1)], rectM, 0, line=False)
        b = slab([(x0, -0.22), (x1, -0.22), (x1, 0), (x0, 0)], topM, 0.005, line=False)
        ga, gb = group(a, name=name), group(b, name=name + 'Top')
        return ga, gb
    Wt['rect_up'], Wt['band_up'] = rect(-26, DX, 'wrect_up')
    Wt['rect_down'], Wt['band_down'] = rect(DX, 48, 'wrect_down')
    iceM = toon(C['ice'], tex=TEX('ice_top'), flat=True, name='iceSec')
    edgeM = toon(C['iceEdge'], flat=True, name='iceEdge')
    ice = slab([(-26, -1), (DX, -1), (DX, 0.06), (-26, 0.06)], iceM, 0, line=False, uv_scale=3)
    edge = slab([(-26, -1.07), (DX, -1.07), (DX, -0.95), (-26, -0.95)], edgeM, 0.003, line=False)
    Wt['ice'] = group(ice, edge, name='iceSec')
    Wt['iceTopM'] = toon(C['ice'], tex=TEX('ice_top'), flat=True, name='iceTop')
    return Wt


# ---------------------------------------------------------------- props
def build_pantry():
    """Branches stuck in the pond floor right outside the door (they sit just in front of the cut)."""
    r = random.Random(4)
    out = []
    barkM = toon('#9a6a3e', name='bark')
    leafM = toon(C['leaf'], name='pantryLeaf')
    for i, x in enumerate([-0.2, 0.9, 2.0, 3.1, 4.2]):
        H = 2.4 + 0.6 * r.random()
        lean = -0.7 - 0.3 * r.random()
        main = [(0, -0.3, 0), (lean * 0.4, H * 0.5, 0), (lean, H, 0)]
        parts = [tube(main, [0.16, 0.13, 0.08], barkM, steps=10, seg=8)]
        tips = [(lean, H)]
        for k, (f, side) in enumerate(((0.35, 1), (0.55, -1), (0.75, 1))):
            bx, by = lerp(0, lean, f * 0.9), H * f
            ex, ey = bx + side * (0.55 + 0.25 * r.random()), by + 0.5 + 0.2 * r.random()
            parts.append(tube([(bx, by, 0), ((bx + ex) / 2, (by + ey) / 2 + 0.05, 0), (ex, ey, 0)], [0.075, 0.06, 0.04], barkM, steps=6, seg=6))
            tips.append((ex, ey))
        for k, (tx, ty) in enumerate(tips):
            for j in range(2):
                a_ = (0.6 + 1.2 * j) + r.random() * 0.4
                parts.append(at(ball(0.11, leafM, sx=2.0, sy=0.8, sz=0.6, seg=10), tx + 0.16 * math.cos(a_), ty + 0.1 * math.sin(a_), 0.06, rot=(0, 0, a_)))
        gb = group(*parts, name='branch')
        gb['home'] = (x, BED, CUT + 0.22 + 0.08 * (i % 2))
        gb.location = gb['home']
        out.append(gb)
    return out, leafM


def carry_stick():
    m = toon(C['stick'], name='stickA')
    o = cyl(0.09, 0.1, 2.0, m, seg=8)
    o.rotation_euler = (0, 0.25, math.pi / 2 + 0.12)
    leaves = [at(ball(0.17, toon(C['leaf'], name='leafA'), sx=1.2, sy=0.55, sz=0.8, seg=10), x, 0.08, 0.05) for x in (-0.85, 0.75)]
    return group(o, *leaves, name='carry')


# ================================================================ the episode
def build(T, duration):
    R = rng(11)
    LOOP = T('loop')
    END = duration
    S = {}

    # ------------------------------------------------------------ camera
    rig = CameraRig()
    key = rig.key
    HOOK = cam(-8.6, -0.4, 19.5, 14)
    WIDE = cam(-1.2, 1.0, 37, 12)
    key(0, 0.01, HOOK)
    key(T('wolf') - 0.2, 1.2, cam(-16.0, -0.6, 13.5, 16))
    key(T('door', 'chew') - 0.3, 1.2, cam(-7.6, -1.5, 13, 8))
    key(T('breath') - 0.2, 1.2, cam(-13.5, -1.0, 16, 12))
    key(T('t_door') - 0.5, 1.2, WIDE)
    key(T('freeze') - 0.1, 1.3, cam(-6.0, -2.4, 12.5, 8))
    key(T('dam') - 0.1, 1.4, cam(5.5, -1.4, 23, 14))
    key(T('dam', 'too') - 0.4, 1.3, cam(-2.0, -2.4, 14.5, 8))
    key(T('t_dam') - 0.5, 1.2, WIDE)
    key(T('bear') - 0.2, 1.3, cam(-16.0, 0.8, 21, 16))
    key(T('mud') - 0.2, 1.2, cam(-11.0, 0.6, 19.5, 16))
    key(T('t_mud') - 0.5, 1.2, WIDE)
    key(T('air') - 0.2, 1.3, cam(-11.0, 0.5, 10, 6))
    key(T('top') - 0.2, 1.2, cam(-11.0, 2.0, 12, 12))
    key(T('t_vent') - 0.5, 1.2, WIDE)
    key(T('ice') - 0.2, 1.2, cam(-6.0, -1.4, 17, 10))
    key(T('cache') - 0.2, 1.2, cam(-1.6, -2.3, 13.5, 8))
    key(T('grab') - 0.2, 1.2, cam(-5.4, -1.8, 15.5, 8))
    key(T('t_cache') - 0.5, 1.2, cam(-6.0, -0.6, 20, 10))
    key(T('payoff') - 0.2, 1.8, cam(6.0, 4.5, 64, 16))
    key(T('payoff', 'satellite') - 0.8, 1.6, ((13.0, 27.0, -2.0), (13.0, -1.0, -8.5), 48))
    key(T('reframe') - 0.2, 1.6, cam(-2.0, 1.4, 36, 14))
    key(LOOP - 0.15, 0.8, HOOK)

    # ------------------------------------------------------------ build
    stage = build_stage(R)
    grassBand = None
    sky_ = dict(sun=None, moon=None, clouds=[], stars=None, mats={})
    try:
        if os.environ.get('EP_BARE'):
            raise RuntimeError('bare mode')
        grassBand = dress_soil()
        sky_ = build_forest(R)
    except Exception as e:
        import traceback
        traceback.print_exc()
        print('[ep002] backdrop not used:', repr(e))
    L = build_lodge(R)
    D = build_dam(R)
    Wt = build_water()
    branches, pantryLeafM = build_pantry()
    import animals
    bv = animals.Beaver()
    BSC = 1.45
    wolf = animals.Visitor('wolf')
    bear = animals.Visitor('bear')
    WSC, BRSC = 1.45, 1.9
    WOLF_X, BEAR_X = -20.0, -21.2
    slope = lambda x: (g(x + 0.25) - g(x - 0.25)) / 0.5
    carry = carry_stick()
    carry.parent = bv.root
    carry.location = (1.28, 0.78, 0)
    # sticks that fly when the bear rips the roof, and the cap of mud that is pushed off the top
    fly = [stick_obj((0, 0, 0), (1, 0.3 * (i - 2), 0.4), 1.8, 0.11, toon(C['stick'], name='stickA')) for i in range(5)]
    flyg = [group(f, name='fly') for f in fly]
    for f, fg in zip(fly, flyg):
        f.location = (0, 0, 0)
    # snowflakes (no ink), parented to nothing: placed in front of the camera each frame
    flakeM = toon('#ffffff', flat=True)
    flakes = [no_shadow(no_line(ball(0.09 + 0.05 * (i % 3), flakeM, seg=8))) for i in range(70)]
    fr = random.Random(3)
    flake_seed = [(fr.random(), fr.random(), fr.random()) for _ in flakes]
    # warm air: soft puffs drifting out of the bare top
    puffM = toon('#fff6ea', flat=True, alpha=0.0, name='puff')
    puffs = [no_shadow(no_line(ball(0.55 + 0.12 * (i % 3), puffM, sx=1.25, seg=14))) for i in range(7)]

    # ------------------------------------------------------------ helpers over time
    def seg_win(t, spans, fin=0.7, fout=0.7):
        return max([win(t, a, b, fin, fout) for a, b in spans] + [0.0])

    WINTER = [(T('freeze', 'winter') - 0.2, T('dam') + 0.2), (T('dam', 'too') - 0.4, T('t_dam') + 1.0),
              (T('mud', 'winter') - 0.2, T('ice', 'eat') + 0.6), (T('cache', 'cold') - 0.3, T('t_cache') + 1.0)]
    AUTUMN = [(T('dam') + 0.1, T('dam', 'too')), (T('bear') - 0.3, T('mud', 'winter')), (T('cache') - 0.2, T('cache', 'cold'))]
    ICEON = [(T('freeze', 'freezes') - 0.1, T('dam') + 0.5), (T('dam', 'too') - 0.1, T('t_dam') + 1.0),
             (T('ice') - 0.4, T('cache') + 0.4), (T('cache', 'cold'), T('t_cache') + 1.0)]

    def water_level(t):
        k = ramp(t, T('dam', 'until') - 0.2, T('dam', 'deep') - T('dam', 'until') + 0.6)
        k *= 1 - ramp(t, LOOP, 0.5)
        return lerp(W0, W1, k), lerp(W0, D1, k)

    def dam_k(t):
        return ramp(t, T('dam', 'block') - 0.1, T('dam', 'mud') - T('dam', 'block') + 0.7, ease.out) * (1 - ramp(t, LOOP, 0.35, ease.in_))

    def tunnel_pt(u):
        """Point along the tunnel centre, u = 0 at the chamber mouth .. 1 at the door (and just outside)."""
        cen = L['tunnel'][0]
        n = len(cen) - 1
        f = clamp01(u) * n
        i = min(int(f), n - 1)
        k = f - i
        (x0, y0), (x1, y1) = cen[i], cen[i + 1]
        return lerp(x0, x1, k), lerp(y0, y1, k), math.atan2(y1 - y0, x1 - x0)

    # beaver: a list of keyed states; between keys it swims/walks straight, far moves pop
    CH_IN = (LX - 0.9, CF + 0.02, CUT - 1.05)
    TB = 0.72                     # the beaver is drawn a little smaller in the tunnel and under water
    def bstate(t):
        """-> (x, y, z, yaw, pitch, mode, scale, carry)"""
        WL, _ = water_level(t)
        surf_y = lambda: WL - 0.62
        # hook: swim in with a stick, then the pile is a house: inside
        if t < T('hook', 'house') - 0.2 or t >= LOOP + 0.25:
            if t >= LOOP + 0.25:
                return (2.0, W0 - 0.62, CUT - 1.3, math.pi, 0.0, 'swim', pop(t, LOOP + 0.25, 0.35), True)
            k = ramp(t, 0.0, T('hook', 'pond') + 0.3, ease.inOut)
            return (lerp(2.0, -2.6, k), W0 - 0.62, CUT - 1.3, math.pi, 0.0, 'swim', 1 - ramp(t, T('hook', 'house') - 0.5, 0.3), True)
        if t < T('door', 'chew') - 0.1:
            mode = 'alarm' if t > T('wolf', 'walk') - 0.2 else 'happy' if t < T('wolf') else 'sit'
            return (*CH_IN, math.pi if mode == 'alarm' else 0.0, 0.0, mode, pop(t, T('hook', 'house') - 0.2, 0.35), False)
        if t < T('door', 'below') + 0.7:          # chewing up the tunnel from the door to the chamber
            u = 1 - ramp(t, T('door', 'chew'), T('door', 'below') + 0.6 - T('door', 'chew'), ease.inOut)
            x, y, a = tunnel_pt(u)
            return (x, y - 0.45, CUT + 0.02, math.pi, -a, 'swim', TB * pop(t, T('door', 'chew') - 0.1, 0.3), False)
        if t < T('freeze', 'ice') - 0.3:
            mode = 'happy' if t < T('breath') else 'sit'
            return (*CH_IN, math.pi, 0.0, mode, pop(t, T('door', 'below') + 0.7, 0.3), False)
        if t < T('dam') - 0.1:                    # inside the tunnel, stuck at the frozen door
            x, y, a = tunnel_pt(0.66)
            return (x, y - 0.45, CUT + 0.02, 0.0, a, 'alarm', TB * pop(t, T('freeze', 'ice') - 0.3, 0.3), False)
        if t < T('dam', 'too') - 0.2:             # building the dam
            k = dam_k(t)
            return (DX - 0.25, BED + D['top'] * k + 0.05, CUT - 2.6, 0.0, 0.0, 'pat' if t < T('dam', 'until') else 'happy',
                    pop(t, T('dam') - 0.1, 0.35), False)
        if t < T('t_dam') + 1.1:                  # out through the door, under the ice
            u = ramp(t, T('dam', 'too') - 0.2, 1.4)
            if u < 1:
                x, y, a = tunnel_pt(u * 1.05)
                return (x, y - 0.45, CUT + 0.02, 0.0, a, 'swim', TB * pop(t, T('dam', 'too') - 0.2, 0.3), False)
            k = ramp(t, T('dam', 'too') + 1.2, 1.6)
            return (lerp(LX + 9.2, LX + 11.5, k), -3.75 - 0.45 + 0.4 * k, CUT + 0.02, 0.0, 0.0, 'swim', TB, False)
        if t < T('mud') - 0.1:                    # the bear: inside, alarmed
            mode = 'alarm' if t > T('bear', 'rip') - 0.3 else 'sit'
            return (*CH_IN, math.pi, 0.0, mode, pop(t, T('t_dam') + 1.1, 0.3), False)
        if t < T('mud', 'winter') - 0.2:          # plastering the right flank
            rr = 5.0
            return (LX + 3.6, lodge_y(rr) + 0.05, CUT - 3.47, math.pi, 0.0, 'pat', pop(t, T('mud') - 0.1, 0.35), False)
        if t < T('air') - 0.1:
            return (*CH_IN, 0.0, 0.0, 'sit', pop(t, T('mud', 'winter') - 0.2, 0.3), False)
        if t < T('top', 'warm') + 0.6:
            return (*CH_IN, 0.0, 0.0, 'dizzy', 1.0, False)
        if t < T('cache') - 0.1:
            mode = 'happy' if t < T('ice') else 'sit'
            return (*CH_IN, 0.0, 0.0, mode, 1.0, False)
        if t < T('cache', 'cold') + 0.4:          # autumn: haul branches to the pantry
            k = ramp(t, T('cache') - 0.1, T('cache', 'push') - T('cache') + 0.2)
            if k < 1:
                return (lerp(6.0, 2.6, k), W0 * 0 + water_level(t)[0] - 0.62, CUT - 1.3, math.pi, 0.0, 'swim', pop(t, T('cache') - 0.1, 0.35), True)
            k2 = ramp(t, T('cache', 'push') + 0.1, T('cache', 'door') - T('cache', 'push'))
            return (lerp(5.0, 0.4, k2), BED + 0.75, CUT + 0.6, math.pi, 0.0, 'swim', TB * pop(t, T('cache', 'push'), 0.3), False)
        if t < T('grab', 'swim') - 0.2:
            return (*CH_IN, 0.0, 0.0, 'sit', pop(t, T('cache', 'cold') + 0.4, 0.3), False)
        if t < T('grab', 'grab') + 0.1:           # down the tunnel and out under the ice to the pantry
            u = ramp(t, T('grab', 'swim') - 0.2, 0.9)
            if u < 1:
                x, y, a = tunnel_pt(u * 1.05)
                return (x, y - 0.45, CUT + 0.02, 0.0, a, 'swim', TB * pop(t, T('grab', 'swim') - 0.2, 0.3), False)
            k = ramp(t, T('grab', 'swim') + 0.7, T('grab', 'grab') - T('grab', 'swim') - 0.6)
            return (lerp(LX + 9.2, 1.0, k), lerp(-4.2, BED + 0.8, k), CUT + 0.6, 0.0, 0.0, 'swim', TB, False)
        if t < T('t_cache') + 0.2:                # back in with the branch
            u = ramp(t, T('grab', 'grab') + 0.1, T('t_cache') - T('grab', 'grab'))
            if u < 0.4:
                k = u / 0.4
                return (lerp(1.0, LX + 9.2, k), lerp(BED + 0.8, -4.2, k), CUT + 0.6, math.pi, 0.0, 'swim', TB, True)
            x, y, a = tunnel_pt(1.05 - (u - 0.4) / 0.6 * 1.05)
            return (x, y - 0.45, CUT + 0.02, math.pi, -a, 'swim', TB, True)
        if t < T('payoff') - 0.1:
            return (*CH_IN, 0.0, 0.0, 'chew', pop(t, T('t_cache') + 0.2, 0.3), True)
        # payoff and reframe: on top of the lodge, pleased with itself
        return (LX + 0.4, BED + LH - 0.12, CUT - 1.2, 0.35, 0.0, 'happy' if t > T('reframe', 'fortress') else 'sit',
                pop(t, T('payoff') - 0.1, 0.4) * (1 - ramp(t, LOOP, 0.25, ease.in_)), False)

    # ================================================================ per-frame update
    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        winter = seg_win(t, WINTER, 0.6, 0.6)
        autumn = seg_win(t, AUTUMN, 0.6, 0.6) * (1 - winter)
        icek = seg_win(t, ICEON, 0.9, 0.7)
        WL, DL = water_level(t)
        # ---------- sky and seasons
        top, hor = mix_hex(SKY['day'][0], SKY['autumn'][0], autumn), mix_hex(SKY['day'][1], SKY['autumn'][1], autumn)
        top, hor = mix_hex(top, SKY['winter'][0], winter), mix_hex(hor, SKY['winter'][1], winter)
        sky(top, hor)
        tint('#dbe5ff', winter * 0.18)
        set_color(stage['grassM'], mix_hex(mix_hex(C['grass'], C['autumnGrass'], autumn), C['snow'], winter))
        if grassBand is not None:
            set_color(grassBand, mix_hex(mix_hex(C['grassDark'], '#a8a55a', autumn), '#dfe8f0', winter))
        m = sky_['mats']
        for key_, base in (('hill1', C['hill1']), ('hill2', C['hill2']), ('hill3', C['hill3']), ('hill4', C['hill4'])):
            if key_ in m:
                set_color(m[key_], mix_hex(mix_hex(base, '#d7c77c', autumn * 0.7), '#f1f5f9', winter))
        if 'leaf' in m:
            for mm, base, au in zip(m['leaf'], (C['leaf'], C['leaf2']), (C['autumn'], C['autumn2'])):
                set_color(mm, mix_hex(mix_hex(base, au, autumn), '#eef3f7', winter))
        set_color(pantryLeafM, mix_hex('#b9cf5a', '#e9b43c', max(autumn, winter)))
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 62
            sky_['sun'].location[1] = 92 - winter * 30
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.5 + i * 0.15)
        # snow falling while the season turns
        snowing = seg_win(t, [(a, a + 3.5) for a, _ in WINTER], 0.5, 0.8)
        p = K.cam.location
        for f, (a, b, c) in zip(flakes, flake_seed):
            on = snowing > 0.05
            show(f, on)
            if on:
                y = p[1] + 9 - ((t * (0.9 + 0.5 * c) + a) % 1) * 22
                f.location = (p[0] + (b - 0.5) * 26 + math.sin(t * 1.3 + a * 9) * 0.6, y, CUT + 1.0 + c * 6)

        # ---------- lodge growth and the loop reset
        grow = ramp(t, T('hook', 'pile') - 0.1, T('hook', 'house') - T('hook', 'pile') + 0.4, ease.outBack)
        gone = ramp(t, LOOP, 0.3, ease.in_)
        lk = grow * (1 - gone)
        scale(L['g'], 1 if lk > 0.002 else 0, max(lk, 0.001), 1 if lk > 0.002 else 0)
        # tunnel plugs open from the door upward while it is chewed
        dig = ramp(t, T('door', 'chew'), T('door', 'below') + 0.6 - T('door', 'chew'), ease.inOut) * (1 - gone)
        n = len(L['plugs'])
        on = lk > 0.002
        for i, q in enumerate(L['plugs']):
            show(q, on and ((n - i) / n > dig + 1e-3 or t < T('door', 'chew')))
        # the land door: open until "only", then plugged with mud
        pk = pop(t, T('door', 'only') - 0.15, 0.35) * (1 - gone)
        scale(L['doorplug'], pk if (on and pk > 0.002) else 0)
        show(L['ramp'], on and t < T('door', 'only'))
        # plaster: courses pop on, bottom to top; the cap comes off at "top"
        for i, b in enumerate(L['bands']):
            t0 = T('mud', 'pack') + i * (T('mud', 'outside') - T('mud', 'pack') + 0.4) / len(L['bands'])
            k = pop(t, t0, 0.3) * (1 - gone)
            if i == len(L['bands']) - 1:
                off = ramp(t, T('top', 'top') - 0.1, 0.8, ease.in_)
                k *= 1 - off
                b.location[1] = off * 4
            show(b, on and k > 0.01)
        side_k = pop(t, T('mud', 'pack'), 0.3) * (1 - gone)
        show(L['band_side'], on and side_k > 0.01)
        show(L['band_cap'], on and side_k > 0.01 and t < T('top', 'top'))
        frozen = seg_win(t, [(T('mud', 'freezes') - 0.6, T('cache') + 0.2), (T('cache', 'cold'), LOOP)], 0.8, 0.8)
        set_color(L['plasterM'], mix_hex(C['plaster'], C['frost'], frozen))
        stale = ramp(t, T('air', 'sealed'), 1.0) * (1 - ramp(t, T('top', 'warm'), 2.0))
        set_alpha(L['staleM'], 0.42 * stale)
        show(L['pane'], on and stale > 0.01)
        # flying sticks (the bear rips the roof): only before the plaster
        for i, fg in enumerate(flyg):
            dt = t - (T('bear', 'rip') + i * 0.12)
            on = 0 < dt < 1.4 and t < T('mud')
            show(fg, on)
            if on:
                x0, y0 = LX - 6.6, -0.6
                fg.location = (x0 - (0.8 + i * 0.5) * dt * 2.2 + i * 0.3, y0 + 5.0 * dt - 6 * dt * dt, CUT - 2.2 + i * 0.25)
                rot(fg, dt * 3, 0, dt * 5 * (1 if i % 2 else -1))

        # warm air out of the chimney
        pa = win(t, T('top', 'warm') - 0.2, T('t_vent') + 0.8, 0.5, 0.6)
        set_alpha(puffM, 0.85 * pa)
        for i, pf in enumerate(puffs):
            u = ((t - T('top', 'warm')) * 0.45 + i / len(puffs)) % 1.0
            show(pf, pa > 0.01)
            pf.location = (LX + 0.3 + math.sin(u * 5 + i) * 0.6 + u * 1.2, BED + LH + 0.2 + u * 5.0, CUT - 1.4 - (i % 3) * 0.5)
            sc_ = 0.5 + 0.9 * u
            pf.scale = (sc_, sc_, sc_)

        # ---------- dam
        k = dam_k(t)
        scale(D['g'], 1 if k > 0.002 else 0, max(k, 0.001), 1 if k > 0.002 else 0)
        show(D['sticks'], t > T('dam', 'sticks') - 0.2)
        show(D['stones'], t > T('dam', 'stones') - 0.2)
        mk = ramp(t, T('dam', 'mud') - 0.1, 0.6)
        set_color(D['secM'], mix_hex('#a37446', C['damMud'], mk))
        set_color(D['M'], mix_hex(C['dam'], '#8a5c39', mk))

        # ---------- water and ice
        split = k > 0.5
        show(Wt['full'], not split)
        show(Wt['up'], split)
        show(Wt['down'], split)
        Wt['full'].location = (0, W0 if not split else WL, 0)
        Wt['up'].location = (0, WL, 0)
        Wt['down'].location = (0, DL, 0)
        for rect, band, lv in ((Wt['rect_up'], Wt['band_up'], WL), (Wt['rect_down'], Wt['band_down'], DL)):
            rect.location = (0, -7.0, CUT - 0.02)
            rect.scale = (1, lv + 7.0, 1)
            band.location = (0, lv, CUT - 0.015)
        set_color(Wt['M'], mix_hex(C['water'], C['ice'], icek))
        thick = ICE * icek
        show(Wt['ice'], thick > 0.02)
        Wt['ice'].location = (0, WL + 0.02, CUT - 0.01)
        Wt['ice'].scale = (1, max(thick, 0.01), 1)

        # ---------- pantry
        for i, b in enumerate(branches):
            t0 = T('cache', 'push') + i * (T('cache', 'door') - T('cache', 'push')) / len(branches)
            pk_ = pop(t, t0, 0.35) * (1 - ramp(t, LOOP, 0.3, ease.in_))
            taken = i == 1 and T('grab', 'grab') < t < T('payoff')
            hx, hy, hz = b['home']
            b.location = (hx, hy - (1 - pk_) * 0.8, hz)
            show(b, pk_ > 0.01 and not taken)

        # ---------- beaver
        x, y, z, yaw, pitch, mode, sc, carrying = bstate(t)
        bv.root.location = (x, y, z)
        rot(bv.root, 0, yaw, pitch)
        scale(bv.root, sc * BSC if sc > 0.002 else 0)
        bv.pose(mode, t)
        show(carry, carrying and sc > 0.002)

        # ---------- wolf: down the bank to the land door, head in; leaves when the door is plugged
        wv = pop_win(t, T('wolf') - 0.3, T('t_door') - 0.2, 0.3)
        if wv > 0.002:
            k = ramp(t, T('wolf') - 0.3, T('wolf', 'walk') - T('wolf') + 0.5)
            leave = ramp(t, T('breath', 'breath') - 0.1, 1.4)
            wx = lerp(-31.0, WOLF_X, k) - leave * 9
            facing = 1 if leave <= 0 else -1
            wolf.root.location = (wx, max(g(wx), W0 + 0.28) - 0.02, CUT - 1.7)
            rot(wolf.root, 0, 0.0 if facing > 0 else math.pi, facing * 0.55 * math.atan(slope(wx)) * (g(wx) > W0 + 0.28))
            if leave > 0 or k < 1:
                wmode = 'walk'
            elif t < T('door', 'only') + 0.2:
                wmode = 'sniff'
            else:
                wmode = 'shake'
            wolf.pose(wmode, t)
        scale(wolf.root, wv * WSC if wv > 0.002 else 0)

        # ---------- bear: down the bank, rears up and rips at the lodge; after the plaster freezes it gives up
        bvis = pop_win(t, T('bear') - 0.2, T('t_mud') - 0.3, 0.3)
        if bvis > 0.002:
            k = ramp(t, T('bear') - 0.2, T('bear', 'rip') - T('bear') - 0.1)
            back = ramp(t, T('mud') - 0.2, 0.9) * (1 - ramp(t, T('mud', 'freezes') - 1.2, 0.9))
            leave = ramp(t, T('mud', 'concrete') + 0.3, 1.4)
            bx = lerp(-36.0, BEAR_X, k) - back * 3.0 - leave * 12
            facing = 1 if leave <= 0.01 else -1
            bear.root.location = (bx, g(bx) - 0.02, CUT - 2.6)
            rot(bear.root, 0, 0.0 if facing > 0 else math.pi, facing * math.atan(slope(bx)) * (0 if T('bear', 'rip') - 0.2 < t < T('mud') else 1))
            if leave > 0.01 or (k < 1 and back < 0.01):
                bmode = 'walk'
            elif T('bear', 'rip') - 0.2 < t < T('mud') or T('mud', 'freezes') - 0.3 < t < T('mud', 'concrete') + 0.2:
                bmode = 'swipe'
            elif T('mud', 'concrete') + 0.2 <= t:
                bmode = 'shake'
            else:
                bmode = 'idle'
            bear.pose(bmode, t)
        scale(bear.root, bvis * BRSC if bvis > 0.002 else 0)

    S.update(update=update)
    return update, rig
