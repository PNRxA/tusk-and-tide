"""Moving parts laid over the painted rooms: the dodo behind the shop counter and the opened chest.
The base shapes repeat those in backgrounds.py (`shop`, `treasure`) so that they line up."""
import os

from PIL import Image

from px import Canvas, blob, ell, limb, feathers


def dodo_head(dy=0, blink=False, talk=0):
    """Head and neck only, for blitting at (136, 104) in the shop."""
    q = Canvas(110, 130)
    with q.at(dy=dy):
        q.part(limb([(50, 74, 13), (52, 54, 10), (48, 38, 11)]), "steel", tex=feathers(.18, 6, 5))
        q.part(blob([(36, 70), (52, 76), (70, 68), (68, 76), (52, 84), (38, 78)]), "red", con=1.2)
        q.part(blob([(28, 34), (36, 20), (54, 18), (64, 30), (60, 46), (42, 50), (30, 44)]), "steel", tex=feathers(.14, 6, 5), amb=.08)
        q.part(blob([(38, 28), (52, 28), (54, 42), (40, 46), (34, 40)]), "bone", line=None, shadow=0)
        if talk:
            q.part(blob([(40, 44), (26, 46), (13, 47 + talk), (24, 50 + talk), (40, 49)]), "gold", amb=-.12, con=1.1)
        q.part(blob([(40, 32), (22, 28), (6, 32), (0, 44), (4, 54, 1), (12, 46), (26, 46), (40, 46)]), "gold", con=1.15)
        q.part(blob([(0, 42), (6, 34), (14, 38), (10, 46), (4, 54, 1)]), "stone", con=1.1, amb=.05, line=None)
        q.line([(12, 45), (26, 44), (38, 44)], "gold", 0)
        q.px(20, 34, "gold", 0)
        if blink:
            q.part(ell(45, 32, 5, 4.6), "steel", amb=.12, line=None, shadow=0)
            q.stamp(41, 33, ["k.....k", ".kkkkk."])
        else:
            q.stamp(42, 30, [".kkkkk.", "kwwkkkk", "kwkkkkk", "kkkkkwk", ".kkkkk."])
        q.line([(39, 27), (50, 26)], "steel", 1)
        q.part(ell(45, 32, 7, 7) - ell(45, 32, 5.6, 5.6), "gold", con=1.2, flat=4, line=None)
        q.line([(51, 36), (58, 48), (60, 62)], "gold", 4, smooth=True)
        q.part(blob([(24, 24), (36, 18), (62, 20), (70, 26), (50, 26)]), "teal", con=1.1)
        q.part(blob([(34, 20), (36, 6), (56, 4), (60, 20)]), "teal", con=1.1)
        q.part(limb([(35, 18, 1.6), (59, 19, 1.6)], smooth=False), "gold")
        q.part(blob([(56, 8), (66, -2), (74, 4), (66, 14), (58, 16)]), "pink", con=1.1)
    q.finish()
    return q.image()


def chest_open():
    """Laid over the closed chest at (274, 176)."""
    q = Canvas(96, 96)
    with q.at(dy=24):
        # lid, thrown back: we look at its inside
        q.part(blob([(7, 30, 1), (4, 2), (14, -14), (30, -20), (66, -20), (82, -14), (92, 2), (89, 30, 1)]), "gold", con=1.1)
        q.part(blob([(12, 30, 1), (10, 4), (18, -9), (32, -14), (64, -14), (78, -9), (86, 4), (84, 30, 1)]), "clay", hi=3, amb=-.2)
        for y in (-4, 6, 16):
            q.line([(14, y), (82, y)], "clay", 1, over=True)
        q.part(blob([(8, 40, 1), (8, 24, 1), (88, 24, 1), (88, 40, 1)]), "stone", lo=0, hi=1)
        # treasure heaped over the rim
        for x, y, rx, ry in ((24, 31, 14, 7), (48, 27, 18, 10), (72, 31, 14, 7)):
            q.part(ell(x, y, rx, ry), "gold", con=1.2, amb=.1)
        for x, y in ((18, 28), (30, 26), (40, 21), (52, 19), (60, 24), (70, 27), (78, 29), (46, 26)):
            q.part(ell(x, y, 3, 2), "gold", flat=4, line="sel", shadow=0)
            q.px(x - 1, y - 1, "gold", 5)
        q.stamp(34, 22, [".pp.", "pPPp", ".pp."])
        q.stamp(64, 23, [".cc.", "cCCc", ".cc."])
        # body, as in the closed one
        q.part(blob([(8, 66, 1), (8, 34, 1), (88, 34, 1), (88, 66, 1)]), "clay", con=1.0)
        for y in (45, 55):
            q.line([(10, y), (86, y)], "clay", 1, over=True)
        for x in (14, 74):
            q.part(blob([(x, 67, 1), (x, 34, 1), (x + 9, 34, 1), (x + 9, 67, 1)]), "gold", con=1.1)
            for y in (42, 60):
                q.px(x + 4, y, "gold", 5)
                q.px(x + 4, y + 1, "gold", 1)
        q.part(blob([(5, 33, 1), (91, 33, 1), (91, 39, 1), (5, 39, 1)]), "gold", con=1.1)
    q.finish()
    return q.image()


def build(out):
    d = os.path.join(out, "rooms")
    os.makedirs(d, exist_ok=True)
    fr = [dodo_head(), dodo_head(-1), dodo_head(blink=True), dodo_head(talk=3), dodo_head(-1, talk=6)]
    im = Image.new("RGBA", (110 * len(fr), 72))
    for k, f in enumerate(fr):      # 0 still, 1 breath, 2 blink, 3-4 talking
        im.paste(f.crop((0, 0, 110, 72)), (110 * k, 0))
    im.save(os.path.join(d, "dodo.png"), optimize=True)
    chest_open().save(os.path.join(d, "chest_open.png"), optimize=True)


if __name__ == "__main__":
    build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../godot/assets"))
