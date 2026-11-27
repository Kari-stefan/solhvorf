# tests/test_p27_balance.py: P27 · varnarpróf jafnvægis nýs efnis (áfangi 2)
#
# Stöðug próf (engin spilun, engar tímamælingar) sem festa REGLUR hönnunarinnar fyrir
# nýja efnið (P16–P22), lesnar úr config.py, svo seinni breytingar á tölum brjóti þær
# ekki óvart. Auk þess talning með föstum seeds (40 seeds × 3 hæðir, hrein föll
# viðbótanna eins og RunState kallar á þau í on_floor) um staðsetningu hluta.
import random

import pytest
from pygame.math import Vector2

from solhvorf import config as C
from solhvorf.addons import boli as boli_mod
from solhvorf.addons import haunts as haunts_mod
from solhvorf.addons.moods import FIGHT_SALT
from solhvorf.strings import STAVE_TEXT
from solhvorf.world import events as ev
from solhvorf.world import moods as wm
from solhvorf.world.floor import T_WALL
from solhvorf.world.generator import FloorGenerator

from expected_counts import EXPECTED

NEW_ENEMIES = ("utburdur", "sending", "haugbui", "gluggagaegir", "thorgeirsboli")
MIN_WARN_MS = 400
SAMPLE_SEEDS = range(1, 41)
FLOORS = (1, 2, 3)


# ══ Damage: 1 eða 2 ══════════════════════════════════
def _player_damage_keys(d):
    """Lyklar sem eru damage á Sunnu: "damage" og "*_damage", ekki margfaldarar né
    damage á óvini (bragur: enemy_damage)."""
    return [k for k in d if (k == "damage" or k.endswith("_damage"))
            and not k.startswith("enemy_") and "mult" not in k]


@pytest.mark.parametrize("enemy_id", NEW_ENEMIES)
def test_new_enemy_damage_is_1_or_2(enemy_id):
    cfg = C.ENEMIES[enemy_id]
    keys = _player_damage_keys(cfg)
    assert "damage" in keys
    for k in keys:
        assert cfg[k] in (1, 2), (enemy_id, k, cfg[k])


@pytest.mark.parametrize("mood_id", ("hrun", "glodagos"))
def test_mood_hazard_damage_is_1_or_2(mood_id):
    spec = C.MOODS[mood_id]
    keys = _player_damage_keys(spec)
    assert keys == ["player_damage"]
    assert spec["player_damage"] in (1, 2)


def test_skafrenningur_does_no_damage():
    assert not _player_damage_keys(C.MOODS["skafrenningur"])


# ══ Viðvaranir ≥ 400 ms ══════════════════════════════
def _warn_items():
    out = []
    for eid in NEW_ENEMIES:
        for k, v in C.ENEMIES[eid].items():
            if "windup" in k or "telegraph" in k or k == "warn" or k.endswith("warn_ms"):
                out.append((f"ENEMIES[{eid}][{k}]", v))
    for mid in ("hrun", "skafrenningur", "glodagos"):
        for k, v in C.MOODS[mid].items():
            if "telegraph" in k or "warn" in k or "windup" in k:
                out.append((f"MOODS[{mid}][{k}]", v))
    for name, d in (("GALDRAVEDUR", C.GALDRAVEDUR), ("EVENTS", C.EVENTS),
                    ("HAUNTS", C.HAUNTS), ("BOLI", C.BOLI)):
        for k, v in d.items():
            if "telegraph" in k or "warn" in k or "windup" in k:
                out.append((f"{name}[{k}]", v))
    # viðvaranir sem heita annað: Haugbúi rís, boli kemur
    out.append(("HAUNTS[rise_ms]", C.HAUNTS["rise_ms"]))
    out.append(("BOLI[arrive_ms]", C.BOLI["arrive_ms"]))
    return out


def test_warning_keys_found():
    names = {n for n, _ in _warn_items()}
    for must in ("ENEMIES[utburdur][windup_ms]", "ENEMIES[utburdur][wail_windup_ms]",
                 "ENEMIES[sending][windup_ms]", "ENEMIES[haugbui][flame_windup_ms]",
                 "ENEMIES[gluggagaegir][windup_ms]", "ENEMIES[thorgeirsboli][roar_windup_ms]",
                 "MOODS[hrun][telegraph_ms]", "MOODS[glodagos][telegraph_ms]",
                 "MOODS[skafrenningur][warn_ms]", "GALDRAVEDUR[telegraph_ms]",
                 "EVENTS[spawn_warn_ms]"):
        assert must in names


@pytest.mark.parametrize("name,value", _warn_items())
def test_every_warning_at_least_400_ms(name, value):
    assert value >= MIN_WARN_MS, (name, value)


# ══ Líkur á bilinu 0–1 ═══════════════════════════════
def _prob_items():
    out = [
        ("EVENTS.haugaeldur.dig.wake_chance", C.EVENTS["haugaeldur"]["dig"]["wake_chance"]),
        ("EVENTS.draugaljos.follow.stash_chance", C.EVENTS["draugaljos"]["follow"]["stash_chance"]),
        ("EVENTS_P21.encounter_chance", C.EVENTS_P21["encounter_chance"]),
        ("GALDRAVEDUR.chance", C.GALDRAVEDUR["chance"]),
        ("HAUNTS.haug_chance", C.HAUNTS["haug_chance"]),
        ("HAUNTS.glugg_chance", C.HAUNTS["glugg_chance"]),
        ("HAUNTS.glugg_corridor_chance", C.HAUNTS["glugg_corridor_chance"]),
        ("MOODS.chance", C.MOODS["chance"]),
        ("MOODS.hrun.on_player", C.MOODS["hrun"]["on_player"]),
        ("MOODS.hrun.on_enemy", C.MOODS["hrun"]["on_enemy"]),
        ("MOODS.hrun.on_player+on_enemy", C.MOODS["hrun"]["on_player"] + C.MOODS["hrun"]["on_enemy"]),
        ("BOLI.chance", C.BOLI["chance"]),
        ("LAMP.drop_chance+veidistafur", C.LAMP["drop_chance"] + C.STAVES["veidistafur"]["add"]),
        ("thorgeirsboli.trail_slow", C.ENEMIES["thorgeirsboli"]["trail_slow"]),
        ("utburdur.wail_light_mult", C.ENEMIES["utburdur"]["wail_light_mult"]),
    ]
    return out


@pytest.mark.parametrize("name,p", _prob_items())
def test_probabilities_between_0_and_1(name, p):
    assert 0.0 <= p <= 1.0, (name, p)


# ══ Verð atburða og engin peningavél ═════════════════
def _all_options():
    for eid in ev.ALL_IDS:
        for opt in ev.options(eid):
            yield eid, opt


def _silver_back_max(eid, opt):
    """Mesta silfur sem kosturinn getur gefið beint (án margfaldara og án óvina)."""
    cfg = ev.option_cfg(eid, opt)
    best = 0
    for key in ("silver", "reward"):
        v = cfg.get(key)
        if v is None:
            continue
        best = max(best, max(v) if isinstance(v, (tuple, list)) else v)
    return best


@pytest.mark.parametrize("eid,opt", list(_all_options()))
def test_event_costs_not_negative(eid, opt):
    cfg = ev.option_cfg(eid, opt)
    for key in ("cost_silver", "cost_oil", "lose_oil"):
        assert cfg.get(key, 0) >= 0, (eid, opt, key)


def _paid_silver_options():
    out = []
    for eid, opt in _all_options():
        if ev.costs(eid, opt)[0] <= 0:
            continue
        out.append(pytest.param(eid, opt, id=f"{eid}-{opt}"))
    return out


def test_paid_silver_options_exist():
    paid = {(e, o) for e, o in _all_options() if ev.costs(e, o)[0] > 0}
    assert {("alfasteinn", "offer"), ("dvergasteinn", "sharpen"), ("dvergasteinn", "oil"),
            ("krummi", "feed"), ("fylgja", "bite")} <= paid


@pytest.mark.parametrize("eid,opt", _paid_silver_options())
def test_paid_option_returns_less_silver_than_it_costs(eid, opt):
    assert _silver_back_max(eid, opt) < ev.costs(eid, opt)[0], (eid, opt)


def test_each_event_at_most_once_per_run():
    """Enginn atburður kemur tvisvar í sama runi (engin endurtekin tekjulind)."""
    for seed in range(1, 200):
        picks = [ev.pick_event(seed, n) for n in FLOORS]
        assert len(set(picks)) == len(picks)
        plan = ev.encounter_plan(seed)
        assert len(set(plan.values())) == len(plan)


def test_free_option_always_exists():
    """Hver atburður hefur kost sem kostar ekkert (silfur, lýsi né lýsistap)."""
    for eid in ev.ALL_IDS:
        assert any(ev.costs(eid, o) == (0, 0.0) and not ev.option_cfg(eid, o).get("lose_oil")
                   for o in ev.options(eid)), eid


# ══ Bragur: engin hætta fyrstu safe_ms ═══════════════
def test_mood_safe_ms_at_least_1500():
    assert C.MOODS["safe_ms"] >= 1500


class _Player:
    def __init__(self, pos):
        self.pos = Vector2(pos)
        self.velocity = Vector2(0, 0)
        self.radius = C.PLAYER["radius"]
        self.dead = False
        self.hooked = False

    def on_ice(self):
        return False


class _Coll:
    def __init__(self):
        self.attacks = []

    def add_attack(self, a):
        self.attacks.append(a)

    def deal_damage(self, *a, **k):
        return False


class _World:
    def __init__(self, floor, room):
        self.floor = floor
        self.player = _Player(room.center_px())
        self.enemies = []
        self.collision = _Coll()
        self.projectiles = None
        self.zones = []
        self.particles = None


@pytest.mark.parametrize("mood_id,biome", (("hrun", 1), ("skafrenningur", 2), ("glodagos", 3)))
def test_mood_no_hazard_before_safe_ms(mood_id, biome):
    floor = FloorGenerator().generate(7, biome)
    room = next(r for r in floor.rooms if r.type == "combat")
    world = _World(floor, room)
    mood = wm.MOOD_CLASSES[mood_id](world, room, random.Random(3))
    mood.start()
    dt = C.FIXED_DT
    t = 0.0
    first = None
    while t < C.MOODS["safe_ms"] + 4000:
        mood.update(dt)
        t += dt * 1000.0
        active = bool(world.collision.attacks) or getattr(mood, "phase", "idle") != "idle"
        if active and first is None:
            first = t
    assert first is not None, "bragurinn gerði aldrei neitt"
    assert first >= C.MOODS["safe_ms"] - dt * 1000.0, (mood_id, first)


# ══ Pool ═════════════════════════════════════════════
@pytest.mark.parametrize("biome", (2, 3))
def test_pools_2_and_3_have_no_new_creature(biome):
    assert not set(C.WAVES["pools"][biome]) & set(NEW_ENEMIES)


def test_pool_1_draugur_has_highest_weight():
    pool = C.WAVES["pools"][1]
    top = max(pool.values())
    assert pool["draugur"] == top
    assert [k for k, v in pool.items() if v == top] == ["draugur"]


def test_new_creatures_outside_waves_have_no_threat():
    """Fundir (Haugbúi, Gluggagægir, Þorgeirsboli) eru ekki keyptir í bylgjur."""
    for eid in ("haugbui", "gluggagaegir", "thorgeirsboli"):
        assert C.ENEMIES[eid]["threat"] == 0
        assert all(eid not in pool for pool in C.WAVES["pools"].values())


# ══ Galdrastafir ═════════════════════════════════════
def test_six_staves_have_text_and_glyph():
    order = C.STAVES["order"]
    assert len(order) == EXPECTED["staves"] and len(set(order)) == EXPECTED["staves"]
    for sid in order:
        assert sid in C.STAVES
        txt = STAVE_TEXT[sid]
        for k in ("name", "origin", "effect", "banner"):
            assert isinstance(txt.get(k), str) and txt[k].strip(), (sid, k)
        glyph = C.STAVE_GLYPHS[sid]
        assert len(glyph) >= 4
        g = C.STAVE_GLYPH_GRID
        for item in glyph:
            assert len(item) in (3, 4)
            assert all(-0.01 <= v <= g + 0.01 for v in item[:2]), (sid, item)


# ══ Lyklar sem kóðinn les ════════════════════════════
REQUIRED_KEYS = {
    "STAVES": ("order", "offer", "seed_salt", "elite_page", "page_enemies", "page_search_tiles",
               "page_gap_tiles", "page_light_radius", "kaupaloki", "veidistafur", "ginfaxi",
               "rosahringur", "thjofastafur", "draumstafur"),
    "EVENTS": ("order", "room_types", "seed_salt", "min_gap_tiles", "center_gap_tiles",
               "wall_gap_tiles", "spawn_warn_ms", "spawn_dist", "spawn_stagger_ms", "light_radius",
               "alfasteinn", "haugaeldur", "krummi", "dvergasteinn", "draugaljos"),
    "EVENTS_P21": ("order", "encounter_chance", "room_types", "seed_salt", "fylgja",
                   "oskasteinn", "companion"),
    "MOODS": ("chance", "room_types", "biome_mood", "safe_ms", "seed_salt", "hrun",
              "skafrenningur", "glodagos"),
    "HAUNTS": ("salt_haug", "salt_glugg", "seed_mul", "floor_mul", "haug_chance", "haug_dx",
               "haug_dy", "haug_clear", "rise_ms", "glugg_biome", "glugg_chance",
               "glugg_corridor_chance", "glugg_door_gap", "light_radius", "light_color",
               "flame_dy"),
    "GALDRAVEDUR": ("biomes", "chance", "cleared_needed", "count", "enemy", "dist",
                    "telegraph_ms", "gust_ms"),
    "BOLI": ("biomes", "chance", "seed_mul", "floor_mul", "salt", "salt_loot", "door_gap",
             "feature_gap", "center_gap", "edge_gap", "arrive_ms", "shake_trauma",
             "corner_inset"),
}
SUB_KEYS = {
    ("MOODS", "hrun"): ("interval_ms", "jitter_ms", "telegraph_ms", "active_ms", "radius",
                        "player_damage", "enemy_damage", "on_player", "on_enemy", "lead_s",
                        "scatter_px", "source_id"),
    ("MOODS", "skafrenningur"): ("interval_ms", "jitter_ms", "warn_ms", "gust_ms", "ramp_ms",
                                 "push_px_s", "ice_mult"),
    ("MOODS", "glodagos"): ("craters", "interval_ms", "jitter_ms", "telegraph_ms", "active_ms",
                            "radius", "player_damage", "enemy_damage", "glow_ms", "glow_radius",
                            "door_clear_tiles", "brazier_clear_tiles", "spacing_tiles",
                            "spacing_min_tiles", "source_id"),
    ("EVENTS_P21", "companion"): ("follow_dist", "trail_step", "trail_len", "speed",
                                  "catchup_speed", "catchup_dist", "teleport_dist", "sit_ms",
                                  "warn_range", "pointer_dist", "pointer_clear", "dodge_range",
                                  "dodge_px", "dodge_ms", "gate_px"),
    ("STAVES", "kaupaloki"): ("stat", "mul"),
    ("STAVES", "veidistafur"): ("stat", "add"),
    ("STAVES", "ginfaxi"): ("stat", "mul"),
    ("STAVES", "rosahringur"): ("per_fight",),
    ("STAVES", "thjofastafur"): ("refund_mult", "glow_ms"),
    ("STAVES", "draumstafur"): ("reveal",),
}


@pytest.mark.parametrize("name", sorted(REQUIRED_KEYS))
def test_tables_have_keys_code_reads(name):
    table = getattr(C, name)
    missing = [k for k in REQUIRED_KEYS[name] if k not in table]
    assert not missing, (name, missing)
    for (tname, sub), keys in SUB_KEYS.items():
        if tname != name:
            continue
        miss = [k for k in keys if k not in table[sub]]
        assert not miss, (name, sub, miss)


def test_event_options_have_their_tables():
    for eid in ev.ALL_IDS:
        cfg = ev.cfg(eid)
        assert tuple(cfg["options"])
        for opt in cfg["options"]:
            assert isinstance(cfg[opt], dict), (eid, opt)
    d = C.EVENTS
    assert {"cost_silver", "blessings", "heal", "oil", "damage_bonus"} <= set(d["alfasteinn"]["offer"])
    assert {"lose_oil", "spawn", "count"} <= set(d["alfasteinn"]["knock"])
    assert {"dig_ms", "silver", "wake_chance", "spawn", "fallback", "fallback_elite"} <= \
        set(d["haugaeldur"]["dig"])
    assert {"cost_oil", "silver"} <= set(d["haugaeldur"]["douse"])
    assert {"cost_silver", "reveal", "reward"} <= set(d["krummi"]["feed"])
    assert {"cost_silver", "damage_bonus"} <= set(d["dvergasteinn"]["sharpen"])
    assert {"cost_silver", "oil"} <= set(d["dvergasteinn"]["oil"])
    assert {"stash_chance", "oil", "silver", "spawn", "fallback", "count", "float_ms",
            "float_px"} <= set(d["draugaljos"]["follow"])
    p = C.EVENTS_P21
    assert {"oil"} <= set(p["oskasteinn"]["light"])
    assert {"heal", "needs_hurt"} <= set(p["oskasteinn"]["life"])
    assert {"silver"} <= set(p["oskasteinn"]["wealth"])
    assert {"companion"} <= set(p["fylgja"]["hand"])
    assert {"cost_silver", "companion"} <= set(p["fylgja"]["bite"])


def test_galdravedur_enemy_and_biomes():
    assert C.GALDRAVEDUR["enemy"] in C.ENEMIES
    assert 1 not in C.GALDRAVEDUR["biomes"]
    assert 1 not in C.BOLI["biomes"]
    assert C.HAUNTS["glugg_biome"] == 3


# ══ Talning: staðsetning hluta (40 seeds × 3 hæðir) ══
def _gate_tile(tiles):
    cx = sum(t[0] for t in tiles) / len(tiles)
    cy = sum(t[1] for t in tiles) / len(tiles)
    return (int(cx + 0.5), int(cy + 0.5))


def _base_prop_tiles(floor):
    out = set()
    if floor.boss_room is not None:
        out.update(_gate_tile(d) for d in floor.boss_room.doors)
    for room in floor.rooms:
        if room.type in ("combat", "elite"):
            out.update(_gate_tile(d) for d in room.doors)
        out.update(tuple(t) for t in room.braziers)
        if room.type in ("chest", "rune", "merchant"):
            out.add(room.center_tile())
    out.update(tuple(t) for t in floor.barrels)
    return out


def _object_tiles(floor, objs, keys):
    """P28 · tiles sem hlutir standa á (eins og leikurinn sér þá í run.props og meðal
    vera utan bylgna): hlið (dyra-tiles og miðja), eldstæði, tunnur, sértegundir og
    hlutir nýja efnisins í `keys`."""
    out = set(_base_prop_tiles(floor))
    for room in floor.rooms:
        if room.type in ("combat", "elite") or room is floor.boss_room:
            for door in room.doors:
                out.update(tuple(t) for t in door)
    for k in keys:
        out.update(tuple(t) for t in objs.get(k, ()))
    return out


def _plan(seed, n):
    """Hlutir nýja efnisins á hæðinni: {nafn: [tiles]} (sama röð og leikurinn: on_floor,
    með Gluggagægi á eftir events og boli (P28) og gígum þegar bardaginn hefst)."""
    floor = FloorGenerator().generate(seed, n)
    objs = {}
    haug = haunts_mod.plan_haug(floor, seed, n)
    if haug is not None:
        objs["haug"] = haunts_mod.haug_tiles(floor, haug)
    spot = ev.find_spot(floor, seed, n)
    main_room = main_tile = None
    if spot is not None:
        main_room, main_tile = spot
        objs["event"] = [main_tile]
    if ev.pick_encounter(seed, n) is not None:
        es = ev.find_encounter_spot(floor, seed, n, exclude_room=main_room,
                                    avoid=(main_tile,) if main_tile else ())
        if es is not None:
            objs["encounter"] = [es[1]]
    extra = _base_prop_tiles(floor)
    extra.update(t for k in ("event", "encounter") for t in objs.get(k, ()))
    hide = boli_mod.plan_hide(floor, seed, n, extra=extra)
    if hide is not None:
        objs["boli_hide"] = [tuple(t) for t in hide["tiles"]]
    glugg = haunts_mod.plan_glugg(floor, seed, n, avoid=_object_tiles(
        floor, objs, ("haug", "event", "encounter", "boli_hide")))
    if glugg is not None:
        objs["gluggagaegir"] = [floor.tile_at(glugg)]
    mroom, mood_id = wm.pick_mood(seed, n, floor)
    if mood_id == "glodagos":
        rng = random.Random(wm.mood_seed(seed, n) ^ FIGHT_SALT ^ (mroom.index * 7919))
        avoid = _object_tiles(floor, objs, ("event", "encounter", "boli_hide", "gluggagaegir"))
        objs["craters"] = list(wm.crater_tiles(_World(floor, mroom), mroom, rng, avoid=avoid))
    return floor, objs


def _blockers(floor):
    b = {}
    for room in floor.rooms:
        for door in room.doors:
            for t in door:
                b[tuple(t)] = "door"
        for t in room.braziers:
            b[tuple(t)] = "brazier"
        for px, py in room.pillars:
            for t in ((px, py), (px + 1, py), (px, py + 1), (px + 1, py + 1)):
                b[t] = "pillar"
        if room.type in ("chest", "rune", "merchant"):
            b[room.center_tile()] = room.type
    for t in floor.barrels:
        b[tuple(t)] = "barrel"
    return b


@pytest.fixture(scope="module")
def sample():
    return [(seed, n) + _plan(seed, n) for seed in SAMPLE_SEEDS for n in FLOORS]


def test_sample_has_every_kind_of_object(sample):
    kinds = set()
    for _, _, _, objs in sample:
        kinds.update(objs)
    assert {"event", "encounter", "haug", "gluggagaegir", "boli_hide", "craters"} <= kinds


def test_no_new_object_on_door_tile(sample):
    bad = []
    for seed, n, floor, objs in sample:
        doors = {t for t, k in _blockers(floor).items() if k == "door"}
        for name, tiles in objs.items():
            for t in tiles:
                if t in doors or floor.tiles[t[1]][t[0]] == T_WALL:
                    bad.append((seed, n, name, t))
    assert not bad, bad[:10]


STATIC = ("event", "encounter", "haug", "gluggagaegir", "boli_hide")


def test_static_new_objects_not_on_props_or_each_other(sample):
    """Atburður, fundur, haugur, Gluggagægir og húð: ekki á eldstæði, tunnu, súlu, kistu,
    rúnasteini, Huldukonu né hvert ofan á öðru."""
    bad = []
    for seed, n, floor, objs in sample:
        blk = _blockers(floor)
        names = [k for k in STATIC if k in objs]
        for name in names:
            for t in objs[name]:
                if t in blk:
                    bad.append((seed, n, name, blk[t], t))
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if set(objs[a]) & set(objs[b]):
                    bad.append((seed, n, a, b))
    assert not bad, bad[:10]


def test_glodagos_craters_not_on_props_or_new_objects(sample):
    bad = []
    for seed, n, floor, objs in sample:
        if "craters" not in objs:
            continue
        blk = _blockers(floor)
        taken = {t for k in STATIC for t in objs.get(k, ())}
        for t in objs["craters"]:
            if t in blk or t in taken:
                bad.append((seed, n, t, blk.get(t, "new")))
    assert not bad, bad[:10]
