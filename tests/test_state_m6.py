"""M6 í leiknum: Boss-salurinn, Nátttröllið og smoke (úr test_state_stack.py)."""

import pytest

pytest.register_assert_rewrite("_state_helpers")

from _state_helpers import *  # noqa: E402,F401,F403


# ── M6-2: Boss-salurinn í leiknum ──────────────────────────────────
def test_m6_no_stairs_and_no_boss_after_load(run_game):
    run = run_game.stack.top
    assert _run_stairs(run) == []
    assert run.boss is None and not run.ctx.boss_fight and run.ctx.bosses_defeated == []
    assert all(g.closed for g in run.boss_gates)


def test_m6_three_seals_gate_blocks_four_opens(run_game):
    run = run_game.stack.top
    rooms = run.floor.rooms_of_type("combat")
    for room in rooms[:3]:
        _clear_room(run_game, run, room)
    assert run.ctx.seals == 3
    gate = run.boss_gates[0]
    assert gate.closed and set(gate.tiles) <= run.floor.blocked
    # Sunna gengur beint á hliðið utan frá og kemst ekki inn.
    inside, outside, d = _gate_axis(run)
    _place(run, _tile_px(outside))
    key = {(0, 1): "s", (0, -1): "w", (1, 0): "d", (-1, 0): "a"}[d]
    run_game.step_frame(FIXED_DT, [kdown(key)])
    _steps(run_game, 60)
    run_game.step_frame(FIXED_DT, [kup(key)])
    assert not run.in_boss_hall() and run.boss is None
    _clear_room(run_game, run, rooms[3])
    assert run.ctx.seals == 4
    assert not gate.closed and not (set(gate.tiles) & run.floor.blocked)


def test_m6_entering_hall_starts_fight(run_game):
    from solhvorf.entities.bosses import Natttroll
    run = run_game.stack.top
    log = _record(run_game, "boss_started")
    boss = _enter_hall(run_game, run)
    assert isinstance(boss, Natttroll) and run.boss is boss
    assert run.ctx.boss_fight
    assert all(g.closed for g in run.boss_gates)
    assert set(run.boss_gates[0].tiles) <= run.floor.blocked
    assert log == [("boss_started", {"boss_id": "natttroll", "max_hp": 900,
                                     "thresholds": (540, 225)})]
    # Myndavélin læst við salinn (+1 tile af vegg) og salurinn miðjaður í sýninni.
    rect = run.hall_rect_px()
    assert run.camera.locked == rect
    assert run.camera.pos.x == pytest.approx(rect[0] + (rect[2] - VIEW[0]) / 2)
    assert run.camera.pos.y == pytest.approx(rect[1] + (rect[3] - VIEW[1]) / 2)
    cam = Vector2(run.camera.pos)
    # Bossinn er í intro í 3200 ms (192 skref), ósæranlegur, Sunna gengur um salinn.
    tiles = _hall_tiles(run)
    n = 0
    while boss.fsm.state == "intro" and n < 400:
        assert boss.take_damage(50) is False and boss.hp == 900
        if n % 40 == 0:
            _place(run, _tile_px(tiles[(n * 37) % len(tiles)]))
        run_game.step_frame(FIXED_DT, [])
        assert run.camera.pos == cam
        n += 1
    assert n == INTRO_STEPS
    assert boss.fsm.state == "idle"
    assert boss.take_damage(5) is True and boss.hp == 895


def test_m6_boss_spawn_pos_4_tiles_from_center_away_from_gate(run_game):
    run = run_game.stack.top
    boss = _enter_hall(run_game, run)
    hall = run.floor.boss_room
    center = Vector2(hall.center_px())
    gate = run.boss_gates[0].pos
    assert run.in_boss_hall(boss.pos)
    assert (boss.pos - center).length() == pytest.approx(4 * TILE)
    assert (boss.pos - gate).length() > (center - gate).length()


def test_m6_sight_covers_whole_hall_but_not_elsewhere(run_game):
    from solhvorf.world.fov import Fov
    run = run_game.stack.top
    floor = run.floor
    hall = floor.boss_room
    corners = [(hall.x, hall.y), (hall.x + hall.w - 1, hall.y + hall.h - 1)]
    _enter_hall(run_game, run, tile=corners[0])
    assert corners[0] in run.visible and corners[1] in run.visible
    assert all(t in run.visible for t in _hall_tiles(run))
    # Utan salarins: tile 14 tiles burt í beinni línu sést ekki (radíus fov_tiles).
    found = _straight_line_outside_hall(floor)
    assert found is not None
    start, end = found
    assert end in Fov.compute(floor, *start, 42)          # bein sjónlína er til staðar
    _place(run, _tile_px(start))
    _steps(run_game, 1)
    assert not run.in_boss_hall()
    assert end not in run.visible


def test_m6_intro_skip_only_after_seen(game):
    from solhvorf.states.run import RunState
    assert not game.meta.intro_seen("natttroll")
    assert game.save_data["meta"]["intros_seen"] == []
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    run = game.stack.top
    boss = _enter_hall(game, run, steps=2)
    assert game.meta.intro_seen("natttroll")
    assert game.save_data["meta"]["intros_seen"] == ["natttroll"]
    log = _record(game, "dash_used")
    tap(game, "space")
    _steps(game, 2)
    assert boss.fsm.state == "intro"            # fyrsta sinn: ekki sleppt
    assert len(log) == 1                        # bilið gerði Dash
    # Nýtt run á sama game: bilið sleppir innkomunni og Sunna Dash-ar ekki.
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    run = game.stack.top
    boss = _enter_hall(game, run, steps=2)
    assert boss.fsm.state == "intro"
    _steps(game, 40)
    log.clear()
    tap(game, "space")
    _steps(game, 2)
    assert boss.fsm.state != "intro"
    assert run.intro_time_ms() is None and not run.boss_card_visible()
    assert log == []
    assert run.player.state != "dash"


def test_m6_name_card_between_2200_and_3200_ms(run_game):
    run = run_game.stack.top
    _enter_hall(run_game, run)
    _steps(run_game, round(1000 / MS_PER_STEP))
    assert 950 < run.intro_time_ms() < 1050
    assert not run.boss_card_visible()
    assert not _card_changes_pixels(run)
    _steps(run_game, round(1700 / MS_PER_STEP))
    assert 2650 < run.intro_time_ms() < 2750
    assert run.boss_card_visible()
    assert _card_changes_pixels(run)
    _steps(run_game, round(700 / MS_PER_STEP))
    assert run.boss.fsm.state == "idle" and not run.boss_card_visible()


def test_m6_boss_bar_hud(game):
    from solhvorf.config import COLORS, UI
    hud, bus = _hud(game)
    bar = (400, 664, 480, 18)
    y = bar[1] + bar[3] // 2
    x75 = bar[0] + int(bar[2] * 0.75)

    def region_black(surf):
        return all(tuple(surf.get_at((x, yy)))[:3] == (0, 0, 0)
                   for x in range(bar[0], bar[0] + bar[2], 6) for yy in range(632, 682, 3))

    assert not hud.boss_bar_visible
    assert region_black(_hud_surface(hud))
    bus.emit("boss_started", boss_id="natttroll", max_hp=900, thresholds=(540, 225))
    bus.flush()
    assert hud.boss_bar_visible
    surf = _hud_surface(hud)
    heart, text = _rgb(COLORS["heart"]), _rgb(UI["text"])
    assert tuple(surf.get_at((x75, y)))[:3] == heart
    assert tuple(surf.get_at((bar[0] + int(bar[2] * 0.6), y)))[:3] == text      # 540 / 900
    assert tuple(surf.get_at((bar[0] + int(bar[2] * 0.25), y)))[:3] == text     # 225 / 900
    assert hud.boss_mark_xs() == [400 + 288, 400 + 120]
    # Nafnið fyrir ofan stikuna, miðjað um (640, 646).
    assert any(tuple(surf.get_at((x, yy)))[:3] == text
               for x in range(560, 721) for yy in range(636, 657))
    bus.emit("boss_hp", boss_id="natttroll", hp=450, max_hp=900)
    bus.flush()
    surf = _hud_surface(hud)
    assert tuple(surf.get_at((x75, y)))[:3] != heart
    assert tuple(surf.get_at((bar[0] + int(bar[2] * 0.4), y)))[:3] == heart
    bus.emit("boss_defeated", boss_id="natttroll", no_hit=False, oil_left=0)
    bus.flush()
    assert not hud.boss_bar_visible
    assert region_black(_hud_surface(hud))
    # reset í byrjun hæðar felur stikuna líka.
    bus.emit("boss_started", boss_id="natttroll", max_hp=900, thresholds=(540, 225))
    bus.flush()
    hud.reset(6, 6, 100.0, 0, 2, "Íshellar")
    assert not hud.boss_bar_visible


def test_m6_boss_bar_in_run(run_game):
    run = run_game.stack.top
    assert not run.hud.boss_bar_visible
    boss = _enter_hall(run_game, run)
    assert run.hud.boss_bar_visible and run.hud.boss_hp == 900
    boss.skip_intro()
    boss.take_damage(100)
    _steps(run_game, 1)
    assert run.hud.boss_hp == 800
    run.draw(run_game.screen, 1.0)


def test_m6_hall_barrel_every_30_s_if_none(run_game):
    run = run_game.stack.top
    assert HALL_BARREL_S["natttroll"] == 30
    period = round(HALL_BARREL_S["natttroll"] * 1000 / MS_PER_STEP)       # 1800
    _enter_hall(run_game, run)
    assert _hall_barrels(run) == []
    _steps(run_game, period - 6)
    assert _hall_barrels(run) == []
    _steps(run_game, 10)
    barrels = _hall_barrels(run)
    assert len(barrels) == 1
    center = Vector2(run.floor.boss_room.center_px())
    assert barrels[0].pos == center
    _steps(run_game, period + 60)                # meðan hún stendur kemur engin önnur
    assert _hall_barrels(run) == barrels
    barrels[0].interact(run.player)
    _steps(run_game, 1)
    assert _hall_barrels(run) == []
    _steps(run_game, period - 8)
    assert _hall_barrels(run) == []
    _steps(run_game, 10)
    assert len(_hall_barrels(run)) == 1


def test_m6_boss_death_opens_gate_stairs_and_rune_choice(run_game):
    from solhvorf.states.rune_choice import RuneChoiceState
    run = run_game.stack.top
    log = _record(run_game, "boss_defeated")
    boss = _enter_hall(run_game, run)
    assert BOSS_CFG["death_ms"] == 2500
    boss.skip_intro()
    boss.take_damage(boss.hp)
    assert boss.dead
    _steps(run_game, 1)
    assert [d["boss_id"] for _, d in log] == ["natttroll"]
    assert run.slowmo_scale == SLOWMO["boss_kill_scale"] == 0.3
    assert run.slowmo_ms > 0 and run.hit_stop_ms > 0
    assert run.ctx.boss_fight and all(g.closed for g in run.boss_gates)
    # Rauntími: hit stop (600) + slow motion (1200 ms á ×0.3) + afgangur dauðafade.
    hit = FEEL["Boss deyr"]["hit_stop_ms"]
    slow_ms = SLOWMO["boss_kill_ms"]
    real_ms = hit + slow_ms + (BOSS_CFG["death_ms"] - slow_ms * SLOWMO["boss_kill_scale"])
    expected = real_ms / MS_PER_STEP                                       # ≈ 236
    n = 1
    while not isinstance(run_game.stack.top, RuneChoiceState) and n < 600:
        if n < expected - 5:
            assert boss.alive and run.ctx.boss_fight
        run_game.step_frame(FIXED_DT, [])
        n += 1
    assert abs(n - expected) <= 5
    assert not boss.alive and not run.ctx.boss_fight
    assert not any(g.closed for g in run.boss_gates)
    assert not (set(run.boss_gates[0].tiles) & run.floor.blocked)
    assert run.camera.locked is None
    stairs = _run_stairs(run)
    assert len(stairs) == 1 and stairs[0].pos == Vector2(run.floor.boss_room.center_px())
    assert run.ctx.bosses_defeated == ["natttroll"]
    choice = run_game.stack.top
    assert isinstance(choice, RuneChoiceState)
    assert len(choice.offer) == 3 and len(choice.card_rects()) == 3
    assert not choice.can_skip
    tap(run_game, "escape")
    assert run_game.stack.top is choice
    rune = choice.offer[0]
    tap(run_game, "1")
    assert run_game.stack.top is run
    assert rune in run.ctx.runes


def test_m6_stairs_after_victory_lead_to_floor_2(run_game):
    from solhvorf.config import PLAYER
    from solhvorf.entities.bosses import BOSS_CLASSES
    run = run_game.stack.top
    boss = _enter_hall(run_game, run)
    _kill_boss_and_wait(run_game, run, boss)
    tap(run_game, "1")
    assert run_game.stack.top is run
    _steps(run_game, 20)
    stairs = _run_stairs(run)[0]
    _place(run, stairs.pos + Vector2(PLAYER["interact_radius"] - 4, 0))
    _steps(run_game, 1)
    run_game.step_frame(FIXED_DT, [kdown("e")])
    run_game.step_frame(FIXED_DT, [kup("e")])
    assert run.ctx.biome_index == 2
    assert all(g.closed for g in run.boss_gates)
    assert run.boss is None and not run.ctx.boss_fight
    # Allar hæðir hafa Boss-klasa: enginn stigi í salnum frá byrjun (M7-4).
    assert run.ctx.biome.boss in BOSS_CLASSES
    assert len(_run_stairs(run)) == 0


def test_m6_reentering_hall_after_victory_starts_nothing(run_game):
    run = run_game.stack.top
    boss = _enter_hall(run_game, run)
    _kill_boss_and_wait(run_game, run, boss)
    tap(run_game, "1")
    log = _record(run_game, "boss_started")
    inside, outside, _ = _gate_axis(run)
    _place(run, _tile_px(outside))
    _steps(run_game, 5)
    _place(run, _tile_px(inside))
    _steps(run_game, 5)
    _place(run, Vector2(run.floor.boss_room.center_px()) + Vector2(0, 40))
    _steps(run_game, 5)
    assert run.in_boss_hall()
    assert log == [] and run.boss is None and not run.ctx.boss_fight
    assert not any(g.closed for g in run.boss_gates)
    assert run.camera.locked is None


def test_m6_f10_jumps_to_hall_only_with_debug(run_game, monkeypatch):
    from solhvorf import config
    run = run_game.stack.top
    monkeypatch.setattr(config, "DEBUG", False)
    pos = Vector2(run.player.pos)
    tap(run_game, "f10")
    assert run.player.pos == pos and run.ctx.seals == 0 and run.boss is None
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f10")
    assert run.ctx.seals == 4
    assert run.in_boss_hall()
    assert run.floor.tile_at(run.player.pos) == _gate_tile(run)
    assert run.ctx.boss_fight and run.boss is not None
    assert all(g.closed for g in run.boss_gates)


def test_m6_f10_clears_active_fight(run_game, monkeypatch):
    from solhvorf import config
    run = run_game.stack.top
    room = run.floor.rooms_of_type("combat")[0]
    _enter(run, room)
    _steps(run_game, LOCK_STEPS + TELEGRAPH_STEPS + 2)
    assert run.director.active and _living(run)
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f10")
    assert not run.director.active
    assert not any(g.closed for g in _room_gates(run, room))
    assert run.ctx.boss_fight


def test_m6_f5_finishes_combat_room_first(run_game, monkeypatch):
    from solhvorf import config
    run = run_game.stack.top
    room = run.floor.rooms_of_type("combat")[0]
    _enter(run, room)
    _steps(run_game, LOCK_STEPS + TELEGRAPH_STEPS + 2)
    assert run.director.active and _living(run)
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f5")
    assert room.state == "cleared" and run.ctx.seals == 1
    assert not any(g.closed for g in _room_gates(run, room))
    assert run.floor.room_at(run.player.pos) is not room


def test_m6_f5_in_boss_fight_kills_boss_normally(run_game, monkeypatch):
    from solhvorf import config
    from solhvorf.states.rune_choice import RuneChoiceState
    run = run_game.stack.top
    boss = _enter_hall(run_game, run)
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f5")
    assert boss.dead and not run.in_boss_hall()
    for _ in range(400):
        if isinstance(run_game.stack.top, RuneChoiceState):
            break
        run.player.iframes_ms = 1e9
        run_game.step_frame(FIXED_DT, [])
    assert isinstance(run_game.stack.top, RuneChoiceState)
    assert run.ctx.bosses_defeated == ["natttroll"] and len(_run_stairs(run)) == 1


def test_m6_debug_info_shows_boss(run_game):
    run = run_game.stack.top
    _enter_hall(run_game, run, steps=2)
    lines = run.debug_info()
    assert any("Nátttröllið" in line and "900" in line and "phase 1" in line for line in lines)


@pytest.mark.slow
def test_m6_smoke_6000_steps_covers_fights_and_is_deterministic():
    log, final = _smoke_trace(6000)
    assert any(e == "room_entered" and d["room_type"] == "combat" for e, d in log)
    assert any(e == "room_cleared" and d["seals"] >= 1 for e, d in log)
    assert any(e == "boss_started" for e, _ in log)          # botinn kemst í Boss-salinn
    log2, final2 = _smoke_trace(6000)
    assert final == final2
    assert [e for e, _ in log] == [e for e, _ in log2]
