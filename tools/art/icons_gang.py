# Fifth part of icons.py (exec'd there): the faces of the five, 16x16, every pixel by hand. Hat, eyes, and what sticks out in front.
FACES = dict(
    dino=("clay0", dict(o="clay4", O="clay3", y="clay5", q="clay2", r="red3"), (
        "",
        ".....dSSSd......",
        "...dSSnSSnd.....",
        "..dSnSSnSSnd....",
        "..dSSSnSSnSd....",
        "ss.ssSSSSSSss.s.",
        ".sSSSSSSSSSSSs..",
        ".rrOoooooyoO....",
        "..rOkkkooykk....",
        "..OowkkoyywkO...",
        "..OokkboyykbyO..",
        "..qppoooooookoO.",
        "..qqOoooooooooO.",
        "...qwwqwwqwwqwq.",
        "....qiiiiiiiiq..")),
    seal=("steel0", dict(c="clay3", C="clay4", Y="clay5", x="clay2", X="clay1", g="stone2", G="stone3"), (
        "",
        "......YYYYCc....",
        ".GG..YCCCCccx...",
        "G.GG.YYCCcccx...",
        ".G.GgGCYCcccx...",
        "....ggCCCcccX...",
        "...YYYCCCCCCCcc.",
        "....xxxxxxxxxx..",
        "...sSSSSSSSSs...",
        "..sSkkkSSSSkk...",
        "..sSwkkSSSSwk...",
        "..dSkkbSSSSkb...",
        "..dppSSSSkkSS...",
        "..ddsSSiwkwwi...",
        "...ddssiIIiIi...")),
    hyrax=("fur0", dict(f="fur3", F="fur4", E="fur5", q="fur2", r="red3", R="red4"), (
        "",
        ".sSs.sSSSSs.....",
        "sSdSssSsssdd....",
        ".sSs.iwwiiI.....",
        ".....iwRriI.....",
        ".....rrrrrr.....",
        ".ff.sSSSSSsd.f..",
        "fppfFFFFFFFFff..",
        "fpffEEFFFFEEf...",
        ".ffFkkkFFFkkf...",
        "..fFwkkFEEwkf...",
        "..qFkkbEEEkbf...",
        "..qppFFEkkkEi...",
        "..qqFFfiwkwwi...",
        "...qqqfqwqqwq...")),
    ptero=("plum0", dict(m="pink3", M="pink4", P="plum4", p="plum3", q="plum2", l="plum5", g="gold4", G="gold3", o="gold2", y="gold5", t="teal3", T="teal5"), (
        "M......w........",
        "GMm...wwi.......",
        "GmMm.wwwii......",
        ".GmmwwwwwwwI....",
        ".GmmpIiiiiI.....",
        "..GmqGGGqGGGq...",
        "..GpqGTtqGTtq...",
        "...GpqGGqqGGq...",
        "....pPkkkPkk....",
        "....pPwkkPwk....",
        "....pPkkblkbg...",
        "....qMMPlyggGg..",
        "....qqpPGGggGGgg",
        "...wwwwqpoooGG..",
        "..iwwiiiI.......")),
    mammoth=("russet0", dict(n="russet3", N="russet4", f="russet5", u="russet2", U="russet1", t="teal3", T="teal4", V="teal2", H="teal5"), (
        "",
        "...wwi..........",
        "..wwwiTTTt......",
        "...iTTTTttt.....",
        "...TTTTttttV....",
        "..TTtTttVttVV...",
        ".HHTHHTHHTHHTH..",
        ".TVTTVTTVTTVTV..",
        ".NNunNNNNNNnu...",
        "NnnuNkkkNNkkuu..",
        "NnnuNwkkffwkuu..",
        "NnnuNkkbffkbuu..",
        ".uuUnppUffnUwu..",
        "....wUnUfNUww...",
        "....wwwUffffnU..",
        "........UuuuU...")),
)
INK_G = dict(S="steel5", s="steel4", d="steel3", n="steel1", k="bone0", w="bone5", i="bone4", I="bone3", b="blue3", p="pink4")


def face(c, who, dx=0, dy=0):
    out, own, rows = FACES[who]; ink = {**INK_G, **own}
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in ink: c.d(f"{x + dx},{y + dy}", ink[ch])
    c.outline_all(tone(out[:-1], int(out[-1])))


def gang_ui(ic, save):
    for who in FACES: ic("ui/head_" + who, lambda c: face(c, who))
    for who in ("ptero", "mammoth"): emblem(save, who, "night2", lambda L: face(L, who, 4, 3))


SQUIRE = ("....CCCc....", "...YCccx....", "G..YCccx....", ".gGCCCCCCx..", "..ff.F.ff...", "..fFFFFFFf..", "..FkFFkFFf..", "..FkFFkFFf..", "..fFwkwFFff.", "...fwwFFffff", "...fFFFFffff", "...EE.EE.EE.")


def squire(c):  # a cousin under a copper pan
    ink = {**INK_G, **FACES["seal"][1], **{k: v for k, v in FACES["hyrax"][1].items() if k in "fFE"}}
    for y, row in enumerate(SQUIRE):
        for x, ch in enumerate(row):
            if ch in ink: c.d(f"{x},{y}", ink[ch])
    c.outline_all(tone("fur", 0))
