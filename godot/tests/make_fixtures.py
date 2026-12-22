#!/usr/bin/env python3
"""Fabricated views for looking at the interface without a server. Writes tests/fixtures/*.json."""
import copy, json, pathlib
OUT = pathlib.Path(__file__).parent / "fixtures"
uid = [100]

def card(id, name, pool, kind, cost, text, targeting="None", rarity="Common", up=0, base=None, playable=True, glow=False, tags=(), keywords=(), why=None, flavor=None):
    uid[0] += 1
    return dict(uid=uid[0], id=id, name=name, pool=pool, kind=kind, rarity=rarity, upgrades=up, cost=cost, base_cost=cost if base is None else base,
                text=text, keywords=list(keywords), targeting=targeting, playable=playable, why=why, flavor=flavor, glow=glow, tags=list(tags))

HAND = [
    card("bite", "Bite+", "Dino", "Attack", 1, "Deal [up]12[/up] damage.", "Enemy", "Starter", 1, tags=["bite"]),
    card("tuck", "Tuck", "Dino", "Skill", 1, "Gain [b]5[/b] [kw=block]Block[/kw].", rarity="Starter"),
    card("roar", "Roar", "Dino", "Skill", 0, "Apply [b]2[/b] [kw=exposed]Exposed[/kw] to all enemies. Draw [b]1[/b] card.", rarity="Uncommon", base=1, glow=True, flavor="It is mostly for morale."),
    card("tyrant_egg", "Cracking Tyrant Egg", "Dino", "Skill", 2, "[kw=retain]Retain[/kw]. After [b]3[/b] turns, becomes a [kw=card:tiny_tyrant]Tiny Tyrant[/kw]. Gain [b]2[/b] [kw=might]Might[/kw] and [down]3[/down] [kw=block]Block[/kw] each time you play another egg.", rarity="Rare", tags=["egg"], keywords=["Retain"], playable=False, why="Not enough energy"),
    card("dynasty", "Dynasty", "Dino", "Power", 3, "At the start of your turn, gain [b]1[/b] [kw=might]Might[/kw].", rarity="Rare", playable=False, why="Not enough energy"),
    card("wound", "Wound", "Status", "Status", -2, "[kw=unplayable]Unplayable[/kw].", keywords=["Unplayable"], playable=False, why="This card cannot be played"),
    card("flipper_slap", "Flipper Slap", "Seal", "Attack", 1, "Deal [b]6[/b] damage.", "Enemy", "Starter"),
]
st = lambda id, name, n, text, kind="Buff", show=True: dict(id=id, name=name, kind=kind, amount=n, text=text, show_amount=show)
MIGHT = st("might", "Might", 3, "Attacks deal [b]3[/b] more damage.")
EXPOSED = st("exposed", "Exposed", 2, "Takes [b]50%[/b] more attack damage.", "Debuff")
VENOM = st("venom", "Venom", 5, "Loses [b]5[/b] HP at the start of its turn, then 1 less.", "Debuff")
relic = lambda id, name, text, rarity="Starter", counter=None, used=False: dict(id=id, name=name, text=text, flavor="Still warm.", rarity=rarity, counter=counter, used_up=used)
RELICS = [relic("amber_heart", "Amber Heart", "Heal [b]6[/b] HP after each fight."), relic("old_buoy", "Old Buoy", "Every [b]10[/b] cards, gain [b]4[/b] [kw=block]Block[/kw].", "Common", 7), relic("warm_stone", "Warm Stone", "The first time you fall below half HP, heal [b]12[/b].", "Rare", None, True)]

def unit(id, name, sprite, hp, mx, block=0, statuses=(), intent=None, player=None, ready=False, energy=0, hand=0, alive=True):
    return dict(id=id, name=name, sprite=sprite, player=player, hp=hp, max_hp=mx, block=block, alive=alive, statuses=list(statuses), intent=intent, ready=ready, energy=energy, hand_size=hand)

intent = lambda kind, name, dmg=None, times=1, text="": dict(kind=kind, name=name, damage=dmg, times=times, text=text or "Intends to act.")

def player(id, name, cls, hp, mx, ready=False, connected=True, relics=RELICS):
    return dict(id=id, name=name, **{"class": cls}, hp=hp, max_hp=mx, gold=120, connected=connected, ready=ready, relics=copy.deepcopy(relics), potions=["healing_potion", None, None], deck_size=12, deck=HAND)

def nodes():
    out = []
    for r in range(15):
        for c in range(1, 6, 2):
            out.append(dict(id=r * 7 + c, row=r, col=c, kind=["combat", "event", "shop", "elite", "rest", "treasure"][(r * 3 + c) % 6] if r else "combat", next=[(r + 1) * 7 + c] if r < 14 else []))
    return out

def view(room, players):
    return dict(code="FERN", seed="ABC123", act=1, act_name="Fernwild", floor=4, extinction=0, boss="old_crocodile",
                me=dict(id=1, deck=HAND * 3, potions=[dict(id="p", name="Pepper Broth", text="Gain [b]2[/b] [kw=might]Might[/kw].", targeting="None", rarity="Common", usable=True), None, None], choice=None, removal_cost=75),
                players=players, map=dict(nodes=nodes(), at=8, visited=[1, 8], options=[15], votes=[]), room=room)

def combat(allies, enemies, tier="Normal", hand=HAND):
    return dict(t="combat", combat=dict(turn=2, side="players", tier=tier, encounter="x", me=1, energy=1, max_energy=3, hand=hand, draw=HAND, discard=HAND[:3], exhaust=[], allies=allies, enemies=enemies))

P = [player(1, "Rexa", "Dino", 52, 80), player(2, "Marlow", "Seal", 60, 72, True), player(3, "Pip", "Hyrax", 20, 66), player(4, "Grandpip", "Hyrax", 0, 66, connected=False)]
solo = combat([unit(1, "Rexa", "dino", 52, 80, 9, [MIGHT], player=1, energy=1, hand=7)],
              [unit(10, "Compy", "compy", 9, 14, 0, [EXPOSED], intent("Attack", "Nip", 4, 2, "Deals [b]4[/b] damage twice.")), unit(11, "Compy", "compy", 14, 14, 5, [], intent("AttackBuff", "Peck", 7)), unit(12, "Spitter", "spitter", 30, 38, 0, [VENOM, MIGHT], intent("Debuff", "Spit"))])
co = combat([unit(1, "Rexa", "dino", 52, 80, 9, [MIGHT, EXPOSED], player=1, energy=1, hand=7), unit(2, "Marlow", "seal", 60, 72, 0, [], player=2, ready=True, hand=3), unit(3, "Pip", "hyrax", 20, 66, 4, [VENOM], player=3, energy=2, hand=5), unit(4, "Grandpip", "hyrax", 0, 66, 0, [], player=4, alive=False)],
            [unit(10, "Mossback", "mossback", 40, 60, 12, [st("plating", "Plating", 4, "Gains 4 Block each turn.")], intent("AttackDefend", "Trundle", 9)), unit(11, "Fern Stalker", "fern_stalker", 33, 33, 0, [], intent("Attack", "Pounce", 14))])
boss = combat([solo["combat"]["allies"][0]], [unit(10, "Grandfather Mud", "old_crocodile", 180, 220, 0, [MIGHT, VENOM], intent("Attack", "Death Roll", 6, 4))], "Boss")

full = co["combat"]["allies"]
def scene(act, name, foes, tier="Normal", allies=full, players=P):
    v = view(combat(copy.deepcopy(allies), foes, tier), players)
    v.update(act=act, act_name=name)
    return v
hit = lambda n, t=1: intent("Attack", "Strike", n, t)
act2 = scene(2, "Act 2", [unit(10, "Leviathan", "leviathan", 300, 320, 20, [MIGHT], hit(9, 3))], "Boss")
act3 = scene(3, "Act 3", [unit(10 + i, "Compy", "compy", 14, 14, 0, [VENOM], hit(5)) for i in range(5)])
night = scene(4, "Act 4", [unit(10, "The Long Night", "long_night_2", 500, 600, 0, [MIGHT, EXPOSED], hit(30))], "Boss")
late = scene(1, "Fernwild", [unit(10, "Compy", "compy", 9, 14, 0, [], hit(4))])
late["room"]["combat"].update(me=0, hand=[], energy=0)
pick = view(solo, P[:1])
pick["me"]["choice"] = dict(prompt="Choose 2 cards to discard", options=[dict(t="card", card=c) for c in HAND], min=2, max=2)

# Kite in the new places: hovering at different heights, Shinies in hand.
ALT = lambda n: st("altitude", "Altitude", n, "Diving cards spend it all.")
KH = [
    card("peck", "Peck", "Ptero", "Attack", 1, "Deal [b]6[/b] damage.", "Enemy", "Starter"),
    card("swoop", "Swoop", "Ptero", "Attack", 1, "Deal [up]12[/up] damage. Lose all [kw=altitude]Altitude[/kw].", "Enemy", "Starter", tags=["dive"]),
    card("updraft", "Updraft", "Ptero", "Skill", 1, "Gain [b]2[/b] [kw=altitude]Altitude[/kw] and [b]3[/b] [kw=block]Block[/kw].", rarity="Starter"),
    card("shiny_button", "Shiny Button", "Ptero", "Skill", 0, "Gain [b]3[/b] [kw=block]Block[/kw]. [kw=exhaust]Exhaust[/kw].", rarity="Special", tags=["shiny"], keywords=["Exhaust"]),
    card("shiny_spoon", "Shiny Spoon", "Ptero", "Skill", 0, "Apply [b]1[/b] [kw=exposed]Exposed[/kw]. [kw=exhaust]Exhaust[/kw].", "Enemy", "Special", tags=["shiny"], keywords=["Exhaust"]),
    card("tailwind", "Tailwind", "Ptero", "Skill", 1, "Draw [b]2[/b] cards."),
]
KP = [player(1, "Kite", "Ptero", 52, 62), player(2, "Marlow", "Seal", 60, 72, True), player(3, "Kestrel", "Ptero", 20, 62), player(4, "Buzzard", "Ptero", 40, 62)]
kites = [unit(1, "Kite", "ptero", 52, 62, 9, [ALT(3), MIGHT], player=1, energy=1, hand=6), unit(2, "Marlow", "seal", 60, 72, 0, [], player=2, ready=True, hand=3), unit(3, "Kestrel", "ptero", 20, 62, 4, [ALT(10)], player=3, energy=2, hand=5), unit(4, "Buzzard", "ptero", 40, 62, 0, [], player=4, energy=3, hand=5)]
def region(id, act, name, foes, tier="Normal", allies=kites, players=KP):
    v = scene(act, name, foes, tier, allies, players)
    v["region"] = id
    v["room"]["combat"]["hand"] = KH
    v["me"]["deck"] = KH * 2
    return v
hop = [unit(10, "Compy", "compy", 9, 14, 0, [], hit(4)), unit(11, "Spitter", "spitter", 30, 38, 0, [], hit(6))]
marsh = region("saltmarsh", 1, "The Saltmarsh", hop)
trench = region("trench", 2, "The Sunless Trench", hop)
trench_boss = region("trench", 2, "The Sunless Trench", [unit(10, "Leviathan", "leviathan", 300, 320, 20, [MIGHT], hit(9, 3))], "Boss")
bones = region("boneyard", 3, "The Boneyard", hop, allies=kites[:1], players=KP[:1])

OUT.mkdir(exist_ok=True)
for n, v in dict(combat=view(solo, P[:1]), coop=view(co, P), boss=view(boss, P[:1]), pick=pick, act2=act2, act3=act3, night=night, late=late, marsh=marsh, trench=trench, trench_boss=trench_boss, bones=bones).items():
    (OUT / f"{n}.json").write_text(json.dumps(v, indent=1) + "\n")
