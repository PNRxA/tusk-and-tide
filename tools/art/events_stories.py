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
    m &= ~c.E(x - 8.6 * k, y - 5.6 * k * (sq + .1), 2 * k, 1.2 * k)  # the notch, where a claw grew back crooked
    return m


def print_(c, x, y, k, dark, lit, sq=.55): m = toes(c, x, y, k, sq); c.f(toes(c, x + .8, y + 1.4 * k, k, sq), lit); c.f(m, dark)


def snowfall(c, n, seed=1, big=.3, col_="bone5"):
    q = random.Random(seed)
    for _ in range(n): x, y = q.uniform(0, W), q.uniform(0, H); c.f(c.E(x, y, 1.3 if q.random() < big else .7), col_)


def relative(q, k=1., alt=0):
    """One of Pip's thousand: his round head and dark eyes, not his importance. Feet at (0, 0), looking left; three sizes of detail."""
    F = dict(lo=2, amb=.06)
    if k < .4:       # a face in a crowd
        q.part(blob([(-4, -5), (0, -6), (4, -5), (5, 0, 1), (-5, 0, 1)]), "fur", **F); [q.part(ell(a, -12, 1.5, 1.5), "fur", amb=.1) for a in (-4, 4)]
        q.part(ell(0, -8, 5, 4.4), "fur", lo=3, amb=.2); q.stamp(-4, -10, ["kk.kk", "kk.kk"]); q.stamp(-3, -8, [".kk", "www"]); return
    if k < .62:
        q.part(blob([(-6, -8), (0, -9), (6, -8), (7.6, 0, 1), (-7.6, 0, 1)]), "fur", **F); q.mark(ell(-2.4, -2, 3, 5), "bone"); [q.part(ell(a, -19, 2.2, 2.2), "fur", amb=.05) for a in (-5.4, 5.6)]; q.px(5, -20, "pink", 3)
        q.part(ell(0, -13.6, 7.6, 6.4), "fur", lo=3, amb=.2); q.part(ell(-3, -10.6, 3.6, 2.5), "bone", lo=4, line=None, shadow=0)
        q.stamp(-4, -13, ["kk"]); [q.stamp(a, -17, [".k.", "wkk", "kkk", "kkk"] if (alt + 1) % 5 else ["", "", "k.k", ".k."]) for a in (-7, 0)]; return
    q.part(blob([(-8, -13), (0, -15), (8, -13), (12, -5), (11, 0, 1), (-9, 0, 1), (-10, -5)]), "fur", tex=fur(.2, 1, 2), tuft=2, **F); q.mark(ell(-5, -5, 4.4, 8), "bone"); q.part(limb([(5, 0, 2.4), (0, -.6, 2)]), "fur", amb=.1)
    q.part(ell(-10.5, -29, 2.4, 2.6), "fur", amb=-.05); q.part(blob([(4, -34), (9, -33, 1), (9, -29), (13, -26, 1), (11, -22), (13, -16, 1), (6, -14), (2, -22)]), "fur", lo=2, amb=-.05)
    q.part(blob([(-13, -20), (-11, -28), (-4, -33), (5, -32), (11, -25), (10, -17), (3, -12), (-8, -12)]), "fur", tex=fur(.2, 1, 2), tuft=2, tdir=(2, 1), lo=2, amb=.06); q.part(ell(9, -27, 3, 3.2), "fur", amb=.12); q.part(ell(8.8, -26.6, 1.6, 1.8), "pink", hi=3, line=None, shadow=0)
    q.part(blob([(-10, -18), (-6, -24), (-3, -22), (-1, -16), (-7, -14)]), "fur", lo=4, line=None, shadow=0); q.part(ell(-4.6, -15.4, 4, 2.8) | ell(-10, -15.6, 3.4, 2.7), "bone", lo=4); q.stamp(-10, -20, [".kkk", "kkKk", ".kk."]); q.line([(-8, -17), (-8, -15), (-10, -13.6)], "bone", 2); q.line([(-8, -15), (-5, -13.6)], "bone", 2); [q.stamp(a, -13, ["w", "w"]) for a in (-9, -7)]
    if alt == 2: q.stamp(-1, -22, ["k...k", ".kkk."]); q.stamp(-13, -22, ["k..k", ".kk."])
    else: q.stamp(-1, -25, [".kkk.", "kwwkk", "kwwkk", "kkkkk", "kkknk", ".kkk."]); q.stamp(-13, -25, [".kk.", "kwkk", "kwkk", "kkkk", ".kk."])
    q.part(ell(5, -17, 1.8, 1.1), "pink", flat=4, line=None, shadow=0); q.part(limb([(5, -11, 2.4), (2, -7, 2.2), (-3, -8, 2)]), "fur", amb=.14)


def kin(c, x, y, k=1., r="fur", flip=False, alt=0, extra=None):
    c.ground(x, y, 11 * k)
    def draw(q):
        with q.at(dx=30, dy=50): relative(q, k, alt); extra and extra(q)
        if r != "fur": q.ramp[q.ramp == RID["fur"]] = RID[r]
    return c.fig(draw, x, y + (0 if k < .62 else 1), 60, 50, not flip)


def herd(c, x, y, k, col_, tusk=None, flip=False, calf=False):
    """A mammoth a long way off."""
    with c.sub(x, y, k, flip=flip):
        c.f(c.B([(-27, -8), (-25, -28), (-12, -36), (2, -33), (10, -26), (12, -8)]), col_); c.f(c.B([(4, -22), (5, -38), (14, -45), (23, -39), (25, -27), (17, -19)]), col_); [c.f(c.R(a, -12, a + 8, 0), col_) for a in (-26, -14, 3)]; c.f(c.L([(21, -30), (27, -18), (25, -7), (29, -3)], 7, 5, 3), col_); c.f(c.P([(-26, -14), (12, -14), (9, -5), (4, -9), (-1, -4), (-7, -9), (-13, -4), (-19, -8), (-25, -3)]), col_)
        if tusk: c.f(c.L([(21, -22), (28, -13), (37, -14), (40, -21)], 3, 2.6, 1), tusk)


def lampglow(c, x, y, r=46, R="ember"): c.light(x, y, r, (R, 3), 4, 34)


# ---------- small people
def bird(c, x, y, k=1., flip=False, up=False):
    """Small, brown, on duty until four."""
    with c.sub(x, y, k, flip=flip):
        c.p(c.P([(-5, -5), (-12, -8), (-11, -4), (-5, -2)]), "fur", light=-.05); c.p(c.B([(-7, -4), (-4, -9), (3, -10), (7, -5), (5, -.6), (-3, 0)]), "fur"); c.p(c.E(5, -10.4, 4.2), "fur", light=.08); c.f(c.E(4, -3, 3, 2.4), "bone4"); c.p(c.P([(8.4, -11.6), (12.6, -10), (8.4, -8.8)]), "gold"); c.f(c.E(6.4, -11.2, 1.1), "bone0"); c.dot(6, -11.6, tone("bone", 5)); c.f(c.L([(-4, -6), (0, -4), (3, -5)], 1.2), "fur1")


def mouse(c, x, y, k=1., R="stone", flip=False, hat=None, sing=False):
    with c.sub(x, y, k, flip=flip):
        c.f(c.L([(-5, -2), (-10, -1), (-12, -4)], 1.2, .8), "pink3"); c.p(c.B([(-5, 0), (-6, -6), (-2, -11), (3, -11), (6, -5), (5, 0)]), R); c.f(c.E(1.6, -4, 2.8, 3.2), "bone4"); c.p(c.E(-3.4, -17, 3.4), R, light=.1); c.f(c.E(-3.2, -16.6, 1.9), "pink4"); c.p(c.B([(-4, -11), (-4, -15.4), (0, -17.6), (5, -16), (9, -12.4), (5, -10), (0, -9.6)]), R, light=.08); c.f(c.E(9, -12.6, 1.2), "pink3"); c.f(c.E(4, -14, 1.1, 1.4), "bone0"); c.p(c.E(1, -18, 3), R, light=.1)
        if sing: c.f(c.E(5.6, -10.8, 1.5, 1.5), "red1")
        if hat: c.p(c.P(smooth([(-5, -17), (-3, -22), (2, -23.6)]) + smooth([(2, -23.6), (6, -21), (7, -16)])), hat); c.p(c.E(2, -24, 1.8), "ivory"); c.f(c.L([(-5, -17), (7, -16)], 2), hat + "4")


def goose(c, x, y, k=1., R="white"):
    if k < .56: z = k / .4; return [c.f(c.E(x + 3 * z, y - 2 * z, 4 * z, 1.9 * z), R + "3"), c.f(c.E(x + 3 * z, y - 2.6 * z, 3.6 * z, 1.5 * z), R + "5"), c.f(c.L([(x - z, y - 2.6 * z), (x - 1.4 * z, y - 7.4 * z)], 1.4), R + "5"), c.dot(x - 2.8 * z, y - 7.6 * z, tone("ember", 4))]
    with c.sub(x, y, k):
        [c.f(c.L([(a, 0), (a, 4)], 1.1), "ember3") for a in (0, 4)]; c.p(c.B([(-5, -4), (-2, -8), (7, -8), (14, -7), (9, -.6), (0, 0)]), R); c.p(c.L([(-3, -5), (-5, -11), (-4, -18)], 3.4, 2.6), R, light=.08); c.p(c.E(-4.6, -19, 2.7, 2.4), R, light=.12); c.f(c.P([(-6.6, -20.4), (-10.6, -20.6), (-6.4, -17.8)]), "ember4"); c.f(c.E(-5, -19.6, .7), "bone0"); c.f(c.L([(3, -4), (8, -4)], 1), "white3")


def arm(c, pts, R, w=11, cuff=None, k=0):
    """Somebody's arm reaching in from the edge of the picture."""
    m = c.L(pts, w, w * .8); c.p(m, R, rr=4); (x, y), (x2, y2) = pts[-1], pts[-2]; L = math.hypot(x - x2, y - y2) or 1; dx, dy = (x - x2) / L, (y - y2) / L; c.p(c.E(x + dx * 2, y + dy * 2, w * .56), R, light=.08)
    if cuff: c.p(c.L([(x - dx * 9 - dy * w * .5, y - dy * 9 + dx * w * .5), (x - dx * 9 + dy * w * .5, y - dy * 9 - dx * w * .5)], 5), cuff, light=.08)


def rain(c, n=80, seed=1, a=120):
    q = random.Random(seed)
    for _ in range(n): x, y = q.uniform(-10, W + 10), q.uniform(-6, H); c.f(c.L([(x, y), (x - 2.4, y + 8)], 1), "blue5", a)


def night_floor(c, y=104, R="night"): c.f(c.B([(-20, 150), (-10, y), (110, y - 4), (260, y), (260, 150)]), R + "0"); c.f(c.B([(-20, 150), (-10, y + 5), (110, y + 1), (260, y + 5), (260, 150)]), R + "1")


# ---------- Rexa
@ev("story_dino_1")
def _(c):  # a stream over grey rock, a footprint under the water, and hers beside it
    backdrop_(c, "plain"); c.grad([("blue", 3), ("blue", 4), ("blue", 5), ("bone", 5)], 0, .5); c.p(c.P(smooth([(90, 96), (130, 50), (176, 22), (250, 6)]) + [(250, 110), (90, 110)]), "moss", rr=10, light=-.05); c.p(c.P(smooth([(150, 92), (166, 56), (196, 38), (250, 32)]) + [(250, 100), (150, 100)]), "stone", rr=7)
    c.f(c.P([(196, 82), (199, 62), (204, 52), (207, 64), (213, 82)]), "stone0"); c.f(c.P([(200, 82), (202, 66), (204, 60), (206, 70), (208, 82)]), "night0")  # the crack that would take one arm
    c.f(c.B([(-20, 150), (-10, 90), (90, 84), (180, 82), (260, 86), (260, 150)]), "stone3"); c.f(c.B([(-20, 150), (-10, 96), (90, 90), (180, 86), (260, 92), (260, 150)]), "stone4"); q = random.Random(8)
    w = c.P(smooth([(198, 80), (176, 90), (136, 96), (92, 106), (66, 140)]) + smooth([(236, 140), (226, 116), (232, 100), (212, 80)])); c.o(w, "stone1"); c.f(w, "teal2"); c.f(w & c.B([(80, 140), (106, 110), (150, 100), (200, 88), (222, 104), (214, 140)]), "teal3")
    for _ in range(26): x, y = q.uniform(80, 226), q.uniform(92, 134); c.f(c.E(x, y, q.uniform(1.6, 4), 1.2) & w, q.choice(("teal2", "stone3", "teal4")))
    for x, y, k in ((197, 89, .28), (186, 96, .44), (166, 106, .7)): c.f(toes(c, x + .6, y + 1, k) & w, "teal4"); c.f(toes(c, x, y, k) & w, "teal0")
    c.f(toes(c, 137, 121, 1.2) & w, "teal4"); c.f(toes(c, 136, 119.4, 1.2) & w, "teal0"); c.f(toes(c, 136.6, 120.2, .86) & w, "teal1")
    for x, y, L in ((112, 104, 16), (150, 114, 18), (170, 128, 22), (100, 130, 12), (190, 104, 12), (206, 120, 10)): c.f(c.R(x, y, x + L, y + 1) & w, "teal5")
    c.gear(pin, 6, 105, 84, k=.9, shadow=15); c.gear(colander, 34, 110, 176, cx=32, cy=14, args=(None,))  # she was washing her face
    c.who("dino", 88, 127, empty="hand", bare=True, nod=9, mood="soft", hand=(2, 54, 0)); k = c.B([(100, 124), (112, 122.6), (124, 125), (120, 130), (104, 130)]); c.f(k, "teal3", 150); [c.f(c.ring(111, 126, a, a * .28, 1.1) & (w | k), "teal5") for a in (12, 18)]; c.ferns((4,), 134, 20)


@ev("story_dino_2")
def _(c):  # a nest as wide as a cart, laid with the stalks outward, and a very small person on duty
    backdrop_(c, "cave"); c.dark(90); c.f(c.P(smooth([(150, -5), (188, 16), (206, 40), (250, 52)]) + [(250, -5)]), "night2"); [c.star(x, y, 1.6, "bone5") for x, y in ((214, 14), (232, 30), (200, 6), (226, 8))]; c.p(c.P(smooth([(-5, 30), (60, 20), (130, 26), (176, 14), (212, 46), (250, 58)]) + [(250, 48)] + smooth([(250, 48), (206, 30), (184, -8)]) + [(-5, -8)]), "stone", rr=6, light=-.2)
    c.f(c.B([(-20, 145), (-10, 106), (110, 100), (250, 108), (260, 150)]), "stone1"); c.light(150, 98, 84, ("ember", 2), 4, 26); q = random.Random(6)
    for i in range(46):  # stalks turned outward
        a = math.pi * 2 * i / 46 + q.uniform(-.05, .05); x, y = 150 + 66 * math.cos(a), 106 + 21 * math.sin(a); L = q.uniform(12, 18); c.l([(x, y), (x + L * math.cos(a), y + L * .42 * math.sin(a))], 1.6, q.choice(("fern2", "fern1", "moss3")))
    m = c.E(150, 105, 72, 23); c.p(m, "fern", rr=5, light=-.05); c.f(c.E(150, 102, 61, 17), "fern0"); c.f(c.E(150, 103, 58, 15), "fur1"); q = random.Random(2)
    for i in range(60): a = q.uniform(0, 6.3); r = q.uniform(.83, 1.03); x, y = 150 + 68 * r * math.cos(a), 104.6 + 20.4 * r * math.sin(a); c.l([(x - 4, y - q.uniform(-1.6, 1.6)), (x + 4, y)], 1.2, q.choice(("fern3", "fern2", "fern1", "moss4")))
    for x, y, a, b in ((124, 100, 24, 8), (172, 100, 19, 7)): c.f(c.E(x, y, a, b), "fur0"); c.f(c.E(x, y + 1.6, a - 2, b - 2), "fur2"); c.f(c.E(x, y + 2.8, a - 7, b - 4), "fur3")
    c.f(c.E(149, 111, 7, 4), "fur0"); c.f(c.E(149, 112, 5.4, 2.8), "fur3")  # the third one is round, and no bigger than a melon
    c.gear(pin, 8, 118, 82, shadow=18); c.who("dino", 60, 127, empty="hand", mood="soft", nod=8, rot=-6, hand=(-13, 47, 0)); bird(c, 176, 102, 1., True); c.frond(166, 92, 16, 200, ("fern", 2), ("fern", 4)); c.light(176, 94, 18, ("ember", 5), 2, 34)


@ev("story_dino_3")
def _(c):  # stone before there was a stream
    backdrop_(c, "sunset"); g = c.P(smooth([(-5, 102), (70, 88), (150, 62), (250, 40)]) + [(250, 140), (-5, 140)]); c.p(g, "clay", rr=12, light=-.02)
    for p in ([(-5, 118), (80, 104), (160, 82), (250, 62)], [(20, 140), (110, 122), (190, 104), (250, 92)], [(150, 140), (210, 128), (250, 120)]): c.f(c.L(p, 1.2) & g, "clay1")
    def pr(x, y, k, sq=.6): c.f(toes(c, x + 1, y + 1.8, k, sq) & g, "clay4"); c.f(toes(c, x, y, k, sq) & g, "clay0"); c.f(toes(c, x + .7, y + 1.2, k * .78, sq) & g, "clay1")
    for x, y, k in ((126, 118, 1.45), (164, 97, 1.12), (190, 82, .86)): pr(x, y, k)
    pr(214, 68, .72); pr(228, 66, .72)  # side by side, where she turned right round
    for x, y in ((150, 122), (168, 112), (182, 98), (196, 90), (208, 78)): pr(x, y, .44)  # hers, close in
    for x, y in ((92, 128), (112, 104), (140, 92), (152, 76), (176, 70), (170, 58)): pr(x, y, .38)  # his, all over the place
    c.light(128, 112, 24, ("ember", 5), 2, 22); c.who("dino", 74, 129, empty="hand", mood="soft", nod=13, hand=(1, 54, 0)); c.gear(pin, 24, 131, 84, k=.9, shadow=15)


@ev("story_dino_4")
def _(c):  # there were only the two rules
    backdrop_(c, "night"); night_floor(c, 102); c.light(136, 108, 92, ("ember", 2), 5, 34); c.gear(colander, 34, 106, 4, cx=32, cy=14, args=(None,), shadow=20)
    c.who("dino", 74, 133, bare=True, empty=True, pose="lie", mood="soft", nod=-2); c.gear(lid, 26, 124, args=(0, 0), shadow=10)
    for a in range(-170, 11, 18): t = math.radians(a); c.l([(146 + 10 * math.cos(t), 122 + 3 * math.sin(t)), (146 + 25 * math.cos(t), 122 + 9 * math.sin(t))], 1.8, "fern2")
    for x, d in ((132, -150), (140, -128), (152, -52), (160, -30)): c.frond(x, 124, 15, d, ("fern", 1), ("fern", 3))
    e = c.B([(146, 92), (155, 97), (159, 108), (156, 119), (146, 124), (136, 119), (133, 108), (137, 97)]); c.light(146, 106, 28, ("ember", 4), 3, 40); c.p(e, "stone", light=.22); [c.f(c.E(x, y, 2.6, 4) & e, "bone5") for x, y in ((139, 107), (153, 107))]; [c.f(c.E(x, y, 1) & e, "stone2") for x, y in ((146, 101), (143, 115), (150, 113), (149, 97))]
    for a in range(20, 175, 14): t = math.radians(a); c.l([(146 + 11 * math.cos(t), 119 + 3 * math.sin(t)), (146 + 27 * math.cos(t), 121 + 9 * math.sin(t))], 1.8, "fern3" if a % 3 else "fern2")
    bird(c, 146, 94, 1., True); campfire(c, 208, 126, .72)


# ---------- Marlow
def envelope(c, x, y, k=1., rot=0):
    with c.sub(x, y, k, rot=rot):
        c.p(c.R(-30, -19, 30, 19), "bone", rr=2, light=.1); c.f(c.L([(-29, -17), (0, 5), (29, -17)], 1.6, curve=False), "bone2"); c.f(c.L([(-29, 18), (-8, 0)], 1.1), "bone3"); c.f(c.L([(29, 18), (8, 0)], 1.1), "bone3")
        c.p(c.B([(-7, 4), (-4, -3), (3, -4), (8, 2), (5, 9), (-3, 10)]), "blue", light=.05); c.f(c.P([(-4, 6), (-4.6, 0), (-1.8, 2.6), (.4, -1), (2.6, 2.6), (5, 0), (4.4, 6)]), "blue5")


def pelican(c, x, y, k=1., flip=True):
    with c.sub(x, y, k, flip=flip):
        c.p(c.B([(-16, 0), (-18, -18), (-8, -30), (6, -28), (13, -12), (12, 0)]), "white"); c.p(c.L([(0, -24), (-3, -38), (2, -48)], 9, 8), "white", light=.06); c.p(c.B([(-5, -48), (-2, -58), (6, -60), (11, -54), (8, -46), (0, -44)]), "white", light=.1); c.p(c.P(smooth([(8, -51), (20, -46), (35, -42)]) + smooth([(35, -42), (26, -33), (14, -34), (6, -45)])), "ember", light=-.02); c.p(c.P([(8, -54), (36, -44), (35, -41), (7, -49)]), "gold"); c.f(c.E(5, -53, 2.1), "bone0"); c.dot(4.6, -53.8, tone("bone", 5)); c.l([(1, -54), (5, -57), (9, -54)], 1.1, "steel1")
        c.p(c.P([(-7, -58), (7, -62), (12, -57), (-6, -54)]), "blue"); c.p(c.P([(6, -59), (15, -57), (8, -55.6)]), "blue", light=-.2); c.f(c.E(1, -58, 1.4), "gold5"); c.p(c.P(smooth([(-14, -20), (-20, -8), (-8, -4), (2, -12), (-4, -22)])), "white", light=-.12)


@ev("story_seal_1")
def _(c):  # LOST POST, sorted by dampness
    backdrop_(c, "cave"); c.f(c.R(0, 0, W, H), "fur0"); c.grad([("fur", 1), ("fur", 1), ("fur", 2)], 0, 1.01); q = random.Random(12)
    c.p(c.R(82, 8, 236, 92), "fur", rr=3, light=-.12)
    for r in range(4):
        for i in range(8):
            x, y = 87 + i * 18.4, 13 + r * 19.6; c.f(c.R(x, y, x + 15.4, y + 15.6), "fur0"); n = q.choice((2, 3, 3, 4))
            if (r, i) == (3, 7): n = 0
            for j in range(n): h = 13 - q.uniform(0, 4); xx = x + 1 + j * 3.4; c.f(c.P([(xx, y + 15.6), (xx + q.uniform(-1, 1), y + 15.6 - h), (xx + 2.6, y + 15.6 - h), (xx + 2.8, y + 15.6)]), q.choice(("bone4", "bone3", "blue5", "ivory4", "teal5", "bone2")))
            if q.random() < .3: c.f(c.E(x + q.uniform(3, 13), y + 18, 1, 1.6), "blue4")
    c.p(c.P(smooth([(-5, -5), (40, 6), (66, -5)]) + smooth([(60, 20), (22, 34), (12, 80), (-5, 100)])), "fur", light=-.05, rr=8); [c.l(p, 1.2, "fur1") for p in ([(-2, 40), (14, 20), (44, 8)], [(-2, 70), (6, 40), (22, 22)])]
    pelican(c, 194, 100, 1.05); c.f(c.R(0, 116, W, H), "fur1"); [c.f(c.R(0, y, W, y + 1), "fur0") for y in (118, 127)]
    c.p(c.R(112, 98, 240, 104), "fur", rr=2, light=.2); c.p(c.R(118, 104, 240, 135), "fur", rr=2, light=.02); [c.f(c.R(x, 105, x + 1, 135), "fur1") for x in range(134, 240, 18)]; lamp(c, 98, 22, 1.); c.l([(98, 0), (98, 16)], 1.2, "fur0")
    c.light(142, 86, 30, ("bone", 5), 2, 40); envelope(c, 142, 87, .56, -4); c.p(c.R(222, 90, 228, 98), "clay", rr=1); c.f(c.R(221, 88, 229, 90), "red4")
    c.ground(64, 131, 34); c.p(c.R(38, 115, 88, 131), "gold", rr=2, light=-.12); c.f(c.R(38, 122, 88, 123.4), "fur1"); c.f(c.R(60, 115, 61.6, 131), "fur1"); c.f(c.P([(68, 125), (83, 125), (83, 130), (68, 130)]), "bone4"); [c.f(c.R(70, y, 70 + w, y + 1), "fur1") for y, w in ((126, 10), (128, 7))]  # what he is standing on
    c.who("seal", 63, 116, empty="hand", nod=-3, mood="soft", hand=(-15, 43, 0), shadow=False); c.gear(herring, 13, 107, 170)


@ev("story_seal_2")
def _(c):  # one name on it, and somebody comes up every spring
    backdrop_(c, "ice"); c.f(c.B([(-20, 150), (-10, 104), (110, 98), (250, 104), (260, 150)]), "steel4"); c.f(c.B([(-20, 150), (-10, 110), (110, 104), (250, 110), (260, 150)]), "steel5")
    m = c.P([(106, 114), (108, -6), (232, -6), (234, 114)]); c.p(m, "steel", rr=5, light=-.02); c.f(m & c.P([(112, 114), (150, -6), (166, -6), (128, 114)]), "steel4"); c.f(m & c.P([(136, 114), (174, -6), (180, -6), (142, 114)]), "steel4"); c.p(c.R(100, 110, 240, 120), "steel", rr=2, light=-.12)
    for i in range(22): a = i * math.pi * 2 / 22; c.p(c.E(170 + 17 * math.cos(a), 26 + 17 * math.sin(a), 4.6, 2.4, math.degrees(a) + 60), "steel", light=.12, rr=1)
    c.f(c.R(138, 60, 204, 74), "steel2"); c.f(c.R(138, 74, 204, 75), "steel5"); q = random.Random(4)
    for i in range(26): x, y = q.uniform(139, 196), q.uniform(61, 72); c.l([(x, y), (x + q.uniform(4, 9), y + q.uniform(-5, 5))], 1, q.choice(("steel5", "steel0", "steel4")))
    x = 150
    for w in (2, 5, 3, 3, 0, 3, 4, 4, 0, 2, 5, 4, 3): c.f(c.R(x, 81, x + w - 1, 84), "steel1") if w else None; x += w + 1
    c.light(172, 74, 38, ("bone", 5), 3, 34); c.gear(herring, 14, 122, -8); c.f(c.E(14, 126, 9, 4), "steel5"); c.gear(saucepan, 92, 118, 184, cx=32, cy=16, args=(None,), shadow=20); c.who("seal", 50, 128, bare=True, empty="hand", mood="soft", nod=-9, hand=(3, 53, 0))
    with c.sub(196, 120, 1.): c.p(c.P(smooth([(-13, 0), (-7, -11), (0, -16)]) + smooth([(0, -16), (7, -11), (13, 0)])), "gold", rr=3); [c.l([(a * .3, -13), (a, -1)], 1, "gold1") for a in (-8, -3, 3, 8)]; c.p(c.E(-6, 1, 5, 3), "clay", light=.2); [c.f(c.E(a, -.4, 1), "bone0") for a in (-8, -4.6)]
    c.p(c.L([(172, 118), (184, 110)], 2.4), "steel", light=.2); c.p(c.L([(182, 111), (187, 108)], 4), "fur"); c.p(c.E(132, 122, 11, 3.4), "steel", light=.2); c.p(c.B([(123, 120), (125, 114), (132, 112), (139, 114), (141, 120), (132, 122)]), "gold"); [c.l([(128 + a, 114), (127 + a, 118)], 1, "gold1") for a in (0, 4, 8)]; c.l([(144, 122), (156, 118)], 1.3, "steel1"); snowfall(c, 36, 5)


@ev("story_seal_3")
def _(c):  # LOG OF THE GATE. The King, commanding. Also the King, holding.
    backdrop_(c, "deep"); c.grad([("a6sky", 2), ("a6sky", 1), ("a6sky", 0), ("a6near", 0), ("a6near", 0)], .36, 1.01); c.f(c.R(0, 0, W, 50), "night0"); c.light(160, 34, 70, ("blue", 4), 5, 26); c.f(c.P([(146, -4), (158, 18), (150, 50), (172, 50), (168, 20), (166, -4)]), "blue4", 120)
    for p in ([(-5, -5), (118, -5), (92, 18), (74, 40), (60, 52), (34, 150), (-5, 150)], [(250, -5), (202, -5), (212, 24), (204, 56), (212, 100), (206, 150), (250, 150)]): c.p(c.P(p), "stone", rr=7, light=-.32)
    c.p(c.P(smooth([(-5, 58), (40, 53), (96, 55), (112, 62)]) + smooth([(108, 70), (90, 84), (60, 120), (50, 150)]) + [(-5, 150)]), "stone", rr=6, light=-.2); [c.f(c.R(a, y, b, y + 1), "teal4") for a, b, y in ((112, 214, 50), (118, 146, 53), (170, 204, 54))]; c.f(c.R(108, 51, 212, 52), "teal2")
    c.f(c.E(158, 140, 46, 16), "a6glow1", 130); c.f(c.E(158, 140, 28, 10), "a6glow2", 130)  # a long way down there is a door, and it is still shut
    for y in range(56, 135, 4): c.f(c.E(158 + math.sin(y * .05) * 2, y, 1.7 if y % 8 else 1.1, 2.3), "steel3" if y < 96 else "steel2"); c.f(c.E(158 + math.sin(y * .05) * 2, y, .5, .9), "a6near0")
    for i, y in enumerate((64, 82, 100, 117)):
        with c.sub(158 + (3 if i % 2 else -3), y, 1 - i * .09, rot=(5, -7, 6, -4)[i]): c.p(c.R(-15, -1, 15, 13), "ash" if i > 1 else "stone", rr=1.4, light=-.05 * i); [c.f(c.R(-12, 2 + r * 3, -12 + w, 3 + r * 3), "bone4" if i < 2 else "bone2") for r, w in enumerate(((22, 18, 23), (20, 24, 12), (15, 21, 9), (0, 0, 0))[i])]; i == 3 and [c.f(c.R(a, 3, a + 1, 10), "bone2") for a in range(-12, 13, 3)]
    b = c.B([(143, 52), (146, 30), (152, 20), (164, 20), (170, 30), (173, 52)]); c.p(b, "bone", light=-.1); c.f(b & c.R(130, 30, 180, 38), "red2"); c.f(b & c.R(156, 30, 180, 38), "red1"); c.f(b & c.R(130, 45, 180, 53), "red2"); c.p(c.L([(158, 20), (158, 10)], 3), "steel"); c.p(c.E(158, 8, 3.6), "gold"); c.f(c.R(128, 50, 190, 53), "teal3"); c.f(c.R(134, 50, 182, 51), "teal5")
    c.gear(saucepan, 27, 47, 184, cx=32, cy=16, args=(None,)); c.who("seal", 60, 64, bare=True, empty="hand", mood="soft", nod=10, hand=(-5, 50, 0), shadow=False)
    with c.sub(98, 46, 1., rot=-5): c.p(c.R(-11, -10, 11, 9), "stone", rr=1.4, light=.12); [c.f(c.R(-8, a, -8 + w, a + 1), "bone5") for a, w in ((-7, 15), (-4, 12), (-1, 16), (2, 9))]
    c.specks(16, (("a6glow", 4), ("a6glow", 3)), .5, .95)


@ev("story_seal_4")
def _(c):  # I shall say when
    backdrop_(c, "cave"); c.grad([("fur", 0), ("fur", 1), ("fur", 1), ("fur", 2)], 0, 1.01); [c.f(c.R(0, y, W, y + 1), "fur0") for y in range(12, 108, 13)]; c.f(c.R(0, 108, W, H), "fur1"); [c.f(c.L([(x, 108), (x + (x - 120) * .3, 135)], 1), "fur0") for x in range(0, 241, 26)]
    d = c.P([(-4, 6), (44, 12), (44, 114), (-4, 124)]); c.p(d, "fur", rr=2, light=.02); [c.f(c.P([(-4, a), (44, b), (44, b + 6), (-4, a + 7)]), "fur1") for a, b in ((22, 26), (94, 88))]; [c.f(c.R(x, 8, x + 1, 120), "fur0") for x in (8, 20, 32)]; c.f(c.R(44, 10, 46, 114), "blue5"); [c.f(c.E(47 + a, y, 1.2), "bone5") for a, y in ((2, 22), (6, 40), (3, 60), (8, 78), (4, 98), (11, 30), (14, 108))]
    c.f(c.P([(200, 40), (228, 36), (228, 112), (200, 108)]), "gold4"); c.f(c.P([(204, 44), (228, 40), (228, 110), (204, 106)]), "ember5"); c.f(c.P([(204, 84), (228, 80), (228, 110), (204, 106)]), "bone5"); c.light(212, 86, 80, ("ember", 4), 4, 32); lamp(c, 140, 28, .9); c.l([(140, 0), (140, 22)], 1.1, "fur0")
    c.p(c.R(102, 86, 194, 94), "bone", rr=2, light=-.1); q = random.Random(3)
    for i in range(8): x = 110 + i * 10.6; mouse(c, x, 97, .86, ("gold", "clay", "fur")[i % 3], flip=i % 2 == 1)
    c.p(c.P(smooth([(100, 92), (120, 88), (150, 90), (180, 88), (197, 92)]) + [(198, 108), (99, 108)]), "red", rr=3); [c.f(c.P([(104 + i * 16, 90), (111 + i * 16, 90), (110 + i * 16, 108), (102 + i * 16, 108)]), "ember3") for i in range(6)]
    def letter(q): q.part(poly([(37, 32), (50, 34.4), (48.6, 43), (36, 41)]), "bone", con=.8, amb=.15); q.line([(37, 33), (42.6, 38), (49, 35)], "bone", 2); q.part(ell(43, 38.4, 1.4), "blue", flat=3, line=None, shadow=0)
    c.gear(herring, 44, 131, -88, shadow=20); c.who("seal", 75, 131, right=False, empty="hand", anim="blink", nod=3, rot=-7, hand=(-1, 38, 0), extra=letter); mouse(c, 134, 130, 1.05, "gold", flip=True, hat="teal"); c.f(c.E(134, 104.6, 5, 1.6), "bone5"); c.p(c.E(122, 121, 4.4, 3), "gold", light=.12); c.f(c.R(119, 121, 126, 123), "bone5")


# ---------- Pip
def place(c, x, y, k=1., full=True): c.p(c.E(x, y, 7 * k, 2.6 * k), "clay", rr=1.2); c.f(c.E(x, y - .4 * k, 5 * k, 1.5 * k), "ember3" if full else "clay1"); full and c.d(f"{int(x - 2)},{int(y - 1)} {int(x + 2)},{int(y)}", "fern4")


@ev("story_hyrax_1")
def _(c):  # by height, which has caused ill feeling
    backdrop_(c, "plain"); c.grad([("blue", 4), ("blue", 5), ("bone", 5)], 0, .4); r = c.P(smooth([(-6, 62), (20, 38), (80, 30), (138, 34), (172, 56), (186, 100)]) + [(190, 128), (-6, 128)]); c.p(r, "clay", rr=8, light=.05)
    for y in (56, 78, 100): c.f(c.L([(-6, y + 3), (90, y), (184, y + 4)], 2.2) & r, "clay1")
    q = random.Random(9)
    for y, n, k, x0, x1 in ((37, 9, .3, 34, 142), (55, 11, .36, 10, 158), (77, 10, .44, 8, 166), (100, 8, .54, 70, 172)):
        for i in range(n): x = x0 + (x1 - x0) * i / (n - 1); kin(c, x, y + q.uniform(-1, 1) + 2, k, q.choice(("fur", "fur", "gold", "stone", "russet")), q.random() < .3, i)
    c.f(c.B([(-20, 150), (-10, 122), (110, 114), (250, 118), (260, 150)]), "moss2"); c.f(c.B([(-20, 150), (-10, 126), (110, 119), (250, 122), (260, 150)]), "moss3")
    c.who("hyrax", 46, 130, mood="laugh"); kin(c, 108, 129, .92, "stone"); [(c.p(c.L([(a, b), (a + 8, b - 1)], 1.3), "gold", light=.2), c.dot(a - .5, b, tone("pink", 4)), c.dot(a + 8.6, b - 1.2, tone("bone", 0))) for a, b in ((93, 107), (113, 102))]; 
    with c.sub(8, 0): c.p(c.P([(104, 118), (118, 114), (119, 127), (105, 131)]), "red", rr=1); c.f(c.P([(106, 118), (117, 115), (118, 126), (107, 129)]), "bone5"); [c.l([(108, 121 + i * 2.6), (115, 119 + i * 2.6)], 1, "bone2") for i in range(3)]
    for a, b in (((192, 74), (184, 132)), ((206, 74), (212, 133))): c.p(c.L([a, b], 2.6), "fur")
    c.p(c.P([(178, 64), (214, 60), (216, 100), (180, 104)]), "bone", rr=1.4, light=.12); c.f(c.P([(181, 85), (213, 81), (214, 98), (183, 101)]), "clay3"); c.f(c.P([(181, 67), (212, 63), (213, 82), (181, 86)]), "blue5"); [c.f(c.E(186 + i * 5, y - i * .5, 1.6), "fur3" if i % 2 else "fur2") for y in (80, 86, 93) for i in range(6)]
    lizard(c, 226, 130, 1.55, "teal", True); c.p(c.E(222, 98, 8, 3, -10), "plum"); c.p(c.L([(218, 112), (208, 104)], 2), "fur"); c.f(c.E(207, 103, 2), "red4")


@ev("story_hyrax_2")
def _(c):  # they keep a place for the elephants
    backdrop_(c, "night"); night_floor(c, 88, "moss"); c.light(134, 96, 110, ("ember", 2), 5, 36); q = random.Random(5)
    for i in range(12): kin(c, 12 + i * 14.6, 84 + (i % 2), .46, q.choice(("fur", "stone", "gold", "russet", "fur")), q.random() < .3, i)
    m = c.P([(-6, 88), (206, 88), (222, 112), (-6, 112)]); c.o(m, "red0"); c.f(m, "bone5"); [c.f(c.P([(x, 88), (x + 7, 88), (x + 7 + (x - 100) * .07, 112), (x + (x - 100) * .07, 112)]) & m, "red4", 150) for x in range(-6, 206, 15)]; [c.f(c.R(-6, y, 230, y + 3) & m, "red4", 150) for y in (92, 102)]
    for x, y in ((20, 94), (50, 97), (80, 94), (112, 97)): place(c, x, y, .9)
    c.m("berry", 34, 101, .36); c.m("mushroom", 96, 102, .36); c.m("teapot", 66, 102, .34); candle(c, 126, 106, .8); candle(c, 8, 105, .8)
    for i, x in enumerate((10, 38, 66)): kin(c, x, 131, .82, ("stone", "gold", "russet", "fur")[i], i > 1, 2 * (i == 1))
    c.p(c.B([(178, 127), (182, 120), (196, 118), (208, 121), (210, 128), (194, 132)]), "plum", light=.05); c.light(196, 96, 34, ("ember", 5), 3, 52)
    def shawl(q): q.part(blob([(-9, -13), (0, -11), (10, -14), (14, -3), (8, -5), (1, -3, 1), (-6, -6), (-11, -4)]), "violet", con=1.1); q.line([(-8, -8), (0, -6), (11, -8)], "violet", 4); q.part(ell(-3, -10, 1.6), "gold")
    with c.sub(0, 7):
        b = c.P(smooth([(184, 92), (187, 101), (196, 104)]) + smooth([(196, 104), (205, 101), (208, 92)])); c.p(b, "fur", light=.12); c.p(c.E(196, 92, 12, 3.6), "fur", light=.2); c.f(c.E(196, 92.4, 9.6, 2.3), "ember3"); c.f(c.P([(204, 88), (207.6, 89), (205, 91.6)]), "bone5"); c.f(c.L([(190, 94), (191, 98), (189.6, 101)], 1, curve=False), "fur0"); c.p(c.L([(214, 90), (214, 101)], 1.6), "steel", light=.2); c.p(c.E(214, 89, 2, 2.6), "steel", light=.2)
    [c.l([(192 + a, 92), (190 + a, 88), (193 + a, 84)], 1, "bone4") for a in (0, 6)]; kin(c, 219, 124, .9, "stone", True, 2, shawl)
    c.gear(fork, 101, 118, -14); c.gear(tin, 102, 113, 180, args=(0,)); c.who("hyrax", 150, 131, bare=True, empty=True, mood="soft", nod=7, hand=(-9, 47, 0))


@ev("story_hyrax_3")
def _(c):  # they are all the same length
    backdrop_(c, "cave"); c.f(c.P(smooth([(110, -5), (170, 12), (250, 22)]) + [(250, -5)]), "blue3"); c.f(c.P([(150, -5), (250, -5), (250, 12), (200, 8)]), "blue5"); c.p(c.P(smooth([(108, -8), (126, 40), (180, 66), (250, 60)]) + smooth([(250, 24), (180, 16), (130, -8)])), "stone", rr=9, light=-.02)
    r = c.P(smooth([(-6, 92), (60, 78), (150, 72), (250, 78)]) + [(250, 140), (-6, 140)]); c.p(r, "stone", rr=6, light=.12); c.f(r & c.R(0, 74, W, H) & c.B([(80, 150), (90, 84), (160, 78), (240, 82), (260, 150)]), "stone4")
    for row, (y, h, n, s) in enumerate(((83, 9, 28, 4.6), (97, 12, 23, 5.8), (114, 16, 18, 7.6))):
        x0 = (100, 97, 93)[row]; q = random.Random(row)
        for i in range(n): x = x0 + i * s; x = int(x); c.f(c.R(x + 1, y + 1, x + 2 + (row > 0), y + h + 1), "stone2"); c.f(c.R(x, y, x + 1 + (row > 0), y + h), q.choice(("gold4", "gold5", "gold4", "gold3")))
    c.f(c.R(92, 131, 232, 132), "stone2") if 0 else None; c.light(160, 100, 60, ("bone", 5), 3, 20); c.gear(fork, 24, 104, 78); c.who("hyrax", 60, 128, empty=True, mood="soft", nod=10, hand=(-6, 55, 0))
    with c.sub(16, 130, 1.1): c.p(c.B([(-9, 0), (-10, -14), (-6, -20), (6, -20), (10, -14), (9, 0)]), "blue", light=.18); c.f(c.R(-6, -16, -4, -5), "bone5"); c.p(c.R(-7, -24, 7, -19), "fur", light=.1); [c.l([(-8, a), (8, a + 1)], 1.1, "red4") for a in (-20, -18)]; c.l([(7, -19), (13, -22), (12, -16), (7, -18)], 1.1, "red4"); c.l([(7, -18), (14, -12)], 1.1, "red4"); [c.l([(a, -4), (a + 1, -13)], 1.2, "gold4") for a in (-1, 2, 5)]


@ev("story_hyrax_4")
def _(c):  # everybody has done a row
    backdrop_(c, "ice"); c.f(c.B([(-20, 150), (-10, 108), (90, 102), (170, 86), (260, 62), (260, 150)]), "steel4"); c.f(c.B([(-20, 150), (-10, 113), (90, 108), (176, 92), (260, 70), (260, 150)]), "steel5")
    q = [(92, 110), (108, 97), (124, 90), (142, 86), (162, 78), (182, 72), (202, 63), (222, 54), (250, 40)]
    for i, (x, y, k, r, h) in enumerate(((130, 122, .84, "gold", 0), (162, 112, .8, "stone", 0), (194, 101, .76, "russet", 0), (223, 88, .72, "fur", 0))): kin(c, x, y, k, r, True)
    pts = smooth(q, n=10); seg = len(pts) - 1; cols = ("teal3", "red3", "gold4", "steel2", "steel2", "plum3", "bone5", "violet3", "ember4", "teal4", "red3", "gold4", "blue3", "bone5", "fern3", "plum4", "ember3", "red4")
    wid = lambda i: 12 if i < 9 else 5.4 if 27 <= i < 36 else 8 + (i // 5 % 2)
    full = np.zeros((c.h, c.w), bool) if 0 else None
    for i in range(seg): full = c.L([pts[i], pts[i + 1]], wid(i)) if full is None else full | c.L([pts[i], pts[i + 1]], wid(i))
    hole = c.E(*pts[47], 3, 3.4); full &= ~hole; c.o(full, "red0")
    for i in range(seg - 1, -1, -1): c.f(c.L([pts[i], pts[i + 1]], wid(i)) & full, cols[(i // 4) % len(cols)])
    for i in range(2, seg, 2): x, y = pts[i]; c.f(c.R(x, y + 1, x + 1, y + 3) & full, "night2", 90)
    c.p(c.E(98, 104, 5, 4.4), "ember", light=.1)  # the lump, so that they will know which one is his
    c.l([(96, 114), (104, 121)], 1.1, "ember4"); c.gear(wool, 110, 126, args=(0, 0), k=.6, recolour="ember")
    def paw(q): q.part(limb([(37, 50, 3.9), (24, 54, 3.6), (9, 52, 3.1)]), "fur", lo=2, amb=.14); q.part(ell(6.4, 51.6, 3.1), "fur", lo=2, amb=.18)
    c.gear(fork, 14, 118, -9); c.f(c.E(14, 131, 8, 3), "steel5"); c.who("hyrax", 58, 130, empty=True, mood="soft", nod=5, hand=(-6, 47, 0), extra=paw); [c.p(c.L(p, 1.6), "gold", light=.2) for p in ([(88, 96), (103, 113)], [(112, 97), (94, 114)])]; [c.p(c.E(a, b, 1.8), "red") for a, b in ((88, 95), (112.6, 96))]; snowfall(c, 44, 8)
    c.p(c.E(214, 89, 5, 2), "plum"); c.p(c.E(226, 89, 5, 2), "plum")  # Kevin, in his slippers


# ---------- Kite
def dimetrodon(c, x, y, k=1., flip=True):
    with c.sub(x, y, k, flip=flip):
        s = c.P(smooth([(-40, -20), (-36, -52), (-16, -72), (6, -66), (14, -38), (12, -24)])); c.p(s, "ember", rr=6, light=-.05); [c.f(c.L([(a, -22), (b, d)], 1.4) & s, "ember1") for a, b, d in ((-32, -32, -56), (-22, -20, -68), (-12, -8, -70), (-2, 2, -62), (6, 9, -48))]
        c.p(c.B([(-34, 0), (-36, -20), (-18, -32), (6, -30), (16, -16), (14, 0)]), "green"); c.p(c.B([(4, -20), (8, -38), (22, -44), (38, -36), (42, -28), (34, -22), (18, -18)]), "green", light=.08); c.f(c.E(23, -36, 3), "ember5"); c.f(c.E(24, -35.6, 1.6, 2), "bone0"); c.l([(18, -40), (24, -41), (28, -38)], 1.4, "green0"); c.l([(24, -26), (34, -27), (40, -30)], 1.3, "green0"); [c.f(c.P([(a, -27), (a + 3, -27.4), (a + 1.6, -24)]), "bone5") for a in (28, 33)]


@ev("story_ptero_1")
def _(c):  # there is a dent, just there
    backdrop_(c, "swamp"); c.dark(70, "night1"); c.f(c.R(0, 118, W, H), "moss1"); [c.f(c.E(x, y, r, 1.4), "teal2") for x, y, r in ((40, 128, 18), (110, 132, 14), (90, 122, 9))]; rain(c, 60, 3)
    c.f(c.P([(104, 30), (236, 30), (240, 118), (100, 118)]), "fur0"); c.light(168, 60, 62, ("ember", 3), 4, 40); c.l([(204, 20), (204, 34)], 1.1, "fur1"); lamp(c, 204, 40, 1.); dimetrodon(c, 178, 92, .92)
    [c.p(c.L([(x, 84), (x, 20)], 3.6), "fur") for x in (102, 236)]; m = c.P([(90, 34), (102, 10), (238, 10), (250, 34)]); c.p(m, "red", rr=4); [c.f(c.P([(96 + i * 24, 34), (106 + i * 21, 10), (116 + i * 21, 10), (108 + i * 24, 34)]), "bone5") for i in range(6)]; [c.p(c.E(96 + i * 12, 34, 6, 3.4), "bone" if i % 2 == 0 else "red", rr=1.4) for i in range(13)]; [c.f(c.L([(x, 38), (x - 1, 48)], 1), "blue5") for x in (92, 108, 126)]
    c.p(c.R(96, 82, 240, 88), "fur", rr=2, light=.18); c.p(c.R(100, 88, 240, 126), "fur", rr=2, light=-.1); [c.f(c.R(x, 89, x + 1, 126), "fur0") for x in range(116, 240, 16)]; c.m("meal", 118, 74, .5, shadow=False)
    c.p(c.B([(206, 82), (202, 64), (208, 60), (230, 60), (236, 64), (232, 82)]), "ash", light=.05); c.f(c.E(219, 61, 14, 3), "ember3"); c.p(c.L([(214, 60), (224, 42)], 2.4), "steel", light=.15); [c.l([(214 + a, 54), (211 + a, 48), (216 + a, 42)], 1, "bone4") for a in (0, 12)]
    c.light(90, 86, 26, ("bone", 5), 3, 44); c.who("ptero", 48, 130, mood="soft", hand=(-5, 44, -9)); c.f(c.E(89.6, 88, 1.7, 1.1), "steel1"); c.dot(90, 89, tone("bone", 5))  # a dent, just there
    rain(c, 16, 9, 90)


def chart(c, x0, y0, x1, y1, hole=True, face=None):
    """The family chart: branches, small portraits, and the place where one was."""
    c.p(c.B([(x0, y0 + 2), ((x0 + x1) / 2, y0 - 2), (x1, y0 + 3), (x1 - 2, (y0 + y1) / 2), (x1 + 1, y1 - 2), ((x0 + x1) / 2, y1 + 2), (x0 - 1, y1 - 3), (x0 + 2, (y0 + y1) / 2)]), "bone", rr=4, light=.06); X = (x0 + x1) / 2; w = (x1 - x0) / 2
    T = lambda u, v: (X + u * w, y0 + v * (y1 - y0)); E_ = [((0, .98), (0, .7)), ((0, .72), (-.42, .5)), ((0, .72), (.42, .5)), ((-.42, .52), (-.72, .24)), ((-.42, .52), (-.24, .22)), ((.42, .52), (.24, .22)), ((.42, .52), (.74, .26)), ((-.42, .52), (0, .44)), ((.42, .52), (0, .44))]
    for a, b in E_: (ax, ay), (bx, by) = T(*a), T(*b); c.f(c.L([(ax, ay), ((ax * .3 + bx * .7), (ay * .7 + by * .3)), (bx, by)], 2.6, 1.6), "fur2")
    for i, (u, v) in enumerate(((-.72, .22), (-.24, .2), (.24, .2), (-.42, .5), (.42, .5), (0, .8), (.72, .24))):
        x, y = T(u, v); c.p(c.E(x, y, 7.4), "gold", rr=1.4); m = c.E(x, y, 5.6); c.f(m, "bone5"); k = ("plum3", "teal3", "clay3", "plum4", "violet3", "plum2", "red3")[i]
        c.f((c.P([(x - 6, y - 5), (x + 1, y - 2.4), (x + 2.6, y + .4), (x - 1.4, y + 1.4)]) | c.E(x + .4, y + .4, 2.3) | c.L([(x - .6, y + 1), (x - 2, y + 6)], 3.4)) & m, k); c.f(c.P([(x + 1.6, y - 1), (x + 6, y + 2.2), (x + 1.4, y + 2.2)]) & m, "gold3"); c.dot(x + .4, y - .4, tone("bone", 5))
    return T(.74, .24)


@ev("story_ptero_2")
def _(c):  # I, you say, am there
    backdrop_(c, "dawn"); c.p(c.P(smooth([(76, 140), (90, 104), (130, 98), (200, 98), (236, 108), (250, 140)])), "stone", rr=6, light=-.05); c.f(c.R(0, 124, W, H), "moss1"); chart(c, 96, 8, 230, 100); hx, hy = 163, 50
    h = c.B([(hx - 13, hy - 9), (hx - 4, hy - 14), (hx + 9, hy - 12), (hx + 13, hy + 1), (hx + 7, hy + 12), (hx - 6, hy + 13), (hx - 14, hy + 4)]); c.o(h, "bone1"); c.f(h, "stone2"); c.f(h & c.R(0, hy + 6, W, H), "stone1"); q = random.Random(3)
    with c.sub(hx, hy + 2, 1.): c.p(c.B([(-8, 4), (-9, -4), (-3, -9), (5, -8), (9, -2), (7, 5), (0, 8)]), "fern", light=.12); [(c.f(c.E(a, -3, 3), "bone5"), c.f(c.E(a - .8, -2.8, 1.6, 2), "bone0")) for a in (-4.4, 3.6)]; c.l([(-4, 3.4), (0, 4.6), (4, 3.4)], 1.2, "fern0")
    for a in range(0, 360, 24): t = math.radians(a + q.uniform(-6, 6)); c.l([(hx + 13 * math.cos(t), hy + 13 * math.sin(t)), (hx + 17 * math.cos(t), hy + 16 * math.sin(t))], 1.2, "bone4")
    [c.p(c.E(x, y, 3, 2.4), "fern", light=.1) for x, y in ((112, 101), (120, 102), (206, 102), (214, 101))]
    for x, y, k, r in ((112, 131, .9, "teal"), (134, 132, .8, "fern"), (154, 131, .92, "gold"), (176, 132, .8, "teal"), (196, 131, .9, "fern")): lizard(c, x, y, k, r, True)
    with c.sub(226, 131, 1.3, flip=True): lizard(c, 226, 131, 1.5, "moss", True)
    c.gear(spoon, 10, 118, -7); c.who("ptero", 52, 131, empty=True, mood="soft", nod=-3, hand=(-13, 33, 0))


@ev("story_ptero_3")
def _(c):  # eleven, for the lot
    backdrop_(c, "night"); c.p(c.P([(-5, 78), (60, 92), (150, 104), (250, 110), (250, 140), (-5, 140)]), "stone", rr=8, light=-.28); c.light(164, 84, 88, ("ember", 3), 5, 32)
    L = Ev(W, H, 1); L.a[:] = 0; L.at(0, 0); L.spr("oviraptor_nomad", 192, 122, shadow=False); x0 = 192 - 48; L.a[:, :x0 + 23][60:H] = 0; L.a[45:92, :x0 + 16] = 0; c.over(Image.fromarray(L.a), 0, 0)
    t = c.P([(94, 98), (190, 98), (200, 112), (84, 112)]); c.p(c.L([(98, 110), (112, 134)], 2.4), "fur"); c.p(c.L([(112, 110), (96, 134)], 2.4), "fur"); c.p(c.L([(174, 110), (188, 134)], 2.4), "fur"); c.p(c.L([(188, 110), (172, 134)], 2.4), "fur"); c.o(t | c.P([(84, 112), (200, 112), (198, 119), (190, 115), (180, 120), (168, 115), (150, 120), (132, 115), (112, 120), (98, 115), (86, 119)]), "bone1"); c.f(c.P([(84, 112), (200, 112), (198, 119), (190, 115), (180, 120), (168, 115), (150, 120), (132, 115), (112, 120), (98, 115), (86, 119)]), "bone4"); c.f(t, "bone5")
    for n, x, k, r in (("button", 115, .27, 0), ("tooth", 129, .3, 0), ("compass", 144, .32, 0)): c.m(n, x, 99, k, rot=r, shadow=False)
    c.p(c.P([(155, 105), (156.4, 96), (162.6, 96), (164, 105)]), "steel", light=.15); [c.dot(a, b, tone("steel", 1)) for a, b in ((158, 99), (161, 99), (159, 102), (162, 102))]  # a thimble
    c.p(c.P([(170, 104), (171, 97), (178, 96), (176, 100), (178, 104)]), "ember", light=.1); c.p(c.E(188, 102, 6, 2.6), "red", light=.12); c.f(c.E(188, 101.4, 3.6, 1.3), "bone5"); lamp(c, 74, 116, 1.) if 0 else None
    c.gear(spoon, 100, 108, 82, k=.86); c.who("ptero", 46, 130, empty=True, mood="soft", nod=5, hand=(-9, 41, 0)); lamp(c, 148, 66, 1.15); c.p(c.arc(148, 57, 4, 180, 360, 1.2), "gold", rr=1)


@ev("story_ptero_4")
def _(c):  # every night the satchel is heavier
    backdrop_(c, "sky"); c.grad([("blue", 2), ("blue", 3), ("blue", 4), ("pink", 5), ("ember", 5)], 0, .74); c.f(c.E(206, 78, 12), "bone5"); c.light(206, 78, 44, ("ember", 5), 3, 36)
    for i, (R, y) in enumerate((("violet3", 82), ("steel3", 96), ("steel4", 108))): c.f(c.P([(-5, 140), (-5, y + 6), (24, y - 14 + i * 3), (54, y + 8), (88, y - 8), (126, y + 12), (160, y - 6), (190, y + 10), (222, y - 10 + i * 4), (250, y + 6), (250, 140)]), R); c.f(c.P([(24, y - 14 + i * 3), (34, y - 6 + i * 2), (26, y - 6), (18, y - 2), (14, y - 6 + i)]) | c.P([(88, y - 8), (98, y - 3), (90, y - 1), (80, y - 1)]) | c.P([(222, y - 10 + i * 4), (232, y - 4 + i * 2), (222, y - 3 + i * 2), (212, y - 2 + i * 2)]), "bone5")
    c.f(c.B([(-20, 150), (-10, 122), (110, 126), (250, 118), (260, 150)]), "steel5")
    for x, y, k in ((30, 124, 1), (150, 130, 1.1), (214, 122, .9), (92, 131, .8)): c.p(c.R(x - 7 * k, y - 7 * k, x + 7 * k, y + 2 * k), "fur", rr=1); c.p(c.P([(x - 10 * k, y - 6 * k), (x, y - 14 * k), (x + 10 * k, y - 6 * k)]), "white", rr=1.4, light=.08); c.f(c.R(x - 2, y - 4, x + 2, y), "ember5"); c.light(x, y - 2, 9 * k, ("ember", 5), 2, 40)
    q = [(108, 74), (92, 84), (72, 86), (50, 94), (26, 96)]; c.f(c.L(q, 1.2), "fur1")
    c.l([(152, 66), (124, 82)], 1.6, "fur1"); c.l([(142, 68), (106, 82)], 1.6, "fur1"); c.who("ptero", 152, 82, anim="cast", i=1, mood="laugh", empty="all", hold=spoon, pose="fly", rot=-7, shadow=False)
    c.p(c.B([(94, 74), (112, 70), (130, 74), (134, 92), (124, 102), (102, 102), (90, 92)]), "fur", light=.1); c.p(c.P([(92, 78), (132, 78), (126, 90), (112, 93), (98, 90)]), "fur", light=.2); c.f(c.R(110, 90, 115, 95), "gold4")
    c.m("scarf", 126, 72, .4, shadow=False, rot=20); jar(c, 104, 74, .8, "red"); jar(c, 115, 72, .7, "gold"); c.m("jumper", 92, 92, .34, shadow=False, rot=-16, r="red")
    jar(c, 72, 92, .8, "plum", 14); jar(c, 32, 102, .7, "red", -12); party_hat(c, 52, 94, .8, 10)


def jar(c, x, y, k=1., R="red", rot=0):
    with c.sub(x, y, k, rot=rot): c.p(c.B([(-6, 0), (-6, -9), (-4, -12), (4, -12), (6, -9), (6, 0)]), R, light=.06); c.f(c.R(-4.6, -9, -3, -2), R + "5"); c.f(c.R(-3, -7, 4, -3), "bone5"); c.p(c.P([(-6, -11), (-5, -15), (5, -15), (6, -11), (0, -12.4)]), "teal", rr=1)


def party_hat(c, x, y, k=1., rot=0, R="moss"):
    with c.sub(x, y, k, rot=rot): c.p(c.E(0, 0, 12, 3.4), R); c.p(c.B([(-7, 0), (-6, -8), (0, -11), (6, -8), (7, 0)]), R, light=.06); c.f(c.R(-7, -3.6, 7, -.8), "red3")


# ---------- Hilda
def hat_off(q):
    """Her hat, held in both hands."""
    with q.at(dx=8 - 32, dy=52 - 14, cx=32, cy=14, sx=.62, rot=-8): bobble(q, Pose(), "teal", "bone")
    q.part(limb([(42, 50, 5), (34, 56, 4.8), (24, 56.4, 4.2)]), "teal", amb=.12, con=1.05); q.part(ell(20.6, 56, 3.6, 3.4), "russet", amb=.1)


@ev("story_mammoth_1")
def _(c):  # nine hundred of them, and every one puts up its head
    backdrop_(c, "marsh"); c.f(c.B([(-20, 150), (-10, 74), (90, 66), (180, 62), (260, 66), (260, 150)]), "moss3"); c.f(c.B([(-20, 150), (-10, 98), (90, 92), (180, 90), (260, 94), (260, 150)]), "moss4") if 0 else None; q = random.Random(4); G = []
    for r, y in enumerate((67, 71, 76, 81, 87, 94, 102, 111, 121, 132)):
        k = .24 + (y - 64) * .0098; d = 13 + 26 * (k - .24) if k < .56 else 27 * k; x = 98 + (y - 66) * .28 + (r % 2) * d / 2
        while x < 240: G.append((y + q.uniform(-1.4, 1.4), x + q.uniform(-1.6, 1.6), k)); x += d
    for y, x, k in sorted(G): x < 236 and goose(c, x, y, k, "white" if q.random() < .8 else "ivory")
    c.who("mammoth", 50, 130, anim="blink", nod=-4, trunk=((18, 35.5, 5), (13, 42, 4.6), (4, 45, 3.8), (-4, 40, 3))); goose(c, 112, 131, 1.25); c.p(c.E(105.6, 104.4, 3, 1.4), "gold", light=.2) if 0 else None
    for x, y, f in ((82, 24, 1), (100, 34, 0), (117, 22, 1)): n = c.E(x, y, 2.8, 2.1) | c.L([(x + 2.2, y), (x + 2.2, y - 10)], 1.3); n |= c.L([(x + 2.2, y - 10), (x + 6.4, y - 7)], 1.7) if f else n; c.o(n, "night0"); c.f(n, "bone5")


@ev("story_mammoth_2")
def _(c):  # would you like them in order?
    backdrop_(c, "ice"); c.grad([("night", 2), ("night", 3), ("violet", 2), ("violet", 3), ("pink", 3)], 0, .62); c.stars(36, .3); c.f(c.B([(-20, 150), (-10, 98), (110, 92), (250, 98), (260, 150)]), "steel2"); c.f(c.B([(-20, 150), (-10, 104), (110, 98), (250, 104), (260, 150)]), "steel3"); c.light(166, 84, 90, ("ember", 3), 5, 34)
    c.p(c.R(130, 44, 224, 124), "fur", rr=3, light=-.02); [c.f(c.R(130, y, 224, y + 1), "fur1") for y in range(54, 124, 9)]; c.f(c.R(138, 54, 214, 92), "ember2"); c.f(c.R(141, 57, 214, 92), "ember3"); c.p(c.P([(118, 46), (142, 20), (212, 20), (236, 46)]), "white", rr=5); [c.p(c.P([(x, 45), (x + 5, 45), (x + 2.5, 45 + L)]), "ice", light=.1) for x, L in ((126, 9), (140, 6), (156, 10), (190, 7), (214, 11), (226, 6))]
    penguin(c, 192, 106, 1.15, "blue", True); c.p(c.P([(181, 70), (190, 60), (188, 71)]), "gold", rr=1) if 0 else None; lamp(c, 150, 64, 1.05); c.l([(150, 46), (150, 58)], 1.1, "fur0")
    c.p(c.R(124, 92, 230, 98), "fur", rr=2, light=.18); c.p(c.P([(142, 91), (172, 87), (174, 94), (144, 97)]), "bone", light=.1)  # and the list goes on down the front of the hut
    m = c.P(smooth([(146, 94), (147, 106), (142, 118), (134, 127)]) + smooth([(168, 130), (174, 118), (174, 106), (172, 92)])); c.o(m, "bone1"); c.f(m, "bone5"); q = random.Random(2); [c.f(c.R(150 - max(0, y - 108) * .5, y, 150 - max(0, y - 108) * .5 + q.uniform(8, 19), y + 1), "fur2") for y in range(96, 128, 3)]; c.p(c.L([(176, 84), (182, 74)], 1.8), "gold", light=.1)
    c.gear(needle, 22, 122, -9); c.gear(wool, 12, 126, args=(0, 0), k=.8, shadow=8); c.who("mammoth", 72, 131, empty=True, bare=True, mood="soft", nod=-5, hand=(4, 55, 0), extra=hat_off)


@ev("story_mammoth_3")
def _(c):  # it was very bright, and they were all laughing
    backdrop_(c, "night"); c.f(c.R(0, 0, W, H), "night1"); c.grad([("night", 0), ("night", 1), ("night", 2), ("blue", 1)], 0, .46); c.stars(50, .34); c.f(c.E(168, 26, 14), "bone5"); c.f(c.E(172, 29, 3), "bone4"); c.light(168, 26, 40, ("blue", 4), 3, 34); c.f(c.P([(-5, 62), (30, 50), (64, 60), (110, 48), (150, 58), (200, 47), (250, 58), (250, 66), (-5, 66)]), "night0")
    c.grad([("blue", 2), ("blue", 3), ("blue", 3), ("blue", 4)], .47, 1.01); [c.f(c.R(168 - w, y, 168 + w, y + 1), "bone5") for y, w in ((68, 13), (72, 9), (77, 15), (98, 10), (106, 17), (116, 8), (126, 13))]
    for p in ([(96, 118), (120, 110), (150, 116), (190, 106)], [(180, 128), (210, 120), (240, 124)]): c.f(c.L(p, 1, curve=False), "blue5")
    c.f(c.R(-5, 72, 245, 98), "blue5", 0); c.light(170, 84, 78, ("bone", 5), 4, 46); xs = [(100, .26), (119, .3), (141, .37), (164, .31), (186, .4), (210, .33), (232, .27)]  # everybody with hold of the tail in front
    for i, (x, k) in enumerate(xs): c.f(c.E(x, 91.4, 17 * k, 1.4), "blue2"); herd(c, x - 3, 91, k, "night2"); i and c.f(c.L([(xs[i - 1][0] + 23 * xs[i - 1][1] - 3, 91 - 20 * xs[i - 1][1]), ((x + xs[i - 1][0]) / 2, 91 - 11 * k), (x - 26 * k - 3, 91 - 22 * k)], 1.2), "night2"); c.f(c.L([(x + 24 * k - 3, 91 - 18 * k), (x + 33 * k - 3, 91 - 14 * k)], 1), "bone5")
    c.f(c.B([(-20, 150), (-10, 104), (50, 103), (92, 114), (112, 150)]), "steel3"); c.f(c.B([(-20, 150), (-10, 109), (48, 108), (88, 119), (106, 150)]), "steel4"); c.gear(needle, 11, 120, -8); c.gear(wool, 14, 128, args=(0, 0), k=.8, shadow=8); c.who("mammoth", 52, 131, empty=True, bare=True, mood="soft", nod=-3, hand=(4, 55, 0), extra=hat_off); snowfall(c, 46, 6)


@ev("story_mammoth_4")
def _(c):  # sixty-two names, one toe at a time
    backdrop_(c, "plain"); c.grad([("violet", 3), ("pink", 4), ("ember", 4), ("ember", 5)], 0, .56); c.f(c.B([(-20, 150), (-10, 88), (70, 78), (170, 82), (260, 74), (260, 150)]), "moss1"); c.f(c.B([(-20, 150), (-10, 108), (110, 102), (250, 106), (260, 150)]), "moss2"); c.f(c.B([(-20, 150), (-10, 114), (110, 108), (250, 112), (260, 150)]), "moss3"); c.ground(186, 128, 48); tortoise(c, 192, 128, .96, True); q = random.Random(7)
    for i in range(13): x = 150 + i * 6.6; y = 111.6 + math.sin(i * .26) * 2.6; c.f(c.R(x - 2.4, y + 1, x + 2.4, y + 2.4), "fur1"); c.l([(x, y + 1), (x, y - 4)], 1, "fern2"); c.f(c.E(x - 1.7, y - 4.4, 1.8, 1) | c.E(x + 1.7, y - 5, 1.8, 1), "moss5" if i % 3 else "fern5")
    def sprig(q): q.line([(-17, 27), (-18, 17)], "fern", 2, w=2); q.part(ell(-21, 16, 3, 1.8, 20) | ell(-14.6, 14.4, 3, 1.8, -20), "fern", amb=.2, lo=3)
    c.gear(needle, 34, 121, -84); c.who("mammoth", 60, 130, empty=True, mood="soft", nod=-3, trunk=((18, 36, 5), (8, 42, 4.6), (-7, 39, 3.9), (-16, 28, 3.1)), extra=sprig); [c.f(c.E(x, y, 1.5, 1.1), "gold5") for x, y in ((176, 40), (190, 32), (206, 44), (222, 38), (160, 50))]; [c.f(c.E(x + 1.6, y, .8), "bone0") for x, y in ((176, 40), (190, 32), (206, 44), (222, 38), (160, 50))]
    c.p(c.P([(112, 131), (111, 124), (121, 124), (120, 131)]), "clay"); [c.l([(114 + a * 2, 125), (113 + a * 2.4, 118)], 1, "fern3") for a in range(3)]; c.f(c.E(113, 117, 1.8, 1) | c.E(118, 116.6, 1.8, 1) | c.E(115.6, 119, 1.8, 1), "fern5")


# ------------------------------------------------------------------ councils: nobody's own hero in these, so they fit every party
KINDS = ("ember", "steel", "fur", "plum", "russet")  # one sleeve of each: Rexa, Marlow, Pip, Kite, Hilda


@ev("council_supper")
def _(c):  # one pot, several opinions
    backdrop_(c, "night"); night_floor(c, 98); c.light(120, 96, 96, ("ember", 3), 5, 38); campfire(c, 120, 128, 1.25)
    for a in (-1, 1): c.p(c.L([(120 + a * 40, 130), (120 + a * 6, 36)], 3), "fur")
    c.p(c.E(120, 37, 5, 4), "fur"); c.l([(120, 40), (120, 57)], 1.4, "steel2"); c.p(c.arc(120, 74, 20, 190, 350, 1.8, ry=17), "steel", rr=1); c.p(c.B([(92, 78), (148, 78), (146, 96), (134, 107), (106, 107), (94, 96)]), "ash", light=.02); c.o(c.E(120, 78, 27, 6), "ash0"); c.f(c.E(120, 78, 26, 5.4), "clay2"); c.f(c.E(118, 77.4, 21, 3.6), "clay3"); c.d
    c.m("mushroom", 110, 75, .3, shadow=False); [c.p(c.E(x, y, 2.6), "clay", light=.3) for x, y in ((128, 77), (134, 79))]; [c.l([(x, 68), (x - 3, 60), (x + 2, 52)], 1.4, "bone4") for x in (112, 130)]
    for (x0, y0), (x1, y1), R, r in (((-8, 70), (40, 62), "ember", 78), ((-8, 122), (46, 98), "fur", 68), ((60, -8), (82, 28), "plum", 132), ((248, 52), (196, 56), "steel", -98), ((248, 120), (190, 96), "russet", -72)):
        with c.sub(x1, y1, 1., rot=r): c.p(c.L([(0, 8), (0, -18)], 2.4), "fur", light=.2); c.p(c.E(0, -23, 5, 6.4), "fur", light=.24); c.f(c.E(0, -23, 2.8, 4), "fur2")
        arm(c, [(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 + 3), (x1, y1)], R, 11, "teal" if R in ("russet",) else None)


@ev("council_signpost")
def _(c):  # three arms, and you have all set off already
    backdrop_(c, "jungle"); c.f(c.B([(-20, 150), (-10, 102), (120, 96), (250, 102), (260, 150)]), "moss2"); c.f(c.P(smooth([(96, 140), (112, 118), (92, 106), (40, 98), (-5, 96)]) + smooth([(-5, 104), (56, 108), (72, 120), (40, 140)])), "gold3"); c.f(c.P(smooth([(88, 140), (104, 118), (84, 108), (36, 100), (-5, 98)]) + smooth([(-5, 101), (56, 106), (80, 120), (56, 140)])), "gold4")
    h = c.B([(160, 118), (156, 80), (176, 62), (210, 58), (250, 62), (260, 120)]); c.p(h, "fern", rr=8); q = random.Random(4); [c.f(c.E(q.uniform(160, 240), q.uniform(64, 116), 4, 2.4, q.uniform(-40, 40)) & h, q.choice(("fern3", "fern4", "fern1"))) for _ in range(60)]; c.o(e := c.B([(182, 118), (184, 98), (198, 90), (212, 98), (214, 118)]), "fern0"); c.f(e, "night0"); [c.f(c.E(x, 106, 1.4, 1.8), "ember5") for x in (194, 201)]
    c.p(c.L([(120, 132), (120, 34)], 6), "fur"); c.p(c.B([(108, 132), (113, 125), (127, 125), (132, 132), (120, 135)]), "stone")
    for pts, w in (([(122, 58), (78, 58), (68, 66), (78, 74), (122, 74)], (84, 114)), ([(118, 78), (160, 78), (170, 86), (160, 94), (118, 94)], (124, 156))): c.p(c.P(pts), "fur", rr=2, light=.2); y = pts[0][1]; [c.f(c.R(w[0] + i * 6, y + 5, w[0] + 4 + i * 6, y + 7), "fur0") for i in range(5)]; c.f(c.R(w[0], y + 10, w[0] + 16, y + 12), "fur0")
    c.p(c.P([(112, 52), (112, 20), (120, 9), (128, 20), (128, 52)]), "fur", rr=2, light=.24); c.light(120, 14, 22, ("bone", 5), 2, 34); c.p(c.E(120, 57, 1.8), "gold"); [c.f(c.P([(x, 0), (x + 5, 0), (x + 2, 3)]), "fern2") for x in range(0, 240, 9)]; c.ferns((8, 146, 234), 134, 22)


@ev("council_passenger")
def _(c):  # it has one mitten
    backdrop_(c, "ice"); c.f(c.B([(-20, 150), (-10, 86), (110, 78), (250, 86), (260, 150)]), "steel4"); c.f(c.P(smooth([(60, 150), (92, 116), (108, 94), (106, 80)]) + smooth([(124, 80), (140, 96), (164, 118), (200, 150)])), "steel5"); q = random.Random(4)
    for x, y, k in ((116, 83, .3), (113, 88, .42), (119, 94, .56), (115, 101, .74)): c.f(c.E(x - 2 * k, y, 2.6 * k, 1.5 * k), "steel3"); c.f(c.E(x + 5 * k, y + 2 * k, 2.6 * k, 1.5 * k), "steel3")
    for x, y, r, k in ((26, 134, 24, "steel0"), (214, 134, 24, "steel0")): pass
    c.ground(120, 126, 20); pts = []
    for i in range(44): a = i * math.pi * 2 / 44; r = 20 + (3.4 if i % 2 else 0); pts.append((120 + r * math.cos(a), 108 + r * .92 * math.sin(a)))
    c.p(c.P([(104, 94), (103, 80), (112, 89)]), "teal", light=.2); c.p(c.P([(136, 94), (138, 80), (128, 89)]), "teal", light=.1); c.p(c.P(pts), "teal", light=.16); [c.f(c.L([(x, y), (x + 1.6, y + 4)], 1.2), "teal5") for x, y in ((108, 98), (113, 118), (127, 117), (133, 104), (106, 108), (120, 121))]
    [(c.f(c.E(x, 104, 5), "bone5"), c.f(c.E(x, 102.6, 3.1), "bone0"), c.f(c.E(x - 1, 101.4, 1), "bone5")) for x in (112.6, 127.4)]; c.f(c.E(120, 110.6, 2, 1.4), "clay3"); c.f(c.arc(120, 112, 2.6, 20, 160, 1), "teal0"); [c.p(c.E(x, 126, 5, 2.6), "teal") for x in (111, 129)]
    c.p(c.L([(137, 108), (145, 100), (148, 94)], 5), "teal", light=.1); c.p(c.B([(143, 92), (144, 84), (150, 82), (155, 87), (153, 95)]) | c.E(143, 89, 2.6, 2), "red", light=.12); c.p(c.L([(144, 95), (153, 96)], 3), "bone", light=.2); c.p(c.E(102, 114, 4), "teal", light=.1)
    for x, k, R in ((22, 1.1, "ember"), (58, .9, "fur"), (186, .95, "steel"), (222, 1.15, "russet")):  # everybody's toes, waiting to hear
        with c.sub(x, 137, k): c.p(c.B([(-14, 6), (-13, -9), (0, -15), (13, -9), (14, 6)]), R); [c.p(c.E(a, -12 + abs(a) * .3, 4, 3.4), R, light=.1) for a in (-9, 0, 9)]; [c.f(c.E(a, -14.4 + abs(a) * .3, 2, 1.3), "bone4") for a in (-9, 0, 9)]
    snowfall(c, 40, 3)


@ev("council_statue")
def _(c):  # all of you, as a single animal
    backdrop_(c, "dawn"); c.f(c.R(0, 108, W, H), "gold2")
    for x, y, w, R in ((22, 110, 44, "clay"), (64, 106, 34, "ivory"), (186, 106, 36, "ivory"), (224, 110, 46, "clay")): c.p(c.R(x - w / 2, y - w * .9, x + w / 2, y), R, rr=2, light=-.05); c.p(c.P([(x - w * .62, y - w * .84), (x, y - w * 1.44), (x + w * .62, y - w * .84)]), "red" if R == "ivory" else "teal", rr=3); c.f(c.R(x - 4, y - 14, x + 4, y), "fur1"); [c.f(c.R(x + a, y - w * .66, x + a + 6, y - w * .66 + 7), "ember5") for a in (-13, 7)]
    c.f(c.B([(-20, 150), (-10, 108), (120, 103), (250, 108), (260, 150)]), "gold3"); [c.f(c.R(x, y, x + 9, y + 1), "gold2") for y in range(110, 134, 6) for x in range((y // 6 % 2) * 9, 240, 20)]
    for a, b, d in (((-5, 14), (70, 20), 14), ((70, 20), (170, 20), 15), ((170, 20), (245, 12), 14)):
        P = [(a[0] + (b[0] - a[0]) * t / 10, a[1] + (b[1] - a[1]) * t / 10 + d * 4 * (t / 10) * (1 - t / 10)) for t in range(11)]; c.l(P, 1, "fur1"); [c.p(c.P([(x - 3, y), (x + 3, y), (x, y + 7)]), ("red", "gold", "teal", "plum")[i % 4], rr=1) for i, (x, y) in enumerate(P[1:-1])]
    c.p(c.R(90, 104, 150, 122), "stone", rr=3, light=.05); c.f(c.R(104, 109, 136, 116), "gold3"); c.f(c.R(108, 112, 132, 113), "gold1")
    S = lambda m, l=.1: c.p(m, "stone", rr=4, light=l)  # one tail, two tusks, a crest, two ears, several opinions
    S(c.L([(100, 98), (84, 92), (80, 78), (86, 70)], 9, 5, 2.4), 0); S(c.B([(96, 105), (94, 84), (104, 68), (124, 66), (138, 80), (138, 105)])); S(c.L([(110, 76), (100, 88), (106, 96)], 7, 5)); S(c.P(smooth([(112, 48), (96, 34), (90, 26)]) + smooth([(90, 26), (108, 28), (122, 42)])), .05); [S(c.E(x, 42, 5, 6), .16) for x in (116, 131)]; S(c.B([(106, 66), (106, 50), (118, 42), (134, 44), (142, 54), (138, 66), (122, 72)]), .14); S(c.L([(140, 56), (149, 62), (149, 72), (155, 76)], 6, 4.4, 3), .16); S(c.P(smooth([(134, 64), (142, 74), (152, 68)]) + smooth([(152, 68), (143, 70), (138, 62)])), .3)
    c.f(c.E(130, 54, 2.6), "stone0"); c.f(c.E(119, 54, 2.2), "stone0"); c.l([(114, 49), (122, 50)], 1.3, "stone1"); c.l([(127, 49), (134, 48)], 1.3, "stone1"); c.l([(118, 64), (126, 66), (134, 64)], 1.2, "stone1"); [S(c.B([(x - 7, 106), (x - 5, 98), (x + 5, 98), (x + 7, 106)]), .16) for x in (103, 131)]; c.ferns((), 130, 1) if 0 else None
    penguin(c, 188, 130, 1.05, "red", True); lizard(c, 62, 130, 1.5, "green"); c.p(c.L([(72, 116), (82, 110)], 2), "fur"); c.p(c.R(79, 105, 87, 112), "steel", rr=1, light=.1); c.rubble(131, "stone", 9, 3, 84, 158)


@ev("council_lamp")
def _(c):  # home by six
    backdrop_(c, "dunes"); c.f(c.B([(-20, 150), (-10, 106), (110, 100), (250, 108), (260, 150)]), "a7sand4"); c.light(128, 78, 60, ("violet", 4), 4, 30); c.ground(120, 128, 46)
    c.p(c.ring(74, 108, 10, 9, 3.4), "gold", light=-.05); c.p(c.B([(78, 118), (80, 104), (102, 97), (134, 98), (150, 106), (168, 100), (180, 90), (184, 94), (172, 110), (148, 121), (120, 126), (92, 125)]), "gold", rr=6); c.f(c.L([(88, 110), (116, 114), (148, 110)], 1.4), "gold1"); [c.f(c.E(x, 105, 1.8), "red3") for x in (100, 114, 128)]; c.p(c.P([(100, 131), (106, 124), (132, 124), (138, 131)]), "gold", rr=2); c.p(c.E(116, 97, 17, 4), "gold", light=.12)
    c.p(c.P(smooth([(180, 91), (170, 74), (150, 74), (140, 84)]) + smooth([(132, 92), (146, 88), (164, 82), (178, 96)])), "violet", light=.2)
    c.p(c.B([(94, 96), (96, 78), (106, 68), (124, 68), (134, 78), (136, 96), (116, 100)]), "violet", light=.12); c.p(c.L([(102, 94), (90, 102), (90, 112)], 7, 6), "violet", light=.06); c.p(c.L([(122, 95), (128, 104), (126, 114)], 7, 6), "violet", light=.06)
    c.p(c.B([(98, 64), (96, 50), (106, 40), (120, 40), (129, 50), (127, 64), (113, 71)]), "violet", light=.2); c.p(c.B([(97, 46), (102, 34), (114, 29), (126, 35), (129, 46), (113, 42)]), "red", light=.05); c.p(c.E(113, 40, 3), "gold"); c.p(c.L([(113, 36), (117, 26)], 2.4, 1), "bone", light=.2)
    [(c.f(c.E(x, 54, 3.8, 3), "bone5"), c.f(c.E(x + 1, 55, 1.6), "bone0"), c.f(c.R(x - 4, 50, x + 5, 53.6), "violet4"), c.l([(x - 4, 53.6), (x + 4, 53.6)], 1, "violet1"), c.f(c.arc(x, 57, 3.4, 20, 160, 1), "violet2")) for x in (106, 119)]; c.f(c.arc(113, 67, 4, 210, 330, 1.2), "violet0")
    c.p(c.L([(130, 78), (142, 84), (136, 70), (134, 66)], 6, 5), "violet", light=.14); c.p(c.E(140, 63, 5.6), "gold"); c.f(c.E(140, 63, 3.8), "bone5"); c.l([(140, 63), (140, 60)], 1, "bone0"); c.l([(140, 63), (142.4, 64)], 1, "bone0")
    c.p(c.arc(52, 103, 6, 180, 360, 2), "fur", rr=1); c.p(c.R(32, 103, 72, 130), "clay", rr=3); [c.p(c.R(x, 103, x + 4, 130), "fur", rr=1) for x in (40, 60)]; c.p(c.R(49, 111, 55, 117), "gold", rr=1); c.f(c.P([(44, 119), (56, 121), (55, 127), (43, 125)]), "bone5"); c.f(c.E(48, 123, 1.8), "teal3")


@ev("council_vase")
def _(c):  # it is a very nice ceiling
    backdrop_(c, "sunset"); c.f(c.R(0, 0, W, H), "pink1"); c.grad([("clay", 1), ("clay", 2), ("clay", 2), ("ember", 2)], 0, .86); [c.f(c.R(x, 14, x + 3, 104), "clay1", 90) for x in range(4, 240, 16)]; c.p(c.R(-3, -4, 243, 9), "ivory", rr=2); c.f(c.R(0, 98, W, 104), "fur1"); c.f(c.R(0, 104, W, H), "fur2"); [c.f(c.R(0, y, W, y + 1), "fur1") for y in (113, 124)]
    c.p(c.R(20, 20, 74, 72), "fur", rr=2); c.f(c.R(24, 24, 70, 68), "ember4"); c.f(c.E(47, 58, 13) & c.R(24, 24, 70, 68), "ember5"); c.f(c.R(24, 58, 70, 68), "violet3"); c.p(c.R(45, 22, 49, 70), "fur", rr=1); c.f(c.P([(24, 72), (70, 72), (128, 134), (60, 134)]), "ember5", 52)
    for x, h, e in ((14, 34, "r"), (46, 46, "c"), (78, 26, "h"), (106, 40, "p")):  # nobody in particular
        b = c.B([(x - 15, 140), (x - 14, 134 - h * .6), (x - 8, 134 - h), (x + 8, 134 - h), (x + 14, 134 - h * .6), (x + 15, 140)])
        if e == "r": b |= c.P([(x - 6, 134 - h), (x - 2, 128 - h), (x + 2, 134 - h)]) | c.B([(x, 138 - h), (x + 14, 134 - h), (x + 22, 140 - h), (x + 12, 146 - h)])
        if e == "h": b |= c.E(x - 8, 134 - h, 4) | c.E(x + 8, 134 - h, 4)
        if e == "p": b |= c.P([(x + 4, 144 - h), (x - 20, 122 - h), (x - 2, 132 - h)]) | c.P([(x + 4, 134 - h), (x + 25, 142 - h), (x + 6, 144 - h)])
        if e == "c": b |= c.E(x, 132 - h, 9, 4) | c.E(x, 126 - h, 4) | c.L([(x + 10, 142 - h), (x + 20, 150 - h), (x + 25, 142 - h)], 5, 3)
        c.o(b, "plum0"); c.f(b, "plum1"); [(c.f(c.E(x + a + 3, 140 - h, 2.4), "bone5"), c.dot(x + a + 3, 138.6 - h, tone("bone", 0))) for a in (-4, 4)]
    with c.sub(186, 132, .98):
        c.p(c.B([(-32, 0), (-36, -34), (-20, -62), (8, -70), (32, -52), (38, -22), (34, 0)]), "clay", light=-.02); [(c.o(m := c.B([(x - w, y), (x, y - w * .8), (x + w, y), (x, y + w * .8)]), "fur1"), c.f(m, k)) for x, y, w, k in ((4, -50, 10, "gold3"), (22, -32, 9, "gold2"), (0, -26, 11, "gold3"), (20, -10, 8, "gold2"), (-18, -40, 8, "gold3"), (-18, -12, 9, "gold2"))]
        c.p(c.L([(-20, -44), (-34, -56), (-40, -68)], 13, 11), "moss"); c.p(c.B([(-58, -70), (-52, -84), (-36, -86), (-28, -74), (-34, -62), (-50, -60)]), "moss", light=.1); c.p(c.B([(-46, -82), (-40, -93), (-28, -90), (-26, -78), (-34, -80)]), "white", light=.05); c.p(c.E(-28, -90, 5), "white", light=.1); c.p(c.ring(-49, -74, 4.4, 4.4, 1.3), "gold", rr=1); c.f(c.E(-49, -74, 2.8), "bone5"); c.f(c.E(-50, -74, 1.5), "bone0"); c.l([(-56, -80), (-46, -82)], 1.4, "moss0"); c.l([(-56, -65), (-48, -66)], 1.3, "moss0")
        c.p(c.B([(-34, -4), (-32, -30), (-12, -36), (10, -30), (12, 0)]), "ivory", light=-.02) if 0 else None; c.p(c.L([(-22, -34), (-40, -38), (-48, -48)], 8, 7), "moss", light=.06); c.p(c.L([(-14, -22), (-34, -20), (-46, -28)], 8, 7), "moss", light=.1)
        c.p(c.P([(-58, -46), (-55, -62), (-49, -58), (-45, -63), (-42, -48), (-50, -43)]), "blue", light=.15); c.p(c.P([(-56, -24), (-52, -36), (-46, -33), (-42, -38), (-39, -25), (-48, -19)]), "blue", light=.1); [c.f(c.E(a, b, 1.8), "bone5") for a, b in ((-50, -51), (-48, -27))]
    [c.p(c.P(p), "blue", light=.1) for p in ([(118, 130), (124, 124), (128, 131)], [(134, 128), (138, 122), (142, 126), (140, 131)], [(128, 134), (133, 131), (135, 134)])]


@ev("council_slice")
def _(c):  # everybody is asleep
    backdrop_(c, "night"); c.dark(120); c.f(c.R(0, 92, W, H), "night0"); c.light(120, 112, 74, ("ember", 2), 4, 46)
    for x, w, h in ((30, 34, 30), (80, 26, 18), (168, 30, 24), (214, 36, 34)): b = c.B([(x - w, 122), (x - w * .8, 122 - h * .8), (x, 122 - h), (x + w * .8, 122 - h * .7), (x + w, 122)]); c.o(b, "night2"); c.f(b, "night0")
    for x, y, r, o in ((18, 100, 4, .55), (72, 110, 2.6, .5), (162, 105, 3.2, .7), (208, 97, 4.6, .45)): [(c.f(c.E(x + a * r * 1.9, y, r, r * o), "ember5"), c.f(c.E(x + a * r * 1.9 + (120 - x) * .008, y + .3, r * .34, r * o), "night0"), c.f(c.R(x + a * r * 1.9 - r, y - r, x + a * r * 1.9 + r, y - r * o * .4), "night0")) for a in (-1, 1)]
    for i in range(16): t = i * math.pi * 2 / 16; c.p(c.E(150 + 16 * math.cos(t), 127 + 5 * math.sin(t), 4, 2.6), "stone", light=-.2)
    [c.f(c.E(x, y, 3, 1.4), k) for x, y, k in ((146, 126, "ember2"), (153, 128, "ember3"), (150, 125, "ember4"), (157, 126, "ember2"))]
    c.light(108, 108, 34, ("bone", 5), 3, 44); c.p(c.E(108, 121, 27, 6.4), "ivory", light=.05); c.f(c.E(108, 120, 20, 4), "bone4"); c.p(c.P([(88, 118), (90, 98), (128, 94), (128, 118), (110, 122)]), "gold", rr=2, light=.1); c.f(c.P([(89, 107), (110, 111), (128, 105), (128, 108), (110, 114), (89, 110)]), "red3"); c.p(c.P([(88, 100), (108, 88), (130, 94), (110, 103)]), "pink", rr=2, light=.25); c.p(c.P([(88, 100), (110, 103), (130, 94), (130, 99), (126, 101), (123, 98), (118, 105), (114, 103), (110, 108), (105, 104), (100, 106), (96, 102), (92, 105), (88, 103)]), "pink", light=.1); c.p(c.E(110, 90, 4), "red", light=.15); c.l([(111, 87), (114, 81)], 1.1, "fern2"); c.f(c.E(96, 98, 1), "bone5")


@ev("council_watch")
def _(c):  # it goes past at about four
    backdrop_(c, "night"); c.f(c.R(0, 0, W, H), "night0"); c.stars(26, .2); [c.f(c.P([(x - w, 96), (x, 96 - h), (x + w, 96)]), "night1") for x, w, h in ((10, 18, 66), (40, 14, 48), (206, 17, 62), (236, 16, 50), (168, 11, 36))]
    c.f(c.B([(58, 100), (62, 62), (82, 42), (112, 38), (132, 50), (146, 46), (160, 58), (156, 76), (140, 78), (132, 100)]), "night1"); [(c.f(c.E(x, 60, 4.4, 5), "teal4"), c.f(c.E(x, 60, 2.6, 3.4), "teal5"), c.f(c.E(x, 60, 1.1, 3.6), "night0"), c.light(x, 60, 13, ("teal", 4), 2, 40)) for x in (141, 153)]
    c.f(c.E(112, 120, 96, 25), "moss0"); c.f(c.E(112, 121, 78, 19), "moss1"); c.f(c.E(112, 122, 52, 12), "moss2"); c.light(112, 112, 72, ("ember", 3), 5, 36); campfire(c, 112, 126, .9)
    for x, y, R, B in ((52, 126, "red", "ember"), (174, 127, "teal", "fur"), (74, 112, "plum", "steel")): c.p(c.B([(x - 21, y), (x - 17, y - 12), (x, y - 15), (x + 17, y - 10), (x + 20, y)]), R, light=.02); [c.f(c.L([(x + a, y - 13), (x + a + 3, y)], 1.6), R + "4") for a in (-9, 0, 9)]; c.p(c.E(x - 21, y - 5, 7.4, 6), B, light=.06); c.l([(x - 25, y - 5), (x - 22, y - 4), (x - 20, y - 5)], 1.1, B + "0")
    c.p(c.R(150, 107, 162, 113), "fur", rr=2) if 0 else None; c.m("hourglass", 142, 120, .4)


@ev("council_hat")
def _(c):  # the choir of the old footbridge
    backdrop_(c, "marsh"); c.f(c.B([(-20, 150), (-10, 92), (90, 86), (118, 104), (126, 150)]), "moss2"); c.f(c.B([(-20, 150), (-10, 97), (88, 91), (113, 108), (118, 150)]), "moss3"); c.f(c.P([(124, 96), (182, 92), (198, 140), (112, 140)]), "teal1"); c.f(c.P([(128, 98), (180, 95), (194, 140), (118, 140)]), "teal2"); [c.f(c.R(x, y, x + w, y + 1), "teal4") for x, y, w in ((132, 104, 18), (156, 112, 20), (126, 122, 24), (160, 128, 18))]; c.f(c.B([(180, 150), (178, 104), (200, 88), (260, 86), (260, 150)]), "moss2"); c.f(c.B([(186, 150), (185, 108), (204, 93), (260, 91), (260, 150)]), "moss3")
    for x, y in ((98, 98), (112, 108), (196, 100), (212, 92)): c.p(c.L([(x, y + 6), (x, y - 20)], 3.4), "fur")
    c.l([(98, 80), (112, 90), (120, 104)], 1.4, "fur3"); c.l([(212, 74), (196, 82), (188, 96)], 1.4, "fur3"); [c.p(c.P([(x, y), (x + 5, y - 1), (x + 7, y + 7), (x + 2, y + 8)]), "fur", rr=1, light=.15) for x, y in ((100, 94), (107, 97), (114, 102), (194, 95), (202, 91))]; [c.p(c.P(p), "fur", rr=1, light=.1) for p in ([(140, 114), (158, 109), (160, 113), (142, 118)], [(164, 124), (170, 116), (174, 118), (168, 127)])]
    for i in range(7): mouse(c, 14 + i * 12.4, 101 + (i % 2), .8, ("stone", "fur", "gold")[i % 3], sing=True)
    for i in range(6): mouse(c, 12 + i * 14.6, 117 + (i % 2), 1., ("gold", "stone", "fur")[i % 3], sing=True)
    mouse(c, 94, 131, 1.1, "stone", sing=False); c.p(c.E(119, 129, 20, 5), "ash"); c.f(c.E(119, 128, 12, 2.6), "night0"); c.p(c.B([(107, 129), (106, 113), (113, 109), (125, 109), (132, 113), (131, 129), (119, 132)]), "ash", light=.1) if 0 else None
    c.p(c.P([(104, 108), (134, 108), (130, 129), (108, 129)]), "ash", rr=4); c.p(c.E(119, 108, 23, 5.4), "ash", light=.12); c.f(c.E(119, 107.6, 14, 3), "night0"); c.f(c.P([(105, 115), (133, 115), (132.4, 119), (105.6, 119)]), "red3"); [c.p(c.E(x, y, 3), "gold", rr=1) for x, y in ((114, 106), (121, 105))]; c.p(c.E(127, 106.6, 2.4), "plum", rr=1)
    for x, y, f in ((40, 66, 1), (62, 58, 0), (24, 54, 1)): n = c.E(x, y, 2.8, 2.1) | c.L([(x + 2.2, y), (x + 2.2, y - 10)], 1.3); n |= c.L([(x + 2.2, y - 10), (x + 6.4, y - 7)], 1.7) if f else n; c.o(n, "night0"); c.f(n, "bone5")


@ev("council_ballad")
def _(c):  # forty pages
    backdrop_(c, "swamp"); c.dark(70, "night1"); c.f(c.R(0, 96, W, H), "teal0"); c.f(c.R(0, 99, W, H), "teal1"); [c.f(c.R(x, y, x + w, y + 1), "teal3") for x, y, w in ((8, 104, 30), (60, 110, 22), (180, 106, 34), (204, 118, 30), (30, 120, 26))]; c.f(c.P([(96, -4), (144, -4), (186, 122), (54, 122)]), "ember5", 40); c.light(120, 84, 66, ("ember", 5), 4, 26)
    c.p(c.E(120, 118, 50, 9) & ~c.P([(120, 118), (176, 104), (176, 112)]), "fern", rr=3); [c.l([(120, 118), (120 + 44 * math.cos(math.radians(a)), 118 + 7.4 * math.sin(math.radians(a)))], 1, "fern1") for a in range(20, 340, 32)]
    c.p(c.B([(98, 114), (90, 104), (98, 94), (112, 100), (112, 116)]), "green"); c.p(c.B([(142, 114), (150, 104), (142, 94), (128, 100), (128, 116)]), "green", light=-.05); c.p(c.B([(103, 114), (102, 92), (110, 80), (130, 80), (138, 92), (137, 114)]), "green", light=.05); c.f(c.B([(110, 114), (109, 98), (120, 90), (131, 98), (130, 114)]), "bone4")
    c.p(c.B([(96, 80), (96, 68), (108, 62), (132, 62), (144, 68), (144, 80), (120, 88)]), "green", light=.1); [(c.p(c.E(x, 61, 7.4), "green", light=.14), c.f(c.E(x, 60.6, 5), "bone5"), c.f(c.E(x + d, 59.6, 2.6, 3), "bone0")) for x, d in ((107, 1), (133, -1))]; c.f(c.L([(106, 77), (112, 75), (118, 78), (124, 75), (130, 78), (134, 76)], 1.3), "green0"); [c.f(c.E(x, y, 1, 1.6), "blue5") for x, y in ((149, 58), (92, 62))]; c.p(c.P([(110, 53), (120, 47), (131, 54), (120, 57)]), "red", light=.05); c.p(c.L([(120, 48), (128, 40), (136, 41)], 2.4, 1), "bone", light=.2)
    with c.sub(119, 101, 1., rot=-28): c.p(c.B([(-14, 0), (-9, -10), (4, -9), (10, 0), (4, 9), (-9, 10)]), "clay"); c.f(c.E(-2, 0, 3.4), "clay0"); c.p(c.R(8, -2, 33, 2), "fur", rr=1, light=.1); c.p(c.R(32, -4, 39, 3), "fur", rr=1); [c.f(c.R(-9, a, 33, a + .8), "bone5") for a in (-1, 1)]
    c.p(c.L([(104, 92), (100, 102), (112, 106)], 6, 5), "green", light=.1); c.p(c.L([(136, 92), (146, 92), (142, 86)], 6, 5), "green", light=.06); q = random.Random(6)
    for i in range(12): c.p(c.P([(160 + q.uniform(-2, 2), 114 - i * 2.4), (182 + q.uniform(-2, 2), 112.6 - i * 2.4), (183, 115 - i * 2.4), (161, 116.6 - i * 2.4)]), "ivory", rr=1, light=.1)
    for x, y, r in ((72, 104, -16), (58, 86, 24), (196, 92, 18), (84, 126, 8)):
        with c.sub(x, y, 1., rot=r): c.p(c.R(-7, -9, 7, 9), "ivory", rr=1, light=.12); [c.f(c.R(-5, a, 5, a + .8), "bone2") for a in (-6, -2, 2, 6)]; c.d
    for x, R, e in ((16, 1.2, 0), (46, .9, 1), (196, .95, 1), (226, 1.25, 0)):  # the audience, from behind
        with c.sub(x, 140, R): b = c.B([(-16, 4), (-14, -14), (0, -26), (14, -14), (16, 4)]) | (c.E(-7, -25, 4.6) | c.E(7, -25, 4.6) if e else c.P([(-7, -22), (-2, -33), (1, -25), (6, -31), (8, -21)])); c.o(b, "teal2"); c.f(b, "night0")
