"""The Hollow Star: what lives inside a fallen star, and what it was carrying."""
from .act4 import starfield
from .base import *
from .base import _hash, _sh

G = "hollow_star"


def plume(c, x, y, ang, L, w, ramp, bend=0.0, shaft=None, **kw):
    """One feather: a curved leaf from (x, y) along ang, turning by bend degrees over its length. Returns its tip."""
    a, n = math.radians(ang), 7
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((x, y, max(.5, w * math.sin(math.pi * min(1, t * .86 + .14)) ** .8 * (1 - .15 * t))))
        x += math.cos(a) * L / n; y += math.sin(a) * L / n
        a += math.radians(bend) / n
    c.part(limb(pts, n=5), ramp, **{**dict(con=1.15), **kw})
    if shaft is not None:
        c.line([p[:2] for p in pts[1:-1]], ramp, shaft, smooth=True)
    return pts[-1][:2]


def grown(shape, n=1):
    """The same shape, n pixels fatter: a hand-made halo for figures without an outline."""
    def f(c):
        m, _ = shape.fn(c)
        for _ in range(n):
            m = grow(m)
        return m, None
    return Shape(f)


def twinkle(c, pts, p, ramp="gold"):
    for k, (x, y) in enumerate(pts):
        f = (p.i + k) % 4
        if f == 0:
            c.stamp(x, y, [".Y.", "YwY", ".Y."], keys={"Y": (ramp, 5)})
        elif f < 3:
            c.px(x + 1, y + 1, ramp, 5 if f == 1 else 4)


@creature("wish_eater", 124, 104, group=G, fly=True, shade=0, lunge=9, lean=.05)
def wish_eater(c, p):
    """A moth made of other people's wishes. Birthday candles for feelers; pages for wings."""
    w = p.s
    f = [0, 5, 1, -5][p.i] if p.anim == "idle" else p.wind * 9 - p.hit * 11
    X = 60
    # tails: paper slips on threads
    for k, (dx, l) in enumerate(((-15, 26), (-5, 34), (7, 32), (17, 24))):
        o = math.sin((p.i + k) * math.pi / 2) * 3
        c.line([(X + dx * .5, 66), (X + dx + o * .5, 66 + l * .6), (X + dx + o, 64 + l)], "violet", 3, smooth=True)
        c.part(blob([(X + dx + o - 4, 62 + l, 1), (X + dx + o + 3, 61 + l, 1), (X + dx + o + 4, 72 + l, 1), (X + dx + o - 3, 73 + l, 1)]), "bone", con=.9, amb=.05)
        for q in (65, 68):
            c.line([(X + dx + o - 2, q + l), (X + dx + o + 2, q - .4 + l)], ("red", "violet", "teal", "pink")[k], 2)
    for s in (1, -1):       # far wing first
        Q = lambda u, v: (X + s * u, v)
        amb = -.1 if s > 0 else .04
        # hind wing
        c.part(blob([Q(4, 52), Q(26, 54 - f * .3), Q(43, 66 - f * .5), Q(41, 82 - f * .6), Q(30, 94 - f * .6, ) + (1,), Q(24, 82 - f * .5), Q(12, 78), Q(5, 64)]), "pink", amb=amb, con=1.1, tex=feathers(.14, 7, 6))
        c.part(ell(*Q(29, 72 - f * .5), 7, 7.6), "violet", lo=1, hi=2, line="sel", shadow=0)
        c.part(ell(*Q(29, 72 - f * .5), 4.6, 5), "gold", con=1.1, amb=.1, line=None, shadow=0)
        x, y = Q(29, 72 - f * .5); c.stamp(x - 2, y - 2, ["R.R", "RRR", ".R."])                 # somebody's heart
        # fore wing
        c.part(blob([Q(3, 44), Q(16, 26 - f * .6), Q(36, 10 - f * 1.4), Q(57, 2 - f * 2) + (1,), Q(60, 18 - f * 1.7), Q(54, 34 - f * 1.3), Q(57, 44 - f) + (1,), Q(44, 52 - f * .7), Q(28, 57 - f * .4), Q(10, 58)]), "violet", amb=amb, con=1.15, tex=feathers(.14, 8, 6))
        for a, b in (((10, 46), (52, 10 - f * 1.8)), ((12, 50), (55, 28 - f * 1.4)), ((12, 54), (50, 46 - f))):
            c.line([Q(*a), Q((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 2), Q(*b)], "violet", 1, smooth=True, over=True)
        # a pale hem, like the edge of a page
        c.mark(limb([Q(57, 2 - f * 2) + (3,), Q(60, 18 - f * 1.7) + (3,), Q(54, 34 - f * 1.3) + (3,), Q(57, 44 - f) + (3,), Q(44, 52 - f * .7) + (2.6,)]), "pink", d=1)
        ex, ey = Q(37, 28 - f * 1.3)
        c.part(ell(ex, ey, 10, 10.6), "bone", con=1.0, amb=.02); c.part(ell(ex, ey, 7.6, 8.2), "night", lo=0, hi=1, line=None, shadow=0)
        if s > 0:           # a house with one lit window
            c.stamp(ex - 4, ey - 5, ["...P...", "..PPP..", ".PPPPP.", "PPPPPPP", ".wwwww.", ".wOOww.", ".wOOww."])
        else:               # a boat that came back
            c.stamp(ex - 4, ey - 5, ["...w...", "...ww..", "...www.", "...wwww", "...w...", "rrrrrrr", ".rrrrr."])
        c.part(ell(*Q(20, 42 - f * .7), 3.6, 3.6), "gold", con=1.2, amb=.1)                     # a coin from a well
        c.px(*Q(20, 42 - f * .7), "gold", 2)
    # body: dandelion fluff
    ft = fur(.22, 0, 2, 4, 4)
    ab = c.part(blob([(X - 9, 56), (X + 9, 56), (X + 9, 72), (X + 3, 86, 1), (X - 3, 84), (X - 9, 72)]), "gold", tex=ft, tuft=2, tdir=(0, 1), con=1.05)
    for y in (64, 71, 78):
        c.mark(limb([(X - 10, y, 1), (X, y + 2, 1), (X + 10, y, 1)]), "russet", within=ab)
    # candles
    for s in (1, -1):
        q = [(X + s * 4, 28), (X + s * 9, 14 - p.hit * 2), (X + s * 17 - p.hit * 4, 6 + w)]
        c.part(limb([(a, b, r) for (a, b), r in zip(q, (1.7, 1.8, 1.8))]), "red" if s > 0 else "teal", con=1.1)
        for t in (.3, .6, .9):
            c.px(q[0][0] + (q[2][0] - q[0][0]) * t, q[0][1] + (q[2][1] - q[0][1]) * t - 3 * (t < .7), "bone", 5)
        fx, fy = q[2]
        c.part(blob([(fx - 3, fy - 2), (fx - 2.6, fy - 6), (fx + w * .6, fy - 13 - (p.i % 2) * 2, 1), (fx + 3, fy - 5), (fx + 2.4, fy - 1)]), "ember", lo=3, con=1.2, amb=.12); c.px(fx, fy - 4, "bone", 5); c.px(fx, fy - 5, "bone", 5)
    c.part(blob([(X - 15, 46), (X - 11, 38), (X, 35), (X + 11, 38), (X + 15, 46), (X + 13, 57), (X, 62), (X - 13, 57)]), "bone", tex=ft, tuft=3, tdir=(0, 1), con=1.05)
    c.part(blob([(X - 13, 32), (X - 8, 23), (X + 7, 23), (X + 12, 32), (X + 9, 43), (X, 46), (X - 10, 43)]), "bone", tex=fur(.14, 0, 2, 4, 4), tuft=1, tdir=(0, 1), amb=.08)
    if p.blink:
        c.stamp(X - 10, 34, ["k.....k....k.....k", ".kkkkk......kkkkk."])
    else:
        for x in (X - 10, X + 2):
            c.part(ell(x + 3.5, 33.5, 5, 5.6), "plum", lo=0, hi=1, line="sel", shadow=0); c.stamp(x + 1 - p.hit, 30, ["ww", "ww"]); c.px(x + 5, 36, "pink", 4)
    m = p.mouth * 5
    if p.hit:
        c.part(limb([(X - 1, 43, 1.8), (X - 12, 50, 1.6), (X - 28, 48, 1.2)]), "plum", con=1.2)
    else:
        c.stamp(X - 4, 41, ["m....m", ".mmmm."] if m < 3 else [".mmmm.", "mDDDDm", "mDDDDm", ".mmmm."], keys={"m": ("plum", 2)})
    twinkle(c, ((6, 60), (112, 58), (30, 96), (94, 88), (60, 0)), p)


def _mask(c, x, y, who, r=0, s=1.0):
    """Painted board on a string: a hero, as remembered by something that watched from far away."""
    with c.at(dx=x, dy=y, rot=r, sx=s):
        if who == "dino":
            c.part(blob([(-16, 2), (-13, -5), (-3, -7), (3, -14), (13, -14), (19, -4), (17, 9), (4, 11), (-14, 9)]), "clay", con=.55, amb=.02)
            c.part(blob([(10, -13), (16, -20, 1), (17, -12), (24, -13, 1), (19, -3)]), "red", con=.7)
            c.line([(-14, 5), (-4, 4), (6, 6), (12, 3)], "clay", 0); teeth(c, [(-12, 6), (6, 6)], 4, 2)
            c.part(ell(5, -4, 4.4, 4.8), "bone", flat=5, line="sel", shadow=0); c.px(-13, -2, "clay", 0)
        elif who == "seal":
            c.part(ell(0, 0, 10, 10), "steel", con=.6); c.part(ell(-4, 4, 5.5, 4), "bone", line=None, shadow=0); c.stamp(-8, -1, ["kkk", ".k."]); c.stamp(1, -4, ["k.k", ".k.", "k.k"]); c.line([(-3, 5), (5, 3)], "bone", 5); c.part(blob([(-10, -5, 1), (-6, -12), (6, -12), (11, -3, 1)]), "gold", con=.8)
        else:
            c.part(ell(0, 0, 9.5, 9), "fur", con=.6); c.part(ell(-4, 4, 5, 3.6), "bone", line=None, shadow=0); c.part(ell(6, -8, 3, 3), "fur"); c.part(ell(-4, -9, 2.6, 2.6), "fur"); c.stamp(0, -3, ["k.k", ".k.", "k.k"]); c.stamp(-7, 6, ["w.w", "w.w"]); c.px(-8, 2, "stone", 0)


@creature("the_understudy", 104, 104, group=G, lunge=9, lean=.09)
def the_understudy(c, p):
    """Has seen the show from the dark every night for ages. Knows all the parts. None of them fit."""
    R = "night"
    w = p.s
    T = grain(.1, 7)
    void = np.zeros((c.h, c.w), bool)

    def v(sh, **kw):
        nonlocal void
        m = c.part(sh, R, **{**dict(con=1.1, amb=.02, tex=T, lo=1), **kw})
        void |= m
        return m
    # cardboard crest on a stick (Kite, more or less)
    with c.at(rot=w * 2 - p.hit * 8, cx=60, cy=40):
        c.part(limb([(60, 46, 1.6), (72, 14, 1.4)], smooth=False), "fur")
        c.part(blob([(52, 34), (60, 18), (76, 4), (96, -8, 1), (98, 6), (88, 22), (70, 36)]), "plum", con=.5, amb=.02)
        c.line([(60, 30), (74, 16), (92, 0)], "plum", 1, over=True); c.line([(66, 33), (80, 22), (94, 6)], "plum", 1, over=True)
        c.line([(74, 26), (77, 22), (80, 27)], "bone", 4); c.part(ell(63, 24, 5, 5), "gold", con=.7); c.part(ell(63, 24, 3, 3), "teal", flat=3, line=None, shadow=0)
    # back arms, too long, one too many
    v(limb([(66, 54, 5), (86, 58, 4), (92, 74 + w, 3.4), (84, 88 + w, 2.6)]), amb=-.12)
    for k in range(3):
        v(limb([(84, 88 + w, 1.4), (80 + k * 4, 95 + w, .9)], smooth=False))
    # legs with knees in the wrong place
    v(limb([(62, 76, 6), (74, 86, 4), (66, 94, 3.4), (68, 101, 3)]), amb=-.14); v(limb([(68, 101, 3), (58, 101.6, 2.6)], smooth=False), amb=-.1)
    v(limb([(48, 76, 6.6), (38, 88, 4.6), (50, 95, 3.6), (46, 101, 3.2)])); v(limb([(46, 101, 3.2), (34, 101.6, 2.8)], smooth=False))
    # body
    v(blob([(42, 48), (52, 38), (66, 42), (74, 58), (70, 76), (56, 84), (42, 76), (38, 60)]))
    # Marlow's cape, a curtain
    c.part(blob([(56, 42), (68, 40), (80, 56), (88, 80 + w, 1), (80, 78), (76, 86 + w, 1), (70, 72), (64, 58)]), "red", con=1.1, tex=bark(.14, 4), amb=-.02)
    c.line([(80, 78 + w), (77, 84 + w)], "gold", 4)
    # Hilda's hem, tacked round the middle, with stitches showing
    h = c.part(limb([(38, 69, 4), (54, 75, 4.6), (71, 69, 4)]), "teal", con=1.0)
    for x in range(36, 76, 4):
        c.mark(rect(x, 60, 1.4, 22), None, d=-1, within=h)
    for x, y in ((42, 66), (52, 70), (62, 69)):
        c.stamp(x, y, ["w.w", ".w."])
    # Pip's satchel is a box
    c.line([(46, 44), (58, 60), (66, 74)], "fur", 2, w=2)
    c.part(poly([(60, 74), (76, 72), (77, 86), (61, 88)]), "red", con=.6); c.part(poly([(60, 74), (76, 72), (76, 78), (60, 80)]), "red", amb=.12, con=.6); c.part(rect(67, 77, 3, 4), "gold", flat=4)
    # spare faces on the belt
    _mask(c, 40, 80 + w * .6, "seal", -8 + w * 3, .8)
    _mask(c, 57, 86 - w * .4, "hyrax", 6 - w * 3, .74)
    # neck and real head: just dark, with two points of longing
    v(limb([(52, 46, 7), (46, 36, 5.6), (44, 28, 6)]))
    with c.at(rot=p.hit * -6 + p.wind * 6 + w * 1.4, cx=46, cy=34):
        v(blob([(30, 26), (34, 14), (46, 8), (58, 14), (60, 28), (52, 38), (38, 38)]), amb=.05)
        c.part(blob([(38, 14), (40, 5), (48, 1), (57, 5), (60, 15), (49, 12)]), "teal", con=.9, tex=bark(.1, 3)); c.part(limb([(36, 16, 2.4), (48, 12, 2.6), (61, 17, 2.4)]), "teal", amb=.14); c.part(ell(47, -1, 3.8, 3.6), "bone")
        # the mask of the day, held up on a stick, slipping
        lift = p.wind * 10 + p.hurt * 8 + p.blink * 0
        if p.hit or p.hurt:         # and for a moment you see
            if p.blink:
                c.stamp(38, 25, ["VVV...VVV"])
            else:
                c.stamp(37, 21, ["..Y....Y..", ".YwY..YwY.", "..Y....Y.."])
            c.part(blob([(36, 31), (44, 29), (52, 31), (48, 36 + p.mouth * 3), (40, 36 + p.mouth * 3)]), "a4glow", lo=1, hi=2, line=None, shadow=0)
        mx, my = 31 - p.hit * 16 - p.hurt * 6, 25 - lift + p.hit * 6
        c.part(limb([(mx + 2, my + 6, 1.4), (mx - 1, 58 - p.hit * 8, 1.3)], smooth=False), "fur", con=1.1)
        _mask(c, mx, my, "dino", -5 + w * 2)
        if not (p.hit or p.hurt):
            if p.blink:
                c.stamp(mx + 3, my - 4, ["kkkk"])
            else:
                c.stamp(mx + 2, my - 7, ["kkkkk", "kkYkk", "kYwYk", "kkYkk", "kkkkk"])      # its own eye, through the hole
        c.line([(mx + 17, my - 2), (58, 20)], "bone", 3)
    # front hand on the stick
    hx, hy = 29 - p.hit * 16, 52 - p.wind * 9 - p.hit * 4
    v(limb([(50, 52, 5), (42, 64 - p.hit * 8, 4), (hx + 2, hy, 3)]), amb=.08)
    for k in range(4):
        v(limb([(hx + 3, hy - 3 + k * 2.4, 1.3), (hx - 3, hy - 2.4 + k * 2.4, 1)], smooth=False), amb=.14)
    starfield(c, void & (c.ramp == RID[R]), 44, 6, p)


@creature("star_shepherd", 96, 116, group=G, lunge=7, lean=.06)
def star_shepherd(c, p):
    """Counts them every night. Has never once fallen asleep doing it."""
    R = "blue"
    w = p.s
    T = bark(.12, 6)
    # crook: a long stem with a caged star in the curl
    k = -p.hit * 16 + p.wind * 9
    with c.at(rot=k, cx=22, cy=70, dx=-p.hit * 4, dy=-p.wind * 4):
        c.part(limb([(21, 112, 2.1), (20, 60, 2.1), (21, 26, 2.1)]), "gold", flat=3, line="full"); c.line([(20, 110), (19, 60), (20, 28)], "gold", 4)
        for y in (44, 82, 96):
            c.line([(18, y), (22, y)], "gold", 2, w=2)
        c.part(limb([(21, 27, 2.1), (24, 10, 2), (15, 1, 2), (5, 5, 1.8), (4, 16, 1.6), (9, 20, 1.2)]), "gold", con=1.2)
        c.line([(12, 4), (13, 12)], "gold", 3)
        for a in range(8):
            t = math.radians(a * 45 + w * 6); L = 8 if a % 2 == 0 else 5
            c.part(poly([(13 - math.sin(t) * 2, 17 + math.cos(t) * 2), (13 + math.cos(t) * L, 17 + math.sin(t) * L), (13 + math.sin(t) * 2, 17 - math.cos(t) * 2)]), "ember", flat=4, line=None, shadow=0)
        c.part(ell(13, 17, 4, 4), "gold", flat=5, line=None, shadow=0, fixed=True); c.part(ell(13, 17, 2.4, 2.4), "bone", flat=5, line=None, shadow=0, fixed=True)
    # cloak
    c.part(blob([(56, 40), (72, 48), (82, 72), (90, 104 + w, 1), (80, 108), (74, 114 + w, 1), (60, 108), (52, 70)]), R, amb=-.14, tex=T)
    cl = c.part(blob([(38, 42), (54, 36), (68, 46), (74, 74), (80, 110, 1), (66, 109), (58, 115, 1), (46, 110), (36, 115, 1), (30, 108), (32, 74)]), R, tex=T, con=1.1)
    # constellation embroidery: a ewe, if you know where to look
    st = ((44, 74), (52, 68), (62, 72), (66, 84), (58, 92), (46, 90), (40, 82))
    for a, b in zip(st, st[1:] + st[:1]):
        c.line([a, b], "steel", 2, over=True)
    c.line([(46, 90), (44, 100)], "steel", 2, over=True); c.line([(58, 92), (60, 101)], "steel", 2, over=True)
    for j, (x, y) in enumerate(st + ((44, 100), (60, 101))):
        if (j + p.i) % 4:
            c.px(x, y, "gold", 5)
        else:
            c.stamp(x - 1, y - 1, [".Y.", "YwY", ".Y."])
    c.line([(31, 107), (36, 113), (46, 108), (58, 113), (66, 107), (79, 109)], "gold", 4, over=True)
    # fleece collar: light, carded and spun
    for j, (x, y, r) in enumerate(((36, 50, 7), (45, 54, 7.4), (55, 53, 7.4), (64, 48, 7), (70, 43, 5.6))):
        c.part(ell(x, y + p.b * .5, r, r * .86), "bone", con=1.05, amb=.06, tex=fur(.12, 1, 1, 4, 4), tuft=1)
    # far horn, hood, near horn
    with c.at(dy=p.b * .8 + p.hit * 3, rot=-p.hit * 6 + p.wind * 5, cx=50, cy=46):
        c.part(limb([(44, 22, 4), (36, 14, 3.6), (28, 18, 3), (28, 26, 2), (33, 27, 1)]), "gold", amb=-.22)
        c.part(blob([(34, 36), (36, 22), (48, 12), (60, 14), (70, 26), (74, 42, 1), (62, 48), (46, 50), (36, 46)]), R, tex=T, amb=.06)
        f = c.part(blob([(33, 36), (36, 26), (44, 22), (51, 28), (52, 40), (46, 47), (37, 45)]), "night", lo=0, hi=1, amb=-.2)
        c.line([(34, 27), (43, 20), (52, 26), (54, 41), (47, 49)], "gold", 4, smooth=True)
        if p.blink:
            c.stamp(35, 35, ["YYY..YYY"])
        else:
            for x in (36, 44):
                c.stamp(x - 1, 32, [".O.", "OwO", "OwO", ".O."] if not p.hit else ["O..", "OwO", ".wO"])
        # muzzle of an old ram, barely there
        c.line([(38, 41), (41, 43), (45, 41)], "night", 3)
        c.part(limb([(58, 20, 5), (68, 8, 5), (80, 12, 4.4), (84, 24, 3.6), (76, 31, 2.6), (70, 26, 1.2)]), "gold", con=1.2, amb=.02)
        for q in ((64, 8, 67, 14), (72, 5, 73, 12), (80, 8, 77, 14), (86, 16, 80, 18), (86, 25, 80, 23)):
            c.line([q[:2], q[2:]], "gold", 2, over=True)
    # sleeve and hand on the crook; the other hand open, palm up, with a very small light in it
    c.part(limb([(60, 58, 6), (66, 70, 5.4), (58, 78 - p.wind * 4, 4)]), R, tex=T, amb=.02)
    hx, hy = 22 - p.hit * 8, 64 - p.wind * 6
    c.part(blob([(42, 52), (50, 60), (40, 74), (30, 76, 1), (26, 68), (hx + 2, hy + 4), (hx + 2, hy - 4), (32, 58)]), R, tex=T, amb=.08)
    c.part(ell(hx, hy, 4, 4.4), "steel", con=1.1); c.line([(hx - 3, hy - 1), (hx + 1, hy - 1)], "steel", 1); c.line([(hx - 3, hy + 2), (hx + 1, hy + 2)], "steel", 1)
    c.part(blob([(52, 76), (60, 74), (62, 80), (54, 82)]), "steel", con=1.1)
    c.part(ell(54, 70 + p.q, 3.4, 3.4), "ember", flat=4, line=None, shadow=0, fixed=True); c.part(ell(54, 70 + p.q, 2, 2), "bone", flat=5, line=None, shadow=0, fixed=True)
    # bell
    c.part(ell(48, 61, 3, 3.4), "gold", con=1.2)
    twinkle(c, ((88, 60), (6, 44), (84, 92), (30, 4)), p)


@creature("star_lamb", 50, 46, group=G, fly=True, shade=0, lunge=10)
def star_lamb(c, p):
    """A small light that has decided to be a lamb about it."""
    w = p.s
    for k, x in enumerate((34, 29, 19, 15)):        # legs run on nothing
        o = math.sin((p.i + k * 2) * math.pi / 2) * 2 - (p.hit * 4 if k > 1 else 0)
        c.part(limb([(x, 32, 2), (x + o, 38, 1.6), (x + o, 42, 1.6)], smooth=False), "violet", lo=1, amb=-.1 if k % 2 == 0 else .1)
        c.stamp(x + o - 1, 42, ["YY"])
    c.part(limb([(39, 24, 3), (44, 21 + w, 2.4), (46, 17 + w, 1.4)]), "a4glow", lo=3, amb=.1)
    fl = None
    for x, y, r in ((38, 29, 6.4), (30, 33, 6.4), (21, 32, 6), (41, 20, 6.4), (34, 14, 6.8), (24, 14, 6.6), (17, 21, 6), (29, 23, 12)):
        e = ell(x, y + p.b * .6, r, r * .94); fl = e if fl is None else fl | e
    m = c.part(fl, "a4glow", lo=3, con=1.35, amb=.2)        # fleece: cream where the light is, rose where it cools
    for x, y in ((32, 12), (40, 17), (24, 15), (35, 21), (28, 26), (39, 27), (32, 31)):        # curls
        c.stamp(x, y + p.b * .6, [".oo.", "o..o", "...o", ".oo."], keys={"o": ("a4glow", 3 if y < 24 else 5)})
    twinkle(c, ((29, 18), (42, 24)), p)
    with c.at(dy=p.b * .5, rot=-p.hit * 12 + p.wind * 10, cx=16, cy=22):
        c.part(blob([(20, 16), (27, 15), (29, 20), (24, 22)]), "violet", con=1.1)
        c.part(blob([(5, 21), (9, 13), (17, 12), (22, 18), (19, 27), (11, 29), (6, 27)]), "violet", con=1.1, amb=.12)
        for x, y, r in ((12, 11, 4), (18, 11, 4), (15, 8, 3.6)):
            c.part(ell(x, y, r, r * .9), "a4glow", lo=4, con=1.2, amb=.1, line=None if y == 8 else "sel")
        c.stamp(11, 13, ["..Y..", ".YwY.", "YwwwY", ".YwY.", "..Y.."])       # the star it is
        if p.blink:
            c.stamp(7, 22, ["k.k", ".k."])
        else:
            c.stamp(8, 19, [".kk.", "kwkk", "kkkk", ".kk."])
        c.stamp(4, 24, ["PP", ".P"]); c.px(8, 26 + p.mouth, "violet", 0); c.px(9, 27 + p.mouth, "violet", 0)
        c.stamp(12, 24, ["PP"])
    c.part(ell(20, 28, 2, 2.4), "ember", con=1.2, amb=.1)       # bell
    twinkle(c, ((2, 6), (44, 38), (42, 6)), p)


@creature("unspent_wish", 50, 60, group=G, fly=True, shade=0, lunge=9)
def unspent_wish(c, p):
    """A dandelion clock nobody blew on. Still hopeful, which is the trouble."""
    w = p.s
    X, Y = 25, 24 - p.wind * 2
    c.part(limb([(X, Y + 8, 1.7), (X + 2 + w, Y + 20, 1.5), (X - 1 - w, Y + 32, 1.2)]), "fern", con=1.1)
    c.part(blob([(X + 2, Y + 24), (X + 9, Y + 19), (X + 14, Y + 21, 1), (X + 8, Y + 27)]), "fern", con=1.1, amb=.08)
    # seeds, two rings, each a stalk and a parasol
    for ring, (n, r0, ph) in enumerate(((15, 21, 0), (12, 16, 11))):
        for k in range(n):
            a = math.radians(k * 360 / n + ph + w * (3 if ring else -3))
            r = r0 + ((k * 7 + p.i) % 3 - 1) * .8 + p.hit * 3 - p.wind * 3
            x, y = X + math.cos(a) * r, Y + math.sin(a) * r * .98
            c.line([(X + math.cos(a) * 8, Y + math.sin(a) * 8), (x, y)], "steel", 4 if ring else 3)
            c.stamp(x - 1, y - 1, [".w.", "www", ".w."] if ring == 0 else [".W.", "WWW", ".W."])
    for k, (x, y) in enumerate(((44, 6), (47, 14), (42, 0))):       # some that got away
        o = (p.i + k) % 4
        c.stamp(x - 2 + o, y - o, ["w.w", ".w.", ".y."])
    # the wish: warm, round, slightly too hopeful
    c.part(ell(X, Y, 11, 10.6), "gold", con=1.2, amb=.12, lo=2)
    c.mark(ell(X - 3, Y - 4, 5, 3.6), "bone")
    if p.blink:
        c.stamp(X - 7, Y - 1, ["k.k..k.k", ".k....k."])
    else:
        c.stamp(X - 7, Y - 3, [".kk...kk.", "kwkk.kwkk", "kkkk.kkkk", ".kk...kk."])
    c.stamp(X - 9, Y + 2, ["PP........PP"[:11]]); c.stamp(X + 4, Y + 2, ["PP"])
    if p.mouth > .4:
        c.part(ell(X - 2, Y + 5, 2.4, 1 + p.mouth * 1.6), "red", lo=1, hi=2, line=None, shadow=0)
    else:
        c.stamp(X - 4, Y + 3, ["k...k", ".kkk."])


# ---------------------------------------------------------------- the boss
@creature("the_first_morning", 156, 140, group=G, fly=True, shade=0, lunge=5, lean=.01)
def the_first_morning(c, p):
    """Phase 1: a closed eye of gold. It has been asleep for sixty-six million years and was told somebody would knock."""
    beat = [0, .6, 1, .4][p.i] if p.anim == "idle" else 1.4 * bool(p.hit) + .5 * bool(p.wind)
    w = p.s
    X, Y = 78, 72
    # a halo of rays above, like the back of an altar
    for ring, (n, r0, L, wd, rp, sp) in enumerate(((17, 38, 34, 4.6, "russet", 196), (16, 38, 25, 4.4, "gold", 188), (17, 36, 15, 4.6, "ember", 196))):
        for k in range(n):
            a = math.radians(-90 + (k / (n - 1) - .5) * sp)
            l = L * (1.16 if k % 2 == 0 else .82) * (1 - .22 * abs(k / (n - 1) - .5) * 2) + beat * 2.2 * (ring + 1) * .6
            ux, uy = math.cos(a), math.sin(a)
            x0, y0 = X + ux * r0 * 1.28, Y - 2 + uy * r0 * .82
            c.part(poly([(x0 - uy * wd, y0 + ux * wd), (x0 + ux * l, y0 + uy * l), (x0 + uy * wd, y0 - ux * wd)]), rp, con=1.2, amb=.04 - .06 * (k / (n - 1) - .5), lo=1)
    # beads at the tips of the long ones
    for k in range(0, 17, 2):
        a = math.radians(-90 + (k / 16 - .5) * 196); l = 34 * 1.16 * (1 - .22 * abs(k / 16 - .5) * 2) + beat * 1.3
        c.part(ell(X + math.cos(a) * (48.6 + l), Y - 2 + math.sin(a) * (31 + l), 2.4, 2.4), "gold", con=1.3, amb=.15)
    # socket: cooled star, cracked, still warm inside
    s = c.part(blob([(4, 74, 1), (24, 48), (50, 32), (78, 27), (106, 32), (132, 48), (152, 74, 1), (134, 98), (108, 114), (78, 119), (48, 114), (22, 98)]), "stone", tex=rock(13, .4, .22, 4), con=1.05, amb=.0)
    for q in ([(20, 54), (28, 60), (24, 68)], [(138, 56), (128, 62), (134, 72)], [(46, 112), (50, 104)], [(108, 113), (104, 105), (112, 100)], [(62, 31), (66, 38)], [(98, 31), (94, 38)]):
        c.line(q, "ember", 4 if beat > .5 else 3)
    c.part(blob([(11, 74, 1), (30, 53), (54, 39), (78, 35), (102, 39), (126, 53), (145, 74, 1), (126, 93), (102, 107), (78, 111), (54, 107), (30, 93)]), "ember", lo=1, hi=2, amb=-.2, line="full")
    # lids: beaten gold laid in feathers
    lo_ = c.part(blob([(14, 76, 1), (36, 84), (58, 90), (78, 92), (98, 90), (120, 84), (142, 76, 1), (124, 92), (102, 104), (78, 108), (54, 104), (32, 92)]), "gold", con=1.1, amb=-.1, tex=feathers(.16, 8, 6))
    op = 0 if p.anim != "hurt" else 0
    up = c.part(blob([(13, 74, 1), (32, 54), (54, 42), (78, 38), (102, 42), (124, 54), (143, 74, 1), (122, 83 - op), (100, 89), (78, 91), (56, 89), (34, 83)]), "gold", con=1.15, amb=.06, tex=feathers(.2, 9, 7))
    for d, rp, l in ((0, "gold", 5), (3, "gold", 2)):
        c.line([(20, 68 + d), (36, 55 + d), (56, 45 + d), (78, 41 + d), (100, 45 + d), (120, 55 + d), (136, 68 + d)], rp, l, smooth=True)
    # seam of light between them
    seam = [(13, 75), (34, 84), (56, 90), (78, 92), (100, 90), (122, 84), (143, 75)]
    c.part(limb([(x, y, .8 + (1.2 + beat * 1.5) * (1 - ((x - 78) / 66.0) ** 2)) for x, y in seam]), "ember", flat=5, line=None, shadow=0, fixed=True)
    c.part(limb([(x, y, .3 + (.5 + beat * 1.1) * (1 - ((x - 78) / 60.0) ** 2)) for x, y in seam[1:-1]]), "bone", flat=5, line=None, shadow=0, fixed=True)
    # lashes, long, curling, each with a drop of dawn on it
    for k in range(11):
        t = k / 10 - .5
        x, y = 78 + t * 112, 92 - (t * 2) ** 2 * 12
        L = 25 * (1 - abs(t) * .5) + beat * 1.5
        q = [(x, y, 2.3), (x + t * 12, y + L * .5, 1.8), (x + t * 34, y + L * .82, 1.2), (x + t * 50, y + L * .74, .7)]
        c.part(limb(q), "russet" if k % 2 else "clay", con=1.2, amb=.05)
        if k % 2 == 0:
            o = (p.i + k // 2) % 4
            c.part(ell(q[3][0], q[3][1] + 1 + o, 1.7, 2), "ember", flat=5, line="sel", shadow=0)
    # brow jewel: a small sun, not yet lit
    c.part(poly([(78, 38), (87, 50), (78, 63), (69, 50)]), "red", con=1.2, line="full"); c.part(poly([(78, 38), (78, 63), (69, 50)]), "ember", lo=3, amb=.1, line=None, shadow=0); c.line([(77, 41), (72, 50)], "bone", 5)
    if p.hit:
        for x in (52, 78, 104):
            c.part(limb([(x, 94, 2), (x - 6, 112, 1.4), (x - 14, 128, .6)]), "gold", flat=5, line=None, shadow=0, nooutline=True)
    for k, (x, y, r) in enumerate(((8, 38, 5), (150, 40, 4.6), (20, 118, 4), (138, 116, 4.6))):      # broken pieces of its shell, keeping it company
        o = math.sin((p.i + k) * math.pi / 2) * 1.6
        c.part(poly([(x - r, y + o), (x - r * .3, y - r + o), (x + r, y - r * .4 + o), (x + r * .6, y + r * .8 + o), (x - r * .6, y + r + o)]), "stone", tex=rock(5, .5, .2, k), amb=.05); c.px(x, y + o, "ember", 4)
    twinkle(c, ((2, 60), (150, 84), (34, 12), (120, 8), (78, 126)), p)


@creature("first_morning_waking", 184, 158, group=G, lunge=11, lean=.04, breathe=.022, shade=4)
def first_morning_waking(c, p):
    """Phase 2: a huge gentle bird of dawn who does not know its own strength. Newly awake, all feet."""
    w = p.s
    f = p.b * 4 + p.wind * 16 - p.hit * 12
    T = feathers(.17, 8, 6)
    # tail: long evening-coloured plumes trailing off to the right
    for k, (a, L, wd, rp) in enumerate(((2, 74, 6, "violet"), (14, 72, 6.4, "plum"), (-12, 66, 6, "violet"), (26, 64, 6.4, "pink"), (38, 52, 6, "clay"))):
        x, y = plume(c, 118, 104, a + w * 1.6, L, wd, rp, bend=-34 + k * 4, shaft=4, amb=-.04)
        c.part(ell(x, y, 4.6, 4.6), "gold", con=1.2, amb=.08); c.part(ell(x, y, 2.2, 2.2), "red", flat=3, line=None, shadow=0)

    def wing(x, y, amb, sc, near):
        """Raised wing: three courses of feathers, dawn at the shoulder and night at the tips."""
        base = -64 if near else -84
        for j, (n, L, wd, rp, spread, sh) in enumerate(((9, 88, 8.6, None, 92, 2), (8, 62, 8.4, None, 88, 3), (7, 41, 8, None, 84, 4))):
            for k in range(n):
                t = k / (n - 1)
                a = base + (1 - t) * -8 + t * spread - f * (1.1 - t * .5)
                l = L * sc * (1 - .42 * t) * (.94 if k == 0 else 1)
                rp = (("violet", "violet", "violet", "plum", "plum", "pink", "pink", "clay", "clay"), ("pink",) * 4 + ("clay",) * 4, ("ember",) * 7)[j][k]
                plume(c, x + t * 16 * sc, y + t * 8, a, l, wd * sc, rp, bend=20, amb=amb + (.03 if j else 0), shaft=(4 if near and j == 0 else None))
        # shoulder: small round coverts, no arm to be seen
        for k in range(9):
            t = (k % 5) / 4
            plume(c, x - 6 + (k % 5) * 4, y + 8 - (k % 5) * 3 + (k // 5) * 7, base + 34 + t * 10 - f * .6, 17 * sc, 5 * sc, "gold", bend=16, amb=amb + .12)

    wing(84, 70, -.2, .95, False)
    # far leg
    c.part(limb([(70, 124, 6), (66, 138, 4), (62, 151, 3.8)]), "russet", amb=-.12, hi=4)
    for a in (-17, -7, 6):
        c.part(limb([(62, 152, 3.4), (62 + a, 154.4, 2.4)], smooth=False), "russet", amb=-.1, hi=4)
    # body, breast and neck in one long soft line
    b = c.part(blob([(40, 96), (42, 76), (46, 58), (42, 40), (54, 30), (68, 40), (76, 56), (98, 62), (120, 82), (127, 104), (112, 125), (86, 133), (58, 127), (44, 114)]), "gold", tex=T, con=1.0, amb=.13)
    c.mark(blob([(96, 56), (128, 76), (136, 110), (114, 138), (84, 138), (108, 116), (110, 86)]), "clay", within=b)
    c.mark(blob([(30, 122), (60, 122), (90, 128), (80, 142), (40, 140)]), "clay", within=b)
    c.mark(blob([(34, 50), (52, 54), (64, 74), (76, 96), (74, 116), (58, 124), (30, 118)]), "bone", within=b)
    # warmth showing through the down
    c.part(ell(56, 96, 11 + p.b * 1.5, 12 + p.b * 1.5), "gold", flat=5, line=None, shadow=0); c.part(ell(56, 96, 8 + p.b * 1.5, 9 + p.b * 1.5), "ember", flat=4, line=None, shadow=0); c.part(ell(55, 95, 5 + p.b, 6 + p.b), "bone", flat=5, line=None, shadow=0)
    for y in (66, 74, 82, 110, 117):
        for x in (46, 54, 62):
            c.stamp(x + (y % 2) * 3, y, ["y..y", ".yy."])
    wing(92, 78, .04, 1.04, True)
    # near leg: enormous foot, carefully placed
    lx = -p.hit * 16; ly = p.hit * 6 + p.wind * 5
    c.part(blob([(80, 116), (98, 114), (104, 126), (94, 136), (82, 132)]), "gold", tex=T, tuft=3, tdir=(0, 1), amb=.02)
    c.part(limb([(92, 130, 6), (90 + lx * .5, 141 - ly * .5, 4.6), (88 + lx, 152 - ly, 4.2)]), "russet", con=1.15, amb=.08)
    for a in (-19, -8, 7):
        c.part(limb([(88 + lx, 153 - ly, 3.8), (88 + lx + a, 155 - ly, 2.6)], smooth=False), "russet", con=1.15, amb=.1); c.stamp(88 + lx + a - 3, 153 - ly, ["ww", "Ww"])
    # neck and head
    with c.at(dy=p.b * 1.4 + p.hit * 8 - p.wind * 4, dx=-p.hit * 5, rot=-p.hit * 10 + p.wind * 8 + w * .8, cx=62, cy=64):
        # crest: seven rays of a sun that is not sure yet
        for k, (a, L, rp) in enumerate(((-8, 30, "violet"), (-24, 36, "plum"), (-42, 40, "pink"), (-60, 40, "clay"), (-78, 36, "ember"), (-96, 30, "gold"))):
            x, y = plume(c, 52 + (6 - k) * 1.2, 26 + (5 - k) * .8, a - f * .3, L, 4.4, rp, bend=-16 + w * 2, shaft=5)
            c.part(ell(x, y, 2.8, 2.8), "gold", con=1.2, amb=.12)
        h = c.part(blob([(26, 38), (30, 24), (44, 16), (58, 20), (66, 34), (62, 50), (48, 58), (32, 54)]), "gold", tex=feathers(.1, 7, 5), con=1.05, amb=.1)
        c.mark(blob([(20, 40), (32, 34), (46, 38), (48, 50), (40, 60), (22, 56)]), "bone", within=h)
        # beak: broad, soft-looking
        if p.mouth > .3:
            c.part(blob([(30, 45), (18, 47 + p.mouth * 5), (10, 50 + p.mouth * 8, 1), (20, 53 + p.mouth * 7), (32, 53)]), "russet", con=1.1); c.part(blob([(30, 44), (14, 46), (16, 48 + p.mouth * 5), (30, 50)]), "pink", lo=1, hi=3, line=None, shadow=0)
        c.part(blob([(32, 34), (22, 35), (10, 41), (4, 51, 1), (16, 50), (32, 51)]), "clay", con=1.2, amb=.08); c.stamp(16, 41, ["DD"]); c.line([(6, 49), (18, 48), (30, 49), (35, 47)], "clay", 1)
        # eye: huge, new, slightly alarmed to be looked at
        if p.blink:
            c.line([(34, 36), (41, 41), (50, 37)], "russet", 0, smooth=True, w=2)
        else:
            c.part(ell(42, 35, 9, 9.6), "russet", lo=0, hi=1, line="full"); c.part(ell(42, 35, 7.4, 8), "bone", flat=5, line=None, shadow=0)
            c.part(ell(40.6 - p.hit, 36, 6, 6.8), "violet", con=1.2, amb=.1, line=None, shadow=0); c.part(ell(40.4 - p.hit, 36.4, 3.6, 4.4), "night", flat=0, line=None, shadow=0)
            c.stamp(41 - p.hit, 31, ["ww.", "www", ".ww"]); c.px(37 - p.hit, 40, "pink", 5); c.px(38 - p.hit, 41, "pink", 5)
            c.part(blob([(32, 33, 1), (35, 27), (42, 24), (49, 27), (52, 33, 1), (42, 30)]), "gold", con=1.1, amb=.1, line="full"); c.line([(33, 33), (42, 30), (51, 33)], "russet", 0, smooth=True)
        c.mark(ell(49, 47, 4.4, 2.6), "pink", lev=4)
    # bits of eyelid still falling off, and morning getting everywhere
    for k, (x, y) in enumerate(((22, 78), (30, 122), (146, 132), (16, 104))):
        o = (p.i + k) % 4
        c.part(poly([(x - 4, y + o), (x, y - 3 + o), (x + 5, y - 1 + o), (x + 2, y + 4 + o)]), "gold", con=1.2)
    twinkle(c, ((10, 20), (160, 20), (172, 70), (24, 140), (134, 24), (4, 66)), p)


@creature("first_morning_risen", 200, 172, group=G, fly=True, shade=0, lunge=6, lean=.01)
def first_morning_risen(c, p):
    """Phase 3: light itself, fading. It is not angry. It is only leaving, and the door is still shut."""
    w = p.s
    g = [0, .5, 1, .5][p.i] if p.anim == "idle" else 1.2 * bool(p.hit)
    f = p.q * 2.2 + p.wind * 9 - p.hit * 10
    X, Y = 100, 84
    N = dict(line=None, nooutline=True)
    # the new sun behind it: thin rings and needles
    SY = 62
    for k in range(48):
        a = math.radians(k * 7.5); r0, L = 60, (30 if k % 4 == 0 else 9 if k % 2 else 16) + g * 3
        x, y = X + math.cos(a) * r0, SY + math.sin(a) * r0
        c.line([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L)], "gold" if k % 4 else "ember", 5 if k % 4 == 0 else 4, fixed=False)
    c.part(ell(X, SY, 60, 60) - ell(X, SY, 56.6, 56.6), "gold", flat=5, shadow=0, **N)
    c.part(ell(X, SY, 53, 53) - ell(X, SY, 51.8, 51.8), "clay", flat=5, shadow=0, **N)
    # trailing robe of tail feathers, sinking into dusk
    for k in range(9):
        t = k / 8 - .5
        rp = ("violet", "plum", "pink", "clay", "ember", "clay", "pink", "plum", "violet")[k]
        plume(c, X + t * 18, 102, 90 - t * 74 + w * 2.4 * (1 - abs(t)), 70 - abs(t) * 34, 7, rp, bend=t * 66 + w * 5, lo=3, amb=.12, shaft=5, **N)
    # six wings
    def wing(s, y, base, spread, n, L, wd, cols, lift, amb, shaft=None, bend=26):
        for k in range(n):
            t = k / (n - 1)
            a = base + spread * t - lift * (1.1 - .5 * t)
            a = a if s > 0 else 180 - a
            l = L * (1 - .34 * t) * (1 if k else .93) + g * 1.5
            plume(c, X + s * (6 + 5 * t), y + 6 * t, a, l, wd, cols[min(len(cols) - 1, int(t * len(cols)))], bend=s * bend, lo=3, amb=amb + (.07 if k % 2 else -.07), shaft=shaft, **N)
    # lowest pair, folded down like hands; middle pair, open; highest pair, already going
    for s in (1, -1):
        wing(s, 84, 24, 32, 5, 66, 7.4, ("violet", "plum", "plum"), f * .4, .04, 5, -26)
        wing(s, 84, 26, 30, 4, 40, 6.6, ("pink", "pink"), f * .4, .08, None, -22)
    for s in (1, -1):
        wing(s, 78, -24, 34, 6, 84, 7.8, ("plum", "plum", "pink", "pink"), f * .8, .06, 5, 14)
        wing(s, 78, -22, 32, 5, 56, 7.4, ("clay", "clay"), f * .8, .1, None, 14)
    for s in (1, -1):
        wing(s, 72, -88, 54, 8, 104, 8.4, ("violet", "violet", "violet", "plum", "plum", "pink"), f, .06, 5, 34)
        wing(s, 74, -82, 54, 7, 72, 8, ("pink", "pink", "pink", "clay"), f * .95, .1, 5, 32)
        wing(s, 76, -74, 56, 6, 45, 7.6, ("ember", "ember"), f * .9, .14, None, 28)
        wing(s, 78, -60, 74, 6, 25, 5, ("gold",), f * .8, .42)
    # neck in one long curve, head bowed to the left; the body a flame shaped like someone kind
    with c.at(dy=p.b * 1.2 - p.wind * 3 + p.hit * 3, rot=-p.hit * 6 + p.wind * 6 + w * .7, cx=X, cy=84):
        for k, (a, L, rp) in enumerate(((-24, 26, "plum"), (-42, 31, "pink"), (-60, 34, "clay"), (-78, 34, "ember"), (-96, 30, "gold"))):
            x, y = plume(c, X - 1, 30, a + w, L, 3, rp, bend=-24, lo=4, amb=.2, shaft=5, **N)
            c.part(ell(x, y, 2.2, 2.2), "gold", flat=5, shadow=0, **N); c.px(x, y, "bone", 5)
        sil = limb([(X, 122, .8), (X, 106, 6), (X - 1, 90, 10.5), (X, 75, 10), (X + 7, 60, 6.6), (X + 9, 47, 6), (X + 3, 36, 6.4), (X - 5, 34, 7.6), (X - 9, 35, 6.6)], n=10)
        c.part(grown(sil, 1), "clay", flat=4, shadow=2, **N)
        c.part(sil, "gold", lo=4, amb=.34, shadow=0, **N)
        c.part(limb([(X, 113, .8), (X, 102, 3.4), (X - 2, 89, 6.6), (X - 1, 75, 6), (X + 5, 60, 3.8), (X + 6, 47, 3.4), (X + 1, 37, 3.8), (X - 6, 34, 5), (X - 9, 35, 4.2)], n=10), "bone", flat=5, shadow=0, **N)
        c.part(ell(X - 1, 84, 7 + g, 8 + g), "gold", flat=5, shadow=0, **N); c.part(ell(X - 1, 84, 5 + g, 6 + g), "ember", flat=4, shadow=0, **N); c.part(ell(X - 1, 84, 3 + g, 4 + g), "bone", flat=5, shadow=0, **N)
        for y in (96, 101):
            c.stamp(X - 5, y, ["y..y..y", ".yy.yy."])
        c.part(blob([(X - 13, 32), (X - 20, 36), (X - 29, 46, 1), (X - 19, 43), (X - 12, 41)]), "ember", con=1.2, lo=3, amb=.12, shadow=0, **N)
        c.line([(X - 26, 44), (X - 20, 41), (X - 13, 39)], "clay", 2)
        if p.hit or p.wind:
            c.stamp(X - 12, 31, [".kkkk", "kvVwk", ".vvv."], keys={"k": ("russet", 1), "v": ("violet", 3), "V": ("violet", 2), "w": ("bone", 5)})
        else:                       # eyes closed; it has seen it before, and it was lovely
            c.stamp(X - 12, 33, ["k....k", ".kkkk."], keys={"k": ("russet", 2)})
        c.stamp(X - 8, 38, ["PPP"])
        o = p.i if p.anim == "idle" else 1
        c.px(X - 11, 38 + o * 3, "blue", 5); c.px(X - 11, 39 + o * 3, "blue", 4)
    # it is going: the far edges come apart into motes, a little more on every breath
    ox, oy = c.pt(X, 72)
    d = np.hypot((c.X - ox) / 92.0, (c.Y - oy) / 96.0)
    d = d + np.maximum(0, (c.Y - oy) / 86.0) * .18
    B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    n = noise(c.X, c.Y - p.i * 2, 5, 3) * .3 + B[c.Y % 4, c.X % 4] * .28 + _hash(c.X // 2, c.Y // 2, 4) * .16
    gone = (d - .78 + g * .02) * 1.5 > n
    c.ramp[gone] = -1; c.fix[gone] = False; c.noline[gone] = False
    r = np.random.RandomState(5)
    for k in range(70):
        a, q = r.uniform(0, 2 * math.pi), r.uniform(.84, 1.16)
        o = (p.i * 1.6 + k * .37) % 6.4 if p.anim == "idle" else p.hit * 6
        x, y = X + math.cos(a) * 88 * q, 70 + math.sin(a) * 82 * q - o
        if k % 9 == 0:
            c.stamp(x - 1, y - 1, [".Y.", "YwY", ".Y."])
        else:
            c.px(x, y, ("gold", "pink", "bone", "ember")[k % 4], 5)
    c.noline[:] = True
