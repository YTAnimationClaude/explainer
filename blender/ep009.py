# Episode 009 — Why the Leaning Tower Didn't Fall (Pisa). Blender build.
# The bell tower on the lawn with its shallow foundation drawn in the cut ground: eight marble rings stacked up, the
# soft wet clay underneath, the first three floors tipping, the hundred-year pause while the clay squeezes firm, the
# new floors built a little taller on the low side (the banana), the lean growing until the tower is closed, the
# engineers drilling clay out from under the high side, the tower settling back, and the tourists "holding it up".
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
# The tower leans to the right (+x). The whole tower pivots about the bottom edge of its high (left) side.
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
    grass='#9fcf6a', path='#ead7ad', top='#d9b98a', clayWet='#8d99a8', clayFirm='#b69c7c', sand='#d6b37c', line='#8a6a44',
    marble='#f6f1e7', marble2='#e7dfcf', band='#cfc4b0', shadow='#b9ad98', dark='#5b4c40', bell='#d9a531',
    found='#cbbd9f', water='#5fb6ea', glow='#ffd23f', plumb='#d9573f', leaf='#6fb45a', trunk='#7a5236',
    rig='#f2a33a', steel='#8c96a3', rope='#d9573f', post='#f4f1ea',
)

R = 3.9                     # outer radius of the marble rings
RC = 3.2                    # radius of the inner wall of a gallery
H0, HG, HB = 5.0, 3.2, 3.4  # heights: ground floor, each of the six galleries, the bell chamber
NS = 8
HS = [H0] + [HG] * 6 + [HB]
ZC = CUT - R - 0.45         # tower centre (just behind the cut plane)
RF = 4.7                    # foundation half width (drawn on the cut face)
YF = -1.5                   # foundation bottom (3 m)
L1 = lambda x: -2.3 + 0.15 * math.sin(x * 0.23 + 1)     # top soil / clay boundary
L2 = lambda x: -12.0 + 0.3 * math.sin(x * 0.17 + 2)     # clay / deep sand boundary

# lean, in degrees (drawn a little stronger than the real one so it reads on a phone)
STUB, WORST, NOW = 4.5, 9.0, 7.0
DELTA = STUB / 5            # each new floor is turned back this much


def deg(a):
    return math.radians(a)


# ---------------------------------------------------------------- stage
def build_stage():
    import backdrop as bd
    out = {}
    gM = toon(C['grass'], tex=TEX('grass'), name='grass')
    xs = breaks((-400, -80, 10), (-80, 120, 1.0), (120, 400, 10))
    out['ground'] = sheet(xs, breaks((-30, CUT, 1.0)), lambda x, z: (x, 0.0, z), gM, uv=lambda x, z: (x / 9, z / 9))
    out['far'] = sheet(xs, breaks((-300, -28, 6.0)), lambda x, z: (x, 0.05, z), gM, uv=lambda x, z: (x / 9, z / 9), line=False)
    pM = toon(C['path'], tex=TEX('sand'), name='path')
    out['paths'] = group(poly([(-60, 0.02, CUT - 1.9), (60, 0.02, CUT - 1.9), (60, 0.02, CUT), (-60, 0.02, CUT)], pM, line=False), name='paths')
    YB = -60.0
    faceM = toon(C['sand'], tex=TEX('soil'), flat=True, name='soilFace')
    out['face'] = sheet(xs, breaks((0, 1, 0.05)), lambda x, v: (x, YB * (1 - v), CUT), faceM, uv=lambda x, v: (x / 8, YB * (1 - v) / 8))
    before = set(bpy.data.objects)
    mb = bd.MB(uv=lambda x, y, z: (x / 8, y / 8))
    topM = toon(C['top'], tex=TEX('soil'), flat=True, name='topsoil')
    clayM = toon(C['clayWet'], tex=TEX('soil'), flat=True, name='clay')
    xf = breaks((-200, 200, 0.5))
    for a, b in zip(xf, xf[1:]):
        mb.face([(a, L1(a), CUT + 0.01), (b, L1(b), CUT + 0.01), (b, 0.0, CUT + 0.01), (a, 0.0, CUT + 0.01)], topM)
        mb.face([(a, L2(a), CUT + 0.01), (b, L2(b), CUT + 0.01), (b, L1(b), CUT + 0.01), (a, L1(a), CUT + 0.01)], clayM)
    mb.obj('layers')
    out['clayM'] = clayM
    mb = bd.MB()
    for f in (L1, L2):
        pts = [(x, f(x)) for x in xf]
        for i in range(0, len(pts) - 1, 40):
            mb.stroke(pts[i:i + 41], 0.07, CUT + 0.02, C['line'], steps=160, round_ends=False)
    mb.stroke([(x, -0.05) for x in xf[::4]], 0.05, CUT + 0.02, '#5d8f3a', steps=200, round_ends=False)
    mb.obj('layer_lines')
    r = random.Random(9)
    mb = bd.MB()
    for i in range(420):
        x, y = -110 + 230 * r.random(), -58 + 57 * r.random()
        if abs(x) < RF + 2.0 and y > -7.0:
            continue
        if -14.5 < x < -1.0 and -6.0 < y < 0.5:      # keep the drill's path clear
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
    d1 = bd.waves(91, 60)
    hang(bd.curtain('hills_far', xs, lambda x: 3.5 + 3.0 * d1(x), -260, toon('#b9d3a8', flat=True), toon('#6f8f62', flat=True), 0.3))
    # a row of Pisa houses: warm walls, terracotta roofs
    mb = bd.MB()
    r = random.Random(21)
    x = -260.0
    walls = ('#f2d9b0', '#efc99a', '#f6e4c4', '#e9bf8c')
    while x < 260:
        bw = 5 + 6 * r.random()
        bh = 4 + 4 * r.random()
        mb.face([(x, 0, -150), (x + bw, 0, -150), (x + bw, bh, -150), (x, bh, -150)], r.choice(walls))
        mb.face([(x - 0.3, bh, -149.9), (x + bw + 0.3, bh, -149.9), (x + bw - 0.8, bh + 1.6, -149.9), (x + 0.8, bh + 1.6, -149.9)], '#c8643c')
        for k in range(int(bw // 2.2)):
            for j in range(int(bh // 2.0)):
                mb.face([(x + 0.8 + k * 2.2, 0.8 + j * 2.0, -149.8), (x + 1.5 + k * 2.2, 0.8 + j * 2.0, -149.8), (x + 1.5 + k * 2.2, 1.9 + j * 2.0, -149.8), (x + 0.8 + k * 2.2, 1.9 + j * 2.0, -149.8)], '#7a8f6a')
        x += bw + 0.4 + 2 * r.random()
    hang(mb.obj('pisa'))
    sky = dict(sun=bd._sun(), clouds=bd._clouds()[:3])
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky


def build_cathedral():
    """The cathedral and the round baptistery behind the tower, on the lawn (simple shapes)."""
    mM = toon(C['marble'], name='duomo')
    rM = toon('#c8643c', name='duomoRoof')
    bM = toon(C['band'], name='duomoBand')
    zc = ZC - 26
    nave = at(box(30, 9, 9, [mM]), -32, 4.5, zc)
    roof = at(box(30.6, 1.0, 9.6, [rM]), -32, 9.5, zc)
    band = at(box(30.2, 0.5, 9.2, [bM]), -32, 6.0, zc)
    dome = at(dome_(3.2, mM), -36, 9.9, zc)
    drum = at(cyl(3.0, 3.0, 2.0, mM, seg=24), -36, 10.4, zc)
    bap = at(cyl(5.5, 5.5, 9, mM, seg=32), 26, 4.5, zc - 6)
    bapband = at(cyl(5.6, 5.6, 0.6, bM, seg=32), 26, 6.5, zc - 6)
    bapdome = at(dome_(5.6, rM, sy=0.9), 26, 9.0, zc - 6)
    cap = at(cyl(0.6, 1.0, 2.0, mM, seg=16), 26, 14.8, zc - 6)
    return group(nave, roof, band, drum, dome, bap, bapband, bapdome, cap, name='duomo')


def dome_(r, mat, sy=1.0):
    return kit.dome(r, mat, sy=sy, seg=24)


def build_trees():
    lM, tM = toon(C['leaf'], name='leaf'), toon(C['trunk'], name='trunk')
    out = []
    for row_z in (CUT - 1.0, ZC - R - 9.0):
        for x in [s * (13.0 + 4.0 * i) for s in (-1, 1) for i in range(7)]:
            if row_z > ZC and -16 < x < -6:          # leave room for the drill rig
                continue
            tr = at(cyl(0.18, 0.22, 2.0, tM, seg=8), x, 1.0, row_z)
            cr = at(ball(1.25, lM, sy=1.05, seg=16), x, 2.9, row_z)
            out.append(group(tr, cr, name='tree'))
    return out, lM


# ---------------------------------------------------------------- the tower
def ring_stage(k, mats):
    """Stage k as a group of meshes, base centre at the origin, y up to HS[k]."""
    mM, m2, bandM, darkM, bellM = mats
    h = HS[k]
    parts = []
    if k == 0:
        parts.append(at(cyl(R, R, h - 0.4, mM, seg=40), 0, (h - 0.4) / 2, 0))
        parts.append(at(cyl(R + 0.12, R + 0.12, 0.4, bandM, seg=40), 0, h - 0.2, 0))
        parts.append(at(cyl(R + 0.15, R + 0.15, 0.35, bandM, seg=40), 0, 0.175, 0))
        # blind arcade: engaged half columns and dark arch panels between them
        for i in range(16):
            a = 2 * math.pi * (i + 0.5) / 16
            parts.append(at(cyl(0.13, 0.13, h - 1.1, m2, seg=8), R * math.cos(a), 0.35 + (h - 1.1) / 2, R * math.sin(a)))
        door = at(box(1.1, 2.4, 0.3, [darkM]), 0.0, 1.55, R - 0.05)
        parts.append(door)
    elif k < 7:
        parts.append(at(cyl(R + 0.1, R + 0.1, 0.35, bandM, seg=40), 0, 0.175, 0))
        parts.append(at(cyl(RC, RC, h + 0.3, mM, seg=32), 0, (h + 0.3) / 2, 0))
        for i in range(18):
            a = 2 * math.pi * (i + 0.25 * (k % 2)) / 18
            parts.append(at(cyl(0.11, 0.11, h - 0.05, m2, seg=8), (R - 0.3) * math.cos(a), 0.35 + (h - 0.05) / 2, (R - 0.3) * math.sin(a)))
        # dark doorways in the inner wall, seen between the columns
        for i in range(-2, 3):
            a = math.pi / 2 + i * 0.42
            d = at(box(0.6, 1.6, 0.12, [darkM]), (RC + 0.02) * math.cos(a), 1.35, (RC + 0.02) * math.sin(a))
            d.rotation_euler = (0, -(a - math.pi / 2), 0)
            parts.append(d)
    else:
        RB = 2.6
        parts.append(at(cyl(R + 0.1, R + 0.1, 0.35, bandM, seg=40), 0, 0.175, 0))
        parts.append(at(cyl(RB, RB, h - 0.4, mM, seg=32), 0, 0.35 + (h - 0.4) / 2, 0))
        parts.append(at(cyl(RB + 0.2, RB + 0.2, 0.35, bandM, seg=32), 0, h + 0.1, 0))
        for i in range(-1, 2):
            a = math.pi / 2 + i * 0.75
            d = at(box(0.9, 1.9, 0.12, [darkM]), (RB + 0.02) * math.cos(a), 1.6, (RB + 0.02) * math.sin(a))
            d.rotation_euler = (0, -(a - math.pi / 2), 0)
            parts.append(d)
    g = group(*parts, name=f'stage{k}')
    return g


def build_tower():
    P = {}
    mats = (toon(C['marble'], name='marble'), toon(C['marble2'], name='marble2'), toon(C['band'], name='band'),
            toon(C['dark'], name='doorDark'), toon(C['bell'], name='bell'))
    P['lean'] = group(name='lean')                  # pivots about the bottom edge of the high side
    P['lean'].location = (-R, 0, 0)
    S, G = [], []
    parent = P['lean']
    for k in range(NS):
        s = group(name=f'pivot{k}')
        s.parent = parent
        s.location = (0, 0, ZC) if k == 0 else (0, HS[k - 1], 0)
        g = ring_stage(k, mats)
        g.parent = s
        g.location = (R, 0, 0)
        S.append(s)
        G.append(g)
        parent = s
    P['S'], P['G'] = S, G
    # the bell, hanging in the front opening of the bell chamber
    bell = cyl(0.25, 0.55, 0.8, mats[4], seg=16)
    bell.location = (0, -0.75, 0)
    hinge = group(bell, name='bellHinge')
    hinge.parent = G[7]
    hinge.location = (0, 2.7, 2.75)
    P['bell'] = hinge
    # the banana: a glowing line along the axis, one piece per stage, in front of the tower
    gM = toon(C['glow'], flat=True, name='bananaGlow')
    P['glow'] = []
    for k in range(NS):
        o = no_shadow(no_line(cyl(0.28, 0.28, HS[k] + 0.12, gM, seg=10)))
        o.parent = S[k]
        o.location = (R, HS[k] / 2, R + 0.9)
        P['glow'].append(o)
    # weeds on the unfinished stump
    wM = toon('#6fae4a', name='weeds')
    P['weeds'] = []
    for i, (dx, dz) in enumerate(((-2.0, 1.2), (0.6, 2.4), (2.4, 0.4), (-0.8, -1.5))):
        o = ball(0.45, wM, sy=0.7, seg=12)
        o.parent = S[2]
        o.location = (R + dx, HS[2] + 0.25, dz)
        P['weeds'].append(o)
    # the foundation, drawn on the cut face, tilting with the tower
    import backdrop as bd
    mb = bd.MB(uv=lambda x, y, z: (x / 2, y / 2))
    fM = toon(C['found'], tex=TEX('bricks'), flat=True, name='foundation')
    x0, x1 = -RF + R, RF + R              # in the lean group's frame (pivot at x = -R)
    mb.face([(x0 - 0.07, YF - 0.07, CUT + 0.04), (x1 + 0.07, YF - 0.07, CUT + 0.04), (x1 + 0.07, 0.0, CUT + 0.04), (x0 - 0.07, 0.0, CUT + 0.04)], INK)
    mb.face([(x0, YF, CUT + 0.043), (x1, YF, CUT + 0.043), (x1, 0.0, CUT + 0.043), (x0, 0.0, CUT + 0.043)], fM)
    for yy in (-0.5, -1.0):
        mb.stroke([(x0 + 0.05, yy), (x1 - 0.05, yy)], 0.05, CUT + 0.046, '#a8957a', steps=2)
    P['found'] = mb.obj('foundation')
    P['found'].parent = P['lean']
    return P


def build_props():
    import backdrop as bd
    P = {}
    # the plumb line: dashed straight-up line from the base centre
    pM = toon(C['plumb'], flat=True, name='plumb')
    dashes = [no_shadow(no_line(at(box(0.16, 0.7, 0.16, [pM]), 0.0, 0.6 + 1.2 * i, CUT + 0.25))) for i in range(25)]
    P['plumb'] = group(*dashes, name='plumbLine')
    # clay squished under the low side (on the face)
    sq = bd.MB()
    sq.oval(0, 0, 0, 3.2, 0.9, toon('#6f7b8c', flat=True, name='squish'), seed=4, wob=0.08)
    P['squish'] = sq.obj('squish')
    P['squish'].location = (3.2, -2.8, CUT + 0.025)
    # water squeezed out of the clay
    wM = toon(C['water'], flat=True, name='drops')
    P['drops'] = [no_shadow(no_line(ball(0.22, wM, sy=1.3, seg=10))) for _ in range(16)]
    # the barrier rope when the tower is closed
    postM, ropeM = toon(C['post'], name='post'), toon(C['rope'], name='rope')
    posts = []
    for i, x in enumerate([-8.0 + 2.9 * j for j in range(6)]):
        posts.append(at(cyl(0.12, 0.14, 1.4, postM, seg=8), x, 0.7, CUT - 0.7))
        posts.append(at(ball(0.18, ropeM, seg=10), x, 1.45, CUT - 0.7))
    posts.append(at(cyl(0.05, 0.05, 14.5, ropeM, seg=6), -0.75, 1.25, CUT - 0.7, rot=(0, 0, math.pi / 2)))
    P['rope'] = group(*posts, name='barrier')
    # the drill rig on the high side
    rM, sM = toon(C['rig'], name='rig'), toon(C['steel'], name='steel')
    RX, RZ = -12.0, CUT - 1.6
    base = at(box(2.6, 1.2, 1.8, [rM]), RX, 0.6, RZ)
    cabin = at(box(1.2, 1.1, 1.4, [rM]), RX - 0.6, 1.75, RZ)
    win_ = at(box(0.7, 0.5, 0.05, [toon('#bfe3f2', name='glass')]), RX - 0.6, 1.9, RZ + 0.72)
    mast = at(box(0.35, 5.0, 0.35, [sM]), RX + 0.9, 2.9, RZ, rot=(0, 0, deg(32)))
    P['rig'] = group(base, cabin, win_, mast, name='rig')
    # the drill pipe on the cut face: from the surface down under the high side
    P['pipe0'] = (-10.6, 0.0)
    P['pipe1'] = (-2.6, -3.0)
    pipe = bd.MB()
    pipe.stroke([P['pipe0'], P['pipe1']], 0.34, 0.0, INK, steps=2)
    pipe.stroke([P['pipe0'], P['pipe1']], 0.22, 0.003, toon(C['steel'], flat=True, name='pipeSteel'), steps=2)
    P['pipe'] = pipe.obj('pipe')
    P['pipe'].location = (0, 0, CUT + 0.05)
    # clay crumbs travelling up the pipe, a bucket and a growing pile
    cM = toon(C['clayFirm'], name='crumb')
    P['crumbs'] = [no_shadow(ball(0.26, cM, sy=0.8, seg=10)) for _ in range(6)]
    bM = toon('#6f7f8f', name='bucket')
    bucket = at(cyl(0.55, 0.45, 0.9, bM, seg=16), -14.6, 0.45, CUT - 0.6)
    P['fill'] = at(cyl(0.5, 0.5, 0.1, cM, seg=16), -14.6, 0.9, CUT - 0.6)
    P['bucket'] = group(bucket, name='bucket')
    P['pile'] = ball(1.4, cM, sy=0.45, seg=16)
    P['pile'].location = (-16.8, 0.0, CUT - 1.8)
    # holes left in the clay under the high side
    hM = toon('#4b3a2d', flat=True, name='holes')
    P['holes'] = []
    for i, (hx, hy) in enumerate(((-2.4, -3.1), (-1.2, -2.9), (-3.4, -3.4), (-0.4, -3.3), (-2.0, -3.8), (-3.0, -2.7))):
        o = no_shadow(no_line(ball(0.32, hM, sy=0.7, sz=0.1, seg=10)))
        o.location = (hx, hy, CUT + 0.03)
        P['holes'].append(o)
    return P


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')

    rig = CameraRig()
    key = rig.key
    HOOK = cam(0.0, 12.0, 26, 8)
    WIDE = cam(1.5, 12.5, 30, 8)
    key(0, 0.01, HOOK)
    key(T('clay', 'soft') - 0.5, 1.2, cam(0.5, -3.5, 17, 12))
    key(T('lean') - 0.1, 1.2, cam(1.5, 3.5, 21, 9))
    key(T('war') - 0.2, 1.2, cam(1.5, 5.5, 26, 8))
    key(T('squeeze', 'heavy') - 0.6, 1.2, cam(1.0, -4.0, 16, 12))
    key(T('t_pause') - 0.2, 1.2, cam(1.5, 5.5, 26, 8))
    key(T('back') - 0.1, 1.2, cam(1.5, 5.0, 23, 8))
    key(T('banana', 'new') - 0.6, 1.4, WIDE)
    key(T('worse') - 0.1, 1.2, cam(2.5, 13.0, 31, 7))
    key(T('worse', 'close') - 0.5, 1.0, cam(0.5, 9.0, 27, 9))
    key(T('dig') - 0.1, 1.2, cam(-3.0, 9.0, 30, 9))
    key(T('dig', 'under') - 0.5, 1.2, cam(-7.0, -1.2, 18, 13))
    key(T('settle', 'slowly') - 0.4, 1.4, WIDE)
    key(T('payoff') - 0.1, 1.2, cam(2.5, 11.5, 29, 8))
    key(T('reframe') - 0.1, 1.4, HOOK)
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
        print('[ep009] far scenery not used:', repr(e))
    build_cathedral()
    trees, leafM = build_trees()
    P = build_tower()
    Q = build_props()
    import figures
    saved = dict(figures.PAL)
    figures.PAL.update(robe='#5b8fd6', trim='#f6e7bd', turban='#fdf8ec', turban2='#fbf5e6', trouser='#6d4a35')
    builders = [figures.make_man() for _ in range(2)]
    figures.PAL.update(saved)
    figures.PAL.update(robe='#f08a24', trim='#fff07a', turban='#ffd23f', turban2='#f2c230', trouser='#3f4f6a')
    engineers = [figures.make_man() for _ in range(2)]
    figures.PAL.update(saved)
    figures.PAL.update(robe='#e0526b', trim='#ffffff', turban='#5bc0eb', turban2='#4aa8d0', trouser='#3f6fb0')
    t1 = figures.make_man()
    figures.PAL.update(saved)
    figures.PAL.update(robe='#7cc05c', trim='#ffffff', turban='#f6e7bd', turban2='#eadbb0', trouser='#6d4a35')
    t2 = figures.make_man()
    figures.PAL.update(saved)
    tourists = [t1, t2]

    rr = random.Random(5)
    drop0 = [(-4.0 + 8.0 * rr.random(), rr.random()) for _ in Q['drops']]

    def place(m, x, y, z, face, s):
        m.root.location = (x, y, z)
        rot(m.root, 0, face, 0)
        scale(m.root, s)

    stub_ok = T('lean', 'after') + 0.7      # after this the upper stages are the rebuilt (banana) ones

    def lean_deg(t):
        a = STUB * ramp(t, T('lean', 'sink') - 0.1, T('lean', 'tips') - T('lean', 'sink') + 0.6, ease.inOut)
        a += (WORST - STUB) * ramp(t, T('worse', 'lean') - 0.1, T('worse', 'metres') - T('worse', 'lean') + 0.4, ease.inOut)
        a -= (WORST - NOW) * ramp(t, T('settle', 'sinks') - 0.3, T('settle', 'straighter') - T('settle', 'sinks') + 0.6, ease.inOut)
        gag = win(t, T('payoff', 'straight', 1) - 0.15, T('payoff', 'just') + 0.1, 0.45, 0.5)
        return a * (1 - gag)

    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = 1 - ramp(t, LOOP, 0.3, ease.in_)
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 55
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.4 + i * 0.15)
        # war: the sky goes grey-red for a moment
        warm = win(t, T('war', 'war') - 0.2, T('war', 'and') + 0.2, 0.4, 0.8)
        sky(mix_hex('#8ed0f4', '#b88a86', warm), mix_hex('#e6f6fc', '#f0c9a8', warm))
        tint('#e6c2b0', warm * 0.25)

        # ---------- the tower: build, rewind to three floors, rebuild with the banana turn
        lean = lean_deg(t)
        P['lean'].rotation_euler = (0, 0, -deg(lean))
        for k in range(NS):
            if k < 3:
                s = pop(t, T('hook', 'stack') + 0.33 * k, 0.3)
            else:
                first = pop(t, T('hook', 'stack') + 0.33 * k, 0.3)
                gone = ramp(t, T('lean', 'after') - 0.1 + 0.08 * (7 - k), 0.25, ease.in_)
                again = pop(t, T('banana', 'new') - 0.2 + 0.45 * (k - 3), 0.3)
                s = again if t > T('banana', 'new') - 0.3 else first * (1 - gone)
            s *= live
            scale(P['G'][k], s)
            turn = DELTA if (k >= 3 and t > stub_ok) else 0.0
            P['S'][k].rotation_euler = (0, 0, deg(turn)) if k > 0 else (0, 0, 0)
        show(P['found'], live > 0.01)
        # the bell swings on "bell tower"
        sw = win(t, T('hook', 'bell') - 0.1, T('clay') + 0.4, 0.2, 0.4)
        P['bell'].rotation_euler = (0, 0, 0.35 * sw * math.sin((t - T('hook', 'bell')) * 9.0))
        # the banana glow
        gk = win(t, T('t_banana') - 0.1, T('worse') + 0.2, 0.3, 0.3)
        for k, o in enumerate(P['glow']):
            sk = clamp01(gk * 1.6 - 0.08 * k)
            if sk > 0.01:
                scale(o, 1, sk, 1)
            else:
                scale(o, 0)
        # weeds on the stump while nobody works on it
        for i, o in enumerate(P['weeds']):
            k_ = pop_win(t, T('war', 'nobody') + 0.25 * i, T('back', 'builders') - 0.1, 0.3)
            scale(o, k_, k_ * 0.7, k_) if k_ > 0.002 else scale(o, 0)

        # ---------- the plumb line: straight up from the base
        pl = max(win(t, T('back', 'still') - 0.1, T('banana', 'cheat'), 0.3, 0.3),
                 win(t, T('banana', 'top') - 0.1, T('t_banana') - 0.1, 0.3, 0.3))
        if pl > 0.01:
            scale(Q['plumb'], 1, pl, 1)
        else:
            scale(Q['plumb'], 0)

        # ---------- the clay: wet, squished, squeezed firm
        sqk = ramp(t, T('lean', 'sink') - 0.1, 1.2) * (1 - ramp(t, T('squeeze', 'firm') - 0.3, 0.8))
        if sqk > 0.01:
            scale(Q['squish'], 0.4 + 0.6 * sqk, sqk, 1)
        else:
            scale(Q['squish'], 0)
        firm = ramp(t, T('squeeze', 'squeezed') - 0.2, T('squeeze', 'firm') - T('squeeze', 'squeezed') + 0.4)
        if t > LOOP - 0.2:
            firm = 1 - ramp(t, LOOP - 0.2, 0.5)
        clayHi = win(t, T('clay', 'soft') - 0.1, T('clay', 'and') + 0.2, 0.3, 0.4)
        base_col = mix_hex(C['clayWet'], C['clayFirm'], firm)
        set_color(stage['clayM'], mix_hex(base_col, '#7a8aa0', clayHi * 0.6))
        # water drops squeezed up and out
        d_on = T('squeeze', 'squeezed') - 0.4 < t < T('squeeze', 'firm') + 0.3
        for i, d in enumerate(Q['drops']):
            x0, ph = drop0[i]
            u = (t * 0.45 + ph) % 1.0
            side = -1 if x0 < 0 else 1
            d.location = (x0 + side * 7.0 * u, -3.2 - 1.5 * ph + 3.0 * u, CUT + 0.06)
            if d_on:
                scale(d, 1.0 - 0.6 * u)
            else:
                scale(d, 0)

        # ---------- builders: stack the first floors, go home for the war, come back
        for j, m in enumerate(builders):
            hx = 7.0 + 1.8 * j
            zz = CUT - 1.0 - 0.7 * j
            a0, a1 = T('lean', 'after') - 0.4, T('war', 'builders') - 0.1
            b0, b1 = T('back', 'builders') - 0.2, T('t_banana') + 0.3
            if a0 < t < a1:
                place(m, hx, 0.0, zz, 0.2, 0.85 * pop(t, a0 + 0.15 * j, 0.3))
                m.pose('stir', t + j * 0.4)
            elif a1 <= t < a1 + 2.0:
                u = t - a1
                place(m, hx + 3.2 * u, 0.0, zz, math.pi / 2, 0.85 * (1 - ramp(t, a1 + 1.4, 0.5)))
                m.pose('walk', t + j * 0.3)
            elif b0 < t < b1:
                u = clamp01((t - b0) / 1.4)
                place(m, lerp(hx + 7.0, hx, u), 0.0, zz, -math.pi / 2 if u < 1 else 0.2, 0.85 * (1 - ramp(t, b1 - 0.3, 0.3)))
                if u < 1:
                    m.pose('walk', t + j * 0.3)
                elif t > T('banana', 'new') - 0.4:
                    m.pose('stir', t + j * 0.4)
                else:
                    m.pose('idle', t + j * 0.4)
            else:
                scale(m.root, 0)

        # ---------- closed
        rk = pop_win(t, T('worse', 'close') - 0.1, T('dig', 'engineers') - 0.2, 0.35)
        scale(Q['rope'], rk) if rk > 0.002 else scale(Q['rope'], 0)

        # ---------- the gentle dig
        rgk = pop_win(t, T('dig', 'engineers') - 0.2, T('payoff') - 0.1, 0.35)
        for o in (Q['rig'], Q['bucket']):
            scale(o, rgk) if rgk > 0.002 else scale(o, 0)
        pk = ramp(t, T('dig', 'drill') - 0.3, 0.8) * (1 - ramp(t, T('payoff') - 0.3, 0.3))
        if pk > 0.01:
            scale(Q['pipe'], pk, pk, 1)
            Q['pipe'].location = (Q['pipe0'][0] * (1 - pk), Q['pipe0'][1] * (1 - pk), CUT + 0.05)
        else:
            scale(Q['pipe'], 0)
        c0, c1 = T('dig', 'drill') + 0.3, T('settle', 'until')
        x0, y0 = Q['pipe1']
        x1, y1 = Q['pipe0']
        n_out = 0
        for i, c in enumerate(Q['crumbs']):
            st = c0 + i * (c1 - c0) / len(Q['crumbs'])
            u = (t - st) / 1.1
            if 0 <= u < 1 and pk > 0.5:
                if u < 0.8:
                    v = u / 0.8
                    c.location = (lerp(x0, x1, v), lerp(y0, y1, v) + 0.05, CUT + 0.12)
                else:
                    v = (u - 0.8) / 0.2
                    c.location = (lerp(x1, -14.6, v), 0.2 + 1.6 * math.sin(v * math.pi), lerp(CUT + 0.12, CUT - 0.6, v))
                scale(c, 1)
            else:
                scale(c, 0)
            if t > st + 1.1:
                n_out += 1
        fill = n_out / len(Q['crumbs'])
        if rgk > 0.002 and fill > 0:
            Q['fill'].location = (-14.6, 0.1 + 0.75 * fill, CUT - 0.6)
            scale(Q['fill'], 1)
        else:
            scale(Q['fill'], 0)
        pile = ramp(t, T('dig', 'one') - 0.2, T('settle', 'until') - T('dig', 'one') + 0.2, ease.lin) * (rgk > 0.002)
        if pile > 0.01:
            scale(Q['pile'], 0.4 + 0.6 * pile, pile, 0.4 + 0.6 * pile)
        else:
            scale(Q['pile'], 0)
        for i, h in enumerate(Q['holes']):
            st = c0 + i * (c1 - c0) / len(Q['holes'])
            hk = pop(t, st, 0.3) * (1 - ramp(t, T('settle', 'sinks') - 0.2 + 0.25 * i, 0.8))
            scale(h, hk) if hk > 0.01 else scale(h, 0)
        for j, m in enumerate(engineers):
            k_ = pop_win(t, T('dig', 'engineers') - 0.1 + 0.15 * j, T('t_dig') + 0.6, 0.3)
            if k_ > 0.002:
                place(m, -9.4 - 1.6 * j, 0.0, CUT - 0.9 - 0.8 * j, -0.3 if j == 0 else 0.3, 0.85 * k_)
                m.pose('dig', t + j * 0.5)
            else:
                scale(m.root, 0)

        # ---------- tourists "holding it up"
        for j, m in enumerate(tourists):
            k_ = pop_win(t, T('payoff') + 0.2 * j, LOOP + 0.1, 0.3) * live
            if k_ > 0.002:
                place(m, 7.8 + 2.0 * j, 0.0, CUT - 1.0 - 0.5 * j, -0.5, 0.85 * k_)
                straight = win(t, T('payoff', 'straight', 1) - 0.1, T('payoff', 'just') + 0.2, 0.2, 0.2)
                m.pose('idle' if straight > 0.5 else 'cheer', t + j * 0.3)
            else:
                scale(m.root, 0)

        # ---------- a hundred years go by: the trees turn through the seasons
        sk = clamp01((t - T('war', 'nobody') + 0.1) / (T('squeeze') - T('war', 'nobody')))
        if 0 < sk < 1:
            cols = ['#6fb45a', '#e0952f', '#f6f4ee', '#8fd06a']
            set_color(leafM, cols[int(sk * 12) % 4])
        else:
            set_color(leafM, C['leaf'])

    return update, rig
