from .base import *
from .base import _hash, _sh

G = "act3"


def cracks(c, qs, d=0, ramp="ember"):
    """Glowing magma seams: hot core with a cooler 1px halo. d>0 = hotter."""
    for q in qs:
        c.line([(x, y + 1) for x, y in q], ramp, 2 if d < .5 else 3, over=True)
        c.line(q, ramp, 4 if d < .5 else 5, over=True)


def flame(c, x, y, h, w=6, sway=0.0, ramp="ember", core=True, amb=0.1):
    """Licking flame tongue with a bright heart."""
    c.part(blob([(x - w * .5, y), (x - w * .6, y - h * .3), (x - w * .1 + sway * .5, y - h * .62), (x + sway, y - h, 1), (x + w * .35 + sway * .5, y - h * .55), (x + w * .6, y - h * .25), (x + w * .4, y + 1)]),
           ramp, lo=2, amb=amb, shadow=0, con=1.1)
    if core and h > 7:
        c.part(blob([(x - w * .25, y), (x - w * .25, y - h * .25), (x + sway * .5, y - h * .55, 1), (x + w * .28, y - h * .2), (x + w * .2, y)]), ramp, flat=5, line=None, shadow=0, fixed=True)


def embers(c, pts, p, ramp="ember", rise=2.5):
    for k, (x, y) in enumerate(pts):
        o = ((p.i if p.anim == "idle" else 1) + k) % 4
        c.stamp(x + (o % 2), y - o * rise, ["a"] if k % 2 else ["ab"], keys={"a": (ramp, 5 - o // 2), "b": (ramp, 3)})


@creature("magma_newt", 72, 44, group=G, lunge=8, lean=.04)
def magma_newt(c, p):
    R = "ash"
    w = p.s
    c.part(limb([(44, 30, 7), (56, 33, 5), (66, 28 + w, 3.4), (71, 18 + w * 2, 1.2)]), R, amb=.05)
    for x, d in ((40, 1), (22, -1)):
        c.part(limb([(x, 32, 3.6), (x + 4 * d, 38, 2.8), (x + 2 * d - 2, 42, 2)]), R, amb=-.3)
    b = c.part(blob([(14, 30), (22, 20), (38, 19), (52, 26), (50, 38), (34, 41), (18, 40)]), R, amb=.05, tex=pebbles(.15, 5))
    c.mark(blob([(12, 35), (30, 36), (52, 33), (46, 46), (14, 46)]), "ember", within=b)
    # external gills = little flames
    # head
    with c.at(rot=-p.hit * 6 + w, cx=22, cy=28):
        for x, y, h, a in ((24, 21, 13, 7), (28, 25, 12, 9), (29, 31, 10, 10)):
            with c.at(rot=38 + a * 3, cx=x, cy=y):
                flame(c, x, y, h + p.b * 2 + p.hit * 3, 6, w)
        with c.at(rot=-p.mouth * 18, cx=22, cy=31):
            c.part(blob([(24, 29), (10, 31), (1, 30), (3, 35), (14, 38), (25, 36)]), "ember", amb=-.12)
            c.part(blob([(22, 30), (4, 31), (5, 33), (20, 34)]), "red", hi=2, line=None, shadow=0)
        c.part(blob([(0, 27), (3, 19), (12, 15), (22, 16), (28, 24), (24, 32), (10, 32), (1, 31)]), R, amb=.08, tex=pebbles(.12, 5))
        c.line([(2, 31), (10, 32), (20, 31), (24, 28)], "ember", 3, smooth=True)
        c.px(2, 24, R, 0); c.px(3, 24, R, 0)
        cracks(c, [[(16, 17), (19, 21), (24, 22)], [(6, 19), (9, 17)]], p.b)
        c.part(ell(12, 20, 4.4, 4.4), "gold", amb=.1)
        if p.blink:
            c.line([(8, 20), (16, 20)], R, 0)
        else:
            c.stamp(10, 18, ["kkw", "kkk", "kkk"])
    cracks(c, [[(30, 22), (34, 27), (32, 32)], [(34, 27), (40, 26), (44, 30)], [(42, 21), (45, 25)], [(54, 31), (58, 34), (62, 31)], [(66, 26), (68, 22)]], p.b)
    for x in (34, 40, 46, 52):
        flame(c, x, 22 + abs(x - 40) * .3, 7 + (x % 4) + (p.i + x) % 2 * 2, 4, w, core=False)
    for x, d in ((46, 1), (20, -1)):
        q = -p.hit * 5 if x == 20 else 0
        c.part(limb([(x, 33, 4.4), (x + 5 * d + q, 38, 3.4), (x + 3 * d - 3 + q, 42, 2.2)]), R, amb=.08)
        for k in (-3, 0, 3):
            c.stamp(x + 3 * d - 5 + k + q, 42, ["O"])


@creature("ash_vulture", 72, 72, group=G, lunge=8)
def ash_vulture(c, p):
    R = "ash"
    F = feathers(.24, 6, 5)
    w = p.s
    sp = p.wind * 1 + p.hit * .5
    # perch: a rib bone
    c.part(limb([(14, 71, 2.6), (34, 66, 3), (58, 67, 3), (68, 71, 2.4)]), "bone", amb=-.05)
    c.part(blob([(50, 48), (58, 52), (64, 66 + w, 1), (57, 62), (54, 70, 1), (46, 58)]), R, tex=F, amb=-.1)
    # raised far wing
    c.part(blob([(44, 28), (56, 12 - sp * 10), (66, 14 - sp * 14, 1), (64, 30), (68, 36, 1), (62, 46), (62, 54, 1), (50, 48)]), R, tex=F, amb=-.2, tuft=2, tdir=(1, 1))
    b = c.part(blob([(22, 42), (28, 28), (42, 24), (54, 36), (54, 52), (42, 62), (28, 58)]), R, tex=F, tuft=2, tdir=(1, 2))
    # near wing, hunched shoulder
    c.part(blob([(34, 30), (44, 20 - sp * 10), (56, 26 - sp * 12), (62, 44 - sp * 4, 1), (57, 46), (60, 56, 1), (52, 52), (50, 62, 1), (42, 50), (34, 44)]), R, tex=F, amb=.07)
    for q in ([(54, 40), (59, 54)], [(48, 44), (50, 59)]):
        c.line(q, "ember", 2)
    # legs
    for x, a in ((40, -.15), (33, .05)):
        c.part(limb([(x, 58, 3), (x - 1, 65, 1.6)], smooth=False), "gold", amb=a); c.stamp(x - 4, 64, ["yYy.y", "k.k.k"])
    # ruff
    for k in range(6):
        t = math.radians(200 - k * 36)
        c.part(ell(27 + math.cos(t) * 8, 34 - math.sin(t) * 4, 4.4, 4), "bone", tex=fur(.2, 1, 1), amb=-.05)
    # bald neck S-curve
    q = p.hit * 9
    c.part(limb([(28, 34, 4.4), (19 - q * .3, 30, 3.8), (16 - q * .7, 21 + q * .4, 3.8), (21 - q, 14 + q, 3.8)]), "red", tex=bark(.2, 3))
    with c.at(dx=-q, dy=q, rot=p.s * 2, cx=20, cy=14):
        with c.at(rot=-p.mouth * 24, cx=14, cy=16):
            c.part(blob([(15, 15), (5, 17), (5, 19), (14, 20)]), "stone")
        c.part(blob([(12, 12), (16, 6), (25, 6), (28, 13), (23, 19), (14, 19)]), "red", amb=.06)
        c.part(blob([(15, 9), (6, 9), (0, 14), (1, 22, 1), (6, 17), (15, 17)]), "gold", con=1.1, amb=-.02)
        c.part(ell(13, 8, 2.4, 2), "red", line=None)
        c.px(8, 12, "gold", 0)
        eye(c, 15, 9, "e", 5, "angry", p.blink)
        for a in (-30, -10, 14):
            t = math.radians(a + w * 3)
            c.line([(27, 10), (27 + math.cos(t) * 7, 10 + math.sin(t) * 7)], "ash", 3)
    embers(c, ((60, 12), (54, 8), (66, 26), (8, 40)), p)


@creature("obsidian_beetle", 72, 52, group=G, lunge=9, lean=.03)
def obsidian_beetle(c, p):
    w = p.s
    R = "night"
    for k, (x, fx) in enumerate(((30, 20), (42, 42), (54, 64))):
        c.part(limb([(x, 38, 2.4), ((x + fx) / 2, 34 + (w if k % 2 else -w), 2.2), (fx + 3, 50, 1.2)], smooth=False), "ash", amb=-.2)
    open_ = p.wind * 7 + p.cast * 4
    b = c.part(blob([(24, 38), (26, 22), (40, 10), (56, 14), (67, 28), (67, 42), (46, 47), (28, 45)]), R, con=1.35, amb=-.02)
    # facet reflections
    for q, l in (([(32, 22), (42, 13), (50, 14), (38, 27)], 1), ([(38, 27), (50, 14), (54, 22), (42, 32)], 0), ([(54, 18), (62, 26), (58, 32), (50, 24)], 1), ([(30, 30), (36, 28), (40, 36), (32, 38)], 1), ([(46, 34), (60, 34), (58, 40), (46, 42)], 1)):
        c.mark(poly(q), None, d=l, within=b)
    c.mark(poly([(34, 21), (42, 14), (45, 14), (36, 23)]), "steel", within=b, lev=5)
    c.line([(40, 11), (46, 24), (48, 46)], R, 0, smooth=True)
    c.line([(41, 11), (47, 24), (49, 46)], "ember", 3 + int(p.b), smooth=True)
    cracks(c, [[(56, 40), (60, 36), (66, 37)], [(28, 41), (34, 42), (38, 45)]], p.b)
    # head & rhinoceros horn
    with c.at(rot=p.wind * -10 + p.hit * 14, cx=26, cy=36):
        c.part(blob([(12, 38), (15, 28), (25, 25), (31, 33), (28, 45), (17, 45)]), R, con=1.3)
        c.part(blob([(16, 32), (10, 26), (6, 14), (2, 6, 1), (8, 9, 1), (13, 4, 1), (12, 15), (17, 22), (24, 28)]), R, con=1.35, amb=.05)
        c.line([(9, 10), (11, 20), (16, 27)], "steel", 5, smooth=True)
        c.part(blob([(14, 40), (6, 42 + p.mouth * 2), (2, 38 + p.mouth * 2, 1), (6, 46), (15, 45)]), "ash", amb=.1)
        if p.blink:
            c.line([(15, 35), (19, 35)], "ember", 2)
        else:
            c.stamp(14, 33, ["Oeeo", "oeeO", ".oo."])
    for k, (x, fx) in enumerate(((26, 12), (40, 32), (56, 56))):
        o = (w if k % 2 else -w) - (p.hit * 4 if k == 0 else 0)
        c.part(limb([(x, 42, 2.8), ((x + fx) / 2 - 3, 38 + o, 2.4), (fx, 50.6, 1.3)], smooth=False), "ash", amb=.12)


def _slime(c, p, big):
    w = p.s
    q = p.b * 1.6 - p.wind * 6 + p.hit * 2
    c.part(blob([(4, 55), (6, 40), (14, 24 - q), (30, 14 - q), (48, 16 - q), (62, 32 - q * .5), (68, 50), (64, 55.5), (36, 56)]), "ember", con=1.05, amb=.02)
    inner = c.mark(blob([(12, 50), (18, 32), (32, 22 - q), (48, 28), (58, 44), (52, 53), (28, 54)]), None, d=1)
    # cooling basalt crust plates that drift
    for x, y, r, s in ((22, 24 - q * .8, 8, 1), (42, 18 - q, 9, 2), (56, 32 - q * .5, 7, 3), (12, 42, 6, 4), (60, 48, 6, 5)):
        x += w * .5 * (1 if s % 2 else -1)
        c.part(poly([(x - r, y + 2), (x - r * .5, y - r * .6), (x + r * .5, y - r * .7), (x + r, y), (x + r * .5, y + r * .6), (x - r * .4, y + r * .6)]), "ash", tex=rock(6, .5, .2, s), amb=.05)
    # bubbles
    for k, (x, y) in enumerate(((36, 46), (48, 42), (26, 50))):
        r = 1.5 + ((p.i + k) % 4) * .7
        c.part(ell(x, y, r, r), "ember", flat=5, line="full", shadow=0)
    # face
    if p.blink:
        c.stamp(18, 35, ["kk......kk", ".kkk..kkk."])
    else:
        c.stamp(16, 31, ["kkk.......kkk", "kkkkk...kkkkk", "kkekk...kkekk", ".kkkk...kkkk.", "..kk.....kk.."])
    m = p.mouth
    c.part(blob([(16, 40), (24, 42), (32, 40), (31, 45 + m * 6), (24, 47 + m * 7), (17, 45 + m * 6)]), "red", lo=0, hi=1, line=None, shadow=0)
    c.stamp(18, 41, ["e...e....e", "e...e....e"])
    # drips
    for x, l in ((8, 4), (64, 3)):
        c.part(limb([(x, 50, 2), (x, 53 + l * .3, 2.4)], smooth=False), "ember", line=None)


@creature("lava_slime", 72, 56, group=G, lunge=8, shade=0, breathe=.05)
def lava_slime(c, p):
    _slime(c, p, True)
    embers(c, ((30, 8), (46, 6), (60, 20)), p)


@creature("lava_slimelet", 40, 32, group=G, lunge=7, shade=0, breathe=.06)
def lava_slimelet(c, p):
    w = p.s
    q = p.b * 1.4 - p.wind * 4
    c.part(blob([(4, 31), (5, 20), (13, 9 - q), (25, 8 - q), (34, 18), (37, 30), (20, 32)]), "ember", amb=.04)
    c.mark(blob([(9, 28), (13, 16), (24, 14 - q), (30, 24), (22, 30)]), None, d=1)
    c.part(poly([(14, 11 - q), (17, 4 - q), (26, 4 - q), (31, 10 - q), (24, 14 - q)]), "ash", tex=rock(6, .5, .2, 3), amb=.08)
    flame(c, 21, 5 - q, 7 + (p.i % 2) * 2, 5, w)
    if p.blink:
        c.stamp(9, 19, ["kkk...kkk"])
    else:
        c.stamp(8, 16, [".kk....kk.", "kkkk..kkkk", "kwkk..kwkk", "kkkk..kkkk", ".kk....kk."])
    c.part(ell(14, 25, 2.4, 1.2 + p.mouth * 2), "red", lo=0, hi=1, line=None, shadow=0)


@creature("pachy_monk", 64, 72, group=G, lunge=9, lean=.09)
def pachy_monk(c, p):
    R = "fern"
    w = p.s
    c.part(limb([(42, 52, 6), (53, 57, 4), (62, 56 + w, 1.6)]), "moss")
    # robe
    c.part(blob([(18, 66), (22, 42), (30, 34), (42, 36), (48, 50), (50, 68), (34, 71)]), "ember", hi=4, amb=-.1, tex=bark(.18, 4), con=1.1)
    for x, a in ((26, 0), (40, -.15)):
        c.part(limb([(x, 66, 3.4), (x, 69, 2.6)], smooth=False), "moss", amb=a); c.part(limb([(x, 70, 2.2), (x - 5, 70.4, 2)], smooth=False), "moss", amb=a, line=None)
        c.stamp(x - 8, 70, ["w.w"])
    c.part(blob([(28, 36), (38, 34), (48, 56), (46, 68), (38, 68), (36, 50)]), "red", tex=bark(.18, 4), con=1.1)
    # beads
    for k in range(8):
        t = k / 7
        c.part(ell(21 + 22 * t, 42 + math.sin(t * math.pi) * 9, 1.9, 1.9), "fur", con=1.2)
    c.part(limb([(20, 57, 1.8), (34, 60, 2), (48, 56, 1.8)]), "gold")
    # head: enormous bone dome
    with c.at(dy=p.b * .8 + p.hit * 6, rot=-p.hit * 24 + p.wind * 12, cx=32, cy=36):
        c.part(limb([(32, 40, 6), (29, 32, 6)], smooth=False), "moss")
        with c.at(rot=-p.mouth * 10, cx=26, cy=32):
            c.part(blob([(28, 31), (14, 33), (15, 36), (27, 38)]), "moss", amb=-.1)
        c.part(blob([(10, 30), (12, 24), (20, 18), (36, 18), (44, 26), (40, 34), (28, 35), (12, 34)]), "moss", tex=pebbles(.12, 5))
        c.part(blob([(14, 22), (14, 10), (24, 0), (36, 1), (44, 10), (44, 24), (34, 21), (24, 22)]), "clay", con=1.15, tex=grain(.08, 5))
        c.stamp(20, 6, [".ww", "ww.", "w.."])
        c.line([(28, 3), (31, 9), (29, 13), (33, 17)], "clay", 1)
        for x, y in ((15, 23), (20, 22), (26, 22), (32, 22), (38, 24), (43, 27), (43, 31)):
            c.part(ell(x, y, 1.9, 1.7), "bone", line="sel")
        c.stamp(11, 29, ["k"])
        c.line([(12, 33), (22, 33), (28, 31)], "moss", 0)
        # serene closed eye / opens on attack
        if p.atk > .5 or p.hurt:
            eye(c, 21, 25, "e", 5, "angry", False)
        else:
            c.stamp(20, 27, ["k....k", ".kkkk."])
        c.stamp(33, 27, ["e", "e"])
        # wispy beard
        c.part(blob([(16, 36), (22, 36), (21, 46, 1), (18, 41), (16, 47 + w, 1)]), "bone", line="sel")
    # praying hands / palm strike
    hx, hy = 15 - p.hit * 9 + p.wind * 3, 46
    c.part(limb([(38, 42, 4.6), (28, 52, 4), (hx + 4, hy + 3, 3)]), "ember", hi=4, tex=bark(.18, 3), con=1.1)
    c.part(limb([(hx + 3, hy + 3, 2.6), (hx, hy - 4, 2)], smooth=False), "moss", amb=.1)
    c.stamp(hx - 1, hy - 7, ["w.w"])


@creature("fire_ant_soldier", 76, 60, group=G, lunge=9, lean=.05)
def fire_ant(c, p):
    R = "red"
    w = p.s
    for k, (x, kx, fx) in enumerate(((36, 28, 20), (42, 48, 48), (46, 60, 70))):
        c.part(limb([(x, 40, 2), (kx + 2, 30 + (w if k % 2 else -w), 1.9), (fx + 2, 57, 1)], smooth=False), R, amb=-.25)
    # abdomen: glowing coal
    ab = c.part(blob([(46, 36), (52, 22), (64, 18), (74, 28), (73, 42), (62, 48), (50, 45)]), R, con=1.2)
    for q in ([(52, 24), (56, 34), (54, 46)], [(60, 19), (65, 32), (62, 47)], [(68, 21), (72, 32), (70, 44)]):
        c.line(q, "ember", 3 + int(p.b > .5), smooth=True, over=True); c.line([(x + 1, y) for x, y in q], R, 1, smooth=True, over=True)
    c.part(poly([(72, 40), (76, 46), (70, 45)]), "stone")
    c.part(ell(45, 38, 4, 4), R)
    c.part(blob([(28, 38), (32, 29), (42, 30), (46, 38), (40, 44), (31, 44)]), R, con=1.2)
    # bronze pauldron
    c.part(blob([(29, 33), (36, 25), (46, 30), (45, 36), (37, 33), (31, 37)]), "gold", con=1.2); c.part(poly([(36, 26), (38, 19), (41, 27)]), "gold", con=1.2)
    # shield (far) & spear
    th = -p.hit * 6
    with c.at(rot=w * .8 - p.wind * 8, dx=-p.hit * 14 + p.wind * 8, cx=26, cy=44):
        c.part(limb([(60, 36, 1.2), (-2, 46, 1.2)], smooth=False), "fur")
        c.part(poly([(0, 43), (-14, 48), (1, 49.5)]), "steel", flat=4); c.line([(0, 46), (-12, 48)], "steel", 5)
        c.part(limb([(2, 45, 1.8), (4, 44.6, 1.8)], smooth=False), "ember")
    c.part(limb([(33, 40, 2.2), (27, 48, 2), (20 - p.hit * 8, 45, 1.8)]), R)
    for k, (x, kx, fx) in enumerate(((36, 24, 14), (41, 40, 38), (45, 54, 60))):
        if k == 0:
            continue
        c.part(limb([(x, 42, 2.4), (kx, 32 + (w if k else -w), 2.2), (fx, 58, 1.2)], smooth=False), R, amb=.05)
    c.part(limb([(34, 42, 2.4), (28, 50, 2.2), (24, 58, 1.2)], smooth=False), R, amb=.05)
    # head
    with c.at(rot=p.s * 2 - p.hit * 5, cx=30, cy=32):
        c.part(blob([(8, 26), (12, 15), (24, 11), (34, 18), (35, 30), (26, 37), (13, 36)]), R, con=1.2)
        m = p.mouth * 14
        with c.at(rot=-m, cx=14, cy=34):
            c.part(blob([(18, 32), (8, 36), (0, 34, 1), (4, 41), (16, 40)]), "gold", con=1.2)
        with c.at(rot=m, cx=12, cy=29):
            c.part(blob([(14, 26), (5, 28), (-3, 33, 1), (5, 33), (14, 32)]), "gold", con=1.2, amb=.05)
        # helmet with mohawk of fire
        c.part(blob([(10, 20), (16, 10), (28, 9), (37, 18), (37, 27, 1), (30, 20), (18, 20)]), "gold", con=1.25)
        for x, y, h in ((17, 11, 9), (22, 9, 12), (28, 9, 13), (33, 13, 10)):
            flame(c, x, y + 1, h + (p.i + x) % 2 * 2, 6, 2 + w)
        c.line([(10, 21), (4, 13 + w), (-3, 13 + w)], R, 2); c.line([(12, 20), (7, 9 - w), (0, 6 - w)], R, 3)
        if p.blink:
            c.line([(15, 27), (21, 27)], "stone", 0)
        else:
            c.stamp(14, 23, ["kkkk..", "kkwkk.", ".kkkkk", ".kkkkk", "..kkk."])


@creature("smoke_djinn", 72, 76, group=G, fly=True, shade=0, lunge=8)
def smoke_djinn(c, p):
    R = "ash"
    w = p.s
    # tail of smoke rising from a cracked lamp
    c.part(blob([(26, 75), (28, 68), (40, 66), (54, 68), (60, 64), (62, 67), (52, 75)]), "gold", con=1.25); c.part(blob([(28, 68), (22, 64), (18, 66, 1), (25, 72)]), "gold", con=1.2)
    c.part(limb([(40, 68, 3), (46 + w, 61, 4.6), (38 - w, 54, 7), (40, 46, 10)]), R, tex=grain(.2, 5, p.i % 4), amb=.02)
    for k, (x, y, r) in enumerate(((58, 26, 8), (62, 40, 7), (12, 32, 6), (54, 50, 7), (26, 52, 6))):
        o = math.sin((p.i + k) * math.pi / 2) * 1.2
        c.part(ell(x + o, y - o, r, r * .9), R, amb=-.12 + k * .02)
    # torso
    c.part(blob([(18, 34), (24, 24), (42, 22), (56, 28), (58, 40), (48, 52), (30, 52), (20, 44)]), R, tex=grain(.12, 5, 3), amb=.08)
    c.line([(28, 38), (34, 41), (40, 38)], R, 1, smooth=True); c.line([(34, 41), (34, 48)], R, 1)
    c.part(blob([(20, 30), (28, 26), (40, 38), (38, 44), (30, 40)]), "violet", con=1.1); c.part(ell(37, 41, 2.8, 2.8), "ember", amb=.2)
    # far arm
    c.part(limb([(54, 32, 5), (64, 26 - p.wind * 6, 4.4), (66, 16 + w - p.wind * 8, 3.6)]), R, amb=-.05); c.part(limb([(64, 22 - p.wind * 7 + w * .5, 4.4), (66, 18 + w - p.wind * 8, 4.2)], smooth=False), "gold", con=1.2)
    # head
    with c.at(dy=p.b, rot=-p.hit * 6, cx=36, cy=26):
        c.part(blob([(20, 18), (24, 8), (36, 5), (46, 12), (45, 24), (36, 30), (25, 28)]), R, amb=.12)
        c.part(blob([(40, 10), (48, 4 + w), (56, 8 + w * 2, 1), (52, 12), (58, 18 + w, 1), (44, 20)]), R, amb=-.05)
        # turban of embers
        c.part(blob([(19, 14), (24, 4), (36, 0), (47, 6), (48, 13), (34, 10)]), "violet", con=1.15); c.line([(22, 11), (32, 5), (44, 5)], "violet", 1, smooth=True)
        c.part(ell(27, 8, 2.8, 3.2), "gold", con=1.2); c.px(26, 7, "red", 3); c.px(27, 7, "red", 3); c.px(26, 8, "red", 2)
        flame(c, 29, 4, 9 + p.i % 2 * 2, 5, w)
        if p.blink:
            c.stamp(22, 18, ["ooo...ooo"])
        else:
            c.stamp(21, 16, ["oo.....oo", "oeo...oeo", "oeeo.oeeo", ".oo...oo."])
        c.part(blob([(23, 23), (30, 24), (36, 22), (34, 26 + p.mouth * 3), (26, 27 + p.mouth * 3)]), "ember", hi=5, amb=.2, line=None, shadow=0)
        c.stamp(25, 23, ["k.k.k.k.k"])
        c.part(blob([(28, 28), (34, 28), (30, 38 + w, 1)]), R, amb=-.12)
    # near arm: huge clawed hand
    hx, hy = 10 - p.hit * 9 + p.wind * 4, 42 - p.wind * 16 - p.hit * 8 + w
    c.part(limb([(24, 32, 5.6), (13, 38 - p.wind * 6, 5), (hx, hy, 5)]), R, amb=.1)
    c.part(limb([(hx + 3, hy - 4, 5.2), (hx + 1.5, hy - 1.5, 5.2)], smooth=False), "gold", con=1.2)
    for k, a in enumerate((190, 155, 120, 85)):
        t = math.radians(a)
        c.part(limb([(hx + math.cos(t) * 3, hy + 4 + math.sin(t) * 2, 2.4), (hx + math.cos(t) * 9, hy + 4 + math.sin(t) * 8, 1.2)], smooth=False), R, amb=.12)
        c.px(hx + math.cos(t) * 10, hy + 4 + math.sin(t) * 9, "ember", 4)


@creature("cinder_bat", 76, 52, group=G, fly=True, shade=0, lunge=9)
def cinder_bat(c, p):
    f = ([-1, .2, 1, .2][p.i % 4] if p.anim == "idle" else (-1.1 if p.wind else .5))
    w = p.s

    def wing(s, x, y, amb):
        X = lambda a: x + a * s
        ty = y - 14 + f * 13
        c.part(blob([(X(0), y - 4, 1), (X(10), ty + 2), (X(19), ty - 6, 1), (X(30), ty + 6, 1), (X(27), ty + 16), (X(30), ty + 25, 1), (X(21), ty + 20), (X(18), ty + 28, 1), (X(11), ty + 21), (X(4), y + 10, 1)]), "red", amb=amb, con=1.1)
        for a, b in ((30, 7), (29, 24), (18, 27)):
            c.part(limb([(X(18), ty - 4, 1.3), (X((18 + a) / 2 + 1), ty + b * .45, 1.1), (X(a), ty + b, .7)]), "ash", amb=.1, line=None)
        c.part(limb([(X(0), y, 2.8), (X(9), ty + 5, 2.2), (X(19), ty - 5, 1.6)]), "ash", amb=amb + .1)
        c.stamp(X(19) - 1, ty - 9, ["w", "W"])
    wing(1, 44, 26, -.15)
    c.part(blob([(26, 26), (32, 18), (42, 18), (48, 28), (44, 42), (36, 47), (28, 40)]), "ash", tex=fur(.25, 1, 2), tuft=3, tdir=(1, 2))
    c.mark(blob([(24, 32), (32, 28), (38, 36), (34, 48), (26, 44)]), "ember")
    wing(-1, 30, 26, .03)
    with c.at(rot=w * 2 - p.hit * 5, cx=34, cy=24):
        for q, a in (([(38, 14), (46, -2, 1), (50, 12), (46, 20)], -.05), ([(24, 14), (18, -4, 1), (30, 5), (32, 12)], .05)):
            c.part(blob(q), "ash", amb=a)
        c.part(blob([(41, 13), (45, 3, 1), (47, 12), (45, 17)]), "pink", hi=3, line=None, shadow=0); c.part(blob([(25, 12), (21, 1, 1), (28, 6), (30, 11)]), "pink", hi=3, line=None, shadow=0)
        c.part(blob([(20, 20), (24, 11), (36, 9), (46, 16), (46, 27), (36, 34), (24, 31)]), "ash", tex=fur(.2, 1, 2), amb=.08, tuft=1)
        c.part(blob([(21, 21), (26, 18), (31, 22), (29, 26), (23, 26)]), "pink", amb=-.05); c.stamp(23, 21, ["k..k", "k..k"])
        c.part(blob([(22, 27), (34, 27), (32, 31 + p.mouth * 4), (24, 31 + p.mouth * 4)]), "red", lo=0, hi=1, line=None, shadow=0)
        c.stamp(23, 27, ["ww...ww", "ww...ww", ".w...w."])
        if p.blink:
            c.stamp(21, 17, ["kkk"]); c.stamp(33, 17, ["kkkkk"])
        else:
            c.stamp(20, 14, ["ooo", "eeo", "keo", ".o."]); c.stamp(32, 14, [".oooo.", "oeeeeo", "oekkeo", "oekkeo", ".oooo."])
    c.stamp(33, 46, ["w.w.w"])
    embers(c, ((30, 50), (40, 52), (62, 40), (12, 44)), p)


@creature("ankylo_guard", 92, 56, group=G, lunge=6, lean=.03)
def ankylo_guard(c, p):
    R = "gold"
    w = p.s
    # club tail - swings over on attack
    a = p.hit * 1.0
    c.part(limb([(66, 36, 7), (78, 34, 4.6), (86 - a * 6, 24 - a * 10 + w - p.wind * -6, 3.6), (86 - a * 22, 12 - a * 10 + w * 1.5, 3.4)]), R, tex=scales(.15))
    cx, cy = 86 - a * 26, 9 - a * 10 + w * 1.5
    c.part(blob([(cx - 9, cy), (cx - 5, cy - 8), (cx + 5, cy - 8), (cx + 9, cy), (cx + 5, cy + 7), (cx - 5, cy + 7)]), "stone", tex=rock(7, .5, .2, 4), amb=.1)
    spikes(c, [(cx - 8, cy, 5, 180), (cx, cy - 7, 5, -90), (cx + 8, cy, 5, 0)], "bone", w=5)
    for x in (60, 30):
        c.part(limb([(x, 42, 5.6), (x, 53, 4.6)], smooth=False), R, amb=-.35)
    b = c.part(blob([(18, 38), (24, 22), (42, 13), (60, 18), (72, 32), (68, 46), (44, 49), (24, 47)]), "clay", tex=pebbles(.2, 5), con=1.05)
    c.mark(blob([(18, 42), (44, 43), (72, 40), (64, 54), (24, 54)]), "gold", within=b)
    # osteoderm rows
    for y0, r, n, o in ((20, 3.6, 5, 0), (28, 4, 6, -4), (36, 4, 6, 1)):
        for k in range(n):
            x = 28 + o + k * 8.4
            y = y0 + (x - 45) ** 2 * .012
            c.part(blob([(x - r, y + 2, 1), (x - r * .3, y - r), (x + r, y + 1, 1), (x, y + r * .7)]), "bone", con=1.2, amb=-.05)
    spikes(c, [(26, 42, 8, 150), (38, 46, 7, 130), (52, 46, 7, 60), (66, 42, 8, 35)], "bone", w=6, con=1.1)
    for x in (62, 32):
        c.part(limb([(x, 43, 6.4), (x - 1, 53.4, 5.4)], smooth=False), R, tex=scales(.15))
        c.stamp(x - 6, 54, ["wW.wW.wW"])
    # head with gate-guard kettle helm
    with c.at(dy=p.b * .6, rot=-p.hit * 4, cx=22, cy=36):
        with c.at(rot=-p.mouth * 14, cx=18, cy=40):
            c.part(blob([(20, 38), (6, 41), (7, 45), (20, 46)]), R, amb=-.12)
        c.part(blob([(2, 40), (3, 32), (10, 26), (22, 26), (28, 34), (24, 42), (10, 43)]), R, tex=pebbles(.15, 4))
        c.part(blob([(1, 41, 1), (2, 34), (6, 34), (7, 42)]), "stone", amb=.1)
        spikes(c, [(26, 38, 8, 20), (25, 31, 8, -30)], "bone", w=6)
        eye(c, 10, 31, "o", 5, "angry", p.blink)
        c.part(blob([(0, 30), (12, 26), (30, 28), (32, 31), (14, 30), (1, 33)]), "steel", con=1.2)
        c.part(blob([(6, 28), (8, 20), (18, 17), (26, 22), (27, 29), (14, 27)]), "steel", con=1.25); c.part(poly([(14, 18), (17, 10), (20, 18)]), "red", con=1.2)


@creature("flint_shaman", 60, 72, group=G, lunge=7)
def flint_shaman(c, p):
    """Horned little ceratopsian in a flint mask, with a sparking staff."""
    w = p.s
    R = "teal"
    c.part(limb([(40, 58, 5), (50, 63, 3), (57, 60 + w, 1.2)]), R)
    # fur & leaf cloak
    c.part(blob([(14, 68), (18, 44), (28, 34), (42, 36), (50, 52), (53, 69), (32, 71)]), "fur", tex=fur(.25, 1, 3, 4, 6), tuft=4, tdir=(0, 1))
    c.part(blob([(18, 50), (26, 46), (32, 56), (31, 70), (17, 70)]), "clay", tex=bark(.12, 5)); 
    for y in (54, 60, 66):
        c.stamp(20, y, ["o..o..o.", ".oo.oo.o"])
    for x in (24, 38):
        c.part(limb([(x, 69, 2.4), (x - 5, 69.6, 2)], smooth=False), R); c.stamp(x - 8, 69, ["w.w"])
    # head: crest frill of flint blades
    with c.at(dy=p.b * .8, rot=-p.hit * 6 + w, cx=32, cy=40):
        for k, a in enumerate((-20, -45, -70, -95, -120)):
            t = math.radians(a)
            c.part(poly([(33 + math.cos(t) * 10 - math.sin(t) * 5, 28 + math.sin(t) * 10 + math.cos(t) * 5), (33 + math.cos(t) * 25, 28 + math.sin(t) * 25), (33 + math.cos(t) * 10 + math.sin(t) * 5, 28 + math.sin(t) * 10 - math.cos(t) * 5)]), "stone", tex=rock(5, .6, .2, k), amb=.05)
            c.px(33 + math.cos(t) * 23, 28 + math.sin(t) * 23, "ember", 4)
        c.part(blob([(14, 34), (18, 20), (30, 14), (42, 20), (45, 34), (36, 42), (22, 42)]), R)
        # bone mask
        c.part(blob([(8, 40, 1), (9, 28), (17, 17), (30, 16), (35, 28), (32, 40), (22, 44), (14, 42)]), "bone", con=1.05)
        c.mark(limb([(14, 20, 1), (22, 30, 1), (19, 42, 1)]), "red"); c.mark(limb([(26, 34, 1), (32, 36, 1)]), "red"); c.mark(limb([(26, 37, 1), (32, 39, 1)]), "red")
        c.part(blob([(12, 26), (18, 24), (19, 30), (14, 31)]), "night", lo=0, hi=1, line=None, shadow=0); c.part(blob([(24, 24), (31, 24), (30, 31), (25, 30)]), "night", lo=0, hi=1, line=None, shadow=0)
        if not p.blink:
            c.stamp(14, 27, ["eO", "oo"]); c.stamp(26, 27, ["eO", "oo"])
        c.part(blob([(10, 26), (5, 18), (3, 9, 1), (11, 16), (16, 23)]), "bone", con=1.2); c.part(blob([(27, 20), (26, 10), (30, 1, 1), (33, 12), (33, 20)]), "bone", con=1.2)
        c.part(blob([(9, 33), (5, 32, 1), (9, 38)]), "bone")
        for x in (38, 42):
            c.line([(x, 36), (x + 1 + w * .4, 44)], "gold", 3); c.part(blob([(x - 1, 44), (x + 3, 44), (x + 1 + w * .5, 51, 1)]), "red")
    # staff
    dx = -p.hit * 8 + p.wind * 3
    with c.at(dx=dx, dy=-p.wind * 6 + p.hit * 2, rot=-p.hit * 14, cx=7, cy=52):
        c.part(limb([(9, 71, 1.6), (6, 44, 1.6), (7, 22, 1.6)]), "fur", tex=bark(.2, 3))
        c.part(poly([(2, 24), (0, 12), (7, 2), (13, 11), (12, 23)]), "stone", tex=rock(6, .6, .2, 9), amb=.12)
        cracks(c, [[(7, 5), (5, 11), (8, 16), (6, 22)]], 1)
        flame(c, 7, 5, 10 + p.i % 2 * 3 + p.hit * 6, 7, w)
        c.part(limb([(3, 25, 1.4), (12, 25, 1.4)], smooth=False), "red")
    c.part(limb([(30, 48, 4), (18 + dx * .5, 54, 3.4), (9 + dx, 48 - p.wind * 6, 2.6)]), R, amb=.06)
    embers(c, ((2, 8), (14, 6), (20, 14)), p)


@creature("basalt_hound", 80, 60, group=G, lunge=10, lean=.05)
def basalt_hound(c, p):
    R = "stone"
    T = rock(8, .5, .22, 3)
    w = p.s
    # flame tail
    for k, (x, y, h) in enumerate(((66, 28, 14), (71, 24, 17), (75, 18, 15))):
        flame(c, x, y + 4, h + (p.i + k) % 2 * 3, 9, 3 + w)
    for x in (58, 26):
        c.part(limb([(x, 38, 6), (x + 2, 49, 4), (x, 56, 4)], smooth=False), R, amb=-.3, tex=rock(6, .4, .2, 2)); c.part(limb([(x, 57, 3), (x - 4, 57, 2.8)], smooth=False), R, amb=-.3)
    b = c.part(poly([(20, 30), (28, 20), (44, 22), (62, 22), (71, 32), (68, 44), (54, 42), (40, 48), (24, 44)]), R, tex=T, amb=.04)
    cracks(c, [[(30, 24), (34, 32), (31, 40), (36, 46)], [(34, 32), (44, 34), (50, 30)], [(56, 24), (60, 32), (57, 41)], [(60, 32), (69, 35)]], p.b)
    # mane plates + fire
    for x, y, h in ((28, 18, 11), (36, 18, 13), (44, 20, 10)):
        flame(c, x, y + 4, h + (p.i + x // 4) % 2 * 3, 8, 3 + w)
    for x in (62, 32):
        q = -p.hit * 8 if x == 32 else 0
        c.part(limb([(x, 36, 7.4), (x + 2 + q * .5, 48, 4.8), (x - 1 + q, 56, 4.6)], smooth=False), R, tex=rock(6, .45, .2, 5), amb=.08); c.part(limb([(x - 1 + q, 56.6, 3.4), (x - 6 + q, 57, 3)], smooth=False), R, amb=.1)
        c.stamp(x - 9 + q, 57, ["oOoOo", "O.O.O"])
        cracks(c, [[(x + 1 + q * .5, 40), (x - 1 + q * .6, 46)]], p.b)
    with c.at(dy=p.b * .6, rot=-p.hit * 4, cx=28, cy=28):
        c.part(poly([(28, 16), (36, 4), (38, 18)]), R, amb=-.1)
        with c.at(rot=-p.mouth * 22 - 8, cx=24, cy=30):
            c.part(poly([(26, 28), (4, 31), (3, 36), (14, 40), (28, 38)]), R, tex=rock(7, .4, .2, 7))
            c.part(blob([(24, 29), (6, 32), (8, 34), (22, 34)]), "ember", hi=5, amb=.25, line=None, shadow=0)
            for x in (6, 12, 18):
                c.part(poly([(x - 2, 33), (x + 2, 33), (x, 28)]), "stone", flat=5, line=None)
        c.part(poly([(0, 27), (3, 19), (14, 16), (22, 10), (34, 14), (37, 26), (30, 34), (18, 31), (2, 32)]), R, tex=rock(9, .5, .2, 8), amb=.08)
        c.part(poly([(20, 14), (24, 0), (31, 13)]), R, tex=rock(6, .4, .2, 2), amb=.1)
        for x in (4, 10, 17):
            c.part(poly([(x - 2, 31), (x + 2, 31), (x, 36)]), "stone", flat=5, line=None)
        c.stamp(1, 21, ["kk", "ok"])
        cracks(c, [[(8, 18), (12, 23), (9, 28)], [(28, 14), (30, 22), (35, 24)]], p.b)
        if p.blink:
            c.line([(18, 21), (24, 21)], "ember", 2)
        else:
            c.stamp(16, 18, ["kkk....", ".eekkk.", ".Oeeek.", "..Oeo.."])
    embers(c, ((60, 10), (72, 4), (36, 2)), p)


@creature("molten_mimic", 72, 64, group=G, lunge=9)
def molten_mimic(c, p):
    w = p.s
    o = 8 + p.b * 3 + p.hit * 12 - p.wind * 4 + p.hurt * 2
    # clawed feet
    for x in (18, 32, 52):
        c.part(limb([(x, 56, 3), (x - 1, 61, 2.6)], smooth=False), "ash", amb=.1); c.stamp(x - 5, 61, ["O.O.O", "o.o.o"])
    # interior glow
    c.part(blob([(8, 42), (14, 34 - o), (60, 32 - o), (66, 42), (40, 48)]), "ember", lo=1, hi=3, amb=-.25)
    c.part(blob([(16, 42), (24, 38 - o * .5), (52, 38 - o * .5), (58, 42)]), "ember", lo=4, line=None, shadow=0, amb=.2)
    # treasure inside
    for x, y in ((46, 38), (51, 40), (55, 38), (42, 41)):
        c.part(ell(x, y - 1, 3, 2.4), "gold", con=1.2)
    c.part(blob([(50, 36), (52, 32), (56, 33), (57, 37)]), "pink", con=1.3)
    # lid
    with c.at(rot=o * 1.5, cx=66, cy=36, dy=-o * .35):
        c.part(blob([(4, 35, 1), (5, 22), (12, 13), (36, 10), (60, 13), (68, 22), (68, 35, 1)]), "clay", tex=bark(.0, 3), con=1.05, amb=-.1)
        for y in (18, 24, 30):
            c.line([(8, y), (64, y)], "clay", 1, over=True)
        c.part(blob([(4, 36, 1), (4, 30), (68, 30), (68, 36, 1)]), "stone", amb=.1, tex=grain(.15, 3))
        for x in (11, 57):
            c.part(blob([(x - 3, 36, 1), (x - 3, 20), (x + 1, 11), (x + 5, 12), (x + 4, 24), (x + 4, 36, 1)]), "stone", tex=grain(.15, 3), amb=.12)
        for x, l in ((8, 8), (16, 6), (24, 9), (33, 6), (42, 8), (50, 6)):
            c.part(poly([(x - 3, 35), (x + 3, 35), (x, 35 + l)]), "bone", con=1.2)
        # eyes on lid
        if p.blink:
            c.stamp(18, 23, ["ooooo.....ooooo"])
        else:
            c.stamp(17, 20, ["kkk........kkk", "kkkkk....kkkkk", ".eekk....kkee.", ".ekek....kkke.", "..ee......ee.."])
    # box
    c.part(blob([(5, 41, 1), (67, 41, 1), (65, 59, 1), (8, 59, 1)]), "clay", con=1.05, amb=-.05)
    for y in (47, 53):
        c.line([(8, y), (64, y)], "clay", 1, over=True)
    c.part(blob([(4, 40, 1), (68, 40, 1), (68, 45, 1), (4, 45, 1)]), "stone", tex=grain(.15, 3), amb=.1)
    for x in (10, 58):
        c.part(rect(x, 41, 7, 19), "stone", tex=grain(.15, 3), amb=.1)
        c.px(x + 3, 48, "stone", 5); c.px(x + 3, 54, "stone", 5)
    for x, l in ((13, 6), (21, 8), (29, 6), (38, 8), (47, 6)):
        c.part(poly([(x - 3, 42), (x + 3, 42), (x, 42 - l)]), "bone", con=1.2)
    # lock tongue: lava
    c.part(limb([(34, 42, 4), (26 - p.hit * 4, 48, 4.4), (18 - p.hit * 12, 52 - p.hit * 4 + w, 4), (12 - p.hit * 18, 49 - p.hit * 6 + w * 2, 2)]), "ember", con=1.1, amb=.05)
    cracks(c, [[(40, 46), (44, 51), (41, 57)], [(52, 45), (50, 50)]], p.b)
    drops(c, [(24, 53), (50, 58)], "ember", p)


@creature("carno_champion", 108, 92, group=G, lunge=11, lean=.05)
def carno(c, p):
    R = "red"
    T = pebbles(.16, 5)
    w = p.s
    c.part(limb([(66, 46, 11), (84, 44, 7.5), (97, 37 + w, 4.4), (107, 24 + w * 2, 1.6)]), R, tex=T)
    for x, y in ((74, 40), (82, 39), (90, 36), (98, 31)):
        c.mark(ell(x, y, 1.8, 7, -15), None, d=-1)
    c.part(limb([(88, 42, 8), (92, 40, 7.4)], smooth=False), "gold", con=1.2)
    dleg(c, 42, 56, 91, 9, R, foot=.8, amb=-.3, step=p.hit * 5)
    b = c.part(blob([(28, 44), (40, 30), (62, 32), (74, 46), (66, 62), (46, 66), (32, 60)]), R, tex=T)
    c.mark(blob([(22, 48), (36, 50), (48, 62), (50, 76), (26, 74)]), "gold", within=b)
    # champion's belt & harness
    c.part(limb([(34, 60, 3), (50, 65, 3.6), (68, 58, 3)]), "fur"); c.part(ell(44, 65, 7.4, 6.4), "gold", con=1.25)
    c.stamp(41, 61, ["..k..", ".kkk.", "kkkkk", ".kkk.", ".k.k."])
    c.part(limb([(38, 34, 2.4), (50, 46, 2.4), (62, 58, 2.4)]), "fur")
    spikes(c, [(43, 38, 5, -50), (50, 45, 5, -50), (57, 52, 5, -50)], "steel", w=4)
    dleg(c, 62, 52, 91, 12.5, R, foot=.75, tex=T, step=-p.hit * 5)
    # tiny arm with championship towel
    c.part(limb([(35, 52, 3.2), (29, 56 - p.hit * 5, 2.4), (25, 53 - p.hit * 6, 2)]), R); c.stamp(22, 51 - p.hit * 6, ["w..", "WW.", "w.."])
    # neck
    c.part(limb([(44, 42, 12), (36, 32, 10.5), (34, 24, 9)]), R, tex=T)
    c.part(limb([(24, 36, 3), (34, 41, 3.6), (46, 34, 3.4)]), "stone", hi=4); spikes(c, [(25, 38, 6, 150), (31, 41, 6, 115), (38, 41, 6, 80)], "steel", w=5)
    with c.at(dy=p.b * .9, rot=-p.hit * 5 + p.wind * 7, cx=38, cy=26):
        with c.at(rot=-p.mouth * 22 - 4, cx=36, cy=30):
            c.part(blob([(38, 27), (22, 32), (8, 32), (8, 37), (20, 41), (38, 39)]), R, amb=-.12)
            c.part(blob([(36, 28), (12, 33), (14, 35), (34, 36)]), "pink", hi=3, line=None, shadow=0)
            teeth(c, [(11, 32), (26, 31)], 5, 3, up=True)
        c.part(blob([(6, 26), (7, 17), (16, 11), (28, 6), (42, 9), (47, 22), (42, 33), (28, 34), (8, 33)]), R, tex=T, amb=.05)
        teeth(c, [(9, 33), (30, 34)], 5, 4, big=(0, 2))
        c.stamp(8, 20, ["kk", ".k"])
        c.line([(9, 32), (20, 32), (30, 33), (38, 29)], R, 0)
        # bull horns
        c.part(blob([(32, 12), (34, 2), (44, -6), (50, -8, 1), (46, 2), (43, 13)]), "bone", con=1.25, amb=-.08)
        c.part(blob([(18, 13), (14, 4), (17, -8), (24, -14, 1), (23, -4), (29, 9)]), "bone", con=1.25)
        c.part(limb([(15, 5, 2.2), (24, 5, 2.4)], smooth=False), "gold", con=1.2)
        c.part(blob([(17, 14), (26, 10), (34, 14), (30, 18), (20, 18)]), R, amb=.15, line=None)
        if p.blink:
            eye(c, 20, 15, size=6, blink=True)
        else:
            c.stamp(18, 15, ["kkk.....", "kkkkkk..", ".eekkkk.", ".ekkeo..", "..eeo..."])
        c.line([(30, 20), (36, 26), (34, 31)], "pink", 4); c.line([(35, 18), (40, 24)], "pink", 4)


@creature("obsidian_colossus", 112, 104, group=G, lunge=8, lean=.04)
def colossus(c, p):
    w = p.s
    R = "night"
    g = lambda s, z=11: rock(z, .75, .22, s)
    h = p.b
    # far arm
    c.part(poly([(74, 30), (92, 30), (100, 46 + w), (92, 54 + w), (78, 46)]), R, tex=g(3), amb=-.1)
    c.part(poly([(86, 50 + w), (102, 48 + w), (108, 70 + w), (104, 84 + w), (90, 82 + w), (84, 66 + w)]), R, tex=g(4), amb=-.05)
    for x, a in ((72, -.12), (40, .05)):
        c.part(poly([(x - 9, 68), (x + 11, 68), (x + 14, 90), (x + 16, 103), (x - 14, 103), (x - 11, 88)]), R, tex=g(x), amb=a)
        cracks(c, [[(x - 2, 72), (x + 3, 80), (x - 1, 88), (x + 4, 98)]], h)
    c.part(poly([(26, 28), (44, 18), (72, 20), (88, 32), (82, 58), (70, 76), (40, 76), (30, 56)]), R, tex=g(6, 14), amb=.05)
    # furnace heart
    c.part(blob([(46, 42), (56, 36), (68, 42), (66, 56), (56, 62), (47, 55)]), "ember", lo=2, amb=.1 + h * .1, con=1.1)
    c.part(blob([(51, 45), (57, 41), (63, 45), (61, 53), (56, 57), (51, 52)]), "ember", flat=5, line=None, shadow=0, fixed=True)
    for x in (51, 57, 63):
        c.line([(x, 37), (x, 61)], R, 1)
    cracks(c, [[(46, 44), (38, 38), (32, 40)], [(48, 56), (42, 64), (44, 74)], [(66, 42), (74, 36), (72, 26)], [(66, 54), (74, 60), (72, 70)], [(56, 36), (54, 28), (58, 21)]], h)
    # shard shoulders
    for x, y, l, a, ww in ((78, 26, 22, -50, 12), (86, 32, 18, -25, 11), (72, 22, 18, -75, 10), (34, 24, 18, -120, 11), (27, 30, 16, -150, 10)):
        t = math.radians(a)
        ux, uy = math.cos(t), math.sin(t)
        c.part(poly([(x - uy * ww / 2, y + ux * ww / 2), (x + ux * l, y + uy * l), (x + uy * ww / 2, y - ux * ww / 2)]), R, tex=g(int(x), 8), amb=.15)
        c.line([(x + ux * 3, y + uy * 3), (x + ux * (l - 3), y + uy * (l - 3))], "steel", 4)
    # head: visor slit
    with c.at(dy=h * .8, rot=-p.hit * 6, cx=48, cy=24):
        c.part(poly([(32, 20), (34, 4), (42, -6), (54, -4), (62, 8), (60, 24), (46, 30)]), R, tex=g(9, 9), amb=.12)
        c.part(poly([(38, -2), (34, -14), (45, -5)]), R, tex=g(2, 6), amb=.2); c.part(poly([(50, -4), (56, -16), (59, 2)]), R, tex=g(5, 6), amb=.05)
        c.part(poly([(32, 8), (48, 12), (58, 7), (56, 14), (46, 18), (33, 14)]), "stone", lo=0, hi=0, line=None, shadow=0)
        if not p.blink:
            c.stamp(35, 10, ["ee........ee.", "oeeo....oeeo.", ".ooo...ooo..."])
        c.line([(37, 0), (36, 7)], "steel", 5); c.line([(38, 21), (44, 24), (52, 22)], "ember", 3)
    # near arm: glass greatblade fist
    ax, ay = -p.hit * 12 + p.wind * 8, -p.wind * 18 + p.hit * 4 + w * .7
    c.part(poly([(22, 30), (36, 28), (36, 44), (26 + ax * .3, 54 + ay * .4), (14 + ax * .3, 44 + ay * .3)]), R, tex=g(12), amb=.12)
    with c.at(dx=ax, dy=ay, rot=-p.hit * 20 + p.wind * 10, cx=18, cy=56):
        c.part(poly([(8, 46), (24, 44), (30, 62), (24, 74), (8, 74), (2, 60)]), R, tex=g(14), amb=.15)
        c.part(poly([(4, 68), (22, 70), (18, 88), (4, 103), (-4, 84)]), R, tex=g(15, 10), amb=.25)
        c.line([(2, 72), (-1, 84), (4, 99)], "steel", 5); c.line([(3, 72), (0, 84)], "steel", 4)
        cracks(c, [[(14, 48), (18, 56), (13, 64), (16, 72)]], h)
    embers(c, ((62, 6), (90, 20), (20, 16), (100, 40)), p)


@creature("phoenix_chick", 92, 88, group=G, lunge=9)
def phoenix_chick(c, p):
    w = p.s
    fl = p.i % 2
    # fiery tail
    for k, (a, l) in enumerate(((-10, 26), (-28, 30), (-46, 28), (10, 20))):
        with c.at(rot=90 + a + w * 3, cx=62, cy=58):
            flame(c, 62, 58, l + (fl + k) % 2 * 3, 11, w)
    # egg-shell trousers
    # wings: stubby flames
    up = p.wind * 40 - p.hit * 20 + p.b * 6
    for k, (a, l) in enumerate(((70, 26), (50, 28), (30, 24))):
        with c.at(rot=a - up, cx=60, cy=46):
            flame(c, 60, 46, l + (fl + k) % 2 * 2, 11, 1)
    c.part(blob([(16, 50), (20, 34), (38, 24), (58, 30), (70, 48), (68, 66), (52, 76), (30, 74), (18, 64)]), "ember", tex=feathers(.18, 6, 5), con=1.0, amb=-.02, tuft=2, tdir=(0, 1))
    c.mark(blob([(16, 52), (28, 46), (42, 56), (42, 72), (26, 76), (14, 64)]), "gold")
    # shell bottom
    c.part(poly([(20, 62), (27, 66), (32, 60), (40, 67), (48, 61), (55, 67), (62, 60), (70, 63), (68, 74), (58, 83), (36, 84), (24, 76)]), "bone", con=1.05)
    for x, y in ((32, 73), (44, 77), (56, 72), (62, 68)):
        c.mark(ell(x, y, 2.4, 2), "clay", d=1)
    c.line([(40, 67), (38, 72), (41, 76)], "bone", 1); c.line([(55, 67), (57, 71)], "bone", 1)
    for x in (34, 52):
        c.part(limb([(x, 82, 2), (x - 1, 86, 1.8)], smooth=False), "gold"); c.part(limb([(x + 2, 86.6, 1.4), (x - 7, 86.8, 1.2)], smooth=False), "gold")
    # near wing
    with c.at(rot=-up * .8, cx=48, cy=46):
        for k, (x, y, l) in enumerate(((66, 56, 8), (62, 62, 8), (56, 65, 7))):
            c.part(blob([(48, 44, 1), (x, y - 7), (x + 5, y, 1), (x - 6, y + 2)]), "red" if k % 2 else "ember", con=1.1)
        c.part(blob([(40, 44), (48, 38), (60, 44), (58, 54), (46, 54)]), "ember", tex=feathers(.2, 5, 4), amb=.08)
    # crest fire
    with c.at(dy=p.b * 1.2, rot=-p.hit * 8, cx=38, cy=36):
        for k, (x, y, h, s) in enumerate(((52, 16, 20, 7), (44, 10, 25, 6), (36, 8, 24, 3), (28, 11, 16, 0))):
            flame(c, x, y + 4, h + (fl + k) % 2 * 4, 11, s + w)
        c.part(blob([(14, 26), (18, 12), (32, 5), (48, 9), (56, 22), (52, 36), (36, 42), (20, 38)]), "ember", tex=feathers(.14, 6, 5), amb=.04)
        c.part(blob([(14, 27), (20, 20), (32, 20), (38, 28), (32, 38), (20, 37)]), "gold", line=None, shadow=0, amb=.05)
        with c.at(rot=-p.mouth * 28, cx=17, cy=31):
            c.part(blob([(19, 29), (8, 32), (12, 36), (20, 36)]), "clay", amb=-.15)
        c.part(blob([(20, 24), (12, 24), (3, 31, 1), (11, 31), (20, 31)]), "clay", con=1.1)
        c.px(12, 27, "clay", 0)
        if p.blink:
            c.stamp(24, 25, ["k......k", ".kkkkkk."])
        else:
            c.stamp(22, 17, ["kkkk......", ".kkkkkk...", ".wwkkkkkk.", "wwwkkkkkk.", "wwkkkkkkk.", "kkkkkkwkk.", "kkkkkwwkk.", ".krrrrkk..", "..kkkk...."])
        c.part(ell(35, 32, 3, 1.8), "pink", line=None, shadow=0)
    embers(c, ((16, 10), (70, 14), (80, 30), (8, 44)), p)


@creature("ash_witch", 104, 104, group=G, lunge=8, lean=.05)
def ash_witch(c, p):
    """Spinosaur witch: sail like a cathedral window, hooked staff, cauldron-green spit."""
    R = "violet"
    w = p.s
    # tail
    c.part(limb([(66, 80, 10), (84, 90, 7), (98, 88 + w, 4), (103, 76 + w * 2, 1.4)]), R, tex=scales(.12), amb=-.05)
    # sail
    sl = c.part(blob([(40, 56), (38, 28), (46, 12, 1), (53, 16), (60, 6, 1), (66, 14), (76, 10, 1), (80, 22), (90, 24, 1), (88, 38), (94, 48, 1), (84, 62), (72, 78), (48, 74)]), "ember", con=.9, amb=-.02)
    c.mark(blob([(44, 60), (46, 34), (62, 24), (78, 34), (80, 54), (66, 72)]), "pink", within=sl)
    for x0, y0, x1, y1 in ((46, 60, 46, 13), (52, 62, 60, 8), (59, 66, 75, 12), (65, 70, 89, 26), (69, 74, 92, 48)):
        c.line([(x0, y0), (x1, y1)], "violet", 1, over=True, w=2)
    # robes
    c.part(blob([(24, 102), (28, 70), (38, 52), (54, 52), (66, 68), (74, 90), (80, 103), (50, 103.5)]), "ash", tex=bark(.2, 5), con=1.15, amb=.05)
    c.part(blob([(26, 102), (30, 74), (38, 66), (44, 80), (42, 103)]), "violet", tex=bark(.12, 4), hi=4)
    c.part(limb([(30, 76, 2), (46, 80, 2.4), (66, 74, 2)]), "gold", con=1.1)
    for x, y in ((40, 83), (47, 86), (54, 83)):
        c.part(blob([(x - 2, y - 2), (x + 3, y - 2), (x + 3, y + 3), (x + .5, y + 5), (x - 2, y + 3)]), "bone"); c.px(x - 1, y, "stone", 0); c.px(x + 1, y, "stone", 0)
    c.speckle(blob([(24, 94), (80, 94), (80, 104), (24, 104)]).fn(c)[0] & (c.ramp == RID["ash"]), "ember", .74, 4, 3, d=1)
    c.stamp(26, 101, ["w.w.w"]); c.stamp(50, 101, ["w.w.w"])
    # neck
    c.part(limb([(46, 58, 9), (38, 48, 7), (40, 36, 6.4)]), R, tex=scales(.12))
    c.part(limb([(34, 58, 3), (44, 61, 4), (56, 56, 3.6)]), "fur", tex=fur(.25, 1, 2), tuft=4, tdir=(0, 1))
    # head: long crocodile snout
    with c.at(dy=p.b, rot=-p.hit * 6 + p.wind * 6, cx=42, cy=34):
        with c.at(rot=-p.mouth * 16 - 4, cx=38, cy=36):
            c.part(blob([(40, 34), (22, 38), (4, 39), (4, 43), (20, 45), (40, 43)]), R, amb=-.15)
            c.part(blob([(38, 35), (8, 40), (10, 41), (36, 40)]), "fern", hi=4, line=None, shadow=0)
            teeth(c, [(7, 39), (30, 37)], 5, 2, up=True)
        c.part(blob([(0, 36), (2, 30), (10, 29), (24, 27), (34, 20), (46, 22), (52, 32), (46, 42), (34, 40), (18, 38), (2, 39)]), R, tex=scales(.1), amb=.05)
        teeth(c, [(4, 38), (32, 40)], 5, 3, big=(0, 3))
        c.stamp(3, 32, ["kk"]); c.line([(12, 33), (24, 32)], R, 1)
        c.part(blob([(37, 41), (44, 41), (42, 52, 1), (39, 47), (36, 53, 1)]), "bone", line="sel")
        if p.blink:
            eye(c, 32, 27, size=6, blink=True)
        else:
            c.stamp(30, 25, ["kkkk....", ".kkkkkk.", ".GGkGGk.", ".GkkGgk.", "..GGgk..", "...kk..."])
        # wide crooked hat
        c.part(blob([(16, 22), (30, 17), (48, 17), (64, 24), (68, 29, 1), (48, 25), (32, 25)]), "ash", con=1.2, amb=.08)
        c.part(blob([(30, 20), (36, 4), (46, -10), (60, -12 + w), (66, -4 + w, 1), (57, -5 + w), (52, 6), (54, 21), (42, 18)]), "ash", con=1.2, amb=.1, tex=bark(.12, 4))
        c.part(limb([(31, 18.5, 2), (42, 16.5, 2.2), (54, 20, 2)]), "ember", con=1.1); c.part(rect(39, 13, 6, 7), "gold", con=1.2); c.part(rect(41, 15, 2, 3), "ash", lo=0, hi=0, line=None)
        c.line([(38, 2), (42, 4)], "ash", 1); c.line([(40, 6), (45, 7)], "ash", 1)
    # staff with skull lantern
    dx = -p.hit * 9 + p.wind * 3
    with c.at(dx=dx, dy=-p.wind * 6, rot=-p.hit * 12 + w * .5, cx=14, cy=74):
        c.part(limb([(16, 103, 1.8), (14, 76, 1.9), (15, 54, 1.8), (10, 46, 1.8), (3, 49, 1.3)]), "fur", tex=bark(.25, 3))
        c.line([(3, 50), (3, 55)], "gold", 3)
        c.part(blob([(-3, 58), (-1, 54), (7, 54), (9, 59), (7, 65), (0, 65)]), "bone", con=1.1); c.stamp(-1, 58, ["GG..GG", "GY..YG", "......", "k.k.k."])
        flame(c, 3, 55, 10 + p.i % 2 * 2 + p.hit * 5, 7, w, "fern")
    c.part(limb([(40, 66, 5.6), (26 + dx * .5, 76, 5), (15 + dx, 74 - p.wind * 6, 3)]), "ash", con=1.15, amb=.1, tex=bark(.15, 4)); c.part(limb([(17 + dx, 74 - p.wind * 6, 2.8), (13 + dx, 73 - p.wind * 6, 2.6)], smooth=False), R, amb=.1)
    c.stamp(10 + dx, 71 - p.wind * 6, ["ww", ".."]); c.stamp(10 + dx, 74 - p.wind * 6, ["ww"])
    embers(c, ((8, 38), (92, 18), (74, 4), (24, 60)), p)


@creature("tyrant", 172, 136, group=G, lunge=14, lean=.05)
def tyrant(c, p):
    """The Tyrant: Rexa grown huge, scarred, crowned; wears the other half of her scarf."""
    R = "red"
    T = pebbles(.18, 6)
    w = p.s
    h = p.b
    c.part(limb([(104, 66, 20), (132, 62, 13), (152, 50 + w, 8), (171, 28 + w * 2, 2.4)]), R, tex=T)
    for x, y in ((118, 50), (128, 49), (138, 46), (148, 41), (157, 34)):
        c.mark(ell(x, y + 6, 2.4, 11, -18), "ash")
    dleg(c, 66, 82, 135, 15, R, foot=.8, amb=-.3, step=p.hit * 7)
    b = c.part(blob([(42, 64), (58, 44), (88, 42), (114, 56), (116, 80), (96, 98), (68, 100), (48, 88)]), R, tex=T)
    c.mark(blob([(34, 68), (52, 72), (72, 92), (80, 116), (40, 114)]), "ash", d=1, within=b)
    for y in (78, 85, 92):
        c.line([(46, y - 2), (58, y), (68, y + 4)], "ash", 1, smooth=True, over=True)
    # basalt armour plates + magma seams along back
    for k, (x, y, l, a) in enumerate(((60, 46, 13, -112), (70, 42, 17, -100), (81, 41, 20, -88), (92, 43, 19, -76), (102, 48, 17, -64), (112, 54, 14, -56), (122, 55, 12, -52), (132, 54, 10, -48))):
        spikes(c, [(x, y + 4, l + w * .3, a)], "stone", w=12, tex=rock(6, .5, .2, k), amb=.08)
        c.px(x, y + 2, "ember", 4); c.px(x + 1, y + 2, "ember", 5)
    cracks(c, [[(70, 56), (78, 64), (74, 74)], [(78, 64), (90, 62), (98, 70)], [(98, 70), (96, 80)], [(108, 62), (118, 66), (124, 60)]], h)
    dleg(c, 98, 78, 135, 20, R, foot=.75, tex=T, step=-p.hit * 6)
    cracks(c, [[(96, 72), (102, 80), (98, 88)], [(102, 80), (110, 82)]], h)
    c.part(limb([(97 - p.hit * 3, 119, 6.6), (103 - p.hit * 3, 117, 6.6)], smooth=False), "gold", con=1.2)
    # arms: small like hers, but clad in iron
    a = p.hit * 5
    c.part(limb([(56, 80, 5), (46, 87 - a, 3.8), (39, 83 - a * 1.5, 3)]), R); c.part(limb([(50, 85 - a * .6, 4.6), (45, 87 - a, 4.4)], smooth=False), "steel", con=1.2)
    c.stamp(34, 80 - a * 1.5, ["ww..", ".WW.", "ww..", ".WW.", "ww.."])
    # neck
    c.part(limb([(64, 66, 20), (54, 48, 17), (54, 36, 15)]), R, tex=T)
    # the other half of the scarf, burnt
    c.part(limb([(38, 60, 4), (50, 67, 5.4), (68, 64, 5.6), (78, 52, 4.4)]), "teal", con=1.15, tex=bark(.12, 4))
    c.part(blob([(74, 52), (88, 50 + w), (104, 42 + w * 1.6, 1), (99, 51 + w), (107, 54 + w * 1.6, 1), (90, 61 + w), (76, 60)]), "teal", con=1.15, tex=bark(.12, 4))
    c.line([(40, 63), (50, 70), (68, 68)], "teal", 1, smooth=True)
    for x, y in ((104, 42), (106, 53)):
        c.px(x, y + w * 1.6, "ember", 4)
    # head
    with c.at(dy=h * 1.2 + p.hit * 4 - p.wind * 3, rot=-p.hit * 6 + p.wind * 9, cx=60, cy=40):
        with c.at(rot=-p.mouth * 20 - 5, cx=58, cy=48):
            c.part(blob([(62, 42), (36, 50), (12, 50), (8, 55), (14, 63), (38, 66), (62, 62)]), R, tex=T, amb=-.12)
            c.part(blob([(58, 44), (16, 51), (18, 55), (54, 57)]), "pink", hi=3, line=None, shadow=0)
            c.part(blob([(54, 48), (36, 48), (24, 50), (36, 55), (52, 54)]), "ember", hi=4, line=None, shadow=0)
            teeth(c, [(15, 51), (48, 47)], 7, 5, up=True, big=(0, 2))
        c.part(blob([(4, 38), (6, 24), (20, 18), (32, 14), (46, 6), (64, 8), (76, 24), (74, 44), (62, 56), (44, 52), (26, 50), (8, 52)]), R, tex=T, amb=.05)
        c.mark(blob([(3, 44), (24, 46), (44, 48), (44, 56), (3, 56)]), "ash", d=1)
        teeth(c, [(9, 51), (48, 52)], 7, 7, big=(0, 2, 4))
        c.line([(8, 50), (26, 49), (46, 51), (58, 49), (66, 42)], R, 0)
        c.stamp(7, 28, ["kkk", ".kk", "..k"])
        for q in ([(16, 24), (22, 28)], [(20, 21), (27, 26)], [(14, 34), (24, 35)]):
            c.line(q, R, 1)
        # brow
        c.part(blob([(32, 20), (44, 10), (60, 12), (62, 22), (48, 22)]), "stone", tex=rock(7, .4, .2, 3), amb=.1)
        if p.blink:
            eye(c, 38, 24, size=7, blink=True)
        else:
            c.stamp(35, 21, ["kkkkk......", "kkkkkkkk...", ".eeekkkkkk.", ".oeekkeokk.", ".ooekkeek..", "..ooeeek...", "...kkkk...."])
        # mirror of Rexa's scar - over the blind side, plus torn cheek
        for q in ([(56, 14), (52, 24), (54, 34)], [(59, 18), (56, 26), (58, 32)], [(62, 38), (68, 44)], [(60, 42), (66, 48)]):
            c.line(q, "pink", 4)
        # iron-and-bone crown
        for x, y, l, a in ((41, 13, 15, -108), (50, 9, 19, -96), (59, 9, 19, -82), (68, 15, 15, -66)):
            spikes(c, [(x, y + 2, l, a)], "gold", w=9, con=1.3)
        c.part(limb([(36, 17, 2.8), (48, 10, 3.2), (60, 10.5, 3.2), (72, 21, 2.8)]), "gold", con=1.25)
        for x, y in ((43, 13), (54, 10), (65, 15)):
            c.part(ell(x, y, 2, 2.2), "red", amb=.25)
        c.part(blob([(70, 26), (78, 18, 1), (79, 28), (86, 26, 1), (80, 36), (84, 40, 1), (74, 42)]), "ash", con=1.2)
    embers(c, ((30, 14), (90, 20), (140, 24), (20, 80), (120, 32)), p)


@creature("volcano_heart", 152, 136, group=G, lunge=5, lean=.03, breathe=.03)
def volcano_heart(c, p):
    """A living heart the size of a house, plumbed into the mountain."""
    w = p.s
    beat = [0, 1, .35, .1][p.i] if p.anim == "idle" else (1.2 if p.hit else 0)
    # rock cradle, back
    c.part(poly([(4, 136), (12, 104), (26, 90), (34, 60), (46, 86), (76, 78), (110, 84), (122, 54), (128, 90), (142, 106), (149, 136)]), "ash", tex=rock(13, .5, .22, 4), amb=-.08)
    # vessels
    for q, r in (([(56, 40, 9), (46, 22, 8), (28, 16, 7), (14, 28, 6), (10, 60, 6), (14, 104, 7)], "red"), ([(98, 40, 9), (110, 20, 8), (128, 18, 7), (140, 36, 6), (142, 74, 6), (136, 110, 7)], "red"), ([(82, 34, 9), (84, 14, 9), (78, -2, 10)], "clay")):
        c.part(limb(q), r, tex=rock(9, .3, .15, 3), con=1.05)
    c.part(ell(78, -3, 10, 4), "ember", flat=4, line="sel"); c.part(ell(78, -3, 7, 2.4), "ember", flat=5, line=None, shadow=0)
    for k, x in enumerate((72, 78, 85)):
        flame(c, x, 0, 13 + (p.i + k) % 2 * 5 + beat * 4 + p.hit * 6, 9, w)
    cracks(c, [[(28, 13), (22, 18), (14, 22)], [(8, 50), (12, 60), (8, 70)], [(128, 14), (134, 20), (142, 28)], [(141, 56), (145, 66), (140, 78)]], beat)
    g = 1 + beat * .035 - p.wind * .05
    with c.at(sx=g, sy=g, cx=76, cy=80):
        # lobes
        c.part(blob([(80, 40), (100, 30), (118, 42), (118, 68), (100, 96), (80, 116), (70, 90)]), "red", tex=grain(.12, 8, 2), con=1.05, amb=-.05)
        c.part(blob([(78, 46), (62, 30), (40, 34), (30, 56), (38, 82), (58, 106), (78, 122), (94, 100), (98, 70)]), "red", tex=grain(.12, 8, 5), con=1.05, amb=.03)
        # obsidian scabs
        for x, y, r, s in ((46, 44, 11, 1), (108, 50, 10, 2), (92, 92, 10, 3), (54, 90, 9, 4), (74, 48, 8, 5), (36, 66, 7, 6)):
            c.part(poly([(x - r, y + 2), (x - r * .6, y - r * .7), (x + r * .3, y - r * .8), (x + r, y - r * .1), (x + r * .6, y + r * .7), (x - r * .4, y + r * .6)]), "ash", tex=rock(7, .55, .2, s), amb=.1)
        cracks(c, [[(58, 42), (64, 52), (58, 60)], [(64, 52), (72, 58)], [(84, 40), (90, 52), (86, 62), (94, 72), (90, 82)], [(90, 52), (100, 58), (104, 66), (112, 66)], [(42, 58), (48, 68), (44, 76)], [(66, 92), (72, 102), (78, 114)], [(100, 78), (106, 76)]], beat)
        # face: furnace grate
        if p.blink:
            for x in (46, 74):
                c.line([(x, 68), (x + 8, 70), (x + 16, 67)], "ember", 3, w=2)
        else:
            for x, s in ((46, 1), (74, -1)):
                pts = [(x, 60), (x + 8, 66), (x + 17, 68), (x + 14, 76), (x + 4, 75)] if s > 0 else [(x, 68), (x + 9, 66), (x + 17, 60), (x + 14, 75), (x + 4, 76)]
                c.part(blob(pts), "ember", flat=4, line="full", shadow=0, fixed=True)
                c.part(ell(x + 7 - p.hit, 71, 3.4, 3), "ember", flat=5, line=None, shadow=0, fixed=True)
                c.part(ell(x + 6 - p.hit, 71, 1.4, 2.4), "stone", flat=0, line=None, shadow=0, fixed=True)
        m = p.mouth * 7 + beat
        c.part(blob([(48, 84), (58, 86), (68, 88), (80, 86), (90, 82), (86, 95 + m), (70, 100 + m), (54, 95 + m)]), "ember", lo=4, amb=.2, line="full", shadow=0)
        for x, y, l in ((52, 85, 7), (60, 87, 8), (68, 88, 7), (76, 87, 8), (84, 84, 7)):
            c.part(poly([(x - 3, y), (x + 3, y), (x, y + l)]), "ash", hi=3, amb=.1)
        for x, y, l in ((58, 97 + m, 6), (67, 100 + m, 7), (77, 98 + m, 6)):
            c.part(poly([(x - 3, y), (x + 3, y), (x, y - l)]), "ash", hi=3, amb=.1)
    # front rock & lava pool
    c.part(poly([(0, 136), (8, 118), (22, 112), (34, 122), (50, 114), (64, 124), (90, 124), (102, 113), (118, 121), (132, 111), (146, 120), (152, 136)]), "stone", tex=rock(12, .5, .22, 9), amb=.02)
    c.part(blob([(40, 136), (52, 128), (76, 126), (102, 128), (114, 136)]), "ember", lo=3, amb=.1, line=None)
    for k, (x, y) in enumerate(((60, 132), (80, 130), (96, 133))):
        r = 1.2 + ((p.i + k) % 4) * .8
        c.part(ell(x, y, r * 1.3, r), "ember", flat=5, line=None, shadow=0)
    embers(c, ((36, 40), (118, 32), (64, 14), (98, 8), (22, 96), (134, 96)), p, rise=3)


def _ptero(c, p, R, belly, acc, tw):
    """Dusk (a): lean, crescent crest, attacks low. Dawn (b): broad, sunburst crest, wings high."""
    w = p.s
    f = ([-1, 0, 1, 0][p.i % 4] if p.anim == "idle" else (-1.2 if p.wind else .5)) * (1 if tw == "a" else -1)

    def wing(s, x, y, amb):
        X = lambda q: x + q * s
        ty = y - 24 + f * 16
        c.part(blob([(X(-2), y - 6, 1), (X(14), ty + 12), (X(26), ty - 6, 1), (X(48), ty + 8, 1), (X(58), ty + 30 + f * 4, 1), (X(38), ty + 26), (X(22), y + 6 + f * 2), (X(8), y + 14, 1)]), acc, amb=amb, con=1.0, tex=grain(.1, 7))
        for q in ((46, 10, 24, y - ty + 0), (36, 24, 14, 26)):
            c.line([(X(26), ty - 4), (X(q[0]), ty + q[1] + 8)], acc, 1, smooth=False, over=True)
        c.part(limb([(X(0), y, 6), (X(14), ty + 14, 4), (X(26), ty - 5, 3), (X(44), ty + 6, 1.8), (X(58), ty + 29 + f * 4, .8)]), R, amb=amb + .05)
        for k in range(3):
            c.stamp(X(27) - 1 + k * 2 * s, ty - 8 - k % 2, ["w", "W"])
    wing(1, 72, 52, -.15)
    # tail & legs
    c.part(limb([(76, 66, 6), (90, 76, 3), (102, 80 + w, 1.4)]), R)
    c.part(blob([(100, 78 + w), (108, 72 + w, 1), (113, 81 + w, 1), (106, 88 + w, 1)]), acc, con=1.1)
    for x, a in ((74, -.2), (66, 0)):
        c.part(limb([(x, 66, 4.4), (x + 6, 76, 2.8), (x + 2 - p.hit * 6, 86 - p.hit * 4, 2)]), R, amb=a); c.stamp(x - 2 - p.hit * 6, 86 - p.hit * 4, ["w.w.w", "W.W.W"])
    b = c.part(blob([(46, 48), (58, 40), (76, 46), (84, 60), (74, 70), (56, 68), (46, 60)]), R, tex=fur(.15, 2, 2, 5, 5))
    c.mark(blob([(42, 54), (56, 58), (74, 66), (66, 76), (44, 70)]), belly, within=b)
    wing(-1, 62, 52, .04)
    # neck
    c.part(limb([(54, 54, 8.4), (44, 48, 6), (38, 38, 5.6), (40, 30, 5.4)]), R, tex=fur(.15, 2, 2, 5, 5))
    c.part(limb([(33, 44, 2.6), (41, 48, 3), (50, 44, 2.8)]), "gold", con=1.2); c.part(ell(38, 50, 3, 3.4), acc, con=1.2, amb=.1)
    with c.at(rot=-p.hit * 6 + p.wind * 8 + w, cx=42, cy=30):
        if tw == "a":   # crescent moon crest
            c.part(blob([(40, 22), (52, 14), (62, 0), (62, -14, 1), (72, 0), (68, 16), (54, 28), (44, 30)]), "violet", con=1.15)
            c.mark(blob([(46, 24), (58, 14), (65, -4), (68, 6), (62, 18), (52, 26)]), "pink")
        else:           # sun-ray crest
            for k, a in enumerate((-105, -80, -56, -32, -8)):
                t = math.radians(a)
                c.part(blob([(42 - math.sin(t) * 5, 24 + math.cos(t) * 5), (42 + math.cos(t) * 26, 24 + math.sin(t) * 26, 1), (42 + math.sin(t) * 5, 24 - math.cos(t) * 5)]), "gold" if k % 2 else "ember", con=1.2)
        with c.at(rot=-p.mouth * 18 - 2, cx=38, cy=32):
            c.part(blob([(42, 30), (24, 34), (2, 38, 1), (22, 38), (40, 37)]), "stone" if tw == "a" else "clay", amb=.05)
            c.part(blob([(38, 31), (12, 36), (36, 35)]), "pink", hi=3, line=None, shadow=0)
        c.part(blob([(34, 24), (40, 19), (50, 23), (51, 32), (42, 36), (34, 34)]), R, amb=.08)
        c.part(blob([(38, 22), (24, 25), (6, 31), (-4, 37, 1), (18, 34), (38, 33)]), "stone" if tw == "a" else "clay", con=1.1, amb=.12)
        c.line([(30, 27), (20, 29)], "stone", 0)
        eye(c, 36, 24, "V" if tw == "a" else "e", 6, "angry", p.blink)


@creature("pterodactyl_twins_a", 124, 96, group=G, fly=True, shade=0, lunge=10, lean=.04)
def ptero_a(c, p):
    with c.at(dx=2):
        _ptero(c, p, "night", "steel", "violet", "a")
    for k, (x, y) in enumerate(((20, 14), (100, 12), (110, 50))):
        c.stamp(x, y + (p.i + k) % 4, [".w.", "wWw", ".w."] if (p.i + k) % 2 else ["w"])


@creature("pterodactyl_twins_b", 124, 96, group=G, fly=True, shade=0, lunge=10, lean=.04)
def ptero_b(c, p):
    with c.at(dx=2):
        _ptero(c, p, "gold", "bone", "ember", "b")
    embers(c, ((14, 20), (104, 16), (112, 54), (30, 84)), p)
