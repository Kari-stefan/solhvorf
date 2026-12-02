"""Talnaskráin (V05): fjöldi og snið sem prófin festa, á einum stað.

Prófin bera áfram saman NÁKVÆMLEGA; aðeins uppruni gildisins er hér (PLAN-V3.md, 7. kafli).
Aðeins aðallotan breytir þessari skrá, í eigin commiti per pakka („V<nn>: talnaskrá“,
beint á eftir commiti pakkans), og commit-skilaboðin nefna pakkann og ástæðuna.

Tala og listi sem lýsa því sama breytast saman (`sounds` og `sound_ids`, `loops` og
`loop_ids`, `achievements` og `achievement_ids`, `stat_keys` og `stat_key_names`,
`settings` og `settings_rows`); tests/test_v05_infra.py athugar að þau passi saman.
"""

EXPECTED = {
    # ── Vopn og flíkur (kafli 6) ─────────────────────
    "weapons": 7,                 # V28: Rimmugýgur, Bogi, Fótbítur
    "total_cost": 3660,
    "garment_levels": 17,
    "garment_cost": 1710,
    # ── Rúnir og galdrastafir ────────────────────────
    "runes": 36,                  # V23: 8 fornrúnir og 10 bandrúnir
    "runes_half": 18,
    "staves": 6,
    # ── Afrek, tölfræði, stillingar og vistun (kafli 18 og 25) ──
    "achievements": 34,           # V21: 15 ný afrek; V26: 2 (Skammdegi); V38: codex_full
    "stat_keys": 20,
    "history_keys": 12,           # V44: mode
    "settings": 9,
    "save_version": 2,
    # ── Hljóð (kafli 17) ─────────────────────────────
    "sounds": 87,                 # V22: 27; V30: 9 stef; V37: 21 rödd; V45: kirkjuklukka
    "loops": 10,                  # V22: heartbeat; V37: v_skuggabaldur; V45: 4 umhverfi
    "mixer_channels": 25,         # V45: rás 8 (eldstæði)
    "mixer_format": (22050, -16, 2),   # V45: steríó
    # ── Agnir og sprites ─────────────────────────────
    "particles": 22,              # V46: átta nýjar forskriftir
    "sprites": 31,
    # ── Heimurinn ────────────────────────────────────
    "biomes": 3,
    "room_types": 7,
    "rooms": 10,
    "combat_rooms": 4,
    "minimap_icon_rooms": 5,
    # ── Valmyndir ────────────────────────────────────
    "menu_buttons": 5,
    "pause_buttons": 4,
    # ── Atburðir ─────────────────────────────────────
    "events": 10,                 # V39: fimm atburðir í viðbót

    # ── Listar og mengi ──────────────────────────────
    # tests/test_audio.py (SOUNDS_17, LOOPS_17): röðin skiptir máli.
    "sound_ids": ["ui_move", "ui_select", "ui_back", "swing", "hit", "crit", "throw",
                  "enemy_die", "player_hurt", "dash", "flare", "ignite", "snuff", "oil",
                  "silver", "low_oil", "steal", "shadow", "telegraph", "rune", "door_lock",
                  "room_clear", "explosion", "petrify", "boss_intro", "boss_phase",
                  "boss_die", "victory", "game_over",
                  # V22
                  "lamp_out", "immune", "sling", "swing_atgeir", "swing_sax3", "swing_stafur",
                  "knives", "ember", "lightbolt", "clink", "hit_boss", "dodge", "heart",
                  "revive", "step", "ready", "barrel", "chest", "seal", "gate_open",
                  "gate_slam", "descend", "spawn", "buy", "ui_deny", "pause_in", "pause_out",
                  # V30
                  "sting_sigur", "sting_daudi", "sting_run", "sting_haed", "sting_innsigli",
                  "sting_afrek", "sting_boss_natttroll", "sting_boss_jolakottur",
                  "sting_boss_gryla",
                  # V37
                  "tg_spirit", "tg_brute", "tg_beast", "tg_ranged", "tg_thief", "tg_boss",
                  "v_utburdur", "v_hurdaskellir", "v_nykur", "v_thorgeirsboli", "v_haugbui",
                  "v_tilberi", "shadow_warn", "die_spirit", "die_beast", "slam", "rock",
                  "pounce", "shadow_jump", "darkness", "cackle",
                  # V45
                  "kirkjuklukka"],
    "loop_ids": ["drone_hraun", "drone_is", "drone_hellir", "boss_layer", "heartbeat",
                 "v_skuggabaldur",
                 # V45
                 "amb_hraun", "amb_is", "amb_hellir", "amb_badstofa"],
    # tests/test_save.py (ACHIEVEMENTS_16, STAT_KEYS): mengi.
    "achievement_ids": {
        "first_light", "daybreak", "new_clothes", "solstice", "untouched", "in_the_dark",
        "last_drop", "thief_caught", "stone_garden", "collector", "master", "before_dawn",
        "rune_master", "knitting", "dancer", "perseverance",
        # V21
        "first_night", "draugar10", "flares10", "weather", "treasure", "dodge25", "fylgja5",
        "near_death", "rooms40", "sling", "floor3", "flikur8", "boli_slain", "braziers50",
        "natttroll2",
        # V26
        "skammdegi3", "threttandinn",
        # V38
        "codex_full",
    },
    "stat_key_names": {
        "runs_started", "runs_won", "total_kills", "kills_by_enemy", "bosses_defeated",
        "deaths_by_source", "total_silver", "playtime_s", "best_time_s", "highest_biome",
        "damage_dealt", "hearts_lost", "dashes", "iframe_dodges", "dark_kills",
        "braziers_lit", "flares", "oil_stolen_back", "runs_by_weapon", "wins_by_weapon",
    },
    # tests/test_save.py::test_default_save_matches_section_25: sjálfgildi stillinga.
    "settings_defaults": {
        "master_volume": 0.8, "sfx_volume": 1.0, "music_volume": 0.6, "muted": False,
        "fullscreen": False, "vsync": True, "screen_shake": 1.0, "damage_numbers": True,
        "show_fps": False,
        # V19: nýjar stillingar (flipar Leikur og Aðgengi)
        "hints": True, "auto_pause": True, "crosshair": True, "mute_unfocused": True,
        "flash": 1.0, "clear_warnings": False, "telegraph_blink": True,
        # V44: Skrá spilun
        "record": True,
        # V45: Einóma
        "mono": False,
    },
    # tests/_state_helpers.py (M84_KEYS): raðirnar níu í stillingum, í röð.
    "settings_rows": ["master_volume", "sfx_volume", "music_volume", "muted", "fullscreen",
                      "vsync", "damage_numbers", "show_fps", "screen_shake"],
    # tests/test_save.py: lyklar `bosses_defeated` í sjálfgildi vistunar.
    "boss_ids": ("natttroll", "jolakottur", "gryla", "djakni", "ormur"),   # V34, V35: varabossar
    # Pool 2. og 3. hæðar (vera: vægi); ICE_IDS og CAVE_IDS leiðast af þeim.
    "pools": {
        2: {"nykur": 3, "skoffin": 3, "skotta": 2, "draugur": 2, "tilberi": 1,
            "svipur": 2, "skeljaskrimsli": 2},
        3: {"stufur": 3, "hurdaskellir": 2, "ketkrokur": 3, "skoffin": 1, "skotta": 1,
            "utilegumadur": 1, "bjugnakraekir": 2, "skyrgamur": 2},
    },
    # tests/test_p26_perf.py (ALL): viðbæturnar, í stafrófsröð.
    "addon_names": ("aim_arrow", "atmosphere", "boli", "boss_frame", "camfeel", "decals",
                    "detail",
                    "events", "fylgja", "galdravedur", "haunts", "moods", "nesti",
                    "show_djakni",
                    "show_gryla",
                    "show_jolakottur", "show_natttroll", "show_ormur", "skammdegi", "staves",
                    "v23_runir", "v24_krossgotur", "v25_elite", "v28_vopn",
                    "v29_verur", "v32_herbergi", "v39_atburdir", "vfx", "void"),
}
