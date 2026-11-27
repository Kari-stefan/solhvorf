# tests/test_p19_moods.py: P19 · herbergisbragur (POLISH.md U9)
import math

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons
from solhvorf.addons import addon_name, discover
from solhvorf.addons.moods import LIGHT_KIND, MoodsAddon
from solhvorf.combat.collision import circle_hits_wall
from solhvorf.config import COLORS, FIXED_DT, TILE, WORLD
from solhvorf.render.lighting import LIT_KINDS
from solhvorf.world import moods as wm
from solhvorf.world.floor import T_FLOOR, T_ICE
from solhvorf.world.generator import FloorGenerator
from solhvorf.world.moods import MOOD_TEXT, MOODS, MoodAttack, crater_tiles, pick_mood

SEED = WORLD["fallback_seed"]
CLASSES = (MoodsAddon,)
STEP_MS = FIXED_DT * 1000.0


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def start_run(biome=1, test_room=False, seed=SEED, classes=CLASSES):
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True, save_path=None, audio=False)
    run = RunState(game)
    game.stack.switch(run, seed=seed, biome_index=biome, test_room=test_room,
                      addon_classes=classes)
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0
    return game, run


def step(game, n=1):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def protect(run):
    run.player.iframes_ms = 1e9
    run.player.hurt_ms = 0.0
    run.player.lantern.drain_mult = 0.0


def vulnerable(run):
    run.player.iframes_ms = 0.0
    run.player.hurt_ms = 0.0


def combat_room(run, nth=0):
    return [r for r in run.floor.rooms if r.type == "combat"][nth]


def open_center(run, room, near=None):
    """Miðja opins gólf-tile í herberginu þar sem allir 8 nágrannar eru opnir."""
    fl = run.floor
    best = None
    target = Vector2(room.center_px()) if near is None else Vector2(near)
    for tx, ty in room.interior_tiles():
        if fl.tiles[ty][tx] != T_FLOOR:
            continue
        if any(fl.is_wall(tx + dx, ty + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            continue
        c = Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)
        d = (c - target).length_squared()
        if best is None or d < best[0]:
            best = (d, c)
    assert best is not None
    return best[1]


def put(run, pos):
    run.player.pos = Vector2(pos)
    run.player.prev_pos = Vector2(pos)
    run._last_tile = None


def begin_fight(game, run, room, max_steps=40):
    """Sunna gengur inn (hurðir læsast); bylgjum hent svo prófið ráði óvinunum."""
    put(run, open_center(run, room))
    for _ in range(max_steps):
        if run.director.active:
            break
        step(game)
    assert run.director.active
    run.director.pending = []
    run.director.waves = []
    return run.director


def inert_enemy(run, eid, pos, director, hp=100000, invulnerable=False):
    """Óvinur sem stendur kyrr (engin gervigreind) og heldur bardaganum virkum."""
    enemy = run.spawn_enemy(eid, Vector2(pos))
    run._flush_spawn_queue()
    director.enemies.append(enemy)
    enemy.hp = hp
    enemy.update = lambda dt: None
    if invulnerable:
        enemy.take_damage = lambda *a, **k: False
    return enemy


def mood_fight(biome, mood_id=None, nth=0, seed=SEED, enemy="utilegumadur"):
    """Run með bragi í bardagaherbergi nth; bardaginn hafinn með einum kyrrum óvini.
    Skilar (game, run, addon, room, enemy)."""
    game, run = start_run(biome, seed=seed)
    addon = run.addons.get("moods")
    room = combat_room(run, nth)
    addon.force(room, mood_id or MOODS["biome_mood"][biome])
    director = begin_fight(game, run, room)
    far = open_center(run, room, Vector2(room.x * TILE, room.y * TILE))
    foe = inert_enemy(run, enemy, far, director, invulnerable=True)
    return game, run, addon, room, foe


def mood_attacks(run):
    return [a for a in run.collision.attacks if isinstance(a, MoodAttack)]


def live_mood_attacks(run):
    return [a for a in mood_attacks(run) if a.phase != "done"]


# ── Viðbótin og val herbergis ────────────────────────
def test_discovered_as_moods():
    names = [addon_name(c) for c in discover()]
    assert "moods" in names


def test_selection_over_300_seeds():
    hits = 0
    gen = FloorGenerator()
    for s in range(300):
        biome = 1 + s % 3
        floor = gen.generate(s, biome)
        room, mood_id = pick_mood(s, biome, floor)
        again = pick_mood(s, biome, gen.generate(s, biome))
        if room is None:
            assert mood_id is None and again == (None, None)
            continue
        hits += 1
        assert room.type == "combat"
        assert room in floor.rooms
        assert mood_id == MOODS["biome_mood"][biome]
        assert again[0].index == room.index and again[1] == mood_id
    assert abs(hits / 300 - MOODS["chance"]) <= 0.08, hits


def test_biome_moods_are_the_three():
    assert MOODS["biome_mood"] == {1: "hrun", 2: "skafrenningur", 3: "glodagos"}
    for mid in MOODS["biome_mood"].values():
        assert MOOD_TEXT["banner"][mid] and MOOD_TEXT["name"][mid]


def test_never_in_test_room_or_special_rooms():
    game, run = start_run(1, test_room=True)
    addon = run.addons.get("moods")
    assert addon.room is None and addon.mood is None
    step(game, 200)
    assert not mood_attacks(run)
    game.close()
    for seed in range(40):
        game, run = start_run(1 + seed % 3, seed=seed)
        addon = run.addons.get("moods")
        if addon.room is not None:
            assert addon.room.type == "combat"
            assert addon.room is not run.floor.boss_room
        game.close()


def test_same_seed_same_room_in_run():
    rooms = []
    for _ in range(2):
        game, run = start_run(3, seed=1234)
        a = run.addons.get("moods")
        rooms.append((a.room.index if a.room else None, a.mood_id))
        game.close()
    assert rooms[0] == rooms[1]


def test_run_rng_untouched_by_load_floor():
    for biome in (1, 2, 3):
        g1, r1 = start_run(biome, classes=CLASSES)
        g2, r2 = start_run(biome, classes=())
        assert r1.rng.getstate() == r2.rng.getstate()
        g1.close()
        g2.close()


@pytest.mark.parametrize("biome", [1, 2, 3])
def test_run_rng_untouched_by_600_steps_of_active_mood(biome):
    states = []
    for classes in (CLASSES, ()):
        game, run = start_run(biome, classes=classes)
        room = combat_room(run)
        if classes:
            run.addons.get("moods").force(room, MOODS["biome_mood"][biome])
        director = begin_fight(game, run, room)
        inert_enemy(run, "utilegumadur", open_center(run, room), director, invulnerable=True)
        for _ in range(600):
            protect(run)
            step(game)
        if classes:
            m = run.addons.get("moods").mood
            assert m.running and m.t > 9000
        assert run.director.active
        states.append(run.rng.getstate())
        game.close()
    assert states[0] == states[1]


# ── Aðeins meðan bardaginn stendur ───────────────────
@pytest.mark.parametrize("biome", [1, 2, 3])
def test_inactive_before_doors_lock_and_after_room_cleared(biome):
    game, run = start_run(biome)
    addon = run.addons.get("moods")
    room = combat_room(run)
    addon.force(room, MOODS["biome_mood"][biome])
    step(game, 300)                     # Sunna í byrjunarherberginu
    assert addon.mood is None and not mood_attacks(run)
    director = begin_fight(game, run, room)
    foe = inert_enemy(run, "utilegumadur", open_center(run, room), director)
    assert addon.mood is not None and addon.mood.running
    banner = run.hud.banner_text
    assert banner == MOOD_TEXT["banner"][MOODS["biome_mood"][biome]]
    # Engin hætta fyrstu 2 s
    hp = run.player.hp
    while addon.mood.t < MOODS["safe_ms"] - 1.5 * STEP_MS:
        vulnerable(run)
        step(game)
        assert not mood_attacks(run)
        assert getattr(addon.mood, "phase", "idle") == "idle"
    assert run.player.hp == hp
    for _ in range(400):
        protect(run)
        step(game)
    assert addon.mood.t > 6000
    # Herbergið hreinsast: bragurinn hættir strax
    foe.die()
    for _ in range(5):
        step(game)
        if room.state == "cleared":
            break
    assert room.state == "cleared"
    step(game)
    assert not addon.mood.running
    assert not mood_attacks(run)
    pos = Vector2(run.player.pos)
    step(game, 600)
    assert not mood_attacks(run)
    assert (run.player.pos - pos).length() < 1e-6
    game.close()


def test_stops_when_player_dies():
    game, run, addon, room, foe = mood_fight(1)
    step(game, 200)
    assert addon.mood.running
    run.player.iframes_ms = 0.0
    run.player.die("test")
    step(game, 2)
    assert not addon.mood.running
    assert not mood_attacks(run)
    game.close()


# ── Hrunhætta ────────────────────────────────────────
def test_hrun_telegraph_900_then_one_damage_on_still_player():
    game, run, addon, room, foe = mood_fight(1)
    mood = addon.mood
    mood.next_ms = 1e12
    p = open_center(run, room)
    put(run, p)
    vulnerable(run)
    hp = run.player.hp
    a = mood.drop_at(run.player.pos)
    assert a.telegraph_ms == MOODS["hrun"]["telegraph_ms"] == 900
    assert a.radius == MOODS["hrun"]["radius"]
    assert a.source_id == MOODS["hrun"]["source_id"]
    hits = []
    run.bus.subscribe("player_hit", lambda **d: hits.append(d), owner=foe)
    t = 0.0
    while run.player.hp == hp and t < 2000:
        step(game)
        t += STEP_MS
    assert run.player.hp == hp - MOODS["hrun"]["player_damage"] == hp - 1
    assert abs(t - 900) <= 2 * STEP_MS
    run.bus.flush()
    assert hits and hits[-1]["source_id"] == "dropasteinn"
    game.close()


def test_hrun_iframes_dodge_and_dash_avoids():
    game, run, addon, room, foe = mood_fight(1)
    mood = addon.mood
    mood.next_ms = 1e12
    put(run, open_center(run, room))
    vulnerable(run)
    hp = run.player.hp
    dodges = []
    run.bus.subscribe("iframe_dodge", lambda **d: dodges.append(d), owner=foe)
    a = mood.drop_at(run.player.pos)
    step(game, int(800 / STEP_MS))
    run.player.iframes_ms = 200.0       # i-frames (eins og Dash) yfir höggið
    while a.phase == "telegraph":
        step(game)
    step(game, 2)
    run.bus.flush()
    assert run.player.hp == hp
    assert any(d["source_id"] == "dropasteinn" for d in dodges)
    # Dash út úr hringnum rétt fyrir höggið
    step(game, 30)
    vulnerable(run)
    put(run, open_center(run, room))
    hp = run.player.hp
    b = mood.drop_at(run.player.pos)
    step(game, int(760 / STEP_MS))
    vulnerable(run)
    run.player.dash_cooldown_ms = 0.0
    run.player.move_input = Vector2(0, 0)
    run.player.dash()
    while b.phase == "telegraph":
        step(game)
    step(game, 3)
    assert run.player.hp == hp
    game.close()


def test_hrun_enemy_in_circle_takes_20():
    game, run, addon, room, foe = mood_fight(1)
    mood = addon.mood
    mood.next_ms = 1e12
    spot = open_center(run, room)
    put(run, open_center(run, room, spot + Vector2(80, 0)))
    target = inert_enemy(run, "utilegumadur", spot, run.director, hp=100)
    a = mood.drop_at(spot)
    while a.phase != "done":
        protect(run)
        step(game)
    assert target.hp == 100 - MOODS["hrun"]["enemy_damage"] == 80
    game.close()


def test_hrun_interval_about_2500():
    game, run, addon, room, foe = mood_fight(1)
    mood = addon.mood
    starts = []
    drops = 0
    for _ in range(int(24000 / STEP_MS)):
        protect(run)
        step(game)
        if mood.drops != drops:
            drops = mood.drops
            starts.append(mood.t)
            assert len(mood_attacks(run)) == 1
    assert starts[0] >= MOODS["safe_ms"] - STEP_MS
    gaps = [b - a for a, b in zip(starts, starts[1:])]
    assert len(gaps) >= 6
    spec = MOODS["hrun"]
    for g in gaps:
        assert spec["interval_ms"] - spec["jitter_ms"] - STEP_MS <= g
        assert g <= spec["interval_ms"] + spec["jitter_ms"] + STEP_MS
    assert abs(sum(gaps) / len(gaps) - 2500) < 350
    game.close()


def test_hrun_targets_mostly_near_player():
    game, run, addon, room, foe = mood_fight(1)
    mood = addon.mood
    put(run, open_center(run, room))
    near = 0
    n = 200
    for _ in range(n):
        c = mood.pick_target()
        assert room.contains_tile(*run.floor.tile_at(c))
        assert not run.floor.is_wall(*run.floor.tile_at(c))
        if (c - run.player.pos).length() <= MOODS["hrun"]["radius"]:
            near += 1
    assert 0.45 <= near / n <= 0.8
    game.close()


# ── Skafrenningur ────────────────────────────────────
def _skaf(direction=(1, 0)):
    game, run, addon, room, foe = mood_fight(2)
    mood = addon.mood
    mood.next_ms = 1e12
    return game, run, addon, room, foe, mood


def _plain_run(run, room, direction, length_px):
    """Staður á gólfi (ekki svelli) í herberginu með autt gólf length_px í vindátt."""
    fl = run.floor
    dx, dy = direction
    n = int(math.ceil(length_px / TILE)) + 1
    for tx, ty in room.interior_tiles():
        ok = True
        for k in range(-1, n + 1):
            x, y = tx + dx * k, ty + dy * k
            if not fl.in_bounds(x, y) or fl.is_wall(x, y) or fl.tiles[y][x] == T_ICE:
                ok = False
                break
            if k <= 1 and fl.tiles[y][x] != T_FLOOR:
                ok = False
                break
        if ok:
            return Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)
    return None


def test_skafrenningur_pushes_player_and_enemy_about_45():
    game, run, addon, room, foe, mood = _skaf()
    spec = MOODS["skafrenningur"]
    for direction in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        p = _plain_run(run, room, direction, 72)
        if p is None:
            continue
        put(run, p)
        foe.pos = Vector2(p)            # kyrr óvinur á sama stað (óvinir ýta ekki Sunnu)
        protect(run)
        hp = run.player.hp
        mood.begin_gust(direction)
        start = Vector2(run.player.pos)
        e_start = Vector2(foe.pos)
        while mood.phase == "warn":
            step(game)
        assert (run.player.pos - start).length() < 1e-6     # viðvörun ýtir engu
        step(game, int(spec["ramp_ms"] / STEP_MS) + 1)
        a, ea, t0 = Vector2(run.player.pos), Vector2(foe.pos), mood.phase_ms
        step(game, int(600 / STEP_MS))
        t = (mood.phase_ms - t0) / 1000.0
        v = (run.player.pos - a) / t
        ve = (foe.pos - ea) / t
        d = Vector2(direction)
        assert abs(v.dot(d) - spec["push_px_s"]) <= 0.15 * spec["push_px_s"]
        assert abs(ve.dot(d) - spec["push_px_s"]) <= 0.15 * spec["push_px_s"]
        assert abs(v.dot(Vector2(d.y, d.x))) < 1.0
        while mood.phase == "gust":
            step(game)
        assert run.player.hp == hp
        assert not mood_attacks(run)
        return
    pytest.fail("ekkert autt gólf í vindátt")


def test_skafrenningur_double_on_ice():
    for seed in range(SEED, SEED + 30):
        game, run = start_run(2, seed=seed)
        fl = run.floor
        found = None
        for room in [r for r in fl.rooms if r.type == "combat"]:
            for tx, ty in room.interior_tiles():
                if all(fl.tiles[ty][tx + k] == T_ICE and not fl.is_wall(tx + k, ty)
                       for k in range(0, 5)):
                    found = (room, Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE))
                    break
            if found:
                break
        if not found:
            game.close()
            continue
        room, p = found
        addon = run.addons.get("moods")
        addon.force(room, "skafrenningur")
        director = begin_fight(game, run, room)
        inert_enemy(run, "utilegumadur", open_center(run, room), director, invulnerable=True)
        mood = addon.mood
        mood.next_ms = 1e12
        put(run, p)
        run.player.ice_vel = Vector2(0, 0)
        protect(run)
        mood.begin_gust((1, 0))
        while mood.phase == "warn":
            step(game)
        step(game, 10)
        a, t0 = Vector2(run.player.pos), mood.phase_ms
        step(game, 20)
        v = (run.player.pos.x - a.x) / ((mood.phase_ms - t0) / 1000.0)
        spec = MOODS["skafrenningur"]
        assert run.player.on_ice()
        assert abs(v - spec["push_px_s"] * spec["ice_mult"]) <= 0.15 * spec["push_px_s"] * 2
        game.close()
        return
    pytest.fail("ekkert svell fannst")


def test_skafrenningur_never_into_wall():
    game, run, addon, room, foe, mood = _skaf()
    for direction in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        # Sunna við vegginn sem vindurinn blæs að
        c = Vector2(room.center_px())
        edge = c + Vector2(direction) * (max(room.w, room.h) * TILE)
        put(run, open_center(run, room, edge))
        protect(run)
        mood.begin_gust(direction)
        while mood.phase != "idle":
            step(game)
            pl = run.player
            assert not circle_hits_wall(run.floor.is_wall, pl.pos.x, pl.pos.y, pl.radius)
            assert room.contains_tile(*run.floor.tile_at(pl.pos))
            assert not circle_hits_wall(run.floor.is_wall, foe.pos.x, foe.pos.y, foe.radius)
    game.close()


def _danger_like(c):
    d = pygame.Color(COLORS["danger"])
    return c[0] > 120 and c[0] > c[2] + 40 and c[0] > c[1] + 40 and \
        abs(c[0] - d.r) + abs(c[1] - d.g) + abs(c[2] - d.b) < 200


def test_skafrenningur_warning_is_not_red():
    game, run, addon, room, foe, mood = _skaf()
    put(run, open_center(run, room))
    protect(run)
    mood.begin_gust((1, 0))
    run.reveal_all = True
    surf = pygame.Surface((640, 360))
    drawn = 0
    while mood.phase != "idle":
        step(game)
        surf.fill((0, 0, 0))
        addon.draw_emissive(surf, run.camera.offset(1.0), 1.0)
        addon.draw_over(surf, run.camera.offset(1.0), 1.0)
        raw = pygame.image.tobytes(surf, "RGB")
        for i in range(0, len(raw), 3 * 7):
            c = raw[i:i + 3]
            if c != b"\x00\x00\x00":
                drawn += 1
                assert c[2] >= c[0], tuple(c)       # kaldur litur, aldrei rauður
                assert not _danger_like(c)
    assert drawn > 50
    game.close()


# ── Glóðagos ─────────────────────────────────────────
def test_glodagos_craters_on_floor_not_by_doors():
    gen_checked = 0
    for seed in range(SEED, SEED + 6):
        game, run = start_run(3, seed=seed)
        for room in [r for r in run.floor.rooms if r.type == "combat"]:
            import random
            tiles = crater_tiles(run, room, random.Random(seed * 31 + room.index))
            lo, hi = MOODS["glodagos"]["craters"]
            assert lo <= len(tiles) <= hi, (seed, room)
            doors = [t for d in room.doors for t in d]
            for tx, ty in tiles:
                assert room.contains_tile(tx, ty)
                assert run.floor.tiles[ty][tx] == T_FLOOR
                assert all(max(abs(tx - x), abs(ty - y)) > MOODS["glodagos"]["door_clear_tiles"]
                           for x, y in doors)
                assert all(max(abs(tx - x), abs(ty - y)) > 1 for x, y in room.braziers)
            gen_checked += 1
        game.close()
    assert gen_checked >= 12


def test_glodagos_one_at_a_time_800ms_and_one_damage():
    game, run, addon, room, foe = mood_fight(3)
    mood = addon.mood
    lo, hi = MOODS["glodagos"]["craters"]
    assert lo <= len(mood.craters) <= hi
    seen = []
    for _ in range(int(16000 / STEP_MS)):
        protect(run)
        step(game)
        live = live_mood_attacks(run)
        assert len(live) <= 1
        for a in live:
            if not any(a is b for b in seen):
                seen.append(a)
    assert len(seen) >= 6 and mood.eruptions == len(seen)
    for a in seen:
        assert a.telegraph_ms == 800 and a.radius == MOODS["glodagos"]["radius"]
        assert a.source_id == "glodagos"
    # Sunna á gíg: 1 damage eftir 800 ms
    mood.next_ms = 1e12
    while mood.hazard_live():
        step(game)
    c = mood.craters[0]
    put(run, c.pos)
    vulnerable(run)
    hp = run.player.hp
    mood.erupt(c)
    t = 0.0
    while run.player.hp == hp and t < 2000:
        step(game)
        t += STEP_MS
    assert run.player.hp == hp - 1
    assert abs(t - 800) <= 2 * STEP_MS
    game.close()


def test_glodagos_enemy_takes_15():
    game, run, addon, room, foe = mood_fight(3)
    mood = addon.mood
    mood.next_ms = 1e12
    c = mood.craters[0]
    target = inert_enemy(run, "utilegumadur", c.pos, run.director, hp=100)
    put(run, open_center(run, room, c.pos + Vector2(90, 0)))
    a = mood.erupt(c)
    while a.phase != "done":
        protect(run)
        step(game)
    assert target.hp == 100 - MOODS["glodagos"]["enemy_damage"] == 85
    game.close()


def test_glodagos_light_does_not_change_is_lit():
    assert LIGHT_KIND not in LIT_KINDS
    game, run, addon, room, foe = mood_fight(3)
    mood = addon.mood
    mood.next_ms = 1e12
    run.player.lantern.light_mult = 0.0
    c = mood.craters[0]
    put(run, open_center(run, room, c.pos + Vector2(70, 0)))
    protect(run)
    run.player.lantern.light_mult = 0.0
    step(game, 2)
    before = run.lightmap.is_lit(c.pos)
    a = mood.erupt(c)
    while a.phase != "active":
        step(game)
    run.draw(game.screen, 1.0)
    assert any(l.kind == LIGHT_KIND for l in run.lightmap.lights)
    assert run.lightmap.is_lit(c.pos) == before
    game.close()


# ── Sanngirni ───────────────────────────────────────
@pytest.mark.parametrize("biome", [1, 3])
def test_never_more_than_one_hazard(biome):
    game, run, addon, room, foe = mood_fight(biome)
    for _ in range(int(20000 / STEP_MS)):
        protect(run)
        step(game)
        assert len(live_mood_attacks(run)) <= 1
    game.close()


# ── Tölur úr MOODS ───────────────────────────────────
def test_numbers_come_from_moods(monkeypatch):
    monkeypatch.setitem(MOODS["hrun"], "telegraph_ms", 500)
    monkeypatch.setitem(MOODS["hrun"], "enemy_damage", 7)
    monkeypatch.setitem(MOODS["skafrenningur"], "push_px_s", 90)
    game, run, addon, room, foe = mood_fight(1)
    mood = addon.mood
    mood.next_ms = 1e12
    spot = open_center(run, room)
    put(run, open_center(run, room, spot + Vector2(80, 0)))
    target = inert_enemy(run, "utilegumadur", spot, run.director, hp=100)
    a = mood.drop_at(spot)
    assert a.telegraph_ms == 500
    while a.phase != "done":
        protect(run)
        step(game)
    assert target.hp == 93
    game.close()
    game, run, addon, room, foe = mood_fight(2)
    mood = addon.mood
    mood.next_ms = 1e12
    d = next(d for d in ((1, 0), (0, 1), (-1, 0), (0, -1)) if _plain_run(run, room, d, 72))
    p = _plain_run(run, room, d, 72)
    put(run, p)
    protect(run)
    mood.begin_gust(d)
    while mood.phase == "warn":
        step(game)
    step(game, 10)
    a, t0 = Vector2(run.player.pos), mood.phase_ms
    step(game, 20)
    v = (run.player.pos - a).dot(Vector2(d)) / ((mood.phase_ms - t0) / 1000.0)
    assert abs(v - 90) <= 0.15 * 90
    game.close()


def test_scenes_registered():
    from solhvorf import scenes
    found = scenes.discover()
    for name in ("mood_hrun", "mood_hrun_strip", "mood_skafrenningur", "mood_skaf_strip",
                 "mood_glodagos", "mood_glod_strip", "mood_banner"):
        assert name in found
    for name in ("mood_hrun_strip", "mood_skaf_strip", "mood_glod_strip"):
        assert found[name].strip["frames"] == 8


# ── Smoke ────────────────────────────────────────────
@pytest.mark.slow
def test_smoke_6000_returns_zero():
    from solhvorf.game import Game
    assert Game(headless=True).run(smoke_steps=6000) == 0
