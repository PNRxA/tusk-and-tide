"""Rexa, Marlow and Hilda, of the gang. Pip and Kite are in heroes_small.py.

For pictures: Pose.mood "soft" or "laugh", Pose.bare leaves out the helmet, Pose.empty the weapon and shield
("hand" or "guard": only one of them), Pose.hold puts something else in the hand and Pose.hand says where the hand is,
Pose.nod bows the head by that many degrees, Pose.pose "lie" puts Rexa's chin on the ground, Pose.trunk bends Hilda's.
"""
from . import grownups  # noqa: F401
from .base import *
from .base import _sh
from .gang import *
from .grownups import knit

for _i in ("dino", "seal", "hyrax", "ptero", "mammoth"):       # keeps the order, until each is drawn anew
    for _j in (_i, _i + "_alt"):
        REG[_j] = GROWN[_j]


def mix(p, idle, wind, hit, cast):
    """Blend lists of numbers or points between the four things a hero does."""
    k = (1 - p.wind - p.hit - p.cast, p.wind, p.hit, p.cast)
    if isinstance(idle, (tuple, list)):
        return tuple(mix(p, *q) for q in zip(idle, wind, hit, cast))
    return sum(a * q for a, q in zip(k, (idle, wind, hit, cast)))


def spun(x, y, px_, py_, rot, dx=0, dy=0):
    """Where at(dx, dy, rot, px_, py_) puts the point (x, y)."""
    r = math.radians(rot)
    u, v = x - px_, y - py_
    return px_ + dx + u * math.cos(r) - v * math.sin(r), py_ + dy + u * math.sin(r) + v * math.cos(r)


def toes(c, *xs):
    for x in xs:
        c.stamp(x, 62, ["wW"])


# ------------------------------------------------------------------ Rexa
@creature("dino_alt", 64, 64, flip=True, cast=True, lunge=6, lean=.13, alt=True)
@creature("dino", 64, 64, flip=True, cast=True, lunge=6, lean=.13)
def rexa(c, p):
    """Small arms. Big plans. A colander, the lid of a pan and a rolling pin that weighs as much as she does."""
    R, S, CR = ("fern", "violet", "gold") if p.alt else ("clay", "teal", "red")      # hide, scarf, crest
    h, w = p.hit, p.s
    lying = p.pose == "lie"
    if lying:       # flat out, like something that has fallen off a shelf
        c.part(limb([(50, 55, 8), (62, 58, 6), (72, 60.4, 3.6), (81, 59, 2), (87, 54, .9)]), R, amb=.05)
        c.part(blob([(26, 50), (36, 42), (50, 42), (60, 50), (61, 59), (54, 63), (30, 63)]), R, amb=.08)
        c.part(blob([(34, 44), (44, 39), (55, 42), (61, 49), (68, 53, 1), (62, 57), (64, 62, 1), (52, 59), (42, 60), (36, 54)]), S, con=1.1)
        c.line([(43, 46), (52, 50), (59, 56)], S, 2, smooth=True)
        c.part(limb([(52, 57, 5.4), (48, 61, 3), (42, 61.2, 2.6)], smooth=False), R, amb=.08)
        toes(c, 39, 43, 47)
    else:
        # tail
        ty = w * 1.4 - h * 2
        c.part(limb([(42, 54, 8), (51, 57, 5.8), (58, 53 + ty * .3, 3.8), (61, 45 + ty, 2.2), (58.5, 39 + ty * 1.3, .9)]), R, amb=.05)
        # scarf, worn as a cape; it flies when she charges
        f = min(1, h * 1.2 + p.cast * .5 + p.hurt * .4)
        q = lambda a, b: tuple(u + (v - u) * f for u, v in zip(a, b))
        c.part(blob([(38, 40), q((48, 38), (50, 37)), q((54, 42 + w), (62, 32)), (*q((59, 43 - w), (74, 33 + w)), 1), q((56, 47 - w), (69, 38)),
                     (*q((58, 53 + w), (74, 44 - w)), 1), q((53, 53), (60, 47)), q((44, 56), (46, 53))]), S, con=1.15)
        c.line([(47, 43), q((53, 46), (58, 41)), q((58, 47 - w), (68, 38))], S, 2, smooth=True)
        if p.alt:
            for x, y in ((50, 41), (55, 45 - h * 6)):
                c.stamp(x + h * 6, y, [".w", "w."], over=True)
        # far foot
        c.part(limb([(20, 56, 5), (17, 61, 3), (11, 61.2, 2.6)], smooth=False), R, amb=-.25)
        # both tiny hands full: it leans, she leans back
        hx, hy = mix(p, (-1, 51), (-4, 40), (-6, 52), (0, 49))
        if p.anim == "attack":
            rot = (7, -82, -101)[p.i]
            hy -= (0, 0, 3)[p.i]
        else:
            rot = -5 - w * 5 - p.cast * 4 - p.hurt * 14
        if p.hand:
            hx, hy, rot = p.hand
        if p.hold or p.armed:
            with c.at(dx=hx, dy=hy, rot=rot):
                (p.hold or (whisk if p.alt else pin))(c)
        # body
        body = c.part(blob([(14, 46), (24, 38), (40, 38), (48, 48), (49, 57), (42, 62.5), (22, 62.5), (14, 56)]), R, amb=.08)
        c.mark(blob([(6, 44), (24, 44), (29, 52), (27, 59), (22, 66), (6, 66)]), "bone", within=body)
        for y in (52, 56, 60):
            c.line([(15, y), (21, y + .6), (27, y)], "bone", 2, over=True)
        c.part(limb([(22, 52, 2.4), ((22 + hx) / 2, 54.5, 2), (hx + 2, hy + 3, 1.7)]), R, amb=-.08)
        c.part(limb([(18, 49, 2.8), ((18 + hx) / 2, 51 + p.cast, 2.4), (hx + .5, hy - .5, 2.1)]), R, amb=.02)
        # near foot
        c.part(limb([(37, 57, 6), (33, 61, 3), (26, 61, 2.8)], smooth=False), R, amb=.08)
        toes(c, 8, 12, 23, 27, 31)
        c.part(limb([(14, 45, 3), (24, 48.5, 3.6), (36, 48, 3.6), (46, 42, 3)]), S, con=1.1)
    m = p.mouth * 1.3 if p.cast else p.mouth
    if p.mood == "laugh":
        m = max(m, .7)
    with c.at(dy=p.b * .4 + 15 * lying, rot=-4 * h + 4 * p.wind + 10 * p.cast - p.nod + p.hurt * 4, cx=32, cy=42):
        # crest
        if p.bare:
            c.part(blob([(26, 16), (28, 5, 1), (34, 9), (39, 2, 1), (43, 10), (51, 6, 1), (50, 14), (58, 15, 1), (53, 21), (60, 26, 1), (50, 29), (40, 22)]), CR, con=1.2)
        else:
            c.part(blob([(42, 18), (52, 17), (58, 16 + w * .5, 1), (54, 20), (58, 25 + w * .5, 1), (52, 27), (44, 26)]), CR, con=1.2)
        # lower jaw
        dj = 6 * m if m > .25 else 0
        c.part(blob([(5, 38), (24, 39), (36, 38), (34, 44 + dj * .5), (25, 48 + dj), (11, 47.5 + dj), (4, 43 + dj)]), "bone", amb=.05)
        if dj:
            c.part(blob([(5, 38), (30, 39), (28, 42 + dj * .6), (20, 43 + dj), (8, 42 + dj)]), "pink", hi=2, line=None)
            c.part(ell(18, 42.4 + dj * .9, 5, 1 + dj * .16), "pink", flat=3, line=None, shadow=0)
        # skull and short, deep snout in one
        hd = head(c, R, [(0, 34), (3, 28.5), (8, 25), (10, 18), (18, 12), (34, 11), (46, 18), (50, 30), (46, 40), (37, 43), (27, 42), (15, 42.5), (4, 42), (0, 39)], amb=.08)
        for x, y in ((45, 26), (47, 32), (43, 37)):
            c.mark(ell(x, y, 2.4, 1.2, 20), None, d=-1, within=hd)
        c.part(blob([(0, 34), (3, 28.5), (11, 26.5), (16, 19), (22, 19), (24, 27), (27, 31), (28, 40), (20, 42.5), (4, 42), (0, 39)]), R, amb=.07, line=None, shadow=0, puff=.8)
        c.line([(27, 32), (28.5, 35), (28, 38)], R, 2, smooth=True)
        c.stamp(3, 31, ["kk", "k."])
        c.stamp(11, 31, ["kk", ".k"])
        # grin
        c.line([(0, 41), (7, 42), (17, 42.4), (27, 41.5), (32, 38), (34, 34)], R, 0, smooth=True)
        for x, y, k in ((2, 42, 0), (7, 43, 1), (12, 43, 1), (17, 43, 1), (22, 43, 1), (27, 42, 0)):
            c.stamp(x, y, ["www", "www", ".w."] if k else ["www", ".w."])
        eyes(c, p, 21, 26, 7)
        # brows that mean business
        if p.mood or p.hurt:
            c.line([(26, 18), (30, 17), (35, 19)], R, 1)
            c.line([(8, 18), (12, 18)], R, 1)
        else:
            c.line([(24, 21), (28, 19), (36, 17)], R, 1, w=2)
            c.line([(8, 18), (13, 20)], R, 1, w=2)
        blush(c, 38, 34, 4)
        c.stamp(37, 21, ["P..", ".P.", ".PP", "..P"])
        if not p.bare:
            hop = 2 * h + 3 * p.hurt + 2 * p.cast * (p.i == 1)
            with c.at(dy=-hop, rot=9 + 6 * h + w * 1.5 - 5 * p.hurt, cx=32, cy=14):
                (eggshell if p.alt else colander)(c, p)
    if lying:       # both arms straight out in front
        for y in (59.6, 62):
            c.part(limb([(20, y, 2.2), (4, y + .4, 1.9), (-8, y, 1.7)], smooth=False), R, amb=.1)
            c.stamp(-11, y, ["wW"])
    soften(c, R)
    # it is heavy
    if p.anim == "idle" and p.i in (1, 2) and p.armed and not p.mood:
        c.stamp(54, 28 + p.i * 3, [".U", "Uw", "UU"])
    if p.guarded:
        x, y = 40 + 5 * h - 2 * p.wind, 53 - 2 * h - 2 * p.cast
        (breadboard if p.alt else lid)(c, x, y)


def pin(c):
    """Rolling pin, gripped by the handle at (0, 0), pointing up."""
    c.part(limb([(0, 4, 1.7), (0, -6, 1.5)], smooth=False), "fur", con=1.2, amb=.05)
    c.part(limb([(0, -30, 1.5), (0, -35, 2)], smooth=False), "fur", con=1.2, amb=.05)
    c.part(blob([(-5, -6, 1), (-5.6, -18), (-5, -30, 1), (5, -30, 1), (5.6, -18), (5, -6, 1)]), "gold", con=1.2)
    c.line([(1, -27), (1, -20)], "gold", 2, over=True)
    c.line([(2, -16), (2, -10)], "gold", 2, over=True)


def whisk(c):
    c.part(limb([(0, 4, 2), (0, -9, 1.6)], smooth=False), "red", con=1.2, amb=.05)
    c.part(rect(-2, -12, 4, 3), "steel", amb=.2)
    for a, b in ((8.4, 6), (4, 2)):
        for s in (-1, 1):
            c.line([(0, -11), (s * b, -18), (s * a, -27), (s * b, -34), (0, -36)], "steel", 3 if s < 0 else 5, smooth=True)
    c.line([(0, -11), (0, -36)], "steel", 4)


def colander(c, p):
    S = "steel"
    c.part(ell(8, 9, 4.4, 3) - ell(8, 9, 2, 1.1), S, con=1.2, amb=.05)
    c.part(blob([(24, -4), (28, -8), (38, -8), (42, -4), (40, -1), (26, -1)]), S, amb=-.1)
    c.part(blob([(12, 13, 1), (14, 4), (22, -3), (33, -5), (44, -2), (51, 5), (53, 13, 1), (32, 16)]), S, con=1.25, amb=.06)
    for y, xs in ((-2, (26, 32, 38)), (2.5, (20, 26, 32, 38, 44)), (7, (17, 23, 29, 35, 41, 47))):
        for x in xs:
            c.stamp(x, y, ["nn", "nn"])
    c.part(limb([(10, 12, 1.6), (22, 14.6, 2), (32, 15.2, 2), (43, 14.6, 2), (55, 12, 1.6)]), S, con=1.2, amb=.18)
    c.part(ell(56, 10, 5, 3.4) - ell(56.6, 10, 2.4, 1.3), S, con=1.2, amb=.05)


def eggshell(c, p):
    """Half an egg, and somebody who has not quite moved out."""
    hx, hy = 31, -10 + p.b * .8 + p.hit * 2 - p.cast * 1.5 + p.hurt * 2
    c.part(blob([(hx - 6, hy + 6), (hx - 6, hy - 2), (hx, hy - 5), (hx + 6, hy - 2), (hx + 7, hy + 8), (hx, hy + 11)]), "clay", con=1.1, amb=.08)
    c.stamp(hx - 9, hy, [".mm", "mmm", "mmm"], keys={"m": ("clay", 4)})
    c.stamp(hx - 9, hy + 3, ["ppp", "kkk"] if p.mouth > .4 else ["kkk"])
    c.stamp(hx - 4, hy - 2, ["kkk"] if p.blink else ["wk", "kk", "kk"])
    s = c.part(blob([(11, 14), (12, 7), (17, 0), (21, -5, 1), (25, -1), (29, -4, 1), (34, 0), (39, -6, 1), (43, -2), (46, -3, 1), (52, 6), (53, 14), (43, 17), (32, 18), (22, 17)]), "bone", con=1.2, amb=.08)
    for x, y, r in ((18, 9, 2.4), (29, 11, 2.8), (38, 6, 2), (46, 11, 2.6), (25, 4, 1.4)):
        c.mark(ell(x, y, r, r * .85), "teal", within=s)


def lid(c, x, y, r=10.5):
    """An enamel pan lid: speckled violet, cream rim, brass handle."""
    c.part(ell(x, y, r, r), "bone", con=1.1)
    c.part(ell(x, y, r - 1.8, r - 1.8), "violet", con=1.2, line=None, shadow=0)
    for a, b in ((-5, -3), (-3, 5), (4, 5), (6, -1), (1, -6), (-6, 2)):
        c.px(x + a, y + b, "violet", 5)
    c.part(limb([(x - 5, y, 1.6), (x + 5, y, 1.6)], smooth=False), "gold", con=1.2, amb=.1)
    for k in (-5, 5):
        c.part(ell(x + k, y, 1.9, 2.3), "gold", con=1.2)


def breadboard(c, x, y):
    with c.at(dx=x, dy=y, rot=-8):
        c.part(blob([(-3, -13), (3, -13), (3, -8), (-3, -8)]) - ell(0, -11, 1, 1), "russet", con=1.1, amb=.1)
        c.part(blob([(-9, -9, 1), (0, -9.6), (9, -9, 1), (9.6, 0), (9, 9, 1), (0, 9.6), (-9, 9, 1), (-9.6, 0)]), "russet", con=1.1, amb=.12)
        for a, b, n in ((-5, -5, 9), (-7, 0, 6), (2, 1, 5), (-4, 5, 10)):
            c.line([(a, b), (a + n, b)], "russet", 2, over=True)
        c.part(ell(-4, 3, 1.4, 1.1), "red", flat=3, line=None, shadow=0)        # jam


# ------------------------------------------------------------------ Marlow
@creature("seal_alt", 64, 64, flip=True, cast=True, lunge=6, lean=.13, alt=True)
@creature("seal", 64, 64, flip=True, cast=True, lunge=6, lean=.13)
def marlow(c, p):
    """Honour. Duty. Herring. In that order."""
    R, h, w = "steel", p.hit, p.s
    W = dict(lo=3, amb=.3)
    FT = fur(.2, 1, 2)
    if p.alt:       # a bath towel, by way of ermine
        f = min(1, h * 1.2 + p.cast * .4)
        q = lambda a, b: tuple(u + (v - u) * f for u, v in zip(a, b))
        c.part(blob([(38, 38), q((52, 36), (54, 33)), q((59, 43 + w), (67, 32)), (*q((62, 52 + w * .5), (75, 38 + w)), 1), q((56, 56), (66, 44)), (40, 60)]), "gold", con=1.2, tex=bark(.1, 4))
    t = -w * 1.6 - h * 3 - p.cast * 3
    fan(c, [(44, 56), (51, 52), (58, 45 + t, 1), (59, 51 + t * .6), (64, 54 + t * .6, 1), (58, 60), (46, 63)], R, [((53, 55), (58, 50 + t * .7)), ((54, 57), (61, 55 + t * .5))], lo=2, amb=.1)
    # herring sword and far flipper
    hx, hy = mix(p, (2, 49), (-2, 36), (-2, 51), (-1, 37))
    rot = mix(p, -7 - w * 2, 10, -86, 4)
    if p.hand:
        hx, hy, rot = p.hand
    if p.hold or p.armed:
        with c.at(dx=hx, dy=hy, rot=rot):
            p.hold(c) if p.hold else candlestick(c, p.hit or p.cast) if p.alt else herring(c)
    c.part(limb([(20, 48, 4.5), ((20 + hx) / 2 + 1, (48 + hy) / 2 + 3 - p.cast * 2, 4), (hx + 1, hy + .5, 3.2)]), R, lo=2, amb=.08)
    body = c.part(blob(BODY), R, tex=FT, tuft=2, tdir=(1, 2), **W)
    if p.alt:       # grandfather's jersey, taken in
        jy = blob([(8, 44), (20, 34), (44, 34), (58, 48), (56, 58), (40, 60), (24, 60), (8, 57)])
        c.mark(jy, "bone", within=body)
        for y in (46, 51, 56):
            c.mark(limb([(8, y + .5, 1.1), (30, y + 2, 1.1), (56, y - .5, 1.1)]) & jy, "blue", within=body, lev=3)
    m = max(p.mouth, .8 if p.mood == "laugh" else 0)
    with c.at(dy=p.b * .4, rot=-4 * h + 3 * p.wind + 7 * p.cast - p.nod + p.hurt * 4, cx=30, cy=42):
        head(c, R, tex=FT, tuft=2, tdir=(2, 1), **W)
        c.part(ell(21, 39.5, 5.2, 4.2), "bone", lo=3, amb=.12)
        c.part(ell(13, 39, 4.4, 4), "bone", lo=3, amb=.12)
        if m > .25:
            c.part(ell(17, 43.6 + m * 1.4, 2.6 + m * .6, 1.4 + m * 1.6), "pink", hi=2, line=None)
        c.stamp(14, 34, [".kkkk.", "kKKkkk", ".kkkk.", "..kk.."])
        eyes(c, p)
        c.line([(29, 22), (32, 21)], R, 2)
        c.line([(11, 22), (12, 22)], R, 2)
        for x, y in ((19, 39), (22, 41), (24, 38), (12, 40)):
            c.px(x, y, "bone", 2)
        c.line([(25, 41), (32, 42), (37, 45)], R, 1)
        c.line([(25, 39), (33, 38), (39, 39)], R, 1)
        blush(c)
        if not p.bare:
            hop = 3 * h + 3 * p.hurt + 2 * p.cast * (p.i == 1)
            with c.at(dy=-hop, rot=14 + 8 * h + w * 1.6 - 5 * p.hurt, cx=32, cy=14):
                (crown if p.alt else saucepan)(c, p)
    soften(c, R, 2)
    if p.cast > .8 and p.armed and not p.alt:       # the light catches it
        x, y = spun(0, -30, 0, 0, rot, hx, hy)
        for a, b in ((-9, 2), (7, -3)):
            c.stamp(x + a, y + b, ["..w..", "..w..", "wwwww", "..w..", "..w.."])
    if p.guarded:
        x, y = 40 + 5 * h - 2 * p.wind, 52.5 - 2 * h - 2 * p.cast
        (plate if p.alt else buoy)(c, x, y)


def herring(c):
    """Gripped by the tail at (0, 0), nose up."""
    c.part(blob([(-1.5, -3), (-6, 6, 1), (0, 3), (6, 6, 1), (1.5, -3)]), "blue", con=1.2)
    c.part(poly([(3, -23), (9, -17), (4, -15)]), "blue", amb=-.1)
    f = c.part(blob([(-1.5, -1), (-5.4, -13), (-5, -27), (0, -36, 1), (5, -27), (5.4, -13), (1.5, -1)]), "blue", con=1.2)
    c.mark(blob([(-9, -3), (-1, -11), (-1, -27), (-9, -33)]), "steel", within=f, d=1)
    c.line([(-4, -24), (0, -23), (4, -25)], "blue", 1, over=True)
    x, y = c.tf([(0, -29)])[0]
    c.stamp(-1, -30, ["ww", "wk"])


def candlestick(c, lit=0):
    """The good brass one with three arms. In the right light it is a trident."""
    B = "gold"
    c.part(blob([(-4.4, 9, 1), (4.4, 9, 1), (2, 5), (-2, 5)]), B, con=1.2, amb=.05)
    c.part(limb([(0, 6, 1.5), (0, -20, 1.4)], smooth=False), B, con=1.2, amb=.05)
    c.part(ell(0, -8, 2.4, 1.8), B, con=1.2, amb=.1)
    c.part(limb([(-6.6, -22, 1.2), (-6, -17, 1.4), (0, -14.5, 1.6), (6, -17, 1.4), (6.6, -22, 1.2)]), B, con=1.2, amb=.08)
    for x, y, t in ((-6.6, -23, -31), (0, -21, -33), (6.6, -23, -30)):
        c.part(rect(x - 1.5, t, 3, y - t), "bone", con=.8, amb=.12)
        c.part(rect(x - 2.6, y - 1, 5.2, 2), B, amb=.18)
        if lit:
            c.part(blob([(x - 1.6, t - 2), (x, t - 7, 1), (x + 1.6, t - 2), (x, t)]), "ember", flat=4, line=None, shadow=0)
            c.part(ell(x, t - 1.8, .8, 1.2), "ember", flat=5, line=None, shadow=0)
        else:
            c.part(rect(x - .5, t - 2, 1, 2), "stone", flat=1, line=None, shadow=0)


def saucepan(c, p):
    """Copper, upside down, far too large."""
    c.part(limb([(49, 11, 2), (54, 8, 1.6), (57, 5, 1.8)], smooth=False), "stone", con=1.2, amb=.05)
    c.part(ell(60, 2.6, 3.4, 3) - ell(60, 2.6, 1.3, 1.1), "stone", con=1.2, amb=.05)
    pan = c.part(blob([(13, 14, 1), (13, 2), (16, -2), (32, -3), (48, -2), (51, 2), (51, 14, 1), (32, 18)]), "clay", con=1.25)
    c.mark(blob([(8, -6), (56, -6), (54, .4), (32, -.4), (10, .4)]), "stone", within=pan)
    c.line([(18, 4), (18, 11)], "clay", 5)
    c.line([(21, 4), (21, 7)], "clay", 5)
    c.part(limb([(12, 14, 1.4), (22, 16.5, 1.8), (32, 17, 1.8), (42, 16.5, 1.8), (52, 14, 1.4)]), "clay", con=1.2, amb=.15)
    c.part(blob([(44, 6, 1), (53, 5), (53, 13), (44, 14, 1)]), "stone", amb=.05)
    c.px(46, 9, "stone", 5)
    c.px(49, 10, "stone", 5)


def crown(c, p):
    """Cardboard and gold paint, made in a hurry. The points are not all the same, and one has been mended."""
    c.part(blob([(14, 8, 1), (20, 2), (32, 0), (44, 2), (51, 8, 1), (32, 12)]), "gold", hi=2, amb=-.2)
    m = c.part(poly([(12, 15), (11, -4), (18, 5), (23, -8), (30, 4), (35, -10), (40, 4), (47, -7), (48, 5), (55, -2), (53, 15), (43, 17.5), (32, 18.5), (21, 17.5)]), "gold", con=.7, amb=.14)
    c.mark(limb([(8, 14, 1.2), (21, 16.2, 1.2), (32, 17, 1.2), (43, 16.2, 1.2), (57, 14, 1.2)]), "red", within=m)
    for x, y, r in ((17, 10, "blue"), (32, 11, "red"), (46, 10, "blue")):
        c.stamp(x - 1, y - 2, [".ab.", "abbb", "abbb", ".bb."], keys={"a": (r, 5), "b": (r, 3)})
    for x, y in ((24, 10), (39, 10)):
        c.stamp(x, y, ["n.n", ".n.", "n.n"])
    c.stamp(45, -1, ["wwwww", "wbwbw"], over=True)        # sticking plaster


def buoy(c, x, y, r=11):
    m = c.part(ell(x, y, r, r) - ell(x, y, r * .42), "red", con=1.15)
    for a in (45, 135, 225, 315):
        q = math.radians(a)
        c.mark(limb([(x, y, 1), (x + 14 * math.cos(q), y + 14 * math.sin(q), 3.4)], smooth=False), "bone", within=m, d=1)


def plate(c, x, y, r=11):
    """The plate that hangs in the hall, with the fish on it."""
    c.part(ell(x, y, r, r), "bone", con=.8, amb=.12)
    ring = c.ras(ell(x, y, r - 1.2, r - 1.2) - ell(x, y, r - 2.8, r - 2.8))[0]
    c.mark(ring, "blue", lev=3)
    c.mark(ell(x, y, r - 4, r - 4) - ell(x - .6, y - .6, r - 4.4, r - 4.4), None, d=-1)
    c.part(blob([(x - 6, y), (x - 2, y - 2.8), (x + 2, y - .6), (x + 6, y - 3, 1), (x + 5, y), (x + 6, y + 3, 1), (x + 2, y + .6), (x - 2, y + 2.8)]), "blue", flat=3, line=None, shadow=0)
    c.px(x - 4, y - 1, "bone", 5)


# ------------------------------------------------------------------ Hilda
@creature("mammoth_alt", 64, 64, flip=True, cast=True, lunge=6, lean=.13, alt=True)
@creature("mammoth", 64, 64, flip=True, cast=True, lunge=6, lean=.13)
def hilda(c, p):
    """The little cousin. Knits, remembers, and starts avalanches."""
    (R, K, K2, RB), h, w = ("fur", "pink", "bone", "teal") if p.alt else ("russet", "teal", "bone", "red"), p.hit, p.s
    T = fur(.2, 0, 2, 4, 5)
    c.part(limb([(52, 52, 2.4), (58, 54 + w * .5, 1.8), (60, 59 + w, 1.6)]), R, amb=-.05, tuft=2, tdir=(0, 1))
    c.part(limb([(20, 56, 5.6), (18, 60, 5)], smooth=False), R, amb=-.25)
    # the lance in the far hand
    hx, hy = mix(p, (-2, 50), (5, 53), (-3, 52), (0, 51))
    rot = mix(p, w * 1.2, -84, -90, 3)
    if p.hand:
        hx, hy, rot = p.hand
    if p.hold or p.armed:
        with c.at(dx=hx, dy=hy, rot=rot):
            (p.hold or (sunflower if p.alt else needle))(c)
    # body: jumper over shaggy skirts of wool, stub feet
    c.part(blob([(13, 52), (32, 50), (54, 52), (54, 59), (47, 62), (20, 62), (12, 59)]), R, tex=T, tuft=2, tdir=(0, 1), amb=.05)
    c.part(limb([(39, 57, 6), (38, 60, 5.4)], smooth=False), R, tex=T, amb=.12)
    toes(c, 13, 17, 33, 37, 41)
    j = c.part(blob([(12, 47), (22, 38), (42, 37), (54, 46), (56, 55), (44, 58), (24, 58), (11, 55)]), K, tex=knit(.11), con=1.05, amb=.18)
    c.mark(limb([(10, 53, 1), (28, 55.5, 1), (56, 53, 1)]), K2, lev=4, within=j)
    c.part(limb([(20, 48, 5), ((20 + hx) / 2, (49 + hy) / 2 + 1, 4.6), (hx + 5, hy + .5, 4)]), K, tex=knit(.1), amb=.06)
    c.part(ell(hx, hy + .5, 3.6, 3.4), R, amb=.06)
    if p.armed and not p.alt and not p.hold:       # the loose end
        x, y = spun(0, -17, 0, 0, rot, hx, hy)
        c.line([(x, y), ((x + 9) / 2 - 1, max(y, 50) + 6), (18, 60), (33, 57)], "pink", 4, smooth=True)
    m = max(p.mouth, .8 if p.mood == "laugh" else 0)
    ring = p.cast > 0 and not p.trunk
    with c.at(dy=p.b * .4, rot=-4 * h + 3 * p.wind + 5 * p.cast - p.nod + p.hurt * 4, cx=30, cy=42):
        e = w * .8
        c.part(blob([(12, 22), (5, 19), (1, 25 + e), (3, 34 + e), (10, 36)]), R, amb=-.15)                          # far ear
        head(c, R, [(8, 32), (11, 20), (22, 12), (36, 12), (47, 20), (50, 33), (43, 44), (28, 48), (14, 44)], tex=T, tuft=2, tdir=(1, 2), amb=.12)
        c.part(limb([(11, 40, 2.2), (7, 43.5, 1.8), (3, 41.5, .9)]), "bone", con=1.1)
        if m > .4:
            c.part(ell(19, 45.4, 4, 1.4 + m * 1.6), "pink", hi=2)
        tr = mix(p, ((18, 35.5, 5), (15.5, 42, 4.6), (12, 48 + w * .4, 3.8), (6, 48 + w, 3)), ((18, 35.5, 5), (13, 41, 4.6), (12, 47, 3.8), (17, 50, 3)),
                 ((18, 36, 5), (10, 41, 4.6), (2, 37, 3.9), (-3, 30, 3.2)), ((18, 36, 5), (8, 41, 4.6), (-3, 38, 3.9), (-12, 28, 3.1)))
        tr = p.trunk or tr
        c.part(limb(tr, n=12), R, amb=.16)
        for a in range(3):
            for t in (.35, .85):
                x, y, r = (tr[a][k] * (1 - t) + tr[a + 1][k] * t for k in range(3))
                dx, dy = tr[a + 1][0] - tr[a][0], tr[a + 1][1] - tr[a][1]
                L = math.hypot(dx, dy)
                c.line([(x - dy / L * r * .6, y + dx / L * r * .6), (x + dy / L * r * .3, y - dx / L * r * .3)], R, 2, over=True)
        c.part(limb([(25, 41, 2.5), (23, 46, 2.2), (18, 48, 1.1)]), "bone", con=1.15, amb=.1)
        n = c.part(blob([(42, 25), (49, 20), (57, 25 + e * .5), (59, 35 + e), (53, 44 + e), (46, 41), (42, 34)]), R, tex=T, tuft=2, tdir=(0, 2), amb=.12)
        c.mark(blob([(46, 28), (50, 26), (54, 31 + e * .5), (53, 38 + e), (48, 38)]), None, d=-1, within=n)
        eyes(c, p)
        c.line([(28, 23), (31, 21), (34, 22)], R, 1)
        c.line([(9, 22), (12, 21)], R, 1)
        blush(c, 36, 38, 4)
        if p.bare:      # a tuft that has not seen daylight in years
            for q in ([(40, 15, 3), (43, 8, 2), (40, 3, .7)], [(34, 13, 3.4), (34, 5, 2.4), (28, 0, .7)], [(24, 14, 3.4), (20, 8, 2.2), (13, 7, .7)], [(29, 13, 3.8), (27, 6, 2.6), (19, 1, .7)]):
                c.part(limb(q), R, amb=.14, con=1.1)
        c.part(blob([(11, 17), (22, 12), (36, 12), (46, 20), (42, 23, 1), (37, 20.5), (30, 20), (24, 24, 1), (21, 20), (16, 22, 1)]), R, amb=.12, tex=T)
        if not p.bare:
            hop = h + 2 * p.hurt + p.cast
            with c.at(dy=-hop, rot=12 + 5 * h + w - 4 * p.hurt, cx=32, cy=14):
                (strawhat if p.alt else bobble)(c, p, K, K2)
        if ring:        # she rings it with her trunk, politely
            x, y, _ = tr[3]
            with c.at(dx=x, dy=y - 1, rot=(26 if p.i else -22)):
                bell(c, RB)
            for a in (((-13, 0), (-14, 4), (-12, 9)), ((-17, -3), (-19, 5), (-16, 12))) if p.i else (((9, 4), (10, 9), (8, 13)), ((-10, 4), (-12, 8), (-10, 13))):
                c.line([(x + u, y + v) for u, v in a], "gold", 5, smooth=True)
    if not ring:
        with c.at(dx=27, dy=50, rot=w * 5 + h * 12):
            bell(c, RB, .9)
        for s in (-1, 1):
            c.part(poly([(27, 50), (27 + s * 5, 46.5), (27 + s * 5, 52.5)]), RB, con=1.2)
    if p.guarded:
        x, y = 43 + 5 * h - 2 * p.wind, 53 - 2 * h - p.cast
        (hoop if p.alt else wool)(c, x, y)


def bell(c, ramp, k=1.0):
    """Grandmother's, hanging from (0, 0)."""
    with c.at(sx=k):
        c.part(blob([(-1.8, 0), (1.8, 0), (3.6, 5), (6, 9.4, 1), (-6, 9.4, 1), (-3.6, 5)]), "gold", con=1.3, amb=.05)
        c.line([(-4, 7.4), (4, 7.4)], "gold", 2, over=True)
        c.part(ell(.5, 10.4, 1.4, 1.2), "fur", flat=2)


def needle(c):
    """A knitting needle, gripped at (0, 0): fat round knob below, long point above, a few stitches still on it."""
    c.part(limb([(0, 6, 2), (0, -33, 2), (0, -39, 1.4), (0, -45, .5)], smooth=False), "violet", con=1.25, amb=.12, shadow=0)
    c.part(ell(0, 8, 4.4, 4.2), "gold", con=1.25, amb=.08)
    for k in range(5):
        c.part(limb([(-3, -18 - k * 3.3, 1.5), (3.2, -17 - k * 3.3, 1.5)], smooth=False), "pink", con=1.2, amb=.08)


def sunflower(c):
    """From the south wall of the garden."""
    c.part(limb([(0, 11, 1.5), (0, -12, 1.4), (-1, -28, 1.4)]), "fern", con=1.2)
    c.part(blob([(0, -8), (5, -13), (10, -13, 1), (7, -8), (1, -6)]), "fern", amb=.08)
    c.part(blob([(0, -15), (-5, -20), (-9, -19, 1), (-6, -15), (-1, -13)]), "fern", amb=.08)
    for a in range(0, 360, 36):
        q = math.radians(a)
        c.part(limb([(-1 + 3 * math.cos(q), -34 + 3 * math.sin(q), 2.4), (-1 + 8.4 * math.cos(q), -34 + 8.4 * math.sin(q), 1.1)], smooth=False), "gold", con=1.1, amb=.12)
    c.part(ell(-1, -34, 4.6, 4.6), "fur", con=1.1, tex=pebbles(.3, 2))


def wool(c, x, y, r=10.5):
    c.part(ell(x, y, r, r), "pink", con=1.15)
    for k in (-6, -2.5, 1, 4.5):
        c.line([(x - 9, y + k + 2), (x, y + k - 2), (x + 9, y + k + 3)], "pink", 2, smooth=True, over=True, fixed=False)
    c.part(ell(x - 1, y - 1, 5, 9, 38) & ell(x, y, r - 1, r - 1), "pink", con=1.15, amb=.08)
    for k in (-2.4, .6, 3.4):
        c.line([(x + 3 + k, y - 7 + k * .6), (x - 6 + k, y + 5 + k * .6)], "pink", 2, over=True, fixed=False)


def hoop(c, x, y, r=10.5):
    """An embroidery hoop with this summer's flower in it."""
    c.part(rect(x - 1.5, y - r - 3, 3, 4), "gold")
    c.part(ell(x, y, r, r), "gold", con=1.2, amb=-.08)
    c.part(ell(x, y, r - 2.2, r - 2.2), "bone", con=.6, amb=.1, line="full", shadow=0)
    for a in range(0, 360, 72):
        q = math.radians(a - 90)
        c.part(ell(x + 3.4 * math.cos(q), y - 1 + 3.4 * math.sin(q), 1.9, 1.9), "teal", flat=3, line=None, shadow=0)
    c.part(ell(x, y - 1, 1.6, 1.6), "gold", flat=4, line=None, shadow=0)
    c.line([(x - 5, y + 6), (x - 1, y + 4), (x + 4, y + 6)], "fern", 3, smooth=True)


def bobble(c, p, K, K2):
    c.part(blob([(12, 12), (15, 2), (25, -4), (39, -4), (49, 2), (52, 12), (32, 15)]), K, tex=knit(.13), con=1.15, amb=.04)
    c.part(limb([(12, 12.5, 3.2), (22, 15, 3.6), (32, 15.6, 3.6), (43, 15, 3.6), (53, 12, 3.2)]), K, amb=.16, con=1.1)
    for x in range(13, 54, 4):
        c.line([(x, 14.6 - abs(x - 32) * .1), (x, 18 - abs(x - 32) * .14)], K, 2, over=True)
    c.part(ell(37 + p.s * 1.4 + p.hit * 3, -6.5 - p.cast + p.wind, 5.8, 5.4), K2, tex=fur(.24, 1, 1, 3, 3), con=1.05, tuft=1)


def strawhat(c, p, K, K2):
    """Summer: a straw hat, daisies, and the nerve to wear them."""
    s = p.s * .5
    c.part(blob([(3, 13 - s, 1), (16, 10), (32, 9), (48, 10), (61, 13 + s, 1), (50, 19), (32, 21), (14, 19)]), "gold", con=1.2, amb=.02, tex=grain(.12, 2.2))
    c.part(blob([(16, 13), (18, 1), (26, -5), (39, -5), (46, 1), (48, 13), (32, 16)]), "gold", con=1.2, amb=.08, tex=scales(.12))
    c.part(limb([(16, 11.5, 1.8), (32, 14.5, 2), (48, 11.5, 1.8)]), "teal", con=1.2)
    for x, y in ((20, 9), (29, 10), (25, 5)):
        c.stamp(x, y, [".ww.", "wOOw", "wOOw", ".ww."])
