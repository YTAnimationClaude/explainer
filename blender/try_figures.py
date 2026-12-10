# Figure tests:  /Applications/Blender.app/Contents/MacOS/Blender -b -P blender/try_figures.py [-- only,names]
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from base import *
import figures

ONLY = None
if '--' in sys.argv:
    ONLY = [s for s in ','.join(sys.argv[sys.argv.index('--') + 1:]).split(',') if s]

new_scene()
build_base()
for x in (-8, -3, 2, 7):
    at(dome(1.8, toon(C['shrub']), 1.2, 0.86, 0.9), x, 0, -9)

MAN_AT = (-4.4, 0.0, 4.3)
MAN_YAW = 0.85
man = figures.make_man()
goat = figures.make_goat() if hasattr(figures, 'make_goat') else None


def trough(w, h, d, wall=0.12, mud=0.15):
    """A hollow stand-in trough (origin at its centre): four walls, a floor and a mud surface `mud` below the rim."""
    m = toon(C['mudOut'])
    parts = [at(box(w, h, wall, m), 0, 0, d / 2 - wall / 2), at(box(w, h, wall, m), 0, 0, -d / 2 + wall / 2),
             at(box(wall, h, d, m), w / 2 - wall / 2, 0, 0), at(box(wall, h, d, m), -w / 2 + wall / 2, 0, 0),
             at(box(w - wall, 0.04, d - wall, toon(C['mudIn'])), 0, h / 2 - mud, 0)]
    return group(*parts, name='trough')


trough_a = trough(1.5, 1.1, 1.5)                       # stand-in trough for the close stir shot (rim at y = 1.1)
trough_b = at(trough(3.5, 0.75, 1.9), 11.6, 0.72, 3.4)  # the mix-shot trough (rim at y = 1.095)
show(trough_a, False)


def place_man(x, z, yaw):
    man.root.location = (x, 0, z)
    man.root.rotation_euler = (0, yaw, 0)


def fwd(yaw):
    return (math.sin(yaw), 0.0, math.cos(yaw))


def look(target, width, tilt=14, around=0.0):
    """Camera aimed at `target`, seeing `width` units across, `tilt` degrees above, swung `around` radians about y
    (0 = straight from +z)."""
    half_w = math.tan(math.radians(FOV / 2)) * 1080 / 1920
    d = width / 2 / half_w
    tr = math.radians(tilt)
    h = math.cos(tr) * d
    set_camera((target[0] + math.sin(around) * h, target[1] + math.sin(tr) * d, target[2] + math.cos(around) * h), target, FOV)


times = []


def snap(name, shot=None):
    if ONLY and not any(name.startswith(o) for o in ONLY):
        return False
    if shot is not None:
        set_camera(*(SHOTS[shot] if isinstance(shot, str) else shot))
    t0 = time.time()
    render_still(os.path.abspath(f'out/bl/fig_{name}.jpg'))
    times.append(time.time() - t0)
    return True


place_man(*MAN_AT[::2], MAN_YAW)
if goat:
    goat.root.location = (15.7, 0, 3.6)
    goat.pose(0.0, 0.0)
mx, _, mz = MAN_AT
f = fwd(MAN_YAW)

# 1. the hook shot, three moments of the dig
for i, u in enumerate((0.0, 0.26, 0.70)):
    man.pose('dig', u * man.DIG_T)
    snap(f'hook_dig{i}', 'hook')

# 2. close front view, idle
man.pose('idle', 0.4)
look((mx, 1.3, mz), 3.3, tilt=8, around=MAN_YAW)
snap('idle_front')
look((mx, 1.3, mz), 3.3, tilt=12, around=MAN_YAW - 0.8)
snap('idle_34')
look((mx, 1.3, mz), 3.3, tilt=12, around=MAN_YAW + 1.57)
snap('idle_side')
look((mx, 1.3, mz), 3.3, tilt=12, around=MAN_YAW + 2.6)
snap('idle_back')
look((mx, 1.95, mz), 1.25, tilt=6, around=MAN_YAW - 0.25)
snap('face')

# 3. close 3/4 view of the dig (same side the hook shot sees him from), four moments
for i, u in enumerate((0.0, 0.26, 0.46, 0.70)):
    man.pose('dig', u * man.DIG_T)
    look((mx + f[0] * 0.6, 1.0, mz + f[2] * 0.6), 4.4, tilt=22, around=0.15)
    snap(f'dig34_{i}')
man.pose('dig', 0.26 * man.DIG_T)
look((mx + f[0] * 0.6, 1.0, mz + f[2] * 0.6), 4.4, tilt=12, around=MAN_YAW + 1.57)
snap('dig_side')

# 4. stir next to a stand-in trough
show(trough_a, True)
trough_a.location = (mx + f[0] * 1.9, 0.55, mz + f[2] * 1.9)
trough_a.rotation_euler = (0, MAN_YAW, 0)
man.mud_y = 0.97      # top of the stand-in mud
for i, u in enumerate((0.0, 0.5)):
    man.pose('stir', u * man.STIR_T)
    look((mx + f[0] * 0.8, 1.1, mz + f[2] * 0.8), 4.6, tilt=20, around=0.15)
    snap(f'stir{i}')
show(trough_a, False)

# 5. walk (two moments) and cheer
for i, u in enumerate((0.0, 0.25)):
    man.pose('walk', u * man.WALK_T)
    look((mx, 1.25, mz), 3.6, tilt=12, around=MAN_YAW - 1.0)
    snap(f'walk{i}')
for i, tt in enumerate((0.0, 0.27)):
    man.pose('cheer', tt)
    look((mx, 1.5, mz), 4.0, tilt=10, around=MAN_YAW - 0.3)
    snap(f'cheer{i}')

# 6. the mix shot: man stirring the trough, goat beside it
place_man(8.7, 4.0, PI / 2)
man.mud_y = 0.965
man.pose('stir', 0.3)
if goat:
    goat.pose(0.2, 0.0)
snap('mix', 'mix')
if goat:
    look((15.7, 1.1, 3.6), 4.2, tilt=12, around=0.25)
    snap('goat')
    goat.pose(0.12, 1.0)
    snap('goat_hop')
    look((15.7, 1.1, 3.6), 4.2, tilt=12, around=-0.9)
    goat.pose(0.2, 0.0)
    snap('goat_front')

# 7. measurements (root space: x = his left, y = up, z = the way he faces)
def extent(root):
    bpy.context.view_layer.update()
    inv = root.matrix_world.inverted()
    lo, hi = [1e9] * 3, [-1e9] * 3
    for o in family(root):
        if o.type != 'MESH' or o.matrix_world.to_scale().length < 0.01:
            continue
        m = inv @ o.matrix_world
        for v in o.data.vertices:
            c = m @ v.co
            for i in range(3):
                lo[i], hi[i] = min(lo[i], c[i]), max(hi[i], c[i])
    return ' '.join('%s %.2f..%.2f' % (a, lo[i], hi[i]) for i, a in enumerate('xyz'))


fmt = lambda v: '(%.2f, %.2f, %.2f)' % tuple(v)
man.pose('idle', 0.0)
print('fig measure man idle:', extent(man.root))
for u in (0.0, 0.26, 0.46, 0.70):
    man.pose('dig', u * man.DIG_T)
    i = man.info
    print('fig measure dig u=%.2f: blade tip %s  hands R %s L %s  stretch %.2f' % (u, fmt(i['tip']), fmt(i['hands']['R']), fmt(i['hands']['L']), i['stretch']))
for u in (0.0, 0.25, 0.5, 0.75):
    man.pose('stir', u * man.STIR_T)
    i = man.info
    print('fig measure stir u=%.2f: blade tip %s  hands R %s L %s  stretch %.2f' % (u, fmt(i['tip']), fmt(i['hands']['R']), fmt(i['hands']['L']), i['stretch']))
if goat:
    goat.pose(0.0, 0.0)
    print('fig measure goat:', extent(goat.root))

# 7. cost and leak check
n0 = len(bpy.data.meshes)
t0 = time.time()
worst = 0.0
for i in range(200):
    for mode in ('idle', 'dig', 'stir', 'walk', 'cheer'):
        man.pose(mode, i * 0.0173)
        if mode in ('dig', 'stir'):
            worst = max(worst, man.info['stretch'])
    if goat:
        goat.pose(i * 0.0173, (i % 20) / 19)
dt = (time.time() - t0) / 200
print('fig pose: %.2f ms for all five man poses + goat; meshes %d -> %d; worst arm stretch %.3f' % (dt * 1000, n0, len(bpy.data.meshes), worst))
if times:
    print('fig render: %d stills, %.2f s each (max %.2f)' % (len(times), sum(times) / len(times), max(times)))
