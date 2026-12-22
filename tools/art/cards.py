"""Card art (66x40), frames (78x108), gems and back."""
import math, random, zlib, json, sys
from collections import Counter
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from vec import Cv, tone, ramp, star_pts, smooth, sheet, RAMPS
from scenes import backdrop
import motifs
from content import load, ASSETS

CLASS = dict(Dino="ember", Seal="blue", Hyrax="gold", Ptero="plum", Mammoth="teal", Neutral="steel", Status="ash", Curse="violet")
GROUNDED = "stomp egg cracked_egg hatchling hyrax hyrax_group burrow rock iceberg lava ash bed meal mushroom wave spike sunbeam banner ice_shard whirlpool nest avalanche boot mammoth_foot mammoth_prints jumper jumpers drift overhang mountain pebble mammoth_sleep".split()
SOLO = GROUNDED + "scale shield helmet eye sun moon crown roar hands net bite heart mirror drum lantern hourglass scroll cards bubble smoke footprints pearl ptero beak crest goggles compass cloud whirlwind map mammoth tusk_big knitting scarf songbook photo teapot mammoth_eye duo_paws bell".split()
# recolours that still read as the same thing
ALT = dict(eye=dict(Seal=["blue"], Hyrax=["gold"], Curse=["violet"], Neutral=["ember", "red"], Status=["red"], Ptero=["teal"]), bite=dict(Seal=["steel"], Hyrax=["clay"], Neutral=["stone"]), wave=["teal", "blue"],
           claw=dict(Dino=["clay", "ember"], Seal=["steel"], Hyrax=["fur"], Neutral=["stone", "green"], Curse=["violet"], Ptero=["plum"]), tail=dict(Dino=["clay"], Hyrax=["fur"], Ptero=["plum"]), stomp=dict(Dino=["clay", "ember"], Hyrax=["fur"]), roar=dict(Dino=["clay"], Hyrax=["fur"]),
           helmet=["gold"], scale=dict(Dino=["clay", "ember"], Seal=["blue", "teal"]), hatchling=dict(Dino=["green", "teal", "violet"]), feather=["red", "blue", "teal", "violet"], heart=["red", "pink"], fish=["ember", "teal", "violet", "pink"], shield=["steel", "red", "teal", "green"],
           potion=["pink", "teal", "green", "violet"], mushroom=["red", "violet", "teal"], berry=["violet", "red", "blue"], shell=["pink", "clay", "teal"], banner=["red", "blue", "green"], bubble=["teal", "blue"], spiral=["violet", "teal", "ember"], leaf=["green", "moss", "ember"], bolt=["gold", "blue"], drum=["red", "teal"], whistle=["ember", "teal"], egg=["bone"], wing=dict(Ptero=["plum"]), arrow_up=dict(Ptero=["plum"]), arrow_down=dict(Ptero=["plum"]), hands=dict(Ptero=["plum"]), kite=["red", "teal", "violet"], button=["gold", "red", "teal"], knitting=["teal", "red", "gold"], wool=["teal", "red", "gold"], scarf=["teal", "red"], teapot=["teal", "clay"], songbook=["red", "blue"])


def ramp_for(m, pool, k):
    a = ALT.get(m)
    if isinstance(a, dict): a = a.get(pool)
    return a[k % len(a)] if a else motifs.DEF[m]


def fx_back(c, fx, rng, pool):
    W, H = c.w, c.h; k = H / 40; X, Y = W / 2, H / 2; col = CLASS[pool]; c.at(0, 0)
    if fx == "glow":
        d = np.hypot(np.arange(W) - X, (np.arange(H)[:, None] - Y)) / k; from scenes import BAYER; B = BAYER[np.arange(H)[:, None] % 4, np.arange(W) % 4]
        c.put(d + B * 5 < 24, tone(col, 4), 120); c.put(d + B * 4 < 18, tone(col, 5), 200)
    elif fx == "impact": c.flat(c.P(star_pts(9, 34 * k, 15 * k, rng.uniform(-90, -70), X, Y)), tone("ember", 4)); c.flat(c.P(star_pts(9, 25 * k, 12 * k, -80, X, Y)), tone("bone", 5))
    elif fx == "rings":
        for i, r in enumerate((13, 20, 27, 34)): c.flat(c.ring(X, Y, r * k, r * k * .8, 1.6 * k), tone("bone", 5), 230 - i * 45)
    elif fx == "speed":
        for _ in range(16): y = rng.uniform(1, H - 1); x = rng.uniform(-10, W * .7); c.flat(c.L([(x, y), (x + rng.uniform(12, 34) * k, y)], rng.choice((1, 1, 2)) * k, .8), tone("bone", 5), 210)
    elif fx == "swirl":
        for a0, r in ((0, 26), (120, 29), (240, 23)): c.flat(c.arc(X, Y, r * k, a0, a0 + 95, 2.6 * k, .8, ry=r * k * .62), tone(col, 5), 220)
    elif fx == "shadow":
        d = np.hypot((np.arange(W) - X) / 1.3, (np.arange(H)[:, None] - Y)) / k; from scenes import BAYER; B = BAYER[np.arange(H)[:, None] % 4, np.arange(W) % 4]
        c.put(np.ones((H, W), bool), tone("night", 0), 110); c.put(d + B * 6 < 23, tone("night", 1), 235); c.put((d + B * 6 >= 21) & (d + B * 6 < 23.5), tone("violet", 3))
    elif fx == "cracks":
        for a in (200, 235, 270, 305, 340, 20, 160, 90):
            p = [(X, Y + 6 * k)]; aa = math.radians(a)
            for i in range(4): p.append((p[-1][0] + 9 * k * math.cos(aa) + rng.uniform(-3, 3) * k, p[-1][1] + 7 * k * math.sin(aa) + rng.uniform(-3, 3) * k))
            c.flat(c.L([(x + k * .8, y + k * .8) for x, y in p], 2.4 * k, .8, curve=False), tone(col, 4)); c.flat(c.L(p, 2.6 * k, .7, curve=False), tone("night", 0))


def fx_front(c, fx, rng, pool):
    W, H = c.w, c.h; k = H / 40; c.at(0, 0)
    if fx in ("slash", "triple_slash"):
        for i in ((0,) if fx == "slash" else (-11, 0, 11)):
            o = i * k; L = .7 if fx == "triple_slash" and i else 1; mx, my = W * .5 + o, H * .5; q = lambda t, b: (mx + (W * .33 * t + b * k) * L, my - (H * .54 * t - b * .8 * k) * L)
            t = 1.3 if fx == "triple_slash" else 2; a = [q(1, 0), q(0, t), q(-1, 0)]; b = [q(-1, 0), q(0, -t), q(1, 0)]
            m = c.P(smooth(a) + smooth(b)); c.edge(m, tone("red", 2)); c.flat(m, tone("bone", 5)); c.flat(c.L(a, .6, 1.1 * k, .6), tone("red", 4))
    elif fx == "impact":
        for a in (20, 75, 160, 215, 330): r = math.radians(a + rng.uniform(-10, 10)); c.flat(c.L([(W / 2 + 19 * k * math.cos(r), H / 2 + 15 * k * math.sin(r)), (W / 2 + 27 * k * math.cos(r), H / 2 + 21 * k * math.sin(r))], 2 * k, .8), tone("bone", 5))
    elif fx in ("sparkle", "glow"):
        for i in range(7 if fx == "sparkle" else 3):
            a = rng.uniform(0, 6.28); x, y = W / 2 + math.cos(a) * rng.uniform(15, 28) * k, H / 2 + math.sin(a) * rng.uniform(9, 16) * k; q = rng.choice((1, 2, 3)) * k; c.flat(c.L([(x - q, y), (x + q, y)], 1) | c.L([(x, y - q), (x, y + q)], 1), tone("ember", 5)); c.flat(c.E(x, y, max(.6, q * .3)), tone("bone", 5))
    elif fx == "drip":
        r = "green" if pool != "Curse" else "violet"
        for i in range(9): x = (i + rng.random()) / 9 * W; L = rng.uniform(3, 13) * k * (1.3 if x < W * .28 or x > W * .72 else .5); m = c.L([(x, -2), (x, L)], 3.6 * k, 2 * k) | c.E(x, L, 1.7 * k, 2 * k); c.edge(m, tone(r, 0)); c.flat(m, tone(r, 3)); c.flat(c.E(x - .5 * k, L, .7 * k), tone(r, 5))
    elif fx == "embers":
        for _ in range(16): x, y = rng.uniform(0, W), rng.uniform(0, H); c.flat(c.L([(x, y), (x + rng.uniform(-1, 1.5) * k, y - rng.uniform(0, 2.4) * k)], 1.1 * k ** .7, .7), tone("ember", rng.choice((3, 4, 5))))
    elif fx == "snow":
        for _ in range(24): x, y = rng.uniform(0, W), rng.uniform(0, H); c.flat(c.E(x, y, rng.choice((.6, .6, 1.2)) * k ** .6), tone("bone", 5))


def shadowed(dst, layer, k=1):
    n = layer.a[..., 3] > 0; sh = np.roll(np.roll(n, int(2 * k), 0), int(1 * k), 1); sh[:int(2 * k)] = 0; dst.put(sh & ~n, tone("night", 0), 105); dst.over(layer)


MINE = dict(stomp="mammoth_foot", footprints="mammoth_prints", eye="mammoth_eye")  # Hilda is not a reptile
BY_ID = dict(big_jumper="jumper", matching_jumpers="jumpers", static_wool="wool_spark", winter_sleep="mammoth_sleep", pebble_from_home="pebble", deep_snow="drift", on_the_edge="overhang", whole_mountain="mountain")


def put(s, name, anim, x, y, flip=False, frame=None, out=True):
    """A hero in fight size with their face at x, y."""
    im, fx_, fy = bust(name, anim, flip, frame); L = Cv(s.w, s.h, 0, 0, 1); q = Image.new("RGBA", (s.w, s.h)); q.paste(im, (round(x - fx_), round(y - fy))); L.a[:] = np.array(q); shadowed(s, L, 1)


def herd_(s, col, *spec):  # a family, far off
    for x, y, k in spec:
        with s.sub(x, y, k): s.flat(s.B([(-14, -4), (-14, -11), (-6, -16), (3, -14), (5, -4)]) | s.E(6, -15, 6, 6.6) | s.L([(10, -13), (13, -6), (12, 0)], 3.6, 2) | s.R(-14, -6, -9, 0) | s.R(-1, -6, 4, 0), col); s.flat(s.L([(8, -10), (14, -7), (18, -11)], 1.6 / max(k, .5)), tone("bone", 5))


SCENE = dict(  # cards that are about her rather than about a thing
    trunk_swat=lambda s: put(s, "mammoth", "attack", 20, 22, frame=1), pardon_me=lambda s: put(s, "mammoth", "attack", 38, 22, True, 1), stand_very_still=lambda s: (put(s, "mammoth", "idle", 34, 22), [s.flat(s.E(x, y, 1.6), tone("bone", 5)) for x, y in ((27, 2), (33, 1), (39, 3))]),
    after_you=lambda s: (put(s, "hyrax", "idle", 58, 25), put(s, "mammoth", "blink", 26, 22)), group_hug=lambda s: (put(s, "seal", "blink", 8, 24), put(s, "hyrax", "blink", 60, 26, True), put(s, "mammoth", "blink", 34, 21)),
    long_run_up=lambda s: put(s, "mammoth", "attack", 38, 21, frame=0), up_you_get=lambda s: (put(s, "dino", "hurt", 55, 30, True), put(s, "mammoth", "cast", 20, 24, frame=0)),
    all_of_their_names=lambda s: (herd_(s, tone("violet", 2), (57, 14, .45), (42, 13, .36)), herd_(s, tone("violet", 4), (58, 33, .72), (38, 34, .5)), put(s, "mammoth", "blink", 15, 23)), hard_to_stop=lambda s: put(s, "mammoth", "attack", 40, 20, frame=2))


def art(d, idx=0, w=66, h=40):
    if d["pool"] == "Mammoth" and d.get("file") == "mammoth": d = {**d, "motif": BY_ID.get(d["id"], MINE.get(d["motif"], d["motif"]))}
    m, bg, fx, pool = d["motif"], d.get("bg") or "plain", d.get("fx") or "none", d["pool"]
    if m not in motifs.M: print("  unknown motif", m, "in", d["id"], file=sys.stderr); m = "star"
    if d.get("file") == "duo": return duo(d, w, h)
    seed = zlib.crc32(d["id"].encode()); rng = random.Random(seed); s = backdrop(bg, seed, w, h); k = h / 40
    s.vignette(70, (CLASS[pool], 1)); fx_back(s, fx, rng, pool)
    r = ramp_for(m, pool, idx); v = idx % 5; flip = rng.random() < .5 if m not in ("scroll", "whistle") else False; tilt = 0 if m in GROUNDED else rng.uniform(-9, 9)
    if d["id"] in SCENE and (w, h) == (66, 40): SCENE[d["id"]](s); fx_front(s, "none" if fx == "slash" else fx, rng, pool); s.a[..., 3] = 255; return s.img()
    if fx in ("slash", "triple_slash") and m in ("claw", "bite", "sword"): fx_f = fx
    y = h / 2 + (0 if m not in GROUNDED else .5); spots = [(w / 2 + rng.uniform(-3, 3), y, .92 + rng.uniform(-.04, .05), tilt, flip)]
    if m not in SOLO:
        if v == 1: spots = [(w * .3, y - 2 * k, .62, -14, flip), (w * .63, y + 1 * k, .86, 10, flip)]
        elif v == 2: spots = [(w * .22, y + 3 * k, .58, -20, False), (w * .78, y + 3 * k, .58, 20, True), (w * .5, y, .86, 0, flip)]
        elif v == 3: spots = [(w * .5, y + 2 * k, 1.2, tilt, flip)]
        elif v == 4: spots = [(w * .5, y, .92, 24 if flip else -24, flip)]
    elif v in (1, 3) and m not in ("sunbeam", "wave"): spots = [(w * (.42 if flip else .58), y + (1.5 * k if m not in GROUNDED else 0), 1.06 if m not in GROUNDED else .98, tilt, flip)]
    elif v == 2: spots = [(w * (.6 if flip else .4), y, .86, -tilt, not flip)]
    if m in GROUNDED and bg not in ("deep", "void", "sky"):
        for (x, yy, sc, *_x) in spots: s.at(0, 0); s.flat(s.E(x, yy + 18 * sc * k, 17 * sc * k, 2.6 * k), tone("night", 0), 90)
    for x, yy, sc, t, f in spots:
        L = Cv(w, h, x, yy, sc * k, t, f); motifs.draw(L, m, r); shadowed(s, L, k)
    fx_front(s, fx, rng, pool); s.a[..., 3] = 255
    return s.img()


FACE = dict(dino=(38, 17), seal=(42, 27), hyrax=(26, 23), ptero=(46, 36), mammoth=(50, 36))  # middle of the face in the trimmed idle picture
SPR = {}


def bust(name, anim, flip, frame=None):
    """A hero at the size they have in fights, and where their face is."""
    if not SPR: SPR.update(json.loads((ASSETS / "sprites/sprites.json").read_text()))
    j = SPR[name]; a = j["anims"][anim]; f = frame if frame is not None else 1 if anim == "cast" else 0; im = Image.open(ASSETS / f"sprites/{name}.png").convert("RGBA").crop((j["w"] * f, j["h"] * a["row"], j["w"] * (f + 1), j["h"] * (a["row"] + 1))); b = j["anims"]["idle"]; i0 = Image.open(ASSETS / f"sprites/{name}.png").convert("RGBA").crop((0, j["h"] * b["row"], j["w"], j["h"] * (b["row"] + 1))).getbbox()
    fx, fy = i0[0] + FACE[name][0], i0[1] + FACE[name][1]; return (im.transpose(Image.FLIP_LEFT_RIGHT), j["w"] - 1 - fx, fy) if flip else (im, fx, fy)


def duo(d, w=66, h=40):
    """Two heroes and the thing between them. Whoever owns the card stands on the left; the upper right stays calm for the duo mark."""
    seed = zlib.crc32(d["id"].encode()); rng = random.Random(seed); s = backdrop(d.get("bg") or "plain", seed, w, h); fx = d.get("fx") or "none"; _, me, you = d["id"].split("_")
    s.vignette(70, (CLASS[d["pool"]], 1)); fx_back(s, fx if fx in ("glow", "sparkle", "rays") else "none", rng, d["pool"])
    for name, x, y, flip in ((you, 52, 22, True), (me, 14, 19, False)):
        put(s, name, "blink" if d["kind"] == "Skill" and rng.random() < .4 else "attack" if d["kind"] == "Attack" else "idle", x, y, flip)
    m = "paw" if d["motif"] == "duo_paws" else d["motif"]; L = Cv(w, h, 33, 30, .44, rng.uniform(-8, 8)); motifs.draw(L, m if m in motifs.M else "star", ramp_for(m, d["pool"], 0)); shadowed(s, L, 1)
    s.a[..., 3] = 255; return s.img()


# ------------------------------------------------------------------ frames
FW, FH = 78, 108
WIN = (6, 17)           # art window origin
TXT = (5, 63, 73, 103)  # rules text box


def window(c, kind):
    x0, y0 = WIN; x1, y1 = x0 + 66, y0 + 40
    if kind == "Attack": return c.P([(x0 + 5, y0), (x1 - 5, y0), (x1, y0 + 5), (x1, y1 - 9), (x1 - 9, y1), (x0 + 9, y1), (x0, y1 - 9), (x0, y0 + 5)]) & ~c.P([(x0 + 28, y0 - 1), (x0 + 38, y0 - 1), (x0 + 33, y0 + 4)])
    if kind == "Power": return c.P(smooth([(x0, y0 + 20), (x0 + 6, y0 + 8), (x0 + 18, y0 + 1.5), (x0 + 33, y0), (x0 + 48, y0 + 1.5), (x0 + 60, y0 + 8), (x1, y0 + 20)]) + [(x1, y1), (x0, y1)])
    if kind == "Curse": return c.P([(x0 + i * 6, y0 + (3 if i % 2 else 0)) for i in range(12)] + [(x1, y1 - 2)] + [(x1 - i * 6, y1 - (3 if i % 2 else 0)) for i in range(12)])
    if kind == "Status": return c.R(x0 + 1, y0 + 1, x1 - 1, y1 - 1)
    r = 5; return c.R(x0 + r, y0, x1 - r, y1) | c.R(x0, y0 + r, x1, y1 - r) | c.E(x0 + r, y0 + r, r) | c.E(x1 - r, y0 + r, r) | c.E(x0 + r, y1 - r, r) | c.E(x1 - r, y1 - r, r)


def rr(c, x0, y0, x1, y1, r): return c.P([(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r), (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)])


THEME = dict(mammoth=("walnut", "teal", "teal"), ptero=("plum", "plum", "gold"), dino=("clay", "red", "ember"), seal=("blue", "blue", "teal"), hyrax=("gold", "moss", "green"), neutral=("steel", "stone", "bone"), curse=("violet", "night", "violet"), status=("stone", "ash", "stone"))
TRIM = dict(Attack="red", Skill="steel", Power="gold", Status="ash", Curse="violet")


def frame(pool, kind):
    R, dark, acc = THEME[pool]; c = Cv(FW, FH, 0, 0); body = rr(c, 1, 1, FW - 1, FH - 1, 4)
    c.flat(rr(c, 0, 0, FW, FH, 4), tone(R, 0)); c.paint(body, R, rr=3, out=False, light=-.12)
    # material texture in the border, by class
    n = c.down(body) & ~nd.binary_dilation(c.down(window(c, kind)), iterations=2); yy, xx = np.mgrid[0:FH, 0:FW]; T = tone(R, 2); Lc = tone(R, 4)
    if pool == "dino": q = (yy + 3 * ((xx // 6) % 2)) % 6; e = (xx % 6); c.put(n & (((q == 4) & (e > 0) & (e < 5)) | ((q == 3) & ((e == 0) | (e == 5)))), T)
    elif pool == "seal": c.put(n & ((yy + np.round(1.4 * np.sin(xx / 3.2)).astype(int)) % 7 == 0), T); c.put(n & ((yy + np.round(1.4 * np.sin(xx / 3.2)).astype(int)) % 7 == 1) & (xx % 10 < 5), Lc)
    elif pool == "hyrax": rs = np.random.RandomState(4); c.put(n & (rs.rand(FH, FW) < .07), T); c.put(n & ((xx + yy * 2) % 13 == 0) & (yy % 3 > 0), T)
    elif pool == "ptero": c.put(n & ((xx + yy) % 8 == 0), T); c.put(n & ((xx + yy) % 8 == 1), Lc); c.put(n & ((xx - yy) % 24 == 0), T)
    elif pool == "mammoth":  # walnut: long grain that parts round the knots
        g = (xx + np.round(1.5 * np.sin(yy / 9. + xx // 9) + .8 * np.sin(yy / 4.1)).astype(int)); c.put(n & (g % 4 == 0) & ((yy + xx * 5) % 19 > 3), T); c.put(n & (g % 8 == 1) & ((yy + xx * 7) % 13 < 7), Lc)
    elif pool in ("neutral", "status"): rs = np.random.RandomState(7); c.put(n & (nd.gaussian_filter(rs.rand(FH, FW), 1.1) < .43), T)
    else: c.put(n & ((xx * 3 + yy * 5 + (xx * yy // 7)) % 11 == 0), T)
    # inset panels: title, text
    for x0, y0, x1, y1 in ((9, 3, 75, 14.5), (TXT[0] - 1, TXT[1] - 1, TXT[2] + 1, TXT[3] + 1)):
        m = rr(c, x0, y0, x1, y1, 2.5); c.edge(m, tone(R, 0)); c.flat(rr(c, x0 + 1, y0 + 1, x1 + .5, y1 + .9, 2.5) & ~m, tone(R, 5)); c.flat(m, tone(dark, 1) if dark != "ash" else tone("ash", 1)); c.flat(rr(c, x0, y0, x1, y1, 2.5) & c.R(x0, y0, x1, y0 + 1), tone(dark, 0))
    # window with kind-coloured trim
    w = window(c, kind); n = c.down(w); d1 = nd.binary_dilation(n); d2 = nd.binary_dilation(d1, np.ones((3, 3))); tr = TRIM[kind]
    c.put(nd.binary_dilation(d2) & ~d2, tone(R, 0)); c.put(d2 & ~n, tone(tr, 3)); up = np.roll(d2, 1, 0) & np.roll(d2, 1, 1); c.put(d2 & ~n & ~up, tone(tr, 5)); c.put(d1 & ~n & (yy > 36), tone(tr, 2))
    # class ornaments
    if pool == "dino":
        for sx, x in ((1, 0), (-1, FW)):
            c.paint(c.P([(x, 56), (x + sx * 5, 58), (x, 62)]), "ivory", rr=2); c.paint(c.P([(x, 49), (x + sx * 4, 51), (x, 54)]), "ivory", rr=2)
            c.paint(c.P([(x + sx * 1, FH - 1), (x + sx * 1, FH - 9), (x + sx * 9, FH - 1)]), "ivory", rr=3)
        c.paint(c.P([(FW - 1, 1), (FW - 11, 1), (FW - 1, 11)]), "ivory", rr=3)
    elif pool == "seal":
        for sx, x in ((1, 0), (-1, FW)):
            c.paint(c.B([(x + sx * 1, FH - 1), (x + sx * 1, FH - 11), (x + sx * 4, FH - 7), (x + sx * 8, FH - 4.5), (x + sx * 13, FH - 1)]), "teal", rr=4); c.paint(c.E(x + sx * 4.5, FH - 4, 2), "white", light=.2)
            c.paint(c.E(x + sx * 3.5, 58, 2.6), "white", light=.2)
        c.paint(c.E(FW - 4.5, 4.5, 2.8), "white", light=.2)
    elif pool == "hyrax":
        for sx, x in ((1, 0), (-1, FW)):
            for a, L in ((-80, 11), (-45, 8), (-10, 11)):
                with c.sub(x + sx * 2, FH - 2, rot=(a + 90 if sx > 0 else -a - 90)): c.paint(c.P(smooth([(-2.6, 0), (-2.8, -L * .55), (0, -L)]) + smooth([(0, -L), (2.8, -L * .55), (2.6, 0)])), "green", rr=3)
        c.paint(c.B([(FW - 1, 1), (FW - 12, 2), (FW - 8, 8), (FW - 1, 11)]), "green", rr=4); c.paint(c.E(FW - 4, 4, 2.4), "ember", light=.2)
    elif pool == "ptero":  # folded wings at the foot, brass rivets, a goggle lens for a corner
        for sx, x in ((1, 0), (-1, FW)):
            q = lambda pts: [(x + sx * a, FH - b) for a, b in pts]
            m = c.P(smooth(q([(1, 21), (4.6, 13), (9, 9)])) + smooth(q([(9, 9), (13, 6), (20, 1)])) + q([(1, 1)])); c.paint(m, "pink", rr=4, light=.02)
            for p in (((1.4, 1.4), (5, 12)), ((1.4, 1.4), (12, 6.4))): c.flat(c.L(q(p), 1.3) & m, tone("plum", 1))
            c.paint(c.L(q([(2, 22), (2, 2), (21, 2)]), 2, curve=False), "gold", rr=1.4); c.paint(c.E(x + sx * 3.4, 58, 2.3), "gold", rr=1.6, light=.1)
        c.paint(c.E(FW - 4, 4, 3.6), "gold", rr=1.6); m = c.E(FW - 4, 4, 2.1); c.flat(m, tone("teal", 3)); c.flat(m & c.E(FW - 4.8, 3.2, 1.1), tone("teal", 5))
    elif pool == "mammoth":  # knitted corners, a tusk on either side of the foot, a bell for a corner
        for sx, x in ((1, 0), (-1, FW)):
            m = c.P([(x + sx, FH - 1), (x + sx, FH - 22), (x + sx * 4, FH - 22), (x + sx * 5, FH - 12), (x + sx * 12, FH - 5), (x + sx * 22, FH - 4), (x + sx * 22, FH - 1)]); c.paint(m, "teal", rr=2, light=.02); k = c.down(m); u = xx if sx > 0 else FW - 1 - xx
            c.put(k & ((yy + np.abs(u % 4 - 2)) % 4 == 0), tone("teal", 1)); c.put(k & ((yy + np.abs(u % 4 - 2)) % 4 == 2) & (u < 6), tone("teal", 5))
            c.paint(c.P(smooth([(x + sx * 1.6, FH - 13), (x + sx * 3, FH - 6), (x + sx * 8, FH - 2), (x + sx * 16, FH - 2.6)]) + smooth([(x + sx * 16, FH - 2.6), (x + sx * 9, FH - 5), (x + sx * 5.4, FH - 8), (x + sx * 4.6, FH - 13)])), "ivory", rr=3, light=.06)
            c.paint(c.E(x + sx * 3.4, 58, 2.4), "teal", rr=2, light=.15); c.flat(c.L([(x + sx * 1.8, 58.6), (x + sx * 3.4, 57), (x + sx * 5, 58)], .8), tone("teal", 1))
        motifs.hilda_bell(c, FW - 5.4, 6.4, .42)
    elif pool == "curse":
        for sx, x in ((1, 0), (-1, FW)):
            c.paint(c.L([(x + sx * 1, FH - 22), (x + sx * 5, FH - 12), (x + sx * 2, FH - 5), (x + sx * 12, FH - 3)], 3.4, 3, 1), "night", light=.3); c.paint(c.L([(x + sx * 2, 48), (x + sx * 5, 57), (x + sx * 1, 64)], 3, 1), "night", light=.3)
    else:
        for x, y in ((4, FH - 5), (FW - 4.5, FH - 5), (FW - 4.5, 4.5), (4, 58), (FW - 4.5, 58)): c.paint(c.E(x, y, 1.9), "gold" if pool == "neutral" else "stone", light=.1)
    c.a[n] = 0
    c.a[~c.down(rr(c, 0, 0, FW, FH, 4))] = 0
    return c.img()


def plate(kind):
    """24x10 three-slice for the "Kind - Tag" label: 8px caps, stretch the middle."""
    c = Cv(24, 10, 0, 0); R = {"Skill": "blue"}.get(kind, TRIM[kind]); m = c.P([(1, 5), (5, 1), (19, 1), (23, 5), (19, 9), (5, 9)]); c.paint(m, R, rr=2, light=-.2, hi=4); c.flat(c.P([(3.5, 5), (6.5, 2), (17.5, 2), (20.5, 5), (17.5, 8), (6.5, 8)]), tone(R, 1)); return c.img()


def slice3(im, w, cap=8):
    o = Image.new("RGBA", (w, im.height)); o.paste(im.crop((cap, 0, im.width - cap, im.height)).resize((w - 2 * cap, im.height), 0), (cap, 0)); o.paste(im.crop((0, 0, cap, im.height)), (0, 0)); o.paste(im.crop((im.width - cap, 0, im.width, im.height)), (w - cap, 0)); return o


def gem(r, s=11):
    c = Cv(s, s, s / 2, s / 2, s / 11); m = {"starter": c.E(0, 0, 3), "common": c.E(0, 0, 3.6)}.get(r, c.P([(0, -4.6), (4.6, 0), (0, 4.6), (-4.6, 0)]))
    if r == "rare": m = c.P(star_pts(5, 5.2, 2.5, cy=.3))
    if r in ("boss",): m = c.P([(-4, 3.6), (-4.6, -3.6), (-2, -.6), (0, -4.6), (2, -.6), (4.6, -3.6), (4, 3.6)])
    if r == "special": m = c.P(star_pts(4, 5, 2))
    R = dict(starter="stone", common="bone", uncommon="teal", rare="gold", boss="red", shop="pink", event="violet", special="ember")[r]; c.paint(m, R, light=.12); c.shine(-1.2, -1.3, .8); return c.img()


def energy(R, s=19):
    c = Cv(s, s, s / 2, s / 2, s / 19); c.paint(c.E(0, 0, 8.4), "gold", rr=2); m = c.E(0, 0, 6.2); c.edge(m, tone("gold", 0)); c.paint(m, R, out=False, light=-.18, hi=4); c.flat(c.arc(0, 0, 4.6, 195, 260, 1.4), tone(R, 5)); return c.img()


def back():
    c = Cv(FW, FH, 0, 0); c.flat(rr(c, 0, 0, FW, FH, 4), tone("night", 0)); c.paint(rr(c, 1, 1, FW - 1, FH - 1, 4), "gold", rr=3, out=False, light=-.1); m = rr(c, 5, 5, FW - 5, FH - 5, 3); c.edge(m, tone("gold", 0)); c.flat(m, tone("night", 2)); n = c.down(m); yy, xx = np.mgrid[0:FH, 0:FW]
    c.put(n & ((xx + yy) % 8 == 0), tone("night", 3)); c.put(n & ((xx - yy) % 8 == 0), tone("night", 3)); c.flat(c.ring(39, 54, 29, 29, 2), tone("gold", 3)); c.flat(c.E(39, 54, 26.5), tone("night", 1)); c.flat(c.ring(39, 54, 24, 24, 1), tone("gold", 2))
    # half tusk, half tide
    c.at(39, 54, .95); w = c.E(0, 0, 22); c.flat(w & c.B([(-24, 6), (-12, 2), (-2, 6), (8, 2), (16, 6), (26, 2), (26, 26), (-24, 26)]), tone("blue", 2)); c.flat(w & c.B([(-24, 12), (-12, 8), (-2, 12), (8, 8), (16, 12), (26, 8), (26, 26), (-24, 26)]), tone("blue", 3)); c.flat(w & c.L([(-24, 6), (-12, 2), (-2, 6), (8, 2), (16, 6), (26, 2)], 1.6), tone("blue", 5)); c.at(39, 50, .9); motifs.draw(c, "tusk")
    c.at(39, 47, .42); motifs.draw(c, "star"); c.at(0, 0)
    for x, y in ((10, 10), (FW - 10, 10), (10, FH - 10), (FW - 10, FH - 10)): c.paint(c.P([(x, y - 4), (x + 4, y), (x, y + 4), (x - 4, y)]), "ember", light=.1)
    c.a[~c.down(rr(c, 0, 0, FW, FH, 4))] = 0; return c.img()


def glow_frame():
    """White 90x120 halo (6px margin round the card); tint it in the client."""
    c = Cv(FW + 12, FH + 12, 0, 0); n = np.zeros((FH + 12, FW + 12), bool); n[6:-6, 6:-6] = Cv(FW, FH, 0, 0).down(rr(Cv(FW, FH, 0, 0), 0, 0, FW, FH, 4)); d = nd.distance_transform_edt(~n)
    from scenes import BAYER
    B = BAYER[np.arange(FH + 12)[:, None] % 4, np.arange(FW + 12) % 4]
    c.put((d > 0) & (d <= 1.5), (255, 255, 255)); c.a[(d > 1.5) & (d <= 3)] = (255, 255, 255, 150); c.a[(d > 3) & (d + B * 2.5 < 6)] = (255, 255, 255, 70); return c.img()


def frames():
    out = {}
    for p in ("dino", "seal", "hyrax", "ptero", "mammoth", "neutral"):
        for k in ("Attack", "Skill", "Power"): out[f"{p}_{k.lower()}"] = frame(p, k)
    out["status_status"] = frame("status", "Status"); out["curse_curse"] = frame("curse", "Curse")
    for r in "starter common uncommon rare boss shop event special".split(): out["gem_" + r] = gem(r)
    for k in TRIM: out["plate_" + k.lower()] = plate(k)
    out["energy"] = energy("ember"); out["back"] = back(); out["glow"] = glow_frame()
    for p, R in (("dino", "red"), ("seal", "blue"), ("hyrax", "green"), ("ptero", "plum"), ("mammoth", "teal"), ("neutral", "steel")): out["energy_" + p] = energy(R)
    d = ASSETS / "cards/frames"; d.mkdir(parents=True, exist_ok=True)
    for k, im in out.items(): im.save(d / f"{k}.png")
    return out


def compose(d, artim, title=None, text=(), cost=None):
    """Mock-up of a finished card, as the client lays it out."""
    from PIL import ImageDraw, ImageFont
    p = d["pool"].lower(); k = d["kind"]; k = {"status": "Status", "curse": "Curse"}.get(p, k); im = Image.new("RGBA", (FW, FH)); im.paste(artim, WIN); im.alpha_composite(Image.open(ASSETS / f"cards/frames/{p}_{k.lower()}.png"))
    F = ImageFont.truetype(str(ASSETS / "fonts/body.ttf"), 8); D = ImageFont.truetype(str(ASSETS / "fonts/display.ttf"), 16); dr = ImageDraw.Draw(im); dr.fontmode = "1"
    def ctr(s, x, y, f, col, sh=None):
        w = dr.textlength(s, font=f); X = round(x - w / 2)
        if sh: [dr.text((X + a, y + b), s, font=f, fill=sh) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1))]
        dr.text((X, y), s, font=f, fill=col)
    ctr(title or d["name"], 45, 5, F, tone("bone", 5)); lab = " - ".join([k] + [t.title() for t in d.get("tags", [])]); w = int(dr.textlength(lab, font=F)); w = min(76, w + 14 + (w % 2)); im.alpha_composite(slice3(Image.open(ASSETS / f"cards/frames/plate_{k.lower()}.png"), w), (39 - w // 2, 53)); ctr(lab, 39, 54, F, tone("bone", 5))
    im.alpha_composite(Image.open(ASSETS / f"cards/frames/gem_{d['rarity'].lower()}.png"), (34, 12))
    if isinstance(text, str):
        L = [""]
        for wd in text.split(): L = L[:-1] + [(L[-1] + " " + wd).strip()] if dr.textlength((L[-1] + " " + wd).strip(), font=F) <= 69 else L + [wd]
        text = L
    n = len(text); q = 9 if n < 5 else 7 if n == 5 else 6; y0 = 83 - (n * q - (q - 6)) / 2 - 1; [ctr(t, 39, round(y0 + i * q), F, tone("bone", 5)) for i, t in enumerate(text)]
    if cost is not None: e = f"energy_{p}"; e = ASSETS / f"cards/frames/{e}.png"; e = e if e.exists() else ASSETS / "cards/frames/energy.png"; im.alpha_composite(Image.open(e), (0, 0)); ctr(str(cost), 10, 1, D, tone("bone", 5), tone("night", 0))
    return im


def age(d): return (d["pool"] == "Ptero") + 2 * (d["file"] == "mammoth") + 4 * (d["file"] == "duo") + 8 * (d["file"] == "hollow_star")  # each wave after the last


def main():
    frames(); cnt = Counter(); out = ASSETS / "cards"; ims, lab = [], []
    for d in sorted(load("cards"), key=age):  # expansion last, so the older pictures keep their poses
        im = art(d, cnt[d["motif"]]); cnt[d["motif"]] += 1; im.convert("RGB").save(out / f"{d['id']}.png"); ims.append(im); lab.append(d["id"])
    im = art(dict(id="missing", motif="eye", bg="void", fx="glow", pool="Neutral")); im.convert("RGB").save(out / "missing.png"); print("cards", len(ims)); return ims, lab, cnt


if __name__ == "__main__":
    ims, lab, cnt = main()
    if ims:
        for i in range(0, len(ims), 72): sheet(ims[i:i + 72], 9, 3, labels=lab[i:i + 72]).save(f"/tmp/claude-0/s/374069056450/scratchpad/art2/cards{i // 72}.png")
    print(cnt.most_common(80))
