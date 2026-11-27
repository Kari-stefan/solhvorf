"""V02 · Varðhundurinn (world/watchdog.py): bardagi sem getur ekki klárast kostar mest 40 s.

Prófað á alvöru hæð (fallback_seed) með raunverulegu leiðinni inn í bardagaherbergi
(`scenes.base.begin_fight`). Verur sem eiga að vera „fastar“ eru frystar
(`update` gerir ekkert), svo engin framvinda verði; öryggisnet V01 (`run.confinement`,
eftir samsetningu) er gert óvirkt í prófunum sem setja veru utan herbergis, því hér
er það varðhundurinn sem er prófaður.
"""

import os
import re

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import config, strings
from solhvorf.config import COLORS, FIXED_DT, TILE
from solhvorf.entities.pickup import Pickup
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import (add_enemy, begin_fight, boss_hall, new_run, protect,
                                  room_of, veteran)
from solhvorf.states.pause import PauseState
from solhvorf.ui.minimap import Minimap
from solhvorf.world import watchdog as wd

WD = config.WATCHDOG
STEPS_PER_S = round(1.0 / FIXED_DT)
BANNER = "Eitthvað flýr út í myrkrið."
LOG_RE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d (\w+) (\w+) biome=(\w+) seed=(\d+)$")


# ── Hjálparföll ───────────────────────────────────
def _tick(game, seconds):
    """Leiktími án teikningar: inntak og efsta state uppfærð (eins og Game._advance)."""
    for _ in range(int(round(seconds * STEPS_PER_S))):
        game.input.update(FIXED_DT)
        game.stack.update(FIXED_DT)


def _record(game, *names):
    log = {n: [] for n in names}
    for n in names:
        game.events.subscribe(n, lambda _n=n, **d: log[_n].append(d))
    return log


def _outside_pos(run, room):
    """Gólf-tile utan allra herbergja (gangur), næst miðju herbergisins."""
    floor = run.floor
    cx, cy = room.center_px()
    best = None
    for ty in range(floor.h):
        for tx in range(floor.w):
            if not floor.is_floor_tile(tx, ty) or floor.is_wall(tx, ty):
                continue
            p = ((tx + 0.5) * TILE, (ty + 0.5) * TILE)
            if floor.room_at(p) is not None:
                continue
            d = (p[0] - cx) ** 2 + (p[1] - cy) ** 2
            if best is None or d < best[0]:
                best = (d, p)
    return Vector2(best[1])


def _freeze(monkeypatch, enemy):
    monkeypatch.setattr(enemy, "update", lambda dt: None)


def _no_net(monkeypatch, run):
    net = getattr(run, "confinement", None)     # V01 (eftir samsetningu)
    if net is not None:
        monkeypatch.setattr(net, "update", lambda dt: None)
        # Flutningur V01 við 20 s líka: annars væri veran komin inn í herbergið við 40 s.
        monkeypatch.setattr(run.watchdog, "relocate", None)


def _stuck_fight(monkeypatch, game=None, outside=1, inside=0):
    """Bardagi í fyrsta bardagaherbergi 1. hæðar: `outside` frystar verur á gangi og
    `inside` frystar verur í herberginu (fjarri Sunnu). Skilar (game, run, room, director,
    verur)."""
    game = game or _new_game()
    veteran(game)
    run = new_run(game)
    _no_net(monkeypatch, run)
    room = room_of(run, "combat")
    director = begin_fight(game, run, room)
    assert director.active and director.room is room
    enemies = []
    for _ in range(outside):
        e = add_enemy(run, "draugur", _outside_pos(run, room), director=director)
        assert run.floor.room_at(e.pos) is None
        enemies.append(e)
    for i in range(inside):
        corner = (room.x * TILE + 3 * TILE + i * TILE, room.y * TILE + 3 * TILE)
        e = add_enemy(run, "draugur", corner, room=room, director=director)
        assert run.floor.room_at(e.pos) is room
        assert (e.pos - run.player.pos).length() >= 48
        enemies.append(e)
    for e in enemies:
        _freeze(monkeypatch, e)
    return game, run, room, director, enemies


# ── Bardagaherbergi ───────────────────────────────
def test_config_numbers():
    assert WD == {"check_ms": 1000, "warn_s": 20, "resolve_s": 40, "boss_lost_s": 15,
                  "boss_margin_px": 16}
    assert strings.BANNERS["watchdog"] == BANNER


def test_warn_at_20s_resolve_at_40s(monkeypatch):
    game, run, room, director, (enemy,) = _stuck_fight(monkeypatch)
    calls = []
    run.watchdog.relocate = lambda e: calls.append(e) or False
    log = _record(game, "watchdog", "room_cleared", "enemy_killed")
    minimap = run.hud.minimap
    _tick(game, WD["warn_s"] - 0.5)
    assert log["watchdog"] == [] and calls == [] and minimap.marks == []
    _tick(game, 1.0)
    assert calls == [enemy]                         # kallað við 20 s á veru utan herbergis
    assert [d["kind"] for d in log["watchdog"]] == ["warn"]
    w = log["watchdog"][0]
    assert w["enemy_id"] == "draugur" and w["biome"] == run.ctx.biome.id
    assert w["seed"] == run.ctx.seed
    assert minimap.marks == [(enemy.pos.x, enemy.pos.y)]
    assert enemy.alive and director.active
    _tick(game, WD["resolve_s"] - WD["warn_s"] - 1.0)
    assert len(log["watchdog"]) == 1 and enemy.alive
    _tick(game, 1.0)
    assert [d["kind"] for d in log["watchdog"]] == ["warn", "resolve"]
    assert not enemy.alive                          # horfin
    assert not director.active
    assert [d["index"] for d in log["room_cleared"]] == [room.index]
    assert log["enemy_killed"] == []
    assert run.hud.banner_text == BANNER
    assert minimap.marks == []                      # merkin hverfa þegar bardaganum lýkur
    assert run.watchdog.interventions == 2


def test_marks_drawn_on_small_map_only_inside_frame(monkeypatch):
    game, run, room, director, (enemy,) = _stuck_fight(monkeypatch)
    _tick(game, WD["warn_s"] + 0.5)
    minimap = run.hud.minimap
    assert minimap.marks
    surf = pygame.Surface((1280, 720))
    surf.fill((0, 0, 0))
    minimap.draw_small(surf, run.floor, run.player.pos)
    rect = Minimap.small_rect()
    vx, vy = Minimap.small_view_offset(run.floor, run.player.pos)
    from solhvorf.ui.layout import MINIMAP_SCALE
    x = rect.x - vx + int(enemy.pos.x / TILE * MINIMAP_SCALE)
    y = rect.y - vy + int(enemy.pos.y / TILE * MINIMAP_SCALE)
    danger = pygame.Color(COLORS["danger"])
    assert rect.inflate(-4, -4).collidepoint(x, y)      # veran er rétt hjá herberginu
    assert surf.get_at((x, y))[:3] == danger[:3]
    assert surf.get_at((x - 1, y - 1))[:3] == danger[:3]   # 2 × 2 px
    assert surf.get_at((x + 1, y + 1))[:3] != danger[:3]
    # Merki langt utan sýnar teiknast ekki utan ramma kortsins
    surf2 = pygame.Surface((1280, 720))
    surf2.fill((0, 0, 0))
    minimap.marks = [(-5000.0, -5000.0), (99999.0, 99999.0)]
    minimap.draw_small(surf2, run.floor, run.player.pos)
    outside = surf2.copy()
    outside.fill((0, 0, 0), rect)
    assert pygame.mask.from_threshold(outside, danger, (1, 1, 1, 255)).count() == 0


def test_minimap_marks_empty_by_default_changes_nothing():
    game = _new_game()
    veteran(game)
    run = new_run(game)
    minimap = run.hud.minimap
    assert minimap.marks == []
    a = pygame.Surface((1280, 720))
    b = pygame.Surface((1280, 720))
    minimap.draw_small(a, run.floor, run.player.pos)
    minimap.marks = []
    minimap.draw_small(b, run.floor, run.player.pos)
    assert pygame.image.tobytes(a, "RGB") == pygame.image.tobytes(b, "RGB")


def test_resolved_creatures_vanish_without_loot(monkeypatch):
    monkeypatch.setitem(config.WAVES, "reward_chance", 0)
    game, run, room, director, enemies = _stuck_fight(monkeypatch, outside=1, inside=0)
    rewards = []
    orig = run.roll_reward

    def spy(r, budget):
        rewards.append((r, budget))
        return orig(r, budget)

    monkeypatch.setattr(run, "roll_reward", spy)
    log = _record(game, "watchdog", "room_cleared", "enemy_killed")
    kills0 = game.stats.stats["total_kills"]
    ctx_kills0 = run.ctx.kills
    seals0 = run.ctx.seals
    pickups0 = list(run.pickups)
    budget = run._fight_budget
    spots = [Vector2(e.pos) for e in enemies]
    _tick(game, WD["resolve_s"] + 0.5)
    assert [d["kind"] for d in log["watchdog"]] == ["warn", "resolve"]
    assert all(not e.alive for e in enemies)
    assert log["enemy_killed"] == []
    assert game.stats.stats["total_kills"] == kills0 and run.ctx.kills == ctx_kills0
    new = [p for p in run.pickups if p not in pickups0]
    assert new == []                                # ekkert herfang (og reward_chance 0)
    assert not any(isinstance(e, Pickup) and any((e.pos - s).length() < 1 for s in spots)
                   for e in run.entities)
    # Bardaginn klárast eftir venjulegu leiðinni: innsigli, hlið og verðlaun herbergisins
    assert [d["index"] for d in log["room_cleared"]] == [room.index]
    assert room.state == "cleared"
    assert run.ctx.seals == seals0 + 1
    assert all(not g.closed for g in run.room_gates[room.index])
    assert rewards == [(room, budget)]
    assert director.pending == [] and director.waves == []
    assert all(e not in run.enemies for e in enemies)


def _enclosed_pos(run, room):
    """Opið tile í herberginu, fjarri Sunnu, sem lokuð tile (floor.blocked) umlykja á
    fjóra vegu: Sunna kemst ekki að því. Skilar miðju þess."""
    floor = run.floor
    ptile = floor.tile_at(run.player.pos)

    def open_(t):
        return room.contains_tile(*t) and floor.is_floor_tile(*t) and not floor.is_wall(*t)

    for t in room.interior_tiles():
        ring = [(t[0] + dx, t[1] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        if abs(t[0] - ptile[0]) + abs(t[1] - ptile[1]) < 4 or ptile in ring:
            continue
        if open_(t) and all(open_(r) for r in ring):
            floor.blocked.update(ring)
            return Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)
    raise AssertionError("ekkert tile til að loka af")


def test_reachable_creature_in_room_never_vanishes(monkeypatch):
    # Vera inni í herberginu sem Sunna nær í, án framvindu í 60 s (Sunna varin og slær
    # ekki): viðvörunin kemur við 20 s, en hún hverfur aldrei og bardaginn heldur áfram.
    game, run, room, director, (enemy,) = _stuck_fight(monkeypatch, outside=0, inside=1)
    assert run.floor.tile_at(enemy.pos) in run.watchdog._reachable(room)
    log = _record(game, "watchdog", "room_cleared", "enemy_killed")
    for _ in range(60):
        _tick(game, 1.0)
        protect(run)
    assert [d["kind"] for d in log["watchdog"]] == ["warn"]
    assert run.watchdog.idle_ms >= 59000           # engin framvinda allan tímann
    assert enemy.alive and not enemy.dead and enemy in run.enemies
    assert director.active and room.state != "cleared"
    assert log["room_cleared"] == [] and log["enemy_killed"] == []
    assert run.hud.banner_text != BANNER
    assert run.watchdog.interventions == 1


def test_only_outside_creature_vanishes_at_40s(monkeypatch):
    # Vera utan herbergisins (öryggisnet V01 óvirkt) hverfur við 40 s eins og áður; veran
    # í herberginu sem Sunna nær í stendur eftir og bardaginn heldur áfram.
    game, run, room, director, (out, inside) = _stuck_fight(monkeypatch, outside=1,
                                                            inside=1)
    assert run.floor.room_at(out.pos) is None
    log = _record(game, "watchdog", "room_cleared", "enemy_killed")
    _tick(game, WD["resolve_s"] - 0.5)
    assert [d["kind"] for d in log["watchdog"]] == ["warn"] and out.alive
    _tick(game, 1.0)
    assert [d["kind"] for d in log["watchdog"]] == ["warn", "resolve"]
    assert not out.alive                            # (a) utan herbergis: horfin
    assert inside.alive and not inside.dead         # Sunna nær í hana: stendur
    assert director.active and log["room_cleared"] == [] and log["enemy_killed"] == []
    assert run.hud.banner_text == BANNER
    _tick(game, WD["resolve_s"] + 5)
    assert inside.alive and director.active
    assert "resolve" not in [d["kind"] for d in log["watchdog"][2:]]


def test_unreachable_creature_in_room_vanishes_at_40s(monkeypatch):
    # (b) Vera inni í herberginu á tile sem Sunna kemst ekki að (lokuð tile allt um kring)
    # hverfur við 40 s og bardaginn klárast eftir venjulegu leiðinni.
    game, run, room, director, _ = _stuck_fight(monkeypatch, outside=0, inside=0)
    enemy = add_enemy(run, "draugur", _enclosed_pos(run, room), director=director)
    _freeze(monkeypatch, enemy)
    tile = run.floor.tile_at(enemy.pos)
    assert run.floor.room_at(enemy.pos) is room
    assert tile not in run.watchdog._reachable(room)
    log = _record(game, "watchdog", "room_cleared", "enemy_killed")
    _tick(game, WD["resolve_s"] + 0.5)
    assert [d["kind"] for d in log["watchdog"]] == ["warn", "resolve"]
    assert not enemy.alive and log["enemy_killed"] == []
    assert [d["index"] for d in log["room_cleared"]] == [room.index]
    assert not director.active


def test_progress_resets_clock(monkeypatch):
    game, run, room, director, (enemy,) = _stuck_fight(monkeypatch)
    log = _record(game, "watchdog")
    _tick(game, WD["warn_s"] - 2)
    game.events.emit("damage_dealt", amount=1, pos=None)
    game.events.flush()
    assert run.watchdog.idle_ms == 0.0
    _tick(game, WD["warn_s"] - 2)
    assert log["watchdog"] == []
    _tick(game, 3)
    assert [d["kind"] for d in log["watchdog"]] == ["warn"]
    # Ný vera í bardaganum (len(director.enemies) hækkar) er líka framvinda
    _tick(game, 5)
    e2 = add_enemy(run, "draugur", _outside_pos(run, room), director=director)
    _freeze(monkeypatch, e2)
    _tick(game, 0.1)
    assert run.watchdog.idle_ms < 200


def test_never_fires_when_player_is_hit():
    game = _new_game()
    veteran(game)
    run = new_run(game)
    room = room_of(run, "combat")
    director = begin_fight(game, run, room)
    player = run.player
    near = player.pos + Vector2(24, 0)
    add_enemy(run, "draugur", near, room=room, director=director)
    add_enemy(run, "draugur", player.pos + Vector2(-24, 0), room=room, director=director)
    player.iframes_ms = 0.0                         # Sunna verður fyrir höggum
    log = _record(game, "watchdog", "player_hit")
    for _ in range(60):
        _tick(game, 1.0)
        player.heal(player.max_hp)                  # HP fyllt á sekúndu fresti
        assert not player.dead
    assert len(log["player_hit"]) >= 3
    assert log["watchdog"] == []
    assert director.active


def test_boss_outside_hall_returns_after_15s(monkeypatch):
    game = _new_game()
    run, boss = boss_hall(game, biome=1)
    _freeze(monkeypatch, boss)
    log = _record(game, "watchdog", "boss_defeated")
    start = Vector2(run.floor.start_room.center_px())
    boss.pos = Vector2(start)
    boss.prev_pos = Vector2(start)
    x, y, w, h = run.hall_rect_px()
    m = WD["boss_margin_px"]
    assert not (x - m <= start.x <= x + w + m and y - m <= start.y <= y + h + m)
    _tick(game, WD["boss_lost_s"] - 1.5)
    assert log["watchdog"] == [] and boss.pos == start
    _tick(game, 2.0)
    assert [d["kind"] for d in log["watchdog"]] == ["boss_return"]
    assert log["watchdog"][0]["enemy_id"] == "natttroll"
    center = Vector2(run.floor.boss_room.center_px())
    assert boss.pos == center and boss.prev_pos == center
    assert boss.alive and not boss.dead and log["boss_defeated"] == []
    assert run.ctx.boss_fight
    # Inni í salnum og sýnilegur: ekkert frekar
    _tick(game, WD["boss_lost_s"] + 2)
    assert len(log["watchdog"]) == 1


def test_hidden_boss_in_hall_returns_after_15s(monkeypatch):
    game = _new_game()
    run, boss = boss_hall(game, biome=1)
    _freeze(monkeypatch, boss)
    log = _record(game, "watchdog")
    boss.hidden = True                              # óskynjanlegur (eins og Skuggastökk)
    _tick(game, WD["boss_lost_s"] - 1.5)
    assert log["watchdog"] == []
    _tick(game, 2.0)
    assert [d["kind"] for d in log["watchdog"]] == ["boss_return"]
    assert boss.alive and not boss.dead


def test_pause_stops_clock(monkeypatch):
    game, run, room, director, (enemy,) = _stuck_fight(monkeypatch)
    log = _record(game, "watchdog")
    _tick(game, 10)
    idle = run.watchdog.idle_ms
    assert idle == pytest.approx(10000, abs=50)
    game.stack.push(PauseState(game), run=run)
    _tick(game, 60)                                 # pása: RunState.update keyrir ekki
    assert run.watchdog.idle_ms == idle
    assert log["watchdog"] == [] and enemy.alive
    game.stack.pop()
    _tick(game, WD["warn_s"] - 10 - 0.5)
    assert log["watchdog"] == []
    _tick(game, 1.0)
    assert [d["kind"] for d in log["watchdog"]] == ["warn"]


def test_headless_writes_no_log(monkeypatch, tmp_path):
    path = tmp_path / "logs" / "watchdog.log"
    monkeypatch.setattr(wd, "log_path", lambda: str(path))
    game, run, room, director, (enemy,) = _stuck_fight(monkeypatch)
    assert game.headless
    log = _record(game, "watchdog")
    _tick(game, WD["resolve_s"] + 0.5)
    assert [d["kind"] for d in log["watchdog"]] == ["warn", "resolve"]
    assert not path.exists() and not path.parent.exists()


def test_log_path_is_project_root_logs():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assert os.path.normcase(wd.log_path()) == os.path.normcase(
        os.path.join(root, "logs", "watchdog.log"))
    assert "save" not in os.path.normcase(wd.log_path()).split(os.sep)


def test_window_writes_one_line(monkeypatch, tmp_path):
    path = tmp_path / "logs" / "watchdog.log"
    monkeypatch.setattr(wd, "log_path", lambda: str(path))
    game, run, room, director, (enemy,) = _stuck_fight(monkeypatch)
    game.headless = False                           # gluggi (líkt eftir; enginn gluggi opnast)
    _tick(game, WD["warn_s"] + 0.5)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    m = LOG_RE.match(lines[0])
    assert m, lines[0]
    assert m.group(1) == "warn" and m.group(2) == "draugur"
    assert m.group(3) == run.ctx.biome.id and int(m.group(4)) == run.ctx.seed


def test_log_write_error_is_ignored(monkeypatch, tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    wd.write_log_line("línan", path=str(blocker / "sub" / "watchdog.log"))   # OSError: hunsuð


def test_watchdog_listens_in_run_scope():
    game = _new_game()
    veteran(game)
    run = new_run(game)
    owners = {id(o) for fns in game.events._listeners.values() for _, o in fns}
    assert id(run.watchdog) in owners
    game.stack.clear()
    owners = {id(o) for fns in game.events._listeners.values() for _, o in fns}
    assert id(run.watchdog) not in owners
