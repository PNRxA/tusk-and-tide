"""The last pages: one picture for each hero's fifth chapter, and the one they all share."""
import math
import random
import sys

import numpy as np

if "backgrounds" not in sys.modules:        # run or imported on its own
    import backgrounds  # noqa: F401
from px import *  # noqa: E402,F403
from px import _hash, _sh  # noqa: E402

BG = sys.modules["backgrounds"]
W, H, P = BG.W, BG.H, BG.P
bg, new, sky, ridge, haze, ground, vignette, shafts, glow = BG.bg, BG.new, BG.sky, BG.ridge, BG.haze, BG.ground, BG.vignette, BG.shafts, BG.glow
fern, leafmass, trunk, vine, rockpile, tufts, stars, lantern = BG.fern, BG.leafmass, BG.trunk, BG.vine, BG.rockpile, BG.tufts, BG.stars, BG.lantern
B4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def bayer(c):
    return B4[c.Y % 4, c.X % 4]


def figure(cid, *a, **k):
    from creatures import load
    from creatures.base import big
    load()
    return big(cid, *a, **k)


def small(cid, anim="idle", i=0, right=None, scale=1.0, mood="", bare=False, extra=None, empty=False, nod=0.0):
    """A creature at its own size (or a little more), looking either way."""
    from creatures import load
    from creatures.base import Pose, rec
    load()
    r = rec(cid)
    c = Canvas(int(r["w"] * scale), int(r["h"] * scale), flip=r["flip"] if right is None else right)
    p = Pose(anim, i)
    p.alt, p.mood, p.bare, p.empty, p.nod = r["alt"], mood, bare, empty, nod
    with c.at(sx=scale):
        with c.at(dx=r["pad"], dy=r["top"]):
            r["fn"](c, p)
            if extra:
                extra(c)
    c.finish()
    return c


def put(c, f, x, y, d=0, ramp=None):
    """Stand a figure with its feet at (x, y)."""
    c.blit(f, x - f.w // 2, y - f.h, d=d, ramp=ramp)


def shadow(c, x, y, rx, ry=None, d=-1):
    """A soft contact shadow that only darkens what is there."""
    ry = ry or rx * .16
    v = 1.25 - np.hypot((c.X - x) / rx, (c.Y - y) / ry)
    m = (v > bayer(c) * .5 + .05)
    c.lev[m] = np.maximum(c.lev[m] + d, 0)


def pool(c, x, y, rx, ry, n=2.5, within=None):
    """Light that falls on things: raises shade levels in rings."""
    d = np.hypot((c.X - x) / rx, (c.Y - y) / ry)
    up = np.floor(np.clip(n * (1 - d), 0, n) + bayer(c) * .8).astype(int)
    m = (up > 0) if within is None else (up > 0) & within
    c.lev[m] = np.clip(c.lev[m] + up[m], 0, 5)


def dim(c, d, keep=None):
    m = np.ones(c.lev.shape, bool) if keep is None else ~keep
    c.lev[m] = np.clip(c.lev[m] + d, 0, 5)


# ------------------------------------------------------------------ REXA: the first
@bg
def ending_dino():
    """The egg hatches, in a nest that fits exactly inside her mother's footprint."""
    c = new()
    BG.jungle(c, 14, fallen=False)
    # morning comes in warm, from the upper left
    d = np.hypot((c.X - 215) / 330.0, (c.Y - 70) / 210.0)
    m = (c.ramp == RID["a1sky"])
    c.bands(np.clip(5.6 - d * 3.6 + (fbm(c.X * .4, c.Y * 1.6, 26, 4) - .5) * 1.2, 1, 5), "a7sky", m & (d < 1.0 + (bayer(c) - .5) * .3), .6)
    h = ground(c, "a1soil", 230, 33, 3)
    r = random.Random(6)
    trunk(c, 24, -10, 270, 26, "a1near", 5, amb=-.1, lean=-8)
    trunk(c, 616, -10, 268, 24, "a1near", 8, amb=-.12, lean=12)
    for i in range(12):
        x = i * 60 + r.randint(-20, 20)
        k = abs(x - 250) / (W / 2)
        if k < .3:
            continue
        lm = leafmass(r.randint(90, 140), r.randint(46, 70), "a1near", 180 + i, s=(8, 17))
        c.blit(lm, x - lm.w / 2, -36 + 40 * min(k, 1) ** 2 + r.randint(-8, 6))
    tufts(c, h, "fern", 3, 8, .35, (2, 7))
    for x, s_ in ((70, 40), (128, 26), (520, 34), (580, 44), (190, 18), (470, 20), (330, 15)):
        f = fern("a1near" if s_ > 24 else "a1mid", s_, 3, x); c.blit(f, x - f.w / 2, 242 - f.h)
    # the slab, and the print in it: three toes and a heel, older than everything
    sl = c.part(blob([(48, 306), (70, 276), (150, 262), (260, 258), (372, 266), (430, 288), (420, 324), (330, 346), (180, 350), (80, 336)]), "stone", tex=rock(34, .22, .12, 4), amb=.02, line=None, lo=1)
    toe = [blob([(200, 298), (150, 288), (92, 286), (72, 297, 1), (98, 305), (160, 316)]), blob([(206, 296), (188, 280), (150, 268), (122, 268, 1), (138, 280), (178, 300)]),
           blob([(200, 306), (166, 318), (132, 332), (116, 342, 1), (150, 341), (206, 322)]), blob([(172, 304), (196, 284), (250, 276), (312, 282), (344, 302), (322, 322), (262, 332), (200, 326)])]
    pr = toe[0] | toe[1] | toe[2] | toe[3]
    pm = c.ras(pr)[0]
    c.fill(pm, "stone", 1)
    c.fill(pm & ~_sh(pm, 0, 3), "stone", 0)
    c.fill(pm & ~_sh(pm, 0, -2), "stone", 4); c.fill(_sh(pm, 0, 2) & ~pm & sl, "stone", 4)
    for k in range(46):       # moss in the oldest corners
        x, y = r.randint(56, 420), r.randint(262, 344)
        if sl[y, x] and not pm[y, x] and _hash(x // 30, y // 14, 3) > .55:
            c.stamp(x, y, [".gG.", "ggGG", ".gg."] if k % 3 else ["gG"])
    pool(c, 262, 300, 190, 52, 1.6, c.ramp == RID["stone"])
    # the nest
    nx, ny = 262, 306
    shadow(c, nx, ny + 14, 86, 13)
    q = P(200, 140)
    q.M = np.array([[1, 0, 0], [0, 1, 30], [0, 0, 1.0]])
    for k in range(120):
        a = r.uniform(math.pi, 2 * math.pi) if k < 46 else r.uniform(0, math.pi)
        x, y = 100 + math.cos(a) * r.uniform(54, 66), 62 + math.sin(a) * r.uniform(13, 21)
        L, t = r.uniform(12, 26), a + math.pi / 2 + r.uniform(-.5, .5)
        rp = r.choice(("fur", "fur", "gold", "moss", "fern", "clay"))
        q.part(limb([(x - math.cos(t) * L / 2, y - math.sin(t) * L * .22, 1.6), (x, y + 2, 2.2), (x + math.cos(t) * L / 2, y + math.sin(t) * L * .22, 1)]), rp, amb=-.12 if k < 46 else .04)
    q.part(ell(100, 60, 52, 13), "fur", lo=0, hi=1)
    # what was in the egg: the same head, the same eyes, the size of a boot. She has kept the lid on.
    ex, ey = 100, 34

    def cap(k):
        k.ramp[k.ramp == RID["teal"]] = RID["clay"]       # no scarf yet
        with k.at(dx=5, dy=-5, rot=9, cx=31, cy=16):
            k.part(blob([(12, 21, 1), (13, 10), (22, 1), (33, -2), (44, 3), (51, 13), (51, 20, 1), (45, 14, 1), (39, 21, 1), (32, 14, 1), (25, 21, 1), (18, 15, 1)]), "bone", con=1.15, amb=.08)
            for x, y, a_ in ((24, 8, 3.2), (37, 5, 3.8), (45, 13, 2.2), (17, 14, 2)):
                k.mark(ell(x, y, a_, a_ * .8), "teal")
    f = small("dino", right=True, bare=True, empty=True, nod=-13, extra=cap)
    q.blit(f, ex - f.w // 2 + 1, ey + 60 - f.h)
    s_ = q.part(blob([(ex - 34, ey + 8, 1), (ex - 28, ey + 14, 1), (ex - 20, ey + 9, 1), (ex - 12, ey + 18, 1), (ex - 3, ey + 13, 1), (ex + 6, ey + 20, 1), (ex + 14, ey + 13, 1), (ex + 24, ey + 17, 1), (ex + 34, ey + 8, 1), (ex + 33, ey + 26), (ex + 20, ey + 40), (ex - 20, ey + 40), (ex - 33, ey + 26)]), "bone", con=1.1, amb=.05)
    for x, y, a, b in ((-22, 20, 4, 3), (-6, 26, 3, 3), (12, 24, 5, 4), (24, 20, 3, 3), (-29, 14, 2, 2), (0, 19, 2, 2), (18, 32, 4, 2)):
        q.mark(ell(ex + x, ey + y, a, b), "teal", within=s_)
    for x in (4, 18):       # hands on the edge
        q.part(ell(ex + x, ey + 16, 4, 3.4), "clay", amb=.12); q.stamp(ex + x - 2, ey + 17, ["w.w"])
    for k in range(90):       # the near rim of the nest
        a = r.uniform(.12, math.pi - .12)
        x, y = 100 + math.cos(a) * r.uniform(52, 68), 64 + math.sin(a) * r.uniform(12, 22)
        L, t = r.uniform(14, 28), a + math.pi / 2 + r.uniform(-.4, .4)
        q.part(limb([(x - math.cos(t) * L / 2, y - math.sin(t) * L * .2, 1.4), (x, y + 2, 2.1), (x + math.cos(t) * L / 2, y + math.sin(t) * L * .2, .8)]), r.choice(("fur", "fur", "gold", "moss", "clay", "gold")), amb=.06)
    q.finish(); c.blit(q, nx - 100, ny - 96)
    for x, y in ((186, 330), (344, 326), (356, 332), (300, 340)):       # bits of shell
        c.stamp(x, y, [".ww.", "wWWb", ".bb."])
    # Rexa, who has faced everything on the mountain, being brave about this
    shadow(c, 436, 312, 74, 11)

    def bird(q):        # a tear, and somebody who sleeps through all of it
        q.stamp(28, 34, [".U", "Uw", "UU"])
        with q.at(dx=24, dy=-6, rot=-8):
            q.part(blob([(10, 0), (17, -2, 1), (16, 3), (9, 6)]), "fur", amb=-.05)
            q.part(blob([(-8, 6), (-10, -1), (-5, -8), (4, -7), (11, 0), (9, 7), (0, 9)]), "fur", con=1.15, amb=.1)
            q.part(blob([(-9, 6), (-10, 1), (-4, 1), (1, 8), (-3, 9)]), "bone", line=None, shadow=0, amb=-.05)
            q.part(poly([(-9, -2), (-14, 1), (-9, 2)]), "gold", con=1.1)
            q.part(blob([(0, 0), (7, -1), (12, 4), (4, 6)]), "fur", amb=-.12)
            q.line([(-7, -2), (-5, -1), (-3, -2)], "stone", 0)

    def tw(p):
        p.nod, p.empty = 9, True
        p.extra = bird
    put(c, figure("dino", right=False, mood="soft", tweak=tw), 424, 314)
    # light: shafts onto the nest, motes in them
    keep = c.fix.copy()
    for x0, ww in ((120, 34), (176, 60), (258, 26)):
        u = c.X - (x0 + c.Y * .32)
        m = (u > 0) & (u < ww) & (c.Y < 300) & ~keep & (np.minimum(u, ww - u) / 7.0 > bayer(c))
        c.lev[m] = np.minimum(c.lev[m] + 1, 5)
    for k in range(80):
        y = r.randint(20, 300); x = 130 + y * .32 + r.randint(0, 170); c.px(x, y, "gold", 5)
        if k % 6 == 0:
            c.px(x + 1, y, "gold", 4); c.px(x, y + 1, "gold", 4)
    vignette(c, 1.1)
    for x, y, s_ in ((-6, 376, 78), (62, 388, 52), (648, 372, 86), (574, 386, 60), (508, 396, 42), (140, 398, 40)):
        f = fern("a1fg", s_, 2, x + 200); c.blit(f, x - f.w / 2, y - f.h)
    for x, l in ((70, 66), (110, 40), (560, 60), (600, 96)):
        vine(c, x, 0, l + 20, "a1near", 2, x)
    return c


# ------------------------------------------------------------------ MARLOW: somebody's grandson
@bg
def ending_seal():
    """The kitchen at home. The saucepan has geraniums in it, which is a step up."""
    c = new()
    r = random.Random(3)
    # plank walls: painted boards below a rail, limewash above
    n = fbm(c.X * .6, c.Y * 1.4, 26, 3)
    c.bands(np.clip(2.6 + (n - .5) * 1.6, 0, 5), "clay", c.Y < 250, .5)
    c.ramp[(c.Y < 250)] = RID["russet"]
    m = (c.Y >= 168) & (c.Y < 250)
    c.fill(m, "teal", 1)
    for x in range(-4, W, 22):
        c.fill(m & (c.X == x), "teal", 0); c.fill(m & (c.X == x + 1), "teal", 2)
    c.fill((c.Y >= 164) & (c.Y < 169), "fur", 3); c.fill(c.Y == 164, "fur", 4); c.fill(c.Y == 169, "fur", 0)
    # beams
    for x in (-10, 206, 432, 630):
        c.part(limb([(x, -6, 9), (x + 3, 168, 8)], smooth=False), "fur", tex=bark(.25, 4, x), line=None, amb=-.14)
    c.part(rect(-4, -4, 648, 22), "fur", tex=bark(.25, 5), line=None, amb=-.1); c.fill((c.Y >= 18) & (c.Y < 21), "fur", 0)
    # window: the Floe at night, asleep and safe
    wx, wy, ww, wh = 34, 44, 138, 100
    q = P(ww, wh)
    v = q.Y / 26.0 + (fbm(q.X * .4, q.Y * 1.6, 24, 8) - .5) * 1.4
    q.bands(np.clip(v, 0, 3), "a2sky", None, .5)
    hem = 46 + np.sin(q.X / 17.0) * 7
    a = np.clip((q.Y - hem + 34) / 34.0, 0, 1) * (q.Y < hem) * (.55 + .5 * noise(q.X, 0 * q.X, 4, 3))
    q.fill(a > bayer(q) * .8 + .2, "teal", 3); q.fill((a > .86), "teal", 4)
    for k in range(34):
        q.px(r.randint(0, ww), r.randint(0, 44), "bone", r.choice((4, 5)))
    for x, y, w_, sd in ((22, 74, 60, 3), (104, 76, 74, 5)):
        b = BG.berg(w_, w_ // 2, "a2far", sd); q.blit(b, x - w_ // 2, y - b.h, d=-1)
    q.fill(q.Y >= 72 + np.round((noise(q.X, 0 * q.X, 14, 4) - .5) * 5), "a2snow", 3); q.fill(q.Y >= 84 + np.round((noise(q.X, 0 * q.X, 20, 9) - .5) * 6), "a2snow", 4)
    q.part(blob([(58, 86), (62, 72), (76, 66), (90, 72), (94, 86)]), "a2snow", line=None, amb=.05); q.part(blob([(70, 86), (71, 78), (76, 75), (81, 78), (82, 86)]), "ember", flat=4, line=None, shadow=0)       # the neighbours are up
    c.blit(q, wx, wy)
    for k in range(46):
        x, y = r.randint(wx, wx + ww - 1), r.randint(wy, wy + wh - 1); c.px(x, y, "a2snow", 5)
    for x in (wx - 6, wx + ww // 2 - 3, wx + ww):
        c.part(rect(x, wy - 6, 6, wh + 12), "fur", line=None, amb=.1, tex=bark(.1, 3))
    for y in (wy - 6, wy + 44, wy + wh):
        c.part(rect(wx - 6, y, ww + 12, 6), "fur", line=None, amb=.14, tex=bark(.1, 3))
    c.part(rect(wx - 14, wy + wh + 6, ww + 28, 7), "fur", line="full", amb=.2)
    for s_ in (0, 1):       # curtains
        X = lambda u: wx - 12 + u if s_ == 0 else wx + ww + 12 - u
        c.part(blob([(X(-2), wy - 10, 1), (X(56), wy - 10, 1), (X(46), wy + 24), (X(20), wy + 52), (X(16), wy + 72), (X(22), wy + 104, 1), (X(-2), wy + 104, 1)]), "red", con=1.15, tex=bark(.16, 5), amb=-.05)
        c.part(limb([(X(-2), wy + 52, 3), (X(24), wy + 56, 3)], smooth=False), "gold")
    c.part(limb([(wx - 22, wy - 11, 2.4), (wx + ww + 22, wy - 11, 2.4)], smooth=False), "gold")
    # his saucepan, the right way up at last, on the sill, doing well
    q = P(90, 90)
    for x, y, l in ((30, 38, -1), (45, 30, 0), (58, 38, 1), (38, 26, -1), (52, 22, 1)):
        q.line([(44, 56), (x, y)], "fern", 2); q.part(ell(x + l * 7, y + 8, 6, 4, l * 20), "fern", con=1.1)
    for x, y in ((29, 32), (45, 24), (60, 32), (37, 19), (53, 15)):
        for a in range(5):
            t = a * 1.2566; q.part(ell(x + math.cos(t) * 3.4, y + math.sin(t) * 3.2, 2.9, 2.7), "pink" if (x % 2) else "red", con=1.1, line=None)
        q.px(x, y, "gold", 5)
    q.part(limb([(66, 58, 2.4), (78, 54, 2), (88, 51, 2.2)], smooth=False), "stone", con=1.2, amb=.1)
    q.part(blob([(19, 51, 1), (69, 51, 1), (68, 72), (62, 80), (26, 80), (20, 72)]), "clay", con=1.25); q.part(limb([(18, 51, 3), (70, 51, 3)], smooth=False), "clay", amb=.18, con=1.2)
    q.line([(26, 57), (26, 70)], "clay", 5); q.line([(29, 57), (29, 62)], "clay", 5); q.part(blob([(60, 55, 1), (70, 55), (70, 64), (60, 65, 1)]), "stone", amb=.1)
    q.finish(); c.blit(q, 74, wy + wh + 7 - 80)
    # coat pegs by the door: a lifebuoy, off duty, with a letter in it
    c.part(rect(228, 46, 60, 7), "fur", line="full", amb=.1)
    for x in (243, 270):
        c.part(limb([(x, 50, 1.8), (x, 57, 2.4)], smooth=False), "gold")
    c.part(rect(231, 74, 25, 17), "bone", con=.7, amb=.12, line="full"); c.line([(232, 75), (243, 83), (254, 75)], "bone", 2); c.part(ell(243, 84, 2.6), "red", line=None, con=1.2)
    b_ = c.part(ell(243, 78, 21, 21) - ell(243, 78, 9.5), "red", con=1.15, line="full")
    for a in (45, 135, 225, 315):
        t = math.radians(a); c.mark(limb([(243, 78, 2), (243 + 26 * math.cos(t), 78 + 26 * math.sin(t), 6.4)], smooth=False), "bone", within=b_, d=1)
    # the washing hangs on an oar
    for x in (262, 392):
        c.part(limb([(x, 146, 2), (x, 152, 2.6)], smooth=False), "fur")
    c.part(limb([(236, 146, 1.7), (408, 146, 1.7)], smooth=False), "gold", con=1.2, line="full")
    c.part(blob([(400, 144), (408, 140), (424, 139), (427, 146), (424, 153), (408, 152), (400, 148)]), "gold", con=1.2, line="full")
    for x, rp, rq in ((282, "red", "bone"), (302, "red", "bone"), (352, "blue", "bone"), (372, "blue", "bone")):
        k_ = c.part(blob([(x - 5, 144, 1), (x + 5, 144, 1), (x + 5, 160), (x + 13, 163), (x + 13, 169), (x + 2, 170), (x - 5, 164)]), rp, con=1.1, tex=bark(.08, 4))
        for y in (149, 155, 161):
            c.mark(rect(x - 6, y, 22, 2.4), rq, within=k_)
    k_ = c.part(blob([(318, 144, 1), (338, 144, 1), (339, 172, 1), (317, 172, 1)]), "bone", con=1.0, amb=.05)
    for y in (162, 166):
        c.mark(rect(316, y, 24, 2), "teal", within=k_)
    c.part(blob([(263, 60), (270, 54), (280, 60), (281, 74), (262, 74)]), "teal", con=1.1); c.part(limb([(261, 75, 2.4), (282, 75, 2.4)], smooth=False), "bone")
    # portrait of a grandfather, in an oval frame, with a chestful of medals
    c.part(ell(372, 82, 27, 33), "gold", con=1.2, line="full"); c.part(ell(372, 82, 21, 27), "a5near", flat=2, line="full")
    def medals(k):
        k.ramp[k.ramp == RID["steel"]] = RID["ash"]; m_ = k.ramp == RID["ash"]; k.lev[m_] = np.minimum(k.lev[m_] + 1, 5)
        k.part(blob([(14, 50), (24, 46), (42, 46), (56, 54), (58, 66), (12, 66)]), "blue", amb=-.05)
        for x, rp in ((22, "gold"), (28, "red"), (34, "gold")):
            k.stamp(x, 53, ["aa", "aa", "bb", "bb"], keys={"a": (rp, 3), "b": ("gold", 5)})
        for x, d_ in ((24, 1), (11, -1)):       # a moustache like a pair of oars
            k.part(limb([(x, 41, 1.6), (x + d_ * 5, 44, 2.2), (x + d_ * 11, 41, 1)]), "bone", amb=.2)
        k.line([(26, 22), (31, 20), (36, 23)], "bone", 5, w=2); k.line([(8, 22), (12, 21)], "bone", 5, w=2)
        with k.at(dy=1, rot=10, cx=32, cy=14):
            k.part(blob([(12, 16), (14, 6), (28, 0), (42, 2), (52, 14), (32, 18)]), "night", con=1.1, amb=.2); k.part(limb([(10, 16, 2), (32, 19, 2.4), (54, 14, 2)]), "gold", con=1.1)
    f = small("seal", right=False, bare=True, empty=True, extra=medals)
    g = P(60, 70); g.blit(f, 32 - f.w // 2, 69 - f.h)
    M = c.ras(ell(372, 82, 21, 27))[0]; t = Canvas(W, H); t.blit(g, 342, 46); k_ = M & (t.ramp >= 0); c.ramp[k_] = t.ramp[k_]; c.lev[k_] = t.lev[k_]; c.fix[k_] = t.fix[k_]
    # stove, right
    c.part(rect(566, -4, 26, 150), "stone", lo=0, amb=-.1, line="full"); c.fill((c.X >= 566) & (c.X < 592) & (np.isin(c.Y, (40, 41, 96, 97))), "stone", 0)
    c.part(blob([(508, 146, 1), (640, 146, 1), (640, 268, 1), (514, 268, 1)]), "stone", amb=-.05, line="full", lo=0); c.part(rect(500, 138, 150, 11), "stone", amb=.12, line="full")
    c.part(blob([(532, 186), (546, 176), (590, 176), (604, 186), (604, 232), (532, 232)]), "stone", lo=0, hi=1, line="full")
    for x, hh, l in ((546, 28, 2), (566, 38, 2), (588, 30, 2), (556, 22, 3), (576, 26, 3), (567, 16, 5)):
        c.part(blob([(x - 9, 230), (x - 8, 230 - hh * .4), (x + 1, 230 - hh, 1), (x + 8, 230 - hh * .4), (x + 9, 230)]), "ember", lo=l, line=None, shadow=0, fixed=True)
    for x in range(538, 604, 11):
        c.line([(x, 180), (x, 231)], "stone", 0, w=1); c.line([(x + 1, 180), (x + 1, 231)], "stone", 1)
    q = P(90, 80); q.part(blob([(16, 74), (12, 52), (28, 40), (56, 40), (72, 52), (68, 74)]), "blue", con=1.2); q.part(blob([(66, 52), (84, 40, 1), (86, 46, 1), (72, 64)]), "blue", con=1.1); q.part(limb([(22, 42, 2), (26, 20, 2), (42, 14, 2), (58, 20, 2), (62, 42, 2)]), "blue", amb=-.1); q.part(ell(42, 40, 18, 4), "blue", amb=.2); q.part(ell(42, 34, 3.6), "gold"); q.finish(); c.blit(q, 534, 64)
    for k in range(3):
        for j in range(26):
            x = 606 + k * 5 + math.sin(j * .32 + k * 1.4) * (3 + j * .22); y = 100 - j * 2.6 - k * 4
            if j % 5 != 4:
                c.px(x, y, "bone", 5 if j < 9 else 4); c.px(x + 1, y, "bone", 4)
    # shelf of plates
    c.part(rect(424, 128, 72, 6), "fur", line="full", amb=.12); c.part(rect(424, 84, 72, 6), "fur", line="full", amb=.12)
    for k, x in enumerate((438, 460, 482)):
        c.part(ell(x, 118, 11, 11), "bone", con=.9, amb=.06); c.part(ell(x, 118, 7, 7), "blue", line=None, shadow=0, amb=.1); c.part(ell(x, 118, 4, 4), "bone", line=None, shadow=0)
        c.part(blob([(x - 6, 83), (x - 6, 72, 1), (x + 5, 72, 1), (x + 5, 83)]), ("red", "gold", "teal")[k], con=1.1); c.line([(x + 6, 75), (x + 9, 77), (x + 6, 81)], ("red", "gold", "teal")[k], 2)
    # floorboards
    m = c.Y >= 250
    z = c.Y - 250
    c.bands(np.clip(3.3 + (fbm((c.X - 320) / (z * .012 + 1) + 400, c.Y * .4, 18, 4) - .5) * 2.2 - z / 90.0, 0, 5), "fur", m, .4)
    c.fill((c.Y >= 246) & (c.Y < 251), "fur", 1); c.fill(c.Y == 246, "fur", 3)
    for k in range(-14, 15):
        u = np.abs((c.X - 320) - k * 34 * (1 + z / 120.0)) < .6 + z / 200.0
        c.fill(m & u, "fur", 0)
    # lamp above the table: this is where all the light comes from
    warm = (c.fix == False)     # noqa: E712
    dim(c, -1, keep=c.fix | ((np.abs(c.X - wx - ww / 2) < ww / 2) & (np.abs(c.Y - wy - wh / 2) < wh / 2)))
    pool(c, 318, 176, 300, 190, 2.6, warm & ~((np.abs(c.X - wx - ww / 2) < ww / 2) & (np.abs(c.Y - wy - wh / 2) < wh / 2)))
    pool(c, 566, 260, 130, 70, 1.6, warm & (c.Y > 148))
    # chairs' backs, then the family, then the table over their laps
    for x in (172, 470):
        for y in (190, 206, 222):
            c.part(rect(x - 38, y, 76, 7), "fur", line="full", amb=-.1)
        for s_ in (-40, 34):
            c.part(rect(x + s_, 178, 7, 90), "fur", line="full", amb=-.05)
    from creatures.heroes_small import fork

    def nap(q):         # in his vest, with a napkin tied round where the oath usually goes
        q.part(blob([(12, 46), (24, 50), (38, 48), (45, 43), (46, 47), (37, 54), (30, 64, 1), (17, 58)]), "bone", con=1.15, amb=.05)
        q.line([(19, 54), (34, 53)], "red", 3); q.line([(21, 58), (31, 58)], "red", 3)
        q.part(blob([(44, 45), (51, 39, 1), (54, 46), (52, 52, 1)]), "bone", con=1.1)

    def tw(p):
        p.extra, p.empty, p.nod = nap, True, -2

    def gran(q):
        # shawl, headscarf, spectacles, fork
        q.part(blob([(14, 53), (24, 49), (42, 47), (54, 52), (60, 65), (10, 65)]), "violet", con=1.15, tex=bark(.12, 4))
        for y in (54, 59):
            q.line([(16, y + 1), (30, y + 2), (46, y - 1), (58, y + 3)], "violet", 4, smooth=True, over=True)
        k = q.part(blob([(9, 25), (12, 15), (23, 8), (38, 8), (50, 17), (55, 32), (51, 44), (42, 51, 1), (43, 40), (44, 31), (40, 22), (30, 17), (18, 18)]), "red", con=1.2)
        for x, y in ((20, 13), (30, 11), (40, 14), (47, 22), (50, 32), (48, 42), (35, 15)):
            q.stamp(x, y, ["w"])
        q.part(blob([(42, 47), (50, 47), (56, 55, 1), (47, 53), (43, 60, 1)]), "red", con=1.1); q.part(ell(43, 48.6, 2.6), "red", con=1.2, amb=.1)
        for x, y, a in ((31, 30.5, 7.6), (11, 30.5, 5.4)):
            q.part(ell(x, y, a, 7) - ell(x, y, a - 1.1, 5.9), "gold", flat=4, line=None, shadow=0)
        q.line([(16, 29), (20, 28), (23, 29)], "gold", 3); q.line([(39, 29), (43, 28)], "gold", 3)
        with q.at(dx=-6, dy=33, rot=-10, sx=.8):
            fork(q)
        q.part(limb([(14, 54, 4.4), (3, 46, 4), (-5, 35, 3.4)]), "steel", lo=2, amb=.08)

    def tg(p):
        p.extra, p.empty, p.nod = gran, True, -2
    put(c, figure("seal", bare=True, mood="soft", tweak=tw), 172, 275)
    put(c, figure("seal", bare=True, mood="laugh", right=False, tweak=tg), 470, 283)
    # table: a gingham cloth in the lamplight
    top = c.ras(blob([(196, 240), (320, 232), (446, 240), (470, 256), (440, 274), (320, 282), (200, 274), (170, 256)]))[0]
    side = c.ras(blob([(170, 256, 1), (200, 274), (320, 282), (440, 274), (470, 256, 1), (466, 300, 1), (440, 312), (320, 322), (200, 312), (174, 300, 1)]))[0]
    for x in (214, 426):
        c.part(rect(x - 6, 290, 12, 58), "fur", line="full", amb=-.1)
    shadow(c, 320, 344, 170, 12)
    zz = (c.Y - 230) * .9
    ck = ((np.floor((c.X - 320) / (7 + zz * .06)) % 2) + (np.floor(c.Y / 5) % 2)).astype(int)
    c.fill(side, "red", np.clip(1 + ck, 0, 5)); c.ramp[side & (ck == 0)] = RID["bone"]; c.lev[side & (ck == 0)] = 2
    c.lev[side & (np.sin(c.X / 9.0) > .55)] -= 1
    c.lev[side & (c.Y > 306)] = np.maximum(c.lev[side & (c.Y > 306)] - 1, 0)
    c.fill(top, "bone", 4); c.fill(top & (ck == 1), "red", 4); c.fill(top & (ck == 2), "red", 3); c.fill(top & (ck == 0) & (np.hypot((c.X - 320) / 90.0, (c.Y - 254) / 16.0) < 1), "bone", 5)
    c.fill(side & ~_sh(side, 0, 2) & ~top, "bone", 5)
    # supper
    def bowl(x, y, rp):
        shadow(c, x + 2, y + 8, 22, 4)
        c.part(blob([(x - 20, y - 4, 1), (x + 20, y - 4, 1), (x + 14, y + 7), (x, y + 10), (x - 14, y + 7)]), rp, con=1.1); c.part(ell(x, y - 4, 20, 5), "bone", flat=4, line="full"); c.part(ell(x, y - 4, 16.5, 3.6), "ember", flat=3, line=None, shadow=0); c.line([(x - 9, y - 5), (x - 2, y - 4)], "ember", 5); c.px(x + 6, y - 4, "fern", 4); c.px(x + 9, y - 5, "bone", 5)
        for j in range(16):
            xx = x + math.sin(j * .5) * 4
            if j % 4 < 3:
                c.px(xx, y - 14 - j * 2, "bone", 5); c.px(xx, y - 15 - j * 2, "bone", 4)
    bowl(240, 254, "blue"); bowl(402, 254, "blue")
    shadow(c, 322, 266, 40, 5)
    c.part(blob([(284, 250), (322, 240), (360, 250), (354, 264), (322, 268), (290, 264)]), "bone", con=.9, amb=.1)       # the pie; every herring looks at the ceiling
    c.part(blob([(290, 250), (302, 238), (322, 234), (344, 238), (354, 250), (344, 258), (322, 261), (300, 258)]), "gold", con=1.1, tex=scales(.12, 6, 4))
    for x, y in ((304, 243), (322, 239), (340, 243)):
        c.part(blob([(x - 5, y), (x - 3, y - 9), (x + 1, y - 13, 1), (x + 4, y - 8), (x + 5, y)]), "steel", con=1.2); c.stamp(x - 1, y - 8, ["wk", "kk"])
    c.line([(292, 252), (322, 258), (352, 252)], "gold", 2, smooth=True)
    for x, y in ((276, 244), (372, 246)):
        c.part(rect(x - 2, y - 9, 5, 10), "bone", con=1.0, amb=.1); c.part(blob([(x - 2, y - 11), (x, y - 19, 1), (x + 3, y - 11), (x, y - 9)]), "ember", flat=5, line=None, shadow=0)
    # three cups. There were always three; the one in the middle has a chip, on the side where you would hold it
    for x, y, rp in ((272, 268, "teal"), (372, 268, "red"), (322, 279, "blue")):
        shadow(c, x + 2, y + 6, 12, 3)
        c.part(ell(x + 9, y, 5, 4.6) - ell(x + 9, y, 2.4, 2.2), rp, con=1.1, line="full"); c.part(blob([(x - 8, y - 7, 1), (x + 8, y - 7, 1), (x + 7, y + 4), (x, y + 7), (x - 7, y + 4)]), rp, con=1.1, line="full")
        c.part(ell(x, y - 7, 8, 2.6), "bone", flat=5, line="full"); c.part(ell(x, y - 7, 6, 1.6), "fur", flat=2, line=None, shadow=0)
        c.line([(x - 7, y), (x + 6, y)], "bone", 5)
        if rp == "blue":
            c.stamp(x - 7, y - 7, ["kk", ".k"]); c.stamp(x - 6, y - 6, ["w"])
        for j in range(12):
            if j % 4 < 3:
                c.px(x + math.sin(j * .6) * 3, y - 13 - j * 2, "bone", 5)
    # lamp
    c.line([(320, 20), (320, 60)], "stone", 0, w=1); c.part(blob([(292, 92, 1), (302, 74), (314, 64), (326, 64), (338, 74), (348, 92, 1)]), "teal", con=1.2, amb=-.05, line="full"); c.part(ell(320, 93, 28, 4.5), "ember", flat=5, line="full", fixed=True); c.part(ell(320, 95, 9, 5), "bone", flat=5, line=None, shadow=0, fixed=True)
    m = (np.abs(c.X - 320) < 30 + (c.Y - 96) * .95) & (c.Y > 98) & (c.Y < 232) & ~c.fix & (bayer(c) < .34) & (_hash(c.X // 2, c.Y // 2, 3) > .2); c.lev[m] = np.minimum(c.lev[m] + 1, 5)
    vignette(c, .8)
    return c


# ------------------------------------------------------------------ PIP: a thousand and one
def _cousin(s, seed):
    """One hyrax, s pixels tall, looking the way it was told not to."""
    r = random.Random(seed)
    k = s / 24.0
    c = Canvas(int(s * 1.5) + 4, int(s * 1.5) + 4, flip=r.random() < .5)
    fur_ = r.choice(("fur", "fur", "fur", "russet", "clay", "gold", "bone", "stone", "ash", "russet"))
    X, G = c.w / 2, c.h - 1
    e = lambda x, y, a, b=None: ell(X + x * k, G - y * k, a * k, (b or a) * k)
    ln = "sel" if s > 11 else None
    c.part(e(1, 8, 8.4, 8), fur_, line=ln, amb=-.08)
    if s > 11:
        c.part(e(-3, 7, 5, 6), "bone", line=None, shadow=0, amb=-.12)
    if s > 9:
        c.part(e(6, 22, 2.6, 2.8), fur_, line=ln); c.part(e(-3, 23, 2.2, 2.4), fur_, line=ln, amb=-.15)
    c.part(e(-1, 16, 8.6, 6.8), fur_, line=ln, amb=.06)
    c.part(e(-6, 13.6, 4, 3), "bone", line=None, shadow=0)
    x, y = X - 2 * k, G - 18 * k
    if s > 19:
        c.stamp(x - 2, y, r.choice((["kkk", "wkk", ".kk"], [".kk.", "k..k"], ["kkk", "kwk", ".k."]))); c.stamp(X - 11 * k, G - 15 * k, ["kk"]); c.stamp(X - 7 * k, G - 11 * k, ["w.w", "w.w"])
    elif s > 11:
        c.stamp(x - 1, y, ["kk", "kk"]); c.px(X - 10 * k, G - 14.5 * k, "stone", 0); c.px(X - 6 * k, G - 11 * k, "bone", 5)
    else:
        c.px(x, y, "stone", 0)
    q = r.random()
    rp = r.choice(("red", "teal", "violet", "gold", "blue", "pink", "fern"))
    if s > 9 and q < .3:
        c.part(limb([(X - 7 * k, G - 9.5 * k, 1.6 * k), (X, G - 9 * k, 2 * k), (X + 7 * k, G - 11 * k, 1.6 * k)]), rp, line=ln)
    elif s > 9 and q < .55:
        c.part(blob([(X - 7 * k, G - 20 * k, 1), (X - 1 * k, G - 27 * k), (X + 7 * k, G - 20 * k, 1)]), rp, line=ln, con=1.1); c.px(X - 1 * k, G - 28 * k, "bone", 5)
    c.finish(lev=0)
    return c


@bg
def ending_hyrax():
    """A thousand and one. They are all here; you may count them."""
    c = new()
    r = random.Random(1001)
    v = 1.0 + c.Y / 62.0 + (fbm(c.X * .4 + c.Y * .2, c.Y * 1.6, 60, 5, 4) - .5) * 2.6
    c.bands(np.clip(v, 0, 4), "a4sky", c.Y < 200, .55)
    g = np.hypot((c.X - 320) / 420.0, (c.Y - 176) / 74.0)
    c.bands(np.clip(5.4 - g * 4.4 + (fbm(c.X * .3, c.Y * 2, 26, 3) - .5) * 1.4, 0, 5), "a4glow", (g + (fbm(c.X * .3, c.Y * 2, 24, 8) - .5) * .5 < 1) & (c.Y < 200), .5)
    stars(c, 300, 21, 130, 22)
    BG.spine(c, 118, 190, 90, 118, "a4far", 2, 3)       # no star on it any more
    h = ridge(c, "a4far", 142, 8, 90, 4, 2, jag=0)
    h = ridge(c, "a5near", 156, 7, 120, 9, 1, lit=True)
    m = c.Y >= 160
    n = fbm(c.X * .6, c.Y * 2.0, 22, 6)
    c.bands(np.clip(1.3 + (n - .5) * 2.0 + (c.Y - 160) / 150.0, 0, 3), "moss", m, .4)
    # the count: rows from the ridge to our feet, with a clearing in the middle for the two who matter
    rows, spots, y, s = [], [], 154.0, 7.0
    while y < 372:
        rows.append((y, s)); y += s * .48 + 1.2; s *= 1.1
    for j, (y, s) in enumerate(rows):
        st = max(4.8, s * .78)
        x = -st * (.5 if j % 2 else 0)
        while x < W + st:
            xx, yy = x + r.uniform(-.16, .16) * st, y + r.uniform(-.2, .2) * s * .4 + 5 * math.sin(x / 70.0 + j) * (1 - j / len(rows))
            if not (math.hypot((xx - 320) / 150.0, (yy - 268) / 60.0) < 1 or (abs(xx - 320) < 140 and 268 < yy < 330)):
                spots.append((yy, xx, s))
            x += st
    spots.sort()
    assert len(spots) >= 999
    while len(spots) > 999:         # nine hundred and ninety-nine cousins, and Pip, and one more
        spots.pop(r.randrange(len(spots) // 2))
    lamps = [(40, 196), (126, 184), (222, 178), (418, 178), (514, 184), (604, 196)]
    done = False
    for k, (yy, xx, s) in enumerate(spots):
        if yy > 296 and not done:
            done = True
            _pair(c)
        o = _cousin(s, k * 7 + 3)
        c.blit(o, xx - o.w / 2, yy - o.h, d=-1 if yy < 175 else 0)
    # strings of lanterns over the hillside
    for x, y in ((150, 62), (490, 62), (320, 80)):
        c.part(limb([(x, y, 1.5), (x, 152, 1.9)], smooth=False), "fur", line=None, amb=-.2, behind=False)
    for a, b in zip([(-20, 92)] + [(150, 66), (320, 84), (490, 66)], [(150, 66), (320, 84), (490, 66), (660, 92)]):
        q = [(a[0] + (b[0] - a[0]) * t / 12, a[1] + (b[1] - a[1]) * t / 12 + 26 * math.sin(math.pi * t / 12)) for t in range(13)]
        c.line(q, "stone", 0)
        for t in (2, 4, 6, 8, 10):
            x, y = q[t]; rp = ("ember", "red", "gold", "pink", "ember")[t // 2 - 1]
            glow(c, x, y + 8, 22, 18)
            c.part(ell(x, y + 7, 5, 6), rp, lo=3, con=1.1, amb=.15, line="full"); c.px(x - 1, y + 5, "bone", 5); c.px(x, y + 8, "ember", 5); c.line([(x - 2, y + 1), (x + 2, y + 1)], "fur", 1); c.line([(x, y + 13), (x, y + 15)], rp, 2)
    pool(c, 320, 276, 230, 84, 1.7, ~c.fix)
    for k in range(60):
        x, y = r.randint(0, W), r.randint(110, 300); c.px(x, y, "ember", r.choice((4, 5)))
    vignette(c, 1.0, top=False)
    return c


def _pair(c):
    """Pip, and the one nobody used to mention."""
    m = (np.hypot((c.X - 320) / 150.0, (c.Y - 292) / 34.0) < 1)
    c.bands(np.clip(4.4 - np.hypot((c.X - 320) / 150.0, (c.Y - 292) / 34.0) * 2.4 + (fbm(c.X, c.Y * 2, 14, 3) - .5) * 1.6, 0, 5), "moss", m, .4)
    shadow(c, 256, 300, 60, 7); shadow(c, 382, 300, 60, 7)

    def nought(q):
        """The same family, in the colour of the gap between two stars, inside a scarf that goes round forty-one times."""
        for a, b in (("fur", "night"), ("bone", "steel"), ("red", "night"), ("gold", "night"), ("pink", "violet")):
            q.ramp[q.ramp == RID[a]] = RID[b]
        for x, y, a, h, w_ in ((41, 15, 52, 14, 9), (36, 13, 32, 17, 9), (28, 11, 10, 18, 9), (19, 13, -14, 13, 8)):      # crest
            with q.at(dx=x, dy=y, rot=a):
                q.part(blob([(-w_ / 2, 3), (-w_ * .45, -h * .4), (1, -h, 1), (w_ * .5, -h * .35), (w_ / 2, 3)]), "violet", con=1.15, amb=.06)
        k = (q.ramp >= 0) & q.ras(rect(42.5, 31, 30, 40))[0]        # nobody lives in this one's satchel
        q.ramp[k & q.ras(rect(52.5, 31, 30, 40) | rect(42.5, 50, 30, 20))[0]] = -1; q.fix[k] = False
        q.part(blob([(40, 32), (50, 30, 1), (51, 34), (56, 38, 1), (51, 41), (54, 47, 1), (47, 50), (40, 48)]), "night", lo=1, hi=3, amb=-.12, tex=fur(.25, 1, 2), line=None)
        q.part(ell(41, 36.5, 3, 1.8), "violet", flat=4, line=None, shadow=0)
        q.part(ell(33, 29.5, 5.6, 5.6), "stone", flat=0, line=None, shadow=0); q.part(ell(9, 29, 3.4, 5), "stone", flat=0, line=None, shadow=0)
        q.stamp(30, 26, ["...w...", "...w...", "..www..", "wwwwwww", "..www..", "...w...", "...w..."]); q.stamp(7, 27, ["..w..", ".www.", "wwwww", ".www.", "..w.."])
        q.part(blob([(38, 46), (48, 43), (57, 50), (60, 63, 1), (54, 60), (49, 64, 1), (41, 60)]), "red", con=1.1)       # the end of it, over the shoulder
        for y in (48, 53, 58):
            q.line([(42, y + 1), (50, y - 1), (58, y)], "bone", 5, over=True, w=1)
        for y, a, b, w_ in ((60, 13, 43, 3), (55.5, 11, 44, 3.6), (50.5, 12, 46, 3.8)):       # and round, and round
            q.part(limb([(a, y - 2, w_ * .8), ((a + b) / 2, y + 1.5, w_), (b, y - 3, w_ * .9)]), "red", con=1.15)
            for x in range(int(a) + 3, int(b), 8):
                q.line([(x, y - 2.4), (x - 1, y + 3.4)], "bone", 5, over=True)

    def tw(p):
        p.empty = True

    def tn(p):
        p.empty, p.extra = True, nought
    for x, f in ((384, figure("hyrax", right=False, bare=True, tweak=tn)), (254, figure("hyrax", mood="laugh", tweak=tw))):
        f.fix |= f.ramp >= 0        # lit as they are
        put(c, f, x, 300)


# ------------------------------------------------------------------ KITE: the chart, redrawn
def _ink(cid, anim="idle", i=0, right=None, scale=1.0, ink="fur", **k):
    """A pen-and-wash portrait: the sprite's own light, in three weights of brown ink on paper."""
    f = small(cid, anim, i, right, scale, **k)
    m = f.ramp >= 0
    L = f.lev.copy()
    nb = _sh(f.ramp, 1, 0, -1) != f.ramp
    edge = m & (nb | ~_sh(m, 0, 1) | ~_sh(m, -1, 0) | ~_sh(m, 0, -1))
    hat = ((f.X + f.Y) % 3 == 0)
    out = Canvas(f.w, f.h)
    out.fill(m, "bone", 4)
    out.fill(m & (L <= 2) & hat, ink, 4)
    out.fill(m & (L <= 1), ink, 4); out.fill(m & (L <= 1) & hat, ink, 3)
    out.fill(m & edge & (L <= 2), ink, 3)
    out.fill(m & (L == 0), ink, 2)
    dark = m & (f.ramp == RID["stone"]) & (L <= 1); out.fill(dark, ink, 1)
    return out


@bg
def ending_ptero():
    """The chart, by hand, with everybody on it."""
    c = new()
    r = random.Random(12)
    # desk
    c.bands(np.clip(2.0 + (fbm(c.X * .25, c.Y * 3, 16, 5) - .5) * 2.4, 0, 4), "fur", None, .3)
    for y in (0, 118, 236):
        c.fill(c.Y == y, "fur", 0); c.fill(c.Y == y + 1, "fur", 3)
    # parchment, deckle-edged, curling at the corners
    X0, Y0, X1, Y1 = 16, 10, 620, 350
    ex = (noise(c.Y, 0 * c.Y, 9, 3) - .5) * 5 + (noise(c.Y, 0 * c.Y, 3, 7) - .5) * 3
    ey = (noise(c.X, 0 * c.X, 11, 4) - .5) * 5 + (noise(c.X, 0 * c.X, 3, 8) - .5) * 3
    pm = (c.X > X0 + ex) & (c.X < X1 + ex) & (c.Y > Y0 + ey) & (c.Y < Y1 + ey)
    sm = _sh(pm, 5, 6) & ~pm; c.lev[sm] = np.maximum(c.lev[sm] - 2, 0)
    e = np.minimum(np.minimum(c.X - X0, X1 - c.X) / 1.0, np.minimum(c.Y - Y0, Y1 - c.Y) / .8)
    v = 4.35 - np.clip(1.6 - e / 15.0, 0, 1.6) + (fbm(c.X, c.Y, 60, 9) - .5) * 1.5
    c.bands(np.clip(v, 2, 4.6), "bone", pm, .5)
    c.fill(pm & (~_sh(pm, 0, 1) | ~_sh(pm, 1, 0)), "bone", 5); c.fill(pm & (~_sh(pm, 0, -1) | ~_sh(pm, -1, 0)), "bone", 1)
    for x in (218, 420):       # folds
        c.lev[pm & (c.X == x)] -= 1; c.lev[pm & (c.X == x + 1)] = 5
    c.lev[pm & (c.Y == 180)] -= 1
    # ruled border, not entirely straight
    for o, l in ((14, 3), (17, 4)):
        for a, b in (((X0 + o, Y0 + o), (X1 - o, Y0 + o)), ((X1 - o, Y0 + o), (X1 - o, Y1 - o)), ((X1 - o, Y1 - o), (X0 + o, Y1 - o)), ((X0 + o, Y1 - o), (X0 + o, Y0 + o))):
            q = [(a[0] + (b[0] - a[0]) * t / 8 + r.uniform(-.8, .8), a[1] + (b[1] - a[1]) * t / 8 + r.uniform(-.8, .8)) for t in range(9)]
            c.line(q, "fur", l, smooth=True)
    # the tree: one trunk, everybody on it. Kite's branch is in the middle, and still wet.
    br = lambda pts, rp="fur", lo=2, hi=4: c.part(limb(pts, n=10), rp, lo=lo, hi=hi, line="full", shadow=0, con=1.1, tex=bark(.28, 3, 2))
    T = (246, 326)
    br([(T[0] + 18, 332, 7), (T[0] + 44, 338, 2)]); br([(T[0] - 18, 332, 7), (T[0] - 46, 338, 2)])
    limbs = [
        ([(246, 286, 10), (180, 262, 6.5), (120, 270, 4), (92, 262, 2.4)]),
        ([(246, 250, 10), (300, 232, 6.5), (356, 238, 4), (392, 226, 2.4)]),
        ([(240, 222, 8), (176, 186, 5.4), (112, 180, 3.6), (88, 166, 2)]),
        ([(236, 178, 7), (182, 122, 4.6), (130, 100, 3), (98, 92, 1.8)]),
        ([(246, 170, 7), (238, 110, 4.6), (236, 90, 2)]),
    ]
    for q in limbs:
        br(q)
    br([(T[0], T[1] + 12, 17), (244, 292, 13), (250, 240, 11), (240, 196, 9), (248, 164, 6)])
    br([(247, 198, 8), (300, 160, 5.6), (344, 134, 4), (362, 112, 2)], "plum", 2, 4)
    leaves = ((206, 268), (160, 258), (270, 238), (330, 228), (205, 196), (150, 178), (212, 146), (160, 106), (234, 128), (252, 120), (286, 164), (322, 142), (280, 176), (306, 150))
    for k, (x, y) in enumerate(leaves):
        a = -90 + r.uniform(-70, 70); t = math.radians(a)
        rp = "plum" if k >= 10 else ("fern", "moss", "fern")[k % 3]
        c.part(limb([(x, y, .8), (x + math.cos(t) * 5, y + math.sin(t) * 5, 2.3), (x + math.cos(t) * 10, y + math.sin(t) * 10, .6)]), rp, lo=3, line=None, shadow=0)
    # everybody, in roundels
    folk = (("dino", 74, 240, 33, "clay"), ("hyrax", 74, 148, 30, "gold"), ("seal", 142, 224, 0, "blue"), ("mammoth", 414, 206, 42, "teal"), ("ptero", 366, 84, 42, "plum"),
            ("void_hyrax", 236, 62, 36, "violet"), ("compy", 84, 74, 28, "fern"), ("lost_cub", 156, 62, 28, "russet"))
    S = c.ramp.copy()
    for cid, x, y, R, rp in folk:
        if not R:
            continue
        ring = c.ras(ell(x, y, R + 3, R + 3))[0]; inn = c.ras(ell(x, y, R, R))[0]
        c.fill(ring, "fur", 2); c.fill(c.ras(ell(x, y, R + 2, R + 2))[0], rp, 4); c.fill(inn, "fur", 2); c.fill(c.ras(ell(x, y, R - 1, R - 1))[0], "bone", 5)
        wash = c.ras(ell(x, y, R - 1, R - 1))[0]
        c.fill(wash & (fbm(c.X, c.Y, 12, int(x)) + (c.Y - y) / R * .25 > .52), rp, 5); c.fill(wash & (fbm(c.X, c.Y, 12, int(x)) + (c.Y - y) / R * .25 > .7) & (bayer(c) > .5), rp, 4)
        five = cid in ("dino", "hyrax", "mammoth", "ptero")
        right = cid not in ("ptero", "mammoth", "void_hyrax")
        f = _ink(cid, right=right, scale=.74 if cid == "void_hyrax" else 1.0, ink="plum" if cid == "ptero" else "fur", empty=cid not in ("ptero", "hyrax"), mood="laugh" if cid == "mammoth" else "")
        ys, xs = np.where(f.ramp >= 0); cx, y1 = (xs.min() + xs.max()) // 2, ys.max()
        t = Canvas(W, H)
        if five:        # a face in the ring, and the hat well out of it
            t.blit(f, x - f.w // 2 + (-3 if right else 3), y + R + 5 - f.h)
        else:
            t.blit(f, x - cx, y + int(R * .8) - y1)
        k_ = (t.ramp >= 0) & (wash | (five & (c.Y < y)))
        c.ramp[k_] = t.ramp[k_]; c.lev[k_] = t.lev[k_]
    # the rest of the family, small, in the margins and between the branches
    for cid, x, y, right in (("seal", 150, 336, True), ("mossback", 566, 200, False), ("marsh_heron", 472, 146, False), ("lava_slimelet", 318, 322, False)):
        f = _ink(cid, right=right)
        ys, xs = np.where(f.ramp >= 0)
        c.blit(f, x - (xs.min() + xs.max()) // 2, y - ys.max())
    # Kite, ten times over, by ten different hands: everybody has put them next to themselves
    def doodle(x, y, rp, m=1, crest=1.0, wings=1, spoon=False):
        L = lambda q, l=3: c.line([(x + m * a, y + b) for a, b in q], rp, l)
        L([(-3, -3), (-13 * crest, -10 * crest), (-4, 2)]) if crest else None
        L([(-2, -4), (2, -4), (4, -2), (4, 2), (2, 4), (-2, 4), (-4, 2), (-4, -2), (-2, -4)])
        L([(4, -1), (13, 2), (4, 3)]); c.px(x + m, y - 1, rp, 1); c.px(x + m, y, rp, 1)
        L([(0, 5), (0, 13)]); L([(-3, 17), (0, 13), (3, 17)])
        for k in range(wings):
            for a in (-1, 1):
                L([(0, 7 + k * 3), (a * 8, 4 + k * 4), (a * 12, 11 + k * 4), (a * 7, 9 + k * 3), (a * 4, 12 + k * 2), (0, 10 + k * 2)])
        if spoon:
            L([(12, 11), (12, 2)]); c.part(ell(x + m * 12, y - 2, 2.4, 3.2), rp, flat=3, line=None, shadow=0)
    for a in ((130, 216, "red"), (134, 128, "gold", 1, 1.3), (286, 112, "russet"), (122, 32, "fern", 1, .8, 2), (294, 44, "violet", -1), (208, 298, "blue", 1, 1, 1, True),
              (76, 312, "moss", 1, .7), (478, 206, "teal", -1, 1.3), (514, 136, "clay", -1), (354, 300, "ember", -1, 0)):
        doodle(*a)
    # captions nobody can read but Kite
    for x, y, w_ in ((52, 280, 44), (54, 184, 38), (66, 108, 36), (138, 96, 36), (392, 254, 48), (214, 104, 42), (150, 344, 50), (300, 338, 56)):
        xx = x
        while xx < x + w_:
            n = r.randint(3, 8)
            for k in range(n):
                c.px(xx + k, y + (k * 7 + r.randint(0, 1)) % 3 - 1, "fur", 2)
            xx += n + 3
    # a ring left empty, for whoever comes up the path next
    for k in range(20):
        t = math.radians(k * 18)
        if k % 2:
            c.line([(396 + math.cos(t) * 23, 290 + math.sin(t) * 23), (396 + math.cos(t + .22) * 23, 290 + math.sin(t + .22) * 23)], "plum", 3, w=2)
    # compass rose
    for k in range(8):
        t = math.radians(k * 45); L = 22 if k % 2 == 0 else 13
        a, b = (562 + math.cos(t) * L, 82 + math.sin(t) * L), (562 + math.cos(t + .5) * 5, 82 + math.sin(t + .5) * 5)
        c.part(poly([(562, 82), b, a]), "red" if k == 6 else "fur", flat=3, line=None, shadow=0); c.part(poly([(562, 82), (562 + math.cos(t - .5) * 5, 82 + math.sin(t - .5) * 5), a]), "fur", flat=2, line=None, shadow=0)
    # what is on the desk: the spoon (hers again, lent back), ink, a button nobody claimed
    def spoon(q):
        q.part(limb([(10, 60, 2), (30, 30, 1.8), (40, 18, 2)]), "steel", con=1.2); q.part(ell(46, 10, 7, 10, 34), "steel", con=1.2, amb=.1); q.part(ell(46, 10, 4.6, 7.4, 34), "steel", lo=2, hi=4, amb=-.1, line=None, shadow=0); q.line([(43, 6), (47, 3)], "steel", 5)
    q = P(64, 70); spoon(q); q.finish(); shadow(c, 40, 36, 26, 24); c.blit(q, 4, -4)
    shadow(c, 616, 338, 26, 9); q = P(64, 60)
    q.part(blob([(14, 56), (10, 40), (18, 28), (44, 28), (52, 40), (48, 56)]), "blue", con=1.2, amb=-.1); q.part(rect(22, 18, 18, 12), "blue", con=1.2); q.part(ell(31, 18, 11, 3.4), "blue", amb=.15); q.part(ell(31, 18, 7, 2), "plum", flat=1, line=None); q.line([(17, 38), (17, 48)], "blue", 5); q.finish(); c.blit(q, 586, 284)
    for x, y, rp in ((440, 336, "red"), (424, 322, "teal")):
        shadow(c, x + 1, y + 3, 9, 4); c.part(ell(x, y, 6, 5), rp, con=1.1, line="full"); c.px(x - 2, y, rp, 0); c.px(x + 1, y, rp, 0)
    # Kite, with the pen that was given to them, finding out where they are
    from creatures.heroes_small import pen

    def quill(q):
        with q.at(rot=-66):
            pen(q)

    def tw(p):
        p.hold, p.nod = quill, -3
    f = figure("ptero", right=False, mood="soft", tweak=tw)
    shadow(c, 534, 350, 62, 9)
    put(c, f, 534, 352)
    vignette(c, .8)
    return c


# ------------------------------------------------------------------ HILDA: she laughs
@bg
def ending_mammoth():
    """On a hill, in the wind, without her hat. She left it off on purpose."""
    c = new()
    r = random.Random(8)
    d = np.hypot((c.X - 90) / 330.0, (c.Y - 36) / 200.0)
    v = np.maximum(1.6 + c.Y / 80.0, 5.7 - d * 4.2) + (fbm(c.X * .3, c.Y * 1.4, 60, 3) - .5) * .9
    c.bands(np.clip(v, 1, 5), "blue", c.Y < 300, .45)

    def cloud(x, y, w_, seed, lo=2, amb=0.0):
        q = random.Random(seed)
        o = P(int(w_ * 1.3) + 30, int(w_ * .7) + 24); X, Y = o.w / 2, o.h - 6
        for i in range(17):
            t = q.uniform(-1, 1); R = w_ * (.09 + .15 * (1 - abs(t)) * q.uniform(.6, 1.1))
            o.part(ell(X + t * w_ * .5, Y - R * .8 - (1 - t * t) * w_ * .16 * q.random(), R, R * .9), "a2snow", lo=lo, amb=amb + .06, line=None, shadow=0, con=1.1)
        o.ramp[(o.Y > Y - 1)] = -1
        c.blit(o, x - X, y - Y)
    cloud(108, 150, 150, 3); cloud(560, 118, 190, 5); cloud(330, 176, 110, 9, 3); cloud(470, 196, 150, 12, 3); cloud(24, 200, 130, 14, 3); cloud(250, 62, 90, 21, 3)
    # the whole world behind her: ice, then green, then the mountain with nothing on top
    BG.spine(c, 470, 236, 96, 138, "a2far", 1, 3)
    ridge(c, "a2far", 218, 12, 60, 4, 2, jag=1.0)
    ridge(c, "a1far", 232, 11, 80, 6, 2)
    ridge(c, "a1mid", 248, 10, 60, 7, 3, tex=lambda X, Y: (noise(X, Y, 4, 2) > .6).astype(int))
    haze(c, "a2snow", 206, 250, 4, .4, 3)
    # the hill
    x = np.arange(W)
    hy = 286 - 46 * np.exp(-((x - 360) / 210.0) ** 2) + (noise(x, 0 * x, 40, 5) - .5) * 5
    m = c.Y >= hy[None, :]
    z = c.Y - hy[None, :]
    n = fbm(c.X * .7 + z * .4, c.Y * 1.6, 15, 6)
    c.bands(np.clip(4.3 - z / 34.0 + (n - .5) * 2.6 - np.clip((c.X - 330) / 400.0, 0, 1), 0, 5), "fern", m, .4)
    c.fill(m & (z < 2), "fern", 5)
    # wind combs the grass
    for k in range(900):
        x0 = r.randint(-6, W); y0 = int(hy[min(max(x0, 0), W - 1)]) + int(r.random() ** 1.5 * 100) - 1
        L = 3 + (y0 - 240) // 16; lv = r.choice((2, 3, 4, 5)) - (y0 > 310)
        for j in range(L):
            c.px(x0 + (j * j) // (L + 1) + j // 2, y0 - j, "fern", max(0, min(5, lv + (j > L * .6))))
    c.fix[c.ramp == RID["fern"]] = False
    for k in range(240):
        x0 = r.randint(0, W - 4); y0 = int(hy[x0]) + 4 + int(r.random() ** 1.1 * 90)
        rp = r.choice(("bone", "bone", "gold", "pink", "violet", "red")); S = [".a.", "aba", ".a."] if y0 < 308 else [".aa.", "abba", "abba", ".aa."]
        c.line([(x0 + 1, y0 + 2), (x0, y0 + 6)], "fern", 1); c.stamp(x0, y0, S, keys={"a": (rp, 5 if rp == "bone" else 4), "b": ("gold", 4 if rp != "gold" else 5)})
    # somebody old, some way down the slope, minding the memories
    q = P(80, 50)
    q.part(limb([(18, 36, 4), (10, 28, 4), (6, 24, 4.4)]), "moss", amb=.05); q.part(blob([(14, 42), (20, 24), (38, 14), (56, 22), (64, 40), (40, 45)]), "a7near", tex=rock(9, .3, .2, 3), con=1.05); q.part(limb([(24, 42, 3.6), (23, 47, 3)], smooth=False), "moss"); q.part(limb([(54, 42, 3.6), (55, 47, 3)], smooth=False), "moss"); q.stamp(4, 23, ["k.k", ".k."]); q.part(blob([(30, 18), (36, 8, 1), (44, 12), (46, 18)]), "fern", con=1.1)
    q.finish(); shadow(c, 158, 282, 34, 5); c.blit(q, 120, 236)
    # Hilda
    shadow(c, 340, 266, 72, 9)

    def tw(p):
        p.empty, p.nod, p.mouth, p.extra = True, 9, 1.0, roar

    def roar(q):        # it begins somewhere down by the feet
        q.part(blob([(23, 40), (32, 38.5), (37, 37, 1), (35, 45), (28, 49), (22, 47)]), "pink", hi=2, lo=1, amb=-.1)
        q.part(ell(28.5, 46, 4.6, 2.2, -14), "pink", flat=3, line=None, shadow=0)
        q.part(limb([(23, 39, 2.6), (22, 44.5, 2.5), (19, 47.5, 2), (15, 48, 1)]), "bone", con=1.15, amb=.1)
        q.part(ell(39.5, 35.5, 3, 1.8), "pink", flat=4, line=None, shadow=0)
        q.stamp(38, 27, [".U", "Uw", "UU"])
    put(c, figure("mammoth", "cast", 1, mood="laugh", bare=True, tweak=tw), 336, 268)
    # nine hundred geese put up their heads; some of them are here
    for k in range(46):
        x0 = r.randint(6, W - 14); y0 = int(hy[x0]) + 12 + int(r.random() ** .8 * 74)
        if abs(x0 - 336) < 84 and y0 < 286 or abs(x0 - 158) < 44 and y0 < 296:
            continue
        g = ["..oww...", "...ww...", "...ww...", "...wwww.", "...wwwwW", "...bWWb.", "....o.o."] if y0 > 304 else [".ow..", "..w..", "..www", "..bW."]
        c.stamp(x0, y0 - len(g), g if x0 > 336 else [q[::-1] for q in g])
    # the hat, getting away
    from creatures.base import Big, Pose
    from creatures.heroes import bobble
    q = Big(170, 130)
    with q.at(sx=2):
        with q.at(dx=10, dy=22, rot=27, cx=32, cy=8):
            bobble(q, Pose(), "teal", "bone")
    q.finish(); c.blit(q, 484, 40)
    for pts in ([(436, 150), (470, 128), (498, 128), (512, 142), (500, 152), (490, 142), (504, 118), (536, 104)], [(404, 108), (450, 88), (500, 92), (534, 84)], [(560, 170), (596, 158), (628, 164), (650, 156)], [(60, 108), (110, 96), (150, 104), (176, 98), (178, 88), (168, 88)], [(170, 214), (214, 200), (240, 206)]):
        c.line(pts, "a2snow", 5, smooth=True)
    for k in range(64):       # petals and seeds on the wind
        x0, y0 = r.randint(0, W), r.randint(60, 300); rp = r.choice(("bone", "pink", "gold")); c.stamp(x0, y0, r.choice((["aa", ".a"], ["a"], ["a.", "aa"], ["aaa"])), keys={"a": (rp, 5 if rp == "bone" else 4)})
    for x0, y0, rp in ((214, 172, "gold"), (268, 214, "pink"), (470, 230, "violet"), (520, 206, "gold")):       # butterflies
        c.stamp(x0, y0, ["aa...aa", "abakaba", ".aakaa.", "..aka.."], keys={"a": (rp, 4), "b": (rp, 5)})
    vignette(c, .7, top=False)
    for x0, y0, s_ in ((-4, 384, 60), (640, 382, 66), (590, 392, 44)):
        o = fern("fern", s_, 1, x0 + 90); c.blit(o, x0 - o.w / 2, y0 - o.h)
    return c


# ------------------------------------------------------------------ MORNING: all of them
def ramp_sky(c, v, stops, within=None, dith=.8):
    """Paint a 0..n field through a list of (ramp, level) stops, dithered between neighbours."""
    i = np.clip(np.floor(v + .5 + (bayer(c) - .47) * dith), 0, len(stops) - 1).astype(int)
    m = np.ones(i.shape, bool) if within is None else within
    R, L = np.array([RID[s[0]] for s in stops]), np.array([s[1] for s in stops])
    c.ramp[m], c.lev[m] = R[i[m]], L[i[m]]
    return i


DAWN = [("bone", 5), ("gold", 5), ("ember", 5), ("a7sky", 4), ("clay", 5), ("clay", 4), ("pink", 4), ("pink", 4), ("pink", 3), ("plum", 3), ("violet", 3), ("violet", 2), ("a4sky", 3), ("a4sky", 2), ("a4sky", 1)]


def backlit(c, side=0, lev=4):
    """Everyone is between us and the sun: shadowed bodies, and gold along every edge it can reach. side: -1/1 where the sun is, 0 above."""
    m = c.ramp >= 0
    sh = m & ~c.fix
    c.lev[sh] = np.maximum(c.lev[sh] - 1, 0)
    top = m & ~_sh(m, 0, 1)
    flank = m & ~_sh(m, -side, 0) if side else np.zeros(m.shape, bool)
    c.ramp[top | flank], c.lev[top | flank] = RID["gold"], 5
    e2 = m & ~(top | flank) & (_sh(top, 0, 1) | (_sh(flank, -side, 0) if side else False))
    c.ramp[e2], c.lev[e2] = RID["ember"], lev
    e3 = m & ~(top | flank | e2) & (_sh(e2, 0, 1) | (_sh(e2, -side, 0) if side else False)) & ~c.fix
    c.lev[e3] = np.minimum(c.lev[e3] + 1, 4)
    return c


def back_hilda():
    c = P(150, 176)
    X, T = 74, fur(.22, 0, 3, 5, 6)
    c.part(blob([(14, 174), (8, 140), (20, 100), (46, 76), (102, 76), (128, 100), (140, 140), (134, 174)]), "russet", tex=T, tuft=5, tdir=(0, 1))
    j = c.part(blob([(10, 144), (20, 100), (46, 74), (102, 74), (128, 100), (138, 144), (110, 152), (74, 155), (38, 152)]), "teal", tex=bark(.06, 4))
    for x in range(20, 134, 12):
        y = 124 + 5 * (1 - ((x - X) / 60.0) ** 2)
        c.mark(poly([(x - 4, y), (x, y - 5), (x + 4, y), (x, y + 5)]) - poly([(x - 1.6, y), (x, y - 2), (x + 1.6, y), (x, y + 2)]), "bone", within=j)
    for y in (112, 137):
        c.mark(limb([(8, y - 2, 1.2), (X, y + 6, 1.2), (140, y - 2, 1.2)]), "bone", within=j)
    h = c.part(limb([(9, 144, 4.6), (38, 152, 5), (74, 155, 5), (110, 152, 5), (139, 144, 4.6)]), "teal", con=1.1, amb=.06)
    for x in range(8, 142, 4):
        c.mark(rect(x, 134, 1.4, 30), None, d=-1, within=h)
    c.part(limb([(74, 158, 4), (78, 166, 3), (76, 174, 3)]), "russet", tuft=4, tdir=(0, 1), amb=.08)
    c.part(limb([(44, 84, 4), (74, 91, 4.6), (104, 84, 4)]), "red", con=1.2)       # ribbon
    for s in (-1, 1):
        c.part(limb([(X + s * 28, 80, 5), (X + s * 46, 92, 4.4), (X + s * 62, 88, 3), (X + s * 66, 76, 1)]), "bone", con=1.15, amb=.12)
    c.part(blob([(40, 80), (38, 48), (54, 30), (94, 30), (110, 48), (108, 80), (74, 90)]), "russet", tex=T, tuft=3, tdir=(0, 1), amb=.04)
    for s in (-1, 1):
        c.part(blob([(X + s * 32, 42), (X + s * 50, 42), (X + s * 60, 60), (X + s * 52, 80), (X + s * 36, 74)]), "russet", tex=T, tuft=4, tdir=(0, 1), amb=.1)
    c.part(blob([(46, 40), (52, 16), (74, 7), (96, 16), (102, 40), (74, 45)]), "teal", con=1.1, tex=bark(.1, 4), amb=.04)
    h = c.part(limb([(44, 41, 5), (60, 46, 5.4), (88, 46, 5.4), (104, 41, 5)]), "teal", con=1.1, amb=.14)
    for x in range(42, 110, 5):
        c.mark(rect(x, 34, 1.6, 20), None, d=-1, within=h)
    c.part(ell(74, 5, 9, 8), "bone", tex=fur(.14, 1, 1, 3, 3), tuft=1, amb=.3)
    return c.finish()


def back_rexa():
    c = P(150, 140)
    R, T = "clay", scales(.12)
    c.part(blob([(46, 136), (44, 106), (56, 84), (76, 78), (94, 86), (106, 108), (104, 136)]), R, tex=T)
    for x in (50, 98):
        c.part(blob([(x - 14, 137), (x - 12, 118), (x, 110), (x + 12, 118), (x + 15, 137)]), R, tex=T, amb=.04)
        for k in range(3):
            c.stamp(x - 10 + k * 8, 134, ["ww", "WW"])
    c.part(limb([(76, 112, 13), (80, 126, 11), (98, 132, 8), (122, 130, 5), (138, 120, 2)]), R, tex=T, amb=.05)
    for x, y in ((75, 92), (75, 101), (76, 110)):
        c.part(blob([(x - 5, y + 5), (x, y - 5, 1), (x + 5, y + 5)]), "red", con=1.1, line="sel")
    c.part(blob([(60, 34), (40, 38), (22, 42), (12, 50), (14, 58), (30, 62), (60, 66)]), R, tex=T, amb=.02)      # snout, towards the light
    c.part(blob([(56, 62), (30, 62), (18, 61), (22, 68), (40, 74), (60, 74)]), "bone", amb=-.05); c.line([(15, 59), (30, 62), (48, 63)], R, 0); c.px(18, 47, R, 0); c.px(19, 47, R, 0)
    c.part(blob([(48, 66), (44, 46), (54, 28), (76, 20), (98, 28), (108, 46), (104, 66), (76, 78)]), R, tex=T, amb=.05)      # head, from behind
    for x, y, l in ((76, 62, 9), (76, 49, 12), (76, 35, 14)):
        c.part(blob([(x - 8, y + 5), (x - 3, y - l + 3), (x, y - l, 1), (x + 3, y - l + 3), (x + 8, y + 5)]), "red", con=1.15)
    c.part(blob([(92, 78), (112, 70), (128, 74), (146, 60, 1), (142, 74), (150, 82, 1), (128, 86), (110, 84), (96, 88)]), "teal", con=1.1, amb=.04)
    c.part(limb([(46, 72, 6), (62, 82, 7), (88, 82, 7), (106, 72, 6)]), "teal", con=1.15)
    c.line([(50, 78), (64, 86), (88, 86), (102, 78)], "teal", 1, smooth=True)
    # the first of many, on the best seat in the house
    c.part(blob([(58, 26), (56, 12), (66, 4), (80, 6), (86, 16), (82, 28), (70, 31)]), "gold", con=1.1, amb=.06); c.part(blob([(62, 13), (50, 12), (46, 18), (50, 23), (62, 24)]), "gold", con=1.1, amb=.08)
    c.stamp(58, 13, ["kk", "kk"])
    c.part(blob([(54, 12, 1), (56, 0), (68, -7), (82, -1), (87, 11, 1), (80, 6, 1), (74, 12, 1), (67, 5, 1), (61, 12, 1)]), "bone", con=1.1)
    for x, y in ((63, 0), (73, -1), (80, 4)):
        c.mark(ell(x, y, 2, 1.8), "teal")
    return c


def back_marlow():
    c = P(150, 124)
    R = "steel"
    for s in (-1, 1):
        c.part(blob([(70, 104), (70 + s * 22, 106), (70 + s * 40, 116, 1), (70 + s * 26, 123), (70, 122)]), R, amb=.02); c.line([(70 + s * 12, 114), (70 + s * 28, 116)], R, 1)
    c.part(blob([(34, 116), (30, 84), (42, 56), (70, 46), (98, 56), (110, 84), (106, 116), (70, 121)]), R)
    for s in (-1, 1):
        c.part(limb([(70 + s * 34, 70, 8), (70 + s * 46, 88, 7), (70 + s * 48, 102, 4)]), R, amb=.02)
    c.part(ell(41, 40, 10, 8), "bone", amb=.05); c.part(ell(35, 36, 3, 2.4), "stone", flat=0, line=None)
    for a, b in ((22, 36), (20, 41), (24, 47)):
        c.line([(37, 41), (a, b)], "bone", 5, w=1)
    c.part(blob([(42, 36), (48, 16), (70, 7), (92, 16), (98, 36), (90, 54), (70, 60), (50, 54)]), R, amb=.05)
    c.part(blob([(46, 52, 1), (70, 60), (94, 52, 1), (106, 78), (112, 112, 1), (98, 106), (86, 113, 1), (70, 106), (54, 113, 1), (42, 106), (28, 112, 1), (34, 78)]), "red", con=1.15, tex=bark(.12, 7))
    c.part(limb([(45, 51, 3.4), (70, 60, 3.8), (95, 51, 3.4)]), "gold", con=1.2)
    return c.finish()


def back_pip():
    c = P(110, 104)
    R, T = "fur", fur(.2, 1, 3, 5, 5)
    c.part(blob([(24, 101), (18, 74), (30, 50), (52, 42), (74, 50), (86, 74), (80, 101)]), R, tex=T, tuft=3, tdir=(0, 1))
    c.part(blob([(70, 26), (90, 30), (98, 37), (92, 46), (72, 48)]), "bone", amb=.05); c.part(ell(97, 35, 3, 2.4), "stone", flat=0, line=None)
    c.part(blob([(22, 34), (26, 16), (52, 8), (78, 16), (82, 34), (72, 50), (52, 55), (32, 50)]), R, tex=T, tuft=3, tdir=(0, 1), amb=.05)
    for s in (-1, 1):
        c.part(ell(52 + s * 27, 16, 8, 8.6), R, amb=.06); c.part(ell(52 + s * 27, 17.4, 4.6, 5), "pink", hi=3, line=None, shadow=0, amb=-.1)
    c.part(blob([(38, 20), (38, 6, 1), (45, 10), (50, 0, 1), (56, 9), (64, 3, 1), (67, 20), (52, 26)]), R, tex=T, amb=.08)
    c.line([(30, 56), (52, 72), (80, 84)], "red", 2, w=3); c.line([(30, 55), (52, 71), (80, 83)], "red", 4)
    c.part(blob([(70, 72, 1), (98, 70, 1), (101, 92), (94, 100), (74, 100), (68, 92)]), "red", con=1.1); c.part(blob([(69, 71, 1), (100, 69, 1), (100, 80), (84, 86), (70, 82)]), "red", amb=.12); c.part(rect(82, 80, 5, 7), "gold", flat=4)
    return c.finish()


def back_zero():
    c = P(120, 120)
    R, T = "night", fur(.2, 1, 3, 5, 5)
    c.part(blob([(28, 117), (22, 88), (34, 64), (58, 56), (82, 64), (94, 88), (88, 117)]), R, tex=T, tuft=3, tdir=(0, 1), amb=.1)
    c.part(blob([(40, 38), (22, 42), (12, 49), (18, 58), (40, 62)]), "steel", amb=.05); c.part(ell(13, 47, 3, 2.4), "stone", flat=0, line=None)
    c.part(blob([(26, 48), (30, 30), (58, 20), (86, 30), (90, 48), (78, 64), (58, 69), (38, 64)]), R, tex=T, tuft=3, tdir=(0, 1), amb=.14)
    for s in (-1, 1):
        c.part(ell(58 + s * 28, 30, 7.6, 8.2), R, amb=.12); c.part(ell(58 + s * 28, 31.4, 4.4, 4.8), "pink", hi=3, line=None, shadow=0)
    for x, y, h, w_ in ((58, 108, 26, 15), (58, 92, 28, 17), (58, 74, 28, 18), (57, 54, 30, 18), (58, 34, 30, 17)):
        c.part(blob([(x - w_ / 2, y - 4), (x - w_ * .45, y - h * .45), (x + 2, y - h, 1), (x + w_ * .5, y - h * .4), (x + w_ / 2, y - 3), (x, y + 2)]), "violet", con=1.15, amb=.05)
    c.part(limb([(34, 63, 5), (46, 70, 5.6), (72, 70, 5.6), (84, 62, 5)]), "red", con=1.15)
    c.part(blob([(78, 66), (88, 64), (94, 86), (92, 100, 1), (86, 95), (79, 101, 1), (78, 82)]), "red", con=1.1, amb=.06)
    for x in (42, 54, 66, 77):
        c.line([(x, 65), (x - 1, 75)], "bone", 4, over=True, w=1)
    for y in (88, 92):
        c.line([(79, y), (93, y - 1)], "bone", 4)
    return c.finish()


def back_kite():
    """From behind, but turning their best side to the light, as always."""
    c = P(170, 190)
    c.M = np.array([[.9, 0, 6], [0, .9, 19], [0, 0, 1.0]])
    R, G = "plum", 188
    for x in (70, 86):
        c.part(limb([(x, 146, 6), (x + 2, 166, 4), (x, G - 3, 3.4)]), R); c.part(limb([(x, G - 3, 3), (x + 12, G - 3, 2.6)], smooth=False), R)
    c.part(blob([(56, 122), (62, 96), (78, 88), (96, 98), (100, 124), (92, 148), (64, 148)]), R, tex=fur(.1, 1, 3, 6, 6))
    for s, x0 in ((-1, 66), (1, 92)):       # wings, worn as an opera cloak
        X = lambda u: x0 + s * u
        c.part(blob([(X(-4), 94, 1), (X(14), 96), (X(24), 118), (X(30), 150), (X(36), 180, 1), (X(20), 168), (X(8), 178, 1), (X(-2), 160), (X(-12), 166, 1), (X(-8), 128)]), "pink", amb=-.06)
        c.line([(X(16), 116), (X(20), 150), (X(20), 168)], "pink", 1, over=True, w=1); c.line([(X(8), 120), (X(6), 150), (X(8), 176)], "pink", 1, over=True)
        c.part(limb([(X(-2), 95, 7), (X(16), 104, 5), (X(23), 124, 4), (X(30), 154, 3), (X(36), 181, 1.4)]), R, amb=.06)
    c.part(limb([(79, 98, 8), (80, 82, 7), (82, 70, 7)]), R)
    # head in profile, looking right
    cr = c.part(blob([(94, 40), (84, 22), (64, 12), (44, 8), (24, 4), (6, 2, 1), (6, 18), (18, 36), (38, 50), (62, 60), (84, 62)]), R, con=1.1)
    c.mark(blob([(76, 56), (56, 34), (32, 20), (4, 0), (-6, 10), (12, 40), (44, 62), (70, 68)]), "pink", within=cr); c.mark(blob([(56, 60), (34, 44), (14, 22), (4, 0), (-8, 10), (8, 40), (36, 62)]), "gold", within=cr)
    for q in ([(84, 30), (58, 18), (32, 12), (12, 5)], [(76, 44), (50, 32), (26, 18), (10, 6)]):
        c.line(q, R, 1, smooth=True, over=True)
    hd = c.part(blob([(80, 32), (92, 22), (108, 24), (118, 36), (116, 54), (102, 66), (84, 64), (76, 50)]), R, amb=.06)
    c.mark(blob([(88, 62), (104, 56), (120, 52), (120, 72), (90, 74)]), "bone", within=hd)
    c.part(blob([(112, 32), (126, 40), (146, 50), (166, 64, 1), (142, 64), (122, 64), (110, 62), (107, 46)]), "gold", con=1.15, amb=.05); c.part(blob([(108, 62), (124, 65), (150, 67, 1), (130, 72), (112, 71)]), "gold", amb=-.1)
    c.line([(160, 64), (142, 64), (122, 64), (110, 61), (104, 56)], "gold", 0); c.line([(128, 45), (134, 47)], "gold", 0)
    c.stamp(100, 38, ["..kkkk..", ".kkkkkk.", "kk....kk", "k.......", "........"])        # eyes closed; warm on the lids
    c.line([(80, 32), (94, 24), (110, 28)], "fur", 1, w=4); c.part(ell(112, 24, 8, 8), "gold", con=1.3); c.part(ell(112, 24, 5.2, 5), "teal", flat=3, line=None, shadow=0); c.stamp(109, 20, [".CC.", "CCc.", "Cc..", "...t"])
    c.part(blob([(74, 80), (60, 84), (44, 78), (30, 86), (14, 78, 1), (22, 92), (10, 100, 1), (36, 98), (56, 96), (72, 94)]), "bone", con=1.1)
    c.part(limb([(68, 84, 5), (82, 90, 6), (96, 84, 5)]), "bone", con=1.15, amb=.04)
    return c


@bg
def ending_morning():
    """The first new sunrise, and everybody up for it."""
    c = new()
    r = random.Random(66)
    SX, SY, HZ = 336, 196, 206
    dx, dy = (c.X - SX), (c.Y - SY)
    n = fbm(c.X * .25, c.Y * 1.5, 40, 17, 4)
    rad = np.hypot(dx / 1.7, dy)
    v = rad / 17.5 + np.maximum(0, HZ - c.Y) / 46.0 + (fbm(c.X * .3, c.Y * 1.1, 70, 5) - .5) * 2.0 - .4
    ang = np.arctan2(dy, dx)
    ray = noise(ang * 60 + 400, 0 * ang, 4.2, 9) + .35 * noise(ang * 60 + 90, 0 * ang, 1.7, 3)
    v = v - np.clip((ray - .72) * 5.0, 0, 1.5) * np.clip(rad / 60.0, 0, 1)
    # clouds: lit from underneath
    cl = fbm(c.X * .2, c.Y * 1.35, 34, 31, 4) + .08 * np.exp(-((c.Y - 84) / 46.0) ** 2) - .5 * np.exp(-(rad / 46.0) ** 2)
    up = fbm(c.X * .2, (c.Y + 5) * 1.35, 34, 31, 4) + .08 * np.exp(-((c.Y + 5 - 84) / 46.0) ** 2) - .5 * np.exp(-(rad / 46.0) ** 2)
    m = cl > .585
    v = np.where(m, v + 1.5 - np.clip((cl - up) * 46, -1.2, 4.6), v)
    ramp_sky(c, v, DAWN, c.Y < HZ)
    for k in range(170):       # the last of the night
        x, y = r.randint(0, W - 1), int(r.random() ** 1.7 * 90)
        if c.ramp[y, x] in (RID["a4sky"], RID["violet"]) and not m[y, x]:
            c.px(x, y, "bone", r.choice((4, 5)))
            if k % 11 == 0:
                for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    c.px(x + a, y + b, "a4glow", 3)
    # the sun, new
    for R, l, rp in ((43, 5, "ember"), (38, 5, "gold"), (33, 5, "bone")):
        k_ = c.ras(ell(SX, SY, R, R))[0] & (c.Y < HZ); c.fill(k_, rp, l); c.fix[k_] = True
    # sea
    s_ = (c.Y >= HZ) & (c.Y < 300)
    z = np.maximum(c.Y - HZ, 0) + 1.0
    wv = noise(c.X / (1 + z * .05), c.Y * (3.0 - np.minimum(z / 40, 1.8)), 7, 5)
    ramp_sky(c, 5.2 + np.abs(dx) / 62.0 + z / 26.0 + (wv - .5) * 5.0, DAWN[1:11] + [("violet", 2), ("a4sky", 3)], s_, .4)
    path = s_ & (np.abs(dx) < 34 + z * .5) & (noise(c.X * .4, c.Y * 3, 5, 9) > .40 + np.abs(dx) / (34 + z * .5) * .32)
    c.fill(path, "gold", 5); c.fill(path & (np.abs(dx) < 16 + z * .2), "bone", 5)
    c.fill(c.Y == HZ, "gold", 5)
    # every country they climbed through, small and gold-edged
    def land(pts, rp, lv, seed, jag=0.0, tex=None):
        xs = np.arange(W); ys = np.interp(xs, [q[0] for q in pts], [q[1] for q in pts], left=999, right=999) - (noise(xs, 0 * xs, 6, seed) - .5) * 5 - (np.abs((xs + 5 * noise(xs, 0 * xs, 9, seed)) % 11 - 5.5) - 2.7) * jag
        base = [q[2] for q in pts]; yb = np.interp(xs, [q[0] for q in pts], base, left=-1, right=-1)
        m = (c.Y >= ys[None, :]) & (c.Y < yb[None, :])
        c.fill(m, rp, lv)
        sl = np.gradient(ys); d_ = np.sign(SX - xs)
        e = m & (c.Y - ys[None, :] < 1.2 + 1.6 * ((sl * d_)[None, :] > -.1)); c.fill(e, "ember", 5)
        e2 = m & ~e & (c.Y - ys[None, :] < 5) & (bayer(c) > .5); c.lev[e2] = np.minimum(c.lev[e2] + 1, 5)
        w_ = (c.Y >= yb[None, :]) & (c.Y < yb[None, :] + 1); c.fill(w_, "gold", 5)
        return ys
    land([(-4, 172, 216), (26, 158, 217), (52, 176, 218), (74, 164, 219), (104, 190, 220), (146, 200, 220), (184, 212, 220)], "a2far", 1, 3, 1.4)       # the Floe
    land([(470, 214, 220), (506, 200, 221), (536, 184, 222), (560, 162, 222), (574, 160, 222), (590, 170, 222), (612, 194, 222), (644, 200, 222)], "a3far", 1, 8, .3)       # the volcano, only smoking
    for x, y, R in ((567, 153, 2), (564, 146, 3), (558, 137, 3.6), (549, 127, 4.6), (537, 118, 4)):       # only smoking
        c.part(ell(x, y, R * 1.5, R), "plum", flat=3, line=None, shadow=0); c.part(ell(x - R * .5, y + R * .5, R, R * .6), "pink", flat=4, line=None, shadow=0)
    land([(-4, 214, 240), (40, 206, 241), (92, 214, 242), (150, 210, 243), (206, 224, 242), (240, 236, 242)], "a1mid", 1, 5, .4)       # jungle
    ys = land([(424, 238, 246), (470, 226, 247), (520, 220, 248), (580, 212, 249), (644, 208, 250)], "a7mid", 1, 9)       # the boneyard
    for x0 in range(500, 600, 13):
        h_ = 15 - abs(x0 - 546) * .16; yb = 224 - (x0 - 500) * .1
        c.line([(x0, yb), (x0 - 4, yb - h_ * .6), (x0 + 1, yb - h_)], "a7near", 1, smooth=True, w=2)
    for k in range(26):       # jungle crowns
        x = r.randint(0, 200); y = 212 + abs(x - 70) * .06 + r.randint(0, 10); c.part(ell(x, y, r.randint(4, 8), 3), "a1mid", flat=r.choice((0, 1)), line=None, shadow=0); c.line([(x - 3, y - 3), (x + 4, y - 3)], "ember", 4)
    # a sea of cloud between them and the world
    for y0, l0, amp, sd, st in ((250, 6.2, 8, 4, 0), (264, 7.4, 9, 7, 0), (280, 9.0, 10, 12, 0)):
        xs = np.arange(W); q = 0
        for k, sc in ((1.0, 34), (.5, 15)):
            u = noise(xs, 0 * xs, sc, sd + int(sc)); q = q + k * np.abs(u - .5) * 2
        hy = y0 + (q - .55) * amp * 1.6
        m2 = c.Y >= hy[None, :]; z2 = c.Y - hy[None, :]
        ramp_sky(c, l0 - 5.0 + np.clip(z2 / 5.0, 0, 3.4) + np.abs(dx) / 150.0 + (fbm(c.X * .6, c.Y * 1.6, 14, sd) - .5) * 2.0, DAWN[1:13], m2, .7)
        c.fill(m2 & (z2 < 1.3), "gold" if y0 < 270 else "ember", 5)
    # the summit
    xs = np.arange(W)
    top = 304 + (noise(xs, 0 * xs, 26, 41) - .5) * 5 + np.maximum(0, np.abs(xs - 330) - 270) * .5
    m = c.Y >= top[None, :]
    base = c.part(mask(m), "a4far", lo=0, hi=3, tex=rock(26, .4, .22, 5), line=None, amb=-.05)
    c.lev[m & (c.Y > 330)] = np.maximum(c.lev[m & (c.Y > 330)] - 1, 0)
    e = m & (c.Y < top[None, :] + 2); c.fill(e, "ember", 5); e = m & (c.Y >= top[None, :] + 2) & (c.Y < top[None, :] + 4); c.fill(e, "clay", 4)
    # light pours over the edge between them
    px_ = SX + (c.X - SX) / np.maximum(1e-3, (c.Y - SY) / 108.0)
    lit = m & (noise(px_, 0 * px_, 18, 13) > .45) & (c.Y - top[None, :] < 40)
    fade = 1 - (c.Y - top[None, :]) / 40.0
    k_ = lit & (fade > bayer(c)); c.ramp[k_] = RID["clay"]; c.lev[k_] = np.clip(1 + (fade[k_] * 2.4).astype(int), 1, 3)
    who = ((back_kite, 86, 1), (back_hilda, 206, 1), (back_pip, 288, 1), (back_rexa, 426, -1), (back_marlow, 520, -1), (back_zero, 594, -1))
    G = 322
    for f, x, s in who:       # long shadows, coming this way
        wd = {back_hilda: 60, back_kite: 26, back_pip: 34, back_zero: 34}.get(f, 42)
        for y in range(G - 8, H):
            t = (y - SY) / (G - SY); a, b = SX + (x - wd - SX) * t, SX + (x + wd - SX) * t
            a, b = int(max(a, 0)), int(min(b, W))
            if b > a:
                c.ramp[y, a:b] = RID["a4near"]; c.lev[y, a:b] = np.clip(c.lev[y, a:b], 1, 3) - (y > 346)
    for f, x, s in who:
        o = f()
        backlit(o, s)
        c.blit(o, x - o.w // 2, G - o.h)
    # a helmet and a trident, put down
    q = P(60, 50); q.part(blob([(34, 14), (40, 3), (52, 1), (59, 9), (56, 20, 1), (46, 16)]), "red", con=1.2); q.part(blob([(8, 44, 1), (10, 24), (22, 13), (38, 15), (46, 28), (47, 44, 1)]), "gold", con=1.2); q.part(blob([(4, 30, 1), (14, 22), (30, 22), (34, 30), (20, 33)]), "steel", con=1.2); q.finish(); backlit(q, -1); c.blit(q, 540, 294)
    q = P(130, 24); q.part(limb([(4, 16, 2), (104, 12, 2)], smooth=False), "gold", con=1.2)
    for y in (6, 11.5, 17):
        q.part(limb([(103, 12, 1.4), (108, y, 1.4), (124, y - .6, .9)], smooth=False), "gold")
    q.finish(); c.blit(q, 420, 330)
    for k in range(90):       # motes, and what is left of the star, going home
        x, y = SX + r.gauss(0, 150), r.randint(20, 330); c.px(x, y, r.choice(("gold", "bone", "gold")), 5)
        if k % 7 == 0:
            c.stamp(x, y, [".Y.", "YwY", ".Y."])
    d_ = np.abs(c.X - W / 2) / (W / 2); k_ = (np.clip((d_ - .84) * 5, 0, 1) > bayer(c)) & ~c.fix; c.lev[k_] = np.maximum(c.lev[k_] - 1, 0)
    return c
