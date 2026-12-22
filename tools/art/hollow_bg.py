"""Inside the Hollow Star, and the mountain seen from above itself."""
import math
import random

import numpy as np

from endings import BG, H, P, W, bayer, bg, dim, glow, new, pool, ramp_sky, shadow, vignette
from px import *  # noqa: F401,F403
from px import _hash, _sh

STONE = "a2near"
GLOW = [("bone", 5), ("gold", 5), ("a7sky", 5), ("a7sky", 4), ("a7sky", 3), ("a7sky", 2), ("a7sky", 1), ("a7sky", 0), ("a2near", 3), ("a2near", 2), ("a2near", 1), ("a2near", 0)]


def vault(c, cx, ys, a, k=.7):
    """Mask of a pointed opening: half-width a, springing at ys, two arcs meeting at the top."""
    x = np.abs(c.X - cx)
    return np.where(c.Y >= ys, x < a, np.hypot(x + k * a, c.Y - ys) < a * (1 + k))


def slip(c, x, y0, y1, k, r):
    """Something wished for, on a thread."""
    c.line([(x, y0), (x, y1)], STONE, 4 if k % 3 == 0 else 3, fixed=False)
    t = k % 7
    if t in (0, 1, 2):
        s = r.choice((-1, 0, 1))
        c.part(poly([(x - 3, y1 + s), (x + 4, y1 - s), (x + 4, y1 + 9 - s), (x - 3, y1 + 9 + s)]), "bone", flat=4 if t else 5, line="full", shadow=0)
        c.line([(x - 1, y1 + 3), (x + 2, y1 + 3)], ("red", "violet", "teal")[t], 2); c.line([(x - 1, y1 + 6), (x + 1, y1 + 6)], ("red", "violet", "teal")[t], 2)
    elif t == 3:
        c.part(ell(x, y1 + 4, 4, 4), "gold", con=1.2, line="full"); c.px(x, y1 + 4, "gold", 2)
    elif t == 4:
        c.stamp(x - 1, y1, [".yy", "y.y", ".yy", ".y.", ".y.", ".yy", ".y.", ".yy"])
    elif t == 5:
        c.stamp(x - 3, y1 + 1, [".kkkkk.", "kOOeOOk", "kOeweOk", "kOOeOOk", ".kkkkk."]); glow(c, x, y1 + 3, 22, 18)
    else:
        c.stamp(x - 3, y1, ["..kkk..", ".kpPPk.", "kpPkPPk", "kpPPPPk", ".kpPPk.", "..kkk.."])


def shard(c, x, y, r, sd, ramp=STONE, amb=.0):
    """A floating stone, warm on the side that looks at the door."""
    m = c.part(poly([(x - r, y - r * .25), (x - r * .6, y - r * .6), (x + r * .4, y - r * .55), (x + r, y - r * .2), (x + r * .55, y + r * .4), (x + r * .1, y + r * 1.1), (x - r * .4, y + r * .5)]), ramp, lo=0, hi=4, tex=rock(max(5, r * .5), .5, .2, sd), line=None, amb=amb)
    s = 1 if x < W / 2 else -1
    e = m & ~_sh(m, -s, 0); c.ramp[e], c.lev[e] = RID["a7sky"], 3
    e = m & ~_sh(m, 0, 1); c.ramp[e], c.lev[e] = RID["a7sky"], 4


def floor_(c, y, cx, seed, warm=110):
    """Polished flagstones that remember the light above them."""
    m = c.Y >= y
    z = np.maximum(c.Y - y, 0) + 4.0
    u = (c.X - cx) / (z * .05 + .55)
    v = 2.2 - z / 60.0 + (fbm(u + 400, z * 1.2, 20, seed) - .5) * 1.8
    c.bands(np.clip(v, 0, 4), STONE, m, .4)
    c.lev[m & (np.abs((u / 38.0) % 1 - .5) > .49)] -= 1
    row = np.log(np.maximum(z, 1)) * 3.1
    c.lev[m & (row % 1 < .1 * 6 / np.maximum(z, 6) * 6)] -= 1
    c.lev = np.maximum(c.lev, 0)
    w = m & (noise(c.X * .32, c.Y * 2.4, 6, seed + 3) > .42 + z / 420.0 + np.abs(c.X - cx) / (warm + z * .7) * .4)
    lev = np.clip(np.floor(4.2 - np.abs(c.X - cx) / (warm * .55 + z * .3) - z / 62.0 + bayer(c)), 1, 4).astype(int)
    c.ramp[w] = RID["a7sky"]; c.lev[w] = lev[w]
    c.fill(m & (c.Y < y + 2), "a7sky", 4); d = np.abs(c.X - cx) > 170; c.fill(m & (c.Y < y + 2) & d, STONE, 4)


@bg
def hollow_star():
    """A cathedral of cooled light. The nave is hung with everything anybody ever wished on it."""
    c = new()
    CX = 330
    r = random.Random(41)
    d = np.hypot((c.X - CX) / 1.0, (c.Y - 168) / 1.25)
    ramp_sky(c, d / 13.0 + (fbm(c.X, c.Y, 24, 3) - .5) * 1.6, GLOW, None, .8)
    # far end: a door too bright to look at
    c.fill(vault(c, CX, 172, 13), "bone", 5)
    arches = [(33, 176, 0), (52, 172, 1), (80, 166, 2), (120, 156, 3), (178, 140, 4), (262, 118, 5)]
    ang = np.arctan2(c.Y - 170, c.X - CX)
    for a, ys, i in arches:
        op = vault(c, CX, ys, a); th = 4 + i * 3.4
        inner = vault(c, CX, ys, a + th); out = ~op
        lev = np.array([4.0, 3.3, 2.7, 2.2, 1.6, 1.0])[i]
        # wall of this bay, ribbed towards the light
        rib = (noise(ang * 57, 0 * ang, 5.5, 20 + i) - .5) * 1.6 + (fbm(c.X, c.Y, 12, 30 + i) - .5) * 1.4
        c.bands(np.clip(lev + rib, 0, 4), STONE, out, .5)
        # the arch itself: rounded shaft, lit on its inside face
        depth = np.zeros(c.X.shape)
        n = 7
        for q in range(n):
            depth += ~vault(c, CX, ys, a + th * (q + 1) / n)
        sh = out & inner
        prof = np.array([4.6, 3.6, 2.6, 1.8, 1.0, .8, 1.4, 1.4])[np.clip(depth, 0, 7).astype(int)] - i * .22
        block = ((c.Y + (c.X > CX) * 5) % (9 + i * 5) == 0) & (c.Y > ys)
        c.bands(np.clip(prof - block * 1.0, 0, 5), STONE, sh, .4)
        edge = sh & (depth < (1 if i < 3 else 1)); c.fill(edge, "a7sky", 5 - (i + 1) // 2)
        if i >= 2:
            e2 = sh & (depth == 1) & (bayer(c) > .45); c.fill(e2, "a7sky", 2)
        # capitals
        for s in (-1, 1):
            x = CX + s * (a + th / 2)
            c.part(rect(x - th * .8, ys - 2 - i, th * 1.6, 3 + i), STONE, lo=1, hi=5, line=None, amb=.12); c.line([(x - th * .8, ys - 2 - i), (x + th * .8 - 1, ys - 2 - i)], "a7sky", 4 if i < 4 else 3, fixed=False)
        # stained lancets in the bay beyond: somebody's whole childhood in six colours
        if i in (2, 3, 4):
            nx = {2: 100, 3: 150, 4: 221}[i]; ww = {2: 5, 3: 9, 4: 13}[i]; h0 = {2: 30, 3: 52, 4: 84}[i]; yb = {2: 206, 3: 206, 4: 204}[i]
            for s in (-1, 1):
                x = CX + s * nx
                k = vault(c, x, yb - h0, ww) & (c.Y < yb)
                fr = vault(c, x, yb - h0, ww + 2) & (c.Y < yb + 2) & ~k
                pal = [("a7sky", 5), ("pink", 4), ("teal", 4), ("gold", 4), ("violet", 4), ("blue", 4), ("clay", 5), ("pink", 5)]
                cellx, celly = np.floor((c.X - x + ww) / max(3, ww * .52)), np.floor((c.Y + (c.X - x) * .5 * s) / max(4, ww * .75))
                pick = (_hash(cellx, celly, i * 3 + s) * len(pal)).astype(int) % len(pal)
                for j, (rp, l) in enumerate(pal):
                    c.fill(k & (pick == j), rp, l - (c.Y[k & (pick == j)] > yb - h0 * .4).max(initial=0) * 0)
                lead = k & (((c.X - x + ww) % max(3, ww * .52) < 1) | ((c.Y + (c.X - x) * .5 * s) % max(4, ww * .75) < 1)); c.fill(lead, STONE, 1)
                c.fill(fr, STONE, 4); c.fix[k] = True
                glow(c, x, yb - h0 * .6, ww * 3.6, h0 * .9)
    # coloured light the windows throw
    fl = c.Y >= 0
    floor_(c, 226, CX, 9)
    for s, x, rp in ((-1, 246, "pink"), (1, 418, "teal"), (-1, 176, "gold"), (1, 486, "violet")):
        k = (np.abs(c.X - x - s * (c.Y - 230) * .9) < 9 + (c.Y - 230) * .16) & (c.Y > 232) & (c.Y < 300) & (bayer(c) > .5 + (c.Y - 232) / 180.0); c.fill(k, rp, 3)
    # hanging wishes, denser toward the walls
    for k in range(46):
        x = r.choice((r.gauss(150, 70), r.gauss(500, 70), r.uniform(20, 620)))
        if not 6 < x < W - 6:
            continue
        near = abs(x - CX) / 300.0
        slip(c, int(x), 0, int(r.uniform(20, 50) + 84 * min(1, near) * r.random() + (24 if near > .3 else 0)), k, r)
    for x, y, q, sd in ((88, 108, 20, 1), (150, 150, 10, 2), (574, 128, 24, 3), (524, 74, 12, 4), (40, 172, 13, 5), (614, 186, 14, 6), (214, 66, 8, 7), (452, 124, 7, 8)):
        shard(c, x, y, q, sd, amb=.02)
    # what fell: coins and candles along the walls, where feet do not go
    for k in range(150):
        s = r.choice((-1, 1)); x = CX + s * (150 + abs(r.gauss(0, 90))); y = r.randint(230, 238) if r.random() < .6 else r.randint(296, 345)
        if 0 < x < W:
            c.part(ell(x, y, 2.6, 1.5), "gold", flat=r.choice((2, 3, 4)), line=None, shadow=0); c.px(x - 1, y - 1, "gold", 5)
    for x, y, h in ((60, 240, 14), (72, 242, 9), (50, 243, 7), (560, 240, 12), (574, 243, 16), (586, 241, 8), (130, 236, 7), (508, 236, 8)):
        c.part(rect(x - 2, y - h, 5, h), "bone", lo=2, hi=4, line="full"); c.part(blob([(x - 2, y - h - 2), (x, y - h - 9, 1), (x + 3, y - h - 2)]), "ember", flat=5, line=None, shadow=0); glow(c, x, y - h - 4, 26, 22)
    vignette(c, 1.1)
    for k in range(120):
        x, y = CX + r.gauss(0, 170), r.randint(20, 330); c.px(x, y, r.choice(("gold", "bone", "a7sky")), 5)
        if k % 8 == 0:
            c.stamp(x, y, ["w.w", ".w.", ".y."])
    return c


@bg
def hollow_star_boss():
    """The door at the heart of it. It has never been locked."""
    c = new()
    CX, CY = 320, 124
    r = random.Random(77)
    dx, dy = c.X - CX, c.Y - CY
    d, ang = np.hypot(dx, dy), np.arctan2(dy, dx)
    # round wall of the chamber
    v = 2.0 - d / 210.0 + (fbm(ang * 70 + 300, d * .5, 14, 4) - .5) * 1.8
    c.bands(np.clip(v, 0, 3), STONE, None, .5)
    # rose tracery: petals of glass, rings of stone, gone quiet in the dark
    def ring(r0, r1, lev, rp=STONE):
        m = (d >= r0) & (d < r1); c.fill(m, rp, lev); return m
    for n, r0, r1, off in ((16, 118, 158, 0), (32, 164, 192, .5), (16, 198, 250, .5)):
        t = ((ang + math.pi) / (2 * math.pi) * n + off) % 1; i = np.floor((ang + math.pi) / (2 * math.pi) * n + off).astype(int)
        f = (d - r0) / (r1 - r0)
        wd = .43 * np.clip(np.sin(np.pi * np.clip(f, 0, 1) ** .8), 0, 1) ** .75
        k = (np.abs(t - .5) < wd) & (f > 0) & (f < 1)
        j = ((i % n) * 3) % 5
        val = 1.3 + 1.7 * np.clip(1 - np.abs(t - .5) / np.maximum(wd, .01), 0, 1) * np.sin(np.pi * np.clip(f, 0, 1)) - (d - 118) / 160.0
        for q, rp in enumerate(("violet", "plum", "blue", "teal", "pink")):
            c.bands(np.clip(val - .4 * (rp == "pink"), 0, 3), rp, k & (j == q), .8)
        c.fill(k & (np.abs(t - .5) * (2 * math.pi * d / n) < .6), STONE, 2)
        ed = k & ~(_sh(k, 1, 0) & _sh(k, -1, 0) & _sh(k, 0, 1) & _sh(k, 0, -1)); c.fill(ed, STONE, 4)
        c.lev[ed & (dy > 0)] = 3
    for r0, w_ in ((112, 5), (159, 4), (193, 4)):
        ring(r0, r0 + w_, 3); ring(r0, r0 + 1, 5); ring(r0 + w_ - 1, r0 + w_, 1)
    # the door: two leaves, a carved sun split down the middle, and a seam of morning
    dm = vault(c, CX, 112, 82, .45) & (c.Y < 236)
    fr = vault(c, CX, 112, 94, .45) & (c.Y < 236) & ~dm
    c.fill(fr, STONE, 3); c.fill(fr & ~_sh(fr, 2, 2), STONE, 5); c.fill(fr & ~_sh(fr, -2, 0), STONE, 1)
    c.fill(fr & ((np.floor((ang + 9) * 12) % 2) == 0) & (bayer(c) > .7), STONE, 4)
    n_ = fbm(c.X * 1.4, c.Y * .3, 9, 6)
    c.bands(np.clip(1.9 + (n_ - .5) * 1.8 - np.abs(dx) / 120.0, 0, 3), STONE, dm, .4)
    c.fill(dm & ~_sh(dm, 3, 3), STONE, 0)
    SY = 134
    q, a2 = np.hypot(dx, c.Y - SY), np.arctan2(c.Y - SY, dx)
    for k in range(24):
        t = np.abs((a2 - k * math.pi / 12 + math.pi) % (2 * math.pi) - math.pi); L = 66 if k % 2 == 0 else 50
        m = dm & (q > 34) & (q < L) & (t < .10 * (1 - (q - 34) / (L - 34)) + .012); c.fill(m, STONE, 4); c.fill(m & (np.sin(a2) * .7 + np.cos(a2) * .7 > 0), STONE, 3)
    m = dm & (q < 32); c.fill(m, STONE, 2); c.fill(dm & (np.abs(q - 32) < 1.6), STONE, 5); c.fill(dm & (np.abs(q - 27) < .8), STONE, 4)
    c.line([(CX - 22, SY + 1), (CX - 14, SY + 6), (CX - 5, SY + 3)], STONE, 5, smooth=True); c.line([(CX + 5, SY + 3), (CX + 14, SY + 6), (CX + 22, SY + 1)], STONE, 5, smooth=True)       # its eyes are closed too
    for y in (60, 208):
        for s in (-1, 1):
            c.part(rect(CX + (8 if s > 0 else -72), y + 14, 64, 5), "gold", lo=1, hi=3, line="full", amb=-.1) if y == 208 else None
    for s in (-1, 1):       # ring handles, worn by nobody
        c.part(ell(CX + s * 13, 178, 7, 8) - ell(CX + s * 13, 178, 4.4, 5.4), "gold", con=1.2, line="full"); c.part(ell(CX + s * 13, 169, 3, 3), "gold", con=1.2, line="full")
    # light from the other side
    seam = dm & (np.abs(dx) < 1.6); wide = dm & (np.abs(dx) < 11 + 2 * np.sin(c.Y / 9.0)) & ~seam
    k = wide & (np.abs(dx) / 12.0 < 1 - bayer(c) * 1.0); c.ramp[k] = RID["a7sky"]; c.lev[k] = np.clip(4 - (np.abs(dx[k]) / 4).astype(int), 1, 4)
    c.fill(seam, "bone", 5); c.fix[seam] = True
    pool(c, CX, 134, 150, 130, 1.2, ~c.fix)
    # broken buttresses left and right
    for s in (-1, 1):
        for k, (x0, rr) in enumerate(((322, 24), (278, 13))):
            X = lambda u: CX + s * u
            m = c.part(limb([(X(x0), 250, rr), (X(x0 - 2), 150, rr * .9), (X(x0 - 34), 56, rr * .7), (X(x0 - 104), -8, rr * .5)]), STONE, lo=0, hi=3, line=None, tex=rock(16, .35, .2, k + 3), amb=-.08 - .06 * (1 - k))
            e = m & ~_sh(m, s, 0); c.ramp[e], c.lev[e] = RID["a7sky"], 2
    # stage
    floor_(c, 234, CX, 19, 70)
    z = c.Y - 234
    m = (z > 0) & (np.abs(dx) < 3 + z * .22) & (np.abs(dx) / (4 + z * .24) < 1.1 - bayer(c) * .8 - z / 240.0); c.fill(m, "a7sky", 4); c.fill(m & (np.abs(dx) < 1 + z * .06), "gold", 5)
    for rr in (150, 210, 290):       # an inlaid sun-ring on the floor
        e = np.abs(np.hypot(dx, (c.Y - 262) * 3.6) - rr) < 2.4; m = e & (c.Y > 238); c.fill(m, "a7sky", 1 if rr > 200 else 2)
    for x, y, q_, sd in ((74, 84, 18, 1), (150, 48, 9, 2), (566, 92, 20, 3), (498, 46, 10, 4), (36, 160, 12, 5), (604, 170, 13, 6), (182, 186, 7, 7), (462, 190, 7, 8)):
        shard(c, x, y, q_, sd, amb=-.04)
    for k in range(18):
        x = r.choice((r.randint(8, 130), r.randint(510, 632))); slip(c, x, 0, r.randint(16, 96), k, r)
    vignette(c, 1.2)
    for k in range(110):
        x, y = CX + r.gauss(0, 120), r.randint(30, 330); c.px(x, y, r.choice(("gold", "bone", "a7sky")), 5 if k % 2 else 4)
        if k % 9 == 0:
            c.stamp(x, y, ["w.w", ".w.", ".y."])
    return c


@bg
def loop():
    """The mountain, seen from above itself: every country, round and round, up to the light, and again."""
    c = new()
    r = random.Random(9)
    CX, CY = 322, 224
    # far below: night sea and cloud
    c.bands(np.clip(1.6 + (fbm(c.X * .5, c.Y * 1.3, 40, 3, 4) - .5) * 4.0, 0, 4), "a4sky", None, .5)
    k = fbm(c.X * .6, c.Y * 1.4, 30, 12, 4); c.bands(np.clip((k - .5) * 12, 0, 3), "a4far", k > .53, .5)
    # a polar mesh of the mountain, splatted outermost first
    NR, NT = 1500, 2600
    lr = np.linspace(math.log(330), math.log(4.5), NR)[:, None]; th = np.linspace(0, 2 * math.pi, NT, endpoint=False)[None, :]
    turns = 5.6
    u = (math.log(330) - lr) / (math.log(330) - math.log(4.5)) * turns + th / (2 * math.pi)      # distance climbed, in rounds
    wob = (fbm(np.cos(th) * 60 + 200, np.sin(th) * 60 + lr * 30 + 200, 16, 5) - .5) * .34
    U = u + wob
    n, f = np.floor(U), U - np.floor(U)
    cliff = f < .34
    rise = np.where(cliff, f / .34, 1.0)
    R = np.exp(lr)
    V = U - th / (2 * math.pi)          # height falls by one round per turn, so the spiral closes on itself
    h = 58.0 * (1 - np.exp(-.40 * (np.floor(U) + rise - th / (2 * math.pi)))) / (1 - math.exp(-.40))
    x = CX + R * np.cos(th) * 1.0; y = CY + 34 + R * np.sin(th) * .56 - h * .98
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    # light from the summit and from the upper left
    lam = -np.cos(th) * .5 - np.sin(th) * .55
    tex = fbm(R * np.cos(th) + 500, R * np.sin(th) + 500, 9, 7)
    fine = noise(R * np.cos(th) + 900, R * np.sin(th) + 900, 2.6, 8)
    top_v = 3.3 + (tex - .5) * 2.6 + (fine > .74) * .8 + (f - .6) * -.8
    streak = noise(np.broadcast_to(th * 60, U.shape), h * .16, 1.3, 9)
    cl_v = 1.5 + lam * 1.7 + (streak - .5) * 2.2 + rise * .5
    lev = np.clip(np.floor(np.where(cliff, cl_v, top_v) + .5), 0, 5).astype(int)
    lands = ["a7sand", "a5near", "a1near", "a2snow", "a3near", "a7mid", "a1mid", "a2snow", "a3mid", "a4far", "a4far"]
    cliffs = ["a7near", "a5near", "a1near", "a2near", "a3near", "a7near", "a1near", "a2near", "a3near", "a4near", "a4near"]
    which = np.clip(np.floor(V * 1.9 + (fbm(R * np.cos(th) + 700, R * np.sin(th) + 700, 14, 31) - .5) * .9 + .2), 0, len(lands) - 1).astype(int)
    RP = np.where(cliff, np.array([RID[q] for q in cliffs])[which], np.array([RID[q] for q in lands])[which])
    # lava in the volcanic stretches, ice-blue seams in the frozen
    hot = (np.isin(which, (4, 8))) & (np.abs(tex - .5) < .025) & ~cliff; RP = np.where(hot, RID["a3sky"], RP); lev = np.where(hot, 4, lev)
    rim = (f > .34) & (f < .34 + .035 * np.sqrt(np.maximum(1, 330 / R)) * .7); lev = np.where(rim, 5, lev)
    # the path: one pale thread all the way round
    path = np.abs(f - .66) < np.clip(1.2 / (R * .19), .02, .09); RP = np.where(path, RID["bone"], RP); lev = np.where(path, 4, lev)
    lamp = path & (np.floor(U * 26) % 3 == 0) & ((U * 26) % 1 < .22); RP = np.where(lamp, RID["ember"], RP); lev = np.where(lamp, 5, lev)
    ok = (R + (fbm(np.cos(th) * 90 + 300, np.sin(th) * 90 + 300, 12, 21) - .5) * 90 < 312) & (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
    for a in range(0, NR, 50):       # outermost first, so what is higher covers what is behind
        s = slice(a, a + 50); o = ok[s]
        c.ramp[yi[s][o], xi[s][o]] = RP[s][o]; c.lev[yi[s][o], xi[s][o]] = lev[s][o]
    # things that grow and stand there; back to front
    items = []
    for k in range(1500):
        i, j = r.randrange(NR), r.randrange(NT)
        if not cliff[i, j] and .42 < f[i, j] < .98 and abs(f[i, j] - .66) > .07 and ok[i, j]:
            items.append((i // 60, yi[i, j], xi[i, j], int(which[i, j]), float(R[i, 0])))
    items.sort()
    for _, yy, xx, wi, rr in items:
        if c.ramp[yy, xx] != RID[lands[wi]]:
            continue            # hidden behind something higher
        s = 1 + (rr > 60) + (rr > 150)
        if wi in (2, 6):
            c.part(ell(xx, yy - 2 * s, 2.0 * s, 1.7 * s), "a1near", lo=1, hi=5, line=None, shadow=1); c.px(xx, yy, "a1near", 0)
        elif wi in (3, 7):
            c.part(poly([(xx - 1.6 * s, yy), (xx, yy - 5 * s), (xx + 1.6 * s, yy)]), "a2near", flat=3, line=None, shadow=0); c.part(poly([(xx - 1.6 * s, yy), (xx, yy - 5 * s), (xx, yy)]), "a2snow", flat=5, line=None, shadow=0)
        elif wi in (4, 8):
            c.part(rect(xx - s, yy - 3 * s, 2 * s, 3 * s), "a3near", flat=2, line=None); c.px(xx, yy - 3 * s, "a3sky", 4)
        elif wi in (0, 5) and _hash(xx, yy, 4) > .5:
            c.line([(xx, yy), (xx - s, yy - 2 * s), (xx + 1, yy - 4 * s)], "bone", 4 if s > 1 else 3, smooth=True, fixed=False)
        elif wi == 1 and _hash(xx, yy, 5) > .3:
            c.part(ell(xx, yy, 3 * s, 1.1 * s), "a5sky", flat=4, line=None, shadow=0)
        elif wi >= 9:
            c.part(poly([(xx - s, yy), (xx, yy - 4 * s), (xx + s, yy)]), "a4glow", flat=3 + (xx % 2), line=None, shadow=0)
    # cloud: a sea of it round the foot, and a few rags between one round and the next
    el = np.hypot(c.X - CX, (c.Y - CY - 24) / .60)
    n1 = fbm(c.X * .62, c.Y * 1.5, 26, 14, 4)
    dens = (n1 - .5) * 3.4 + np.clip((el - 262) / 60.0, -1.1, 1.0)
    m = dens > .12
    up = fbm(c.X * .62, (c.Y + 5) * 1.5, 26, 14, 4)
    lit = 1.5 + (n1 - up) * 8 + np.minimum(dens - .12, 1.2) * .6 - (c.Y - 100) / 200.0
    c.bands(np.clip(lit, 0, 4), "violet", m, .7)
    hem = m & ~_sh(m, 0, 1) & (c.Y > 1) & (el < 330); c.ramp[hem], c.lev[hem] = RID["a4glow"], 4
    # the summit: the light, and in the light, very small, the mountain
    tx, ty = CX, int(yi[NR - 1].min()) + 2
    d = np.hypot(c.X - tx, (c.Y - ty) * 1.0)
    pool(c, tx, ty + 20, 230, 150, 1.5)
    aa = np.arctan2(c.Y - ty, c.X - tx); ray = noise(aa * 57 + 300, 0 * aa, 5, 6)
    m = (d < 30 + ray * 66) & (bayer(c) > .15 + d / 96.0); c.ramp[m] = RID["a7sky"]; c.lev[m] = np.clip(5 - (d[m] / 26).astype(int), 2, 5)
    for rr, rp, l in ((27, "gold", 4), (23, "gold", 5), (19, "bone", 5)):
        k = d < rr + (_hash(c.X, c.Y, 3) - .5) * (3 if rr == 27 else 0); c.fill(k, rp, l)
    for k in range(27, 74):
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if k < 52 or k % 2:
                c.px(tx + a * k, ty + b * k, "gold", 5)
    c.part(poly([(tx - 12, ty + 11), (tx - 7, ty + 4), (tx - 5, ty - 1), (tx - 2, ty - 4), (tx, ty - 10), (tx + 2, ty - 4), (tx + 5, ty), (tx + 7, ty + 6), (tx + 12, ty + 11)]), "a7sky", flat=2, line=None, shadow=0)
    c.line([(tx - 7, ty + 8), (tx, ty + 9), (tx + 7, ty + 7)], "a7sky", 4); c.line([(tx - 4, ty + 3), (tx + 1, ty + 4), (tx + 5, ty + 2)], "a7sky", 4); c.stamp(tx - 1, ty - 13, [".O.", "OOO", ".O."])
    vignette(c, 1.2)
    for k in range(90):
        x_, y_ = tx + r.gauss(0, 150), r.randint(4, 340); c.px(x_, y_, r.choice(("gold", "bone", "pink")), 5)
    return c
