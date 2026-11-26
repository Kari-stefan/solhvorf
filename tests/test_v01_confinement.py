"""v3 · V01 (PLAN-V3.md kafli 6.0): herbergisreglan.

Skotta blikkar ekki út úr læstu bardagaherbergi; vera bardaga sem lendir samt utan
herbergisins kemur til baka eftir FIGHT["stray_ms"] (ConfinementNet); Öskur
Nátttröllsins slekkur aðeins í salnum. Prófin nota alvöru hæðir (headless Game,
vistun í minni) og hjálparföll senanna (`scenes.base`).

Tvö próf eru samsetningarpróf: þau standast aðeins eftir S-línurnar í
`states/run.py` (`_awake` vekur verur virks bardaga; `run.confinement` og
`watchdog.relocate`).
"""

import math
import random

import pytest
from pygame.math import Vector2

from solhvorf.config import ENEMIES, FIXED_DT, TILE, WAVES
from solhvorf.entities.enemies.skotta import BLINK_FALLBACK_DISTS, BLINK_RETRY_MS, BLINK_TRIES
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import (_corridor_tile, add_enemy, begin_fight, boss_hall,
                                  force_pattern, key_down, key_up, new_run, open_tile_center,
                                  place, protect, put_player, step)
from solhvorf.world.confinement import EXEMPT_IDS, ConfinementNet, stray_ms

STEP_MS = FIXED_DT * 1000.0
WALK_KEYS = ("d", "s", "a", "w")
WALK_PER = 42                       # skref per átt (0,7 s), eins og escape_fuzz.py


# ── Hjálparföll ───────────────────────────────────
def _fight(biome, seed, k):
    """Nýr leikur, run á `biome` með `seed` og bardagi hafinn í k-ta bardagaherberginu.
    Skilar (game, run, room, director) eða None ef herbergið er ekki til."""
    game = _new_game()
    run = new_run(game, biome=biome, seed=seed)
    rooms = [r for r in run.floor.rooms if r.type == "combat"]
    if k >= len(rooms):
        game.close()
        return None
    room = rooms[k]
    director = begin_fight(game, run, room)
    return game, run, room, director


def _record(game, name="enemy_returned"):
    got = []
    game.events.subscribe(name, lambda **data: got.append(data))
    return got


def _tile_center(t):
    return Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)


def _corner_player(run, room):
    """Sunna í efra vinstra horni herbergisins, svo tile ≥ min_spawn_dist frá henni séu til."""
    put_player(run, open_tile_center(run, (room.x * TILE + 8, room.y * TILE + 8), room))


def _walk(game, i, held):
    k = WALK_KEYS[(i // WALK_PER) % 4]
    if held[0] != k:
        if held[0] is not None:
            key_up(game, held[0])
        key_down(game, k)
        held[0] = k


def _steps(ms):
    return int(round(ms / STEP_MS))


# ── (a) Skotta á alvöru hæð ───────────────────────
@pytest.mark.slow
def test_skotta_never_leaves_fight_room_real_floors():
    bad, cases, blinks = [], 0, 0
    for seed in range(1, 13):
        for biome in (2, 3):
            for k in range(4):
                made = _fight(biome, seed, k)
                if made is None:
                    continue
                game, run, room, director = made
                try:
                    assert director.active, (seed, biome, room.index)
                    returned = _record(game)
                    p = run.player
                    sk = add_enemy(run, "skotta", p.pos + Vector2(40, 0), room=room,
                                   director=director)
                    cd = sk.blink_cd_ms
                    for i in range(600):
                        protect(run)
                        step(game)
                        if sk.blink_cd_ms > cd:
                            blinks += 1
                        cd = sk.blink_cd_ms
                        if run.floor.room_at(sk.pos) is not room:
                            bad.append((seed, biome, room.index, "út í skrefi", i))
                            break
                    if returned:
                        bad.append((seed, biome, room.index, "enemy_returned", len(returned)))
                    cases += 1
                finally:
                    game.close()
    assert cases == 12 * 2 * 4
    assert blinks > 0                       # Skotta blikkaði í raun
    assert bad == []


@pytest.mark.slow
def test_pool_creatures_stay_in_fight_room():
    bad, cases = [], 0
    walk_steps = _steps(20000)
    for biome in (1, 2, 3):
        for seed in (1, 2):
            for k in range(3):
                for eid in list(WAVES["pools"][biome]):
                    made = _fight(biome, seed, k)
                    if made is None:
                        continue
                    game, run, room, director = made
                    try:
                        assert director.active, (biome, seed, room.index, eid)
                        returned = _record(game)
                        e = add_enemy(run, eid, run.player.pos + Vector2(48, 16), room=room,
                                      director=director)
                        held = [None]
                        for i in range(walk_steps):
                            protect(run)
                            _walk(game, i, held)
                            step(game)
                            if not e.alive or getattr(e, "dead", False):
                                break
                            if run.floor.room_at(e.pos) is not room:
                                bad.append((biome, seed, room.index, eid, "út í skrefi", i))
                                break
                        if returned:
                            bad.append((biome, seed, room.index, eid, "enemy_returned"))
                        cases += 1
                    finally:
                        game.close()
    assert cases == 6 * sum(len(WAVES["pools"][b]) for b in (1, 2, 3))
    assert bad == []


def test_blink_rings_140_120_100_80():
    assert ENEMIES["skotta"]["blink_dist"] == 140 and BLINK_FALLBACK_DISTS == (120, 100, 80)
    rings = (ENEMIES["skotta"]["blink_dist"],) + BLINK_FALLBACK_DISTS
    ring = BLINK_FALLBACK_DISTS[1]          # 100 px hringurinn
    game, run, room, director = _fight(2, 1, 0)
    try:
        p = run.player
        sk = add_enemy(run, "skotta", p.pos + Vector2(40, 0), room=room, director=director,
                       state="reposition")
        assert sk.dist_to(p) <= ENEMIES["skotta"]["blink_trigger"]
        free = sk._free_spot
        tried = []

        def only_ring(pos):
            d = (pos - p.pos).length()
            tried.append(round(d))
            return abs(d - ring) < 1.0 and free(pos)

        sk._free_spot = only_ring
        probe = random.Random()
        probe.setstate(run.rng.getstate())
        probe.uniform(0.0, 2.0 * math.pi)
        assert sk.try_blink()
        assert run.rng.getstate() == probe.getstate()        # dregið einu sinni á kall
        assert sk.dist_to(p) == pytest.approx(ring, abs=2)
        assert run.floor.room_at(sk.pos) is room
        assert sk.blink_cd_ms == ENEMIES["skotta"]["blink_cd_ms"]
        # Hringirnir í röð: 16 áttir á 140, 16 á 120, svo 100 þar til staður finnst.
        assert tried[:2 * BLINK_TRIES] == [rings[0]] * BLINK_TRIES + [rings[1]] * BLINK_TRIES
        assert tried[2 * BLINK_TRIES:] and set(tried[2 * BLINK_TRIES:]) == {ring}
    finally:
        game.close()


def test_no_spot_no_blink_no_cooldown():
    game, run, room, director = _fight(2, 1, 0)
    try:
        p = run.player
        sk = add_enemy(run, "skotta", p.pos + Vector2(40, 0), room=room, director=director,
                       state="reposition")
        home = Vector2(sk.pos)
        sk._free_spot = lambda pos: False   # enginn staður í neinum hring
        calls = []
        spot = sk.blink_spot

        def counting():
            calls.append(1)
            return spot()

        sk.blink_spot = counting
        assert spot() is None
        assert not sk.try_blink()
        assert len(calls) == 1
        assert sk.blink_cd_ms == 0
        assert sk.pos == home
        n = _steps(BLINK_RETRY_MS)
        for i in range(1, n):
            place(sk, home)                 # Sunna enn innan blink_trigger
            sk.update(FIXED_DT)
            assert len(calls) == 1, f"leitað aftur eftir {i * STEP_MS:.0f} ms"
            assert sk.blink_cd_ms == 0
        place(sk, home)
        sk.update(FIXED_DT)                 # 250 ms
        assert len(calls) == 2
        assert sk.blink_cd_ms == 0
        assert run.floor.room_at(sk.pos) is room
    finally:
        game.close()


# ── (b) Öryggisnetið ──────────────────────────────
def _stray_setup(biome=1, seed=1, k=0):
    game, run, room, director = _fight(biome, seed, k)
    _corner_player(run, room)
    corridor, _door = _corridor_tile(run, room)
    cpos = _tile_center(corridor)
    assert run.floor.room_at(cpos) is None
    return game, run, room, director, cpos


def test_net_returns_stray_after_1500_ms():
    game, run, room, director, cpos = _stray_setup()
    try:
        assert director.active
        draugur = add_enemy(run, "draugur", cpos, director=director)
        exempt = [add_enemy(run, eid, cpos, director=director) for eid in EXEMPT_IDS]
        returned = _record(game)
        net = ConfinementNet(run)
        rng_state = run.rng.getstate()
        n = _steps(stray_ms())
        assert n * STEP_MS == pytest.approx(1500)
        for _ in range(n - 1):
            net.update(FIXED_DT)
        assert run.floor.room_at(draugur.pos) is None
        assert draugur.pos == cpos
        net.update(FIXED_DT)                # 1500 ms
        floor = run.floor
        assert floor.room_at(draugur.pos) is room
        ppos = run.player.pos
        min_d = WAVES["min_spawn_dist"]
        assert (draugur.pos - ppos).length() >= min_d
        tile = floor.tile_at(draugur.pos)
        assert draugur.pos == _tile_center(tile) and draugur.prev_pos == draugur.pos
        assert draugur.fsm.state == draugur.chase_state
        # Valið tile er það sem er næst verunni af þeim sem eru nógu langt frá Sunnu.
        from solhvorf.combat.collision import circle_hits_wall
        ok = [t for t in room.interior_tiles()
              if not circle_hits_wall(floor.is_wall, *_tile_center(t), draugur.radius)
              and (_tile_center(t) - ppos).length() >= min_d]
        best = min((_tile_center(t) - cpos).length() for t in ok)
        assert (draugur.pos - cpos).length() == pytest.approx(best)
        for e in exempt:
            assert e.pos == cpos            # Sending og Skuggabaldur ekki fluttar
        game.events.flush()
        assert len(returned) == 1
        ev = returned[0]
        assert ev["enemy_id"] == "draugur" and ev["room"] == room.index
        assert ev["from_pos"] == cpos and ev["to_pos"] == draugur.pos
        assert run.rng.getstate() == rng_state
        for _ in range(2 * n):
            net.update(FIXED_DT)
        game.events.flush()
        assert len(returned) == 1
        assert all(e.pos == cpos for e in exempt)
    finally:
        game.close()


def test_net_timer_resets_inside_and_when_fight_ends():
    game, run, room, director, cpos = _stray_setup()
    try:
        draugur = add_enemy(run, "draugur", cpos, director=director)
        returned = _record(game)
        net = ConfinementNet(run)
        n = _steps(stray_ms())
        inside = open_tile_center(run, room.center_px(), room)
        for _ in range(n - 1):
            net.update(FIXED_DT)
        assert net.out_ms(draugur) == pytest.approx((n - 1) * STEP_MS)
        place(draugur, inside)              # aftur inni: teljarinn núllast
        net.update(FIXED_DT)
        assert net.out_ms(draugur) == 0
        place(draugur, cpos)
        for _ in range(n - 1):
            net.update(FIXED_DT)
        assert draugur.pos == cpos          # nýr teljari, ekki fluttur enn
        director.active = False             # bardaganum lýkur: öllum teljurum hent
        net.update(FIXED_DT)
        assert net.out_ms(draugur) == 0
        director.active = True
        for _ in range(n - 1):
            net.update(FIXED_DT)
        assert draugur.pos == cpos
        net.reset()                         # ný hæð
        assert net.out_ms(draugur) == 0
        game.events.flush()
        assert returned == []
        # Dauð vera er aldrei flutt.
        draugur.alive = False
        assert not net.relocate(draugur)
    finally:
        game.close()


def test_net_does_nothing_without_fight():
    game = _new_game()
    try:
        run = new_run(game, biome=1, seed=1)
        assert not run.director.active
        room = next(r for r in run.floor.rooms if r.type == "combat")
        corridor, _door = _corridor_tile(run, room)
        cpos = _tile_center(corridor)
        e = add_enemy(run, "draugur", cpos, director=run.director)
        net = ConfinementNet(run)
        for _ in range(2 * _steps(stray_ms())):
            net.update(FIXED_DT)
        assert e.pos == cpos
        assert not net.relocate(e)          # ekkert herbergi bardaga
    finally:
        game.close()


# ── (d) Öskur Nátttröllsins ───────────────────────
def test_roar_snuffs_only_hall_braziers_real_floor():
    game = _new_game()
    try:
        run, troll = boss_hall(game, biome=1)
        hall = run.hall_braziers()
        others = [b for b in run.braziers if all(b is not h for h in hall)]
        assert hall and others
        for b in run.braziers:
            b.snuff()
        inside, outside = hall[0], others[0]
        inside.ignite()
        outside.ignite()
        protect(run)
        step(game)
        assert inside.lit and outside.lit
        force_pattern(troll, "roar")
        states = []
        for _ in range(_steps(troll.pattern_cfg("roar")["tele"]) + 10):
            protect(run)
            step(game)
            states.append(troll.fsm.state)
            if troll.fsm.state == "active":
                break
        assert "active" in states
        assert not inside.lit
        assert outside.lit
    finally:
        game.close()


# ── Samsetningarpróf (standast eftir S-línurnar í states/run.py) ──
def test_fight_member_in_other_room_is_awake():
    game, run, room, director = _fight(1, 1, 0)
    try:
        assert run.room is room
        other = next(r for r in run.floor.rooms if r is not room and r.type == "combat")
        pos = open_tile_center(run, other.center_px(), other)
        member = add_enemy(run, "draugur", pos, director=director)
        stranger = add_enemy(run, "draugur", pos)
        assert run.floor.room_at(member.pos) is other
        assert run._awake(member, run.room)         # vera virks bardaga sefur aldrei
        assert not run._awake(stranger, run.room)   # aðrar verur sofa eins og áður
    finally:
        game.close()


def test_run_wires_confinement_net():
    game, run, room, director, cpos = _stray_setup()
    try:
        net = run.confinement
        assert isinstance(net, ConfinementNet)
        assert run.watchdog.relocate == net.relocate
        draugur = add_enemy(run, "draugur", cpos, director=director)
        returned = _record(game)
        for _ in range(_steps(stray_ms()) + 5):
            protect(run)
            step(game)
            if run.floor.room_at(draugur.pos) is room:
                break
        game.events.flush()
        assert run.floor.room_at(draugur.pos) is room
        assert len(returned) == 1 and returned[0]["enemy_id"] == "draugur"
        net._out_ms[draugur] = 1.0
        run._reset_floor_objects()                  # ný hæð: reset()
        assert net.out_ms(draugur) == 0
    finally:
        game.close()
