"""Tusk & Tide master palette.

Every ramp is 6 steps, dark -> light:
  0 outline   1 deep shadow   2 shadow   3 local colour   4 light   5 highlight
Shadows drift cool (blue/violet), lights drift warm (yellow/cream).
All art in the game should only use colours from RAMPS (ACT ramps are for backgrounds).

    from palette import RAMPS, rgb
    rgb("fern", 3) -> (r, g, b)
"""


def _h(s):
    return tuple(tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in s.split())


RAMPS = {
    # name        outline shadow  dark    mid     light   high
    "fern":   _h("0f2430 17433c 2b6e41 55a045 9ccb4c e2ee86"),
    "moss":   _h("1a2028 2c3b30 4a5c34 758340 a9ab52 dcd483"),
    "teal":   _h("0f2430 134a5a 1d7a7b 3bb098 85deb1 d6f8d2"),
    "blue":   _h("151a3c 22397a 3266b6 4a9fe0 8bd4f1 dbf6fa"),
    "steel":  _h("1c1f3a 374268 5b7097 8aa5be bfd5dd f3f8f0"),
    "violet": _h("20143a 40265f 6a3e92 9b63c6 cd99e6 f3d3f5"),
    "pink":   _h("351133 6b1f52 ae3569 e4627f f79f97 fdd8c1"),
    "red":    _h("30101f 681a2c a82a30 dc4a3a f4844d fcc07a"),
    "ember":  _h("30101f 7c2324 c74522 f27e2a fcbb41 fff2a0"),
    "gold":   _h("35203a 6b3b36 a66735 d89d43 f4d069 fdf4b8"),
    "fur":    _h("271527 492933 75453a a46c49 ce9c67 eecf99"),
    "clay":   _h("271527 57293a 8c4540 bd6e4f dfa06b f5d49f"),
    "bone":   _h("35203a 6a5263 a18a86 d1bda2 eee2c4 fffce9"),
    "stone":  _h("17121f 2c2638 474053 6b6173 988d95 cdc4bd"),
    "ash":    _h("17121f 241d2e 382f41 544857 786a75 a59799"),
    "night":  _h("0b0a1e 171536 28245a 443c8c 7467c4 b9aef0"),
}

INK = RAMPS["stone"][0]
WHITE = RAMPS["bone"][5]


def rgb(ramp, lev=3):
    return RAMPS[ramp][max(0, min(5, lev))]


def all_colours():
    out = []
    for r in RAMPS.values():
        for c in r:
            if c not in out:
                out.append(c)
    return out


if __name__ == "__main__":
    print(len(all_colours()), "colours")
