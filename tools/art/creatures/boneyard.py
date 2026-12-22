"""The Boneyard: a white desert at gold dusk, where nothing stays buried and most of it is annoyed."""
from .base import *
from .base import _hash, _sh

G = "boneyard"


def socket(c, x, y, r, p, ramp="gold", line=None):
    """An empty eye with something still looking out of it."""
    c.part(ell(x, y, r, r * .95), "stone", flat=0, line=line, shadow=0)
    if p.blink:
        c.line([(x - r + 1, y + 1), (x + r - 2, y + 1)], ramp, 2)
    else:
        c.part(ell(x - r * .1, y + .3, r * .5, r * .5), ramp, flat=4, line=None, shadow=0, fixed=True)
        c.px(x - r * .3, y - r * .15, ramp, 5)


def grit(c, pts, p, ramp="a7sand"):
    """Drifting sand grains."""
    for k, (x, y) in enumerate(pts):
        o = (p.i + k) % 4
        c.stamp(x + o * 2, y - (o % 2), ["aab"] if k % 2 else ["ba"], keys={"a": (ramp, 4), "b": (ramp, 2)})


def bone(c, a, b, r, ramp="bone", **kw):
    """A cartoon long bone with knuckled ends."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L * r * .8, dx / L * r * .8
    s = limb([(*a, r), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, r * .7), (*b, r)], smooth=False)
    for q in (a, b):
        for k in (-1, 1):
            s = s | ell(q[0] + nx * k, q[1] + ny * k, r * 1.05, r * 1.05)
    c.part(s, ramp, con=1.15, **kw)


def backbone(c, pts, r0, r1, n, ramp="bone", spine=1.6, **kw):
    """Vertebrae along a polyline: beads with a neural spine each."""
    V = [np.array(q, float) for q in pts]
    seg = [np.hypot(*(b - a)) for a, b in zip(V, V[1:])]
    T = sum(seg)
    out = []
    for k in range(n):
        d = T * k / (n - 1)
        for a, b, L in zip(V, V[1:], seg):
            if d <= L + 1e-6: break
            d -= L
        q = a + (b - a) * min(1, d / L)
        g = (b - a) / L
        m = np.array([g[1], -g[0]]); m = -m if m[1] > 0 else m
        out.append((q, g, m, r0 + (r1 - r0) * k / (n - 1)))
    for q, g, m, r in out:
        if spine: c.part(poly([tuple(q - g * r * .5), tuple(q + g * r * .5), tuple(q + m * r * (1 + spine) + g * r * .7)]), ramp, amb=-.06, **kw)
        c.part(ell(q[0], q[1], r, r * .92), ramp, con=1.15, **kw)
    return out


def ribs(c, x, y, n, step, L, r=1.6, ramp="bone", bow=5, far=False, drop=0.0):
    for k in range(n):
        l = L * (1 - abs(k - n * .35) / n * .7)
        x0, y0 = x + k * step, y + k * drop
        c.part(limb([(x0, y0, r), (x0 - bow, y0 + l * .5, r), (x0 - bow * .2, y0 + l, r * .6)]), ramp, amb=-.3 if far else .02, con=1.1)


# ---------------------------------------------------------------- normals
@creature("sand_viper", 88, 60, group=G, lunge=12, lean=.05)
def sand_viper(c, p):
    """Horned, coiled, and wearing the desert as a blanket."""
    R = "clay"
    w = p.s
    q, u = p.hit, p.wind
    T = scales(.2, 5, 4)
    c.part(limb([(66, 54, 5), (78, 50, 3.4), (83, 40 + w, 2.2), (80, 32 + w * 2, 1.4)]), R, tex=T)
    for k in range(3): c.part(ell(80 - k * .4, 31 + w * 2 - k * 3.4, 2.6 - k * .4, 2), "bone", con=1.2)
    c.part(limb([(74, 50, 8), (54, 45, 9), (30, 50, 7)]), R, tex=T, amb=-.12)
    b = c.part(limb([(24, 54, 5), (44, 56, 8.6), (66, 55, 8), (76, 50, 6)]), R, tex=T, amb=.04)
    for x in (34, 48, 62, 74): c.mark(poly([(x - 5, 50), (x, 45), (x + 5, 50), (x, 55)]), "red", within=b, lev=2)
    hx, hy = 24 - q * 12 + u * 10, 22 - u * 5 + q * 10 + p.b
    n = c.part(limb([(56, 47, 8), (48, 34, 7.4), (hx + 18, hy + 8 - u * 3, 6.6), (hx + 6, hy + 1, 6)]), R, tex=T, amb=.05)
    c.mark(limb([(48, 52, 5), (41, 37, 4.6), (hx + 12, hy + 11, 4)]), "bone", within=n)
    m = p.mouth
    with c.at(rot=-m * 24, cx=hx + 8, cy=hy + 3):
        c.part(blob([(hx + 9, hy + 1), (hx - 4, hy + 4), (hx - 13, hy + 5), (hx - 8, hy + 9), (hx + 8, hy + 8)]), "bone", amb=-.05)
    if m > .3:
        c.part(blob([(hx + 7, hy - 1), (hx - 11, hy + 2), (hx - 9, hy + 4 + m * 7), (hx + 6, hy + 5)]), "pink", lo=1, hi=2, line=None, shadow=0)
        for x in (hx - 10, hx - 5): c.part(poly([(x, hy + 1), (x + 3, hy + 1), (x + .5, hy + 8 + m)]), "bone", flat=5, line="sel", shadow=0)
    with c.at(rot=m * 14, cx=hx + 8, cy=hy):
        h = c.part(blob([(hx - 15, hy + 1), (hx - 10, hy - 5), (hx + 1, hy - 9), (hx + 12, hy - 5), (hx + 14, hy + 3), (hx + 2, hy + 5), (hx - 12, hy + 5)]), R, tex=pebbles(.12, 4), con=1.1, amb=.1)
        c.mark(blob([(hx - 2, hy), (hx + 14, hy - 2), (hx + 14, hy + 3), (hx + 2, hy + 3)]), "red", within=h, lev=2)
        for x, l in ((hx + 7, 11), (hx - 1, 12)): c.part(blob([(x - 2.4, hy - 6), (x + 2.4, hy - 6), (x + 5, hy - 6 - l, 1), (x, hy - 11)]), "bone", con=1.2)
        eye(c, hx - 5, hy - 5, "g", 5, "angry", p.blink)
        c.px(hx - 13, hy, "stone", 0)
    if m < .3 and p.i % 2 == 0: c.stamp(hx - 21, hy + 5, ["r..rrrr", ".rr....", "r......"])
    # the blanket
    s = c.part(blob([(6, 60, 1), (18, 54), (30, 57), (42, 53), (60, 57), (74, 53), (88, 60, 1)]), "a7sand", lo=2, line="sel", amb=.05)
    c.speckle(s, None, .66, 3, 4, d=-1)
    grit(c, ((4, 50), (84, 44), (20, 44)), p)


@creature("fossil_raptor", 104, 72, group=G, lunge=13, lean=.06)
def fossil_raptor(c, p):
    """Somebody put it back together from memory. The memory was wrong."""
    w = p.s
    q, u = p.hit, p.wind
    c.part(limb([(60, 40, 2.4), (66, 50, 2), (60, 58, 1.8), (62, 68, 1.6)], smooth=False), "bone", amb=-.34)
    c.part(limb([(62, 70, 1.6), (54, 70.4, 1.4)], smooth=False), "bone", amb=-.34)
    backbone(c, [(64, 32), (78, 28 + w * .5), (92, 28 + w * 1.4), (103, 23 + w * 2.4)], 2.8, 1.1, 10, spine=1.1)
    ribs(c, 42, 32, 5, 4.6, 17, 1.3, bow=3, far=True, drop=-.1)
    hx, hy = 22 - q * 6 + u * 6, 18 - u * 4 + q * 5 + p.b
    backbone(c, [(64, 31), (46, 30), (37, 28 - u * 2), (hx + 12, hy + 3)], 3.2, 2.5, 11, spine=1.0)
    ribs(c, 40, 33, 5, 4.8, 18, 1.5, bow=4, drop=-.1)
    # heart of amber caught in the cage, and the twine holding it all up
    g = 1 if p.i % 2 else 0
    c.part(ell(45, 41, 3.4 + g * .5, 3.8 + g * .5), "ember", lo=2, con=1.2); c.px(44, 39, "ember", 5)
    c.part(blob([(56, 26), (66, 27), (72, 34), (66, 42), (58, 38)]), "bone", con=1.1); c.part(ell(65, 34, 2, 2), "stone", flat=0, line=None, shadow=0)
    # near leg, one shin is plainly from something else
    c.part(limb([(63, 36, 3.2), (52, 48, 2.6)], smooth=False), "bone", con=1.15, amb=.05)
    c.part(limb([(52, 48, 3), (62, 59, 2.6)], smooth=False), "fur", con=1.15)
    c.part(limb([(62, 59, 2.4), (56, 69, 2)], smooth=False), "bone", con=1.15); c.part(limb([(57, 70, 2), (45, 70.4, 1.7)], smooth=False), "bone", con=1.15)
    c.stamp(50, 61, ["ww.", ".Ww", ".Ww", ".w."])
    for x, y in ((51, 46), (60, 57)): c.line([(x - 3, y), (x + 3, y + 1)], "red", 3); c.line([(x - 2, y + 2), (x + 4, y + 3)], "red", 4)
    # arms
    ax, ay = 25 - q * 14 + u * 4, 47 - u * 12 - q * 6
    c.part(limb([(39, 34, 2), (36, 44 - u * 4, 1.8), (ax + 4, ay, 1.6)], smooth=False), "bone", con=1.15, amb=.06)
    for k in range(3): c.part(limb([(ax + 4, ay - 1 + k * 1.6, 1.1), (ax - 2, ay - 2 + k * 3, 1), (ax - 5, ay + 1 + k * 4, .7)]), "bone", con=1.15)
    # skull
    m = p.mouth
    with c.at(rot=-m * 26 - 3, cx=hx + 8, cy=hy + 5):
        c.part(blob([(hx + 11, hy + 1), (hx + 8, hy + 8), (hx - 6, hy + 9), (hx - 17, hy + 7), (hx - 17, hy + 5), (hx - 4, hy + 5.5), (hx + 6, hy + 3)]), "bone", amb=-.08, con=1.1)
        teeth(c, [(hx - 15, hy + 5), (hx, hy + 5)], 3, 2, True)
    with c.at(rot=m * 8, cx=hx + 8, cy=hy):
        c.part(blob([(hx - 19, hy + 2), (hx - 16, hy - 4), (hx - 3, hy - 8), (hx + 8, hy - 9), (hx + 14, hy - 3), (hx + 11, hy + 4), (hx - 4, hy + 4), (hx - 17, hy + 5)]), "bone", con=1.1, amb=.08)
        teeth(c, [(hx - 17, hy + 5), (hx + 1, hy + 4)], 3, 3)
        c.part(blob([(hx - 9, hy - 2), (hx - 4, hy - 4), (hx - 4, hy + 1), (hx - 9, hy + 1)]), "stone", flat=0, line=None, shadow=0)
        c.part(blob([(hx - 16, hy - 1), (hx - 13, hy - 2), (hx - 13, hy)]), "stone", flat=0, line=None, shadow=0)
        socket(c, hx + 3, hy - 3, 4, p, "ember"); c.line([(hx + 8, hy - 8), (hx + 6, hy - 4), (hx + 9, hy)], "bone", 1)
        c.part(rect(hx + 9, hy - 4, 5, 6), "bone", flat=5, line="sel"); c.line([(hx + 10, hy - 2), (hx + 13, hy - 2)], "red", 3)       # museum tag
    c.line([(hx + 12, hy + 2), (hx + 15, hy + 8 + w)], "red", 3)
    if q > .5: bone(c, (30, 62), (38, 58), 1.6)
    else: bone(c, (28, 69.4), (37, 70), 1.6, amb=-.1)


@creature("bone_beetle", 84, 58, group=G, lunge=9, lean=.03)
def bone_beetle(c, p):
    """Rolls what you think it rolls. It's a skull. Close enough."""
    w = p.s
    q, u = p.hit, p.wind
    R = "night"
    st = [0, 1, 0, -1][p.i] if p.anim == "idle" else 0
    for x, d in ((46, 1), (56, -1), (66, 1)): c.part(limb([(x, 40, 2.4), (x + 5, 46, 2), (x + 4 + st * d, 56, 1.5)], smooth=False), R, amb=-.3)
    b = c.part(blob([(40, 38), (46, 20), (62, 14), (78, 22), (83, 38), (76, 47), (50, 48)]), R, con=1.2, amb=.04)
    # a ribcage grown into the wing cases
    for k in range(5): c.line([(50 + k * 7, 19 - (k in (1, 2)) * 3), (47 + k * 7.4, 30), (50 + k * 7, 44)], "bone", 4 if k < 3 else 3, smooth=True, over=True, w=3)
    c.line([(44, 27), (58, 16), (72, 18), (82, 32)], "bone", 5, smooth=True, over=True, w=2)
    c.part(blob([(32, 38), (36, 26), (46, 24), (50, 36), (46, 46), (36, 45)]), R, con=1.2, amb=.1)
    # head with a crowned horn
    dx = 2 + u * 4 - q * 5
    c.part(blob([(22 + dx, 40), (26 + dx, 32), (36 + dx, 31), (39 + dx, 40), (32 + dx, 46), (24 + dx, 45)]), R, con=1.2, amb=.12)
    c.part(limb([(30 + dx, 33, 3), (26 + dx, 22, 2.4), (18 + dx, 13, 1.8), (10 + dx, 11, .8)]), "bone", con=1.2)
    c.part(limb([(24 + dx, 19, 1.8), (25 + dx, 11, .8)]), "bone", con=1.2)
    eye(c, 24 + dx, 36, "o", 5, "angry", p.blink)
    c.part(limb([(24 + dx, 44, 1.8), (18 + dx - p.mouth * 2, 47, 1.4), (19 + dx, 50, .8)]), "bone", con=1.2)
    for x, d in ((44, -1), (56, 1), (68, -1)): c.part(limb([(x, 43, 2.6), (x + 6, 47, 2.2), (x + 3 + st * d, 57, 1.6)], smooth=False), R, amb=.1); c.stamp(x + 5, 48, ["w", "w"])
    # the ball: a skull, well loved
    r = -p.i * 14 if p.anim == "idle" else q * -50 + u * 20
    bx = 5 - q * 11 + u * 6
    with c.at(rot=r, cx=bx, cy=45):
        s = c.part(ell(bx, 45, 12, 12), "bone", con=1.1, tex=pebbles(.14, 4), amb=-.04)
        for x, y in ((bx - 5, 43), (bx + 3, 43)): c.part(ell(x, y, 2.8, 3.2), "stone", flat=0, line=None, shadow=0)
        c.stamp(bx - 2, 47, ["k", "k"]); c.line([(bx - 6, 51), (bx + 4, 51)], "bone", 1)
        for x in (-4, -1, 2): c.line([(bx + x, 50), (bx + x, 53)], "bone", 1)
        c.line([(bx + 4, 34), (bx + 2, 37), (bx + 5, 39)], "bone", 1)
    c.part(limb([(36 + dx, 45, 2.4), (24 + dx, 50, 2), (bx + 11, 46, 1.6)], smooth=False), R, amb=.1)
    grit(c, ((2, 32), (76, 8), (34, 14)), p)


@creature("dust_devil", 76, 96, group=G, fly=True, shade=0, lunge=9, lean=.10)
def dust_devil(c, p):
    """An actual devil. Mostly dust. Entirely pleased with itself."""
    R = "a7sand"
    w = p.s
    q, u = p.hit, p.wind
    ph = p.i * 1.57 if p.anim == "idle" else 0
    # funnel, bottom to top
    for k in range(9):
        t = k / 8
        y = 90 - k * 7.4
        r = 4 + t ** 1.25 * 23
        x = 38 + math.sin(ph + k * .9) * (3.4 - t * 1.6)
        c.part(blob([(x - r, y), (x - r * .7, y - 5), (x, y - 6.5), (x + r * .8, y - 5), (x + r, y), (x + r * .5, y + 4.4), (x - r * .5, y + 4.4)]), R, amb=-.16 + t * .16, con=1.15, tex=grain(.14, 4, k))
        c.line([(x - r * .8, y + 1), (x - r * .1, y + 3), (x + r * .7, y)], R, 5 if k % 2 else 1, smooth=True, over=True)
    # things it has picked up
    for k, (a, y, r) in enumerate(((0, 56, 27), (2.2, 70, 22), (4.2, 40, 33))):
        t = ph + a; x = 38 + math.cos(t) * r
        if k == 0: bone(c, (x - 4, y - 2), (x + 4, y + 2), 1.5)
        elif k == 1: c.part(blob([(x - 4, y - 3, 1), (x + 4, y - 4, 1), (x + 3, y + 4), (x - 3, y + 4)]), "red", con=1.1); c.line([(x - 4, y), (x + 3, y - 1)], "red", 4)
        else: c.part(ell(x, y, 4, 3.6), "bone", con=1.1); c.stamp(x - 2, y - 1, ["k.k", "k.k"])
    # head: horns, grin
    y0 = 24 + p.b
    c.part(blob([(14, y0 + 8), (13, y0 - 5), (24, y0 - 14), (42, y0 - 16), (58, y0 - 9), (62, y0 + 5), (52, y0 + 14), (28, y0 + 15)]), R, amb=.06, con=1.1, tex=grain(.12, 4))
    for pts in ([(20, y0 - 9), (14, y0 - 17), (17, y0 - 26)], [(48, y0 - 12), (57, y0 - 18), (57, y0 - 28)]): c.part(limb([(x, y, 4 - i * 1.6) for i, (x, y) in enumerate(pts)]), "clay", con=1.2)
    if p.blink: c.line([(18, y0 - 1), (26, y0 + 1)], "a7near", 0); c.line([(34, y0 + 1), (43, y0 - 1)], "a7near", 0)
    else:
        for q_ in ([(16, y0 - 6, 1), (27, y0 - 1, 1), (25, y0 + 3), (18, y0 + 2)], [(34, y0 - 1, 1), (46, y0 - 6, 1), (43, y0 + 2), (36, y0 + 3)]): c.part(blob(q_), "ember", lo=3, line="full", shadow=0)
        c.stamp(20, y0 - 1, ["kk", "kk"]); c.stamp(37, y0 - 1, ["kk", "kk"])
    m = p.mouth
    c.part(blob([(16, y0 + 5, 1), (30, y0 + 9), (46, y0 + 5, 1), (40, y0 + 11 + m * 5), (30, y0 + 13 + m * 6), (20, y0 + 11 + m * 5)]), "a7near", flat=0, line=None, shadow=0)
    teeth(c, [(19, y0 + 7), (30, y0 + 9), (43, y0 + 7)], 4, 2 + round(m))
    # one wind-blown claw
    ax, ay = 6 - q * 13 - u * 4, 46 - u * 22
    c.part(limb([(20, 48, 5), (ax + 7, ay + 3, 4), (ax, ay, 3)]), R, con=1.1, amb=.08)
    for k in range(3): c.part(limb([(ax, ay - 2 + k * 2.4, 1.7), (ax - 7, ay - 5 + k * 5, .8)], smooth=False), "clay", con=1.2)
    grit(c, ((4, 88), (66, 84), (72, 62), (0, 66), (30, 94)), p)


@creature("oviraptor_nomad", 84, 88, group=G, lunge=9, lean=.07)
def oviraptor_nomad(c, p):
    """Buys, sells, robs. It depends on how the haggling goes."""
    R = "teal"
    F = feathers(.26, 5, 4)
    w = p.s
    q, u = p.hit, p.wind
    # tail fan
    for k, (x, y) in enumerate(((82, 46), (84, 53), (80, 60))): c.part(blob([(58, 54), (72, y - 3 + w), (x, y - 1 + w * 1.5), (x - 2, y + 4 + w * 1.5), (68, y + 4)]), ("clay", R, "clay")[k], tex=F, amb=-.1 + k * .06)
    # the pack: a whole shop
    c.part(blob([(48, 22, 1), (76, 22, 1), (79, 40), (76, 54), (50, 54)]), "fur", con=1.05, tex=bark(.14, 4))
    c.part(limb([(47, 22, 3.6), (62, 20, 4), (78, 22, 3.6)]), "red", con=1.15)
    for x in (52, 60, 68, 75): c.line([(x, 18), (x + 1, 25)], "gold", 4)
    c.part(blob([(66, 32), (74, 32), (75, 42), (70, 45), (66, 42)]), "blue", con=1.2); c.part(rect(68, 29, 4, 3), "fur")
    c.part(ell(82, 34 + w, 3.6, 4.4), "gold", con=1.2); c.line([(82, 26), (82, 30 + w)], "stone", 1)
    c.part(blob([(54, 12), (59, 8), (64, 12), (64, 19), (54, 19)]), "bone", con=1.1); c.stamp(57, 12, ["g..", ".gg", "g.g"])      # an egg. do not ask
    # legs
    dleg(c, 48, 60, 87, 6, "a7near", .8, step=8, amb=-.3); dleg(c, 40, 61, 87, 6.6, "a7near", .9)
    b = c.part(blob([(28, 48), (36, 38), (52, 38), (64, 48), (62, 60), (48, 67), (34, 64)]), R, tex=F, amb=.03)
    # poncho
    c.part(blob([(22, 40), (32, 32), (46, 34), (58, 46), (60, 58, 1), (52, 56), (46, 63, 1), (38, 58), (30, 63, 1), (26, 54), (18, 55, 1)]), "red", con=1.05)
    c.line([(20, 51), (30, 55), (44, 56), (57, 52)], "gold", 4, smooth=True, w=2)
    for x, y in ((25, 47), (34, 50), (43, 50), (51, 47)): c.stamp(x, y, [".t.", "t.t", ".t."])
    # neck & head
    dx, dy = u * 4 - q * 6, p.b + q * 3
    c.part(limb([(38, 38, 6), (34 + dx * .4, 28 + dy, 5), (30 + dx, 20 + dy, 5)]), R, tex=F)
    with c.at(dx=dx, dy=dy, rot=p.mouth * 5, cx=30, cy=18):
        c.part(blob([(22, 10), (22, -4), (30, -9), (39, -3), (41, 8), (36, 14)]), "clay", con=1.1, amb=.05)          # casque
        c.line([(27, -4), (33, 4), (34, 11)], "red", 2, smooth=True)
        c.part(blob([(16, 17), (19, 9), (30, 6), (41, 11), (43, 20), (36, 27), (24, 26)]), R, tex=fur(.16, 2, 1), amb=.06)
        m = p.mouth
        c.part(blob([(22, 21), (10, 23 + m * 3), (12, 28 + m * 4), (22, 28 + m * 2), (28, 24)]), "gold", amb=-.15, con=1.1)
        c.part(blob([(23, 11), (12, 12), (5, 19), (7, 25, 1), (12, 21), (24, 22)]), "gold", con=1.15)
        c.stamp(12, 15, ["kk"])
        # head scarf + monocle for appraising
        c.part(limb([(21, 9, 2.6), (32, 6.5, 3), (42, 12, 2.6)]), "red", con=1.1); c.part(blob([(41, 10), (52, 14 + w, 1), (47, 17 + w), (51, 23 + w, 1), (41, 17)]), "red")
        c.part(ell(27, 16, 5, 5), "gold", con=1.2); c.part(ell(27, 16, 3.4, 3.4), "bone", flat=5, line=None, shadow=0)
        if p.blink: c.line([(24, 16), (29, 16)], "stone", 0)
        else: c.stamp(24, 14, ["kkk", "kkk", ".kk"]); c.px(25, 14, "bone", 5)
        c.line([(30, 20), (34, 28), (36, 34)], "gold", 4)
    # scimitar
    hx, hy = 9 - q * 8 + u * 9, 52 - u * 4 - q * 3
    with c.at(dx=hx - 14, dy=hy - 50, rot=-14 + u * 84 - q * 50, cx=14, cy=50):
        c.part(blob([(12, 48), (10, 36), (3, 24), (5, 13, 1), (15, 24), (18, 38), (17, 48)]), "steel", con=1.2)
        c.line([(6, 16), (6, 24), (13, 36), (14, 46)], "steel", 5, smooth=True)
        c.part(limb([(9, 49, 1.8), (20, 48, 1.8)], smooth=False), "gold", con=1.2); c.part(limb([(14, 50, 1.8), (15, 57, 1.8)], smooth=False), "red")
    c.part(limb([(33, 45, 4), (25, 51 - u * 6, 3.4), (hx + 1, hy + 3, 2.8)]), R, tex=F, amb=.08)


@creature("tar_thing", 96, 72, group=G, lunge=9, lean=.05, breathe=.045)
def tar_thing(c, p):
    """The pit, up and about. Everyone it ever ate is still in there, complaining."""
    R = "ash"
    w = p.s
    q, u = p.hit, p.wind
    K = dict(con=1.4, amb=-.3)
    c.part(blob([(0, 72, 1), (10, 67), (30, 66), (60, 65), (84, 67), (96, 72, 1)]), R, **K)
    bone(c, (72, 46), (88, 28 + w), 2.4, amb=-.05)
    b = c.part(blob([(12, 70), (18, 48), (22, 26 + p.b), (36, 10 - u * 3), (54, 9 - u * 3), (68, 24 + p.b), (76, 46), (88, 70)]), R, **K)
    # gloss
    c.line([(30, 20), (38, 13), (48, 12)], "steel", 5, smooth=True, over=True, w=2); c.line([(26, 32), (27, 26)], "steel", 4, over=True, w=2); c.line([(62, 24), (67, 34)], "night", 5, over=True, w=2)
    # tenants: three skulls surfacing
    c.part(blob([(50, 50), (54, 40), (66, 38), (74, 46), (71, 55), (58, 58)]), "bone", con=1.1, amb=-.08); socket(c, 58, 47, 3, p, "teal"); c.part(ell(52, 52, 1.2, 1.4), "stone", flat=0, line=None, shadow=0)
    c.part(poly([(66, 39), (74, 30), (71, 43)]), "bone", con=1.1)
    ribs(c, 40, 54, 4, 4.6, 13, 1.2, bow=2)
    # a smile, badly remembered
    m = p.mouth
    c.part(blob([(18, 38), (30, 40), (48, 36), (46, 44 + m * 6), (32, 49 + m * 8), (20, 45 + m * 5)]), "stone", flat=0, line="full", shadow=0)
    for k, (x, l) in enumerate(((20, 5), (25, 7), (31, 5), (37, 8), (42, 5))): c.part(poly([(x, 39), (x + 4, 39), (x + 1.6, 39 + l)]), "bone", con=1.1, shadow=0)
    # mismatched eyes
    for x, y, r in ((29, 24, 6.4), (45, 21, 4.6), (39, 30, 2.6)):
        c.part(ell(x, y, r, r), "gold", lo=3, line="full", shadow=0)
        if p.blink: c.part(ell(x, y, r, r), R, flat=1, line="full", shadow=0)
        else: c.part(ell(x - r * .3, y, r * .36, r * .6), "stone", flat=0, line=None, shadow=0); c.px(x - r * .4, y - r * .4, "bone", 5)
    # drooling arm with a jaw for a hand
    ax, ay = 4 - q * 12 + u * 2, 54 - u * 24 - q * 2
    c.part(limb([(26, 60, 7), (14 - q * 6, 62 - u * 16, 6), (ax, ay, 5)]), R, con=1.4, amb=-.2)
    c.part(blob([(ax + 4, ay - 5), (ax - 6, ay - 7), (ax - 10, ay - 3), (ax - 1, ay)]), "bone", con=1.1); c.part(blob([(ax + 4, ay + 5), (ax - 5, ay + 7), (ax - 9, ay + 4), (ax - 1, ay + 1)]), "bone", con=1.1, amb=-.1)
    teeth(c, [(ax - 9, ay - 2), (ax - 1, ay - 1)], 3, 2)
    # drips and bubbles
    for k, (x, y, l) in enumerate(((ax + 3, ay + 5, 6), (18, 58, 7), (70, 58, 6), (80, 62, 5))): o = (p.i + k) % 4; c.part(limb([(x, y, 2), (x, y + l + o, 1.4)], smooth=False), R, line=None, **K)
    for k, (x, y) in enumerate(((28, 66), (52, 65), (78, 67))):
        r = 1.6 + ((p.i + k) % 4) * .8; c.part(ell(x, y, r, r), R, con=1.3); c.px(x - 1, y - 1, "steel", 5)


@creature("sun_scorpion", 104, 80, group=G, lunge=11, lean=.03)
def sun_scorpion(c, p):
    """Carries a small sun on its tail. Not metaphorically."""
    R = "ember"
    w = p.s
    q, u = p.hit, p.wind
    st = w if p.anim == "idle" else 0
    for x, d in ((44, 1), (52, -1), (60, 1), (68, -1)): c.part(limb([(x, 62, 2.4), (x + 7, 58, 2), (x + 12 + st * d * .7, 78, 1.3)], smooth=False), R, amb=-.36)
    # tail
    T = [(78, 58), (90, 50), (96, 38), (92, 24), (80, 14), (68 - q * 16, 12 + q * 10)] if q < .5 else [(78, 58), (90, 48), (92, 34), (80, 20), (62, 14), (44, 16)]
    if u > .5: T = [(78, 58), (91, 52), (98, 42), (99, 28), (92, 15), (84, 6)]
    T = [(x + w * i * .3, y) for i, (x, y) in enumerate(T)]
    from px import _spline
    V = _spline(T, False, 24); D = np.concatenate([[0], np.cumsum(np.hypot(*(V[1:] - V[:-1]).T))])
    for i in range(9):
        x, y = V[min(np.searchsorted(D, D[-1] * i / 8), len(V) - 1)]
        c.part(ell(x, y, 7.2 - i * .3, 6.8 - i * .3), R, con=1.2, amb=-.1 + i * .02); c.line([(x - 3, y - 3), (x + 2, y - 4)], "gold", 5)
    # stinger: the sun, rays and all
    sx, sy = T[-1][0] - 10, T[-1][1] - 1
    for k in range(12):
        t = k * .5236 + p.i * .26; l = 13.5 if k % 2 else 10.5
        c.part(poly([(sx + math.cos(t - .22) * 7, sy + math.sin(t - .22) * 7), (sx + math.cos(t) * l, sy + math.sin(t) * l), (sx + math.cos(t + .22) * 7, sy + math.sin(t + .22) * 7)]), "gold", flat=4 if k % 2 else 3, line="sel", shadow=0)
    c.part(ell(sx, sy, 7.6, 7.6), "gold", lo=3, line="sel", shadow=0, con=1.2); c.part(ell(sx - .5, sy - .5, 4.6, 4.6), "gold", flat=5, line=None, shadow=0)
    c.part(limb([(sx - 5, sy + 6, 2), (sx - 10, sy + 12, .7)]), "red", con=1.2)
    def pincer(x, y, a, amb):
        with c.at(rot=a, cx=x + 9, cy=y):
            o = 2 + p.mouth * 3
            c.part(blob([(x + 8, y + 2), (x - 2, y + 6), (x - 13, y + 3 + o * .4, 1), (x - 4, y + 1 + o * .5)]), R, amb=amb - .1, con=1.15)
            c.part(blob([(x + 11, y + 4), (x + 8, y - 7), (x - 3, y - 9), (x - 14, y - 2 - o * .4, 1), (x - 4, y - 1), (x + 4, y + 5)]), R, amb=amb, con=1.15); c.line([(x - 6, y - 5), (x + 4, y - 6)], "gold", 5)
    c.part(limb([(44, 58, 3.4), (32, 42, 3), (24, 34 - u * 4, 2.8)], smooth=False), R, amb=-.2); pincer(16 - q * 4, 33 - u * 8, u * 14, -.14)
    # body plates
    for k in range(5):
        x = 80 - k * 9.4; c.part(blob([(x - 8, 66), (x - 7, 54 - (k == 2) * 1.5), (x + 2, 51 - (k == 2)), (x + 8, 56), (x + 7, 68), (x, 70)]), R, con=1.15, amb=-.06 + k * .03, tex=pebbles(.1, 4)); c.line([(x - 5, 55), (x + 2, 52)], "gold", 5)
        c.part(ell(x, 61, 1.8, 1.8), "gold", flat=4, line=None, shadow=0)
    h = c.part(blob([(26, 64), (29, 54), (40, 50), (49, 55), (48, 68), (34, 71)]), R, con=1.15, amb=.08)
    eye(c, 31, 56, "k", 5, "angry", p.blink, lid="k"); c.stamp(39, 53, ["kk", "kk"]); c.px(39, 53, "bone", 5); c.stamp(28, 55, ["kk"])
    for y in (66, 70): c.part(limb([(31, y - 2, 2), (25 - p.mouth * 2, y, 1.4), (25, y + 3, .7)]), "bone", con=1.1)
    for x, d in ((46, 1), (56, -1), (66, 1)): c.part(limb([(x, 66, 2.6), (x + 4, 63, 2.2), (x + 9 + st * d, 79, 1.4)], smooth=False), R, amb=.02, con=1.1)
    c.part(limb([(40, 70, 3.6), (28 - q * 3, 75 - u * 3, 3.2), (20 - q * 6, 69 - u * 6, 3)], smooth=False), R, amb=.05); pincer(10 - q * 7, 68 - u * 8, u * 16 - q * 8, .08)


@creature("skull_tortoise", 108, 80, group=G, lunge=8, lean=.03)
def skull_tortoise(c, p):
    """Lives in the head of something that used to eat tortoises."""
    R = "moss"
    w = p.s
    q, u = p.hit, p.wind
    T = pebbles(.2, 5)
    c.part(limb([(92, 66, 4), (104, 70 + w, 1.4)]), R, tex=T)
    for x in (44, 80): c.part(limb([(x, 60, 7), (x + 1, 76, 6)], smooth=False), R, tex=T, amb=-.34)
    # the shell: a tyrant skull, upper jaw only
    c.part(blob([(32, 56), (60, 60), (96, 56), (94, 68), (60, 70), (36, 66)]), "stone", hi=1, line=None)
    b = c.part(blob([(20, 50), (22, 36), (34, 26), (50, 20), (62, 8), (82, 5), (100, 16), (105, 36), (100, 56), (84, 62), (60, 58), (36, 60), (24, 58)]), "bone", con=1.12, amb=-.02, tex=grain(.12, 5))
    c.part(ell(71, 27, 9.4, 8.6), "stone", lo=0, hi=1, line="full", shadow=0)
    c.part(blob([(44, 30), (56, 27), (55, 42), (42, 43)]), "stone", lo=0, hi=1, line="full", shadow=0)
    c.part(blob([(88, 22), (97, 26), (95, 44), (88, 42)]), "stone", lo=0, hi=1, line="full", shadow=0); c.part(ell(31, 38, 3, 2.4), "stone", flat=0, line=None, shadow=0)
    c.part(blob([(58, 16, 1), (72, 13), (84, 18), (80, 22), (66, 19)]), "bone", amb=.12)
    # a lamp-lit home inside the socket
    c.part(ell(72, 29, 4.6, 4.2), "ember", lo=3, line=None, shadow=0); c.stamp(69, 27, ["k.k.k", "kkkkk", "k.k.k"])
    c.line([(96, 10), (92, 20), (98, 28)], "bone", 1); c.line([(36, 28), (42, 34)], "bone", 1)
    # cactus and moss on the brow
    c.part(limb([(86, 7, 3), (86, -5, 2.6)], smooth=False), "fern", con=1.1); c.part(limb([(87, 2, 1.8), (92, 0, 1.7), (92, -5, 1.5)]), "fern"); c.stamp(85, -10, [".P.", "PQP", ".P."])
    for k in range(7): x = 28 + k * 9; l = (8, 11, 7, 12, 8, 10, 7)[k]; c.part(poly([(x, 58), (x + 6, 58), (x + 2.4, 58 + l)]), "bone", con=1.15, amb=.06)
    # legs, head on a wrinkled neck
    for x in (36, 88): c.part(limb([(x, 62, 7.6), (x - 1, 76, 6.6)], smooth=False), R, tex=T, amb=.02); [c.stamp(x - 7 + k * 4, 77, ["w", "W"]) for k in range(3)]
    hx, hy = 14 - q * 10 + u * 14, 48 + p.b - q * 2 + u * 4
    c.part(limb([(38, 60, 7), (27 - q * 6, 60, 6), (hx + 5, hy + 3, 6)]), R, tex=T)
    for x in (24, 28, 32): c.line([(x - q * 4, 56), (x + 1 - q * 4, 64)], R, 1, over=True)
    m = p.mouth
    c.part(blob([(hx + 6, hy + 4), (hx - 6, hy + 6 + m * 4), (hx - 6, hy + 9 + m * 4), (hx + 6, hy + 10)]), R, amb=-.15)
    c.part(blob([(hx - 11, hy + 2), (hx - 8, hy - 6), (hx + 2, hy - 9), (hx + 11, hy - 4), (hx + 11, hy + 5), (hx, hy + 6), (hx - 9, hy + 7, 1)]), R, tex=T, amb=.08, con=1.05)
    c.part(blob([(hx - 11, hy + 1), (hx - 5, hy + 1), (hx - 4, hy + 5), (hx - 10, hy + 7, 1)]), "bone", con=1.1)
    eye(c, hx - 5, hy - 5, "y", 5, "calm", p.blink); c.line([(hx - 7, hy - 7), (hx + 1, hy - 7)], R, 0, w=2)
    for k in range(3): c.part(limb([(hx - 2 + k * 3, hy + 7 + m * 3, 1.6), (hx - 3 + k * 3 + w * .4, hy + 14 + m * 3 - k, .7)]), "bone", con=1.0)


@creature("vulture_cleric", 84, 92, group=G, lunge=8, lean=.06)
def vulture_cleric(c, p):
    """Performs last rites, promptly, sometimes early."""
    R = "stone"
    F = feathers(.3, 5, 5)
    w = p.s
    q, u = p.hit, p.wind
    c.part(blob([(58, 68), (76, 76), (82, 87 + w, 1), (70, 85), (52, 80)]), R, tex=F, amb=-.2)
    for x, a in ((48, -.25), (38, 0)): c.part(limb([(x, 78, 2.4), (x - 1, 89, 1.9)], smooth=False), "clay", amb=a); c.part(limb([(x + 1, 90.4, 1.6), (x - 9, 90.6, 1.3)], smooth=False), "clay", amb=a)
    # hunched back, folded wings like a cope
    c.part(blob([(26, 58), (28, 40), (44, 28), (62, 32), (74, 48), (76, 68), (66, 80), (40, 84), (28, 76)]), R, tex=F, amb=-.02)
    c.part(blob([(44, 34), (62, 34), (75, 50), (79, 72), (74, 86, 1), (68, 78), (62, 85, 1), (56, 76), (48, 78, 1), (42, 58)]), R, tex=F, amb=.1)
    # stole and vestment
    c.part(blob([(27, 48), (38, 40), (44, 50), (46, 82), (28, 84)]), "bone", con=1.05, amb=-.05)
    c.part(poly([(30, 48), (36, 46), (39, 80), (32, 81)]), "violet", con=1.1); c.stamp(32, 70, [".y.", "yyy", ".y.", ".y."]); c.line([(32, 78), (38, 78)], "gold", 4)
    for x in (33, 36, 38): c.line([(x, 81), (x, 84)], "gold", 4)
    c.part(blob([(24, 44), (30, 36), (46, 30), (62, 34), (58, 42), (42, 48), (30, 52)]), "bone", tex=fur(.32, 1, 3, 3, 4), tuft=2, tdir=(0, 1), amb=.04)        # ruff
    # bald neck and head with a mitre
    dx, dy = u * 5 - q * 8, p.b + q * 6 - u * 2
    c.part(limb([(42, 38, 5), (32 + dx * .4, 34 + dy * .5, 4.2), (25 + dx, 24 + dy, 4.4)]), "pink", amb=-.02)
    with c.at(dx=dx, dy=dy, rot=p.mouth * 6, cx=26, cy=20):
        c.part(blob([(21, 11), (18, -2), (28, -14, 1), (39, -1), (38, 12)]), "violet", con=1.1); c.line([(28, -11), (28, 9)], "gold", 4, w=2); c.line([(22, -1), (35, -1)], "gold", 4, w=2); c.line([(20, 9), (29, 7), (38, 10)], "gold", 5, smooth=True, w=2)
        c.part(blob([(36, 9), (45, 14 + w, 1), (44, 26 + w, 1), (38, 22 + w)]), "violet", amb=-.1)
        c.part(blob([(16, 18), (19, 11), (29, 9), (38, 14), (37, 23), (28, 28), (19, 25)]), "pink", con=1.05, amb=.04)
        m = p.mouth
        c.part(blob([(22, 22), (12, 24 + m * 3), (12, 28 + m * 3), (22, 27 + m)]), "gold", amb=-.12)
        c.part(blob([(22, 13), (10, 15), (4, 21), (5, 29, 1), (11, 24), (23, 24)]), "gold", con=1.15, amb=.04); c.stamp(13, 17, ["kk"])
        eye(c, 22, 14, "o", 5, "angry", p.blink); c.line([(28, 21), (31, 23), (30, 26)], "pink", 1); c.part(limb([(26, 27, 2), (25 + w * .4, 33, 1.6)]), "red", con=1.1)
    # censer staff
    hx, hy = 14 - q * 10 - u * 3, 56 - u * 12
    a = -4 - u * 6 - q * 26
    with c.at(dx=hx - 14, dy=hy - 56, rot=a, cx=14, cy=56):
        c.part(limb([(14, 88 - q * 14, 1.7), (13, 30, 1.7)], smooth=False), "fur", con=1.1); c.part(limb([(13, 31, 1.8), (9, 24, 1.8), (2, 25, 1.7), (1, 30, 1.4)]), "fur", con=1.1)
    cx, cy = hx - 13 - q * 6 + u * 3 + w, hy - 8 + q * 4
    c.line([(hx - 12 + u * 6, hy - 27), (cx, cy - 6)], "gold", 3); c.part(blob([(cx - 5, cy), (cx - 4, cy - 5), (cx, cy - 7, 1), (cx + 4, cy - 5), (cx + 5, cy), (cx, cy + 5)]), "gold", con=1.2); c.stamp(cx - 2, cy - 2, ["o.o.o"])
    for k in range(3): o = (p.i + k * 1.3) % 4; c.part(ell(cx - 2 + math.sin(o * 2) * 3, cy - 9 - o * 4, 2.6 - o * .4, 2.2 - o * .3), "violet", lo=3, line=None, shadow=0)
    c.part(blob([(46, 46), (32, 50), (hx + 2, hy - 3), (hx - 2, hy + 2), (hx + 4, hy + 5), (34, 62), (48, 60)]), R, tex=F, amb=.14)


@creature("cactus_ancient", 88, 104, group=G, lunge=8, lean=.05)
def cactus_ancient(c, p):
    """Four hundred years old. Wants you off the lawn. This is the lawn."""
    R = "fern"
    w = p.s
    q, u = p.hit, p.wind

    def col(pts, amb=0.0):
        m = c.part(limb(pts), R, con=1.05, amb=amb)
        for d in (-.55, 0, .5): c.line([(x + r * d, y) for x, y, r in pts], R, 1 if d < .4 else 0, smooth=True, over=True)
        for i in range(len(pts) - 1):
            (x0, y0, r0), (x1, y1, r1) = pts[i], pts[i + 1]
            L = max(2, int(math.hypot(x1 - x0, y1 - y0) / 5))
            for k in range(L):
                t = k / L; x, y, r = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r0 + (r1 - r0) * t
                for d in (-.28, .24): c.stamp(x + r * d, y + (2 if d > 0 else 0), ["W.W", ".w."] if (k + (d > 0)) % 2 else ["W"])
        return m
    # root feet
    for q_ in ([(38, 94, 5), (26, 99, 3.6), (14, 102, 1.6)], [(52, 94, 5), (66, 98, 3.6), (78, 102, 1.4)], [(46, 96, 5), (46, 101, 3)]): c.part(limb(q_), "fur", tex=bark(.2, 4))
    # far arm
    col([(58, 58, 7), (74, 56, 6.6), (78, 42 + w * .5, 6.2), (77, 28 + w, 5)], -.08); c.stamp(74, 19 + w, [".PQP.", "PQyQP", ".PQP."])
    # trunk
    col([(46, 96, 13), (45, 70, 15), (45, 40, 14.6), (46, 20 - p.b, 11.5)], .02)
    # flower crown
    for x, y, f in ((36, 9, 0), (56, 9, 0), (46, 4, 1)):
        y -= p.b
        for a in range(6): t = a * 1.047 + .5; c.part(ell(x + math.cos(t) * 4.4, y + math.sin(t) * 3.4, 2.9, 2.5), "pink", amb=.1, shadow=0)
        c.part(ell(x, y, 2.4, 2.1), "gold", flat=4, line="sel", shadow=0)
    # face: brows of dry thorn, moustache of white spines
    if p.blink: c.line([(34, 36), (41, 37)], R, 0, w=2); c.line([(48, 37), (55, 36)], R, 0, w=2)
    else:
        for x in (33, 47): c.part(ell(x + 4, 36, 4.8, 4), "stone", flat=0, line=None, shadow=0); c.part(ell(x + 3.4, 36.4, 2.4, 2.4), "gold", flat=4, line=None, shadow=0); c.stamp(x + 2, 36, ["kk"])
    for x, s_ in ((36, 1), (52, -1)):
        for k in range(5): c.line([(x - 6 + k * 3, 31 + (k if s_ > 0 else 4 - k) * .6), (x - 8 + k * 3.4, 27 + (k if s_ > 0 else 4 - k) * .7)], "bone", 5 if k % 2 else 4, w=2)
    c.part(blob([(40, 39), (45, 38), (46, 46), (39, 47)]), R, amb=.14, con=1.1)
    m = p.mouth
    c.part(ell(43, 54 + m * 2, 6 + m, 1.6 + m * 5), "stone", flat=0, line=None, shadow=0)
    for s_ in (-1, 1):
        c.part(blob([(43, 46), (43 + s_ * 7, 46), (43 + s_ * 15, 53 + w * .4), (43 + s_ * 17, 60 + w * .5, 1), (43 + s_ * 9, 55), (43, 51)]), "bone", tex=fur(.3, 1, 3, 2, 5), con=1.05, amb=.05)
    for k in range(5): c.part(limb([(35 + k * 4, 60 + m * 5, 2), (35 + k * 4 + w * .4, 68 + m * 5 + (4 - abs(k - 2) * 2), .8)]), "bone", con=1.05)
    # nest with a tenant
    c.part(ell(56, 78, 6, 6.4), "stone", flat=0, line="full", shadow=0); c.part(ell(56, 80, 3.6, 3.8), "fur", line=None, shadow=0); c.stamp(53, 78, ["y.y", ".o."]) if not p.blink else None
    # near arm: a club of itself
    if q > .5: A = [(32, 60, 7.4), (18, 58, 7), (4, 54, 7), (-10, 52, 6)]
    elif u > .5: A = [(32, 60, 7.4), (18, 54, 7), (18, 34, 7), (24, 16, 6)]
    else: A = [(32, 62, 7.4), (16, 64, 7), (11, 50 + w * .5, 6.8), (12, 36 + w, 5.6)]
    col(A, .1); x, y, _ = A[-1]; c.stamp(x - 2 - q * 7, y - 9 + q * 7, [".PQP.", "PQyQP", ".PQP."])
    if q > .3:
        for x, y in ((-22, 44), (-26, 54), (-20, 62)): c.line([(x, y), (x + 5, y)], "bone", 5)
    grit(c, ((4, 94), (82, 88), (70, 100)), p)


# ---------------------------------------------------------------- elites
@creature("fossil_triceratops", 144, 98, group=G, lunge=13, lean=.03)
def fossil_triceratops(c, p):
    """Sixty-six million years to calm down. Did not."""
    w = p.s
    q, u = p.hit, p.wind
    # tail & far legs
    backbone(c, [(112, 42), (126, 50 + w * .4), (136, 62 + w), (143, 74 + w * 2)], 4, 1.4, 9, spine=1)
    for x in (68, 108): c.part(limb([(x, 58, 4), (x + 4, 72, 3.4)], smooth=False), "bone", amb=-.36); bone(c, (x + 4, 74), (x + 1, 90), 3, amb=-.36); c.part(limb([(x + 3, 95, 3), (x - 5, 95.4, 2.6)], smooth=False), "bone", amb=-.36)
    ribs(c, 70, 40, 7, 6, 32, 2, bow=5, far=True)
    # an amber heart, big as a lantern
    g = 1.2 if p.i % 2 else 0
    c.part(ell(84, 56, 9 + g, 9 + g), "ember", lo=2, con=1.2); c.part(ell(82, 53, 3.4, 3), "ember", flat=5, line=None, shadow=0); c.stamp(85, 57, ["k.k", ".k.", "k.k"])
    backbone(c, [(56, 36), (72, 29), (94, 28), (114, 41)], 4.6, 4.6, 11, spine=1.7)
    ribs(c, 66, 36, 8, 6, 36, 2.3, bow=6)
    # hips, shoulder
    c.part(blob([(98, 34), (112, 30), (124, 40), (120, 52), (108, 58), (102, 48)]), "bone", con=1.1); c.part(ell(112, 46, 3.4, 3.4), "stone", flat=0, line=None, shadow=0)
    c.part(blob([(58, 36), (68, 32), (72, 46), (66, 60), (58, 56)]), "bone", con=1.1, amb=.04)
    for x, y in ((62, 58), (112, 52)):
        lift = u * 5 if x == 62 else 0
        bone(c, (x, y), (x + 5, 75 - lift), 3.8, amb=.02); bone(c, (x + 5, 77 - lift), (x + 1, 90 - lift), 3.2)
        c.part(limb([(x + 2, 94.6 - lift, 3.4), (x - 8, 95 - lift, 3)], smooth=False), "bone", con=1.15); [c.stamp(x - 11 + k * 4, 94 - lift, ["wW", "wW"]) for k in range(3)]
    # moss and a nest it refuses to discuss
    c.part(blob([(96, 26), (104, 20), (116, 24), (112, 30), (100, 30)]), "fur", tex=bark(.3, 2)); c.part(ell(103, 20, 2.6, 3), "blue"); c.part(ell(109, 20.6, 2.6, 3), "blue", amb=.1)
    # head goes down, horns come up
    with c.at(dx=u * 5 - q * 6, dy=p.b * .7 + q * 7, rot=u * 10 - q * 10, cx=54, cy=44):
        # frill, scalloped with studs
        c.part(blob([(50, 58), (46, 38), (48, 18), (60, 5), (74, 4), (84, 16), (86, 34), (80, 50), (66, 60)]), "bone", con=1.12, amb=-.1, tex=grain(.14, 5))
        for x, y in ((55, 9), (66, 3), (77, 6), (85, 17), (88, 30), (84, 44), (76, 55)): c.part(poly([(x - 4, y + 2), (x + (x - 62) * .22, y + (y - 32) * .22), (x + 4, y + 2), (x, y + 6)]), "gold", con=1.1)
        for q_ in ([(60, 18), (70, 14), (77, 24), (74, 36), (64, 34)],): c.part(blob(q_), "stone", lo=0, hi=1, line="full", shadow=0)
        c.line([(52, 24), (56, 32), (52, 38)], "bone", 1); c.line([(80, 38), (74, 42), (76, 50)], "bone", 1)
        # painted band: somebody worshipped this once
        c.line([(52, 50), (62, 54), (74, 50), (82, 40)], "red", 3, smooth=True, w=2); c.line([(53, 53), (62, 57), (75, 53)], "red", 2, smooth=True)
        c.part(limb([(52, 30, 3.4), (40, 20, 3), (24, 12, 2.4), (8, 9, .8)]), "bone", amb=-.14, con=1.2)
        m = p.mouth
        c.part(blob([(50, 56), (36, 60 + m * 4), (22, 62 + m * 6), (20, 66 + m * 6), (34, 69 + m * 5), (54, 64)]), "bone", amb=-.12, con=1.1)
        c.part(blob([(58, 34), (62, 48), (54, 60), (36, 59), (22, 60), (12, 68, 1), (9, 56), (18, 42), (32, 34), (46, 28)]), "bone", con=1.12, amb=.06, tex=grain(.1, 5))
        c.part(blob([(22, 58), (12, 68, 1), (9, 56), (15, 47), (22, 50)]), "stone", con=1.1, amb=.1)            # horny beak
        c.part(poly([(20, 44), (20, 30), (29, 38), (30, 42)]), "bone", con=1.2)
        c.part(blob([(26, 48), (33, 46), (32, 53), (26, 54)]), "stone", flat=0, line=None, shadow=0)
        socket(c, 45, 44, 5.4, p, "ember"); c.part(blob([(38, 40, 1), (46, 36), (54, 40, 1), (46, 41)]), "bone", amb=.14)
        c.part(limb([(52, 38, 4.2), (40, 29, 3.7), (22, 22, 2.8), (3, 20, .9)]), "bone", con=1.2, amb=.1)
        for x, y in ((46, 34), (40, 29.5)): c.line([(x - 2, y + 4), (x + 2, y - 4)], "gold", 4, w=2)
        c.line([(3, 20), (12, 20)], "bone", 5)
    grit(c, ((4, 90), (138, 40), (48, 92), (128, 92)), p)


@creature("the_paleontologist", 112, 112, group=G, lunge=8, lean=.05)
def the_paleontologist(c, p):
    """A hyrax with tenure, a sandstorm for a coat, and no respect for burial."""
    R = "fur"
    w = p.s
    q, u = p.hit, p.wind
    ph = p.i * 1.57 if p.anim == "idle" else 0
    # the coat: rising sand, carrying finds
    for k in range(6):
        t = k / 5; y = 107 - k * 9; r = 38 - t * 11; x = 62 + math.sin(ph + k) * 2.4
        c.part(blob([(x - r, y), (x - r * .7, y - 6), (x, y - 8), (x + r * .8, y - 6), (x + r + 4, y - 3), (x + r * .5, y + 5), (x - r * .5, y + 5)]), "a7sand", amb=-.2 + t * .12, con=1.15, tex=grain(.16, 4, k))
        c.line([(x - r * .8, y + 1), (x, y + 3.4), (x + r * .8, y - 1)], "a7sand", 5 if k % 2 else 1, smooth=True, over=True)
    # orbiting exhibits
    fl = lambda k: math.sin(ph + k) * 2
    c.part(blob([(86, 80 + fl(0)), (96, 74 + fl(0)), (107, 79 + fl(0)), (106, 89 + fl(0)), (94, 91 + fl(0))]), "bone", con=1.1); c.part(ell(94, 81 + fl(0), 2.6, 2.8), "stone", flat=0, line=None, shadow=0); c.part(poly([(103, 78 + fl(0)), (110, 68 + fl(0)), (108, 82 + fl(0))]), "bone")
    bone(c, (26, 96 + fl(2)), (38, 91 + fl(2)), 2.2)
    c.part(ell(74, 98 + fl(1), 6, 6), "clay", con=1.1); c.line([(74, 98 + fl(1)), (77, 97 + fl(1)), (75, 101 + fl(1)), (71, 98 + fl(1)), (74, 94 + fl(1)), (78, 96 + fl(1))], "clay", 1, smooth=True)
    # robe, tool belt
    c.part(blob([(42, 54), (56, 48), (74, 52), (84, 66), (86, 84), (76, 80), (66, 87, 1), (56, 80), (44, 86, 1), (36, 74)]), "clay", con=1.05, amb=-.04, tex=bark(.14, 5))
    c.part(limb([(38, 73, 2.6), (58, 76, 3), (84, 70, 2.6)]), "fur", con=1.1, amb=-.2); c.part(rect(54, 73, 7, 6), "gold", con=1.2)
    c.part(limb([(68, 76, 1.4), (69, 86, 1.4)], smooth=False), "red"); c.part(blob([(66, 86), (72, 86), (73, 92), (65, 92)]), "bone", tex=bark(.3, 1)); c.part(blob([(44, 76), (50, 76), (50, 84), (44, 84)]), "fur")
    # far arm: raises the exhibits
    fx, fy = 92 - u * 4, 48 - u * 14 + q * 6
    c.part(limb([(74, 58, 5), (86, 60 - u * 6, 4.4), (fx, fy, 3.6)]), "clay", amb=-.2); c.part(ell(fx, fy - 2, 3.6, 3.4), R)
    if u > .3 or p.anim == "idle":
        for k in range(3): t = ph + k * 2.1; c.part(ell(fx + math.cos(t) * 8, fy - 12 + math.sin(t) * 4, 1.8, 1.8), "bone", con=1.1)
    # scarf
    c.part(blob([(64, 48), (80, 44 + w), (98, 34 + w * 2, 1), (92, 44 + w * 2), (101, 48 + w * 2, 1), (80, 54 + w), (66, 56)]), "red", con=1.1)
    # head
    dy = p.b * .8 + q * 3
    with c.at(dx=u * 3 - q * 5, dy=dy, rot=p.mouth * 5, cx=56, cy=38):
        T = fur(.2, 1, 2)
        c.part(ell(41, 22, 4, 4.4), R, amb=-.2)
        c.part(blob([(28, 38), (33, 28), (43, 20), (57, 17), (70, 22), (76, 34), (72, 46), (59, 52), (42, 50), (32, 45)]), R, tex=T, tuft=2, tdir=(2, 1))
        c.part(blob([(28, 38), (39, 36), (50, 39), (53, 46), (44, 52), (32, 48), (26, 43)]), "bone", tex=fur(.12, 1, 1), line=None, shadow=0)
        if p.mouth > .3: c.part(blob([(32, 44), (42, 44), (41, 45 + p.mouth * 7), (35, 45 + p.mouth * 7)]), "pink", hi=2, line=None, shadow=0)
        c.stamp(26, 36, ["kkkkk", "kPkkk", ".kkk."])
        c.line([(29, 39), (30, 43), (35, 44), (42, 43), (46, 41)], R, 0)
        c.stamp(31, 44, ["wWWk", "wwWk", "wwbk", ".wbk", ".wbk", "..wk"]); c.stamp(39, 44, ["wWk", "wwk", "wbk", ".wk"])
        # grey professor's whiskers
        for k in range(4): c.part(limb([(46 + k * 4, 46, 2.4), (47 + k * 4, 54 + (k % 2) * 3, .8)]), "bone", amb=-.02)
        c.part(ell(68, 26, 5, 5.4), R, tex=T); c.part(ell(67.6, 27, 2.8, 3), "pink", hi=3, amb=-.1, line=None, shadow=0)
        # brass spectacles, one lens cracked, both glowing with a new hypothesis
        for x, r in ((36, 5), (49, 6.2)):
            c.part(ell(x, 31, r, r), "gold", con=1.2); c.part(ell(x, 31, r - 1.8, r - 1.8), "a7sky", flat=5 if not p.blink else 2, line=None, shadow=0)
            if not p.blink: c.stamp(x - 2, 30, ["kk", "kk"])
        c.line([(47, 27), (50, 31), (49, 35)], "gold", 1); c.line([(55, 30), (64, 27)], "gold", 3)
        for x, y, x1, y1 in ((32, 26, 39, 24), (44, 22, 55, 24)): c.line([(x, y), (x1, y1)], "bone", 5, w=2)
        # pith helmet with a trophy horn
        c.part(blob([(37, 19), (41, 7), (54, 1), (68, 6), (74, 21)]), "bone", con=1.15, amb=-.06, tex=grain(.1, 4)); c.part(limb([(29, 21, 2), (48, 18, 2.8), (66, 20, 2.8), (82, 28, 2)]), "bone", con=1.15)
        c.line([(37, 16), (54, 13), (73, 18)], "red", 3, smooth=True, w=3); c.part(blob([(50, 3), (55, 3), (56, -10, 1)]), "bone", con=1.2)
    # the femur (excellent specimen; excellent club)
    hx, hy = 28 - q * 12 + u * 14, 66 - u * 14
    with c.at(dx=hx - 28, dy=hy - 66, rot=-24 + u * 66 - q * 52, cx=28, cy=66):
        c.part(limb([(28, 74, 2.8), (28, 48, 3), (28, 26, 4)], smooth=False), "bone", con=1.2)
        for x, y, r in ((25, 76, 3.4), (31, 76, 3.4), (22, 22, 5.6), (33, 21, 6)): c.part(ell(x, y, r, r), "bone", con=1.2)
        c.part(rect(24.6, 34, 7, 7), "red", flat=3); c.stamp(26, 36, ["wwww", "w..w"])
    c.part(limb([(50, 58, 6), (38, 66 - u * 4, 5), (hx + 4, hy + 1, 4)]), "clay", con=1.05, amb=.08); c.part(ell(hx, hy, 4.2, 4), R, con=1.1); c.line([(hx - 3, hy), (hx, hy)], R, 0)
    grit(c, ((8, 104), (16, 84), (102, 100), (104, 62), (24, 110)), p)


@creature("amber_scarab", 116, 92, group=G, lunge=9, lean=.03)
def amber_scarab(c, p):
    """A jewel with legs. Inside it, something small has been screaming since the Cretaceous."""
    R = "ember"
    w = p.s
    q, u = p.hit, p.wind
    st = w if p.anim == "idle" else 0
    for x, d in ((52, 1), (68, -1), (84, 1)): c.part(limb([(x, 66, 3.4), (x + 9, 68, 3), (x + 10 + st * d, 89, 2)], smooth=False), "gold", amb=-.4)
    # wings flare open behind on the strike
    if q > .2 or u > .3:
        for a, k in ((-.1, 0), (.06, 1)): c.part(blob([(66, 34), (84 + k * 4, 8 - q * 6 + k * 10), (110, 2 + k * 14, 1), (112, 22 + k * 10), (90, 44)]), "blue", lo=3, amb=a, tex=bark(.2, 4))
    # translucent amber dome
    b = c.part(blob([(38, 62), (40, 38), (54, 20), (74, 14), (94, 22), (107, 42), (108, 62), (98, 72), (54, 74)]), R, con=1.0, amb=-.02, lo=2)
    c.mark(blob([(46, 64), (52, 40), (74, 28), (94, 40), (100, 62), (80, 70)]), None, d=1, within=b)
    # the passenger: a small raptor, folded, eye open
    d = "clay"
    c.part(limb([(86, 48, 4), (96, 47, 2.8), (99, 38, 2), (92, 29, 1.4), (80, 27, .8)]), d, lo=0, hi=2, line=None, shadow=0)
    c.part(blob([(66, 48), (76, 40), (88, 44), (90, 56), (78, 62), (68, 58)]), d, lo=0, hi=2, line=None, shadow=0)
    c.part(limb([(70, 50, 3), (64, 40, 2.6), (60, 38, 3.2)]), d, lo=0, hi=2, line=None, shadow=0); c.part(blob([(66, 33), (60, 32), (55, 36), (44, 39), (44, 42), (56, 43), (60, 45), (66, 41)]), d, lo=0, hi=2, line=None, shadow=0)
    for q_ in ([(72, 58), (66, 63), (72, 66)], [(80, 60), (76, 66), (82, 67)], [(70, 53), (64, 54), (62, 51)]): c.line(q_, d, 1, w=2)
    c.line([(46, 41), (56, 41)], d, 3)
    if not p.blink: c.stamp(58, 35, ["ww", "wk"])
    for x, y, r in ((50, 56, 1.6), (94, 58, 2), (86, 30, 1.8), (72, 33, 1.3)): c.part(ell(x, y, r, r), R, flat=5, line=None, shadow=0)
    # gloss and gold strapwork
    c.line([(47, 38), (56, 26), (70, 19)], "bone", 5, smooth=True, w=2); c.line([(45, 46), (44, 52)], "bone", 5, w=2); c.line([(100, 46), (103, 60)], R, 5, smooth=True)
    c.part(limb([(36, 64, 3.6), (56, 72, 4), (84, 73, 4), (109, 62, 3.4)]), "gold", con=1.2)
    c.part(limb([(88, 17, 2.4), (98, 34, 2.4), (102, 64, 2.4)]), "gold", con=1.2)
    for x, y in ((48, 70), (62, 74), (76, 75), (92, 71)): c.part(ell(x, y, 2.2, 2.2), "teal", con=1.2)
    # head plate, sun disc between the horns
    with c.at(dx=7 + u * 4 - q * 7, dy=2, rot=-q * 8 + u * 5, cx=40, cy=56):
        c.part(blob([(28, 62), (26, 48), (34, 38), (46, 36), (52, 48), (50, 64), (38, 70)]), "gold", con=1.2, amb=.02)
        c.line([(36, 42), (44, 52), (42, 66)], "gold", 1, smooth=True); c.part(blob([(38, 42), (47, 41), (47, 51), (40, 53)]), "teal", con=1.15)
        c.part(blob([(10, 60), (14, 50), (26, 46), (34, 52), (33, 64), (22, 69), (13, 67)]), "gold", con=1.2, amb=.08)
        for k in range(4): c.part(poly([(10 + k * 4, 66 + k * .6), (14 + k * 4, 67 + k * .6), (8 + k * 4, 73 + k * .4)]), "gold", con=1.2)          # clypeus teeth
        eye(c, 19, 52, "o", 6, "angry", p.blink)
        for pts in ([(28, 48, 3), (28, 34, 2.6), (20, 22, 2), (10, 18, .8)], [(18, 50, 2.6), (12, 40, 2.2), (4, 36, 1.6), (-3, 38, .7)]): c.part(limb(pts), "gold", con=1.2, amb=-.02)
        c.part(ell(8, 27, 6.4, 6.4), "red", con=1.15, amb=.1); c.part(ell(7, 26, 3, 3), "ember", flat=5, line=None, shadow=0)
        for k in range(8): t = k * .785 + p.i * .39; c.px(8 + math.cos(t) * 9.4, 27 + math.sin(t) * 9.4, "gold", 5)
        o = p.mouth
        c.part(limb([(16, 68, 2), (10 - o * 3, 73 + o * 2, 1.4), (13, 77 + o * 2, .7)]), "bone", con=1.1)
    for x, d in ((48, -1), (66, 1), (86, -1)):
        lf = u * 8 if x == 48 else 0
        c.part(limb([(x, 71, 4), (x + 8, 74 - lf, 3.4), (x + 4 + st * d - lf, 89 - lf, 2.2)], smooth=False), "gold", con=1.2, amb=.04); c.part(ell(x + 8, 74 - lf, 2, 2), "teal", con=1.2)
    grit(c, ((4, 84), (110, 84), (30, 88)), p)


# ---------------------------------------------------------------- bosses
def _crew(c, p, who):
    """Two pirates, one and a half skeletons between them. The blue bones are all A's."""
    A = who == "a"
    w = p.s
    q, u = p.hit, p.wind
    B = "bone"
    coat = "blue" if A else "red"
    # tail
    backbone(c, [(86, 66), (104, 70 + w * .5), (120, 78 + w), (136, 76 + w * 2)], 4.4, 1.6, 11, spine=1)
    # far leg
    bone(c, (78, 74), (86, 92), 3.8, amb=-.34); bone(c, (86, 94), (80, 110), 3, amb=-.34); c.part(limb([(82, 116, 3), (70, 116.4, 2.4)], smooth=False), B, amb=-.34)
    # coat tails
    c.part(blob([(58, 46), (80, 44), (96, 62), (104, 92 + w), (98, 100 + w, 1), (92, 92), (86, 102 + w, 1), (80, 90), (72, 96, 1), (62, 74)]), coat, con=1.05, amb=-.14, tex=bark(.16, 5))
    c.line([(96, 64), (104, 92 + w), (98, 99 + w)], "gold", 4, smooth=True)
    # torso
    ribs(c, 52, 50, 5, 6, 24, 2, bow=4, far=True)
    backbone(c, [(82, 70), (72, 58), (62, 46), (54, 36)], 5, 4.2, 7, spine=1.2)
    ribs(c, 54, 47, 5, 6.4, 27, 2.4, bow=5, drop=3)
    c.part(blob([(72, 62), (86, 58), (94, 68), (88, 80), (76, 80)]), B, con=1.1); c.part(ell(84, 71, 3, 3), "stone", flat=0, line=None, shadow=0)
    c.part(limb([(66, 72, 3), (78, 78, 3.4), (94, 72, 3)]), "fur", con=1.1); c.part(rect(72, 73, 8, 8), "gold", con=1.2); c.part(rect(74.6, 75.6, 3, 3), "stone", flat=0, line=None)
    # near leg: A has a peg; B wears A's missing shin, painted blue
    bone(c, (82, 78), (72, 95), 4.4, amb=.04)
    if A: c.part(limb([(72, 97, 3.4), (74, 118, 2.4)], smooth=False), "fur", con=1.2, tex=bark(.14, 4)); c.part(limb([(69, 98, 2), (77, 98, 2)], smooth=False), "gold", con=1.2)
    else: bone(c, (72, 97), (80, 111), 3.4, "blue"); c.part(limb([(78, 116, 3.2), (62, 116.4, 2.8)], smooth=False), B, con=1.15); [c.stamp(57 + k * 4, 115, ["wW", ".W"]) for k in range(3)]
    # open coat, lapels
    c.part(blob([(62, 40), (76, 42), (86, 58), (80, 62), (74, 80), (68, 72), (70, 54)]), coat, con=1.08, tex=bark(.12, 5)); c.line([(62, 41), (70, 54), (68, 72)], "gold", 4, smooth=True, w=2)
    c.part(limb([(58, 40, 3.6), (70, 39, 4.4), (78, 45, 3.6)]), "gold", con=1.2)
    for k in range(4): c.line([(70 + k * 3, 43 + k), (71 + k * 3, 48 + k)], "gold", 5 if k % 2 else 3)
    # far arm
    if A:      # hook
        ax, ay = 34 - q * 4, 70 - u * 6
        c.part(limb([(58, 48, 3), (46, 60, 2.8), (ax, ay, 2.4)], smooth=False), B, amb=-.26); c.part(ell(ax, ay, 3.6, 3.6), "gold"); c.part(limb([(ax - 2, ay, 1.8), (ax - 9, ay + 1, 1.7), (ax - 11, ay + 8, 1.5), (ax - 5, ay + 10, .7)]), "steel", con=1.2)
    else:      # lantern
        c.part(limb([(58, 48, 3), (46, 58, 2.8), (36, 58 - u * 8, 2.4)], smooth=False), B, amb=-.26); ly = 66 - u * 8 + w * .5
        c.line([(35, 58 - u * 8), (35, ly)], "gold", 3); c.part(blob([(29, ly + 2), (35, ly - 2, 1), (41, ly + 2), (41, ly + 14), (29, ly + 14)]), "gold", con=1.2); c.part(rect(31.5, ly + 4, 7, 8), "ember", flat=4 + p.i % 2, line=None, shadow=0)
    # neck and skull
    dx, dy = u * 5 - q * 8, p.b + q * 3
    backbone(c, [(56, 38), (50 + dx * .5, 32 + dy * .5), (44 + dx, 28 + dy)], 4, 3.6, 4, spine=.8)
    with c.at(dx=dx, dy=dy, rot=0, cx=46, cy=26):
        m = p.mouth
        if A:      # long carnivore skull, tricorne, eyepatch
            with c.at(rot=-m * 24 - 3, cx=48, cy=30):
                c.part(blob([(54, 26), (52, 36), (32, 39), (12, 37), (12, 33), (32, 34), (46, 30)]), B, amb=-.1, con=1.1); teeth(c, [(14, 33), (40, 33)], 4, 3, True)
                c.part(blob([(14, 38), (22, 39), (18, 48 + w), (14, 52 + w, 1)]), "ember", tex=fur(.2, 1, 3))
            with c.at(rot=m * 7, cx=48, cy=26):
                c.part(blob([(8, 28), (11, 20), (28, 15), (40, 9), (54, 11), (59, 22), (54, 31), (36, 31), (12, 32)]), B, con=1.12, amb=.06, tex=grain(.1, 4)); teeth(c, [(11, 32), (42, 31)], 4, 4)
                c.part(blob([(26, 20), (34, 18), (34, 26), (27, 26)]), "stone", flat=0, line=None, shadow=0); c.part(ell(16, 23, 2, 1.6), "stone", flat=0, line=None, shadow=0)
                socket(c, 45, 20, 4.6, p, "teal"); c.px(38, 31, "gold", 5); c.px(38, 32, "gold", 4); c.px(38, 33, "gold", 4)
                c.part(blob([(24, 12, 1), (38, 6), (46, -8), (58, -8), (64, 4), (76, 4, 1), (66, 14), (48, 12)]), "blue", con=1.1, amb=-.1); c.line([(25, 12), (47, 11), (65, 13), (75, 5)], "gold", 4, smooth=True, w=2)
                c.stamp(48, -3, [".WWW.", "WkWkW", "WWWWW", ".W.W."]); c.part(blob([(60, -4), (70, -16 + w), (82, -14 + w, 1), (74, -6 + w), (64, 2)]), "ember", tex=feathers(.2, 4, 3))
        else:      # horned skull, bandana, gold tooth, spyglass eye
            with c.at(rot=-m * 20 - 2, cx=48, cy=32):
                c.part(blob([(54, 28), (52, 38), (36, 42), (20, 41), (18, 36), (34, 36), (46, 32)]), B, amb=-.1, con=1.1); teeth(c, [(20, 36), (40, 35)], 4, 2, True)
            with c.at(rot=m * 7, cx=48, cy=26):
                c.part(blob([(12, 34, 1), (12, 24), (20, 15), (34, 10), (50, 9), (60, 20), (55, 32), (36, 33), (20, 32)]), B, con=1.12, amb=.06, tex=grain(.1, 4)); teeth(c, [(19, 33), (42, 33)], 4, 3); c.part(rect(26.5, 32, 3, 4), "gold", flat=5)
                c.part(blob([(22, 21), (28, 20), (28, 27), (23, 27)]), "stone", flat=0, line=None, shadow=0)
                c.part(poly([(16, 20), (12, 6), (25, 15)]), B, con=1.2)
                socket(c, 42, 22, 5.4, p, "teal")
                c.part(blob([(28, 12), (40, 4), (56, 5), (63, 16), (60, 22), (46, 13), (32, 16)]), "red", con=1.1); [c.stamp(x, y, ["ww", "ww"]) for x, y in ((38, 8), (47, 7), (55, 12))]
                c.part(blob([(60, 18), (76, 14 + w, 1), (70, 21 + w), (79, 27 + w * 2, 1), (61, 24)]), "red", con=1.1)
                c.part(limb([(46, 8, 3.4), (42, -4, 2.8), (32, -13, 1)]), B, con=1.2, amb=.08); c.line([(42, 1), (48, 0)], "gold", 4, w=2)
    # weapon arm. A's is its own; B's is A's other one (blue cuff)
    hx, hy = (24 - q * 14 + u * 10, 82 - u * 20 - q * 14) if A else (22 - q * 12 + u * 14, 84 - u * 30 - q * 10)
    c.part(limb([(64, 50, 5.4), (54, 62 - u * 4, 5)], smooth=False), coat, con=1.1, amb=.08); c.part(limb([(50, 60 - u * 4, 2.6), (54, 67 - u * 4, 2.6)], smooth=False), "gold", con=1.2)
    bone(c, (51, 66 - u * 5), (hx + 6, hy - 1), 3, "bone" if A else "blue", amb=.06)
    if A:      # cutlass
        with c.at(dx=hx - 24, dy=hy - 82, rot=-26 + u * 70 - q * 46, cx=24, cy=82):
            c.part(blob([(20, 80), (15, 62), (4, 44), (5, 34, 1), (18, 46), (27, 62), (28, 80)]), "steel", con=1.2); c.line([(7, 40), (13, 52), (21, 66), (24, 78)], "steel", 5, smooth=True); c.stamp(19, 58, ["k", "k"]); c.stamp(13, 48, ["k"])
            c.part(limb([(17, 81, 2.2), (31, 80, 2.2)], smooth=False), "gold", con=1.2); c.part(limb([(31, 80, 1.8), (33, 88, 1.8), (26, 92, 1.8)]), "gold", con=1.2)
    else:      # anchor
        with c.at(dx=hx - 22, dy=hy - 84, rot=-30 + u * 80 - q * 44, cx=22, cy=84):
            c.part(limb([(22, 92, 2.6), (22, 46, 2.8)], smooth=False), "steel", con=1.2); c.part(limb([(15, 78, 2), (29, 78, 2)], smooth=False), "fur", con=1.2)
            c.part(limb([(4, 56, 2), (10, 46, 3.4), (22, 42, 4), (34, 46, 3.4), (40, 56, 2)]), "steel", con=1.2)
            for x, d in ((4, 1), (40, -1)): c.part(poly([(x - 5, 57), (x, 65), (x + 5, 57), (x, 50)]), "steel", con=1.2)
            c.part(ell(22, 96, 4.4, 4.4) - ell(22, 96, 2, 2), "gold", con=1.2)
    for k in range(3): c.part(limb([(hx + 5, hy - 3 + k * 2.4, 1.3), (hx - 2, hy - 2 + k * 2.4, 1.2)], smooth=False), B, con=1.15, amb=.06)
    grit(c, ((8, 114), (118, 110), (40, 116), (128, 58)), p)


@creature("the_skeleton_crew_a", 136, 120, group=G, lunge=11, lean=.05)
def the_skeleton_crew_a(c, p):
    _crew(c, p, "a")


@creature("the_skeleton_crew_b", 136, 120, group=G, lunge=11, lean=.05)
def the_skeleton_crew_b(c, p):
    _crew(c, p, "b")


@creature("sandstone_titan", 212, 158, group=G, lunge=6, lean=.02, breathe=.018)
def sandstone_titan(c, p):
    """For nine thousand years it was a landmark. There is still a shrine on it."""
    R = "clay"
    w = p.s
    q, u = p.hit, p.wind
    K = dict(tex=rock(13, .32, .2, 5), con=1.05)

    def strata(m, y0, y1, seed=0, d=-1):
        for k, y in enumerate(range(y0, y1, 9)):
            pts = [(x, y + math.sin(x / 19 + k + seed) * 2.2) for x in range(-10, 222, 6)]
            c.mark(limb([(x, yy, 1.1 + (k % 3 == 0) * 1.1) for x, yy in pts]), None, d=d if k % 2 else 1, within=m)
    # tail: a sliding ridge
    t = c.part(blob([(166, 98), (186, 112), (200, 134 + w), (212, 157, 1), (184, 157), (160, 134)]), R, amb=-.14, **K); strata(t, 100, 158, 2)
    # far legs
    for x in (98, 158): l = c.part(blob([(x - 11, 104), (x + 11, 104), (x + 10, 140), (x + 13, 157), (x - 13, 157), (x - 10, 140)]), R, amb=-.4, **K)
    # body: the mesa
    b = c.part(blob([(70, 108), (76, 80), (94, 58), (112, 50), (124, 38, 1), (142, 36, 1), (152, 48), (172, 66), (184, 92), (182, 116), (162, 130), (124, 134), (88, 128)]), R, amb=-.02, **K)
    strata(b, 44, 134, 0)
    c.mark(blob([(76, 122), (120, 126), (176, 112), (170, 140), (90, 142)]), None, d=-1, within=b)
    c.speckle(b, "gold", .72, 9, 6)
    # fossil ribs showing where the cliff has fallen away
    c.part(blob([(112, 84), (128, 76), (150, 80), (160, 96), (148, 112), (122, 112)]), "red", lo=0, hi=2, line="sel", tex=rock(8, .3, .2, 2))
    for k in range(5): c.part(limb([(120 + k * 8, 80 - (k in (1, 2)) * 2, 2), (116 + k * 8.4, 94, 2.1), (120 + k * 8, 109 - k, 1.4)]), "bone", con=1.1)
    # heart-light between them
    g = 1 if p.i % 2 or p.anim != "idle" else 0
    c.part(ell(139, 95, 4 + g, 5 + g), "ember", flat=4, line=None, shadow=0); c.part(ell(139, 95, 2, 2.6), "ember", flat=5, line=None, shadow=0)
    # the shrine: pillared, tiny, still tended
    c.part(poly([(123, 38), (143, 38), (143, 34), (123, 34)]), "bone", con=1.1)
    for x in (126, 132, 138): c.part(rect(x - .5, 22, 3, 12), "bone", con=1.1)
    c.part(poly([(120, 23), (133, 13), (146, 23)]), "red", con=1.15); c.part(ell(133.5, 30, 1.6, 2), "ember", flat=5, line=None, shadow=0)
    c.line([(146, 23), (158, 30 + w), (168, 44 + w), (174, 66)], "fur", 1, smooth=True)
    for x, y, r in ((151, 27, "blue"), (158, 32, "gold"), (164, 39, "red"), (170, 51, "teal")): c.part(poly([(x, y + w), (x + 5, y + 2 + w), (x + 1, y + 6 + w)]), r, flat=4, line="sel", shadow=0)
    # carved stairs, a dead tree, a cactus
    for k in range(6): c.line([(120 - k * 3, 44 + k * 5), (127 - k * 3, 44 + k * 5)], "bone", 4); c.line([(120 - k * 3, 46 + k * 5), (127 - k * 3, 46 + k * 5)], R, 0)
    c.part(limb([(166, 62, 2.4), (166, 50, 2.2)], smooth=False), "fern", con=1.1); c.part(limb([(167, 58, 1.6), (172, 57, 1.5), (172, 52, 1.3)]), "fern")
    # near legs like buttresses
    for x, a in ((84, .06), (146, .02)):
        lf = (u * 9 if x == 84 else 0)
        l = c.part(blob([(x - 15, 100), (x, 92), (x + 15, 100), (x + 13, 138 - lf), (x + 17, 157 - lf), (x - 17, 157 - lf), (x - 13, 138 - lf)]), R, amb=a, **K); strata(l, 102, 156, x)
        for k in range(3): c.part(blob([(x - 17 + k * 9, 157 - lf), (x - 16 + k * 9, 150 - lf), (x - 11 + k * 9, 148 - lf), (x - 8 + k * 9, 157 - lf)]), "bone", con=1.15)
        for pts in ([(x - 6, 104), (x - 2, 114), (x - 8, 124), (x - 4, 134)],): c.line(pts, R, 0, over=True)
    # neck: an arch of weathered stone, head coming down
    hx, hy = 30 - q * 8 + u * 10, 34 - u * 12 + q * 42 + p.b
    n = c.part(limb([(96, 88, 25), (82, 64 - u * 4 + q * 4, 19), (66, 42 - u * 8 + q * 16, 15), (hx + 16, hy + 2, 12)]), R, amb=.05, **K); strata(n, 10, 110, 4)
    for x, y, r in ((92, 60, 5), (80, 44 + q * 6, 4.6), (68, 27 + q * 13 - u * 8, 4)): c.part(poly([(x - r, y + 3), (x + r * .6, y - r * 2.2), (x + r * 1.4, y + 4)]), "bone", con=1.15, amb=-.05)
    m = p.mouth
    with c.at(rot=-q * 14, cx=hx, cy=hy):
        # jaw
        with c.at(rot=-m * 18 - 2, cx=hx + 16, cy=hy + 8):
            c.part(blob([(hx + 20, hy + 6), (hx, hy + 10), (hx - 22, hy + 10), (hx - 24, hy + 16), (hx - 8, hy + 21), (hx + 18, hy + 18)]), R, amb=-.12, **K)
            for k in range(6): c.part(rect(hx - 21 + k * 5, hy + 7, 4, 5), "bone", con=1.1)
        if m > .3: c.part(blob([(hx + 14, hy + 5), (hx - 20, hy + 6), (hx - 18, hy + 10 + m * 6), (hx + 12, hy + 10)]), "ember", lo=0, hi=2, line=None, shadow=0)
        c.part(blob([(hx - 27, hy + 6), (hx - 25, hy - 4), (hx - 12, hy - 8), (hx - 2, hy - 18), (hx + 14, hy - 17), (hx + 25, hy - 6), (hx + 23, hy + 9), (hx + 4, hy + 11), (hx - 22, hy + 11)]), R, amb=.1, **K)
        for k in range(6): c.part(rect(hx - 23 + k * 5.4, hy + 9, 4, 5), "bone", con=1.1, amb=.05)
        c.part(blob([(hx - 14, hy - 6), (hx - 7, hy - 11), (hx - 3, hy - 4), (hx - 9, hy)]), "red", lo=0, hi=1, line=None, shadow=0); c.part(ell(hx - 21, hy, 2.4, 1.8), "red", flat=0, line=None, shadow=0)
        # eye under a landslide of a brow
        c.part(ell(hx + 6, hy - 4, 6, 5.6), "stone", flat=0, line=None, shadow=0)
        if p.blink: c.line([(hx + 1, hy - 3), (hx + 10, hy - 3)], "ember", 3)
        else: c.part(ell(hx + 5, hy - 3.4, 3.8, 3.4), "ember", flat=4, line=None, shadow=0, fixed=True); c.stamp(hx + 3, hy - 5, ["kk", "kk", "kk"]); c.px(hx + 6, hy - 5, "ember", 5)
        c.part(blob([(hx - 3, hy - 7, 1), (hx + 6, hy - 13), (hx + 17, hy - 8, 1), (hx + 7, hy - 7)]), "bone", con=1.1, amb=-.05)
        c.line([(hx + 14, hy - 4), (hx + 18, hy + 2), (hx + 14, hy + 8)], R, 0, over=True)
        c.part(blob([(hx + 2, hy - 17), (hx + 8, hy - 23), (hx + 18, hy - 19), (hx + 14, hy - 14)]), "fern", tex=fur(.25, 1, 2))
    # beard of falling sand
    for k, (x, y) in enumerate(((hx - 12, hy + 24), (hx - 2, hy + 25), (hx + 8, hy + 24), (72, 126), (104, 134), (134, 136))):
        o = (p.i + k) % 4; c.line([(x, y + o * 2 + q * 2), (x, y + 6 + o * 3)], "a7sand", 4); c.px(x + 1, y + 11 + o * 3, "a7sand", 5)
    # rubble and drift
    c.part(blob([(48, 158, 1), (66, 152), (92, 155), (122, 151), (150, 154), (186, 151), (212, 158, 1)]), "a7sand", lo=2, amb=.05)
    for x, y, r in ((60, 154, 4), (118, 153, 3.4), (196, 153, 4)): c.part(blob([(x - r, y + 3), (x - r * .6, y - r * .8), (x + r * .6, y - r * .6), (x + r, y + 3)]), R, con=1.1)
    grit(c, ((20, 150), (30, 120), (200, 90), (40, 140)), p)
