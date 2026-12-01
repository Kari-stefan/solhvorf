"""v3 · V22: hljóð fyrir það sem þegir — nýju hljóðin 27 og lykkjan, atburðir þeirra,
val eftir gögnum atburðar (`resolve`), hlustendurnir (descend, heartbeat) og tengingin
við efnisskrána (PLAN-V3.md, V22).

Samsetningarpróf (standast eftir kóðabúta V22 í skrám annarra pakka): seal og gate_open
(`states/run_rooms.py`), spawn (`states/run.py`), hit_boss (`states/run_feel.py`), kaup hjá
Huldukonu (`states/merchant.py`) og Ömmu (`states/hub.py`) og pásan (`states/pause.py`).
"""

import pytest

pytest.register_assert_rewrite("_state_helpers")

from _state_helpers import *  # noqa: E402,F401,F403

from solhvorf import content, guide  # noqa: E402
from solhvorf.audio import analysis, policy, sounds  # noqa: E402
from solhvorf.audio import audio as audio_mod  # noqa: E402
from solhvorf.audio.audio import EVENT_SOUNDS, AudioManager  # noqa: E402
from solhvorf.audio.dump import default_mix  # noqa: E402
from solhvorf.config import AUDIO, FLARE, LAMP, MUSIC_LOOP_S  # noqa: E402
from solhvorf.content.packs import v22_hljod  # noqa: E402

FRAME = 1 / 60
# Taflan í PLAN-V3.md (V22): id, flokkur, forgangur (lykkjan: None, None).
TABLE = (
    ("lamp_out", "vidvorun", 3), ("immune", "hogg", 2), ("sling", "tid", 1),
    ("swing_atgeir", "tid", 1), ("swing_sax3", "tid", 1), ("swing_stafur", "tid", 1),
    ("knives", "tid", 1), ("ember", "tid", 1), ("lightbolt", "tid", 1),
    ("clink", "smatt", 0), ("hit_boss", "hogg", 2), ("dodge", "umbun", 1),
    ("heart", "umbun", 1), ("revive", "storir", 3), ("step", "smatt", 0),
    ("ready", "smatt", 0), ("barrel", "umbun", 1), ("chest", "umbun", 1),
    ("seal", "umbun", 2), ("gate_open", "storir", 3), ("gate_slam", "storir", 3),
    ("descend", "heimur", 2), ("spawn", "heimur", 2), ("buy", "umbun", 1),
    ("ui_deny", "ui", 1), ("pause_in", "ui", 1), ("pause_out", "ui", 1),
    ("heartbeat", None, None),
)
NEW_IDS = tuple(t[0] for t in TABLE)
NEW_SFX = NEW_IDS[:-1]
SECONDS = {"lamp_out": 0.6, "immune": 0.15, "sling": 0.08, "swing_atgeir": 0.16,
           "swing_sax3": 0.12, "swing_stafur": 0.09, "knives": 0.12, "ember": 0.20,
           "lightbolt": 0.12, "clink": 0.03, "hit_boss": 0.12, "dodge": 0.06,
           "heart": 0.30, "revive": 0.90, "step": 0.03, "ready": 0.035, "barrel": 0.25,
           "chest": 0.60, "seal": 0.45, "gate_open": 1.2, "gate_slam": 0.30,
           "descend": 0.70, "spawn": 0.18, "buy": 0.25, "ui_deny": 0.12, "pause_in": 0.06,
           "pause_out": 0.06, "heartbeat": MUSIC_LOOP_S}   # B4: 1,0 s sveifla × 8
RETRIGGER = {"clink": 60.0, "dodge": 150.0, "spawn": 120.0}
# Grunnlínur EVENT_SOUNDS sem V22 beinir í ný hljóð.
CHANGED_LINES = (
    ("barrel_opened", None, "barrel"), ("chest_opened", None, "chest"),
    ("gates_closed", None, "gate_slam"), ("damage_blocked", None, "immune"),
    ("flare_denied", None, "ui_deny"), ("special_denied", None, "ui_deny"),
    ("brazier_denied", None, "ui_deny"),
)
# Atburðir með gögnum sem velja nýtt hljóð (resolve): (fyrri atburðir, atburður, gögn, id).
RESOLVED_EVENTS = (
    ((), "weapon_swing", {"weapon": "atgeir"}, "swing_atgeir"),
    ((), "weapon_swing", {"weapon": "sax", "combo": 0}, "swing"),
    ((), "weapon_swing", {"weapon": "sax", "combo": 2}, "swing_sax3"),
    ((), "weapon_swing", {"weapon": "stafur"}, "swing_stafur"),
    ((("run_started", {"weapon": "sax"}),), "attack_used", {"slot": "rmb"}, "knives"),
    ((("run_started", {"weapon": "slongva"}),), "attack_used", {"slot": "rmb"}, "ember"),
    ((("run_started", {"weapon": "stafur"}),), "attack_used", {"slot": "rmb"}, "lightbolt"),
    ((("run_started", {"weapon": "atgeir"}),), "attack_used", {"slot": "rmb"}, "throw"),
    ((), "room_cleared", {"index": 3, "seals": 1, "seal": True, "gate": False}, "sting_innsigli"),
    ((), "room_cleared", {"index": 3, "seals": 4, "seal": True, "gate": True}, "gate_open"),
    ((), "room_cleared", {"index": 3, "seals": 0, "seal": False, "gate": False},
     "room_clear"),
)
REGISTRY_EVENTS = [(sid, event, cond) for sid, events in content.REGISTRY.sound_events.items()
                   for event, cond in events]


def _manager(settings=None):
    a = AudioManager(events=EventBus(), settings=dict(
        {"master_volume": 0.8, "sfx_volume": 0.5, "music_volume": 0.6, "muted": False},
        **(settings or {})))
    assert a.init() is True
    pygame.mixer.stop()
    assert a.load_all() == len(sounds.ALL_IDS)
    return a


@pytest.fixture
def audio():
    a = _manager()
    yield a
    a.stop()


def _sv(a):
    s = a.settings
    return s["sfx_volume"] * s["master_volume"]


def _frames(a, n, dt=FRAME):
    for _ in range(n):
        a.update(dt)


def _emit(a, event, **data):
    a.events.emit(event, **data)
    a.events.flush()


# ── Efnisskráin, röð og uppskriftir ────────────────
def test_ids_appended_in_order():
    assert v22_hljod.SOUND_ORDER == NEW_IDS
    assert len(NEW_SFX) == 27
    base, base_loops = sounds.BASE_SOUND_IDS, sounds.BASE_LOOP_IDS
    assert len(base) == 29 and len(base_loops) == 4
    assert sounds.SOUND_IDS[:29] == base
    assert sounds.SOUND_IDS[29:29 + 27] == NEW_SFX
    assert sounds.LOOP_IDS[:4] == base_loops and sounds.LOOP_IDS[4] == "heartbeat"
    assert sounds.ALL_IDS == sounds.SOUND_IDS + sounds.LOOP_IDS
    assert (sounds.sound_ids(), sounds.loop_ids(), sounds.all_ids()) == (
        sounds.SOUND_IDS, sounds.LOOP_IDS, sounds.ALL_IDS)
    reg = content.REGISTRY.sound_ids
    start = reg.index(NEW_IDS[0])
    assert tuple(reg[start:start + len(NEW_IDS)]) == NEW_IDS
    assert set(sounds.RECIPES) == set(sounds.ALL_IDS)
    assert all(sounds.is_loop(i) for i in sounds.LOOP_IDS)
    assert not any(sounds.is_loop(i) for i in sounds.SOUND_IDS)
    with pytest.raises(AttributeError):
        sounds.EKKI_TIL


def test_recipes_class_priority_and_limits():
    for sid, cls, prio in TABLE:
        recipe = sounds.RECIPES[sid]
        assert recipe["seconds"] == pytest.approx(SECONDS[sid]), sid
        assert sounds.duration_s(sid) == pytest.approx(SECONDS[sid])
        if cls is None:
            continue
        assert analysis.class_of(sid) == cls and cls in analysis.CLASSES
        assert policy.priority_of(sid) == prio
        want = RETRIGGER.get(sid, float(AUDIO["retrigger_ms"]))
        assert policy.limits_of(sid) == (want, AUDIO["max_same_sound"])
    hb = sounds.RECIPES["heartbeat"]
    assert hb["loop"] is True and hb["bass"] is True and analysis.is_bass("heartbeat")
    assert analysis.class_of("heartbeat") is None
    # Hvert nýtt hljóð með noise hefur eigið fræ (tests/test_v16_remix.py)
    seeds = [sounds.RECIPES[s].get("seed") for s in NEW_SFX
             if any(ly["kind"] == "noise" for ly in sounds.RECIPES[s]["layers"])]
    assert None not in seeds and len(seeds) == len(set(seeds))


def test_new_sounds_pass_checks():
    metrics = analysis.measure_all()
    bad = {sid: analysis.checks(sid, metrics) for sid in NEW_IDS}
    assert {sid: f for sid, f in bad.items() if f} == {}
    for sid in NEW_IDS:
        s = sounds.build(sid)
        assert len(s) == int(AUDIO["sample_rate"] * SECONDS[sid])
        assert metrics[sid]["clipped"] == 0 and max(abs(v) for v in s) < AUDIO["clip"]
    assert metrics["heartbeat"]["seam_rel"] < analysis.SEAM_REL_MAX
    # Sveiflan (1,0 s, tveir dynkir við 0 og 0,28 s) endurtekin: hver sekúnda eins
    hb = sounds.build("heartbeat")
    sr = AUDIO["sample_rate"]
    assert hb[:sr] == hb[sr:2 * sr] == hb[-sr:]
    # 300 Hz-reglan gildir um allt nema drónin (tests/test_v16_remix.py), líka hjartsláttinn
    assert metrics["heartbeat"]["above_300"] >= analysis.ABOVE_300_MIN
    gains = default_mix()
    for name in analysis.WORST_MIXES:
        peak, clipped = analysis.mixdown(name, *gains)
        assert peak < 0.0 and clipped == 0.0, name


# ── Atburðir: nákvæmlega eitt hljóð ────────────────
@pytest.mark.parametrize("event,cond,sound_id", CHANGED_LINES)
def test_changed_base_lines(event, cond, sound_id):
    assert (event, cond, sound_id) in EVENT_SOUNDS


@pytest.mark.parametrize("before,event,data,sound_id", RESOLVED_EVENTS + tuple(
    ((), e, ({c[0]: c[1]} if c else {}), sid) for e, c, sid in CHANGED_LINES))
def test_new_events_play_exactly_one(audio, before, event, data, sound_id):
    for name, d in before:
        _emit(audio, name, **d)
    assert audio.counts == {}
    _emit(audio, event, **data)
    assert audio.counts.get(sound_id) == 1
    assert sum(audio.counts.values()) == 1


@pytest.mark.parametrize("sound_id,event,cond", REGISTRY_EVENTS)
def test_registry_event_sounds(audio, sound_id, event, cond):
    """G2.22: sama fullyrðing og tests/test_audio.py::test_event_sounds, yfir línur
    efnisskrárinnar."""
    data = {cond[0]: cond[1]} if cond is not None else {}
    _emit(audio, event, **data)
    assert audio.counts.get(sound_id, 0) == 1
    assert sum(audio.counts.values()) == 1


def test_registry_lines_cover_table():
    events = content.REGISTRY.sound_events
    assert events["lamp_out"] == (("oil_empty", None),)
    assert events["sling"] == (("weapon_shot", None),)
    assert events["clink"] == (("projectile_hit_wall", None),)
    assert events["dodge"] == (("iframe_dodge", None),)
    assert events["heart"] == (("healed", None),)
    assert events["revive"] == (("player_revived", None),)
    assert events["step"] == (("player_step", None),)
    assert events["ready"] == (("cooldown_ready", None),)
    assert events["spawn"] == (("enemy_spawned", None),)
    assert events["buy"] == (("purchase", None),)
    assert events["ui_deny"] == (("purchase_failed", None),)
    silent = ("immune", "swing_atgeir", "swing_sax3", "swing_stafur", "knives", "ember",
              "lightbolt", "hit_boss", "barrel", "chest", "seal", "gate_open", "gate_slam",
              "descend", "pause_in", "pause_out", "heartbeat")
    assert all(events[sid] == () for sid in silent)


# ── Val eftir gögnum ───────────────────────────────
class _Boss:
    boss_id = "natttroll"


class _Enemy:
    enemy_id = "draugur"


def test_resolvers():
    r = AudioManager.resolve
    assert set(audio_mod.SOUND_RESOLVERS) == {"swing", "throw", "room_clear", "hit"}
    # Sveiflur: öll vopn og combo Sax
    assert r("swing") == "swing"
    assert r("swing", weapon="atgeir") == "swing_atgeir"
    assert r("swing", weapon="stafur") == "swing_stafur"
    assert r("swing", weapon="slongva") == "swing"
    assert [r("swing", weapon="sax", combo=c) for c in (0, 1, 2)] == [
        "swing", "swing", "swing_sax3"]
    assert r("swing", weapon="sax") == "swing"
    # Sérárásir: Atgeir heldur throw
    assert r("throw") == "throw"
    assert [r("throw", weapon=w) for w in ("atgeir", "sax", "slongva", "stafur")] == [
        "throw", "knives", "ember", "lightbolt"]
    # Innsigli og hlið
    assert r("room_clear") == "room_clear"
    assert r("room_clear", seal=False, gate=False) == "room_clear"
    assert r("room_clear", seal=True) == "sting_innsigli"
    assert r("room_clear", seal=True, gate=True) == "gate_open"
    assert r("room_clear", gate=True) == "gate_open"
    # Högg á Boss
    assert r("hit") == "hit"
    assert r("hit", target=_Boss()) == "hit_boss"
    assert r("hit", target=_Enemy()) == "hit"
    assert r("hit", target=None) == "hit"
    # Önnur id óbreytt, líka með gögnum
    assert r("crit", target=_Boss()) == "crit"
    assert r("enemy_die", enemy_id="draugur") == "die_spirit"       # X31 (V37): andi
    assert r("enemy_die", enemy_id="stufur") == "enemy_die"         # þurs heldur enemy_die
    assert AudioManager(enabled=False).resolve("swing", weapon="atgeir") == "swing_atgeir"


def test_play_keeps_one_parameter_and_events_resolve(audio):
    seen = []
    real = audio.play
    audio.play = lambda sound_id: seen.append(sound_id) or real(sound_id)
    _emit(audio, "weapon_swing", weapon="atgeir", pos=None, angle=0.0, hit=False)
    _emit(audio, "room_cleared", seal=True, gate=True)
    assert seen == ["swing_atgeir", "gate_open"]


# ── Hlustendur (G2.21) ─────────────────────────────
def test_descend_and_heartbeat_listeners(audio):
    _emit(audio, "run_started", weapon="atgeir", seed=1)
    _emit(audio, "floor_entered", biome="hraun")
    assert "descend" not in audio.counts                  # 1. hæð: ekkert
    _emit(audio, "floor_entered", biome="is")
    assert audio.counts["descend"] == 1
    _frames(audio, 60)
    _emit(audio, "floor_entered", biome="hellir")
    assert audio.counts["descend"] == 2
    _emit(audio, "run_started", weapon="atgeir", seed=2)   # núllstillt
    _frames(audio, 60)
    _emit(audio, "floor_entered", biome="hraun")
    assert audio.counts["descend"] == 2
    _frames(audio, 60)
    _emit(audio, "floor_entered", biome="is")
    assert audio.counts["descend"] == 3
    assert "descend" not in [line[1] for line in EVENT_SOUNDS]
    # heartbeat stöðvast strax við player_died og run_ended
    ch = pygame.mixer.Channel(audio_mod.HEART_CHANNEL)
    for stop_event, data in (("player_died", {"source_id": "lava"}),
                             ("run_ended", {"result": "death"})):
        _emit(audio, "hp_changed", hp=1, max_hp=6)
        _frames(audio, 15)
        assert audio.loop_on(7) == "heartbeat" and ch.get_busy()
        assert ch.get_sound() is audio.sounds["heartbeat"]
        _emit(audio, stop_event, **data)
        assert audio.loop_on(7) is None and not ch.get_busy()
        _frames(audio, 5)
        assert not ch.get_busy()
    assert "heartbeat" not in audio.counts and "heartbeat" not in audio.requests


def test_heartbeat_fades_and_follows_sfx_volume(audio):
    ch = pygame.mixer.Channel(7)
    _emit(audio, "hp_changed", hp=2, max_hp=6)
    assert audio.loop_on(7) is None and not ch.get_busy()
    _emit(audio, "hp_changed", hp=1, max_hp=6)
    assert ch.get_busy() and ch.get_sound() is audio.sounds["heartbeat"]
    assert ch.get_volume() == pytest.approx(0.0, abs=0.01)
    _frames(audio, 6)                                   # 100 af 200 ms
    assert ch.get_volume() == pytest.approx(_sv(audio) / 2, abs=0.03)
    _frames(audio, 7)
    assert ch.get_volume() == pytest.approx(_sv(audio), abs=0.02)
    audio.apply_settings({"muted": True})
    assert ch.get_volume() == pytest.approx(0.0, abs=0.01)
    audio.apply_settings({"muted": False, "sfx_volume": 1.0})
    assert ch.get_volume() == pytest.approx(_sv(audio), abs=0.02)
    _emit(audio, "hp_changed", hp=1, max_hp=6)          # sama lykkja: ekkert byrjar upp á nýtt
    assert ch.get_sound() is audio.sounds["heartbeat"]
    _emit(audio, "hp_changed", hp=2, max_hp=6)
    _frames(audio, 6)
    assert 0.0 < ch.get_volume() < _sv(audio)
    _frames(audio, 8)
    assert not ch.get_busy() and audio.loop_on(7) is None
    # Brellur fara aldrei á rás 7
    for sid in ("hit", "swing", "step", "clink", "ready"):
        if audio.play(sid):
            assert audio.last_channel.id >= policy.RESERVED_CHANNELS


def test_set_loop_null_mode_and_unknown():
    a = AudioManager(enabled=False)
    a.set_loop(7, "heartbeat", 200)
    a.update(0.1)
    assert a.loop_on(7) is None
    b = _manager()
    try:
        b.set_loop(7, "hit", 0)                        # brella, ekki lykkja
        b.set_loop(7, "nope", 0)
        assert b.loop_on(7) is None
        b.set_loop(7, "heartbeat", 0)
        assert b.loop_on(7) == "heartbeat"
        b.stop()
        assert b.loop_on(7) is None and not pygame.mixer.Channel(7).get_busy()
    finally:
        b.stop()


def test_step_set_follows_floor(audio):
    sets = audio._step_sets
    assert set(sets) == set(sounds.STEP_LP_HZ) and all(len(v) == 4 for v in sets.values())
    assert audio.variants["step"] is sets[sounds.STEP_HUB_BIOME]
    _emit(audio, "floor_entered", biome="is")
    assert audio.variants["step"] is sets[2]
    _emit(audio, "floor_entered", biome=3)
    assert audio.variants["step"] is sets[3]
    _emit(audio, "run_ended", result="abandoned")
    assert audio.variants["step"] is sets[sounds.STEP_HUB_BIOME]   # baðstofan: 900 Hz


# ── Player og vopn senda atburðina ─────────────────
class _Bus:
    def __init__(self):
        self.events = []

    def emit(self, event, **data):
        self.events.append((event, data))

    def of(self, name):
        return [d for e, d in self.events if e == name]


def _player(bus):
    from solhvorf.entities.player import Player
    from solhvorf.world.floor import Floor
    floor = Floor(40, 40)
    for y in range(40):
        for x in range(40):
            floor.tiles[y][x] = T_FLOOR
    return Player(Vector2(320, 320), floor, bus=bus)


def test_player_events_heal_steps_and_flare_ready():
    from solhvorf.entities import player as player_mod
    bus = _Bus()
    p = _player(bus)
    p.hp = 3
    assert p.heal(2) == 2 and bus.of("healed") == [{"amount": 2}]
    assert p.heal(5) == 1 and bus.of("healed")[-1] == {"amount": 1}
    assert p.heal(3) == 0 and len(bus.of("healed")) == 2          # fullt: ekkert
    # 100 px ganga → 4 fótatök
    p.move_input = Vector2(1, 0)
    start = Vector2(p.pos)
    while (p.pos - start).length() < 100.0:
        p.update(FIXED_DT)
    assert (p.pos - start).length() == pytest.approx(100.0, abs=1.6)
    assert len(bus.of("player_step")) == 4 == int(100 // player_mod.STEP_PX)
    # Dash: ekkert fótatak meðan á því stendur; kyrr: ekkert heldur
    p.step_px = 0.0
    n = len(bus.of("player_step"))
    assert p.dash()
    while p.state == "dash":
        p.update(FIXED_DT)
        if p.state == "dash":
            assert len(bus.of("player_step")) == n
    p.move_input = Vector2(0, 0)
    for _ in range(60):
        p.update(FIXED_DT)
    assert len(bus.of("player_step")) == n
    # Blossi tilbúinn eftir 3000 ms bið → cooldown_ready einu sinni
    p.lantern.oil = 100.0
    assert p.flare()
    for _ in range(int(FLARE["cooldown_ms"] / 1000 * 60) + 2):
        p.update(FIXED_DT)
    assert bus.of("cooldown_ready") == [{"slot": "flare"}]
    for _ in range(60):
        p.update(FIXED_DT)
    assert len(bus.of("cooldown_ready")) == 1


def test_weapon_events_swing_shot_and_ready():
    from solhvorf.combat import weapons
    from solhvorf.config import WEAPONS
    bus = _Bus()
    p = _player(bus)

    class World:
        pass

    world = World()
    world.bus = bus
    world.collision = None
    world.floor = p.floor
    world.props = []
    world.rng = None
    shots = []
    world.spawn_projectile = lambda **kw: shots.append(kw)
    p.aim = p.pos + Vector2(50, 0)
    # Sax: combo 0, 1, 2 í weapon_swing
    sax = weapons.Sax(p, world)
    for _ in range(3):
        assert sax.primary(True, False, FIXED_DT)
        for _ in range(int(WEAPONS["sax"]["lmb"]["interval_ms"] / 1000 * 60) + 1):
            sax.update(FIXED_DT)
    swings = bus.of("weapon_swing")
    assert [(d["weapon"], d["combo"]) for d in swings] == [("sax", 0), ("sax", 1), ("sax", 2)]
    atgeir = weapons.Atgeir(p, world)
    assert atgeir.primary(True, False, FIXED_DT)
    assert bus.of("weapon_swing")[-1]["weapon"] == "atgeir"
    assert "combo" not in bus.of("weapon_swing")[-1]
    # Slöngva: weapon_shot við hvert skot; attack_used lmb óbreytt
    sling = weapons.Slongva(p, world)
    assert sling.primary(True, False, FIXED_DT)
    assert bus.of("weapon_shot") == [{"weapon": "slongva", "pos": p.pos}]
    assert bus.of("attack_used")[-1] == {"slot": "lmb", "cooldown_ms": sling.primary_cd_ms}
    # Sérárás: attack_used óbreytt; cooldown_ready aðeins eftir bið ≥ 1000 ms
    p.lantern.oil = 100.0
    assert sling.secondary(True, FIXED_DT)
    assert bus.of("attack_used")[-1] == {
        "slot": "rmb", "cooldown_ms": float(WEAPONS["slongva"]["rmb"]["cooldown_ms"])}
    for _ in range(int(WEAPONS["slongva"]["rmb"]["cooldown_ms"] / 1000 * 60) + 2):
        sling.update(FIXED_DT)
    assert bus.of("cooldown_ready") == [{"slot": "rmb", "weapon": "slongva"}]
    assert WEAPONS["atgeir"]["rmb"]["cooldown_ms"] < 1000
    assert atgeir.secondary(True, FIXED_DT)
    for _ in range(120):
        atgeir.update(FIXED_DT)
    assert len(bus.of("cooldown_ready")) == 1          # 900 ms bið: ekkert `ready`


# ── Alvöru hæð ─────────────────────────────────────
def _audio_run(weapon=None, biome=1):
    from solhvorf.states.run import RunState
    game = _m9_audio_game()
    _m9_unlock_all(game)
    meta = game.meta
    for sid in guide.seen_ids():
        if not meta.hint_seen(sid):
            meta.mark_hint_seen(sid)
    kw = {"seed": WORLD["fallback_seed"], "biome_index": biome}
    if weapon is not None:
        kw["weapon"] = weapon
    game.stack.switch(RunState(game), **kw)
    run = game.stack.top
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0
    game.step_frame(FIXED_DT, [])
    return game, run


def _free_dir_tile(run, min_free=8):
    """(hnit Sunnu, stefna) þar sem minnst min_free tiles eru laus fram undan og veggur
    á eftir, í byrjunarherberginu; Sunna sett þar."""
    floor = run.floor
    for (tx, ty) in sorted(floor.start_room.interior_tiles()):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            free = 0
            while not floor.is_wall(tx + dx * (free + 1), ty + dy * (free + 1)):
                free += 1
                if free > 40:
                    break
            if min_free <= free <= 12 and not floor.is_wall(tx, ty):
                return Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE), Vector2(dx, dy), free
    raise AssertionError("ekkert laust bil")


def test_real_floor_sounds():
    """Alvöru 1. hæð: Slöngva LMB → sling (attack_used lmb hljóðlaust); skot í vegg →
    clink; lýsi í 0 → lamp_out; heal(2) → heart; 100 px ganga → 4 × step og ekkert í
    Dash; inn í Boss-sal → gate_slam; stigi → descend einu sinni (ekkert á 1. hæð)."""
    game, run = _audio_run(weapon="slongva")
    try:
        audio = game.audio
        calls = _m9_record_play(game)
        bus = game.events
        pos, d, free = _free_dir_tile(run)
        _place(run, pos)
        run.player.aim = pos + d * (TILE * (free + 3))
        assert run.player.weapon.primary(True, False, FIXED_DT)
        bus.flush()
        assert calls == ["sling"]
        log = _record(game, "projectile_hit_wall")
        for _ in range(240):
            game.step_frame(FIXED_DT, [])
            if log:
                break
        assert len(log) == 1 and audio.counts.get("clink") == 1
        # Lýsið klárast
        calls.clear()
        run.player.lantern.spend(run.player.lantern.oil, "debug")
        game.step_frame(FIXED_DT, [])
        assert calls.count("lamp_out") == 1 and audio.counts["lamp_out"] == 1
        run.player.lantern.gain(LAMP["max_oil"], "debug")
        run._shadow_ms = None
        game.step_frame(FIXED_DT, [])
        # Hjarta
        calls.clear()
        run.player.hp = run.player.max_hp - 2
        assert run.player.heal(2) == 2
        bus.flush()
        assert calls == ["heart"]
        # Ganga og Dash (Player beint, eins og RunState kallar á það)
        p = run.player
        _place(run, pos)
        p.step_px = 0.0
        calls.clear()
        p.move_input = Vector2(d)
        start = Vector2(p.pos)
        while (p.pos - start).length() < 100.0:
            p.update(FIXED_DT)
        bus.flush()
        assert calls == ["step"] * 4
        _place(run, pos)
        p.step_px = 0.0
        calls.clear()
        assert p.dash()
        while p.state == "dash":
            p.update(FIXED_DT)
            bus.flush()
            if p.state == "dash":
                assert "step" not in calls
        p.move_input = Vector2(0, 0)
        # Inn í Boss-sal: hliðin lokast → gate_slam, ekkert door_lock
        door_before = audio.counts.get("door_lock", 0)
        run.ctx.seals = 4
        for g in run.boss_gates:
            g.open()
        run._gates_changed()
        floor = run.floor
        tiles = [t for t in floor.boss_room.interior_tiles() if not floor.is_wall(*t)]
        g0 = run.boss_gates[0].pos
        gate_tile = min(tiles, key=lambda t: (Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)
                                              - g0).length_squared())
        _place(run, Vector2((gate_tile[0] + 0.5) * TILE, (gate_tile[1] + 0.5) * TILE))
        for _ in range(3):
            game.step_frame(FIXED_DT, [])
        assert run.boss is not None and run.ctx.boss_fight
        assert audio.counts.get("gate_slam") == 1
        assert audio.counts.get("door_lock", 0) == door_before
        # Stigi: descend einu sinni á 2. hæð, ekkert á 1. hæð
        assert "descend" not in audio.counts
        run.next_floor()
        game.step_frame(FIXED_DT, [])
        game.events.flush()                     # floor_entered fer í lok skrefsins
        assert run.ctx.biome_index == 2
        assert audio.counts.get("descend") == 1
        for _ in range(30):
            game.step_frame(FIXED_DT, [])
        assert audio.counts.get("descend") == 1
    finally:
        game.audio.stop()


def test_skuggabaldur_hit_plays_immune():
    game, run = _audio_run()
    try:
        lantern = run.player.lantern
        lantern.spend(lantern.oil, "test")
        game.events.flush()
        run._shadow_ms = LAMP["shadow_delay_ms"] - 1.0
        for _ in range(2):
            game.step_frame(FIXED_DT, [])
        shadow = run.shadow
        assert shadow is not None
        calls = _m9_record_play(game)
        shadow.pos = run.player.pos + Vector2(18, 0)
        shadow.prev_pos = Vector2(shadow.pos)
        sp = _screen_of(run, shadow.pos)
        game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, sp)])
        game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONUP, 1, sp)])
        assert calls.count("immune") == 1
        assert "hit" not in calls and "hit_boss" not in calls
        assert "swing_atgeir" in calls
    finally:
        game.audio.stop()


# ── Samsetningarpróf (kóðabútar V22 í skrám annarra pakka) ──
def test_real_floor_seal_and_gate_open():
    """Bíður samsetningar (states/run_rooms.py: room_cleared fær seal= og gate=)."""
    game, run = _audio_run()
    try:
        combat = [r for r in run.floor.rooms if r.type == "combat"]
        assert len(combat) == EXPECTED["combat_rooms"]
        log = _record(game, "room_cleared")
        _clear_room(game, run, combat[0])
        game.step_frame(FIXED_DT, [])
        assert log[-1][1]["seal"] is True and log[-1][1]["gate"] is False
        assert game.audio.counts.get("sting_innsigli") == 1 and "gate_open" not in game.audio.counts
        assert "room_clear" not in game.audio.counts
        run.ctx.seals = 3
        _clear_room(game, run, combat[1])
        game.step_frame(FIXED_DT, [])
        assert log[-1][1]["seal"] is True and log[-1][1]["gate"] is True
        assert game.audio.counts.get("gate_open") == 1 and game.audio.counts["sting_innsigli"] == 1
    finally:
        game.audio.stop()


def test_spawn_plays_spawn_not_for_skuggabaldur():
    """Bíður samsetningar (states/run.py: spawn_enemy sendir enemy_spawned)."""
    game, run = _audio_run()
    try:
        log = _record(game, "enemy_spawned")
        run.spawn_enemy("draugur", run.player.pos + Vector2(40, 0))
        game.step_frame(FIXED_DT, [])
        assert [d["enemy_id"] for _n, d in log] == ["draugur"]
        assert game.audio.counts.get("spawn") == 1
        run.spawn_enemy("skuggabaldur", run.player.pos + Vector2(-60, 0))
        game.step_frame(FIXED_DT, [])
        assert len(log) == 1 and game.audio.counts.get("spawn") == 1
    finally:
        game.audio.stop()


def test_hit_on_boss_plays_hit_boss():
    """Bíður samsetningar (states/run_feel.py: _apply_feel sendir target= í resolve)."""
    game, run = _audio_run()
    try:
        boss = run.spawn_boss("natttroll", run.player.pos + Vector2(60, 0))
        game.step_frame(FIXED_DT, [])
        calls = _m9_record_play(game)
        bus = game.events
        bus.emit("damage_dealt", amount=12, crit=False, source=run.player,
                 pos=Vector2(boss.pos), target=boss, melee=True)
        bus.flush()
        assert calls == ["hit_boss"]
        d = run.spawn_enemy("draugur", run.player.pos + Vector2(-30, 0))
        bus.flush()
        calls.clear()
        bus.emit("damage_dealt", amount=12, crit=False, source=run.player,
                 pos=Vector2(d.pos), target=d, melee=True)
        bus.flush()
        assert calls == ["hit"]
    finally:
        game.audio.stop()


def test_failed_purchase_denies():
    """Bíður samsetningar (states/merchant.py: _select spilar ekki ui_select; mistekin
    kaup senda purchase_failed)."""
    from solhvorf.states.merchant import MerchantState
    game, run = _audio_run()
    try:
        run.ctx.silver = 0
        log = _record(game, "purchase_failed", "purchase")
        run._use_merchant()
        assert isinstance(game.stack.top, MerchantState)
        counts = game.audio.counts
        before = dict(counts)
        tap(game, "return")
        assert [n for n, _d in log] == ["purchase_failed"]
        assert counts.get("ui_deny", 0) - before.get("ui_deny", 0) == 1
        assert counts.get("ui_select", 0) == before.get("ui_select", 0)
        assert "buy" not in counts
    finally:
        game.audio.stop()


def test_amma_purchase_plays_exactly_one():
    """G2.9. Bíður samsetningar (states/hub.py: _panel_input spilar ekki UI_SELECT þegar
    virkjuð lína er kaup)."""
    from solhvorf.states.hub import HubState
    game = _m9_audio_game()
    try:
        _m9_unlock_all(game)
        game.meta.silver = 10000
        game.stack.switch(HubState(game))
        hub = game.stack.top
        _hub_open(game, hub, hub.amma)
        assert hub.panel == "amma"
        counts = game.audio.counts

        def delta(before, sid):
            return counts.get(sid, 0) - before.get(sid, 0)

        before = dict(counts)
        tap(game, "return")                              # kaup með nóg silfur
        assert delta(before, "buy") == 1 and delta(before, "ui_select") == 0
        assert delta(before, "ui_deny") == 0
        game.meta.silver = 0
        before = dict(counts)
        tap(game, "return")                              # án silfurs
        assert delta(before, "ui_deny") == 1 and delta(before, "ui_select") == 0
        assert delta(before, "buy") == 0
        tap(game, "escape")
        assert hub.panel is None or hub.panel != "amma"
        _hub_open(game, hub, hub.chest)
        assert hub.panel == "weapons"
        before = dict(counts)
        tap(game, "return")                              # Atgeir er til: val
        assert delta(before, "ui_select") == 1
        assert delta(before, "buy") == 0 and delta(before, "ui_deny") == 0
    finally:
        game.audio.stop()


def test_pause_in_and_out():
    """Bíður samsetningar (states/pause.py: pause_in í enter, pause_out í exit)."""
    from solhvorf.states.pause import PauseState
    game, run = _audio_run()
    try:
        counts = game.audio.counts
        tap(game, "escape")
        assert isinstance(game.stack.top, PauseState)
        assert counts.get("pause_in") == 1 and "pause_out" not in counts
        _steps(game, 3)
        tap(game, "escape")
        assert game.stack.top is run
        assert counts.get("pause_out") == 1 and "ui_back" not in counts
    finally:
        game.audio.stop()


def _pause_delta(counts, before):
    keys = set(counts) | set(before)
    return {k: counts.get(k, 0) - before.get(k, 0) for k in keys
            if counts.get(k, 0) != before.get(k, 0)}


def test_pause_resume_plays_only_pause_out():
    """Ákvörðun M (samsetning bylgju 4): „Halda áfram“ (Enter, eða smellur, líka þegar
    smellurinn færir fókusinn á hnappinn) spilar hvorki ui_select né ui_move, aðeins
    pause_out við exit; aðrir hnappar pásunnar spila áfram ui_select (Stillingar)."""
    from solhvorf.states.pause import PauseState
    from solhvorf.states.settings import SettingsState
    from solhvorf.ui import layout
    game, run = _audio_run()
    try:
        counts = game.audio.counts
        # Enter á „Halda áfram“ (fókus á honum í byrjun)
        tap(game, "escape")
        assert isinstance(game.stack.top, PauseState)
        _steps(game, 3)
        before = dict(counts)
        tap(game, "return")
        assert game.stack.top is run
        assert _pause_delta(counts, before) == {"pause_out": 1}
        # Smellur á „Halda áfram“ meðan fókusinn er á „Stillingar“
        tap(game, "escape")
        _steps(game, 3)
        tap(game, "s")
        pause = game.stack.top
        assert isinstance(pause, PauseState) and pause.buttons[1].focused
        pos = pygame.Rect(layout.PAUSE["btn_resume"]["rect"]).center
        before = dict(counts)
        game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, pos)])
        game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONUP, 1, pos)])
        assert game.stack.top is run
        ui = {"ui_move", "ui_select", "ui_back", "pause_in", "pause_out"}
        # (smellurinn nær líka til runsins sem tekur við: sveifla er ekki hljóð pásunnar)
        assert {k: v for k, v in _pause_delta(counts, before).items() if k in ui}             == {"pause_out": 1}
        # Aðrir hnappar: ui_select eins og áður
        tap(game, "escape")
        _steps(game, 3)
        tap(game, "s")
        before = dict(counts)
        tap(game, "return")
        assert isinstance(game.stack.top, SettingsState)
        assert _pause_delta(counts, before) == {"ui_select": 1}
    finally:
        game.audio.stop()
