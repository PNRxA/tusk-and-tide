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


mod("head_start")(lambda c: (card16(c, 4.6, 9, "blue", -12), card16(c, 9, 9, "red", 8), c.o(q := c.P([(12, .4), (15.6, 4.4), (13.4, 4.4), (13.4, 9), (10.6, 9), (10.6, 4.4), (8.4, 4.4)]), "gold0"), c.f(q, "ember5")))
mod("haunted")(lambda c: (c.p(c.P(smooth([(3, 14.6), (3, 9), (8, 5.4), (13, 9), (13, 14.6)]) + [(11, 13), (9.6, 15), (8, 13), (6.4, 15), (5, 13)]), "violet", light=.3), c.d("6,10 6,11 10,10 10,11", "plum0"), c.p(c.P([(4.4, 5.6), (4, 1), (6.2, 3), (8, .4), (9.8, 3), (12, 1), (11.6, 5.6)]), "gold", rr=1), c.d("8,4", "red4")))
mod("lean_times")(lambda c: (c.p(c.B([(4, 6), (12, 6), (14.4, 11), (12, 14.6), (4, 14.6), (1.6, 11)]), "russet", light=-.06), c.o(c.E(8, 5.4, 4.6, 1.8), "russet0"), c.f(c.E(8, 5.4, 4.2, 1.4), "plum0"), c.p(c.R(3.6, 6.6, 12.4, 8), "gold", rr=1), c.l([(10, 3.4), (12, 1)], 1, "bone4"), c.d("13,0 12,2 14,2 5,1 4,2", "bone4"), c.l([(5, 11), (8, 12)], 1, "russet0")))
@mod("pantry")
def _(c):
    for x, k in ((3.4, "red"), (8, "gold"), (12.6, "teal")): c.p(c.R(x - 1.9, 3.6, x + 1.9, 10.6), k, rr=1.2, light=.05); c.f(c.R(x - 1.4, 2, x + 1.4, 3.4), "fur4"); c.f(c.R(x - 1.4, 4.6, x - .6, 7), k + "5")
    c.p(c.R(0, 11, 16, 13.4), "fur", rr=1, light=.1); [c.f(c.R(x, 13.4, x + 1.4, 16), "fur1") for x in (2, 12.6)]


mod("toll_thick_hides")(lambda c: (c.p(c.P(smooth([(1, 14), (2, 6), (8, 1.4), (14, 6), (15, 14)])), "clay", rr=3), [c.f(c.arc(8, y, q, 200, 340, 1.1, ry=q * .7), "clay0") for y, q in ((9, 6.6), (12.6, 7.4), (16.4, 8))], [c.p(c.E(x, y, 1.5), "bone", light=.2) for x, y in ((8, 3.4), (5, 7), (11, 7), (8, 10), (3.6, 11.6), (12.4, 11.6))]))
mod("toll_sharp_teeth")(lambda c: (c.p(c.R(0, 1, 16, 4.6), "red", rr=1), [c.p(c.P([(x - 2, 4), (x + 2, 4), (x, 4 + h)]), "bone", light=.1) for x, h in ((2.4, 6), (6.2, 9), (10, 9), (13.8, 6))], c.p(c.R(0, 13.4, 16, 16), "red", rr=1, light=-.1)))
mod("toll_old_bones")(lambda c: (c.m("bone", "bone", 8, 8, .42), c.f(c.L([(6, 4), (8.6, 7), (7, 9), (10, 12)], 1.3, curve=False), "plum0"), c.d("12,3 13,5 3,12 4,14", "bone3")))


# --- harder
def crown16(c, x, y, k=1., h=5): c.p(c.P([(x - 5 * k, y + h * k), (x - 5.6 * k, y - 2.4 * k), (x - 2.6 * k, y + .6 * k), (x, y - 4 * k), (x + 2.6 * k, y + .6 * k), (x + 5.6 * k, y - 2.4 * k), (x + 5 * k, y + h * k)]), "gold", rr=1.4); c.f(c.E(x, y + h * k * .5, 1.1 * k + .3), "red4")
def snowcap(c, pts): c.p(c.P(pts), "white", rr=1, light=.2)
def anvil(c, y=0): c.p(c.P([(0, 5 + y), (3, 4 + y), (15, 4 + y), (15, 7 + y), (11, 8.4 + y), (10, 10.6 + y), (12.6, 13 + y), (12.6, 14.6 + y), (3.6, 14.6 + y), (3.6, 13 + y), (6, 10.6 + y), (5.4, 8.4 + y), (2, 7.4 + y)]), "steel", rr=2, light=-.12)
def crackshield(c, k="steel", big=True): c.p(c.P(smooth([(8, 15.4), (2.4, 11), (2, 3)]) + smooth([(2, 3), (8, 1), (14, 3)]) + smooth([(14, 3), (13.6, 11), (8, 15.4)])), k, rr=2.4); c.f(c.L([(9, 1), (6.6, 5), (9.6, 7.6), (6.4, 11), (8.2, 15)] if big else [(12.6, 3), (9.6, 5.6), (11, 8)], 1.4, curve=False), k + "0"); big and c.f(c.L([(9.6, 7.6), (13, 8.6)], 1.1), k + "0")
def purse(c, x=8, y=9, k=1., r="russet"):
    with c.sub(x, y, k): c.p(c.B([(-3, -3), (3, -3), (6.4, 2), (4, 6), (-4, 6), (-6.4, 2)]), r, light=.05); c.p(c.P([(-3.4, -3), (-4.6, -7), (-1.4, -5.6), (1, -7.4), (2, -5.6), (4.6, -6.6), (3.4, -3)]), r, light=.15); c.l([(-3.4, -3), (3.4, -3)], 1.3, "gold4")
def eye16(c, x=8, y=8, lid=0): m = c.P(smooth([(x - 7.4, y), (x, y - 5.4), (x + 7.4, y)]) + smooth([(x + 7.4, y), (x, y + 5.4), (x - 7.4, y)])); c.o(m, "plum0"); c.f(m, "bone5"); c.f(c.E(x, y, 3.6) & m, "teal3"); c.f(c.E(x, y, 1.9) & m, "plum0"); return m
def hourglass(c, x=8, y=8, k=1., sand="gold", ):
    with c.sub(x, y, k): m = c.P([(-4, -5.4), (4, -5.4), (.8, 0), (4, 5.4), (-4, 5.4), (-.8, 0)]); c.o(m, "blue1"); c.f(m, "blue5"); c.f(m & c.P([(-3, -3), (3, -3), (0, 0)]), sand); c.f(m & c.P([(0, 1), (4, 5.6), (-4, 5.6)]), sand); [c.p(c.R(-5, q, 5, q + 1.8), "fur", rr=1) for q in (-7.2, 5.4)]


mod("plate_day")(lambda c: (c.p(c.P(smooth([(2, 2), (5, 3.4), (8, 4.6)]) + smooth([(8, 4.6), (11, 3.4), (14, 2)]) + smooth([(14, 2), (14.4, 8), (11.4, 14.4)]) + smooth([(11.4, 14.4), (8, 15.4), (4.6, 14.4)]) + smooth([(4.6, 14.4), (1.6, 8), (2, 2)])), "steel", rr=2.6), c.l([(8, 5.4), (8, 14)], 1, "steel1"), c.l([(3, 10), (8, 11.6), (13, 10)], 1, "steel1"), c.star(4.6, 5.6, 2.4, "bone5"), c.d("12,5 11,8 5,12 10,12", "gold4")))
mod("well_read")(lambda c: (c.p(c.P(smooth([(8, 4), (4, 2), (.6, 3)]) + smooth([(.6, 13), (4, 12), (8, 14.4)]) + smooth([(8, 14.4), (12, 12), (15.4, 13)]) + smooth([(15.4, 3), (12, 2), (8, 4)])), "ivory", rr=2), c.l([(8, 4), (8, 14)], 1, "bone1"), c.d("2,5 3,5 4,5 2,7 3,7 2,9 3,9 13,5 12,5 13,7 12,7 13,9", "bone2"), c.p(c.P(smooth([(8, 13), (4.6, 10), (4.4, 5)]) + [(11.6, 5)] + smooth([(11.6, 5), (11.4, 10), (8, 13)])), "blue", rr=1.6, light=.08)))
mod("double_trouble")(lambda c: (crown16(c, 10, 5, .86), crown16(c, 6.4, 10, .98)))
mod("proud_bosses")(lambda c: (c.p(c.P([(2.6, 14), (1.4, 4), (5, 8), (8, .4), (11, 8), (14.6, 4), (13.4, 14)]), "gold", rr=2), c.f(c.R(3, 11.4, 13, 12.6), "gold1"), c.d("8,9 7,9 8,8 7,10", "red4"), c.d("4,10 11,10", "teal4"), c.star(13, 2, 2.2, "bone5")))
mod("closed_for_winter")(lambda c: (c.p(c.R(2, 4, 14, 15), "red", rr=1.2, light=-.08), [c.f(c.R(2.6, y, 13.4, y + 1), "red1") for y in (7, 9, 11, 13)], c.f(c.R(6.6, 12, 9.4, 13), "gold4"), snowcap(c, [(0, 5.6), (1, 2.4), (5, 1), (11, 1), (15, 2.4), (16, 5.6), (13, 5), (11.6, 7), (9, 5), (6, 6.6), (4, 5)])))
mod("hoarders")(lambda c: (c.p(c.R(1, 8, 15, 15), "fur", rr=1.6), c.p(c.P([(2, 9), (1, 3), (5, 2), (6, 9)]), "teal", light=.1), c.p(c.P([(5, 9), (6, 1), (10, 1.4), (9.6, 9)]), "red", light=.1), c.p(c.P([(9, 9), (11, 3), (15, 5), (13.4, 9)]), "bone", light=.1), c.p(c.R(.6, 8, 15.4, 14), "fur", rr=1.4, light=.12), c.p(c.E(8, 11, 1.6), "gold", rr=1)))
mod("thin_air")(lambda c: (c.p(c.P([(.6, 15), (5.4, 6), (7.4, 8), (10, 3.4), (15.6, 15)]), "steel", rr=3, light=-.05), snowcap(c, [(8, 7), (10, 3.4), (12.4, 8.2), (10.6, 7.4), (9.4, 9)]), c.m("heart", "red", 4, 3.6, .14)))
@mod("big_names")
def _(c):
    for x, y, k in ((3, 9, "steel"), (13, 9, "clay"), (8, 10.4, "gold")): c.p(c.P([(x - 2.2, .6), (x + 2.2, .6), (x + 1.2, y - 2), (x - 1.2, y - 2)]), "red" if x == 8 else "blue", rr=1); c.p(c.E(x, y, 2.9 if x != 8 else 3.8), k, rr=1.2); c.d(f"{x - 1},{int(y)} {x},{int(y)} {x},{int(y) - 1}", k + "1")
mod("prize_fighters")(lambda c: (c.p(c.R(0, 5.4, 16, 11), "red", rr=1.6, light=-.05), c.p(c.E(8, 8.2, 5.2), "gold", rr=1.8), c.p(c.E(8, 8.2, 2.8), "red", rr=1, light=.1), c.star(8, 8.2, 2.4, "ember5", 5, .5), c.d("2,7 2,9 13,7 13,9", "gold4")))
mod("sleepless")(lambda c: (eye16(c, 7, 10), c.l([(2.4, 6.4), (1, 4)], 1, "plum1"), c.l([(7, 4.4), (7, 2)], 1, "plum1"), c.d("3,9 3,11 11,11", "red4"), c.o(m := c.E(12.6, 3.4, 3) & ~c.E(14.2, 2.4, 2.6), "gold0"), c.f(m, "ember5")))
mod("early_frost")(lambda c: (hourglass(c, 8, 8, 1.04, "bone5"), c.d("6,4 9,4 8,2 6,12 9,11 8,13", "blue3"), c.star(14, 3, 2, "bone5"), c.star(1.6, 12, 1.8, "bone5")))
mod("cold_forge")(lambda c: (anvil(c, 1), snowcap(c, [(0, 6.6), (2, 3), (6, 1.6), (12, 2), (15.6, 4), (15.6, 7), (13, 6), (10.6, 7.4), (8, 6), (5, 7), (3, 6)])))
mod("chapped_lips")(lambda c: crackshield(c, "blue"))
mod("short_list")(lambda c: (card16(c, 2.6, 8, "blue", 0, 4.4, 10), card16(c, 13.4, 8, "red", 0, 4.4, 10), c.d("6,3 9,3 6,5 9,5 6,7 9,7 6,9 9,9 6,11 9,11 7,3 8,12 7,12 8,3", "stone4")))
# --- easier
mod("market_day")(lambda c: (c.p(c.R(1.6, 10, 14.4, 15), "fur", rr=1.4), [c.p(c.R(x, 6, x + 1.4, 10), "fur", rr=1) for x in (2, 12.6)], c.p(c.P([(2.4, 1), (13.6, 1), (15.8, 6), (.2, 6)]), "teal", rr=1.4), [c.f(c.P([(3.6 + i * 3.4, 1), (5.2 + i * 3.4, 1), (4.6 + i * 4, 6), (2.6 + i * 4, 6)]), "bone5") for i in range(3)], [c.p(c.E(3 + i * 3.4, 6.4, 1.7), "teal" if i % 2 else "ivory", rr=1) for i in range(4)], c.p(c.E(6, 9.4, 1.4), "red"), c.p(c.E(9, 9.4, 1.4), "gold")))
mod("winter_coats")(lambda c: (c.p(c.P([(4, 3), (.6, 7), (1.4, 13), (4, 13)]), "red", light=-.1), c.p(c.P([(12, 3), (15.4, 7), (14.6, 13), (12, 13)]), "red", light=-.15), c.p(c.P([(4, 2.6), (12, 2.6), (13, 15), (3, 15)]), "red", rr=2), c.l([(8, 5), (8, 15)], 1, "red1"), c.d("9,7 9,10 9,13", "gold5"), c.p(c.L([(4, 3.4), (8, 5), (12, 3.4)], 3), "white"), c.p(c.L([(3.4, 14.4), (12.6, 14.4)], 2), "white")))
# --- strange
mod("old_money")(lambda c: (purse(c, 7.4, 9, 1.06, "plum"), c.p(c.P([(5, 8), (10, 8), (10, 11), (7.5, 13), (5, 11)]), "gold", rr=1), c.d("7,9 7,10", "gold1"), coin16(c, 13, 13, 2.4)))
mod("one_purse")(lambda c: ([c.f(c.L([(8, 8), p], 1.6), k) for p, k in (((1, 1.4), "ember3"), ((15, 1.4), "blue4"), ((1, 14.6), "gold4"), ((15, 14.6), "teal4"))], purse(c, 8, 9, .86), c.d("7,10 8,10", "gold4")))
mod("glass_heroes")(lambda c: (c.p(c.R(3.6, 13, 12.4, 15.4), "fur", rr=1), c.o(m := c.P(smooth([(5.4, 12.8), (5, 8), (4, 5.4)]) + smooth([(4, 5.4), (6, 1.6), (11, 2), (14, 4)]) + smooth([(14, 4), (10.4, 6), (11, 9), (10.6, 12.8)])), "blue2"), c.f(m, "blue5"), c.f(m & c.R(9, 0, 16, 16), "blue4"), c.d("6,4 6,5 6,9 6,10 7,3", "bone5"), c.d("9,4", "blue1"), c.star(13, 9, 2.4, "bone5")))
mod("long_list")(lambda c: [card16(c, 8 + 6 * math.sin(math.radians(a)), 14.4 - 7 * math.cos(math.radians(a)), k, a * .8, 5, 8) for a, k in ((-56, "blue"), (-28, "green"), (0, "gold"), (28, "violet"), (56, "red"))])
mod("humble_talents")(lambda c: (card16(c, 7, 8.4, "stone", -6, 10, 13), c.star(12, 4, 4, "ember5", 5, .5), c.star(12, 4, 1.8, "bone5", 5, .5)))
mod("rare_company")(lambda c: ([card16(c, x, y, "stone", a, 5.4, 8) for x, y, a in ((3, 9.6, -10), (13, 9.6, 10))], c.o(m := c.R(4.8, 2, 11.2, 13.4), "gold0"), c.p(m, "gold", rr=1.6, light=.08), c.f(c.R(6, 3.4, 10, 7.6), "violet3"), c.star(8, 5.4, 1.8, "bone5"), c.d("6,9 7,9 8,9 6,11 7,11", "gold1")))
mod("somebody_elses_bag")(lambda c: (c.p(c.R(.8, 1.6, 7.6, 7.4), "red", rr=1.4), c.l([(1, 4), (7, 4)], 1, "red0"), c.d("4,4 4,5", "gold5"), c.p(c.R(8.4, 8.6, 15.2, 14.4), "teal", rr=1.4), c.l([(9, 11), (15, 11)], 1, "teal0"), c.d("12,11 12,12", "gold5"), [(c.o(q, "stone0"), c.f(q, "bone5")) for q in (c.L([(9.4, 3), (12.4, 3), (12.4, 5)], 1.3, curve=False) | c.P([(10.4, 5), (14.4, 5), (12.4, 7.6)]), c.L([(6.6, 13), (3.6, 13), (3.6, 11)], 1.3, curve=False) | c.P([(1.6, 11), (5.6, 11), (3.6, 8.4)]))]))
mod("big_hands")(lambda c: ([card16(c, 8 + 6.4 * math.sin(math.radians(a)), 11 - 6 * math.cos(math.radians(a)), k, a, 4.4, 7.4) for a, k in ((-66, "blue"), (-40, "green"), (-14, "gold"), (14, "violet"), (40, "teal"), (66, "red"))], c.p(c.B([(3.4, 15.6), (3, 10.6), (8, 8.4), (13, 10.6), (12.6, 15.6)]), "russet"), [c.p(c.E(x, y, 1.5, 1.9), "russet", light=.14) for x, y in ((4.4, 10), (8, 8.8), (11.6, 10))]))
mod("one_price")(lambda c: (c.p(c.P([(1, 8), (6, 2.4), (15, 2.4), (15, 13.6), (6, 13.6)]), "gold", rr=2, light=.05), c.f(c.E(4.6, 8, 1.3), "gold0"), c.l([(4, 8), (0, 3)], 1, "red4"), c.d("10,5 9,6 10,6 10,7 10,8 10,9 9,10 10,10 11,10 11,5 11,6 11,7 11,8 11,9 12,10", "plum0")))
mod("mixed_company")(lambda c: (c.p(c.E(8, 8, 7), "fern", rr=2), c.f(c.E(8, 8, 6.4) & c.P([(16, 0), (0, 16), (16, 16)]), "blue2"), c.f(c.L([(5, 14), (7.4, 11), (10, 12), (12, 9), (14.6, 9.4)], 1.4) & c.E(8, 8, 6.4), "blue5"), c.f(c.L([(8, 15), (10.4, 13.6), (13, 13)], 1.1) & c.E(8, 8, 6.4), "blue4"), c.o(l := c.P(smooth([(3, 10), (2.6, 4), (9.4, 2.4)]) + smooth([(9.4, 2.4), (8.4, 8), (3, 10)])), "fern0"), c.f(l, "fern4"), c.l([(3, 10), (8, 4)], 1, "fern1"), c.l([(2.8, 13.2), (13.2, 2.8)], 1, "bone5")))
mod("potluck")(lambda c: ([c.p(c.L([(x, 7), (x + d, .8)], 1.4), "fur", light=.12) for x, d in ((5, -2.4), (8, .4), (11, 2.6))], [c.p(c.E(x, 1.6, 1.5), "steel", light=.1) for x in (2.6, 8.4, 13.6)], c.p(c.B([(1.4, 7), (14.6, 7), (14, 12), (10.6, 15), (5.4, 15), (2, 12)]), "ash", light=.06), c.o(c.E(8, 7, 6.2, 1.8), "ash0"), c.f(c.E(8, 7, 5.8, 1.5), "violet3"), c.d("6,7 9,6 11,7", "violet5")))
mod("another_round")(lambda c: ([(c.p(c.R(x - .8, 1.6 + d, x + .8, 5 + d), "bone", rr=1), c.p(c.R(x - 1.9, 4.6 + d, x + 1.9, 11), k, rr=1.4), c.f(c.R(x - 1.2, 5.6 + d, x - .4, 8 + d), k + "5")) for x, d, k in ((3.6, 1, "teal"), (8, -.6, "red"), (12.4, 1, "gold"))], c.p(c.E(8, 12.4, 7.6, 2), "steel", rr=1.2, light=.08)))
# --- tolls
mod("toll_tall_bosses")(lambda c: (c.f(c.P([(5, 15), (6.4, 6), (9.6, 6), (15, 15)]), "violet0"), c.o(m := c.P(smooth([(4.6, 15.6), (5.4, 8), (8, 6)]) + smooth([(8, 6), (10.6, 8), (11.4, 15.6)])), "violet3"), c.f(m, "night0"), c.d("7,9 9,9", "red4"), crown16(c, 8, 4.4, .62, 3)))
mod("toll_loud_elites")(lambda c: (c.p(c.P(smooth([(1, 9), (5, 8.6), (10, 3)]) + smooth([(11, 13), (6, 11.6), (1.4, 11)])), "gold", rr=2), c.p(c.E(10.6, 8, 1.8, 5.2, -4), "gold", rr=1, light=-.1), c.l([(3, 8.6), (3, 12)], 1, "red4"), [c.l(p, 1.1, "red4") for p in ([(13, 3.4), (15, 1.4)], [(14, 8), (16, 8)], [(13, 12.4), (15, 14.4)])]))
mod("toll_barbs")(lambda c: [(c.p(c.P(smooth([(x - 3, y), (x - 1, y - 4), (x + 2.4, y - 9)]) + smooth([(x + 2.4, y - 9), (x + 3, y - 3), (x + 2.6, y)])), "red", rr=2, light=.04), c.d(f"{int(x)},{int(y - 5)}", "red5")) for x, y in ((10.4, 9.6), (4, 12), (11, 15.4))])
mod("toll_buttoned_up")(lambda c: (c.p(c.P([(3, 1.4), (13, 1.4), (15, 15), (1, 15)]), "steel", rr=2, light=-.12), c.f(c.P([(3, 1.4), (6, 1.4), (8, 5), (10, 1.4), (13, 1.4), (8.4, 8)]), "steel1"), [c.p(c.E(x, y, 1.6), "steel", light=.3) for x, y in ((5, 8), (11, 8), (5, 12.4), (11, 12.4))], c.l([(8, 7), (8, 15)], 1, "steel0")))
mod("toll_seen_it")(lambda c: (m := eye16(c, 8, 8.6), c.f(m & c.R(0, 0, 16, 8.4), "violet3"), c.f(m & c.R(0, 7.6, 16, 8.8), "violet1"), c.l([(3, 14.4), (8, 15.4), (13, 14.4)], 1, "violet2"), c.l([(3, 3), (13, 1.8)], 1.3, "violet1")))
mod("toll_regrets")(lambda c: [(c.p(c.B([(x - 4, y - 1), (x - 1, y - 4), (x + 3.6, y - 3), (x + 4, y + 2), (x + .6, y + 4), (x - 3.6, y + 3)]), k, rr=2, light=l), c.l([(x - 2, y - 2), (x, y), (x + 2, y - 1)], 1, k + "1"), c.l([(x - 1, y + 3), (x, y)], 1, k + "1"), c.d(f"{int(x + 2)},{int(y + 1)} {int(x - 2)},{int(y + 1)}", "violet1")) for x, y, k, l in ((10.6, 5, "bone", -.05), (5.6, 10.6, "bone", .1))])
mod("toll_the_bill")(lambda c: (c.p(c.P([(4, 1), (12.6, 1), (12.6, 14), (11, 13), (9.6, 15), (8, 13), (6.4, 15), (5, 13), (4, 14)]), "bone", rr=1.4, light=.12), [c.l([(5.6, y), (w, y)], 1, "bone1") for y, w in ((3.6, 11), (5.6, 9), (7.6, 10))], c.l([(5.6, 10.4), (11, 10.4)], 1.4, "red3")))
mod("toll_impatience")(lambda c: (hourglass(c, 11, 6, .72, "gold4"), c.p(c.P(smooth([(1, 4), (1, 10), (0.8, 14.4)]) + [(10, 14.4)] + smooth([(10, 14.4), (9, 11), (5.4, 10), (5, 4)])), "russet"), c.d("8,13 6,13 9,14", "bone5"), c.l([(11.4, 13), (13, 12)], 1, "bone4"), c.l([(11.6, 15), (14, 15)], 1, "bone4")))
mod("toll_light_luggage")(lambda c: (c.p(c.arc(8, 6, 2.8, 180, 360, 1.4, ry=3.4), "fur", rr=1), c.p(c.R(2, 6, 14, 14.4), "clay", rr=2), [c.f(c.R(x, 6, x + 1.4, 14.4), "clay1") for x in (4, 10.6)], c.d("8,9 7,9", "gold5"), c.d("2,6 13,6 2,14 13,14", "gold4")))
mod("toll_dry_lips")(lambda c: crackshield(c, "clay", False))
mod("toll_no_blankets")(lambda c: ([c.p(c.R(x, y, x + 1.8, 14.6), "fur", rr=1) for x, y in ((.6, 3), (13.6, 7))], c.p(c.R(1, 9.4, 15, 12), "fur", rr=1, light=.08), c.p(c.R(2.4, 7.4, 13.6, 9.8), "ivory", rr=1), c.p(c.E(4.6, 6.8, 2.2, 1.4), "white", light=.1), [c.f(c.R(x, 8, x + 1, 9.6), "bone3") for x in (7, 9, 11)], c.star(11, 3, 2.2, "blue5")))
mod("toll_cold_anvil")(lambda c: (anvil(c, -3), [(c.o(m := c.P([(x - 1.4, 4), (x + 1.4, 4), (x, 4 + h)]), "blue1"), c.f(m, "blue5")) for x, h in ((3, 8), (13.6, 10))], c.f(c.R(1, 1, 15, 2.4), "bone5")))
mod("toll_shut_doors")(lambda c: (c.p(c.P(smooth([(2, 15), (2, 5), (8, .8)]) + smooth([(8, .8), (14, 5), (14, 15)])), "fur", rr=2), [c.f(c.R(x, 3, x + 1, 15), "fur1") for x in (5, 10)], c.p(c.arc(8, 8.6, 2.4, 180, 360, 1.3, ry=2.8), "steel", rr=1), c.p(c.R(5, 8.4, 11, 13), "gold", rr=1.2), c.d("7,10 8,10 7,11 8,11", "plum0")))

# ------------------------------------------------------------------ loadouts: what is on top of the pack
lod("dino_classic")(lambda c: (c.p(c.R(0.6, .8, 15.4, 4), "red", rr=1.4), c.p(c.R(1.6, 12.4, 14.4, 15.4), "red", rr=1.4, light=-.1), [c.p(c.P([(x - 1.9, 3.6), (x + 1.9, 3.6), (x, 3.6 + h)]), "ivory", light=.08) for x, h in ((2.8, 7), (6.4, 5), (9.8, 5), (13.4, 7))], [c.p(c.P([(x - 1.7, 13), (x + 1.7, 13), (x, 13 - h)]), "ivory", light=-.05) for x, h in ((4.6, 4), (8, 4.6), (11.6, 4))]))
lod("dino_nest")(lambda c: (c.p(c.E(8, 7, 4, 5.4), "bone", light=.1), c.d("7,5 10,7 8,9 6,8", "green3"), c.p(c.B([(.6, 9), (8, 10.6), (15.4, 9), (12.6, 15), (3.4, 15)]), "gold", light=-.1), c.d("3,11 5,13 8,12 11,13 13,11 7,14", "gold5"), c.d("4,12 9,14 12,12", "gold0")))
lod("dino_teeth")(lambda c: [c.p(c.P(smooth([(x - 2, y - 3.4), (x - 1.4, y + 1), (x + .6, y + 4.6)]) + smooth([(x + .6, y + 4.6), (x + 2, y), (x + 2, y - 3.4)])), "ivory", light=.06) or c.f(c.R(x - 2, y - 4.4, x + 2, y - 3), "red3") for x, y in ((3.4, 6), (8, 8.4), (12.6, 6))])
lod("seal_classic")(lambda c: (c.p(c.L([(1, 4), (5, 9), (11, 9), (15, 4)], 1.4), "ember", light=.1), c.m("shield", "blue", 8, 8.6, .3)))
lod("seal_fish")(lambda c: (c.m("fish", "steel", 8, 5, .26), c.m("fish", "blue", 8, 11, .26, 0, True)))
lod("seal_ice")(lambda c: c.m("ice_shard", None, 8, 8, .36))
lod("hyrax_classic")(lambda c: (c.m("hyrax", "stone", 11, 7, .26, 0, True), c.m("hyrax", "fur", 5.4, 9, .3)))
lod("hyrax_sun")(lambda c: c.m("sun", None, 8, 8, .34))
lod("hyrax_berries")(lambda c: c.m("berry", None, 8, 8, .36))
lod("ptero_classic")(lambda c: c.m("wing", "plum", 8, 8, .36))
lod("ptero_shiny")(lambda c: (coin16(c, 5, 10.4, 4), c.m("spoon", None, 10, 7, .3, 20), c.star(4, 3, 2.6, "bone5")))
lod("ptero_wind")(lambda c: [(c.o(m, "blue1"), c.f(m, k)) for m, k in ((c.L([(.8, 5.6), (9, 5.6), (11.6, 3.8), (9.6, 1.8), (7.6, 3)], 1.8), "bone5"), (c.L([(.8, 9), (12, 9), (14.6, 11), (12.4, 13.4), (10.4, 12)], 1.8), "blue5"), (c.L([(3, 12.4), (7, 12.4)], 1.7), "blue4"))])
lod("mammoth_classic")(lambda c: hilda_bell16(c))
def hilda_bell16(c): c.p(c.P([(8, 3.6), (2.4, 1), (3, 6.4)]) | c.P([(8, 3.6), (13.6, 1), (13, 6.4)]), "teal", rr=1.4, light=.1); c.p(c.E(8, 14, 1.6), "clay"); c.p(c.P(smooth([(2.2, 13), (4.4, 9), (5, 5.4), (8, 3.4)]) + smooth([(8, 3.4), (11, 5.4), (11.6, 9), (13.8, 13)])), "gold"); c.l([(2.6, 12.6), (13.4, 12.6)], 1, "gold5")
def _yarn(c, x, y, q, k="teal"): m = c.E(x, y, q); c.p(m, k); [c.f(c.L([(x - q, y + a * .8 + q * .4), (x, y + a - 1), (x + q, y + a * .8 - q * .5)], 1) & m, k + "1") for a in (-q * .4, q * .3)]; c.d(f"{int(x - q * .4)},{int(y - q * .5)}", k + "5")
def needles16(c, k="red"): [(c.p(c.L([(8 - s * 6.4, 14.4), (8 + s * 5, 2.4)], 1.5), "fur", light=.16), c.p(c.E(8 + s * 5.4, 2, 1.6), k)) for s in (-1, 1)]
lod("mammoth_knitter")(lambda c: (needles16(c), _yarn(c, 8, 9.6, 5)))
lod("mammoth_keeper")(lambda c: photo16(c))
def photo16(c):
    with c.sub(8, 8, rot=-6): c.p(c.R(-6.4, -6, 6.4, 6.4), "ivory", rr=1.2); c.f(c.R(-5, -4.6, 5, 2.6), "gold4"); c.f(c.E(2.4, -2, 1.7), "gold5"); c.f((c.B([(-4, 3), (-4, -.6), (-1.4, -2.6), (1.4, -1.6), (3, 3)]) | c.L([(1.6, -1), (3.4, 2.6)], 1.6)) & c.R(-5, -4.6, 5, 2.6), "fur1")


# ------------------------------------------------------------------ relics: Hilda's, and what the other loadouts carry
def teacup(c, x, y, k="teal"): c.p(c.ring(x + 3, y + 1, 1.8, 1.8, 1), k, rr=1); c.p(c.P(smooth([(x - 3, y - 1.6), (x - 2, y + 2.6), (x, y + 3)]) + smooth([(x, y + 3), (x + 2, y + 2.6), (x + 3, y - 1.6)])), k, light=.1); c.f(c.R(x - 2.4, y - 1.6, x + 2.4, y - .6), "clay2"); c.p(c.E(x, y + 3.6, 4, 1), "ivory", rr=1)


r("grandmothers_bell")(lambda c: hilda_bell16(c))
r("unfinished_jumper")(lambda c: (c.p(c.P([(5, 3), (.8, 7), (2.6, 12), (5, 10)]), "teal", light=.06), c.p(c.P([(4, 2.4), (12, 2.4), (12.4, 14.6), (3.6, 14.6)]), "teal", rr=2), c.f(c.R(4, 7, 12.2, 9.6), "bone5"), c.d("5,8 7,8 9,8 11,8", "red3"), c.f(c.E(8, 2.4, 2.4, 1.4), "teal0"), c.f(c.R(3.6, 13, 12.4, 14.6), "teal2"), c.p(c.L([(10.4, 7), (15.4, 1)], 1.3), "fur", light=.2), c.p(c.L([(10.6, 2), (15, 8)], 1.3), "fur", light=.12), c.d("13,9 14,10 13,11 14,12 15,13", "teal4")))
r("box_of_photographs")(lambda c: ([(lambda q: (c.p(q, "ivory", rr=1), c.f(nd.binary_erosion(q, iterations=5) if 0 else q & c.R(x - 1.4, 2.4, x + 1.6, 6), "gold3")))(c.P([(x - 2.6, 1 + d), (x + 2.6, .6 + d), (x + 2.8, 9), (x - 2.4, 9)])) for x, d in ((4.6, 1.4), (11.4, 1.2), (8, 0))], c.d("8,4 8,5 7,5 5,5 11,5", "fur1"), c.p(c.R(1, 7.4, 15, 14.6), "teal", rr=1.6), c.f(c.R(1, 9, 15, 10), "teal1"), c.p(c.R(5.6, 10.8, 10.4, 13), "ivory", rr=1), c.d("7,12 8,12", "fur1")))
r("rattling_teacups")(lambda c: (teacup(c, 5, 4), teacup(c, 10, 10.6), c.d("0,2 0,4 11,2 12,4 3,10 2,12 4,13", "bone5")))
r("spare_needles")(lambda c: (needles16(c, "gold"), c.p(c.R(5, 6.4, 11, 10.4), "teal", rr=1.4, light=.08), c.d("6,7 7,7", "teal5")))
r("sensible_boots")(lambda c: (c.p(c.P(smooth([(3.6, 3.4), (3.4, 8), (2, 14)]) + [(14.6, 14)] + smooth([(14.6, 14), (14.6, 10), (11, 7.4), (10.4, 3.4)])), "fur"), c.p(c.R(1.6, 13, 15, 15.4), "ash", rr=1, light=.15), c.p(c.L([(3, 3), (11, 3)], 3), "white"), c.d("8,6 9,7 7,7 8,8 10,8 9,9 11,9", "teal4")))
r("address_book")(lambda c: (c.p(c.P([(3, 1.4), (13, 1.4), (13, 14.4), (3, 14.4)]), "red", rr=1.8, light=-.04), c.f(c.R(12, 2.4, 13.4, 13.6), "bone5"), c.d("13,4 13,7 13,10", "bone2"), c.f(c.R(3, 1.4, 4.4, 14.4), "red0"), c.p(c.R(6, 4, 11, 7.4), "ivory", rr=1), c.d("7,5 8,5 9,5", "bone1"), c.f(c.P([(8, 13.6), (10, 13.6), (10, 16), (9, 15), (8, 16)]), "teal4"), c.d("7,10 8,11 9,10 8,9", "gold4")))
r("echo_in_a_jar")(lambda c: (c.p(c.R(2.6, 4, 13.4, 15), "blue", rr=2.6, light=.12), c.f(c.R(4, 5.6, 12, 14), "blue1"), [c.f(c.arc(5, 10, q, -48, 48, 1.1) & c.R(4, 5, 12, 14.4), k) for q, k in ((2, "ember5"), (4, "gold4"), (6, "gold3"))], c.d("3,6 3,7 3,8", "bone5"), c.p(c.P([(2, 4.6), (3.4, 1), (12.6, 1), (14, 4.6), (12, 4), (10, 5.4), (8, 4), (6, 5.4), (4, 4)]), "teal", rr=1.2), c.l([(3, 3.6), (13, 3.6)], 1, "red3")))
@r("the_good_blanket")
def _(c):
    c.p(c.R(1, 3, 15, 14), "teal", rr=1.6, light=.05)
    for i, k in enumerate(("bone5", "russet3", "teal4", "russet3", "teal4", "bone5", "teal3", "bone5", "russet3")): x, y = 2 + i % 3 * 4, 4 + i // 3 * 3; c.f(c.R(x, y, x + 4, y + 3), k)
    [c.f(c.R(x, 4, x + .9, 12.6), "teal1") for x in (6, 10)]; [c.f(c.R(2, y, 14, y + .9), "teal1") for y in (7, 10)]; c.p(c.R(1, 12.4, 15, 15), "teal", rr=1.2, light=.2); c.d("2,14 5,14 8,14 11,14", "bone5")
r("straw_nest")(lambda c: (c.p(c.E(8, 7, 6.6, 3.4), "gold", light=-.15), c.f(c.E(8, 7, 4.8, 2), "fur0"), c.p(c.P(smooth([(1, 7.4), (4, 10), (8, 10.6), (12, 10), (15, 7.4)]) + smooth([(15, 7.4), (13, 14), (8, 15), (3, 14), (1, 7.4)])), "gold"), [c.l(p, 1, k) for p, k in (([(2, 9), (8, 12)], "gold5"), ([(6, 14), (13, 10)], "gold1"), ([(4, 13), (9, 13.6)], "gold5"), ([(0, 5), (4, 7)], "gold4"), ([(16, 5), (12, 8)], "gold4"), ([(9, 11), (14, 9)], "gold5"))]))
r("first_tooth")(lambda c: (c.l([(1, 1), (4, 6), (8, 7)], 1, "red4"), c.l([(15, 1), (12, 6), (8, 7)], 1, "red4"), c.p(c.P(smooth([(5, 7), (5.6, 12), (8.6, 15.6)]) + smooth([(8.6, 15.6), (11, 11.4), (11, 7)])), "ivory", light=.1), c.p(c.R(4.6, 5.8, 11.4, 8), "gold", rr=1), c.d("6,9 6,10", "bone5")))
r("lunch_pail")(lambda c: (c.p(c.P([(8, 7), (10, 3.4), (8.4, .4), (12, 1.6), (15.4, 1), (13.6, 4), (12.4, 8)]), "steel", light=.12), c.p(c.arc(7, 6.4, 4, 180, 330, 1.2, ry=4.6), "steel", rr=1), c.p(c.R(1, 6.6, 14, 15), "blue", rr=2, light=.04), c.l([(1.4, 9), (13.6, 9)], 1, "blue0"), c.p(c.R(6, 8, 9, 11), "gold", rr=1), c.d("3,12 4,12 10,12 11,12", "blue5")))
r("bottled_winter")(lambda c: (c.p(c.R(6, .6, 10, 3.6), "fur", rr=1, light=.15), c.p(c.R(6, 3, 10, 6), "blue", light=.2), c.p(c.B([(5, 5.4), (11, 5.4), (14.4, 10), (11, 15), (5, 15), (1.6, 10)]), "blue", light=.05), c.f(c.E(8, 10.4, 4.8, 3.9), "blue1"), c.f(c.E(8, 13.4, 4.4, 1.6), "bone5"), c.f(c.P([(8, 7.4), (10, 12.4), (6, 12.4)]), "fern3"), c.d("5,8 10,8 4,11 11,10 7,9 9,11 6,10", "bone5"), c.d("3,8 3,9", "bone5")))
r("sun_hat")(lambda c: (c.p(c.E(8, 10.6, 7.8, 3.8), "gold", light=.08), c.f(c.arc(8, 10.4, 6, 20, 160, 1, ry=2.6), "gold2"), c.p(c.P(smooth([(3.6, 10), (4, 4), (8, 2), (12, 4), (12.4, 10)])), "gold", light=.1), c.f(c.P([(3.6, 7.4), (12.4, 7.4), (12.6, 9.8), (8, 11), (3.4, 9.8)]), "red3"), c.d("4,8 5,8 6,8", "red4"), c.f(c.P([(11.6, 9), (14.4, 12), (15, 15), (12, 14)]), "red3")))
r("berry_pouch")(lambda c: (c.p(c.B([(4, 5.4), (10, 5), (12, 10), (9, 14), (2.4, 13), (1.4, 9)]), "fur"), c.p(c.L([(3.4, 4.8), (10.4, 4.4)], 2.4), "fur", light=.16), c.l([(3, 6.4), (10.6, 6)], 1, "red4"), [c.p(c.E(x, y, 2), "violet", light=.05) for x, y in ((9.6, 2.6), (12.4, 5), (13.4, 9), (11, 13), (14, 13.6))], c.d("12,4 9,2 13,8 10,12", "bone5"), c.d("11,1 7,2", "fern4")))
r("patched_satchel")(lambda c: (c.l([(2, 7), (4, 1.4), (12, 1.4), (14, 7)], 1.3, "fur1"), c.p(c.R(1, 5, 15, 14.6), "fur", rr=2.2), c.p(c.P([(1, 5), (15, 5), (14, 10), (8, 11.4), (2, 10)]), "fur", light=.12), c.p(c.P([(3, 6), (6.4, 6), (6.2, 9), (3.2, 9)]), "red", rr=1), c.p(c.P([(9.6, 6), (13, 6.4), (12.6, 9.4), (9.6, 9)]), "teal", rr=1), c.p(c.R(3, 11.6, 6, 14), "plum", rr=1), c.d("7,10 8,10 8,11 7,11", "gold5")))
r("paper_kite")(lambda c: (c.l([(8, 11), (9.4, 13), (6.4, 14), (8, 15.8)], 1, "plum4"), c.d("11,12 10,13 5,13 6,15 9,15", "gold5"), c.o(q := c.P([(8, .2), (13.6, 5), (8, 12.4), (2.4, 5)]), "plum0"), c.f(q, "pink4"), c.f(q & c.R(0, 0, 8, 5), "bone5"), c.f(q & c.R(8, 5, 16, 16), "teal3"), c.f(q & c.R(0, 5, 8, 16), "plum4"), c.l([(3, 5), (13, 5)], 1, "fur1"), c.f(c.R(7.5, 1, 8.5, 12), "fur1")))

# --- potions
MARK.update(warm_milk=lambda c: (c.d("6,10 9,10 6,12 7,13 8,13 9,12", "clay2"), c.d("5,12 10,12", "pink4")), pocket_avalanche=lambda c: (c.f(c.P([(8, 8.6), (11, 13.6), (5, 13.6)]), "steel1"), c.f(c.P([(8, 8.6), (9.4, 11), (8, 10.6), (6.6, 11)]), "bone5"), c.d("5,14 7,14 10,14 11,13 4,13", "bone5")),
            smell_of_rain=lambda c: (c.d("7,7 7,8 6,8 9,10 9,11 8,11 7,13 7,14 6,14", "blue5"), c.d("7,9 9,12", "blue3")), one_more_verse=lambda c: (c.d("7,8 7,9 7,10 6,10 10,7 10,8 10,9 9,9 8,7 9,7", "bone5")))


# ------------------------------------------------------------------ statuses, 12x12
def yarn12(c, x=6, y=6, q=4.8, k="teal"): _yarn(c, x, y, q, k)
def slope12(c, k="blue"): c.p(c.P([(0, 11.4), (0, 1), (4, 1), (11.6, 11.4)]), k, rr=2, light=-.1)
def herring12(c, x, y, k=.2, f=False): c.m("fish", "steel", x, y, k, 0, f)
def notes(c): note(c, 6, 5)


STA.update(
    rumble=lambda c: (c.p(c.P([(.4, 11.4), (6, .8), (11.6, 11.4)]), "steel", rr=2.4), c.f(c.P([(3.6, 5.4), (6, .8), (8.4, 5.4), (7, 4.6), (6, 6.4), (5, 4.6)]), "bone5"), c.f(c.L([(6, 6), (4.6, 8), (7, 9), (6, 11.6)], 1.3, curve=False), "ember4")),
    wool=lambda c: yarn12(c),
    on_the_edge=lambda c: (c.p(c.R(0, 5, 5, 12), "stone", rr=1.4), c.p(c.P(smooth([(0, 2), (5, 1), (11, 3.4)]) + smooth([(11, 3.4), (10.6, 6.4), (6, 5.6), (0, 5.6)])), "white", light=.1), c.d("9,8 10,10", "bone5")),
    deep_snow=lambda c: (c.p(c.E(6.4, 1.8, 1.4), "ivory"), c.p(c.P(smooth([(3, 7), (4, 3), (6.4, 2.4), (9, 3.4), (9.6, 7)])), "teal"), c.p(c.B([(0, 7.6), (3, 6), (6.6, 7), (10, 5.8), (12, 8), (12, 12), (0, 12)]), "white", light=.06)),
    sure_footed=lambda c: (c.p(c.P(smooth([(2.4, .6), (2.4, 5), (1, 10.6)]) + [(11, 10.6)] + smooth([(11, 10.6), (9.6, 5), (9.6, .6)])), "russet"), [c.p(c.E(x, 10, 1.5, 1.2), "ivory") for x in (2.6, 6, 9.4)]),
    second_fall=lambda c: [(c.p(c.B([(x - 3.4, y + 1), (x - 1, y - 2), (x + 2, y - 1), (x + 3.4, y + 2), (x, y + 3)]), "white", light=.06), c.l([(x - 4, y - 2), (x - 2, y - 3.4)], 1, "blue4")) for x, y in ((4.6, 3.4), (7.4, 8.6))],
    slow_thaw=lambda c: (c.p(c.E(6, 4.6, 4), "white", rr=2), c.d("4,3 7,5", "white3"), [c.f(c.E(x, y, 1, 1.4), "blue4") for x, y in ((4, 9), (8, 10))], c.f(c.E(6, 11.2, 5, .9), "blue3")),
    felted=lambda c: (c.p(c.P([(1, 4), (8.4, 1.4), (11.4, 6), (4, 9.4)]), "teal", rr=1.4, light=.14), c.f(c.P([(1, 4), (4, 9.4), (4, 11.4), (1, 6)]), "teal1"), c.f(c.P([(4, 9.4), (11.4, 6), (11.4, 8), (4, 11.4)]), "teal2"), c.d("4,5 7,4 7,6 5,7 9,5", "teal3")),
    always_knitting=lambda c: ([(c.p(c.L([(6 - s * 4.6, 11), (6 + s * 3.6, 2)], 1.4), "fur", light=.2), c.p(c.E(6 + s * 4, 1.8, 1.5), "red")) for s in (-1, 1)], c.p(c.P([(2.4, 5.4), (9.6, 5.4), (9, 10.6), (3, 10.6)]), "teal", rr=1), c.d("3,7 5,7 7,7 9,7 4,8 6,8 8,8", "teal5")),
    big_jumper=lambda c: (c.p(c.P([(3, 1.4), (9, 1.4), (12, 6.4), (10, 8), (9, 6), (9, 11), (3, 11), (3, 6), (2, 8), (0, 6.4)]), "teal", rr=1.6), c.f(c.R(3, 5, 9, 7), "bone5"), c.d("4,6 6,6 8,6", "red3"), c.d("5,1 6,1", "teal0")),
    static_wool=lambda c: (yarn12(c, 5, 7, 3.8, "gold"), c.o(m := c.L([(8, .8), (7, 3), (9.4, 3.4), (8.4, 6)], 1.4, curve=False), "blue0"), c.f(m, "blue5"), c.d("10,8 11,9 1,2 0,3 10,1", "blue5")),
    fond_memories=lambda c: (c.p(c.R(1, 1.6, 11, 10.6), "gold", rr=1.4), c.f(c.R(2.6, 3.2, 9.4, 9), "bone5"), c.f(c.B([(3, 9), (3.4, 6), (5.4, 4.8), (7.6, 5.4), (8.6, 9)]) & c.R(2.6, 3, 9.4, 9), "russet2"), c.d("8,4", "ember4")),
    song_nobody_taught=lambda c: (c.p(c.P([(0.6, 4.6), (6, 6), (11.4, 4.6), (11.4, 10.4), (6, 11.6), (.6, 10.4)]), "red", rr=1), c.f(c.P([(1.6, 4), (6, 5.6), (10.4, 4), (10.4, 9), (6, 10.6), (1.6, 9)]), "bone5"), c.l([(6, 5), (6, 10.6)], 1, "bone2"), c.d("6,3 6,2 6,1 5,3 5,4 7,1 8,2", "ember4")),
    hard_to_stop=lambda c: (c.p(c.B([(1.4, 9), (1.6, 3.6), (5, 1.8), (8.6, 3), (9.6, 7), (7, 10), (3, 10.6)]), "russet"), c.f(c.E(3, 5.6, 1.4, 2.2), "russet2"), c.d("7,5 7,4", "bone0"), c.p(c.L([(6, 8), (9, 10), (11.4, 7)], 1.6, .8), "ivory", light=.1), c.f(c.R(2.6, 1, 8.4, 2.8), "teal3"), c.d("3,1 5,1 7,1", "teal5"), c.d("0,4 0,7", "bone5")),
    avalanche_warning=lambda c: (c.p(c.P(smooth([(1.6, 9.4), (3.4, 6), (4, 2.6), (6, 1.6)]) + smooth([(6, 1.6), (8, 2.6), (8.6, 6), (10.4, 9.4)])), "gold"), c.p(c.E(6, 10.4, 1.3), "clay"), c.d("0,2 1,1 10,1 11,3 0,6 11,6", "bone5"), c.f(c.R(4, 1.4, 8, 2.8), "bone5")),
    fish_supper=lambda c: (c.p(c.E(3.8, 6.6, 3.2, 4.2), "bone", light=.06), c.d("3,5 5,7 3,9", "green3"), herring12(c, 7.8, 6, .19)),
    smallest_squires=lambda c: (c.m("hyrax", "fur", 6, 7.6, .2), c.p(c.P(smooth([(2, 5.4), (3, 1.6), (6, .8), (9, 1.8), (9.6, 5.4)])), "steel", light=.12), c.f(c.R(7, 3.4, 9, 4.4), "steel0"), c.d("5,0 4,0 3,1", "red4")),
    avalanche_weather=lambda c: (slope12(c, "blue"), puff(c, 7.4, 3.6, .8, "white"), c.d("4,8 7,8 6,10 9,9", "bone5")),
    everybody_jump=lambda c: [pix(L := Ic(12), "fur0", ("",) * y + tuple("." * x + r for r in ("N.N.", "NnNn", "NXnXN", ".nnkw", ".n.n"))) and 0 or [c.over(L), c.d(f"{x},{y + 7} {x + 3},{y + 7}", "ember5")] for x, y in ((3, 0), (0, 4), (7, 4))],
    fair_exchange=lambda c: (c.p(c.E(3.4, 3.6, 2.9), "gold", rr=1), c.d("3,3 4,4", "gold0"), herring12(c, 8, 8.6, .16), c.d("7,1 8,1 9,2 9,3 9,4 8,3 10,3", "plum4"), c.d("4,10 3,10 2,9 2,8 1,8 3,8", "plum4")),
    satchel_cousins=lambda c: ([c.p(c.E(x, 3.4, 1.5, 1.9), "fur", light=.1) for x in (3, 9)], [c.f(c.E(x, 3.6, .7, 1), "pink4") for x in (3, 9)], c.p(c.B([(2.6, 6), (3, 3), (9, 3), (9.4, 6)]), "fur", light=.12), c.d("4,4 7,4", "bone0"), c.p(c.R(1, 5.4, 11, 11.4), "red", rr=1.6), c.l([(1.4, 7.6), (10.6, 7.6)], 1, "red0"), c.d("6,8 5,8", "gold5")),
    skating_briefly=lambda c: (c.p(c.E(6, 10, 5.8, 1.8), "ice", light=.1), c.f(c.L([(6, 9), (4, 10.4), (7, 11.4)], 1, curve=False), "blue1"), c.p(c.P([(3, .8), (6.4, .8), (6.6, 4), (10, 5), (10, 7), (3, 7)]), "red", rr=1.4), c.l([(2, 8.4), (10.6, 8.4)], 1, "steel5"), c.d("4,7 8,7", "steel4")),
    lost_property=lambda c: (c.p(c.E(3.4, 3, 2.6), "gold", rr=1), c.d("3,2 4,3", "gold0"), c.m("spoon", None, 8.4, 5, .2, 24), c.p(c.E(4, 9, 2.2), "plum", rr=1), c.d("3,8 4,9", "plum0"), c.d("0,6 11,10 11,1", "bone5")),
)
STA.update(  # --- the Hollow Star
    moth_dust=lambda c: (c.p(c.P(smooth([(1, 10), (1.4, 4), (9, .8)]) + smooth([(9, .8), (10.6, 4), (7, 7.4)]) + smooth([(7, 7.4), (5, 11), (1, 10)])), "violet", light=.35), c.p(c.E(5.4, 5.4, 1.7), "gold", rr=1), c.d("5,5", "plum0"), c.d("8,9 10,8 9,11 11,10 7,11", "ember5")),
    costume_dino=lambda c: (c.p(c.P([(1, 3), (6, .8), (11.2, 4), (11.2, 7), (6, 7), (10, 8.4), (9.4, 10.4), (2, 10.8)]), "green", rr=1, light=.12), c.f(c.P([(6, 7), (11, 7), (10.2, 8.6)]), "bone5"), c.d("5,3 5,4", "bone5"), c.d("6,4", "plum0"), c.d("1,7 2,8 1,9", "bone3"), c.l([(3, 11.4), (3, 9)], 1, "fur3")),
    costume_seal=lambda c: (c.p(c.P(smooth([(1.4, 8), (2, 2.6), (5, 1)]) + smooth([(5, 1), (8.6, 2.4), (9, 8)])), "steel", rr=2), c.p(c.L([(8.6, 3.6), (12, 1.4)], 1.5), "fur"), c.f(c.R(3, 5, 8, 6.2), "steel0"), c.p(c.R(.8, 7.4, 9.6, 9.2), "steel", rr=1, light=.12), c.d("4,10 6,10 5,11", "blue4")),
    costume_hyrax=lambda c: ([(c.p(c.B([(x - 2, 6.4), (x - 2, 2.4), (x, .8), (x + 2, 2.4), (x + 2, 6.4)]), "fur", light=.1), c.f(c.E(x, 4, .9, 1.6), "pink4")) for x in (2.8, 9.2)], c.p(c.arc(6, 10.4, 5, 180, 360, 1.6, ry=4.4), "bone", rr=1), c.d("5,2 5,3", "bone4")),
    costume_ptero=lambda c: ([c.p(c.P([(6 + d * .6, 7), (6 + d * 5.4, 2), (6 + d * 5.4, 7), (6 + d * 3.4, 6.6), (6 + d * 3, 9)]), "ivory", rr=1, light=.1 * d) for d in (-1, 1)], [(c.p(c.E(x, 9.4, 1.9), "gold", rr=1), c.d(f"{int(x)},9", "teal4")) for x in (3.8, 8.2)]),
    costume_mammoth=lambda c: (c.p(c.B([(1, 8), (1.4, 3), (6, .8), (10.6, 3), (11, 8), (9, 7), (6, 5), (3, 7)]), "bone", light=.06), [c.l([(x, 3), (x + d, 8)], 1, "bone2") for x, d in ((3, -1), (5, -.4), (8, 1), (9.4, 1))], [c.p(c.L([(6 + d * 1.6, 7), (6 + d * 2, 10), (6 + d * 4.6, 10)], 1.6, 1), "fur", light=.2) for d in (-1, 1)]),
    follows_you_home=lambda c: (c.f(c.E(6, 6.4, 5.8, 4.8), "ember2", 120), [c.f(c.R(x, 8, x + 1, 11), "stone1") for x in (3, 5, 8)], c.p(c.B([(1.4, 6), (3, 3.4), (6, 3), (8.6, 4), (9, 8), (5.4, 9.4), (2, 8.4)]), "white", light=.2), c.p(c.E(9.6, 5.4, 1.8), "violet"), c.d("10,5", "bone5"), c.star(4.6, 2.2, 2.4, "ember5")),
    crack_of_light=lambda c: (c.p(c.P(smooth([(.6, 6), (6, .8), (11.4, 6)]) + smooth([(11.4, 6), (6, 9.4), (.6, 6)])), "gold", light=.02), c.f(c.P(smooth([(1.4, 6.6), (6, 7), (10.6, 6.6)]) + smooth([(10.6, 6.6), (6, 9), (1.4, 6.6)])), "bone5"), c.d("2,9 4,10 6,11 8,10 10,9", "ember4")),
    does_not_know_its_strength=lambda c: (c.p(c.P(smooth([(.8, 3), (6, .8), (11.4, 2.4)]) + smooth([(11.4, 2.4), (10.4, 5), (8.4, 6.4)]) + smooth([(8.4, 6.4), (7, 9), (5, 9)]) + smooth([(5, 9), (3, 9.4), (.8, 3)])), "gold", light=.08), [c.l(p, 1, "gold2") for p in ([(3, 4), (8, 4.4)], [(3, 6), (7, 6.6)])], c.p(c.L([(4, 9), (6.4, 11.4)], 1.8, 1), "pink", light=.2)),
    risen=lambda c: (c.f(c.E(6, 8, 3.6) & c.R(0, 0, 12, 8), "ember5"), c.f(c.ring(6, 8, 3.8, 3.8, 1) & c.R(0, 0, 12, 8), "ember4"), [c.l([(6 + 4.8 * math.cos(math.radians(a)), 8 + 4.8 * math.sin(math.radians(a))), (6 + 6.6 * math.cos(math.radians(a)), 8 + 6.6 * math.sin(math.radians(a)))], 1.1, "ember4") for a in (-165, -128, -90, -52, -15)], c.f(c.R(0, 8, 12, 9.4), "gold4"), c.f(c.R(2, 10.4, 10, 11.4), "gold3")),
    first_light=lambda c: (c.f(c.P([(6, 0), (12, 0), (9.6, 12), (1, 12)]), "ember5", 110), c.p(c.L([(5, 12), (5.6, 8)], 3), "fur"), c.p(c.E(5.8, 6.4, 2.5, 2.2), "fur", light=.12), [c.p(c.E(x, y, 1), "fur", light=.2) for x, y in ((3.4, 4), (5.8, 3), (8.2, 4))], c.d("5,6 6,6", "pink4"), c.d("10,2 2,2", "bone5")),
    unspent=lambda c: (c.l([(5.6, 11.4), (6, 7)], 1, "fern3"), [c.l([(6, 4.6), (6 + 5 * math.cos(math.radians(a)), 4.6 + 4.2 * math.sin(math.radians(a)))], 1, "white4") for a in range(0, 360, 45)], c.star(6, 4.6, 3.2, "ember4", 5, .5), c.star(6, 4.6, 1.6, "bone5", 5, .5)),
)


# ------------------------------------------------------------------ what the stories leave you with
@r("story_dino")
def _(c):
    c.l([(8, 15.6), (8.6, 10)], 1.3, "fern2"); c.p(c.B([(3, 9), (1.6, 5), (5, 2), (8, 1), (11, 2), (14.4, 5), (13, 9.4), (8, 11.6)]), "fur", light=.22, rr=3); [c.l(p, 1, "bone4") for p in ([(8, 10), (4, 4)], [(8, 10), (8, 3)], [(8, 10), (12, 4)])]; c.p(c.R(5.4, 10, 11, 12.4), "fern", rr=1); c.d("12,12 13,13 2,3 13,2", "fern4")
r("story_seal")(lambda c: (c.p(c.P([(2, 1.4), (14, 2), (13.4, 14.6), (2.6, 14)]), "bone", rr=1.4, light=.12), c.f(c.R(3.6, 3.4, 12.6, 12.6), "ash2"), c.f(c.R(3.6, 3.4, 12.6, 4.4), "ash3"), [c.l(p, 1, "bone5") for p in ([(4, 5), (12, 8)], [(4, 8), (11, 4)], [(6, 4), (9, 9)])], c.d("5,11 6,11 8,11 9,11 11,11", "bone5")))
r("story_hyrax")(lambda c: (c.p(c.P(smooth([(1.2, 6), (3, 12), (8, 14.6)]) + smooth([(8, 14.6), (13, 12), (14.8, 6)])), "fur", light=.12), c.p(c.E(8, 6, 6.9, 2.4), "fur", light=.24), c.f(c.E(8, 6.2, 5.4, 1.5), "fur0"), c.f(c.P([(11, 2), (14, 3), (12, 7)]), "fur0"), c.f(c.L([(5, 8.4), (6.4, 10.6), (5, 13)], 1, curve=False), "fur0"), c.d("4,10 7,10 4,12 7,12", "gold4")))
r("story_ptero")(lambda c: (c.l([(9, 9), (13, 11), (12, 14), (15, 15.4)], 1, "red4"), c.p(c.E(7.4, 7.4, 6.4), "green", rr=2), c.f(c.ring(7.4, 7.4, 4.6, 4.6, 1), "green1"), c.d("6,6 9,6 6,9 9,9", "green0"), c.d("4,3 5,3 3,4", "bone5")))
r("story_mammoth")(lambda c: (c.p(c.P([(2.4, 1.2), (12.6, 1.2), (13.6, 14.8), (3, 14.8)]), "bone", rr=1.4, light=.14), c.f(c.P([(9.6, 1.2), (12.8, 1.2), (13, 4.4)]), "bone2"), [c.l([(4.4, y), (w, y)], 1, "fur2") for y, w in ((3.6, 8), (5.6, 11), (7.6, 9), (9.6, 11), (11.6, 7))], c.f(c.E(10.6, 12.4, 1.7), "blue0"), c.d("12,10 9,14", "blue0")))
@r("keepsake_dino")
def _(c):
    for i in range(14): a = i * math.pi * 2 / 14; x, y = math.cos(a), math.sin(a); c.l([(8 + 5 * x, 8 + 5 * y), (8 + 7.4 * x + y, 8 + 7.4 * y - x)], 1.2, "fern4" if i % 2 else "gold3")
    c.p(c.ring(8, 8, 5.4, 5.4, 2.6), "fern", rr=1.3); [c.d(q, "fern5") for q in ("5,4 4,6", "10,4 12,8", "6,12 9,12")]
r("keepsake_seal")(lambda c: (c.p(c.P([(1, 13), (14.6, 3.4), (15, 13.6)]), "fur", rr=2, light=.14), c.l([(1, 13), (15, 13.6)], 1, "fur1"), c.f(c.B([(8, 11.6), (9, 9), (12, 8.6), (13, 11.6)]), "fur1"), c.f(c.E(9, 8.8, 1.1), "fur1"), c.d("9,10", "fur5"), c.d("14,11 13,12", "fur1")))
r("keepsake_hyrax")(lambda c: (c.p(c.B([(4.6, 15.6), (4, 8), (6, 5.4), (10.4, 5.4), (12, 8), (11.6, 15.6)]), "fur"), [c.p(c.E(x, y, 1.6, 2), "fur", light=.14) for x, y in ((4.8, 4.6), (8.1, 3), (11.4, 4.6))], c.f(c.E(8.2, 7.6, 1.8, 1.3), "clay4"), c.p(c.R(3.6, 10, 12.6, 13), "red", rr=1.2), c.d("5,10 5,11 5,12 8,10 8,11 8,12 11,10 11,11 11,12", "bone5"), c.p(c.L([(12, 11), (15, 14)], 2), "red", light=.2), c.p(c.L([(12, 11), (15, 9)], 1.8), "red", light=.1)))
r("keepsake_ptero")(lambda c: (c.p(c.E(5, 4.6, 3.6, 4.2, -40), "steel", rr=1.6, light=.2), c.f(c.E(5.4, 5, 1.8, 2.2, -40), "steel2"), c.p(c.L([(7.4, 7.4), (12, 12)], 1.7), "steel", light=.2), c.p(c.B([(10.4, 11), (12.4, 10.4), (14.4, 12.8), (13.6, 14.8), (11, 13.4)]), "gold", rr=1), c.d("13,12", "gold0"), c.d("15,15 15,14 14,15", "gold4"), c.d("3,3 4,2", "bone5")))
r("keepsake_mammoth")(lambda c: ([c.p(c.L([(8, 7.6), (8 + s * 2.6, 11), (8 + s * 4.4, 15)], 2.8), "teal", light=.02) for s in (-1, 1)], [c.p(c.B([(8, 7), (8 + s * 3, 2.6), (8 + s * 6.6, 2.4), (8 + s * 7, 6.4), (8 + s * 3.4, 8.6)]) & ~c.E(8 + s * 4.6, 5.4, 1.5, 1.2), "teal", rr=1.4, light=.1) for s in (-1, 1)], c.p(c.R(5.8, 5, 10.2, 9.4), "teal", rr=1.4, light=.2), c.d("7,6 7,7", "teal5"), c.d("4,13 11,13", "bone5")))

