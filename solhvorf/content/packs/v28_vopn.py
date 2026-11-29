"""V28 · Þrjú ný vopn: Rimmugýgur, Bogi, Fótbítur (PLAN-V3.md, V28): efni pakkans.

- Þrjár skráningar með `reg.weapon(id, cls, config, name, style, requirement)` í röðinni
  rimmugygur, bogi, fotbitur, á eftir vopnunum fjórum sem eru til: WEAPONS,
  WEAPON_CLASSES (klasinn sem strengur, X17: pakkinn flytur ekki inn pygame),
  strings.WEAPON_NAMES, WEAPON_STYLES og WEAPON_REQUIREMENTS. Klasarnir eru í
  `solhvorf/combat/v28_vopn.py`.
- `requires` er Boss-id og les sem „Boss hæðar n“ (meta/progression.py).
- Bogi hefur ekkert `arc` í `lmb` (V23 býður honum því ekki Tý né Íss).
- Grid (EXTRA_SPRITES): tákn `w_rimmugygur`, `w_bogi`, `w_fotbitur` (kista, rekki, HUD),
  `w_or` (örin), `w_skjoldur` (skjöldurinn við vörn) og vopnin í hendi Sunnu á sniði V11
  (`hw_<id>_e` vísar í austur með grip (0, h // 2), `hw_<id>_ne` í norðaustur með grip
  (0, h − 1)).

Tölurnar (WEAPONS[id]) eru stillanlegar (V47); próf lesa þær þaðan. Lyklarnir `damage`,
`interval_ms` og `range` í `lmb` og `damage`, `cost` og `range` í `rmb` eru til í öllum
vopnum (tafla hönnunarskjals kennarans og botinn lesa þá); Bogi hefur fullu gildin þar og
lágmarkið í `*_min`.
"""

import copy

WEAPON_ORDER = ("rimmugygur", "bogi", "fotbitur")
CLASSES = {"rimmugygur": "combat.v28_vopn:Rimmugygur", "bogi": "combat.v28_vopn:Bogi",
           "fotbitur": "combat.v28_vopn:Fotbitur"}

CONFIG = {
    "rimmugygur": {
        "cls": "Rimmugygur", "cost": 300, "requires": "natttroll",
        "lmb": {
            "damage": 16, "interval_ms": 560, "arc": 130, "range": 32,
            "knockback_px": 14, "oil": 1,
            "charge_ms": 500, "charge_speed_mult": 0.6,
            "spin": {"damage": 30, "arc": 360, "range": 38, "knockback_px": 22, "oil": 2,
                     "recover_ms": 700},
        },
        "rmb": {
            "cost": 10, "cooldown_ms": 1400, "distance": 96, "ice_distance": 160,
            "ms": 260, "iframes_ms": 180, "damage": 22, "radius": 14, "range": 96,
        },
        "dash_cooldown_mult": 1.15,
    },
    "bogi": {
        "cls": "Bogi", "cost": 400, "requires": "jolakottur",
        "lmb": {
            "damage_min": 6, "damage": 22, "speed_min": 240, "speed": 380,
            "range_min": 160, "range": 300, "draw_ms": 700, "pierce_full": 2,
            "interval_ms": 250, "draw_speed_mult": 0.7, "oil_full": 1, "radius": 3,
            "oil": 0,                   # ekkert lýsi á skot (eins og Slöngva)
        },
        "rmb": {
            "damage": 8, "cost": 12, "cooldown_ms": 1100, "count": 5, "spread": 40,
            "range": 180, "speed": 300, "pierce": 1, "radius": 3,
        },
        "glow": {"radius_px": 16, "damage_mult": 1.5, "light_radius": 30},
    },
    "fotbitur": {
        "cls": "Fotbitur", "cost": 500, "requires": "gryla",
        "lmb": {
            "damage": 10, "interval_ms": 340, "arc": 90, "range": 26,
            "knockback_px": 6, "oil": 1,
        },
        "rmb": {
            "cost": 4, "cooldown_ms": 1100, "window_ms": 280, "stun_ms": 1200,
            "stun_damage_mult": 2.0, "reflect_px": 10, "reflect_damage": 14, "oil": 8,
            "boss_window_ms": 1500, "boss_mult": 2.0, "damage": 14, "range": 10,
        },
    },
}

NAMES = {"rimmugygur": "Rimmugýgur", "bogi": "Bogi", "fotbitur": "Fótbítur"}
STYLES = {
    "rimmugygur": "Þungi: hlaðið hringhögg og skrið á svelli.",
    "bogi": "Drægni: dregið skot og örvar sem kvikna við eldstæði.",
    "fotbitur": "Vörn: berðu af þér á réttu augnabliki.",
}
REQUIREMENTS = {
    "rimmugygur": "Nátttröllið sigrað einu sinni",
    "bogi": "Jólakötturinn sigraður einu sinni",
    "fotbitur": "Grýla sigruð einu sinni",
}

EYE = "#FFFFFF"

SPRITES = {
    "w_rimmugygur": [
        "................",
        "................",
        "..........sss...",
        ".........sssss..",
        "........wssssss.",
        ".......nwssssss.",
        "......nnwsssss..",
        ".....nn...sss...",
        "....nn..........",
        "...nn...........",
        "..nn............",
        ".nn.............",
        ".n..............",
        "................",
        "................",
        "................",
    ],
    "w_bogi": [
        "................",
        "................",
        ".......Tg.......",
        "......n.g.......",
        ".....n..g.......",
        "....n...g.......",
        "....n...g.......",
        "...nT...g.......",
        "...nT...g.......",
        "....n...g.......",
        "....n...g.......",
        ".....n..g.......",
        "......n.g.......",
        ".......Tg.......",
        "................",
        "................",
    ],
    "w_fotbitur": [
        "................",
        "................",
        ".............s..",
        "............sw..",
        "...........sws..",
        "..........sws...",
        ".........sws....",
        "........sws.....",
        ".......sws......",
        "...yy.sws.......",
        "....yysw........",
        ".....yy.........",
        "....nyyy........",
        "...nn...........",
        "..nn............",
        "................",
    ],
    "w_or": [
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "..w..........s..",
        "...wTTTTTTTTTss.",
        "..w..........s..",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "w_skjoldur": [
        "................",
        "................",
        ".....gggggg.....",
        "....gbbbbbbg....",
        "...gbbbbbbbbg...",
        "..gbbbbbbbbbbg..",
        "..gbbbbssbbbbg..",
        "..gbbbsyysbbbg..",
        "..gbbbsyysbbbg..",
        "..gbbbbssbbbbg..",
        "..gbbbbbbbbbbg..",
        "...gbbbbbbbbg...",
        "....gbbbbbbg....",
        ".....gggggg.....",
        "................",
        "................",
    ],
    # ── Vopn í hendi (V11): _e 16 × 7, _ne 12 × 12 ──
    "hw_rimmugygur_e": [
        "............sss.",
        "...........sssss",
        "...........wssss",
        "nnnnnnnnnnnwssss",
        "...........wssss",
        "...........sssss",
        "............sss.",
    ],
    "hw_rimmugygur_ne": [
        ".......ss...",
        "......ssss..",
        "......sssss.",
        ".......wssss",
        "......nw.sss",
        ".....n....s.",
        "....n.......",
        "...n........",
        "..n.........",
        ".n..........",
        "n...........",
        "n...........",
    ],
    # Bogi 7 × 15 og 12 × 12: boginn þvert á miðunarátt, ör á streng
    "hw_bogi_e": [
        ".n.....",
        ".gn....",
        ".g.n...",
        ".g..n..",
        ".g..n..",
        ".g...n.",
        ".g...T.",
        "TTTTTTs",
        ".g...T.",
        ".g...n.",
        ".g..n..",
        ".g..n..",
        ".g.n...",
        ".gn....",
        ".n.....",
    ],
    "hw_bogi_ne": [
        "............",
        "..n.........",
        "...n.....s..",
        "....n...T...",
        ".....n.T....",
        "......T.....",
        ".....T.n....",
        "....T...n...",
        "...T.....n..",
        "..T.......n.",
        ".T..........",
        "T...........",
    ],
    # Fótbítur 14 × 5 og 10 × 10: sverðið (skjöldurinn sést ekki í hendi)
    "hw_fotbitur_e": [
        "..............",
        "...ysssssssss.",
        "nnyywwwwwwwwws",
        "...ysssssssss.",
        "..............",
    ],
    "hw_fotbitur_ne": [
        "........ss",
        ".......sws",
        "......sws.",
        ".....sws..",
        "....sws...",
        "..y.ws....",
        "...yy.....",
        "..nyy.....",
        ".n..y.....",
        "n.........",
    ],
}


def grids():
    return {name: dict(eye=EYE, grid=list(rows)) for name, rows in SPRITES.items()}


def register(reg):
    reg.sprites(grids())
    for wid in WEAPON_ORDER:
        reg.weapon(wid, CLASSES[wid], copy.deepcopy(CONFIG[wid]), NAMES[wid], STYLES[wid],
                   REQUIREMENTS[wid], unlock=None)
