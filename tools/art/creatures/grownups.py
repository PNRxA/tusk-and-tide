"""The heroes as they were drawn first: grown up. The game shows the gang (heroes.py, heroes_small.py) now; these stay
for the pictures that were painted with them. They live in GROWN under their old ids; pictures reach them with old(id)."""
from .base import *
from .base import _hash, _sh
from . import base


def creature(cid, *a, **k):
    return base.creature(cid, *a, reg=GROWN, **k)


DINO = "clay"


@creature("dino_alt", 64, 64, flip=True, cast=True, lunge=7, alt=True)
@creature("dino", 64, 64, flip=True, cast=True, lunge=7)
def dino(c, p):
    """Rexa: scrappy young T. rex. Enormous head, tiny arms, teal scarf, scar."""
    R, S, CR = ("fern", "violet", "gold") if p.alt else (DINO, "teal", "red")      # hide, scarf, crest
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
    c.part(blob([(36, 29), (45, 30 + w), (52, 35 - w, 1), (50, 31 - w), (53, 29 - w), (45, 26 + w), (36, 27)]), S, amb=-.2)
    c.part(blob([(35, 26), (44, 21 + w), (52, 22 + w), (61, 16 - w, 1), (59, 22 - w), (62, 26 - w, 1), (51, 28 + w), (43, 27 + w), (36, 31)]), S, con=1.1)
    c.line([(37, 28), (44, 24 + w), (52, 25 + w), (58, 22 - w)], S, 2, smooth=True)
    with c.at(rot=-p.nod, cx=34, cy=28):
        # lower jaw
        with c.at(rot=-m * 16, cx=33, cy=24):
            c.part(blob([(33, 22), (20, 25), (9, 25), (8, 28), (13, 31), (26, 32), (35, 28)]), R, amb=-.05)
            c.mark(blob([(4, 24), (20, 26), (31, 27), (33, 36), (4, 36)]), "bone")
            if m > .3:
                c.part(blob([(30, 23), (12, 24), (11, 26.5), (28, 27)]), "pink", lo=1, hi=3, line=None, shadow=0)
                teeth(c, [(11, 24), (22, 24)], 4, 2, up=True)
        # head
        with c.at(rot=m * 9, cx=33, cy=22):
            c.part(blob([(34, 6), (39, 1, 1), (39, 6), (44, 4, 1), (42, 10), (46, 11, 1), (39, 17)]), CR, con=1.2)
            hd = c.part(blob([(5, 18), (8, 13), (16, 12), (21, 6), (30, 4), (38, 10), (39, 20), (34, 27), (22, 25), (8, 25.5), (5, 23)]), R, tex=scales(0.08))
            c.mark(blob([(4, 22), (20, 23), (24, 24), (22, 28), (4, 28)]), None, d=-1, within=hd)
            for x, y in ((29, 5), (34, 7), (38, 12)):
                c.mark(ell(x, y, 1.4, 4.6, -20), None, d=-1, within=hd)
            # mouth line + teeth
            c.line([(6, 25), (14, 25), (22, 24), (28, 25), (31, 23)], R, 0)
            teeth(c, [(9, 26), (24, 25.5)], 4, 2, big=(0,) if m > .5 else ())
            c.stamp(7, 17, ["k.", "kk"])
            # brow ridge & eye
            if not p.mood:
                c.part(blob([(17, 11), (24, 7), (31, 10), (30, 12), (22, 12)]), R, amb=.15, line=None)
            if p.mood == "laugh":
                c.stamp(17, 12, ["..kkkk..", ".kkkkkk.", "kk....kk", "k......k"])
            elif p.mood:
                c.stamp(16, 10, ["...kkkkk..", ".kkkkkkkkk", "kwwOkwwkkk", "wwOkkwwkO.", "wwOkkkkkO.", ".wwOkkkO..", "..wwOOw..."])
            elif p.blink:
                eye(c, 18, 13, size=7, blink=True)
            else:
                c.stamp(17, 12, ["kkkkk....", ".wwwkkkk.", ".wkwOkkkk", ".wkkOOk..", ".wkkOok..", "..wOook..", "...kkk..."])
            # scar
            c.stamp(26, 9, ["P..", "PP.", ".P.", ".PP", "..P"])
    # scarf collar
    c.part(limb([(24, 32, 3), (31, 33.5, 3.6), (38, 29, 3.4), (40, 24, 2.4)]), S, con=1.1)
    c.line([(25, 34), (31, 35), (37, 32)], S, 1)
    c.part(ell(37.5, 30, 3, 3), S, amb=.1)
    if p.alt:
        for x, y in ((27, 32), (31, 34), (35, 32), (47, 26 + w), (53, 25 + w), (58, 21 - w)):
            c.stamp(x, y, [".w", "w."])
        # the reason she took up scarf-tying again, riding where the view is best
        hx, hy = 23 - m * 1.5, -5 + p.b * .6 - m * 2 + p.hit * 2
        c.part(blob([(hx - 6, hy + 5), (hx - 5, hy - 1), (hx + 1, hy - 3), (hx + 6, hy + 1), (hx + 6, hy + 7), (hx, hy + 10), (hx - 5, hy + 9)]), "clay", con=1.1, amb=.06)
        c.stamp(hx - 8, hy + 3, ["mm.", "mmm", "mmm"], keys={"m": ("clay", 4)})
        c.stamp(hx - 8, hy + 6, ["kkk"] if m < .4 else ["ppp", "kkk"])
        c.stamp(hx - 4, hy + 1, ["kkk"] if p.blink else ["kw", "kk", "kk"])
        c.part(blob([(hx - 6, hy, 1), (hx - 5, hy - 5), (hx, hy - 8), (hx + 6, hy - 5), (hx + 7, hy + 1, 1), (hx + 4, hy - 2, 1), (hx + 2, hy + 1, 1), (hx - 1, hy - 2, 1), (hx - 3, hy + 1, 1)]), "bone", con=1.1)
        c.px(hx + 2, hy - 5, "teal", 3); c.px(hx + 4, hy - 3, "teal", 3); c.px(hx - 2, hy - 5, "teal", 3)
        for a in (0, 5):
            c.stamp(hx - 4 + a, hy + 9, ["OO", "OO"])


@creature("seal_alt", 64, 64, flip=True, cast=True, lunge=6, alt=True)
@creature("seal", 64, 64, flip=True, cast=True, lunge=6)
def seal(c, p):
    """Marlow: round, dignified knight-seal with cape, plumed helm and trident."""
    R = "steel"
    w = p.s * 1.2
    # cape
    if not p.bare:
        c.part(blob([(26, 26), (44, 26), (54, 38), (63 + w, 55, 1), (57 + w, 55), (54 + w, 60, 1), (40, 58), (26, 52)]), "gold" if p.alt else "red", con=1.2, tex=bark(0.13, 4))
    # tail flippers
    c.part(blob([(42, 55), (52, 55), (61, 50 - w, 1), (60, 56), (63, 61, 1), (50, 62), (40, 62)]), R, amb=-.12)
    c.line([(52, 58), (59, 54)], R, 1)
    # body
    body = c.part(blob([(20, 30), (30, 23), (40, 27), (47, 40), (50, 54), (44, 62.5), (22, 62.5), (14, 55), (15, 42)]), R)
    c.mark(blob([(12, 36), (22, 34), (29, 44), (29, 56), (24, 64), (12, 64)]), "bone", within=body)
    for x, y, r in ((40, 36, 1.8), (43, 42, 2.2), (38, 44, 1.2), (45, 49, 1.8), (40, 52, 1.6), (36, 38, 1)):
        c.mark(ell(x, y, r, r * .8), None, d=-1, within=body)
    if p.alt:       # a striped jersey; his grandfather's, taken in
        jy = blob([(12, 38), (20, 35), (32, 34), (46, 36), (54, 50), (52, 56), (12, 57)])
        c.mark(jy, "bone", within=body)
        for y in (39, 44, 49, 54):
            c.mark(rect(8, y + .5, 50, 2) & jy, "blue", d=-1, within=body)
    # trident (behind near flipper)
    armed = not p.bare
    th = -p.hit * 80 + p.wind * 5 - p.cast * 4
    ty = -p.cast * 5 + p.b * .5
    if armed:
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
    if p.bare:
        pass        # a perfectly round head, and nothing on it
    elif p.alt:
        # sou'wester: a soft crown and a brim made for turning its back on the weather
        c.part(blob([(6, 15, 1), (14, 11), (28, 10), (40, 13), (50, 22), (59, 35 + w, 1), (47, 32), (39, 24), (30, 19), (17, 18)]), "gold", con=1.2, amb=-.02)
        c.part(blob([(14, 14), (17, 3), (28, -2), (39, 3), (44, 16), (36, 14), (24, 12)]), "gold", con=1.25, amb=.08)
        c.line([(28, -1), (29, 6), (27, 12)], "gold", 2, smooth=True)
        c.line([(14, 14), (24, 12), (36, 14), (44, 17)], "red", 3, smooth=True, w=2)
        c.line([(43, 27), (40, 33), (33, 35)], "fur", 2)
    else:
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
    if p.mood == "laugh" or (p.mood and p.blink):
        c.stamp(20, 20, ["..kkk..", ".kkkkk.", "kk...kk"])
    elif p.mood:
        c.stamp(19, 18, ["..kkkk..", ".kkkkkk.", "kwwkkkkk", "kwwkknnk", "kkkknuUk", ".kknuUk.", "..kkkk.."])
    elif p.blink:
        c.stamp(21, 23, ["k...k", ".kkk."])
    else:
        c.stamp(19, 19, ["........", "........", ".kkkkkkk", ".kwwknuk", ".kwwkuuk", "..knuUk.", "...kkk.."], keys={"l": ("steel", 3)})
    ctx.__exit__(None, None, None)
    # near flipper gripping trident
    fx = -5 - p.hit * 5
    arm = c.part(limb([(33, 40, 5), (25, 46 - p.cast * 4, 4.6), (11 + fx, 45 + ty - p.hit * 2, 3)]), R, amb=.06)
    if p.alt:
        c.mark(rect(23, 30, 20, 30), "gold", within=arm)
        c.line([(23, 42 - p.cast * 3), (23, 50 - p.cast * 3)], "gold", 5, over=True)
    c.line([(9 + fx, 44 + ty - p.hit * 2), (11 + fx, 45 + ty - p.hit * 2)], R, 1)
    # cape clasp
    if not p.bare:
        c.part(ell(32, 35.5, 2.4), "gold", amb=.2)


@creature("hyrax_alt", 64, 64, flip=True, cast=True, lunge=8, alt=True)
@creature("hyrax", 64, 64, flip=True, cast=True, lunge=8)
def hyrax(c, p):
    """Pip: chubby, indignant hyrax with tusks and a satchel."""
    R = "fur"
    T = fur(0.2, 1, 2)
    w = p.s
    B = "teal" if p.alt else "red"
    SL = "night" if p.alt else R
    # rump tuft & far foot
    c.part(limb([(26, 58, 4), (20, 61, 2.4)], smooth=False), R, amb=-.25)
    # body (pear)
    body = c.part(blob([(22, 36), (32, 30), (43, 35), (49, 47), (47, 58), (38, 62.5), (25, 62), (17, 54), (17, 44)]), R, tex=T, tuft=2, tdir=(1, 2))
    c.mark(blob([(14, 42), (22, 41), (28, 48), (27, 58), (22, 64), (14, 60)]), "bone", within=body)
    c.speckle(body, None, .62, 3, 4, d=0)
    if p.alt:       # a coat cut from the night, for visiting Cousin Zero
        ct = c.part(blob([(20, 38), (32, 30), (44, 35), (51, 49), (50, 57), (37, 59), (28, 57), (30, 46), (25, 42)]), "night", con=1.1, amb=.06)
        for x, y in ((45, 40), (34, 53)):
            c.stamp(x, y, [".Y.", "YwY", ".Y."])
        for x, y in ((39, 37), (32, 47), (47, 47)):
            c.px(x, y, "gold", 4)
    # far arm on hip / raised
    up = p.cast * 9 + p.wind * 5 - p.hit * 2
    c.part(limb([(22, 42, 3), (15 - p.hit * 4, 45 - up, 2.6), (13 - p.hit * 7, 42 - up * 1.5, 2.2)]), R, amb=-.15)
    # near foot
    c.part(blob([(28, 57), (36, 53), (43, 57), (42, 62.5), (24, 63), (24, 60)]), R, tex=T)
    c.stamp(23, 61, ["k.k", "k.k"])
    # satchel strap & bag
    c.line([(24, 38), (31, 44), (39, 50)], B, 2, w=2)
    c.line([(24, 37), (31, 43), (39, 49)], B, 4)
    c.part(blob([(37, 46, 1), (50, 45, 1), (52, 55), (49, 59), (39, 59), (36, 55)]), B, con=1.1)
    c.part(blob([(36, 45, 1), (51, 44, 1), (51, 50), (44, 53), (37, 51)]), B, amb=.12)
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
        if p.alt:   # stargazer's cap, tip over, with a star that has been told to behave
            c.part(blob([(14, 18), (22, 8), (33, 1), (44, -3), (54, 1 + w * .4), (59, 11 + w), (56, 15 + w, 1), (50, 9 + w * .5), (45, 10), (43, 16), (29, 12)]), "night", con=1.15, amb=.1)
            c.part(limb([(12, 19, 2.4), (22, 12.5, 2.8), (33, 11, 2.8), (45, 16, 2.4)]), "gold", con=1.15)
            for x, y in ((30, 5), (41, 2)):
                c.stamp(x, y, [".Y.", "YwY", ".Y."])
            for x, y in ((24, 9), (37, 7), (48, 1)):
                c.px(x, y, "gold", 4)
            c.stamp(54, 13 + w, ["..Y..", ".YwY.", "YwwwY", ".YwY.", ".Y.Y."])
        # pale brow patch
        c.part(blob([(18, 18), (22, 14), (29, 16), (30, 20), (24, 19)]), "bone", hi=4, line=None, shadow=0)
        # eye with scowl
        if p.mood == "laugh" or (p.mood and p.blink):
            c.stamp(19, 20, ["..kkk..", ".kkkkk.", "kk...kk"])
        elif p.mood:
            c.stamp(19, 18, ["..kkkk..", ".kkkkkkk", "kwwkkkkk", "kwwkkkFk", "kkkkkFFk", ".kkkFFk.", "..kkkk.."])
        elif p.blink:
            c.stamp(20, 22, ["kkkkkk", "....kk"])
        else:
            c.stamp(19, 19, ["kk......", "kkkkk...", ".wwkkkk.", ".wkkkkkk", ".kkkkFk.", ".kkkfFk.", "..kkkk.."])
            c.px(22, 22, "bone", 5)
        # whiskers
        c.line([(22, 33), (29, 32), (33, 30)], "bone", 5)
        c.line([(22, 35), (28, 36), (32, 37)], "bone", 5)
    # near arm: fist on hip, or a jab
    c.part(limb([(33, 42, 3.4), (30 - p.hit * 8 - p.cast * 4, 48 - up, 3), (25 - p.hit * 12 - p.cast * 6, 46 - up * 1.4, 2.6)]), SL, tex=None if p.alt else T, amb=.08)
    if p.alt:
        c.part(ell(24.5 - p.hit * 12 - p.cast * 6, 46 - up * 1.4, 2.8, 2.8), R, amb=.1)
    c.px(23 - p.hit * 12 - p.cast * 6, 46 - up * 1.4, R, 0)
    c.px(23 - p.hit * 12 - p.cast * 6, 48 - up * 1.4, R, 0)
    if p.alt:       # the scarf he knitted for somebody else first, and then a second one
        c.part(blob([(41, 40), (46, 39), (48, 50 + w), (47, 58 + w, 1), (43, 56 + w), (41, 58 + w, 1), (41, 48)]), "red", con=1.1)
        c.line([(42, 52 + w), (47, 52 + w)], "bone", 4)
        c.part(limb([(17, 38.5, 2.6), (28, 41, 3.2), (39, 40, 3), (45, 36, 2.2)]), "red", con=1.15)
        for x in (22, 29, 36, 42):
            c.line([(x, 38), (x - 1, 43)], "bone", 4, over=True)


@creature("ptero_alt", 64, 66, flip=True, cast=True, lunge=9, lean=.08, alt=True)
@creature("ptero", 64, 66, flip=True, cast=True, lunge=9, lean=.08)
def ptero(c, p):
    """Kite: lanky, vain young pterosaur. Enormous crest, white silk scarf, brass goggles, a stolen spoon."""
    # hide, wing skin, scarf, crest stripe, crest edge, goggles, lens
    R, WG, SC, C1, C2, GO, LN = ("teal", "gold", "red", "gold", "red", "steel", "ember") if p.alt else ("plum", "pink", "bone", "pink", "gold", "gold", "teal")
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
        c.part(blob([(x - 2, y - 2, 1), (ex, ey - 2), (wx, wy, 1), (wx + 13, wy + 1), (tx, ty, 1), (tx - 11, y + 5), (x + 28, y + 13, 1), (x + 20, y + 9), (x + 14, y + 17, 1), (x + 4, y + 11)]), WG, amb=amb, con=.9)
        c.line([(wx + 1, wy + 2), (x + 28, y + 11)], WG, 1, over=True); c.line([(wx, wy + 3), (x + 14, y + 14)], WG, 1, over=True)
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
        c.part(blob([(33, 34, 1), (43, 36), (49 + k, 43), (57 + k, 55 + w * .5), (60 + k, 64 + w * .3, 1), (51 + k, 58 + w * .4), (45, 58, 1), (39, 50), (31, 47, 1)]), WG, amb=-.06, con=1.0)
        c.line([(37, 44), (47 + k, 52), (56 + k, 60)], WG, 1, over=True); c.line([(36, 46), (43, 55)], WG, 1, over=True)
        c.part(limb([(35, 35, 3.6), (44 + k, 41, 2.8), (33, 46, 2.4)]), R, tex=fur(.12, 1, 2, 5, 5), amb=.05)
        c.part(limb([(33, 46, 2.3), (45 + k * .6, 47, 1.9), (54 + k, 54 + w * .4, 1.5), (60 + k, 64 + w * .3, .7)]), R, amb=.1)
        c.stamp(28, 45, [".w..", "wW..", ".wW.", "..w."])
    if p.alt:       # no satchel (it all went back to its owners): a proper chart, rolled, in a proper tube
        c.part(limb([(39, 54, 2.8), (56, 33 + w * .3, 2.8)], smooth=False), "fur", con=1.2, amb=.02)
        c.part(limb([(56, 33 + w * .3, 1.6), (59, 29 + w * .3, 1.8)], smooth=False), "bone", con=1.2, amb=.1, behind=True)
        for x, y in ((39.5, 53.5), (55.5, 33.5 + w * .3)):
            c.part(limb([(x - 2.6, y - 2.2, 1.4), (x + 2.8, y + 2, 1.4)], smooth=False), "gold", con=1.2)
    else:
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
    c.part(blob([(34, 29), (42, 30 - w), (50, 27 + w), (57, 31 - w, 1), (55, 26 + w), (58, 23, 1), (49, 23 + w), (42, 25 - w), (35, 25)]), SC, amb=-.12, con=1.1)
    # head
    with c.at(dx=nk - 1, dy=p.b * .4 - 4, rot=-p.hit * 5 + p.wind * 9 + p.cast * 8, cx=31, cy=26):
        # crest: a sail that enters rooms first
        cr = c.part(blob([(22, 12), (28, 3), (38, -3), (49, -6), (59, -10 + w * .3), (67, -18 + w * .6, 1), (71, -7 + w * .5), (68, 3 + w * .3), (59, 14), (47, 21), (34, 24)]), R, con=1.1, amb=-.06)
        c.mark(blob([(38, 18), (48, 6), (60, 0), (68, -16), (80, -8), (70, 10), (52, 26), (42, 26)]), C1, within=cr)
        c.mark(blob([(48, 20), (60, 10), (67, -2), (69, -16), (80, -8), (72, 10), (56, 24)]), C2, within=cr)
        for q in ([(34, 9), (47, 1), (60, -4), (66, -11)], [(38, 14), (52, 7), (63, 0), (67, -7)]):
            c.line(q, R, 1, smooth=True, over=True)
        c.line([(31, 3), (40, -2), (50, -4), (59, -8), (65, -14)], C1, 5, smooth=True, over=True)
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
        c.part(ell(20, 6.5, 3.6, 4.4), GO, con=1.2, amb=-.1)
        c.part(ell(28, 4.5, 5.8, 5.6), GO, con=1.3)
        c.part(ell(27.8, 4.5, 3.9, 3.7), LN, flat=3, line=None, shadow=0)
        c.stamp(25, 2, [".CC.", "CCc.", "Cc..", "...t"], keys={"C": (LN, 5), "c": (LN, 4), "t": (LN, 3)})
        # eye: half-lidded, long-lashed, thoroughly pleased with itself
        if p.mood == "laugh":
            c.stamp(25, 12, ["...kkkk..", ".kkkkkkk.", "kkk...kkk", "k.......k"])
        elif p.blink:
            c.stamp(26, 14, ["........kk", "k......k..", "kk....kkk.", ".kkkkkk..."])
        else:
            c.stamp(25, 10, ["........k.k", "..kkkkkkkk.", "kkkkkkkkkkk", "kwwkkkkkk..", ".wwkwkVkw..", ".wwkkkVkw..", ".wwkVVVkw..", "..wwkkkw...", "...kkkk...."])
        for x in (33, 35, 37):
            c.px(x, 22, "pink", 4); c.px(x - 1, 23, "pink", 4)
    # scarf collar on top
    c.part(limb([(25 + nk * .3, 32, 2.8), (30 + nk * .3, 34, 3.3), (37, 31, 3)]), SC, con=1.15, amb=.03)
    c.line([(27, 33), (31, 35), (36, 32)], SC, 2)
    c.part(blob([(26, 34), (30, 35), (29, 42 + w * .4), (25, 44 + w * .5, 1), (24, 39)]), SC, con=1.1)
    c.line([(25, 41 + w * .5), (28, 40 + w * .5)], "bone" if p.alt else "plum", 3)
    if p.alt:
        for x, y in ((28, 34), (34, 34), (44, 27 - w * .3), (51, 26 + w * .5)):
            c.stamp(x, y, [".w", "ww", "w."])


def knit(amp=0.2, w=4, h=3):
    """Stocking stitch: columns of little v's."""
    def f(X, Y, v):
        U = np.mod(X, w)
        V = np.mod(Y + np.minimum(U, w - U), h)
        return v - amp * (V == 0) + amp * .4 * (V == 1) * (U == 0)
    return f


@creature("mammoth_alt", 76, 84, flip=True, cast=True, lunge=7, lean=.07, breathe=.026, alt=True)
@creature("mammoth", 76, 84, flip=True, cast=True, lunge=7, lean=.07, breathe=.026)
def mammoth(c, p):
    """Hilda: the small one, in her family. Enormous, shy, hand-knitted. Bell on a ribbon, trunk tucked in."""
    (R, K, K2), RB, G = ("fur", "pink", "bone") if p.alt else ("russet", "teal", "bone"), "teal" if p.alt else "red", 84      # wool, knitwear, trim, ribbon
    T = fur(.2, 0, 3, 5, 6)
    w = p.s

    def pose(idle, wind, hit, cast):
        """Blend control points between the four things she does with her trunk and hands."""
        k = [1 - p.wind - p.hit - p.cast, p.wind, p.hit, p.cast]
        return [tuple(sum(a * q[n] for a, q in zip(k, Q)) for n in range(3)) for Q in zip(idle, wind, hit, cast)]
    with c.at(sx=.92, cx=40, cy=G):
        # tail
        c.part(limb([(70, 56, 3), (76, 62 + w, 2), (76, 69 + w * 1.4, 1.8)]), R, amb=-.15, tuft=3, tdir=(0, 2))
        # far leg
        c.part(limb([(35, 66, 9), (33, 78, 7.6)], smooth=False), R, amb=-.3)
        for x in (25, 29, 33):
            c.stamp(x, G - 3, ["wW", "Wb"])
        # far arm, sleeve and paw, reaching for the other hand
        fa = pose([(30, 50, 7), (21, 58, 5.6), (18, 68, 4.6)], [(30, 50, 7), (18, 50, 5.6), (12, 44, 4.6)], [(30, 50, 7), (18, 58, 5.6), (8, 62, 4.6)], [(30, 50, 7), (18, 47, 5.6), (13, 38, 4.6)])
        # body: a haystack with good intentions
        c.part(blob([(24, 46), (36, 30), (54, 24), (69, 34), (75, 54), (73, 70), (62, 79), (38, 79), (26, 70)]), R, tex=T, tuft=5, tdir=(0, 1))
        c.part(blob([(25, 62), (50, 60), (75, 58), (74, 72), (62, 79), (40, 79), (28, 73)]), R, tex=T, tuft=3, tdir=(0, 1), amb=.16, line=None)
        # near leg in its legwarmer: this is the one she stamps with
        with c.at(dx=-p.hit * 10 + p.wind * 1, dy=-p.wind * 7):
            c.part(limb([(57, 68, 11), (55, 77, 9)], smooth=False), R, tex=T, amb=.14)
            c.part(blob([(45, 70), (55, 72), (67, 69), (67, 77), (55, 80), (45, 77)]), K, con=1.1, amb=.04)
            for x in range(48, 66, 3):
                c.line([(x, 73), (x, 77)], K, 2, over=True)
            for x in (46, 51, 56):
                c.stamp(x, G - 3, ["wwW", "WWb"])
        # jumper, one row of cream lozenges, ribbed hem
        j = c.part(blob([(21, 48), (34, 31), (54, 22.5), (70, 33), (76.5, 52), (75, 60), (60, 64.5), (40, 65), (24, 62)]), K, tex=knit(.11), con=1.05, amb=-.03)
        for k, x in enumerate(range(34, 78, 7)):
            y = 53 - (x - 34) * .02
            for a, b in ((0, -2), (-1, -1), (0, -1), (1, -1), (-2, 0), (-1, 0), (1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (0, 2)):
                c.mark(rect(x + a, y + b, 1, 1), K2, within=j)
        c.line([(26, 47), (40, 47), (58, 46), (76, 45)], K2, 3, smooth=True, over=True, fixed=False)
        c.line([(26, 59), (40, 59), (58, 58), (77, 57)], K2, 3, smooth=True, over=True, fixed=False)
        hem = c.part(limb([(25, 62.5, 2.6), (40, 66, 2.8), (58, 65.5, 2.8), (75.5, 60.5, 2.6)]), K, con=1.1, amb=.08)
        for x in range(24, 78, 3):
            c.mark(rect(x, 58, 1, 16), None, d=-1, within=hem)
        c.part(limb(fa), K, tex=knit(.1), amb=-.2)
        c.part(ell(fa[2][0] - .6, fa[2][1] + 1, 4.6, 4.2), R, amb=-.12)
        # head, always a little bowed
        bow = -p.b * .8 - p.hit * 4 + p.wind * 5 + p.cast * 9
        with c.at(dy=p.b * .5, rot=bow, cx=38, cy=40):
            c.part(blob([(14, 26), (9, 16), (13, 11), (21, 15), (22, 28)]), R, amb=-.26)                    # far ear
            tr = pose([(16, 40, 8), (9, 50, 6.4), (8, 61, 5), (14, 68, 4), (21, 66, 3.2)], [(16, 40, 8), (11, 51, 6.4), (14, 61, 5), (21, 65, 4), (26, 60, 3.2)],
                      [(16, 40, 8), (5, 47, 6.6), (-7, 45, 5.2), (-15, 37, 4.2), (-17, 28, 3.4)], [(16, 40, 8), (5, 40, 6.4), (-3, 30, 5), (-2, 18, 4.2), (4, 11, 3.6)])
            if 0 < p.cast < 1:
                tr = [(16, 40, 8), (6, 48, 6.6), (-5, 49, 5.2), (-13, 42, 4.2), (-14, 33, 3.4)]
            c.part(limb([(16, 48, 2.8), (9, 55, 2.4), (1, 54, 1.8), (-3, 49, .8)]), "bone", amb=-.18, con=1.1)      # far tusk
            hd = c.part(blob([(9, 36), (11, 21), (22, 10), (35, 10), (46, 20), (48, 36), (41, 47), (28, 52), (15, 48)]), R, tex=T, tuft=2, tdir=(0, 2), amb=.04)
            trm = c.part(limb(tr, n=12), R, amb=.06)
            S = [np.array(q) for q in tr]
            for k in range(1, 9):       # wrinkles across the trunk
                t = k * .42
                a = int(min(t, 3)); f = t - a
                q = S[a] * (1 - f) + S[a + 1] * f
                d = S[a + 1] - S[a]; L = math.hypot(d[0], d[1]) + 1e-6
                nx, ny, r = -d[1] / L, d[0] / L, q[2] * .6
                c.line([(q[0] - nx * r, q[1] - ny * r), (q[0] + nx * r * .3, q[1] + ny * r * .3)], R, 2, over=True)
            # near tusk, small and very clean
            c.part(limb([(26, 47, 3.8), (19, 56, 3.4), (8, 58, 2.4), (1, 51, 1)]), "bone", con=1.15, amb=.08)
            # cheek wool and a blush
            c.part(blob([(22, 42), (32, 38), (42, 42), (40, 50), (32, 56, 1), (29, 51), (25, 54, 1), (22, 49)]), R, tex=T, amb=.08, line=None)
            c.mark(ell(23.5, 40.5, 3.4, 2), "pink", within=c.ras(ell(23.5, 40.5, 3.4, 2))[0], lev=4)
            # near ear
            e = c.part(blob([(37, 25), (45, 20), (54, 27 + w * .5), (56, 40 + w), (49, 50 + w), (41, 46), (36, 35)]), R, tex=T, tuft=3, tdir=(0, 2), amb=.1)
            c.mark(blob([(41, 29), (47, 27), (51, 34 + w * .5), (50, 42 + w), (44, 43)]), None, d=-1, within=e)
            # fringe escaping from under the hat
            c.part(blob([(13, 18), (22, 11), (34, 11), (39, 18), (37, 25, 1), (33, 19), (28, 23, 1), (24, 18), (17, 23, 1), (15, 20)]), R, amb=.22, con=1.15)
            if p.bare:      # a tuft that has not seen daylight in years
                for q in ([(40, 15, 3), (39, 8, 2), (34, 4, .7)], [(35, 13, 3.4), (33, 4, 2.4), (25, -1, .7)], [(24, 13, 3.4), (18, 7, 2.2), (10, 7, .7)], [(30, 12, 3.8), (26, 5, 2.6), (17, 1, .7)]):
                    c.part(limb(q), R, amb=.14, con=1.1)
            elif p.alt:       # summer: a straw hat, daisies, and the nerve to wear them
                c.part(blob([(3, 17 - w * .4, 1), (13, 12), (29, 9), (45, 13), (57, 21 + w * .4, 1), (45, 21), (30, 17), (15, 18)]), "gold", con=1.2, amb=.02, tex=grain(.12, 2.2))
                c.part(blob([(15, 14), (18, 3), (28, -1), (38, 3), (42, 15), (29, 12)]), "gold", con=1.2, amb=.08, tex=scales(.12))
                c.part(limb([(15, 13, 1.7), (29, 10, 1.9), (42, 14, 1.7)]), "teal", con=1.2)
                for x, y in ((20, 9), (27, 7), (35, 9)):
                    c.stamp(x - 2, y - 1, [".w.w.", "wwyww", ".wOw.", "wwyww", ".w.w."] if x == 27 else [".w.", "wOw", ".w."])
            else:
                # knitted hat between the ears
                c.part(blob([(16, 14), (18, 5), (27, 0), (36, 3), (42, 14), (30, 12)]), K, tex=knit(.13), con=1.1, amb=.04)
                c.part(limb([(14, 16.5, 2.9), (22, 12.6, 3.2), (32, 11.8, 3.2), (43, 17, 2.9)]), K, amb=.16, con=1.1)
                for x, y in ((16, 14), (20, 11), (24, 10), (28, 9), (32, 9), (36, 10), (40, 13)):
                    c.line([(x, y + 1), (x, y + 4)], K, 2, over=True)
                c.part(ell(27 + w * .6, -3, 5, 4.6), K2, tex=fur(.24, 1, 1, 3, 3), con=1.05, tuft=1)
            # eye: big, wet, looking at the floor
            if p.mood == "laugh":
                c.stamp(15, 29, ["...kkkk...", ".kkkkkkkk.", "kkk....kkk", "k........k"])
            elif p.blink:
                c.stamp(16, 33, ["k.......k", "kk.....kk", ".kkkkkkk.", "..k.k.k.."])
            else:
                c.stamp(17, 29, ["..kkkkk.", ".kkkkkkk", "kwwkFkwk", ".wwkkkwk", ".wkkkkk.", ".wkFFkw.", "..kkkk.."])
            c.line([(18, 27), (21, 26), (25, 28)], R, 1)
            if p.mouth > .4:
                c.part(ell(22, 52, 3, 1 + p.mouth * 2.4), "pink", lo=1, hi=2, line=None, shadow=0)
        # ribbon and bell
        c.part(limb([(24, 51, 1.8), (33, 54, 2.1), (43, 51, 2), (50, 45, 1.6)]), RB, con=1.2)
        bx, by = 31 + w * .9, 54
        c.part(blob([(bx, by), (bx - 4, by - 4, 1), (bx - 7, by, 1), (bx - 4, by + 3), (bx, by), (bx + 5, by + 3), (bx + 7, by - 1, 1), (bx + 4, by - 4, 1)]), RB, con=1.3)
        c.part(blob([(bx - 1.6, by + 1), (bx + 2.4, by + 1), (bx + 4.4, by + 7), (bx + 6, by + 10.5, 1), (bx - 5.4, by + 10.5, 1), (bx - 3.8, by + 7)]), "gold", con=1.3, amb=.05)
        c.line([(bx - 4, by + 9), (bx + 4, by + 9)], "gold", 2)
        c.stamp(bx - 1 + w, by + 11, ["yY", "Yy"])
        # near arm: sleeve, cuff, paw
        na = pose([(56, 48, 8), (49, 65, 7), (33, 71, 5.6)], [(54, 49, 8), (47, 56, 7), (30, 50, 5.6)], [(54, 49, 8), (42, 60, 7), (24, 60, 5.6)], [(54, 49, 8), (44, 56, 7), (27, 49, 5.6)])
        c.part(limb(na), K, tex=knit(.11), con=1.08, amb=.05)
        x, y = na[2][0], na[2][1]
        c.part(limb([(x + 1.5, y - 4, 2), (x, y + 4, 2)], smooth=False), K2, con=1.1)
        c.part(ell(x - 5, y, 5.4, 5), R, amb=.12, con=1.1)
        for k in range(3):
            c.stamp(x - 10 + (k == 1) * -1, y - 3 + k * 2.4, ["wW"])
