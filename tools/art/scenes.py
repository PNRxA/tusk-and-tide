"""Painted backdrops for card art (66x40) and event scenes (240x135). One painter, any size."""
import math, random
import numpy as np
from scipy import ndimage as nd
from vec import Cv, tone, smooth, star_pts

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32


class Sc(Cv):
    def __init__(s, w, h, seed):
        super().__init__(w, h, 0, 0, 1); s.rng = random.Random(seed); s.u = h / 40; s.big = w > 100
        s.yy, s.xx = np.mgrid[0:h, 0:w]; s.a[..., 3] = 255; s.nr = np.random.RandomState(s.rng.randrange(1 << 30))

    def grad(s, cols, y0=0, y1=None, dith=.55):
        """Vertical banded gradient; cols = [(ramp,i)...]; y in 0..1."""
        y1 = 1 if y1 is None else y1; H = s.h; k = (s.yy / H - y0) / (y1 - y0) * len(cols) - .5
        s.field(k, cols, dith, (s.yy >= y0 * H) & (s.yy < y1 * H))

    def field(s, k, cols, dith=.55, m=None):
        B = BAYER[s.yy % 4, s.xx % 4]; i = np.floor(k + .5 + (B - .5) * dith).astype(int).clip(0, len(cols) - 1)
        m = np.ones((s.h, s.w), bool) if m is None else m
        for j, c in enumerate(cols): s.put(m & (i == j), tone(*c))

    def glow(s, x, y, r, cols, ry=None, dith=.7):
        """Radial light pool; cols outermost first, painted over what is there."""
        d = np.hypot((s.xx / s.w - x) * s.w, ((s.yy / s.h - y) * s.h) * (r / (ry or r))) / (r * s.h); B = BAYER[s.yy % 4, s.xx % 4]
        for j, c in enumerate(cols): s.put(d + (B - .5) * dith * .3 < 1 - j / len(cols), tone(*c))

    def noise1(s, n, rough=.55, octs=5):
        v = np.zeros(n); a = 1.
        for o in range(octs):
            k = 2 ** o * max(2, int(n / 40)) + 2; v += a * np.interp(np.linspace(0, k - 1, n), np.arange(k), s.nr.rand(k) - .5); a *= rough
        return v / 1.4

    def ridge(s, y, amp, col, top=None, rough=.55, octs=5, fill_to=1.):
        """Fractal hill line at height y (0..1). Returns heights in px."""
        hs = (y + s.noise1(s.w, rough, octs) * amp) * s.h; m = (s.yy >= hs[None, :]) & (s.yy < fill_to * s.h); s.put(m, tone(*col))
        if top: s.put(m & ~np.roll(m, 1, 0) & (s.yy > 0), tone(*top))
        return hs

    def peak(s, x, y, w, h, cols, snow=None):
        """Mountain with a lit left face; x,y base centre in fractions, w,h fractions of height."""
        X, Y, W, H = x * s.w, y * s.h, w * s.h, h * s.h; jag = s.noise1(s.w * 2, .6)[:s.w]; jag2 = s.noise1(s.h * 2, .7)[:s.h]
        top = Y - H; t = (s.yy - top) / H; half = np.clip(t, 0, 1.2) * W / 2 * (1 + jag2[:, None] * .5)
        m = (np.abs(s.xx - X) < half) & (s.yy >= top + jag[None, :] * 3 * s.u) & (s.yy < Y)
        spine = X + jag2[:, None] * W * .35
        s.put(m, tone(*cols[0])); s.put(m & (s.xx < spine), tone(*cols[1]))
        if len(cols) > 2: s.put(m & (s.xx < spine - half * .5 + jag2[:, None] * 6), tone(*cols[2]))
        if snow:
            sn = m & (t < .42 + jag[None, :] * .5); s.put(sn, tone(*snow[1])); s.put(sn & (s.xx < spine), tone(*snow[0]))

    def stars(s, n, y1=.7, cols=(("night", 4), ("night", 5), ("bone", 5))):
        for _ in range(n):
            x, y = s.rng.randrange(s.w), s.rng.randrange(int(s.h * y1)); c = tone(*s.rng.choice(cols)); s.dot(x, y, c)
            if s.rng.random() < .12:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): s.dot(x + dx, y + dy, tone("night", 4))

    def cloud(s, x, y, w, cols):
        """Cumulus: puffs with a flat base. cols shadow, body, light."""
        X, Y, W = x * s.w, y * s.h, w * s.h; m = np.zeros((s.h, s.w), bool); n = 6 if s.big else 4; ps = []
        for i in range(n):
            t = (i + .5) / n; r = W * (.13 + .15 * math.sin(math.pi * t)) * s.rng.uniform(.8, 1.2); ps.append((X + (t - .5) * W, Y - r * .45, r))
        ps.sort(key=lambda p: p[1] - p[2])
        for a, b, r in ps:
            for dx, dy, k, c in ((0, 0, 1, cols[0]), (-.1, -.14, .9, cols[1]), (-.26, -.34, .56, cols[2])):
                s.put((np.hypot(s.xx - a - dx * r, (s.yy - b - dy * r) * 1.1) < r * k) & (s.yy <= Y), tone(*c))

    def streaks(s, y0, y1, col, n, L=(4, 12)):
        for _ in range(n):
            y = s.rng.uniform(y0, y1); k = .4 + (y - y0) / max(.01, y1 - y0); l = s.rng.uniform(*L) * s.u * k * .6; x = s.rng.uniform(-.1, 1) * s.w; Y = int(y * s.h)
            s.put((s.yy == Y) & (s.xx >= x) & (s.xx < x + l), tone(*col))

    def shafts(s, col, n=3, a=60, x0=.2, spread=.7, lean=-.35):
        for i in range(n):
            x = (x0 + spread * (i + s.rng.uniform(.1, .9)) / n) * s.w; w = s.rng.uniform(.04, .1) * s.w; d = s.xx - x - lean * s.yy; s.put((np.abs(d) < w * (.5 + s.yy / s.h)), tone(*col), a)

    def frond(s, x, y, L, ang, col, lit=None, droop=.9):
        """Arching compound leaf from (x,y) px."""
        a = math.radians(ang); pts = []; px, py = x, y; n = max(5, int(L / (3.4 if s.big else 2.6)))
        for i in range(n + 1): pts.append((px, py)); px += math.cos(a) * L / n; py += math.sin(a) * L / n; a += droop / n * (1 if math.cos(a) > 0 else -1)
        for i in range(1, n):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]; b = math.atan2(y1 - y0, x1 - x0); l = L * (.3 if s.big else .2) * math.sin(math.pi * (.15 + .8 * i / n))
            for sg in (-1, 1): s.flat(s.L([(x0, y0), (x0 + math.cos(b + sg * .95) * l, y0 + math.sin(b + sg * .95) * l + l * .15)], 1.5 if s.big else 1, .7), tone(*(col if sg > 0 or not lit else lit)))
        s.flat(s.L(pts, max(1.1, .5 * s.u), .8, curve=False), tone(*(lit or col)))

    def palm(s, x, y, h, col, lit=None, lean=.2):
        X, Y = x * s.w, y * s.h; H = h * s.h; tx, ty = X + lean * H, Y - H; s.flat(s.L([(X, Y), (X + lean * H * .3, Y - H * .5), (tx, ty)], H * .1, H * .06), tone(*col))
        for a in (-160, -125, -90, -55, -20, 5, 175): s.frond(tx, ty, H * .55, a + s.rng.uniform(-8, 8), col, lit if a in (-160, -125, -90) else None, 1.5)

    def trunk(s, x, w, col, lit=None):
        X, W = x * s.w, w * s.h; k = np.clip((s.yy / s.h - .7) / .3, 0, 1) ** 2; wob = np.sin(s.yy / s.h * 5 + x * 20) * W * .25
        m = np.abs(s.xx - X - wob) < W * (.5 + k * .9); s.put(m, tone(*col))
        if lit: s.put(m & ((s.xx - X - wob) < -W * (.5 + k * .9) + max(1, W * .22)), tone(*lit))

    def conifer(s, x, y, h, col, lit=None):
        X, Y, H = x * s.w, y * s.h, h * s.h; n = 5
        t = np.clip((s.yy - (Y - H)) / H, 0, 1); saw = (t * n % 1); w = H * .24 * (t * .75 + saw * .35 + .03); m = (np.abs(s.xx - X) < w) & (s.yy >= Y - H) & (s.yy < Y); s.put(m, tone(*col))
        if lit: s.put(m & (s.xx < X - w * .35) & (saw > .35), tone(*lit))

    def spikes(s, y, up, col, lit=None, n=8, L=(.1, .35), w=.07):
        for i in range(n):
            x = (i + s.rng.uniform(0, 1)) / n * s.w; l = s.rng.uniform(*L) * s.h; W = s.rng.uniform(.6, 1.4) * w * s.h; Y = y * s.h; tip = Y - l if up else Y + l
            m = s.P([(x - W, Y), (x + W, Y), (x + W * .15, tip)]); s.flat(m, tone(*col))
            if lit: s.flat(s.P([(x - W, Y), (x - W * .35, Y), (x + W * .15, tip)]), tone(*lit))

    def grass(s, y, n, col, L=(.05, .14)):
        for _ in range(n):
            x = s.rng.uniform(0, s.w); l = s.rng.uniform(*L) * s.h; b = s.rng.uniform(-.4, .4); s.flat(s.L([(x, y * s.h), (x + b * l, y * s.h - l)], max(1, .45 * s.u), .6), tone(*col))

    def specks(s, n, cols, y0=0, y1=1):
        for _ in range(n): s.dot(s.rng.uniform(0, s.w), s.rng.uniform(y0, y1) * s.h, tone(*s.rng.choice(cols)))

    def vignette(s, a=80, col=("night", 0)):
        d = np.maximum(np.abs(s.xx / s.w - .5), np.abs(s.yy / s.h - .5) * .96) * 2; B = BAYER[s.yy % 4, s.xx % 4]; s.put(d + (B - .5) * .12 > .93, tone(*col), a); s.put(d + (B - .5) * .1 > .985, tone(*col), a)


BG = {}


def scene(f): BG[f.__name__.strip("_")] = f; return f


@scene
def jungle(s):
    s.grad([("teal", 1), ("fern", 2), ("fern", 3), ("fern", 4), ("fern", 5), ("fern", 4)], 0, .85); s.glow(.5, .42, .42, [("fern", 4), ("fern", 5), ("bone", 5)][:2 if s.big else 1])
    s.ridge(.62, .3, ("fern", 3), ("fern", 4))
    for i in range(7 if s.big else 4): s.trunk((i + s.rng.uniform(.1, .9)) / (7 if s.big else 4), s.rng.uniform(.05, .1), ("fern", 2))
    s.ridge(.76, .2, ("fern", 2), ("fern", 3))
    s.shafts(("fern", 5), 4 if s.big else 2, 60)
    for x in (s.rng.uniform(.02, .12), s.rng.uniform(.88, .98)): s.trunk(x, .2, ("teal", 1), ("fern", 2))
    s.ridge(.88, .1, ("teal", 1), ("fern", 2))
    n = 14 if s.big else 6
    for i in range(n):
        x = (i + s.rng.random()) / n
        if .28 < x < .72 and not s.big: continue
        s.frond(x * s.w, s.h * 1.02, s.h * s.rng.uniform(.2, .36), s.rng.uniform(-125, -55), ("fern", 1), ("fern", 2))
    for x, a in ((-.02, 25), (.12, 60), (1.02, 155), (.86, 120), (.35, 80), (.62, 100)): s.frond(x * s.w, -2, s.h * s.rng.uniform(.25, .42), a, ("fern", 0), ("fern", 1))


@scene
def swamp(s):
    s.grad([("moss", 1), ("moss", 2), ("moss", 3), ("moss", 4), ("moss", 3)], 0, .66); s.glow(.6, .4, .3, [("moss", 4), ("moss", 5)])
    s.ridge(.55, .2, ("moss", 2)); s.ridge(.62, .08, ("moss", 1)); s.grad([("moss", 1), ("teal", 1), ("moss", 0)], .66, 1.01)
    s.streaks(.68, .95, ("moss", 3), 22 if s.big else 9); s.streaks(.68, .8, ("moss", 4), 8 if s.big else 4)
    for x in (.08, .28, .9, .72)[: 4 if s.big else 3]:
        x += s.rng.uniform(-.05, .05); s.trunk(x, .07, ("moss", 0), ("moss", 1)); X = x * s.w
        for k in range(4): y = s.h * (.08 + .11 * k); sg = (-1) ** k; s.flat(s.L([(X, y + 4 * s.u), (X + sg * 5 * s.u, y), (X + sg * 9 * s.u, y - 2 * s.u)], 1.2 * s.u, .8), tone("moss", 0)); s.flat(s.L([(X + sg * 6 * s.u, y), (X + sg * 6 * s.u, y + 5 * s.u)], .8 * s.u, .7), tone("moss", 2))
    s.put((np.abs(s.yy / s.h - .6 - .02 * np.sin(s.xx / s.w * 9)) < .035), tone("moss", 4), 90); s.grass(1.02, 40 if s.big else 14, ("moss", 0), (.1, .3))
    s.specks(16 if s.big else 5, (("fern", 5), ("moss", 5)), .2, .7)


@scene
def cave(s):
    s.grad([("stone", 0), ("stone", 1), ("night", 2), ("stone", 2), ("stone", 1)], 0, 1); g = s.rng.choice(("teal", "blue", "violet")); s.glow(.5, .5, .75, [("stone", 2), ("stone", 3), (g, 1), (g, 2)], .55, 1.6)
    s.spikes(-.02, False, ("stone", 2), ("stone", 3), 12 if s.big else 7, (.15, .4)); s.spikes(.95, True, ("stone", 2), ("stone", 3), 9 if s.big else 5, (.1, .3)); s.ridge(.86, .1, ("stone", 1), ("stone", 2))
    s.spikes(-.02, False, ("stone", 0), ("stone", 1), 7 if s.big else 5, (.1, .3), .11); s.spikes(1.02, True, ("stone", 0), ("stone", 1), 6 if s.big else 4, (.08, .22), .12)
    for x in (.08, .16, .88, .94): s.flat(s.P([((x - .02) * s.w, s.h * .97), ((x + .015) * s.w, s.h * .97), (x * s.w, s.h * s.rng.uniform(.72, .85))]), tone(g, 4))
    s.specks(16 if s.big else 5, ((g, 4), (g, 5)), .2, .8)


@scene
def ice(s):
    s.grad([("blue", 2), ("blue", 3), ("blue", 4), ("blue", 5), ("bone", 5)], 0, .7); s.peak(s.rng.uniform(.15, .35), .72, 1.1, .55, [("blue", 3), ("blue", 4)], (("bone", 5), ("blue", 5))); s.peak(s.rng.uniform(.65, .9), .72, .9, .42, [("blue", 3), ("blue", 4)], (("bone", 5), ("blue", 5)))
    s.ridge(.66, .1, ("blue", 4), ("blue", 5)); s.ridge(.74, .08, ("steel", 4), ("bone", 5)); s.grad([("steel", 5), ("steel", 4)], .84, 1.01); s.ridge(.86, .06, ("steel", 5), ("bone", 5)); s.streaks(.8, 1, ("blue", 4), 18 if s.big else 7)
    s.spikes(1.02, True, ("blue", 2), ("blue", 5), 5, (.1, .3), .06) if s.big else s.flat(s.P([(-1, 40), (6, 40), (3, 28)]) | s.P([(58, 40), (67, 40), (64, 30)]), tone("blue", 3)); s.specks(40 if s.big else 14, (("bone", 5),))


@scene
def sea(s):
    s.grad([("blue", 3), ("blue", 4), ("blue", 5)], 0, .5); s.cloud(s.rng.uniform(.1, .3), .4, .8, (("blue", 4), ("blue", 5), ("bone", 5))); s.cloud(s.rng.uniform(.7, .95), .34, .6, (("blue", 4), ("blue", 5), ("bone", 5)))
    s.grad([("blue", 4), ("teal", 3), ("blue", 3), ("blue", 2), ("blue", 2), ("blue", 1)], .48, 1.01); s.streaks(.5, .98, ("blue", 5), 40 if s.big else 16, (3, 10)); s.streaks(.6, .98, ("blue", 1), 26 if s.big else 9, (5, 14)); s.streaks(.49, .56, ("bone", 5), 10 if s.big else 5, (3, 9))


@scene
def deep(s):
    s.grad([("blue", 3), ("blue", 2), ("blue", 2), ("blue", 1), ("night", 2), ("blue", 0)], 0, 1); s.shafts(("blue", 4), 5 if s.big else 3, 70, .15, .8, -.25); s.shafts(("blue", 5), 2, 45, .3, .5, -.25); s.ridge(.8, .3, ("blue", 1)); s.ridge(.92, .16, ("blue", 0), ("blue", 1))
    for i in range(12 if s.big else 5):
        x = s.rng.choice((s.rng.uniform(0, .28), s.rng.uniform(.74, 1))) * s.w; h = s.rng.uniform(.25, .6) * s.h; s.flat(s.L([(x, s.h), (x + 2 * s.u, s.h - h * .35), (x - 2 * s.u, s.h - h * .7), (x + s.u, s.h - h)], 2 * s.u ** .7, .9), tone("teal", s.rng.choice((1, 1, 2))))
    s.specks(26 if s.big else 9, (("blue", 4), ("blue", 5)), .1, .9)


@scene
def beach(s):
    s.grad([("blue", 3), ("blue", 4), ("blue", 5), ("bone", 5)], 0, .5); s.cloud(.75, .3, .7, (("blue", 5), ("bone", 5), ("bone", 5))); s.grad([("teal", 4), ("teal", 3), ("teal", 4)], .48, .8); s.streaks(.5, .68, ("bone", 5), 18 if s.big else 7, (4, 10))
    hs = s.ridge(.7, .06, ("bone", 5), octs=2); s.ridge(.73, .05, ("gold", 4), octs=2); s.ridge(.86, .06, ("fur", 5), ("bone", 5), octs=2); s.specks(50 if s.big else 14, (("gold", 3), ("fur", 4)), .78, 1)
    s.palm(.08, .92, .72, ("fern", 1), ("fern", 2), .12); s.big and s.palm(.93, .95, .6, ("fern", 1), ("fern", 2), -.15)


@scene
def sky(s):
    s.grad([("blue", 2), ("blue", 3), ("blue", 3), ("blue", 4), ("blue", 5)], 0, 1); c = (("blue", 4), ("blue", 5), ("bone", 5)); s.cloud(.16, .42, .7, c); s.cloud(.86, .34, .6, c); s.cloud(.7, .86, 1.2, c); s.cloud(.2, .94, 1.2, c); s.cloud(.95, 1.02, 1.0, c); s.cloud(.5, 1.05, 1.1, c); s.big and s.cloud(.55, .3, .4, c)


@scene
def sunset(s):
    s.grad([("violet", 1), ("violet", 2), ("pink", 2), ("red", 3), ("red", 4), ("ember", 4)], 0, .68); s.glow(.5, .6, .4, [("red", 4), ("ember", 4), ("ember", 5)]); s.flat(s.E(s.w * .5, s.h * .6, s.h * .19), tone("bone", 5))
    for _ in range(6 if s.big else 4): y = s.rng.uniform(.1, .5); x = s.rng.random(); s.put(np.abs(s.yy / s.h - y - .015 * np.sin(s.xx * .2)) < .025 * np.clip(1 - np.abs(s.xx / s.w - x) / .3, 0, 1), tone("pink", 3 if y > .25 else 2))
    s.put(s.yy > s.h * .67, tone("violet", 2)); s.ridge(.64, .16, ("violet", 2), ("pink", 3)); s.ridge(.74, .12, ("violet", 1), ("violet", 2)); s.ridge(.88, .08, ("violet", 0), ("violet", 1)); s.palm(.1, .95, .55, ("violet", 0)); s.palm(.92, .98, .42, ("violet", 0), None, -.2)


@scene
def night(s):
    s.grad([("night", 0), ("night", 1), ("night", 2), ("night", 2), ("night", 3), ("violet", 3)], 0, .8); s.stars(70 if s.big else 24, .6); x = s.rng.choice((.18, .82)); s.glow(x, .24, .28, [("night", 3), ("night", 4)]); s.flat(s.E(x * s.w, .24 * s.h, .12 * s.h), tone("bone", 5)); s.flat(s.E((x + .015) * s.w, .27 * s.h, .035 * s.h), tone("bone", 3))
    s.ridge(.66, .26, ("night", 2), ("night", 3))
    for i in range(16 if s.big else 7): s.conifer((i + s.rng.random()) / (16 if s.big else 7), .9, s.rng.uniform(.2, .42), ("night", 1), ("night", 2))
    s.ridge(.86, .08, ("night", 0), ("night", 1))


@scene
def volcano(s):
    s.grad([("ash", 0), ("red", 0), ("red", 1), ("red", 2), ("ember", 2), ("ember", 3)], 0, .8); X = s.rng.uniform(.4, .6); s.glow(X, .22, .34, [("red", 2), ("ember", 2), ("ember", 3)]); s.peak(X, .82, 1.9, .55, [("ash", 1), ("ash", 2), ("ash", 3)])
    s.flat(s.E(X * s.w, .29 * s.h, .09 * s.h, .03 * s.h), tone("ember", 5)); x = X * s.w
    for d in (-.22, .05, .3): s.flat(s.L([(x + d * 6 * s.u, s.h * .3), (x + d * 24 * s.u, s.h * .52), (x + d * 34 * s.u, s.h * .82)], 1.4 * s.u, .9 * s.u), tone("ember", 3)); s.flat(s.L([(x + d * 6 * s.u, s.h * .3), (x + d * 24 * s.u, s.h * .5)], .7 * s.u, .6), tone("ember", 5))
    for i in range(5): s.flat(s.E(x + (i * 3.2 - 3) * s.u, (4.5 - i * 1.2) * s.u, (3 + i * .8) * s.u, (2.2 + i * .3) * s.u), tone("ash", 1 + i % 2))
    s.put(s.yy > s.h * .81, tone("ash", 1)); s.ridge(.8, .1, ("ash", 1), ("ember", 2)); s.ridge(.9, .1, ("ash", 0), ("ash", 2)); s.specks(40 if s.big else 14, (("ember", 4), ("ember", 3), ("ember", 5)), 0, .9)


@scene
def plain(s):
    s.grad([("blue", 3), ("blue", 4), ("blue", 5), ("bone", 5)], 0, .6); s.cloud(.25, .32, .7, (("blue", 5), ("bone", 5), ("bone", 5))); s.cloud(.85, .24, .5, (("blue", 5), ("bone", 5), ("bone", 5)))
    s.peak(s.rng.uniform(.1, .3), .62, 1., .3, [("steel", 3), ("steel", 4)]); s.peak(s.rng.uniform(.7, .9), .62, 1.3, .24, [("steel", 3), ("steel", 4)]); s.ridge(.58, .06, ("fern", 4), ("fern", 5)); s.ridge(.68, .08, ("moss", 4), ("moss", 5)); s.ridge(.8, .08, ("gold", 3), ("gold", 4)); s.grass(.86, 60 if s.big else 22, ("gold", 4)); s.ridge(.93, .05, ("gold", 2), ("gold", 3)); s.grass(1.02, 60 if s.big else 20, ("gold", 2), (.08, .2))


@scene
def dawn(s):
    s.grad([("violet", 2), ("violet", 3), ("pink", 3), ("pink", 4), ("ember", 4), ("ember", 5)], 0, .75); s.glow(.7, .62, .36, [("ember", 5), ("bone", 5)]); s.peak(.3, .8, 1.2, .62, [("violet", 2), ("pink", 3)], (("pink", 5), ("pink", 4))); s.peak(.85, .8, .9, .34, [("violet", 2), ("pink", 3)]); s.put(np.abs(s.yy / s.h - .7) < .04 + .02 * np.sin(s.xx / s.w * 14), tone("pink", 5), 130); s.put(s.yy > s.h * .79, tone("violet", 2)); s.ridge(.76, .1, ("violet", 2), ("pink", 3)); s.ridge(.88, .08, ("violet", 1), ("violet", 2)); s.grass(1.02, 40 if s.big else 14, ("violet", 0))


@scene
def void(s):
    k = s.nr.rand(int(s.h / 6 / s.u ** .75) + 3, int(s.w / 6 / s.u ** .75) + 3); n = nd.zoom(k, (s.h / k.shape[0], s.w / k.shape[1]), order=3)[:s.h, :s.w]; d = np.hypot((s.xx / s.w - .5) * 1.5, s.yy / s.h - .45); s.field(n * 3 + 3.4 - d * 5, [("night", 0), ("night", 1), ("night", 2), ("violet", 2), ("violet", 3), ("violet", 4)], .9); s.stars(80 if s.big else 26, 1, (("night", 4), ("night", 5), ("violet", 5), ("bone", 5)))
    for _ in range(9 if s.big else 4): x = s.rng.choice((s.rng.uniform(0, .22), s.rng.uniform(.8, 1))) * s.w; y = s.rng.uniform(.1, .95) * s.h; q = s.rng.uniform(1.5, 4) * s.u; s.flat(s.P([(x - q, y), (x - q * .2, y - q * .7), (x + q, y - q * .2), (x + q * .3, y + q)]), tone("night", 0)); s.flat(s.P([(x - q, y), (x - q * .2, y - q * .7), (x + q * .3, y - q * .3)]), tone("night", 3))


@scene
def marsh(s):
    s.grad([("a5sky", 1), ("a5sky", 2), ("a5sky", 3), ("a5sky", 4), ("a5sky", 5)], 0, .56); X = s.rng.uniform(.35, .65); s.glow(X, .44, .34, [("a5sky", 4), ("a5sky", 5), ("bone", 5)])
    for _ in range(4): y = s.rng.uniform(.06, .3); x = s.rng.random(); s.put(np.abs(s.yy / s.h - y - .012 * np.sin(s.xx * .17 / s.u ** .5)) < .03 * np.clip(1 - np.abs(s.xx / s.w - x) / .32, 0, 1), tone("a5sky", 1 if y < .16 else 2))
    s.ridge(.5, .07, ("a5far", 2), ("a5far", 3), octs=3); s.ridge(.55, .06, ("a5mid", 2), ("a5mid", 3), octs=4); s.grad([("a5sky", 4), ("a5sky", 3), ("a5mid", 2), ("a5mid", 1), ("a5near", 1)], .57, 1.01)
    for y in range(int(s.h * .58), s.h - int(3 * s.u), 2 if not s.big else 3):  # broken path of light
        w = (.05 + .1 * (y / s.h - .57)) * s.w * s.rng.uniform(.35, 1.15); a = X * s.w + s.rng.uniform(-1.5, 1.5) * s.u; s.put((s.yy == y) & (np.abs(s.xx - a) < w), tone("a5sky", 5)); s.big and s.put((s.yy == y + 1) & (np.abs(s.xx - a) < w * .5), tone("a5sky", 5))
    s.streaks(.6, .97, ("a5sky", 4), 26 if s.big else 9, (4, 13)); s.streaks(.62, .97, ("a5near", 2), 24 if s.big else 8, (4, 12))
    for y, x0 in ((.68, .72), (.8, .16)): s.flat(s.E(x0 * s.w, y * s.h, .34 * s.h, .035 * s.h), tone("a5mud", 2)); s.flat(s.E(x0 * s.w - s.u, y * s.h - .5 * s.u, .28 * s.h, .016 * s.h), tone("a5mud", 4))
    for x, k in ((.1, 1), (.92, .86)) if not s.big else ((.07, 1), (.24, .55), (.94, .95), (.8, .5)):
        X, Y, u = (x + s.rng.uniform(-.03, .03)) * s.w, s.h * (.7 + .2 * k), s.u * k; c = ("a5fg", 1 if k > .7 else 3)
        for d in (-7, -4, -1.5, 1.5, 4, 7): s.flat(s.L([(X, Y - 13 * u), (X + d * .7 * u, Y - 8 * u), (X + d * u, Y)], 1.5 * u, max(.9, .8 * u)), tone(*c))
        s.flat(s.L([(X, Y - 12 * u), (X + 1.5 * u, Y - 19 * u), (X - 1 * u, Y - 25 * u)], 2.6 * u, 1.6 * u), tone(*c))
        for a, b, q in ((-7, -25, 5), (0, -29, 7), (7, -25, 5.4), (-3, -23, 5)): s.flat(s.E(X + a * u, Y + b * u, q * 1.3 * u, q * .72 * u), tone(*c)); s.flat(s.E(X + (a - 1) * u, Y + (b - 1.3) * u, q * .9 * u, q * .34 * u), tone("a5fg", c[1] + 2))
    for _ in range(26 if s.big else 9): x = s.rng.choice((s.rng.uniform(0, .3), s.rng.uniform(.7, 1))) * s.w; l = s.rng.uniform(.12, .3) * s.h; b = s.rng.uniform(-2, 2) * s.u; s.flat(s.L([(x, s.h), (x + b, s.h - l)], max(1, .5 * s.u), .7), tone("a5fg", s.rng.choice((1, 2)))); s.rng.random() < .4 and s.flat(s.L([(x + b, s.h - l), (x + b * .8, s.h - l + 3 * s.u)], 1.1 * s.u ** .8, 1.2 * s.u ** .8), tone("fur", 2))


@scene
def trench(s):
    s.grad([("a6sky", 3), ("a6sky", 2), ("a6sky", 2), ("a6sky", 1), ("a6sky", 1), ("a6sky", 0)], 0, 1); s.shafts(("a6sky", 4), 2, 60, .3, .4, -.2); s.glow(.5, .46, .62, [("a6sky", 2), ("a6sky", 3), ("a6sky", 4)], .5); s.ridge(.6, .3, ("a6far", 1), ("a6far", 2))
    for x, h in ((.2, .42), (.36, .3), (.74, .36), (.88, .5)):  # drowned towers with lit windows
        X = (x + s.rng.uniform(-.04, .04)) * s.w; w = s.h * .07; T = s.h * (.86 - h); s.flat(s.R(X - w, T, X + w, s.h), tone("a6far", 2)); s.flat(s.P([(X - w * 1.4, T), (X, T - w * 1.9), (X + w * 1.4, T)]), tone("a6far", 3)); s.flat(s.R(X - w, T, X - w + max(1, w * .3), s.h), tone("a6far", 3))
        for q in range(2): s.flat(s.E(X, T + s.h * (.08 + .12 * q), max(.7, w * .28), max(1, w * .42)), tone("a6glow", 3 if q == 0 else 2))
    s.ridge(.78, .16, ("a6near", 2), ("a6near", 3))
    for x in (s.rng.uniform(.04, .16), s.rng.uniform(.84, .96)):  # vents
        X = x * s.w; s.flat(s.P([(X - .11 * s.h, s.h), (X - .035 * s.h, s.h * .7), (X + .035 * s.h, s.h * .7), (X + .11 * s.h, s.h)]), tone("a6near", 1)); s.flat(s.E(X, s.h * .7, .035 * s.h, .015 * s.h), tone("ember", 3))
        for i in range(6): s.flat(s.E(X + math.sin(i * 1.3) * 1.6 * s.u, s.h * (.65 - i * .085), (1.4 + i * .42) * s.u, (1.2 + i * .3) * s.u), tone("a6near", 3 + i % 2), 150)
    s.ridge(.9, .1, ("a6sand", 1), ("a6sand", 3)); s.streaks(.92, 1, ("a6sand", 2), 14 if s.big else 6)
    for _ in range(12 if s.big else 5):  # glowing sea whips
        x = s.rng.choice((s.rng.uniform(0, .3), s.rng.uniform(.7, 1))) * s.w; h = s.rng.uniform(.14, .36) * s.h; b = s.rng.uniform(-2.4, 2.4) * s.u; s.flat(s.L([(x, s.h), (x + b, s.h - h * .6), (x + b * .4, s.h - h)], 1.1 * s.u ** .7, .9), tone("a6glow", 1)); s.flat(s.E(x + b * .4, s.h - h, .95 * s.u ** .8), tone(s.rng.choice(("a6glow", "a6glow", "pink")), 3)); s.dot(x + b * .4 - .5, s.h - h - .5, tone("a6glow", 5))
    s.specks(34 if s.big else 12, (("a6glow", 2), ("a6glow", 3), ("a6sky", 5)), .05, .9)


@scene
def dunes(s):
    s.grad([("a7sky", 0), ("a7sky", 1), ("a7sky", 2), ("a7sky", 3), ("a7sky", 4), ("a7sky", 5)], 0, .66); X = s.rng.uniform(.3, .7); s.glow(X, .5, .34, [("a7sky", 4), ("a7sky", 5)]); s.flat(s.E(X * s.w, s.h * .47, s.h * .13), tone("bone", 5))
    def dune(y, amp, hue, i, k):
        t = s.xx[0] / s.w * k + s.rng.uniform(0, 6); saw = (t % 1.0); hs = (y - amp * np.where(saw < .68, np.sin(saw / .68 * math.pi / 2) ** 1.6, 1 - (np.maximum(saw - .68, 0) / .32) ** .75)) * s.h
        m = s.yy >= hs[None, :]; s.put(m, tone(hue, i)); lee = m & (saw[None, :] >= .68 - (s.yy - hs[None, :]) / s.h * .5) & (s.yy - hs[None, :] < s.h * amp * 1.4 * np.clip(1 - ((saw[None, :] - .74) / .27) ** 2, 0, 1)); s.put(lee, tone(hue, i - 1)); s.put(m & (s.yy < hs[None, :] + max(1, .8 * s.u)) & (saw[None, :] < .7), tone(hue, min(5, i + 1))); return hs
    s.ridge(.62, .07, ("a7far", 1), ("a7far", 2), octs=3); dune(.68, .09, "a7far", 3, 2.2)
    side = s.rng.choice((-1, 1)); bx = s.w * (.5 + side * .36)
    for i in range(5 if s.big else 4):  # half-buried ribs
        x = bx + (i - 1.8) * .135 * s.h; h = s.h * (.44 - .05 * abs(i - 1.4)); p = [(x, s.h * .84), (x - side * .03 * s.h, s.h * .84 - h * .62), (x - side * .17 * s.h, s.h * .84 - h)]
        s.flat(s.L([(a + 1.1 * s.u, b) for a, b in p], 2.6 * s.u, 2.2 * s.u, 1 * s.u), tone("a7mid", 1)); s.flat(s.L(p, 2.4 * s.u, 2 * s.u, .8 * s.u), tone("bone", 4))
    dune(.82, .1, "a7sand", 3, 1.5); dune(.98, .1, "a7sand", 4, 1.1); s.streaks(.88, 1, ("a7sand", 3), 22 if s.big else 7, (5, 14)); s.streaks(.1, .5, ("a7sky", 4), 6 if s.big else 3, (8, 20)); s.specks(26 if s.big else 8, (("a7sand", 5), ("a7sand", 2)), .7, 1)


@scene
def hollow(s):
    """Inside the star: a nave of cooled light, ribs of gold, stones that forgot to fall."""
    s.grad([("night", 1), ("night", 2), ("violet", 1), ("violet", 2), ("a4glow", 1), ("a4glow", 2)], 0, .86); s.glow(.5, .5, .62, [("violet", 2), ("a4glow", 2), ("a4glow", 3), ("a4glow", 4), ("a4glow", 5)], .74)
    for k, w in ((.98, 1.), (.72, .8), (.5, .62)):  # pointed vaults, one inside the other
        W, T, B = s.w * .5 * k, s.h * (.5 - .56 * k), s.h * (.72 + .2 * k); X = s.w / 2
        for sx in (-1, 1): p = smooth([(X + sx * W, B), (X + sx * W, s.h * (.5 - .1 * k)), (X + sx * W * .6, T + s.h * .16 * k), (X, T)]); s.flat(s.L(p, 2.6 * s.u * w, 1.4 * s.u * w, curve=False), tone("violet", 1)); s.flat(s.L([(x - sx * .8 * s.u, y) for x, y in p], 1. * s.u ** .8 * w, .8, curve=False), tone("gold", 4 if k < .9 else 3))
    s.put(s.yy > s.h * .84, tone("violet", 1)); s.put((s.yy > s.h * .84) & (np.abs(s.xx - s.w / 2) < (s.yy - s.h * .8) * 1.6 + s.w * .1), tone("a4glow", 2)); s.streaks(.86, .98, ("a4glow", 3), 18 if s.big else 6)
    for i in range(9 if s.big else 5):
        x = s.rng.choice((s.rng.uniform(.03, .26), s.rng.uniform(.74, .97))) * s.w; y = s.rng.uniform(.2, .78) * s.h; q = s.rng.uniform(1.8, 4) * s.u ** .85
        s.flat(s.P([(x - q, y - q * .3), (x + q, y - q * .4), (x + q * .5, y + q * .6), (x, y + q * 1.3), (x - q * .5, y + q * .5)]), tone("night", 2)); s.flat(s.P([(x - q, y - q * .3), (x + q, y - q * .4), (x + q * .3, y + q * .1), (x - q * .4, y + q * .1)]), tone("a4glow", 4))
    s.specks(44 if s.big else 14, (("gold", 5), ("a4glow", 5), ("gold", 4)), .04, .9)


@scene
def kitchen(s):
    """Somebody's grandmother's: panelled wall, a window full of snow, copper on hooks, one stove."""
    s.grad([("gold", 1), ("fur", 2), ("fur", 2), ("fur", 2)], 0, .74); u = s.u
    for x in range(0, s.w, int(6 * u)): s.put((s.xx == x) & (s.yy < s.h * .72), tone("fur", 1))
    s.glow(.8, .62, .52, [("fur", 3), ("gold", 2)])
    x0, x1, y0, y1 = s.w * .06, s.w * .3, s.h * .1, s.h * .5; s.flat(s.R(x0 - 1.4 * u, y0 - 1.4 * u, x1 + 1.4 * u, y1 + 1.8 * u), tone("fur", 4)); s.flat(s.R(x0, y0, x1, y1), tone("night", 3)); s.flat(s.R(x0, y0 + (y1 - y0) * .5, x1, y1), tone("blue", 3)); s.flat(s.E((x0 + x1) / 2, y1 + 3 * u, (x1 - x0) * .7, 6 * u) & s.R(x0, y0, x1, y1), tone("blue", 5))
    for _ in range(22 if s.big else 8): s.dot(s.rng.uniform(x0 + 1, x1 - 1), s.rng.uniform(y0, y1), tone("bone", 5))
    s.flat(s.R((x0 + x1) / 2 - .5 * u ** .6, y0, (x0 + x1) / 2 + .5 * u ** .6, y1) | s.R(x0, (y0 + y1) / 2 - .5 * u ** .6, x1, (y0 + y1) / 2 + .5 * u ** .6), tone("fur", 4)); s.flat(s.R(x0 - 2.4 * u, y1 + 1.4 * u, x1 + 2.4 * u, y1 + 3 * u), tone("fur", 5))
    for sx, X in ((1, x0), (-1, x1)): s.flat(s.P(smooth([(X - sx * u, y0 - 1.4 * u), (X + sx * 4.4 * u, y0 - u), (X + sx * 2 * u, (y0 + y1) / 2)]) + [(X - sx * 1.4 * u, y1 - u)]), tone("red", 3))
    y = s.h * .17; s.flat(s.R(s.w * .64, y - .8 * u, s.w * 1.02, y + .6 * u), tone("fur", 0)); s.flat(s.R(s.w * .64, y - .8 * u, s.w * 1.02, y - .1 * u), tone("fur", 4))
    for i, (t, q, r) in enumerate(((.69, 2.3, "clay"), (.79, 3, "gold"), (.9, 2.6, "clay"))):  # copper on its hooks
        X, Y = t * s.w, y + (3.4 + q) * u; s.flat(s.L([(X, y), (X, Y - q * u * .6)], max(1, .8 * u)), tone("fur", 0)); s.flat(s.E(X, Y, q * u + .8, q * u * .9 + .8), tone(r, 0)); s.flat(s.E(X, Y, q * u, q * u * .9), tone(r, 3)); s.flat(s.E(X - q * u * .3, Y - q * u * .3, q * u * .5, q * u * .36), tone(r, 5))
    s.put(s.yy > s.h * .74, tone("fur", 1)); s.put((s.yy > s.h * .74) & (s.yy < s.h * .74 + 1.6 * u), tone("fur", 4)); s.put(s.yy == int(s.h * .74), tone("fur", 5))
    for k in range(-3, 9): s.flat(s.L([(s.w * k / 5.5, s.h * .79), (s.w * (k / 5.5 - .5) * 1.3 + s.w * .5 * .9, s.h)], max(1, .7 * u)), tone("fur", 0))
    s.streaks(.8, .98, ("fur", 2), 24 if s.big else 8, (4, 14)); s.specks(16 if s.big else 5, (("ember", 5), ("gold", 4)), .3, .7)


def backdrop(name, seed=0, w=66, h=40):
    s = Sc(w, h, seed); BG.get(name, BG["jungle"])(s); return s


if __name__ == "__main__":
    from vec import sheet
    O = "/tmp/claude-0/s/374069056450/scratchpad/art2/"
    ims = [backdrop(k, sd).img() for k in BG for sd in (1, 2)]; sheet(ims, 6, 4, labels=[k for k in BG for _ in (1, 2)]).save(O + "bgs.png")
    sheet([backdrop(k, 3, 240, 135).img() for k in BG], 4, 2, labels=list(BG)).save(O + "bgs_big.png")
