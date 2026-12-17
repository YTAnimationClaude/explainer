# Episode 011 — A River on Stilts (the Roman aqueduct). Blender build.
# One long cutaway along x: the spring in the hills on the left, a covered stone channel sloping down very gently
# (buried, so the cut face shows it in section with the water inside), a deep valley crossed by a three-tier
# arched bridge (Pont du Gard style) carrying the channel, a settling tank where the mud sinks, and the city on the
# right with its water tower and fountain. Pure function of time.
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
# The channel floor is the straight line chan(x); everything about the channel is built in a frame tilted by its
# slope (u along the channel, v up from the channel floor), so a section can grow along x by scaling u.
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
    grass='#9fcf6a', soil='#cf9f68', top='#b98552', rock='#b8946a', line='#8a6a44',
    stone='#ecd9b0', stone2='#e2cb9c', cutStone='#f3e6c8', inner='#8a7a66', joint='#b49a72',
    water='#5fb6ea', waterDeep='#4ea2db', murky='#9d9467', streak='#e4f6ff', mud='#8c6a43', mudDot='#6f5132',
    aquifer='#9bd3ef', roof='#c8643c', wall='#f2dcb5', wall2='#efcf9e', leaf='#6fae55', pine='#4f8f45', trunk='#7a5236',
    gauge='#ffd23f', red='#e2574c', pump='#8a8f99', rockGrey='#b9b2a6', lead='#7d8794',
)

SL = 0.04                      # channel slope (drawn steeper than the real few cm per 100 m)
ANG = math.atan(-SL)
HF, HI, HW, HC = 0.5, 1.6, 0.95, 0.45    # floor slab, inside height, water depth, cover slab
ZD = CUT + 0.035               # the channel section decal
F = -7.0                        # valley floor
YB = -40.0                      # bottom of the cut face

# where the pieces of the channel run (x): A spring -> valley edge, B on the bridge, C to the tank,
# CT through the tank, D to the water tower in the city
XA0, XA1, XB1, XC1, XT1, XD1 = -51.5, -7.5, 28.5, 40.2, 46.8, 57.0
XS = -52.0                      # spring pool centre
XF = 64.0                       # fountain
XW = 58.6                       # water tower (castellum)


def chan(x):
    return 12.0 - SL * (x + 50.0)


def ss(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def base(x):
    return chan(x) + 3.1


TER = base(-49.0)              # the spring terrace


def g(x):
    """Ground height along the cut (the land is the same all the way back in z)."""
    if x < -54.0:
        return TER + 10.5 * ss((-54.0 - x) / 24.0) + 0.5 * math.sin(x * 0.45) * ss((-54.0 - x) / 8.0)
    if x < -49.0:
        return TER
    if x < -9.0:
        return base(x) + 0.12 * math.sin(x * 0.6 + 1.0) * ss((x + 49.0) / 3.0) * ss((-9.0 - x) / 3.0)
    if x < 4.0:
        return base(-9.0) - (base(-9.0) - F) * ss((x + 9.0) / 13.0)
    if x < 14.0:
        return F
    if x < 28.0:
        return F + (base(28.0) - F) * ss((x - 14.0) / 14.0)
    if x < XD1:
        return base(x)
    return base(XD1)


def live_k(t, LOOP):
    return 1 - ramp(t, LOOP, 0.3, ease.in_)


def repivot(o, at_pt=None, top=False):
    """Move an object's origin to its own base (or `at_pt`) without moving what you see, so scale()/vis() pops it
    in place. Meshes built in world coordinates (MB, tube) and group() empties otherwise scale about (0, 0, 0) and
    fly across the screen while they grow (flicker catcher, ep011)."""
    from mathutils import Vector
    if o.type == 'MESH':
        vs = [v.co.copy() for v in o.data.vertices]
    else:
        vs = [c.location.copy() for c in o.children]
    if at_pt is None:
        xs, ys, zs = [v.x for v in vs], [v.y for v in vs], [v.z for v in vs]
        at_pt = ((min(xs) + max(xs)) / 2, max(ys) if top else min(ys), (min(zs) + max(zs)) / 2)
    p = Vector(at_pt)
    if o.type == 'MESH':
        for v in o.data.vertices:
            v.co -= p
        o.data.update()
    else:
        for c in o.children:
            c.location -= p
    o.location = p
    return o


def vis(o, k):
    if k > 0.002:
        scale(o, k)
    else:
        scale(o, 0)


def extrude(pts, z0, z1, mat, name, uvs=3.0):
    """A prism: 2D outline (x, y) extruded from z0 (back) to z1 (front). Concave outlines are fine."""
    bm = bmesh.new()
    lay = bm.loops.layers.uv.new('UVMap')
    Fv = [bm.verts.new((x, y, z1)) for x, y in pts]
    Bv = [bm.verts.new((x, y, z0)) for x, y in pts]
    bm.faces.new(Fv)
    bm.faces.new(list(reversed(Bv)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((Fv[i], Bv[i], Bv[j], Fv[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        nx, ny, nz = (abs(c) for c in f.normal)
        for loop in f.loops:
            co = loop.vert.co
            if nz >= max(nx, ny):
                uv = (co.x / uvs, co.y / uvs)
            elif nx >= ny:
                uv = (co.z / uvs, co.y / uvs)
            else:
                uv = (co.x / uvs, co.z / uvs)
            loop[lay].uv = uv
    return kit._bm_obj(name, bm, mat)


# ---------------------------------------------------------------- stage: ground, cut face, soil layers
def lr(x):
    """Top of the rock layer."""
    return min(g(x) - 2.6, chan(x) - 3.0 + 0.5 * math.sin(x * 0.17 + 1.0))


def ya(x):
    """Centre line of the water-bearing layer that feeds the spring."""
    return 14.0 + (-54.0 - x) * 0.11


def in_channel_band(x, y, pad=0.5):
    if XA0 - 3.0 < x < XW + 6.0 and chan(x) - HF - pad < y < chan(x) + HI + HC + pad:
        return True
    if XC1 - 1.0 < x < XT1 + 1.0 and chan(x) - 5.6 < y < chan(x) + 2.0:
        return True
    if XS - 3.0 < x < XS + 3.0 and y > 10.5:
        return True
    if x < -52.0 and abs(y - ya(x)) < 1.3:
        return True
    if XW - 2.5 < x < XF + 1.5 and y > chan(XD1) - 3.0:
        return True
    if 4.0 < x < 14.0 and y > F - 1.4:
        return True
    return False


def build_stage():
    import backdrop as bd
    out = {}
    gM = toon(C['grass'], tex=TEX('grass'), name='grass')
    xs = breaks((-400, -100, 8), (-100, 110, 0.5), (110, 400, 8))
    out['ground'] = sheet(xs, breaks((-300, -40, 8.0), (-40, CUT, 1.0)), lambda x, z: (x, g(x), z), gM, uv=lambda x, z: (x / 9, z / 9))
    faceM = toon(C['soil'], tex=TEX('soil'), flat=True, name='soilFace')
    out['face'] = sheet(xs, breaks((0, 1, 0.05)), lambda x, v: (x, YB + (g(x) - YB) * v, CUT), faceM, uv=lambda x, v: (x / 8, (YB + (g(x) - YB) * v) / 8))
    before = set(bpy.data.objects)
    mb = bd.MB(uv=lambda x, y, z: (x / 8, y / 8))
    topM = toon(C['top'], tex=TEX('soil'), flat=True, name='topsoil')
    rockM = toon(C['rock'], tex=TEX('soil'), flat=True, name='rock')
    aqM = toon(C['aquifer'], flat=True, name='aquifer')
    xf = breaks((-110, 120, 0.5))
    for a, b in zip(xf, xf[1:]):
        mb.face([(a, g(a) - 0.4, CUT + 0.01), (b, g(b) - 0.4, CUT + 0.01), (b, g(b) - 0.005, CUT + 0.01), (a, g(a) - 0.005, CUT + 0.01)], topM)
        mb.face([(a, YB + 0.01, CUT + 0.01), (b, YB + 0.01, CUT + 0.01), (b, lr(b), CUT + 0.01), (a, lr(a), CUT + 0.01)], rockM)
    # the water-bearing layer in the hill, running down into the spring
    xa = breaks((-110, -53.6, 0.5))
    for a, b in zip(xa, xa[1:]):
        mb.face([(a, ya(a) - 0.45, CUT + 0.012), (b, ya(b) - 0.45, CUT + 0.012), (b, ya(b) + 0.45, CUT + 0.012), (a, ya(a) + 0.45, CUT + 0.012)], aqM)
    mb.obj('layers')
    mb = bd.MB()
    for f in (lambda x: g(x) - 0.4, lr):
        pts = [(x, f(x)) for x in xf]
        for i in range(0, len(pts) - 1, 40):
            mb.stroke(pts[i:i + 41], 0.07, CUT + 0.015, C['line'], steps=160, round_ends=False)
    for sgn in (-1, 1):
        pts = [(x, ya(x) + sgn * 0.45) for x in xa]
        mb.stroke(pts, 0.06, CUT + 0.016, '#5a9cc4', steps=120, round_ends=False)
    # little wavy marks in the water layer
    for x0 in range(-104, -56, 4):
        pts = [(x0 + 0.3 * k, ya(x0 + 0.3 * k) + 0.12 * math.sin(k * 1.6)) for k in range(7)]
        mb.stroke(pts, 0.06, CUT + 0.017, '#6fb3dc', steps=20)
    mb.obj('layer_lines')
    r = random.Random(11)
    mb = bd.MB()
    for i in range(520):
        x = -110 + 230 * r.random()
        y = YB + 2 + (g(x) - 1.0 - YB - 2) * r.random()
        if y > g(x) - 0.9 or in_channel_band(x, y):
            continue
        rad = 0.12 + 0.2 * r.random()
        sd = r.randrange(999)
        mb.oval(x, y, CUT + 0.02, rad + 0.05, rad * 0.7 + 0.05, INK, seed=sd, wob=0.06)
        mb.oval(x, y, CUT + 0.023, rad, rad * 0.7, r.choice(('#efe3cf', '#e2d3bb', '#d6c4a6')), seed=sd, wob=0.06)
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
    d1, d2 = bd.waves(91, 60), bd.waves(17, 90)
    hang(bd.curtain('hills_back', xs, lambda x: 33.0 + 5.0 * d2(x) + 10.0 * ss((-20 - x) / 80), -270, toon('#c3d8c8', flat=True), toon('#7f9a88', flat=True), 0.3))
    hang(bd.curtain('hills_mid', xs, lambda x: 27.0 + 3.5 * d1(x) + 9.0 * ss((-30 - x) / 50), -230, toon('#aecd98', flat=True), toon('#6f8f62', flat=True), 0.3))
    # the rest of the city, far back on the right: warm walls, terracotta roofs
    mb = bd.MB()
    r = random.Random(23)
    x = 48.0
    walls = ('#f2d9b0', '#efc99a', '#f6e4c4', '#e9bf8c')
    y0 = g(80) - 0.2
    while x < 260:
        bw = 4 + 5 * r.random()
        bh = 3 + 4 * r.random()
        zz = -120
        mb.face([(x, y0, zz), (x + bw, y0, zz), (x + bw, y0 + bh, zz), (x, y0 + bh, zz)], r.choice(walls))
        mb.face([(x - 0.3, y0 + bh, zz + 0.1), (x + bw + 0.3, y0 + bh, zz + 0.1), (x + bw - 0.8, y0 + bh + 1.5, zz + 0.1), (x + 0.8, y0 + bh + 1.5, zz + 0.1)], '#c8643c')
        for k in range(int(bw // 2.2)):
            mb.face([(x + 0.8 + k * 2.2, y0 + 1.0, zz + 0.2), (x + 1.4 + k * 2.2, y0 + 1.0, zz + 0.2), (x + 1.4 + k * 2.2, y0 + 2.0, zz + 0.2), (x + 0.8 + k * 2.2, y0 + 2.0, zz + 0.2)], '#7a6a5a')
        x += bw + 0.3 + 1.5 * r.random()
    hang(mb.obj('city_far'))
    sky = dict(sun=bd._sun(), clouds=bd._clouds()[:3])
    sky['sun'].location[1] = 112
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky


# ---------------------------------------------------------------- the channel in section
def make_section(x0, x1, name, waterM, ink0=False, ink1=False, body=False, stoneM=None):
    """Tilted frame at the channel floor at x0. Returns dict(root, decal, streaks, dots, mud, L)."""
    import backdrop as bd
    L = (x1 - x0) / math.cos(ANG)
    E = group(name=name)
    E.location = (x0, chan(x0), ZD)
    E.rotation_euler = (0, 0, ANG)
    mb = bd.MB()
    e0, e1 = (0.07 if ink0 else 0.0), (0.07 if ink1 else 0.0)
    top = HI + HC
    mb.face([(-e0, -HF - 0.07, 0), (L + e1, -HF - 0.07, 0), (L + e1, top + 0.07, 0), (-e0, top + 0.07, 0)], INK)
    mb.face([(0, -HF, 0.004), (L, -HF, 0.004), (L, 0, 0.004), (0, 0, 0.004)], C['cutStone'])
    mb.face([(0, 0, 0.004), (L, 0, 0.004), (L, HI, 0.004), (0, HI, 0.004)], C['inner'])
    mb.face([(0, HI, 0.004), (L, HI, 0.004), (L, top, 0.004), (0, top, 0.004)], C['cutStone'])
    mb.face([(0, 0, 0.008), (L, 0, 0.008), (L, HW, 0.008), (0, HW, 0.008)], waterM)
    mb.stroke([(0, HW), (L, HW)], 0.07, 0.009, '#c6ecff', steps=2, round_ends=False)
    mb.stroke([(0, 0), (L, 0)], 0.06, 0.011, INK, steps=2, round_ends=False)
    mb.stroke([(0, HI), (L, HI)], 0.06, 0.011, INK, steps=2, round_ends=False)
    # block joints in the floor and the cover
    k = 0
    u = 0.9
    while u < L - 0.3:
        mb.stroke([(u, -HF + 0.06), (u, -0.06)], 0.05, 0.006, C['joint'], steps=2, round_ends=False)
        mb.stroke([(u + 0.8, HI + 0.06), (u + 0.8, top - 0.06)], 0.05, 0.006, C['joint'], steps=2, round_ends=False)
        u += 1.6
        k += 1
    decal = mb.obj(name + '_decal')
    decal.parent = E
    # flowing streaks: a periodic pattern moved by less than one period
    P = 1.7
    mb = bd.MB()
    n = max(1, int((L - 0.8) / P))
    for i in range(n):
        mb.stroke([(i * P, 0.3), (i * P + 0.55, 0.3)], 0.1, 0.013, C['streak'], steps=2)
        mb.stroke([(i * P + 0.85, 0.64), (i * P + 1.25, 0.64)], 0.09, 0.013, C['streak'], steps=2)
    streaks = mb.obj(name + '_streaks')
    streaks.parent = E
    streaks['P'] = P
    # mud and sand carried along
    P2 = 2.2
    mb = bd.MB()
    n2 = max(1, int((L - 0.6) / P2))
    dots = ((0.1, 0.2, 0.13), (0.6, 0.55, 0.1), (1.0, 0.36, 0.12), (1.5, 0.72, 0.09), (1.8, 0.15, 0.11))
    for i in range(n2):
        for du, v, rr in dots:
            mb.oval(i * P2 + du, v, 0.014, rr, rr * 0.8, C['mudDot'], seg=10, seed=i)
    dots_o = mb.obj(name + '_dots')
    dots_o.parent = E
    dots_o['P'] = P2
    # mud settling on the floor (scaled in v)
    mb = bd.MB()
    mb.face([(0.02, 0, 0.0095), (L - 0.02, 0, 0.0095), (L - 0.02, 1, 0.0095), (0.02, 1, 0.0095)], C['mud'])
    mud = mb.obj(name + '_mud')
    mud.parent = E
    out = dict(root=E, decal=decal, streaks=streaks, dots=dots_o, mud=mud, L=L)
    if body:
        # the channel body on top of the bridge (its front is hidden by the decal)
        b = box(L + 3.0, HF + top, 2.42, [stoneM])
        b.parent = E
        b.location = (L / 2 - 0.5, (top - HF) / 2, (CUT - 0.03 - ZD) - 1.21)
        out['body'] = b
    return out


def set_flow(S, t, speed, on, dots_on=False, dspeed=None):
    show(S['streaks'], on)
    if on:
        S['streaks'].location = ((t * speed) % S['streaks']['P'], 0, 0)
    show(S['dots'], dots_on)
    if dots_on:
        S['dots'].location = ((t * (dspeed or speed)) % S['dots']['P'], 0, 0)


# ---------------------------------------------------------------- the bridge
def tier(piers, pw, ybot, ys, r, ytop, z0, z1, mat, name):
    """One row of arches as a single prism. ytop: f(x). Origin at (0, ybot) so it can grow upward."""
    pts = [(piers[0] - pw, ytop(piers[0] - pw)), (piers[0] - pw, ybot)]
    for i, xp in enumerate(piers):
        pts.append((xp + pw if i < len(piers) - 1 else xp + pw, ybot))
        if i == len(piers) - 1:
            break
        a, b = xp + pw, piers[i + 1] - pw
        cx = (a + b) / 2
        pts.append((a, ys))
        n = 14
        for k in range(1, n):
            th = math.pi - math.pi * k / n
            pts.append((cx + r * math.cos(th), ys + r * math.sin(th)))
        pts.append((b, ys))
        pts.append((b, ybot))
    pts.append((piers[-1] + pw, ytop(piers[-1] + pw)))
    pts = [(x, y - ybot) for x, y in pts]
    o = extrude(pts, z0, z1, mat, name)
    o.location = (0, ybot, 0)
    return o


def build_bridge():
    stM = toon(C['stone'], tex=TEX('bricks'), name='bridgeStone')
    st2 = toon(C['stone2'], name='bridgeCornice')
    B = {}
    lin = lambda n, a, b: [a + (b - a) * i / n for i in range(n + 1)]
    Y1, Y2 = -0.5, 5.0
    # tier 1: four big arches over the river
    p1 = lin(4, -1.6, 20.2)
    t1 = tier(p1, 0.8, F - 1.2, Y1 - 0.4 - 1.925, 1.925, lambda x: Y1, CUT - 2.6, CUT - 0.08, stM, 'tier1')
    c1 = box(p1[-1] - p1[0] + 2.0, 0.35, 2.62, [st2])
    c1.parent = t1
    c1.location = ((p1[0] + p1[-1]) / 2, Y1 - (F - 1.2) - 0.1, CUT - 1.36)
    # tier 2: seven arches
    p2 = lin(7, -4.2, 23.2)
    r2 = (p2[1] - p2[0]) / 2 - 0.5
    t2 = tier(p2, 0.5, Y1 - 0.2, Y2 - 0.35 - r2, r2, lambda x: Y2, CUT - 2.5, CUT - 0.16, stM, 'tier2')
    c2 = box(p2[-1] - p2[0] + 1.4, 0.3, 2.42, [st2])
    c2.parent = t2
    c2.location = ((p2[0] + p2[-1]) / 2, Y2 - (Y1 - 0.2) - 0.08, CUT - 1.33 + 0.0)
    # tier 3: many small arches, its top follows the channel's slope
    p3 = lin(19, -9.0, 29.0)
    t3 = tier(p3, 0.28, Y2 - 0.2, 5.55, 0.72, lambda x: chan(x) - HF + 0.05, CUT - 2.4, CUT - 0.24, stM, 'tier3')
    B['tiers'] = [t1, t2, t3]
    B['stoneM'] = stM
    return B


# ---------------------------------------------------------------- spring, tank, water tower, fountain
def build_spring():
    import backdrop as bd
    S = {}
    wM = toon(C['water'], flat=True, name='springWater')
    # the pool in section: a half oval under the terrace (its front covers the start of the channel)
    rx, ry = 2.25, 3.3
    pts = [(XS + rx * math.cos(math.pi * k / 24), TER - ry * math.sin(math.pi * k / 24)) for k in range(25)]
    mb = bd.MB()
    ink = [(XS + (rx + 0.09) * math.cos(math.pi * k / 24), TER - (ry + 0.09) * math.sin(math.pi * k / 24), CUT + 0.041) for k in range(25)]
    mb.face(ink, INK)
    mb.face([(x, y, CUT + 0.051) for x, y in pts], wM)
    mb.stroke([(XS - rx + 0.1, TER - 0.12), (XS + rx - 0.1, TER - 0.12)], 0.07, CUT + 0.053, '#c6ecff', steps=2)
    S['pool_cut'] = mb.obj('spring_cut')
    # the pool on the terrace: a half disc cut at the face
    pz = [(XS + rx * math.cos(math.pi * k / 24), TER + 0.04, CUT - 0.01 - 2.0 * math.sin(math.pi * k / 24)) for k in range(25)]
    S['pool'] = no_shadow(poly(pz, toon(C['water'], tex=TEX('streaks'), name='poolTop'), uv=lambda x, y, z: (x / 3, z / 3)))
    # rocks round the back of the pool and the bubbling spring
    rM = toon(C['rockGrey'], name='springRock')
    rocks = [at(ball(r_, rM, sy=0.7, seg=14), XS + dx, TER + 0.1, CUT - 2.0 + dz) for dx, dz, r_ in ((-2.2, 0.2, 0.7), (-1.0, -0.4, 0.55), (0.6, -0.5, 0.6), (2.0, 0.1, 0.5), (-2.8, 1.2, 0.45))]
    S['rocks'] = group(*rocks, name='rocks')
    bM = toon('#bfe6ff', name='bubble')
    S['bubbles'] = [no_shadow(ball(0.28, bM, seg=12)) for _ in range(3)]
    return S


def build_pump():
    pM, hM = toon(C['pump'], name='pump'), toon('#c08752', name='pumpWood')
    x, z = -45.5, CUT - 1.5
    y = g(x)
    parts = [at(cyl(0.38, 0.45, 1.7, pM, seg=14), x, y + 0.8, z),
             at(cyl(0.12, 0.12, 0.9, pM, seg=8), x + 0.6, y + 1.35, z, rot=(0, 0, math.pi / 2)),
             at(box(1.5, 0.14, 0.14, [hM]), x - 0.6, y + 1.95, z, rot=(0, 0, 0.35)),
             at(cyl(0.48, 0.48, 0.18, pM, seg=14), x, y + 1.75, z)]
    g_ = group(*parts, name='pumpG')
    return g_


def build_tank():
    import backdrop as bd
    T_ = {}
    xa, xb = XC1, XT1
    yb = chan(xb) - 4.0
    T_['yb'] = yb
    mb = bd.MB()
    z = CUT + 0.055
    W = 0.5
    mb.face([(xa - W - 0.07, yb - 0.5 - 0.07, z), (xb + W + 0.07, yb - 0.5 - 0.07, z), (xb + W + 0.07, chan(xb + W + 0.07) - 0.01, z), (xa - W - 0.07, chan(xa - W - 0.07) - 0.01, z)], INK)
    stone = toon(C['cutStone'], flat=True, name='tankStone')
    mb.face([(xa - W, yb - 0.5, z + 0.003), (xa, yb - 0.5, z + 0.003), (xa, chan(xa), z + 0.003), (xa - W, chan(xa - W), z + 0.003)], stone)
    mb.face([(xb, yb - 0.5, z + 0.003), (xb + W, yb - 0.5, z + 0.003), (xb + W, chan(xb + W), z + 0.003), (xb, chan(xb), z + 0.003)], stone)
    mb.face([(xa, yb - 0.5, z + 0.003), (xb, yb - 0.5, z + 0.003), (xb, yb, z + 0.003), (xa, yb, z + 0.003)], stone)
    T_['waterM'] = toon(C['waterDeep'], flat=True, name='tankWater')
    mb.face([(xa, yb, z + 0.003), (xb, yb, z + 0.003), (xb, chan(xb) + 0.003, z + 0.003), (xa, chan(xa) + 0.003, z + 0.003)], T_['waterM'])
    mb.stroke([(xa, yb), (xb, yb)], 0.06, z + 0.006, INK, steps=2, round_ends=False)
    mb.stroke([(xa, yb), (xa, chan(xa))], 0.06, z + 0.006, INK, steps=2, round_ends=False)
    mb.stroke([(xb, yb), (xb, chan(xb))], 0.06, z + 0.006, INK, steps=2, round_ends=False)
    for xx in (xa - W / 2, xb + W / 2):
        for yy in (yb + 0.8, yb + 1.9):
            mb.stroke([(xx - 0.2, yy), (xx + 0.2, yy)], 0.05, z + 0.006, C['joint'], steps=2)
    T_['cut'] = mb.obj('tank_cut')
    # the mud collecting on the tank floor (scaled up from the floor)
    mb = bd.MB()
    pts = [(xa + 0.03 + (xb - xa - 0.06) * k / 20, 0.85 + 0.15 * math.sin(k * 1.3)) for k in range(21)]
    mb.face([(xa + 0.03, 0, 0)] + [(x, y, 0) for x, y in pts] + [(xb - 0.03, 0, 0)], C['mud'])
    T_['sed'] = mb.obj('tank_sed')
    T_['sed'].location = (0, yb + 0.02, z + 0.005)
    # sinking grains
    T_['grains'] = []
    for i in range(9):
        mb = bd.MB()
        mb.oval(0, 0, 0, 0.12, 0.1, C['mudDot'], seg=10, seed=i)
        o = mb.obj(f'grain{i}')
        T_['grains'].append(o)
    # the little stone house over the tank, above ground
    hM, rM = toon(C['wall'], name='tankHouse'), toon(C['roof'], name='tankRoof')
    xm = (xa + xb) / 2
    yg = g(xm)
    house = at(box(xb - xa + 1.0, 1.3, 2.2, [hM]), xm, yg + 0.55, CUT - 1.5)
    roof = at(cyl(1.0, 1.0, xb - xa + 1.4, rM, seg=3), xm, yg + 1.55, CUT - 1.5, rot=(0, 0, math.pi / 2))
    roof.scale = (0.75, 1.0, 1.45)
    T_['house'] = group(house, roof, name='tankHouseG')
    return T_


def build_city():
    import backdrop as bd
    Cy = {}
    wM, w2, rM = toon(C['wall'], name='cityWall'), toon(C['wall2'], name='cityWall2'), toon(C['roof'], name='cityRoof')
    dM = toon('#6f5a48', name='cityDoor')
    y0 = g(70)

    def house(x, z, w, h, d, m):
        b = at(box(w, h, d, [m]), x, y0 + h / 2 - 0.05, z)
        r_ = at(cyl(1.0, 1.0, w + 0.5, rM, seg=3), x, y0 + h + 0.32, z, rot=(0, 0, math.pi / 2))
        r_.scale = (0.62, 1.0, d * 0.62)
        dr = at(box(0.6, 1.1, 0.06, [dM]), x - w * 0.2, y0 + 0.5, z + d / 2 + 0.01)
        return group(b, r_, dr, name='house')
    for x, z, w, h, d, m in ((70.0, CUT - 5.5, 4.0, 2.6, 3.0, wM), (75.5, CUT - 9.0, 5.0, 3.4, 3.5, w2), (82.0, CUT - 5.0, 3.6, 2.4, 3.0, w2),
                             (52.0, CUT - 8.5, 4.0, 3.0, 3.0, w2), (88.0, CUT - 8.0, 4.5, 3.0, 3.0, wM), (60.0, CUT - 11.0, 5.0, 3.6, 3.5, wM)):
        house(x, z, w, h, d, m)
    # a little temple
    tM = toon('#f6f1e7', name='temple')
    tx, tz = 77.0, CUT - 16.0
    parts = [at(box(9.0, 1.0, 6.0, [tM]), tx, y0 + 0.45, tz), at(box(8.4, 0.6, 5.4, [tM]), tx, y0 + 4.9, tz)]
    for i in range(6):
        parts.append(at(cyl(0.28, 0.3, 3.5, tM, seg=12), tx - 3.6 + 1.44 * i, y0 + 2.9, tz + 2.3))
    ped = extrude([(-4.6, 0.0), (4.6, 0.0), (0.0, 1.7)], -2.9, 2.9, rM, 'pediment')
    ped.location = (tx, y0 + 5.15, tz)
    parts.append(ped)
    group(*parts, name='temple')
    # the water tower (castellum) where the channel ends: pops when the channel is finished
    cM = toon(C['wall2'], name='castellum')
    yw = g(XW)
    cast = group(at(box(3.4, 2.4, 2.6, [cM]), XW, yw + 1.15, CUT - 1.6),
                 at(dome(1.5, rM, sy=0.7, seg=20), XW, yw + 2.33, CUT - 1.6), name='castellum')
    Cy['cast'] = cast
    # castellum basin and the lead pipe to the fountain, in section
    mb = bd.MB()
    z = CUT + 0.055
    xa, xb = XD1 - 0.2, XW + 1.6
    yb = chan(XD1) - 1.4
    ytop = yw - 0.05
    mb.face([(xa - 0.5, yb - 0.55, z), (xb + 0.55, yb - 0.55, z), (xb + 0.55, ytop, z), (xa - 0.5, ytop, z)], INK)
    mb.face([(xa - 0.43, yb - 0.48, z + 0.003), (xb + 0.48, yb - 0.48, z + 0.003), (xb + 0.48, ytop, z + 0.003), (xa - 0.43, ytop, z + 0.003)], C['cutStone'])
    mb.face([(xa, yb, z + 0.006), (xb, yb, z + 0.006), (xb, ytop, z + 0.006), (xa, ytop, z + 0.006)], C['inner'])
    Cy['bWaterM'] = toon(C['water'], flat=True, name='castWater')
    mb.face([(xa, yb, z + 0.009), (xb, yb, z + 0.009), (xb, chan(XD1) + HW, z + 0.009), (xa, chan(XD1) + HW, z + 0.009)], Cy['bWaterM'])
    # the inlet: the channel opening in the left wall
    mb.face([(xa - 0.5, chan(XD1) + 0.0, z + 0.004), (xa, chan(XD1) + 0.0, z + 0.004), (xa, chan(XD1) + HI, z + 0.004), (xa - 0.5, chan(XD1) + HI, z + 0.004)], C['inner'])
    mb.face([(xa - 0.5, chan(XD1), z + 0.01), (xa + 0.01, chan(XD1), z + 0.01), (xa + 0.01, chan(XD1) + HW, z + 0.01), (xa - 0.5, chan(XD1) + HW, z + 0.01)], Cy['bWaterM'])
    pipe = [(xb, yb + 0.35), (XF - 0.35, yb + 0.35), (XF - 0.35, yw - 0.05)]
    mb.stroke(pipe, 0.42, z - 0.01, INK, steps=3, round_ends=False)
    mb.stroke(pipe, 0.28, z - 0.008, C['lead'], steps=3, round_ends=False)
    Cy['tankcut'] = mb.obj('castellum_cut')
    # water running through the pipe
    Cy['pdots'] = []
    for i in range(6):
        mb = bd.MB()
        mb.oval(0, 0, 0, 0.1, 0.1, '#bfe6ff', seg=8)
        Cy['pdots'].append(mb.obj(f'pdot{i}'))
    Cy['pipe'] = [(xb, yb + 0.35), (XF - 0.35, yb + 0.35), (XF - 0.35, yw - 0.05)]
    # the fountain: basin, pillar with spout, the jet and the water in the basin
    fM = toon('#e9e2d2', name='fountain')
    yf = g(XF)
    zf = CUT - 1.4
    basin = at(cyl(1.25, 1.25, 0.75, fM, seg=28), XF, yf + 0.36, zf)
    rim_in = at(cyl(1.0, 1.0, 0.1, toon('#bfb6a3', name='basinIn'), seg=28), XF, yf + 0.7, zf)
    pillar = at(box(0.7, 2.2, 0.7, [fM]), XF, yf + 1.1, zf - 1.25)
    head = at(ball(0.32, toon('#d9a531', name='lion'), seg=14), XF, yf + 1.8, zf - 0.85)
    Cy['fountain'] = group(basin, rim_in, pillar, head, name='fountainG')
    Cy['fwater'] = at(cyl(1.0, 1.0, 0.08, toon(C['water'], name='basinWater'), seg=28), XF, yf + 0.73, zf)
    jet = tube([(XF, yf + 1.78, zf - 0.6), (XF, yf + 1.75, zf - 0.25), (XF, yf + 1.3, zf + 0.05), (XF, yf + 0.75, zf + 0.2)], 0.12, toon('#8fd0f4', name='jet'), steps=16, seg=10)
    Cy['jet'] = jet
    return Cy


def build_trees():
    lM, pM, tM = toon(C['leaf'], name='leaf'), toon(C['pine'], name='pine'), toon(C['trunk'], name='trunk')
    out = []
    spots = (('c', -58.5, CUT - 3.5), ('c', -61.0, CUT - 7.0), ('p', -41.0, CUT - 6.0), ('p', -30.0, CUT - 4.0), ('c', -22.5, CUT - 6.5),
             ('c', -14.5, CUT - 3.2), ('p', -11.5, CUT - 7.0), ('p', 31.5, CUT - 6.0), ('c', 34.5, CUT - 3.4), ('c', 50.5, CUT - 4.0),
             ('c', 67.5, CUT - 3.2), ('p', 84.0, CUT - 3.4), ('c', -66.0, CUT - 4.0))
    for kind, x, z in spots:
        y = g(x)
        if kind == 'c':
            tr = at(cyl(0.15, 0.18, 1.2, tM, seg=8), x, y + 0.5, z)
            cr = at(ball(0.75, lM, sy=2.6, seg=16), x, y + 2.7, z)
        else:
            tr = at(cyl(0.18, 0.24, 3.0, tM, seg=8), x, y + 1.4, z)
            cr = at(ball(1.9, pM, sy=0.42, seg=18), x, y + 3.3, z)
        out.append(group(tr, cr, name='tree'))
    return out


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')
    import backdrop as bd

    rig = CameraRig()
    key = rig.key
    HOOK = cam(63.0, 16.0, 19, 8)
    SPRING = cam(-49.0, 21.5, 22, 8)
    VALLEY = cam(10.0, 3.0, 30, 8)
    key(0, 0.01, HOOK)
    key(T('hook', 'already') - 0.35, 1.5, SPRING)
    key(T('pumps', 'water') - 0.2, 1.4, cam(-41.0, 20.0, 24, 8))
    key(T('slope', 'stone') - 0.45, 1.2, cam(-40.0, 11.3, 11, 6))
    key(T('slope', 'kilometres') - 0.3, 2.2, cam(-21.0, 10.6, 11, 6))
    key(T('t_slope') - 0.2, 1.2, cam(-27.0, 16.0, 34, 8))
    key(T('valley', 'deep') - 0.45, 1.3, cam(3.0, 4.0, 34, 8))
    key(T('arches', 'stack') - 0.3, 1.0, VALLEY)
    key(T('t_arches') - 0.2, 1.2, cam(10.5, 6.0, 40, 8))
    key(T('mud', 'brings') - 0.45, 1.3, cam(44.5, 5.3, 13, 6))
    key(T('t_tank') - 0.2, 1.2, cam(43.0, 9.5, 28, 8))
    key(T('payoff') - 0.1, 1.4, cam(63.0, 15.5, 26, 8))
    key(T('payoff', 'some') - 0.35, 1.3, cam(10.0, 4.0, 32, 8))
    key(T('reframe') - 0.1, 1.2, cam(2.0, 11.5, 22, 8))
    key(T('reframe', 'it') - 0.3, 1.2, cam(10.0, 4.0, 32, 8))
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
        print('[ep011] far scenery not used:', repr(e))
    build_trees()
    SP = build_spring()
    pump = build_pump()
    BR = build_bridge()
    TK = build_tank()
    CY = build_city()
    for o in (pump, TK['cut'], TK['house'], CY['cast']):
        repivot(o)
    repivot(CY['jet'], top=True)       # the jet shrinks back toward the lion's mouth

    wA = toon(C['water'], flat=True, name='waterA')
    wD = toon(C['water'], flat=True, name='waterD')
    A = make_section(XA0, XA1, 'secA', wA)
    Bs = make_section(XA1, XB1, 'secB', wA, body=True, stoneM=BR['stoneM'])
    Cs = make_section(XB1, XC1, 'secC', wA)
    CT = make_section(XC1, XT1, 'secCT', wA)
    D = make_section(XT1, XD1, 'secD', wD, ink1=True)
    SECS = (A, Bs, Cs, CT, D)

    # the slope gauge: a level line from the channel floor, and the drop at its end
    gx0, gx1 = -45.0, -35.3
    mb = bd.MB()
    yl = chan(gx0)
    x = gx0
    while x < gx1 - 0.3:
        mb.stroke([(x - gx0, 0.0), (x - gx0 + 0.5, 0.0)], 0.2, 0.0, INK, steps=2)
        mb.stroke([(x - gx0, 0.0), (x - gx0 + 0.5, 0.0)], 0.11, 0.003, C['gauge'], steps=2)
        x += 0.85
    drop = yl - chan(gx1)
    for w_, c_, dz in ((0.2, INK, 0.0), (0.11, C['red'], 0.003)):
        mb.stroke([(gx1 - gx0, 0.0), (gx1 - gx0, -drop)], w_, dz, c_, steps=2)
        mb.stroke([(gx1 - gx0 - 0.3, 0.0), (gx1 - gx0 + 0.3, 0.0)], w_, dz, c_, steps=2)
        mb.stroke([(gx1 - gx0 - 0.3, -drop), (gx1 - gx0 + 0.3, -drop)], w_, dz, c_, steps=2)
    gauge = mb.obj('gauge')
    gauge.location = (gx0, yl, CUT + 0.07)

    # water drops: down the hill before the channel, and spilling into the valley before the bridge
    dM = toon(C['water'], flat=True, name='drops')
    hill_drops = [no_shadow(no_line(ball(0.3, dM, sy=0.8, seg=10))) for _ in range(16)]
    spill = [no_shadow(no_line(ball(0.34, dM, sy=1.1, seg=10))) for _ in range(18)]

    import figures
    saved = dict(figures.PAL)
    figures.PAL.update(robe='#d9733f', trim='#f6e7bd', turban='#f6e7bd', turban2='#eadbb0', trouser='#6d4a35')
    builders = [figures.make_man() for _ in range(2)]
    figures.PAL.update(saved)
    cols = (('#f6f1e7', '#c8643c', '#f2c230'), ('#f6f1e7', '#5b8fd6', '#9a6bb5'), ('#f6f1e7', '#7cc05c', '#e0526b'))
    citizens = []
    for robe_trim in cols:
        figures.PAL.update(robe=robe_trim[0], trim=robe_trim[1], turban=robe_trim[2], turban2=robe_trim[2], trouser='#6d4a35')
        citizens.append(figures.make_man())
        figures.PAL.update(saved)

    def place(m, x, y, z, face, s):
        m.root.location = (x, y, z)
        rot(m.root, 0, face, 0)
        scale(m.root, s)

    rr = random.Random(3)
    grain0 = [(41.0 + 5.3 * rr.random(), rr.random()) for _ in TK['grains']]
    t_full = T('arches', 'sky')          # the whole channel exists from here

    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = live_k(t, LOOP)
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 55
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + 8.0 * (1 + 0.4 * i) * math.sin(math.pi * t / duration)
        sky('#8ed0f4', '#e6f6fc')

        # ---------- the spring bubbles (bigger on "spring")
        burst = win(t, T('hook', 'spring') - 0.1, T('hook', 'hills') + 0.5, 0.2, 0.5)
        for i, b in enumerate(SP['bubbles']):
            ph = t * 2.2 + i * 2.1
            h = 0.5 + 0.5 * math.sin(ph)
            b.location = (XS + (-0.5 + 0.5 * i), TER + 0.02 + (0.1 + 0.25 * burst) * h, CUT - 1.1 - 0.3 * (i % 2))
            scale(b, (0.7 + 0.6 * burst) * (0.8 + 0.2 * h), (0.6 + 0.9 * burst) * (0.7 + 0.3 * h), (0.7 + 0.6 * burst) * (0.8 + 0.2 * h))

        # ---------- no pumps
        vis(pump, pop_win(t, T('pumps', 'pumps') - 0.15, T('pumps', 'water') - 0.1, 0.35))
        # water only flows downhill: drops run along the ground from the pool
        hd_on = T('pumps', 'water') - 0.2 < t < T('slope', 'stone') + 0.3
        for i, d in enumerate(hill_drops):
            u = ((t - T('pumps', 'water')) * 0.32 + i / len(hill_drops)) % 1.0
            x = -49.6 + 40.0 * u
            d.location = (x, g(x) + 0.25, CUT - 0.35 - 0.25 * (i % 3))
            vis(d, (1.0 if hd_on else 0.0) * min(1.0, u * 12) * min(1.0, (1 - u) * 8))

        # ---------- the channel sections: build, fill, flow
        kA = ramp(t, T('slope', 'stone') - 0.2, T('slope', 'that') - T('slope', 'stone') + 1.0, ease.out)
        kB = ramp(t, T('arches', 'carry') - 0.1, T('arches', 'right') - T('arches', 'carry') + 0.3, ease.inOut)
        kC = ramp(t, T('arches', 'across') - 0.2, 0.6, ease.inOut)
        ks = (kA * live, kB * live, kC * live, kC * live, kC * live)
        for S, k_ in zip(SECS, ks):
            if k_ > 0.002:
                scale(S['root'], k_, 1, 1)
            else:
                scale(S['root'], 0)
        tank_on = pop_win(t, T('tank', 'tanks') - 0.15, LOOP + 0.01, 0.4) * live
        clean = ramp(t, T('tank', 'clean') - 0.2, 0.8)
        mud_in = ramp(t, T('mud', 'mud') - 0.2, 0.9)
        muddy = mud_in * (1 - ramp(t, T('payoff') + 0.2, 2.0))
        clogk = ramp(t, T('mud', 'channel') - 0.2, T('mud', 'clog') - T('mud', 'channel') + 0.6, ease.inOut)
        spd = 2.4 * (1 - 0.6 * clogk * (1 - clean))
        set_flow(A, t, 2.4, kA > 0.999 and t < LOOP)
        set_flow(Bs, t, 2.4, kB > 0.999 and t < LOOP)
        mud_dots = T('mud', 'brings') - 0.1 < t < T('payoff') + 0.2
        set_flow(Cs, t, spd, kC > 0.999 and t < LOOP, mud_dots)
        set_flow(CT, t, spd, kC > 0.999 and t < LOOP and tank_on < 0.5, mud_dots and tank_on < 0.5)
        set_flow(D, t, spd, kC > 0.999 and t < LOOP, mud_dots and clean < 0.5)
        set_color(wA, mix_hex(C['water'], C['murky'], 0.6 * muddy))
        set_color(wD, mix_hex(C['water'], C['murky'], 0.6 * mud_in * (1 - clean)))
        set_color(TK['waterM'], mix_hex(C['waterDeep'], C['murky'], 0.35 * muddy))
        # the clog: mud builds up on the channel floor, then the tank takes it
        hC = 0.55 * clogk * (1 - ramp(t, T('tank', 'sinks') - 0.2, 1.2))
        hD = 0.55 * clogk * (1 - clean)
        for S, h in ((A, 0.0), (Bs, 0.0), (Cs, hC), (CT, hC), (D, hD)):
            if h > 0.005:
                scale(S['mud'], 1, h, 1)
            else:
                scale(S['mud'], 0)

        # the slope gauge
        gk = pop_win(t, T('slope', 'slopes') - 0.1, T('slope', 'for') + 0.4, 0.4)
        if gk > 0.002:
            scale(gauge, ramp(t, T('slope', 'slopes') - 0.1, 0.9, ease.out), 1, 1)
            if t > T('slope', 'for') + 0.4:
                scale(gauge, 1 - ramp(t, T('slope', 'for') + 0.4, 0.22, ease.in_), 1, 1)
        else:
            scale(gauge, 0)

        # spilling into the valley while the channel just ends at the edge
        sp_on = T('slope', 'that') + 0.6 < t < T('arches', 'carry') + 0.25 and kA > 0.99
        for i, d in enumerate(spill):
            u = ((t * 0.55) + i / len(spill)) % 1.0
            if u < 0.12:
                v = u / 0.12
                x = XA1 + 0.9 * v
                y = chan(XA1) + 0.35 - 0.6 * v * v
            else:
                v = (u - 0.12) / 0.88
                x = XA1 + 0.9 + 12.0 * ease.in_(v) ** 0.6
                y = g(x) + 0.2
            d.location = (x, y, CUT - 0.4 - 0.3 * (i % 3))
            vis(d, 1.0 if sp_on and u < 0.97 else 0.0)

        # ---------- the bridge: tiers rise one on top of another
        tk = [pop(t, T('arches', 'arches') - 0.15, 0.45), pop(t, T('arches', 'top') - 0.1, 0.45), pop(t, T('arches', 'arches', 1) - 0.05, 0.45)]
        for o, k_ in zip(BR['tiers'], tk):
            k_ *= live
            if k_ > 0.002:
                scale(o, 1, k_, 1)
            else:
                scale(o, 0)

        # ---------- the settling tank
        vis(TK['cut'], tank_on)
        vis(TK['house'], tank_on)
        sed = ramp(t, T('tank', 'sinks') - 0.2, T('t_tank') - T('tank', 'sinks') + 0.4, ease.lin) * tank_on
        if sed > 0.01:
            scale(TK['sed'], 1, 0.15 + 0.85 * sed, 1)
        else:
            scale(TK['sed'], 0)
        g_on = T('tank', 'slows') - 0.3 < t < T('payoff') + 0.3 and tank_on > 0.9
        yb = TK['yb']
        for i, o in enumerate(TK['grains']):
            x1, ph = grain0[i]
            u = ((t - T('tank', 'slows')) * 0.38 + ph) % 1.0
            x = lerp(XC1 - 0.3, x1, ease.out(min(1.0, u * 1.6)))
            ytop = chan(XC1) + 0.3 + 0.15 * (i % 3)
            y = lerp(ytop, yb + 0.15 + 0.6 * sed, ease.inOut(clamp01((u - 0.1) / 0.85)))
            o.location = (x, y, CUT + 0.065)
            show(o, g_on and u < 0.97)

        # ---------- the city: water tower, pipe and fountain
        ck = pop(t, t_full - 0.1, 0.45) * live
        vis(CY['cast'], ck)
        show(CY['tankcut'], ck > 0.5)
        flow = ramp(t, t_full + 0.3, 0.6) * (1 - 0.75 * clogk * (1 - clean)) * live
        for i, o in enumerate(CY['pdots']):
            pts = CY['pipe']
            l1, l2 = abs(pts[1][0] - pts[0][0]), abs(pts[2][1] - pts[1][1])
            s = ((t * 2.0 + i * (l1 + l2) / 6) % (l1 + l2))
            if s < l1:
                o.location = (pts[0][0] + s, pts[0][1], CUT + 0.05)
            else:
                o.location = (pts[1][0], pts[1][1] + (s - l1), CUT + 0.05)
            show(o, flow > 0.3)
        vis(CY['fwater'], 1.0 if flow > 0.05 else 0.0)
        if flow > 0.02:
            scale(CY['jet'], 0.4 + 0.6 * flow, 1, 0.4 + 0.6 * flow)
        else:
            scale(CY['jet'], 0)

        # ---------- people
        yf = g(XF)
        for j, m in enumerate(builders):
            a0, a1 = T('slope', 'stone') - 0.3, T('slope', 'kilometres') - 0.2
            b0, b1 = T('arches', 'stack') - 0.2, T('t_arches') + 0.2
            if a0 < t < a1 + 0.3:
                k_ = pop_win(t, a0 + 0.15 * j, a1, 0.35)
                xx = -43.5 + 4.5 * j
                place(m, xx, g(xx), CUT - 0.9 - 0.6 * j, 0.25 - 0.5 * j, 0.85 * k_)
                m.pose('dig', t + j * 0.5)
            elif b0 < t < b1 + 0.3:
                k_ = pop_win(t, b0 + 0.15 * j, b1, 0.35)
                xx = 2.2 + 13.6 * j
                place(m, xx, g(xx), CUT - 0.7, 0.3 - 0.6 * j, 0.85 * k_)
                m.pose('cheer' if t > T('arches', 'across') else 'stir', t + j * 0.4)
            else:
                scale(m.root, 0)
        cheer = T('payoff', 'brought') - 0.2 < t < T('payoff', 'some') + 0.2
        for j, m in enumerate(citizens):
            if j == 0:
                place(m, XF + 1.9, yf, CUT - 0.8, -0.6, 0.85)
                m.pose('cheer' if cheer else 'idle', t)
                continue
            if T('reframe') - 0.1 < t < T('reframe', 'it') - 0.1 and j == 1:
                u = clamp01((t - T('reframe', 'bridge') + 0.3) / 2.2)
                xx = lerp(-3.0, 3.5, u)
                k_ = 1 - ramp(t, T('reframe', 'it') - 0.35, 0.22, ease.in_)
                place(m, xx, chan(xx) + HI + HC - 0.02, CUT - 1.3, math.pi / 2, 0.8 * k_)
                m.pose('walk', t)
                continue
            k_ = pop_win(t, T('payoff', 'brought') - 0.3 + 0.2 * j, T('payoff', 'some') + 0.3, 0.3)
            if k_ > 0.002:
                place(m, XF - 1.8 if j == 1 else XF + 3.7, yf, CUT - 0.7 - 0.5 * (j - 1), 0.5 if j == 1 else -0.4, 0.85 * k_)
                m.pose('cheer', t + j * 0.3)
            else:
                scale(m.root, 0)

    return update, rig
