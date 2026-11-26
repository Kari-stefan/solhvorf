# tests/test_p28_fixes.py: P28 · lagfæringar úr jafnvægismælingu P27 (áfangi 2)
#
#   1 · Glóðagígar lenda ekki á hlutum (né við þá).
#   2 · Gluggagægir stendur minnst 2 tiles frá öllum hlutum hæðarinnar.
#   3 · Þorgeirsboli verður aðeins meiddur innan úr herberginu sínu.
#   4 · Laun Krumma tapast ekki (næsta hreinsun, Boss-bardagi eða ný hæð).
import math
import random
from types import SimpleNamespace

import pytest
from pygame.math import Vector2

from solhvorf import addons
from solhvorf import config as C
from solhvorf.addons import haunts as haunts_mod
from solhvorf.addons.boli import BoliAddon, BoliHide, plan_hide
from solhvorf.addons.events import EventsAddon
from solhvorf.addons.moods import FIGHT_SALT
from solhvorf.combat.collision import CollisionSystem
from solhvorf.config import FIXED_DT, TILE, WORLD
from solhvorf.entities.enemies.gluggagaegir import Gluggagaegir
from solhvorf.entities.enemies.thorgeirsboli import Thorgeirsboli
from solhvorf.entities.player import Player
from solhvorf.world import events as ev
from solhvorf.world import moods as wm
from solhvorf.world.floor import T_FLOOR, Floor
from solhvorf.world.flow import FlowField
from solhvorf.world.generator import FloorGenerator
from solhvorf.world.room import Room

STEPS_PER_S = 60
CFG = C.ENEMIES["thorgeirsboli"]


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


@pytest.fixture(scope="module")
def game():
    from solhvorf.game import Game
    g = Game(headless=True, save_path=None, audio=False)
    yield g
    g.close()


def start(game, seed, biome, classes=None, weapon=None):
    from solhvorf.states.run import RunState
    run = RunState(game)
    kw = {} if weapon is None else {"weapon": weapon}
    game.stack.switch(run, seed=seed, biome_index=biome, addon_classes=classes, **kw)
    run.player.iframes_ms = 1e12
    run.player.lantern.drain_mult = 0.0
    return run


def frames(game, n=1):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def put(run, pos):
    run.player.pos = Vector2(pos)
    run.player.prev_pos = Vector2(pos)
    run._last_tile = None


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def object_tiles(run):
    """Tiles hluta og vera utan bylgna, reiknuð óháð leiknum (prófið sjálft)."""
    floor = run.floor
    out = set()
    for p in run.props:
        if not getattr(p, "alive", True):
            continue
        out.add(floor.tile_at(p.pos))
        out.update(tuple(t) for t in getattr(p, "tiles", ()) or ())
        if isinstance(p, BoliHide):
            out.update(tuple(t) for t in p.addon.plan["tiles"])
    wave = {id(e) for e in run.director.enemies}
    for e in list(run.enemies) + list(run.spawn_queue):
        if e.alive and not e.dead and id(e) not in wave:
            out.add(floor.tile_at(e.pos))
    return out


# ══ 1 · Glóðagígar ═══════════════════════════════════
def test_craters_never_on_or_next_to_objects_60_seeds(game):
    """60 seeds á 3. hæð, öll bardagaherbergi (öll viðbætur): enginn gígur á tile hlutar
    né við hann (1 tile), og 4–6 gígar nema í herbergi sem rúmar þá ekki."""
    lo, hi = C.MOODS["glodagos"]["craters"]
    rooms = full = near_objects = 0
    for seed in range(1, 61):
        run = start(game, seed, 3)
        frames(game, 1)
        occ = object_tiles(run)
        for room in (r for r in run.floor.rooms if r.type == "combat"):
            state = run.rng.getstate()
            tiles = wm.crater_tiles(run, room, random.Random(seed * 31 + room.index))
            assert run.rng.getstate() == state          # run.rng ósnert
            rooms += 1
            assert len(tiles) <= hi
            full += len(tiles) >= lo
            if any(room.contains_tile(*t) for t in occ):
                near_objects += 1
            for t in tiles:
                assert run.floor.tiles[t[1]][t[0]] == T_FLOOR
                bad = [o for o in occ if cheb(t, o) <= 1]
                assert not bad, (seed, room.index, t, bad)
    assert rooms >= 200 and near_objects >= 40
    assert full / rooms >= 0.95, (full, rooms)


def test_crater_avoid_is_not_relaxed_in_small_rooms():
    """Slökunarreglan (nágrannar, bil) slakar aldrei á fjarlægð frá hlutum: herbergi
    fullt af hlutum fær færri gíga, aldrei gíg við hlut."""
    f = Floor(20, 16)
    f.fill_rect(1, 1, 18, 14, T_FLOOR)
    room = Room(0, 1, 1, 18, 14, (0, 0, 0, 0))
    room.braziers = []
    avoid = {(x, y) for x in range(2, 18, 3) for y in range(2, 15, 3)}
    world = SimpleNamespace(floor=f)
    for s in range(30):
        tiles = wm.crater_tiles(world, room, random.Random(s), avoid=avoid)
        for t in tiles:
            assert all(cheb(t, o) > 1 for o in avoid), (s, t)


def test_seed_36_floor_3_crater_not_on_barrel(game):
    run = start(game, 36, 3)
    frames(game, 1)
    mood = run.addons.get("moods")
    assert mood.mood_id == "glodagos"
    assert (21, 29) in run.floor.barrels and mood.room.contains_tile(21, 29)
    rng = random.Random(wm.mood_seed(36, 3) ^ FIGHT_SALT ^ (mood.room.index * 7919))
    tiles = wm.crater_tiles(run, mood.room, rng)
    assert all(cheb(t, (21, 29)) > 1 for t in tiles)


def test_glodagos_fight_craters_avoid_objects_in_game(game):
    """Raunverulegur bardagi með Glóðagosi: gígarnir sem leikurinn velur þegar
    hurðirnar læsast eru hvorki á né við hluti."""
    checked = 0
    for seed in range(1, 200):
        if wm.pick_mood(seed, 3, FloorGenerator().generate(seed, 3))[1] != "glodagos":
            continue
        run = start(game, seed, 3)
        frames(game, 1)
        mood = run.addons.get("moods")
        room = mood.room
        if not any(room.contains_tile(*t) for t in object_tiles(run)):
            continue
        tile = next(t for t in room.interior_tiles()
                    if run.floor.tiles[t[1]][t[0]] == T_FLOOR
                    and cheb(t, room.center_tile()) <= 1)
        put(run, ((tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE))
        for _ in range(40):
            frames(game, 1)
            if mood.mood is not None:
                break
        assert mood.mood is not None and mood.mood.running, seed
        occ = object_tiles(run)
        for c in mood.mood.craters:
            assert all(cheb(c.tile, o) > 1 for o in occ), (seed, c.tile)
        checked += 1
        if checked >= 4:
            break
    assert checked >= 4


# ══ 2 · Gluggagægir ══════════════════════════════════
def _base_objects(floor, seed, n):
    """Allir hlutir hæðarinnar sem pure-föllin setja (sama röð og leikurinn)."""
    out = set()
    for room in floor.rooms:
        if room.type in ("combat", "elite") or room is floor.boss_room:
            for door in room.doors:
                out.update(tuple(t) for t in door)
        out.update(tuple(t) for t in room.braziers)
        if room.type in ("chest", "rune", "merchant"):
            out.add(room.center_tile())
    out.update(tuple(t) for t in floor.barrels)
    haug = haunts_mod.plan_haug(floor, seed, n)
    if haug is not None:
        out.update(haunts_mod.haug_tiles(floor, haug))
    spot = ev.find_spot(floor, seed, n)
    main_room = main_tile = None
    if spot is not None:
        main_room, main_tile = spot
        out.add(tuple(main_tile))
    if ev.pick_encounter(seed, n) is not None:
        es = ev.find_encounter_spot(floor, seed, n, exclude_room=main_room,
                                    avoid=(main_tile,) if main_tile else ())
        if es is not None:
            out.add(tuple(es[1]))
    hide = plan_hide(floor, seed, n, extra=set(out))
    if hide is not None:
        out.update(tuple(t) for t in hide["tiles"])
    return out


def test_glugg_never_within_2_tiles_of_objects_300_seeds():
    n = hits = 0
    for seed in range(300):
        floor = FloorGenerator().generate(seed, 3)
        objs = _base_objects(floor, seed, 3)
        pos = haunts_mod.plan_glugg(floor, seed, 3, avoid=objs)
        n += 1
        if pos is None:
            continue
        hits += 1
        t = floor.tile_at(pos)
        near = [o for o in objs if cheb(t, o) < 2]
        assert not near, (seed, t, near)
    # líkurnar (70%) óbreyttar: staður finnst nær alltaf
    assert abs(hits / n - C.HAUNTS["glugg_chance"]) <= 0.08


def test_glugg_plan_unchanged_without_objects():
    """Án hluta er valið það sama og áður (sama slembiröð, sömu líkur)."""
    for seed in range(40):
        floor = FloorGenerator().generate(seed, 3)
        assert haunts_mod.plan_glugg(floor, seed, 3) == haunts_mod.plan_glugg(
            floor, seed, 3, avoid=())


def test_glugg_seed_301_not_on_draugaljos(game):
    run = start(game, 301, 3)
    events = run.addons.get("events")
    assert events.event_id == "draugaljos"
    assert run.floor.tile_at(events.prop.pos) == (59, 17)
    frames(game, 1)
    haunts = run.addons.get("haunts")
    g = haunts.gluggagaegir
    assert g is not None and g in run.enemies
    t = run.floor.tile_at(g.pos)
    assert cheb(t, (59, 17)) >= 2
    others = object_tiles(run) - {t}
    assert all(cheb(t, o) >= 2 for o in others), (t, sorted(o for o in others
                                                           if cheb(t, o) < 2))


def test_glugg_in_game_2_tiles_from_every_object_30_seeds(game):
    placed = 0
    for seed in range(300, 330):
        run = start(game, seed, 3)
        frames(game, 1)
        g = run.addons.get("haunts").gluggagaegir
        if g is None:
            continue
        placed += 1
        t = run.floor.tile_at(g.pos)
        others = object_tiles(run) - {t}
        haug = run.addons.get("haunts").haug
        if haug is not None:
            others.update(haunts_mod.haug_tiles(run.floor, haug))
        assert all(cheb(t, o) >= 2 for o in others), (seed, t)
        assert sum(isinstance(e, Gluggagaegir) for e in run.enemies) == 1
    assert placed >= 15


# ══ 3 · Þorgeirsboli ═════════════════════════════════
class Recorder:
    def __init__(self):
        self.events = []

    def emit(self, event, **data):
        self.events.append((event, data))

    def of(self, name):
        return [d for e, d in self.events if e == name]


class FakeLight:
    def is_lit(self, pos):
        return True


W, H = 40, 30
ROOM = Room(0, 14, 10, 12, 10, (0, 0, 0, 0))


def make_world(player_pos):
    floor = Floor(W, H)
    floor.fill_rect(1, 1, W - 2, H - 2, T_FLOOR)
    bus = Recorder()
    player = Player(Vector2(player_pos), floor, bus=bus)
    player.lantern.drain_mult = 0.0
    player.iframes_ms = 1e12
    flow = FlowField()
    flow.compute(floor, *floor.tile_at(player.pos))
    world = SimpleNamespace(
        floor=floor, player=player, flow=flow, lightmap=FakeLight(),
        visible={(x, y) for y in range(H) for x in range(W)}, bus=bus,
        rng=random.Random(1), collision=CollisionSystem(floor, bus),
        pickups=[], see_all=False, zones=[])
    world.spawn_pickup = lambda kind, pos, amount: world.pickups.append((kind, pos, amount))
    return world


def make_boli(world, pos=None):
    b = Thorgeirsboli(world, Vector2(ROOM.center_px()) if pos is None else Vector2(pos))
    b.bind_room(ROOM)
    b.hide_on = False
    return b


def step(world, enemies, n=1):
    for _ in range(n):
        for e in enemies:
            if e.alive:
                e.update(FIXED_DT)
        world.collision.update_attacks(FIXED_DT, world.player)


def _outside_pos():
    x0, y0, x1, y1 = (ROOM.x * TILE, ROOM.y * TILE, (ROOM.x + ROOM.w) * TILE,
                      (ROOM.y + ROOM.h) * TILE)
    return Vector2(x1 + 6, (y0 + y1) / 2)


def test_reenter_ms_in_config():
    assert CFG["reenter_ms"] == 400


def test_outside_takes_no_damage_from_swing_or_shot():
    world = make_world(_outside_pos())
    b = make_boli(world, _outside_pos() - Vector2(20, 0))
    b.clamp_to_room()
    assert not b.player_in_room() and b.shielded
    hp = b.hp
    swing = world.collision.deal_damage(b, 10, source=world.player, melee=True)
    shot = world.collision.deal_damage(b, 10, source=SimpleNamespace(pos=Vector2(world.player.pos)))
    assert swing == 0 and shot == 0 and b.hp == hp
    assert not world.bus.of("damage_dealt")         # engin damage-tala
    assert b.clang is not None and b.hit_flash_ms <= 0


def test_outside_waits_at_edge_heals_and_takes_no_damage():
    """Sunna úti: hann stendur við brúnina næst henni og læknast (eins og áður), en
    tekur þar 0 damage af sveiflu og skoti (klang, engin damage-tala)."""
    world = make_world(_outside_pos() + Vector2(40, 0))
    b = make_boli(world)
    b.fsm.set_state("chase")
    b.hp = 100
    step(world, [b], 600)
    assert b.fsm.state == "wait" and b.hp > 100
    assert (b.pos - b.clamp_point(world.player.pos)).length() <= 3.0
    x0, y0, x1, y1 = b.room_rect
    assert b.pos.x >= x1 - b.radius - 3.0          # við brúnina næst henni
    hp = b.hp
    world.player.pos = Vector2(x1 + 4, b.pos.y)   # í dyrunum, alveg upp við hann
    assert b.shielded
    swing = world.collision.deal_damage(b, 10, source=world.player, melee=True)
    shot = world.collision.deal_damage(b, 10, source=SimpleNamespace(pos=Vector2(world.player.pos)))
    assert swing == 0 and shot == 0 and b.hp == hp
    assert not world.bus.of("damage_dealt")
    assert b.clang is not None


def test_stepping_in_beside_him_vulnerable_at_once_attacks_after_reenter_ms():
    x0, y0, x1, y1 = (ROOM.x * TILE, ROOM.y * TILE, (ROOM.x + ROOM.w) * TILE,
                      (ROOM.y + ROOM.h) * TILE)
    world = make_world(_outside_pos())
    b = make_boli(world)
    b.fsm.set_state("wait")
    step(world, [b], 300)                          # stendur við brúnina
    assert b.fsm.state == "wait" and b.shielded
    # Sunna stígur inn rétt við hliðina á honum
    world.player.pos = Vector2(x1 - 2, b.pos.y)
    assert b.player_in_room() and not b.shielded   # særanlegur í sama skrefi
    hp = b.hp
    assert world.collision.deal_damage(b, 5, source=world.player, melee=True) == 5
    assert b.hp == hp - 5
    first = None
    for i in range(120):
        b.charge_cd_ms = 0.0
        b.near_ms = 1e9                            # baul og áhlaup leyfð nema bið
        step(world, [b])
        if b.fsm.state in ("windup", "telegraph"):
            first = i + 1
            break
    assert first is not None
    assert first * 1000 / STEPS_PER_S >= CFG["reenter_ms"] - 1e-6


def test_inside_damage_as_before():
    world = make_world(Vector2(ROOM.center_px()) + Vector2(30, 0))
    b = make_boli(world)
    assert b.player_in_room() and not b.shielded
    hp = b.hp
    assert world.collision.deal_damage(b, 10, source=world.player, melee=True) == 10
    assert b.hp == hp - 10
    assert world.bus.of("damage_dealt")


def test_reenter_delay_before_attack():
    c = Vector2(ROOM.center_px())
    world = make_world(_outside_pos())
    b = make_boli(world, c)
    b.charge_cd_ms = 0.0
    b.fsm.set_state("wait")
    step(world, [b], 30)
    # Sunna stígur inn, í áhlaupsfjarlægð
    world.player.pos = Vector2(c.x + (CFG["charge_min_dist"] + CFG["trigger_dist"]) / 2, c.y)
    first = None
    for i in range(120):
        step(world, [b])
        b.charge_cd_ms = 0.0
        if b.fsm.state in ("windup", "telegraph"):
            first = i + 1
            break
    assert first is not None
    assert first * 1000 / STEPS_PER_S >= CFG["reenter_ms"] - 1e-6
    assert first * 1000 / STEPS_PER_S <= CFG["reenter_ms"] + 3 * 1000 / STEPS_PER_S


def test_shadow_sprite_only_when_outside(game):
    world = make_world(_outside_pos())
    b = make_boli(world)
    outside = b.sprite_image()
    world.player.pos = Vector2(ROOM.center_px())
    inside = b.sprite_image()
    assert outside is not inside
    world.player.pos = _outside_pos()
    assert b.sprite_image() is outside                  # cache: engin ný mynd per ramma
    assert outside.get_size() == inside.get_size()
    # dökkur og hálfgegnsær: engin pixill bjartari né ógegnsærri en í venjulegu myndinni
    w, h = inside.get_size()
    assert any(inside.get_at((x, y)).a > 0 for y in range(h) for x in range(w))
    for y in range(h):
        for x in range(w):
            o, i = outside.get_at((x, y)), inside.get_at((x, y))
            assert o.a <= i.a and o.r <= i.r and o.g <= i.g and o.b <= i.b
            if i.a == 255:
                assert o.a < 255


def _seed_with_hide(biome=2):
    gen = FloorGenerator()
    for s in range(1000, 1400):
        if plan_hide(gen.generate(s, biome), s, biome) is not None:
            return s
    raise AssertionError("ekkert seed")


def _boli_fight(game, weapon="atgeir"):
    run = start(game, _seed_with_hide(), 2, classes=[BoliAddon], weapon=weapon)
    addon = run.addons.get("boli")
    hide = addon.hide
    hide.room.state = "cleared"
    put(run, hide.pos + Vector2(0, 12))
    frames(game, 1)
    run.player.interact()
    frames(game, math.ceil(C.BOLI["arrive_ms"] / 1000 * STEPS_PER_S) + 2)
    b = addon.boli
    assert b is not None
    return run, b, hide.room


def _doorway(run, b, room):
    """Staður rétt utan herbergisins í dyrunum (Sunna úti, nær brúninni)."""
    door = room.doors[0]
    d = Vector2(sum((t[0] + 0.5) * TILE for t in door) / len(door),
                sum((t[1] + 0.5) * TILE for t in door) / len(door))
    c = Vector2(room.center_px())
    out = (d - c).normalize()
    p = Vector2(d)
    for _ in range(200):
        put(run, p)
        if not b.player_in_room():
            break
        p += out
    put(run, p + out * 2)
    assert not b.player_in_room()
    return Vector2(run.player.pos), d


def test_door_3000_steps_swinging_hp_never_drops(game):
    run, b, room = _boli_fight(game, "atgeir")
    pos, door = _doorway(run, b, room)
    b.hp = b.max_hp - 40
    start_hp = b.hp
    low = b.hp
    for i in range(3000):
        put(run, pos)
        run.player.aim = Vector2(b.pos)
        run.player.hp = run.player.max_hp
        run.player.weapon.primary(pressed=True, held=True, dt=FIXED_DT)
        if i % 90 == 0:
            run.player.weapon.secondary(pressed=True, dt=FIXED_DT)
            run.player.lantern.oil = run.player.lantern.max_oil
        frames(game, 1)
        assert b.alive and not b.dead
        low = min(low, b.hp)
    assert low >= start_hp
    # stendur við brúnina næst henni (eins og áður) og er samt ósærandi
    assert (b.pos - b.clamp_point(run.player.pos)).length() <= 4.0


@pytest.mark.parametrize("weapon", ["atgeir", "slongva"])
def test_outside_hit_at_edge_real_run_no_damage_inside_damage(game, weapon):
    """Bolinn klemmdur við brúnina og Sunna slær/skýtur úr dyrunum: ekkert damage
    (klang); sama högg innan úr herberginu meiðir hann."""
    run, b, room = _boli_fight(game, weapon)
    pos, door = _doorway(run, b, room)
    c = Vector2(room.center_px())
    edge = b.clamp_point(door)
    hp0 = b.hp
    clanged = False
    for i in range(240):
        b.pos = Vector2(edge)
        b.prev_pos = Vector2(edge)
        b.charge_cd_ms = 1e9
        b.near_ms = -1e9
        put(run, pos)
        run.player.aim = Vector2(edge)
        run.player.weapon.primary(pressed=True, held=True, dt=FIXED_DT)
        frames(game, 1)
        clanged = clanged or b.clang is not None
    assert b.hp >= hp0
    assert clanged
    # Inni: sama staða en Sunna einu skrefi innan brúnarinnar
    inside = edge + (c - edge).normalize() * (b.radius + 10)
    hp1 = b.hp
    for i in range(240):
        b.pos = Vector2(edge)
        b.prev_pos = Vector2(edge)
        b.charge_cd_ms = 1e9
        b.near_ms = -1e9
        put(run, inside)
        run.player.aim = Vector2(edge)
        run.player.weapon.primary(pressed=True, held=True, dt=FIXED_DT)
        frames(game, 1)
        if b.hp < hp1:
            break
    assert b.player_in_room()
    assert b.hp < hp1


# ══ 4 · Laun Krumma ══════════════════════════════════
def _events_run(game, seed=None, biome=1):
    run = start(game, WORLD["fallback_seed"] if seed is None else seed, biome,
                classes=[EventsAddon])
    return run, run.addons.get("events")


def _silver_pickups(run):
    return [p for p in run.pickups if getattr(p, "kind", None) == "silver"]


def _total_silver(run):
    """Silfur Sunnu + silfur sem liggur (sogast að henni)."""
    return run.ctx.silver + sum(p.amount for p in _silver_pickups(run) if p.alive)


def test_crow_paid_on_next_room_cleared_once(game):
    run, addon = _events_run(game)
    addon.crow_reward = 7
    before = _total_silver(run)
    run.bus.emit("room_cleared", index=0)
    run.bus.flush()
    assert addon.crow_reward == 0 and _total_silver(run) == before + 7
    run.bus.emit("room_cleared", index=1)
    run.bus.emit("boss_started", boss_id="natttroll", max_hp=1)
    run.bus.flush()
    assert _total_silver(run) == before + 7


def test_crow_paid_when_boss_fight_starts(game):
    run, addon = _events_run(game)
    addon.crow_reward = 8
    before = _total_silver(run)
    run.bus.emit("boss_started", boss_id="gryla", max_hp=1)
    run.bus.flush()
    assert addon.crow_reward == 0 and _total_silver(run) == before + 8
    run.bus.emit("room_cleared", index=0)
    run.bus.flush()
    assert _total_silver(run) == before + 8


def test_crow_paid_at_start_of_next_floor(game):
    run, addon = _events_run(game, biome=1)
    addon.crow_reward = 9
    before = _total_silver(run)
    run.ctx.biome_index = 2
    run.load_floor()
    assert addon.crow_reward == 0
    assert _total_silver(run) == before + 9     # silfrið við fætur Sunnu á nýju hæðinni
    p = _silver_pickups(run)[-1]
    assert (Vector2(p.pos) - run.player.pos).length() <= TILE
    run.bus.emit("room_cleared", index=0)
    run.bus.flush()
    assert _total_silver(run) == before + 9


def test_crow_on_floor_3_paid_by_gryla_fight_at_latest(game):
    """3. hæð: ef herbergi Krumma var síðasta bardagaherbergið greiðast launin í
    síðasta lagi þegar bardaginn við Grýlu hefst (boss_started frá leiknum sjálfum)."""
    run, addon = _events_run(game, biome=3)
    addon.crow_reward = 6
    before = _total_silver(run)
    hall = run.floor.boss_room
    for gate in run.boss_gates:
        gate.open()
    put(run, hall.center_px())
    for _ in range(240):
        frames(game, 1)
        if run.boss is not None:
            break
    assert run.boss is not None
    assert addon.crow_reward == 0 and _total_silver(run) >= before + 6
