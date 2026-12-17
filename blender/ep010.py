# Episode 010 — The Colosseum's Secret Elevators. Blender build.
# The Colosseum sliced open toward the camera: the back of the seating bowl with its crowd, the arena sand, the
# section through the seats with its vaulted corridors, and under the sand the hypogeum: tunnels, cages, animals in
# the dark, and a wooden lift (men walk a capstan, ropes pull the cage up, a trapdoor opens, the lion pops out). Then
# the hot sun and the sailors' cloth roof (velarium) on ropes and poles, then the one jammed door and the eighty
# numbered arches all the way round, the crowd streaming out. Pure function of time.
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
# The building is an elliptical ring centred at (0, Z0) in x-z: a point of the ring is (A(s) cos th, y, Z0 + B(s) sin th),
# s = 0 at the arena wall and s = 1 at the outer facade. Everything in front of z = CUT is cut away.
import math
import os
import random
import sys

import bmesh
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
    ground='#a9cf78', sand='#f3dca3', soil='#c28f5f', top='#b98f63', line='#9a7650',
    tread='#f1e5c8', riser='#d8c49c', facade='#ead7ad', facTop='#f4e8cc', cut='#c9ad80', vault='#7d6146',
    arch='#8a6c4e', archIn='#6e533b', band='#d7c194', panel='#dcc597',
    room='#b4946c', roomFloor='#9c7b58', roomSide='#a88660', tunnel='#4a3626', wood='#a8733f', wood2='#8a5a2e',
    rope='#e6c27a', steel='#6f6a64', eye='#ffe066', flame='#ff9a2a', flame2='#ffe066',
    cloth1='#fbf1da', cloth2='#e0624a', pole='#9b6a3a', skin='#f0c49a', hot='#f0806a',
)

Z0 = CUT - 3.0                      # centre of the ellipse (x = 0)
AI, BI, AO, BO = 9.0, 5.6, 20.0, 16.6
A = lambda s: AI + (AO - AI) * s
B = lambda s: BI + (BO - BI) * s
YBOT = -0.4
PODIUM = 2.4
ZCUT = CUT - 0.02                   # where the ring is sliced
# the hypogeum room (open toward the camera)
RX0, RX1, RY0, RY1, RZ = -7.0, 7.0, -6.5, -0.6, CUT - 3.6
# the lift
LX, LZ, LW, LH, LD = 1.5, CUT - 1.5, 1.6, 1.8, 1.4
TD = (LX - 0.95, LX + 0.95, LZ - 0.85, LZ + 0.85)     # trapdoor hole: x0, x1, z0, z1
CX, CZ = 4.6, CUT - 1.9              # capstan
CR = 1.35


def ring_pt(s, y, th, off=0.0):
    a, b = A(s), B(s)
    c, sn = math.cos(th), math.sin(th)
    n = (b * c, a * sn)
    ln = math.hypot(*n)
    return (a * c + off * n[0] / ln, y, Z0 + b * sn + off * n[1] / ln)


def x_at_cut(s, z=ZCUT):
    b = B(s)
    return A(s) * math.sqrt(max(0.0, 1 - ((z - Z0) / b) ** 2))


def kept(th, s=1.0, margin=0.0):
    return Z0 + B(s) * math.sin(th) <= CUT - margin


# ---------------------------------------------------------------- the seating profile (s, y), closed polygon
def _profile():
    P = [(0.0, YBOT), (0.0, PODIUM), (0.05, PODIUM)]
    treads = []                       # (s_front, s_back, y) of each tread, for the crowd

    def steps(s0, s1, y0, y1, n, zone):
        run, rise = (s1 - s0) / n, (y1 - y0) / n
        s, y = s0, y0
        for i in range(n):
            P.append((s, y + rise))
            treads.append((s, s + run, y + rise, zone))
            P.append((s + run, y + rise))
            s, y = s + run, y + rise
    steps(0.05, 0.32, PODIUM, 5.0, 3, 0)
    P.append((0.32, 5.8))
    steps(0.32, 0.58, 5.8, 8.4, 3, 1)
    P.append((0.58, 9.2))
    steps(0.58, 0.82, 9.2, 11.4, 2, 2)
    P += [(0.82, 13.2), (0.93, 13.2), (0.93, 15.0), (1.0, 15.0), (1.0, YBOT)]
    return P, treads


# ---------------------------------------------------------------- stage
def build_stage():
    import backdrop as bd
    out = {}
    gM = toon(C['ground'], tex=TEX('grass'), name='ground')
    # the town ground, with a hole under the arena (its ragged edge is buried inside the seating ring)
    xs = breaks((-400, -40, 10), (-40, 40, 0.5), (40, 400, 10))
    zs = breaks((-300, -30, 6.0), (-30, CUT, 0.5))
    hole = lambda x, z: (x / 10.5) ** 2 + ((z - Z0) / 7.1) ** 2 < 1
    out['ground'] = sheet(xs, zs, lambda x, z: (x, 0.0, z), gM, solid=lambda x, z: not hole(x, z), uv=lambda x, z: (x / 9, z / 9))
    # the arena sand, with the trapdoor hole
    sM = toon(C['sand'], tex=TEX('sand'), name='arena')
    xa = breaks((-10, 10, 0.4), extra=(TD[0], TD[1]))
    za = breaks((Z0 - 6.5, CUT, 0.4), extra=(TD[2], TD[3]))
    in_ar = lambda x, z: (x / 9.6) ** 2 + ((z - Z0) / 6.2) ** 2 < 1
    in_td = lambda x, z: TD[0] < x < TD[1] and TD[2] < z < TD[3]
    out['sand'] = sheet(xa, za, lambda x, z: (x, 0.0, z), sM, solid=lambda x, z: in_ar(x, z) and not in_td(x, z), uv=lambda x, z: (x / 7, z / 7))
    # the cut face below ground, with the hypogeum opening
    YB = -60.0
    faceM = toon(C['soil'], tex=TEX('soil'), flat=True, name='soilFace')
    fx = breaks((-400, -40, 10), (-40, 40, 0.5), (40, 400, 10), extra=(RX0, RX1))
    fy = breaks((YB, -12, 4.0), (-12, 0, 0.3), extra=(RY0, RY1))
    in_room = lambda x, y: RX0 < x < RX1 and RY0 < y < RY1
    out['face'] = sheet(fx, fy, lambda x, y: (x, y, CUT), faceM, solid=lambda x, y: not in_room(x, y), uv=lambda x, y: (x / 8, y / 8))
    # a top-soil band and layer lines on the face, pebbles (kept clear of the room)
    before = set(bpy.data.objects)
    mb = bd.MB(uv=lambda x, y, z: (x / 8, y / 8))
    topM = toon(C['top'], tex=TEX('soil'), flat=True, name='topsoil')
    L1 = lambda x: -1.1 + 0.12 * math.sin(x * 0.23 + 1)
    xf = breaks((-200, 200, 0.5))
    for a, b in zip(xf, xf[1:]):
        if RX0 - 0.05 < a < RX1 + 0.05 or RX0 - 0.05 < b < RX1 + 0.05:
            continue
        mb.face([(a, L1(a), CUT + 0.01), (b, L1(b), CUT + 0.01), (b, -0.02, CUT + 0.01), (a, -0.02, CUT + 0.01)], topM)
    mb.obj('topsoil')
    r = random.Random(10)
    mb = bd.MB()
    for i in range(380):
        x, y = -110 + 220 * r.random(), -58 + 56 * r.random()
        if RX0 - 1.2 < x < RX1 + 1.2 and y > RY0 - 1.2:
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
    d1 = bd.waves(77, 60)
    hang(bd.curtain('hills_far', xs, lambda x: 6.0 + 5.0 * d1(x), -260, toon('#c3d6a4', flat=True), toon('#7f9668', flat=True), 0.3))
    # Rome: warm walls, terracotta roofs, a few temples
    mb = bd.MB()
    r = random.Random(31)
    x = -280.0
    walls = ('#f2d9b0', '#efc99a', '#f6e4c4', '#e9bf8c', '#f3d3a6')
    while x < 280:
        bw = 5 + 7 * r.random()
        bh = 4 + 6 * r.random()
        z = -150 + 3 * r.random()
        mb.face([(x, 0, z), (x + bw, 0, z), (x + bw, bh, z), (x, bh, z)], r.choice(walls))
        mb.face([(x - 0.3, bh, z + 0.1), (x + bw + 0.3, bh, z + 0.1), (x + bw - 0.8, bh + 1.6, z + 0.1), (x + 0.8, bh + 1.6, z + 0.1)], '#c8643c')
        for k in range(int(bw // 2.2)):
            for j in range(int(bh // 2.2)):
                mb.face([(x + 0.8 + k * 2.2, 0.8 + j * 2.2, z + 0.2), (x + 1.5 + k * 2.2, 0.8 + j * 2.2, z + 0.2),
                         (x + 1.5 + k * 2.2, 1.9 + j * 2.2, z + 0.2), (x + 0.8 + k * 2.2, 1.9 + j * 2.2, z + 0.2)], '#8a6a4e')
        if r.random() < 0.12:            # a temple front: columns under a pediment
            tx, th = x + bw / 2, bh + 1.6
            for c in range(5):
                cx = tx - 4 + 2 * c
                mb.face([(cx - 0.35, th, z + 0.3), (cx + 0.35, th, z + 0.3), (cx + 0.35, th + 6, z + 0.3), (cx - 0.35, th + 6, z + 0.3)], '#f8f1e2')
            mb.face([(tx - 5, th + 6, z + 0.3), (tx + 5, th + 6, z + 0.3), (tx, th + 8.5, z + 0.3)], '#efe4cc')
        x += bw + 0.4 + 2 * r.random()
    hang(mb.obj('rome'))
    # cypress trees in front of the town
    mb = bd.MB()
    for i in range(26):
        tx = -230 + 18 * i + 6 * r.random()
        h = 7 + 5 * r.random()
        mb.face([(tx - 1.2, 0, -140), (tx + 1.2, 0, -140), (tx + 0.9, h * 0.6, -140), (tx, h, -140), (tx - 0.9, h * 0.6, -140)], '#5f8a4a')
    hang(mb.obj('cypress'))
    sky = dict(sun=bd._sun(), clouds=bd._clouds()[:3])
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky


# ---------------------------------------------------------------- the Colosseum ring
def build_ring():
    import backdrop as bd
    P, treads = _profile()
    mats = [toon(C['tread'], name='tread'), toon(C['riser'], name='riser'), toon(C['facade'], tex=TEX('plaster'), name='facade'),
            toon(C['facTop'], name='facTop'), toon(C['cut'], tex=TEX('plaster'), name='section')]
    N = 160
    bm = bmesh.new()
    rings = []
    for i in range(N):
        th = 2 * math.pi * i / N
        rings.append([bm.verts.new(ring_pt(s, y, th)) for s, y in P])
    n = len(P)
    for i in range(N):
        a, b = rings[i], rings[(i + 1) % N]
        for k in range(n):
            k2 = (k + 1) % n
            f = bm.faces.new((a[k], b[k], b[k2], a[k2]))
            (s0, y0), (s1, y1) = P[k], P[k2]
            if k == n - 2:                       # outer facade
                f.material_index = 2
            elif abs(y1 - y0) < 1e-6:            # treads, walks and tops
                f.material_index = 3 if s0 > 0.9 else 0
            else:
                f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=(0, 0, ZCUT), plane_no=(0, 0, 1), clear_outer=True)
    bnd = [e for e in bm.edges if e.is_boundary]
    res = bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
    for f in res['faces']:
        f.material_index = 4
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ring = kit._bm_obj('ring', bm, mats)
    # vaulted corridors drawn on the two sections
    mb = bd.MB()
    zf = ZCUT + 0.03

    def vault(s0, s1, y0, y1, sg):
        x0, x1 = sg * x_at_cut(s0), sg * x_at_cut(s1)
        if x0 > x1:
            x0, x1 = x1, x0
        rr = (x1 - x0) / 2
        yc = y1 - rr
        pts = [(x0, y0)] + [(x0 + rr - rr * math.cos(math.pi * i / 12), yc + rr * math.sin(math.pi * i / 12)) for i in range(13)] + [(x1, y0)]
        ink = [(x - 0.07 if x < (x0 + x1) / 2 else x + 0.07, y - 0.07 if y == y0 else y + 0.07 * (y > yc)) for x, y in pts]
        mb.face([(x, y, zf) for x, y in ink], INK)
        mb.face([(x, y, zf + 0.004) for x, y in pts], C['vault'])
    for sg in (-1, 1):
        vault(0.86, 0.96, 0.12, 3.9, sg)
        vault(0.86, 0.96, 5.3, 8.7, sg)
        vault(0.86, 0.96, 9.8, 12.6, sg)
        vault(0.66, 0.76, 0.12, 3.4, sg)
        vault(0.66, 0.76, 4.4, 7.4, sg)
        vault(0.40, 0.50, 0.12, 3.0, sg)
    no_shadow(mb.obj('vaults'))
    return ring, treads


def _arch_pts(w, v0, v1, n=10):
    r = w / 2
    vc = v1 - r
    return [(-r, v0)] + [(-r * math.cos(math.pi * i / n), vc + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(r, v0)]


def _on_wall(th, off, pts, s=1.0):
    """2D (u along the wall, v up) -> 3D points on the outer wall at angle th, `off` out from it."""
    a, b = A(s), B(s)
    c, sn = math.cos(th), math.sin(th)
    t = (-a * sn, b * c)
    lt = math.hypot(*t)
    t = (t[0] / lt, t[1] / lt)
    px, _, pz = ring_pt(s, 0, th, off)
    return [(px + u * t[0], v, pz + u * t[1]) for u, v in pts]


NA = 80
DOOR = 41                               # the one open door at th = pi (left flank)


def arch_th(k):
    return 2 * math.pi * k / NA


def build_facade():
    """Arches, bands and attic windows on the outer wall; the ground-floor doorways as separate pieces."""
    import backdrop as bd
    mb = bd.MB()
    for k in range(NA):
        th = arch_th(k) + math.pi / NA
        if not kept(th, 1.0, 0.7):
            continue
        for v0, v1, w in ((4.9, 8.4, 0.9), (9.4, 12.6, 0.85)):
            pts = _arch_pts(w, v0, v1)
            ink = _arch_pts(w + 0.14, v0 - 0.07, v1 + 0.07)
            mb.face(_on_wall(th, 0.04, ink), INK)
            mb.face(_on_wall(th, 0.05, pts), C['arch'])
        if k % 2 == 0:
            sq = [(-0.25, 13.7), (0.25, 13.7), (0.25, 14.3), (-0.25, 14.3)]
            mb.face(_on_wall(th, 0.04, [(u * 1.3, 13.7 + (v - 13.7) * 1.25 - 0.04) for u, v in sq]), INK)
            mb.face(_on_wall(th, 0.05, sq), C['arch'])
    # bands between the storeys, following the wall
    ths = [t for t in (2 * math.pi * i / 320 for i in range(321)) if kept(t, 1.0, 0.1)]
    for y in (4.45, 8.95, 13.1):
        for t0, t1 in zip(ths, ths[1:]):
            if t1 - t0 > 0.1:
                continue
            p = [ring_pt(1.0, y - 0.18, t0, 0.045), ring_pt(1.0, y - 0.18, t1, 0.045), ring_pt(1.0, y + 0.18, t1, 0.045), ring_pt(1.0, y + 0.18, t0, 0.045)]
            mb.face(p, C['band'])
    fac = no_shadow(mb.obj('facade_arches'))
    # ground-floor doorways: dark openings (always), wall-coloured panels that close them for the jam
    doors, panels = {}, {}
    for k in range(NA):
        th = arch_th(k) + math.pi / NA
        if not kept(th, 1.0, 0.7):
            continue
        mb = bd.MB()
        pts = _arch_pts(0.95, 0.0, 3.9)
        ink = _arch_pts(1.09, -0.05, 3.97)
        mb.face(_on_wall(th, 0.04, ink), INK)
        mb.face(_on_wall(th, 0.05, pts), C['archIn'])
        doors[k] = mb
        if k != DOOR:
            pm = bd.MB()
            pm.face(_on_wall(th, 0.07, _arch_pts(1.0, 0.0, 3.92)), C['panel'])
            pm.face(_on_wall(th, 0.075, [(-0.35, 0.3), (0.35, 0.3), (0.35, 0.42), (-0.35, 0.42)]), C['band'])
            panels[k] = pm
    dobj = {}
    for k, m in doors.items():
        dobj[k] = no_shadow(m.obj(f'door{k}'))
    # merge the doorways into one mesh except the highlighted one
    keep_k = DOOR + 2
    others = [o for k, o in dobj.items() if k != keep_k]
    doors_all = join(*others, name='doors')
    no_shadow(doors_all)
    pobj = {k: no_shadow(m.obj(f'panel{k}')) for k, m in panels.items()}
    hm = bd.MB()
    th = arch_th(keep_k) + math.pi / NA
    hm.face(_on_wall(th, 0.09, _arch_pts(1.6, -0.1, 4.45)), INK)
    hm.face(_on_wall(th, 0.095, _arch_pts(1.45, -0.05, 4.35)), toon('#ffd23f', flat=True, name='hilite'))
    hm.face(_on_wall(th, 0.1, _arch_pts(1.09, -0.05, 3.97)), INK)
    hm.face(_on_wall(th, 0.105, _arch_pts(0.95, 0.0, 3.9)), C['archIn'])
    hil = no_shadow(hm.obj('hilite'))
    return dict(facade=fac, doors=doors_all, mine=dobj[keep_k], mine_k=keep_k, panels=pobj, hilite=hil, mine_th=th)


GATE = math.pi + 0.75                 # the arena gate, on the podium wall back left


def build_gate():
    """The arena gate on the left end of the podium wall (seen from inside)."""
    import backdrop as bd
    mb = bd.MB()
    th = GATE
    # the inner wall's normal points into the arena: use s = 0 and a negative offset
    pts = _arch_pts(2.4, 0.02, 2.25)
    ink = _arch_pts(2.6, 0.0, 2.35)
    mb.face(_on_wall(th, -0.04, ink, s=0.0), INK)
    mb.face(_on_wall(th, -0.05, pts, s=0.0), C['tunnel'])
    for u in (-0.75, -0.25, 0.25, 0.75):         # a raised portcullis line at the top
        mb.face(_on_wall(th, -0.06, [(u - 0.05, 1.6), (u + 0.05, 1.6), (u + 0.05, 2.1), (u - 0.05, 2.1)], s=0.0), '#8a6a44')
    return no_shadow(mb.obj('gate'))


# ---------------------------------------------------------------- the crowd on the tiers
CROWD_COLS = ('#5b8fd6', '#e0526b', '#f08a24', '#7cc05c', '#f6e7bd', '#9b6fd0', '#e8c547', '#ffffff', '#3fa7a0')


def build_crowd(treads):
    import backdrop as bd
    r = random.Random(4)
    skinM = toon(C['skin'], name='crowdSkin')
    robeM = {c: toon(c, name='robe' + c) for c in CROWD_COLS}
    zones = [bd.SB(t=0.035) for _ in range(3)]
    for s0, s1, y, zone in treads:
        s = s0 + 0.55 * (s1 - s0)
        a, b = A(s), B(s)
        per = 2 * math.pi * math.sqrt((a * a + b * b) / 2)
        n = int(per / 0.62)
        for i in range(n):
            th = 2 * math.pi * (i + 0.5 * r.random()) / n
            if not kept(th, s, 0.45):
                continue
            if r.random() < 0.08:
                continue
            x, _, z = ring_pt(s, y, th)
            sb = zones[zone]
            sb.bun(0.24, 0.42, 0.2, robeM[r.choice(CROWD_COLS)], at=(x, y + 0.0, z), seg=8, ry=-th)
            sb.lathe([(0, -1), (0.6, -0.8), (1, 0), (0.6, 0.8), (0, 1)], skinM, seg=8, at=(x, y + 0.66, z), sc=(0.17, 0.17, 0.17))
    objs = [sb.obj(f'crowd{i}') for i, sb in enumerate(zones)]
    return objs, skinM


# ---------------------------------------------------------------- the hypogeum
def build_hypogeum():
    import backdrop as bd
    H = {}
    wallM = toon(C['room'], tex=TEX('bricks'), name='roomWall')
    floorM = toon(C['roomFloor'], tex=TEX('soil'), name='roomFloor')
    sideM = toon(C['roomSide'], tex=TEX('bricks'), name='roomSide')
    H['mats'] = (wallM, floorM, sideM)
    xs = breaks((RX0, RX1, 0.5))
    ys = breaks((RY0, RY1, 0.5))
    zs = breaks((RZ, CUT, 0.5))
    H['back'] = sheet(xs, ys, lambda x, y: (x, y, RZ), wallM, uv=lambda x, y: (x / 4, y / 4))
    H['floor'] = sheet(xs, zs, lambda x, z: (x, RY0, z), floorM, uv=lambda x, z: (x / 5, z / 5))
    H['left'] = sheet(zs, ys, lambda z, y: (RX0, y, z), sideM, uv=lambda z, y: (z / 4, y / 4))
    H['right'] = sheet(zs, ys, lambda z, y: (RX1, y, z), sideM, uv=lambda z, y: (z / 4, y / 4))
    xc = breaks((RX0, RX1, 0.5), extra=(TD[0], TD[1]))
    zc = breaks((RZ, CUT, 0.5), extra=(TD[2], TD[3]))
    H['ceil'] = sheet(xc, zc, lambda x, z: (x, RY1, z), sideM, solid=lambda x, z: not (TD[0] < x < TD[1] and TD[2] < z < TD[3]))
    # a plug of soil that hides the room until it is dug (no ink line, same texture as the face)
    pm = toon(C['soil'], tex=TEX('soil'), flat=True, name='soilFace')
    cxr, cyr = (RX0 + RX1) / 2, (RY0 + RY1) / 2
    plug = no_shadow(no_line(sheet(breaks((RX0 - 0.1, RX1 + 0.1, 0.5)), breaks((RY0 - 0.1, RY1 + 0.04, 0.3)),
                                   lambda x, y: (x - cxr, y - cyr, 0.0), pm, uv=lambda x, y: (x / 8, y / 8))))
    plug.location = (cxr, cyr, CUT + 0.02)
    H['plug'] = plug
    # the short shaft through the floor slab
    x0, x1, z0, z1 = TD
    shM = toon(C['wood2'], name='shaft')
    H['shaft'] = group(poly([(x0, RY1, z0), (x1, RY1, z0), (x1, 0, z0), (x0, 0, z0)], shM),
                       poly([(x0, RY1, z1), (x0, 0, z1), (x1, 0, z1), (x1, RY1, z1)], shM),
                       poly([(x0, RY1, z0), (x0, 0, z0), (x0, 0, z1), (x0, RY1, z1)], shM),
                       poly([(x1, RY1, z0), (x1, RY1, z1), (x1, 0, z1), (x1, 0, z0)], shM), name='shaft')
    # tunnels, cage fronts and torches on the back wall
    mb = bd.MB()
    zf = RZ + 0.03
    for tx, w, h in ((-5.6, 1.6, 2.8), (-1.4, 1.5, 2.6), (5.8, 1.3, 2.6)):
        ink = _arch_pts(w + 0.16, RY0 + 0.02, RY0 + h + 0.08)
        mb.face([(tx + u, v, zf) for u, v in ink], INK)
        mb.face([(tx + u, v, zf + 0.004) for u, v in _arch_pts(w, RY0 + 0.02, RY0 + h)], C['tunnel'])
    # a row of small cages high on the wall (stacked pens)
    for cx_ in (-3.4, -0.2, 3.0):
        y0 = -3.0
        mb.face([(cx_ - 0.9, y0, zf), (cx_ + 0.9, y0, zf), (cx_ + 0.9, y0 + 1.5, zf), (cx_ - 0.9, y0 + 1.5, zf)], INK)
        mb.face([(cx_ - 0.82, y0 + 0.08, zf + 0.004), (cx_ + 0.82, y0 + 0.08, zf + 0.004), (cx_ + 0.82, y0 + 1.42, zf + 0.004), (cx_ - 0.82, y0 + 1.42, zf + 0.004)], C['tunnel'])
        for j in range(6):
            bx = cx_ - 0.7 + 0.28 * j
            mb.face([(bx - 0.04, y0 + 0.08, zf + 0.012), (bx + 0.04, y0 + 0.08, zf + 0.012), (bx + 0.04, y0 + 1.42, zf + 0.012), (bx - 0.04, y0 + 1.42, zf + 0.012)], C['wood'])
    # torches
    for tx in (-3.6, 3.6):
        mb.face([(tx - 0.08, -4.4, zf), (tx + 0.08, -4.4, zf), (tx + 0.08, -3.7, zf), (tx - 0.08, -3.7, zf)], C['wood2'])
    no_shadow(mb.obj('backwall_art'))
    tor = bd.MB()
    for tx in (-3.6, 3.6):
        tor.oval(tx, -3.4, zf + 0.02, 0.24, 0.36, bd.glow(C['flame'], 'ep10_flame'), seg=14)
        tor.oval(tx, -3.45, zf + 0.025, 0.12, 0.2, bd.glow(C['flame2'], 'ep10_flame2'), seg=12)
    H['torches'] = no_shadow(tor.obj('torches'))
    # glowing eyes in the dark tunnels and pens (pairs)
    eM = bd.glow(C['eye'], 'ep10_eye')
    pM = toon('#1a120c', flat=True, name='pupil')
    H['eyes'] = []
    for ex, ey in ((-5.8, -5.2), (-5.2, -4.6), (-1.6, -5.0), (5.7, -5.3), (-3.4, -2.3), (3.0, -2.4), (-0.2, -2.2)):
        e = bd.MB()
        for dx in (-0.17, 0.17):
            e.oval(ex + dx, ey, zf + 0.03, 0.12, 0.09, eM, seg=12)
            e.oval(ex + dx, ey, zf + 0.035, 0.035, 0.07, pM, seg=8)
        o = no_shadow(e.obj('eyes'))
        o['p'] = (ex, ey)
        H['eyes'].append(o)
    return H


def cage(w, h, d, woodM, barM, open_side=None):
    parts = [at(box(w + 0.1, 0.14, d + 0.1, [woodM]), 0, 0.07, 0), at(box(w + 0.1, 0.14, d + 0.1, [woodM]), 0, h - 0.07, 0)]
    for sx in (-1, 1):
        for sz in (-1, 1):
            parts.append(at(box(0.14, h, 0.14, [woodM]), sx * w / 2, h / 2, sz * d / 2))
    nb = 5
    for i in range(nb):
        u = -w / 2 + w * (i + 1) / (nb + 1)
        for sz in (-1, 1):
            parts.append(at(cyl(0.035, 0.035, h - 0.26, barM, seg=6), u, h / 2, sz * d / 2))
    for i in range(3):
        u = -d / 2 + d * (i + 1) / 4
        if open_side != 1:
            parts.append(at(cyl(0.035, 0.035, h - 0.26, barM, seg=6), w / 2, h / 2, u))
        if open_side != -1:
            parts.append(at(cyl(0.035, 0.035, h - 0.26, barM, seg=6), -w / 2, h / 2, u))
    return join(*parts, name='cage')


def build_lift():
    L = {}
    woodM, barM = toon(C['wood'], name='wood'), toon(C['steel'], name='bars')
    body = cage(LW, LH, LD, woodM, barM, open_side=-1)
    door = join(*[at(cyl(0.035, 0.035, LH - 0.26, barM, seg=6), 0, LH / 2, -LD / 2 + LD * (i + 1) / 4) for i in range(3)],
                at(box(0.08, 0.1, LD, [woodM]), 0, LH * 0.5, 0), name='liftDoor')
    door.location = (-LW / 2, 0, 0)
    L['door'] = door
    L['cage'] = group(body, door, name='liftCage')
    # guide posts, pulleys, and the capstan
    w2 = toon(C['wood2'], name='wood2')
    posts = [at(box(0.18, RY1 - RY0 + 0.1, 0.18, [w2]), x, (RY0 + RY1) / 2, LZ) for x in (LX - LW / 2 - 0.2, LX + LW / 2 + 0.2)]
    pul = [at(cyl(0.22, 0.22, 0.12, toon(C['steel'], name='pulley'), seg=14), x, RY1 - 0.35, LZ + 0.16, rot=(math.pi / 2, 0, 0)) for x in (LX - LW / 2 - 0.2, LX + LW / 2 + 0.2)]
    L['posts'] = group(*posts, *pul, name='posts')
    drum = at(cyl(0.3, 0.3, 2.3, w2, seg=16), 0, 1.15, 0)
    cap = at(cyl(0.42, 0.42, 0.16, woodM, seg=16), 0, 2.35, 0)
    bars = [at(box(2 * CR, 0.12, 0.12, [woodM]), 0, 1.05, 0, rot=(0, a, 0)) for a in (0, math.pi / 4, math.pi / 2, 3 * math.pi / 4)]
    rim = tube([(CR * math.cos(2 * math.pi * i / 24), 1.05, CR * math.sin(2 * math.pi * i / 24)) for i in range(25)], 0.08, woodM, steps=48, seg=8)
    L['capstan'] = join(drum, cap, *bars, rim, name='capstan')
    L['capstan'].location = (CX, RY0, CZ)
    ropeM = toon(C['rope'], name='rope')
    L['ropes'] = [cyl(0.045, 0.045, 1.0, ropeM, seg=6) for _ in range(2)]     # pulley -> cage, scaled per frame
    for o in L['ropes']:
        o.data.transform(__import__('mathutils').Matrix.Translation((0, -0.5, 0)))   # origin at the top
    # rope from the right pulley down to the drum (fixed)
    p0 = (LX + LW / 2 + 0.2 + 0.2, RY1 - 0.35, LZ + 0.16)
    p1 = (CX - 0.38, RY0 + 2.2, CZ)
    L['drumRope'] = tube([p0, p1], 0.045, ropeM, steps=2, seg=6)
    # trapdoor flap, hinged at its back edge
    x0, x1, z0, z1 = TD
    flap = at(box(x1 - x0 + 0.12, 0.1, z1 - z0 + 0.1, [toon(C['wood'], tex=TEX('sticks'), name='flap')]), 0, 0.0, (z1 - z0) / 2)
    hinge = group(flap, name='trapdoor')
    hinge.location = ((x0 + x1) / 2, 0.06, z0 - 0.02)
    L['flap'] = hinge
    return L


# ---------------------------------------------------------------- the lion and the bear
def make_lion():
    import animals as an
    an.PAL.update(lion='#e8a64c', lion2='#f8dca6', lionDark='#b5712c')
    an.SPECS['lion'] = dict(body='lion', light='lion2', dark='lionDark', L=1.9, hb=1.42, r=0.5, chest=0.6, head=0.48, snout=0.4, neck=0.38,
                            L1=0.5, L2=0.52, legr=0.16, paw=0.17, ears='round', tail='bushy', hump=0.0)
    v = an.Visitor('lion')
    hr = 0.48
    mM = toon('#a8541e', name='mane')
    parts = [at(ball(hr * 1.05, mM, sx=0.45, sy=1.0, sz=1.0, seg=20), -hr * 0.45, hr * 0.02, 0)]
    for i in range(12):
        a = 2 * math.pi * i / 12
        parts.append(at(ball(hr * 0.42, mM, sx=0.6, seg=12), -hr * 0.3, hr * 0.02 + hr * 1.0 * math.cos(a), hr * 1.0 * math.sin(a)))
    mane = join(*parts, name='mane')
    mane.parent = v.head
    return v


def make_bear():
    import animals as an
    return an.Visitor('bear')


def make_pawn(col, r):
    bM = toon(col, name='pawn' + col)
    sM = toon(C['skin'], name='pawnSkin')
    body = at(capsule(0.22, 0.32, bM, seg=10), 0, 0.42, 0)
    head = at(ball(0.18, sM, seg=12), 0, 0.98, 0)
    return join(body, head, name='pawn')


# ---------------------------------------------------------------- the velarium
def build_velarium():
    """Cloth panels from the pole tops on the rim to an inner rope ring; a shape key slides them open."""
    from mathutils import Vector
    ths = [math.radians(a) for a in range(168, 374, 8)]
    ths = [t for t in ths if kept(t, 0.965, 0.3)]
    S = 0.965
    rim = lambda th: Vector((A(S) * math.cos(th), 17.0, Z0 + B(S) * math.sin(th)))
    inner = lambda th: Vector((7.4 * math.cos(th), 12.6, Z0 + 4.5 * math.sin(th)))
    NU = 6
    m1, m2 = toon(C['cloth1'], name='cloth1'), toon(C['cloth2'], name='cloth2')

    def panel_pt(th, u):
        p = rim(th).lerp(inner(th), u)
        p.y -= 0.7 * math.sin(math.pi * u)
        return p
    bm = bmesh.new()
    open_co, shut_co = [], []
    for k, (t0, t1) in enumerate(zip(ths, ths[1:])):
        grid = []
        for j in range(NU + 1):
            u = j / NU
            row = []
            for t in (t0, t1):
                p = panel_pt(t, u)
                q = panel_pt(t, 0.03 * u)
                row.append(bm.verts.new(p))
                open_co.append(p)
                shut_co.append(q)
            grid.append(row)
        for j in range(NU):
            f = bm.faces.new((grid[j][0], grid[j][1], grid[j + 1][1], grid[j + 1][0]))
            f.material_index = k % 2
    me = bpy.data.meshes.new('velarium')
    bm.to_mesh(me)
    bm.free()
    o = kit._obj('velarium', me, [m1, m2])
    for v, q in zip(me.vertices, shut_co):
        v.co = q
    o.shape_key_add(name='Basis')
    sk = o.shape_key_add(name='open')
    for d, p in zip(sk.data, open_co):
        d.co = p
    # ropes from the pole tops to the inner ring (a second shape key mesh)
    rm = toon(C['rope'], name='vrope')
    bm = bmesh.new()
    r_open, r_shut = [], []
    for t in ths:
        a, b = rim(t) + Vector((0, 0.3, 0)), inner(t)
        d = (b - a).normalized()
        side = d.cross(Vector((0, 1, 0))).normalized() * 0.06
        up = Vector((0, 0.06, 0))
        quad = []
        for p, pr in ((a, a), (b, a + (b - a) * 0.02)):
            for o2 in (side, up, -side, -up):
                quad.append((p + o2, pr + o2))
        vs = [bm.verts.new(p) for p, _ in quad]
        for p, q in quad:
            r_open.append(p)
            r_shut.append(q)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((vs[i], vs[j], vs[4 + j], vs[4 + i]))
    me = bpy.data.meshes.new('vropes')
    bm.to_mesh(me)
    bm.free()
    ro = kit._obj('vropes', me, [rm], line=False)
    for v, q in zip(me.vertices, r_shut):
        v.co = q
    ro.shape_key_add(name='Basis')
    sk = ro.shape_key_add(name='open')
    for d, p in zip(sk.data, r_open):
        d.co = p
    # the poles (always there)
    pM = toon(C['pole'], name='pole')
    poles = [at(cyl(0.09, 0.11, 3.2, pM, seg=6), A(S) * math.cos(t), 16.2, Z0 + B(S) * math.sin(t)) for t in ths]
    pj = join(*poles, name='poles')
    return o, ro, pj


# ================================================================ the episode
def camz(cx, cy, cz, w, tilt, side):
    """cam() aimed at a point cz deep instead of on the cutaway plane."""
    p, l, fov = cam(cx, cy, w, tilt, side)
    dz = cz - CUT
    return (p[0], p[1], p[2] + dz), (l[0], l[1], l[2] + dz), fov


def build(T, duration):
    LOOP = T('loop')

    rig = CameraRig()
    key = rig.key
    HOOK = cam(0.0, 4.5, 34, 24)
    key(0, 0.01, HOOK)
    key(T('boring', 'lion') - 0.3, 1.2, cam(-3.5, 1.5, 17, 24))
    key(T('under', 'dig') - 0.3, 1.3, cam(0.0, -5.0, 18, 10))
    key(T('lift', 'men') - 0.5, 1.2, cam(2.6, -5.5, 13, 10))
    key(T('lift', 'trapdoor') - 0.4, 1.0, cam(2.0, -3.0, 15, 13))
    key(T('t_lift') - 0.2, 1.3, cam(0.0, 0.5, 24, 16))
    key(T('sun') - 0.1, 1.3, cam(0.0, 10.0, 30, 14))
    key(T('roof', 'sailors') - 0.4, 1.3, cam(0.0, 9.5, 44, 24))
    key(T('exit', 'fifty') - 0.3, 1.4, camz(-20.5, 3.5, 1.0, 15, 10, -1.25))
    key(T('doors', 'eighty') - 0.3, 1.3, camz(-18.0, 5.5, -1.0, 24, 12, -1.0))
    key(T('t_doors') - 0.1, 1.3, camz(-12.0, 6.5, 0.0, 36, 14, -0.6))
    key(T('payoff', 'crowd') - 0.3, 1.4, cam(0.0, 7.0, 46, 18))
    key(T('reframe') - 0.1, 1.4, cam(0.0, 6.0, 40, 16))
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
        print('[ep010] far scenery not used:', repr(e))
    ring, treads = build_ring()
    F = build_facade()
    gate = build_gate()
    crowd, skinM = build_crowd(treads)
    H = build_hypogeum()
    L = build_lift()
    vel, vropes, poles = build_velarium()
    lion = make_lion()
    bear = make_bear()
    bcage = cage(2.3, 2.0, 1.7, toon(C['wood'], name='wood'), toon(C['steel'], name='bars'))
    bcage.location = (-4.3, RY0 + 0.02, CUT - 1.9)
    import figures
    saved = dict(figures.PAL)
    figures.PAL.update(robe='#c9423a', trim='#f2c94c', turban='#c9cdd3', turban2='#b0b5bc', trouser='#6d4a35')
    glad = [figures.make_man()]
    figures.PAL.update(saved)
    figures.PAL.update(robe='#3f6fb0', trim='#f2c94c', turban='#c9cdd3', turban2='#b0b5bc', trouser='#6d4a35')
    glad.append(figures.make_man())
    figures.PAL.update(saved)
    figures.PAL.update(robe='#a5794d', trim='#f6e7bd', turban='#f6e7bd', turban2='#eadbb0', trouser='#6d4a35')
    workers = [figures.make_man() for _ in range(2)]
    figures.PAL.update(saved)
    r = random.Random(12)
    pawns = [make_pawn(r.choice(CROWD_COLS), r) for _ in range(22)]

    def place(m, x, y, z, face, s):
        m.root.location = (x, y, z)
        rot(m.root, 0, face, 0)
        scale(m.root, s)

    # crowd jam at the one door, and the streams out of the arches
    rj = random.Random(3)
    door_th = arch_th(DOOR) + math.pi / NA
    jam = [(rj.uniform(-1.3, 1.3), rj.uniform(0.3, 1.8), rj.random()) for _ in pawns]
    stream_k = [k for k in range(NA) if kept(arch_th(k) + math.pi / NA, 1.0, 0.7)]
    rs = random.Random(8)
    streams = [(rs.choice(stream_k), rs.random(), rs.uniform(-0.25, 0.25)) for _ in pawns]
    panel_ks = sorted(F['panels'].keys(), key=lambda k: abs((arch_th(k) - door_th + math.pi) % (2 * math.pi) - math.pi))

    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = 1 - ramp(t, LOOP, 0.3, ease.in_)
        back = ramp(t, LOOP, 0.4)                      # things that were there at frame 0 come back
        # ---------- sky: bright day, then the baking sun, then the shade
        hot = win(t, T('sun', 'roman') - 0.6, T('roof', 'cloth') + 0.4, 0.8, 1.0)
        sky(mix_hex('#8ed0f4', '#f2b25a', hot), mix_hex('#e6f6fc', '#ffe6a8', hot))
        tint('#ffd9a0', hot * 0.22)
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 55
            sc_ = 1 + 0.9 * hot
            sky_['sun'].scale = (sc_, sc_, sc_)
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.4 + i * 0.15)
        set_color(skinM, mix_hex(C['skin'], C['hot'], win(t, T('sun', 'start') - 0.3, T('roof', 'roof') + 0.3, 0.6, 0.8)))

        # ---------- the crowd: cheering at the fight, leaving at the payoff
        cheer = win(t, T('hook', 'fight') - 0.2, T('boring') + 0.2, 0.3, 0.4) + win(t, T('t_lift', 'surprise') - 0.1, T('sun') + 0.4, 0.2, 0.4)
        for i, o in enumerate(crowd):
            gone = T('payoff', 'crowd') + 0.5 * (2 - i) < t < T('reframe', 'giant') + 0.15 * i
            o.location = (0, max(0.0, 0.18 * cheer * math.sin(t * 13 + i * 2.1)), 0)
            show(o, not gone)

        # ---------- gladiators at the start (and back for the loop)
        for j, m in enumerate(glad):
            k_ = max(1 - ramp(t, T('boring', 'lion') - 0.3, 0.25, ease.in_), pop(t, LOOP, 0.3))
            if k_ > 0.002:
                place(m, -1.6 + 3.2 * j, 0.03, Z0 + 1.0, math.pi / 2 if j == 0 else -math.pi / 2, 0.85 * k_)
                m.pose('stir', t * 1.3 + j * 0.5)
            else:
                scale(m.root, 0)

        # ---------- the lion: through the gate (boring), in the lift cage, out of the trapdoor
        lt0 = T('boring', 'lion') - 0.1
        cage_y = RY0 + 0.05
        u1 = ramp(t, T('lift', 'ropes') - 0.1, T('lift', 'trapdoor') - T('lift', 'ropes') + 0.5, ease.inOut)
        u2 = ramp(t, T('lift', 'opens') + 0.1, 0.9, ease.out)
        cage_y = lerp(RY0 + 0.05, -2.45, u1)
        cage_y = lerp(cage_y, 0.03, u2)
        cage_y = lerp(cage_y, RY0 + 0.05, ramp(t, T('sun', 'fifty'), 1.6))
        if live < 0.99:
            cage_y = lerp(RY0 + 0.05, cage_y, live)
        if lt0 < t < T('under') + 0.3:
            k_ = pop(t, lt0, 0.35) * (1 - ramp(t, T('under') - 0.1, 0.3, ease.in_))
            gx, _, gz = ring_pt(0.0, 0.0, GATE, -0.5)
            dx, dz = -1.0 - gx, Z0 + 1.5 - gz
            dl = math.hypot(dx, dz)
            w_ = min(dl, 1.25 * max(0.0, t - lt0))
            lion.root.location = (gx + dx / dl * w_, 0.03, gz + dz / dl * w_)
            rot(lion.root, 0, math.atan2(-dz, dx), 0)
            scale(lion.root, 0.85 * k_) if k_ > 0.002 else scale(lion.root, 0)
            lion.pose('walk', t)
        elif T('under', 'cages') - 0.1 < t < LOOP + 0.3:
            leap = ramp(t, T('t_lift', 'surprise') - 0.2, 0.7, ease.lin)
            if leap <= 0:
                k_ = pop(t, T('under', 'cages') - 0.1, 0.35)
                lion.root.location = (LX, cage_y + 0.14, LZ)
                rot(lion.root, 0, math.pi, 0)
                scale(lion.root, 0.5 * k_)
                lion.pose('idle', t)
            else:
                x = lerp(LX, LX - 3.6, leap)
                y = 0.03 + 2.2 * math.sin(math.pi * leap) + (cage_y + 0.14 - 0.03) * (1 - leap)
                lion.root.location = (x, y, LZ - 0.4 * leap)
                rot(lion.root, 0, math.pi, 0)
                gone = ramp(t, T('sun', 'fifty') - 0.2, 0.3, ease.in_)
                s_ = (0.5 + 0.35 * min(1.0, leap * 1.6)) * (1 - gone)
                scale(lion.root, s_) if s_ > 0.002 else scale(lion.root, 0)
                if leap < 1:
                    lion.pose('walk', t * 2)
                else:
                    lion.pose('stand', t, k=win(t, T('t_lift', 'surprise') + 0.5, T('sun') + 0.2, 0.25, 0.3))
        else:
            scale(lion.root, 0)

        # ---------- the hypogeum: dug out, filled, dark
        dug = pop(t, T('under', 'dig') - 0.1, 0.4) * live
        dark = win(t, T('under', 'hidden') - 0.2, T('lift', 'then') + 0.2, 0.5, 0.6)
        wallM, floorM, sideM = H['mats']
        for m_, c in zip(H['mats'], (C['room'], C['roomFloor'], C['roomSide'])):
            set_color(m_, mix_hex(c, '#3a2c22', dark * 0.75))
        for i, e in enumerate(H['eyes']):
            k_ = pop_win(t, T('under', 'animals') - 0.2 + 0.12 * i, T('lift', 'men'), 0.3)
            blink = 0.15 if (t * 1.7 + i * 0.37) % 2.3 < 0.12 else 1.0
            if k_ > 0.002:
                ex, ey = e['p']
                e.location = (ex * (1 - k_), ey * (1 - k_ * blink), 0)
                e.scale = (k_, k_ * blink, 1)
                show(e, True)
            else:
                show(e, False)
        # the room is closed by a soil plug until it is dug
        op = ramp(t, T('under', 'dig') - 0.1, 0.5, ease.out) * live
        scale(H['plug'], 1 - op) if op < 0.998 else scale(H['plug'], 0)
        # bear in its cage
        bk = pop(t, T('under', 'cages') - 0.1, 0.35) * live
        scale(bcage, bk) if bk > 0.002 else scale(bcage, 0)
        if bk > 0.002:
            bear.root.location = (-4.3, RY0 + 0.16, CUT - 1.9)
            rot(bear.root, 0, 0, 0)
            scale(bear.root, 0.5 * bk)
            bear.pose('idle' if t < T('under', 'animals') else 'shake', t)
        else:
            scale(bear.root, 0)
        # the lift
        lk = pop(t, T('under', 'cages') - 0.1, 0.35) * live
        if lk > 0.002:
            L['cage'].location = (LX, cage_y, LZ)
            scale(L['cage'], lk)
        else:
            scale(L['cage'], 0)
        dk = ramp(t, T('t_lift', 'surprise') - 0.45, 0.3)
        L['door'].rotation_euler = (0, 0, 0)
        L['door'].location = (-LW / 2, LH * 0.9 * dk, 0)
        pk = pop(t, T('lift', 'build') - 0.1, 0.4) * live
        for o in (L['posts'], L['drumRope']):
            scale(o, pk) if pk > 0.002 else scale(o, 0)
        ck = pop(t, T('lift', 'giant') - 0.3, 0.4) * live
        spin = ramp(t, T('lift', 'push') - 0.1, 0.1) * (1 - ramp(t, T('lift', 'opens') + 0.6, 0.4))
        phi_t = 0.85 * max(0.0, min(t, T('lift', 'opens') + 0.8) - T('lift', 'push') + 0.1)
        if ck > 0.002:
            L['capstan'].location = (CX, RY0, CZ)
            rot(L['capstan'], 0, -phi_t, 0)
            scale(L['capstan'], ck)
        else:
            scale(L['capstan'], 0)
        for i, o in enumerate(L['ropes']):
            x = LX - LW / 2 - 0.2 if i == 0 else LX + LW / 2 + 0.2
            top = RY1 - 0.35
            cy = cage_y + LH
            ln = top - cy
            if pk > 0.1 and lk > 0.1 and ln > 0.05:
                o.location = (x + (0.13 if i == 0 else -0.13), top, LZ)
                scale(o, 1, ln, 1)
            else:
                scale(o, 0)
        fl = ramp(t, T('lift', 'opens') - 0.25, 0.45, ease.out) * (1 - ramp(t, T('sun', 'fifty') + 1.0, 0.6))
        L['flap'].rotation_euler = (-1.75 * fl, 0, 0)
        # workers: walk the capstan, later haul the velarium ropes on the rim
        for j, m in enumerate(workers):
            wk = pop_win(t, T('lift', 'men') - 0.1 + 0.15 * j, T('t_lift', 'lift'), 0.3) * live
            rk = pop_win(t, T('roof', 'sailors') - 0.1 + 0.15 * j, T('exit'), 0.3)
            if wk > 0.002:
                phi = phi_t + math.pi * j + 0.5
                place(m, CX + CR * math.cos(phi) * 1.12, RY0 + 0.02, CZ + CR * math.sin(phi) * 1.12, -phi, 0.72 * wk)
                if spin > 0.5:
                    m.pose('walk', t)
                else:
                    m.pose('idle', t + j)
            elif rk > 0.002:
                sg = -1 if j == 0 else 1
                xw = sg * (x_at_cut(0.965) - 0.1)
                place(m, xw, 15.02, CUT - 0.9, -sg * math.pi / 2, 0.9 * rk)
                m.pose('dig', t + j * 0.4)
            else:
                scale(m.root, 0)

        # ---------- the velarium
        rope_k = ramp(t, T('roof', 'climb') + 0.2, 1.2) * (1 - ramp(t, T('payoff', 'crowd') - 0.2, 0.8)) * live
        cloth_k = ramp(t, T('roof', 'pull') - 0.1, T('roof', 'sky') - T('roof', 'pull') + 0.2, ease.inOut) * (1 - ramp(t, T('payoff', 'crowd') - 0.2, 1.0)) * live
        vropes.data.shape_keys.key_blocks['open'].value = rope_k
        show(vropes, rope_k > 0.01)
        vel.data.shape_keys.key_blocks['open'].value = cloth_k
        show(vel, cloth_k > 0.005)

        # ---------- the one door, then eighty arches
        close = ramp(t, T('exit', 'fifty') - 0.2, 0.5) * (1 - back)
        for i, k in enumerate(panel_ks):
            o = F['panels'][k]
            op = ramp(t, T('doors', 'eighty') - 0.1 + 0.05 * i, 0.3)
            v = close * (1 - op)
            show(o, v > 0.5)
        hi = win(t, T('doors', 'number') - 0.1, T('t_doors') + 0.4, 0.2, 0.4)
        show(F['hilite'], hi > 0.01)
        # pawns: jammed at the one door, then streaming out of every arch
        jam_k = pop_win(t, T('exit', 'fifty') + 0.1, T('doors', 'eighty') + 0.2, 0.3)
        flow0 = T('doors', 'eighty') + 0.1
        flow1 = T('reframe') + 0.3
        for i, p in enumerate(pawns):
            if jam_k > 0.002:
                du, dn, ph = jam[i]
                wig = 0.07 * math.sin(t * 9 + ph * 6)
                pts = _on_wall(door_th, dn, [(du * (0.4 + 0.5 * dn) + wig, 0.02)])
                p.location = pts[0]
                rot(p, 0, -door_th + math.pi / 2 + math.pi, 0)
                scale(p, 1.15 * jam_k)
            elif flow0 < t < flow1:
                k_, ph, du = streams[i]
                th = arch_th(k_) + math.pi / NA
                u = ((t - flow0) * 0.35 + ph) % 1.0
                fade = min(1.0, u * 6) * min(1.0, (1 - u) * 5) * (1 - ramp(t, flow1 - 0.4, 0.4))
                pts = _on_wall(th, 0.4 + 7.0 * u, [(du + 0.1 * math.sin(t * 10 + ph * 9), 0.02 + 0.08 * abs(math.sin(t * 10 + ph * 9)))])
                p.location = pts[0]
                rot(p, 0, -th + math.pi / 2 + math.pi, 0)
                scale(p, 1.1 * fade) if fade > 0.01 else scale(p, 0)
            else:
                scale(p, 0)

    return update, rig
