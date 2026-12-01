"""V35 · Varaboss: Lagarfljótsormurinn (PLAN-V3.md, V35): efni pakkans.

- `config.BOSSES["ormur"]` og `BOSS_CLASSES["ormur"]` með `reg.boss(...)` (klasinn sem
  strengur "eining:Klasi", X17: pakkinn flytur ekki inn pygame), regluspjald (texti
  aðallotunnar úr tools/v3/efni_V35.md, orðréttur) og opnun undir afrekinu `new_clothes`
  (Jólakötturinn sigraður í flík, V21).
- `"alt_floor": 2`: Ormurinn er varaboss 2. hæðar (world/boss_select.py les lykilinn).
- Nafnið í `strings.ENEMY_NAMES` (Boss-stikan, nafnspjaldið, rammi Bossins og orsakarlína
  Game over lesa það þaðan). Pakkalýsingin gefur ekkert kall í innkomunni, svo
  `strings.BOSS_LINES["ormur"]` er tómur strengur (nafnspjaldið teiknar þá aðeins nafnið).
- Línur Ömmu í `strings.AMMA_LINES` (snið V36: `killed_by:<id>` tvær línur til skiptis,
  `fall_<boss>` ein), orðréttar úr efnisskjalinu.
- `config.HALL_BARREL_S["ormur"]`, grid (höfuð 32 × 32 (ákvörðun aðallotu: Boss stærri en verurnar), kryppa 16 × 16, skuggi undir ís
  32 × 16) í `EXTRA_SPRITES` og vistunarlykillinn `meta.bosses_defeated.ormur` (0).

Hreyfistíllinn ("hover") er settur í render.anim.STYLES í entities/bosses/ormur.py
(X17: reg.boss tekur ekki anim og render.anim flytur inn pygame).
"""

import copy

BOSS_ID = "ormur"
UNLOCK = "new_clothes"

# ── Tölur Ormsins (stillanlegar; próf lesa þær úr config.BOSSES["ormur"]) ──
# HP, radíus höfuðsins, hraði, fasar, tímar mynstra og vægi úr pakkalýsingunni; þar sem
# hún segir „viðbót ritara“ stendur talan þar. Annað (merkt „V35“) er útfærsluatriði.
BOSS = {
    "cls": "Ormur", "biome": 2, "hp": 1150,
    "radius": 12, "speed": 70,                  # skotmarkið er höfuðið; 70 px/s undir ís
    "thresholds": (0.6, 0.25), "intro_ms": 3600,
    "transition_ms": 1500, "death_ms": 2500,
    "idle_ms": [900, 700, 500],
    "speed_mult": [1.0, 1.1, 1.2],
    "alt_floor": 2,                             # varaboss 2. hæðar (í stað Jólakattarins)
    "ice_tiles": (14, 8),                       # miðja salarins verður svell (prepare_hall)
    "head_due_ms": 4000,                        # höfuðið ekki uppi svona lengi: aðeins
    "head_patterns": ("kryppur", "eitur"),      # … þessi mynstur koma til greina
    "hump_radius": 18,
    "hump_mult": 0.25,                          # kryppa tekur fjórðung
    "swim_near_px": 40,                         # V35: syndir að Sunnu þar til svona nærri
    "intro_head_ms": 2400,                      # V35: höfuðið lyftist úr vökinni í innkomu
    "patterns": {
        "kryppur": {
            "tele": 800, "active": 150, "recover": 1800,
            "recover_by_phase": [1800, 1500, 1200],
            "damage": 1, "count": [3, 4, 5],
            "radius": 18, "spacing": 36,
        },
        "eitur": {
            "tele": 600, "active": 300, "recover": 700,
            "damage": 1, "count": [3, 5, 5],
            "arc": 50, "speed": 150, "range": 220,
            "shot_radius": 3,                   # V35
            "pool_radius": 20, "pool_ms": 3000, "pool_drain": 6,
        },
        "spordur": {
            "tele": 600, "active": 200, "recover": 800,
            "damage": 2, "arc": 160, "range": 60,
            "knockback_px": 30,
            "ice_slide": 90,                    # V35: px/s sem svellið ber Sunnu áfram
        },
        "vok": {
            "tele": 1000, "active": 6000, "recover": 600,
            "damage": 1, "tiles": (6, 4),
            "cooldown_ms": 10000,               # minnst svona langt frá því vökin lokast
        },
    },
    "weights": [
        {"kryppur": 4, "eitur": 3, "spordur": 3},
        {"kryppur": 4, "eitur": 3, "spordur": 3},
        {"kryppur": 4, "eitur": 3, "spordur": 3, "vok": 2},
    ],
}
HALL_BARREL_S = 30

# ── Textar (tools/v3/efni_V35.md, orðrétt) ──
NAME = "Lagarfljótsormurinn"
CARD = ("Lagarfljótsormurinn",
        "Hann syndir undir ísnum og sést aðeins þar sem ljós fellur. Sláðu höfuðið þegar "
        "það kemur upp.")
LINE = ""                       # ekkert kall í innkomunni (pakkalýsingin gefur ekkert)
AMMA_LINES = {
    "fall_ormur": "Ormurinn liggur aftur bundinn við botninn. Fljótið er kyrrt í nótt.",
    "killed_by:ormur": (
        "Ormurinn syndir undir ísnum. Þú sérð skuggann af honum aðeins þar sem ljós fellur.",
        "Kveiktu eldana fjóra við Fljótið. Þá sérðu hvar höfuðið kemur upp.",
    ),
}

# ── Grid (snið sprites.py; "*" eru augun) ──
SPRITES = {
    # Höfuðið séð að framan og ofan: horn aftur af höfðinu, kambur, skásett augu, langt
    # trýni, ljósari kjálki með tönnum út fyrir lokaðan kjaft, hálsinn niður í vatnið
    "ormur": dict(eye="#FFD166", grid=[
        "..x..........................x..",
        "..xK........................Kx..",
        "...xK......................Kx...",
        "...xKK.......x....x.......KKx...",
        "....xKK.....xKKxxKKx.....KKx....",
        ".....KKKKKKKKKKxxKKKKKKKKKK.....",
        "....KKKKKKKKKKKKKKKKKKKKKKKK....",
        "...KKBBKKKKKKKKxxKKKKKKKKBBKK...",
        "..KKxxxKKKKKKKKKKKKKKKKKKxxxKK..",
        "..KBBx**KKKKKKKxxKKKKKKK**xBBK..",
        "..KBx**KKKKKKKKKKKKKKKKKK**xBK..",
        "..KKBBBKKKKKKKKxxKKKKKKKKBBBKK..",
        "...KKBBKKKKKKKKKKKKKKKKKKBBKK...",
        "....KKKKKKKKKKKxxKKKKKKKKKKK....",
        ".....KKKKBKKKKKKKKKKKKBKKKK.....",
        ".....KKKKKBKKKKxxKKKKBKKKKK.....",
        "......KKKKKKKKKKKKKKKKKKKK......",
        "......KKKKKBKKKxxKKKBKKKKK......",
        "......KKKKKKKKKKKKKKKKKKKK......",
        ".......KKKKKKKKxxKKKKKKKK.......",
        ".......KKBKKKKKKKKKKKKBKK.......",
        ".......KKKKKKKKKKKKKKKKKK.......",
        "........KkKKKKKKKKKKKKkK........",
        "........KKKKKKKKKKKKKKKK........",
        "........wkkkkkkkkkkkkkkw........",
        "........wGGGGGGGGGGGGGGw........",
        "........wgGGGGGGGGGGGGgw........",
        "........wGGgGGGGGGGGgGGw........",
        ".........GGGGGGGGGGGGGG.........",
        ".........KKKBKKKKKKBKKK.........",
        "......cCcKKKKKBKKBKKKKKcCc......",
        "...cc.cccCcc.cCccCc.ccCccc.cc...",
    ]),
    # Kryppa: bak með uggum upp úr ísnum, vatn gárast við
    "ormur_kryppa": dict(eye="#FFD166", grid=[
        "................",
        "................",
        "................",
        ".......UU.......",
        "......UGGU......",
        ".....UUuuUU.....",
        "....UuuGuuuU....",
        "...UuuuuuuGuU...",
        "...UuGuuuuuuU...",
        "..UuuuuuGuuuuU..",
        "..UuuuuuuuuuuU..",
        ".cUUuuuuuuuuUUc.",
        "cCcUUUUUUUUUUcCc",
        ".cCccccccccccCc.",
        "..cc.cc..cc.cc..",
        "................",
    ]),
    # Skugginn undir ísnum (tveir tónar): bugður ormsins, höfuðið til hægri
    "ormur_skuggi": dict(eye="#FFD166", grid=[
        "................................",
        "................................",
        "..........................BB....",
        "........................BBBBB...",
        "...BBB................BBBKKBBB..",
        "..BBKBBB.....BBBBB...BBKKKKKBB..",
        ".BBKKKBBBB.BBBKKKBBBBBKKKKKKKB..",
        ".BKKKKKBBBBBKKKKKKKBBKKKKKKKKB..",
        "..BBKKKKKKKKKKBBBKKKKKKKKKKKBB..",
        "...BBBKKKKKKBBB..BBBKKKKKBBB....",
        ".....BBBBBBBB......BBBBBBB......",
        "................................",
        "................................",
        "................................",
        "................................",
        "................................",
    ]),
}


def register(reg):
    reg.boss(BOSS_ID, "entities.bosses.ormur:Ormur", copy.deepcopy(BOSS), LINE,
             card=CARD, unlock=UNLOCK)
    reg.strings("ENEMY_NAMES", {BOSS_ID: NAME})
    have = getattr(reg.targets.strings, "AMMA_LINES", {})
    reg.strings("AMMA_LINES", {k: v for k, v in AMMA_LINES.items() if k not in have})
    reg.config("HALL_BARREL_S", {BOSS_ID: HALL_BARREL_S})
    reg.sprites({name: dict(eye=s["eye"], grid=list(s["grid"])) for name, s in SPRITES.items()})
    reg.save_default(("meta", "bosses_defeated", BOSS_ID), 0)
