"""V29 · Sex nýjar verur og óvættaval (PLAN-V3.md, V29): efni pakkans.

- Sex nýjar verur, tvær á hæð, skráðar með `reg.enemy(...)` (klasi sem strengur
  "eining:Klasi", X17: pakkinn flytur ekki inn pygame), hver með regluspjald (textar
  aðallotunnar úr tools/v3/efni_V29.md, orðréttir), grid í EXTRA_SPRITES, vægi í
  `WAVES["pools"]` og opnun (`unlock=`, V21).
- Hámörkin: `config.WAVES["caps"].setdefault(id, n)` fyrir hverja veru (`reg.enemy` tekur
  ekki hámark og `reg.config` bætir aðeins við lyklum á efsta stigi). Sé lykillinn þegar
  til kastar `register` ValueError ÁÐUR en nokkuð er skráð.
- `config.ROTATION`: tölur óvættavalsins (world/rotation.py les þær héðan; sjálfgildin
  eru þar líka).
- `strings.ROTATION`: borði óvættavalsins „Á kreiki: {names}“ (addons/v29_verur.py) og
  fulli listinn í pásu „Á kreiki í nótt: {names}“ (states/pause.py; samsetning bylgju 6).

Hreyfistílar (`"hover"` Svipur og Bjúgnakrækir, `"heavy"` Skeljaskrímsli og Skyrgámur)
eru settir í render.anim.STYLES í einingum veranna sjálfra: `reg.enemy(anim=...)` flytur
inn render.anim og þar með pygame (X17).
"""

# ── Óvættavalið (sömu sjálfgildi og world/rotation.ROTATION; pakkinn flytur ekki inn
# world/, próf pakkans bera þau saman) ──
ROTATION = {"signature": {1: "draugur", 2: "nykur", 3: "stufur"},
            "others": {1: 3, 2: 4, 3: 4}, "salt": 0x0E77A}

# ── Tölur veranna (stillanlegar; próf lesa þær úr config.ENEMIES) ──
ENEMIES = {
    # 1. hæð
    "afturganga": {
        "cls": "Afturganga", "biome": 1, "hp": 20, "speed": 42, "damage": 1, "radius": 6,
        "threat": 2, "silver": (2, 3), "size": 16, "windup_ms": 400, "hit_range": 18,
        "recover_ms": 500, "rise_ms": 2500, "rise_warn_ms": 800, "rise_hp_frac": 0.5,
    },
    "hverafugl": {
        "cls": "Hverafugl", "biome": 1, "hp": 18, "speed": 0, "damage": 1, "radius": 5,
        "threat": 2, "silver": (2, 3), "size": 16, "windup_ms": 500, "spew_px": 110,
        "spew_width": 8, "spew_delay_ms": 200, "spew_active_ms": 150,
        "dive_every_ms": 2500, "up_ms": 1200, "surface_px": 160, "surface_min_px": 24,
        "min_cracks": 2,
    },
    # 2. hæð
    "svipur": {
        "cls": "Svipur", "biome": 2, "hp": 26, "speed": 65, "damage": 1, "radius": 6,
        "threat": 2, "silver": (3, 4), "size": 16, "windup_ms": 500, "hit_range": 16,
        "shown_ms": 2000, "gone_ms": 2000, "appear_px": (16, 28),
    },
    "skeljaskrimsli": {
        "cls": "Skeljaskrimsli", "biome": 2, "hp": 70, "speed": 36, "damage": 2,
        "radius": 9, "threat": 3, "silver": (4, 6), "size": 24, "windup_ms": 700,
        "arc_deg": 120, "hit_range": 26, "recover_ms": 700, "back_deg": 100,
        "front_hit": 1, "turn_dps": 110, "face_deg": 30,
    },
    # 3. hæð
    "bjugnakraekir": {
        "cls": "Bjugnakraekir", "biome": 3, "hp": 45, "speed": 40, "damage": 1,
        "radius": 6, "threat": 3, "silver": (3, 5), "size": 16, "windup_ms": 700,
        "hit_range": 20, "hang_ms": 3500, "down_ms": 2000, "climb_ms": 400,
        "hang_lift_px": 22,
    },
    "skyrgamur": {
        "cls": "Skyrgamur", "biome": 3, "hp": 80, "speed": 34, "damage": 1, "radius": 9,
        "threat": 3, "silver": (4, 6), "size": 24, "windup_ms": 700, "hit_range": 22,
        "throw_min_px": 60, "throw_max_px": 150, "throw_cd_ms": 2600,
        "puddle_r": 24, "puddle_ms": 4000, "puddle_slow": 0.35, "recover_ms": 400,
    },
}

FLOORS = {"afturganga": 1, "hverafugl": 1, "svipur": 2, "skeljaskrimsli": 2,
          "bjugnakraekir": 3, "skyrgamur": 3}
WEIGHTS = {eid: 2 for eid in ENEMIES}                  # vægi í pool hæðarinnar
CAPS = {"afturganga": 3, "hverafugl": 2, "svipur": 2, "skeljaskrimsli": 2,
        "bjugnakraekir": 2, "skyrgamur": 2}
UNLOCKS = {"afturganga": "draugar10", "hverafugl": "daybreak", "svipur": "boli_slain",
           "skeljaskrimsli": "knitting", "bjugnakraekir": "floor3", "skyrgamur": "dancer"}

# ── Textar aðallotunnar (tools/v3/efni_V29.md), orðréttir ──
NAMES = {"afturganga": "Afturganga", "hverafugl": "Hverafugl", "svipur": "Svipur",
         "skeljaskrimsli": "Skeljaskrímsli", "bjugnakraekir": "Bjúgnakrækir",
         "skyrgamur": "Skyrgámur"}
CARDS = {
    "afturganga": ("Afturganga",
                   "Hún rís aftur í myrkri. Felldu hana í ljósi eldstæðis eða Blossa."),
    "hverafugl": ("Hverafugl",
                  "Hann kemur upp úr glóandi sprungum og spýr. Sláðu meðan hann er uppi."),
    "svipur": ("Svipur",
               "Hann hverfur og birtist við hlið þér með höggi. Sláðu meðan hann sést."),
    "skeljaskrimsli": ("Skeljaskrímsli",
                       "Skelin ver það að framan. Komdu aftan að því eða vankaðu það "
                       "með Blossa."),
    "bjugnakraekir": ("Bjúgnakrækir",
                      "Hann hangir í rjáfrinu og lætur sig falla. Forðastu skuggann og "
                      "sláðu svo."),
    "skyrgamur": ("Skyrgámur",
                  "Hann kastar skyri sem hægir á þér. Stattu ekki í pollinum."),
}
ROTATION_TEXT = {
    "banner": "Á kreiki: {names}",              # ── samsetning bylgju 6 (V29 A1): mest 648 px
    "pause": "Á kreiki í nótt: {names}",        # fulli listinn í pásu
    "sep": ", ",
    "last": " og ",
    "more": " o.fl.",
}

# ── Grid (16 × 16 og 24 × 24, snið sprites.py; "*" eru augun) ──
SPRITES = {
    "afturganga": dict(eye="#B9BED0", grid=[
        "................",
        ".....uuuuu......",
        "....uUuuuUu.....",
        "....u*uuu*u.....",
        "....uuuUuuu.....",
        ".....uGGGu......",
        "...ggssssssg....",
        "..gsssgssssgg...",
        "..u.ssgssss.u...",
        "..u.sssgsss.u...",
        ".uu.sssgsss.uu..",
        "....ssssgss.....",
        "....sss.sss.....",
        "....NN...NN.....",
        "....Nn...nN.....",
        "................",
    ]),
    "hverafugl": dict(eye="#FFD166", grid=[
        "................",
        "................",
        "......ccc.......",
        ".....cCCCc......",
        "....cC*CCCoo....",
        "....cCCCCCo.....",
        ".....cCCCc......",
        "..b..cCCCCc.....",
        "..bbcCCCCCCc....",
        "...bCCCbCCCCc...",
        "...bCCbbbCCCc...",
        "....bCCCCCCc....",
        ".....bbCCCb.....",
        "......o..o......",
        ".....oo..oo.....",
        "................",
    ]),
    "svipur": dict(eye="#FFFFFF", grid=[
        "................",
        "......pppp......",
        ".....pPPPPp.....",
        "....pPwwwwPp....",
        "....pw*ww*wp....",
        "....pwwwwwwp....",
        ".....pwGGwp.....",
        "....ppPwwPpp....",
        "...pPPPwwPPPp...",
        "..pP.PPwwPP.Pp..",
        "..p..PPPPPP..p..",
        ".....PPPPPP.....",
        "......PPPP.p....",
        ".....p.PP..p....",
        "....p...p...p...",
        "................",
    ]),
    "skeljaskrimsli": dict(eye="#7FD3E8", grid=[
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "..........GGGGGG........",
        "........GGgggggGGG......",
        ".......GgsgggsgggGG.....",
        "......GgggsgggsgggGG....",
        ".CC..GgsgggsgggsgggG..C.",
        "CcC.GggggsgggsgggggGCcC.",
        "CcCCGgsgggsgggsgggsGCcCC",
        ".CcCGGgggggggggggggGGcC.",
        "..CCCGGGGGGGGGGGGGGGCCC.",
        "....CC**CCCCCCCCCCCCC...",
        "....CCCCCCCCCCCCCCCCC...",
        ".....CCCCCCCCCCCCCCC....",
        "......c.c.c....c.c.c....",
        ".....c..c..c..c..c..c...",
        "........................",
        "........................",
        "........................",
        "........................",
    ]),
    "bjugnakraekir": dict(eye="#FFF1B8", grid=[
        "................",
        "......rrr.......",
        ".....rRRRr..w...",
        "....rRRRRRrr....",
        "....wwwwwwww....",
        "....h*hhhh*h....",
        "....hhhhhhhh....",
        "...wwwhhhhwww...",
        "...wwwwwwwwww...",
        "..HNwwwwwwwwNH..",
        "..HNNwwwwwwNNH..",
        "..H.NNNNNNNN.H..",
        "....NNNNNNNN....",
        "....NN....NN....",
        "....xx....xx....",
        "................",
    ]),
    "skyrgamur": dict(eye="#FFF1B8", grid=[
        "........................",
        "........................",
        "..........rrrr..........",
        ".........rRRRRr.........",
        "........rRRRRRRr..w.....",
        ".......rRRRRRRRRrr......",
        ".......wwwwwwwwwww......",
        ".......hh*hhhh*hhh......",
        ".......hhhhhHhhhhh......",
        "......wwwhhwwhhwwww.....",
        ".....wwwwwwwwwwwwwww....",
        "....NNwwwwwwwwwwwwwNN...",
        "...NNNNwwwwwwwwwwwNNNN..",
        "..hNNNNNNNwwwwwNNNNNNNh.",
        "..hNNNNNNNNNNNNNNNNNNsh.",
        "...NNNNNNNNNNNNNNNNNswws",
        "...NNNNnnnnnnnnnNNNNswws",
        "....NNNnnnnnnnnnNNNNsGGs",
        "....NNNNNNNNNNNNNNNN.ss.",
        ".....NNNN.....NNNN......",
        ".....NNNN.....NNNN......",
        ".....xxxx.....xxxx......",
        "........................",
        "........................",
    ]),
}


def _classes():
    """Klasar veranna sem strengir "eining:Klasi" (X17)."""
    return {eid: f"entities.enemies.{eid}:{cfg['cls']}" for eid, cfg in ENEMIES.items()}


def register(reg):
    caps = reg.targets.config.WAVES["caps"]
    taken = [eid for eid in CAPS if eid in caps]
    if taken:
        raise ValueError(f"V29: hámark er þegar til í config.WAVES['caps'] fyrir {taken}")
    classes = _classes()
    for eid, cfg in ENEMIES.items():
        reg.enemy(eid, classes[eid], dict(cfg), NAMES[eid], card=CARDS[eid],
                  sprites={eid: SPRITES[eid]}, pools={FLOORS[eid]: WEIGHTS[eid]},
                  unlock=UNLOCKS[eid])
    for eid, n in CAPS.items():
        caps.setdefault(eid, n)
    reg.config("ROTATION", {k: (dict(v) if isinstance(v, dict) else v)
                            for k, v in ROTATION.items()})
    reg.strings("ROTATION", dict(ROTATION_TEXT))
