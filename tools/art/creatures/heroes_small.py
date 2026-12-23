"""Pip and Kite, small and serious: two of the five who took up knighthood with whatever the kitchen had."""
from .base import *
from .gang import blush, eyes, soften


def mix(p, idle, wind, hit, cast):
    """Blend a tuple of numbers between idle, wind-up, strike and cast."""
    k = (1 - p.wind - p.hit - p.cast, p.wind, p.hit, p.cast)
    return [sum(a * q[i] for a, q in zip(k, (idle, wind, hit, cast))) for i in range(len(idle))]


def star(c, x, y, ramp="gold"):
    c.stamp(x - 1, y - 1, [".a.", "aba", ".a."], keys={"a": (ramp, 4), "b": (ramp, 5)}, over=True)


# ------------------------------------------------------------------ Pip
def fork(c):
    """Dinner fork, held at (0, 0), tines up."""
    c.part(limb([(0, 14, 2.1), (0, 5, 1.5), (0, -14, 1.3)], smooth=False), "steel", con=1.2, amb=.15)
    c.part(blob([(-5.5, -24), (5.5, -24), (5, -18), (1.5, -13), (-1.5, -13), (-5, -18)]), "steel", con=1.2, amb=.15)
    for x in (-5.5, -2.3, .9, 4.1):
        c.part(rect(x, -33, 1.7, 11), "steel", flat=4, line=None, shadow=0)
        c.line([(x, -32), (x, -24)], "steel", 5)


def spyglass(c):
    """The inside of a paper roll, two brass curtain rings and somebody's reading glass."""
    c.part(limb([(0, 9, 2.4), (0, -4, 2.6)], smooth=False), "clay", con=1.2, amb=.05)
    c.part(limb([(0, -4, 3.6), (0, -19, 4.4)], smooth=False), "fur", lo=3, con=1.2, amb=.2)
    for q in (-7, -13):
        c.line([(-3, q), (3, q - 3)], "fur", 2, over=True)
    c.part(limb([(-3.4, -4, 1.3), (3.4, -4, 1.3)], smooth=False), "gold", con=1.2, amb=.1)
    c.part(limb([(-2.4, 9, 1.2), (2.4, 9, 1.2)], smooth=False), "gold", con=1.2)
    c.part(ell(0, -20.5, 5.8, 3), "gold", con=1.2, amb=.1)
    c.part(ell(0, -21, 3.8, 1.7), "teal", flat=4, line=None, shadow=0)
    c.px(-2, -22, "teal", 5); c.px(-1, -22, "teal", 5)


def tin(c, wob):
    """An opened tin of tomatoes, upside down, its jagged lid hanging on. Rim centre at (0, 0)."""
    n = 11
    J = [((8.6 if k % 2 else 7) * math.cos(k * math.pi / n), (7.6 if k % 2 else 6.2) * math.sin(k * math.pi / n)) for k in range(2 * n)]
    with c.at(dx=6.8, dy=-17.5, rot=-24 + wob):
        c.part(poly(J), "steel", flat=4)
        c.part(ell(0, 0, 5.2, 4.4), "steel", flat=3, line=None, shadow=0)
        c.part(ell(.6, .6, 4, 3.2), "steel", flat=4, line=None, shadow=0)
    m = c.part(blob([(-10.5, 2, 1), (-10.5, -17, 1), (0, -18.5), (10.5, -17, 1), (10.5, 2, 1), (0, 5)]), "steel", lo=3, con=1.3, amb=.05)
    c.mark(blob([(-15, -2, 1), (-15, -13, 1), (0, -11), (15, -13, 1), (15, -2, 1), (0, 1)]), "bone", within=m)
    for y, r, l in ((-15.6, "steel", 2), (-13, "steel", 1), (-1, "steel", 2), (1, "steel", 5), (-10.8, "red", 3), (-3, "red", 3)):
        c.line([(-10, y), (-5, y + 1.6), (0, y + 2.2), (5, y + 1.6), (9.6, y)], r, l, smooth=True, over=True)
    c.part(ell(-1, -4.6, 3.6, 3), "red", con=1.2, amb=.1)
    c.stamp(-3, -9, ["G.g.G", ".ggg."])


def sock(c, w):
    """Grandfather's winter sock, heel and all: the finest astronomer's hat in the burrow."""
    c.part(blob([(-13, 1), (-11, -10), (-3, -17), (9, -18), (20, -13), (27, -3 + w), (30, 9 + w), (26, 13 + w), (22, 9 + w), (18, 1 + w * .5), (13, -3), (12, 3)]), "night", con=1.15, amb=.12)
    c.mark(ell(8, -17, 6, 5, 20), "red", d=0)                       # darned heel
    c.line([(4, -14), (8, -12), (13, -13)], "red", 1, over=True)
    for x, y in ((-5, -8), (4, -6), (20, -6)):
        star(c, x, y)
    c.px(-1, -13, "gold", 4); c.px(15, -8, "gold", 4)
    c.part(limb([(-13.5, 0, 2.6), (0, 3, 3), (13, 0, 2.6)]), "gold", con=1.15, amb=.02)
    for x in range(-12, 13, 3):
        c.line([(x, -1 + (1 - (x / 13) ** 2) * 3), (x, 2 + (1 - (x / 13) ** 2) * 3)], "gold", 2, over=True)
    c.part(poly([(27 + 5.4 * (1 if k % 2 == 0 else .46) * math.sin(k * math.pi / 5), 14 + w - 5.4 * (1 if k % 2 == 0 else .46) * math.cos(k * math.pi / 5)) for k in range(10)]), "gold", lo=4, amb=.2)


def cousin(c, x, y, look=0, alt=False, blink=False):
    """One of a thousand."""
    for a in (-4, 4.5):
        c.part(ell(x + a, y - 4, 1.9, 1.9), "fur", amb=.05)
    c.part(ell(x, y, 6.4, 5.8), "fur", lo=3, amb=.2)
    c.part(ell(x - 2.4 - look, y + 2.4, 2.6, 2), "bone", lo=4, line=None, shadow=0)
    c.stamp(x - 3 - look, y, ["kk"])
    e = ["..", "..", "kk"] if blink else ["wk", "kk", "kk"]
    c.stamp(x - 5 - look, y - 3, e); c.stamp(x + 1 - look, y - 3, e)
    if alt:         # a very small sock
        c.part(blob([(x - 4, y - 4.5, 1), (x - 2, y - 9), (x + 4, y - 9), (x + 8, y - 4, 1), (x + 3.6, y - 5, 1)]), "night", con=1.1, amb=.12)
        c.stamp(x + 7, y - 5, ["Yy", "yY"])
    else:           # a thimble
        c.part(blob([(x - 3.6, y - 5, 1), (x - 2.6, y - 10), (x + 2.6, y - 10), (x + 3.6, y - 5, 1)]), "gold", con=1.2, amb=.1)
        for a, b in ((-1, -7), (1, -8), (2, -6)):
            c.px(x + a, y + b, "gold", 2)


@creature("hyrax_alt", 64, 64, flip=True, cast=True, lunge=7, lean=.08, alt=True)
@creature("hyrax", 64, 64, flip=True, cast=True, lunge=7, lean=.08)
def hyrax(c, p):
    """Pip: rock hyrax, technically an elephant. A tin for a helm, a fork for a spear, a cousin for company."""
    R = "fur"
    F = dict(lo=2, amb=.02, tex=fur(.2, 1, 2), tuft=3)
    B, SL = ("teal", "night") if p.alt else ("red", R)
    # far foot
    c.part(limb([(22, 61, 3), (15, 61.4, 2.6)], smooth=False), R, hi=3)
    # weapon and far arm
    if p.alt:
        hx, hy, rot = mix(p, (0, 49, -14), (5, 50, -52), (-5, 49, -80), (-1, 37, -20))
    else:
        hx, hy, rot = mix(p, (0, 49, -8), (6, 51, -56), (-5, 50, -84), (0, 38, -4))
    hy += p.b * .5
    if p.hand:
        hx, hy, rot = p.hand
    if p.hold or not p.empty:
        with c.at(dx=hx, dy=hy, rot=rot):
            (p.hold or (spyglass if p.alt else fork))(c)
    c.part(limb([(20, 48, 4.4), ((20 + hx) / 2 + 1, (48 + hy) / 2 + 2.5, 3.8), (hx + 2, hy + .3, 3.4)]), SL, lo=2, amb=0)
    c.part(ell(hx, hy, 3.3, 3.2), R, lo=2, amb=.04, line="sel" if p.alt else None, shadow=0)
    body = c.part(blob([(15, 48), (24, 38), (40, 38), (50, 47), (51, 57), (44, 62.6), (22, 62.8), (14, 57)]), R, tdir=(1, 2), **F)
    c.mark(blob([(6, 44), (20, 44), (28, 50), (28, 58), (22, 66), (6, 66)]), "bone", within=body)
    c.part(limb([(35, 60, 3.6), (27, 61, 3)], smooth=False), R, lo=2, amb=.1)
    for x in (24, 27):
        c.line([(x, 61), (x, 62)], R, 1)
    if p.alt:       # a dressing gown cut from the night
        c.part(blob([(23, 44), (34, 38), (48, 42), (54, 52), (55, 61, 1), (42, 61), (30, 60, 1), (29, 52)]), "night", con=1.1, amb=.12)
        c.line([(25, 46), (29, 53), (30, 60)], "gold", 4, smooth=True, over=True)
        star(c, 35, 57)
    elif p.empty != "all":
        c.line([(20, 46), (30, 50), (41, 53)], "red", 2, smooth=True, w=2)
    with c.at(dy=p.b * .5, rot=-3 * p.hit + 3 * p.wind + 5 * p.hurt + 5 * p.cast - p.nod, cx=30, cy=42):
        # ears: small, round, set low; a shaggy ruff behind
        c.part(ell(9, 22, 3.2, 3.6), R, amb=-.1)
        c.part(blob([(34, 11), (41, 9, 1), (43, 14), (50, 14, 1), (50, 21), (55, 25, 1), (52, 30), (56, 36, 1), (50, 39), (52, 45, 1), (40, 46), (34, 30)]), R, lo=2, amb=-.05, tex=fur(.25, 1, 2))
        c.part(blob([(10, 22), (11, 12, 1), (17, 14), (20, 8, 1), (26, 14), (24, 22)]), R, lo=2, amb=-.05)
        c.part(blob([(6, 34), (9, 25), (18, 15), (34, 13), (46, 21), (49, 33), (45, 43), (31, 48), (15, 46), (7, 41)]), R, tdir=(2, 1), **F)
        if p.bare:      # a quiff that no tin can has ever flattened
            c.part(blob([(15, 21), (15, 13, 1), (20, 13), (22, 7, 1), (27, 10), (32, 4, 1), (35, 10), (41, 8, 1), (41, 14), (45, 16, 1), (40, 20), (34, 24, 1), (31, 19), (25, 24, 1), (22, 19)]), R, lo=2, hi=4, amb=.02, tex=fur(.25, 1, 2))
        ew = -p.s * .5
        c.part(ell(47, 24 + ew, 4.3, 4.6), R, lo=2, amb=.1)
        c.part(ell(46.6, 24.7 + ew, 2.4, 2.6), "pink", hi=3, line=None, shadow=0)
        # a long, flat-topped muzzle, well out in front
        mo = 0 if p.cast else p.mouth
        if mo > .25:
            c.part(ell(16, 44.6, 3.4, 1.6 + mo * 1.8), "pink", hi=2, line=None)
        c.part(blob([(9, 39), (9.5, 34.5), (14.5, 31), (17, 26), (22, 27.5), (27, 38), (16, 41)]), R, lo=3, amb=.1)
        c.part(blob([(10, 35), (15.5, 31.5), (18, 27.5), (21, 29.5), (19, 35), (12, 37)]), R, flat=5, line=None, shadow=0)
        c.part(ell(21, 40, 5.6, 3.8), "bone", lo=3, hi=4, amb=.14)
        c.part(ell(12, 39.8, 4.6, 3.7), "bone", lo=3, hi=4, amb=.14)
        c.stamp(11, 34, [".kkkk.", "kKKkkk", "kkkkkk", ".kkkk.", "..kk.."])
        if p.cast:      # a whistle only a thousand cousins can hear
            c.part(ell(15.5, 44, 2.6, 2.4), R, lo=1, hi=2)
            c.stamp(15, 43, ["kk", "kk"])
        else:
            c.line([(10, 42), (12, 43), (15, 41), (18, 43), (22, 43), (25, 41)], R, 1)
        for x in (11, 19):
            c.stamp(x, 43, ["wwk", "wwk", "wWk", ".k."])
        eyes(c, p, 24, 28, 6)
        # pale brow spots, blush
        c.part(blob([(27, 21), (31, 16.5), (38, 17.5), (39, 21), (32, 22.5)]), "bone", lo=4, line=None, shadow=0)
        c.part(blob([(9, 21.5), (11, 18), (15, 18.5), (14, 21.6)]), "bone", lo=4, line=None, shadow=0)
        blush(c, 41, 36, 4)
        soften(c, R)
        if not p.bare:
            with c.at(dx=28, dy=15 - p.hurt * 3 - p.hit, rot=8 + p.s * 1.5 + p.hurt * 10):
                if p.alt:
                    sock(c, p.s * 1.4 - p.hit * 5 + p.cast * 2)
                else:
                    tin(c, p.s * 9 - p.hit * 22 + p.wind * 10 - p.cast * 10)
    if p.alt:       # the scarf that was meant for somebody else
        w = p.s
        c.part(limb([(17, 47, 2.6), (28, 50, 3.2), (39, 48.5, 3), (44, 45, 2.4)]), "red", con=1.15)
        for x in (22, 29, 36, 42):
            c.line([(x, 46), (x - 1, 52)], "bone", 4, over=True)
    # the satchel and who is in it
    if p.empty != "all":
        sx, sy = 48, 54
        if p.cast:      # they heard
            cousin(c, sx + 9, sy - 7 - p.cast * 2, -1, p.alt)
        look = [0, 1, 0, -1][p.i] if p.anim == "idle" else 0
        cousin(c, sx + 1.5 + look * .6, sy - 9 - p.cast * 4 + p.hurt * 4 + p.hit - p.b * .8, look, p.alt, p.hurt > 0)
        c.part(blob([(sx - 8, sy - 6, 1), (sx + 8, sy - 6, 1), (sx + 9, sy + 4), (sx + 6, sy + 8), (sx - 6, sy + 8), (sx - 9, sy + 4)]), B, con=1.1)
        c.part(blob([(sx - 8, sy - 6, 1), (sx + 8, sy - 6, 1), (sx + 8, sy - 1), (sx, sy + 2), (sx - 8, sy - 1)]), B, amb=.14)
        c.part(rect(sx - 1.5, sy, 3, 4), "gold", flat=4)
    # near arm
    q = p.cast * 3 + p.wind * 2 - p.hurt * 3
    c.part(limb([(37, 50, 3.9), (35, 56, 3.6), (30.5, 56.5 - q, 3.1)]), SL, lo=2, amb=.14)
    c.part(ell(28.5, 56.5 - q, 2.9, 2.8), R, lo=2, amb=.14, line="sel" if p.alt else None, shadow=0)


# ------------------------------------------------------------------ Kite
def spoon(c):
    c.part(limb([(0, 12, 2.2), (0, 4, 1.4), (0, -15, 1.3)], smooth=False), "steel", con=1.2, amb=.15)
    c.part(ell(0, -23, 6.2, 8.8), "steel", con=1.2, amb=.15)
    c.part(ell(.4, -22.4, 3.7, 6), "steel", flat=3, line=None, shadow=0)
    c.line([(-2, -26), (-2, -21)], "steel", 5)
    c.line([(2, -19), (1, -17)], "steel", 4)


def pen(c):
    """A fountain pen the length of a lance, for correcting maps, and opinions."""
    c.part(poly([(-3, -21), (-1, -29), (0, -33), (1, -29), (3, -21)]), "gold", lo=3, con=1.2, amb=.15)
    c.line([(0, -31), (0, -25)], "gold", 0)
    c.px(0, -24, "gold", 1)
    c.part(limb([(0, -20, 2.4), (0, -14, 3)], smooth=False), "stone", con=1.2)
    c.part(limb([(0, -13, 3.2), (0, 9, 3.2), (0, 12, 2.4)], smooth=False), "night", con=1.3, amb=.16)
    c.line([(-2, -11), (-2, 8)], "night", 5)
    for y in (-13, 0):
        c.part(limb([(-3, y, 1.1), (3, y, 1.1)], smooth=False), "gold", con=1.2, amb=.1)


def paper_hat(c):
    c.part(poly([(-14, 0), (-2, -15), (12, 0)]), "bone", flat=4)
    c.part(poly([(-2, -15), (12, 0), (0, 0)]), "bone", flat=3, line=None, shadow=0)
    c.part(blob([(-18, -5, 1), (0, -2), (17, -5, 1), (14, 4, 1), (0, 6), (-15, 4, 1)]), "bone", flat=5)
    for y, x0, x1 in ((1, -12, -4), (3, -11, -6), (1, 3, 12), (3, 3, 8)):
        c.line([(x0, y), (x1, y)], "bone", 3)


def teacup(c):
    """The good china, worn with a captain's tilt."""
    c.part(ell(13, -6, 5, 5) - ell(13, -6, 2.4, 2.4), "bone", con=1.1, amb=.1)
    c.part(blob([(-6, -14, 1), (6, -14, 1), (6, -11, 1), (-6, -11, 1)]), "bone", lo=3, amb=.05)
    m = c.part(blob([(-14, 3, 1), (-12, -6), (-7, -12), (7, -12), (12, -6), (14, 3, 1), (0, 6)]), "bone", lo=3, con=1.1, amb=.1)
    c.line([(-13, 1), (-7, 3), (0, 4), (7, 3), (13, 1)], "gold", 4, smooth=True, over=True)
    c.line([(-12, -2), (-6, 0), (0, 1), (6, 0), (12, -2)], "blue", 3, smooth=True, over=True)
    for x, y in ((-6, -6), (3, -5)):
        c.stamp(x, y, [".u.", "uyu", ".u."])
    c.stamp(-2, -7, ["u"]); c.stamp(7, -7, ["u"])


@creature("ptero_alt", 64, 64, flip=True, cast=True, lunge=8, lean=.07, alt=True)
@creature("ptero", 64, 64, flip=True, cast=True, lunge=8, lean=.07)
def ptero(c, p):
    """Kite: a pterosaur who has read about knights. The hat is yesterday's news, the spoon is somebody's."""
    # hide, wing skin, scarf, crest stripe, crest edge, goggles, lens
    R, WG, SC, C1, C2, GO, LN = ("teal", "gold", "red", "gold", "red", "steel", "ember") if p.alt else ("plum", "pink", "bone", "pink", "gold", "gold", "teal")
    w = p.s * 1.3
    o = max(p.cast, min(1, p.hit * 1.3))        # wings flung open

    def spread(x, y, k, amb):
        """An open wing with its shoulder at (x, y), drawn trailing to the right."""
        def q(*v):
            return [(x + a * (.5 + .5 * k), y + b * k + (1 - k) * abs(a) * .3, *s) for a, b, *s in v]
        P = q((0, 0, 1), (13, -6), (22, -17, 1), (32, -15), (41, -5, 1), (31, -1), (29, 7, 1), (20, 4), (14, 11, 1), (4, 9))
        c.part(blob(P), WG, con=1, amb=amb)
        for a, b in (((22, -15), (28, 5)), ((20, -13), (14, 9))):
            c.line([t[:2] for t in q(a, b)], WG, 1, over=True)
        c.part(limb([(*t[:2], r) for t, r in zip(q((3, 1), (13, -5), (22, -16)), (3, 2.4, 2))]), R, amb=amb + .1)
        c.part(limb([(*t[:2], r) for t, r in zip(q((22, -16), (32, -15), (41, -5)), (2, 1.5, .8))]), R, amb=amb + .1)

    # feet
    if p.pose == "fly":
        for x, y in ((41, 60), (45, 57)):
            c.part(limb([(x - 6, y - 4, 2.8), (x + 4, y, 2.2), (x + 11, y - 1, 1.6)]), R, amb=0)
            c.stamp(x + 11, y - 2, ["w.w", "W.W"])
    for x, amb in () if p.pose == "fly" else ((22, -.1), (34, .05)):
        c.part(limb([(x, 58, 2.6), (x - 1, 61, 2), (x - 6, 61.4, 1.7)]), R, amb=amb)
        c.stamp(x - 8, 61, ["w.w", "W.W"])
    if p.cast:          # the far wing, flung out the other way
        with c.at(sx=-1.2, sy=1.2, cx=22, cy=46):
            spread(22, 45, p.cast, -.2)
    if o > .3:
        with c.at(sx=1 + .2 * p.cast, cx=36, cy=46):
            spread(36, 46, o, 0)
    # weapon and far arm
    hx, hy, rot = mix(p, (-1, 48, -8), (7, 50, -52), (-8, 49, -80), (3, 34, 6))
    hy += p.b * .5
    if p.hand:
        hx, hy, rot = p.hand
    if p.hold or not p.empty:
        with c.at(dx=hx, dy=hy, rot=rot):
            (p.hold or (pen if p.alt else spoon))(c)
    c.part(limb([(20, 48, 3.6), ((20 + hx) / 2 + 1, (48 + hy) / 2 + 3.5 * (1 - p.hit), 3), (hx, hy, 2.9)]), R, amb=-.02)
    body = c.part(blob([(17, 47), (25, 40), (38, 40), (45, 48), (44, 57), (36, 61.5), (24, 61), (17, 55)]), R, lo=2, amb=.1)
    c.mark(blob([(8, 42), (24, 42), (31, 50), (30, 60), (24, 66), (8, 66)]), "bone", within=body)
    if o <= .3:         # folded: elbow back, long finger trailing
        k = p.wind * 3 + p.hurt * 2
        c.part(blob([(36, 45, 1), (47, 42), (56 + k, 46), (63 + k, 61, 1), (56 + k, 58), (52 + k, 62.4, 1), (46, 57), (37, 59, 1)]), WG, con=1)
        c.line([(50, 47), (56 + k, 57)], WG, 1, over=True)
        c.part(limb([(38, 46, 3), (49, 44, 2.6), (57 + k, 50, 1.9), (63 + k, 61, .8)]), R, amb=.1)
    if p.alt:           # everything went back to its owners; a proper chart instead, and it is his own
        c.line([(20, 46), (30, 50), (38, 54)], "fur", 1, w=2)
        with c.at(dx=44, dy=53, rot=28):
            c.part(limb([(0, -11, 3.6), (0, 8, 3.6)], smooth=False), "bone", con=1.15, amb=.05)
            c.part(ell(0, -13.5, 3.8, 2), "bone", flat=5)
            c.stamp(-1, -14, ["bb"])
            c.part(limb([(-3.4, -2, 1.3), (3.4, -2, 1.3)], smooth=False), "red", con=1.1)
            c.line([(-1, -9), (1, -7), (-1, -5)], "blue", 3, over=True)
            c.line([(-1, 3), (1, 5)], "blue", 3, over=True)
    elif p.empty != "all":
        c.line([(20, 46), (30, 50), (38, 54)], "fur", 1, w=2)
        c.part(ell(46, 48.4, 3.4), "gold", con=1.2, amb=.15)
        c.px(45, 47, "gold", 2)
        c.part(ell(40, 49, 2.6), "teal", lo=3, con=1.2, amb=.15)
        c.part(blob([(35, 50, 1), (48, 49, 1), (50, 57), (46, 61.4), (37, 61.4), (34, 57)]), "fur", con=1.1)
        c.part(blob([(35, 50, 1), (48, 49, 1), (48, 53), (42, 56), (35, 54)]), "fur", amb=.14)
        c.part(rect(40, 54.5, 3, 3.4), "gold", flat=4)
    # scarf tail
    s = 3 * p.hit + p.cast * 2 - p.hurt * 2
    c.part(blob([(36, 40), (46, 39 - s + w * .5), (54, 35 - s - w * .5), (62, 37 - 2 * s - w, 1), (59, 40 - s - w), (61, 44 - s - w, 1), (53, 42 - s), (45, 44 + w * .5), (36, 47)]), SC, con=1.1)
    with c.at(dy=p.b * .5, rot=-3 * p.hit + 4 * p.wind + 6 * p.hurt + 4 * p.cast - p.nod, cx=30, cy=42):
        # crest: a sail that enters rooms first
        with c.at(rot=p.s * 1.6 + p.hit * 4, cx=42, cy=22):
            cr = c.part(blob([(26, 14), (40, 6), (53, 1), (62, -2), (70, -8, 1), (72, 1), (67, 13), (58, 24), (48, 33), (36, 34)]), R, lo=2, amb=.02)
            c.mark(blob([(46, 26), (58, 12), (68, -9), (84, -8), (76, 16), (52, 40)]), C1, within=cr)
            c.mark(blob([(54, 28), (64, 13), (69, -7), (84, -8), (78, 16), (58, 36)]), C2, within=cr)
            for q in ([(40, 12), (53, 7), (65, -2)], [(46, 19), (57, 12), (67, 2)]):
                c.line(q, R, 1, smooth=True, over=True)
        c.part(blob([(7, 31), (10, 20), (20, 12), (34, 12), (45, 20), (48, 32), (42, 42), (29, 46), (14, 43)]), R, lo=2, amb=.06)
        # beak: long and straight, two small teeth, growing out of the brow rather than stuck on
        with c.at(rot=-p.mouth * 14, cx=24, cy=41):
            c.part(blob([(25, 39), (12, 40), (2, 42.4), (12, 45.5), (23, 44.5)]), "gold", amb=-.12)
            if p.mouth > .25:
                c.part(blob([(24, 39.5), (8, 41), (22, 42.5)]), "pink", hi=3, line=None, shadow=0)
        bk = c.part(blob([(15, 27), (20, 25.5), (26, 31), (27, 38.5), (18, 41), (7, 42), (-1, 43), (-2.6, 41), (5, 35.6)]), "gold", con=1.15, amb=.1)
        c.mark(blob([(10, 20), (30, 20), (32, 44), (24, 43), (21, 36), (16, 33), (11, 31)]), R, within=bk)
        c.line([(0, 42), (9, 41), (18, 40), (26, 39), (30, 36)], "gold", 0, smooth=True)
        c.line([(9, 35), (12, 33)], "gold", 1)
        for x, y in ((2, 43), (7, 42)):
            c.stamp(x, y, ["ww", ".w"])
        eyes(c, p, 23, 28, 7)
        blush(c, 40, 36, 5 if p.alt else 4)
        # goggles on the brow
        c.line([(10, 17), (24, 14), (38, 14), (46, 20)], "fur", 1, w=3, smooth=True)
        for x, y, r in ((14.5, 15.5, 4.2), (28, 14, 5.8)):
            c.part(ell(x, y, r, r * .95), GO, con=1.3, amb=.05)
            c.part(ell(x, y, r * .62, r * .6), LN, flat=3, line=None, shadow=0)
            c.stamp(x - 2, y - 3, ["CCc", "Cc."], keys={"c": (LN, 4), "C": (LN, 5)})
        soften(c, R)
        if not p.bare:
            with c.at(dx=31, dy=6 - p.hurt * 3 - p.hit, rot=11 + p.s + p.hurt * 9, sx=.92):
                (teacup if p.alt else paper_hat)(c)
    # scarf collar; a watch, or a compass, for a medal
    c.part(limb([(17, 45.5, 2.8), (27, 48, 3.4), (38, 45, 3), (42, 42, 2.4)]), SC, con=1.15, amb=.03)
    c.line([(20, 46), (28, 49), (36, 47)], SC, 2, smooth=True)
    c.part(ell(24, 55 + w * .2, 3.6, 3.6), "steel" if p.alt else "gold", con=1.2)
    c.part(ell(24, 55 + w * .2, 2.2, 2.2), "bone", flat=5, line=None, shadow=0)
    c.stamp(24, 53 + w * .2, ["r.", "kk"] if p.alt else ["k.", "kk"])
