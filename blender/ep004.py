# Episode 004 — The Pyramid's Secret Tricks. Blender build.
# The Great Pyramid sliced through its passages (north on the left): stacked courses, a block on a sledge pulled
# over wet sand, a straight ramp that outgrows the pyramid, the spiral ramp hidden inside, the granite plugs that
# seal the ascending passage, and the polished white casing. Pure function of time, keyed with T(line, word).
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
# Depth order on the cut face: plugs/props +0.06 .. passages +0.045 .. courses +0.03 .. casing band +0.02 .. ground 0.01.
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
from ep002 import rot  # noqa: E402

INK = '#241a13'
C = dict(
    sand='#f3d79b', sandCut='#e2bd78', wetSand='#b98f55', rock='#d8c39c', rockDeep='#c7ae84', line='#8a6a44',
    block='#e0c08a', blockCut='#d4ad72', joint='#a8834f', casing='#fbf7ee', casingCut='#f4eedf', gold='#f2c230',
    granite='#c48f86', graniteDark='#8f5f59', passage='#3a2a20', chamber='#4a372a', sledge='#a56d3e', rope='#d9bf8a',
    water='#6cc0ea', jar='#c9693f', ramp='#c9a46e', ghost='#ff9a3c', sarco='#9a8c7c',
)

B, H = 11.0, 14.0            # pyramid half base and height (courses of 1.0)
NC = 14
SINK = 0.3                   # the bottom course goes this far into the sand
BC, HC = B * (1 + 1 / H), H + 1.0   # the casing envelope (touches every step's outer top corner)
SLX, SLZ = 28.0, CUT - 2.5   # where the sledge starts (it is pulled toward -x)


def hw(y):
    """Half-width of the stepped core's outer envelope at height y."""
    return BC * (1 - y / HC)


def course_w(i):
    return B * (1 - i / H)


# passages (scaled from the Great Pyramid, passages drawn wider than true so they read)
ENT = (-hw(1.7) + 0.35, 1.7)
DESC_END = (-0.6, -3.0)
ASC0 = (-6.2, 0.15)
ASC1 = (-2.9, 1.95)
GAL1 = (-0.7, 4.35)
KC = (-0.7, 4.35, 1.6, 5.15)  # King's Chamber x0, y0, x1, y1
QC = (-0.5, 2.0, 0.6, 2.7)    # Queen's Chamber
PW = 0.34                     # passage width
PLUG_HOME = [0.0, 0.33, 0.66]   # along the ascending passage from its bottom (fraction of length), after sliding
PLUG_LEN = 0.95


def _rect(mb, x0, y0, x1, y1, z, col, ink=0.0):
    if ink:
        mb.face([(x0 - ink, y0 - ink, z), (x1 + ink, y0 - ink, z), (x1 + ink, y1 + ink, z), (x0 - ink, y1 + ink, z)], INK)
        z += 0.003
    mb.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], col)


def _band(mb, a, b, w, z, col, ink=0.05):
    """A straight passage of width w from a to b (2D)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L
    for ww, c, zz in ((w / 2 + ink, INK, z), (w / 2, col, z + 0.003)):
        mb.face([(a[0] + nx * ww, a[1] + ny * ww, zz), (b[0] + nx * ww, b[1] + ny * ww, zz),
                 (b[0] - nx * ww, b[1] - ny * ww, zz), (a[0] - nx * ww, a[1] - ny * ww, zz)], c)


# ---------------------------------------------------------------- stage
def build_stage():
    import backdrop as bd
    out = {}
    sandM = toon(C['sand'], tex=TEX('sand'), name='sand')
    xs = breaks((-400, -80, 10), (-80, 120, 1.0), (120, 400, 10))
    zs = breaks((-24, CUT, 1.0))
    out['ground'] = sheet(xs, zs, lambda x, z: (x, 0.0, z), sandM, uv=lambda x, z: (x / 9, z / 9))
    # beyond z=-22 a no-line sheet a touch higher hides the near sheet's far border (no ink line across the hills)
    out['far'] = sheet(xs, breaks((-300, -22, 6.0)), lambda x, z: (x, 0.05, z), sandM, uv=lambda x, z: (x / 9, z / 9), line=False)
    YB = -90.0
    faceM = toon(C['rock'], tex=TEX('soil'), flat=True, name='rockFace')
    out['face'] = sheet(xs, breaks((0, 1, 0.05)), lambda x, v: (x, YB * (1 - v), CUT), faceM, uv=lambda x, v: (x / 8, YB * (1 - v) / 8))
    before = set(bpy.data.objects)
    mb = bd.MB(uv=lambda x, y, z: (x / 8, y / 8))
    sandCutM = toon(C['sandCut'], tex=TEX('sand'), flat=True, name='sandCut')
    deepM = toon(C['rockDeep'], tex=TEX('soil'), flat=True, name='rockDeep')
    top = lambda x: -1.4 + 0.25 * math.sin(x * 0.31) + 0.15 * math.sin(x * 0.77 + 1)
    low = lambda x: -9.0 + 0.4 * math.sin(x * 0.17 + 2)
    xf = breaks((-200, 200, 0.5))
    for a, b in zip(xf, xf[1:]):
        mb.face([(a, top(a), CUT + 0.01), (b, top(b), CUT + 0.01), (b, 0, CUT + 0.01), (a, 0, CUT + 0.01)], sandCutM)
        mb.face([(a, YB, CUT + 0.01), (b, YB, CUT + 0.01), (b, low(b), CUT + 0.01), (a, low(a), CUT + 0.01)], deepM)
    mb.obj('layers')
    mb = bd.MB()
    for f in (top, low):
        pts = [(x, f(x)) for x in xf]
        for i in range(0, len(pts) - 1, 40):
            mb.stroke(pts[i:i + 41], 0.07, CUT + 0.02, C['line'], steps=160, round_ends=False)
    # bedding lines in the limestone
    for k, y0 in enumerate((-3.2, -5.0, -6.9)):
        x = -200.0
        r = random.Random(k)
        while x < 200:
            L = 2 + 5 * r.random()
            mb.stroke([(x, y0 + 0.2 * math.sin(x * 0.2 + k)), (x + L, y0 + 0.2 * math.sin((x + L) * 0.2 + k))], 0.05, CUT + 0.02, '#b59a6e', steps=6)
            x += L + 1.5 + 3 * r.random()
    mb.obj('layer_lines')
    r = random.Random(6)
    mb = bd.MB()
    for i in range(420):
        x, y = -110 + 230 * r.random(), -30 + 29.4 * r.random()
        if abs(x) < 12 and y > -4:
            continue
        rad = 0.14 + 0.22 * r.random()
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
    d1, d2 = bd.waves(31, 70), bd.waves(32, 50)
    hang(bd.curtain('dunes_far', xs, lambda x: 4.0 + 3.0 * d1(x), -260, toon('#f0cf94', flat=True), toon('#b48a55', flat=True), 0.3))
    hang(bd.curtain('dunes_near', xs, lambda x: 1.2 + 1.6 * d2(x), -170, toon('#f5d9a2', flat=True), toon('#b48a55', flat=True), 0.25))
    # a green strip of palms along the Nile, far right
    mb = bd.MB()
    r = random.Random(3)
    for i in range(70):
        x = 60 + 340 * r.random()
        y = 1.2 + 1.6 * d2(x)
        s = 2.0 + 2.0 * r.random()
        mb.oval(x, y + s * 0.5, -169.5, s * 0.9, s * 0.55, '#6fae5a', seg=14, wob=0.12, seed=i)
    hang(mb.obj('palms_far'))
    sky = dict(sun=bd._sun(), clouds=bd._clouds()[:3])
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky


def smooth_pyramid(b, h, mat, x, z, name):
    """A cased pyramid (4 triangles) for the far ones."""
    pts = [(x - b, 0, z - b), (x + b, 0, z - b), (x + b, 0, z + b), (x - b, 0, z + b)]
    ap = (x, h, z)
    faces = [poly([pts[i], pts[(i + 1) % 4], ap], mat) for i in range(4)]
    return group(*faces, name=name)


# ---------------------------------------------------------------- the pyramid
def build_pyramid():
    import backdrop as bd
    P = {}
    blockM = toon(C['block'], tex=TEX('bricks'), name='blocks')
    cutM = toon(C['blockCut'], tex=TEX('bricks'), flat=True, name='blockCut')
    courses = []
    for i in range(NC):
        w = course_w(i)
        y0 = -SINK if i == 0 else float(i)
        y1 = i + 1.0
        hgt = y1 - y0
        bx = box(2 * w, hgt, w, [blockM])
        bx.location = (0, 0, -w / 2 - 0.004)
        # section strip of this course with block joints
        mb = bd.MB(uv=lambda x, y, z: (x / 1.6, y / 1.0))
        mb.face([(-w - 0.05, -hgt / 2 - 0.05, 0.03), (w + 0.05, -hgt / 2 - 0.05, 0.03), (w + 0.05, hgt / 2 + 0.05, 0.03), (-w - 0.05, hgt / 2 + 0.05, 0.03)], INK)
        mb.face([(-w, -hgt / 2, 0.033), (w, -hgt / 2, 0.033), (w, hgt / 2, 0.033), (-w, hgt / 2, 0.033)], cutM)
        r = random.Random(i)
        x = -w + 0.6 + 1.2 * r.random()
        while x < w - 0.3:
            _rect(mb, x - 0.025, -hgt / 2 + 0.02, x + 0.025, hgt / 2 - 0.02, 0.036, C['joint'])
            x += 1.3 + 0.9 * r.random()
        sec = mb.obj(f'course_sec{i}')
        g = group(bx, sec, name=f'course{i}')
        g.location = (0, (y0 + y1) / 2, CUT)
        g['i'] = i
        courses.append(g)
    P['courses'] = courses
    # passages and chambers (decals)
    mb = bd.MB()
    pas = C['passage']
    _band(mb, ENT, DESC_END, PW, CUT + 0.045, pas)
    _rect(mb, DESC_END[0] - 0.4, DESC_END[1] - 0.6, DESC_END[0] + 1.4, DESC_END[1] + 0.35, CUT + 0.045, C['chamber'], ink=0.05)
    _band(mb, ASC0, ASC1, PW, CUT + 0.046, pas)
    _band(mb, ASC1, GAL1, PW * 2.4, CUT + 0.047, pas)          # the Grand Gallery
    _band(mb, (ASC1[0] + 0.1, ASC1[1] - 0.05), (QC[0], QC[1] + 0.15), PW * 0.9, CUT + 0.047, pas)
    _rect(mb, QC[0], QC[1], QC[2], QC[3], CUT + 0.048, C['chamber'], ink=0.05)
    _rect(mb, KC[0], KC[1], KC[2], KC[3], CUT + 0.048, C['chamber'], ink=0.05)
    # granite beams above the King's Chamber
    for k in range(4):
        _rect(mb, KC[0] - 0.1, KC[3] + 0.08 + k * 0.32, KC[2] + 0.1, KC[3] + 0.26 + k * 0.32, CUT + 0.048, C['granite'], ink=0.03)
    # sarcophagus and gold
    _rect(mb, KC[2] - 1.0, KC[1], KC[2] - 0.15, KC[1] + 0.35, CUT + 0.052, C['sarco'], ink=0.03)
    r = random.Random(8)
    for k in range(14):
        x = KC[0] + 0.12 + 0.75 * r.random()
        y = KC[1] + 0.05 + 0.22 * r.random() * (1 - abs(x - KC[0] - 0.5))
        mb.oval(x, y, CUT + 0.054 + k * 0.0003, 0.07, 0.05, C['gold'], seg=10)
    P['passages'] = mb.obj('passages')
    # the granite plugs (slide down the ascending passage)
    plugM = toon(C['granite'], tex=TEX('bricks'), flat=True, name='graniteSec')
    ang = math.atan2(ASC1[1] - ASC0[1], ASC1[0] - ASC0[0])
    plugs = []
    for k in range(3):
        mb = bd.MB()
        L, Wd = PLUG_LEN, PW * 0.98
        mb.face([(-L / 2 - 0.04, -Wd / 2 - 0.04, 0), (L / 2 + 0.04, -Wd / 2 - 0.04, 0), (L / 2 + 0.04, Wd / 2 + 0.04, 0), (-L / 2 - 0.04, Wd / 2 + 0.04, 0)], INK)
        mb.face([(-L / 2, -Wd / 2, 0.003), (L / 2, -Wd / 2, 0.003), (L / 2, Wd / 2, 0.003), (-L / 2, Wd / 2, 0.003)], C['granite'])
        mb.face([(-L / 2 + 0.08, -Wd / 2 + 0.06, 0.005), (L / 2 - 0.08, -Wd / 2 + 0.06, 0.005), (L / 2 - 0.08, -Wd / 2 + 0.11, 0.005), (-L / 2 + 0.08, -Wd / 2 + 0.11, 0.005)], C['graniteDark'])
        o = mb.obj(f'plug{k}')
        o.rotation_euler = (0, 0, ang)
        plugs.append(o)
    P['plugs'] = plugs
    P['ang'] = ang
    # the casing: three 3D faces of the back half, a gold cap, and the white band in section
    casM = toon(C['casing'], name='casing')
    zb = CUT - BC
    cas = [poly([(-BC - 0.06, -0.05, zb - 0.06), (BC + 0.06, -0.05, zb - 0.06), (0, HC + 0.06, CUT)], casM),
           poly([(BC + 0.06, -0.05, CUT - 0.003), (BC + 0.06, -0.05, zb - 0.06), (0, HC + 0.06, CUT - 0.003)], casM),
           poly([(-BC - 0.06, -0.05, zb - 0.06), (-BC - 0.06, -0.05, CUT - 0.003), (0, HC + 0.06, CUT - 0.003)], casM)]
    mb = bd.MB()
    mb.face([(-BC - 0.12, -0.02, CUT + 0.02), (BC + 0.12, -0.02, CUT + 0.02), (0, HC + 0.12, CUT + 0.02)], INK)
    mb.face([(-BC - 0.06, 0.0, CUT + 0.023), (BC + 0.06, 0.0, CUT + 0.023), (0, HC + 0.06, CUT + 0.023)], C['casingCut'])
    cas.append(mb.obj('casing_sec'))
    goldM = toon(C['gold'], name='capGold')
    hc = 1.5
    bc = BC * hc / HC
    cap = [poly([(-bc - 0.08, HC - hc, CUT - bc - 0.08), (bc + 0.08, HC - hc, CUT - bc - 0.08), (0, HC + 0.12, CUT)], goldM),
           poly([(bc + 0.08, HC - hc, CUT - 0.002), (bc + 0.08, HC - hc, CUT - bc - 0.08), (0, HC + 0.12, CUT - 0.002)], goldM),
           poly([(-bc - 0.08, HC - hc, CUT - bc - 0.08), (-bc - 0.08, HC - hc, CUT - 0.002), (0, HC + 0.12, CUT - 0.002)], goldM)]
    mb = bd.MB()
    mb.face([(-bc - 0.1, HC - hc, CUT + 0.03), (bc + 0.1, HC - hc, CUT + 0.03), (0, HC + 0.14, CUT + 0.03)], C['gold'])
    cap.append(mb.obj('cap_sec'))
    P['casing'] = group(*cas, *cap, name='casing')
    # the ramp hidden inside: a switchback corridor in the section, zig-zagging up from corner to corner
    zz = zigzag()
    P['zig'] = zz
    mb = bd.MB()
    for a, b in zip(zz, zz[1:]):
        _band(mb, a, b, 0.62, CUT + 0.04, '#f0a25a', ink=0.06)
    for p_ in zz[1:-1]:
        mb.oval(p_[0], p_[1], CUT + 0.0425, 0.36, 0.36, '#f0a25a', seg=16)
    P['spiral'] = mb.obj('inner_ramp')
    P['rampBlock'] = box(0.55, 0.4, 0.3, [blockM])
    return P


def zigzag():
    """Corner points of the inner ramp: legs rise 2.1 each, alternating sides, 1.1 inside the stepped outline."""
    pts = []
    y, side = 0.5, 1
    while y < 12.0:
        pts.append((side * (course_w(int(y)) - 1.3), y))
        y += 2.1
        side = -side
    return pts


def build_straight_ramp():
    rM = toon(C['ramp'], tex=TEX('bricks'), name='rampBricks')
    # a unit wedge: vertical side at x=0 (height 1), sloping down to (1, 0); depth 3 behind the cut
    z0, z1 = CUT - 5.5, CUT - 2.0
    v = [(0, -0.3, z0), (1, -0.3, z0), (0, 1, z0), (0, -0.3, z1), (1, -0.3, z1), (0, 1, z1)]
    faces = [poly([v[0], v[1], v[2]], rM), poly([v[3], v[5], v[4]], rM), poly([v[1], v[4], v[5], v[2]], rM), poly([v[0], v[2], v[5], v[3]], rM)]
    w = kit.join(*faces, name='straight_ramp')
    return group(w, name='straightRamp')


# ---------------------------------------------------------------- the sledge
def build_sledge():
    import backdrop as bd
    S = {}
    wM = toon(C['sledge'], name='sledgeWood')
    parts = []
    for dz in (-0.65, 0.65):
        parts.append(at(box(3.4, 0.22, 0.24, [wM]), 0.1, 0.11, dz))
        parts.append(tube([(-1.6, 0.11, dz), (-1.95, 0.3, dz), (-2.0, 0.55, dz)], 0.12, wM, steps=8, seg=8))
    for dx in (-1.2, -0.4, 0.4, 1.2):
        parts.append(at(box(0.18, 0.14, 1.6, [wM]), dx, 0.29, 0))
    blk = at(box(2.4, 1.7, 1.5, [toon(C['block'], tex=TEX('bricks'), name='bigBlock')]), 0.1, 0.36 + 0.85, 0)
    parts.append(blk)
    for dx in (-0.7, 0.9):
        parts.append(tube([(dx, 0.36, 0.78), (dx, 2.08, 0.78), (dx, 2.08, -0.78), (dx, 0.36, -0.78)], 0.045, toon(C['rope'], name='lash'), steps=4, seg=6))
    S['sledge'] = group(*parts, name='sledge')
    # sand heaped in front of the nose when it digs in
    S['heap'] = ball(1.0, toon(C['sand'], tex=TEX('sand'), name='heapSand'), sx=0.8, sy=0.45, sz=1.3, seg=20)
    # the wet strip and the water stream
    wetM = toon(C['wetSand'], tex=TEX('sand'), flat=True, name='wetSand')
    S['wet'] = poly([(-1, 0.012, -1.1), (0, 0.012, -1.1), (0, 0.012, 1.1), (-1, 0.012, 1.1)], wetM, line=False)
    S['wetG'] = group(S['wet'], name='wetG')
    S['jar'] = group(at(ball(0.32, toon(C['jar'], name='jar'), sy=1.15, seg=18), 0, 0, 0),
                     at(cyl(0.13, 0.16, 0.25, toon(C['jar'], name='jar2'), seg=12), 0.24, 0.3, 0, rot=(0, 0, -0.9)), name='jarG')
    S['stream'] = no_shadow(cyl(0.06, 0.09, 1.0, toon(C['water'], flat=True, name='stream'), seg=10))
    S['drops'] = [no_shadow(no_line(ball(0.07, toon(C['water'], flat=True, name='splash'), seg=8))) for _ in range(6)]
    # one rope per puller (a unit cylinder, stretched and turned each frame)
    S['ropes'] = [cyl(0.035, 0.035, 1.0, toon(C['rope'], name='pullRope'), seg=6) for _ in range(6)]
    return S


def aim(o, a, b):
    a, b = Vector(a), Vector(b)
    d = b - a
    L = max(d.length, 1e-3)
    o.location = (a + b) / 2
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 1, 0)).rotation_difference(d.normalized())
    o.scale = (1, L, 1)


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')
    import backdrop as bd

    # ------------------------------------------------------------ camera
    rig = CameraRig()
    key = rig.key
    HOOK = cam(0.0, 6.5, 34, 14)
    SLEDGE = cam(24.0, 1.4, 10.5, 10)
    key(0, 0.01, HOOK)
    key(T('heavy') - 0.1, 1.3, SLEDGE)
    key(T('wet', 'slides') - 0.2, 2.0, cam(21.0, 1.4, 11.0, 10))
    key(T('t_wet') - 0.3, 1.2, cam(12.0, 4.5, 30, 12))
    key(T('high') - 0.1, 1.2, cam(18.0, 5.0, 44, 10))
    key(T('high', 'soon') - 0.4, 1.6, cam(34.0, 6.0, 92, 8))
    key(T('ramp') - 0.1, 1.6, cam(0.0, 6.0, 30, 14))
    key(T('rob') - 0.2, 1.3, cam(-6.0, 2.6, 18, 8))
    key(T('plug') - 0.1, 1.3, cam(-3.0, 2.3, 9.5, 6))
    key(T('t_plug') - 0.3, 1.0, cam(-3.2, 2.4, 11, 6))
    key(T('see') - 0.1, 1.6, cam(-10.0, 10.0, 96, 5))
    key(T('shine') - 0.2, 1.6, cam(0.0, 6.0, 34, 24, 0.22))
    key(T('payoff') - 0.3, 1.6, cam(-13.0, 13.0, 58, 14))
    key(T('payoff', 'tallest') - 0.6, 1.4, cam(0.0, 7.0, 36, 8))
    key(T('reframe') - 0.2, 1.4, cam(-2.6, 2.8, 12, 6))
    key(T('reframe', 'mountain') - 0.4, 1.0, cam(0.0, 6.5, 34, 12))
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
        print('[ep004] far scenery not used:', repr(e))
    farM = toon('#e3bf80', name='farPyramid')
    smooth_pyramid(9.5, 12.5, farM, -46, -70, 'khafre')
    smooth_pyramid(5.0, 6.5, farM, -78, -100, 'menkaure')
    P = build_pyramid()
    sramp = build_straight_ramp()
    S = build_sledge()
    import figures
    men = [figures.make_man() for _ in range(6)]
    pourer = figures.make_man()
    saved = dict(figures.PAL)
    figures.PAL.update(robe='#4a4458', trim='#2b2830', turban='#3b3644', turban2='#34303c', trouser='#2e2a33')
    robbers = [figures.make_man() for _ in range(2)]
    figures.PAL.update(saved)

    # ================================================================ per-frame update
    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = 1 - ramp(t, LOOP, 0.3, ease.in_)
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 55
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.4 + i * 0.15)

        # ---------- courses: built in the hook, rebuilt course by course while the straight ramp grows
        t_hi0, t_hi1 = T('high', 'higher') - 0.1, T('high', 'soon')
        level = NC
        if T('high') - 0.2 <= t < t_hi1 + 0.3:
            level = lerp(4, NC, clamp01((t - t_hi0) / (t_hi1 - t_hi0)))
        for g in P['courses']:
            i = g['i']
            k = pop(t, 0.35 + 0.23 * i, 0.3) * live
            if T('high') - 0.2 <= t < t_hi1 + 0.3:
                k = 1.0 if i < 4 else pop(t, t_hi0 + (i - 4) / (NC - 4) * (t_hi1 - t_hi0), 0.25)
            scale(g, k if k > 0.002 else 0)
        built = T('hook', 'pyramid') - 0.3 < t < LOOP + 0.3
        show(P['passages'], built and level >= NC - 0.01)
        # the straight ramp: its top follows the highest course
        rk = win(t, T('high', 'straight') - 0.3, T('ramp', 'hide') + 0.2, 0.4, 0.5)
        if rk > 0.01:
            top = min(level, NC) * rk
            sramp.location = (course_w(max(0, int(top) - 1)) - 0.5 if top >= 1 else B, 0, 0)
            scale(sramp, top * 5.0, top, 1)
        else:
            scale(sramp, 0)
        # the ramp inside
        gk = T('ramp', 'inside') - 0.2 < t < T('rob') - 0.2
        show(P['spiral'], gk)
        rb = P['rampBlock']
        if gk and T('ramp', 'winding') - 0.3 < t:
            zz = P['zig']
            u = clamp01((t - T('ramp', 'winding') + 0.3) / (T('t_ramp') + 0.6 - T('ramp', 'winding'))) * (len(zz) - 1)
            j = min(len(zz) - 2, int(u))
            f = u - j
            x = lerp(zz[j][0], zz[j + 1][0], f)
            y = lerp(zz[j][1], zz[j + 1][1], f)
            rb.location = (x, y + 0.15, CUT + 0.07)
            show(rb, True)
        else:
            show(rb, False)
        # ---------- the plugs
        a0, a1 = Vector(ASC0), Vector(ASC1)
        g0, g1 = Vector(ASC1), Vector(GAL1)
        slide = ramp(t, T('plug', 'slide') - 0.1, T('plug', 'jam') - T('plug', 'slide') + 0.2, ease.inOut)
        for k, o in enumerate(P['plugs']):
            home = a0 + (a1 - a0) * (0.12 + PLUG_HOME[k] * 0.9)          # jammed in the ascending passage
            store = g0 + (g1 - g0) * (0.25 + 0.27 * k)                    # parked on the gallery floor
            sk = clamp01(slide * 1.25 - 0.08 * (2 - k))
            p = store.lerp(home, ease.inOut(sk))
            o.location = (p.x, p.y, CUT + 0.06 + 0.002 * k)
            show(o, built)
            if t < T('plug', 'slide') - 0.1 or t >= LOOP + 0.3:
                q = store
                o.location = (q.x, q.y, CUT + 0.06 + 0.002 * k)
        # ---------- the casing
        ck = ramp(t, T('shine', 'polished') - 0.3, T('shine', 'smooth') - T('shine', 'polished') + 0.4, ease.out) * live
        if t < T('shine'):
            ck = 0.0
        if ck > 0.002:
            show(P['casing'], True)
            P['casing'].scale = (1, ck, 1)
        else:
            show(P['casing'], False)

        # ---------- the sledge, the pullers and the water
        dig = ramp(t, T('heavy', 'digs') - 0.2, 0.6)
        go = clamp01((t - T('wet', 'slides') + 0.3) / 6.0)
        sx = SLX - 1.2 * max(0.0, t - (T('heavy', 'sledge') - 0.4)) * (1 - dig) if t < T('heavy', 'digs') else SLX - 1.2 * (T('heavy', 'digs') - T('heavy', 'sledge') + 0.4) * 0.6
        if t > T('wet', 'slides') - 0.3:
            sx -= 1.3 * (t - T('wet', 'slides') + 0.3)
        stuck = dig * (1 - ramp(t, T('wet', 'firm') - 0.1, 0.8))
        on_sl = T('heavy') - 0.6 < t < T('high') - 0.1
        sled = S['sledge']
        scale(sled, pop(t, T('heavy') - 0.5, 0.35) if on_sl else 0)
        if on_sl:
            sled.location = (sx, 0.0 - 0.18 * stuck, SLZ)
            rot(sled, 0, 0, -0.07 * stuck)
        hk = stuck * (1 - ramp(t, T('wet', 'water') - 0.2, 1.2))
        if on_sl and hk > 0.02:
            S['heap'].location = (sx - 2.25, -0.1, SLZ)
            scale(S['heap'], hk * 1.0, hk * 1.0, 1.0)
        else:
            scale(S['heap'], 0)
        # the pourer walks ahead of the sledge and pours
        pour = win(t, T('wet', 'pour') - 0.2, T('t_wet') + 0.3, 0.3, 0.3) if on_sl else 0.0
        px = sx - 2.6
        pr = pourer
        if pour > 0.01:
            pr.root.location = (px, 0.0, SLZ + 1.25)
            rot(pr.root, 0, -math.pi / 2, 0)
            scale(pr.root, pour)
            pr.pose('idle', t)
            S['jar'].location = (px - 0.55, 1.75, SLZ + 1.0)
            rot(S['jar'], 0, 0, -1.1)
            scale(S['jar'], pour)
            ground_x = px - 0.95
            aim(S['stream'], (px - 0.85, 1.5, SLZ + 0.9), (ground_x, 0.02, SLZ + 0.6))
            show(S['stream'], pour > 0.5)
            for i, d in enumerate(S['drops']):
                ph = (t * 2.3 + i / 6) % 1
                d.location = (ground_x + (i - 2.5) * 0.12 * ph * 3, 0.06 + 0.4 * math.sin(math.pi * ph), SLZ + 0.6 + (i % 2 - 0.5) * 0.4 * ph)
                show(d, pour > 0.5)
        else:
            scale(pr.root, 0)
            scale(S['jar'], 0)
            show(S['stream'], False)
            for d in S['drops']:
                show(d, False)
        wk = ramp(t, T('wet', 'water') - 0.2, 1.4) * (1 if on_sl else 0)
        if wk > 0.01:
            S['wetG'].location = (sx - 1.6, 0, SLZ)
            S['wetG'].scale = (0.5 + 7.5 * wk, 1, 1)
            show(S['wetG'], True)
        else:
            show(S['wetG'], False)
        # six pullers in two rows; half of them leave at "half the people"
        for i, m in enumerate(men):
            row = i % 2
            col = i // 2
            mx = sx - 4.2 - col * 1.5 - row * 0.5
            mz = SLZ + (0.9 if row else -0.9)
            leave = i >= 3 and t > T('wet', 'half') - 0.1
            k_ = pop(t, T('heavy') - 0.3 + 0.08 * i, 0.3) if on_sl else 0.0
            if leave:
                k_ *= 1 - ramp(t, T('wet', 'half') - 0.1, 0.3, ease.in_)
            rope = S['ropes'][i]
            if k_ > 0.002:
                m.root.location = (mx, 0.0, mz)
                rot(m.root, 0, -math.pi / 2, 0.0)
                scale(m.root, k_)
                moving = (t < T('heavy', 'digs') - 0.2) or (t > T('wet', 'slides') - 0.3)
                m.pose('walk' if moving else 'idle', t + i * 0.17)
                aim(rope, (sx - 1.95, 0.5, SLZ + (0.35 if row else -0.35)), (mx + 0.3, 1.0, mz + (-0.2 if row else 0.2)))
                show(rope, True)
            else:
                scale(m.root, 0)
                show(rope, False)

        # ---------- the overseer cheers in the hook (puller 0 reused before the sledge scene)
        if t < T('heavy') - 0.6 or t > LOOP + 0.2:
            m = men[0]
            m.root.location = (15.0, 0.0, CUT - 1.0)
            rot(m.root, 0, -0.5, 0)
            scale(m.root, 1.0)
            m.pose('cheer' if T('hook', 'have') - 0.2 < t < T('heavy') - 0.6 else 'idle', t)
            show(S['ropes'][0], False)

        # ---------- robbers dig at the foot of the pyramid
        rk_ = pop_win(t, T('rob', 'robbers') - 0.3, T('t_plug') + 0.8, 0.3) * live
        for j, m in enumerate(robbers):
            if rk_ > 0.002:
                m.root.location = (-13.2 - 1.6 * j, 0.0, CUT - 0.9 - 0.8 * j)
                rot(m.root, 0, math.pi / 2 + (0.3 if j else -0.2), 0)
                scale(m.root, rk_)
                m.pose('dig', t + j * 0.4)
            else:
                scale(m.root, 0)

    return update, rig
