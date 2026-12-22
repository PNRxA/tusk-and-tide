from .base import *
from .base import _hash, _sh

G = "act1"


@creature("compy", 48, 40, group=G, lunge=8)
def compy(c, p):
    R = "fern"
    w = p.s
    c.part(limb([(28, 21, 5), (36, 20, 3.2), (43, 15 + w, 1.8), (47, 8 + w * 1.6, .8)]), R, amb=-.03)
    dleg(c, 24, 24, 39, 3.8, R, amb=-.3)
    b = c.part(blob([(14, 19), (20, 14), (29, 15), (34, 21), (29, 28), (19, 28)]), R)
    c.mark(blob([(12, 21), (18, 23), (26, 30), (14, 31)]), "gold", within=b)
    for x in (22, 26, 30, 35, 40):
        c.mark(ell(x, 15 + abs(x - 27) * .25 * (x < 34), 1, 3.6), None, d=-1)
    dleg(c, 28, 24, 39, 4.6, R)
    c.part(limb([(18, 24, 1.8), (13, 26 - p.hit * 3, 1.3), (11, 24 - p.hit * 3, 1)]), R)
    with c.at(rot=p.s * 2, cx=18, cy=20):
        c.part(limb([(19, 21, 4.4), (15, 15, 3.4), (15, 9, 3.4)]), R)
        with c.at(rot=-p.mouth * 22 - 8, cx=16, cy=10):
            c.part(blob([(17, 10), (9, 11), (3, 11), (4, 13.5), (14, 14)]), "gold", amb=-.1)
        c.part(blob([(4, 10), (10, 12.5), (14, 12)]), "pink", hi=2, line=None, shadow=0)
        c.part(blob([(1, 9), (4, 5.5), (10, 4), (15, 2), (20, 6), (18, 11), (9, 11.4), (2, 11)]), R)
        teeth(c, [(3, 11), (13, 11.5)], 3, 1)
        c.px(3, 7, R, 0)
        eye(c, 9, 4, "o", 5, "angry", p.blink)
        for x, y, l in ((16, 3, 6), (19, 6, 6), (20, 10, 5)):
            c.part(poly([(x - 1.5, y), (x + l, y - 3), (x + 1.5, y + 2)]), "ember", line=None, amb=.1)


@creature("spitter", 64, 64, group=G)
def spitter(c, p):
    R = "teal"
    w = p.s
    c.part(limb([(38, 40, 7.5), (49, 41, 5), (57, 36 + w, 3), (62, 27 + w, 1.2)]), R, tex=scales(.12))
    dleg(c, 34, 44, 63, 5.5, R, amb=-.3)
    b = c.part(blob([(21, 34), (30, 27), (42, 32), (46, 42), (38, 50), (26, 49)]), R, tex=scales(.12))
    c.mark(blob([(18, 36), (25, 37), (32, 46), (32, 54), (18, 52)]), "gold", within=b)
    for x, y in ((33, 27), (38, 29), (43, 33), (48, 35), (53, 34)):
        c.mark(ell(x, y, 1.4, 5, -15), "violet")
    dleg(c, 40, 44, 63, 7, R, tex=scales(.12))
    # frill behind the head
    f = 1 + p.hit * .3 + p.b * .05 - p.wind * .25
    with c.at(sx=f, sy=f, cx=27, cy=21):
        fr = c.part(blob([(26, 40, 1), (18, 37), (15, 30), (24, 24), (22, 6), (30, 1), (34, 5, 1), (39, 4), (41, 10, 1), (45, 13), (44, 20, 1), (46, 26), (42, 31, 1), (40, 36), (34, 35, 1)]), "pink", con=.9)
        c.mark(ell(29, 20, 11, 14), "ember", within=fr)
        c.mark(ell(28, 20, 7, 9), "gold", within=fr)
        for a in range(-75, 100, 25):
            t = math.radians(a)
            c.line([(28, 20), (28 + math.cos(t) * 18, 20 + math.sin(t) * 18)], "pink", 1, over=True)
    c.part(limb([(29, 37, 5.4), (25, 29, 4), (25, 21, 4)]), R, tex=scales(.12))
    c.part(limb([(25, 40, 2.4), (18, 43 - p.hit * 4, 1.8), (15, 40 - p.hit * 5, 1.4)]), R)
    c.stamp(13, 38 - p.hit * 5, ["w.w", "WwW"])
    # head
    with c.at(rot=-p.mouth * 18 - 5, cx=27, cy=20):
        c.part(blob([(28, 20), (18, 23), (9, 22), (10, 25), (24, 27)]), "gold", amb=-.1)
    c.part(blob([(10, 21), (24, 24), (26, 20)]), "pink", hi=2, line=None, shadow=0)
    c.part(blob([(6, 17), (10, 13), (20, 12), (28, 13), (30, 21), (20, 22), (8, 22)]), R)
    teeth(c, [(9, 22), (21, 22)], 4, 2)
    c.part(blob([(17, 14, 1), (18, 5), (24, 0), (31, 1, 1), (29, 8), (28, 14, 1)]), "red", con=1.2, amb=-.1)
    c.part(blob([(10, 14, 1), (11, 6), (17, 2), (24, 3, 1), (22, 9), (21, 14, 1)]), "ember", con=1.2)
    c.line([(13, 12), (15, 7)], "ember", 1); c.line([(17, 12), (20, 6)], "ember", 1)
    c.stamp(9, 16, ["k"])
    eye(c, 17, 14, "y", 5, "angry", p.blink)
    drops(c, [(12, 24), (16, 26)], "fern", p)
    if p.hit > .9:
        c.part(limb([(6, 24, 2), (1, 23, 2.6), (-5, 24, 3)]), "fern", amb=.2)


@creature("mossback", 72, 56, group=G, lunge=5)
def mossback(c, p):
    S, R = "stone", "moss"
    ret = p.hurt * 7
    c.part(limb([(58, 45, 4), (66, 47 + p.s, 1.4)], smooth=False), R)
    for x, a in ((26, -.3), (52, -.3)):
        c.part(limb([(x, 42, 6), (x - 1, 53, 5)], smooth=False), R, amb=a)
    # head & neck
    hx = -p.hit * 5 + ret + p.wind * 4
    c.part(limb([(24, 41, 6.5), (16 + hx, 36, 5.5)], smooth=False), R, tex=pebbles(.15))
    with c.at(dx=hx, dy=p.s * .5):
        with c.at(rot=-p.mouth * 16, cx=17, cy=36):
            c.part(blob([(18, 35), (4, 37), (5, 41), (16, 42)]), R, amb=-.15)
        c.part(blob([(1, 35), (4, 28), (12, 25), (20, 29), (20, 38), (10, 38), (2, 39, 1)]), R, tex=pebbles(.12))
        c.line([(2, 38), (9, 37), (16, 38)], R, 0)
        c.stamp(4, 31, ["k"])
        eye(c, 8, 28, "o", 4, "calm", p.blink)
        c.line([(7, 27), (13, 27)], R, 1)
    # shell
    sh = c.part(blob([(17, 42), (22, 25), (38, 14), (55, 20), (65, 42), (56, 48), (26, 48)]), S, tex=rock(12, .35, .3, 4), con=1.05)
    c.part(limb([(17, 43, 3), (40, 47.5, 3), (66, 43, 3)]), "fur", amb=.05, tex=bark(.2, 3))
    # moss cap
    m = c.part(blob([(20, 32), (24, 22), (38, 12), (55, 17), (63, 33), (57, 30), (53, 36), (48, 30), (42, 34), (36, 28), (31, 35), (26, 29)]), "fern", tex=grain(.22, 2.4, 3), tuft=2, tdir=(0, 1))
    # little garden
    c.part(limb([(42, 14, 1.4), (43, 8, 1.2)], smooth=False), "bone")
    c.part(blob([(37, 8), (43, 2), (49, 8), (43, 10)]), "red", con=1.1)
    c.px(41, 6, "bone", 5); c.px(45, 5, "bone", 5)
    c.part(limb([(50, 17, 1), (51, 12, 1)], smooth=False), "bone")
    c.part(blob([(47, 13), (51, 9), (55, 13)]), "red")
    for a, l in ((-150, 11), (-120, 13), (-95, 12), (-65, 9)):
        t = math.radians(a + p.s * 4)
        c.line([(30, 18), (30 + math.cos(t) * l * .6, 18 + math.sin(t) * l * .8), (30 + math.cos(t) * l * 1.1, 18 + math.sin(t) * l * .7)], "fern", 4)
    for x in (32, 57):
        leg(c, [(x, 43, 6.5), (x - 2, 52, 5.4)], R, tex=pebbles(.15))
        for k in range(3):
            c.stamp(x - 7 + k * 4, 53, ["W", "w"])


@creature("fern_stalker", 72, 52, group=G, lunge=9, lean=.05)
def fern_stalker(c, p):
    R = "moss"
    w = p.s
    c.part(limb([(44, 28, 6), (55, 26, 4), (64, 20 + w, 2.4), (71, 11 + w, 1)]), R)
    dleg(c, 34, 34, 51, 5.4, R, amb=-.3, step=p.hit * 4)
    b = c.part(blob([(19, 28), (30, 21), (44, 22), (50, 31), (42, 39), (27, 39)]), R)
    c.mark(blob([(16, 32), (28, 34), (40, 42), (18, 42)]), "bone", within=b)
    for x, y in ((28, 26), (35, 26), (42, 27), (50, 27), (57, 25)):
        c.mark(blob([(x - 2, y - 5), (x + 2, y - 3), (x, y + 6, 1)]), None, d=-2)
    dleg(c, 41, 33, 51, 6.6, R, sickle=True, step=-p.hit * 5)
    # leaf-fronds along the back & tail
    for k, (x, y, l, a) in enumerate([(68, 14, 8, -40), (62, 20, 11, -45), (54, 23, 14, -48), (46, 21, 16, -52), (38, 20, 17, -58), (30, 20, 16, -66), (23, 19, 13, -74)]):
        t = math.radians(a + p.s * 3 * (k % 2 * 2 - 1) - p.hit * 14 + p.wind * 14)
        ux, uy = math.cos(t), math.sin(t)
        q = l * .3
        c.part(blob([(x, y + 1, 1), (x + ux * l * .45 - uy * q, y + uy * l * .45 + ux * q), (x + ux * l, y + uy * l, 1), (x + ux * l * .45 + uy * q, y + uy * l * .45 - ux * q)]), "fern", con=1.2)
        c.line([(x, y), (x + ux * l * .8, y + uy * l * .8)], "fern", 1)
    # arms
    c.part(limb([(25, 33, 3), (19, 39 - p.hit * 6, 2), (13 - p.hit * 3, 36 - p.hit * 8, 1.6)]), R)
    c.stamp(9 - p.hit * 3, 35 - p.hit * 8, ["w..", ".Ww", "wW.", ".w."])
    # neck/head low
    c.part(limb([(26, 28, 6), (19, 23, 4.6), (16, 19, 4)]), R)
    with c.at(rot=-p.mouth * 20 - 4, cx=18, cy=20):
        c.part(blob([(19, 19), (10, 21), (0, 20), (1, 23), (14, 25)]), "bone", amb=-.12)
    c.part(blob([(1, 20), (14, 23), (16, 19)]), "pink", hi=2, line=None, shadow=0)
    c.part(blob([(-2, 16), (2, 12.5), (12, 11), (20, 11), (23, 17), (17, 21), (6, 20.5), (-1, 20)]), R)
    teeth(c, [(0, 20), (14, 20.5)], 3, 2)
    c.mark(blob([(6, 11), (14, 10), (22, 14), (14, 14)]), None, d=-1)
    c.px(0, 15, R, 0)
    eye(c, 9, 12, "e", 5, "angry", p.blink)


@creature("bog_slug", 72, 48, group=G, lunge=6, lean=.06)
def bog_slug(c, p):
    R = "violet"
    w = p.s
    c.part(blob([(4, 47), (14, 42), (60, 42), (71, 46), (70, 49), (4, 49)]), "moss", amb=.12)
    b = c.part(blob([(10, 40), (12, 24 - w * .5), (20, 15), (31, 15), (42, 23 + w * .5), (55, 31 + w), (62, 40), (72, 45), (50, 47), (12, 47)]), R, tex=grain(.13, 3, 2))
    # frilled foot
    c.part(blob([(6, 45), (10, 40), (18, 43), (26, 40), (34, 43.5), (42, 40), (50, 43.5), (58, 41), (71, 47), (40, 48), (8, 48)]), "pink", con=.9)
    # leopard spots
    for x, y, r in ((36, 27, 3), (44, 31, 2.6), (53, 34, 3), (28, 22, 2.4), (47, 38, 2), (36, 36, 2.2), (61, 40, 2), (28, 31, 1.8)):
        m = c.mark(ell(x, y, r + 1, r * .8), None, d=-1, within=b)
        c.mark(ell(x, y, r - .8, r * .4), "teal", within=b)
    # mantle with moss
    c.part(blob([(24, 20), (32, 11), (46, 16), (53, 26), (44, 27), (32, 25)]), "moss", tex=grain(.24, 2.6, 5), tuft=2, tdir=(1, 1))
    c.part(limb([(41, 15, 1), (43, 9, .8)], smooth=False), "fern", line=None)
    c.part(blob([(40, 8), (44, 5), (47, 9), (43, 11)]), "fern", amb=.1)
    # mouth
    c.part(blob([(9, 32), (16, 30), (22, 32), (20, 36 + p.mouth * 4), (11, 36 + p.mouth * 4)]), "pink", hi=2, puff=.4)
    c.stamp(11, 32, ["w..w..w"]); c.stamp(12, 35 + p.mouth * 4, ["w..w"])
    drops(c, [(13, 37), (19, 36)], "fern", p)
    # eye stalks
    for x, dx, a in ((22, 4, -.18), (15, -2, 0)):
        ex, ey = x + dx - 3 + w * .7, 6 + (dx > 0) * -2 - p.b
        c.part(limb([(x, 20, 3), (x + dx * .4, 13, 2.2), (ex, ey, 2)]), R, amb=a)
        c.part(ell(ex, ey, 4, 3.8), "gold", amb=.1 + a)
        if p.blink:
            c.line([(ex - 3, ey), (ex + 2, ey)], "violet", 0)
        else:
            c.stamp(ex - 3, ey - 1, ["kkk", "kwk"][:2])


@creature("spore_puff", 52, 56, group=G)
def spore_puff(c, p):
    w = p.s
    step = p.hit * 3
    for x, a in ((21 - step, -.2), (33, 0)):
        c.part(limb([(x, 46, 3.6), (x - 1, 52, 3)], smooth=False), "bone", amb=a - .1)
        c.part(blob([(x - 7, 55), (x - 4, 51), (x + 3, 51), (x + 4, 55.5)]), "fur", amb=a)
    c.part(blob([(16, 29), (37, 28), (39, 42), (34, 49), (20, 49), (14, 42)]), "bone", tex=bark(.12, 3, 1))
    # stubby arms
    c.part(limb([(17, 38, 2.6), (11 - p.hit * 4, 41 - p.hit * 6, 2.4), (8 - p.hit * 5, 38 - p.hit * 9 + w, 2.2)]), "bone")
    c.part(limb([(37, 37, 2.6), (43, 40, 2.4), (45, 36 - w, 2.2)]), "bone", amb=-.12)
    # gills
    c.part(blob([(4, 27), (26, 25), (49, 26), (43, 32), (26, 34), (10, 32)]), "clay", amb=-.18, tex=bark(.3, 2, 6))
    # cap
    sq = p.b * .8
    cap = c.part(blob([(1, 26), (5, 13 - sq), (17, 3 - sq), (33, 2 - sq), (46, 11 - sq), (51, 25), (44, 29), (26, 27), (8, 29)]), "red", con=1.1)
    for x, y, a, b in ((12, 14, 4, 3.4), (25, 8, 5, 3.4), (39, 13, 3.6, 3.4), (31, 19, 3.4, 2.4), (18, 22, 2.6, 1.8), (45, 22, 2.4, 2.4), (6, 23, 1.6, 1.8)):
        c.mark(ell(x, y - sq * .6, a, b), "bone", within=cap)
    # grumpy sleepy face
    if p.blink:
        c.stamp(16, 39, ["kkk.....kkk"])
    else:
        c.stamp(16, 36, ["kkk.....kkk", ".kwk...kkw.", ".kkk...kkk.", ".kk.....kk."])
    if p.mouth > .3:
        c.part(ell(22.5, 44, 3, 1 + p.mouth * 2.2), "red", hi=1, line=None, shadow=0)
    else:
        c.stamp(20, 43, [".kkk.", "k...k"])
    c.px(15, 42, "pink", 4); c.px(16, 42, "pink", 4); c.px(28, 42, "pink", 4); c.px(29, 42, "pink", 4)
    for k, (x, y) in enumerate(((6, 6), (47, 4), (2, 18), (50, 14))):
        o = (p.i + k) % 4
        c.stamp(x, y - o, ["YG", "GG"] if k % 2 else ["Y"])


@creature("dragonfly", 72, 56, group=G, fly=True, shade=0, lunge=9)
def dragonfly(c, p):
    R = "teal"
    f = [0, 1, 0, 1][p.i % 4] if p.anim == "idle" else p.i % 2

    def wing(x, y, ang, l, wd, amb):
        a = math.radians(ang)
        ux, uy = math.cos(a), math.sin(a)
        P_ = lambda t, s: (x + ux * l * t - uy * wd * s, y + uy * l * t + ux * wd * s)
        m = c.part(blob([(x, y, 1), P_(.35, -.5), P_(.8, -.6), P_(1, -.1), P_(.85, .45), P_(.4, .4)]), "blue", lo=3, amb=amb, puff=.4, shadow=0)
        for s in (-.25, .1):
            c.line([P_(.05, s * .3), P_(.9, s)], "blue", 2, over=True)
        for t in (.3, .45, .6, .75, .88):
            c.line([P_(t, -.45), P_(t + .04, .35)], "blue", 3, over=True)
        c.px(*P_(.82, -.45), "red", 3); c.px(*P_(.86, -.42), "red", 3)
    wing(27, 27, -62 + f * 22, 27, 9, -.15)
    wing(33, 27, -38 + f * 22, 27, 9, -.15)
    # abdomen
    for k in range(8):
        t = k / 7
        x, y = 34 + 34 * t, 30 + 7 * t * t + p.s * t * 1.5 - p.hit * 12 * t * t
        c.part(ell(x, y, 3.2, 3.4 - t * 1.5), R if k % 2 == 0 else "gold")
    c.part(blob([(68, 34 + p.s * 1.5 - p.hit * 12), (73, 32 + p.s - p.hit * 12, 1), (70, 37 + p.s - p.hit * 12)]), "ember", line=None)
    # legs
    for x in (21, 25, 29):
        c.line([(x, 33), (x - 3, 39), (x - 1 - p.hit * 4, 45)], "stone", 0)
    c.part(blob([(18, 28), (22, 21), (32, 21), (37, 29), (31, 36), (21, 35)]), R, tex=fur(.14, 1, 1))
    c.mark(limb([(26, 20, 1), (24, 36, 1)]), "gold")
    c.mark(limb([(32, 20, 1), (30, 36, 1)]), "gold")
    wing(26, 24, -112 + f * 24, 25, 9, .05)
    wing(31, 24, -76 + f * 26, 26, 9, .05)
    # head
    c.part(ell(14, 29, 6, 6), R)
    c.part(blob([(7, 34), (12, 33), (15, 37), (8, 39 + p.mouth * 3)]), "gold")
    c.stamp(6, 36, ["w..w", ".w.w"])
    e = c.part(blob([(6, 27), (9, 20), (16, 20), (19, 27), (13, 33), (7, 32)]), "red", con=1.2)
    if p.blink:
        c.mark(e, None, d=-1)
    else:
        c.stamp(8, 22, [".ww", "ww.", "w.."])
        c.stamp(12, 29, ["R.R", ".R.", "R.R"])


@creature("thornling", 52, 48, group=G)
def thornling(c, p):
    w = p.s
    R = "moss"
    for x, a, k in ((17, -.25, -1), (35, -.25, 1), (13, 0, 1), (39, 0, -1)):
        c.part(limb([(x, 36, 2.6), (x + (x - 26) * .3, 40, 1.8), (x + (x - 26) * .35 - p.hit * 3, 46.5, 1.6)]), "fur", amb=a, tex=bark(.2, 3))
    for k, a in enumerate(range(-200, 60, 26)):
        t = math.radians(a + p.s * 2)
        l = 10 if k % 2 else 7
        l += p.hit * 3 + p.b
        x, y = 26 + math.cos(t) * 15, 27 + math.sin(t) * 15
        c.part(poly([(x - math.sin(t) * 2.6, y + math.cos(t) * 2.6), (x + math.cos(t) * l, y + math.sin(t) * l), (x + math.sin(t) * 2.6, y - math.cos(t) * 2.6)]), "clay", con=1.2)
    c.part(ell(26, 27, 17, 15.5), R, amb=-.3)
    # woven brambles
    for k, q in enumerate([[(10, 24), (20, 14), (36, 15), (42, 28)], [(11, 33), (18, 40), (33, 41), (42, 33)], [(12, 18), (14, 30), (26, 40), (38, 36)], [(18, 12), (30, 20), (41, 24), (40, 34)], [(9, 27), (18, 22), (32, 12), (39, 18)]]):
        c.part(limb([(x, y, 2.3) for x, y in q]), "fern" if k % 2 else R, tex=bark(.2, 3, k))
        for j in (0, 1, 2):
            x, y = q[j]
            c.px(x + 1, y - 3, "bone", 4); c.px(x + 1, y - 2, "bone", 2)
    # face hole
    c.part(blob([(12, 26), (18, 20), (30, 21), (35, 27), (30, 35), (17, 35)]), "night", lo=0, hi=1)
    if p.blink:
        c.stamp(16, 28, ["ooo...ooo"])
    else:
        c.stamp(16, 25, ["oo.....oo", "Ooo...ooO", "OeO...OeO", ".O.....O."])
    c.stamp(18, 32, ["w.w.w.w", "wwwwwww"] if p.mouth < .4 else ["wwwwwww", "w.w.w.w", ".......", ".w.w.w."])
    c.stamp(33, 9, [".PP.PP.", "PQPQPQP", ".PPYPP.", "PQPYPQP", ".PP.PP."])
    c.stamp(9, 15, ["gG.", "GgG", ".gg"])


@creature("egg_thief", 72, 64, group=G, lunge=6)
def egg_thief(c, p):
    R = "gold"
    w = p.s
    # tail with feather fan
    c.part(limb([(40, 42, 6), (52, 42, 4), (61, 37 + w, 2.4)]), R)
    for a in (-60, -35, -10, 15):
        t = math.radians(a + w * 3)
        c.part(blob([(59, 38 + w, 1), (59 + math.cos(t) * 8 - math.sin(t) * 2, 38 + w + math.sin(t) * 8 + math.cos(t) * 2), (59 + math.cos(t) * 13, 38 + w + math.sin(t) * 13), (59 + math.cos(t) * 8 + math.sin(t) * 2, 38 + w + math.sin(t) * 8 - math.cos(t) * 2)]), "teal")
    dleg(c, 31, 46, 63, 4.6, "clay", amb=-.25, step=p.hit * 3)
    # sack
    c.part(blob([(41, 20, 1), (45, 14, 1), (48, 19), (60, 24), (65, 36), (58, 46), (44, 46), (37, 34)]), "bone", amb=-.12, tex=bark(.12, 4, 2))
    c.part(limb([(41, 20, 2), (48, 20, 2)], smooth=False), "red")
    c.part(ell(43.5, 13, 3.8, 5), "teal", behind=True)
    c.part(ell(49, 14, 3.6, 4.6), "bone", behind=True, amb=.1)
    c.stamp(41, 11, ["t.", "..t", "t."]); c.stamp(50, 12, ["b.b"])
    c.line([(52, 28), (56, 27), (58, 31)], "bone", 1); c.line([(47, 38), (50, 41), (55, 40)], "bone", 1)
    # body
    b = c.part(blob([(21, 34), (28, 28), (38, 31), (44, 41), (38, 49), (26, 49)]), R, tex=feathers(.2, 5, 4), tuft=2, tdir=(1, 1))
    c.mark(blob([(17, 36), (24, 38), (30, 46), (28, 54), (18, 50)]), "bone", within=b)
    dleg(c, 37, 45, 63, 6, "clay")
    c.part(blob([(29, 40), (38, 37), (45, 43), (41, 50), (33, 51)]), R, tex=feathers(.2, 5, 4), line=None)
    # neck + head
    c.part(limb([(27, 35, 5.6), (22, 27, 4), (21, 20, 4)]), R, tex=feathers(.15, 4, 4))
    # strap hand over shoulder
    c.part(limb([(29, 36, 3), (37, 30, 2.4), (43, 21, 2.2)]), R, amb=-.05)
    c.stamp(41, 19, ["wW.", ".wW"])
    c.part(blob([(14, 12), (17, 2), (24, 0), (28, 6), (27, 15)]), "red", con=1.2)
    c.line([(18, 10), (20, 4)], "red", 1); c.line([(22, 10), (24, 4)], "red", 1)
    c.part(blob([(10, 15), (16, 9), (25, 10), (29, 17), (24, 24), (14, 24)]), R)
    # parrot beak
    with c.at(rot=-p.mouth * 22, cx=15, cy=21):
        c.part(blob([(16, 20), (8, 21), (8, 24), (14, 26)]), "stone", amb=.1)
    c.part(blob([(17, 12), (10, 11), (5, 15), (3, 23, 1), (9, 20), (17, 21)]), "ember", con=1.1)
    c.px(9, 14, "ember", 1)
    c.part(blob([(13, 13), (19, 10), (26, 13), (22, 15)]), "stone", line=None, hi=3)
    eye(c, 15, 12, "c", 6, "calm", p.blink)
    c.line([(14, 12), (19, 11)], "stone", 0)
    # near feathered arm clutching an egg / swiping
    ax, ay = 14 - p.hit * 9, 43 - p.hit * 10 + w * .5
    c.part(limb([(29, 39, 3.6), (24, 45 - p.hit * 5, 3), (ax + 3, ay, 2.2)]), R, tex=feathers(.2, 4, 4), tuft=3, tdir=(1, 2))
    if p.hit < .5:
        c.part(ell(ax - 1, ay - 3, 4.4, 5.6), "violet", amb=.15)
        c.stamp(ax - 3, ay - 5, ["m..", "..m", "m.."])
    c.stamp(ax - 1, ay - 1, ["wW.", "w.w", ".w."])


@creature("mud_crab", 80, 48, group=G, lunge=6, lean=.04)
def mud_crab(c, p):
    R = "clay"
    w = p.s
    for k, (x, fx) in enumerate(((52, 66), (56, 73), (30, 20), (26, 14))):
        o = (w if k % 2 else -w)
        c.part(limb([(x, 34, 2.8), ((x + fx) / 2 + (4 if fx > x else -4), 26 + k % 2 * 3 + o, 2.2), (fx + (5 if fx > x else -2), 45, 1.2)]), R, amb=-.2 if k % 2 else -.05)
    # small far claw
    c.part(limb([(56, 32, 3), (66, 27 + w, 3)]), R)
    c.part(blob([(62, 27 + w), (66, 18 + w), (74, 14 + w, 1), (71, 21 + w, 1), (77, 19 + w, 1), (72, 29 + w)]), R)
    b = c.part(blob([(20, 32), (26, 21), (42, 16), (58, 21), (64, 32), (56, 42), (30, 42)]), R, tex=pebbles(.16, 5))
    c.mark(blob([(20, 36), (42, 38), (64, 35), (58, 46), (28, 46)]), "bone", within=b)
    # mud & reeds on top
    c.part(blob([(25, 24), (32, 14), (44, 11), (56, 16), (61, 27), (55, 24), (52, 29), (46, 23), (40, 27), (34, 22), (30, 28)]), "fur", amb=-.12, tex=grain(.2, 3, 2))
    for x, h in ((46, 14), (50, 10), (53, 16)):
        c.line([(x, 16), (x + 1 + w * .5, 16 - h * .6), (x + 3 + w, 16 - h)], "fern", 3)
        c.line([(x + 1, 16), (x + 2 + w * .5, 16 - h * .6)], "fern", 2)
    # eyes
    for x, h in ((30, 12), (39, 10)):
        c.part(limb([(x + 1, 24, 1.8), (x + w * .4, h + 3, 1.6)], smooth=False), R)
        c.part(ell(x + w * .4, h, 3.6, 3.8), "bone", amb=.1)
        if p.blink:
            c.line([(x - 3, h), (x + 2, h)], "stone", 0)
        else:
            c.stamp(x - 3 + w * .4, h - 2, ["kkk..", ".kkk", ".kk."])
    # mouth
    c.part(blob([(30, 33), (42, 33), (40, 38 + p.mouth * 2), (32, 38 + p.mouth * 2)]), "stone", lo=0, hi=1, line=None)
    c.stamp(31, 33, ["w..w..w.w"])
    # giant claw
    ox, oy = -p.hit * 6 + p.wind * 5, -p.wind * 8 + p.hit * 3 - p.b * .6
    c.part(limb([(30, 34, 4), (22 + ox * .4, 36 + oy * .5, 4), (17 + ox, 33 + oy, 4.6)]), R)
    with c.at(dx=ox, dy=oy):
        with c.at(rot=p.mouth * 22, cx=16, cy=28):
            c.part(blob([(12, 26), (4, 20), (-1, 9, 1), (7, 12), (13, 19), (18, 24)]), R, amb=-.08)
            c.stamp(5, 15, ["w", ".", "w"])
        c.part(blob([(10, 34), (8, 26), (13, 18), (12, 8), (8, 1, 1), (20, 6), (27, 18), (26, 31), (18, 37)]), R, tex=pebbles(.16, 5), con=1.1)
        for y in (9, 13, 17):
            c.stamp(11, y, ["wW"])


def _beardog(c, p, R, s=1.0):
    pass


@creature("lost_cub", 48, 46, group=G, lunge=6)
def lost_cub(c, p):
    R = "fur"
    T = fur(.18, 1, 2)
    w = p.s
    c.part(limb([(36, 40, 3.4), (43, 37, 3.4), (46, 30 + w, 2.4)]), R, tuft=2, tdir=(1, 1))
    c.part(blob([(20, 28), (30, 25), (39, 33), (41, 43), (34, 45.5), (20, 45)]), R, tex=T, tuft=1)
    c.part(blob([(28, 38), (36, 34), (42, 40), (40, 45.5), (28, 45.5)]), R, tex=T)
    c.part(limb([(33, 44, 1.9), (26, 44.4, 1.8)], smooth=False), R, line=None)
    c.part(blob([(17, 30), (24, 29), (27, 38), (23, 43), (17, 40)]), "bone", tex=T, tuft=2, tdir=(0, 1))
    for x, a in ((23, -.15), (18 - p.hit * 5, .03)):
        c.part(limb([(x + 2, 34, 3.2), (x, 43.4 - p.hit * 4, 2.6)], smooth=False), R, amb=a, tex=T)
        c.part(limb([(x + 1, 43.6 - p.hit * 4, 2), (x - 3, 43.8 - p.hit * 4, 1.9)], smooth=False), R, amb=a, line=None)
    with c.at(dy=p.b * .5, rot=p.s * 2, cx=20, cy=28):
        # ears
        c.part(blob([(27, 12), (33, 3), (39, 7), (36, 18)]), R, tex=T)
        c.part(blob([(30, 12), (34, 6), (36, 9), (34, 16)]), "pink", hi=3, line=None, shadow=0)
        c.part(blob([(10, 9), (9, 1), (16, 3), (18, 10)]), R, amb=-.12)
        c.part(blob([(4, 20), (9, 10), (20, 5), (32, 9), (37, 20), (32, 29), (20, 32), (9, 30)]), R, tex=T, tuft=2, tdir=(1, 1))
        c.mark(blob([(16, 4), (24, 4), (25, 10), (21, 14), (18, 10)]), None, d=-1)
        c.part(blob([(3, 22), (9, 19), (17, 22), (18, 28), (11, 31), (4, 28)]), "bone", line=None, shadow=0)
        c.stamp(3, 20, ["kkkk", "kKkk", ".kk."])
        c.line([(6, 24), (7, 26), (11, 27)], R, 0)
        if p.mouth > .3:
            c.part(ell(9, 28, 2.6, 1 + 2 * p.mouth), "pink", hi=2, line=None, shadow=0); c.stamp(7, 26, ["w..w"])
        if p.blink:
            c.stamp(17, 18, ["k....k", ".kkkk."]); c.stamp(7, 17, ["kk"])
        else:
            c.stamp(16, 13, ["..kkkk..", ".kffkkk.", "kwwkkkkk", "kwwkkkkk", "kkkkkkkk", "kkkkwkkk", ".kUUUUk.", "..kkkk.."])
            c.stamp(7, 14, [".kkk", "kwwk", "kwkk", "kkkk", "kUUk", ".kk."])
            c.stamp(17, 21 + p.i % 4, ["U.", "Cu", "uu"])
        c.stamp(14, 11, ["F..", ]) ; c.line([(17, 11), (21, 9)], R, 1)


@creature("mother_beardog", 88, 68, group=G, lunge=8)
def mother_beardog(c, p):
    R = "fur"
    T = fur(.2, 2, 3, 5, 6)
    w = p.s
    c.part(limb([(74, 32, 5), (83, 34 + w, 4.6), (87, 43 + w * 2, 2.6)]), R, tuft=3, tdir=(1, 2), tex=T)
    for x in (66, 28):
        leg(c, [(x, 40, 7), (x + 1, 54, 4.4), (x - 1, 62, 3.6)], R, foot=(x - 1, 64.4, 5, 2.8), claws=3, amb=-.32)
    c.part(blob([(20, 32), (32, 18), (50, 18), (68, 20), (80, 30), (80, 44), (66, 52), (44, 53), (26, 50)]), R, tex=T, tuft=3, tdir=(2, 2))
    c.speckle(blob([(24, 46), (44, 46), (74, 44), (70, 56), (30, 56)]).fn(c)[0], "bone", .3, 4, 2)
    c.mark(blob([(24, 14), (58, 12), (82, 24), (80, 32), (66, 27), (56, 31), (46, 26), (30, 30)]), None, d=-1)
    for x in (52, 59, 66):
        c.mark(blob([(x - 2, 22), (x + 3, 22), (x + 4, 38, 1), (x, 32)]), None, d=-1)
    leg(c, [(70, 40, 9), (73, 52, 5), (70, 62, 4)], R, foot=(70, 64, 7, 3.2), claws=3, tex=T)
    leg(c, [(34, 40, 9), (31 - p.hit * 6, 53, 5.4), (31 - p.hit * 10, 62 - p.hit * 6, 4.4)], R, foot=(31 - p.hit * 10, 64 - p.hit * 6, 8, 3.2), claws=3, tex=T)
    # neck ruff
    c.part(blob([(18, 22), (28, 12), (42, 18), (46, 34), (38, 46), (26, 44)]), R, tex=T, tuft=4, tdir=(1, 2), amb=.05)
    with c.at(dy=p.b * .6, rot=-p.hit * 6, cx=28, cy=28):
        c.part(blob([(32, 14), (36, 2), (44, 5), (41, 18)]), R); c.part(blob([(35, 13), (38, 6), (41, 8), (39, 16)]), "pink", hi=2, line=None, shadow=0)
        with c.at(rot=-p.mouth * 20 - 8, cx=26, cy=32):
            c.part(blob([(28, 30), (14, 34), (5, 34), (6, 38), (20, 41), (31, 38)]), R, amb=-.1)
            c.part(blob([(26, 31), (8, 34), (9, 36), (25, 35)]), "pink", hi=3, line=None, shadow=0)
            teeth(c, [(7, 33), (18, 33)], 4, 2, up=True, big=(0,))
        c.part(blob([(2, 26), (6, 20), (16, 18), (22, 9), (33, 9), (41, 20), (38, 33), (28, 36), (18, 33), (4, 32)]), R, tex=T)
        c.part(blob([(2, 27), (8, 22), (18, 23), (22, 29), (18, 33), (4, 32)]), "bone", line=None, shadow=0)
        c.part(blob([(14, 18), (22, 10), (24, 16), (16, 21)]), "stone", line=None, shadow=0, amb=.1)
        c.stamp(1, 21, [".kkkk", "kkKkk", "kkkkk", ".kkk."])
        teeth(c, [(5, 33), (18, 33)], 4, 2, big=(0,))
        c.line([(9, 24), (13, 23)], "bone", 1); c.line([(9, 27), (14, 25)], "bone", 1)
        eye(c, 20, 17, "y", 6, "angry", p.blink)
        c.line([(18, 15), (25, 18)], "stone", 0)


@creature("gorgon_boar", 104, 84, group=G, lunge=10, lean=.05)
def gorgon_boar(c, p):
    R = "ash"
    T = fur(.18, 2, 3, 5, 6)
    w = p.s
    c.part(limb([(90, 34, 2.4), (97, 38 + w, 1.8), (99, 47 + w * 2, 1.4)]), R, tuft=2, tdir=(0, 2))
    for x in (78, 36):
        c.part(limb([(x, 48, 8), (x + 2, 62, 4.4), (x, 74, 3.4)]), R, amb=-.35)
        c.part(blob([(x - 6, 83), (x - 4, 75), (x + 3, 75), (x + 4, 83)]), "stone", amb=-.1)
    c.part(blob([(26, 40), (34, 20), (50, 12), (68, 20), (86, 28), (95, 42), (88, 56), (64, 60), (42, 62), (28, 56)]), R, tex=T)
    c.mark(blob([(30, 54), (60, 54), (90, 50), (84, 66), (36, 66)]), None, d=-1)
    # bristle mane
    for k, (x, y, l) in enumerate([(84, 27, 8), (77, 23, 10), (70, 19, 12), (63, 15, 14), (56, 12, 16), (49, 11, 17), (42, 14, 16), (36, 18, 14)]):
        a = -62 + w * 2 * (k % 2 * 2 - 1) - p.hit * 8
        spikes(c, [(x, y + 3, l, a)], "red", w=6, amb=.05)
    for x in (82, 42):
        q = -p.hit * 8 if x == 42 else 0
        c.part(limb([(x, 46, 10), (x + 1 + q * .5, 62, 5), (x - 1 + q, 74 + q * .5, 4)]), R, tex=T)
        c.part(blob([(x - 8 + q, 83 + q * .5), (x - 5 + q, 75 + q * .5), (x + 4 + q, 75 + q * .5), (x + 5 + q, 83 + q * .5)]), "stone")
        c.line([(x - 2 + q, 78 + q * .5), (x - 2 + q, 83 + q * .5)], "stone", 0)
    # head: long hell-pig skull
    with c.at(dy=p.b * .7 + p.wind * -4 + p.hit * 4, rot=-p.hit * 6 + p.wind * 10, cx=40, cy=36):
        c.part(blob([(40, 24), (50, 16), (54, 24, 1), (48, 34)]), R, tex=T)
        with c.at(rot=-p.mouth * 18 - 6, cx=38, cy=46):
            c.part(blob([(42, 42), (24, 48), (8, 48), (6, 53), (12, 58), (20, 56), (28, 60), (38, 58), (46, 50)]), R, amb=-.1, tex=T)
            c.part(blob([(38, 44), (10, 48), (10, 51), (36, 51)]), "pink", hi=2, line=None, shadow=0)
            teeth(c, [(12, 48), (32, 46)], 5, 3, up=True)
            c.part(blob([(9, 50), (4, 44), (3, 34, 1), (9, 40), (14, 49)]), "bone", con=1.2)
        c.part(blob([(2, 38), (6, 31), (20, 30), (28, 20), (42, 18), (52, 30), (50, 44), (38, 48), (22, 45), (6, 46)]), R, tex=T)
        # warty cheek flange
        c.part(blob([(34, 42), (44, 38), (50, 44), (44, 54, 1), (38, 50)]), R, amb=.05)
        c.part(blob([(2, 37), (5, 32), (11, 33), (11, 45), (4, 45)]), "pink", amb=-.05)
        c.stamp(4, 36, [".k.", "kk.", "kk.", "...", "kk.", "kk."])
        teeth(c, [(13, 45), (33, 46)], 5, 3)
        c.part(blob([(14, 42), (18, 41), (17, 48), (12, 54, 1), (12, 48)]), "bone", con=1.2)
        for q in ((20, 31, 30, 35), (18, 34, 25, 37)):
            c.line([q[:2], q[2:]], R, 1)
        c.part(blob([(26, 24), (34, 21), (42, 26), (34, 28)]), R, line=None, amb=.2)
        if p.blink:
            eye(c, 29, 27, size=6, blink=True)
        else:
            c.stamp(28, 25, ["kkk.....", "kkkkkk..", ".oeekkkk", ".okekkk.", "..ooo..."])
        c.line([(36, 32), (41, 36), (40, 40)], "pink", 3)
    if p.anim != "hurt":
        for k in range(3):
            o = (p.i + k) % 4
            c.stamp(-2 - o - k * 2, 40 + k * 3 - o, ["bB", "Bb"][:1 + (o < 2)], keys={"b": ("steel", 5), "B": ("steel", 4)})


def _raptor(c, p, R, belly, stripe, acc, stout, kind):
    w = p.s
    T = scales(.12)
    c.part(limb([(50, 40, 7 + stout), (62, 38, 5), (73, 32 + w, 3), (81, 22 + w, 1.2)]), R, tex=T)
    dleg(c, 40, 46, 71, 6.5, R, amb=-.32, sickle=True, step=p.hit * 5)
    b = c.part(blob([(23, 39), (32, 29 - stout), (48, 30), (57, 40), (50, 50 + stout), (34, 52 + stout)]), R, tex=T)
    c.mark(blob([(19, 42), (28, 42), (38, 50), (42, 60), (20, 58)]), belly, within=b)
    for x, y in ((36, 29), (43, 29), (50, 32), (58, 34), (66, 33), (73, 28)):
        c.mark(blob([(x - 2, y - 4), (x + 3, y - 3), (x + 1, y + 9, 1)]), stripe)
    dleg(c, 48, 45, 71, 8 + stout * .5, R, sickle=True, step=-p.hit * 6, tex=T)
    # feathered arms with big claws
    for k, (ax, a) in enumerate(((30, -.25), (27, 0))):
        hx, hy = ax - 15 - p.hit * (8 - k * 4), 50 - p.hit * (4 + k * 10) - p.wind * 10 + w * (k * 2 - 1) * .6
        c.part(limb([(ax, 42, 4), (ax - 5, 51 - p.hit * 5, 2.8), (hx + 3, hy, 2)]), R, amb=a)
        for q in (0, 5, 10):
            t = q / 10
            fx, fy = ax - 1 + (hx + 3 - ax) * t, 44 + (hy - 44) * t + 3
            c.part(blob([(fx - 2, fy - 2), (fx + 3, fy), (fx + 6, fy + 9, 1), (fx - 1, fy + 5)]), stripe, amb=a)
        c.stamp(hx - 4, hy - 2, ["ww..", ".WwW", "wwW.", "..w."])
    # neck & head
    c.part(limb([(32, 38, 8 + stout), (25, 27, 6), (24, 18, 5.6)]), R, tex=T)
    c.mark(blob([(16, 24), (22, 24), (30, 44), (20, 44)]), belly, within=None if False else (c.ramp == RID[R]) & (c.lev > 0) & (c.X < c.pt(29, 0)[0]) & (c.Y > c.pt(0, 25)[1]) & (c.Y < c.pt(0, 44)[1]))
    with c.at(rot=-p.mouth * 22 - 5, cx=27, cy=20):
        c.part(blob([(28, 19), (14, 22), (2, 21), (3, 25), (14, 28), (27, 28)]), belly, amb=-.1)
        c.part(blob([(26, 20), (5, 21.5), (6, 23.5), (25, 24)]), "pink", hi=2, line=None, shadow=0)
        teeth(c, [(5, 21), (18, 21)], 4, 2, up=True)
    c.part(blob([(-1, 16), (3, 11), (14, 9), (21, 4), (31, 6), (35, 15), (30, 23), (18, 22), (2, 21)]), R, tex=T)
    teeth(c, [(2, 21), (22, 22)], 4, 3 if kind == "a" else 2, big=() if kind == "a" else (1,))
    c.px(1, 14, R, 0); c.px(2, 14, R, 0)
    c.mark(blob([(20, 3), (34, 5), (36, 16), (28, 12)]), stripe)
    # swept crest feathers
    for k, (x, y, l, a) in enumerate(((24, 5, 11, -50), (28, 6, 14, -32), (32, 9, 14, -14), (34, 14, 11, 4))):
        t = math.radians(a + w * 3 - p.hit * 8)
        ux, uy = math.cos(t), math.sin(t)
        c.part(blob([(x, y, 1), (x + ux * l * .5 - uy * 2.4, y + uy * l * .5 + ux * 2.4), (x + ux * l, y + uy * l, 1), (x + ux * l * .5 + uy * 2.4, y + uy * l * .5 - ux * 2.4)]), acc, con=1.2)


@creature("twin_raptor_a", 84, 72, group=G, lunge=9)
def twin_a(c, p):
    """Snick: lean, eye-patched, blue."""
    _raptor(c, p, "blue", "bone", "violet", "ember", 0, "a")
    c.line([(12, 9), (22, 13), (33, 17)], "stone", 0, w=2)
    c.part(blob([(17, 9), (25, 9), (25, 16), (19, 17)]), "stone", hi=2)
    c.px(19, 11, "stone", 4)
    c.line([(5, 14), (12, 16)], "pink", 4)
    c.part(limb([(20, 31, 2.6), (28, 34, 3), (37, 29, 2.6)]), "red")
    c.part(blob([(35, 29), (46, 24 + p.s), (44, 29 + p.s, 1), (47, 32 + p.s, 1), (36, 33)]), "red")


@creature("twin_raptor_b", 84, 72, group=G, lunge=9)
def twin_b(c, p):
    """Snack: stout, drooling, red with a bone club necklace."""
    _raptor(c, p, "pink", "gold", "red", "teal", 3, "b")
    eye(c, 17, 9, "G", 7, "calm", p.blink)
    if not p.blink:
        c.line([(16, 8), (24, 10)], "red", 1, w=2)
    c.part(limb([(19, 31, 1.4), (28, 35, 1.6), (38, 30, 1.4)]), "fur")
    for x, y in ((21, 33), (26, 36), (31, 36)):
        c.tooth(x, y, 5, 3)
    drops(c, [(8, 24), (14, 25)], "blue", p)


@creature("amber_golem", 96, 88, group=G, lunge=7)
def amber_golem(c, p):
    A = "ember"
    T = rock(11, .55, .22, 3)
    w = p.s
    # far arm & legs
    c.part(blob([(62, 26), (78, 28), (84, 42 + w), (78, 50 + w), (68, 40)]), A, tex=rock(9, .5, .2, 8), amb=-.12)
    c.part(poly([(74, 46 + w), (86, 44 + w), (92, 56 + w), (88, 68 + w), (74, 68 + w), (70, 56 + w)]), "stone", tex=rock(9, .5, .2, 9))
    for x, a in ((56, -.15), (32, 0)):
        c.part(poly([(x - 6, 60), (x + 10, 60), (x + 11, 76), (x - 6, 76)]), A, tex=T, amb=a)
        c.part(poly([(x - 11, 87), (x - 9, 74), (x + 11, 73), (x + 15, 87)]), "stone", tex=rock(8, .5, .2, x), amb=a)
    # torso
    t = c.part(poly([(22, 22), (38, 14), (62, 16), (74, 28), (68, 50), (60, 64), (34, 64), (24, 46)]), A, tex=T)
    # clear core with trapped mosquito
    core = c.part(ell(46, 41, 14.5, 15.5), "gold", con=.8, amb=.12)
    c.mark(ell(46, 41, 14.5, 15.5) - ell(46, 41, 12.5, 13.5), "ember")
    fl = p.s * .6
    c.part(blob([(46, 38, 1), (54, 28 + fl), (57, 31 + fl), (50, 41)]), "bone", line="full", hi=4)
    c.part(blob([(44, 38, 1), (47, 27 - fl), (51, 28 - fl), (47, 40)]), "bone", line="full")
    c.part(limb([(44, 40, 2.6), (50, 45, 2.2), (54, 51, 1.2)]), "stone", hi=3)
    c.part(ell(41, 37, 2.8), "stone", hi=3)
    c.line([(39, 38), (35, 44), (34, 47)], "stone", 0)
    for q in ([(43, 42), (39, 46), (40, 51)], [(46, 44), (43, 49), (45, 53)], [(48, 44), (54, 43), (56, 47)]):
        c.line(q, "stone", 0)
    c.stamp(39, 36, ["rr", "rR"])
    c.stamp(37, 30, ["..YYY", ".YY..", "YY...", "Y...."])
    # stone shoulders with moss
    c.part(poly([(56, 18), (70, 12), (82, 22), (80, 34), (66, 34)]), "stone", tex=rock(9, .5, .2, 5))
    c.part(blob([(58, 18), (70, 10), (82, 21), (76, 22), (70, 19), (66, 24)]), "fern", tex=grain(.2, 2.4), tuft=2, tdir=(0, 1))
    # head
    with c.at(dy=p.b * .8):
        c.part(poly([(30, 18), (31, 6), (39, 1), (51, 3), (55, 14), (50, 24), (34, 25)]), A, tex=rock(8, .45, .2, 12))
        c.part(poly([(28, 10), (40, 7), (54, 10), (54, 13), (28, 14)]), "stone", hi=3)
        c.part(rect(30, 14, 18, 4), "stone", lo=0, hi=0, line=None, shadow=0)
        if not p.blink:
            c.stamp(31, 14, ["ee......ee", "eOe....eOe", ".e......e."])
        c.part(poly([(32, 20), (48, 20), (47, 21.5 + p.mouth * 3), (33, 21.5 + p.mouth * 3)]), "stone", lo=0, hi=0, line=None, shadow=0)
    # near arm: huge fist
    ax, ay = -p.hit * 8 + p.wind * 6, -p.wind * 14 + p.hit * 6 - w * .7
    c.part(poly([(14, 24), (28, 18), (32, 32), (24, 40), (13, 36)]), "stone", tex=rock(9, .5, .2, 2))
    c.part(limb([(20, 34, 7), (14 + ax * .5, 46 + ay * .5, 6), (13 + ax, 54 + ay, 7)]), A, tex=rock(9, .5, .2, 6))
    with c.at(dx=ax, dy=ay):
        c.part(poly([(2, 56), (10, 50), (24, 52), (28, 64), (22, 74), (6, 74), (0, 66)]), A, tex=rock(9, .55, .22, 14), amb=.06)
        for x in (6, 12, 18):
            c.line([(x, 66), (x, 73)], A, 1)


@creature("matriarch_moss", 112, 84, group=G, lunge=10, lean=.04)
def matriarch(c, p):
    R = "teal"
    T = pebbles(.16, 5)
    w = p.s
    c.part(limb([(92, 46, 8), (103, 52, 4.4), (110, 60 + w, 1.8)]), R, tex=T)
    for x in (84, 46):
        c.part(limb([(x, 56, 9), (x, 78, 7)], smooth=False), R, amb=-.35)
    c.part(blob([(34, 46), (44, 24), (64, 15), (86, 22), (100, 42), (94, 62), (70, 70), (44, 68)]), R, tex=T)
    c.mark(blob([(38, 62), (70, 64), (98, 56), (90, 76), (44, 76)]), "bone")
    # garden on her back
    c.part(blob([(40, 32), (50, 16), (66, 9), (86, 16), (99, 34), (94, 42), (88, 34), (82, 44), (76, 34), (68, 40), (60, 30), (52, 40), (46, 30)]), "fern", tex=grain(.22, 3, 4), tuft=3, tdir=(0, 1))
    for x, y, r in ((62, 12, 4), (74, 10, 3), (86, 18, 3.4)):
        c.part(limb([(x, y, 1), (x + 1, y - 5, 1)], smooth=False), "bone")
        c.part(blob([(x - r, y - 4), (x + 1, y - 4 - r), (x + r + 1, y - 4), (x + 1, y - 2.6)]), "gold" if x != 74 else "pink")
    for a in (-160, -130, -100, -70, -40):
        t = math.radians(a + w * 2)
        c.line([(80, 13), (80 + math.cos(t) * 7, 13 + math.sin(t) * 10), (80 + math.cos(t) * 13, 13 + math.sin(t) * 8)], "fern", 4, smooth=True)
    for x in (90, 54):
        q = -p.hit * 5 if x == 54 else 0
        c.part(limb([(x, 56, 11), (x - 1 + q, 78 + q * .4, 7.6)], smooth=False), R, tex=T)
        for k in range(3):
            c.part(ell(x - 7 + k * 5 + q, 81.5 + q * .4, 2.2, 2), "bone", line=None)
    # head: frill, brow horns
    with c.at(dy=p.b * .7 + p.wind * 4 - p.hit * 1, rot=p.wind * -7 + p.hit * 6, cx=46, cy=48):
        fr = c.part(blob([(36, 56, 1), (32, 40), (30, 22), (37, 9, 1), (43, 12), (50, 5, 1), (54, 13), (63, 12, 1), (62, 22), (69, 27, 1), (64, 35), (68, 44, 1), (60, 49), (58, 60, 1), (50, 58)]), R, tex=T, amb=.04)
        c.mark(blob([(38, 50), (36, 24), (44, 15), (56, 20), (60, 32), (56, 48)]), "gold", within=fr)
        for x, y, r in ((43, 22, 3.2), (53, 26, 3.4), (56, 38, 3), (47, 33, 2.4)):
            c.mark(ell(x, y, r, r), "red", within=fr)
            c.mark(ell(x, y, r * .45, r * .45), "gold", within=fr)
        c.part(blob([(32, 14), (37, 8), (50, 5), (62, 11), (60, 17), (54, 13), (49, 19), (44, 13), (38, 18)]), "fern", tex=grain(.2, 2.4), tuft=2, tdir=(0, 1))
        with c.at(rot=-p.mouth * 14, cx=34, cy=58):
            c.part(blob([(38, 56), (18, 60), (12, 63, 1), (20, 67), (36, 66)]), R, amb=-.2)
        c.part(blob([(8, 62, 1), (8, 52), (14, 44), (26, 36), (40, 36), (48, 46), (46, 58), (34, 62), (18, 60)]), R, tex=T, amb=.06)
        c.part(blob([(7, 64, 1), (7, 52), (13, 47), (18, 53), (16, 60)]), "stone", amb=.15)
        c.stamp(15, 51, ["kk", "k."])
        c.line([(18, 60), (28, 61), (38, 58)], R, 0)
        # horns
        c.part(blob([(12, 46), (15, 34, 1), (20, 45)]), "bone", con=1.2)
        c.part(blob([(28, 40), (18, 28), (4, 22, 1), (12, 34), (22, 45)]), "bone", con=1.2, amb=-.1)
        c.part(blob([(37, 40), (28, 24), (13, 13, 1), (18, 28), (29, 44)]), "bone", con=1.2)
        for q in (.25, .45):
            c.line([(34 - q * 18, 34 - q * 14), (28 - q * 18, 40 - q * 14)], "bone", 2)
        eye(c, 28, 44, "y", 6, "angry", p.blink)
        c.line([(26, 43), (34, 45)], R, 0)
        c.line([(30, 52), (36, 54)], R, 1)


@creature("old_crocodile", 176, 100, group=G, lunge=12, lean=.03, breathe=.03)
def old_crocodile(c, p):
    """Grandfather Mud: colossal sarcosuchus, barnacled and mossy."""
    R = "moss"
    T = pebbles(.2, 5)
    w = p.s
    c.part(limb([(126, 68, 18), (148, 72, 12), (164, 66 + w, 7), (175, 48 + w * 2, 2)]), R, tex=T)
    for x in (122, 66):
        c.part(limb([(x, 74, 10), (x + 6, 86, 7), (x - 2, 95, 5)]), R, amb=-.35)
    b = c.part(blob([(44, 62), (62, 40), (90, 32), (120, 40), (140, 58), (136, 82), (110, 92), (70, 92), (48, 84)]), R, tex=T)
    c.mark(blob([(44, 80), (80, 82), (138, 74), (130, 98), (50, 98)]), "bone", within=b)
    for y in (84, 88):
        c.line([(60, y), (90, y + 2), (124, y - 2)], "bone", 1, over=True)
    # osteoderm ridges
    for k in range(13):
        t = k / 12
        x = 56 + 112 * t
        y = 44 - 13 * math.sin(min(1, t * 1.5) * math.pi * .95) + max(0, t - .55) * 62 + (w if t > .8 else 0)
        l = 11 * math.sin(math.pi * (.15 + .75 * t)) + 3
        spikes(c, [(x, y + 4, l, -70)], "stone", w=9, tex=grain(.15))
    for k in range(8):
        x = 66 + k * 9
        c.part(blob([(x - 4, 52 + (k - 4) ** 2 * .4, 1), (x, 47 + (k - 4) ** 2 * .4), (x + 4, 53 + (k - 4) ** 2 * .4)]), "stone", amb=-.1)
    # moss, reeds & a passenger frog
    c.part(blob([(78, 34), (92, 27), (110, 33), (118, 44), (108, 42), (100, 50), (92, 41), (84, 45)]), "fern", tex=grain(.2, 3), tuft=3, tdir=(0, 1))
    # a patient egret rides along
    c.line([(98, 24), (98, 30)], "stone", 1); c.line([(102, 24), (102, 30)], "stone", 1)
    c.part(blob([(93, 18), (97, 13), (105, 15), (113, 21, 1), (104, 24), (96, 23)]), "bone", con=1.1)
    c.line([(103, 19), (110, 21)], "bone", 2)
    c.part(limb([(96, 17, 2.4), (92, 12, 1.7), (96, 6, 1.7), (94, 2 + w * .5, 2.2)]), "bone", con=1.1)
    c.line([(91, 2 + w * .5), (85, 4 + w * .5)], "ember", 4); c.line([(91, 3 + w * .5), (87, 4 + w * .5)], "ember", 2)
    c.px(93, 1 + w * .5, "stone", 0); c.line([(97, 1 + w * .5), (101, 3 + w)], "bone", 4)
    for x in (112, 84):
        q = -p.hit * 6 if x == 84 else 0
        c.part(limb([(x + 4, 70, 12), (x + 10 + q, 84, 8), (x - 2 + q, 93, 6)]), R, tex=T)
        for k in range(4):
            c.stamp(x - 10 + k * 4 + q, 95, [".W", "Ww", "w."])
    # head
    with c.at(dy=p.b * .8 - p.wind * 2, rot=p.wind * 8, cx=64, cy=64):
        with c.at(rot=-p.mouth * 15 - 4, cx=60, cy=74):
            c.part(blob([(66, 70), (40, 74), (14, 76), (2, 76), (1, 81), (8, 85), (34, 85), (58, 90), (70, 84)]), R, amb=-.12, tex=T)
            c.mark(blob([(0, 80), (30, 81), (62, 85), (60, 94), (0, 90)]), "bone")
            c.part(blob([(62, 72), (6, 76), (8, 79), (58, 80)]), "pink", hi=3, line=None, shadow=0)
            teeth(c, [(5, 75), (50, 73)], 6, 4, up=True, big=(0, 3, 6))
        with c.at(rot=p.mouth * 12, cx=62, cy=66):
            c.part(blob([(-2, 68), (0, 60), (8, 57), (16, 61), (36, 58), (46, 48), (58, 44), (70, 50), (74, 64), (64, 76), (44, 75), (20, 74), (2, 74)]), R, tex=T)
            c.part(blob([(-2, 64), (3, 56), (12, 57), (13, 64), (4, 68)]), R, amb=.12, line=None)
            c.stamp(3, 58, ["kkk", ".kk"])
            for x, y in ((20, 62), (27, 61), (34, 60), (24, 67), (32, 66), (40, 63)):
                c.part(ell(x, y, 2.4, 1.6), R, amb=.12, line="sel")
            teeth(c, [(3, 74), (56, 76)], 6, 4, big=(0, 2, 5))
            c.line([(4, 73), (22, 73), (44, 75), (60, 73), (68, 66)], R, 0)
            # brow
            c.part(blob([(44, 50), (50, 43), (62, 42), (66, 50), (54, 53)]), "stone", amb=.05, tex=grain(.15))
            if p.blink:
                eye(c, 48, 52, size=7, blink=True)
            else:
                c.stamp(46, 51, ["kkkkkkk...", ".eeekkkkkk", ".eekkeekk.", ".eekkeek..", "..eeek....", "...kk....."])
            # white whisker moss = beard
            c.part(blob([(56, 74), (68, 70), (76, 78), (72, 92, 1), (68, 84), (65, 95, 1), (62, 84), (58, 90, 1)]), "bone", amb=-.05, tex=bark(.2, 3))
            c.line([(60, 58), (68, 62)], "pink", 3); c.line([(61, 61), (67, 65)], "pink", 3)


@creature("terror_bird", 128, 124, group=G, lunge=10, lean=.07)
def terror_bird(c, p):
    """Duchess Phorus: enormous axe-beak, ruff, pearls and a preposterous hat."""
    R = "violet"
    F = feathers(.22, 8, 6)
    w = p.s
    # tail plumes
    for k, a in enumerate((-58, -40, -22, -4)):
        t = math.radians(a + w * 2)
        ux, uy = math.cos(t), math.sin(t)
        L = 34 - abs(k - 1) * 3
        c.part(blob([(92, 62, 1), (92 + ux * L * .6 - uy * 6, 62 + uy * L * .6 + ux * 6), (92 + ux * L, 62 + uy * L, 1), (92 + ux * L * .6 + uy * 6, 62 + uy * L * .6 - ux * 6)]), "pink" if k % 2 else R, con=1.15)
        c.line([(92, 62), (92 + ux * L * .8, 62 + uy * L * .8)], "violet", 1)
    # legs
    for x, a, q in ((66, -.3, 4), (80, 0, -7)):
        st = p.hit * q
        c.part(limb([(x, 80, 9), (x - 4 + st * .4, 94, 5), (x + 5 + st, 104, 2.8), (x + st, 118, 2.8)]), "gold", amb=a, tex=scales(.15))
        c.part(limb([(x + st, 119, 3), (x - 12 + st, 121, 2)], smooth=False), "gold", amb=a)
        c.part(limb([(x + st, 119, 2.4), (x + 8 + st, 121.5, 1.6)], smooth=False), "gold", amb=a)
        c.part(blob([(x - 11 + st, 118), (x - 17 + st, 119), (x - 19 + st, 123, 1), (x - 11 + st, 122)]), "stone", line=None)
        c.part(blob([(x - 4 + st, 118), (x - 8 + st, 116), (x - 11 + st, 121, 1), (x - 5 + st, 121)]), "stone", line=None)
    b = c.part(blob([(46, 60), (56, 44), (78, 42), (98, 54), (102, 70), (90, 84), (68, 88), (50, 78)]), R, tex=F, tuft=3, tdir=(2, 2))
    c.mark(blob([(42, 62), (54, 62), (64, 78), (60, 94), (42, 86)]), "bone", within=b)
    # thigh fluff
    c.part(blob([(68, 72), (82, 68), (92, 78), (84, 92), (72, 92)]), R, tex=F, tuft=3, tdir=(0, 2), amb=.03)
    # wing
    wy = -p.wind * 10 - p.b
    for k, (x, y, l, a) in enumerate(((94, 60, 20, 28), (90, 66, 20, 38), (84, 70, 19, 50), (78, 72, 16, 64))):
        t = math.radians(a - p.wind * 40 + p.hit * 10)
        ux, uy = math.cos(t), math.sin(t)
        c.part(blob([(x, y, 1), (x + ux * l * .5 - uy * 4, y + uy * l * .5 + ux * 4), (x + ux * l, y + uy * l, 1), (x + ux * l * .5 + uy * 4, y + uy * l * .5 - ux * 4)]), "pink", con=1.1)
    c.part(blob([(62, 54), (80, 50), (98, 60), (96, 72), (80, 74), (66, 68)]), R, tex=F, amb=.08)
    # neck
    c.part(limb([(60, 60, 15), (48, 44, 10), (48, 28, 10)]), R, tex=F)
    # lace ruff & pearls
    for k in range(9):
        t = math.radians(200 - k * 27 + 0)
        c.part(ell(50 + math.cos(t) * 13, 49 - math.sin(t) * 5.5, 4.6, 3.6), "bone", con=1.1)
    for k in range(6):
        x = 40 + k * 5
        c.part(ell(x, 58 + math.sin(k / 5 * math.pi) * 6, 2, 2), "pink", lo=3, amb=.25)
    c.part(ell(52, 67, 3.2, 3.8), "teal", con=1.3)
    # head
    with c.at(dy=p.b * .8, rot=-p.hit * 10 + p.wind * 12, cx=48, cy=30):
        with c.at(rot=-p.mouth * 18 - 3, cx=44, cy=34):
            c.part(blob([(46, 32), (28, 35), (14, 38, 1), (22, 43), (40, 44), (48, 40)]), "gold", amb=-.15)
            c.part(blob([(44, 34), (20, 37), (24, 40), (42, 40)]), "pink", hi=2, line=None, shadow=0)
        c.part(blob([(36, 20), (46, 14), (58, 18), (61, 30), (54, 40), (42, 40), (35, 34)]), R, tex=feathers(.15, 6, 5))
        # axe beak
        c.part(blob([(46, 18), (30, 11), (14, 15), (5, 27), (4, 45, 1), (12, 36), (28, 35), (44, 36)]), "gold", con=1.1, tex=bark(.08, 6, 2))
        c.mark(blob([(3, 28), (10, 26), (12, 36), (3, 48)]), "ember")
        c.line([(13, 36), (28, 34), (42, 35)], "gold", 0)
        c.line([(26, 19), (32, 20)], "gold", 0, w=2)
        c.line([(14, 20), (24, 15), (32, 14)], "gold", 5)
        # rouge & haughty lidded eye
        c.part(ell(47, 34, 3.4, 2.4), "pink", line=None, shadow=0, amb=.1)
        if p.blink:
            c.stamp(40, 25, ["kkkkkkkk", "kkkkkkk.", ".k.k.k.."])
        else:
            c.stamp(39, 21, ["....vv.....", ".vVVVvvvk..", "VVVVVvvvkkk", "kkkkkkkkkk.", ".wwrkkrwk..", ".wwrkkrwk..", "..wrrrwk...", "...kkkk...."])
        # hat
        hx = 0
        c.part(blob([(56, 10), (66, -2 + w), (80, -2 + w * 1.6), (84, 8 + w, 1), (76, 9 + w), (80, 16 + w, 1), (66, 14)]), "teal", con=1.15, tex=feathers(.15, 5, 4))
        c.part(blob([(34, 18), (44, 11), (60, 13), (68, 21), (60, 21), (46, 18)]), "red")
        c.part(blob([(43, 14), (43, 3), (52, 0), (62, 4), (61, 16)]), "red", con=1.15)
        c.part(limb([(43, 12.5, 1.6), (52, 12, 1.6), (61, 15, 1.6)]), "gold")
        c.part(ell(56, 12, 3, 3), "bone", amb=.1); c.px(55, 11, "pink", 3); c.px(56, 12, "pink", 3)


@creature("bramble_king", 152, 128, group=G, lunge=9, lean=.05)
def bramble_king(c, p):
    """A living thicket wearing the skull of something bigger than it."""
    w = p.s
    rng = lambda k: float(_hash(k, 7, 3))
    # root feet
    for k in range(9):
        x = 28 + k * 13
        c.part(limb([(76 + (x - 76) * .6, 100, 6), (x, 114, 4), (x + (x - 76) * .18, 126, 1.6)]), "fur", amb=-.2 + (k % 2) * .12, tex=bark(.25, 4, k))
    # back mass
    c.part(blob([(28, 78), (32, 50), (52, 34), (78, 28), (106, 36), (126, 56), (130, 86), (116, 110), (76, 116), (40, 108)]), "moss", amb=-.32, lo=0, tex=grain(.2, 4, 3))
    # thorn canes radiating
    for k, (a, l) in enumerate(((-165, 30), (-145, 34), (-122, 36), (-100, 38), (-80, 40), (-58, 38), (-38, 36), (-18, 32), (2, 26))):
        t = math.radians(a + w * (1.6 if k % 2 else -1.6))
        ux, uy = math.cos(t), math.sin(t)
        x0, y0 = 78 + ux * 34, 74 + uy * 32
        x1, y1 = x0 + ux * l * .7, y0 + uy * l * .7
        ex, ey = x1 + ux * l * .2 - uy * 6, y1 + uy * l * .2 + 5
        c.part(limb([(x0, y0, 3.6), (x1, y1, 2.4), (ex, ey, 1)]), "fur", tex=bark(.2, 3, k))
        for q in (.3, .6, .9):
            sx, sy = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
            s = 1 if q == .6 else -1
            spikes(c, [(sx, sy, 6, math.degrees(math.atan2(ux * s, -uy * s)))], "clay", w=3, con=1.2)
    # woven canes over the mass
    W_ = [[(30, 84), (48, 52), (84, 40), (124, 58)], [(32, 96), (64, 112), (104, 108), (128, 84)], [(40, 60), (44, 88), (76, 106), (116, 98)], [(56, 38), (96, 46), (124, 74), (118, 100)],
          [(34, 74), (60, 62), (100, 66), (126, 92)], [(48, 106), (88, 92), (116, 72), (112, 44)], [(66, 34), (72, 60), (104, 84), (122, 88)]]
    for k, q in enumerate(W_):
        q = [(x + (w * .7 if k % 2 else -w * .7), y) for x, y in q]
        c.part(limb([(x, y, 4 - (k % 3) * .5) for x, y in q], n=10), ["moss", "fur", "fern"][k % 3], tex=bark(.22, 4, k), amb=-.05)
        for j in range(3):
            a, b = q[j], q[j + 1]
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            spikes(c, [(mx, my - 2, 8, -90 + (j - 1) * 35)], "clay", w=4, con=1.2)
    # leaves & roses
    for k in range(16):
        x, y = 40 + rng(k) * 84, 38 + rng(k + 40) * 66
        if 34 < x < 84 and 52 < y < 104:
            continue
        s = 1 if k % 2 else -1
        c.part(blob([(x, y, 1), (x + 5 * s, y - 4), (x + 11 * s, y - 1, 1), (x + 5 * s, y + 3)]), "fern", con=1.2)
    for x, y, r in ((104, 52, 6), (116, 78, 5), (92, 98, 5), (100, 34, 4.4)):
        c.part(ell(x, y, r, r * .9), "red", con=1.2)
        c.part(ell(x - .5, y - .5, r * .55, r * .5), "pink", con=1.1)
        c.px(x - 1, y - 1, "red", 1); c.px(x, y, "red", 1); c.px(x + 1, y - 1, "red", 1)
    # reaching vine arms
    for k, (sx, sy, mx, my, ex, ey, a) in enumerate(((104, 84, 126, 92, 136, 72, -.1), (46, 86, 24, 96, 12, 76, .03))):
        near = k == 1
        ex2 = ex - (p.hit * 14 if near else 0) + w
        ey2 = ey - p.wind * 14 + (p.hit * 8 if near else 0) - w
        c.part(limb([(sx, sy, 7), (mx, my, 5.4), (ex2, ey2, 4)]), "fur", tex=bark(.25, 4, k), amb=a)
        for q in range(4):
            t = math.radians(-160 + q * 34 + (0 if near else 40))
            c.part(limb([(ex2, ey2, 2.6), (ex2 + math.cos(t) * 8, ey2 + math.sin(t) * 9, 2), (ex2 + math.cos(t) * 11 - 3, ey2 + math.sin(t) * 13 + 3, .9)]), "fur", amb=a)
        spikes(c, [(mx, my - 4, 7, -120), (mx - 4, my + 4, 7, 110), ((sx + mx) / 2, (sy + my) / 2 - 5, 7, -90)], "clay", w=4, con=1.2)
    # ---- the skull
    with c.at(dy=p.b * 1.2 + p.hit * 2, rot=-p.hit * 6 + p.wind * 6 + w * .6, cx=66, cy=74):
        with c.at(rot=-p.mouth * 14 - 3, cx=74, cy=92):
            c.part(blob([(78, 86), (60, 95), (36, 98), (26, 96), (27, 103), (42, 109), (64, 108), (80, 98)]), "bone", amb=-.18, tex=grain(.1, 4))
            teeth(c, [(30, 96), (60, 93)], 5, 4, up=True)
        c.part(blob([(32, 88), (62, 92), (74, 86), (66, 98), (34, 97)]), "night", lo=0, hi=1, line=None, shadow=0)
        c.part(blob([(20, 80), (24, 70), (38, 64), (48, 48), (66, 42), (82, 50), (86, 68), (80, 86), (66, 92), (44, 91), (24, 91)]), "bone", tex=grain(.1, 5, 2), con=1.05)
        # antorbital hole, nostril, eye socket
        c.part(blob([(42, 72), (52, 66), (55, 76), (47, 80)]), "night", lo=0, hi=1)
        c.part(blob([(25, 76), (31, 72), (32, 78), (27, 81)]), "night", lo=0, hi=1)
        c.part(blob([(57, 58), (66, 53), (76, 58), (75, 69), (65, 73), (58, 68)]), "night", lo=0, hi=1)
        if p.blink:
            c.stamp(63, 64, ["ooooo"])
        else:
            glow_dot(c, 66 - p.hit * 2, 63, "ember", 2.6)
        c.part(blob([(53, 58), (62, 49), (78, 53), (76, 57), (64, 56)]), "bone", amb=.12)
        teeth(c, [(26, 91), (62, 92)], 5, 5, big=(1, 4))
        c.line([(70, 46), (74, 52), (72, 56), (77, 60)], "bone", 1)
        c.line([(36, 68), (39, 73), (37, 77)], "bone", 1)
        # vines through skull
        c.part(limb([(84, 60, 2.4), (78, 76, 2.2), (68, 82, 2), (58, 84, 1.4)]), "fern", tex=bark(.2, 3))
        c.part(blob([(58, 84, 1), (54, 79), (49, 83, 1), (54, 87)]), "fern")
        # crown of thorns & antler twigs
        for x, y, l, a in ((46, 51, 15, -118), (54, 46, 18, -104), (62, 43, 21, -92), (70, 44, 19, -78), (78, 49, 16, -62)):
            spikes(c, [(x, y + 3, l, a)], "gold", w=7, con=1.2)
        c.part(limb([(43, 55, 2.6), (55, 46, 3), (68, 43.5, 3), (82, 53, 2.6)]), "gold", tex=bark(.2, 3, 2))
        c.part(ell(62, 45, 2.4, 2.8), "red", amb=.15)
    for k, (x, y) in enumerate(((14, 40), (138, 34), (24, 28), (128, 20))):
        o = (p.i + k) % 4
        c.stamp(x + o, y + o * 2, ["Gg", ".g"] if k % 2 else ["P", "Q"])
