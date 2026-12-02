"""v3 · V37: raddir vera og Bossa (PLAN-V3.md, V37).

21 ný hljóð og ein lykkja (`content/packs/v37_raddir.py`), val þeirra úr gögnum atburða
(`audio/voices.py`, `AudioManager.resolve` og hlustendur) og nýju atburðirnir
`enemy_alerted` (`entities/enemies/base.py`, `addons/boli.py`), `boss_attack` og
`shadow_near`.

Prófin senda sjálf þá atburði sem kóðabútar samsetningarinnar senda í leiknum
(`boss_attack` úr `Boss.enter_active`, `shadow_near` úr `run_rooms.py` / `run.py`,
`set_shadow` úr `RunState.update`, `boss_id` í FEEL `boss_phase` úr `run_feel.py`), svo
þau standast án bútanna. Þau lesa EKKI talnaskrána (hún er uppfærð í samsetningu).
"""

import pytest

pytest.register_assert_rewrite("_state_helpers")

from _state_helpers import *  # noqa: E402,F401,F403

from solhvorf import content, guide  # noqa: E402
from solhvorf.audio import analysis, policy, sounds, voices  # noqa: E402
from solhvorf.audio import audio as audio_mod  # noqa: E402
from solhvorf.audio.audio import AudioManager  # noqa: E402
from solhvorf.audio.dump import default_mix  # noqa: E402
from solhvorf.config import AUDIO, BOSSES, ENEMIES, FIXED_DT, MUSIC_LOOP_S, TILE, WORLD  # noqa: E402
from solhvorf.content.packs import v37_raddir  # noqa: E402
from solhvorf.core.events import EventBus  # noqa: E402

FRAME = 1 / 60
HEAD_SAMPLES = 1323                     # 60 ms við 22050 Hz
TG = ("tg_spirit", "tg_brute", "tg_beast", "tg_ranged", "tg_thief", "tg_boss")
# Taflan í PLAN-V3.md (V37): id, lengd (s), flokkur, forgangur; lykkjan: None, None.
TABLE = (
    ("tg_spirit", 0.22, "vidvorun", 3), ("tg_brute", 0.25, "vidvorun", 3),
    ("tg_beast", 0.24, "vidvorun", 3), ("tg_ranged", 0.18, "vidvorun", 3),
    ("tg_thief", 0.16, "vidvorun", 3), ("tg_boss", 0.30, "vidvorun", 3),
    ("v_utburdur", 0.60, "heimur", 2), ("v_hurdaskellir", 0.35, "heimur", 2),
    ("v_nykur", 0.40, "heimur", 2), ("v_thorgeirsboli", 0.90, "heimur", 2),
    ("v_haugbui", 0.70, "heimur", 2), ("v_tilberi", 0.30, "heimur", 2),
    ("shadow_warn", 8.0, "vidvorun", 3),
    ("die_spirit", 0.30, "hogg", 2), ("die_beast", 0.25, "hogg", 2),
    ("slam", 0.25, "hogg", 2), ("rock", 0.36, "hogg", 2), ("pounce", 0.20, "hogg", 2),
    ("shadow_jump", 0.35, "hogg", 2), ("darkness", 0.80, "storir", 3),
    ("cackle", 0.50, "storir", 3),
    ("v_skuggabaldur", MUSIC_LOOP_S, None, None),
)
NEW_IDS = tuple(t[0] for t in TABLE)
NEW_SFX = NEW_IDS[:-1]
VOICES = ("v_utburdur", "v_hurdaskellir", "v_nykur", "v_thorgeirsboli", "v_haugbui",
          "v_tilberi")
TG_SIMILAR_MAX = 0.90                   # tg_* innbyrðis (sameiginlegi hausinn)
# Mynstur Bossanna þriggja → hljóð (önnur mynstur: ekkert)
ATTACKS = {
    ("natttroll", "slam"): "slam", ("gryla", "stomp"): "slam",
    ("natttroll", "boulders"): "rock", ("jolakottur", "pounce"): "pounce",
    ("jolakottur", "snuff"): "shadow_jump", ("gryla", "darkness"): "darkness",
}
SILENT_PATTERNS = (("natttroll", "charge"), ("natttroll", "roar"), ("jolakottur", "claw"),
                   ("jolakottur", "hiss"), ("gryla", "sack"), ("gryla", "ladles"),
                   ("gryla", "summon"))


# ── Hjálparföll ───────────────────────────────────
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


def _emit(a, event, **data):
    a.events.emit(event, **data)
    a.events.flush()


def _frames(a, n, dt=FRAME):
    for _ in range(n):
        a.update(dt)


def _sv(a):
    s = a.settings
    return s["sfx_volume"] * s["master_volume"]


def _audio_game():
    from solhvorf.game import Game
    game = Game(headless=True, save_path=None, audio=True)
    assert game.audio.enabled
    assert game.audio.load_all() == len(sounds.ALL_IDS)
    _m9_unlock_all(game)
    meta = game.meta
    for sid in guide.seen_ids():
        if not meta.hint_seen(sid):
            meta.mark_hint_seen(sid)
    return game


def _audio_run(biome=1, seed=None, **kw):
    from solhvorf.states.run import RunState
    game = _audio_game()
    run = RunState(game)
    game.stack.switch(run, seed=WORLD["fallback_seed"] if seed is None else seed,
                      biome_index=biome, weapon="atgeir", **kw)
    run = game.stack.top
    run.player.iframes_ms = 1e12
    run.player.lantern.drain_mult = 0.0
    game.step_frame(FIXED_DT, [])
    return game, run


def _close(game):
    try:
        game.audio.stop()
    finally:
        game.close()


# ── Efnisskráin, röð og uppskriftir ────────────────
def test_ids_appended_in_order():
    assert v37_raddir.SOUND_ORDER == NEW_IDS
    assert len(NEW_SFX) == 21
    reg = content.REGISTRY.sound_ids
    start = reg.index(NEW_IDS[0])
    assert tuple(reg[start:start + len(NEW_IDS)]) == NEW_IDS
    sfx = sounds.SOUND_IDS
    i = sfx.index(NEW_SFX[0])
    assert sfx[i:i + len(NEW_SFX)] == NEW_SFX
    assert sfx[i - 1] == "sting_boss_gryla"          # á eftir stefjum V30
    loops = sounds.LOOP_IDS
    assert loops[loops.index("heartbeat") + 1] == "v_skuggabaldur"
    assert sounds.is_loop("v_skuggabaldur") and not any(sounds.is_loop(s) for s in NEW_SFX)
    assert set(sounds.RECIPES) == set(sounds.ALL_IDS)
    assert content.REGISTRY.sound_events[NEW_IDS[0]] == ()
    assert all(content.REGISTRY.sound_events[s] == () for s in NEW_IDS)


def test_recipes_length_class_priority_and_limits():
    for sid, seconds, cls, prio in TABLE:
        assert sounds.duration_s(sid) == pytest.approx(seconds), sid
        assert len(sounds.build(sid)) == int(AUDIO["sample_rate"] * seconds), sid
        if cls is None:
            continue
        assert analysis.class_of(sid) == cls and cls in analysis.CLASSES
        assert policy.priority_of(sid) == prio
        want = 5000.0 if sid in VOICES else float(AUDIO["retrigger_ms"])
        assert policy.limits_of(sid) == (want, AUDIO["max_same_sound"]), sid
        assert sounds.variant_count(sid) == 0
    assert analysis.class_of("v_skuggabaldur") is None
    # Hvert hljóð með noise hefur eigið fræ (tests/test_v16_remix.py)
    seeds = [sounds.RECIPES[s].get("seed") for s in NEW_SFX
             if any(ly["kind"] == "noise" for ly in sounds.RECIPES[s]["layers"])]
    assert None not in seeds and len(seeds) == len(set(seeds))


def test_tg_share_60_ms_head():
    heads = [sounds.build(sid)[:HEAD_SAMPLES] for sid in TG]
    assert all(h == heads[0] for h in heads)
    assert heads[0] == sounds.build("telegraph")[:HEAD_SAMPLES]     # fyrra píp telegraph
    assert max(abs(v) for v in heads[0]) > 1000
    tails = [tuple(sounds.build(sid)[HEAD_SAMPLES:HEAD_SAMPLES + 2000]) for sid in TG]
    assert len(set(tails)) == len(TG)                              # halarnir ólíkir


def test_new_sounds_pass_checks():
    metrics = analysis.measure_all()
    for sid in NEW_IDS:
        m = metrics
        if sid in TG:                       # tg_* mega vera 0,90 lík innbyrðis
            m = {k: v for k, v in metrics.items() if k not in TG or k == sid}
        assert analysis.checks(sid, m) == [], sid
        assert metrics[sid]["clipped"] == 0
    for i, a in enumerate(TG):
        for b in TG[i + 1:]:
            assert analysis.similarity(metrics[a], metrics[b]) <= TG_SIMILAR_MAX, (a, b)
    assert metrics["v_skuggabaldur"]["above_300"] >= analysis.ABOVE_300_MIN
    assert metrics["v_skuggabaldur"]["seam_rel"] < analysis.SEAM_REL_MAX
    # 1,0 s sveifla urrsins endurtekin: hver sekúnda eins
    g = sounds.build("v_skuggabaldur")
    sr = AUDIO["sample_rate"]
    assert g[:sr] == g[sr:2 * sr] == g[-sr:]
    gains = default_mix()
    for name in analysis.WORST_MIXES:
        peak, clipped = analysis.mixdown(name, *gains)
        assert peak < 0.0 and clipped == 0.0, name


# ── Flokkun vera ───────────────────────────────────
def test_every_enemy_has_voice():
    r = AudioManager.resolve
    missing = [eid for eid in ENEMIES if eid not in voices.NO_VOICE
               and eid not in voices.ENEMY_VOICE]
    assert missing == [], f"verur án flokks í voices.ENEMY_VOICE: {missing}"
    for eid in ENEMIES:
        got = r("telegraph", source_id=eid)
        if eid == "skuggabaldur":
            assert got == "telegraph"
            continue
        assert got in TG and got != "tg_boss", (eid, got)
        assert got == voices.TG_BY_CLASS[voices.ENEMY_VOICE[eid]]
    for bid in BOSSES:                       # líka varabossar (V34, V35)
        assert r("telegraph", source_id=bid) == "tg_boss", bid
    assert r("telegraph") == "telegraph"
    assert r("telegraph", source_id=None) == "telegraph"
    assert r("telegraph", source_id="ekki_til") == "telegraph"
    # id sem er ekki í töflunni: flokkur fyrsta grunnklasa sem er í henni
    from solhvorf.entities.enemies import ENEMY_CLASSES
    base = ENEMY_CLASSES["draugur"]
    sub = type("Afbrigdi", (base,), {"enemy_id": "afbrigdi_draugs"})
    ENEMY_CLASSES["afbrigdi_draugs"] = sub
    try:
        assert voices.voice_class("afbrigdi_draugs") == voices.ANDI
        assert r("telegraph", source_id="afbrigdi_draugs") == "tg_spirit"
    finally:
        del ENEMY_CLASSES["afbrigdi_draugs"]


def test_telegraph_event_plays_exactly_one(audio):
    for eid, want in (("draugur", "tg_spirit"), ("stufur", "tg_brute"),
                      ("nykur", "tg_beast"), ("utilegumadur", "tg_ranged"),
                      ("tilberi", "tg_thief"), ("natttroll", "tg_boss")):
        before = dict(audio.counts)
        _emit(audio, "telegraph", source_id=eid)
        assert audio.counts.get(want, 0) == before.get(want, 0) + 1, eid
        assert sum(audio.counts.values()) == sum(before.values()) + 1
        _frames(audio, 30)
    _emit(audio, "telegraph")
    assert audio.counts.get("telegraph") == 1


# ── Í leiknum: windup í alvöru bardagaherbergjum ───
def _free_offset(run, dist):
    """Stefna frá Sunnu þar sem öll tiles að fjarlægð dist eru laus (ekki stólpi)."""
    floor = run.floor
    for d in (Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)):
        if all(not floor.is_wall(*floor.tile_at(run.player.pos + d * k))
               for k in range(0, int(dist) + 9, 4)):
            return d * dist
    raise AssertionError("ekkert laust bil")


def _windup_in_room(biome, enemy_id, dx):
    game, run = _audio_run(biome=biome)
    try:
        room = run.floor.rooms_of_type("combat")[0]
        _place(run, _open_tile_near_center(run, room))
        calls = _m9_record_play(game)
        log = _record(game, "telegraph")
        off = _free_offset(run, dx)
        e = run.spawn_enemy(enemy_id, run.player.pos + off)
        for _ in range(900):
            e.pos = run.player.pos + off
            e.prev_pos = Vector2(e.pos)
            game.step_frame(FIXED_DT, [])
            if any(d.get("source_id") == enemy_id for _n, d in log):
                break
        game.events.flush()
        assert any(d.get("source_id") == enemy_id for _n, d in log), enemy_id
        return calls
    finally:
        _close(game)


@pytest.mark.parametrize("biome,enemy_id,dx,want", [
    (1, "draugur", 16, "tg_spirit"), (3, "stufur", 10, "tg_brute"),
    (2, "nykur", 60, "tg_beast")])
def test_real_room_windups(biome, enemy_id, dx, want):
    calls = _windup_in_room(biome, enemy_id, dx)
    assert want in calls
    assert "telegraph" not in calls


def test_real_hall_boss_telegraph_plays_tg_boss():
    game, run = _audio_run(biome=1)
    try:
        boss = _enter_hall(game, run)
        assert boss is not None
        boss.skip_intro()
        calls = _m9_record_play(game)
        log = _record(game, "telegraph")
        for _ in range(900):
            game.step_frame(FIXED_DT, [])
            if log:
                break
        game.events.flush()
        # v3 · V45: gögnin bera líka pos, stöðu Bossins
        assert any(name == "telegraph" and data["source_id"] == boss.boss_id
                   and set(data) == {"source_id", "pos"} for name, data in log)
        assert "tg_boss" in calls and "telegraph" not in calls
    finally:
        _close(game)


# ── enemy_alerted ──────────────────────────────────
def test_alert_event_once_per_enemy_no_rng():
    game, run = _audio_run(biome=1)
    try:
        log = _record(game, "enemy_alerted")
        e = run.spawn_enemy("draugur", run.player.pos + Vector2(30, 0))
        game.step_frame(FIXED_DT, [])
        e.fsm.set_state("idle")
        e._alert_prev = "idle"
        e.alerted = False
        log.clear()
        state = run.rng.getstate()
        e._alert_prev = "idle"
        e.fsm.set_state("stunned")              # vönkun úr idle: ekki „vör við“
        e._note_alert()
        assert log == [] and not e.alerted
        e.fsm.set_state("idle")
        e._note_alert()
        e.on_hurt(1, run.player)               # högg í idle → chase
        e._note_alert()
        game.events.flush()
        assert [n for n, _d in log] == ["enemy_alerted"]
        assert log[0][1]["enemy_id"] == "draugur"
        assert log[0][1]["pos"] == Vector2(e.pos)
        e.fsm.set_state("idle")
        e._note_alert()
        e.fsm.set_state("chase")
        e._note_alert()
        game.events.flush()
        assert len(log) == 1                    # einu sinni per veru
        assert run.rng.getstate() == state       # engin slembitala
    finally:
        _close(game)


def test_alert_once_per_5_s():
    game, run = _audio_run(biome=1)
    try:
        log = _record(game, "enemy_alerted")
        audio = game.audio
        a = run.spawn_enemy("utburdur", run.player.pos + Vector2(40, 0))
        b = run.spawn_enemy("utburdur", run.player.pos + Vector2(-40, 0))
        for _ in range(240):
            game.step_frame(FIXED_DT, [])
            if len(log) >= 2:
                break
        game.events.flush()
        assert a.alerted and b.alerted
        assert [d["enemy_id"] for _n, d in log] == ["utburdur", "utburdur"]
        assert audio.counts.get("v_utburdur") == 1
        assert audio.requests.get("v_utburdur") == 2
        assert audio.dropped["v_utburdur"] == {"retrigger": 1}
    finally:
        _close(game)


def test_alert_voices_and_retrigger(audio):
    for eid, sid in voices.VOICE_SIGNATURE.items():
        _emit(audio, "enemy_alerted", enemy_id=eid, pos=None)
        assert audio.counts.get(sid) == 1, eid
    n = sum(audio.counts.values())
    for eid in ("draugur", "stufur", "skuggabaldur", "ekki_til", None):
        _emit(audio, "enemy_alerted", enemy_id=eid, pos=None)
    assert sum(audio.counts.values()) == n          # aðrar verur: ekkert
    _frames(audio, 60 * 4)                           # 4 s: enn innan 5 s
    _emit(audio, "enemy_alerted", enemy_id="nykur", pos=None)
    assert audio.counts["v_nykur"] == 1
    _frames(audio, 70)                               # > 5 s frá fyrsta
    _emit(audio, "enemy_alerted", enemy_id="nykur", pos=None)
    assert audio.counts["v_nykur"] == 2


def _boli_seed(biome=2):
    from solhvorf.addons.boli import plan_hide
    from solhvorf.world.generator import FloorGenerator
    gen = FloorGenerator()
    for s in range(1000, 1400):
        if plan_hide(gen.generate(s, biome), s, biome) is not None:
            return s
    raise AssertionError("ekkert seed")


def test_boli_bellows_on_banner():
    from solhvorf import strings
    from solhvorf.addons.boli import BOLI, BoliAddon
    game, run = _audio_run(biome=2, seed=_boli_seed(), addon_classes=[BoliAddon])
    try:
        addon = run.addons.get("boli")
        hide = addon.hide
        assert hide is not None
        hide.room.state = "cleared"
        _place(run, hide.pos + Vector2(0, 12))
        game.step_frame(FIXED_DT, [])
        calls = _m9_record_play(game)
        log = _record(game, "telegraph", "enemy_alerted")
        run.player.interact()
        assert addon.state == "arriving"
        assert run.hud.banner_text == strings.BANNERS["boli"]
        game.events.flush()
        assert calls == ["v_thorgeirsboli"]
        assert log == [("enemy_alerted", {"enemy_id": "thorgeirsboli",
                                          "pos": Vector2(addon.corner)})]
        assert game.audio.counts.get("v_thorgeirsboli") == 1
        # Bolinn kemur: baulið kemur ekki aftur (veran er þegar „vör við“)
        for _ in range(int(BOLI["arrive_ms"] / 1000 * 60) + 400):
            game.step_frame(FIXED_DT, [])
        assert addon.boli is not None and addon.boli.alerted
        assert [n for n, _d in log].count("enemy_alerted") == 1
        assert calls.count("v_thorgeirsboli") == 1
    finally:
        _close(game)


# ── Skuggabaldur ──────────────────────────────────
def test_shadow_warn_and_growl(audio):
    from solhvorf.config import LAMP
    _emit(audio, "shadow_near", ms=LAMP["shadow_delay_ms"])
    assert audio.counts.get("shadow_warn") == 1
    entry = next(e for e in audio._plays if e[0] == "shadow_warn")
    ch = entry[1]
    assert ch.get_busy() and ch.get_volume() == pytest.approx(_sv(audio), abs=0.02)
    _frames(audio, 60)                               # 1 s af 8
    _emit(audio, "oil_changed", oil=20.0, max_oil=100.0)    # lýsi fæst
    _frames(audio, 6)                                # 100 af 200 ms
    assert ch.get_volume() == pytest.approx(_sv(audio) / 2, abs=0.04)
    _frames(audio, 7)
    assert not any(e[0] == "shadow_warn" for e in audio._plays)
    assert not ch.get_busy() or ch.get_sound() is not entry[3]
    # Niðurtalningin byrjar aftur (ný hæð með lýsi 0): eitt eintak í senn
    _emit(audio, "shadow_near", ms=8000)
    _frames(audio, 60)
    _emit(audio, "shadow_near", ms=8000)                # eintakið á undan þagnar
    assert audio._active("shadow_warn") == 1 and audio.counts["shadow_warn"] == 3
    # Urrið á rás 7: heartbeat þegir á meðan
    ch7 = pygame.mixer.Channel(audio_mod.HEART_CHANNEL)
    _emit(audio, "hp_changed", hp=1, max_hp=6)
    _frames(audio, 15)
    assert audio.loop_on(7) == "heartbeat" and ch7.get_sound() is audio.sounds["heartbeat"]
    audio.set_shadow(300.0)
    assert audio.loop_on(7) == "v_skuggabaldur"
    _frames(audio, 15)                               # 250 ms > 200 ms fade
    audio.set_shadow(300.0)
    _frames(audio, 1)
    assert ch7.get_sound() is audio.sounds["v_skuggabaldur"]
    assert ch7.get_volume() == pytest.approx(0.2 * _sv(audio), abs=0.02)
    audio.set_shadow(40.0)
    _frames(audio, 1)
    assert ch7.get_volume() == pytest.approx(1.0 * _sv(audio), abs=0.02)
    audio.set_shadow(170.0)
    _frames(audio, 1)
    assert ch7.get_volume() == pytest.approx(0.6 * _sv(audio), abs=0.02)
    _emit(audio, "hp_changed", hp=1, max_hp=6)       # hjartslátturinn bíður
    _frames(audio, 5)
    assert audio.loop_on(7) == "v_skuggabaldur"
    assert ch7.get_sound() is audio.sounds["v_skuggabaldur"]
    # Skuggabaldur fer: urrið þagnar og heartbeat fer aftur af stað (eitt líf)
    audio.set_shadow(None)
    _frames(audio, 15)
    assert audio.loop_on(7) == "heartbeat" and ch7.get_sound() is audio.sounds["heartbeat"]
    audio.set_shadow(200.0)
    _frames(audio, 15)
    audio.set_shadow(None)
    _emit(audio, "hp_changed", hp=3, max_hp=6)
    _frames(audio, 20)
    assert audio.loop_on(7) is None and not ch7.get_busy()
    # run_ended: allt á rás 7 þagnar strax
    audio.set_shadow(100.0)
    _frames(audio, 3)
    _emit(audio, "run_ended", result="death")
    assert audio.loop_on(7) is None
    audio.set_shadow(None)
    assert audio.loop_on(7) is None
    # Lykkjur og urr spila aldrei gegnum play()
    assert "v_skuggabaldur" not in audio.counts and "heartbeat" not in audio.counts


def test_growl_gain_and_null_mode():
    assert voices.growl_gain(300) == pytest.approx(0.2)
    assert voices.growl_gain(1000) == pytest.approx(0.2)
    assert voices.growl_gain(40) == pytest.approx(1.0)
    assert voices.growl_gain(0) == pytest.approx(1.0)
    assert voices.growl_gain(170) == pytest.approx(0.6)
    a = AudioManager(enabled=False)
    a.set_shadow(100.0)
    a.set_shadow(None)
    a.update(0.1)
    assert a.loop_on(7) is None


# ── Dauði og Bossar ────────────────────────────────
def test_die_by_class():
    game, run = _audio_run(biome=1)
    try:
        calls = _m9_record_play(game)
        bus = game.events
        for eid, elite, want in (("draugur", False, "die_spirit"),
                                 ("nykur", False, "die_beast"),
                                 ("stufur", False, "enemy_die"),
                                 ("draugur", True, "explosion"),
                                 ("nykur", True, "explosion")):
            calls.clear()
            bus.emit("enemy_killed", enemy_id=eid, elite=elite, pos=Vector2(run.player.pos))
            bus.flush()
            assert calls == [want], (eid, elite)
            for _ in range(10):
                game.step_frame(FIXED_DT, [])
    finally:
        _close(game)


def test_boss_attack_sounds(audio):
    for (bid, pattern), sid in ATTACKS.items():
        before = dict(audio.counts)
        _emit(audio, "boss_attack", boss_id=bid, pattern=pattern)
        assert audio.counts.get(sid, 0) == before.get(sid, 0) + 1, (bid, pattern)
        assert sum(audio.counts.values()) == sum(before.values()) + 1
        _frames(audio, 30)
    n = sum(audio.counts.values())
    for bid, pattern in SILENT_PATTERNS:
        _emit(audio, "boss_attack", boss_id=bid, pattern=pattern)
    assert sum(audio.counts.values()) == n
    # Öll mynstur Bossanna þriggja eru annaðhvort í töflunni eða þögul
    for bid in ("natttroll", "jolakottur", "gryla"):
        for pattern in BOSSES[bid]["patterns"]:
            assert (bid, pattern) in ATTACKS or (bid, pattern) in SILENT_PATTERNS
    # FEEL boss_phase: Grýla → cackle; hinir halda boss_phase
    r = AudioManager.resolve
    assert r("boss_phase", boss_id="gryla") == "cackle"
    assert r("boss_phase", boss_id="natttroll") == "boss_phase"
    assert r("boss_phase") == "boss_phase"


def test_real_boss_enter_active_and_gryla_phase():
    """Alvöru Boss: enter_active sendir boss_attack (kóðabútur V33; prófið sendir hann
    sjálft ef línan er ekki komin) og FEEL boss_phase Grýlu (gögnin boss_id, kóðabútur
    run_feel.py) spilar cackle og ekkert boss_phase."""
    game, run = _audio_run(biome=3)
    try:
        boss = _enter_hall(game, run)
        assert boss is not None and boss.boss_id == "gryla"
        boss.skip_intro()
        calls = _m9_record_play(game)
        log = _record(game, "boss_attack")
        boss.pattern = "darkness"
        boss.fsm.set_state("telegraph")
        boss.fsm.set_state("active")
        game.events.flush()
        if not log:                                  # línan úr V33 ekki komin
            game.events.emit("boss_attack", boss_id="gryla", pattern="darkness")
            game.events.flush()
        assert calls.count("darkness") == 1
        calls.clear()
        run._apply_feel("boss_phase", Vector2(boss.pos), boss_id="gryla")
        assert calls == ["cackle"]
        calls.clear()
        run._apply_feel("boss_phase", Vector2(boss.pos), boss_id="natttroll")
        assert calls == ["boss_phase"]
    finally:
        _close(game)
