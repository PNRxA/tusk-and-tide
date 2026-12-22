"""Fetch the game's OFL pixel fonts and make them pixel-exact at whole-number sizes.

  body.ttf    Tiny5           use at size 8   (5px caps: card text, counters)
  text.ttf    Pixelify Sans   use at size 11  (7px caps: UI, events, tooltips); letters and digits redrawn for legibility
  display.ttf Jersey 10       use at size 16 / 32 (10px caps: titles, damage numbers)

Needs `pip install fonttools`. Use with antialiasing, hinting and subpixel positioning off.
"""
import io, pathlib, urllib.request
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.ttGlyphPen import TTGlyphPen

OUT = pathlib.Path(__file__).resolve().parents[2] / "godot/assets/fonts"
RAW = "https://raw.githubusercontent.com/google/fonts/main/ofl/"

# 5x7 digits: unmistakable for letters.
DIGITS = {
    "0": ".###. #...# #...# #...# #...# #...# .###.", "1": ".#. ##. .#. .#. .#. .#. ###",
    "2": ".###. #...# ....# ...#. ..#.. .#... #####", "3": ".###. #...# ....# ..##. ....# #...# .###.",
    "4": "...#. ..##. .#.#. #..#. ##### ...#. ...#.", "5": "##### #.... ####. ....# ....# #...# .###.",
    "6": ".###. #...# #.... ####. #...# #...# .###.", "7": "##### ....# ...#. ..#.. ..#.. ..#.. ..#..",
    "8": ".###. #...# #...# .###. #...# #...# .###.", "9": ".###. #...# #...# .#### ....# #...# .###.",
}

# Letters on the same 7px caps, 5px x-height, 2px descenders. Pixelify's own B/G, D/O and E are hard to tell
# apart at this size, and its fi/fl ligatures read as "A".
LETTERS = {
    "A": ".###. #...# #...# ##### #...# #...# #...#", "B": "####. #...# #...# ####. #...# #...# ####.",
    "C": ".###. #...# #.... #.... #.... #...# .###.", "D": "####. #...# #...# #...# #...# #...# ####.",
    "E": "##### #.... #.... ####. #.... #.... #####", "F": "##### #.... #.... ####. #.... #.... #....",
    "G": ".###. #...# #.... #.### #...# #...# .###.", "H": "#...# #...# #...# ##### #...# #...# #...#",
    "I": "### .#. .#. .#. .#. .#. ###", "J": "...# ...# ...# ...# ...# #..# .##.",
    "K": "#...# #..#. #.#.. ##... #.#.. #..#. #...#", "L": "#... #... #... #... #... #... ####",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#", "N": "#...# ##..# ##..# #.#.# #..## #..## #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.", "P": "####. #...# #...# ####. #.... #.... #....",
    "Q": ".###. #...# #...# #...# #.#.# #..#. .##.#", "R": "####. #...# #...# ####. #.#.. #..#. #...#",
    "S": ".#### #.... #.... .###. ....# ....# ####.", "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "U": "#...# #...# #...# #...# #...# #...# .###.", "V": "#...# #...# #...# #...# #...# .#.#. ..#..",
    "W": "#...# #...# #...# #.#.# #.#.# ##.## #...#", "X": "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
    "Y": "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..", "Z": "##### ....# ...#. ..#.. .#... #.... #####",
    "'": "# # . . . . .", '"': "#.# #.# ... ... ... ... ...", ",": ".. .. .. .. .. .# .# #.", ".": ". . . . . . #",
    ":": ". . # . . . #", ";": ".. .. .# .. .. .# .# #.", "!": "# # # # # . #", "-": "... ... ... ### ... ... ...",
    "+": "... ... .#. ### .#. ... ...", "(": ".# #. #. #. #. #. .#", ")": "#. .# .# .# .# .# #.",
    "/": "..# ..# .#. .#. .#. #.. #..", "?": ".###. #...# ....# ...#. ..#.. ..... ..#..", "%": "##..# ##.#. ...#. ..#.. .#... .#.## #..##",
    "a": ".... .... .##. ...# .### #..# .###", "b": "#... #... ###. #..# #..# #..# ###.",
    "c": "... ... .## #.. #.. #.. .##", "d": "...# ...# .### #..# #..# #..# .###",
    "e": ".... .... .##. #..# #### #... .###", "f": ".## #.. ### #.. #.. #.. #..",
    "g": ".... .... .### #..# #..# #..# .### ...# .##.", "h": "#... #... ###. #..# #..# #..# #..#",
    "i": "# . # # # # #", "j": ".# .. .# .# .# .# .# .# #.",
    "k": "#... #... #..# #.#. ##.. #.#. #..#", "l": "# # # # # # #",
    "m": "..... ..... ####. #.#.# #.#.# #.#.# #.#.#", "n": ".... .... ###. #..# #..# #..# #..#",
    "o": ".... .... .##. #..# #..# #..# .##.", "p": ".... .... ###. #..# #..# #..# ###. #... #...",
    "q": ".... .... .### #..# #..# #..# .### ...# ...#", "r": "... ... #.# ##. #.. #.. #..",
    "s": ".... .... .### #... .##. ...# ###.", "t": "#.. #.. ### #.. #.. #.. .##",
    "u": ".... .... #..# #..# #..# #..# .###", "v": "..... ..... #...# #...# #...# .#.#. ..#..",
    "w": "..... ..... #.#.# #.#.# #.#.# #.#.# .#.#.", "x": ".... .... #..# #..# .##. #..# #..#",
    "y": ".... .... #..# #..# #..# #..# .### ...# .##.", "z": ".... .... #### ...# .##. #... ####",
}

def get(p):
    return urllib.request.urlopen(RAW + p, timeout=60).read()


def outline(rows):
    """Trace a bitmap into closed lattice loops (clockwise = ink, counter-clockwise = holes)."""
    on = lambda x, y: 0 <= y < len(rows) and 0 <= x < len(rows[y]) and rows[y][x] == "#"
    nxt = {}
    for y in range(len(rows)):
        for x in range(len(rows[y])):
            if not on(x, y): continue
            if not on(x, y - 1): nxt.setdefault((x, y), []).append((x + 1, y))
            if not on(x + 1, y): nxt.setdefault((x + 1, y), []).append((x + 1, y + 1))
            if not on(x, y + 1): nxt.setdefault((x + 1, y + 1), []).append((x, y + 1))
            if not on(x - 1, y): nxt.setdefault((x, y + 1), []).append((x, y))
    while nxt:
        start = p = next(iter(nxt)); loop = []; d = None
        while True:
            outs = nxt[p]
            # at a corner-touch, turn right so diagonal pixels stay separate loops
            q = outs[0] if len(outs) == 1 or d is None else max(outs, key=lambda q: d[0] * (q[1] - p[1]) - d[1] * (q[0] - p[0]))
            outs.remove(q)
            if not outs: del nxt[p]
            loop.append(p); d = (q[0] - p[0], q[1] - p[1]); p = q
            if p == start: break
        yield loop


def rename(f, name):
    for n in f["name"].names:
        if n.nameID in (1, 16): n.string = name
        elif n.nameID == 4: n.string = name + " Regular"
        elif n.nameID == 6: n.string = name.replace(" ", "") + "-Regular"
        elif n.nameID == 3: n.string = name + " (modified build)"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # Tiny5 is already exact at 8.
    f = TTFont(io.BytesIO(urllib.request.urlopen(
        "https://raw.githubusercontent.com/Gissio/font_tiny5/main/fonts/ttf/Tiny5-Regular.ttf", timeout=60).read()))
    f.save(OUT / "body.ttf")
    (OUT / "body-OFL.txt").write_bytes(get("tiny5/OFL.txt"))

    f = TTFont(io.BytesIO(get("pixelifysans/PixelifySans%5Bwght%5D.ttf")))
    f = instancer.instantiateVariableFont(f, {"wght": 400})
    u = 1000 / 11
    for ch, rows in (DIGITS | LETTERS).items():
        pen = TTGlyphPen(None)
        for loop in outline(rows.split()):
            pts = [(round((x + .72) * u), round((7 - y) * u - 5)) for x, y in loop]
            pen.moveTo(pts[0])
            for q in pts[1:]: pen.lineTo(q)
            pen.closePath()
        n = f.getBestCmap()[ord(ch)]
        f["glyf"][n] = pen.glyph()
        f["hmtx"][n] = (round((len(rows.split()[0]) + 1) * u), round(.72 * u))
    for n, (adv, lsb) in list(f["hmtx"].metrics.items()):
        f["hmtx"][n] = (round(round(adv / u) * u), lsb)
    for table in ("GPOS", "GSUB"):
        if table in f: del f[table]
    rename(f, "Tusk Text")
    f.save(OUT / "text.ttf")
    (OUT / "text-OFL.txt").write_bytes(get("pixelifysans/OFL.txt"))

    f = TTFont(io.BytesIO(get("jersey10/Jersey10-Regular.ttf")))
    f["head"].unitsPerEm = 1200  # one design pixel = 75 units -> exact at 16
    rename(f, "Tusk Display")
    f.save(OUT / "display.ttf")
    (OUT / "display-OFL.txt").write_bytes(get("jersey10/OFL.txt"))


if __name__ == "__main__":
    main()
