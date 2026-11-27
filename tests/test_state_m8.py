"""M8 í leiknum: vistun, vopn, baðstofan og stillingar (úr test_state_stack.py)."""

import pytest

pytest.register_assert_rewrite("_state_helpers")

from _state_helpers import *  # noqa: E402,F401,F403


# ── M8-1: vistun og meta progression í Game og RunState ─────────
def test_m8_headless_game_is_memory_only(tmp_path, monkeypatch):
    from solhvorf.game import Game
    monkeypatch.chdir(tmp_path)
    game = Game(headless=True)
    assert game.saves.path is None
    assert game.save_data["version"] == EXPECTED["save_version"] and game.meta.silver == 0
    game.save()
    assert os.listdir(tmp_path) == []
    path = tmp_path / "s" / "save.json"
    game2 = Game(headless=True, save_path=path)
    assert path.exists()
    assert game2.saves.path == os.fspath(path)


def test_m8_death_deposits_silver_and_saves(tmp_path):
    path = tmp_path / "save.json"
    game = _m8_game(path)
    run = _m8_start(game)
    run.ctx.silver = 40
    _m8_die(game, run)
    assert game.meta.silver == 40
    assert _disk(path)["meta"]["silver"] == 40
    game2 = _m8_game(path)                      # endurræsing
    assert game2.meta.silver == 40


def test_m8_death_run_ended_biome_is_number(game):
    run = _m8_start(game)
    log = _record(game, "run_ended")
    _m8_die(game, run)
    assert len(log) == 1
    data = log[0][1]
    assert data["result"] == "death" and data["biome"] == 1
    assert isinstance(data["biome"], int) and 1 <= data["biome"] <= 3


def test_m8_victory_deposits_silver_plus_50(tmp_path):
    from solhvorf.states.victory import VictoryState
    path = tmp_path / "save.json"
    game = _m8_game(path, silver=5)
    game.stack.switch(VictoryState(game), summary=_victory_summary(silver=10))
    _steps(game, 3)
    assert game.meta.silver == 5 + int(10 * SILVER["kept_on_victory"]) + SILVER["victory_bonus"]
    assert game.meta.silver == 65
    assert _disk(path)["meta"]["silver"] == 65


def test_m8_main_menu_shows_meta_silver(game, monkeypatch):
    from solhvorf.states import main_menu
    from solhvorf.states.main_menu import MainMenuState
    shown = []
    real = main_menu.draw_text_spec

    def spy(surf, assets, text, spec, color):
        shown.append(text)
        return real(surf, assets, text, spec, color)

    monkeypatch.setattr(main_menu, "draw_text_spec", spy)
    game.meta.silver = 321
    game.stack.switch(MainMenuState(game))
    game.step_frame(FIXED_DT, [])
    assert "Silfur: 321" in shown


def test_m8_peysa_level_1_starts_with_7_hp():
    game = _m8_game(garments={"peysa": 1})
    run = _m8_start(game)
    assert run.player.max_hp == 7 and run.player.hp == 7


def test_m8_default_start_hp_is_6(game):
    run = _m8_start(game)
    assert run.player.max_hp == run.player.hp == PLAYER["max_hp"] == 6


def test_m8_sokkar_level_3_walk_speed():
    run = _m8_start(_m8_game(garments={"sokkar": 3}))
    assert run.player.walk_speed == pytest.approx(98.1)


def test_m8_hufa_level_3_drain_and_ur_on_top():
    run = _m8_start(_m8_game(garments={"hufa": 3}))
    lantern = run.player.lantern
    assert LAMP["drain_per_s"] * lantern.drain_mult == pytest.approx(0.34)
    lantern.oil = 50.0
    lantern.update(1.0)
    assert 50.0 - lantern.oil == pytest.approx(0.34)
    run.take_rune("ur")                         # flíkur fyrst, rúnir ofan á
    assert LAMP["drain_per_s"] * lantern.drain_mult == pytest.approx(0.272)


def test_m8_vettlingar_level_3_swing_13():
    game = _m8_game(garments={"vettlingar": 3})
    _m8_start(game)
    run, d = _draugur_ahead(game)
    target = _screen_of(run, d.pos)
    game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, target)])
    assert d.hp == 24 - 13                      # 12 × 1.12 = 13.44 → 13
    assert run.ctx.damage_dealt == 13


def test_m8_trefill_level_3_silver_pickup():
    run = _m8_start(_m8_game(garments={"trefill": 3}))
    before = run.ctx.silver
    run._on_pickup_taken(kind="silver", amount=10, pos=Vector2(run.player.pos))
    assert run.ctx.silver - before == 13


def test_m8_skor_level_3_dash_cooldown():
    run = _m8_start(_m8_game(garments={"skor": 3}))
    assert run.player.dash()
    assert run.player.dash_cooldown_ms == pytest.approx(765.0)


def test_m8_purchase_mid_run_does_not_change_run():
    game = _m8_game(silver=10000)
    run = _m8_start(game)
    for gid in ("sokkar", "peysa", "hufa", "vettlingar", "skor", "trefill"):
        while game.meta.buy_garment(gid):
            pass
    _steps(game, 2)
    assert run.player.walk_speed == pytest.approx(PLAYER["speed"])
    assert run.player.max_hp == 6
    assert run.stat("drain_mult", 1.0) == 1.0 and run.stat("damage_bonus", 0.0) == 0.0
    assert run.stat("silver_mult", 1.0) == 1.0 and run.stat("dash_cd_mult", 1.0) == 1.0
    run2 = _m8_start(game)                      # næsta run fær flíkurnar
    assert run2.player.max_hp == 8
    assert run2.player.walk_speed == pytest.approx(98.1)


def test_m8_purchase_saves(tmp_path):
    path = tmp_path / "save.json"
    game = _m8_game(path, silver=100)
    assert game.meta.buy_garment("vettlingar")
    game.events.flush()
    on_disk = _disk(path)
    assert on_disk["meta"]["silver"] == 60
    assert on_disk["meta"]["garments"]["vettlingar"] == 1


def test_m8_quit_mid_run_abandons_once_and_saves(tmp_path):
    path = tmp_path / "save.json"
    game = _m8_game(path)
    run = _m8_start(game)
    run.ctx.silver = 33
    log = _record(game, "run_ended")
    _steps(game, 2)
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.QUIT)])
    assert game.running is False
    game.close()                                # lok Game.run
    game.close()
    assert [d["result"] for _, d in log] == ["abandoned"]
    data = log[0][1]
    assert data["silver"] == int(33 * SILVER["kept_on_death"]) and data["biome"] == 1
    assert data["time_s"] == pytest.approx(run.ctx.time_s)
    assert game.meta.silver == 33
    assert _disk(path)["meta"]["silver"] == 33
    assert run.abandon() is False               # aldrei sent aftur


def test_m8_quit_with_overlay_on_run_abandons(game):
    from solhvorf.states.pause import PauseState
    run = _m8_start(game)
    run.ctx.silver = 7
    game.stack.push(PauseState(game))
    log = _record(game, "run_ended")
    game.close()
    assert [d["result"] for _, d in log] == ["abandoned"]
    assert game.meta.silver == 7


def test_m8_quit_after_death_does_not_resend(game):
    run = _m8_start(game)
    run.ctx.silver = 20
    log = _record(game, "run_ended")
    _m8_die(game, run)
    game.close()
    assert [d["result"] for _, d in log] == ["death"]
    assert run.abandon() is False
    assert game.meta.silver == 20


def test_m8_quit_while_dying_sends_death_not_abandon(game):
    # M8-3: leik lokað á dauðafade sendir "death" (ekki "abandoned") einu sinni.
    run = _m8_start(game)
    run.ctx.silver = 12
    log = _record(game, "run_ended")
    run.player.iframes_ms = 0
    run.player.take_damage(1000)
    _steps(game, 2)
    game.close()
    assert [d["result"] for _, d in log] == ["death"]
    assert game.meta.silver == 12


def test_m8_run_normal_mode_saves_on_quit(tmp_path, monkeypatch):
    path = tmp_path / "save.json"
    game = _m8_game(path)
    game.meta.silver = 9
    monkeypatch.setattr(pygame.event, "get", lambda *a, **k: [pygame.event.Event(pygame.QUIT)])
    assert game.run() == 0
    assert _disk(path)["meta"]["silver"] == 9


def test_m8_smoke_run_writes_nothing_by_default(tmp_path, monkeypatch):
    from solhvorf.game import Game
    monkeypatch.chdir(tmp_path)
    game = Game(headless=True)
    log = _record(game, "run_ended")
    assert game.run(smoke_steps=30) == 0
    assert os.listdir(tmp_path) == []
    assert [d["result"] for _, d in log][-1] == "abandoned"


def test_m8_selected_weapon_sets_ctx_weapon(tmp_path, monkeypatch):
    from solhvorf.combat import weapons
    game = _m8_game()
    assert _m8_start(game).ctx.weapon == "atgeir"
    # Sax kemur í M8-2: hér nægir að vopnið úr vistuninni rati í ctx.weapon.
    monkeypatch.setitem(weapons.WEAPON_CLASSES, "sax", weapons.Atgeir)
    path = tmp_path / "save.json"
    d = json.loads(json.dumps(game.save_data))
    d["meta"]["weapons_unlocked"] = ["atgeir", "sax"]
    d["meta"]["selected_weapon"] = "sax"
    path.write_text(json.dumps(d), encoding="utf-8")
    game2 = _m8_game(path)
    assert game2.meta.selected_weapon == "sax"
    assert _m8_start(game2).ctx.weapon == "sax"


def test_m8_boss_defeated_counted_in_meta(game):
    game.events.emit("boss_defeated", boss_id="natttroll", no_hit=False, oil_left=10.0)
    game.events.flush()
    assert game.save_data["meta"]["bosses_defeated"]["natttroll"] == 1
    assert game.meta.weapon_requirement_met("slongva")


def test_m8_intro_seen_saved_and_skippable_after_restart(tmp_path):
    path = tmp_path / "save.json"
    game = _m8_game(path)
    run = _m8_start(game)
    _enter_hall(game, run, steps=2)
    assert game.meta.intro_seen("natttroll")
    assert run._intro_skippable is False
    game.close()                                # leiknum lokað: abandoned og vistað
    assert _disk(path)["meta"]["intros_seen"] == ["natttroll"]
    game2 = _m8_game(path)
    assert game2.meta.intro_seen("natttroll")
    run2 = _m8_start(game2)
    boss = _enter_hall(game2, run2, steps=2)
    assert run2._intro_skippable is True
    assert boss.fsm.state == "intro"
    tap(game2, "space")
    _steps(game2, 2)
    assert boss.fsm.state != "intro"            # sleppt með Bili


# ── M8-2: vopnin þrjú í RunState ──────────────────
@pytest.mark.parametrize("wid,cls_name,cost", [("sax", "Sax", 6), ("slongva", "Slongva", 12),
                                               ("stafur", "Galdrastafur", 10)])
def test_m8_selected_weapon_equipped_hud_and_600_smoke_frames(wid, cls_name, cost):
    from solhvorf.smoke import SmokeBot
    game = _m8_weapon_game(wid)
    run = _m8_start(game)
    assert run.ctx.weapon == wid
    assert type(run.player.weapon).__name__ == cls_name
    assert run.player.weapon.weapon_id == wid
    _steps(game, 1)
    assert run.hud.weapon == wid
    assert run.hud.rmb_cost() == cost and run.hud.rmb_cost_text() == str(cost)
    ids = ["draugur", "draugur", "tilberi", "utilegumadur"]
    for i, pos in enumerate(_free_spots(run, 6)):
        run.spawn_enemy(ids[i % len(ids)], pos)
    bot = SmokeBot(WORLD["fallback_seed"])
    for i in range(600):
        game.step_frame(FIXED_DT, bot.events(i))
        if game.stack.top is not run:
            break
    game.stack.top.draw(game.screen, 0.5)


def test_m8_hud_slot_lmb_follows_weapon_interval():
    game = _m8_weapon_game("sax")
    run = _m8_start(game)
    _steps(game, 1)
    run.player.weapon.primary(pressed=True, held=False, dt=FIXED_DT)
    game.events.flush()
    assert run.hud.cooldown_fraction("lmb") == pytest.approx(1.0)
    assert run.hud.cooldowns["lmb"][1] == pytest.approx(240)


def test_m8_ljosor_lights_while_flying():
    game = _m8_weapon_game("stafur")
    run = _m8_start(game)
    _steps(game, 1)
    player = run.player
    d = _open_dir(run, 140)
    player.lantern.oil = 10.0
    player.aim = player.pos + d * 100
    assert player.weapon.secondary(pressed=True, dt=FIXED_DT)
    assert player.lantern.oil == pytest.approx(0.0)
    p = run.projectiles.active[-1]
    while p.alive and p.pos.distance_to(player.pos) < 80:
        _steps(game, 1)
    assert p.alive
    run._collect_lights()
    lights = [lt for lt in run.lightmap.lights if lt.kind == "projectile"]
    assert len(lights) == 1 and lights[0].radius == 30
    assert lights[0].color == (200, 220, 255)
    assert not run.lightmap.is_lit(p.pos, kinds=("lamp",))
    assert run.lightmap.is_lit(p.pos)
    n = 0
    while p.alive and n < 200:
        _steps(game, 1)
        n += 1
    assert not p.alive
    run._collect_lights()
    assert not [lt for lt in run.lightmap.lights if lt.kind == "projectile"]


def test_m8_glodarsteinn_blast_light_gone_after_1000_ms():
    game = _m8_weapon_game("slongva")
    run = _m8_start(game)
    _steps(game, 1)
    player = run.player
    player.lantern.oil = 50.0
    player.aim = player.pos + _open_dir(run, 60) * 100
    log = _record(game, "projectile_exploded")
    assert player.weapon.secondary(pressed=True, dt=FIXED_DT)
    n = 0
    while not log and n < 120:
        _steps(game, 1)
        n += 1
    assert len(log) == 1
    assert len(run.blasts) == 1
    pos = log[0][1]["pos"]
    run._collect_lights()
    lights = [lt for lt in run.lightmap.lights if lt.kind == "projectile"]
    assert len(lights) == 1 and lights[0].radius == 28
    assert lights[0].color == (255, 150, 90)
    assert run.lightmap.is_lit(pos, kinds=("projectile",))
    _steps(game, 30)                                # dofnar: helmingur eftir
    run._collect_lights()
    half = [lt for lt in run.lightmap.lights if lt.kind == "projectile"]
    assert len(half) == 1 and half[0].color[0] < 255
    _steps(game, 31)                                # > 1000 ms
    run._collect_lights()
    assert run.blasts == []
    assert not [lt for lt in run.lightmap.lights if lt.kind == "projectile"]


def test_m8_unknown_selected_weapon_gives_atgeir(monkeypatch):
    from solhvorf.combat.weapons import Atgeir
    game = _m8_game()
    monkeypatch.setattr(type(game.meta), "selected_weapon", property(lambda self: "boga"))
    run = _m8_start(game)
    assert isinstance(run.player.weapon, Atgeir)
    assert run.ctx.weapon == "atgeir"
    _steps(game, 2)
    assert run.hud.weapon == "atgeir"


def test_m8_smoke_weapon_cycles_between_runs(game):
    game.smoke = True
    weapons = []
    for _ in range(5):
        game.start_run()
        top = game.stack.top
        weapons.append(top.ctx.weapon)
        assert top.player.weapon.weapon_id == top.ctx.weapon
    assert weapons == ["atgeir", "sax", "slongva", "stafur", "atgeir"]


def test_m8_enter_weapon_overrides_saved_weapon():
    from solhvorf.combat.weapons import Sax
    from solhvorf.states.run import RunState
    game = _m8_game()
    assert game.meta.selected_weapon == "atgeir"
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"], weapon="sax")
    run = game.stack.top
    assert run.ctx.weapon == "sax" and isinstance(run.player.weapon, Sax)


def test_m8_normal_start_run_uses_saved_weapon():
    from solhvorf.combat.weapons import Galdrastafur
    game = _m8_weapon_game("stafur")
    for _ in range(2):
        game.start_run()
        run = game.stack.top
        assert run.ctx.weapon == "stafur" and isinstance(run.player.weapon, Galdrastafur)


def test_m8_smoke_report_counts_runs_per_weapon(game):
    game._track_smoke()
    game.smoke = True
    for _ in range(5):
        game.start_run()
        game.events.flush()
    lines = game.smoke_report_lines()
    from solhvorf import strings
    for wid, n in (("atgeir", 2), ("sax", 1), ("slongva", 1), ("stafur", 1)):
        assert strings.SMOKE_REPORT["weapon_runs"].format(weapon=wid, n=n) in lines


# ── M8-3: baðstofan (HubState), spjöldin, flæðið og ábendingar ──
def test_m8_3_menu_hub_door_and_esc(menu_game):
    from solhvorf.combat.weapons import Atgeir
    from solhvorf.states.hub import HubState
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.run import RunState
    tap(menu_game, "return")
    hub = menu_game.stack.top
    assert isinstance(hub, HubState) and len(menu_game.stack) == 1
    tap(menu_game, "escape")
    assert isinstance(menu_game.stack.top, MainMenuState)
    tap(menu_game, "return")
    run = _hub_out(menu_game)
    assert isinstance(run, RunState) and len(menu_game.stack) == 1
    assert run.ctx.biome_index == 1 and isinstance(run.player.weapon, Atgeir)
    assert run.ctx.weapon == menu_game.meta.selected_weapon == "atgeir"


def test_m8_3_hub_room_layout():
    from solhvorf.world.floor import T_DOOR
    game, hub = _hub_game()
    floor = hub.floor
    assert (floor.w, floor.h) == HUB["size_tiles"] == (20, 12)
    inner = {(x, y) for y in range(floor.h) for x in range(floor.w) if not floor.is_wall(x, y)}
    assert inner == {(x, y) for x in range(1, 19) for y in range(1, 11)}
    assert floor.tiles[1][10] == T_DOOR
    assert floor.tile_at(hub.player.pos) == HUB["player_spawn"] == (10, 9)
    assert hub.player.pos == _tile_center((10, 9))
    assert hub.amma.kind == "amma" and floor.tile_at(hub.amma.pos) == (4, 4)
    assert hub.chest.sprite == "kista" and floor.tile_at(hub.chest.pos) == (15, 4)
    assert floor.tile_at(hub.door.pos) == (10, 1)
    assert hub.hearth.lit and floor.tile_at(hub.hearth.pos) == (10, 6)
    assert hub.hearth.prompt_key is None                       # ekki hægt að slökkva né nota


def test_m8_3_hub_walls_hold_and_dash_works():
    game, hub = _hub_game()
    for key in ("w", "a", "s", "d"):
        _hold(game, key, 300)
        tap(game, "space")
        _steps(game, 20)
        tx, ty = hub.floor.tile_at(hub.player.pos)
        assert 1 <= tx <= 18 and 1 <= ty <= 10
    start = Vector2(hub.player.pos)
    _steps(game, 60)                                           # Dash cooldown búið
    game.step_frame(FIXED_DT, [kdown("w")])
    game.step_frame(FIXED_DT, [kdown("space")])
    assert hub.player.state == "dash"
    game.step_frame(FIXED_DT, [kup("space"), kup("w")])
    assert hub.player.pos != start


def test_m8_3_hub_oil_does_not_burn_no_flare_no_attack():
    game, hub = _hub_game()
    player = hub.player
    _steps(game, 600)                                          # 10 s
    assert player.lantern.oil == LAMP["start_oil"]
    log = _record(game, "flare_used", "attack_used")
    tap(game, "q")
    for button in (1, 3):
        pos = (700, 400)
        game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, button, pos)])
        game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONUP, button, pos)])
    _steps(game, 5)
    assert log == [] and player.weapon is None
    assert player.flare_cooldown_ms == 0 and player.state != "attack"
    assert player.lantern.oil == LAMP["start_oil"]


def test_m8_3_hub_prompts_within_22_px():
    from solhvorf import strings
    game, hub = _hub_game()
    r = HUB["interact_radius"]
    assert r == 22
    for prop, key in ((hub.amma, "amma"), (hub.chest, "weapon_chest"), (hub.door, "door")):
        _hub_at(hub, prop.pos + Vector2(r - 0.5, 0))
        assert hub.prompt_text() == strings.PROMPTS[key]
        _hub_at(hub, prop.pos + Vector2(0, r - 0.5))
        assert hub.prompt_text() == strings.PROMPTS[key]
        _hub_at(hub, prop.pos + Vector2(r + 0.5, 0))
        assert hub.prompt_text() is None
    assert strings.PROMPTS["amma"] == "[E] Tala við Ömmu"
    assert strings.PROMPTS["weapon_chest"] == "[E] Opna vopnakistuna"
    assert strings.PROMPTS["door"] == "[E] Út í nóttina"
    _hub_at(hub, hub.hearth.pos)
    assert hub.prompt_text() is None
    _hub_at(hub, _tile_center(HUB["player_spawn"]))
    assert hub.prompt_text() is None


def test_m8_3_amma_buy_saves_and_panel_controls(tmp_path):
    path = tmp_path / "save.json"
    game, hub = _hub_game(path, silver=100)
    meta = game.meta
    log = _record(game, "purchase")
    _hub_open(game, hub, hub.amma)
    assert hub.panel == "amma" and hub.focus == 0
    tap(game, "return")
    assert meta.silver == 60 and meta.garment_level("vettlingar") == 1
    assert [d for _, d in log] == [{"kind": "garment", "id": "vettlingar", "cost": 40}]
    on_disk = _disk(path)
    assert on_disk["meta"]["silver"] == 60 and on_disk["meta"]["garments"]["vettlingar"] == 1
    tap(game, "return")                                        # 90 > 60: ekkert
    assert meta.silver == 60 and meta.garment_level("vettlingar") == 1 and len(log) == 1
    tap(game, "s")
    assert hub.focus == 1
    # Meðan spjaldið er opið hreyfist Sunna ekki.
    start = Vector2(hub.player.pos)
    _hold(game, "d", 30)
    assert hub.player.pos == start and hub.panel == "amma"
    tap(game, "escape")
    assert hub.panel is None
    _hold(game, "d", 30)
    assert hub.player.pos != start


def test_m8_3_amma_mouse_hover_and_click_buy():
    from solhvorf.states.hub import amma_buy_rect, amma_row_rect
    game, hub = _hub_game(silver=100)
    _hub_open(game, hub, hub.amma)
    row = amma_row_rect(3)
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEMOTION, pos=(row.x + 30,
                                                                         row.centery),
                                                  rel=(0, 0), buttons=(0, 0, 0))])
    assert hub.focus == 3
    pos = (row.x + 30, row.centery)                            # utan hnappsins: ekkert keypt
    game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, pos)])
    game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONUP, 1, pos)])
    assert game.meta.silver == 100
    pos = amma_buy_rect(3).center
    game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, pos)])
    game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONUP, 1, pos)])
    assert game.meta.garment_level("sokkar") == 1 and game.meta.silver == 70


def test_m8_3_amma_peysa_full_after_two(monkeypatch):
    from solhvorf.states import hub as hub_mod
    game, hub = _hub_game(silver=1000)
    _hub_open(game, hub, hub.amma)
    tap(game, "w")                                             # efst → neðsta lína (Lopapeysa)
    assert hub.focus == 5
    tap(game, "return")
    tap(game, "return")
    assert game.meta.garment_level("peysa") == 2 == game.meta.garment_max("peysa")
    assert game.meta.silver == 1000 - 120 - 260
    drawn = []
    real = hub_mod.draw_text

    def spy(surf, assets, text, *a, **k):
        drawn.append(text)
        return real(surf, assets, text, *a, **k)

    monkeypatch.setattr(hub_mod, "draw_text", spy)
    hub.draw(game.screen, 1.0)
    assert "Fullt" in drawn and "Lopapeysa" in drawn and "+1 hámarkslíf á level" in drawn
    tap(game, "return")
    assert game.meta.silver == 620 and game.meta.garment_level("peysa") == 2


def test_m8_3_all_17_levels_cost_1710():
    total = sum(sum(cfg["costs"]) for cfg in GARMENTS.values())
    assert (total == EXPECTED["garment_cost"]
            and sum(len(cfg["costs"]) for cfg in GARMENTS.values()) == EXPECTED["garment_levels"])
    game, hub = _hub_game(silver=EXPECTED["garment_cost"])
    _hub_open(game, hub, hub.amma)
    for _ in range(6):
        for _ in range(3):
            tap(game, "return")
        tap(game, "s")
    meta = game.meta
    assert meta.silver == 0
    assert all(meta.garment_level(g) == meta.garment_max(g) for g in GARMENTS)


def test_m8_3_garments_apply_next_run_from_door():
    game, hub = _hub_game(silver=120)
    _hub_open(game, hub, hub.amma)
    tap(game, "w")
    tap(game, "return")
    assert game.meta.garment_level("peysa") == 1
    tap(game, "escape")
    run = _hub_out(game)
    assert run.player.max_hp == 7 and run.player.hp == 7


def test_m8_3_weapon_chest_buy_select_and_save(tmp_path):
    path = tmp_path / "save.json"
    game, hub = _hub_game(path, silver=1000)
    meta = game.meta
    _hub_open(game, hub, hub.chest)
    assert hub.panel == "weapons" and hub.row_count() == EXPECTED["weapons"]
    assert hub.weapon_status_text("atgeir")[0] == "Valið"
    assert hub.weapon_status_text("sax")[0] == "150"
    assert hub.weapon_status_text("slongva")[0] == "Nátttröllið sigrað einu sinni"
    assert hub.weapon_status_text("stafur")[0] == "Jólakötturinn sigraður einu sinni"
    tap(game, "s")
    tap(game, "s")
    assert hub.focus == 2
    tap(game, "return")                                        # skilyrðið ekki uppfyllt
    assert meta.silver == 1000 and not meta.weapon_unlocked("slongva")
    meta.boss_defeated("natttroll")
    assert hub.weapon_status_text("slongva")[0] == "250"
    tap(game, "return")
    assert meta.weapon_unlocked("slongva") and meta.selected_weapon == "slongva"
    assert meta.silver == 750
    assert hub.weapon_status_text("slongva")[0] == "Valið"
    assert hub.weapon_status_text("atgeir")[0] == "Velja"
    tap(game, "w")
    tap(game, "w")
    tap(game, "return")
    assert meta.selected_weapon == "atgeir"
    assert _disk(path)["meta"]["selected_weapon"] == "atgeir"
    tap(game, "s")
    tap(game, "s")
    tap(game, "return")
    assert _disk(path)["meta"]["selected_weapon"] == "slongva"
    assert "slongva" in _disk(path)["meta"]["weapons_unlocked"]
    tap(game, "escape")
    run = _hub_out(game)
    assert run.ctx.weapon == "slongva" and type(run.player.weapon).__name__ == "Slongva"


def test_m8_3_weapon_poor_price_is_dim():
    from solhvorf.config import UI
    game, hub = _hub_game(silver=100)
    assert hub.weapon_status_text("sax") == ("150", UI["text_dim"])
    game.meta.silver = 150
    assert hub.weapon_status_text("sax") == ("150", UI["text"])
    assert hub.weapon_status_text("atgeir") == ("Valið", COLORS["ok"])


def test_m8_3_pause_abandon_deposits_once_and_goes_to_hub(tmp_path):
    from solhvorf.states.hub import HubState
    path = tmp_path / "save.json"
    game = _m8_game(path)
    run = _m8_start(game)
    run.ctx.silver = 25
    log = _record(game, "run_ended")
    tap(game, "escape")
    tap(game, "s")
    tap(game, "s")                              # M8-4: Stillingar er virkur
    assert game.stack.top.buttons[2].focused
    tap(game, "return")
    assert isinstance(game.stack.top, HubState) and len(game.stack) == 1
    assert [d["result"] for _, d in log] == ["abandoned"]
    assert game.meta.silver == 25 and _disk(path)["meta"]["silver"] == 25
    _steps(game, 3)
    game.close()
    assert len(log) == 1 and game.meta.silver == 25


def test_m8_3_pause_main_menu_deposits():
    from solhvorf.states.main_menu import MainMenuState
    game = _m8_game()
    run = _m8_start(game)
    run.ctx.silver = 9
    log = _record(game, "run_ended")
    tap(game, "escape")
    tap(game, "s")
    tap(game, "s")
    tap(game, "s")                              # M8-4: Stillingar er virkur
    assert game.stack.top.buttons[3].focused
    tap(game, "return")
    assert isinstance(game.stack.top, MainMenuState)
    assert [d["result"] for _, d in log] == ["abandoned"] and game.meta.silver == 9


def test_m8_3_game_over_and_victory_go_to_hub():
    from solhvorf.states.hub import HubState
    from solhvorf.states.victory import VictoryState
    game = _m8_game()
    run = _m8_start(game)
    _m8_die(game, run)
    tap(game, "return")
    assert isinstance(game.stack.top, HubState)
    game.stack.switch(VictoryState(game), summary=_victory_summary())
    _steps(game, 2)
    tap(game, "return")
    assert isinstance(game.stack.top, HubState)


def test_m8_3_close_on_death_fade_sends_death_once(tmp_path):
    path = tmp_path / "save.json"
    game = _m8_game(path)
    run = _m8_start(game)
    run.ctx.silver = 31
    log = _record(game, "run_ended")
    run.player.iframes_ms = 0
    run.player.take_damage(1000)
    _steps(game, 10)
    assert run._death_ms is not None and game.stack.top is run
    game.close()
    game.close()
    assert [d["result"] for _, d in log] == ["death"]
    assert log[0][1]["silver"] == 31 and log[0][1]["biome"] == 1
    assert game.meta.silver == 31 and _disk(path)["meta"]["silver"] == 31
    assert run.end_on_close() is False


def test_m8_3_hub_draws_panels_and_focus_row():
    from solhvorf.states.hub import amma_row_rect, weapon_row_rect
    for silver in (0, 5000):
        game, hub = _hub_game(silver=silver)
        _steps(game, 5)
        hub.draw(game.screen, 0.5)
        _hub_open(game, hub, hub.amma)
        tap(game, "s")
        for _ in range(3):
            game.step_frame(FIXED_DT, [])
        r = amma_row_rect(hub.focus)
        assert tuple(game.screen.get_at((r.x, r.centery)))[:3] == _rgb(COLORS["focus"])
        assert tuple(game.screen.get_at((r.right - 1, r.y + 5)))[:3] == _rgb(COLORS["focus"])
        tap(game, "escape")
        if silver:
            game.meta.boss_defeated("natttroll")
            game.meta.buy_weapon("sax")
        _hub_open(game, hub, hub.chest)
        tap(game, "s")
        tap(game, "s")
        for _ in range(3):
            game.step_frame(FIXED_DT, [])
        r = weapon_row_rect(hub.focus)
        assert tuple(game.screen.get_at((r.x, r.centery)))[:3] == _rgb(COLORS["focus"])
        tap(game, "escape")
        _steps(game, 3)


def test_m8_3_hints_first_run_once():
    from solhvorf import strings
    game = _m8_game()
    run = _m8_start(game)
    meta = game.meta
    hud = run.hud
    assert hud.hint_text == strings.HINTS["move"] == "WASD: hreyfa"
    assert meta.hint_seen("move")
    _steps(game, int(TIMING["hint_ms"] / (FIXED_DT * 1000)) + 1)
    assert hud.hint_text != "WASD: hreyfa"
    # „Bil: Dash“ eftir 100 px göngu samtals.
    run.player.iframes_ms = 1e9
    _walk_until(game, run, 50)
    assert 50 <= run._walked_px < 100 and not meta.hint_seen("dash")
    _walk_until(game, run, 100)
    assert run._walked_px >= 100 and meta.hint_seen("dash")
    assert strings.HINTS["dash"] in [hud.hint_text] + hud.hint_queue
    # „LMB: árás“ þegar fyrsti bardaginn hefst (hurðir læsast).
    room = next(r for r in run.floor.rooms if r.type == "combat")
    _enter(run, room)
    n = 0
    while not run.director.active and n < 60:
        game.step_frame(FIXED_DT, [])
        n += 1
    assert run.director.active and meta.hint_seen("attack")
    assert strings.HINTS["attack"] in [hud.hint_text] + hud.hint_queue
    # Næsta run á sama game: engin ábending endurtekin.
    seen = list(game.save_data["meta"]["hints_seen"])
    assert {"move", "dash", "attack"} <= set(seen)
    game.start_run()
    run2 = game.stack.top
    assert run2.hud.hint_text is None and run2.hud.hint_queue == []
    assert game.save_data["meta"]["hints_seen"] == seen


def test_m8_3_hint_texts_and_queue(game):
    from solhvorf import strings
    from solhvorf.ui.hud import HUD
    assert strings.HINTS["brazier"].format(cost=LAMP["brazier_cost"]) == "E: kveikja (10 lýsi)"
    assert strings.HINTS["flare"].format(cost=25) == "Q: Blossi (25 lýsi)"
    assert strings.HINTS["barrel"] == "E: taka lýsi" and strings.HINTS["attack"] == "LMB: árás"
    assert strings.HINTS["move"] == "WASD: hreyfa" and strings.HINTS["dash"] == "Bil: Dash"
    hud = HUD(game.assets, None, None)
    hud.hint("a")
    hud.hint("b")
    assert hud.hint_text == "a"
    for _ in range(240):
        hud.update(FIXED_DT)
    assert hud.hint_text == "b"
    for _ in range(240):
        hud.update(FIXED_DT)
    assert hud.hint_text is None


def test_m8_3_hint_drawn_at_640_530(game, monkeypatch):
    from solhvorf.ui.hud import HUD
    hud = HUD(game.assets, None, None)
    drawn = []
    real = hud._blit_text

    def spy(surf, text, pos, size, color, *a, **k):
        drawn.append((text, pos, size, color))
        return real(surf, text, pos, size, color, *a, **k)

    monkeypatch.setattr(hud, "_blit_text", spy)
    hud.hint("WASD: hreyfa")
    _hud_surface(hud)
    assert ("WASD: hreyfa", (640, 530), 24, COLORS["focus"]) in drawn


def test_m8_3_barrel_and_brazier_hints_within_60_px():
    from solhvorf import strings
    game = _m8_game()
    run = _m8_start(game)
    meta = game.meta
    run.player.iframes_ms = 1e9
    barrel = run.barrels[0]
    _place(run, barrel.pos + Vector2(80, 0))
    run._update_hints()
    assert not meta.hint_seen("barrel")
    _place(run, barrel.pos + Vector2(59, 0))
    run._update_hints()
    assert meta.hint_seen("barrel")
    unlit = [b for b in run.braziers if not b.lit]
    assert unlit
    _place(run, unlit[0].pos + Vector2(0, 59))
    run._update_hints()
    assert meta.hint_seen("brazier")
    assert strings.HINTS["brazier"].format(cost=10) in run.hud.hint_queue + [run.hud.hint_text]


@pytest.mark.slow
def test_m8_3_smoke_passes_through_hub():
    from solhvorf import strings
    from solhvorf.game import Game
    from solhvorf.states import hub as hub_mod
    game = Game(headless=True)
    order = []
    real_enter = hub_mod.HubState.enter

    def enter(self, **kw):
        order.append("hub")
        return real_enter(self, **kw)

    hub_mod.HubState.enter = enter
    try:
        game.events.subscribe("run_started", lambda **_: order.append("run"))
        assert game.run(smoke_steps=9000) == 0
    finally:
        hub_mod.HubState.enter = real_enter
    assert "hub" in order
    assert "run" in order[order.index("hub"):]
    assert game.smoke_stats["hub_visits"] >= 1
    line = strings.SMOKE_REPORT["hub_visits"].format(n=game.smoke_stats["hub_visits"])
    assert line in game.smoke_report_lines()


# ── M8-4: Stillingar (SettingsState, Slider, Toggle) ─────────────

def test_m8_4_slider_adjust_clamp_and_set_from_x():
    from solhvorf.ui.widgets import Slider
    s = Slider((252, 154, 776, 40), "Heild", value=80)
    s.adjust(+1)
    assert s.value == 85
    s.adjust(-1)
    s.adjust(-1)
    assert s.value == 75
    s.set(250)
    assert s.value == 100
    s.adjust(+1)
    assert s.value == 100
    s.set(-3)
    assert s.value == 0
    s.adjust(-1)
    assert s.value == 0
    track = s.track_rect()
    assert track.width > 0 and s.rect.contains(track)
    s.set_from_x(track.left)
    assert s.value == 0
    s.set_from_x(track.right - 1)
    assert s.value == 100
    s.set_from_x(track.right + 50)
    assert s.value == 100
    s.set_from_x(track.left - 50)
    assert s.value == 0
    s.set_from_x(track.centerx)
    assert abs(s.value - 50) <= 1


def test_m8_4_toggle_toggles():
    from solhvorf.ui.widgets import Toggle
    t = Toggle((0, 0, 776, 40), "FPS")
    assert t.value is False
    assert t.toggle() is True and t.value is True
    t.toggle()
    assert t.value is False


def test_m8_4_main_menu_opens_settings_overlay_and_esc_closes():
    from solhvorf.states.main_menu import MainMenuState
    game, settings = _m84_menu_settings()
    menu = game.stack.states[0]
    assert isinstance(menu, MainMenuState)
    assert [b.enabled for b in menu.buttons] == [True] * EXPECTED["menu_buttons"]   # M9-2
    assert len(game.stack) == 2 and settings.is_overlay
    _steps(game, 3)
    tap(game, "escape")
    assert len(game.stack) == 1 and game.stack.top is menu


def test_m8_4_pause_opens_settings_and_esc_closes_only_settings(run_game):
    from solhvorf.states.pause import PauseState
    run = run_game.stack.top
    tap(run_game, "escape")
    pause = run_game.stack.top
    tap(run_game, "s")
    assert pause.buttons[1].focused and pause.buttons[1].enabled
    tap(run_game, "return")
    assert len(run_game.stack) == 3
    assert run_game.stack.states[1] is pause and run_game.stack.states[0] is run
    t = run.time_s
    _steps(run_game, 20)
    assert run.time_s == t
    tap(run_game, "escape")
    assert len(run_game.stack) == 2 and isinstance(run_game.stack.top, PauseState)
    assert run.time_s == t


def test_m8_4_nine_rows_in_order_with_saved_values():
    from solhvorf.states.settings import row_rect
    from solhvorf.ui.widgets import Slider, Toggle
    game, settings = _m84_menu_settings()
    assert settings.keys == M84_KEYS
    kinds = [type(w) for w in settings.widgets]
    assert kinds == [Slider, Slider, Slider, Toggle, Toggle, Toggle, Toggle, Toggle, Slider]
    values = [w.value for w in settings.widgets]
    assert values == [80, 100, 60, False, False, True, True, False, 100]
    labels = [w.label for w in settings.widgets]
    assert labels == ["Heild", "Hljóðbrellur", "Tónlist", "Hljóð af", "Fullscreen", "VSync",
                      "Damage numbers", "FPS", "Screen shake"]
    lst = pygame.Rect(240, 150, 800, 414)
    for i in range(EXPECTED["settings"]):
        r = row_rect(i)
        assert r.size == (776, 40) and r.x == 252 and lst.contains(r)
        if i:
            assert r.y - row_rect(i - 1).y == 46
    assert settings.widgets[0].focused


def test_m8_4_d_on_master_volume_saves_immediately(tmp_path):
    path = tmp_path / "save.json"
    game, settings = _m84_menu_settings(path)
    tap(game, "d")
    assert abs(game.settings["master_volume"] - 0.85) < 1e-9
    assert abs(_disk(path)["settings"]["master_volume"] - 0.85) < 1e-9   # áður en lokað er
    tap(game, "a")
    tap(game, "a")
    assert abs(_disk(path)["settings"]["master_volume"] - 0.75) < 1e-9
    for _ in range(25):
        tap(game, "a")
    assert game.settings["master_volume"] == 0.0
    for _ in range(25):
        tap(game, "d")
    assert game.settings["master_volume"] == 1.0
    assert _disk(path)["settings"]["master_volume"] == 1.0


def test_m8_4_enter_on_fps_shows_fps_and_f3_toggles_setting(tmp_path):
    path = tmp_path / "save.json"
    game, settings = _m84_menu_settings(path)
    _m84_focus(game, settings, "show_fps")
    tap(game, "return")
    assert game.show_fps is True and game.settings["show_fps"] is True
    assert _disk(path)["settings"]["show_fps"] is True
    assert settings.widgets[7].value is True
    tap(game, "f3")
    assert game.show_fps is False and game.settings["show_fps"] is False
    assert _disk(path)["settings"]["show_fps"] is False
    game.step_frame(FIXED_DT, [])
    assert settings.widgets[7].value is False       # línan fylgir F3


def test_m8_4_screen_shake_zero_stops_camera_shake(run_game):
    run = run_game.stack.top
    settings = _m84_pause_settings(run_game)
    _m84_focus(run_game, settings, "screen_shake")
    for _ in range(20):
        tap(run_game, "a")
    assert run_game.settings["screen_shake"] == 0.0
    assert run.camera.shake_scale == 0.0
    run.camera.trauma = 1.0
    base = run.camera.offset()
    for _ in range(5):
        run.camera.time += 0.037
        assert run.camera.offset() == base
    for _ in range(20):
        tap(run_game, "d")
    assert run.camera.shake_scale == 1.0
    offsets = set()
    for _ in range(8):
        run.camera.time += 0.037
        offsets.add(run.camera.offset())
    assert len(offsets) > 1


def test_m8_4_screen_shake_applies_to_new_run_and_hub():
    from solhvorf.states.hub import HubState
    game = _m8_game()
    game.settings["screen_shake"] = 0.25
    run = _m8_start(game)
    assert run.camera.shake_scale == 0.25
    game.open_hub()
    hub = game.stack.top
    assert isinstance(hub, HubState) and hub.camera.shake_scale == 0.25
    game.settings["screen_shake"] = 0.5
    game.apply_settings()
    assert hub.camera.shake_scale == 0.5


def test_m8_4_damage_numbers_setting():
    game = _m8_game()
    run = _m8_start(game)
    pos = run.player.pos + Vector2(30, 0)
    game.settings["damage_numbers"] = False
    game.apply_settings()
    n = run.damage_numbers.count
    run._on_damage_dealt(5, pos=pos)
    assert run.damage_numbers.count == n
    game.settings["damage_numbers"] = True
    game.apply_settings()
    run._on_damage_dealt(5, pos=pos)
    assert run.damage_numbers.count == n + 1


def test_m8_4_mute_toggles_everywhere_and_emits(tmp_path):
    from solhvorf.states.main_menu import MainMenuState
    path = tmp_path / "save.json"
    game = _m8_game(path)
    log = _record(game, "settings_changed")
    game.stack.switch(MainMenuState(game))
    tap(game, "m")
    assert game.settings["muted"] is True and _disk(path)["settings"]["muted"] is True
    assert log[-1][1]["settings"]["muted"] is True
    assert isinstance(game.stack.top, MainMenuState) and len(game.stack) == 1
    _m8_start(game)
    tap(game, "m")
    assert game.settings["muted"] is False and _disk(path)["settings"]["muted"] is False
    assert log[-1][1]["settings"]["muted"] is False
    # „Hljóð af“ í stillingunum
    game.stack.switch(MainMenuState(game))
    for _ in range(3):                 # M9-2: Stillingar eru 4. hnappurinn
        tap(game, "s")
    tap(game, "return")
    settings = game.stack.top
    _m84_focus(game, settings, "muted")
    tap(game, "d")
    assert game.settings["muted"] is True and _disk(path)["settings"]["muted"] is True
    assert log[-1][1]["settings"]["muted"] is True
    tap(game, "m")                                   # M víxlar líka inni í stillingunum
    game.step_frame(FIXED_DT, [])
    assert game.settings["muted"] is False and settings.widgets[3].value is False


def test_m8_4_f11_and_fullscreen_row_headless(tmp_path):
    path = tmp_path / "save.json"
    game, settings = _m84_menu_settings(path)
    size = game.screen.get_size()
    tap(game, "f11")
    assert game.settings["fullscreen"] is True and _disk(path)["settings"]["fullscreen"] is True
    _m84_focus(game, settings, "fullscreen")
    tap(game, "return")
    assert game.settings["fullscreen"] is False
    assert _disk(path)["settings"]["fullscreen"] is False
    assert game.screen.get_size() == size


def test_m8_4_vsync_row_headless(tmp_path):
    path = tmp_path / "save.json"
    game, settings = _m84_menu_settings(path)
    screen = game.screen
    _m84_focus(game, settings, "vsync")
    tap(game, "d")
    assert game.settings["vsync"] is False and _disk(path)["settings"]["vsync"] is False
    tap(game, "a")
    assert game.settings["vsync"] is True and _disk(path)["settings"]["vsync"] is True
    assert game.screen is screen and game.screen.get_size() == WINDOW
    _steps(game, 2)


def test_m8_4_settings_persist_between_games(tmp_path):
    from solhvorf.game import Game
    path = tmp_path / "save.json"
    game, settings = _m84_menu_settings(path)
    tap(game, "d")
    _m84_focus(game, settings, "show_fps")
    tap(game, "return")
    tap(game, "escape")
    game.close()
    game2 = Game(headless=True, save_path=path)
    assert abs(game2.settings["master_volume"] - 0.85) < 1e-9
    assert game2.settings["show_fps"] is True and game2.show_fps is True


def test_m8_4_mouse_toggle_slider_and_hover_focus():
    game, settings = _m84_menu_settings()
    w = settings.widgets
    _m84_motion(game, w[2].rect.center)
    assert settings.focus == 2 and w[2].focused
    assert sum(x.focused for x in w) == 1
    _m84_click(game, w[7].switch_rect().center)
    assert game.settings["show_fps"] is True and game.show_fps is True
    _m84_click(game, w[7].rect.center)
    assert game.settings["show_fps"] is False
    _m84_click(game, w[0].track_rect().center)
    assert abs(w[0].value - 50) <= 3
    assert abs(game.settings["master_volume"] - w[0].value / 100) < 1e-9
    # Dráttur eftir brautinni
    track = w[1].track_rect()
    start = (track.left + 5, track.centery)
    _m84_motion(game, start)
    _m84_down(game, start)
    _m84_motion(game, (track.right - 1, track.centery))
    assert w[1].value == 100 and game.settings["sfx_volume"] == 1.0
    _m84_motion(game, (track.left, track.centery))
    assert w[1].value == 0 and game.settings["sfx_volume"] == 0.0
    _m84_up(game, (track.left, track.centery))
    _m84_motion(game, (track.centerx, track.centery))
    assert game.settings["sfx_volume"] == 0.0        # ekki lengur dregið


def test_m8_4_draw_from_menu_and_pause_with_focus_border(run_game):
    game, settings = _m84_menu_settings()
    _steps(game, 4)
    focus = pygame.Color(UI["focus"])[:3]
    r0, r1 = settings.widgets[0].rect, settings.widgets[1].rect
    assert tuple(game.screen.get_at((r0.left, r0.centery)))[:3] == focus
    assert tuple(game.screen.get_at((r1.left, r1.centery)))[:3] != focus
    s2 = _m84_pause_settings(run_game)
    tap(run_game, "s")
    tap(run_game, "s")
    _steps(run_game, 4)
    r = s2.widgets[2].rect
    assert tuple(run_game.screen.get_at((r.left, r.centery)))[:3] == focus
    assert tuple(run_game.screen.get_at((r.right - 1, r.top)))[:3] == focus


@pytest.mark.slow
def test_m8_4_smoke_3000_returns_zero():
    from solhvorf.game import Game
    assert Game(headless=True).run(smoke_steps=3000) == 0


# ── M8-4 (leiðrétting 1): smoke-stýringin (Game.smoke_tick) ──────

def test_m8_4_smoke_tick_from_menu_with_settings_starts_run():
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.run import RunState
    from solhvorf.states.settings import SettingsState
    game = _m8_game()
    game.smoke = True
    game._track_smoke()
    game.stack.switch(MainMenuState(game))
    game.stack.push(SettingsState(game))
    assert game.smoke_tick() == "new_run"
    assert len(game.stack) == 1 and isinstance(game.stack.top, RunState)
    assert game.smoke_runs == 1 and game.smoke_mode() == "boss"
    assert game.stack.top.ctx.biome_index == 1


def test_m8_4_smoke_tick_leaves_pause_once_then_closes_it():
    from solhvorf.states.pause import PauseState
    game = _m8_game()
    game.smoke = True
    game._track_smoke()
    game.start_run()
    run = game.stack.top
    tap(game, "escape")
    pause = game.stack.top
    assert isinstance(pause, PauseState)
    assert game.smoke_tick() == "wait_overlay"
    assert game.stack.top is pause and len(game.stack) == 2
    assert game.smoke_tick() == "hall"              # run 1: Boss-hamur
    assert game.stack.top is run and len(game.stack) == 1


def test_m8_4_smoke_modes_and_boss_steps():
    from solhvorf.states.rune_choice import RuneChoiceState
    game = _m8_game()
    game.smoke = True
    game._track_smoke()
    assert [game.smoke_mode(n) for n in (1, 2, 3, 4)] == ["boss", "explore", "boss", "explore"]
    game.start_run()
    run = game.stack.top
    assert game.smoke_tick() == "hall"
    _steps(game, 3)
    assert run.ctx.boss_fight and run.boss is not None
    assert game.smoke_tick() == "kill"
    n = 0
    while not isinstance(game.stack.top, RuneChoiceState) and n < 2000:
        game.step_frame(FIXED_DT, [])
        n += 1
    assert isinstance(game.stack.top, RuneChoiceState)
    assert game.smoke_tick() == "wait_overlay"
    assert game.smoke_tick() == "stairs"            # rúnavalinu lokað og haldið áfram
    _steps(game, 2)
    assert run.ctx.biome_index == 2
    assert game.smoke_stats["mode_runs"] == {"boss": 1, "explore": 0}
    lines = game.smoke_report_lines()
    from solhvorf import strings
    assert strings.SMOKE_REPORT["mode_runs"]["boss"].format(n=1) in lines
    assert strings.SMOKE_REPORT["mode_runs"]["explore"].format(n=0) in lines
    game.start_run()
    assert game.smoke_mode() == "explore"
    assert game.smoke_tick() == "skip_room"
