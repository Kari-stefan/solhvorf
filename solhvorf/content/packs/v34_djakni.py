"""V34 · Varaboss: Djákninn á Myrká (PLAN-V3.md, V34): efni pakkans.

- `config.BOSSES["djakni"]` og `BOSS_CLASSES["djakni"]` með `reg.boss(...)` (klasinn sem
  strengur "eining:Klasi", X17: pakkinn flytur ekki inn pygame), regluspjald (texti
  aðallotunnar úr tools/v3/efni_V34.md, orðréttur) og opnun undir afrekinu `natttroll2`
  (Nátttröllið sigrað tvisvar, V21).
- `"alt_floor": 1`: Djákninn er varaboss 1. hæðar (world/boss_select.py les lykilinn; engin
  sameiginleg tafla).
- Nafnið í `strings.ENEMY_NAMES` (Boss-stikan, nafnspjaldið, rammi Bossins og orsakarlína
  Game over lesa það þaðan); kallið í innkomunni í `strings.BOSS_LINES` (gegnum reg.boss).
- `config.HALL_BARREL_S["djakni"]`, ábendingar klukkunnar í `strings.PROMPTS`, hjálpartexti
  rofans `--boss` í `strings.CLI`, grid (Djákninn á hesti 32 × 32, fallinn 32 × 16,
  klukkan 16 × 16) í `EXTRA_SPRITES` og vistunarlykillinn
  `meta.bosses_defeated.djakni` (0).

Hreyfistíllinn ("trot") er settur í render.anim.STYLES í entities/bosses/djakni.py
(X17: reg.boss tekur ekki anim og render.anim flytur inn pygame).
"""

import copy

BOSS_ID = "djakni"
UNLOCK = "natttroll2"

# ── Tölur Djáknans (stillanlegar; próf lesa þær úr config.BOSSES["djakni"]) ──
BOSS = {
    "cls": "Djakni", "biome": 1, "hp": 850,
    "radius": 14, "speed": 95,
    "thresholds": (0.6, 0.25), "intro_ms": 3400,
    "transition_ms": 1500, "death_ms": 2500,
    "idle_ms": [800, 700, 500],
    "speed_mult": [1.0, 1.1, 1.2],
    "alt_floor": 1,                     # varaboss 1. hæðar (í stað Nátttröllsins)
    "vulnerable_mult": 0.5,             # genginn aftur: alltaf hálft damage
    "bell": {
        "hold_ms": 500,                 # E haldið svona lengi við klukkuna
        "stun_ms": 2600,                # fallinn af baki
        "stun_damage_mult": 2.0,        # × damage meðan hann liggur
        "cooldown_ms": [9000, 9000, 7000],
    },
    "intro_ride_ms": 2200,              # ríður inn frá hliðinu að miðjum sal
    "patterns": {
        "reid": {
            "tele": 650, "active": 1400,
            "recover": 900, "damage": 2,
            "width": 28, "speed": 300,
            "rides": [1, 2, 3], "gap_ms": 450,
        },
        "krumla": {
            "tele": 500, "active": 150,
            "recover": 700, "damage": 1,
            "arc": 100, "range": 46, "pull_px": 36,
        },
        "grafir": {
            "tele": 900, "active": 150,
            "recover": 600, "damage": 1,
            "count": [3, 4, 6], "radius": 22,
            "spread": (30, 80),
            "zone_ms": 5000, "slow": 0.3,
        },
        "mani": {
            "tele": 800, "active": 0,
            "recover": 500, "damage": 0,
            "cooldown_ms": [14000, 14000, 12000],
        },
    },
    "weights": [
        {"reid": 3, "krumla": 4, "grafir": 3},
        {"reid": 4, "krumla": 3, "grafir": 3, "mani": 2},
        {"reid": 4, "krumla": 3, "grafir": 4, "mani": 2},
    ],
}
HALL_BARREL_S = 30

# ── Textar ──
NAME = "Djákninn á Myrká"                                   # tools/v3/efni_V34.md
CARD = ("Djákninn á Myrká",                                 # tools/v3/efni_V34.md, orðrétt
        "Hringdu klukkunni meðan eldstæðið við hana logar. Þá fellur hann af baki og "
        "særist.")
LINE = "Máninn líður, dauðinn ríður. Garún, Garún!"         # kallið í innkomunni
PROMPTS = {
    "bell": "[E] Hringja klukkunni (haltu)",
    "bell_dark": "Klukkan þegir í myrkri",
}
CLI_TEXTS = {
    "play_boss": "þvingaður Boss upphafshæðarinnar (t.d. djakni); ctx.forced_boss",
}

# ── Grid (snið sprites.py; "*" eru augun) ──
SPRITES = {
    "djakni": dict(eye="#B9BED0", grid=[
        "................................",
        "...........xxxx.................",
        "..........xxKKxx................",
        "..........xsssKx................",
        "..........x*s*sx................",
        "..........xsGssx................",
        "...........sssx..........GG.....",
        "..........xxxxxx........GgG.....",
        ".........xxxxKxxx......GggsG....",
        "........xxxxxKxxxx....GGgggsg...",
        "........xxKxxKxxxx...GGgggggsg..",
        "........xxKxxKxxxxx.GGgggkgggsg.",
        "........xxKxxxKxxxxGGgggggggggs.",
        ".......sxx.xxxKxxxxGgggGGGgggsss",
        ".......ss..xxxKxxxxggggG..GGsGG.",
        "...GG......xxxxxxxxgggG.........",
        "..GGgggggggxxxxxxxxgggG.........",
        ".GGgggggggsxxxxxxxxggggG........",
        ".Gg.gggggggxxxxxxggggggG........",
        ".Gg.ggggggggxxxxgggggggsG.......",
        ".Gg.Gggggggggggggggggggsg.......",
        ".Gg.GGgggggggggggggggggsG.......",
        ".Gg..GGGgggggggggggggGGG........",
        ".G....GGGggGGGGGGGgggGG.........",
        ".G.....Ggg.......ggGgg..........",
        "......Ggg.........gg.gg.........",
        "......gg..........gg..gg........",
        "......gg..........gg..gg........",
        ".....Ggg.........Ggg..Ggg.......",
        ".....kkk.........kkk..kkk.......",
        "................................",
        "................................",
    ]),
    "djakni_fallen": dict(eye="#B9BED0", grid=[
        "................................",
        "................................",
        "................................",
        "................................",
        "................................",
        "...........................kk...",
        "........................GgGkk...",
        "..xxxx.................xxxxGG...",
        ".xxsssx..ss.........xxxxxxG.....",
        ".xs*s*sxxssxxxxxxxxxxxxxx.......",
        ".xssGssxxxxxKxxxxxxxxxxxxx......",
        ".xsssssxxxxxxKxxxxxxxxxxxxx.....",
        "..xsssxxxxxxxxKxxxxxxxxxx.......",
        "...xx.sss.xxxxxxxxxxxx..........",
        "......ss........................",
        "................................",
    ]),
    "klukka": dict(eye="#FFD166", grid=[
        "NNNNNNNNNNNNNNNN",
        "nnnnnnnnnnnnnnnn",
        ".......NN.......",
        ".......NN.......",
        "......TttT......",
        ".....TttyyT.....",
        ".....TtyyyT.....",
        "....TttyyytT....",
        "....TtyyyytT....",
        "....TtyyyytT....",
        "...TttyyyyttT...",
        "...TtyyyyyytT...",
        "..TTttyyyyttTT..",
        "..TTTTTTTTTTTT..",
        ".......To.......",
        "........*.......",
    ]),
}


def register(reg):
    reg.boss(BOSS_ID, "entities.bosses.djakni:Djakni", copy.deepcopy(BOSS), LINE,
             card=CARD, unlock=UNLOCK)
    reg.strings("ENEMY_NAMES", {BOSS_ID: NAME})
    reg.strings("PROMPTS", dict(PROMPTS))
    reg.strings("CLI", dict(CLI_TEXTS))
    reg.config("HALL_BARREL_S", {BOSS_ID: HALL_BARREL_S})
    reg.sprites({name: dict(eye=s["eye"], grid=list(s["grid"])) for name, s in SPRITES.items()})
    reg.save_default(("meta", "bosses_defeated", BOSS_ID), 0)
