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
    "clay":   _h("271527 6b2a3c b04a3c e27b45 f7ad5e fde09a"),
    "bone":   _h("35203a 765a63 b0947f dcc6a0 f3e7c6 fffdec"),
    "stone":  _h("17121f 2c2638 474053 6b6173 988d95 cdc4bd"),
    "ash":    _h("17121f 241d2e 382f41 544857 786a75 a59799"),
    "night":  _h("0b0a1e 171536 28245a 443c8c 7467c4 b9aef0"),
    # --- atmosphere ramps, for backgrounds only
    "a1sky":  _h("2b7a78 479a86 74b892 a8d3a0 d8e8ac f8f4c4"),
    "a1far":  _h("4f9f8c 5cab92 6cb698 80c29e 98cea4 b4dcae"),
    "a1mid":  _h("236a66 2c7a6e 388a75 4a9b7c 66ae82 8ac28a"),
    "a1near": _h("123c42 18504e 206457 30795d 4e9462 7cb468"),
    "a1fg":   _h("0a141e 0e1f2a 123036 194440 285c46 447a4c"),
    "a1soil": _h("1c2a2c 2c4034 42593a 5f7840 8a9c4c bcc266"),
    "a2sky":  _h("2a2a5e 454a8c 6c74b4 9aa4d2 c8cee6 f2ecf0"),
    "a2far":  _h("6a78b0 7c8cbe 90a2ca a6b8d6 bfcfe2 dce8ee"),
    "a2mid":  _h("3c4884 4a5c9a 5c74ae 7490c0 96b2d2 c4dce8"),
    "a2near": _h("1e2250 2c3570 3e5090 5674ac 82a4c8 c0dce6"),
    "a2snow": _h("4c5a94 6a7cb0 8ea2ca b2c6de d4e4ee f6faf6"),
    "a3sky":  _h("24101e 4a1a26 84282a c0482a ee8234 ffc860"),
    "a3far":  _h("56222c 662a30 783434 8e4038 a8503c c86a42"),
    "a3mid":  _h("301824 3e1f2a 4e2830 603238 784040 985444"),
    "a3near": _h("180e18 241622 32202c 432c38 5a3c46 785258"),
    "a4sky":  _h("07071a 100e2c 1e1748 382468 5e358a 9850a8"),
    "a4far":  _h("1a1640 241d52 302664 40317a 564292 7a5cac"),
    "a4near": _h("06061a 0c0c26 151436 201e4a 322e66 504a8c"),
    "a4glow": _h("301a50 6a2a78 b04494 ea7cae fcc0c8 fff4e4"),
    # --- expansion (appended so ramp numbers above never move)
    "plum":   _h("2a1036 58205a 8c3078 c44c94 ea88b4 fcd4d4"),
    "a5sky":  _h("5c6478 8a8486 b8a48c dcc490 f2e0a8 fff6d2"),
    "a5far":  _h("6e7480 848686 9c9a8c b6ae94 cec6a0 e6deb8"),
    "a5mid":  _h("35505c 456468 5c7a72 7c927c a0ac88 cac898"),
    "a5near": _h("1a2836 263a44 36504e 4e6a56 728658 a4a868"),
    "a5fg":   _h("0e1622 15222e 1f323a 2e4644 486050 6c805a"),
    "a5mud":  _h("2a2834 3e3a44 5a5054 7c6c62 a69078 d2bc94"),
    "a6sky":  _h("050a1c 081630 0c2648 143c62 20587c 3a7e98"),
    "a6far":  _h("081428 0c2038 12304c 1a4460 286078 40848e"),
    "a6near": _h("040814 08101f 0e1c30 162c44 24445c 3c6878"),
    "a6sand": _h("0a1026 141e3a 22304e 364a66 526c80 7e9a9e"),
    "a6glow": _h("0c3c50 126a74 1ca494 4cdcae a4f8c8 eefff0"),
    "a7sky":  _h("7c4868 b0647a d88a78 f0b078 fad28a fff0bc"),
    "a7far":  _h("9a607c b47c84 cc9886 e0b28a f0cc96 fae4b4"),
    "a7mid":  _h("6c3c5c 8a5466 ae7468 cc946c e4b67c f6d898"),
    "a7near": _h("38203e 52304c 744a58 9a6a60 c08e6c e2b684"),
    "a7sand": _h("664060 8c5c68 b88472 dcae80 f4d6a0 fff4d0"),
    # --- second expansion (appended, same rule)
    "russet": _h("271527 4f2036 7d3638 ac5638 d98a50 f6c486"),
}

INK = RAMPS["stone"][0]
WHITE = RAMPS["bone"][5]


def rgb(ramp, lev=3):
    return RAMPS[ramp][max(0, min(5, lev))]


def all_colours(bg=False):
    """Sprite/UI master colours (bg=True adds the background atmosphere ramps)."""
    out = []
    for n, r in RAMPS.items():
        if n[0] == "a" and n[1].isdigit() and not bg:
            continue
        for c in r:
            if c not in out:
                out.append(c)
    return out


if __name__ == "__main__":
    print(len(all_colours()), "colours")
