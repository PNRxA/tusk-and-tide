"""Event scene illustrations, 240x135. Each scene is staged by hand over a painted backdrop."""
import json, math, random, sys, zlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from vec import Cv, tone, smooth, star_pts, sheet
from icons import Ic
from scenes import Sc, BG, BAYER
import motifs
from motifs import cloud
from content import load, ASSETS
from creatures import load as creatures
from creatures.base import PAD, REG, TOP, Pose, old, rec
from creatures.gang import *  # noqa: F401,F403
from creatures.heroes import bobble, buoy, colander, herring, lid, needle, pin, saucepan, wool
from creatures.heroes_small import cousin, fork, paper_hat, spoon, tin
from px import RID, Canvas, blob, bark, ell, fur, limb, poly, rect

W, H = 240, 135
SPR = ASSETS / "sprites"


class Ev(Sc):
    p, f, l, d, o, star = Ic.p, Ic.f, Ic.l, Ic.d, Ic.o, Ic.star

    def m(s, name, x, y, k=1., r=None, rot=0, flip=False, shadow=True, vfx=None):
        """Motif centred at x,y with contact shadow."""
        L = Cv(W, H, x, y, k, rot, flip); motifs.draw(L, name, r); s.at(0, 0)
        if shadow: s.ground(x, y + 18 * k, 17 * k)
        s.over(L); s.at(0, 0); return s

    def ground(s, x, y, r, a=95): return s.f(s.E(x, y, r, max(2, r * .17)), "night0", a)

    def spr(s, name, x, y, flip=False, alt=None, shadow=True, frame=0, tint=None, anim="idle", k=1):
        """Stand a game sprite with its feet at (x, y)."""
        try:
            j = json.load(open(SPR / "sprites.json"))[name]; im = Image.open(SPR / f"{name}.png").convert("RGBA"); row = j["anims"].get(anim, j["anims"]["idle"])["row"]
            im = im.crop((j["w"] * frame, j["h"] * row, j["w"] * (frame + 1), j["h"] * (row + 1)))
        except (KeyError, FileNotFoundError):
            print("  sprite missing:", name, file=sys.stderr); return alt(s, x, y) if alt else s
        im = im.crop(im.getbbox())
        if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
        if tint: A = np.array(im); n = A[..., 3] > 0; A[n, :3] = (A[n, :3] * (1 - tint[1]) + np.array(tone(*tint[0])) * tint[1]).astype(np.uint8); im = Image.fromarray(A)
        if k != 1: im = im.resize((int(im.width * k), int(im.height * k)), 0)
        if shadow: s.ground(x, y - 1, im.width * .42)
        s.over(im, int(x - im.width / 2), int(y - im.height)); return s

    def who(s, name, x, y, right=True, anim="idle", i=0, rot=0, tint=None, shadow=True, grown=False, recolour=(), a=255, clip=None, **pose):
        """One of the heroes, posed: the middle of the 64 pixel frame at x, its ground at y. pose sets the fields of
        creatures.base.Pose (mood, bare, empty, hold, hand, nod, pose, trunk, extra ...), rot leans the figure over its feet."""
        creatures(); d = rec(old(name) if grown else name); p = Pose(anim, i); p.alt = d["alt"]; [setattr(p, k, v) for k, v in pose.items()]
        if shadow: s.ground(x, y - 1, 25)
        def draw(c):
            with c.at(dx=PAD, dy=TOP, cx=32, cy=64, rot=rot):
                d["fn"](c, p)
                if p.extra: p.extra(c)
            for u, v in recolour: c.ramp[c.ramp == RID[u]] = RID[v]
            c.ground_shade(d["h"] - 5, d["h"])
        return s.fig(draw, x, y, d["w"], d["h"], right, tint, a, clip)

    def fig(s, draw, x, y, w=160, h=110, right=False, tint=None, a=255, clip=None):
        """draw(canvas) with the creature toolkit (px.py), its bottom middle at (x, y) of the picture. right mirrors it."""
        c = Canvas(w, h, flip=right); draw(c); c.finish(); A = np.array(c.image()); n = A[..., 3] > 0
        if tint: A[n, :3] = (A[n, :3] * (1 - tint[1]) + np.array(tone(*tint[0])) * tint[1]).astype(np.uint8)
        A[n, 3] = a; L = Image.new("RGBA", (W, H)); L.paste(Image.fromarray(A), (int(x - w / 2), int(y - h)))
        if clip is not None: A = np.array(L); A[~s.down(clip), 3] = 0; L = Image.fromarray(A)
        s.over(L); return s

    def gear(s, fn, x, y, rot=0, right=False, cx=0, cy=0, k=1., args=(), shadow=0, recolour=None, **kw):
        """A thing of the heroes' (pin, lid, herring, tin ...) lying about: its own point (cx, cy) at (x, y)."""
        if shadow: s.ground(x, y + 1, shadow)
        def draw(c):
            with c.at(dx=80 - cx, dy=80 - cy, cx=cx, cy=cy, rot=rot, sx=k): fn(c, *args)
            if recolour: c.ramp[c.ramp >= 0] = RID[recolour]
        return s.fig(draw, x, y + 80, 160, 160, right, **kw)

    def light(s, x, y, r, c, n=3, a=70):
        """Additive-looking light pool in n dithered steps."""
        D = np.hypot(s.xx - x, s.yy - y); B = BAYER[s.yy % 4, s.xx % 4] - .5
        for i in range(n): s.put(D + B * r * .16 < r * (1 - i / n), tone(*c), a)
        return s

    def dark(s, a=90, c="night0"): s.f(s.R(0, 0, W, H), c, a); return s

    def rubble(s, y, R, n=14, seed=1, x0=0, x1=W):
        q = random.Random(seed)
        for _ in range(n): x = q.uniform(x0, x1); r = q.uniform(1.5, 5); s.p(s.B([(x - r, y + 1), (x - r * .6, y - r * .8), (x + r * .5, y - r), (x + r, y + 1)]), R)
        return s

    def tree(s, x, y, w, h, R="fur", moss=True):
        s.p(s.P(smooth([(x - w * 1.2, y), (x - w * .55, y - h * .25), (x - w * .5, y - h)]) + smooth([(x + w * .5, y - h), (x + w * .6, y - h * .25), (x + w * 1.3, y)])), R)
        for i in range(5): s.l([(x - w * .3 + i * w * .16, y - h * (.1 + .13 * i)), (x - w * .34 + i * w * .17, y - h * (.35 + .12 * i))], 1, R + "1")
        return s

    def ferns(s, xs, y, L=26, c=("fern", 2), lit=("fern", 3)):
        for x in xs:
            for a in (-150, -120, -90, -60, -30): s.frond(x, y, L * s.rng.uniform(.8, 1.1), a, c, lit)
        return s


E = {}
def ev(*n):
    def g(f):
        for k in n: E[k] = f
        return f
    return g


# ---------- shared props
def tortoise(c, x, y, k=1., flip=False):
    """The Tortoise Who Remembers: garden on the shell. Feet at y, facing right."""
    with c.sub(x, y, k, flip=flip):
        for lx in (-34, 22): c.p(c.B([(lx - 8, 0), (lx - 9, -16), (lx + 8, -18), (lx + 9, 0)]), "moss", light=-.12)
        c.p(c.B([(30, -22), (44, -34), (54, -50), (66, -54), (74, -46), (72, -38), (60, -34), (50, -20), (34, -10)]), "moss", light=.08)
        c.p(c.B([(56, -44), (58, -55), (68, -58), (77, -52), (78, -44), (70, -38), (60, -38)]), "moss", light=.14)
        c.f(c.E(69, -49, 3, 3.4), "bone5"); c.f(c.E(70, -48.6, 1.8, 2.4), "bone0"); c.f(c.E(69.4, -49.8, .7), "bone5"); c.l([(65, -53), (69, -54.6), (73, -53)], 1.4, "moss1"); c.l([(69, -41.6), (73, -41), (77, -43.6)], 1.2, "moss1")
        for q in range(3): c.l([(44 + q * 5, -20 - q * 8), (49 + q * 5, -16 - q * 8)], 1.2, "moss1")
        c.p(c.P(smooth([(-48, -12), (-46, -34), (-28, -54), (0, -60), (26, -52), (42, -32), (42, -12)]) + [(0, -6)]), "clay", light=-.04)
        for i, (sx, sy, r) in enumerate(((-30, -30, 11), (-8, -40, 12), (14, -36, 12), (32, -24, 8), (-18, -18, 9), (6, -19, 10))): m = c.P([(sx + r * math.cos(a), sy + r * .8 * math.sin(a)) for a in [math.radians(60 * t + 8) for t in range(6)]]); c.o(m, "clay1"); c.f(m & c.E(sx - 2, sy - 3, r * .6, r * .4), "clay4")
        c.p(c.P(smooth([(-50, -10), (0, -5), (46, -10)]) + smooth([(46, -16), (0, -11), (-50, -16)])), "bone", light=-.05)
        cloud(c, [(-28, -54, 7), (-18, -59, 8), (-5, -62, 8), (8, -61, 8), (20, -55, 7), (-36, -46, 5), (28, -48, 5)], "green")
        for fx, fy, R in ((-26, -60, "pink4"), (-12, -67, "bone5"), (4, -69, "ember4"), (16, -62, "pink4"), (-34, -50, "ember4")): c.f(c.E(fx, fy, 1.9), R); c.f(c.E(fx, fy, .8), "ember2")
        c.p(c.L([(-3, -64), (-1, -76), (3, -84)], 3, 2), "fur"); cloud(c, [(-4, -86, 6), (5, -90, 7), (11, -84, 5)], "green", light=.05)


def mushroom(c, x, y, h, R, w=None):
    w = w or h * .5; c.p(c.P(smooth([(x - w * .24, y), (x - w * .16, y - h * .7)]) + smooth([(x + w * .16, y - h * .7), (x + w * .28, y)])), "bone"); m = c.B([(x - w * .62, y - h * .62), (x - w * .5, y - h * .86), (x, y - h), (x + w * .5, y - h * .86), (x + w * .62, y - h * .62), (x, y - h * .56)]); c.p(m, R)
    for a, b, r in ((-.28, .78, .07), (.06, .88, .08), (.32, .74, .06)): c.f(c.E(x + a * w, y - b * h, r * w, r * w * .8) & m, "bone5")


def stone(c, x, y, w, h, R="stone", moss=True, lean=0):
    m = c.P(smooth([(x - w * .55, y), (x - w * .5 + lean * .5, y - h * .6), (x - w * .3 + lean, y - h * .96), (x + w * .1 + lean, y - h)]) + smooth([(x + w * .1 + lean, y - h), (x + w * .45 + lean, y - h * .85), (x + w * .5, y - h * .4), (x + w * .56, y)])); c.p(m, R, rr=max(4, w * .3), light=.06)
    if moss: c.p(m & c.B([(x - w + lean, y - h * 1.1), (x + w + lean, y - h * 1.1), (x + w * .4 + lean, y - h * .8), (x + lean, y - h * .87), (x - w * .5 + lean, y - h * .7)]), "green", out=False, rr=3)
    return m


def chest(c, x, y, k=1, R="clay"):
    with c.sub(x, y, k):
        c.ground(x, y, 20 * k); c.p(c.P(smooth([(-19, -15), (-18, -24), (-12, -28)]) + smooth([(12, -28), (18, -24), (19, -15)])), R, rr=6); c.p(c.R(-19, -15, 19, 0), R, rr=3)
        for q in (-13, 13): c.p(c.P(smooth([(q - 2.4, -15), (q - 2.2, -23), (q - 1.6, -28)]) + [(q + 1.6, -28), (q + 2.4, -15)]), "gold", rr=1.5); c.p(c.R(q - 2.4, -15, q + 2.4, 0), "gold", rr=1.5)
        c.p(c.R(-20, -17, 20, -13.4), "gold", rr=1.4); c.p(c.R(-4, -19, 4, -9), "gold", rr=1.6, light=.15); c.f(c.E(0, -14.6, 1.4), "bone0"); c.f(c.R(-.6, -14, .6, -11), "bone0")


def campfire(c, x, y, k=1):
    c.light(x, y - 8, 58 * k, ("ember", 3), 4, 34); [c.p(c.L([(x - 14 * k, y + dy), (x + 14 * k, y - dy)], 4.4 * k), "fur") for dy in (3, -3)]; L = Cv(W, H, x, y - 15 * k, .82 * k); motifs.flame(L); c.over(L); c.at(0, 0)
    for i in range(8): c.dot(x + c.rng.uniform(-14, 14) * k, y - c.rng.uniform(26, 60) * k, tone("ember", 4))


def penguin(c, x, y, k=1, robe="violet", flip=False, lost="penguin_zealot"):
    with c.sub(x, y, k, flip=flip):
        c.p(c.B([(-9, 0), (-11, -14), (-7, -26), (7, -26), (11, -14), (9, 0)]), "night"); c.p(c.B([(-6, -1), (-7, -13), (0, -20), (7, -13), (6, -1)]), "white", out=False, light=.1)
        if robe: c.p(c.P(smooth([(-9, -22), (-12, -10), (-12, 0)]) + [(-4, 0), (-3, -12), (0, -20), (3, -12), (4, 0)] + smooth([(12, 0), (12, -10), (9, -22)])), robe)
        c.p(c.B([(-8, -24), (-7, -35), (0, -39), (7, -35), (8, -24), (0, -21)]), robe or "night"); c.p(c.B([(-5, -25), (-4.6, -32), (4.6, -32), (5, -25), (0, -23)]), "white", out=False, light=.15); c.f(c.E(-2.6, -29, 1.1), "bone0"); c.f(c.E(2.6, -29, 1.1), "bone0"); c.p(c.P([(-2.4, -27.4), (2.4, -27.4), (0, -23)]), "ember")
        for q in (-4, 4): c.p(c.E(q, 0, 3.4, 1.6), "ember")


def lizard(c, x, y, k=1, R="green", flip=False):
    with c.sub(x, y, k, flip=flip): c.p(c.B([(-6, 0), (-7, -10), (-3, -15), (4, -15), (6, -8), (6, 0)]), R); c.p(c.B([(-5, -13), (-4, -21), (3, -23), (11, -18), (10, -14), (2, -12)]), R, light=.08); c.f(c.E(3, -19, 1.6), "ember5"); c.dot(3.4, -19, tone("bone", 0)); c.l([(3, -14.6), (9, -15.4)], 1, R + "0")


# ---------- act 1
@ev("quiet_nest")
def _(c):
    c.light(120, 88, 60, ("ember", 5), 3, 40); c.ground(120, 118, 62)
    for a, b, l in ((-34, 6, 0), (34, 8, -.1), (0, 0, .1)): c.p(c.E(120 + a, 84 + b, 18, 20) | c.E(120 + a, 74 + b, 14, 23), "bone" if a else "ember", light=l + (.1 if not a else 0)); [c.f(c.E(120 + a + x, 74 + b + y, r, r * .8), "fern3" if a else "ember2") for x, y, r in ((-7, -6, 3), (6, 2, 3.6), (-4, 12, 2.4), (3, -14, 2))]
    c.p(c.B([(52, 98), (80, 92), (120, 98), (160, 92), (188, 98), (176, 122), (120, 130), (64, 122)]), "fur"); q = random.Random(3)
    for i in range(46): x = q.uniform(58, 182); y = q.uniform(98, 122); a = q.uniform(-.4, .4); c.l([(x - 10, y - a * 10), (x, y - 2), (x + 10, y + a * 10)], 1.6, q.choice(("fur1", "fur3", "fur4", "gold3")))
    c.ferns((44, 196, 70, 170), 124, 34)


@ev("sap_spring")
def _(c):
    c.tree(120, 112, 30, 130); c.p(c.B([(120, 24), (131, 48), (126, 84), (120, 92), (113, 84), (110, 48)]), "ember", light=.1); c.f(c.B([(119, 34), (125, 52), (121, 82), (115, 52)]), "ember4"); c.light(120, 100, 66, ("ember", 4), 3, 40)
    c.p(c.B([(58, 112), (84, 102), (122, 100), (160, 103), (184, 113), (160, 125), (120, 129), (78, 125)]), "ember", rr=6, light=.05); c.f(c.E(120, 113, 48, 7), "ember4"); c.f(c.E(112, 111, 30, 3.6), "ember5"); c.p(c.L([(120, 80), (119, 96), (121, 110)], 9, 7, 12), "ember", light=.25, out=False)
    for x, y in ((90, 114), (150, 116), (128, 121)): c.f(c.ring(x, y, 7, 2.4, 1.2), "bone5")
    c.ferns((36, 206), 128, 34); c.rubble(126, "stone", 8, 4, 50, 190)


@ev("courier")
def _(c): c.f(c.P([(96, 135), (178, 135), (148, 96), (134, 96)]), "gold3"); c.f(c.P([(104, 135), (150, 135), (142, 98), (136, 98)]), "gold4"); c.spr("egg_thief", 128, 124); c.ferns((30, 214), 130, 36)


@ev("mushroom_court")
def _(c):
    c.light(120, 90, 70, ("fern", 5), 3, 34); [mushroom(c, x, y, h, R) for x, y, h, R in ((36, 104, 62, "violet"), (204, 104, 62, "violet"), (72, 98, 78, "red"), (168, 98, 78, "red"), (120, 94, 86, "ember"))]
    for x, y, h in ((36, 104, 62), (204, 104, 62), (72, 98, 78), (168, 98, 78), (120, 94, 86)):
        ey = y - h * .4; [c.f(c.E(x + s * h * .06, ey, 1.4, 2), "bone0") for s in (-1, 1)]; c.l([(x - h * .08, ey - 4.5), (x - 1, ey - 3)], 1.2, "bone0"); c.l([(x + h * .08, ey - 4.5), (x + 1, ey - 3)], 1.2, "bone0"); c.l([(x - 2.6, ey + 5), (x, ey + 4), (x + 2.6, ey + 5)], 1.1, "bone0"); c.p(c.P([(x - 5, ey + 10), (x, ey + 7.6), (x + 5, ey + 10), (x + 3, ey + 14), (x - 3, ey + 14)]), "white", rr=2)
    c.ground(120, 124, 22); c.p(c.R(108, 98, 132, 122), "fur", rr=3); c.p(c.P([(107, 100), (107, 82), (113, 88), (120, 78), (127, 88), (133, 82), (133, 100)]), "gold", rr=3); c.p(c.R(110, 108, 130, 114), "red", rr=2)


@ev("mirror_pool")
def _(c):
    c.p(c.B([(40, 108), (72, 90), (120, 84), (170, 90), (204, 106), (180, 124), (120, 131), (62, 125)]), "teal", rr=5, light=.05); m = c.E(120, 108, 74, 20); c.f(m, "teal3"); c.f(m & c.E(110, 104, 50, 10), "teal4"); a = c.a.copy(); t = Ev(W, H, 1); t.a[:] = 0; t.at(0, 0); t.who("hyrax", 120, 88, shadow=False, mood="laugh", empty=True, hand=(-9, 38, 0))
    r = t.a[::-1].copy(); r = np.roll(r, 88 + 88 - 135 + 2, 0); k = (r[..., 3] > 0) & c.down(m); r[k, :3] = (r[k, :3] * .62 + np.array(tone("teal", 2)) * .38).astype(np.uint8); c.a[k] = r[k]; c.who("hyrax", 120, 90, shadow=False, nod=9, mood="soft", empty=True); c.gear(fork, 60, 92, 84)
    [c.l([(164 + i * 5, 112), (163 + i * 5, 117), (161 + i * 5, 122)], 1.3, "bone5") for i in range(2)]; [c.f(c.ring(x, y, 12, 2.6, 1.1) & m, "teal5") for x, y in ((80, 104), (164, 102))]; c.ferns((24, 220), 126, 34)


@ev("big_footprint")
def _(c):
    c.f(c.R(0, 84, W, H), "moss2"); grain = random.Random(1); [c.f(c.E(grain.uniform(0, W), grain.uniform(88, 134), grain.uniform(4, 14), 1.4), grain.choice(("moss1", "moss3"))) for _ in range(40)]
    toe = lambda k: c.B([(120 - 26 * k, 124), (120 - 24 * k, 112), (120, 106), (120 + 24 * k, 112), (120 + 26 * k, 124), (120, 130)]) | c.B([(120 - 20 * k, 118), (120 - 46 * k, 104), (120 - 66 * k, 92), (120 - 50 * k, 92), (120 - 26 * k, 100), (120 - 4 * k, 110)]) | c.B([(120 + 20 * k, 118), (120 + 46 * k, 104), (120 + 66 * k, 92), (120 + 50 * k, 92), (120 + 26 * k, 100), (120 + 4 * k, 110)]) | c.B([(120 - 12 * k, 112), (120 - 12 * k, 96), (120, 84), (120 + 12 * k, 96), (120 + 12 * k, 112)])
    c.p(toe(1.12), "moss", rr=4, light=.1); m = toe(1); c.o(m, "moss0"); c.f(m, "teal2"); c.f(m & c.R(0, 0, W, 112), "teal3"); [c.f(c.ring(x, y, 9, 2.4, 1.1) & m, "teal5") for x, y in ((112, 118), (146, 104), (90, 102))]; c.f(m & c.E(104, 114, 16, 2), "teal4")
    c.who("hyrax", 208, 127, right=False, mood="soft", nod=6) ; [c.l([(x, 122), (x - 2, 104), (x + 1, 92)], 1.4, "moss0") or c.p(c.L([(x + 1, 92), (x + 1, 84)], 3.4), "fur") for x in (20, 30, 38)]


@ev("snail_race")
def _(c):
    c.f(c.P([(0, 135), (W, 135), (W, 98), (0, 98)]), "gold3"); c.f(c.R(0, 98, W, 101), "gold4"); [c.f(c.R(204 + (i % 2) * 5, 100 + i * 5, 209 + (i % 2) * 5, 105 + i * 5), "bone5" if 1 else 0) for i in range(7)]; [c.f(c.R(209 - (i % 2) * 5, 100 + i * 5, 214 - (i % 2) * 5, 105 + i * 5), "bone0") for i in range(7)]
    def snail(x, y, R, S, n, k):
        with c.sub(x, y, k):
            c.p(c.B([(-34, 0), (-26, -7), (10, -8), (20, -22), (28, -26), (34, -20), (32, -8), (24, 0)]), S); [c.p(c.L([(28, -22), (30 + q, -36)], 2.4, 1.8), S) or c.p(c.E(30 + q, -37, 2.8), "bone") or c.dot(31 + q, -37, tone("bone", 0)) for q in (-3, 5)]; c.l([(28, -13), (33, -14)], 1.2, S + "0")
            c.p(c.E(-6, -22, 19), R); c.f(c.L([(-6, -22), (-1, -24), (0, -17), (-10, -13), (-17, -22), (-10, -34), (4, -33), (9, -20)], 2.6), R + "1"); c.p(c.E(-6, -22, 6.4), "bone", rr=2); c.f(c.L([(-6, -25), (-6, -19)], 1.8) if n == 1 else c.L([(-8, -24), (-5, -25), (-5, -22), (-8, -19), (-4, -19)], 1.5, curve=False), "bone0"); c.l([(-20, -40), (-20, -56)], 1.4, "fur1"); c.p(c.P([(-20, -57), (-7, -52), (-20, -47)]), R)
    for i, x in enumerate(range(10, 236, 17)): y = 92 + (i % 3) * 2; R = ("violet", "red", "blue", "ember")[i % 4]; c.p(c.E(x, y, 6, 5), R); c.p(c.E(x, y - 5, 3.4), "stone"); c.d(f"{x - 2},{y - 6} {x + 1},{y - 6}", "bone5"); c.l([(x, y - 4), (x, y + 4)], 1, R + "1")
    c.ground(126, 110, 32); snail(128, 110, "red", "gold", 1, .92); c.ground(84, 131, 36); snail(88, 131, "blue", "moss", 2, 1)


@ev("berry_thicket")
def _(c):
    c.ground(120, 124, 74); q = random.Random(5); pts = [(120 + math.cos(a) * r * 1.25, 84 + math.sin(a) * r * .62, q.uniform(12, 18)) for a, r in ((q.uniform(0, 6.28), q.uniform(0, 48)) for _ in range(34))]; pts.sort(key=lambda p: p[1])
    for i in range(0, len(pts), 5): cloud(c, pts[i:i + 5], "green", light=-.14 + i * .006)
    for i in range(90): x, y = 120 + q.uniform(-66, 66), 84 + q.uniform(-34, 34); (((x - 120) / 68) ** 2 + ((y - 84) / 36) ** 2 < 1) and c.f(c.B([(x - 3, y), (x, y - 2), (x + 4, y), (x, y + 2)]), q.choice(("fern2", "fern3", "fern4")))
    for x, y, R in ((84, 72, "red"), (112, 94, "blue"), (142, 70, "violet"), (160, 98, "red"), (76, 100, "violet"), (124, 58, "blue")):
        if R == "violet": c.light(x, y, 16, ("violet", 5), 2, 60)
        for dx, dy in ((-6, -2), (1, -3), (7, -1), (-3, 4), (4, 4), (0, 10)): c.p(c.E(x + dx, y + dy, 4), R, light=.08); c.dot(x + dx - 1.5, y + dy - 2, tone("bone", 5))


@ev("moss_library")
def _(c):
    c.light(120, 86, 64, ("fern", 5), 3, 36); q = random.Random(2)
    for x, y, w, h, l in ((42, 104, 24, 60, 2), (198, 104, 24, 58, -2), (82, 98, 26, 72, 1), (158, 98, 26, 74, -1), (120, 95, 28, 82, 0), (20, 124, 30, 56, 3), (222, 124, 30, 54, -3)):
        stone(c, x, y, w, h, "stone", True, l)
        for r in range(int(h / 9) - 3): yy = y - 9 - r * 8; [c.f(c.R(x - w * .3 + k * 4.6, yy, x - w * .3 + k * 4.6 + q.choice((1.4, 3)), yy + q.choice((1.2, 3.4))), "fern5" if q.random() < .4 else "stone1") for k in range(int(w * .6 / 4.6) + 1)]
    c.who("hyrax", 112, 128, mood="soft", nod=-7)


@ev("fallen_giant")
def _(c):
    c.ground(120, 122, 108); [c.p(c.L([(x, 92 - abs(x - 110) * .05), (x - 16, 72 - 14), (x - 13, 100), (x + 3, 118)], 5.4, 5, 3), "bone", light=-.18) for x in range(92, 190, 17)]
    c.p(c.L([(48, 72), (88, 50), (140, 44), (190, 62), (236, 98)], 12, 13, 13, 9, 5), "bone"); [c.p(c.P([(x - 4, y + 2), (x, y - 11), (x + 5, y + 2)]), "bone", light=.1) for x, y in ((78, 50), (96, 42), (114, 38), (132, 36), (150, 38), (168, 45), (186, 55))]
    [c.p(c.L([(x, 52 + abs(x - 130) * .1), (x + 18, 74), (x + 13, 104), (x - 6, 120)], 6, 6, 3), "bone", light=.06) for x in range(92, 190, 17)]
    c.p(c.B([(4, 104), (8, 84), (26, 68), (48, 64), (62, 76), (58, 92), (40, 100)]), "bone"); c.f(c.B([(34, 74), (44, 72), (48, 80), (38, 84)]), "bone0"); c.f(c.E(12, 92, 3, 2), "bone0"); [motifs.tooth(c, x, 98 - (x - 10) * .12, 5, 9) for x in range(12, 46, 6)]; c.p(c.B([(12, 116), (38, 106), (58, 94), (62, 102), (44, 116), (18, 124)]), "bone", light=-.1)
    for x, y, h in ((132, 118, 82), (168, 120, 58)): c.tree(x, y, 6, h, "fur"); cloud(c, [(x - 13, y - h, 11), (x, y - h - 8, 13), (x + 13, y - h, 11), (x, y - h + 4, 10)], "green")
    for x, y in ((100, 46), (150, 42), (30, 66), (190, 62)): cloud(c, [(x - 6, y, 3.4), (x, y - 1, 4.4), (x + 6, y, 3)], "moss", light=.1)
    c.ferns((8, 84, 214), 132, 22)


@ev("hyrax_census")
def _(c):
    c.p(c.P([(56, 135), (66, 108), (96, 98), (150, 97), (182, 108), (194, 135)]), "stone", rr=8); c.p(c.B([(66, 110), (96, 97), (150, 96), (180, 108), (150, 106), (104, 108)]), "green", rr=3)
    def specs(q): q.part(ell(30.6, 29.6, 7, 6.6) - ell(30.6, 29.6, 5.6, 5.2) | ell(8.6, 29, 5, 5.4) - ell(8.6, 29, 3.7, 4.1), "gold", flat=4, line=None, shadow=0); q.line([(14, 28), (23, 28)], "gold", 4); q.line([(38, 28), (45, 26)], "gold", 3)
    c.who("hyrax", 104, 103, recolour=(("fur", "stone"),), bare=True, empty="all", nod=5, extra=specs, shadow=False)
    c.p(c.R(126, 76, 172, 81), "fur", rr=2); [c.p(c.R(x, 81, x + 4, 101), "fur", rr=1.5) for x in (129, 165)]; c.p(c.P(smooth([(132, 74), (150, 72), (166, 75)]) + smooth([(168, 80), (176, 92), (172, 108), (184, 124), (176, 130)]) + smooth([(162, 130), (168, 122), (158, 108), (160, 92), (150, 78), (132, 78)])), "bone", rr=3, light=.1)
    for y in (90, 96, 102, 109, 116, 122): c.l([(163 + (y > 104) * (y - 104) * .4, y), (170 + (y > 104) * (y - 104) * .5, y)], 1, "fur1")
    c.p(c.R(156, 66, 163, 75), "night", rr=2); L = Cv(W, H, 146, 62, .6, 10); motifs.draw(L, "feather", "bone"); c.over(L); c.at(0, 0); [kin(c, x, 134, .9, R, f, i) for i, (x, f, R) in enumerate(((44, 0, "fur"), (16, 0, "gold"), (204, 1, "russet"), (230, 1, "fur")))]


# ---------- act 2
@ev("osric_vigil")
def _(c):
    m = c.P([(52, 135), (58, 60), (74, 26), (100, 8), (142, 4), (170, 22), (184, 66), (190, 135)]); c.o(m, "blue1"); c.f(m, "blue3"); c.f(c.P([(52, 135), (58, 60), (74, 26), (84, 60), (74, 135)]), "blue5"); c.f(c.P([(170, 22), (184, 66), (190, 135), (168, 135), (164, 60)]), "blue2"); c.f(c.P([(74, 26), (100, 8), (142, 4), (170, 22), (164, 60), (120, 36), (84, 60)]), "blue4"); c.light(120, 84, 44, ("blue", 5), 2, 60)
    c.who("seal", 118, 118, tint=(("blue", 3), .5), shadow=False, grown=True); L = Cv(W, H, 150, 46, 1.15, -34); motifs.draw(L, "sword"); n = L.a[..., 3] > 0; L.a[n, :3] = (L.a[n, :3] * .55 + np.array(tone("blue", 3)) * .45).astype(np.uint8); c.over(L); c.at(0, 0)
    for p in ([(66, 130), (80, 96), (74, 70)], [(172, 120), (158, 90), (166, 60), (154, 30)], [(100, 16), (110, 34), (104, 48)]): c.l(p, 1.2, "bone5")
    for a, b in ((90, 20), (98, 14)): c.f(c.P([(a, b + 40), (a + 5, b + 34), (a + 30, 118), (a + 22, 118)]), "blue5", 90)
    c.rubble(133, "white", 16, 6); [c.star(x, y, 4, "bone5") for x, y in ((76, 40), (178, 78), (140, 14))]


@ev("cold_egg_vigil")
def _(c):
    c.dark(60); c.light(120, 78, 72, ("blue", 4), 4, 34); [c.spr("penguin_zealot", x, y, flip=x < 120, alt=lambda s, x, y: penguin(s, x, y, 1.1)) for x, y in ((62, 98), (178, 98))]; c.p(c.B([(82, 112), (90, 102), (150, 102), (158, 112), (148, 120), (92, 120)]), "red"); [c.p(c.E(x, 111, 3.4), "gold") for x in (82, 158)]
    m = c.B([(120, 34), (140, 56), (146, 82), (136, 104), (120, 109), (104, 104), (94, 82), (100, 56)]); c.p(m, "ice"); [c.f(c.E(x, y, r, r * .8) & m, "blue3") for x, y, r in ((108, 66, 5), (130, 78, 6), (112, 92, 4), (124, 54, 3.4))]; [c.spr("penguin_zealot", x, y, flip=x < 120, alt=lambda s, x, y: penguin(s, x, y, 1.35)) for x, y in ((28, 126), (212, 126))]; [c.star(x, y, 3.4, "bone5") for x, y in ((92, 40), (150, 46), (120, 20))]


@ev("lighthouse")
def _(c):
    for sx in (-1, 1):
        for i, (a, b) in enumerate(((34, 98), (48, 106), (60, 116))): c.p(c.L([(120 + sx * 14, 100), (120 + sx * a, b - 24), (120 + sx * (a + 12), b + 14)], 8, 7, 2.4), "red", light=-.1 + i * .05)
    c.p(c.B([(84, 108), (92, 92), (120, 86), (150, 92), (158, 108), (120, 118)]), "red"); c.d("104,100 108,97 134,97 140,100", "red4")
    with c.sub(120, 96, rot=7):
        c.p(c.P([(-17, 0), (-11, -66), (11, -66), (17, 0)]), "bone"); [c.p(c.P([(-17 + a * 6 / 66, -a), (-17 + b * 6 / 66, -b), (17 - b * 6 / 66, -b), (17 - a * 6 / 66, -a)]), "clay", out=False) for a, b in ((12, 26), (40, 54))]; c.f(c.R(-3.4, -36, 3.4, -28), "stone0"); c.f(c.R(-4, -8, 4, 0), "stone0")
        c.p(c.R(-15, -71, 15, -66), "stone", rr=2); c.p(c.R(-9, -84, 9, -71), "stone", rr=2, light=-.1); c.f(c.R(-7, -82, 7, -73), "night1"); c.f(c.P([(-7, -75), (-1, -82), (3, -82), (-5, -73)]), "night3"); c.p(c.P([(-12, -84), (0, -96), (12, -84)]), "red")
    c.p(c.B([(60, 135), (70, 122), (96, 116), (120, 122), (150, 116), (176, 124), (188, 135)]), "stone"); [c.f(c.E(x, 131, 12, 1.6), "bone5") for x in (52, 82, 160, 196)]


@ev("herring_market")
def _(c):
    c.f(c.R(0, 96, W, H), "steel5"); [c.f(c.E(x, 110 + (x % 3) * 8, 16, 1.4), "blue4") for x in range(10, 240, 37)]
    def stall(x, y, R, w=66):
        [c.p(c.R(x + q, y - 52, x + q + 4, y), "fur", rr=1.4) for q in (-w / 2, w / 2 - 4)]; c.p(c.P([(x - w / 2 - 6, y - 40), (x - w / 2 + 6, y - 62), (x + w / 2 - 6, y - 62), (x + w / 2 + 6, y - 40)]), R, rr=3)
        for i in range(0, 6, 2): a = x - w / 2 - 6 + i * (w + 12) / 6; b = x - w / 2 + 6 + i * (w - 12) / 6; c.f(c.P([(a, y - 40), (b, y - 61), (b + (w - 12) / 6, y - 61), (a + (w + 12) / 6, y - 40)]), "bone5")
        c.p(c.R(x - w / 2, y - 18, x + w / 2, y), "fur", rr=2)
        for i in range(3): X = x - w / 2 + 11 + i * (w - 22) / 2; c.p(c.R(X - 9, y - 27, X + 9, y - 18), "clay", rr=2); [(lambda L: (motifs.draw(L, "herring"), c.over(L)))(Cv(W, H, X - 4 + j * 4, y - 28 - (j % 2) * 3, .34, 60 + j * 14)) for j in range(3)]; c.at(0, 0)
    stall(66, 104, "red"); stall(176, 104, "blue"); [penguin(c, x, y, k, r, f) for x, y, k, r, f in ((68, 113, .8, "red", 0), (24, 128, 1, None, 0), (92, 132, 1.05, "violet", 1), (216, 126, .95, None, 1))]; c.who("seal", 160, 134, right=False); c.p(c.R(104, 118, 126, 133), "clay", rr=2); [(lambda L: (motifs.draw(L, "herring"), c.over(L)))(Cv(W, H, 108 + j * 5, 116 - (j % 2) * 4, .44, 50 + j * 20)) for j in range(4)]; c.at(0, 0)


def floe(c, x, y, w):
    c.f(c.E(x, y + 9, w, 6), "blue5"); m = c.P([(x - w, y - 2), (x - w * .7, y - 9), (x + w * .5, y - 10), (x + w, y - 3), (x + w * .8, y + 7), (x - w * .75, y + 8)]); c.o(m, "blue1"); c.f(m, "blue4"); c.f(c.P([(x - w, y - 2), (x - w * .7, y - 9), (x + w * .5, y - 10), (x + w, y - 3), (x + w * .3, y + 1), (x - w * .5, y + 2)]), "bone5")


@ev("narwhal_insult")
def _(c):
    c.f(c.R(0, 80, W, H), "blue3"); c.streaks(.62, .98, ("blue", 5), 30); c.streaks(.62, .98, ("blue", 2), 24); floe(c, 120, 118, 92)
    def alt(s, x, y): s.p(s.B([(x - 34, y - 12), (x - 26, y - 34), (x - 4, y - 42), (x + 22, y - 30), (x + 44, y - 8), (x + 54, y - 16), (x + 56, y - 2), (x + 20, y), (x - 24, y)]), "steel"); s.p(s.L([(x - 28, y - 30), (x - 62, y - 46)], 4, 1), "ivory"); s.p(s.ring(x - 16, y - 20, 9, 20, 6), "white"); s.f(s.E(x - 26, y - 22, 1.8), "bone0")
    c.spr("narwhal_duelist", 150, 116, alt=alt); c.who("seal", 58, 116, anim="attack", i=0); c.star(116, 56, 5, "bone5")


@ev("wolf_fire")
def _(c):
    c.f(c.R(0, 92, W, H), "steel4"); c.f(c.E(120, 98, 130, 8), "steel4"); c.f(c.E(90, 118, 90, 10), "steel5"); c.dark(70)
    def wolf(s, x, y, f=False, k=1.):
        with s.sub(x, y, k, flip=f): s.p(s.B([(-12, 0), (-16, -14), (-8, -28), (4, -34), (10, -22), (10, 0)]), "steel", light=-.1); s.p(s.L([(-12, -2), (-24, -4), (-30, 0)], 6, 2), "steel"); s.p(s.P([(0, -40), (1, -50), (6, -43)]), "steel"); s.p(s.B([(-2, -32), (0, -43), (9, -45), (22, -36), (21, -32), (9, -28)]), "steel", light=.05); s.p(s.P([(6, -42), (10, -51), (12, -41)]), "steel"); s.f(s.E(10, -38, 1.6), "ember5"); s.f(s.E(21.4, -35, 1.6), "steel0"); s.p(s.E(6, -1, 5, 2.4), "steel", light=.1)
    for x, y, f in ((120, 88, 1), (42, 112, 0), (200, 112, 1)): c.ground(x, y, 18); c.spr("pack_wolf", x, y, flip=not f, alt=lambda s, a, b, f=f: wolf(s, a, b, f, .95))
    campfire(c, 121, 116, 1.05); [c.dot(c.rng.uniform(0, W), c.rng.uniform(0, H), tone("bone", 5)) for _ in range(70)]


@ev("ice_fishing")
def _(c):
    c.f(c.P([(0, 135), (W, 135), (W, 84), (0, 84)]), "blue5"); [c.l([(x, 90), (x + d, 110), (x + d * 1.6, 134)], 1, "blue4") for x, d in ((20, 14), (60, -8), (200, 10), (226, -12))]; c.f(c.E(120, 113, 42, 14), "blue4"); c.o(c.E(120, 113, 34, 11), "blue3"); c.f(c.E(120, 113, 34, 11), "blue1"); c.f(c.E(120, 116, 30, 7.6), "blue0"); c.f(c.ring(120, 114, 8, 2.6, 1.1), "blue4"); c.f(c.ring(120, 114, 16, 5, 1.1), "blue3")
    [c.d(f"{x},{y} {x + 1},{y}", "ember5") for x, y in ((110, 119), (118, 119))]; c.p(c.L([(196, 112), (180, 70), (148, 36), (122, 28)], 3.4, 2.6, 1.2), "fur"); c.l([(122, 28), (121, 70), (120, 113)], 1, "bone5"); c.p(c.E(120, 111, 3), "red"); c.ground(198, 124, 20); [c.p(c.L([(a, 98), (b, 124)], 2.6), "fur") for a, b in ((184, 212), (212, 184))]; c.p(c.R(180, 94, 216, 100), "red", rr=2); c.p(c.P([(40, 124), (44, 104), (66, 104), (70, 124)]), "steel", rr=4); (lambda L: (motifs.draw(L, "herring"), c.over(L)))(Cv(W, H, 56, 102, .6, 70)); c.at(0, 0)


@ev("shipwreck")
def _(c):
    c.f(c.R(0, 84, W, H), "blue3"); c.dark(50); c.streaks(.64, .98, ("blue", 4), 30)
    with c.sub(122, 100, rot=-12):
        c.p(c.L([(6, -14), (6, -96)], 5, 3), "fur"); c.p(c.L([(-26, -72), (38, -72)], 3), "fur"); c.p(c.P(smooth([(-24, -70), (-18, -50), (-26, -34)]) + [(-8, -30), (4, -38), (18, -28), (34, -36)] + smooth([(34, -36), (30, -52), (36, -70)])), "bone", light=-.05); c.f(c.R(-4, -60, 10, -46), "clay2")
        for a, b in (((6, -92), (-44, -16)), ((6, -92), (56, -18))): c.l([a, b], 1, "fur1")
        m = c.P(smooth([(-64, -26), (-50, 4), (-30, 18)]) + smooth([(44, 18), (60, 0), (70, -28)]) + [(52, -20), (-44, -18)]); c.p(m, "fur"); [c.f(c.L([(-60, y), (0, y + 4), (64, y)], 1.2) & m, "fur0") for y in (-12, -2, 8)]; c.p(c.P(smooth([(20, 4), (30, -8), (44, -4), (40, 10), (26, 12)])), "stone", light=-.3)
        c.p(c.R(-60, -40, -36, -20), "fur", rr=2); c.f(c.R(-54, -35, -46, -27), "ember5")
    c.light(56, 62, 26, ("ember", 4), 3, 50); (lambda L: (motifs.draw(L, "lantern"), c.over(L)))(Cv(W, H, 56, 62, .5)); c.at(0, 0)
    for x, h, w in ((20, 34, 26), (62, 26, 20), (102, 20, 22), (150, 26, 24), (190, 38, 26), (224, 26, 24)):
        with c.sub(x, 132, rot=(x - 120) * .12): motifs.crystal(c, h, w / 2, "ice")


@ev("warm_igloo")
def _(c):
    c.dark(45); c.f(c.R(0, 100, W, H), "steel5"); c.f(c.E(60, 128, 90, 10), "bone5"); c.light(118, 98, 62, ("ember", 4), 3, 40); m = c.P(smooth([(62, 114), (68, 80), (94, 54), (124, 48), (154, 56), (178, 82), (184, 114)])); c.p(m, "white")
    for i, y in enumerate((64, 78, 92, 104)): c.f(c.arc(123, y + 14, 60, 190, 350, 1.2, ry=18) & m, "steel3")
    for i in range(12): x = 70 + i * 10; y = 58 + (i * 13) % 46; c.f(c.L([(x, y), (x, y + 11)], 1.1) & m, "steel3")
    d = c.P(smooth([(96, 118), (98, 92), (112, 80), (126, 92), (128, 118)])); c.p(c.P(smooth([(88, 118), (90, 86), (112, 70), (134, 86), (136, 118)])), "white", light=.05); c.o(d, "ember1"); c.f(d, "ember4"); c.f(c.P(smooth([(101, 118), (103, 98), (112, 88), (121, 98), (123, 118)])), "ember5"); c.f(c.P([(96, 118), (128, 118), (146, 134), (80, 134)]), "ember5", 120); c.p(c.P([(98, 120), (126, 120), (130, 127), (94, 127)]), "red", rr=2)
    c.p(c.E(158, 82, 7), "gold", rr=2); c.f(c.E(158, 82, 4.6), "ember5"); c.p(c.R(140, 36, 148, 54), "stone", rr=2); cloud(c, [(146, 26, 6), (153, 17, 7), (149, 7, 5)], "white", light=.05); [c.p(c.L([(x, 116), (x, 72)], 3), "fur") for x in (196, 234)]; c.l([(196, 74), (215, 80), (234, 74)], 1, "fur1"); c.p(c.R(201, 78, 209, 90), "red", rr=2); c.p(c.P([(212, 80), (218, 80), (218, 90), (222, 94), (213, 94)]), "blue", rr=2); c.p(c.R(224, 78, 231, 88), "gold", rr=2)


@ev("whale_song")
def _(c):
    c.f(c.R(0, 0, W, 16), "blue5"); [c.f(c.P([(x, 15), (x + 20, 15), (x + 12, 22 + (x % 5))]), "blue5") for x in range(-4, 240, 19)]; c.f(c.R(0, 0, W, 6), "bone5")
    c.at(24, 4, .92); [c.f(c.arc(44, 70, 16 + i * 11, 135, 225, 2.2), "blue5", 235 - i * 45) for i in range(5)]
    m = c.B([(40, 70), (52, 48), (90, 38), (140, 42), (178, 58), (204, 62), (226, 44), (232, 52), (220, 68), (232, 86), (222, 90), (200, 72), (170, 82), (130, 96), (80, 98), (48, 88)]); c.p(m, "blue", light=-.18, lo=1, hi=3, outc=tone("blue", 0)); c.f(m & c.P(smooth([(38, 80), (70, 78), (120, 86), (170, 80)]) + [(170, 110), (38, 110)]), "steel3"); [c.f(c.L([(48 + i * 3, 84 + i * 2.6), (90, 86 + i * 2.6), (134, 86 + i * 1.6)], 1) & m, "steel2") for i in range(5)]
    c.f(c.E(66, 72, 2.4), "bone5"); c.f(c.E(66.4, 72, 1.4), "bone0"); c.p(c.B([(100, 86), (116, 88), (128, 112), (118, 116), (104, 102)]), "blue", light=-.1, hi=3); [c.f(c.E(x, y, r), "blue5", 150) for x, y, r in ((52, 40, 2), (46, 32, 3), (54, 24, 2))]


@ev("bottle_shore")
def _(c):
    q = random.Random(4); c.f(c.R(0, 100, W, H), "steel5"); c.f(c.R(0, 100, W, 102), "bone5")
    for i in range(16):
        y = 102 + i * 1.9; x = (i * 67) % 230 + 6; k = .5 + i * .035; R = q.choice(("fern", "teal", "ember", "blue"))
        with c.sub(x, y, k, rot=q.uniform(-100, 100)): c.o(c.R(-6, -8, 6, 14) | c.R(-2.6, -18, 2.6, -8), R + "0"); c.f(c.R(-6, -8, 6, 14) | c.R(-2.6, -18, 2.6, -8), R + "3"); c.f(c.R(-6, -8, -3.4, 14), R + "5"); c.f(c.R(-2, -4, 4, 11), "bone5"); c.f(c.R(-2.6, -22, 2.6, -17), "fur3")
    c.ground(120, 126, 30)
    with c.sub(120, 100, 1.6, rot=24): b = c.R(-9, -10, 9, 16) | c.R(-3.4, -22, 3.4, -8) | c.E(0, -10, 9, 5); c.o(b, "teal0"); c.f(b, "teal3"); c.f(b & c.R(-9, -12, -5.4, 16), "teal5"); c.p(c.R(-3.4, -8, 5.4, 12), "bone", rr=2, light=.2); [c.f(c.R(-1.6, y, 3.6, y + 1), "fur2") for y in (-4, 0, 4)]; c.p(c.R(-3.2, -28, 3.2, -21), "fur", rr=1.5); c.f(c.R(5.6, -8, 9, 16) & b, "teal2")


# ---------- act 3
@ev("exhibition_match")
def _(c):
    c.dark(50); c.p(c.P(smooth([(0, 62), (60, 48), (120, 44), (180, 48), (W, 62)]) + [(W, 104), (0, 104)]), "stone", rr=6, light=-.15)
    for r in range(3):
        for i in range(16 - r): x = 8 + i * 15 + r * 7; y = 78 + r * 9 - 14 * math.sin(x / W * math.pi) + r * 3; lizard(c, x, y, .72, ("green", "ember", "violet", "teal", "clay")[(i * 3 + r) % 5], x > 120)
    c.f(c.E(120, 120, 122, 24), "stone1"); c.f(c.E(120, 121, 112, 20), "clay2"); c.f(c.E(120, 121, 100, 16), "clay3"); c.f(c.ring(120, 121, 40, 8, 1.4), "bone4")
    for x, R in ((26, "red"), (214, "blue"), (74, "gold"), (166, "gold")): c.p(c.L([(x, 76), (x, 14)], 3), "fur"); c.p(c.P([(x + 1, 14), (x + 19, 16), (x + 19, 44), (x + 10, 38), (x + 1, 46)]), R, rr=3)
    c.who("dino", 78, 130); c.spr("pachy_monk", 170, 130, alt=lambda s, x, y: s.spr("twin_raptor_a", x, y))


@ev("two_chests")
def _(c): c.light(120, 110, 100, ("ember", 3), 3, 34); c.f(c.P(smooth([(0, 124), (60, 118), (120, 126), (180, 118), (W, 124)]) + [(W, H), (0, H)]), "ember3"); c.f(c.P(smooth([(0, 129), (60, 124), (120, 131), (180, 124), (W, 129)]) + [(W, H), (0, H)]), "ember4"); [stone(c, x, 122, 74, 24, "stone", False) for x in (72, 168)]; chest(c, 72, 102, 1.35); chest(c, 168, 102, 1.35); c.p(c.L([(120, 126), (120, 88)], 3), "fur"); c.p(c.P([(104, 74), (134, 74), (140, 81), (134, 88), (104, 88)]), "fur", rr=2); c.l([(110, 81), (124, 81)], 1.6, "bone5"); c.star(72, 52, 4, "ember5"); c.star(168, 52, 4, "ember5")


@ev("witch_cottage")
def _(c):
    c.f(c.R(0, 104, W, H), "ember2"); c.streaks(.79, .99, ("ember", 4), 34, (4, 12)); c.streaks(.79, .99, ("ember", 5), 10); [c.p(c.L([(a, 90), (b, 130)], 5, 4), "fur", light=-.1) for a, b in ((88, 78), (112, 110), (136, 140), (156, 168))]
    c.p(c.R(76, 84, 168, 91), "fur", rr=2); c.p(c.P([(84, 84), (80, 46), (160, 40), (160, 84)]), "clay", light=-.15); [c.f(c.L([(82, y), (160, y - 3)], 1), "clay1") for y in (56, 66, 76)]; c.p(c.P(smooth([(66, 52), (92, 28), (118, 4)]) + smooth([(118, 4), (140, 24), (176, 44)]) + [(120, 48)]), "violet"); [c.l([(118 + a * .3, 14 + abs(a) * .3), (118 + a, 44)], 1.1, "violet1") for a in (-34, -14, 14, 34)]
    c.light(108, 66, 22, ("fern", 4), 2, 70); w = c.R(97, 56, 119, 74); c.o(w, "fur0"); c.f(w, "fern4"); c.p(c.B([(101, 68), (115, 68), (113, 75), (103, 75)]) & c.R(97, 56, 119, 74.4), "ash"); c.d("105,64 110,62 108,59", "fern5"); c.f(c.R(107.4, 56, 108.8, 74), "fur1"); c.p(c.P(smooth([(132, 84), (133, 62), (141, 56), (149, 62), (150, 84)])), "fur"); c.f(c.E(146, 72, 1.3), "gold4"); c.p(c.R(140, 8, 150, 28), "stone", rr=2); cloud(c, [(147, 0, 7), (158, -4, 8)], "green", light=.05); cloud(c, [(172, -2, 6), (182, 4, 5)], "green", light=.15); [c.p(c.R(168 + i * 5, 91 + i * 8, 180 + i * 5, 94 + i * 8), "fur", rr=1) for i in range(4)]


@ev("ant_loan")
def _(c):
    def ant(s, x, y, f=False, k=1.):
        with s.sub(x, y, k, flip=f): [s.l([(a, -9), (a + d, -4), (a + d * 1.4, 0)], 1.4, "red1") for a, d in ((-9, -4), (-2, 0), (4, 4))]; s.p(s.E(-11, -11, 7, 5.4), "red"); s.p(s.E(0, -11, 4), "red"); s.p(s.E(8, -16, 5), "red", light=.1); s.f(s.E(10, -17, 1.4), "bone0"); [s.l([(9, -20), (12, -26), (16 + q, -25)], 1, "red1") for q in (0, 3)]
    c.light(150, 80, 90, ("ember", 3), 3, 34); c.f(c.R(0, 112, W, H), "stone2"); c.f(c.R(0, 112, W, 114), "stone4"); c.p(c.R(144, 30, 236, 112), "stone", rr=5); c.p(c.P([(136, 32), (190, 8), (244, 32)]), "stone", rr=4, light=.1); c.p(c.E(190, 23, 6), "gold", rr=2); [c.p(c.R(x, 34, x + 9, 84), "bone", rr=4) for x in (148, 223)]
    c.f(c.R(162, 40, 218, 84), "ember1"); c.p(c.R(184, 44, 214, 78), "steel", rr=4); c.p(c.E(199, 61, 8), "gold", rr=2); [c.l([(199 - 8 * math.cos(a), 61 - 8 * math.sin(a)), (199 + 8 * math.cos(a), 61 + 8 * math.sin(a))], 1.4, "gold1") for a in (.4, 1.45, 2.5)]; c.spr("fire_ant_soldier", 172, 86, alt=lambda s, x, y: ant(s, x, y, True, 1.2), k=1) if 0 else ant(c, 173, 86, True, 1.3); c.p(c.R(144, 84, 236, 112), "clay", rr=3); c.p(c.R(140, 82, 240, 88), "bone", rr=2); [c.p(c.E(205 + i * 6, 80 - (i % 2) * 3, 3), "gold") for i in range(4)]
    for i, x in enumerate((20, 52, 84, 118)): c.ground(x, 126, 18); ant(c, x, 126, False, 1.25); c.p(c.B([(x - 18, 108), (x - 12, 101), (x - 6, 108), (x - 6, 113), (x - 18, 113)]), "fur") if i % 2 == 0 else 0
    [c.p(c.R(x, 112, x + 3, 132), "gold", rr=1) for x in (4, 134)]; c.l([(6, 114), (70, 120), (136, 114)], 1.6, "red3")


@ev("brothers_cave")
def _(c):
    c.p(c.B([(24, 20), (90, 8), (170, 10), (222, 26), (226, 90), (180, 112), (70, 114), (20, 92)]), "stone", rr=14, light=.06); c.light(120, 62, 78, ("clay", 3), 3, 36); I = "bone5"
    def dino(x, y, k, f):
        with c.sub(x, y, k, flip=f): c.f(c.L([(-34, -8), (-16, -14), (0, -20), (10, -28)], 1.6, 7, 9, 6), I); c.f(c.B([(6, -28), (8, -38), (20, -38), (27, -32), (24, -27), (12, -25)]), I); c.f(c.E(15, -34, 1.6), "stone2"); [c.f(c.L([(a, -14), (a + b, -6), (a + b - 2, 0), (a + b + 4, 0)], 4, 3, 2, 2), I) for a, b in ((-8, -2), (0, 3))]; c.f(c.L([(8, -20), (13, -17), (12, -14)], 2), I)
    dino(86, 98, .95, False); dino(158, 98, .78, True); c.f(c.P(star_pts(5, 17, 6.4, cx=122, cy=38)), "ember4"); [c.l([(122 + 21 * math.cos(a), 38 + 21 * math.sin(a)), (122 + 27 * math.cos(a), 38 + 27 * math.sin(a))], 1.6, I) for a in [math.radians(36 * i + 18) for i in range(10)]]; [c.l([(x, 78), (x + 7, 94)], 1.5, "stone0") for x in (188, 194, 200)]; [c.l([(x, 60), (x + 5, 74)], 1.5, "stone0") for x in (42, 48, 54)]; c.gear(pin, 8, 133, 80, k=.9); c.who("dino", 42, 134, empty="hand", mood="soft", nod=-9, hand=(-6, 38, 0))


@ev("hot_spring")
def _(c):
    c.p(c.B([(24, 112), (56, 92), (120, 86), (184, 92), (216, 112), (180, 131), (120, 135), (58, 131)]), "ash", rr=5, light=.12); m = c.E(120, 112, 82, 17); c.o(m, "teal1"); c.f(m, "teal3"); c.f(m & c.E(112, 108, 62, 10), "teal4"); [c.f(c.ring(x, y, 11, 2.6, 1.1), "teal5") for x, y in ((90, 116), (160, 118), (120, 104))]
    for x, y, R, f in ((80, 116, "green", 0), (156, 118, "ember", 1), (116, 124, "violet", 0)):
        old = c.a.copy(); lizard(c, x, y + 4, 1.7, R, bool(f)); c.a[c.yy > y - 8] = old[c.yy > y - 8]; c.f(c.ring(x, y - 7, 15, 3, 1.4) & m, "teal5"); s_ = -1 if f else 1; c.p(c.R(x - 7 + s_ * 4, y - 37, x + 7 + s_ * 4, y - 33), "bone", rr=1.4)
    for x in (62, 100, 142, 182): c.f(c.L([(x, 92), (x - 6, 74), (x + 5, 56), (x - 3, 34)], 5, 4, 1.4), "bone5", 110)
    c.rubble(126, "ash", 14, 3); c.p(c.R(196, 88, 220, 94), "red", rr=2); c.p(c.R(198, 82, 218, 88), "bone", rr=2); c.p(c.R(196, 94, 222, 112), "ash", rr=4)


@ev("silent_monastery")
def _(c):
    c.p(c.P([(0, 135), (10, 100), (40, 92), (190, 90), (214, 102), (226, 135)]), "ash", rr=9, light=.12); c.p(c.R(34, 46, 188, 92), "stone", rr=4); [c.p(c.P([(x - 6, y), (x + w / 2, y - 16), (x + w + 6, y)]), "clay", rr=4) for x, y, w in ((30, 48, 162), (74, 26, 74))]; c.p(c.R(80, 26, 142, 40), "stone", rr=3); [c.p(c.R(x, 48, x + 8, 92), "stone", rr=3, light=.15) for x in (44, 76, 138, 170)]; c.f(c.P(smooth([(86, 92), (88, 62), (111, 50), (134, 62), (136, 92)])), "stone0"); L = Cv(W, H, 111, 71, 1.06); motifs.draw(L, "bell"); c.over(L); c.at(0, 0); c.l([(114, 58), (109, 66), (116, 72), (111, 82)], 1.6, "bone0")
    def monk(s, x, y, f=0):
        with s.sub(x, y, 1.05, flip=bool(f)): s.p(s.P(smooth([(-9, 0), (-8, -16), (-4, -24)]) + smooth([(5, -24), (9, -14), (10, 0)])), "ember"); s.p(s.B([(-7, -24), (-8, -33), (0, -40), (8, -34), (9, -27), (14, -25), (12, -21), (0, -21)]), "clay"); s.p(s.B([(-7, -30), (-7, -37), (0, -42), (7, -37), (7, -31), (0, -33)]), "bone", light=.1); s.l([(5, -27), (8, -26.4)], 1.2, "bone0")
    [c.spr("pachy_monk", x, y, flip=not f, alt=lambda s, a, b, f=f: monk(s, a, b, f)) for x, y, f in ((30, 122, 0), (62, 128, 0), (160, 128, 1), (200, 124, 1))]


@ev("ember_smith")
def _(c):
    c.f(c.R(0, 84, W, 112), "ember3"); c.streaks(.63, .82, ("ember", 5), 26, (5, 14)); c.streaks(.63, .82, ("ember", 2), 16); c.p(c.P(smooth([(0, 112), (60, 106), (130, 110), (W, 104)]) + [(W, H), (0, H)]), "ash", rr=5, light=.1); c.light(170, 96, 40, ("ember", 4), 2, 40)
    with c.sub(92, 124, 1.25):
        c.p(c.L([(-22, -8), (-44, -10), (-58, -2)], 14, 9, 2), "clay"); c.p(c.B([(-24, 0), (-28, -28), (-16, -48), (8, -48), (20, -26), (18, 0)]), "clay"); c.p(c.P([(-8, -40), (16, -40), (19, 0), (-10, 0)]), "fur", light=-.05); c.p(c.B([(-10, -46), (-12, -64), (2, -74), (20, -70), (32, -60), (30, -52), (12, -46)]), "clay", light=.06); [c.f(c.E(x, y, 2.4, 1.8), "ember4") for x, y in ((-20, -30), (-22, -16), (-4, -66), (-7, -56))]; c.f(c.E(14, -62, 3), "ember5"); c.f(c.E(15, -62, 1.4), "bone0"); c.l([(14, -53), (22, -52), (30, -55)], 1.4, "clay0"); [c.p(c.P([(x, -70 + a), (x - 5, -80 + a), (x + 4, -73 + a)]), "ember") for x, a in ((-4, 2), (4, 0), (-10, 8))]
        c.p(c.L([(6, -38), (24, -48), (38, -62)], 10, 8, 7), "clay", light=.08); c.p(c.L([(34, -56), (50, -72)], 3.4), "fur"); 
        with c.sub(52, -74, rot=45): c.p(c.R(-6, -9, 6, 9), "ash", light=.25)
    with c.sub(176, 126, 1.5): c.p(c.P([(-30, -28), (18, -28), (18, -20), (8, -16), (8, -9), (14, 0), (-14, 0), (-8, -9), (-8, -16), (-18, -20)]), "ash", rr=4, light=.12); c.p(c.R(-6, -31.6, 16, -28), "glow", rr=2, light=.2)
    q = random.Random(2); [c.l([(180, 78), (180 + q.uniform(-26, 26), 78 - q.uniform(6, 34))], .6, "ember5") if i % 3 == 0 else c.f(c.E(180 + q.uniform(-30, 30), 76 - q.uniform(0, 40), 1), "ember5") for i in range(26)]


@ev("glass_garden")
def _(c):
    c.f(c.R(0, 100, W, H), "ash1"); q = random.Random(8)
    def flower(x, y, h, k):
        c.p(c.L([(x, y), (x + 3 * k, y - h * .5), (x, y - h)], 3 * k, 2 * k), "ash", light=.15)
        for a in range(0, 360, 60):
            with c.sub(x, y - h, k, rot=a + 15): m = c.P([(0, -2), (-5, -11), (0, -19), (5, -11)]); c.o(m, "stone0"); c.f(m, "ash1"); c.f(c.P([(0, -2), (-5, -11), (0, -19)]), "violet3" if a > 180 else "red3"); c.f(c.P([(-1, -8), (-3.6, -11), (0, -17)]), "red5" if a < 180 else "violet5")
        c.p(c.E(x, y - h, 3.6 * k), "ember", light=.2); [c.p(c.P([(x, y - h * .3), (x + s * 12 * k, y - h * .3 - 9 * k), (x + s * 5 * k, y - h * .3 + 1)]), "ash", light=.25) for s in (-1, 1)]
    for x, y, h, k in ((32, 108, 40, .75), (204, 108, 44, .75), (84, 110, 52, .85), (160, 110, 48, .85), (120, 122, 66, 1.35), (56, 128, 40, 1.1), (188, 128, 42, 1.1)): c.ground(x, y, 12 * k); flower(x, y, h, k)
    [c.star(q.uniform(10, 230), q.uniform(30, 120), q.choice((2, 3, 4)), "bone5") for _ in range(16)]


@ev("star_crater")
def _(c):
    c.f(c.R(0, 94, W, H), "night1"); c.light(120, 104, 90, ("violet", 3), 3, 40); c.p(c.B([(40, 112), (70, 96), (120, 90), (172, 96), (200, 112), (170, 129), (120, 134), (68, 129)]), "stone", rr=7, light=.08); c.f(c.E(120, 112, 58, 13), "stone0"); c.f(c.E(120, 116, 48, 9), "violet1"); c.light(120, 104, 36, ("ember", 5), 3, 60); [c.f(c.L([(x, 100), (x + 5, 80), (x - 4, 58), (x + 4, 32)], 6, 5, 1.6), "stone4", 100) for x in (80, 120, 158)]
    c.p(c.P(star_pts(5, 18, 9, -90, 120, 104)), "glow", light=.2, outc=tone("ember", 2)); c.f(c.E(114, 104, 1.8, 2.6), "bone0"); c.f(c.E(125, 104, 1.8, 2.6), "bone0"); c.l([(117, 111), (119.6, 109.6), (122, 111)], 1.2, "ember1"); c.f(c.E(110, 108, 2, 1), "red4"); c.f(c.E(130, 108, 2, 1), "red4"); c.rubble(128, "stone", 18, 5)


def cup(q):
    """Pip's helm the other way up, for collecting in."""
    with q.at(rot=180, dy=2, sx=.8): tin(q, 0)
    q.part(ell(0, 0, 7, 2), "steel", flat=1, line=None, shadow=0); [q.part(ell(a, b, 2.4, 1.8), "gold", amb=.1) for a, b in ((-3, -.6), (2, -1.4))]


@ev("toll_bridge")
def _(c):
    c.f(c.R(0, 100, W, H), "ember2"); c.streaks(.75, .99, ("ember", 4), 40, (5, 14)); c.streaks(.75, .99, ("ember", 5), 12); m = c.P(smooth([(-4, 74), (60, 52), (120, 46), (180, 52), (244, 74)]) + [(244, 135), (196, 135)] + smooth([(188, 124), (160, 100), (120, 94), (80, 100), (52, 124)]) + [(44, 135), (-4, 135)]); c.p(m, "stone", rr=8, light=.05); q = random.Random(3)
    for i in range(34): x = q.uniform(4, 236); y = q.uniform(60, 130); c.f((c.ring(x, y, 9, 5, 1)) & m & ~c.E(120, 76, 46, 20), "stone1")
    c.p(c.P(smooth([(-4, 66), (60, 44), (120, 38), (180, 44), (244, 66)]) + smooth([(244, 74), (180, 52), (120, 46), (60, 52), (-4, 74)])), "stone", rr=3, light=.2); [c.p(c.E(x, 72, 9, 6), "stone", rr=2, light=-.2) or c.f(c.E(x, 73, 6, 3.6), "ember5") or c.f(c.E(x + 1, 73, 2.2), "stone0") for x in (100, 140)]; c.p(c.L([(86, 60), (100, 63), (112, 69)], 5), "stone", light=.25); c.p(c.L([(154, 60), (140, 63), (128, 69)], 5), "stone", light=.25); c.p(c.B([(114, 74), (120, 66), (126, 74), (128, 82), (112, 82)]), "stone", light=.2); c.f(c.P(smooth([(100, 92), (120, 85), (140, 92)]) + smooth([(140, 95), (120, 89), (100, 95)])), "stone0"); c.who("hyrax", 32, 63, shadow=False, bare=True, hand=(-6, 46, 0), hold=cup); [c.p(c.L([(x, 47 + abs(x - 120) * .07), (x, 30 + abs(x - 120) * .07)], 5), "stone", light=.1) for x in (80, 160, 200)]


@ev("mask_seller")
def _(c):
    c.f(c.R(0, 112, W, H), "violet1"); c.ground(146, 124, 60); c.p(c.R(92, 84, 204, 108), "fur", rr=3); c.p(c.R(96, 24, 200, 82), "fur", rr=3, light=-.2); c.p(c.P([(86, 26), (98, 8), (198, 8), (210, 26)]), "red", rr=4); [c.f(c.P([(98 + i * 16.6, 9), (106 + i * 16.6, 9), (104 + i * 18.6 - 6, 25), (92 + i * 19.4, 25)]), "gold4") for i in (0, 2, 4)]
    for i, (x, y, R) in enumerate(((112, 44, "white"), (136, 42, "red"), (160, 44, "teal"), (184, 42, "gold"), (124, 68, "violet"), (148, 68, "bone"), (172, 68, "green"))):
        c.p(c.B([(x - 9, y - 9), (x, y - 11), (x + 9, y - 9), (x + 7, y + 6), (x, y + 11), (x - 7, y + 6)]), R); [c.f(c.arc(x + s * 3.8, y - 1.4, 2.2, 180, 360, 1.4), "bone0") for s in (-1, 1)]; c.f(c.P(smooth([(x - 5, y + 3), (x, y + 5), (x + 5, y + 3)]) + smooth([(x + 5, y + 3), (x, y + 9), (x - 5, y + 3)])), "bone0")
    for x in (114, 184): c.p(c.E(x, 114, 13), "fur", rr=3); [c.l([(x - 10 * math.cos(a), 114 - 10 * math.sin(a)), (x + 10 * math.cos(a), 114 + 10 * math.sin(a))], 2, "fur4") for a in (0, 1.05, 2.1)]; c.p(c.E(x, 114, 3), "gold")
    c.ground(56, 128, 26); c.p(c.P(smooth([(26, 130), (30, 92), (44, 62), (58, 52)]) + smooth([(58, 52), (74, 62), (82, 92), (86, 130)])), "violet", light=-.05); c.f(c.B([(48, 66), (60, 58), (70, 68), (68, 84), (52, 84)]), "stone0"); c.p(c.B([(51, 67), (61, 62), (69, 68), (67, 80), (60, 84), (53, 79)]), "white", light=.1); [c.f(c.arc(x, 72, 2, 180, 360, 1.3), "bone0") for x in (56, 65)]; c.l([(55, 77), (60, 80), (66, 77)], 1.4, "red2"); c.p(c.L([(74, 92), (90, 88), (96, 80)], 8, 6), "violet", light=.1)


# ---------- any / party / blessing
@ev("tortoise")
def _(c): c.light(120, 60, 100, ("ember", 5), 2, 26); c.ground(112, 126, 82, 110); tortoise(c, 104, 126, 1.24); c.rubble(131, "gold", 8, 4)


@ev("tortoise_again")
def _(c): c.f(c.P(smooth([(20, 135), (70, 112), (150, 102), (190, 84), (160, 72)]) + smooth([(176, 70), (214, 82), (190, 106), (130, 116), (90, 135)])), "gold4"); c.ground(160, 92, 40); tortoise(c, 154, 92, .72); c.who("dino", 32, 131, nod=-4); c.who("hyrax", 94, 134, nod=-4, mood="soft")


@ev("weather_vendor")
def _(c):
    [c.p(c.R(x, 20, x + 6, 128), "fur", rr=2) for x in (28, 206)]; c.p(c.P([(14, 32), (30, 8), (210, 8), (226, 32)]), "blue", rr=4); [c.f(c.P([(30 + i * 30, 9), (45 + i * 30, 9), (32 + i * 35.3, 31), (14 + i * 35.3, 31)]), "bone5") for i in range(0, 6)]; c.p(c.R(20, 98, 220, 130), "fur", rr=3); c.p(c.R(16, 94, 224, 101), "fur", rr=2, light=.15); c.p(c.L([(32, 40), (208, 40)], 3), "fur")
    def jar(x, y, k, kind):
        g = c.B([(x - 12 * k, y - 14 * k), (x + 12 * k, y - 14 * k), (x + 13 * k, y), (x + 11 * k, y + 14 * k), (x - 11 * k, y + 14 * k), (x - 13 * k, y)]); c.o(g, "blue1"); c.f(g, {"storm": "night2", "sun": "blue4", "snow": "steel3", "rain": "blue2", "dusk": "violet2"}[kind]); 
        if kind == "sun" or kind == "dusk": c.p(c.E(x, y, 5.6 * k), "ember", light=.25, outc=tone("ember", 2))
        else: cloud(c, [(x - 5 * k, y - 3 * k, 4 * k), (x + 1 * k, y - 6 * k, 5 * k), (x + 6 * k, y - 3 * k, 4 * k)], "stone" if kind == "storm" else "white", light=.1)
        if kind == "storm": c.f(c.P([(x + 2 * k, y), (x - 4 * k, y + 7 * k), (x, y + 7 * k), (x - 2 * k, y + 13 * k), (x + 5 * k, y + 4 * k), (x + 1 * k, y + 4 * k)]), "ember5")
        if kind == "snow": [c.f(c.E(x + a * k, y + b * k, 1), "bone5") for a, b in ((-6, 4), (0, 7), (5, 3), (-3, 11), (6, 10))]
        if kind == "rain": [c.l([(x + a * k, y + 3 * k), (x + (a - 2) * k, y + 9 * k)], 1, "blue5") for a in (-5, 0, 5)]
        c.f(c.L([(x - 9 * k, y - 8 * k), (x - 9.6 * k, y + 5 * k)], 2 * k), "bone5"); c.p(c.R(x - 9 * k, y - 20 * k, x + 9 * k, y - 14 * k), "fur", rr=2)
    for x, k in ((50, "snow"), (86, "sun"), (154, "storm"), (190, "rain")): c.l([(x, 40), (x, 46)], 1.2, "bone3"); jar(x, 62, .78, k)
    [jar(x, 80, .98, k) for x, k in ((56, "storm"), (88, "dusk"), (156, "snow"), (188, "sun"))]; c.spr("ice_wisp", 122, 95, shadow=False, alt=lambda s, x, y: lizard(s, x, y, 1.8, "teal"))


@ev("rope_bridge")
def _(c):
    c.f(c.R(54, 60, 190, H), "stone0"); c.f(c.R(70, 84, 176, H), "night0"); c.p(c.P(smooth([(0, 84), (40, 82), (62, 88)]) + smooth([(62, 88), (56, 112), (60, 135)]) + [(0, 135)]), "stone", rr=8, light=.1); c.p(c.P([(240, 135), (182, 135)] + smooth([(182, 135), (188, 112), (180, 88)]) + smooth([(180, 88), (206, 80), (240, 82)])), "stone", rr=8, light=.1)
    Y = lambda t: 88 + 26 * math.sin(math.pi * t); [c.p(c.P([(X, Y(t) + 1), (X + 6, Y(t + .05) + 1), (X + 6, Y(t + .05) + 7), (X, Y(t) + 7)]), "clay", rr=2, light=.08 * (i % 2)) for i, t in enumerate(np.linspace(0, .95, 15)) for X in [62 + 118 * t] if i not in (6, 7, 11)]
    for dy in (-18, 0): c.f(c.L([(62 + 118 * t, Y(t) + dy * (1 - .2 * math.sin(math.pi * t))) for t in np.linspace(0, 1, 13)], 1.8), "bone3")
    [c.l([(62 + 118 * t, Y(t) - 15), (62 + 118 * t, Y(t))], 1, "bone2") for t in np.linspace(.08, .92, 10)]; [c.l([(118 + a, 96), (118 + a * 1.8, 104)], 1, "bone4") for a in (-3, 0, 3)]; [c.p(c.R(x, 58, x + 6, 90), "fur", rr=2) for x in (58, 178)]; c.who("dino", 32, 87, empty="hand", hand=(-1, 47, 0)); c.who("hyrax", 212, 85, right=False, mood="soft", empty=True, hand=(1, 48, 0))


@ev("campfire_stories")
def _(c):
    c.f(c.E(120, 126, 150, 34), "night1"); c.light(120, 106, 100, ("ember", 2), 4, 34)
    for x, d in ((48, -1), (190, 1)): c.f(c.P([(x - 12, 122), (x + 12, 122), (x + d * 70, 135), (x + d * 40, 135)]), "night0", 150)
    c.who("mammoth", 122, 106, empty=True, mood="soft"); c.who("ptero", 74, 112, empty=True, anim="cast", i=0, mood="laugh"); c.who("hyrax", 172, 112, right=False, empty=True, mood="laugh"); c.who("dino", 32, 130, empty="hand", mood="soft"); c.who("seal", 210, 130, right=False, empty="hand", mood="soft"); campfire(c, 120, 128, 1.15)


@ev("vault_of_hands")
def _(c):
    c.p(c.P(smooth([(44, 135), (44, 60), (70, 18), (120, 4), (170, 18), (196, 60), (196, 135)])), "stone", rr=9, light=.1); d = c.P(smooth([(62, 135), (62, 66), (84, 32), (120, 22), (156, 32), (178, 66), (178, 135)])); c.o(d, "stone0"); c.p(d, "stone", rr=5, light=-.12); c.f(c.R(119, 22, 121, 135), "stone0"); q = random.Random(1)
    for x, y, col in ((86, 84, "ember"), (154, 84, "blue"), (120, 56, "fern")): c.light(x, y, 26, (col, 3), 2, 70); c.f(c.ring(x, y, 21, 21, 1.6), col + "4")
    I = lambda k: k + "5"; c.f(c.E(86, 92, 7, 6), I("ember")); [c.f(c.L([(86 + a * .5, 88), (86 + a, 74 + abs(a) * .3)], 5, 1.4), I("ember")) for a in (-11, 0, 11)]; c.f(c.P(smooth([(146, 98), (142, 82), (150, 70), (162, 70), (168, 84), (162, 98)])), I("blue")); [c.f(c.L([(150 + i * 5, 76), (149 + i * 5, 96)], 1.2), "blue3") for i in range(3)]; c.f(c.E(120, 60, 5, 4.4), I("fern")); [c.f(c.E(120 + a, b, 2, 2.6), I("fern")) for a, b in ((-6.6, 54), (-2.4, 50), (2.4, 50), (6.6, 54))]
    [c.f(c.ring(120, 112, r, r, 1.4), "stone3") for r in (12, 8)]; c.f(c.E(120, 112, 3), "stone0"); c.rubble(133, "stone", 12, 2)


@ev("one_umbrella")
def _(c):
    c.dark(110); c.f(c.R(0, 112, W, H), "moss0"); c.streaks(.84, .99, ("teal", 3), 16); c.who("dino", 58, 128, empty="hand"); c.who("ptero", 186, 130, right=False, empty=True, bare=True, mood="soft"); c.who("seal", 152, 129, right=False, empty="hand", bare=True, anim="blink"); c.who("hyrax", 96, 133, empty=True, mood="soft", hand=(9, 46, 0)); c.p(c.L([(116, 40), (117, 96)], 4), "ivory")
    m = c.P(smooth([(26, 56), (52, 24), (104, 6), (160, 10), (204, 36), (218, 62)]) + smooth([(218, 62), (180, 50), (150, 56), (118, 46), (88, 56), (60, 48), (26, 56)])); c.p(m, "green"); c.l([(40, 46), (110, 18), (206, 52)], 2, "fern5"); [c.l([(x, y), (x + a, y + 26)], 1.3, "fern2") for x, y, a in ((78, 28, -14), (108, 20, -4), (140, 24, 8), (170, 34, 14))]; q = random.Random(7); k = c.down(m); under = np.cumsum(k, 0) > 0; t = Cv(W, H, 0, 0)
    for _ in range(170): x, y, L = q.uniform(-10, W + 10), q.uniform(-10, H), q.uniform(5, 11); t.flat(t.L([(x, y), (x - L * .3, y + L)], 1), tone("steel", 4))
    c.put((t.a[..., 3] > 0) & ~under, tone("steel", 4), 190); [c.f(c.ring(q.uniform(0, W), q.uniform(118, 133), 5, 1.6, 1), "steel3") for _ in range(12)]; [c.f(c.E(x, y, 1.4, 2.2), "blue5") for x, y in ((26, 64), (218, 70), (90, 62), (150, 62))]


@ev("three_way_oath")
def _(c):  # a claw, a paw and a flipper, one on top of the other
    c.who("hyrax", 120, 112, empty=True, mood="soft", nod=4, hand=(27, 52, 0)); c.p(c.B([(62, 130), (66, 112), (96, 105), (150, 105), (176, 112), (180, 130), (120, 135)]), "stone", rr=8, light=.1)
    for n, x, y, k in (("meal", 86, 113, .46), ("berry", 158, 114, .4)): c.m(n, x, y, k, shadow=False)
    c.who("dino", 50, 131, empty="hand", mood="soft", hand=(-36, 37, 0)); c.who("seal", 190, 131, right=False, empty="hand", mood="soft", hand=(-34, 35, 0))
    c.p(c.L([(134, 95), (128, 98), (121, 101)], 8, 7), "fur", light=.12)
    [c.l([(120 + 10 * math.cos(a), 14 + 10 * math.sin(a)), (120 + 16 * math.cos(a), 14 + 16 * math.sin(a))], 1.6, "ember5") for a in [math.radians(45 * i) for i in range(8)]]; c.m("heart", 120, 14, .4, shadow=False)


from icons import col
for part in ("events_regions.py", "events_stories.py"): exec(compile((__import__("pathlib").Path(__file__).with_name(part)).read_text(), part, "exec"))


def generic(c, d): c.m("star", 120, 70, 2)


def scene(d):
    bg, *rest = d["art"].split(" ", 1); c = Ev(W, H, zlib.crc32(d["id"].encode())); c.at(0, 0)
    if d["id"] == "lighthouse": BG["night"](c); c.grad([("night", 3), ("blue", 2), ("blue", 1), ("blue", 0)], .66, 1.01); c.streaks(.68, .98, ("blue", 4), 30)
    else: BG.get(bg, BG["jungle"])(c)
    if d["id"] in E: E[d["id"]](c)
    else: print("  no staging:", d["id"], "|", d["art"], file=sys.stderr); generic(c, d)
    c.at(0, 0); c.vignette(80); c.a[..., 3] = 255; return c.img()


def main():
    out = ASSETS / "events"; out.mkdir(parents=True, exist_ok=True); res = []
    for d in load("events"): im = scene(d); im.convert("RGB").save(out / f"{d['id']}.png"); res.append((d["id"], im))
    c = Ev(W, H, 7); BG["dawn"](c); c.vignette(80); c.img().convert("RGB").save(out / "missing.png"); return res


if __name__ == "__main__":
    r = main()
    for i in range(0, len(r), 15): sheet([x for _, x in r[i:i + 15]], 3, 3, labels=[n for n, _ in r[i:i + 15]]).save(f"/tmp/claude-0/s/374069056450/scratchpad/art2/events{i // 15}.png")
    print(len(r))
