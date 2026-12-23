"""Every card-art motif in DESIGN.md, as shapes. Each fn draws around (0,0) in about -20..20.

`c` is a vec.Cv, `r` the main ramp. c.small is true at icon sizes: skip fiddly detail there.
"""
import math, random
from vec import Cv, tone, star_pts, smooth, sheet

M, DEF = {}, {}


def motif(name, r):
    def d(f): M[name] = f; DEF[name] = r; return f
    return d


def draw(c, name, r=None, **k): M[name](c, r or DEF[name], **k); return c


# ------------------------------------------------------------ shared parts
def tooth(c, x, y, w, h, r="ivory", lean=0):
    c.paint(c.P([(x - w / 2, y), (x + w / 2, y), (x + lean, y + h)]), r, light=.15)


def head(c, r, gape=1., brow="ember", tongue=True):
    """Tyrannosaur head, facing right, mouth open."""
    g = gape
    c.paint(c.B([(-22, -8), (-10, -4), (-4, 6), (-8, 16), (-24, 20)]), r, light=-.1)  # neck
    with c.sub(-8, 2, rot=8 * g):
        c.flat(c.P([(-4, -2), (22, 0), (20, 7), (2, 10)]), tone("red", 1))
        c.paint(c.B([(-6, -1), (-3, 6), (6, 9), (17, 8), (25, 6), (25, 10), (18, 14), (4, 15), (-7, 10)]), r, light=-.12)
        if tongue: c.paint(c.B([(0, 3), (8, 4), (16, 3), (17, 6), (8, 8), (1, 7)]), "pink", out=False)
        for i in range(5): tooth(c, 7 + i * 4, 9.2 - i * .35, 3, -4.5)
    with c.sub(-8, 0, rot=-9 * g):
        for i in range(6): tooth(c, 5 + i * 3.6, -1.5 - i * .1, 3.2, 5.8 if i % 2 else 4.4)
        c.paint(c.B([(-8, 2), (-8, -8), (-1, -14), (7, -13), (12, -11), (22, -10), (28, -6), (28, -1), (18, 0), (6, 0), (-1, 4)]), r)
        c.paint(c.B([(1, -14), (8, -13.5), (11, -10), (3, -10)]), r, light=.2, rr=3)
        c.flat(c.E(5, -8, 2.8, 2.2), tone("bone", 0)); c.flat(c.E(5.4, -8, 1.9, 1.5), tone("ember", 4)); c.dot(6, -8, tone("bone", 0))
        c.flat(c.E(24.5, -7, 1.3, .8), tone(r, 0))


def pip(c, r="fur", face=True):
    """Hyrax sitting up in profile: loaf body, blunt muzzle, tiny ears, two small tusks."""
    c.paint(c.B([(-17, 19), (-21, 10), (-17, -1), (-7, -7), (5, -4), (10, 6), (9, 19)]), r, light=-.02)
    c.paint(c.B([(2, 18), (1, 6), (6, 0), (11, 5), (12, 18)]), r, light=.4, out=False)
    c.paint(c.B([(-15, 19), (-16, 10), (-8, 7), (-2, 12), (-2, 19)]), r, light=.08)
    for x, w in ((-7, 6), (9, 5)): c.paint(c.E(x, 18.5, w, 2.4), r, light=.12)
    c.paint(c.E(8, -16.5, 3, 3.2), r, light=-.15)
    if not c.small:
        for x, y, h in ((-9, -11, -24), (0, -16, -8), (3.5, -17, 6)):
            with c.sub(x, y, rot=h): c.paint(c.P([(-2.6, 2), (0, -6), (2.6, 2)]), r, light=.05)
    c.paint(c.B([(-9, -3), (-9, -11), (-3, -17), (5, -18.5), (12, -15), (16.5, -9), (16.5, -3), (12, 1.5), (4, 3.5), (-5, 2)]), r, light=.04)
    c.paint(c.E(-5, -16, 4.6, 4.8), r); c.flat(c.E(-4.7, -15.5, 2.3, 2.6), tone("pink", 3))
    c.paint(c.B([(8, -3), (11, -8), (16, -7.5), (17, -3), (12.5, 1)]), "bone", light=.25, out=False)
    c.flat(c.B([(3, -14), (8, -15.5), (11.5, -13), (6, -12)]), tone(r, 5))
    c.flat(c.E(7.2, -9, 2.3, 2.6), tone("bone", 0)); c.dot(6.2, -10.4, tone("bone", 5))
    c.flat(c.E(16.3, -7, 1.6, 1.4), tone("fur", 0)); c.flat(c.L([(16, -5), (14, -2.6), (10.5, -2.6)], 1), tone(r, 1))
    c.flat(c.P([(12.6, -2.2), (14.8, -2.6), (14.2, 1.4)]), tone("bone", 5))
    if not c.small:
        for y in (-3, 0): c.flat(c.L([(8, y - 1), (1, y - 1 + y * .4)], .8), tone(r, 5))
        c.flat(c.L([(-14, 0), (-9, -3)], 1.2), tone(r, 4)); c.flat(c.L([(-16, 6), (-12, 2)], 1.2), tone(r, 4))


def cloud(c, pts, r, **k):
    m = None
    for x, y, q in pts: e = c.E(x, y, q); m = e if m is None else m | e
    c.paint(m, r, **k)


def drop_shape(c, x=0, y=0, s=1):
    return c.B([(x, y - 18 * s), (x + 4 * s, y - 9 * s), (x + 11 * s, y + 3 * s), (x + 9 * s, y + 13 * s), (x, y + 17 * s), (x - 9 * s, y + 13 * s), (x - 11 * s, y + 3 * s), (x - 4 * s, y - 9 * s)])


def flame_shape(c, x=0, y=0, s=1):
    return c.B([(x + 2 * s, y - 20 * s), (x + 4 * s, y - 11 * s), (x + 10 * s, y - 8 * s), (x + 9 * s, y - 2 * s), (x + 14 * s, y + 5 * s), (x + 9 * s, y + 15 * s), (x, y + 18 * s), (x - 9 * s, y + 15 * s), (x - 13 * s, y + 5 * s), (x - 9 * s, y - 3 * s), (x - 7 * s, y - 9 * s), (x - 3 * s, y - 6 * s), (x - 2 * s, y - 13 * s)])


def flame(c, r="fire", x=0, y=0, s=1):
    c.paint(flame_shape(c, x, y, s), "ember", lo=2, hi=3, light=.1)
    c.flat(flame_shape(c, x + .5 * s, y + 5 * s, s * .7), tone(r, 3))
    c.flat(flame_shape(c, x + .5 * s, y + 9.5 * s, s * .42), tone(r, 4))


def skull(c, r="bone", x=0, y=0, s=1):
    with c.sub(x, y, s):
        c.paint(c.R(-7, 6, 7, 16) & c.B([(-8, 4), (8, 4), (7, 17), (0, 18), (-7, 17)]), r, light=-.05)
        c.paint(c.B([(-14, -4), (-11, -14), (0, -18), (11, -14), (14, -4), (11, 6), (6, 9), (-6, 9), (-11, 6)]), r)
        for sx in (-1, 1):
            c.flat(c.B([(sx * 2.5, -2), (sx * 6, -6), (sx * 11, -3), (sx * 9, 3), (sx * 4, 4)]), tone(r, 0))
        c.flat(c.P([(0, 2), (2.6, 8), (-2.6, 8)]), tone(r, 0))
        for i in (-4, 0, 4): c.flat(c.R(i - .6, 11, i + .6, 18), tone(r, 1))


def shieldshape(c, k=1): return c.B([(-14 * k, -15 * k), (0, -17 * k), (14 * k, -15 * k), (14.5 * k, -2 * k), (9 * k, 10 * k), (0, 18 * k), (-9 * k, 10 * k), (-14.5 * k, -2 * k)])


# ------------------------------------------------------------ beasts
@motif("claw", "green")
def _(c, r):
    c.paint(c.B([(24, -22), (8, -20), (-3, -12), (0, -4), (10, 0), (24, -4)]), r)
    for (x, y), a, L in (((-4, -10), 14, 1.), ((3, -4), -2, 1.08), ((12, -1), -20, .95)):
        with c.sub(x, y, L, rot=a):
            c.paint(c.L([(5, -6), (0, -1), (-3, 5)], 9, 7.5), r, light=.05)
            c.paint(c.P(smooth([(-6.5, 4), (-8.5, 12), (-7, 19), (-2, 25)]) + smooth([(-2, 25), (-2.5, 17), (0, 11), (1.5, 6)])), "ivory", light=.05)


@motif("bite", "red")
def _(c, r):
    for sg in (1, -1):
        with c.sub(0, sg * -6, rot=0 if sg > 0 else 180):
            c.paint(c.B([(-24, -6), (-14, -14), (0, -16), (14, -14), (24, -6), (22, 0), (0, -3), (-22, 0)]), r)
            for i in range(7):
                x = -18 + i * 6; h = (6, 8, 11, 7, 11, 8, 6)[i]
                tooth(c, x, -2.5 + abs(i - 3) * .7, 6, h if sg > 0 else h * .85)


@motif("tail", "green")
def _(c, r):
    if r == "plum":  # Kite's: a whip with a vane on the end
        pts = [(-26, 16), (-10, 16), (8, 12), (15, 3), (9, -4)]; c.paint(c.L(pts, 12, 9, 6, 4, 2.6), r); c.flat(c.L([(-26, 13), (-10, 13), (4, 8.6)], 1.4), tone(r, 5))
        with c.sub(8, -5, rot=-38): c.paint(c.P([(0, 4), (-7, -4), (0, -13), (7, -4)]), "pink"); c.flat(c.L([(0, 3), (0, -11)], 1.3), tone(r, 2))
        return
    pts = [(-26, 14), (-12, 15), (3, 10), (12, 0), (12, -10), (3, -17)]
    q = smooth(pts, n=8)
    for i in range(6, len(q) - 4, 6):
        (x, y), (x2, y2) = q[i], q[i + 1]; a = math.atan2(y2 - y, x2 - x); w = 13 * (1 - i / len(q)) + 5
        nx, ny = math.sin(a), -math.cos(a); tx, ty = math.cos(a), math.sin(a)
        c.paint(c.P([(x - tx * 3.4, y - ty * 3.4), (x + tx * 3.4, y + ty * 3.4), (x + nx * w, y + ny * w)]), "ember", light=.05)
    c.paint(c.L(pts, 17, 14, 11, 8, 5, 1.5), r)
    if not c.small:
        for i in range(8, len(q) - 8, 6):
            (x, y), (x2, y2) = q[i], q[i + 1]; a = math.atan2(y2 - y, x2 - x); w = 6 * (1 - i / len(q)) + 1
            c.flat(c.L([(x, y), (x - math.sin(a) * w, y + math.cos(a) * w)], 1.6, 1), tone(r, 2))


@motif("stomp", "green")
def _(c, r):
    c.paint(c.B([(-9, -24), (9, -24), (8, -8), (13, 2), (8, 9), (-10, 9), (-12, 2), (-7, -8)]), r)
    for x, y, w in ((-13, 8, 6), (13, 8, 6), (0, 10, 7)):
        c.paint(c.E(x, y, w, 5), r, light=.08)
        c.paint(c.P([(x - 3.5, y + 1), (x + 3.5, y + 1), (x + (x > 0) * 2 - (x < 0) * 2, y + 9)]), "ivory", light=.1)
    if not c.small:
        for y in (-18, -12, -6): c.flat(c.arc(0, y - 6, 8, 50, 130, 1.4), tone(r, 2))
        for sx in (-1, 1): cloud(c, [(sx * 22, 15, 4), (sx * 27, 13, 3), (sx * 26, 17, 4)], "bone", lo=2, hi=4)


@motif("roar", "green")
def _(c, r):
    if r == "fur":  # hyraxes roar too, technically
        for i in range(3): c.flat(c.arc(6, -4, 17 + i * 6, -40, 30, 2.4, 1.2), tone("ember", 5 - i))
        return pip(c, r)
    if not c.small:
        for i in range(3): c.flat(c.arc(4, 3, 24 + i * 6, -32, 24, 2.4, 1.2), tone("ember", 5 - i))
    with c.sub(-6, 1, .92):
        if r in ("clay", "ember"):
            for x, y, a in ((-15, -7, -62), (-11, -12, -38), (-5, -15, -18)):
                with c.sub(x, y, rot=a): c.paint(c.P([(-3.4, 3), (.5, -9), (3.4, 3)]), "red")
        head(c, r, 1.5)


@motif("skull", "bone")
def _(c, r): skull(c, r)


@motif("horn", "ivory")
def _(c, r):
    out = smooth([(-16, 14), (-6, 2), (2, -10), (14, -21)]); inn = smooth([(14, -21), (14, -4), (10, 8), (2, 18)])
    m = c.P(out + inn); c.paint(m, r)
    for i in range(1, 5):
        t = i / 5.5; k = int(t * (len(out) - 1)); a, b = out[k], inn[len(inn) - 1 - k]
        c.flat(c.L([a, ((a[0] + b[0]) / 2 + 1.5, (a[1] + b[1]) / 2 + 2.5), b], 1.3) & m, tone("bone", 2))
    c.paint(c.B([(-20, 12), (-12, 9), (0, 14), (6, 20), (0, 24), (-18, 22)]), "clay")


@motif("egg", "bone")
def _(c, r):
    m = c.B([(0, -18), (8, -12), (13, 0), (12, 9), (0, 16), (-12, 9), (-13, 0), (-8, -12)]); c.paint(m, r)
    for x, y, q in ((-5, -6, 2.6), (5, -1, 3.2), (-6, 6, 2.2), (4, 10, 1.8), (3, -11, 1.6)): c.flat(c.E(x, y, q, q * .85) & m, tone("fern", 3 if x < 0 else 2))
    if not c.small:
        for i, (a, b) in enumerate((((-20, 12), (6, 19)), ((-6, 19), (20, 12)), ((-18, 16), (12, 16)), ((-12, 20), (17, 17)))): c.paint(c.L([a, ((a[0] + b[0]) / 2, max(a[1], b[1]) + 2), b], 3, 2), "brown", light=.1 * (i % 2))


def zig(y, amp=3, x0=-16, x1=16, n=8): return [(x0 + (x1 - x0) * i / n, y + (amp if i % 2 else -amp)) for i in range(n + 1)]


@motif("cracked_egg", "bone")
def _(c, r):
    e = lambda: c.B([(0, -18), (8, -12), (13, 0), (12, 9), (0, 16), (-12, 9), (-13, 0), (-8, -12)])
    z = zig(-2)
    c.flat(c.E(0, -4, 13, 7), tone("ember", 4)); c.flat(c.E(0, -4, 9, 5), tone("ember", 5))
    c.paint(e() & c.P(z + [(16, 24), (-16, 24)]), r)
    with c.sub(2, -5, rot=12): c.paint(e() & c.P(z + [(16, -24), (-16, -24)]), r)
    if not c.small:
        c.flat(c.L([(-3, 1), (-1, 6), (-4, 9)], 1.4, curve=False), tone(r, 1)); c.flat(c.L([(6, 1), (5, 5)], 1.2), tone(r, 1))
        for x, y in ((-18, -8), (19, -4), (15, -16)): c.paint(c.P([(x - 2, y + 1), (x + 1, y - 2), (x + 2.5, y + 2)]), r)


@motif("hatchling", "green")
def _(c, r):
    c.paint(c.B([(-9, -2), (-9, -12), (-2, -19), (7, -17), (15, -11), (16, -6), (9, -3), (6, 6), (-7, 6)]), r)
    c.paint(c.P([(-9, -13), (-14, -15), (-10, -8)]) | c.P([(-6, -18), (-9, -22), (-2, -19.5)]), "ember")
    c.flat(c.E(4, -11, 3, 3.4), tone("bone", 0)); c.flat(c.E(4.5, -11, 2, 2.6), tone("ember", 4)); c.flat(c.E(5, -11, 1.2, 1.6), tone("bone", 0)); c.dot(4, -12.6, tone("bone", 5))
    c.dot(14, -10, tone(r, 0)); c.flat(c.L([(8, -6), (15, -7)], 1), tone(r, 0)); c.flat(c.E(-1, -4, 3, 2), tone(r, 4))
    e = c.B([(0, -18), (9, -10), (14, 0), (13, 9), (0, 17), (-13, 9), (-14, 0), (-9, -10)])
    c.paint(e & c.P(zig(2, 3.2) + [(17, 24), (-17, 24)]), "bone")
    c.paint(c.B([(8, 0), (12, -1), (14, 3), (10, 4)]), r); c.paint(c.B([(-8, 0), (-12, -1), (-14, 3), (-10, 4)]), r)
    for x, y in ((-5, 9), (4, 11)): c.flat(c.E(x, y, 2, 1.7), tone("fern", 3))


@motif("feather", "red")
def _(c, r):
    c.paint(c.P(smooth([(13, -20), (3, -15), (-6, -4), (-9, 8), (-8, 13)]) + smooth([(-8, 13), (2, 9), (9, 1), (14, -9), (13, -20)])), r)
    c.flat(c.P(smooth([(13, -20), (7, -9), (0, 3), (-8, 13)]) + smooth([(-8, 13), (2, 9), (9, 1), (14, -9), (13, -20)])), tone(r, 2))
    for x, y, dx, dy in ((7, -4, 6, -1), (1, 5, 6, 1), (-4, -4, -5, -1)):
        if not c.small: c.flat(c.L([(x, y), (x + dx, y + dy)], 1.4), tone(r, 0))
    c.flat(c.L([(12, -18), (5, -7), (-3, 6), (-14, 21)], 1., 1.6, 1.8), tone("bone", 5))


@motif("wing", "bone")
def _(c, r):
    if r == "plum":
        with c.sub(-20, 12, 1.42, rot=6): membrane(c, r)
        return
    for i, (a, L) in enumerate(((62, 20), (44, 24), (26, 28), (8, 31), (-10, 33), (-28, 34))):
        with c.sub(-14, 8 - i * 1.5, rot=a - 24): c.paint(c.B([(0, -3.5), (L * .6, -4.2), (L, -1), (L * .8, 3), (L * .3, 4), (0, 3)]), r, light=-.12 + i * .02)
    for i, (a, L) in enumerate(((30, 15), (8, 18), (-14, 20), (-34, 22))):
        with c.sub(-14, 5 - i * 1.5, rot=a - 18): c.paint(c.B([(0, -4), (L * .7, -4), (L, 0), (L * .7, 3), (0, 4)]), r, light=.12)
    c.paint(c.B([(-20, 12), (-20, 0), (-12, -9), (-4, -14), (-2, -10), (-8, -2), (-10, 10)]), r, light=.2)


@motif("scale", "green")
def _(c, r):
    for row in range(3):
        for i in range(-2, 3):
            x = i * 11 + (row % 2) * 5.5; y = 10 - row * 10
            if abs(x) > 17: continue
            c.paint(c.B([(x - 6, y - 8), (x + 6, y - 8), (x + 6.5, y + 1), (x, y + 9), (x - 6.5, y + 1)]), r, light=.1 * (((i * 7 + row * 3) % 3) - 1))
            if not c.small: c.flat(c.L([(x, y - 3), (x, y + 5)], 1.2), tone(r, 5))


@motif("spike", "bone")
def _(c, r):
    for x, a, L in ((-14, -34, 20), (14, 34, 20), (-7, -16, 28), (8, 17, 27), (0, 0, 34)):
        with c.sub(x * .8, 14, rot=a): c.paint(c.P(smooth([(-5, 2), (-3, -L * .5), (0, -L)]) + smooth([(0, -L), (3, -L * .5), (5, 2)])), r)
    c.paint(c.B([(-22, 20), (-18, 12), (-6, 9), (8, 9), (19, 12), (22, 20)]), "clay")


@motif("eye", "ember")
def _(c, r):
    c.paint(c.B([(-23, 0), (-12, -11), (2, -14), (15, -9), (23, 1), (12, 10), (-2, 13), (-14, 9)]), dict(ember="green", teal="plum", blue="steel", gold="fur", violet="night", red="stone").get(r, "green"), light=-.15)
    m = c.P(smooth([(-18, 1), (-8, -7), (3, -9), (12, -5), (18, 1)]) + smooth([(18, 1), (8, 7), (-3, 8.5), (-12, 6), (-18, 1)]))
    c.flat(m, tone("ember", 5)); c.flat(m & c.E(1, -1, 10, 11), tone(r, 4)); c.flat(m & c.E(1.5, 0, 7.5, 9), tone(r, 3))
    c.flat(m & c.P([(1, -11), (4, -1), (1, 11), (-2, -1)]), tone("bone", 0)); c.edge(m, tone("bone", 0)); c.flat(c.E(-3, -4, 2, 1.7), tone("bone", 5))


@motif("paw", "fur")
def _(c, r):
    c.paint(c.B([(-13, 20), (-13, 4), (-8, -3), (8, -3), (13, 4), (13, 20)]), r)
    for x, y in ((-12, -6), (-4.3, -11), (4.3, -11), (12, -6)):
        c.paint(c.E(x, y, 4.8, 6.4), r); c.flat(c.E(x, y + .8, 2.6, 3.4), tone("clay", 4)); c.paint(c.P([(x - 1.7, y - 5), (x + 1.7, y - 5), (x, y - 10)]), "ivory")
    c.paint(c.B([(-8, 11), (-6, 3), (0, 1), (6, 3), (8, 11), (3, 12), (0, 11), (-3, 12)]), "clay", light=.1, out=False)


@motif("tusk", "ivory")
def _(c, r):
    for sx in (-1, 1):
        c.paint(c.P(smooth([(sx * 7, -20), (sx * 16, -10), (sx * 19, 4), (sx * 12, 17), (sx * 2, 20)]) + smooth([(sx * 2, 20), (sx * 9, 11), (sx * 10, 0), (sx * 7, -9), (sx * 1, -15)])), r)
        with c.sub(sx * 5, -18, rot=sx * 32): c.paint(c.R(-7, -4, 7, 3), "gold", rr=2)


@motif("tooth", "ivory")
def _(c, r):
    c.paint(c.B([(-14, -8), (-11, -17), (-5, -17), (0, -14), (5, -17), (11, -17), (14, -8), (12, 1), (10, 9), (8, 19), (4.5, 18), (2.5, 9), (0, 5), (-2.5, 9), (-4.5, 18), (-8, 19), (-10, 9), (-12, 1)]), r)
    c.flat(c.L([(-4, -11), (0, -8.5), (4, -11)], 1.4), tone("bone", 2)); c.shine(-8, -10, 2)


@motif("hyrax", "fur")
def _(c, r): pip(c, r)


@motif("hyrax_group", "fur")
def _(c, r):
    for x, y, s, l, f in ((-15, -5, .72, r, 1), (17, -5, .72, r, 0), (0, 3, .9, r, 0)):
        with c.sub(x, y, s, flip=bool(f)): pip(c, l)


@motif("flipper", "steel")
def _(c, r):
    c.paint(c.P(smooth([(22, -22), (6, -16), (-9, -4), (-18, 9), (-17, 17)]) + smooth([(-17, 17), (-12, 16), (-8, 19), (-3, 15), (2, 17), (6, 12), (12, 12), (20, 3), (26, -6)])), r)
    for a, b in (((8, -8), (-12, 13)), ((13, -5), (-3, 12)), ((17, -1), (7, 9))): c.flat(c.L([a, ((a[0] + b[0]) / 2 - 1.5, (a[1] + b[1]) / 2 - .5), b], 1.6, 1.2), tone(r, 2))
    for x, y in ((-15, 14), (-6, 16), (4, 13)): c.paint(c.P([(x - 1.8, y), (x + 1.8, y), (x - 1, y + 5)]), "bone")


def fishy(c, r, slim=1., fin=None):
    fin = fin or r
    c.paint(c.B([(12, 0), (22, -9 * slim), (25, -8 * slim), (21, 0), (25, 9 * slim), (22, 10 * slim)]), fin, light=-.05)
    c.paint(c.B([(-6, -8 * slim), (0, -16 * slim), (10, -13 * slim), (8, -5 * slim)]), fin, light=-.05)
    c.paint(c.B([(-2, 7 * slim), (3, 14 * slim), (8, 11 * slim), (6, 5 * slim)]), fin, light=-.1)
    m = c.B([(-22, 0), (-14, -8 * slim), (0, -10.5 * slim), (10, -5 * slim), (15, 0), (10, 5 * slim), (0, 10 * slim), (-14, 7 * slim)])
    c.paint(m, r); return m


@motif("fish", "ember")
def _(c, r):
    m = fishy(c, r, 1.12, "red")
    c.flat(c.L([(-10, -9), (-7, 0), (-10, 8)], 1.4) & m, tone(r, 1))
    if not c.small:
        for x, y in ((-2, -4), (3, 0), (-2, 4), (7, -2), (7, 3)): c.flat(c.arc(x - 2, y, 3, -60, 60, 1.2), tone(r, 2))
    c.flat(c.E(-14.5, -2.5, 2.6), tone("bone", 5)); c.flat(c.E(-15, -2.5, 1.4), tone("bone", 0)); c.flat(c.L([(-21, 2.5), (-17, 3)], 1.2), tone(r, 0))


@motif("herring", "steel")
def _(c, r):
    m = fishy(c, r, .72, "blue")
    c.flat(c.B([(-20, -2), (-10, -7), (2, -8), (12, -2.5), (0, -3), (-10, -2)]) & m, tone("blue", 2)); c.flat(c.L([(-9, -1), (11, 0)], 1.4), tone("bone", 5))
    c.flat(c.E(-15, -1.2, 2.2), tone("bone", 5)); c.flat(c.E(-15.4, -1.2, 1.2), tone("bone", 0)); c.flat(c.L([(-9.5, -5), (-8.5, 0), (-9.5, 4)], 1.2) & m, tone(r, 1))


# ------------------------------------------------------------ plants & body
@motif("leaf", "green")
def _(c, r):
    c.paint(c.L([(-20, 20), (-12, 12)], 2.6, 2.2), "brown")
    c.paint(c.P(smooth([(-13, 13), (-16, -2), (-6, -15), (18, -20)]) + smooth([(18, -20), (17, 2), (5, 14), (-13, 13)])), r)
    c.flat(c.P(smooth([(-13, 13), (0, 0), (18, -20)]) + smooth([(18, -20), (17, 2), (5, 14), (-13, 13)])), tone(r, 2))
    c.flat(c.L([(-14, 14), (0, 0), (16, -18)], 1.8, 1), tone(r, 5))
    if not c.small:
        for t in (.25, .5, .72):
            x, y = -13 + 29 * t, 13 - 30 * t; c.flat(c.L([(x, y), (x - 2, y - 8 + 3 * t)], 1.2), tone(r, 2)); c.flat(c.L([(x, y), (x + 8 - 3 * t, y + 1)], 1.2), tone(r, 3))


@motif("fern", "green")
def _(c, r):
    for sgn, base, sc in ((-1, 2, .85), (1, 0, 1)):
        with c.sub(0, 0, sc, flip=sgn < 0):
            q = smooth([(-6, 22), (-4, 6), (4, -10), (18, -18)], n=9)
            for i in range(3, len(q) - 1, 6 if c.small else 3):
                (x, y), (x2, y2) = q[i], q[min(i + 1, len(q) - 1)]; a = math.atan2(y2 - y, x2 - x); L = 14 * math.sin(math.pi * min(.96, .28 + i / len(q) * .72)) + 1.5
                for s, l in ((-1, .1), (1, -.1)):
                    b = a + s * 1.05; c.paint(c.L([(x, y), (x + math.cos(b) * L * .6, y + math.sin(b) * L * .6), (x + math.cos(b) * L, y + math.sin(b) * L + 1.5)], 4, 3.4, .8), r, light=l)
            c.flat(c.L([(-6, 22), (-4, 6), (4, -10), (18, -18)], 2, 1), tone(r, 5))


@motif("bone", "bone")
def _(c, r):
    m = c.L([(-11, 11), (11, -11)], 7)
    for x, y in ((-15, 9), (-9, 15), (15, -9), (9, -15)): m |= c.E(x, y, 5.6)
    c.paint(m, r)
    if not c.small: c.flat(c.L([(-3, 0), (0, 4), (3, 3)], 1.2, curve=False), tone(r, 1))


@motif("heart", "red")
def _(c, r):
    c.paint(c.B([(0, -9), (7, -16), (16, -13), (18, -3), (11, 8), (0, 18), (-11, 8), (-18, -3), (-16, -13), (-7, -16)]), r); c.shine(-9, -8, 2.6)


@motif("shield", "steel")
def _(c, r):
    c.paint(shieldshape(c), "gold", rr=3); c.paint(shieldshape(c, .76), r, rr=8, out=not c.small)
    c.paint(c.P(star_pts(4, 8, 2.6)), "gold", rr=3, out=False, light=.2)
    if not c.small:
        for x, y in ((-11, -12), (11, -12), (0, 14)): c.dot(x, y, tone("gold", 5))


@motif("mushroom", "red")
def _(c, r):
    if not c.small: c.paint(c.B([(8, 18), (10, 8), (15, 8), (16, 18)]), "bone"); c.paint(c.B([(4, 9), (7, 2), (13, 0), (19, 3), (21, 9), (13, 11)]), r)
    c.paint(c.B([(-8, 19), (-6, 2), (4, 2), (6, 19), (-1, 20)]), "bone"); c.flat(c.E(-1, 3, 12, 2.6), tone("bone", 1))
    m = c.B([(-20, 1), (-17, -11), (-2, -19), (12, -12), (17, 1), (8, 4), (-10, 4)]); c.paint(m, r)
    for x, y, q in ((-9, -8, 3.2), (3, -11, 3), (9, -3, 2.4), (-1, -2, 2)): c.flat(c.E(x, y, q, q * .8) & m, tone("bone", 5))


@motif("berry", "violet")
def _(c, r):
    c.paint(c.L([(0, -8), (3, -19)], 2.4), "brown"); c.paint(c.B([(3, -14), (10, -21), (19, -18), (13, -11)]), "green"); c.paint(c.B([(0, -13), (-8, -20), (-16, -16), (-8, -10)]), "green")
    for x, y in ((0, -6), (-9, -2), (9, -2), (-5, 7), (6, 7), (0, 15)):
        c.paint(c.E(x, y, 6.2), r); c.shine(x - 2.2, y - 2.6, 1.5)


@motif("meal", "ember")
def _(c, r):
    if not c.small:
        for x in (-8, 1, 10): c.flat(c.L([(x, -8), (x - 3, -13), (x + 2, -17), (x, -22)], 2.4, 1), tone("bone", 5), 170)
    with c.sub(1, -3, .6, rot=-28): fishy(c, "steel", 1); c.flat(c.E(-15, -2, 2), tone("bone", 0))
    c.paint(c.E(0, 1, 19, 5), "clay", rr=2); c.flat(c.E(0, 1.6, 15.5, 3.2), tone(r, 3)); c.flat(c.E(-3, 1, 7, 1.6), tone(r, 4)); c.paint(c.E(7, 1, 3, 2), "green")
    c.paint(c.P(smooth([(-19, 2), (-15, 13), (-7, 19)]) + smooth([(7, 19), (15, 13), (19, 2)])) & ~c.E(0, 0, 19, 5), "clay")
    c.flat(c.arc(0, -1, 18, 40, 140, 2, ry=12), tone("gold", 4))


@motif("bed", "moss")
def _(c, r):
    for x, a in ((-18, -60), (-13, -36), (13, 36), (18, 60)):
        with c.sub(x, 12, rot=a): c.paint(c.B([(-4, 2), (-3, -10), (0, -15), (3, -10), (4, 2)]), "green")
    c.paint(c.B([(-23, 12), (-14, 6), (14, 6), (23, 12), (18, 20), (-18, 20)]), "brown")
    c.paint(c.B([(-15, 9), (-14, -1), (-4, -6), (8, -4), (15, 3), (15, 10), (0, 12)]), "fur")
    c.paint(c.B([(-19, 8), (-18, 1), (-12, -2), (-6, 2), (-6, 9), (-13, 11)]), "fur", light=.15); c.paint(c.E(-14, -2, 2.4), "fur"); c.flat(c.arc(-13, 3, 2.4, 20, 160, 1.2), tone("fur", 0))
    c.paint(c.B([(-3, 8), (0, -5), (12, -4), (17, 5), (15, 12), (2, 13)]), r)
    if not c.small:
        for x, y, s in ((-4, -12, 1.), (4, -18, .8)):
            c.flat(c.L([(x - 2.5 * s, y - 2.5 * s), (x + 2.5 * s, y - 2.5 * s), (x - 2.5 * s, y + 2.5 * s), (x + 2.5 * s, y + 2.5 * s)], 1.3, curve=False), tone("bone", 5))


# ------------------------------------------------------------ water & ice
@motif("wave", "blue")
def _(c, r):
    c.paint(c.P(smooth([(-32, 16), (-24, 6), (-15, -8), (-2, -18), (12, -17), (19, -8), (16, -1)]) + smooth([(16, -1), (13, -8), (5, -9), (0, -2), (3, 8), (14, 14), (34, 16)]) + [(34, 24), (-32, 24)]), r)
    m = c.P(smooth([(-24, 14), (-14, -4), (-2, -13), (8, -13)]) + smooth([(8, -13), (-2, -4), (-3, 8), (8, 18)])); c.flat(m, tone(r, 2)); c.flat(c.L([(-18, 16), (-10, 0), (1, -11)], 2.4, 1.2), tone(r, 4)); c.flat(c.L([(-9, 18), (-6, 6), (-2, -3)], 1.8, 1), tone(r, 4))
    cloud(c, [(-4, -18, 4), (3, -20, 4.6), (11, -18, 4.4), (17, -13, 4.2), (20, -6, 3.6), (18, 0, 2.6), (12, -10, 3)], "white", light=.1)
    cloud(c, [(-26, 20, 5), (-17, 21, 4), (-8, 20, 4.6), (2, 21, 4), (12, 19, 5), (22, 20, 4.6), (30, 20, 4)], "white", light=.05)
    if not c.small:
        for x, y in ((24, -14), (27, -6), (22, 4), (-10, -20)): c.flat(c.E(x, y, 1.3), tone("white", 5))


@motif("whirlpool", "blue")
def _(c, r):
    c.paint(c.E(0, 3, 26, 16), r, rr=4)
    for i, (k, t) in enumerate(((22, 2), (17, 1), (12, 2), (7, 0))): c.flat(c.E(0, 3 + i * .8, k, k * .6), tone(r, t))
    for k in range(3):
        q = [((25 - i * 1.02) * math.cos(math.radians(k * 120 + i * 17)), 3 + i * .12 + (25 - i * 1.02) * .6 * math.sin(math.radians(k * 120 + i * 17))) for i in range(22)]
        c.flat(c.L(q, 3, 2.4, 1), tone("white", 5 if k == 0 else 4) if k < 2 else tone(r, 4))


@motif("bubble", "teal")
def _(c, r):
    for x, y, q in ((-6, 3, 13), (13, -8, 7.5), (12, 12, 4.5), (-1, -16, 3.6)):
        c.flat(c.E(x, y, q), tone(r, 3), 90); c.flat(c.ring(x, y, q, q, 1.6), tone(r, 4)); c.edge(c.E(x, y, q), tone(r, 0))
        c.flat(c.arc(x, y, q * .7, 10, 80, 1.6), tone(r, 5)); c.flat(c.E(x - q * .4, y - q * .45, q * .24, q * .17, -40), tone("bone", 5))


def crystal(c, L, w, r):
    """Upright faceted shard, base at origin."""
    o = [(-w, 0), (-w * 1.05, -L * .66), (-w * .1, -L), (w, -L * .6), (w * .8, 0)]; m = c.P(o)
    c.edge(m, tone(r, 0)); c.flat(m, tone(r, 3)); c.flat(c.P([(-w, 0), (-w * 1.05, -L * .66), (-w * .1, -L), (-w * .35, -L * .55), (-w * .3, 0)]) & m, tone(r, 5)); c.flat(c.P([(w, -L * .6), (w * .8, 0), (w * .3, 0), (w * .35, -L * .52)]) & m, tone(r, 2)); c.flat(c.P([(-w * .1, -L), (w, -L * .6), (w * .35, -L * .52), (-w * .35, -L * .55)]) & m, tone(r, 4))


@motif("ice_shard", "ice")
def _(c, r):
    for x, a, L, w in ((-9, -34, 25, 5), (10, 32, 24, 5), (-3, -12, 31, 5.4), (5, 9, 36, 6.4)):
        with c.sub(x * .8, 18, rot=a): crystal(c, L, w, r)
    if not c.small: c.paint(c.B([(-18, 20), (-12, 15), (0, 17), (12, 15), (18, 20), (0, 22)]), "white")


@motif("snowflake", "ice")
def _(c, r):
    m = c.P(star_pts(6, 5, 4))
    for i in range(6):
        a = math.radians(30 + 60 * i); p = lambda d, o=0: (d * math.cos(a) - o * math.sin(a), d * math.sin(a) + o * math.cos(a))
        m |= c.L([p(0), p(18.5)], 3.2)
        for d, q in ((8, 5), (13, 5)):
            for s in (-1, 1): m |= c.L([p(d), p(d + q * .8, s * q)], 2.6)
    c.paint(m, r, light=.25); c.flat(c.P(star_pts(6, 4.4, 2.4)), tone(r, 2))


@motif("iceberg", "ice")
def _(c, r):
    c.flat(c.P([(-19, 5), (19, 5), (13, 15), (4, 22), (-8, 19), (-16, 12)]), tone("blue", 2)); c.flat(c.P([(-14, 5), (0, 5), (-2, 17), (-9, 14)]), tone("blue", 3))
    m = c.P([(-20, 5), (-15, -6), (-9, -9), (-4, -20), (3, -15), (8, -17), (14, -5), (20, 5)]); c.edge(m, tone(r, 0)); c.flat(m, tone(r, 3))
    c.flat(c.P([(-20, 5), (-15, -6), (-9, -9), (-4, -20), (-3, -9), (-7, 0), (-6, 5)]), tone(r, 5)); c.flat(c.P([(8, -17), (14, -5), (20, 5), (10, 5), (6, -4)]), tone(r, 2)); c.flat(c.P([(-4, -20), (3, -15), (1, -6), (-3, -9)]), tone(r, 4))
    c.flat(c.L([(-26, 5), (26, 5)], 1.8), tone("white", 5)); c.flat(c.L([(-22, 8), (-10, 8)], 1), tone("blue", 5)); c.flat(c.L([(8, 9), (20, 9)], 1), tone("blue", 5))


@motif("anchor", "steel")
def _(c, r):
    c.paint(c.ring(0, -16, 5, 5, 2.6), r)
    m = c.L([(0, -11), (0, 16)], 4.4) | c.L([(-9, -6), (9, -6)], 3.8) | c.arc(0, 2, 15, 12, 168, 4.8)
    for sx in (-1, 1): m |= c.P([(sx * 19.5, 1), (sx * 8.5, 5), (sx * 17, 12)]) | c.P([(sx * 19.5, -2), (sx * 10, 6), (sx * 19, 10)])
    c.paint(m, r)
    if not c.small: c.paint(c.L([(-1, -16), (-11, -13), (-13, -3), (-5, 4), (4, 1), (9, 8), (22, 10)], 2.2), "bone")


@motif("trident", "gold")
def _(c, r):
    with c.sub(0, 0, 1.05, rot=32):
        c.paint(c.L([(0, -4), (0, 24)], 3.4), "brown")
        m = c.L([(0, -4), (0, -16)], 3.2) | c.P([(0, -25), (4, -15), (-4, -15)])
        for s in (-1, 1): m |= c.L([(0, -3), (s * 7, -5), (s * 8.5, -13)], 3.4) | c.P([(s * 9, -22), (s * 12.5, -12), (s * 4.5, -13)])
        c.paint(m, r); c.paint(c.R(-3.5, -4, 3.5, 1), "red", rr=2)


@motif("shell", "pink")
def _(c, r):
    c.paint(c.B([(-7, 14), (7, 14), (9, 19), (0, 20), (-9, 19)]), r)
    m = c.P([(0, 17)] + smooth([(-17, 5), (-19, -3), (-15, -10), (-9, -15), (0, -18), (9, -15), (15, -10), (19, -3), (17, 5)])); c.paint(m, r, rr=10)
    for a in (-66, -40, -14, 14, 40, 66): x = math.sin(math.radians(a)); y = -math.cos(math.radians(a)); c.flat(c.L([(0, 16), (x * 19, y * 21 + 4)], 1., 1.7) & m, tone(r, 2))
    c.flat(c.arc(0, 4, 13, 200, 340, 1.2, ry=11) & m, tone(r, 5))


@motif("pearl", "white")
def _(c, r):
    c.paint(c.P(smooth([(-20, 2), (-19, -8), (-9, -17), (6, -18), (17, -11), (20, 2)])), "violet"); c.flat(c.P(smooth([(-16, 2), (-14, -7), (-6, -13), (6, -14), (13, -8), (16, 2)])), tone("pink", 4)); c.flat(c.P(smooth([(-11, 2), (-8, -7), (3, -10), (11, 2)])), tone("pink", 5))
    c.paint(c.P(smooth([(-21, 4), (-14, 15), (0, 19), (14, 15), (21, 4)]) + smooth([(21, 4), (0, 9), (-21, 4)])), "violet"); c.paint(c.E(0, 1, 7.5), r); c.shine(-2.5, -2, 2)


@motif("drop", "blue")
def _(c, r): c.paint(drop_shape(c), r); c.shine(-4.5, 2, 2.2); c.flat(c.arc(0, 4, 8, 20, 80, 1.6), tone(r, 5))


@motif("venom_drop", "green")
def _(c, r):
    c.paint(c.P([(-24, -24), (24, -24), (18, -17), (0, -13), (-18, -17)]), "ivory") if not c.small else 0
    c.paint(drop_shape(c, 0, 3, .95), r, light=.05); c.shine(-4, 5, 2.2)
    for x, y, q in ((3, 8, 2.4), (-3, 13, 1.6), (4, 1, 1.4)): c.flat(c.E(x, y, q), tone(r, 5)); c.flat(c.E(x + .4, y + .4, q * .5), tone(r, 3))
    if not c.small:
        c.paint(drop_shape(c, -17, 9, .35), r); c.paint(drop_shape(c, 17, 4, .3), r)


@motif("skull_drop", "red")
def _(c, r): c.paint(drop_shape(c, 0, 0, 1.1), r); skull(c, "bone", 0, 6, .5)


# ------------------------------------------------------------ sky & fire
@motif("moon", "bone")
def _(c, r):
    c.paint(c.E(0, 0, 17) & ~c.E(8, -5, 14), r)
    if not c.small:
        for x, y, q in ((-12, 1, 1.6), (-6, 11, 1.8), (-9, -8, 1.2)): c.flat(c.E(x, y, q), tone(r, 2))
        for x, y in ((10, -6), (17, 6), (4, 2)): c.flat(c.P(star_pts(4, 3, .8, cx=x, cy=y)), tone(r, 5))


@motif("sun", "ember")
def _(c, r):
    for i in range(12):
        a = i * 30; L = 20 if i % 2 == 0 else 16
        with c.sub(0, 0, rot=a): c.paint(c.P([(-3.4, -10), (3.4, -10), (0, -L)]), r, light=.05)
    c.paint(c.E(0, 0, 11.5), r, light=.25); c.shine(-4, -4, 2.4, tone("bone", 5))


@motif("sunbeam", "ember")
def _(c, r):
    for x0, x1, w0, w1, a in ((14, -22, 3, 9, 90), (19, -4, 3, 10, 120), (24, 14, 3, 9, 90)):
        c.flat(c.P([(x0 - w0, -20), (x0 + w0, -20), (x1 + w1, 20), (x1 - w1, 20)]), tone(r, 5), a)
        c.flat(c.P([(x0 - w0 * .4, -20), (x0 + w0 * .4, -20), (x1 + w1 * .45, 20), (x1 - w1 * .45, 20)]), tone("bone", 5), a)
    c.paint(c.E(20, -20, 12), r, light=.3)
    if not c.small: c.paint(c.B([(-30, 22), (-20, 15), (-4, 13), (12, 16), (22, 22)]), "stone", light=.2)


@motif("star", "gold")
def _(c, r):
    c.paint(c.P(star_pts(5, 20, 8.6, cy=1)), r, light=.05)
    for i in range(5):
        a = math.radians(-90 + 72 * i); b = math.radians(-54 + 72 * i); c.flat(c.P([(0, 1), (17 * math.cos(a), 1 + 17 * math.sin(a)), (7.6 * math.cos(b), 1 + 7.6 * math.sin(b))]), tone(r, 5 if i in (4, 3) else 2 if i in (1, 2) else 3))


@motif("meteor", "stone")
def _(c, r):
    c.paint(c.P(smooth([(-18, 6), (-6, -8), (8, -16), (30, -26)]) + smooth([(30, -26), (22, -10), (12, 4), (0, 18)])), "ember", lo=2, hi=3)
    c.flat(c.P(smooth([(-16, 4), (-2, -6), (22, -20)]) + smooth([(22, -20), (10, 0), (0, 12)])), tone("ember", 4)); c.flat(c.P(smooth([(-14, 4), (0, -3), (14, -13)]) + smooth([(14, -13), (6, 2), (-2, 10)])), tone("ember", 5))
    m = c.B([(-20, 6), (-16, -2), (-7, -5), (1, 0), (3, 9), (-2, 17), (-11, 19), (-18, 14)]); c.paint(m, r)
    for x, y, q in ((-11, 3, 2.4), (-5, 11, 3), (-14, 11, 1.8)): c.flat(c.E(x, y, q, q * .8), tone(r, 1)); c.flat(c.arc(x, y, q, 20, 120, 1), tone(r, 4))
    c.flat(c.L([(-3, 1), (-7, 6), (-4, 9)], 1.4, curve=False), tone("ember", 4))


@motif("flame", "fire")
def _(c, r): flame(c, r); (c.small or [c.flat(c.E(x, y, 1.2), tone("ember", 4)) for x, y in ((-14, -10), (15, -14), (18, -2))])


@motif("lava", "ember")
def _(c, r):
    c.paint(c.B([(-28, 18), (-24, 9), (-8, 5), (12, 6), (26, 11), (28, 19), (0, 23)]), "stone"); c.flat(c.E(0, 13, 22, 6.4), tone(r, 2)); c.flat(c.E(0, 12.4, 19, 5), tone(r, 3)); c.flat(c.E(-3, 12, 12, 2.6), tone(r, 4))
    c.paint(c.P(smooth([(-9, 13), (-5, 2), (-6, -8), (-1, -17)]) + smooth([(-1, -17), (5, -8), (4, 2), (9, 13)])), r, light=.25)
    c.flat(c.P(smooth([(-3, 12), (-1, 0), (-1, -10)]) + smooth([(-1, -10), (2, 0), (3, 12)])), tone(r, 5))
    for x, y, q in ((-13, -4, 3), (12, -7, 3.4), (-8, -15, 2), (17, 3, 2), (7, -18, 1.8)): c.paint(c.E(x, y, q), r, light=.25)


@motif("ash", "stone")
def _(c, r):
    c.paint(c.B([(-24, 20), (-15, 11), (-6, 4), (2, 1), (9, 7), (18, 13), (25, 20)]), r, light=.1)
    for x, y in ((-7, 12), (2, 9), (9, 15), (-13, 17)): c.flat(c.E(x, y, 1.8, 1.1), tone("ember", 3)); c.dot(x, y - .5, tone("ember", 4))
    for i, (x, y) in enumerate(((-12, -4), (-4, -12), (6, -8), (13, -16), (15, -1), (-16, -15), (1, -20), (-1, -3))): c.paint(c.P([(x - 2, y), (x, y - 1.8), (x + 2.4, y + .4), (x, y + 1.7)]), "ember" if i % 3 == 0 else r, light=.3)


@motif("smoke", "stone")
def _(c, r):
    cloud(c, [(9, -14, 5), (3, -17, 4), (14, -9, 4)], r, light=.2); cloud(c, [(-3, -6, 8), (6, -5, 7), (-11, -2, 5)], r, light=.12); cloud(c, [(-10, 10, 8), (2, 8, 10), (13, 11, 7), (-17, 14, 5), (0, 16, 7)], r, light=.05)


@motif("bolt", "gold")
def _(c, r):
    m = c.P([(4, -22), (-13, 3), (-3, 3), (-8, 22), (13, -5), (3, -5), (12, -22)]); c.paint(m, r, light=.15, rr=5); c.flat(c.P([(5, -20), (-10, 2), (-6, 2), (8, -20)]) & m, tone(r, 5))


@motif("spiral", "violet")
def _(c, r):
    q = [((1 + i * .66) * math.cos(math.radians(i * 32)), (1 + i * .66) * math.sin(math.radians(i * 32))) for i in range(28)]
    c.paint(c.L(q, 3.4, 5, 5.4, 2), r)


@motif("arrow_up", "green")
def _(c, r): c.paint(c.P([(0, -19), (16, -2), (7, -2), (7, 18), (-7, 18), (-7, -2), (-16, -2)]), r, rr=6, light=.05)


@motif("arrow_down", "red")
def _(c, r): c.paint(c.P([(0, 19), (16, 2), (7, 2), (7, -18), (-7, -18), (-7, 2), (-16, 2)]), r, rr=6, light=.05)


# ------------------------------------------------------------ earth
@motif("rock", "stone")
def _(c, r):
    m = c.P([(-20, 16), (-17, 0), (-9, -11), (4, -14), (15, -6), (21, 8), (18, 17)]); c.edge(m, tone(r, 0)); c.flat(m, tone(r, 3))
    c.flat(c.P([(-17, 0), (-9, -11), (4, -14), (0, -4), (-8, 2)]), tone(r, 5)); c.flat(c.P([(4, -14), (15, -6), (9, 2), (0, -4)]), tone(r, 4)); c.flat(c.P([(15, -6), (21, 8), (18, 17), (10, 17), (9, 2)]), tone(r, 2)); c.flat(c.P([(-20, 16), (-17, 0), (-8, 2), (-10, 16)]), tone(r, 4)); c.flat(c.P([(0, 17), (2, 7), (9, 2), (10, 17)]), tone(r, 2))
    if not c.small: c.flat(c.L([(-8, 2), (-2, 7), (-4, 12)], 1.2, curve=False), tone(r, 1)); [c.paint(c.E(x, y, q, q * .7), r) for x, y, q in ((-23, 18, 3), (24, 18, 2.6))]


@motif("boulder", "stone")
def _(c, r):
    c.paint(c.B([(-17, 0), (-13, -12), (-1, -17), (12, -13), (18, 0), (13, 13), (0, 18), (-13, 13)]), r)
    c.flat(c.L([(-4, -16), (-1, -8), (-7, -2), (-2, 5), (-5, 10)], 1.6, 1.2, curve=False), tone(r, 0)); c.flat(c.L([(-2, 5), (6, 7), (9, 13)], 1.3, curve=False), tone(r, 0)); c.flat(c.L([(-1, -8), (6, -6)], 1.2), tone(r, 0))
    if not c.small:
        c.paint(c.B([(4, -14), (11, -12), (15, -6), (9, -7), (5, -10)]), "moss", out=False)


@motif("burrow", "clay")
def _(c, r):
    c.paint(c.B([(-28, 21), (-22, 5), (-10, -9), (2, -13), (14, -8), (24, 6), (28, 21)]), r, light=-.05)
    c.paint(c.B([(-24, 8), (-11, -9), (2, -14), (14, -9), (24, 6), (14, -2), (6, -6), (0, -5), (-8, -4), (-16, 2)]), "green", rr=4)
    m = c.P(smooth([(-12, 20), (-12, 8), (-5, 0), (5, 0), (12, 8), (12, 20)])); c.edge(m, tone(r, 5)); c.flat(m, tone("stone", 0))
    for x in (-4, 4): c.flat(c.E(x, 9, 2, 2.3), tone("ember", 5)); c.dot(x, 9, tone("bone", 0))
    c.flat(c.E(0, 13, 1.4, 1), tone(r, 3))


@motif("amber", "ember")
def _(c, r):
    m = c.B([(-2, -19), (9, -14), (15, -2), (13, 11), (2, 18), (-10, 15), (-15, 3), (-11, -11)]); c.paint(m, r, light=.1); c.flat(c.E(1, 3, 9, 10) & m, tone(r, 4), 130)
    d = tone("bone", 0)
    c.flat(c.L([(0, -4), (2, 9)], 2.6, 1.6), d); c.flat(c.E(-.5, -5.5, 2), d)
    for p in ([(0, 0), (-7, 1), (-9, 7)], [(1, 2), (-5, 6), (-6, 12)], [(1, 0), (7, -2), (10, 3)], [(2, 3), (7, 5), (8, 11)], [(-1, -7), (-4, -11)]): c.flat(c.L(p, 1., curve=False), d)
    c.flat(c.E(6, -4, 4.6, 1.8, -35), tone("bone", 5), 190); c.shine(-7, -9, 2.6)


@motif("footprints", "clay")
def _(c, r):
    for x, y, a, s in ((-15, 12, 40, .75), (0, 3, 52, .85), (14, -9, 40, .95)):
        with c.sub(x, y, s, rot=a + 0):
            m = c.E(0, 5, 3.6, 4.4)
            for q in (-34, 0, 34):
                with c.sub(0, 4, rot=q): m |= c.P([(-2.8, 0), (2.8, 0), (1.8, -8), (0, -13), (-1.8, -8)])
            c.paint(m, r, light=-.2)


# ------------------------------------------------------------ gear
@motif("bell", "gold")
def _(c, r):
    c.paint(c.E(0, 15, 4), "clay"); c.paint(c.ring(0, -17, 4.4, 4.4, 2.2), r)
    c.paint(c.P(smooth([(-17, 13), (-11, 5), (-10, -6), (-6, -13), (0, -15), (6, -13), (10, -6), (11, 5), (17, 13)])), r); c.paint(c.L([(-16, 13), (16, 13)], 4), r, light=.1); c.flat(c.L([(-10, 3), (10, 3)], 1.4), tone(r, 1))


@motif("helmet", "clay")
def _(c, r):
    # a copper saucepan, upside down, dented and polished: the finest helm in the kitchen
    with c.sub(-2, 1, 1.04, rot=9):
        c.paint(c.L([(-14, 6), (-22, 2), (-29, -2)], 6, 4.4, 4.4), "stone", light=.12); c.paint(c.ring(-32, -3.4, 4.6, 4, 2.4), "stone", light=.12)
        m = c.P([(-17, 11), (-16, -9)] + smooth([(-16, -9), (-13, -13.4), (0, -15), (13, -13.4), (16, -9)]) + [(17, 11), (0, 14)]); c.paint(m, r, rr=9, light=.04)
        c.flat(c.B([(-14, -11), (0, -15), (14, -11), (0, -8.4)]) & m, tone("clay", 4)); c.flat(c.B([(-9, -11.6), (0, -13.4), (9, -11.6), (0, -10.2)]) & m, tone("clay", 5))
        c.paint(c.L([(-19, 11), (0, 15), (19, 11)], 5.4), r, rr=2.4, light=.16); c.paint(c.B([(-18, 1), (-9, 2), (-9, 10), (-18, 9)]), "stone", rr=2, light=.06)
        if not c.small:
            for x, y in ((-15, 4), (-11.6, 7)): c.dot(x, y, tone("stone", 5))
            c.flat(c.L([(-5, -5), (-5, 7)], 2.2, curve=False) & m, tone("clay", 5)); c.flat(c.L([(-1.4, -5), (-1.4, 0)], 1.4, curve=False) & m, tone("clay", 5)); c.flat(c.arc(9, 1, 3, 20, 170, 1.4) & m, tone(r, 1)); c.flat(c.arc(9, 0, 3, 200, 340, 1) & m, tone(r, 5))


@motif("cards", "red")
def _(c, r):
    for a, k in ((-24, "blue"), (0, "green"), (24, r)):
        with c.sub(a * .32, abs(a) * .1, rot=a):
            c.paint(c.R(-8, -15, 8, 13), "bone", rr=2, light=.1); c.flat(c.R(-5.6, -12.6, 5.6, 10.6), tone(k, 2)); c.flat(c.P(star_pts(4, 6, 2, cy=-1)), tone(k, 4))


@motif("scroll", "bone")
def _(c, r):
    c.paint(c.R(-12, -14, 12, 14), r, rr=2)
    for y, w in ((-8, 8), (-4, 9), (0, 6), (4, 9)): c.flat(c.L([(-8, y), (-8 + w * 1.7, y)], 1.3), tone("fur", 2))
    for y in (-15, 15): c.paint(c.L([(-16, y), (16, y)], 6), r, light=.05); c.paint(c.E(-16.5, y, 2.4, 3.4), "clay"); c.paint(c.E(16.5, y, 2.4, 3.4), "clay")
    c.paint(c.E(7, 9, 3.4), "red")


@motif("crown", "gold")
def _(c, r):
    m = c.P([(-17, 12), (-20, -9), (-10, 0), (0, -17), (10, 0), (20, -9), (17, 12)]); c.paint(m, r, rr=8); c.paint(c.R(-17, 9, 17, 15), r, rr=3, light=.1)
    for x, y in ((-20, -10), (0, -18), (20, -10)): c.paint(c.E(x, y, 2.8), "red")
    c.paint(c.P([(0, 1), (4, 5), (0, 9), (-4, 5)]), "teal", light=.2); c.dot(-9, 12, tone("red", 4)); c.dot(9, 12, tone("red", 4))


@motif("potion", "pink")
def _(c, r):
    c.paint(c.R(-4.5, -16, 4.5, -4), "white", rr=3); c.paint(c.R(-4, -21, 4, -15), "fur", rr=2)
    m = c.B([(-6, -6), (6, -6), (14, 4), (13, 14), (0, 18), (-13, 14), (-14, 4)]); c.paint(m, "white")
    q = c.B([(-6, -6), (6, -6), (14, 4), (13, 14), (0, 18), (-13, 14), (-14, 4)]) & c.R(-20, 0, 20, 20); c.paint(q, r, out=False, light=.05); c.flat(c.L([(-12, 1), (12, 1)], 1.6) & m, tone(r, 5))
    c.shine(-8, 3, 2.2); [c.flat(c.E(x, y, z), tone(r, 5)) for x, y, z in ((3, 8, 1.6), (7, 5, 1), (-1, 12, 1))]


@motif("chain", "steel")
def _(c, r):
    for i, (x, y) in enumerate(((-15, 15), (-5, 5), (5, -5), (15, -15))):
        if i % 2 == 0:
            with c.sub(x, y, rot=45): c.paint(c.ring(0, 0, 5.4, 9, 3), r)
    for i, (x, y) in enumerate(((-5, 5), (15, -15))):
        with c.sub(x, y, rot=45): c.paint(c.R(-2, -8.5, 2, 8.5), r, light=.1)
    with c.sub(5, -5, rot=45): c.paint(c.ring(0, 0, 5.4, 9, 3) & c.R(-8, 0, 8, 12), r)


@motif("net", "bone")
def _(c, r):
    q = c.P(smooth([(-19, -13), (-15, 6), (0, 19), (15, 6), (19, -13)]) + smooth([(19, -13), (0, -8), (-19, -13)])); m = q & ~q
    for i in range(-5, 6): m |= c.L([(i * 7 - 20, -20), (i * 7 + 20, 20)], 1.5) | c.L([(i * 7 + 20, -20), (i * 7 - 20, 20)], 1.5)
    if not c.small:
        with c.sub(-1, 3, .5, rot=30): fishy(c, "steel", 1)
    c.flat(q, tone("steel", 0), 70); c.paint(m & q, r, light=.3); c.paint(c.L([(-20, -14), (0, -8), (20, -14)], 3.2), "brown"); [c.paint(c.E(x, y, 3), "red") for x, y in ((-20, -14), (0, -8.5), (20, -14))]


@motif("banner", "red")
def _(c, r):
    c.paint(c.L([(-12, -22), (-12, 23)], 3.2), "brown"); c.paint(c.E(-12, -22, 3), "gold")
    m = c.P(smooth([(-10, -18), (0, -20), (9, -16), (22, -18)]) + [(16, -8), (22, 3)] + smooth([(22, 3), (9, 5), (0, 1), (-10, 4)])); c.paint(m, r, rr=6)
    c.paint(c.E(0, -8, 5), "gold", out=False); c.flat(c.P([(-3, -10), (3, -10), (0, -3)]), tone(r, 1))


@motif("hands", "fur")
def _(c, r):
    c.paint(c.B([(30, -8), (12, -8), (-4, -9), (-13, -3), (-14, 5), (-4, 8), (10, 7), (30, 10)]), "steel")
    c.paint(c.B([(-30, -4), (-18, -5), (-8, -10), (2, -9), (7, -3), (2, 0), (-4, -1), (-10, 9), (-30, 10)]), r)
    for i in range(3): c.paint(c.L([(-5 + i * 5, -9 + i * .5), (1 + i * 5.6, 1 + i * .3)], 5, 4.4), r, light=.08); c.paint(c.E(1.6 + i * 5.6, 2.4, 1.6), "ivory")
    c.flat(c.L([(14, -4), (24, -3)], 1.2), tone("steel", 2)); c.flat(c.L([(14, 3), (24, 4)], 1.2), tone("steel", 2))
    if not c.small: [c.flat(c.L([(x, -14), (x * 1.4, -20)], 1.8, 1), tone("ember", 4)) for x in (-8, 0.01, 8)]


@motif("whistle", "ember")
def _(c, r):
    c.paint(c.P([(-4, -12), (22, -12), (22, -2), (4, -2)]), r, rr=4); c.paint(c.E(-6, 1, 13.5), r); c.flat(c.E(-6, 1, 6), tone(r, 1)); c.paint(c.E(-5, 3, 3.4), "bone", out=False); c.flat(c.P([(3, -12), (9, -12), (6, -7)]), tone(r, 0))
    c.paint(c.ring(-20, -4, 4, 4, 2), "steel")
    if not c.small: [c.flat(c.L([(a, b), (a + dx, b + dy)], 1.8, 1), tone("bone", 5)) for a, b, dx, dy in ((5, -17, -1, -6), (10, -17, 3, -5), (14, -15.5, 6, -4))]


@motif("drum", "red")
def _(c, r):
    m = c.P(smooth([(-17, -6), (-16, 10), (-9, 16), (0, 18), (9, 16), (16, 10), (17, -6)])); c.paint(m, r)
    q = zig(5, 6, -17, 17, 8); c.flat(c.L(q, 1.6, curve=False) & m, tone("bone", 4)); c.paint(c.E(0, -6, 18, 7), "gold", rr=2); c.paint(c.E(0, -6.6, 15, 5), "bone", rr=2, out=False)
    for sx in (-1, 1): c.paint(c.L([(sx * 5, -8), (sx * 20, -20)], 2.4), "brown"); c.paint(c.E(sx * 5, -8, 3.2), "bone")


@motif("mirror", "gold")
def _(c, r):
    c.paint(c.L([(0, 8), (0, 21)], 5, 4), r); c.paint(c.E(0, -5, 14.5, 16), r, rr=3); m = c.E(0, -5, 11, 12.4); c.flat(m, tone("blue", 3)); c.flat(m & c.P([(-14, 2), (6, -22), (14, -20), (-8, 10)]), tone("blue", 4)); c.flat(m & c.P([(-14, -6), (0, -22), (3, -20), (-12, 0)]), tone("blue", 5)); c.edge(m, tone(r, 1)); c.paint(c.E(0, -21, 3), "red")


@motif("hourglass", "gold")
def _(c, r):
    g = c.P([(-11, -15), (11, -15), (9, -7), (2, 0), (9, 7), (11, 15), (-11, 15), (-9, 7), (-2, 0), (-9, -7)]); c.paint(g, "white", rr=4)
    c.flat(c.P([(-7, -7), (7, -7), (1, 0), (-1, 0)]) , tone("ember", 4)); c.flat(c.P([(-9, 14), (9, 14), (0, 5)]), tone("ember", 4)); c.flat(c.L([(0, 0), (0, 8)], 1.2), tone("ember", 3))
    for y in (-17, 17): c.paint(c.L([(-14, y), (14, y)], 5), r)
    for x in (-13, 13): c.paint(c.L([(x, -14), (x, 14)], 2.2), r)


@motif("sword", "steel")
def _(c, r):
    with c.sub(0, 0, 1.05, rot=42):
        m = c.P([(-3.6, 8), (-3.6, -18), (0, -25), (3.6, -18), (3.6, 8)]); c.edge(m, tone(r, 0)); c.flat(m, tone(r, 5)); c.flat(c.P([(0, 8), (0, -25), (3.6, -18), (3.6, 8)]), tone(r, 3)); c.flat(c.L([(0, 6), (0, -16)], 1), tone(r, 2))
        c.paint(c.L([(-9, 9), (0, 7.4), (9, 9)], 4), "gold"); c.paint(c.R(-2, 11, 2, 19), "brown"); c.paint(c.E(0, 21, 3.2), "gold")


@motif("lantern", "ember")
def _(c, r):
    c.paint(c.arc(0, -13, 7, 180, 360, 2), "steel"); m = c.P(smooth([(-9, -9), (-12, 0), (-9, 12)]) + smooth([(9, 12), (12, 0), (9, -9)])); c.edge(m, tone("steel", 0)); c.flat(m, tone(r, 3)); c.flat(c.E(0, 2, 8.4, 9) & m, tone(r, 4)); c.flat(c.E(0, 4, 4.6, 6), tone(r, 5)); c.flat(c.E(0, 5.5, 2, 3.4), tone("bone", 5))
    for x in (-6.5, 6.5): c.flat(c.L([(x * .85, -9), (x, 1), (x * .85, 12)], 1.3), tone("steel", 1))
    c.paint(c.P([(-10, -8), (-5, -15), (5, -15), (10, -8)]), "steel"); c.paint(c.L([(-9, 14), (9, 14)], 5), "steel")


# ------------------------------------------------------------ Kite: sky and shiny things
def kite_head(c, r="plum", goggles=True, crest=1.):
    """Kite in profile, facing right: oversized crest, brass beak, goggles pushed up. Origin behind the eye."""
    k = crest
    m = c.P(smooth([(7, -5), (-3, -13 * k), (-14, -20 * k), (-27, -23 * k)]) + smooth([(-27, -23 * k), (-24, -12), (-15, -2), (-4, 6)])); c.paint(m, "pink", light=.04)
    if not c.small:
        for a, b, d in (((3, -5), (-9, -13), (-23, -20)), ((0, 0), (-10, -7), (-22, -15))): c.flat(c.L([a, b, d], 2, 1.2) & m, tone(r, 2))
        c.flat(c.L([(-26, -21), (-22, -11), (-14, -2), (-6, 4)], 1.5) & m, tone("gold", 3))
    else: c.flat(c.L([(1, -3), (-10, -10), (-23, -18)], 3) & m, tone(r, 2))
    c.paint(c.P(smooth([(6, 6), (16, 8), (27, 9)]) + smooth([(27, 9), (17, 12.5), (5, 11)])), "gold", light=-.2)
    c.paint(c.B([(-6, 2), (-4, -6), (3, -9), (10, -6), (12, 1), (9, 9), (1, 12), (-5, 9)]), r)
    c.paint(c.P(smooth([(9, -6), (18, -3), (32, 6.5)]) + smooth([(32, 6.5), (20, 6.5), (9, 6.5)])), "gold", light=.1); c.flat(c.L([(14, 0), (17, 1)], 1.2), tone("gold", 1))
    c.flat(c.E(4.5, .5, 3.4, 3.2), tone("bone", 5)); c.flat(c.E(5.6, 1, 1.7, 2.4), tone("plum", 0)); c.flat(c.P([(0, -4), (9, -4), (9, -.6), (0, .4)]), tone(r, 2)); c.flat(c.L([(.6, .2), (8.4, -.7)], 1.2), tone(r, 0))
    if goggles:
        c.flat(c.L([(-5, -5), (2, -9)], 2.6), tone("fur", 1)); c.paint(c.E(6, -9, 5.2), "gold", rr=2); c.flat(c.E(6, -9, 3), tone("teal", 3)); c.flat(c.E(5, -10, 1.5), tone("teal", 5))


def membrane(c, r="plum", web="pink"):
    """Leathery wing: shoulder at the origin, tip up and to the right, three ribs."""
    sh, el, tip = (0, 0), (9, -13), (34, -17); tr = [(24, -5), (15, 2), (5, 9)]
    m = c.P(smooth([sh, el, (20, -17), tip]) + smooth([tip, (27, -11), tr[0]]) + smooth([tr[0], (18, -4), tr[1]]) + smooth([tr[1], (9, 1), tr[2]])); c.paint(m, web, light=.06, rr=5)
    for t in tr[:2]: c.flat(c.L([el, ((el[0] + t[0]) / 2 + 1, (el[1] + t[1]) / 2 - 1.5), t], 1.7, 1) & m, tone(r, 2))
    c.paint(c.L([sh, (4, -8), el], 5.6, 4, 4), r); c.paint(c.L([el, (20, -17.5), tip], 4, 3, 1), r); c.paint(c.P([(7, -14), (11, -15), (8, -21)]), "ivory")


@motif("ptero", "plum")
def _(c, r):
    c.paint(c.L([(-2, 12), (-8, 20), (-15, 23)], 4, 2.6, 1), r, light=-.1)
    for sx in (0, 1):
        with c.sub(-3 if sx else 3, 2, .96, flip=bool(sx), rot=8): membrane(c, r)
    for x in (-3.4, 3.4): c.paint(c.L([(x, 13), (x * 1.6, 19)], 2.6, 1.6), "gold")
    c.paint(c.B([(-6, 0), (0, -4), (6, 0), (5, 9), (0, 16), (-5, 9)]), r); c.flat(c.B([(-2.4, 3), (2.6, 3), (2, 10), (0, 13), (-2, 9)]), tone("bone", 4))
    c.paint(c.L([(3, 2), (-6, 4), (-13, 2), (-19, 6)], 4, 3.4, 2), "ivory", light=.05)
    c.paint(c.L([(-5, 0), (0, 3), (6, 0)], 4.4), "ivory", light=.1)
    with c.sub(1, -8, .66): kite_head(c, r)


@motif("crest", "plum")
def _(c, r):
    c.paint(c.B([(-9, 26), (-6, 12), (-3, 5), (6, 8), (7, 26)]), r, light=-.1)
    with c.sub(0, 0, 1): kite_head(c, r)
    c.paint(c.L([(-9, 17), (0, 20), (9, 15)], 7), "ivory"); c.paint(c.L([(-8, 17), (-16, 15), (-23, 19)], 5, 4.4, 2.4), "ivory", light=-.05)


@motif("beak", "gold")
def _(c, r):
    c.paint(c.B([(-34, -16), (-20, -14), (-10, -7), (-10, 8), (-20, 16), (-34, 18)]), "plum", light=-.04)
    c.flat(c.P([(-11, 0), (18, 6), (-10, 8)]), tone("red", 1)); c.paint(c.B([(-10, 4), (0, 6), (8, 8), (0, 9), (-10, 8)]), "pink", out=False)
    c.paint(c.P(smooth([(-13, 5), (2, 10), (20, 11)]) + smooth([(20, 11), (4, 17), (-14, 15)])), r, light=-.15)
    c.paint(c.P(smooth([(-16, -13), (0, -12), (15, -5), (30, 6)]) + smooth([(30, 6), (12, 3), (-13, 4)])), r, light=.06)
    c.flat(c.L([(-2, -6), (4, -4.4)], 1.8, 1.4), tone(r, 0)); c.flat(c.L([(-12, 1.4), (4, .6), (18, 1)], 1.2), tone(r, 2))
    c.flat(c.E(-19, -5, 4, 4), tone("bone", 5)); c.flat(c.E(-17.6, -4.4, 2, 2.8), tone("plum", 0)); c.flat(c.P([(-25, -11), (-13, -9), (-14, -6), (-24, -5)]), tone("plum", 2)); c.flat(c.L([(-24, -5), (-14, -6)], 1.3), tone("plum", 0))
    if not c.small: [c.flat(c.L([a, b], 2, 1), tone("ember", 5)) for a, b in (((31, -2), (35, -6)), ((33, 6), (38, 6)), ((31, 12), (35, 16)))]


@motif("goggles", "gold")
def _(c, r):
    c.paint(c.L([(-30, -6), (-20, -3), (-10, -2)], 7), "fur"); c.paint(c.L([(30, -6), (20, -3), (10, -2)], 7), "fur", light=-.1); c.paint(c.L([(-5, -2), (5, -2)], 5), r)
    for sx in (-1, 1):
        c.paint(c.E(sx * 12, 1, 12), r, rr=3); m = c.E(sx * 12, 1, 8); c.edge(m, tone(r, 0)); c.flat(m, tone("teal", 2)); c.flat(m & c.E(sx * 12 - 1.4, -.6, 7), tone("teal", 3)); c.flat(m & c.P([(sx * 12 - 9, 3), (sx * 12 + 1, -9), (sx * 12 + 6, -9), (sx * 12 - 6, 6)]), tone("teal", 4)); c.flat(m & c.E(sx * 12 - 3.4, -3, 2), tone("teal", 5))
        if not c.small: [c.dot(sx * 12 + 9.8 * math.cos(a), 1 + 9.8 * math.sin(a), tone(r, 1)) for a in (.8, 2.4, 3.9, 5.5)]


@motif("spoon", "white")
def _(c, r):
    with c.sub(0, 0, rot=38):
        c.paint(c.P(smooth([(-1.7, -5), (-1.5, 8), (-3, 19), (0, 24)]) + smooth([(0, 24), (3, 19), (1.5, 8), (1.7, -5)])), r, light=.05)
        c.paint(c.B([(0, -25), (7, -19), (7.6, -11), (2.4, -3), (-2.4, -3), (-7.6, -11), (-7, -19)]), r, rr=3); m = c.B([(0, -21.5), (4.6, -17), (5, -11.6), (0, -6.6), (-5, -11.6), (-4.6, -17)]); c.flat(m, tone(r, 2)); c.flat(m & c.E(1.4, -11.4, 4.4, 5), tone(r, 3)); c.flat(c.E(2, -10, 1.7), tone(r, 5))
        if not c.small: c.flat(c.P(star_pts(4, 2.6, 1, cy=18.6)), tone("gold", 3))


@motif("button", "gold")
def _(c, r):
    c.paint(c.E(0, 0, 18), r, rr=4); m = c.E(0, 0, 12.4); c.edge(m, tone(r, 1)); c.flat(m, tone(r, 3)); c.flat(m & c.E(1.6, 2, 11.4), tone(r, 4)); c.flat(m & c.E(4, 5, 8), tone(r, 3))
    for x in (-4.2, 4.2):
        for y in (-4.2, 4.2): c.flat(c.E(x, y, 2.5), tone(r, 0))
    c.flat(c.L([(-4.2, -4.2), (4.2, 4.2)], 1.8), tone("red", 3)); c.flat(c.L([(4.2, -4.2), (-4.2, 4.2)], 1.8), tone("red", 4)); c.shine(-10, -10, 2.4)
    if not c.small: c.flat(c.L([(4, 4), (13, 13), (12, 22), (21, 19)], 1.5), tone("red", 3))


@motif("compass", "gold")
def _(c, r):
    c.paint(c.ring(0, -19, 4.6, 4.6, 2.2), r); c.paint(c.R(-3, -18, 3, -13), r, rr=2); c.paint(c.E(0, 2, 17), r, rr=3); m = c.E(0, 2, 12.6); c.edge(m, tone(r, 0)); c.flat(m, tone("bone", 4)); c.flat(m & ~c.E(1.4, 3.6, 12), tone("bone", 2))
    if not c.small:
        for a in range(8): c.flat(c.L([(10 * math.cos(a * .7854), 2 + 10 * math.sin(a * .7854)), (12 * math.cos(a * .7854), 2 + 12 * math.sin(a * .7854))], 1.3), tone("fur", 2 if a % 2 else 1))
    with c.sub(0, 2, rot=34): c.flat(c.P([(-3, 0), (0, -11.5), (3, 0)]), tone("red", 3)); c.flat(c.P([(-3, 0), (0, -11.5), (0, 0)]), tone("red", 4)); c.flat(c.P([(-3, 0), (0, 11.5), (3, 0)]), tone("steel", 2)); c.flat(c.P([(-3, 0), (0, 11.5), (0, 0)]), tone("steel", 3))
    c.flat(c.E(0, 2, 1.8), tone("gold", 1))


@motif("cloud", "white")
def _(c, r):
    if not c.small: cloud(c, [(15, -11, 5), (21, -9, 6), (27, -7, 4)], r, light=-.22)
    m = c.R(-24, 4, 24, 12) | c.R(-18, -4, 18, 8) | c.E(-23, 6, 6) | c.E(23, 5, 7); q = ((12, -2, 9.5), (-15, 0, 9), (-3, -7, 11.5))
    for x, y, k in q: m |= c.E(x, y, k)
    c.edge(m, tone(r, 0)); c.flat(m, tone(r, 4))
    for x, y, k in q + ((-22, 5, 6), (23, 4, 6.6), (3, 6, 8), (-9, 7, 6)):  # puffs: soft shade below, light on top
        e = c.E(x, y, k) & m; c.flat(e & ~c.E(x - k * .16, y - k * .2, k * .95), tone(r, 3)); c.flat(e & c.E(x - k * .24, y - k * .3, k * .62), tone(r, 5))
    c.flat(m & c.R(-32, 8.6, 32, 13), tone(r, 3)); c.flat(m & c.R(-32, 11, 32, 13), tone(r, 2))


@motif("kite", "red")
def _(c, r):
    with c.sub(2, 0, 1.18):
        c.flat(c.L([(1, 9), (-4, 16), (-14, 15), (-22, 24)], 1.2), tone("bone", 5))
        for x, y, a, k in ((-4.6, 15.5, 20, "blue"), (-12.5, 14.6, -10, "gold"), (-19, 20.4, -50, "teal")):
            with c.sub(x, y, rot=a): c.paint(c.P([(0, 0), (-5, -3), (-5, 3)]) | c.P([(0, 0), (5, -3), (5, 3)]), k, light=.1)
        t, a, b, l, m = (11, -22), (20, -5), (1, 10), (-9, -11), (6, -8); q = c.P([t, a, b, l]); c.edge(q, tone(r, 0))
        for p, k in (((t, m, l), (r, 4)), ((t, a, m), ("gold", 4)), ((l, m, b), ("gold", 3)), ((m, a, b), (r, 2))): c.flat(c.P(p), tone(*k))
        c.flat(c.L([t, b], 1.5), tone("fur", 1)); c.flat(c.L([l, a], 1.5), tone("fur", 1)); c.flat(c.L([(9, -20), (-6, -11)], 1), tone(r, 5))


@motif("whirlwind", "white")
def _(c, r):
    for i, (y, w, x) in enumerate(((18, 3.4, -9), (13, 7, -5), (7, 11, 1), (0, 14, 3), (-8, 19, 0), (-16, 24, 3))):
        c.paint(c.E(x, y, w, w * .24 + 2), r, rr=3, light=-.12 + .03 * i); c.flat(c.E(x + 1, y - .8, w * .74, w * .13 + .8), tone(r, 1 if i > 3 else 2)); c.flat(c.arc(x, y, w * .86, 60, 160, 1.4, ry=w * .2 + 1.4), tone(r, 5))
    if not c.small:
        for x, y, a, k in ((-22, -4, 20, "green"), (22, 4, -30, "ember"), (14, 14, 40, "plum"), (-15, 12, -20, "gold")):
            with c.sub(x, y, rot=a): c.paint(c.P([(-3.6, 0), (0, -2), (3.6, 0), (0, 2)]), k)


@motif("nest", "gold")
def _(c, r):
    if not c.small:
        with c.sub(11, -7, .5, rot=16): M["spoon"](c, "white")
        with c.sub(-13, -5, .5, rot=-14): M["compass"](c, "gold")
    for x, y, k, a in ((-4, -4, "bone", -10), (6, -3, "teal", 12)):
        with c.sub(x, y, rot=a): c.paint(c.E(0, 0, 6, 8), k, light=.05)
    if not c.small:
        with c.sub(0, 0, .36): M["button"](c, "red")
    m = c.B([(-25, 4), (-14, 1), (0, 4), (14, 1), (25, 4), (20, 15), (8, 20), (-8, 20), (-20, 15)]); c.paint(m, r, light=-.12); rg = random.Random(3)
    for i in range(9 if c.small else 26):
        x, y = rg.uniform(-22, 22), rg.uniform(3, 18); a = rg.uniform(-.5, .5) + x * .02; L = rg.uniform(5, 11); c.flat(c.L([(x - L * math.cos(a), y - L * math.sin(a)), (x + L * math.cos(a), y + L * math.sin(a))], 1.4, 1) & m, tone(r, rg.choice((1, 2, 4, 5))))
    if not c.small: [c.flat(c.L([a, b], 1.5, 1), tone(r, k)) for a, b, k in (((-22, 6), (-30, 1), 3), ((22, 6), (30, 2), 2), ((-16, 16), (-26, 18), 2), ((16, 16), (27, 17), 3))]


@motif("map", "bone")
def _(c, r):
    X, Y = (-21, -7, 7, 21), (-11, -15, -11, -15)
    m = c.P([(x, y) for x, y in zip(X, Y)] + [(x, y + 27) for x, y in zip(X[::-1], Y[::-1])]); c.edge(m, tone(r, 0))
    for i in range(3): c.flat(c.P([(X[i], Y[i]), (X[i + 1], Y[i + 1]), (X[i + 1], Y[i + 1] + 27), (X[i], Y[i] + 27)]), tone(r, 4 if i % 2 == 0 else 3))
    c.flat(m & c.B([(-24, 6), (-14, 2), (-9, 8), (-10, 18), (-24, 18)]), tone("teal", 4)); c.flat(m & c.B([(9, -16), (22, -18), (22, -4), (14, -2)]), tone("green", 4)); c.flat(m & c.L([(-21, -10), (-7, -14), (7, -10), (21, -14)], 1.3, curve=False), tone(r, 5))
    for x, y in ((-15, -5), (-11, -2), (-6, -1), (-1, 1), (3, 5), (8, 6)): c.flat(c.E(x, y, 1.3), tone("red", 2))
    c.flat(c.L([(11, 2), (17, 8)], 2.2), tone("red", 3)); c.flat(c.L([(17, 2), (11, 8)], 2.2), tone("red", 3))
    if not c.small: c.flat(c.P([(-4, -9), (0, -12), (4, -8)]), tone("fur", 2)); c.flat(c.P([(-18, 9), (-14, 9), (-16, 5)]), tone("bone", 5))


exec(compile((__import__("pathlib").Path(__file__).with_name("motifs_hilda.py")).read_text(), "motifs_hilda.py", "exec"))


if __name__ == "__main__":
    ims, ic = [], []
    for k in M:
        c = Cv(66, 40, s=.86); draw(c, k); ims.append(c.img())
        c = Cv(16, 16, s=.36); draw(c, k); ic.append(c.img())
    import pathlib
    O = pathlib.Path("/tmp/claude-0/s/374069056450/scratchpad/art2")
    n = len(ims) // 2
    sheet(ims[:n], 7, 3, labels=list(M)[:n]).save(O / "motifs1.png"); sheet(ims[n:], 7, 3, labels=list(M)[n:]).save(O / "motifs2.png"); sheet(ic, 13, 5, labels=list(M)).save(O / "motifs_s.png")
    want = "claw, bite, tail, stomp, roar, skull, horn, egg, cracked_egg, hatchling, feather, wing, leaf, fern, bone, heart, shield, scale, spike, flipper, fish, herring, wave, whirlpool, bubble, ice_shard, snowflake, iceberg, anchor, bell, trident, helmet, shell, pearl, moon, sun, sunbeam, star, meteor, hyrax, hyrax_group, tusk, tooth, burrow, rock, boulder, eye, paw, drop, venom_drop, skull_drop, flame, lava, ash, smoke, bolt, spiral, arrow_up, arrow_down, cards, scroll, crown, potion, berry, meal, bed, chain, net, banner, hands, footprints, amber, mushroom, whistle, drum, mirror, hourglass, sword, lantern, ptero, beak, crest, goggles, spoon, button, compass, cloud, kite, whirlwind, nest, map".split(", ")
    print(len(M), set(want) - set(M))
