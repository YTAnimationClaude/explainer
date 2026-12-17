# Episode 013 — How a Submarine Sinks and Rises. Blender build.
# The sea sliced open toward the camera: sky and the sea surface above, the water column below (darker with depth),
# the sea floor at the bottom. A yellow submarine, itself cut in half along its length, so its ballast tanks, the air
# bottles and the crew room show in section. Valves open, seawater floods the tanks, it sinks; compressed air blows
# the water out, it rises like a bubble; it dives deep, the pressure arrows grow every 10 m, a square box is crushed
# while a circle holds; it stays down for months making oxygen from seawater; a fish swims by; it rises again.
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
# The sea surface is y = 0, the sea floor y = BED. The submarine's section face sits just behind the cut plane.
import math
import os
import random
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit  # noqa: E402
from backdrop import MB  # noqa: E402
from kit import *      # noqa: E402,F401,F403
from base import CUT, TEX, cam  # noqa: E402
from timeline import clamp01, lerp, ease, ramp, pop, win, pop_win, CameraRig  # noqa: E402

INK = '#241a13'
C = dict(
    sea='#5fb6ea', top='#86d3f5', deep='#163f78', sand='#e8cf9a', sandCut='#d9b77c', line='#a88a5a',
    hull='#f6c445', hull2='#e2a92f', air='#eaf6fb', room='#fdf3dc', water='#3d8fe0', waterHi='#9fdcfb',
    slot='#2a5f8f', steel='#8c96a3', steelHi='#b8c1cc', bottle='#5fbf6a', bottleHi='#a6e39a',
    arrow='#ff6b3d', box='#a9b4c2', boxIn='#e9edf2', weed='#4f9e54', weed2='#6dbb5f', rock='#9d8e80',
    fish='#ff8a3d', fishFin='#ffb46a', glass='#bfe8fb', machine='#aab4c0',
)

BED = -50.0                 # sea floor
ZW = CUT - 14.0             # back wall of the water column
ZS = CUT - 0.25             # the submarine's section plane
R = 2.0                     # hull radius
XT, XN = -7.8, 7.6          # tail tip, nose tip
XM0, XM1 = -4.2, 4.8        # straight middle part
FLOAT = -0.9                # hull centre when floating
DEEP1, DEEP2 = -15.0, -32.0
YB, YT = -1.5, 1.45         # compartment floor / ceiling (sub-local)
TANKS = ((-5.0, -2.0), (2.0, 5.0))
MID = (-1.6, 1.6)


def rad(x):
    """Outer hull radius at x (sub-local)."""
    if x >= XN or x <= XT - 1e-6:
        return 0.0
    if x > XM1:
        return R * math.sqrt(max(0.0, 1 - ((x - XM1) / (XN - XM1)) ** 2))
    if x < XM0:
        u = (XM0 - x) / (XM0 - XT)
        return 0.38 + (R - 0.38) * (1 - u * u) ** 0.6
    return R


def profile(grow=0.0, n=90):
    xs = [XT + (XN - XT) * i / n for i in range(n + 1)]
    top = [(x, rad(x) + grow) for x in xs[:-1]]
    top[0] = (XT - grow, rad(XT + 1e-4) + grow)
    pts = top + [(XN + grow, 0.0)] + [(x, -y) for x, y in reversed(top)]
    return pts


# ---------------------------------------------------------------- small drawing helpers
def outlined(mb, pts, color, z, ink=0.08):
    """A flat shape with an ink rim: the same polygon pushed out from its centre, behind."""
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    big = []
    for x, y in pts:
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy) or 1
        big.append((x + dx / d * ink, y + dy / d * ink, z))
    mb.face(big, INK)
    mb.face([(x, y, z + 0.01) for x, y in pts], color)


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def frame(mb, x0, y0, x1, y1, w, z, m):
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        mb.stroke([a, b], w, z, m, steps=2, round_ends=True)


def polyline(mb, pts, w, z, m):
    for a, b in zip(pts, pts[1:]):
        mb.stroke([a, b], w, z, m, steps=2, round_ends=True)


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


def arrow_obj(name, color, L=2.0, w=0.36, head=1.1, hw=0.6):
    """A fat flat arrow pointing +x with its tip at the origin (in the XY plane)."""
    mb = MB()
    a = 0.09
    shaft = [(-L, -w / 2), (-head * 0.85, -w / 2), (-head * 0.85, w / 2), (-L, w / 2)]
    tri = [(-head, -hw), (0.0, 0.0), (-head, hw)]
    mb.face([(-L - a, -w / 2 - a, 0), (-head * 0.8, -w / 2 - a, 0), (-head * 0.8, w / 2 + a, 0), (-L - a, w / 2 + a, 0)], INK)
    mb.face([(-head - a * 0.8, -hw - a * 1.6, 0), (a * 1.9, 0.0, 0), (-head - a * 0.8, hw + a * 1.6, 0)], INK)
    mb.face([(x, y, 0.01) for x, y in shaft], color)
    mb.face([(x, y, 0.012) for x, y in tri], color)
    return mb.obj(name)


def dot_obj(name, r, color, ring=INK, rw=0.05):
    mb = MB()
    mb.oval(0, 0, 0, r + rw, r + rw, ring, seg=14)
    mb.oval(0, 0, 0.01, r, r, color, seg=14)
    return mb.obj(name)


# ---------------------------------------------------------------- the sea and the sea floor
def build_stage():
    import backdrop as bd
    out = {}
    before = set(bpy.data.objects)
    xs = breaks((-420, -90, 10), (-90, 90, 1.5), (90, 420, 10))
    sM = toon(C['sea'], tex=TEX('streaks'), name='seaTop')
    out['surface'] = sheet(xs, breaks((-320, -40, 8.0), (-40, CUT, 1.0)), lambda x, z: (x, 0.0, z), sM, uv=lambda x, z: (x / 9, z / 9))
    # the water column: flat-colour bands on the back wall, darker with depth
    mb = bd.MB()
    n = 12
    for k in range(n):
        y0, y1 = -k * (-BED / n), -(k + 1) * (-BED / n)
        col = mix_hex(C['top'], C['deep'], (k / (n - 1)) ** 0.9)
        mb.face([(-420, y1 - 0.02, ZW), (420, y1 - 0.02, ZW), (420, y0, ZW), (-420, y0, ZW)], col)
    # light shafts from the surface, a little paler, slanting
    for x0 in (-34, -21, -6, 9, 24, 38):
        mb.face([(x0, -0.05, ZW + 0.05), (x0 + 3.2, -0.05, ZW + 0.05), (x0 - 7.0, -26, ZW + 0.05)],
                toon('#ffffff', flat=True, alpha=0.10, name='shaft'))
    mb.obj('waterWall')
    # sea floor (top) and the sand in section
    fM = toon(C['sand'], tex=TEX('sand'), name='seaFloor')
    out['floor'] = sheet(xs, breaks((ZW - 1.0, CUT, 1.0)), lambda x, z: (x, BED + 0.25 * math.sin(x * 0.4 + z * 0.7), z), fM, uv=lambda x, z: (x / 9, z / 9))
    cM = toon(C['sandCut'], tex=TEX('soil'), flat=True, name='sandCut')
    out['face'] = sheet(xs, breaks((0, 1, 0.1)), lambda x, v: (x, -110 + (BED + 0.25 * math.sin(x * 0.4 + CUT * 0.7) + 110) * v, CUT), cM,
                        uv=lambda x, v: (x / 8, (-110 + (BED + 110) * v) / 8))
    r = random.Random(13)
    mb = bd.MB()
    for i in range(160):
        x, y = -90 + 180 * r.random(), -105 + 58 * r.random()
        if y > BED - 1.2:
            continue
        rr = 0.14 + 0.22 * r.random()
        sd = r.randrange(999)
        mb.oval(x, y, CUT + 0.03, rr + 0.05, rr * 0.7 + 0.05, INK, seed=sd, wob=0.06)
        mb.oval(x, y, CUT + 0.033, rr, rr * 0.7, r.choice(('#efe3cf', '#e2d3bb', '#f6ead6')), seed=sd, wob=0.06)
    # the foam line where the sea surface meets the cut
    xf = breaks((-90, 90, 0.6))
    mb.stroke([(x, 0.02 * math.sin(x * 1.3)) for x in xf], 0.16, CUT + 0.02, '#e9f8ff', steps=400, round_ends=False)
    mb.obj('bedBits')
    bd._stash([o for o in bpy.data.objects if o not in before])
    # weeds and rocks on the floor (3D, inked)
    wM, w2M, rM = toon(C['weed'], name='weed'), toon(C['weed2'], name='weed2'), toon(C['rock'], name='rock')
    rr = random.Random(7)
    for i in range(14):
        x = -26 + 52 * rr.random()
        z = ZW + 1.5 + (CUT - ZW - 3.0) * rr.random()
        h = 2.0 + 3.5 * rr.random()
        ph = rr.random() * 6
        pts = [(x + 0.35 * math.sin(ph + k * 1.4), BED + h * k / 4, z) for k in range(5)]
        tube(pts, [0.16, 0.13, 0.1, 0.07, 0.03], wM if i % 2 else w2M, steps=16, seg=6)
    for i in range(9):
        x = -24 + 48 * rr.random()
        z = ZW + 2.0 + (CUT - ZW - 3.5) * rr.random()
        s = 0.7 + 1.0 * rr.random()
        at(ball(s, rM, sx=1.4, sy=0.7, sz=1.0, seg=12), x, BED + 0.2, z)
    return out


def build_far():
    """Sun, clouds and two low islands sitting on the sea horizon (not tipped up: the sea itself is flat)."""
    import backdrop as bd
    before = set(bpy.data.objects)
    xs = breaks((-500, 500, 2.0))
    d1 = bd.waves(31, 30)

    def isles(x):
        a = max(0.0, math.cos((x + 150) / 40)) ** 2 * 9.0 + max(0.0, math.cos((x - 170) / 30)) ** 3 * 6.0
        return a + 0.8 * d1(x) - 1.5
    bd.curtain('isles', xs, isles, -300, toon('#9fcf8a', flat=True), toon('#5f8f62', flat=True), 0.3, depth=20.0)
    sky_ = dict(sun=bd._sun(), clouds=bd._clouds()[:4])
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky_


# ---------------------------------------------------------------- the submarine (cut in half along its length)
def half_hull(mat, n=70, seg=14):
    bm = bmesh.new()
    xs = [XT + (XN - XT) * i / n for i in range(n + 1)]
    rings = []
    for x in xs:
        r = rad(min(x, XN - 1e-3)) if x < XN else 0.0
        if r < 1e-3:
            rings.append([bm.verts.new((x, 0, 0))])
        else:
            rings.append([bm.verts.new((x, r * math.cos(math.pi * k / seg), -r * math.sin(math.pi * k / seg))) for k in range(seg + 1)])
    for a, b in zip(rings, rings[1:]):
        if len(b) == 1:
            for k in range(seg):
                bm.faces.new((a[k], a[k + 1], b[0]))
        else:
            for k in range(seg):
                bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    bm.faces.new(rings[0])          # flat tail end
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = kit._bm_obj('halfHull', bm, mat, smooth=True)
    return o


def build_sub():
    import backdrop as bd
    S = {}
    root = group(name='sub')
    S['root'] = root
    hM = toon(C['hull'], name='hull3d')
    hull = half_hull(hM)
    hull.parent = root
    hull.location = (0, 0, -0.08)          # its open rim sits well behind the section face
    # sail (conning tower): the back half as a box, the cut drawn on the section
    sail = at(box(1.9, 2.1, 0.55, [hM]), 0.1, 2.9, -0.42)
    sail.parent = root
    pM = toon(C['steel'], name='periscope')
    peri = group(at(cyl(0.11, 0.11, 1.3, pM, seg=10), 1.0, 4.55, -0.2), at(box(0.45, 0.2, 0.2, [pM]), 1.15, 5.2, -0.2), name='periscope')
    peri.parent = root
    # propeller
    prop = group(name='prop')
    prop.parent = root
    prop.location = (XT - 0.25, 0, -0.05)
    bM = toon('#d9573f', name='blade')
    hub = ball(0.3, toon(C['steel'], name='hub'), sx=1.3, seg=12)
    hub.parent = prop
    for k in range(3):
        a = 2 * math.pi * k / 3
        b = at(box(0.14, 1.1, 0.38, [bM]), 0, 0.6 * math.cos(a), 0.6 * math.sin(a), rot=(a, 0, 0.0))
        b.parent = prop
    S['prop'] = prop

    # ---- the section face
    mb = bd.MB()
    z = 0.02
    outlined(mb, profile(), C['hull'], z, ink=0.09)
    # sail and rudder in section (same layers)
    sail_pts = [(-0.95, 1.6), (1.15, 1.6), (1.15, 3.55), (0.95, 3.95), (0.55, 4.05), (-0.75, 4.05), (-0.95, 3.85)]
    outlined(mb, sail_pts, C['hull'], z, ink=0.09)
    rud = [(XT + 0.15, 0.2), (XT + 1.6, 0.2), (XT + 1.1, 2.0), (XT + 0.15, 2.0)]
    outlined(mb, rud, C['hull'], z - 0.005, ink=0.09)
    rud2 = [(XT + 0.15, -0.2), (XT + 1.6, -0.2), (XT + 1.1, -2.0), (XT + 0.15, -2.0)]
    outlined(mb, rud2, C['hull'], z - 0.005, ink=0.09)
    z = 0.04
    for (x0, x1) in TANKS:
        mb.face([(x, y, z) for x, y in rect(x0, YB, x1, YT)], C['air'])
    mb.face([(x, y, z) for x, y in rect(MID[0], YB, MID[1], YT)], C['room'])
    # flood holes in the bottom (always open) and vent holes on top
    z = 0.045
    for (x0, x1) in TANKS:
        for xh in (x0 + 0.7, x1 - 0.7):
            mb.face([(x, y, z) for x, y in rect(xh - 0.17, -R - 0.12, xh + 0.17, YB + 0.02)], C['slot'])
        xv = (x0 + x1) / 2
        mb.face([(x, y, z) for x, y in rect(xv - 0.15, YT - 0.02, xv + 0.15, R + 0.05)], C['slot'])
    # portholes on the sail
    for xp in (-0.35, 0.45):
        mb.oval(xp, 3.05, z, 0.3, 0.3, INK, seg=16)
        mb.oval(xp, 3.05, z + 0.005, 0.22, 0.22, C['glass'], seg=16)
    mb.obj('subSection').parent = root
    # frames of the compartments, pipes (above the water boxes)
    mb = bd.MB()
    z = 0.07
    for (x0, x1) in TANKS:
        frame(mb, x0, YB, x1, YT, 0.12, z, INK)
    frame(mb, MID[0], YB, MID[1], YT, 0.12, z, INK)
    S['pipes'] = []
    for sgn in (-1, 1):
        path = [(sgn * 1.15, -0.65), (sgn * 1.32, -0.65), (sgn * 1.32, 1.12), (sgn * 2.6, 1.12)]
        polyline(mb, path, 0.2, z + 0.005, INK)
        polyline(mb, path, 0.1, z + 0.01, C['steel'])
        S['pipes'].append(path)
    mb.obj('subFrames').parent = root
    # water in the tanks: unit-height boxes scaled by the level, and a light water line
    wM = toon(C['water'], flat=True, name='tankWater')
    S['water'], S['wline'] = [], []
    for i, (x0, x1) in enumerate(TANKS):
        mb = bd.MB()
        mb.face([(x0, 0, 0), (x1, 0, 0), (x1, 1, 0), (x0, 1, 0)], wM)
        o = mb.obj(f'tankWater{i}')
        o.parent = root
        o.location = (0, YB, 0.055)
        S['water'].append(o)
        mb = bd.MB()
        mb.face([(x0, -0.06, 0), (x1, -0.06, 0), (x1, 0.06, 0), (x0, 0.06, 0)], C['waterHi'])
        o = mb.obj(f'tankLine{i}')
        o.parent = root
        S['wline'].append(o)
    # vent flaps (hinged on their left end)
    S['flaps'] = []
    for i, (x0, x1) in enumerate(TANKS):
        xv = (x0 + x1) / 2
        mb = bd.MB()
        mb.face([(-0.06, -0.08, 0), (0.62, -0.08, 0), (0.62, 0.14, 0), (-0.06, 0.14, 0)], INK)
        mb.face([(0.0, -0.02, 0.01), (0.56, -0.02, 0.01), (0.56, 0.08, 0.01), (0.0, 0.08, 0.01)], '#d9573f')
        o = mb.obj(f'flap{i}')
        o.parent = root
        o.location = (xv - 0.28, R + 0.06, 0.09)
        S['flaps'].append(o)
    # the air bottles in the middle room
    mb = bd.MB()
    for yb in (-0.5, 0.0):
        outlined(mb, stadium(0.0, yb, 2.3, 0.44), C['bottle'], 0.0, ink=0.07)
        mb.face([(x, y, 0.02) for x, y in rect(-0.85, yb + 0.06, 0.75, yb + 0.12)], C['bottleHi'])
        mb.oval(1.18, yb, 0.02, 0.1, 0.1, C['steel'], seg=10)
        mb.oval(-1.18, yb, 0.02, 0.1, 0.1, C['steel'], seg=10)
    o = mb.obj('bottles')
    o.parent = root
    o.location = (0, -0.65, 0.095)
    S['bottles'] = o
    # the oxygen maker (pops in for the payoff)
    mb = bd.MB()
    outlined(mb, rect(-0.55, -0.5, 0.55, 0.5), C['machine'], 0.0, ink=0.08)
    mb.face([(x, y, 0.015) for x, y in rect(-0.55, 0.32, 0.55, 0.5)], '#8d97a3')
    drop = [(0.0, 0.25)] + [(0.17 * math.cos(math.pi * i / 8), -0.05 - 0.17 * math.sin(math.pi * i / 8)) for i in range(9)]
    mb.face([(x * 1.3, y * 1.3 - 0.05, 0.02) for x, y in drop], C['water'])
    mb.face([(x, y, 0.02) for x, y in rect(-0.42, -0.42, 0.42, -0.34)], INK)
    o = mb.obj('o2maker')
    o.parent = root
    o.location = (0.62, 0.4, 0.1)
    S['machine'] = o
    # moving bits: vent puffs, water coming in, jets going out, air in the pipes, oxygen bubbles
    S['puffs'] = [dot_obj('puff', 0.16 + 0.05 * (i % 2), '#ffffff', ring='#9cc7dd') for i in range(8)]
    S['chev'] = []
    for i in range(8):
        mb = bd.MB()
        mb.face([(-0.2, -0.12, 0), (0.0, 0.1, 0), (0.2, -0.12, 0), (0.0, -0.02, 0)], C['waterHi'])
        S['chev'].append(mb.obj('chev'))
    S['jets'] = [dot_obj('jet', 0.13, C['water'], ring='#1f4f8a') for i in range(12)]
    S['airdots'] = [dot_obj('airdot', 0.09, '#ffffff', ring='#5a6a7a', rw=0.03) for i in range(10)]
    S['o2'] = [dot_obj('o2', 0.15, '#ffffff', ring='#3f8fd0', rw=0.05) for i in range(6)]
    for o in S['puffs'] + S['chev'] + S['jets'] + S['airdots'] + S['o2']:
        o.parent = root
    return S


# ---------------------------------------------------------------- pressure: depth marks, arrows, the square and the circle
def build_pressure():
    import backdrop as bd
    P = {}
    # depth lines on the back wall
    P['lines'] = []
    for k in range(4):
        mb = bd.MB()
        for i in range(30):
            mb.face([(i * 2.0, -0.09, 0), (i * 2.0 + 1.2, -0.09, 0), (i * 2.0 + 1.2, 0.09, 0), (i * 2.0, 0.09, 0)], '#e9f8ff')
        o = mb.obj(f'depth{k}')
        o.location = (-30.0, -10.0 * (k + 1), ZW + 0.1)
        P['lines'].append(o)
    # side arrows: bigger with depth, pointing in
    P['side'] = []
    for k in range(4):
        L = 2.2 + 1.1 * k
        for sgn in (-1, 1):
            o = arrow_obj(f'side{k}', C['arrow'], L=L, w=0.45 + 0.13 * k, head=1.1 + 0.25 * k, hw=0.65 + 0.16 * k)
            o.location = (sgn * 10.3, -10.0 * (k + 1), CUT + 0.12)
            o.rotation_euler = (0, 0, 0 if sgn < 0 else math.pi)
            P['side'].append((o, k))
    # arrows all round the submarine (tip points and directions, relative to the hull centre)
    ring = [(-4.0, R + 0.25, -90), (2.6, R + 0.25, -90), (0.2, 4.35, -90), (-4.0, -R - 0.25, 90), (0.0, -R - 0.25, 90), (4.0, -R - 0.25, 90),
            (XT - 0.9, 0.0, 0), (XN + 0.3, 0.0, 180), (5.9, 1.55, -125), (-6.6, 1.45, -55), (5.9, -1.55, 125), (-6.6, -1.45, 55)]
    P['ring'] = []
    for i, (x, y, a) in enumerate(ring):
        o = arrow_obj(f'ring{i}', C['arrow'], L=1.8)
        P['ring'].append((o, x, y, math.radians(a)))
    # the square box and the round tube, in section
    P['dia'] = {}
    YD = -21.0
    P['YD'] = YD
    s = 2.6
    mb = bd.MB()
    outlined(mb, rect(-s, -s, s, s), C['box'], 0.0, ink=0.1)
    mb.face([(x, y, 0.02) for x, y in rect(-s + 0.42, -s + 0.42, s - 0.42, s - 0.42)], C['boxIn'])
    o = mb.obj('square')
    o.location = (-5.6, YD, CUT + 0.1)
    P['dia']['square'] = o

    def crushed(s, bow):
        """The square with its four sides pushed in (bowed toward the middle)."""
        pts = []
        corners = [(-s, -s), (s, -s), (s, s), (-s, s)]
        for e in range(4):
            (ax, ay), (bx, by) = corners[e], corners[(e + 1) % 4]
            for i in range(12):
                u = i / 12
                x, y = lerp(ax, bx, u), lerp(ay, by, u)
                k = bow * math.sin(math.pi * u) ** 0.8
                if e % 2 == 0:          # bottom / top edge: push y toward 0
                    y -= math.copysign(k, y)
                else:                   # right / left edge: push x toward 0
                    x -= math.copysign(k, x)
                pts.append((x, y))
        return pts
    mb = bd.MB()
    outer = crushed(s, 0.62)
    inner = crushed(s - 0.42, 0.7)
    big = [(x * 1.05, y * 1.05, 0.0) for x, y in outer]
    mb.face(big, INK)
    mb.face([(x, y, 0.01) for x, y in outer], C['box'])
    mb.face([(x, y, 0.02) for x, y in inner], C['boxIn'])
    # cracks at the corners
    for cx, cy in ((-s, s), (s, -s)):
        mb.stroke([(cx * 0.92, cy * 0.92), (cx * 0.7, cy * 0.78), (cx * 0.78, cy * 0.6)], 0.08, 0.03, INK, steps=4)
    o = mb.obj('squareCrushed')
    o.location = (-5.6, YD, CUT + 0.1)
    P['dia']['crushed'] = o
    mb = bd.MB()
    rr = 2.75
    mb.oval(0, 0, 0.0, rr + 0.1, rr + 0.1, INK, seg=48)
    mb.oval(0, 0, 0.01, rr, rr, C['hull'], seg=48)
    mb.oval(0, 0, 0.015, rr - 0.5, rr - 0.5, INK, seg=48)
    mb.oval(0, 0, 0.02, rr - 0.56, rr - 0.56, C['room'], seg=48)
    o = mb.obj('circle')
    o.location = (5.6, YD, CUT + 0.1)
    P['dia']['circle'] = o
    # eight arrows round each
    P['dia_arrows'] = []
    for which, cx in (('square', -5.6), ('circle', 5.6)):
        for k in range(8):
            a = 2 * math.pi * k / 8
            if which == 'circle':
                d = rr + 0.35
            else:
                d = s / max(abs(math.cos(a)), abs(math.sin(a))) + 0.35
            o = arrow_obj(f'dia{which}{k}', C['arrow'], L=1.7, w=0.34, head=0.9, hw=0.52)
            o.rotation_euler = (0, 0, a + math.pi)
            P['dia_arrows'].append((o, which, cx + d * math.cos(a), YD + d * math.sin(a), a))
    return P


# ---------------------------------------------------------------- a friendly fish
def build_fish():
    bM, fM = toon(C['fish'], name='fishBody'), toon(C['fishFin'], name='fishFin')
    body = ball(1.0, bM, sx=1.55, sy=1.0, sz=0.62, seg=24)
    # stripes: thin white rings round the body
    wM = toon('#ffffff', name='fishStripe')
    st1 = at(ball(1.0, wM, sx=0.14, sy=1.03, sz=0.66, seg=20), 0.35, 0, 0)
    st2 = at(ball(1.0, wM, sx=0.12, sy=0.82, sz=0.54, seg=20), -0.75, 0, 0)
    tail = poly([(0.0, 0.0, 0.0), (1.0, 0.85, 0.0), (0.75, 0.0, 0.0), (1.0, -0.85, 0.0)], fM)
    hinge = group(tail, name='fishTail')
    hinge.location = (1.3, 0.0, 0.0)
    top = poly([(-0.2, 0.9, 0.0), (0.7, 0.85, 0.0), (0.45, 1.45, 0.0)], fM)
    fin = poly([(-0.1, -0.25, 0.7), (0.5, -0.6, 0.75), (0.45, -0.1, 0.72)], fM)
    eyeW = at(ball(0.3, toon('#ffffff', name='eyeW'), seg=16), -0.95, 0.28, 0.42)
    pup = at(ball(0.15, toon('#241a13', name='pupil'), seg=12), -1.1, 0.3, 0.62)
    shine = no_line(at(ball(0.05, toon('#ffffff', flat=True, name='shine'), seg=8), -1.14, 0.38, 0.75))
    mouth = at(ball(0.1, toon('#c0442a', name='mouth'), sx=1.0, sy=0.6, seg=10), -1.5, -0.12, 0.2)
    g = group(body, st1, st2, hinge, top, fin, eyeW, pup, shine, mouth, name='fish')
    return g, hinge


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')

    rig = CameraRig()
    key = rig.key
    HOOK = cam(0.0, -4.0, 24, 10)
    key(0, 0.01, HOOK)
    key(T('hook', 'under') - 0.1, 1.0, cam(0.0, -9.0, 27, 8))
    key(T('hook', 'already') - 0.1, 1.0, cam(0.0, -2.8, 22, 10))
    key(T('tanks', 'big') - 0.3, 1.2, cam(0.0, -2.2, 19.5, 9))
    key(T('tanks', 'heavy') - 0.1, 2.6, cam(0.0, -16.5, 26, 7))
    key(T('up', 'need') - 0.3, 1.0, cam(0.0, -17.0, 21, 6))
    key(T('air', 'submarine') - 0.1, 1.8, cam(0.0, -3.6, 23, 10))
    key(T('t_air') - 0.3, 1.0, cam(0.0, -6.0, 28, 10))
    key(T('squeeze', 'deep') - 0.1, 2.6, cam(0.0, -26.0, 36, 8))
    key(T('squeeze', 'weight') - 0.2, 1.2, cam(0.0, -35.0, 22, 5))
    key(T('round', 'make') - 0.2, 1.2, cam(0.0, -29.0, 24, 5))
    key(T('t_round') - 0.3, 1.0, cam(0.0, -27.0, 30, 6))
    key(T('payoff') - 0.2, 1.4, cam(0.0, -17.0, 38, 8))
    key(T('payoff', 'make') - 0.2, 1.2, cam(0.0, -33.4, 14, 5))
    key(T('reframe') - 0.1, 1.2, cam(0.0, -32.0, 26, 6))
    key(T('reframe', 'lungs') + 0.1, 1.5, HOOK)
    key(LOOP - 0.15, 0.8, HOOK)

    build_stage()
    sky_ = dict(sun=None, clouds=[])
    try:
        if os.environ.get('EP_BARE'):
            raise RuntimeError('bare mode')
        sky_ = build_far()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print('[ep013] far scenery not used:', repr(e))
    S = build_sub()
    P = build_pressure()
    fish, fish_tail = build_fish()
    # little bubbles behind the submarine when it rises
    trail = [no_line(dot_obj('trail', 0.18 + 0.08 * (i % 3), '#e9f8ff', ring='#9cc7dd')) for i in range(10)]
    rr = random.Random(3)
    trail0 = [(-6.5 + 13 * rr.random(), rr.random()) for _ in trail]

    # ---- timing of the story
    fill_in = (T('tanks', 'seawater') - 0.1, T('tanks', 'until') - T('tanks', 'seawater') + 0.5)
    blow_out = (T('air', 'push') - 0.1, T('air', 'and') - T('air', 'push') + 0.3)
    refill = (T('squeeze', 'but') + 0.05, 1.1)
    final_blow = (T('reframe', 'lungs') - 0.2, 0.7)
    sink1 = (T('tanks', 'heavy') - 0.1, 2.6)
    rise1 = (T('air', 'submarine') - 0.05, 1.75)
    dive2 = (T('squeeze', 'deep') + 0.15, 3.9)
    rise2 = (T('reframe', 'lungs') + 0.1, 1.45)

    def level(t):
        return clamp01(ramp(t, *fill_in) - ramp(t, *blow_out) + ramp(t, *refill) - ramp(t, *final_blow))

    def sub_y(t):
        y = FLOAT
        y -= 0.8 * ramp(t, *fill_in) * (1 - ramp(t, *sink1))       # settles lower as the tanks fill
        y += (DEEP1 - FLOAT) * ramp(t, *sink1)
        y -= (DEEP1 - FLOAT) * ramp(t, *rise1)
        y += (DEEP2 - FLOAT) * ramp(t, *dive2)
        y -= (DEEP2 - FLOAT) * ramp(t, *rise2)
        # a little bob when it pops back up to the surface
        for t0, d in (rise1, rise2):
            u = t - (t0 + d)
            if 0 < u < 2.5:
                y += 0.45 * math.sin(u * 5.0) * math.exp(-u * 1.8)
        return y

    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = 1 - ramp(t, LOOP, 0.3, ease.in_)
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 55
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.4 + i * 0.15)

        # ---------- months go by: day and night flicker past while it stays down
        n0, n1 = T('payoff', 'stay') - 0.1, T('payoff', 'and') + 0.1
        night = 0.0
        if n0 < t < n1:
            night = (0.5 - 0.5 * math.cos(2 * math.pi * (t - n0) / ((n1 - n0) / 3))) * win(t, n0, n1, 0.2, 0.2)
        sky(mix_hex('#8ed0f4', '#1b2450', night), mix_hex('#e6f6fc', '#4a4f86', night))
        y = sub_y(t)
        dark = clamp01(-y / -DEEP2) * 0.15
        tint(mix_hex('#9fb4dd', '#5a6aa0', night), max(dark, night * 0.5))
        if sky_['sun']:
            sky_['sun'].location[1] = 92 - 160 * night

        # ---------- the submarine
        dy = (sub_y(t + 0.05) - sub_y(t - 0.05)) / 0.1
        pitch = max(-0.12, min(0.12, dy * 0.02))
        bob = 0.0
        if abs(y - FLOAT) < 1.0 and abs(dy) < 0.3:
            bob = 0.06 * math.sin(t * 1.7)
        root = S['root']
        root.location = (0.0, y + bob, ZS)
        root.rotation_euler = (0, 0, pitch)
        sq = max(win(t, T('squeeze', 'squeezes') - 0.1, T('squeeze', 'everything') + 0.4, 0.2, 0.3),
                 win(t, T('squeeze', 'presses') - 0.1, T('squeeze', 'you') + 0.3, 0.2, 0.3))
        scale(root, 1.0 + 0.02 * sq, 1.0 - 0.06 * sq, 1.0)
        S['prop'].rotation_euler = (t * 7.0, 0, 0)

        lv = level(t)
        h = YT - YB
        for i in range(2):
            w = S['water'][i]
            if lv > 0.003:
                scale(w, 1, h * lv, 1)
            else:
                scale(w, 0)
            ln = S['wline'][i]
            ln.location = (0, YB + h * lv, 0.06)
            show(ln, 0.03 < lv < 0.97)
        # vent flaps open while the tanks flood
        vent = max(win(t, T('tanks', 'open') - 0.1, T('tanks', 'heavy') + 0.2, 0.3, 0.3), win(t, refill[0] - 0.2, refill[0] + refill[1] + 0.1, 0.25, 0.25))
        for f in S['flaps']:
            f.rotation_euler = (0, 0, 1.15 * vent)
        # air puffing out of the vents while water floods in
        flooding = fill_in[0] - 0.2 < t < fill_in[0] + fill_in[1] or refill[0] - 0.1 < t < refill[0] + refill[1]
        for i, o in enumerate(S['puffs']):
            x0, x1 = TANKS[i % 2]
            u = (t * 1.4 + i * 0.27) % 1.0
            o.location = ((x0 + x1) / 2 + 0.25 * math.sin(i * 2.3 + u * 3), R + 0.3 + 2.2 * u, 0.12)
            scale(o, (1.0 - 0.5 * u) if flooding else 0)
        for i, o in enumerate(S['chev']):
            k = i % 4
            x0, x1 = TANKS[k // 2]
            xh = x0 + 0.7 if k % 2 == 0 else x1 - 0.7
            u = (t * 1.6 + (i // 4) * 0.5) % 1.0
            o.location = (xh, -R - 0.9 + 1.4 * u, 0.12)
            scale(o, 1.1 if flooding else 0)
        # water pushed out of the bottom
        blowing = blow_out[0] - 0.1 < t < blow_out[0] + blow_out[1] + 0.2 or final_blow[0] < t < final_blow[0] + final_blow[1] + 0.2
        for i, o in enumerate(S['jets']):
            k = i % 4
            x0, x1 = TANKS[k // 2]
            xh = x0 + 0.7 if k % 2 == 0 else x1 - 0.7
            u = (t * 1.5 + (i // 4) * 0.33) % 1.0
            o.location = (xh + (0.8 * u if k % 2 else -0.8 * u), -R - 0.1 - 2.0 * u, 0.12)
            scale(o, (1.0 - 0.4 * u) if blowing else 0)
        # compressed air along the pipes
        airflow = T('air', 'air') - 0.2 < t < blow_out[0] + blow_out[1] or final_blow[0] - 0.2 < t < final_blow[0] + final_blow[1]
        for i, o in enumerate(S['airdots']):
            path = S['pipes'][i % 2]
            segs = list(zip(path, path[1:]))
            Ls = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs]
            s = ((t * 3.0 + (i // 2) * sum(Ls) / 5) % sum(Ls))
            for (a, b), L in zip(segs, Ls):
                if s <= L:
                    o.location = (lerp(a[0], b[0], s / L), lerp(a[1], b[1], s / L), 0.13)
                    break
                s -= L
            scale(o, 1 if airflow else 0)
        bp = 1.0 + 0.12 * win(t, T('air', 'compressed') - 0.1, T('air', 'into'), 0.15, 0.25) * abs(math.sin((t - T('air', 'compressed')) * 9))
        scale(S['bottles'], bp)
        # the oxygen maker and its bubbles
        mk = pop(t, T('payoff', 'oxygen') - 0.2, 0.35) * live
        scale(S['machine'], mk) if mk > 0.002 else scale(S['machine'], 0)
        o2on = T('payoff', 'oxygen') < t < T('reframe', 'lungs')
        for i, o in enumerate(S['o2']):
            u = (t * 0.7 + i / 6) % 1.0
            o.location = (-0.05 - 0.55 * u - 0.35 * ((i * 0.37) % 1.0) + 0.1 * math.sin(u * 6 + i), 0.35 + 0.95 * u, 0.13)
            scale(o, (0.5 + 0.6 * math.sin(math.pi * u)) if o2on else 0)

        # trail bubbles while it rises
        rising = rise1[0] < t < rise1[0] + rise1[1] + 0.4 or rise2[0] < t < rise2[0] + rise2[1] + 0.4
        for i, o in enumerate(trail):
            x0, ph = trail0[i]
            u = (t * 1.2 + ph) % 1.0
            o.location = (x0, y - 1.0 - 4.5 * u, ZS - 2.6)
            if rising and o.location[1] < -0.4:
                scale(o, 1.0 - 0.6 * u)
            else:
                scale(o, 0)

        # ---------- pressure: depth marks and side arrows
        marks = [T('squeeze', 'every', 1) - 0.05, T('squeeze', 'ten') - 0.05, T('squeeze', 'metres') + 0.1, T('squeeze', 'down') - 0.05]
        for k, o in enumerate(P['lines']):
            lk = ramp(t, marks[k], 0.4, ease.out) * (1 - ramp(t, T('t_round') + 1.2, 0.4)) * live
            scale(o, lk, 1, 1) if lk > 0.003 else scale(o, 0)
        for o, k in P['side']:
            ak = pop_win(t, marks[k] + 0.05, T('squeeze', 'weight') - 0.25, 0.3) * live
            scale(o, ak) if ak > 0.002 else scale(o, 0)
        # arrows all round the submarine, pressing harder
        rk = pop_win(t, T('squeeze', 'weight') - 0.1, T('round', 'make') - 0.1, 0.3)
        press = ramp(t, T('squeeze', 'extra') - 0.2, 1.2)
        for i, (o, x, yy, a) in enumerate(P['ring']):
            k = rk * (0.8 + 0.5 * press)
            if rk > 0.002:
                jig = 0.15 * press * (0.5 + 0.5 * math.sin(t * 8 + i))
                o.location = (x - jig * math.cos(a), DEEP2 + yy - jig * math.sin(a), ZS + 0.6)
                o.rotation_euler = (0, 0, a)
                scale(o, k)
            else:
                scale(o, 0)

        # ---------- the square box and the round tube
        d_end = T('payoff', 'submarines')
        sqk = pop_win(t, T('round', 'make') - 0.05, d_end, 0.35) * live
        crush = t > T('round', 'evenly') - 0.05
        cr = pop(t, T('round', 'evenly') - 0.05, 0.3)
        if sqk > 0.002:
            if crush:
                scale(P['dia']['square'], 0)
                scale(P['dia']['crushed'], sqk * (0.9 + 0.1 * cr), sqk * (0.9 + 0.1 * cr), 1)
            else:
                scale(P['dia']['square'], sqk)
                scale(P['dia']['crushed'], 0)
        else:
            scale(P['dia']['square'], 0)
            scale(P['dia']['crushed'], 0)
        ck = pop_win(t, T('round', 'round') - 0.1, d_end, 0.35) * live
        scale(P['dia']['circle'], ck) if ck > 0.002 else scale(P['dia']['circle'], 0)
        ak = pop_win(t, T('round', 'circle') - 0.1, d_end, 0.3) * live
        push = win(t, T('round', 'spreads') - 0.1, T('round', 'around') + 0.6, 0.3, 0.3)
        for i, (o, which, x, yy, a) in enumerate(P['dia_arrows']):
            if ak > 0.002:
                j = 0.18 * push * (0.5 + 0.5 * math.sin(t * 9))
                if which == 'square' and crush:
                    j += 0.35 * (i % 2 == 0)
                o.location = (x - j * math.cos(a), yy - j * math.sin(a), CUT + 0.2)
                scale(o, ak)
            else:
                scale(o, 0)

        # ---------- the fish swims by
        f0, f1 = T('reframe', 'isn') - 0.3, LOOP - 0.1
        fk = pop_win(t, f0, f1, 0.4) * live
        if fk > 0.002:
            u = t - f0
            fx = max(4.6, 17.0 - 8.0 * u) - 1.2 * max(0.0, t - T('reframe', 'lungs'))
            fy = DEEP2 + 6.6 + 0.25 * math.sin(t * 3.0)
            fish.location = (fx, fy, CUT + 1.0)
            fish.rotation_euler = (0, 0, 0.06 * math.sin(t * 6.0))
            scale(fish, 1.5 * fk)
            fish_tail.rotation_euler = (0, 0.35 * math.sin(t * 9.0), 0)
        else:
            scale(fish, 0)

    return update, rig
