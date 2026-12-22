"""640x360 backgrounds. Every layer is painted from palette ramps; feet stand at y=250."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from px import *  # noqa: E402,F403
from px import _hash, _sh  # noqa: E402

W, H = 640, 360
BGS = {}


def bg(fn):
    BGS[fn.__name__] = fn
    return fn


def new():
    return Canvas(W, H)


# ------------------------------------------------------------------ generic layers
def sky(c, ramp, cx, cy, rx, ry, top=0.0, wob=0.5, seed=1, lo=0.0, hi=5.0, y1=H):
    """Radial glow at (cx, cy) falling off into bands, broken up by stretched noise."""
    d = np.hypot((c.X - cx) / rx, (c.Y - cy) / ry)
    v = hi - d * (hi - lo) + (fbm(c.X * 0.35, c.Y * 1.6, 26, seed) - 0.5) * wob * 2
    c.bands(np.clip(v, lo, hi), ramp, c.Y < y1, 0.5)


def ridge(c, ramp, y, amp, scale, seed, lev=2, lit=True, y1=H, jag=0.0, tex=None, fade=None):
    """A band of hills/mountains with a lit upper-left edge."""
    x = np.arange(W)
    h = y - (fbm(x, 0 * x, scale, seed, 4) - 0.5) * 2 * amp
    if jag:
        h = h + (np.abs(((x * 0.9 + 7 * noise(x, 0 * x, 9, seed + 4)) % 14) - 7) - 3.5) * jag
    m = (c.Y >= h[None, :]) & (c.Y < y1)
    L = np.full((H, W), lev)
    if tex is not None:
        L = np.clip(lev + tex(c.X, c.Y - h[None, :]), 0, 5).astype(int)
    c.fill(m, ramp, L)
    if lit:
        sl = np.gradient(h)
        t = (c.Y - h[None, :] < 1.5 + 1.5 * (sl[None, :] < 0)) & m
        c.lev[t] = np.minimum(c.lev[t] + 1, 5)
    if fade:
        f = m & (c.Y > y1 - fade)
        v = lev + (c.Y - (y1 - fade)) / fade * 2.0
        c.bands(np.clip(v, 0, 5), ramp, f)
    return h


def haze(c, ramp, y0, y1, lev, dens=0.5, seed=3, scale=40):
    """Dithered mist: pixels are replaced with a light level where stretched noise and a soft band allow."""
    t = 1 - np.abs((c.Y - (y0 + y1) / 2) / ((y1 - y0) / 2))
    n = fbm(c.X * 0.4, c.Y * 2.2, scale, seed)
    v = np.clip(t, 0, 1) * 0.9 + (n - 0.5) * 1.6
    B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    m = v * dens * 2 > 0.35 + B[c.Y % 4, c.X % 4] * 0.5
    m &= (c.Y >= y0) & (c.Y < y1)
    c.fill(m, ramp, lev)


def ground(c, ramp, y=232, seed=5, base=3, tex="earth", edge=True, wav=3):
    """The stage: a lit lip at the back, then rows of perspective-stretched texture darkening to the front."""
    x = np.arange(W)
    h = y + np.round((noise(x, 0 * x, 34, seed) - 0.5) * wav * 2 + (noise(x, 0 * x, 7, seed + 1) - 0.5) * 2)
    m = c.Y >= h[None, :]
    z = (c.Y - y + 6.0)
    px_, py = (c.X - W / 2) / np.maximum(z * 0.035 + 0.6, 0.2), 420.0 / np.maximum(z + 14, 4)
    n = fbm(px_ + 300, py * 9, 9, seed + 2, 3)
    v = base + 0.9 - z / 55.0 + (n - 0.5) * 3.2
    v -= np.abs(c.X - W / 2) / W * 1.6
    # pool of light where the fighters stand
    v += 0.9 * np.exp(-((c.Y - 254) / 16.0) ** 2)
    c.bands(np.clip(v, 0, 5), ramp, m, 0.35)
    if edge:
        t = m & (c.Y < h[None, :] + 2)
        c.fill(t, ramp, 5)
        t = m & (c.Y >= h[None, :] + 2) & (c.Y < h[None, :] + 4)
        c.fill(t, ramp, 4)
    return h


def vignette(c, a=1.0, top=True):
    """Drop shade levels toward the frame edges to keep the eye in the middle."""
    d = np.abs(c.X - W / 2) / (W / 2)
    v = np.clip((d - 0.72) * 3.2, 0, 2) + np.clip((c.Y - 300) / 34.0, 0, 2)
    if top:
        v = v + np.clip((26 - c.Y) / 20.0, 0, 1)
    B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    c.lev = np.maximum(c.lev - np.floor(v * a + B[c.Y % 4, c.X % 4] * 0.6).astype(int), 0)


def shafts(c, x0, ang, n, ramp=None, seed=1, y1=250, w=(8, 30), gap=60):
    """Slanting light: raise shade levels inside soft diagonal bars."""
    r = random.Random(seed)
    for i in range(n):
        x = x0 + i * gap + r.randint(-16, 16)
        ww = r.randint(*w)
        u = c.X + (c.Y) * ang - x
        k = (c.Y < y1 - r.randint(0, 40))
        m = (u > 0) & (u < ww) & k
        soft = ((u < 3) | (u > ww - 3)) & ((c.X + c.Y) % 2 == 0)
        m &= ~soft
        c.lev[m] = np.minimum(c.lev[m] + 1, 5)


# ------------------------------------------------------------------ props
def P(w, h):
    return Canvas(w, h)


def frond(c, x, y, ang, ln, ramp, lev, seed=0, drop=0.9, w=1.0):
    """Fern frond: curved spine with paired leaflets, lit on the upper side."""
    a = math.radians(ang)
    px_, py = x, y
    n = int(ln / 2)
    for i in range(n):
        t = i / n
        a2 = a + drop * t * t * (1 if math.cos(a) > 0 else -1) * 1.2
        px_ += math.cos(a2) * 2
        py += math.sin(a2) * 2
        L = (math.sin(min(1, t * 1.25 + 0.12) * math.pi) * ln * 0.24 + 1) * w
        for s in (-1, 1):
            b = a2 + s * 1.15
            qx, qy = px_ + math.cos(b) * L, py + math.sin(b) * L
            up = math.sin(b) < 0
            c.line([(px_, py), (qx, qy)], ramp, max(0, min(5, lev + (1 if up else -1))), fixed=False)
        c.line([(px_ - math.cos(a2) * 2, py - math.sin(a2) * 2), (px_, py)], ramp, max(0, lev), fixed=False)


def fern(ramp, size, lev=3, seed=0, n=7):
    c = P(size * 2 + 20, size + 24)
    r = random.Random(seed)
    cx, cy = c.w / 2, c.h - 2
    A = [-90 + (i - (n - 1) / 2) * (150 / (n - 1)) + r.uniform(-7, 7) for i in range(n)]
    A.sort(key=lambda a: -abs(a + 90) if seed % 2 else abs(a + 90), reverse=False)
    for i, a in enumerate(A):
        frond(c, cx + r.uniform(-2, 2), cy, a, size * r.uniform(.8, 1.05), ramp, lev - (1 if i < n // 2 else 0), i)
    return c


def leafmass(w, h, ramp, seed, amb=0.0, lo=0, hi=5, dens=1.0, s=(9, 20)):
    """Clumped foliage: many small overlapping lobes with leafy texture."""
    c = P(w, h)
    r = random.Random(seed)
    n = int(w * h / 190 * dens)
    B = []
    for _ in range(n):
        a, d = r.uniform(0, 6.283), math.sqrt(r.random())
        B.append((w / 2 + math.cos(a) * d * (w / 2 - s[1] * .6), h / 2 + math.sin(a) * d * (h / 2 - s[1] * .5), r.uniform(*s)))
    B.sort(key=lambda b: b[1] * -1)
    for i, (x, y, q) in enumerate(B):
        c.part(ell(x, y, q, q * .62, r.uniform(-15, 15)), ramp, lo=lo, hi=hi, amb=amb - (y / h - .5) * .5, line=None, shadow=1,
               tex=leafy(seed + i), tuft=2, tdir=(r.choice((-1, 1)), 1))
    return c


def leafy(seed=0, amp=0.3):
    def f(X, Y, v):
        a = noise(X + Y * .5, Y * 1.5, 2.6, seed)
        return v + amp * (a > .64) - amp * (a < .34)
    return f


def trunk(c, x, y0, y1, r, ramp, seed=0, amb=0.0, lean=0, roots=True, tex=None):
    q = random.Random(seed)
    pts = [(x + lean * (1 - k / 5) + q.uniform(-r * .25, r * .25), y0 + (y1 - y0) * k / 5, r * (0.8 + 0.2 * k / 5)) for k in range(6)]
    c.part(limb(pts), ramp, lo=0, line=None, tex=tex or bark(0.28, 4, seed), amb=amb, shadow=0)
    if roots:
        for s in (-1, -.3, .5, 1.1):
            c.part(limb([(x + s * r * .4, y1 - r * 1.6, r * .45), (x + s * r * 1.3, y1 - 1, r * .32), (x + s * r * 2.4, y1 + 3, 1)]), ramp, lo=0, line=None,
                   tex=bark(0.25, 4, seed + 1), amb=amb)


def vine(c, x, y0, y1, ramp, lev, seed=0, sway=6, leaves=True):
    q = random.Random(seed)
    for y in range(int(y0), int(y1)):
        t = (y - y0) / max(1, y1 - y0)
        xx = x + math.sin(t * 3 + seed) * sway * t
        c.px(xx, y, ramp, lev)
        if leaves and q.random() < .28:
            s = q.choice((-1, 1))
            for a, b, l in ((1, 0, 1), (2, 0, 1), (2, 1, 0), (1, 1, 0), (3, 1, 0)):
                c.px(xx + s * a, y + b, ramp, min(5, lev + l))


def rockpile(w, h, ramp, seed, amb=0.0, n=4, lo=0):
    c = P(w, h)
    r = random.Random(seed)
    for i in range(n):
        x, y, q = r.uniform(w * .2, w * .8), h - 1, r.uniform(h * .45, h * .95) * (0.6 + .4 * (i == 0))
        pts = [(x - q * .9, y + 3), (x - q * .7, y - q * .55), (x - q * .2, y - q * r.uniform(.8, 1)), (x + q * .45, y - q * .75), (x + q * .9, y - q * .2), (x + q, y + 3)]
        c.part(poly(pts), ramp, lo=lo, tex=rock(max(5, q * .5), .5, .2, seed + i), line=None, amb=amb)
    return c


def tufts(c, h, ramp, lev, seed, dens=0.2, ln=(3, 8)):
    """Grass blades along a ground lip."""
    r = random.Random(seed)
    for x in range(0, W):
        if r.random() < dens:
            L = r.randint(*ln)
            s = r.choice((-1, 0, 1))
            for k in range(L):
                c.px(x + s * (k * k) // (L * 2 + 1), h[x] - k + 1, ramp, min(5, lev + (k > L * .6)))


def star(c, x, y, s=1.0, tail=True):
    """The half-fallen star that hangs over the summit."""
    if tail:
        for k in range(int(46 * s)):
            for j in range(-int(3 * s * (1 - k / (46 * s))) - 1, int(3 * s * (1 - k / (46 * s))) + 1):
                if (_hash(k // 3, j, 9) > k / (52 * s)):
                    c.px(x + k * 1.1 + 2, y - k * .8 + j, "a4glow", 4 if abs(j) < 1 + s and k < 20 * s else 3)
    r = max(1.5, 4 * s)
    c.part(ell(x, y, r), "a4glow", flat=5, line=None, shadow=0, fixed=True)
    for k in range(int(r), int(r * 2.6)):
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c.px(x + a * k, y + b * k, "a4glow", 5 if k < r * 1.8 else 4)


def spine(c, x, y, w, h, ramp, lev, seed=0):
    """The mountain itself: a crooked, vertebral peak, far away."""
    pts = [(x - w, y), (x - w * .55, y - h * .28), (x - w * .4, y - h * .3), (x - w * .3, y - h * .55), (x - w * .16, y - h * .6), (x - w * .1, y - h * .86),
           (x + w * .02, y - h), (x + w * .07, y - h * .82), (x + w * .2, y - h * .66), (x + w * .25, y - h * .45), (x + w * .5, y - h * .3), (x + w, y)]
    m = c.part(poly(pts), ramp, flat=lev, line=None, shadow=0)
    lit = m & (fbm(c.X + c.Y * .9, c.Y * .25, 11, seed) + (x - c.X) / w * .5 > .55)
    c.lev[lit] += 1
    return m


# ------------------------------------------------------------------ ACT 1
def jungle(c, seed, boss=False):
    r = random.Random(seed)
    sky(c, "a1sky", 330, 120, 420, 190, wob=.5, seed=seed)
    spine(c, 400, 200, 120, 158, "a1far", 4, seed)
    star(c, 404, 36, .7)
    ridge(c, "a1far", 158, 22, 90, seed + 1, 3)
    # far tree wall
    for i in range(26):
        x = i * 26 + r.randint(-10, 10)
        hh = r.randint(60, 110)
        c.part(limb([(x, 236 - hh, 1.5), (x + r.randint(-3, 3), 236, 2.6)], smooth=False), "a1far", flat=1, line=None, shadow=0)
        lm = leafmass(r.randint(46, 80), r.randint(26, 44), "a1far", seed + i, s=(6, 12), dens=.8)
        c.blit(lm, x - lm.w / 2, 236 - hh - lm.h / 2, d=0)
    haze(c, "a1sky", 170, 250, 4, .5, seed)
    haze(c, "a1sky", 200, 250, 5, .35, seed + 5)
    # mid trees: trunks to the sides, thin ones in the middle
    for x, rr in ((60, 9), (128, 7), (205, 4), (452, 4), (516, 7), (590, 10)):
        trunk(c, x, 0, 236, rr, "a1mid", seed + x, lean=r.randint(-14, 14))
    for i in range(15):
        x = i * 46 + r.randint(-14, 14)
        mid = abs(x - W / 2) / (W / 2)
        lm = leafmass(r.randint(80, 120), r.randint(34, 60), "a1mid", seed + 50 + i, s=(8, 15))
        c.blit(lm, x - lm.w / 2, -26 + 44 * mid ** 2 + r.randint(-10, 8))
    for i in range(16):
        x = i * 44 + r.randint(-14, 14)
        f = fern("a1mid", r.randint(20, 34), 3, seed + i)
        c.blit(f, x - f.w / 2, 240 - f.h)


@bg
def act1():
    c = new()
    jungle(c, 11)
    r = random.Random(3)
    h = ground(c, "a1soil", 234, 21, 3)
    # near frame trunks
    trunk(c, 14, -10, 262, 20, "a1near", 5, amb=-.05, lean=-6)
    trunk(c, 628, -10, 258, 17, "a1near", 8, amb=-.1, lean=12)
    for i in range(12):
        x = i * 60 + r.randint(-20, 20)
        k = abs(x - W / 2) / (W / 2)
        if k < .28:
            continue
        lm = leafmass(r.randint(90, 130), r.randint(40, 62), "a1near", 80 + i, s=(8, 17))
        c.blit(lm, x - lm.w / 2, -34 + 46 * k ** 2 + r.randint(-8, 6))
    shafts(c, 250, .45, 5, seed=4, y1=246)
    tufts(c, h, "fern", 3, 8, .3, (2, 6))
    for x, s in ((40, 34), (92, 24), (560, 26), (604, 38), (170, 16), (478, 17), (330, 13)):
        f = fern("a1near" if s > 20 else "a1mid", s, 3, x)
        c.blit(f, x - f.w / 2, 243 - f.h)
    for x, y, w_ in ((130, 238, 34), (500, 240, 44), (286, 236, 20)):
        q = rockpile(w_, w_ // 2, "moss", x, amb=-.1, n=3)
        c.blit(q, x, y - q.h + 4)
    for x in (78, 236, 424, 544):    # little mushrooms / flowers
        for k in range(3):
            xx, yy = x + r.randint(-14, 14), 244 + r.randint(0, 8)
            c.stamp(xx, yy, [".oO.", "oOeo", ".Wb.", ".Wb."])
    vignette(c)
    for x, y, s in ((-6, 372, 74), (70, 380, 56), (640, 374, 80), (566, 384, 58), (300, 392, 40), (430, 394, 42), (190, 392, 40)):
        f = fern("a1fg", s, 2, x + 200)
        c.blit(f, x - f.w / 2, y - f.h)
    for x, l in ((56, 70), (96, 44), (566, 62), (610, 90), (520, 34)):
        vine(c, x, 0, l + 20, "a1near", 2, x)
    return c


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for n in sys.argv[2:] or list(BGS):
        BGS[n]().image().convert("RGB").save(os.path.join(out, n + ".png"))
