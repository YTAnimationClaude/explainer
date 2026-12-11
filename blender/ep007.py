# Episode 007 — Why an Igloo Is Warm. Blender build.
# An igloo sliced in half on the cut plane: the snow wall in section (full of trapped air), the blocks laid in a
# rising spiral (and a wrong dome that falls in), the door that lets the warm air out, the entrance tunnel dug lower
# than the floor (the cold trap), the raised sleeping bench, the vent hole, and the blizzard outside.
#
# Authoring space as in the other episodes: x right, y up, z toward the camera, cutaway plane z = CUT.
# The igloo is centred on the cut plane: only its back half is built in 3D; the front half is its section.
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
    snow='#f6f9fc', snowCut='#e4eef7', snowDeep='#d3e3f0', ice='#bfe3f2', sea='#3f86b8', line='#9bb6cc',
    block='#eef5fb', blockCut='#dbe8f3', bubble='#ffffff', fur='#8a5a35', fur2='#b07a4a', lamp='#ffcf4a',
    stone='#8f8a80', warm='#ff9a3c', cold='#4fa6e8', parka='#d0603a', parka2='#3f78b8', trench='#c6dbeb',
)

R, TH = 4.0, 0.6               # inner radius and wall thickness
HD = 4.5                        # inner dome height
NR = 7                          # rows of blocks
TX0, TX1, TY = 2.6, 10.5, -1.7  # the tunnel trench: from inside the floor out to x = TX1, floor at TY
BX0, BX1, BY = -3.75, 0.6, 1.0  # the sleeping bench


def dome_pt(th, ph, off=0.0):
    """Point on the dome: th = elevation 0..pi/2, ph = azimuth 0..pi (behind the cut plane)."""
    r = (R + off) * math.cos(th)
    return Vector((r * math.cos(ph), (HD + off) * math.sin(th), CUT - r * math.sin(ph)))


def row_th(k):
    return (k / NR) * (math.pi / 2), ((k + 1) / NR) * (math.pi / 2)


# ---------------------------------------------------------------- stage
def build_stage():
    import backdrop as bd
    out = {}
    gM = toon(C['snow'], tex=TEX('plaster'), name='snowGround')
    xs = breaks((-400, -80, 10), (-80, 120, 1.0), (120, 400, 10))
    out['ground'] = sheet(xs, breaks((-24, CUT, 1.0)), lambda x, z: (x, 0.0, z), gM, uv=lambda x, z: (x / 9, z / 9))
    out['far'] = sheet(xs, breaks((-300, -22, 6.0)), lambda x, z: (x, 0.05, z), gM, uv=lambda x, z: (x / 9, z / 9), line=False)
    YB = -60.0
    faceM = toon(C['snowCut'], tex=TEX('plaster'), flat=True, name='snowFace')
    out['face'] = sheet(xs, breaks((0, 1, 0.05)), lambda x, v: (x, YB * (1 - v), CUT), faceM, uv=lambda x, v: (x / 8, YB * (1 - v) / 8))
    before = set(bpy.data.objects)
    mb = bd.MB(uv=lambda x, y, z: (x / 8, y / 8))
    deepM = toon(C['snowDeep'], tex=TEX('plaster'), flat=True, name='snowDeep')
    iceM = toon(C['ice'], tex=TEX('streaks'), flat=True, name='seaIce')
    seaM = toon(C['sea'], flat=True, name='sea')
    l1 = lambda x: -2.6 + 0.2 * math.sin(x * 0.3 + 1)
    l2 = lambda x: -4.6 + 0.15 * math.sin(x * 0.2 + 2)
    l3 = lambda x: -8.0 + 0.3 * math.sin(x * 0.17)
    xf = breaks((-200, 200, 0.5))
    for a, b in zip(xf, xf[1:]):
        mb.face([(a, l2(a), CUT + 0.01), (b, l2(b), CUT + 0.01), (b, l1(b), CUT + 0.01), (a, l1(a), CUT + 0.01)], deepM)
        mb.face([(a, l3(a), CUT + 0.01), (b, l3(b), CUT + 0.01), (b, l2(b), CUT + 0.01), (a, l2(a), CUT + 0.01)], iceM)
        mb.face([(a, YB, CUT + 0.01), (b, YB, CUT + 0.01), (b, l3(b), CUT + 0.01), (a, l3(a), CUT + 0.01)], seaM)
    mb.obj('layers')
    mb = bd.MB()
    for f, c in ((l1, C['line']), (l2, '#8fb8d0'), (l3, '#2c6a96')):
        pts = [(x, f(x)) for x in xf]
        for i in range(0, len(pts) - 1, 40):
            mb.stroke(pts[i:i + 41], 0.07, CUT + 0.02, c, steps=160, round_ends=False)
    r = random.Random(5)
    for i in range(120):     # bubbles in the sea, cracks in the ice
        x, y = -100 + 200 * r.random(), -9 - 40 * r.random()
        mb.oval(x, y, CUT + 0.02, 0.12, 0.12, '#7fb6dc', seg=10)
    for i in range(60):
        x, y = -100 + 200 * r.random(), -5.0 - 2.6 * r.random()
        mb.stroke([(x, y), (x + 0.8, y - 0.3), (x + 1.3, y - 0.2)], 0.05, CUT + 0.02, '#9ccbe0', steps=6)
    mb.obj('layer_marks')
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
    d1, d2 = bd.waves(71, 55), bd.waves(72, 40)
    hang(bd.curtain('ice_mtn', xs, lambda x: 6.0 + 9.0 * d1(x), -280, toon('#e6eef8', flat=True), toon('#8aa3c4', flat=True), 0.3))
    hang(bd.curtain('ice_near', xs, lambda x: 1.0 + 1.8 * d2(x), -170, toon('#f4f8fc', flat=True), toon('#9bb6cc', flat=True), 0.25))
    sky = dict(sun=bd._sun(), clouds=bd._clouds()[:3])
    bd._stash([o for o in bpy.data.objects if o not in before])
    return sky


# ---------------------------------------------------------------- the igloo
def build_igloo():
    import backdrop as bd
    P = {}
    bM = toon(C['block'], tex=TEX('plaster'), name='snowBlock')
    blocks = []
    order = 0
    for k in range(NR):
        t0, t1 = row_th(k)
        thm = (t0 + t1) / 2
        rr = R * math.cos(thm)
        n = max(3, int(math.ceil(math.pi * rr / 1.15)))
        hgt = HD * (math.sin(t1) - math.sin(t0)) * 0.98
        for i in range(n):
            ph = (i + 0.5) / n * math.pi
            p = dome_pt(thm, ph, TH / 2)
            wdt = math.pi * (R + TH / 2) * math.cos(thm) / n * 0.96
            o = box(wdt, max(0.35, hgt), TH, [bM])
            nrm = (p - Vector((0, 0, CUT))).normalized()
            q = nrm.to_track_quat('Z', 'Y')
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = q
            o.location = p
            o['rest'] = tuple(p)
            o['k'], o['order'] = k, order
            order += 1
            blocks.append(o)
    # the key block on top
    kb = box(1.1, 0.5, 1.1, [bM])
    kb.location = (0, HD + TH / 2 - 0.05, CUT - 0.55)
    kb['rest'] = tuple(kb.location)
    kb['k'], kb['order'] = NR, order
    blocks.append(kb)
    P['blocks'], P['nblocks'] = blocks, order + 1
    # the wall in section: one ring piece per row and side, with trapped-air bubbles
    cutM = toon(C['blockCut'], tex=TEX('plaster'), flat=True, name='blockCut')
    rings = []
    rnd = random.Random(7)
    for k in range(NR):
        t0, t1 = row_th(k)
        for side in (1, -1):
            mb = bd.MB(uv=lambda x, y, z: (x / 4, y / 4))
            pts_o, pts_i = [], []
            for j in range(7):
                th = lerp(t0, t1, j / 6)
                pts_o.append((side * (R + TH) * math.cos(th), (HD + TH) * math.sin(th)))
                pts_i.append((side * R * math.cos(th), HD * math.sin(th)))
            for j in range(6):
                q = [pts_i[j], pts_o[j], pts_o[j + 1], pts_i[j + 1]]
                q = [(x, y) for x, y in q]
                mb.face([(x, y, CUT + 0.02) for x, y in q], cutM)
            mb.stroke([pts_i[0], pts_o[0]], 0.05, CUT + 0.025, '#a9c3d8', steps=2)
            for _ in range(5):
                th = lerp(t0, t1, rnd.random())
                rad = R + TH * (0.15 + 0.7 * rnd.random())
                mb.oval(side * rad * math.cos(th), rad * HD / R * math.sin(th), CUT + 0.024, 0.05, 0.05, '#c8dbea', seg=8)
            o = mb.obj(f'ring{k}{side}')
            o['k'], o['side'] = k, side
            rings.append(o)
    P['rings'] = rings
    # outline of the whole section (drawn on top, shown when complete)
    mb = bd.MB()
    out_ = [(math.cos(math.pi * j / 60) * (R + TH), (HD + TH) * math.sin(math.pi * j / 60)) for j in range(61)]
    inn = [(math.cos(math.pi * j / 60) * R, HD * math.sin(math.pi * j / 60)) for j in range(61)]
    mb.stroke(out_, 0.08, CUT + 0.03, INK, steps=120, round_ends=False)
    mb.stroke(inn, 0.08, CUT + 0.03, INK, steps=120, round_ends=False)
    P['outline'] = mb.obj('ring_outline')
    # magnified trapped air (big bubbles in the left wall) for the close-up
    mb = bd.MB()
    for _ in range(26):
        th = 0.15 + 0.6 * rnd.random()
        rad = R + TH * (0.12 + 0.76 * rnd.random())
        rb = 0.04 + 0.05 * rnd.random()
        mb.oval(-rad * math.cos(th), rad * HD / R * math.sin(th), CUT + 0.03, rb + 0.015, rb + 0.015, '#9fbcd4', seg=10)
        mb.oval(-rad * math.cos(th), rad * HD / R * math.sin(th), CUT + 0.032, rb, rb, C['bubble'], seg=10)
    P['bubbles'] = mb.obj('air_pockets')
    # the vent hole at the top (a dark notch on the section)
    mb = bd.MB()
    mb.face([(-0.18, HD - 0.05, CUT + 0.035), (0.18, HD - 0.05, CUT + 0.035), (0.18, HD + TH + 0.05, CUT + 0.035), (-0.18, HD + TH + 0.05, CUT + 0.035)], '#9fbfd8')
    P['vent'] = mb.obj('vent')
    # the door at floor level (a gap in the bottom right of the wall)
    mb = bd.MB()
    mb.face([(R - 0.05, 0.0, CUT + 0.04), (R + TH + 0.05, 0.0, CUT + 0.04), (R + TH + 0.05, 1.9, CUT + 0.04), (R - 0.05, 1.9, CUT + 0.04)], '#bcd6ea')
    P['door'] = mb.obj('door_gap')
    # the tunnel: a trench lower than the floor, and a low roof outside
    mb = bd.MB()
    mb.face([(TX0 - 0.07, TY - 0.07, CUT + 0.03), (TX1 + 0.07, TY - 0.07, CUT + 0.03), (TX1 + 0.07, 0.0, CUT + 0.03), (TX0 - 0.07, 0.0, CUT + 0.03)], INK)
    mb.face([(TX0, TY, CUT + 0.033), (TX1, TY, CUT + 0.033), (TX1, 0.0, CUT + 0.033), (TX0, 0.0, CUT + 0.033)], C['trench'])
    for x in (TX0 + 0.6, TX0 + 1.2):      # steps up into the igloo
        pass
    mb.face([(TX0 - 0.07, TY + 0.55, CUT + 0.036), (TX0 + 0.9, TY + 0.55, CUT + 0.036), (TX0 + 0.9, TY + 0.62, CUT + 0.036), (TX0 - 0.07, TY + 0.62, CUT + 0.036)], '#9bb6cc')
    P['trench'] = mb.obj('trench')
    roofM = toon(C['block'], tex=TEX('plaster'), name='tunnelRoof')
    mb = bd.MB(uv=lambda x, y, z: (x / 4, y / 4))
    mb.face([(R + TH - 0.05, 1.05, CUT + 0.02), (TX1 - 1.2, 1.05, CUT + 0.02), (TX1 - 1.2, 1.55, CUT + 0.02), (R + TH - 0.05, 1.55, CUT + 0.02)], cutM)
    roof_sec = mb.obj('tunnel_roof_sec')
    P['roof'] = group(at(box(TX1 - 1.2 - R - TH, 0.5, 1.6, [roofM]), (R + TH + TX1 - 1.2) / 2, 1.3, CUT - 0.8),
                      at(box(TX1 - 1.2 - R - TH, 1.05, 0.4, [roofM]), (R + TH + TX1 - 1.2) / 2, 0.52, CUT - 1.4), roof_sec, name='tunnelRoof')
    # the bench with furs, and the lamp
    benchM = toon(C['block'], tex=TEX('plaster'), name='bench')
    mb = bd.MB(uv=lambda x, y, z: (x / 4, y / 4))
    mb.face([(BX0 - 0.06, -0.02, CUT + 0.03), (BX1 + 0.06, -0.02, CUT + 0.03), (BX1 + 0.06, BY + 0.06, CUT + 0.03), (BX0 - 0.06, BY + 0.06, CUT + 0.03)], INK)
    mb.face([(BX0, 0.0, CUT + 0.033), (BX1, 0.0, CUT + 0.033), (BX1, BY, CUT + 0.033), (BX0, BY, CUT + 0.033)], cutM)
    P['bench'] = group(at(box(BX1 - BX0, BY, 2.6, [benchM]), (BX0 + BX1) / 2, BY / 2, CUT - 1.3),
                       at(box(BX1 - BX0 - 0.2, 0.16, 2.4, [toon(C['fur'], name='fur')]), (BX0 + BX1) / 2, BY + 0.08, CUT - 1.2),
                       at(ball(0.5, toon(C['fur2'], name='fur2'), sy=0.35, seg=14), BX0 + 0.8, BY + 0.2, CUT - 0.6),
                       mb.obj('bench_sec'), name='bench')
    stM = toon(C['stone'], name='lampStone')
    P['lamp'] = group(at(box(0.8, 0.55, 0.8, [benchM]), 1.7, 0.27, CUT - 1.0), at(cyl(0.35, 0.25, 0.14, stM, seg=14), 1.7, 0.62, CUT - 1.0), name='lamp')
    P['flame'] = no_shadow(at(cone(0.09, 0.32, toon(C['lamp'], flat=True, name='flame'), seg=10), 1.95, 0.84, CUT - 1.0))
    # air colours: alpha sheets in front of the section
    P['warmM'] = toon(C['warm'], flat=True, alpha=0.0, name='warmAir')
    P['coldM'] = toon(C['cold'], flat=True, alpha=0.0, name='coldAir')
    P['trenchColdM'] = toon(C['cold'], flat=True, alpha=0.0, name='trenchCold')
    dome_poly = [(R * math.cos(math.pi * j / 40), HD * math.sin(math.pi * j / 40), CUT + 0.3) for j in range(41)]
    P['warmAir'] = no_shadow(no_line(poly(dome_poly, P['warmM'])))
    P['coldAir'] = no_shadow(no_line(poly([(x, y, z + 0.01) for x, y, z in dome_poly], P['coldM'])))
    P['trenchCold'] = no_shadow(no_line(poly([(TX0, TY, CUT + 0.3), (TX1, TY, CUT + 0.3), (TX1, 0.0, CUT + 0.3), (TX0, 0.0, CUT + 0.3)], P['trenchColdM'])))
    # chevrons and puffs
    P['warmUp'], P['coldDown'] = [], []
    for kind, col, sgn in (('warmUp', C['warm'], 1), ('coldDown', C['cold'], -1)):
        for i in range(6):
            mb = bd.MB()
            mb.stroke([(-0.26, -0.16 * sgn), (0, 0.1 * sgn), (0.26, -0.16 * sgn)], 0.1, 0.0, col, steps=8)
            P[kind].append(mb.obj(f'{kind}{i}'))
    pM = toon('#ffc58a', name='warmPuff')
    P['doorPuffs'] = [no_shadow(no_line(ball(0.35, pM, seg=12))) for _ in range(6)]
    vM = toon('#e6e6e6', name='ventPuff')
    P['ventPuffs'] = [no_shadow(no_line(ball(0.25, vM, seg=12))) for _ in range(4)]
    sM = toon('#ffffff', flat=True, name='flake')
    P['flakes'] = [no_shadow(no_line(ball(0.16, sM, seg=8))) for _ in range(90)]
    # one block with its slanted top, for the close-up before the spiral starts
    demo = box(1.3, 0.8, 0.7, [bM])
    demo.rotation_euler = (0, 0, 0.32)
    P['demo'] = demo
    return P


# ================================================================ the episode
def build(T, duration):
    LOOP = T('loop')
    import backdrop as bd

    rig = CameraRig()
    key = rig.key
    HOOK = cam(0.6, 2.6, 16, 10)
    key(0, 0.01, HOOK)
    key(T('air', 'packed') - 0.3, 1.2, cam(-4.1, 1.6, 4.6, 6))
    key(T('air', 'best') - 0.5, 1.0, cam(0.0, 2.4, 13, 8))
    key(T('build') - 0.2, 1.0, cam(0.0, 2.6, 13, 12))
    key(T('spiral', 'slant') - 0.5, 0.8, cam(-2.6, 2.4, 7, 12))
    key(T('spiral', 'rising') - 0.4, 1.0, cam(0.0, 2.6, 13, 14))
    key(T('door') - 0.2, 1.2, cam(3.2, 2.2, 14, 8))
    key(T('tunnel') - 0.2, 1.2, cam(5.2, 0.6, 14, 7))
    key(T('sleep') - 0.2, 1.2, cam(-1.2, 2.2, 12, 7))
    key(T('payoff') - 0.2, 1.2, cam(0.8, 3.2, 18, 8))
    key(T('payoff', 'inside') - 0.3, 1.0, cam(0.0, 2.2, 12, 7))
    key(T('reframe') - 0.1, 1.2, HOOK)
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
        print('[ep007] far scenery not used:', repr(e))
    P = build_igloo()
    import figures
    saved = dict(figures.PAL)
    figures.PAL.update(robe=C['parka'], trim='#f3ead8', turban='#f3ead8', turban2='#e6dccb', trouser='#5a3b26')
    builder = figures.make_man()
    figures.PAL.update(robe=C['parka2'], trim='#f3ead8', turban='#f3ead8', turban2='#e6dccb', trouser='#4a3a2a')
    fam = [figures.make_man() for _ in range(2)]
    figures.PAL.update(saved)
    rr = random.Random(11)
    flake0 = []
    for _ in P['flakes']:
        x = rr.choice((-1, 1)) * (R + 1.5 + 14 * rr.random())
        flake0.append((x, 14 * rr.random(), CUT - 4 + 5 * rr.random(), rr.random()))

    def update(t):
        rig.apply(t)
        cpx = K.cam.location[0]
        live = 1 - ramp(t, LOOP, 0.3, ease.in_)
        if sky_['sun']:
            sky_['sun'].location[0] = cpx * 0.85 + 55
        for i, c in enumerate(sky_['clouds']):
            c.location[0] = cpx * 0.8 + c.get('x0', 0) + t * (0.4 + i * 0.15)

        # ---------- the blocks: standing, falling in, rising again in a spiral
        f0 = T('build', 'fall') - 0.15
        g0, g1 = T('spiral', 'lay') - 0.2, T('spiral', 'locks') - 0.1
        nb = P['nblocks']
        for o in P['blocks']:
            rest = Vector(o['rest'])
            k, idx = o['k'], o['order']
            if t < f0 or t >= LOOP + 0.3:
                o.location = rest
                scale(o, 1.0)
            elif t < T('spiral') - 0.1:
                u = t - f0
                d = Vector((-rest.x, 0, CUT - rest.z)) * 0.45 * clamp01(u / 0.7)
                y = max(0.25, rest.y - 4.9 * u * u * (0.7 + 0.08 * (idx % 5)))
                o.location = (rest.x + d.x, y, rest.z + d.z)
                k_ = 1 - ramp(t, T('spiral') - 0.5, 0.4)
                scale(o, k_ if k_ > 0.002 else 0)
            else:
                if idx == nb - 1:            # the last block drops in at "locks"
                    tk = T('spiral', 'locks') - 0.35
                    u = clamp01((t - tk) / 0.45)
                    o.location = (rest.x, rest.y + 2.5 * (1 - ease.in_(u)), rest.z)
                    scale(o, 1.0 if t > tk else 0)
                else:
                    tk = g0 + (g1 - 0.6 - g0) * idx / (nb - 1)
                    o.location = rest
                    s = pop(t, tk, 0.22)
                    scale(o, s if s > 0.002 else 0)
        # the section follows the rows
        built_row = NR
        if f0 <= t < LOOP + 0.3:
            if t < T('spiral') - 0.1:
                built_row = -1
            else:
                built_row = int(clamp01((t - g0) / (g1 - 0.6 - g0)) * NR) - 1
                if t > g1:
                    built_row = NR
        door_open = T('door', 'someone') - 0.3 < t < T('tunnel', 'dig')
        for o in P['rings']:
            on = o['k'] <= built_row
            if o['side'] == 1 and o['k'] <= 1 and door_open:
                on = False
            show(o, on)
        show(P['outline'], built_row >= NR - 1 and not door_open)
        show(P['door'], door_open)
        show(P['vent'], built_row >= NR - 1 and t > T('bench', 'hole') - 0.3 and t < LOOP + 0.3)
        # trapped air close-up
        bk = win(t, T('air', 'tiny') - 0.3, T('air', 'best') - 0.3, 0.4, 0.4)
        scale(P['bubbles'], 1.0 if bk > 0.05 else 0)

        # ---------- tunnel, bench, lamp
        tun = pop(t, T('tunnel', 'dig') - 0.1, 0.4) * live
        for o in (P['trench'], P['roof']):
            show(o, tun > 0.5)
        bench = pop(t, T('bench', 'bench') - 0.2, 0.3) * live
        scale(P['bench'], bench if bench > 0.002 else 0)
        lamp = pop(t, T('payoff', 'lamp') - 0.3, 0.3) * live
        scale(P['lamp'], lamp if lamp > 0.002 else 0)
        if lamp > 0.5:
            P['flame'].scale = (1, 0.8 + 0.3 * math.sin(t * 15), 1)
            show(P['flame'], True)
        else:
            show(P['flame'], False)

        # ---------- air colours
        warm_in = 0.0
        if t < T('door', 'warm') - 0.2:
            warm_in = 0.22 if (t < f0 and t > T('air', 'blankets') - 0.6) else 0.0
        elif t < T('tunnel', 'cold') - 0.3:
            warm_in = 0.3 * (1 - ramp(t, T('door', 'rushes') - 0.2, 1.0))
        else:
            warm_in = 0.3 * ramp(t, T('tunnel', 'stays') - 0.3, 1.0)
            if t > T('payoff'):
                warm_in = 0.3 + 0.1 * ramp(t, T('payoff', 'lamp'), 1.0)
        warm_in *= live
        cold_in = 0.3 * win(t, T('door', 'rushes') - 0.1, T('tunnel', 'stays') + 0.4, 0.8, 1.0)
        cold_tr = 0.45 * ramp(t, T('tunnel', 'cold') - 0.3, 1.0) * (tun > 0.5) * live
        set_alpha(P['warmM'], warm_in)
        show(P['warmAir'], warm_in > 0.004)
        set_alpha(P['coldM'], cold_in)
        show(P['coldAir'], cold_in > 0.004)
        set_alpha(P['trenchColdM'], cold_tr)
        show(P['trenchCold'], cold_tr > 0.004)
        # chevrons: cold sinking into the trench, warm rising to the vent
        c_on = T('tunnel', 'heavy') - 0.3 < t < T('t_tunnel') + 0.5
        for i, o in enumerate(P['coldDown']):
            ph = (t * 0.7 + i / 6) % 1
            o.location = (TX0 + 1.2 + 1.1 * i, 1.0 - ph * 2.4, CUT + 0.4)
            show(o, c_on)
        w_on = T('bench', 'warm') - 0.3 < t < T('t_bench') + 0.5
        for i, o in enumerate(P['warmUp']):
            ph = (t * 0.6 + i / 6) % 1
            o.location = (-1.6 + 0.65 * i, 0.8 + ph * (HD - 1.4), CUT + 0.4)
            show(o, w_on)
        for i, o in enumerate(P['ventPuffs']):
            ph = (t * 0.6 + i / 4) % 1
            on = T('bench', 'stale') - 0.3 < t < T('t_bench') + 0.5
            o.location = (0.3 * math.sin(i * 2 + ph * 4), HD + TH + 0.2 + ph * 3.0, CUT - 0.2)
            scale(o, (0.6 + 0.9 * ph) if on else 0)
        for i, o in enumerate(P['doorPuffs']):
            ph = (t * 0.8 + i / 6) % 1
            on = T('door', 'warm') - 0.2 < t < T('tunnel') - 0.1
            o.location = (R - 0.5 + ph * 5.0, 0.6 + 0.9 * (i % 3) * 0.5 + 0.6 * ph, CUT + 0.35)
            scale(o, (0.5 + 0.6 * ph) if on else 0)

        # ---------- snow falling (heavier in the blizzard)
        blizz = win(t, T('payoff', 'outside') - 0.4, T('payoff', 'inside') + 0.6, 0.4, 0.6)
        light = win(t, T('cold') - 0.3, T('air') + 0.5, 0.3, 0.6)
        snow_on = max(blizz, light)
        for i, o in enumerate(P['flakes']):
            x0, y0, z0, ph0 = flake0[i]
            sp = 2.0 + 6.0 * blizz
            yy = (y0 - t * sp) % 14.0
            o.location = (x0 + blizz * 3.0 * ((t * 0.7 + ph0) % 1) - 1.5 * blizz, yy, z0)
            show(o, snow_on > 0.1 and (i < 30 or blizz > 0.3))

        dk = pop_win(t, T('spiral', 'cut') - 0.1, T('spiral', 'lay') - 0.1, 0.25)
        P['demo'].location = (-2.9, 0.75 + 0.15 * math.sin(t * 3), CUT + 0.6)
        scale(P['demo'], dk if dk > 0.002 else 0)

        # ---------- people
        b = builder
        if t < f0 or t > LOOP:
            b.root.location = (-6.0, 0.0, CUT - 1.0)
            rot(b.root, 0, math.pi / 2, 0)
            scale(b.root, 1.0)
            b.pose('dig', t)
        elif t < T('door') - 0.2:
            b.root.location = (0.4 if t < T('spiral') - 0.1 else -1.2, 0.0, CUT - 1.2)
            rot(b.root, 0, 0.3 if t < T('spiral') else math.pi / 2 * math.sin(t * 0.8), 0)
            scale(b.root, 1.0)
            b.pose('idle' if t < T('spiral', 'lay') else 'dig', t)
        elif t < T('tunnel') - 0.2:
            u = clamp01((t - T('door', 'someone') + 0.3) / 2.0)
            b.root.location = (lerp(9.0, 2.4, u), 0.0, CUT - 0.9)
            rot(b.root, 0, -math.pi / 2, 0)
            scale(b.root, 1.0)
            b.pose('walk' if u < 1 else 'idle', t)
        elif t < T('sleep') - 0.2:
            b.root.location = (7.8, TY, CUT - 0.7)
            rot(b.root, 0, -math.pi / 2, 0)
            scale(b.root, 0.9)
            b.pose('dig' if t < T('tunnel', 'cold') else 'idle', t)
        else:
            b.root.location = (BX1 - 0.6, BY if bench > 0.5 else 0.0, CUT - 1.0)
            rot(b.root, 0, 0.2, 0)
            scale(b.root, 1.0 * live if live > 0.002 else 0)
            b.pose('cheer' if T('reframe', 'giant') - 0.2 < t < T('reframe', 'live') + 0.4 else 'idle', t)
        for j, m in enumerate(fam):
            if t < f0 or t > LOOP + 0.3:
                k = 1.0 if t < f0 else pop(t, LOOP + 0.3, 0.3)
                pos = (-1.8 + 1.2 * j, 0.0, CUT - 1.6 + 0.4 * j)
            elif t < T('sleep') - 0.2:
                k = 0.0
                pos = (0, 0, 0)
            else:
                k = pop(t, T('sleep') - 0.2 + 0.15 * j, 0.3) * live
                pos = (BX0 + 0.9 + 1.3 * j, BY if bench > 0.5 else 0.0, CUT - 1.3 + 0.2 * j)
            if k > 0.002:
                m.root.location = pos
                rot(m.root, 0, 0.3 - 0.2 * j, 0)
                scale(m.root, k * (1.0 if j == 0 else 0.72))
                m.pose('idle', t + j * 0.5)
            else:
                scale(m.root, 0)

    return update, rig
