# Episode 006 — The Tower That Grows in Summer (Eiffel Tower). Blender build.
# The tower on the Champ de Mars with its foundations in the cut ground: a solid tower that sinks, the iron lattice
# the wind blows through, the curved legs, rust and the seven-year paint coat climbing band by band, the summer
# stretch, and the whole tower melted into a plate six centimetres thick. Pure function of time.
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
# The tower stands centred at z = CUT - HB, so its two front legs land on the cut plane.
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
from ep002 import rot  # noqa: E402
from ep004 import aim  # noqa: E402

INK = '#241a13'
C = dict(
    grass='#9fcf6a', path='#ead7ad', soil='#c9a06a', clay='#b98d5c', lime='#ddd0b4', line='#8a6a44',
    iron='#8c5b3a', rust='#c2662c', paint='#7a4f33', fresh='#9a6a42', deck='#6f4a30', stone='#d8c8a8',
    solid='#5d4a40', molten='#ff8a2a', gold='#f2c230', water='#6cc0ea', leaf='#6fb45a', trunk='#7a5236',
)

H = 30.0
HB = 5.8
Y1, Y2, Y3 = 5.2, 10.5, 25.2          # the three platforms
NB = 24                               # height bands (each its own material, for the paint)
DY = H / NB
ZC = CUT - HB                         # tower centre


def w(y):
    """Half width of the tower's outer corners at height y (the famous curve)."""
    return 0.35 + (HB - 0.35) * math.exp(-y / 6.3)


def legw(y):
    return 2.0 * max(0.0, 1 - y / Y2) ** 0.7


class Rods:
    """Straight prisms collected into one mesh."""
    def __init__(self):
        self.bm = bmesh.new()

    def add(self, a, b, r, seg=6):
        a, b = Vector(a), Vector(b)
        d = b - a
        if d.length < 1e-4:
            return
        n = d.normalized()
        u = n.orthogonal().normalized()
        v = n.cross(u)
        ra, rb = [], []
        for i in range(seg):
            ang = 2 * math.pi * i / seg
            o = (u * math.cos(ang) + v * math.sin(ang)) * r
            ra.append(self.bm.verts.new(a + o))
            rb.append(self.bm.verts.new(b + o))
        for i in range(seg):
            j = (i + 1) % seg
            self.bm.faces.new((ra[i], ra[j], rb[j], rb[i]))

    def obj(self, name, mat):
        return kit._bm_obj(name, self.bm, mat)


def corners(y):
    """Edge points of the tower at height y, as (x, z) offsets from the centre: list of polylines per leg/face."""
    W = w(y)
    if y < Y2:
        Wi = W - legw(y)
        pts = []
        for sx in (-1, 1):
            for sz in (-1, 1):
                pts.append([(sx * W, sz * W), (sx * Wi, sz * W), (sx * Wi, sz * Wi), (sx * W, sz * Wi)])
        return pts
    return [[(-W, -W), (W, -W), (W, W), (-W, W)]]


# ---------------------------------------------------------------- stage
def build_stage():
    import backdrop as bd
    out = {}
    gM = toon(C['grass'], tex=TEX('grass'), name='grass')
    xs = breaks((-400, -80, 10), (-80, 120, 1.0), (120, 400, 10))
    out['ground'] = sheet(xs, breaks((-24, CUT, 1.0)), lambda x, z: (x, 0.0, z), gM, uv=lambda x, z: (x / 9, z / 9))
    out['far'] = sheet(xs, breaks((-300, -22, 6.0)), lambda x, z: (x, 0.05, z), gM, uv=lambda x, z: (x / 9, z / 9), line=False)
    pM = toon(C['path'], tex=TEX('sand'), name='path')
    out['paths'] = group(poly([(-HB - 2.2, 0.02, ZC - HB - 2.2), (HB + 2.2, 0.02, ZC - HB - 2.2), (HB + 2.2, 0.02, CUT), (-HB - 2.2, 0.02, CUT)], pM, line=False),
                         poly([(-1.8, 0.021, -60), (1.8, 0.021, -60), (1.8, 0.021, ZC - HB - 2.2), (-1.8, 0.021, ZC - HB - 2.2)], pM, line=False), name='paths')
    YB = -60.0
    faceM = toon(C['soil'], tex=TEX('soil'), flat=True, name='soilFace')
    out['face'] = sheet(xs, breaks((0, 1, 0.05)), lambda x, v: (x, YB * (1 - v), CUT), faceM, uv=lambda x, v: (x / 8, YB * (1 - v) / 8))
    before = set(bpy.data.objects)
    mb = bd.MB(uv=lambda x, y, z: (x / 8, y / 8))
    clayM = toon(C['clay'], tex=TEX('soil'), flat=True, name='clay')
    limeM = toon(C['lime'], tex=TEX('soil'), flat=True, name='lime')
    l1 = lambda x: -3.2 + 0.3 * math.sin(x * 0.21 + 1)
    l2 = lambda x: -9.5 + 0.4 * math.sin(x * 0.15 + 2)
    xf = breaks((-200, 200, 0.5))
    for a, b in zip(xf, xf[1:]):
        mb.face([(a, l2(a), CUT + 0.01), (b, l2(b), CUT + 0.01), (b, l1(b), CUT + 0.01), (a, l1(a), CUT + 0.01)], clayM)
        mb.face([(a, YB, CUT + 0.01), (b, YB, CUT + 0.01), (b, l2(b), CUT + 0.01), (a, l2(a), CUT + 0.01)], limeM)
    mb.obj('layers')
    mb = bd.MB()
    for f in (l1, l2):
        pts = [(x, f(x)) for x in xf]
        for i in range(0, len(pts) - 1, 40):
            mb.stroke(pts[i:i + 41], 0.07, CUT + 0.02, C['line'], steps=160, round_ends=False)
    mb.stroke([(x, -0.05) for x in xf[::4]], 0.05, CUT + 0.02, '#5d8f3a', steps=200, round_ends=False)
    mb.obj('layer_lines')
    # masonry foundations under the two front legs
    mb = bd.MB(uv=lambda x, y, z: (x / 2, y / 2))
    stM = toon(C['stone'], tex=TEX('bricks'), flat=True, name='footing')
    for sx in (-1, 1):
        x0, x1 = sx * (HB - 2.4) - 1.6, sx * (HB - 2.4) + 1.6
        if sx > 0:
            x0, x1 = sx * HB - 3.2, sx * HB + 0.4
        else:
            x0, x1 = -HB - 0.4, -HB + 3.2
        mb.face([(x0 - 0.07, -6.07, CUT + 0.03), (x1 + 0.07, -6.07, CUT + 0.03), (x1 + 0.07, 0.0, CUT + 0.03), (x0 - 0.07, 0.0, CUT + 0.03)], INK)
        mb.face([(x0, -6.0, CUT + 0.033), (x1, -6.0, CUT + 0.033), (x1, 0.0, CUT + 0.033), (x0, 0.0, CUT + 0.033)], stM)
        for yy in (-1.5, -3.0, -4.5):
            mb.stroke([(x0 + 0.05, yy), (x1 - 0.05, yy)], 0.05, CUT + 0.036, '#a8957a', steps=2)
    out['footings'] = mb.obj('footings')
    r = random.Random(6)
    mb = bd.MB()
    for i in range(380):
        x, y = -110 + 230 * r.random(), -58 + 57 * r.random()
        if abs(x) < HB + 1.0 and y > -6.5:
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
    d1 = bd.waves(51, 60)
    hang(bd.curtain('hills_far', xs, lambda x: 3.0 + 2.5 * d1(x), -260, toon('#b9d3a8', flat=True), toon('#6f8f62', flat=True), 0.3))
    # a row of Paris buildings: cream walls, blue-grey roofs
    mb = bd.MB()
    r = random.Random(12)
    x = -260.0
    while x < 260:
        bw = 6 + 6 * r.random()
        bh = 5 + 4 * r.random()
        mb.face([(x, 0, -150), (x + bw, 0, -150), (x + bw, bh, -150), (x, bh, -150)], '#efe2c8')
        mb.face([(x - 0.3, bh, -149.9), (x + bw + 0.3, bh, -149.9), (x + bw - 0.8, bh + 2.0, -149.9), (x + 0.8, bh + 2.0, -149.9)], '#7f8fa3')
        for k in range(int(bw // 2.2)):
            for j in range(int(bh // 2.0)):
                mb.face([(x + 0.8 + k * 2.2, 0.8 + j * 2.0, -149.8), (x + 1.6 + k * 2.2, 0.8 + j * 2.0, -149.8), (x + 1.6 + k * 2.2, 1.9 + j * 2.0, -149.8), (x + 0.8 + k * 2.2, 1.9 + j * 2.0, -149.8)], '#a7b5c4')
        x += bw + 0.6 + 2 * r.random()
    hang(mb.obj('paris'))
    sky = dict(sun=bd._sun(), clouds=bd._clouds()[:3])
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky


def build_trees():
    T_ = []
    lM, tM = toon(C['leaf'], name='leaf'), toon(C['trunk'], name='trunk')
    for row_z in (CUT - 1.6, ZC - HB - 5.0):
        for x in [s * (9.5 + 3.2 * i) for s in (-1, 1) for i in range(8)]:
            tr = at(cyl(0.18, 0.22, 2.0, tM, seg=8), x, 1.0, row_z)
            cr = at(ball(1.25, lM, sy=1.05, seg=16), x, 2.9, row_z)
            T_.append(group(tr, cr, name='tree'))
    return T_, lM


# ---------------------------------------------------------------- the tower
def build_tower():
    P = {}
    mats = [toon(C['iron'], name=f'iron{k}') for k in range(NB)]
    bands = []
    for k in range(NB):
        y0, y1 = k * DY, (k + 1) * DY
        R = Rods()
        rc = 0.16 if y0 < Y2 else (0.13 if y0 < Y3 else 0.09)
        rb = 0.055 if y0 < Y3 else 0.04
        c0, c1 = corners(y0), corners(min(y1, H - 0.01))
        if y0 < Y2 <= y1:            # legs merge into the shaft here
            c1 = [[(sx * w(y1), sz * w(y1))] * 4 for sx in (-1, 1) for sz in (-1, 1)]
            c1 = [[p[0]] * 4 for p in c1]
        if y0 < Y3 or True:
            for poly0, poly1 in zip(c0, c1):
                n = len(poly0)
                for i in range(n):
                    a0, a1 = poly0[i], poly1[i % len(poly1)]
                    R.add((a0[0], y0, a0[1] + ZC), (a1[0], y1, a1[1] + ZC), rc)
                    j = (i + 1) % n
                    b0, b1 = poly0[j], poly1[j % len(poly1)]
                    # X bracing on this face
                    R.add((a0[0], y0, a0[1] + ZC), (b1[0], y1, b1[1] + ZC), rb)
                    R.add((b0[0], y0, b0[1] + ZC), (a1[0], y1, a1[1] + ZC), rb)
                    if k % 2 == 0:
                        R.add((a0[0], y0, a0[1] + ZC), (b0[0], y0, b0[1] + ZC), rb)
        o = R.obj(f'band{k}', mats[k])
        o['k'] = k
        bands.append(o)
    P['bands'], P['mats'] = bands, mats
    # decorative arches between the legs, and the platforms
    deckM = toon(C['deck'], name='deck')
    goldM = toon(C['gold'], name='trimGold')
    arches = Rods()
    for side in range(4):
        pts = []
        for i in range(25):
            th = math.pi * i / 24
            x = -3.3 * math.cos(th)
            y = 0.7 + (Y1 - 1.2) * math.sin(th)
            zz = w(y)
            if side == 0:
                pts.append((x, y, ZC + zz))
            elif side == 1:
                pts.append((x, y, ZC - zz))
            elif side == 2:
                pts.append((zz, y, ZC + x))
            else:
                pts.append((-zz, y, ZC + x))
        for a, b in zip(pts, pts[1:]):
            arches.add(a, b, 0.11)
    P['arches'] = arches.obj('arches', toon(C['iron'], name='archIron'))
    plats = []
    for y, extra in ((Y1, 0.7), (Y2, 0.5), (Y3, 0.35)):
        s = 2 * w(y) + extra
        d = at(box(s, 0.42, s, [deckM]), 0, y, ZC)
        rail = at(box(s + 0.1, 0.1, s + 0.1, [goldM]), 0, y + 0.3, ZC)
        plats.append(group(d, rail, name=f'plat{y}'))
    cab = at(box(0.9, 1.0, 0.9, [deckM]), 0, Y3 + 0.7, ZC)
    top = at(cyl(0.06, 0.12, H + 1.5 - Y3, deckM, seg=8), 0, (Y3 + H + 1.5) / 2 + 0.6, ZC)
    plats.append(group(cab, top, name='top'))
    P['plats'] = plats
    P['all'] = group(*bands, P['arches'], *plats, name='tower')
    # the solid tower that sinks
    prof = [(w(y) * math.sqrt(2), y) for y in [i * H / 30 for i in range(31)]] + [(0.0, H)]
    sol = lathe(prof, toon(C['solid'], name='solidIron'), seg=4)
    sol.rotation_euler = (0, math.pi / 4, 0)
    P['solid'] = group(sol, name='solidTower')
    P['solid'].location = (0, 0, ZC)
    # the straight tower that bends (a stack of segments)
    sM = toon('#9aa6b8', name='straightGhost')
    P['straight'] = [box(1.6, 2.4, 1.6, [sM]) for _ in range(11)]
    # the molten plate
    P['plate'] = box(2 * HB, 1.0, 2 * HB, [toon(C['molten'], name='molten')])
    P['plateM'] = P['plate'].data.materials[0]
    # wind streaks, rain, crumbs
    wM = toon('#f4fbff', flat=True, name='wind')
    P['wind'] = [no_shadow(no_line(ball(1.0, wM, sx=2.2, sy=0.13, sz=0.13, seg=12))) for _ in range(9)]
    rM = toon(C['water'], flat=True, name='rain')
    P['rain'] = [no_shadow(no_line(cyl(0.03, 0.03, 0.6, rM, seg=5))) for _ in range(46)]
    cM = toon(C['rust'], name='crumb')
    P['crumbs'] = [box(0.18, 0.12, 0.14, [cM]) for _ in range(6)]
    # the curve highlight along the left front edge
    gl = Rods()
    pts = [(-w(y) - 0.25, y, ZC + w(y) + 0.7) for y in [i * 0.5 for i in range(int(Y3 / 0.5) + 1)]]
    for a, b in zip(pts, pts[1:]):
        gl.add(a, b, 0.3, seg=10)
    P['curve'] = no_shadow(no_line(gl.obj('curve_glow', toon('#ff9a3c', flat=True, name='curveGlow'))))
    P['curveN'] = len(pts) - 1
    return P


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')
    import backdrop as bd

    rig = CameraRig()
    key = rig.key
    HOOK = cam(0.0, 13.4, 22.5, 8)
    key(0, 0.01, HOOK)
    key(T('heavy') - 0.2, 1.2, cam(0.0, 10.0, 24, 9))
    key(T('heavy', 'sink') - 0.6, 0.9, cam(0.0, 5.0, 22, 12))
    key(T('lattice', 'thin') - 0.5, 1.0, cam(-4.2, 4.0, 7.5, 6, 0.15))
    key(T('lattice', 'mostly') - 0.5, 1.2, cam(0.0, 13.4, 22.5, 8))
    key(T('wind') - 0.2, 1.2, cam(3.5, 13.0, 32, 6))
    key(T('legs') - 0.2, 1.2, cam(-1.0, 13.0, 23, 8))
    key(T('rust') - 0.2, 1.2, cam(-2.5, 6.0, 13, 6))
    key(T('paint') - 0.2, 1.2, cam(0.0, 13.4, 22.5, 8))
    key(T('hot') - 0.2, 1.2, cam(-3.0, 13.5, 26, 5))
    key(T('hot', 'every') - 0.4, 0.9, cam(-4.2, 4.2, 7.0, 6, 0.15))
    key(T('grow') - 0.2, 1.0, cam(0.0, 14.0, 23, 6))
    key(T('payoff') - 0.2, 1.2, cam(0.0, 13.0, 24, 8))
    key(T('payoff', 'melted') - 0.4, 1.2, cam(0.0, 3.0, 17, 16))
    key(T('payoff', 'six') - 0.5, 0.9, cam(-2.0, 0.8, 9, 18))
    key(T('reframe') - 0.1, 1.4, HOOK)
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
        print('[ep006] far scenery not used:', repr(e))
    trees, leafM = build_trees()
    P = build_tower()
    import figures
    saved = dict(figures.PAL)
    figures.PAL.update(robe='#e9e4d8', trim='#c9c2b2', turban='#f4efe2', turban2='#e6dfd0', trouser='#5c5f6b')
    painters = [figures.make_man() for _ in range(3)]
    figures.PAL.update(saved)
    rr = random.Random(3)
    rain0 = [(-9 + 14 * rr.random(), 14 * rr.random(), CUT - 0.5 - 2 * rr.random()) for _ in P['rain']]
    painter_y = [2.2, 7.6, 14.0]

    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = 1 - ramp(t, LOOP, 0.3, ease.in_)
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 55
            hot = win(t, T('hot', 'sun') - 0.2, T('t_grow') + 0.3, 0.6, 0.6)
            scale(sky_['sun'], 1 + 0.9 * hot)
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.4 + i * 0.15)

        # ---------- which tower: lattice, or the solid one that sinks
        sol_on = T('heavy', 'solid') - 0.2 < t < T('lattice', 'build') - 0.1
        rebuild0 = T('lattice', 'build') - 0.2
        melt0, melt1 = T('payoff', 'melted') - 0.1, T('payoff', 'down') + 0.6
        rise0 = T('reframe', 'tower') - 0.2
        vis = []
        for b in P['bands']:
            k = b['k']
            if t < T('heavy', 'solid') - 0.2:
                s = pop(t, 0.25 + 0.12 * k, 0.25)
            elif sol_on:
                s = 0.0
            else:
                s = pop(t, rebuild0 + 0.06 * k, 0.25)
            s *= live
            show(b, s > 0.01)
            vis.append(s > 0.01)
        # the arches and decks follow the bands they sit in
        for o, yk in ((P['arches'], 1), (P['plats'][0], int(Y1 / DY)), (P['plats'][1], int(Y2 / DY)), (P['plats'][2], int(Y3 / DY)), (P['plats'][3], NB - 1)):
            show(o, vis[min(yk, NB - 1)])
        # the whole tower: summer stretch, lean, exploded view, melting, breathing
        tw = P['all']
        grow = win(t, T('grow', 'grows') - 0.2, T('t_grow') + 0.6, 1.2, 0.8)
        lean = win(t, T('grow', 'leans') - 0.2, T('t_grow') + 0.6, 0.8, 0.8)
        melt = ramp(t, melt0, melt1 - melt0, ease.inOut) * (1 - ramp(t, rise0, 1.4, ease.out))
        breathe = 0.025 * math.sin((t - T('reframe', 'breathes')) * 4.0) * win(t, T('reframe', 'breathes') - 0.2, LOOP - 0.1, 0.3, 0.3)
        sy = (1 + 0.07 * grow + breathe) * (1 - 0.995 * melt)
        tw.scale = (1, sy, 1)
        tw.location = (0, 0, 0)
        tw.rotation_euler = (0, 0, 0.035 * lean)
        # exploded view at "eighteen thousand pieces"
        ex = win(t, T('payoff', 'eighteen') - 0.2, T('payoff', 'melted') - 0.2, 0.6, 0.6)
        for b in P['bands']:
            k = b['k']
            b.location = (0.0, ex * 0.55 * k, 0.0)
        # the molten plate
        pk = ramp(t, melt0 + 0.6, 1.0) * (1 - ramp(t, rise0, 0.8))
        if pk > 0.002:
            P['plate'].location = (0, 0.06 * pk / 2, ZC)
            scale(P['plate'], 1, max(0.002, 0.12 * pk), 1)
            cool = ramp(t, T('payoff', 'only') - 0.3, 1.2)
            set_color(P['plateM'], mix_hex(C['molten'], C['paint'], cool))
        else:
            scale(P['plate'], 0)
        # ---------- the solid tower sinks
        so = P['solid']
        if sol_on:
            sink = ramp(t, T('heavy', 'sink') - 0.1, 1.2, ease.in_)
            so.location = (0, -6.0 * sink, ZC)
            scale(so, pop(t, T('heavy', 'solid') - 0.2, 0.3))
        else:
            scale(so, 0)
        # ---------- the straight tower that bends
        st_on = win(t, T('wind', 'straight') - 0.3, T('legs', 'curve') + 0.2, 0.3, 0.3)
        bend = ramp(t, T('wind', 'bend') - 0.3, 0.9, ease.out)
        x, y, a = 14.0, 0.0, 0.0
        for i, sgm in enumerate(P['straight']):
            if st_on > 0.01:
                cx = x - math.sin(a) * 1.2
                cy = y + math.cos(a) * 1.2
                sgm.location = (cx, cy, ZC)
                sgm.rotation_euler = (0, 0, -a)
                scale(sgm, st_on)
                x += math.sin(a) * 2.4
                y += math.cos(a) * 2.4
                a += 0.045 * bend * (1 + i * 0.25)
            else:
                scale(sgm, 0)
        # ---------- wind streaks through the lattice (and the stronger wind up high)
        w_on = T('lattice', 'wind') - 0.3 < t < T('t_lattice') + 0.2 or T('wind') - 0.1 < t < T('legs') + 0.3
        for i, o in enumerate(P['wind']):
            ph = (t * 0.55 + i / 9) % 1
            yy = 2.0 + 3.0 * i
            sp = 1.0 + yy / 12
            o.location = (-18 + 36 * ((t * 0.5 * sp + i * 0.37) % 1), yy, ZC + (i % 3 - 1) * 1.5)
            scale(o, 0.8 + 0.08 * yy if w_on else 0, 1, 1)
        # ---------- the curve
        ck = ramp(t, T('legs', 'curve') - 0.1, T('legs', 'leaning') - T('legs', 'curve') + 0.6) * (1 - ramp(t, T('rust') - 0.3, 0.4))
        if ck > 0.01:
            scale(P['curve'], 1, ck, 1)
        else:
            scale(P['curve'], 0)
        # ---------- rust and paint: each band's colour
        rk = ramp(t, T('rust', 'rain') - 0.1, T('rust', 'crumbles') - T('rust', 'rain') + 0.4)
        p0, p1 = T('paint', 'climb') - 0.2, T('paint', 'paint') + 0.2
        lvl = clamp01((t - p0) / (p1 - p0)) * NB
        for k, m in enumerate(P['mats']):
            if t < T('rust') - 0.2 or t > LOOP:
                col = C['iron']
            elif t < p0:
                col = mix_hex(C['iron'], C['rust'], rk)
            else:
                f = clamp01(lvl - k)
                col = mix_hex(C['rust'], C['fresh'], f)
            if t > T('t_paint') + 0.5 and t <= LOOP:
                col = mix_hex(C['fresh'], C['iron'], ramp(t, T('t_paint') + 0.5, 1.0))
            set_color(m, col)
        # rain and crumbs
        r_on = T('rust', 'rain') - 0.4 < t < T('paint') + 0.2
        for i, d in enumerate(P['rain']):
            x0, y0, z0 = rain0[i]
            yy = (y0 - t * 9.0) % 14.0
            d.location = (x0, yy, z0)
            show(d, r_on)
        for i, c in enumerate(P['crumbs']):
            u = t - (T('rust', 'crumbles') - 0.1 + 0.12 * i)
            if 0 < u < 1.2 and t < T('paint'):
                c.location = (-3.2 + 0.3 * i, max(0.07, 5.5 - 0.4 * i - 4.9 * u * u), ZC + w(5) + 0.2)
                show(c, True)
            else:
                show(c, False)
        # ---------- painters climb with the paint line
        for j, m in enumerate(painters):
            on = pop_win(t, T('paint', 'painters') - 0.3 + 0.15 * j, T('t_paint') + 0.4, 0.3)
            if on > 0.002:
                yy = painter_y[j] + max(0.0, lvl * DY - painter_y[j] - 1.0) * (0.25 + 0.1 * j)
                yy = min(yy, [8.0, 17.0, 23.0][j])
                m.root.location = (-w(yy) * 0.45 + j * 0.9, yy, ZC + w(yy) + 0.35)
                rot(m.root, 0, 0.2, 0)
                scale(m.root, 0.55 * on)
                m.pose('stir', t + j * 0.3)
            else:
                scale(m.root, 0)
        # ---------- trees change with the seasons at the end
        sk = clamp01((t - T('reframe', 'seasons') + 0.4) / 1.4)
        if sk > 0 and t < LOOP:
            cols = ['#6fb45a', '#e0952f', '#f6f4ee', '#8fd06a']
            j = min(3, int(sk * 4))
            set_color(leafM, cols[j])
        else:
            set_color(leafM, C['leaf'])

    return update, rig
