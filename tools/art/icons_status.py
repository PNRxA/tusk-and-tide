# Second half of icons.py (exec'd there): fixes, statuses (12x12) and the rest of the icon families.
r = reg(REL)


@r("honeycomb")
def _(c):
    m = None
    for x, y in ((4.5, 4), (9.5, 4), (2.5, 8), (7, 8), (12, 8), (4.5, 12), (9.5, 12)): q = c.P(star_pts(3, 3, 3, 30, x, y)); m = q if m is None else m | q
    c.p(m | c.L([(12, 9), (12, 13)], 2, 1.6), "gold", rr=1.4, light=.35)
    for x, y in ((4, 3), (9, 3), (6, 7), (11, 7), (1, 7), (4, 11), (9, 11)): c.d(f"{x},{y} {x + 1},{y}", "ember1"); c.d(f"{x},{y + 1} {x + 1},{y + 1}", "ember3")


@r("petrified_egg")
def _(c):
    c.p(c.E(8, 9.4, 5.4, 5.6) | c.E(8, 6.8, 4.2, 5.6), "stone", light=.12); c.d("8,3 7,4 7,5 8,6 9,7 8,8 7,9 7,10 8,11", "ember5"); c.d("6,5 9,6 10,7 8,9 6,10", "ember4"); c.d("5,12 11,5 11,11 5,8", "stone1")


@r("friendship_knot")
def _(c):
    for x, y, k in ((8, 5.4, "red"), (5.4, 10, "blue"), (10.6, 10, "gold")): c.p(c.ring(x, y, 4.2, 4.2, 2), k, rr=1)
    c.p(c.ring(8, 5.4, 4.2, 4.2, 2) & c.R(8, 6, 16, 16), "red", rr=1); c.p(c.ring(5.4, 10, 4.2, 4.2, 2) & c.R(5, 4, 9, 8), "blue", rr=1)


@r("loyalty_card")
def _(c):
    c.p(c.R(1, 3, 15, 13), "bone", rr=1, light=.1); c.f(c.R(1, 3, 15, 5), "red3")
    for i, k in enumerate(("fur2", "fur2", "bone2")): x = 3 + i * 4; c.d(f"{x},7 {x + 1},7 {x},8 {x + 1},8 {x},10 {x + 1},10 {x},11 {x + 1},11", "red2" if i < 2 else "bone2"); c.d(f"{x - 1},7 {x + 2},7", "red2" if i < 2 else "bone4")


@r("endless_scroll")
def _(c):
    c.p(c.R(3.4, 3, 12.6, 13), "bone", rr=1.4, light=.05); [c.p(c.L([(2.4, y), (13.6, y)], 2.6), "clay", rr=1.4) for y in (2.6, 13.4)]
    c.l([(5, 8), (6.4, 6.4), (8, 8), (9.6, 9.6), (11, 8), (9.6, 6.4), (8, 8), (6.4, 9.6), (5, 8)], 1, "blue2")


@r("weighted_dice")
def _(c):
    c.p(c.R(1, 6, 9, 14), "ivory", rr=1.2); c.d("2,8 3,8 2,7 6,8 7,8 4,10 5,10 2,12 6,12 7,12", "stone0") if 0 else c.d("3,8 6,8 3,11 6,11", "stone0"); c.p(c.R(8, 1, 15, 8), "ivory", rr=1.2, light=.1); c.f(c.P([(9.4, 2.6), (13.6, 2.6), (11.5, 6.8)]), "red2")


@r("lifeline")
def _(c):
    c.p(c.ring(7, 9, 6, 5.6, 2), "ember", rr=1); c.p(c.ring(7, 9, 3.6, 3.2, 1.8), "ember", rr=1); c.p(c.L([(10, 5), (12.6, 4), (14, 6)], 1.6) | c.ring(13, 3, 2.4, 2.4, 1.2), "ember", rr=1); c.p(c.R(5, 11, 9, 15), "red", rr=1)


@r("family_portrait")
def _(c):
    c.p(c.R(1, 2, 15, 14), "gold", rr=1.4); c.f(c.R(3, 4, 13, 12), "teal1")
    for x, y, k in ((5, 7, "fur3"), (11, 7, "fur3"), (8, 9, "fur4")): c.f(c.R(x - 2, y - 1, x + 2, 12), k); c.d(f"{x - 2},{y - 2} {x + 1},{y - 2}", k); c.d(f"{x - 1},{y} {x + 1},{y}", "bone0")
    c.d("8,11", "bone5")


# ------------------------------------------------------------------ statuses, 12x12
s_ = reg(STA)
def mo(name, ramp=None, k=.28, x=6, y=6, rot=0, then=None): return lambda c: (c.m(name, ramp, x, y, k, rot), then and then(c))


def flake(c, a, b):
    c.f(c.L([(6, .8), (6, 11.2)], 1.1), a); c.f(c.L([(1.6, 3.4), (10.4, 8.6)], 1.1), a); c.f(c.L([(1.6, 8.6), (10.4, 3.4)], 1.1), a)
    c.d("4,1 7,1 4,10 7,10 1,5 1,6 10,5 10,6 3,2 8,2 3,9 8,9", a); c.d("5,5 6,5 5,6 6,6", b); c.outline_all(tone("blue", 0))


S = dict(
    weary=lambda c: (c.p(c.B([(1, 6), (6, 3), (11, 6), (6, 9.4)]), "stone"), c.f(c.P(smooth([(2.4, 6.4), (6, 6.8), (9.8, 6.4)]) + smooth([(9.8, 6.4), (6, 9), (2.4, 6.4)])), "bone5"), c.d("5,7 6,7", "stone0"), c.d("3,10 8,10", "blue4")),
    might=lambda c: (c.p(c.B([(1.4, 10.6), (1.4, 7), (4, 6), (5, 3), (4, 1.4), (8, 1.2), (8.4, 4.4), (10.6, 7), (9.6, 10.8)]), "red"), c.p(c.E(7.6, 7.4, 2.4), "red", out=False, light=.15), c.d("4,1 6,1 8,1", "bone5"), c.d("5,7 5,8", "red1")),
    exposed=lambda c: (c.p(c.B([(1.6, 2), (6, 1.2), (10.4, 2), (10.4, 6), (6, 11), (1.6, 6)]), "ember", rr=2.4), c.l([(7, 1), (5, 4), (7.4, 6), (5.4, 10)], 1.2, "bone0"), c.d("8,3 3,4", "ember5")),
    brittle=lambda c: (c.m("bone", "ice", 6, 6, .27), c.l([(7.6, 4), (6, 5.6), (7, 6.6), (5, 8.4)], 1.1, "blue1"), c.d("9,9 2,3 10,7", "blue4")),
    venom=lambda c: (c.p(c.P(smooth([(2, 1), (3, 5), (7, 8)]) + smooth([(7, 8), (7.4, 4), (7, 1)])), "ivory"), c.p(c.B([(7.6, 5.4), (9.6, 8.4), (7.6, 11), (5.6, 8.4)]), "green", light=.15)),
    thorns=lambda c: (c.p(c.L([(1, 10), (4, 7), (8, 6), (11, 2)], 2), "green"), [c.p(c.P(p), "green", light=.3) for p in ([(3, 7), (5, 6.6), (3, 2.6)], [(6, 7), (8, 6.4), (8.4, 10.6)], [(8, 5), (9.6, 3.8), (6.6, 1.6)])]),
    regen=lambda c: (c.m("heart", "green", 6, 6.2, .26), c.d("5,4 5,5 6,5 6,6 7,7", "fern5"), c.d("4,3", "bone5")),
    plating=lambda c: [c.p(c.B([(1.4 + i * .3, y - 2), (10.6 - i * .3, y - 2), (9.6 - i * .6, y + 1.4), (6, y + 2.4), (2.4 + i * .6, y + 1.4)]), "gold", rr=1.4) for i, y in ((2, 9), (1, 6), (0, 3))],
    ward=lambda c: (c.m("shell", "violet", 6, 6, .27), c.star(9.6, 2.4, 2, "bone5")),
    dodge=lambda c: (c.m("paw", "ice", 7.4, 6, .2), [c.l([(0.4, y), (3, y)], 1, "blue4") for y in (4.5, 7.5, 10.5)]),
    stunned=lambda c: (c.f(c.ring(6, 7, 5.2, 2.6, 1), "ember2"), c.d("5,1 6,1 4,2 5,2 6,2 7,2 5,3 6,3 4,4 7,4", "ember5"), c.d("1,5 0,6 1,6 2,6 0,8 1,7 2,8", "ember4"), c.d("10,5 9,6 10,6 11,6 9,8 10,7 11,8", "ember4"), c.outline_all(tone("ember", 0))),
    chill=lambda c: flake(c, "blue4", "bone5"), burning=mo("flame", None, .28),
    keep_block=lambda c: (c.p(c.B([(1.6, 1.8), (6, 1.2), (10.4, 1.8), (10.4, 6), (6, 11), (1.6, 6)]), "fur", rr=2), c.f(c.E(6, 7, 2.4, 2.6) | c.R(3.6, 7, 8.4, 8), "stone0"), c.d("5,6 7,6", "ember5")),
    next_block=lambda c: (c.p(c.B([(1, 2), (4.4, 1.2), (8, 2), (8, 6), (4.4, 10.6), (1, 6)]), "blue", rr=2), c.p(c.P([(9, 4), (11.4, 7.4), (9.9, 7.4), (9.9, 11), (8, 11), (8, 7.4), (6.6, 7.4)]), "white")),
    next_energy=lambda c: (c.m("sun", None, 5, 5, .22), c.p(c.P([(9, 4.4), (11.4, 7.6), (9.9, 7.6), (9.9, 11), (8, 11), (8, 7.6), (6.6, 7.6)]), "white")),
    next_draw=lambda c: (c.p(c.R(1, 2, 6, 9), "bone", rr=1), c.p(c.R(3, 1, 8, 8), "ivory", rr=1), c.d("5,3 5,4 5,5", "red3"), c.p(c.P([(9, 4.4), (11.4, 7.6), (9.9, 7.6), (9.9, 11), (8, 11), (8, 7.6), (6.6, 7.6)]), "blue", light=.2)),
    cant_attack=lambda c: (c.p(c.P(smooth([(4, 1), (9.4, 4), (8, 11)]) + smooth([(8, 11), (6, 6.4), (3, 4)])), "stone", light=.3), c.f(c.ring(6, 6, 5.4, 5.4, 1.4), "red3"), c.l([(2.4, 2.4), (9.6, 9.6)], 1.4, "red3")),
    intangible=lambda c: (c.p(c.P(smooth([(1.8, 10.8), (2, 4), (6, 1), (10, 4), (10.4, 10)]) + [(8, 8.6), (6, 10.8), (4, 9)]), "white", light=.2), c.d("4,4 7,4 4,5 7,5", "steel0"), c.d("5,7 6,7", "steel1")),
    fury=lambda c: (c.p(c.B([(2, 6.6), (3, 2), (9, 2), (10, 6.6), (6, 8)]), "red"), c.f(c.E(4, 5, 1.2, 1), "red0"), c.f(c.E(8, 5, 1.2, 1), "red0"), [c.l([(x, 8), (x + dx, 11)], 1.8, "bone5") for x, dx in ((3.6, -1.4), (8.4, 1.4))]),
    bloodrush=lambda c: (c.m("heart", None, 7.2, 6, .23), [c.l([(0.2, y), (w, y)], 1, "red4") for y, w in ((3.5, 2.4), (6.5, 3), (9.5, 4))]),
    riled=lambda c: (c.p(c.P(smooth([(1, 7), (6, 10.6), (11, 6.4)]) + [(11, 5), (6, 6), (1, 3.4)]), "ember"), c.f(c.E(6, 7.6, 1.6), "red0"), c.l([(0.8, 2.4), (6, 4.8), (11.2, 2.8)], 1.6, "red1"), c.d("5,7", "bone5")),
    simmer=lambda c: (c.p(c.B([(1.4, 5.4), (10.6, 5.4), (10, 9.6), (6, 11), (2, 9.6)]), "ash", light=.2), c.f(c.E(6, 5.4, 4.4, 1.3), "red3"), c.d("4,3 7,2 8,4", "red4"), c.d("5,1", "ember4"), c.d("0,5 11,5", "ash4")),
    bone_crusher=mo("bite", "bone", .25), proud_parent=lambda c: (c.m("hatchling", None, 5, 5.6, .24), c.p(c.E(9.4, 9, 2), "gold"), c.d("9,9", "red3")),
    brooding=lambda c: (c.p(c.E(6, 5, 3, 3.8), "bone"), c.d("5,4 7,6", "fern3"), c.p(c.B([(1, 7.6), (6, 8.6), (11, 7.6), (9.4, 11), (2.6, 11)]), "fur", rr=1.4), c.d("3,9 6,10 8,9", "fur4")),
    red_mist=lambda c: (c.m("spiral", "red", 6, 6, .27)), grievance=lambda c: (c.m("tooth", "clay", 6, 6, .27), c.l([(6, 1), (5, 4), (7, 6), (5.6, 8)], 1, "red0"), c.d("9,9 9,10", "red3")),
    patient_predator=lambda c: (c.p(c.E(6, 6, 4.4, 3), "ember", light=.3), c.l([(6, 3.6), (6, 8.4)], 1.3, "stone0"), [c.l(p, 1.5, "fern2") for p in ([(0.6, 11), (2, 7), (5, 9.4)], [(11.4, 11), (10, 7), (7, 9.6)], [(1, 1), (3, 4)], [(11, 1), (9, 4)])], c.d("2,8 9,8 3,10 8,10", "fern4")),
    fossilised=lambda c: (c.p(c.E(6, 6, 5), "stone", light=.12), c.f(c.L([(6, 6), (7.4, 5.6), (7, 8), (4.4, 7.4), (4.6, 4), (8, 3.4), (9.4, 6.6)], 1), "stone1")),
    dynasty=lambda c: (c.p(c.E(6, 7.8, 3.2, 3.6), "gold", light=.1), c.p(c.P([(2.6, 5), (2.4, 1.4), (4.4, 2.8), (6, .8), (7.6, 2.8), (9.6, 1.4), (9.4, 5)]), "red", rr=1)),
    big_shadow=lambda c: (c.f(m := c.P([(1, 11), (3, 7), (3.4, 3), (6, 1), (10, 1.6), (11, 4), (8, 5), (10, 6), (7, 6.6), (7.6, 11)]), "night2"), c.o(m, "night4"), c.d("7,3", "ember4")),
    asleep=lambda c: (c.p(c.B([(1, 7.4), (6, 4.4), (10, 7.4), (6, 10.4)]), "blue"), c.l([(2.4, 7.6), (5.6, 9), (8.8, 7.6)], 1, "blue0"), c.d("7,0 8,0 9,0 8,1 7,2 8,2 9,2", "bone5")),
    blood_scent=mo("drop", "red", .27), pack_bond=mo("paw", "gold", .23), amber_shell=mo("amber", None, .27), footing=mo("horn", None, .24, 6, 5.6), submerged=mo("wave", "teal", .24),
    table_manners=lambda c: (c.p(c.L([(8.6, 3.4), (3, 9)], 1.7), "white"), [c.l([(x, y), (x + 2.4, y - 2.4)], 1, "steel5") for x, y in ((6.6, 3.4), (7.8, 4.4), (8.8, 5.4))], c.outline_all(tone("steel", 0))),
    deep_roots=lambda c: (c.p(c.L([(6, 1), (6, 6)], 2.8), "fur"), [c.p(c.L(p, 1.7, 1), "fur") for p in ([(6, 5), (3, 7), (1.4, 10.6)], [(6, 5), (6.4, 8), (5.6, 11)], [(6, 5), (9, 7), (10.6, 10.4)])], c.d("4,1 8,1", "fern3")),
    rooted=lambda c: (c.p(c.L([(1, 10.6), (3, 5), (8, 8), (9, 3), (5, 1.6)], 1.8), "green"), c.p(c.E(10, 6, 1.6), "green", light=.3), c.p(c.E(2.4, 2.8, 1.6), "green", light=.3)),
    death_spores=mo("mushroom", "violet", .25), last_frost=lambda c: flake(c, "bone5", "blue3"), flighty=mo("wing", "ice", .24, 6, 6), cub_bond=mo("paw", "red", .23), martyr=lambda c: (c.p(c.E(6, 6.8, 3.7, 4.2), "blue"), c.f(c.R(5.4, 4, 6.8, 10) | c.R(3.6, 5.6, 8.4, 6.9), "bone5")),
    swarm_body=lambda c: [(c.p(c.arc(x, y, 1.8, 150, 350, 1.5), "pink", light=.2), c.d(f"{int(x - 2)},{int(y)}", "bone0")) for x, y in ((4, 3.6), (8.6, 5.4), (4.4, 8.4), (9, 10))],
    proud_guard=mo("shield", "gold", .27), hard_carapace=mo("shell", "bone", .27), cold_egg=lambda c: (c.p(c.E(6, 6.6, 3.8, 4.6), "ice"), c.d("5,6 7,8 6,4", "blue2")),
    flood_guard=mo("arrow_up", "teal", .27), slack_guard=mo("arrow_down", "blue", .27), swallowed=mo("bite", "red", .25), ice_tomb=mo("ice_shard", None, .25, 6, 5.8), hot_skin=lambda c: (c.p(c.B([(3, 11), (3, 7), (6, 5), (9, 7), (9, 11)]), "clay"), c.m("flame", None, 6, 4, .18)),
    severed_nerve=lambda c: (c.p(c.L([(2, 10.6), (3, 6), (8, 7), (9.6, 3), (6.4, 2)], 2.8, 2.4, 1.4), "violet"), c.d("3,8 5,7 8,6", "pink4")),
    serenity=lambda c: [c.p(c.B([(6, 9.6), (6 + dx * .7 - 1.4, 9.6 - L * .6), (6 + dx, 9.6 - L), (6 + dx * .7 + 1.4, 9.6 - L * .6)]), k, light=.2) for dx, L, k in ((-5, 3.6, "pink"), (5, 3.6, "pink"), (-3, 6.4, "white"), (3, 6.4, "white"), (0, 8, "white"))],
    riposte=lambda c: (c.m("sword", None, 6, 6, .25), c.d("1,2 2,1 1,1", "red4"), c.l([(1, 4), (1.4, 1.4), (4, 1)], 1, "red3")),
    core_heat=lambda c: (c.f(motifs.flame_shape(c, 6, 6, .27), "ember4"), c.o(motifs.flame_shape(c, 6, 6, .27), "red2"), c.f(motifs.flame_shape(c, 6, 7.2, .2), "bone5")),
    ash_hex=lambda c: (c.p(c.B([(1, 6), (6, 2.6), (11, 6), (6, 9.4)]), "ash", light=.3), c.f(c.E(6, 6, 1.9), "stone5"), c.d("5,5 6,5 5,6 6,6", "stone0"), c.d("2,10 9,1 10,10", "stone4")), aloft=mo("wing", "gold", .24),
    old_grudge=lambda c: (c.p(c.L([(9.6, 1.6), (6, 5), (2.4, 10.4)], 2.2, 2.6, 1.4), "red"), [c.l([(x - 1.6, y - 1.4), (x + 1.6, y + 1.4)], 1, "bone4") for x, y in ((8.2, 3), (6, 5.6), (4, 8.2))]),
    mantle=lambda c: (c.m("rock", "red", 6, 5.6, .24)), scorched_ground=lambda c: (c.p(c.P([(1, 6), (11, 6), (11, 11), (1, 11)]), "ash", light=.1), c.l([(1, 8), (4, 9), (6, 7), (8, 9.6), (11, 8)], 1.4, "ember3"), c.m("flame", None, 4, 3.6, .15), c.m("flame", None, 8.6, 4, .13)),
    subtraction=lambda c: (c.p(c.E(6, 6, 5), "violet"), c.f(c.R(3, 5, 9, 7), "bone5")), event_horizon=lambda c: (c.f(c.ring(6, 6, 5.4, 3.4, 1.4), "violet3"), c.f(c.E(6, 6, 3.4), "ember4"), c.f(c.E(6, 6, 2.6), "stone0"), c.l([(0.6, 6.5), (11.4, 6.5)], 1, "ember5")),
    falling_star=lambda c: (c.p(c.P([(11.4, .6), (3, 5), (6.6, 8.6)]), "ember", light=.1), c.p(c.P(star_pts(5, 4, 1.9, cx=4.2, cy=7.6)), "gold", light=.15)), starlit=mo("star", None, .27), long_dark=lambda c: (c.f(c.E(6, 6, 4.8) & ~c.E(8.4, 4.6, 3.8), "night2"), c.o(c.E(6, 6, 4.8) & ~c.E(8.4, 4.6, 3.8), "night4"), c.d("8,4 9,6", "night5")),
    colony=lambda c: [(c.p(c.B([(x - 1.9, y + 2.6), (x - 1.8, y - .6), (x, y - 2), (x + 1.8, y - .6), (x + 1.9, y + 2.6)]), "fur", light=.1), c.d(f"{int(x - 1)},{int(y)} {int(x + 1)},{int(y)}", "bone0")) for x, y in ((3.4, 4), (8.6, 4), (6, 8.2))],
    bask=lambda c: (c.p(c.E(6, 6, 3.7), "gold", light=.25), c.d("5,0 6,0 5,11 6,11 0,5 0,6 11,5 11,6 1,1 10,1 1,10 10,10 2,2 9,2 2,9 9,9", "ember4"), c.d("4,5 7,5", "red0"), c.d("4,7 5,8 6,8 7,7", "red0")),
    burly_cousins=lambda c: (c.p(c.B([(3.4, 11), (3, 7), (6, 5.4), (9, 7), (8.6, 11)]), "fur"), c.p(c.L([(3.6, 7), (1.2, 6), (1.8, 2.6)], 2), "ember"), c.p(c.L([(8.4, 7), (10.8, 6), (10.2, 2.6)], 2), "ember"), c.p(c.E(6, 4, 2.4), "fur", light=.1), c.d("5,4 7,4", "bone0"), c.d("6,6", "bone5")),
    marching_orders=lambda c: (c.p(c.E(4.6, 6, 3.6), "fur"), c.d("4,5", "bone0"), c.d("2,2 5,2", "fur3"), c.p(c.R(7, 6, 10.4, 8), "gold", rr=1), c.d("9,3 11,4 11,2 9,1", "bone5")),
    sun_worship=lambda c: (c.m("sun", None, 6, 4, .2), c.p(c.L([(2, 11), (2.6, 7)], 2.6), "fur"), c.p(c.L([(10, 11), (9.4, 7)], 2.6), "fur")),
    solar_engine=lambda c: (c.m("sun", None, 6, 6, .28), c.f(c.P([(7.4, 2), (3.6, 6.6), (5.8, 6.6), (4.8, 10.4), (8.6, 5.4), (6.4, 5.4)]), "bone5"), c.o(c.P([(7.4, 2), (3.6, 6.6), (5.8, 6.6), (4.8, 10.4), (8.6, 5.4), (6.4, 5.4)]), "ember2")),
    warm_fur=lambda c: (c.p(c.P(smooth([(1, 10.6), (3, 4), (3.4, 1.4)]) + [(5, 5), (7, 1), (7.4, 5), (10.4, 2.4), (11, 10.6)]), "ember"), c.d("4,8 6,7 8,8 5,10 8,10", "ember5")),
    crowd_cover=lambda c: (c.p(c.B([(1.4, 1.8), (6, 1), (10.6, 1.8), (10.6, 6), (6, 11), (1.4, 6)]), "blue", rr=1.8), c.d("3,4 4,4 7,4 8,4 3,5 4,5 7,5 8,5 5,7 6,7 5,8 6,8", "fur4"), c.d("3,3 8,3 5,6", "fur3")),
    compost=lambda c: (c.p(c.B([(1, 10.8), (3, 7), (6, 5), (9, 7), (11, 10.8)]), "moss"), c.d("4,8 7,9 6,7", "ember3"), c.d("5,9 8,8", "fern4"), [c.l([(x, 4), (x + .8, 2.6), (x - .4, 1)], 1, "fern5") for x in (3.4, 8.4)]),
    nervous_energy=lambda c: [(c.o(c.E(x, 6, 2.5, 3.6), "stone0"), c.f(c.E(x, 6, 2.5, 3.6), "bone5"), c.d(f"{q},{w} {q + 0},{w + 1}", "stone0"), c.d(f"{int(x)},0 {int(x - 2)},1", "ember4")) for x, q, w in ((3.4, 3, 6), (8.8, 8, 4))],
    wicked_tusks=lambda c: (c.m("tusk", None, 6, 5.4, .24), c.d("3,10 8,10", "fern4"), c.d("3,11 8,11 5,8 7,8", "fern3")), elephant_blood=lambda c: (c.p(c.B([(3, .8), (9, .8), (9, 7), (10.4, 10.8), (1.6, 10.8), (3, 7)]), "steel"), c.d("3,10 5,10 7,10 9,10", "bone5"), c.d("4,4 6,5 5,7", "steel1")),
    long_grudge=lambda c: (c.p(c.B([(1.4, 6), (3, 2), (9, 2), (10.6, 6), (8.4, 10.6), (3.6, 10.6)]), "violet"), c.l([(2.6, 4), (5, 5.4)], 1.2, "violet0"), c.l([(9.4, 4), (7, 5.4)], 1.2, "violet0"), c.d("4,6 7,6", "ember4"), c.d("4,9 5,8 6,8 7,9", "violet0")),
    tooth_collection=lambda c: (c.p(c.R(3, .8, 9, 3), "fur", rr=1), c.o(c.R(2, 3.6, 10, 11), "steel0"), c.f(c.R(2, 3.6, 10, 11), "steel3"), c.d("3,7 4,7 6,6 7,6 8,7 9,7 3,8 6,7 8,8 4,9 5,9 7,9 8,9 4,10 7,10", "bone5"), c.d("3,4 3,5", "bone5")),
    borrowed_tusk=lambda c: (c.p(c.P(smooth([(2, 10.8), (8, 8), (10.6, 1)]) + smooth([(10.6, 1), (5, 3), (2, 10.8)])), "ivory"), c.l([(4.4, 4), (8, 8)], 1.6, "fern3"), c.d("3,3 3,5 4,3", "fern4")),
    wayfinding=mo("scroll", None, .25), stubborn=lambda c: (c.p(c.P([(3.4, .8), (8, .8), (8.4, 5), (3.4, 5)]), "stone", light=.1), c.p(c.P([(3, 5), (8.6, 5), (11, 9.4), (2, 9.4)]), "ash", light=.3), c.l([(0.8, 10.8), (11.4, 10.8)], 1.2, "fern3")),
    held_in_amber=lambda c: (c.p(c.E(6, 6, 5), "ember", light=.15), c.f(c.R(3.4, 3.4, 6.4, 8), "bone4"), c.f(c.R(5.6, 4.2, 8.6, 9), "bone5"), c.d("7,6", "red3")),
    tortoise_patience=lambda c: (c.p(c.E(9.6, 7.4, 1.8), "moss", light=.3), c.p(c.R(2, 8, 4, 11) | c.R(6, 8, 8, 11), "moss", light=.2), c.p(c.P(smooth([(.8, 8.6), (2, 4), (5, 2), (8, 4), (9, 8.6)])), "green"), c.d("3,5 6,5 4,7 7,7", "fern1"), c.d("10,7", "stone0")),
    all_boats_rise=lambda c: (c.p(c.P([(2.4, 5), (9.6, 5), (8, 7.6), (4, 7.6)]), "fur", rr=1), c.p(c.P([(6, .6), (9, 4), (6, 4)]), "ivory", rr=1), c.p(c.P(smooth([(0.6, 9), (3, 7.6), (6, 9), (9, 7.6), (11.4, 9)]) + [(11.4, 11.4), (.6, 11.4)]), "blue", rr=1.6)), night_watch=mo("lantern", None, .27),
    high_tide=lambda c: (c.m("wave", None, 4.6, 6.4, .22), c.p(c.P([(9.4, .8), (11.6, 3.6), (10.2, 3.6), (10.2, 6), (8.6, 6), (8.6, 3.6), (7.2, 3.6)]), "white")),
    low_tide=lambda c: (c.f(c.R(0, 9, 12, 11.6), "ember5"), c.d("1,10 5,11 8,10", "gold3"), c.m("shell", "teal", 4.6, 6, .2), c.p(c.P([(9.4, 6.4), (11.6, 3.6), (10.2, 3.6), (10.2, .8), (8.6, .8), (8.6, 3.6), (7.2, 3.6)]), "white")),
    swell=lambda c: [c.p(c.L([(1.4, y + .6), (3.6, y - .8), (6, y + .8), (8.4, y - .8), (10.6, y + .6)], 1.9), "blue", light=l) for y, l in ((2.6, .3), (6, .1), (9.4, -.1))],
    sea_legs=lambda c: (c.p(c.B([(4, 1), (5.4, 5), (5, 9), (.8, 9), (2.4, 5)]), "teal"), c.p(c.B([(8, 1), (9.6, 5), (11.2, 9), (7, 9), (6.6, 5)]), "teal"), c.l([(0.6, 10.6), (11.4, 10.6)], 1.4, "fur3")),
    black_ice=lambda c: (c.p(c.B([(1, 7), (4, 4), (9, 4), (11, 7), (8, 10), (3, 10)]), "night", rr=2), c.l([(3.4, 7.6), (6.4, 5)], 1.2, "blue4"), c.l([(6.4, 8.6), (8.4, 7)], 1, "blue5"), c.star(9.4, 2.4, 1.8, "blue5")),
    frost_plate=lambda c: (c.p(c.P([(1.4, 2), (4, 1.4), (6, 3), (8, 1.4), (10.6, 2), (9.4, 6), (9, 10.8), (3, 10.8), (2.6, 6)]), "ice", rr=2), c.l([(6, 4), (6, 10)], 1, "blue2"), c.d("4,7 8,7 4,9 8,9", "blue2")),
    bait_ball=lambda c: [(c.f(c.E(x, y, 1.7, 1), k), c.d(f"{int(x + 2 * f)},{int(y)}", k), c.d(f"{int(x - f)},{int(y)}", "steel0")) for x, y, k, f in ((4, 2.5, "steel4", 1), (8, 3.5, "steel5", 1), (3, 5.5, "steel5", -1), (7.5, 6.5, "steel4", 1), (3.6, 8.5, "steel4", 1), (8, 9.5, "steel5", -1))] and c.outline_all(tone("steel", 1)),
    school_spirit=lambda c: (c.l([(1.6, .6), (1.6, 11.4)], 1.4, "fur3"), c.p(c.P([(2.6, 1.4), (11.4, 5), (2.6, 8.6)]), "gold", rr=2), c.f(c.E(5, 5, 1.6, 1), "blue2"), c.d("7,4 7,6", "blue2")),
    poise=lambda c: (c.p(c.E(7, 3, 2.4), "red"), c.p(c.B([(1, 11), (2, 7), (5.4, 5.8), (8.4, 6.6), (7.4, 8.6), (6, 11)]), "steel"), c.d("4,8", "steel0"), c.d("8,6", "steel0")),
    pull_of_the_moon=mo("moon", None, .28), king_tide=lambda c: (c.m("wave", "gold", 6, 7.4, .19), c.p(c.P([(3, 4), (2.6, .8), (4.6, 2.2), (6, .4), (7.4, 2.2), (9.4, .8), (9, 4)]), "red", rr=1)),
    long_winter=lambda c: (c.p(c.B([(0.6, 11), (3, 8), (6, 9.4), (9, 7.6), (11.4, 11)]), "white"), c.m("snowflake", None, 6, 4, .19)), tide_brings=lambda c: (c.p(c.P(smooth([(0.6, 9), (3, 7.6), (6, 9), (9, 7.6), (11.4, 9)]) + [(11.4, 11.4), (.6, 11.4)]), "blue", rr=1.6), c.m("fish", "steel", 6, 4.4, .2)),
    daily_catch=lambda c: (c.m("fish", "steel", 6, 4, .18, 65), c.p(c.P([(1.4, 5.6), (10.6, 5.6), (9.4, 11), (2.6, 11)]), "fur", rr=2), c.l([(2, 8), (10, 8)], 1, "steel3")),
    sea_wall=lambda c: (c.p(c.R(1, 2.4, 11, 8), "stone", rr=1, light=.15), c.l([(1, 5), (11, 5)], 1, "stone0"), c.d("4,3 8,3 6,6 6,5 10,6 3,6", "stone0"), c.p(c.P(smooth([(0.6, 9), (3, 7.6), (6, 9), (9, 7.6), (11.4, 9)]) + [(11.4, 11.4), (.6, 11.4)]), "blue", rr=1.6)),
    rising_tide=lambda c: (c.p(c.P([(1.4, 6), (5.4, 6), (4.6, 8), (2.2, 8)]), "fur", rr=1), c.p(c.P([(6.8, 3.6), (10.8, 3.6), (10, 5.6), (7.6, 5.6)]), "clay", rr=1), c.f(c.R(3, 3, 4, 6), "bone5"), c.f(c.R(8.4, .8, 9.4, 4), "bone5"), c.p(c.P(smooth([(0.6, 9.4), (4, 8.6), (8, 6.6), (11.4, 5.8)]) + [(11.4, 11.4), (.6, 11.4)]), "blue", rr=1.6)),
    hide=lambda c: (c.p(c.B([(1.4, 1.6), (10.6, 1.6), (10.8, 6), (6, 11.2), (1.2, 6)]), "teal", rr=2.4), c.l([(6, 3), (6, 8.4)], 1.2, "teal5"), c.d("3,4 8,4 4,6 7,6", "teal1")),
)
for k_, f_ in S.items(): STA[k_] = f_


# ------------------------------------------------------------------ everything else
def others():
    out = []

    def save(path, c):
        im = c.img() if hasattr(c, "img") else c; p = ASSETS / (path + ".png"); p.parent.mkdir(parents=True, exist_ok=True); im.save(p); out.append((path.split("/")[-1], im))

    def ic(path, f, size=16): c = Ic(size); f(c); save(path, c)
    sword = lambda c, x=8, y=8, k=.38: c.m("sword", None, x, y, k)
    sh = lambda c, x, y, k, R="blue": (c.p(c.B([(x - 5 * k, y - 5 * k), (x, y - 6 * k), (x + 5 * k, y - 5 * k), (x + 5 * k, y), (x, y + 6.4 * k), (x - 5 * k, y)]), R, rr=2), c.l([(x, y - 3.4 * k), (x, y + 3 * k)], 1, "blue5" if R == "blue" else "bone5"))
    up = lambda c, x, y, R="green": c.p(c.P([(x, y - 3.6), (x + 3.4, y), (x + 1.3, y), (x + 1.3, y + 3.4), (x - 1.3, y + 3.4), (x - 1.3, y), (x - 3.4, y)]), R, light=.15)
    dn = lambda c, x, y, R="violet": c.p(c.P([(x, y + 3.6), (x + 3.4, y), (x + 1.3, y), (x + 1.3, y - 3.4), (x - 1.3, y - 3.4), (x - 1.3, y), (x - 3.4, y)]), R, light=.15)
    ic("intents/attack", lambda c: sword(c)); ic("intents/attack_buff", lambda c: (sword(c, 6.6, 8.4, .34), up(c, 12, 11))); ic("intents/attack_debuff", lambda c: (sword(c, 6.6, 8.4, .34), dn(c, 12, 11))); ic("intents/attack_defend", lambda c: (sword(c, 6.6, 7, .34), sh(c, 11, 10.6, .72)))
    ic("intents/defend", lambda c: sh(c, 8, 8, 1.15)); ic("intents/defend_buff", lambda c: (sh(c, 6.4, 7.4, 1), up(c, 12, 11))); ic("intents/buff", lambda c: (c.m("arrow_up", "green", 8, 8.4, .36), c.star(2.6, 4, 2, "ember5"), c.star(13.4, 12.6, 1.8, "ember5")))
    ic("intents/debuff", lambda c: (c.m("arrow_down", "violet", 8, 7.8, .36), c.d("2,12 3,11 13,3 13,5 2,4", "violet4"))); ic("intents/summon", lambda c: (c.f(c.ring(8, 11, 6.6, 3.4, 1.2), "violet4"), c.o(c.E(8, 11, 6.6, 3.4), "violet0"), c.m("egg", "violet", 8, 6.6, .28), c.star(3, 4, 2, "violet5"), c.star(13, 5, 1.6, "violet5")))
    ic("intents/sleep", lambda c: [(c.l([(x, y), (x + w, y), (x, y + w), (x + w, y + w)], 1.5, "blue5") if 0 else (c.f(c.L([(x, y), (x + w, y), (x, y + w), (x + w, y + w)], q, curve=False), "blue5"), c.outline_all(tone("blue", 1)))) for x, y, w, q in ((2.4, 7.6, 5.6, 1.7), (8.6, 3.4, 3.6, 1.3), (12.6, 1.4, 1.8, 1))]); ic("intents/unknown", lambda c: (c.p(c.L([(4.6, 5), (6, 2.6), (9.6, 2.4), (11.2, 5), (8.4, 7.6), (8, 10)], 2.6), "bone", light=.2), c.p(c.E(8, 13.2, 1.5), "bone", light=.2)))
    # map nodes
    def claws(c): [c.p(c.P(smooth([(x + 3, 1.6), (x + 2.6, 8), (x - 1.6, 14.4)]) + smooth([(x - 1.6, 14.4), (x - 1, 7), (x + .6, 2.2)])), "ivory", light=.05) for x in (4, 8, 12)]
    ic("map/combat", claws); ic("map/elite", lambda c: (c.m("skull", None, 8, 8.8, .33), c.p(c.L([(4, 6), (1.8, 4.4), (2, 1)], 2.6, 1.2), "red"), c.p(c.L([(12, 6), (14.2, 4.4), (14, 1)], 2.6, 1.2), "red"), c.d("6,7 10,7", "ember4")))
    ic("map/boss", lambda c: (c.m("skull", "red", 8, 9.4, .32), c.p(c.P([(2.6, 5), (2, .8), (5.4, 3), (8, .4), (10.6, 3), (14, .8), (13.4, 5)]), "gold", rr=1.4))); ic("map/rest", lambda c: (c.p(c.L([(2, 14), (13, 11.4)], 2.2), "fur"), c.p(c.L([(3, 11.4), (14, 14)], 2.2), "fur"), c.m("flame", None, 8, 6.6, .32)))
    ic("map/shop", lambda c: (c.p(c.B([(5.6, 5), (10.4, 5), (14.4, 10.6), (12.4, 14.8), (3.6, 14.8), (1.6, 10.6)]), "fur"), c.p(c.P([(4.4, 1.6), (8, 2.8), (11.6, 1.6), (10, 5.4), (6, 5.4)]), "fur", light=.15), c.l([(5.6, 5.4), (10.4, 5.4)], 1.2, "gold4"), c.p(c.E(8, 10.4, 2.6), "gold", rr=1), c.d("7,10 8,10", "gold2")))
    ic("map/event", lambda c: (c.p(c.L([(4.4, 5), (6, 2.4), (10, 2.4), (11.4, 5), (8.4, 7.8), (8, 10)], 2.8), "gold", light=.15), c.p(c.E(8, 13.4, 1.6), "gold", light=.15))); ic("map/treasure", lambda c: (c.p(c.P(smooth([(1.6, 7.4), (2.4, 3.4), (5, 2)]) + smooth([(11, 2), (13.6, 3.4), (14.4, 7.4)])), "clay", rr=2.4), c.p(c.R(1.6, 7.6, 14.4, 14.4), "clay", rr=2), c.l([(1.6, 7.6), (14.4, 7.6)], 1.2, "gold4"), c.l([(4, 3), (4, 14)], 1.2, "gold3"), c.l([(12, 3), (12, 14)], 1.2, "gold3"), c.p(c.R(6.6, 6.4, 9.4, 10), "gold", rr=1), c.d("7,8 8,8", "gold0")))
    ic("map/blessing", lambda c: (c.p(c.E(13, 9.4, 2), "moss", light=.3), c.p(c.R(3, 10, 5.6, 14) | c.R(8.6, 10, 11.2, 14), "moss", light=.2), c.p(c.P(smooth([(1.4, 11), (2.6, 5.6), (7, 3), (11.4, 5.6), (12.6, 11)])), "green"), c.d("4,7 7,6 10,7 5,9 9,9", "fern1"), c.d("13,9", "stone0"), c.star(7, 1.4, 1.6, "ember5")))
    ic("map/dot", lambda c: c.p(c.E(3, 3, 1.7), "fur"), 6); ic("map/dot_done", lambda c: c.p(c.E(3, 3, 1.7), "ember", light=.2), 6); ic("map/dot_open", lambda c: c.p(c.E(3, 3, 1.7), "bone", light=.3), 6)
    ic("map/ring", lambda c: c.p(c.ring(12, 12, 10.6, 10.6, 2.2), "ember", rr=1.2), 24); ic("map/done", lambda c: (c.p(c.L([(2.6, 8.4), (6.4, 12.4), (13.6, 3.4)], 2.4, curve=False), "green", light=.2)))
    # bosses, 32px medallions
    def medal(name, R, f):
        c = Ic(32); c.p(c.E(16, 16, 14.6), "gold", rr=2.4); c.o(c.E(16, 16, 11.8), "gold0"); c.f(c.E(16, 16, 11.8), R + "1"); c.f(c.E(16, 13.6, 9), R + "2"); f(c); save("map/boss_" + name, c)
    medal("old_crocodile", "moss", lambda c: (c.p(c.B([(5, 15), (9, 9), (14, 9), (18, 13), (29, 14), (29, 18), (8, 20)]), "green"), [motifs.tooth(c, x, 17, 2.4, 3.6) for x in (17, 21, 25)], c.p(c.B([(7, 19), (18, 20), (28, 20.4), (27, 23), (10, 24)]), "green", light=-.15), c.f(c.E(13, 12, 1.8), "ember4"), c.d("13,12 13,11", "bone0"), c.d("27,14", "fern0"), c.d("10,15 13,16 9,18", "fern1")))
    medal("terror_bird", "red", lambda c: (c.p(c.B([(8, 28), (8, 14), (13, 6), (19, 8), (20, 14), (16, 20), (17, 28)]), "violet"), c.p(c.P(smooth([(17, 8), (25, 9), (28, 15), (25.4, 20)]) + smooth([(25.4, 20), (22, 15.6), (17, 15)])), "gold"), c.p(c.P([(12, 8), (6, 2.4), (15, 6)]) | c.P([(10, 10), (3.6, 7), (12, 7)]), "red"), c.f(c.E(16, 11, 2), "bone5"), c.d("16,11 16,10", "bone0"), c.l([(13, 8.4), (18, 9.4)], 1.4, "violet0")))
    medal("bramble_king", "fern", lambda c: (c.p(c.ring(16, 17, 11, 10, 3.6), "green"), [c.p(c.P([(16 + 9 * math.cos(a) - 1.4 * math.sin(a), 17 + 8 * math.sin(a) + 1.4 * math.cos(a)), (16 + 9 * math.cos(a) + 1.4 * math.sin(a), 17 + 8 * math.sin(a) - 1.4 * math.cos(a)), (16 + 14 * math.cos(a), 17 + 13 * math.sin(a))]), "moss", light=.2) for a in [math.radians(q) for q in range(10, 370, 45)]], c.m("skull", None, 16, 17, .46), c.d("13,16 19,16", "fern5"), c.m("crown", None, 16, 7, .24)))
    medal("leviathan", "blue", lambda c: (c.p(c.B([(4, 20), (6, 11), (14, 7), (24, 11), (29, 14), (26, 17), (12, 18)]), "teal"), [motifs.tooth(c, x, 16.6, 2.4, 4) for x in (14, 18, 22, 26)], c.p(c.B([(5, 21), (14, 22), (25, 20), (24, 23.6), (12, 26)]), "teal", light=-.15), c.f(c.E(15, 12, 2), "ember4"), c.d("15,12 15,11", "bone0"), c.p(c.P([(10, 8), (12, 2.6), (15, 7)]), "teal", light=.1)))
    medal("mammoth_queen", "steel", lambda c: (c.p(c.B([(8, 10), (11, 4), (21, 4), (24, 10), (22, 18), (10, 18)]), "fur"), c.p(c.L([(16, 14), (16.6, 21), (15, 27)], 6, 4.4, 3.4), "fur", light=.08), c.p(c.E(6.4, 12, 3, 5), "fur", light=-.1), c.p(c.E(25.6, 12, 3, 5), "fur", light=-.1), c.p(c.L([(11.6, 17), (7.6, 23), (11, 27)], 3, 1.4), "ivory"), c.p(c.L([(20.4, 17), (24.4, 23), (21, 27)], 3, 1.4), "ivory"), c.f(c.E(12.4, 12, 1.4), "blue4"), c.f(c.E(19.6, 12, 1.4), "blue4"), c.p(c.P([(10, 6), (9.6, 1), (13, 3.6), (16, .4), (19, 3.6), (22.4, 1), (22, 6)]), "ice", rr=2)))
    medal("kraken", "night", lambda c: ([c.p(c.L(p, 4, 3, 1.4), "red", light=-.05) for p in ([(12, 18), (5, 20), (4, 26), (8, 27)], [(20, 18), (27, 20), (28, 26), (24, 27)], [(14, 20), (11, 25), (14, 29)], [(18, 20), (21, 25), (18, 29)])], c.p(c.B([(9, 18), (9, 9), (16, 3), (23, 9), (23, 18), (16, 21)]), "red"), c.f(c.E(12.6, 15, 2.3), "ember4"), c.f(c.E(19.4, 15, 2.3), "ember4"), c.l([(12.6, 13.6), (12.6, 16.4)], 1.1, "bone0"), c.l([(19.4, 13.6), (19.4, 16.4)], 1.1, "bone0")))
    medal("tyrant", "red", lambda c: (c.m("roar", "ash", 15.4, 17, .5), c.p(c.P([(8, 9), (7, 3), (11, 6), (14, 2), (17, 6), (21, 3), (20, 9)]), "gold", rr=1.6)))
    medal("volcano_heart", "ash", lambda c: (c.m("heart", "ash", 16, 16.6, .56), c.l([(16, 11), (14, 15), (18, 18), (15.4, 25)], 1.8, "ember4"), c.l([(14, 15), (8, 14)], 1.5, "ember3"), c.l([(18, 18), (24, 14)], 1.5, "ember3"), c.m("flame", None, 16, 6.4, .2)))
    for nm, R, B in (("pterodactyl_twins_a", "violet", "night"), ("pterodactyl_twins_b", "ember", "pink")): medal(nm, B, lambda c: (c.p(c.P(smooth([(16, 12), (9, 5), (2.4, 9), (4, 18)]) + [(9, 14.6), (15, 18)]), R), c.p(c.P(smooth([(16, 12), (23, 5), (29.6, 9), (28, 18)]) + [(23, 14.6), (17, 18)]), R, light=-.05), c.p(c.L([(16, 12), (16, 23)], 5, 2), R), c.p(c.P([(16, 13), (13.4, 17.6), (16, 27), (18.6, 17.6)]), "bone"), c.p(c.P([(14, 13), (18, 13), (16, 4)]), R, light=.2), c.f(c.E(14.4, 16, 1), "red2"), c.f(c.E(17.6, 16, 1), "red2")))
    medal("long_night", "night", lambda c: (c.f(c.ring(16, 15, 10.6, 10.6, 1), "violet4"), c.m("meteor", "night", 15.4, 16.6, .56), c.f(c.E(11, 18, 2.2), "ember5"), c.d("11,18 11,17", "bone0"), c.star(23.6, 22, 2.4, "bone5"), c.star(9, 8, 2, "violet5")))
    # class emblems 24x24
    for nm, R, f in (("dino", "red", lambda c: c.m("claw", "green", 12.4, 12, .42)), ("seal", "blue", lambda c: (c.m("wave", None, 12, 13, .36))), ("hyrax", "gold", lambda c: c.m("sun", None, 12, 12, .44))):
        c = Ic(24); c.p(c.B([(2, 3), (12, 1.4), (22, 3), (22, 13), (12, 23), (2, 13)]), "gold", rr=2); m = c.B([(4, 5), (12, 3.6), (20, 5), (20, 12.4), (12, 20.4), (4, 12.4)]); c.o(m, "gold0"); c.f(m, R + "1"); L = Ic(24); f(L); L.a[~c.down(m)] = 0; c.over(L); save("ui/emblem_" + nm, c)
    # heads 16x16 for party list / chat
    ic("ui/head_dino", lambda c: ([c.p(c.P(p), "red") for p in ([(5, 5), (1, 3), (3.6, 9)], [(4, 9), (.6, 8), (3.4, 12)], [(8, 3), (4.4, .4), (5, 6)])], c.p(c.B([(3, 14.6), (3, 7), (6, 2.6), (11, 3), (15, 7), (14.6, 10), (9, 11.4), (8, 14.6)]), "clay"), c.f(c.E(9, 6, 1.6), "bone5"), c.d("9,5 9,6 10,5 10,6", "bone0"), c.d("8,10 10,10 12,10 14,10", "bone5"), c.d("14,7", "clay0")))
    ic("ui/head_seal", lambda c: (c.p(c.P(smooth([(9, 2.6), (5, .8), (1, 3), (1, 8)]) + [(4, 6), (8, 4)]), "red"), c.p(c.B([(4, 14.6), (3.6, 8), (8, 5), (13, 7), (14.8, 10), (12, 13), (10, 14.8)]), "steel", light=.12), c.p(c.P(smooth([(3, 13), (3, 7), (7, 2.8), (13, 4.4), (14, 7)]) + [(8, 7.4), (6, 13)]), "gold"), c.d("9,9 9,10 10,9", "bone0"), c.d("9,8", "blue4"), c.d("14,9 14,10", "steel0"), c.d("11,11 12,12 11,13", "bone5")))
    ic("ui/head_hyrax", lambda c: (c.p(c.P([(4, 5), (5, .8), (7, 3), (9, .4), (10, 3), (13, 1.6), (12, 6)]), "fur"), c.p(c.B([(2.4, 14.8), (1.8, 8), (5, 3.6), (11, 3.6), (14.4, 8), (14, 12), (9, 14.8)]), "fur"), c.p(c.E(3.6, 5, 2), "fur"), c.d("3,4 3,5", "pink3"), c.f(c.B([(9.4, 10), (12, 8.6), (14.6, 9), (14, 12), (10, 12.6)]), "bone4"), c.f(c.E(9, 7.6, 1.4), "bone0"), c.d("8,6", "bone5"), c.d("13,8 14,8 14,9", "fur0"), c.d("12,12 12,13", "bone5"), c.d("9,4 10,4", "bone3")))
    # emotes: bubble + glyph
    def bub(name, f):
        c = Ic(20); m = c.B([(2, 4), (5, 1.4), (15, 1.4), (18, 4), (18, 11), (15, 14), (5, 14), (2, 11)]) | c.P([(6, 13), (11, 13), (6, 18)]); c.o(m, "stone0"); c.f(m, "bone5"); c.f(m & ~c.B([(2, 3), (5, .4), (15, .4), (17, 3), (17, 10), (15, 13), (5, 13), (2, 10)]), "bone3"); f(c); save("emotes/" + name, c)
    face = lambda c, R="gold": (c.o(c.E(10, 7.6, 4.6), R + "1"), c.f(c.E(10, 7.6, 4.6), R + "4"), c.f(c.E(9, 6.6, 3), R + "5"))
    bub("wave", lambda c: (c.m("paw", None, 10, 7.8, .24, 14), c.l([(15.4, 4), (16.4, 6), (16, 8)], 1, "ember3"), c.l([(4.4, 4), (3.6, 6), (4, 8)], 1, "ember3"))); bub("thanks", lambda c: c.m("heart", None, 10, 7.8, .27)); bub("help", lambda c: (c.p(c.P([(8.6, 2.6), (11.6, 2.6), (11, 9), (9.2, 9)]), "red"), c.p(c.E(10, 11.4, 1.3), "red"))); bub("wow", lambda c: (face(c), c.d("8,6 11,6 8,5 11,5", "bone0"), c.f(c.E(10, 9.8, 1.3, 1.6), "red1")))
    bub("sad", lambda c: (face(c, "blue"), c.d("8,7 11,7", "blue0"), c.d("8,10 9,9 10,9 11,10", "blue0"), c.d("12,8 12,9", "bone5"))); bub("laugh", lambda c: (face(c), c.d("7,7 8,6 9,7 11,7 12,6 13,7", "bone0") if 0 else c.d("7,7 8,6 9,7 10,7 11,6 12,7", "bone0"), c.f(c.P([(7.4, 8.6), (12.6, 8.6), (10, 11.6)]), "red2"))); bub("attack", lambda c: c.m("sword", None, 10, 7.8, .25)); bub("defend", lambda c: sh(c, 10, 7.6, .84))
    # misc markers
    ic("ui/ping", lambda c: (c.p(c.P([(8, 15), (3, 8), (13, 8)]) | c.E(8, 6, 5.2), "ember"), c.f(c.E(8, 6, 2.4), "bone5"), c.f(c.E(8, 6, 1.2), "ember2"))); ic("ui/target", lambda c: [c.p(c.P(p), "red", rr=1.2, light=.1) for p in ([(2, 2), (8, 2), (8, 4.4), (4.4, 4.4), (4.4, 8), (2, 8)], [(22, 2), (16, 2), (16, 4.4), (19.6, 4.4), (19.6, 8), (22, 8)], [(2, 22), (8, 22), (8, 19.6), (4.4, 19.6), (4.4, 16), (2, 16)], [(22, 22), (16, 22), (16, 19.6), (19.6, 19.6), (19.6, 16), (22, 16)])], 24)
    for i, R in enumerate(("ember", "blue", "green", "pink")): ic(f"ui/vote_{i + 1}", lambda c: (c.p(c.P([(6, 11.4), (2.6, 6.4), (9.4, 6.4)]) | c.E(6, 4.6, 3.8), R), c.f(c.E(6, 4.6, 1.6), "bone5")), 12); ic(f"ui/player_{i + 1}", lambda c: c.p(c.E(4, 4, 3), R), 8)
    ic("ui/ready", lambda c: (c.p(c.E(6, 6, 5), "green"), c.l([(3.4, 6), (5.2, 8), (8.6, 3.8)], 1.3, "bone5")) if 0 else (c.p(c.E(6, 6, 5), "green"), c.f(c.L([(3.6, 6), (5.4, 8), (8.4, 4)], 1.4, curve=False), "bone5")), 12); ic("ui/disconnected", lambda c: (c.p(c.E(6, 6, 5), "stone"), c.f(c.L([(3.8, 3.8), (8.2, 8.2)], 1.4), "red4"), c.f(c.L([(8.2, 3.8), (3.8, 8.2)], 1.4), "red4")), 12)
    ic("ui/coin", lambda c: (c.p(c.E(6, 6, 4.8), "gold", rr=1.4), c.d("5,4 6,4 5,5 5,6 6,7 5,8 6,8", "gold1")), 12); ic("ui/hp", lambda c: c.m("heart", None, 6, 6.2, .27), 12); ic("ui/block", lambda c: (c.p(c.B([(2, 2.6), (9, 1.2), (16, 2.6), (16, 9), (9, 17), (2, 9)]), "blue", rr=2.6), c.f(c.B([(4.6, 5), (9, 4), (13.4, 5), (13.2, 8.6), (9, 13.6), (4.8, 8.6)]), "blue2")), 18)
    ic("ui/draw_pile", lambda c: [(c.p(c.R(3 + i, 7 - i * 1.6, 14 + i * .6, 19 - i * 1.6), "night", rr=1.2, light=.1), c.f(c.R(5 + i, 9 - i * 1.6, 12.6 + i * .6, 17 - i * 1.6), "night3")) for i in range(3)] + [c.m("star", None, 10.6, 10, .16)], 20); ic("ui/discard_pile", lambda c: [(c.sub(10, 11, rot=a).__enter__(), c.p(c.R(-5, -7, 5, 7), "bone", rr=1.2), c.f(c.R(-3, -5, 3, 5), k), c.at(0, 0)) for a, k in ((-18, "red2"), (12, "blue2"))], 20); ic("ui/exhaust_pile", lambda c: (c.p(c.R(5, 6, 15, 19), "ash", rr=1.4, light=.1), c.m("flame", None, 10, 8, .36)), 20)
    # keywords 12x12
    ic("keywords/exhaust", lambda c: (c.p(c.R(2, 4, 8, 11), "bone", rr=1), c.m("flame", None, 7.6, 5, .2)), 12); ic("keywords/ethereal", lambda c: S["intangible"](c), 12); ic("keywords/innate", lambda c: (c.p(c.R(3, 3, 9, 11), "bone", rr=1), c.star(6, 4, 3.2, "ember4", 4, .4)), 12); ic("keywords/retain", lambda c: (c.p(c.R(2, 5.4, 10, 11), "gold", rr=1.4), c.p(c.arc(6, 5.4, 2.8, 180, 360, 1.6), "steel"), c.d("5,7 6,7 5,8 6,8", "gold0")), 12); ic("keywords/unplayable", lambda c: (c.p(c.R(3, 1.6, 9, 10.6), "stone", rr=1), c.f(c.ring(6, 6, 5.4, 5.4, 1.4), "red3"), c.f(c.L([(2.4, 2.4), (9.6, 9.6)], 1.4), "red3")), 12)
    ic("keywords/upgrade", lambda c: up(c, 6, 6, "green"), 12); ic("keywords/coop", lambda c: (c.p(c.E(3.6, 4, 2) | c.B([(1, 10.6), (1.6, 7), (5.6, 7), (6, 10.6)]), "blue"), c.p(c.E(8.4, 4, 2) | c.B([(6, 10.6), (6.4, 7), (10.4, 7), (11, 10.6)]), "ember")), 12)
    expansion(ic, medal, save); hilda_ui(ic, medal, save)
    return out
