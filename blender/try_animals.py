# Animal line-up:  Blender -b -P blender/try_animals.py -- out/bl/lineup.jpg [t]
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import animals

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = os.path.abspath(argv[0] if argv else 'out/bl/lineup.jpg')
t = float(argv[1]) if len(argv) > 1 else 0.3
new_scene(samples=8, W=1920, H=1080)
at(box(60, 0.2, 20, toon('#9fd07a')), 0, -0.1, 0)
cast = [(animals.Beaver(), 'sit', -9.3, 0), (animals.Beaver(), 'walk', -6.4, 0), (animals.Beaver(), 'swim', -3.4, 0),
        (animals.Visitor('wolf'), 'walk', 0.2, 0), (animals.Visitor('wolf'), 'sniff', 3.8, 0),
        (animals.Visitor('bear'), 'walk', 8.2, 0), (animals.Visitor('bear'), 'swipe', 12.8, 0)]
for a, mode, x, z in cast:
    at(a.root, x, 0.02, z)
    a.pose(mode, t)
set_camera((1.8, 6.5, 36), (1.8, 1.6, 0), 21)
render_still(out)
