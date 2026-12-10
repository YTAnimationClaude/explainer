# timeline.py — timing helpers shared by every episode: easing, word cues, and the camera rig.
import json
import math

import kit


def clamp01(x):
    return min(1.0, max(0.0, x))


def lerp(a, b, k):
    return a + (b - a) * k


class ease:
    lin = staticmethod(lambda x: x)
    in_ = staticmethod(lambda x: x * x * x)
    out = staticmethod(lambda x: 1 - (1 - x) ** 3)
    inOut = staticmethod(lambda x: 4 * x * x * x if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2)
    outBack = staticmethod(lambda x: 1 + 2.70158 * (x - 1) ** 3 + 1.70158 * (x - 1) ** 2)

    @staticmethod
    def outBounce(x):
        n, d = 7.5625, 2.75
        if x < 1 / d:
            return n * x * x
        if x < 2 / d:
            x -= 1.5 / d
            return n * x * x + 0.75
        if x < 2.5 / d:
            x -= 2.25 / d
            return n * x * x + 0.9375
        x -= 2.625 / d
        return n * x * x + 0.984375


def ramp(t, t0, dur, e=ease.inOut):
    """0 -> 1 starting at t0 over dur seconds."""
    return e(clamp01((t - t0) / dur))


def pop(t, t0, dur=0.38):
    """0 -> 1 with an overshoot: things pop in."""
    return 0.0 if t < t0 else ease.outBack(clamp01((t - t0) / dur))


def win(t, t0, t1, fin=0.25, fout=0.25):
    """1 inside [t0, t1], easing in and out at the edges."""
    return min(ramp(t, t0, fin, ease.out), 1 - ramp(t, t1 - fout, fout, ease.in_))


def pop_win(t, t0, t1, d=0.38):
    """pop in at t0, shrink out at t1"""
    return pop(t, t0, d) if t < t1 else 1 - ramp(t, t1, 0.22, ease.in_)


def load_timing(path):
    """Returns (T, duration). T('hook') = line start; T('hook', 'ice') = when that word is spoken."""
    timing = json.load(open(path))
    by_id = {l['id']: l for l in timing['lines']}

    def T(line, word=None, nth=0):
        l = by_id[line]
        if not word:
            return l['start']
        hits = [w for w in l['words'] if w['w'].startswith(word.lower())]
        if not hits:
            raise KeyError(f'no word "{word}" in {line}')
        return hits[min(nth, len(hits) - 1)]['start']
    return T, timing['duration']


class CameraRig:
    """Camera keys: each key eases the camera to a shot (p, l, fov) starting at `at` over `dur` seconds."""

    def __init__(self):
        self.keys = []

    def key(self, at, dur, shot):
        self.keys.append(dict(at=at, dur=dur, p=shot[0], l=shot[1], fov=shot[2]))
        self.keys.sort(key=lambda k: k['at'])

    def sample(self, t):
        K = self.keys
        p, l, fov = list(K[0]['p']), list(K[0]['l']), K[0]['fov']
        for k in K[1:]:
            if t < k['at']:
                break
            e = ease.inOut(clamp01((t - k['at']) / (k['dur'] or 1.2)))
            p = [lerp(p[i], k['p'][i], e) for i in range(3)]
            l = [lerp(l[i], k['l'][i], e) for i in range(3)]
            fov = lerp(fov, k['fov'], e)
        # No idle sway: a held shot must render identically frame after frame, otherwise the ink lines
        # are re-solved every frame and shimmer. Life comes from the animation, clouds and camera moves.
        return p, l, fov

    def apply(self, t):
        p, l, fov = self.sample(t)
        kit.set_camera(p, l, fov)
        return p, l, fov
