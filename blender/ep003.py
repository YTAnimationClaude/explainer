# Episode 003 — Venice Stands on a Forest. Blender build.
# One continuous cutaway of a lagoon: islands, a house on wooden piles driven down to hard clay, a mooring pole
# that rots in the air, a stone base against salt, a town square that is a rain funnel over a sand-filled cistern,
# and the domed church that stands on more than a million poles. Pure function of time, keyed with T(line, word).
#
# Authoring space as in episodes 1-2: x right, y up, z toward the camera, cutaway plane z = CUT.
# Depth order on the cut face (front to back): ghosts +0.13 .. cover +0.12 .. house +0.08 .. piles +0.05 .. soil 0 .. water -0.02.
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit  # noqa: E402
from kit import *      # noqa: E402,F401,F403
from base import CUT, TEX, cam  # noqa: E402
from timeline import clamp01, lerp, ease, ramp, pop, win, pop_win, CameraRig  # noqa: E402
from ep002 import rot, stick_obj, half_lathe  # noqa: E402

INK = '#241a13'
C = dict(
    marsh='#b2c878', paving='#a9a49a', pavingJoint='#7d776d',
    dryFill='#a98761', wetMud='#8c8470', clay='#c9a160', deep='#8f6c4b', line='#4b3a2a', shell='#f1e9dc',
    water='#79bfd8', waterTop='#b0dcea', wood='#c79a5e', woodDark='#9a7046', endGrain='#e6c68e', rotWood='#6f6c55',
    plaster='#e9a27d', plasterIn='#f3e4cb', brick='#c8704f', stone='#f1ece0', roof='#c8553d', wetBrick='#8a5a4e',
    window='#9fd3ef', frame='#fbf6ea', wood2='#8a5a35', sand='#ead7a6', clayLine='#b98b55', shaft='#3a2f2a',
    church='#f2ede3', dome='#aab5bd', leaf='#7cc46a', copper='#b8733f', rope='#d8c49a', mush='#efe0c6', mushCap='#c9845a',
    sky1=('#8ed0f4', '#e9f7fc'), rain=('#9aaab5', '#d8dee0'),
)

# ---------------------------------------------------------------- the land
W = 0.0          # lagoon water level
BED = -2.6       # lagoon floor
ISL = 0.5        # island top
EDGE = 2.5       # width of an island's sloping bank
ISLANDS = [(-9.0, 22.0, -16.0), (-44.0, -28.0, -14.0)]   # (x0, x1, back z): the town island and the church island
SMALL = [(-24.0, -17.0, -30.0, -24.0), (27.0, 35.0, -26.0, -19.0), (12.0, 19.0, -44.0, -37.0), (-12.0, -4.0, -52.0, -44.0),
         (40.0, 50.0, -58.0, -48.0), (-58.0, -48.0, -46.0, -38.0), (55.0, 62.0, -24.0, -18.0)]   # little islands out in the lagoon
HX0, HX1, WT = -6.4, 4.4, 1.0       # house outer walls and wall thickness
HZ = 8.0                            # house depth behind the cut
WB = -0.6                           # wall base (on the platform)
STOP = 1.4                          # top of the stone base
FL1, FL2, EAVE, RIDGE = 0.8, 5.0, 9.4, 12.0
PT = -0.9                           # pile tops (under the platform)
CX0, CX1, CY0 = 8.0, 18.0, -3.6     # cistern pit (outer)
WX = 13.0                           # the well
CHX = -36.0                         # the church


def _ss(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def h(x, z):
    best = 0.0
    for x0, x1, zb in ISLANDS:
        d = min(x - x0, x1 - x, z - zb)
        best = max(best, _ss((d + EDGE) / EDGE))
    return lerp(BED, ISL, best)


def g(x):
    return h(x, CUT)


def clay_top(x):
    return -9.6 + 0.45 * math.sin(x * 0.21) + 0.25 * math.sin(x * 0.53 + 1.0)


def pile_bottom(x):
    return clay_top(x) - 0.9


# ---------------------------------------------------------------- small builders
def rect(mb, x0, y0, x1, y1, z, col, ink=0.0):
    if ink:
        mb.face([(x0 - ink, y0 - ink, z), (x1 + ink, y0 - ink, z), (x1 + ink, y1 + ink, z), (x0 - ink, y1 + ink, z)], INK)
        z += 0.003
    mb.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], col)


def pile_mb(bd, x, w=0.42, top=PT, z=CUT + 0.05, seed=0, wood=None):
    """A pile in section: ink outline, wood, bark lines, a pointed foot and a pale top."""
    r = random.Random(seed)
    mb = bd.MB()
    b = pile_bottom(x)
    e = 0.06
    wood = wood or C['wood']
    mb.face([(x - w / 2 - e, b + 0.35, z), (x, b - 0.25 - e * 1.6, z), (x + w / 2 + e, b + 0.35, z), (x + w / 2 + e, top + e, z), (x - w / 2 - e, top + e, z)], INK)
    mb.face([(x - w / 2, b + 0.35, z + 0.003), (x, b - 0.25, z + 0.003), (x + w / 2, b + 0.35, z + 0.003), (x + w / 2, top, z + 0.003), (x - w / 2, top, z + 0.003)], wood)
    for k in range(2):
        xx = x - w * 0.22 + k * w * 0.4 + (r.random() - 0.5) * 0.05
        y0, y1 = b + 0.6 + r.random(), top - 0.5 - r.random() * 2
        mb.face([(xx - 0.025, y0, z + 0.006), (xx + 0.025, y0, z + 0.006), (xx + 0.025, y1, z + 0.006), (xx - 0.025, y1, z + 0.006)], C['woodDark'])
    mb.oval(x, top - 0.05, z + 0.008, w * 0.42, 0.07, C['endGrain'], seg=12)
    return mb


def skyline(seed, x0, x1, base, lo, hi, tower=0.12):
    """A step-shaped town silhouette: list of (x0, x1, height); returns crest(x)."""
    r = random.Random(seed)
    blocks = []
    x = x0
    while x < x1:
        wd = 2.5 + 4.0 * r.random()
        if r.random() < tower:
            blocks.append((x, x + 1.6, base + hi * (1.9 + 0.6 * r.random())))
            x += 1.6
            continue
        blocks.append((x, x + wd, base + lo + (hi - lo) * r.random()))
        x += wd
    edges = sorted({b[0] for b in blocks} | {b[1] for b in blocks})

    def crest(x):
        for a, b_, hh in blocks:
            if a <= x < b_:
                return hh
        return base
    return crest, edges


# ---------------------------------------------------------------- the stage
def build_stage():
    out = {}
    import backdrop as bd
    marshM = toon(C['marsh'], tex=TEX('grass'), name='marsh')
    xs = breaks((-340, -60, 8), (-60, 40, 0.5), (40, 260, 8), extra=(-46.5, -44, -28, -25.5, -11.5, -9, 22, 24.5))
    zs = breaks((-30, -18.5, 1.0), (-18.5, CUT, 0.5))
    out['ground'] = sheet(xs, zs, lambda x, z: (x, h(x, z), z), marshM, uv=lambda x, z: (x / 7, z / 7))
    bedM = toon('#8b7a62', flat=True, name='bed')
    zf = breaks((-120, -29, 8))
    out['bed'] = sheet(breaks((-340, 260, 10)), zf, lambda x, z: (x, h(x, z) - 0.02, z), bedM, line=False)
    # the cut face: wet mud under everything, then the layers as decals
    YB = -90.0
    faceM = toon(C['wetMud'], tex=TEX('soil'), flat=True, name='wetMud')
    vs = breaks((0, 1, 0.04))
    out['face'] = sheet(xs, vs, lambda x, v: (x, YB + (g(x) - YB) * v, CUT), faceM, uv=lambda x, v: (x / 8, (YB + (g(x) - YB) * v) / 8))
    before = set(bpy.data.objects)
    mb = bd.MB(uv=lambda x, y, z: (x / 8, y / 8))
    dryM = toon(C['dryFill'], tex=TEX('soil'), flat=True, name='dryFill')
    clayM = toon(C['clay'], tex=TEX('soil'), flat=True, name='clay')
    deepM = toon(C['deep'], tex=TEX('soil'), flat=True, name='deep')
    xf = breaks((-200, 200, 0.5))
    for a, b in zip(xf, xf[1:]):
        if g(a) > W + 0.02 and g(b) > W + 0.02:
            mb.face([(a, W, CUT + 0.01), (b, W, CUT + 0.01), (b, g(b), CUT + 0.01), (a, g(a), CUT + 0.01)], dryM)
        mb.face([(a, clay_top(a) - 3.2, CUT + 0.01), (b, clay_top(b) - 3.2, CUT + 0.01), (b, clay_top(b), CUT + 0.01), (a, clay_top(a), CUT + 0.01)], clayM)
        mb.face([(a, YB, CUT + 0.01), (b, YB, CUT + 0.01), (b, clay_top(b) - 3.2, CUT + 0.01), (a, clay_top(a) - 3.2, CUT + 0.01)], deepM)
    mb.obj('layers')
    mb = bd.MB()
    for f in (clay_top, lambda x: clay_top(x) - 3.2):
        pts = [(x, f(x)) for x in xf]
        for i in range(0, len(pts) - 1, 40):
            mb.stroke(pts[i:i + 41], 0.07, CUT + 0.02, C['line'], steps=160, round_ends=False)
    # the water table: a soft dashed line where the dry fill meets the wet mud
    x = -200.0
    while x < 200:
        if g(x) > W + 0.3 and g(x + 0.6) > W + 0.3:
            mb.stroke([(x, W), (x + 0.6, W)], 0.05, CUT + 0.02, '#5d4a37', steps=4)
        x += 1.1
    mb.obj('layer_lines')
    # shells and pebbles in the mud, stones in the clay
    r = random.Random(6)
    mb = bd.MB()
    for i in range(520):
        x, y = -90 + 160 * r.random(), -26 + 25 * r.random()
        if y > g(x) - 0.5:
            continue
        sd = r.randrange(999)
        if y > clay_top(x) + 0.3:
            if r.random() < 0.5:
                rad = 0.12 + 0.1 * r.random()
                ang = r.random() * 3
                mb.oval(x, y, CUT + 0.03, rad + 0.05, rad * 0.62 + 0.05, INK, rot=ang, seed=sd)
                mb.oval(x, y, CUT + 0.033, rad, rad * 0.62, C['shell'], rot=ang, seed=sd)
                mb.stroke([(x - rad * 0.6 * math.cos(ang), y - rad * 0.6 * math.sin(ang)), (x + rad * 0.6 * math.cos(ang), y + rad * 0.6 * math.sin(ang))], 0.03, CUT + 0.036, '#bfae98', steps=3)
        else:
            rad = 0.16 + 0.22 * r.random()
            mb.oval(x, y, CUT + 0.03, rad + 0.05, rad * 0.7 + 0.05, INK, seed=sd, wob=0.06)
            mb.oval(x, y, CUT + 0.033, rad, rad * 0.7, r.choice(('#cfc1b0', '#bdae9d', '#ddd2c3')), seed=sd, wob=0.06)
    mb.obj('shells')
    # marsh tufts along the dry cut edge
    mb = bd.MB()
    x = -90.0
    while x < 70:
        if g(x) > W + 0.3:
            bd.tuft(mb, x, g(x), CUT - 0.12 - 0.5 * r.random(), 0.42 + 0.3 * r.random(), r, dry=False)
        x += 1.2 + 2.6 * r.random()
    mb.obj('tufts')
    bd._stash([o for o in bpy.data.objects if o not in before])
    # little islands out in the lagoon ("plenty of little islands")
    r = random.Random(11)
    bushM = toon('#6fae5a', name='bush')
    for i, (x0, x1, z0, z1) in enumerate(SMALL):
        hh = lambda x, z, a=(x0, x1, z0, z1): lerp(BED, ISL * 0.8, _ss((min(x - a[0], a[1] - x, z - a[2], a[3] - z) + 1.8) / 1.8))
        sheet(breaks((x0 - 2.2, x1 + 2.2, 0.6)), breaks((z0 - 2.2, z1 + 2.2, 0.6)), lambda x, z: (x, hh(x, z), z), marshM, uv=lambda x, z: (x / 7, z / 7))
        for k in range(2 + i % 3):
            bx, bz = lerp(x0 + 1, x1 - 1, r.random()), lerp(z0 + 1, z1 - 1, r.random())
            at(ball(0.8 + 0.6 * r.random(), bushM, sy=0.8, seg=14), bx, ISL * 0.8 + 0.4, bz)
    out['marshM'] = marshM
    return out


def build_water():
    Wt = {}
    wM = toon(C['water'], tex=TEX('streaks'), flat=True, name='lagoon')
    Wt['M'] = wM
    o = poly([(-900, W, CUT), (900, W, CUT), (900, W, -900), (-900, W, -900)], wM, uv=lambda x, y, z: (x / 9, z / 9), shadow=False, line=False)
    Wt['plane'] = o
    rectM = toon(C['water'], flat=True, name='waterSec')
    topM = toon(C['waterTop'], flat=True, name='waterSecTop')
    slab([(-200, BED - 3), (200, BED - 3), (200, W), (-200, W)], rectM, CUT - 0.02, line=False)
    slab([(-200, W - 0.22), (200, W - 0.22), (200, W), (-200, W)], topM, CUT - 0.015, line=False)
    return Wt


def build_far():
    """Distant Venice and the Alps as flats that tip up for level cameras, plus sun and clouds."""
    import backdrop as bd
    before = set(bpy.data.objects)
    far = group(name='far')
    far.location = (0, 0, bd.ZH)
    bd._drive(far, 'rotation_euler', 0, f'{bd.PHI}*clamp((0.5236-atan2(cy-ty,cz-tz))/0.3142,0,1.2)')

    def hang(o):
        o.parent = far
        o.location = (0, 0, -bd.ZH)
        return o
    mats = {}
    for i, (z, base, lo, hi, col, inkc, seed) in enumerate(((-150, -0.6, 3.0, 6.0, '#f2d6bd', '#a48671', 3), (-230, -0.6, 3.5, 7.5, '#e8dccf', '#a89888', 4))):
        crest, edges = skyline(seed, -560, 520, base, lo, hi)
        xs = sorted(set(round(e + d, 3) for e in edges for d in (-0.01, 0.01)) | set(breaks((-560, 520, 2.0))))
        m = toon(col, flat=True, name=f'town{i}')
        mats[f'town{i}'] = m
        hang(bd.curtain(f'town{i}', xs, crest, z, m, toon(inkc, flat=True), 0.12 + 0.06 * i))
        # windows: small dark rows on the near town
        if i == 0:
            mb = bd.MB()
            r = random.Random(9)
            for x in breaks((-500, 480, 1.4)):
                top = crest(x)
                if top - base < 2.4:
                    continue
                for y in (base + 1.2, base + 2.6, base + 4.0):
                    if y < top - 0.8 and r.random() < 0.7:
                        mb.face([(x, y, z + 0.05), (x + 0.5, y, z + 0.05), (x + 0.5, y + 0.8, z + 0.05), (x, y + 0.8, z + 0.05)], '#8a6d5c')
            hang(mb.obj('town_windows'))
    lift = lambda x: 6 * bd._ss((-60 - x) / 160)
    xs = breaks((-760, 640, 3.0))
    zig = lambda x, s: 3.0 * abs(((x + s) / 9.0) % 2 - 1) + 1.6 * abs(((x + s) / 3.7) % 2 - 1)
    m1 = bd._peaks(21, -780, 660, 62, 8, 20, 46, -52, lift)
    m2 = bd._peaks(22, -780, 660, 80, 10, 26, 60, -54, lift)
    hang(bd.curtain('alps_front', xs, m1, -360, bd.P['mtn'], bd.P['inkFar'], 0.62, snow=lambda x: -40.5 + lift(x) + zig(x, 0), snowM=bd.P['snow']))
    hang(bd.curtain('alps_back', xs, m2, -390, bd.P['mtn2'], bd.P['inkFar'], 0.66, snow=lambda x: -36.0 + lift(x) + zig(x, 5), snowM=bd.P['snow']))
    sky = dict(sun=bd._sun(), clouds=bd._clouds())
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky


# ---------------------------------------------------------------- the house
def build_house():
    import backdrop as bd
    H = {}
    plM = toon(C['plaster'], name='plaster')
    inM = toon(C['plasterIn'], name='plasterIn')
    zb = CUT - HZ
    parts = []
    # side walls and back wall (behind the cut), floors, roof
    for x0 in (HX0, HX1 - WT):
        parts.append(at(box(WT, EAVE - WB, HZ, [plM]), x0 + WT / 2, (EAVE + WB) / 2, CUT - HZ / 2 - 0.01))
    parts.append(at(box(HX1 - HX0, EAVE - WB, WT, [plM]), (HX0 + HX1) / 2, (EAVE + WB) / 2, zb - WT / 2))
    inner = poly([(HX0 + WT, FL1, zb + 0.01), (HX1 - WT, FL1, zb + 0.01), (HX1 - WT, EAVE, zb + 0.01), (HX0 + WT, EAVE, zb + 0.01)], inM)
    parts.append(inner)
    floorM = toon('#b98a5a', tex=TEX('straw'), name='floorboards')
    parts.append(at(box(HX1 - HX0 - 2 * WT, FL1 - ISL + 0.02, HZ, [toon('#d8cbb4', name='floorStone')]), (HX0 + HX1) / 2, (FL1 + ISL) / 2, CUT - HZ / 2 - 0.02))
    parts.append(at(box(HX1 - HX0 - 2 * WT, 0.3, HZ, [floorM]), (HX0 + HX1) / 2, FL2 + 0.15, CUT - HZ / 2 - 0.02))
    roofM = toon(C['roof'], tex=TEX('bricks'), name='roof')
    mid = (HX0 + HX1) / 2
    for sgn in (-1, 1):
        xe = mid + sgn * ((HX1 - HX0) / 2 + 0.6)
        parts.append(poly([(xe, EAVE - 0.3, CUT - 0.01), (mid, RIDGE, CUT - 0.01), (mid, RIDGE, zb - WT - 0.6), (xe, EAVE - 0.3, zb - WT - 0.6)], roofM,
                          uv=lambda x, y, z: (z / 2, (x + y) / 2)))
    parts.append(poly([(HX0 - 0.6, EAVE - 0.3, zb - WT - 0.6), (HX1 + 0.6, EAVE - 0.3, zb - WT - 0.6), (mid, RIDGE, zb - WT - 0.6)], plM))
    # a funnel chimney, very Venetian
    chM = toon('#e9c3a0', name='chimney')
    parts.append(at(cyl(0.32, 0.36, 2.2, chM, seg=16), mid + 2.6, RIDGE - 0.4, zb + 1.5))
    parts.append(at(cyl(0.75, 0.3, 0.9, chM, seg=16), mid + 2.6, RIDGE + 1.1, zb + 1.5))
    # windows on the back wall, furniture
    for x in (mid - 2.2, mid + 2.2):
        for y in (2.2, 6.4):
            parts.append(poly([(x - 0.75, y, zb + 0.02), (x + 0.75, y, zb + 0.02), (x + 0.75, y + 1.7, zb + 0.02), (x - 0.75, y + 1.7, zb + 0.02)], toon(C['frame'], name='frame')))
            parts.append(poly([(x - 0.6, y + 0.15, zb + 0.03), (x + 0.6, y + 0.15, zb + 0.03), (x + 0.6, y + 1.4, zb + 0.03), (x, y + 1.62, zb + 0.03), (x - 0.6, y + 1.4, zb + 0.03)], toon(C['window'], name='glass')))
    tabM = toon(C['wood2'], name='furniture')
    parts.append(at(box(2.0, 0.15, 1.2, [tabM]), mid - 0.8, FL1 + 1.1, CUT - 4.0))
    for dx in (-0.85, 0.85):
        parts.append(at(box(0.12, 1.05, 0.12, [tabM]), mid - 0.8 + dx, FL1 + 0.52, CUT - 4.0))
    parts.append(at(box(2.6, 0.6, 1.5, [toon('#e9edf3', name='sheet')]), mid + 0.6, FL2 + 0.6, CUT - 5.5))
    parts.append(at(box(0.8, 0.25, 1.2, [toon('#ffffff', name='pillow')]), mid + 1.5, FL2 + 1.0, CUT - 5.5))
    parts.append(at(box(2.8, 0.25, 1.7, [tabM]), mid + 0.6, FL2 + 0.42, CUT - 5.5))
    # the section: walls, floors and the roof gable
    secM = toon(C['brick'], tex=TEX('bricks'), flat=True, name='brickSec')
    for x0 in (HX0, HX1 - WT):
        parts.append(slab([(x0, WB), (x0 + WT, WB), (x0 + WT, EAVE), (x0, EAVE)], secM, CUT + 0.08, uv_scale=1.2))
    parts.append(slab([(HX0 + WT, ISL), (HX1 - WT, ISL), (HX1 - WT, FL1), (HX0 + WT, FL1)], toon('#d8cbb4', flat=True, name='floorSec'), CUT + 0.08))
    parts.append(slab([(HX0 + WT, FL2), (HX1 - WT, FL2), (HX1 - WT, FL2 + 0.3), (HX0 + WT, FL2 + 0.3)], toon('#b98a5a', flat=True, name='floor2Sec'), CUT + 0.08))
    parts.append(slab([(HX0 - 0.6, EAVE - 0.3), (HX1 + 0.6, EAVE - 0.3), (mid, RIDGE), ], toon(C['roof'], flat=True, name='roofSec'), CUT + 0.08))
    parts.append(slab([(HX0 + 0.2, EAVE + 0.05), (HX1 - 0.2, EAVE + 0.05), (mid, RIDGE - 0.6)], toon('#7a4b33', flat=True, name='attic'), CUT + 0.085, line=False))
    H['g'] = group(*parts, name='house')
    # the wet band climbing the bricks (scaled in y from the wall base), salt crust specks on it
    wets = []
    mb = bd.MB()
    for x0 in (HX0, HX1 - WT):
        mb.face([(x0 + 0.02, 0, CUT + 0.09), (x0 + WT - 0.02, 0, CUT + 0.09), (x0 + WT - 0.02, 1, CUT + 0.09), (x0 + 0.02, 1, CUT + 0.09)], toon(C['wetBrick'], tex=TEX('bricks'), flat=True, name='wetBrick'))
    r = random.Random(4)
    for x0 in (HX0, HX1 - WT):
        for _ in range(16):
            mb.oval(x0 + 0.1 + (WT - 0.2) * r.random(), 0.15 + 0.8 * r.random(), CUT + 0.095, 0.05, 0.035, '#ffffff', seg=8)
    wet = mb.obj('wet')
    H['wet'] = group(wet, name='wetG')
    H['wet'].location = (0, WB, 0)
    # the white Istrian stone base: in section and as a band on the 3D walls
    stM = toon(C['stone'], name='istrian')
    mb = bd.MB()
    for x0 in (HX0, HX1 - WT):
        rect(mb, x0 - 0.04, WB, x0 + WT + 0.04, STOP, CUT + 0.1, C['stone'], ink=0.05)
        for y in (WB + 0.65, WB + 1.3):
            rect(mb, x0, y - 0.025, x0 + WT, y + 0.025, CUT + 0.11, '#c9c1b2')
    band = [mb.obj('stone_sec')]
    for x0 in (HX0, HX1 - WT):
        band.append(at(box(WT + 0.06, STOP - WB, HZ - 0.02, [stM]), x0 + WT / 2, (STOP + WB) / 2, CUT - HZ / 2 - 0.01))
    band.append(at(box(HX1 - HX0 + 0.06, STOP - WB, WT + 0.06, [stM]), (HX0 + HX1) / 2, (STOP + WB) / 2, zb - WT / 2))
    H['stone'] = group(*band, name='stoneBase')
    H['stone'].parent = H['g']
    H['wet'].parent = H['g']
    # brick crumbs that fall off at "crumbles"
    crM = toon(C['brick'], name='crumb')
    H['crumbs'] = []
    for i in range(7):
        x0 = (HX0, HX1 - WT)[i % 2]
        c = box(0.32, 0.18, 0.22, [crM])
        c['home'] = (x0 + 0.15 + 0.7 * r.random(), WB + 0.6 + 0.9 * r.random(), CUT + 0.18)
        H['crumbs'].append(c)
    # the platform of planks on the pile heads, and the mud that covers the sinking house
    mb = bd.MB()
    rect(mb, HX0 - 0.5, PT - 0.02, HX1 + 0.5, WB, CUT + 0.07, '#b78c58', ink=0.05)
    for x in breaks((HX0 - 0.5, HX1 + 0.5, 1.4))[1:-1]:
        rect(mb, x - 0.025, PT, x + 0.025, WB, CUT + 0.075, '#8a6a44')
    H['platform'] = mb.obj('platform')
    mb = bd.MB(uv=lambda x, y, z: (x / 8, y / 8))
    xs = breaks((HX0 - 1.0, HX1 + 1.0, 0.25))
    dryM = toon(C['dryFill'], tex=TEX('soil'), flat=True, name='dryFill')
    wetM = toon(C['wetMud'], tex=TEX('soil'), flat=True, name='wetMud')
    for a, b in zip(xs, xs[1:]):
        mb.face([(a, W, CUT + 0.12), (b, W, CUT + 0.12), (b, g(b), CUT + 0.12), (a, g(a), CUT + 0.12)], dryM)
        mb.face([(a, -5.0, CUT + 0.12), (b, -5.0, CUT + 0.12), (b, W, CUT + 0.12), (a, W, CUT + 0.12)], wetM)
    H['cover'] = mb.obj('mud_cover')
    return H


# ---------------------------------------------------------------- piles
def build_piles():
    import backdrop as bd
    P = {}
    xs = [HX0 + 0.5 + i * 0.85 for i in range(12)]
    P['house'] = []
    for i, x in enumerate(xs):
        o = pile_mb(bd, x, seed=i).obj('pile')
        P['house'].append(o)
    P['first'] = 5
    # the pile driver: three poles and a heavy block
    woodM = toon(C['wood2'], name='rig')
    px = xs[P['first']]
    legs = [tube([(px + dx, ISL, CUT - 0.3 + dz), (px, 12.6, CUT - 0.3)], 0.09, woodM, steps=2, seg=8) for dx, dz in ((-2.2, 0.6), (2.2, 0.6), (0, -2.2))]
    P['rig'] = group(*legs, at(cyl(0.16, 0.16, 0.5, woodM, seg=10), px, 12.7, CUT - 0.3), name='rig')
    block = box(0.9, 0.8, 0.9, [toon('#6d6a66', name='ram')])
    rope_ = cyl(0.03, 0.03, 1.0, toon(C['rope'], name='rope'), seg=6)
    P['ram'] = group(block, name='ram')
    P['ropeG'] = group(rope_, name='ramRope')
    rope_.location = (0, 0.5, 0)
    # pile heads seen from above in the house footprint ("thousands, packed side by side")
    endM = toon(C['endGrain'], name='endGrain')
    heads = []
    for i in range(12):
        for j in range(9):
            x, z = HX0 + 0.5 + i * 0.85, CUT - 0.5 - j * 0.85
            d = disc(0.3, endM, sx=1, sy=1, seg=12)
            d.location = (x, ISL + 0.05, z)
            d.rotation_euler = (-math.pi / 2, 0, 0)
            d['d'] = j + abs(i - 5.5) * 0.4
            heads.append(d)
    P['heads'] = heads
    # the church's dense foundation (visible all along)
    mbs = []
    x = CHX - 6.6
    k = 0
    while x < CHX + 6.6:
        mbs.append(pile_mb(bd, x, w=0.34, seed=100 + k))
        x += 0.44
        k += 1
    church_piles = []
    for mb in mbs:
        church_piles.append(mb.obj('cpile'))
    P['church'] = kit.join(*church_piles, name='church_piles')
    mb = bd.MB()
    rect(mb, CHX - 7.0, PT - 0.02, CHX + 7.0, WB, CUT + 0.07, '#b78c58', ink=0.05)
    P['church_plat'] = mb.obj('church_platform')
    # upside-down tree crowns under the piles (the reframe)
    ghostM = toon('#9ad883', flat=True, alpha=0.0, name='ghost')
    rimM = toon('#3d7a37', flat=True, alpha=0.0, name='ghostRim')
    balls = []
    crowns = [(xs[i] + 0.42, 2.5) for i in range(0, 12, 3)] + [(CHX - 5.4 + 2.7 * i, 2.4) for i in range(5)]
    for k, (x, R) in enumerate(crowns):
        b = pile_bottom(x) - 0.25
        r = random.Random(40 + k)
        lobes = [(0.0, -R * 0.55, R * 0.62)]
        for j in range(9):   # a ring of lobes: a round tree crown hanging upside down from the pile tips
            a = math.pi * (0.15 + 0.7 * j / 8)
            lobes.append((R * 0.78 * math.cos(a), -R * 0.55 - R * 0.62 * math.sin(a), R * (0.3 + 0.08 * r.random())))
        lobes.append((0.0, -0.1, R * 0.33))
        for dx, dy, rr in lobes:
            balls.append(at(ball(rr, ghostM, sx=1.0, sy=0.9, sz=0.01, seg=16), x + dx, b + dy, CUT + 0.135 + 0.0004 * k))
            balls.append(at(ball(rr + 0.08, rimM, sx=1.0, sy=0.9, sz=0.01, seg=16), x + dx, b + dy, CUT + 0.127 + 0.0004 * k))
    P['ghost'] = no_shadow(no_line(kit.join(*balls, name='ghosts')))
    P['ghostM'] = ghostM
    P['rimM'] = rimM
    return P


# ---------------------------------------------------------------- the mooring pole that rots
def build_pole():
    woodM = toon('#8d6c4a', name='poleWood')
    PX, PZ = -15.0, CUT - 2.2
    low = [at(cyl(0.22, 0.24, 2.9 + 1.5, woodM, seg=12), PX + dx, (BED - 1.5 + 0.3) / 2, PZ + dz) for dx, dz in ((-0.2, 0), (0.2, 0.05), (0, -0.3))]
    up = [at(cyl(0.2, 0.22, 3.6, woodM, seg=12), dx, 1.8, dz) for dx, dz in ((-0.2, 0), (0.2, 0.05), (0, -0.3))]
    up.append(at(cyl(0.48, 0.48, 0.22, toon('#3a2e26', name='band'), seg=16), 0, 2.4, -0.08))
    lower = group(*low, name='poleLow')
    upper = group(*up, name='poleUp')
    upper.location = (PX, 0.3, PZ)
    capM, stemM = toon(C['mushCap'], name='mushCap'), toon(C['mush'], name='mushStem')
    mush = []
    r = random.Random(2)
    for i in range(9):
        a = -0.9 + 1.8 * r.random()
        y = 0.2 + 2.6 * r.random()
        s = 1.3 + 0.6 * r.random()
        st = at(cyl(0.05 * s, 0.06 * s, 0.18 * s, stemM, seg=8), 0, 0.09 * s, 0)
        cp = at(dome(0.16 * s, capM, sy=0.6, seg=12), 0, 0.17 * s, 0)
        m_ = group(st, cp, name='mush')
        m_.parent = upper
        m_.location = (0.42 * math.sin(a) - 0.05, y, 0.42 * math.cos(a))
        rot(m_, 0, 0, -0.9 * math.sin(a))
        mush.append(m_)
    return dict(lower=lower, upper=upper, mush=mush, M=woodM, PX=PX, PZ=PZ)


# ---------------------------------------------------------------- the square and its cistern
def build_cistern():
    import backdrop as bd
    S = {}
    pavM = toon(C['paving'], tex=TEX('bricks'), name='paving')
    S['paving3d'] = sheet(breaks((HX1 + 0.6, 21.5, 1.0)), breaks((-14.5, CUT, 1.0)), lambda x, z: (x, ISL + 0.04, z), pavM, uv=lambda x, z: (x / 2.2, z / 2.2))
    mb = bd.MB()
    rect(mb, HX1 + 0.6, ISL - 0.32, 21.5, ISL + 0.04, CUT + 0.08, C['paving'], ink=0.04)
    for x in breaks((HX1 + 0.6, 21.5, 1.1))[1:-1]:
        rect(mb, x - 0.02, ISL - 0.32, x + 0.02, ISL + 0.04, CUT + 0.086, C['pavingJoint'])
    for gx in (9.0, 17.0):   # grates
        rect(mb, gx - 0.45, ISL - 0.34, gx + 0.45, ISL + 0.05, CUT + 0.09, '#3b3631', ink=0.03)
        for k in range(4):
            rect(mb, gx - 0.4 + k * 0.25, ISL - 0.3, gx - 0.33 + k * 0.25, ISL + 0.02, CUT + 0.095, '#6d6862')
    S['paving'] = mb.obj('paving_sec')
    # the tank: clay lining, sand, the brick shaft and the channels under the grates
    mb = bd.MB(uv=lambda x, y, z: (x / 4, y / 4))
    clayM = toon(C['clayLine'], tex=TEX('soil'), flat=True, name='clayLining')
    sandM = toon(C['sand'], tex=TEX('sand'), flat=True, name='sandFill')
    brickM = toon(C['brick'], tex=TEX('bricks'), flat=True, name='shaftBrick')
    mb.face([(CX0 - 0.06, CY0 - 0.06, CUT + 0.05), (CX1 + 0.06, CY0 - 0.06, CUT + 0.05), (CX1 + 0.06, ISL - 0.3, CUT + 0.05), (CX0 - 0.06, ISL - 0.3, CUT + 0.05)], INK)
    mb.face([(CX0, CY0, CUT + 0.052), (CX1, CY0, CUT + 0.052), (CX1, ISL - 0.32, CUT + 0.052), (CX0, ISL - 0.32, CUT + 0.052)], clayM)
    sx0, sx1, sy0 = CX0 + 0.5, CX1 - 0.5, CY0 + 0.5
    mb.face([(sx0, sy0, CUT + 0.055), (sx1, sy0, CUT + 0.055), (sx1, ISL - 0.32, CUT + 0.055), (sx0, ISL - 0.32, CUT + 0.055)], sandM)
    r = random.Random(3)
    for _ in range(90):
        x, y = lerp(sx0 + 0.1, sx1 - 0.1, r.random()), lerp(sy0 + 0.1, ISL - 0.45, r.random())
        if abs(x - WX) < 0.9:
            continue
        mb.oval(x, y, CUT + 0.057, 0.06, 0.045, '#c9b07c', seg=8)
    for gx in (9.0, 17.0):
        rect(mb, gx - 0.35, ISL - 1.2, gx + 0.35, ISL - 0.32, CUT + 0.058, '#6b5a4a', ink=0.04)
    S['tank'] = mb.obj('tank')
    mb = bd.MB(uv=lambda x, y, z: (x / 1.2, y / 1.2))
    rect(mb, WX - 0.95, sy0, WX + 0.95, ISL + 0.04, CUT + 0.065, brickM, ink=0.05)
    rect(mb, WX - 0.45, sy0 + 0.2, WX + 0.45, ISL + 0.06, CUT + 0.07, C['shaft'])
    for k in range(5):
        rect(mb, WX - 0.95, sy0 + 0.15 + k * 0.18, WX - 0.45, sy0 + 0.22 + k * 0.18, CUT + 0.072, '#2b2421')
        rect(mb, WX + 0.45, sy0 + 0.15 + k * 0.18, WX + 0.95, sy0 + 0.22 + k * 0.18, CUT + 0.072, '#2b2421')
    S['shaft'] = mb.obj('shaft')
    # water in the sand and in the shaft (scaled up from the tank floor)
    wsM = toon('#5fb3e0', flat=True, alpha=0.55, name='sandWater')
    S['sandWater'] = group(slab([(sx0, 0), (sx1, 0), (sx1, 1), (sx0, 1)], wsM, CUT + 0.06, line=False), name='sandWater')
    S['sandWater'].location = (0, sy0, 0)
    S['shaftWater'] = group(slab([(WX - 0.45, 0), (WX + 0.45, 0), (WX + 0.45, 1), (WX - 0.45, 1)], toon('#5aa9d6', flat=True, name='shaftWater'), CUT + 0.075, line=False), name='shaftWater')
    S['shaftWater'].location = (0, sy0 + 0.2, 0)
    S['sy0'] = sy0
    # drops seeping through the sand
    dropM = toon('#4aa8e0', flat=True, name='drop')
    S['drops'] = [no_shadow(no_line(ball(0.09, dropM, sz=0.2, seg=10))) for _ in range(14)]
    # the well-head (cut in half), its iron arch and pulley, the bucket on a rope
    stoneM = toon(C['stone'], name='wellhead')
    prof = [(1.15, 0.0), (1.15, 0.18), (0.95, 0.22), (1.02, 0.6), (0.98, 1.0), (1.12, 1.05), (1.12, 1.2), (0.62, 1.2), (0.62, 0.0)]
    wh = half_lathe(prof, stoneM, seg=24, name='wellhead')
    wh.location = (WX, ISL + 0.04, CUT - 0.01)
    mb = bd.MB()
    for sgn in (-1, 1):
        rect(mb, min(WX + sgn * 0.62, WX + sgn * 1.15), ISL + 0.04, max(WX + sgn * 0.62, WX + sgn * 1.15), ISL + 1.24, CUT + 0.08, C['stone'], ink=0.05)
    whs = mb.obj('wellhead_sec')
    ironM = toon('#3b3a40', name='iron')
    arch = tube([(WX - 1.0, ISL + 1.2, CUT - 0.35), (WX - 0.8, ISL + 2.6, CUT - 0.35), (WX, ISL + 3.1, CUT - 0.35), (WX + 0.8, ISL + 2.6, CUT - 0.35), (WX + 1.0, ISL + 1.2, CUT - 0.35)],
                0.06, ironM, steps=20, seg=8)
    pul = at(cyl(0.22, 0.22, 0.12, ironM, seg=16), WX, ISL + 2.85, CUT + 0.05, rot=(math.pi / 2, 0, 0))
    S['well'] = group(wh, whs, arch, pul, name='well')
    bucket = group(at(cyl(0.3, 0.24, 0.45, toon(C['copper'], name='copper'), seg=16), 0, 0.22, 0),
                   tube([(-0.3, 0.42, 0), (0, 0.75, 0), (0.3, 0.42, 0)], 0.025, ironM, steps=8, seg=6), name='bucket')
    S['bucket'] = bucket
    rope = cyl(0.025, 0.025, 1.0, toon(C['rope'], name='rope'), seg=6)
    rope.location = (0, -0.5, 0)
    S['rope'] = group(rope, name='wellRope')
    # rain cloud and rain
    cloudM = toon('#8b929b', shade=0.86, name='raincloud')
    rc = group(*[at(ball(r_, cloudM, seg=20), x, y, z) for x, y, z, r_ in
                 [(0, 0, 0, 1.5), (1.6, 0.2, 0.1, 1.2), (-1.7, 0.1, 0, 1.25), (0.7, 0.9, -0.2, 1.1), (-0.7, 0.8, 0.1, 1.0), (2.9, -0.2, 0, 0.8), (-2.9, -0.2, 0, 0.8)]], name='raincloud')
    no_shadow(rc)
    rc.scale = (2.4, 1.6, 1.1)
    S['cloud'] = rc
    rainM = toon('#7fbfe6', flat=True, name='rain')
    S['rain'] = [no_shadow(no_line(ball(0.05, rainM, sy=4.0, seg=6))) for _ in range(46)]
    filmM = toon('#6cc0ea', flat=True, name='film')
    mb = bd.MB()
    rect(mb, HX1 + 0.8, ISL + 0.05, 21.3, ISL + 0.12, CUT + 0.1, filmM)
    S['film'] = mb.obj('film')
    return S


# ---------------------------------------------------------------- the church
def build_church():
    wM = toon(C['church'], name='churchStone')
    dM = toon(C['dome'], name='dome')
    cz = CUT - 6.0
    parts = [at(cyl(4.0, 4.1, 6.2, wM, seg=8), CHX, ISL + 3.1, cz)]
    parts.append(at(cyl(3.1, 3.2, 1.6, wM, seg=16), CHX, ISL + 7.0, cz))
    parts.append(at(dome(3.3, dM, sy=1.2, seg=28), CHX, ISL + 7.8, cz))
    parts.append(at(cyl(0.7, 0.75, 1.4, wM, seg=12), CHX, ISL + 12.2, cz))
    parts.append(at(dome(0.8, dM, sy=1.3, seg=16), CHX, ISL + 12.9, cz))
    parts.append(at(cyl(0.08, 0.08, 1.1, toon('#d8b24a', name='gold'), seg=6), CHX, ISL + 14.4, cz))
    # volutes as big scrolls around the drum
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        parts.append(at(ball(0.75, wM, sx=0.6, sy=1.0, sz=1.0, seg=12), CHX + 4.1 * math.cos(a), ISL + 6.3, cz + 4.1 * math.sin(a)))
    # the front with columns and a pediment
    fz = cz + 4.0
    parts.append(at(box(6.4, 7.2, 0.8, [wM]), CHX, ISL + 3.6, fz))
    parts.append(poly([(CHX - 3.4, ISL + 7.2, fz + 0.41), (CHX + 3.4, ISL + 7.2, fz + 0.41), (CHX, ISL + 9.0, fz + 0.41)], wM))
    for dx in (-2.4, -0.9, 0.9, 2.4):
        parts.append(at(cyl(0.28, 0.3, 6.2, wM, seg=12), CHX + dx, ISL + 3.3, fz + 0.6))
    parts.append(at(box(1.6, 3.0, 0.1, [toon('#6b4a35', name='door')]), CHX, ISL + 1.5, fz + 0.45))
    parts.append(at(box(8.0, 0.6, 2.4, [wM]), CHX, ISL + 0.3, fz + 1.3))
    for sgn in (-1, 1):
        parts.append(at(cyl(0.8, 0.8, 7.5, wM, seg=10), CHX + sgn * 4.0, ISL + 3.75, cz - 6.0))
        parts.append(at(cone(0.95, 1.6, dM, seg=10), CHX + sgn * 4.0, ISL + 8.3, cz - 6.0))
    return group(*parts, name='church')


def build_gondola():
    blk = toon('#2b2a30', name='gondola')
    hull = ball(1.0, blk, sx=4.2, sy=0.42, sz=0.62, seg=24)
    prow = tube([(3.6, 0.2, 0), (4.3, 0.8, 0), (4.4, 1.5, 0)], 0.09, blk, steps=8, seg=8)
    ferro = at(box(0.1, 0.6, 0.35, [toon('#d9dde2', name='ferro')]), 4.45, 1.75, 0)
    stern = tube([(-3.6, 0.2, 0), (-4.2, 0.9, 0)], 0.09, blk, steps=6, seg=8)
    seat = at(box(1.4, 0.3, 0.9, [toon('#b0303a', name='seat')]), -0.4, 0.38, 0)
    return group(hull, prow, ferro, stern, seat, name='gondola')


def straw_hat(self):
    """Monkey-patched onto figures.Man: a straw boater instead of the turban."""
    import figures as F
    R = F.HEAD_R
    straw, band = toon('#ead27c', name='straw'), toon('#c8352e', name='hatband')
    crown = at(cyl(R * 0.86, R * 0.9, 0.22, straw, seg=24), 0, R * 0.72, -0.01)
    rib = at(cyl(R * 0.91, R * 0.91, 0.07, band, seg=24), 0, R * 0.66, -0.01)
    brim = at(cyl(R * 1.55, R * 1.55, 0.035, straw, seg=28), 0, R * 0.6, -0.01)
    return [crown, rib, brim]


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')
    import backdrop as bd

    # ------------------------------------------------------------ camera
    rig = CameraRig()
    key = rig.key
    HOOK = cam(3.0, 0.8, 25, 14)
    WIDE = cam(4.0, -1.5, 34, 12)
    key(0, 0.01, HOOK)
    key(T('sink') - 0.1, 1.2, cam(-1.0, 0.0, 19, 12))
    key(T('piles') - 0.1, 1.3, cam(-1.0, -2.5, 22, 8))
    key(T('piles', 'thousands') - 0.4, 1.3, cam(-1.0, 0.5, 19, 42))
    key(T('t_piles') - 0.3, 1.2, WIDE)
    key(T('rot') - 0.2, 1.3, cam(-14.5, 1.2, 11, 10))
    key(T('mud') - 0.1, 1.4, cam(-1.0, -4.0, 20, 6))
    key(T('t_mud') - 0.3, 1.2, WIDE)
    key(T('salt') - 0.2, 1.3, cam(-6.9, 0.8, 8.5, 6))
    key(T('stone') - 0.1, 1.2, cam(-3.6, 1.2, 11.5, 8))
    key(T('t_stone') - 0.3, 1.2, WIDE)
    key(T('drink') - 0.2, 1.3, cam(-8.6, 1.2, 9.5, 10))
    key(T('square') - 0.1, 1.4, cam(13.0, 0.5, 17, 12))
    key(T('square', 'soaks') - 0.3, 1.2, cam(13.0, -1.0, 15, 6))
    key(T('well') - 0.2, 1.1, cam(13.0, 0.4, 12.5, 8))
    key(T('t_well') - 0.3, 1.2, cam(9.0, 0.0, 24, 12))
    key(T('payoff') - 0.2, 1.8, cam(CHX, 4.0, 27, 12))
    key(T('payoff', 'million') - 0.5, 1.3, cam(CHX, -3.5, 22, 6))
    key(T('payoff', 'some') - 0.3, 2.0, cam(-12.0, 1.0, 62, 10))
    key(T('reframe') - 0.2, 1.6, cam(-1.0, -4.5, 26, 6))
    key(LOOP - 0.15, 0.8, HOOK)

    # ------------------------------------------------------------ build
    stage = build_stage()
    Wt = build_water()
    sky_ = dict(sun=None, clouds=[])
    try:
        if os.environ.get('EP_BARE'):
            raise RuntimeError('bare mode')
        sky_ = build_far()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print('[ep003] far scenery not used:', repr(e))
    H = build_house()
    P = build_piles()
    pole = build_pole()
    S = build_cistern()
    build_church()
    gon = build_gondola()
    import figures
    figures.Man._turban = straw_hat
    figures.PAL.update(robe='#f4f1ea', trim='#2b4f86', trouser='#2e3040', belt='#2b4f86')
    man = figures.make_man()

    house_piles = P['house']
    pile_x = [HX0 + 0.5 + i * 0.85 for i in range(12)]
    first = P['first']

    def pile_offset(i, t):
        """How far above its final place pile i is (0 = driven home)."""
        start = ISL + 0.3 - pile_bottom(pile_x[i])
        if i == first:
            k = clamp01((t - T('piles', 'hammer')) / (T('piles', 'clay') - T('piles', 'hammer')))
            n = 7
            f = k * n
            step = min(n, math.floor(f))
            ph = f - step
            hit = _ss(clamp01((ph - 0.72) / 0.12)) if step < n else 0.0
            return start * (1 - (step + hit) / n), ph
        t0 = T('piles', 'clay') + 0.25 + (i if i < first else i - 1) * 0.08
        return start * (1 - ease.out(clamp01((t - t0) / 0.35))) + 0.0 * (t < t0) + start * (t < t0) * 0, 0.0

    # ================================================================ per-frame update
    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        reset = ramp(t, LOOP, 0.3, ease.in_)          # 1 = back to the empty lagoon
        live = 1 - reset
        # ---------- sky
        rainy = win(t, T('square', 'rain') - 0.8, T('square', 'tank'), 0.6, 0.8)
        sky(mix_hex(C['sky1'][0], C['rain'][0], rainy * 0.8), mix_hex(C['sky1'][1], C['rain'][1], rainy * 0.8))
        tint('#c9d2dc', rainy * 0.12)
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 62
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.5 + i * 0.15)
        gon.location = (-23.0 + 3.0 * math.sin(t * 0.07), W - 0.05, CUT - 6.5)
        rot(gon, 0, 0.0, 0.02 * math.sin(t * 1.3))

        # ---------- the house: dropped on mud (sinks), gone, back on the piles
        g_ = H['g']
        drop_in = pop(t, T('sink', 'stone') - 0.1, 0.35)
        sinking = ramp(t, T('sink', 'slowly') - 0.1, T('sink', 'it') - T('sink', 'slowly') + 0.4, ease.inOut)
        out1 = ramp(t, T('piles') - 0.05, 0.3, ease.in_)
        back = pop(t, T('t_piles', 'forest') - 0.3, 0.4) * live
        if t < T('piles'):
            k = drop_in * (1 - out1)
            g_.location = (0, (ISL - WB) * 1.0 - 3.6 * sinking, 0)
            rot(g_, 0, 0, 0.08 * sinking)
            scale(g_, k if k > 0.002 else 0)
        else:
            g_.location = (0, 0, 0)
            rot(g_, 0, 0, 0)
            scale(g_, back if back > 0.002 else 0)
        show(H['cover'], T('sink', 'stone') - 0.2 < t < T('piles'))
        on_house = (t < T('piles') and drop_in > 0.002) or (t >= T('piles') and back > 0.002)
        # salt: the wet band climbs the bricks, bricks crumble; the stone base keeps it out
        stone_k = pop(t, T('stone', 'white') - 0.1, 0.35) * live
        climb = ramp(t, T('salt', 'salt') - 0.2, T('salt', 'crumbles') - T('salt', 'salt') + 0.4, ease.inOut)
        wet_h = 2.6 * climb * (1 - ramp(t, T('stone', 'white') - 0.1, 0.3))
        show(H['wet'], on_house and wet_h > 0.02)
        H['wet'].scale = (1, max(wet_h, 0.01), 1)
        show(H['stone'], on_house and stone_k > 0.01)
        H['stone'].scale = (1, max(stone_k, 0.01), 1)
        for i, c in enumerate(H['crumbs']):
            dt = t - (T('salt', 'crumbles') + i * 0.09)
            on = 0 < dt < 1.6 and t < T('stone')
            show(c, on)
            if on:
                hx, hy, hz = c['home']
                c.location = (hx + (0.4 if i % 2 else -0.4) * dt, max(hy - 0.5 * 9.8 * dt * dt * 0.35, ISL + 0.1), hz)
                rot(c, dt * 2, 0, dt * 4 * (1 if i % 2 else -1))
        # the platform and the piles
        show(H['platform'], t >= T('t_piles') - 0.4 and back > 0.002)
        for i, p_ in enumerate(house_piles):
            off, _ = pile_offset(i, t)
            started = (t >= T('piles', 'hammer') - 0.3) if i == first else (t >= T('piles', 'clay') + 0.15 + (i if i < first else i - 1) * 0.08)
            vis = started and t < LOOP + 0.3
            show(p_, vis)
            p_.location = (0, off, 0)
        # the pile driver
        rig_on = pop_win(t, T('piles', 'hammer') - 0.5, T('piles', 'clay') + 0.4, 0.3)
        scale(P['rig'], rig_on if rig_on > 0.002 else 0)
        if rig_on > 0.002:
            off, ph = pile_offset(first, t)
            top = PT + off
            lift = 2.2 * math.sin(math.pi * clamp01(ph / 0.72)) if ph < 0.72 else 2.2 * (1 - clamp01((ph - 0.72) / 0.08))
            ry_ = top + 0.45 + max(lift, 0.0)
            P['ram'].location = (pile_x[first], ry_, CUT - 0.3)
            scale(P['ram'], rig_on)
            P['ropeG'].location = (pile_x[first], ry_ + 0.4, CUT - 0.3)
            P['ropeG'].scale = (1, max(12.6 - ry_ - 0.4, 0.05), 1)
            show(P['ropeG'], True)
        else:
            scale(P['ram'], 0)
            show(P['ropeG'], False)
        # pile heads from above
        for d in P['heads']:
            k_ = pop(t, T('piles', 'thousands') - 0.1 + d['d'] * 0.12, 0.3) * (1 - ramp(t, T('t_piles', 'forest') - 0.4, 0.3))
            scale(d, k_ if k_ > 0.002 else 0)
        # the upside-down forest
        gk = ramp(t, T('reframe', 'upside') - 0.2, 0.6) * live
        set_alpha(P['ghostM'], gk)
        set_alpha(P['rimM'], gk)
        show(P['ghost'], gk > 0.01)

        # ---------- the mooring pole rots and snaps
        rk = ramp(t, T('rot', 'rots') - 0.2, 2.0)
        set_color(pole['M'], mix_hex('#8d6c4a', C['rotWood'], rk * (1 - reset)))
        for i, m_ in enumerate(pole['mush']):
            k_ = pop(t, T('rot', 'rots') + i * 0.18, 0.3) * (1 - ramp(t, T('t_mud'), 0.4)) * live
            scale(m_, k_ if k_ > 0.002 else 0)
        fall = ramp(t, T('rot', 'mush') - 0.1, 0.7, ease.in_) * live
        sink_ = ramp(t, T('rot', 'mush') + 1.4, 1.5) * live
        up = pole['upper']
        up.location = (pole['PX'] - 0.8 * sink_, 0.3 - 1.6 * sink_, pole['PZ'])
        rot(up, 0, 0, 1.35 * fall)
        show(up, sink_ < 0.98)

        # ---------- the square, the cistern, rain and the well
        sq = pop(t, T('square', 'square') - 0.15, 0.35) * live
        tank = pop(t, T('square', 'funnel') - 0.1, 0.35) * live
        scale(S['paving3d'], 1 if sq > 0.5 else 0)
        scale(S['paving'], sq if sq > 0.002 else 0)
        for k_ in ('tank', 'shaft'):
            S[k_].location = (0, 0, 0)
            show(S[k_], tank > 0.5)
        wk = pop(t, T('square', 'funnel') - 0.1, 0.35) * live
        scale(S['well'], 1 if wk > 0.5 else 0)
        level = lerp(0.0, 1.9, ramp(t, T('square', 'soaks') - 0.1, T('square', 'tank') - T('square', 'soaks') + 0.5))
        show(S['sandWater'], tank > 0.5 and level > 0.02)
        S['sandWater'].scale = (1, max(level, 0.01), 1)
        show(S['shaftWater'], tank > 0.5 and level > 0.02)
        S['shaftWater'].scale = (1, max(level - 0.2, 0.01), 1)
        wl = S['sy0'] + level
        cloud_k = pop_win(t, T('square', 'rain') - 0.9, T('square', 'tank') - 0.2, 0.4)
        scale(S['cloud'], cloud_k * 2.4 if cloud_k > 0.002 else 0, cloud_k * 1.6 if cloud_k > 0.002 else 0, 1.1)
        S['cloud'].location = (13.5, 11.0, CUT - 3.0)
        raining = win(t, T('square', 'rain') - 0.4, T('square', 'sand') + 0.4, 0.2, 0.3)
        r = random.Random(5)
        for i, d in enumerate(S['rain']):
            a, b, c = r.random(), r.random(), r.random()
            on = raining > 0.05
            show(d, on)
            if on:
                d.location = (6.0 + 15 * a, ISL + 0.3 + ((-(t * (7 + 3 * b)) + c * 10) % 1.0) * 9.5, CUT + 0.6 - 5.0 * b)
        show(S['film'], sq > 0.5 and win(t, T('square', 'rain'), T('square', 'soaks') + 0.6, 0.3, 0.4) > 0.3)
        seep = win(t, T('square', 'soaks') - 0.2, T('square', 'tank') + 0.3, 0.2, 0.3)
        for i, d in enumerate(S['drops']):
            on = seep > 0.05 and tank > 0.5
            show(d, on)
            if on:
                u = ((t * 0.55) + i / len(S['drops'])) % 1.0
                gx = 9.0 if i % 2 == 0 else 17.0
                tx = gx + (WX - gx) * 0.55 * u + ((i * 0.37) % 1 - 0.5) * 1.6
                d.location = (tx, lerp(ISL - 1.2, wl + 0.1, u), CUT + 0.078)
        # bucket and rope
        bk = win(t, T('well', 'drop') - 0.3, T('t_well') + 0.8, 0.3, 0.3)
        down = ramp(t, T('well', 'drop') - 0.1, T('well', 'well') - T('well', 'drop') + 0.3)
        upb = ramp(t, T('well', 'pull') - 0.1, T('well', 'fresh') - T('well', 'pull') + 0.5)
        by = lerp(ISL + 1.7, wl - 0.25, down * (1 - upb)) if t < T('well', 'fresh') + 0.4 else ISL + 1.7
        S['bucket'].location = (WX, by, CUT + 0.06)
        scale(S['bucket'], bk if bk > 0.002 else 0)
        S['rope'].location = (WX, ISL + 2.85, CUT + 0.06)
        S['rope'].scale = (1, max(ISL + 2.85 - by - 0.75, 0.05), 1)
        show(S['rope'], bk > 0.002)

        # ---------- the man
        stops = [  # (t, x, z, yaw, mode)
            (0.0, 7.5, CUT - 1.5, 0.0, 'idle'),
            (T('hook', 'already') - 0.2, 7.5, CUT - 1.5, 0.0, 'cheer'),
            (T('hook', 'islands') + 0.4, 7.5, CUT - 1.5, 0.0, 'idle'),
            (T('piles') - 0.1, None, None, 0.0, 'idle'),
            (T('drink') - 0.3, -7.9, CUT - 1.0, -1.2, 'idle'),
            (T('square') - 0.1, None, None, 0.0, 'idle'),
            (T('well') - 0.5, 15.0, CUT - 1.2, -0.6, 'idle'),
            (T('well', 'fresh') - 0.1, 15.0, CUT - 1.2, -0.2, 'cheer'),
            (T('t_well') + 1.0, None, None, 0.0, 'idle'),
            (LOOP + 0.25, 7.5, CUT - 1.5, 0.0, 'idle'),
        ]
        cur = stops[0]
        for s_ in stops:
            if t >= s_[0]:
                cur = s_
        if cur[1] is None:
            scale(man.root, 0)
        else:
            k_ = pop(t, cur[0], 0.35) if (stops.index(cur) > 0 and stops[stops.index(cur) - 1][1] != cur[1]) else 1.0
            man.root.location = (cur[1], h(cur[1], cur[3 - 1]) if False else max(h(cur[1], cur[2]), ISL) + (0.04 if cur[1] > HX1 else 0.0), cur[2])
            rot(man.root, 0, cur[3], 0)
            scale(man.root, 1.15 * k_ if k_ > 0.002 else 0)
            man.pose(cur[4], t)

    return update, rig
