# look test: /Applications/Blender.app/Contents/MacOS/Blender -b -P blender/lookdev.py
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from base import *

new_scene()
build_base()
for i in range(3):
    at(box(1.8, 1.16, 1.46, [toon('#ffffff', tex=TEX('ice_side'), flat=True)]), -1.95 + i * 1.95, -3.9, 4.9)
for x in (-8, -3, 2, 7):
    at(dome(1.8, toon(C['shrub']), 1.2, 0.86, 0.9), x, 0, -9)
t = time.time()
still('out/bl/lookdev.jpg', 'hook')
still('out/bl/lookdev2.jpg', 'dome')
print('render 2 stills', round(time.time() - t, 2))
