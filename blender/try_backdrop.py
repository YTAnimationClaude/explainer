# Backdrop look test:  Blender -b -P blender/try_backdrop.py [-- shot,shot,...]
# Renders every shot in base.SHOTS to out/bl/bd_<shot>.jpg, plus a night variant (bd_night.jpg).
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from base import *
import backdrop

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
only = argv[0].split(',') if argv else None

new_scene()
t0 = time.time()
build_base()
bd = backdrop.build_backdrop()
backdrop.dress_soil()
print('bd built in', round(time.time() - t0, 2), 's,', len(bpy.data.objects), 'objects')

# grey stand-ins for the action
grey = toon('#b9b6b0')
dome_standin = at(lathe([(6.3, 0.0), (6.1, 2.5), (5.4, 5.2), (4.2, 7.8), (2.6, 10.0), (0.9, 11.4), (0.0, 11.7)], grey, seg=28), 0, 0.01, CUT - 6.3)
at(box(12.5, 0.5, 6.5, grey), -14.6, 0.25, 1.7)
NO_DOME = ('hook', 'hook2')      # the episode opens on the bare pit

EXTRA = dict(
    hook2=cam(-0.2, -1.4, 9.2, 26, 0.1),
    qanat=cam(-24, 7.5, 52, 11),
    low=cam(0.4, -2.6, 9.5, 12),
)
shots = dict(SHOTS, **EXTRA)
for name, shot in shots.items():
    if only and name not in only:
        continue
    show(dome_standin, name not in NO_DOME)
    t = time.time()
    still(f'out/bl/bd_{name}.jpg', shot)
    print(f'bd {name}: {time.time() - t:.2f} s')

if not only or 'night' in only:
    tint('#7d92dc', 0.62)
    sky('#0f1a3e', '#34477f')
    show(bd['stars'], True)
    bd['sun'].location[1] = -60
    show(dome_standin, True)
    bd['moon'].location[0], bd['moon'].location[1] = -30, 96
    t = time.time()
    still('out/bl/bd_night.jpg', 'wide')
    print(f'bd night: {time.time() - t:.2f} s')
