from .act2 import crystal, icicles
from .base import *
from .base import _hash, _sh
from .saltmarsh import barnacle

G = "trench"


def lamp(c, x, y, r=2.4, ramp="a6glow"):
    """A soft living light."""
    c.part(ell(x, y, r + 1.4, r + 1.4), ramp, flat=2, line=None, shadow=0, fixed=True)
    c.part(ell(x, y, r, r), ramp, flat=4, line=None, shadow=0, fixed=True)
    c.part(ell(x, y, r * .5, r * .5), ramp, flat=5, line=None, shadow=0, fixed=True)


def motes(c, pts, p, ramp="a6glow"):
    for k, (x, y) in enumerate(pts):
        o = (p.i + k) % 4
        c.stamp(x + (o % 2), y - o, [".a.", "aba", ".a."] if o % 2 else ["b"], keys={"a": (ramp, 3), "b": (ramp, 5)})


def hollow(c, x, y, r, p, ramp="a6glow", line="full"):
    """A drowned eye: dark socket, one light left on."""
    c.part(ell(x, y, r, r * .95), "night", flat=0, line=line, shadow=0)
    if p.blink:
        c.line([(x - r + 1, y + 1), (x + r - 2, y + 1)], ramp, 2)
    else:
        c.part(ell(x - r * .15, y + .3, r * .55, r * .55), ramp, flat=4, line=None, shadow=0, fixed=True)
        c.px(x - r * .4, y - r * .2, ramp, 5)


@creature("gulper", 100, 76, group=G, fly=True, shade=0, lunge=11, lean=.03)
def gulper(c, p):
    """Ninety per cent mouth. The rest is regret."""
    R = "night"
    w = p.s
    m = p.mouth
    # whip tail with a rosy lure
    c.part(limb([(52, 26, 8), (66, 22, 5), (78, 30 + w, 3.4), (88, 42 + w * 2, 2.2), (98, 38 + w * 3, 1.2)]), R)
    lamp(c, 99, 35 + w * 3, 2.4, "pink")
    c.part(blob([(48, 18), (60, 12 + w * .5), (74, 18 + w * .5, 1), (62, 21), (50, 24)]), R, amb=-.1)
    op = 6 + m * 15
    with c.at(rot=p.wind * 5, cx=52, cy=24):
        # the pouch: a stretched bag with folds
        bag = c.part(blob([(58, 24), (54, 38 + op * .4), (42, 48 + op * .6), (24, 48 + op * .9), (6, 38 + op, 1), (14, 32), (40, 26)]), R, con=1.1, amb=.02)
        for a in ((52, 28), (47, 27), (41, 28)):
            c.line([a, (a[0] - 3, 38 + op * .4), (a[0] - 14, 45 + op * .7)], R, 1, smooth=True, over=True)
        # inside of the mouth
        c.part(blob([(52, 24), (30, 23), (6, 22), (8, 34 + op), (24, 40 + op * .7), (42, 36 + op * .3)]), "pink", hi=3, amb=-.15, line="sel", shadow=0)
        c.part(blob([(49, 24), (28, 23), (6, 23), (9, 28 + op * .7), (24, 35 + op * .55), (41, 33 + op * .25)]), "stone", lo=0, hi=1, line=None, shadow=0)
        c.part(blob([(44, 30), (30, 29 + op * .3), (16, 28 + op * .7, 1), (28, 35 + op * .55), (41, 33 + op * .25)]), "pink", hi=4, amb=.05, line=None, shadow=0)
        teeth(c, [(9, 32 + op), (24, 37 + op * .75), (40, 34 + op * .35)], 5, 3, up=True)
        # small smug head on top of it all
        with c.at(rot=m * 9, cx=54, cy=22):
            c.part(blob([(0, 22), (6, 15), (20, 11), (36, 11), (50, 14), (60, 22), (54, 28), (36, 26), (14, 27), (2, 27)]), R, con=1.1, amb=.06)
            teeth(c, [(4, 27), (20, 27), (44, 26)], 5, 4, big=(0, 2))
            eye(c, 10, 12, "C", 5, "calm" if not p.atk else "angry", p.blink)
            c.px(3, 20, R, 0)
            for x, y in ((22, 17), (31, 14), (38, 15), (45, 17), (52, 20)):
                c.px(x, y, "a6glow", 4)
    c.part(blob([(58, 26), (68, 34 + w), (72, 44 + w, 1), (62, 40), (54, 32)]), R, amb=.06, con=1.1)
    motes(c, ((4, 8), (92, 16), (74, 56)), p)


@creature("vent_crab", 84, 62, group=G, lunge=7, lean=.03)
def vent_crab(c, p):
    """Carries its own fireplace. Will not share."""
    R = "bone"
    w = p.s
    for k, (x, tx) in enumerate(((62, 76), (54, 64), (66, 82))):
        st = 1 if (p.i + k) % 2 and p.anim == "idle" else 0
        c.part(limb([(x - 4, 44, 3.4), (x + 6, 36 + k * 3 - st, 3), (tx, 60, 1.5)], smooth=False), R, amb=-.25 + k * .07)
    # chimney
    for k, (dx, dy, r) in enumerate(((0, 0, 4), (3, -7, 5), (8, -14, 4.4), (12, -21, 3))):
        o = (p.i + k) % 2
        c.part(ell(56 + dx + w, 1 + dy - o, r, r * .85), "ash", amb=.05, line="sel", shadow=0, con=.8)
    c.part(blob([(38, 38, 1), (42, 26), (46, 16), (49, 5, 1), (60, 4, 1), (62, 14), (68, 26), (74, 40, 1)]), "stone", tex=rock(7, .4, .22, 3), con=1.1)
    c.part(ell(54.5, 5, 6, 2.4), "ember", flat=4, line="full", shadow=0); c.part(ell(54.5, 5, 3.4, 1.2), "ember", flat=5, line=None, shadow=0)
    for q in ([(54, 9), (52, 16), (55, 22), (53, 29)], [(55, 22), (61, 27), (62, 33)], [(49, 24), (47, 31)]):
        c.line(q, "ember", 4); c.line([(x + 1, y) for x, y in q[:2]], "ember", 3)
    b = c.part(blob([(22, 42), (30, 34), (48, 32), (66, 35), (73, 44), (66, 53), (46, 56), (28, 53)]), R, tex=grain(.1, 4), con=1.05)
    c.mark(blob([(24, 48), (46, 49), (72, 47), (64, 60), (28, 60)]), "clay", d=0, within=b)
    for y, x0, x1 in ((40, 34, 66), (45, 36, 68)):
        c.line([(x0, y), (50, y - 2), (x1, y)], R, 2, smooth=True, over=True)
    # face: bristling moustache of bacteria, tired eyes lit from behind
    for x, y in ((24, 24), (34, 21)):
        c.part(limb([(x + 4, 42, 2.4), (x, y, 2.2)], smooth=False), R)
        if p.blink: c.part(ell(x - .5, y, 3.2, 3), R, lo=3); c.line([(x - 3, y), (x + 2, y)], R, 0)
        else: c.part(ell(x - .5, y, 3.2, 3), "ember", flat=4); c.stamp(x - 2, y - 1, ["kk", "kk"]); c.line([(x - 4, y - 4), (x + 3, y - 3)], R, 1)
    c.part(blob([(22, 45), (30, 43), (38, 45), (36, 51), (24, 51)]), "gold", tex=fur(.3, 0, 2, 3, 3), tuft=2, tdir=(0, 1), con=1.1)
    # legs and hairy claws
    c.part(limb([(44, 50, 3.4), (48, 46, 3), (43, 60, 1.6)], smooth=False), R, amb=.02)
    def claw(x, y, rot, a, s=1.0):
        with c.at(dx=x - 14, dy=y - 40, rot=rot, sx=s, cx=22, cy=42):
            c.part(blob([(24, 46), (14, 48), (5, 45), (0, 40, 1), (10, 41), (22, 40)]), R, amb=a - .08)
            with c.at(rot=p.mouth * 20, cx=20, cy=41):
                c.part(blob([(26, 42), (18, 44), (8, 41), (-1, 38, 1), (3, 32), (12, 29), (22, 32)]), R, amb=a, con=1.1)
            c.part(blob([(28, 34), (34, 38), (33, 47), (25, 51), (20, 47), (21, 38)]), "gold", amb=a, tex=fur(.34, -1, 2, 3, 4), tuft=4, tdir=(-1, 2), con=1.1)
    c.part(limb([(30, 48, 4), (24, 54, 3.4)], smooth=False), R, amb=-.15); claw(9, 52, 6, -.12, .8)
    q, u = p.hit, p.wind
    c.part(limb([(34, 44, 4.4), (22 - q * 7, 40 - u * 6, 4)], smooth=False), R)
    claw(-2 - q * 9, 33 - u * 9 + q * 3, u * 20 - q * 10, .06)


@creature("lamp_squid", 64, 84, group=G, fly=True, shade=0, lunge=9, lean=.05)
def lamp_squid(c, p):
    """Night watchman of a street that sank."""
    R = "red"
    w = p.s
    # trailing arms
    for k, x in enumerate((24, 29, 34, 39, 44)):
        L = 24 + (k * 7 % 9)
        c.part(limb([(x, 48, 3.4), (x + w * .8 + (k - 2) * 1.2, 48 + L * .5, 2.5), (x + (k - 2) * 3 - w + 3, 48 + L, .9)]), R, amb=-.1 + (k % 2) * .12)
    # mantle with ears
    c.part(blob([(34, -2, 1), (46, 6), (57, 6 + w, 1), (52, 18), (40, 22), (26, 22), (16, 18), (12, 6 - w, 1), (23, 6)]), R, amb=-.06, con=1.1)
    b = c.part(blob([(34, -3, 1), (42, 10), (47, 28), (46, 44), (34, 50), (22, 45), (20, 28), (26, 10)]), R, con=1.15, tex=grain(.12, 4))
    for x, y in ((38, 8), (42, 18), (36, 16), (43, 28), (30, 11), (44, 37)):
        lamp(c, x, y, 1.2)
    # watchman's cap band
    c.part(limb([(20.5, 24, 1.6), (33, 27, 1.8), (46.5, 23, 1.6)]), "gold", con=1.2)
    # face
    if p.blink:
        c.stamp(20, 34, ["kkkkkk...kkkkk"])
    else:
        c.part(ell(25, 34, 5.4, 5.4), "bone", flat=5); c.part(ell(38, 34, 4.8, 5), "bone", flat=5)
        c.part(ell(23.6, 35, 2.8, 3.2), "teal", flat=2, line=None, shadow=0); c.part(ell(36.6, 35, 2.6, 3), "teal", flat=2, line=None, shadow=0)
        c.stamp(22, 34, ["kk", "kk"]); c.stamp(35, 34, ["kk", "kk"])
        if p.atk or p.hurt: c.line([(19, 28), (30, 32)], R, 0, w=2); c.line([(33, 32), (43, 29)], R, 0, w=2)
        else: c.line([(19, 30), (29, 30)], R, 1, w=2); c.line([(33, 30), (43, 30)], R, 1, w=2)
    if p.mouth > .3: c.part(ell(30, 43, 2.6, 1.4 + p.mouth * 1.6), "stone", lo=0, hi=0, line=None, shadow=0)
    else: c.line([(28, 43), (33, 43)], R, 0)
    # one arm on the hip, one with the lantern
    c.part(limb([(44, 46, 3.6), (54, 50, 3), (50, 58 + w * .5, 2.4), (45, 56, 1.6)]), R, amb=-.05)
    q, u = p.hit, p.wind
    hx, hy = 6 - q * 9 + u * 6, 34 - u * 14 + q * 2
    c.part(limb([(26, 47, 3.8), (15, 52 - u * 8, 3.2), (7 - q * 6 + u * 2, 45 - u * 10, 2.6), (hx, hy, 2.2)]), R, amb=.08, con=1.1)
    with c.at(dx=hx - 6, dy=hy - 34, rot=w * 3 + q * 16, cx=6, cy=34):
        c.part(ell(6, 38, 3, 3) - ell(6, 38, 1.6, 1.6), "gold"); c.part(poly([(1, 43), (12, 43), (8, 39), (5, 39)]), "gold", con=1.2)
        c.part(rect(1.5, 43, 10, 12), "gold", flat=5, line="full"); c.part(blob([(4, 53), (4, 48), (7, 44, 1), (9.5, 49), (9, 53)]), "ember", flat=4, line=None, shadow=0); c.px(6, 50, "bone", 5); c.px(6, 51, "bone", 5)
        c.line([(6, 43), (6, 45)], "gold", 2); c.part(rect(0, 55, 13, 3), "gold", con=1.2)
    motes(c, ((56, 66), (12, 72), (60, 32)), p)


@creature("ghost_ray", 104, 70, group=G, fly=True, shade=0, lunge=11, lean=.02)
def ghost_ray(c, p):
    """It remembers being a bigger ray."""
    R = "steel"
    w = p.s
    f = ([-.8, .2, .9, .2][p.i % 4] if p.anim == "idle" else (-1.3 if p.wind else .8))
    c.part(limb([(66, 38, 4), (82, 44, 2.2), (94, 40 + w * 2, 1.4), (106, 46 + w * 3, .7)]), R, amb=-.05)
    c.part(blob([(80, 42), (86, 36 + w, 1), (90, 42 + w), (84, 45)]), R)
    # far wing
    c.part(blob([(32, 26), (42, 14 + f * 6), (56, 5 + f * 12), (76, 2 + f * 18, 1), (68, 13 + f * 11), (64, 24 + f * 3), (68, 34)]), R, amb=-.28, con=1.2)
    # near wing and disc
    b = c.part(blob([(14, 32), (24, 23), (44, 22), (64, 30), (74, 40), (56, 45), (34, 46), (18, 42)]), R, con=1.0)
    ng = c.part(blob([(30, 32), (46, 30), (66, 38), (72, 44), (62, 50 + f * 5), (50, 62 + f * -10, 1), (40, 55 + f * -4), (28, 44)]), R, con=1.15, amb=.08)
    for k, (a, b_) in enumerate((((38, 36), (46, 54 - f * 7)), ((48, 37), (52, 53 - f * 5)), ((57, 39), (59, 49 - f * 1)))):
        c.line([a, b_], R, 2, over=True)
    # translucent: bones and a slow heart showing through
    c.line([(26, 32), (40, 31), (56, 35), (70, 41)], "a6glow", 4, smooth=True, over=True)
    for k in range(5):
        x = 34 + k * 7
        c.line([(x, 32 + k * 1.3), (x + 2, 28 + k * 1.8)], "a6glow", 3, over=True); c.line([(x, 33 + k * 1.3), (x + 1, 38 + k * 1.3)], "a6glow", 3, over=True)
    lamp(c, 30, 37, 1.8, "pink" if p.i % 2 or p.anim != "idle" else "plum")
    # cephalic horns, mouth, mourning eyes
    c.part(limb([(18, 28, 3), (8, 22 - p.mouth * 2, 2.4), (3, 25 - p.mouth * 3, 1.2)]), R, amb=-.1)
    c.part(blob([(14, 38), (22, 36), (28, 41), (22, 45), (13, 43)]), "night", flat=0, line="sel", shadow=0) if p.mouth > .4 else c.line([(13, 40), (20, 42), (26, 40)], R, 0)
    c.part(limb([(17, 38, 3.4), (7, 40 + p.mouth * 3, 2.8), (1, 37 + p.mouth * 5, 1.2)]), R, amb=.08)
    hollow(c, 19, 31, 4, p)
    c.line([(14, 26), (22, 27)], R, 1)
    for x, y in ((38, 26), (47, 27), (56, 32), (44, 50 - f * 6), (54, 48 - f * 4)):
        c.px(x, y, "bone", 5); c.px(x + 1, y, "bone", 5)
    motes(c, ((78, 22), (90, 56), (20, 12), (8, 52)), p)


@creature("ammonite_knight", 80, 80, group=G, lunge=9, lean=.06)
def ammonite_knight(c, p):
    """Sworn to a king who has been dead for sixty-six million years. Punctual."""
    w = p.s
    # tentacle legs in greaves
    for x, a in ((52, -.2), (46, -.05), (36, .02), (28, .06)):
        c.part(limb([(x, 58, 4.4), (x + 1, 68, 3.4), (x - 5, 77, 2.2)]), "violet", amb=a)
    # great coiled shell as backplate
    c.part(ell(52, 40, 25, 24.5), "clay", con=1.1, amb=-.02)
    sp = lambda th: 24.5 * math.exp(-th * .155)             # one honest logarithmic spiral
    for k in range(34):
        th = k * .38
        r1, r0 = sp(th), sp(th + 6.283)
        t = th + 2.6
        q_ = [(52 + math.cos(t - .22 * g_) * (r0 + (r1 - r0) * g_), 40 + math.sin(t - .22 * g_) * (r0 + (r1 - r0) * g_) * .98) for g_ in (.12, .55, .92)]
        c.line(q_, "clay", 1 if r1 > 6 else 2, over=True)
    pts = [(52 + math.cos(k * .2 + 2.6) * sp(k * .2), 40 + math.sin(k * .2 + 2.6) * sp(k * .2) * .98) for k in range(6, 92)]
    c.line([(x + 1, y + 1) for x, y in pts], "clay", 5, over=True); c.line(pts, "clay", 0, over=True)
    # breastplate and visored helm in the shell's mouth
    c.part(blob([(22, 44), (34, 40), (46, 46), (46, 58), (36, 64), (24, 60)]), "steel", con=1.2)
    c.line([(33, 43), (32, 62)], "steel", 5); c.line([(24, 53), (44, 54)], "steel", 1)
    c.part(blob([(38, 4), (46, -4 + w * .5), (58, -5 + w), (68, 3 + w, 1), (60, 5 + w), (64, 11 + w, 1), (50, 10), (42, 13)]), "plum", con=1.2, tex=feathers(.2, 5, 4))
    c.part(blob([(14, 28), (18, 15), (30, 8), (42, 12), (46, 26), (42, 40), (28, 43), (18, 39)]), "steel", con=1.25)
    c.part(blob([(10, 30, 1), (16, 20), (30, 19), (36, 27), (32, 39), (18, 42, 1)]), "steel", con=1.2, amb=.06)
    c.part(poly([(12, 27), (33, 26), (33, 29.5), (11, 31)]), "stone", flat=0, line=None, shadow=0)
    if p.blink: c.line([(17, 29), (21, 29)], "a6glow", 2); c.line([(26, 28), (30, 28)], "a6glow", 2)
    else: c.stamp(16, 28, ["CCc"]); c.stamp(17, 27, ["C"]); c.stamp(26, 27, ["CCc"])
    for x, y in ((15, 34), (19, 34), (23, 34), (17, 37), (21, 37)):
        c.px(x, y, "steel", 0)
    c.line([(31, 9), (33, 19)], "gold", 4, w=2); c.part(ell(35, 26, 2, 2), "gold", con=1.3)
    # pauldron
    c.part(ell(40, 46, 7.4, 6), "steel", con=1.25, amb=.05); c.part(ell(40, 46, 2, 2), "gold", con=1.2)
    q, u = p.hit, p.wind
    # shield: a scallop, held in the far tentacle
    sx_ = 12 + u * 2 - q * -8
    c.part(limb([(30, 52, 3.4), (sx_ + 6, 58, 3)], smooth=False), "violet", amb=-.2)
    # sword arm
    hx, hy = 8 - q * 8 + u * 20, 51 - u * 23 + q * -2
    c.part(limb([(40, 50, 4.4), (30 + u * 4, 56 - u * 10, 3.8), (hx, hy, 3)]), "violet", amb=.08, con=1.1)
    for k in range(3):
        c.px(34 - k * 5, 55 - u * 6, "pink", 4)
    with c.at(dx=hx - 14, dy=hy - 50, rot=-16 + u * 50 - q * 46 + w, cx=14, cy=50):
        c.part(blob([(12, 47), (11, 30), (10, 14), (13, 4, 1), (16, 14), (17, 30), (16, 47)]), "steel", con=1.3); c.line([(13, 10), (13, 45)], "steel", 5)
        for y in (18, 26, 34): c.px(10, y, "steel", 1); c.px(17, y + 3, "steel", 1)
        c.part(limb([(6, 48, 1.8), (22, 48, 1.8)], smooth=False), "gold", con=1.2); c.part(limb([(14, 49, 1.8), (14, 56, 1.8)], smooth=False), "fur"); c.part(ell(14, 58, 2.4, 2.4), "gold", con=1.2)


@creature("sea_lily_choir", 92, 88, group=G, lunge=5, lean=.05, breathe=.03)
def sea_lily_choir(c, p):
    """Alto, soprano and the one who only knows the chorus."""
    w = p.s
    c.part(blob([(8, 87), (16, 80), (40, 77), (70, 79), (86, 87)]), "stone", tex=rock(8, .4, .2, 2))
    L = ((70, 38, .92, "violet", 1, -4), (24, 42, .95, "gold", 2, 5), (47, 32, 1.12, "pink", 0, 0))
    for x, y, s, R, k, bx in L:
        o = math.sin((p.i if p.anim == "idle" else 0) * math.pi / 2 + k * 2.1)
        sing = max(0, o) if p.anim == "idle" else p.mouth
        sw = w * (1.4 if k % 2 else -1.4) - p.hit * 7 + p.wind * 4
        hx = x + sw
        # jointed stalk with little hooks
        P_ = [(x + bx * .6, 84), (x + bx, 70), (x + sw * .4 - bx * .2, y + 26), (hx, y + 9)]
        c.part(limb([(a, b, 2.6) for a, b in P_]), R, amb=-.1)
        for t in range(7):
            f = t / 7
            i = min(2, int(f * 3)); g = f * 3 - i
            a, b = P_[i][0] + (P_[i + 1][0] - P_[i][0]) * g, P_[i][1] + (P_[i + 1][1] - P_[i][1]) * g
            c.line([(a - 2, b), (a + 2, b)], R, 1, over=True)
            if t in (2, 4): c.line([(a - 3, b), (a - 7, b - 3)], R, 3); c.line([(a + 3, b + 2), (a + 7, b - 1)], R, 2)
        with c.at(dx=hx, dy=y, sx=s):
            # feather arms, back then front
            for j in range(9):
                a = -90 + (j - 4) * (21 + p.hit * 5 - p.wind * 6) + o * (2 if j % 2 else -2)
                t = math.radians(a)
                Ln = 25 - abs(j - 4) * .8
                q = [(math.cos(t) * 6, 2 + math.sin(t) * 6), (math.cos(t) * Ln * .65, 2 + math.sin(t) * Ln * .75), (math.cos(t) * Ln + (j - 4) * .8, 2 + math.sin(t) * Ln * .92 + abs(j - 4) * 1.2)]
                for f in (.35, .5, .65, .8, .95):
                    a0 = (q[0][0] + (q[2][0] - q[0][0]) * f, q[0][1] + (q[2][1] - q[0][1]) * f)
                    for sd in (-1, 1): c.line([a0, (a0[0] + math.cos(t + sd * .9) * 3.4, a0[1] + math.sin(t + sd * .9) * 3.4)], R, 4 if sd < 0 else 2, fixed=False)
                c.part(limb([(*q[0], 1.7), (*q[1], 1.4), (*q[2], .8)]), R, amb=.08 - .03 * j, line="sel", shadow=0)
            # cup with a face
            c.part(blob([(-10, -2), (0, -6), (10, -2), (8, 8), (0, 13), (-8, 8)]), R, con=1.15, amb=.08)
            if p.blink or sing > .5: c.stamp(-8, 0, ["k..k", ".kk."]); c.stamp(1, 0, ["k..k", ".kk."])
            else: c.stamp(-7, -1, ["kk", "kk"]); c.stamp(2, -1, ["kk", "kk"])
            c.part(ell(-1.5, 6.5, 2.4 + sing, .9 + sing * 2.4), "stone", lo=0, hi=0, line=None, shadow=0)
            if sing > .4: c.px(-2, 7 + sing * 1.4, "pink", 4); c.px(-1, 7 + sing * 1.4, "pink", 4)
    for k, (x, y) in enumerate(((4, 24), (84, 6), (10, 4), (60, -8))):
        o = (p.i + k) % 4
        c.stamp(x + o % 2, y - o, ["..cc", "..c.", "..c.", "Cc..", "Cc.."] if k % 2 else [".cccc", ".c..c", "Cc.Cc"])


@creature("drowned_page", 56, 64, group=G, lunge=7, lean=.07)
def drowned_page(c, p):
    """Still bringing the king his supper."""
    R = "teal"
    w = p.s
    c.part(blob([(34, 56), (44, 57), (54, 52 - w, 1), (52, 58), (56, 63, 1), (36, 63)]), "steel", amb=-.2)
    # tabard over a round little body
    b = c.part(blob([(20, 34), (32, 30), (42, 38), (46, 52), (42, 62.5), (18, 62.5), (14, 52), (15, 42)]), "steel", amb=-.05)
    tb = c.part(blob([(18, 34, 1), (38, 33, 1), (43, 46), (45, 57, 1), (38, 54), (32, 60, 1), (25, 55), (18, 60, 1), (15, 48)]), "plum", con=1.05, amb=-.05)
    c.line([(17, 50), (30, 51), (43, 49)], "gold", 3, smooth=True); c.stamp(23, 41, ["y.y.y", "yyyyy", ".yyy."])
    # ruff
    c.part(limb([(17, 32, 3), (28, 35, 3.6), (40, 32, 3)]), "bone", con=1.2)
    for x in (18, 22, 26, 30, 34, 38): c.line([(x, 31), (x, 37)], "bone", 2, over=True)
    # head: a pup, gone pale green, eyes like left-on lamps
    with c.at(dy=p.b * .4, rot=-p.hit * 5 + p.wind * 4, cx=28, cy=30):
        c.part(blob([(12, 20), (18, 9), (29, 6), (40, 12), (43, 23), (36, 32), (20, 32), (12, 27)]), "steel", amb=.06)
        c.speckle(c.ramp == RID["steel"], "teal", .64, 5, 7)
        c.part(ell(18, 25.5, 5, 4.2), "bone", amb=-.02); c.part(ell(12.5, 25, 4, 3.8), "bone", amb=.05)
        c.stamp(11, 20, ["kkk", ".k."])
        c.line([(18, 26), (26, 25), (29, 23)], "bone", 5); c.line([(18, 28), (26, 30)], "bone", 5)
        hollow(c, 25, 18, 5, p); hollow(c, 14, 17, 3.6, p)
        c.line([(20, 11), (28, 13)], "steel", 1)
        if p.mouth > .3: c.part(ell(15, 30, 2.4, 1 + p.mouth * 2), "stone", lo=0, hi=0, line=None, shadow=0)
        # flat velvet cap
        c.part(blob([(16, 9), (22, 1), (36, 0), (47, 6), (44, 13), (30, 10), (18, 12)]), "plum", con=1.2); c.part(limb([(16, 11, 1.4), (30, 9.5, 1.5), (43, 13, 1.4)]), "gold")
        c.part(blob([(38, 4), (44, -5 + w), (52, -7 + w, 1), (49, 0 + w), (42, 7)]), "bone", con=1.1, tex=feathers(.2, 4, 3))
    # flipper with a silver tray and a covered dish
    q, u = p.hit, p.wind
    tx, ty = 8 - q * 10 + u * 3, 42 - u * 5 - q * 3
    c.part(limb([(34, 42, 4.4), (24, 48 - u * 3, 3.8), (tx + 2, ty + 2, 2.8)]), "steel", amb=.06)
    with c.at(dx=tx - 8, dy=ty - 42, rot=q * -14 + u * 8, cx=8, cy=42):
        c.part(limb([(-5, 41, 1.4), (20, 41, 1.4)], smooth=False), "gold", con=1.3)
        c.part(blob([(-2, 40, 1), (0, 32), (8, 28), (15, 32), (17, 40, 1)]), "gold", con=1.3, amb=.05); c.part(ell(8, 27, 1.6, 1.6), "gold", amb=.2)
        c.line([(3, 32), (2, 37)], "gold", 5)
        c.part(limb([(16, 39, 1.2), (21, 42 + w * .5, 1), (20, 46 + w, .6)]), "pink")       # supper is trying to leave
    motes(c, ((2, 12), (50, 28), (6, 56)), p)


@creature("isopod_roller", 80, 56, group=G, lunge=14, lean=.02)
def isopod_roller(c, p):
    """A tank the size of a sofa, with a sofa's opinions."""
    R = "bone"
    w = p.s
    if p.hit > .5 or p.hurt:       # rolled up
        with c.at(rot=0):
            cx, cy = 40, 30
            c.part(ell(cx, cy, 25, 25), R, con=1.15)
            for k in range(9):
                a = math.radians(-200 + k * 40 + (20 if p.hurt else 0))
                c.line([(cx + math.cos(a) * 7, cy + math.sin(a) * 7), (cx + math.cos(a + .3) * 17, cy + math.sin(a + .3) * 17), (cx + math.cos(a + .45) * 25, cy + math.sin(a + .45) * 25)], R, 1, smooth=True, over=True, w=2)
                c.line([(cx + math.cos(a + .1) * 9, cy + math.sin(a + .1) * 9), (cx + math.cos(a + .42) * 18, cy + math.sin(a + .42) * 18)], R, 5, smooth=True, over=True)
            c.part(ell(cx, cy, 8, 8), "violet", con=1.1); c.part(ell(cx, cy, 5, 5), "stone", lo=0, hi=1, line=None, shadow=0)
            c.stamp(cx - 3, cy - 1, ["CC.CC", ".C.C."] if p.hit else ["k...k", ".kkk."])
            if p.hit:
                for y, x0, x1 in ((16, 70, 90), (28, 74, 98), (42, 70, 88)): c.line([(x0, y), (x1, y)], "a6glow", 3)
        return
    for k in range(7):
        x = 22 + k * 7.6
        st = 1.4 if (p.i + k) % 2 and p.anim == "idle" else 0
        c.part(limb([(x, 42, 2.2), (x - 4, 47, 2), (x - 2 - st, 54, 1.1)], smooth=False), "violet", amb=-.05)
    # tail fan
    c.part(blob([(66, 34), (76, 38), (80, 48, 1), (72, 47), (70, 52, 1), (62, 46)]), R, amb=-.12)
    # overlapping plates from the tail forward
    u = p.wind * 5
    for k in range(7, -1, -1):
        x = 20 + k * 6.4
        top = 14 + (abs(k - 3) ** 1.7) * 1.05 - u * (1 - abs(k - 3) / 5)
        c.part(blob([(x - 4, 44, 1), (x - 5, top + 9), (x + 1, top), (x + 9, top + 2), (x + 13, top + 14), (x + 12, 46, 1), (x + 4, 47)]), R, con=1.1, amb=.03)
        c.line([(x + 1, top + 2), (x - 3, top + 10), (x - 3, 42)], R, 5, smooth=True, over=True)
        c.mark(ell(x + 4, 42, 4, 3), "violet", d=0)
    # head
    c.part(blob([(4, 34), (9, 26), (20, 24), (26, 31), (25, 42), (14, 46), (5, 42)]), R, con=1.1, amb=.08)
    c.line([(6, 38), (-4, 34 + w), (-12, 38 + w)], "violet", 4, smooth=True, w=2); c.line([(8, 40), (-2, 43 - w), (-9, 48 - w)], "violet", 3, smooth=True, w=2)
    if p.blink: c.line([(9, 33), (18, 32)], R, 0)
    else:
        c.part(blob([(8, 31, 1), (19, 28, 1), (20, 34), (12, 36)]), "violet", flat=1); c.part(blob([(10, 31.5, 1), (18, 30, 1), (18, 33), (12, 34)]), "a6glow", flat=4, line=None, shadow=0, fixed=True)
    c.stamp(6, 41, ["k.k.k.k", ".k.k.k."])


@creature("bone_worm", 72, 88, group=G, lunge=9, lean=.09)
def bone_worm(c, p):
    """Moved into a whale. Redecorated."""
    R = "pink"
    w = p.s
    q, u = p.hit, p.wind
    # far part of the whale vertebra and little worms
    for x, h_, k in ((58, 18, 1), (66, 12, 2), (12, 13, 3)):
        c.part(limb([(x, 76, 2), (x + w * (.6 if k % 2 else -.6), 76 - h_, 1.8)], smooth=False), R, amb=-.15)
        for a in (-40, 0, 40): c.line([(x, 75 - h_), (x + a * .1 + w * .5, 68 - h_)], "red", 4 if a < 0 else 3, w=2)
    # the big worm: out of the bone, up, over
    N = [(42, 76, 10), (46 + u * 3, 60, 9), (42 + u * 9 - q * 4, 44, 8.4), (34 + u * 14 - q * 12, 31 + q * 6, 8.6), (24 + u * 16 - q * 16, 27 + q * 10, 8.6)]
    m = c.part(limb(N), R, con=1.1)
    S = N[:-1]
    for k in range(9):
        f = k / 9 * 4; i = int(f); g = f - i
        a, b = N[i], N[min(4, i + 1)]
        x, y = a[0] + (b[0] - a[0]) * g, a[1] + (b[1] - a[1]) * g
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L * 10, dx / L * 10
        c.line([(x - nx, y - ny), (x + dx / L * 2, y + dy / L * 2), (x + nx, y + ny)], R, 1, smooth=True, over=True)
    hx, hy = N[-1][0], N[-1][1]
    # plume
    for k, (a, L) in enumerate(((-150, 18), (-125, 23), (-100, 26), (-75, 26), (-50, 24), (-25, 20))):
        t = math.radians(a + w * 3)
        bx, by = hx + 8, hy - 6
        tx, ty = bx + math.cos(t) * L, by + math.sin(t) * L
        c.part(blob([(bx - 2, by + 2), (bx + math.cos(t - .35) * L * .6, by + math.sin(t - .35) * L * .6), (tx, ty, 1), (bx + math.cos(t + .35) * L * .6, by + math.sin(t + .35) * L * .6), (bx + 3, by + 1)]), "red", con=1.15, amb=.05 if k < 3 else -.05)
        c.line([(bx, by), (bx + math.cos(t) * L * .8, by + math.sin(t) * L * .8)], "red", 5)
    # lamprey face
    c.part(ell(hx - 1, hy, 11, 11), R, con=1.15, amb=.08)
    mr = 6 + p.mouth * 3
    c.part(ell(hx - 4, hy + 2, mr, mr), "red", flat=1); c.part(ell(hx - 4, hy + 2, mr - 2.4, mr - 2.4), "stone", flat=0, line=None, shadow=0)
    for k in range(9):
        t = math.radians(k * 40 + 10)
        c.px(hx - 4.5 + math.cos(t) * (mr - 1), hy + 1.5 + math.sin(t) * (mr - 1), "bone", 5); c.px(hx - 4.5 + math.cos(t) * (mr - 2), hy + 1.5 + math.sin(t) * (mr - 2), "bone", 4)
    for x, y in ((hx - 6, hy - 9), (hx + 4, hy - 8)):
        if p.blink: c.line([(x - 1, y + 1), (x + 2, y + 1)], R, 0)
        else: c.stamp(x - 1, y - 1, ["kkk", "wkk", "kk."])
    # whale skull, near side
    c.part(blob([(0, 87), (4, 76), (18, 72), (34, 74), (44, 70), (58, 72), (69, 79), (71, 87)]), "bone", con=1.1, tex=grain(.12, 5))
    c.part(ell(43, 76, 11, 4.4), "stone", lo=0, hi=1, line="sel"); c.part(limb([(43, 77, 9.4), (44, 72, 9)], smooth=False) & rect(20, 60, 50, 17), R, amb=-.1, line=None)
    c.part(ell(22, 80, 5, 3.6), "stone", lo=0, hi=1, line=None, shadow=0)
    c.line([(4, 82), (14, 85), (30, 86)], "bone", 1); c.line([(50, 78), (56, 84)], "bone", 1); c.line([(60, 78), (62, 82)], "bone", 2)
    for x, y in ((54, 80), (62, 84), (34, 82)): c.part(ell(x, y, 1.6, 1.4), "stone", lo=0, hi=1, line=None, shadow=0)


@creature("glass_shrimp", 84, 60, group=G, lunge=9, lean=.04)
def glass_shrimp(c, p):
    """You can see right through it. It knows."""
    R = "blue"
    w = p.s
    A = dict(lo=3, con=1.1, amb=.12)
    for k in range(5):
        x = 34 + k * 6
        st = 1.2 if (p.i + k) % 2 and p.anim == "idle" else 0
        c.line([(x + 1, 32), (x - 2, 46), (x - 5 - st, 57)], R, 3, w=2)
    # tail fan, abdomen segments
    c.part(blob([(66, 40), (74, 46), (84, 44 + w, 1), (80, 51), (84, 58 + w, 1), (72, 55), (64, 48)]), R, **A)
    c.line([(68, 46), (80, 48)], R, 2)
    c.part(limb([(34, 30, 10), (48, 26, 9.4), (60, 30, 8), (68, 42, 6)]), R, **A)
    for x, y, a in ((44, 26, 0), (52, 27, 14), (59, 31, 34), (65, 38, 56)):
        t = math.radians(a); c.line([(x + math.sin(t) * 9, y - math.cos(t) * 9), (x + 2, y), (x - math.sin(t) * 9, y + math.cos(t) * 9)], R, 2, smooth=True, over=True)
    # insides on show: gut, heart, somebody's ring
    c.line([(26, 32), (38, 29), (50, 28), (60, 33), (67, 42)], "ember", 3, smooth=True, over=True, w=2)
    c.part(blob([(34, 34), (31, 30), (34, 28), (37, 30), (40, 28), (42, 31), (38, 36)]), "red", flat=3 if p.i % 2 else 4, line=None, shadow=0)
    c.part(ell(51, 32, 3, 3) - ell(51, 32, 1.5, 1.5), "gold", flat=4, line=None, shadow=0)
    # carapace, rostrum
    c.part(blob([(-2, 17, 1), (14, 20), (30, 19), (40, 25), (30, 23), (12, 24)]), R, **A)
    for x in (4, 9, 14, 19): c.line([(x, 18), (x + 1, 15)], R, 3)
    c.line([(24, 21), (40, 21), (52, 20)], "bone", 5); c.line([(28, 24), (34, 23)], "bone", 5)
    for q in ([(18, 26), (4, 20 + w), (-8, 6 + w)], [(18, 27), (2, 27 - w), (-12, 18 - w)], [(20, 24), (22, 8 + w), (38, -4 + w)]): c.line(q, "pink", 4, smooth=True)
    # eye on a stalk
    c.part(limb([(22, 26, 2.4), (18, 21, 2)], smooth=False), R, **A)
    c.part(ell(17, 20, 3.8, 3.8), "stone", flat=0)
    if p.blink: c.line([(14, 20), (19, 20)], R, 4)
    else: c.stamp(15, 18, ["ww", "w."]); c.px(18, 22, "violet", 4)
    # pistol claw: one tiny, one ridiculous
    c.part(limb([(30, 38, 2.4), (22, 44, 2), (14, 42, 2.4)], smooth=False), R, **A)
    q, u = p.hit, p.wind
    with c.at(dx=-q * 8 + u * 4, dy=-u * 5, rot=u * 14, cx=30, cy=38):
        c.part(limb([(34, 38, 3), (26, 44, 3)], smooth=False), R, **A)
        c.part(blob([(28, 38), (30, 48), (20, 55), (8, 54), (-4, 50, 1), (4, 46), (12, 40), (20, 36)]), R, **A)
        with c.at(rot=p.mouth * 34, cx=14, cy=42):
            c.part(blob([(18, 44), (8, 45), (-4, 46, 1), (0, 39), (10, 36), (18, 38)]), "steel", con=1.2, amb=.1)
        c.line([(16, 41), (24, 41)], "bone", 5); c.part(ell(22, 47, 2.4, 2.4), "ember", flat=4, line=None, shadow=0)
    if q > .5:
        for r in (4, 8): c.part(ell(-20, 45, r + 1, r + 1) - ell(-20, 45, r - .4, r - .4), "a6glow", flat=5 if r < 5 else 3, line=None, shadow=0, fixed=True)
        c.stamp(-22, 43, ["w.w", ".w.", "w.w"])


# ---------------------------------------------------------------- elites
@creature("dunkleosteus", 132, 88, group=G, fly=True, shade=0, lunge=13, lean=.02)
def dunkleosteus(c, p):
    """A tin opener that swims."""
    R = "steel"
    w = p.s
    m = p.mouth
    # soft back half
    c.part(blob([(104, 40), (114, 28 + w), (128, 14 + w * 2, 1), (122, 34 + w * 2), (131, 58 + w * 2, 1), (114, 52)]), "blue", amb=-.05, con=1.1)
    b = c.part(blob([(58, 18), (78, 18), (98, 30), (116, 40), (98, 54), (76, 66), (54, 66)]), "blue", tex=scales(.13, 5, 4), con=1.05)
    c.mark(blob([(54, 58), (80, 56), (108, 46), (96, 62), (70, 74)]), "bone", within=b)
    c.part(blob([(78, 21), (86, 8 + w), (98, 4 + w, 1), (96, 18), (102, 32)]), "blue", con=1.1)
    for a, b_ in (((84, 22), (92, 8)), ((90, 25), (95, 13))): c.line([a, (b_[0], b_[1] + w)], "blue", 1, over=True)
    c.part(blob([(82, 58), (92, 62), (98, 74 + w, 1), (88, 72), (76, 62)]), "blue", amb=-.05)
    # shoulder girdle: overlapping bronze-edged plates
    P_ = dict(con=1.15, tex=pebbles(.12, 5))
    c.part(blob([(58, 10), (72, 13), (80, 26), (82, 44), (74, 62), (60, 70), (52, 40)]), R, **P_)
    c.line([(72, 13), (80, 26), (82, 44), (74, 62), (60, 70)], "gold", 3, smooth=True, w=2)
    # lower jaw
    with c.at(rot=-m * 20 - 2, cx=56, cy=46):
        c.part(blob([(60, 44), (46, 54), (26, 57), (10, 54), (8, 60), (18, 70), (40, 74), (60, 68)]), R, amb=-.12, **P_)
        c.part(blob([(26, 58, 1), (22, 46), (13, 38, 1), (8, 50), (8, 60), (16, 62)]), "bone", con=1.2)       # shear blade
        c.line([(14, 41), (20, 50), (22, 58)], "bone", 2, smooth=True)
        c.part(blob([(52, 50), (38, 54), (28, 57), (28, 53), (40, 48)]), "bone", amb=-.12, con=1.1)
        c.line([(12, 66), (30, 70), (54, 66)], "gold", 3, smooth=True)
    c.part(blob([(54, 40), (30, 44), (26, 50), (46, 54)]), "red", lo=0, hi=1, line=None, shadow=0)
    # head shield
    with c.at(rot=m * 8, cx=60, cy=34):
        c.part(blob([(4, 34), (6, 20), (18, 8), (38, 2), (58, 6), (66, 20), (66, 40), (54, 48), (30, 46), (10, 45)]), R, amb=.06, **P_)
        c.part(blob([(2, 36), (12, 40), (24, 42), (26, 50), (20, 46), (16, 58, 1), (9, 50), (3, 44)]), "bone", con=1.2)           # upper blade
        c.line([(6, 40), (10, 50), (15, 56)], "bone", 5, smooth=True)
        for q in ([(38, 3), (36, 14), (44, 24), (42, 46)], [(8, 26), (20, 24), (36, 14)], [(44, 24), (66, 26)]):          # sutures
            c.line(q, R, 0, over=True); c.line([(x + 1, y + 1) for x, y in q], R, 5, over=True)
        c.line([(18, 8), (38, 2), (58, 6), (66, 20)], "gold", 3, smooth=True, w=2)
        for x, y in ((52, 12), (58, 34), (50, 38), (30, 8)): c.part(ell(x, y, 1.7, 1.7), "gold", con=1.2)
        # bone-ringed eye
        c.part(ell(24, 25, 9, 8.6), "gold", con=1.2)
        for k in range(8):
            t = k * .785; c.line([(24 + math.cos(t) * 5, 25 + math.sin(t) * 5), (24 + math.cos(t) * 8.4, 25 + math.sin(t) * 8)], "gold", 1)
        c.part(ell(24, 25, 5.4, 5.2), "stone", flat=0, line=None, shadow=0)
        if p.blink: c.line([(20, 25), (27, 25)], "gold", 3)
        else: c.part(ell(23, 25.5, 3.6, 3.4), "ember", flat=4, line=None, shadow=0); c.stamp(21, 24, ["kk", "kk"]); c.px(24, 23, "bone", 5)
        c.part(blob([(13, 18, 1), (26, 14), (36, 21, 1), (26, 21), (16, 23)]), R, amb=.12)
        c.line([(48, 26), (54, 34)], "stone", 1); c.line([(52, 25), (58, 32)], "stone", 1)
    # near fin
    c.part(blob([(62, 54), (74, 58), (82, 74 + w * 2, 1), (70, 72 + w), (58, 62)]), "blue", amb=.08, con=1.1)
    motes(c, ((2, 14), (120, 74), (100, 6)), p)


@creature("choir_mistress", 108, 120, group=G, lunge=6, lean=.05, breathe=.02)
def choir_mistress(c, p):
    """Conducts. Corrects. Has never once been flat."""
    R = "plum"
    w = p.s
    q, u = p.hit, p.wind
    # gown of stacked stalk segments over a root train
    c.part(blob([(22, 119), (28, 110), (44, 104), (66, 104), (84, 108), (98, 114), (104, 119)]), "violet", amb=-.1, tex=bark(.2, 5))
    for k in range(9):
        y, r = 112 - k * 6.4, 20 - k * 1.55
        x = 58 + math.sin(k * .5 + 1) * 3 + w * k * .08
        c.part(blob([(x - r, y + 3), (x - r * .9, y - 3), (x, y - 5), (x + r * .9, y - 3), (x + r, y + 3), (x, y + 7)]), "gold" if k % 3 == 2 else R, con=1.1, amb=-.04 + k * .012)
        if k % 3 == 1:
            for sd in (-1, 1):
                c.part(limb([(x + sd * r * .8, y, 1.6), (x + sd * (r + 7), y - 1 + w * .5, 1.2), (x + sd * (r + 10), y - 6 + w, .7)]), "violet", amb=-.05 * sd)
    # the crown: a double fan of feathered arms, opening on the high notes
    cx, cy = 58, 34
    op = 1 + q * .16 - u * .22 + p.b * .03
    for layer, (n, L, spread, ramp, am) in enumerate(((13, 46, 118, "violet", -.1), (11, 36, 104, "pink", .04))):
        for j in range(n):
            a = -90 + (j - (n - 1) / 2) * (2 * spread / (n - 1)) * op + w * (1.2 if j % 2 else -1.2)
            t = math.radians(a)
            Lj = L - abs(j - (n - 1) / 2) * 1.6
            curl = (j - (n - 1) / 2) * 1.3
            q0 = (cx + math.cos(t) * 9, cy + math.sin(t) * 9)
            q1 = (cx + math.cos(t) * Lj * .62, cy + math.sin(t) * Lj * .62)
            q2 = (cx + math.cos(t) * Lj + curl * .8, cy + math.sin(t) * Lj + abs(curl) * .8)
            for f in range(9):
                g_ = .3 + f * .08
                a0 = (q0[0] + (q2[0] - q0[0]) * g_, q0[1] + (q2[1] - q0[1]) * g_)
                for sd in (-1, 1): c.line([a0, (a0[0] + math.cos(t + sd * .85) * 4.4, a0[1] + math.sin(t + sd * .85) * 4.4)], ramp, (4 if sd * math.cos(t) < 0 else 2) - (layer == 0), fixed=False)
            c.part(limb([(*q0, 2.2), (*q1, 1.8), (*q2, 1.1)]), ramp, amb=am, line="sel", shadow=0)
            c.part(ell(q2[0], q2[1], 1.5, 1.5), "a6glow" if layer == 0 else "gold", flat=4, line=None, shadow=0)
    # shoulders, high collar
    c.part(blob([(42, 56), (50, 50), (64, 50), (74, 57), (68, 66), (48, 66)]), R, con=1.1)
    c.part(blob([(40, 52, 1), (48, 48), (58, 54), (70, 47), (78, 51, 1), (72, 59), (58, 62), (46, 60)]), "gold", con=1.2)
    # porcelain face
    f = c.part(blob([(42, 32), (46, 21), (57, 17), (69, 22), (73, 34), (67, 46), (57, 51), (47, 45)]), "bone", con=1.1, amb=.08)
    c.part(blob([(41, 30, 1), (45, 19), (57, 14), (70, 19), (75, 31, 1), (66, 24), (57, 27, 1), (49, 24)]), R, con=1.15)
    c.part(ell(57, 20, 3, 3), "a6glow", flat=4, line="full")
    m = p.mouth
    if p.blink or m > .6:
        c.stamp(46, 32, ["k....k", ".kkkk.", "k.k..k"]); c.stamp(58, 32, ["k....k", ".kkkk.", "k..k.k"])
    else:
        c.stamp(45, 30, ["kkkkkkk", ".wVkVw.", "..VkV..", "k.....k"]); c.stamp(57, 30, ["kkkkkkk", ".wVkVw.", "..VkV..", "k.....k"])
    c.line([(45, 27), (50, 26)], R, 1); c.line([(58, 26), (63, 27)], R, 1)
    c.px(48, 37, "pink", 4); c.px(49, 37, "pink", 4); c.px(63, 37, "pink", 4); c.px(64, 37, "pink", 4)
    c.part(ell(54, 42 + m, 3 + m * .8, 1.6 + m * 4), "stone", lo=0, hi=0, line=None, shadow=0)
    c.line([(51, 41 - m * 3), (54, 40 - m * 3), (57, 41 - m * 3)], "red", 3); c.line([(52, 44 + m * 5), (56, 44 + m * 5)], "red", 3)
    # arms: long-gloved. one holds the score, one the baton
    c.part(limb([(70, 58, 3.6), (84, 66, 3), (82, 78 + w * .5, 2.4)]), "violet", amb=-.1)
    c.part(poly([(72, 74), (90, 71), (93, 86), (75, 89)]), "bone", con=.8, amb=.05); c.line([(82, 73), (84, 87)], "bone", 2)
    for y in (77, 80, 83): c.line([(75, y + 1), (81, y)], "bone", 1); c.line([(85, y - 1), (90, y - 2)], "bone", 1)
    hx, hy = 18 - q * 13 + u * 5, 50 - u * 20 + q * 12
    c.part(limb([(46, 58, 3.8), (32 - q * 4, 64 - u * 12, 3.2), (hx, hy, 2.6)]), "violet", amb=.08, con=1.1)
    bt = math.radians(-128 + u * 40 - q * 46 + w * 5)
    c.part(limb([(hx, hy, 1.6), (hx + math.cos(bt) * 22, hy + math.sin(bt) * 22, .8)], smooth=False), "bone", con=1.2); c.part(ell(hx, hy, 2.4, 2.4), "gold")
    lamp(c, hx + math.cos(bt) * 23, hy + math.sin(bt) * 23, 1.8)
    if q > .5:
        for k, (x, y) in enumerate(((-10, 24), (-16, 44), (-2, 78))): c.stamp(x, y, [".cccc", ".c..c", "Cc.Cc"] if k % 2 else ["..cc", "..c.", "..c.", "Cc..", "Cc.."])
    motes(c, ((6, 86), (100, 92), (14, 10)), p)


@creature("the_hoarfrost_bell", 104, 112, group=G, fly=True, shade=0, lunge=8, lean=.05)
def the_hoarfrost_bell(c, p):
    """They stopped pulling the rope. It kept ringing."""
    w = p.s
    q = p.hit
    # the tenant's arm, out through the seam
    ax, ay = 20 - q * 22 + p.wind * 2, 66 - p.wind * 10
    c.part(limb([(52, 74, 4.4), (ax + 10, ay + 7, 3.8), (ax - 4, ay, 3)]), "a6glow", lo=2, hi=4, con=1.1)
    for k in range(3): c.part(limb([(ax - 4, ay - 2 + k * 3, 1.6), (ax - 12, ay - 5 + k * 5, .9)], smooth=False), "a6glow", lo=2, hi=4)
    # chain into the dark
    for k in range(6):
        y = -20 + k * 5.6
        c.part(ell(54 + w * (5 - k) * .4, y, 2.6 if k % 2 else 1.4, 4.2) - (ell(54 + w * (5 - k) * .4, y, .9, 2.2) if k % 2 else ell(-9, -9, 1, 1)), "steel", con=1.2)
    with c.at(rot=w * 2.2 + p.wind * 9 - q * 12, cx=54, cy=8):
        # severed air hose, still breathing
        c.part(limb([(70, 20, 3), (90, 22, 3), (98, 40 + w, 2.8), (92, 58 + w * 2, 2.6), (99, 72 + w * 3, 2.4)]), "fur", con=1.1)
        for k, (x, y) in enumerate(((79, 19), (92, 26), (97, 40), (93, 55), (96, 66))): c.line([(x - 2, y - 1), (x + 3, y + 1)], "fur", 1)
        # clapper: somebody's boots
        for x, a in ((46, -.1), (58, .02)):
            c.part(limb([(x, 88, 4), (x + 1 + w, 100, 3.6)], smooth=False), "ash", amb=a + .1); c.part(blob([(x + 5 + w, 98), (x + 5 + w, 106), (x - 8 + w, 106), (x - 8 + w, 102), (x - 2 + w, 98)]), "stone", amb=a, con=1.2); c.line([(x - 8 + w, 106), (x + 5 + w, 106)], "gold", 2)
        # the bell
        c.part(blob([(46, 8), (48, 2), (60, 2), (62, 8)]), "gold", con=1.2)
        b = c.part(blob([(32, 26), (38, 12), (54, 7), (70, 12), (76, 26), (80, 60), (88, 84, 1), (54, 90), (20, 84, 1), (28, 60)]), "gold", con=1.15, amb=-.06, tex=grain(.12, 5))
        c.speckle(b, "teal", .6, 6, 4)                   # verdigris
        for y, x0, x1 in ((22, 34, 74), (66, 27, 81)):
            c.part(limb([(x0, y, 2.4), (54, y + 4, 2.6), (x1, y, 2.4)]), "gold", con=1.2)
            for k in range(6): c.px(x0 + 3 + k * (x1 - x0 - 6) / 5, y + math.sin(k / 5 * 3.14) * 3, "gold", 5)
        c.part(limb([(20, 84, 3.4), (54, 90, 3.8), (88, 84, 3.4)]), "gold", con=1.2)
        # porthole and tenant
        c.part(ell(47, 46, 18, 18), "gold", con=1.25, amb=.05)
        for k in range(8):
            t = k * .785 + .39; c.part(ell(47 + math.cos(t) * 15.4, 46 + math.sin(t) * 15.4, 1.6, 1.6), "gold", con=1.3, amb=.15)
        c.part(ell(47, 46, 12.6, 12.6), "a6sky", flat=1, line="full", shadow=0)
        c.part(ell(47, 47, 9.4, 10.4), "a6glow", lo=2, hi=4, line=None, shadow=0, con=1.2)
        if p.blink: c.stamp(40, 44, ["nnnn..nnnn"])
        else:
            for x in (43, 51): c.part(ell(x, 44, 2.7, 3.4 + p.mouth), "a6sky", flat=0, line=None, shadow=0, fixed=True); c.px(x - 1, 44, "a6glow", 5)
        c.part(ell(46.5, 53, 2.6, 1.6 + p.mouth * 3), "a6sky", flat=0, line=None, shadow=0, fixed=True)
        c.line([(38, 40), (42, 36)], "bone", 5, w=2); c.px(37, 43, "bone", 5)
        # frost: a crust on the crown, crystals bursting a seam, icicles round the lip
        c.part(blob([(32, 24), (38, 11), (54, 5), (69, 11), (74, 22), (68, 19), (64, 27, 1), (58, 19), (50, 24, 1), (44, 18), (38, 27, 1)]), "steel", lo=3, con=1.2, amb=.15)
        for x, y, l, a in ((74, 34, 16, -34), (77, 44, 20, -12), (78, 54, 15, 10), (72, 26, 12, -58)): crystal(c, x, y, l, a, 7)
        for x, l in ((24, 11), (32, 8), (39, 14), (66, 13), (74, 9), (83, 12)): icicles(c, ((x, 87, l),))
    motes(c, ((8, 22), (96, 4), (12, 96), (90, 100)), p)
    snow = ((4, 50), (100, 56), (18, 6))
    for k, (x, y) in enumerate(snow): c.stamp(x, y + (p.i + k) % 4, [".U.", "UwU", ".U."])


# ---------------------------------------------------------------- bosses
@creature("king_of_the_deep", 176, 148, group=G, lunge=9, lean=.035, breathe=.02)
def king_of_the_deep(c, p):
    """Marlow's grandfather. The likeness is in the scowl."""
    R = "steel"
    w = p.s
    q, u = p.hit, p.wind
    # cape: the same red, three lifetimes under water
    c.part(blob([(78, 52), (110, 46), (134, 66), (152, 104), (170 + w * 2, 140, 1), (156 + w, 136), (150 + w * 2, 147, 1), (138, 138), (126, 147, 1), (84, 146), (70, 100)]), "red", con=1.1, amb=-.14, tex=bark(.22, 6, 4))
    for x, y, r in ((146, 114, 4), (140, 126, 3), (150, 128, 3), (128, 92, 3)): c.part(ell(x, y, r, r * 1.2), "night", flat=0, line="sel", shadow=0)      # holes
    # tail flukes
    c.part(blob([(112, 134), (136, 134), (160, 124 - w, 1), (156, 136), (166, 147, 1), (132, 147), (108, 147)]), R, amb=-.2)
    # vast body
    b = c.part(blob([(44, 74), (66, 56), (98, 56), (120, 82), (128, 118), (118, 146), (44, 147), (28, 128), (32, 98)]), R, con=1.05, amb=-.04)
    c.mark(blob([(24, 88), (48, 82), (68, 104), (70, 130), (58, 150), (24, 150)]), "bone", within=b)
    c.speckle(b, "teal", .66, 9, 5)
    for x, y, r in ((104, 82, 4), (112, 98, 5), (98, 104, 3), (108, 118, 4), (92, 90, 2.6)): c.mark(ell(x, y, r, r * .8), None, d=-1, within=b)
    # corroded royal mail over the belly
    mail = c.part(blob([(38, 106), (60, 100), (92, 104), (114, 112), (118, 130), (100, 140), (60, 142), (36, 134)]), "gold", con=.95, amb=-.12, tex=scales(.3, 6, 5))
    c.speckle(mail, "teal", .56, 6, 9, d=-1)
    c.part(limb([(36, 107, 3), (60, 101, 3.4), (92, 105, 3.4), (115, 113, 3)]), "gold", con=1.2)
    # far flipper on the arm of an absent throne
    c.part(limb([(50, 82, 9), (30, 98, 7.4), (18, 112, 5)]), R, amb=-.28)
    # broken trident
    hx, hy = 16 - q * 4 + u * 2, 92 - u * 16 + q * 4
    with c.at(dx=hx - 14, dy=hy - 92, rot=-6 - u * 3 - q * 72 + w, cx=14, cy=92), c.at(dy=q * 52):
        c.part(limb([(14, 146 - q * 44, 2.4), (14, 30, 2.4)], smooth=False), "gold", con=1.2, amb=-.06)
        c.part(limb([(-4, 32, 2.6), (14, 35, 3), (32, 32, 2.6)]), "gold", con=1.2)
        for x, y1, br in ((-3, 6, 0), (14, -6, 0), (31, 18, 1)):
            c.part(poly([(x - 3, 32), (x + 3, 32), (x + 2.4, y1 + 9), (x + (3 if br else 0), y1 + (3 if br else 0)), (x - 2.4, y1 + (6 if br else 9))]), "gold", con=1.2)
            if not br: c.part(poly([(x - 5, y1 + 13), (x, y1 - 3), (x + 5, y1 + 13), (x, y1 + 10)]), "gold", con=1.2, amb=.08)
            c.line([(x - 1, y1 + 13), (x - 1, 30)], "gold", 5)
        for y in (48, 60, 124): c.part(ell(14, y, 3.4, 2.4), "teal", con=1.2)
        c.part(blob([(12, 38), (18, 38), (22, 54 + w, 1), (17, 50), (16, 66 + w, 1), (12, 52)]), "fern", con=1.1)
    # head
    with c.at(dx=-q * 5 + u * 4, dy=p.b * .8, rot=-q * 4 + u * 4, cx=66, cy=66):
        hd = c.part(blob([(30, 52), (38, 28), (60, 18), (84, 24), (96, 46), (92, 68), (74, 80), (46, 78), (32, 66)]), R, con=1.1, amb=.03)
        c.speckle(hd, "teal", .68, 8, 3)
        # beard of old rope-white whiskers and weed
        for k, (x, L) in enumerate(((36, 22), (42, 30), (49, 36), (56, 38), (63, 33), (70, 26))):
            c.part(limb([(x, 68, 5), (x + 1 + w * .5, 68 + L * .55, 4), (x - 2 + w * 1.2, 68 + L, 1)]), "bone" if k != 3 else "fern", con=1.1, amb=.04 if k % 2 else -.06)
        if p.mouth > .3: c.part(ell(42, 71, 9, 3 + p.mouth * 6), "night", flat=0, line="sel", shadow=0); c.stamp(35, 68, ["ww......ww", "Ww......wW", ".w......w."])
        c.part(ell(51, 62, 12, 9.4), "bone", con=1.1, amb=-.03); c.part(ell(35, 61, 10, 8.6), "bone", con=1.1, amb=.05)
        c.part(blob([(28, 50), (36, 46), (45, 49), (41, 56), (32, 56)]), "stone", lo=0, hi=2)
        for x, y in ((30, 62), (35, 65), (47, 62), (52, 66), (56, 61)): c.px(x, y, "bone", 1)
        for k in range(3):
            c.line([(56, 60 + k * 3), (76, 56 + k * 6), (94, 60 + k * 9 + w)], "bone", 5, smooth=True); c.line([(28, 60 + k * 3), (16, 58 + k * 6), (4, 62 + k * 8 + w)], "bone", 5, smooth=True)
        # one lamp-lit eye, one crusted over
        hollow(c, 60, 41, 8.6, p); hollow(c, 37, 40, 6.2, p)
        c.part(blob([(48, 35, 1), (62, 27), (76, 32, 1), (72, 37), (60, 34), (51, 40, 1)]), "bone", con=1.15, tex=fur(.2, 2, 1, 4, 4))
        c.part(blob([(43, 36, 1), (36, 29), (28, 33, 1), (32, 36), (38, 35), (43, 40, 1)]), "bone", con=1.15)
        c.line([(66, 28), (72, 44), (70, 54)], "pink", 3, smooth=True)
        # crown of gold grown through with coral
        c.part(blob([(32, 31, 1), (28, 8, 1), (39, 17), (45, -4, 1), (55, 11), (64, -10, 1), (72, 11), (84, -3, 1), (86, 17), (98, 9, 1), (94, 34, 1), (64, 23)]), "gold", con=1.2)
        c.part(limb([(33, 30, 3), (48, 23, 3.4), (64, 21, 3.4), (80, 24, 3.4), (93, 33, 3)]), "gold", con=1.2)
        for x, y in ((45, 14), (64, 12), (83, 15)): c.part(ell(x, y, 2.8, 3.4), "a6glow", flat=4, line="full", shadow=0)
        for q_ in ([(88, 26), (98, 14), (96, 0)], [(96, 17), (106, 10), (110, 0)], [(103, 12), (112, 16)]): c.part(limb([(x, y, 2.2 - i * .5) for i, (x, y) in enumerate(q_)]), "pink", con=1.15)
    # ermine collar with the family clasp
    c.part(limb([(74, 84, 7), (94, 80, 8), (112, 72, 6)]), "bone", con=1.1, tex=fur(.2, 1, 2, 5, 5), amb=-.05)
    for x, y in ((82, 84), (92, 80), (102, 78), (110, 72)): c.line([(x, y), (x, y + 3)], "stone", 0)
    c.part(ell(76, 84, 5, 5), "gold", con=1.2); c.part(ell(76, 84, 2.2, 2.2), "a6glow", flat=4, line=None, shadow=0)
    # near flipper on the shaft
    c.part(limb([(92, 90, 11), (66, 104 - u * 10, 9), (40 - q * 6, 104 - u * 10, 7.4), (hx + 3, hy + 3, 5.4)]), R, con=1.1, amb=.06)
    for k in range(3): c.line([(hx - 2, hy + 1 + k * 2), (hx + 5, hy + 1 + k * 2)], R, 1, over=True)
    for x, y in ((76, 98), (66, 101 - u * 9), (54, 103 - u * 13)): c.mark(ell(x, y, 2.4, 1.8), None, d=-1)
    for x, y, r in ((104, 144, 5), (92, 146, 4), (114, 140, 4)): barnacle(c, x, y, r, .3 if (p.i + x) % 4 == 0 else 0)
    motes(c, ((150, 40), (164, 84), (128, 22), (6, 130), (4, 20)), p)


@creature("the_pale_shark", 208, 116, group=G, fly=True, shade=0, lunge=16, lean=.02)
def the_pale_shark(c, p):
    """It died hungry. It has had time to think about that."""
    R = "steel"
    w = p.s
    m = p.mouth
    A = dict(lo=2, con=1.1, amb=.1)
    # tail, breaking up into drifting light
    c.part(blob([(168, 48), (182, 32 + w), (204, 4 + w * 3, 1), (196, 36 + w * 2), (194, 48 + w * 2), (206, 78 + w * 3, 1), (184, 66 + w), (168, 60)]), R, **A)
    # far pectoral
    c.part(blob([(92, 72), (108, 78), (116, 98, 1), (98, 92), (82, 80)]), R, amb=-.3)
    b = c.part(blob([(44, 34), (70, 18), (100, 12), (132, 22), (160, 42), (184, 52), (160, 64), (128, 76), (92, 82), (58, 78)]), R, **A)
    c.mark(blob([(40, 64), (76, 62), (120, 66), (170, 58), (140, 84), (80, 92), (44, 88)]), "bone", d=0, within=b)
    # dorsal, torn
    c.part(blob([(88, 16), (96, 0), (112, -18, 1), (114, -4), (110, 0, 1), (116, 5), (124, 22)]), R, **A)
    c.part(blob([(150, 38), (158, 30, 1), (162, 44)]), R, **A)
    # ribs and spine glowing through the flank
    c.line([(82, 32), (110, 32), (140, 42), (170, 52)], "a6glow", 4, smooth=True, w=2)
    for k in range(9):
        x = 90 + k * 8.4
        y = 32 + max(0, k - 2) * 1.9
        L = 30 - abs(k - 3) * 3.2
        c.line([(x, y), (x + 5, y + L * .5), (x + 1, y + L)], "a6glow", 3 if k % 2 else 4, smooth=True, over=True, w=1)
        c.line([(x, y - 1), (x + 2, y - 6)], "a6glow", 3, over=True)
    g = 1 if (p.i % 2 or p.anim != "idle") else 0
    c.part(ell(100, 52, 4 + g, 4 + g), "a6glow", flat=3, line=None, shadow=0); c.part(ell(100, 52, 2 + g, 2 + g), "a6glow", flat=5, line=None, shadow=0)
    # gills
    for k in range(5): c.line([(66 + k * 5, 40 + k * .5), (63 + k * 5, 50), (65 + k * 5, 62 - k)], R, 0, smooth=True)
    # lower jaw drops like a drawbridge
    with c.at(rot=-m * 24 - 3, cx=60, cy=54):
        c.part(blob([(64, 50), (44, 58), (22, 60), (14, 58), (14, 66), (28, 76), (50, 80), (68, 74)]), R, lo=2, amb=-.02)
        c.part(blob([(60, 52), (40, 59), (18, 60), (24, 66), (46, 68), (60, 62)]), "pink", lo=1, hi=3, line=None, shadow=0)
        for k in range(8): x = 16 + k * 5.2; c.part(poly([(x, 62 - k * .3), (x + 5, 62 - k * .3), (x + 2, 53 - k * .1)]), "bone", lo=4, line=None, shadow=0)
    c.part(blob([(62, 44), (44, 50), (28, 52), (26, 58), (44, 62), (60, 62)]), "night", lo=0, hi=1, line=None, shadow=0) if m > .3 else None
    # head
    with c.at(rot=m * 9, cx=70, cy=40):
        hd = c.part(blob([(-2, 36), (4, 28), (24, 20), (48, 14), (72, 16), (82, 36), (74, 52), (52, 53), (28, 54), (8, 48)]), R, **A)
        c.mark(blob([(-4, 42), (20, 44), (50, 45), (70, 48), (60, 60), (0, 58)]), "bone", within=hd)
        c.part(blob([(10, 49), (30, 51), (56, 50), (56, 55), (30, 57), (12, 54)]), "pink", lo=1, hi=3, line=None, shadow=0)
        for k in range(9): x = 10 + k * 5.2; c.part(poly([(x, 52), (x + 5.6, 52.4), (x + 2.6, 62 - (k > 6) * 2 + (k == 1) * 2)]), "bone", lo=4, line=None, shadow=0)
        c.line([(8, 51), (30, 53), (58, 51)], R, 1, smooth=True)
        c.stamp(4, 34, ["kk.", ".kk"])
        for x, y in ((10, 38), (14, 36), (18, 38), (22, 35), (12, 31)): c.px(x, y, R, 1)
        hollow(c, 38, 30, 6, p); c.part(blob([(30, 25, 1), (40, 20), (50, 25, 1), (40, 25)]), R, lo=3, amb=.15)
        c.line([(52, 20), (46, 32), (48, 44)], "bone", 5, smooth=True); c.line([(56, 21), (51, 32), (53, 42)], "bone", 5, smooth=True)
        c.line([(53, 21), (47, 32), (49, 43)], R, 1, smooth=True)
    # harpoons, and the ropes nobody let go of
    for x, y, a, L in ((116, 18, -62, 30), (134, 28, -44, 24)):
        t = math.radians(a)
        c.part(limb([(x, y, 1.6), (x + math.cos(t) * L, y + math.sin(t) * L, 1.4)], smooth=False), "fur", con=1.1); c.part(ell(x + math.cos(t) * L, y + math.sin(t) * L, 2.2, 2.2), "steel")
    c.line([(131, -8), (150, 2 + w), (164, -8 + w * 2), (182, -2 + w * 3)], "fur", 3, smooth=True); c.line([(151, 11), (166, 18 + w), (180, 12 + w * 2)], "fur", 3, smooth=True)
    # near pectoral
    c.part(blob([(80, 66), (96, 68), (112, 86), (118, 108 + w * 2, 1), (100, 98 + w), (82, 82)]), R, lo=2, con=1.15, amb=.14)
    c.line([(92, 74), (110, 98 + w)], R, 2, over=True); c.line([(88, 77), (102, 94 + w)], R, 2, over=True)
    for k, (x, y) in enumerate(((198, 90), (188, 12), (176, 82), (150, 92), (206, 50), (20, 92), (16, 8), (60, 4))):
        o = (p.i + k) % 4
        c.stamp(x + o, y - o, [".C.", "CwC", ".C."] if o % 2 else ["C"])
