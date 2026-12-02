"""V41 · Saga í myndum, skipti og endir (PLAN-V3.md, V41): efni pakkans.

Textarnir eru orðréttir úr pakkalýsingunni (samþykktir í verklýsingu aðallotu):

- `strings.SAGA["intro_4"]`: fjórða mynd upphafsatriðisins (`states/intro.py`); myndir 1–3
  nota `strings.STORY[0..2]` orðrétt.
- `strings.SAGA["floor_title"]`: „{n}. hæð“ á spjaldinu milli hæða (`render/transitions.py`).
- `strings.SAGA["floor_lines"]`: lína hverrar hæðar á spjaldinu, eftir biome-id.
- Gridin `emblem_hraun` (glóandi sprunga í stuðlabergi), `emblem_is` (grýlukerti) og
  `emblem_hellir` (pottur yfir eldi), 32 × 32, merki hæðar á spjaldinu (×4); í
  `EXTRA_SPRITES` gegnum `reg.sprites`, ekki í `BootState`-listanum.

Einingin flytur ekki inn pygame (X17).
"""

SAGA = {
    "intro_4": "Farðu niður og sæktu hana.",
    "floor_title": "{n}. hæð",
    "floor_lines": {
        "hraun": "Hraunið man enn eldinn.",
        "is": "Kuldinn étur ljósið.",
        "hellir": "Hér býr hún.",
    },
}

# Merki hæðanna (32 × 32; smíðuð í build/v41/make_emblems.py). Engir `*`-pixlar.
GRIDS = {
    "emblem_hraun": dict(eye="#FFFFFF", grid=[
        "................................",
        "................................",
        "................................",
        "................................",
        "..........ggggg.................",
        ".........ggsssgg................",
        ".........xGGGGRoyoRggg..........",
        "...ggggg.GxxxxRoYoRssgg.........",
        "..ggsssggGxxxRoYoRGGGGK.........",
        "..xGGGGGKGxxxRoyoRxxxKk.ggggg...",
        "..GxxxxKkGxxRoYoRxxxxKkggsssgg..",
        "..GxxxxKkGxxRoYoRxxxxKkxGGGGGK..",
        "..GxxxxKkGxxxRoyoRxxxKkGxxxxKk..",
        "..GxxxxKkGKKKKRoYoRxxKkGxxxxKk..",
        "..GxxxxKkGxxxxKRoYoRxKkGxxxxKk..",
        "..GxxxxKkGxxxxKRoyoRKKkGxxxxKk..",
        "..GKKKKKkGxxxxKkRoYoRKkGxxxxKk..",
        "..GxxxxKkGxxxxKkRoYoRKkGxxxxKk..",
        "..GxxxxKkGxxxxKRoyoRxKkGKKKKKk..",
        "..GxxxxKkGxxxxRoYoRxxKkGxxxxKk..",
        "..GxxxxKkGxxxxRoYoRxxKkGxxxxKk..",
        "..GxxxxKkGKKKRoyoRxxxKkGxxxxKk..",
        "..GxxxxKkGxxxRoYoRxxxKkGxxxxKk..",
        "..GxxxxKkGxxxxRoYoRKKKkGxxxxKk..",
        "..GKKKKKkGxxxxKRoyoRxKkGxxxxKk..",
        "..GxxxxKkGxxxxKRoYoRxKkGxxxxKk..",
        "..GxxxxKkGxxxxRoYoRxxKkGKKKKKk..",
        "..GxxxxKkGxxxRoyoRxxxKkGxxxxKk..",
        "..GxxxxKkGxxxRoYoRxxxKkGxxxxKk..",
        "..GxxxxKkGKKKoooyoooxKkGxxxxKk..",
        "kkkkkkkkkkkRrRrRrRrRrRkkkkkkkkkk",
        "kkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk",
    ]),
    "emblem_is": dict(eye="#FFFFFF", grid=[
        "................................",
        "................................",
        "...wwwwwwwwwwwwwwwwwwwwwwwwww...",
        ".wwwwwwwwwwwwwwwwwwwwwwwwwwwwww.",
        "BccccccccccccccccccccccccccccccB",
        "BCCwCCCCwCCCCwCCCCwCCCCwCCCCwCCB",
        "BCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCB",
        "BCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCB",
        "BbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbB",
        "..wccC..wcccC..wccC.wccccC.wccC.",
        "..wccC..wcccC..wccC.wccccC.wccC.",
        "..wccC..wcccC..wccC.wccccC.wccC.",
        "..wcC...wcccC..wcC..wccccC.wcC..",
        "..wcC...wccC...wcC..wcccC..wcC..",
        "...wC...wccC...wcC..wcccC..wcC..",
        "...wC...wccC....wC..wcccC..wcC..",
        "...c.....wcC....wC...wccC...wC..",
        "...c.....wcC....wC...wccC...wC..",
        ".........wcC....c....wccC...wC..",
        "...c.....wC.....c....wccC...c...",
        ".........wC.....c....wcC....c...",
        ".........wC..........wcC....c...",
        ".........wC.....c....wcC........",
        "..........c...........wC....c...",
        "..........c...........wC........",
        "..........c...........wC........",
        "......................wC........",
        "..........c...........c.........",
        "......................c.........",
        "......................c.........",
        "................................",
        "......................c.........",
    ]),
    "emblem_hellir": dict(eye="#FFFFFF", grid=[
        "................g...............",
        "...............g................",
        "................g...............",
        "...............g................",
        "................g...............",
        "...............g................",
        ".........GGGGGGGGGGGGGG.........",
        "........G..............G........",
        "......GGggggggggggggggggGG......",
        "......KKKrRRrRRrRRrRRrRKKK......",
        "......kGGxxxxxxxxxxxxxxKKk......",
        ".....kGGxxxxxxxxxxxxxxxxKKk.....",
        "....kGGxxxxxxxxxxxxxxxxxxKKk....",
        "....kGGxxxxxxxxxxxxxxxxxxKKk....",
        "....kGGxxxxxxxxxxxxxxxxxxKKk....",
        "....kGGxxxxxxxxxxxxxxxxxxKKk....",
        ".....kGGxxxxxxxxxxxxxxxxKKk.....",
        ".....kGGxxxxxxxxxxxxxxxxKKk.....",
        "......kxxxxxxxxxxxxxxxxKKk......",
        ".......kxxxxxxxxxxxxxxKKk.......",
        ".........kxNNNNNNNNNNKk.........",
        ".............r....r.............",
        "............ro.r.orr............",
        "...........royooryo.r...........",
        "..........royYyoyYyor...........",
        "..........oyYYyyYYyoor..........",
        ".........royyYYYYyyoor..........",
        "......NNNNnNNNNnNNNNnNNNNn......",
        ".......nnnnnnnnnnnnnnnnnn.......",
        "........NNNNNNNNNNNNNNNN........",
        "....kkkkkkkkkkkkkkkkkkkkkkkk....",
        "................................",
    ]),
}


def register(reg):
    reg.strings("SAGA", SAGA)
    reg.sprites(GRIDS)
