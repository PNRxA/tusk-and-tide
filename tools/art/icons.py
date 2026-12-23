"""Hand-composed icons: relics & potions (16x16), statuses (12x12), intents, map nodes, emblems, emotes, keywords.

Recipes work in pixel coordinates (0..16, y down). Helpers on Ic:
  m(motif, ramp, x, y, scale, rot, flip)   a library motif
  p(mask, ramp, ...)  shaded shape     f(mask, "ember4")  flat shape    l(points, width, "col")  flat line    d("x,y x,y", "col")  pixels
They return None, so `a or b` in a comprehension runs both.
"""
import math, sys
import numpy as np
from scipy import ndimage as nd
from vec import Cv, tone, smooth, star_pts, sheet, RAMPS
import motifs
from content import load, ASSETS


def col(s): return tone(s[:-1], int(s[-1])) if isinstance(s, str) else s


class Ic(Cv):
    def __init__(s, w=16, h=None): super().__init__(w, h or w, 0, 0, 1)
    def m(s, n, r=None, x=None, y=None, k=None, rot=0, flip=False):
        old = (s.ox, s.oy, s.s, s.rot, s.flip); x0, y0 = s.T(s.w / 2 if x is None else x, s.h / 2 if y is None else y)
        s.at(x0, y0, (k or s.w * .0245) * old[2], rot, flip); motifs.draw(s, n, r); s.ox, s.oy, s.s, s.rot, s.flip = old; return s
    def p(s, m, r, **k): s.paint(m, r, **{"soft": .6, **k})
    def f(s, m, c, a=255): s.flat(m, col(c), a)
    def l(s, pts, w, c, a=255): s.flat(s.L(pts, w, curve=len(pts) > 2), col(c), a)
    def d(s, pts, c):
        for q in pts.split(): x, y = map(int, q.split(",")); s.a[y, x] = (*col(c), 255) if 0 <= x < s.w and 0 <= y < s.h else 0
    def o(s, m, c): return s.edge(m, col(c))
    def star(s, x, y, r, c="ember5", n=4, k=.3): return s.f(s.P(star_pts(n, r, r * k, cx=x, cy=y)), c)


REL, POT, STA, OTH = {}, {}, {}, {}


def reg(D):
    def w(*names):
        def g(f):
            for n in names: D[n] = f
            return f
        return g
    return w


r = reg(REL)
# --- starters
r("amber_heart")(lambda c: (c.m("heart", "ember"), c.f(c.E(8, 9, 3, 3), "ember4"), c.f(c.E(8, 9, 1.6), "ember5"), c.d("4,4 5,4", "bone5")))
r("old_buoy")(lambda c: (c.p(c.P([(5, 5), (11, 5), (14, 14), (2, 14)]), "red"), c.f(c.P([(4.4, 7), (11.6, 7), (12.6, 10), (3.4, 10)]), "bone5"), c.f(c.R(9.5, 7, 12.6, 10), "bone3"), c.p(c.E(8, 14, 6.5, 1.4), "steel"), c.p(c.E(8, 3, 2, 2), "gold"), c.d("8,0", "steel4")))
r("warm_stone")(lambda c: (c.p(c.B([(2, 11), (4, 7), (9, 6), (14, 9), (14, 13), (8, 15), (3, 14)]), "ember", light=-.05), [c.l([(x, 4.6), (x - 1, 3), (x + .8, 1.6), (x, .3)], 1, "ember4") for x in (4.5, 8.5, 12.5)]))
# --- common
r("thorn_collar")(lambda c: ([c.p(c.P([(8 + 5 * math.cos(a) - 1.4 * math.sin(a), 8 + 5 * math.sin(a) + 1.4 * math.cos(a)), (8 + 5 * math.cos(a) + 1.4 * math.sin(a), 8 + 5 * math.sin(a) - 1.4 * math.cos(a)), (8 + 8 * math.cos(a), 8 + 8 * math.sin(a))]), "bone") for a in (math.radians(i * 45 + 22) for i in range(8))], c.p(c.ring(8, 8, 5.6, 5.6, 2.4), "green")))
r("driftwood_shield")(lambda c: (c.p(c.E(8, 8, 6.8), "bone", rr=2), [c.l([(x, 2), (x, 14)], 1, "bone1") for x in (5.5, 10.5)], c.l([(2.5, 5.5), (13.5, 5.5)], 1.2, "fur2"), c.l([(2.5, 11), (13.5, 11)], 1.2, "fur2"), c.p(c.E(8, 8.2, 2), "steel")))
r("river_pebbles")(lambda c: (c.p(c.E(8, 5, 4, 2.6), "steel"), c.p(c.E(4.4, 10.6, 3.6, 2.6), "stone", light=.1), c.p(c.E(11.5, 11.4, 3.8, 2.6), "steel", light=-.05), c.d("9,5 10,5", "steel5")))
r("long_feather")(lambda c: (c.p(c.P(smooth([(13.5, 1), (8, 2.5), (4, 7), (3, 12)]) + smooth([(3, 12), (8, 10.5), (12, 6), (13.5, 1)])), "blue"), c.l([(12.5, 2), (7, 7), (1.5, 14.5)], 1, "blue5"), c.f(c.E(10.6, 4.2, 1.2), "gold4"), c.d("10,4", "blue1")))
r("whetted_claw")(lambda c: (c.p(c.P(smooth([(3, 2), (10, 3), (14, 8), (12.5, 15)]) + smooth([(12.5, 15), (10, 9.5), (6, 8.5), (2, 9)])), "ash", light=.1), c.l([(4, 2.3), (10, 3.4), (13.6, 8), (12.6, 14)], 1, "bone5"), c.p(c.B([(1, 2), (4.5, 1.5), (4.5, 9.5), (1, 9.5)]), "green")))
r("turtle_scute")(lambda c: (c.p(c.P([(5, 1.5), (11, 1.5), (14.5, 8), (11, 14.5), (5, 14.5), (1.5, 8)]), "moss", rr=3), c.p(c.P([(6.3, 5), (9.7, 5), (11.5, 8), (9.7, 11), (6.3, 11), (4.5, 8)]), "green", rr=1.5)))
r("morning_dew")(lambda c: (c.p(c.P(smooth([(1.5, 5), (3, 11), (8, 14.5), (14.5, 12)]) + smooth([(14.5, 12), (13, 8.5), (8, 9.5), (4.5, 7), (1.5, 5)])), "green"), c.l([(3, 7), (7, 11.8), (13, 12)], 1, "fern5"), c.p(c.B([(9, .8), (11.5, 5), (10.5, 8), (7.5, 8), (6.5, 5)]), "ice"), c.d("8,5 8,6", "bone5")))
r("wide_belt")(lambda c: (c.p(c.R(1, 5, 15, 10), "fur", rr=2), c.p(c.ring(8, 7.5, 3, 3.4, 1.4), "gold"), [c.p(c.R(x, 8, x + 3, 13.5), "teal" if x < 5 else "pink", rr=2) for x in (2, 11)], c.l([(2, 9.5), (5, 9.5)], 1, "fur1"), c.l([(11, 9.5), (14, 9.5)], 1, "fur1")))


@r("honeycomb")
def _(c):
    for x, y in ((5, 4.4), (10, 4.4), (7.5, 8.4), (12.4, 8.4), (2.7, 8.2)): c.p(c.P(star_pts(3, 2.9, 2.9, 0, x, y)), "gold", rr=1.6); c.f(c.E(x, y, 1.2), "ember3")
    c.p(c.L([(7.5, 10), (7.5, 14)], 2, 2.4), "ember", light=.3); c.l([(12.4, 11), (12.4, 13)], 1.4, "ember4")


r("warm_blanket")(lambda c: (c.p(c.B([(1.5, 13.5), (2, 4), (13.5, 3.5), (14.5, 13.5)]), "moss", rr=3), [c.l([(2, y), (8, y + .7), (14.2, y)], 1, k) for y, k in ((6.5, "moss1"), (10, "moss1"), (4.6, "dcd" and "moss5"))], c.d("3,14 5,14 7,14 9,14 11,14 13,14", "moss4")))
r("travel_kettle")(lambda c: (c.p(c.ring(8, 6, 4.6, 4.4, 1.2) & c.R(0, 0, 16, 7), "ash", light=.2), c.p(c.P([(11.5, 9), (15.3, 5.5), (15.3, 7.5), (12.5, 13)]), "clay"), c.p(c.B([(2.5, 9), (5, 7), (11, 7), (13, 9.5), (12, 14), (4, 14)]), "clay", light=.05), c.p(c.E(8, 6.6, 1.6, 1), "gold"), c.d("5,11 6,11 6,12", "clay1"), c.d("14,3 15,2 14,1", "bone4")))
r("copper_snail")(lambda c: (c.p(c.B([(1, 14.5), (2, 12), (10, 12), (12, 7.5), (14.5, 8), (14, 12.5), (12, 14.5)]), "clay"), c.p(c.E(6.6, 8, 5.3), "gold", rr=2), c.f(c.ring(6.6, 8, 3.2, 3.2, 1), "gold2"), c.d("6,7 6,8 7,8", "gold1"), c.d("12,5 12,6 14,5 14,6", "clay4")))
r("coin_shell")(lambda c: (c.p(c.P(smooth([(1, 7), (5, 2.5), (10, 3), (14.5, 8), (12, 14)]) + smooth([(12, 14), (7, 12), (1, 7)])), "pink"), [c.l([(x, y), (x + 1.4, y + 4)], 1, "pink2") for x, y in ((4, 4), (7, 3.6))], c.p(c.E(10.8, 10, 3.6), "gold", rr=1.4), c.d("10,9 10,10 11,11 11,9", "gold2")))
r("cracked_drum")(lambda c: (c.m("drum", "clay"), c.l([(8, 2), (7, 5), (9, 6), (7.5, 9)], 1, "bone0")))
r("knuckle_bone")(lambda c: (c.p(c.E(4.5, 4.8, 3) | c.E(10.8, 4.2, 3) | c.E(4.8, 11.3, 3) | c.E(11.2, 11.2, 3) | c.R(4.5, 4.5, 11, 11), "ivory"), c.d("8,7 6,9 10,9 8,11", "bone0"), c.d("6,5 10,5", "bone0")))
r("dragonfly_pin")(lambda c: (c.p(c.B([(8, 6), (2, 1), (.8, 4), (6, 7.5)]) | c.B([(8, 6), (14, 1), (15.2, 4), (10, 7.5)]), "white", light=.2), c.p(c.B([(8, 7), (2, 8), (2.5, 10.5), (7.5, 8.5)]) | c.B([(8, 7), (14, 8), (13.5, 10.5), (8.5, 8.5)]), "white"), c.p(c.L([(8, 3), (8, 14.5)], 2.8, 2, 1.6), "blue"), c.f(c.E(8, 3, 1.8), "teal4"), c.d("7,2 9,2", "red4")))
r("smoked_glass")(lambda c: (c.p(c.E(8, 8, 7), "gold", rr=2), c.o(c.E(8, 8, 4.8), "gold0"), c.f(c.E(8, 8, 4.8), "ash1"), c.f(c.P([(4, 8), (8, 3.5), (10, 4), (5, 10)]), "ash3"), c.f(c.E(10.6, 11, 1), "violet3")))
r("damp_sock")(lambda c: (c.p(c.B([(4, 2), (9.5, 2), (9.5, 8), (14, 10.5), (14, 14), (8, 14.5), (4.5, 12)]), "steel", light=-.05), c.f(c.R(4, 2, 9.6, 4), "red3"), c.d("5,12 6,13 12,13", "steel1"), [c.l([(x, 7.5), (x + 1, 6), (x, 4.5), (x + 1, 3)], 1, "fern4") for x in (12, 14.2)], c.d("7,15", "blue4")))
r("bandage_leaf")(lambda c: (c.p(c.P(smooth([(2, 14), (1.5, 6), (7, 1.5), (14.5, 1.5)]) + smooth([(14.5, 1.5), (14.5, 9), (10, 14), (2, 14)])), "green"), [c.p(c.E(x, y, 1.5), "red", out=False, light=.1) for x, y in ((8, 5), (8, 11), (5, 8), (11, 8), (8, 8))]))
r("mussel_purse")(lambda c: (c.p(c.P(smooth([(1.5, 7), (3, 2.5), (9, 1), (14.5, 7)])), "night"), c.f(c.P(smooth([(3.5, 7), (5, 4), (9, 3), (12.5, 7)])), "violet4"), [c.p(c.E(x, 7.4, 2), "gold", rr=1) for x in (5.5, 10.5, 8)], c.p(c.P(smooth([(1.5, 9), (4, 13.5), (9, 15), (14.5, 9)])), "night", light=.1), c.d("8,11 8,12", "gold4")))
r("second_helping")(lambda c: (c.p(c.L([(9, 8), (14, 1.5)], 1.6, 2), "fur"), c.p(c.E(8, 8, 7, 2.6), "fur", rr=1.2), c.f(c.E(8, 8.2, 5.4, 1.5), "ember2"), c.d("5,8 9,8", "fern4"), c.d("7,9 11,8", "ember4"), c.p(c.P(smooth([(1.4, 9), (4, 13.5), (8, 15), (12, 13.5), (14.6, 9)])) & ~c.E(8, 7.8, 7, 2.6), "clay"), c.d("5,4 4,3 5,2", "bone4")))
r("rib_rattle")(lambda c: (c.p(c.L([(8, 1), (8, 15)], 1.8), "fur"), [c.p(c.arc(8, y - 2, w, 10, 170, 1.8, ry=3.2), "ivory") for y, w in ((4, 5.4), (7.4, 5), (10.6, 3.8))], c.p(c.E(8, 1.8, 1.8), "red")))
r("nest_straw")(lambda c: ([c.l(p, 1.2, k) for p, k in (([(2, 6), (5, 3), (8, 5)], "gold4"), ([(7, 3), (11, 2), (14, 6)], "gold4"), ([(5, 6), (9, 2), (12, 5)], "gold3"))], c.p(c.B([(1, 8), (4, 6), (12, 6), (15, 8), (13, 13), (8, 14.5), (3, 13)]), "gold"), c.f(c.E(8, 7.6, 4.6, 1.6), "gold1"), [c.l(p, 1, k) for p, k in (([(2.5, 9.5), (8, 11.5), (13.5, 9.5)], "gold1"), ([(3.5, 12), (8, 13.5), (12.5, 11)], "gold5"), ([(2, 11), (7, 10.5), (11, 13)], "gold2"))]))
r("salt_medal")(lambda c: (c.p(c.P([(3, 1), (7, 1), (9.5, 7), (6.5, 7)]), "blue", rr=2), c.p(c.P([(13, 1), (9, 1), (6.5, 7), (9.5, 7)]), "blue", rr=2, light=-.15), c.p(c.P(star_pts(4, 5, 4.6, 0, 8, 10.5)), "white", rr=2), c.f(c.P(star_pts(4, 3, 1, cx=8, cy=10.5)), "blue3")))
r("herring_tin")(lambda c: (c.p(c.B([(9, 5), (11, .8), (15, 1), (14.6, 5)]), "steel", light=.2), c.p(c.E(8, 10, 7, 4.8), "steel", rr=1.6), c.f(c.E(8, 9.8, 5.5, 3.3), "steel1"), c.p(c.B([(3, 8.6), (7, 7.4), (12, 8.8), (7, 9.8)]), "white", out=False), c.p(c.B([(4, 11.4), (9, 10.2), (13, 11), (9, 12.6)]), "white", out=False), c.d("4,8 5,11", "bone0"), c.d("8,8 9,12", "blue3")))
r("cousin_whistle")(lambda c: (c.p(c.P([(5, 2), (11, 2), (11, 14.5), (5, 14.5)]), "bone", rr=3), c.f(c.R(6, 3, 10, 4.6), "bone0"), c.d("5,6 5,7 10,6 10,7", "bone1"), c.p(c.E(8, 9.3, 2.7), "fur"), c.d("6,9 9,9", "bone0"), c.d("7,11 8,11", "bone5"), c.d("6,6 9,6", "fur3"), c.l([(11.5, 4), (14.5, 7), (13, 12)], 1, "red3")))
r("sun_dial")(lambda c: (c.p(c.E(8, 11, 7, 3.6), "clay", rr=1.5), c.f(c.E(8, 10.6, 5.2, 2.2), "gold4"), c.d("3,11 8,12 12,11", "clay1"), c.p(c.P([(7, 11), (9, 11), (11, 1.5)]), "ember", light=.35), c.l([(8, 11), (5, 12)], 1, "gold2")))
r("friendship_knot")(lambda c: [c.p(c.L(p, 2.4), k, rr=1.4) for p, k in (([(2, 2), (6, 5), (11, 8), (6, 11), (2, 14.5)], "red"), ([(14, 2), (10, 5), (5, 8), (10, 11), (14, 14.5)], "blue"), ([(8, 1.2), (12, 5), (8, 8), (4, 11), (8, 14.8)], "gold"))])
r("shared_lunch")(lambda c: (c.p(c.P([(2, 7), (4, 1.5), (14, 1.5), (14, 7)]), "clay", rr=1.6, light=-.2), c.m("fish", "steel", 10.5, 6.6, .2, -60), c.p(c.P([(2.5, 8), (6.5, 3.5), (8.5, 8)]), "gold", rr=2, light=.2), c.l([(3, 7.5), (8, 7.5)], 1, "fern4"), c.p(c.R(1.5, 8.5, 14.5, 14), "clay", rr=2), c.d("8,10 8,11", "gold4")))
r("meteor_crumb")(lambda c: c.m("meteor", None, 7.6, 8, .36))
r("second_sunrise")(lambda c: ([c.p(c.P([(8 + 5 * math.cos(a) - 1.3 * math.sin(a), 10 + 5 * math.sin(a) + 1.3 * math.cos(a)), (8 + 5 * math.cos(a) + 1.3 * math.sin(a), 10 + 5 * math.sin(a) - 1.3 * math.cos(a)), (8 + 8.4 * math.cos(a), 10 + 8.4 * math.sin(a))]), "ember") for a in map(math.radians, (-160, -125, -90, -55, -20))], c.p(c.E(8, 10, 5) & c.R(0, 0, 16, 10.5), "gold", light=.3), c.p(c.E(8, 12, 7, 2.4), "steel", rr=1.4)))
r("endless_scroll")(lambda c: (c.p(c.P(smooth([(3, 4), (8, 5.5), (13, 3)]) + smooth([(13, 12), (8, 10.5), (3, 12.6)])), "bone", rr=2), c.p(c.E(3, 4.5, 2.6), "bone", light=.1), c.p(c.E(13, 11.6, 2.6), "bone", light=.1), c.d("3,4 13,11", "fur1"), c.l([(5.5, 7), (10.5, 7)], 1, "fur2"), c.l([(5.5, 9), (9.5, 9)], 1, "fur2")))
r("deep_pearl")(lambda c: c.m("pearl"))
r("old_king_crown")(lambda c: (c.p(c.P([(2, 13), (1, 4), (5, 7.5), (8, 2), (11, 7.5), (15, 4), (14, 13)]), "gold", rr=3), c.f(c.R(2, 11.4, 14, 12.4), "gold1"), c.p(c.E(8, 9, 2, 2.2), "red", light=.15), c.d("1,3 8,1 14,3", "bone5")))
r("ghost_lantern")(lambda c: (c.p(c.ring(8, 3, 3, 2.6, 1), "ash", light=.3), c.p(c.R(3.5, 4, 12.5, 14.6), "ash", rr=2, light=.1), c.f(c.R(5, 6, 11, 12.6), "blue1"), c.f(c.B([(8, 5.6), (10.4, 9.5), (9, 12.4), (7, 12.4), (5.6, 9.5)]), "blue4"), c.f(c.E(8, 10.6, 1.4), "bone5")))
r("titan_knuckle")(lambda c: (c.p(c.E(4.2, 4.4, 3.4) | c.E(11.4, 4, 3.6) | c.E(4.4, 11.6, 3.4) | c.E(11.6, 11.6, 3.4) | c.R(4, 4, 12, 12), "stone", light=.12), [c.p(c.R(1.4, y, 14.6, y + 1.6), "ash", rr=1) for y in (5, 9.6)], c.d("3,5 12,5 3,10 12,10", "steel4")))
r("star_chart")(lambda c: (c.p(c.P([(1.5, 3), (14.5, 2), (14.5, 13), (1.5, 14)]), "blue", rr=1.5, light=-.35), c.l([(4, 10.5), (7, 6)], 1, "gold3"), c.l([(7, 6), (10, 8)], 1, "gold3"), c.l([(10, 8), (12, 4.5)], 1, "gold3"), c.d("3,10 6,5 7,6 10,8 9,7 12,4 11,11 4,5", "gold5"), c.f(c.R(1, 2, 2.6, 14.4), "bone4")))
r("petrified_egg")(lambda c: (c.p(c.B([(8, 1), (12, 5.5), (13, 10), (8, 15), (3, 10), (4, 5.5)]), "stone", light=.1), c.l([(8, 3), (6.6, 6), (9, 8), (7.4, 11)], 1, "ember5"), c.d("7,6 9,8 8,5", "ember4"), c.d("5,11 11,6", "stone1")))
r("thunder_drum")(lambda c: (c.p(c.E(8, 8, 7), "violet", rr=2.4), c.p(c.E(8, 8, 5), "bone", rr=1.5), c.f(c.P([(9.6, 3.6), (5.4, 8.6), (7.6, 8.6), (6.4, 12.6), (10.8, 7.2), (8.4, 7.2)]), "ember3"), c.d("2,3 13,3 2,12 13,12", "gold4")))


def crystals(c, R, spec):
    for x, a, L, w in spec:
        with c.sub(x, 14.5, rot=a): motifs.crystal(c, L, w, R)


r("mountain_salt")(lambda c: (crystals(c, "pink", ((4, -28, 8, 2), (12, 28, 8, 2), (6.4, -6, 12, 2.4), (10, 10, 10, 2.2))), c.p(c.E(8, 14.4, 6.4, 1), "stone")))
r("collector_case")(lambda c: (c.p(c.R(1.5, 2, 14.5, 14), "fur", rr=1.6), c.f(c.R(3.4, 4, 12.6, 12.4), "bone4"), c.f(c.R(3.4, 4, 12.6, 5), "bone2"), c.f(c.R(7.6, 4, 8.5, 12.4), "fur2"), c.f(c.R(3.4, 7.6, 12.6, 8.6), "fur2"), c.d("5,5 4,6 5,6 6,6", "blue3"), c.d("10,5 10,6 11,6", "red3"), c.d("5,10 5,11 4,10", "fern3"), c.d("10,10 11,10 10,11 11,11", "gold3")))
r("everburning_coal")(lambda c: (c.p(c.P([(2, 11), (4, 5), (8, 2.5), (13, 5), (14.5, 10), (11, 14.5), (5, 14.5)]), "ash", rr=4), c.l([(8, 3), (7, 7), (3.4, 9)], 1.2, "ember3"), c.l([(7, 7), (10, 10), (8.6, 14)], 1.2, "ember3"), c.l([(10, 10), (14, 9)], 1.2, "ember3"), c.d("7,7 9,9 10,10", "ember5"), c.d("4,1 11,1 8,0", "ember4")))
r("last_tooth")(lambda c: (c.p(c.P(smooth([(2.5, 2.5), (3, 8), (7, 12.5), (13.5, 15)]) + smooth([(13.5, 15), (13, 9), (12.5, 5), (12, 1.5)])), "ivory"), c.d("3,6 3,8 5,10 7,12 9,13", "bone1"), c.p(c.B([(2, 1.4), (12.6, .8), (13, 4.6), (7.5, 5.6), (2, 5)]), "clay")))
r("warm_clutch")(lambda c: (c.p(c.B([(5, 4.4), (8, 9), (7, 14), (3, 14), (2, 9)]), "bone", light=.1), c.p(c.B([(11, 4.4), (14, 9), (13, 14), (9, 14), (8, 9)]), "bone", light=.1), c.f(c.E(5, 11, 1.8), "ember4"), c.f(c.E(11, 11, 1.8), "ember4"), c.p(c.P(smooth([(1.5, 6), (6, 1), (14.5, 2)]) + smooth([(14.5, 2), (11, 6), (1.5, 6)])), "red"), c.l([(2.5, 5.4), (8, 3.6), (13.5, 2.4)], 1, "bone5")))
r("moon_anchor")(lambda c: (c.p(c.L([(8, 5), (8, 14)], 2) | c.arc(8, 9, 5.6, 10, 170, 2.2) | c.L([(5, 7.4), (11, 7.4)], 1.8), "white"), c.p(c.E(8, 3.4, 3.2) & ~c.E(8, 1.8, 2.6), "gold", light=.2)))
r("glacier_heart")(lambda c: (c.o(h := c.P([(8, 4.5), (11, 1.5), (14.5, 4), (14, 8.5), (8, 15), (2, 8.5), (1.5, 4), (5, 1.5)]), "blue0"), c.f(h, "blue3"), c.f(c.P([(8, 4.5), (5, 1.5), (1.5, 4), (5, 6.5)]), "bone5"), c.f(c.P([(1.5, 4), (5, 6.5), (8, 15), (2, 8.5)]), "blue4"), c.f(c.P([(8, 4.5), (11, 1.5), (14.5, 4), (11, 6.5)]), "blue5"), c.f(c.P([(14.5, 4), (11, 6.5), (8, 15), (14, 8.5)]), "blue2")))
r("thousandth_cousin")(lambda c: (c.p(c.R(3, 13.4, 13, 15), "ash", rr=1), c.m("hyrax", "gold", 7.6, 7.4, .34), c.l([(4, 8), (8, 11.6)], 1.6, "red3")))
r("noon_crystal")(lambda c: (c.sub(8, 14.5).__enter__(), motifs.crystal(c, 13.4, 3.4, "glow"), c.at(0, 0), c.d("2,4 3,5 13,4 12,5 1,9 14,9", "ember4")))
r("triple_banner")(lambda c: (c.p(c.L([(1.5, 2), (14.5, 2)], 1.6), "fur"), [c.p(c.P([(x, 3), (x + 4, 3), (x + 4, 14.5), (x + 2, 12), (x, 14.5)]), k, rr=1.4) for x, k in ((1.6, "red"), (6, "blue"), (10.4, "gold"))], c.d("3,6 2,7 4,7 3,8 7,7 8,6 8,7 9,6 7,8 12,7 11,6 13,6 12,8", "bone5")))
r("lifeline")(lambda c: ([c.p(c.E(8, 8.5 + i * 0, 7 - i * 2.2, 5.6 - i * 1.8) & ~c.E(8, 8.5, 5.2 - i * 2.2, 4 - i * 1.8), "ember") for i in (0, 1)], c.p(c.L([(8, 3), (8, 13.8)], 2), "fur"), c.d("4,4 6,4 11,4 3,12 6,13 11,12", "ember1"), c.p(c.ring(12.8, 3, 2.4, 2.4, 1.2), "ember")))
# --- boss / shop / event
r("hungry_idol")(lambda c: (c.p(c.B([(3, 14.6), (1.5, 8), (4, 2), (12, 2), (14.5, 8), (13, 14.6)]), "gold"), c.f(c.E(8, 9.6, 4, 3.4), "gold0"), c.f(c.E(8, 11.4, 2.4, 1.4), "red3"), c.d("5,7 7,7 9,7 11,7 6,12 10,12", "bone5"), c.d("4,4 5,4 10,4 11,4", "gold0"), c.d("5,5 10,5", "red4")))
r("sleepless_eye")(lambda c: (c.p(c.P([(1.5, 8), (4, 2.5), (12, 2), (14.6, 8), (12, 14), (4, 13.6)]), "stone", rr=2.4), c.o(c.E(8, 8, 4.6), "stone0"), c.f(c.E(8, 8, 4.6), "bone5"), c.f(c.E(8, 8, 3.1), "red3"), c.f(c.E(8, 8, 1.4), "red0"), c.d("6,6", "bone5"), c.d("4,8 12,9 11,5", "red4")))
r("cold_forge")(lambda c: (c.p(c.P([(1, 4), (14.5, 4), (14.5, 7), (10.4, 8.6), (10.4, 11), (13, 14.4), (3, 14.4), (5.6, 11), (5.6, 8.6), (3.5, 7.6)]), "ash", rr=2, light=.05), c.l([(1.5, 4), (14.4, 4)], 1.6, "blue5"), c.d("3,5 6,5 7,5 10,5 13,5 6,6 13,6", "blue4"), c.d("4,14 5,13 11,14", "blue4"), c.star(8, 1.6, 1.8, "blue5")))
r("milk_tooth")(lambda c: (c.p(c.L([(1, 1), (5, 4.6), (8, 5.6), (11, 4.6), (15, 1)], 1.6), "ash", light=.3), c.d("3,2 6,4 10,4 12,2", "ash5"), c.p(c.P(smooth([(5, 6), (5.4, 10), (9.4, 15)]) + smooth([(9.4, 15), (11.4, 10), (11.4, 6)])), "ivory"), c.l([(8, 6), (7.4, 8), (9, 10)], 1, "bone1")))
r("leaden_shell")(lambda c: (c.p(c.E(8, 7.6, 6.6), "ash", light=.15), c.f(c.arc(8, 7.6, 3.8, 90, 400, 1.2), "ash1"), c.d("8,7 7,8", "ash1"), c.p(c.B([(2, 14.6), (3, 12), (12, 12), (14.6, 14.6)]), "ash", light=.25), c.d("4,4 11,4 12,10 3,10", "steel5")))
r("glass_heart")(lambda c: (c.f(h := c.B([(8, 4.5), (11, 1.6), (14.4, 3.6), (14, 8), (8, 14.6), (2, 8), (1.6, 3.6), (5, 1.6)]), "red3", 130), c.o(h, "red1"), c.f(h & ~c.B([(8, 6), (11, 3.2), (13, 4.4), (12.4, 7.6), (8, 12.8), (3.6, 7.6), (3, 4.4), (5, 3.2)]), "red4"), c.f(c.P([(12, 0), (15.5, 0), (15.5, 5), (12.4, 4)]), (0, 0, 0), 0) if 0 else 0, c.d("4,4 4,5 5,4", "bone5"), c.d("11,2 12,3 11,4 12,5 13,4", "red1"), c.d("10,9 9,10", "red5")))
r("dry_cork")(lambda c: (c.p(c.P([(4, 3), (12, 3), (13, 14), (3, 14)]), "fur", light=.1), c.p(c.E(8, 3, 4.2, 1.6), "fur", rr=1, light=.3), c.l([(6, 7), (10, 11)], 1.2, "fur0"), c.l([(10, 7), (6, 11)], 1.2, "fur0"), c.d("4,9 5,10 5,12 11,5 12,12 5,5", "fur1")))
r("avalanche_horn")(lambda c: (c.p(c.L([(13.5, 13), (14, 6), (8, 2.4), (3.4, 6), (4.6, 11), (8.6, 10.6), (8.4, 7.6)], 4.4, 4.4, 4, 3.4, 2.6, 1.4), "clay"), c.d("12,9 13,9 11,4 12,5 7,3 7,4 4,5 5,5", "clay1"), c.l([(4, 3.6), (8, 1.4), (13, 3.6)], 1.8, "bone5"), c.d("2,1 14,1 10,14 3,14", "blue5")))
r("moulting_cloak")(lambda c: (c.p(c.P(smooth([(8, 1), (3.6, 4), (4, 7), (1.6, 14.6)]) + smooth([(14.4, 14.6), (12, 7), (12.4, 4), (8, 1)])), "moss", light=.12), c.f(c.E(8, 5.4, 2.4, 2.8), "moss0"), c.l([(8, 8), (8, 14.6)], 1, "moss0"), c.d("4,9 6,10 4,12 6,13 10,10 12,11 10,13 12,13", "moss1"), c.d("8,8", "gold4")))
r("strange_seed")(lambda c: (c.l([(8, 8), (6, 5), (10, 3.6), (8, .8)], 2, "fern0") if 0 else 0, c.p(c.L([(8, 9), (5.6, 6), (10, 4), (8.6, 1.4)], 1.8, 1.2), "green"), c.p(c.B([(10, 4), (14, 2), (13.6, 5)]), "green", light=.2), c.p(c.B([(8, 6.6), (12.4, 9), (12, 13.6), (8, 15), (4, 13.6), (3.6, 9)]), "violet"), c.l([(8, 7.6), (7, 11), (8, 14)], 1, "violet1")))
r("heavy_purse")(lambda c: (c.p(c.B([(6, 6), (10, 6), (14.6, 11), (12.6, 14.8), (3.4, 14.8), (1.4, 11)]), "ash", light=.05), c.p(c.P([(4.6, 1.6), (8, 3), (11.4, 1.6), (10, 6), (6, 6)]), "ash", light=.2), [c.p(c.L([(12, 4.6 + i * 1.8), (4.6, 5 + i * 1.8)], 1.3), "ivory") for i in range(2)], c.p(c.E(12.6, 5.4, 1.8), "ivory"), c.d("5,12", "gold4")))
r("long_shadow")(lambda c: (c.f(c.P([(6, 13), (10, 14.6), (15.6, 8), (15, 2), (11, 2.6), (12, 8)]), "night1"), c.o(c.P([(6, 13), (10, 14.6), (15.6, 8), (15, 2), (11, 2.6), (12, 8)]), "night2"), c.p(c.B([(3.4, 14.6), (3.4, 9), (6, 7), (8.6, 9), (8.6, 14.6)]), "stone", light=.2), c.p(c.E(6, 5.6, 2.4), "stone", light=.2), c.d("5,5 7,5", "stone0")))
r("star_splinter")(lambda c: (c.p(c.P([(6, 11), (8, 1), (10, 6), (14, 3.6), (11, 11)]), "glow", light=.25), c.p(c.P([(1.4, 14.6), (3, 10.4), (7, 9.6), (12, 10.4), (14.6, 14.6)]), "ash", rr=3), c.d("7,11 9,12 6,12", "ember4"), c.d("3,4 12,1", "ember5")))
r("loyalty_card")(lambda c: (c.p(c.P([(1.4, 4.6), (13.6, 2.4), (14.6, 11), (2.4, 13.4)]), "bone", rr=1.2), c.l([(3.4, 6.4), (8, 5.6)], 1, "red3"), [(c.f(c.E(x, y, 1.1), "fur2"), c.d(f"{int(x) - 1},{int(y) - 2} {int(x)},{int(y) - 2}", "fur2")) for x, y in ((5, 10.4), (8.6, 9.6), (12, 9))]))
r("toolbox")(lambda c: (c.p(c.L([(4, 8), (3, 1.6)], 1.8), "steel"), c.p(c.L([(11, 8), (12.6, 2)], 1.6), "fur"), c.p(c.R(10.6, 1, 14.6, 3), "ash", light=.3), c.p(c.P([(7, 8), (6.6, 3), (8, 1), (9.4, 3), (9, 8)]), "gold"), c.p(c.R(1.4, 8, 14.6, 14.4), "clay", rr=1.6), c.l([(2, 11), (14, 11)], 1, "clay1"), c.d("8,9 8,10", "gold4")))
r("weighted_dice")(lambda c: (c.p(c.P([(1.4, 7.4), (7, 5.6), (9, 11), (3.4, 13.4)]), "ivory", rr=1.6), c.d("3,8 6,8 5,10 4,11 7,11", "bone0"), c.p(c.P([(8.6, 2), (14.6, 2.6), (14, 8.8), (8, 8)]), "ivory", rr=1.6, light=.1), c.f(c.P([(9.6, 3.6), (13, 3.8), (11, 7.6)]), "red2")))
r("spare_satchel")(lambda c: (c.p(c.R(4, 1, 6.6, 6), "teal", rr=1.3), c.p(c.R(9.4, 1.6, 12, 6), "pink", rr=1.3), c.d("5,1 10,1", "fur3"), c.p(c.B([(1.6, 6), (14.4, 6), (14.4, 14), (1.6, 14)]), "moss", rr=3), c.p(c.P([(1.6, 5.4), (14.4, 5.4), (12.6, 10), (3.4, 10)]), "green", rr=2), c.p(c.E(8, 10, 1.3), "gold")))
r("snow_globe")(lambda c: (c.f(g := c.E(8, 7, 6), "blue2"), c.f(c.P([(3, 10.6), (7, 4), (9, 7), (10.6, 5.6), (13, 10.6)]) & g, "blue4"), c.f(c.P([(5, 7), (7, 4), (8.6, 6.4), (7, 7)]) & g, "bone5"), c.f(c.R(0, 10, 16, 14) & g, "bone5"), c.o(g, "blue0"), c.d("4,5 10,3 11,7 6,9 9,8", "bone5"), c.d("4,3 5,2", "blue5"), c.p(c.P([(3, 12.4), (13, 12.4), (14, 14.8), (2, 14.8)]), "fur", rr=1.4)))
r("brass_spyglass")(lambda c: (c.p(c.L([(3, 13.4), (6, 10.4)], 3), "gold"), c.p(c.L([(6, 10.4), (9.6, 6.8)], 4.2), "gold", light=.05), c.p(c.L([(9.6, 6.8), (12.4, 4)], 5.8), "gold"), c.l([(4.6, 9), (7.4, 11.8)], 1, "gold1"), c.l([(7.6, 4.8), (11.2, 8.4)], 1, "gold1"), c.p(c.E(13, 3.4, 1.8, 2.8, -45 + 90), "blue", light=.35)))
r("gilded_ledger")(lambda c: (c.p(c.P([(3, 1.6), (13.6, 1.6), (13.6, 14.4), (3, 14.4)]), "green", rr=1.6), c.f(c.R(2.6, 13, 13, 14.4), "bone4"), c.l([(4.6, 2), (4.6, 13)], 1, "fern1"), c.d("12,2 13,2 13,3 12,12 13,12 13,11 6,2 5,2", "gold4"), c.p(c.E(9, 7, 2.4), "gold", light=.1), c.d("9,7", "gold1")))
r("rubber_plant")(lambda c: (c.l([(8, 10), (8, 6)], 1.4, "fern2"), c.p(c.B([(8, 7.6), (3, 6), (1.6, 1.8), (7, 2.6)]), "green"), c.l([(4, 4), (8, 7.4)], 1, "fern5"), c.p(c.P([(4, 9.6), (12, 9.6), (11, 15), (5, 15)]), "clay"), c.p(c.R(3.4, 9, 12.6, 11), "clay", rr=1, light=.15), c.l([(9, 7), (10.6, 6)], 1, "fern3")))
r("tortoise_scale")(lambda c: (c.p(c.P([(8, 1), (14, 4.6), (14, 11), (8, 15), (2, 11), (2, 4.6)]), "gold", rr=3, light=-.15), c.f(c.L([(8.4, 8), (9.6, 7), (8, 5.8), (6, 7.6), (7, 10.6), (10.6, 10.4), (12, 7)], 1.2), "gold0"), c.d("5,4 11,4 4,9", "gold5")))
r("mushroom_crown")(lambda c: ([(c.p(c.R(x - 1, 6, x + 1, 11), "bone"), c.p(c.B([(x - q, 6.4), (x - q * .6, 6.4 - q * 1.2), (x + q * .6, 6.4 - q * 1.2), (x + q, 6.4)]), k), c.d(f"{int(x) - 1},{int(5.6 - q * .4)}", "bone5")) for x, q, k in ((3, 2.2, "red"), (13, 2.2, "red"), (8, 3.2, "red"))], c.p(c.B([(1.6, 10), (8, 11), (14.4, 10), (13.6, 14.4), (2.4, 14.4)]), "fur", rr=2), c.d("5,12 8,13 11,12", "bone5")))
r("borrowed_star")(lambda c: (c.l([(2, 1), (5, 5), (8, 5.4)], 1.2, "fur3"), c.l([(14, 1), (11, 5), (8, 5.4)], 1.2, "fur3"), c.m("star", None, 8, 9.4, .29)))
r("cold_egg_shard")(lambda c: (c.p(c.P(smooth([(2, 4), (2.6, 10), (8, 14.6), (13.4, 11)]) + [(14, 6), (11, 8), (9.6, 4.6), (7, 7), (5, 2.4)]), "ice"), c.d("5,8 9,11 11,10", "blue2"), c.star(12.4, 2.6, 2.4, "blue5"), c.d("1,13 14,14", "blue5")))
r("wolf_tooth_charm")(lambda c: (c.p(c.P(smooth([(4, 3), (4.6, 9), (11.6, 15)]) + smooth([(11.6, 15), (12, 8), (11, 2.6)])), "steel", light=.15), [c.l([(3.6 + i * .5, 4 + i * 2), (11.8, 3 + i * 2.2)], 1.2, "blue3") for i in range(3)], c.l([(11, 3), (13, .6)], 1, "blue4"), c.l([(4, 4), (2, 1)], 1, "blue4")))
r("smiling_mask")(lambda c: (c.p(c.B([(2, 3), (8, 1), (14, 3), (13.4, 10), (8, 15), (2.6, 10)]), "white"), c.f(c.arc(5.4, 7, 1.5, 180, 360, 1.2), "bone0"), c.f(c.arc(10.6, 7, 1.5, 180, 360, 1.2), "bone0"), c.f(c.P(smooth([(3.8, 9), (8, 10.6), (12.2, 9)]) + smooth([(12.2, 9), (8, 13.8), (3.8, 9)])), "red2"), c.d("6,10 8,11 10,10 7,11 9,11", "bone5"), c.d("3,8 12,8", "red4")))
r("brothers_scale")(lambda c: (c.p(c.B([(2.6, 2), (13.4, 2), (14, 8), (8, 15), (2, 8)]), "clay", rr=2, light=.06), c.f(c.B([(4, 3.4), (12, 3.4), (12.4, 7.6), (8, 12.8), (3.6, 7.6)]), "ash1"), c.l([(8, 5), (8, 10.6)], 1, "ash3"), c.d("5,5 5,6 6,8", "ash3")))
r("three_way_pact")(lambda c: (c.p(c.L([(2.6, 5.4), (13.4, 5.4)], 5.4), "bone"), c.f(c.E(13, 5.4, 1.4, 2.2), "bone1"), c.d("13,5", "bone3"), [(c.l([(x, 7), (x, 11)], 1.2, "bone4"), c.p(c.E(x, 11.4, 2), k)) for x, k in ((3.4, "red"), (8, "blue"), (12.6, "gold"))]))
r("pressed_fern")(lambda c: (c.p(c.R(2, 1, 14, 15), "fur", rr=1.4), c.f(c.R(3.6, 2.6, 12.4, 13.4), "bone5"), c.l([(6, 13), (7, 8), (10, 3.6)], 1, "fern2"), [c.l([(x, y), (x - 2, y - 1)], 1, "fern3") or c.l([(x, y), (x + 2, y)], 1, "fern3") for x, y in ((6.6, 11), (7.2, 8.6), (8.4, 6.4))]))
r("obsidian_mirror")(lambda c: (c.p(c.L([(8, 11), (8, 15)], 2.4), "ash", light=.3), c.p(c.E(8, 6.4, 5.8), "ash", rr=1.8, light=.2), c.f(c.E(8, 6.4, 4.2), "stone0"), c.f(c.P([(4.6, 8), (8, 2.4), (9.6, 2.8), (5.8, 9.4)]), "violet2"), c.d("10,8 9,9", "violet3"), c.d("8,0", "violet4")))
r("storm_bottle")(lambda c: (c.p(c.R(6.4, 1, 9.6, 3.4), "fur", rr=1), c.o(g := c.E(8, 9.2, 5.8) | c.R(6.4, 3, 9.6, 6), "steel0"), c.f(g, "blue1"), c.f(c.E(6.4, 8, 2) | c.E(9, 7.4, 2.4) | c.E(11, 8.4, 1.6), "steel4"), c.f(c.P([(9, 9), (6.6, 12), (8, 12), (7, 14.4), (10, 11), (8.6, 11)]), "ember4"), c.d("4,7 4,8 7,4", "bone5")))
r("lantern_fish")(lambda c: (c.p(c.P([(11, 9), (15, 6), (15, 13)]), "blue"), c.p(c.B([(2, 10), (5, 6), (10, 6.4), (13, 9.6), (10, 13.6), (4, 14)]), "blue", light=-.1), c.d("3,11 5,11 7,11", "bone5"), c.l([(2.6, 12), (8, 12)], 1, "blue0"), c.d("5,8", "ember5"), c.l([(7, 6), (5, 2.6), (2.6, 2.4)], 1, "blue3"), c.p(c.E(2.6, 3.4, 1.6), "glow", light=.3)))
r("ember_pouch")(lambda c: (c.p(c.B([(5.6, 5), (10.4, 5), (14, 10), (12.4, 14.6), (3.6, 14.6), (2, 10)]), "fur"), c.p(c.P([(4.4, 1.4), (8, 2.6), (11.6, 1.4), (10, 5.4), (6, 5.4)]), "fur", light=.15), c.l([(5.4, 5.4), (10.6, 5.4)], 1.2, "ember4"), c.l([(8, 6), (6.6, 10), (8, 14)], 1.2, "ember3"), c.l([(3.4, 12), (6.6, 10)], 1, "ember3"), c.d("7,9 7,10 8,6", "ember5"), c.d("13,3 2,4", "ember4")))
r("frozen_tear")(lambda c: (c.p(c.B([(8, .8), (10, 5), (12.8, 9.6), (11, 14), (8, 15), (5, 14), (3.2, 9.6), (6, 5)]), "ice", rr=4), c.f(c.P([(8, 4), (10, 10), (8, 13), (6, 9)]), "blue4"), c.d("5,9 5,10 6,8", "bone5"), c.star(13, 3, 1.8, "blue5")))
r("toad_stool")(lambda c: (c.p(c.B([(5.6, 14.8), (6, 8), (10, 8), (10.4, 14.8)]), "bone"), c.p(c.B([(1, 9.6), (3, 5.4), (8, 4.6), (13, 5.4), (15, 9.6), (8, 10.6)]), "violet"), c.d("4,8 11,7 7,8", "violet5"), c.p(c.B([(4, 5), (4.6, 2), (11.4, 2), (12, 5), (8, 5.8)]), "red"), c.d("4,3 11,3", "gold4")))
r("scavenger_bag")(lambda c: (c.m("bone", None, 11.6, 4, .2, 20), c.p(c.B([(5, 5), (10, 4.6), (14, 10), (13, 14.8), (2.6, 14.8), (1.6, 9.6)]), "clay", light=-.05), c.l([(4.4, 6), (10.4, 5.6)], 1.2, "bone4"), c.f(c.R(4, 9.6, 7.6, 12.6), "moss3"), c.d("3,9 8,10 3,12 8,13 5,13", "bone4")))
r("hollow_log")(lambda c: (c.p(c.P([(4.6, 3.6), (13, 2), (15, 5), (14.6, 11), (5, 14.4)]), "fur"), c.p(c.E(5, 9, 3.8, 5.6), "fur", rr=1.2, light=.25), c.f(c.E(5, 9, 2.4, 3.9), "stone0"), c.l([(9, 5), (13.6, 4)], 1, "fur1"), c.l([(9, 9), (13.6, 7.6)], 1, "fur1"), c.p(c.B([(9, 3), (13, 1.4), (14, 3), (10, 4)]), "green", rr=1)))
r("wind_chime")(lambda c: (c.p(c.L([(2, 3), (14, 3)], 2), "fur"), c.d("8,0 8,1", "bone4"), [c.l([(x, 4), (x, y)], 1, "steel3") for x, y in ((3.5, 9), (8.5, 11), (12.5, 8))], c.p(c.E(3.6, 10, 1.8), "pink"), c.p(c.L([(8.4, 9), (8.4, 13.6)], 2.2), "ivory"), c.p(c.E(12.4, 9.4, 1.8), "teal")))
r("patient_moss")(lambda c: (c.p(c.E(8, 10, 7, 5) | c.E(5, 7.6, 3.4) | c.E(10.6, 7, 3.6), "green"), c.d("4,10 7,8 9,11 12,9 6,12 11,12", "fern5"), c.d("5,9 10,9 8,13", "fern1"), [(c.d(f"{x - 1},{y} {x + 1},{y} {x},{y - 1} {x},{y + 1}", k), c.d(f"{x},{y}", "ember4")) for x, y, k in ((5, 3, "bone5"), (11, 4, "pink4"))]))
r("iron_acorn")(lambda c: (c.p(c.B([(3.4, 7), (12.6, 7), (11.6, 11.6), (8, 15), (4.4, 11.6)]), "ash", light=.25), c.p(c.B([(1.8, 7), (3, 3.4), (8, 2), (13, 3.4), (14.2, 7), (8, 8)]), "ash", light=.02), c.d("4,5 7,4 10,5 6,6 9,6 12,6", "steel3"), c.l([(8, 2), (9, .4)], 1.4, "ash3")))
r("map_scrap")(lambda c: (c.p(c.P([(2, 2), (13.6, 1.4), (12.4, 5), (14.6, 9), (10.6, 11), (9.4, 14.6), (6, 12.6), (2, 14)]), "bone", rr=1.6), c.d("4,11 5,9 6,8 8,8 9,7", "fur2"), c.d("10,4 11,5 12,6 12,4 10,6", "red3"), c.d("4,4 5,4 4,5", "fern3")))
r("old_almanac")(lambda c: (c.p(c.R(2.4, 1.6, 13.4, 14.6), "blue", rr=1.6, light=-.15), c.f(c.R(12, 2.6, 13.6, 14), "bone4"), c.d("12,4 12,6 12,8 12,10 12,12", "bone2"), c.l([(4, 2), (4, 14)], 1, "blue0"), c.m("sun", None, 8, 8, .19)))
r("trail_mix")(lambda c: (c.p(c.B([(2, 7), (14, 7), (14, 13.6), (8, 15), (2, 13.6)]), "bone"), c.f(c.E(8, 7, 5.6, 2), "fur1"), [c.p(c.E(x, y, 1.7), k, light=.1) for x, y, k in ((5, 5.4, "fur"), (8, 4, "red"), (11, 5.4, "gold"), (6.6, 6.6, "red"), (9.6, 6.6, "fur"))], c.l([(4, 10), (12, 10)], 1, "red3")))
r("rain_gauge")(lambda c: (c.p(c.R(2, 14, 14, 15.4), "fur", rr=1), c.o(g := c.R(5, 1.6, 11, 14), "steel0"), c.f(g, "steel4"), c.f(c.R(5, 7, 11, 14), "blue3"), c.f(c.R(5, 7, 11, 8), "blue5"), c.f(c.R(9.6, 7.6, 11, 14), "blue2"), c.d("8,4 9,4 8,6 9,6 8,9 9,9 8,11 9,11", "steel0"), c.d("6,3 6,4 6,5", "bone5"), c.l([(4, 1.6), (12, 1.6)], 1, "steel5"), c.d("13,3 13,4 2,6 2,7", "blue4")))
r("red_crest")(lambda c: (c.p(c.P([(2, 13), (1.4, 7), (4.4, 8), (4.6, 2.6), (8, 6), (10, .8), (11.6, 6), (15, 4), (13, 13)]), "red"), c.l([(4, 11), (4.4, 8)], 1, "red4"), c.l([(8, 11), (9.4, 4)], 1, "red5"), c.p(c.B([(1.6, 12), (8, 11), (14.4, 12), (12.6, 15), (3.4, 15)]), "green")))
r("brood_basket")(lambda c: (c.p(c.ring(8, 8, 6.4, 6.6, 1.3) & c.R(0, 0, 16, 9), "fur"), [(c.p(c.E(x, 7.4, 2.3, 3), "bone"), c.d(f"{int(x)},7 {int(x) - 1},6", "fern3")) for x in (4.8, 11.2, 8)], c.p(c.P([(1.6, 9), (14.4, 9), (12.6, 14.8), (3.4, 14.8)]), "gold", rr=2), c.d("3,10 5,10 7,10 9,10 11,10 13,10 4,12 6,12 8,12 10,12 12,12", "gold1")))
r("tide_table")(lambda c: (c.p(c.R(2.6, 1.6, 13.6, 14.6), "blue", rr=1.5), c.l([(4.4, 2), (4.4, 14)], 1, "blue0"), c.f(c.E(9.4, 5, 2.4) & ~c.E(10.6, 4.2, 2), "ember5"), c.l([(5.6, 11), (7, 9.4), (9, 10.6), (10.6, 9.4), (12.6, 10.6)], 1.2, "bone5"), c.l([(5.6, 13), (7, 11.6), (9, 12.8), (10.6, 11.6), (12.6, 12.8)], 1, "blue4")))
r("rime_gauntlet")(lambda c: (c.p(c.P(smooth([(5, 9), (3, 4), (7, 1), (12, 2), (14.4, 6), (11.6, 9)])), "steel", light=.1), c.l([(7, 3), (7, 8)], 1, "steel1"), c.l([(10, 3), (10, 8)], 1, "steel1"), c.p(c.P([(4, 8.4), (12.4, 8.4), (13.6, 14.8), (3, 14.8)]), "steel", rr=2), c.l([(4, 9.4), (12.4, 9.4)], 1.4, "blue5"), c.d("5,11 8,11 11,11 5,12 8,2 12,3 5,2", "blue5"), c.d("4,13 8,13 12,13", "gold4")))
r("salted_net")(lambda c: c.m("net") and (c.m("herring", None, 8, 9, .24, 25)))
r("elder_tooth")(lambda c: (c.p(c.P(smooth([(3, 1), (2, 7), (6, 12), (13, 13)]) + smooth([(13, 13), (10, 9), (8.6, 5), (9, 1)])), "gold", light=.2), c.p(c.E(13, 13.6, 1.5), "green", light=.2), c.l([(8, 11), (12, 12.8)], 1.2, "fern4"), c.d("10,15 7,13", "fern4"), c.l([(3, 3), (9, 3)], 1, "gold2")))
r("family_portrait")(lambda c: (c.p(c.R(1, 2, 15, 14), "gold", rr=1.4), c.f(c.R(3, 4, 13, 12), "teal1"), [(c.f(c.E(x, y, 1.8), k), c.d(f"{int(x - 1)},{int(y)} {int(x + 1)},{int(y)}", "bone0"), c.d(f"{int(x)},{int(y + 1)}", "bone5")) for x, y, k in ((5, 6, "fur3"), (11, 6, "fur4"), (8, 6.4, "clay3"), (6.4, 10, "fur4"), (10, 10, "fur3"))]))
r("signal_whistle")(lambda c: (c.m("whistle", "gold", 8.6, 9.6, .36), c.l([(1, 8), (3, 3), (9, 1.6), (14, 3)], 1.4, "red3"), c.d("2,5 5,2 8,1 11,2", "bone5")))
r("big_umbrella")(lambda c: (c.p(c.L([(8, 5), (8, 13.4), (10.4, 14)], 1.6), "ivory"), c.p(c.P(smooth([(.8, 8), (3, 3), (8, 1), (13, 3), (15.2, 8)]) + smooth([(15.2, 8), (11.6, 7), (8, 8.4), (4.4, 7), (.8, 8)])), "green"), c.l([(8, 1.6), (8, 7.6)], 1, "fern5"), c.l([(8, 2), (4, 6.6)], 1, "fern2"), c.l([(8, 2), (12, 6.6)], 1, "fern2")))
r("relay_baton")(lambda c: (c.p(c.L([(3.4, 12.6), (12.6, 3.4)], 4), "red"), [c.l([(a - 1.4, b - 1.4), (a + 1.4, b + 1.4)], 2, "bone5") for a, b in ((5.4, 10.6), (10.6, 5.4))], c.d("8,7 9,8 7,8 8,9", "red1"), c.f(c.E(13, 3, 1), "fur4")))

# ------------------------------------------------------------------ potions
LIQ = dict(orange="ember", blue="blue", yellow="gold", white="white", green="green", grey="stone", pink="pink", red="red", teal="teal", cyan="ice", violet="violet", gold="gold", moss="moss", clear="ice", silver="steel", magenta="pink", amber="ember", indigo="night", honey="gold", lilac="violet", crimson="red", brown="fur", cream="bone", darkred="red", ice="ice", navy="blue", olive="moss", ivory="bone")
TINT = dict(magenta=-.12, crimson=-.1, darkred=-.3, navy=-.3, lilac=.25, honey=.1, amber=-.1, cream=.2, clear=.3, white=.2)


def bottle(c, shape, colour, mark=None):
    R = LIQ.get(colour, "pink"); L = TINT.get(colour, .05)
    cork = lambda x=8, y=1, w=2: c.p(c.R(x - w, y, x + w, y + 2.6), "fur", rr=1)
    def liquid(g, top):
        c.o(g, "steel0"); c.f(g, "steel4"); q = g & c.R(0, top, 16, 16); c.p(q, R, out=False, light=L); n = c.down(q); y = n.any(1).argmax(); c.put(n & (np.arange(c.h)[:, None] == y), tone(R, 5))
    if shape == "round": cork(); liquid(c.E(8, 9.4, 5.6) | c.R(6.3, 3.6, 9.7, 6), 7); c.d("4,8 4,9 5,7", "bone5"); c.l([(6, 4), (10, 4)], 1, "steel5")
    elif shape == "tall": cork(); liquid(c.R(5, 6, 11, 14.8) | c.R(6.4, 3.4, 9.6, 6) | c.E(8, 6.4, 3, 1.8), 7); c.d("6,7 6,8 6,9 6,11", "bone5"); c.f(c.R(5, 10, 11, 12.4), "bone4"); c.d("7,11 8,11", R + "2")
    elif shape == "flask": cork(); liquid(c.P([(6.4, 3.4), (9.6, 3.4), (9.6, 6.4), (14, 13), (13, 14.8), (3, 14.8), (2, 13), (6.4, 6.4)]), 8.4); c.d("5,10 4,11 7,5", "bone5"); c.d("9,12 7,11 11,13", R + "5")
    elif shape == "jar": c.p(c.R(3.6, 1.4, 12.4, 4), "bone", rr=1.4); liquid(c.B([(3, 5), (13, 5), (13.6, 10), (12.4, 14.8), (3.6, 14.8), (2.4, 10)]), 6.4); c.l([(4, 4.6), (12, 4.6)], 1.2, "fur3"); c.d("4,8 4,9 4,11", "bone5")
    elif shape == "shell":
        cork(8, .8, 1.6); m = c.P([(8, 15), (3, 11.6), (1.4, 7.6), (3.4, 4.4), (8, 3), (12.6, 4.4), (14.6, 7.6), (13, 11.6)]); c.p(m, R, light=L)
        for x in (3.4, 5.8, 10.2, 12.6): c.f(c.L([(8, 14), (x, 5)], 1) & m, R + "2")
        c.p(c.R(6, 13.4, 10, 15.2), "gold", rr=1)
    elif shape == "horn": c.p(c.P(smooth([(2, 2.6), (3, 9), (8, 13.6), (14.8, 14)]) + smooth([(14.8, 14), (11.4, 9), (10.6, 2.6)])), R, light=L); c.p(c.E(6.4, 2.8, 4.8, 1.7), "gold", rr=1); c.f(c.E(6.4, 2.6, 3.2, .8), R + "4"); c.l([(4, 8), (11, 6.4)], 1.4, "gold3"); c.d("14,13", "gold4")
    if mark: mark(c)


MARK = dict(jarred_thunder=lambda c: c.f(c.P([(9.6, 6.4), (6, 10.4), (8, 10.4), (7, 14), (11, 9.4), (8.8, 9.4)]), "ember5"), jar_of_cousins=lambda c: (c.f(c.E(6, 11, 2) | c.E(10.4, 11, 2), "fur4"), c.d("5,11 7,11 9,11 11,11", "bone0"), c.d("6,12 10,12", "bone5"), c.d("5,9 7,9 9,9 11,9", "fur3")),
            tinned_herring=lambda c: (c.l([(5, 9), (11, 8.4)], 1.4, "bone5"), c.l([(5, 12), (11, 11.6)], 1.4, "bone5"), c.d("5,9 5,12", "bone0")), bottled_message=lambda c: (c.f(c.R(6.2, 8, 9.8, 13.6), "bone5"), c.d("7,9 8,9 7,11 8,11", "fur2"), c.f(c.R(6.2, 10, 9.8, 10.8), "red3")),
            bottled_noon=lambda c: c.m("sun", None, 8, 9.6, .16), bottled_dusk=lambda c: (c.f(c.E(8, 11, 2.2) & ~c.E(9, 10.2, 2), "ember5"), c.d("5,12 11,12", "bone5")), star_cordial=lambda c: c.star(6.6, 6.6, 2.4, "ember4", 5, .5), egg_nog=lambda c: c.f(c.E(8, 9, 2, 2.6), "bone5") or c.d("7,8 8,10", "fern3"),
            honeyed_amber=lambda c: (c.f(c.E(8, 10.4, 2.6, 3), "ember5"), c.d("8,9 8,10 8,11 7,10 9,10 6,9 10,12", "bone0")), nap_spores=lambda c: (c.d("6,8 7,8 8,8 7,9 6,10 7,10 8,10", "bone5"), c.d("10,11 11,11 10,12 11,12", "violet5")), hot_blood=lambda c: c.m("heart", "ember", 8, 11.6, .11), knights_grog=lambda c: c.f(c.R(5, 7.4, 9, 11), "steel5") or c.d("6,8 7,8 7,9 6,9", "blue2"),
            toad_bile=lambda c: (c.f(c.E(8, 11, 3, 2), "fern5"), c.d("6,10 10,10", "bone0"), c.d("7,12 8,12 9,12", "fern1")), tooth_tonic=lambda c: c.f(c.P([(6.4, 9.6), (9.8, 9.6), (8, 13.4)]), "bone5"), moss_poultice=lambda c: c.p(c.E(8, 5, 4.4, 1.8), "green"), grit_syrup=lambda c: c.d("6,9 8,11 10,9 7,13 11,12 5,12 9,14", "red1"),
            bramble_tea=lambda c: c.d("6,9 7,10 8,9 9,10 10,9 7,11 9,12 8,12", "fern0"), ember_vial=lambda c: c.m("flame", None, 8, 10, .17), poppy_smoke=lambda c: c.f(c.E(6.6, 10, 2) | c.E(9.6, 9.4, 1.8) | c.E(8, 12, 1.6), "stone5"), party_punch=lambda c: c.d("5,9 8,8 10,10 7,11 9,13 11,12", "ember4") or c.d("7,9 6,12 11,9", "teal4"),
            clear_spring=lambda c: c.p(c.B([(8, 8), (9.6, 11), (8, 13), (6.4, 11)]), "blue", out=False), barnacle_oil=lambda c: c.d("4,8 4,12 11,7 11,13 12,10", "bone4"), slush_flask=lambda c: c.star(8, 12, 2.6, "bone5", 4, .25), high_water_flask=lambda c: c.l([(3.6, 12), (6, 10.6), (8, 12), (10, 10.6), (12.6, 12)], 1.2, "bone5"), apex_marinade=lambda c: c.m("skull", None, 8, 10.6, .15), deja_brew=lambda c: c.f(c.arc(6.6, 6.6, 2, 0, 300, 1), "steel0"), heritage_extract=lambda c: c.m("tusk", None, 8, 11.6, .13), gravy_boat=lambda c: c.l([(10, 3), (11.6, 4.6), (11.4, 7)], 1.2, "fur2"), floe_water=lambda c: c.f(c.P([(6, 12), (8, 8), (10, 12)]), "bone5"), ginger_fizz=lambda c: c.d("7,9 9,10 6,12 10,13 8,13", "bone5"), gull_brew=lambda c: c.l([(6, 10.6), (7, 10), (8, 11), (9, 10), (10, 10.6)], 1, "steel0"), snail_varnish=lambda c: c.f(c.arc(8, 8.4, 2.4, 0, 330, 1.2), "gold1"), shell_tonic=lambda c: c.d("6,6 7,5", "bone5"), tenderiser=lambda c: (c.l([(6, 13.4), (9.6, 10)], 1, "fur2"), c.f(c.R(8, 8.6, 11, 11), "steel4")))

for part in ("icons_status.py", "icons_kite.py", "icons_hilda.py", "icons_gang.py"): exec(compile((__import__("pathlib").Path(__file__).with_name(part)).read_text(), part, "exec"))


def contact(items, name, cols, k): items and sheet([i for _, i in items], cols, k, pad=20, labels=[n for n, _ in items]).save(f"/tmp/claude-0/s/374069056450/scratchpad/art2/{name}.png")


def missing_icon(size):
    c = Ic(size); c.p(c.E(size / 2, size / 2, size * .4), "violet"); c.l([(size * .38, size * .38), (size / 2, size * .3), (size * .62, size * .4), (size / 2, size * .56)], 1.2, "bone5"); c.d(f"{size // 2},{int(size * .7)}", "bone5"); return c.img()


def run(kind, D, size, fallback=None):
    out = ASSETS / kind; out.mkdir(parents=True, exist_ok=True); res = []
    for d in load(kind):
        c = Ic(size); f = D.get(d["id"])
        if f: f(c)
        elif fallback: fallback(c, d)
        else: print("  no recipe:", kind, d["id"], "|", d["icon"], file=sys.stderr); continue
        c.img().save(out / f"{d['id']}.png"); res.append((d["id"], c.img()))
    missing_icon(size).save(out / "missing.png"); return res


def potion(c, d):
    s, *k = d["icon"].split(); bottle(c, s if s in ("round", "tall", "flask", "jar", "shell", "horn") else "round", k[0] if k else "pink", MARK.get(d["id"]))


def main():
    a = run("relics", REL, 16); b = run("potions", POT, 16, potion); s = run("statuses", STA, 12) + run("modifiers", MOD, 16) + run("loadouts", LOAD, 16); o = others()
    return a, b, s, o


if __name__ == "__main__":
    a, b, s, o = main(); contact(a, "relics", 14, 5); contact(b, "potions", 12, 5); contact(s, "statuses", 14, 6); o and contact(o, "others", 14, 4); print(len(a), len(b), len(s), len(o or []))
