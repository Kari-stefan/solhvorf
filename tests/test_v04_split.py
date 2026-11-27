"""V04: skipting states/run.py í mixin-klasa (engin breyting á hegðun).

Listarnir hér að neðan eru skráðir úr óskiptri run.py (eftir bylgju 0, v3) og skrifaðir
orðrétt inn: allar aðferðir RunState og einingin sem á hverja þeirra eftir skiptinguna
(taflan í PLAN-V3.md, V04), öll nöfn á einingastigi gömlu run.py og öll eigindi sem
RunState() setti í __init__. Síðari pakkar mega bæta við aðferðum, nöfnum og eigindum;
ekkert af þessu má hverfa eða flytjast annað.
"""

import inspect

import solhvorf.states.run as run_mod
import solhvorf.states.run_parts as run_parts
from solhvorf.states.base import GameState
from solhvorf.states.run import RunState
from solhvorf.states.run_boss import BossHallMixin
from solhvorf.states.run_debug import RunDebugMixin
from solhvorf.states.run_feel import RunFeelMixin
from solhvorf.states.run_rooms import RoomFightMixin

MIXINS = (BossHallMixin, RoomFightMixin, RunDebugMixin, RunFeelMixin)
OWNER = {"run": RunState, "run_boss": BossHallMixin, "run_rooms": RoomFightMixin,
         "run_debug": RunDebugMixin, "run_feel": RunFeelMixin}

OLD_METHODS = {
    "run": (
        "__init__", "time_s", "enter", "exit", "_collect_garbage", "_subscribe", "_bus",
        "bus", "biome", "map_reveal", "base_stat", "stat", "take_rune", "_apply_rune_stats",
        "see_all", "_seed_rng", "_reset_floor_objects", "_start_player", "_setting",
        "_on_settings_changed", "_reset_hud", "_weapon_id", "_clear_buffer",
        "_load_test_room", "load_floor", "_floor_hooks", "_special_props", "can_open_overlay",
        "open_rune_choice", "_use_rune_stone", "_use_merchant", "next_floor",
        "_do_next_floor", "_finish_run_victory", "spawn_pickup", "spawn_enemy", "spawn_boss",
        "_flush_spawn_queue", "add_zone", "_update_zones", "spawn_projectile",
        "_draw_boss_card", "_emit", "_banner", "_on_player_died", "abandon", "end_on_close",
        "_hint", "_update_hints", "summary", "_game_over", "handle_input", "_nearest_prop",
        "_update_sight", "_collect_lights", "update", "_freeze", "_update_cracks",
        "_update_game", "_update_always", "_update_particles", "_ambient_ok", "_remove_dead",
        "draw", "_effects", "_prompt_text", "_draw_room_labels", "debug_info",
    ),
    "run_boss": (
        "hall_boss_id", "in_boss_hall", "hall_braziers", "hall_rect_px", "boss_spawn_pos",
        "intro_time_ms", "boss_card_visible", "ambient_mult", "_check_boss_fight",
        "_start_boss_fight", "_hall_barrel_alive", "_spawn_hall_barrel", "_update_boss_fight",
        "_drop_rock", "_finish_boss_fight", "_try_skip_intro",
    ),
    "run_rooms": (
        "_close_gates", "_free_from_gates", "_gates_changed", "_update_rooms", "fight_pool",
        "_start_fight", "_finish_fight", "roll_reward", "_awake", "_update_shadow",
        "_shadow_spawn_pos", "_on_oil_empty", "_dismiss_shadow",
    ),
    "run_debug": (
        "_open_tiles", "_debug_kill_all", "debug_skip_room", "debug_boss_step", "stairs",
        "_debug_skip_room", "_debug_boss", "_debug_spawn", "setup_benchmark",
        "_bench_keep_player", "benchmark_fill",
    ),
    "run_feel": (
        "time_scale", "hit_stop", "slow_motion", "_feel", "_apply_feel", "_on_player_hit",
        "_hurt_direction", "_on_hp_fx", "_on_enemy_killed", "_on_damage_dealt",
        "_on_boss_phase", "_on_boss_defeated", "_on_daybreak", "_on_flare_used",
        "_on_projectile_exploded", "_on_oil_changed", "_on_brazier_changed", "_on_dash_used",
        "_on_barrel_opened", "_on_chest_opened", "_on_pickup_taken",
    ),
}

OLD_MODULE_NAMES = (
    "gc", "math", "random", "pygame", "Vector2", "config", "strings", "AddonHost",
    "CollisionSystem", "circle_hits_wall", "WEAPON_CLASSES", "TELEGRAPH_CORE_DIM",
    "TELEGRAPH_LINE_PX", "COLORS", "ELITE", "ENEMIES", "FEEL", "FIXED_DT", "FLARE",
    "HALL_BARREL_S", "LAMP", "PALETTE", "PARTICLES", "PLAYER", "POOLS", "RUNE_OFFERS",
    "SILVER", "SLOWMO", "SCALE", "SOFTLIGHT", "TILE", "TIMING", "UI", "VIEW", "WAVES",
    "WINDOW", "WORLD", "Camera", "BUFFERED_ACTIONS", "ObjectPool", "mix_seed", "BOSS_CLASSES",
    "ENEMY_CLASSES", "HEART_HP", "STONE_COLOR", "STONE_RADIUS", "Pickup", "Player",
    "Projectile", "Barrel", "Brazier", "Chest", "Gate", "Npc", "RuneStone", "Stairs",
    "DamageNumbers", "PostFX", "low_hp", "LightMap", "ParticleSystem", "RuneManager",
    "layout", "HUD", "Minimap", "draw_text", "BIOME_ORDER", "Biome", "ConfinementNet",
    "Floor", "T_CRACK", "T_FLOOR", "T_WALL", "FlowField", "Fov", "FloorGenerator",
    "SEALS_REQUIRED", "RunContext", "WaveDirector", "FightWatchdog", "GameState",
    "TEST_FLOOR_SIZE", "TEST_ROOM", "TEST_PILLARS", "TEST_PILLAR_SIZE", "TEST_BIOME",
    "GATED_ROOM_TYPES", "CRACK_LIGHT_COLOR", "RUNE_STONE_LIGHT_RADIUS",
    "RUNE_STONE_LIGHT_COLOR", "LIGHT_CULL_MARGIN", "DEBUG_OIL_STEP", "FLARE_RING_MS",
    "FLARE_RING_COLOR", "FLARE_RING_WIDTH", "FLARE_LIGHT_STEPS", "FLARE_FLASH_COLOR",
    "FLARE_FLASH_ALPHA", "FLARE_FLASH_MS", "PROJECTILE_LIGHT_COLOR", "BLAST_LIGHT_COLOR",
    "BLAST_LIGHT_STEPS", "BLAST_PARTICLES", "BLAST_PARTICLE_COLORS", "BLAST_TRAUMA_MULT",
    "DEFAULT_WEAPON", "LAMP_EMBER_OFFSET", "BRAZIER_FLAME_OFFSET", "PICKUP_PARTICLE_COLORS",
    "CHEST_PARTICLE_COLORS", "AMBIENT_DRIFT_SPEED", "AMBIENT_DRIFT_DEG", "PARTICLE_SEED_SALT",
    "COMBAT_SEED_SALT", "ELITE_DEATH_COLOR", "HURT_FLASH_ALPHA", "HURT_FLASH_MS",
    "BOSS_PHASE_FLASH_COLOR", "BOSS_PHASE_FLASH_ALPHA", "BOSS_PHASE_FLASH_MS",
    "BOSS_SPAWN_OFFSET_TILES", "BOSS_HALL_WALL_TILES", "INTRO_QUAKE_MS", "BOSS_CARD_MS",
    "DARK_HALL_BOSSES", "DARK_HALL_MULT", "DARK_HALL_FADE_MS", "INTRO_TRAUMA",
    "INTRO_ROCK_MS", "INTRO_ROCK_COUNT", "INTRO_GATE_DUST", "INTRO_SEED_SALT",
    "NO_RUNE_CHOICE_BOSSES", "REWARD_KINDS", "SPAWN_RING_RADIUS", "SHADOW_ID",
    "ZONE_SLOW_REFRESH", "ZONE_CORE_FRACTION", "ZONE_MIST", "ZONE_MIST_DIM",
    "BENCH_ENEMY_IDS", "BENCH_MIN_PLAYER_DIST", "BENCH_IFRAMES_MS", "BENCH_PROJ_RADIUS",
    "BENCH_PROJ_COLOR", "BENCH_PARTICLE_PRESETS", "BENCH_RATE_BURST", "GATE_CLEAR_EPS",
    "DEBUG_SPAWN_COUNT", "DEBUG_SPAWN_ID", "DEBUG_SPAWN_RADIUS_TILES", "_TIMER_EPS_MS",
    "HINT_DASH_WALK_PX", "HINT_PROP_RADIUS_PX", "ambient_drift", "vignette_strength",
    "sight_radius_tiles", "ActiveFlare", "ActiveBlast", "Zone", "apply_zones",
    "SpawnWarnings", "build_test_floor", "RunState",
)

OLD_INSTANCE_ATTRS = (
    "_bench", "_bench_area", "_bench_tiles", "_card_band", "_crack_ms", "_cracks",
    "_death_ms", "_death_summary", "_defer_floor_hooks", "_ended_sent", "_event_scope",
    "_fight_budget", "_fight_room", "_fights_begun", "_floor_image_of", "_hall_barrel_ms",
    "_intro_rng", "_intro_rock_ms", "_intro_skippable", "_last_tile", "_lock_ms",
    "_lock_room", "_pending_game_over", "_pending_next_floor", "_pending_victory",
    "_room_tile", "_shadow_ms", "_sight_px", "_sight_tile", "_walked_px", "addons", "barrels",
    "benchmark", "blasts", "boss", "boss_gates", "braziers", "camera", "collision",
    "confinement", "ctx", "damage_numbers", "director", "enemies", "entities", "flares",
    "floor", "floor_image", "flow", "fx", "game", "garments", "hit_stop_ms", "hud",
    "lightmap", "merchant_rune", "merchant_sold", "minimap", "particles", "pickups", "player",
    "projectiles", "props", "reveal_all", "reveal_map", "rng", "room", "room_gates",
    "rune_stones", "seed", "shadow", "slowmo_ms", "slowmo_scale", "spawn_queue",
    "spawn_warnings", "test_room", "visible", "watchdog", "zones",
)

# Dunder-nöfn sem Python setur sjálft í __dict__ klasa (ekki gögn klasans)
CLASS_DUNDERS = {"__module__", "__qualname__", "__doc__", "__dict__", "__weakref__",
                 "__firstlineno__", "__static_attributes__"}


def _owner(cls, name):
    """Klasinn í MRO sem skilgreinir `name` (eins og uppfletting eiginda)."""
    return next((c for c in cls.__mro__ if name in c.__dict__), None)


def _function(obj):
    if isinstance(obj, property):
        return obj.fget
    if isinstance(obj, (staticmethod, classmethod)):
        return obj.__func__
    return obj


def test_runstate_bases_in_order():
    assert RunState.__bases__ == (BossHallMixin, RoomFightMixin, RunDebugMixin,
                                  RunFeelMixin, GameState)
    for mixin in MIXINS:
        assert mixin.__bases__ == (object,)


def test_methods_unchanged():
    total = 0
    for module, names in OLD_METHODS.items():
        expected = OWNER[module]
        for name in names:
            total += 1
            owner = _owner(RunState, name)
            assert owner is expected, (name, owner, expected)
            assert owner.__module__ == f"solhvorf.states.{module}", name
            fn = _function(owner.__dict__[name])
            assert inspect.isfunction(fn), name
            assert fn.__module__ == f"solhvorf.states.{module}", name
            assert hasattr(RunState, name), name
    assert total == len({n for names in OLD_METHODS.values() for n in names})
    # time_s er property með setter, hin eru aðferðir eða property eins og áður
    assert isinstance(RunState.__dict__["time_s"], property)
    assert RunState.__dict__["time_s"].fset is not None
    assert isinstance(RunFeelMixin.__dict__["time_scale"], property)
    assert isinstance(RunFeelMixin.__dict__["_feel"], staticmethod)
    assert isinstance(RunDebugMixin.__dict__["_open_tiles"], staticmethod)
    # Eigindin sem __init__ setur eru öll enn til (RunState án Game)
    attrs = vars(RunState())
    missing = [a for a in OLD_INSTANCE_ATTRS if a not in attrs]
    assert not missing, missing


def test_old_module_names_still_exported():
    missing = [n for n in OLD_MODULE_NAMES if not hasattr(run_mod, n)]
    assert not missing, missing
    # Það sem fór í run_parts.py er sami hlutur í báðum einingum
    moved = [n for n in OLD_MODULE_NAMES if n in vars(run_parts) and n != "RunState"]
    for n in moved:
        assert getattr(run_mod, n) is getattr(run_parts, n), n
    for n in ("Zone", "apply_zones", "ActiveFlare", "BENCH_ENEMY_IDS",
              "BENCH_MIN_PLAYER_DIST", "BOSS_CARD_MS", "build_test_floor", "SHADOW_ID",
              "_TIMER_EPS_MS"):
        assert n in moved, n
    assert run_mod.RunState is RunState


def test_mixins_stateless():
    for mixin in MIXINS:
        d = mixin.__dict__
        assert "__init__" not in d, mixin
        assert "__slots__" not in d, mixin
        for name, value in d.items():
            if name in CLASS_DUNDERS:
                continue
            assert isinstance(value, (property, staticmethod, classmethod)) \
                or inspect.isfunction(value), (mixin.__name__, name, type(value))
    # Allt ástand er sett í RunState.__init__ (run.py)
    assert "__init__" in RunState.__dict__


def test_draw_boss_card_stays_in_run_module():
    assert RunState._draw_boss_card.__module__ == "solhvorf.states.run"
    assert "_draw_boss_card" in RunState.__dict__
    # Prófin skipta út solhvorf.states.run.draw_text: nafnspjaldið les það úr run.py
    assert "draw_text" in RunState._draw_boss_card.__code__.co_names
    assert RunState._draw_boss_card.__globals__ is vars(run_mod)
