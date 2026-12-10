# run.py — render an episode's picture frames with Blender (captions are composited afterwards).
#   Blender -b -P blender/run.py -- 001-desert-ice --stills 0.6,3.9        stills -> out/bl/<ep>-<t>.jpg
#   Blender -b -P blender/run.py -- 001-desert-ice --from 0 --to 300        frames [from, to) -> episodes/<ep>/build/bl/f_00000.jpg
#   Blender -b -P blender/run.py -- 001-desert-ice --camera                 write build/camera.json only
# Options: --samples N (anti-aliasing samples, default 16), --scale P (resolution percent, default 100)
import importlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import kit  # noqa: E402
from timeline import load_timing  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ep = argv[0]
opt = lambda name, default=None: argv[argv.index('--' + name) + 1] if '--' + name in argv else default
FPS = 30

build_dir = os.path.join(ROOT, 'episodes', ep, 'build')
T, duration = load_timing(os.path.join(build_dir, 'timing.json'))
frames = round(duration * FPS)

kit.new_scene(samples=int(opt('samples', 16)))
kit.K.scene.render.resolution_percentage = int(opt('scale', 100))
mod = importlib.import_module('ep' + ep.split('-')[0])
t0 = time.time()
update, rig = mod.build(T, duration)
print(f'[run] built in {time.time() - t0:.1f}s, {frames} frames')

# the camera path is the single source of truth: the caption overlay reads it from here
cam_path = os.path.join(build_dir, 'camera.json')
with open(cam_path, 'w') as f:
    json.dump({'fps': FPS, 'frames': [[round(v, 4) for v in (*p, *l, fov)] for p, l, fov in (rig.sample(i / FPS) for i in range(frames + 1))]}, f)

if '--camera' in argv:
    print('[run] wrote', cam_path)
elif opt('stills'):
    os.makedirs(os.path.join(ROOT, 'out', 'bl'), exist_ok=True)
    for s in opt('stills').split(','):
        t = float(s)
        t1 = time.time()
        update(t)
        out = os.path.join(ROOT, 'out', 'bl', f'{ep}-{t:06.2f}.jpg')
        kit.render_still(out)
        print(f'[run] still {t:.2f}s in {time.time() - t1:.1f}s')
else:
    a, b = int(opt('from', 0)), min(frames, int(opt('to', frames)))
    out_dir = opt('out') or os.path.join(build_dir, 'bl')
    os.makedirs(out_dir, exist_ok=True)
    t1 = time.time()
    for i in range(a, b):
        out = os.path.join(out_dir, f'f_{i:05d}.jpg')
        if os.path.exists(out) and '--force' not in argv:
            continue
        update(i / FPS)
        kit.render_still(out)
        if (i - a) % 30 == 0:
            done = i - a + 1
            print(f'[run] frame {i} ({done}/{b - a})  {(time.time() - t1) / done:.2f} s/frame', flush=True)
    print(f'[run] frames {a}..{b} done in {time.time() - t1:.0f}s')
