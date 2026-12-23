"""Card pictures with the heroes in them: the duo cards, and the cards that are about somebody rather than about a thing.

Everybody is drawn at the size they have in fights and cropped to the face; the hat shows as far as it fits.
x, y in put() is the point between the eyes. The picture is 66x40: at y 21 the chin just touches the lower edge.
"""
import random
import zlib

import numpy as np
from PIL import Image

import motifs
from creatures import load
from px import Canvas
from portraits import portrait
from scenes import backdrop
from vec import Cv, smooth, star_pts, tone

W, H = 66, 40


def shadowed(dst, layer, k=1):
    n = layer.a[..., 3] > 0; sh = np.roll(np.roll(n, int(2 * k), 0), int(1 * k), 1); sh[:int(2 * k)] = 0; dst.put(sh & ~n, tone("night", 0), 105); dst.over(layer)


def paste(s, im, x, y):
    q = Image.new("RGBA", (s.w, s.h)); q.paste(im, (round(x), round(y))); L = Cv(s.w, s.h, 0, 0, 1); L.a[:] = np.array(q); shadowed(s, L)


def put(s, name, x, y, right=True, **kw):
    """A hero with the point between the eyes at x, y. right: the way they look. For the rest see portraits.portrait."""
    im, fx, fy = portrait(name, right=right, **kw); paste(s, im, x - fx, y - fy)


def thing(s, name, x, y, k, rot=0, ramp=None, flip=False):
    L = Cv(s.w, s.h, x, y, k, rot, flip); motifs.draw(L, name, ramp or motifs.DEF[name]); shadowed(s, L)


def cousins(s, *spec, right=False):
    """Some of the thousand, each with their thimble; (x, y) is the middle of the face."""
    load()
    from creatures.heroes_small import cousin
    for x, y, *how in spec:
        r = not right if "turn" in how else right
        c = Canvas(28, 30, flip=r); cousin(c, 14, 17, 0, "sock" in how, "blink" in how); c.finish(); paste(s, c.image(), x - 14, y - 17)


def lines(s, pts, col, w=1.4, w1=.7):
    s.at(0, 0)
    for a, b in pts: s.flat(s.L([a, b], w, w1), col)


def dots(s, col, *pts, r=1.):
    s.at(0, 0); [s.flat(s.E(x, y, r), col) for x, y in pts]


def herd(s, col, *spec):  # a family, far off
    s.at(0, 0)
    for x, y, k in spec:
        with s.sub(x, y, k): s.flat(s.B([(-14, -4), (-14, -11), (-6, -16), (3, -14), (5, -4)]) | s.E(6, -15, 6, 6.6) | s.L([(10, -13), (13, -6), (12, 0)], 3.6, 2) | s.R(-14, -6, -9, 0) | s.R(-1, -6, 4, 0), col); s.flat(s.L([(8, -10), (14, -7), (18, -11)], 1.6 / max(k, .5)), tone("bone", 5))


def snowbank(s, *lumps):
    s.at(0, 0); L = Cv(s.w, s.h, 0, 0, 1); m = None
    for x, y, r in lumps: q = L.E(x, y, r); m = q if m is None else m | q
    L.paint(m, "white", rr=6, light=.05); shadowed(s, L)


def zzz(s, *spec):
    s.at(0, 0)
    for x, y, k in spec: s.flat(s.L([(x - 3 * k, y - 3 * k), (x + 3 * k, y - 3 * k), (x - 3 * k, y + 3 * k), (x + 3 * k, y + 3 * k)], 1.3, curve=False), tone("bone", 5))


HIT, WIND, CALL = dict(anim="attack", i=1), dict(anim="attack", i=0), dict(anim="cast", i=1)
SHUT, OUCH, SOFT, HA = dict(anim="blink"), dict(anim="hurt"), dict(mood="soft"), dict(mood="laugh")


# ------------------------------------------------------------------ one hero's card
def blanket(s):
    put(s, "mammoth", 22, 25, True, **SHUT)
    L = Cv(s.w, s.h, 0, 0, 1); m = L.B([(-6, 50), (-4, 37), (10, 34), (28, 37), (38, 28), (52, 21), (66, 22), (76, 34), (72, 50)]); L.paint(m, "teal", rr=8)
    for x, y in ((46, 31), (56, 28), (39, 36), (50, 37), (61, 35)): L.flat(L.P([(x, y - 2.6), (x + 2.4, y), (x, y + 2.6), (x - 2.4, y)]) & m, tone("bone", 5))
    shadowed(s, L); zzz(s, (44, 13, 1), (53, 6, .7))


SCENE = dict(
    # Rexa
    roar=lambda s: put(s, "dino", 32, 19, True, rot=-6, **CALL),
    rally_roar=lambda s: put(s, "dino", 35, 19, False, rot=-4, **CALL),
    warning_growl=lambda s: put(s, "dino", 31, 18, True, **HIT),
    # Marlow
    set_them_up=lambda s: put(s, "seal", 24, 25, True, empty=False, **WIND),
    # Pip
    underestimated=lambda s: put(s, "hyrax", 31, 22, False),
    rump_charge=lambda s: put(s, "hyrax", 34, 22, True, rot=8, **HIT),
    sun_warmed_fur=lambda s: put(s, "hyrax", 34, 22, True, **HA),
    sentinel_call=lambda s: put(s, "hyrax", 32, 22, True, **CALL),
    # Kite
    peck=lambda s: put(s, "ptero", 36, 20, False, **HIT),
    pecking_order=lambda s: put(s, "ptero", 33, 22, True, **WIND),
    crest_first=lambda s: put(s, "ptero", 44, 31, True, rot=6, **WIND),
    not_the_crest=lambda s: put(s, "ptero", 20, 31, False, **OUCH),
    swoop=lambda s: put(s, "ptero", 38, 17, True, rot=10, pose="fly", scale=.7, **HIT),
    low_pass=lambda s: put(s, "ptero", 24, 22, False, pose="fly", scale=.75, **HIT),
    stoop=lambda s: put(s, "ptero", 44, 25, True, rot=22, **HIT),
    refuses_to_land=lambda s: put(s, "ptero", 30, 18, False, pose="fly", scale=.7, **CALL),
    terminal_velocity=lambda s: put(s, "ptero", 22, 25, False, rot=26, **HIT),
    # Hilda
    trunk_swat=lambda s: put(s, "mammoth", 27, 22, True, **HIT),
    pardon_me=lambda s: put(s, "mammoth", 40, 22, False, **HIT),
    stand_very_still=lambda s: (put(s, "mammoth", 33, 23, True), dots(s, tone("bone", 5), (20, 3), (27, 1), (39, 2), r=1.6)),
    after_you=lambda s: (put(s, "hyrax", 50, 23, False, **SHUT), put(s, "mammoth", 18, 21, True, **SHUT)),
    group_hug=lambda s: (put(s, "hyrax", 46, 23, False, **OUCH), put(s, "mammoth", 16, 20, True, rot=8, **HA)),
    long_run_up=lambda s: put(s, "mammoth", 36, 22, True, rot=-6, **WIND),
    up_you_get=lambda s: (put(s, "dino", 49, 26, False, **OUCH), put(s, "mammoth", 16, 22, True, **HIT)),
    all_of_their_names=lambda s: (herd(s, tone("violet", 2), (57, 14, .45), (42, 13, .36)), herd(s, tone("violet", 4), (58, 33, .72)), put(s, "mammoth", 21, 23, True, **SOFT)),
    hard_to_stop=lambda s: put(s, "mammoth", 38, 21, True, rot=10, anim="attack", i=2),
    winter_sleep=blanket,
)


# ------------------------------------------------------------------ two heroes
# who owns the card stands on the left; the duo mark covers x 48..66, y 0..15, the gem x 28..38, y 0..6
DUO = dict(
    dino_seal=lambda s: (put(s, "seal", 50, 23, False, **SOFT), put(s, "dino", 16, 21, True, **HA), thing(s, "herring", 36, 34, .56, 8)),
    dino_hyrax=lambda s: (put(s, "hyrax", 53, 23, True, **HIT), put(s, "dino", 14, 22, True, **HIT), cousins(s, (32, 15), right=True)),
    dino_ptero=lambda s: (put(s, "ptero", 53, 21, True, rot=-12, **OUCH), put(s, "dino", 11, 23, True, **HIT)),
    dino_mammoth=lambda s: (put(s, "mammoth", 50, 21, True, **HIT), put(s, "dino", 17, 19, True, **HIT), snowbank(s, (4, 40, 6), (14, 41, 7), (26, 40, 7), (37, 42, 6), (48, 40, 7), (61, 41, 8))),
    seal_dino=lambda s: (put(s, "dino", 51, 21, False, **HA), put(s, "seal", 15, 22, True), thing(s, "fish", 33, 33, .5, 6)),
    seal_hyrax=lambda s: (put(s, "hyrax", 51, 23, False, **HA), put(s, "seal", 15, 20, True), cousins(s, (27, 34), (40, 35, "turn"))),
    seal_ptero=lambda s: (put(s, "ptero", 51, 22, False), put(s, "seal", 15, 22, True, **SHUT), thing(s, "spoon", 33, 15, .46, -38), thing(s, "herring", 33, 34, .5, -14)),
    seal_mammoth=lambda s: (put(s, "mammoth", 50, 23, False, **HA), put(s, "seal", 16, 22, True, **HA), snowbank(s, (23, 41, 5), (33, 38, 6), (43, 41, 5))),
    hyrax_dino=lambda s: (put(s, "dino", 56, 23, False), put(s, "hyrax", 11, 22, True, **HA), cousins(s, (33, 35), (33, 23, "turn"), (33, 11))),
    hyrax_seal=lambda s: (thing(s, "sun", 33, 13, .5), put(s, "seal", 51, 23, False, **HA), put(s, "hyrax", 15, 22, True, **HA)),
    hyrax_ptero=lambda s: (put(s, "ptero", 51, 21, True, **HIT), put(s, "hyrax", 12, 23, True, **HIT), cousins(s, (31, 14), right=True)),
    hyrax_mammoth=lambda s: (put(s, "mammoth", 51, 23, False, **HA), put(s, "hyrax", 14, 23, True, **HA), cousins(s, (26, 16), (39, 14, "turn"))),
    ptero_dino=lambda s: (put(s, "dino", 51, 24, False, rot=16, **OUCH), put(s, "ptero", 13, 19, True, **HA)),
    ptero_seal=lambda s: (put(s, "seal", 51, 22, False), put(s, "ptero", 15, 20, True, **HA), thing(s, "herring", 27, 34, .44, -14), thing(s, "button", 43, 34, .36)),
    ptero_hyrax=lambda s: (put(s, "hyrax", 51, 23, False), put(s, "ptero", 15, 19, True, **SOFT), cousins(s, (24, 34), (37, 34, "turn"))),
    ptero_mammoth=lambda s: (put(s, "mammoth", 50, 23, False, **OUCH), put(s, "ptero", 15, 20, True, **HIT)),
    mammoth_dino=lambda s: (put(s, "dino", 51, 22, False, **SOFT), put(s, "mammoth", 15, 21, True, **SOFT), thing(s, "egg", 33, 32, .42)),
    mammoth_seal=lambda s: (put(s, "seal", 50, 23, False, **OUCH), put(s, "mammoth", 16, 21, True, **HA)),
    mammoth_hyrax=lambda s: (put(s, "hyrax", 53, 23, False, **HA), put(s, "mammoth", 15, 20, True, **HA), cousins(s, (33, 21), (26, 35), (40, 35, "turn"))),
    mammoth_ptero=lambda s: (put(s, "ptero", 50, 23, False, **OUCH), put(s, "mammoth", 15, 21, True), thing(s, "button", 29, 33, .36), thing(s, "button", 42, 34, .36, 20, ramp="plum"), thing(s, "button", 33, 13, .36, -20, ramp="teal")),
)


def duo(d, col, fx_back, ramp_for, w=W, h=H):
    """Two heroes and the thing between them."""
    seed = zlib.crc32(d["id"].encode()); rng = random.Random(seed); s = backdrop(d.get("bg") or "plain", seed, w, h); fx = d.get("fx") or "none"
    s.vignette(70, (col, 1)); fx_back(s, fx, rng, d["pool"]); s.at(0, 0)
    DUO[d["id"][4:]](s); s.at(0, 0)
    if fx == "snow": dots(s, tone("bone", 5), *((rng.uniform(0, w), rng.uniform(0, h * .5)) for _ in range(14)), r=.8)
    s.a[..., 3] = 255; return s.img()
