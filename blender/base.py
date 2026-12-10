# base.py — the shared stage for episode 001: palette, ground, cutaway soil face, the pit, and the camera rig.
# Authoring space: x right, y up, z toward the camera. The cutaway plane is z = CUT; the camera looks from +z.
import math
import os

from kit import *

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = lambda n: os.path.join(HERE, 'tex', n + '.png')
CUT = 6.0
FOV = 48

C = dict(
    sand='#f6dfa2', sandDark='#e8c680', wood='#c08752',
    soil='#99603b', deep='#875231', pitBack='#b88252', pitSide='#a57045', pitFloor='#c18e5a',
    pebble=['#cdbfae', '#b9aa99', '#ddd1c1'], crack='#4b2d1b',
    water='#86cdf2', iceWhite='#eaf8ff',
    mudOut='#b9834f', mudIn='#b17a45', mudCut='#c4905a', sarOut='#f0dbb6', sarIn='#d9bd92', sarCut='#f6e6c6',
    robe='#5b8fd6', skin='#f0c49a', turban='#fdf8ec', dark='#4a3122', red='#d9573f', belt='#5a3b26', blush='#f2998a',
    rock='#c9b196', snow='#ffffff', shrub='#78b858', shrub2='#6aac4e', shrubFar='#97cb77', palm='#62b050', trunk='#b0733f', house='#ecc38a',
    goat='#f7efe2', horn='#8c6f4c', straw='#f0cf62', wall='#e3c595', tunnel='#5d3f28', aquifer='#9bd3ef',
)


def surf(x):
    """Ground height: flat at 0, rising to a plateau at 10 toward the mountains on the far left."""
    return 0.0 if x >= -26 else ((-26 - x) * (10 / 44) if x >= -70 else 10.0)


def tun(x):
    """Height of the qanat tunnel at x (it runs from x=-73 down to x=-27.3)."""
    return 0.1 + (-27.3 - x) * 0.06


def cam(cx, cy, w, tilt=20, side=0.0):
    """A shot: look at (cx, cy) on the cutaway plane, seeing `w` units across, from `tilt` degrees above."""
    half_w = math.tan(math.radians(FOV / 2)) * 1080 / 1920
    d = w / 2 / half_w
    tr = math.radians(tilt)
    return ((cx + side * d, cy + math.sin(tr) * d, CUT + math.cos(tr) * d), (cx, cy, CUT), FOV)


def build_base():
    """Ground with the pit cut out, the cutaway soil face, and the pit walls. Returns handles."""
    xs = breaks((-340, -110, 23), (-110, 44, 2), (44, 260, 24), extra=(-3, 3, -26, -70))
    zs = breaks((-200, -30, 10), (-30, CUT, 2), extra=(2.5,))
    in_pit = lambda x, z: abs(x) < 3 and z > 2.5
    ground = sheet(xs, zs, lambda x, z: (x, surf(x), z), toon(C['sand'], tex=TEX('sand')),
                   solid=lambda x, z: not in_pit(x, z), uv=lambda x, z: (x / 9, z / 9))
    YB = -60.0
    v_pit = (-4.5 - YB) / (0 - YB)
    vs = breaks((0, 1, 0.04), extra=(v_pit,))
    face = sheet(xs, vs, lambda x, v: (x, YB + (surf(x) - YB) * v, CUT), toon(C['soil'], tex=TEX('soil'), flat=True),
                 solid=lambda x, v: not (abs(x) < 3 and v > v_pit), uv=lambda x, v: (x / 8, (YB + (surf(x) - YB) * v) / 8))
    wall = lambda pts, col, tex, uv: poly(pts, toon(C[col], tex=TEX(tex)), uv=uv)
    pit = group(
        wall([(-3, -4.5, 2.5), (3, -4.5, 2.5), (3, 0, 2.5), (-3, 0, 2.5)], 'pitBack', 'pit_back', lambda x, y, z: (x / 5, y / 5)),
        wall([(-3, -4.5, CUT), (-3, -4.5, 2.5), (-3, 0, 2.5), (-3, 0, CUT)], 'pitSide', 'pit_side', lambda x, y, z: (z / 5, y / 5)),
        wall([(3, -4.5, 2.5), (3, -4.5, CUT), (3, 0, CUT), (3, 0, 2.5)], 'pitSide', 'pit_side', lambda x, y, z: (z / 5, y / 5)),
        wall([(-3, -4.5, CUT), (3, -4.5, CUT), (3, -4.5, 2.5), (-3, -4.5, 2.5)], 'pitFloor', 'pit_floor', lambda x, y, z: (x / 5, z / 5)),
        name='pit')
    return dict(ground=ground, face=face, pit=pit)


# a few reference shots for look tests
SHOTS = dict(
    hook=cam(-0.9, -1.0, 9.6, 30, 0.2),
    dome=cam(0, 4.4, 17.5, 16),
    wide=cam(0.5, 6.4, 26, 12),
    mix=cam(12.3, 1.5, 10.4, 22),
    pools=cam(-14.6, 4.2, 16.5, 28),
    tunnel=cam(-40, 8.0, 25, 12),
    mountains=cam(-64, 11.5, 29, 10),
    payoff=cam(-7, 6.0, 38, 12),
)


def still(path, shot):
    set_camera(*(SHOTS[shot] if isinstance(shot, str) else shot))
    render_still(os.path.abspath(path))
