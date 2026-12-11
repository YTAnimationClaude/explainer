# Episode 008 — Lifting Ships Over a Mountain (Panama Canal). Blender build.
# A map of the Americas (the long way round, then the cut at Panama), and the canal sliced along its length:
# the Atlantic, three lock chambers stepping up, the lake held by a dam on top of the hills, the cut through the
# hills, two chambers down to the Pacific. A ship sails in, the gates close, water pours in from the lake through
# the culverts and the ship floats up, step by step. Pure function of time.
#
# Authoring space as in the other episodes: x right (along the canal), y up, z toward the camera, cut plane z = CUT.
# Water levels in the section: sea 0, each Atlantic step +3, the lake +9.
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit  # noqa: E402
from kit import *      # noqa: E402,F401,F403
from base import CUT, TEX, cam  # noqa: E402
from timeline import clamp01, lerp, ease, ramp, pop, win, pop_win, CameraRig  # noqa: E402
from ep002 import rot  # noqa: E402

INK = '#241a13'
C = dict(
    soil='#c99a63', rock='#b48a5c', line='#8a6a44', concrete='#cfcac0', concreteCut='#bdb6a8', gate='#5d6672',
    water='#4fa6e0', sea='#3f8fd0', grass='#7fbf5a', jungle='#3f8f4a', sand='#efd9a6', hull='#d0473b', hull2='#2f3540',
    white='#f6f4ee', culvert='#3b4652', map_sea='#8cc8ec', map_land='#9fd27a', route='#ff6b3d', pump='#8a8f99',
)

ZB = CUT - 3.2                 # back wall of the canal
LV0 = [0.0, 3.0, 6.0]          # Atlantic chambers: water level before the ship rises
XA = [-28.0, -23.0, -18.0, -13.0]  # Atlantic gates (chamber k between XA[k] and XA[k+1])
XP = [13.0, 18.0, 23.0]        # Pacific gates
LAKE = 9.0
MAPX = 520.0


def bed(x):
    """Canal bottom along the cut."""
    if x < -30:
        return -5.0
    if x < XA[0]:
        return lerp(-5.0, -2.5, (x + 30) / 2)
    for k in range(3):
        if x < XA[k + 1]:
            return LV0[k] - 2.5
    if x < 4:
        return 3.4 + 0.9 * math.sin(x * 0.45) - 0.8 * math.exp(-x * x / 4)
    if x < XP[0]:
        return 6.0
    if x < XP[1]:
        return 2.0
    if x < XP[2]:
        return -2.5
    if x < 25:
        return lerp(-2.5, -5.0, (x - 23) / 2)
    return -5.0


def bank(x):
    """Ground right beside the canal (behind it)."""
    if x < -29.5:
        return -5.0
    if x < XA[0]:
        return 0.6
    for k in range(3):
        if x < XA[k + 1]:
            return LV0[k] + 3.0 + 0.8
    if x < 4:
        return 3.4
    if x < XP[0]:
        return 10.0
    if x < XP[1]:
        return 9.8
    if x < XP[2]:
        return 5.3
    if x < 24.5:
        return 0.6
    return -5.0


def hill_amp(x):
    if x < -29.5 or x > 24.5:
        return 0.0
    if x < -13:
        return 5.0
    if x < 4:
        return 14.0
    if x < 13:
        return 11.0
    return 5.0


def ground(x, z):
    d = max(0.0, ZB - z)
    if x < -29.5 or x > 24.5:
        return -5.0
    sc = 18.0 if -13 <= x < 4 else 6.0
    return bank(x) + hill_amp(x) * (1 - math.exp(-d / sc))


# ---------------------------------------------------------------- stage
def build_stage():
    import backdrop as bd
    out = {}
    gM = toon(C['grass'], tex=TEX('grass'), name='grass')
    xs = breaks((-400, -60, 6), (-60, 60, 0.5), (60, 400, 6), extra=tuple(XA + XP + [-29.5, 24.5, 4.0]))
    out['ground'] = sheet(xs, breaks((-140, -30, 4.0), (-30, ZB, 0.8)), lambda x, z: (x, ground(x, z), z), gM, uv=lambda x, z: (x / 9, z / 9))
    bM = toon(C['sand'], tex=TEX('sand'), name='canalBed')
    out['bed'] = sheet(xs, breaks((ZB, CUT, 1.6)), lambda x, z: (x, bed(x), z), bM, uv=lambda x, z: (x / 9, z / 9), line=False)
    YB = -60.0
    faceM = toon(C['soil'], tex=TEX('soil'), flat=True, name='soilFace')
    xsf = sorted(set(xs + [v - 0.001 for v in XA + XP] + [v + 0.001 for v in XA + XP]))
    out['face'] = sheet(xsf, breaks((0, 1, 0.05)), lambda x, v: (x, YB + (bed(x) - YB) * v, CUT), faceM, uv=lambda x, v: (x / 8, (YB + (bed(x) - YB) * v) / 8))
    before = set(bpy.data.objects)
    mb = bd.MB(uv=lambda x, y, z: (x / 8, y / 8))
    rockM = toon(C['rock'], tex=TEX('soil'), flat=True, name='rock')
    l1 = lambda x: -9.0 + 0.5 * math.sin(x * 0.17 + 1)
    xf = breaks((-200, 200, 0.5))
    for a, b in zip(xf, xf[1:]):
        mb.face([(a, YB, CUT + 0.01), (b, YB, CUT + 0.01), (b, l1(b), CUT + 0.01), (a, l1(a), CUT + 0.01)], rockM)
    mb.obj('layers')
    mb = bd.MB()
    pts = [(x, l1(x)) for x in xf]
    for i in range(0, len(pts) - 1, 40):
        mb.stroke(pts[i:i + 41], 0.07, CUT + 0.02, C['line'], steps=160, round_ends=False)
    # the lock structure in section: concrete under the floors, sills at the gates, culverts from the lake
    cM = toon(C['concreteCut'], tex=TEX('plaster'), flat=True, name='concreteCut')
    for k in range(3):
        x0, x1 = XA[k], XA[k + 1]
        f = LV0[k] - 2.5
        mb.face([(x0, -6.5, CUT + 0.03), (x1, -6.5, CUT + 0.03), (x1, f, CUT + 0.03), (x0, f, CUT + 0.03)], cM)
    for x0, x1, f in ((XP[0], XP[1], 2.0), (XP[1], XP[2], -2.5)):
        mb.face([(x0, -6.5, CUT + 0.03), (x1, -6.5, CUT + 0.03), (x1, f, CUT + 0.03), (x0, f, CUT + 0.03)], cM)
    # culvert: a big pipe under the chambers from the lake down to each chamber floor
    cul = [(-12.4, 5.0), (-12.4, -4.6), (-27.4, -4.6)]
    mb.stroke(cul, 0.62, CUT + 0.034, INK, steps=3, round_ends=False)
    mb.stroke(cul, 0.48, CUT + 0.036, C['culvert'], steps=3, round_ends=False)
    for k in range(3):
        xm = (XA[k] + XA[k + 1]) / 2
        mb.stroke([(xm, -4.6), (xm, LV0[k] - 2.5)], 0.32, CUT + 0.036, C['culvert'], steps=2)
    mb.obj('lock_section')
    r = random.Random(6)
    mb = bd.MB()
    for i in range(300):
        x, y = -110 + 230 * r.random(), -58 + 50 * r.random()
        if y > bed(x) - 0.6 or (-29 < x < 24 and y > -7):
            continue
        rad = 0.14 + 0.2 * r.random()
        sd = r.randrange(999)
        mb.oval(x, y, CUT + 0.03, rad + 0.05, rad * 0.7 + 0.05, INK, seed=sd, wob=0.06)
        mb.oval(x, y, CUT + 0.033, rad, rad * 0.7, r.choice(('#efe3cf', '#e2d3bb', '#d6c4a6')), seed=sd, wob=0.06)
    mb.obj('pebbles')
    bd._stash([o for o in bpy.data.objects if o not in before])
    # jungle trees on the hills
    lM, tM = toon(C['jungle'], name='jungle'), toon('#6b4a32', name='trunk')
    rr = random.Random(4)
    n = 0
    while n < 90:
        x, z = -30 + 55 * rr.random(), -70 + (ZB - 1 + 70) * rr.random()
        y = ground(x, z)
        if y < LAKE + 0.4 or (-13 < x < 4 and z > ZB - 7):
            continue
        s = 0.8 + 0.6 * rr.random()
        group(at(cyl(0.12 * s, 0.16 * s, 1.2 * s, tM, seg=6), x, y + 0.6 * s, z), at(ball(0.9 * s, lM, seg=12), x, y + 1.5 * s, z), name='tree')
        n += 1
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
    d1 = bd.waves(81, 50)
    hang(bd.curtain('jungle_far', xs, lambda x: 10.0 + 6.0 * d1(x), -240, toon('#6fae6a', flat=True), toon('#3f6f45', flat=True), 0.3))
    sky = dict(sun=bd._sun(), clouds=bd._clouds()[:3])
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky


# ---------------------------------------------------------------- water, locks, ships
def unit_water(x0, x1, name, mat):
    """A section rectangle of water of height 1 (scaled by its level), just behind the cut face's top edge."""
    return poly([(x0, 0, CUT - 0.01), (x1, 0, CUT - 0.01), (x1, 1, CUT - 0.01), (x0, 1, CUT - 0.01)], mat, line=False)


def build_water():
    W = {}
    secM = toon(C['water'], flat=True, alpha=0.72, name='waterSec')
    topM = toon(C['water'], tex=TEX('streaks'), name='waterTop')
    seaM = toon(C['sea'], tex=TEX('streaks'), name='seaTop')
    W['ch'] = []
    for k in range(3):
        x0, x1 = XA[k] + 0.25, XA[k + 1] - 0.25
        sec = unit_water(x0, x1, f'chSec{k}', secM)
        top = poly([(x0, 0, ZB), (x1, 0, ZB), (x1, 0, CUT - 0.02), (x0, 0, CUT - 0.02)], topM, line=False)
        W['ch'].append((sec, top))
    W['pc'] = []
    for x0, x1, lv in ((XP[0] + 0.25, XP[1] - 0.25, 9.0), (XP[1] + 0.25, XP[2] - 0.25, 0.0)):
        sec = unit_water(x0, x1, 'pSec', secM)
        top = poly([(x0, 0, ZB), (x1, 0, ZB), (x1, 0, CUT - 0.02), (x0, 0, CUT - 0.02)], topM, line=False)
        W['pc'].append((sec, top, lv))
    # the lake (and the cut through the hills to the Pacific locks)
    W['lakeSec'] = unit_water(XA[3] + 0.25, XP[0] - 0.25, 'lakeSec', secM)
    W['lakeTop'] = poly([(-13.0, 0, -120), (4.0, 0, -120), (4.0, 0, CUT - 0.02), (-13.0, 0, CUT - 0.02)], topM, line=False)
    W['cutTop'] = poly([(4.0, 0, ZB), (XP[0] - 0.25, 0, ZB), (XP[0] - 0.25, 0, CUT - 0.02), (4.0, 0, CUT - 0.02)], topM, line=False)
    # the two oceans
    for side, (x0, x1) in (('atl', (-400, XA[0] - 0.25)), ('pac', (XP[2] + 0.25, 400))):
        sec = unit_water(x0, x1, side, secM)
        top = poly([(x0, 0, -300), (x1, 0, -300), (x1, 0, CUT - 0.02), (x0, 0, CUT - 0.02)], seaM, line=False)
        W[side] = (sec, top)
    return W


def build_locks():
    L = {}
    wM = toon(C['concrete'], tex=TEX('plaster'), name='lockWall')
    walls = []
    for k in range(3):
        x0, x1 = XA[k], XA[k + 1]
        top = LV0[k] + 3.8
        f = LV0[k] - 2.5
        walls.append(at(box(x1 - x0, top - f, 0.6, [wM]), (x0 + x1) / 2, (top + f) / 2, ZB - 0.3))
    for x0, x1, top, f in ((XP[0], XP[1], 9.8, 2.0), (XP[1], XP[2], 5.3, -2.5)):
        walls.append(at(box(x1 - x0, top - f, 0.6, [wM]), (x0 + x1) / 2, (top + f) / 2, ZB - 0.3))
    L['walls'] = group(*walls, name='lockWalls')
    gM = toon(C['gate'], name='gate')
    L['gatesA'] = []
    for k, x in enumerate(XA):
        f = LV0[k] - 2.5 if k < 3 else LV0[2] - 2.5
        top = (LV0[k] + 3.0 if k < 3 else LAKE) + 0.7
        g = box(0.4, 1.0, 3.2, [gM])
        g['f'], g['h'] = f, top - f
        g.location = (x, f + (top - f) / 2, CUT - 1.6)
        L['gatesA'].append(g)
    L['gatesP'] = []
    for x, f, top in ((XP[0], 2.0, 9.7), (XP[1], -2.5, 9.7), (XP[2], -2.5, 5.2)):
        g = box(0.4, 1.0, 3.2, [gM])
        g['f'], g['h'] = f, top - f
        g.location = (x, f + (top - f) / 2, CUT - 1.6)
        L['gatesP'].append(g)
    # the dam that holds the lake (behind the locks), and its spillway
    dM = toon('#a8b98a', tex=TEX('grass'), name='dam')
    L['dam'] = group(at(box(3.0, 10.6, 70, [dM]), -11.6, 5.3, ZB - 36.5), name='dam')
    # the pump (the expensive idea)
    pM = toon(C['pump'], name='pump')
    L['pump'] = group(at(box(2.2, 1.8, 1.8, [pM]), -31.0, 1.5, ZB - 2.0), at(cyl(0.3, 0.3, 1.0, toon('#e2574c', name='pumpTop'), seg=12), -31.0, 2.9, ZB - 2.0),
                      at(box(0.3, 7.0, 0.3, [pM]), -29.6, 4.0, ZB - 2.0), at(box(16.0, 0.3, 0.3, [pM]), -21.6, 7.5, ZB - 2.0), name='pump')
    cM = toon('#f2c230', name='coin')
    L['coins'] = [at(cyl(0.35, 0.35, 0.1, cM, seg=16), 0, 0, 0, rot=(math.pi / 2, 0, 0)) for _ in range(8)]
    # flow chevrons in the culvert
    import backdrop as bd
    L['flow'] = []
    for i in range(10):
        mb = bd.MB()
        mb.stroke([(-0.2, 0.22), (0.12, 0), (-0.2, -0.22)], 0.1, 0.0, '#bfe6ff', steps=6)
        L['flow'].append(mb.obj(f'flow{i}'))
    # the "dig it all away" ghost: the hill volume above sea level, in red
    gh = toon('#ff5a4a', flat=True, alpha=0.0, name='digGhost')
    pts = [(x, max(0.3, ground(x, ZB - 8))) for x in [XA[0] + i * 0.5 for i in range(int((XP[2] - XA[0]) / 0.5) + 1)]]
    L['ghostM'] = gh
    L['ghost'] = no_line(no_shadow(slab([(XA[0], 0.0)] + pts + [(XP[2], 0.0)], gh, z=CUT + 0.05)))
    # rain cloud over the lake
    rcM = toon('#9aa6b4', name='rainCloud')
    L['cloud'] = group(*[at(ball(1.6 + 0.4 * (i % 2), rcM, seg=14), -6 + 2.2 * i, 17.5 + 0.4 * (i % 2), CUT - 6) for i in range(5)], name='rainCloud')
    dM = toon(C['water'], flat=True, name='rainDrop')
    L['drops'] = [no_shadow(no_line(cyl(0.04, 0.04, 0.5, dM, seg=5))) for _ in range(30)]
    return L


def make_ship(c1, c2, name):
    hM, h2M, wM = toon(C['hull'], name=name + 'Hull'), toon(C['hull2'], name=name + 'Deck'), toon(C['white'], name=name + 'Bridge')
    hull = at(box(4.0, 0.7, 1.4, [hM]), 0, -0.35, 0)
    top = at(box(4.0, 0.55, 1.4, [h2M]), 0, 0.27, 0)
    bow = at(cyl(0.7, 0.7, 1.25, h2M, seg=3), 2.15, -0.05, 0, rot=(0, 0, 0))
    bow.rotation_euler = (math.pi / 2, 0, 0)
    bow.scale = (0.6, 1.0, 1.0)
    bridge = at(box(0.8, 1.0, 1.2, [wM]), -1.5, 1.05, 0)
    cont = [at(box(0.55, 0.45, 1.2, [toon(c, name=name + c)]), -0.7 + 0.6 * i, 0.77, 0) for i, c in enumerate([c1, c2, c1, c2, '#f2c230'])]
    funnel = at(cyl(0.16, 0.2, 0.6, toon('#e2574c', name=name + 'Funnel'), seg=10), -1.75, 1.8, 0)
    return group(hull, top, bow, bridge, *cont, funnel, name=name)


def build_map():
    """The Americas, flat, far off to the right of the scene."""
    import backdrop as bd
    M = {}
    seaM = toon(C['map_sea'], flat=True, name='mapSea')
    landM = toon(C['map_land'], tex=TEX('grass'), flat=True, name='mapLand')
    M['sea'] = poly([(MAPX - 60, -70, CUT - 0.05), (MAPX + 60, -70, CUT - 0.05), (MAPX + 60, 70, CUT - 0.05), (MAPX - 60, 70, CUT - 0.05)], seaM, line=False)
    na = [(-14, 30), (-4, 32), (6, 29), (12, 24), (10, 18), (5, 15), (4, 11), (0, 9), (-2, 6.5), (-3.5, 5.5), (-5.5, 7), (-8, 11), (-11, 15), (-15, 22)]
    ca = [(-3.5, 5.5), (-2, 6.5), (0, 5.0), (1.6, 3.9), (2.3, 3.5), (2.0, 3.0), (0.6, 3.4), (-1.2, 4.2)]
    sa = [(2.0, 3.0), (5, 3.6), (9, 2.6), (13, -1), (15, -5), (12, -12), (8, -16), (5, -21), (3, -26), (1.4, -29), (0.6, -27), (0.8, -20), (0.4, -12), (-1.0, -6), (-0.8, -1), (0.6, 1.8)]
    M['land'] = [slab([(MAPX + x, y) for x, y in poly_], landM, z=CUT) for poly_ in (na, ca, sa)]
    # the long route round South America, as dots, and the short cut
    route = [(3.0, 4.6), (8, 6), (13, 3), (17, -4), (14, -13), (8, -19), (5, -27), (2.5, -31), (-1.5, -29.5), (-2.5, -22), (-3, -12), (-4, -4), (-3.5, 1.5), (-1.0, 2.6)]
    pts = []
    for a, b in zip(route, route[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(L / 0.9))
        for i in range(n):
            f = i / n
            pts.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    M['route'] = []
    for i, (x, y) in enumerate(pts):
        mb = bd.MB()
        mb.oval(MAPX + x, y, CUT + 0.03, 0.28, 0.28, C['route'], seg=10)
        M['route'].append(mb.obj(f'route{i}'))
    M['routePts'] = pts
    mb = bd.MB()
    mb.stroke([(MAPX + 2.8, 4.4), (MAPX + 1.6, 3.4)], 0.45, CUT + 0.04, '#2f7fe0', steps=4)
    M['cut'] = mb.obj('map_cut')
    mb = bd.MB()
    mb.oval(0, 0, 0, 0.6, 0.35, C['white'], seg=14)
    mb.face([(-0.2, 0.2, 0.002), (0.25, 0.2, 0.002), (0.25, 0.55, 0.002), (-0.2, 0.55, 0.002)], C['hull'])
    M['ship'] = mb.obj('map_ship', line=True)
    return M


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')
    import backdrop as bd

    rig = CameraRig()
    key = rig.key
    HOOK = cam(-33.0, 2.5, 13, 8)
    MAP = cam(MAPX + 1.0, -1.0, 40, 0.5)
    WIDE = cam(-3.0, 6.0, 50, 7)
    key(0, 0.01, HOOK)
    key(T('long') - 0.15, 0.01, MAP)
    key(T('cut', 'narrowest') - 0.3, 1.2, cam(MAPX + 1.5, 3.8, 14, 0.5))
    key(T('hills') - 0.15, 0.01, WIDE)
    key(T('locks', 'lift') - 0.3, 1.2, cam(-6.0, 8.0, 40, 8))
    key(T('t_locks') - 0.2, 1.0, cam(-19.0, 5.0, 22, 8))
    key(T('lift') - 0.2, 1.0, cam(-24.0, 3.5, 15, 7))
    key(T('lift', 'step') - 0.3, 2.4, cam(-15.0, 6.0, 18, 7))
    key(T('water') - 0.2, 1.2, cam(-4.0, 6.5, 30, 9))
    key(T('t_lake') - 0.2, 1.0, cam(-6.0, 8.0, 30, 10))
    key(T('pumps') - 0.2, 1.0, cam(-24.0, 4.0, 22, 7))
    key(T('gravity', 'flows') - 0.4, 1.2, cam(-18.0, 4.0, 28, 7))
    key(T('gravity', 'rain') - 0.4, 1.0, cam(-5.0, 9.0, 26, 9))
    key(T('payoff') - 0.2, 1.4, cam(-6.0, 5.5, 68, 7))
    key(T('reframe') - 0.1, 1.2, cam(-20.5, 4.0, 14, 7))
    key(T('reframe', 'mountain') - 0.5, 1.0, WIDE)
    key(LOOP - 0.15, 0.01, HOOK)

    build_stage()
    sky_ = dict(sun=None, clouds=[])
    try:
        if os.environ.get('EP_BARE'):
            raise RuntimeError('bare mode')
        sky_ = build_far()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print('[ep008] far scenery not used:', repr(e))
    W = build_water()
    L = build_locks()
    M = build_map()
    ship = make_ship('#3d8fe0', '#f2a33a', 'ship')
    queue = [make_ship(a, b, f'q{i}') for i, (a, b) in enumerate((('#7cc46a', '#e2574c'), ('#f2c230', '#3d8fe0'), ('#e2574c', '#9a6bb5')))]
    rr = random.Random(5)
    drops0 = [(-9 + 14 * rr.random(), 16 * rr.random(), CUT - 5 + 2 * rr.random()) for _ in L['drops']]

    def set_water(sec, top, floor, level):
        h = level - floor
        sec.location = (0, floor, 0)
        scale(sec, 1, max(0.002, h), 1)
        top.location = (0, level, 0)

    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 55
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.4 + i * 0.15)

        # ---------- the map
        r0, r1 = T('long', 'way') - 0.1, T('long', 'long') + 0.2
        n = len(M['route'])
        rk = clamp01((t - r0) / (r1 - r0))
        for i, o in enumerate(M['route']):
            show(o, i < rk * n)
        j = min(n - 1, int(rk * (n - 1)))
        x, y = M['routePts'][j]
        M['ship'].location = (MAPX + x, y, CUT + 0.06) if t < T('cut') else (MAPX + 3.0, 4.6, CUT + 0.06)
        if t >= T('cut', 'cut') - 0.1:
            u = clamp01((t - T('cut', 'cut') + 0.1) / 1.2)
            M['ship'].location = (MAPX + lerp(3.0, 1.0, u), lerp(4.6, 2.9, u), CUT + 0.06)
        show(M['cut'], t > T('cut', 'cut') - 0.1)

        # ---------- what exists when
        built = T('locks', 'water') - 0.2 < t < LOOP + 0.2 or t < T('long')
        lk = [pop(t, T('locks', 'water') - 0.2 + 0.25 * k, 0.3) for k in range(5)]
        if t < T('long') or t > LOOP:
            lk = [1.0] * 5
        scale(L['walls'], 1, 1 if built else 0.0, 1) if built else scale(L['walls'], 0)
        # dam and the lake level
        dam_on = (t < T('long')) or (t > T('lake', 'dam') - 0.2) or (built and t < T('water', 'come') - 0.2)
        scale(L['dam'], 1 if dam_on else 0)
        if t < T('long') or t > LOOP:
            lake = LAKE
        elif t < T('locks', 'water') - 0.2:
            lake = 3.9                           # the river before the canal
        elif t < T('water', 'come') - 0.2:
            lake = LAKE
        elif t < T('lake', 'lake') - 0.4:
            lake = lerp(LAKE, 3.9, ramp(t, T('water', 'come') - 0.2, 1.0))
        else:
            lake = lerp(3.9, LAKE, ramp(t, T('lake', 'lake') - 0.4, 1.6, ease.out))
        if T('gravity', 'rain') - 0.2 < t < T('t_gravity') + 0.5:
            lake = LAKE + 0.25 * ramp(t, T('gravity', 'rain'), 1.2)
        set_water(W['lakeSec'], W['lakeTop'], 1.0, lake)
        W['cutTop'].location = (0, LAKE if built else 6.0, 0)
        show(W['cutTop'], built)
        for i, (sec, top, lv) in enumerate(W['pc']):
            show(sec, built)
            show(top, built)
            set_water(sec, top, [2.0, -2.5][i], lv if built else [2.0, -2.5][i])
        # the hill-ghost of digging everything away
        ga = win(t, T('hills', 'digging') - 0.2, T('locks', 'lift') - 0.3, 0.4, 0.4) * 0.45
        set_alpha(L['ghostM'], ga)
        show(L['ghost'], ga > 0.004)

        # ---------- chamber levels and the ship through the Atlantic locks
        t_in = T('lift', 'sails') - 0.2           # sails in
        t_gc = T('lift', 'gates') - 0.1           # gates close
        steps = [(T('lift', 'pours') - 0.2, T('lift', 'up') + 0.2), (T('lift', 'step') + 0.1, T('lift', 'by') + 0.7), (T('lift', 'twenty-six') - 0.3, T('lift', 'high') + 0.3)]
        lev = list(LV0)
        sx, sy = -40.0, 0.0
        if t < T('long'):                          # hook: sailing on the Atlantic
            sx = -38.0 + 1.1 * t
        elif T('lift') - 0.4 < t < T('water'):
            sx = lerp(-34.0, (XA[0] + XA[1]) / 2, ease.inOut(clamp01((t - t_in) / 2.0)))
            sy = 0.0
            for k, (a, b) in enumerate(steps):
                u = ease.inOut(clamp01((t - a) / (b - a)))
                lev[k] = lerp(LV0[k], LV0[k] + 3.0, u)
                if t > a:
                    sy = lev[k]
                    sx = (XA[k] + XA[k + 1]) / 2
                if k < 2 and t > b:       # move into the next chamber
                    nxt = steps[k + 1][0]
                    m = ease.inOut(clamp01((t - b) / max(0.2, nxt - b)))
                    sx = lerp((XA[k] + XA[k + 1]) / 2, (XA[k + 1] + XA[k + 2]) / 2, m)
            if t > steps[2][1]:
                sx = lerp((XA[2] + XA[3]) / 2, -6.0, ease.inOut(clamp01((t - steps[2][1]) / 1.6)))
                sy = LAKE
        elif T('reframe') - 0.2 < t < LOOP:      # the elevator once more, quickly
            u = ease.inOut(clamp01((t - T('reframe', 'water') + 0.3) / 1.3))
            lev[0] = lerp(0.0, 3.0, u)
            sx, sy = (XA[0] + XA[1]) / 2, lev[0]
        elif t > LOOP:
            sx = -38.0 + 1.1 * (t - LOOP)
        # gravity beat: the chambers fill again in turn
        if T('gravity', 'flows') - 0.3 < t < T('t_gravity') + 0.5:
            for k in range(3):
                u = ease.inOut(clamp01((t - T('gravity', 'flows') + 0.3 - 0.5 * k) / 1.4))
                lev[k] = lerp(LV0[k], LV0[k] + 3.0, u)
        # payoff: the bottom chamber empties to the sea
        if T('payoff') - 0.2 < t < T('reframe') - 0.2:
            lev[0] = lerp(3.0, 0.0, ease.inOut(clamp01((t - T('payoff', 'two') + 0.3) / 1.6)))
        for k, (sec, top) in enumerate(W['ch']):
            show(sec, built)
            show(top, built)
            set_water(sec, top, LV0[k] - 2.5, lev[k] if built else LV0[k] - 2.5)
        set_water(*W['atl'], -5.5, 0.0)
        set_water(*W['pac'], -5.5, 0.0)
        ship.location = (sx, sy, CUT - 1.6)
        ship.rotation_euler = (0, 0, 0.02 * math.sin(t * 1.3))
        show_ship = (t < T('long')) or (T('lift') - 0.4 < t < T('water')) or (T('reframe') - 0.2 < t) or (T('locks', 'lift') - 0.3 < t < T('t_locks'))
        if T('locks', 'lift') - 0.3 < t < T('t_locks'):
            u = clamp01((t - T('locks', 'lift') + 0.3) / 3.5)        # a ghost lift over the hills
            sx = lerp(-32.0, 18.0, u)
            ship.location = (sx, max(0.0, min(LAKE, 0.0 + (sx + 28) * 0.6, (24 - sx) * 0.6 if sx > 13 else 99)), CUT - 1.6)
        scale(ship, 1 if show_ship else 0)
        # gates: open (retracted) for the ship and the flow, closed otherwise
        open_ = [False] * 4
        if T('lift') - 0.4 < t < T('water'):
            open_[0] = t < t_gc
            open_[1] = steps[0][1] - 0.1 < t < steps[1][0]
            open_[2] = steps[1][1] - 0.1 < t < steps[2][0]
            open_[3] = t > steps[2][1] - 0.1
        for k, g in enumerate(L['gatesA']):
            gk = lk[min(k, 4)] if built else 0
            sy_ = 0.08 if open_[k] else 1.0
            if gk > 0.002:
                g.location = (XA[k], g['f'] + g['h'] * sy_ / 2, CUT - 1.6)
                scale(g, 1, g['h'] * sy_ * gk, 1)
            else:
                scale(g, 0)
        for g in L['gatesP']:
            if built:
                g.location = (g.location[0], g['f'] + g['h'] / 2, CUT - 1.6)
                scale(g, 1, g['h'], 1)
            else:
                scale(g, 0)
        # water flowing down the culvert
        f_on = (steps[0][0] < t < steps[2][1] and T('lift') < t < T('water')) or (T('gravity', 'flows') - 0.3 < t < T('t_gravity') + 0.4)
        path = [(-12.4, 5.0), (-12.4, -4.6), (-27.4, -4.6)]
        segL = [abs(path[1][1] - path[0][1]), abs(path[2][0] - path[1][0])]
        tot = sum(segL)
        for i, o in enumerate(L['flow']):
            s = ((t * 3.0 + i * tot / 10) % tot)
            if s < segL[0]:
                o.location = (-12.4, 5.0 - s, CUT + 0.05)
                o.rotation_euler = (0, 0, -math.pi / 2)
            else:
                o.location = (-12.4 - (s - segL[0]), -4.6, CUT + 0.05)
                o.rotation_euler = (0, 0, math.pi)
            show(o, f_on)
        # the pump and the coins
        pk = pop_win(t, T('pumps', 'pumping') - 0.2, T('gravity', 'pump') + 0.2, 0.3)
        scale(L['pump'], pk if pk > 0.002 else 0)
        for i, c in enumerate(L['coins']):
            u = (t * 0.8 + i / 8) % 1
            on = T('pumps', 'cost') - 0.3 < t < T('gravity') + 0.2
            c.location = (-31.0 + 1.6 * math.sin(i * 2.1) * u, 3.0 + 4.0 * u, ZB - 1.0)
            c.rotation_euler = (math.pi / 2, 0, t * 4 + i)
            scale(c, 1.0 if on else 0)
        # rain
        rc = pop_win(t, T('gravity', 'rain') - 0.4, T('t_gravity') + 0.5, 0.4)
        scale(L['cloud'], rc if rc > 0.002 else 0)
        for i, d in enumerate(L['drops']):
            x0, y0, z0 = drops0[i]
            d.location = (x0, LAKE + (y0 - t * 10.0) % 7.5, z0)
            show(d, rc > 0.5)
        # the queue of ships (payoff)
        qk = pop_win(t, T('payoff', 'ten') - 0.4, T('reframe') - 0.2, 0.3)
        for i, q in enumerate(queue):
            if qk > 0.002:
                if i < 2:
                    q.location = (-39.5 + 4.6 * i + 0.4 * (t - T('payoff')), 0.0, CUT - 1.6 - 1.2 * i)
                else:
                    q.location = (28.5 - 0.4 * (t - T('payoff')), 0.0, CUT - 2.2)
                    q.rotation_euler = (0, math.pi, 0)
                scale(q, qk)
            else:
                scale(q, 0)

    return update, rig
