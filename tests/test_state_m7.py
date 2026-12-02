"""M7 í leiknum: Íshellar, Grýluhellir, Jólakötturinn, Grýla og heilt run (úr test_state_stack.py)."""

import pytest

pytest.register_assert_rewrite("_state_helpers")

from _state_helpers import *  # noqa: E402,F401,F403


# ── M7-1: Íshellar í RunState ─────────────────────
def test_m7_floor2_pool_is_complete(run_game):
    run = _floor2(run_game)
    pool = run.fight_pool()
    assert set(pool) == ICE_IDS
    assert pool == EXPECTED["pools"][2]


def test_m7_floor2_fight_spawns_only_pool(run_game):
    run = _floor2(run_game)
    seen = set()
    for room in run.floor.rooms_of_type("combat")[:2]:
        _enter(run, room)
        _steps(run_game, LOCK_STEPS + TELEGRAPH_STEPS + 2)
        d = run.director
        assert d.active and d.enemies
        seen |= {e.enemy_id for e in d.enemies}
        _clear_room(run_game, run, room)
    assert seen and seen <= ICE_IDS


def test_m7_floor2_elite_is_vatnanykur(run_game):
    run = _floor2(run_game)
    room = run.floor.rooms_of_type("elite")[0]
    _enter(run, room)
    _steps(run_game, LOCK_STEPS + 1 + TELEGRAPH_STEPS)
    elites = [e for e in run.director.enemies if e.elite]
    assert len(elites) == 1
    assert elites[0].enemy_id == "nykur" and elites[0].max_hp == 132
    assert all(e.enemy_id in ICE_IDS for e in run.director.enemies)


def test_m7_new_enemies_update_and_draw_600_frames(run_game):
    run = _floor2(run_game)
    room = run.floor.rooms_of_type("combat")[0]
    _place(run, _open_tile_near_center(run, room))
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0
    tiles = [t for t in room.interior_tiles()
             if run.floor.is_floor_tile(*t) and not run.floor.is_wall(*t)]
    rng = random.Random(7)
    for i in range(9):
        tx, ty = rng.choice(tiles)
        run.spawn_enemy(("nykur", "skoffin", "skotta")[i % 3],
                        ((tx + 0.5) * TILE, (ty + 0.5) * TILE), elite=(i == 0))
    run.add_zone("cold", Vector2(run.player.pos), 36, 4000, drain=6, slow=0.2)
    for i in range(600):
        if i % 150 == 10:
            run.player.lantern.gain(100, "test")
            run.player.flare_cooldown_ms = 0.0
            assert run.player.flare()
        run_game.step_frame(FIXED_DT, [])
        run.player.iframes_ms = 1e9
        if i % 20 == 0:
            run.draw(run_game.screen, 0.5)
    states = {e.fsm.state for e in run.enemies}
    assert states


def test_m7_zone_drains_and_slows_in_run(run_game):
    run = run_game.stack.top
    p = run.player
    p.lantern.drain_mult = 0.0
    run.add_zone("cold", Vector2(p.pos), 36, 4000, drain=6, slow=0.2)
    oil = p.lantern.oil
    _steps(run_game, 60)
    assert oil - p.lantern.oil == pytest.approx(6.0, abs=0.05)
    assert p.slow_mult == pytest.approx(0.8)
    _steps(run_game, 60 * 3 + 2)
    assert run.zones == []                          # 4000 ms


def test_m7_zones_cleared_on_new_floor(run_game):
    run = run_game.stack.top
    run.add_zone("cold", Vector2(run.player.pos), 36, 4000, drain=6, slow=0.2)
    assert run.zones
    run._do_next_floor()
    assert run.zones == []


def test_m7_zone_only_drawn_when_visible(run_game):
    run = run_game.stack.top
    near = run.add_zone("cold", Vector2(run.player.pos), 36, 4000)
    far = run.add_zone("cold", Vector2(-500, -500), 36, 4000)
    eff = run._effects()
    assert near in eff and far not in eff


def test_m7_f10_updates_hud_seals(run_game, monkeypatch):
    from solhvorf import config
    run = run_game.stack.top
    _steps(run_game, 1)
    assert run.hud.seals_text() == "Innsigli 0 / 4"
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f10")
    assert run.ctx.seals == 4
    assert run.hud.seals == 4
    assert run.hud.seals_text() is None             # innsiglalínan hverfur eins og við 4 / 4



# ── M7-2: Grýluhellir í RunState ──────────────────
def test_m7_2_fight_pool_is_config_pool_on_all_floors(run_game):
    from solhvorf.config import WAVES as _WAVES
    run = run_game.stack.top
    for index in (1, 2, 3):
        if index > 1:
            run._do_next_floor()
        assert run.ctx.biome_index == index
        assert run.fight_pool() == _WAVES["pools"][index]
    assert set(run.fight_pool()) == CAVE_IDS


def test_m7_2_floor3_fight_spawns_pool_and_stufar_in_threes(run_game):
    run = _floor3(run_game)
    spawned = []
    orig = run.spawn_enemy

    def rec(enemy_id, pos, elite=False):
        spawned.append(enemy_id)
        return orig(enemy_id, pos, elite=elite)

    run.spawn_enemy = rec
    for room in run.floor.rooms_of_type("combat"):
        before = len(spawned)
        _clear_room(run_game, run, room)
        ids = spawned[before:]
        assert ids and set(ids) <= CAVE_IDS
        assert ids.count("stufur") % 3 == 0
    assert "stufur" in spawned


def test_m7_2_floor3_elite_is_leppaludi(run_game):
    run = _floor3(run_game)
    room = run.floor.rooms_of_type("elite")[0]
    _enter(run, room)
    _steps(run_game, LOCK_STEPS + 1 + TELEGRAPH_STEPS)
    elites = [e for e in run.director.enemies if e.elite]
    assert len(elites) == 1
    e = elites[0]
    assert e.enemy_id == "hurdaskellir" and e.sprite == "leppaludi" and e.max_hp == 242
    assert all(x.enemy_id in CAVE_IDS for x in run.director.enemies)


def test_m7_2_new_enemies_update_and_draw_600_frames(run_game):
    run = _floor3(run_game)
    room = run.floor.rooms_of_type("combat")[0]
    _place(run, _open_tile_near_center(run, room))
    run.player.lantern.drain_mult = 0.0
    tiles = [t for t in room.interior_tiles()
             if run.floor.is_floor_tile(*t) and not run.floor.is_wall(*t)]
    rng = random.Random(11)
    ids = ("stufur", "stufur", "stufur", "hurdaskellir", "ketkrokur", "kertasnikir",
           "ketkrokur", "hurdaskellir", "kertasnikir")
    for i, enemy_id in enumerate(ids):
        tx, ty = rng.choice(tiles)
        run.spawn_enemy(enemy_id, ((tx + 0.5) * TILE, (ty + 0.5) * TILE), elite=(i == 3))
    for b in run.braziers[:2]:
        b.ignite()
    states = set()
    for i in range(600):
        run_game.step_frame(FIXED_DT, [])
        if i % 20 == 0:
            run.draw(run_game.screen, 0.5)
        states |= {(e.enemy_id, e.fsm.state) for e in run.enemies}
    assert {s for _, s in states} - {"idle"}


# ── M7-3: Jólakötturinn í sal 2. hæðar ────────────
def test_m7_3_floor2_fight_starts_with_jolakottur(run_game):
    from solhvorf.entities.bosses import Jolakottur
    log = _record(run_game, "boss_started")
    run, boss = _cat_fight(run_game)
    assert isinstance(boss, Jolakottur) and run.boss is boss and run.ctx.boss_fight
    assert all(g.closed for g in run.boss_gates)
    assert run.camera.locked == run.hall_rect_px()
    assert log == [("boss_started", {"boss_id": "jolakottur", "max_hp": 1250,
                                     "thresholds": (750, 312)})]
    assert _run_stairs(run) == []
    _steps(run_game, 300)
    assert _run_stairs(run) == [] and boss.alive


def test_m7_3_name_card_text_and_timing(run_game, monkeypatch):
    from solhvorf import strings
    from solhvorf.states import run as run_mod
    run, boss = _cat_fight(run_game)
    _steps(run_game, round(2500 / MS_PER_STEP))
    assert 2450 < run.intro_time_ms() < 2550
    assert not run.boss_card_visible() and not _card_changes_pixels(run)
    _steps(run_game, round(200 / MS_PER_STEP))
    assert 2650 < run.intro_time_ms() < 2750
    assert run.boss_card_visible() and _card_changes_pixels(run)
    texts = []
    orig = run_mod.draw_text

    def rec(surf, assets, text, *a, **kw):
        texts.append(text)
        return orig(surf, assets, text, *a, **kw)

    monkeypatch.setattr(run_mod, "draw_text", rec)
    run._draw_boss_card(pygame.Surface(WINDOW))
    assert texts == [strings.ENEMY_NAMES["jolakottur"], strings.BOSS_LINES["jolakottur"]]
    assert texts == ["Jólakötturinn", "Þú ert ekki í nýrri flík."]
    monkeypatch.setattr(run_mod, "draw_text", orig)
    _steps(run_game, round(950 / MS_PER_STEP))
    assert boss.fsm.state == "idle" and not run.boss_card_visible()


def test_m7_3_natttroll_card_still_2200_to_3200(run_game):
    run = run_game.stack.top
    _enter_hall(run_game, run)
    _steps(run_game, round(2100 / MS_PER_STEP))
    assert not run.boss_card_visible()
    _steps(run_game, round(200 / MS_PER_STEP))
    assert run.boss_card_visible()
    _steps(run_game, round(850 / MS_PER_STEP))
    assert run.boss_card_visible()
    _steps(run_game, round(100 / MS_PER_STEP))
    assert not run.boss_card_visible() and run.boss.fsm.state == "idle"


def test_m7_3_ambient_halved_during_cat_fight(run_game):
    run = _floor2(run_game)
    full = tuple(run.ctx.biome.ambient[:3])
    assert _ambient(run) == full
    boss = _enter_hall(run_game, run, steps=1)
    half = tuple(c / 2 for c in full)
    mid = _ambient(run)
    assert all(h - 1 <= m <= f for m, h, f in zip(mid, half, full))
    _steps(run_game, round(400 / MS_PER_STEP))
    quarter = _ambient(run)
    assert all(abs(q - 0.75 * f) <= 1.5 for q, f in zip(quarter, full))
    _steps(run_game, round(400 / MS_PER_STEP))
    assert all(abs(a - h) <= 1 for a, h in zip(_ambient(run), half))
    boss.skip_intro()
    _steps(run_game, 120)
    assert all(abs(a - h) <= 1 for a, h in zip(_ambient(run), half))
    _kill_boss_and_wait(run_game, run, boss)
    assert _ambient(run) == full
    tap(run_game, "1")
    _steps(run_game, 5)
    assert _ambient(run) == full


def test_m7_3_natttroll_hall_not_dark(run_game):
    run = run_game.stack.top
    full = tuple(run.ctx.biome.ambient[:3])
    boss = _enter_hall(run_game, run)
    _steps(run_game, round(1000 / MS_PER_STEP))
    assert _ambient(run) == full
    boss.skip_intro()
    _steps(run_game, 30)
    assert _ambient(run) == full


def test_m7_3_cat_fight_1200_frames_with_flares_and_braziers(run_game):
    from solhvorf.states.rune_choice import RuneChoiceState
    run, boss = _cat_fight(run_game)
    run.player.iframes_ms = 0.0
    hall = run.floor.boss_room
    braziers = [b for b in run.braziers if hall.contains_tile(*run.floor.tile_at(b.pos))]
    assert len(braziers) == 4
    for b in braziers[:2]:
        b.ignite()
    patterns = set()
    for i in range(1200):
        if game_top_is(run_game, run):
            if i % 150 == 10:
                run.player.lantern.gain(100, "test")
                run.player.flare_cooldown_ms = 0.0
                run.player.flare()
            if i % 400 == 200:
                for b in braziers:
                    b.ignite()
            if run.player.hp <= 2 and not run.player.dead:
                run.player.heal(run.player.max_hp)
        run_game.step_frame(FIXED_DT, [])
        if boss.pattern:
            patterns.add(boss.pattern)
        if i % 20 == 0:
            run_game.stack.top.draw(run_game.screen, 0.5)
    assert patterns
    assert game_top_is(run_game, run) and not run.player.dead and boss.alive
    run.player.iframes_ms = 1e9
    _kill_boss_and_wait(run_game, run, boss)
    choice = run_game.stack.top
    assert isinstance(choice, RuneChoiceState) and len(choice.offer) == 3
    assert len(_run_stairs(run)) == 1
    assert run.ctx.bosses_defeated == ["jolakottur"]


# ── M7-4: Grýla í sal 3. hæðar ────────────────────
def test_m7_4_no_stairs_on_any_floor_and_dim_reset(run_game):
    run = run_game.stack.top
    assert _run_stairs(run) == []
    run.player.lantern.dim = 0.5
    run._do_next_floor()
    assert run.ctx.biome_index == 2 and _run_stairs(run) == []
    assert run.player.lantern.dim == 1.0
    run.player.lantern.dim = 0.5
    run._do_next_floor()
    assert run.ctx.biome_index == 3 and _run_stairs(run) == []
    assert run.player.lantern.dim == 1.0
    run.player.lantern.dim = 0.5
    run.load_floor()
    assert run.player.lantern.dim == 1.0 and _run_stairs(run) == []
    assert len(run.hall_braziers()) == 4
    assert not any(b.lit for b in run.braziers)     # Grýluhellir: ekkert logar í byrjun


def test_m7_4_floor3_fight_starts_with_gryla(run_game):
    from solhvorf.entities.bosses import Gryla
    log = _record(run_game, "boss_started")
    run, boss = _gryla_fight(run_game)
    assert isinstance(boss, Gryla) and run.boss is boss and run.ctx.boss_fight
    assert all(g.closed for g in run.boss_gates)
    assert run.camera.locked == run.hall_rect_px()
    assert log == [("boss_started", {"boss_id": "gryla", "max_hp": 1750,
                                     "thresholds": (1155, 577)})]
    assert _run_stairs(run) == []


def test_m7_4_name_card_3500_to_4500(run_game, monkeypatch):
    from solhvorf import strings
    from solhvorf.states import run as run_mod
    run, boss = _gryla_fight(run_game)
    _steps(run_game, round(3400 / MS_PER_STEP))
    assert not run.boss_card_visible()
    _steps(run_game, round(200 / MS_PER_STEP))
    assert 3550 < run.intro_time_ms() < 3650
    assert run.boss_card_visible() and _card_changes_pixels(run)
    texts = []
    orig = run_mod.draw_text

    def rec(surf, assets, text, *a, **kw):
        texts.append(text)
        return orig(surf, assets, text, *a, **kw)

    monkeypatch.setattr(run_mod, "draw_text", rec)
    run._draw_boss_card(pygame.Surface(WINDOW))
    assert texts == ["Grýla", "Ég finn mannaþef í helli mínum."]
    assert texts[1] == strings.BOSS_LINES["gryla"]
    monkeypatch.setattr(run_mod, "draw_text", orig)
    _steps(run_game, round(850 / MS_PER_STEP))
    assert run.boss_card_visible()
    _steps(run_game, round(100 / MS_PER_STEP))
    assert boss.fsm.state == "idle" and not run.boss_card_visible()


def test_m7_4_hall_barrel_every_20_s(run_game):
    assert HALL_BARREL_S["gryla"] == 20
    period = round(HALL_BARREL_S["gryla"] * 1000 / MS_PER_STEP)          # 1200
    run, boss = _gryla_fight(run_game)
    boss.skip_intro()
    boss.hp = 1750
    assert _hall_barrels(run) == []
    _steps(run_game, period - round(1000 / MS_PER_STEP))               # 19 s
    assert _hall_barrels(run) == []
    _steps(run_game, round(1000 / MS_PER_STEP) + 5)
    barrels = _hall_barrels(run)
    assert len(barrels) == 1 and barrels[0].pos == Vector2(run.floor.boss_room.center_px())


def test_m7_4_hud_fixed_darkness_banner(run_game):
    from solhvorf.config import COLORS
    run = run_game.stack.top
    hud = run.hud
    bus = run_game.events
    yellow = _rgb(COLORS["focus"])

    def banner_yellow():
        surf = _hud_surface(hud)
        return any(tuple(surf.get_at((x, y)))[:3] == yellow
                   for x in range(380, 900) for y in range(80, 113))

    assert not banner_yellow()
    bus.emit("darkness_changed", active=True, lit=2, total=4)
    bus.flush()
    assert hud.darkness_text() == "Kveiktu á eldstæðunum!  2 / 4"
    assert banner_yellow()
    hud.banner("Innsigli brotið.")                  # venjulegur borði víkur fyrir fasta
    assert hud.darkness_text() is not None
    _steps(run_game, round(3000 / MS_PER_STEP))
    assert banner_yellow() and hud.darkness_text() == "Kveiktu á eldstæðunum!  2 / 4"
    bus.emit("darkness_changed", active=False, lit=4, total=4)
    bus.flush()
    assert hud.darkness_text() is None and not banner_yellow()
    bus.emit("darkness_changed", active=True, lit=0, total=4)
    bus.flush()
    hud.reset(6, 6, 100.0, 0, 3, "Grýluhellir")
    assert hud.darkness_text() is None


def test_m7_4_full_fight_daze_atgeir_24_then_victory(run_game):
    from solhvorf.states.victory import VictoryState
    from solhvorf.states.rune_choice import RuneChoiceState
    run, boss = _gryla_fight(run_game)
    log = _record(run_game, "darkness_changed")
    _darkness_now(run_game, run, boss)
    hall = run.hall_braziers()
    assert len(hall) == 4 and not any(b.lit for b in hall)
    assert run.player.lantern.dim == 0.5
    assert run.hud.darkness_text() is not None
    for b in hall:
        b.ignite()
    _steps(run_game, 1)
    assert boss.fsm.state == "dazed" and not boss.shielded
    assert run.player.lantern.dim == 1.0 and run.hud.darkness_text() is None
    assert [d["active"] for _, d in log][-1] is False
    # Sveifla Atgeirs (12) gerir 24 á vankaða Grýlu.
    _steps(run_game, 10)
    run.player.weapon.stat = lambda name, base=0.0: 0.0 if name == "crit_chance" else base
    _place(run, boss.pos + Vector2(-20, 0))
    _steps(run_game, 1)
    hp = boss.hp
    run_game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, _screen_of(run, boss.pos))])
    run_game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONUP, 1, _screen_of(run, boss.pos))])
    assert hp - boss.hp == 24
    # Dauði: ekkert rúnaval, enginn stigi, runið endar á sigurskjánum.
    boss.take_damage(boss.hp)
    assert boss.dead
    seen = []
    n = 0
    while not isinstance(run_game.stack.top, VictoryState) and n < 600:
        run_game.step_frame(FIXED_DT, [])
        seen.append(type(run_game.stack.top))
        n += 1
    assert isinstance(run_game.stack.top, VictoryState)
    assert RuneChoiceState not in seen
    assert run.ctx.bosses_defeated == ["gryla"]
    assert _run_stairs(run) == []
    assert run.player.lantern.dim == 1.0
    # Dauðafade (death_ms) var búið áður en runið endaði.
    assert n * MS_PER_STEP >= GRYLA_CFG["death_ms"] * SLOWMO["boss_kill_scale"]


def test_m7_4_sons_vanish_when_gryla_dies(run_game):
    run, boss = _gryla_fight(run_game)
    boss.skip_intro()
    s1 = run.spawn_enemy("kertasnikir", boss.pos + Vector2(30, 0))
    s2 = run.spawn_enemy("kertasnikir", boss.pos + Vector2(-30, 0))
    _steps(run_game, 2)
    assert s1 in run.enemies and s2 in run.enemies
    pickups = len(run.pickups)
    boss.take_damage(boss.hp)
    _steps(run_game, 1)
    assert not s1.alive and not s2.alive
    assert s1 not in run.enemies and s2 not in run.enemies
    assert all(p.kind == "silver" for p in run.pickups[pickups:])


def test_m7_4_fight_1500_frames_with_kertasnikir(run_game):
    run, boss = _gryla_fight(run_game)
    boss.skip_intro()
    boss.hp = 1000                                      # phase 2: Stapp og synirnir
    run.player.iframes_ms = 0.0
    hall = run.hall_braziers()
    patterns = set()
    for i in range(1500):
        if game_top_is(run_game, run):
            if i == 700:
                boss.hp = min(boss.hp, 577)              # phase 3: Myrkrið
            if i % 300 == 150:
                run.player.lantern.gain(100, "test")
                for b in hall[:2]:
                    b.ignite()
        run_game.step_frame(FIXED_DT, [])
        if boss.pattern:
            patterns.add(boss.pattern)
        if i % 20 == 0:
            run_game.stack.top.draw(run_game.screen, 0.5)
    assert {"sack", "ladles"} & patterns
    assert boss.phase == 3 and boss.darkness_started


# ── M7-5: sigur og heilt run ──────────────────────
def test_m7_5_run_enter_biome_index(game):
    from solhvorf.states.run import RunState
    run = RunState(game)
    game.stack.switch(run, seed=WORLD["fallback_seed"], biome_index=2)
    assert run.ctx.biome_index == 2 and run.floor.biome == 2
    assert run.ctx.biome.id == "is"
    run2 = RunState(game)
    game.stack.switch(run2, seed=WORLD["fallback_seed"])
    assert run2.ctx.biome_index == 1 and run2.floor.biome == 1


def test_m7_5_gryla_death_goes_to_victory(run_game):
    from solhvorf.config import SILVER
    from solhvorf.states.victory import VictoryState
    run, boss = _gryla_fight(run_game)
    run.ctx.silver = 77
    log = _record(run_game, "run_ended")
    boss.skip_intro()
    _steps(run_game, 2)
    boss.die()
    assert boss.dead
    n = 0
    while not isinstance(run_game.stack.top, VictoryState) and n < 600:
        run_game.step_frame(FIXED_DT, [])
        n += 1
    top = run_game.stack.top
    assert isinstance(top, VictoryState)
    assert n * MS_PER_STEP >= GRYLA_CFG["death_ms"] * SLOWMO["boss_kill_scale"]
    assert top.summary["result"] == "victory"
    assert top.summary["seed"] == run.ctx.seed and top.summary["biome_index"] == 3
    _steps(run_game, 30)
    assert len(log) == 1
    data = log[0][1]
    assert data["result"] == "victory" and data["biome"] == 3
    assert data["silver"] == int(77 * SILVER["kept_on_victory"]) + 50 == 127
    assert data["time_s"] == top.summary["time_s"]


def test_m7_5_victory_texts_sky_and_draw(victory_game):
    from solhvorf import strings
    from solhvorf.config import COLORS
    from solhvorf.states.victory import SUNRISE_MS
    v = victory_game.stack.top
    assert v.title_text() == strings.VICTORY["title"] == "SÓLIN KEMUR UPP"
    assert v.cause_text() == strings.VICTORY["cause"] == "Grýla er fallin."
    assert v.silver_text() == "+181 silfur lagt inn"          # int(131 × 1.0) + 50
    assert v.seed_text() == "seed 42"
    assert dict(v.stat_rows())["Hæð"] == "3. hæð · Grýluhellir"
    surf = pygame.Surface(WINDOW)
    v.draw(surf, 0.5)
    assert tuple(surf.get_at((0, 0)))[:3] == _rgb(COLORS["bg"])
    assert tuple(surf.get_at((WINDOW[0] - 1, 0)))[:3] == _rgb(COLORS["bg"])
    for _ in range(300):
        victory_game.step_frame(FIXED_DT, [])
    assert v.elapsed_ms >= SUNRISE_MS
    v.draw(surf, 0.5)
    assert _near(surf.get_at((0, 0)), "#FFD166")
    assert _near(surf.get_at((WINDOW[0] - 1, 0)), "#FFD166")


def test_m7_5_victory_sky_after_exactly_4000_ms(victory_game):
    from solhvorf.config import COLORS
    v = victory_game.stack.top
    surf = pygame.Surface(WINDOW)
    _steps(victory_game, round(2000 / MS_PER_STEP))
    v.draw(surf, 0.5)
    mid = surf.get_at((0, 0))
    assert not _near(mid, COLORS["bg"]) and not _near(mid, "#FFD166")
    _steps(victory_game, round(2000 / MS_PER_STEP))
    v.draw(surf, 0.5)
    assert _near(surf.get_at((0, 0)), "#FFD166")


def test_m7_5_victory_sun_rises_above_mountain(victory_game):
    from solhvorf.states.victory import SUN_RADIUS, sun_center
    v = victory_game.stack.top
    x0, y0 = sun_center(0.0)
    x1, y1 = sun_center(1.0)
    assert y1 < y0
    sun = _rgb("#FFF1B8")
    surf = pygame.Surface(WINDOW)
    v.draw(surf, 0.5)
    assert tuple(surf.get_at((x0, y0 - SUN_RADIUS // 2)))[:3] != sun   # bak við fjallið
    _steps(victory_game, 240)
    v.draw(surf, 0.5)
    assert tuple(surf.get_at((x1, y1)))[:3] == sun                      # yfir fjallinu


def test_m7_5_victory_seed_and_silver_drawn(victory_game, monkeypatch):
    # v3 · V41 (X36): sólin ein á skjánum fyrstu 4 s; yfirlitið í hægri þriðjungi
    # (layout.VICTORY_SUMMARY). Teiknað eftir 7000 ms (allar raðir komnar, silfrið talið).
    import math
    from solhvorf.config import COLORS
    from solhvorf.states.victory import LAYOUT_VICTORY
    v = victory_game.stack.top
    spec = LAYOUT_VICTORY["silver"]
    assert spec["pos"] == (1053, 398)
    silver_rect = v._render_text(v.silver_text(), spec["size"],
                                 COLORS["focus"]).get_rect(center=spec["pos"])
    seed_box = [(x, y) for x in range(32, 140) for y in range(672, 689)]
    silver_box = [(x, y) for x in range(silver_rect.left, silver_rect.right)
                  for y in range(silver_rect.top, silver_rect.bottom)]
    # Við 0 ms er reitur silfurlínunnar tómur (aðeins himinn)
    sky = pygame.Surface(WINDOW)
    v.draw_background(sky)
    full = pygame.Surface(WINDOW)
    v.draw(full, 0.5)
    assert all(sky.get_at(p) == full.get_at(p) for p in silver_box)
    _steps(victory_game, int(math.ceil(7000 / MS_PER_STEP)))
    assert v.anim_ms >= 7000
    a = pygame.Surface(WINDOW)
    v.draw(a, 0.5)
    monkeypatch.setattr(v, "seed_text", lambda: "")
    monkeypatch.setattr(v, "silver_text", lambda: "")
    b = pygame.Surface(WINDOW)
    v.draw(b, 0.5)
    assert any(a.get_at(p) != b.get_at(p) for p in seed_box)
    assert any(a.get_at(p) != b.get_at(p) for p in silver_box)


def test_m7_5_victory_run_ended_once(game):
    from solhvorf.states.victory import VictoryState
    log = _record(game, "run_ended")
    v = VictoryState(game)
    game.stack.switch(v, summary=_victory_summary(silver=10))
    v.enter(summary=_victory_summary(silver=10))
    _steps(game, 5)
    assert len(log) == 1
    assert log[0][1] == {"result": "victory", "time_s": 125.0, "silver": 60, "biome": 3}


def test_m7_5_victory_enter_starts_run_on_floor_1(victory_game):
    from solhvorf.states.hub import HubState
    from solhvorf.states.run import RunState
    tap(victory_game, KEYS["confirm"][0])
    assert isinstance(victory_game.stack.top, HubState)        # M8-3: „Í baðstofuna“
    top = _hub_out(victory_game)
    assert isinstance(top, RunState) and len(victory_game.stack) == 1
    assert top.ctx.biome_index == 1
    assert 1 <= top.seed <= 2 ** 31 - 1


def test_m7_5_victory_d_and_enter_goes_to_menu(victory_game):
    from solhvorf.states.main_menu import MainMenuState
    tap(victory_game, KEYS["move_right"][0])
    tap(victory_game, KEYS["confirm"][0])
    assert isinstance(victory_game.stack.top, MainMenuState)


def test_m7_5_start_run_normal_and_smoke(game):
    from solhvorf.states.run import RunState
    game.start_run()
    top = game.stack.top
    assert isinstance(top, RunState) and top.ctx.biome_index == 1
    assert 1 <= top.seed <= 2 ** 31 - 1
    game.start_run()
    assert game.stack.top.ctx.biome_index == 1 and len(game.stack) == 1
    game.smoke = True
    floors = []
    for _ in range(4):
        game.start_run()
        top = game.stack.top
        assert top.seed == WORLD["fallback_seed"]
        floors.append(top.ctx.biome_index)
    assert floors == [1, 2, 3, 1]


def test_m7_5_menu_play_uses_open_hub(menu_game, monkeypatch):
    # M8-3: „Byrja“ fer í baðstofuna (game.open_hub); runið byrjar við dyrnar.
    calls = []
    monkeypatch.setattr(menu_game, "open_hub", lambda *a, **k: calls.append((a, k)))
    monkeypatch.setattr(menu_game, "start_run", lambda *a, **k: calls.append(("run", k)))
    tap(menu_game, KEYS["confirm"][0])
    assert calls == [((), {})]


def test_m7_5_game_over_hub_uses_open_hub(over_game, monkeypatch):
    calls = []
    monkeypatch.setattr(over_game, "open_hub", lambda *a, **k: calls.append((a, k)))
    monkeypatch.setattr(over_game, "start_run", lambda *a, **k: calls.append(("run", k)))
    tap(over_game, KEYS["confirm"][0])
    assert calls == [((), {})]


def test_m7_5_boss_bar_title_with_phase(run_game, monkeypatch):
    run = run_game.stack.top
    hud = run.hud
    bus = run_game.events
    bus.emit("boss_started", boss_id="natttroll", max_hp=900, thresholds=(450,))
    bus.flush()
    assert hud.boss_title() == "NÁTTTRÖLLIÐ · 1. fasi"
    bus.emit("boss_phase", boss_id="natttroll", phase=2)
    bus.flush()
    assert hud.boss_title() == "NÁTTTRÖLLIÐ · 2. fasi"
    bus.emit("boss_started", boss_id="gryla", max_hp=2200, thresholds=(1500, 700))
    bus.flush()
    assert hud.boss_title() == "GRÝLA · 1. fasi"
    bus.emit("boss_phase", boss_id="gryla", phase=3)
    bus.flush()
    assert hud.boss_title() == "GRÝLA · 3. fasi: Myrkrið"
    drawn = []
    orig = hud._blit_text

    def spy(surf, text, *a, **k):
        drawn.append(text)
        return orig(surf, text, *a, **k)

    monkeypatch.setattr(hud, "_blit_text", spy)
    _hud_surface(hud)
    assert "GRÝLA · 3. fasi: Myrkrið" in drawn
    bus.emit("boss_defeated", boss_id="gryla")
    bus.flush()
    assert hud.boss_title() is None


def test_m7_5_boss_room_color_is_heart():
    from solhvorf.config import COLORS
    from solhvorf.ui.layout import ROOM_COLORS
    assert ROOM_COLORS["boss"].upper() == COLORS["heart"].upper() == "#D8413A"
    assert COLORS["danger"].upper() not in {c.upper() for c in ROOM_COLORS.values()}


def test_m7_5_f5_uses_stairs_if_present(run_game, monkeypatch):
    from solhvorf import config
    from solhvorf.entities.props import Stairs
    run = run_game.stack.top
    monkeypatch.setattr(config, "DEBUG", True)
    stairs = Stairs(run.floor.start_room.center_px(), on_use=run.next_floor)
    run.props.append(stairs)
    run.entities.append(stairs)
    tap(run_game, "f5")
    assert run.ctx.biome_index == 2
    # Enginn stigi á nýju hæðinni: F5 færir aftur í næsta herbergi.
    start = run.floor.start_room
    rooms = sorted(run.floor.rooms, key=lambda r: r.index)
    expected = rooms[(rooms.index(start) + 1) % len(rooms)]
    run.player.iframes_ms = 1e9
    run.debug_skip_room()
    assert run.floor.room_at(run.player.pos) is expected and run.ctx.biome_index == 2


def test_m7_5_debug_skip_room_uses_stairs_after_boss(run_game):
    run = run_game.stack.top
    boss = _enter_hall(run_game, run, steps=2)
    boss.skip_intro()
    _steps(run_game, 2)
    boss.die()
    for _ in range(600):
        if _run_stairs(run):
            break
        run_game.step_frame(FIXED_DT, [])
    assert _run_stairs(run)
    while run_game.stack.top is not run:
        run_game.stack.pop()                       # rúnavalið lokað
    run.debug_skip_room()
    run_game.step_frame(FIXED_DT, [])
    assert run.ctx.biome_index == 2


@pytest.mark.slow
def test_m7_5_smoke_20000_covers_all_bosses_victory_and_death():
    # M8-4: smoke-stýringin tryggir þekjuna með gerð sinni (Boss-hamur í oddatöluruni,
    # könnunarhamur í sléttum), ekki með heppinni slóð botsins.
    from solhvorf.game import Game
    game = Game(headless=True)
    log = []
    emit = game.events.emit

    def rec(event, **data):
        log.append((event, data))
        return emit(event, **data)

    game.events.emit = rec
    assert game.run(smoke_steps=20000) == 0
    started = {d["boss_id"] for e, d in log if e == "boss_started"}
    assert {"natttroll", "jolakottur", "gryla"} <= started
    results = [d["result"] for e, d in log if e == "run_ended"]
    assert "victory" in results and "death" in results
    defeated = {d["boss_id"] for e, d in log if e == "boss_defeated"}
    assert {"natttroll", "jolakottur", "gryla"} <= defeated
    stats = game.smoke_stats
    assert stats["hub_visits"] >= 1
    assert any(e == "room_cleared" for e, _ in log) and stats["rooms_cleared"] >= 1
    assert stats["mode_runs"]["boss"] >= 1 and stats["mode_runs"]["explore"] >= 1
