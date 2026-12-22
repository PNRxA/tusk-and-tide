from .base import *
from .base import _hash, _sh

G = "act2"


def crystal(c, x, y, l, a, w=6, ramp="blue", **kw):
    """Ice shard: two-tone faceted prism from (x, y) along angle a."""
    t = math.radians(a)
    ux, uy = math.cos(t), math.sin(t)
    nx, ny = -uy * w / 2, ux * w / 2
    tip = (x + ux * l, y + uy * l)
    A, B = (x + nx, y + ny), (x - nx, y - ny)
    A2, B2 = (x + ux * l * .7 + nx, y + uy * l * .7 + ny), (x + ux * l * .62 - nx, y + uy * l * .62 - ny)
    lit, dk = (3, 4) if nx + ny < 0 else (4, 3)
    c.part(poly([A, A2, tip, B2, B]), ramp, flat=dk - 1 + 1, shadow=1, **kw)
    m = c.part(poly([(x, y), (x + ux * l * .7, y + uy * l * .7), tip, B2, B] if lit == 3 else [(x, y), (x + ux * l * .7, y + uy * l * .7), tip, A2, A]), ramp, flat=5 if lit == 3 or True else 4, line=None, shadow=0)
    c.line([(x + ux * l * .1, y + uy * l * .1), (x + ux * l * .7, y + uy * l * .7)], ramp, 2)


def icicles(c, pts, ramp="blue"):
    for x, y, l in pts:
        c.part(poly([(x - 2, y), (x + 2, y), (x, y + l)]), ramp, flat=4, line=None, shadow=0)
        c.px(x - 1, y, ramp, 5); c.px(x - 1, y + 1, ramp, 5)


@creature("ice_skua", 68, 60, group=G, fly=True, shade=0, lunge=9)
def ice_skua(c, p):
    R = "steel"
    f = ([-.3, .4, 1.1, .4][p.i % 4] if p.anim == "idle" else (-1.2 if p.wind else .6))
    F = feathers(.2, 5, 4)

    def wing(x, y, s, amb, ramp):
        tip = (x + 24 * s, y - 20 + f * 15)
        for k in range(6):
            t = k / 5
            a, b = x + (tip[0] - x) * t, y + (tip[1] - y) * t
            c.part(blob([(a - 3, b - 1), (a + 4, b - 1), (a + 7 - t * 2, b + 17 - t * 5 + f * 2, 1), (a + 1, b + 13 - t * 4)]), "ash" if k > 3 else ramp, amb=amb)
        c.part(limb([(x, y, 5), (x + 12 * s, y - 12 + f * 6, 4), (tip[0], tip[1], 2)]), ramp, amb=amb, tex=F)
    wing(38, 28, .75, -.25, R)
    for k in range(3):
        c.part(blob([(50, 33, 1), (62, 30 + k * 4), (67, 32 + k * 5, 1), (58, 37 + k * 2)]), R if k != 1 else "bone", amb=-.1)
    b = c.part(blob([(20, 30), (28, 23), (44, 27), (56, 34), (46, 43), (30, 44), (21, 39)]), R, tex=F)
    c.mark(blob([(16, 36), (26, 37), (40, 40), (50, 40), (38, 50), (20, 48)]), "bone", within=b)
    # feet with stolen coin purse
    c.part(limb([(36, 42, 1.4), (34, 49, 1.2)], smooth=False), "gold"); c.part(limb([(41, 42, 1.4), (39, 49, 1.2)], smooth=False), "gold")
    c.part(blob([(32, 50), (36, 48), (41, 50), (43, 57), (36, 60), (30, 57)]), "red", con=1.1)
    c.line([(33, 50), (40, 50)], "gold", 4)
    c.stamp(35, 53, ["yY", "yy"])
    wing(32, 28, 1.0, .05, R)
    # head
    c.part(blob([(10, 22), (16, 15), (26, 17), (31, 27), (25, 35), (14, 32)]), R, amb=.08, tex=F)
    c.mark(blob([(9, 21), (16, 14), (28, 18), (20, 23)]), "ash")
    with c.at(rot=-p.mouth * 24, cx=13, cy=27):
        c.part(blob([(14, 26), (5, 28), (4, 30), (13, 31)]), "stone")
    c.part(blob([(14, 21), (5, 22), (0, 26), (1, 32, 1), (5, 28), (14, 28)]), "stone", amb=.15)
    c.px(8, 24, "stone", 0)
    eye(c, 15, 20, "u", 5, "angry", p.blink)
    c.line([(26, 31), (20, 35)], "blue", 5); c.line([(28, 33), (24, 37)], "blue", 4)


@creature("frost_urchin", 60, 52, group=G, lunge=6)
def frost_urchin(c, p):
    g = 1 + p.hit * .35 - p.wind * .2 + p.b * .04
    for ring, (n, l, r0, amb) in enumerate(((11, 15, 13, -.2), (9, 13, 9, 0))):
        for k in range(n):
            a = -205 + k * (230 / (n - 1)) + p.s * (1.5 if k % 2 else -1.5)
            t = math.radians(a)
            crystal(c, 30 + math.cos(t) * r0, 34 + math.sin(t) * r0 * .9, (l + (k * 7 % 5)) * g, a, 6 - ring, "blue" if (k + ring) % 3 else "steel")
    c.part(ell(30, 35, 17, 14.5), "violet", tex=pebbles(.2, 4))
    for x, y, a in ((20, 24, -115), (31, 21, -88), (41, 25, -60), (45, 33, -25)):
        crystal(c, x, y + 1, 9 * g, a, 5)
    # tube feet
    for x in (18, 25, 33, 41):
        c.part(limb([(x, 46, 2.2), (x - 1 + p.s * (x % 2 * 2 - 1), 50, 2)], smooth=False), "pink", lo=2)
    if p.blink:
        c.stamp(18, 32, ["kkkkk....kkkk"])
    else:
        c.stamp(17, 29, ["kk.......kk.", "kkkk....kkkk", "wwukk..kwwuk", "wkukk..kwkuk", ".uuk....uuk."])
    c.part(blob([(20, 39), (32, 39), (30, 43 + p.mouth * 3), (22, 43 + p.mouth * 3)]), "stone", lo=0, hi=1, line=None, shadow=0)
    c.stamp(21, 39, ["w.w.w.w.w", ".w.w.w.w."])


@creature("leopard_seal", 80, 56, group=G, lunge=10, lean=.05)
def leopard_seal(c, p):
    R = "steel"
    w = p.s
    c.part(blob([(62, 48), (70, 44), (79, 38 + w, 1), (77, 46), (80, 54, 1), (68, 54)]), R, amb=-.15)
    b = c.part(blob([(22, 36), (34, 20), (50, 26), (64, 40), (72, 50), (60, 55), (30, 55), (20, 50)]), R)
    c.mark(blob([(16, 40), (28, 40), (40, 50), (66, 52), (50, 60), (18, 58)]), "bone", within=b)
    for x, y, r in ((40, 28, 2), (46, 33, 2.6), (53, 37, 2), (43, 39, 1.8), (58, 44, 2.2), (50, 44, 1.6), (36, 33, 1.6), (64, 48, 1.4), (37, 24, 1.3)):
        c.mark(ell(x, y, r, r * .8), None, d=-2, within=b)
    # far flipper
    c.part(limb([(28, 46, 4), (20, 53, 3), (14, 54, 2)]), R, amb=-.25)
    # neck/head reptilian, chain collar
    c.part(limb([(36, 34, 11), (28, 24, 9), (24, 18, 8)]), R)
    c.mark(blob([(14, 26), (24, 28), (30, 44), (18, 46)]), "bone")
    c.mark(ell(36, 20, 2, 1.6), None, d=-2); c.mark(ell(33, 27, 1.6, 1.4), None, d=-2)
    with c.at(rot=-p.mouth * 18 - 3, cx=26, cy=22):
        c.part(blob([(28, 20), (14, 23), (2, 22), (3, 27), (14, 30), (28, 29)]), "bone", amb=-.08)
        c.part(blob([(26, 21), (5, 23), (6, 25), (24, 26)]), "pink", hi=2, line=None, shadow=0)
        teeth(c, [(5, 22), (18, 22)], 4, 2, up=True, big=(0,))
    c.part(blob([(-1, 18), (3, 12), (14, 10), (22, 6), (33, 9), (36, 18), (30, 24), (16, 23), (2, 22)]), R)
    c.stamp(-1, 13, ["kkk", ".k."])
    teeth(c, [(2, 22), (22, 23)], 4, 3, big=(0,))
    for x, y in ((6, 18), (9, 20), (12, 18)):
        c.px(x, y, R, 1)
    c.line([(12, 20), (20, 18)], "bone", 5)
    eye(c, 16, 11, "y", 5, "angry", p.blink)
    c.mark(ell(27, 12, 1.6, 1.4), None, d=-2)
    c.line([(24, 8), (22, 12), (20, 17)], "pink", 3)
    for k in range(6):
        c.stamp(20 + k * 3.6, 33 + math.sin(k / 5 * math.pi) * 3, [".kk.", "kOyk", "kyok", ".kk."])
    # near flipper planted / slapping, knuckle-duster
    q = p.hit
    c.part(limb([(36, 42, 6), (30 - q * 8, 50 - q * 12 - p.wind * 4, 4.4), (22 - q * 12, 53 - q * 14 - p.wind * 8, 3)]), R, amb=.05)
    c.part(rect(19 - q * 12, 49 - q * 14 - p.wind * 8, 4, 6), "gold", amb=.1)


@creature("krill_swarm", 68, 56, group=G, fly=True, shade=0, lunge=10)
def krill_swarm(c, p):
    P_ = [(48, 10, .7), (22, 8, .75), (57, 25, .75), (36, 20, .85), (12, 23, .85), (47, 41, .85), (24, 34, 1.15), (9, 43, .75), (62, 46, .65), (30, 49, .7)]
    for k, (x, y, s) in enumerate(P_):
        t = (p.i + k * 1.3) * math.pi / 2 if p.anim == "idle" else k
        dx = math.cos(t) * 1.6 - p.hit * (6 if k % 2 else 1) + p.wind * (x - 34) * -.25
        dy = math.sin(t) * 1.8 + p.wind * (y - 28) * -.25
        R = "pink" if k % 3 else "ember"
        with c.at(dx=x + dx, dy=y + dy, sx=s, rot=(-8, 6, -4, 10)[k % 4]):
            for j in range(4):
                c.line([(-3 + j * 3, 3), (-5 + j * 3 + (p.i + j) % 2, 7)], R, 2)
            c.part(blob([(9, 2, 1), (15, -3, 1), (13, 2), (16, 6, 1)]), R, con=1.1)
            c.part(limb([(-6, 0, 3.4), (0, -1.6, 3.6), (6, 0, 2.6), (10, 2.4, 1.4)]), R, con=1.1)
            for j in (1, 4, 7):
                c.line([(j, -4), (j + 1, 2)], R, 2, over=True)
            c.line([(-8, -1), (-13, -4), (-17, -3)], R, 4)
            c.line([(-8, 1), (-13, 1), (-16, 4)], R, 3)
            if s > .8:
                c.stamp(-8, -2, ["kk", "kk"]) if p.blink else c.stamp(-8, -3, ["wwk", "wkk", "kkk"])
            else:
                c.stamp(-7, -1, ["kk", "wk"])


@creature("narwhal_duelist", 84, 64, group=G, lunge=12, lean=.05)
def narwhal(c, p):
    R = "blue"
    w = p.s
    # cape
    c.part(blob([(44, 28), (60, 30), (72, 44), (78 + w, 60, 1), (68, 58), (62, 63, 1), (48, 54)]), "violet", con=1.2, tex=bark(.12, 4))
    # tail fluke curled up behind
    c.part(limb([(58, 52, 8), (70, 52, 5), (77, 42, 3)]), R)
    c.part(blob([(77, 42), (70, 34 + w, 1), (76, 35 + w), (80, 28 + w, 1), (83, 36), (84, 44)]), R, amb=.05)
    b = c.part(blob([(24, 34), (34, 20), (50, 22), (62, 40), (62, 56), (48, 63.4), (32, 63), (24, 52)]), R)
    c.mark(blob([(20, 42), (32, 42), (40, 52), (40, 66), (22, 66)]), "bone", within=b)
    for x, y in ((46, 27), (52, 33), (48, 38), (56, 42), (52, 48), (58, 51)):
        c.mark(ell(x, y, 1.8, 1.3), None, d=-1, within=b)
    # head (melon)
    with c.at(dy=p.b * .6, rot=p.wind * 8 - p.hit * 7, cx=36, cy=34):
        c.part(blob([(14, 32), (18, 20), (30, 14), (42, 18), (46, 30), (38, 40), (22, 40)]), R)
        c.part(blob([(13, 33), (22, 33), (32, 36), (28, 42), (17, 40)]), "bone", line=None, shadow=0)
        c.line([(14, 35), (20, 36 + p.mouth * 2), (27, 34)], "blue", 0)
        if p.mouth > .5:
            c.part(ell(20, 37, 4, 2), "pink", hi=2, line=None)
        # curled moustache
        c.line([(16, 33), (12, 35), (9, 32), (10, 30)], "stone", 0); c.line([(16, 34), (12, 36), (9, 33)], "stone", 1)
        c.line([(22, 33), (27, 37), (31, 35), (30, 32)], "stone", 0); c.line([(22, 34), (27, 38), (32, 35)], "stone", 1)
        # spiral tusk as rapier
        c.part(poly([(19, 27), (16, 31), (-26, 10)]), "bone", flat=4, shadow=0)
        for k in range(9):
            x, y = 16 - k * 4.4, 28.5 - k * 1.95
            c.line([(x, y - 1), (x - 1, y + 1)], "gold", 2, over=True)
        c.line([(16, 27), (-20, 11)], "bone", 5)
        c.part(blob([(12, 24), (18, 20), (22, 26), (20, 33), (15, 34)]), "gold", con=1.2)
        # feathered hat
        c.part(blob([(38, 14), (50, 2 + w), (62, 4 + w), (66, 14 + w, 1), (56, 12 + w), (46, 18)]), "red", tex=feathers(.18, 5, 4), con=1.1)
        c.part(blob([(14, 20), (24, 15), (40, 13), (52, 18), (40, 20), (26, 21)]), "violet", con=1.1)
        c.part(blob([(24, 17), (26, 7), (38, 6), (42, 15), (34, 17)]), "violet", con=1.1)
        c.line([(25, 15), (33, 14), (42, 14)], "gold", 4)
        eye(c, 24, 24, "k", 5, "calm", p.blink)
        c.line([(23, 22), (28, 23)], "blue", 0)
    # flippers: one on hip, one saluting
    c.part(limb([(42, 42, 5), (34 - p.hit * 4, 50 - p.hit * 5, 4.4), (26 - p.hit * 9, 52 - p.hit * 9 - p.wind * 6, 2.6)]), R, amb=.05)


@creature("snow_golem", 72, 72, group=G)
def snow_golem(c, p):
    R = "steel"
    T = grain(.12, 4, 2)
    w = p.s
    c.part(limb([(56, 34, 5), (64, 42 + w, 5), (66, 52 + w, 6)]), R, tex=T, amb=-.12)
    for k in range(3):
        crystal(c, 63 + k * 3, 55 + w, 8, 100 - k * 18, 4)
    c.part(blob([(14, 58), (22, 44), (44, 42), (58, 54), (58, 71), (14, 71)]), R, tex=T, amb=.04)
    icicles(c, ((20, 66, 5), (32, 67, 4), (50, 66, 5)))
    c.part(blob([(14, 34), (24, 22), (46, 21), (60, 32), (58, 48), (44, 54), (24, 54), (13, 46)]), R, tex=T, amb=.08)
    for x, y, a, l in ((50, 25, -62, 17), (57, 31, -35, 14), (43, 22, -82, 13)):
        crystal(c, x, y + 2, l, a, 7)
    # ribs: sticks & coal buttons, old scarf
    c.stamp(30, 38, ["kk", "kK"]); c.stamp(30, 46, ["kk", "kK"]); c.stamp(29, 60, ["kk", "kK"])
    # head
    with c.at(dy=p.b * .8, rot=-p.hit * 6, cx=32, cy=24):
        c.part(blob([(14, 16), (20, 4), (36, 2), (46, 12), (44, 24), (32, 29), (18, 26)]), R, tex=T, amb=.1)
        c.part(blob([(14, 12), (22, 8), (32, 11), (31, 14), (22, 13), (14, 16)]), R, line=None, amb=.2)
        if p.blink:
            c.stamp(17, 14, ["nnnn...nnnn"])
        else:
            c.stamp(16, 13, ["kkkkk..kkkkk", "kkUUk..kUUkk", ".kUCk..kCUk.", "..kk....kk.."])
        c.part(blob([(20, 17), (8, 19), (3, 22, 1), (12, 23), (21, 21)]), "ember", con=1.1)
        c.line([(9, 20), (9, 22)], "ember", 2); c.line([(14, 19), (14, 22)], "ember", 2)
        c.part(blob([(16, 24), (30, 24), (28, 26 + p.mouth * 3), (18, 26 + p.mouth * 3)]), "night", lo=0, hi=1, line=None, shadow=0)
        c.stamp(18, 24, ["U.U..U.U"])
        for a, l in ((-70, 12), (-100, 9), (-45, 10)):
            t = math.radians(a)
            c.part(limb([(36, 4, 1.3), (36 + math.cos(t) * l, 4 + math.sin(t) * l, .8)], smooth=False), "fur")
    c.part(limb([(18, 27, 3), (30, 31, 3.4), (44, 27, 3)]), "red", tex=bark(.2, 3))
    c.part(blob([(38, 29), (45, 28), (48, 42 + w, 1), (44, 40), (41, 44 + w, 1)]), "red")
    # near arm: great snow fist
    ax, ay = -p.hit * 8 + p.wind * 6, -p.wind * 18 + p.hit * 2 + w * .8
    c.part(limb([(20, 34, 6), (12 + ax * .5, 44 + ay * .5, 5.4), (10 + ax, 52 + ay, 6)]), R, tex=T, amb=.08)
    c.part(ell(9 + ax, 57 + ay, 9, 8.4), R, tex=T, amb=.1)
    for k, a in enumerate((165, 140, 115)):
        t = math.radians(a)
        crystal(c, 9 + ax + math.cos(t) * 7, 57 + ay + math.sin(t) * 6, 7, a, 4)


def _penguin(c, p, robe, trim, w, prop):
    """Cult penguin body, robe & beaked hood; prop draws the held thing."""
    c.part(blob([(14, 46), (18, 24), (30, 18), (42, 28), (46, 52), (44, 60), (14, 60)]), robe, con=1.1, tex=bark(.12, 5))
    c.part(limb([(16, 55, 1.7), (30, 57, 1.8), (45, 55, 1.7)]), trim)
    for x in (18, 34):
        c.part(blob([(x - 7, 63.5), (x - 4, 59), (x + 2, 58), (x + 5, 63.5)]), "ember", amb=.05)
        c.px(x - 3, 62, "ember", 1); c.px(x - 1, 62, "ember", 1)


@creature("penguin_zealot", 52, 64, group=G, lunge=8)
def penguin_zealot(c, p):
    w = p.s
    _penguin(c, p, "violet", "gold", w, None)
    c.part(blob([(14, 34), (20, 30), (26, 42), (24, 55), (13, 55)]), "bone", line=None)
    # far flipper with torch of cold fire
    tx, ty = 1 - p.hit * 8, 30 + p.hit * 6 - p.wind * 6
    c.part(limb([(18, 36, 3.2), (11 - p.hit * 5, 40, 2.6), (tx + 1, ty + 4, 2.2)]), "ash")
    c.part(limb([(tx + 2, ty + 12, 1.3), (tx - 1, ty - 4, 1.3)], smooth=False), "fur")
    c.part(blob([(tx - 6, ty - 7), (tx - 5, ty - 14 - w), (tx - 1, ty - 21, 1), (tx + 1, ty - 14), (tx + 5, ty - 17 + w, 1), (tx + 5, ty - 6), (tx - 1, ty - 2)]), "blue", lo=3, fixed=True, amb=.1)
    c.part(blob([(tx - 3, ty - 6), (tx - 1, ty - 13, 1), (tx + 2, ty - 6), (tx - 1, ty - 4)]), "bone", flat=5, line=None, shadow=0, fixed=True)
    # hood
    with c.at(dy=p.b * .6, rot=-p.hit * 6, cx=28, cy=30):
        c.part(blob([(12, 24), (16, 12), (26, 6), (38, 2, 1), (41, 14), (42, 28), (34, 34), (18, 33)]), "violet", con=1.1)
        c.part(blob([(10, 25), (15, 15), (24, 13), (30, 20), (28, 30), (18, 32)]), "ash", amb=-.2, line=None)
        c.part(blob([(11, 25), (15, 18), (21, 19), (23, 26), (16, 31)]), "bone", line=None)
        with c.at(rot=-p.mouth * 26, cx=14, cy=25):
            c.part(blob([(15, 25), (6, 26), (8, 28), (15, 28)]), "ember", amb=-.2)
        c.part(blob([(15, 20), (9, 21), (3, 26, 1), (9, 25.5), (15, 26)]), "ember", con=1.1)
        if p.blink:
            c.stamp(15, 21, ["kkkk"])
        else:
            c.stamp(14, 17, ["kkkk..", "wwukkk", "wkuuk.", "wkkuk.", ".uuk.."])
        c.stamp(28, 11, [".yy.", "y..y", "y..y", ".yy."])
    c.part(limb([(17, 32, 1.4), (26, 36, 1.4), (38, 31, 1.4)]), "gold")
    # near flipper raised in fervour
    c.part(limb([(36, 36, 4), (42, 44 - p.wind * 8, 3.4), (45, 50 - p.wind * 20, 1.8)]), "ash", amb=.05)


@creature("penguin_deacon", 56, 72, group=G, lunge=6)
def penguin_deacon(c, p):
    w = p.s
    # tall, thin, with an ice censer & book
    c.part(blob([(16, 50), (20, 26), (31, 20), (43, 30), (49, 58), (48, 68), (15, 68)]), "blue", con=1.1, tex=bark(.12, 5))
    c.part(limb([(17, 63, 1.8), (32, 65, 1.9), (47, 63, 1.8)]), "bone")
    for x in (21, 37):
        c.part(blob([(x - 7, 71.5), (x - 4, 67), (x + 2, 66), (x + 5, 71.5)]), "ember")
        c.px(x - 3, 70, "ember", 1); c.px(x - 1, 70, "ember", 1)
    c.part(blob([(19, 32), (24, 30), (30, 42), (30, 63), (20, 63)]), "bone", line=None)
    for y in (40, 48, 56):
        c.stamp(23, y, [".v.", "vVv", ".v."])
    # censer on chain (near front)
    sw = w * 3 - p.hit * 9 + p.wind * 8
    hx, hy = 13 - p.hit * 4, 36 - p.wind * 6
    c.part(limb([(22, 38, 3.4), (16, 42, 2.8), (hx, hy, 2.2)]), "ash")
    for k in range(7):
        c.px(hx + sw * k / 7, hy + k * 2 + 1, "gold", 4 if k % 2 else 2)
    cx, cy = hx + sw, hy + 19 - abs(sw) * .5
    c.part(blob([(cx - 5, cy), (cx, cy - 5), (cx + 5, cy), (cx + 3, cy + 5), (cx - 3, cy + 5)]), "gold", con=1.2)
    c.stamp(cx - 2, cy, ["UkU", "kUk"])
    for k in range(3):
        o = (p.i + k) % 4
        c.stamp(cx - 1 + (k - 1) * 3 + o % 2, cy - 7 - o * 2 - k * 2, ["CU", "UC"] if k % 2 else ["C"])
    # head with mitre-like tall hood
    with c.at(dy=p.b * .6, rot=-p.hit * 5, cx=30, cy=30):
        c.part(blob([(16, 24), (20, 13), (30, -2, 1), (41, 12), (43, 28), (34, 34), (20, 33)]), "blue", con=1.1)
        c.line([(30, 1), (28, 12)], "blue", 5)
        c.part(blob([(13, 26), (18, 16), (27, 14), (32, 22), (29, 31), (20, 33)]), "ash", amb=-.2, line=None)
        c.part(blob([(26, 22), (32, 21), (32, 29), (27, 31)]), "gold", line=None)
        with c.at(rot=-p.mouth * 24, cx=16, cy=26):
            c.part(blob([(17, 25), (6, 29), (8, 31), (17, 29)]), "stone")
        c.part(blob([(17, 20), (10, 21), (0, 29, 1), (9, 27), (17, 27)]), "stone", amb=.1)
        c.line([(15, 24), (8, 26)], "ember", 3)
        if p.blink:
            c.stamp(17, 21, ["wwww"])
        else:
            c.stamp(16, 19, ["kkkkk", "CCCCk", ".CCk."])
        c.part(blob([(26, 11), (30, 6, 1), (34, 11), (30, 17, 1)]), "bone", amb=.1); c.stamp(29, 10, ["v", "v", "v"])
    # near flipper holding book
    c.part(poly([(30, 44), (42, 41), (45, 54), (33, 57)]), "red"); c.part(poly([(31, 45), (33, 44.5), (36, 56), (33, 57)]), "bone", line=None)
    c.stamp(38, 47, [".y.", "yYy", ".y."])
    c.part(limb([(40, 36, 4), (46, 44, 3.6), (42, 52, 2.4)]), "ash", amb=.06)


@creature("frozen_mammoth_calf", 76, 64, group=G, lunge=8, lean=.05)
def mammoth_calf(c, p):
    R = "fur"
    T = bark(.28, 3, 2)
    w = p.s
    c.part(limb([(66, 30, 2), (72, 36 + w, 1.6), (73, 43 + w, 1.8)]), R, tuft=2, tdir=(0, 2))
    for x in (58, 30):
        c.part(limb([(x, 44, 7), (x, 58, 5.6)], smooth=False), R, amb=-.32)
    b = c.part(blob([(26, 38), (32, 20), (46, 15), (62, 22), (70, 36), (68, 50), (48, 56), (30, 52)]), R, tex=T, tuft=5, tdir=(0, 1))
    for x in (62, 36):
        q = -p.hit * 4 if x == 36 else 0
        c.part(limb([(x, 46, 8), (x + q, 59, 6.6)], smooth=False), R, tex=T, tuft=2, tdir=(0, 1))
        for k in range(3):
            c.stamp(x - 6 + k * 4 + q, 61, ["WW", "bb"])
    # ice crust on back
    ic = c.part(blob([(40, 26), (44, 13), (56, 12), (68, 24), (72, 36), (64, 40), (60, 32), (52, 36), (46, 28)]), "blue", lo=2, amb=.12, tex=rock(8, .4, .15, 3))
    for x, y, a, l in ((50, 15, -98, 13), (58, 17, -70, 16), (65, 24, -45, 12)):
        crystal(c, x, y + 2, l, a, 6)
    # head
    with c.at(dy=p.b * .6, rot=-p.hit * 8 + p.wind * 8, cx=34, cy=32):
        c.part(blob([(12, 34), (12, 20), (18, 10), (28, 6), (38, 12), (42, 26), (36, 38), (24, 42)]), R, tex=T, amb=.04)
        c.part(blob([(17, 12), (22, 2), (30, 0), (34, 8), (30, 14), (24, 9), (20, 15)]), R, tex=T, tuft=3, tdir=(-1, 2), amb=.1)
        # trunk
        u = p.hit * 14 + p.wind * 4
        c.part(limb([(16, 30, 6.4), (11, 40, 4.8), (10 - u * .3, 50 - u * .6, 3.8), (3 - u * .5, 54 - u, 2.8)]), R, tex=bark(.0, 3))
        for y in (36, 40, 44, 48):
            c.line([(8, y - (y > 44) * u * .3), (13, y + 1 - (y > 44) * u * .3)], R, 1, over=True)
        # little tusks
        c.part(limb([(20, 38, 2.6), (14, 45, 2.2), (6, 44, 1)]), "bone", con=1.1)
        # ear
        c.part(blob([(32, 16), (42, 14), (47, 24 + w), (42, 34 + w), (34, 32)]), R, tex=T, tuft=2, tdir=(0, 1), amb=.06)
        # one eye frosted, one sad
        c.part(blob([(14, 16), (20, 13), (22, 20), (17, 26), (12, 24)]), "blue", lo=3, amb=.15)
        eye(c, 22, 19, "U", 6, "calm", p.blink)
        c.line([(21, 17), (25, 15), (28, 16)], R, 0)
        c.stamp(25, 26 + p.i % 4, ["U", "C", "u"])


@creature("anglerfish", 76, 60, group=G, fly=True, shade=0, lunge=9)
def anglerfish(c, p):
    R = "night"
    w = p.s
    c.part(blob([(58, 30), (66, 22), (75, 14 + w * 2, 1), (72, 30), (76, 46 - w * 2, 1), (66, 40)]), "violet", tex=bark(.2, 3), con=1.1)
    c.part(blob([(42, 10), (52, 2, 1), (55, 8), (60, 6, 1), (60, 18)]), "violet", con=1.1)
    b = c.part(blob([(12, 28), (20, 12), (38, 7), (54, 16), (63, 30), (54, 46), (36, 54), (18, 48)]), R, tex=[pebbles(.2, 5), grain(.12, 5)], amb=.06, con=1.1)
    # lower jaw
    with c.at(rot=-p.mouth * 14 + p.b * 1.5, cx=38, cy=36):
        c.part(blob([(40, 34), (24, 38), (8, 36), (1, 32), (2, 44), (14, 54), (32, 54), (44, 46)]), R, amb=.1, tex=pebbles(.15, 5), con=1.1)
        c.part(blob([(38, 35), (22, 38), (6, 35), (8, 41), (24, 46), (38, 42)]), "pink", lo=0, hi=2, line=None, shadow=0)
        for x, y, l in ((3, 35, 11), (9, 38, 8), (15, 40, 12), (22, 41, 8), (29, 40, 9)):
            c.part(poly([(x - 1.6, y + 1), (x + 1.8, y + 1), (x + 1, y - l)]), "bone", flat=4, shadow=0); c.line([(x, y), (x + .6, y - l + 2)], "bone", 5)
    c.part(blob([(8, 30), (12, 20), (26, 16), (38, 24), (42, 36), (30, 31), (18, 31)]), R, amb=.1, tex=pebbles(.15, 5), con=1.1)
    for x, y, l in ((11, 30, 9), (18, 31, 11), (25, 31, 8), (32, 32, 9)):
        c.part(poly([(x - 1.6, y - 1), (x + 1.8, y - 1), (x + .4, y + l)]), "bone", flat=4, shadow=0); c.line([(x, y), (x + .4, y + l - 2)], "bone", 5)
    # eye: milky, tiny pupil
    c.part(ell(27, 20, 6, 5.6), "teal", lo=2, amb=.15)
    if p.blink:
        c.line([(22, 20), (32, 20)], "night", 0, w=2)
    else:
        c.stamp(25, 18, ["kk.", "kkw", ".k."]); c.line([(21, 15), (27, 16), (33, 18)], "night", 0, w=2)
    # fin
    c.part(blob([(42, 34), (54, 32 + w), (58, 42 + w, 1), (52, 41 + w), (50, 47 + w, 1), (42, 42)]), "violet", tex=bark(.2, 3), con=1.1)
    # lure
    lx, ly = 5 + w * 1.5 - p.hit * 4, 9 + p.q - p.wind * 3
    c.line([(29, 9), (24, 1), (14, 0), (lx, ly - 4)], "violet", 4, smooth=True, w=2)
    c.part(ell(lx, ly, 5, 5), "teal", lo=3, amb=.2, fixed=True)
    c.part(ell(lx - .6, ly - .6, 3, 3), "gold", flat=5, line=None, shadow=0, fixed=True)
    for a, b_ in ((-8, 0), (8, -1), (0, -8), (-6, 6), (6, 6)):
        c.px(lx + a, ly + b_, "teal", 5)


@creature("sea_spider", 84, 56, group=G, lunge=7, lean=.03)
def sea_spider(c, p):
    R = "red"
    w = p.s
    L = [(40, 58, 78, 8, .0), (44, 64, 83, 4, 1), (36, 26, 14, 4, 1), (32, 18, 3, 9, 0)]
    for k, (x, kx, fx, ky, o) in enumerate(L):
        a = -.3
        d = (w if o else -w) - (p.hit * 6 if kx < 40 else 0)
        c.part(limb([(x + 4, 32, 2.4), (kx + 3, ky + 5 + d * .8, 2), (fx + 3, 53, 1)], smooth=False), R, amb=a)
        c.part(ell(kx + 3, ky + 5 + d * .8, 2.6), "pink", amb=a)
    b = c.part(limb([(30, 32, 6), (42, 31, 6.6), (54, 33, 5), (62, 33, 2.6)]), R, tex=pebbles(.2, 5))
    for x in (36, 44, 52):
        c.line([(x, 25), (x + 1, 37)], R, 1, over=True)
        spikes(c, [(x, 26, 6, -80)], "pink", w=4)
    c.part(blob([(38, 27), (43, 18), (50, 22), (52, 28)]), "bone", tex=pebbles(.2)); c.stamp(43, 21, ["k.k", "..."])       # barnacle eyes hill
    # head tube
    c.part(limb([(28, 31, 6), (20, 33, 4.6), (12, 38 - p.hit * 4, 3.4)]), R)
    c.part(ell(10, 39 - p.hit * 4, 2.6 + p.mouth, 3 + p.mouth), "pink", con=1.2); c.stamp(9, 38 - p.hit * 4, ["kk", "kk"])
    c.part(ell(25, 23, 5, 5), R)
    if p.blink:
        c.stamp(20, 23, ["kkkkkkkk"])
    else:
        for x, y in ((20, 20), (25, 19), (21, 24), (27, 24)):
            c.stamp(x, y, ["oO", "ko"] if y > 21 else ["oOe", "okO", ".o."])
    for k, (x, kx, fx, ky, o) in enumerate(L):
        d = (-w if o else w) - (p.hit * 10 + p.wind * 4 if kx < 20 else 0)
        fy = 54.4 - (p.hit * 16 + p.wind * 12 if kx < 20 else 0)
        c.part(limb([(x, 34, 2.8), (kx - 2, ky + 11 + d, 2.4), (fx - 2 - (p.hit * 6 if kx < 20 else 0), fy, 1.1)], smooth=False), R, amb=.05)
        c.part(ell(kx - 2, ky + 11 + d, 3), "pink")
        c.line([(kx - 2 + (fx - kx) * .3, ky + 11 + d + (fy - ky - 11) * .3), (kx + (fx - kx) * .3, ky + 11 + d + (fy - ky - 11) * .3)], "bone", 4, over=True)


@creature("pack_wolf", 80, 60, group=G, lunge=10, lean=.05)
def pack_wolf(c, p):
    R = "steel"
    T = fur(.22, 2, 2, 5, 5)
    w = p.s
    c.part(blob([(60, 26), (70, 20 + w), (79, 24 + w * 2, 1), (76, 34 + w), (64, 38)]), R, tex=T, tuft=3, tdir=(1, 2))
    for x in (60, 28):
        leg(c, [(x, 36, 5.4), (x + 3, 47, 3), (x - 1, 55, 2.4)], R, foot=(x - 1, 57.4, 4, 2), claws=2, amb=-.35)
    b = c.part(blob([(22, 30), (32, 18), (48, 20), (62, 21), (70, 30), (66, 40), (50, 40), (36, 46), (24, 42)]), R, tex=T, tuft=3, tdir=(2, 1))
    c.mark(blob([(26, 40), (46, 38), (64, 38), (50, 48), (30, 52)]), "bone", within=b)
    leg(c, [(64, 33, 7), (68, 45, 3.8), (64, 54, 2.8)], R, foot=(64, 57, 5.4, 2.4), claws=3, tex=T)
    leg(c, [(33, 36, 6.4), (31 - p.hit * 5, 48, 3.8), (30 - p.hit * 9, 55 - p.hit * 4, 3)], R, foot=(30 - p.hit * 9, 57 - p.hit * 4, 6, 2.4), claws=3, tex=T)
    # mane
    c.part(blob([(16, 26), (22, 12), (36, 8), (50, 18), (48, 32), (38, 42), (26, 44), (20, 38)]), R, tex=T, tuft=5, tdir=(2, 2), amb=.06)
    c.part(blob([(18, 32), (28, 30), (32, 40), (26, 47)]), "bone", tex=T, tuft=3, tdir=(0, 2), line=None)
    with c.at(dy=p.b * .6, rot=-p.hit * 4, cx=28, cy=24):
        c.part(blob([(22, 12), (24, 0, 1), (31, 8), (31, 16)]), R, amb=-.15)
        with c.at(rot=-p.mouth * 20 - 6, cx=22, cy=28):
            c.part(blob([(24, 26), (12, 30), (4, 30), (5, 33), (16, 35), (25, 33)]), "bone", amb=-.12)
            c.part(blob([(23, 27), (7, 30), (8, 32), (21, 31)]), "pink", hi=3, line=None, shadow=0)
            teeth(c, [(6, 30), (14, 30)], 4, 2, up=True)
        c.part(blob([(1, 24), (5, 20), (14, 18), (18, 12), (28, 10), (36, 20), (32, 30), (22, 31), (12, 29), (3, 29)]), R, tex=T, tuft=2, tdir=(2, 1))
        c.part(blob([(2, 25), (12, 23), (22, 27), (24, 33, 1), (14, 30), (4, 29)]), "bone", line=None, shadow=0)
        c.part(blob([(28, 13), (33, -1, 1), (39, 10), (37, 19)]), R, tex=T); c.part(blob([(31, 13), (33, 4, 1), (36, 11), (35, 17)]), "violet", hi=3, line=None, shadow=0)
        c.stamp(0, 21, [".kkk", "kKkk", ".kk."])
        teeth(c, [(4, 29), (16, 30)], 4, 3, big=(0,))
        c.line([(9, 21), (13, 20)], R, 1); c.line([(8, 25), (12, 24)], "bone", 2)
        if p.blink:
            eye(c, 17, 17, size=5, blink=True)
        else:
            c.stamp(15, 16, ["kkk....", ".kkkkk.", ".CCukk.", ".CkUk..", "..kk..."])
        c.mark(blob([(16, 10), (24, 9), (22, 15), (15, 17)]), None, d=-1)
    # frost crust on back
    for x, y, a, l in ((46, 17, -70, 9), (52, 18, -60, 11), (58, 20, -50, 8)):
        crystal(c, x, y + 2, l, a, 5)


@creature("ice_wisp", 48, 60, group=G, fly=True, shade=0, lunge=9)
def ice_wisp(c, p):
    w = p.s
    q = p.q
    # trailing tatters
    for k, (x, l) in enumerate(((13, 12), (20, 18), (28, 15), (35, 10))):
        o = math.sin((p.i + k) * math.pi / 2) * 2
        c.part(blob([(x - 5, 34, 1), (x + 5, 34, 1), (x + 3 + o, 38 + l * .6), (x + o * 2 + 3, 38 + l, 1), (x - 3 + o, 38 + l * .6)]), "blue", lo=2, amb=.05 - k * .03)
    c.part(blob([(4, 26), (8, 13), (18, 6), (26, 3), (33, -4 + w, 1), (35, 6), (42, 14), (44, 28), (36, 40), (24, 43), (11, 39)]), "blue", lo=2, con=.9, amb=.1)
    c.part(blob([(8, 28), (12, 16), (24, 11), (36, 18), (37, 30), (28, 38), (14, 36)]), "teal", lo=4, line=None, shadow=0, amb=.2)
    # face: hollow mask
    c.part(blob([(9, 24), (15, 17), (28, 18), (31, 26), (27, 35), (15, 35)]), "bone", con=.8, amb=.15)
    if p.blink:
        c.stamp(12, 25, ["nnnnn...nnnnn"])
    else:
        c.stamp(11, 22, ["nnn.....nnn..", "nnnnn..nnnnnn", "nnunn..nnunnn", "nnUnn..nnUnn.", ".nnn....nnn.."])
    c.part(ell(20, 32, 2.4, 1.4 + p.mouth * 2.4), "blue", lo=0, hi=1, line=None, shadow=0)
    c.line([(26, 18), (24, 21), (26, 23)], "steel", 2)
    # orbiting shards
    for k in range(4):
        a = (p.i * 22 + k * 90) if p.anim == "idle" else k * 90 + p.hit * 40
        t = math.radians(a)
        x, y = 23 + math.cos(t) * (25 - p.wind * 8) - p.hit * 6, 50 + math.sin(t) * 5 - abs(math.cos(t)) * 14
        crystal(c, x, y + 4, 9, -100 + (180 if False else 0), 5)
    # little claws
    for s, x in ((-1, 6), (1, 40)):
        c.part(limb([(x, 32, 2.6), (x + s * 4 - p.hit * 6, 36 - p.hit * 6 + w * s, 2), (x + s * 3 - 3 - p.hit * 8, 40 - p.hit * 8, 1)]), "blue", lo=3)


@creature("walrus_warlord", 104, 92, group=G, lunge=9, lean=.05)
def walrus(c, p):
    R = "clay"
    w = p.s
    # banner on back
    c.part(limb([(78, 60, 1.6), (84, 4, 1.6)], smooth=False), "fur")
    c.part(blob([(84, 6, 1), (99, 8 + w, 1), (96, 20 + w), (101, 32 + w, 1), (92, 28), (83, 33, 1)]), "blue", con=1.1); c.stamp(88, 14 + w * .5, ["W.W", "WWW", ".W.", "W.W"])
    # tail
    c.part(blob([(76, 82), (90, 80), (102, 72 + w, 1), (99, 83), (104, 90, 1), (84, 91)]), R, amb=-.2)
    b = c.part(blob([(26, 50), (38, 28), (58, 24), (76, 40), (88, 66), (86, 86), (66, 91.5), (30, 91.5), (20, 78)]), R, tex=[bark(.08, 6), grain(.1, 5)])
    for q in ([(50, 86), (64, 84), (80, 78)], [(56, 80), (68, 76), (78, 70)]):
        c.line(q, R, 1, smooth=True, over=True)
    # fur mantle & armour
    c.part(blob([(28, 44), (40, 30), (60, 26), (80, 42), (82, 54), (70, 50), (56, 54), (40, 56), (28, 54)]), "steel", tex=fur(.24, 1, 2, 5, 5), tuft=5, tdir=(0, 2))
    c.part(limb([(30, 72, 3), (50, 77, 3.4), (74, 70, 3), (84, 62, 2.6)]), "fur"); c.part(blob([(38, 70), (48, 70), (50, 82), (43, 86), (36, 81)]), "gold", con=1.2)
    c.stamp(40, 74, ["kk.kk", "kk.kk", ".....", ".kkk."])
    # far tusk etc: head
    with c.at(dy=p.b * .8, rot=-p.hit * 7 + p.wind * 6, cx=42, cy=40):
        c.part(blob([(20, 36), (24, 18), (38, 11), (54, 18), (58, 34), (48, 48), (28, 48)]), R)
        # spiked helm
        c.part(blob([(20, 25, 1), (24, 12), (38, 5), (54, 12), (60, 28, 1), (48, 22), (34, 20)]), "steel", con=1.2)
        c.part(limb([(19, 25, 2), (34, 20.5, 2.2), (48, 23, 2.2), (60, 30, 2)]), "gold", con=1.1)
        for x, y, l, a in ((26, 11, 9, -112), (38, 6, 13, -88), (50, 10, 9, -62)):
            spikes(c, [(x, y + 1, l, a)], "bone", w=6, con=1.2)
        # eyes
        if p.blink:
            c.stamp(26, 28, ["kkkkk", ]); c.stamp(37, 28, ["kkkkk"])
        else:
            c.stamp(25, 26, ["kkk....", "kkkkkk.", ".wwokk.", "..kkk.."]); c.stamp(37, 26, ["...kkkk", ".kkkkkk", ".kowwk.", "..kkk.."])
        c.line([(46, 22), (50, 30), (47, 38)], "pink", 4)
        # open mouth beneath muzzle
        c.part(blob([(24, 42), (42, 42), (38, 48 + p.mouth * 6), (28, 48 + p.mouth * 6)]), "pink", hi=2, lo=0)
        # tusks
        for x, a in ((40, -.1), (24, .05)):
            c.part(blob([(x - 3, 40), (x + 4, 40), (x + 3, 56), (x - 3, 68, 1), (x - 3, 54)]), "bone", con=1.15, amb=a)
            c.line([(x - 2, 47), (x + 3, 48)], "gold", 3, w=2)
        # jowls
        c.part(ell(40, 38, 9, 7), "gold", amb=.0, con=.9); c.part(ell(25, 38, 9, 7), "gold", amb=.08, con=.9)
        c.stamp(28, 30, ["kkkkkk", "kKkkkk", ".kkkk."])
        for x, y in ((20, 38), (23, 41), (26, 38), (29, 41), (37, 38), (40, 41), (43, 38), (45, 41)):
            c.px(x, y, "gold", 1)
        for q in ([(19, 40), (13, 44), (12, 52)], [(22, 43), (18, 49), (19, 56)], [(44, 43), (50, 48), (50, 56)], [(47, 40), (54, 44), (56, 51)]):
            c.line(q, "bone", 4, smooth=True); c.px(*q[2], "bone", 3)
    # war hammer: rests on the ice, swings overhead, slams
    th = p.wind * 128 + p.hit * 34
    hx, hy = 26 - p.hit * 10 + p.wind * 10, 66 - p.wind * 22 - p.hit * 4
    with c.at(rot=th, cx=26, cy=66, dx=hx - 26, dy=hy - 66):
        c.part(limb([(33, 50, 1.9), (10, 84, 1.9)], smooth=False), "fur", tex=bark(.2, 3))
        with c.at(rot=34, cx=10, cy=80):
            c.part(poly([(-6, 72), (24, 72), (28, 77), (28, 86), (24, 90), (-6, 90), (-10, 86), (-10, 77)]), "blue", lo=2, tex=rock(9, .5, .2, 4), amb=.12)
            c.part(rect(5, 71, 9, 20), "stone", amb=.1)
    c.part(limb([(66, 54, 10), (50, 68 - p.wind * 6, 8.4), (hx + 6, hy + 2, 6)]), R, amb=.04)
    c.part(ell(hx + 1, hy, 6.4, 5.4), R, amb=.08)
    for k in range(3):
        c.line([(hx - 4 + k * 4, hy + 1), (hx - 5 + k * 4, hy + 4)], R, 1)


@creature("frost_giant_crab", 116, 84, group=G, lunge=8, lean=.03)
def giant_crab(c, p):
    R = "blue"
    w = p.s
    for k, (x, kx, ky, fx) in enumerate(((78, 98, 34, 110), (74, 92, 44, 100), (40, 22, 40, 14), (46, 28, 48, 26))):
        d = w if k % 2 else -w
        c.part(limb([(x, 58, 5), (kx, ky + d, 4), (fx, 82, 1.8)], smooth=False), R, amb=-.25)
    # far claw
    c.part(limb([(82, 54, 5), (98, 44, 5), (100, 32 + w, 5)]), R, amb=-.1)
    c.part(blob([(92, 32 + w), (92, 18 + w), (100, 6 + w, 1), (102, 16 + w), (108, 8 + w, 1), (112, 22 + w), (108, 34 + w)]), R, tex=pebbles(.15, 5), amb=-.06)
    # iceberg shell
    c.part(poly([(32, 44), (38, 22), (50, 10), (58, 14), (68, 2), (80, 16), (86, 30), (92, 46)]), "steel", tex=rock(13, .5, .18, 5), amb=.14)
    for x, y, a, l in ((46, 18, -105, 17), (60, 14, -92, 14), (76, 13, -68, 18), (86, 28, -45, 15)):
        crystal(c, x, y + 3, l, a, 8)
    b = c.part(blob([(26, 56), (32, 42), (60, 36), (88, 42), (96, 56), (84, 72), (60, 77), (38, 72)]), R, tex=pebbles(.16, 6))
    c.mark(blob([(24, 62), (60, 66), (98, 60), (84, 80), (36, 80)]), "steel", within=b)
    icicles(c, ((40, 74, 7), (50, 76, 6), (62, 77, 8), (74, 75, 6), (84, 71, 7)), "blue")
    for x in (36, 48, 60, 72, 84):
        spikes(c, [(x, 42 - (12 - abs(x - 60)) * .3, 7, -90 + (x - 60) * .5)], "steel", w=6)
    # eyes on stalks
    for x, a in ((56, -.05), (42, .05)):
        y = 34 - p.b - (x == 42) * 2
        c.part(limb([(x + 1, 50, 2.8), (x, y + 3, 2.4)], smooth=False), R, amb=a)
        c.part(ell(x, y, 5.6, 5.4), "ember", amb=.12)
        if p.blink:
            c.line([(x - 5, y), (x + 4, y)], R, 0, w=2)
        else:
            c.stamp(x - 4, y - 3, ["kk.....", ".kkkk..", "..kkkk.", "..kk..."])
    # maw
    c.part(blob([(38, 58), (62, 58), (58, 68 + p.mouth * 4), (42, 68 + p.mouth * 4)]), "stone", lo=0, hi=1)
    for x in (40, 46, 52, 58):
        c.part(blob([(x - 2, 57), (x + 3, 57), (x + 1, 66 + p.mouth * 2, 1)]), "steel", amb=.1, line=None)
    # near legs
    for k, (x, kx, ky, fx) in enumerate(((80, 96, 52, 92), (38, 30, 58, 38))):
        c.part(limb([(x, 64, 5.4), (kx, ky + (w if k else -w), 4.4), (fx, 82.4, 2)], smooth=False), R, amb=.04)
    # near claw: colossal ice pincer
    ox, oy = -p.hit * 10 + p.wind * 7, -p.wind * 12 + p.hit * 4 - p.b
    c.part(limb([(36, 60, 6), (26 + ox * .5, 64 + oy * .4, 6), (18 + ox, 56 + oy, 7)]), R)
    with c.at(dx=ox, dy=oy):
        with c.at(rot=p.mouth * 20 - 4, cx=20, cy=46):
            c.part(blob([(8, 50), (0, 40), (-5, 22, 1), (6, 26), (12, 34), (18, 44)]), R, tex=pebbles(.15, 5), amb=-.08)
            c.stamp(3, 30, ["w.", "ww", ".."]); c.stamp(7, 35, ["w.", "ww"])
        c.part(blob([(8, 58), (6, 46), (14, 34), (16, 20), (8, 8, 1), (24, 12), (35, 28), (36, 48), (26, 60)]), R, tex=pebbles(.16, 6), con=1.1, amb=.04)
        for y in (18, 24, 30):
            c.stamp(15, y, ["w..", "wwW"])
        for x, y, a in ((30, 20, -40), (35, 30, -15)):
            crystal(c, x, y, 9, a, 5)


@creature("penguin_pope", 92, 100, group=G, lunge=6, lean=.05)
def penguin_pope(c, p):
    w = p.s
    # throne-like halo of ice
    for k in range(9):
        a = -180 + k * 22.5
        t = math.radians(a)
        crystal(c, 52 + math.cos(t) * 22, 44 + math.sin(t) * 22, 13 + (k % 2) * 6 + p.cast, a, 7, "blue")
    # cope
    c.part(blob([(22, 96), (24, 60), (34, 42), (56, 38), (72, 50), (82, 80), (90, 99, 1), (22, 99, 1)]), "violet", con=1.15, tex=bark(.12, 6))
    c.part(blob([(22, 62), (32, 48), (46, 46), (54, 66), (54, 98), (22, 98)]), "bone", tex=bark(.08, 6))
    c.part(blob([(34, 50), (42, 48), (45, 98), (36, 98)]), "gold", con=1.1)
    for y in (58, 70, 82):
        c.part(blob([(37, y), (40, y - 4, 1), (43, y), (40, y + 5, 1)]), "blue", lo=3)
    c.part(blob([(20, 93), (56, 92), (90, 95), (91, 99.5), (20, 99.5)]), "gold", line=None, con=1.1)
    for x in range(26, 88, 8):
        c.stamp(x, 95, ["v", "v"])
    c.part(limb([(56, 46, 2), (57, 70, 2.2), (58, 92, 2.2)]), "gold", con=1.1)
    # the Cold Egg cradled
    ey = 66 - p.b * 1.2 - p.cast * 6
    # crozier (far hand)
    dx = -p.hit * 8 + p.wind * 3
    with c.at(dx=dx, dy=-p.wind * 5, rot=-p.hit * 16, cx=13, cy=70):
        c.part(limb([(13, 98, 1.6), (13, 30, 1.6)], smooth=False), "gold")
        c.part(limb([(13, 30, 2), (12, 18, 2.2), (4, 14, 2.2), (0, 21, 2), (6, 25, 1.6)]), "gold", con=1.2)
        glow_dot(c, 6, 20, "blue", 2)
    c.part(limb([(28, 58, 5), (20 + dx * .5, 64, 4.4), (14 + dx, 60 - p.wind * 5, 3)]), "ash", amb=.05)
    # head
    with c.at(dy=p.b * .8, rot=-p.hit * 6, cx=42, cy=40):
        c.part(blob([(24, 34), (30, 22), (44, 20), (56, 28), (56, 42), (44, 50), (28, 46)]), "ash", amb=.0)
        c.part(blob([(44, 30), (54, 30), (55, 42), (46, 48), (42, 40)]), "gold", line=None, shadow=0, con=1.1)
        c.part(blob([(24, 35), (30, 28), (38, 30), (38, 40), (28, 45)]), "bone", line=None, shadow=0)
        with c.at(rot=-p.mouth * 22 - 2, cx=28, cy=38):
            c.part(blob([(30, 37), (14, 41), (17, 44), (30, 42)]), "stone")
        c.part(blob([(30, 31), (20, 32), (7, 42, 1), (18, 39), (30, 39)]), "stone", amb=.1, con=1.1)
        c.line([(27, 36), (15, 39)], "ember", 3)
        if p.blink:
            c.stamp(31, 33, ["kkkkkk"])
        else:
            c.stamp(29, 30, ["kkkkkk..", ".kkkkkkk", ".UUUkkk.", ".UCUk...", "..kk...."])
        # mitre
        c.part(blob([(24, 26, 1), (24, 10), (36, -8, 1), (52, 6), (57, 27, 1), (40, 21)]), "bone", con=1.05)
        c.part(blob([(34, 22), (34, 0), (37, -6), (41, 0), (42, 22)]), "gold", con=1.1, line=None)
        c.part(blob([(23, 27), (40, 20), (58, 27), (57, 32), (40, 25), (24, 31)]), "gold", con=1.1)
        c.part(blob([(38, 2), (42, 8), (38, 15), (34, 8)]), "blue", lo=3, amb=.1)
        c.stamp(27, 14, ["v", "v"]); c.stamp(48, 13, ["v", "v"])
        c.part(blob([(54, 28), (59, 28), (64, 46 + w, 1), (58, 44 + w)]), "gold", con=1.1)
    # egg in near flipper
    c.part(limb([(60, 58, 7), (58, 72, 6), (46, 77 - p.cast * 5, 4)]), "ash", amb=.08)
    c.part(ell(41, ey + 1, 8.4, 10.6), "blue", lo=3, amb=.15, con=1.1)
    c.line([(38, ey - 6), (41, ey - 2), (38, ey + 2), (42, ey + 6)], "blue", 1)
    c.line([(41, ey - 2), (45, ey - 1)], "blue", 1)
    c.stamp(35, ey - 5, [".ww", "ww.", "w.."])
    c.part(limb([(50, 78 - p.cast * 5, 3.6), (40, 79 - p.cast * 5, 3), (34, 76 - p.cast * 5, 2)]), "ash", amb=.1)
    for k in range(5):
        o = (p.i + k) % 4
        c.stamp(30 + k * 6, ey - 13 - o * 2 - (k % 2) * 3, ["C"] if k % 2 else ["U"])


@creature("drowned_knight", 88, 92, group=G, lunge=9, lean=.06)
def drowned_knight(c, p):
    R = "teal"
    w = p.s
    # tattered cape
    c.part(blob([(40, 32), (60, 34), (74, 54), (82 + w, 76, 1), (74, 74), (74 + w, 88, 1), (64, 82), (58, 91, 1), (44, 80)]), "night", con=1.2, tex=bark(.2, 4), amb=.05)
    # tail
    c.part(blob([(58, 84), (70, 82), (84, 74 + w, 1), (80, 84), (87, 91, 1), (66, 91)]), R, amb=-.2)
    b = c.part(blob([(24, 48), (36, 34), (54, 38), (64, 58), (68, 82), (58, 91.5), (30, 91.5), (20, 78)]), R, amb=-.05, tex=grain(.14, 4))
    # rusted cuirass
    c.part(blob([(22, 50), (32, 38), (50, 38), (60, 52), (60, 70), (44, 74), (24, 70)]), "steel", con=1.15, amb=-.08, tex=grain(.18, 4, 5))
    c.speckle((c.ramp == RID["steel"]), "clay", .7, 5, 6)
    c.line([(38, 40), (37, 56), (38, 72)], "steel", 0); c.line([(37, 40), (36, 56), (37, 72)], "steel", 5)
    c.line([(24, 58), (36, 60), (58, 57)], "steel", 1)
    # hole with ribs + glow
    c.part(blob([(44, 54), (52, 52), (56, 60), (50, 67), (43, 63)]), "night", lo=0, hi=1)
    for y in (56, 60, 64):
        c.line([(45, y), (54, y - 1)], "bone", 3)
    # kelp & barnacles
    for q, l in (([(30, 72), (28, 80), (31, 88)], 3), ([(46, 74), (49, 82), (46, 90)], 3), ([(56, 70), (60, 78), (58, 86)], 2)):
        c.part(limb([(x, y, 1.6) for x, y in q]), "moss", line="sel")
    for x, y in ((26, 47), (54, 45), (58, 49), (30, 67)):
        c.part(ell(x, y, 2.4, 2.2), "bone", line="sel"); c.px(x, y, "stone", 0)
    # far arm with shield-anchor
    # sword arm geometry
    th = p.wind * 40 - p.hit * 62
    hx, hy = 16 - p.hit * 8 + p.wind * 6, 60 - p.wind * 16 - p.hit * 2
    # head
    with c.at(dy=p.b * .8, rot=-p.hit * 5 + w * .8, cx=40, cy=36):
        c.part(blob([(20, 30), (24, 16), (38, 10), (52, 18), (54, 32), (44, 42), (28, 42)]), R, amb=-.12)
        c.part(blob([(17, 34), (24, 30), (34, 34), (32, 42), (20, 41)]), "bone", amb=-.12)
        c.stamp(17, 29, ["kkkk", ".kk."])
        teeth(c, [(20, 38), (31, 38)], 3, 2); c.line([(19, 37), (32, 37)], R, 0)
        # helm: great-helm half eaten by rust
        c.part(blob([(18, 27, 1), (20, 12), (32, 4), (46, 6), (56, 18), (58, 40), (50, 45, 1), (45, 32), (36, 27)]), "steel", con=1.2, amb=-.05, tex=grain(.15, 4, 3))
        c.speckle((c.ramp == RID["steel"]) & (c.Y < c.pt(0, 46)[1]), "clay", .7, 5, 9)
        c.part(blob([(21, 22), (28, 19), (40, 21), (41, 27), (30, 26), (21, 28)]), "night", lo=0, hi=1)
        if p.blink:
            c.stamp(25, 24, ["ttttt"])
        else:
            c.stamp(23, 22, ["tt......", "tCCtt.CC", ".tCCt.Ct", "...t...."])
        c.line([(33, 5), (31, 12), (32, 19)], "steel", 5)
        # broken plume = coral
        for q in ([(40, 6), (44, -4), (41, -10)], [(44, -2), (50, -7)], [(46, 7), (54, 0), (56, -7)], [(54, 0), (61, -1)], [(51, 11), (60, 8), (64, 3)]):
            c.part(limb([(x, y, 1.9 - k * .5) for k, (x, y) in enumerate(q)], smooth=False), "pink", con=1.2)
    # sword: huge corroded blade
    with c.at(rot=th - 16, cx=16, cy=60, dx=hx - 16, dy=hy - 60):
        c.part(poly([(12, 56), (11, 18), (15, 6), (21, 16), (20, 56)]), "steel", amb=.05, con=.9, tex=grain(.15, 4, 8))
        c.speckle(poly([(12, 56), (11, 18), (15, 6), (21, 16), (20, 56)]).fn(c)[0], "clay", .66, 5, 2)
        c.line([(14, 12), (15, 54)], "steel", 5)
        c.stamp(20, 24, ["..", "."]); c.part(limb([(7, 57, 2), (25, 57, 2)], smooth=False), "gold", con=1.2)
        c.part(limb([(16, 58, 1.8), (16, 68, 1.8)], smooth=False), "fur"); c.part(ell(16, 70, 2.8), "gold")
    c.part(limb([(50, 48, 7), (36, 60 - p.wind * 6, 6), (hx + 2, hy + 2, 4.6)]), R, amb=.02, tex=grain(.12, 4))
    c.part(blob([(42, 42), (52, 36), (61, 42), (60, 54), (48, 56)]), "steel", con=1.2, tex=grain(.15, 4)); c.line([(44, 47), (58, 46)], "steel", 1)
    for k, (x, y) in enumerate(((10, 30), (70, 20), (76, 44), (4, 48))):
        o = (p.i + k) % 4
        c.stamp(x, y - o * 2, [".U.", "U.U", ".U."] if k % 2 else ["CU", "UU"])


@creature("leviathan", 176, 124, group=G, lunge=14, lean=.05)
def leviathan(c, p):
    """Mosasaur breaching through the ice shelf."""
    R = "blue"
    T = scales(.16, 5, 4)
    w = p.s
    # tail coil behind
    c.part(limb([(122, 118, 13), (146, 92, 11), (162, 66, 7), (158, 44 + w, 4)]), R, tex=T, amb=-.12)
    c.part(blob([(158, 46 + w), (148, 34 + w), (152, 22 + w * 1.5, 1), (162, 32 + w), (174, 16 + w * 1.5, 1), (172, 38 + w), (164, 50 + w)]), "teal", con=1.1, tex=bark(.18, 4))
    # serpentine body
    body = c.part(limb([(116, 128, 26), (118, 96, 27), (104, 68, 24), (84, 50, 19), (70, 42, 16)]), R, tex=T)
    c.mark(limb([(94, 130, 15), (96, 100, 13), (84, 76, 11), (68, 60, 9), (58, 50, 8)]), "steel", within=body)
    for k in range(9):
        y = 62 + k * 7
        x = 74 + k * 3.2 - max(0, k - 5) * 2
        c.line([(x - 6, y), (x + 6, y + 3), (x + 14, y + 1)], "steel", 2, over=True, smooth=True)
    # stripes
    for x, y, a in ((112, 58, 30), (126, 72, 20), (136, 88, 5), (138, 104, -5)):
        c.mark(ell(x, y, 12, 2.6, a), None, d=-1, within=body)
    # dorsal sail spines
    for k in range(9):
        t = k / 8
        x, y = 84 + 58 * t, 28 + 74 * t ** 1.5
        l = 20 * math.sin(math.pi * (.2 + .7 * t))
        a = -62 + 50 * t + w * 2 * (k % 2 * 2 - 1)
        spikes(c, [(x, y + 2, l, a)], "teal", w=10, con=1.1, tex=bark(.15, 4))
    # flippers
    fl = p.hit * 24 - p.wind * 18 + w * 3
    with c.at(rot=fl, cx=126, cy=98):
        c.part(blob([(120, 90), (138, 92), (158, 104), (170, 118, 1), (150, 116), (130, 110)]), R, amb=-.05, con=1.1); c.line([(134, 98), (152, 106), (162, 113)], R, 1); c.line([(130, 102), (146, 111)], R, 1)
    with c.at(rot=-fl, cx=86, cy=92):
        c.part(blob([(96, 80), (80, 84), (56, 100), (42, 118, 1), (66, 114), (88, 106), (100, 98)]), R, amb=.06, con=1.1)
        for q in ([(86, 90), (66, 102), (54, 112)], [(88, 95), (74, 106), (66, 111)], [(82, 87), (62, 98), (50, 110)]):
            c.line(q, R, 1)
    # head
    with c.at(dy=p.b * 1.2 + p.hit * 6 - p.wind * 4, rot=-p.hit * 8 + p.wind * 10, cx=74, cy=44):
        with c.at(rot=-p.mouth * 20 - 8, cx=66, cy=52):
            c.part(blob([(74, 48), (48, 54), (20, 56), (5, 54), (4, 60), (14, 66), (44, 69), (70, 66)]), R, tex=T, amb=-.12)
            c.mark(blob([(0, 60), (30, 62), (74, 62), (70, 74), (0, 74)]), "steel")
            c.part(blob([(70, 50), (12, 55), (14, 58), (66, 59)]), "pink", hi=3, line=None, shadow=0)
            c.part(blob([(60, 54), (36, 54), (24, 51), (34, 57), (58, 58)]), "pink", hi=4, amb=.1)
            teeth(c, [(8, 54), (56, 52)], 7, 5, up=True, big=(0, 2, 4))
        c.part(blob([(2, 44), (6, 36), (22, 32), (40, 28), (54, 16), (72, 16), (88, 30), (88, 50), (74, 58), (58, 52), (30, 52), (6, 52)]), R, tex=T, amb=.04)
        c.mark(blob([(0, 47), (30, 47), (58, 49), (52, 55), (0, 55)]), "steel")
        teeth(c, [(7, 51), (62, 52)], 7, 6, big=(1, 3, 5))
        c.stamp(8, 38, ["kkk", ".kk"]); c.line([(16, 44), (36, 42), (50, 40)], R, 1, smooth=True)
        c.part(blob([(40, 28), (52, 18), (70, 20), (68, 27), (54, 28)]), "teal", con=1.1, amb=.05)
        for x, y, l, a in ((60, 18, 12, -70), (68, 17, 15, -52), (76, 21, 15, -34), (83, 27, 12, -16)):
            spikes(c, [(x, y + 2, l, a)], "teal", w=8, con=1.1)
        if p.blink:
            eye(c, 49, 30, size=7, blink=True)
        else:
            c.stamp(47, 28, ["kkkkk.....", ".kkkkkkkk.", ".oeeekkkkk", ".oekkeokk.", ".ooekkeok.", "..ooeeok..", "...kkkk..."])
        c.part(ell(76, 40, 4, 6), "teal", con=1.1); c.line([(74, 38), (76, 42)], "teal", 1); c.line([(77, 37), (79, 42)], "teal", 1)
        c.line([(36, 34), (30, 40), (32, 46)], "pink", 4)
    # broken ice at the base
    for k, (x, l, a, ww) in enumerate(((52, 16, -112, 12), (68, 22, -98, 13), (152, 20, -62, 13), (140, 26, -78, 14), (164, 14, -48, 11), (40, 11, -130, 10))):
        crystal(c, x, 124, l, a, ww, "steel")
    c.part(blob([(34, 124, 1), (46, 116), (64, 119), (84, 113), (104, 118), (126, 114), (146, 118), (164, 116), (175, 124, 1)]), "steel", tex=rock(12, .4, .15, 3), amb=.22, line="sel")
    for k, (x, y) in enumerate(((36, 108), (60, 104), (160, 100), (112, 108))):
        o = (p.i + k) % 4
        c.stamp(x, y - [0, 3, 5, 4][o], ["C.", "CC"] if k % 2 else ["C"])


@creature("mammoth_queen", 168, 128, group=G, lunge=10, lean=.03)
def mammoth_queen(c, p):
    """Queen Under Ice."""
    R = "violet"
    T = bark(.3, 4, 2)
    w = p.s
    c.part(limb([(148, 54, 4), (158, 68 + w, 3), (160, 84 + w * 2, 3.4)]), R, tuft=4, tdir=(0, 2))
    for x in (130, 66):
        c.part(limb([(x, 84, 13), (x, 116, 10.5)], smooth=False), R, amb=-.35)
    b = c.part(blob([(54, 74), (62, 40), (84, 24), (112, 28), (140, 40), (154, 66), (148, 94), (116, 108), (74, 104)]), R, tex=T, tuft=9, tdir=(0, 1))
    for y0, pts in ((0, [(68, 74), (74, 92), (70, 108)]), (0, [(92, 70), (96, 92), (92, 112)]), (0, [(118, 72), (122, 94), (118, 112)]), (0, [(140, 66), (142, 86), (138, 104)])):
        c.line(pts, R, 1, smooth=True, over=True)
    for x in (138, 80):
        q = -p.hit * 6 if x == 80 else 0
        lift = p.hit * 4 if x == 80 else 0
        c.part(limb([(x, 86, 15), (x + q, 117 - lift, 12)], smooth=False), R, tex=T, tuft=4, tdir=(0, 1))
        for k in range(3):
            c.part(ell(x - 8 + k * 7 + q, 124.6 - lift, 3.4, 2.8), "bone", line="sel")
    # royal caparison (cloth) with gold trim
    cl = c.part(blob([(88, 28), (112, 26), (134, 36), (142, 52), (140, 82 + w, 1), (130, 76), (120, 86 + w, 1), (110, 77), (98, 86 + w, 1), (88, 74), (84, 48)]), "blue", con=1.1, tex=bark(.08, 6))
    c.line([(140, 80 + w), (130, 74), (120, 84 + w), (110, 75), (98, 84 + w), (89, 73)], "gold", 4, w=2)
    for x, y in ((100, 46), (118, 44), (130, 56), (108, 62), (122, 66)):
        c.stamp(x, y, ["..W..", "W.W.W", ".WWW.", "W.W.W", "..W.."])
    # ice palace on her back
    for x, y, a, l, ww in ((96, 28, -100, 24, 10), (108, 26, -91, 32, 12), (120, 29, -80, 26, 11), (131, 36, -66, 20, 10), (102, 28, -110, 14, 8), (126, 33, -58, 13, 8)):
        crystal(c, x, y + 4, l, a, ww)
    # head
    with c.at(dy=p.b * 1.2, rot=-p.hit * 8 + p.wind * 8, cx=64, cy=58):
        # far tusk
        c.part(limb([(44, 74, 6), (26, 90, 5.4), (4, 88, 4), (-6, 72, 1.6)]), "bone", amb=-.18, con=1.1)
        c.part(blob([(28, 62), (28, 36), (38, 16), (54, 10), (70, 20), (78, 46), (70, 70), (52, 82), (36, 76)]), R, tex=T, tuft=3, tdir=(0, 1), amb=.05)
        # trunk
        u = p.hit * 20 + p.wind * 6
        c.part(limb([(38, 60, 11), (30, 78, 9), (28 - u * .3, 98 - u * .4, 7), (18 - u * .7, 112 - u, 5.4), (8 - u * .8, 108 - u * 1.4, 3.8)]), R, amb=.04)
        for k in range(7):
            y = 70 + k * 6
            c.line([(23 - k * .3 - u * .04 * k, y - u * .05 * k), (30 - u * .04 * k, y + 2 - u * .05 * k), (36 - k * .8 - u * .04 * k, y - u * .05 * k)], R, 1, over=True, smooth=True)
        # near tusk, gold-banded, sweeping
        c.part(limb([(54, 74, 7.4), (38, 94, 6.8), (12, 100, 5), (-6, 86, 2)]), "bone", con=1.15, amb=.05)
        c.part(limb([(50, 79, 7.6), (46, 85, 7.4)], smooth=False), "gold", con=1.2)
        c.line([(36, 96), (38, 101)], "bone", 2); c.line([(26, 99), (27, 104)], "bone", 2)
        # ear
        c.part(blob([(66, 34), (82, 28), (94, 44 + w), (90, 66 + w), (78, 74 + w), (68, 60)]), R, tex=T, tuft=4, tdir=(0, 1), amb=.08)
        c.part(blob([(72, 40), (82, 38), (86, 50 + w), (80, 62 + w), (73, 54)]), "pink", hi=3, amb=-.12, line=None, shadow=0)
        c.part(ell(82, 74 + w, 2.6, 3.4), "gold", con=1.2)
        # fringe
        c.part(blob([(38, 26), (46, 12), (60, 12), (66, 26), (60, 34, 1), (56, 28), (50, 38, 1), (46, 29), (40, 36, 1)]), R, tex=T, amb=.1)
        # regal eye with ice-blue glow
        if p.blink:
            c.stamp(44, 44, ["kkkkkkkk", ".k.k.kk."])
        else:
            c.stamp(42, 40, ["kkkkk.....", ".kkkkkkk..", ".wUUUUkkkk", ".wUkkUuk..", "..UUUuk...", "...kkk...."])
        c.line([(46, 52), (48, 58)], "blue", 5); c.px(48, 60, "blue", 5)
        # crown of ice
        for x, y, l, a in ((40, 21, 18, -112), (48, 15, 24, -100), (57, 13, 28, -88), (66, 17, 22, -74), (73, 24, 16, -60)):
            crystal(c, x, y + 2, l, a, 9)
        c.part(limb([(35, 28, 2.8), (46, 17, 3.4), (60, 14.5, 3.4), (76, 30, 2.8)]), "gold", con=1.2)
        c.part(blob([(49, 16), (54, 10, 1), (59, 15), (54, 22, 1)]), "pink", con=1.3)
    icicles(c, ((64, 104, 10), (98, 106, 9), (110, 107, 11), (150, 92, 8)))


def _tentacle(c, pts, amb=0.0, R="pink", tip=True, suck=1):
    m = c.part(limb(pts, n=12), R, amb=amb, tex=grain(.12, 5))
    S = [np.array(q) for q in _curve(pts, 3.4)]
    for k in range(1, len(S) - 1):
        d = S[k + 1][:2] - S[k - 1][:2]
        n = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-6) * suck
        r = S[k][2]
        if r < 1.8:
            continue
        x, y = S[k][:2] + n * r * .62
        c.part(ell(x, y, max(1.2, r * .32), max(1.2, r * .3)), "bone", line=None, shadow=0, amb=amb + .05)
        if r > 5:
            c.px(x, y, "pink", 2)
    return m


def _curve(pts, step):
    from px import _spline
    n = 10
    V = _spline([q[:2] for q in pts], False, n)
    R = np.interp(np.arange(len(V)) / n, range(len(pts)), [q[2] for q in pts])
    out, acc = [], 0
    for k in range(1, len(V)):
        acc += np.hypot(*(V[k] - V[k - 1]))
        if acc >= step * max(.6, R[k] / 5):
            acc = 0
            out.append((V[k][0], V[k][1], R[k]))
    return out


@creature("kraken", 160, 128, group=G, lunge=6, lean=.03)
def kraken(c, p):
    w = p.s
    R = "pink"
    # rear tentacles
    _tentacle(c, [(104, 104, 10), (130, 96, 8), (142, 70, 6), (132, 48 + w * 2, 4), (142, 36 + w * 3, 1.4)], -.25, suck=-1)
    _tentacle(c, [(56, 104, 10), (32, 92, 8), (22, 66, 6), (32, 46 - w * 2, 4), (22, 34 - w * 3, 1.4)], -.25, suck=1)
    _tentacle(c, [(96, 110, 9), (138, 112, 8), (154, 98, 5), (150, 84 - w * 2, 1.6)], -.18, suck=-1)
    # mantle
    b = c.part(blob([(48, 84), (44, 52), (54, 22), (78, 4), (102, 16), (116, 48), (112, 84), (96, 106), (62, 106)]), R, tex=grain(.12, 8, 4), con=1.05)
    c.part(blob([(82, 2), (100, 0), (120, 12), (134, 30 + w * 1.5, 1), (116, 32), (104, 26), (98, 34)]), R, amb=-.12, con=1.1)
    c.part(blob([(84, 2), (62, 0), (40, 14), (26, 34 - w * 1.5, 1), (46, 34), (58, 26), (66, 34)]), R, amb=.03, con=1.1)
    c.part(blob([(64, 30), (70, 8), (81, -8, 1), (94, 8), (102, 30), (84, 40)]), R, tex=grain(.12, 8, 4), line=None, shadow=0)
    for q in ([(48, 20), (40, 29)], [(56, 16), (52, 27)], [(108, 16), (114, 27)], [(116, 18), (124, 28)]):
        c.line(q, R, 1)
    for x, y, r in ((76, 16, 5), (92, 24, 6), (70, 32, 5), (100, 42, 5), (84, 40, 4), (60, 42, 4), (104, 60, 4), (90, 54, 3), (64, 24, 3), (84, 10, 3)):
        c.mark(ell(x, y, r, r * .85), "violet", within=b); c.mark(ell(x, y, r * .5, r * .4), "pink", within=b)
    # barnacles, harpoon & old scars
    for x, y in ((108, 36), (104, 31), (110, 43), (56, 34)):
        c.part(ell(x, y, 3, 2.8), "bone"); c.px(x, y, "stone", 0); c.px(x - 1, y, "stone", 0)
    c.part(limb([(92, 14, 1.4), (110, -8, 1.2)], smooth=False), "fur"); c.part(limb([(108, -6, 2), (110, -9, 2)], smooth=False), "gold")
    c.line([(110, -6), (118, 2), (120, 12)], "gold", 2, smooth=True)
    # eyes - huge, asymmetrical, clever
    if p.blink:
        for x, y in ((62, 66), (98, 66)):
            c.part(ell(x, y, 12, 9), R, amb=-.1); c.line([(x - 10, y + 1), (x, y + 4), (x + 10, y + 1)], R, 0, w=2, smooth=True)
    else:
        for x, y, a in ((98, 66, 9), (62, 66, 11)):
            c.part(ell(x, y, a + 2, a), R, amb=-.18)
            c.part(ell(x, y, a, a - 2), "gold", con=1.1, amb=.12)
            c.part(blob([(x - a * .75 - p.hit, y - 1), (x - 1, y - 3), (x + a * .6, y - 1), (x + a * .55, y + 2), (x - 1, y + 1.5), (x - a * .7, y + 2)]), "stone", flat=0, line=None, shadow=0)
            c.stamp(x - 4, y - a + 4, ["www", "ww."])
        c.part(blob([(48, 56), (56, 53), (74, 61), (74, 65), (60, 60), (48, 62)]), R, amb=.1)
        c.part(blob([(112, 56), (104, 53), (86, 61), (86, 65), (100, 60), (112, 62)]), R, amb=-.02)
    # beak: a ring of dark lips around a parrot bill
    m = p.mouth * 5
    c.part(blob([(62, 90), (70, 82), (80, 80), (90, 82), (98, 90), (94, 106), (80, 112), (66, 106)]), "violet", lo=0, hi=2, tex=bark(.2, 3))
    c.part(blob([(68, 92), (80, 86), (92, 92), (88, 106), (72, 106)]), "night", lo=0, hi=0, line=None, shadow=0)
    c.part(blob([(69, 93 - m * .4), (80, 86 - m * .4), (91, 93 - m * .4), (86, 95 - m * .4), (80, 104 - m * .4, 1), (74, 95 - m * .4)]), "gold", amb=.0, con=1.3)
    c.part(blob([(72, 103 + m * .4), (76, 99 + m * .4), (80, 104 + m * .4), (84, 99 + m * .4), (88, 103 + m * .4), (84, 110 + m * .4), (76, 110 + m * .4)]), "gold", amb=-.15)
    # front tentacles
    h = p.hit
    _tentacle(c, [(94, 100, 10), (114, 112, 9), (136, 120, 7), (152, 114, 4), (154, 106 + w, 1.4)], .0, suck=-1)
    _tentacle(c, [(64, 100, 11), (44, 104, 9), (28 - h * 8, 90 - h * 10, 7), (14 - h * 14, 74 + h * 6 - p.wind * 10, 5), (18 - h * 24, 60 + h * 18 - p.wind * 12 + w * 2, 3.4), (26 - h * 32, 58 + h * 24 - p.wind * 12, 1.4)], .04, suck=1)
    _tentacle(c, [(72, 104, 10), (58, 118, 8), (34, 121, 6.4), (14, 117, 4), (8, 109 - w, 1.4)], .02, suck=1)
    _tentacle(c, [(84, 104, 9), (90, 118, 8), (106, 124, 5), (118, 118 + w, 1.6)], .02, suck=-1)
    # surf
    c.part(blob([(10, 128), (22, 122), (40, 125), (60, 121), (84, 125), (104, 121), (126, 125), (146, 121), (157, 128)]), "steel", lo=3, amb=.2, line=None, shadow=0)


@creature("kraken_arm", 60, 92, group=G, lunge=10, lean=.10)
def kraken_arm(c, p):
    w = p.s
    h, d = p.hit, p.wind
    _tentacle(c, [(38, 94, 11), (40, 72, 9.6), (34 + d * 6, 50, 8), (22 + d * 14 - h * 6, 34 + h * 8, 6.4), (24 + d * 16 - h * 18, 16 + h * 20 + w, 4.6), (38 + d * 4 - h * 38, 10 + h * 34 + w * 2, 3), (40 - h * 44 + d * 2, 20 + h * 32 + w * 2, 1.4)], 0, suck=1)
    for x, y in ((46, 66), (43, 80), (40, 52)):
        c.mark(ell(x, y, 2.6, 3), "violet"); c.mark(ell(x, y, 1, 1.4), "pink")
    c.line([(33, 71), (47, 67)], "gold", 3, w=2); c.line([(47, 69), (52, 78), (50, 86)], "gold", 2)      # snapped chain
    c.part(blob([(16, 92), (22, 86), (32, 89), (42, 85), (52, 88), (59, 92)]), "steel", lo=3, amb=.2, line="sel")
    for k, (x, y) in enumerate(((18, 82), (56, 80))):
        c.stamp(x, y - (p.i + k) % 4, ["C.", "CU"])
