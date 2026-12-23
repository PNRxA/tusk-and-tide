"""Creature registry, pose/animation model and shared anatomy helpers.

Creatures are drawn as functions draw(c, p) in frame coordinates, always FACING LEFT with the
ground at the bottom of the frame. Heroes register with flip=True, which mirrors the geometry
but keeps the light top-left. p (Pose) drives animation parameters.
"""
import math
from functools import lru_cache

from px import *  # noqa: F401,F403
from px import KEYS, RID, Canvas, _hash, _sh

REG = {}
GROWN = {}           # the first, grown-up heroes, see grownups.py
PAD, TOP = 58, 30    # generous working margins; frames() crops them away again


class Pose:
    def __init__(self, anim="idle", i=0):
        self.anim, self.i = anim, i
        self.alt = False                            # second outfit, for heroes
        self.mood = ""                              # pictures only: "soft" (tender eyes), "laugh"
        self.bare = False                           # pictures only: without hat, helm or armour
        self.empty = False                          # pictures only: nothing in the hands (the gang); "hand" puts down only the
        #                                             weapon, "guard" only the shield, "all" also the bag of Pip or Kite
        self.hold = None                            # pictures only: fn(canvas) in the hand instead of their own (the gang)
        self.hand = None                            # pictures only: (x, y, rot) of the weapon hand (the gang)
        self.nod = 0.0                              # pictures only: degrees the head is bowed
        self.pose = ""                              # pictures only: "lie" (Rexa, chin on the ground), "fly" (Kite)
        self.trunk = None                           # pictures only: four (x, y, r) for Hilda's trunk
        self.extra = None                           # pictures only: fn(canvas), drawn last in the figure's own coordinates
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
    def armed(self):
        return self.empty in (False, "guard")

    @property
    def guarded(self):
        return self.empty in (False, "hand")

    @property
    def wind(self):
        return max(0.0, -self.atk)

    @property
    def hit(self):
        return max(0.0, self.atk)


def creature(cid, w, h, flip=False, cast=False, rim=None, lunge=6, lean=0.10, breathe=0.022, group="", fly=False, shade=5, alt=False, reg=REG):
    def deco(fn):
        reg[cid] = dict(fn=fn, w=w + PAD * 2, pad=PAD, h=h + TOP, top=TOP, flip=flip, cast=cast, rim=rim, lunge=lunge, lean=lean, breathe=breathe, group=group, fly=fly, shade=shade, alt=alt)
        return fn
    return deco


def old(cid):
    """The id under which a picture finds the grown-up drawing of a hero; any other creature keeps its own."""
    return "old:" + cid if cid in GROWN else cid


def rec(cid):
    return GROWN[cid[4:]] if cid.startswith("old:") else REG[cid]


ANIMS = [("idle", 4, 6.25), ("attack", 3, 9), ("hurt", 1, 5), ("blink", 1, 8)]


def render(cid, anim="idle", i=0):
    r = rec(cid)
    c = Canvas(r["w"], r["h"], flip=r["flip"])
    p = Pose(anim, i)
    p.alt = r["alt"]
    g, cx = r["h"] - r["top"], r["w"] / 2
    dx = p.wind * r["lunge"] * 0.5 - p.hit * r["lunge"] + p.hurt * 3
    sh = (p.hit - p.wind * 0.7 - p.hurt * 1.1) * r["lean"]
    sy = 1 + p.b * r["breathe"] * (0 if r["fly"] else 1) - p.wind * 0.05 - p.hurt * 0.04 + p.cast * 0.02
    dy = (p.q * 1.5 if r["fly"] else 0)
    with c.at(dx=dx + r["pad"], dy=dy + r["top"], cx=cx - r["pad"], cy=g, sx=1 + (1 - sy) * 0.6, sy=sy, shear=sh):
        r["fn"](c, p)
    if r["shade"]:
        c.ground_shade(r["h"] - r["shade"], r["h"])
    if r["rim"]:
        c.rim(*r["rim"])
    c.finish()
    return c


class Big(Canvas):
    """A canvas for figures drawn at twice their size in full-screen pictures: shapes scale as vectors,
    hand-placed pixels grow through EPX so eyes and claws keep round corners."""

    def _dot(self, X, Y, r, l, fix=True):
        for a in (0, 1):
            for b in (0, 1):
                if 0 <= X + a < self.w and 0 <= Y + b < self.h:
                    self.ramp[Y + b, X + a], self.lev[Y + b, X + a], self.fix[Y + b, X + a] = r, l, fix

    def px(self, x, y, ramp, lev, over=False):
        V = self.tf(np.array([[x + .5, y + .5]]))[0]
        X, Y = int(math.floor(V[0])) - 1, int(math.floor(V[1])) - 1
        if not over or (0 <= X < self.w and 0 <= Y < self.h and self.ramp[Y, X] >= 0):
            self._dot(X, Y, RID[ramp], lev)

    def stamp(self, x, y, rows, keys=None, over=False):
        V = self.tf(np.array([[x + .5, y + .5]]))[0]
        X, Y = int(math.floor(V[0])) - 1, int(math.floor(V[1])) - 1
        n = max(len(q) for q in rows)
        g = np.array([[" "] * (n + 2)] + [[" "] + list(q.ljust(n).replace(".", " ")) + [" "] for q in rows] + [[" "] * (n + 2)])
        for j in range(1, g.shape[0] - 1):
            for i in range(1, n + 1):
                A, B, C, D, P = g[j - 1, i], g[j, i + 1], g[j, i - 1], g[j + 1, i], g[j, i]
                q = (A if C == A and C != D and A != B else P, B if A == B and A != C and B != D else P,
                     C if D == C and D != B and C != A else P, D if B == D and B != A and D != C else P)
                for k, ch in enumerate(q):
                    if ch == " ":
                        continue
                    r, l = (keys or {}).get(ch) or KEYS[ch]
                    u, v = (i - 1) * 2 + k % 2, (j - 1) * 2 + k // 2
                    a, b = X + (1 - u if self.flip else u), Y + v
                    if 0 <= a < self.w and 0 <= b < self.h and not (over and self.ramp[b, a] < 0):
                        self.ramp[b, a], self.lev[b, a], self.fix[b, a] = RID[r], l, True

    def line(self, pts, ramp, lev, smooth=False, over=False, fixed=True, w=1):
        Canvas.line(self, pts, ramp, lev, smooth, over, fixed, w * 2)
        if lev < 4:
            with self.at(dx=.5):
                Canvas.line(self, pts, ramp, lev, smooth, over, fixed, w * 2)


def big(cid, anim="idle", i=0, right=True, mood="", bare=False, alt=None, tweak=None):
    """A creature at twice its size for pictures. right: which way it looks. tweak(pose) may adjust the pose."""
    r = rec(cid)
    c = Big(r["w"] * 2, r["h"] * 2, flip=right)
    p = Pose(anim, i)
    p.alt, p.mood, p.bare = r["alt"], mood, bare
    if tweak:
        tweak(p)
    g, cx = r["h"] - r["top"], r["w"] / 2
    with c.at(sx=2):
        with c.at(dx=r["pad"], dy=r["top"], cx=cx - r["pad"], cy=g, sy=1 + p.b * r["breathe"]):
            r["fn"](c, p)
            if p.extra:
                p.extra(c)
    if r["shade"]:
        c.ground_shade(c.h - r["shade"] * 2, c.h)
    c.finish()
    return c


def anims_of(cid):
    return ANIMS + ([("cast", 2, 6)] if rec(cid)["cast"] else [])


def frames(cid):
    """All frames, cropped to a common box that keeps the ground at the bottom and the centre in the centre.
    Returns (w, h, body_box_of_idle0, {anim: [Image]})."""
    cs = {n: [render(cid, n, i) for i in range(k)] for n, k, _ in anims_of(cid)}
    m = np.any([c.ramp >= 0 for v in cs.values() for c in v], 0)
    H, W = m.shape
    xs, ys = np.where(m.any(0))[0], np.where(m.any(1))[0]
    half = int(min(W // 2, max(W / 2 - xs.min(), xs.max() + 1 - W / 2) + 1))
    y0, x0, x1 = max(0, int(ys.min()) - 1), W // 2 - half, W // 2 + half
    b = cs["idle"][0].ramp >= 0
    bx, by = np.where(b.any(0))[0], np.where(b.any(1))[0]
    box = [int(bx.min()) - x0, int(by.min()) - y0, int(bx.max() - bx.min()) + 1, int(by.max() - by.min()) + 1]
    clip = bool(m[:, 0].any() or m[:, -1].any() or m[0].any())
    if clip:
        print("clipped:", cid)
    return x1 - x0, H - y0, box, {n: [c.image().crop((x0, y0, x1, H)) for c in v] for n, v in cs.items()}


def strip(cid):
    """The whole sheet, one animation per row, and what sprites.json says about it."""
    w, h, box, fr = frames(cid)
    fps = {n: f for n, _, f in anims_of(cid)}
    im = Image.new("RGBA", (w * max(len(v) for v in fr.values()), h * len(fr)))
    meta = {}
    for r, (n, v) in enumerate(fr.items()):
        meta[n] = {"row": r, "frames": len(v), "fps": fps[n]}
        for k, f in enumerate(v):
            im.paste(f, (k * w, r * h))
    return im, {"w": w, "h": h, "box": box, "anims": meta}


@lru_cache(None)
def old_strip(cid):
    """strip() of a grown-up hero for the pictures that paste sprites, or None for any other creature."""
    from . import load
    load()
    return strip(old(cid)) if cid in GROWN else None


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


def dleg(c, x, y, g, s, ramp, foot=1.0, step=0.0, claw=True, sickle=False, **kw):
    """Digitigrade hind leg: hip (x, y), ground y=g, s = thigh radius."""
    h = g - y
    ax, ay = x + s * 0.5 + step, g - h * 0.24
    fx = x - s * 0.1 + step
    L = s * 1.15 * foot
    c.part(limb([(x, y, s), (x - s * 0.55 + step * .5, y + h * 0.45, s * 0.52), (ax, ay, s * 0.33), (fx, g - s * 0.32, s * 0.32)])
           | limb([(fx + s * .2, g - s * .34, s * .34), (fx - L, g - s * .28, s * .28)], smooth=False), ramp, **kw)
    if claw:
        for k in range(3):
            c.stamp(fx - L - s * .2 + k * max(2, L * .42), g - 2, ["w", "W"])
    if sickle:
        c.stamp(fx - L * .3, g - s * .3 - 5, ["ww.", ".Ww", ".Ww", ".w."])


def spikes(c, pts, ramp, l=5, w=4, ang=-90, **kw):
    """Row of triangular spikes at the given (x, y[, length[, angle]]) points."""
    for p in pts:
        x, y = p[0], p[1]
        L = p[2] if len(p) > 2 else l
        a = math.radians(p[3] if len(p) > 3 else ang)
        ux, uy = math.cos(a), math.sin(a)
        c.part(poly([(x - uy * w / 2, y + ux * w / 2), (x + ux * L, y + uy * L), (x + uy * w / 2, y - ux * w / 2), (x - ux * 2, y - uy * 2)]), ramp, **kw)


def glow_dot(c, x, y, ramp="ember", r=1):
    c.part(ell(x, y, r + .8), ramp, flat=4, line=None, shadow=0, fixed=True)
    c.part(ell(x, y, r * .6), ramp, flat=5, line=None, shadow=0, fixed=True)


def drops(c, pts, ramp, p=None, lev=4):
    for k, (x, y) in enumerate(pts):
        o = ((p.i if p and p.anim == "idle" else 0) + k) % 4
        c.stamp(x, y + o * 1.5, ["a", "b"] if k % 2 else [".a", "ba"], keys={"a": (ramp, lev), "b": (ramp, 5)})
