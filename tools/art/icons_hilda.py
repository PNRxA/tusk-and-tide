# Fourth part of icons.py (exec'd there): the third wave. Hilda, ways to play, modifiers, tolls, loadouts, councils, stories.
INK_ = dict(PIX, n="russet3", N="russet4", f="russet5", u="russet2", U="russet1", v="teal4", V="teal2", z="teal1", X="bone0")
HILDA = ("......ww........", ".....wwwi.......", "....vvttt.......", "...vvtttVt......", "...wwwwwwwi.....", "..tVtVtVtVt.....", "..NfNfnfnnnu....", ".NNuNffnnnnnu...", ".NnuNfwXnnnnu...", ".NnuNnXXnnnnu...", ".unUnnkknnnnnu..", "..uunnnnwinnnu.w", "...uUnnuwwinnuwi", ".....rgr.iwwwwi.", ".....gGG...unnu.", "....gGGGo...uu..")


def pix(c, out, rows):
    """stamp() with Hilda's colours; '.' is clear."""
    for y, row in enumerate(rows):
        for x, ch in enumerate(row): ch in INK_ and c.d(f"{x},{y}", INK_[ch])
    c.outline_all(tone(out[:-1], int(out[-1])))


MOD, LOAD = {}, {}


def emblem(save, name, back, f):
    c = Ic(24); c.p(c.B([(2, 3), (12, 1.4), (22, 3), (22, 13), (12, 23), (2, 13)]), "gold", rr=2); m = c.B([(4, 5), (12, 3.6), (20, 5), (20, 12.4), (12, 20.4), (4, 12.4)]); c.o(m, "gold0"); c.f(m, back); L = Ic(24); f(L); L.a[~nd.binary_dilation(c.down(m))] = 0; c.over(L); save("ui/emblem_" + name, c)


# ------------------------------------------------------------------ ways to play
PAW = ("..g.g..", "g.g.g.g", "g.....g", "..ggg..", ".gyggG.", ".ggGGo.", "..G.o..")


def two_paws(c, x=1, y=2):  # one of yours, one of mine
    for dx, dy, m in ((7, 4, dict(g="t", y="T", G="t", o="V")), (0, 0, {})):
        L = Ic(c.w, c.h); pix(L, "stone0", ("",) * (y + dy) + tuple("." * (x + dx) + "".join(m.get(q, q) for q in r) for r in PAW)); c.over(L)


def mini_paws(c):
    pix(c, "stone0", ("", ".g.g.g......", ".g.g.g......", "..ggg.......", "..gGo.t.t.t.", "......t.t.t.", ".......ttt..", ".......tVV.."))


def calendar(c, mark, top="red"):
    c.p(rr_(c, 1.4, 2.4, 14.6, 14.8, 1), "ivory", rr=1); c.f(c.R(1.4, 2.4, 14.6, 5.6), top + "3"); c.f(c.R(1.4, 2.4, 14.6, 3.4), top + "4"); c.d("4,1 4,2 4,3 11,1 11,2 11,3", "steel4"); mark(c)


def loadout(c):  # a pack, buckled, with a bedroll on top
    c.p(c.R(2.4, 6.4, 13.6, 14.8), "russet", rr=2.4); c.p(c.R(1.6, 1.6, 14.4, 5), "teal", rr=1.7, light=.06); c.d("2,2 2,3 13,2 13,3", "teal1"); c.f(c.R(4, 1, 5, 6) | c.R(11, 1, 12, 6), "fur1")
    c.p(c.R(2, 6, 14, 9.6), "russet", rr=1.4, light=.22); c.f(c.R(7.4, 8, 8.6, 11), "fur1"); c.d("7,10 8,10 7,11 8,11", "gold4"); c.p(c.R(4.4, 11.8, 11.6, 14.2), "russet", rr=1, light=.12)


def journal(c):
    c.p(c.P([(2.4, 1.6), (13, 1.6), (13, 14.4), (2.4, 14.4)]), "teal", rr=1.6, light=-.08); c.f(c.R(3.4, 12.6, 13, 14), "bone5"); c.d("4,13 6,13 8,13 10,13 12,13", "bone3"); c.f(c.R(2.4, 1.6, 4, 13), "teal1"); c.p(c.E(8.4, 6.6, 2.6), "gold", rr=1); c.d("8,5 8,6 8,7 7,6 9,6", "gold1"); c.f(c.P([(10, 13), (12, 13), (12, 16), (11, 15), (10, 16)]), "red3")


def endless(c):  # the mountain, and the road that comes round again
    c.o(m := c.P([(3.6, 11), (8, 2.6), (12.4, 11)]), "night0"); c.f(m, "violet2"); c.f(c.P([(3.6, 11), (8, 2.6), (8.4, 11)]), "violet3"); c.f(c.P([(6.4, 5.6), (8, 2.6), (9.6, 5.6), (8.2, 6.6)]), "bone5")
    q = c.arc(8, 10.4, 6.6, -20, 200, 1.7, ry=3.6); c.o(q, "ember1"); c.f(q, "ember4"); a = c.P([(0, 9), (4.4, 9.6), (1.8, 5.6)]); c.o(a, "ember1"); c.f(a, "ember5")


def council(c):  # four of us round one table
    for x, y, k in ((8, 3, "russet"), (2.8, 6.4, "ember"), (13.2, 6.4, "blue")): c.p(c.E(x, y, 2.1), k, light=.12)
    c.p(c.E(8, 9.4, 5.6, 3.6), "fur", rr=1.6, light=.12); c.p(c.E(8, 13.4, 2.4, 2.1), "plum", light=.12); c.f(c.E(8, 8.8, 1.5, 1), "ember5")


def vote(c):  # a paw in the air
    c.p(c.B([(5, 15.4), (4.8, 10), (3.4, 7.6), (6, 6.4), (10, 6.4), (12.4, 7.8), (11, 11), (11, 15.4)]), "fur"); [c.p(c.E(x, y, 1.5, 1.9), "fur", light=.1) for x, y in ((3.6, 5), (6.6, 2.9), (9.8, 2.9), (12.6, 5.2))]; c.f(c.E(8, 9.6, 2, 1.6), "clay4"); c.p(c.R(4.4, 12.6, 11.6, 15), "teal", rr=1)


def secret(c):  # a folded note, sealed
    c.p(c.R(1.6, 3.6, 14.4, 13), "bone", rr=1, light=.1); c.f(c.L([(2, 4), (8, 9), (14, 4)], 1.1, curve=False), "bone1"); c.d("3,12 4,11 5,10 12,12 11,11 10,10", "bone2"); c.p(c.E(8, 9, 2.7), "red", rr=1.4, light=.06); c.d("7,8 8,8 8,9 8,10", "red5")


def custom(c):  # three sliders
    for y, x, k in ((3.6, 11, "red"), (8, 5, "teal"), (12.4, 9.4, "gold")): c.o(q := c.R(1.6, y - .8, 14.4, y + .8), "stone0"); c.f(q, "stone4"); c.f(c.R(1.6, y - .8, x, y + .8), k + "4"); c.p(c.E(x, y, 2.3), k, light=.12)


def toll(c):  # a coin with a mountain on it, and a bite taken out
    c.p(c.E(8, 8, 6.8) & ~c.E(14, 3, 3), "gold", rr=1.8); c.f(c.P([(3.6, 11), (7, 5.4), (8.6, 8), (9.6, 6.8), (12, 11)]), "gold1"); c.d("7,6 6,7 7,7", "gold5")


def first_morning(c):  # a bird of dawn, asleep, with the sun already behind its head
    c.f(c.E(16, 16, 11.4), "ember2"); c.f(c.E(17, 14.6, 9.6), "ember3"); c.f(c.E(17.6, 13.6, 7), "ember4")
    for a, L in ((-158, 13), (-136, 14.6), (-114, 14.6), (-92, 13)):  # crest of rays
        with c.sub(13.6, 13.6, rot=a + 90): c.p(c.P(smooth([(-2.4, -4), (-1.8, -L * .7), (0, -L)]) + smooth([(0, -L), (1.8, -L * .7), (2.4, -4)])), "gold", light=.2)
    c.p(c.P(smooth([(4.4, 20), (4, 27), (10, 29.6)]) + smooth([(22, 29), (22.6, 23), (20, 18)])), "pink", light=.04); [c.f(c.arc(x, y, 2.6, 20, 160, 1), "pink2") for x, y in ((9, 23), (14.6, 24.4), (11.4, 26.4), (18, 26.6))]
    c.p(c.B([(5, 16), (7.4, 8.8), (14.6, 6.4), (21, 9.6), (22.4, 15.4), (19, 21), (11.6, 22.8), (6.4, 20.6)]), "pink", light=.1); c.p(c.P(smooth([(20.4, 11.4), (26, 13.4), (28.6, 19.4)]) + smooth([(28.6, 19.4), (24, 18), (19.8, 18.4)])), "gold", light=.1); c.l([(21, 16), (25, 16.4)], 1, "gold1")
    c.f(c.E(12.4, 18.4, 2.4, 1.5), "red4"); c.f(c.L([(12, 13), (14.4, 15.4), (18, 13.4)], 1.3), "plum0"); c.d("12,15 15,16 17,16", "plum0"); c.d("10,9 11,9 9,10", "bone5")


def hilda_ui(ic, medal, save):
    medal("the_first_morning", "pink", first_morning)
    emblem(save, "mammoth", "night2", lambda L: pix(L, "russet0", ("",) * 4 + tuple("...." + r for r in HILDA)))
    ic("ui/head_mammoth", lambda c: pix(c, "russet0", HILDA))
    c = Ic(78, 108); c.p(rr_(c, 54, 17, 73, 32, 3), "gold", rr=1.4); c.f(rr_(c, 55.4, 18.4, 71.6, 30.6, 2), "night1"); two_paws(c, 56, 19); save("cards/frames/duo", c)  # laid over a whole card: covers no name, no text
    ic("ui/duo", lambda c: two_paws(c)); ic("ui/duo_small", lambda c: (two_paws(c, 0, 1) if c.w > 12 else mini_paws(c)), 12)
    ic("ui/loadout", loadout); ic("ui/journal", journal); ic("ui/endless", endless); ic("ui/council", council); ic("ui/vote", vote); ic("ui/secret", secret); ic("ui/custom", custom); ic("ui/toll", toll)
    ic("ui/daily", lambda c: calendar(c, lambda c: c.m("sun", None, 8, 10.4, .2)))
    ic("ui/weekly", lambda c: calendar(c, lambda c: [c.f(c.R(x, y, x + 1.6, y + 2), k) for x, y, k in ((3, 7, "bone2"), (5.6, 7, "bone2"), (8.2, 7, "bone2"), (10.8, 7, "bone2"), (3, 11, "teal3"), (5.6, 11, "teal3"), (8.2, 11, "teal3"), (10.8, 11, "ember3"))], "teal"))
    def climb(c):
        c.o(m := c.P([(1, 14.6), (8.4, 2), (15, 14.6)]), "steel0"); c.f(m, "steel2"); c.f(c.P([(1, 14.6), (8.4, 2), (8, 8), (9.4, 14.6)]), "steel3"); c.f(c.P([(5.6, 6.8), (8.4, 2), (11, 6.8), (9.4, 6), (8, 8), (7, 6.2)]), "bone5"); c.l([(8.4, 3), (8.4, -1)], 1, "fur3"); c.f(c.P([(9, 0), (13, 1.4), (9, 3)]), "red3")
    ic("ui/climb", climb)
    ic("ui/keepsake", lambda c: (c.p(c.arc(8, 5, 4.4, 180, 360, 1.2, ry=4.6), "gold", rr=1), c.p(c.B([(8, 6.4), (11, 4.4), (14, 7), (12.6, 11), (8, 15), (3.4, 11), (2, 7), (5, 4.4)]), "gold", rr=2), c.f(c.B([(8, 8), (10.4, 6.6), (12, 8), (11, 10.6), (8, 13), (5, 10.6), (4, 8), (5.6, 6.6)]), "teal3"), c.d("5,8 6,7 6,8", "teal5")))
    ic("ui/rest_here", lambda c: (c.p(c.P([(1, 14), (8, 3), (15, 14)]), "russet", rr=2.4), c.f(c.P([(5.4, 14), (8, 6.6), (10.6, 14)]), "ember4"), c.f(c.P([(6.8, 14), (8, 10), (9.4, 14)]), "ember5"), c.l([(1, 14.4), (15, 14.4)], 1, "russet0"), c.star(13, 3, 2, "bone5")))
    ic("keywords/duo", lambda c: (two_paws(c, 0, 1) if c.w > 12 else mini_paws(c)), 12)


exec(compile((__import__("pathlib").Path(__file__).with_name("icons_rules.py")).read_text(), "icons_rules.py", "exec")) if (__import__("pathlib").Path(__file__).with_name("icons_rules.py")).exists() else None
