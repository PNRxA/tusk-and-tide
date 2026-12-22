from .base import *
from .base import _hash, _sh

G = "saltmarsh"


def barnacle(c, x, y, r, open_=0.0, ramp="bone", amb=0.0, feather="pink"):
    """Little volcano of plates; open_ lets the feathery legs out."""
    if open_ > 0:
        for a in (-46, -22, 0, 22, 46):
            t = math.radians(a - 90)
            L = r * (.7 + 1.1 * open_)
            q = [(x, y - r * 1.1), (x + math.cos(t) * L * .6, y - r * 1.1 + math.sin(t) * L * .7), (x + math.cos(t) * L * 1.25, y - r * 1.1 + math.sin(t) * L * .75)]
            c.line(q, feather, 4 if a <= 0 else 3, smooth=True)
    c.part(poly([(x - r, y), (x - r * .55, y - r * 1.15), (x + r * .55, y - r * 1.15), (x + r, y)]), ramp, amb=amb, con=1.1)
    c.part(ell(x, y - r * 1.12, r * .58, max(1, r * .28)), "stone", lo=0, hi=1, line=None, shadow=0)
    if r > 3:
        for k in (-.45, .1, .55):
            c.line([(x + k * r * .8, y - r * .9), (x + k * r * 1.5, y - 1)], ramp, 2)


def sparks(c, pts, p, ramp="gold"):
    for k, (x, y) in enumerate(pts):
        if (p.i + k) % 2 == 0 or p.anim != "idle":
            c.stamp(x, y, [["..e", ".e.", "eee", ".e.", "e.."], ["e..", "ee.", ".ee", "..e"]][k % 2], keys={"e": (ramp, 5)})
        else:
            c.stamp(x + 1, y + 1, [".e", "e."], keys={"e": (ramp, 4)})


@creature("mudskipper", 64, 50, group=G, lunge=11)
def mudskipper(c, p):
    """All swagger, no neck."""
    R = "moss"
    w = p.s
    hop = p.hit * 9 - p.wind * 2
    with c.at(dy=-hop, rot=p.wind * 6 - p.hit * 8, cx=32, cy=46):
        # tail, curled for the spring
        c.part(limb([(40, 40, 7), (50, 43, 4.6), (57, 39 + w, 2.8)]), R, tex=scales(.12))
        c.part(blob([(54, 40 + w), (58, 30 + w), (65, 26 + w * 2, 1), (64, 36 + w), (67, 44 + w, 1), (58, 43 + w)]), "blue", con=1.1)
        for y in (32, 36, 40):
            c.line([(58, 38 + w), (64, y + w)], "blue", 1, over=True)
        # two flag-like dorsal fins
        c.part(blob([(37, 32), (40, 14 + w), (47, 8 + w, 1), (49, 18), (55, 20 + w, 1), (52, 35)]), "blue", con=1.15)
        for a, b in (((40, 31), (45, 12)), ((44, 32), (49, 20)), ((48, 34), (53, 23))):
            c.line([a, (b[0], b[1] + w)], "blue", 1, over=True)
        for x, y in ((43, 18), (47, 25), (41, 25), (51, 28)):
            c.part(ell(x, y + w, 1.3, 1.3), "ember", flat=4, line=None, shadow=0)
        c.part(limb([(27, 33, 4), (22, 42, 3.4), (16, 47, 2.4)]), R, amb=-.3)
        b = c.part(blob([(4, 28), (8, 19), (20, 15), (34, 21), (46, 32), (44, 44), (28, 47), (12, 44), (4, 36)]), R, tex=scales(.12))
        c.mark(blob([(0, 34), (14, 37), (30, 40), (44, 44), (30, 54), (6, 50)]), "bone", within=b)
        for x, y in ((32, 25), (37, 30), (31, 32), (25, 23), (41, 36)):
            c.part(ell(x, y, 1.4, 1.1), "teal", flat=4, line=None, shadow=0)
    # arm-fin: planted like a boxer leaning on a bar
        c.part(limb([(30, 38, 5), (28, 44, 3.6)], smooth=False), R, amb=.06)
        c.part(blob([(32, 41), (30, 47), (24, 49.5, 1), (15, 49.5, 1), (20, 44), (26, 40)]), "gold", amb=-.02, con=1.1)
        for x in (18, 22, 26):
            c.line([(28, 42), (x, 48)], "gold", 1, over=True)
        # wide smug mouth
        m = p.mouth
        if m > .3:
            c.part(blob([(4, 31), (14, 33), (25, 30), (20, 33 + m * 6), (9, 34 + m * 6)]), "pink", hi=2, line=None, shadow=0)
            c.stamp(8, 32, ["w.w..w.w"])
        else:
            c.line([(4, 32), (10, 35), (18, 34), (24, 30), (25, 28)], R, 0)
            c.line([(6, 34), (11, 36), (18, 35)], "bone", 5)
        c.stamp(4, 25, ["k", "k"])
        # periscope eyes
        for x, y, a in ((21, 10, -.15), (13, 11, .08)):
            c.part(limb([(x, y + 7, 3.6), (x, y, 5)], smooth=False), R, amb=a)
            c.part(ell(x - .6, y, 3.8, 3.7), "bone", flat=5, line="sel", shadow=0)
            if p.blink:
                c.part(ell(x - .6, y, 3.8, 3.7), R, lo=3, line=None, shadow=0); c.line([(x - 4, y + 1), (x + 3, y + 1)], R, 0)
            else:
                c.stamp(x - 3, y - 1, ["kkk", "kwk", "kkk"]); c.part(ell(x - .6, y - 2.6, 4, 2), R, lo=3, line=None, shadow=0); c.line([(x - 4, y - 1), (x + 3, y - 1)], R, 0)
    if p.hit > .5:
        drops(c, ((40, 40), (48, 42), (54, 38)), "blue")


@creature("hermit_hoarder", 84, 62, group=G, lunge=7, lean=.04)
def hermit_hoarder(c, p):
    """A hermit crab that found a treasure chest and considers the matter settled."""
    R = "pink"
    w = p.s
    for k, x in enumerate((60, 50, 40)):
        s = 1 if (p.i + k) % 2 and p.anim == "idle" else 0
        c.part(limb([(x - 6, 44, 3), (x + 1, 47 - s, 2.6), (x - 3, 60, 1.4)], smooth=False), R, amb=-.2 + k * .06)
    # chest
    with c.at(rot=9 + w * .8 + p.wind * 4 - p.hit * 5, cx=56, cy=50):
        lid = p.mouth * 10 + 5
        c.part(blob([(38, 24), (52, 18), (66, 19), (78, 25), (74, 32), (42, 32)]), "gold", con=1.2, tex=pebbles(.3, 4))
        for x, y in ((46, 21), (56, 18), (66, 20), (72, 24), (51, 25), (61, 24)):
            c.stamp(x, y, [".YY.", "YyyY", ".yy."], keys={"y": ("gold", 3), "Y": ("gold", 5)})
        c.stamp(67, 15, [".C.", "CcC", "ctc", ".t."])
        with c.at(rot=lid * .5, cx=80, cy=26, dy=-lid * .35):
            c.part(blob([(34, 20, 1), (36, 8), (46, 1), (66, 1), (77, 8), (80, 20, 1)]), "fur", con=1.05, tex=bark(.1, 4))
            for y in (7, 13):
                c.line([(37, y), (78, y)], "fur", 1, over=True)
            for x in (42, 70):
                c.part(blob([(x - 3, 20, 1), (x - 2, 6), (x, 1, 1), (x + 5, 1, 1), (x + 4, 7), (x + 3, 20, 1)]), "gold", con=1.1)
            c.part(rect(34, 18, 46, 3.4), "gold", con=1.1)
        c.part(poly([(36, 30), (80, 30), (78, 53), (40, 53)]), "fur", con=.9, tex=bark(.1, 4, 3))
        for y in (37, 44):
            c.line([(37, y), (79, y)], "fur", 1, over=True)
        for x in (43, 71):
            c.part(rect(x - 3, 30, 6, 23), "gold", con=1.1)
            c.px(x, 34, "gold", 1); c.px(x, 48, "gold", 1)
        c.part(rect(36, 29, 44, 3.4), "gold", con=1.1)
        c.part(rect(54, 30, 8, 9), "gold", amb=.1); c.stamp(56, 33, [".kk.", ".kk.", "..k."])
    # soft front of the crab squeezing out of the keyhole end
    b = c.part(blob([(22, 38), (30, 30), (42, 32), (46, 44), (40, 54), (28, 54), (21, 47)]), R, tex=pebbles(.12, 4))
    c.mark(blob([(20, 46), (30, 47), (42, 50), (34, 60), (22, 56)]), "bone", within=b)
    for x, y in ((36, 35), (40, 40), (33, 39)):
        c.px(x, y, R, 5)
    # legs, near
    for k, (x, tx) in enumerate(((40, 42), (33, 32))):
        c.part(limb([(x, 48, 3.2), (x + 5, 46, 2.8), (tx, 60, 1.5)], smooth=False), R, amb=.02)
    # eyestalks
    for x, y, a in ((33, 16, -.15), (25, 17, .05)):
        c.part(limb([(x + 2, 34, 2), (x, y + 3, 1.8)], smooth=False), R, amb=a)
        c.part(ell(x - .5, y, 4.2, 4.4), "bone", flat=5)
        if p.blink:
            c.part(ell(x - .5, y, 4.2, 4.4), R, lo=3); c.line([(x - 4, y + 1), (x + 3, y + 1)], R, 0)
        else:
            c.stamp(x - 4, y - 1, ["kk", "kk", "kk"]); c.line([(x - 5, y - 5 + (x == 25)), (x + 3, y - 3)], R, 1, w=2)
    c.line([(24, 40), (14, 34 + w), (6, 36 + w)], R, 3, smooth=True); c.line([(25, 38), (17, 28 - w), (9, 27 - w)], R, 4, smooth=True)
    c.stamp(23, 45, ["k.k.k", ".k.k."])
    # claws: far one hugs a coin, near one is a very big no
    c.part(limb([(26, 48, 3), (17, 53, 3)], smooth=False), R, amb=-.2); c.part(ell(13, 53, 5.4, 4), R, amb=-.12)
    c.stamp(7, 48, [".YY.", "YyyY", "YyyY", ".YY."], keys={"y": ("gold", 3), "Y": ("gold", 5)})
    q = p.hit
    with c.at(dx=-q * 6, dy=-p.wind * 5 - q * 2, rot=p.wind * 22 - q * 6, cx=28, cy=44):
        c.part(limb([(30, 44, 3.6), (20, 44, 3.6)], smooth=False), R, amb=.05)
        c.part(blob([(22, 48), (12, 49), (3, 43), (1, 38, 1), (10, 41), (20, 42)]), R, amb=-.03)
        with c.at(rot=p.mouth * 24, cx=20, cy=42):
            c.part(blob([(24, 46), (16, 43), (8, 40), (-1, 36, 1), (3, 27), (12, 24), (22, 28), (27, 38)]), R, con=1.1, amb=.06, tex=pebbles(.12, 4))
            for x, y in ((4, 38), (8, 40), (12, 41)):
                c.px(x, y, "bone", 5)


@creature("marsh_heron", 72, 92, group=G, lunge=9, lean=.05, breathe=.012)
def marsh_heron(c, p):
    """Has been standing there since Tuesday. You are what it was waiting for."""
    R = "steel"
    w = p.s
    # standing leg and tucked leg
    c.part(limb([(44, 54, 2.8), (47, 70, 1.5), (43, 89, 1.5)], smooth=False), "gold", amb=-.02)
    c.part(ell(47, 70, 2.3, 2.3), "gold", amb=.05)
    for a in (-7, -1, 6):
        c.line([(43, 89), (43 + a, 91)], "gold", 3)
    c.part(limb([(38, 54, 2.8), (32, 63, 1.5), (43, 66, 1.4)], smooth=False), "gold", amb=-.15); c.line([(43, 66), (47, 69)], "gold", 2)
    # tail and body
    F = feathers(.2, 6, 5)
    c.part(blob([(52, 44), (62, 50), (70, 60, 1), (62, 60), (66, 65, 1), (52, 58)]), "ash", tex=F)
    b = c.part(blob([(28, 42), (36, 34), (50, 37), (62, 48), (60, 57), (46, 61), (33, 56)]), R, tex=F)
    c.mark(blob([(24, 46), (32, 48), (40, 60), (28, 62)]), "bone", within=b)
    # S-bend neck: strikes straight
    q, u = p.hit, p.wind
    if q > .5:
        N = [(34, 44, 5.4), (24, 38, 4), (12, 38, 3.2), (4, 40, 3.2)]
        hx, hy, rt = 2, 40, -8
    else:
        N = [(34, 45, 6), (26, 40, 5), (27 + u * 5, 31, 3.8), (35 + u * 9, 23, 3.2), (32 + u * 11, 14 + u * 5, 3), (28 + u * 10, 9 + u * 5, 3.2)]
        hx, hy, rt = 28 + u * 10, 9 + u * 5 + w * .5, -2
    # chest plumes
    for k in range(5):
        c.line([(29 + k * 1.6, 44), (25 + k * 1.8, 56 + (k % 2) * 4 + w)], "bone", 4 if k % 2 else 3, w=2)
    nk = c.part(limb(N), R, amb=.02)
    c.line([(x - 2, y + 1) for x, y, *_ in N[:-1]], "ash", 2, smooth=True, over=True)
    # wing cloak
    fl = u * 5 + q * 9
    c.part(blob([(34, 38), (46, 35 - fl * .4), (60, 45 - fl), (68, 58 - fl * 1.2, 1), (58, 56 - fl * .4), (58, 62 - fl * .5, 1), (48, 57), (38, 52)]), R, tex=F, amb=.1)
    c.part(blob([(52, 50 - fl * .5), (64, 53 - fl), (71, 63 - fl * 1.2, 1), (62, 61 - fl * .8), (60, 66 - fl * .6, 1), (50, 58)]), "ash", amb=.05, tex=F)
    # head
    with c.at(dx=hx - 28, dy=hy - 9, rot=rt, cx=28, cy=9):
        c.part(blob([(30, 4), (42, 6 + w), (54, 13 + w * 1.5, 1), (41, 10 + w), (48, 18 + w, 1), (34, 11)]), "ash", con=1.1)       # crest plumes
        with c.at(rot=-p.mouth * 12, cx=24, cy=11):
            c.part(poly([(26, 10), (24, 14), (-6, 13)]), "gold", amb=-.12)
        c.part(blob([(20, 7), (25, 2), (33, 3), (37, 8), (33, 14), (24, 14)]), R, amb=.1)
        c.mark(blob([(22, 1), (34, 0), (40, 8), (30, 6)]), "ash")
        c.part(poly([(24, 6), (25, 12), (-9, 11.5)]), "gold", con=1.1, amb=.1)
        c.line([(-6, 11), (24, 11)], "gold", 1)
        eye(c, 24, 5, "e", 4, "angry", p.blink)
    # a fish that got too close, in bones, at its foot
    c.part(ell(43, 91.4, 14, 1.4), "blue", flat=3, line=None, shadow=0)


@creature("barnacle_cluster", 72, 60, group=G, lunge=5, lean=.04)
def barnacle_cluster(c, p):
    """One of them does the talking."""
    w = p.s
    c.part(blob([(3, 58), (6, 47), (18, 40), (36, 36), (56, 40), (67, 47), (70, 58)]), "stone", tex=rock(9, .3, .2, 4), amb=-.08)
    c.part(blob([(8, 58), (16, 53), (30, 56), (46, 53), (62, 57), (64, 59), (6, 59)]), "fern", hi=3, line=None, shadow=0)
    o = lambda k: max(0, (0.3 + .4 * math.sin((p.i if p.anim == "idle" else 0) * math.pi / 2 + k)) + p.hit * .7 - p.wind * .5 - p.hurt * .6)
    barnacle(c, 56, 42, 9, o(1), "bone", -.1)
    barnacle(c, 14, 45, 7, o(3), "bone", -.1)
    # the big one: eye in the crater, mouth split through the plates
    g = 1 + p.hit * .12 - p.wind * .05
    with c.at(sx=g, cx=34, cy=58):
        X, Y, T = 34, 56, 24
        for a in (-68, -40, -12, 14, 42, 70):             # combing arms
            t = math.radians(a - 90 + w * 2); L = 12 + 5 * o(a) + p.hit * 5
            bx, by = X + math.sin(math.radians(a)) * 8, T - 1
            q = [(bx, by, 1.7), (bx + math.cos(t) * L * .6, by + math.sin(t) * L * .6, 1.5), (bx + math.cos(t) * L + (4 if a > 0 else -4), by + math.sin(t) * L * .85, .7)]
            c.part(limb(q), "pink", amb=.08 if a < 20 else -.1)
        c.part(blob([(X - 21, Y + 2, 1), (X - 16, Y - 16), (X - 12, T, 1), (X + 12, T, 1), (X + 17, Y - 14), (X + 22, Y + 2, 1)]), "bone", con=1.15)
        for q in ([(X - 6, T), (X - 10, Y - 14), (X - 13, Y)], [(X + 6, T), (X + 9, Y - 14), (X + 11, Y)]):
            c.line(q, "bone", 1); c.line([(x + 1, y) for x, y in q], "bone", 5)
        c.part(ell(X, T + .5, 12, 4.4), "stone", lo=0, hi=1)
        if p.blink:
            c.part(ell(X - 1, T + 1, 9, 4.6), "pink", hi=3); c.line([(X - 9, T + 2), (X + 7, T + 2)], "pink", 0)
        else:
            c.part(ell(X - 1, T + 1, 9.4, 6.8), "gold", flat=5)
            c.part(ell(X - 4, T + 1.5, 3.6, 4.2), "ember", flat=3, line=None, shadow=0); c.stamp(X - 6, T - 1, ["kkk", "kwk", "kkk", "kkk"])
            c.part(blob([(X - 13, T - 4, 1), (X - 4, T - 6), (X + 10, T - 3, 1), (X + 9, T), (X - 4, T - 1), (X - 11, T + 1)]), "bone", amb=-.2, hi=3)
        m = p.mouth
        c.part(blob([(X - 13, Y - 14), (X, Y - 12), (X + 13, Y - 15), (X + 9, Y - 7 + m * 5), (X - 9, Y - 7 + m * 5)]), "stone", lo=0, hi=1, line=None, shadow=0)
        c.stamp(X - 11, Y - 14, ["WwW.....WwW.....WwW", "Ww...WwW....WwW...W", ".w....w......w.....", ])
    for k, (x, y, r) in enumerate(((8, 58, 6), (24, 59, 5), (50, 59, 6), (63, 58, 7))):
        barnacle(c, x, y, r, o(k + 2) * .8, "bone", .04)


def _gull(c, x, y, s, p, k, fly=False, patch=False, card=False):
    """One gull. s = size."""
    w = p.s if k % 2 else -p.s
    with c.at(dx=x, dy=y, sx=s):
        if fly:
            f = [-.6, .4, 1, .3][(p.i + k) % 4] if p.anim == "idle" else (-1 if p.wind else .7)
            for sd, a in ((1, -.2),):
                c.part(blob([(-4, -3), (-12, -13 + f * 7), (-24, -17 + f * 13, 1), (-15, -8 + f * 9), (4, 2)]), "steel", amb=a); c.part(blob([(-18, -15 + f * 10), (-24, -17 + f * 13, 1), (-17, -10 + f * 10)]), "stone", line=None, shadow=0)
        else:
            for lx in (-1, 4):
                c.part(limb([(lx, 8, 1.3), (lx, 16, 1.2)], smooth=False), "ember"); c.line([(lx - 4, 17), (lx + 1, 17)], "ember", 3)
        c.part(blob([(8, 0, 1), (18, 1 + w), (17, 5 + w, 1), (8, 7)]), "stone", amb=-.05)
        b = c.part(blob([(-10, 0), (-6, -6), (6, -6), (13, 1), (6, 9), (-6, 9)]), "bone", con=1.0)
        if fly:
            f = [-.6, .4, 1, .3][(p.i + k) % 4] if p.anim == "idle" else (-1 if p.wind else .7)
            c.part(blob([(-3, -4), (6, -15 + f * 7), (17, -17 + f * 10), (32, -10 + f * 15, 1), (20, -7 + f * 9), (10, 3)]), "steel", amb=.1, tex=feathers(.15, 5, 4)); c.part(blob([(21, -16 + f * 11), (32, -10 + f * 15, 1), (22, -8 + f * 10)]), "stone", line=None, shadow=0)
        else:
            c.part(blob([(-4, -3), (8, -4), (17, 3, 1), (6, 6), (-2, 4)]), "steel", amb=.05, tex=feathers(.15, 5, 4)); c.part(poly([(11, 0), (18, 3), (10, 4)]), "stone", line=None, shadow=0)
        # head
        c.part(ell(-10, -8, 7, 6.6), "bone", amb=.1)
        c.part(limb([(-8, -2, 5), (-10, -6, 5)], smooth=False), "bone", line=None, shadow=0, lo=4)
        with c.at(rot=-p.mouth * 22, cx=-15, cy=-6):
            c.part(poly([(-14, -6), (-24, -4), (-14, -3)]), "gold", amb=-.1)
        c.part(blob([(-14, -10, 1), (-22, -9), (-27, -4, 1), (-22, -5.5), (-14, -5, 1)]), "gold", con=1.1, amb=.08)
        c.px(-24, -5, "red", 3); c.px(-23, -5, "red", 3)
        if patch:
            c.part(blob([(-14, -11), (-9, -12), (-8, -8), (-12, -6)]), "stone", lo=0, hi=1, line=None); c.line([(-12, -11), (-4, -13)], "stone", 0); c.line([(-9, -8), (-4, -5)], "stone", 0)
        elif p.blink:
            c.stamp(-14, -9, ["kkk"])
        else:
            c.stamp(-15, -12, ["kk...", ".kkk.", ".wke.", ".kke."])
    if card:
        c.stamp(x - 31 * s, y - 13 * s, ["kkkkkkk", "kWuUuWk", "kWUwUWk", "kWuUuWk", "kWWWWWk", "kWbbbWk", "kWWWWWk", "kWbbWWk", "kkkkkkk"])


@creature("gull_gang", 88, 70, group=G, lunge=8, lean=.03)
def gull_gang(c, p):
    """Three gulls, one plan, and it is your lunch."""
    _gull(c, 50, 20 + p.q * 1.6 - p.hit * 4, .95, p, 1, fly=True)
    _gull(c, 70, 53, .95, p, 2)
    if p.anim != "idle":
        _gull(c, 36 - p.hit * 8, 51 - p.hit * 6, 1.1, p, 0, patch=True, card=True)
    else:
        _gull(c, 36, 51, 1.1, p, 0, patch=True, card=True)
    # a half-eaten something
    c.stamp(48, 65, [".OO.", "OoOW", "WWWW"])


@creature("eel_coil", 76, 62, group=G, lunge=9, lean=.06)
def eel_coil(c, p):
    """A spring with teeth and roughly six hundred volts."""
    R = "teal"
    w = p.s
    k = p.wind * -3 + p.hit * 4
    # coils stacked like rope, back halves first
    L = ((38, 54, 27, 6.6), (39, 45 - k * .3, 22, 6.2), (40, 37 - k * .6, 17, 5.6))
    for x, y, rx, r in L:
        c.part(limb([(x + rx * math.cos(t), y - 4 + math.sin(t) * 4, r) for t in [math.pi + i * math.pi / 8 for i in range(9)]]), R, amb=-.3)
    c.part(limb([(62, 54, 5.5), (70, 48, 3.6), (73, 38 + w, 2), (69, 32 + w, .8)]), R)
    for x, y, rx, r in L:
        t_ = [i * math.pi / 10 for i in range(11)]
        m = c.part(limb([(x + rx * math.cos(t), y + math.sin(t) * 3.5, r) for t in t_]), R, con=1.1)
        for i in range(1, 10, 2):
            t = i * math.pi / 10
            c.mark(ell(x + rx * math.cos(t), y + math.sin(t) * 3.5, 2.4, r + 2), "gold", d=1, within=m)
    # neck
    if p.hit > .5:
        N, hx, hy = [(48, 34, 5.6), (42, 24, 5.4), (30, 22, 5.4), (20, 24, 5.4)], 18, 24
    else:
        N, hx, hy = [(50, 34, 5.6), (56 + p.wind * 3, 24, 5.4), (46 + p.wind * 5, 13, 5.2), (33 + p.wind * 7, 13 + w * .5, 5.4)], 31 + p.wind * 7, 14 + w * .5
    if p.hit <= .5:
        u = p.wind * 5
        c.part(blob([(36 + u, 10), (42 + u, 3 + w, 1), (47 + u, 6), (54 + u, 3, 1), (56 + u, 10), (65 + u, 11, 1), (62 + u, 18), (67 + u, 23, 1), (60, 28), (52, 20)]), "blue", con=1.1)
    m = c.part(limb(N), R, con=1.1)
    for i, (x, y, r) in enumerate(N[:3]):
        c.mark(ell(x - 1, y, 3, 7, 40 - i * 30), "gold", d=1, within=m)
    with c.at(dx=hx - 30, dy=hy - 14, rot=p.wind * 8, cx=30, cy=14):
        with c.at(rot=-p.mouth * 22 - 4, cx=30, cy=17):
            c.part(blob([(34, 15), (20, 19), (7, 19), (9, 23), (24, 25), (35, 22)]), "gold", amb=-.06)
            c.part(blob([(32, 16), (12, 20), (26, 21)]), "red", hi=2, line=None, shadow=0)
            teeth(c, [(10, 19), (24, 18)], 4, 2, up=True)
        c.part(blob([(4, 15), (10, 10), (20, 8), (30, 5), (39, 10), (38, 19), (28, 20), (12, 19)]), R, con=1.1, amb=.06)
        teeth(c, [(7, 19), (26, 20)], 4, 3, big=(1,))
        c.stamp(7, 13, ["k", "k"])
        c.mark(ell(34, 12, 3, 9, 15), "gold", d=1)
        eye(c, 19, 8, "Y", 5, "angry", p.blink)
        c.part(blob([(33, 14), (40, 10 + w), (43, 16 + w, 1), (39, 21 + w, 1), (34, 19)]), "blue", con=1.1)
    sparks(c, ((8, 36), (66, 20), (12, 48), (70, 58)) + (((2, 12), (10, 30)) if p.atk else ()), p)


@creature("reed_wraith", 60, 82, group=G, fly=True, shade=0, lunge=9, lean=.07)
def reed_wraith(c, p):
    """The marsh, standing up."""
    w = p.s
    # tattered hem of loose reeds
    for k in range(15):
        x = 17 + k * 2.1
        L = 9 + (k * 5 % 7) + p.b
        c.part(limb([(x + 2, 58, 1.8), (x + 1 + w * .6, 68, 1.5), (x + (k - 7) * .5 + w * 1.5, 70 + L, .6)]), "moss" if k % 3 else "fern", amb=-.15 + (k % 2) * .15)
    # cloak: bundled rushes
    b = c.part(blob([(20, 32), (30, 24), (42, 30), (47, 46), (48, 66), (34, 70), (17, 66), (16, 46)]), "moss", tex=bark(.34, 3, 2), con=1.1)
    for y, x0, x1 in ((40, 17, 46), (53, 16, 48)):
        c.line([(x0, y), (32, y + 4), (x1, y)], "gold", 2, smooth=True, w=2); c.line([(x0, y), (32, y + 4), (x1, y)], "gold", 3, smooth=True)
    # cat-tails out of the shoulders
    for x, y, dx, L in ((40, 30, 9, 26), (44, 34, 14, 20), (37, 28, 3, 30), (46, 40, 17, 12)):
        tx, ty = x + dx + w, y - L
        c.line([(x, y), (x + dx * .4, y - L * .6), (tx, ty)], "moss", 3, smooth=True)
        c.part(limb([(tx, ty, 2), (tx + 1, ty - 6, 2)], smooth=False), "fur", con=1.1); c.line([(tx + 1, ty - 8), (tx + 1, ty - 10)], "moss", 4)
    # hood
    c.part(blob([(12, 26), (14, 13), (24, 4), (36, 2, 1), (40, 12), (42, 26), (36, 36), (20, 37)]), "moss", tex=bark(.3, 3, 8), con=1.15)
    c.part(blob([(12, 25), (15, 15), (23, 11), (30, 16), (31, 26), (25, 34), (16, 33)]), "stone", lo=0, hi=1, line=None, shadow=0)
    if p.blink:
        c.stamp(14, 22, ["tt....tt"])
    else:
        c.stamp(14, 19, ["C.....C.", "CC...CC.", "CCc.cCC.", ".cc..cc."])
        c.px(16, 21, "bone", 5); c.px(20, 21, "bone", 5)
    m = p.mouth
    c.stamp(15, 27, ["t.t.t.t", ".t.t.t."] if m < .6 else ["tttttt", "t....t", "t....t", ".tttt."])
    # near arm with a rusted sickle
    q = p.hit * 60 - p.wind * 40
    ax, ay = 8 - p.hit * 6, 44 - p.wind * 10 + p.hit * 4
    c.part(limb([(36, 38, 4), (27, 46, 3.2), (ax, ay, 2.4)]), "moss", tex=bark(.3, 3, 5), con=1.1, amb=.08)
    with c.at(dx=ax - 14, dy=ay - 44, rot=-q - 8, cx=14, cy=44):
        c.part(limb([(14, 51, 1.6), (14, 33, 1.6)], smooth=False), "fur")
        c.part(blob([(16, 34), (14, 22), (4, 15), (-9, 21, 1), (3, 21), (9, 27), (11, 35)]), "steel", con=1.3)
        c.mark(ell(6, 18, 3, 1.5), "ember", d=-1); c.mark(ell(13, 28, 1.6, 2), "ember", d=-1)
    for k in range(3):
        c.line([(ax - 2 + k * 2, ay - 1), (ax - 3 + k * 2, ay + 3)], "moss", 5)
    for k, (x, y) in enumerate(((6, 62), (52, 20), (54, 60), (4, 8))):
        o = (p.i + k) % 4
        c.stamp(x + (o % 2), y - o, ["C"] if o % 2 else ["c", "C"])


def _trilobite(c, x, y, s, R, p, k, spear=False, flag=False):
    st = ((p.i + k) % 2) if p.anim == "idle" else 0
    with c.at(dx=x, dy=y, sx=s):
        for j in range(6):
            c.line([(-9 + j * 5, 6), (-11 + j * 5 + (st if j % 2 else -st), 10)], R, 2, w=1)
        if spear:
            dx = -p.hit * 9 + p.wind * 3
            c.part(limb([(16 + dx, -9 + p.hit * 6, .9), (-30 + dx, -4 + p.hit * 3, .9)], smooth=False), "fur"); c.part(poly([(-30 + dx, -7 + p.hit * 3), (-40 + dx, -3 + p.hit * 3), (-30 + dx, -1 + p.hit * 3)]), "steel", con=1.3)
        if flag:
            c.part(limb([(8, -4, 1), (10, -28, 1)], smooth=False), "fur")
            c.part(blob([(11, -28, 1), (20, -27 + p.s), (29, -23 - p.s, 1), (25, -20), (28, -15 - p.s, 1), (18, -17 + p.s), (11, -17, 1)]), "red", con=1.1); c.stamp(16, -25, ["y.y", ".y.", "yyy"])
        b = c.part(blob([(-16, 6), (-14, -4), (-4, -10), (8, -8), (18, -1), (24, 7, 1), (10, 8)]), R, con=1.15)
        for j in range(6):          # thorax segments
            xx = -1 + j * 3.6
            c.line([(xx, -9 + j * .9), (xx + 2, -2), (xx + 1, 7)], R, 1, over=True); c.line([(xx + 1, -8 + j * .9), (xx + 3, -2)], R, 5, over=True)
        c.line([(-2, -4), (10, -3), (20, 3)], R, 2, over=True)
        c.part(blob([(-20, 7, 1), (-19, -3), (-10, -10), (-2, -9), (0, 0), (-3, 8, 1)]), R, con=1.15, amb=.08)      # head shield
        c.part(limb([(-4, 5, 2), (4, 7, 1.4), (10, 10, .5)]), R, amb=-.05)
        c.line([(-17, 5), (-24, 2 + p.s), (-28, 4)], R, 3, smooth=True); c.line([(-17, 4), (-25, -2 - p.s), (-29, -3)], R, 4, smooth=True)
        if p.blink:
            c.stamp(-14, -3, ["kkkk"])
        else:
            c.stamp(-15, -6, ["kkkk.", "wwwek", "wkkek", ".kkk."])
        c.line([(-18, 4), (-10, 4)], R, 0)


@creature("trilobite_troop", 104, 58, group=G, lunge=9, lean=.02)
def trilobite_troop(c, p):
    """Undefeated since the Cambrian."""
    _trilobite(c, 82, 49, .84, "violet", p, 1, flag=True)
    _trilobite(c, 53, 48.4, .9, "clay", p, 2)
    _trilobite(c, 21, 48, .95, "blue", p, 0, spear=True)
    # sergeant's crest
    c.part(blob([(9, 38), (10, 29), (17, 25 + p.s * .5), (25, 28, 1), (21, 33), (26, 36, 1), (16, 40)]), "red", con=1.2)


@creature("drift_jelly", 60, 80, group=G, fly=True, shade=0, lunge=8, lean=.04)
def drift_jelly(c, p):
    """Has no brain, no heart and no doubts."""
    w = p.s
    g = p.b * 1.4 - p.hit * 2 + p.wind * 2
    # long stingers
    for k, x in enumerate((16, 21, 26, 34, 39, 44)):
        L = 74 - abs(k - 2.5) * 4 - (p.hit * 8 if k < 3 else 0)
        q = [(x, 30)]
        for j in range(1, 6):
            t = j / 5
            q.append((x + math.sin(t * 5 + k + w * .8) * 3 - p.hit * 16 * t * (k < 3) + p.wind * 8 * t, 30 + (L - 30) * t))
        c.line(q, "violet", 2 + k % 2, smooth=True)
        c.line([(a + 1, b) for a, b in q[:4]], "violet", 1, smooth=True)
        for j in (2, 4):
            c.stamp(q[j][0], q[j][1], ["PP", "Pp"])
    # frilly arms
    for x, k in ((24, 0), (31, 1), (37, 2)):
        for j in range(8):
            c.part(ell(x + math.sin(j * 1.1 + k * 2 + w * .7) * 2.6 - p.hit * j * .8, 30 + j * 4, 4.4 - j * .4, 2.8), "pink", amb=.05 - j * .03 + (k == 1) * .06, line="sel", shadow=0)
    # bell
    b = c.part(blob([(8 - g, 27), (9 - g * .5, 14), (19, 4 - g * .4), (31, 1 - g * .5), (43, 5 - g * .4), (51 + g * .5, 15), (53 + g, 28), (46, 32), (38, 29), (30, 33), (22, 29), (14, 32)]), "violet", con=1.25, amb=.04)
    c.mark(ell(31, 13, 14, 8), None, d=1, within=b)
    for a, r in ((-60, 12), (-15, 13), (25, 13), (70, 12)):          # four pale rings, as moon jellies wear
        t = math.radians(a - 90)
        x, y = 31 + math.cos(t) * r * 1.2, 15 + math.sin(t) * r * .55
        c.part(ell(x, y, 4, 2.7) - ell(x, y, 2.2, 1.2), "pink", flat=4, line=None, shadow=0)
    c.line([(15, 13), (18, 8), (23, 5)], "bone", 5, w=2); c.px(14, 16, "bone", 5)
    for k in range(9):
        x = 10 + k * 5.2
        c.px(x, 28 + (k % 2) * 2, "gold", 5); c.px(x, 29 + (k % 2) * 2, "gold", 4)
    # placid face
    if p.blink:
        c.stamp(15, 20, ["kk.......kk"])
    elif p.atk or p.hurt:
        c.stamp(14, 17, ["kk.......kk.", ".kk.....kk..", ".Ck.....Ck.."])
    else:
        c.stamp(15, 18, ["kk......kk", "wk......wk", "kk......kk"])
    c.stamp(19, 23, ["k..k", ".kk."] if p.mouth < .6 else [".kk.", "kQQk", ".kk."])
    # somebody's purse, drifting along
    c.part(blob([(39, 60 + w), (43, 57 + w), (47, 60 + w), (48, 66 + w), (43, 69 + w), (38, 66 + w)]), "clay", con=1.1); c.line([(40, 60 + w), (46, 60 + w)], "gold", 4)


def salt(c, x, y, s, h=None, d=0):
    """A cube of salt in three-quarter view: x, y = bottom front corner."""
    h = s if h is None else h
    c.part(poly([(x - s, y - s * .4), (x, y), (x, y - h), (x - s, y - h - s * .4)]), "blue", flat=5 - d, line="sel", shadow=0)
    c.part(poly([(x, y), (x + s * .8, y - s * .4), (x + s * .8, y - h - s * .4), (x, y - h)]), "steel", flat=3 - d, line=None, shadow=0)
    c.part(poly([(x - s, y - h - s * .4), (x, y - h), (x + s * .8, y - h - s * .4), (x - s * .2, y - h - s * .8)]), "bone", flat=5 - d, line=None, shadow=0)
    c.line([(x, y - h), (x, y)], "blue", 4)


@creature("salt_crab", 80, 60, group=G, lunge=6, lean=.02)
def salt_crab(c, p):
    """Well preserved."""
    R = "clay"
    w = p.s
    for s_ in (-1, 1):
        for k in range(3):
            X = lambda q: 40 + s_ * q
            st = 1 if (p.i + k + (s_ > 0)) % 2 and p.anim == "idle" else 0
            c.part(limb([(X(17), 44, 3), (X(27 + k * 4), 36 + k * 5 - st, 2.6), (X(31 + k * 3 - 6 * (k == 2)), 58, 1.3)], smooth=False), R, amb=-.18 + k * .06)
    b = c.part(blob([(14, 41), (22, 31), (40, 28), (58, 31), (66, 41), (58, 51), (40, 54), (22, 51)]), R, con=1.05, tex=pebbles(.14, 4))
    c.mark(blob([(16, 47), (40, 49), (64, 47), (52, 58), (28, 58)]), "bone", within=b)
    # salt towers
    for x, y, s, h, d in ((54, 31, 7, 9, 1), (28, 30, 7, 8, 1), (41, 27, 9, 17, 0), (33, 33, 7, 12, 0), (50, 34, 8, 11, 0), (61, 37, 5, 6, 0), (20, 37, 5, 6, 0), (42, 34, 6, 6, 0)):
        salt(c, x, y - p.b * .3, s, h, d)
    # eyes on short stalks, below the salt
    for x in (32, 46):
        c.part(limb([(x, 42, 2.4), (x, 38, 2.6)], smooth=False), R)
        c.part(ell(x, 38, 3.8, 3.8), "bone", flat=5)
        if p.blink:
            c.part(ell(x, 38, 3.8, 3.8), R, lo=3); c.line([(x - 4, 38), (x + 3, 38)], R, 0)
        else:
            c.stamp(x - 3, 37, ["kkk", "kwk", "kkk"]); c.line([(x - 4, 34 + (x > 40)), (x + 3, 35 - (x > 40))], R, 0, w=2)
    m = p.mouth
    c.part(blob([(32, 46), (39, 45), (46, 46), (43, 48 + m * 4), (35, 48 + m * 4)]), "stone", lo=0, hi=1, line=None, shadow=0)
    c.stamp(34, 45, ["w.w.w.w.w", ".w.....w."])
    # raised claws, crusted
    for s_ in (1, -1):
        X = lambda q: 40 + s_ * q
        u = (p.wind * 7 - p.hit * 12) if s_ < 0 else (p.wind * 4 - p.hit * 3)
        lx = p.hit * 7 if s_ < 0 else 0
        c.part(limb([(X(20), 42, 3.6), (X(30 + lx * .5), 34 - u * .5, 3.4), (X(29 + lx), 25 - u, 3.4)]), R, amb=.02 if s_ < 0 else -.12)
        cx, cy = X(29 + lx), 18 - u
        a = .06 if s_ < 0 else -.08
        c.part(blob([(cx - s_ * 6, cy + 8), (cx - s_ * 9, cy), (cx - s_ * 6, cy - 9 + p.mouth * -2), (cx - s_ * 1, cy - 13, 1), (cx - s_ * 2, cy - 3), (cx + s_ * 2, cy + 2)]), R, amb=a, con=1.1)
        c.part(blob([(cx - s_ * 4, cy + 9), (cx + s_ * 1, cy + 1), (cx + s_ * (4 + p.mouth * 3), cy - 10, 1), (cx + s_ * 8, cy - 1), (cx + s_ * 5, cy + 8)]), R, amb=a - .05, con=1.1)
        salt(c, cx + s_ * 1, cy + 12, 5, 5)


# ---------------------------------------------------------------- elites
@creature("wreck_mimic", 116, 100, group=G, lunge=9, lean=.04)
def wreck_mimic(c, p):
    """Went down with all hands. Kept the hands."""
    R = "fur"
    w = p.s
    m = p.mouth
    # mast, yard, torn sail
    c.part(limb([(74, 44, 3), (80 + w * .6, -8, 2)], smooth=False), R, amb=-.1)
    c.part(limb([(56 + w, 2, 1.6), (104 + w, 10, 1.4)], smooth=False), R)
    sl = c.part(blob([(58 + w, 4, 1), (80, 7), (102 + w, 11, 1), (100 + w * 2, 34, 1), (93, 29), (88 + w * 2, 39, 1), (80, 31), (72 + w * 2, 38, 1), (66, 27), (56 + w * 2, 31, 1), (60, 16)]), "bone", amb=-.12, tex=bark(.12, 6, 3), con=1.1)
    c.part(ell(74 + w, 20, 3.6, 4.4), "stone", lo=0, hi=1, line=None, shadow=0); c.part(ell(91 + w, 24, 2.6, 3.4), "stone", lo=0, hi=1, line=None, shadow=0)
    c.line([(80 + w * .6, -8), (108, 46)], R, 1); c.line([(80 + w * .6, -7), (34, 30 - m * 5)], R, 1)
    c.part(blob([(81, -10), (90, -9 + w), (96, -12 - w, 1), (94, -6 - w), (82, -4)]), "red", con=1.1)
    # lower hull = lower jaw, keel in the mud
    low = c.part(blob([(6, 62 + m * 5, 1), (20, 66 + m * 3), (60, 60), (104, 58), (112, 62), (108, 80), (98, 96), (30, 98), (14, 86)]), R, tex=bark(.1, 6), con=.95)
    for y in (71, 78, 85, 91):
        c.line([(12 + (y - 70) * .5, y + 2), (40, y + 1), (80, y - 2), (110 - (y - 70) * .3, y - 5)], R, 1, smooth=True, over=True)
    # dark throat
    c.part(blob([(14, 60 + m * 3), (18, 52 - m * 3), (60, 48), (104, 48), (104, 60), (60, 64), (24, 68 + m * 3)]), "stone", lo=0, hi=1, line=None, shadow=0)
    # anchor tongue
    ax, ay = 26 - p.hit * 20, 62 + m * 3
    c.part(limb([(66, 58, 3), (46, 62 + m * 2, 3), (ax, ay, 2.4)]), "pink", con=1.1)
    for k in range(4):
        c.px(60 - k * 8, 59 + k, "pink", 1)
    c.part(limb([(ax - 1, ay - 7, 1.6), (ax - 9, ay - 2, 2), (ax - 11, ay + 4, 2), (ax - 7, ay + 10, 2), (ax + 1, ay + 12, 1.4)]), "steel", con=1.2); c.part(limb([(ax, ay + 2, 2), (ax - 11, ay + 3, 1.8)], smooth=False), "steel", con=1.2)
    # planks for teeth, bottom
    for k, (x, h) in enumerate(((17, 10), (27, 7), (37, 11), (48, 8), (58, 10), (69, 7), (80, 9), (92, 7))):
        y = 67 + m * 3 * max(0, 1 - k / 5) - k * .7
        c.part(poly([(x - 3, y + 3), (x + 3.4, y + 3), (x + 1.4, y - h), (x - .6, y - h + 2)]), "bone", con=1.1, amb=-.02)
    # upper hull = upper jaw with bowsprit horn
    with c.at(rot=m * 9 - p.wind * 2, cx=104, cy=52):
        c.part(limb([(20, 32, 3), (-2, 21, 2.2), (-12, 16, 1.4)], smooth=False), R, amb=.05)
        up = c.part(blob([(4, 34, 1), (22, 34), (54, 36), (84, 34), (108, 26, 1), (112, 38), (108, 54), (92, 53), (60, 52), (26, 55), (12, 48)]), R, tex=bark(.1, 6, 5), con=.95, amb=.04)
        for y in (41, 47):
            c.line([(8 + (y - 40) * .8, y - 2), (40, y + 1), (80, y), (110, y - 5)], R, 1, smooth=True, over=True)
        # rail
        for x in range(12, 108, 8):
            c.line([(x, 34), (x, 28 - (x > 84) * (x - 84) * .3)], R, 2, w=1); c.line([(x + 1, 34), (x + 1, 28 - (x > 84) * (x - 84) * .3)], R, 4)
        c.part(limb([(8, 28, 1.6), (54, 30, 1.6), (84, 28, 1.6), (108, 20, 1.6)]), R, amb=.1)
        for k, (x, h) in enumerate(((16, 9), (26, 13), (37, 8), (47, 11), (58, 8), (69, 11), (81, 7), (92, 9))):
            c.part(poly([(x - 3.4, 51), (x + 3.4, 51), (x + 1, 52 + h), (x - 1.4, 50 + h)]), "bone", con=1.1, amb=.05)
        # porthole eyes
        for x, y, r in ((30, 42, 7.4), (54, 43, 6)):
            c.part(ell(x, y, r, r), "gold", con=1.2); c.part(ell(x, y, r - 2, r - 2), "stone", lo=0, hi=0, line=None, shadow=0)
            if p.blink:
                c.line([(x - r + 2, y), (x + r - 3, y)], "teal", 3)
            else:
                c.part(ell(x - 1, y + .5, r - 3.4, r - 3), "teal", flat=5, line=None, shadow=0); c.stamp(x - 3, y, ["kk", "kk"])
                c.part(poly([(x - r, y - r), (x + r, y - r + (0 if x < 40 else -1)), (x + r, y - 2.5 if x > 40 else y - 4), (x - r + 2, y - 1 if x < 40 else y - 4)]), R, lo=2, amb=.05, line=None)
        # weed and barnacles
        for x, L in ((14, 7), (43, 9), (66, 11), (88, 8), (100, 12)):
            c.part(limb([(x, 36, 2), (x + 1 + w * .5, 36 + L * .6, 1.6), (x + w, 36 + L, .7)]), "fern", con=1.1)
        for x, y, r in ((74, 47, 3), (80, 43, 4), (96, 46, 3.4)):
            barnacle(c, x, y + 2, r, 0, "bone")
    for x, y, r in ((24, 94, 4.6), (34, 97, 3.6), (98, 92, 5), (88, 97, 4), (54, 97, 3)):
        barnacle(c, x, y, r, .2 if (p.i + x) % 3 == 0 else 0, "bone")
    for x, L in ((44, 10), (72, 12), (104, 14)):
        c.part(limb([(x, 74, 2), (x - 1, 74 + L * .6, 1.6), (x + w * .6, 74 + L, .7)]), "fern", con=1.1)


@creature("spinosaur_fisher", 112, 100, group=G, lunge=9, lean=.05)
def spinosaur_fisher(c, p):
    """Fishes for compliments. Settles for you."""
    R = "steel"
    w = p.s
    T = scales(.13, 5, 4)
    # tail
    c.part(limb([(74, 66, 13), (90, 74, 8), (102, 82 + w, 5), (112, 80 + w * 2, 2)]), R, tex=T)
    # sail
    sl = c.part(blob([(46, 46), (46, 26), (52, 8), (62, -4), (74, -7), (87, 0), (95, 14), (97, 34), (92, 58), (76, 66)]), "red", con=1.15)
    c.mark(blob([(50, 44), (54, 22), (64, 10), (76, 6), (88, 16), (90, 36), (84, 58), (66, 62)]), "ember", within=sl)
    c.mark(ell(72, 30, 9, 11), "gold", within=sl)
    for a, b in (((54, 46), (51, 13)), ((60, 48), (60, 0)), ((66, 50), (71, -5)), ((72, 53), (82, 0)), ((77, 57), (91, 11)), ((81, 61), (95, 29)), ((84, 65), (94, 47))):
        c.line([a, b], "red", 1, over=True); c.line([(a[0] + 1, a[1]), (b[0] + 1, b[1])], "gold", 5, over=True)
    dleg(c, 72, 66, 99, 9, R, foot=1.1, amb=-.3, step=8)
    b = c.part(blob([(36, 46), (48, 38), (66, 44), (84, 58), (84, 74), (66, 80), (46, 72), (36, 60)]), R, tex=T)
    c.mark(blob([(30, 46), (40, 48), (52, 62), (70, 78), (60, 90), (34, 80)]), "bone", within=b)
    for y in (56, 62, 68):
        c.mark(limb([(36, y, .6), (54, y + 4, .6)]), None, d=-1, within=b)
    dleg(c, 62, 66, 99, 11, R, foot=1.1, tex=T)
    # belt of cork floats
    for k in range(6):
        c.part(ell(43 + k * 6, 69 + math.sin(k / 5 * math.pi) * 6, 3, 2.8), "ember" if k % 2 else "bone", con=1.1)
    # neck + head
    q, u = p.hit, p.wind
    with c.at(dx=-q * 3 + u * 3, dy=q * 4 + p.b * .5, cx=40, cy=40):
        c.part(limb([(52, 48, 11), (43, 36, 8.4), (42, 26, 7.6)]), R, tex=T)
        c.mark(blob([(30, 28), (40, 34), (46, 48), (34, 54)]), "bone")
        with c.at(rot=-p.mouth * 14, cx=42, cy=28):
            c.part(blob([(46, 24), (30, 29), (12, 31), (2, 30), (4, 35), (16, 37), (34, 37), (47, 33)]), R, amb=-.12)
            c.part(blob([(42, 26), (14, 31), (34, 33)]), "pink", hi=2, line=None, shadow=0)
            teeth(c, [(5, 30), (32, 28)], 5, 3, up=True)
        c.part(blob([(-3, 25), (0, 19), (8, 18), (22, 20), (34, 12), (46, 14), (52, 24), (46, 32), (32, 30), (14, 28), (6, 31, 1), (-1, 30)]), R, tex=scales(.08), amb=.05)
        teeth(c, [(1, 30), (30, 30)], 4, 3, big=(0, 1))
        c.stamp(4, 19, ["kk"]); c.line([(12, 25), (24, 25), (34, 22)], R, 1)
        eye(c, 32, 16, "y", 6, "calm" if not p.atk else "angry", p.blink)
        c.line([(30, 15), (40, 17)], R, 0)
        # straw hat with a hook in the band
        c.part(blob([(20, 13), (32, 8), (46, 7), (60, 11), (56, 16), (40, 14), (26, 16)]), "gold", con=1.15, tex=bark(.12, 3))
        c.part(blob([(32, 9), (35, 0), (44, -3), (51, 1), (53, 10), (42, 12)]), "gold", con=1.1, tex=grain(.14, 3)); c.part(limb([(32, 8.6, 1.5), (42, 11, 1.5), (52.6, 9, 1.5)]), "red")
    # far arm
    c.part(limb([(44, 54, 4), (36, 62, 3), (28 - q * 12, 58 - u * 6, 2.6)]), R, amb=-.25)
    # net on a pole: raised in the wind-up, slams down on the strike
    rot = -24 + u * 22 - q * 42 + w
    hx, hy = 19 - q * 3, 63 - u * 17 - q * 1
    with c.at(dx=hx - 26, dy=hy - 62, rot=rot, cx=26, cy=62):
        c.part(limb([(33, 92, 1.8), (18, 24, 1.8)], smooth=False), "fur", con=1.1)
        c.part(ell(8, 17, 13, 5.6, -12) - ell(8, 17, 10.6, 3.6, -12), "fur", con=1.1)
        bag = [(-3, 19), (0, 34 + w), (8, 42 + w), (15, 34), (19, 16)]
        for k in range(6):
            t = k / 5
            x0 = -3 + 22 * t
            c.line([(x0, 20 - t * 5 + math.sin(t * 3.14) * 2), (3 + 9 * t, 32 + w), (8, 42 + w)], "bone", 4 if k % 2 else 3, smooth=True)
        for y, a in ((24, 10), (30, 8), (36, 5)):
            c.line([(7 - a, y), (8, y + 3), (8 + a, y - 1)], "bone", 3, smooth=True)
        c.part(blob([(3, 34), (9, 29), (15, 33), (19, 29, 1), (18, 38, 1), (14, 36), (8, 39)]), "teal", con=1.2); c.px(6, 33, "stone", 0)
    # near arm grips the pole; Baryonyx-sized thumb claw
    c.part(limb([(46, 54, 5.6), (42, 64, 4.2), (hx + 2, hy, 3.4)]), R, tex=T, amb=.08)
    c.stamp(hx - 4, hy - 4, ["ww..", "wWw.", ".wW.", "wWw.", ".wW."])


@creature("tide_witch", 100, 92, group=G, lunge=8, lean=.05)
def tide_witch(c, p):
    """An early whale who looked at the land, looked at the sea, and chose sorcery."""
    R = "fur"
    T = fur(.16, 1, 2, 5, 5)
    w = p.s
    # heavy otter tail with a fluke idea
    c.part(limb([(66, 78, 10), (82, 84, 7), (94, 80 + w, 4.4), (100, 70 + w * 2, 3)]), R, tex=T)
    c.part(blob([(96, 72 + w), (92, 60 + w * 2, 1), (101, 60 + w * 2), (110, 58 + w * 2, 1), (105, 72 + w)]), R, amb=.05)
    # robe of kelp over a sitting body
    c.part(blob([(38, 40), (54, 34), (68, 44), (78, 64), (82, 88, 1), (72, 90), (30, 91), (26, 78), (32, 58)]), "teal", amb=-.16, tex=bark(.2, 5, 3))
    b = c.part(blob([(34, 42), (46, 38), (54, 54), (54, 78), (46, 91), (30, 91), (27, 70)]), R, tex=T, tuft=1)
    c.mark(blob([(24, 46), (38, 46), (44, 64), (42, 92), (24, 92)]), "bone", within=b)
    # kelp strands hanging from the shoulders
    for k, (x, y, L, a) in enumerate(((50, 44, 40, .02), (57, 42, 44, -.06), (64, 47, 40, .04), (71, 56, 32, -.05), (77, 68, 20, .02))):
        c.part(limb([(x, y, 3.4), (x + 2 + w * .5, y + L * .5, 4), (x + 1 + w, y + L * .8, 3.4), (x + 3 + w * 1.5, y + L, 1)]), "fern" if k % 2 else "teal", amb=a, con=1.1)
        c.line([(x, y + 4), (x + 2 + w * .5, y + L * .5), (x + 2 + w, y + L * .9)], "fern" if k % 2 else "teal", 1, smooth=True, over=True)
    # webbed hind foot
    c.part(blob([(26, 86), (36, 83), (44, 88), (42, 92, 1), (12, 92, 1), (18, 87)]), R, amb=.04)
    for x in (18, 25, 32):
        c.line([(x + 8, 87), (x, 91)], R, 1)
    # shell necklace
    q, u = p.hit, p.wind
    c.line([(35, 44), (40, 52), (50, 52), (58, 44)], "gold", 3, smooth=True, w=2)
    c.part(blob([(38, 51), (44, 49), (49, 53), (44, 60, 1), (39, 58)]), "bone", con=1.2); c.line([(44, 51), (44, 58)], "bone", 2)
    # head: long whale-crocodile snout on an otter
    with c.at(dx=-q * 3 + u * 3, dy=p.b * .5, rot=-q * 5 + u * 6, cx=48, cy=30):
        c.part(limb([(48, 44, 9), (47, 32, 9)], smooth=False), R, tex=T)
        c.part(ell(58, 21, 3.6, 4), R, amb=-.05)
        with c.at(rot=-p.mouth * 15, cx=42, cy=30):
            c.part(blob([(46, 28), (28, 32), (12, 32), (8, 35), (16, 38), (34, 39), (48, 36)]), "bone", amb=-.1)
            c.part(blob([(42, 29), (16, 33), (34, 36)]), "pink", hi=2, line=None, shadow=0)
            teeth(c, [(12, 32), (32, 30)], 5, 2, up=True)
        hd = c.part(blob([(6, 28), (10, 23), (22, 23), (34, 14), (46, 9), (58, 14), (61, 26), (54, 36), (40, 34), (22, 33), (9, 33)]), R, tex=T, amb=.06)
        c.mark(blob([(4, 30), (24, 29), (40, 31), (44, 40), (6, 38)]), "bone", within=hd)
        c.stamp(6, 23, ["kkkk", "kkKk", ".kk."])
        teeth(c, [(12, 33), (34, 34)], 5, 3)
        for a, b_ in (((20, 29), (13, 25)), ((22, 31), (15, 34)), ((25, 30), (32, 27))):
            c.line([a, b_], "bone", 5)
        # violet-lidded, heavy with foreknowledge
        if p.blink:
            c.stamp(33, 20, ["VVVVVVV", "k....kk", ".kkkk.."])
        else:
            c.stamp(32, 17, ["....kkkk", ".vVVVVVk", "kkkkkkkk", ".wCttCk.", ".wCkkCk.", "..CkkC..", "...kk..."])
        c.stamp(50, 25, ["C", "c", "C"])
        # tiara: crescent moon and urchin spines
        for x, y, a, L in ((40, 13, -118, 11), (46, 10, -100, 14), (59, 14, -58, 11), (63, 20, -35, 9)):
            t = math.radians(a)
            c.part(limb([(x, y, 1.8), (x + math.cos(t) * L, y + math.sin(t) * L, .6)], smooth=False), "violet", con=1.1)
        c.part(limb([(36, 17, 2), (46, 11, 2.2), (56, 12, 2.2), (63, 22, 1.8)]), "gold", con=1.2)
        c.part(ell(52, 4, 8, 8) - ell(54, .5, 6.4, 6.4), "bone", con=1.25, amb=.1)
        c.part(ell(52, 11.6, 2.2, 2.2), "teal", flat=5, line="full")
    # driftwood staff in the far hand is for show; the near hand holds the tide
    c.part(limb([(44, 56, 5), (36, 66 - q * 4, 4.2), (24 - q * 13, 62 - u * 4 - q * 1, 3.6)]), R, tex=T, amb=.08)
    hx, hy = 20 - q * 18, 60 - u * 4 + q * 1
    c.part(blob([(hx + 6, hy + 5), (hx - 1, hy + 6), (hx - 7, hy + 3, 1), (hx - 3, hy + 1), (hx - 1, hy - 1), (hx + 6, hy)]), R, amb=.1)
    r = 9 + p.b * .8 + u * 2 + q * 3
    oy = hy - r - 1
    c.part(ell(hx - 1, oy, r, r), "blue", con=1.25)
    for k in range(3):
        a0 = (p.i if p.anim == "idle" else 0) * 1.57 + k * 2.1
        c.line([(hx - 1 + math.cos(a0 + t * .35) * (r - 2 - t * .9), oy + math.sin(a0 + t * .35) * (r - 2 - t * .9)) for t in range(8)], "blue", 5 if k else 4)
    c.stamp(hx - r * .6, oy - r * .6, ["ww", "w."])
    drops(c, ((hx + r, oy - r), (hx - r - 4, oy - 3), (hx + 1, oy - r - 7)), "blue", p)


# ---------------------------------------------------------------- bosses
@creature("the_undertow", 172, 136, group=G, lunge=7, lean=.03, shade=0, breathe=.02)
def the_undertow(c, p):
    """The sea, holding a grudge. A whirlpool that stood up to see who was swimming."""
    w = p.s
    ph = (p.i if p.anim == "idle" else p.i * 1.3) * math.pi / 2
    g = p.hit * 6 - p.wind * 5
    # skirt of foam where the column meets the flats
    c.part(blob([(14, 134), (24, 124), (46, 119), (86, 116), (126, 119), (150, 125), (160, 134)]), "blue", amb=-.1, con=1.1)
    # column: stacked, offset rings of water, narrow at the foot, vast at the lip
    RINGS = ((122, 40, 9, 2), (112, 34, 10, -2), (101, 38, 11, 3), (88, 46, 13, -3), (73, 56, 15, 3), (56, 66, 16, -2), (38, 74, 17, 1))
    for k, (y, rx, r, o) in enumerate(RINGS):
        x = 86 + o * math.cos(ph + k) + (g * -.12 * (7 - k) if k < 3 else -g * .5)
        m = c.part(blob([(x - rx, y), (x - rx * .8, y - r * .7), (x, y - r), (x + rx * .8, y - r * .7), (x + rx, y), (x + rx * .75, y + r * .7), (x, y + r), (x - rx * .75, y + r * .7)]), "blue", con=1.1, amb=.05 - (6 - k) * .035)
        for j in range(5):              # streaks racing round the column
            t0 = (ph * .8 + j * 1.27 + k * .9) % 6.28
            if t0 < 3.1:
                q = [(x + math.cos(3.14 - t0 - i * .13) * rx * .93, y + r * (.35 if j % 2 else -.05) + math.sin(t0 + i * .13) * r * .45) for i in range(6)]
                c.line(q, "blue", 5 if j % 2 else 1, over=True, w=2 if j % 3 == 0 else 1)
    # the open throat of the whirl on top, seen at a slant
    tx = 86 - g * .5
    c.part(ell(tx, 24, 73, 15), "blue", con=1.1, amb=.12)
    for r, l in ((.9, 3), (.74, 2), (.58, 1), (.4, 0)):
        c.part(ell(tx + (1 - r) * 6, 25 + (1 - r) * 4, 73 * r, 14 * r), "blue", flat=l, line=None, shadow=0)
    for j in range(4):
        q = [(tx + 4 + math.cos(ph + j * 1.57 + i * .3) * 68 * (1 - i * .09), 26 + math.sin(ph + j * 1.57 + i * .3) * 12.5 * (1 - i * .09)) for i in range(9)]
        c.line(q, "blue", 5 if j % 2 else 4, smooth=True)
    # breaking crest along the near lip: curls of foam
    for k in range(10):
        a = math.pi * (1.02 - k * .115)
        x, y = tx + math.cos(a) * 74, 27 + math.sin(a) * 13
        h = 7 + (k * 5 % 4) + math.sin(ph + k) * 1.6
        c.part(blob([(x - 7, y + 3), (x - 6, y - h * .5), (x + 1, y - h), (x + 7, y - h * .55, 1), (x + 3, y - h * .3), (x + 7, y + 3)]), "steel", lo=2, con=1.2, amb=.18)
    # two arms of water, ending in breakers
    for s_, a in ((1, -.14), (-1, .04)):
        X = lambda v: 86 + s_ * v
        q = p.hit * 14 if s_ < 0 else -p.hit * 4
        u = p.wind * 12
        P_ = [(X(48), 66, 10), (X(74 + q * .5), 66 - u * .5 + w, 9), (X(88 + q), 84 - u - q * 1.2, 7.5), (X(80 + q * 1.5), 100 - u * 1.6 - q * 1.6, 6)]
        c.part(limb(P_), "blue", amb=a, con=1.15)
        c.line([(x - s_ * 1, y - 3) for x, y, _ in P_], "blue", 5, smooth=True, over=True)
        hx, hy = P_[-1][0], P_[-1][1]
        for k, (dx, dy) in enumerate(((-9, 2), (-4, 8), (3, 9), (9, 4))):
            c.part(blob([(hx + dx * .3 - 4, hy + dy * .2), (hx + dx * .8 - 3, hy + dy + 1), (hx + dx * 1.2, hy + dy * 1.6 + 2, 1), (hx + dx * .8 + 3, hy + dy), (hx + dx * .3 + 4, hy)]), "steel", lo=3, amb=.2, con=1.2)
    # the face
    fx, fy = 76 - g * 1.2, 66
    m = p.mouth
    for sx, r, yy in ((-24, 12, 0), (17, 10.5, 1)):
        x = fx + sx
        c.part(ell(x, fy + yy, r + 2, r * .9), "night", lo=0, hi=1, line=None, shadow=0)
        if p.blink:
            c.line([(x - r + 2, fy + yy + 1), (x, fy + yy + 3), (x + r - 2, fy + yy + 1)], "a6glow", 3, w=2)
        else:
            c.part(ell(x - 1, fy + yy + 1, r - 3, r * .55), "a6glow", flat=4, line=None, shadow=0, fixed=True)
            c.part(ell(x - 2, fy + yy + 1, r * .42, r * .42), "a6glow", flat=5, line=None, shadow=0, fixed=True)
            c.part(ell(x - 3, fy + yy + 1.5, 2.2, 3), "night", flat=0, line=None, shadow=0, fixed=True)
    c.part(blob([(fx - 41, fy - 14, 1), (fx - 24, fy - 13), (fx - 7, fy - 1, 1), (fx - 12, fy - 1), (fx - 26, fy - 6), (fx - 40, fy - 8)]), "steel", lo=3, amb=.15, con=1.2)
    c.part(blob([(fx + 33, fy - 13, 1), (fx + 18, fy - 12), (fx + 2, fy - 1, 1), (fx + 7, fy - 1), (fx + 20, fy - 5), (fx + 33, fy - 7)]), "steel", lo=3, amb=.1, con=1.2)
    # mouth: a second, smaller whirlpool
    my, mr = fy + 27 + m * 2, 9 + m * 7
    c.part(ell(fx - 4, my, 25 + m * 3, mr), "blue", flat=1, line="full")
    c.part(ell(fx - 4, my + 1, 21 + m * 3, mr * .72), "night", flat=1, line=None, shadow=0)
    c.part(ell(fx - 4, my + 2, 13 + m * 3, mr * .42), "night", flat=0, line=None, shadow=0)
    c.line([(fx - 4 + math.cos(ph + i * .4) * (22 - i * 1.5), my + 1 + math.sin(ph + i * .4) * mr * (.72 - i * .05)) for i in range(11)], "blue", 3, smooth=True)
    for k in range(7):
        x = fx - 24 + k * 6.6
        y = my - mr * math.sqrt(max(0, 1 - ((x + 1 - fx + 4) / (25 + m * 3)) ** 2))
        c.part(poly([(x - 2, y), (x + 4, y), (x + 1, y + 5 + m * 3)]), "steel", lo=4, line=None, shadow=0, amb=.2)
    # what it has eaten so far
    a = ph * .5
    c.part(limb([(116 + 6 * math.cos(a), 44, 2.4), (134 + 6 * math.cos(a), 38, 2.4)], smooth=False), "fur", con=1.1)
    bx, by = 124 - 5 * math.cos(a), 92
    c.part(blob([(bx - 7, by - 6), (bx + 7, by - 8), (bx + 9, by), (bx + 7, by + 7), (bx - 7, by + 6), (bx - 9, by)]), "fur", con=1.1); c.line([(bx - 4, by - 7), (bx - 5, by + 6)], "steel", 2); c.line([(bx + 4, by - 8), (bx + 5, by + 7)], "steel", 2)
    c.part(blob([(38, 104), (44, 100), (52, 103), (57, 99, 1), (56, 109, 1), (52, 106), (44, 108)]), "ember", con=1.1); c.px(41, 103, "stone", 0)
    c.part(ell(60, 21, 6, 3.6) - ell(60, 21, 3, 1.4), "red", con=1.2); c.px(56, 19, "bone", 5); c.px(64, 19, "bone", 5)
    for k, (x, y) in enumerate(((26, 129), (44, 125), (62, 130), (86, 127), (108, 131), (130, 126), (148, 130))):
        o = (p.i + k) % 2
        c.part(limb([(x - 8 - o, y + 1, .8), (x - 3, y - 1 - o, 1.7), (x + 3, y - 1, 1.5), (x + 9 + o, y + 1, .8)]), "steel", lo=4, amb=.3, line=None, shadow=0)
    drops(c, ((8, 40), (160, 32), (24, 8), (150, 10), (4, 84), (168, 78)), "blue", p)


@creature("admiral_archelon", 188, 132, group=G, lunge=10, lean=.03, breathe=.02)
def admiral_archelon(c, p):
    """Lost the war, kept the fort."""
    R = "teal"
    w = p.s
    q, u = p.hit, p.wind
    # tail and rear flipper
    c.part(limb([(150, 110, 8), (166, 118, 4), (178, 116 + w, 1.4)]), R, amb=-.15)
    c.part(blob([(134, 108), (152, 110), (174, 124), (180, 131, 1), (156, 131), (136, 122)]), R, amb=-.05, tex=pebbles(.16, 5))
    # far front flipper
    c.part(blob([(64, 98), (50, 104), (36, 116), (24, 129, 1), (44, 130), (64, 122), (78, 110)]), R, amb=-.3)
    # shell: long leathery keel, seven ridges
    sh = c.part(blob([(42, 92), (54, 72), (78, 58), (108, 53), (138, 60), (160, 78), (174, 104, 1), (160, 114), (110, 121), (62, 117), (44, 106)]), "moss", con=1.1, tex=rock(13, .28, .16, 5))
    for k, (a, b, m_) in enumerate((((50, 82), (174, 104), 60), ((46, 92), (170, 107), 78), ((46, 101), (164, 110), 95))):
        c.line([a, ((a[0] + b[0]) / 2, m_), b], "moss", 1, smooth=True, over=True); c.line([(a[0], a[1] - 1), ((a[0] + b[0]) / 2, m_ - 1), (b[0], b[1] - 1)], "moss", 5, smooth=True, over=True)
    c.part(limb([(42, 98, 3.4), (62, 114, 4), (110, 119, 4.4), (156, 113, 4), (174, 105, 2)]), "bone", amb=-.1, con=1.1)
    # ------- the fort
    def tower(x, y, W_, H_, amb=0.0, broken=False):
        c.part(poly([(x, y), (x + 1, y - H_), (x + W_ - 1, y - H_), (x + W_, y)]), "stone", con=1.0, amb=amb + .08, tex=rock(7, .25, .22, int(x)))
        top = y - H_
        n = max(2, int(W_ // 7))
        for k in range(n):
            if broken and k == n - 1: continue
            xx = x - 1 + k * (W_ + 2 - 5) / (n - 1)
            c.part(rect(xx, top - 5 + (2 if broken and k == n - 2 else 0), 5, 7), "stone", amb=amb + .18)
        c.line([(x, top + 3), (x + W_ - 1, top + 3)], "stone", 1)
    def slit(x, y, lit=True):
        c.part(blob([(x - 2, y + 6, 1), (x - 2, y), (x, y - 2.4), (x + 2, y), (x + 2, y + 6, 1)]), "ember" if lit else "stone", flat=5 if lit and (p.i + int(x)) % 4 else (4 if lit else 0), line="full", shadow=0)
    # flag
    c.part(limb([(127, 12, 1.4), (127, -22, 1.2)], smooth=False), "fur")
    c.part(blob([(128, -22, 1), (138, -20 + w), (148, -22 - w), (160, -19 + w, 1), (154, -13), (161, -7 + w, 1), (146, -7 - w), (128, -6, 1)]), "red", con=1.15)
    c.stamp(137, -18, [".y.y.", "yyyyy", ".yyy.", "y.y.y"])
    tower(112, 58, 28, 48, -.02)                                     # keep
    tower(142, 72, 17, 34, -.1, broken=True)
    tower(88, 64, 26, 26, -.04)                                      # curtain wall
    tower(72, 72, 18, 40, .04)
    slit(126, 26); slit(119, 40); slit(133, 40); slit(81, 44); slit(150, 50, False)
    c.part(blob([(93, 64, 1), (93, 53), (100, 47), (107, 53), (107, 64, 1)]), "stone", lo=0, hi=1, line="full", shadow=0)
    for x in (96, 100, 104):
        c.line([(x, 50), (x, 63)], "steel", 2)
    # ivy and rubble
    for x, y, L in ((74, 38, 16), (87, 45, 10), (138, 18, 18), (113, 22, 9), (156, 46, 14)):
        c.part(limb([(x, y, 2.4), (x + 1, y + L * .6, 2.2), (x, y + L, 1)]), "fern", con=1.1)
    for x, y, r in ((68, 72, 5), (110, 62, 4), (144, 74, 5), (160, 82, 5), (165, 88, 3.4)):
        c.part(blob([(x - r, y + 2), (x - r * .6, y - r * .8), (x + r * .5, y - r), (x + r, y + 2)]), "stone", amb=.08)
    # cannon on the wall
    kx = q * 5
    with c.at(dx=kx, rot=4 + u * 8, cx=92, cy=37):
        c.part(limb([(101, 37, 4.4), (84, 34, 3.2)], smooth=False), "ash", con=1.3); c.part(limb([(84, 33.6, 4), (82, 33.4, 4)], smooth=False), "ash", con=1.2); c.part(ell(98, 41, 3.6, 3.6), "fur")
    if q > .5:
        for x, y, r in ((68, 32, 7), (60, 28, 5), (61, 36, 5), (52, 31, 3.4)):
            c.part(ell(x, y, r, r * .9), "ash", hi=5, amb=.3, line="sel", shadow=0)
        c.part(blob([(80, 33), (72, 28, 1), (74, 32), (64, 33, 1), (74, 35), (72, 40, 1)]), "ember", flat=5, line=None, shadow=0)
    # near front flipper: an oar with opinions
    f = u * 10 + q * 8
    c.part(blob([(74, 96), (62, 96), (46, 108 - f * .5), (26, 122 - f), (12, 131 - f * 1.3, 1), (40, 131 - f * .7), (64, 126), (84, 112)]), R, con=1.1, amb=.05, tex=pebbles(.16, 5))
    for a in (((66, 104), (34, 122 - f)), ((70, 110), (46, 126 - f * .8))):
        c.line(a, R, 1, over=True)
    # neck, epaulette, head
    hx, hy = -q * 9 + u * 6, p.b * .8 + q * 3 - u * 3
    c.part(limb([(66, 92, 17), (52 + hx * .5, 84 + hy * .5, 14), (40 + hx, 74 + hy, 13)]), R, tex=pebbles(.16, 5))
    c.mark(blob([(26, 80), (40, 88), (62, 106), (40, 114)]), "bone")
    with c.at(dx=hx, dy=hy, rot=u * 5 - q * 4, cx=40, cy=66):
        with c.at(rot=-p.mouth * 17, cx=36, cy=74):
            c.part(blob([(42, 71), (24, 74), (8, 75, 1), (12, 82), (26, 86), (44, 84)]), "bone", amb=-.12, con=1.1)
            c.part(blob([(38, 72), (16, 76), (34, 79)]), "pink", hi=2, line=None, shadow=0)
        hd = c.part(blob([(10, 60), (18, 50), (34, 44), (50, 49), (56, 63), (50, 76), (34, 77), (16, 73)]), R, tex=pebbles(.14, 5), amb=.06)
        c.part(blob([(26, 58), (18, 55), (7, 59), (0, 68), (1, 82, 1), (7, 75), (18, 73), (27, 71)]), "bone", con=1.15)       # hooked beak
        c.line([(7, 75), (20, 73), (34, 74), (42, 71)], R, 0); c.stamp(7, 62, ["kk"])
        # white whiskers, regulation length
        c.part(blob([(24, 69), (34, 67), (46, 70), (56, 67 + w), (62, 72 + w, 1), (52, 79), (38, 80), (28, 76)]), "bone", con=1.1, amb=.12, tex=fur(.2, 2, 1, 4, 4))
        # weary eye, monocle
        c.part(ell(35, 58, 7.4, 7.4), "gold", con=1.2); c.part(ell(35, 58, 5.4, 5.4), "bone", flat=5, line=None, shadow=0)
        if p.blink:
            c.part(ell(35, 58, 5.4, 5.4), R, lo=3, line=None, shadow=0); c.line([(30, 59), (39, 59)], R, 0)
        else:
            c.part(ell(33.6, 59, 3, 3.4), "teal", flat=2, line=None, shadow=0); c.stamp(32, 57, ["kkk", "kwk", "kkk"]); c.part(blob([(29, 52), (42, 51), (41, 57), (30, 56.5)]), R, lo=3, line=None, shadow=0); c.line([(30, 56), (40, 57)], R, 0)
        c.line([(41, 62), (45, 70), (43, 80)], "gold", 4, smooth=True)
        c.part(blob([(26, 52), (32, 47), (43, 47), (48, 52), (38, 50), (30, 53)]), "bone", amb=.1, con=1.1, tex=fur(.2, 2, 1, 4, 4))
        # bicorne, cockade, feather
        c.part(blob([(38, 31), (48, 22), (62, 20 + w), (72, 26 + w, 1), (62, 28), (52, 34)]), "bone", con=1.1, tex=feathers(.2, 5, 4))
        c.part(blob([(4, 50, 1), (14, 38), (26, 29), (40, 27), (52, 33), (66, 50, 1), (52, 47), (36, 44), (18, 47)]), "night", con=1.2, amb=.05)
        c.line([(6, 49), (18, 45), (36, 42), (52, 45), (64, 49)], "gold", 4, smooth=True, w=2)
        c.part(ell(35, 36, 4.6, 4.6), "red", con=1.2); c.part(ell(35, 36, 2, 2), "gold", flat=5, line=None, shadow=0)
    # epaulette
    c.part(blob([(58, 78), (70, 74), (80, 82), (78, 90), (62, 90)]), "gold", con=1.2)
    for k in range(6):
        c.part(limb([(61 + k * 3.4, 88, 1.4), (60 + k * 3.4 + w * .4, 95, 1.2)], smooth=False), "gold", con=1.1)
    for x, y, r in ((150, 104, 4.6), (140, 110, 4), (128, 104, 3.6), (160, 104, 3.4)):
        barnacle(c, x, y, r, .3 if (p.i + x) % 4 == 0 else 0, "bone")
