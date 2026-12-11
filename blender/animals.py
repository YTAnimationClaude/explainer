# animals.py — the animal cast for episode 002: the beaver, and a four-legged visitor that is a wolf or a bear.
#
#   b = Beaver();  b.root (origin on the ground under the body, faces +x, ~2.4 long, ~1.3 tall)
#   b.pose(mode, t, k=1)  mode in 'idle' | 'sit' | 'walk' | 'swim' | 'pat' | 'chew' | 'dizzy' | 'alarm' | 'happy'
#   v = Visitor('wolf') / Visitor('bear');  v.root (origin on the ground under the body, faces +x)
#   v.pose(mode, t, k=1)  mode in 'idle' | 'walk' | 'sniff' | 'swipe' | 'shake' | 'stand'
#
# Every leg is jointed (hip -> knee -> paw), so walks bend at the knee and paws stay flat; heads sit on a neck,
# faces carry brows, cheeks and a mouth. Like the goat in figures.py, pose() only rewrites a few matrices,
# so nothing is created per frame. Everything is in the animal's own Y-up space.
import math

from mathutils import Matrix, Vector

import kit
from kit import toon, group, ball, cyl, box, at, tube
from figures import _limb

PI = math.pi
TAU = 2 * PI

PAL = dict(
    fur='#a3683b', fur2='#87532d', belly='#c99566', muzzle='#e2b98a', nose='#3a2418', tooth='#f7b23c', tail='#5d4639',
    tailLine='#3f2d22', foot='#4e3326', finger='#3e281d', whisker='#3a2418',
    wolf='#8f99a7', wolf2='#e4e7eb', wolfDark='#67717e', earIn='#f0b3a8',
    bear='#8b5634', bear2='#d2a273', bearDark='#5f3a23', claw='#f4e7cf',
    eyeW='#ffffff', iris='#8fa9bf', pupil='#2a211c', mouth='#7e2a27', tongue='#ef8a86', brow='#3a2418',
)

RZ = lambda a: Matrix.Rotation(a, 4, 'Z')   # pitch in the side view (+ = front up for a +x facing animal)
RY = lambda a: Matrix.Rotation(a, 4, 'Y')
RX = lambda a: Matrix.Rotation(a, 4, 'X')
TR = lambda *v: Matrix.Translation(Vector(v))
S4 = lambda s: Matrix.Scale(s, 4)


def eye(r, side, iris=PAL['iris']):
    """A googly eye looking sideways (toward +z for side=1): white ball, iris, pupil, highlight."""
    sg = side
    e = [at(ball(r, toon(PAL['eyeW']), sz=0.6, seg=18), 0, 0, 0),
         at(ball(r * 0.66, toon(iris, flat=True), sz=0.3, seg=14, line=False, shadow=False), r * 0.14, -r * 0.06, sg * r * 0.45),
         at(ball(r * 0.42, toon(PAL['pupil'], flat=True), sz=0.3, seg=20, line=False, shadow=False), r * 0.2, -r * 0.08, sg * r * 0.58),
         at(ball(r * 0.15, toon('#ffffff', flat=True), sz=0.3, seg=10, line=False, shadow=False), r * 0.05, r * 0.15, sg * r * 0.7)]
    return group(*e, name='eye')


def brow(r, side, w=1.0):
    """A small dark eyebrow stroke above an eye (its own little tube)."""
    sg = side
    pts = [(-r * 0.55 * w, r * 0.95, sg * r * 0.30), (0.0, r * 1.12, sg * r * 0.42), (r * 0.55 * w, r * 1.02, sg * r * 0.36)]
    return tube(pts, r * 0.11, toon(PAL['brow'], flat=True), steps=10, seg=8, shadow=False)


class Leg:
    """hip (pivot) -> thigh -> knee (pivot) -> shin -> paw. Rest angles make the paw land at the ground."""

    def __init__(self, name, hip, L1, L2, r1, r2, mat, paw, paw_r, paw_sx=1.4, toes=0, toe_mat=None, claws=0, claw_mat=None, thigh_r=None):
        self.hip = Vector(hip)
        self.L1, self.L2, self.paw_r = L1, L2, paw_r
        tr = thigh_r or r1 * 1.25
        th = _limb(name + '_thigh', [(0, 0.05, 0), (0, -L1 * 0.5, 0), (0, -L1, 0)], [tr, r1 * 1.08, r1], mat, n=7, seg=14)
        knee = at(ball(r1 * 0.98, mat, seg=14), 0, -L1, 0)
        sh = _limb(name + '_shin', [(0, 0, 0), (0, -L2 * 0.55, 0), (0, -L2, 0)], [r1 * 0.95, r2 * 1.05, r2], mat, n=7, seg=14)
        pw = [at(ball(paw_r, paw, sx=paw_sx, sy=0.55, sz=1.0, seg=16), paw_r * 0.45, -L2 - paw_r * 0.12, 0)]
        for i in range(toes):
            z = (i / (toes - 1) - 0.5) * paw_r * 1.2 if toes > 1 else 0
            pw.append(at(ball(paw_r * 0.34, toe_mat or paw, sx=1.1, sy=0.8, sz=1.0, seg=10), paw_r * (0.45 + paw_sx * 0.82), -L2 - paw_r * 0.2, z))
        for i in range(claws):
            z = (i / (claws - 1) - 0.5) * paw_r * 1.1 if claws > 1 else 0
            c = at(cyl(0.0, paw_r * 0.16, paw_r * 0.5, claw_mat, seg=8), paw_r * (0.45 + paw_sx * 0.95), -L2 - paw_r * 0.25, z)
            c.rotation_euler = (0, 0, -1.9)
            pw.append(c)
        self.lower = group(sh, *pw, name=name + '_lower')
        self.upper = group(th, knee, self.lower, name=name + '_upper')
        self.root = self.upper

    def set(self, a_hip, a_knee, lift=0.0):
        self.upper.matrix_basis = TR(*(self.hip + Vector((0, lift, 0)))) @ RZ(a_hip)
        self.lower.matrix_basis = TR(0, -self.L1, 0) @ RZ(a_knee)

    def foot_y(self, a_hip, a_knee):
        """Height of the sole below the hip for these angles (for rest-height calibration)."""
        return -self.L1 * math.cos(a_hip) - self.L2 * math.cos(a_hip + a_knee)

    def sole(self, a_hip, a_knee):
        return self.hip.y + self.foot_y(a_hip, a_knee) - self.paw_r * 0.67


# ------------------------------------------------------------------ the beaver
class Beaver:
    def __init__(self):
        P = PAL
        fur, fur2, bel, muz = toon(P['fur']), toon(P['fur2']), toon(P['belly']), toon(P['muzzle'])
        # body: a round pear, heavier at the back (beavers are bottom-heavy), a pale belly patch
        trunk = _limb('bv_trunk', [(-0.70, 0.56, 0), (-0.42, 0.62, 0), (-0.05, 0.64, 0), (0.28, 0.66, 0), (0.50, 0.74, 0)],
                      [0.30, 0.53, 0.56, 0.47, 0.33], fur, n=16, seg=26, flat=0.92)
        belly = at(ball(0.36, bel, sx=1.35, sy=0.72, sz=0.86, seg=20), 0.02, 0.40, 0.0)
        chest = at(ball(0.27, bel, sx=0.9, sy=1.05, sz=0.8, seg=18), 0.42, 0.58, 0.0)
        self.trunk = kit.join(trunk, belly, chest, name='bv_body')
        # head (origin = skull centre, nose toward +x)
        kids = [at(ball(0.37, fur, sx=1.06, sy=0.96, sz=0.98, seg=24), 0, 0, 0)]
        for sg in (1, -1):
            kids.append(at(ball(0.19, muz, sx=1.0, sy=0.86, sz=0.9, seg=16), 0.26, -0.11, sg * 0.13))      # cheeks
        kids.append(at(ball(0.12, muz, sx=1.2, sy=0.8, sz=1.0, seg=14), 0.40, -0.04, 0))                  # snout tip
        kids.append(at(ball(0.085, toon(P['nose']), sx=1.2, sy=0.78, sz=1.25, seg=14), 0.49, 0.03, 0))
        kids.append(at(ball(0.02, toon('#ffffff', flat=True), seg=8, line=False, shadow=False), 0.52, 0.07, 0.06))
        tooth = toon(P['tooth'])
        for z in (-0.05, 0.05):
            kids.append(at(box(0.075, 0.2, 0.088, tooth), 0.34, -0.30, z))
        wm = toon(P['whisker'], flat=True)
        for sg in (1, -1):
            e = eye(0.12, sg)
            e.location = (0.12, 0.12, sg * 0.25)
            e.rotation_euler = (0, -sg * 0.35, 0)
            kids.append(e)
            b = brow(0.12, sg, 0.9)
            b.location = (0.12, 0.10, sg * 0.10)
            kids.append(b)
            kids.append(at(ball(0.11, fur2, sx=0.9, sy=1.0, sz=0.5, seg=12), -0.16, 0.29, sg * 0.22))          # ears
            kids.append(at(ball(0.06, toon(P['belly']), sx=0.9, sy=1.0, sz=0.45, seg=10), -0.14, 0.29, sg * 0.25))
            for j, dy in enumerate((0.03, -0.03)):
                kids.append(kit.no_line(tube([(0.40, -0.06 + dy, sg * 0.2), (0.52, -0.05 + dy * 1.8, sg * 0.34), (0.64, -0.05 + dy * 2.8, sg * 0.44)],
                                             0.0075, wm, steps=6, seg=6, shadow=False)))
        self.head = group(*kids, name='bv_head')
        self.head_home = Vector((0.84, 0.98, 0))
        # neck lump so the head grows out of the body instead of sitting on it
        self.neck = at(ball(0.30, fur, sx=1.0, sy=0.9, sz=0.92, seg=18), 0.62, 0.84, 0)
        # legs: short front arms with little hands, big hind legs with webbed feet
        foot = toon(P['foot'])
        self.arms = [Leg('bv_arm', (0.40, 0.48, sg * 0.25), 0.18, 0.18, 0.085, 0.07, fur2, foot, 0.085, paw_sx=1.2, toes=3, toe_mat=toon(P['finger']))
                     for sg in (1, -1)]
        self.hind = [Leg('bv_hind', (-0.38, 0.44, sg * 0.31), 0.2, 0.18, 0.13, 0.095, fur2, foot, 0.15, paw_sx=1.7, toes=4, toe_mat=foot,
                         thigh_r=0.22) for sg in (1, -1)]
        # tail: the flat scaly paddle, top tilted toward the camera, with its criss-cross pattern
        tm, tl = toon(P['tail']), toon(P['tailLine'])
        parts = [at(ball(0.52, tm, sx=1.0, sy=0.12, sz=0.6, seg=26), -0.52, 0, 0)]
        for i in range(-1, 2):
            for sgn in (1, -1):
                b = kit.no_line(at(box(0.62 - abs(i) * 0.16, 0.03, 0.03, tl), -0.52 + i * 0.03 * sgn, 0.052, i * 0.15))
                b.rotation_euler = (0, sgn * 0.6, 0)
                parts.append(b)
        self.tail = group(*parts, name='bv_tail')
        self.tail_home = Vector((-0.66, 0.42, 0))
        sA, sH = self.arms[0].sole(0.15, -0.35), self.hind[0].sole(0.55, -0.95)
        for l in self.arms:
            l.hip.y += sH - sA
        self.base = -sH
        self.body = group(self.trunk, self.neck, self.head, self.tail, *[l.root for l in self.arms + self.hind], name='bv_bodyg')
        self.root = group(self.body, name='beaver')
        self.pose('idle', 0.0)

    def pose(self, mode='idle', t=0.0, k=1.0):
        t = float(t)
        br = math.sin(t * TAU / 2.2)
        body_m = Matrix.Identity(4)
        hp, ht, hy = 0.04 * math.sin(t * TAU / 3.1), 0.0, 0.0
        tail_p, tail_y = 0.12 + 0.05 * math.sin(t * TAU / 2.7), 0.0
        arms = [(0.15, -0.35), (0.15, -0.35)]           # (hip, knee) angles; + swings forward
        hind = [(0.55, -0.95), (0.55, -0.95)]
        squash = 1 + 0.015 * br
        if mode == 'walk':
            ph = t * TAU / 0.62
            s1, s2 = math.sin(ph), math.sin(ph + PI)
            body_m = TR(0, abs(math.sin(ph)) * 0.05, 0) @ RZ(0.03 * math.sin(ph))
            arms = [(0.15 + 0.45 * s1, -0.35 - 0.5 * max(0.0, -math.cos(ph))), (0.15 + 0.45 * s2, -0.35 - 0.5 * max(0.0, math.cos(ph)))]
            hind = [(0.55 + 0.45 * s2, -0.95 - 0.4 * max(0.0, math.cos(ph))), (0.55 + 0.45 * s1, -0.95 - 0.4 * max(0.0, -math.cos(ph)))]
            tail_p = 0.2 + 0.06 * math.sin(ph * 2)
            hp = -0.05 + 0.04 * math.sin(ph * 2)
        elif mode == 'swim':
            ph = t * TAU / 0.9
            body_m = TR(0, 0.04 * math.sin(ph), 0) @ RZ(0.04 * math.sin(ph + 1))
            arms = [(-1.1, -0.3), (-1.1, -0.3)]                     # arms tucked back against the chest
            hind = [(-0.6 + 0.8 * math.sin(ph), -0.4 - 0.4 * max(0.0, math.cos(ph))), (-0.6 + 0.8 * math.sin(ph + PI), -0.4 - 0.4 * max(0.0, -math.cos(ph)))]
            tail_p = -0.05 + 0.28 * math.sin(ph - 0.8)
            hp = 0.14
        elif mode in ('sit', 'pat', 'happy', 'chew'):
            up = 0.62 * k                                          # up on the haunches, tail flat behind as a prop
            body_m = TR(-0.42, 0.30, 0) @ RZ(up) @ TR(0.42, -0.30, 0)
            hind = [(0.95, -1.55), (0.95, -1.55)]
            tail_p = -up + 0.05
            hp = -up * 0.8 + 0.04 * math.sin(t * TAU / 3.1)
            arms = [(0.9 - up, -1.3), (0.9 - up, -1.3)]             # hands folded in front of the chest
            if mode == 'pat':
                ph = t * TAU / 0.5
                arms = [(1.5 - up + 0.55 * max(0.0, math.sin(ph)), -0.25), (1.5 - up + 0.55 * max(0.0, math.sin(ph + PI)), -0.25)]
                hp = -up * 0.7 - 0.12 * max(0.0, math.sin(ph))
            elif mode == 'happy':
                ph = t * TAU / 0.45
                body_m = TR(0, 0.08 * abs(math.sin(ph)), 0) @ body_m
                arms = [(2.2 - up, -0.2), (2.2 - up, -0.2)]
                hp = -up * 0.6 + 0.15
            elif mode == 'chew':
                ph = t * TAU / 0.26
                arms = [(1.25 - up, -1.5), (1.25 - up, -1.5)]
                hp = -up * 0.8 - 0.12 + 0.06 * math.sin(ph)
                hy = 0.015 * math.sin(ph)
        elif mode == 'dizzy':
            hp = -0.38 * k
            ht = 0.22 * k * math.sin(t * TAU / 1.6)
            body_m = RX(0.06 * k * math.sin(t * TAU / 1.6))
            squash = 1 - 0.06 * k
            arms = [(0.4, -0.2), (0.4, -0.2)]
            tail_p = 0.0
        elif mode == 'alarm':
            ph = (t % 0.35) / 0.35
            body_m = TR(0, 0.07 * k * math.sin(ph * PI), 0)
            hp = 0.28 * k
            tail_p = 0.75 * k
            arms = [(0.5, -0.9), (0.5, -0.9)]
        self.body.matrix_basis = TR(0, self.base, 0) @ body_m
        self.trunk.matrix_basis = TR(0, 0.62, 0) @ Matrix.Diagonal((1.0, squash, 1 + 0.01 * br, 1)) @ TR(0, -0.62, 0)
        self.head.matrix_basis = TR(*(self.head_home + Vector((0, hy + 0.008 * br, 0)))) @ RY(ht) @ RZ(hp) @ S4(1.1)
        for l, (a, b) in zip(self.arms, arms):
            l.set(a, b)
        for l, (a, b) in zip(self.hind, hind):
            l.set(a, b)
        self.tail.matrix_basis = TR(*self.tail_home) @ RY(tail_y) @ RZ(-tail_p) @ RX(0.45)
        return self


# ------------------------------------------------------------------ wolf and bear
SPECS = dict(
    wolf=dict(body='wolf', light='wolf2', dark='wolfDark', L=1.9, hb=1.42, r=0.46, chest=0.56, head=0.44, snout=0.5, neck=0.34,
              L1=0.5, L2=0.52, legr=0.14, paw=0.15, ears='point', tail='bushy', hump=0.0),
    bear=dict(body='bear', light='bear2', dark='bearDark', L=2.3, hb=1.5, r=0.78, chest=0.86, head=0.74, snout=0.42, neck=0.56,
              L1=0.52, L2=0.5, legr=0.24, paw=0.27, ears='round', tail='stub', hump=0.45),
)


class Visitor:
    """A toy four-legged predator with jointed legs: 'wolf' or 'bear'."""

    def __init__(self, kind='wolf'):
        S = self.S = SPECS[kind]
        P = PAL
        self.kind = kind
        body, light, dark = toon(P[S['body']]), toon(P[S['light']]), toon(P[S['dark']])
        L, hb, r = S['L'], S['hb'], S['r']
        # body: chest, waist, haunch, one silhouette; a pale underside; a bear gets its shoulder hump
        trunk = _limb(kind + '_trunk', [(-L / 2 - 0.1, hb + 0.02, 0), (-L / 4, hb + 0.0, 0), (L / 8, hb + 0.02, 0), (L / 2.4, hb + 0.08, 0)],
                      [r * 0.92, r * 0.86, r, S['chest']], body, n=16, seg=26, flat=0.82)
        parts = [trunk, at(ball(S['chest'] * 0.9, light, sx=0.95, sy=0.9, sz=0.74, seg=20), L / 2.4 + 0.12, hb - S['chest'] * 0.3, 0),
                 at(ball(r * 0.78, light, sx=1.7, sy=0.5, sz=0.82, seg=18), -0.05, hb - r * 0.62, 0)]
        if S['hump']:
            parts.append(at(ball(S['hump'], body, sx=1.4, sy=0.9, sz=0.9, seg=18), L / 4.5, hb + r * 0.72, 0))
        self.trunk = kit.join(*parts, name=kind + '_body')
        # neck from the chest up to the head
        hr = S['head']
        self.neck = _limb(kind + '_neck', [(L / 2.4, hb + 0.1, 0), (L / 2.4 + 0.25, hb + 0.4, 0), (L / 2.4 + 0.42, hb + 0.62, 0)],
                          [S['chest'] * 0.78, S['neck'], S['neck'] * 0.92], body, n=8, seg=18, flat=0.85)
        # head: skull, muzzle, lower jaw (so the mouth can open), nose, cheeks, brows, ears
        kids = [at(ball(hr, body, sx=1.04, sy=0.94, sz=0.92, seg=24), 0, 0, 0)]
        sn = S['snout']
        kids.append(_limb(kind + '_snout', [(hr * 0.35, -hr * 0.12, 0), (hr * 0.35 + sn * 0.6, -hr * 0.24, 0), (hr * 0.35 + sn, -hr * 0.3, 0)],
                          [hr * 0.55, hr * 0.42, hr * 0.3], light, n=8, seg=18))
        kids.append(at(ball(hr * 0.19, toon(P['nose']), sx=1.1, sy=0.85, sz=1.2, seg=14), hr * 0.35 + sn + hr * 0.1, -hr * 0.2, 0))
        kids.append(at(ball(hr * 0.05, toon('#ffffff', flat=True), seg=8, line=False, shadow=False), hr * 0.35 + sn + hr * 0.2, -hr * 0.12, hr * 0.08))
        jaw = _limb(kind + '_jaw', [(0, 0, 0), (sn * 0.55, -0.03, 0), (sn * 0.85, -0.04, 0)], [hr * 0.36, hr * 0.3, hr * 0.2], light, n=7, seg=14)
        tongue = at(ball(hr * 0.16, toon(P['tongue']), sx=1.6, sy=0.4, sz=0.9, seg=12), sn * 0.5, hr * 0.08, 0)
        self.jaw = group(jaw, tongue, name=kind + '_jawg')
        self.jaw_home = Vector((hr * 0.3, -hr * 0.42, 0))
        kids.append(self.jaw)
        for sg in (1, -1):
            kids.append(at(ball(hr * 0.42, light, sx=0.9, sy=0.8, sz=0.6, seg=14), hr * 0.1, -hr * 0.35, sg * hr * 0.55))   # cheek ruff
            e = eye(hr * 0.3, sg)
            e.location = (hr * 0.42, hr * 0.22, sg * hr * 0.6)
            e.rotation_euler = (0, -sg * 0.45, 0)
            kids.append(e)
            b = brow(hr * 0.3, sg, 1.0)
            b.location = (hr * 0.42, hr * 0.2, sg * hr * 0.42)
            kids.append(b)
            if S['ears'] == 'point':
                ear = group(at(cyl(0.0, hr * 0.36, hr * 0.8, dark, seg=14), 0, hr * 0.4, 0),
                            at(cyl(0.0, hr * 0.2, hr * 0.5, toon(P['earIn']), seg=10), hr * 0.08, hr * 0.33, 0), name='ear')
                ear.location = (-hr * 0.22, hr * 0.62, sg * hr * 0.48)
                ear.rotation_euler = (sg * -0.3, 0, 0.2)
            else:
                ear = group(at(ball(hr * 0.3, dark, sx=1.0, sy=1.0, sz=0.55, seg=16), 0, 0, 0),
                            at(ball(hr * 0.17, light, sx=1.0, sy=1.0, sz=0.4, seg=12), hr * 0.07, -hr * 0.02, sg * hr * 0.06), name='ear')
                ear.location = (-hr * 0.18, hr * 0.82, sg * hr * 0.62)
            kids.append(ear)
        self.head = group(*kids, name=kind + '_head')
        self.head_home = Vector((L / 2.4 + 0.5 + hr * 0.45, hb + 0.62 + hr * 0.35, 0))
        # legs: front legs straight-ish, hind legs with the backward hock
        claws = 3 if kind == 'bear' else 0
        cm = toon(P['claw'])
        fx, hx = L / 2.6, -L / 2.4
        z = r * 0.55
        self.front = [Leg(kind + '_fl', (fx, hb - r * 0.25, sg * z), S['L1'], S['L2'], S['legr'], S['legr'] * 0.85, body, dark, S['paw'],
                          claws=claws, claw_mat=cm, thigh_r=S['legr'] * 1.6) for sg in (1, -1)]
        self.hind = [Leg(kind + '_hl', (hx, hb - r * 0.2, sg * z), S['L1'] * 1.05, S['L2'], S['legr'] * 1.1, S['legr'] * 0.85, body, dark, S['paw'],
                         claws=claws, claw_mat=cm, thigh_r=S['legr'] * 2.1) for sg in (1, -1)]
        # tail
        if S['tail'] == 'bushy':
            tl = _limb(kind + '_tail', [(0, 0, 0), (-0.3, -0.05, 0), (-0.65, -0.3, 0), (-0.85, -0.62, 0)], [0.12, 0.22, 0.22, 0.1], body, n=12, seg=16)
            tip = at(ball(0.15, light, sx=1.0, sy=1.2, sz=1.0, seg=14), -0.84, -0.6, 0)
            self.tail = group(tl, tip, name=kind + '_tail')
        else:
            self.tail = group(at(ball(0.2, body, seg=14), -0.04, 0, 0), name=kind + '_tail')
        self.tail_home = Vector((-L / 2 - 0.15, hb + 0.18, 0))
        legs = [l.root for l in self.front + self.hind]
        self.body = group(self.trunk, self.neck, self.head, self.tail, *legs, name=kind + '_bodyg')
        self.root = group(self.body, name=kind)
        # rest angles: front leg straight down, hind leg with a hock bend; heights chosen so paws touch y = 0
        self.rest_f = (0.0, 0.0)
        self.rest_h = (0.45, -0.75)
        sF, sH = self.front[0].sole(*self.rest_f), self.hind[0].sole(*self.rest_h)
        for l in self.hind:
            l.hip.y += sF - sH
        self.base = -sF
        self.pose('idle', 0.0)

    def pose(self, mode='idle', t=0.0, k=1.0):
        t = float(t)
        br = math.sin(t * TAU / 2.4)
        body_m = Matrix.Identity(4)
        hp, ht, hy = 0.04 * math.sin(t * TAU / 3.3), 0.0, 0.0
        tail = 0.15 * math.sin(t * TAU / 1.1)
        tail_up = 0.2
        jaw = 0.05
        (fa, fk), (ha, hk) = self.rest_f, self.rest_h
        front = [(fa, fk), (fa, fk)]
        hind = [(ha, hk), (ha, hk)]
        if mode == 'walk':
            ph = t * TAU / 0.8
            s1, s2 = math.sin(ph), math.sin(ph + PI)
            c1, c2 = math.cos(ph), math.cos(ph + PI)
            body_m = TR(0, abs(math.sin(ph)) * 0.04, 0)
            front = [(fa + 0.42 * s1, fk + 0.7 * max(0.0, c1)), (fa + 0.42 * s2, fk + 0.7 * max(0.0, c2))]
            hind = [(ha + 0.42 * s2, hk - 0.5 * max(0.0, c2)), (ha + 0.42 * s1, hk - 0.5 * max(0.0, c1))]
            hp = -0.06 + 0.05 * math.sin(ph * 2)
            tail = 0.25 * math.sin(ph)
        elif mode == 'sniff':
            ph = t * TAU / 0.45
            hp = -0.45 * k + 0.06 * math.sin(ph)
            hy = -0.5 * k
            front = [(fa - 0.25 * k, fk + 0.45 * k)] * 2
            tail = 0.4 * math.sin(t * TAU / 0.6)
            tail_up = 0.45
        elif mode in ('swipe', 'stand'):
            # rear up on the hind legs; for 'swipe' one front paw rakes down again and again
            up = 0.95 * k
            hx = self.hind[0].hip
            body_m = TR(hx.x, hx.y, 0) @ RZ(up) @ TR(-hx.x, -hx.y, 0)
            hind = [(ha - up * 0.6, hk + up * 0.4)] * 2
            front = [(fa - up + 1.6 * k, fk - 0.9 * k), (fa - up + 1.2 * k, fk - 0.7 * k)]
            hp = -up * 0.7
            jaw = 0.6 * k
            if mode == 'swipe':
                ph = (t % 0.6) / 0.6
                rake = math.sin(ph * PI) ** 2
                front[0] = (fa - up + 2.2 * k - 1.9 * rake * k, fk - 0.5 * k)
                hp = -up * 0.7 - 0.2 * rake
        elif mode == 'shake':
            ht = 0.4 * math.sin(t * TAU / 0.32) * k
            hp = -0.12 * k
            tail = -0.3 * k
            tail_up = -0.2
            jaw = 0.0
        self.body.matrix_basis = TR(0, self.base, 0) @ body_m
        hb = self.S['hb']
        self.trunk.matrix_basis = TR(0, hb, 0) @ Matrix.Diagonal((1.0, 1 + 0.015 * br, 1 + 0.01 * br, 1)) @ TR(0, -hb, 0)
        self.head.matrix_basis = TR(*(self.head_home + Vector((0, hy + 0.01 * br, 0)))) @ RY(ht) @ RZ(hp)
        self.jaw.matrix_basis = TR(*self.jaw_home) @ RZ(-jaw)
        for l, (a, b) in zip(self.front, front):
            l.set(a, b)
        for l, (a, b) in zip(self.hind, hind):
            l.set(a, b)
        self.tail.matrix_basis = TR(*self.tail_home) @ RX(tail) @ RZ(tail_up)
        return self
