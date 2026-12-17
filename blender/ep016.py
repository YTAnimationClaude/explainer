# Episode 016 — The Wall Made With Rice (the Great Wall). Blender build.
# Green mountain ridges with the Great Wall running along the crests, the ground sliced open toward the camera.
# At the saddle in the middle (x = XH) a short branch of the wall runs toward the camera and is cut by the cutaway
# plane, so its section shows on the cut face: stone footing, grey brick faces, a rammed-earth core, white mortar.
# The wall cracks and rain washes the mortar out; a cook stirs sticky-rice soup into the lime and the mortar comes
# back whiter and harder. A soldier on the wall can't see far; watchtowers pop up on every hilltop, each seeing the
# next; the army comes, a beacon is lit (smoke by day, flames by night) and the fire jumps tower to tower along the
# ridge while a horse rider below falls behind. Payoff: a very wide pull back; reframe: smoke and a telephone line.
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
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
    grass='#8fcf6a', grassFar='#a9d98a', soil='#b88a5e', soilTop='#8a5f3f', rock='#a99a8a', line='#6f5038',
    brick='#a7adb3', brick2='#959ca4', wallTop='#b9bcbe', mortar='#e2d9c6', washed='#5e4c3c', rice='#fffdf4',
    earth='#d8b783', earthLine='#b08d5e', stone='#b3ab9e', stone2='#a19a8e', window='#3c2f28',
    pot='#4b4f57', soup='#fbf6e6', fire='#ff8a2a', fire2='#ffd23f', fireCore='#fff3b0',
    smoke='#eeeae4', smoke2='#d6d1ca', sight='#ffe36a', horse='#9a6440', horse2='#7d4e31', mane='#3d2a1f',
    tunicR='#d9473f', tunicB='#3f7fd0', hat='#d9b25a', dust='#d8c39a', banner='#d9333f', banner2='#2f2f3a',
    rain='#cfe6f7', tree='#5fae4e', tree2='#76bf5c', trunk='#7a5236',
)

ZR = 1.0                     # mean crest line (z)
WW, WH = 4.0, 4.0            # wall width and height above the crest
XH = 0.0                     # the saddle where the branch is cut open
TX = [-84, -60, -36, -12, 12, 36, 60, 84, 108, 132, 156]       # hilltops = watchtowers
TA = [10.2, 11.0, 9.8, 10.6, 10.4, 11.2, 9.9, 10.8, 10.2, 11.0, 10.1]
SIG = 8.5
TWH = 10.0                   # tower top above the crest
FIRE0 = 3                    # index of the first beacon (x = -12)


def H(x):
    """Crest height of the ridge at x."""
    return 3.0 + sum(a * math.exp(-((x - c) / SIG) ** 2) for c, a in zip(TX, TA))


def zc(x):
    """Plan position of the crest (and the wall's centre line): it snakes a little."""
    return ZR + 0.9 * math.sin(x / 9.0 + 0.7)


def plat(x, z):
    return 2.6 + 1.8 * math.sin(x / 23.0 + z / 17.0) + 1.0 * math.sin(x / 11.0 - z / 13.0)


def hgt(x, z):
    """Ground height."""
    dz = z - zc(x)
    Hx = H(x)
    if dz >= 0:
        return Hx * math.exp(-(dz / 10.5) ** 2)
    p = plat(x, z)
    return p + (Hx - p) * math.exp(-(dz / 9.0) ** 2)


YB = hgt(XH, CUT)            # ground line of the section on the cut face


# ---------------------------------------------------------------- a solid-mesh builder (one object, Freestyle ink)
class Solid:
    def __init__(self, uvs=1.6):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new('UVMap')
        self.mats = []
        self.uvs = uvs

    def mi(self, m):
        m = toon(m) if isinstance(m, str) else m
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def quad(self, pts, m):
        vs = [self.bm.verts.new(p) for p in pts]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return None
        f.material_index = self.mi(m)
        f.normal_update()
        n = f.normal
        s = self.uvs
        for lp in f.loops:
            x, y, z = lp.vert.co
            if abs(n.y) > 0.7:
                lp[self.uv].uv = (x / s, z / s)
            elif abs(n.x) > abs(n.z):
                lp[self.uv].uv = (z / s, y / s)
            else:
                lp[self.uv].uv = (x / s, y / s)
        return f

    def box(self, cx, cy, cz, w, h, d, m, ry=0.0, top=None):
        """Axis box (turned ry about y). top: f(dx, dz) -> extra height of a top corner."""
        c, s = math.cos(ry), math.sin(ry)
        P = {}
        for ix in (-1, 1):
            for iy in (-1, 1):
                for iz in (-1, 1):
                    dx, dz = ix * w / 2, iz * d / 2
                    y = cy + iy * h / 2 + (top(dx, dz) if (top and iy > 0) else 0.0)
                    P[(ix, iy, iz)] = (cx + dx * c + dz * s, y, cz - dx * s + dz * c)
        F = [((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), ((1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1)),
             ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)), ((1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1)),
             ((-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1)), ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1))]
        for f in F:
            self.quad([P[k] for k in f], m)

    def obj(self, name, line=True, shadow=True):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        o = kit._obj(name, me, None, line=line, shadow=shadow)
        for m in self.mats:
            me.materials.append(m)
        return o


def wall_run(sb, path, top, bottom, mats, merlons=True, caps=(True, True), skip=None):
    """A wall along path [(x, z)]: top(x, z), bottom(x, z) heights. mats = (side, top, merlon)."""
    side, topM, merM = mats
    n = len(path)
    L, R = [], []
    for i, (x, z) in enumerate(path):
        ax, az = path[max(0, i - 1)]
        bx, bz = path[min(n - 1, i + 1)]
        dx, dz = bx - ax, bz - az
        d = math.hypot(dx, dz) or 1
        nx, nz = -dz / d, dx / d          # left normal (toward +z for a path along +x)
        yt, yb = top(x, z), bottom(x, z)
        L.append(((x + nx * WW / 2, yb, z + nz * WW / 2), (x + nx * WW / 2, yt, z + nz * WW / 2)))
        R.append(((x - nx * WW / 2, yb, z - nz * WW / 2), (x - nx * WW / 2, yt, z - nz * WW / 2)))
    for i in range(n - 1):
        sb.quad([L[i][0], L[i + 1][0], L[i + 1][1], L[i][1]], side)
        sb.quad([R[i + 1][0], R[i][0], R[i][1], R[i + 1][1]], side)
        sb.quad([L[i][1], L[i + 1][1], R[i + 1][1], R[i][1]], topM)
    if caps[0]:
        sb.quad([R[0][0], L[0][0], L[0][1], R[0][1]], side)
    if caps[1]:
        sb.quad([L[-1][0], R[-1][0], R[-1][1], L[-1][1]], side)
    if not merlons:
        return
    # merlons every 1.15 units of path length on both edges
    acc, nxt = 0.0, 0.4
    for i in range(n - 1):
        (x0, z0), (x1, z1) = path[i], path[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        while nxt <= acc + seg:
            k = (nxt - acc) / seg
            x, z = lerp(x0, x1, k), lerp(z0, z1, k)
            ry = math.atan2(-(z1 - z0), x1 - x0)
            nx, nz = -(z1 - z0) / seg, (x1 - x0) / seg
            yt = top(x, z)
            for sgn in (1, -1):
                mx, mz = x + sgn * nx * (WW / 2 - 0.2), z + sgn * nz * (WW / 2 - 0.2)
                if skip and skip(mx, mz):
                    continue
                sb.box(mx, yt + 0.25, mz, 0.62, 1.1, 0.42, merM, ry=ry)
            nxt += 1.15
        acc += seg


# ---------------------------------------------------------------- stage: hills, cut face, wall
def build_stage():
    import backdrop as bd
    out = {}
    gM = toon(C['grass'], tex=TEX('grass'), name='grass')
    xs = breaks((-260, -110, 6), (-110, 200, 1.4), (200, 330, 6))
    zs = breaks((-140, -40, 6), (-40, -12, 2.0), (-12, CUT, 0.9))
    out['ground'] = sheet(xs, zs, lambda x, z: (x, hgt(x, z), z), gM, uv=lambda x, z: (x / 9, z / 9))
    # the cut face
    YBOT = -150.0
    faceM = toon(C['soil'], tex=TEX('soil'), flat=True, name='soilFace')
    out['face'] = sheet(xs, breaks((0, 1, 0.05)), lambda x, v: (x, YBOT + (hgt(x, CUT) - YBOT) * v, CUT), faceM,
                        uv=lambda x, v: (x / 8, (YBOT + (hgt(x, CUT) - YBOT) * v) / 8))
    before = set(bpy.data.objects)
    mb = bd.MB(uv=lambda x, y, z: (x / 8, y / 8))
    topM = toon(C['soilTop'], tex=TEX('soil'), flat=True, name='topsoil')
    rockM = toon(C['rock'], tex=TEX('soil'), flat=True, name='rockLayer')
    xf = breaks((-200, 260, 0.5))
    L1 = lambda x: hgt(x, CUT) - 1.1 - 0.2 * math.sin(x * 0.31)
    L2 = lambda x: -15.0 + 1.6 * math.sin(x * 0.07 + 1) + 0.6 * math.sin(x * 0.23)
    for a, b in zip(xf, xf[1:]):
        mb.face([(a, L1(a), CUT + 0.01), (b, L1(b), CUT + 0.01), (b, hgt(b, CUT), CUT + 0.01), (a, hgt(a, CUT), CUT + 0.01)], topM)
        mb.face([(a, -150, CUT + 0.01), (b, -150, CUT + 0.01), (b, L2(b), CUT + 0.01), (a, L2(a), CUT + 0.01)], rockM)
    mb.obj('layers')
    mb = bd.MB()
    for f in (L1, L2):
        pts = [(x, f(x)) for x in xf]
        for i in range(0, len(pts) - 1, 40):
            mb.stroke(pts[i:i + 41], 0.07, CUT + 0.02, C['line'], steps=160, round_ends=False)
    pts = [(x, hgt(x, CUT) - 0.06) for x in xf]
    for i in range(0, len(pts) - 1, 40):
        mb.stroke(pts[i:i + 41], 0.1, CUT + 0.02, '#4f8f3a', steps=160, round_ends=False)
    mb.obj('layer_lines')
    r = random.Random(16)
    mb = bd.MB()
    for i in range(900):
        x, y = -120 + 300 * r.random(), -90 + 102 * r.random()
        if y > hgt(x, CUT) - 1.6:
            continue
        if abs(x - XH) < 3.2 and y > YB - 2.2:
            continue
        rad = 0.12 + 0.22 * r.random()
        sd = r.randrange(999)
        mb.oval(x, y, CUT + 0.03, rad + 0.05, rad * 0.7 + 0.05, INK, seed=sd, wob=0.06)
        mb.oval(x, y, CUT + 0.033, rad, rad * 0.7, r.choice(('#efe3cf', '#e2d3bb', '#d6c4a6')), seed=sd, wob=0.06)
    mb.obj('pebbles')
    bd._stash([o for o in bpy.data.objects if o not in before])

    # the wall along the crests
    sideM = toon(C['brick'], tex=TEX('bricks'), name='wallSide')
    topM = toon(C['wallTop'], tex=TEX('sand'), name='wallTop')
    merM = toon(C['brick2'], name='merlon')
    out['wallMats'] = (sideM, topM, merM)
    sb = Solid()
    path = [(x, zc(x)) for x in breaks((-130, 220, 1.0))]
    in_branch = lambda x, z: abs(x - XH) < WW / 2 + 0.1 and z > zc(XH)
    wall_run(sb, path, lambda x, z: H(x) + WH, lambda x, z: H(x) - 2.2, out['wallMats'], skip=in_branch)
    out['wall'] = sb.obj('greatWall')
    # the branch toward the camera, cut open at the cutaway plane
    sb = Solid()
    z0 = zc(XH)
    bpath = [(XH, z) for z in breaks((z0, CUT - 0.02, 0.5))]
    in_main = lambda x, z: z < zc(XH) + WW / 2 + 0.3
    over_cut = lambda x, z: z > CUT - 0.45
    wall_run(sb, bpath, lambda x, z: hgt(XH, z) + WH, lambda x, z: hgt(XH, z) - 1.3, out['wallMats'],
             caps=(False, False), skip=lambda x, z: in_main(x, z) or over_cut(x, z))
    out['branch'] = sb.obj('branch')
    return out


def build_trees():
    r = random.Random(4)
    lM, l2M, tM = toon(C['tree'], name='leaf'), toon(C['tree2'], name='leaf2'), toon(C['trunk'], name='trunk')
    parts = []
    for i in range(220):
        x = -110 + 300 * r.random()
        front = r.random() < 0.2
        if front:
            z = zc(x) + 3.4 + 1.2 * r.random()
            if abs(x - XH) < 9:
                continue
        else:
            z = zc(x) - 4.0 - 26 * r.random()
        if any(abs(x - c) < 4.5 for c in TX) and abs(z - zc(x)) < 6:
            continue
        y = hgt(x, z)
        s = 0.8 + 0.5 * r.random()
        parts.append(at(cyl(0.16 * s, 0.2 * s, 1.2 * s, tM, seg=6), x, y + 0.5 * s, z))
        parts.append(at(ball(0.95 * s, lM if r.random() < 0.5 else l2M, sy=1.15, seg=8), x, y + 1.6 * s, z))
    return join(*parts, name='trees')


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
    xs = breaks((-800, 800, 3.0))
    d1, d2 = bd.waves(161, 70), bd.waves(162, 40)
    hang(bd.curtain('hills_mid', xs, lambda x: 6.5 + 4.0 * d1(x) + 1.5 * d2(x), -190, toon('#b4d99a', flat=True), toon('#6f9f62', flat=True), 0.3))
    pk = bd._peaks(163, -820, 820, 46, 14, 30, 40, -2)
    hang(bd.curtain('mtn_far', xs, pk, -330, toon('#a9c4c9', flat=True), toon('#62808a', flat=True), 0.55))
    sky_ = dict(sun=bd._sun(), moon=bd._moon(), clouds=bd._clouds()[:4], stars=bd._stars())
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky_


# ---------------------------------------------------------------- the section on the cut face
def build_section():
    """The branch wall in section, drawn on the cut face (local origin = (XH, YB))."""
    import backdrop as bd
    P = {}
    Z = CUT
    rr = random.Random(7)
    mortar = [toon(C['mortar'], flat=True, name=f'mortar{k}') for k in range(3)]
    band = lambda y: mortar[0 if y < 1.0 else (1 if y < 2.5 else 2)]
    brick = [toon(C['brick'], flat=True, name='secBrick'), toon(C['brick2'], flat=True, name='secBrick2')]
    stone = [toon(C['stone'], flat=True, name='secStone'), toon(C['stone2'], flat=True, name='secStone2')]
    earthM = toon(C['earth'], tex=TEX('soil'), flat=True, name='rammed')
    mb = bd.MB(uv=lambda x, y, z: (x / 3, y / 3))
    X0, X1 = XH - WW / 2, XH + WW / 2
    y = lambda v: YB + v
    rect = lambda a, b, c, d, z: [(a, y(b), z), (c, y(b), z), (c, y(d), z), (a, y(d), z)]
    e = 0.09
    # ink silhouette
    mb.face(rect(X0 - e, -1.4 - e, X1 + e, WH + e, Z + 0.03), INK)
    for a in (X0 - e, X1 - 0.55 - e):
        mb.face(rect(a, WH - 0.1, a + 0.55 + 2 * e, WH + 0.85 + e, Z + 0.03), INK)

    def course(a, b, y0, y1, h, z, stagger, mats=brick):
        """Rows of bricks between y0 and y1 across a..b, mortar behind (per band)."""
        v = y0
        row = 0
        while v < y1 - 1e-3:
            v1 = min(y1, v + h)
            mb.face(rect(a, v, b, v1, z), band((v + v1) / 2))
            width = b - a
            n = max(1, round(width / 0.62))
            off = (0.5 if (row % 2 and stagger) else 0.0) * width / n
            xs = [a] + [a + off + width / n * k for k in range(1, n + 1) if a + off + width / n * k < b - 0.05] + [b]
            for p, q in zip(xs, xs[1:]):
                if q - p < 0.12:
                    continue
                mb.face(rect(p + 0.045, v + 0.045, q - 0.045, v1 - 0.045, z + 0.01), rr.choice(mats))
            v = v1
            row += 1
    # stone footing
    v = -1.4
    while v < 0.3 - 1e-3:
        v1 = v + 0.85
        mb.face(rect(X0, v, X1, v1, Z + 0.04), band(v1))
        a = X0
        while a < X1 - 1e-3:
            b = min(X1, a + 0.9 + 0.6 * rr.random())
            if X1 - b < 0.4:
                b = X1
            mb.face(rect(a + 0.06, v + 0.06, b - 0.06, v1 - 0.06, Z + 0.05), rr.choice(stone))
            a = b
        v = v1
    # brick faces left and right, rammed earth between
    course(X0, X0 + 0.72, 0.3, WH - 0.45, 0.32, Z + 0.04, True)
    course(X1 - 0.72, X1, 0.3, WH - 0.45, 0.32, Z + 0.04, True)
    mb.face(rect(X0 + 0.72, 0.3, X1 - 0.72, WH - 0.45, Z + 0.04), earthM)
    v = 0.3 + 0.36
    while v < WH - 0.6:
        mb.stroke([(X0 + 0.76, y(v)), (X1 - 0.76, y(v + 0.03))], 0.05, Z + 0.05, C['earthLine'], steps=4, round_ends=False)
        v += 0.36
    # paving on top, parapets
    course(X0, X1, WH - 0.45, WH, 0.225, Z + 0.04, True)
    course(X0, X0 + 0.55, WH, WH + 0.85, 0.28, Z + 0.04, False)
    course(X1 - 0.55, X1, WH, WH + 0.85, 0.28, Z + 0.04, False)
    P['sec'] = mb.obj('section')
    P['mortar'] = mortar
    # the crack: a zig-zag from the parapet down into the core (grows from the top)
    cr = bd.MB()
    pts = [(0.0, 0.0), (-0.35, -0.55), (0.1, -1.0), (-0.25, -1.6), (0.2, -2.2), (-0.1, -2.9), (0.15, -3.5)]
    cr.stroke(pts, 0.17, 0.0, INK, taper=0.7, steps=40)
    P['crack'] = cr.obj('crack')
    P['crack'].location = (X1 - 1.0, y(WH + 0.1), Z + 0.07)
    # two loose bricks that fall out of the right parapet
    P['loose'] = []
    for k in range(2):
        o = no_shadow(box(0.42, 0.24, 0.3, toon(C['brick'], name='looseBrick')))
        P['loose'].append(o)
    # the same crack on the main wall's front face, right of the branch
    cr = bd.MB()
    pts = [(0.0, 0.0), (0.3, -0.6), (-0.1, -1.2), (0.35, -1.9), (0.0, -2.6)]
    cr.stroke(pts, 0.15, 0.0, INK, taper=0.7, steps=30)
    P['crack2'] = cr.obj('crack2')
    xw = XH + 6.0
    P['crack2'].location = (xw, H(xw) + WH - 0.1, zc(xw) + WW / 2 + 0.06)
    return P


# ---------------------------------------------------------------- towers
def build_tower(mats, k):
    """A brick watchtower, base centre at the origin; returns (object, top height)."""
    sideM, topM, merM, winM, basinM = mats
    sb = Solid()
    B, HT = 6.6, TWH + 2.2
    sb.box(0, HT / 2, 0, B, HT, B, sideM)
    sb.box(0, HT + 0.12, 0, B + 0.3, 0.24, B + 0.3, topM)          # cornice
    yt = HT + 0.24
    n = 5
    for i in range(n):
        u = -B / 2 + 0.3 + (B - 0.6) * i / (n - 1)
        for (x, z) in ((u, B / 2 - 0.2), (u, -B / 2 + 0.2), (B / 2 - 0.2, u), (-B / 2 + 0.2, u)):
            sb.box(x, yt + 0.4, z, 0.6, 0.8, 0.6, merM)
    # beacon chimney on top
    seg = 14
    rb, hb = 0.95, 0.9
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        p = lambda a, yy, r=rb: (r * math.cos(a), yy, r * math.sin(a))
        sb.quad([p(a0, yt), p(a1, yt), p(a1, yt + hb), p(a0, yt + hb)], basinM)
        sb.quad([p(a0, yt + hb), p(a1, yt + hb), p(a1, yt + hb, 0.6), p(a0, yt + hb, 0.6)], basinM)
    # arched windows and a door on the front face
    zf = B / 2 + 0.02

    def arch(cx, y0, w, h):
        pts = [(cx - w / 2, y0, zf), (cx + w / 2, y0, zf)]
        for j in range(9):
            a = math.pi * j / 8
            pts.append((cx + w / 2 * math.cos(a), y0 + h + w / 2 * math.sin(a), zf))
        pts.append((cx - w / 2, y0, zf))
        sb.quad(pts[:-1], winM)
    for cx in (-1.9, 0.0, 1.9):
        arch(cx, HT - 3.6, 0.9, 1.1)
    for cx in (-1.4, 1.4):
        arch(cx, HT - 7.0, 0.8, 0.9)
    arch(0.0, 2.2, 1.3, 1.4)
    return sb.obj(f'tower{k}'), yt + hb


def build_towers():
    mats = (toon(C['brick'], tex=TEX('bricks'), name='towerSide'), toon(C['wallTop'], name='towerTop'),
            toon(C['brick2'], name='towerMerlon'), toon(C['window'], flat=True, name='towerWin'), toon('#8f8a84', name='basin'))
    out = []
    for k, x in enumerate(TX):
        o, top = build_tower(mats, k)
        base = (x, H(x) - 2.2, zc(x))
        o.location = base
        out.append(dict(o=o, x=x, base=base, top=(x, base[1] + top, zc(x))))
    return out


def build_fire(k):
    """Flames (glowing cones), a halo and a smoke column for tower k."""
    import backdrop as bd
    fM, f2M, f3M = bd.glow(C['fire'], 'fireA'), bd.glow(C['fire2'], 'fireB'), bd.glow(C['fireCore'], 'fireC')
    hM = toon('#ffb347', flat=True, alpha=0.35, name='fireHalo')
    flames = []
    for j, (dx, dz, r, h, m) in enumerate(((0, 0, 1.2, 4.0, fM), (-0.55, 0.3, 0.8, 2.9, f2M), (0.55, 0.25, 0.75, 2.6, f2M), (0, 0.55, 0.5, 1.7, f3M))):
        o = no_shadow(no_line(cone(r, h, m, seg=10)))
        o['dx'], o['dz'], o['h'] = dx, dz, h
        flames.append(o)
    mb = bd.MB()
    mb.oval(0, 0, 0, 4.2, 4.2, hM, seg=28)
    halo = no_line(mb.obj('halo'))
    sM, s2M = toon(C['smoke'], name='smoke'), toon(C['smoke2'], name='smoke2')
    puffs = [no_shadow(ball(0.8, sM if j % 2 else s2M, seg=12)) for j in range(6)]
    return dict(flames=flames, halo=halo, puffs=puffs)


# ---------------------------------------------------------------- toys: horses, the army, the rider
def googly(parent, x, y, z, r=0.16):
    w = at(ball(r, toon('#ffffff', name='eyeW'), seg=12), x, y, z)
    p = at(ball(r * 0.5, toon('#1d1a18', flat=True, name='eyeP'), seg=8, line=False), x + r * 0.15, y - r * 0.1, z + r * 0.62)
    w.parent = parent
    p.parent = parent
    return w, p


def build_horse(coat, rider_col, legs_out=True):
    """A toy horse with a rider, facing +x, hooves at y = 0. Returns the group and its four leg pivots."""
    hM, mM, sk = toon(coat), toon(C['mane']), toon('#f0c49a', name='riderSkin')
    g = group(name='horse')
    body = at(capsule(0.55, 1.5, hM, seg=16), 0, 1.55, 0, rot=(0, 0, math.pi / 2))
    neck = at(capsule(0.3, 0.7, hM, seg=12), 1.15, 2.15, 0, rot=(0, 0, -0.6))
    head = at(capsule(0.28, 0.55, hM, seg=12), 1.6, 2.55, 0, rot=(0, 0, 1.1))
    mane = at(ball(0.22, mM, sx=1.6, sy=0.6, sz=0.5, seg=10), 1.05, 2.5, 0, rot=(0, 0, -0.7))
    tail = at(capsule(0.12, 0.7, mM, seg=8), -1.4, 1.5, 0, rot=(0, 0, -0.5))
    for o in (body, neck, head, mane, tail):
        o.parent = g
    googly(g, 1.62, 2.72, 0.22, 0.13)
    # rider
    rM = toon(rider_col)
    torso = at(capsule(0.3, 0.45, rM, seg=12), -0.05, 2.45, 0, rot=(0, 0, -0.25))
    rh = at(ball(0.3, sk, seg=14), 0.05, 3.2, 0)
    hat = at(cone(0.5, 0.35, toon(C['hat'], name='hat'), seg=14), 0.05, 3.55, 0)
    arm = at(capsule(0.1, 0.5, rM, seg=8), 0.35, 2.55, 0.2, rot=(0, 0, -1.1))
    leg = at(capsule(0.12, 0.45, toon('#4a3a30', name='riderBoot'), seg=8), 0.0, 1.85, 0.45, rot=(0.2, 0, 0.3))
    for o in (torso, rh, hat, arm, leg):
        o.parent = g
    googly(g, 0.22, 3.25, 0.2, 0.09)
    legs = []
    for lx, lz in ((0.75, 0.3), (0.75, -0.3), (-0.75, 0.3), (-0.75, -0.3)):
        piv = group(name='legPivot')
        piv.parent = g
        piv.location = (lx, 1.3, lz)
        l = at(capsule(0.13, 0.9, hM, seg=8), 0, -0.6, 0)
        l.parent = piv
        hoof = at(ball(0.16, mM, sy=0.7, seg=8), 0, -1.2, 0)
        hoof.parent = piv
        legs.append(piv)
    return g, legs


def build_army():
    """The enemy far away: a few horsemen, banners and a dust cloud (one group)."""
    g = group(name='army')
    riders = []
    for i, (x, z) in enumerate(((0, 0), (3.2, -2.0), (-3.0, -1.6), (6.0, 1.0), (-5.6, 1.2))):
        h, legs = build_horse(C['horse2'] if i % 2 else C['horse'], C['banner2'] if i % 2 else '#6b4fa0')
        h.parent = g
        h.location = (x, 0.0, z)
        riders.append((h, legs, i * 0.37))
    bM, b2M, pM = toon(C['banner'], name='banner'), toon(C['banner2'], name='banner2'), toon('#6d4a35', name='pole')
    for i, (x, z) in enumerate(((1.4, -1.2), (-1.6, -0.6), (4.4, -1.4))):
        pole = at(cyl(0.08, 0.08, 6.0, pM, seg=6), x, 3.0, z)
        flag = poly([(x, 5.9, z), (x + 2.2, 5.3, z), (x, 4.5, z)], bM if i != 1 else b2M)
        pole.parent = g
        flag.parent = g
    dM = toon(C['dust'], name='dust')
    puffs = []
    for i, (x, y, r) in enumerate(((-9, 1.0, 2.2), (-11.5, 1.6, 2.6), (-14, 1.2, 2.0), (-7.5, 2.2, 1.6), (-12.5, 3.2, 1.8), (9.5, 0.8, 1.4))):
        o = no_shadow(at(ball(r, dM, seg=14), x, y, -1.5))
        o.parent = g
        puffs.append(o)
    return g, riders, puffs


# ---------------------------------------------------------------- the cook's corner
def build_kitchen():
    import backdrop as bd
    P = {}
    px, pz = XH - 0.7, CUT - 1.3
    yp = hgt(XH, pz) + WH + 0.02          # on the walkway of the branch wall
    P['yp'] = yp
    potM, soupM = toon(C['pot'], name='pot'), toon(C['soup'], name='soup')
    pot = at(lathe([(0.0, 0.0), (0.7, 0.04), (0.95, 0.25), (1.0, 0.52), (0.92, 0.68), (1.02, 0.76), (0.0, 0.76)], potM, seg=24), 0, 0.3, 0)
    soup = at(cyl(0.9, 0.9, 0.05, soupM, seg=24), 0, 1.0, 0)
    rocks = [at(ball(0.3, toon('#8d857b', name='potRock'), sy=0.8, seg=10), 0.75 * math.cos(a), 0.2, 0.75 * math.sin(a)) for a in (0.5, 2.6, 4.6)]
    fM, f2M = bd.glow(C['fire'], 'fireA'), bd.glow(C['fire2'], 'fireB')
    flames = [no_shadow(no_line(at(cone(0.28, 0.7, fM if i % 2 == 0 else f2M, seg=8), -0.45 + 0.45 * i, 0.3, 0.9))) for i in range(3)]
    g = group(pot, soup, *rocks, *flames, name='kitchen')
    g.location = (px, yp, pz)
    P['g'] = g
    P['flames'] = flames
    P['px'], P['pz'] = px, pz
    sM = toon(C['smoke'], name='steam')
    P['steam'] = [no_shadow(ball(0.35, sM, seg=10)) for _ in range(4)]
    wM = toon(C['rice'], name='riceBlob')
    P['blobs'] = [no_shadow(ball(0.26, wM, sy=0.85, seg=10)) for _ in range(5)]
    return P


# ---------------------------------------------------------------- rain, sight cone, sight lines, wires
def build_rain():
    import backdrop as bd
    mb = bd.MB()
    m = toon(C['rain'], flat=True, alpha=0.85, name='rain')
    r = random.Random(3)
    for i in range(240):
        x, y = -18 + 36 * r.random(), -6 + 32 * r.random()
        for dy in (0.0, 32.0):
            mb.stroke([(x, y + dy), (x - 0.25, y + dy - 1.1)], 0.07, 0.0, m, steps=2)
    o = no_shadow(mb.obj('rain'))
    return o


def build_cone():
    import backdrop as bd
    mb = bd.MB()
    m = toon(C['sight'], flat=True, alpha=0.6, name='sightCone')
    mb.face([(0, 0, 0), (-8.0, 2.6, 0), (-8.0, -2.4, 0)], m)
    o = mb.obj('cone')
    return o


def build_sightlines(towers):
    """Dashed lines from each tower top to the next (each grows from its left end)."""
    import backdrop as bd
    m = toon(C['sight'], flat=True, name='sightLine')
    out = []
    for a, b in zip(towers, towers[1:]):
        (x0, y0, z0), (x1, y1, z1) = a['top'], b['top']
        y0 += 2.6
        y1 += 2.6
        L = math.hypot(x1 - x0, y1 - y0)
        mb = bd.MB()
        n = int(L / 1.4)
        for i in range(n):
            u0, u1 = i / n, (i + 0.55) / n
            mb.stroke([(L * u0, 0.0), (L * u1, 0.0)], 0.7, 0.0, INK, steps=2)
            mb.stroke([(L * u0, 0.0), (L * u1, 0.0)], 0.46, 0.02, m, steps=2)
        o = no_shadow(mb.obj('sight'))
        o.location = (x0, y0, max(z0, z1) + 3.2)
        o.rotation_euler = (0, 0, math.atan2(y1 - y0, x1 - x0))
        out.append(o)
    return out


def build_wires(towers):
    """A telephone line between tower tops: sagging smoky cables (each one object, grows from its left end)."""
    m = toon('#d9d4cc', name='wire')
    out = []
    for a, b in zip(towers, towers[1:]):
        (x0, y0, z0), (x1, y1, z1) = a['top'], b['top']
        y0 += 3.2
        y1 += 3.2
        L = x1 - x0
        pts = []
        for i in range(13):
            u = i / 12
            pts.append((L * u, (y1 - y0) * u - 4.0 * math.sin(math.pi * u), 0.0))
        o = no_shadow(tube(pts, 0.22, m, steps=40, seg=8))
        o.location = (x0, y0, max(z0, z1) + 3.4)
        out.append(o)
    return out


def build_spark():
    import backdrop as bd
    mb = bd.MB()
    mb.oval(0, 0, 0, 1.1, 1.1, bd.glow('#ffe58a', 'sparkG'), seg=20)
    mb.oval(0, 0, -0.05, 1.8, 1.8, toon('#ffb347', flat=True, alpha=0.4, name='sparkHalo'), seg=24)
    return no_line(mb.obj('spark'))


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')
    S_CAM = cam(XH + 1.6, YB + 3.4, 13.5, 8)
    HT0 = H(-12) + TWH

    rig = CameraRig()
    key = rig.key
    HOOK = cam(-17.0, 23.0, 40, 22)
    key(0, 0.01, HOOK)
    key(T('crack') - 0.2, 1.3, S_CAM)
    key(T('rice', 'cook') - 0.4, 1.0, cam(XH + 0.2, YB + 4.4, 12, 12))
    key(T('t_rice') - 0.2, 1.2, cam(XH - 3.0, YB + 13.0, 34, 18))
    key(T('see', 'soldier') - 0.1, 1.2, cam(-23.0, H(-20) + WH + 1.0, 24, 10))
    key(T('see', 'far') - 0.5, 1.3, cam(-36.0, 22.0, 48, 21))
    key(T('towers', 'watchtowers') - 0.4, 1.5, cam(0.0, 30.0, 54, 22))
    key(T('far') - 0.1, 1.2, cam(0.0, 24.0, 44, 18))
    key(T('smoke', 'enemy') - 0.3, 1.2, cam(-30.0, 24.0, 54, 21))
    key(T('smoke', 'light') - 0.3, 1.1, cam(-12.0, HT0 + 1.0, 24, 10))
    key(T('smoke', 'night') - 0.2, 1.0, cam(-8.0, HT0 - 1.0, 34, 12))
    key(T('smoke', 'message') - 0.15, 1.9, cam(30.0, 27.0, 62, 18))
    key(T('payoff') - 0.1, 2.0, cam(30.0, 44.0, 104, 24))
    key(T('reframe') - 0.1, 1.5, cam(24.0, 30.0, 72, 18))
    key(T('reframe', 'made') - 0.1, 1.4, HOOK)
    key(LOOP - 0.15, 0.8, HOOK)

    stage = build_stage()
    sky_ = dict(sun=None, moon=None, clouds=[], stars=None)
    try:
        if os.environ.get('EP_BARE'):
            raise RuntimeError('bare mode')
        sky_ = build_far()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print('[ep016] far scenery not used:', repr(e))
    build_trees()
    SEC = build_section()
    TW = build_towers()
    fires = [build_fire(k) for k in range(len(TW))]
    army, army_riders, army_dust = build_army()
    rider, rider_legs = build_horse('#f4efe6', C['tunicR'])
    KIT = build_kitchen()
    rain = build_rain()
    cone_ = build_cone()
    sights = build_sightlines(TW)
    wires = build_wires(TW)
    spark = build_spark()

    import figures
    saved = dict(figures.PAL)
    figures.PAL.update(robe='#f2f0ea', trim='#d9473f', turban='#ffffff', turban2='#f4f1ea', trouser='#4a5f8a')
    cook = figures.make_man()
    figures.PAL.update(saved)
    figures.PAL.update(robe=C['tunicR'], trim='#ffd23f', turban='#3d2a1f', turban2='#4a3326', trouser='#3f3a4a')
    solA = figures.make_man()
    figures.PAL.update(saved)
    figures.PAL.update(robe=C['tunicB'], trim='#ffd23f', turban='#3d2a1f', turban2='#4a3326', trouser='#3f3a4a')
    solB = figures.make_man()
    figures.PAL.update(saved)
    hatM = toon(C['hat'], name='conicalHat')
    for m in (solA, solB):
        h = cone(0.52, 0.32, hatM, seg=18)
        h.parent = m.head
        h.location = (0, 0.36, 0)

    def place(m, x, y, z, face, s):
        m.root.location = (x, y, z)
        rot(m.root, 0, face, 0)
        scale(m.root, s)

    # ---- times
    t_army = T('hook', 'army') - 0.1
    t_crack = T('crack', 'crack') - 0.15
    t_wash = T('crack', 'washes') - 0.1
    t_mix = T('rice', 'mix') - 0.05
    t_sets = T('rice', 'sets') - 0.1
    t_tw = T('towers', 'watchtowers') - 0.1
    t_fire = T('smoke', 'fire') - 0.3
    t_jump = T('smoke', 'jumps') - 0.45
    JUMP = 0.42
    fire_on = {FIRE0: t_fire}
    for j, k in enumerate(range(FIRE0 + 1, len(TW))):
        fire_on[k] = t_jump + JUMP * (j + 1)
    t_rider = T('smoke', 'message') - 0.5
    RIDER_V = 10.0

    order = sorted(range(len(TW)), key=lambda k: abs(TW[k]['x'] - 0.0))

    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = 1 - ramp(t, LOOP, 0.3, ease.in_)

        # ---------- sky: day, rain, night
        rainA = win(t, T('crack', 'rain') - 0.5, T('rice', 'cook') - 0.2, 0.5, 0.6)
        rainB = win(t, T('rice', 'keeps') - 0.25, T('t_rice') + 0.2, 0.3, 0.4)
        rain_k = max(rainA, rainB)
        grey = max(rainA, rainB * 0.6)
        night = win(t, T('smoke', 'flames') - 0.35, T('payoff') + 0.3, 0.9, 1.1)
        top, hor = mix_hex('#8ed0f4', '#8fa6b5', grey * 0.9), mix_hex('#e6f6fc', '#d5dcdc', grey * 0.9)
        top, hor = mix_hex(top, '#0f1a3e', night), mix_hex(hor, '#34477f', night)
        sky(top, hor)
        if grey > night:
            tint('#aab4c0', grey * 0.35)
        else:
            tint('#7d92dc', night * 0.6)
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 60
            sky_['sun'].location[1] = lerp(92, -60, max(night, grey * 0.4))
        if sky_['moon']:
            sky_['moon'].location[0] = cpx * 0.85 - 30
            sky_['moon'].location[1] = lerp(-60, 100, night)
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.4 + i * 0.15)
        if sky_['stars']:
            show(sky_['stars'], night > 0.5)

        # ---------- rain
        if rain_k > 0.02:
            show(rain, True)
            set_alpha(rain.data.materials[0], 0.85 * rain_k)
            rain.location = (XH + 2.0, -((t * 22.0) % 32.0), CUT + 1.2)
        else:
            show(rain, False)

        # ---------- the section: crack, washed-out mortar, rice mortar
        washed = ramp(t, t_wash, 1.4)
        for k, m in enumerate(SEC['mortar']):
            fill = ramp(t, t_mix + 0.45 * k, 0.5)
            col = mix_hex(C['mortar'], C['washed'], washed)
            col = mix_hex(col, C['rice'], fill)
            col = mix_hex(col, C['mortar'], ramp(t, LOOP - 0.2, 0.5))
            set_color(m, col)
        ck = ramp(t, t_crack, 0.45, ease.out)
        heal = 1 - ramp(t, t_sets, 0.25)          # heal with a quick even shrink (a y-squash scribbles the ink)
        for o in (SEC['crack'], SEC['crack2']):
            if ck * heal > 0.01:
                scale(o, heal, ck * heal, 1)
            else:
                scale(o, 0)
        X1 = XH + WW / 2
        for j, b in enumerate(SEC['loose']):
            dt = t - (t_crack + 0.25 + 0.2 * j)
            if 0 < dt < 1.6:
                b.location = (X1 - 0.3 + 0.5 * dt, YB + WH + 0.55 - 0.28 * j + 2.0 * dt - 9.0 * dt * dt, CUT + 0.35)
                b.rotation_euler = (0, 0, -dt * 4.0)
                scale(b, 1)
            else:
                scale(b, 0)

        # ---------- the cook and the pot
        kk = pop_win(t, T('rice', 'cook') - 0.25, T('see', 'soldier') - 0.2, 0.35) * live
        KS = 0.7
        if kk > 0.002:
            scale(KIT['g'], KS * kk)
            for i, f in enumerate(KIT['flames']):
                f.scale = (1, 0.8 + 0.25 * math.sin(t * 13 + i * 2.1), 1)
            place(cook, KIT['px'] + 1.8 * 0.8, KIT['yp'], KIT['pz'] + 0.05, -math.pi / 2, 0.8 * kk)
            cook.pose('stir', t)
        else:
            scale(KIT['g'], 0)
            scale(cook.root, 0)
        for i, s in enumerate(KIT['steam']):
            u = (t * 0.6 + i / len(KIT['steam'])) % 1.0
            on = kk > 0.5 and T('rice', 'sticky') - 0.3 < t
            if on:
                s.location = (KIT['px'] - 0.2 + 0.4 * math.sin(u * 5 + i), KIT['yp'] + 0.9 + 2.4 * u, KIT['pz'] - 0.2)
                scale(s, (0.6 + 0.9 * u) * (1 - u) * 1.4)
            else:
                scale(s, 0)
        # soup scooped over into the wall: blobs on an arc from the pot to the section
        for i, bl in enumerate(KIT['blobs']):
            st = t_mix + 0.32 * i
            u = (t - st) / 0.7
            if 0 <= u < 1 and t < t_sets:
                x0, y0 = KIT['px'], KIT['yp'] + 0.8
                x1, y1 = XH - 1.5 + 0.75 * i, YB + 0.4 + 0.75 * i
                bl.location = (lerp(x0, x1, u), lerp(y0, y1, u) + 1.6 * math.sin(math.pi * u), lerp(KIT['pz'], CUT + 0.4, u))
                scale(bl, 1.0 - 0.3 * u)
            else:
                scale(bl, 0)

        # ---------- the enemy army, far away
        ak = pop_win(t, t_army, T('payoff') - 0.2, 0.4) * live
        if ak > 0.002:
            come = ramp(t, T('smoke', 'enemy') - 0.2, 2.2)
            ax_, az_ = lerp(-46.0, -32.0, come), lerp(-95.0, -34.0, come)
            army.location = (ax_, plat(ax_, az_) - 0.05, az_)
            scale(army, lerp(1.15, 1.6, come) * ak)
            for h, legs, ph in army_riders:
                h.location[1] = 0.12 * abs(math.sin(t * 7 + ph * 9))
                for j, lp in enumerate(legs):
                    lp.rotation_euler = (0, 0, 0.5 * math.sin(t * 14 + ph * 9 + j * 1.6))
            for i, d in enumerate(army_dust):
                d.scale = [1 + 0.12 * math.sin(t * 2.0 + i)] * 3
        else:
            scale(army, 0)

        # ---------- soldiers: one on the wall who can't see far; later two on the towers, waving; then the beacon
        sx = -20.0
        sk = pop_win(t, T('see', 'soldier') - 0.1, T('towers', 'watchtowers') - 0.2, 0.35)
        ck2 = win(t, T('see', 'see') - 0.15, T('towers') - 0.1, 0.35, 0.3)
        a0, b0 = TW[FIRE0], TW[FIRE0 + 1]
        k1 = pop_win(t, T('far', 'no') - 0.4, T('payoff') - 0.1, 0.35) * live
        k2 = pop_win(t, T('far', 'no') - 0.3, T('smoke') - 0.1, 0.35)
        if sk > 0.002:
            place(solA, sx, H(sx) + WH + 0.02, zc(sx) + 0.5, -1.15, 0.85 * sk)
            solA.pose('idle', t)
        elif k1 > 0.002:
            place(solA, a0['x'] + 1.6, a0['base'][1] + TWH + 2.2 + 0.25, a0['top'][2] + 1.3, 0.5, 0.85 * k1)
            solA.pose('cheer' if t < T('smoke') + 0.2 else 'idle', t)
        else:
            scale(solA.root, 0)
        if k2 > 0.002:
            place(solB, b0['x'] - 1.6, b0['base'][1] + TWH + 2.2 + 0.25, b0['top'][2] + 1.3, -0.5, 0.85 * k2)
            solB.pose('cheer', t + 0.3)
        else:
            scale(solB.root, 0)
        if ck2 > 0.01:
            cone_.location = (sx - 0.4, H(sx) + WH + 1.35, zc(sx) + WW / 2 + 0.6)
            scale(cone_, ck2, 1, 1)
        else:
            scale(cone_, 0)

        # ---------- watchtowers on every hilltop
        for n, k in enumerate(order):
            tk = pop(t, t_tw + 0.16 * n, 0.4) * live
            o = TW[k]['o']
            scale(o, tk) if tk > 0.002 else scale(o, 0)
        for i, o in enumerate(sights):
            g_ = ramp(t, T('towers', 'every', 1) - 0.1 + 0.18 * i, 0.5, ease.out) * (1 - ramp(t, T('far', 'kilometres') - 0.2, 0.3))
            if g_ > 0.01:
                scale(o, g_, 1, 1)
            else:
                scale(o, 0)

        # ---------- beacons: fire, smoke, the signal jumping
        for k, F in enumerate(fires):
            x, y, z = TW[k]['top']
            z += 0.0
            t_on = fire_on.get(k)
            fk = 0.0
            if t_on is not None:
                fk = pop(t, t_on, 0.35) * (1 - ramp(t, T('payoff', 'branches') - 0.2, 0.6)) * live
            if fk > 0.01:
                for i, f in enumerate(F['flames']):
                    fl = 1 + 0.18 * math.sin(t * 15 + i * 2.3 + k) + 0.1 * math.sin(t * 23 + i)
                    f.location = (x + f['dx'], y - 0.2 + f['h'] * fk * fl / 2, z + f['dz'])
                    scale(f, fk, fk * fl, fk)
                hk = fk * night
                if hk > 0.02:
                    F['halo'].location = (x, y + 1.8, z - 1.4)
                    scale(F['halo'], hk * (1 + 0.05 * math.sin(t * 9 + k)))
                else:
                    scale(F['halo'], 0)
            else:
                for f in F['flames']:
                    scale(f, 0)
                scale(F['halo'], 0)
            # smoke: the first beacon by day, every tower in the reframe
            smk = 0.0
            if k == FIRE0:
                smk = win(t, T('smoke', 'smoke') - 0.4, T('smoke', 'night') + 0.3, 0.4, 0.8)
            smk = max(smk, win(t, T('reframe', 'isn') - 0.3 + 0.12 * abs(k - 4), LOOP + 0.05, 0.5, 0.35))
            for i, p in enumerate(F['puffs']):
                u = (t * 0.45 + i / len(F['puffs']) + k * 0.13) % 1.0
                if smk > 0.02:
                    p.location = (x + 1.2 * u * u * 3.0 + 0.3 * math.sin(u * 7 + i), y + 0.8 + 9.0 * u, z - 0.3)
                    scale(p, smk * (0.6 + 1.6 * u) * (1 - u ** 3))
                else:
                    scale(p, 0)
        # the spark that carries the message from tower to tower
        sp = None
        for k in range(FIRE0, len(TW) - 1):
            t0 = fire_on[k + 1] - JUMP
            if k == FIRE0:
                t0 = max(t0, fire_on[k + 1] - JUMP)
            if t0 <= t < fire_on[k + 1]:
                u = (t - t0) / JUMP
                (x0, y0, z0), (x1, y1, z1) = TW[k]['top'], TW[k + 1]['top']
                sp = (lerp(x0, x1, u), lerp(y0, y1, u) + 6.0 * math.sin(math.pi * u) + 1.5, max(z0, z1) + 3.6)
        if sp:
            spark.location = sp
            scale(spark, 1)
        else:
            scale(spark, 0)

        # ---------- the rider below, losing the race
        rk = pop_win(t, t_rider, T('payoff') + 0.4, 0.3) * live
        if rk > 0.002:
            x = -8.0 + RIDER_V * max(0.0, t - t_rider)
            zr = CUT - 1.0
            y = hgt(x, zr)
            slope = (hgt(x + 0.8, zr) - hgt(x - 0.8, zr)) / 1.6
            rider.location = (x, y + 0.05 + 0.15 * abs(math.sin(t * 8)), zr)
            rider.rotation_euler = (0, 0, math.atan(slope))
            scale(rider, 1.1 * rk)
            for j, lp in enumerate(rider_legs):
                lp.rotation_euler = (0, 0, 0.7 * math.sin(t * 16 + j * 1.7))
        else:
            scale(rider, 0)

        # ---------- the telephone line made of smoke
        for i, w in enumerate(wires):
            g_ = ramp(t, T('reframe', 'telephone') - 0.1 + 0.12 * abs(i - 4), 0.5, ease.out) * (1 - ramp(t, LOOP - 0.35, 0.25))
            if g_ > 0.01:
                scale(w, g_, 1, 1)
            else:
                scale(w, 0)

    return update, rig
