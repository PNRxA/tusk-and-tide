"""UI kit: 9-patch panels, buttons, bars, orbs, controls, cursors, logo, app icon. Writes ui/ui.json with margins."""
import json, math
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from vec import Cv, tone, smooth, star_pts, sheet
from icons import Ic, col
from cards import rr
from scenes import backdrop
import motifs
from content import ASSETS

OUT = ASSETS / "ui"; NINE, INFO, ims = {}, {}, []


def save(name, c, nine=None, **info):
    im = c.img() if hasattr(c, "img") else c; im.save(OUT / f"{name}.png"); ims.append((name, im))
    if nine is not None: NINE[name] = dict(zip(("left", "top", "right", "bottom"), nine if isinstance(nine, tuple) else (nine,) * 4))
    if info: INFO[name] = info


def grainy(c, m, cols, th, seed, sx=1., sy=1.):
    n = nd.gaussian_filter(np.random.RandomState(seed).rand(c.h, c.w), (sy, sx), mode="wrap"); n = (n - n.min()) / (n.max() - n.min()); k = c.down(m)
    for co, (a, b) in zip(cols, th): c.put(k & (n >= a) & (n < b), col(co))


def panels():
    # stone: chiselled slab with corner studs
    c = Ic(48); c.p(rr(c, 1, 1, 47, 47, 4), "stone", rr=3.5); m = rr(c, 6, 6, 42, 42, 2.5); c.o(m, "stone0"); c.f(rr(c, 7, 7, 43, 43, 2.5) & ~m, "stone4"); c.f(m, "stone1"); c.f(m & c.R(6, 6, 42, 8), "stone0")
    ring = rr(c, 2, 2, 46, 46, 3) & ~rr(c, 5, 5, 43, 43, 3); grainy(c, ring, ("stone2", "stone4"), ((0, .3), (.82, 1)), 3)
    for x, y in ((5, 5), (43, 5), (5, 43), (43, 43)): c.p(c.E(x, y, 2.6), "gold", light=.05)
    save("panel_stone", c, 12)
    # wood: planks with rope-bound corners
    c = Ic(48); c.p(rr(c, 1, 1, 47, 47, 3), "fur", rr=3); m = rr(c, 6, 6, 42, 42, 1.5); c.o(m, "fur0"); c.f(m, "fur2"); grainy(c, m, ("fur1", "fur3"), ((0, .3), (.75, 1)), 5, 7, .5); [c.f(c.R(6, y, 42, y + 1), "fur0") for y in (17, 30)]; [c.f(c.R(6, y + 1, 42, y + 2), "fur3") for y in (17, 30)]; c.f(m & c.R(6, 6, 42, 7), "fur0")
    for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        X = lambda x: x if not sx else 48 - x; Y = lambda y: y if not sy else 48 - y
        for k in (5, 8, 11): c.p(c.L([(X(k), Y(1.6)), (X(1.6), Y(k))], 1.6), "bone", light=.05 if k != 8 else -.1)
    save("panel_wood", c, 13)
    # parchment: torn edge
    rs = np.random.RandomState(2); c = Ic(48); e = lambda t: rs.uniform(.6, 2.6); pts = [(t, e(t)) for t in range(3, 46, 3)] + [(48 - e(t), t) for t in range(3, 46, 3)] + [(t, 48 - e(t)) for t in range(45, 2, -3)] + [(e(t), t) for t in range(45, 2, -3)]
    m = c.P(pts); c.p(m, "bone", rr=4, light=.1); q = rr(c, 5, 5, 43, 43, 3); c.f(q, "bone4"); grainy(c, q, ("bone3",), ((0, .22),), 9, 1.6, 1.6); save("panel_parchment", c, 10)
    c = Ic(32); c.p(rr(c, 1, 1, 31, 31, 3), "gold", rr=2, light=-.1); m = rr(c, 3, 3, 29, 29, 2); c.o(m, "gold0"); c.f(m, "night1"); c.f(rr(c, 4, 4, 28, 28, 1) & ~rr(c, 5, 5, 27, 27, 1), "night2"); save("panel_dark", c, 8)
    c = Ic(16); m = rr(c, 0, 0, 16, 16, 2); c.f(m, "stone0"); c.f(rr(c, 1, 1, 15, 15, 1.5), "stone3"); c.f(rr(c, 2, 2, 14, 14, 1), "stone0"); c.a[c.a[..., 3] > 0, 3] = np.where((c.a[c.a[..., 3] > 0][:, :3] == col("stone0")).all(1), 238, 255); save("tooltip", c, 5)
    c = Ic(20); c.f(rr(c, 0, 0, 20, 20, 2), "stone0"); c.f(rr(c, 1, 2, 19, 19, 2), "stone1"); c.f(c.R(2, 18, 18, 19), "stone3"); save("slot", c, 5)
    c = Ic(20); c.f(rr(c, 0, 0, 20, 20, 2), "ember4"); c.f(rr(c, 1, 1, 19, 19, 1.5), "ember2"); c.a[2:18, 2:18] = 0; save("select", c, 5)
    c = Ic(24, 20); c.p(c.P([(2, 20), (2, 4), (5, 1), (19, 1), (22, 4), (22, 20)]), "fur", rr=2.4); save("tab", c, (7, 6, 7, 2)); c = Ic(24, 20); c.p(c.P([(2, 20), (2, 4), (5, 1), (19, 1), (22, 4), (22, 20)]), "gold", rr=2.4, light=.05); save("tab_active", c, (7, 6, 7, 2))
    c = Ic(64, 7); c.f(c.R(0, 3, 64, 4), "gold2"); c.f(c.R(6, 2.9, 58, 3.9), "gold4"); c.p(c.P([(32, .4), (36, 3.5), (32, 6.6), (28, 3.5)]), "ember"); save("divider", c, (8, 0, 8, 0))
    c = Ic(48, 18); c.p(c.P([(1, 4), (10, 4), (10, 17), (1, 17), (5, 10.5)]), "red", light=-.3); c.p(c.P([(47, 4), (38, 4), (38, 17), (47, 17), (43, 10.5)]), "red", light=-.3); c.p(c.R(7, 1, 41, 14), "red", rr=2.4); save("ribbon", c, (13, 4, 13, 6))


def button(R, state, w=32, h=20, rad=3):
    c = Ic(w, h); dy = 2 if state == "pressed" else 0; R_ = "stone" if state == "disabled" else R
    if not dy: c.f(rr(c, 0, 3, w, h, rad), R_ + "0"); c.f(rr(c, 1, 4, w - 1, h - 1, rad), R_ + "1")
    else: c.f(rr(c, 0, 2, w, h, rad), R_ + "0")
    m = rr(c, 1, 1 + dy, w - 1, h - 3 + dy * .5, rad); c.o(m, R_ + "0"); lo = {"normal": 2, "hover": 3, "pressed": 1, "disabled": 1}[state]; c.f(m, f"{R_}{lo + 1}"); c.f(m & c.R(0, h * .55, w, h), f"{R_}{lo}"); c.f(rr(c, 2, 1 + dy, w - 2, 2.2 + dy, 0), f"{R_}{min(5, lo + 2)}")
    return c


def buttons():
    for n, R in (("button", "fur"), ("button_primary", "ember"), ("button_blue", "blue"), ("button_red", "red"), ("button_green", "fern")):
        for s in ("normal", "hover", "pressed", "disabled"): save(f"{n}_{s}", button(R, s), (6, 6, 6, 7))
    for s, R in (("normal", "ember"), ("hover", "gold"), ("pressed", "clay"), ("disabled", "stone"), ("ready", "fern")):
        w, h = 80, 30; c = Ic(w, h); p = 2 if s == "pressed" else 0; sh = lambda i, y=0: c.P([(8 + i * .4, 3 + i + y), (w - 8 - i * .4, 3 + i + y), (w - 1 - i, h / 2 + y), (w - 8 - i * .4, h - 3 - i + y), (8 + i * .4, h - 3 - i + y), (1 + i, h / 2 + y)])
        c.f(sh(0, 2), "stone0"); c.p(sh(0, p), "gold" if s != "disabled" else "stone", rr=2.4); c.o(sh(4, p), "stone0"); c.p(sh(4, p), R, rr=5, light=-.12, out=False, hi=4)
        for x in (5.5, w - 5.5): c.p(c.E(x, h / 2 + p, 2.2), "red" if s != "disabled" else "stone", light=.1)
        save(f"end_turn_{s}", c, (16, 10, 16, 10))


def bars():
    c = Ic(24, 10); c.f(rr(c, 0, 0, 24, 10, 2), "stone0"); c.f(rr(c, 1, 1, 23, 9, 1), "bone2"); c.f(rr(c, 1, 5, 23, 9, 1), "bone1"); c.f(c.R(2, 2, 22, 8), "stone0"); save("bar_frame", c, 3, inner=[2, 2, 2, 2])
    for n, (a, b, d, e) in dict(hp=("red4", "red3", "red2", "red1"), block=("blue5", "blue4", "blue3", "blue2"), venom=("fern5", "fern4", "fern3", "fern2"), ghost=("bone5", "bone4", "bone4", "bone3"), burn=("ember5", "ember4", "ember3", "ember2"), xp=("gold5", "gold4", "gold3", "gold2")).items():
        c = Ic(4, 6)
        for y, k in enumerate((a, b, b, d, d, e)): c.f(c.R(0, y, 4, y + 1), k)
        save("bar_fill_" + n, c, 0)
    NINE["bond_bar"] = dict(left=5, top=3, right=5, bottom=3); INFO["bond_bar"] = dict(inner=[3, 3, 3, 3], fill="bar_fill_bond")  # drawn by icons.py
    for n, R in (("dino", "red"), ("seal", "blue"), ("hyrax", "fern"), ("ptero", "plum"), ("mammoth", "teal"), ("neutral", "steel"), ("empty", "stone")):
        c = Ic(40); c.p(c.E(20, 20, 18.4), "gold" if n != "empty" else "ash", rr=3.4); c.o(c.E(20, 20, 14.4), "stone0"); c.p(c.E(20, 20, 14.2), R, out=False, light=-.12); c.f(c.arc(20, 20, 11, 190, 262, 2), R + "5"); c.f(c.E(26.6, 27, 1.8, 1.2, -40), R + "4")
        if n != "empty":
            for a in (45, 135, 225, 315): x, y = 20 + 16.4 * math.cos(math.radians(a)), 20 + 16.4 * math.sin(math.radians(a)); c.p(c.E(x, y, 2.2), {"dino": "ivory", "seal": "white", "hyrax": "green", "ptero": "teal", "mammoth": "ivory", "neutral": "stone"}[n], light=.15)
        save("orb_" + n, c)


def controls():
    c = Ic(10, 24); c.f(rr(c, 0, 0, 10, 24, 2), "stone0"); c.f(rr(c, 1, 1, 9, 23, 2), "stone1"); save("scroll_track", c, (3, 4, 3, 4)); c = Ic(10, 20); c.p(rr(c, 1, 1, 9, 19, 2), "gold", rr=2); [c.f(c.R(3, y, 7, y + 1), "gold1") for y in (7, 9, 11)]; save("scroll_grabber", c, (3, 6, 3, 6))
    c = Ic(24, 8); c.f(rr(c, 0, 0, 24, 8, 2), "stone0"); c.f(rr(c, 1, 2, 23, 7, 1), "stone1"); save("slider_track", c, 3); c = Ic(24, 8); c.f(rr(c, 0, 0, 24, 8, 2), "stone0"); c.f(rr(c, 1, 1, 23, 7, 1), "ember3"); c.f(c.R(2, 1, 22, 3), "ember4"); save("slider_fill", c, 3); c = Ic(14); c.p(c.E(7, 7, 5.6), "gold"); c.p(c.E(7, 7, 2.4), "red", light=.1); save("slider_grabber", c)
    for n in ("off", "on"):
        c = Ic(14); c.p(rr(c, 1, 1, 13, 13, 2), "gold", rr=1.6); c.f(rr(c, 3, 3, 11, 11, 1), "stone1"); c.f(c.R(3, 3, 11, 4), "stone0")
        if n == "on": m = c.L([(4.4, 7), (6.4, 9.6), (11, 2.6)], 2.2, curve=False); c.o(m, "fern0"); c.f(m, "fern4")
        save("check_" + n, c)
    c = Ic(16); c.p(c.P([(1, 1), (12.4, 7.4), (7.6, 8.6), (11, 13.6), (8.6, 14.8), (5.6, 10), (2, 13)]), "ivory", rr=3); save("cursor", c, None, hotspot=[1, 1])
    c = Ic(18); c.p(c.B([(5, 17), (2.6, 11), (4, 8.6), (6, 10), (6, 3), (7.6, 1.2), (9.2, 3), (9.4, 7), (15, 8.4), (16, 11), (14, 17)]), "fur"); c.d("7,2 8,2", "bone5"); c.d("11,9 13,10", "fur1"); save("cursor_hand", c, None, hotspot=[7, 1])
    c = Ic(16); c.p(c.P([(8, 1), (15, 13), (8, 10), (1, 13)]), "red", rr=3); save("aim_head", c); c = Ic(8); c.p(c.E(4, 4, 2.6), "red"); save("aim_dot", c)
    for n, r in (("left", 0), ("right", 1)): c = Ic(12); c.p(c.P([(10, 1), (10, 11), (2, 6)] if not r else [(2, 1), (2, 11), (10, 6)]), "gold", rr=2); save("arrow_" + n, c)
    c = Ic(12); c.p(c.L([(3, 3), (9, 9)], 2.4) | c.L([(9, 3), (3, 9)], 2.4), "red"); save("close", c)
    c = Ic(18); c.f(rr(c, 1, 1, 17, 17, 4), "stone1"); c.o(rr(c, 1, 1, 17, 17, 4), "stone0"); m = c.E(9, 10, 4.4) | c.R(7.6, 3.6, 10.4, 7); c.f(m, "stone0"); c.o(m, "stone2"); save("potion_slot", c)
    c = Ic(16); c.p(c.P(star_pts(8, 7, 5, 0, 8, 8)), "steel"); c.f(c.E(8, 8, 2.2), "stone0"); save("gear", c)
    c = Ic(16); c.p(rr(c, 1, 2, 15, 11, 3) | c.P([(4, 9.5), (4, 14.6), (9, 9.5)]), "ivory", rr=2); [c.f(c.R(x, 6, x + 2, 8), "stone1") for x in (4, 7, 10)]; save("chat", c)
    c = Ic(16)
    for x, y in ((1, 3), (5.7, 1.6), (10.4, 3)): c.p(c.P([(x, y), (x + 4.7, 4.6 - y), (x + 4.7, 16.2 - y), (x, 11.6 + y)]), "ivory", rr=1)
    [c.f(c.R(x, y, x + 1, y + 1), "ember2") for x, y in ((3, 11), (5, 10), (7, 9), (9, 8))]; c.f(c.R(11, 5, 12, 6) | c.R(13, 5, 14, 6) | c.R(12, 6, 13, 7) | c.R(11, 7, 12, 8) | c.R(13, 7, 14, 8), "red3"); save("map", c)


def wedge(c, pts, ws, curve=True):
    """Letter stroke with flat, flared ends."""
    q = np.array(smooth(pts, n=14) if curve and len(pts) > 2 else pts, float); d = np.gradient(q, axis=0) if len(q) > 2 else np.array([q[1] - q[0]] * 2); d /= np.hypot(*d.T)[:, None]
    if len(q) == 2: t = np.linspace(0, 1, 16)[:, None]; q = q[0] + (q[1] - q[0]) * t; d = np.repeat(d[:1], 16, 0)
    w = np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(ws)), ws)[:, None] / 2; n = np.stack([-d[:, 1], d[:, 0]], 1); return c.P([tuple(p) for p in q + n * w] + [tuple(p) for p in (q - n * w)[::-1]])


def logo():
    W, H = 300, 96; c = Ic(W, H); F = [13, 9, 8.6, 9, 13]
    def letters(s, x, y):
        m = None
        for ch in s:
            w = dict(T=30, U=29, S=26, K=29, I=14, D=29, E=24)[ch]; A = lambda *p, ws=F, cv=True: wedge(c, [(x + a, y + b) for a, b in p], ws, cv)
            g = {"T": lambda: A((0, 5), (30, 5), ws=[15, 9, 9, 9, 15]) | A((15, 5), (15, 48), ws=[9, 9, 9, 15]), "U": lambda: A((5, 0), (5, 20), (7, 36), (14.5, 42.6), (22, 36), (24, 20), (24, 0), ws=[14, 9, 9, 9, 10, 9, 9, 9, 14]),
                 "S": lambda: A((23, 9), (15, 4.4), (6, 8), (5, 16), (13, 23), (21, 31), (19, 40), (10, 43.6), (1.4, 38), ws=[12, 9, 9, 9.6, 10, 9.6, 9, 9, 13]), "K": lambda: A((5, 0), (5, 48), ws=[14, 9, 9, 14]) | A((26, 0), (7, 26), ws=[13, 8, 7]) | A((11, 20), (27, 48), ws=[7, 9, 15]),
                 "I": lambda: A((7, 0), (7, 48), ws=[15, 9.4, 9.4, 15]), "D": lambda: (A((5, 0), (5, 48), ws=[13, 9, 9, 13]) | A((3, 4.5), (14, 5), (23, 13), (25, 24), (23, 35), (14, 43), (3, 43.5), ws=[9, 9, 9.4, 10, 9.4, 9, 9])), "E": lambda: A((5, 0), (5, 48), ws=[12, 9, 9, 12]) | A((3, 4.5), (23, 4.5), ws=[9, 8.4, 14]) | A((3, 24), (19, 24), ws=[8, 8, 12]) | A((3, 43.5), (24, 43.5), ws=[9, 8.4, 14])}[ch]()
            m = g if m is None else m | g; x += w + 3.4
        return m, x
    a, xa = letters("TUSK", 17, 20); b, xb = letters("TIDE", 172, 20)
    amp = wedge(c, [(x + 17, y + 1) for x, y in ((149, 62), (139, 50), (131, 39), (132, 32), (138, 30), (142, 35), (138, 42), (130, 48), (129, 57), (136, 62), (144, 58), (149, 48))], [9, 5, 5.4, 5, 5, 5, 5, 5.6, 6, 6, 5, 8])
    allm = c.down(a | b | amp)
    # backing: rising sun disc, wave band, deep outline
    c.f(c.E(155, 47, 44), "red2"); c.f(c.E(155, 47, 41), "red3"); c.f(c.E(155, 47, 35), "ember3"); c.f(c.E(155, 47, 28), "ember4"); [c.f(c.R(106, y, 206, y + 1.6 + i * .6), "violet2") for i, y in enumerate((58, 63, 69, 75.6))]
    keep = c.a.copy(); c.a[~c.down(c.E(155, 47, 44))] = 0
    out = nd.binary_dilation(allm, np.ones((3, 3)), iterations=3); c.put(nd.binary_dilation(out), tone("night", 0)); c.put(out, tone("night", 2)); sh = np.roll(allm, 2, 0) & ~allm; c.put(nd.binary_dilation(allm, iterations=2), tone("night", 0)); 
    # wave sweeping under the words
    yy, xx = np.mgrid[0:H, 0:W]; top = 73 + 2.6 * np.sin(xx / 8.2) + 1.4 * np.sin(xx / 3.7 + 1); bot = 90 - ((xx - 150) / 46.) ** 2 * 1.35 + 1.5 * np.sin(xx / 10.); band = (yy > top) & (yy < bot) & (xx > 8) & (xx < W - 8)
    c.put(nd.binary_dilation(band, np.ones((3, 3))) & ~band, tone("night", 0)); c.put(band, tone("blue", 2)); c.put(band & (yy < top + 3), tone("bone", 5)); c.put(band & (yy >= top + 3) & (yy < top + 5), tone("blue", 4)); c.put(band & (yy >= top + 5) & (yy < top + 9), tone("blue", 3)); c.put(band & (np.abs(yy - top - 11) < .8) & (np.sin(xx / 5.) > -.1), tone("blue", 4))
    # letters
    c.p(a, "bone", rr=3.6, out=False, light=.14, soft=.5); n = c.down(a); c.put(n & (yy > 61) & ((xx * 7 + yy * 3) % 11 < 2), tone("bone", 2))
    c.p(b, "teal", rr=3.6, out=False, light=.05, soft=.5); n = c.down(b); line = 46 + 2.4 * np.sin(xx / 6.); L = c.a.copy(); R = [tone("blue", i) for i in range(6)]; T = [tone("teal", i) for i in range(6)]
    for i in range(1, 6): c.put(n & (yy > line) & (L[..., :3] == T[i]).all(-1), R[i])
    c.put(n & (np.abs(yy - line) < 1), tone("bone", 5))
    c.p(amp, "ember", rr=2.4, light=.05, outc=tone("night", 0))
    # tusks hugging the title, falling star on top
    for sx, x in ((1, 9), (-1, W - 9)): c.p(c.P(smooth([(x + sx * 24, 90), (x + sx * 6, 85), (x - sx * 4, 70), (x - sx * 2, 50)]) + smooth([(x - sx * 2, 50), (x + sx * 2, 66), (x + sx * 11, 75), (x + sx * 28, 80)])), "ivory", rr=5)
    c.p(c.P(smooth([(155, 13), (167, 6), (187, 1)]) + smooth([(187, 1), (173, 11), (160, 20)])), "ember", light=.1); c.f(c.P([(157, 13), (175, 5.6), (160, 17)]), "ember5"); c.p(c.P(star_pts(5, 10, 4.4, -90, 154, 14)), "gold", light=.2); c.f(c.E(152, 13, 1.4), "bone5")
    return c


def icon():
    s = backdrop("dawn", 5, 64, 64); s.at(0, 0); yy, xx = np.mgrid[0:64, 0:64]
    c = Ic(64); c.a = s.a.copy(); c.f(c.E(32, 27, 19), "ember4"); c.f(c.E(32, 27, 15.6), "ember5"); L = Cv(64, 64, 32, 31, 1.32); motifs.draw(L, "tusk"); c.over(L); c.m("star", None, 32, 25, .66)
    top = 46 + 2.4 * np.sin(xx / 5.) + 1.2 * np.sin(xx / 2.3); c.put(yy > top - 1, tone("blue", 0)); c.put(yy > top, tone("bone", 5)); c.put(yy > top + 3, tone("blue", 4)); c.put(yy > top + 5, tone("blue", 3)); c.put(yy > top + 10, tone("blue", 2)); c.put((np.abs(yy - top - 8) < .7) & (np.sin(xx / 4.) > 0), tone("blue", 5))
    r = rr(c, 0, 0, 64, 64, 9); c.p(r & ~rr(c, 3.5, 3.5, 60.5, 60.5, 7), "gold", rr=2, out=False); c.o(rr(c, 4, 4, 60, 60, 7), "gold0") if 0 else c.put(c.down(rr(c, 3.5, 3.5, 60.5, 60.5, 7)) & ~nd.binary_erosion(c.down(rr(c, 3.5, 3.5, 60.5, 60.5, 7))), tone("gold", 0)); c.a[~c.down(r)] = 0; return c


def main():
    OUT.mkdir(parents=True, exist_ok=True); panels(); buttons(); bars(); controls(); save("logo", logo()); ic = icon().img(); save("icon", ic.resize((256, 256), 0)); ic.save(OUT / "icon_64.png")
    json.dump(dict(nine_patch=NINE, info=INFO, card=dict(size=[78, 108], art=[6, 17, 66, 40], title=dict(rect=[17, 4, 57, 10], font="body", size=8, baseline_top=5), cost=dict(pos=[0, 0], size=[19, 19], centre=[10, 9], font="display", font_size=16), gem=dict(pos=[34, 12]), plate=dict(y=53, centre_x=39, height=10, cap=8, pad=14, max_width=76), text=dict(rect=[4, 63, 70, 41], font="body", size=8, line_height={"1-4": 9, "5": 7, "6-7": 6}), glow=dict(offset=[-6, -6])),
        fonts=dict(body=dict(file="fonts/body.ttf", size=8), text=dict(file="fonts/text.ttf", size=11), display=dict(file="fonts/display.ttf", size=16)), player_colours=["#%02x%02x%02x" % tone(r, 3) for r in ("ember", "blue", "fern", "pink")]), open(OUT / "ui.json", "w"), indent=1)


if __name__ == "__main__":
    main(); P = "/tmp/claude-0/s/374069056450/scratchpad/art2/"; small = [i for i in ims if i[1].width < 100]; sheet([i for _, i in small], 10, 3, labels=[n for n, _ in small]).save(P + "ui.png")
    im = Image.new("RGBA", (400, 100), (58, 62, 78, 255)); im.alpha_composite(Image.open(OUT / "logo.png"), (4, 2)); im.alpha_composite(Image.open(OUT / "icon_64.png"), (320, 16)); im.resize((1600, 400), 0).save(P + "logo.png")
