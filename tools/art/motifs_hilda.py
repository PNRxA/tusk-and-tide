# Second part of motifs.py (exec'd there): Hilda, her knitting, and the things the stories need.
import vec
P_ = vec.palette.RAMPS
vec.RAMPS.setdefault("russet", (P_["fur"][0], P_["fur"][1], P_["gold"][1], P_["gold"][2], P_["clay"][3], P_["clay"][4]))
vec.RAMPS.setdefault("walnut", (P_["fur"][0], P_["fur"][1], P_["gold"][1], P_["fur"][2], P_["fur"][3], P_["fur"][4]))


def shag(pts, down=5, w=5, seed=1):
    """Outline points for a woolly hem: locks hang from the polyline pts."""
    rg = random.Random(seed); q = smooth(pts, n=6) if len(pts) > 2 else pts; out = []; acc = 0.; k = 0
    for (x0, y0), (x1, y1) in zip(q, q[1:]):
        acc += math.hypot(x1 - x0, y1 - y0)
        if acc >= w / 2: acc = 0; k += 1; d = down * rg.uniform(.6, 1.15) if k % 2 else -down * .25; out.append((x1, y1 + d))
    return [q[0]] + out + [q[-1]]


def locks(c, spec, col, w=1.5):
    for x, y, dx, L in spec: c.flat(c.L([(x, y), (x + dx * .4, y + L * .55), (x + dx, y + L)], w, w * .6), col)


def rib(c, m, x0, x1, y0, y1, col, step=3., w=1.1, slant=0.):
    """Knitting seen from a distance: ribs across a mask."""
    x = x0
    while x < x1: c.flat(c.L([(x, y0), (x + slant, y1)], w) & m, col); x += step


def knit(c, m, x0, y0, x1, y1, r, s=4.2, a=5, b=2):
    """Stockinette: rows of little Vs."""
    y = y0; k = 0
    while y < y1:
        x = x0 + (s / 2 if 0 else 0)
        while x < x1:
            c.flat(c.L([(x, y), (x + s * .5, y + s * .55)], 1.2) & m, tone(r, a)); c.flat(c.L([(x + s * .5, y + s * .55), (x + s, y)], 1.2) & m, tone(r, b)); x += s
        y += s * .85; k += 1


def hilda_hat(c, r="teal", y=0.):
    """Knitted hat, brim at the origin."""
    c.paint(c.E(1, -15 + y, 4.2), "ivory", light=.05)
    m = c.B([(-9.5, -1), (-8.5, -8), (-3, -13), (5, -13), (9.5, -7.5), (10, -1)]); c.paint(m, r)
    if not c.small:
        for x, dx in ((-5.5, 2.4), (-1.6, 1), (2.4, 0), (6.2, -1.4)): c.flat(c.L([(x, -4), (x + dx, -12)], 1.2) & m, tone(r, 2))
        c.flat(c.L([(-9, -6.6), (0, -8.4), (10, -6)], 1.8) & m, tone("bone", 5))
    b = c.L([(-10, 0), (0, -1.6), (10.5, .4)], 5); c.paint(b, r, light=.1, rr=2.4)
    if not c.small: rib(c, b, -10, 12, -4, 4, tone(r, 2), 3)


def hilda_bell(c, x, y, s=1., r="red"):
    with c.sub(x, y, s):
        for sx in (-1, 1): c.paint(c.P([(0, -7), (sx * 7, -11), (sx * 6.5, -4)]), r, rr=2, light=.1)
        c.paint(c.E(0, 6, 1.7), "clay"); c.paint(c.P(smooth([(-6.4, 4.4), (-4, 0), (-3.4, -5), (0, -7)]) + smooth([(0, -7), (3.4, -5), (4, 0), (6.4, 4.4)])), "gold", light=.06); c.paint(c.L([(-6, 4.4), (6, 4.4)], 2.2), "gold", rr=1, light=.12); c.paint(c.E(0, -7.4, 1.8), r, light=.15)


def hilda_head(c, r="russet", hat=True, bell=True, sad=False, trunk=((13, 2), (17, 9), (14.5, 16), (18, 21), (24, 19))):
    """Hilda from the shoulders up, facing right. About -26..28 across."""
    if bell is not None:
        m = c.P(smooth([(-32, 26), (-30, 2), (-20, -8), (-4, -6)]) + [(8, 8), (8, 26)]); c.paint(m, "teal", light=-.02)  # the jumper
        if not c.small:
            for x in (-28, -21, -14, -7): c.flat(c.P([(x, 7), (x + 2.6, 10), (x, 13), (x - 2.6, 10)]) & m, tone("bone", 4))
            for y in (4, 16): c.flat(c.L([(-33, y + 1), (-16, y), (8, y)], 1.1) & m, tone("bone", 4))
            c.flat(c.L([(-24, -1), (-14, -5)], 1.4) & m, tone("teal", 5))
    tusk = lambda k: c.paint(c.P(smooth([(8, 6), (11, 14), (19, 18), (27, 13), (29.4, 4)]) + smooth([(29.4, 4), (24.4, 10), (19, 12.4), (15, 9), (13, 4)])), "ivory", light=k)
    with c.sub(4.4, -1.4, .92): tusk(-.12)
    c.paint(c.B([(-15, 6), (-16, -7), (-8, -16), (4, -18.5), (14, -13), (18, -4), (17, 5), (9, 12), (-6, 13)]), r)
    if not c.small: c.paint(c.P(shag([(-15, 4), (-8, 12), (4, 12)], 4, 5) + [(4, 4), (-10, -2)]), r, out=False, light=.02)
    c.paint(c.L(list(trunk), 11, 8.6, 7, 5.4, 4), r, light=.04)
    if not c.small:
        q = smooth(list(trunk), n=8)
        for i in range(9, len(q) - 5, 5): (x, y), (x2, y2) = q[i], q[i + 1]; a = math.atan2(y2 - y, x2 - x); w = 3.4 * (1 - i / len(q)) + 1.2; c.flat(c.L([(x - math.sin(a) * -w, y + math.cos(a) * -w), (x, y)], 1.1), tone(r, 2))
    tusk(.08)
    c.paint(c.B([(-19, -6), (-15, -12), (-8, -10), (-6, -1), (-9, 7), (-15, 9), (-19, 3)]), r, light=.14); c.flat(c.B([(-15.4, 1), (-12.6, -4), (-9.6, -2), (-9.4, 3), (-11.6, 6), (-14.6, 5.6)]), tone(r, 2))
    # shy eye under a woolly fringe
    if c.small: c.flat(c.E(7, -3, 2.4, 2.6), tone("bone", 0))
    else:
        c.flat(c.E(6.6, -2, 4.6, 4.2), tone(r, 4)); c.flat(c.E(7.2, -2.4, 3.1, 3.5), tone("bone", 5)); c.flat(c.E(8, -2, 2.1, 2.9), tone("bone", 0)); c.dot(7.2, -3.6, tone("bone", 5))
        c.flat(c.L([(3.4, -4.6), (6.6, -6.4), (10.6, -4.8)], 1.4), tone(r, 0)); c.flat(c.E(2.4, 3.6, 2.8, 1.7), tone("pink", 4))
    if sad: c.flat(c.E(9.6, 1.4, 1.2, 1.8), tone("blue", 4))
    if hat:
        with c.sub(-1, -13.4, .98, rot=-7): hilda_hat(c)
    if not c.small: locks(c, ((-1, -12, 1, 4), (5, -12.4, 2, 4)), tone(r, 5), 1.8); locks(c, ((2, -12, 1.6, 5), (9.4, -12, 2.4, 4)), tone(r, 4), 1.8)
    if bell: hilda_bell(c, -6, 17, .82)


@motif("mammoth", "russet")
def _(c, r):
    with c.sub(-1, 5, .8): hilda_head(c, r)


@motif("tusk_big", "ivory")
def _(c, r):
    c.paint(c.B([(-30, -18), (-18, -20), (-9, -12), (-10, 0), (-20, 5), (-31, 3)]), "russet", light=-.02)
    if not c.small: locks(c, ((-27, -14, 2, 10), (-21, -15, 2, 11), (-15, -13, 2, 9)), tone("russet", 4)); locks(c, ((-24, -12, 1, 12), (-18, -12, 1, 10)), tone("russet", 1))
    out = smooth([(-19, 0), (-13, 13), (2, 20), (17, 14), (25, -2), (24, -17)]); inn = smooth([(24, -17), (19, -4), (11, 6), (2, 9), (-5, 4), (-9, -6)]); m = c.P(out + inn); c.paint(m, r)
    c.flat(c.L([(-9, 9), (2, 14), (14, 9), (21, -3)], 1.4, .8) & m, tone("bone", 2)); c.paint(c.P([(-21, -3), (-8, -10), (-5, -4), (-18, 4)]), "gold", rr=2)
    if not c.small: c.dot(-14, -2, tone("gold", 5)); c.flat(c.L([(1, 11), (3, 14), (2, 17)], 1.1, curve=False) & m, tone("bone", 1))


@motif("knitting", "teal")
def _(c, r):
    for a, dx in ((-38, -2), (38, 2)):  # needles first, their knobs up top
        with c.sub(dx, -2, rot=a): c.paint(c.R(-1.3, -24, 1.3, 16), "fur", rr=1.2, light=.12); c.paint(c.E(0, -24, 3), "red", light=.1)
    m = c.P([(-14, -6), (14, -6), (13, 14)] + ([(9, 11), (5, 16), (1, 12), (-4, 17), (-8, 13)] if not c.small else []) + [(-13, 16)]); c.paint(m, r, rr=3, light=-.02)
    if not c.small: knit(c, m, -14, -4, 14, 16, r, 4.6); c.flat(c.R(-15, 1, 15, 4.4) & m, tone("bone", 5)); knit(c, m & c.R(-15, 1, 15, 4.6), -14, 1, 14, 4, "bone", 4.6, 5, 3)
    else: c.flat(c.R(-15, 0, 15, 5) & m, tone("bone", 5))
    c.paint(c.L([(-14, -6.5), (0, -8), (14, -6.5)], 4), r, light=.12)
    if not c.small: c.flat(c.L([(-13, 15), (-18, 20), (-10, 22), (0, 20), (10, 22), (22, 19)], 1.6), tone(r, 4))


@motif("wool", "teal")
def _(c, r):
    if not c.small:
        for x, y, q, k in ((-17, 9, 8, "russet"), (17, 10, 7, "red")):
            c.paint(c.E(x, y, q), k)
            for a in (-3.2, 0, 3.2): c.flat(c.L([(x - q * .8, y + a * .6 - 1), (x, y + a - 2), (x + q * .8, y + a * .5 + 1)], 1.1) & c.E(x, y, q), tone(k, 2 if a else 4))
        for a in (-30, 24):
            with c.sub(0, 0, rot=a): c.paint(c.R(-1.1, -25, 1.1, 6), "fur", rr=1, light=.12); c.paint(c.E(0, -25, 2.6), "gold")
    m = c.E(0, 2, 15.5); c.paint(m, r)
    for k in (-9, -4.4, 0, 4.4, 9): c.flat(c.L([(-15 + abs(k) * .5, 7 + k * .7), (-2 + k * .5, -2 + k), (13 - abs(k) * .3, -7 + k * .9)], 1.4) & m, tone(r, 2 if k < 0 else 1))
    for k in (-6, -1.4, 3.4): c.flat(c.L([(-7 + k, -14), (-3 + k * 1.1, -4), (-9 + k * 1.2, 6)], 1.4) & m & ~c.E(8, 8, 11), tone(r, 5))
    c.flat(c.L([(8, 15), (16, 20), (25, 17), (31, 21)], 1.8), tone(r, 4)); c.edge(c.L([(16, 20), (25, 17), (31, 21)], 1.8), tone(r, 0)) if 0 else None


def snow_lumps(c, m, spec, r="white"):
    for x, y, q in spec: c.flat(c.E(x, y, q, q * .7) & m, tone(r, 5)); c.flat(c.arc(x, y, q, 20, 130, 1.2) & m, tone(r, 3))


@motif("snowball", "white")
def _(c, r):
    if not c.small:
        for a, L, w in ((205, 30, 3), (218, 34, 2.2), (192, 33, 2.2)):
            t = math.radians(a); c.flat(c.L([(14 * math.cos(t), 14 * math.sin(t)), (L * math.cos(t), L * math.sin(t))], w, .8), tone("blue", 5))
        for x, y, q in ((-20, 6, 2.6), (-14, 15, 2), (-24, -9, 1.8), (17, -14, 1.6)): c.paint(c.E(x, y, q), r, light=.1)
    m = c.B([(-15, 1), (-12, -11), (-1, -16), (11, -12), (16, 0), (12, 11), (1, 16), (-11, 12)]); c.paint(m, r, light=-.02)
    snow_lumps(c, m, ((-5, -6, 3.4), (5, 3, 3), (-6, 7, 2.6), (8, -7, 2.2)))


@motif("avalanche", "white")
def _(c, r):
    if not c.small:
        q = c.P([(-34, -24), (-6, -24), (34, 12), (34, 26), (-34, 26)]); c.flat(q, tone("blue", 2)); c.flat(c.P([(-34, -24), (-6, -24), (34, 12), (34, 17), (-10, -16), (-34, -13)]), tone("blue", 4))
    cl = lambda pts, l: cloud(c, pts, r, light=l)
    if not c.small: cl([(-25, -15, 6), (-15, -14, 7), (-5, -9, 6.6), (-20, -6, 8)], -.16)
    cl([(-18, 0, 9), (-6, -3, 9), (4, 1, 8), (-14, 10, 9), (0, 10, 10)], -.06); cl([(8, 8, 8), (16, 12, 7), (-22, 16, 7), (-9, 17, 8), (6, 18, 8), (20, 19, 7)], .06)
    for x, y, a, s in ((-3, 4, 20, 1.), (13, 3, -12, .8), (-14, 6, 48, .7)) if not c.small else ((4, 0, 10, 1.),):
        with c.sub(x, y, s, rot=a): m = c.P([(-6, 3), (-4, -4), (3, -6), (7, 0), (3, 5)]); c.edge(m, tone("stone", 0)); c.flat(m, tone("stone", 3)); c.flat(c.P([(-6, 3), (-4, -4), (3, -6), (0, -1)]), tone("stone", 4)); c.flat(c.P([(7, 0), (3, 5), (1, 1)]), tone("stone", 2))
    if not c.small:
        for x, y, q in ((23, 2, 2.4), (28, 9, 3), (17, -4, 1.8), (30, 0, 1.6), (9, -8, 2)): c.paint(c.E(x, y, q), r, light=.1)


@motif("boot", "fur")
def _(c, r):
    if not c.small: c.flat(c.E(0, 20, 21, 3.6), tone("white", 5)); c.flat(c.E(2, 20.6, 17, 2.2), tone("white", 3))
    c.paint(c.P(smooth([(-11, -13), (-10, 0), (-13, 10), (-12, 17)]) + smooth([(-12, 17), (4, 18), (18, 17), (20, 10), (13, 4), (5, 1), (5, -13)])), r)
    c.paint(c.P([(-14, 15), (20.5, 15), (20, 20.6), (6, 20.6), (5, 18.6), (-3, 18.6), (-4, 20.6), (-13, 20.6)]), "ash", rr=2, light=.2)
    if not c.small:
        for x, y in ((-1, -5), (-.6, -1), (1.4, 3), (5, 5.6)): c.flat(c.L([(x, y), (x + 5, y + .8)], 1.6), tone("bone", 4)); c.dot(x - 1, y, tone("gold", 5))
        c.flat(c.arc(12, 14, 7, 200, 280, 1.3), tone(r, 5))
    c.paint(c.L([(-13, -14), (-3, -16), (7, -14)], 8), "white", light=.04)
    if not c.small: locks(c, ((-12, -14, -1, 5), (-7, -15, 0, 6), (-2, -15, 0, 6), (3, -15, 1, 6)), tone("white", 3))


@motif("scarf", "teal")
def _(c, r):
    end = lambda x, y, a, L: _scarf_end(c, r, x, y, a, L)
    end(4, 4, 16, 18); end(-6, 4, -10, 15)
    m = c.B([(-20, -3), (-13, -12), (0, -15), (14, -12), (20, -3), (13, 5), (0, 8), (-13, 5)]) & ~c.B([(-10, -7), (0, -10), (10, -7), (8, -3.4), (0, -2), (-8, -3.4)]); c.paint(m, r, rr=6)
    if not c.small:
        for x in range(-18, 20, 5): c.flat(c.L([(x, -14), (x + 2.4, 8)], 1.4) & m & c.R(-24, -3.6, 24, 10), tone("bone", 5) if (x + 18) % 10 == 0 else tone(r, 2))
    c.paint(c.B([(-6, -2), (5, -3), (7, 5), (2, 9), (-6, 7)]), r, light=.1)
    if not c.small: rib(c, c.B([(-6, -2), (5, -3), (7, 5), (2, 9), (-6, 7)]), -6, 8, -3, 9, tone(r, 2), 3, 1.1, 1)


def _scarf_end(c, r, x, y, a, L):
    with c.sub(x, y, rot=-a):
        if not c.small: [c.paint(c.L([(q, L - 1), (q + .4, L + 5)], 1.6), r, light=.2) for q in (-4, -.6, 2.8)]
        m = c.R(-5.6, 0, 5.6, L); c.paint(m, r, rr=3); c.flat(c.R(-6, L - 7, 6, L - 3.6) & m, tone("bone", 5))
        if not c.small: rib(c, m & c.R(-6, 0, 6, L - 7.6), -4, 6, 0, L, tone(r, 2), 3)


@motif("songbook", "red")
def _(c, r):
    c.paint(c.P([(-22, -9), (0, -5), (22, -9), (22, 13), (0, 17), (-22, 13)]), r, rr=2, light=-.1)
    for sx in (-1, 1):
        m = c.P(smooth([(0, -8), (sx * 8, -13), (sx * 20, -11)]) + smooth([(sx * 20, 10), (sx * 9, 8), (0, 14)])); c.paint(m, "ivory", rr=3, light=.05 if sx < 0 else -.02)
        for i in range(3 if not c.small else 0): c.flat(c.L([(sx * 3.4, -4 + i * 5), (sx * 10, -7.4 + i * 5), (sx * 18, -6.4 + i * 5)], 1) & m, tone("bone", 2))
        if not c.small:
            for q, w in ((6, 0), (11, 1), (15.4, 0)): c.flat(c.E(sx * q, -2 + w * 4 - (0 if sx > 0 else w * 3), 1.7, 1.4), tone("bone", 0)); c.flat(c.L([(sx * q + 1.2, -2 + w * 4 - (0 if sx > 0 else w * 3)), (sx * q + 1.2, -8 + w * 4 - (0 if sx > 0 else w * 3))], 1), tone("bone", 0))
    c.flat(c.L([(0, -8), (0, 14)], 1.4), tone("bone", 1)); c.flat(c.P([(3, 12), (7, 11), (7, 22), (5, 19.6), (3, 22)]), tone("teal", 3))
    if not c.small:
        for x, y, s in ((-8, -20, 1.), (6, -22, .8), (17, -18, .9)): c.edge(c.E(x, y, 2.4 * s, 1.9 * s) | c.L([(x + 1.8 * s, y), (x + 1.8 * s, y - 7 * s)], 1.2), tone("night", 0)); c.flat(c.E(x, y, 2.4 * s, 1.9 * s) | c.L([(x + 1.8 * s, y), (x + 1.8 * s, y - 7 * s), (x + 5 * s, y - 5.4 * s)], 1.2, curve=False), tone("gold", 5))


@motif("photo", "bone")
def _(c, r):
    with c.sub(0, 0, rot=-5):
        if not c.small:
            with c.sub(3, 1, rot=11): c.paint(c.R(-18, -15, 18, 16), r, rr=2, light=-.25)
        c.paint(c.R(-19, -16, 19, 16), r, rr=2, light=.1); m = c.R(-15.4, -12.6, 15.4, 9); c.edge(m, tone(r, 1)); c.flat(m, tone("gold", 3)); c.flat(m & c.R(-16, -13, 16, -2), tone("gold", 4)); c.flat(m & c.E(8, -4, 5), tone("gold", 5)); c.flat(m & c.B([(-20, 9), (-14, 1), (0, 4), (12, 0), (20, 10), (0, 14)]), tone("fur", 2))
        for x, y, q in ((-5, 9, 1.), (8.4, 9, .56)):  # a family: one enormous, one not yet
            b = (c.B([(x - 9 * q, y), (x - 9.4 * q, y - 9 * q), (x - 4 * q, y - 13 * q), (x + 2 * q, y - 12 * q), (x + 3 * q, y)]) | c.E(x + 3.4 * q, y - 13 * q, 4.6 * q, 5 * q) | c.L([(x + 6 * q, y - 12 * q), (x + 9 * q, y - 6 * q), (x + 8 * q, y - 1.4 * q)], 3.4 * q, 1.8 * q)) & m
            c.flat(b, tone("fur", 1)); c.flat(c.L([(x + 5 * q, y - 9 * q), (x + 10 * q, y - 6 * q), (x + 13 * q, y - 9 * q)], 1.6 * q + .3) & m, tone("bone", 5)); c.flat(c.R(x - 5.4 * q, y - 3 * q, x - 2 * q, y) & m, tone("fur", 2))
            if q < .8 and not c.small: c.flat(c.E(x + 3 * q, y - 18.6 * q, 3 * q, 2.4 * q), tone("teal", 4))
        if not c.small: c.flat(c.L([(-12, 12.6), (2, 12.4)], 1.1), tone(r, 2)); c.paint(c.P([(-5, -19), (6, -18), (5.4, -13.6), (-5.6, -14.6)]), "teal", rr=2, light=.1)


@motif("teapot", "teal")
def _(c, r):
    if not c.small:
        for x in (22, 27): c.flat(c.L([(x, -12), (x - 2, -16), (x + 2, -20), (x, -25)], 2.2, 1), tone("bone", 5), 190)
    c.paint(c.ring(-15, 2, 7.4, 8, 3.2), r, light=-.05)
    c.paint(c.P(smooth([(9, 10), (17, 4), (18, -5), (22, -9)]) + smooth([(26, -7), (23, -1), (22, 8), (12, 15)])), r, light=.02)
    m = c.B([(-14, 3), (-10, -7), (0, -10), (10, -7), (14, 3), (11, 14), (0, 17), (-11, 14)]); c.paint(m, r)
    if not c.small:
        c.flat(c.P([(-15, 1), (15, 1), (15, 7), (-15, 7)]) & m, tone("bone", 5))
        for x in range(-13, 14, 5): c.flat(c.L([(x, 2), (x + 2.4, 5.6)], 1.2) & m, tone("red", 3)); c.flat(c.L([(x + 2.4, 5.6), (x + 5, 2)], 1.2) & m, tone("red", 2))
    c.paint(c.B([(-9, -7), (-5, -11), (5, -11), (9, -7), (0, -5.6)]), r, light=.12); c.paint(c.E(0, -13.4, 2.8), "gold", light=.1); c.paint(c.R(-8, 15, 8, 18.6), r, rr=1.4, light=-.1)


@motif("duo_paws", "russet")
def _(c, r):
    # two paws meeting in the middle: a high five in good faith
    for sx, k in ((-1, r), (1, "steel" if r != "steel" else "clay")):
        with c.sub(sx * 1.6, 1, flip=sx > 0):
            c.paint(c.P(smooth([(-32, 26), (-24, 10), (-14, 4)]) + smooth([(-4, 10), (-12, 20), (-14, 28)])), k, light=-.05)
            for x, y in ((-13, -13), (-7, -16.4), (-2.4, -12)): c.paint(c.L([(x + (-7 - x) * .3, y + 11), (x, y)], 6.4, 5.4), k, light=.04)
            c.paint(c.B([(-18, 0), (-13, -7), (-4, -7), (-1, 0), (-3, 9), (-11, 12), (-17, 8)]), k)
    c.paint(c.P(star_pts(4, 6.4, 2, cy=-20)), "gold", light=.25)
    if not c.small:
        for a in (-150, -120, -60, -30): t = math.radians(a); c.flat(c.L([(9 * math.cos(t), -20 + 7 * math.sin(t)), (14 * math.cos(t), -20 + 11 * math.sin(t))], 1.6, .9), tone("ember", 5))
