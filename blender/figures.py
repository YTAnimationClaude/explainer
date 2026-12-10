# figures.py — the characters: the ice-house worker (with his shovel) and the goat.
#
#   man = make_man();  man.root (group, origin on the ground between the feet, faces +z, ~2.45 tall)
#   man.pose(mode, t)  mode in 'idle' | 'dig' | 'stir' | 'walk' | 'cheer'      (stateless, t in seconds)
#       man.ground_y / man.mud_y: root-space heights where the shovel is cut off in 'dig' / 'stir' (None = no cut)
#       man.info: after a pose, the blade tip, hand positions and arm stretch in root space
#   goat = make_goat(); goat.root (origin on the ground under the body, faces -x, ~2.25 tall, ~2.65 long)
#   goat.pose(t, hop)  hop 0..1 = how excited it is (bounce + bleat on a 0.46 s cycle)
#
# How the man is built: the torso, sleeves, trouser legs and belt are "lofts" (rings of vertices along a
# centre line). pose() only rewrites vertex positions of those few meshes and moves rigid parts (head, hands,
# feet, shovel), so nothing is created or leaked per frame. Everything is in the man's own Y-up space.
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
from kit import K, toon, group, ball, cyl, at

try:
    from base import C as _BASE
except Exception:  # figures can be used without the episode palette
    _BASE = {}

PI = math.pi
TAU = 2 * PI


def _pal(key, default):
    return _BASE.get(key, default)


PAL = dict(
    robe=_pal('robe', '#5b8fd6'), trim='#f6e7bd', skin=_pal('skin', '#f0c49a'), nose='#eab089',
    turban=_pal('turban', '#fdf8ec'), turban2='#fbf5e6', belt=_pal('belt', '#5a3b26'), dark=_pal('dark', '#4a3122'),
    trouser='#6d4a35', shoe='#3d2a1f', blush=_pal('blush', '#f2998a'), hair='#3f2a1e', mouth='#8d2f2a',
    handle='#d9a566', blade='#aab3bd', dirt='#99603b',
    goat=_pal('goat', '#f7efe2'), goat2='#ecdfca', horn=_pal('horn', '#8c6f4c'), hoof='#4a3a30', pink='#f1a9a0',
)


# ------------------------------------------------------------------ small maths
def _clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def _smooth(x):
    x = _clamp(x)
    return x * x * (3 - 2 * x)


def _lerp(a, b, k):
    return a + (b - a) * k


def _rot(yaw=0.0, pitch=0.0, roll=0.0):
    """yaw: turn about y (+ = toward +x). pitch: lean about x (+ = forward, toward +z). roll: about z (+ = +x side up)."""
    return Matrix.Rotation(yaw, 3, 'Y') @ Matrix.Rotation(pitch, 3, 'X') @ Matrix.Rotation(roll, 3, 'Z')


def _m4(R, p):
    m = R.to_4x4()
    m.translation = p
    return m


def _ik(a, c, l1, l2, pole):
    """Middle joint of a two-bone chain from a to c, bending toward `pole`."""
    d = c - a
    L = _clamp(d.length, 1e-4, (l1 + l2) * 0.999)
    dn = d.normalized()
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = math.sqrt(max(l1 * l1 - x * x, 0.0))
    p = pole - dn * pole.dot(dn)
    if p.length < 1e-5:
        p = Vector((0, 0, 1)) - dn * dn.z
    p.normalize()
    return a + dn * x + p * h


# ------------------------------------------------------------------ meshes
def _link(name, me, mats, line=True, smooth=True):
    o = bpy.data.objects.new(name, me)
    (K.main if line else K.noline).objects.link(o)
    o.parent = K.root
    for m in mats:
        me.materials.append(m if isinstance(m, bpy.types.Material) else toon(m))
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return o


class Loft:
    """A skin of `nrings` rings x `seg` verts with round-ish closed ends. Topology is fixed; set() moves the verts.
    Each ring is (centre, U, V): vertex k = centre + U cos(a_k) + V sin(a_k), with U x V pointing along the loft."""

    def __init__(self, name, nrings, seg, mats, band_mat=None, line=True):
        self.n, self.seg = nrings, seg
        bm = bmesh.new()
        rings = [[bm.verts.new((0.01 * math.cos(TAU * k / seg), 0.01 * i, 0.01 * math.sin(TAU * k / seg))) for k in range(seg)] for i in range(nrings)]
        c0 = bm.verts.new((0, -0.01, 0))
        c1 = bm.verts.new((0, 0.01 * nrings, 0))
        for i in range(nrings - 1):
            a, b = rings[i], rings[i + 1]
            for k in range(seg):
                j = (k + 1) % seg
                f = bm.faces.new((a[k], a[j], b[j], b[k]))
                f.material_index = band_mat[i] if band_mat else 0
        for k in range(seg):
            j = (k + 1) % seg
            f = bm.faces.new((c0, rings[0][j], rings[0][k]))
            f.material_index = band_mat[0] if band_mat else 0
            f = bm.faces.new((c1, rings[-1][k], rings[-1][j]))
            f.material_index = band_mat[-1] if band_mat else 0
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        self.me = me
        self.obj = _link(name, me, mats, line=line)
        self.cs = [(math.cos(TAU * k / seg), math.sin(TAU * k / seg)) for k in range(seg)]
        self.co = [0.0] * ((nrings * seg + 2) * 3)

    def set(self, rings, cap0=None, cap1=None):
        co, cs = self.co, self.cs
        i = 0
        for c, U, V in rings:
            cx, cy, cz = c
            ux, uy, uz = U
            vx, vy, vz = V
            for a, b in cs:
                co[i] = cx + ux * a + vx * b
                co[i + 1] = cy + uy * a + vy * b
                co[i + 2] = cz + uz * a + vz * b
                i += 3
        co[i:i + 3] = cap0 if cap0 is not None else rings[0][0]
        co[i + 3:i + 6] = cap1 if cap1 is not None else rings[-1][0]
        self.me.vertices.foreach_set('co', co)
        self.me.update()


def _path_rings(pts, radii, ref, round0=True, round1=False):
    """Rings along a centre line. Adds 3 dome rings at a rounded end. Returns (rings, cap0, cap1)."""
    n = len(pts)
    rings = []
    prev = None
    frames = []
    for i in range(n):
        t = pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]
        if t.length < 1e-6:
            t = Vector((0, 1, 0))
        t.normalize()
        nrm = (prev if prev is not None else ref)
        nrm = nrm - t * nrm.dot(t)
        if nrm.length < 1e-4:
            nrm = Vector((1, 0, 0)) - t * t.x
        nrm.normalize()
        prev = nrm
        frames.append((t, nrm, t.cross(nrm)))
    cap0 = cap1 = None
    if round0:
        t, nrm, bn = frames[0]
        r = radii[0]
        for a in (1.25, 0.85, 0.42):
            rings.append((pts[0] - t * (r * math.sin(a)), nrm * (r * math.cos(a)), bn * (r * math.cos(a))))
        cap0 = pts[0] - t * r
    for i in range(n):
        t, nrm, bn = frames[i]
        rings.append((pts[i], nrm * radii[i], bn * radii[i]))
    if round1:
        t, nrm, bn = frames[-1]
        r = radii[-1]
        for a in (0.42, 0.85, 1.25):
            rings.append((pts[-1] + t * (r * math.sin(a)), nrm * (r * math.cos(a)), bn * (r * math.cos(a))))
        cap1 = pts[-1] + t * r
    return rings, cap0, cap1


def _bent(a, b, c, fillet):
    """9 points from a to c through a rounded corner at b."""
    ab, cb = a - b, c - b
    f = min(fillet, ab.length * 0.6, cb.length * 0.6)
    A = b + ab.normalized() * f
    B = b + cb.normalized() * f
    q = lambda k: A * (1 - k) ** 2 + b * (2 * k * (1 - k)) + B * (k * k)
    return [a, a.lerp(A, 0.5), A, q(0.25), q(0.5), q(0.75), B, B.lerp(c, 0.5), c]


def _torus(R, r, mat, sy=1.0, seg=40, ring=14, name='torus'):
    bm = bmesh.new()
    rows = []
    for i in range(seg):
        a = TAU * i / seg
        row = []
        for j in range(ring):
            b = TAU * j / ring
            rr = R + r * math.cos(b)
            row.append(bm.verts.new((rr * math.cos(a), r * sy * math.sin(b), -rr * math.sin(a))))
        rows.append(row)
    for i in range(seg):
        a, b = rows[i], rows[(i + 1) % seg]
        for j in range(ring):
            k = (j + 1) % ring
            bm.faces.new((a[j], a[k], b[k], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return _link(name, me, [mat])


def _shape(o, fn):
    """Move every vertex of a static mesh: fn(Vector) -> Vector."""
    for v in o.data.vertices:
        v.co = fn(v.co.copy())
    o.data.update()
    return o


def _set(o, R, p):
    o.matrix_basis = _m4(R, p)


_HIDE = Matrix.Scale(1e-4, 4)


def _hide(o, inside):
    """'Hide' by shrinking to a speck inside the body (so kit.show(root, True) cannot bring it back)."""
    m = _HIDE.copy()
    m.translation = inside
    o.matrix_basis = m


# ====================================================================== the man
HIP_Y = 0.98          # hip joints above the ground when standing straight
HIP_X = 0.14
THIGH, SHIN = 0.455, 0.445
ANKLE = 0.10          # ankle above the sole
SH_H, SH_X = 0.515, 0.28   # shoulder joint: height above the hips along the spine, half-width
UPPER, FORE = 0.41, 0.39   # shoulder->elbow, elbow->hand centre
NECK_H = 0.70
HEAD_UP = 0.30        # head centre above the neck base
HEAD_R = 0.30

# torso: (height above hips, half-width, half-depth)
HEM_RX, HEM_RZ = 0.35, 0.295
TORSO = [(-0.215, 0.20, 0.17), (-0.24, 0.32, 0.27), (-0.235, HEM_RX, HEM_RZ), (-0.17, 0.345, 0.29), (-0.05, 0.325, 0.275), (0.08, 0.295, 0.25),
         (0.22, 0.29, 0.24), (0.36, 0.30, 0.24), (0.48, 0.30, 0.232), (0.575, 0.28, 0.212), (0.645, 0.215, 0.175),
         (0.685, 0.14, 0.13), (0.705, 0.07, 0.07)]
BELT = [(0.055, 0.0), (0.075, 0.028), (0.125, 0.034), (0.175, 0.028), (0.195, 0.0)]   # (height, how far it stands off)
ARM_R = [0.112, 0.112, 0.111, 0.110, 0.109, 0.107, 0.104, 0.102, 0.102]
LEG_R = [0.150, 0.150, 0.148, 0.146, 0.146, 0.146, 0.142, 0.128, 0.098]

SHOVEL_LEN = 1.66     # blade tip to the top of the grip
S_TOP = 1.585         # where the upper hand holds (distance from the blade tip along the handle)
S_LOW = 1.02


def _bend_w(h):
    """How much of the chest's lean a torso ring at height h takes (0 = follows the hips)."""
    return _smooth((h + 0.02) / 0.42)


class Man:
    def __init__(self):
        P = PAL
        robe, trim, skin = toon(P['robe']), toon(P['trim']), toon(P['skin'])
        self.body = Loft('man_body', len(TORSO), 40, [robe, trim], band_mat=[0, 0, 1] + [0] * (len(TORSO) - 4))
        self.belt = Loft('man_belt', len(BELT), 40, [toon(P['belt'])])
        self.neck = Loft('man_neck', 3, 14, [skin])
        nb = len(ARM_R) + 3 + 2
        self.arm = {s: Loft('man_arm' + s, nb, 18, [robe, trim], band_mat=[0] * (nb - 4) + [1, 1, 1]) for s in 'LR'}
        nl = len(LEG_R) + 3 + 2
        self.leg = {s: Loft('man_leg' + s, nl, 18, [toon(P['trouser'])]) for s in 'LR'}
        self.hand = {s: self._hand(s) for s in 'LR'}
        self.foot = {s: self._shoe() for s in 'LR'}
        self.head = self._head()
        self.shovel = self._shovel()
        parts = [self.body.obj, self.belt.obj, self.neck.obj, self.head, self.shovel]
        for s in 'LR':
            parts += [self.arm[s].obj, self.leg[s].obj, self.hand[s], self.foot[s]]
        self.root = group(*parts, name='man')
        self.info = {}
        self.ground_y = 0.0     # root-space height where the blade disappears into the ground in 'dig' (None = never cut)
        self.mud_y = 0.93       # root-space height of the mud surface in 'stir' (None = never cut)
        self.pose('idle', 0.0)

    # ---------------------------------------------------------------- parts
    def _hand(self, side):
        return group(ball(0.10, toon(PAL['skin']), sx=0.94, sy=1.08, sz=0.94, seg=20), name='hand')

    def _shoe(self):
        # origin = the sole under the ankle; toe toward +z
        def f(v):
            z = v.z
            k = _clamp((z + 0.115) / 0.42)
            w = 0.108 + 0.03 * math.sin(k * PI) - 0.03 * k * k
            top = 0.21 - 0.11 * _smooth(k * 1.5) + 0.02 * k ** 4
            y = _clamp(v.y, -1, 1)
            yy = (y * 0.5 + 0.5)
            return Vector((v.x * w * (1.0 - 0.25 * yy * yy), yy * top + 0.035 * _clamp((k - 0.7) / 0.3) ** 2, z))
        o = ball(1.0, toon(PAL['shoe']), seg=20)
        for v in o.data.vertices:
            c = v.co
            z = -0.115 + 0.42 * (c.z * 0.5 + 0.5)
            v.co = f(Vector((c.x, c.y, z)))
        o.data.update()
        return group(o, name='foot')

    def _head(self):
        P = PAL
        skin = toon(P['skin'])
        head = _shape(ball(HEAD_R, skin, seg=48), lambda v: Vector((v.x * (1.0 + 0.06 * _clamp(-v.y / HEAD_R)), v.y * 0.95, v.z * 0.95)))
        kids = [head]
        for sg in (1, -1):
            kids.append(at(ball(0.075, skin, sx=0.6, seg=16), sg * 0.295, -0.05, -0.01))
        kids.append(at(ball(0.052, toon(P['nose']), seg=16, shadow=False), 0, -0.085, 0.283))

        def stick(o, x, y, lift=0.0, roll=0.0):
            """Put a small flat thing on the face at (x, y), facing outward."""
            z = math.sqrt(max((HEAD_R * 0.95) ** 2 - x * x - y * y, 1e-4))
            n = Vector((x, y, z)).normalized()
            o.matrix_basis = _m4(n.to_track_quat('Z', 'Y').to_matrix() @ Matrix.Rotation(roll, 3, 'Z'), Vector((x, y, z)) + n * lift)
            return o

        ink = toon(P['hair'], flat=True)
        for sg in (1, -1):
            kids.append(stick(ball(0.036, ink, sx=1.0, sy=1.35, sz=0.3, seg=16, line=False, shadow=False), sg * 0.112, -0.035))
            kids.append(stick(ball(0.012, toon('#ffffff', flat=True), sz=0.3, seg=8, line=False, shadow=False), sg * 0.112 + 0.012, -0.015, lift=0.012))
            kids.append(stick(ball(0.062, toon(P['blush'], flat=True), sx=1.15, sy=0.8, sz=0.25, seg=16, line=False, shadow=False), sg * 0.195, -0.105, lift=0.006))
        # moustache: two soft drooping halves, one mesh
        halves = []
        for sg in (1, -1):
            h = ball(0.085, toon(P['hair']), sx=1.0, sy=0.44, sz=0.5, seg=16)
            _shape(h, lambda v: Vector((v.x, v.y - 0.25 * abs(v.x) * (v.x * sg > 0), v.z)))
            halves.append(at(h, sg * 0.062, -0.14, 0.258, rot=(0.25, sg * 0.25, -sg * 0.30)))
        kids.append(kit.join(*halves, name='moustache'))
        kids[-1].visible_shadow = False
        # the open smile used by 'cheer'
        self.mouth = stick(ball(0.055, toon(P['mouth'], flat=True), sx=1.2, sy=0.8, sz=0.3, seg=16, line=False, shadow=False), 0, -0.195, lift=0.004)
        self.mouth_m = self.mouth.matrix_basis.copy()
        kids.append(self.mouth)
        kids += self._turban()
        return group(*kids, name='head')

    def _turban(self):
        # One smooth cloth shape cut by a fan of planes hinged beside the head: every slice is a puffed wrap,
        # and neighbouring wraps use different (identical-looking) materials so the ink draws the folds.
        c1, c2 = toon(PAL['turban'], name='turban_a'), toon(PAL['turban2'], name='turban_b')
        hx, hy = -2.3, -0.75                      # hinge, in unit-sphere space
        base = math.atan2(-hy, -hx)
        top = base + math.asin(1 / math.hypot(hx, hy))
        th0 = math.atan2(-0.30 - hy, -hx)         # brow rim
        wraps, sub = 4, 6
        rings, mats = [], []
        H = Vector((hx, hy, 0))
        for w in range(wraps):
            for j in range(sub + (1 if w == wraps - 1 else 0)):
                k = (w + j / sub) / wraps
                th = th0 + (top - th0) * (1 - (1 - k) ** 1.25) * 0.985
                n = Vector((-math.sin(th), math.cos(th), 0))
                u = Vector((math.cos(th), math.sin(th), 0))
                pd = n.dot(H)
                rho = math.sqrt(max(1 - pd * pd, 1e-4))
                puff = 1.0 + 0.075 * math.sin(PI * j / sub) ** 0.7 - 0.02
                rings.append((n * pd, Vector((0, 0, rho * puff)), u * (rho * puff)))
                mats.append(w % 2)
        # a rolled rim under the first wrap
        c, U, V = rings[0]
        n0 = U.cross(V).normalized()
        rings.insert(0, (c - n0 * 0.10, U * 0.80, V * 0.80))
        rings.insert(1, (c - n0 * 0.07, U * 0.97, V * 0.97))
        mats = [0, 0] + mats
        lo = Loft('turban', len(rings), 56, [c1, c2], band_mat=mats[:len(rings) - 1])
        lo.set(rings)
        o = lo.obj
        o.matrix_basis = _m4(_rot(0.0, -0.10, -0.12), Vector((0.0, 0.175, -0.02))) @ Matrix.Diagonal((0.385, 0.315, 0.385, 1.0))
        knot = at(ball(0.075, c1, sx=1.0, sy=1.25, sz=0.8, seg=16), -0.335, 0.10, 0.10, rot=(0, 0, 0.3))
        # the loose end of the cloth, hanging behind his left ear
        tail = _limb('turban_tail', [(0.08, 0.06, -0.30), (0.10, -0.12, -0.33), (0.09, -0.30, -0.31)], [0.075, 0.08, 0.05], c1, n=7, seg=12, flat=0.5,
                     ref=(0.5, 0, -1))
        for part in (o, knot, tail):
            part.visible_shadow = False        # no blotchy turban shadow across the face
        return [o, knot, tail]

    def _shovel(self):
        # origin = blade tip, +y up the handle, blade face toward +z, grip bar along x
        P = PAL
        blade_l, blade_w = 0.40, 0.33
        bm = bmesh.new()
        # a flat plate with clipped corners: outline in xy, a little thickness in z
        pts = [(-0.5, 0.06), (-0.34, 0.0), (0.34, 0.0), (0.5, 0.06), (0.5, 0.92), (0.42, 1.0), (-0.42, 1.0), (-0.5, 0.92)]
        front = [bm.verts.new((x * blade_w, y * blade_l, 0.018)) for x, y in pts]
        back = [bm.verts.new((x * blade_w, y * blade_l, -0.018)) for x, y in pts]
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((front[j], front[i], back[i], back[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new('blade')
        bm.to_mesh(me)
        bm.free()
        blade = _link('blade', me, [toon(P['blade'])], smooth=False)
        wood = toon(P['handle'])
        y0, y1 = blade_l * 0.55, SHOVEL_LEN - 0.03
        shaft = at(cyl(0.048, 0.052, y1 - y0, wood, seg=14), 0, (y0 + y1) / 2, 0)
        grip = at(cyl(0.05, 0.05, 0.28, wood, seg=14), 0, SHOVEL_LEN - 0.05, 0, rot=(0, 0, PI / 2))
        socket = at(cyl(0.058, 0.07, 0.12, toon(P['blade']), seg=14), 0, blade_l * 0.55 + 0.05, 0)
        self.sh = dict(blade=blade, shaft=shaft, socket=socket, blade_l=blade_l, y0=y0, y1=y1, socket_m=socket.matrix_basis.copy())
        self.dirt = at(ball(0.15, toon(P['dirt']), sx=1.0, sy=1.15, sz=0.55, seg=16), 0, 0.21, 0.045)
        self.dirt_m = self.dirt.matrix_basis.copy()
        return group(blade, shaft, grip, socket, self.dirt, name='shovel')

    # ---------------------------------------------------------------- applying a pose
    def _apply(self, p):
        """p: dict with pel (Vector), Rp, Rc, Rh (3x3), feet {s: (pos, yaw, pitch)}, hands {s: pos},
        optional shovel (tip, dir), elbow {s: pole}, mouth 0..1, dirt 0..1, breathe."""
        pel, Rp, Rc = p['pel'], p['Rp'], p['Rc']
        qp, qc = Rp.to_quaternion(), Rc.to_quaternion()
        br = p.get('breathe', 0.0)

        def frame(w):
            return qp.slerp(qc, w).to_matrix()

        # spine: integrate ring centres upward from the hips
        hs = sorted(set([h for h, _, _ in TORSO] + [h for h, _ in BELT] + [SH_H, NECK_H, 0.0]))
        hem_h = TORSO[2][0]
        cen = {}
        i0 = hs.index(0.0)
        cen[0.0] = pel.copy()
        for i in range(i0 + 1, len(hs)):
            hm = (hs[i] + hs[i - 1]) / 2
            cen[hs[i]] = cen[hs[i - 1]] + frame(_bend_w(hm)) @ Vector((0, hs[i] - hs[i - 1], 0))
        for i in range(i0 - 1, -1, -1):
            cen[hs[i]] = cen[hs[i + 1]] + Rp @ Vector((0, hs[i] - hs[i + 1], 0))

        # legs (first, so the tunic's hem can make room for the thighs)
        thighs = []
        for s, sg in (('L', 1), ('R', -1)):
            fpos, yaw, pitch = p['feet'][s]
            Rf = _rot(yaw, pitch)
            _set(self.foot[s], Rf, fpos)
            ank = fpos + Rf @ Vector((0, ANKLE, 0))
            hip = pel + Rp @ Vector((sg * HIP_X, 0, 0))
            pole = p.get('knee', {}).get(s) or (_rot(yaw) @ Vector((sg * 0.12, 0.1, 1.0)))
            Kn = _ik(hip, ank, THIGH, SHIN, pole)
            thighs.append((hip, Kn))
            pts = _bent(hip, Kn, ank, 0.16)
            rings, c0, c1 = _path_rings(pts, LEG_R, Rp @ Vector((0, 0, 1)))
            c, U, V = rings[-1]
            t = (pts[-1] - pts[-2]).normalized()
            rings.append((c + t * 0.02, U * 1.12, V * 1.12))
            rings.append((c + t * 0.06, U * 0.9, V * 0.9))
            self.leg[s].set(rings, c0, c + t * 0.06)


        def ring(h, rx, rz):
            R = frame(_bend_w(h))
            c = cen[h]
            k = _clamp((-0.02 - h) / 0.15)          # the skirt part
            if k > 0:
                rx2, rz2 = (hem[1] + hem[0]) / 2, (hem[3] + hem[2]) / 2
                c = c + R @ Vector(((hem[1] - hem[0]) / 2 * k, 0, (hem[3] - hem[2]) / 2 * k))
                rx, rz = rx * _lerp(1, rx2 / HEM_RX, k), rz * _lerp(1, rz2 / HEM_RZ, k)
            return (c, R @ Vector((0, 0, rz)), R @ Vector((rx, 0, 0)))

        # how far the thighs push the hem out (left, right, back, front) in the hips' own frame
        RpT = Rp.transposed()
        hem = [HEM_RX, HEM_RX, HEM_RZ, HEM_RZ]
        thigh_at_hem = []
        for hip, Kn in thighs:
            a0 = RpT @ (hip - pel)
            dr = (RpT @ (Kn - hip)).normalized()
            cy = max(-dr.y, 0.45)
            q = a0 + dr * min(-hem_h / cy, THIGH)         # where the thigh crosses the hem's level
            r = 0.17
            hem[0] = max(hem[0], -q.x + r * (1 / cy if dr.x < 0 else 1))
            hem[1] = max(hem[1], q.x + r * (1 / cy if dr.x > 0 else 1))
            hem[2] = max(hem[2], -q.z + r * (1 / cy if dr.z < 0 else 1))
            hem[3] = max(hem[3], q.z + r * (1 / cy if dr.z > 0 else 1))
            thigh_at_hem.append(q)
        # the hem is an ellipse, so a thigh pushing out diagonally needs a little more
        cx, cz, ex, ez = (hem[1] - hem[0]) / 2, (hem[3] - hem[2]) / 2, (hem[1] + hem[0]) / 2, (hem[3] + hem[2]) / 2
        grow = 1.0
        for q in thigh_at_hem:
            o = Vector((q.x - cx, q.z - cz))
            if o.length > 1e-4:
                o = o + o.normalized() * 0.165
                grow = max(grow, math.hypot(o.x / ex, o.y / ez))
        hem = [ex * grow - cx, ex * grow + cx, ez * grow - cz, ez * grow + cz]

        chest = lambda h: 1.0 + br * _smooth((h - 0.05) / 0.3) * (1 - _smooth((h - 0.5) / 0.2))
        self.body.set([ring(h, rx * chest(h), rz * chest(h)) for h, rx, rz in TORSO])

        def torso_r(h):
            for (h0, x0, z0), (h1, x1, z1) in zip(TORSO, TORSO[1:]):
                if h0 <= h <= h1:
                    k = (h - h0) / (h1 - h0)
                    return _lerp(x0, x1, k), _lerp(z0, z1, k)
            return TORSO[-1][1:]
        self.belt.set([ring(h, torso_r(h)[0] + d, torso_r(h)[1] + d) for h, d in BELT])

        # head and neck
        Rh = p['Rh']
        neck0 = cen[NECK_H] - Rc @ Vector((0, 0.06, 0))
        head_c = cen[NECK_H] + (Rc @ Vector((0, HEAD_UP * 0.45, 0))) + (Rh @ Vector((0, HEAD_UP * 0.55, 0)))
        _set(self.head, Rh, head_c)
        ax = (head_c - neck0).normalized()
        nx = (Rc @ Vector((1, 0, 0)))
        nx = (nx - ax * nx.dot(ax)).normalized()
        nz = nx.cross(ax)
        self.neck.set([(neck0.lerp(head_c, k), nz * 0.105, nx * 0.105) for k in (0.0, 0.4, 0.8)])
        self.mouth.matrix_basis = self.mouth_m @ Matrix.Scale(max(p.get('mouth', 0.0), 1e-3), 4)

        # shovel
        sh = p.get('shovel')
        if sh:
            tip, d = sh
            d = d.normalized()
            fwd = p.get('blade_face', Vector((0, 0, 1)))
            zax = fwd - d * fwd.dot(d)
            if zax.length < 1e-4:
                zax = Vector((0, 1, 0)) - d * d.y
            zax.normalize()
            xax = d.cross(zax)
            R = Matrix((xax, d, zax)).transposed()
            _set(self.shovel, R, tip)
            self._cut_shovel(tip, d, p.get('cut'))
            k = p.get('dirt', 0.0)
            self.dirt.matrix_basis = self.dirt_m @ Matrix.Scale(max(k, 1e-3), 4)
        else:
            _hide(self.shovel, cen[SH_H])

        # arms
        stretch = 0.0
        for s, sg in (('L', 1), ('R', -1)):
            S = cen[SH_H] + Rc @ Vector((sg * SH_X, 0, 0))
            Hn = p['hands'][s]
            pole = p.get('elbow', {}).get(s) or (Rc @ Vector((sg * 0.5, -0.6, -1.0)))
            stretch = max(stretch, (Hn - S).length / (UPPER + FORE))
            E = _ik(S, Hn, UPPER, FORE, pole)
            wrist = Hn + (E - Hn).normalized() * 0.085
            pts = _bent(S, E, wrist, 0.13)
            rings, c0, c1 = _path_rings(pts, ARM_R, Rc @ Vector((0, 0, 1)))
            # cuff: two slightly wider rings that close the sleeve end
            c, U, V = rings[-1]
            t = (pts[-1] - pts[-2]).normalized()
            rings[-1] = (c - t * 0.05, U * 1.0, V * 1.0)
            rings.append((c - t * 0.05, U * 1.1, V * 1.1))
            rings.append((c + t * 0.012, U * 1.1, V * 1.1))
            self.arm[s].set(rings, c0, c + t * 0.012)
            fore = (Hn - E).normalized()
            hx = fore.cross(Vector((0, 1, 0)))
            if hx.length < 1e-3:
                hx = Vector((1, 0, 0))
            hx.normalize()
            _set(self.hand[s], Matrix((hx, fore, hx.cross(fore))).transposed(), Hn)

        self.info = dict(stretch=stretch, shoulder=cen[SH_H].copy(), head=head_c.copy(), hands={k: v.copy() for k, v in p['hands'].items()},
                         tip=sh[0].copy() if sh else None)

    def _cut_shovel(self, tip, d, level):
        """Hide the part of the shovel below height `level` (root space): the ground while digging, the mud while
        stirring. Ink lines do not stop where two meshes cross, so a buried blade would show through the ground."""
        sh = self.sh
        c = 0.0
        if level is not None and d.y > 0.05 and tip.y < level:
            c = (level - 0.004 - tip.y) / d.y
        L, y0, y1 = sh['blade_l'], sh['y0'], sh['y1']
        speck = Matrix.Translation((0, y1 - 0.2, 0)) @ _HIDE
        if c <= 0:
            sh['blade'].matrix_basis = Matrix.Identity(4)
        elif c < L - 0.03:
            sh['blade'].matrix_basis = Matrix.Translation((0, c, 0)) @ Matrix.Diagonal((1, (L - c) / L, 1, 1))
        else:
            sh['blade'].matrix_basis = speck
        sh['socket'].matrix_basis = sh['socket_m'] if c < y0 - 0.01 else speck
        b = min(max(c, y0), y1 - 0.1)
        sh['shaft'].matrix_basis = Matrix.Translation((0, (b + y1) / 2, 0)) @ Matrix.Diagonal((1, (y1 - b) / (y1 - y0), 1, 1))

    # ---------------------------------------------------------------- the poses
    def pose(self, mode, t):
        getattr(self, '_pose_' + mode)(float(t))
        return self

    def _stand(self, pel, pp=0.0, cp=0.0, yaw=0.0, cyaw=0.0, roll=0.0, croll=0.0, hp=None, hyaw=0.0, hroll=0.0):
        Rp = _rot(yaw, pp, roll)
        Rc = _rot(yaw + cyaw, cp, croll)
        Rh = _rot(yaw + cyaw * 0.5 + hyaw, cp * 0.35 if hp is None else hp, hroll)
        return dict(pel=Vector(pel), Rp=Rp, Rc=Rc, Rh=Rh)

    def _pose_idle(self, t):
        b = math.sin(t * TAU / 3.2)            # breathing
        sw = math.sin(t * TAU / 5.5)           # slow weight shift
        # weight on his right leg: hips pushed that way and tipped, shoulders tipped back the other way
        p = self._stand((-0.035 + 0.012 * sw, HIP_Y - 0.022 + 0.004 * b, 0.0), pp=0.0, cp=0.03 + 0.008 * b, yaw=0.0, cyaw=0.05,
                        roll=0.035 + 0.01 * sw, croll=-0.03 - 0.008 * sw, hp=0.0, hroll=0.03 + 0.015 * sw, hyaw=-0.04 + 0.04 * math.sin(t * TAU / 7.0))
        p['breathe'] = 0.012 + 0.012 * b
        p['feet'] = {'L': (Vector((0.20, 0, 0.07)), 0.38, 0.0), 'R': (Vector((-0.15, 0, -0.02)), -0.16, 0.0)}
        sy = p['pel'].y + SH_H
        p['hands'] = {'L': Vector((0.455 + 0.01 * sw, sy - 0.69 + 0.006 * b, 0.10)), 'R': Vector((-0.455 + 0.01 * sw, sy - 0.70 + 0.006 * b, 0.07))}
        p['elbow'] = {'L': Vector((0.8, 0, -1.0)), 'R': Vector((-0.8, 0, -1.0))}
        self._apply(p)

    # dig cycle: keys are (phase, values); values are interpolated with an ease per segment
    DIG_T = 0.85
    DIG = [
        # u     tip (x, y, z)          top-hand aim (x, y, z)     hips (y, z)   pp     cp    cyaw   dirt  ease
        (0.00, (0.42, 1.00, 1.64), (-0.08, 1.22, 0.48), (0.91, 0.00), 0.04, 0.14, -0.18, 0.0, 'in'),     # wind-up
        (0.26, (0.12, -0.22, 1.38), (0.05, 1.13, 0.80), (0.80, 0.13), 0.18, 0.62, -0.12, 0.0, 'io'),    # stab
        (0.46, (0.12, -0.10, 1.46), (0.05, 1.02, 0.74), (0.79, 0.09), 0.15, 0.54, -0.12, 1.0, 'in'),    # lever
        (0.70, (0.55, 0.95, 1.70), (-0.10, 1.15, 0.50), (0.91, 0.00), 0.04, 0.16, -0.25, 1.0, 'out'),   # lift
        (0.80, (0.74, 1.20, 1.56), (-0.12, 1.14, 0.50), (0.93, -0.01), 0.02, 0.10, -0.30, 0.0, 'io'),   # flick: the dirt leaves the blade
    ]

    def _pose_dig(self, t):
        u = (t / self.DIG_T) % 1.0
        K_ = self.DIG
        n = len(K_)
        for i in range(n):
            a, b = K_[i], K_[(i + 1) % n]
            u1 = b[0] if i + 1 < n else 1.0
            if a[0] <= u < u1 or i == n - 1:
                k = (u - a[0]) / (u1 - a[0])
                break
        e = a[8]
        k = k * k if e == 'in' else 1 - (1 - k) ** 2 if e == 'out' else _smooth(k)
        mix = lambda j: _lerp(a[j], b[j], k)
        mixv = lambda j: Vector(a[j]).lerp(Vector(b[j]), k)
        tip, aim = mixv(1), mixv(2)
        hy, hz = _lerp(a[3][0], b[3][0], k), _lerp(a[3][1], b[3][1], k)
        p = self._stand((0.0, hy, hz), pp=mix(4), cp=mix(5), cyaw=mix(6), hp=mix(5) * 0.45)
        p['feet'] = {'L': (Vector((0.17, 0, 0.40)), 0.12, 0.0), 'R': (Vector((-0.19, 0, -0.34)), -0.45, 0.0)}
        d = (aim - tip).normalized()
        p['shovel'] = (tip, d)
        p['hands'] = {'R': tip + d * S_TOP, 'L': tip + d * S_LOW}
        p['elbow'] = {'L': Vector((1.0, -0.2, -0.6)), 'R': Vector((-1.0, -0.3, -0.5))}
        p['dirt'] = _smooth(mix(7))
        p['cut'] = self.ground_y
        self._apply(p)

    STIR_T = 1.6

    def _pose_stir(self, t):
        # He steps up to the trough (front foot 0.8 ahead of the root) and holds the shovel like a big paddle:
        # top hand on the grip in front of his chest, the shaft going steeply down into the mud and circling.
        a = t * TAU / self.STIR_T
        ca, sa = math.cos(a), math.sin(a)
        p = self._stand((0.025 * ca, 0.88, 0.53 + 0.02 * sa), pp=0.10, cp=0.35 + 0.02 * sa, cyaw=-0.10 + 0.07 * ca, hp=0.14, hyaw=0.05 * ca)
        p['feet'] = {'L': (Vector((0.17, 0, 0.80)), 0.10, 0.0), 'R': (Vector((-0.19, 0, 0.10)), -0.4, 0.0)}
        mud = Vector((0.20 * ca, 0.93, 1.80 + 0.15 * sa))               # where the shaft meets the mud
        top = Vector((-0.03 - 0.06 * ca, 1.52 + 0.02 * sa, 1.22 - 0.04 * sa))
        d = (top - mud).normalized()
        tip = top - d * S_TOP
        p['shovel'] = (tip, d)
        p['hands'] = {'R': top, 'L': top - d * 0.32}
        p['elbow'] = {'L': Vector((1.0, -0.4, -0.5)), 'R': Vector((-1.0, -0.2, -0.5))}
        p['cut'] = self.mud_y
        self._apply(p)

    WALK_T = 0.9          # two steps
    WALK_STEP = 0.36      # how far a foot swings each side of the hips (the root should move 4*WALK_STEP per WALK_T)

    def _pose_walk(self, t):
        ph = (t / self.WALK_T) % 1.0
        A = self.WALK_STEP

        def foot(f):
            # f in 0..1: 0..0.5 on the ground sliding back, 0.5..1 swinging forward
            if f < 0.5:
                k = f / 0.5
                return A * (1 - 2 * k), 0.0, -0.25 * _clamp(1 - k * 6) + 0.0
            k = (f - 0.5) / 0.5
            z = -A + 2 * A * _smooth(k)
            lift = math.sin(k * PI)
            return z, 0.13 * lift, 0.55 * math.sin(k * PI) * (1 - k) - 0.25 * _clamp((k - 0.8) / 0.2)
        zl, yl, pl = foot(ph)
        zr, yr, pr = foot((ph + 0.5) % 1.0)
        bob = math.cos(ph * 2 * TAU)
        sw = math.sin(ph * TAU)       # + when the left foot is behind... (left foot z = +A at ph=0)
        p = self._stand((0.02 * math.cos(ph * TAU), HIP_Y - 0.045 - 0.022 * bob, 0.02), pp=0.05, cp=0.10, yaw=0.0, cyaw=-0.10 * math.cos(ph * TAU),
                        roll=0.03 * math.cos(ph * TAU), hp=0.0)
        p['Rp'] = _rot(0.08 * math.cos(ph * TAU), 0.05, 0.03 * math.cos(ph * TAU))
        p['feet'] = {'L': (Vector((0.13, yl, zl)), 0.06, pl), 'R': (Vector((-0.13, yr, zr)), -0.06, pr)}
        sy = p['pel'].y + SH_H
        c = math.cos(ph * TAU)
        # arms swing against the legs: left foot forward (c>0) -> left hand back
        p['hands'] = {'L': Vector((0.44, sy - 0.66 + 0.05 * abs(c), 0.10 - 0.30 * c)), 'R': Vector((-0.44, sy - 0.66 + 0.05 * abs(c), 0.10 + 0.30 * c))}
        p['elbow'] = {'L': Vector((0.6, 0, -1.0)), 'R': Vector((-0.6, 0, -1.0))}
        self._apply(p)

    def _pose_cheer(self, t):
        T = 0.55
        ph = (t / T) % 1.0
        j = math.sin(ph * PI) ** 0.8          # hop height 0..1
        crouch = _clamp(1 - ph * 5) + _clamp((ph - 0.8) * 5)   # squash on take-off / landing
        y = 0.20 * j
        w = math.sin(t * TAU / T + 0.5)
        p = self._stand((0.0, HIP_Y - 0.02 - 0.07 * crouch + y, 0.0), pp=-0.02, cp=-0.08, hp=-0.20, hroll=0.05 * w, croll=0.03 * w)
        tuck = 0.10 * j
        p['feet'] = {'L': (Vector((0.19, y + tuck * 0.4, 0.0)), 0.25, 0.35 * j), 'R': (Vector((-0.19, y + tuck * 0.4, 0.0)), -0.25, 0.35 * j)}
        sy = p['pel'].y + SH_H
        up = 0.64 + 0.05 * j
        p['hands'] = {'L': Vector((0.60 + 0.05 * w, sy + up, 0.06)), 'R': Vector((-0.60 + 0.05 * w, sy + up - 0.02, 0.06))}
        p['elbow'] = {'L': Vector((1.0, -0.3, -0.2)), 'R': Vector((-1.0, -0.3, -0.2))}
        p['mouth'] = 1.0
        self._apply(p)


def make_man():
    return Man()


# ====================================================================== the goat
def _spline(pts, n):
    """n points along a Catmull-Rom curve through pts (Vectors)."""
    P = [Vector(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    segs = len(P) - 3
    out = []
    for i in range(n):
        f = i / (n - 1) * segs
        s = min(int(f), segs - 1)
        t = f - s
        p0, p1, p2, p3 = P[s:s + 4]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return out


def _limb(name, pts, radii, mat, n=12, seg=16, flat=1.0, round0=True, round1=True, ref=(0, 0, 1), band_mat=None, mats=None):
    """A static smooth tube with rounded ends through pts; radii are spread along it; flat squeezes it sideways."""
    c = _spline(pts, n)
    rr = []
    for i in range(n):
        f = i / (n - 1) * (len(radii) - 1)
        a = min(int(f), len(radii) - 2)
        rr.append(_lerp(radii[a], radii[a + 1], f - a))
    rings, c0, c1 = _path_rings(c, rr, Vector(ref), round0, round1)
    if flat != 1.0:
        rings = [(cc, U * flat, V) for cc, U, V in rings]
    lo = Loft(name, len(rings), seg, mats or [mat], band_mat=band_mat)
    lo.set(rings, c0, c1)
    return lo.obj


class Goat:
    def __init__(self):
        P = PAL
        wool, wool2, horn, hoof = toon(P['goat']), toon(P['goat2']), toon(P['horn']), toon(P['hoof'])
        # ---- body (one mesh: trunk + neck + a few wool lumps, so the outline is one soft scalloped line)
        trunk = _limb('goat_trunk', [(0.95, 1.10, 0), (0.66, 1.07, 0), (0.25, 1.02, 0), (-0.18, 1.02, 0), (-0.48, 1.08, 0), (-0.68, 1.20, 0)],
                      [0.25, 0.42, 0.47, 0.46, 0.42, 0.27], wool, n=14, seg=24, flat=0.86)
        neck = _limb('goat_neck', [(-0.38, 1.12, 0), (-0.62, 1.36, 0), (-0.79, 1.60, 0)], [0.30, 0.24, 0.19], wool, n=8, seg=18, flat=0.85)
        lumps = []
        for x, y, z, r in ((0.68, 1.36, 0.0, 0.22), (0.28, 1.42, 0.0, 0.22), (-0.12, 1.42, 0.0, 0.21), (-0.48, 0.80, 0.0, 0.22),
                           (-0.10, 0.66, 0.0, 0.20), (0.32, 0.66, 0.0, 0.20), (0.70, 0.80, 0.0, 0.20), (-0.58, 1.02, 0.0, 0.3)):
            lumps.append(at(ball(r, wool, sz=1.5, seg=16), x, y, z))
        self.trunk = kit.join(trunk, neck, *lumps, name='goat_body')
        for pl in self.trunk.data.polygons:
            pl.use_smooth = True
        # ---- legs: pivot at the top, hoof at the bottom
        self.legs = []
        for x, z in ((-0.47, 0.21), (-0.47, -0.21), (0.62, 0.21), (0.62, -0.21)):
            leg = _limb('goat_leg', [(0, 0.05, 0), (0.0, -0.35, 0), (0.0, -0.62, 0)], [0.13, 0.095, 0.078], wool, n=6, seg=12)
            hf = at(cyl(0.08, 0.10, 0.16, hoof, seg=14), 0, -0.68, 0)
            g = group(leg, hf, name='goat_leg')
            g['home'] = (x, 0.76, z)
            g.location = g['home']
            self.legs.append(g)
        # ---- tail
        tail = _limb('goat_tail', [(0, 0, 0), (0.10, 0.10, 0), (0.15, 0.24, 0)], [0.09, 0.085, 0.045], wool, n=6, seg=12)
        self.tail = group(tail, name='goat_tail')
        self.tail.location = (0.91, 1.24, 0)
        # ---- head (origin = centre of the skull, nose toward -x)
        kids = []
        skull = _limb('goat_head', [(0.10, 0.02, 0), (-0.10, 0.0, 0), (-0.29, -0.09, 0), (-0.44, -0.17, 0)], [0.20, 0.25, 0.195, 0.135], wool, n=10, seg=20, flat=0.86)
        kids.append(skull)
        kids.append(at(ball(0.085, toon(P['pink']), sx=0.7, sy=0.8, sz=1.0, seg=14), -0.52, -0.18, 0))        # nose
        jaw = _limb('goat_jaw', [(0.0, 0.0, 0), (-0.14, -0.03, 0), (-0.24, -0.05, 0)], [0.09, 0.085, 0.06], wool2, n=6, seg=12, flat=1.1)
        beard = _limb('goat_beard', [(-0.10, -0.06, 0), (-0.08, -0.22, 0), (-0.04, -0.36, 0)], [0.075, 0.065, 0.02], wool2, n=6, seg=12, flat=0.8)
        self.jaw = group(jaw, beard, name='goat_jaw')
        self.jaw.location = (-0.19, -0.19, 0)
        kids.append(self.jaw)
        self.mouth = at(ball(0.07, toon(P['mouth'], flat=True), sx=1.5, sy=0.5, sz=0.9, seg=12, line=False, shadow=False), -0.33, -0.21, 0)
        self.mouth_m = self.mouth.matrix_basis.copy()
        kids.append(self.mouth)
        self.ears = []
        for sg in (1, -1):
            # googly eye: white ball, blue-grey iris, dark pupil, highlight
            e = [at(ball(0.115, toon('#ffffff'), sz=0.55, seg=18), 0, 0, 0),
                 at(ball(0.078, toon('#8fa9bf', flat=True), sz=0.3, seg=14, line=False, shadow=False), -0.014, -0.008, sg * 0.050),
                 at(ball(0.050, toon('#2a211c', flat=True), sz=0.3, seg=20, line=False, shadow=False), -0.020, -0.010, sg * 0.064),
                 at(ball(0.018, toon('#ffffff', flat=True), sz=0.3, seg=10, line=False, shadow=False), 0.000, 0.016, sg * 0.078)]
            eye = group(*e, name='goat_eye')
            eye.location = (-0.15, 0.07, sg * 0.165)
            eye.rotation_euler = (0, -sg * 0.22, 0)
            kids.append(eye)
            ear = _limb('goat_ear', [(0, 0, 0), (0.03, -0.03, sg * 0.17), (0.08, -0.12, sg * 0.34)], [0.05, 0.105, 0.035], wool2, n=8, seg=12, flat=0.4, ref=(0, 1, 0))
            eg = group(ear, name='goat_ear')
            eg.location = (0.09, 0.06, sg * 0.17)
            self.ears.append((eg, sg))
            kids.append(eg)
            kids.append(_limb('goat_horn', [(0.02, 0.16, sg * 0.085), (0.07, 0.36, sg * 0.10), (0.19, 0.50, sg * 0.13), (0.34, 0.53, sg * 0.17)],
                              [0.07, 0.06, 0.045, 0.02], horn, n=10, seg=12, round0=False))
        self.head = group(*kids, name='goat_head')
        self.head_home = Vector((-0.80, 1.62, 0))
        self.body = group(self.trunk, self.tail, self.head, *self.legs, name='goat_body')
        self.root = group(self.body, name='goat')
        self.pose(0.0, 0.0)

    HOP_T = 0.46

    def pose(self, t, hop=0.0):
        t = float(t)
        a = _clamp(float(hop))
        ph = (t / self.HOP_T) % 1.0
        air = 4 * ph * (1 - ph)                         # 0 on the ground, 1 at the top
        land = _clamp(1 - ph * 6) + _clamp((ph - 0.84) * 6)
        br = math.sin(t * TAU / 2.6)
        y = 0.34 * a * air
        rock = -0.10 * a * math.cos(ph * TAU)           # nose up on the way up, down on the way down
        sq = 1.0 - 0.07 * a * land + 0.03 * a * air
        self.body.matrix_basis = Matrix.Translation((0, y, 0)) @ Matrix.Rotation(rock, 4, 'Z')
        self.trunk.matrix_basis = Matrix.Translation((0, 1.0, 0)) @ Matrix.Diagonal((1.0, sq * (1 + 0.012 * br), 1 + 0.012 * br, 1)) @ Matrix.Translation((0, -1.0, 0))
        for i, g in enumerate(self.legs):
            front = i < 2
            kick = (0.55 if front else -0.50) * a * air     # front legs reach forward, hind legs trail
            g.matrix_basis = Matrix.Translation(g['home']) @ Matrix.Rotation(kick, 4, 'Z') @ Matrix.Diagonal((1, 1 - 0.10 * a * land, 1, 1))
        # head: slow nod, a look-around, and it lifts to bleat
        nod = 0.05 * math.sin(t * TAU / 3.4) - 0.30 * a * _smooth(air * 1.3)
        turn = 0.10 * math.sin(t * TAU / 5.3)
        self.head.matrix_basis = Matrix.Translation(self.head_home + Vector((0, 0.006 * br, 0))) @ Matrix.Rotation(turn, 4, 'Y') @ Matrix.Rotation(nod, 4, 'Z') @ Matrix.Scale(1.12, 4)
        opened = a * _smooth(air * 1.4)
        self.jaw.matrix_basis = Matrix.Translation((-0.19, -0.19, 0)) @ Matrix.Rotation(0.50 * opened, 4, 'Z')
        self.mouth.matrix_basis = self.mouth_m @ Matrix.Scale(max(opened, 1e-3), 4)
        # ear flick (a quick double twitch every ~2.3 s) and tail wag
        f = (t % 2.3) / 0.35
        flick = math.sin(f * TAU * 2) * (1 - f) if f < 1 else 0.0
        for eg, sg in self.ears:
            eg.matrix_basis = Matrix.Translation((0.09, 0.06, sg * 0.17)) @ Matrix.Rotation(sg * (0.35 * flick * (1 if sg > 0 else 0.6) + 0.5 * a * air), 4, 'X')
        wag = math.sin(t * TAU / 0.5) * (0.25 + 0.6 * a) * (0.35 + 0.65 * _smooth(math.sin(t * TAU / 3.1) * 2))
        self.tail.matrix_basis = Matrix.Translation((0.91, 1.24, 0)) @ Matrix.Rotation(wag, 4, 'X') @ Matrix.Rotation(0.25 * a * air, 4, 'Z')
        return self


def make_goat():
    return Goat()
