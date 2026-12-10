# kit.py — the look and the building blocks for every episode, in Blender.
#
# Authoring space is Y-up (x right, y up, z toward the camera), the same as the
# caption/label overlay uses. Everything is parented under ROOT, which turns
# that into Blender's Z-up world, so scene code never thinks about axes.
#
# Look: flat cel shading (two tones + cast shadows) and Freestyle ink lines.
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

PI = math.pi
Y_UP = Matrix.Rotation(-PI / 2, 4, 'X')  # native Z-up mesh data -> authoring space


class K:
    scene = None
    root = None
    noline = None   # collection: objects that get no ink line
    main = None
    tint = None     # node group whose colour multiplies every material (night, rain)
    sun = None
    cam = None
    target = None
    world_nodes = None
    mats = {}


# ----------------------------------------------------------------- colour
def srgb(h, a=1.0):
    """'#rrggbb' -> linear RGBA for node inputs."""
    if isinstance(h, (tuple, list)):
        return tuple(h) if len(h) == 4 else (*h, a)
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, a)


def mix_hex(a, b, k):
    a, b = a.lstrip('#'), b.lstrip('#')
    k = max(0.0, min(1.0, k))
    return '#' + ''.join('%02x' % round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k) for i in (0, 2, 4))


# ----------------------------------------------------------------- scene
def new_scene(W=1080, H=1920, fps=30, samples=16, line_px=4.0, ink='#241a13'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = K.scene = bpy.context.scene
    K.mats = {}
    r = sc.render
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            r.engine = eng
            break
        except TypeError:
            pass
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    r.fps = fps
    r.film_transparent = False
    r.image_settings.file_format = 'JPEG'
    r.image_settings.quality = 95
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.display_settings.display_device = 'sRGB'
    try:
        sc.eevee.taa_render_samples = samples
    except Exception:
        pass
    for attr, val in (('use_shadows', True), ('use_gtao', False), ('use_raytracing', False)):
        try:
            setattr(sc.eevee, attr, val)
        except Exception:
            pass

    K.main = bpy.data.collections.new('Main')
    K.noline = bpy.data.collections.new('NoLine')
    sc.collection.children.link(K.main)
    sc.collection.children.link(K.noline)
    K.root = bpy.data.objects.new('ROOT', None)
    K.main.objects.link(K.root)
    K.root.rotation_euler = (PI / 2, 0, 0)

    # shared tint group
    g = K.tint = bpy.data.node_groups.new('Tint', 'ShaderNodeTree')
    g.interface.new_socket('Color', in_out='OUTPUT', socket_type='NodeSocketColor')
    rgb = g.nodes.new('ShaderNodeRGB')
    rgb.name = 'TINT'
    rgb.outputs[0].default_value = (1, 1, 1, 1)
    go = g.nodes.new('NodeGroupOutput')
    g.links.new(rgb.outputs[0], go.inputs[0])

    # camera + look-at target (both in authoring space)
    cd = bpy.data.cameras.new('Cam')
    cd.sensor_fit = 'VERTICAL'
    cd.clip_start, cd.clip_end = 1.0, 2500
    K.cam = bpy.data.objects.new('Cam', cd)
    K.target = bpy.data.objects.new('CamTarget', None)
    for o in (K.cam, K.target):
        K.main.objects.link(o)
        o.parent = K.root
    c = K.cam.constraints.new('TRACK_TO')
    c.target = K.target
    c.track_axis, c.up_axis = 'TRACK_NEGATIVE_Z', 'UP_Y'
    sc.camera = K.cam

    # sun: upper front left, so tops and camera-facing sides are lit
    sd = bpy.data.lights.new('Sun', 'SUN')
    sd.energy = PI
    sd.angle = math.radians(2.5)
    K.sun = bpy.data.objects.new('Sun', sd)
    K.main.objects.link(K.sun)
    aim_sun((-0.45, 0.85, 0.6))

    _world()
    _freestyle(line_px, ink)
    return sc


def aim_sun(to_light):
    """to_light: direction from the scene toward the sun, authoring space."""
    v = Vector((to_light[0], -to_light[2], to_light[1])).normalized()
    K.sun.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()


def _world():
    w = bpy.data.worlds.new('World')
    K.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.name = 'SKY'
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[1].position = 1.0
    lp = nt.nodes.new('ShaderNodeLightPath')
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(tc.outputs['Window'], sep.inputs[0])
    nt.links.new(sep.outputs['Y'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    nt.links.new(lp.outputs['Is Camera Ray'], bg.inputs[1])  # sky is a backdrop only: it adds no light
    nt.links.new(bg.outputs[0], out.inputs[0])
    K.world_nodes = nt.nodes
    sky('#8ed0f4', '#e6f6fc')


def sky(top, horizon):
    e = K.world_nodes['SKY'].color_ramp.elements
    e[0].color = srgb(horizon)
    e[1].color = srgb(top)


def tint(hexcol, amount):
    """Multiply the whole picture toward a colour (night, rain). amount 0..1."""
    c = srgb(hexcol)
    K.tint.nodes['TINT'].outputs[0].default_value = tuple(1 + (c[i] - 1) * amount for i in range(3)) + (1,)


def _freestyle(px, ink):
    sc = K.scene
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.0
    fs = sc.view_layers[0].freestyle_settings
    fs.crease_angle = math.radians(150)
    fs.use_smoothness = True
    fs.use_culling = False
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)
    ls = fs.linesets.new('ink')
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_material_boundary = True
    ls.select_edge_mark = True
    ls.select_by_collection = True
    ls.collection = K.noline
    ls.collection_negation = 'EXCLUSIVE'
    st = ls.linestyle
    st.color = srgb(ink)[:3]
    st.thickness = px
    st.thickness_position = 'CENTER'
    st.caps = 'ROUND'
    K.linestyle = st


def set_camera(p, l, fov_deg):
    K.cam.location = p
    K.target.location = l
    K.cam.data.angle_y = math.radians(fov_deg)


# ----------------------------------------------------------------- materials
def _mix(nt, kind, a, b, fac=1.0):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    n.blend_type = kind
    n.inputs[0].default_value = fac
    for sock, v in ((n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, sock)
        else:
            sock.default_value = v
    return n.outputs[2]


def toon(color, tex=None, repeat=(1, 1), shade=0.8, flat=False, alpha=1.0, name=None, shadow_tone=(0.80, 0.78, 0.86), double=True):
    """Cel-shaded material. color '#hex'. tex: image path (multiplied with color).
    flat=True ignores light (decals, glows). alpha<1 makes it see-through (no line, no shadow)."""
    key = (color, tex, repeat, shade, flat, alpha, name)
    if name is None and key in K.mats:
        return K.mats[key]
    m = bpy.data.materials.new(name or f'toon_{len(bpy.data.materials)}')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    base = nt.nodes.new('ShaderNodeRGB')
    base.name = 'BASE'
    base.outputs[0].default_value = srgb(color)
    col = base.outputs[0]
    if tex:
        img = nt.nodes.new('ShaderNodeTexImage')
        img.image = bpy.data.images.load(tex, check_existing=True)
        img.extension = 'REPEAT'
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (repeat[0], repeat[1], 1)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(tc.outputs['UV'], mp.inputs[0])
        nt.links.new(mp.outputs[0], img.inputs[0])
        col = _mix(nt, 'MULTIPLY', col, img.outputs[0])
    if not flat:
        d = nt.nodes.new('ShaderNodeBsdfDiffuse')
        s2r = nt.nodes.new('ShaderNodeShaderToRGB')
        nt.links.new(d.outputs[0], s2r.inputs[0])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.name = 'RAMP'
        e = ramp.color_ramp.elements
        st = tuple(1 - (1 - c) * (1 - shade) / 0.2 for c in shadow_tone)  # shade=0.8 -> shadow_tone itself
        e[0].position, e[0].color = 0.10, (*st, 1)
        e[1].position, e[1].color = 0.16, (1, 1, 1, 1)
        nt.links.new(s2r.outputs[0], ramp.inputs[0])
        col = _mix(nt, 'MULTIPLY', col, ramp.outputs[0])
    tg = nt.nodes.new('ShaderNodeGroup')
    tg.node_tree = K.tint
    col = _mix(nt, 'MULTIPLY', col, tg.outputs[0])
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(col, em.inputs[0])
    surf = em.outputs[0]
    if alpha < 1.0:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        ms = nt.nodes.new('ShaderNodeMixShader')
        ms.name = 'ALPHA'
        ms.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], ms.inputs[1])
        nt.links.new(surf, ms.inputs[2])
        surf = ms.outputs[0]
        for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND')):
            try:
                setattr(m, attr, val)
            except Exception:
                pass
    nt.links.new(surf, out.inputs[0])
    m.use_backface_culling = not double
    if name is None:
        K.mats[key] = m
    return m


def set_color(mat, hexcol):
    mat.node_tree.nodes['BASE'].outputs[0].default_value = srgb(hexcol)


def set_alpha(mat, a):
    mat.node_tree.nodes['ALPHA'].inputs[0].default_value = a


def M(c, **kw):
    return c if isinstance(c, bpy.types.Material) else toon(c, **kw)


# ----------------------------------------------------------------- objects
_n = [0]


def _obj(name, me, mat, smooth=False, line=True, shadow=True):
    _n[0] += 1
    o = bpy.data.objects.new(f'{name}.{_n[0]}', me)
    (K.main if line else K.noline).objects.link(o)
    o.parent = K.root
    if mat is not None:
        mats = mat if isinstance(mat, (list, tuple)) else [mat]
        for mm in mats:
            me.materials.append(M(mm))
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if not shadow:
        o.visible_shadow = False
    return o


def _bm_obj(name, bm, mat, **kw):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return _obj(name, me, mat, **kw)


def at(o, x=0, y=0, z=0, rot=None, s=None):
    o.location = (x, y, z)
    if rot is not None:
        o.rotation_euler = rot
    if s is not None:
        o.scale = (s, s, s) if isinstance(s, (int, float)) else s
    return o


def group(*kids, name='grp'):
    _n[0] += 1
    g = bpy.data.objects.new(f'{name}.{_n[0]}', None)
    K.main.objects.link(g)
    g.parent = K.root
    for k in kids:
        if k is not None:
            k.parent = g
    return g


def add(parent, *kids):
    for k in kids:
        k.parent = parent
    return parent


def family(o):
    out = [o]
    for c in o.children:
        out.extend(family(c))
    return out


def show(o, on=True):
    """Show/hide an object and everything under it (render)."""
    fam = o.get('_fam')
    for c in family(o):
        c.hide_render = not on
        c.hide_viewport = not on


def scale(o, sx, sy=None, sz=None):
    """Set scale; hides the object when it collapses to nothing."""
    sy = sx if sy is None else sy
    sz = sx if sz is None else sz
    if min(abs(sx), abs(sy), abs(sz)) < 1e-3:
        show(o, False)
        return o
    show(o, True)
    o.scale = (sx, sy, sz)
    return o


def no_line(o):
    for c in family(o):
        for col in list(c.users_collection):
            col.objects.unlink(c)
        K.noline.objects.link(c)
    return o


def no_shadow(o):
    for c in family(o):
        c.visible_shadow = False
    return o


# ----------------------------------------------------------------- primitives (authoring space)
def box(w, h, d, mat, **kw):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
    bmesh.ops.scale(bm, vec=(w, h, d), verts=bm.verts)
    return _bm_obj('box', bm, mat, **kw)


def ball(r, mat, sx=1, sy=1, sz=1, seg=32, **kw):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r, matrix=Y_UP, calc_uvs=True)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    kw.setdefault('smooth', True)
    return _bm_obj('ball', bm, mat, **kw)


def cyl(r_top, r_bot, h, mat, seg=32, caps=True, **kw):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg, radius1=max(r_bot, 1e-4), radius2=max(r_top, 1e-4), depth=h, matrix=Y_UP, calc_uvs=True)
    o = _bm_obj('cyl', bm, mat, **kw)
    _smooth_sides(o)
    return o


def cone(r, h, mat, seg=32, **kw):
    return cyl(0.0, r, h, mat, seg, **kw)


def _smooth_sides(o, limit=math.radians(50)):
    me = o.data
    for p in me.polygons:
        p.use_smooth = True
    try:
        me.use_auto_smooth = True
        me.auto_smooth_angle = limit
    except AttributeError:
        mod = None
        try:
            with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
                bpy.ops.object.shade_smooth_by_angle(angle=limit)
        except Exception:
            pass


def capsule(r, length, mat, seg=24, **kw):
    """Capsule along Y, total height = length + 2r."""
    prof = []
    n = 8
    for i in range(n + 1):
        a = -PI / 2 + (PI / 2) * i / n
        prof.append((r * math.cos(a), -length / 2 + r * math.sin(a)))
    for i in range(n + 1):
        a = (PI / 2) * i / n
        prof.append((r * math.cos(a), length / 2 + r * math.sin(a)))
    return lathe(prof, mat, seg, **kw)


def lathe(profile, mat, seg=32, **kw):
    """Spin a profile [(radius, y), ...] (bottom to top) around the Y axis."""
    bm = bmesh.new()
    rings = []
    for r, y in profile:
        ring = []
        if r < 1e-5:
            ring = [bm.verts.new((0, y, 0))]
        else:
            for i in range(seg):
                a = 2 * PI * i / seg
                ring.append(bm.verts.new((r * math.cos(a), y, -r * math.sin(a))))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1:
                bm.faces.new((a[0], b[i], b[j]))
            elif len(b) == 1:
                bm.faces.new((a[i], b[0], a[j]))
            else:
                bm.faces.new((a[i], b[i], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    kw.setdefault('smooth', True)
    return _bm_obj('lathe', bm, mat, **kw)


def poly(points, mat, uv=None, **kw):
    """One flat face through 3D points (authoring space). uv: f(x,y,z)->(u,v)."""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in points]
    f = bm.faces.new(vs)
    if uv:
        lay = bm.loops.layers.uv.new('UVMap')
        for loop in f.loops:
            loop[lay].uv = uv(*loop.vert.co)
    return _bm_obj('poly', bm, mat, **kw)


def slab(pts2d, mat, z=0.0, uv_scale=None, **kw):
    """Flat outline in the XY plane at depth z (decals on the cutaway face). Handles concave shapes."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z)) for x, y in pts2d]
    f = bm.faces.new(vs)
    if f.normal.z < 0:
        f.normal_flip()
    if uv_scale:
        lay = bm.loops.layers.uv.new('UVMap')
        for loop in f.loops:
            loop[lay].uv = (loop.vert.co.x / uv_scale, loop.vert.co.y / uv_scale)
    return _bm_obj('slab', bm, mat, **kw)


def grid(x0, x1, z0, z1, y, mat, cell=2.0, hole=None, uv_scale=None, height=None, **kw):
    """Horizontal ground as a grid of quads (Freestyle hides lines behind small faces reliably,
    not behind huge ones). hole: f(x, z) -> True where there is no ground. height: f(x) -> y."""
    bm = bmesh.new()
    nx = max(1, round((x1 - x0) / cell))
    nz = max(1, round((z1 - z0) / cell))
    lay = bm.loops.layers.uv.new('UVMap') if uv_scale else None
    V = {}
    def v(i, j):
        if (i, j) not in V:
            x = x0 + (x1 - x0) * i / nx
            V[(i, j)] = bm.verts.new((x, height(x) if height else y, z0 + (z1 - z0) * j / nz))
        return V[(i, j)]
    for i in range(nx):
        for j in range(nz):
            cx = x0 + (x1 - x0) * (i + 0.5) / nx
            cz = z0 + (z1 - z0) * (j + 0.5) / nz
            if hole and hole(cx, cz):
                continue
            f = bm.faces.new((v(i, j + 1), v(i + 1, j + 1), v(i + 1, j), v(i, j)))
            if lay:
                for loop in f.loops:
                    loop[lay].uv = (loop.vert.co.x / uv_scale, loop.vert.co.z / uv_scale)
    return _bm_obj('grid', bm, mat, **kw)


def sheet(us, vs, to3d, mat, solid=None, uv=None, **kw):
    """A surface of small quads with shared corners (so it has ink lines only on its real edges and holes).
    us, vs: sorted breakpoints. to3d(u, v) -> (x, y, z). solid(uc, vc) -> False for holes. uv(u, v) -> (s, t)."""
    bm = bmesh.new()
    lay = bm.loops.layers.uv.new('UVMap') if uv else None
    V = {}
    def vert(i, j):
        if (i, j) not in V:
            V[(i, j)] = bm.verts.new(to3d(us[i], vs[j]))
        return V[(i, j)]
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            if solid and not solid((us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2):
                continue
            ids = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            f = bm.faces.new([vert(*q) for q in ids])
            if lay:
                for loop, q in zip(f.loops, ids):
                    loop[lay].uv = uv(us[q[0]], vs[q[1]])
    return _bm_obj('sheet', bm, mat, **kw)


def breaks(*spans, extra=()):
    """Breakpoints from (start, stop, step) spans plus extra values, sorted and unique."""
    out = set(round(v, 4) for v in extra)
    for a0, a1, st in spans:
        n = max(1, round((a1 - a0) / st))
        out.update(round(a0 + (a1 - a0) * i / n, 4) for i in range(n + 1))
    return sorted(out)


def dome(r, mat, sx=1, sy=1, sz=1, seg=32, **kw):
    """Half ball sitting on the ground, open underneath (bushes, mounds): its base gets an ink line."""
    n = 10
    prof = [(r * math.cos(PI / 2 * i / n), r * math.sin(PI / 2 * i / n)) for i in range(n + 1)]
    o = lathe(prof, mat, seg, **kw)
    o.scale = (sx, sy, sz)
    return o


def disc(r, mat, z=0.0, sx=1, sy=1, seg=20, wob=0.0, seed=1, **kw):
    """Flat pebble-like oval in the XY plane (a decal with its own ink border)."""
    rr = random.Random(seed)
    ph = rr.random() * 6
    pts = []
    for i in range(seg):
        a = 2 * PI * i / seg
        k = 1 + wob * math.sin(a * 3 + ph) + wob * 0.6 * math.sin(a * 5 + ph * 2)
        pts.append((r * sx * k * math.cos(a), r * sy * k * math.sin(a)))
    return slab(pts, mat, z, **kw)


def _catmull(pts, steps):
    """Sample a Catmull-Rom spline through pts (any dimension) at ~steps points."""
    if len(pts) < 3:
        return [tuple(p) for p in pts]
    P = [Vector(p) for p in pts]
    P = [P[0] + (P[0] - P[1])] + P + [P[-1] + (P[-1] - P[-2])]
    out = []
    segs = len(P) - 3
    per = max(2, steps // segs)
    for s in range(segs):
        p0, p1, p2, p3 = P[s:s + 4]
        for i in range(per):
            t = i / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return [tuple(v) for v in out]


def ribbon(pts2d, width, mat, z=0.0, steps=48, taper=False, **kw):
    """A drawn stroke: a smooth flat band following 2D points at depth z."""
    c = _catmull(pts2d, steps)
    bm = bmesh.new()
    L, Rr = [], []
    n = len(c)
    for i, (x, y) in enumerate(c):
        ax, ay = c[max(0, i - 1)]
        bx, by = c[min(n - 1, i + 1)]
        dx, dy = bx - ax, by - ay
        d = math.hypot(dx, dy) or 1
        w = width / 2 * ((1 - i / (n - 1) * 0.75) if taper else 1)
        nx, ny = -dy / d * w, dx / d * w
        L.append(bm.verts.new((x + nx, y + ny, z)))
        Rr.append(bm.verts.new((x - nx, y - ny, z)))
    for i in range(n - 1):
        bm.faces.new((L[i], Rr[i], Rr[i + 1], L[i + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _bm_obj('ribbon', bm, mat, **kw)
    o['_len'] = n - 1
    return o


def tube(pts3d, radius, mat, steps=24, seg=14, caps=True, **kw):
    """A smooth bent tube through 3D points (arms, legs, trunks, horns). radius: number or per-point list."""
    c = _catmull(pts3d, steps)
    n = len(c)
    if isinstance(radius, (int, float)):
        rad = [radius] * n
    else:
        rad = [radius[min(len(radius) - 1, int(i / (n - 1) * (len(radius) - 1) + 0.5))] for i in range(n)]
        # smooth interpolation of radii
        rad = []
        for i in range(n):
            f = i / (n - 1) * (len(radius) - 1)
            a = int(math.floor(f))
            b = min(len(radius) - 1, a + 1)
            rad.append(radius[a] + (radius[b] - radius[a]) * (f - a))
    bm = bmesh.new()
    rings = []
    up = Vector((0, 0, 1))
    prev_n = None
    for i in range(n):
        p = Vector(c[i])
        t = (Vector(c[min(n - 1, i + 1)]) - Vector(c[max(0, i - 1)])).normalized()
        nrm = prev_n - t * prev_n.dot(t) if prev_n is not None else up - t * up.dot(t)
        if nrm.length < 1e-4:
            nrm = Vector((1, 0, 0)) - t * t.x
        nrm.normalize()
        prev_n = nrm
        bn = t.cross(nrm)
        rings.append([bm.verts.new(p + (nrm * math.cos(2 * PI * k / seg) + bn * math.sin(2 * PI * k / seg)) * rad[i]) for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((a[k], a[j], b[j], b[k]))
    if caps:
        bm.faces.new(rings[0])
        bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _bm_obj('tube', bm, mat, **kw)
    _smooth_sides(o)
    return o


def join(*objs, name='joined'):
    """Merge meshes into one object (one silhouette, shared ink line)."""
    objs = [o for o in objs if o is not None]
    bm = bmesh.new()
    mats = []
    for o in objs:
        me = o.data
        idx = []
        for mm in me.materials:
            if mm not in mats:
                mats.append(mm)
            idx.append(mats.index(mm))
        tmp = bmesh.new()
        tmp.from_mesh(me)
        tmp.transform(o.matrix_basis)
        for f in tmp.faces:
            f.material_index = idx[f.material_index] if idx else 0
        tmp_me = bpy.data.meshes.new('tmp')
        tmp.to_mesh(tmp_me)
        tmp.free()
        bm.from_mesh(tmp_me)
        bpy.data.meshes.remove(tmp_me)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    line = objs[0].users_collection[0] is K.main
    out = _obj(name, me, None, line=line)
    for mm in mats:
        me.materials.append(mm)
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    return out


def subsurf(o, levels=2):
    m = o.modifiers.new('sub', 'SUBSURF')
    m.levels = m.render_levels = levels
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def rng(seed):
    r = random.Random(seed)
    return r.random


# ----------------------------------------------------------------- render
def render_still(path, t=None):
    K.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
