"""v3 · V06 (PLAN-V3.md kafli 6.1): invariants, mörg seeds og nýju smoke-rofarnir.

Hvert brot er sett upp viljandi í alvöru runi (headless Game, vistun í minni, hjálparföll
senanna) og prófið krefst þess að rétta reglan grípi það. Hrein smoke-keyrsla hefur engin
brot, invariants breyta ekki atburðarásinni, og --smoke-seed / --smoke-nodraw /
--smoke-siege / --invariants komast frá main.py í Game.run.
"""

import hashlib

import pygame
import pytest
from pygame.math import Vector2

from solhvorf.config import FIXED_DT, TILE, WORLD
from solhvorf.entities.props import Chest
from solhvorf.qa import invariants as qa
from solhvorf.qa.invariants import Invariants, Violation
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import (_corridor_tile, add_enemy, begin_fight, boss_hall,
                                  force_pattern, new_run, open_tile_center, place, protect,
                                  step)
from solhvorf.states.base import GameState

STEP_MS = FIXED_DT * 1000.0


# ── Hjálparföll ───────────────────────────────────
def _ids(inv, found=()):
    return {v.id for v in list(found) + list(inv.raised) + list(inv.collected)}


def _logic(game, inv=None, n=1, keep=None):
    """n rökfræðiskref (advance_logic) og invariants eftir hvert; `keep()` fyrir hvert."""
    found = []
    for _ in range(n):
        if keep is not None:
            keep()
        game.advance_logic([])
        if inv is not None:
            found.extend(inv.after_step())
    return found


def _quiet_run(game, biome=1, seed=1):
    """Run án viðbóta (engin fylgja, atburðir eða verur viðbóta sem breyta bardaganum)."""
    from solhvorf import addons
    prev = addons.selected()
    addons.select([])
    try:
        return new_run(game, biome=biome, seed=seed)
    finally:
        addons.select(prev)


def _fight(biome=1, seed=1, k=0, quiet=False):
    game = _new_game()
    run = _quiet_run(game, biome, seed) if quiet else new_run(game, biome=biome, seed=seed)
    room = [r for r in run.floor.rooms if r.type == "combat"][k]
    director = begin_fight(game, run, room)
    assert director.active
    return game, run, room, director


def _tile_center(t):
    return Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)


def _wall_center(run, room):
    """Miðja vegg-tile í vegghring herbergisins (ekki dyr)."""
    floor = run.floor
    for tx in range(room.x, room.x + room.w):
        t = (tx, room.y - 1)
        if floor.is_wall(*t) and not floor.is_floor_tile(*t):
            return _tile_center(t)
    raise AssertionError("enginn veggur")


def _trace(steps, keep=False, **kw):
    """sha1 atburðarásar `steps` smoke-skrefa (eins og tools/v3/trace_hash.py). Game er
    aðeins skilað með keep=True: annars lifði RunState hans áfram og I20 (mest 1
    RunState á lífi) teldi það í næstu keyrslu."""
    from solhvorf.game import Game
    game = Game(headless=True)
    h = hashlib.sha1()
    emit = game.events.emit
    seeds = []

    def rec(event, **data):
        parts = [event]
        for k in sorted(data):
            v = data[k]
            if isinstance(v, (int, str, bool)) or v is None:
                parts.append("%s=%s" % (k, v))
            elif isinstance(v, float):
                parts.append("%s=%.4f" % (k, v))
            elif hasattr(v, "x") and hasattr(v, "y"):
                parts.append("%s=%.3f,%.3f" % (k, v.x, v.y))
        h.update("|".join(parts).encode())
        if event == "run_started":
            seeds.append(data.get("seed"))
        return emit(event, **data)

    game.events.emit = rec
    assert game.run(smoke_steps=steps, **kw) == 0
    return h.hexdigest(), seeds, (game if keep else None)


class _Overlay(GameState):
    is_overlay = True


# ── threat_shapes() ───────────────────────────────
def _segment(shapes):
    return [a for a in shapes if a.shape == "segment" and a.damage == 0]


def test_threat_shapes_cover_charges():
    # Nátttröllið: Áhlaup í telegraph í alvöru sal.
    game = _new_game()
    try:
        run, troll = boss_hall(game, biome=1)
        assert troll.threat_shapes() == []
        force_pattern(troll, "charge")
        protect(run)
        step(game)
        assert troll.fsm.state == "telegraph" and troll.pattern == "charge"
        shapes = troll.threat_shapes()
        assert _segment(shapes) and all(a not in run.collision.attacks for a in shapes)
    finally:
        game.close()
    # Jólakötturinn: Stökkið miðar (telegraph) og áhlaupið sjálft.
    game = _new_game()
    try:
        run, cat = boss_hall(game, biome=2)
        force_pattern(cat, "pounce")
        protect(run)
        step(game)
        assert cat.pounce_aiming()
        shapes = _segment(cat.threat_shapes())
        p0, p1 = cat.pounce_line()
        assert shapes and shapes[0].p0 == p0 and shapes[0].p1 == p1
        assert shapes[0].width == 2 * cat.radius
        for _ in range(int(cat.tele_ms / STEP_MS) + 2):
            protect(run)
            step(game)
            if cat.fsm.state == "active":
                break
        assert cat.fsm.state == "active" and cat.pounce_sub == "jump"
        assert _segment(cat.threat_shapes())
    finally:
        game.close()
    # Nykur og Þorgeirsboli í alvöru bardagaherbergi 2. hæðar; Draugur í bið.
    game, run, room, director = _fight(biome=2)
    try:
        p = run.player
        nykur = add_enemy(run, "nykur", p.pos + Vector2(60, 0), room=room, director=director)
        assert nykur.threat_shapes() == []
        nykur.fsm.set_state("windup")
        assert _segment(nykur.threat_shapes())
        boli = add_enemy(run, "thorgeirsboli", p.pos + Vector2(-60, 0), room=room)
        boli.bind_room(room)
        boli.fsm.set_state("windup")
        assert _segment(boli.threat_shapes())
        draugur = add_enemy(run, "draugur", p.pos + Vector2(0, 40), room=room)
        assert draugur.fsm.state == "idle" and draugur.threat_shapes() == []
        nykur.die()
        assert nykur.threat_shapes() == []          # dauð vera teiknar enga viðvörun
    finally:
        game.close()


# ── Hver regla grípur sitt brot ───────────────────
def _setup_run(biome=1, seed=1):
    game = _new_game()
    run = new_run(game, biome=biome, seed=seed)
    protect(run)
    return game, run


def _case_I01():
    game, run = _setup_run()
    inv = Invariants(game)
    run.player.lantern.oil = run.player.lantern.max_oil + 1
    return game, inv, inv.after_step()


def _case_I02():
    game, run = _setup_run()
    inv = Invariants(game)
    run.player.hp = run.player.max_hp + 1
    return game, inv, inv.after_step()


def _case_I03():
    game, run = _setup_run()
    inv = Invariants(game)
    place(run.player, _wall_center(run, run.floor.start_room))
    return game, inv, inv.after_step()


def _case_I04():
    game, run = _setup_run()
    inv = Invariants(game)
    room = run.floor.start_room
    e = add_enemy(run, "draugur", room.center_px(), room=room)
    place(e, _wall_center(run, room))
    return game, inv, inv.after_step()


def _case_I05():
    game = _new_game()
    run, troll = boss_hall(game, biome=1)
    inv = Invariants(game)
    x, y, w, h = run.hall_rect_px()
    place(troll, (x - 40, y + h / 2))
    return game, inv, inv.after_step()


def _case_I06():
    game, run, room, director = _fight()
    corridor, _door = _corridor_tile(run, room)
    cpos = _tile_center(corridor)
    e = add_enemy(run, "draugur", cpos, director=director)
    run.confinement.update = lambda dt: None    # netið (V01) flytur hana annars til baka
    inv = Invariants(game, only=("I06",))
    found = []
    for i in range(qa.I06_MAX_STEPS + 1):
        place(e, cpos)
        protect(run)
        game.advance_logic([])
        place(e, cpos)
        found.extend(inv.after_step())
        if i < qa.I06_MAX_STEPS - 1:
            assert not found, f"brot eftir {i + 1} skref"
    return game, inv, found


def _case_I07():
    game, run, room, director = _fight(quiet=True)
    p = run.player
    e = add_enemy(run, "draugur", p.pos + Vector2(70, 0), room=room, director=director)
    e.update = lambda dt: None                  # gerir ekkert: engin framvinda
    inv = Invariants(game, only=("I07",))
    found = _logic(game, inv, int(qa.I07_IDLE_S * 1000 / STEP_MS) + 5,
                   keep=lambda: protect(run))
    return game, inv, found


def _case_I08():
    game, run = _setup_run()
    inv = Invariants(game)
    game.events.emit("player_hit", amount=1, source_id="draugur")
    game.events.flush()
    return game, inv, inv.after_step()


def _case_I09():
    game, run = _setup_run()
    inv = Invariants(game)
    game.events.emit("player_hit", amount=3, source_id="draugur")
    game.events.flush()
    return game, inv, inv.after_step()


def _case_I10():
    game, run, room, director = _fight(biome=1)
    assert "skotta" not in director.pool
    add_enemy(run, "skotta", run.player.pos + Vector2(50, 0), room=room, director=director)
    inv = Invariants(game)
    return game, inv, inv.after_step()


def _case_I11():
    game, run, room, director = _fight(biome=2)
    sk = add_enemy(run, "skotta", run.player.pos + Vector2(60, 0), room=room,
                   director=director)
    sk.update = lambda dt: None
    sk.blink_ms = 1e9                           # ósnertanleg (Blink) og frosin
    inv = Invariants(game, only=("I11",))
    found = _logic(game, inv, int(qa.I11_MAX_S * 1000 / STEP_MS) + 5,
                   keep=lambda: protect(run))
    return game, inv, found


def _case_I12():
    game = _new_game()
    run, cat = boss_hall(game, biome=2)
    force_pattern(cat, "snuff")
    cat.update = lambda dt: None                # frosinn í Skuggastökks-viðvörun: horfinn
    assert cat.hidden
    inv = Invariants(game, only=("I12",))
    found = _logic(game, inv, int(qa.I12_MAX_S * 1000 / STEP_MS) + 5,
                   keep=lambda: protect(run))
    return game, inv, found


def _case_I13():
    game, run = _setup_run()
    room = next(r for r in run.floor.rooms if r.type == "combat")
    for g in run.room_gates[room.index]:
        g.close()                               # dyr læstar án bardaga
    inv = Invariants(game, only=("I13",))
    return game, inv, inv.after_step(qa.GATES_EVERY)


def _case_I14():
    game, run = _setup_run()
    chest = next(p for p in run.props if isinstance(p, Chest))
    run.props.append(Chest(Vector2(chest.pos) + Vector2(TILE, 0)))
    inv = Invariants(game, only=("I14",))
    return game, inv, inv.after_step(qa.FLOOR_EVERY)


def _case_I15():
    game, run = _setup_run()
    for _ in range(qa.I15_MAX_DEPTH):
        game.stack.push(_Overlay(game))
    inv = Invariants(game, only=("I15",))
    return game, inv, inv.after_step()


def _case_I16():
    game, run = _setup_run()
    game.events.emit("boss_started", boss_id="natttroll", max_hp=900, thresholds=(540, 225))
    game.events.flush()                         # Boss-ræman sést, en enginn Boss er til
    assert run.boss is None and run.hud.boss_bar_visible
    inv = Invariants(game, only=("I16",))
    return game, inv, inv.after_step(qa.HUD_EVERY)


def _case_I17():
    game, run = _setup_run()
    inv = Invariants(game)
    game.events.emit("watchdog", kind="warn", enemy_id="draugur", biome="hraunhellar", seed=1)
    game.events.flush()
    return game, inv, inv.after_step()


def _case_I18():
    game = _new_game()
    run, troll = boss_hall(game, biome=1)
    troll.update = lambda dt: None              # Bossinn kyrr; Sunna slær ekki
    assert not troll.invulnerable
    inv = Invariants(game, siege=True, only=("I18",))
    found = _logic(game, inv, int(qa.I18_STILL_S * 1000 / STEP_MS) + 5,
                   keep=lambda: protect(run))
    return game, inv, found


def _case_I19():
    game, run = _setup_run()
    room = next(r for r in run.floor.rooms if r.type == "combat")
    place(run.player, open_tile_center(run, room.center_px(), room))
    for g in run.room_gates[room.index]:
        g.close()                               # Sunna lokuð inni án bardaga
    inv = Invariants(game, only=("I19",))
    return game, inv, inv.after_step(qa.EXITS_EVERY)


def _case_I20():
    game = _new_game()
    inv = Invariants(game, only=("I20",))       # utan scope runsins, eins og í Game.run
    old = new_run(game, biome=1, seed=1)
    assert _logic(game, inv, 1) == []           # fyrsta run_started: grunnlína, 1 RunState
    new_run(game, biome=1, seed=2)              # gamla RunState haldið á lífi (`old`)
    found = _logic(game, inv, 1)
    assert old is not game.stack.top
    return game, inv, found


def _case_I21():
    game, run = _setup_run()
    inv = Invariants(game, only=("I21",))
    game.save_data["v06_prufa"] = {1, 2}        # set() er ekki JSON
    assert run.abandon()                        # run_ended sent og afhent
    return game, inv, inv.after_step()


CASES = {rid: globals()["_case_" + rid] for rid in qa.RULE_IDS}


@pytest.mark.parametrize("rid", qa.RULE_IDS)
def test_rule_catches_violation(rid):
    game, inv, found = CASES[rid]()
    try:
        ids = _ids(inv, found)
        assert rid in ids, (rid, ids)
        mode = qa.MODES[rid]
        if mode == "raise":
            assert any(v.id == rid for v in found)          # stöðvar smoke
        else:
            assert inv.counts.get(rid, 0) >= 1              # talið í skýrslunni
    finally:
        inv.close()
        game.close()


def test_rule_table_is_complete():
    assert qa.RULE_IDS == tuple(f"I{n:02d}" for n in range(1, 22))
    assert set(qa.MODES.values()) <= {"raise", "collect"}
    assert set(qa.CHECKS) == set(qa.RULE_IDS) == set(qa.FREQUENCY)
    assert qa.WALL_EXEMPT_IDS == ("sending", "skuggabaldur")
    assert qa.MODES["I03"] == "raise" and qa.MODES["I05"] == "raise"


def test_I15_overlay_on_main_menu_is_not_violation():
    # Stillingar, Achievements og Tölfræði eru opnuð úr aðalvalmyndinni: ekki brot.
    # Yfirlag án RunState og aðalvalmyndar undir (önnur staða eða ekkert) er brot.
    from solhvorf.states.achievements import AchievementsState
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.settings import SettingsState
    from solhvorf.states.stats import StatsState
    game = _new_game()
    inv = Invariants(game, only=("I15",))
    try:
        game.stack.switch(MainMenuState(game))
        for cls in (SettingsState, AchievementsState, StatsState):
            game.stack.push(cls(game))
            assert game.stack.top.is_overlay
            assert inv.after_step() == []
            game.stack.pop()
        assert inv.raised == [] and inv.counts == {}

        game.stack.clear()
        game.stack.push(GameState(game))        # hvorki RunState né aðalvalmynd
        game.stack.push(SettingsState(game))
        found = inv.after_step()
        assert [v.id for v in found] == ["I15"]
        assert "SettingsState" in found[0].msg

        game.stack.clear()
        assert inv.after_step() == []           # tómur stafli: brotið hættir
        game.stack.push(StatsState(game))       # ekkert undir
        found = inv.after_step()
        assert [v.id for v in found] == ["I15"]
        assert "StatsState" in found[0].msg
    finally:
        inv.close()
        game.close()


def test_violation_lasting_many_steps_counted_once():
    game, run = _setup_run()
    inv = Invariants(game, modes={"I03": "collect"}, only=("I03",))   # talning er í collect-ham
    try:
        place(run.player, _wall_center(run, run.floor.start_room))
        for _ in range(5):
            inv.after_step()
        assert inv.counts == {"I03": 1}
        place(run.player, open_tile_center(run, run.floor.start_room.center_px()))
        inv.after_step()
        place(run.player, _wall_center(run, run.floor.start_room))
        inv.after_step()
        assert inv.counts == {"I03": 2}
    finally:
        inv.close()
        game.close()


def test_invariants_subscribe_outside_run_scope():
    game = _new_game()
    try:
        inv = Invariants(game)
        n = game.events.listener_count()
        run = new_run(game, biome=1, seed=1)
        new_run(game, biome=1, seed=2)          # gamla runið fer: scope þess lokast
        assert game.events.listener_count() >= n
        game.events.emit("player_hit", amount=1, source_id="lava")
        game.events.flush()
        assert inv.state.events                 # áskriftin stendur eftir run
        assert run is not game.stack.top
        inv.close()
    finally:
        game.close()


# ── Smoke með invariants ──────────────────────────
def test_clean_smoke_600_has_no_violations():
    from solhvorf.game import Game
    game = Game(headless=True)
    assert game.run(smoke_steps=600, invariants=True) == 0
    inv = game.invariants
    assert inv.raised == [] and inv.counts == {}, inv.collected[:5]
    lines = game.smoke_report_lines()
    assert "invariants: 0 brot safnað (engin)" in lines


def test_raise_returns_1_and_prints_line(monkeypatch, capsys):
    from solhvorf.game import Game

    def fake(game, run, st):
        return [Violation("I01", "prufa")] if st.step >= 10 else ()

    monkeypatch.setitem(qa.CHECKS, "I01", fake)
    game = Game(headless=True)
    assert game.run(smoke_steps=100, invariants=True) == 1
    out = capsys.readouterr().out
    seed = WORLD["fallback_seed"]
    assert f"BROT I01 í skrefi 10 (seed {seed}, hæð 1): prufa" in out.splitlines()
    assert game.invariants.state.step == 10             # smoke hætti í skrefinu


def test_collect_mode_does_not_stop_smoke(monkeypatch):
    from solhvorf.game import Game

    def fake(game, run, st):
        return [Violation("I19", "prufa")] if st.step == 5 else ()

    monkeypatch.setitem(qa.CHECKS, "I19", fake)
    game = Game(headless=True)
    assert game.run(smoke_steps=60, invariants=True) == 0
    assert game.invariants.counts == {"I19": 1}
    assert "invariants: 1 brot safnað (I19×1)" in game.smoke_report_lines()


@pytest.mark.slow
def test_invariants_do_not_change_trace():
    a = _trace(3000)[0]
    b, _, game = _trace(3000, keep=True, invariants=True)
    assert a == b
    assert game.invariants.raised == []


@pytest.mark.slow
def test_nodraw_same_trace():
    a = _trace(6000)[0]
    b = _trace(6000, draw=False)[0]
    assert a == b


def test_smoke_seed_default_unchanged_and_other_seed_differs():
    a, seeds_a, _ = _trace(600)
    b, seeds_b, _ = _trace(600, seed=WORLD["fallback_seed"])
    c, seeds_c, game = _trace(600, keep=True, seed=1)
    assert a == b
    assert seeds_a == seeds_b and set(seeds_a) == {WORLD["fallback_seed"]}
    assert c != a
    assert seeds_c and set(seeds_c) == {1}          # öll run með --smoke-seed
    assert game.smoke_seed == 1 and game.new_seed() == 1


def test_advance_logic_is_first_half_of_advance():
    game = _new_game()
    try:
        run = new_run(game, biome=1, seed=1)
        protect(run)
        t0 = run.ctx.time_s
        assert game.advance_logic([]) == 1
        assert run.ctx.time_s == pytest.approx(t0 + FIXED_DT)
        assert game.advance_logic([], 3 * FIXED_DT) == 3
        assert game._advance(FIXED_DT, []) == 1
    finally:
        game.close()


def test_cli_flags_parse(monkeypatch):
    import main as main_module
    from solhvorf.game import Game
    args = main_module.parse_args(["--smoke", "5", "--invariants", "--smoke-seed", "7",
                                   "--smoke-siege", "--smoke-nodraw"])
    assert (args.smoke, args.invariants, args.smoke_seed, args.smoke_siege,
            args.smoke_nodraw) == (5, True, 7, True, True)
    plain = main_module.parse_args(["--smoke", "5"])
    assert (plain.invariants, plain.smoke_seed, plain.smoke_siege,
            plain.smoke_nodraw) == (False, None, False, False)
    calls = []

    def fake_run(self, smoke_steps=None, screenshot=None, **kw):
        calls.append((smoke_steps, screenshot, kw))
        return 0

    monkeypatch.setattr(Game, "run", fake_run)
    assert main_module.main(["--smoke", "5", "--invariants", "--smoke-seed", "7",
                             "--smoke-siege", "--smoke-nodraw"]) == 0
    assert calls[-1] == (5, None, {"invariants": True, "siege": True, "seed": 7,
                                   "draw": False})
    assert main_module.main(["--smoke", "5"]) == 0
    assert calls[-1] == (5, None, {"invariants": False, "siege": False, "seed": None,
                                   "draw": True})
    pygame.init()                       # main() kallar á pygame.quit() í lokin
