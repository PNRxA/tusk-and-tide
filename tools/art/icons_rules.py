# Fifth part of icons.py (exec'd from icons_hilda.py): rules of a run, tolls and loadouts, 16x16.
# Harder rules lean red and dark, easier ones teal and gold, strange ones violet.
mod, lod = reg(MOD), reg(LOAD)


def card16(c, x, y, k="teal", rot=0, w=6.4, h=9):
    with c.sub(x, y, rot=rot): c.p(c.R(-w / 2, -h / 2, w / 2, h / 2), "bone", rr=1, light=.15); c.f(c.R(-w / 2 + 1, -h / 2 + 1, w / 2 - 1, .4), k + "3"); c.f(c.R(-w / 2 + 1, -h / 2 + 1, w / 2 - 1, -h / 2 + 2), k + "4")


def coin16(c, x, y, q=3): c.p(c.E(x, y, q), "gold", rr=1.2); c.f(c.R(x - .5, y - 1.2, x + .5, y + 1.2), "gold1")
def up(c, x, y, k="teal", s=1.): c.o(m := c.P([(x, y - 3.6 * s), (x + 3.4 * s, y), (x + 1.2 * s, y), (x + 1.2 * s, y + 3.4 * s), (x - 1.2 * s, y + 3.4 * s), (x - 1.2 * s, y), (x - 3.4 * s, y)]), k + "0"); c.f(m, k + "4")
def skull(c, x, y, k=.2, r="bone"): c.m("skull", r, x, y, k)


@mod("big_game")
def _(c):
    m = c.B([(1, 13), (1.4, 6), (5, 3.4), (8.4, 4), (10, 2), (13.4, 2.6), (14.6, 6), (13.4, 9), (11, 9.4), (10.4, 13.4), (8, 13.4), (7.4, 11), (5, 11), (4.4, 13.6), (1.6, 13.6)]) | c.L([(14, 5), (15, 9), (14, 12)], 2, 1); c.o(m, "red4"); c.f(m, "plum0"); c.l([(12, 8), (14, 10.6), (15.6, 9)], 1, "bone5"); c.d("12,5", "ember5"); coin16(c, 4, 12)


mod("long_teeth")(lambda c: (c.p(c.R(1, 1, 15, 5), "red", rr=1.4), [c.p(c.P(smooth([(x - 2.2, 4), (x - 1.6, 10), (x + d, 15)]) + smooth([(x + d, 15), (x + 2, 9), (x + 2.2, 4)])), "bone", light=.1) for x, d in ((4.6, .6), (11.4, -.6))], c.d("4,15 11,15", "red4")))
mod("heirloom")(lambda c: (c.p(c.B([(1, 11), (3, 9), (13, 9), (15, 11), (14, 14.6), (2, 14.6)]), "plum", light=.08), c.d("1,14 14,14", "gold4"), c.p(c.ring(8, 7.4, 3.8, 3.8, 1.5), "gold"), c.p(c.P([(8, .6), (10.6, 2.8), (8, 5.4), (5.4, 2.8)]), "teal", light=.2), c.d("7,2", "bone5")))
@mod("brambles")
def _(c):
    [(c.o(m := c.P(p), "red0"), c.f(m, "bone4")) for p in ([(2, 10), (0, 5), (4, 9)], [(4, 5), (3, 0), (7, 4)], [(8, 9), (11, 5), (10, 10)], [(8, 11), (7, 16), (11, 12)], [(12, 8), (16, 9), (13.6, 5)])]
    c.p(c.L([(1, 14.6), (4, 5.4), (9, 11), (14.6, 1.6)], 2.8, 2), "fern", light=.12)


mod("head_start")(lambda c: (card16(c, 4.6, 9, "blue", -12), card16(c, 9, 9, "red", 8), up(c, 12, 5, "green", 1.1)))
mod("haunted")(lambda c: (c.p(c.P(smooth([(3, 14.6), (3, 9), (8, 5.4), (13, 9), (13, 14.6)]) + [(11, 13), (9.6, 15), (8, 13), (6.4, 15), (5, 13)]), "violet", light=.3), c.d("6,10 6,11 10,10 10,11", "plum0"), c.p(c.P([(4.4, 5.6), (4, 1), (6.2, 3), (8, .4), (9.8, 3), (12, 1), (11.6, 5.6)]), "gold", rr=1), c.d("8,4", "red4")))
mod("lean_times")(lambda c: (c.p(c.B([(4, 6), (12, 6), (14.4, 11), (12, 14.6), (4, 14.6), (1.6, 11)]), "russet", light=-.06), c.o(c.E(8, 5.4, 4.6, 1.8), "russet0"), c.f(c.E(8, 5.4, 4.2, 1.4), "plum0"), c.p(c.R(3.6, 6.6, 12.4, 8), "gold", rr=1), c.l([(10, 3.4), (12, 1)], 1, "bone4"), c.d("13,0 12,2 14,2 5,1 4,2", "bone4"), c.l([(5, 11), (8, 12)], 1, "russet0")))
@mod("pantry")
def _(c):
    for x, k in ((3.4, "red"), (8, "gold"), (12.6, "teal")): c.p(c.R(x - 1.9, 3.6, x + 1.9, 10.6), k, rr=1.2, light=.05); c.f(c.R(x - 1.4, 2, x + 1.4, 3.4), "fur4"); c.f(c.R(x - 1.4, 4.6, x - .6, 7), k + "5")
    c.p(c.R(0, 11, 16, 13.4), "fur", rr=1, light=.1); [c.f(c.R(x, 13.4, x + 1.4, 16), "fur1") for x in (2, 12.6)]


mod("toll_thick_hides")(lambda c: (c.p(c.P(smooth([(1, 14), (2, 6), (8, 1.4), (14, 6), (15, 14)])), "clay", rr=3), [c.f(c.arc(8, y, q, 200, 340, 1.1, ry=q * .7), "clay0") for y, q in ((9, 6.6), (12.6, 7.4), (16.4, 8))], [c.p(c.E(x, y, 1.5), "bone", light=.2) for x, y in ((8, 3.4), (5, 7), (11, 7), (8, 10), (3.6, 11.6), (12.4, 11.6))]))
mod("toll_sharp_teeth")(lambda c: (c.p(c.R(0, 1, 16, 4.6), "red", rr=1), [c.p(c.P([(x - 2, 4), (x + 2, 4), (x, 4 + h)]), "bone", light=.1) for x, h in ((2.4, 6), (6.2, 9), (10, 9), (13.8, 6))], c.p(c.R(0, 13.4, 16, 16), "red", rr=1, light=-.1)))
mod("toll_old_bones")(lambda c: (c.m("bone", "bone", 8, 8, .42), c.f(c.L([(6, 4), (8.6, 7), (7, 9), (10, 12)], 1.3, curve=False), "plum0"), c.d("12,3 13,5 3,12 4,14", "bone3")))
