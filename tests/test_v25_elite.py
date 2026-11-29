"""v3 · V25 (PLAN-V3.md, V25): Elite-afbrigði með reglu (3 → 9).

Reglurnar eru prófaðar á ALVÖRU hæð í ALVÖRU Elite-herbergi (hurðirnar læstar,
WaveDirector spawnar afbrigðið), afbrigðið þvingað með `ctx.floor_elites`. Þvinguð
hreyfing (burður Vatnanykurs, innsog Gáttaþefs, stökk Fjalla-Eyvindar) er prófuð við
læstar dyr og í hornum, 200 sinnum: staðan er aldrei á vegg-tile og alltaf í herberginu.
Tölur koma úr `config.ELITE_VARIANTS` (ekki bókstafir); aðeins reglurnar (1 eða 2 damage,
viðvörun ≥ 400 ms) eru bókstafir.

Kóðabútar V25 í sameiginlegum skrám (states/run.py: spawn_enemy velur ELITE_CLASSES;
entities/enemies/base.py: enemy_killed ber variant) eru settir inn í samsetningu. Þar til
þá setur fixture `_v25_snippets` sömu bútana (orðrétt eins og í skýrslu pakkans) með
monkeypatch; eftir samsetningu gerir hún ekkert.
"""

import inspect
import math
import random
from types import SimpleNamespace

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import config, content, guide, strings
from solhvorf.combat.collision import circle_hits_wall
from solhvorf.config import ELITE, ENEMIES, FIXED_DT, TILE
from solhvorf.entities.enemies import ENEMY_CLASSES
from solhvorf.entities.enemies import base as enemy_base
from solhvorf.entities.enemies.v25_elites import (
    ELITE_CLASSES, ELITE_SALT, EscortDraugur, choose_floor_elite, default_variant,
    floor_variants, push_within, variant_cfg)
from solhvorf.entities.enemies.tilberamodir import EscortTilberi
from solhvorf.entities.props import Gate
from solhvorf.meta import unlocks as U
from solhvorf.meta.save import default_save
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import (new_run, open_tile_center, protect, put_player, room_of,
                                  set_oil, step)
from solhvorf.states import run as run_mod
from solhvorf.states.run_parts import SHADOW_ID
from solhvorf.world.variety import pick, variety_on

V = config.ELITE_VARIANTS
DEFAULTS = {1: "mori", 2: "vatnanykur", 3: "leppaludi"}
STEP_MS = FIXED_DT * 1000.0
REPS = 200


# ══ Kóðabútar V25 (fram að samsetningu) ═══════════
def _v25_spawn_enemy(self, enemy_id, pos, elite=False):
    """Ný vera í spawn_queue; fer í enemies (og entities) í lok skrefs (kafli 24).
    V22: enemy_spawned (hljóðið spawn), ekki fyrir Skuggabaldur."""
    # ── V25 ── Elite-afbrigði (auðkenni í ELITE_CLASSES) fær sinn klasa; enemy_spawned
    # ber enemy_id grunnverunnar og variant (eins og enemy_killed)
    classes = ELITE_CLASSES if elite and enemy_id in ELITE_CLASSES else ENEMY_CLASSES
    enemy = classes[enemy_id](self, Vector2(pos), biome_index=self.ctx.biome_index,
                              elite=elite)
    self.spawn_queue.append(enemy)
    if enemy_id != SHADOW_ID:                       # ── V22 ──
        self._emit("enemy_spawned", enemy_id=enemy.enemy_id, pos=Vector2(pos),
                   variant=getattr(enemy, "variant_id", None))
    return enemy


def _v25_die(self, source=None):
    if self.dead:
        return
    enemy_base.Actor.die(self, source)
    self.cancel_attack()
    self.death_ms = 0.0
    self._emit("enemy_killed", enemy_id=self.enemy_id, elite=self.elite, lit=self.lit,
               had_loot=self.has_loot, pos=Vector2(self.pos),
               variant=getattr(self, "variant_id", None))       # ── V25 ──
    self.drop_loot()


@pytest.fixture(autouse=True)
def _v25_snippets(monkeypatch):
    if "ELITE_CLASSES" not in run_mod.RunState.spawn_enemy.__globals__:
        monkeypatch.setattr(run_mod.RunState, "spawn_enemy", _v25_spawn_enemy)
    if "variant" not in inspect.getsource(enemy_base.Enemy.die):
        monkeypatch.setattr(enemy_base.Enemy, "die", _v25_die)
    yield


# ══ Hjálparföll ═══════════════════════════════════
def _fake_game(history=0, gating=False, unlocks=(), fresh=()):
    save = default_save()
    save["run_history"] = [{"result": "death"} for _ in range(history)]
    um = U.UnlockManager(None, save, None, gating)
    meta = save["meta"]
    for vid in unlocks:
        meta["unlocks"].append(U.key_of("elite", vid))
    for vid in fresh:
        meta["unlocks_next"].append(U.key_of("elite", vid))
    return SimpleNamespace(gating=gating, unlocks=um, save_data=save)


def _record(game, *names):
    log = []
    for name in names:
        game.events.subscribe(name, lambda _n=name, **d: log.append((_n, d)))
    return log


def _elite_fight(variant, seed=None, oil=100, keep_wave=False):
    """Nýr leikur á hæð afbrigðisins, afbrigðið þvingað, Sunna gengur inn í Elite-
    herbergið og hurðirnar læsast. Skilar (game, run, room, elite). Bylgjunni er hent
    (nema keep_wave) svo reglan ein sé prófuð; Elite-veran helst í director.enemies."""
    floor = variant_cfg(variant)["floor"]
    game = _new_game()
    kw = {} if seed is None else {"seed": seed}
    run = new_run(game, biome=floor, **kw)
    run.ctx.floor_elites = {floor: variant}
    room = room_of(run, "elite")
    protect(run, oil=oil)
    put_player(run, open_tile_center(run, room.center_px(), room))
    elite = None
    for _ in range(240):
        step(game)
        protect(run)
        elite = next((e for e in run.director.enemies if e.elite and e.alive), None)
        if elite is not None:
            break
    assert elite is not None, variant
    assert type(elite) is ELITE_CLASSES[variant]
    assert all(g.closed for g in run.room_gates[room.index])
    if not keep_wave:
        d = run.director
        for e in d.enemies:
            if not e.elite:
                e.alive = False
        d.enemies = [elite]
        d.pending = []
        d.waves = []
        step(game)
    return game, run, room, elite


def _open_tiles(run, room):
    floor = run.floor
    return [t for t in room.interior_tiles()
            if floor.is_floor_tile(*t) and not floor.is_wall(*t)]


def _center(t):
    return Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)


def _fits(run, pos, r):
    return not circle_hits_wall(run.floor.is_wall, pos.x, pos.y, r)


def _door_tiles(run, room):
    return [t for g in run.room_gates[room.index] for t in g.tiles]


def _edge_tiles(run, room):
    """Gólf-tiles herbergisins sem liggja að vegg eða læstum dyrum (horn og dyr fyrst)."""
    floor = run.floor
    doors = set(_door_tiles(run, room))
    out = []
    for t in _open_tiles(run, room):
        n = [(t[0] + dx, t[1] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        walls = sum(1 for u in n if floor.is_wall(*u))
        near_door = any(u in doors for u in n)
        if walls >= 2 or near_door:
            out.append(t)
    return out


def _safe(run, room, pos, r):
    """Staðan er í herberginu, ekki á vegg-tile og hringurinn (−1 px) snertir ekki vegg."""
    floor = run.floor
    t = floor.tile_at(pos)
    return (room.contains_tile(*t) and not floor.is_wall(*t)
            and not circle_hits_wall(floor.is_wall, pos.x, pos.y, max(0.0, r - 1.0)))


def _place(e, pos):
    e.pos = Vector2(pos)
    e.prev_pos = Vector2(pos)


def _until(game, run, cond, limit):
    for i in range(limit):
        if cond():
            return i
        step(game)
        protect(run)
    return None


# ══ Val afbrigðis (world/variety.py) ═══════════════
def test_variety_on_needs_a_finished_run():
    assert not variety_on(None)
    assert not variety_on(_fake_game(0))
    assert variety_on(_fake_game(1))
    assert variety_on(SimpleNamespace(game=_fake_game(1)))
    assert pick(5, 1, ELITE_SALT, []) is None
    assert pick(5, 1, ELITE_SALT, ["a", "b"]) == pick(5, 1, ELITE_SALT, ["a", "b"])


def test_tables_nine_variants_three_per_floor():
    assert set(V) == set(ELITE_CLASSES) and len(V) == 9
    for floor, default in DEFAULTS.items():
        vids = floor_variants(floor)
        assert len(vids) == 3 and vids[0] == default == default_variant(floor)
        assert ELITE["names"][floor][0] == V[default]["base"]       # ELITE óbreytt
    for vid, entry in V.items():
        cls = ELITE_CLASSES[vid]
        assert cls.variant_id == vid and cls.enemy_id == entry["base"]
        assert vid not in ENEMY_CLASSES or vid in ("tilberamodir", "gattathefur")
        assert vid in strings.ELITE_VARIANTS and strings.ELITE_VARIANTS[vid]["banner"]
    assert V["giljagaur"]["hp_mult"] == 4
    assert all(V[v]["hp_mult"] == ELITE["hp_mult"] for v in V if v != "giljagaur")


def test_new_save_gets_the_three_defaults():
    game = _fake_game(0, gating=False)
    gated = _fake_game(0, gating=True, unlocks=list(V), fresh=["eyvindur"])
    for seed in range(1000):
        for floor, default in DEFAULTS.items():
            assert choose_floor_elite(game, seed, floor) == default
            assert choose_floor_elite(gated, seed, floor) == default


def test_new_save_real_floors_spawn_defaults():
    for floor, default in DEFAULTS.items():
        game = _new_game()
        run = new_run(game, biome=floor)
        assert run.floor_elite() == default
        game.close()


def test_selection_uniform_when_variety_on():
    game = _fake_game(1, gating=False)
    n = 3000
    for floor in DEFAULTS:
        counts = {}
        for seed in range(n):
            vid = choose_floor_elite(game, seed, floor)
            counts[vid] = counts.get(vid, 0) + 1
        assert set(counts) == set(floor_variants(floor))
        for vid, c in counts.items():
            assert abs(c / n - 1 / 3) <= 0.05, (floor, vid, c)


def test_locked_variants_never_with_gating():
    game = _fake_game(3, gating=True)
    for seed in range(1000):
        for floor, default in DEFAULTS.items():
            assert choose_floor_elite(game, seed, floor) == default
    one = _fake_game(3, gating=True, unlocks=["eyvindur"])
    got = {choose_floor_elite(one, s, 1) for s in range(400)}
    assert got == {"mori", "eyvindur"}
    assert {choose_floor_elite(one, s, 2) for s in range(400)} == {"vatnanykur"}


def test_fresh_variant_goes_first():
    game = _fake_game(1, gating=True, unlocks=["giljagaur", "finngalkn"], fresh=["giljagaur"])
    for seed in range(200):
        assert choose_floor_elite(game, seed, 3) == "giljagaur"
        assert choose_floor_elite(game, seed, 2) in ("vatnanykur", "finngalkn")


def test_six_variants_open_with_achievements():
    expected = {"eyvindur": "first_night", "tilberamodir": "thief_caught",
                "myvatnsskotta": "knitting", "finngalkn": "untouched", "giljagaur": "floor3",
                "gattathefur": "solstice"}
    for vid, aid in expected.items():
        assert U.aid_of("elite", vid) == aid
        assert U.item_name("elite", vid) == strings.ELITE_VARIANTS[vid]["name"]
    for vid in DEFAULTS.values():
        assert U.aid_of("elite", vid) is None
    assert content.REGISTRY.unlocks[("enemy", "tilberamodir")] is None
    assert content.REGISTRY.unlocks[("enemy", "gattathefur")] is None


def test_variety_does_not_touch_run_rng():
    game = _new_game()
    run = new_run(game)
    state = run.rng.getstate()
    run.ctx.floor_elites = {}
    game.save_data["run_history"] = [{"result": "death"}]
    run.floor_elite()
    assert run.rng.getstate() == state
    game.close()


# ══ Nýju verurnar ══════════════════════════════════
def test_new_elites_have_cards():
    for eid in ("tilberamodir", "gattathefur"):
        card = content.REGISTRY.cards[("enemy", eid)]
        assert len(card) == 2 and all(card)
        assert guide.card_text(f"e:{eid}") == {"title": card[0], "line": card[1]}
        cfg = ENEMIES[eid]
        assert cfg["threat"] == 0
        assert all(eid not in pool for pool in config.WAVES["pools"].values())
        assert strings.ENEMY_NAMES[eid] == strings.ELITE_VARIANTS[eid]["name"]
    assert ENEMIES["tilberamodir"]["biome"] == 1 and ENEMIES["gattathefur"]["biome"] == 3
    from solhvorf.sprites import EXTRA_SPRITES
    for eid, size in (("tilberamodir", 24), ("gattathefur", 16)):
        grid = EXTRA_SPRITES[eid]["grid"]
        assert len(grid) == size and all(len(row) == size for row in grid)
        assert any("*" in row for row in grid)


def _player_damage_keys(d):
    return [k for k in d if (k == "damage" or k.endswith("_damage"))
            and not k.startswith("enemy_") and "mult" not in k]


def _warning_keys(d):
    return [k for k in d if k == "windup_ms" or k.endswith("warn_ms")]


def test_variant_damage_1_or_2_and_warnings_400():
    tables = [V[v] for v in V] + [ENEMIES["tilberamodir"], ENEMIES["gattathefur"]]
    for t in tables:
        for k in _player_damage_keys(t):
            assert t[k] in (1, 2), (k, t[k])
        for k in _warning_keys(t):
            assert t[k] >= 400, (k, t[k])
    for v in V:                                 # damage grunnveranna sem afbrigðin erfa
        base = ENEMIES[V[v]["base"]]
        assert all(base[k] in (0, 1, 2) for k in _player_damage_keys(base)), v
    assert ENEMIES["tilberamodir"]["damage"] == 1 and ENEMIES["gattathefur"]["damage"] == 2


def test_hp_of_every_variant():
    for vid, entry in V.items():
        floor = entry["floor"]
        e = ELITE_CLASSES[vid](SimpleNamespace(floor=None), (0, 0), biome_index=floor,
                               elite=True)
        base = enemy_base.enemy_hp(ENEMIES[entry["base"]], floor)
        assert e.max_hp == e.hp == max(1, round(base * entry["hp_mult"])), vid
        assert e.radius == pytest.approx(ENEMIES[entry["base"]]["radius"] * ELITE["size_mult"])
    assert ELITE_CLASSES["mori"](SimpleNamespace(floor=None), (0, 0), 1, True).max_hp == 53
    assert ELITE_CLASSES["vatnanykur"](SimpleNamespace(floor=None), (0, 0), 2, True).max_hp \
        == 132
    lep = ELITE_CLASSES["leppaludi"](SimpleNamespace(floor=None), (0, 0), 3, True)
    assert lep.max_hp == 242 and lep.sprite == "leppaludi"
    gil = ELITE_CLASSES["giljagaur"](SimpleNamespace(floor=None), (0, 0), 3, True)
    assert gil.max_hp == round(enemy_base.enemy_hp(ENEMIES["stufur"], 3) * 4)


def test_unlit_new_elites_draw_only_eyes():
    game = _new_game()
    try:
        for biome, eid in ((1, "tilberamodir"), (3, "gattathefur")):
            run = new_run(game, biome=biome)
            protect(run)
            set_oil(run, 1)
            start = run.floor.start_room
            for b in run.braziers:
                if b.lit:
                    b.snuff()
            p = run.player.pos
            spot = None
            for t in _open_tiles(run, start):
                c = _center(t)
                if 60 <= (c - p).length() <= 150 and run.floor.tile_at(c) in run.visible:
                    spot = c
                    break
            assert spot is not None
            e = ELITE_CLASSES[eid](run, spot, biome_index=biome, elite=True)
            run.spawn_queue.append(e)
            run._flush_spawn_queue()
            if hasattr(e, "send_left_ms"):
                e.send_left_ms = 1e9
            step(game, 2)
            run._update_sight()
            assert not e.lit and e.seen(), eid
            main = pygame.Surface(config.VIEW)
            main.fill((0, 0, 0))
            cam = run.camera.offset(1.0)
            e.draw(main, cam, 1.0)
            assert pygame.mask.from_threshold(main, (0, 0, 0), (1, 1, 1, 255)).count() == \
                config.VIEW[0] * config.VIEW[1], eid
            em = pygame.Surface(config.VIEW)
            em.fill((0, 0, 0))
            e.draw_emissive(em, cam, 1.0)
            from solhvorf.render.assets import sprite_data
            eye = pygame.Color(sprite_data(eid)["eye"])
            n_eyes = pygame.mask.from_threshold(em, (eye.r, eye.g, eye.b),
                                                (1, 1, 1, 255)).count()
            nonblack = config.VIEW[0] * config.VIEW[1] - pygame.mask.from_threshold(
                em, (0, 0, 0), (1, 1, 1, 255)).count()
            assert n_eyes > 0 and nonblack == n_eyes, eid
    finally:
        game.close()


# ══ Reglurnar á alvöru hæð ═════════════════════════
def test_mori_escorts_rise_after_6000_not_after_mori_death():
    game, run, room, mori = _elite_fight("mori")
    v = V["mori"]
    try:
        step(game, 2)
        escorts = [e for e in mori.escort_slots if e is not None]
        assert len(escorts) == v["escorts"]
        assert all(isinstance(e, EscortDraugur) and e.extra and e.enemy_id == "draugur"
                   for e in escorts)
        assert not any(e in run.director.enemies for e in escorts)
        assert all(e in run.ctx.escorts for e in escorts)
        first = escorts[0]
        first.take_damage(10000)
        n0 = len(run.pickups)
        steps_rise = round(v["rise_ms"] / STEP_MS)
        steps_warn = round((v["rise_ms"] - v["rise_warn_ms"]) / STEP_MS)
        step(game, steps_warn - 4)
        protect(run)
        assert mori.escort_slots[0] is None and not mori.rising()
        step(game, 8)
        protect(run)
        assert mori.rising()                                     # viðvörunin
        step(game, steps_rise - steps_warn - 8 + 6)        # timinn byrjar i naesta skrefi
        protect(run)
        risen = mori.escort_slots[0]
        assert risen is not None and risen is not first and risen.alive and risen.extra
        assert len(run.pickups) == n0                            # fylgdarmaður: ekkert herfang
        # Drepinn aftur og Móri fellur á undan: enginn rís, allir hverfa
        risen.take_damage(10000)
        step(game, 2)
        log = _record(game, "enemy_killed")
        others = [e for e in mori.escort_slots if e is not None]
        mori.take_damage(10000)
        step(game, steps_rise + 10)
        assert all(not e.alive for e in others)
        assert not any(getattr(e, "extra", False) and e.alive for e in run.enemies)
        assert [d["elite"] for n, d in log] == [True]            # aðeins Móri
    finally:
        game.close()


def test_eyvindur_three_stones_fan_and_side_leap():
    game, run, room, ey = _elite_fight("eyvindur")
    v = V["eyvindur"]
    try:
        tiles = _open_tiles(run, room)
        c = Vector2(room.center_px())
        best = min(tiles, key=lambda t: (_center(t) - c).length_squared())
        _place(ey, _center(best))
        put_player(run, open_tile_center(run, ey.pos + Vector2(0, 110), room))
        protect(run)
        ey._aim_at_player()
        before = {id(p) for p in run.projectiles.active}
        ey.fsm.set_state("attack")
        stones = [p for p in run.projectiles.active if id(p) not in before and p.alive]
        assert len(stones) == v["stones"]
        angles = sorted(math.degrees(math.atan2(p.velocity.y, p.velocity.x)) for p in stones)
        assert angles[-1] - angles[0] == pytest.approx(v["fan_deg"], abs=0.01)
        assert all(p.damage in (1, 2) for p in stones)
        start = Vector2(ey.pos)
        to_p = run.player.pos - start
        steps = _until(game, run, lambda: ey.fsm.state not in ("attack", "leap"),
                       round(4 * v["leap_ms"] / STEP_MS))
        assert steps is not None
        moved = ey.pos - start
        assert moved.length() == pytest.approx(v["leap_px"], abs=6)
        assert abs(moved.normalize().dot(to_p.normalize())) < 0.2         # til hliðar
        assert _safe(run, room, ey.pos, ey.radius)
    finally:
        game.close()


def test_tilberamodir_sends_tilberar_and_loot_heals_her():
    game, run, room, mom = _elite_fight("tilberamodir")
    v = V["tilberamodir"]
    try:
        assert mom.cfg["speed"] == 0
        p = run.player
        p.lantern.drain_mult = 0.0
        put_player(run, open_tile_center(run, mom.pos + Vector2(0, 80), room))
        protect(run)
        _until(game, run, lambda: mom.escorts, round((v["first_send_ms"] + 200) / STEP_MS))
        assert len(mom.escorts) == 1
        t = mom.escorts[0]
        assert isinstance(t, EscortTilberi) and t.extra and t.mother is mom
        assert t not in run.director.enemies
        step(game, round(v["send_ms"] * 3 / STEP_MS))
        protect(run)
        assert len(mom.living_escorts()) <= v["max_escorts"]
        # Þýfi: Tilberi með lýsi kemst til hennar og læknar hana um heal
        mom.hp = mom.max_hp - 50
        thief = mom.living_escorts()[0]
        thief.has_loot = True
        thief.stolen = 15.0
        thief.fsm.set_state("flee")
        _place(thief, mom.pos + Vector2(mom.radius + thief.radius, 0))
        hp0 = mom.hp
        step(game, 2)
        protect(run)
        assert mom.hp == hp0 + v["heal"] and not thief.alive
        # Hún slær frá sér innan strike_range
        put_player(run, mom.pos + Vector2(v["strike_range"] - 6, 0))
        protect(run)
        attacks = []
        for _ in range(10):
            step(game)
            protect(run)
            attacks = [a for a in run.collision.attacks if a.source is mom]
            if attacks:
                break
        assert attacks
        a = attacks[0]
        assert a.shape == "circle" and a.radius == v["strike_radius"]
        assert a.telegraph_ms == v["strike_warn_ms"] >= 400 and a.damage == 1
    finally:
        game.close()


def test_vatnanykur_carries_sunna_to_the_wall_and_dash_frees():
    game, run, room, nyk = _elite_fight("vatnanykur")
    try:
        floor = run.floor
        p = run.player
        tiles = _open_tiles(run, room)
        # Lína: Nykur, Sunna 40 px framar, og vegg-tile minnst 60 px lengra
        found = None
        for t in tiles:
            for d in (Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)):
                a = _center(t)
                b = a + d * 40
                if not all(_fits(run, a + d * k, nyk.radius) for k in range(0, 101, 2)):
                    continue
                if not _fits(run, b, p.radius):
                    continue
                if not room.contains_tile(*floor.tile_at(b)):
                    continue
                far = b + d * 60
                if not all(room.contains_tile(*floor.tile_at(b + d * k)) and
                           not floor.is_wall(*floor.tile_at(b + d * k))
                           for k in range(0, 61, 4)):
                    continue
                found = (a, b, d)
                break
            if found:
                break
        assert found is not None
        a, b, d = found
        for attempt in ("wall", "dash"):
            _place(nyk, a)
            put_player(run, b)
            p.iframes_ms = 0.0
            p.hp = p.max_hp
            nyk.stun_ms = 0.0
            nyk.charge_dir = Vector2(d)
            nyk.fsm.set_state("charge")
            start = Vector2(p.pos)
            hp0 = p.hp
            carried = False
            for i in range(120):
                if attempt == "dash" and nyk.carrying and not carried:
                    carried = True
                    p.dash_cooldown_ms = 0.0
                    p.move_input = Vector2(-d.y, d.x)
                    assert p.dash()
                    at_dash = Vector2(p.pos)
                if nyk.carrying:
                    carried = True
                nyk.update(FIXED_DT)
                assert _safe(run, room, p.pos, p.radius)
                if nyk.fsm.state != "charge":
                    break
            assert carried and hp0 - p.hp == ENEMIES["nykur"]["damage"]
            if attempt == "wall":
                assert (p.pos - start).dot(d) > 30                 # borin með honum
                assert nyk.fsm.state == "stunned" and not nyk.carrying
            else:
                assert not nyk.carrying
                assert (p.pos - at_dash).dot(d) < 12               # losnaði
    finally:
        game.close()


def test_myvatnsskotta_cloud_follows_and_blinks_faster():
    game, run, room, sk = _elite_fight("myvatnsskotta")
    v = V["myvatnsskotta"]
    try:
        assert sk.cfg["blink_cd_ms"] == v["blink_cd_ms"]
        assert ENEMIES["skotta"]["blink_cd_ms"] == 4000         # grunnveran óbreytt
        sk.cast_pos = Vector2(run.player.pos)
        sk.enter_cast()
        zone = sk.clouds[0]
        assert zone in run.zones
        put_player(run, open_tile_center(run, zone.pos + Vector2(70, 0), room))
        protect(run)
        sk.fsm.add("hold", update=lambda dt: None)
        sk.fsm.set_state("hold")
        d0 = (run.player.pos - zone.pos).length()
        n = 30
        step(game, n)
        d1 = (run.player.pos - zone.pos).length()
        assert d0 - d1 == pytest.approx(v["cloud_follow_speed"] * n * FIXED_DT, abs=0.6)
    finally:
        game.close()


def test_finngalkn_sweeps_and_mirror_flare_stuns():
    game, run, room, fg = _elite_fight("finngalkn")
    v = V["finngalkn"]
    try:
        put_player(run, open_tile_center(run, fg.pos + Vector2(70, 0), room))
        protect(run)
        fg.cooldown_left_ms = 0.0
        fg.blind_ms = 0.0
        fg.fsm.set_state("windup")
        w = fg.warning
        assert w.shape == "sector" and w.arc_deg == v["sweep_deg"]
        assert w.telegraph_ms == v["windup_ms"] >= 400 and w.damage == 0
        assert fg.threat_shapes() == [w]
        _until(game, run, lambda: fg.fsm.state == "attack", round(v["windup_ms"] / STEP_MS) + 4)
        assert fg.fsm.state == "attack"
        a0 = math.degrees(math.atan2(fg.aim_dir.y, fg.aim_dir.x))
        beam = fg.beam
        assert beam is not None and beam.damage in (1, 2)
        _until(game, run, lambda: fg.fsm.state != "attack", round(v["sweep_ms"] / STEP_MS) + 4)
        sweep = (math.degrees(math.atan2(fg.aim_dir.y, fg.aim_dir.x)) - a0 + 180) % 360 - 180
        assert abs(sweep) == pytest.approx(v["sweep_deg"], abs=3)
        # Spegilmynd: Blossi innan mirror_px meðan það miðar
        step(game, round(3000 / STEP_MS))
        protect(run)
        _place(fg, fg.pos)
        put_player(run, open_tile_center(run, fg.pos + Vector2(v["mirror_px"] - 20, 0), room))
        protect(run)
        fg.blind_ms = 0.0
        fg.stun_ms = 0.0
        fg.cooldown_left_ms = 0.0
        fg.fsm.set_state("windup")
        hp0 = fg.hp
        fg.on_flare()
        assert fg.stun_ms == pytest.approx(v["mirror_stun_ms"])
        assert hp0 - fg.hp == v["mirror_hit"] and fg.warning is None
    finally:
        game.close()


def test_leppaludi_two_slams_then_rest_takes_double():
    game, run, room, lep = _elite_fight("leppaludi")
    v = V["leppaludi"]
    try:
        put_player(run, open_tile_center(run, lep.pos + Vector2(30, 0), room))
        protect(run)
        lep.fsm.set_state("windup")
        radii, warns = [], []
        prev = None
        for _ in range(round((2 * v["slam_warn_ms"] + 800) / STEP_MS)):
            w = lep.warning
            if w is not None and w is not prev:
                prev = w
                radii.append(w.radius)
                warns.append(w.telegraph_ms)
            step(game)
            protect(run)
            if lep.fsm.state == "rest":
                break
        assert radii == list(v["slam_radii"]) and all(t == v["slam_warn_ms"] >= 400
                                                      for t in warns)
        assert lep.resting()
        hp0 = lep.hp
        run.collision.deal_damage(lep, 10, source=run.player)
        assert hp0 - lep.hp == 10 * v["rest_vulnerable_mult"]
        _until(game, run, lambda: not lep.resting(), round(v["rest_ms"] / STEP_MS) + 30)
        protect(run)
        assert not lep.resting() and lep.vulnerable_mult == 1.0
        hp1 = lep.hp
        run.collision.deal_damage(lep, 10, source=run.player)
        assert hp1 - lep.hp == 10
    finally:
        game.close()


def test_gattathefur_pulls_sunna_60px_then_bites():
    game, run, room, g = _elite_fight("gattathefur")
    v = V["gattathefur"]
    try:
        tiles = _open_tiles(run, room)
        p = run.player
        found = None
        for t in tiles:
            a = _center(t)
            for d in (Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)):
                b = a + d * 80
                if all(_fits(run, a + d * k, max(g.radius, p.radius)) and
                       room.contains_tile(*run.floor.tile_at(a + d * k))
                       for k in range(0, 81, 4)):
                    found = (a, b)
                    break
            if found:
                break
        assert found is not None
        a, b = found
        _place(g, a)
        put_player(run, b)
        protect(run)
        g.cooldown_left_ms = 0.0
        g.fsm.set_state("sniff")
        assert g.sniff is not None and g.sniff.damage == 0
        assert not any(x.source is g for x in run.collision.attacks)     # meiðir ekki
        start = Vector2(p.pos)
        for _ in range(round(v["sniff_ms"] / STEP_MS) + 2):
            p.move_input = Vector2(0, 0)
            g.update(FIXED_DT)
            if g.fsm.state != "sniff":
                break
        pulled = (p.pos - start).length()
        assert pulled == pytest.approx(v["pull_px"], abs=2)
        assert (p.pos - start).dot(g.pos - start) > 0                   # að honum
        g.update(FIXED_DT)
        bite = [x for x in run.collision.attacks if x.source is g]
        assert bite and bite[0].radius == v["bite_radius"]
        assert bite[0].telegraph_ms == v["bite_warn_ms"] >= 400 and bite[0].damage == 2
    finally:
        game.close()


def test_gattathefur_sniff_is_not_red():
    from solhvorf.entities.enemies import gattathefur as gm
    assert pygame.Color(gm.SNIFF_COLOR) != pygame.Color(config.COLORS["danger"])
    c = pygame.Color(gm.SNIFF_COLOR)
    assert not (c.r > c.g + 40 and c.r > c.b + 40)


def _hidden_giljagaur():
    """Giljagaur í gili utan ljóss á alvöru hæð (fyrsta seed þar sem hann felur sig)."""
    for seed in [None] + list(range(1, 12)):
        game, run, room, gil = _elite_fight("giljagaur", seed=seed, oil=8)
        put_player(run, open_tile_center(run, room.center_px(), room))
        protect(run, oil=8)
        ok = _until(game, run, lambda: gil.hiding, round(6000 / STEP_MS))
        if ok is not None:
            return game, run, room, gil
        game.close()
    raise AssertionError("Giljagaur fann ekkert gil")


def _blank():
    s = pygame.Surface(config.VIEW)
    s.fill((0, 0, 0))
    return s


def _nonblack(s):
    return config.VIEW[0] * config.VIEW[1] - pygame.mask.from_threshold(
        s, (0, 0, 0), (1, 1, 1, 255)).count()


def test_giljagaur_hidden_untargetable_until_jump():
    v = V["giljagaur"]
    # (1) Í gili: ekkert teiknað, take_damage hafnað; fram eftir mest hide_max_ms
    game, run, room, gil = _hidden_giljagaur()
    try:
        floor = run.floor
        assert gil.is_gill(floor.tile_at(gil.pos), room) and not gil.lit
        assert gil.invulnerable and not gil.show_sprite()
        s, em = _blank(), _blank()
        cam = run.camera.offset(1.0)
        gil.draw(s, cam, 1.0)
        gil.draw_emissive(em, cam, 1.0)
        assert _nonblack(s) == 0 and _nonblack(em) == 0
        hp = gil.hp
        assert gil.take_damage(50) is False and gil.hp == hp
        assert (gil.pos - run.player.pos).length() > v["reveal_px"]
        n = _until(game, run, lambda: not gil.hiding, round(v["hide_max_ms"] / STEP_MS) + 3)
        assert n is not None and n * STEP_MS <= v["hide_max_ms"] + 2 * STEP_MS
        assert gil.fsm.state in ("ambush", "seek")
    finally:
        game.close()
    # (2) Sunna innan reveal_px: hann kemur fram með viðvörun þar sem hún stóð
    game, run, room, gil = _hidden_giljagaur()
    try:
        tiles = _open_tiles(run, room)
        from solhvorf.combat.collision import has_los
        near = [t for t in tiles if 30 <= (_center(t) - gil.pos).length() <= v["reveal_px"] - 8
                and has_los(run.floor.is_wall, _center(t), gil.pos)]
        assert near
        put_player(run, _center(near[0]))
        protect(run, oil=8)
        target = Vector2(run.player.pos)
        step(game, 2)
        protect(run, oil=8)
        assert gil.fsm.state == "ambush" and not gil.invulnerable
        warn = [a for a in run.collision.attacks if a.source is gil]
        assert warn and warn[0].shape == "circle" and warn[0].radius == v["ambush_radius"]
        assert warn[0].telegraph_ms == v["ambush_warn_ms"] >= 400 and warn[0].damage == 1
        assert (warn[0].center - target).length() < 2.0
        _until(game, run, lambda: gil.fsm.state != "ambush",
               round(v["ambush_warn_ms"] / STEP_MS) + 12)
        assert gil.fsm.state == "seek" and gil.exposed_ms > 0
        assert _safe(run, room, gil.pos, gil.radius)
        hp = gil.hp
        assert gil.take_damage(5) and gil.hp == hp - 5           # særanlegur
    finally:
        game.close()
    # (3) Lampaljós á gilinu kallar hann fram
    game, run, room, gil = _hidden_giljagaur()
    try:
        run.player.lantern.light_mult = 10.0
        set_oil(run, 100)
        step(game, 2)
        assert not gil.hiding
    finally:
        game.close()


# ══ Þvinguð hreyfing við veggi og læstar dyr (200 endurtekningar) ══
def _picks(run, room, rng, n):
    edge = _edge_tiles(run, room)
    every = _open_tiles(run, room)
    doors = set(_door_tiles(run, room))
    door_adj = [t for t in every if any((t[0] + dx, t[1] + dy) in doors
                                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    out = []
    for i in range(n):
        pool = door_adj if (i % 3 == 0 and door_adj) else (edge if i % 3 == 1 else every)
        out.append(rng.choice(pool))
    return out, door_adj


def test_vatnanykur_carry_never_through_wall_or_locked_door():
    game, run, room, nyk = _elite_fight("vatnanykur")
    try:
        rng = random.Random(25)
        p = run.player
        tiles, door_adj = _picks(run, room, rng, REPS)
        assert door_adj and all(g.closed for g in run.room_gates[room.index])
        doors = _door_tiles(run, room)
        for i, t in enumerate(tiles):
            a = _center(t)
            if not _safe(run, room, a, nyk.radius):
                a = open_tile_center(run, a, room)
                if not _safe(run, room, a, nyk.radius):
                    continue
            if i % 2 == 0:
                goal = _center(rng.choice(doors))           # beint að læstum dyrum
            else:
                ang = rng.uniform(0, 2 * math.pi)
                goal = a + Vector2(math.cos(ang), math.sin(ang)) * 100
            d = goal - a
            if d.length_squared() <= 1:
                continue
            d = d.normalize()
            _place(nyk, a)
            put_player(run, a + d * (nyk.radius + p.radius - 1))
            if not _safe(run, room, p.pos, p.radius):
                put_player(run, a)
            nyk.charge_dir = d
            nyk.fsm.set_state("charge")
            nyk.carrying = True
            nyk.carry_room = room
            for _ in range(90):
                nyk.update(FIXED_DT)
                assert _safe(run, room, p.pos, p.radius), (i, p.pos)
                assert _safe(run, room, nyk.pos, nyk.radius), (i, nyk.pos)
                if nyk.fsm.state != "charge":
                    break
            nyk.stun_ms = 0.0
            nyk.fsm.set_state("chase")
    finally:
        game.close()


def test_gattathefur_pull_never_through_wall_or_locked_door():
    game, run, room, g = _elite_fight("gattathefur")
    v = V["gattathefur"]
    try:
        rng = random.Random(26)
        p = run.player
        tiles, door_adj = _picks(run, room, rng, REPS)
        every = _open_tiles(run, room)
        for i, t in enumerate(tiles):
            _place(g, _center(t))
            if not _safe(run, room, g.pos, g.radius):
                continue
            # Sunna í geiranum: innan sniff_range í herberginu (líka við dyr og í horni)
            cand = [u for u in every if (_center(u) - g.pos).length() <= v["sniff_range"]]
            put_player(run, _center(rng.choice(cand)))
            g.cooldown_left_ms = 0.0
            g.fsm.set_state("sniff")
            for _ in range(round(v["sniff_ms"] / STEP_MS) + 2):
                g.update(FIXED_DT)
                assert _safe(run, room, p.pos, p.radius), (i, p.pos)
                if g.fsm.state != "sniff":
                    break
            assert g.pulled_px <= v["pull_px"] + 1e-6
            g.cancel_attack()
            g.fsm.set_state("chase")
    finally:
        game.close()


def test_eyvindur_leap_never_through_wall_or_locked_door():
    game, run, room, ey = _elite_fight("eyvindur")
    v = V["eyvindur"]
    try:
        rng = random.Random(27)
        tiles, door_adj = _picks(run, room, rng, REPS)
        every = _open_tiles(run, room)
        leaps = 0
        for i, t in enumerate(tiles):
            _place(ey, _center(t))
            put_player(run, _center(rng.choice(every)))
            ey.fsm.set_state("leap")
            leaps += ey.leap_left > 0
            for _ in range(round(3 * v["leap_ms"] / STEP_MS)):
                ey.update(FIXED_DT)
                assert _safe(run, room, ey.pos, ey.radius), (i, ey.pos)
                if ey.fsm.state != "leap":
                    break
            ey.fsm.set_state("reposition")
        assert leaps > REPS // 2
    finally:
        game.close()


def test_push_within_refuses_to_leave_the_room():
    game, run, room, nyk = _elite_fight("vatnanykur")
    try:
        doors = _door_tiles(run, room)
        for g in run.room_gates[room.index]:
            g.open()                               # opnar dyr: herbergisreglan ein dugar
        t = doors[0]
        inside = min(_open_tiles(run, room), key=lambda u: (_center(u) - _center(t)).length())
        a = _center(inside)
        d = (_center(t) - a)
        new, blocked = push_within(run, a, run.player.radius, d * 3, room)
        assert room.contains_tile(*run.floor.tile_at(new))
    finally:
        game.close()


# ══ Fylgdarmenn, borðinn, dráp og blaðið ══════════
def test_escorts_vanish_with_elite():
    for vid in ("mori", "tilberamodir"):
        game, run, room, elite = _elite_fight(vid)
        try:
            run.player.lantern.drain_mult = 0.0
            if vid == "tilberamodir":
                _until(game, run, lambda: elite.escorts, round(
                    (V[vid]["first_send_ms"] + 100) / STEP_MS))
            else:
                step(game, 2)
            escorts = [e for e in run.ctx.escorts if e.alive]
            assert escorts and all(e.extra and e not in run.director.enemies for e in escorts)
            assert sum(e.threat for e in run.director.enemies if not e.elite) == 0
            n0 = len(run.pickups)
            log = _record(game, "enemy_killed")
            elite.take_damage(10000)
            step(game, 1)
            assert all(not e.alive for e in escorts)
            assert [d["elite"] for _n, d in log] == [True]
            drops = run.pickups[n0:]
            kinds = [p.kind for p in drops]
            own = 1 if ENEMIES[elite.enemy_id].get("silver") else 0
            assert kinds.count("heart") == 1                       # aðeins Elite-veran
            assert kinds.count("silver") == 1 + own and kinds.count("oil") <= 1
            assert [p.amount for p in drops if p.kind == "silver"].count(ELITE["silver"]) >= 1
        finally:
            game.close()
    # Herbergið hreinsað án þess að Elite deyi (t.d. varðhundurinn): fylgdarmenn hverfa líka
    game, run, room, mori = _elite_fight("mori")
    try:
        step(game, 2)
        escorts = [e for e in run.ctx.escorts if e.alive]
        assert escorts
        mori.alive = False
        _until(game, run, lambda: room.state == "cleared", 10)
        step(game, 1)
        assert room.state == "cleared" and all(not e.alive for e in escorts)
    finally:
        game.close()


def test_mori_banner_once_and_gone_before_clear():
    game = _new_game()
    try:
        run = new_run(game)
        assert run.floor_elite() == "mori"
        addon = run.addons.get("v25_elite")
        room = room_of(run, "elite")
        protect(run)
        put_player(run, open_tile_center(run, room.center_px(), room))
        text = strings.ELITE_VARIANTS["mori"]["banner"]
        assert text == "Móri · draugar rísa uns hann fellur"     # samsetning b6 (V29 A2)
        _until(game, run, lambda: run.hud.banner_text == text, 30)
        assert run.hud.banner_text == text and addon.shown == [text]
        mori = None
        _until(game, run, lambda: any(e.elite for e in run.director.enemies), 120)
        mori = next(e for e in run.director.enemies if e.elite)
        assert run.hud.banner_text == text
        mori.take_damage(10000)
        step(game, 1)
        assert run.hud.banner_text is None
        for _ in range(4000):
            step(game)
            protect(run)
            for e in list(run.director.enemies):
                if e.alive and not e.dead:
                    e.take_damage(10000)
            if room.state == "cleared":
                break
        assert room.state == "cleared"
        step(game, 2)
        assert run.hud.banner_text is None and addon.shown == [text]
    finally:
        game.close()


def test_combat_room_shows_no_elite_banner():
    game = _new_game()
    try:
        run = new_run(game)
        addon = run.addons.get("v25_elite")
        room = room_of(run, "combat")
        protect(run)
        put_player(run, open_tile_center(run, room.center_px(), room))
        step(game, 30)
        assert run.director.active and addon.shown == []
    finally:
        game.close()


def test_killed_carries_variant():
    game, run, room, mori = _elite_fight("mori")
    try:
        step(game, 2)
        log = _record(game, "enemy_killed", "enemy_spawned")
        escort = next(e for e in mori.escort_slots if e is not None)
        escort.take_damage(10000)
        mori.take_damage(10000)
        step(game, 1)
        kills = [d for n, d in log if n == "enemy_killed"]
        assert [(d["enemy_id"], d["variant"]) for d in kills] == [("draugur", None),
                                                                   ("draugur", "mori")]
        assert run.game.save_data["stats"]["kills_by_enemy"].get("draugur", 0) >= 2
    finally:
        game.close()


def test_page_drops_for_every_variant():
    from solhvorf.addons.staves import StavePage
    for vid in V:
        game, run, room, elite = _elite_fight(vid)
        try:
            pages0 = [p for p in run.props if isinstance(p, StavePage)]
            if hasattr(elite, "fsm") and getattr(elite, "hiding", False):
                elite.fsm.set_state("seek")
            elite.take_damage(100000)
            step(game, 2)
            pages = [p for p in run.props if isinstance(p, StavePage)]
            assert len(pages) == len(pages0) + 1, vid
        finally:
            game.close()


def test_spawn_enemy_base_ids_keep_base_class():
    game = _new_game()
    try:
        run = new_run(game)
        d = run.spawn_enemy("draugur", run.player.pos + Vector2(30, 0), elite=True)
        assert type(d) is ENEMY_CLASSES["draugur"] and d.max_hp == 53
        m = run.spawn_enemy("mori", run.player.pos + Vector2(-30, 0), elite=True)
        assert type(m) is ELITE_CLASSES["mori"] and m.enemy_id == "draugur"
        assert m.variant_id == "mori" and m.max_hp == 53
    finally:
        game.close()


def _pre_v25_spawn_enemy(self, enemy_id, pos, elite=False):
    """spawn_enemy eins og það var fyrir V25 (aðeins ENEMY_CLASSES)."""
    enemy = ENEMY_CLASSES[enemy_id](self, Vector2(pos), biome_index=self.ctx.biome_index,
                                    elite=elite)
    self.spawn_queue.append(enemy)
    if enemy_id != SHADOW_ID:
        self._emit("enemy_spawned", enemy_id=enemy_id, pos=Vector2(pos))
    return enemy


def test_snippet_detection_falls_back_to_base(monkeypatch):
    """spawn_enemy án ELITE_CLASSES (run.py fyrir samsetningu): Elite-herbergið spawnar
    grunnveruna og enginn borði sést (enginn KeyError á auðkenni afbrigðis)."""
    monkeypatch.setattr(run_mod.RunState, "spawn_enemy", _pre_v25_spawn_enemy)
    game = _new_game()
    try:
        run = new_run(game)
        assert run._elite_spawn_id() == ELITE["names"][1][0] and run.ctx.fight_elite is None
        room = room_of(run, "elite")
        protect(run)
        put_player(run, open_tile_center(run, room.center_px(), room))
        _until(game, run, lambda: any(e.elite for e in run.director.enemies), 120)
        elite = next(e for e in run.director.enemies if e.elite)
        assert type(elite) is ENEMY_CLASSES["draugur"]
        assert run.addons.get("v25_elite").shown == []
    finally:
        game.close()
