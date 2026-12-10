# Episode 001 — Free Ice in the Desert (the Persian yakhchal), Blender build.
# One continuous cutaway diorama. Every animation is a pure function of time,
# keyed to words of the narration through T(line_id, word).
import math
import os
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit import *      # noqa: E402,F401
from base import *     # noqa: E402,F401
from timeline import clamp01, lerp, ease, ramp, pop, win, pop_win, CameraRig  # noqa: E402

SKY = dict(day=('#8ed0f4', '#e6f6fc'), noon=('#9ad6f5', '#fff3d6'), night=('#0f1a3e', '#34477f'),
           dawn=('#9fc2e8', '#ffd9b8'), rain=('#8fa6b5', '#d5dcdc'))


def rot(o, x=0.0, y=0.0, z=0.0):
    """Rotation with the same axis order the overlay code uses (X then Y then Z, intrinsic)."""
    o.rotation_mode = 'ZYX'
    o.rotation_euler = (x, y, z)
    return o


def tbox(w, h, d, mats, uv=(1, 1), **kw):
    """Box with proper UVs. mats: one material, or six in the order +x, -x, +y, -y, +z, -z."""
    bm = bmesh.new()
    lay = bm.loops.layers.uv.new('UVMap')
    x, y, z = w / 2, h / 2, d / 2
    faces = [
        [(x, -y, z), (x, -y, -z), (x, y, -z), (x, y, z)], [(-x, -y, -z), (-x, -y, z), (-x, y, z), (-x, y, -z)],
        [(-x, y, z), (x, y, z), (x, y, -z), (-x, y, -z)], [(-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z)],
        [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], [(x, -y, -z), (-x, -y, -z), (-x, y, -z), (x, y, -z)],
    ]
    cache = {}
    for i, quad in enumerate(faces):
        vs = []
        for p in quad:
            if p not in cache:
                cache[p] = bm.verts.new(p)
            vs.append(cache[p])
        f = bm.faces.new(vs)
        f.material_index = i if isinstance(mats, (list, tuple)) and len(mats) == 6 else 0
        for loop, st in zip(f.loops, ((0, 0), (uv[0], 0), (uv[0], uv[1]), (0, uv[1]))):
            loop[lay].uv = st
    me = bpy.data.meshes.new('tbox')
    bm.to_mesh(me)
    bm.free()
    import kit
    return kit._obj('tbox', me, list(mats) if isinstance(mats, (list, tuple)) else mats, **kw)


def half_ring(Rb, Rt, rb, rt, y0, y1, outM, inM, cutM, seg=28, u_rep=4.5):
    """One course of the dome: a closed half ring (the front half is cut away at local z = 0)."""
    bm = bmesh.new()
    lay = bm.loops.layers.uv.new('UVMap')
    P = lambda r, y, a: (r * math.cos(a), y, -r * math.sin(a))
    ob, ot, ib, it = [], [], [], []
    for i in range(seg + 1):
        a = math.pi * i / seg
        ob.append(bm.verts.new(P(Rb, y0, a))); ot.append(bm.verts.new(P(Rt, y1, a)))
        ib.append(bm.verts.new(P(rb, y0, a))); it.append(bm.verts.new(P(rt, y1, a)))

    def quad(vs, mi, uvs=None):
        f = bm.faces.new(vs)
        f.material_index = mi
        if uvs:
            for loop, st in zip(f.loops, uvs):
                loop[lay].uv = st
        return f
    for i in range(seg):
        u0, u1 = u_rep * i / seg, u_rep * (i + 1) / seg
        quad((ob[i], ob[i + 1], ot[i + 1], ot[i]), 0, ((u0, 0), (u1, 0), (u1, 1), (u0, 1))).smooth = True
        quad((ib[i + 1], ib[i], it[i], it[i + 1]), 1, ((u1, 0), (u0, 0), (u0, 1), (u1, 1))).smooth = True
        quad((ot[i], ot[i + 1], it[i + 1], it[i]), 0)
        quad((ib[i], ib[i + 1], ob[i + 1], ob[i]), 0)
    quad((ib[0], ob[0], ot[0], it[0]), 2)
    quad((ob[seg], ib[seg], it[seg], ot[seg]), 2)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('ring')
    bm.to_mesh(me)
    bm.free()
    import kit
    return kit._obj('ring', me, [outM, inM, cutM])


def rim(w, d, t, h, mat, **kw):
    """A rectangular rim (pool curb) as ONE mesh: outer size w x d, wall thickness t, height h, open underneath."""
    bm = bmesh.new()
    def loop(x, z, y):
        return [bm.verts.new(p) for p in ((-x, y, z), (x, y, z), (x, y, -z), (-x, y, -z))]
    ob, ot = loop(w / 2, d / 2, 0), loop(w / 2, d / 2, h)
    ib, it = loop(w / 2 - t, d / 2 - t, 0), loop(w / 2 - t, d / 2 - t, h)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((ob[i], ob[j], ot[j], ot[i]))
        bm.faces.new((ib[j], ib[i], it[i], it[j]))
        bm.faces.new((ot[i], ot[j], it[j], it[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('rim')
    bm.to_mesh(me)
    bm.free()
    import kit
    return kit._obj('rim', me, mat, **kw)


def blob_xz(rx, rz, y, mat, seed=1, seg=28, wob=0.16, **kw):
    """A flat wobbly puddle shape lying in the ground plane."""
    pts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        k = 1 + wob * math.sin(2 * a + seed) + wob * 0.6 * math.sin(3 * a + seed * 2.1)
        pts.append((rx * k * math.cos(a), y, rz * k * math.sin(a)))
    return poly(pts, mat, **kw)


def bar(x0, y0, x1, y1, width, z, mat, **kw):
    """A straight drawn band on the cutaway face from (x0,y0) to (x1,y1) that can grow from its start: scale.x = 0..1."""
    L = math.hypot(x1 - x0, y1 - y0)
    q = slab([(0, -width / 2), (L, -width / 2), (L, width / 2), (0, width / 2)], mat, 0.0, **kw)
    g = group(q, name='bar')
    g.location = (x0, y0, z)
    rot(g, 0, 0, math.atan2(y1 - y0, x1 - x0))
    return g


def build(T, duration):
    R = rng(7)
    LOOP = T('loop')

    # ---------------------------------------------------------------- camera
    rig = CameraRig()
    key = rig.key
    HOOK = cam(-0.9, -1.0, 9.6, 30, 0.2)
    WIDE = cam(0.5, 6.4, 26, 12)
    key(0, 0.01, HOOK)
    key(T('hook', 'fill') - 0.2, 1.4, cam(-0.2, -1.4, 9.2, 26, 0.1))
    key(T('melt') - 0.1, 1.6, cam(-0.9, -1.2, 9.8, 30))
    key(T('dome') - 0.2, 1.5, cam(0, 4.4, 17.5, 16))
    key(T('t_dome') - 0.5, 1.3, WIDE)
    key(T('mud') - 0.1, 1.3, cam(-2.2, 5.0, 16.5, 14))
    key(T('mix') - 0.3, 1.2, cam(12.3, 1.5, 10.4, 22))
    key(T('hard') - 0.2, 1.3, cam(0, 4.6, 17.5, 16))
    key(T('t_sarooj') - 0.5, 1.2, WIDE)
    key(T('warm') - 0.1, 1.2, cam(0, 3.6, 16.5, 14))
    key(T('hole') - 0.1, 1.2, cam(0, 8.6, 13.5, 10))
    key(T('air', 'cold') - 0.5, 1.5, cam(0, 1.6, 15.5, 16))
    key(T('t_vent') - 0.5, 1.2, WIDE)
    key(T('dry') - 0.1, 1.6, cam(-6, 2.6, 26, 18))
    key(T('tunnel') - 0.2, 1.6, cam(-33, 7.5, 23, 12))
    key(T('tunnel', 'mountains') - 0.9, 2.0, cam(-64, 11.5, 29, 10))
    key(T('tunnel', 'water') - 0.2, 2.6, cam(-40, 8.0, 25, 12))
    key(T('tunnel', 'under') - 0.2, 2.0, cam(-20, 4.6, 23, 20))
    key(T('t_qanat') - 0.5, 1.3, cam(-24, 7.5, 52, 11))
    key(T('hot') - 0.1, 1.4, cam(-14.6, 4.2, 16.5, 28))
    key(T('wall') - 0.1, 1.2, cam(-14.6, 5.0, 18.5, 24))
    key(T('night') - 0.2, 1.6, cam(-14.6, 8.5, 22, 8))
    key(T('night', 'dawn') - 0.4, 1.4, cam(-14.6, 4.2, 16.5, 28))
    key(T('t_wall') - 0.5, 1.3, cam(-9, 6.0, 32, 12))
    key(T('carry') - 0.1, 1.2, cam(-9, 4.2, 26, 22))
    key(T('carry', 'pit') - 0.5, 1.3, cam(0, -0.4, 13, 22))
    key(T('drip') - 0.1, 1.2, cam(0.4, -2.6, 9.5, 12))
    key(T('trench') - 0.1, 1.2, cam(1.3, -4.2, 8, 8))
    key(T('persia') - 0.3, 1.5, cam(-7, 6.0, 38, 12))
    key(T('persia', 'eating') - 0.3, 1.4, cam(2, 3.6, 26, 16))
    key(T('reframe') - 0.2, 1.4, cam(0, 4.8, 20, 14))
    key(LOOP - 0.15, 0.8, HOOK)

    # ---------------------------------------------------------------- stage, backdrop, cast
    build_base()
    bd = dict(sun=None, moon=None, clouds=[], stars=None)
    try:
        if os.environ.get('EP_BARE'):
            raise RuntimeError('bare mode')
        import backdrop
        bd.update(backdrop.build_backdrop() or {})
        backdrop.dress_soil()
    except Exception as e:  # scenery is optional while it is being built
        print('[ep001] backdrop not used:', repr(e))
    man = goat = None
    try:
        if os.environ.get('EP_BARE'):
            raise RuntimeError('bare mode')
        import figures
        man = figures.make_man()
        goat = figures.make_goat()
        man.mud_y = 1.12   # the shovel is cut off at the mud surface of the mixing trough
    except Exception as e:
        print('[ep001] figures not used:', repr(e))
    if man is None:
        class _Stub:
            def __init__(self, col, h):
                self.root = group(at(capsule(0.45, h - 0.9, toon(col)), 0, h / 2, 0))
            def pose(self, *a):
                pass
        man, goat = _Stub(C['robe'], 2.4), _Stub(C['goat'], 1.8)

    stops = [
        dict(t=-1, x=-4.4, z=4.3, ry=0.85, mode='dig'),
        dict(t=T('hook', 'fill') - 0.25, x=-4.4, z=4.3, ry=0.85, mode='idle'),
        dict(t=T('dome') - 0.3, x=-7.4, z=4.7, ry=0.5, mode='idle'),
        dict(t=T('mix') - 0.5, x=8.7, z=4.0, ry=0.95, mode='stir'),
        dict(t=T('warm') - 0.2, x=-7.0, z=4.7, ry=0.5, mode='idle'),
        dict(t=T('hole') - 0.5, x=-10.5, z=4.7, ry=0.5, mode='idle'),
        dict(t=T('air', 'cold') - 0.9, x=-6.95, z=4.8, ry=0.5, mode='idle'),
        dict(t=T('tunnel') - 0.4, x=-24.6, z=4.6, ry=-0.7, mode='dig'),
        dict(t=T('tunnel', 'water') + 0.6, x=-23.4, z=5.0, ry=0.3, mode='idle'),
        dict(t=T('carry') - 0.2, x=-7.2, z=5.0, ry=-0.5, mode='dig'),
        dict(t=T('carry', 'bury'), x=-7.2, z=5.0, ry=0.5, mode='idle'),
        dict(t=T('persia', 'eating') - 0.2, x=6.6, z=4.6, ry=0.3, mode='cheer'),
        dict(t=LOOP - 0.1, x=-4.4, z=4.3, ry=0.85, mode='dig'),
    ]

    soilM = toon(C['pitSide'])
    dirt_pile = group(at(dome(1.0, soilM, 1.3, 0.6, 1.0), 0, 0, 0), at(dome(0.62, toon(C['pitBack']), 1.2, 0.62, 1.0), 1.0, 0, 0.35))
    LIFT = 0.02   # things resting on the ground float a hair above it (coplanar edges make the ink lines flicker)
    at(dirt_pile, -1.3, LIFT, 1.3)
    clods = [ball(0.16 + (i % 2) * 0.05, soilM, seg=14) for i in range(2)]

    # ---------------------------------------------------------------- ice
    iceF = [toon('#ffffff', tex=TEX('ice_front'), flat=True), toon('#ffffff', tex=TEX('ice_front2'), flat=True)]
    iceS, iceT = toon('#ffffff', tex=TEX('ice_side'), flat=True), toon('#ffffff', tex=TEX('ice_top'), flat=True)
    blocks = []
    for L in range(3):
        for r in range(2):
            for c in range(3):
                i = len(blocks)
                fr = iceF[(L + r + c) % 2]
                m = tbox(1.8, 1.16, 1.46, [iceS, iceS, iceT, iceT, fr, fr])
                ry = (R() - 0.5) * 0.09
                blocks.append(dict(m=m, i=i, ry=ry, home=(-1.95 + c * 1.95 + (R() - 0.5) * 0.08, -4.5 + 0.6 + L * 1.2, 3.35 + r * 1.6),
                                   src=(-19.6 + (i % 6) * 2.0, 0.75, -0.3 + (i // 6) * 2.0)))
    wet = toon(C['water'], flat=True)
    puddle = group(blob_xz(2.55, 1.25, 0, wet, seed=2),
                   blob_xz(0.5, 0.11, 0.02, toon('#ffffff', flat=True), seed=5, wob=0.05, line=False),
                   at(blob_xz(0.16, 0.07, 0.02, toon('#ffffff', flat=True), seed=6, wob=0.05, line=False), 0.75, 0, 0.2))
    puddle.children[1].location = (-0.5, 0, 0.3)
    at(puddle, 0, -4.44, 4.2)
    straw = at(tbox(5.96, 0.55, 3.46, toon(C['straw'], tex=TEX('straw')), uv=(2, 1)), 0, -0.62, 4.25)

    # ---------------------------------------------------------------- the dome (back half; the front is cut away)
    outM = toon(C['mudOut'], tex=TEX('bricks'), name='domeOut')
    inM = toon(C['mudIn'], tex=TEX('bricks'), name='domeIn')
    cutM = toon(C['mudCut'], flat=True, name='domeCut')
    dome_g = group(name='dome')
    at(dome_g, 0, 0, CUT - 0.01)
    LAP = 0.015   # courses overlap a hair instead of touching, and alternate courses sit a hair back
    NR, HR = 8, 1.3
    DH = NR * HR
    Rof = lambda y: 1.2 + 5.1 * (1 - y / DH) ** 0.7
    thick = lambda y: 1.5 - 0.9 * (y / DH)
    rings, inner = [], []
    for i in range(NR):
        y0, y1 = i * HR, (i + 1) * HR
        Rb, Rt = Rof(y0), Rof(y1) + 0.22
        rb, rt = Rb - thick(y0), Rt - thick(y1)
        g = half_ring(Rb, Rt, rb, rt, y0 - LAP if i else LIFT, y1, outM, inM, cutM)
        g.parent = dome_g
        g.location[2] = -LAP * (i % 2)
        rings.append(g)
        inner.append((y0, y1, rb, rt))
    vent_cap = half_ring(1.45, 0.06, 0.02, 0.01, DH - LAP, DH + 1.3, outM, inM, cutM, seg=20, u_rep=1.5)
    cap_pivot = group(vent_cap, name='cap')
    at(cap_pivot, 0, 0, CUT - 0.01)
    # tinted "air" panes over the cut opening
    air_pts = []
    for y0, y1, rb, rt in inner:
        air_pts += [(-rb, y0), (-rt, y1)]
    for y0, y1, rb, rt in reversed(inner):
        air_pts += [(rt, y1), (rb, y0)]
    airUpM = toon('#ff7a45', flat=True, alpha=0.0, name='airUp')
    airPitM = toon('#ff7a45', flat=True, alpha=0.0, name='airPit')
    air_up = no_shadow(slab(air_pts, airUpM, CUT + 0.03, line=False))
    air_pit = no_shadow(slab([(-3, -4.5), (3, -4.5), (3, 0), (-3, 0)], airPitM, CUT + 0.01, line=False))
    crumbs = []
    for i, (x, y) in enumerate([(-5.6, 2.4), (-4.3, 5.4), (4.9, 3.9), (3.2, 7.2), (-2.9, 8.1), (5.6, 1.6)]):
        m = box(0.5 + (i % 3) * 0.12, 0.4, 0.4, cutM)
        crumbs.append(dict(m=m, x=x, y=y, vx=(1 if x > 0 else -1) * (0.6 + (i % 2) * 0.5)))
    cloudM = toon('#8b929b', shade=0.86)
    rain_cloud = group(*[at(ball(r, cloudM, seg=20), x, y, z) for x, y, z, r in
                         [(0, 0, 0, 1.5), (1.6, 0.2, 0.1, 1.2), (-1.7, 0.1, 0, 1.25), (0.7, 0.9, -0.2, 1.1), (-0.7, 0.8, 0.1, 1.0), (2.9, -0.2, 0, 0.8), (-2.9, -0.2, 0, 0.8)]], name='raincloud')
    no_shadow(rain_cloud)
    rain_cloud.scale = (2.2, 1.7, 1.1)
    dropM = toon('#8ec3ee', flat=True)
    drops = []
    for i in range(22):
        d = no_shadow(box(0.07, 0.75, 0.07, dropM, line=False))
        drops.append(dict(m=d, ox=(R() - 0.5) * 12, oz=(R() - 0.5) * 2, ph=R()))

    # ---------------------------------------------------------------- mixing station
    woodM, woodD = toon(C['wood']), toon('#9a683d')
    mixM = toon(C['mudOut'], name='mix')
    station = group(at(box(3.5, 0.75, 1.9, woodM), 0, 0.72, 0), at(box(0.32, 0.4, 1.7, woodD), -1.3, 0.2, 0), at(box(0.32, 0.4, 1.7, woodD), 1.3, 0.2, 0),
                    at(box(3.1, 0.14, 1.5, mixM), 0, 1.08, 0), name='station')
    at(station, 11.6, LIFT, 3.4)
    eggM, hairM = toon('#fff5df'), toon(C['goat'])
    ingredients = [
        dict(word='lime', mesh=group(cone(0.55, 0.7, toon('#fbfbf4'), seg=18))),
        dict(word='ash', mesh=group(cone(0.55, 0.6, toon('#8d8d8d'), seg=18))),
        dict(word='egg', mesh=group(at(ball(0.3, eggM, 1, 1.3, 1, seg=16), -0.25, 0, 0), at(ball(0.3, eggM, 1, 1.3, 1, seg=16), 0.3, 0.05, 0))),
        dict(word='goat', mesh=group(at(ball(0.26, hairM, seg=14), -0.18, 0, 0), at(ball(0.3, hairM, seg=14), 0.14, 0.08, 0), at(ball(0.22, hairM, seg=14), 0, -0.14, 0.1))),
    ]
    for i, g in enumerate(ingredients):
        g['x'] = 10.4 + i * 0.8
    at(goat.root, 15.7, 0, 3.6)
    rot(goat.root, 0, 0.35, 0)

    # ---------------------------------------------------------------- qanat
    aq = []
    for a in range(28):
        th = a / 28 * 2 * math.pi
        aq.append((-86 + math.cos(th) * 15 * (1 + 0.08 * math.sin(th * 3)), 3.1 + math.sin(th) * 3.3))
    aquifer = slab(aq, toon(C['aquifer'], flat=True), CUT + 0.03)
    tunM = toon(C['tunnel'], flat=True)
    tunnel = bar(-27.3, tun(-27.3), -73, tun(-73), 1.05, CUT + 0.055, tunM)
    waterF = toon(C['water'], flat=True)
    q_water = bar(-73, tun(-73) - 0.26, -27.3, tun(-27.3) - 0.26, 0.44, CUT + 0.105, waterF, line=False)
    shafts = []
    for x in (-34, -41, -48, -55, -62, -69):
        h = surf(x) - tun(x)
        sh = group(slab([(-0.35, -h), (0.35, -h), (0.35, 0), (-0.35, 0)], tunM, 0.0), name='shaft')
        at(sh, x, surf(x), CUT + 0.08)
        mound = group(dome(0.95, toon(C['sandDark']), 1, 0.42, 1, seg=20), at(no_line(cyl(0.36, 0.36, 0.02, toon(C['tunnel'], flat=True), seg=16)), 0, 0.4, 0), name='mound')
        at(mound, x, surf(x), CUT - 1.1)
        shafts.append(dict(sh=sh, mound=mound, x=x))
    rockM = toon(C['rock'])
    outlet = group(at(box(0.3, 1.0, 0.9, rockM), -0.5, 0.5, 0), at(box(0.3, 1.0, 0.9, rockM), 0.5, 0.5, 0), at(box(1.5, 0.3, 1.0, rockM), 0, 1.05, 0), name='outlet')
    at(outlet, -26.6, LIFT, 3.2)
    channel = group(at(box(6.4, 0.08, 0.7, waterF), 3.2, 0.07, 0), name='channel')
    at(channel, -26.9, 0, 3.2)

    # basin / pools / shade wall
    wallM = toon(C['wall'])
    basin = group(at(box(12.5, 0.1, 6.5, toon('#b98a57')), 0, 0.05, 0), rim(12.9, 6.9, 0.4, 0.5, wallM), name='basin')
    at(basin, -14.6, LIFT, 1.7)
    waterM = toon(C['water'], tex=TEX('streaks'), flat=True, name='poolWater')
    basin_water = group(at(tbox(12.4, 0.1, 6.4, waterM, uv=(2, 1)), 6.2, 0, 0), name='poolWaterG')
    basin_water.parent = basin
    at(basin_water, -6.2, 0.33, 0)
    dividers = group(at(box(0.32, 0.5, 6.4, wallM), -2.05, 0.2, 0), at(box(0.32, 0.5, 6.4, wallM), 2.05, 0.2, 0), name='dividers')
    dividers.parent = basin
    wall_mats = [toon(C['wall'], tex=TEX('bricks')), toon('#d4b481', tex=TEX('bricks'))]
    wall_segs = []
    for i in range(6):
        big = i % 2 == 0
        w_, h_, d_ = (2.36, 5.0, 1.0) if big else (2.26, 4.9, 0.9)
        m = at(tbox(w_, h_, d_, wall_mats[i % 2], uv=(1, 2.5)), -21.4 + 1.13 + i * 2.26, h_ / 2, -2.55 if big else -2.62)
        wall_segs.append(dict(m=m, h=h_))
    shadowM = toon('#27304f', flat=True, alpha=0.3, name='shade')
    shadow = group(no_shadow(poly([(-6.8, 0, 7.4), (6.8, 0, 7.4), (6.8, 0, 0), (-6.8, 0, 0)], shadowM, line=False)), name='shadeG')
    at(shadow, -14.6, 0.56, -2.1)

    # trench in the pit floor, meltwater, drips
    trench = group(slab([(-0.85, -1.0), (0.85, -1.0), (0.85, 0), (-0.85, 0)], toon('#7d5330', flat=True), 0.0), name='trench')
    at(trench, 2.0, -4.5, CUT + 0.03)
    trenchWM = toon(C['water'], flat=True, name='trenchWater')
    trench_water = group(slab([(-0.75, 0), (0.75, 0), (0.75, 0.8), (-0.75, 0.8)], trenchWM, 0.0, line=False), name='trenchW')
    at(trench_water, 2.0, -5.45, CUT + 0.06)
    melt_strip = group(at(box(5.9, 0.3, 0.2, waterF), 0, 0.15, 0), name='melt')
    at(melt_strip, 0, -4.47, 5.87)
    drips = [dict(m=ball(0.13, waterF, 0.85, 1.25, 0.85, seg=12), x=-2.2 + i * 1.1, ph=i * 0.23) for i in range(5)]

    # dessert
    bowlM = toon('#3fb7c9')
    dessert = group(at(lathe([(0.0, 0.0), (0.55, 0.0), (0.45, 0.28), (0.3, 0.34), (0.95, 0.95), (1.0, 1.08), (0.0, 1.08)], bowlM, seg=24), 0, 0, 0),
                    at(ball(0.5, toon('#fff7ea'), seg=20), -0.35, 1.3, 0), at(ball(0.5, toon('#ffd9e2'), seg=20), 0.4, 1.33, 0), at(ball(0.48, toon('#fff7ea'), seg=20), 0, 1.75, 0), name='dessert')
    at(dessert, 9.4, LIFT, 4.4)

    present = lambda t, t0, t1=LOOP: pop_win(t, t0, t1)
    mixc = mix_hex

    # ================================================================ per-frame update
    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        # ---------- sky, sun, night
        nightA = win(t, T('night', 'clear') - 0.5, T('night', 'dawn') + 0.2, 1.1, 1.2)
        nightB = win(t, T('trench', 'next') - 0.2, T('trench', 'freezes') + 1.0, 0.7, 0.8)
        night = max(nightA, nightB)
        noon = win(t, T('melt', 'noon') - 0.3, T('dome'), 0.8, 0.8) + win(t, T('hot') - 0.2, T('wall'), 0.8, 0.8)
        rain = win(t, T('mud', 'crumbles') - 0.6, T('mix') + 0.1, 0.6, 0.6)
        dawn = win(t, T('night', 'dawn') - 0.2, T('t_wall') + 0.3, 0.9, 1.2)
        top, hor = mixc(SKY['day'][0], SKY['noon'][0], noon), mixc(SKY['day'][1], SKY['noon'][1], noon)
        top, hor = mixc(top, SKY['rain'][0], rain * 0.9), mixc(hor, SKY['rain'][1], rain * 0.9)
        top, hor = mixc(top, SKY['dawn'][0], dawn * (1 - night)), mixc(hor, SKY['dawn'][1], dawn * (1 - night))
        top, hor = mixc(top, SKY['night'][0], night), mixc(hor, SKY['night'][1], night)
        sky(top, hor)
        if rain > night:
            tint('#aab4c0', rain * 0.35)
        else:
            tint('#7d92dc', night * 0.62)
        if bd['sun']:
            bd['sun'].location[0] = cpx * 0.85 + 62
            bd['sun'].location[1] = lerp(92, -60, night) + noon * 6
            s = 1 + noon * 0.55 + 0.03 * math.sin(t * 3)
            bd['sun'].scale = (s, s, s)
        if bd['moon']:
            bd['moon'].location[0] = cpx * 0.85 - 38
            bd['moon'].location[1] = lerp(-60, 108, night)
        for i, c in enumerate(bd['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.5 + i * 0.15)
        if bd['stars']:
            show(bd['stars'], night > 0.5)

        # ---------- the man
        a = stops[0]
        for s_ in stops:
            if t >= s_['t']:
                a = s_
        idx = stops.index(a)
        prev = stops[max(0, idx - 1)]
        dist = math.hypot(a['x'] - prev['x'], a['z'] - prev['z'])
        mv = 1.0 if idx == 0 else clamp01((t - a['t']) / (0.5 if dist > 6 else max(0.5, dist / 3.2)))
        sc, mode, ry = 1.0, a['mode'], a['ry']
        if dist > 6:   # too far to walk in shot: pop out, pop in
            sc = 1 - ease.in_(mv * 2) if mv < 0.5 else pop(mv, 0.5, 0.5)
            px, pz = (prev['x'], prev['z']) if mv < 0.5 else (a['x'], a['z'])
        else:
            e = ease.inOut(mv)
            px, pz = lerp(prev['x'], a['x'], e), lerp(prev['z'], a['z'], e)
            if mv < 1 and dist > 0.3:
                mode, ry = 'walk', math.atan2(a['x'] - prev['x'], a['z'] - prev['z'])
        man.root.location = (px, surf(px), pz)
        rot(man.root, 0, ry, 0)
        scale(man.root, sc)
        man.pose(mode, t)

        digging = 1 if (t < T('hook', 'fill') - 0.3 or t > LOOP + 0.3) else 0
        for i, m in enumerate(clods):   # dirt leaves the blade at the flick of each dig cycle and lands on the pile
            v = ((t / 0.85 - 0.75 - i * 0.07) % 1) / 0.5
            m.location = (lerp(-2.8, -1.0 + i * 0.5, v), lerp(1.2, 0.3, v) + math.sin(min(1, v) * math.pi) * 1.7, lerp(4.8, 1.5, v))
            scale(m, digging * (1 if v < 1 else 0))
        scale(dirt_pile, 1 - ramp(t, T('dome') - 0.6, 0.3) if t < T('dome') - 0.3 else ramp(t, LOOP + 0.2, 0.3))

        # ---------- ice blocks
        meltK = ramp(t, T('melt', 'sun'), T('melt', 'puddle') - T('melt', 'sun') + 0.3, ease.inOut)
        first_gone = t > T('dome') + 0.8
        for bl in blocks:
            m, home, i, src = bl['m'], bl['home'], bl['i'], bl['src']
            if t < T('carry', 'break') - 0.2:
                t0 = T('hook', 'fill') + 0.15 + i * 0.075
                k = ramp(t, t0, 0.55, ease.outBounce)
                sy = 1 - meltK
                yy = lerp(home[1] + 12, lerp(home[1], -4.5 + 0.6 * sy + (home[1] + 3.9) * sy * 0.98, meltK), k)
                m.location = (home[0], yy, home[2])
                rot(m, 0, bl['ry'], 0)
                shr = 1 - ease.in_(meltK) * 0.96
                scale(m, shr if (t >= t0 and not first_gone) else 0, max(0.003, sy), shr)
            elif t < LOOP:
                born = pop(t, T('carry', 'break') + (i % 6) * 0.04, 0.3)
                t0 = T('carry', 'haul') + i * 0.085
                k = ramp(t, t0, 0.75, ease.inOut)
                s = lerp(0.62, 1, k) * born
                m.location = (lerp(src[0], home[0], k), lerp(src[1], home[1], k) + math.sin(k * math.pi) * 6.5, lerp(src[2], home[2], k))
                rot(m, 0, bl['ry'], math.sin(k * math.pi) * 0.5)
                scale(m, s, s * (1 if k > 0 else 0.5), s)
            else:
                rot(m, 0, bl['ry'], 0)
                m.location = home
                scale(m, 1 - ramp(t, LOOP, 0.25, ease.in_))
        pk = meltK * (1 - ramp(t, T('dome') + 0.3, 0.5))
        scale(puddle, pk, 1 if pk > 0.002 else 0, meltK)
        sk = present(t, T('carry', 'straw') - 0.1)
        scale(straw, sk, sk, 1 if sk > 0.002 else 0)

        # ---------- dome
        dome_gone = ramp(t, LOOP, 0.28, ease.in_)
        scale(dome_g, 1 - dome_gone)
        for i, g in enumerate(rings):
            t0 = T('dome', 'build') + i * 0.16
            k = ramp(t, t0, 0.5, ease.outBounce)
            g.location[1] = (1 - k) * 9
            if dome_gone < 0.99:
                show(g, t >= t0)
        cap_t0 = T('dome', 'build') + NR * 0.16
        cap_in = ramp(t, cap_t0, 0.5, ease.outBounce)
        cap_out = ramp(t, T('hole', 'hole') - 0.15, 1.0, ease.in_)
        cap_pivot.location = (cap_out * 9, (1 - cap_in) * 9 + math.sin(cap_out * math.pi * 0.6) * 5 - cap_out * 2, CUT - 0.01 - cap_out * 4)
        rot(cap_pivot, 0, 0, -cap_out * 2.2)
        show(cap_pivot, t >= cap_t0 and cap_out < 1)
        hardK = ramp(t, T('hard', 'sets'), 1.2)
        soak = win(t, T('mud', 'soaks'), T('mud', 'crumbles') + 0.2, 0.5, 0.5)
        set_color(outM, mixc(C['mudOut'], C['sarOut'], hardK))
        set_color(inM, mixc(C['mudIn'], C['sarIn'], hardK))
        set_color(cutM, mixc(mixc(C['mudCut'], C['sarCut'], hardK), '#f08a55', soak * 0.55))
        warmK = ramp(t, T('warm', 'air'), 1.0)
        ventK = ramp(t, T('air', 'rises'), 1.4)
        coldK = ramp(t, T('air', 'cold'), 1.4)
        air_end = 1 - ramp(t, T('dry') - 0.2, 0.8)
        a_up = 0.34 * warmK * (1 - ventK * 0.75) * air_end
        a_pit = (0.34 * warmK * (1 - coldK) + 0.4 * coldK) * air_end
        set_alpha(airUpM, a_up); show(air_up, a_up > 0.004)
        set_alpha(airPitM, a_pit); show(air_pit, a_pit > 0.004)
        set_color(airPitM, mixc('#ff7a45', '#2f9bff', coldK))

        # rain + crumbs
        rain_on = win(t, T('mud', 'crumbles') - 0.7, T('mix') + 0.2, 0.5, 0.5)
        rcx = lerp(22, 0.5, ramp(t, T('mud', 'crumbles') - 1.0, 1.1, ease.out)) - ramp(t, T('mix'), 0.9, ease.in_) * 26
        rain_cloud.location = (rcx, 16.5, CUT - 1)
        show(rain_cloud, T('mud', 'crumbles') - 1.1 < t < T('mix') + 1)
        for d in drops:
            y = 15 - ((t * 1.9 + d['ph']) % 1) * 15.5
            d['m'].location = (rcx + d['ox'], y, CUT - 1 + d['oz'])
            show(d['m'], rain_on > 0.5)
        for i, c in enumerate(crumbs):
            dt = t - (T('mud', 'crumbles') + i * 0.12)
            on = 0 < dt < 1.4 and t < T('mix')
            show(c['m'], on)
            if on:
                c['m'].location = (c['x'] + c['vx'] * dt * 1.6, max(0.2, c['y'] + 1.5 * dt - 9 * dt * dt), CUT + 0.4)
                rot(c['m'], 0, 0, dt * 5 * (1 if i % 2 else -1))

        # ---------- mixing station
        scale(station, pop_win(t, T('mix') - 0.4, T('t_sarooj') + 1.3))
        set_color(mixM, mixc(C['mudOut'], C['sarOut'], ramp(t, T('mix', 'lime'), T('hard') - T('mix', 'lime'))))
        for g in ingredients:
            t0 = T('mix', g['word']) - 0.12
            inK = pop(t, t0, 0.32)
            fall = ramp(t, t0 + 0.75, 0.4, ease.in_)
            y = lerp(4.3, 1.3, fall) + math.sin(t * 4 + g['x']) * 0.08 * (1 - fall)
            g['mesh'].location = (lerp(g['x'], 11.6, fall), y, 3.4)
            scale(g['mesh'], inK * (1 - fall) * 1.7)
        bleat = win(t, T('mix', 'goat') - 0.1, T('mix', 'goat') + 0.9, 0.1, 0.2)
        goat.pose(t, bleat)
        scale(goat.root, present(t, T('mix') - 0.2, T('t_sarooj') + 1.3))

        # ---------- qanat
        dig_span = T('tunnel', 'sloping') - T('tunnel', 'dig') + 0.4
        digK = ramp(t, T('tunnel', 'dig'), dig_span, ease.inOut) * (1 - dome_gone)
        scale(tunnel, digK, 1 if digK > 0.002 else 0, 1 if digK > 0.002 else 0)
        for s_ in shafts:
            reach = (-27.3 - s_['x']) / (73 - 27.3)
            k = pop(t, T('tunnel', 'dig') + reach * dig_span, 0.3) * (1 - dome_gone)
            scale(s_['sh'], 1 if k > 0.002 else 0, k, 1 if k > 0.002 else 0)
            scale(s_['mound'], k)
        scale(aquifer, present(t, T('tunnel', 'mountains') - 0.6))
        flowK = ramp(t, T('tunnel', 'water') - 0.2, T('tunnel', 'all') - T('tunnel', 'water') + 0.2, ease.inOut) * (1 - dome_gone)
        scale(q_water, flowK, 1 if flowK > 0.002 else 0, 1 if flowK > 0.002 else 0)
        scale(outlet, present(t, T('tunnel', 'dig') - 0.1))
        chanK = ramp(t, T('tunnel', 'all'), 0.6) * (1 - dome_gone)
        scale(channel, chanK, 1 if chanK > 0.002 else 0, 1 if chanK > 0.002 else 0)
        bk = present(t, T('tunnel', 'under') - 0.2)
        scale(basin, bk)
        fillK = ramp(t, T('tunnel', 'all') + 0.5, 0.9, ease.out)
        harvested = 1 - ramp(t, T('drip'), 1.2, ease.out) if t > T('carry', 'break') - 0.05 else 0
        wk = fillK * (1 - harvested)
        if bk > 0.002:
            scale(basin_water, wk, 1 if wk > 0.002 else 0, 1 if wk > 0.002 else 0)
            dk = present(t, T('wall', 'pools') - 0.15, LOOP)
            scale(dividers, dk)
        frozen = ramp(t, T('night', 'dawn') - 0.5, 1.4) * (1 if t < T('carry', 'break') else 0)
        set_color(waterM, mixc(C['water'], C['iceWhite'], frozen))
        for i, ws in enumerate(wall_segs):
            m = ws['m']
            k = pop(t, T('wall', 'build') + i * 0.13, 0.4) if t < LOOP else 1 - dome_gone
            m.location[1] = ws['h'] / 2 * k + LIFT
            scale(m, 1 if k > 0.002 else 0, k, 1 if k > 0.002 else 0)
        shK = ramp(t, T('wall', 'shade') - 0.5, 0.8, ease.out) * (1 - night) * (1 - dome_gone)
        scale(shadow, 1 if shK > 0.01 else 0, 1 if shK > 0.01 else 0, max(0.003, shK) if shK > 0.01 else 0)

        # ---------- melt + trench
        drip_on = win(t, T('drip'), T('trench', 'drains') + 0.6, 0.2, 0.4)
        for d in drips:
            u = (t * 1.25 + d['ph']) % 1
            d['m'].location = (d['x'], lerp(-1.4, -4.3, u * u), 5.85)
            scale(d['m'], 1 - u * 0.3 if drip_on > 0.5 else 0)
        stripK = ramp(t, T('drip', 'melts') - 0.5, 1.3) * (1 - ramp(t, T('trench', 'drains'), 1.2))
        scale(melt_strip, 1 if stripK > 0.01 else 0, stripK, 1 if stripK > 0.01 else 0)
        tk = present(t, T('trench', 'trench') - 0.15)
        scale(trench, 1 if tk > 0.002 else 0, tk, 1 if tk > 0.002 else 0)
        twK = ramp(t, T('trench', 'drains'), 1.1) * (1 - dome_gone)
        scale(trench_water, 1 if twK > 0.01 else 0, twK, 1 if twK > 0.01 else 0)
        set_color(trenchWM, mixc(C['water'], C['iceWhite'], ramp(t, T('trench', 'freezes') - 0.1, 0.6)))

        # ---------- dessert
        scale(dessert, 1.25 * present(t, T('persia', 'frozen') - 0.1))

    return update, rig
