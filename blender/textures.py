# Hand-drawn tileable textures -> blender/tex/*.png   (run: .venv/bin/python blender/textures.py)
import math, os, random
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')
os.makedirs(OUT, exist_ok=True)
SS = 3  # supersample for smooth pen strokes


def canvas(size, base):
    im = Image.new('RGB', (size * SS, size * SS), tuple(base[:3]))  # RGB canvas so RGBA fills blend
    return im, ImageDraw.Draw(im, 'RGBA')


def save(im, name, size):
    im.resize((size, size), Image.LANCZOS).convert('RGB').save(os.path.join(OUT, name + '.png'))


def wrap(size):
    s = size * SS
    return [(ox, oy) for ox in (-s, 0, s) for oy in (-s, 0, s)]


def marks(name, base, ink, seed, size=512, count=120, ring=0.4, length=9, vertical=True, width=2.6, fill=(0, 0, 0, 0)):
    """short pen dashes and little oval rings"""
    im, d = canvas(size, base)
    r = random.Random(seed)
    U = size / 256
    for _ in range(count):
        x, y = r.random() * size * SS, r.random() * size * SS
        a = (math.pi / 2 if vertical else 0) + (r.random() - 0.5) * 0.8
        L = length * (0.6 + r.random() * 0.8) * SS * U
        w = (3 + r.random() * 3.5) * SS * U
        width_px = width * U
        is_ring = r.random() < ring
        for ox, oy in wrap(size):
            if is_ring:
                box = [x + ox - w, y + oy - w * 0.62, x + ox + w, y + oy + w * 0.62]
                d.ellipse(box, fill=fill, outline=ink, width=int(width_px * SS))
            else:
                p0 = (x + ox - math.cos(a) * L / 2, y + oy - math.sin(a) * L / 2)
                p1 = (x + ox + math.cos(a) * L / 2, y + oy + math.sin(a) * L / 2)
                d.line([p0, p1], fill=ink, width=int(width_px * SS))
                for p in (p0, p1):
                    d.ellipse([p[0] - width_px * SS / 2, p[1] - width_px * SS / 2, p[0] + width_px * SS / 2, p[1] + width_px * SS / 2], fill=ink)
    save(im, name, size)


def flecks(name, base, seed, size=512, count=90):
    """soft mottled earth"""
    im, d = canvas(size, base)
    r = random.Random(seed)
    for _ in range(count):
        x, y = r.random() * size * SS, r.random() * size * SS
        w = (3 + r.random() * 6) * SS * size / 256
        h = w * (0.7 + r.random() * 0.6)
        col = (255, 225, 190, 40) if r.random() < 0.55 else (60, 25, 5, 34)
        for ox, oy in wrap(size):
            d.rounded_rectangle([x + ox, y + oy, x + ox + w, y + oy + h], radius=w * 0.25, fill=col)
    save(im, name, size)


def bricks(name, seed, size=512, cols=4, rows=4, line=(120, 80, 45, 110)):
    im, d = canvas(size, (240, 237, 230, 255))
    r = random.Random(seed)
    bw, bh = size * SS / cols, size * SS / rows
    for j in range(rows):
        for i in range(-1, cols + 1):
            x = i * bw + (bw / 2 if j % 2 else 0)
            v = 226 + int(r.random() * 28)
            d.rectangle([x, j * bh, x + bw, (j + 1) * bh], fill=(v, v - 3, v - 9, 255), outline=line, width=int(2.4 * SS))
    save(im, name, size)


def streaks(name, seed, size=512, base=224, n=5):
    """diagonal light bands for water / glass; near-white so the material colour shows"""
    im, d = canvas(size, (base, base, base, 255))
    r = random.Random(seed)
    for _ in range(n):
        x, y = r.random() * size * SS, r.random() * size * SS
        w, L = (10 + r.random() * 16) * SS, (90 + r.random() * 110) * SS
        for ox, oy in wrap(size):
            d.polygon([(x + ox, y + oy), (x + ox + w, y + oy), (x + ox + w - L * 0.55, y + oy + L), (x + ox - L * 0.55, y + oy + L)], fill=(255, 255, 255, 255))
    save(im, name, size)


def ice(name, top, bot, seed, shine=True, size=256):
    im, d = canvas(size, (0, 0, 0, 255))
    S = size * SS
    for y in range(S):
        k = y / (S - 1)
        d.line([(0, y), (S, y)], fill=tuple(int(top[i] * (1 - k) + bot[i] * k) for i in range(3)) + (255,))
    r = random.Random(seed)
    m = 0.09 * S
    d.rounded_rectangle([m, m, S - m, S - m], radius=0.04 * S, outline=(90, 165, 220, 100), width=int(0.035 * S))
    if shine:
        def para(x, y, w, L):
            d.polygon([(x, y), (x + w, y), (x + w - L * 0.5, y + L), (x - L * 0.5, y + L)], fill=(255, 255, 255, 215))
        x0 = (0.40 + r.random() * 0.2) * S
        para(x0, 0.16 * S, 0.10 * S, 0.44 * S)
        para(x0 + 0.19 * S, 0.16 * S, 0.045 * S, 0.31 * S)
        for _ in range(3):
            cx, cy, rr = (0.17 + r.random() * 0.25) * S, (0.62 + r.random() * 0.22) * S, (0.018 + r.random() * 0.02) * S
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(255, 255, 255, 190))
    save(im, name, size)


if __name__ == '__main__':
    marks('sand', (255, 255, 255, 255), (214, 170, 90, 130), 4, count=34, ring=0.1, length=7, vertical=False, width=2.2)
    flecks('soil', (255, 255, 255, 255), 3)
    for i, seed in enumerate((11, 12, 14)):
        marks(('pit_back', 'pit_side', 'pit_floor')[i], (255, 255, 255, 255), (94, 58, 32, 235), seed, count=75, ring=0.5, length=7, width=2.4, fill=(94, 58, 32, 70))
    bricks('bricks', 5)
    streaks('streaks', 3)
    marks('straw', (255, 255, 255, 255), (170, 120, 30, 150), 8, count=70, ring=0, length=18, vertical=False, width=2.2)
    ice('ice_front', (216, 242, 254), (180, 225, 248), 1)
    ice('ice_front2', (216, 242, 254), (180, 225, 248), 2)
    ice('ice_side', (191, 229, 250), (157, 210, 241), 3)
    ice('ice_top', (245, 252, 255), (230, 246, 254), 4, shine=False)
    # episode 002: grass, the stick weave of the lodge and dam, and the mud plaster
    marks('grass', (255, 255, 255, 255), (96, 150, 70, 120), 21, count=60, ring=0.0, length=6, vertical=True, width=2.2)
    marks('sticks', (255, 255, 255, 255), (70, 40, 20, 150), 22, count=46, ring=0.12, length=34, vertical=False, width=2.4, fill=(255, 230, 190, 90))
    flecks('plaster', (255, 255, 255, 255), 23, count=120)
    print('textures ->', OUT)
