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


def ground(c, ramp, y=232, seed=5, base=3, tex="earth", edge=5, wav=3):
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
        c.fill(t, ramp, edge)
        t = m & (c.Y >= h[None, :] + 2) & (c.Y < h[None, :] + 4)
        c.fill(t, ramp, edge - 1)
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


# ------------------------------------------------------------------ shared scenery
def stars(c, n, seed, y1=200, big=6, m=None):
    r = random.Random(seed)
    for k in range(n):
        x, y = r.randint(0, W - 1), int(r.random() ** 1.3 * y1)
        if m is not None and not m[y, x]:
            continue
        c.px(x, y, "bone" if r.random() < .7 else "pink", r.choice((3, 4, 5, 5)))
        if k < big:
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c.px(x + a, y + b, "a4glow", 3)


def aurora(c, ramp, y, amp, seed, h=50, lev=3, dens=1.0):
    """Curtains of light: vertical streaks hanging from a wavy hem."""
    x = np.arange(W)
    hem = y + np.sin(x / 71.0 + seed) * amp + (noise(x, 0 * x, 60, seed) - .5) * amp * 2
    ln = h * (0.45 + 0.8 * noise(x, 0 * x, 5, seed + 2)) * (0.5 + noise(x, 0 * x, 90, seed + 3))
    t = (hem[None, :] - c.Y) / ln[None, :]
    B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    a = np.where((t >= 0) & (t < 1), (1 - t) * dens, 0)
    m = a > B[c.Y % 4, c.X % 4] * .9 + .12
    L = np.where(t < .14, lev + 1, np.where(t < .5, lev, lev - 1))
    c.fill(m, ramp, np.clip(L, 0, 5))


def sea(c, ramp, y0, y1, seed, base=2, light=None, lw=40):
    """Water: stretched horizontal ripples; light = x of a glitter path."""
    m = (c.Y >= y0) & (c.Y < y1)
    z = np.maximum(c.Y - y0 + 2.0, 1.0)
    n = noise(c.X / (1 + z * .05), c.Y * (3.0 - np.minimum(z / 40, 1.8)), 7, seed)
    v = base + (n - .5) * 3.0 - z / (y1 - y0) * 1.0 + 1.2 * np.exp(-z / 6)
    if light is not None:
        v = v + 3.0 * np.exp(-((c.X - light) / (lw + z * .5)) ** 2) * (n > .5)
    c.bands(np.clip(v, 0, 5), ramp, m, .2)


def berg(w, h, ramp, seed, lo=0):
    c = P(w, h)
    r = random.Random(seed)
    pts = [(0, h), (w * .08, h * r.uniform(.5, .7)), (w * .25, h * r.uniform(.3, .5)), (w * r.uniform(.3, .45), h * r.uniform(.02, .12)), (w * .55, h * r.uniform(.12, .3)),
           (w * .72, h * r.uniform(.15, .45)), (w * .88, h * r.uniform(.5, .75)), (w, h)]
    m = c.part(poly(pts), ramp, lo=lo, tex=rock(max(8, w // 6), .5, .15, seed), line=None, amb=.12)
    edge = m & ~_sh(m, 0, 1)
    c.lev[edge] = 5
    return c


def columns(c, x0, x1, y, ramp, seed, wd=(9, 16), hh=(30, 90), lev=2, y1=H, crown=True, seam=0.0):
    """Basalt organ pipes: hexagonal prisms with lit tops and a shaded right face."""
    r = random.Random(seed)
    x = x0
    while x < x1:
        w = r.randint(*wd)
        t = int(y - r.randint(*hh))
        a = int(w * .62)
        col = (c.X >= x) & (c.X < x + w) & (c.Y >= t) & (c.Y < y1)
        L = np.where(c.X < x + 1, lev + 1, np.where(c.X < x + a, lev, lev - 1))
        L = L - ((c.Y - t) % r.randint(17, 29) == 0) - (c.X == x + w - 1)
        c.fill(col, ramp, np.clip(L, 0, 5))
        if crown:
            c.fill((c.X >= x + 1) & (c.X < x + w - 1) & (c.Y >= t - 2) & (c.Y < t), ramp, min(5, lev + 2))
            c.fill((c.X >= x) & (c.X < x + w) & (c.Y >= t) & (c.Y < t + 2), ramp, min(5, lev + 2))
        if r.random() < seam:
            for yy in range(t + 3, min(y1, H)):
                if _hash(x, yy // 5, seed) > .25:
                    c.px(x + w - 1, yy, "a3sky", 4 if _hash(x, yy, 3) > .5 else 3)
        x += w


def lavafall(c, x, y0, y1, w, seed):
    m = (c.X >= x - w // 2 + np.round((noise(c.Y, 0 * c.Y, 9, seed) - .5) * 3)) & (c.X < x + w // 2) & (c.Y >= y0) & (c.Y < y1)
    n = noise(c.X * 2.2, c.Y * .25, 3, seed)
    v = 3.4 + (n - .5) * 3 - np.abs(c.X - x) / w * 2.4
    c.bands(np.clip(v, 2, 5), "a3sky", m, .2)


def glow(c, cx, cy, rx, ry, d=1, seed=0):
    """Lift shade levels in a dithered ellipse (light spill)."""
    v = 1.25 - np.hypot((c.X - cx) / rx, (c.Y - cy) / ry)
    B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    m = (v > B[c.Y % 4, c.X % 4] * .9 + .1) & ~c.fix
    c.lev[m] = np.clip(c.lev[m] + d, 0, 5)


def ribs(c, x, y, s, ramp, amb=0.0, n=6, dirn=1):
    """A half-buried ribcage."""
    c.part(limb([(x - 10 * s * dirn, y - 34 * s, 4 * s), (x + 20 * s * dirn, y - 44 * s, 4.4 * s), (x + 60 * s * dirn, y - 38 * s, 3.6 * s), (x + 92 * s * dirn, y - 12 * s, 2.4 * s)]), ramp, lo=0, line=None, tex=grain(.15, 4), amb=amb)
    for k in range(n):
        xx = x + (k * 14 - 4) * s * dirn
        h = (44 - abs(k - 2) * 4) * s
        c.part(limb([(xx, y - h + 4, 2.6 * s), (xx - 11 * s * dirn, y - h * .6, 2.6 * s), (xx - 9 * s * dirn, y - h * .2, 2 * s), (xx - 2 * s * dirn, y + 3, 1.2 * s)]), ramp, lo=0, line=None, amb=amb - .02 * k)


def snow_bits(c, n, seed, y1=H):
    r = random.Random(seed)
    for k in range(n):
        x, y = r.randint(0, W), r.randint(0, y1)
        c.px(x, y, "a2snow", 5)
        if k % 5 == 0:
            c.px(x + 1, y, "a2snow", 5); c.px(x, y + 1, "a2snow", 5); c.px(x + 1, y + 1, "a2snow", 4)


def ember_bits(c, n, seed, ramp="ember", y1=250):
    r = random.Random(seed)
    for k in range(n):
        x, y = r.randint(0, W), r.randint(0, y1)
        c.px(x, y, ramp, r.choice((3, 4, 5)))
        if k % 4 == 0:
            c.px(x + 1, y, ramp, 3)


def crystal_cluster(w, h, ramp, seed, n=5, amb=0.1):
    c = P(w, h)
    r = random.Random(seed)
    for i in range(n):
        x = w * (.2 + .6 * i / max(1, n - 1))
        a = math.radians(-90 + (x / w - .5) * 80 + r.uniform(-8, 8))
        L, q = h * r.uniform(.55, .98) * (1 - abs(x / w - .5) * .7), w * r.uniform(.07, .12)
        ux, uy = math.cos(a), math.sin(a)
        A, B2, T_ = (x - uy * q, h + 2 + ux * q), (x + uy * q, h + 2 - ux * q), (x + ux * L, h + uy * L)
        A2, B3 = (x + ux * L * .72 - uy * q, h + uy * L * .72 + ux * q), (x + ux * L * .66 + uy * q, h + uy * L * .66 - ux * q)
        c.part(poly([A, A2, T_, B3, B2]), ramp, flat=2, line=None)
        mid = (x + ux * L * .7 - uy * q * .1, h + uy * L * .7 + ux * q * .1)
        c.part(poly([B2, B3, T_, mid, (x, h + 2)]), ramp, flat=4, line=None, shadow=0)
        c.line([(x, h), mid, T_], ramp, 5)
    return c


def lantern(c, x, y, s=1, ramp="gold"):
    c.part(rect(x - 3 * s, y, 7 * s, 9 * s), "ember", flat=5, line=None, shadow=0, fixed=True)
    c.part(rect(x - 1 * s, y + 3 * s, 3 * s, 5 * s), "bone", flat=5, line=None, shadow=0, fixed=True)
    c.line([(x - 4 * s, y - 1), (x + 4 * s, y - 1)], ramp, 2, w=2); c.line([(x - 4 * s, y + 9 * s), (x + 4 * s, y + 9 * s)], ramp, 1, w=2)
    for q in (-4 * s, 4 * s):
        c.line([(x + q, y), (x + q, y + 9 * s)], ramp, 1)
    c.part(poly([(x - 4 * s, y - 1), (x + 5 * s, y - 1), (x + 1, y - 6 * s)]), ramp, line=None)


def heroes(c, places, y, d=0, ramp=None):
    from creatures import load
    from creatures.base import REG, render
    load()
    for cid, x, anim, i in places:
        s = render(cid, anim, i)
        c.blit(s, x - s.w // 2, y - s.h, d=d, ramp=ramp)


# ------------------------------------------------------------------ ACT 1 BOSS: the drowned grove
@bg
def act1_boss():
    c = new()
    sky(c, "a1sky", 320, 150, 330, 170, wob=.6, seed=31, hi=4.2)
    c.part(ell(320, 118, 40, 40), "a1sky", flat=5, line=None, shadow=0)     # low sun through the mist
    r = random.Random(8)
    for i in range(22):
        x = i * 31 + r.randint(-9, 9)
        if abs(x - 320) < 46:
            continue
        c.part(limb([(x, -4, 2), (x + r.randint(-5, 5), 214, 3.4)], smooth=False), "a1far", flat=1 + i % 2, line=None, shadow=0)
    for i in range(12):
        x = i * 58
        lm = leafmass(100, 50, "a1far", i, s=(8, 14))
        c.blit(lm, x - 50, -24 + 34 * (abs(x - 320) / 320) ** 2 + r.randint(-6, 6), d=-1)
    haze(c, "a1sky", 160, 236, 4, .55, 4)
    ribs(c, 214, 224, 1.25, "a1far", amb=.05, dirn=1)
    haze(c, "a1sky", 196, 236, 3, .4, 9)
    # still black water, then the mud bank the fight happens on
    sea(c, "a1mid", 212, 250, 5, 2.4, light=320, lw=36)
    h = ground(c, "a1soil", 238, 77, 2.4, wav=4)
    for x, y, w_ in ((60, 260, 60), (430, 274, 90), (180, 290, 70), (560, 262, 50)):
        m = ((c.X - x) / w_) ** 2 + ((c.Y - y) / (w_ * .11)) ** 2 < 1
        c.fill(m, "a1mid", 1); c.fill(m & _sh(~m, 0, 1), "a1soil", 0); c.fill(m & (_hash(c.X // 6, c.Y, 4) > .8), "a1mid", 3)
    # strangler figs framing: big arching roots
    for s in (-1, 1):
        X = lambda q: 320 + s * q
        for k, (a, b, rr) in enumerate(((318, 270, 26), (292, 210, 15), (330, 180, 20))):
            c.part(limb([(X(a + 14), -12, rr * 1.2), (X(a), 80, rr), (X(a - 4), 170, rr), (X(b + 30), 262, rr * .7)]), "a1near", lo=0, line=None, tex=bark(.3, 5, k + 3), amb=-.08)
        for k, q in enumerate((262, 236, 214)):
            c.part(limb([(X(326), 120 + k * 30, 9 - k), (X(q + 22), 150 + k * 26, 7 - k), (X(q), 252, 4)]), "a1near", lo=0, line=None, tex=bark(.3, 4, k), amb=-.04)
    for i in range(13):
        x = i * 54 - 4
        k = abs(x - 320) / 320
        lm = leafmass(120, 56, "a1near", 40 + i, s=(8, 17), amb=-.05)
        c.blit(lm, x - 60, -38 + 40 * k ** 1.6)
    for k in range(26):
        x = r.randint(0, W)
        q = abs(x - 320) / 320
        if q > .3:
            vine(c, x, 0, 20 + q * r.randint(30, 130), "a1near", 2 + k % 2, k, 5)
    for x, y in ((92, 236), (150, 232), (505, 233), (570, 238), (246, 236), (398, 235)):
        f = fern("a1mid", r.randint(15, 24), 2, x); c.blit(f, x - f.w / 2, y - f.h + 6)
    tufts(c, h, "moss", 2, 6, .22, (3, 9))
    for k in range(34):     # fireflies
        c.px(r.randint(40, 600), r.randint(110, 240), "gold", r.choice((4, 5)))
    vignette(c, 1.1)
    for x, s_ in ((-4, 80), (644, 84), (90, 50), (556, 54)):
        f = fern("a1fg", s_, 2, abs(x)); c.blit(f, x - f.w / 2, 374 - f.h)
    return c


# ------------------------------------------------------------------ ACT 2: the shelf
@bg
def act2():
    c = new()
    v = 1.0 + c.Y / 52.0 + (fbm(c.X * .3, c.Y * 1.5, 30, 3) - .5) * 1.2
    c.bands(np.clip(v, 0, 5), "a2sky", None, .5)
    stars(c, 90, 2, 90, 5)
    aurora(c, "teal", 82, 16, 3, 74, 4, .75)
    aurora(c, "violet", 64, 12, 8, 60, 4, .5)
    spine(c, 420, 206, 128, 168, "a2far", 2, 4)
    star(c, 424, 34, .9)
    ridge(c, "a2far", 176, 20, 80, 11, 3, jag=1.0)
    ridge(c, "a2far", 194, 14, 60, 15, 4, jag=.7)
    haze(c, "a2far", 168, 212, 5, .5, 6)
    sea(c, "a2mid", 204, 246, 9, 2.6, light=424, lw=30)
    for x, w_, h_, sd in ((40, 96, 74, 1), (150, 60, 34, 2), (252, 44, 22, 3), (344, 54, 26, 4), (470, 66, 40, 5), (560, 100, 80, 6)):
        b = berg(w_, h_, "a2mid", sd, 1)
        c.blit(b, x - w_ / 2, 222 - h_)
        m = P(w_, 9)       # reflection
        m.fill((m.X > 5) & (m.X < w_ - 5) & (_hash(m.X // 9, m.Y, sd) > .35), "a2mid", 4)
        c.blit(m, x - w_ / 2, 223)
    ground(c, "a2snow", 236, 14, 3.4, wav=4)
    # drifts, cracks & blue shadow streaks
    r = random.Random(4)
    for k in range(7):
        x, y = r.randint(20, 620), r.randint(262, 330)
        c.line([(x, y), (x + r.randint(14, 34), y + r.randint(2, 6)), (x + r.randint(40, 70), y + r.randint(-1, 9))], "a2snow", 0)
    for x, w_, h_, sd, fl in ((30, 130, 156, 21, 0), (612, 140, 176, 22, 1)):
        b = berg(w_, h_, "a2near", sd, 1); c.blit(b, x - w_ / 2, 252 - h_, mirror=bool(fl))
    for x, w_, h_, sd in ((98, 52, 50, 3), (548, 46, 44, 4), (520, 26, 20, 6), (134, 24, 18, 8)):
        q = crystal_cluster(w_, h_, "a2mid", sd); c.blit(q, x - w_ / 2, 248 - h_)
    for x, w_ in ((60, 130), (590, 150), (300, 60), (430, 44)):
        q = P(w_, 14); q.part(blob([(0, 14, 1), (w_ * .2, 6), (w_ * .5, 2), (w_ * .8, 7), (w_, 14, 1)]), "a2snow", lo=2, amb=.15, line=None); c.blit(q, x - w_ / 2, 243)
    vignette(c, .9)
    snow_bits(c, 150, 5)
    return c


@bg
def act2_boss():
    """Under the ice: a cathedral cavern with something enormous frozen in the far wall."""
    c = new()
    sky(c, "a2near", 320, 130, 340, 200, wob=.8, seed=5, hi=5.0, lo=.4)
    c.bands(np.clip(4.6 - np.hypot((c.X - 320) / 120.0, (c.Y - 104) / 84.0) * 2.4 + (fbm(c.X, c.Y, 18, 4) - .5) * 1.5, 0, 5), "a2mid", np.hypot((c.X - 320) / 190.0, (c.Y - 112) / 118.0) + (fbm(c.X, c.Y, 26, 8) - .5) * .3 < 1, .4)
    # the frozen titan: a plesiosaur shadow inside the glow
    q = P(W, H)
    q.part(limb([(232, 82, 5), (246, 70, 7), (268, 76, 8), (292, 104, 12), (330, 128, 26), (370, 138, 18), (420, 132, 6), (448, 118, 2)]), "a2near", flat=2, line=None)
    for w_ in ([(316, 142, 8), (292, 170, 6), (276, 186, 2)], [(352, 148, 8), (362, 178, 6), (352, 194, 2)], [(322, 112, 7), (312, 88, 5), (320, 68, 2)]):
        q.part(limb(w_), "a2near", flat=2, line=None)
    q.part(blob([(214, 88), (222, 76), (240, 72), (244, 82), (228, 92)]), "a2near", flat=2, line=None)
    m = (q.ramp >= 0) & ((c.X + c.Y) % 2 == 0) | (q.ramp >= 0) & _sh(q.ramp >= 0, 2, 2) & _sh(q.ramp >= 0, -2, -2)
    c.fill(m, "a2mid", 1)
    c.px(234, 80, "a2snow", 5); c.px(235, 80, "a2snow", 5)
    for k in range(9):      # pressure cracks in the wall
        r = random.Random(k + 50)
        x, y = 320 + r.randint(-170, 170), 112 + r.randint(-90, 90)
        c.line([(x, y), (x + r.randint(-24, 24), y + r.randint(8, 22)), (x + r.randint(-34, 34), y + r.randint(24, 44))], "a2mid", 3 + k % 2, fixed=False)
    # stalactites, three depths
    for depth, (rp, n, lo, hi, d) in enumerate((("a2mid", 30, 14, 60, -1), ("a2near", 22, 24, 104, 1), ("a2near", 16, 30, 150, 0))):
        r = random.Random(depth + 9)
        for i in range(n):
            x = i * W / n + r.randint(-9, 9)
            k = abs(x - 320) / 320
            l = lo + (hi - lo) * k ** 1.5 * r.uniform(.6, 1.1)
            w_ = 6 + depth * 4 + l * .07
            c.part(poly([(x - w_, -2), (x + w_, -2), (x + r.uniform(-2, 2), l)]), rp, flat=2 + (d > 0), line=None, shadow=0)
            c.part(poly([(x - w_, -2), (x - w_ * .1, -2), (x, l)]), rp, flat=3 + (d > 0), line=None, shadow=0)
    haze(c, "a2mid", 180, 246, 4, .5, 3)
    for x, w_, h_, sd in ((180, 60, 40, 2), (460, 66, 46, 3), (120, 80, 80, 4), (520, 90, 88, 5)):
        q = crystal_cluster(w_, h_, "a2mid", sd); c.blit(q, x - w_ / 2, 242 - h_, d=-1 if h_ < 60 else 0)
    ground(c, "a2snow", 236, 41, 2.6, wav=3)
    # mirror-ice sheen
    m = (c.Y > 244) & (noise(c.X * .3, c.Y * 3, 9, 6) > .64) & (np.abs(c.X - 320) < 260)
    c.lev[m] = np.clip(c.lev[m] + 1, 0, 5)
    for x, w_, h_, sd, fl in ((14, 150, 214, 31, 0), (630, 150, 226, 32, 1)):
        b = berg(w_, h_, "a2near", sd, 0); c.blit(b, x - w_ / 2, 262 - h_, mirror=bool(fl), d=-1)
    for x, w_, h_, sd in ((76, 70, 76, 7), (572, 74, 82, 9), (616, 50, 46, 12)):
        q = crystal_cluster(w_, h_, "violet", sd); c.blit(q, x - w_ / 2, 256 - h_)
    vignette(c, 1.2)
    snow_bits(c, 50, 9)
    return c


# ------------------------------------------------------------------ ACT 3: basalt and fire
@bg
def act3():
    c = new()
    v = 0.3 + c.Y / 48.0 + (fbm(c.X * .35, c.Y * 1.3, 40, 7) - .5) * 2.0
    c.bands(np.clip(v, 0, 5), "a3sky", None, .5)
    # smoke banks
    n = fbm(c.X * .5, c.Y * 1.4, 44, 12)
    m = (n > .52) & (c.Y < 120)
    c.lev[m] = np.maximum(c.lev[m] - 1, 0)
    c.part(poly([(284, 214), (340, 120), (372, 84), (392, 52), (404, 48), (420, 50), (430, 80), (462, 122), (524, 214)]), "a3far", flat=2, line=None, shadow=0, tex=None)
    m = (c.ramp == RID["a3far"])
    c.lev[m & (fbm(c.X + c.Y * .8, c.Y * .3, 12, 3) + (400 - c.X) / 260 > .6)] += 1
    for q, w_ in (([(404, 50), (400, 74), (408, 96), (398, 128), (410, 160), (404, 200)], 2), ([(408, 96), (424, 120), (430, 150)], 1), ([(398, 128), (380, 150), (372, 180)], 1)):
        c.line(q, "a3sky", 5, w=w_ + 1); c.line([(x + 1, y) for x, y in q], "a3sky", 4, w=w_)
    star(c, 412, 26, 1.1)
    ridge(c, "a3far", 188, 20, 60, 21, 1, jag=1.4)
    columns(c, 0, W, 226, "a3far", 5, (6, 11), (12, 44), 2)
    haze(c, "a3sky", 176, 232, 4, .5, 5)
    # lava lake strip
    m = (c.Y >= 214) & (c.Y < 240)
    c.bands(np.clip(4.2 + (noise(c.X * .4, c.Y * 3, 6, 2) - .5) * 3.4, 2, 5), "a3sky", m, .2)
    columns(c, 0, 210, 238, "a3mid", 11, (10, 17), (30, 118), 2, seam=.25)
    columns(c, 446, W, 238, "a3mid", 12, (10, 17), (36, 126), 2, seam=.25)
    lavafall(c, 118, 116, 236, 15, 4); lavafall(c, 542, 104, 236, 20, 6)
    for i, x in enumerate((236, 272, 322, 372, 414)):
        columns(c, x - 13, x + 13, 238, "a3mid", 30 + i, (8, 12), (6, 18), 3)
    glow(c, 118, 226, 60, 30); glow(c, 542, 226, 70, 34)
    ground(c, "stone", 237, 61, 1.8, wav=3, edge=3)
    m = (c.ramp == RID["stone"]) & (c.lev >= 4) & (c.Y > 242); c.lev[m] = 3
    # glowing seams in the floor
    r = random.Random(6)
    for k in range(15):
        x, y = r.randint(10, 600), r.randint(262, 345)
        q = [(x, y)]
        for j in range(4):
            q.append((q[-1][0] + r.randint(9, 26), q[-1][1] + r.randint(-5, 6)))
        c.line([(a, b + 1) for a, b in q], "ember", 1); c.line(q, "ember", 3 if k % 3 else 4)
    columns(c, -4, 60, 262, "a3near", 3, (15, 22), (120, 236), 2, 262)
    columns(c, 580, 650, 262, "a3near", 4, (15, 22), (130, 246), 2, 262)
    columns(c, 60, 98, 254, "a3near", 5, (11, 15), (12, 44), 2, 254); columns(c, 542, 580, 254, "a3near", 6, (11, 15), (12, 44), 2, 254)
    vignette(c, 1.0)
    ember_bits(c, 110, 4)
    return c


@bg
def act3_boss():
    """The caldera throne: bones, chains and a wall of fire."""
    c = new()
    sky(c, "a3sky", 320, 190, 330, 170, wob=.9, seed=17, hi=5.2, lo=.3)
    n = fbm(c.X * .6, c.Y * 1.1, 36, 9)
    m = (n > .55) & (c.Y < 150); c.lev[m] = np.maximum(c.lev[m] - 1, 0)
    # crater rim: concave ring of columns
    for d, (rp, lev, lo, hi, w_) in enumerate((("a3far", 1, 30, 120, (7, 12)), ("a3mid", 2, 24, 150, (10, 16)))):
        x = 0
        r = random.Random(40 + d)
        while x < W:
            ww = r.randint(*w_)
            k = abs(x + ww / 2 - 320) / 320
            t = 232 - (lo + (hi - lo) * k ** (1.4 + d * .8)) - r.randint(0, 14)
            columns(c, x, x + 1, 232, rp, r.randint(0, 9999), (ww, ww), (int(232 - t), int(232 - t)), lev, 240, seam=.12 * d)
            x += ww
    for x, y0, w_ in ((86, 118, 16), (198, 176, 10), (446, 178, 10), (556, 112, 18)):
        lavafall(c, x, y0, 236, w_, x)
    m = (c.Y >= 212) & (c.Y < 242) & (np.abs(c.X - 320) < 262)
    c.bands(np.clip(4.4 + (noise(c.X * .4, c.Y * 3, 6, 5) - .5) * 3.2, 2, 5), "a3sky", m, .2)
    # colossal skull behind the arena
    q = P(200, 130)
    q.part(blob([(14, 84), (20, 40), (56, 12), (100, 4), (144, 12), (180, 40), (186, 84), (160, 98), (146, 134, 1), (54, 134, 1), (40, 98)]), "a3mid", lo=1, hi=4, tex=rock(17, .45, .2, 3), line=None, amb=.08)
    for s_ in (-1, 1):
        X = lambda u: 100 + s_ * u
        q.part(blob([(X(14), 74, 1), (X(34), 58), (X(66), 44, 1), (X(68), 66), (X(48), 82), (X(24), 84)]), "a3near", lo=0, hi=1, line=None, shadow=0)
        q.part(blob([(X(20), 75, 1), (X(38), 64), (X(60), 54, 1), (X(58), 68), (X(42), 77)]), "a3sky", flat=4, line=None, shadow=0)
        q.part(blob([(X(30), 73, 1), (X(42), 66), (X(54), 61, 1), (X(50), 69)]), "a3sky", flat=5, line=None, shadow=0)
        q.part(blob([(X(3), 96, 1), (X(8), 84), (X(13), 98, 1)]), "a3near", lo=0, hi=0, line=None, shadow=0)
    q.part(poly([(56, 108), (144, 108), (142, 134), (58, 134)]), "a3sky", flat=4, line=None, shadow=0)
    for x in range(56, 142, 15):
        q.part(poly([(x, 104), (x + 14, 104), (x + 11, 122), (x + 7, 128), (x + 3, 122)]), "a3mid", lo=2, line=None, shadow=0, amb=.1)
    for s_ in (-1, 1):
        q.part(limb([(100 + s_ * 66, 34, 10), (100 + s_ * 90, 20, 7), (100 + s_ * 96, 2, 3)]), "a3mid", lo=1, line=None, amb=.05)
    c.blit(q, 220, 104, d=0)
    haze(c, "a3sky", 196, 240, 4, .5, 11)
    h = ground(c, "stone", 238, 91, 1.7, wav=2, edge=3)
    m = (c.ramp == RID["stone"]) & (c.lev >= 4) & (c.Y > 242); c.lev[m] = 3
    for rr in (1.0, .72):       # carved ring on the arena floor
        d = np.abs(np.hypot((c.X - 320) / 230.0, (c.Y - 290) / 44.0) - rr)
        c.fill((d < .018) & (_hash(c.X // 11, c.Y // 5, 3) > .16) & (c.Y > 244), "ember", 2 if rr == 1 else 3)
    ribs(c, 96, 258, 1.7, "a3near", .05, 5, -1); ribs(c, 548, 258, 1.7, "a3near", .02, 5, 1)
    for x in (30, 612):       # braziers
        c.part(blob([(x - 18, 196), (x + 18, 196), (x + 10, 212), (x - 10, 212)]), "a3near", line=None, amb=.2); c.part(limb([(x, 212, 5), (x, 262, 7)], smooth=False), "a3near", line=None, amb=.1)
        for k, (dx, hh) in enumerate(((-9, 22), (0, 36), (9, 26), (-3, 28), (5, 30))):
            c.part(blob([(x + dx - 6, 197), (x + dx - 5, 197 - hh * .4), (x + dx + 2, 197 - hh, 1), (x + dx + 6, 197 - hh * .35), (x + dx + 5, 198)]), "ember", lo=3 + (k > 2), line=None, shadow=0)
        glow(c, x, 190, 66, 60)
    vignette(c, .9)
    ember_bits(c, 170, 14)
    return c


# ------------------------------------------------------------------ ACT 4: the summit
def cosmos(c, seed, cx=440, cy=70):
    v = 1.2 + (fbm(c.X * .7 + c.Y * .5, c.Y * 1.3 - c.X * .2, 80, seed, 4) - .5) * 7.0 + 1.6 * np.exp(-np.hypot((c.X - cx) / 260.0, (c.Y - cy) / 130.0) ** 2) - c.Y / 300.0
    c.bands(np.clip(v, 0, 5), "a4sky", None, .55)
    stars(c, 330, seed, 235, 16)


def floaters(c, L, ramp="a4near", amb=.05):
    for x, y, r, sd in L:
        c.part(poly([(x - r, y - r * .25), (x - r * .6, y - r * .6), (x + r * .4, y - r * .55), (x + r, y - r * .2), (x + r * .55, y + r * .4), (x + r * .1, y + r * 1.1), (x - r * .4, y + r * .5)]), ramp, lo=0, tex=rock(max(5, r * .5), .5, .2, sd), line=None, amb=amb)
        c.line([(x - r * .8, y - r * .4), (x - r * .55, y - r * .6), (x + r * .4, y - r * .55), (x + r * .9, y - r * .25)], ramp, 5, fixed=False)


@bg
def act4():
    c = new()
    cosmos(c, 5)
    aurora(c, "a4glow", 150, 18, 5, 90, 2, .5)
    # the star, close now, with its frozen tail
    for k in range(5):
        t = 5 - k
        c.part(blob([(436 + k * 2, 60 - k), (470, 40 + t * 5), (560, -6 + t * 9), (660, -60 + t * 12, 1), (660, -90 - t * 10, 1), (540, -40 - t * 8), (458, 20 - t * 4)]), "a4glow", flat=min(4, k), line=None, shadow=0)
    for rr, l in ((40, 1), (32, 2), (25, 3), (18, 4)):
        c.bands(np.full((H, W), float(l)), "a4glow", np.hypot(c.X - 436, c.Y - 74) + (_hash(c.X, c.Y, 1) - .5) * 5 < rr, 0)
    c.part(ell(436, 74, 14), "a4glow", flat=5, line=None, shadow=0, fixed=True)
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for k in range(14, 56):
            if k < 40 or k % 2:
                c.px(436 + a * k, 74 + b * k, "a4glow", 5 if k < 34 else 4)
    ridge(c, "a4far", 196, 22, 60, 5, 1, jag=1.6); ridge(c, "a4far", 212, 18, 40, 9, 2, jag=1.8)
    haze(c, "a4far", 180, 240, 4, .5, 2)
    # vertebral arches of the Spine marching to the star
    for x, s_, amb in ((250, .5, .1), (300, .42, .1), (346, .36, .12), (386, .3, .14), (188, .66, .05)):
        for sd in (-1, 1):
            c.part(limb([(x + sd * 44 * s_, 240, 9 * s_), (x + sd * 50 * s_, 200 - 10 * s_, 8 * s_), (x + sd * 26 * s_, 150 + 30 * (1 - s_), 7 * s_), (x, 138 + 40 * (1 - s_), 8 * s_)]), "a4far", lo=0, line=None, amb=amb, tex=grain(.15, 4))
        spikes_ = [(x - 6 * s_, 138 + 40 * (1 - s_)), (x + 6 * s_, 138 + 40 * (1 - s_)), (x + 2 * s_, 104 + 50 * (1 - s_))]
        c.part(poly(spikes_), "a4far", lo=0, line=None, amb=amb)
    floaters(c, ((90, 96, 26, 1), (150, 60, 12, 2), (556, 150, 22, 3), (518, 112, 10, 4), (36, 52, 14, 5), (606, 96, 16, 6), (300, 40, 8, 7)), "a4far", .1)
    ground(c, "a4far", 236, 23, 2.2, wav=4)
    m = (c.Y > 262) & (c.ramp == RID["a4far"]); c.lev[m] = np.maximum(c.lev[m] - 1, 0)
    for x, w_, h_, sd in ((70, 60, 62, 2), (566, 70, 76, 3), (120, 34, 28, 4), (510, 32, 26, 5), (616, 54, 50, 8), (22, 50, 90, 9)):
        q = crystal_cluster(w_, h_, "a4glow" if sd % 2 else "violet", sd); c.blit(q, x - w_ / 2, 250 - h_, d=-1)
    for x, w_, h_, sd in ((10, 120, 150, 1), (634, 120, 170, 2)):
        q = rockpile(w_, h_, "a4near", sd, .1, 3); c.blit(q, x - w_ / 2, 262 - h_)
    vignette(c, .9)
    ember_bits(c, 70, 8, "a4glow", 330)
    return c


@bg
def act4_boss():
    """Standing under the wound in the sky."""
    c = new()
    cosmos(c, 23, 320, 100)
    d = np.hypot((c.X - 320) / 1.15, c.Y - 96)
    ang = np.arctan2(c.Y - 96, c.X - 320)
    # spiral accretion of torn sky
    v = 4.7 - d / 36.0 + 1.2 * np.sin(ang * 3 + d / 17.0) + (fbm(c.X, c.Y, 22, 3) - .5) * 2.4
    m = v > 1.0
    c.bands(np.clip(v, 0, 3), "a4glow", m & (d < 210), .5)
    c.bands(np.clip(2.6 - d / 40.0 + (fbm(c.X, c.Y, 16, 8) - .5) * 1.4, 0, 1), "a4sky", d + (fbm(c.X, c.Y, 14, 2) - .5) * 30 < 52, .3)
    c.part(ell(320, 96, 13), "a4glow", flat=4, line=None, shadow=0, fixed=True); c.part(ell(320, 96, 9), "a4glow", flat=5, line=None, shadow=0, fixed=True)
    # shards of broken sky: cracks of light
    r = random.Random(3)
    for k in range(12):
        a = k * .5236 + r.uniform(-.2, .2)
        q = [(320 + math.cos(a) * 58, 96 + math.sin(a) * 50)]
        for j in range(5):
            a += r.uniform(-.35, .35)
            q.append((q[-1][0] + math.cos(a) * r.randint(18, 40), q[-1][1] + math.sin(a) * r.randint(12, 26)))
        c.line(q, "a4glow", 5 if k % 2 else 4, fixed=False)
    floaters(c, ((84, 80, 34, 1), (170, 40, 16, 2), (208, 120, 13, 3), (596, 170, 24, 4), (560, 60, 14, 5), (32, 150, 20, 6), (262, 66, 9, 7), (620, 40, 20, 8)), "a4near", .16)
    ridge(c, "a4near", 214, 14, 30, 6, 2, jag=2.0)
    haze(c, "a4glow", 196, 244, 2, .45, 7)
    ground(c, "a4far", 236, 63, 2.0, wav=3)
    m = (c.Y > 258) & (c.ramp == RID["a4far"]); c.lev[m] = np.maximum(c.lev[m] - 1, 0)
    for k in range(17):       # floor fractures run toward the star
        x = k * 42 - 10
        q = [(x + (320 - x) * .02, 360)]
        for j in range(5):
            t = (j + 1) / 5
            q.append((x + (320 - x) * t * .55 + r.randint(-9, 9), 360 - 118 * t))
        c.line(q, "a4glow", 1 if k % 3 else 3, fixed=False)
    for s_ in (-1, 1):        # great broken ribs closing over the arena
        for k, (q, rr) in enumerate(((330, 13), (292, 10), (262, 7))):
            X = lambda u: 320 + s_ * u
            c.part(limb([(X(q), 262 - k * 4, rr), (X(q + 14), 160, rr * .95), (X(q - 14), 66, rr * .75), (X(q - 70), 10 + k * 14, rr * .3)]), "a4near", lo=0, line=None, amb=.12 - k * .02, tex=grain(.15, 5))
    for x, w_, h_, sd in ((60, 60, 52, 3), (584, 64, 58, 5), (110, 30, 22, 7), (534, 34, 26, 9)):
        q = crystal_cluster(w_, h_, "a4glow", sd); c.blit(q, x - w_ / 2, 250 - h_, d=-1)
    vignette(c, 1.0)
    ember_bits(c, 130, 18, "a4glow", 340)
    return c


# ------------------------------------------------------------------ TITLE and friends
def cliff(c, pts, ramp, seed, amb=0.0, grass=None):
    m = c.part(poly(pts), ramp, lo=0, tex=rock(20, .5, .2, seed), line=None, amb=amb)
    if grass:
        top = m & ~_sh(m, 0, 5)
        c.fill(top & (noise(c.X, c.Y, 4, seed) > .2), grass, 3); c.fill(m & ~_sh(m, 0, 2), grass, 4)
    return m


@bg
def title():
    """Dusk over the sea: the Spine, and the star that never finished falling."""
    c = new()
    v = c.Y / 44.0 + (fbm(c.X * .3, c.Y * 1.8, 34, 6) - .5) * 1.5
    c.bands(np.clip(v, 0, 5), "a4sky", c.Y < 232, .55)
    g = np.hypot((c.X - 400) / 300.0, (c.Y - 236) / 92.0)
    c.bands(np.clip(5.6 - g * 4.6 + (fbm(c.X * .3, c.Y * 2.2, 20, 3) - .5) * 1.4, 0, 5), "a4glow", (g + (fbm(c.X * .3, c.Y * 2, 22, 4) - .5) * .5 < 1) & (c.Y < 232), .5)
    stars(c, 230, 12, 170, 12)
    # clouds
    n = fbm(c.X * .28, c.Y * 1.9, 30, 21)
    m = (n > .6) & (c.Y > 110) & (c.Y < 222); c.lev[m] = np.clip(c.lev[m] - 1, 0, 5)
    # the Spine
    pts = [(232, 236), (286, 206), (300, 188), (322, 184), (334, 152), (350, 146), (356, 122), (372, 116), (378, 90), (392, 84), (398, 62), (410, 58), (420, 66), (424, 92), (438, 100), (444, 126), (462, 134), (470, 160), (490, 168), (502, 192), (540, 206), (596, 236)]
    mt = c.part(poly(pts), "a4far", flat=1, line=None, shadow=0)
    f = fbm(c.X + c.Y * .9, c.Y * .35, 14, 5) + (410 - c.X) / 260
    c.lev[mt & (f > .55)] = 2; c.lev[mt & (f > .8)] = 3
    c.lev[mt & (c.Y > 210)] = np.minimum(c.lev[mt & (c.Y > 210)] + 1, 4)
    for x, y, a in ((334, 152, -1), (356, 122, -1), (378, 90, -1), (444, 126, 1), (470, 160, 1), (424, 92, 1), (300, 188, -1), (502, 192, 1)):     # vertebrae spurs
        c.part(poly([(x - 5, y + 8), (x + a * 13, y - 9), (x + 6, y + 6)]), "a4far", flat=2 if a < 0 else 1, line=None, shadow=0)
    for x, y in ((372, 178), (398, 196), (430, 186), (386, 146), (416, 158), (356, 204), (460, 206)):        # tiny lit windows / camps
        c.px(x, y, "ember", 5); c.px(x + 1, y, "ember", 4)
    # the star
    for k in range(5):
        t = 5 - k
        c.part(blob([(414 + k, 38), (440, 28 + t * 3), (500, 0 + t * 5), (580, -44 + t * 7, 1), (590, -60 - t * 6, 1), (500, -20 - t * 5), (430, 16 - t * 2)]), "a4glow", flat=min(4, k), line=None, shadow=0)
    star(c, 412, 38, 2.0, tail=False)
    glow(c, 412, 44, 66, 48)
    sea(c, "a4far", 232, H, 7, 1.6, light=404, lw=30)
    gl = (c.Y >= 233) & (np.abs(c.X - 404) < 34 + (c.Y - 232) * .55) & (noise(c.X * .4, c.Y * 3, 5, 9) > .6 + (np.abs(c.X - 404) / (34 + (c.Y - 232) * .55)) * .22)
    c.fill(gl, "a4glow", np.clip(4 - (np.abs(c.X - 404) / 28).astype(int), 2, 5))
    c.fill((c.Y == 232), "a4glow", 3)
    for x, y, w_, sd in ((560, 246, 70, 1), (622, 262, 96, 4), (250, 242, 40, 3)):
        q = rockpile(w_, w_ // 2, "a4near", sd, .1, 3); c.blit(q, x - w_ / 2, y - q.h + 2)
    # the cliff the heroes stand on
    cliff(c, [(-4, 262), (60, 258), (132, 262), (196, 270), (214, 280), (204, 296), (212, 316), (190, 334), (196, 364), (-4, 364)], "a4near", 7, .08, "moss")
    c.lev[(c.ramp == RID["moss"])] -= 1
    r = random.Random(4)
    for x in range(2, 206, 3):
        yy = np.argmax(c.ramp[240:, x] == RID["moss"]) + 240
        if r.random() < .6 and yy > 240:
            for k in range(r.randint(2, 6)):
                c.px(x + (k // 3) * r.choice((-1, 1)), yy - k, "moss", 2 + (k > 2))
    heroes(c, (("ptero", 40, "idle", 0), ("hyrax", 82, "idle", 0), ("dino", 131, "idle", 2), ("seal", 181, "idle", 1)), 264)
    fade = (c.X < 214) & (c.Y > 280) & ((c.Y - 280) / 60.0 > _hash(c.X, c.Y, 5)) & ~c.fix
    c.lev[fade] = np.maximum(c.lev[fade] - 1, 0)
    for x, y in ((300, 128), (318, 120), (286, 118), (560, 120), (574, 128)):     # distant pterosaurs
        c.stamp(x, y, ["k.....k", ".kk.kk.", "...k..."])
    return c


@bg
def victory():
    """First dawn in 66 million years."""
    c = new()
    g = np.hypot((c.X - 320) / 380.0, (c.Y - 214) / 200.0)
    c.bands(np.clip(5.4 - g * 4.0 + (fbm(c.X * .3, c.Y * 2, 30, 6) - .5) * 1.4, 0, 5), "gold", None, .5)
    m = (c.ramp == RID["gold"]) & (c.lev < 4); c.ramp[m] = RID["pink"]; c.lev[m] = np.minimum(c.lev[m] + 1, 4)
    top = np.clip((130 - c.Y) / 26.0 + (fbm(c.X * .3, c.Y * 1.6, 34, 9) - .5) * 2, 0, 5)
    c.bands(np.clip(5 - top, 1, 5), "pink", top > 1.1, .5)
    c.bands(np.clip(6.0 - top, 1, 4), "violet", top > 3.0, .5)
    for k in range(14):       # rays
        a = math.radians(-170 + k * 12.3)
        t = np.abs(np.arctan2(c.Y - 210, c.X - 320) - a)
        m = (t < .035) & (c.Y < 214) & ((c.X + c.Y) % 2 == 0); c.lev[m] = np.minimum(c.lev[m] + 1, 5)
    c.part(ell(320, 208, 40, 40), "gold", flat=5, line=None, shadow=0, fixed=True); c.part(ell(320, 208, 34, 34), "bone", flat=5, line=None, shadow=0, fixed=True)
    n = fbm(c.X * .25, c.Y * 1.8, 34, 14)
    for t, l in ((.58, 4), (.64, 5)):
        m = (n > t) & (c.Y > 60) & (c.Y < 190) & (np.hypot(c.X - 320, c.Y - 208) > 44); c.fill(m, "pink", l)
    ridge(c, "a1far", 218, 9, 70, 5, 4); ridge(c, "a1far", 228, 10, 44, 8, 3)
    sea(c, "blue", 230, 300, 5, 3, light=320, lw=46)
    m = (c.Y >= 230) & (c.Y < 300) & (np.abs(c.X - 320) < 60) & (noise(c.X * .4, c.Y * 3, 5, 9) > .5); c.fill(m, "gold", 5)
    h = ground(c, "fern", 268, 15, 2.6, wav=6)
    tufts(c, h, "fern", 3, 3, .5, (3, 9))
    r = random.Random(5)
    for k in range(130):       # flowers
        x, y = r.randint(0, W - 4), r.randint(274, 350)
        rp = r.choice(("pink", "gold", "violet", "bone")); c.stamp(x, y, [".a.", "aba", ".a.", ".g."], keys={"a": (rp, 4), "b": ("ember", 5)})
    for x, s_, sd in ((-6, 66, 3), (644, 70, 4), (70, 40, 5), (574, 42, 6)):
        f = fern("fern", s_, 2, sd); c.blit(f, x - f.w / 2, 300 - f.h + (s_ > 60) * 20)
    c.part(ell(320, 296, 150, 9), "fern", flat=1, line=None, shadow=0)
    heroes(c, (("ptero", 208, "cast", 1), ("hyrax", 282, "cast", 1), ("dino", 356, "cast", 1), ("seal", 432, "cast", 1)), 296)
    for k in range(70):
        x, y = r.randint(0, W), r.randint(0, 250); c.px(x, y, r.choice(("gold", "pink", "bone")), 5); c.px(x + 1, y, "gold", 4)
    return c


@bg
def defeat():
    """What the four of you left behind."""
    c = new()
    cosmos(c, 41, 470, 60)
    c.lev = np.maximum(c.lev - (~c.fix).astype(int), 0)
    star(c, 470, 60, 2.6); glow(c, 470, 60, 90, 70)
    ridge(c, "a4far", 196, 18, 60, 15, 1, jag=1.4); ridge(c, "a4near", 220, 16, 50, 19, 2, jag=1.0)
    haze(c, "a4far", 190, 252, 2, .5, 2)
    h = ground(c, "a4near", 246, 27, 2.6, wav=5)
    tufts(c, h, "a4near", 3, 3, .3, (3, 9))
    glow(c, 320, 292, 150, 26)
    for x, s_, sd in ((30, 60, 3), (612, 66, 4)):
        f = fern("a4near", s_, 2, sd); c.blit(f, x - f.w / 2, 270 - f.h)
    q = P(200, 90)
    # cairn with Rexa's scarf, Marlow's helmet + trident, Pip's satchel, Kite's goggles
    for x, y, a, b, sd in ((100, 78, 34, 13, 1), (94, 60, 27, 11, 2), (104, 45, 20, 9, 3), (99, 32, 13, 7, 4)):
        q.part(blob([(x - a, y), (x - a * .7, y - b), (x + a * .5, y - b * 1.1), (x + a, y - b * .1), (x + a * .7, y + b * .7), (x - a * .7, y + b * .7)]), "stone", tex=rock(9, .4, .2, sd))
    q.part(limb([(48, 88, 1.4), (66, 6, 1.4)], smooth=False), "gold")
    for dx in (-5, 0, 5):
        q.line([(65 + dx, 10), (67 + dx, -1)], "gold", 4)
    q.line([(60, 10), (71, 12)], "gold", 3, w=2)
    q.part(blob([(80, 46), (90, 42), (112, 46), (128, 40), (130, 47), (112, 54), (88, 51)]), "teal", con=1.1); q.part(blob([(120, 44), (140, 48), (154, 40, 1), (150, 50), (157, 56, 1), (136, 56), (122, 52)]), "teal", con=1.1)
    q.part(blob([(86, 28, 1), (88, 14), (100, 8), (114, 14), (118, 30, 1), (108, 24), (96, 25)]), "gold", con=1.2); q.part(blob([(100, 9), (110, 0), (124, 4), (120, 12), (108, 12)]), "red", con=1.2)
    q.part(blob([(138, 68, 1), (160, 66, 1), (162, 84), (140, 86)]), "red"); q.part(blob([(137, 67, 1), (161, 65, 1), (160, 75), (148, 78), (138, 75)]), "red", amb=.1); q.part(rect(148, 74, 4, 5), "gold", flat=4)
    q.line([(70, 60), (78, 63), (104, 63), (124, 58)], "fur", 2, w=2)      # Kite's goggles, hung where they catch the light
    for x in (83, 97):
        q.part(ell(x, 67, 6, 5.6), "gold", con=1.3, amb=.05); q.part(ell(x, 67, 3.9, 3.6), "teal", flat=3, line=None, shadow=0); q.stamp(x - 2, 65, ["CC", "C."])
    q.finish(); c.blit(q, 220, 212)
    r = random.Random(9)
    for k in range(240):       # rain
        x, y = r.randint(0, W), r.randint(-10, 330)
        c.line([(x, y), (x - 2, y + r.randint(5, 10))], "a4far", 4 if k % 3 else 5, fixed=False)
    vignette(c, 1.2)
    return c


@bg
def map():      # noqa: A001 - asset name
    """Parchment: worn edges, faint survey of the mountain. No ink where the nodes go."""
    c = new()
    # table under the parchment
    v = 1.6 + (noise(c.X * .25, c.Y * 3.0, 6, 3) - .5) * 1.8 - (c.Y % 46 < 2) * 1.0
    c.bands(np.clip(v, 0, 3), "fur", None, .2)
    x = np.arange(W); y = np.arange(H)
    e1 = 12 + (fbm(x, 0 * x, 18, 4) - .5) * 14 + (_hash(x // 2, 0, 3) > .9) * 3
    e2 = H - 12 - (fbm(x, 0 * x, 18, 7) - .5) * 14 - (_hash(x // 2, 0, 9) > .9) * 3
    f1 = 20 + (fbm(y, 0 * y, 18, 5) - .5) * 14
    f2 = W - 20 - (fbm(y, 0 * y, 18, 6) - .5) * 14
    M = (c.Y > e1[None, :]) & (c.Y < e2[None, :]) & (c.X > f1[:, None]) & (c.X < f2[:, None])
    sh = _sh(M, 4, 5) & ~M; c.lev[sh] = np.maximum(c.lev[sh] - 1, 0)
    d = np.minimum(np.minimum(c.Y - e1[None, :], e2[None, :] - c.Y), np.minimum(c.X - f1[:, None], f2[:, None] - c.X))
    v = 3.85 + (fbm(c.X, c.Y, 60, 11, 4) - .5) * 1.1 - 2.0 * np.exp(-d / 9.0) + (fbm(c.X, c.Y, 7, 2) - .5) * .5
    c.bands(np.clip(v, 1, 5), "bone", M, .25)
    c.fill(M & (d < 1.6), "fur", 3); c.fill(M & (d >= 1.6) & (d < 3), "bone", 2)
    for fx in (212, 424):       # fold creases
        m = M & (np.abs(c.X - fx) < 1); c.lev[m] = np.maximum(c.lev[m] - 1, 1); m = M & (c.X == fx + 1); c.lev[m] = 5
    def ink(q, l=2, **k):
        c.line(q, "bone", l, fixed=False, **k)
    # mountain survey, faint, off to the sides
    for bx, by, s_ in ((64, 250, 1.0), (572, 262, 1.1), (84, 120, .7), (566, 118, .8), (110, 300, .6), (528, 318, .6)):
        ink([(bx - 34 * s_, by), (bx - 14 * s_, by - 34 * s_), (bx - 6 * s_, by - 30 * s_), (bx + 4 * s_, by - 54 * s_), (bx + 14 * s_, by - 30 * s_), (bx + 22 * s_, by - 32 * s_), (bx + 38 * s_, by)])
        for k in range(5):
            ink([(bx + (6 + k * 5) * s_, by - (44 - k * 8) * s_), (bx + (10 + k * 6) * s_, by - (32 - k * 7) * s_)], 2)
    for bx, by in ((60, 180), (586, 186), (100, 190), (548, 196), (70, 330), (590, 330)):
        for k in range(3):
            ink([(bx - 10 + k * 8, by), (bx - 7 + k * 8, by - 3), (bx - 3 + k * 8, by)], 3)
    # sea serpent
    for k in range(3):
        ink([(496 + k * 22, 60), (502 + k * 22, 50), (510 + k * 22, 50), (516 + k * 22, 60)], 2, smooth=True)
    ink([(562, 60), (566, 46), (574, 42), (582, 46), (574, 50), (570, 60)], 2, smooth=True)
    # compass rose
    cx, cy = 70, 64
    for k in range(8):
        a = k * math.pi / 4; L = 22 if k % 2 == 0 else 13
        c.part(poly([(cx, cy), (cx + math.cos(a - .28) * 7, cy + math.sin(a - .28) * 7), (cx + math.cos(a) * L, cy + math.sin(a) * L)]), "bone", flat=2, line=None, shadow=0)
        c.part(poly([(cx, cy), (cx + math.cos(a + .28) * 7, cy + math.sin(a + .28) * 7), (cx + math.cos(a) * L, cy + math.sin(a) * L)]), "red" if k == 6 else "bone", flat=3, line=None, shadow=0)
    for k in range(60):
        a = k * math.pi / 30; c.px(cx + math.cos(a) * 26, cy + math.sin(a) * 26, "bone", 2)
    # paw print stain, ring stain, wax seal
    m = np.abs(np.hypot(c.X - 552, (c.Y - 236)) - 20) < 1.2; c.lev[m & M & (_hash(c.X // 4, c.Y // 4, 2) > .3)] = 3
    c.part(blob([(596, 322), (604, 312), (616, 314), (620, 326), (610, 336), (598, 332)]), "red", con=1.2); c.stamp(603, 319, ["R.R.R", "R.R.R", ".RRR.", "RRRRR", ".RRR."])
    for x_, y_ in ((26, 16), (612, 14), (24, 340)):
        c.part(ell(x_, y_, 4, 4), "gold", con=1.3)
    return c


@bg
def shop():
    """The Last Dodo's Emporium."""
    c = new()
    v = 1.3 + (fbm(c.X, c.Y, 40, 3) - .5) * 2.0
    c.bands(np.clip(v, 0, 3), "clay", None, .3)
    for x in range(0, W, 40):      # tent cloth folds
        t = c.X - x - 10 * np.sin(c.Y / 80.0 + x)
        m = (t > 0) & (t < 20); c.fill(m & (c.Y < 238), "clay", np.clip(1 + (t < 4).astype(int) - (t > 15), 0, 5).astype(int)); m = (t >= 20) & (t < 40) & (c.Y < 238); c.fill(m, "violet", np.clip(1 - (t > 35).astype(int) + (t < 23), 0, 5).astype(int))
    glow(c, 150, 90, 130, 90); glow(c, 490, 90, 130, 90)
    # shelves with goods, left and right; middle kept plain for the wares
    r = random.Random(12)
    for x0, x1 in ((8, 128), (512, 632)):
        for y in (92, 142, 192):
            c.part(rect(x0, y, x1 - x0, 5), "fur", line=None, amb=.05); c.fill((c.X >= x0) & (c.X < x1) & (c.Y >= y + 5) & (c.Y < y + 8), "fur", 0)
            x = x0 + 6
            while x < x1 - 14:
                k = r.randint(0, 6); rp = r.choice(("teal", "pink", "ember", "blue", "fern", "violet", "gold"))
                q = P(18, 30)
                if k <= 1:
                    q.part(rect(7, 10, 4, 8), "steel", lo=3); q.part(ell(9, 22, 6, 6.4), rp, con=1.1); q.part(rect(6, 8, 6, 3), "fur"); q.stamp(6, 19, ["w", "w"])
                elif k == 2:
                    q.part(blob([(4, 29), (3, 18), (7, 12), (12, 12), (15, 18), (14, 29)]), rp, con=1.1); q.part(rect(5, 10, 8, 3), "bone")
                elif k == 3:
                    for j in range(3):
                        q.part(rect(3 + j * 4, 13 + j % 2 * 2, 4, 17 - j % 2 * 2), ("red", "teal", "gold")[j])
                elif k == 4:
                    q.part(ell(9, 21, 5.6, 8), rp); q.stamp(6, 17, ["w..", "..w", "w.."])
                elif k == 5:
                    q.part(blob([(2, 29), (4, 18), (9, 14), (14, 18), (16, 29)]), "bone"); q.stamp(5, 20, ["kk..kk", "kk..kk", "......", ".k.k.k"])
                else:
                    q.part(blob([(3, 29), (3, 20), (8, 17), (14, 20), (15, 29)]), "fur"); q.part(rect(5, 15, 8, 3), "red")
                q.finish(); c.blit(q, x, y - 30); x += r.randint(17, 23)
        for x in (x0 - 4, x1):
            c.part(rect(x, 40, 5, 204), "fur", tex=bark(.2, 3), line=None)
    # awning
    for k in range(17):
        x = k * 40 - 20
        c.part(blob([(x, -4, 1), (x + 40, -4, 1), (x + 40, 26, 1), (x + 30, 38), (x + 10, 38), (x, 26, 1)]), "red" if k % 2 else "bone", con=1.05, line="full", amb=-.06)
    for x, y in ((90, 48), (214, 44), (320, 40), (426, 44), (550, 48)):
        c.line([(x, 30), (x, y)], "fur", 1); lantern(c, x, y + 6)
        glow(c, x, y + 12, 40, 34)
    # floor + rug
    ground(c, "fur", 238, 15, 2.2, wav=0)
    for y in range(246, H, 14):
        m = (c.Y == y) & (c.ramp == RID["fur"]); c.lev[m] = np.maximum(c.lev[m] - 1, 0)
    m = np.hypot((c.X - 340) / 250.0, (c.Y - 300) / 42.0); c.fill(m < 1, "red", 2); c.fill((m < .95) & (m > .88), "gold", 3); c.fill((m < .6) & (m > .55), "gold", 3); c.fill((m < .85) & (_hash(c.X // 7, c.Y // 5, 4) > .86), "red", 3)
    # the dodo, behind a counter on the left
    q = P(110, 130)
    q.part(blob([(74, 74), (92, 60), (100, 66, 1), (94, 74), (104, 82, 1), (84, 90)]), "bone", tex=feathers(.2, 5, 4))
    q.part(blob([(22, 128), (20, 88), (36, 66), (62, 62), (84, 80), (90, 128)]), "steel", tex=feathers(.2, 7, 5), con=1.05)
    q.part(blob([(26, 128), (28, 92), (44, 80), (56, 92), (58, 128)]), "violet", con=1.1); q.part(blob([(58, 128), (58, 96), (70, 78), (82, 92), (86, 128)]), "violet", amb=-.1)
    for y in (94, 104, 114):
        q.part(ell(57, y, 2, 2), "gold", con=1.2)
    q.part(limb([(50, 74, 13), (52, 54, 10), (48, 38, 11)]), "steel", tex=feathers(.18, 6, 5))
    q.part(blob([(36, 70), (52, 76), (70, 68), (68, 76), (52, 84), (38, 78)]), "red", con=1.2)
    q.part(blob([(28, 34), (36, 20), (54, 18), (64, 30), (60, 46), (42, 50), (30, 44)]), "steel", tex=feathers(.14, 6, 5), amb=.08)
    q.part(blob([(38, 28), (52, 28), (54, 42), (40, 46), (34, 40)]), "bone", line=None, shadow=0)
    q.part(blob([(40, 32), (22, 28), (6, 32), (0, 44), (4, 54, 1), (12, 46), (26, 46), (40, 46)]), "gold", con=1.15); q.part(blob([(0, 42), (6, 34), (14, 38), (10, 46), (4, 54, 1)]), "stone", con=1.1, amb=.05, line=None); q.line([(12, 45), (26, 44), (38, 44)], "gold", 0); q.px(20, 34, "gold", 0)
    q.stamp(42, 30, [".kkkkk.", "kwwkkkk", "kwkkkkk", "kkkkkwk", ".kkkkk."])
    q.line([(39, 27), (50, 26)], "steel", 1)
    q.part(ell(45, 32, 7, 7) - ell(45, 32, 5.6, 5.6), "gold", con=1.2, flat=4, line=None); q.line([(51, 36), (58, 48), (60, 62)], "gold", 4, smooth=True)
    q.part(blob([(24, 24), (36, 18), (62, 20), (70, 26), (50, 26)]), "teal", con=1.1); q.part(blob([(34, 20), (36, 6), (56, 4), (60, 20)]), "teal", con=1.1); q.part(limb([(35, 18, 1.6), (59, 19, 1.6)], smooth=False), "gold")
    q.part(blob([(56, 8), (66, -2), (74, 4), (66, 14), (58, 16)]), "pink", con=1.1)
    q.finish(); c.blit(q, 136, 104)
    c.part(rect(122, 206, 128, 40), "fur", tex=bark(.0, 3), line="full"); c.part(rect(116, 198, 140, 10), "clay", line="full", con=1.1, amb=.05)
    for x in range(134, 250, 18):
        c.line([(x, 209), (x, 244)], "fur", 1)
    q = P(120, 24)
    q.part(ell(18, 18, 6, 5), "gold"); q.part(ell(28, 20, 6, 4), "gold"); q.part(ell(22, 13, 6, 4), "gold", con=1.2); q.part(blob([(88, 23), (92, 12), (100, 10), (106, 14), (108, 23)]), "red"); q.part(rect(94, 7, 9, 4), "gold")
    q.finish(); c.blit(q, 124, 176)
    vignette(c, 1.0, top=False)
    return c


@bg
def rest():
    """Camp: fire, bedrolls, and a sky with the wrong number of stars."""
    c = new()
    cosmos(c, 9, 500, 40)
    star(c, 520, 44, 1.2)
    spine(c, 516, 216, 110, 160, "a4far", 1, 3)
    ridge(c, "a4far", 200, 14, 70, 3, 1)
    r = random.Random(2)
    for d, (rp, n, y, s_) in enumerate((("a4far", 20, 226, .7), ("a4near", 13, 246, 1.1))):       # conifers
        for i in range(n):
            x = i * W / (n - 1) + r.randint(-10, 10)
            if d and 170 < x < 470:
                continue
            h_ = r.randint(70, 120) * s_
            for k in range(6):
                t = k / 6
                yy = y - h_ * (1 - t); ww = (6 + 20 * t) * s_
                c.part(poly([(x - ww, yy + h_ * .24), (x, yy), (x + ww, yy + h_ * .24), (x, yy + h_ * .2)]), rp, flat=1 + d + (k % 2), line=None, shadow=0)
    h = ground(c, "moss", 240, 33, 1.3, wav=4)
    m = (c.ramp == RID["moss"]); lev = c.lev.copy()
    c.lev[m] = np.maximum(c.lev[m] - 1, 0)
    # firelight pool
    d = np.hypot((c.X - 320) / 210.0, (c.Y - 282) / 58.0)
    B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    up = np.floor(np.clip(3.2 - d * 3.2, 0, 3) + B[c.Y % 4, c.X % 4] * .8).astype(int)
    c.lev[m] = np.clip(c.lev[m] + up[m], 0, 5)
    mm = m & (d < .5); c.ramp[mm] = RID["gold"]; c.lev[mm] = np.clip(c.lev[mm] - 1, 1, 4)
    tufts(c, h, "moss", 1, 8, .3, (3, 8))
    # tent & log seats
    q = P(150, 110)
    q.part(poly([(10, 108), (62, 14), (140, 100), (120, 108)]), "clay", tex=bark(.12, 6), amb=-.12); q.part(poly([(10, 108), (62, 14), (92, 108)]), "ember", hi=4, amb=-.12, tex=bark(.12, 6)); q.part(poly([(38, 108), (62, 36), (74, 108)]), "ash", lo=0, hi=1)
    q.part(limb([(62, 18, 1.6), (58, 2, 1.4)], smooth=False), "fur"); q.part(limb([(60, 18, 1.6), (68, 2, 1.4)], smooth=False), "fur"); q.stamp(100, 60, ["ggggg", "ggggg", "ggggg", "ggggg"])
    q.finish(); c.blit(q, 62, 158)
    for x, y, a in ((196, 284, 1), (404, 288, -1)):
        q = P(70, 26); q.part(limb([(9, 14, 9), (58, 16, 9)], smooth=False), "fur", tex=bark(.3, 4)); q.part(ell(9 if a < 0 else 59, 15, 6.4, 8.6), "gold", amb=-.05); q.line([(6 if a < 0 else 56, 13), (12 if a < 0 else 62, 14)], "gold", 1); q.finish(); c.blit(q, x, y - 20)
    # campfire
    q = P(90, 100)
    for k in range(9):
        a = k / 8 * math.pi; q.part(ell(45 - math.cos(a) * 34, 86 + math.sin(a) * 9, 7, 5), "stone", tex=rock(5, .4, .2, k))
    q.part(limb([(20, 86, 4), (68, 78, 4)], smooth=False), "fur", tex=bark(.3, 3)); q.part(limb([(70, 86, 4), (24, 78, 4)], smooth=False), "fur", tex=bark(.3, 3))
    for x, hh, w_, l in ((32, 38, 18, 2), (58, 42, 18, 2), (45, 66, 26, 2), (38, 34, 14, 4), (52, 40, 14, 4), (45, 28, 12, 5)):
        q.part(blob([(x - w_ * .5, 80), (x - w_ * .55, 80 - hh * .3), (x - 1, 80 - hh * .6), (x + 3, 80 - hh, 1), (x + w_ * .4, 80 - hh * .5), (x + w_ * .55, 80 - hh * .22), (x + w_ * .4, 82)]), "ember", lo=l, line="sel" if l == 2 else None, shadow=0)
    q.finish(); c.blit(q, 275, 206)
    # pot on a tripod
    for x in (292, 348):
        c.line([(x, 290), (320, 196)], "fur", 1, w=2)
    c.line([(320, 198), (320, 212)], "stone", 1)
    q = P(34, 24); q.part(blob([(3, 5), (31, 5), (30, 16), (22, 22), (12, 22), (4, 16)]), "stone", con=1.1); q.part(limb([(3, 5, 2), (31, 5, 2)], smooth=False), "stone", amb=.15); q.part(ell(17, 4, 11, 2), "moss", flat=4, line=None); q.finish(); c.blit(q, 303, 210)
    for k in range(3):
        for j in range(8):
            c.px(312 + k * 8 + math.sin(j * .9 + k) * 2.5, 206 - j * 3 - k * 2, "a4far", 5 - j // 3)
    vignette(c, 1.0)
    for k in range(60):
        x = 320 + r.gauss(0, 46); c.px(x, r.randint(70, 240), "ember", r.choice((3, 4, 5)))
    return c


@bg
def treasure():
    """A dry sea-cave; one shaft of light; one chest."""
    c = new()
    sky(c, "ash", 320, 150, 330, 210, wob=1.2, seed=3, hi=3.4, lo=0)
    m = c.Y >= 0; n = rock(40, .8, .3, 3)(c.X.astype(float), c.Y.astype(float), np.full((H, W), .5))
    c.lev = np.clip(c.lev + np.round((n - .5) * 2.2).astype(int), 0, 4)
    # opening in the roof
    c.part(blob([(270, -6), (380, -6), (372, 14), (350, 22), (330, 16), (300, 24), (282, 12)]), "a1sky", flat=5, line=None, shadow=0)
    x_ = 325 + (c.X - 325)
    w1, w2 = 268 - c.Y * .28, 376 + c.Y * .32
    B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    beam = (c.X > w1) & (c.X < w2) & (c.Y > 8) & (c.Y < 262); soft = np.minimum(c.X - w1, w2 - c.X) / 26.0
    k = beam & (soft > B[c.Y % 4, c.X % 4]); c.ramp[k] = RID["a1mid"]; c.lev[k] = np.clip(c.lev[k] + 1, 1, 4)
    k = beam & (np.minimum(c.X - w1, w2 - c.X) > 30) & (B[c.Y % 4, c.X % 4] < .62); c.lev[k] = np.clip(c.lev[k] + 1, 2, 5)
    r = random.Random(7)
    for i in range(26):       # stalactites
        x = i * 26 + r.randint(-8, 8); k_ = abs(x - 325) / 325; l = 18 + 110 * k_ ** 1.3 * r.uniform(.5, 1.1)
        if k_ < .17:
            continue
        c.part(limb([(x, -6, 8 + l * .06), (x + 1, l * .6, 4 + l * .02), (x, l, 1)]), "stone", lo=0, hi=4, line=None, tex=grain(.2, 4), amb=-.12)
    h = ground(c, "stone", 238, 9, 1.6, wav=5, edge=3)
    glow(c, 322, 262, 120, 26, 1); glow(c, 322, 262, 70, 16, 1)
    # hoard
    for k_ in range(420):
        a = r.gauss(0, 1); x = 322 + a * 74; y = 268 - 26 * math.exp(-(a * .9) ** 2) * r.random() + r.randint(0, 8)
        c.part(ell(x, y, 3, 1.8), "gold", flat=r.choice((2, 3, 3, 4)), line="sel", shadow=0); c.px(x - 1, y - 1, "gold", 5)
    for x, y, rp in ((236, 262, "pink"), (262, 256, "teal"), (392, 258, "violet"), (410, 266, "ember"), (372, 268, "blue"), (284, 270, "red")):
        q = P(12, 11); q.part(poly([(1, 4), (4, 1), (8, 1), (11, 4), (6, 10)]), rp, flat=3, line=None); q.part(poly([(1, 4), (4, 1), (6, 4), (6, 10)]), rp, flat=5, line=None, shadow=0); q.finish(); c.blit(q, x, y - 6)
    q = P(96, 72)       # the chest, closed
    q.part(blob([(8, 66, 1), (8, 34, 1), (88, 34, 1), (88, 66, 1)]), "clay", con=1.0); q.part(blob([(6, 36, 1), (8, 18), (20, 8), (76, 8), (88, 18), (90, 36, 1)]), "clay", con=1.1, amb=.06)
    for y in (16, 25, 45, 55):
        q.line([(10, y), (86, y)], "clay", 1, over=True)
    for x in (14, 74):
        q.part(blob([(x, 67, 1), (x, 16), (x + 2, 8), (x + 8, 8), (x + 9, 16), (x + 9, 67, 1)]), "gold", con=1.1)
        for y in (14, 28, 42, 60):
            q.px(x + 4, y, "gold", 5); q.px(x + 4, y + 1, "gold", 1)
    q.part(blob([(5, 33, 1), (91, 33, 1), (91, 39, 1), (5, 39, 1)]), "gold", con=1.1); q.part(blob([(40, 30), (56, 30), (56, 46), (48, 51), (40, 46)]), "gold", con=1.2, amb=.1); q.stamp(46, 36, [".kk.", "kkkk", ".kk.", ".kk.", ".kk."])
    q.finish(); c.blit(q, 274, 200)
    for x, w_, h_, sd in ((60, 110, 70, 2), (590, 120, 84, 3), (150, 60, 30, 5), (500, 56, 26, 6)):
        q = rockpile(w_, h_, "stone", sd, -.15, 4); c.blit(q, x - w_ / 2, 262 - h_)
    for x in (96, 552, 40):
        f = fern("a1mid", 20, 2, x); c.blit(f, x - f.w / 2, 256 - f.h)
    vignette(c, 1.2)
    for k_ in range(60):
        y = r.randint(16, 250); c.px(r.randint(int(272 - y * .26), int(372 + y * .3)), y, "gold", 5)
    return c


@bg
def event():
    """A fork in the path: old standing stones in mist. Quiet, so text can sit on it."""
    c = new()
    v = .8 + c.Y / 62.0 + (fbm(c.X * .3, c.Y * 1.7, 36, 5) - .5) * 1.4
    c.bands(np.clip(v, 0, 5), "a2sky", None, .5)
    g = np.hypot((c.X - 320) / 190.0, (c.Y - 190) / 110.0)
    c.bands(np.clip(6.6 - g * 4.4 + (fbm(c.X * .3, c.Y * 1.7, 30, 2) - .5) * 1.2, 0, 5), "a2sky", 6.6 - g * 4.4 > v, .55)
    c.part(ell(320, 160, 26, 26), "a1sky", flat=5, line=None, shadow=0)
    stars(c, 60, 4, 80, 3)
    ridge(c, "a2far", 176, 20, 90, 6, 2); ridge(c, "a2mid", 198, 16, 70, 8, 2)
    r = random.Random(6)
    for i in range(18):
        x = i * 38 + r.randint(-9, 9)
        if abs(x - 320) < 70:
            continue
        hh = r.randint(60, 120); c.part(limb([(x + r.randint(-6, 6), 232 - hh, 1), (x, 236, 2.6)], smooth=False), "a2mid", flat=1, line=None, shadow=0)
        lm = leafmass(r.randint(40, 70), r.randint(30, 50), "a2mid", i, s=(6, 12)); c.blit(lm, x - lm.w / 2, 226 - hh - lm.h / 2, d=-1)
    haze(c, "a2sky", 176, 244, 4, .6, 3)
    h = ground(c, "a1soil", 236, 19, 2.6, wav=4)
    m = (np.abs(c.X - 320 - np.sin(c.Y / 19.0) * 14) < 16 + (c.Y - 236) * .72) & (c.Y > h[None, :]); c.ramp[m] = RID["gold"]; c.lev[m] = np.clip(c.lev[m] - 1, 1, 4)
    for x, w_, hh, sd in ((150, 34, 104, 1), (206, 28, 74, 2), (434, 30, 80, 3), (492, 38, 112, 4), (84, 40, 128, 5), (560, 42, 134, 6)):
        q = P(w_ + 10, hh + 6); q.part(poly([(4, hh + 6), (6, 16), (w_ * .35, 3), (w_ * .8, 7), (w_ + 4, 20), (w_ + 6, hh + 6)]), "a2near", lo=0, tex=rock(13, .35, .2, sd), line=None, amb=.05)
        g = {0: [(0, 0), (6, 6), (0, 12), (-6, 6), (0, 0)], 1: [(-5, 0), (5, 0), (0, 10), (-5, 0)], 2: [(0, 0), (0, 14), (-5, 9)]}[sd % 3]
        cx, cy = w_ / 2 + 4, hh * .36; q.line([(cx + a, cy + b) for a, b in g], "teal", 4); q.line([(cx - 5, cy + 22), (cx + 5, cy + 22)], "teal", 3); q.line([(cx - 3, cy + 27), (cx + 3, cy + 27)], "teal", 3)
        c.blit(q, x - w_ / 2 - 5, 250 - hh); f = fern("a1near", 12, 3, x); c.blit(f, x - 24, 254 - f.h)
    tufts(c, h, "fern", 2, 9, .35, (2, 7))
    haze(c, "a2sky", 226, 262, 3, .3, 12)
    vignette(c, 1.1)
    for x, s_ in ((-4, 70), (644, 74)):
        f = fern("a1fg", s_, 2, 5); c.blit(f, x - f.w / 2, 366 - f.h)
    return c


# ------------------------------------------------------------------ THE SALTMARSH: tide flats under low grey-gold light
def mangrove(c, x, y, h, ramp, seed, lev=2, s=1.0, crown=1.0, amb=0.0):
    """A mangrove standing on its own knees: stilt roots, a crooked trunk, a flat crown."""
    r = random.Random(seed)
    k = y - h * .42                      # where the roots leave the trunk
    ln = r.uniform(-.12, .12) * h
    for i in range(int(7 * s) + 2):
        a = (i / (int(7 * s) + 1) - .5) * 2
        fx = x + a * h * .42 + r.uniform(-3, 3)
        c.part(limb([(x + a * 3 * s, k + r.uniform(-h * .12, h * .06), 1.9 * s), (x + (fx - x) * .7, k + h * .1, 1.6 * s), (fx, y + r.uniform(-1, 3), 1.1 * s)]), ramp, flat=max(0, lev - (i % 2)), line=None, shadow=0)
    c.part(limb([(x, k + h * .1, 3.4 * s), (x + ln * .4, y - h * .66, 3 * s), (x + ln, y - h * .9, 2 * s)]), ramp, lo=max(0, lev - 1), hi=lev + 1, line=None, shadow=0, tex=bark(.25, 4, seed), amb=amb)
    for sd in (-1, 1):
        c.part(limb([(x + ln * .5, y - h * .68, 2 * s), (x + ln + sd * h * .22, y - h * .86, 1.4 * s), (x + ln + sd * h * .34, y - h * .92, .8)]), ramp, flat=lev, line=None, shadow=0)
    w_ = int(h * .95 * crown)
    for j, (dx, dy, q) in enumerate(((-.26, .12, .7), (.28, .1, .7), (0, 0, 1))):
        lm = leafmass(int(w_ * q), int(h * .3 * q) + 14, ramp, seed + j, amb=amb, lo=max(0, lev - 2), hi=min(5, lev + 2), s=(5 * s + 2, 9 * s + 4))
        c.blit(lm, x + ln + dx * w_ - lm.w / 2, y - h + dy * h - lm.h / 2)


def reeds(c, x, y, n, h, ramp, lev, seed, spread=20, heads=True):
    """A clump of rushes, a few carrying cat-tails."""
    r = random.Random(seed)
    for i in range(n):
        xx, L, b = x + r.uniform(-spread, spread), h * r.uniform(.55, 1), r.uniform(-.28, .28)
        pts = [(xx + b * L * (t / 6) ** 2, y - L * t / 6) for t in range(7)]
        l = max(0, min(5, lev + r.choice((-1, 0, 0, 1))))
        c.line(pts, ramp, l, fixed=False)
        if L > h * .8:
            c.line([(a + 1, q) for a, q in pts[:4]], ramp, max(0, l - 1), fixed=False)
        if heads and i % 4 == 0:
            tx, ty = pts[-1]
            c.part(limb([(tx, ty + 1, 1.5), (tx + b, ty + h * .13 + 2, 1.5)], smooth=False), "fur", lo=1, hi=3, line=None, shadow=0)


def pools(c, L, water, rim, light=None, seed=1):
    """Tide pools: flat mirrors with a dark back lip and a glint at the front."""
    for x, y, w_, h_ in L:
        d = ((c.X - x) / w_) ** 2 + ((c.Y - y) / h_) ** 2 + (noise(c.X, c.Y * 2.5, 13, seed + int(x)) - .5) * .55
        m = d < 1
        v = 3.4 - (c.Y - y + h_) / (2 * h_) * 1.5 + (noise(c.X * .25, c.Y * 2.2, 5, seed) - .5) * 1.8
        if light is not None:
            v = v + 1.5 * np.exp(-((c.X - light) / 70.0) ** 2)
        c.bands(np.clip(v, 1, 5), water, m, .3)
        c.fill(m & (_sh(~m, 0, 1) | _sh(~m, 0, 2)), rim, 1)
        c.fill(~m & _sh(m, 0, 1) & (_hash(c.X // 5, c.Y, 3) > .25), rim, 5)


def hull(w, h, ramp, seed, amb=0.0, lo=0, planks=7, mast=True):
    """A stranded ship lying on its bilge, bow to the left, planking sprung open amidships."""
    c = P(w, h)
    b = h * .42
    m = c.part(blob([(2, b - h * .1, 1), (w * .16, b + h * .02), (w * .5, b + h * .1), (w * .8, b), (w * .97, b - h * .2, 1), (w * .99, h * .55), (w * .9, h + 6), (w * .2, h + 8), (w * .08, h * .74)]), ramp, lo=lo, line=None, amb=amb, con=.8)
    top = lambda x: b + h * .1 * math.sin(max(0, min(1, x / w)) * math.pi) - (h * .22 * max(0, x / w - .75) / .22)
    for k in range(1, planks):
        t = k / planks
        c.line([(x, top(x) + (h * 1.05 - top(x)) * t) for x in range(4, w - 2, 6)], ramp, max(0, lo + (0 if k % 2 else 1)), over=True, fixed=False)
    # a wound with ribs showing
    gx, gy = w * .58, h * .78
    g = c.part(blob([(gx - w * .14, gy - h * .06), (gx - w * .05, gy - h * .19, 1), (gx + w * .04, gy - h * .1), (gx + w * .13, gy - h * .17, 1), (gx + w * .16, gy + h * .1), (gx + w * .02, gy + h * .16, 1), (gx - w * .1, gy + h * .12)]), ramp, flat=max(0, lo - 0), line=None, shadow=0)
    for k in range(5):
        x = gx - w * .11 + k * w * .06
        c.line([(x, gy - h * .2), (x + 2, gy + h * .18)], ramp, lo + 2, fixed=False, over=True, w=1)
    for x in range(int(w * .12), int(w * .9), max(8, w // 16)):       # rail
        c.line([(x, top(x)), (x + 1, top(x) - h * .09)], ramp, lo + 2, fixed=False)
    c.line([(w * .1, top(w * .1) - h * .09), (w * .3, top(w * .3) - h * .09), (w * .5, top(w * .5) - h * .09)], ramp, lo + 3, fixed=False)
    e = m & ~_sh(m, 0, 1)
    c.lev[e] = min(5, lo + 4)
    if mast:
        c.part(limb([(w * .4, b + 6, w * .014 + 1), (w * .47, 4, w * .008 + .8)], smooth=False), ramp, lo=lo, line=None, shadow=0)
        c.line([(w * .33, h * .16), (w * .56, h * .22)], ramp, lo + 1, fixed=False, w=2)
        c.part(blob([(w * .35, h * .17, 1), (w * .5, h * .21, 1), (w * .5, h * .34, 1), (w * .45, h * .29), (w * .41, h * .38, 1), (w * .38, h * .29)]), ramp, lo=lo + 2, hi=lo + 4, line=None, shadow=0, amb=amb)
        c.line([(w * .47, 5), (w * .84, top(w * .84))], ramp, lo + 1, fixed=False); c.line([(w * .46, 8), (w * .1, top(w * .1))], ramp, lo + 1, fixed=False)
    return c


def gulls(c, L, ramp="a5near", lev=1):
    for x, y, b in L:
        c.stamp(x, y, ["a.....a", ".aa.aa.", "...a..."] if b else [".aa.aa.", "a..a..a"], keys={"a": (ramp, lev)})


@bg
def saltmarsh():
    """Low tide. Everything shines, nothing is quite solid."""
    c = new()
    sky(c, "a5sky", 250, 178, 430, 190, wob=.6, seed=14, lo=.3, hi=5.2)
    n = fbm(c.X * .28, c.Y * 1.9, 36, 33)                    # long slate cloud bars
    m = (n > .57) & (c.Y < 150); c.lev[m] = np.maximum(c.lev[m] - 1, 0)
    c.part(ell(250, 160, 17, 17), "a5sky", flat=5, line=None, shadow=0)
    m = (np.abs(c.Y - 162) < 2) | (np.abs(c.Y - 169) < 1); c.lev[m & (np.hypot(c.X - 250, c.Y - 160) < 17)] = 4
    spine(c, 436, 206, 104, 146, "a5far", 3, 6)
    star(c, 438, 56, .7)
    ridge(c, "a5far", 190, 9, 80, 4, 2)
    for x, h_, sd in ((38, 60, 1), (90, 46, 2), (132, 36, 3), (330, 26, 4), (366, 32, 5), (520, 40, 6), (566, 54, 7), (618, 62, 8)):
        mangrove(c, x, 204, h_, "a5far", sd, 2, .55, 1.2)
    haze(c, "a5sky", 172, 212, 4, .5, 6)
    # wet flats: bright sheets of water and bars of mud
    sea(c, "a5sky", 200, 244, 8, 3.2, light=250, lw=46)
    n = fbm(c.X * .22, c.Y * 2.4, 20, 9)
    m = (c.Y > 203) & (c.Y < 244) & (n > .55); c.fill(m, "a5far", 1); c.fill(m & _sh(~m, 0, 1), "a5far", 4)
    q = hull(128, 74, "a5mid", 3, .05, 0); c.blit(q, 430, 150)
    m = (c.Y > 220) & (c.Y < 227) & (np.abs(c.X - 494) < 74) & (noise(c.X * .3, c.Y * 2, 5, 2) > .38); c.fill(m, "a5far", 1)
    for x, h_, sd in ((158, 78, 11), (196, 48, 12)):
        mangrove(c, x, 230, h_, "a5mid", sd, 2, .8, 1.05)
    for x in (286, 300, 316, 334, 354, 378):                     # rotten jetty posts, walking out to nowhere
        k = (x - 270) / 110.0
        c.part(limb([(x, 214 - 10 * k, 1 + k), (x + (x % 3 - 1), 226 + 5 * k, 1 + k)], smooth=False), "a5mid", flat=1, line=None, shadow=0)
        c.px(x, 213 - 10 * k, "a5mid", 4)
    h = ground(c, "a5mud", 235, 44, 2.7, wav=4)
    # ripple marks left by the tide
    m = (c.Y > 246) & (np.sin(np.maximum(c.Y - 240, 0) ** .72 * 3.3 + 2.4 * fbm(c.X * .35, c.Y, 20, 2) * 3) > .72) & (noise(c.X, c.Y * 2, 26, 8) > .5)
    c.lev[m] = np.clip(c.lev[m] + 1, 0, 5)
    pools(c, ((88, 272, 74, 6), (520, 282, 96, 8), (300, 318, 84, 7), (196, 344, 70, 7), (610, 330, 60, 8)), "a5sky", "a5mud", 250, 5)
    tufts(c, h, "a5near", 3, 8, .22, (3, 8))
    # near mangroves frame the stage
    mangrove(c, 40, 262, 236, "a5near", 21, 2, 2.3, 1.0, -.05)
    mangrove(c, 624, 258, 210, "a5near", 25, 2, 2.0, 1.0, -.08)
    for x, y, n_, hh, sd in ((104, 250, 22, 46, 1), (142, 246, 12, 30, 2), (548, 250, 20, 40, 3), (506, 245, 10, 26, 4), (244, 241, 7, 18, 5), (420, 241, 8, 20, 6)):
        reeds(c, x, y, n_, hh, "a5near", 3, sd, 17 if hh > 28 else 9)
    r = random.Random(12)
    for k in range(9):              # shells and a stranded starfish or two
        x, y = r.randint(120, 540), r.randint(262, 336)
        c.stamp(x, y, [".Wb", "Wwb", "BbB"] if k % 3 else [".o.", "oOo", "o.o"])
    vignette(c, .9)
    for x, n_, hh, sd in ((4, 40, 92, 31), (636, 40, 100, 32), (84, 20, 54, 33), (560, 20, 58, 34)):
        reeds(c, x, 366, n_, hh, "a5fg", 2, sd, 34)
    gulls(c, ((330, 84, 1), (346, 92, 0), (316, 96, 0), (180, 112, 1), (520, 104, 0)))
    return c


@bg
def saltmarsh_boss():
    """The ship graveyard at the turn of the tide: a hull like a cathedral, and weather coming."""
    c = new()
    sky(c, "a5sky", 320, 196, 330, 150, wob=.9, seed=52, lo=.0, hi=5.4)
    n = fbm(c.X * .3 + c.Y * .2, c.Y * 1.5, 46, 17)
    v = 2.9 - c.Y / 66.0 + (n - .5) * 4.2                       # a shelf of storm overhead
    c.bands(np.clip(3.4 - v, 0, 4), "a5mid", v > 1.0, .5)
    e = (v > 1.0) & (v < 1.16); c.fill(e, "a5sky", 4)
    c.part(ell(320, 186, 30, 30), "a5sky", flat=5, line=None, shadow=0)
    shafts(c, 210, -.35, 6, seed=9, y1=206, w=(10, 26), gap=54)
    for x, w_, h_, sd, mr in ((118, 92, 60, 4, 0), (424, 110, 66, 5, 1), (228, 50, 34, 6, 1)):
        q = hull(w_, h_, "a5far", sd, .02, 0); c.blit(q, x, 210 - h_, mirror=bool(mr))
    haze(c, "a5sky", 176, 214, 4, .5, 3)
    sea(c, "a5mid", 206, 250, 31, 2.6, light=320, lw=34)
    m = (c.Y >= 207) & (c.Y < 240) & (np.abs(c.X - 320) < 46 + (c.Y - 206)) & (noise(c.X * .35, c.Y * 3, 5, 9) > .52); c.fill(m, "a5sky", 5)
    # the ribs of the great wreck, closing overhead on either side
    for k, (q, top_, rr) in enumerate(((168, 118, 4), (204, 86, 5.5), (244, 50, 7.5), (292, 6, 10))):
        for s_ in (-1, 1):
            X = lambda u: 320 + s_ * u
            rp, am = ("a5mid", -.12) if k < 2 else ("a5near", -.16)
            c.part(limb([(X(q - 6), 246 + k * 5, rr), (X(q + 16 + k * 3), 190 - k * 10, rr), (X(q + 6), 130 - k * 24 + 20, rr * .9), (X(q - 26 - k * 6), top_, rr * .6)]), rp, lo=0, line=None, tex=bark(.14, 7, k + 7), amb=am, con=.8)
            c.line([(X(q - 26 - k * 6) - 1, top_ - 3), (X(q - 24 - k * 6), top_ + 4)], rp, 4, fixed=False, w=2)
    r = random.Random(31)
    for y, k, a0, a1 in ((232, 0, 168, 330), (216, 1, 176, 330), (198, 2, 190, 262), (180, 3, 214, 330), (150, 4, 236, 330), (118, 5, 258, 330)):      # the planks still holding
        for s_ in (-1, 1):
            b0 = a0 + r.randint(-8, 10)
            for u in range(b0, a1):
                t = (u - 168) / 160.0
                yy = y + int(8 * t * t * (1 - k * .5)) - (0 if u > b0 + 6 else -((u * 7) % 4))
                wd = 5 + int(4 * t)
                for j in range(wd):
                    if u < b0 + 5 and (j * 3 + u) % 4 < 2: continue
                    l = 3 if j == 0 else (1 if j == wd - 1 else 2)
                    if _hash(u // 9, j, k) > .82 and 0 < j < wd - 1: l -= 1
                    c.px(320 + s_ * u, yy + j, "a5near", l)
            for u in (b0 + 14, b0 + 50): c.px(320 + s_ * u, y + 3, "a5near", 0)
    h = ground(c, "a5mud", 238, 73, 2.4, wav=3)
    pools(c, ((320, 300, 190, 17), (92, 278, 70, 6), (556, 276, 66, 6), (150, 344, 90, 8), (520, 342, 90, 8)), "a5mid", "a5mud", 320, 11)
    m = (c.Y > 286) & (c.Y < 314) & (c.ramp == RID["a5mid"]) & (noise(c.X * .3, c.Y * 3, 5, 4) > .48 + (np.abs(c.X - 320) / 62.0) ** 2 * .5); c.fill(m, "a5sky", 5)
    for x, y, w_, sd in ((74, 250, 54, 2), (572, 250, 58, 3), (118, 244, 22, 5), (524, 244, 24, 7)):
        q = rockpile(w_, w_ // 2, "a5near", sd, .02, 4); c.blit(q, x - w_ / 2, y - q.h + 5)
        for j in range(w_ // 5):        # barnacles
            c.px(x - w_ * .3 + (j * 7) % (w_ * .6), y - 4 - (j * 5) % (w_ // 4), "bone", 3)
    # an anchor somebody gave up on
    q = P(46, 60)
    for sh in (limb([(24, 8, 2.4), (20, 50, 2.6)], smooth=False), limb([(3, 34, 1), (7, 47, 3), (20, 52, 3.4), (34, 49, 3), (40, 37, 1)]), limb([(12, 14, 1.8), (36, 17, 1.8)], smooth=False), ell(24, 5, 4, 4) - ell(24, 5, 2, 2)):
        q.part(sh, "a5near", lo=1, hi=3, amb=-.1)
    q.speckle(q.ramp >= 0, "a5mud", .6, 4, 2); q.ramp[50:] = -1; q.finish(); c.blit(q, 428, 200)
    pools(c, ((448, 251, 26, 2),), "a5mid", "a5mud", 320, 11)
    tufts(c, h, "a5near", 3, 5, .16, (3, 9))
    for x, y, n_, hh, sd in ((60, 252, 20, 38, 1), (590, 252, 20, 42, 3), (186, 244, 8, 22, 4), (396, 243, 6, 16, 6)):
        reeds(c, x, y, n_, hh, "a5near", 3, sd, 18 if hh > 28 else 8)
    vignette(c, 1.2)
    for x, n_, hh, sd in ((2, 36, 88, 41), (640, 36, 92, 42)):
        reeds(c, x, 366, n_, hh, "a5fg", 2, sd, 36)
    gulls(c, ((282, 128, 1), (300, 118, 0), (362, 122, 1), (384, 108, 0), (262, 104, 0)))
    r = random.Random(3)
    for k in range(60):              # spray on the wind
        x, y = r.randint(0, W), r.randint(60, 240); c.px(x, y, "a5sky", 5)
        if k % 3 == 0: c.px(x + 1, y - 1, "a5sky", 4)
    return c


def paint(n):
    return BGS[n]().image().convert("RGB")


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor() as ex:
        for n, im in zip(sys.argv[2:] or list(BGS), ex.map(paint, sys.argv[2:] or list(BGS))):
            im.save(os.path.join(out, n + ".png"))
