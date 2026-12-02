"""V46 · Game feel II og minna svart (PLAN-V3.md, V46): efni pakkans.

Einingin flytur ekki inn pygame (X17). Hún skráir:

- `PARTICLES` (config): átta nýjar agnaforskriftir (14 → 22). Lögun þeirra (dreifing,
  drag, ris, litir) er í `render/particles.py::PRESETS` (kafli „V46“); kveikjurnar í
  `addons/vfx.py`. Rautt er ekki notað.
- `dmg_moon` (EXTRA_SPRITES, 5 × 5): tunglið við gráa damage-tölu (högg á veru utan ljóss
  bítur hálft).
"""

PARTICLES_NEW = {
    "dust_step": {"count": 4, "speed": (10, 40), "life_ms": (250, 450), "size": 2},
    "spark_wall": {"count": 5, "speed": (60, 140), "life_ms": (120, 260), "size": 1},
    "snow_puff": {"count": 10, "speed": (20, 70), "life_ms": (400, 700), "size": 2},
    "ash_puff": {"count": 10, "speed": (15, 60), "life_ms": (500, 900), "size": 2},
    "ecto": {"count": "6/s", "speed": (4, 12), "life_ms": (400, 800), "size": 1},
    "bone_chip": {"count": 6, "speed": (50, 120), "life_ms": (300, 550), "size": 1},
    "coin_burst": {"count": 6, "speed": (60, 120), "life_ms": (500, 800), "size": 2},
    "heal": {"count": 10, "speed": (10, 30), "life_ms": (500, 800), "size": 1},
}

DMG_MOON = dict(eye="#FFFFFF", grid=[
    ".ggg.",
    "gg...",
    "g....",
    "gg...",
    ".ggg.",
])

SPRITES = {"dmg_moon": DMG_MOON}


def register(reg):
    reg.config("PARTICLES", {k: dict(v) for k, v in PARTICLES_NEW.items()})
    reg.sprites(dict(SPRITES))
