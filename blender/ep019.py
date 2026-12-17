# Episode 019 — The Church With Stone Crutches (Gothic cathedral). Blender build.
# A medieval town; two masons and a stack of stone; the dream (a white outline of a soaring church). A squat Romanesque
# church grows, cut open toward the camera: thick walls, a round barrel vault, tiny windows, dark inside. It gives way
# to a tall Gothic nave with aisles: a pointed, ribbed vault whose weight runs down the ribs (orange arrows); the roof
# pushes the thin walls outward (red arrows) and they lean; stone arms outside (flying buttresses) reach in and push
# back (green arrows); the walls turn to glass, then to stained glass with a rose window, and coloured light pours onto
# the floor. Payoff: the whole thing rises again over two hundred years (an old mason fades, a young one finishes it);
# at dusk the stone goes dim and the glass glows: a stone skeleton made of light.
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
# The cathedral is cut across the nave at z = CUT and runs back to its end wall at z = CUT - DEP.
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

INK = '#241a13'
C = dict(
    grass='#9fcf6a', top='#c99a64', deep='#b88252', line='#8a6a44', soil='#d6b37c',
    cut='#e6cd9c', inner='#efe2c6', innerDark='#463c55', innerHi='#fbf1dc', outer='#e9d7b0',
    floor='#e3cfa6', floorDark='#3a3247', back='#eadab9', backDark='#3d3550', attic='#8a7462',
    rib='#fbefd2', ribHi='#ffd23f', roof='#5f6f8f', roofCut='#45506b', tile='#c8643c', tileCut='#8f4026',
    found='#cbbd9f', lead='#2f2a38', clear1='#d9eef7', clear2='#bfe1f0', tinyGlass='#fff3b0',
    weight='#ffb02e', push='#ff4a3d', back_='#3cc24f', ghost='#ffffff', pile='#e2cfa4',
    leaf='#6fb45a', trunk='#7a5236',
)
STAIN = ('#e8343f', '#2f6fe0', '#ffcf2e', '#3cb35a', '#9a4fd0', '#ff8a2a', '#1fb5c9', '#e85aa8')

# ---------------------------------------------------------------- dimensions
DEP = 24.0                  # length of the building behind the cut
ZB = CUT - DEP              # inner face of the end wall
# Gothic nave
A, TW = 4.5, 0.9            # nave half width, nave wall thickness
XW = A + TW                 # outer face of the nave wall (= lean pivot)
YS, CV = 17.5, 1.8          # vault springing height, centre offset of the pointed arcs
R_IN, R_EX = A + CV, A + CV + 0.55
ROOF0, ROOFK = 25.0, 1.25   # roof underside: y = ROOF0 + (XW - x) * ROOFK
ROOF_TOP = ROOF0 + XW * ROOFK + 0.75
# aisles
AX0, AX1, AX2 = XW, 9.3, 10.0
AYS, ACV = 7.0, 0.6
AMID, AHALF = (AX0 + AX1) / 2, (AX1 - AX0) / 2
AR_IN, AR_EX = AHALF + ACV, AHALF + ACV + 0.4
AROOF = lambda x: 11.0 - (x - AX0) * (1.3 / (AX2 - AX0))
# buttress piers and flyers
PX0, PX1, PH = 10.6, 12.4, 19.2
FLY_O = (XW, 16.4)          # centre of the flyer's underside ellipse
BAYS = [CUT - 0.62 - 4.8 * k for k in range(5)]
# Romanesque
RA, RT, RH = 4.5, 2.4, 9.0  # nave half width, wall thickness, springing
RR_EX = RA + 1.4
RROOF = lambda x: 11.0 + (RA + RT - x) * 0.942


def deg(a):
    return math.radians(a)


def arc(cx, cy, r, a0, a1, n=12):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def dedupe(pts, eps=1e-4):
    out = []
    for p in pts:
        if not out or abs(p[0] - out[-1][0]) > eps or abs(p[1] - out[-1][1]) > eps:
            out.append(p)
    if len(out) > 2 and abs(out[0][0] - out[-1][0]) < eps and abs(out[0][1] - out[-1][1]) < eps:
        out.pop()
    return out


def ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if a > 0 else list(reversed(pts))


def mirror(pts):
    return [(-x, y) for x, y in pts]


def recenter(o, c):
    o.data.transform(Matrix.Translation((-c[0], -c[1], -c[2])))
    o.location = c
    return o


class Mesh:
    """Closed prisms (a 2D outline in x, y pushed back along z) gathered in one mesh with an ink line."""

    def __init__(self, k=0.28):
        import bmesh
        self.bm = bmesh.new()
        self.mats = []
        self.uv = self.bm.loops.layers.uv.new('UVMap')
        self.k = k

    def mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def prism(self, pts, z0, z1, side, cap=None):
        pts = ccw(dedupe(pts))
        bm = self.bm
        F = [bm.verts.new((x, y, z1)) for x, y in pts]
        B = [bm.verts.new((x, y, z0)) for x, y in pts]
        n = len(pts)
        f = bm.faces.new(F)
        f.material_index = self.mi(cap or side)
        f = bm.faces.new(list(reversed(B)))
        f.material_index = self.mi(side)
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((B[i], B[j], F[j], F[i]))
            f.material_index = self.mi(side)

    def obj(self, name, shadow=True):
        k = self.k
        for f in self.bm.faces:
            f.normal_update()
            n = f.normal
            for lp in f.loops:
                x, y, z = lp.vert.co
                if abs(n.z) >= max(abs(n.x), abs(n.y)):
                    uv = (x, y)
                elif abs(n.x) >= abs(n.y):
                    uv = (z, y)
                else:
                    uv = (x, z)
                lp[self.uv].uv = (uv[0] * k, uv[1] * k)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        o = kit._obj(name, me, None, line=True, shadow=shadow)
        for m in self.mats:
            me.materials.append(m)
        return o


# ---------------------------------------------------------------- section outlines (right half; mirror for the left)
def nave_half():
    th_ea = math.acos((A + CV) / R_EX)
    th_ex = math.acos(CV / R_EX)
    th_in = math.acos(CV / R_IN)
    ext = arc(-CV, YS, R_EX, th_ea, th_ex, 14)
    intr = arc(-CV, YS, R_IN, th_in, 0.0, 16)
    return [(A, 0), (XW, 0), (XW, ROOF0), (A, ROOF0 + TW * ROOFK)] + ext + intr


def nave_extrados():
    """Left-to-right extrados of the whole vault (x from -A to A)."""
    r = arc(-CV, YS, R_EX, math.acos((A + CV) / R_EX), math.acos(CV / R_EX), 14)      # x: A -> 0
    return [(-x, y) for x, y in r] + list(reversed(r))[1:]


def nave_intrados():
    r = arc(-CV, YS, R_IN, 0.0, math.acos(CV / R_IN), 16)                                # x: A -> 0
    return r + [(-x, y) for x, y in reversed(r)][1:]                                     # x: A -> 0 -> -A


def y_in(x):
    x = abs(x)
    return YS + math.sqrt(max(0.0, R_IN ** 2 - (x + CV) ** 2))


def rib_half():
    r_o, r_i = R_IN + 0.05, R_IN - 0.42
    o = arc(-CV, YS, r_o, 0.0, math.acos(CV / r_o), 16)
    i = arc(-CV, YS, r_i, math.acos(CV / r_i), 0.0, 16)
    return [(A - 0.13, 0), (A + 0.05, 0)] + o + i + [(A - 0.13, YS - 0.9)]


def aisle_arcs(r):
    """Pointed arch over the right aisle, x from AX0 to AX1 (left arc then right arc)."""
    cl, cr = AMID + ACV, AMID - ACV
    l = arc(cl, AYS, r, math.acos(max(-1, (AX0 - cl) / r)), math.acos(-ACV / r), 10)
    rr = arc(cr, AYS, r, math.acos(ACV / r), math.acos(min(1, (AX1 - cr) / r)), 10)
    return l + rr[1:]


def aisle_half():
    ext = aisle_arcs(AR_EX)                   # x: AX0 -> AX1
    intr = aisle_arcs(AR_IN)                  # x: AX0 -> AX1
    return [(AX1, 0), (AX2, 0), (AX2, AROOF(AX2)), (AX1, AROOF(AX1))] + list(reversed(ext)) + intr


def nave_roof():
    return [(0, ROOF0 + XW * ROOFK), (XW + 0.6, ROOF0 - 0.6 * ROOFK), (XW + 0.6, ROOF0 - 0.6 * ROOFK + 0.75), (0, ROOF_TOP)]


def aisle_roof():
    x0, x1 = AX0 - 0.1, AX2 + 0.35
    return [(x0, AROOF(x0)), (x1, AROOF(x1)), (x1, AROOF(x1) + 0.45), (x0, AROOF(x0) + 0.45)]


def flyer():
    ox, oy = FLY_O
    under = [(ox + (PX0 - ox) * math.cos(a), oy + 2.9 * math.sin(a)) for a in [math.pi / 2 * i / 14 for i in range(15)]]
    return under + [(XW, 21.6), (PX0, PH)]


def pier():
    return [(PX0, 0), (PX1, 0), (PX1, PH), (PX1 - 0.3, PH), ((PX0 + PX1) / 2, PH + 4.0), (PX0 + 0.3, PH), (PX0, PH)]


def rom_half():
    th0 = math.acos(4.0 / RR_EX)
    ext = arc(0, RH, RR_EX, th0, math.pi / 2, 12)
    intr = arc(0, RH, RA, math.pi / 2, 0.0, 14)
    return [(RA, 0), (RA + RT, 0), (RA + RT, 11.0), (4.0, RROOF(4.0))] + ext + intr


def rom_roof():
    x1 = RA + RT + 0.6
    return [(0, RROOF(0)), (x1, RROOF(x1)), (x1, RROOF(x1) + 0.9), (0, RROOF(0) + 0.9)]


# ---------------------------------------------------------------- flat decals: windows
def lancet(cx, y0, w, h, n=6):
    c = w * 0.25
    r = w / 2 + c
    y1 = y0 + h - math.sqrt(r * r - c * c)
    ra = arc(cx - c, y1, r, 0.0, math.acos(c / r), n)
    la = arc(cx + c, y1, r, math.pi - math.acos(c / r), math.pi, n)
    return dedupe([(cx - w / 2, y0), (cx + w / 2, y0)] + ra + la[1:]), y1


def shrink(pts, d):
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    out = []
    for x, y in pts:
        dx, dy = x - cx, y - cy
        L = math.hypot(dx, dy) or 1
        out.append((x - dx / L * d, y - dy / L * d))
    return out


def grow(pts, d):
    return shrink(pts, -d)


def win_decal(mb, to3d, cx, y0, w, h, cols, r, lead=None, rows=0.95, m=0.07):
    """A lancet window: a lead shape with glass panes set into it. to3d(u, v, layer) -> 3D point."""
    outline, y1 = lancet(cx, y0, w, h)
    mb.face([to3d(u, v, 0) for u, v in grow(outline, 0.09)], lead or C['lead'])
    ncol = 1 if w < 1.0 else (2 if w < 2.2 else 3)
    nrow = max(1, round((y1 - y0) / rows))
    cw, rh = w / ncol, (y1 - y0) / nrow
    for i in range(ncol):
        for j in range(nrow):
            u0, v0 = cx - w / 2 + i * cw + m, y0 + j * rh + m
            u1, v1 = cx - w / 2 + (i + 1) * cw - m, y0 + (j + 1) * rh - m
            mb.face([to3d(u0, v0, 1), to3d(u1, v0, 1), to3d(u1, v1, 1), to3d(u0, v1, 1)], r.choice(cols))
    top = [(u, v) for u, v in outline if v >= y1 - 1e-6]
    mb.face([to3d(u, v + 0.02, 1) for u, v in shrink(ccw(top), m * 1.4)], r.choice(cols))


def rose_decal(mb, to3d, cx, cy, R, cols, r):
    pts = [(cx + (R + 0.15) * math.cos(2 * math.pi * i / 40), cy + (R + 0.15) * math.sin(2 * math.pi * i / 40)) for i in range(40)]
    mb.face([to3d(u, v, 0) for u, v in pts], C['lead'])
    mb.face([to3d(cx + 0.5 * math.cos(2 * math.pi * i / 16), cy + 0.5 * math.sin(2 * math.pi * i / 16), 1) for i in range(16)], STAIN[2])
    n = 12
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n + 0.05, 2 * math.pi * (k + 1) / n - 0.05
        for (r0, r1, col) in ((0.68, R * 0.62, STAIN[k % 2]), (R * 0.62 + 0.1, R - 0.08, STAIN[(k + 2) % 2 + 4 if k % 3 else 2])):
            ring = [(cx + r0 * math.cos(a0 + (a1 - a0) * i / 3), cy + r0 * math.sin(a0 + (a1 - a0) * i / 3)) for i in range(4)]
            ring += [(cx + r1 * math.cos(a1 - (a1 - a0) * i / 4), cy + r1 * math.sin(a1 - (a1 - a0) * i / 4)) for i in range(5)]
            mb.face([to3d(u, v, 1) for u, v in ring], col)


def plane_back(z):
    return lambda u, v, l: (u, v, z + 0.012 * l)


def plane_side(x, s):
    """A decal on a wall face at x, facing the nave (s = +1: the right wall, seen facing -x)."""
    return lambda u, v, l: (x - s * 0.012 * l, v, u)


def plane_cut(s):
    return lambda u, v, l: (s * u, v, CUT + 0.02 + 0.012 * l)


# ---------------------------------------------------------------- stage
def build_stage():
    import backdrop as bd
    out = {}
    gM = toon(C['grass'], tex=TEX('grass'), name='grass')
    xs = breaks((-400, -80, 10), (-80, 80, 1.0), (80, 400, 10))
    out['ground'] = sheet(xs, breaks((-30, CUT, 1.0)), lambda x, z: (x, 0.0, z), gM, uv=lambda x, z: (x / 9, z / 9))
    out['far'] = sheet(xs, breaks((-300, -28, 6.0)), lambda x, z: (x, 0.05, z), gM, uv=lambda x, z: (x / 9, z / 9), line=False)
    YB = -60.0
    faceM = toon(C['soil'], tex=TEX('soil'), flat=True, name='soilFace')
    out['face'] = sheet(xs, breaks((0, 1, 0.05)), lambda x, v: (x, YB * (1 - v), CUT), faceM, uv=lambda x, v: (x / 8, YB * (1 - v) / 8))
    before = set(bpy.data.objects)
    L1 = lambda x: -2.0 + 0.15 * math.sin(x * 0.23 + 1)
    L2 = lambda x: -11.0 + 0.3 * math.sin(x * 0.17 + 2)
    mb = bd.MB(uv=lambda x, y, z: (x / 8, y / 8))
    topM = toon(C['top'], tex=TEX('soil'), flat=True, name='topsoil')
    deepM = toon(C['deep'], tex=TEX('soil'), flat=True, name='deepsoil')
    xf = breaks((-200, 200, 0.5))
    for a, b in zip(xf, xf[1:]):
        mb.face([(a, L1(a), CUT + 0.01), (b, L1(b), CUT + 0.01), (b, 0.0, CUT + 0.01), (a, 0.0, CUT + 0.01)], topM)
        mb.face([(a, L2(a) - 30, CUT + 0.01), (b, L2(b) - 30, CUT + 0.01), (b, L2(b), CUT + 0.01), (a, L2(a), CUT + 0.01)], deepM)
    mb.obj('layers')
    mb = bd.MB()
    for f in (L1, L2):
        pts = [(x, f(x)) for x in xf]
        for i in range(0, len(pts) - 1, 40):
            mb.stroke(pts[i:i + 41], 0.07, CUT + 0.02, C['line'], steps=160, round_ends=False)
    mb.stroke([(x, -0.05) for x in xf[::4]], 0.05, CUT + 0.02, '#5d8f3a', steps=200, round_ends=False)
    mb.obj('layer_lines')
    r = random.Random(19)
    mb = bd.MB()
    for i in range(380):
        x, y = -110 + 220 * r.random(), -50 + 49 * r.random()
        if abs(x) < 13.6 and y > -5.0:
            continue
        rad = 0.12 + 0.2 * r.random()
        sd = r.randrange(999)
        mb.oval(x, y, CUT + 0.03, rad + 0.05, rad * 0.7 + 0.05, INK, seed=sd, wob=0.06)
        mb.oval(x, y, CUT + 0.033, rad, rad * 0.7, r.choice(('#efe3cf', '#e2d3bb', '#d6c4a6')), seed=sd, wob=0.06)
    mb.obj('pebbles')
    bd._stash([o for o in bpy.data.objects if o not in before])
    # trees framing the site
    lM, tM = toon(C['leaf'], name='leaf'), toon(C['trunk'], name='trunk')
    for x, z, s in ((-15.8, CUT - 3.0, 1.2), (16.2, CUT - 4.0, 1.3), (-19.5, CUT - 9.0, 1.4), (20.0, CUT - 10.0, 1.2), (-24, CUT - 2, 1.3), (25, CUT - 3, 1.3)):
        group(at(cyl(0.2 * s, 0.25 * s, 2.2 * s, tM, seg=8), x, 1.1 * s, z), at(ball(1.4 * s, lM, sy=1.1, seg=16), x, 3.2 * s, z), name='tree')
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
    hang(bd.curtain('hills_far', xs, lambda x: 4.0 + 3.0 * d1(x), -260, toon('#b9d3a8', flat=True), toon('#6f8f62', flat=True), 0.3))
    # a medieval town: pale walls, dark timber, steep red and brown roofs, a few towers
    mb = bd.MB()
    r = random.Random(23)
    x = -260.0
    walls = ('#f4e6c8', '#efd9b0', '#f8eedb', '#e8cfa2')
    roofs = ('#b8553a', '#9a4a34', '#c8643c', '#7d5a4a')
    while x < 260:
        bw = 4 + 4 * r.random()
        bh = 4 + 4 * r.random()
        z = -150
        if r.random() < 0.08:
            tw = 3.2
            mb.face([(x, 0, z), (x + tw, 0, z), (x + tw, bh + 9, z), (x, bh + 9, z)], '#e3d2b0')
            mb.face([(x - 0.4, bh + 9, z + 0.1), (x + tw + 0.4, bh + 9, z + 0.1), (x + tw / 2, bh + 15, z + 0.1)], '#5f6f8f')
            x += tw + 1.5
            continue
        mb.face([(x, 0, z), (x + bw, 0, z), (x + bw, bh, z), (x, bh, z)], r.choice(walls))
        for k in range(1, int(bw // 1.6)):
            mb.face([(x + k * 1.6 - 0.12, 0.3, z + 0.1), (x + k * 1.6 + 0.12, 0.3, z + 0.1), (x + k * 1.6 + 0.12, bh, z + 0.1), (x + k * 1.6 - 0.12, bh, z + 0.1)], '#7a5236')
        mb.face([(x - 0.4, bh, z + 0.2), (x + bw + 0.4, bh, z + 0.2), (x + bw / 2, bh + bw * 0.75, z + 0.2)], r.choice(roofs))
        x += bw + 0.3 + 1.6 * r.random()
    hang(mb.obj('town'))
    sky = dict(sun=bd._sun(), clouds=bd._clouds()[:3])
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky


# ---------------------------------------------------------------- the buildings
def mats():
    M_ = dict(
        cut=toon(C['cut'], tex=TEX('bricks'), name='stoneCut'),
        inner=toon(C['inner'], name='stoneIn'),
        outer=toon(C['outer'], name='stoneOut'),
        rib=toon(C['rib'], name='rib'),
        floor=toon(C['floor'], tex=TEX('plaster'), name='floor'),
        back=toon(C['back'], name='backWall'),
        attic=toon(C['attic'], name='attic'),
        roof=toon(C['roof'], name='roof'), roofCut=toon(C['roofCut'], name='roofCut'),
        tile=toon(C['tile'], name='tile'), tileCut=toon(C['tileCut'], name='tileCut'),
    )
    return M_


def build_rom(M_):
    """The squat Romanesque church: one mesh, plus its tiny windows (colours start as the wall)."""
    z0 = ZB - 1.0
    m = Mesh()
    for s in (1, -1):
        pts = rom_half() if s > 0 else mirror(rom_half())
        m.prism(pts, z0, CUT, M_['inner'], M_['cut'])
        m.prism(rom_roof() if s > 0 else mirror(rom_roof()), z0, CUT - 0.01, M_['tile'], M_['tileCut'])
    # end wall and the little attic above the vault
    intr = arc(0, RH, RA, 0, math.pi, 24)
    m.prism([(-RA, 0), (RA, 0)] + intr, z0, ZB, M_['back'])
    ext = arc(0, RH, RR_EX, math.acos(4.0 / RR_EX), math.pi - math.acos(4.0 / RR_EX), 16)
    m.prism([(4.0, RROOF(4.0)), (0, RROOF(0)), (-4.0, RROOF(4.0))] + list(reversed(ext)), z0, ZB, M_['attic'])
    body = m.obj('romanesque')
    # tiny windows
    import backdrop as bd
    leadM = toon(C['inner'], flat=True, name='romLead')
    glassM = toon(C['inner'], flat=True, name='romGlass')
    mb = bd.MB()
    rr = random.Random(3)
    for cx in (-2.0, 2.0):
        win_decal(mb, plane_back(ZB), cx, 5.2, 0.6, 1.5, [glassM], rr, lead=leadM)
    for s in (1, -1):
        for k in range(5):
            zc = CUT - 2.6 - 4.6 * k
            win_decal(mb, plane_side(s * RA - s * 0.02, s), zc, 5.4, 0.7, 1.5, [glassM], rr, lead=leadM)
        # the window through the thick wall, in section: a splayed slot
        sl = [(RA - 0.01, 5.0), (RA + RT + 0.01, 5.7), (RA + RT + 0.01, 6.5), (RA - 0.01, 7.2)]
        mb.face([(s * x, y, CUT + 0.02) for x, y in sl], leadM)
        g = [(RA + RT - 0.45, 5.62), (RA + RT - 0.25, 5.66), (RA + RT - 0.25, 6.54), (RA + RT - 0.45, 6.58)]
        mb.face([(s * x, y, CUT + 0.032) for x, y in g], glassM)
    wins = no_shadow(mb.obj('romWindows'))
    # foundations on the soil face
    fm = bd.MB(uv=lambda x, y, z: (x / 2, y / 2))
    fM = toon(C['found'], tex=TEX('bricks'), flat=True, name='romFound')
    for s in (1, -1):
        x0, x1 = sorted((s * (RA - 0.4), s * (RA + RT + 0.4)))
        fm.face([(x0 - 0.07, -2.47, CUT + 0.04), (x1 + 0.07, -2.47, CUT + 0.04), (x1 + 0.07, 0.0, CUT + 0.04), (x0 - 0.07, 0.0, CUT + 0.04)], INK)
        fm.face([(x0, -2.4, CUT + 0.043), (x1, -2.4, CUT + 0.043), (x1, 0.0, CUT + 0.043), (x0, 0.0, CUT + 0.043)], fM)
    found = fm.obj('romFound')
    g = group(body, wins, found, name='rom')
    return dict(g=g, lead=leadM, glass=glassM, wins=wins)


def build_gothic(M_):
    import backdrop as bd
    z0 = ZB - 1.0
    G = {}
    # the two halves of the nave: wall + vault + ribs, each leaning about the outer foot of its wall
    for s in (1, -1):
        sx = (lambda pts: pts) if s > 0 else mirror
        m = Mesh()
        m.prism(sx(nave_half()), z0, CUT, M_['inner'], M_['cut'])
        for zk in BAYS:
            m.prism(sx(rib_half()), zk - 0.22, zk + 0.22, M_['rib'])
        half = m.obj(f'naveHalf{s}')
        tubes = []
        for k in range(len(BAYS) - 1):
            za, zb = BAYS[k], BAYS[k + 1]
            zm = (za + zb) / 2
            for zs in (za, zb):
                pts = []
                for i in range(11):
                    u = i / 10
                    x = A * (1 - u)
                    pts.append((s * x, y_in(x) - 0.2 - 0.25 * (1 - u) * (1 - u), lerp(zs, zm, u)))
                tubes.append(tube(pts, 0.17, M_['rib'], steps=14, seg=8))
        diag = join(*tubes, name=f'diag{s}')
        rf = Mesh()
        rf.prism(sx(nave_roof()), z0, CUT - 0.01, M_['roof'], M_['roofCut'])
        roof = rf.obj(f'roof{s}')
        recenter(roof, (s * XW, ROOF0, 0))
        g = group(name=f'lean{s}')
        g.location = (s * XW, 0, 0)
        mid = group(half, diag, name=f'body{s}')
        mid.parent = g
        mid.location = (0, 0, 0)
        for o in (half, diag):
            o.location = (-s * XW, 0, 0)
        roof.parent = g
        roof.location = (0, ROOF0, 0)
        G[s] = dict(g=g, body=mid, roof=roof)
    # aisles (both sides) with their roofs
    m = Mesh()
    for s in (1, -1):
        sx = (lambda pts: pts) if s > 0 else mirror
        m.prism(sx(aisle_half()), z0, CUT - 0.03, M_['inner'], M_['cut'])
    G['aisles'] = m.obj('aisles')
    m = Mesh()
    for s in (1, -1):
        sx = (lambda pts: pts) if s > 0 else mirror
        m.prism(sx(aisle_roof()), z0, CUT - 0.04, M_['roof'], M_['roofCut'])
    G['aroof'] = recenter(m.obj('aisleRoofs'), (0, 9.6, 0))
    # end walls
    m = Mesh()
    m.prism([(-A, 0), (A, 0)] + nave_intrados(), z0, ZB, M_['back'])
    m.prism([(A, ROOF0 + TW * ROOFK), (0, ROOF0 + XW * ROOFK), (-A, ROOF0 + TW * ROOFK)] + nave_extrados(), z0, ZB, M_['attic'])
    for s in (1, -1):
        sx = (lambda pts: pts) if s > 0 else mirror
        intr = aisle_arcs(AR_IN)
        ext = aisle_arcs(AR_EX)
        m.prism(sx([(AX0, 0), (AX1, 0)] + list(reversed(intr))), z0, ZB, M_['back'])
        m.prism(sx([(AX1, AROOF(AX1)), (AX0, AROOF(AX0))] + ext), z0, ZB, M_['attic'])
    G['back'] = m.obj('endWalls')
    # buttress piers and the flyers
    m = Mesh()
    for s in (1, -1):
        sx = (lambda pts: pts) if s > 0 else mirror
        for zk in BAYS[:1]:
            m.prism(sx(pier()), zk - 0.6, zk + 0.6, M_['outer'], M_['cut'])
    G['piers'] = m.obj('piers')
    for s in (1, -1):
        sx = (lambda pts: pts) if s > 0 else mirror
        m = Mesh()
        for zk in BAYS[:1]:
            m.prism(sx(flyer()), zk - 0.5, zk + 0.5, M_['outer'], M_['cut'])
        G[('fly', s)] = recenter(m.obj(f'flyers{s}'), (s * PX0, 17.8, 0))
    # foundations on the soil face
    fm = bd.MB(uv=lambda x, y, z: (x / 2, y / 2))
    fM = toon(C['found'], tex=TEX('bricks'), flat=True, name='gFound')
    for s in (1, -1):
        for a, b, d in ((A - 0.3, XW + 0.3, -3.4), (AX1 - 0.3, AX2 + 0.3, -2.2)):
            x0, x1 = sorted((s * a, s * b))
            fm.face([(x0 - 0.07, d - 0.07, CUT + 0.04), (x1 + 0.07, d - 0.07, CUT + 0.04), (x1 + 0.07, 0.0, CUT + 0.04), (x0 - 0.07, 0.0, CUT + 0.04)], INK)
            fm.face([(x0, d, CUT + 0.043), (x1, d, CUT + 0.043), (x1, 0.0, CUT + 0.043), (x0, 0.0, CUT + 0.043)], fM)
    G['found'] = fm.obj('gFound')
    fm = bd.MB(uv=lambda x, y, z: (x / 2, y / 2))
    for s in (1, -1):
        x0, x1 = sorted((s * (PX0 - 0.4), s * (PX1 + 0.4)))
        fm.face([(x0 - 0.07, -4.27, CUT + 0.04), (x1 + 0.07, -4.27, CUT + 0.04), (x1 + 0.07, 0.0, CUT + 0.04), (x0 - 0.07, 0.0, CUT + 0.04)], INK)
        fm.face([(x0, -4.2, CUT + 0.043), (x1, -4.2, CUT + 0.043), (x1, 0.0, CUT + 0.043), (x0, 0.0, CUT + 0.043)], fM)
    G['pfound'] = fm.obj('pFound')
    # aisle floors (the nave floor is shared with the Romanesque church)
    m = Mesh()
    for s in (1, -1):
        sx = (lambda pts: pts) if s > 0 else mirror
        m.prism(sx([(AX0, -0.3), (AX1, -0.3), (AX1, 0.12), (AX0, 0.12)]), ZB, CUT - 0.05, M_['floor'], M_['cut'])
    G['afloor'] = m.obj('aisleFloors')
    return G


def build_floor(M_):
    m = Mesh()
    m.prism([(-A, -0.3), (A, -0.3), (A, 0.12), (-A, 0.12)], ZB, CUT - 0.05, M_['floor'], M_['cut'])
    return m.obj('naveFloor')


def build_glass():
    """Three sets of windows: the small early ones, big clear ones, stained ones (+ rose), and the light."""
    import backdrop as bd
    W = {}
    clear = [toon(C['clear1'], flat=True, name='clear1'), toon(C['clear2'], flat=True, name='clear2')]
    stain = [toon(c, flat=True, name=f'stain{i}') for i, c in enumerate(STAIN)]
    W['stainM'] = stain
    bays = [((BAYS[k] + BAYS[k + 1]) / 2 if k < 4 else (BAYS[4] + ZB) / 2) for k in range(5)]

    # small windows (Gothic, before the glass): on the end walls and the aisle walls
    rr = random.Random(7)
    mb = bd.MB()
    for cx in (-1.3, 1.3):
        win_decal(mb, plane_back(ZB), cx, 7.5, 1.2, 5.0, clear, rr)
    for s in (1, -1):
        win_decal(mb, plane_back(ZB), s * AMID, 2.4, 0.9, 3.2, clear, rr)
        for zc in bays:
            win_decal(mb, plane_side(s * (AX1 - 0.02), s), zc, 2.4, 1.2, 3.4, clear, rr)
    W['small'] = no_shadow(mb.obj('winSmall'))
    # small clerestory windows on the nave walls (they lean with the walls)
    for s in (1, -1):
        mb = bd.MB()
        for zc in bays:
            win_decal(mb, plane_side(s * (A - 0.02), s), zc, 12.0, 1.3, 4.0, clear, rr)
        W[('smallN', s)] = no_shadow(mb.obj(f'winSmallN{s}'))

    def big(cols, seed, d):
        r = random.Random(seed)
        out = {}
        plane_back = lambda z: (lambda u, v, l: (u, v, z + 0.012 * (l + d)))
        plane_side = lambda x, s: (lambda u, v, l: (x - s * 0.012 * (l + d), v, u))
        plane_cut = lambda s: (lambda u, v, l: (s * u, v, CUT + 0.02 + 0.012 * (l + d)))
        mb = bd.MB()
        for cx in (-1.9, 1.9):
            win_decal(mb, plane_back(ZB), cx, 2.2, 2.5, 13.6, cols, r)
        out['backL'] = recenter(mb.obj('wBack'), (0, 2.2, 0))
        mb = bd.MB()
        for s in (1, -1):
            win_decal(mb, plane_back(ZB), s * AMID, 0.9, 2.1, 5.1, cols, r)
            for zc in bays:
                win_decal(mb, plane_side(s * (AX1 - 0.02), s), zc, 1.0, 3.3, 5.8, cols, r)
        out['aisle'] = recenter(mb.obj('wAisle'), (0, 0.9, 0))
        mb = bd.MB()
        for s in (1, -1):
            for zc in bays:
                win_decal(mb, plane_side(s * (A - 0.02), s), zc, 9.9, 3.5, 7.4, cols, r)
        out['nave'] = recenter(mb.obj('wNave'), (0, 9.9, 0))
        # the nave and aisle windows on the cut face grow from their own sills (one object each: a shared
        # origin made the upper one slide up the pier — flicker catcher)
        mb, mb2 = bd.MB(), bd.MB()
        for s in (1, -1):
            win_decal(mb, plane_cut(s), A + TW / 2, 10.2, 0.6, 7.0, cols, r, m=0.06, rows=0.8)
            win_decal(mb2, plane_cut(s), AX1 + (AX2 - AX1) / 2, 1.2, 0.42, 5.4, cols, r, m=0.05, rows=0.8)
        out['cut'] = recenter(mb.obj('wCut'), (0, 10.2, 0))
        out['cutA'] = recenter(mb2.obj('wCutA'), (0, 1.2, 0))
        for o in out.values():
            no_shadow(o)
        return out
    W['clear'] = big(clear, 11, 2)
    W['stain'] = big(stain, 12, 4)
    mb = bd.MB()
    rose_decal(mb, plane_back(ZB + 0.03), 0, 19.6, 2.55, stain, random.Random(2))
    W['rose'] = no_shadow(recenter(mb.obj('rose'), (0, 19.6, ZB)))

    # coloured light: shafts from the windows down to the floor, and pools on the floor
    shM = [toon(c, flat=True, alpha=0.3, name=f'shaft{i}') for i, c in enumerate(STAIN)]
    poM = [toon(c, flat=True, alpha=0.55, name=f'pool{i}') for i, c in enumerate(STAIN)]
    W['shaftM'], W['poolM'] = shM, poM
    mb = bd.MB()
    pools = bd.MB()
    k = 0
    for bi, zc in enumerate(bays[:4]):
        for s in (1, -1):
            z = zc + (0.25 if s > 0 else -0.25)
            for (wa, wb, fa, fb) in (((s * A, 16.6), (s * A, 10.6), (-s * 0.6, 0.13), (-s * 3.9, 0.13)),
                                     ((s * AX1, 6.4), (s * AX1, 1.6), (s * 7.9, 0.13), (s * 5.7, 0.13))):
                for j in range(3):
                    u0, u1 = j / 3, (j + 1) / 3
                    p = lambda a, b, u: (lerp(a[0], b[0], u), lerp(a[1], b[1], u))
                    q = [p(wa, wb, u0), p(wa, wb, u1), p(fb, fa, 1 - u1), p(fb, fa, 1 - u0)]
                    mb.face([(x, y, z) for x, y in q], shM[(k + j) % len(shM)])
                    fx = lerp(fa[0], fb[0], (u0 + u1) / 2)
                    pts = [(fx + 0.62 * math.cos(2 * math.pi * i / 16), 0.15 + 0.004 * j, z + 0.85 * math.sin(2 * math.pi * i / 16)) for i in range(16)]
                    pools.face(pts, poM[(k + j) % len(poM)])
                k += 1
    W['shafts'] = no_shadow(mb.obj('shafts'))
    W['pools'] = no_shadow(pools.obj('pools'))
    return W


def arrow_obj(name, color, L=2.0, w=0.4, head=1.0, hw=0.62):
    """A fat flat arrow pointing +x with its tip at the origin."""
    import backdrop as bd
    mb = bd.MB()
    a = 0.1
    shaft = [(-L, -w / 2), (-head * 0.85, -w / 2), (-head * 0.85, w / 2), (-L, w / 2)]
    tri = [(-head, -hw), (0.0, 0.0), (-head, hw)]
    mb.face([(-L - a, -w / 2 - a, 0), (-head * 0.8, -w / 2 - a, 0), (-head * 0.8, w / 2 + a, 0), (-L - a, w / 2 + a, 0)], INK)
    mb.face([(-head - a * 0.8, -hw - a * 1.6, 0), (a * 1.9, 0.0, 0), (-head - a * 0.8, hw + a * 1.6, 0)], INK)
    mb.face([(x, y, 0.01) for x, y in shaft], color)
    mb.face([(x, y, 0.012) for x, y in tri], color)
    return no_shadow(mb.obj(name))


def build_ghost():
    import backdrop as bd
    lM = toon(C['ghost'], flat=True, alpha=0.95, name='ghostLine')
    fM = toon('#fff4c8', flat=True, alpha=0.38, name='ghostFill')
    right = [(0, ROOF_TOP), (XW + 0.6, ROOF0 - 0.6 * ROOFK + 0.4), (XW, 21.0), (PX0, 18.4), (PX0, PH), ((PX0 + PX1) / 2, PH + 4.0), (PX1, PH), (PX1, 0)]
    outline = right + list(reversed(mirror(right)))[:-1]
    mb = bd.MB()
    # fill: nave block + aisles + piers (non-overlapping pieces)
    zf = -0.02
    mb.face([(x, y, zf) for x, y in [(-XW, 0), (XW, 0), (XW, ROOF0), (0, ROOF_TOP), (-XW, ROOF0)]], fM)
    for s in (1, -1):
        mb.face([(s * x, y, zf) for x, y in ccw([(XW, 0), (AX2, 0), (AX2, AROOF(AX2)), (XW, AROOF(XW))])], fM)
        mb.face([(s * x, y, zf) for x, y in ccw(pier())], fM)
    for a, b in zip(outline, outline[1:]):
        mb.stroke([a, b], 0.42, 0.0, lM, steps=2)
    for s in (1, -1):
        mb.stroke([(s * A, 0.2), (s * A, YS)], 0.22, 0.0, lM, steps=2)
        mb.stroke([(s * AX1, 0.2), (s * AX1, AYS)], 0.22, 0.0, lM, steps=2)
    ii = nave_intrados()
    for a, b in zip(ii, ii[1:]):
        mb.stroke([a, b], 0.22, 0.0, lM, steps=2)
    o = no_shadow(mb.obj('ghost'))
    o.location = (0, 0, CUT - 4.0)
    return o, lM, fM


def build_pile():
    sM = toon(C['pile'], tex=TEX('plaster'), name='blocks')
    parts = []
    r = random.Random(4)
    for row, n in enumerate((4, 3, 2)):
        for i in range(n):
            x = (i - (n - 1) / 2) * 1.05 + 0.08 * r.random()
            parts.append(at(box(1.0, 0.55, 0.75, [sM]), x, 0.29 + row * 0.56, 0.03 * r.random(), rot=(0, 0.15 * (r.random() - 0.5), 0)))
    g = join(*parts, name='pile')
    g.location = (0.0, 0.0, CUT - 3.2)
    return g


# ---------------------------------------------------------------- paths for flowing arrows
class Path:
    def __init__(self, pts):
        self.p = pts
        self.L = [0.0]
        for a, b in zip(pts, pts[1:]):
            self.L.append(self.L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.total = self.L[-1]

    def at(self, s):
        s = max(0.0, min(self.total - 1e-6, s))
        for i in range(len(self.p) - 1):
            if self.L[i + 1] >= s:
                a, b = self.p[i], self.p[i + 1]
                u = (s - self.L[i]) / max(1e-6, self.L[i + 1] - self.L[i])
                return lerp(a[0], b[0], u), lerp(a[1], b[1], u), math.atan2(b[1] - a[1], b[0] - a[0])
        a, b = self.p[-2], self.p[-1]
        return b[0], b[1], math.atan2(b[1] - a[1], b[0] - a[0])


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')
    PA, PF = T('payoff', 'took'), T('payoff', 'finished')

    rig = CameraRig()
    key = rig.key
    HOOK = cam(0.0, 5.2, 11.5, 9)
    TITLE = cam(0.0, 19.5, 32, 8)
    key(0, 0.01, HOOK)
    key(T('hook', 'church') - 0.1, 1.5, cam(0.0, 15.5, 31, 8))
    key(T('hook', 'already') - 0.2, 1.3, cam(0.0, 6.5, 19, 9))
    key(T('dark', 'thick') - 0.2, 1.2, cam(0.0, 8.8, 21, 8))
    key(T('dark', 'tiny') - 0.3, 1.0, cam(0.0, 8.0, 17.5, 7))
    key(T('arch', 'make') - 0.1, 1.4, cam(0.0, 15.5, 30, 8))
    key(T('arch', 'push') - 0.3, 1.2, cam(0.0, 12.8, 19.5, 6))
    key(T('t_arch') - 0.3, 1.2, TITLE)
    key(T('push', 'still') - 0.2, 1.2, cam(0.0, 16.5, 23, 6))
    key(T('fly') - 0.1, 1.3, cam(0.0, 15.0, 29, 7))
    key(T('t_fly') - 0.3, 1.0, TITLE)
    key(T('glass', 'barely') - 0.1, 1.2, cam(0.0, 13.5, 26, 7))
    key(T('windows', 'giant') - 0.3, 1.4, cam(0.0, 11.8, 22.5, 5))
    key(T('t_windows') - 0.3, 1.0, TITLE)
    key(PA - 0.3, 1.0, cam(0.0, 19.0, 32, 8))
    key(T('payoff', 'people') - 0.1, 1.3, cam(0.0, 13.0, 25, 7))
    key(T('reframe') - 0.1, 1.4, cam(0.0, 16.0, 30, 8))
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
        print('[ep019] far scenery not used:', repr(e))
    M_ = mats()
    floor = build_floor(M_)
    R = build_rom(M_)
    G = build_gothic(M_)
    W = build_glass()
    ghost, ghostL, ghostF = build_ghost()
    pile = build_pile()
    for s in (1, -1):                        # the early clerestory windows lean with their wall
        o = W[('smallN', s)]
        o.parent = G[s]['g']
        o.location = (-s * XW, 0, 0)

    # arrows
    flow = {s: [arrow_obj(f'flow{s}{i}', C['weight'], L=1.5, w=0.38, head=0.85, hw=0.55) for i in range(4)] for s in (1, -1)}
    outA = {s: arrow_obj(f'out{s}', C['push'], L=2.8, w=0.5, head=1.1, hw=0.75) for s in (1, -1)}
    inA = {s: arrow_obj(f'in{s}', C['back_'], L=3.0, w=0.5, head=1.1, hw=0.75) for s in (1, -1)}
    rmid = (R_IN + R_EX) / 2
    vault_path = arc(-CV, YS, rmid, math.acos(CV / rmid) - 0.02, 0.0, 12)
    P_rib = {s: Path([(s * x, y) for x, y in vault_path + [(A + 0.05, YS - 0.6), (A + 0.05, 0.6)]]) for s in (1, -1)}
    vp2 = arc(-CV, YS, rmid, math.acos(CV / rmid) - 0.02, 0.33, 8)
    fpath = [vp2[-1], (XW + 0.3, 20.15), (8.2, 19.0), (PX0 + 0.2, 17.6), ((PX0 + PX1) / 2, 16.8), ((PX0 + PX1) / 2, 0.8)]
    fpath = [vp2[-1], (XW + 0.3, 20.0), (8.2, 19.2), (PX0 + 0.2, 18.0), ((PX0 + PX1) / 2, 17.4), ((PX0 + PX1) / 2, 0.8)]
    P_fly = {s: Path([(s * x, y) for x, y in vp2[:-1] + fpath]) for s in (1, -1)}

    import figures
    saved = dict(figures.PAL)
    figures.PAL.update(robe='#8a6a4f', trim='#e9dcc0', turban='#f4f2ee', turban2='#e6e3dc', trouser='#5a4a3c')
    old = figures.make_man()
    figures.PAL.update(saved)
    figures.PAL.update(robe='#5b8fd6', trim='#f6e7bd', turban='#e0526b', turban2='#c94660', trouser='#3f4f6a')
    young = figures.make_man()
    figures.PAL.update(saved)

    def place(m, x, z, face, s, y=0.12):
        m.root.location = (x, y, z)
        rot(m.root, 0, face, 0)
        scale(m.root, s)

    # ---------------- schedules
    t_rom_in, t_rom_out = T('dark', 'thick') - 0.1, T('arch', 'so') + 0.05
    t_g = T('arch', 'roof') - 0.15

    def rebuild(t, normal, a, b):
        """normal scale before the payoff; the payoff sinks everything and builds it again between PA+a and PA+b."""
        if t < PA - 0.45:
            return normal(t)
        if t < PA:
            return normal(PA - 0.45) * (1 - ramp(t, PA - 0.45, 0.4, ease.in_))
        return ramp(t, PA + a, b - a, ease.inOut)

    def lean_deg(t):
        a = 3.0 * ramp(t, T('push', 'thin') - 0.1, T('push', 'over') - T('push', 'thin') + 0.4, ease.inOut)
        a += 0.5 * math.sin((t - T('push', 'thin')) * 7.0) * win(t, T('push', 'thin'), T('fly', 'lean'), 0.4, 0.5)
        a *= 1 - ramp(t, T('fly', 'push') - 0.15, 0.7, ease.inOut)
        return a

    def light_level(t):
        """Interior stone: 0 dark .. 1 normal .. 2 bright."""
        v = ramp(t, t_rom_in, 0.6) - ramp(t, T('dark', 'inside') - 0.1, 1.0)
        v += 0.8 * ramp(t, t_g, 1.0)
        v += 1.2 * ramp(t, T('glass', 'most') - 0.1, 1.2)
        return v

    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = 1 - ramp(t, LOOP, 0.3, ease.in_)
        dusk = ramp(t, T('reframe', 'stone') - 0.3, 1.6) * live
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 55
            sky_['sun'].location[1] = 92 - 95 * dusk
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.4 + i * 0.15)

        # ---------- sky and the dusk at the end
        sky(mix_hex('#8ed0f4', '#3d3f86', dusk), mix_hex('#e6f6fc', '#f6a46a', dusk))
        tint('#8a7ab8', 0.12 * dusk)

        # ---------- interior light
        lv = light_level(t)
        if t > PA - 0.45:
            lv = 1.8
        inner = mix_hex(C['innerDark'], C['inner'], clamp01(lv)) if lv < 1 else mix_hex(C['inner'], C['innerHi'], clamp01(lv - 1))
        floorc = mix_hex(C['floorDark'], C['floor'], clamp01(lv)) if lv < 1 else mix_hex(C['floor'], '#f6e8c8', clamp01(lv - 1))
        backc = mix_hex(C['backDark'], C['back'], clamp01(lv)) if lv < 1 else mix_hex(C['back'], '#fbf1dc', clamp01(lv - 1))
        set_color(M_['inner'], mix_hex(inner, '#4f4270', dusk * 0.8))
        set_color(M_['floor'], mix_hex(floorc, '#6a5a86', dusk * 0.6))
        set_color(M_['back'], mix_hex(backc, '#3f3460', dusk * 0.85))
        set_color(M_['cut'], mix_hex(C['cut'], '#6a5884', dusk * 0.8))
        set_color(M_['outer'], mix_hex(C['outer'], '#6a5884', dusk * 0.8))
        set_color(M_['attic'], mix_hex(C['attic'], '#2f2a44', clamp01(1 - lv) * 0.6 + dusk * 0.5))
        ribhi = win(t, T('arch', 'few') - 0.1, T('t_arch') + 0.2, 0.3, 0.4)
        set_color(M_['rib'], mix_hex(mix_hex(C['rib'], C['ribHi'], ribhi), '#8a78a8', dusk * 0.7))

        # ---------- the hook: masons, the stack of stone, the dream outline
        gk = pop_win(t, T('hook', 'church') - 0.05, T('hook', 'already') + 0.25, 0.35)
        if gk > 0.002:
            rise = 0.3 + 0.7 * ramp(t, T('hook', 'reaches') - 0.1, T('hook', 'heaven') - T('hook', 'reaches') + 0.5, ease.outBack)
            scale(ghost, gk, gk * rise, 1)
        else:
            scale(ghost, 0)
        pk = (1 - ramp(t, T('dark', 'thick') - 0.1, 0.3, ease.in_)) if t < LOOP else pop(t, LOOP + 0.05, 0.35)
        bounce = 1 + 0.12 * math.sin(clamp01((t - T('hook', 'stack') + 0.05) / 0.45) * math.pi)
        if pk > 0.002:
            scale(pile, pk, pk * bounce, pk)
        else:
            scale(pile, 0)

        # masons: both at work in the hook; in the payoff the old one starts, the young one finishes
        hk = 1 - ramp(t, T('dark', 'thick') - 0.2, 0.3, ease.in_)
        ok = max(hk if t < 6 else 0.0, pop_win(t, PA - 0.1, T('payoff', 'never') + 0.1, 0.35), pop(t, LOOP + 0.05, 0.35))
        if ok > 0.002:
            place(old, -1.9, CUT - 2.0, 0.5, 0.95 * ok, 0.12 * clamp01(pop(t, t_rom_in, 0.5) * live))
            old.pose('stir', t + 0.3)
        else:
            scale(old.root, 0)
        yk = max(hk if t < 6 else 0.0, pop(t, T('payoff', 'people') - 0.1, 0.35) if t > PA else 0.0)
        if yk > 0.002:
            place(young, 1.9, CUT - 2.0, -0.5, 0.95 * yk, 0.12 * clamp01(pop(t, t_rom_in, 0.5) * live))
            cheer = win(t, PF - 0.05, T('reframe', 'it') + 0.2, 0.2, 0.3)
            young.pose('cheer' if cheer > 0.5 else 'stir', t)
        else:
            scale(young.root, 0)

        # ---------- the Romanesque church
        rk = pop(t, t_rom_in, 0.8) * (1 - ramp(t, t_rom_out, 0.45, ease.in_))
        if rk > 0.002:
            scale(R['g'], 1, rk, 1)
        else:
            scale(R['g'], 0)
        tw = ramp(t, T('dark', 'tiny') - 0.1, 0.25)
        show(R['wins'], rk > 0.002 and tw > 0)
        set_color(R['lead'], C['lead'])
        set_color(R['glass'], mix_hex('#ffffff', C['tinyGlass'], ramp(t, T('dark', 'tiny') + 0.15, 0.4)))

        # ---------- the floor
        fk = pop(t, t_rom_in, 0.5) * live
        scale(floor, 1, max(fk, 0.0), 1) if fk > 0.002 else scale(floor, 0)

        # ---------- the Gothic cathedral
        gnorm = lambda t_: pop(t_, t_g, 0.75)
        gk_ = rebuild(t, gnorm, 0.3, 2.6) * live
        lean = lean_deg(t) if t < PA else 0.0
        for s in (1, -1):
            g = G[s]
            if gk_ > 0.002:
                scale(g['g'], 1, gk_, 1)
                g['g'].rotation_euler = (0, 0, -s * deg(lean))
            else:
                scale(g['g'], 0)
            rfk = rebuild(t, gnorm, 3.6, 4.2) * live
            scale(g['roof'], 1, rfk, 1) if rfk > 0.002 else scale(g['roof'], 0)
            th = deg(lean)
            L0, a0 = math.hypot(XW, XW * ROOFK), math.atan2(XW * ROOFK, XW)
            a1 = math.acos(min(1.0, (XW + ROOF0 * math.sin(th)) / L0))
            g['roof'].rotation_euler = (0, 0, s * ((a0 - a1) + th))
        ak = rebuild(t, lambda t_: pop(t_, t_g + 0.1, 0.7), 0.4, 2.0) * live
        for o in (G['aisles'], G['afloor']):
            scale(o, 1, ak, 1) if ak > 0.002 else scale(o, 0)
        ark = rebuild(t, lambda t_: pop(t_, t_g + 0.35, 0.5), 3.6, 4.2) * live
        scale(G['aroof'], 1, ark, 1) if ark > 0.002 else scale(G['aroof'], 0)
        bk = rebuild(t, lambda t_: pop(t_, t_g, 0.75), 0.5, 2.4) * live
        scale(G['back'], 1, bk, 1) if bk > 0.002 else scale(G['back'], 0)
        fdk = rebuild(t, lambda t_: ramp(t_, t_g, 0.4), 0.1, 0.5) * live
        scale(G['found'], 1, fdk, 1) if fdk > 0.002 else scale(G['found'], 0)
        # piers and flyers
        pkk = rebuild(t, lambda t_: pop(t_, T('fly', 'stone') - 0.1, 0.6), 2.2, 3.0) * live
        scale(G['piers'], 1, pkk, 1) if pkk > 0.002 else scale(G['piers'], 0)
        scale(G['pfound'], 1, pkk, 1) if pkk > 0.002 else scale(G['pfound'], 0)
        off = 20.0 * math.sin(deg(lean))
        for s in (1, -1):
            reach = min(ramp(t, T('fly', 'arms') - 0.1, T('fly', 'lean') - T('fly', 'arms') + 0.3, ease.out),
                        (PX0 - XW - off) / (PX0 - XW))
            fly_k = rebuild(t, lambda t_: reach, 3.0, 3.7) * live
            o = G[('fly', s)]
            scale(o, fly_k, 1, 1) if fly_k > 0.002 else scale(o, 0)

        # ---------- windows and light
        small = rebuild(t, lambda t_: pop(t_, t_g + 0.5, 0.4) * (1 - ramp(t_, T('glass', 'most') + 0.4, 0.3)), 99, 100) * live
        for o in (W['small'], W[('smallN', 1)], W[('smallN', -1)]):
            show(o, small > 0.5)          # cut, not scaled: these meshes sit about the world origin and flew off
        order = ('backL', 'nave', 'aisle', 'cut', 'cutA')
        for i, k_ in enumerate(order):
            i = min(i, 3)                 # cutA keeps the timing the cut-face windows always had
            ck = rebuild(t, lambda t_: ramp(t_, T('glass', 'most') - 0.15 + 0.18 * i, 0.5, ease.outBack) * (1 - ramp(t_, T('windows', 'windows') + 0.6, 0.1)), 99, 100) * live
            o = W['clear'][k_]
            scale(o, 1, ck, 1) if ck > 0.002 else scale(o, 0)
            sk = rebuild(t, lambda t_: ramp(t_, T('windows', 'stained') - 0.15 + 0.22 * i, 0.5, ease.outBack), 4.0 + 0.2 * i, 4.6 + 0.2 * i) * live
            o = W['stain'][k_]
            scale(o, 1, sk, 1) if sk > 0.002 else scale(o, 0)
        rsk = rebuild(t, lambda t_: pop(t_, T('windows', 'windows') - 0.05, 0.45), 4.6, 5.1) * live
        scale(W['rose'], rsk) if rsk > 0.002 else scale(W['rose'], 0)
        lk = rebuild(t, lambda t_: ramp(t_, T('windows', 'light') - 0.1, 0.9), PF - PA - 0.2, PF - PA + 0.5) * live
        glow = 1 + 0.6 * dusk
        if lk > 0.01:
            show(W['shafts'], True)
            for m in W['shaftM']:
                set_alpha(m, min(0.6, 0.3 * lk * glow))
        else:
            show(W['shafts'], False)
        pok = rebuild(t, lambda t_: pop(t_, T('windows', 'in') - 0.1, 0.4), PF - PA, PF - PA + 0.5) * live
        if pok > 0.002:
            scale(W['pools'], 1, 1, 1)
            for m in W['poolM']:
                set_alpha(m, min(0.85, 0.55 * clamp01(pok) * glow))
        else:
            scale(W['pools'], 0)

        # ---------- arrows
        f0, f1 = T('arch', 'push') - 0.1, T('arch', 'whole') + 0.4
        g0, g1 = T('glass', 'walls') - 0.1, T('glass', 'so') + 0.2
        for s in (1, -1):
            on1 = win(t, f0, f1, 0.3, 0.3)
            on2 = win(t, g0, g1, 0.3, 0.3)
            path, on, t0 = (P_rib[s], on1, f0) if on1 > 0 else (P_fly[s], on2, g0)
            for i, o in enumerate(flow[s]):
                if on <= 0.002:
                    scale(o, 0)
                    continue
                sp = ((t - t0) * 7.0 + i * path.total / 4) % path.total
                x, y, a = path.at(sp)
                edge = clamp01(sp / 1.2) * clamp01((path.total - sp) / 1.2)
                k_ = on * edge
                if k_ > 0.01:
                    o.location = (x, y, CUT + 0.2 + 0.01 * i)
                    o.rotation_euler = (0, 0, a)
                    scale(o, k_ * (1.0 + 0.05 * i))
                else:
                    scale(o, 0)
            # the roof pushes the walls out
            ok_ = pop_win(t, T('push', 'pushes') - 0.1, T('fly', 'push') - 0.1, 0.35)
            if ok_ > 0.002:
                pul = 1 + 0.08 * math.sin(t * 9)
                outA[s].location = (s * (XW + 3.0 + off), 21.4, CUT + 0.25)
                outA[s].rotation_euler = (0, 0, 0 if s > 0 else math.pi)
                scale(outA[s], ok_ * pul)
            else:
                scale(outA[s], 0)
            ik = pop_win(t, T('fly', 'push') - 0.1, T('t_fly') + 0.2, 0.35)
            if ik > 0.002:
                ang = math.atan2(1.15, -2.7)
                inA[s].location = (s * (XW + 0.9), 20.35, CUT + 0.25)
                inA[s].rotation_euler = (0, 0, ang if s > 0 else math.pi - ang)
                scale(inA[s], ik)
            else:
                scale(inA[s], 0)

    return update, rig
