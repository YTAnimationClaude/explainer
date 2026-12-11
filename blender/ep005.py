# Episode 005 — The City Under Your Feet (Derinkuyu). Blender build.
# A Cappadocian village sliced open: a cellar under a house, then floor under floor of carved rooms (stable, kitchen,
# wine press, church, bedrooms, store, well), the air shaft from the surface to the bottom, the entry tunnel with its
# rolling stone door, the well that reaches the water, and the 1963 wall that hid it all. Pure function of time.
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
# Depth order on the cut face: props +0.04..0.05, pillars +0.036, rooms +0.03, tunnels +0.025, layers +0.01.
# People underground stand in front of the face at CUT + 0.45; the haze sheets float at CUT + 1.2.
import math
import os
import random
import sys

import bpy
from mathutils import Matrix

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
    ground='#e6cf9f', tuff='#ecd8b6', top='#c99f72', line='#b08a62', cave='#b9885b', caveFloor='#9b6c45',
    halo1='#c99563', halo2='#d9a96f', lamp='#ffd05a', pillar='#e3c9a0', aquifer='#a9cddd', water='#5fb2e6',
    stone='#cfc0a6', stoneDark='#a8957a', plaster='#f4ecdc', purple='#7d3563', grape='#5c2a57', fire='#ff8a2a',
    fire2='#ffd34a', clay='#c0714a', jar='#c9693f', wood='#8a5a35', sack='#d4b27a', blanket='#c45a4a',
    house='#ead6b2', house2='#f1e2c6', houseDark='#6b4a32', arch='#cfa06c', column='#e0c08f',
    blue='#3d8fe0', grey='#8f8a82', hazeAir='#6f6960', hazeDark='#1d1814', chimney='#efd9bc', cap='#9c7a5c',
)

NL = 8                                   # levels drawn (0 = the cellar)
GAP = 3.0


def FY(k):
    """Floor height of level k."""
    return -3.0 - GAP * k


# level rooms: x0, x1, height
ROOMS = [(-2.0, 2.45, 2.2), (-7.6, 6.6, 2.3), (-6.4, 6.6, 2.3), (-6.8, 6.6, 2.3),
         (-6.0, 6.6, 2.6), (-6.6, 6.6, 2.3), (-6.2, 6.6, 2.3), (-6.8, 6.6, 2.3)]
PILLARS = {2: [-5.0], 3: [1.9], 5: [-2.3], 6: [0.9], 7: [0.6]}
SHX, SHW = 8.6, 1.1                      # the air shaft
ENT0, ENT1 = (-15.4, 0.35), (-7.3, FY(1) + 0.8)   # the entry tunnel (centre line)
ENTW = 1.6
WELLX = -1.6
WATER_Y = -29.0
DOOR_R = 1.17
DOOR_HOME, DOOR_SHUT = -4.0, -6.45


def conn(k):
    """The sloping stair tunnel from level k down to level k+1: (start, end) centre points."""
    if k == 0:
        return (2.0, FY(0) + 0.45), (4.6, FY(1) + 0.45)
    s = 1 if k % 2 else -1
    return (s * 3.2, FY(k) + 0.45), (s * 5.8, FY(k + 1) + 0.45)


def _rect(mb, x0, y0, x1, y1, z, col, ink=0.0):
    if ink:
        mb.face([(x0 - ink, y0 - ink, z), (x1 + ink, y0 - ink, z), (x1 + ink, y1 + ink, z), (x0 - ink, y1 + ink, z)], INK)
        z += 0.003
    mb.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], col)


def _clip(pts, ymax):
    """Clip a convex 2D polygon to y <= ymax."""
    out = []
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        pin, qin = p[1] <= ymax, q[1] <= ymax
        if pin:
            out.append(p)
        if pin != qin:
            f = (ymax - p[1]) / (q[1] - p[1])
            out.append((p[0] + f * (q[0] - p[0]), ymax))
    return out


def _band(mb, a, b, w, z, col, ink=0.06, ymax=None):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L
    for ww, c, zz in ((w / 2 + ink, INK, z), (w / 2, col, z + 0.003)):
        pts = [(a[0] + nx * ww, a[1] + ny * ww), (b[0] + nx * ww, b[1] + ny * ww), (b[0] - nx * ww, b[1] - ny * ww), (a[0] - nx * ww, a[1] - ny * ww)]
        if ymax is not None:
            pts = _clip(pts, ymax - (0 if c == INK else 0.0))
        if len(pts) >= 3:
            mb.face([(x, y, zz) for x, y in pts], c)


def room_pts(x0, x1, y0, h, arch=0.35, r=0.3, n=12):
    """A carved room: rounded bottom corners and a shallow vaulted ceiling (convex)."""
    pts = []
    for i in range(4):                                   # bottom-right corner
        a = -math.pi / 2 + math.pi / 2 * i / 3
        pts.append((x1 - r + r * math.cos(a), y0 + r + r * math.sin(a)))
    yc = y0 + h - arch
    for i in range(n + 1):                               # vault, right to left
        u = 1 - 2 * i / n
        pts.append((lerp(x0, x1, (u + 1) / 2), yc + arch * (1 - u * u)))
    for i in range(4):                                   # bottom-left corner
        a = math.pi + math.pi / 2 * i / 3
        pts.append((x0 + r + r * math.cos(a), y0 + r + r * math.sin(a)))
    return pts


def _room(mb, x0, x1, y0, h, z, mat):
    e = 0.07
    mb.face([(x, y, z) for x, y in room_pts(x0 - e, x1 + e, y0 - e, h + 2 * e)], INK)
    mb.face([(x, y, z + 0.003) for x, y in room_pts(x0, x1, y0, h)], mat)
    mb.face([(x0 + 0.25, y0, z + 0.005), (x1 - 0.25, y0, z + 0.005), (x1 - 0.25, y0 + 0.16, z + 0.005), (x0 + 0.25, y0 + 0.16, z + 0.005)], C['caveFloor'])


def _lamp(mb, x, y, z):
    mb.oval(x, y, z, 0.95, 0.62, C['halo1'], seg=24)
    mb.oval(x, y, z + 0.002, 0.55, 0.38, C['halo2'], seg=20)
    mb.oval(x, y - 0.12, z + 0.004, 0.16, 0.07, INK, seg=12)
    mb.oval(x, y + 0.02, z + 0.006, 0.07, 0.12, C['lamp'], seg=12)


def recenter(o, cx, cy):
    o.data.transform(Matrix.Translation((-cx, -cy, 0)))
    o.location = (cx, cy, 0)
    return o


# ---------------------------------------------------------------- stage
def build_stage():
    import backdrop as bd
    out = {}
    gM = toon(C['ground'], tex=TEX('sand'), name='ground')
    xs = breaks((-400, -80, 10), (-80, 120, 1.0), (120, 400, 10))
    out['ground'] = sheet(xs, breaks((-24, CUT, 1.0)), lambda x, z: (x, 0.0, z), gM, uv=lambda x, z: (x / 9, z / 9))
    out['far'] = sheet(xs, breaks((-300, -22, 6.0)), lambda x, z: (x, 0.05, z), gM, uv=lambda x, z: (x / 9, z / 9), line=False)
    YB = -70.0
    faceM = toon(C['tuff'], tex=TEX('soil'), flat=True, name='tuffFace')
    out['face'] = sheet(xs, breaks((0, 1, 0.05)), lambda x, v: (x, YB * (1 - v), CUT), faceM, uv=lambda x, v: (x / 8, YB * (1 - v) / 8))
    before = set(bpy.data.objects)
    mb = bd.MB(uv=lambda x, y, z: (x / 8, y / 8))
    topM = toon(C['top'], tex=TEX('soil'), flat=True, name='topsoil')
    aqM = toon(C['aquifer'], tex=TEX('soil'), flat=True, name='aquifer')
    deepM = toon('#d2bb96', tex=TEX('soil'), flat=True, name='deepRock')
    top = lambda x: -0.55 + 0.12 * math.sin(x * 0.41) + 0.08 * math.sin(x * 0.9 + 1)
    aq0 = lambda x: -28.4 + 0.25 * math.sin(x * 0.23 + 1)
    aq1 = lambda x: -31.2 + 0.3 * math.sin(x * 0.19 + 2)
    xf = breaks((-200, 200, 0.5))
    for a, b in zip(xf, xf[1:]):
        mb.face([(a, top(a), CUT + 0.01), (b, top(b), CUT + 0.01), (b, 0, CUT + 0.01), (a, 0, CUT + 0.01)], topM)
        mb.face([(a, aq1(a), CUT + 0.01), (b, aq1(b), CUT + 0.01), (b, aq0(b), CUT + 0.01), (a, aq0(a), CUT + 0.01)], aqM)
        mb.face([(a, YB, CUT + 0.01), (b, YB, CUT + 0.01), (b, aq1(b), CUT + 0.01), (a, aq1(a), CUT + 0.01)], deepM)
    mb.obj('layers')
    mb = bd.MB()
    for f in (top, aq0, aq1):
        pts = [(x, f(x)) for x in xf]
        for i in range(0, len(pts) - 1, 40):
            mb.stroke(pts[i:i + 41], 0.07, CUT + 0.02, C['line'], steps=160, round_ends=False)
    # soft bedding lines in the tuff, kept off the city
    r = random.Random(4)
    for k, y0 in enumerate((-4.6, -9.1, -15.4, -20.2, -25.6, -34, -40)):
        x = -200.0
        while x < 200:
            L = 2 + 5 * r.random()
            if not (-10 < x + L and x < 11 and y0 > -30):
                mb.stroke([(x, y0 + 0.2 * math.sin(x * 0.2 + k)), (x + L, y0 + 0.2 * math.sin((x + L) * 0.2 + k))], 0.05, CUT + 0.02, '#cdb08a', steps=6)
            x += L + 1.5 + 3 * r.random()
    # water dashes in the wet layer
    for i in range(160):
        x = -120 + 240 * r.random()
        y = -29.0 - 1.8 * r.random()
        mb.stroke([(x, y), (x + 0.5, y)], 0.06, CUT + 0.021, '#6fa8c6', steps=2)
    mb.obj('layer_lines')
    mb = bd.MB()
    for i in range(260):
        x, y = -110 + 230 * r.random(), -60 + 59 * r.random()
        if -10.5 < x < 11.5 and y > -31.5:
            continue
        if -31.5 < y < -28:
            continue
        rad = 0.12 + 0.18 * r.random()
        sd = r.randrange(999)
        mb.oval(x, y, CUT + 0.03, rad + 0.05, rad * 0.7 + 0.05, INK, seed=sd, wob=0.06)
        mb.oval(x, y, CUT + 0.033, rad, rad * 0.7, r.choice(('#f4e8d6', '#e8dac2', '#dccbaf')), seed=sd, wob=0.06)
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
    d1, d2 = bd.waves(41, 70), bd.waves(42, 45)
    # the snowy volcano far away, then two ranges of pale tuff hills
    vol = lambda x: max(0.0, 26.0 - abs(x + 60) * 0.42)
    hang(bd.curtain('volcano', xs, lambda x: 3.0 + vol(x) + 1.5 * d1(x), -300, toon('#d8c3b6', flat=True), toon('#9c7f70', flat=True), 0.3))
    snowM = toon('#fbfaf6', flat=True, name='snowcap')
    hang(poly([(-60 - 10.5, 3 + 26 - 4.4, -299.5), (-60 + 10.5, 3 + 26 - 4.4, -299.5), (-60, 3 + 26 + 0.3, -299.5)], snowM, line=False))
    hang(bd.curtain('hills_far', xs, lambda x: 4.0 + 3.0 * d1(x + 40), -220, toon('#f0d6bd', flat=True), toon('#b48a6a', flat=True), 0.3))
    hang(bd.curtain('hills_near', xs, lambda x: 1.4 + 1.8 * d2(x), -150, toon('#f4dcc0', flat=True), toon('#b48a6a', flat=True), 0.25))
    sky = dict(sun=bd._sun(), clouds=bd._clouds()[:3])
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky


def build_village():
    """Fairy chimneys, little stone houses and hot-air balloons above ground."""
    V = {}
    chM, capM = toon(C['chimney'], tex=TEX('plaster'), name='chimney'), toon(C['cap'], name='chimneyCap')
    r = random.Random(9)
    spots = [(-34, -16), (-27, -30), (-44, -40), (22, -18), (31, -34), (46, -26), (-14, -48), (12, -55), (58, -50), (-60, -24)]
    for i, (x, z) in enumerate(spots):
        h = 6 + 5 * r.random()
        rad = 2.4 + 1.2 * r.random()
        c = at(cyl(rad * 0.38, rad, h, chM, seg=20), x, h / 2, z)
        cp = at(ball(rad * 0.62, capM, sy=0.55, seg=16), x, h + 0.15, z)
        door = at(disc(0.35, toon('#5a3c2a', flat=True), sx=0.8, sy=1.3, seg=14), x, 1.0, z + rad * 0.62)
        group(c, cp, door, name=f'chimney{i}')
    hM, h2M, dM = toon(C['house'], tex=TEX('plaster'), name='house'), toon(C['house2'], tex=TEX('plaster'), name='house2'), toon(C['houseDark'], flat=True, name='door')

    def house(x, z, w, h, d, mat, name):
        b = at(box(w, h, d, [mat]), x, h / 2, z)
        roof = at(box(w + 0.25, 0.25, d + 0.25, [mat]), x, h + 0.12, z)
        zf = z + d / 2 + 0.01
        door = poly([(x - 0.4, 0, zf), (x + 0.4, 0, zf), (x + 0.4, 1.6, zf), (x - 0.4, 1.6, zf)], dM)
        win_ = poly([(x + w / 2 - 1.1, 1.4, zf), (x + w / 2 - 0.5, 1.4, zf), (x + w / 2 - 0.5, 2.0, zf), (x + w / 2 - 1.1, 2.0, zf)], dM)
        return group(b, roof, door, win_, name=name)
    V['home'] = house(0.4, CUT - 2.0, 4.6, 2.8, 3.2, hM, 'home')
    house(-9.5, CUT - 7.5, 4.0, 2.4, 3.0, h2M, 'house_b')
    house(6.2, CUT - 9.0, 3.6, 3.2, 3.0, h2M, 'house_c')
    house(13.5, CUT - 5.0, 4.4, 2.6, 3.0, hM, 'house_d')
    house(-21.0, CUT - 11.0, 4.0, 2.8, 3.0, hM, 'house_e')
    # balloons
    cols = ['#e2574c', '#f2b33d', '#4f9bd9', '#7cc46a']
    V['balloons'] = []
    for i, (x, y, z) in enumerate([(-18, 15, -45), (9, 19, -70), (26, 13, -55), (-38, 21, -90)]):
        bm = toon(cols[i], name=f'balloon{i}')
        env = ball(1.6, bm, sy=1.15, seg=20)
        band = at(ball(1.62, toon('#fbf1dc', name=f'band{i}'), sy=0.25, seg=20), 0, 0.2, 0)
        basket = at(box(0.6, 0.45, 0.6, [toon(C['wood'], name='basket')]), 0, -2.6, 0)
        ropes = [at(cyl(0.02, 0.02, 1.0, toon('#6b4a32'), seg=4), dx, -1.95, 0) for dx in (-0.25, 0.25)]
        g = group(env, band, basket, *ropes, name=f'balloon{i}')
        g.location = (x, y, z)
        g['x0'] = x
        V['balloons'].append(g)
    return V


# ---------------------------------------------------------------- the city
def build_city():
    import backdrop as bd
    P = {}
    caveM = toon(C['cave'], tex=TEX('soil'), flat=True, name='cave')
    pillM = toon(C['pillar'], tex=TEX('soil'), flat=True, name='pillar')
    zR = CUT + 0.03
    levels = []
    for k, (x0, x1, h) in enumerate(ROOMS):
        mb = bd.MB(uv=lambda x, y, z: (x / 6, y / 6))
        y0 = FY(k)
        if k >= 2:
            a, b = conn(k - 1)
            _band(mb, a, b, 0.95, CUT + 0.025, caveM)
        if k >= 1:   # the vent to the air shaft
            _band(mb, (x1 - 0.4, y0 + h - 0.55), (SHX - SHW / 2 + 0.05, y0 + h - 0.55), 0.42, CUT + 0.025, caveM)
        _room(mb, x0, x1, y0, h, zR, caveM)
        for px in PILLARS.get(k, []):
            mb.face([(px - 0.36, y0 - 0.02, zR + 0.006), (px + 0.36, y0 - 0.02, zR + 0.006), (px + 0.36, y0 + h + 0.1, zR + 0.006), (px - 0.36, y0 + h + 0.1, zR + 0.006)], INK)
            mb.face([(px - 0.29, y0 - 0.02, zR + 0.008), (px + 0.29, y0 - 0.02, zR + 0.008), (px + 0.29, y0 + h + 0.1, zR + 0.008), (px - 0.29, y0 + h + 0.1, zR + 0.008)], pillM)
        for lx in ([-0.9] if k == 0 else [x0 + 1.3, (x0 + x1) / 2 + 0.4, x1 - 1.6]):
            if any(abs(lx - p) < 0.9 for p in PILLARS.get(k, [])):
                lx += 1.2
            _lamp(mb, lx, y0 + 1.55, zR + 0.01)
        o = mb.obj(f'level{k}')
        recenter(o, (x0 + x1) / 2, y0 + h / 2)
        levels.append(o)
    P['levels'] = levels
    # the stair from the cellar to level 1 (hidden while the 1963 wall stands)
    mb = bd.MB(uv=lambda x, y, z: (x / 6, y / 6))
    a, b = conn(0)
    _band(mb, a, b, 0.95, CUT + 0.025, caveM)
    P['conn0'] = mb.obj('conn0')
    # the hatch stair from the house into the cellar
    mb = bd.MB(uv=lambda x, y, z: (x / 6, y / 6))
    _band(mb, (-2.1, 0.8), (-0.9, FY(0) + 0.6), 0.95, CUT + 0.025, caveM, ymax=0.0)
    for i in range(5):
        y = -0.2 - i * 0.55
        x = lerp(-1.8, -1.0, i / 4)
        mb.stroke([(x - 0.35, y), (x + 0.35, y)], 0.06, CUT + 0.032, C['caveFloor'], steps=2)
    P['hatch'] = mb.obj('hatch')
    # the entry tunnel from the open ground to level 1
    mb = bd.MB(uv=lambda x, y, z: (x / 6, y / 6))
    _band(mb, (ENT0[0] - 1.2, ENT0[1] + 0.55), ENT1, ENTW, CUT + 0.025, caveM, ymax=0.0)
    P['entry'] = mb.obj('entry')
    mouth = at(disc(1.0, toon('#3a2a20', flat=True), sx=1.3, sy=0.55, seg=18), ENT0[0] - 0.4, 0.02, CUT - 0.7, rot=(-math.pi / 2, 0, 0))
    P['mouth'] = mouth
    # the air shaft: grows down from the surface (origin at its top)
    mb = bd.MB(uv=lambda x, y, z: (x / 6, y / 6))
    yb = FY(NL - 1) + 0.2
    _rect(mb, SHX - SHW / 2, yb, SHX + SHW / 2, 0.05, CUT + 0.026, caveM, ink=0.06)
    sh = mb.obj('shaft')
    recenter(sh, SHX, 0.05)
    P['shaft'] = sh
    rimM = toon(C['stone'], name='rim')
    P['rim'] = group(at(box(0.5, 0.55, 1.4, [rimM]), SHX - 0.85, 0.27, CUT - 0.7), at(box(0.5, 0.55, 1.4, [rimM]), SHX + 0.85, 0.27, CUT - 0.7), name='rim')
    # air chevrons: blue sinks on the left half, grey rises on the right half
    P['fresh'], P['stale'] = [], []
    for kind, col, sgn in (('fresh', C['blue'], -1), ('stale', C['grey'], 1)):
        for i in range(7):
            mb = bd.MB()
            mb.stroke([(-0.24, -0.16 * sgn), (0, 0.1 * sgn), (0.24, -0.16 * sgn)], 0.09, 0.0, col, steps=8)
            o = mb.obj(f'{kind}{i}')
            P[kind].append(o)
    pM = toon('#c9c3b9', name='puff')
    P['puffs'] = [no_shadow(ball(0.45, pM, seg=14)) for _ in range(4)]
    # haze: two sheets in front of everything (the cellar, and the rest of the city)
    P['hazeAM'] = toon(C['hazeAir'], flat=True, alpha=0.0, name='hazeA')
    P['hazeBM'] = toon(C['hazeAir'], flat=True, alpha=0.0, name='hazeB')
    P['hazeA'] = no_shadow(no_line(poly([(-2.2, FY(0) - 0.1, CUT + 1.2), (2.65, FY(0) - 0.1, CUT + 1.2), (2.65, FY(0) + 2.4, CUT + 1.2), (-2.2, FY(0) + 2.4, CUT + 1.2)], P['hazeAM'])))
    P['hazeB'] = no_shadow(no_line(poly([(-9.2, -29.6, CUT + 1.2), (SHX + 0.7, -29.6, CUT + 1.2), (SHX + 0.7, FY(0) - 0.15, CUT + 1.2), (-9.2, FY(0) - 0.15, CUT + 1.2)], P['hazeBM'])))
    # the well: a shaft from the bottom floor into the water layer
    mb = bd.MB(uv=lambda x, y, z: (x / 6, y / 6))
    _rect(mb, WELLX - 0.45, WATER_Y - 0.6, WELLX + 0.45, FY(7) + 0.1, CUT + 0.026, caveM, ink=0.06)
    _rect(mb, WELLX - 0.45, WATER_Y - 0.6, WELLX + 0.45, WATER_Y, CUT + 0.04, C['water'])
    mb.stroke([(WELLX - 0.4, WATER_Y), (WELLX + 0.4, WATER_Y)], 0.06, CUT + 0.043, '#e8f6ff', steps=2)
    P['wellShaft'] = mb.obj('well_shaft')
    return P


def jar(mat, s=1.0):
    return group(ball(0.3 * s, mat, sy=1.25, seg=16), at(cyl(0.12 * s, 0.15 * s, 0.25 * s, mat, seg=12), 0, 0.4 * s, 0), name='jar')


def build_props():
    """3D and decal props per level; each entry: (object, level)."""
    import backdrop as bd
    R = {}
    jarM = toon(C['jar'], name='jarClay')
    zP = CUT + 0.45
    # cellar jars
    R['cellar'] = group(at(jar(jarM), -1.5, FY(0) + 0.38, zP - 0.1), at(jar(jarM, 0.85), -1.0, FY(0) + 0.32, zP - 0.25), name='cellarJars')
    # kitchen (level 2): clay oven with a fire, a pot
    clayM = toon(C['clay'], name='oven')
    oven = dome(0.75, clayM, sy=1.1, seg=20)
    mouth = at(disc(0.28, toon('#3a2218', flat=True), sx=1.0, sy=1.1, seg=14), 0, 0.3, 0.72)
    fire = [at(cone(0.13, 0.4, toon(C['fire'], flat=True), seg=10), dx, 0.25, 0.78) for dx in (-0.08, 0.1)]
    R['fire'] = fire
    pot = at(cyl(0.3, 0.24, 0.45, toon('#6d6a66', name='pot'), seg=16), 1.3, 0.23, 0)
    R['kitchen'] = group(oven, mouth, *fire, pot, name='kitchen')
    R['kitchen'].location = (-1.6, FY(2), zP - 0.2)
    R['kjars'] = group(*[at(jar(jarM, s), x, FY(2) + 0.38 * s, zP - 0.2) for x, s in ((2.2, 1.0), (2.75, 0.9), (3.3, 1.05))], name='kitchenJars')
    # wine press (level 3): a carved basin of juice, a press stone, grapes
    mb = bd.MB()
    zD = CUT + 0.045
    _rect(mb, -3.7, FY(3) + 0.02, -1.5, FY(3) + 0.6, zD, C['stoneDark'], ink=0.05)
    _rect(mb, -3.55, FY(3) + 0.12, -1.65, FY(3) + 0.48, zD + 0.006, C['purple'])
    _rect(mb, -3.3, FY(3) + 1.25, -1.9, FY(3) + 1.65, zD, C['stone'], ink=0.05)
    mb.stroke([(-2.6, FY(3) + 1.65), (-2.6, FY(3) + 2.3)], 0.12, zD, C['wood'], steps=2)
    R['press'] = mb.obj('press')
    gM = toon(C['grape'], name='grape')
    rr = random.Random(2)
    R['grapes'] = group(*[at(ball(0.11, gM, seg=10), -3.2 + 1.3 * rr.random(), FY(3) + 0.62 + 0.18 * rr.random(), zP - 0.2) for _ in range(12)], name='grapes')
    # church (level 4): carved arches, columns, a cross, painted bits
    mb = bd.MB()
    y0 = FY(4)
    for i, xa in enumerate((-2.6, -0.4, 1.8, 4.0)):
        pts = [(xa - 0.75, y0 + 0.15)] + [(xa + 0.75 * math.cos(math.pi * (1 - j / 10)), y0 + 1.75 + 0.6 * math.sin(math.pi * j / 10)) for j in range(11)] + [(xa + 0.75, y0 + 0.15)]
        mb.face([(x, y, zD) for x, y in pts], C['arch'])
        mb.face([(xa - 0.42, y0 + 0.6, zD + 0.002), (xa + 0.42, y0 + 0.6, zD + 0.002), (xa + 0.42, y0 + 1.4, zD + 0.002), (xa - 0.42, y0 + 1.4, zD + 0.002)], ('#b5584c', '#4f7fb5', '#c9933c', '#5d8f5a')[i])
    for xc in (-1.5, 0.7, 2.9):
        _rect(mb, xc - 0.16, y0 + 0.15, xc + 0.16, y0 + 2.3, zD + 0.004, C['column'], ink=0.04)
    _rect(mb, 0.62, y0 + 1.75, 0.78, y0 + 2.45, zD + 0.006, '#5a3a24')
    _rect(mb, 0.45, y0 + 2.1, 0.95, y0 + 2.24, zD + 0.006, '#5a3a24')
    R['church'] = mb.obj('church')
    # bedrooms (level 5): sleeping niches with blankets
    mb = bd.MB()
    y0 = FY(5)
    for xb, col in ((-4.6, C['blanket']), (-0.8, '#4f7fb5'), (3.6, '#d9a441')):
        _rect(mb, xb - 0.95, y0 + 0.35, xb + 0.95, y0 + 1.15, zD, '#8e6240', ink=0.05)
        _rect(mb, xb - 0.85, y0 + 0.42, xb + 0.5, y0 + 0.75, zD + 0.005, col)
        mb.oval(xb + 0.62, y0 + 0.62, zD + 0.006, 0.22, 0.13, '#f1e6d0', seg=12)
    R['beds'] = mb.obj('beds')
    # store (level 6): jars and sacks
    sackM = toon(C['sack'], tex=TEX('straw'), name='sack')
    R['store'] = group(*[at(jar(jarM, s), x, FY(6) + 0.38 * s, zP - 0.25) for x, s in ((-2.0, 1.0), (-1.4, 0.9), (-0.8, 1.1))],
                       *[at(ball(0.32, sackM, sy=1.2, seg=14), x, FY(6) + 0.36, zP - 0.1) for x in (2.6, 3.2)], name='store')
    # the well head (level 7): rim stones, posts, a beam, the rope and the bucket
    wM = toon(C['wood'], name='wellWood')
    sM = toon(C['stone'], name='wellStone')
    y7 = FY(7)
    R['wellhead'] = group(at(box(0.45, 0.4, 0.8, [sM]), WELLX - 0.7, y7 + 0.2, zP - 0.1), at(box(0.45, 0.4, 0.8, [sM]), WELLX + 0.7, y7 + 0.2, zP - 0.1),
                          at(box(0.14, 1.75, 0.14, [wM]), WELLX - 0.75, y7 + 0.88, zP), at(box(0.14, 1.75, 0.14, [wM]), WELLX + 0.75, y7 + 0.88, zP),
                          at(box(1.8, 0.14, 0.14, [wM]), WELLX, y7 + 1.75, zP), name='wellhead')
    R['rope'] = cyl(0.025, 0.025, 1.0, toon('#d9bf8a', name='wellRope'), seg=6)
    R['bucket'] = group(cyl(0.22, 0.18, 0.32, wM, seg=14), at(cyl(0.2, 0.2, 0.02, toon(C['water'], flat=True), seg=14), 0, 0.15, 0), name='bucket')
    # the rolling stone door
    stM = toon(C['stone'], tex=TEX('soil'), name='doorStone')
    d = cyl(DOOR_R, DOOR_R, 0.42, stM, seg=36)
    d.rotation_euler = (math.pi / 2, 0, 0)
    hole = at(disc(0.2, toon('#3a2a20', flat=True), seg=14), 0, 0, 0.215)
    notch = at(disc(0.09, toon(C['stoneDark'], flat=True), seg=8), 0.7, 0.0, 0.214)
    R['door'] = group(d, hole, notch, name='door')
    # the 1963 wall and its chunks
    plM = toon(C['plaster'], tex=TEX('plaster'), name='wall63')
    R['wall'] = at(box(0.5, 2.15, 0.9, [plM]), 2.2, FY(0) + 1.08, CUT + 0.3)
    rr = random.Random(63)
    R['chunks'] = [box(0.28 + 0.12 * rr.random(), 0.22 + 0.1 * rr.random(), 0.3, [plM]) for _ in range(7)]
    # siege camp on the surface
    tM = toon('#7a5a8a', name='tent')
    R['camp'] = group(at(cone(1.6, 2.0, tM, seg=4), -13.6, 1.0, CUT - 3.4),
                      at(cone(0.35, 0.6, toon(C['fire'], flat=True), seg=10), -11.2, 0.3, CUT - 1.6),
                      at(cyl(0.45, 0.5, 0.12, toon('#6b6158'), seg=12), -11.2, 0.06, CUT - 1.6), name='camp')
    return R


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')
    import backdrop as bd

    # ------------------------------------------------------------ camera
    rig = CameraRig()
    key = rig.key
    HOOK = cam(0.4, -1.3, 8.0, 8)
    WIDE = cam(0.8, -12.6, 19.5, 4)
    key(0, 0.01, HOOK)
    key(T('raid') - 0.2, 1.2, cam(-4.5, -0.2, 13, 9))
    key(T('deep', 'keep') - 0.2, 1.0, cam(0.5, -2.8, 11, 7))
    key(T('deep', 'stables') - 0.6, 0.8, cam(0.5, FY(1) + 1.3, 11, 6))
    key(T('deep', 'kitchens') - 0.5, 0.8, cam(0.5, FY(2) + 1.3, 11, 6))
    key(T('deep', 'wine') - 0.5, 0.8, cam(0.0, FY(3) + 1.3, 11, 6))
    key(T('deep', 'church') - 0.5, 0.9, cam(0.8, FY(4) + 1.5, 11, 6))
    key(T('deep', 'until') - 0.1, 1.8, WIDE)
    key(T('air', 'people') - 0.4, 1.2, cam(0.5, -7.6, 12.5, 5))
    key(T('air', 'soon') - 0.3, 1.2, cam(0.8, -12.0, 16, 4))
    key(T('shaft') - 0.1, 1.0, cam(2.5, -12.6, 19.5, 4))
    key(T('shaft', 'fresh') - 0.4, 1.0, cam(5.6, -6.8, 11.5, 5))
    key(T('shaft', 'stale') - 0.2, 1.0, cam(6.2, -2.0, 11.5, 7))
    key(T('t_shaft') - 0.2, 1.0, cam(3.5, -9.0, 15, 5))
    key(T('follow') - 0.2, 1.2, cam(-11.5, -1.8, 12, 8))
    key(T('door', 'huge') - 0.4, 1.0, cam(-5.6, FY(1) + 1.1, 8.0, 5))
    key(T('door', 'only') - 0.3, 0.8, cam(-6.4, FY(1) + 1.2, 9.5, 5))
    key(T('water') - 0.2, 1.2, cam(-10.5, 0.6, 12, 9))
    key(T('water', 'need') - 0.3, 1.4, cam(-0.8, FY(7) - 1.4, 10, 5))
    key(T('well', 'where') - 0.3, 1.4, cam(-3.6, -12.8, 19.5, 4))
    key(T('t_well') - 0.3, 1.0, cam(-1.0, FY(7) - 1.2, 10, 5))
    key(T('payoff') - 0.3, 1.4, WIDE)
    key(T('payoff', 'nineteen') - 0.4, 1.4, cam(0.8, -1.3, 8.5, 7))
    key(T('payoff', 'found') - 0.3, 1.2, cam(2.8, -3.8, 9.5, 6))
    key(T('reframe') - 0.1, 1.6, WIDE)
    key(LOOP - 0.15, 0.8, HOOK)

    # ------------------------------------------------------------ build
    build_stage()
    sky_ = dict(sun=None, clouds=[])
    try:
        if os.environ.get('EP_BARE'):
            raise RuntimeError('bare mode')
        sky_ = build_far()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print('[ep005] far scenery not used:', repr(e))
    V = build_village()
    P = build_city()
    R = build_props()
    import figures
    saved = dict(figures.PAL)
    main = figures.make_man()
    figures.PAL.update(robe='#4a4458', trim='#2b2830', turban='#3b3644', turban2='#34303c', trouser='#2e2a33')
    raiders = [figures.make_man() for _ in range(2)]
    figures.PAL.update(saved)
    figures.PAL.update(robe='#5e86b8', trim='#3e5f8a', turban='#8a6a4a', turban2='#7a5c3e', trouser='#4a4a52')
    modern = figures.make_man()                       # the man of 1963
    figures.PAL.update(saved)
    robes = ['#d0605a', '#7fb069', '#e0a43c', '#9a6bb5', '#4fb0a5', '#d97a9e', '#c7894b', '#5b8fd6']
    crowd = []                                        # (man, level, x, facing, scale)
    spots = [(0, -0.4, 0.3, 1.0), (0, 0.6, -0.3, 0.7), (1, -2.4, 0.4, 1.0), (1, 5.8, -0.3, 1.0), (2, 0.6, 0.3, 1.0), (2, 4.4, -0.4, 1.0),
             (3, 0.2, 0.3, 1.0), (3, 4.8, -0.3, 1.0), (4, -0.9, 0.2, 1.0), (4, 2.6, -0.2, 0.75), (5, 1.4, 0.3, 1.0), (5, 5.4, -0.3, 1.0),
             (6, 1.9, 0.3, 1.0), (6, 3.8, -0.4, 0.75), (7, 1.7, 0.3, 1.0), (7, 4.6, -0.3, 1.0)]
    for i, (lv, x, f, s) in enumerate(spots):
        figures.PAL.update(robe=robes[i % len(robes)], turban=('#fdf8ec', '#f3d27a', '#e9e2f0')[i % 3])
        crowd.append((figures.make_man(), lv, x, f, s))
        figures.PAL.update(saved)
    goats = [figures.make_goat() for _ in range(3)]
    goat_spots = [(1, 0.6, 0.5), (1, 2.1, -0.6), (6, 5.4, -0.5)]
    zP = CUT + 0.45

    def place(m, x, y, z, face, s):
        m.root.location = (x, y, z)
        rot(m.root, 0, face, 0)
        scale(m.root, s)

    # ================================================================ per-frame update
    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = 1 - ramp(t, LOOP, 0.3, ease.in_)
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 50
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.4 + i * 0.15)
        for i, b in enumerate(V['balloons']):
            b.location[0] = b['x0'] + t * (0.25 + 0.08 * i)
            b.location[1] = 15 + 4 * (i % 3) + 0.4 * math.sin(t * 0.7 + i)

        forgot0, knock = T('payoff', 'forgotten') - 0.1, T('payoff', 'knocked') + 0.1
        relive = T('reframe', 'whole') - 0.2
        dark = forgot0 < t < relive

        # ---------- levels pop in, one under the other
        lv_t = [0.0, T('deep', 'floor') - 0.1, T('deep', 'under') - 0.05, T('deep', 'with') - 0.1, T('deep', 'kitchens') + 0.15,
                T('deep', 'even') - 0.1, T('deep', 'until') - 0.05, T('deep', 'goes') - 0.05]
        lvk = []
        for k, o in enumerate(P['levels']):
            kk = 1.0 if k == 0 else pop(t, lv_t[k], 0.3) * live
            lvk.append(kk)
            scale(o, kk if kk > 0.002 else 0)
        c0 = lvk[1] > 0.5 and not (forgot0 < t < knock)
        show(P['conn0'], c0)
        show(P['entry'], lvk[1] > 0.5)
        show(P['mouth'], lvk[1] > 0.5)
        deepest = max([k for k in range(NL) if lvk[k] > 0.5] or [0])

        # ---------- the air shaft
        cut0, cut1 = T('shaft', 'cut') - 0.1, T('shaft', 'bottom') + 0.2
        sk = clamp01((t - cut0) / (cut1 - cut0)) * live if t >= cut0 else 0.0
        if sk > 0.002:
            scale(P['shaft'], 1, sk, 1)
        else:
            scale(P['shaft'], 0)
        show(P['rim'], sk > 0.99)
        fresh_on = T('shaft', 'fresh') - 0.3 < t < T('follow') - 0.2
        stale_on = T('shaft', 'stale') - 0.3 < t < T('follow') - 0.2
        L = -FY(NL - 1)
        for i, o in enumerate(P['fresh']):
            ph = (t * 0.45 + i / 7) % 1
            o.location = (SHX - 0.24, -0.4 - ph * (L - 0.8), CUT + 0.06)
            show(o, fresh_on)
        for i, o in enumerate(P['stale']):
            ph = (t * 0.45 + i / 7) % 1
            o.location = (SHX + 0.24, -L + 0.6 + ph * (L - 0.8), CUT + 0.06)
            show(o, stale_on)
        for i, o in enumerate(P['puffs']):
            ph = (t * 0.5 + i / 4) % 1
            o.location = (SHX + 0.2 + 0.6 * math.sin(i * 2 + ph * 3), 0.6 + ph * 4.0, CUT - 0.7)
            k = math.sin(math.pi * ph) * (1 if stale_on else 0)
            scale(o, 0.5 + 0.8 * ph if k > 0.05 else 0)

        # ---------- haze: stale air, then the dark of the forgotten centuries
        air = win(t, T('air', 'soon') - 0.2, T('shaft', 'fresh') + 0.6, 0.8, 1.6) * 0.5
        if dark:
            lift = ramp(t, T('payoff', 'tunnel') - 0.3, 1.4)
            dk = ramp(t, forgot0, 0.8) * (1 - 0.55 * lift) * 0.72
            set_color(P['hazeBM'], C['hazeDark'])
            set_alpha(P['hazeBM'], dk)
            show(P['hazeB'], dk > 0.004)
            set_alpha(P['hazeAM'], 0.0)
            show(P['hazeA'], False)
        else:
            rel = 1 - ramp(t, relive, 0.8) if t > relive else 0.0
            set_color(P['hazeBM'], C['hazeDark'] if rel > 0 else C['hazeAir'])
            hb = max(air, rel * 0.4)
            set_alpha(P['hazeBM'], hb)
            show(P['hazeB'], hb > 0.004)
            set_alpha(P['hazeAM'], air)
            show(P['hazeA'], air > 0.004)

        # ---------- props
        def prop(o, t0, lv=None):
            k = pop(t, t0, 0.3) * live
            if dark:
                k *= 1 - ramp(t, forgot0, 0.6)
            if lv is not None and lvk[lv] < 0.5:
                k = 0.0
            scale(o, k if k > 0.002 else 0)
            return k
        prop(R['cellar'], -1)
        kit_k = prop(R['kitchen'], T('deep', 'kitchens') - 0.15, 2)
        prop(R['kjars'], T('deep', 'kitchens') + 0.05, 2)
        for i, f in enumerate(R['fire']):
            if kit_k > 0.01:
                f.scale = (1, 0.8 + 0.3 * math.sin(t * 17 + i * 2), 1)
        show(R['press'], lvk[3] > 0.5 and t > T('deep', 'wine') - 0.15 and not dark)
        prop(R['grapes'], T('deep', 'presses') - 0.2, 3)
        show(R['church'], lvk[4] > 0.5 and t > T('deep', 'church') - 0.2 and not dark)
        show(R['beds'], lvk[5] > 0.5 and not dark)
        prop(R['store'], T('deep', 'until'), 6)
        well_k = prop(R['wellhead'], T('well', 'dig') - 0.3, 7)
        show(P['wellShaft'], T('well', 'dig') - 0.3 < t < LOOP + 0.3)
        # the bucket goes down to the water and back
        wk = well_k > 0.5 and t < forgot0
        if wk:
            ph = ((t - T('well', 'dig')) / 3.4) % 1
            depth = (1 - math.cos(2 * math.pi * ph)) / 2
            by = lerp(FY(7) + 0.9, WATER_Y + 0.1, depth)
            R['bucket'].location = (WELLX, by, zP)
            show(R['bucket'], True)
            aim(R['rope'], (WELLX, FY(7) + 1.75, zP), (WELLX, by + 0.16, zP))
            show(R['rope'], True)
        else:
            show(R['bucket'], False)
            show(R['rope'], False)
        # the camp of the besiegers
        ck = pop_win(t, T('water') - 0.3, T('t_well') + 0.6, 0.3)
        scale(R['camp'], ck if ck > 0.002 else 0)

        # ---------- the stone door
        dk_ = pop(t, T('door', 'carve') - 0.2, 0.3) * live
        roll = ramp(t, T('door', 'roll') - 0.1, 1.2, ease.inOut)
        dx = lerp(DOOR_HOME, DOOR_SHUT, roll)
        d = R['door']
        d.location = (dx, FY(1) + DOOR_R, CUT + 0.62)
        rot(d, 0, 0, -(dx - DOOR_HOME) / DOOR_R)
        scale(d, dk_ if dk_ > 0.002 else 0)

        # ---------- the 1963 wall
        wall_on = forgot0 < t < knock
        show(R['wall'], wall_on)
        for i, c in enumerate(R['chunks']):
            if knock - 0.05 < t < knock + 1.6:
                u = t - knock + 0.05
                vx, vy = 1.2 + 0.4 * i, 1.0 + 0.5 * (i % 3)
                y = FY(0) + 0.3 + 0.28 * i + vy * u - 4.9 * u * u
                c.location = (2.2 + vx * u, max(FY(0) + 0.12, y), CUT + 0.4)
                rot(c, u * (3 + i), u * 2, u * (2 + i))
                show(c, True)
            else:
                show(c, False)

        # ---------- the main man: digger, family man, shaft digger, door keeper, well keeper
        m = main
        vis = True
        if t < T('deep', 'keep') - 0.2 or t > LOOP:
            place(m, 1.55, FY(0), zP, math.pi / 2 if t < T('hook', 'hiding') - 0.2 or t > LOOP else 0.25, 0.92)
            m.pose('dig' if (t < T('hook', 'hiding') - 0.2 or t > LOOP) else 'idle', t)
        elif t < T('air') - 0.2:
            k = max(1, deepest)
            place(m, ROOMS[k][1] - 0.9, FY(k), zP, math.pi / 2, 0.92)
            m.pose('dig', t)
        elif t < T('shaft', 'cut') - 0.2:
            place(m, -4.6, FY(3), zP, 0.3, 0.92)
            m.pose('idle', t)
        elif t < cut1 + 0.3:
            y = -sk * (L - 0.2) if sk > 0 else 0
            place(m, SHX, y, zP, 0.0, 0.62)
            m.pose('dig', t)
        elif T('door', 'carve') - 0.3 < t < T('water', 'need') - 0.4:
            place(m, dx + DOOR_R + 0.35, FY(1), zP, -math.pi / 2, 0.92)
            m.pose('idle', t)
        elif T('water', 'need') - 0.4 <= t < forgot0 + 0.6:
            k = 1 - ramp(t, forgot0, 0.6) if t > forgot0 else 1.0
            place(m, WELLX + 1.25, FY(7), zP, -math.pi / 2, 0.92 * k)
            m.pose('idle', t)
            vis = k > 0.002
        else:
            vis = False
        if not vis:
            scale(m.root, 0)

        # ---------- the raiders
        for j, rd in enumerate(raiders):
            r0 = T('raid', 'raiders') - 0.3
            if r0 < t < T('deep', 'floor'):
                x = min(-3.4 - 1.3 * j, -16 + 3.0 * (t - r0) - 1.3 * j)
                k = 1 - ramp(t, T('deep') + 0.2, 0.5, ease.in_)
                place(rd, x, 0.0, CUT - 0.9 - 0.6 * j, math.pi / 2, k if k > 0.002 else 0)
                rd.pose('walk' if x < -3.4 - 1.3 * j - 0.05 else 'idle', t + j * 0.3)
            elif T('follow') - 0.4 < t < T('water') - 0.2:
                f0 = T('follow', 'raiders') - 0.3
                s = 1.6 * (t - f0) - 1.5 * j                 # distance walked
                if s < 3.4:                                   # on the open ground
                    x = ENT0[0] - 3.4 + s
                    place(rd, x, 0.0, CUT - 0.6, math.pi / 2, pop(t, T('follow') - 0.4, 0.3))
                else:                                         # down the tunnel
                    L_ = math.hypot(ENT1[0] - ENT0[0], ENT1[1] - ENT0[1])
                    u = min((s - 3.4) / L_, (DOOR_SHUT - DOOR_R - 0.55 - 1.3 * j - ENT0[0]) / (ENT1[0] - ENT0[0]) if roll > 0.5 else 1.0)
                    u = max(0.0, min(u, (DOOR_SHUT - DOOR_R - 0.55 - 1.3 * j - ENT0[0]) / (ENT1[0] - ENT0[0])))
                    x = lerp(ENT0[0], ENT1[0], u)
                    y = lerp(ENT0[1], ENT1[1], u) - 0.72
                    place(rd, x, y, CUT + 0.45, math.pi / 2, 0.85)
                moving = s < 3.4 + 0.1 or (x < DOOR_SHUT - DOOR_R - 0.6 - 1.3 * j)
                rd.pose('walk' if moving else 'idle', t + j * 0.3)
            elif T('water') - 0.2 <= t < T('payoff') + 0.2:
                k = pop(t, T('water') - 0.2, 0.3) * (1 - ramp(t, T('payoff') - 0.2, 0.4, ease.in_))
                place(rd, -11.8 + 2.1 * j, 0.0, CUT - 1.0 - 0.7 * j, -0.4 + 0.9 * j, k if k > 0.002 else 0)
                rd.pose('idle', t + j * 0.6)
            else:
                scale(rd.root, 0)

        # ---------- the man of 1963
        a0 = T('payoff', 'nineteen') - 0.3
        if a0 < t < LOOP - 0.1:
            k = pop(t, a0, 0.3)
            place(modern, 1.15, FY(0), zP, math.pi / 2 if t < T('payoff', 'tunnel') else 0.3, 0.92 * k)
            if T('payoff', 'when') - 0.3 < t < knock + 0.2:
                modern.pose('dig', t)
            elif knock + 0.2 <= t < T('reframe'):
                modern.pose('cheer', t)
            else:
                modern.pose('idle', t)
        else:
            scale(modern.root, 0)

        # ---------- the crowd and the goats
        for i, (mm, lv, x, f, s) in enumerate(crowd):
            if lv == 0:
                k = pop(t, T('hook', 'hiding') - 0.2 + 0.12 * i, 0.3)
            else:
                k = pop(t, T('air', 'thousands') - 0.3 + 0.08 * i, 0.3)
            if dark:
                k *= 1 - ramp(t, forgot0 + 0.03 * i, 0.5)
            if t > relive:
                k = pop(t, relive + 0.05 * i, 0.3)
            k *= live
            if lvk[lv] < 0.5:
                k = 0
            if lv == 1 and T('door', 'carve') - 0.3 < t < T('water', 'need') and x < 0:
                k = 0            # keep the door scene clear
            if k > 0.002:
                place(mm, x, FY(lv), zP, f, s * k)
                mm.pose('idle', t + i * 0.37)
            else:
                scale(mm.root, 0)
        for j, (g, (lv, x, f)) in enumerate(zip(goats, goat_spots)):
            t0 = T('deep', 'stables') - 0.2 + 0.15 * j if lv == 1 else T('air', 'animals') - 0.2
            k = pop(t, t0, 0.3)
            if dark:
                k *= 1 - ramp(t, forgot0, 0.5)
            if t > relive:
                k = pop(t, relive + 0.1 * j, 0.3)
            k *= live
            if lvk[lv] < 0.5:
                k = 0
            if k > 0.002:
                g.root.location = (x, FY(lv), zP - 0.1)
                rot(g.root, 0, f, 0)
                scale(g.root, 0.85 * k)
                g.pose(t + j * 0.3, 0.0)
            else:
                scale(g.root, 0)

    return update, rig
