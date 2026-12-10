# Flicker check for rendered frames: counts pixels that change for one frame and change back (A -> B -> A).
#   .venv/bin/python tools/flicker_check.py episodes/<ep>/build/bl <out_dir> <first_frame> <last_frame> <seconds,to,map>
# Prints a count per second (held shots should be near zero apart from real motion) and writes
# sec_NNN.jpg heat maps (magenta = flickering pixels) for the listed seconds. Camera moves always score high.
import sys, os, numpy as np
from PIL import Image
d, out = sys.argv[1], sys.argv[2]
a0, a1 = int(sys.argv[3]), int(sys.argv[4])
os.makedirs(out, exist_ok=True)
def load(i):
    im = Image.open(f'{d}/f_{i:05d}.jpg'); im.draft('L', (540, 960)); return np.asarray(im.convert('L'), dtype=np.int16)
a, b = load(a0), load(a0 + 1)
per_sec = {}; heat = {}
for i in range(a0 + 2, a1):
    c = load(i)
    f = np.minimum(abs(a - b), abs(b - c)) - abs(a - c) * 2
    f = np.clip(f, 0, None)
    f[f < 24] = 0
    s = (i - 1) // 30
    per_sec[s] = per_sec.get(s, 0) + float((f > 0).sum())
    heat[s] = heat.get(s, 0) + (f > 0)
    a, b = b, c
worst = sorted(per_sec.items(), key=lambda kv: -kv[1])
print('flicker pixels per second (540x960), all seconds:')
print(' '.join(f'{s}:{int(v)}' for s, v in sorted(per_sec.items())))
want = [int(x) for x in sys.argv[5].split(',')]
for s, v in [(s, per_sec[s]) for s in want if s in per_sec]:
    base = Image.open(f'{d}/f_{s * 30 + 15:05d}.jpg').convert('RGB').resize(heat[s].shape[::-1])
    arr = np.asarray(base).copy(); m = heat[s] > 0
    # dilate so the marks are visible
    mm = m.copy()
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            mm |= np.roll(np.roll(m, dx, 1), dy, 0)
    arr[mm] = (arr[mm] * 0.2 + np.array([255, 0, 255]) * 0.8).astype(np.uint8)
    Image.fromarray(arr).save(f'{out}/sec_{s:03d}.jpg', quality=85)
print('worst:', worst[:8])
