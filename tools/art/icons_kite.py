# Third part of icons.py (exec'd there): the first expansion. Kite, Bond, the daily board, games nearby.
r = reg(REL)
PLUM0 = tone("plum", 0)


def lens(c, x, y, q=3.6):
    c.p(c.E(x, y, q), "gold", rr=1.4); c.f(c.E(x, y, q - 1.4), "teal3"); c.d(f"{int(x - 1)},{int(y - 1)}", "teal5")


def silver(c, m): c.o(m, "steel0"); c.f(m, "steel4")


r("brass_goggles")(lambda c: (c.p(c.L([(0, 5), (4, 6)], 3), "fur"), c.p(c.L([(16, 5), (12, 6)], 3), "fur", light=-.1), c.p(c.R(6, 6.4, 10, 8.4), "gold", rr=1), lens(c, 4.5, 8.5, 4), lens(c, 11.5, 8.5, 4)))
r("lucky_button")(lambda c: (c.p(c.E(8, 8, 6.8), "gold", rr=2), c.o(c.E(8, 8, 4), "gold2") if 0 else c.f(c.ring(8, 8, 5, 5, 1), "gold2"), c.d("6,6 9,6 6,9 9,9", "gold0"), c.d("5,3 4,4", "bone5"), c.star(13, 3, 2.4, "bone5")))


@r("wind_sock")
def _(c):
    c.p(c.L([(2, 1), (2, 15)], 1.6), "fur"); m = c.P([(3, 2), (9, 3.4), (14.6, 7), (14.4, 10), (8.4, 9.6), (3, 9.4)]); c.p(m, "ember", rr=3)
    for x in (6, 11): c.f(m & c.P([(x, 0), (x + 2.4, 0), (x + 1.6, 14), (x - 1, 14)]), "bone5"); c.f(m & c.P([(x, 7), (x + 2.4, 7), (x + 1.6, 14), (x - 1, 14)]), "bone3")
    c.p(c.E(3.4, 5.7, 1.2, 3.8), "gold", rr=1)


@r("crash_helmet")
def _(c):
    c.p(c.P(smooth([(1.5, 11), (2, 5), (7, 1.6), (12.4, 4), (14, 11)])), "plum"); c.f(c.R(1.6, 6.4, 4, 9), "plum0"); c.l([(7.4, 2.4), (8.4, 10.4)], 1, "plum1"); c.p(c.R(1, 10.4, 15, 12.4), "fur", rr=1); c.p(c.L([(11.4, 12), (10.6, 15)], 1.8), "fur", light=.1); lens(c, 11, 8, 2.8)


r("weather_diary")(lambda c: (c.p(c.P([(3, 2), (13.4, 1.4), (13.4, 13.6), (3, 14.4)]), "blue", rr=2), c.f(c.P([(4, 13.4), (13, 12.6), (13, 13.8), (4, 14.6)]), "bone5"), c.f(c.R(3, 2, 4.4, 14), "blue1"), c.o(c.E(7.4, 8, 1.8) | c.E(9.6, 6.6, 2.2) | c.R(6.4, 7.6, 12, 9.4), "blue1"), c.f(c.E(7.4, 8, 1.8) | c.E(9.6, 6.6, 2.2) | c.R(6.4, 7.6, 12, 9.4), "bone5"), c.d("10,14 10,15", "red3")))


@r("the_good_silver")
def _(c):
    for f in (lambda: c.P([(1.4, 1), (3.4, 1), (9.4, 14), (7.6, 15)]) | c.P([(1, 1), (4.6, 2.4), (6, 7), (3.6, 7.6)]), lambda: c.L([(13, 5), (7, 14.6)], 1.6) | c.E(13, 3.6, 2.4, 3, 28)): silver(c, f())
    silver(c, c.L([(8, 6), (8, 15)], 1.8) | c.R(5.6, 4, 10.4, 6.4) | c.R(5.6, 1, 6.6, 5) | c.R(7.5, 1, 8.5, 5) | c.R(9.4, 1, 10.4, 5)); c.d("12,2 12,3 2,2 3,4", "bone5"); c.d("8,8 8,13", "steel5")
    c.p(c.R(4.6, 9.6, 11.4, 11.6), "plum", rr=1); c.p(c.P([(8, 10.6), (3.4, 8.8), (3.4, 12.6)]) | c.P([(8, 10.6), (12.6, 8.8), (12.6, 12.6)]), "plum", light=.15); c.d("7,10 8,10", "plum5")


r("cloud_on_a_string")(lambda c: (c.l([(8, 9), (6.4, 11.6), (9, 13), (8, 15.6)], 1, "bone4"), puff(c, 8, 6, 1)))


def puff(c, x, y, k, R="white"):
    m = c.R(x - 5 * k, y, x + 5 * k, y + 3 * k) | c.E(x - 4.4 * k, y + .8 * k, 2.4 * k) | c.E(x + 4.6 * k, y + .8 * k, 2.4 * k) | c.E(x - 1 * k, y - 1.6 * k, 3.6 * k) | c.E(x + 2.4 * k, y - .4 * k, 2.8 * k)
    c.p(m, R, rr=2.6, light=.12); return m


LIQ.update(brass="gold", sky="blue", plum="plum")
MARK.update(thermal_soda=lambda c: (c.d("7,7 9,8 8,13 9,14", "bone5"), c.f(c.P([(8, 10), (9.8, 12), (6.2, 12)]), "plum3")), glitter_tonic=lambda c: (c.d("5,8 9,9 11,11 7,12 6,10 9,13", "bone5"), c.star(8, 10, 2, "bone5"), c.d("10,8 5,12", "ember3")),
            bottled_gale=lambda c: (c.l([(4, 11.6), (9, 11.6), (10.4, 10), (9, 9)], 1, "bone5"), c.l([(5, 13.4), (11, 13.4), (12, 12.4)], 1, "bone5")), liquid_confidence=lambda c: c.star(8.4, 10.6, 2.2, "gold4", 5, .5))


# ------------------------------------------------------------------ statuses, 12x12
arrow = lambda c, x, y, s=1, R="white", k=1.: c.p(c.P([(x, y - 3.4 * s * k), (x + 3 * k, y), (x + 1.2 * k, y), (x + 1.2 * k, y + 3 * s * k), (x - 1.2 * k, y + 3 * s * k), (x - 1.2 * k, y), (x - 3 * k, y)]), R, light=.12)
wing12 = lambda c, x=0, y=0, R="plum": (c.p(c.P(smooth([(x + 1, y + 8), (x + 2.4, y + 3), (x + 10.8, y + 1)]) + [(x + 8.6, y + 5), (x + 7.4, y + 4.8), (x + 5.8, y + 7.4), (x + 4.4, y + 6.8), (x + 2.6, y + 9.8)]), "pink", rr=2), c.l([(x + 1.4, y + 8), (x + 2.8, y + 3.6), (x + 10.4, y + 1.4)], 1.5, R + "3"))
gem12 = lambda c, x, y, R="ember": c.star(x, y, 2.4, R + "5", 4, .3)

STA.update(
    altitude=lambda c: (wing12(c, -1, 2.4), arrow(c, 9, 4, 1, "white", .9)),
    gust=lambda c: [(c.o(m, "blue1"), c.f(m, k)) for m, k in ((c.L([(1, 4.4), (7, 4.4), (9, 2.8), (7.4, 1.4), (6, 2.4)], 1.5) | c.L([(1, 7.2), (9, 7.2), (10.8, 8.8), (9, 10.6), (7.6, 9.6)], 1.5) | c.L([(2.4, 9.8), (5, 9.8)], 1.4), "blue5"),)],
    rising_air=lambda c: [(c.o(m, "blue1"), c.f(m, k)) for m, k in ((c.L([(x, 11), (x - 1, 8.6), (x + .8, 6.4), (x, 4)], 1.2) | c.P([(x, y), (x + 2, y + 3), (x - 2, y + 3)]), q) for x, y, q in ((2.6, 2.6, "blue4"), (9.4, 2.6, "blue4"), (6, .6, "bone5")))],
    refuses_to_land=lambda c: (c.p(c.P(smooth([(6, 5), (3, 1.4), (.6, 2)]) + [(1.6, 4.4), (3, 4.4), (5, 7)]) | c.P(smooth([(6, 5), (9, 1.4), (11.4, 2)]) + [(10.4, 4.4), (9, 4.4), (7, 7)]) | c.B([(6, 3), (7.4, 5.4), (6, 8), (4.6, 5.4)]), "plum", light=.12), c.d("5,2", "pink4"), c.d("6,3 7,3", "gold4"), c.l([(1, 10.8), (3.6, 8.6), (6, 10.8), (8.4, 8.6), (11, 10.8)], 1, "bone5")),
    eye_of_the_storm=lambda c: (c.p(c.E(6, 6, 5.2), "steel", rr=2), [c.l(p, 1, "bone5") for p in ([(1.6, 4.4), (4, 1.6), (8, 1.6)], [(10.6, 7.6), (8, 10.4), (4.4, 10.4)])], c.o(c.E(6, 6, 2.7), "teal0"), c.f(c.E(6, 6, 2.7), "teal3"), c.d("5,5 6,5", "teal5"), c.d("6,6", "teal0")),
    weathervane=lambda c: (c.p(c.L([(6, 5), (6, 11)], 1.4), "steel"), c.p(c.R(3, 10.4, 9, 11.4), "steel", rr=1), c.p(c.L([(1.4, 7.6), (10.6, 7.6)], 1.2) | c.P([(9, 5.8), (11.4, 7.6), (9, 9.4)]), "gold", rr=1), c.p(c.P([(1, 1), (5, 2), (7, 2.4), (10.6, 4), (7, 4.4), (7, 6), (4.4, 6), (4, 4)]), "gold", light=.2), c.d("6,3", "gold0")),
    hoarders_nest=lambda c: (c.p(c.E(4, 4.4, 2.2), "white", light=.1), c.p(c.E(8, 4, 2.4), "red"), c.d("7,3 8,4", "red0"), c.p(c.B([(0.8, 6), (6, 7), (11.2, 6), (9.4, 10.6), (2.6, 10.6)]), "gold", light=-.1), c.d("2,7 4,8 7,8 9,7 5,10 8,9", "gold5"), c.d("3,9 6,9 9,9", "gold1"), c.star(6, 1.8, 1.8, "bone5")),
    light_fingers=lambda c: ([c.p(c.L([(6 + d * .5, 1), (6 + d, 4), (6 + d * .8, 6.6)], 2.4, 2, 1), "plum", light=.05) for d in (-4, 0, 4)], c.p(c.E(6, 8.4, 3), "gold", rr=1.2), c.d("6,8 6,9", "gold1"), c.d("2,6 9,6", "bone5")),
    follow_the_glint=lambda c: (wing12(c, -.6, 2.6), c.star(8.8, 3, 3, "ember5", 4, .32), c.star(8.8, 3, 1.4, "bone5")),
    and_again=lambda c: (arrow(c, 3.4, 5.4, -1, "plum", .95), arrow(c, 8.6, 7.6, -1, "plum", .95)),
    above_reproach=lambda c: (puff(c, 6, 8, .86), c.p(c.P([(3, 5.4), (2.6, 1.4), (4.6, 3), (6, .6), (7.4, 3), (9.4, 1.4), (9, 5.4)]), "gold", rr=1), c.d("6,3", "red3")),
    perpetual_breeze=lambda c: (c.l([(5.6, 7), (6.6, 9), (3.4, 9.4), (1.4, 11.4)], 1, "bone5"), c.o(q := c.P([(8, .8), (11, 4.4), (6, 8), (3.6, 3.4)]), "blue0"), c.f(q, "blue3"), c.f(c.P([(8, .8), (7, 3.8), (3.6, 3.4)]), "blue5"), c.f(c.P([(7, 3.8), (11, 4.4), (6, 8)]), "blue2"), c.d("3,9 2,8", "red3")),
    storm_front=lambda c: (puff(c, 6, 4.6, .92, "night"), c.o(q := c.P([(6.8, 5.6), (3.8, 9), (5.6, 9), (4.8, 11.8), (8.4, 8), (6.6, 8)]), "night0"), c.f(q, "ember4"), c.d("5,8 6,7", "ember5")),
    decorated=lambda c: [(c.p(c.P([(x - 1.5, .8), (x + 1.5, .8), (x + 1.5, 5), (x - 1.5, 5)]), k, rr=1), c.p(c.E(x, 7.6, 1.9), "gold", light=.1), c.d(f"{int(x)},7", "bone5")) for x, k in ((2.4, "red"), (9.6, "teal"), (6, "plum"))],
    secret_benefactor=lambda c: (c.p(c.R(1.6, 5, 10.4, 11), "plum", rr=1.4), c.p(c.R(1, 3.8, 11, 6), "plum", rr=1, light=.15), c.f(c.R(5, 3.8, 7, 11), "gold4"), c.f(c.R(6.4, 4, 7, 11), "gold3"), c.p(c.E(4, 2.2, 1.8, 1.2, 25) | c.E(8, 2.2, 1.8, 1.2, -25), "gold", rr=1)),
)



# ------------------------------------------------------------------ the three new regions
def note(c, x, y, k="ember5"): c.o(m := c.E(x, y + 3, 1.5, 1.1) | c.R(x + .7, y - 2, x + 1.7, y + 3) | c.R(x + .7, y - 2, x + 3.4, y - .6), "stone0"); c.f(m, k)
def coin12(c, x, y, q=2.6): c.p(c.E(x, y, q), "gold", rr=1); c.f(c.R(int(x), int(y) - 1, int(x) + 1, int(y) + 1), "gold1")
def shut_eye(c): c.p(c.B([(1, 5.4), (6, 1.8), (11, 5.4), (6, 8.4)]), "pink"); c.l([(1.4, 6), (6, 8.2), (10.6, 6)], 1.3, "pink0"); c.d("2,9 5,10 6,10 9,9", "pink1")


STA.update(
    fair_wind=lambda c: (c.p(c.R(5, .6, 6.4, 10), "fur", rr=1), c.p(c.P(smooth([(6.4, 1), (10.6, 4), (11.2, 8.4)]) + [(6.4, 8.4)]), "blue", light=.35), c.p(c.P([(4.8, 2.4), (4.8, 8.4), (.8, 8.4)]), "white"), c.p(c.P([(1, 9.4), (11, 9.4), (9.4, 11.4), (2.6, 11.4)]), "fur", rr=1)),
    showoff=lambda c: (c.m("eye", "gold", 5.6, 7, .24), c.star(9.6, 2.4, 2.4, "bone5")), watched=lambda c: (c.m("eye", "ember", 6, 6, .25), c.d("5,0 6,0 5,11 6,11", "red3")),
    treasure_chest=lambda c: (c.p(c.P(smooth([(1, 5.4), (2, 2), (4, 1.4)]) + smooth([(8, 1.4), (10, 2), (11, 5.4)])), "fur", rr=2), c.p(c.R(1, 5.6, 11, 10.8), "fur", rr=1.6), c.l([(1, 5.6), (11, 5.6)], 1.2, "gold4"), c.p(c.R(4.8, 4.8, 7.2, 8), "gold", rr=1)),
    loose_change=lambda c: (coin12(c, 3.6, 8), coin12(c, 8.6, 8.6), coin12(c, 6, 3.6)), ripples=lambda c: [c.f(c.ring(6, 6, a, a * .62, 1.1), k) for a, k in ((5.8, "steel2"), (3.8, "steel3"), (1.8, "steel5"))],
    encrusting=lambda c: [(c.p(c.P([(x - w, y), (x - w * .5, y - h), (x + w * .5, y - h), (x + w, y)]), "stone", light=.4), c.f(c.R(x - w * .4, y - h - .3, x + w * .4, y - h + .9), "stone0")) for x, y, w, h in ((3.2, 10.6, 2.6, 5), (8.6, 10.8, 2.8, 7), (5.4, 5, 2, 3.4))],
    three_gulls=lambda c: [(c.o(m := c.L([(x - 2.8, y - .6), (x - 1.4, y - 1.6), (x, y)], 1.2) | c.L([(x, y), (x + 1.4, y - 1.6), (x + 2.8, y - .6)], 1.2), "steel1"), c.f(m, "bone5")) for x, y in ((3.6, 3.6), (8.2, 6.4), (4, 9.6))],
    live_wire=lambda c: (c.m("bolt", "gold", 6, 6, .25), c.d("0,3 1,2 10,8 11,9 1,9 11,2", "blue4")), reed_song=lambda c: ([c.p(c.R(1 + i * 2.6, 1.6, 2.9 + i * 2.6, 10.8 - i * 1.7), "violet", rr=1, light=.05 * (i % 2)) for i in range(4)], c.l([(1, 4), (11, 4)], 1.2, "gold4")),
    roll_up=lambda c: (c.p(c.E(6, 6, 5), "fur"), c.f(c.arc(6, 6, 3.4, -60, 220, 1), "fur1"), c.d("6,6 7,6 7,5", "fur1"), c.d("1,9 4,11 8,11", "violet3")), numb=mo("paw", "blue", .25),
    stinging_bell=lambda c: ([c.l([(x, 6), (x + .8, 8), (x - .6, 11)], 1, "pink4") for x in (3.4, 6, 8.6)], c.p(c.P(smooth([(1, 6.6), (2.4, 2), (6, .8), (9.6, 2), (11, 6.6)])), "pink"), c.d("4,3 7,4", "pink5")),
    salt_crust=lambda c: [(c.o(m := c.P([(x, y - q), (x + q, y - q * .5), (x + q, y + q * .5), (x, y + q), (x - q, y + q * .5), (x - q, y - q * .5)]), "steel0"), c.f(m, "bone5"), c.f(m & c.P([(x, y), (x + q, y - q * .5), (x + q, y + q), (x, y + q)]), "steel3"), c.f(m & c.P([(x, y), (x - q, y - q * .5), (x - q, y + q), (x, y + q)]), "steel4")) for x, y, q in ((3.4, 8, 2.8), (8.6, 8, 2.8), (6, 3.6, 2.8))],
    rotten_teeth=lambda c: (c.m("tooth", "fur", 6, 6, .28), c.f(c.E(7.4, 4.4, 1.4), "fur0")), in_the_jaws=lambda c: (c.m("bite", "fur", 6, 6, .25)), guillotine=lambda c: (c.p(c.P([(1, 1), (11, 1), (11, 4), (1, 7)]), "steel", rr=1.4, light=.1), c.l([(1.4, 6.6), (11, 3.6)], 1, "bone5"), c.p(c.P([(1, 11), (1, 8.8), (4, 9.6), (6, 8), (8, 9.6), (11, 8.8), (11, 11)]), "steel", rr=1.4)), old_hunger=mo("bite", "ivory", .25),
    attack_net=mo("net", "red", .27), skill_net=mo("net", "blue", .27), spring_tide=lambda c: (c.m("wave", "red", 5, 7.4, .21), arrow(c, 9.8, 3.8, .8, "white", .7)), neap_tide=lambda c: (c.m("wave", "green", 5, 7.4, .21), arrow(c, 9.8, 3.4, -.8, "white", .7)),
    undertow=mo("whirlpool", "teal", .23), washed_up=lambda c: (c.m("wave", "white", 4.6, 5, .19), c.p(c.P(star_pts(5, 3.4, 1.5, cx=8.6, cy=8.2)), "ember", light=.1)),
    high_water=lambda c: (c.p(c.R(4.4, .8, 7.6, 11), "bone", rr=1), c.d("5,2 5,4 6,4 5,6", "red3"), c.p(c.P(smooth([(.6, 7), (3, 5.6), (6, 7), (9, 5.6), (11.4, 7)]) + [(11.4, 11.4), (.6, 11.4)]), "blue", rr=1.6)),
    ramparts=lambda c: (c.p(c.P([(2, 11), (2, 5), (1, 4), (1, 1), (3.2, 1), (3.2, 2.6), (4.9, 2.6), (4.9, 1), (7.1, 1), (7.1, 2.6), (8.8, 2.6), (8.8, 1), (11, 1), (11, 4), (10, 5), (10, 11)]), "steel", rr=2), c.f(c.R(5, 7.6, 7, 11.2), "steel0"), c.d("3,6 8,7 4,8", "steel1")),
    pressure=lambda c: (c.p(c.E(6, 6.4, 5), "gold", rr=1.4), c.f(c.E(6, 6.4, 3.4), "bone5"), c.f(c.P([(6, 6.4), (9.4, 4), (9.6, 8)]) & c.E(6, 6.4, 3.4), "red3"), c.l([(6, 6.8), (8.4, 4.8)], 1, "stone0")), dazzled=lambda c: (c.p(c.P(star_pts(8, 5.8, 2.6, -90, 6, 6)), "ember", light=.5), c.f(c.E(6, 6, 2.4), "bone5"), c.d("5,5 7,5 6,6 5,7 7,7", "stone0")),
    insubstantial=lambda c: (c.p(c.P(smooth([(1.6, 11), (2, 4), (6, .8), (10, 4), (10.4, 11)]) + [(8.4, 9.4), (6, 11.2), (3.8, 9.4)]), "teal", light=.15), c.f(c.R(4, 4, 5, 6) | c.R(7, 4, 8, 6), "teal0"), c.d("6,7", "teal0")), tightening=mo("spiral", "gold", .26), drowsy=shut_eye,
    undelivered_letter=lambda c: (c.p(c.R(1, 2.6, 11, 9.8), "blue", rr=1, light=.35), c.l([(1.4, 3), (6, 7), (10.6, 3)], 1, "blue2", ), c.p(c.E(6, 7, 1.5), "red")), momentum=lambda c: ([c.l([(.6, y), (x, y)], 1.1, "steel5") for y, x in ((3, 4), (6, 3), (9, 4))], c.p(c.E(7.6, 6, 3.9), "stone", light=.1), c.f(c.arc(7.6, 6, 2.2, 20, 250, 1), "stone1")),
    grave_feeder=mo("bone", "red", .27), glass_shell=mo("ice_shard", None, .25, 6, 5.8), bone_plates=lambda c: (c.p(c.B([(1.4, 1.8), (6, 1), (10.6, 1.8), (10.6, 6), (6, 11.2), (1.4, 6)]), "bone", rr=2), c.l([(1.6, 4.6), (10.4, 4.6)], 1, "bone1"), c.l([(6, 1.4), (6, 10.6)], 1, "bone1")),
    cue_attack=lambda c: (c.m("claw", "gold", 4.8, 6.4, .22), note(c, 8, 3)), cue_skill=lambda c: (c.p(c.B([(1, 2.6), (4.4, 2), (7.8, 2.6), (7.8, 6), (4.4, 10.8), (1, 6)]), "gold", rr=2), note(c, 8, 3)), crescendo=lambda c: (c.l([(1, 9.4), (11, 7)], 1.1, "gold4"), c.l([(1, 9.4), (11, 11.4)], 1.1, "gold4"), note(c, 3, 3, "gold4"), note(c, 7.4, 2.6)),
    under_water=lambda c: (c.p(c.P(smooth([(.6, 3), (3, 1.6), (6, 3), (9, 1.6), (11.4, 3)]) + [(11.4, 11.4), (.6, 11.4)]), "blue", rr=1.6, light=-.05), [(c.f(c.ring(x, y, q, q, 1), "blue5")) for x, y, q in ((4, 7.6, 2), (8, 5.8, 1.5), (8.4, 9.6, 1.2))]), breath=lambda c: (c.o(c.E(6, 6, 4.8), "blue1"), c.f(c.E(6, 6, 4.8), "blue4"), c.f(c.E(6.6, 6.8, 3.6), "blue3"), c.f(c.E(4, 4, 1.4), "bone5"), c.d("8,8 7,9 9,7", "blue5")),
    air_pocket=mo("bell", "blue", .27), old_salute=mo("flipper", "gold", .24), remembrance=mo("lantern", None, .27), blood_in_the_water=lambda c: (c.p(c.P(smooth([(.6, 8.4), (3, 7), (6, 8.4), (9, 7), (11.4, 8.4)]) + [(11.4, 11.4), (.6, 11.4)]), "blue", rr=1.6), c.m("drop", "red", 6, 4.4, .23), c.d("4,9 5,10 7,9 8,10", "red3")),
)


STA.update(
    spring_tide=mo("wave", "red", .28), neap_tide=mo("wave", "green", .28), disturbed_earth=mo("burrow", "fur", .22), sand_in_everything=mo("whirlwind", "gold", .25), drinking_tar=mo("drop", "ash", .28), sunstruck=mo("sun", "red", .27), withdrawn=mo("skull", None, .29),
    on_credit=lambda c: (c.p(c.E(6, 6, 5), "gold", rr=1.6), c.f(c.R(3, 5, 9, 7), "red2")), last_rites=mo("hourglass", "violet", .28), only_specimen=lambda c: (c.m("bone", "gold", 5.4, 6.6, .25), c.star(9.6, 2.6, 2.4, "bone5")), catalogued=mo("scroll", "fur", .27),
    amber_trap=mo("amber", None, .29), amber_cell=lambda c: (c.m("amber", "red", 6, 6, .29), [c.l([(x, 1.4), (x, 10.6)], 1.1, "stone0") for x in (3.5, 6.5, 9.4)]), cracked_free=lambda c: (c.m("amber", "green", 6, 6, .29), c.l([(7, 0), (5, 4), (8, 7), (5.6, 11.6)], 1.4, "bone5")),
    spare_arms=lambda c: [c.m("bone", "red", x, 6, .2, rot=r) for x, r in ((3.6, -20), (8.4, 70))], four_arms=lambda c: ([c.l([(6, 6), (a, b)], 2.6, "bone0") or c.l([(6, 6), (a, b)], 1.2, "bone4") for a, b in ((1.6, 1.8), (10.4, 1.8), (1.6, 10.2), (10.4, 10.2))], c.p(c.E(6, 6, 2.4), "bone"), c.d("1,0 0,2 11,2 10,0 0,9 1,11 11,9 10,11", "bone5")),
    sleeping_mountain=lambda c: (c.p(c.P([(.6, 11), (4, 4.4), (5.4, 6), (7, 4), (11.4, 11)]), "blue", rr=3, light=-.1), c.l([(3, 9), (5, 9)], 1, "blue0"), c.l([(8, 1), (10.6, 1), (8, 3.6), (10.6, 3.6)], 1, "bone5")), on_its_shoulder=mo("arrow_up", "gold", .28), in_its_shadow=mo("arrow_down", "violet", .28), among_falling_rocks=mo("boulder", "clay", .28),
)


@r("hermits_key")
def _(c): c.p(c.L([(6, 6.6), (12.6, 13.2)], 2.2), "gold", rr=1); c.p(c.L([(9.6, 12.8), (11.6, 10.8)], 1.8) | c.L([(11.6, 14.8), (13.8, 12.6)], 1.8), "gold", rr=1); c.p(c.B([(7, 7.4), (2, 8), (.8, 4), (3, 1), (3.4, 4), (5, 5)]) | c.B([(7, 7.4), (8, 3.4), (6, .8), (3.6, 1), (5.4, 3), (5, 5)]), "red", light=.1); c.d("2,5 3,6", "red5")


r("witchs_almanac")(lambda c: (c.p(c.P([(1, 3), (5.6, 1.6), (10.4, 3.2), (15, 1.8), (15, 12.4), (10.4, 14), (5.6, 12.6), (1, 14)]), "bone", rr=1), c.f(c.P([(5.6, 1.6), (10.4, 3.2), (10.4, 14), (5.6, 12.6)]), "bone3"), [c.l([(1.6, y), (4, y - 1.2), (7, y + .4), (10, y - 1), (14.4, y - .4)], 1.1, k) for y, k in ((6, "blue3"), (8.6, "blue2"), (11.4, "blue2"))], c.d("3,3 4,3 12,4 13,4", "fur1"), c.f(c.P([(1, 14), (4.6, 13), (1, 10.6)]), "teal2")))
r("grandfathers_medal")(lambda c: (c.p(c.P([(3, .6), (13, .6), (10, 8), (6, 8)]), "teal", rr=2), c.f(c.R(7.4, .6, 8.8, 8), "teal5"), c.p(c.P(star_pts(8, 5.4, 4.2, -90, 8, 10.6)), "steel", rr=1.6, light=-.05), c.f(c.E(8, 10.6, 2.6), "steel2"), c.p(c.P([(6.4, 12), (6.2, 9), (7.4, 10), (8, 8.6), (8.8, 10), (10, 9), (9.8, 12)]), "white", out=False), c.d("4,12 5,13 11,12", "teal2")))
r("borrowed_breath")(lambda c: (c.p(c.R(3.6, 1, 12.4, 3.8), "fur", rr=1.2), c.o(m := c.B([(3, 5), (13, 5), (13.6, 10), (12.4, 14.8), (3.6, 14.8), (2.4, 10)]), "steel0"), c.f(m, "blue1"), c.f(c.R(4, 4, 12, 5), "steel4"), c.f(c.E(8, 9.8, 3.8), "blue4"), c.f(c.E(8.6, 10.4, 2.9), "blue3"), c.f(c.E(6.6, 8.2, 1.3), "bone5"), c.d("3,7 3,8 3,10", "bone5"), c.d("10,12 9,13", "blue5")))
r("numbered_bone")(lambda c: (c.m("bone", None, 6.8, 7, .32), c.l([(9, 5.6), (11, 8), (11.4, 9)], 1, "red3"), c.p(c.P([(11.4, 8.4), (14.6, 10), (14.6, 15), (8.6, 15), (8.6, 10)]), "bone", rr=1, light=.25), c.d("10,12 11,12 13,12 10,13 12,13 13,13", "fur1"), c.d("11,10", "fur0")))
r("noon_glass")(lambda c: (c.m("hourglass", None, 8, 8, .38), c.f(c.E(8, 5, 1.6), "ember4"), c.d("7,4 8,4", "bone5"), c.d("8,2 5,5 10,5", "ember5")))


# the ones that need every pixel placed by hand
PIX = dict(k="pink3", m="pink2", l="pink4", p="plum3", P="plum4", q="plum2", D="plum1", K="plum0", g="gold4", G="gold3", o="gold2", y="gold5", t="teal3", T="teal5", w="bone5", i="bone4", I="bone3", s="steel4", S="steel5", d="steel3", b="blue4", B="blue3", e="ember5", r="red3", R="red2")


def stamp(c, out, rows):
    for y, row in enumerate(rows):
        for x, ch in enumerate(row): ch in PIX and c.d(f"{x},{y}", PIX[ch])
    c.outline_all(tone(out[:-1], int(out[-1])))


STAMPS = dict(
    altitude=("plum0", (".....ww.....", "....wwww....", "...wwwwww...", "P....ww....P", "pP...ww...Pp", "ppPP.ww.PPpp", "pkkpPwwPpkkp", "pkkkpwwpkkkp", ".klk.ww.klk.", ".k.k.ww.k.k.", ".m........m.")),
    gust=("blue1", ("", "......www...", ".....b...w..", ".........w..", ".wwwwwwww...", "", "wwwwwwwwww..", "..........w.", ".bbbbb....w.", "......b.ww..", ".....b......")),
    rising_air=("blue1", (".....ww.....", "....wwww....", "...wwwwww...", ".b...ww...b.", "bbb..ww..bbb", ".b...ww...b.", "..b..ww..b..", ".b..ww..b...", "..b..ww..b..", "....ww......")),
    weathervane=("gold0", (".g..........", ".Ggg..gg....", "..GggggGyy..", "...Ggg......", "...Go.......", "g...dd....g.", "GssssssssgGg", "g...dd....g.", "....dd......", "....dd......", "..ssdddd....")),
    and_again=("plum0", ("..Pp........", "..Pp....Pp..", "..Pp....Pp..", "..Pp....Pp..", "PPpppq..Pp..", ".Pppq.PPpppq", "..pq...Pppq.", "........pq..")),
    above_reproach=("stone0", ("..g..yy..g..", "..gg.gg.gg..", "..ygggggGo..", "..ygGrrGGo..", "..gGGGGGoo..", "....wwww....", "..wwwwwwss..", ".wwwwwwwwsss", "wwwwswwwssss", ".sssssddddd.")),
    perpetual_breeze=("blue0", ("......wbb...", ".....wwbbb..", "....wwwbBBb.", "....wwwBBBBb", ".....bBBBBd.", "......BBBd..", ".......Bd...", "......w.....", "...r.w......", "....wr......", ".rrw........", "..r.........")),
    follow_the_glint=("plum0", ("........e...", "........e...", "......eewee.", "........e...", "..PPPP..e...", ".Ppkkkpp....", ".pkkpkkkpp..", "ppkkpkkpkkp.", "pp.kk.kk.k..", "p...m..m....")),
    three_gulls=("steel1", ("", ".ww.ww......", "w..w..w.....", "", "......ww.ww.", ".....w..w..w", "", ".ww.ww......", "w..w..w.....")),
    attack_net=("red0", ("f..........f", "ffffffffffff", ".r..r..r..r.", ".rrrrrrrrrr.", ".r..r..r..r.", "..r.r..r.r..", "..rrrrrrrr..", "...rr..rr...", "....rrrr....", ".....rr.....")),
    skill_net=("blue0", ("f..........f", "ffffffffffff", ".b..b..b..b.", ".bbbbbbbbbb.", ".b..b..b..b.", "..b.b..b.b..", "..bbbbbbbb..", "...bb..bb...", "....bbbb....", ".....bb.....")),
    cue_attack=("gold0", ("", "..y..y......", "..y..y.wwwww", ".g..g..w...w", ".g..g..w...w", ".g..g..w...w", "g..g..ww..ww", "g..g..ww..ww", "G..G........", "o..o........")),
    cue_skill=("gold0", ("", "", "ggggg..wwwww", "gyyGo..w...w", "gyyGo..w...w", "gyGGo..w...w", ".gGo..ww..ww", "..o...ww..ww")),
    crescendo=("gold0", ("....wwwww...", "....w...w...", "....w...w...", "...ww..ww...", "...ww..ww...", "", "........gggg", "....gggg....", "gggg........", "....gggg....", "........gggg")),
    undertow=("teal0", (" ..tttttt..", " .t......t.", " t..tttt..t", " t.t....t.t", " t.t.tt.t.t", " t.t.t..t.t", " t.t..tt..t", " t..t....t.", " .t..tttt..", " ..t.......")),
    tightening=("gold0", (" ..gggggg..", " .g......g.", " g..gggg..g", " g.g....g.g", " g.g.gg.g.g", " g.g.g..g.g", " g.g..gg..g", " g..g....g.", " .g..gggg..", " ..g.......")),
    ripples=("steel1", ("", "...ssssss...", ".ss......ss.", "s...dddd...s", "s..d....d..s", "s..d.ww.d..s", "s..d....d..s", "s...dddd...s", ".ss......ss.", "...ssssss...")),
    loose_change=("gold0", ("....ggg.....", "...gyGgo....", "...gGggo....", "...gggoo....", "....ooo.....", ".ggg...ggg..", "gyGgo.gyGgo.", "gGggo.gGggo.", "gggoo.gggoo.", ".ooo...ooo..")),
    loose_bones=("bone0", (".i.....i....", "iwi...iIi...", ".iwi.iIi....", "..iwiIi.....", "...iIi......", "..iIiwi.....", ".iIi.iwi....", "iIi...iwi...", ".i.....i....")),
    three_horns=("bone0", (".w....w....w", "wi....w....w", "wi...wi...wi", "wi...wi...wi", "wiI..wiI..wi", ".wiI.wiI.wiI", ".wiiIwiIwiiI", "..wiiiiiiiI.", "...qqqqqqq..")),
    spare_ribs=("teal0", (".....TT.....", ".ttt.TT.ttt.", "t...tTTt...t", "t..t.TT.t..t", "..t.tTTt.t..", ".t.t.TT.t.t.", ".t..tTTt..t.", "..t..TT..t..", ".....TT.....")),
)
for k_, (o_, rows_) in STAMPS.items(): STA[k_] = lambda c, o_=o_, rows_=rows_: stamp(c, o_, rows_)
REL["the_good_silver"] = lambda c: stamp(c, "steel0", (".SS..s.s.s..Ss..", ".SSs.s.s.s.Ssss.", ".SSs.s.s.s.Sdds.", ".SSs.Sssss.Sdds.", ".SSs..Sss..ssss.", ".SSs...s....ss..", ".SSs...s....s...", "..sd...s....s...", ".PPPPPPPPPPPPPP.", ".pppppqpqpppppq.", "..sd...qpq..s...", "..sd..qq.qq.s...", "..Sd..qs..q.s...", "..Sd..SSs..Sss..", "..Sd..SSs..Sss.."))
HEAD = ("", "k...............", "kkk.............", "mlkkk..yggg.....", "mkqkkkygTtgo....", ".mkqkkGgttGo....", ".mkkqkkpGooP....", "..mkkkPPPpppg...", "...mkkPDDDDpygg.", "....mkPpwwKpgggg", ".....qppwwKpGGGG", ".....qppppppooo.", "......qpppp.....", "....iiwwwii.....", "...iiIIIiiI.....", ".....qppp.......")


# ------------------------------------------------------------------ interface
def bond(c, n, x=12, y=10, k=1.):
    """Bond medal, level 0-5: a heart that warms up, gathers beads, then a laurel, then a crown."""
    R = ("stone", "clay", "red", "pink", "ember", "gold")[n]
    if n >= 3:
        for sx in (-1, 1):
            for i, (a, b) in enumerate(((9.6, 3.6), (10.2, -.4), (9, -4.4))[:n - 1 if n < 5 else 3]):
                with c.sub(x + sx * a * .98, y + b, rot=sx * (38 - i * 26)): c.p(c.B([(0, -2.8), (1.5, 0), (0, 2.4), (-1.5, 0)]), "gold" if n == 5 else "green", light=.1)
    c.p(c.B([(x, y - 4), (x + 3, y - 6.6), (x + 7, y - 5), (x + 7.4, y - 1), (x + 4.4, y + 3.4), (x, y + 7), (x - 4.4, y + 3.4), (x - 7.4, y - 1), (x - 7, y - 5), (x - 3, y - 6.6)]), R)
    m = c.L([(x - 7.4, y + .4), (x - 2, y + 1.6), (x + 3, y - 1), (x + 7.4, y - .6)], 2)  # the friendship cord
    if n: c.o(m, R + "0"); c.f(m, "bone5"); [c.f(c.E(x + a, y + b, .9), "teal3") for a, b in ((-4.6, 1.2), (4.4, -.8))]; c.p(c.E(x, y + .4, 1.9), "teal", light=.15)
    else: c.l([(x - .4, y - 4), (x - 1.6, y - 1), (x + 1, y + 1), (x - .6, y + 4)], 1.2, "stone0")
    for i in range(5):
        q = c.E(x - 8 + i * 4, 21, 1.5); c.o(q, "stone0"); c.f(q, "ember4" if i < n else "ash3"); i < n and c.d(f"{int(x - 8.6 + i * 4)},20", "bone5")
    if n == 5: c.p(c.P([(x - 4, 3.8), (x - 4.4, .8), (x - 2, 2), (x, 0), (x + 2, 2), (x + 4.4, .8), (x + 4, 3.8)]), "gold", rr=1, light=.15); c.d(f"{int(x)},3", "red3")


def medallion(c, R, n):
    c.p(c.P([(3, .6), (7, .6), (9.4, 7), (6, 7.6)]), "blue", rr=1.6); c.p(c.P([(13, .6), (9, .6), (6.6, 7), (10, 7.6)]), "red", rr=1.6); c.p(c.E(8, 10.2, 5), R, rr=1.6)
    g = {1: "8,8 7,9 8,9 8,10 8,11 7,12 8,12 9,12", 2: "7,8 8,8 9,9 8,10 7,11 7,12 8,12 9,12", 3: "7,8 8,8 9,8 9,9 8,10 9,11 7,12 8,12"}[n]; c.d(g, R + "0")


def new_bosses(medal):
    def eye(c, x, y, q=1.8, R="a6glow4", k="stone0"): c.o(m := c.E(x, y, q), k); c.f(m, R); c.f(c.R(int(x), int(y) - 1, int(x) + 1, int(y) + 1), k)

    def undertow(c):
        for y, w, h in ((27, 6, 2.4), (23, 8.4, 3), (18, 10, 5), (9, 13, 4)): c.p(c.E(16, y, w, h), "blue", light=.04)
        c.f(c.E(16, 8, 9.4, 2.2), "blue0"); c.f(c.E(16.6, 8.4, 6, 1.2), "night2")
        for x in (4, 8, 12.4, 17, 21.4, 26): c.p(c.P([(x, 9.4 + (1.8 - abs(x - 15.4) * .12)), (x + 3, 9.6 + (1.8 - abs(x - 15.4) * .12)), (x + 1, 13.6 + (1 - abs(x - 15.4) * .1))]), "white", light=.1)
        [eye(c, x, 17) for x in (11.4, 20.6)]; c.l([(8.4, 14), (13.4, 15.6)], 1.4, "bone5"); c.l([(23.6, 14), (18.6, 15.6)], 1.4, "bone5"); c.f(c.E(16, 22.4, 4.6, 1.8), "blue0"); c.d("13,21 15,21 17,21 19,21 14,23 18,23", "bone5")

    def archelon(c):
        c.p(c.B([(12, 29), (11, 19), (9, 14), (14, 9), (22, 11), (24, 17), (22, 29)]), "teal"); c.p(c.B([(12, 28), (13, 25), (20, 24), (24, 28), (18, 30)]), "gold", rr=2)
        c.p(c.P(smooth([(20, 12), (26, 13), (30, 19), (28.4, 23)]) + smooth([(28.4, 23), (24, 20), (18.4, 20)])), "ivory"); c.l([(18.6, 21.4), (24.6, 22.4)], 1.2, "teal0"); eye(c, 19, 15.4, 2, "ember5"); c.l([(15.6, 12.4), (21.6, 13.6)], 1.5, "bone5")
        c.p(c.P(smooth([(4, 11), (9, 3.4), (16, 1.6), (23, 4), (28.4, 12)]) + smooth([(28.4, 12), (17, 8.4), (4, 11)])), "night", light=.15); c.l([(4.6, 11), (16, 8.4), (28, 11.8)], 1.3, "gold4"); c.p(c.E(16.6, 5.8, 1.9), "red", light=.1)

    def king(c):
        c.p(c.B([(5, 29), (6, 17), (10, 11), (22, 11), (26, 17), (27, 29)]), "steel", light=-.12); c.f(c.B([(9, 20), (16, 17), (23, 20), (22, 26), (10, 26)]), "a6far4"); [eye(c, x, 17, 2.2, "a6glow3", "night0") for x in (11, 21)]; c.d("10,16 20,16", "a6glow5")
        c.p(c.B([(10, 22), (13, 19.4), (16, 20.6), (19, 19.4), (22, 22), (19, 25), (16, 24), (13, 25)]), "white", light=-.05); c.f(c.E(16, 20.2, 2, 1.4), "night0"); c.p(c.P([(12.4, 24.6), (14.4, 24.6), (13.2, 30)]), "ivory"); c.p(c.P([(17.6, 24.6), (19.6, 24.6), (18.8, 30)]), "ivory")
        c.p(c.P([(7.4, 12.6), (5.6, 3.6), (11, 7), (16, .8), (21, 7), (26.4, 3.6), (24.6, 12.6)]), "gold", rr=2, light=-.1); c.f(c.R(8, 10.6, 24, 11.8), "gold1"); c.p(c.E(16, 8, 1.9), "teal", light=.2); c.d("10,9 11,9 21,8 22,9 9,11 23,11 6,5", "teal3"); c.p(c.E(23.4, 11.6, 1.6), "bone", light=.1)

    def shark(c):
        c.p(c.P(smooth([(13, 10), (15, 4), (20, .6)]) + [(20.4, 9)]), "white", light=-.05); c.p(c.P(smooth([(1.6, 15), (9, 8.6), (19, 7), (27, 12), (30.4, 17)]) + smooth([(30.4, 17), (24, 17), (14, 19), (10, 26), (2.6, 27)])), "white", light=.04)
        c.f(c.P([(13, 19), (28, 17.4), (25, 24), (14, 26)]), "red1"); c.p(c.P(smooth([(8, 25), (15, 25.6), (26, 22.4)]) + smooth([(26, 22.4), (21, 28.4), (11, 30), (5, 28.4)])), "white", light=-.15); [motifs.tooth(c, x, 18.6 - (x - 14) * .1, 2.8, 4.4) for x in (15, 18.4, 21.8, 25.2)]; [motifs.tooth(c, x, 25 - (x - 16) * .22, 2.4, -3.2) for x in (16.6, 20, 23.4)]
        eye(c, 18.4, 12.4, 1.9, "a6glow3"); [c.l([(x, 16), (x - 1, 21)], 1.1, "steel2") for x in (5, 7.6, 10.2)]; c.l([(23, 11), (25.4, 14)], 1, "steel1")

    def fossil(c, horns, R):
        c.p(c.B([(10, 26), (10, 22), (20, 21.6), (27, 21.4), (26, 24.4), (16, 27)]), "bone", light=-.2)
        c.p(c.B([(7, 18), (8, 10), (14, 7), (20, 10), (27, 13), (28.6, 17), (26, 19.6), (12, 21)]), "bone"); c.f(c.B([(11.4, 14.6), (13.4, 11.4), (17, 12.4), (16.6, 16), (13, 17)]), "bone0"); c.d("14,14 15,14 14,13 15,13", R + "4"); c.d("14,13", R + "5"); c.f(c.E(24, 14.6, 1.7, 1.2, 20), "bone0")
        [motifs.tooth(c, x, 19.2 - (x - 14) * .06, 2.2, 3) for x in (15, 18, 21, 24)]
        if horns: c.p(c.P(smooth([(5.6, 12), (9, 5.4), (16, 4.4), (21, 9.6)]) + smooth([(21, 9.6), (13, 9.6), (5.6, 14)])), "red", rr=3); c.p(c.P([(6, 12), (1.6, 10), (3, 16)]) | c.P([(6, 13), (4.6, 19), (8, 16)]), "red", light=-.1); c.d("10,8 14,6 17,8", "bone5"); c.p(c.P([(22.4, 11.6), (27.8, 4.4), (27, 13.4)]), "ivory")
        else: c.p(c.P(smooth([(5, 6), (1, 2.6), (2.4, .4)]) + smooth([(2.4, .4), (8, 2), (10, 7)])), "ember"); c.p(c.P(smooth([(3.6, 11), (7, 5), (14, 3.6), (20, 6), (24, 11.6)]) + smooth([(24, 11.6), (14, 9), (3.6, 11)])), "blue"); c.l([(4.4, 11), (14, 8.8), (23.4, 11.4)], 1.3, "gold4"); c.d("13,6 14,6 13,7 14,7", "bone5")

    def titan(c):
        c.f(c.E(22, 9, 5), "ember4"); c.f(c.E(22, 9, 3.6), "ember5"); m = c.P([(2, 30), (4, 18), (8, 9), (14, 5), (20, 7), (28, 13), (29, 18), (25, 21), (17, 20), (15, 30)]); c.o(m, "clay0"); c.f(m, "clay3")
        for p, k in (([(8, 9), (14, 5), (20, 7), (15, 12), (9, 13)], "clay5"), ([(20, 7), (28, 13), (22, 14), (15, 12)], "clay4"), ([(4, 18), (8, 9), (9, 13), (8, 22), (3, 26)], "clay4"), ([(28, 13), (29, 18), (25, 21), (17, 20), (22, 14)], "clay2"), ([(17, 20), (15, 30), (10, 30), (11, 20), (15, 16)], "clay2")): c.f(c.P(p) & m, k)
        c.l([(8, 22), (11, 25), (9, 30)], 1, "clay1"); c.l([(9, 13), (12, 17), (11, 20)], 1, "clay1"); c.l([(18, 18), (28, 17)], 1.2, "clay0"); c.o(e := c.P([(15, 12.4), (19.4, 13.4), (18, 16), (15, 15)]), "clay0"); c.f(e, "ember5"); c.d("17,13 17,14", "clay0"); c.p(c.B([(6, 9), (12, 3.6), (17, 5), (12, 7.6), (7, 12)]), "moss", rr=2, light=.1)

    for n, R, f in (("the_undertow", "teal", undertow), ("admiral_archelon", "steel", archelon), ("king_of_the_deep", "a6sky", king), ("the_pale_shark", "night", shark), ("the_skeleton_crew_a", "clay", lambda c: fossil(c, 0, "ember")), ("the_skeleton_crew_b", "teal", lambda c: fossil(c, 1, "teal")), ("sandstone_titan", "violet", titan)): medal(n, R, f)


def expansion(ic, medal, save):
    new_bosses(medal)
    c = Ic(24); c.p(c.B([(2, 3), (12, 1.4), (22, 3), (22, 13), (12, 23), (2, 13)]), "gold", rr=2); m = c.B([(4, 5), (12, 3.6), (20, 5), (20, 12.4), (12, 20.4), (4, 12.4)]); c.o(m, "gold0"); c.f(m, "night2"); L = Ic(24)
    with L.sub(11.4, 12.8, .38): motifs.kite_head(L)
    L.a[~nd.binary_dilation(c.down(m))] = 0; c.over(L); save("ui/emblem_ptero", c)
    ic("ui/head_ptero", lambda c: stamp(c, "plum0", HEAD))
    for n in range(6): c = Ic(24); bond(c, n); save(f"ui/bond_{n}", c)
    ic("ui/bond", lambda c: (c.p(c.B([(8, 5), (10.6, 2.4), (14, 3.4), (14.6, 7), (12, 11), (8, 14.6), (4, 11), (1.4, 7), (2, 3.4), (5.4, 2.4)]), "pink"), c.o(q := c.L([(1.4, 8.4), (6, 9.4), (10.4, 7), (14.6, 7.4)], 1.8), "pink0"), c.f(q, "bone5"), c.p(c.E(8, 8.4, 1.8), "teal", light=.15)))
    c = Ic(24, 12); c.p(c.P([(2, .8), (22, .8), (23.4, 6), (22, 11.2), (2, 11.2), (.6, 6)]), "gold", rr=2, light=-.05); q = c.R(3, 3, 21, 9); c.o(q, "gold0"); c.f(q, "plum0"); c.f(c.R(3, 3, 21, 4), "stone0"); save("ui/bond_bar", c)
    c = Ic(4, 6)
    for y, k in enumerate(("pink5", "pink4", "pink3", "pink3", "pink2", "plum2")): c.f(c.R(0, y, 4, y + 1), k)
    save("ui/bar_fill_bond", c)
    ic("ui/bond_notch_off", lambda c: (c.p(c.P([(6, .8), (11, 6), (6, 11.2), (1, 6)]), "ash", light=.1), c.f(c.P([(6, 3.4), (8.6, 6), (6, 8.6), (3.4, 6)]), "stone0")), 12)
    ic("ui/bond_notch_on", lambda c: (c.p(c.P([(6, .8), (11, 6), (6, 11.2), (1, 6)]), "gold", light=.1), c.p(c.P([(6, 3.2), (8.8, 6), (6, 8.8), (3.2, 6)]), "pink", light=.1, out=False), c.d("5,5", "bone5")), 12)
    body = lambda c: (c.p(rr_(c, 2.4, 7, 13.6, 14.8, 1.6), "gold", rr=2), c.f(c.E(8, 10, 1.5) | c.P([(7.4, 10), (8.6, 10), (9, 13), (7, 13)]), "gold0"))
    ic("ui/lock", lambda c: (c.p(c.arc(8, 5.4, 3.6, 180, 360, 2) | c.R(3.4, 5, 5.4, 8) | c.R(10.6, 5, 12.6, 8), "steel", rr=1), body(c))); ic("ui/lock_open", lambda c: (c.p(c.arc(10.4, 4.4, 3.4, 180, 360, 2) | c.R(6, 4, 8, 8) | c.R(12.8, 4, 14.8, 6), "steel", rr=1), body(c)))
    ic("ui/lock_small", lambda c: (c.p(c.arc(5, 3.6, 2, 180, 360, 1.4) | c.R(2.3, 3.4, 3.7, 5) | c.R(6.3, 3.4, 7.7, 5), "steel", rr=1), c.p(c.R(1.4, 4.8, 8.6, 9), "gold", rr=1.4), c.d("5,6 5,7 4,6 4,7", "gold0")), 10)
    ic("ui/leader_crown", lambda c: c.m("crown", None, 8, 8.8, .36)); [ic(f"ui/medal_{n}", lambda c: medallion(c, R, n)) for n, R in ((1, "gold"), (2, "white"), (3, "clay"))]
    ic("ui/leaderboard", lambda c: (c.p(c.R(1, 10, 5.6, 15), "clay", rr=1.4), c.p(c.R(10.4, 8.6, 15, 15), "steel", rr=1.4), c.p(c.R(5.4, 6.4, 10.6, 15), "gold", rr=1.4), c.p(c.P(star_pts(5, 3.2, 1.5, cx=8, cy=3)), "ember", light=.2), c.d("8,9 7,10 8,10 8,11 8,12", "gold0")))

    def lan(c):  # a burrow with its light on, calling out
        c.p(c.P(smooth([(1, 15), (2.4, 10.6), (8, 7.6), (13.6, 10.6), (15, 15)])), "moss", light=.1); m = c.P(smooth([(5.6, 15), (5.8, 12), (8, 10.4), (10.2, 12), (10.4, 15)])); c.o(m, "moss0"); c.f(m, "ember4"); c.d("7,12 7,13 8,13", "ember5")
        q = c.arc(8, 8.4, 3.6, 218, 322, 1.4) | c.arc(8, 8.4, 6.8, 218, 322, 1.4); c.o(q, "blue0"); c.f(q, "blue5")
    ic("ui/nearby", lan)


def rr_(c, x0, y0, x1, y1, r): return c.P([(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r), (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)])
