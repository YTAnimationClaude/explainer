# Episode 015 — The Woodpecker's Crash Helmet. Blender build.
# A big tree trunk sliced open toward the camera: bark on the outside, the wood grain in section, beetle grubs in
# tunnels inside. A toy woodpecker (black and white, red nape, googly eye, chisel beak) clings to the right side of the
# trunk in profile, facing the wood. Its head can be shown in section (an X-ray cutaway): spongy skull bone and a small,
# tightly packed brain, and the tongue that wraps around the back of the skull. The tongue shoots down a tunnel and
# harpoons a grub; two toes forward, two back and the stiff tail make a tripod; it pecks twenty times a second; and it
# gets a seatbelt for the reframe.
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
# The trunk's axis is x = 0; its cut face sits a hair in front of the cut plane (ZF). The bird faces -x.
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
    grass='#9fcf6a', soil='#b68a5c', soil2='#a47a4e', line='#8a6a44',
    bark='#7b5638', barkDark='#5a3c26', barkRidge='#4a3020', wood='#f0d39c', heart='#ddb171', grain='#c79a5e',
    tunnel='#5a3a22', grub='#f8eed6', grubHead='#c8763a', leaf='#6fb45a', leaf2='#82c566', trunk='#7a5236',
    black='#30343e', white='#f7f3ea', red='#e0403a', beak='#646b76', toe='#9aa3ad',
    bone='#fff4de', fluid='#a9d8ef', sponge='#f3d7a0', spongeDot='#c99a5c', brain='#f49cb0', brainLine='#c4546f',
    tongue='#f2708c', chip='#ecc58c', yellow='#ffd23f', belt='#4f6a8c', buckle='#d7dde4',
)

R = 3.5                     # trunk radius
TOP = 24.0                  # trunk top (hidden in the canopy)
ZF = CUT + 0.02             # the trunk's cut face
YB = 10.5                   # the bird's foot contact height
ZB = CUT - 0.25             # the bird's mid plane
HX, HY = 1.42, 2.55         # head centre in the bird's frame (origin = foot on the bark, x away from the tree)
HR = 0.62                   # head radius
PANEL_Z = 0.72              # X-ray panel, in front of the head (head frame)
BEAK_TIP = (R + HX - 1.3, YB + HY - 0.05)

# the deep tunnel the tongue goes down (world, on the cut face); the grub sits at its end
TONGUE_PATH = [(R + 0.12, 13.0), (R - 0.3, 13.0), (2.6, 13.05), (1.8, 12.8), (1.1, 12.25), (0.4, 11.7), (-0.4, 11.35), (-1.0, 11.25)]
DEEP_TUNNEL = [(R + 0.06, 13.0)] + TONGUE_PATH[1:] + [(-1.7, 11.18), (-2.3, 10.95)]
OTHER_TUNNELS = [
    [(-R + 0.1, 17.4), (-2.3, 17.9), (-1.4, 17.55), (-0.5, 18.1), (0.2, 18.3)],
    [(0.6, 6.4), (1.5, 7.0), (2.1, 8.0), (1.8, 8.9)],
    [(-2.8, 4.6), (-1.9, 4.2), (-0.9, 4.6), (-0.3, 5.3)],
    [(-1.2, 14.6), (-2.0, 15.2), (-2.6, 14.6)],
]


# ---------------------------------------------------------------- small helpers
def arc_param(pts, steps=200):
    """Dense samples of a smooth path with cumulative arc lengths."""
    c = kit._catmull(pts, steps)
    L = [0.0]
    for a, b in zip(c, c[1:]):
        L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return c, L


def at_len(c, L, s):
    s = max(0.0, min(L[-1], s))
    for i in range(1, len(L)):
        if L[i] >= s:
            k = (s - L[i - 1]) / ((L[i] - L[i - 1]) or 1)
            (ax, ay), (bx, by) = c[i - 1], c[i]
            return (lerp(ax, bx, k), lerp(ay, by, k)), math.atan2(by - ay, bx - ax)
    (ax, ay), (bx, by) = c[-2], c[-1]
    return c[-1], math.atan2(by - ay, bx - ax)


def split_path(c, L, n):
    """n consecutive chunks of a sampled path, by arc length (each a list of points)."""
    out = []
    for k in range(n):
        s0, s1 = L[-1] * k / n, L[-1] * (k + 1) / n
        pts = [at_len(c, L, s0)[0]] + [p for p, l in zip(c, L) if s0 < l < s1] + [at_len(c, L, s1)[0]]
        out.append(pts)
    return out


def seg_objs(chunks, w, z, color, name, ink=0.05):
    """One flat inked stroke object per chunk (so a line can be revealed piece by piece)."""
    objs = []
    for pts in chunks:
        mb = MB()
        mb.stroke(pts, w + 2 * ink, z, INK, steps=max(4, len(pts)))
        mb.stroke(pts, w, z + 0.01, color, steps=max(4, len(pts)))
        objs.append(mb.obj(name))
    return objs


def vis(o, k):
    if k > 0.002:
        scale(o, k)
    else:
        scale(o, 0)


def ball_on(o, k):
    if k > 0.002:
        scale(o, k)
    else:
        scale(o, 0)


# ---------------------------------------------------------------- ground and sky
def build_stage():
    import backdrop as bd
    out = {}
    before = set(bpy.data.objects)
    gM = toon(C['grass'], tex=TEX('grass'), name='grass')
    xs = breaks((-400, -80, 10), (-80, 120, 1.0), (120, 400, 10))
    out['ground'] = sheet(xs, breaks((-30, CUT, 1.0)), lambda x, z: (x, 0.0, z), gM, uv=lambda x, z: (x / 9, z / 9))
    out['far'] = sheet(xs, breaks((-300, -28, 6.0)), lambda x, z: (x, 0.05, z), gM, uv=lambda x, z: (x / 9, z / 9), line=False)
    YBOT = -60.0
    faceM = toon(C['soil'], tex=TEX('soil'), flat=True, name='soilFace')
    out['face'] = sheet(xs, breaks((0, 1, 0.05)), lambda x, v: (x, YBOT * (1 - v), CUT), faceM, uv=lambda x, v: (x / 8, YBOT * (1 - v) / 8))
    mb = bd.MB()
    xf = breaks((-200, 200, 0.5))
    mb.stroke([(x, -0.05) for x in xf[::4]], 0.1, CUT + 0.02, '#5d8f3a', steps=200, round_ends=False)
    L1 = lambda x: -7.0 + 0.3 * math.sin(x * 0.21 + 1)
    pts = [(x, L1(x)) for x in xf]
    for i in range(0, len(pts) - 1, 40):
        mb.stroke(pts[i:i + 41], 0.07, CUT + 0.02, C['line'], steps=160, round_ends=False)
    # roots under the trunk
    rootM = toon(C['trunk'], flat=True, name='roots')
    for x0, pts_ in ((-2.6, [(-2.6, -0.35), (-3.6, -1.4), (-5.4, -2.0), (-6.6, -3.2)]),
                     (-1.0, [(-1.0, -0.35), (-1.4, -2.0), (-2.2, -3.6)]),
                     (1.2, [(1.2, -0.35), (1.6, -1.8), (1.2, -3.4), (1.8, -4.6)]),
                     (2.8, [(2.8, -0.35), (4.0, -1.2), (5.8, -1.7), (7.0, -2.8)])):
        mb.stroke(pts_, 0.42, CUT + 0.02, INK, taper=0.8, steps=40)
        mb.stroke(pts_, 0.3, CUT + 0.03, rootM, taper=0.85, steps=40)
    mb.obj('soilLines')
    r = random.Random(15)
    mb = bd.MB()
    for i in range(300):
        x, y = -110 + 230 * r.random(), -58 + 57 * r.random()
        if abs(x) < 8.0 and y > -5.0:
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
    d1 = bd.waves(71, 60)
    hang(bd.curtain('hills_far', xs, lambda x: 5.0 + 3.5 * d1(x), -260, toon('#b9d3a8', flat=True), toon('#6f8f62', flat=True), 0.3))
    # a forest edge: round tree tops in two greens
    mb = bd.MB()
    r = random.Random(33)
    x = -300.0
    while x < 300:
        rr = 3.0 + 2.5 * r.random()
        y = 2.5 + 2.0 * r.random()
        col = r.choice(('#7fb766', '#8cc271', '#74ad5d'))
        mb.oval(x, y, -150, rr + 0.35, rr * 1.1 + 0.35, '#4f7a45', seg=24)
        mb.oval(x, y, -149.9, rr, rr * 1.1, col, seg=24)
        mb.face([(x - 0.4, 0, -150.1), (x + 0.4, 0, -150.1), (x + 0.4, y, -150.1), (x - 0.4, y, -150.1)], '#6d5038')
        x += rr * 1.3 + 1.0 * r.random()
    hang(mb.obj('forest'))
    sky_ = dict(sun=bd._sun(), clouds=bd._clouds()[:3])
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky_


def build_trees():
    lM, l2M, tM = toon(C['leaf'], name='leaf'), toon(C['leaf2'], name='leaf2'), toon(C['trunk'], name='bgTrunk')
    rr = random.Random(4)
    for i, (x, z) in enumerate(((-17, CUT - 12), (-27, CUT - 20), (-38, CUT - 15), (-10, CUT - 26), (36, CUT - 16), (48, CUT - 24))):
        h = 5.0 + 3.0 * rr.random()
        at(cyl(0.45, 0.55, h, tM, seg=10), x, h / 2, z)
        at(ball(2.6 + rr.random(), lM if i % 2 else l2M, sy=1.05, seg=18), x, h + 1.6, z)
    # the big tree's crown: covers the top of the trunk
    crown = []
    for (x, y, z, rad, m) in ((-3.4, 24.5, CUT - 3.0, 4.6, lM), (3.4, 25.0, CUT - 3.2, 4.6, l2M), (0.0, 28.8, CUT - 3.5, 5.0, lM),
                              (-6.4, 22.6, CUT - 4.0, 3.0, l2M), (6.6, 22.8, CUT - 4.2, 3.0, lM), (0.0, 23.0, CUT - 1.5, 3.6, l2M)):
        crown.append(at(ball(rad, m, sy=0.95, seg=24), x, y, z))
    return crown


# ---------------------------------------------------------------- the trunk in section
def build_trunk():
    bm = bmesh.new()
    n = 28
    y0, y1 = -0.3, TOP
    ring0, ring1 = [], []
    for k in range(n + 1):
        a = math.pi * k / n                     # from x = +R round the back to x = -R
        x, z = R * math.cos(a), -R * math.sin(a)
        ring0.append(bm.verts.new((x, y0, z)))
        ring1.append(bm.verts.new((x, y1, z)))
    for k in range(n):
        f = bm.faces.new((ring0[k], ring0[k + 1], ring1[k + 1], ring1[k]))
        f.material_index = 0
    face = bm.faces.new((ring0[0], ring1[0], ring1[n], ring0[n]))
    face.material_index = 1
    top = bm.faces.new(ring1)
    top.material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('trunk')
    bm.to_mesh(me)
    bm.free()
    o = kit._obj('trunk', me, [toon(C['bark'], name='bark'), toon(C['wood'], flat=True, name='woodFace')])
    for p in me.polygons:
        p.use_smooth = p.material_index == 0
    o.location = (0, 0, ZF)
    # decals on the cut face: heartwood, grain, bark rims, knots
    mb = MB()
    zz = ZF + 0.015
    ys = breaks((y0 + 0.05, y1 - 0.05, 0.5))
    hw = lambda y: 1.5 + 0.12 * math.sin(y * 0.6) + 0.08 * math.sin(y * 1.7 + 1)
    for a, b in zip(ys, ys[1:]):
        mb.face([(-hw(a), a, zz), (hw(a), a, zz), (hw(b), b, zz), (-hw(b), b, zz)], C['heart'])
    zg = ZF + 0.03
    for x0, amp, ph in ((-2.65, 0.08, 0.3), (-2.1, 0.1, 1.2), (-0.7, 0.07, 2.0), (0.0, 0.05, 0.6), (0.75, 0.08, 2.6), (2.15, 0.1, 3.3), (2.7, 0.07, 4.1)):
        pts = [(x0 + amp * math.sin(y * 0.8 + ph) + 0.05 * math.sin(y * 2.3), y) for y in ys]
        mb.stroke(pts, 0.06 if x0 else 0.09, zg, C['grain'], steps=len(pts) * 2, round_ends=False)
    for x in (-1.5, 1.5):
        pts = [((-1 if x < 0 else 1) * hw(y), y) for y in ys]
        mb.stroke(pts, 0.08, zg, '#b98a50', steps=len(pts) * 2, round_ends=False)
    # bark rims at both edges with dark ridges
    zb = ZF + 0.03
    for sg in (-1, 1):
        xo, xi = sg * (R + 0.03), sg * (R - 0.42)
        for a, b in zip(ys, ys[1:]):
            wa = 0.05 * math.sin(a * 3.1 + sg)
            wb = 0.05 * math.sin(b * 3.1 + sg)
            mb.face([(xi + wa, a, zb), (xo, a, zb), (xo, b, zb), (xi + wb, b, zb)], C['bark'])
        pts = [(xi + 0.05 * math.sin(y * 3.1 + sg), y) for y in ys]
        mb.stroke(pts, 0.07, zb + 0.012, C['barkRidge'], steps=len(pts) * 2, round_ends=False)
        rr = random.Random(7 + sg)
        y = y0 + 0.4
        while y < y1 - 0.6:
            L = 0.4 + 0.7 * rr.random()
            xm = sg * (R - 0.2 + 0.08 * (rr.random() - 0.5))
            mb.stroke([(xm, y), (xm + 0.04 * sg, y + L)], 0.05, zb + 0.012, C['barkRidge'], steps=4)
            y += L + 0.25 + 0.4 * rr.random()
    # two knots
    for kx, ky in ((-1.9, 8.6), (2.2, 16.2)):
        mb.oval(kx, ky, zg + 0.012, 0.36, 0.2, C['grain'], seg=18)
        mb.oval(kx, ky, zg + 0.022, 0.2, 0.1, '#9c7040', seg=14)
    mb.obj('woodGrain')
    return o


def build_tunnel(pts, name):
    """A dark tunnel stroke on the cut face, its origin at the path's middle (so it pops in place)."""
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    loc = [(x - cx, y - cy) for x, y in pts]
    mb = MB()
    mb.stroke(loc, 0.58, 0.0, INK, steps=len(pts) * 10)
    mb.stroke(loc, 0.46, 0.01, C['tunnel'], steps=len(pts) * 10)
    # specks of chewed wood (frass) along the tunnel
    for i, (x, y) in enumerate(loc[1:-1]):
        mb.oval(x + 0.08, y - 0.05, 0.02, 0.05, 0.035, '#8a6440', seg=8)
    o = mb.obj(name)
    o.location = (cx, cy, ZF + 0.065)
    return o


def build_grub(s=1.0):
    """A fat cream grub, origin at the front of its head, body along -x."""
    gM, hM = toon(C['grub'], name='grub'), toon(C['grubHead'], name='grubHead')
    segs = [at(ball(r * s, gM, sx=0.8, seg=16), -x * s, 0, 0) for x, r in ((0.28, 0.15), (0.48, 0.17), (0.69, 0.17), (0.89, 0.15), (1.06, 0.11))]
    body = kit.join(*segs, name='grubBody')
    head = at(ball(0.13 * s, hM, sx=1.0, seg=14), -0.12 * s, 0.0, 0.0)
    eyes = [at(ball(0.03 * s, toon('#1e1a18', flat=True), seg=8, line=False, shadow=False), -0.05 * s, 0.04 * s, 0.11 * s)]
    return group(body, head, *eyes, name='grub')


# ---------------------------------------------------------------- the woodpecker (bird frame: origin = foot on the bark, faces -x)
def googly(r):
    w = at(ball(r, toon(C['white']), sz=0.6, seg=20), 0, 0, 0)
    p = at(ball(r * 0.55, toon('#1e1a18', flat=True), sz=0.35, seg=16, line=False, shadow=False), -r * 0.28, -r * 0.05, r * 0.42)
    h = at(ball(r * 0.17, toon('#ffffff', flat=True), sz=0.3, seg=10, line=False, shadow=False), -r * 0.38, r * 0.14, r * 0.58)
    return group(w, p, h, name='eye')


def build_bird():
    B = {}
    blk, wht, red = toon(C['black'], name='birdBlack'), toon(C['white'], name='birdWhite'), toon(C['red'], name='birdRed')
    beakM, toeM = toon(C['beak'], name='beak'), toon(C['toe'], name='toe')
    root = group(name='bird')
    root.location = (R, YB, ZB)
    B['root'] = root
    tilt = -0.12
    parts = []
    parts.append(at(ball(0.72, blk, sx=1.0, sy=1.68, sz=0.98, seg=28), 1.1, 1.05, 0, rot=(0, 0, tilt)))
    parts.append(at(ball(0.46, wht, sx=1.0, sy=2.0, sz=1.25, seg=24), 0.74, 1.12, 0, rot=(0, 0, tilt)))
    # wing on the camera side, with white spots
    parts.append(at(ball(0.5, blk, sx=1.0, sy=2.05, sz=0.56, seg=24), 1.26, 1.0, 0.45, rot=(0, 0, tilt)))
    for (sx_, sy_) in ((1.12, 1.55), (1.4, 1.3), (1.1, 1.05), (1.42, 0.8), (1.17, 0.55), (1.42, 0.32), (1.24, 1.78)):
        u = ((sx_ - 1.26) / 0.5) ** 2 + ((sy_ - 1.0) / 1.02) ** 2
        zs = 0.45 + 0.28 * math.sqrt(max(0.05, 1 - u))
        parts.append(at(ball(0.085, wht, sz=0.4, seg=10, line=False), sx_, sy_, zs + 0.01))
    parts.append(at(ball(0.24, red, sx=1.1, sy=0.9, seg=16), 0.62, 0.12, 0.18))       # red under the tail
    # neck
    parts.append(at(ball(0.48, blk, sx=1.0, sy=1.0, sz=0.9, seg=20), 1.3, 2.0, 0))
    # legs and the zygodactyl feet (two toes up, two down), near and far
    B['toes'] = []
    for zf in (0.34, -0.2):
        parts.append(tube([(0.74, 0.55, zf * 0.6), (0.42, 0.44, zf), (0.15, 0.4, zf)], 0.085, toeM, steps=8, seg=8))
        parts.append(at(ball(0.13, toeM, seg=12), 0.13, 0.4, zf))
        for (ax, ay, bx, by, dz) in ((0.08, 0.7, 0.06, 1.0, 0.05), (0.2, 0.68, 0.27, 0.96, -0.06),
                                     (0.08, 0.1, 0.06, -0.2, 0.05), (0.2, 0.12, 0.27, -0.16, -0.06)):
            t_ = tube([(0.13, 0.4, zf), (ax, ay, zf + dz * 0.6), (bx, by, zf + dz)], [0.08, 0.07, 0.045], toeM, steps=8, seg=8)
            parts.append(t_)
    # the stiff tail, pivoting where it leaves the body
    tail_piv = group(name='tailPivot')
    tail_piv.parent = root
    tail_piv.location = (0.84, 0.1, 0)
    tl = tube([(0.0, 0.0, 0), (-0.25, -0.6, 0), (-0.56, -1.15, 0), (-0.74, -1.55, 0)], [0.3, 0.24, 0.16, 0.05], blk, steps=16, seg=12)
    tl.scale = (1, 1, 0.5)
    tl.parent = tail_piv
    B['tail'] = tail_piv
    for p in parts:
        p.parent = root
    # the head
    head = group(name='head')
    head.parent = root
    head.location = (HX, HY, 0)
    B['head'] = head
    hk = []
    hk.append(at(ball(HR, wht, seg=28), 0, 0, 0))
    hk.append(at(ball(0.64, blk, sx=1.0, sy=0.62, sz=1.0, seg=28), 0.07, 0.27, 0))           # black cap
    hk.append(at(ball(0.27, red, sx=1.5, sy=0.95, sz=1.6, seg=18), 0.5, 0.24, 0))            # red nape
    hk.append(tube([(-0.52, -0.22, 0.3), (-0.12, -0.3, 0.5), (0.3, -0.24, 0.45), (0.5, -0.1, 0.3)], [0.06, 0.07, 0.06, 0.04], blk, steps=12, seg=8))
    bk = cone(0.21, 0.78, beakM, seg=4)                                                       # the chisel
    bk.rotation_euler = (0, math.pi / 4, math.pi / 2)
    bk.location = (-0.55 - 0.39, -0.05, 0)
    hk.append(bk)
    for o in hk:
        o.parent = head
    eye = googly(0.2)
    eye.parent = head
    eye.location = (-0.24, 0.04, 0.53)
    B['eye'] = eye
    # ---- the X-ray panel (flat, facing the camera, in front of the head)
    panel = group(name='xray')
    panel.parent = head
    panel.location = (0, 0.0, PANEL_Z)
    B['panel'] = panel
    mb = MB()
    mb.oval(0, 0, 0, 0.7, 0.7, INK, seg=40)
    mb.oval(0, 0, 0.01, 0.65, 0.65, C['bone'], seg=40)
    mb.oval(0.07, 0.06, 0.02, 0.53, 0.5, INK, seg=36)
    mb.oval(0.07, 0.06, 0.03, 0.5, 0.47, C['fluid'], seg=36)
    # little fluid ripples
    for (x, y) in ((-0.22, -0.2), (0.32, -0.14), (0.25, 0.36)):
        mb.stroke([(x - 0.08, y), (x - 0.03, y + 0.025), (x + 0.03, y - 0.02), (x + 0.08, y)], 0.025, 0.04, '#6fb3d6', steps=8)
    base = mb.obj('xrBase')
    base.parent = panel
    mb = MB()
    mb.oval(0, 0, 0, 0.5, 0.47, C['sponge'], seg=36)
    rr = random.Random(11)
    for i in range(70):
        a, rad = rr.random() * 2 * math.pi, 0.47 * math.sqrt(rr.random())
        x, y = rad * math.cos(a), rad * math.sin(a) * 0.94
        d = 0.025 + 0.025 * rr.random()
        mb.oval(x, y, 0.01, d, d * 0.85, C['spongeDot'], seg=8)
    sponge = mb.obj('xrSponge')
    sponge.parent = panel
    sponge.location = (0.07, 0.06, 0.05)
    B['sponge'] = sponge
    mb = MB()
    mb.oval(0, 0, 0, 0.37, 0.3, INK, seg=32, wob=0.03, seed=2)
    mb.oval(0, 0, 0.01, 0.33, 0.26, C['brain'], seg=32, wob=0.03, seed=2)
    for pts in (((-0.22, 0.05), (-0.12, 0.13), (-0.02, 0.05), (0.08, 0.14), (0.18, 0.06)),
                ((-0.24, -0.08), (-0.12, -0.02), (0.0, -0.1), (0.12, -0.02), (0.22, -0.1)),
                ((0.0, 0.24), (0.02, 0.1), (-0.04, -0.02), (0.02, -0.2))):
        mb.stroke(list(pts), 0.035, 0.02, C['brainLine'], steps=16)
    brain = mb.obj('xrBrain')
    brain.parent = panel
    brain.location = (0.16, 0.1, 0.075)
    B['brain'] = brain
    loop = [(-0.62, -0.1), (-0.36, -0.33), (0.05, -0.43), (0.39, -0.31), (0.53, 0.0), (0.46, 0.32), (0.19, 0.5), (-0.15, 0.5), (-0.4, 0.36), (-0.52, 0.18)]
    c, L = arc_param(loop, 160)
    B['loop'] = seg_objs(split_path(c, L, 14), 0.08, 0.11, C['tongue'], 'xrTongue', ink=0.03)
    for o in B['loop']:
        o.parent = panel
    return B


# ---------------------------------------------------------------- props: tongue out, chips, marks, tripod, seatbelt
def build_props():
    P = {}
    c, L = arc_param(TONGUE_PATH, 220)
    P['tpath'] = (c, L)
    P['tsegs'] = seg_objs(split_path(c, L, 26), 0.1, ZF + 0.1, C['tongue'], 'tongueOut', ink=0.035)
    # the barbed tip: an arrowhead pointing +x with two back-hooks
    mb = MB()
    tip = [(0.3, 0.0), (0.02, 0.15), (0.08, 0.06), (-0.12, 0.17), (-0.02, 0.05), (-0.1, 0.0), (-0.02, -0.05), (-0.12, -0.17), (0.08, -0.06), (0.02, -0.15)]
    cx = sum(p[0] for p in tip) / len(tip)
    big = []
    for x, y in tip:
        dx, dy = x - cx, y - (0.0)
        d = math.hypot(dx, dy) or 1
        big.append((x + dx / d * 0.045, y + dy / d * 0.045, 0))
    mb.face(big, INK)
    mb.face([(x, y, 0.01) for x, y in tip], C['tongue'])
    P['tip'] = mb.obj('tongueTip')
    # wood chips
    chM = toon(C['chip'], name='chip')
    P['chips'] = [box(0.2, 0.1, 0.06, chM) for _ in range(9)]
    # impact burst at the beak tip
    mb = MB()
    for a in (60, 95, 130, -60, -95, -130, 20, -20):
        ar = math.radians(a)
        r0, r1 = 0.32, 0.62 if abs(a) > 30 else 0.5
        pts = [(math.cos(ar) * r0, math.sin(ar) * r0), (math.cos(ar) * r1, math.sin(ar) * r1)]
        mb.stroke(pts, 0.13, 0.0, INK, steps=2)
        mb.stroke(pts, 0.07, 0.01, '#ffe680', steps=2)
    P['burst'] = mb.obj('burst')
    P['burst'].location = (BEAK_TIP[0] - 0.12, BEAK_TIP[1], CUT + 0.6)
    # speed lines behind the head (fast pecking)
    mb = MB()
    for dy, L_ in ((0.42, 0.55), (0.0, 0.75), (-0.42, 0.55)):
        pts = [(0.0, dy), (L_, dy)]
        mb.stroke(pts, 0.13, 0.0, INK, steps=2)
        mb.stroke(pts, 0.07, 0.01, '#ffffff', steps=2)
    P['speed'] = mb.obj('speed')
    P['speed'].location = (R + HX + 0.92, YB + HY + 0.05, CUT + 0.6)
    # rattle marks around the head
    mb = MB()
    hx, hy = R + HX, YB + HY
    for (cx_, cy_, a0) in ((hx - 0.25, hy + 1.0, 100), (hx + 0.95, hy + 0.65, 35), (hx + 1.05, hy - 0.35, -15)):
        for k in (0, 1):
            rad = 0.18 + 0.17 * k
            ar = [(cx_ - hx + rad * math.cos(math.radians(a0 + d)), cy_ - hy + rad * math.sin(math.radians(a0 + d))) for d in (-35, -12, 12, 35)]
            mb.stroke(ar, 0.07, 0.0, INK, steps=12)
    P['rattle'] = mb.obj('rattle')
    P['rattle'].location = (hx, hy, CUT + 0.6)      # origin at the head, so the marks pop around it (not slide in)
    # the tripod: three yellow legs from the bird's middle to its three holds
    zt = 1.15
    seat = (1.04, 0.62)
    holds = [(0.1, 1.0), (0.1, -0.2), (0.1, -1.45)]
    P['legs'], P['rings'] = [], []
    for hx_, hy_ in holds:
        mb = MB()
        pts = [(0.0, 0.0), (hx_ - seat[0], hy_ - seat[1])]
        mb.stroke(pts, 0.17, 0.0, INK, steps=2)
        mb.stroke(pts, 0.1, 0.01, C['yellow'], steps=2)
        o = mb.obj('tripodLeg')
        o.location = (R + seat[0], YB + seat[1], ZB + zt)
        P['legs'].append(o)
        mb = MB()
        ring = [(0.22 * math.cos(2 * math.pi * i / 24), 0.22 * math.sin(2 * math.pi * i / 24)) for i in range(25)]
        mb.stroke(ring, 0.12, 0.0, INK, steps=48, round_ends=False)
        mb.stroke(ring, 0.06, 0.01, C['yellow'], steps=48, round_ends=False)
        o = mb.obj('holdRing')
        o.location = (R + hx_, YB + hy_, ZB + zt + 0.02)
        P['rings'].append(o)
    mb = MB()
    mb.oval(0, 0, 0, 0.17, 0.17, INK, seg=16)
    mb.oval(0, 0, 0.01, 0.11, 0.11, C['yellow'], seg=16)
    P['seat'] = mb.obj('tripodSeat')
    P['seat'].location = (R + seat[0], YB + seat[1], ZB + zt + 0.03)
    # the seatbelt: a strap across the chest with a buckle
    mb = MB()
    a, b = (0.28, 0.85), (-0.8, -0.95)
    mb.stroke([a, b], 0.36, 0.0, INK, steps=2)
    mb.stroke([a, b], 0.26, 0.01, C['belt'], steps=2)
    mx, my = lerp(a[0], b[0], 0.48), lerp(a[1], b[1], 0.48)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    ca, sa = math.cos(ang), math.sin(ang)
    rect = lambda w, h: [(mx + ca * x - sa * y, my + sa * x + ca * y) for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))]
    mb.face([(x, y, 0.02) for x, y in rect(0.24, 0.24)], INK)
    mb.face([(x, y, 0.03) for x, y in rect(0.19, 0.19)], C['buckle'])
    mb.face([(x, y, 0.04) for x, y in rect(0.07, 0.11)], '#6a7480')
    P['belt'] = mb.obj('seatbelt')
    P['belt'].location = (R + 1.32, YB + 1.15, ZB + 1.0)
    return P


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')

    rig = CameraRig()
    key = rig.key
    HOOK = cam(1.6, 13.2, 16.5, 6)
    WIDE = cam(3.0, 12.4, 10.5, 5)
    XR = cam(4.75, 13.0, 4.6, 2)
    key(0, 0.01, HOOK)
    key(T('hook', 'already') - 0.2, 1.2, cam(4.4, 12.4, 6.2, 4))
    key(T('shake') - 0.1, 1.0, cam(4.3, 12.9, 6.5, 3))
    key(T('shake', 'rattle') - 0.3, 0.9, XR)
    key(T('t_skull') - 0.2, 1.1, WIDE)
    key(T('deep') - 0.05, 1.2, cam(1.0, 12.0, 10, 3))
    key(T('tongue', 'tongue') - 0.35, 1.0, XR)
    key(T('tongue', 'and') - 0.1, 1.0, cam(1.6, 12.2, 9.5, 3))
    key(T('t_tongue') - 0.2, 1.1, WIDE)
    key(T('grip') - 0.05, 1.2, cam(4.4, 11.6, 6.4, 4))
    key(T('toes') - 0.3, 1.0, cam(4.3, 10.6, 5.5, 2))
    key(T('t_toes') - 0.2, 1.1, WIDE)
    key(T('payoff', 'peck') - 0.5, 1.0, cam(4.5, 12.8, 5.8, 3))
    key(T('payoff', 'scientists') - 0.3, 1.0, XR)
    key(T('reframe') - 0.1, 1.0, cam(4.4, 12.2, 6.2, 3))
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
        print('[ep015] far scenery not used:', repr(e))
    build_trees()
    build_trunk()
    deep = build_tunnel(DEEP_TUNNEL, 'deepTunnel')
    others = [build_tunnel(p, 'tunnel') for p in OTHER_TUNNELS]
    grubs = []
    for pts in OTHER_TUNNELS:
        (x1, y1), (x0, y0) = pts[-1], pts[-2]
        g = build_grub(1.0)
        g.location = (x1, y1, ZF + 0.28)
        g.rotation_euler = (0, 0, math.atan2(y0 - y1, x0 - x1) + math.pi)
        grubs.append(g)
    target = build_grub(1.0)
    B = build_bird()
    P = build_props()
    tc, tL = P['tpath']
    rr = random.Random(8)
    chip0 = [(1.6 + 2.2 * rr.random(), -1.0 + 3.6 * rr.random(), rr.random(), 4 + 8 * rr.random()) for _ in P['chips']]

    # ---- pecking: bursts of (start, end, rate); each burst is whole cycles so it ends at rest
    def burst(t0, t1, rate):
        n = max(1, round((t1 - t0) * rate))
        return (t0, t0 + n / rate, rate)
    bursts = [
        burst(T('hook', 'face') - 0.08, T('hook', 'face') + 0.55, 5.0),
        burst(T('shake', 'hitting') - 0.05, T('shake', 'brain') + 0.3, 5.0),
        burst(T('skull', 'slosh') - 0.1, T('skull', 'around') + 0.45, 5.0),
        burst(T('grip', 'hammer') - 0.05, T('grip', 'hammer') + 0.55, 5.0),
        burst(T('payoff', 'peck') - 0.1, T('payoff', 'scientists') - 0.3, 7.5),
        burst(T('payoff', 'scientists') + 0.1, T('payoff', 'survives') + 0.55, 5.0),
        burst(T('reframe', 'jackhammer') - 0.1, T('reframe', 'seatbelt') + 0.5, 7.5),
    ]

    def peck(t):
        for t0, t1, rate in bursts:
            if t0 <= t < t1:
                return 0.5 - 0.5 * math.cos(2 * math.pi * (t - t0) * rate), rate, t0, t1
        return 0.0, 0.0, None, None

    # ---- the X-ray head
    xr_windows = [
        (T('shake', 'rattle') - 0.15, T('deep') + 0.2),
        (T('tongue', 'tongue') - 0.2, T('grip') + 0.1),
        (T('payoff', 'scientists') - 0.15, T('reframe') + 0.25),
    ]

    def xray(t):
        return max(pop_win(t, a, b, 0.35) for a, b in xr_windows)

    tight_t = T('skull', 'small') - 0.05
    sponge_t = T('skull', 'spongy') - 0.1
    loop_draw = (T('tongue', 'wraps') - 0.1, T('tongue', 'skull') + 0.2)
    shoot = (T('tongue', 'tip') - 0.1, 0.9)
    pull = (T('tongue', 'harpoon') + 0.05, 1.0)
    gulp = T('t_tongue', 'tongue') + 0.35

    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = 1 - ramp(t, LOOP, 0.3, ease.in_)
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 55
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.4 + i * 0.15)
        sky('#8ed0f4', '#e6f6fc')

        # ---------- tunnels and grubs pop in on "bugs" / "inside"
        tk = pop(t, T('hook', 'inside') - 0.1, 0.35) * live
        vis(deep, tk)
        for i, o in enumerate(others):
            vis(o, pop(t, T('hook', 'inside') - 0.05 + 0.08 * i, 0.35) * live)
        for i, g in enumerate(grubs):
            ball_on(g, pop(t, T('hook', 'bugs') + 0.1 * i, 0.35) * live)

        # ---------- the bird
        root = B['root']
        bump = math.sin(math.pi * clamp01((t - T('hook', 'bird') + 0.05) / 0.4))
        scale(root, 1 + 0.1 * bump)
        p, rate, b0, b1 = peck(t)
        B['head'].location = (HX - 0.2 * p, HY - 0.03 * p, 0)
        B['head'].rotation_euler = (0, 0, 0.06 * p)
        press = win(t, T('toes', 'presses') - 0.1, T('toes', 'bark') + 0.3, 0.2, 0.3)
        B['tail'].rotation_euler = (0, 0, -0.035 * press)

        # ---------- X-ray head: skull bone, fluid, sponge, brain, the tongue wrapped round the back
        xk = xray(t)
        vis(B['panel'], xk)
        ek = clamp01(xk * 1.5)
        B['eye'].location = (-0.24 - 0.12 * ek, 0.04 - 0.06 * ek, 0.53 + 0.5 * ek)
        if xk > 0.002:
            sp = ramp(t, sponge_t, 0.7, ease.out)
            vis(B['sponge'], sp)
            tight = ramp(t, tight_t, 0.6)
            bs = 1.0 - 0.24 * tight
            wob = 0.0
            if t < tight_t + 0.6:
                # loose: the brain sloshes after every hit, and settles slowly
                hits = T('shake', 'hitting') - 0.05
                u = t - hits
                wob = (1 - tight) * (0.07 * math.sin(2 * math.pi * 5.0 * u - 1.4) if b0 is not None else 0.07 * math.sin(7 * u) * math.exp(-max(0.0, t - (T('shake', 'brain') + 0.3)) * 0.8))
            B['brain'].location = (0.16 + wob, 0.1 + 0.4 * wob * math.sin(3 * t), 0.075)
            B['brain'].rotation_euler = (0, 0, 2.0 * wob)
            scale(B['brain'], bs)
            if t < T('deep'):
                draw = 0.0
            elif t < T('payoff'):
                draw = ramp(t, loop_draw[0], loop_draw[1] - loop_draw[0], ease.lin)
            else:
                draw = 1.0
            n = len(B['loop'])
            for i, o in enumerate(B['loop']):
                show(o, draw * n > i + 0.2)

        # ---------- the tongue shoots down the tunnel, harpoons the grub, and pulls it out
        f = ramp(t, *shoot, ease.out) - ramp(t, *pull, ease.inOut)
        if t > pull[0] + pull[1]:
            f = 0.0
        n = len(P['tsegs'])
        tongue_on = shoot[0] < t < pull[0] + pull[1] + 0.05
        for i, o in enumerate(P['tsegs']):
            show(o, tongue_on and f * n > i + 0.05)
        (tx, ty), ang = at_len(tc, tL, f * tL[-1])
        if tongue_on and f > 0.02:
            P['tip'].location = (tx, ty, ZF + 0.125)
            P['tip'].rotation_euler = (0, 0, ang)
            barb = 1.0 + 0.6 * win(t, T('tongue', 'barbs') - 0.1, T('tongue', 'like') + 0.1, 0.2, 0.3)
            scale(P['tip'], barb)
        else:
            scale(P['tip'], 0)
        # the target grub: waits at the end of the deep tunnel, squirms, gets pulled out, gets eaten
        (ex, ey), eang = at_len(tc, tL, tL[-1])
        gk = pop(t, T('hook', 'bugs') + 0.05, 0.35) * (1 - ramp(t, gulp, 0.25, ease.in_))
        if t < gulp - 1.5:
            gk *= live
        if gk > 0.002:
            if t < pull[0]:
                sq = win(t, T('deep', 'bugs') - 0.1, T('tongue', 'tip'), 0.3, 0.3)
                target.location = (ex - 0.02, ey, ZF + 0.28)
                target.rotation_euler = (0, 0, eang + math.pi + 0.18 * sq * math.sin(t * 7.0))
            else:
                (gx, gy), gang = at_len(tc, tL, f * tL[-1])
                target.location = (gx + 0.08 * math.cos(gang), gy + 0.08 * math.sin(gang), ZF + 0.28)
                target.rotation_euler = (0, 0, gang + math.pi + 0.25 * math.sin(t * 9.0) * (t < pull[0] + pull[1]))
            scale(target, gk)
        else:
            scale(target, 0)

        # ---------- impact burst, speed lines, chips, rattle marks
        hard = b0 is not None and p > 0.8
        scale(P['burst'], 1.0 if hard else 0)
        fast = b0 is not None and rate > 6
        scale(P['speed'], 1.0 if fast else 0)
        for i, o in enumerate(P['chips']):
            vx, vy, ph, spin = chip0[i]
            per = 0.7
            if b0 is None:
                scale(o, 0)
                continue
            u = ((t - b0) / per + ph) % 1.0
            st = t - u * per                # when this chip flew off
            if st < b0 - 0.01 or u > 0.92:
                scale(o, 0)
                continue
            tt = u * per
            o.location = (BEAK_TIP[0] + 0.05 + vx * tt, BEAK_TIP[1] + vy * tt - 6.0 * tt * tt, CUT + 0.3 + 0.4 * ph)
            o.rotation_euler = (spin * tt, 0.5 * spin * tt, spin * tt * 1.3)
            scale(o, 1.0)
        rk = pop_win(t, T('shake', 'rattle') - 0.1, T('skull') - 0.1, 0.3)
        vis(P['rattle'], rk)

        # ---------- the tripod
        holds = [T('toes', 'forward') - 0.1, T('toes', 'back') - 0.1, T('toes', 'tail') - 0.1]
        end = T('payoff') - 0.05
        for i, o in enumerate(P['rings']):
            vis(o, pop_win(t, holds[i], end, 0.3))
        for i, o in enumerate(P['legs']):
            k = ramp(t, T('toes', 'stool') - 0.35 + 0.12 * i, 0.35, ease.out) * (1 - ramp(t, end, 0.22, ease.in_))
            vis(o, k)
        vis(P['seat'], pop_win(t, T('toes', 'stool') - 0.35, end, 0.3))

        # ---------- the seatbelt
        vis(P['belt'], pop_win(t, T('reframe', 'seatbelt') - 0.1, LOOP + 0.15, 0.35))

    return update, rig
