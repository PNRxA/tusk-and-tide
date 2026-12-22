# Third part of events.py (exec'd there): the hero stories. Quieter than the other meetings: one light, one thing to look at.
from PIL import ImageDraw as _D


def ghost(c, name, x, y, col_, mix=1., a=255, flip=False, anim="idle", frame=0, clip=None):
    """A sprite as a shadow, a reflection or a memory: tinted, see-through, optionally only inside a mask."""
    L = Ev(W, H, 1); L.a[:] = 0; L.at(0, 0); L.spr(name, x, y, flip=flip, shadow=False, anim=anim, frame=frame); n = L.a[..., 3] > 0
    if clip is not None: n &= c.down(clip)
    k = np.array(tone(col_[:-1], int(col_[-1])), float); rgb = L.a[..., :3] * (1 - mix) + k * mix; q = a / 255; c.a[n, :3] = (c.a[n, :3] * (1 - q) + rgb[n] * q).astype(np.uint8); c.a[n, 3] = 255; return c


def backdrop_(c, name): c.at(0, 0); BG[name](c); c.at(0, 0); return c


def toes(c, x, y, k=1., sq=.55):
    """One of Rexa's footprints seen along the ground."""
    m = c.E(x, y + 3 * k * sq, 5 * k, 5 * k * sq)
    for a in (-38, 0, 38): t = math.radians(a - 90); m |= c.L([(x, y + 1 * k), (x + 12 * k * math.cos(t), y + 14 * k * sq * math.sin(t))], 5.4 * k, 1.6 * k)
    return m


def print_(c, x, y, k, dark, lit, sq=.55): m = toes(c, x, y, k, sq); c.f(toes(c, x + .8, y + 1.4 * k, k, sq), lit); c.f(m, dark)


def snowfall(c, n, seed=1, big=.3, col_="bone5"):
    q = random.Random(seed)
    for _ in range(n): x, y = q.uniform(0, W), q.uniform(0, H); c.f(c.E(x, y, 1.3 if q.random() < big else .7), col_)


def kin(c, x, y, k=1., r="fur", flip=False): c.ground(x, y, 11 * k); L = Cv(W, H, x, y - 20 * k, k, 0, flip); motifs.pip(L, r); c.over(L); c.at(0, 0); return c


def herd(c, x, y, k, col_, tusk=None, flip=False, calf=False):
    """A mammoth a long way off."""
    with c.sub(x, y, k, flip=flip):
        c.f(c.B([(-27, -8), (-25, -28), (-12, -36), (2, -33), (10, -26), (12, -8)]), col_); c.f(c.B([(4, -22), (5, -38), (14, -45), (23, -39), (25, -27), (17, -19)]), col_); [c.f(c.R(a, -12, a + 8, 0), col_) for a in (-26, -14, 3)]; c.f(c.L([(21, -30), (27, -18), (25, -7), (29, -3)], 7, 5, 3), col_); c.f(c.P([(-26, -14), (12, -14), (9, -5), (4, -9), (-1, -4), (-7, -9), (-13, -4), (-19, -8), (-25, -3)]), col_)
        if tusk: c.f(c.L([(21, -22), (28, -13), (37, -14), (40, -21)], 3, 2.6, 1), tusk)


def lampglow(c, x, y, r=46, R="ember"): c.light(x, y, r, (R, 3), 4, 34)


# ---------- Rexa
@ev("story_dino_1")
def _(c):  # a footprint exactly her size
    backdrop_(c, "swamp"); c.light(176, 52, 84, ("moss", 5), 4, 40); c.f(c.B([(-20, 150), (-10, 88), (90, 80), (180, 76), (260, 84), (260, 150)]), "moss1"); c.f(c.B([(-20, 150), (-10, 94), (90, 86), (180, 82), (260, 92), (260, 150)]), "fur1"); q = random.Random(4)
    for _ in range(60): y = q.uniform(92, 134); c.f(c.E(q.uniform(0, W), y, q.uniform(3, 12), 1), q.choice(("moss1", "fur0", "fur2")))
    for i, (x, y) in enumerate(((214, 90), (196, 91), (189, 97), (168, 99), (160, 107))): print_(c, x, y, .34 + .1 * i, "fur0", "fur3")
    print_(c, 126, 119, 1.5, "stone0", "fur4"); c.f(toes(c, 126, 120.5, 1.1), "teal1"); c.f(c.E(122, 118, 4, 1), "teal4")
    c.spr("dino", 74, 124); print_(c, 24, 127, 1.2, "stone0", "fur3"); c.ferns((8, 232), 132, 32)


@ev("story_dino_2")
def _(c):  # somebody else's nest, still warm
    backdrop_(c, "cave"); c.dark(110); c.light(146, 100, 92, ("ember", 2), 5, 40); c.f(c.B([(-20, 145), (-10, 112), (110, 106), (250, 114), (260, 150)]), "stone1"); c.f(c.E(146, 118, 82, 16), "fur1")
    c.p(c.B([(86, 104), (104, 97), (146, 95), (188, 97), (206, 104), (198, 122), (146, 130), (94, 122)]), "fur"); c.f(c.E(146, 102, 48, 8.4), "fur0"); c.f(c.E(146, 103.4, 42, 6.4), "ember2"); c.f(c.E(146, 104.4, 30, 4.2), "ember3"); c.f(c.E(146, 105, 16, 2.2), "ember4"); q = random.Random(3)
    for i in range(54): x = q.uniform(90, 202); y = 108 + q.uniform(0, 17) - abs(x - 146) * .05; a = q.uniform(-.4, .4); c.l([(x - 10, y - a * 10), (x, y - 2), (x + 10, y + a * 10)], 1.6, q.choice(("fur1", "fur3", "fur4", "gold3")))
    for x, a in ((112, -30), (180, 28), (134, -10)): [c.frond(x, 104, 20, d + a, ("fern", 1), ("fern", 2)) for d in (-105, -78)]
    for x, h in ((128, 40), (146, 54), (164, 38)): c.f(c.L([(x, 96), (x - 5, 96 - h * .35), (x + 4, 96 - h * .7), (x - 1, 96 - h)], 3.4, 2.4, 1), "bone4", 90)
    c.p(c.P([(156, 107), (158, 101), (162, 103), (165, 99), (168, 107)]), "bone", rr=2); c.spr("dino", 46, 126, anim="blink"); c.specks(14, (("ember", 4), ("ember", 5)), .3, .72)


@ev("story_dino_3")
def _(c):  # her mother's footprints, in stone
    backdrop_(c, "dunes"); c.dark(40, "violet1"); m = c.P(smooth([(34, 140), (42, 60), (62, 12), (120, -6)]) + smooth([(206, -8), (238, 20), (250, 140)])); c.p(m, "clay", rr=14, light=-.1); q = random.Random(2)
    for y in (18, 36, 58, 82, 104): c.f(c.L([(30, y + q.uniform(-4, 4)), (100, y + q.uniform(-4, 4)), (170, y + q.uniform(-4, 4)), (244, y + q.uniform(-4, 4))], 1.3) & m, "clay1")
    for x, y, k in ((190, 24, 1.7), (152, 62, 2.2)): c.f(toes(c, x + 1.4, y + 2.6, k, 1), "clay4"); c.f(toes(c, x, y, k, 1), "clay0"); c.f(toes(c, x + 1, y + 2, k * .84, 1), "clay1")
    for x, y in ((214, 40), (200, 52), (186, 70), (172, 84)): c.f(toes(c, x + .6, y + 1, .5, 1), "clay4"); c.f(toes(c, x, y, .5, 1), "clay0")  # and a very small somebody, keeping up
    c.f(c.B([(-20, 150), (0, 120), (120, 116), (260, 122), (260, 150)]), "a7sand2"); c.f(c.B([(-20, 150), (0, 124), (120, 120), (260, 126), (260, 150)]), "a7sand3"); lampglow(c, 104, 92, 40); c.spr("dino", 74, 128); c.rubble(130, "clay", 9, 5, 130, 238)


@ev("story_dino_4")
def _(c):  # the egg she has carried all along and never mentioned
    backdrop_(c, "night"); c.f(c.R(0, 104, W, H), "night0"); c.f(c.E(130, 128, 130, 24), "night1"); c.light(146, 100, 88, ("ember", 2), 5, 40); c.spr("dino", 88, 126, anim="blink")
    m = c.B([(116, 118), (130, 111), (150, 113), (172, 111), (184, 118), (172, 127), (150, 129), (126, 127)]); c.p(m, "teal"); [c.f(c.L([(x, 112), (x + 4, 120), (x + 1, 128)], 1.3) & m, "teal1") for x in (128, 142, 160, 172)]
    e = c.B([(150, 84), (159, 91), (164, 103), (161, 114), (150, 120), (139, 114), (136, 103), (141, 91)]); c.light(150, 102, 34, ("ember", 4), 3, 60); c.p(e, "bone", light=.1); [c.f(c.E(x, y, r, r * .85) & e, k) for x, y, r, k in ((144, 96, 3, "clay3"), (155, 101, 3.8, "clay4"), (146, 110, 2.8, "clay3"), (153, 91, 2, "clay4"), (158, 111, 2, "clay3"))]
    c.p(c.B([(114, 119), (126, 116), (148, 121), (170, 116), (186, 119), (174, 129), (150, 131), (124, 129)]), "teal", light=.06); [c.l([(114 + dx, 121), (106 + dx, 127)], 2, "teal3") for dx in (0, 5)]; campfire(c, 214, 128, .8)


# ---------- Marlow
def envelope(c, x, y, k=1., rot=0):
    with c.sub(x, y, k, rot=rot):
        c.p(c.R(-30, -19, 30, 19), "bone", rr=2, light=.1); c.f(c.L([(-29, -17), (0, 5), (29, -17)], 1.6, curve=False), "bone2"); c.f(c.L([(-29, 18), (-8, 0)], 1.1), "bone3"); c.f(c.L([(29, 18), (8, 0)], 1.1), "bone3")
        c.p(c.B([(-7, 4), (-4, -3), (3, -4), (8, 2), (5, 9), (-3, 10)]), "blue", light=.05); c.f(c.P([(-4, 6), (-4.6, 0), (-1.8, 2.6), (.4, -1), (2.6, 2.6), (5, 0), (4.4, 6)]), "blue5")


@ev("story_seal_1")
def _(c):  # a letter to his grandfather, never sent
    backdrop_(c, "ice"); c.dark(70, "violet1"); c.grad([("violet", 2), ("pink", 2), ("pink", 3), ("pink", 4)], 0, .34); c.peak(.24, .6, 1.2, .42, [("violet", 2), ("steel", 2)], (("pink", 5), ("steel", 4))); c.f(c.B([(-20, 150), (-10, 82), (90, 76), (250, 84), (260, 150)]), "steel4"); c.f(c.B([(-20, 150), (-10, 96), (100, 88), (250, 98), (260, 150)]), "steel5")
    c.p(c.L([(178, 124), (178, 60)], 7, 6), "fur"); c.p(c.P(smooth([(154, 70), (154, 48), (164, 40)]) + smooth([(194, 40), (204, 48), (204, 70)])), "red", light=-.02); c.f(c.R(161, 52, 197, 55), "red0"); c.p(c.B([(150, 47), (156, 38), (178, 33), (200, 38), (208, 47), (196, 45), (180, 47), (164, 44)]), "white"); [c.f(c.P([(x, 70), (x + 4, 70), (x + 2, 70 + L)]), "blue5") for x, L in ((158, 9), (167, 5), (190, 8), (198, 5))]
    c.p(c.B([(152, 126), (166, 116), (192, 116), (206, 126), (180, 131)]), "white"); lampglow(c, 122, 92, 42); c.spr("seal", 70, 126); envelope(c, 124, 108, .62, -8); snowfall(c, 60, 3)


@ev("story_seal_2")
def _(c):  # the roll of honour, one name scratched out
    backdrop_(c, "cave"); c.grad([("steel", 0), ("steel", 1), ("blue", 1), ("steel", 1)], 0, .9); [pillar(c, x, 9, -4, 120, "steel", 0) for x in (14, 226)]; c.f(c.R(0, 116, W, H), "steel1"); [c.f(c.R(0, y, W, y + 1), "steel0") for y in (116, 124)]
    m = c.P(smooth([(92, 120), (92, 30), (112, 10), (146, 4)]) + smooth([(146, 4), (180, 10), (200, 30), (200, 120)])); c.p(m, "steel", rr=5, light=.06); c.p(c.E(146, 21, 8), "gold", rr=2); c.f(c.P([(142, 24), (141, 18), (144, 20.4), (146, 16.4), (148, 20.4), (151, 18), (150, 24)]), "gold1"); q = random.Random(5)
    for r in range(8):
        for cx in (102, 150):
            y = 38 + r * 9
            if (r, cx) == (4, 150): continue
            x = cx + q.uniform(0, 3)
            while x < cx + 38: L = q.uniform(3, 9); c.f(c.R(x, y, min(x + L, cx + 40), y + 3), "steel1"); c.f(c.R(x, y + 3, min(x + L, cx + 40), y + 4), "steel5"); x += L + 2.4
    c.f(c.R(149, 72, 192, 79), "steel4"); [c.l([(149 + a, 72 + b), (165 + a, 78 + d), (190 - a, 72 + e)], 1.2, "steel1") for a, b, d, e in ((0, 0, 1, 2), (2, 3, -3, 5), (6, 6, -5, 1), (0, 5, 0, 7), (10, 1, 1, 0))]; c.f(c.R(149, 79, 192, 80), "steel5")
    [candle(c, x, y, 1.1) for x, y in ((106, 127), (124, 131), (170, 131), (188, 127))]; c.spr("seal", 48, 129); c.light(170, 76, 26, ("bone", 5), 2, 40)


@ev("story_seal_3")
def _(c):  # he stayed behind to hold a door
    backdrop_(c, "trench"); c.grad([("a6sky", 1), ("a6sky", 0), ("a6near", 0)], 0, 1.01); c.f(c.R(0, 116, W, H), "a6near2"); [c.f(c.R(0, y, W, y + 1), "a6near4") for y in (116, 125)]
    d = c.P(smooth([(140, 118), (140, 40), (158, 12), (186, 2)]) + smooth([(186, 2), (214, 12), (232, 40), (232, 118)])); c.o(d, "a6far0"); c.p(d, "steel", rr=5, light=-.25); [c.f(c.R(141, y, 231, y + 6), "gold2") or c.f(c.R(141, y, 231, y + 1.4), "gold4") for y in (34, 92)]; [c.f(c.E(x, y + 3, 1.4), "gold5") for y in (34, 92) for x in range(148, 230, 13)]
    c.light(140, 74, 72, ("a6glow", 3), 5, 40); c.f(c.P([(138, 118), (138, 44), (146, 24), (141, 46), (141, 118)]), "a6glow5"); [c.f(c.P([(140, y), (70, y - 10 + i * 9), (70, y - 2 + i * 11)]), "a6glow4", 46) for i, y in enumerate((50, 72, 94))]
    ghost(c, "king_of_the_deep", 172, 142, "a6glow3", .72, 205); c.spr("seal", 42, 130); c.specks(34, (("a6glow", 4), ("a6glow", 5)), .1, .9)


@ev("story_seal_4")
def _(c):  # he may put the oath down
    backdrop_(c, "sea"); c.grad([("violet", 3), ("pink", 3), ("pink", 4), ("ember", 4), ("ember", 5)], 0, .5); c.f(c.E(156, 66, 15), "bone5"); c.grad([("pink", 4), ("violet", 3), ("violet", 2), ("blue", 2)], .49, .84); [c.f(c.R(156 - w, y, 156 + w, y + 1), "bone5") for y, w in ((68, 14), (71, 9), (75, 13), (80, 6), (86, 10), (93, 5))]; c.streaks(.5, .8, ("pink", 5), 30)
    c.f(c.B([(-20, 150), (-10, 108), (110, 103), (260, 108), (260, 150)]), "steel5"); c.f(c.B([(-20, 150), (-10, 113), (110, 108), (260, 113), (260, 150)]), "steel4"); c.p(c.B([(150, 124), (154, 108), (172, 103), (198, 105), (208, 124), (180, 129)]), "stone", light=.12)
    c.m("trident", 182, 100, .92, rot=52, shadow=False); c.m("helmet", 176, 92, .72, shadow=False, flip=True); c.spr("seal", 72, 126, anim="blink"); c.m("scroll", 128, 119, .4, rot=-12)


# ---------- Pip
def place(c, x, y, k=1., full=True): c.p(c.E(x, y, 7 * k, 2.6 * k), "clay", rr=1.2); c.f(c.E(x, y - .4 * k, 5 * k, 1.5 * k), "ember3" if full else "clay1"); full and c.d(f"{int(x - 2)},{int(y - 1)} {int(x + 2)},{int(y)}", "fern4")


@ev("story_hyrax_1")
def _(c):  # the count is off by one
    backdrop_(c, "plain"); c.f(c.R(0, 0, W, H), "gold1"); c.grad([("ember", 4), ("ember", 5), ("bone", 5)], 0, .3)
    for i, (y, k) in enumerate(((52, "gold2"), (80, "fur3"), (108, "fur2"))): c.p(c.B([(-20, y + 60), (-20, y + 2), (60, y - 2), (150, y + 3), (260, y - 1), (260, y + 60)]), ("gold", "fur", "clay")[i], rr=5, light=-.02)
    q = random.Random(9)
    for y, n, k in ((53, 15, .3), (81, 12, .4), (108, 9, .52)):
        for i in range(n):
            x = 10 + (W - 14) * i / (n - 1) * .97 if y < 100 else 104 + i * 16
            if (y == 108 and i > 7) or (y == 81 and i < 0): continue
            kin(c, x, y + q.uniform(-1, 1), k * q.uniform(.92, 1.08), q.choice(("fur", "fur", "clay", "stone", "gold")), q.random() < .5)
    c.p(c.R(116, 84, 176, 122), "ash", rr=2, light=.05) if 0 else None
    c.spr("hyrax", 46, 130); c.p(c.P([(78, 116), (100, 112), (102, 131), (80, 134)]), "bone", rr=1.4, light=.1); [c.l([(82 + (j % 5) * 3.4 + (8 if 0 else 0), 118 + (j // 5) * 5), (82.6 + (j % 5) * 3.4, 121 + (j // 5) * 5)], 1, "fur1") for j in range(14)]; c.f(c.ring(96.6, 129, 3, 2.4, 1), "red3")
    for x in (216,): c.f(c.E(x, 124, 13, 4), "clay1"); c.f(c.E(x, 124, 9, 2.6), "clay2")


@ev("story_hyrax_2")
def _(c):  # an empty place, kept
    backdrop_(c, "cave"); c.grad([("fur", 0), ("fur", 1), ("fur", 1), ("fur", 2)], 0, 1.01); c.light(120, 74, 120, ("ember", 2), 5, 38); [c.p(c.L([(x, -4), (x + d, 26), (x + d * 1.6, 50)], 5, 3, 1.4), "fur", light=-.2) for x, d in ((20, 5), (62, -4), (190, 6), (226, -5))]
    for x, y in ((60, 30), (120, 22), (180, 30)): c.l([(x, 0), (x, y - 6)], 1.1, "fur0"); lamp(c, x, y, .8)
    for x, r, f in ((30, "clay", 0), (56, "fur", 0), (82, "stone", 0), (158, "fur", 1), (184, "gold", 1), (210, "fur", 1)): kin(c, x, 92, .72, r, bool(f))
    c.p(c.R(112, 66, 116, 100), "fur", rr=1) ; c.p(c.R(128, 66, 132, 100), "fur", rr=1); c.p(c.R(110, 68, 134, 74), "fur", rr=1.6, light=.1); c.p(c.R(110, 80, 134, 85), "fur", rr=1.6, light=.1); c.light(121, 78, 30, ("ember", 5), 3, 44)
    c.p(c.R(-4, 92, 244, 101), "fur", rr=3, light=.14); [c.f(c.R(0, y, W, y + 1), "fur2") for y in (95, 98)]; c.f(c.R(-4, 101, 244, 104), "fur0")
    for x in (30, 56, 82, 158, 184, 210): place(c, x + (3 if x < 120 else -3), 92, .9)
    place(c, 121, 91, 1.1, False); candle(c, 137, 92, .8); c.p(c.E(104, 90, 3, 2), "red", light=.1)
    c.spr("hyrax", 62, 134); c.m("mushroom", 186, 122, .5); c.m("berry", 164, 124, .42)


@ev("story_hyrax_3")
def _(c):  # Cousin Zero went up first, to hold the star
    backdrop_(c, "void"); c.light(152, 22, 92, ("violet", 3), 5, 40); c.p(c.P(smooth([(60, 140), (92, 116), (122, 108), (150, 104)]) + smooth([(150, 104), (184, 108), (214, 122), (240, 140)])), "night", rr=9, light=.16); c.f(c.P(smooth([(108, 110), (150, 104), (190, 109)]) + [(170, 112), (150, 110), (128, 113)]), "steel5")
    L = Cv(W, H, 146, 16, 1.5); motifs.draw(L, "star"); c.over(L); c.at(0, 0); c.light(146, 18, 48, ("ember", 5), 3, 34); [c.l([(146 + math.cos(a) * 34, 18 + math.sin(a) * 28), (146 + math.cos(a) * 46, 18 + math.sin(a) * 38)], 1.6, "ember5") for a in (.5, 1., 2.1, 2.7, 0, 3.14)]
    c.spr("void_hyrax", 150, 113, anim="blink", shadow=False); c.p(c.P(smooth([(-10, 140), (20, 122), (60, 124), (96, 140)])), "night", light=.2); c.spr("hyrax", 42, 132)


@ev("story_hyrax_4")
def _(c):  # a scarf to bring them
    backdrop_(c, "night"); c.dark(40); c.f(c.B([(-20, 150), (-10, 106), (120, 100), (250, 108), (260, 150)]), "steel3"); c.f(c.B([(-20, 150), (-10, 111), (120, 105), (250, 113), (260, 150)]), "steel5"); c.light(108, 96, 70, ("ember", 3), 4, 30)
    kin(c, 186, 119, .5, "clay", True); kin(c, 206, 124, .62, "fur", True); kin(c, 226, 120, .5, "stone", True); c.spr("hyrax", 58, 128); q = [(86, 96), (104, 108), (126, 104), (146, 112), (160, 122), (176, 124)]
    m = c.L(q, 11); c.o(m, "red0"); c.p(m, "red", light=.05); [c.f(c.L([(x - 1, y - 9), (x + 1, y + 9)], 3) & m, k) for x, y, k in ((96, 103, "bone5"), (112, 107, "gold4"), (128, 104, "bone5"), (144, 111, "teal3"), (160, 122, "bone5"))]; [c.l([(178, 119 + i * 3), (185, 118 + i * 4)], 1.6, "red4") for i in range(4)]
    c.m("wool", 116, 122, .44, r="red"); snowfall(c, 46, 8)


# ---------- Kite
@ev("story_ptero_1")
def _(c):  # somebody recognises their spoon
    backdrop_(c, "beach"); c.dark(30, "violet1"); c.p(c.R(132, 76, 232, 82), "fur", rr=2); c.p(c.R(138, 82, 226, 124), "fur", rr=2, light=-.15); [c.f(c.R(x, 83, x + 1, 124), "fur0") for x in range(152, 226, 14)]; [c.p(c.L([(x, 78), (x, 16)], 3.4), "fur") for x in (136, 228)]; m = c.P([(126, 32), (136, 10), (228, 10), (238, 32)]); c.p(m, "teal", rr=4); [c.f(c.P([(130 + i * 21.6, 32), (137 + i * 18.4, 10), (146 + i * 18.4, 10), (141 + i * 21.6, 32)]), "bone5") for i in range(5)]
    c.m("teapot", 156, 66, .5, shadow=False); c.m("meal", 214, 68, .42, shadow=False); lizard(c, 186, 80, 2.2, "green", True); c.p(c.R(132, 76, 232, 82), "fur", rr=2, light=.1)
    c.spr("ptero", 60, 126); c.light(116, 84, 26, ("bone", 5), 3, 50); c.m("spoon", 116, 84, .8, rot=-20, shadow=False); [c.star(x, y, 2.4, "bone5") for x, y in ((104, 72), (130, 94))]


def chart(c, x0, y0, x1, y1, hole=True, face=None):
    """The family chart: branches, small portraits, and the place where one was."""
    c.p(c.B([(x0, y0 + 2), ((x0 + x1) / 2, y0 - 2), (x1, y0 + 3), (x1 - 2, (y0 + y1) / 2), (x1 + 1, y1 - 2), ((x0 + x1) / 2, y1 + 2), (x0 - 1, y1 - 3), (x0 + 2, (y0 + y1) / 2)]), "bone", rr=4, light=.06); X = (x0 + x1) / 2; w = (x1 - x0) / 2
    T = lambda u, v: (X + u * w, y0 + v * (y1 - y0)); E_ = [((0, .94), (0, .62)), ((0, .66), (-.42, .5)), ((0, .66), (.42, .5)), ((-.42, .52), (-.72, .24)), ((-.42, .52), (-.24, .22)), ((.42, .52), (.24, .22)), ((.42, .52), (.74, .26))]
    for a, b in E_: (ax, ay), (bx, by) = T(*a), T(*b); c.f(c.L([(ax, ay), ((ax * .3 + bx * .7), (ay * .7 + by * .3)), (bx, by)], 2.6, 1.6), "fur2")
    for i, (u, v) in enumerate(((-.72, .22), (-.24, .2), (.24, .2), (-.42, .5), (.42, .5), (0, .74))):
        x, y = T(u, v); c.p(c.E(x, y, 7.4), "gold", rr=1.4); c.f(c.E(x, y, 5.4), "bone5"); k = ("plum3", "teal3", "clay3", "plum4", "violet3", "plum2")[i]; c.f(c.P([(x - 5, y - 4), (x + 1, y - 2), (x + 5, y + 1), (x + 1, y + 2.4), (x - 1, y + 5), (x - 3, y + 1)]) & c.E(x, y, 5.4), k); c.f(c.P([(x + 1.4, y - .6), (x + 5.2, y + 1), (x + 1, y + 2)]) & c.E(x, y, 5.4), "gold3")
    return T(.74, .24)


@ev("story_ptero_2")
def _(c):  # a hole where Kite's branch should be
    backdrop_(c, "cave"); c.dark(60); c.light(158, 56, 100, ("ember", 2), 4, 38); hx, hy = chart(c, 98, 10, 226, 106); h = c.P([(hx - 13, hy - 9), (hx - 4, hy - 13), (hx + 9, hy - 11), (hx + 11, hy + 1), (hx + 6, hy + 12), (hx - 7, hy + 10), (hx - 14, hy + 3)]); c.o(h, "bone1"); c.f(h, "night1"); c.f(h & c.E(hx + 3, hy + 3, 8), "night2"); c.star(hx - 1, hy - 2, 2.6, "bone5"); c.star(hx + 5, hy + 5, 1.6, "night5"); c.l([(hx - 13, hy - 6), (hx - 10, hy + 6)], 1.4, "bone5")
    for x, y in ((99, 13), (224, 13), (99, 103), (224, 104)): c.p(c.E(x, y, 2.6), "gold", light=.1)
    c.f(c.R(0, 116, W, H), "stone0"); c.spr("ptero", 50, 131); candle(c, 118, 126, 1.2); candle(c, 208, 126, 1.2); candle(c, 136, 131, .8)


@ev("story_ptero_3")
def _(c):  # the satchel is a museum
    backdrop_(c, "night"); c.f(c.R(0, 92, W, H), "night0"); c.f(c.E(130, 124, 140, 32), "moss1"); c.light(150, 98, 90, ("ember", 3), 5, 34); m = c.P([(98, 96), (226, 94), (238, 131), (92, 133)]); c.p(m, "red", rr=3, light=-.12); [c.f(c.L([(98 + t * 128, 96 - 2 * t), (92 + t * 146, 133 - 2 * t)], 1.2) & m, "red1") for t in (.2, .4, .6, .8)]; c.f(c.L([(95, 114), (232, 112)], 1.2) & m, "red1")
    for n, x, y, k, r in (("spoon", 112, 103, .5, 30), ("button", 137, 102, .32, 0), ("compass", 162, 100, .42, 0), ("shell", 188, 101, .4, 0), ("bell", 214, 100, .38, 10), ("scarf", 111, 123, .42, 0), ("whistle", 139, 123, .36, 0), ("feather", 164, 121, .46, 60), ("teapot", 191, 119, .44, 0), ("photo", 219, 120, .4, 8)):
        c.m(n, x, y, k, rot=r); c.p(c.R(x + 4, y + 7, x + 12, y + 11), "bone", rr=1, light=.1); c.l([(x + 6, y + 9), (x + 10, y + 9)], 1, "fur2")
    c.spr("ptero", 50, 128, anim="blink"); campfire(c, 24, 131, .5) if 0 else None; lamp(c, 84, 116, .9)


@ev("story_ptero_4")
def _(c):  # gives it all back, one at a time
    backdrop_(c, "dawn"); c.f(c.B([(-20, 150), (-10, 104), (120, 98), (250, 104), (260, 150)]), "violet2"); c.f(c.B([(-20, 150), (-10, 109), (120, 103), (250, 109), (260, 150)]), "moss2"); c.f(c.B([(-20, 150), (-10, 118), (120, 112), (250, 118), (260, 150)]), "moss3")
    for x, y, f in ((226, 116, lambda: penguin(c, 226, 117, .8, "violet")), (200, 119, lambda: lizard(c, 200, 120, 1.5, "teal", True)), (174, 122, lambda: kin(c, 174, 123, .8, "gold", True))): c.ground(x, y + 2, 12); f()
    hermit(c, 144, 128, 1.1, "red", "gold", True); c.spr("ptero", 60, 128, anim="cast"); c.light(112, 100, 26, ("bone", 5), 3, 60); c.m("button", 112, 100, .42, shadow=False); c.m("bell", 226, 84, .3, shadow=False) if 0 else None; c.star(122, 90, 2.6, "bone5"); c.star(102, 111, 2, "bone5")


# ---------- Hilda
@ev("story_mammoth_1")
def _(c):  # a song nobody taught her
    backdrop_(c, "ice"); c.grad([("night", 2), ("night", 3), ("violet", 3), ("pink", 3), ("pink", 4)], 0, .62); c.stars(40, .3); c.peak(.7, .7, 1.3, .44, [("violet", 2), ("violet", 3)], (("pink", 5), ("violet", 4))); c.f(c.B([(-20, 150), (-10, 88), (110, 80), (250, 90), (260, 150)]), "steel4"); c.f(c.B([(-20, 150), (-10, 100), (110, 94), (250, 104), (260, 150)]), "steel5")
    for x, y, w, h in ((134, 96, 13, 34), (160, 92, 12, 40), (188, 94, 14, 36), (214, 101, 15, 42)): stone(c, x, y, w, h, "steel", False, 2); c.p(c.B([(x - w * .4, y - h), (x + w * .1, y - h - 4), (x + w * .5, y - h + 1), (x, y - h + 3)]), "white", light=.1)
    c.spr("mammoth", 64, 128, anim="cast", frame=1); yy = lambda x: 40 + 9 * math.sin(x / 21.)
    for d in (0, 5, 10): c.f(c.L([(x, yy(x) + d) for x in range(106, 238, 8)], 1), "ember5", 120)
    for i, x in enumerate((116, 134, 156, 178, 196, 220)): y = yy(x) + (2, 9, 5, 0, 7, 3)[i]; n = c.E(x, y, 3, 2.3) | c.L([(x + 2.4, y), (x + 2.4, y - 11)], 1.4); n |= c.L([(x + 2.4, y - 11), (x + 7, y - 8)], 1.8) if i % 2 else n; c.o(n, "night0"); c.f(n, "ember5")
    snowfall(c, 40, 5)


@ev("story_mammoth_2")
def _(c):  # the herd's names, all of them
    backdrop_(c, "cave"); c.grad([("stone", 1), ("stone", 2), ("clay", 1), ("stone", 2), ("stone", 1)], 0, 1.01); c.light(150, 62, 110, ("ember", 2), 5, 38); q = random.Random(7)
    for i, (x, y, k) in enumerate(((112, 40, .5), (150, 32, .62), (196, 42, .74), (124, 72, .44), (156, 70, .5), (186, 78, .4), (212, 80, .5), (228, 46, .3))): herd(c, x, y, k, ("clay2", "red2", "clay1", "ember2")[i % 4], "bone4"); [c.l([(x - 10 * k + j * 5, y + 5), (x - 10 * k + j * 5 + q.uniform(-1, 2), y + 9)], 1.2, "bone3") for j in range(q.randint(3, 6))]
    c.f(c.R(0, 116, W, H), "stone0"); c.f(c.E(130, 124, 120, 12), "stone1"); c.spr("mammoth", 56, 130, anim="cast"); lamp(c, 112, 122, 1.1); lamp(c, 220, 124, .8)
    c.f(c.R(132, 94, 170, 95), "bone2", 0)


@ev("story_mammoth_3")
def _(c):  # the day the ice took them
    backdrop_(c, "ice"); c.grad([("steel", 1), ("blue", 1), ("blue", 2), ("blue", 2)], 0, 1.01); m = c.P([(72, 140), (80, 34), (104, 8), (132, 14), (150, -6), (250, -6), (250, 140)]); c.o(m, "blue0"); c.f(m, "blue2"); c.f(m & c.P([(110, -6), (250, -6), (250, 70), (170, 40), (130, 60)]), "blue3")
    for x, y, k, col_ in ((206, 74, .82, "blue2"), (136, 78, .7, "blue2"), (178, 108, 1.3, "blue1"), (222, 114, .8, "blue1"), (116, 112, .56, "blue1")): herd(c, x, y, k, col_, "blue3" if col_ == "blue2" else "blue2")
    for p in ([(84, 40), (100, 62), (92, 96), (104, 124)], [(150, 0), (142, 26), (156, 46), (148, 70)], [(214, 0), (222, 30), (208, 52)], [(238, 60), (226, 84), (240, 110)]): c.f(c.L(p, 1.6, 1, curve=False) & m, "blue5")
    c.f(m & c.P([(84, 34), (106, 10), (96, 60), (82, 90)]), "blue4", 150); c.f(m & c.P([(160, -6), (176, -6), (120, 140), (108, 140)]), "blue5", 44); c.f(m & c.P([(196, -6), (204, -6), (152, 140), (146, 140)]), "blue5", 44)
    c.f(c.B([(-20, 150), (-10, 118), (90, 114), (180, 120), (260, 116), (260, 150)]), "steel4"); c.f(c.B([(-20, 150), (-10, 122), (90, 118), (180, 124), (260, 121), (260, 150)]), "steel5"); c.light(70, 84, 50, ("ember", 3), 3, 22); c.spr("mammoth", 46, 131, anim="blink"); snowfall(c, 80, 6)


@ev("story_mammoth_4")
def _(c):  # the Tortoise Who Remembers asks to share the load
    backdrop_(c, "sunset"); c.f(c.B([(-20, 150), (-10, 104), (120, 98), (250, 104), (260, 150)]), "violet1"); c.f(c.B([(-20, 150), (-10, 111), (120, 106), (250, 111), (260, 150)]), "moss1"); c.ground(176, 126, 50); tortoise(c, 184, 126, .84, True); c.ferns((232, 12), 134, 26); c.spr("mammoth", 60, 129, anim="blink"); c.m("songbook", 122, 121, .42)
    [c.f(c.E(x, y, 1.4), "ember5") for x, y in ((108, 60), (120, 44), (134, 70), (96, 36), (146, 26), (112, 84), (128, 92))]
