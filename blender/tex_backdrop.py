# Hand-drawn tileable textures for the backdrop -> blender/tex/bd_*.png   (run: .venv/bin/python blender/tex_backdrop.py)
# White background with sparse pen marks; materials multiply them with their colour.
import math
import os
import random

from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')
os.makedirs(OUT, exist_ok=True)
SS = 3


def _canvas(size):
    im = Image.new('RGB', (size * SS, size * SS), (255, 255, 255))
    return im, ImageDraw.Draw(im, 'RGBA')


def _save(im, name, size):
    im.resize((size, size), Image.LANCZOS).save(os.path.join(OUT, 'bd_' + name + '.png'))


def _stroke(d, pts, ink, width, size):
    """A round-capped polyline, drawn nine times so it wraps around the tile edges."""
    S = size * SS
    w = max(1, int(width * SS))
    for ox in (-S, 0, S):
        for oy in (-S, 0, S):
            q = [(x * SS + ox, y * SS + oy) for x, y in pts]
            d.line(q, fill=ink, width=w, joint='curve')
            for x, y in (q[0], q[-1]):
                d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=ink)


def rock(name='rock', size=512, seed=4, ink=(126, 96, 78, 200)):
    """Crag marks for the near mountains: slanted strokes that fork, and a few small chips."""
    im, d = _canvas(size)
    r = random.Random(seed)
    for _ in range(9):
        x, y = r.random() * size, r.random() * size
        L = 34 + 46 * r.random()
        a = math.pi / 2 + (r.random() - 0.5) * 0.9
        pts = [(x, y)]
        for i in range(3):
            a += (r.random() - 0.5) * 0.7
            x, y = x + math.cos(a) * L / 3, y + math.sin(a) * L / 3
            pts.append((x, y))
        _stroke(d, pts, ink, 4.2, size)
        if r.random() < 0.6:
            bx, by = pts[1]
            b = a + r.choice((-1, 1)) * (0.6 + 0.4 * r.random())
            _stroke(d, [(bx, by), (bx + math.cos(b) * L * 0.3, by + math.sin(b) * L * 0.3)], ink, 3.6, size)
    for _ in range(7):
        x, y = r.random() * size, r.random() * size
        s = 5 + 5 * r.random()
        _stroke(d, [(x - s, y), (x, y + s * 0.8), (x + s, y - s * 0.2)], ink, 3.4, size)
    _save(im, name, size)


def mud(name='mud', size=512, seed=6, ink=(150, 104, 60, 170)):
    """Mud-brick walls: short level dashes and a few brick outlines."""
    im, d = _canvas(size)
    r = random.Random(seed)
    for _ in range(26):
        x, y = r.random() * size, r.random() * size
        L = 16 + 26 * r.random()
        _stroke(d, [(x, y), (x + L, y + (r.random() - 0.5) * 3)], ink, 4.4, size)
    for _ in range(7):
        x, y = r.random() * size, r.random() * size
        w, h = 44 + 16 * r.random(), 20 + 6 * r.random()
        _stroke(d, [(x, y + h), (x, y), (x + w, y), (x + w, y + h * 0.6)], ink, 4.0, size)
    _save(im, name, size)


if __name__ == '__main__':
    rock()
    mud()
    print('backdrop textures ->', OUT)
