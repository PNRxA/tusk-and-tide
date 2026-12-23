# Second part of events.py (exec'd there): the Saltmarsh, the Trench and the Boneyard. ptero, dino, seal, hyrax are the heroes' sprites.
def over_water(c, y, x0=0, x1=W, tint="a5mid2", foam="a5sky5", a=165):
    """Water in front of whatever is wading: a tinted band with a bright, broken edge."""
    top = y + np.round(1.2 * np.sin(c.xx / 7.)).astype(int); m = (c.yy >= top) & (c.xx >= x0) & (c.xx < x1); c.put(m, col(tint), a); c.put((c.yy == top) & (c.xx >= x0) & (c.xx < x1) & (np.sin(c.xx / 9. + 1) > -.5), col(foam))


def hermit(c, x, y, k=1, R="red", S="gold", flip=False):
    with c.sub(x, y, k, flip=flip):
        for i in range(3): c.p(c.L([(2 + i * 4, -5), (5 + i * 4.4, -3), (4 + i * 4.6, 0)], 2, 1.2), R, light=-.1)
        c.p(c.P(smooth([(-15, -3), (-17, -13), (-9, -22), (1, -20), (5, -9), (3, -3)])), S); c.l([(-13, -7), (-6, -15), (2, -13)], 1.3, S + "1"); c.l([(-10, -4), (-3, -9), (3, -8)], 1.3, S + "1"); c.p(c.E(-11, -17, 4), S, light=.1); c.f(c.E(-11, -17, 1.6), S + "2")
        c.p(c.B([(2, -3), (3, -10), (9, -12), (13, -8), (12, -3)]), R)
        for q in (7, 11): c.l([(q, -10), (q + 1, -16)], 1.4, R + "2"); c.f(c.E(q + 1, -17, 2.2), "bone5"); c.f(c.E(q + 1.8, -17, 1), "bone0")
        c.p(c.B([(11, -5), (18, -9), (22, -6), (18, -5), (21, -2), (15, -1)]), R, light=.1)


def gull(c, x, y, k=1, flip=False, cry=False):
    with c.sub(x, y, k, flip=flip):
        for q in (-2, 2): c.l([(q, -3), (q, 0), (q + 2.4, 0)], 1.2, "ember3")
        c.p(c.B([(-13, -8), (-4, -13), (5, -12), (7, -6), (1, -2), (-6, -3)]), "white"); c.p(c.B([(3, -8), (3, -17), (7, -21), (12, -19), (11, -14), (8, -7)]), "white", light=.12, out=True)
        c.p(c.P(smooth([(3, -11), (-6, -12), (-17, -7)]) + smooth([(-17, -7), (-5, -4), (3, -7)])), "steel", light=-.05); c.f(c.E(8.6, -17.6, 1.1), "bone0"); c.l([(6.6, -19.6), (10.6, -19)], 1, "steel1")
        if cry: c.p(c.P([(11, -18.4), (20, -20), (12, -16)]), "gold"); c.p(c.P([(11, -16), (18.6, -12.4), (11, -14)]), "gold", light=-.1)
        else: c.p(c.P([(11.6, -17.6), (19.4, -15), (11.6, -14.6)]), "gold")


def candle(c, x, y, k=1): c.light(x, y - 9 * k, 20 * k, ("ember", 4), 2, 40); c.p(c.E(x, y, 7 * k, 2 * k), "green", rr=1); c.p(c.R(x - 1.8 * k, y - 8 * k, x + 1.8 * k, y - 1), "bone", rr=1); c.f(c.B([(x, y - 14 * k), (x + 1.8 * k, y - 10 * k), (x, y - 8 * k), (x - 1.8 * k, y - 10 * k)]), "ember5"); c.f(c.E(x, y - 9.6 * k, .8 * k), "ember3")


def bottle_note(c, x, y, k, rot=0, R="green"):
    with c.sub(x, y, k, rot=rot):
        m = c.R(-3.4, -30, 3.4, -18) | c.B([(-8, -1), (-9, -14), (-3.4, -20), (3.4, -20), (9, -14), (8, -1), (0, 0)]); c.o(m, R + "0"); c.f(m, R + "2"); c.p(c.R(-3, -35, 3, -28), "fur", rr=1); c.f(m & c.R(-10, -8, 10, 2), R + "1")
        with c.sub(.6, -10, rot=16): c.p(c.R(-3.4, -8, 3.4, 7), "bone", rr=2, light=.1); c.f(c.R(-3.6, -1.6, 3.6, .8), "red3")
        c.l([(-6.4, -4), (-6.8, -13), (-3, -18)], 1.6, R + "4"); c.l([(-1.8, -28), (-1.8, -20)], 1.2, R + "4"); c.f(c.R(-4.2, -29, 4.2, -26.6), R + "3")


def pillar(c, x, w, y0=0, y1=128, R="a6far", lo=1, cap=True):
    c.f(c.R(x - w, y0, x + w, y1), f"{R}{lo + 1}"); c.f(c.R(x - w, y0, x - w * .45, y1), f"{R}{lo + 3}"); c.f(c.R(x + w * .4, y0, x + w, y1), f"{R}{lo}"); [c.f(c.R(x + q * w - .5, y0, x + q * w + .5, y1), f"{R}{lo}") for q in (-.2, .15)]
    if cap: [(c.f(c.R(x - w * 1.5, y, x + w * 1.5, y + 6), f"{R}{lo + 2}"), c.f(c.R(x - w * 1.5, y, x + w * 1.5, y + 1.4), f"{R}{lo + 4}")) for y in (y0, y1 - 6)]


def hall(c, xs=(18, 62, 178, 222)):
    """A drowned hall: pointed windows with cold light behind, pillars, a tiled floor."""
    c.grad([("a6sky", 1), ("a6sky", 2), ("a6sky", 1)], 0, .86)
    for x in (40, 120, 200): m = c.P(smooth([(x - 15, 84), (x - 15, 38), (x, 10)]) + smooth([(x, 10), (x + 15, 38), (x + 15, 84)])); c.o(m, "a6far4"); c.f(m, "a6sky4"); c.f(m & c.E(x, 50, 11, 26), "a6sky5"); c.f(c.R(x - 1, 10, x + 1, 84) & m, "a6far1"); c.f(c.R(x - 16, 46, x + 16, 48) & m, "a6far1")
    c.shafts(("a6sky", 5), 4, 55, .15, .8, -.25); c.f(c.R(0, 112, W, H), "a6near2"); [c.f(c.R(0, y, W, y + 1), "a6near4") for y in (112, 119, 128)]; [c.l([(120 + (x - 120) * .7, 112), (x, H)], 1, "a6near4") for x in range(-120, 380, 34)]
    for x in xs: pillar(c, x, 7, -4, 118)


def lamp(c, x, y, k=1, R="ember"): c.light(x, y, 26 * k, (R, 3), 3, 42); c.p(c.B([(x - 4 * k, y + 5 * k), (x - 5 * k, y - 2 * k), (x, y - 7 * k), (x + 5 * k, y - 2 * k), (x + 4 * k, y + 5 * k)]), R, light=.25); c.f(c.E(x, y, 2 * k, 3 * k), "ember5"); c.p(c.R(x - 5 * k, y + 5 * k, x + 5 * k, y + 7 * k), "gold", rr=1)


def rib_arch(c, x, y, w, h, t, R="bone", light=0.):
    for sx in (-1, 1): c.p(c.L([(x + sx * w * .92, y), (x + sx * w, y - h * .55), (x + sx * w * .55, y - h * .95), (x, y - h)], t, t * .95, t * .7, t * .4), R, light=light - (.18 if sx > 0 else 0))


def big_skull(c, x, y, k=1, flip=False, R="bone", lo=0.):
    """Long-jawed fossil skull, facing left; y is the ground."""
    with c.sub(x, y, k, flip=flip):
        c.p(c.B([(-38, -6), (-36, -11), (0, -14), (20, -12), (22, -3), (0, -1), (-30, -1)]), R, light=lo - .2); c.p(c.B([(-42, -18), (-36, -26), (-14, -31), (2, -42), (20, -38), (27, -24), (22, -10), (6, -12), (-20, -13), (-40, -13)]), R, light=lo)
        c.f(c.B([(0, -28), (7, -34), (13, -28), (8, -20), (1, -21)]), R + "0"); c.f(c.B([(-18, -22), (-10, -26), (-7, -21), (-14, -18)]), R + "0"); c.f(c.E(-34, -20, 2.6, 1.6), R + "0")
        for i in range(8): motifs.tooth(c, -36 + i * 5, -13.6 - i * .1, 3.4, 5)


def sled(c, x, y, k=1, R="red"):
    with c.sub(x, y, k):
        c.p(c.L([(-30, -8), (-26, -1), (28, -1)], 2.6), "fur"); c.p(c.R(-24, -9, 26, -5), "fur", rr=1.6)
        c.p(c.B([(-22, -9), (-23, -22), (-8, -24), (-4, -9)]), "clay"); c.l([(-22, -17), (-5, -18)], 1.4, "bone4"); c.p(c.B([(-5, -9), (-6, -27), (10, -29), (12, -9)]), R); c.l([(3, -28), (3, -10)], 1.4, "gold4"); c.p(c.R(10, -20, 24, -9), "fur", rr=2); c.p(c.B([(-14, -23), (-10, -32), (2, -32), (4, -26)]), "teal")


# ---------- the Saltmarsh
@ev("vacant_shell")
def _(c):
    c.f(c.B([(-20, 140), (0, 116), (120, 108), (250, 112), (260, 140)]), "a5mud3"); c.f(c.B([(-20, 140), (10, 120), (120, 112), (250, 117), (260, 140)]), "a5mud2"); c.light(186, 92, 54, ("ember", 5), 3, 36); chest(c, 188, 122, 1.72)
    m = c.P(smooth([(177, 122), (177, 108), (184, 103)]) + smooth([(184, 103), (191, 108), (191, 122)])); c.p(m, "red", rr=2); c.f(c.E(188.6, 113, 1.1), "gold5"); c.f(c.R(182, 107, 187, 110), "ember5"); c.p(c.R(174, 122, 194, 125), "moss", rr=1); c.p(c.R(209, 86, 210, 90) | c.B([(206, 90), (213, 90), (212, 98), (207, 98)]), "ember", light=.25)
    c.p(c.L([(163, 122), (163, 90)], 2.4), "fur"); c.p(c.R(150, 82, 177, 94), "bone", rr=1.6); c.l([(153, 86), (173, 86)], 1, "fur1"); c.l([(156, 90), (170, 90)], 1, "fur1")
    for x, k, R, S in ((140, 1.02, "red", "gold"), (104, .88, "pink", "teal"), (73, .74, "ember", "violet"), (47, .62, "red", "bone"), (26, .5, "pink", "clay"), (10, .4, "ember", "steel")): c.ground(x, 124, 18 * k); hermit(c, x, 124, k, R, S)


@ev("gull_tribunal")
def _(c):
    for x in (22, 78, 162, 218): c.p(c.L([(x, 54), (x + 1, 135)], 6), "fur", light=-.2)
    c.p(c.R(-4, 56, 244, 62), "fur", rr=2, light=-.1); [gull(c, x, 57, .72, f, y) for x, f, y in ((16, 0, 1), (42, 0, 0), (68, 0, 1), (94, 0, 0), (146, 1, 0), (172, 1, 1), (198, 1, 0), (224, 1, 1))]
    c.p(c.R(-4, 108, 244, 116), "fur", rr=2.6); [c.f(c.R(x, 109, x + 1, 115), "fur0") for x in range(8, 240, 26)]; [c.p(c.L([(x, 116), (x, 140)], 8), "fur", light=-.15) for x in (50, 190)]; c.light(120, 90, 46, ("ember", 5), 3, 40)
    c.p(c.B([(82, 109), (92, 96), (108, 88), (130, 87), (148, 96), (158, 109)]), "gold", light=-.1); c.rubble(108, "gold", 14, 5, 86, 154)
    for n, x, y, k, r in (("crown", 121, 82, .62, 0), ("compass", 98, 95, .42, -12), ("spoon", 143, 90, .55, 30), ("fish", 133, 100, .44, 12), ("button", 112, 101, .3, 0)): c.m(n, x, y, k, rot=r, shadow=False)
    [gull(c, x, 109, 1.15, f, y) for x, f, y in ((24, 0, 1), (60, 0, 1), (182, 1, 1), (218, 1, 1))]


@ev("causeway")
def _(c):
    q = random.Random(4)
    for i in range(13):  # the stones run off towards the light
        t = i / 12; x = 40 + 172 * t + 14 * math.sin(t * 3); y = 122 - 24 * t ** .8; w = 25 * (1 - .5 * t); c.p(c.B([(x - w, y), (x - w * .8, y - w * .34), (x + w * .5, y - w * .4), (x + w, y - w * .05), (x + w * .6, y + w * .3), (x - w * .7, y + w * .26)]), "stone", rr=4, light=.12)
    c.who("ptero", 206, 104, shadow=False); c.who("seal", 152, 110, shadow=False); c.who("dino", 98, 116, shadow=False); over_water(c, 103)
    c.p(c.L([(31, 124), (31, 36)], 5, 4), "fur"); c.p(c.L([(31, 40), (52, 40)], 4), "fur"); c.p(c.L([(31, 54), (43, 41)], 2.6), "fur"); c.m("bell", 50, 56, .7, rot=14, shadow=False); [c.l([(a, b), (a + d, b + e)], 1.4, "ember5") for a, b, d, e in ((67, 48, 5, -3), (69, 57, 6, 0), (66, 66, 5, 3))]; c.who("hyrax", 28, 129, empty=True, hand=(4, 38, 0)); c.l([(50, 71), (54, 88), (56, 104)], 1.2, "bone4"); over_water(c, 126)


@ev("tide_school")
def _(c):
    c.spr("tide_witch", 176, 122, shadow=False); c.p(c.L([(92, 92), (88, 128)], 5, 6), "fur"); c.p(c.L([(140, 92), (146, 128)], 5, 6), "fur"); c.p(c.B([(78, 90), (90, 84), (128, 85), (154, 88), (150, 94), (120, 95), (86, 95)]), "fur", light=.08); c.l([(88, 89), (140, 90)], 1, "fur1")
    c.p(c.B([(94, 87), (96, 78), (104, 78), (106, 87)]), "pink"); c.p(c.B([(122, 88), (124, 79), (132, 79), (134, 88)]), "teal"); c.star(100, 74, 2.6, "bone5"); c.star(128, 75, 2.6, "bone5"); c.p(c.P([(108, 87), (112, 83), (120, 85), (117, 88)]), "bone", light=.1)
    c.p(c.P(smooth([(18, 126), (26, 112), (30, 98), (40, 92), (50, 97)]) + smooth([(50, 97), (44, 101), (46, 110), (66, 112), (72, 126)])), "blue"); cloud(c, [(36, 93, 4), (43, 92, 4.4), (50, 96, 3.6), (53, 101, 2.4)], "white"); c.f(c.E(57, 113, 13, 2), "blue5")
    c.p(c.R(58, 20, 116, 42), "fur", rr=2); c.l([(66, 20), (66, 0)], 1.2, "bone3"); c.l([(108, 20), (108, 0)], 1.2, "bone3"); c.f(c.R(61, 23, 113, 39), "bone4"); c.m("wave", 76, 31, .3, shadow=False); c.m("moon", 98, 31, .34, r="blue", shadow=False)
    over_water(c, 116); [candle(c, x, y, k) for x, y, k in ((20, 128, .8), (72, 130, 1), (112, 126, .8), (212, 128, 1), (230, 120, .7))]


@ev("bottle_post")
def _(c):
    c.grad([("violet", 2), ("pink", 2), ("red", 3), ("red", 4), ("ember", 4), ("ember", 5)], 0, .46); c.f(c.E(168, 60, 17), "bone5"); c.grad([("ember", 4), ("pink", 3), ("violet", 3), ("violet", 2)], .46, .72); c.streaks(.47, .7, ("ember", 5), 34); [c.f(c.R(168 - w, y, 168 + w, y + 1), "bone5") for y, w in ((63, 15), (66, 11), (70, 14), (74, 7), (79, 10), (84, 5))]
    c.f(c.B([(-20, 145), (-20, 104), (60, 98), (140, 90), (260, 82), (260, 145)]), "bone5"); c.f(c.B([(-20, 145), (-20, 107), (60, 101), (140, 92.6), (260, 84), (260, 145)]), "gold3"); c.f(c.B([(-20, 150), (-20, 122), (90, 114), (170, 104), (260, 98), (260, 150)]), "gold4"); c.specks(60, (("gold", 2), ("bone", 5)), .82, 1)
    for i in range(17): t = i / 16; x = 236 - 226 * t ** 1.25; y = 92 + 36 * t ** 1.5; k = .26 + .98 * t ** 1.5; c.f(c.E(x + 9 * k, y, 12 * k, 2.4 * k), "gold1", 130); bottle_note(c, x, y, k, (-7, 5, -3, 8, 0)[i % 5], ("green", "teal", "green", "moss")[i % 4])


# ---------- the Trench
@ev("drowned_throne")
def _(c):
    hall(c); c.p(c.P([(96, 100), (144, 100), (152, 112), (88, 112)]), "steel", rr=3, light=-.2); c.light(120, 60, 50, ("a6glow", 3), 3, 34)
    c.p(c.P(smooth([(100, 100), (99, 44), (108, 32), (120, 22)]) + smooth([(120, 22), (132, 32), (141, 44), (140, 100)])), "gold", light=-.12); c.f(c.B([(106, 94), (106, 48), (120, 34), (134, 48), (134, 94)]), "red2"); c.f(c.B([(108, 80), (108, 50), (118, 40), (118, 84)]), "red3"); c.p(c.R(98, 78, 107, 101), "gold", rr=2); c.p(c.R(133, 78, 142, 101), "gold", rr=2); c.p(c.R(106, 86, 134, 101), "red", rr=3, light=-.1); c.m("crown", 120, 80, .5, shadow=False); c.m("shell", 120, 24, .4, "gold", shadow=False)
    for y, x0, x1 in ((106, 8, 92), (106, 148, 232)):
        c.p(c.R(x0, y, x1, y + 4), "fur", rr=1.6); c.f(c.R(x0 + 2, y + 4, x1 - 2, y + 15), "red1"); [c.f(c.P([(x, y + 4), (x + 6, y + 4), (x + 3, y + 9)]), "gold2") for x in range(x0 + 3, x1 - 6, 8)]; [c.p(c.E(x0 + a, y - 1, 6, 1.6), "gold", rr=1) for a in (16, 42, 68)]; lamp(c, x0 + 29, y - 8, .8); lamp(c, x0 + 56, y - 8, .8)
    c.spr("drowned_page", 38, 130, flip=True); c.spr("drowned_page", 204, 130); c.specks(30, (("a6glow", 3), ("a6glow", 5)), .1, .9)


@ev("diving_bell")
def _(c):
    c.light(120, 74, 78, ("a6glow", 2), 3, 34); [c.p(c.ring(120, y, 3.4, 5, 1.8), "ash", light=.3) for y in range(-2, 22, 7)]
    c.f(c.B([(30, 135), (60, 120), (180, 119), (214, 135)]), "a6sand3"); c.ground(120, 124, 56)
    m = c.P(smooth([(70, 122), (74, 92), (80, 50), (98, 28), (120, 22)]) + smooth([(120, 22), (142, 28), (160, 50), (166, 92), (170, 122)])); c.p(m, "steel", light=-.12); c.f(m & c.B([(86, 116), (90, 96), (102, 98), (98, 112)]), "clay2"); c.f(m & c.B([(146, 60), (156, 66), (156, 82), (148, 76)]), "clay2"); c.f(m & c.B([(88, 60), (94, 54), (96, 66), (90, 72)]), "clay2")
    for y, w in ((108, 51), (46, 38)): c.p(c.R(120 - w, y, 120 + w, y + 7), "gold", rr=2, light=-.15); [c.f(c.E(120 - w + 6 + i * (2 * w - 12) / 8, y + 3.4, 1.3), "gold1") for i in range(9)]
    c.p(c.E(120, 78, 25), "gold", rr=5, light=-.08); g = c.E(120, 78, 18); c.o(g, "gold0"); c.f(g, "ember2"); c.f(g & c.E(120, 74, 16), "ember3"); c.f(g & c.E(120, 70, 12), "ember4"); c.f(g & c.E(118, 66, 7), "ember5"); [c.p(c.E(120 + 21.6 * math.cos(a), 78 + 21.6 * math.sin(a), 1.7), "gold", light=.2) for a in [math.radians(45 * i) for i in range(8)]]
    h = c.B([(114, 98), (112, 86), (113, 80), (126, 80), (128, 87), (126, 98)])  # a hand, pressed flat
    for (x0, y0), (x1, y1) in (((114, 82), (110, 71)), ((117.6, 81), (116, 67)), ((121.6, 81), (122, 66.6)), ((125, 82), (128, 70)), ((127, 88), (133, 81))): h = h | c.L([(x0, y0), (x1, y1)], 3.8, 3.2)
    c.f(h & g, "bone0"); c.p(c.B([(82, 44), (94, 24), (120, 14), (146, 24), (158, 44), (148, 42), (142, 48), (134, 41), (124, 46), (112, 40), (102, 47), (94, 41)]), "white", light=.05); [c.p(c.P([(x - 2.4, 114), (x + 2.4, 114), (x, 114 + h_)]), "ice") for x, h_ in ((78, 9), (88, 6), (99, 11), (112, 7), (127, 10), (141, 6), (153, 11), (163, 7))]
    [c.l([(120 + a * 31, 78 + b * 31), (120 + a * 38, 78 + b * 38)], 1.6, "bone5") for a, b in ((-.96, -.3), (-1, 0), (-.96, .3), (.96, -.3), (1, 0), (.96, .3))]


@ev("seance_choir")
def _(c):
    hall(c, (10, 230)); [c.spr("sea_lily_choir", x, 100, flip=f, k=.75, tint=(("a6far", 3), .55), shadow=False) for x, f in ((44, 0), (84, 1), (156, 0), (196, 1))]
    m = c.P([(108, 0), (132, 0), (152, 126), (88, 126)]); c.f(m, "a6glow4", 60); c.f(c.P([(113, 0), (127, 0), (139, 126), (101, 126)]), "a6glow5", 60); c.f(c.E(120, 125, 26, 5), "a6glow4", 150)
    for x, f in ((34, 0), (206, 1)): c.spr("sea_lily_choir", x, 130, flip=f)
    c.p(c.R(119, 98, 121, 124), "gold", rr=1); c.p(c.P([(112, 126), (120, 120), (128, 126)]), "gold", rr=1); c.p(c.P([(106, 84), (134, 84), (136, 100), (104, 100)]), "gold", rr=1.6); c.f(c.P([(108, 85), (119.4, 87), (119.4, 99), (106.4, 98)]), "bone5"); c.f(c.P([(132, 85), (120.6, 87), (120.6, 99), (133.6, 98)]), "bone4"); [c.f(c.R(x, y, x + 8, y + 1), "fur1") for x in (109, 122) for y in (89, 92, 95)]
    for x, y in ((74, 34), (96, 22), (150, 26), (172, 42)): c.f(c.E(x, y + 7, 2.4, 1.8) | c.R(x + 1.2, y, x + 2.4, y + 7) | c.P([(x + 1.2, y), (x + 6, y + 3), (x + 2, y + 3)]), "a6glow4")


@ev("long_rope_down")
def _(c):
    c.grad([("a6sky", 3), ("a6sky", 2), ("a6sky", 1), ("a6near", 1), ("a6near", 0), ("a6near", 0)], 0, 1.01); c.light(128, 112, 42, ("ember", 2), 3, 46); c.light(128, 112, 20, ("ember", 4), 2, 60)
    c.at(0, 8)
    for sx, X, d in ((1, 0, 18), (-1, W, -8)):  # chasm walls
        c.p(c.P([(X, 70), (X + sx * (84 + d), 72), (X + sx * (76 + d), 82), (X + sx * (80 + d), 92), (X + sx * (62 + d), 102), (X + sx * (66 + d), 116), (X + sx * (50 + d), 126), (X + sx * (54 + d), 142), (X, 142)]), "steel", rr=9, light=-.42, hi=3); c.f(c.P([(X, 68), (X + sx * (85 + d), 70), (X + sx * (82 + d), 75), (X, 75)]), "a6sand5")
    c.l([(12, 58), (56, 57), (108, 57), (122, 62), (128, 68), (128, 104)], 1.6, "bone4"); [c.f(c.R(127, y, 129, y + 1), "fur2") for y in range(68, 102, 4)]
    c.at(0, 0); c.who("hyrax", 28, 80, empty=True, hand=(1, 49, 0)); c.who("dino", 80, 80, empty="hand", hand=(0, 50, 0)); c.who("seal", 208, 79, right=False); c.m("lantern", 128, 118, .62, shadow=False); c.specks(20, (("a6glow", 3),), .1, .9); [c.f(c.E(x, y, 1.3, 1.6) | c.E(x + 6, y, 1.3, 1.6), "a6glow4") for x, y in ((98, 128), (152, 124), (138, 131))]


@ev("whale_fall")
def _(c):
    c.grad([("a6sky", 3), ("a6sky", 2), ("a6sky", 1), ("a6sky", 1)], 0, .8); c.shafts(("a6sky", 5), 4, 60, .2, .7, -.2); c.light(130, 84, 96, ("a6glow", 2), 3, 36); c.f(c.B([(-20, 150), (-10, 106), (110, 100), (260, 104), (260, 150)]), "a6sand3"); c.f(c.B([(-20, 150), (-10, 110), (110, 104), (260, 108), (260, 150)]), "a6sand2")
    c.p(c.L([(66, 78), (76, 48), (112, 25), (170, 28), (222, 52), (246, 80)], 7, 7, 7, 6, 4), "bone", light=-.05); [c.p(c.E(x, y - 4, 3, 4), "bone", rr=2) for x, y in ((84, 40), (102, 29), (122, 23), (142, 23), (162, 26), (182, 32), (202, 41))]
    for i, (x, y) in enumerate(((92, 30), (114, 27), (136, 27), (158, 30), (180, 36))): c.p(c.L([(x, y), (x + 13, y + 28), (x + 8, y + 58), (x - 6, y + 78)], 5, 5, 4, 2), "bone", light=-.02 - i * .03)
    big_skull(c, 48, 112, 1.08, lo=.04); c.f(c.E(57, 82, 3), "a6glow4")
    c.p(c.R(104, 105, 204, 109), "steel", rr=1.4, light=.1); c.f(c.R(107, 109, 201, 119), "white4"); [c.f(c.P([(x, 109), (x + 10, 109), (x + 5, 114)]), "white5") for x in range(108, 196, 12)]; [lamp(c, x, 97, .8) for x in (128, 180)]; c.m("meal", 154, 99, .5, shadow=False)
    c.spr("vent_crab", 206, 132, k=.5); c.spr("bone_worm", 104, 133, flip=True, k=.5); [c.f(c.E(x, y, 1.4), "a6glow4") for x, y in ((104, 60), (127, 48), (150, 66), (171, 58), (190, 70))]; c.specks(26, (("a6glow", 3), ("a6glow", 5)), .1, .8)


# ---------- the Boneyard
@ev("fossil_fitting")
def _(c):
    c.f(c.B([(-20, 150), (0, 116), (120, 110), (250, 114), (260, 150)]), "a7sand4"); c.ground(120, 120, 88)
    for x, y in ((92, 119), (112, 119), (158, 119), (176, 119)): c.p(c.L([(x + 4, 61), (x - 4, 92), (x, y)], 6, 5, 4), "bone", light=-.1); c.p(c.E(x - 2, y, 6, 2.4), "bone")
    c.p(c.L([(72, 40), (88, 62), (120, 60), (164, 60), (196, 72), (230, 104)], 6, 7, 8, 6, 2), "bone")
    for i in range(6): x = 104 + i * 11; c.p(c.L([(x, 62), (x + 6, 76), (x - 2, 91)], 4, 3.4, 2), "bone", light=-.03 * i)
    with c.sub(136, 58, 1.35, flip=True, rot=8): [c.p(c.L([(0, 0), (9, -13), t], 3.6, 2.6, 1.2), "bone") for t in ((34, -17), (24, -5), (14, 2))]  # that wing does not belong there
    big_skull(c, 60, 58, .82); c.m("tusk", 176, 48, .5, shadow=False)
    [c.p(c.L([(a, 124), (b, 38)], 3), "fur") for a, b in ((204, 186), (222, 200))]; [c.p(c.L([(204 - 18 * t, 124 - 86 * t), (222 - 22 * t, 124 - 86 * t)], 2.6), "fur", light=.1) for t in (.12, .28, .44, .6, .76, .92)]
    
    def goggles(q): q.line([(13, 16), (24, 13), (44, 18)], "fur", 1, w=2, smooth=True); [(q.part(ell(x, y, a, a * .92), "gold", con=1.2), q.part(ell(x, y, a - 1.7, a - 1.8), "teal", flat=3, line=None, shadow=0), q.stamp(x - 2, y - 2, ["CC", "C"])) for x, y, a in ((14, 16, 4.4), (30, 14.5, 5.6))]
    c.who("hyrax", 196, 72, right=False, shadow=False, recolour=(("fur", "stone"),), bare=True, empty="all", hand=(-2, 48, 0), extra=goggles); c.m("bone", 164, 50, .42, rot=60, shadow=False)
    c.m("scroll", 28, 116, .5); c.m("bone", 52, 124, .4, rot=40, shadow=False); c.m("skull", 134, 124, .34, shadow=False)


@ev("bone_caravan")
def _(c):
    sled(c, 44, 92, .5, "violet"); c.spr("oviraptor_nomad", 16, 92, k=.5); c.f(c.B([(-20, 150), (0, 108), (120, 100), (250, 104), (260, 150)]), "a7sand4"); c.specks(40, (("a7sand", 2), ("a7sand", 5)), .8, 1)
    c.ground(170, 124, 56); [c.p(c.L([(x, 124), (x, 54)], 3.6), "fur") for x in (124, 222)]
    for i in range(7): x = 114 + i * 17; m = c.P([(x + 4, 42), (x + 19, 42), (x + 17, 62), (x, 62)]) | c.E(x + 8.5, 62, 8.5, 5); c.p(m, "red" if i % 2 == 0 else "ivory", rr=3, light=.05)
    c.p(c.P([(100, 118), (220, 118), (232, 131), (86, 131)]), "red", rr=2, light=-.1); c.f(c.P([(104, 120), (216, 120), (225, 129), (94, 129)]), "gold3"); c.f(c.P([(110, 121.6), (210, 121.6), (217, 127.6), (102, 127.6)]), "red2"); [c.f(c.P([(x, 122), (x + 5, 124.6), (x, 127), (x - 5, 124.6)]), "gold4") for x in range(116, 210, 16)]
    sled(c, 200, 118, .95, "blue"); c.spr("oviraptor_nomad", 146, 122); [c.m(n, x, 119, k, r=r, shadow=False) for n, x, k, r in (("potion", 114, .36, None), ("lantern", 176, .4, None), ("egg", 100, .34, None))]; c.who("dino", 60, 130)


@ev("mothers_ribs")
def _(c):
    c.f(c.B([(-20, 150), (0, 112), (120, 104), (250, 110), (260, 150)]), "a7sand4")
    for i in range(6): t = i / 5; rib_arch(c, 120, 100 + 34 * t, 34 + 92 * t ** 1.3, 44 + 88 * t ** 1.2, 3 + 9 * t ** 1.4, "bone", .02 - .05 * (5 - i) * .6) if i < 5 else None
    c.p(c.B([(62, 128), (78, 112), (120, 106), (162, 112), (178, 128), (120, 134)]), "green", rr=6); c.p(c.E(120, 121, 30, 7), "stone", rr=3); c.f(c.E(120, 121, 26, 5), "teal2"); c.f(c.E(118, 120, 21, 3.4), "teal3"); c.f(c.E(112, 119, 10, 1.4), "teal5"); [c.l([(120, 120), (120 + a, 104 + abs(a) * .5), (120 + a * 2, 118)], 1.4, "blue5") for a in (-6, 0.01, 6)]
    c.ferns((74, 166), 124, 16); [c.f(c.E(x, y, 2), k) or c.f(c.E(x, y, .8), "ember2") for x, y, k in ((86, 116, "pink4"), (96, 128, "bone5"), (150, 128, "ember4"), (158, 118, "pink4"), (140, 110, "bone5"), (70, 126, "ember4"))]
    c.p(c.L([(163, 114), (165, 96), (161, 84)], 4, 2.6), "fur"); cloud(c, [(154, 82, 6), (162, 76, 7), (170, 82, 6)], "green"); [c.f(c.E(x, y, 1.5), "red3") for x, y in ((156, 84), (164, 78), (170, 85))]; [c.f(c.L([(x - 3, y - 1.6), (x, y)], 1.2) | c.L([(x, y), (x + 3, y - 1.6)], 1.2), "a7near0") for x, y in ((64, 24), (76, 18), (190, 28))]
    c.shafts(("bone", 5), 3, 34, .3, .5, -.3)


@ev("sandstorm_line")
def _(c):
    c.grad([("a7mid", 1), ("a7mid", 2), ("a7mid", 3), ("a7sand", 3), ("a7sand", 4)], 0, 1.01)
    for y, a, k in ((22, 10, "a7mid3"), (52, 12, "a7sand3"), (84, 9, "a7sand4")): c.put(np.abs(c.yy - y - a * np.sin(c.xx / 26. + y)) < 7 + 5 * np.sin(c.xx / 17. + y * 2), col(k), 120)
    c.f(c.B([(-20, 150), (0, 118), (80, 122), (170, 112), (260, 104), (260, 150)]), "a7sand2"); H4 = ((40, 128, "seal"), (92, 129, "hyrax"), (144, 124, "dino"), (202, 118, "ptero"))
    for (x, y, n) in H4: c.who(n, x, y, tint=(("a7sand", 3), .22), empty=True, rot=-7, anim="blink" if n == "seal" else "idle", mood="soft" if n == "hyrax" else "")
    for (x0, y0), (x1, y1) in (((52, 108), (80, 110)), ((106, 108), (128, 104)), ((158, 102), (184, 92))): m = c.L([(x0, y0), ((x0 + x1) / 2, max(y0, y1) + 8), (x1, y1)], 4); c.o(m, "red0"); c.f(m, "red3"); c.l([(x0, y0 - 1), ((x0 + x1) / 2, max(y0, y1) + 7), (x1, y1 - 1)], 1, "red4")
    q = random.Random(8)
    for _ in range(70): y = q.uniform(0, H); x = q.uniform(-30, W); L = q.uniform(8, 38); c.l([(x, y), (x + L, y - L * .1)], q.choice((1, 1, 1.6)), q.choice(("a7sand5", "a7sand4", "a7mid3")), 190)
    [c.m(n, x, y, k, rot=r, shadow=False) for n, x, y, k, r in (("bone", 70, 30, .3, 30), ("leaf", 126, 46, .26, 70), ("skull", 24, 60, .24, -20))]


@ev("sun_clock")
def _(c):
    c.grad([("a7sky", 2), ("a7sky", 3), ("a7sky", 4), ("a7sky", 5)], 0, .6); c.f(c.E(120, 18, 13), "bone5"); c.light(120, 18, 44, ("bone", 5), 3, 50); c.f(c.B([(-20, 150), (-10, 84), (120, 78), (250, 84), (260, 150)]), "a7sand4"); c.specks(50, (("a7sand", 3), ("a7sand", 5)), .65, 1); c.f(c.E(120, 104, 94, 25), "a7sand3"); c.f(c.E(120, 103, 86, 21), "a7sand4")
    c.f(c.P([(116, 102), (124, 102), (138, 135), (102, 135)]), "a7mid1"); num = ("XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI")
    from PIL import ImageDraw, ImageFont
    F = ImageFont.truetype(str(ASSETS / "fonts/body.ttf"), 8)
    for i in sorted(range(12), key=lambda i: -math.cos(math.radians(30 * i))):
        a = math.radians(30 * i - 90); x, y = 120 + 92 * math.cos(a), 104 + 23 * math.sin(a)
        if i == 6: continue
        k = .8 + .3 * (y - 80) / 48; stone(c, x, y + 4, 19 * k, 20 * k, "stone", False); im = Image.fromarray(c.a); d = ImageDraw.Draw(im); d.fontmode = "1"; d.text((round(x - d.textlength(num[i], font=F) / 2) + 1, round(y - 11 * k)), num[i], font=F, fill=(*tone("gold", 5), 255)); c.a = np.array(im)
    c.ground(120, 106, 20); m = c.P(smooth([(108, 106), (107, 74), (113, 44), (128, 14)]) + smooth([(128, 14), (127, 46), (129, 76), (132, 106)])); c.p(m, "ivory"); [c.f(c.L([(100, y + 5), (119, y + 9), (138, y + 3)], 1.6) & m, "bone2") for y in range(30, 98, 9)]; c.p(c.B([(102, 108), (108, 100), (132, 100), (138, 108), (120, 111)]), "clay", rr=3)
    c.spr("sun_scorpion", 30, 134, k=.5); [c.star(x, y, 2.6, "bone5") for x, y in ((134, 30), (106, 60))]
