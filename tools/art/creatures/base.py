"""Creature registry, pose/animation model and shared anatomy helpers.

Creatures are drawn as functions draw(c, p) in frame coordinates, always FACING LEFT with the
ground at the bottom of the frame. Heroes register with flip=True, which mirrors the geometry
but keeps the light top-left. p (Pose) drives animation parameters.
"""
import math

from px import *  # noqa: F401,F403
from px import Canvas

REG = {}


class Pose:
    def __init__(self, anim="idle", i=0):
        self.anim, self.i = anim, i
        k = i if anim == "idle" else 0
        self.b = [0.0, 0.6, 1.0, 0.4][k]            # breath in
        self.s = [0.0, 1.0, 0.0, -1.0][k]           # sway
        self.q = [1.0, 0.0, -1.0, 0.0][k]           # sway, quarter phase off
        self.atk = 0.0                              # -1 wind-up .. 1 strike
        self.hurt = 0.0
        self.cast = 0.0
        self.mouth = 0.0
        self.blink = anim == "blink"
        if anim == "attack":
            self.atk = [-1.0, 1.0, 0.35][i]
            self.mouth = [0.45, 1.0, 0.3][i]
            self.b = [1.0, 0.0, 0.2][i]
            self.s = [1.0, -1.0, 0.0][i]
        elif anim == "hurt":
            self.hurt, self.mouth, self.s, self.blink = 1.0, 0.5, 1.0, True
        elif anim == "cast":
            self.cast = [0.6, 1.0][i]
            self.b = 1.0
            self.mouth = [0.2, 0.7][i]

    @property
    def wind(self):
        return max(0.0, -self.atk)

    @property
    def hit(self):
        return max(0.0, self.atk)


def creature(cid, w, h, flip=False, cast=False, rim=None, lunge=6, lean=0.10, breathe=0.022, group="", fly=False, shade=5, pad=8):
    def deco(fn):
        REG[cid] = dict(fn=fn, w=w + pad * 2, pad=pad, h=h, flip=flip, cast=cast, rim=rim, lunge=lunge, lean=lean, breathe=breathe, group=group, fly=fly, shade=shade)
        return fn
    return deco


ANIMS = [("idle", 4, 6.25), ("attack", 3, 9), ("hurt", 1, 5), ("blink", 1, 8)]


def render(cid, anim="idle", i=0):
    r = REG[cid]
    c = Canvas(r["w"], r["h"], flip=r["flip"])
    p = Pose(anim, i)
    g, cx = r["h"], r["w"] / 2
    dx = p.wind * r["lunge"] * 0.5 - p.hit * r["lunge"] + p.hurt * 3
    sh = (p.hit - p.wind * 0.7 - p.hurt * 1.1) * r["lean"]
    sy = 1 + p.b * r["breathe"] * (0 if r["fly"] else 1) - p.wind * 0.05 - p.hurt * 0.04 + p.cast * 0.02
    dy = (p.q * 1.5 if r["fly"] else 0)
    with c.at(dx=dx + r["pad"], dy=dy, cx=cx - r["pad"], cy=g, sx=1 + (1 - sy) * 0.6, sy=sy, shear=sh):
        r["fn"](c, p)
    if r["shade"]:
        c.ground_shade(g - r["shade"], g)
    if r["rim"]:
        c.rim(*r["rim"])
    c.finish()
    return c


# ---------------------------------------------------------------- anatomy helpers
def eye(c, x, y, iris="y", size=5, mood="angry", blink=False, lid="k"):
    """Hand-drawn eyes looking left. (x, y) = top-left of the eye."""
    if blink:
        w = {3: 3, 4: 4, 5: 5, 6: 6, 7: 7}[size]
        c.stamp(x, y + size // 2, ["k" * w])
        c.stamp(x + w - 1, y + size // 2 + 1, ["k"])
        return
    E = {
        (3, "angry"): ["k..", "ikk", "ik."],
        (3, "calm"): ["kkk", "ikw", "ik."],
        (4, "angry"): ["kk..", "wikk", "wkik", ".kk."],
        (4, "calm"): [".kk.", "wkik", "kkik", ".ii."],
        (5, "angry"): ["kk...", "wikkk", "wkkik", "ikkik", ".kkk."],
        (5, "calm"): [".kkk.", "wikik", "wkkik", "ikkik", ".kkk."],
        (6, "angry"): ["kkk...", "wwikkk", "wkkiik", "wkkiik", ".iiik.", "..kk.."],
        (6, "calm"): [".kkkk.", "wwiiik", "wkkiik", "wkkiik", "wiiiik", ".kkkk."],
        (7, "angry"): ["kkkk...", "wwwikkk", "wkwkiik", "wkkkiik", "wkkkiik", ".wiiik.", "..kkk.."],
        (7, "calm"): [".kkkkk.", "wwwiiik", "wkwkiik", "wkkkiik", "wkkkiik", "wwiiik.", ".kkkk.."],
    }[(size, mood)]
    c.stamp(x, y, [r.replace("k", lid) if lid != "k" else r for r in E], keys={"i": iris} if isinstance(iris, tuple) else {"i": KEYS[iris]})


def leg(c, pts, ramp, foot=None, claws=0, **kw):
    """Limb + foot. foot=(x, y, len, r): pad extending left from (x,y)."""
    sh = limb(pts)
    if foot:
        x, y, L, r = foot
        sh = sh | limb([(x, y, r), (x - L, y + 0.4, r * 0.85)], smooth=False)
    c.part(sh, ramp, **kw)
    if foot and claws:
        x, y, L, r = foot
        for k in range(claws):
            fx = x - L - r * 0.6 + k * max(2.0, L / claws)
            c.stamp(fx, y + r - 1.6, ["W", "b"] if k else ["W.", "wb"])


def teeth(c, pts, step=3, l=2, up=False, big=()):
    """Row of teeth along a polyline."""
    V = np.array(pts, float)
    n, k = 0, 0.0
    for a, b in zip(V, V[1:]):
        L = np.hypot(*(b - a))
        while k < L:
            q = a + (b - a) * k / L
            ll = l + (2 if n in big else 0)
            for j in range(ll):
                c.px(q[0], q[1] + (-j if up else j), "bone", 5 if j < ll - 1 else 4)
            if ll > 1:
                c.px(q[0] + 1, q[1], "bone", 4)
            n += 1
            k += step
        k -= L
