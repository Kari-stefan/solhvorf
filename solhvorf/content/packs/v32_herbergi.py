"""V32 · Herbergi með lögun og afbrigði (PLAN-V3.md, V32): efni pakkans.

- `config.ROOM_TEMPLATES`: líkur sniðmáts (0,85), salt eigin slembiraðar, reglurnar
  (dyr, miðja, minnst 60 gólf-tiles) og rúmfræði sniðmátanna sjö. `world/templates.py`
  les töfluna (TEMPLATES hér er sama tafla, svo hreinar prófanir án efnisskrár sjái hana).
- `config.ROOM_VARIANTS`: afbrigðin þrjú (Blótsteinn, Álagablettur, Leyniherbergi) með
  tíðni hæða, tölum fórnanna, álaganna og leyniherbergisins. `world/variants.py`,
  `states/altar.py`, `states/run.py` (start_curse_fight) og `addons/v32_herbergi.py`
  lesa hana.
- `strings.ROOM_VARIANTS`: textar (orðréttir úr pakkalýsingunni; „Ganga burt“ er viðbót
  ritara) og `strings.PROMPTS` fær [E]-textana.
- `EXTRA_SPRITES`: Blótsteinninn (16 × 16).
- Opnanir (V21): `reg.unlock("variant", id, afrek, nafn)`: blotsteinn → fylgja5,
  alagablettur → weather, leyniherbergi → flares10.

Flytur ekkert inn (engin pygame, X17).
"""

TEMPLATE_IDS = ("sulnagong", "hringur", "threngsli", "kross", "holmur", "rustir", "vinkill")
VARIANT_IDS = ("blotsteinn", "alagablettur", "leyniherbergi")

TEMPLATES = {
    "chance": 0.85,                 # bardagaherbergi fær sniðmát (viðbót ritara)
    "salt": 0x7E3A,
    "door_clear": 2,                # enginn nýr veggur nær dyra-tile en þetta (Chebyshev)
    "center_clear": 1,              # 3 × 3 miðja (± 1 tile) er laus (nema Hólmur)
    "path_w": 2,                    # 2 × 2 fótspor kemst milli allra dyra og miðju
    "min_floor": 60,                # minnst 60 gólf-tiles eftir
    "ids": TEMPLATE_IDS,
    # ── samsetning bylgju 6 (V32 A) ── minnst min_pillars súlur, annars næsta sniðmát
    "sulnagong": {"pillar": 2, "step": 4, "wall_gap": 2, "min_pillars": 4},
    "hringur": {"pillars": 6, "pillar": 2, "inset": 3},
    "threngsli": {"gap": 3},
    "kross": {"corner": (3, 2)},
    "holmur": {"rock": (4, 3)},
    "rustir": {"stones": (6, 9), "gap": 2},
    "vinkill": {"shrink": 1},       # fjórðungur (⌊w/2⌋ − 1) × (⌊h/2⌋ − 1)
}

VARIANTS = {
    "salt": 0x7A21,
    "blotsteinn": {
        "chance": 0.25,
        "hp_cost": 2, "hp_min": 3, "rune_offer": 3,
        "oil_cost": 40,
        "silver_cost": 50, "max_hp_gain": 2, "max_hp_cap": 10,
    },
    "alagablettur": {
        "chance": 0.40,
        "curses": ("myrkur", "tvofalt", "timi"),
        "dark_light_mult": 0.6,
        "double_budget_mult": 1.5,
        "timed_ms": 45000, "timed_every_ms": 5000, "timed_count": 2, "timed_max": 4,
        "timed_enemy": "sending", "warn_ms": 800,
        "reward_heart": 2, "reward_silver": (25, 35), "page_chance": 0.5,
        "radius_px": 10,            # bletturinn (útlit og E-fjarlægð fer eftir interact_radius)
    },
    "leyniherbergi": {
        "chance": 0.35,
        "size": (5, 4),
        "flare_px": 80, "hits": 3, "hit_px": 34, "hit_deg": 75,
        "fylgja_px": 130, "door_clear": 2,
        "rewards": (("silver", 40), ("heart_oil", 30), ("runes", 20), ("gift", 10)),
        "silver": 60, "heart": 2, "oil": 30, "rune_offer": 2,
    },
}

UNLOCKS = {"blotsteinn": "fylgja5", "alagablettur": "weather", "leyniherbergi": "flares10"}

STRINGS = {
    "names": {"blotsteinn": "Blótsteinn", "alagablettur": "Álagablettur",
              "leyniherbergi": "Leyniherbergi"},
    "altar_title": "Blótsteinn",
    "altar_options": {"hp": "Fórna 2 lífum", "oil": "Fórna 40 lýsi",
                      "silver": "Fórna 50 silfri", "leave": "Ganga burt"},
    "altar_hint": "[1] [2] [3] fórna · [Esc] ganga burt",
}

PROMPTS = {
    "v32_altar": "[E] Færa fórn",
    "v32_curse": "[E] Rjúfa álögin",
    "v32_runes": "[E] Lesa rúnir",
    "v32_gift": "[E] Þiggja gjöf",
}

SPRITES = {
    # Blótsteinn: lág steinhella á tveimur steinum, dökk skál með glóð í miðju
    "v32_blotsteinn": dict(eye="#FFD166", grid=[
        "................",
        "................",
        "................",
        "................",
        "................",
        "...ssssssssss...",
        "..sggggKKggggs..",
        ".sgggKK**KKgggs.",
        ".gggggKKKKggggg.",
        ".GgggggggggggggG",
        "..GGGGGGGGGGGGG.",
        "..GgG.......GgG.",
        "..GgG.......GgG.",
        "..GxG.......GxG.",
        "..xxx.......xxx.",
        "................",
    ]),
}


def register(reg):
    reg.config("ROOM_TEMPLATES", dict(TEMPLATES))
    reg.config("ROOM_VARIANTS", dict(VARIANTS))
    reg.strings("ROOM_VARIANTS", dict(STRINGS))
    reg.strings("PROMPTS", dict(PROMPTS))
    reg.sprites(SPRITES)
    for vid, aid in UNLOCKS.items():
        reg.unlock("variant", vid, aid, STRINGS["names"][vid])
