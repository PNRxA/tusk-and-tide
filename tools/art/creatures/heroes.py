from .base import *
from .base import _hash, _sh

DINO = "clay"


@creature("dino", 64, 64, flip=True, cast=True, lunge=7)
def dino(c, p):
    """Rexa: scrappy young T. rex. Enormous head, tiny arms, teal scarf, scar."""
    R = DINO
    tx = tuple([])
    m = p.mouth
    # tail
    ty = p.s * 1.5 - p.hit * 3
    tail = c.part(limb([(40, 42, 9), (50, 42, 6), (57, 37 + ty * .5, 3.6), (61, 29 + ty, 1.4)]), R, tex=scales(0.12))
    for x, y in ((47, 34), (52, 34), (57, 31 + ty * .5)):
        c.mark(ell(x, y + 2, 1.4, 5, 20), None, d=-1, within=tail)
    # far leg
    leg(c, [(33, 46, 6), (29, 53, 3.6), (31, 59, 2.6)], R, foot=(31, 61, 6, 2.4), claws=3, amb=-0.3)
    # body
    body = c.part(blob([(22, 33), (30, 27), (42, 32), (48, 43), (42, 52), (30, 53), (22, 45)]), R, tex=scales(0.12))
    c.mark(blob([(18, 34), (25, 36), (29, 44), (33, 55), (18, 55)]), "bone", within=body)
    for y in (39, 43, 47):
        c.mark(limb([(22, y, .5), (30, y + 1, .5)]), None, d=-1, within=body)
    for x, y in ((37, 30), (42, 33), (46, 38)):
        c.mark(ell(x, y, 1.6, 5.5, -25), None, d=-1, within=body)
    # near leg
    leg(c, [(39, 45, 7.6), (36, 53, 4.6), (40, 58, 2.8)], R, foot=(39.5, 61, 7, 2.6), claws=3, tex=scales(0.1))
    # tiny arms
    a = p.hit * 2 + p.cast * 3
    c.part(limb([(27, 40, 2.4), (23, 43 - a, 1.8), (20, 41 - a * 1.6, 1.4)]), R, amb=.05)
    c.stamp(18, 40 - a * 1.6, ["w", "w"])
    c.stamp(20, 43 - a * 1.6, ["W"])
    # scarf tails
    w = p.s * 1.6
    c.part(blob([(36, 29), (45, 30 + w), (52, 35 - w, 1), (50, 31 - w), (53, 29 - w), (45, 26 + w), (36, 27)]), "teal", amb=-.2)
    c.part(blob([(35, 26), (44, 21 + w), (52, 22 + w), (61, 16 - w, 1), (59, 22 - w), (62, 26 - w, 1), (51, 28 + w), (43, 27 + w), (36, 31)]), "teal", con=1.1)
    c.line([(37, 28), (44, 24 + w), (52, 25 + w), (58, 22 - w)], "teal", 2, smooth=True)
    # lower jaw
    with c.at(rot=-m * 16, cx=33, cy=24):
        c.part(blob([(33, 22), (20, 25), (9, 25), (8, 28), (13, 31), (26, 32), (35, 28)]), R, amb=-.05)
        c.mark(blob([(4, 24), (20, 26), (31, 27), (33, 36), (4, 36)]), "bone")
        if m > .3:
            c.part(blob([(30, 23), (12, 24), (11, 26.5), (28, 27)]), "pink", lo=1, hi=3, line=None, shadow=0)
            teeth(c, [(11, 24), (22, 24)], 4, 2, up=True)
    # head
    with c.at(rot=m * 9, cx=33, cy=22):
        c.part(blob([(34, 6), (39, 1, 1), (39, 6), (44, 4, 1), (42, 10), (46, 11, 1), (39, 17)]), "red", con=1.2)
        hd = c.part(blob([(5, 18), (8, 13), (16, 12), (21, 6), (30, 4), (38, 10), (39, 20), (34, 27), (22, 25), (8, 25.5), (5, 23)]), R, tex=scales(0.08))
        c.mark(blob([(4, 22), (20, 23), (24, 24), (22, 28), (4, 28)]), None, d=-1, within=hd)
        for x, y in ((29, 5), (34, 7), (38, 12)):
            c.mark(ell(x, y, 1.4, 4.6, -20), None, d=-1, within=hd)
        # mouth line + teeth
        c.line([(6, 25), (14, 25), (22, 24), (28, 25), (31, 23)], R, 0)
        teeth(c, [(9, 26), (24, 25.5)], 4, 2, big=(0,) if m > .5 else ())
        c.stamp(7, 17, ["k.", "kk"])
        # brow ridge & eye
        c.part(blob([(17, 11), (24, 7), (31, 10), (30, 12), (22, 12)]), R, amb=.15, line=None)
        if p.blink:
            eye(c, 18, 13, size=7, blink=True)
        else:
            c.stamp(17, 12, ["kkkkk....", ".wwwkkkk.", ".wkwOkkkk", ".wkkOOk..", ".wkkOok..", "..wOook..", "...kkk..."])
        # scar
        c.stamp(26, 9, ["P..", "PP.", ".P.", ".PP", "..P"])
    # scarf collar
    c.part(limb([(24, 32, 3), (31, 33.5, 3.6), (38, 29, 3.4), (40, 24, 2.4)]), "teal", con=1.1)
    c.line([(25, 34), (31, 35), (37, 32)], "teal", 1)
    c.part(ell(37.5, 30, 3, 3), "teal", amb=.1)


@creature("seal", 64, 64, flip=True, cast=True, lunge=6)
def seal(c, p):
    """Marlow: round, dignified knight-seal with cape, plumed helm and trident."""
    R = "steel"
    w = p.s * 1.2
    # cape
    c.part(blob([(26, 26), (44, 26), (54, 38), (63 + w, 55, 1), (57 + w, 55), (54 + w, 60, 1), (40, 58), (26, 52)]), "red", con=1.2, tex=bark(0.13, 4))
    # tail flippers
    c.part(blob([(42, 55), (52, 55), (61, 50 - w, 1), (60, 56), (63, 61, 1), (50, 62), (40, 62)]), R, amb=-.12)
    c.line([(52, 58), (59, 54)], R, 1)
    # body
    body = c.part(blob([(20, 30), (30, 23), (40, 27), (47, 40), (50, 54), (44, 62.5), (22, 62.5), (14, 55), (15, 42)]), R)
    c.mark(blob([(12, 36), (22, 34), (29, 44), (29, 56), (24, 64), (12, 64)]), "bone", within=body)
    for x, y, r in ((40, 36, 1.8), (43, 42, 2.2), (38, 44, 1.2), (45, 49, 1.8), (40, 52, 1.6), (36, 38, 1)):
        c.mark(ell(x, y, r, r * .8), None, d=-1, within=body)
    # trident (behind near flipper)
    th = -p.hit * 80 + p.wind * 5 - p.cast * 4
    ty = -p.cast * 5 + p.b * .5
    with c.at(dx=-5 + p.hit * 6, dy=ty, rot=th, cx=9, cy=46):
        c.part(limb([(9, 25, 1.5), (9, 62, 1.5)], smooth=False), "gold", con=1.2, shadow=0)
        c.part(rect(4, 23, 10, 2), "gold", line=None, amb=.2)
        for x in (3, 7.5, 12):
            c.part(poly([(x, 24), (x + 2.2, 24), (x + 2, 14), (x + 1, 10 if x == 7.5 else 13), (x, 14)]), "gold", flat=4, line=None, shadow=0)
            c.line([(x, 14), (x, 22)], "gold", 5)
        c.part(ell(9, 27, 2, 1.6), "red")
    # head
    ctx = c.at(dy=2, sx=1, sy=.93, cx=28, cy=34)
    ctx.__enter__()
    hb = p.b * .4
    hd = c.part(blob([(13, 21), (20, 11), (32, 9), (41, 17), (41, 28), (32, 34), (19, 33), (13, 28)]), R)
    # muzzle: two plump cheeks
    c.part(ell(19, 28, 5, 4.4), "bone", amb=-.02)
    c.part(ell(13.5, 27.5, 4.4, 4.2), "bone", amb=.05)
    if p.mouth > .3:
        c.part(ell(16, 33, 2.8, 2.2 * p.mouth + .6), "pink", hi=2, line=None)
    c.stamp(12, 22, ["kkkk", "kKkk", ".kk."])
    for x, y in ((12, 28), (14, 30), (18, 28), (20, 30), (22, 27)):
        c.px(x, y, "bone", 1)
    # whiskers
    c.line([(20, 28), (27, 27), (30, 25)], "bone", 5)
    c.line([(20, 30), (27, 31), (30, 32)], "bone", 5)
    c.line([(11, 29), (7, 30)], "bone", 5)
    c.line([(11, 27), (7, 25)], "bone", 5)
    # sallet helmet: plume, smooth dome with a flared neck guard, pointed visor pushed up
    c.part(blob([(33, 5), (38, -3), (50, -4 + w), (59, 5 + w), (61, 19 + w, 1), (54, 14 + w), (55, 23 + w, 1), (45, 12)]), "red", con=1.2, tex=feathers(0.2, 5, 4))
    c.part(blob([(13, 18, 1), (17, 9), (27, 3), (38, 5), (45, 14), (46, 26), (52, 34, 1), (41, 34), (37, 25), (32, 19)]), "gold", con=1.15)
    c.line([(16, 18), (31, 18), (36, 24), (40, 32), (49, 33)], "gold", 1)
    c.line([(38, 6), (42, 12), (43, 20), (45, 28)], "gold", 5, smooth=True)
    c.part(blob([(7, 9, 1), (18, 4), (31, 5), (38, 12), (35, 17), (25, 14), (14, 13)]), "steel", con=1.2, amb=.05)
    c.line([(15, 9), (28, 9)], "steel", 0)
    for x in (17, 21, 25):
        c.px(x, 12, "steel", 0)
    c.part(ell(35, 14, 2.2, 2.2), "gold", con=1.3, amb=.1)
    # eye
    if p.blink:
        c.stamp(21, 23, ["k...k", ".kkk."])
    else:
        c.stamp(19, 19, ["........", "........", ".kkkkkkk", ".kwwknuk", ".kwwkuuk", "..knuUk.", "...kkk.."], keys={"l": ("steel", 3)})
    ctx.__exit__(None, None, None)
    # near flipper gripping trident
    fx = -5 - p.hit * 5
    c.part(limb([(33, 40, 5), (25, 46 - p.cast * 4, 4.6), (11 + fx, 45 + ty - p.hit * 2, 3)]), R, amb=.06)
    c.line([(9 + fx, 44 + ty - p.hit * 2), (11 + fx, 45 + ty - p.hit * 2)], R, 1)
    # cape clasp
    c.part(ell(32, 35.5, 2.4), "gold", amb=.2)


@creature("hyrax", 64, 64, flip=True, cast=True, lunge=8)
def hyrax(c, p):
    """Pip: chubby, indignant hyrax with tusks and a satchel."""
    R = "fur"
    T = fur(0.2, 1, 2)
    w = p.s
    # rump tuft & far foot
    c.part(limb([(26, 58, 4), (20, 61, 2.4)], smooth=False), R, amb=-.25)
    # body (pear)
    body = c.part(blob([(22, 36), (32, 30), (43, 35), (49, 47), (47, 58), (38, 62.5), (25, 62), (17, 54), (17, 44)]), R, tex=T, tuft=2, tdir=(1, 2))
    c.mark(blob([(14, 42), (22, 41), (28, 48), (27, 58), (22, 64), (14, 60)]), "bone", within=body)
    c.speckle(body, None, .62, 3, 4, d=0)
    # far arm on hip / raised
    up = p.cast * 9 + p.wind * 5 - p.hit * 2
    c.part(limb([(22, 42, 3), (15 - p.hit * 4, 45 - up, 2.6), (13 - p.hit * 7, 42 - up * 1.5, 2.2)]), R, amb=-.15)
    # near foot
    c.part(blob([(28, 57), (36, 53), (43, 57), (42, 62.5), (24, 63), (24, 60)]), R, tex=T)
    c.stamp(23, 61, ["k.k", "k.k"])
    # satchel strap & bag
    c.line([(24, 38), (31, 44), (39, 50)], "red", 2, w=2)
    c.line([(24, 37), (31, 43), (39, 49)], "red", 4)
    c.part(blob([(37, 46, 1), (50, 45, 1), (52, 55), (49, 59), (39, 59), (36, 55)]), "red", con=1.1)
    c.part(blob([(36, 45, 1), (51, 44, 1), (51, 50), (44, 53), (37, 51)]), "red", amb=.12)
    c.part(rect(43, 50, 3, 4), "gold", flat=4)
    c.stamp(41, 41 + w * .5, [".gG", "ggG", ".g."])          # a leaf poking out
    # head
    dy = p.b * .4
    with c.at(dy=dy, rot=p.mouth * 5, cx=32, cy=30):
        # far ear
        c.part(ell(17, 14, 3.4, 3.8), R, amb=-.2)
        c.part(blob([(20, 16), (21, 8, 1), (25, 10), (27, 4, 1), (31, 8), (36, 4, 1), (37, 9), (43, 7, 1), (40, 18)]), R, tex=fur(.25, 1, 3), amb=-.08)
        hd = c.part(blob([(6, 28), (11, 20), (20, 12), (31, 9), (42, 14), (47, 25), (44, 35), (33, 40), (18, 38), (10, 33)]), R, tex=T, tuft=2, tdir=(2, 1))
        # cheeks & muzzle
        ch = c.part(blob([(6, 28), (16, 26), (25, 29), (28, 35), (20, 40), (10, 37), (5, 32)]), "bone", tex=fur(0.12, 1, 1), line=None, shadow=0)
        if p.mouth > .3:
            c.part(blob([(10, 33), (18, 33), (17, 34 + p.mouth * 6), (12, 34 + p.mouth * 6)]), "pink", hi=2, line=None, shadow=0)
        c.stamp(4, 26, ["kkkkk", "kPkkk", ".kkk."])
        c.line([(7, 29), (8, 32), (12, 33), (18, 32), (21, 30)], R, 0)
        # tusks
        c.stamp(9, 33, ["wWWk", "wwWk", "wwbk", ".wbk", ".wk."] if p.mouth < .9 else ["wWWk", "wwWk", "wwWk", "wwbk", ".wbk", ".wk."])
        c.stamp(16, 33, ["wWk", "wbk", ".wk"])
        # near ear
        c.part(ell(40, 14.5, 4.6, 5), R, tex=T)
        c.part(ell(39.6, 15.4, 2.6, 2.8), "pink", hi=3, amb=-.12, line=None, shadow=0)
        # head tuft
        # pale brow patch
        c.part(blob([(18, 18), (22, 14), (29, 16), (30, 20), (24, 19)]), "bone", hi=4, line=None, shadow=0)
        # eye with scowl
        if p.blink:
            c.stamp(20, 22, ["kkkkkk", "....kk"])
        else:
            c.stamp(19, 19, ["kk......", "kkkkk...", ".wwkkkk.", ".wkkkkkk", ".kkkkFk.", ".kkkfFk.", "..kkkk.."])
            c.px(22, 22, "bone", 5)
        # whiskers
        c.line([(22, 33), (29, 32), (33, 30)], "bone", 5)
        c.line([(22, 35), (28, 36), (32, 37)], "bone", 5)
    # near arm: fist on hip, or a jab
    c.part(limb([(33, 42, 3.4), (30 - p.hit * 8 - p.cast * 4, 48 - up, 3), (25 - p.hit * 12 - p.cast * 6, 46 - up * 1.4, 2.6)]), R, tex=T, amb=.08)
    c.px(23 - p.hit * 12 - p.cast * 6, 46 - up * 1.4, R, 0)
    c.px(23 - p.hit * 12 - p.cast * 6, 48 - up * 1.4, R, 0)


@creature("ptero", 64, 66, flip=True, cast=True, lunge=9, lean=.08)
def ptero(c, p):
    """Kite: lanky, vain young pterosaur. Enormous crest, white silk scarf, brass goggles, a stolen spoon."""
    R = "plum"
    w = p.s * 1.5
    o = min(1.0, p.cast * 1.0 + p.hit * .75)        # how far the wings are flung open
    G = 66

    def hand(x, y):
        c.stamp(x - 2, y - 1, ["w..", "Ww.", "w.."])

    def open_wing(x, y, k, amb):
        """Raised wing: arm to the wrist, then the one absurdly long finger."""
        ex, ey = x + 12, y + 3 - 4 * k
        wx, wy = x + 17 + 5 * k, y - 8 - 7 * k
        tx, ty = x + 40 + 5 * k, y + 8 - 12 * k
        c.part(blob([(x - 2, y - 2, 1), (ex, ey - 2), (wx, wy, 1), (wx + 13, wy + 1), (tx, ty, 1), (tx - 11, y + 5), (x + 28, y + 13, 1), (x + 20, y + 9), (x + 14, y + 17, 1), (x + 4, y + 11)]), "pink", amb=amb, con=.9)
        c.line([(wx + 1, wy + 2), (x + 28, y + 11)], "pink", 1, over=True); c.line([(wx, wy + 3), (x + 14, y + 14)], "pink", 1, over=True)
        c.part(limb([(x, y, 3.4), (ex, ey, 2.6), (wx, wy, 2.2)], smooth=False), R, amb=amb + .05)
        c.part(limb([(wx, wy, 2.2), (wx + 14, wy + 1, 1.7), (tx, ty, .8)]), R, amb=amb + .05)
        c.stamp(wx - 2, wy - 3, ["w.w", "W.W"])
    if o > .3:
        open_wing(36, 33, o + .35, -.22)
    # little tail
    c.part(limb([(40, 47, 3.4), (47, 51, 2), (52, 50 + w * .6, 1)]), R, amb=-.1)
    # legs: all knee
    for hx, d, amb in ((38, 5, -.28), (34, 0, .0)):
        c.part(limb([(hx, 48, 3.6), (hx + 1.5 + d * .3, 55, 2.1), (hx + d * .4, G - 2.2, 1.7)]), R, amb=amb)
        c.part(limb([(hx + 1 + d * .4, G - 2, 1.8), (hx - 6 + d * .4, G - 1.6, 1.5)], smooth=False), R, amb=amb)
        c.stamp(hx - 8 + d * .4, G - 2, ["w.w", "W.W"])
    # slim body, cream front
    b = c.part(blob([(27, 34), (33, 30), (41, 35), (43, 45), (38, 52), (30, 51), (26, 43)]), R, tex=fur(.14, 1, 2, 5, 5))
    c.mark(blob([(22, 34), (29, 35), (32, 42), (31, 54), (22, 54)]), "bone", within=b)
    # satchel on the far-back hip with a spoon poking out
    c.line([(29, 35), (36, 42), (43, 47)], "fur", 1, w=2)
    # far hand resting on the scarf
    if o <= .3:
        c.part(limb([(29, 37, 2.6), (23, 42, 2), (22 - p.wind * 2, 37 - p.wind * 2, 1.7)]), R, amb=-.15)
    # neck
    nk = -p.hit * 4 + p.wind * 3
    c.part(limb([(33, 36, 4.6), (31 + nk * .4, 29, 3.6), (31 + nk * .8, 20, 3.6)]), R)
    # folded near wing: elbow back, long finger trailing like coat-tails
    if o <= .3:
        k = p.wind * 3
        c.part(blob([(33, 34, 1), (43, 36), (49 + k, 43), (57 + k, 55 + w * .5), (60 + k, 64 + w * .3, 1), (51 + k, 58 + w * .4), (45, 58, 1), (39, 50), (31, 47, 1)]), "pink", amb=-.06, con=1.0)
        c.line([(37, 44), (47 + k, 52), (56 + k, 60)], "pink", 1, over=True); c.line([(36, 46), (43, 55)], "pink", 1, over=True)
        c.part(limb([(35, 35, 3.6), (44 + k, 41, 2.8), (33, 46, 2.4)]), R, tex=fur(.12, 1, 2, 5, 5), amb=.05)
        c.part(limb([(33, 46, 2.3), (45 + k * .6, 47, 1.9), (54 + k, 54 + w * .4, 1.5), (60 + k, 64 + w * .3, .7)]), R, amb=.1)
        c.stamp(28, 45, [".w..", "wW..", ".wW.", "..w."])
    # satchel
    c.part(limb([(47, 36 + w * .2, .8), (45, 45, .8)], smooth=False), "steel", lo=4, shadow=0)
    c.part(ell(48, 32.5 + w * .2, 2.7, 3.6, 14), "steel", con=1.3, amb=.12)
    c.px(47, 31 + w * .2, "steel", 5); c.px(48, 34 + w * .2, "steel", 2)
    c.part(blob([(40, 45, 1), (51, 44, 1), (53, 52), (50, 56), (42, 56), (39, 52)]), "fur", con=1.1)
    c.part(blob([(39, 44, 1), (52, 43, 1), (52, 48), (46, 51), (40, 49)]), "fur", amb=.14)
    c.part(rect(45, 48, 3, 4), "gold", flat=4)
    if o > .3:
        open_wing(33, 37, o, .04)
    # scarf tails streaming behind
    c.part(blob([(34, 29), (42, 30 - w), (50, 27 + w), (57, 31 - w, 1), (55, 26 + w), (58, 23, 1), (49, 23 + w), (42, 25 - w), (35, 25)]), "bone", amb=-.12, con=1.1)
    # head
    with c.at(dx=nk - 1, dy=p.b * .4 - 4, rot=-p.hit * 5 + p.wind * 9 + p.cast * 8, cx=31, cy=26):
        # crest: a sail that enters rooms first
        cr = c.part(blob([(22, 12), (28, 3), (38, -3), (49, -6), (59, -10 + w * .3), (67, -18 + w * .6, 1), (71, -7 + w * .5), (68, 3 + w * .3), (59, 14), (47, 21), (34, 24)]), R, con=1.1, amb=-.06)
        c.mark(blob([(38, 18), (48, 6), (60, 0), (68, -16), (80, -8), (70, 10), (52, 26), (42, 26)]), "pink", within=cr)
        c.mark(blob([(48, 20), (60, 10), (67, -2), (69, -16), (80, -8), (72, 10), (56, 24)]), "gold", within=cr)
        for q in ([(34, 9), (47, 1), (60, -4), (66, -11)], [(38, 14), (52, 7), (63, 0), (67, -7)]):
            c.line(q, R, 1, smooth=True, over=True)
        c.line([(31, 3), (40, -2), (50, -4), (59, -8), (65, -14)], "pink", 5, smooth=True, over=True)
        # lower bill
        with c.at(rot=-p.mouth * 19, cx=27, cy=25):
            c.part(blob([(30, 22), (18, 25), (5, 28, 1), (14, 31), (25, 32), (31, 28)]), "gold", amb=-.1)
            if p.mouth > .25:
                c.part(blob([(28, 23), (12, 26.5), (26, 28)]), "pink", hi=3, line=None, shadow=0)
        # skull and long bill
        hd = c.part(blob([(19, 13), (24, 5), (33, 2), (42, 7), (44, 17), (39, 27), (29, 30), (21, 26)]), R, amb=.06)
        c.mark(blob([(16, 23), (27, 24), (36, 26), (36, 34), (20, 34)]), "bone", d=1, within=hd)
        c.part(blob([(23, 11), (16, 14), (6, 19), (-4, 27, 1), (8, 27), (18, 27), (24, 26), (25, 18)]), "gold", con=1.15, amb=.06)
        c.line([(-1, 27), (10, 27), (20, 27), (25, 25), (29, 24), (32, 21)], "gold", 0)      # an insufferable smile
        c.px(33, 20, "gold", 0)
        c.line([(12, 18), (15, 17)], "gold", 0); c.mark(ell(3, 23, 7, 3, -30), None, d=1)
        # goggles shoved up on the brow
        c.line([(31, 6), (38, 7), (44, 12)], "fur", 1, w=3); c.line([(31, 6), (38, 7), (43, 11)], "fur", 3)
        c.part(ell(20, 6.5, 3.6, 4.4), "gold", con=1.2, amb=-.1)
        c.part(ell(28, 4.5, 5.8, 5.6), "gold", con=1.3)
        c.part(ell(27.8, 4.5, 3.9, 3.7), "teal", flat=3, line=None, shadow=0)
        c.stamp(25, 2, [".CC.", "CCc.", "Cc..", "...t"])
        # eye: half-lidded, long-lashed, thoroughly pleased with itself
        if p.blink:
            c.stamp(26, 14, ["........kk", "k......k..", "kk....kkk.", ".kkkkkk..."])
        else:
            c.stamp(25, 10, ["........k.k", "..kkkkkkkk.", "kkkkkkkkkkk", "kwwkkkkkk..", ".wwkwkVkw..", ".wwkkkVkw..", ".wwkVVVkw..", "..wwkkkw...", "...kkkk...."])
        for x in (33, 35, 37):
            c.px(x, 22, "pink", 4); c.px(x - 1, 23, "pink", 4)
    # scarf collar on top
    c.part(limb([(25 + nk * .3, 32, 2.8), (30 + nk * .3, 34, 3.3), (37, 31, 3)]), "bone", con=1.15, amb=.03)
    c.line([(27, 33), (31, 35), (36, 32)], "bone", 2)
    c.part(blob([(26, 34), (30, 35), (29, 42 + w * .4), (25, 44 + w * .5, 1), (24, 39)]), "bone", con=1.1)
    c.line([(25, 41 + w * .5), (28, 40 + w * .5)], "plum", 3)
