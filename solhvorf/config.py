"""SÓLHVÖRF: öll föst gildi leiksins.

Engin tala er harðkóðuð annars staðar í kóðanum.
Einingar: px, px/s, ms og gráður nema annað sé
tekið fram. Hnit eru í heims-px (640 × 360 sýn)
nema í UI (1280 × 720). Texti er í strings.py
og sprites í sprites.py."""

# ── Almennt ────────────────────────────────────────
TITLE = "SÓLHVÖRF"
from ._version import __version__ as VERSION  # noqa: E402  (v3 · V31: eitt útgáfunúmer)
DEBUG = False
SAVE_PATH = "save/save.json"   # v3 · V08: eldri slóð (afrituð í notendamöppu, core/paths.py)
SAVE_VERSION = 2               # v3 · V08: 1 → 2 (eina útgáfuhækkunin; migrate_1_to_2)
RUN_HISTORY_MAX = 20

# ── Skjár og lykkja ────────────────────────────────
WINDOW = (1280, 720)
VIEW = (640, 360)
SCALE = 2
FPS = 60
FIXED_DT = 1 / 60
MAX_STEPS_PER_FRAME = 5
MAX_FRAME_DT = 0.25

# ── Heimur og kortagerð ────────────────────────────
TILE = 16
WORLD = {
    "floor_w": 80, "floor_h": 48, "rooms": 10,
    "room_min": (11, 8), "room_max": (20, 13),
    "leaf_min": (15, 12), "hall": (26, 16),
    "corridor_w": 2, "door_w": 2, "max_tries": 200,
    "fallback_seed": 20261221, "pillars": (1, 4),
    "barrels": (3, 4),
    "brazier_count": {
        "start": 1, "combat": 2, "elite": 2,
        "chest": 1, "rune": 1, "merchant": 1,
        "boss": 4,
    },
    "min_start_boss_rooms": 3, "fov_tiles": 12,
}
SEED_MIX = (1000003, 10007, 4294967296)
ROOM_TYPES = [
    "start", "combat", "elite", "chest", "rune",
    "merchant", "boss",
]
BIOMES = {
    "hraun": {
        "boss": "natttroll", "floor": "#544C63",
        "floor2": "#4B4459", "wall": "#75698A",
        "edge": "#3A3348", "accent": "#F08A3C",
        "ambient": (74, 66, 98),
        "particle_color": "#FFA046", "prelit": 1,
        "crack_one_in": 41, "crack_light": 20,
        "crack_damage": 1, "crack_grace_ms": 600,
    },
    "is": {
        "boss": "jolakottur", "floor": "#4F7EA6",
        "floor2": "#46739A", "wall": "#8FC3DC",
        "edge": "#2F5878", "accent": "#7FD3E8",
        "ambient": (58, 78, 106),
        "particle_color": "#E6F5FF", "prelit": 1,
        "ice_block": (5, 4), "ice_mod": 3,
        "ice_accel": 0.1,
    },
    "hellir": {
        "boss": "gryla", "floor": "#4D5A52",
        "floor2": "#455148", "wall": "#6F7F72",
        "edge": "#323C35", "accent": "#5FBF7A",
        "ambient": (58, 72, 62),
        "particle_color": "#969F96", "prelit": 0,
    },
}

# ── Leikmaður, lampi, Blossi ───────────────────────
PLAYER = {
    "max_hp": 6, "hp_cap": 10, "speed": 90,
    "radius": 5, "iframes_ms": 800,
    "hurt_knockback_px": 14, "dash_distance": 64,
    "dash_ms": 160, "dash_iframes_ms": 180,
    "dash_cooldown_ms": 900, "input_buffer_ms": 120,
    "pickup_radius": 14, "magnet_radius": 40,
    "magnet_speed": 240, "interact_radius": 22,
    "ice_accel": 0.1, "lava_grace_ms": 600,
}
LAMP = {
    "max_oil": 100, "start_oil": 100,
    "drain_per_s": 0.4, "radius_min": 40,
    "radius_max": 120, "low_oil": 20,
    "flicker_px": 2, "flicker_ms": 100,
    "melee_gain": 1, "drop_chance": 0.2,
    "drop_oil": 6, "barrel_oil": 30,
    "brazier_cost": 10, "brazier_radius": 64,
    "dark_speed_mult": 1.25, "shadow_delay_ms": 8000,
    "color": (255, 196, 124),
    "brazier_color": (255, 150, 90),
}
FLARE = {
    "cost": 25, "radius": 80, "stun_ms": 1500,
    "cooldown_ms": 3000, "light_ms": 400,
    "draugur_damage": 10, "blind_ms": 4000,
    "shadow_flee_ms": 6000, "reveal_ms": 3000,
    "color": (255, 240, 200),
}

# ── Vopn ───────────────────────────────────────────
WEAPONS = {
    "atgeir": {
        "cls": "Atgeir", "cost": 0, "requires": None,
        "lmb": {
            "damage": 12, "interval_ms": 420,
            "arc": 110, "range": 30,
            "knockback_px": 10, "oil": 1,
        },
        "rmb": {
            "damage": 20, "cost": 8, "speed": 260,
            "range": 220, "pierce": 99, "radius": 4,
            "cooldown_ms": 900,
        },
    },
    "sax": {
        "cls": "Sax", "cost": 150, "requires": None,
        "lmb": {
            "damage": [8, 8, 14], "interval_ms": 240,
            "combo_window_ms": 500, "arc": 80,
            "range": 22, "knockback_px": 4, "oil": 1,
        },
        "rmb": {
            "damage": 7, "cost": 6, "count": 3,
            "spread": 24, "speed": 300, "range": 160,
            "pierce": 1, "radius": 3,
            "cooldown_ms": 600,
        },
        "dash_cooldown_mult": 0.8,
    },
    "slongva": {
        "cls": "Slongva", "cost": 250,
        "requires": "natttroll",
        "lmb": {
            "damage": 9, "interval_ms": 380,
            "speed": 280, "range": 190, "pierce": 1,
            "radius": 3, "oil": 0,
        },
        "rmb": {
            "damage": 26, "cost": 12, "speed": 240,
            "range": 200, "blast_radius": 28,
            "light_ms": 1000, "radius": 4,
            "cooldown_ms": 1200,
        },
        "drop_chance": 0.3,
    },
    "stafur": {
        "cls": "Galdrastafur", "cost": 350,
        "requires": "jolakottur",
        "lmb": {
            "damage": 7, "interval_ms": 300,
            "arc": 60, "range": 36,
            "knockback_px": 2, "oil": 2,
        },
        "rmb": {
            "damage": 24, "cost": 10, "speed": 200,
            "range": 240, "pierce": 3, "radius": 4,
            "light_radius": 30, "cooldown_ms": 800,
        },
        "flare_discount": 5,
    },
}

# ── Rúnir ──────────────────────────────────────────
RARITY_WEIGHTS = {
    "common": 60, "rare": 30, "mighty": 10,
}
RARITY_COLORS = {
    "common": "#B9BED0", "rare": "#7FD3E8",
    "mighty": "#FFD166",
}
RUNES = {
    "fe": {
        "cls": "StatRune", "rarity": "common",
        "stat": "silver_mult", "add": 0.5,
    },
    "ur": {
        "cls": "StatRune", "rarity": "common",
        "stat": "drain_mult", "mul": 0.8,
    },
    "thurs": {
        "cls": "StatRune", "rarity": "rare",
        "stat": "max_hp", "add": 2, "heal": 2,
    },
    "oss": {
        "cls": "StatRune", "rarity": "common",
        "stat": "flare_cost", "set": 15,
    },
    "reid": {
        "cls": "StatRune", "rarity": "common",
        "stat": "speed_mult", "add": 0.12,
    },
    "kaun": {
        "cls": "CritRune", "rarity": "rare",
        "chance": 0.2,
    },
    "hagall": {
        "cls": "HailRune", "rarity": "rare",
        "damage": 12, "radius": 24,
    },
    "naud": {
        "cls": "NeedRune", "rarity": "rare", "hp": 2,
        "damage": 0.3, "speed": 0.15,
    },
    "iss": {
        "cls": "FrostRune", "rarity": "common",
        "slow": 0.3, "ms": 1500,
    },
    "ar": {
        "cls": "HarvestRune", "rarity": "common",
        "heal": 2,
    },
    "sol": {
        "cls": "StatRune", "rarity": "common",
        "stat": "light_mult", "add": 0.2,
    },
    "tyr": {
        "cls": "StatRune", "rarity": "rare",
        "stat": "melee_bonus", "add": 0.2,
    },
    "bjarkan": {
        "cls": "StatRune", "rarity": "common",
        "stat": "barrel_oil", "set": 45,
    },
    "madur": {
        "cls": "ReviveRune", "rarity": "mighty",
        "hp": 4,
    },
    "logur": {
        "cls": "StatRune", "rarity": "common",
        "stat": "dash_cd_mult", "mul": 0.7,
    },
    "yr": {
        "cls": "StatRune", "rarity": "rare",
        "stat": "special_cost_mult", "mul": 0.7,
        "proj_speed": 0.25,
    },
    "aegishjalmur": {
        "cls": "TerrorRune", "rarity": "mighty",
        "flee_ms": 3000, "cooldown_ms": 2000,
    },
    "vegvisir": {
        "cls": "WayfinderRune", "rarity": "mighty",
    },
}
RUNE_OFFERS = {
    "boss": 3, "rune_stone": 2, "merchant": 1,
}
RUNE_GLYPHS = {
    "fe": [(1, 0, 1, 6), (1, 2, 4, 0), (1, 4, 4, 2)],
    "ur": [(1, 6, 1, 0), (1, 0, 4, 3), (4, 3, 4, 6)],
    "thurs": [
        (1, 0, 1, 6), (1, 2, 4, 3.5), (4, 3.5, 1, 5),
    ],
    "oss": [
        (2, 0, 2, 6), (0, 3, 4, 1), (0, 5, 4, 3),
    ],
    "reid": [
        (1, 0, 1, 6), (1, 0, 4, 1.5), (4, 1.5, 1, 3),
        (1, 3, 4, 6),
    ],
    "kaun": [(1, 0, 1, 6), (1, 3, 4, 0)],
    "hagall": [
        (2, 0, 2, 6), (0, 1.5, 4, 4.5),
        (4, 1.5, 0, 4.5),
    ],
    "naud": [(2, 0, 2, 6), (0.5, 2, 3.5, 4)],
    "iss": [(2, 0, 2, 6)],
    "ar": [(2, 0, 2, 6), (0.5, 4, 3.5, 2)],
    "sol": [
        (3, 0, 1, 2.5), (1, 2.5, 3, 3.5),
        (3, 3.5, 1, 6),
    ],
    "tyr": [
        (2, 0, 2, 6), (2, 0, 0, 2.5), (2, 0, 4, 2.5),
    ],
    "bjarkan": [
        (1, 0, 1, 6), (1, 0, 4, 1.5), (4, 1.5, 1, 3),
        (1, 3, 4, 4.5), (4, 4.5, 1, 6),
    ],
    "madur": [
        (2, 0, 2, 6), (2, 3, 0, 0), (2, 3, 4, 0),
    ],
    "logur": [(1, 0, 1, 6), (1, 0, 4, 2.5)],
    "yr": [(2, 0, 2, 6), (2, 3, 0, 6), (2, 3, 4, 6)],
    "aegishjalmur": [
        (2, 0, 2, 6), (0, 3, 4, 3), (0.5, 1, 3.5, 5),
        (3.5, 1, 0.5, 5), (1.3, 0.4, 2.7, 0.4),
        (1.3, 5.6, 2.7, 5.6), (0.2, 2.3, 0.2, 3.7),
        (3.8, 2.3, 3.8, 3.7),
    ],
    "vegvisir": [
        (2, 0, 2, 6), (0, 3, 4, 3), (0.5, 1, 3.5, 5),
        (3.5, 1, 0.5, 5), (1.3, 0.4, 2.7, 0.4),
        (0.2, 2.3, 0.2, 3.7), (2, 6, 1.3, 5.3),
        (2, 6, 2.7, 5.3), (4, 3, 3.4, 2.4),
        (4, 3, 3.4, 3.6),
    ],
}

# ── Meta progression og verð ───────────────────────
GARMENTS = {
    "vettlingar": {
        "costs": [40, 90, 160],
        "stat": "damage_bonus", "add": 0.04,
    },
    "hufa": {
        "costs": [40, 90, 160], "stat": "drain_mult",
        "add": -0.05,
    },
    "skor": {
        "costs": [40, 90, 160],
        "stat": "dash_cd_mult", "add": -0.05,
    },
    "sokkar": {
        "costs": [30, 70, 130], "stat": "speed_mult",
        "add": 0.03,
    },
    "trefill": {
        "costs": [30, 70, 130],
        "stat": "silver_mult", "add": 0.1,
    },
    "peysa": {
        "costs": [120, 260], "stat": "max_hp",
        "add": 1,
    },
}
MERCHANT = {
    "flask": {"cost": 20, "oil": 40},
    "heart": {"cost": 30, "hp": 2},
    "rune": {"cost": 60},
}
CHEST = {"silver": (20, 30), "oil": 20}
SILVER = {
    "elite": 15, "boss": [40, 60, 80],
    "kept_on_death": 1.0, "kept_on_victory": 1.0,
    "victory_bonus": 50,
}
HUB = {
    "size_tiles": (20, 12), "player_spawn": (10, 9),
    "amma": (4, 4), "weapon_chest": (15, 4),
    "door": (10, 1), "hearth": (10, 6),
    "interact_radius": 22,
}

# ── Óvinir ─────────────────────────────────────────
ENEMIES = {
    "draugur": {
        "cls": "Draugur", "biome": 1, "hp": 24,
        "speed": 48, "damage": 1, "radius": 6,
        "threat": 1, "silver": (1, 2), "size": 16,
        "windup_ms": 350, "hit_range": 18,
        "recover_ms": 500, "dark_damage_mult": 0.5,
    },
    "tilberi": {
        "cls": "Tilberi", "biome": 1, "hp": 12,
        "speed": 110, "damage": 0, "radius": 5,
        "threat": 1, "silver": (2, 3), "size": 16,
        "steal_oil": 15, "flee_ms": 6000,
        "refund_oil": 20, "flee_speed": 125,
    },
    "utilegumadur": {
        "cls": "Utilegumadur", "biome": 1, "hp": 30,
        "speed": 55, "damage": 1, "radius": 6,
        "threat": 2, "silver": (2, 3), "size": 16,
        "range_min": 90, "range_max": 140,
        "windup_ms": 600, "lock_ms": 450,
        "proj_speed": 200, "proj_range": 260,
        "cooldown_ms": 1800, "flee_dist": 50,
    },
    "nykur": {
        "cls": "Nykur", "biome": 2, "hp": 60,
        "speed": 45, "damage": 2, "radius": 9,
        "threat": 3, "silver": (4, 6), "size": 24,
        "windup_ms": 600, "charge_speed": 280,
        "stun_ms": 1200, "stun_damage_mult": 2.0,
        "trigger_dist": 150,
    },
    "skoffin": {
        "cls": "Skoffin", "biome": 2, "hp": 30,
        "speed": 0, "damage": 1, "radius": 6,
        "threat": 2, "silver": (2, 4), "size": 16,
        "windup_ms": 900, "lock_ms": 600,
        "beam_range": 220, "beam_width": 6,
        "cooldown_ms": 2200, "sight": 240,
    },
    "skotta": {
        "cls": "Skotta", "biome": 2, "hp": 36,
        "speed": 60, "damage": 0, "radius": 6,
        "threat": 3, "silver": (3, 5), "size": 16,
        "range_min": 100, "range_max": 160,
        "windup_ms": 700, "cloud_radius": 36,
        "cloud_ms": 4000, "cloud_drain": 6,
        "cloud_slow": 0.2, "cooldown_ms": 3500,
        "blink_trigger": 60, "blink_dist": 140,
        "blink_cd_ms": 4000,
    },
    "stufur": {
        "cls": "Stufur", "biome": 3, "hp": 10,
        "speed": 120, "damage": 1, "radius": 4,
        "threat": 2, "silver": (1, 1), "size": 16,
        "group": 3, "windup_ms": 250,
        "hit_range": 12, "recover_ms": 400,
        "zigzag_px": 20, "zigzag_ms": 500,
    },
    "hurdaskellir": {
        "cls": "Hurdaskellir", "biome": 3, "hp": 110,
        "speed": 38, "damage": 2, "radius": 9,
        "threat": 4, "silver": (6, 8), "size": 24,
        "windup_ms": 800, "wave_radius": 56,
        "wave_ms": 300, "snuff_radius": 80,
        "recover_ms": 1000, "trigger_dist": 44,
    },
    "ketkrokur": {
        "cls": "Ketkrokur", "biome": 3, "hp": 50,
        "speed": 50, "damage": 1, "radius": 6,
        "threat": 3, "silver": (3, 5), "size": 16,
        "windup_ms": 700, "hook_range": 150,
        "hook_speed": 320, "pull_speed": 260,
        "root_ms": 400, "swing_windup_ms": 300,
        "cooldown_ms": 3000,
    },
    "skuggabaldur": {
        "cls": "Skuggabaldur", "hp": None,
        "speed": 70, "damage": 2, "radius": 6,
        "size": 16, "spawn_dist": 160,
        "hit_cooldown_ms": 1500,
    },
    "kertasnikir": {
        "cls": "Kertasnikir", "hp": 20, "speed": 115,
        "damage": 0, "radius": 5, "size": 16,
        "snuff_ms": 2000, "steal_oil": 15,
        "death_oil": 10,
    },
}
ELITE = {
    "hp_mult": 2.2, "size_mult": 1.25,
    "damage_add": 0, "silver": 15,
    "heart_drop": True, "outline": "#FFD166",
    "names": {
        1: ("draugur", "Móri"),
        2: ("nykur", "Vatnanykur"),
        3: ("hurdaskellir", "Leppalúði"),
    },
}
BIOME_HP_STEP = 1.4
WAVES = {
    "budgets": {
        1: [6, 7, 8, 9], 2: [10, 11, 12, 13],
        3: [14, 15, 16, 17],
    },
    "elite_budget": {1: 4, 2: 6, 3: 8},
    "pools": {
        1: {
            "draugur": 5, "tilberi": 2,
            "utilegumadur": 3,
        },
        2: {
            "nykur": 3, "skoffin": 3, "skotta": 2,
            "draugur": 2, "tilberi": 1,
        },
        3: {
            "stufur": 3, "hurdaskellir": 2,
            "ketkrokur": 3, "skoffin": 1,
            "skotta": 1, "utilegumadur": 1,
        },
    },
    "caps": {
        "tilberi": 2, "utilegumadur": 3, "nykur": 2,
        "skoffin": 2, "skotta": 2, "stufur": 6,
        "hurdaskellir": 2, "ketkrokur": 2,
    },
    "split_at": 10, "split": (0.6, 0.4),
    "max_alive": 14, "telegraph_ms": 800,
    "min_spawn_dist": 96, "next_wave_alive": 2,
    "next_wave_timeout_ms": 12000,
    "reward_chance": 0.3,
}

# ── Bossar ─────────────────────────────────────────
BOSSES = {
    "natttroll": {
        "cls": "Natttroll", "biome": 1, "hp": 900,
        "radius": 18, "speed": 40,
        "thresholds": (0.6, 0.25), "intro_ms": 3200,
        "transition_ms": 1500, "death_ms": 2500,
        "idle_ms": [800, 800, 400],
        "speed_mult": [1.0, 1.0, 1.25],
        "patterns": {
            "slam": {
                "tele": 700, "active": 150,
                "recover": 900, "damage": 2,
                "radius": 40, "double_gap_ms": 400,
            },
            "boulders": {
                "tele": 800, "active": 400,
                "recover": 700, "damage": 1,
                "count": [3, 3, 6], "radius": 20,
                "spread": (60, 120),
            },
            "charge": {
                "tele": 600, "active": 1200,
                "recover": 1500, "damage": 2,
                "speed": 240, "width": 36,
                "daybreak_mult": 2.0,
                "daybreak_extra_ms": 1000,
            },
            "roar": {
                "tele": 500, "active": 300,
                "recover": 600, "damage": 0,
                "push_px": 40,
            },
        },
        "weights": [
            {"slam": 4, "boulders": 3, "charge": 3},
            {
                "slam": 4, "boulders": 3,
                "charge": 3, "roar": 1,
            },
            {
                "slam": 4, "boulders": 4,
                "charge": 4, "roar": 1,
            },
        ],
    },
    "jolakottur": {
        "cls": "Jolakottur", "biome": 2, "hp": 1250,
        "radius": 14, "speed": 120,
        "thresholds": (0.6, 0.25), "intro_ms": 3600,
        "transition_ms": 1500, "death_ms": 2500,
        "idle_ms": [900, 700, 500],
        "speed_mult": [1.0, 1.1, 1.2],
        "patterns": {
            "pounce": {
                "tele": 500, "active": 350,
                "recover": 1000, "damage": 2,
                "dist": 160, "chain": [1, 3, 4],
                "chain_gap_ms": 400,
                "chain_recover_ms": 1600,
                "lit_recover_extra_ms": 400,
            },
            "claw": {
                "tele": 400, "active": 200,
                "recover": 700, "damage": 1,
                "range": 44, "arcs": 3, "arc": 60,
            },
            "hiss": {
                "tele": 700, "active": 1200,
                "recover": 800, "damage": 1,
                "arc": 50, "range": 120, "slow": 0.4,
                "slow_ms": 2000, "drain_mult": 2.0,
            },
            "snuff": {
                "tele": 600, "active": 300,
                "recover": 900, "damage": 0,
                "cooldown_ms": 12000,
            },
        },
        "weights": [
            {"pounce": 5, "claw": 3},
            {"pounce": 5, "claw": 3, "hiss": 2},
            {
                "pounce": 5, "claw": 3, "hiss": 2,
                "snuff": 2,
            },
        ],
    },
    "gryla": {
        "cls": "Gryla", "biome": 3, "hp": 1750,
        "radius": 18, "speed": 45,
        "thresholds": (0.66, 0.33), "intro_ms": 4500,
        "transition_ms": 2000, "death_ms": 3500,
        "idle_ms": [900, 700, 600],
        "speed_mult": [1.0, 1.0, 1.1],
        "patterns": {
            "sack": {
                "tele": 600, "active": 200,
                "recover": 800, "damage": 2,
                "arc": 140, "range": 52,
            },
            "ladles": {
                "tele": 500, "active": 300,
                "recover": 600, "damage": 1,
                "count": [3, 5, 5],
                "spread": [40, 80, 80], "speed": 140,
                "range": 320,
            },
            "stomp": {
                "tele": 700, "active": 1300,
                "recover": 700, "damage": 1,
                "speed": 90, "max_radius": 120,
                "thickness": 6,
            },
            "summon": {
                "tele": 800, "active": 200,
                "recover": 500, "damage": 0,
                "count": 2, "max_alive": 4,
                "cooldown_ms": 10000,
            },
            "darkness": {
                "tele": 1000, "active": 0,
                "recover": 0, "damage": 0,
                "light_mult": 0.5,
                "snuff_every_ms": 14000,
                "stun_ms": 6000,
                "stun_damage_mult": 2.0,
            },
        },
        "weights": [
            {"sack": 4, "ladles": 3},
            {
                "sack": 4, "ladles": 3, "stomp": 2,
                "summon": 2,
            },
            {
                "sack": 4, "ladles": 3, "stomp": 3,
                "summon": 2,
            },
        ],
    },
}
HALL_BARREL_S = {
    "natttroll": 30, "jolakottur": 30, "gryla": 20,
}

# ── Game feel ──────────────────────────────────────
SHAKE = {
    "max_offset_px": 6, "decay_per_s": 1.8,
    "freq_hz": 28,
}
FEEL = {
    "Melee-högg lendir": {
        "hit_stop_ms": 40, "trauma": 0.12,
        "particles": "hit", "sound": "hit",
    },
    "Crit": {
        "hit_stop_ms": 70, "trauma": 0.2,
        "particles": "crit", "sound": "crit",
    },
    "Óvinur deyr": {
        "hit_stop_ms": 0, "trauma": 0.15,
        "particles": "death", "sound": "enemy_die",
    },
    "Elite deyr": {
        "hit_stop_ms": 100, "trauma": 0.35,
        "particles": "death_big",
        "sound": "explosion",
    },
    "Leikmaður meiðist": {
        "hit_stop_ms": 90, "trauma": 0.45,
        "particles": "hurt", "sound": "player_hurt",
    },
    "Dash": {
        "hit_stop_ms": 0, "trauma": 0.0,
        "particles": "dash", "sound": "dash",
    },
    "Blossi": {
        "hit_stop_ms": 60, "trauma": 0.3,
        "particles": "flare", "sound": "flare",
    },
    "Eldstæði kviknar": {
        "hit_stop_ms": 0, "trauma": 0.05,
        "particles": "ignite", "sound": "ignite",
    },
    "Nátttröll dagar uppi": {
        "hit_stop_ms": 120, "trauma": 0.5,
        "particles": "petrify", "sound": "petrify",
    },
    "Boss skiptir um phase": {
        "hit_stop_ms": 250, "trauma": 0.6,
        "particles": "death_big",
        "sound": "boss_phase",
    },
    "Boss deyr": {
        "hit_stop_ms": 600, "trauma": 0.8,
        "particles": "boss_death",
        "sound": "boss_die",
    },
}
SLOWMO = {
    "boss_kill_scale": 0.3, "boss_kill_ms": 1200,
    "revive_scale": 0.5, "revive_ms": 600,
}
DMG_NUM = {
    "size": 14, "crit_size": 20, "rise_px": 20,
    "life_ms": 600, "pool": 40,
}
PARTICLES = {
    "hit": {
        "count": 6, "speed": (60, 130),
        "life_ms": (160, 300), "size": 2,
    },
    "crit": {
        "count": 12, "speed": (90, 180),
        "life_ms": (220, 420), "size": 2,
    },
    "death": {
        "count": 16, "speed": (40, 150),
        "life_ms": (300, 600), "size": 2,
    },
    "death_big": {
        "count": 36, "speed": (50, 190),
        "life_ms": (400, 800), "size": 3,
    },
    "dash": {
        "count": 8, "speed": (20, 60),
        "life_ms": (200, 350), "size": 2,
    },
    "flare": {
        "count": 40, "speed": (120, 260),
        "life_ms": (250, 500), "size": 2,
    },
    "ember": {
        "count": "10/s", "speed": (5, 20),
        "life_ms": (400, 900), "size": 1,
    },
    "brazier": {
        "count": "8/s", "speed": (5, 15),
        "life_ms": (500, 900), "size": 1,
    },
    "hurt": {
        "count": 14, "speed": (70, 160),
        "life_ms": (300, 500), "size": 2,
    },
    "ignite": {
        "count": 20, "speed": (30, 110),
        "life_ms": (300, 600), "size": 2,
    },
    "petrify": {
        "count": 30, "speed": (20, 80),
        "life_ms": (500, 900), "size": 2,
    },
    "pickup": {
        "count": 6, "speed": (30, 80),
        "life_ms": (200, 350), "size": 1,
    },
    "boss_death": {
        "count": 150, "speed": (30, 260),
        "life_ms": (600, 1600), "size": 3,
    },
    "ambient": {
        "count": "12/s", "speed": (8, 20),
        "life_ms": (2000, 4000), "size": 1,
    },
}
POOLS = {
    "projectiles": 256, "particles": 2000,
    "damage_numbers": 40, "pickups": 64,
}
TIMING = {
    "hit_flash_ms": 60, "death_fade_ms": 200,
    "room_banner_ms": 1200, "door_lock_ms": 150,
    "low_oil_blink_hz": 3, "pickup_life_ms": 10000,
    "stair_fade_ms": 800, "hint_ms": 4000,
    "game_over_fade_ms": 1500,
    "telegraph_blink_hz": 8,
}

# ── Viðmót ─────────────────────────────────────────
FONT_SIZES = [16, 18, 22, 24, 28, 36, 44, 72, 120]
UI = {
    "margin": 32, "button": (320, 52),
    "focus": "#FFD166", "panel": "#12141D",
    "panel_hi": "#1B1E2B", "line": "#2A2E3F",
    "text": "#F4EFE2", "text_dim": "#8B90A3",
    "danger": "#FF3B4E", "ok": "#5FBF7A",
    "toast_ms": 3000, "card_stagger_ms": 80,
    "fade_ms": 250,
}
COLORS = {
    "bg": "#0B0C12", "panel": "#12141D",
    "panel_hi": "#1B1E2B", "line": "#2A2E3F",
    "text": "#F4EFE2", "text_dim": "#8B90A3",
    "focus": "#FFD166", "lamp": "#FFC47C",
    "fire": "#F08A3C", "danger": "#FF3B4E",
    "heart": "#D8413A", "silver": "#B9BED0",
    "ok": "#5FBF7A", "ice": "#7FD3E8",
}

# ── Hljóð ──────────────────────────────────────────
AUDIO = {
    "sample_rate": 22050, "bits": -16, "channels": 2,          # v3 · V45: steríó
    "buffer": 512, "mixer_channels": 25,                        # v3 · V45: 24 → 25 (rás 8)
    "max_same_sound": 3, "retrigger_ms": 40,
    "clip": 29490,
}
MUSIC_LOOP_S = 8

# ── Takkar ─────────────────────────────────────────
KEYS = {
    "move_up": ["w"], "move_down": ["s"],
    "move_left": ["a"], "move_right": ["d"],
    "dash": ["space"], "flare": ["q"],
    "interact": ["e"], "map": ["tab"],
    "pause": ["escape"], "fullscreen": ["f11"],
    "mute": ["m"], "confirm": ["return", "space"],
    "pick_1": ["1"], "pick_2": ["2"],
    "pick_3": ["3"],
}

# ── Sprite-paletta ─────────────────────────────────
PALETTE = {
    "k": "#0B0C12", "K": "#1B1E2B", "x": "#2A2E3F",
    "G": "#555A6E", "g": "#8B90A3", "s": "#B9BED0",
    "w": "#F4EFE2", "W": "#FFFFFF", "N": "#4A2F1D",
    "n": "#7A4E2D", "T": "#9A7848", "t": "#C9A26B",
    "H": "#C98F64", "h": "#E8B48A", "R": "#8E1F2B",
    "r": "#D8413A", "o": "#F08A3C", "y": "#FFD166",
    "Y": "#FFF1B8", "B": "#24385F", "b": "#3E6FB5",
    "C": "#3D9AB8", "c": "#7FD3E8", "E": "#2E7D55",
    "e": "#5FBF7A", "U": "#56705A", "u": "#7F9A7A",
    "P": "#4A2F78", "p": "#8A5CC2", "m": "#D86FA8",
}
OUTLINE = "#0B0C12"

# ══ Áfangi 2 ══ Nýtt efni fer í kafla síns pakka hér fyrir neðan. Akkerislínunum er ekki breytt.

# ── Áfangi 2 · P02 ──

# ── Áfangi 2 · P03 ──

# ── Áfangi 2 · P04 ──

# ── Áfangi 2 · P05 ──

# ── Áfangi 2 · lok bylgju 1 ──

# ── Áfangi 2 · P06 ──

# ── Áfangi 2 · P07 ──

# ── Áfangi 2 · P08 ──

# ── Áfangi 2 · P09 ──

# ── Áfangi 2 · P10 ──

# ── Áfangi 2 · lok bylgju 2 ──

# ── Áfangi 2 · P11 ──

# ── Áfangi 2 · P12 ──

# ── Áfangi 2 · P13 ──

# ── Áfangi 2 · P14 ──

# ── Áfangi 2 · P15 ──

# ── Áfangi 2 · lok bylgju 3 ──

# ── Áfangi 2 · P16 ──

# P16 · atburðir úr þjóðtrú (world/events.py)
EVENTS = {
    "order": ("alfasteinn", "haugaeldur", "krummi", "dvergasteinn", "draugaljos"),
    "room_types": ("combat",),          # atburðurinn stendur í bardagaherbergi
    "seed_salt": 0x5E7E16,              # eigin slembiröð atburða (ekki run.rng)
    "min_gap_tiles": 2,                 # minnst 2 tiles frá dyrum, eldstæðum, tunnum, hlutum
    "center_gap_tiles": 2,              # og frá miðju herbergis (verðlaun hreinsaðs herbergis)
    "wall_gap_tiles": 1,                # allir 8 nágrannar eru gólf (hluturinn snertir ekki vegg)
    "spawn_warn_ms": 800,               # viðvörun á undan óvinum (eins og WAVES["telegraph_ms"])
    "spawn_dist": (40, 96),             # óvinir birtast í þessari fjarlægð frá Sunnu (px)
    "spawn_stagger_ms": 120,            # bil milli viðvarana þegar fleiri en einn birtist
    "light_radius": 30,                 # dauft ljós hlutarins (aðeins útlit, telur ekki í is_lit)
    "alfasteinn": {
        "options": ("offer", "knock", "leave"),
        "offer": {"cost_silver": 15, "blessings": ("heal", "oil", "light"),
                  "heal": 2, "oil": 40, "damage_bonus": 0.15},
        "knock": {"lose_oil": 25, "spawn": "draugur", "count": 2},
        "leave": {},
    },
    "haugaeldur": {
        "options": ("dig", "douse", "leave"),
        "dig": {"dig_ms": 2000, "silver": (30, 45), "wake_chance": 0.5,
                "spawn": "haugbui", "fallback": "draugur", "fallback_elite": True},
        "douse": {"cost_oil": 10, "silver": 15},
        "leave": {},
    },
    "krummi": {
        "options": ("feed", "shoo"),
        "feed": {"cost_silver": 10, "reveal": True, "reward": (20, 30)},
        "shoo": {"follow": True},
    },
    "dvergasteinn": {
        "options": ("sharpen", "oil", "leave"),
        "sharpen": {"cost_silver": 25, "damage_bonus": 0.25},
        "oil": {"cost_silver": 15, "oil": 50},
        "leave": {},
    },
    "draugaljos": {
        "options": ("follow", "flare", "leave"),
        "follow": {"stash_chance": 0.5, "oil": 30, "silver": 15, "spawn": "sending",
                   "fallback": "draugur", "count": 3, "float_ms": 1400, "float_px": (40, 72)},
        "flare": {},
        "leave": {},
    },
}

# ── Áfangi 2 · P17 ──

# P17 · Útburður og Sending (entities/enemies/utburdur.py, sending.py) og Galdraveður
# (addons/galdravedur.py)
ENEMIES.update({
    "utburdur": {
        "cls": "Utburdur", "biome": 1, "hp": 14,
        "speed": 34, "damage": 1, "radius": 5,
        "threat": 2, "silver": (1, 2), "size": 16,
        "windup_ms": 400, "hit_range": 16,
        "recover_ms": 500,
        "wail_range": 110, "wail_windup_ms": 900,
        "wail_radius": 72, "wail_cooldown_ms": 6000,
        "wail_light_mult": 0.55, "wail_ms": 3000,
        "wail_recover_ms": 600,
    },
    "sending": {
        "cls": "Sending", "biome": None, "hp": 1,
        "speed": 70, "damage": 1, "radius": 4,
        "threat": 1, "silver": (0, 1), "size": 16,
        "aim_range": 44, "windup_ms": 450,
        "lunge_px": 64, "lunge_ms": 180,
        "lunge_width": 6, "recover_ms": 600,
    },
})
WAVES["pools"][1]["utburdur"] = 1
WAVES["caps"]["utburdur"] = 2

GALDRAVEDUR = {
    "biomes": (2, 3), "chance": 0.6,
    "cleared_needed": 2, "count": 3,
    "enemy": "sending", "dist": 140,
    "telegraph_ms": 800, "gust_ms": 1400,
}

# ── Áfangi 2 · P18 ──

# P18 · Haugbúi og Gluggagægir (entities/enemies/haugbui.py, gluggagaegir.py) og
# reimleikar þeirra (addons/haunts.py)
ENEMIES.update({
    "haugbui": {
        "cls": "Haugbui", "biome": 1, "hp": 90,
        "speed": 30, "damage": 2, "radius": 9,
        "threat": 0, "silver": (20, 30), "size": 24,
        "windup_ms": 900, "hit_range": 30,
        "active_ms": 120, "recover_ms": 800,
        "leash": 96, "return_dist": 140,
        "heal_per_s": 4, "home_eps": 3,
        "flame_first_ms": 2500, "flame_cd_ms": 7000,
        "flame_range": 150, "flame_windup_ms": 800,
        "flame_radius": 20, "flame_damage": 1,
        "flame_active_ms": 150,
    },
    "gluggagaegir": {
        "cls": "Gluggagaegir", "biome": 3, "hp": 40,
        "speed": 120, "damage": 1, "radius": 6,
        "threat": 0, "silver": (4, 8), "size": 16,
        "windup_ms": 500, "hit_range": 18,
        "active_ms": 100, "recover_ms": 600,
        "wake_dist": 160,
        "see_half_angle": 75, "sneak_speed": 55,
        "unfreeze_ms": 250,
    },
})

HAUNTS = {
    "salt_haug": 0x48A06B, "salt_glugg": 0x61E66A,
    "seed_mul": 1000003, "floor_mul": 7919,
    "haug_chance": 0.5, "haug_dx": 44, "haug_dy": -6,
    "haug_clear": (16, 10),          # hálf breidd og hæð haugsins (px): tiles undir eru gólf
    "rise_ms": 800,
    "glugg_biome": 3, "glugg_chance": 0.7, "glugg_corridor_chance": 0.3,
    "glugg_door_gap": 3,             # tiles frá dyrum á gangi
    "light_radius": 44, "light_color": (60, 110, 230),
    "flame_dy": -12,                 # logi yfir miðju haugsins (px)
}

# ── Áfangi 2 · P19 ──

# P19 · herbergisbragur (world/moods.py, addons/moods.py)
MOODS = {
    "chance": 0.75,                 # líkur á brag á hæð (eitt bardagaherbergi af fjórum)
    "room_types": ("combat",),      # aðeins venjuleg bardagaherbergi
    "biome_mood": {1: "hrun", 2: "skafrenningur", 3: "glodagos"},
    "safe_ms": 2000,                # engin hætta (né hviða) fyrstu 2 s bardagans
    "seed_salt": 0x19B0A6,          # eigin slembiröð: (run-seed, hæð) ^ salt
    "hrun": {
        "interval_ms": 2500,        # dropasteinn á ~2.5 s fresti ...
        "jitter_ms": 500,           # ... ± 500 ms (flökt)
        "telegraph_ms": 900,        # skuggi og rauð hringviðvörun
        "active_ms": 100,           # höggið
        "radius": 14,               # px
        "player_damage": 1,
        "enemy_damage": 20,
        "on_player": 0.60,          # líkur: á Sunnu (eða þar sem hún stefnir)
        "on_enemy": 0.20,           # líkur: á óvin; annars tilviljunarkenndur staður
        "lead_s": 0.35,             # „þar sem hún stefnir“: hraði Sunnu × lead_s
        "scatter_px": 8,            # dreifing um markið
        "source_id": "dropasteinn",
    },
    "skafrenningur": {
        "interval_ms": 6000,        # hviða á ~6 s fresti (frá upphafi til upphafs) ...
        "jitter_ms": 1000,          # ... ± 1 s
        "warn_ms": 1000,            # viðvörun: snjórákir byrja að streyma, örvar við vegginn
        "gust_ms": 1500,            # hviðan sjálf
        "ramp_ms": 150,             # hviðan vex og dvínar á 150 ms
        "push_px_s": 45,            # kraftur á Sunnu, óvini, skot, ský og agnir
        "ice_mult": 2.0,            # Sunna á svelli: tvöfalt
    },
    "glodagos": {
        "craters": (4, 6),          # fjöldi gíga (lágmark, hámark)
        "interval_ms": 2000,        # gos á ~2 s fresti ...
        "jitter_ms": 300,           # ... ± 300 ms
        "telegraph_ms": 800,        # rauð hringviðvörun, glóð sem magnast
        "active_ms": 300,           # eldsúlan
        "radius": 18,               # px
        "player_damage": 1,
        "enemy_damage": 15,
        "glow_ms": 1000,            # gígur sem gaus lýsir umhverfi sitt
        "glow_radius": 44,          # px (ljós með kind utan LIT_KINDS)
        "door_clear_tiles": 2,      # ekki nær dyrum en þetta (Chebyshev, tiles)
        "brazier_clear_tiles": 2,   # ekki nær eldstæði en þetta
        "spacing_tiles": 3,         # bil milli gíga (Chebyshev, tiles) ...
        "spacing_min_tiles": 2,     # ... minnkað í þetta í litlum herbergjum
        "source_id": "glodagos",
    },
}

# ── Áfangi 2 · lok bylgju 4 ──

# ── Áfangi 2 · P20 ──

# P20 · galdrastafir (world/staves.py, addons/staves.py, states/stave_choice.py)
STAVES = {
    "order": ("kaupaloki", "veidistafur", "ginfaxi", "rosahringur", "thjofastafur",
              "draumstafur"),
    "offer": 2,                     # stafir í boði á hverju blaði (færri ef færri eru eftir)
    "seed_salt": 0x20574F,          # eigin slembiröð: (run-seed, hæð) ^ salt ^ teljari
    "elite_page": True,             # Elite hæðarinnar skilur eftir Rauðskinnublað
    "page_enemies": ("haugbui",),   # ... og þessar verur líka (Þorgeirsboli kallar á drop_page)
    "page_search_tiles": 4,         # blaðið fært á lausan gólfreit innan þessa (Chebyshev)
    "page_gap_tiles": 1,            # ekki nær öðrum hlut (prop) en þetta (Chebyshev)
    "page_light_radius": 16,        # dauft ljós blaðsins (aðeins útlit; telur ekki í is_lit)
    "kaupaloki": {"stat": "silver_mult", "mul": 1.25},      # +25% silfur
    "veidistafur": {"stat": "drop_chance", "add": 0.12},    # +0.12 líkur á lýsisdropa
    "ginfaxi": {"stat": "dash_cd_mult", "mul": 0.85},       # Dash cooldown × 0.85
    "rosahringur": {"per_fight": 1},                        # högg endurgoldin í bardaga
    "thjofastafur": {"refund_mult": 1.0, "glow_ms": 3000},  # stolið lýsi aftur; þjófur glóir
    "draumstafur": {"reveal": "boss_path"},                 # leiðin að Boss-sal á kortinu
}
# Línur hvers stafs á 8 × 8 hnitaneti (miðja í (4, 4)). Sama snið og RUNE_GLYPHS:
# (x1, y1, x2, y2) er strik; P20 bætir við (cx, cy, r) = hringur (galdrastafir hafa hringi).
STAVE_GLYPH_GRID = 8
STAVE_GLYPHS = {
    # Kaupaloki: stofn með tígli í miðju, krókóttar þverslár og hringir á endum.
    "kaupaloki": [
        (4, 0.9, 4, 7.1),
        (4, 2.6, 5.4, 4), (5.4, 4, 4, 5.4), (4, 5.4, 2.6, 4), (2.6, 4, 4, 2.6),
        (2, 1.8, 6, 1.8), (2, 1.8, 2, 2.9), (6, 1.8, 6, 2.9),
        (2, 6.2, 6, 6.2), (2, 6.2, 2, 5.1), (6, 6.2, 6, 5.1),
        (0.8, 4, 2.6, 4), (5.4, 4, 7.2, 4), (0.8, 3.1, 0.8, 4.9), (7.2, 3.1, 7.2, 4.9),
        (4, 0.55, 0.45), (4, 7.45, 0.45),
    ],
    # Veiðistafur: ör efst, tveir önglar neðst, þverslá með hringjum.
    "veidistafur": [
        (4, 0.4, 4, 7.6),
        (4, 0.4, 2.7, 1.7), (4, 0.4, 5.3, 1.7), (3, 2.5, 5, 2.5),
        (1.6, 4, 6.4, 4), (1.15, 4, 0.45), (6.85, 4, 0.45),
        (4, 6.4, 2.3, 6.4), (2.3, 6.4, 1.5, 5.6), (1.5, 5.6, 1.5, 4.9), (1.5, 4.9, 2.1, 5.3),
        (4, 6.4, 5.7, 6.4), (5.7, 6.4, 6.5, 5.6), (6.5, 5.6, 6.5, 4.9), (6.5, 4.9, 5.9, 5.3),
        (3.3, 7.6, 4.7, 7.6),
    ],
    # Ginfaxi: kassi með hornum á stofni og tvöföld vaff (snerpa) fyrir neðan.
    "ginfaxi": [
        (4, 0.4, 4, 7.6), (3.2, 0.4, 4.8, 0.4),
        (2.6, 1.4, 5.4, 1.4), (5.4, 1.4, 5.4, 3.4), (5.4, 3.4, 2.6, 3.4), (2.6, 3.4, 2.6, 1.4),
        (2.6, 2.4, 1.2, 2.4), (1.2, 2.4, 1.2, 1.2), (5.4, 2.4, 6.8, 2.4), (6.8, 2.4, 6.8, 1.2),
        (1.3, 4.4, 4, 5.7), (4, 5.7, 6.7, 4.4),
        (1.3, 6.0, 4, 7.3), (4, 7.3, 6.7, 6.0),
        (1.3, 4.4, 1.3, 3.7), (6.7, 4.4, 6.7, 3.7), (1.3, 6.0, 1.3, 5.3), (6.7, 6.0, 6.7, 5.3),
    ],
    # Rosahringur minni: hringur með fjórum geislum sem enda í hringjum, skástrik á hringnum.
    "rosahringur": [
        (4, 4, 2.4), (4, 4, 0.7),
        (4, 3.3, 4, 0.9), (4, 4.7, 4, 7.1), (3.3, 4, 0.9, 4), (4.7, 4, 7.1, 4),
        (4, 0.5, 0.4), (4, 7.5, 0.4), (0.5, 4, 0.4), (7.5, 4, 0.4),
        (3.3, 1.0, 4.7, 1.0), (3.3, 7.0, 4.7, 7.0), (1.0, 3.3, 1.0, 4.7), (7.0, 3.3, 7.0, 4.7),
        (5.7, 2.3, 6.3, 1.7), (2.3, 2.3, 1.7, 1.7), (5.7, 5.7, 6.3, 6.3), (2.3, 5.7, 1.7, 6.3),
    ],
    # Þjófastafur: auga (hringur með sjáaldri) milli tveggja vaffa, armar með þverstrikum.
    "thjofastafur": [
        (4, 4, 1.4), (4, 4, 0.45),
        (4, 0.4, 4, 2.6), (4, 5.4, 4, 7.6), (3.2, 0.4, 4.8, 0.4), (3.2, 7.6, 4.8, 7.6),
        (1.5, 0.9, 4, 2.6), (4, 2.6, 6.5, 0.9),
        (1.5, 7.1, 4, 5.4), (4, 5.4, 6.5, 7.1),
        (0.4, 4, 2.6, 4), (5.4, 4, 7.6, 4), (0.4, 3.2, 0.4, 4.8), (7.6, 3.2, 7.6, 4.8),
    ],
    # Draumstafur: tungl (hringur) efst á stofni, þrjár þverslár sem mjókka, krókar.
    "draumstafur": [
        (4, 1.2, 0.8),
        (4, 2.0, 4, 7.6), (3.2, 7.6, 4.8, 7.6),
        (1.4, 3.4, 6.6, 3.4), (1.0, 3.4, 0.4), (7.0, 3.4, 0.4),
        (2.2, 5.0, 5.8, 5.0), (2.2, 5.0, 2.2, 4.2), (5.8, 5.0, 5.8, 4.2),
        (3.0, 6.4, 5.0, 6.4),
    ],
}

# ── Áfangi 2 · P21 ──

# P21 · fundir: Fylgja og Óskasteinn (world/events.py, addons/events.py, addons/fylgja.py)
EVENTS_P21 = {
    "order": ("fylgja", "oskasteinn"),
    "encounter_chance": 0.5,            # líkur á fundi á hverri hæð (eigin slembiröð)
    "room_types": ("combat",),          # í ÖÐRU bardagaherbergi en atburður hæðarinnar
    "seed_salt": 0x5E7E21,              # eigin slembiröð funda (ekki run.rng)
    "fylgja": {
        "options": ("hand", "bite", "leave"),
        "hand": {"companion": "floor"},                 # fylgir Sunnu út hæðina
        "bite": {"cost_silver": 10, "companion": "run"},  # fylgir út runið
        "leave": {},
    },
    "oskasteinn": {
        "options": ("light", "life", "wealth"),        # ókeypis; aðeins ein ósk
        "light": {"oil": 60},
        "life": {"heal": 2, "needs_hurt": True},        # grátt þegar lífið er fullt
        "wealth": {"silver": 35},                       # pickup við fætur Sunnu
    },
    "companion": {                      # fylgjan sjálf (addons/fylgja.py): aðeins útlit
        "follow_dist": 18,              # px á eftir Sunnu, eftir slóð hennar
        "trail_step": 3,                # px milli punkta í slóðinni
        "trail_len": 48,                # punktar í slóðinni
        "speed": 105,                   # px/s (Sunna 90)
        "catchup_speed": 210,           # px/s þegar hún er langt á eftir
        "catchup_dist": 48,
        "teleport_dist": 200,           # lengra en þetta: hún birtist við Sunnu
        "sit_ms": 300,                  # Sunna kyrr svona lengi: fylgjan sest
        "warn_range": 130,              # óupplýstur óvinur innan þessa: hún bendir
        "pointer_dist": 14,             # neistinn er svona langt frá henni
        "pointer_clear": 12,            # ekkert er teiknað nær óvininum en þetta
        "dodge_range": 26,              # óvinur í aðdraganda svona nærri: hún stekkur frá
        "dodge_px": 7,
        "dodge_ms": 320,
        "gate_px": 14,                  # í Boss-bardaga: situr svona langt utan hliðsins
    },
}

# ── Áfangi 2 · P22 ──

# P22 · Þorgeirsboli (entities/enemies/thorgeirsboli.py, addons/boli.py)
ENEMIES.update({
    "thorgeirsboli": {
        "cls": "Thorgeirsboli", "biome": 2, "hp": 220,
        "speed": 60, "damage": 2, "radius": 11,
        "threat": 0, "silver": (40, 60), "size": 32,
        "wall_radius": 7,               # hringur á móti veggjum og súlum (kemst um 1 tile skörð)
        "heart_hp": 2, "loot_salt": 0xB0217,
        # Áhlaup
        "windup_ms": 800, "trigger_dist": 150, "charge_min_dist": 36,
        "charge_len": 170, "charge_width": 18, "charge_speed": 230,
        "charge_first_ms": 1200, "charge_cd_ms": 2400,
        "stun_ms": 1200, "stun_damage_mult": 2.0, "recover_ms": 700,
        "ice_slide_px": 70,
        # Baul
        "roar_dist": 50, "roar_after_ms": 1500, "roar_windup_ms": 700,
        "roar_radius": 60, "roar_damage": 1, "roar_active_ms": 120,
        "roar_push_px": 48, "roar_recover_ms": 700,
        # Húðslóðin
        "trail_radius": 14, "trail_ms": 2500, "trail_slow": 0.4,
        "trail_step_px": 10, "trail_max": 24, "rope_px": 18,
        # Innkoma og herbergið
        "fetch_speed": 95, "fetch_max_ms": 4000, "fetch_reach": 8,
        "heal_per_s": 3, "room_eps": 0.5,
    },
})

# P22 · Þorgeirsboli: húðin og koma hans (addons/boli.py)
BOLI = {
    "biomes": (2, 3), "chance": 0.5,
    "seed_mul": 1000003, "floor_mul": 7919,
    "salt": 0xB0B1, "salt_loot": 0xB0B2,
    "door_gap": 3,              # tiles (Manhattan) frá dyrum
    "feature_gap": 2,           # tiles (Chebyshev) frá eldstæðum, tunnum og hlutum
    "center_gap": 2,            # ekki á miðju herbergis (verðlaun falla þar)
    "edge_gap": 2,              # tiles frá veggjum herbergisins
    "arrive_ms": 1200,          # spawn-viðvörun í dimmasta horninu
    "shake_trauma": 0.45,       # jörðin titrar (myndavél)
    "corner_inset": 1,          # hornið: tiles inn frá brún herbergisins
}

# ── Áfangi 2 · P24b ──

# ── Áfangi 2 · lok bylgju 5 ──

# ── Áfangi 2 · P25 ──

# ── Áfangi 2 · P28 ──

# P28 · lagfæringar eftir mælingu P27 (PROGRESS.md, ákvörðun A13)
EVENTS["krummi"]["feed"]["reward"] = (5, 9)               # var (20, 30): kostur sem kostar 10 silfur má ekki skila meiru; kortið er gjöfin
ENEMIES["thorgeirsboli"]["reenter_ms"] = 400              # nýtt: bið eftir að Sunna stígur inn í herbergið hans

# ── Áfangi 2 · lok bylgju 6 ──

# ── Áfangi 2 · P30 ──

# P30 · mjúkt myrkur (render/lighting.py): sjónlínumaskinn verður mjúkur í rúmi og tíma.
# Rökfræðin (is_lit, Fov, floor.seen) er óbreytt; þetta er aðeins teikning.
SOFTLIGHT = {
    "cell_px": 4,               # maskinn er mýktur í 4 px reitum (4 × 4 á tile) og skalaður
                                # mjúkt upp; 3 × 3 reita box: brúnin nær 5–6 px inn í tile og
                                # pixlar 6–10 í hverju tile (miðjan) halda nákvæmu gildi
    "fade_ms": 160,             # ný sjónlína rennur úr gamla maskanum í þann nýja
    "sight_full": 0.6,          # fullt ambient innan þessa hluta sjónradíussins ...
                                # ... og hálft ambient við sjónradíusinn (sýnilegt = séð þar)
    "sight_fade_ms": 400,       # dofnun með fjarlægð kveikt/slökkt (inn og út úr Boss-sal)
    "teleport_tiles": 2,        # Sunna færð lengra en þetta (Chebyshev) milli sjónlína:
                                # maskinn smellur strax (engin dofnun úr gamla staðnum)
}

# ══ v3 ══ Nýtt efni v3 fer í kafla síns pakka hér fyrir neðan (PLAN-V3.md).

# ── v3 · V02 ──

# V02 · varðhundurinn (world/watchdog.py): bardagi sem getur ekki klárast kostar mest 40 s
WATCHDOG = {
    "check_ms": 1000,           # athugað á þessum fresti (leiktími)
    "warn_s": 20,               # án framvindu: verur utan herbergis fluttar og merktar á kortinu
    "resolve_s": 40,            # án framvindu: verur bardagans hverfa án herfangs
    "boss_lost_s": 15,          # Boss utan salar eða óskynjanlegur svona lengi: í miðju salarins
    "boss_margin_px": 16,       # salurinn (hall_rect_px) stækkaður um þetta
}

# ── v3 · V01 ──

# V01 · herbergisreglan (world/confinement.py): vera bardaga utan herbergisins kemur til baka
FIGHT = {
    "stray_ms": 1500,           # leiktími utan herbergis áður en veran er flutt inn aftur
}
