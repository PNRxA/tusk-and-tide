from .act3 import cracks, flame, embers
from .base import *
from .base import _hash, _sh

G = "act4"


def starfield(c, m, n=26, seed=1, p=None):
    """Tiny stars inside an already painted void mask; they twinkle over the idle loop."""
    ys, xs = np.where(m)
    if len(ys) == 0:
        return
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max(), ys.max()
    for k in range(n):
        x = int(x0 + _hash(k, 1, seed) * (x1 - x0))
        y = int(y0 + _hash(k, 2, seed) * (y1 - y0))
        if not (0 < x < c.w - 1 and 0 < y < c.h - 1) or not m[y, x] or c.fix[y, x]:
            continue
        tw = (k + (p.i if p else 0)) % 4
        c.ramp[y, x], c.lev[y, x], c.fix[y, x] = RID["bone" if k % 3 else "pink"], 5 if tw else 3, True
        if k % 7 == 0 and tw < 2:
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if m[y + b, x + a]:
                    c.ramp[y + b, x + a], c.lev[y + b, x + a] = RID["violet"], 4


@creature("void_hyrax", 92, 88, group=G, lunge=10)
def void_hyrax(c, p):
    """Cousin Zero: what a hyrax looks like after 66 million years of staring at the star."""
    R = "night"
    T = fur(.22, 1, 2)
    w = p.s
    f = p.i % 2
    # aura of void flame
    for k, (x, y, h) in enumerate(((74, 60, 26), (68, 44, 28), (58, 26, 28), (46, 16, 26), (32, 14, 20), (78, 76, 20))):
        flame(c, x, y, h + (f + k) % 2 * 4 + p.cast * 4, 16, 4 + w, "violet", core=False, amb=-.05)
    # orbiting rocks
    for k in range(3):
        a = math.radians((p.i * 20 if p.anim == "idle" else 0) + k * 120 + 20)
        x, y = 46 + math.cos(a) * 42, 40 + math.sin(a) * 12
        c.part(poly([(x - 4, y), (x - 1, y - 4), (x + 4, y - 2), (x + 3, y + 3), (x - 2, y + 4)]), "stone", tex=rock(5, .5, .2, k))
    b = c.part(blob([(26, 54), (38, 46), (56, 48), (70, 62), (72, 80), (58, 87), (32, 87), (22, 74)]), R, tex=T, tuft=3, tdir=(1, 2), amb=.02)
    # chest rift full of stars
    r = c.part(blob([(26, 60), (36, 56), (42, 66), (38, 80), (28, 82), (22, 72)]), "violet", lo=0, hi=1, amb=-.4)
    starfield(c, r, 16, 3, p)
    c.part(blob([(34, 80), (46, 75), (56, 80), (54, 87.4), (30, 87.6), (30, 84)]), R, tex=T, amb=.06); c.stamp(30, 85, ["V.V.V", "V.V.V"])
    # broken satchel strap (family resemblance)
    c.line([(32, 56), (44, 66), (60, 74)], "pink", 1, w=2); c.line([(32, 55), (44, 65), (60, 73)], "pink", 3)
    # head
    with c.at(dy=p.b * .8, rot=p.mouth * 4 - p.hit * 5 + p.wind * 6, cx=46, cy=46):
        c.part(ell(26, 20, 5, 6), R, amb=-.15)
        c.part(blob([(28, 22), (30, 10, 1), (36, 16), (40, 4, 1), (45, 13), (53, 4, 1), (54, 14), (63, 9, 1), (58, 26)]), R, tex=T, amb=.05)
        h = c.part(blob([(8, 42), (14, 30), (28, 18), (46, 14), (62, 22), (68, 38), (62, 52), (46, 58), (24, 56), (11, 50)]), R, tex=T, tuft=3, tdir=(2, 1), amb=.06)
        c.part(blob([(8, 42), (24, 38), (38, 43), (42, 52), (30, 59), (14, 55), (7, 48)]), "steel", tex=fur(.12, 1, 1), line=None, shadow=0, amb=-.05)
        m = p.mouth
        c.part(blob([(10, 48), (22, 50), (34, 48), (31, 53 + m * 8), (21, 55 + m * 9), (12, 53 + m * 7)]), "violet", lo=0, hi=1, line=None, shadow=0)
        c.stamp(6, 39, ["kkkkkk", "kVkkkk", ".kkkk."])
        for x, l in ((13, 12), (20, 10)):
            c.part(blob([(x - 2, 48), (x + 3, 48), (x + 2, 48 + l * .7), (x, 48 + l, 1)]), "bone", con=1.2)
            c.line([(x + 1, 50), (x, 48 + l - 4)], "violet", 4)
        # cracked third eye + star eyes
        c.part(ell(57, 21, 6.4, 6.8), R, tex=T, amb=.05); c.part(ell(56.5, 22, 3.8, 4), "pink", hi=3, amb=-.1, line=None, shadow=0)
        c.part(blob([(26, 34), (32, 26), (44, 26), (48, 33), (42, 40), (31, 40)]), "stone", lo=0, hi=0, line=None, shadow=0)
        if p.blink:
            c.line([(29, 34), (45, 34)], "violet", 4)
        else:
            c.stamp(31, 28, ["....Y....", "....w....", "...wYw...", "YwwYwYwwY", "...wYw...", "....w....", "....Y...."])
        c.stamp(14, 32, ["..Y..", ".wYw.", "..Y.."])
        c.part(blob([(26, 28), (36, 21), (48, 27), (46, 30), (36, 26)]), R, amb=.2, line="sel")
        c.stamp(27, 19, [".V.", "VwV", ".V."])
        for q in ([(34, 48), (44, 47), (52, 44)], [(34, 51), (44, 53), (52, 54)]):
            c.line(q, "violet", 5)
    up = p.cast * 8 + p.wind * 8
    c.part(limb([(44, 60, 5), (34 - p.hit * 10, 68 - up, 4.4), (24 - p.hit * 16, 65 - up * 1.5, 3.6)]), R, tex=T, amb=.1)
    c.stamp(18 - p.hit * 16, 62 - up * 1.5, ["VV.", ".wV", "VV.", ".wV"])


@creature("star_spawn", 80, 88, group=G, fly=True, shade=0, lunge=9)
def star_spawn(c, p):
    """A starfish-thing that fell off the star and grew opinions."""
    w = p.s
    # dangling ribbons
    for k, (x, l) in enumerate(((28, 24), (36, 32), (44, 30), (52, 22))):
        o = math.sin((p.i + k) * math.pi / 2) * 3
        c.part(limb([(x, 52, 3), (x + o, 58 + l * .3, 2.4), (x - o, 58 + l * .7, 1.8), (x + o + 2, 56 + l, .8)]), "teal" if k % 2 else "violet", amb=-.05)
    # five arms
    for k, a in enumerate((-90, -18, 54, 126, 198)):
        a2 = a + w * 3 + p.hit * (18 if k == 4 else 0) - p.wind * (24 if k == 4 else 0)
        L = 31 + p.b * 1.5 + p.hit * (10 if k == 4 else 0)
        t = math.radians(a2)
        ux, uy = math.cos(t), math.sin(t)
        bend = 5 if k in (1, 4) else 0
        q = [(40, 38, 13), (40 + ux * L * .55, 38 + uy * L * .55 + bend * .4, 8), (40 + ux * L, 38 + uy * L - bend, 2.4)]
        c.part(limb(q), "pink", tex=pebbles(.18, 4), amb=.02)
        for j in (.4, .58, .76):
            x, y = 40 + ux * L * j, 38 + uy * L * j + (bend * (.4 if j < .7 else -.3))
            c.part(ell(x, y, 2.6 - j * 1.4, 2.6 - j * 1.4), "gold", flat=4, line=None, shadow=0)
    core = c.part(ell(40, 38, 15, 14), "violet", lo=0, hi=2, amb=-.25)
    starfield(c, core, 14, 5, p)
    # one giant eye in the void
    if p.blink:
        c.line([(29, 38), (40, 42), (51, 38)], "gold", 4, smooth=True, w=2)
    else:
        c.part(blob([(28, 38, 1), (35, 30), (45, 30), (52, 38, 1), (45, 46), (35, 46)]), "bone", con=.9, amb=.1)
        c.part(ell(38 - p.hit * 2, 38, 6, 6.6), "teal", con=1.2)
        c.part(blob([(37 - p.hit * 2, 32), (39 - p.hit * 2, 38), (37 - p.hit * 2, 44), (35 - p.hit * 2, 38)]), "stone", flat=0, line=None, shadow=0)
        c.stamp(39 - p.hit * 2, 33, ["ww", "ww"])
    for k, (x, y) in enumerate(((6, 12), (72, 10), (74, 64), (8, 66))):
        c.stamp(x, y, [".Y.", "YwY", ".Y."] if (p.i + k) % 4 == 0 else ["Y"])


@creature("star_shard", 44, 52, group=G, fly=True, shade=0, lunge=9)
def star_shard(c, p):
    w = p.s
    for k in range(5):      # sparkling wake
        o = (p.i + k) % 4
        c.stamp(30 + k * 2 + o, 10 - k * 2 - o, [["P"], ["V"], ["Y"], ["Q"]][(k + o) % 4])
    c.part(poly([(20, 0), (30, 14), (34, 32), (24, 50), (12, 40), (7, 20)]), "pink", flat=2)
    c.part(poly([(20, 0), (20, 22), (24, 50), (12, 40), (7, 20)]), "pink", flat=4, line=None, shadow=0)
    c.part(poly([(20, 0), (30, 14), (20, 22)]), "pink", flat=3, line=None, shadow=0)
    c.part(poly([(7, 20), (20, 22), (12, 40)]), "gold", flat=5, line=None, shadow=0)
    c.part(poly([(20, 22), (34, 32), (24, 50)]), "violet", flat=3, line=None, shadow=0)
    c.part(poly([(20, 22), (30, 14), (34, 32)]), "pink", flat=2, line=None, shadow=0)
    c.line([(20, 1), (20, 21), (24, 48)], "bone", 5); c.line([(20, 21), (8, 20)], "bone", 5); c.line([(20, 21), (33, 31)], "pink", 5); c.line([(20, 21), (29, 14)], "pink", 5)
    if p.blink:
        c.stamp(12, 24, ["kkk..kkk"])
    else:
        c.stamp(11, 22, ["kkk...kkk", ".kkk.kkk.", ".kwk.kwk.", "..k...k.."])
    c.part(ell(17, 31, 2, 1 + p.mouth * 2), "stone", flat=0, line=None, shadow=0)
    for k, (x, y, r) in enumerate(((2, 34, 3), (38, 12, 2.6), (39, 42, 3.2))):
        o = math.sin((p.i + k) * math.pi / 2) * 1.6
        c.part(poly([(x - r, y + o), (x, y - r - 1 + o), (x + r, y + o), (x, y + r + 1 + o)]), "pink", flat=4)
        c.px(x - 1, y + o, "bone", 5)


@creature("long_night", 152, 140, group=G, lunge=6, lean=.02, breathe=.012)
def long_night(c, p):
    """Phase 1: the meteor egg. Something inside is looking out."""
    w = p.s
    beat = [0, 1, .4, .1][p.i] if p.anim == "idle" else 1.0 * bool(p.hit)
    # fire tail curling up right
    for k, (x, y, h, ww, s) in enumerate(((112, 62, 52, 30, 26), (124, 84, 44, 28, 26), (92, 40, 48, 28, 20), (72, 30, 36, 24, 14), (132, 106, 30, 24, 18))):
        flame(c, x, y, h + (p.i + k) % 2 * 5 + p.hit * 6, ww, s + w * 2, "violet", core=False, amb=-.02)
        flame(c, x - 2, y + 4, h * .62 + (p.i + k) % 2 * 4, ww * .6, s * .6 + w, "pink", core=False, amb=.05)
    # impact cradle
    for x, l, a, ww in ((18, 24, -128, 13), (34, 28, -112, 14), (124, 26, -58, 14), (140, 20, -44, 12)):
        t = math.radians(a)
        ux, uy = math.cos(t), math.sin(t)
        c.part(poly([(x - uy * ww / 2, 138 + ux * ww / 2), (x + ux * l, 138 + uy * l), (x + uy * ww / 2, 138 - ux * ww / 2)]), "night", tex=rock(8, .5, .2, int(x)), amb=.05)
    # shell
    sh = c.part(blob([(26, 96), (32, 58), (56, 30), (86, 28), (112, 50), (124, 88), (116, 122), (90, 137), (56, 137), (34, 124)]), "ash", tex=rock(15, .5, .24, 5), con=1.05, amb=.03)
    for x, y, r in ((48, 58, 6), (98, 52, 7), (110, 86, 6), (44, 114, 7), (90, 122, 6), (76, 40, 4)):
        c.mark(ell(x, y, r, r * .8), None, d=-1, within=sh); c.mark(ell(x + 1, y + 1.5, r * .8, r * .5), None, d=1, within=sh)
    # great rift: star interior
    v = c.part(blob([(38, 88, 1), (48, 76), (58, 80, 1), (70, 66), (80, 72, 1), (94, 70), (104, 84, 1), (96, 92), (98, 104, 1), (82, 104), (72, 114, 1), (62, 102), (48, 104, 1), (50, 94)]), "a4glow", lo=0, hi=2, amb=-.3, line="full")
    starfield(c, v, 18, 8, p)
    # the eye
    if p.blink:
        c.line([(50, 90), (70, 96), (92, 88)], "a4glow", 4, w=2, smooth=True)
    else:
        c.part(blob([(48, 90, 1), (60, 78 - beat), (78, 77 - beat), (94, 87, 1), (80, 99 + beat), (62, 100 + beat)]), "a4glow", lo=3, amb=.15, line="full", shadow=0)
        c.part(ell(68 - p.hit * 3, 88, 9, 9.6), "ember", con=1.1, amb=.1, lo=2)
        c.part(blob([(68 - p.hit * 3, 78.6), (71 - p.hit * 3, 88), (68 - p.hit * 3, 97.6), (65 - p.hit * 3, 88)]), "stone", flat=0, line=None, shadow=0)
        c.stamp(71 - p.hit * 3, 81, ["www", "www", ".w."])
    cracks(c, [[(38, 88), (30, 82), (32, 72), (28, 66)], [(70, 66), (66, 54), (72, 44), (68, 36)], [(104, 84), (112, 76), (110, 66), (118, 62)], [(72, 114), (76, 122), (70, 130)], [(98, 104), (106, 110), (104, 122)], [(48, 104), (42, 112)], [(66, 54), (56, 50)]], beat, "a4glow")
    # tiny claws feeling around the rift edge
    for x, y, s in ((46, 80, 1), (98, 100, -1)):
        for k in range(3):
            c.part(limb([(x + k * 4 * s, y + k * s, 1.8), (x - 2 + k * 4 * s, y - 6 + k * s, 1.4), (x - 4 + k * 4 * s, y - 4 + k * s, .8)]), "violet", amb=.05)
    for k, (x, y) in enumerate(((16, 70), (12, 100), (30, 40), (138, 70), (64, 14))):
        o = math.sin((p.i + k) * math.pi / 2) * 2
        c.part(poly([(x - 4, y + o), (x - 1, y - 4 + o), (x + 4, y - 1 + o), (x + 2, y + 4 + o), (x - 3, y + 3 + o)]), "ash", tex=rock(5, .5, .2, k), amb=.1)


@creature("long_night_2", 172, 150, group=G, lunge=12, lean=.05, breathe=.02)
def long_night_2(c, p):
    """Phase 2: the cosmic beast. Every extinct thing at once, cut out of the sky."""
    R = "night"
    w = p.s
    f = p.b * 3 - p.wind * 10 + p.hit * 8
    voids = np.zeros((c.h, c.w), bool)

    def v(shape, **kw):
        nonlocal voids
        m = c.part(shape, R, **{**dict(con=1.05, amb=-.06, tex=grain(.1, 8)), **kw})
        voids |= m
        return m
    # wings of torn sky
    def wing(x, a, sc):
        X = lambda q: x + q * sc
        m = v(blob([(X(0), 70, 1), (X(14), 30 - f), (X(24), 4 - f, 1), (X(44), 16 - f, 1), (X(42), 28 - f * .6), (X(62), 36 - f * .4, 1), (X(54), 48), (X(66), 66 + f * .4, 1), (X(46), 66), (X(44), 84 + f * .5, 1), (X(22), 78)]), amb=a)
        for q in ((44, 16 - f), (62, 36 - f * .4), (66, 66 + f * .4), (44, 84 + f * .5)):
            c.line([(X(22), 8 - f), (X(q[0] * .7), (q[1] + 8 - f) / 2 + 6), (X(q[0]), q[1])], "violet", 3, smooth=True, over=True)
        c.part(limb([(X(0), 72, 7), (X(14), 34 - f, 5), (X(24), 6 - f, 2.6)]), "violet", amb=a - .05)
        c.part(blob([(X(21), 8 - f), (X(24), -8 - f, 1), (X(28), 6 - f)]), "a4glow", lo=3, line="sel")
    with c.at(dx=-14, dy=-8, rot=-24, cx=100, cy=70):
        wing(100, -.2, .95)
    # serpent tail with star club
    v(limb([(110, 112, 17), (134, 124, 12), (152, 114, 8), (158, 92 + w * 2, 5)]))
    for k, a in enumerate(range(0, 360, 60)):
        t = math.radians(a + w * 6)
        c.part(blob([(159 - math.sin(t) * 3, 86 + w * 2 + math.cos(t) * 3), (159 + math.cos(t) * 13, 86 + w * 2 + math.sin(t) * 13, 1), (159 + math.sin(t) * 3, 86 + w * 2 - math.cos(t) * 3)]), "a4glow", lo=3, shadow=0)
    c.part(ell(159, 86 + w * 2, 5, 5), "a4glow", flat=5, line=None, shadow=0, fixed=True)
    # hind & fore legs
    for x, a, st in ((116, -.2, 0), (76, -.2, 0)):
        v(limb([(x, 106, 11), (x + 5, 126, 7), (x - 2, 143, 5)]), amb=a)
    b = v(blob([(52, 84), (64, 58), (92, 50), (120, 64), (132, 92), (124, 118), (96, 128), (66, 120), (52, 104)]))
    # ribs of light around a furnace
    c.part(blob([(62, 92), (74, 78), (92, 78), (102, 92), (94, 108), (74, 110)]), "a4glow", lo=2, amb=.05 + p.b * .06, line="full")
    c.part(blob([(72, 92), (80, 85), (90, 87), (92, 95), (84, 102), (75, 100)]), "a4glow", flat=5, line=None, shadow=0, fixed=True)
    for k in range(4):
        x = 68 + k * 9
        c.part(limb([(x + 2, 72, 2.2), (x - 3, 92, 2), (x + 3, 114, 1.6)]), "bone", amb=-.05)
    for x, st in ((124, 0), (66, -p.hit * 12)):
        v(limb([(x, 104, 13), (x + 5 + st * .5, 126, 8), (x - 3 + st, 143 - abs(st) * .5, 6)]), amb=.0)
        v(limb([(x - 3 + st, 145 - abs(st) * .5, 4.6), (x - 14 + st, 146 - abs(st) * .5, 4)], smooth=False), amb=.05)
        for k in range(3):
            c.part(blob([(x - 18 + k * 5 + st, 143 - abs(st) * .5), (x - 14 + k * 5 + st, 143 - abs(st) * .5), (x - 19 + k * 5 + st, 149.6 - abs(st) * .5, 1)]), "bone", con=1.1)
    wing(106, .02, 1.0)
    # back crystals
    for k, (x, y, l, a) in enumerate(((78, 56, 17, -112), (90, 51, 22, -96), (102, 54, 22, -80), (113, 60, 19, -64), (123, 70, 15, -48))):
        spikes(c, [(x, y + 4, l + p.b, a)], "a4glow", w=9, lo=1, amb=-.05)
    # neck + head: horned saurian skull-mask with trunk-tusks of a mammoth
    v(limb([(74, 76, 18), (56, 60, 15), (52, 48, 13)]))
    starfield(c, voids & (c.ramp == RID[R]), 90, 4, p)
    with c.at(dy=p.b * 1.4 + p.hit * 5 - p.wind * 4, rot=-p.hit * 8 + p.wind * 10, cx=62, cy=54):
        # mane of night flame
        for k, (x, y, h, s) in enumerate(((74, 48, 28, 12), (68, 34, 30, 12), (58, 26, 28, 9))):
            flame(c, x, y, h + (p.i + k) % 2 * 4, 16, s + w, "violet", core=False)
        with c.at(rot=-p.mouth * 22 - 7, cx=60, cy=58):
            j = c.part(blob([(64, 54), (40, 62), (14, 62), (8, 66), (16, 73), (42, 76), (64, 72)]), R, amb=-.02)
            c.part(blob([(60, 56), (18, 63), (20, 66), (56, 68)]), "a4glow", lo=2, line=None, shadow=0, amb=.1)
            teeth(c, [(15, 62), (46, 59)], 6, 5, up=True, big=(0, 2))
        c.part(blob([(2, 50), (4, 38), (18, 32), (34, 28), (46, 18), (62, 20), (74, 36), (72, 54), (58, 66), (40, 62), (20, 61), (4, 62)]), "bone", con=1.05, tex=grain(.08, 6), amb=-.05)
        c.part(blob([(22, 48), (32, 42), (36, 50), (28, 55)]), R, lo=0, hi=1); c.part(blob([(6, 45), (12, 41), (13, 47), (8, 50)]), R, lo=0, hi=1)
        c.part(blob([(38, 36), (48, 30), (60, 34), (60, 46), (49, 51), (39, 46)]), R, lo=0, hi=1)
        if p.blink:
            c.stamp(45, 40, ["PPPPPPPP"])
        else:
            c.stamp(44, 34, ["....Y....", "....w....", "..P.w.P..", "...www...", "YwwwYwwwY", "...www...", "..P.w.P..", "....w....", "....Y...."])
        teeth(c, [(6, 61), (48, 63)], 6, 6, big=(0, 3))
        cracks(c, [[(18, 34), (24, 40), (22, 46)], [(56, 22), (58, 28), (66, 34)], [(66, 44), (62, 52), (66, 58)]], 1, "a4glow")
        # horns: void black tipped w/ light
        for q, a in (([(66, 26, 6), (80, 14, 5), (82, -4, 3.4), (72, -16, 1)], -.05), ([(48, 22, 6), (50, 6, 5), (42, -8, 3.4), (28, -13, 1)], .1)):
            c.part(limb(q), "violet", con=1.15, amb=a)
        c.stamp(27, -15, ["Yw"]); c.stamp(71, -18, ["wY"])
        # crown star
        c.stamp(55, 13, ["..Y..", "..w..", "YwwwY", "..w..", "..Y.."])
    for k, (x, y) in enumerate(((10, 100), (20, 124), (150, 40), (164, 56), (34, 14))):
        c.stamp(x, y, [".Y.", "YwY", ".Y."] if (p.i + k) % 4 == 0 else ["V"])


@creature("long_night_3", 168, 150, group=G, fly=True, shade=0, lunge=7, lean=.02)
def long_night_3(c, p):
    """Phase 3: the dying star. Beautiful, furious, and very nearly over."""
    w = p.s
    g = [0, 1, .5, .2][p.i] if p.anim == "idle" else 1.0 * bool(p.hit)
    cx, cy = 86, 76
    # corona rays, two rings
    for ring, (n, r, l, wd, rp, lo) in enumerate(((16, 44, 26, 15, "violet", 1), (14, 42, 18, 13, "pink", 2), (12, 40, 12, 12, "ember", 3))):
        for k in range(n):
            a = k * 360 / n + ring * 11 + w * (2 if ring % 2 else -2)
            t = math.radians(a)
            L = l * (1.0 + .3 * ((k * 5 + ring + p.i) % 3 - 1)) + g * 4 + p.hit * 6 - p.wind * 6
            ux, uy = math.cos(t), math.sin(t)
            c.part(blob([(cx + ux * r - uy * wd / 2, cy + uy * r + ux * wd / 2), (cx + ux * (r + L * .5) - uy * wd * .2 - ux * 0, cy + uy * (r + L * .5) + ux * wd * .28), (cx + ux * (r + L) - uy * 5, cy + uy * (r + L) + ux * 5, 1), (cx + ux * (r + L * .4) + uy * wd * .34, cy + uy * (r + L * .4) - ux * wd * .34), (cx + ux * r + uy * wd / 2, cy + uy * r - ux * wd / 2)]), rp, lo=lo, shadow=0, amb=.05, line="full" if ring == 0 else None)
    # accretion ring, back half
    def ring_(front):
        th = np.linspace(0 if front else math.pi, math.pi if front else 2 * math.pi, 26)
        pts = [(cx + math.cos(t) * 78, cy + 8 + math.sin(t) * (22 if front else 14) - math.cos(t) * 10) for t in th]
        for wd, rp, lv in ((4.2, "a4glow", 1), (2.8, "a4glow", 3), (1.2, "a4glow", 5)):
            c.part(limb([(x, y, wd * (1 if front else .7)) for x, y in pts], smooth=False), rp, flat=lv, line="sel" if wd > 4 else None, shadow=2 if wd > 4 and front else 0, fixed=wd < 4)
    ring_(False)
    body = c.part(ell(cx, cy, 43 + g, 43 + g), "ember", con=1.0, amb=.05, tex=grain(.12, 9, p.i // 2 + 3), lo=2)
    # dark crust continents breaking off, void beneath
    for x, y, r, s in ((112, 46, 16, 1), (118, 84, 14, 2), (62, 42, 12, 3), (96, 112, 13, 4), (54, 100, 11, 5)):
        c.part(poly([(x - r, y + 2), (x - r * .5, y - r * .8), (x + r * .4, y - r * .7), (x + r, y + r * .1), (x + r * .4, y + r * .8), (x - r * .6, y + r * .6)]) & ell(cx, cy, 42, 42), "ash", tex=rock(9, .55, .24, s), amb=.06)
    vv = c.part(blob([(106, 58), (116, 62), (122, 72), (112, 78), (104, 70)]), "a4glow", lo=0, hi=1, amb=-.4)
    starfield(c, vv, 8, 2, p)
    cracks(c, [[(70, 36), (78, 44), (74, 52)], [(100, 40), (104, 52), (112, 56)], [(96, 100), (90, 106), (92, 116)], [(56, 92), (64, 98)]], 1)
    # face: ancient, weeping light
    if p.blink:
        for x in (56, 84):
            c.line([(x, 72), (x + 8, 75), (x + 16, 72)], "stone", 0, w=2, smooth=True)
    else:
        for x, s in ((54, 1), (82, -1)):
            P_ = [(x, 62, 1), (x + 9, 65), (x + 19, 70, 1), (x + 15, 80), (x + 5, 79)] if s > 0 else [(x, 70, 1), (x + 10, 65), (x + 19, 62, 1), (x + 14, 79), (x + 4, 80)]
            c.part(blob(P_), "stone", lo=0, hi=0, line=None, shadow=0)
            c.stamp(x + 6 - p.hit * 2, 68, ["..Y..", ".www.", "YwwwY", ".www.", "..Y.."])
    for x, k in ((58, 0), (95, 2)):
        o = (p.i + k) % 4
        c.line([(x, 81), (x - 1, 88), (x, 94)], "a4glow", 5); c.stamp(x - 1, 92 + o * 2, ["ww", "YY"])
    m = p.mouth * 8 + g * 1.5
    c.part(blob([(62, 90), (72, 87), (84, 87), (94, 91), (90, 99 + m), (78, 103 + m), (66, 99 + m)]), "red", lo=0, hi=1, line=None, shadow=0)
    c.part(blob([(68, 97 + m * .7), (78, 95 + m * .6), (88, 98 + m * .7), (78, 102 + m)]), "a4glow", flat=4, line=None, shadow=0)
    ring_(True)
    # orbiting fragments
    for k in range(5):
        a = math.radians((p.i * 14 if p.anim == "idle" else 0) + k * 72)
        x, y = cx + math.cos(a) * 74, cy + math.sin(a) * 60
        c.part(poly([(x - 4, y), (x, y - 5), (x + 5, y - 1), (x + 2, y + 5), (x - 3, y + 4)]), "ash", tex=rock(5, .5, .2, k), amb=.12)
        c.px(x, y, "ember", 5)
