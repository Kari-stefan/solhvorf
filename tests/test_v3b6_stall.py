# tests/test_v3b6_stall.py: leiðrétting eftir hlið bylgju 6 (v3) · bardagar sem stóðu kyrrir
"""Bardagar stóðu kyrrir (I07) hjá heiðarlega botinum þegar fjölbreytni var virk (V32).

Orsökin var í botinum, ekki leiknum: leitarpunktur `_sweep` í miðju herbergis lenti á kletti
Hólms (og á súlu kortagerðarinnar), svo botinn stóð við klettinn og leitaði aldrei í
hornunum þar sem verur biðu (þær vakna aðeins við sjónlínu). Prófin festa:

- leikurinn: verur fæðast aldrei í vegg né þar sem engin leið er að miðju herbergisins, og
  leiðakerfi vera (FlowField) nær öllu gólfi herbergis framhjá hverju sniðmáti;
- botinn: finnur veru sem bíður bak við klett Hólms þótt leitin byrji á miðjunni; leitar
  í óséðum hluta bardagaherbergis; gengur að veru utan bardaga sem hvarf úr augsýn.
"""

from collections import deque
from types import SimpleNamespace

import pytest
from pygame.math import Vector2

from solhvorf import content
from solhvorf.config import FIXED_DT, TILE
from solhvorf.world import templates as T
from solhvorf.world.floor import T_WALL
from solhvorf.world.flow import FlowField
from solhvorf.world.generator import FloorGenerator
from solhvorf.world.spawner import WaveDirector

content.ensure_loaded()

SEEDS = range(1, 301)
FLOORS = (1, 2, 3)
STEPS_PER_S = int(round(1 / FIXED_DT))


def _templated():
    for s in SEEDS:
        for n in FLOORS:
            floor = FloorGenerator().generate(s, n)
            T.apply(floor, s, n)
            floor.biome = n
            yield s, n, floor


def _room_reach(floor, room, start):
    seen = {start}
    q = deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in seen and room.contains_tile(*n) and not floor.is_wall(*n):
                seen.add(n)
                q.append(n)
    return seen


@pytest.fixture(scope="module")
def floors():
    return list(_templated())


# ── Leikurinn ─────────────────────────────────────
def test_spawns_never_in_wall_and_reach_center(floors):
    """300 seeds × 3 hæðir með sniðmátum: hvert tile sem WaveDirector getur valið er gólf og
    tengt miðju herbergisins (eða `anchor` Hólms) innan herbergisins; choose_spawn velur
    aldrei vegg, hvar sem Sunna stendur."""
    import random
    bad = []
    n_rooms = 0
    for s, n, floor in floors:
        for room in floor.rooms:
            if room.type != "combat" or room.template is None:
                continue
            n_rooms += 1
            world = SimpleNamespace(floor=floor, player=None, addons=None)
            d = WaveDirector(world)
            d.start(room, 4, random.Random(s * 7 + n))
            c = room.center_tile()
            if floor.is_wall(*c):
                bad.append((s, n, room.index, room.template, "miðja á vegg", c))
                continue
            reach = _room_reach(floor, room, c)
            for t in d._tiles:
                if floor.is_wall(*t) or t not in reach:
                    bad.append((s, n, room.index, room.template, "tile", t))
            for ptile in ((room.x + 1, room.y + 1), c, (room.x + room.w - 2, room.y + room.h - 2)):
                world.player = SimpleNamespace(pos=Vector2((ptile[0] + 0.5) * TILE,
                                                           (ptile[1] + 0.5) * TILE))
                for _ in range(6):
                    pos = d.choose_spawn()
                    t = floor.tile_at(pos)
                    if floor.is_wall(*t) or t not in reach:
                        bad.append((s, n, room.index, room.template, "spawn", t))
    assert n_rooms > 1500
    assert not bad, bad[:10]


def test_flowfield_reaches_every_room_tile_past_templates(floors):
    """Leiðakerfi vera (FlowField frá miðju herbergis, eins og vera sem eltir Sunnu) nær
    hverju gólf-tile herbergisins og hverjum dyrum þess, í hverju sniðmáti."""
    bad = []
    used = set()
    for s, n, floor in floors[::3]:
        for room in floor.rooms:
            if room.type != "combat" or room.template is None:
                continue
            used.add(room.template)
            ff = FlowField()
            ff.compute(floor, *room.center_tile())
            for tx, ty in room.interior_tiles():
                if floor.tiles[ty][tx] != T_WALL and ff.value(tx, ty) < 0:
                    bad.append((s, n, room.index, room.template, (tx, ty)))
            for door in room.doors:
                for tx, ty in door:
                    if ff.value(tx, ty) < 0:
                        bad.append((s, n, room.index, room.template, "dyr", (tx, ty)))
    assert used == set(T.TEMPLATE_IDS)
    assert not bad, bad[:10]


# ── Botinn ────────────────────────────────────────
def _holmur_sim(seed=7000):
    from solhvorf.sim.harness import Sim
    sim = Sim(seed, "atgeir", "godur", audio=False, veteran=True, metrics=False).setup()
    run = sim.run_state
    run.layout_force = {"templates": "holmur"}
    run.load_floor()
    room = next((r for r in run.floor.rooms if r.template == "holmur"), None)
    assert room is not None
    return sim, run, room


def _start_fight(sim, room):
    from solhvorf.scenes.base import begin_fight
    game, run = sim.game, sim.run_state
    director = begin_fight(game, run, room)
    for e in list(director.enemies):
        e.alive = False
    director.enemies = []
    run._flush_spawn_queue()
    run.enemies = [e for e in run.enemies if e.alive]
    p = run.player
    p.iframes_ms = 0.0
    p.hurt_ms = 0.0
    p.lantern.drain_mult = 1.0
    return director


def _hidden_tiles(run, room, ptile):
    """Gólf-tiles herbergisins sem sjást ekki frá ptile (bak við klettinn), fjærst fyrst."""
    from solhvorf.entities.enemies.base import _has_los
    floor = run.floor
    src = Vector2((ptile[0] + 0.5) * TILE, (ptile[1] + 0.5) * TILE)
    out = []
    for tx, ty in room.interior_tiles():
        if floor.is_wall(tx, ty):
            continue
        dst = Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)
        if not _has_los(floor.is_wall, src, dst):
            out.append(((dst - src).length(), (tx, ty)))
    out.sort(reverse=True)
    return [t for _, t in out]


def test_bot_finds_creature_behind_holmur_rock_from_center_sweep():
    """Vera bíður (idle, sér ekki Sunnu) bak við klett Hólms og leit botsins byrjar á
    miðju herbergisins, sem er á klettinum: botinn finnur hana og fellir á 6 s (áður stóð
    hann við klettinn þar til hnik af handahófi kom henni í sjónlínu, 10 s hér, oft aldrei)."""
    from solhvorf.scenes.base import add_enemy, put_player
    sim, run, room = _holmur_sim()
    director = _start_fight(sim, room)
    floor = run.floor
    rx = room.x + 1 if room.anchor[0] >= room.x + room.w // 2 else room.x + room.w - 2
    ptile = next((rx, ty) for ty in range(room.y + room.h // 2, room.y + room.h)
                 if not floor.is_wall(rx, ty))
    put_player(run, Vector2((ptile[0] + 0.5) * TILE, (ptile[1] + 0.5) * TILE))
    hidden = _hidden_tiles(run, room, ptile)
    assert hidden, "enginn reitur bak við klettinn"
    et = hidden[0]
    enemy = add_enemy(run, "draugur", Vector2((et[0] + 0.5) * TILE, (et[1] + 0.5) * TILE),
                      room=room, director=director, state="idle")
    assert not enemy.has_los(run.player)
    sim.bot.sweep_i = 4                  # miðjupunkturinn (á klettinum)
    sim.bot.fight_room = -1
    for _ in range(6 * STEPS_PER_S):
        if not enemy.alive or not sim.step():
            break
    assert not enemy.alive, (ptile, et, floor.tile_at(run.player.pos), sim.bot.sweep_i)
    sim.finish()


def test_room_frontier_points_at_unseen_room_tiles():
    """Óséður gólfreitur í bardagaherberginu: leitin fer að þekktum nágranna hans; allt
    herbergið séð: None."""
    from solhvorf.sim.perception import snapshot
    sim, run, room = _holmur_sim()
    _start_fight(sim, room)
    floor = run.floor
    bot = sim.bot
    snap = snapshot(run, "godur", memory=sim.memory, game=sim.game, step=0)
    tiles = [t for t in room.interior_tiles() if not floor.is_wall(*t)]
    floor.seen = set(t for t in floor.seen if not room.contains_tile(*t))
    ptile = floor.tile_at(run.player.pos)
    half = set(t for t in tiles if abs(t[0] - ptile[0]) + abs(t[1] - ptile[1]) <= 3)
    floor.seen |= half
    bot.nav.sync(snap, force=True)
    goal = bot._room_frontier(snap, room)
    assert goal is not None
    gt = floor.tile_at(goal)
    assert gt in half and room.contains_tile(*gt)
    assert any((gt[0] + dx, gt[1] + dy) not in floor.seen and
               not floor.is_wall(gt[0] + dx, gt[1] + dy)
               for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    floor.seen |= set(tiles)
    bot.nav.sync(snap, force=True)
    assert bot._room_frontier(snap, room) is None
    sim.finish()


def test_bot_walks_to_where_outside_creature_vanished():
    """Vera utan bardaga sem sást rétt í þessu en sést ekki lengur (augu á ljósjaðri):
    botinn gengur að staðnum í LOST_TARGET_S í stað þess að snúa strax að markmiði sínu."""
    from solhvorf.sim import bot as bot_mod
    from solhvorf.sim.perception import snapshot
    from solhvorf.sim.harness import Sim
    sim = Sim(1000, "sax", "godur", audio=False, metrics=False).setup()
    run = sim.run_state
    sim.step()
    snap = snapshot(run, "godur", memory=sim.memory, game=sim.game, step=1)
    assert snap.fight_room < 0 and not snap.creatures
    b = sim.bot
    b.nav.sync(snap, force=True)
    p = run.player
    target = (p.pos.x + 40.0, p.pos.y)
    floor = run.floor
    if floor.is_wall(*floor.tile_at(target)):
        target = (p.pos.x - 40.0, p.pos.y)
    b.lost_target = (target[0], target[1], snap.time_s - 0.2)
    vec, prop = b._goal_vector(snap, None, [], [])
    assert vec is not None and prop is None
    assert vec[0] * (target[0] - p.pos.x) > 0
    assert b.lost_target is not None
    b.lost_target = (target[0], target[1], snap.time_s - bot_mod.LOST_TARGET_S - 0.1)
    b._goal_vector(snap, None, [], [])
    assert b.lost_target is None
    sim.finish()


# ── Alvöru run sem stóðu kyrr í hliði bylgju 6 ─────
@pytest.mark.parametrize("seed, weapon, skill, veteran, gating, garments, steps", [
    # Hólmur á 1. hæð (balance gate, veteran): I07 s2350 h1 herbergi 9
    (7000, "atgeir", "godur", True, None, "none", 3200),
    # súla kortagerðarinnar á miðju herbergis (balance gate, --fresh): I07 s4000 h1 herbergi 8
    (7002, "bogi", "byrjandi", False, True, "none", 4200),
    # Hólmur á 2. hæð (--play --veteran, allar flíkur): I07 s10030 h2 herbergi 1
    (1002, "rimmugygur", "godur", True, None, "all", 10400),
])
def test_gate_runs_no_longer_stall(seed, weapon, skill, veteran, gating, garments, steps):
    from solhvorf.sim.harness import Sim
    sim = Sim(seed, weapon, skill, garments=garments, veteran=veteran, gating=gating,
              metrics=False).setup()
    for _ in range(steps):
        if not sim.step():
            break
    bad = [v for v in sim.violations if v.startswith(("I07", "I17"))]
    assert not bad, bad
    assert sim.result != "stuck", sim.stuck_reason
    sim.finish()


# ── Önnur umferð (eftir endurkeyrslu hliðsins) ──────
def _fight_sim(seed=1000, weapon="atgeir", skill="godur", biome=1):
    from solhvorf.sim.harness import Sim
    sim = Sim(seed, weapon, skill, biome=biome, audio=False, metrics=False).setup()
    run = sim.run_state
    room = next(r for r in run.floor.rooms if r.type == "combat")
    return sim, run, room, _start_fight(sim, room)


def test_melee_bot_catches_myvatns_skotta_in_the_dark():
    """Mývatns-Skotta (Elite, Blink á 2 s fresti, heldur 100–160 px) í myrkri: návígisbotinn
    stekkur að henni, hittir innan 20 s (I07) og fellir hana á 30 s. Áður gekk hann á eftir
    henni (hér: fyrsta högg eftir 20 s, tvö högg á 30 s; fjögur föll í hliði bylgju 6)."""
    from solhvorf.scenes.base import add_enemy, set_oil
    sim, run, room, director = _fight_sim(biome=2)
    p = run.player
    skotta = add_enemy(run, "myvatnsskotta", p.pos + Vector2(110, 0), elite=True, room=room,
                       director=director, state="reposition")
    assert type(skotta).__name__ == "MyvatnsSkotta"
    set_oil(run, 4)
    hp0 = skotta.hp
    first = None
    for i in range(30 * STEPS_PER_S):
        if not skotta.alive or not sim.step():
            break
        if first is None and skotta.hp < hp0:
            first = i
    assert first is not None and first < 20 * STEPS_PER_S, first
    assert not skotta.alive, skotta.hp
    sim.finish()


def test_potential_ignores_diagonal_across_wall_corner():
    """Fjarlægðarsvið botsins: ská-nágranni handan horns (veggur á báðum/öðrum hliðarreit)
    gefur ekki lægra mætti; annars sýnist hornið nær markinu og botinn hjakkar þar (klettur
    Hólms, súlur)."""
    from solhvorf.sim.bot import Bot
    from solhvorf.world.floor import Floor, T_FLOOR
    import random
    floor = Floor(8, 8)
    floor.fill_rect(1, 1, 6, 6, T_FLOOR)
    floor.tiles[2][3] = T_WALL          # (3, 2)
    floor.tiles[3][2] = T_WALL          # (2, 3)
    floor.seen = {(x, y) for y in range(8) for x in range(8)}
    bot = Bot("godur", "atgeir", random.Random(1))
    snap = SimpleNamespace(floor=floor, floor_key=1, time_s=0.0)
    bot.nav.sync(snap, force=True)
    W = bot.nav.W
    field = bot.nav.field(3 * W + 3)            # markið (3, 3)
    here = (2.5 * TILE, 2.5 * TILE)             # miðja (2, 2), handan hornsins
    v = bot._potential(field, *here)
    across = field[3 * W + 3] + 2 ** 0.5        # það sem ská-nágranninn handan horns gæfi
    assert field[2 * W + 2] > 3.0               # leiðin liggur fyrir hornið
    assert v > across + 2.0, (v, across)


def test_fight_target_does_not_flip_when_first_one_vanishes():
    """Skotmark bardaga hvarf úr augsýn (Sunna fór yfir tile-skil) og annað jafnlangt í
    burtu sést: botinn heldur áfram að staðnum þar sem það fyrra sást; vera sem er miklu
    nær tekur strax við."""
    from solhvorf.sim import bot as bot_mod
    from solhvorf.sim.perception import Creature
    import random
    b = bot_mod.Bot("godur", "sax", random.Random(1))

    def cr(key, x, y):
        return Creature(key, "draugur", x, y, 0.0, 0.0, 6.0, True, "", -1.0, False, False,
                        3, True, False, False)

    player = SimpleNamespace(x=100.0, y=100.0)
    a, c, near = cr(1, 220.0, 100.0), cr(2, -20.0, 100.0), cr(3, 140.0, 100.0)
    snap = SimpleNamespace(player=player, time_s=10.0, creatures=(a,))
    assert b._fight_lost(snap, a) is None
    snap = SimpleNamespace(player=player, time_s=10.1, creatures=(c,))
    lost = b._fight_lost(snap, c)
    assert lost is not None and lost[:2] == (220.0, 100.0)
    snap = SimpleNamespace(player=player, time_s=10.2, creatures=(near,))
    assert b._fight_lost(snap, near) is None
    snap = SimpleNamespace(player=player, time_s=10.3 + bot_mod.LOST_TARGET_S, creatures=(c,))
    assert b._fight_lost(snap, c) is None


def test_sweep_follows_a_stone_back_to_its_thrower():
    """Engin vera sést í bardaga en steinn flýgur að Sunnu: leitin fer aftur eftir braut
    hans (skyttan stendur þar í myrkrinu)."""
    from solhvorf.sim import bot as bot_mod
    from solhvorf.sim.perception import Threat, snapshot
    sim, run, room, director = _fight_sim()
    snap = snapshot(run, "godur", memory=sim.memory, game=sim.game, step=0)
    b = sim.bot
    b.nav.sync(snap, force=True)
    p = run.player
    x0, y0 = p.pos.x + 60.0, p.pos.y
    stone = Threat(99, "segment", (x0, y0, p.pos.x - 100.0, p.pos.y, 6.0), 0.3, 1.0, 1,
                   False, "projectile", 200.0)
    snap = snap._replace(threats=(stone,), fight_room=room.index)
    b.last_seen = {}
    b._sweep(snap)
    pts = [v for k, v in b.last_seen.items() if isinstance(k, tuple) and k[0] == "shot"]
    assert len(pts) == 1
    assert abs(pts[0][0] - (x0 + bot_mod.SHOT_BACK_PX)) < 1e-6 and abs(pts[0][1] - y0) < 1e-6
    sim.finish()


@pytest.mark.parametrize("seed, weapon, skill, veteran, gating, garments, audio, steps", [
    # Mývatns-Skotta í Elite-herbergi, lýsi búið (balance gate, veteran): I07 s15340 h2
    (7001, "atgeir", "godur", True, None, "none", False, 15600),
    # sveifla milli horfins Útilegumanns og augna Hurðaskellis (--play, ný vistun)
    (1001, "rimmugygur", "godur", False, None, "all", True, 30400),
    # ósýnileg skytta í myrkri, byrjandi (balance gate, --fresh): I07 s4090 h1
    (7000, "bogi", "byrjandi", False, True, "none", False, 4300),
    # augu tveggja vera á víxl eftir tile-skilum, Hringur (balance gate, veteran): s10470 h2
    (7002, "sax", "godur", True, None, "none", False, 10700),
    # skot handan horns við klett Hólms (balance gate, veteran): I07 s27210 h2
    (7003, "bogi", "godur", True, None, "none", False, 27400),
])
def test_gate_runs_round2_no_longer_stall(seed, weapon, skill, veteran, gating, garments,
                                          audio, steps):
    from solhvorf.sim.harness import Sim
    sim = Sim(seed, weapon, skill, garments=garments, veteran=veteran, gating=gating,
              audio=audio, metrics=False).setup()
    for _ in range(steps):
        if not sim.step():
            break
    bad = [v for v in sim.violations if v.startswith(("I07", "I17"))]
    assert not bad, bad
    assert sim.result != "stuck", sim.stuck_reason
    sim.finish()


def test_sweep_prefers_last_target_among_equally_recent():
    """Tvær verur hurfu í sama skrefi: leitin fer að þeirri sem botinn var að elta, ekki
    þeirri sem fyrst var skráð (annars sveiflast hann á milli, Rústir á 3. hæð)."""
    sim, run, room, director = _fight_sim()
    from solhvorf.sim.perception import snapshot
    snap = snapshot(run, "godur", memory=sim.memory, game=sim.game, step=0)
    snap = snap._replace(threats=(), fight_room=room.index)
    b = sim.bot
    b.nav.sync(snap, force=True)
    p = run.player
    now = snap.time_s
    left, right = (p.pos.x - 40.0, p.pos.y), (p.pos.x + 40.0, p.pos.y)
    b.last_seen = {11: (left[0], left[1], now), 12: (right[0], right[1], now)}
    b.fight_lost = (right[0], right[1], now, 12, 40.0)
    picked = []
    b._steer = lambda s, gx, gy: picked.append((gx, gy)) or (0.0, 0.0)
    b._sweep(snap)
    assert picked == [right]
    sim.finish()


def test_wide_creatures_never_spawn_in_one_tile_lanes(floors):
    """Súlnagöng (og önnur sniðmát) mynda eins tile breiðar rásir við veggi. Vera breiðari
    en tile (Skeljaskrímsli, Nykur, Hurðaskellir, Skyrgámur: radíus 9) sem fæddist þar sat
    föst allan bardagann (herferð 11000, run 10: I07 á 2. hæð). Í herbergi með sniðmáti fær
    hún aldrei slíkt tile; mjórri verur og herbergi án sniðmáts velja eins og áður."""
    import random
    from solhvorf.world.spawner import enemy_radius
    assert enemy_radius("skeljaskrimsli") > TILE / 2 and enemy_radius("draugur") <= TILE / 2
    lanes = 0
    bad = []
    for s, n, floor in floors[::2]:
        for room in floor.rooms:
            if room.type != "combat" or room.template is None:
                continue
            world = SimpleNamespace(floor=floor, player=None, addons=None)
            d = WaveDirector(world)
            d.start(room, 4, random.Random(s))
            wall = floor.is_wall
            lane = {t for t in d._tiles if (wall(t[0] - 1, t[1]) and wall(t[0] + 1, t[1]))
                    or (wall(t[0], t[1] - 1) and wall(t[0], t[1] + 1))}
            lanes += len(lane)
            if not lane:
                continue
            d.rng = random.Random(s * 31 + n)
            for _ in range(20):
                t = floor.tile_at(d.choose_spawn("skeljaskrimsli"))
                if t in lane:
                    bad.append((s, n, room.index, room.template, t))
    assert lanes > 50                           # rásirnar eru til (prófið prófar eitthvað)
    assert not bad, bad[:10]


def test_spawn_choice_unchanged_without_template():
    """Án sniðmáts (ný vistun) skilar choose_spawn sama staðnum með og án enemy_id, í sömu
    slembiröð (hegðun án sniðmáts breytist ekki)."""
    import random
    from solhvorf.world.generator import FloorGenerator
    for s in range(1, 41):
        floor = FloorGenerator().generate(s, 2)
        floor.biome = 2
        for room in floor.rooms:
            if room.type != "combat":
                continue
            assert room.template is None
            world = SimpleNamespace(floor=floor, player=None, addons=None)
            a, b = WaveDirector(world), WaveDirector(world)
            a.start(room, 4, random.Random(s))
            b.start(room, 4, random.Random(s))
            for _ in range(8):
                assert a.choose_spawn() == b.choose_spawn("skeljaskrimsli")


# ── Þriðja umferð: almennur stöðnunarbrjótur, föst vera við vegg, Hverafugl ──
def _snap(t, hp=6, creatures=(), fight=3):
    player = SimpleNamespace(hp=hp, x=0.0, y=0.0)
    return SimpleNamespace(time_s=t, player=player, creatures=tuple(creatures), fight_room=fight,
                           boss_fight=False)


def test_chase_mode_only_after_seven_seconds_without_visible_progress():
    """Eltingarhamurinn fer ekki í gang meðan framvinda sést (Sunna missir líf eða líflína
    veru lækkar á innan við CHASE_AFTER_S fresti), fer í gang eftir CHASE_AFTER_S án hennar
    og hættir við fyrstu framvindu."""
    from solhvorf.sim import bot as bot_mod
    from solhvorf.sim.perception import Creature
    import random
    b = bot_mod.Bot("medal", "atgeir", random.Random(1))

    def cr(hp):
        return Creature(7, "draugur", 10.0, 0.0, 0.0, 0.0, 6.0, False, "chase", hp, False,
                        False, 3, True, False, False)

    hp, frac = 6, 1.0
    t = 0.0
    assert not b._fight_stalled(_snap(t, hp, (cr(frac),)))
    for k in range(1, 401):                 # framvinda á 3 s fresti í 40 s: aldrei elt
        t = k * 0.1
        if k % 30 == 0:
            frac -= 0.02
            last = t
        assert not b._fight_stalled(_snap(t, hp, (cr(frac),))), t
    t0 = last
    while t < t0 + bot_mod.CHASE_AFTER_S - 0.2:
        t += 0.1
        assert not b._fight_stalled(_snap(t, hp, (cr(frac),)))
    t += 0.4
    assert b._fight_stalled(_snap(t, hp, (cr(frac),)))
    t += 0.1
    assert not b._fight_stalled(_snap(t, hp - 1, (cr(frac),)))      # Sunna hitt: hættir
    assert not b._fight_stalled(_snap(t + 0.1, hp - 1, (cr(frac),), fight=-1))


def test_chase_mode_finds_hidden_still_creature_in_templated_room():
    """Vera sem sést ekki og hreyfist ekki (idle bak við klett Hólms) og botinn finnur hana
    ekki á venjulegan hátt (hér stendur venjulegi botinn kyrr, eins og í öllum föllunum):
    eltingarhamurinn leitar um herbergið og fellir hana innan 20 s."""
    from solhvorf.scenes.base import add_enemy, put_player
    sim, run, room = _holmur_sim()
    director = _start_fight(sim, room)
    floor = run.floor
    rx = room.x + 1 if room.anchor[0] >= room.x + room.w // 2 else room.x + room.w - 2
    ptile = next((rx, ty) for ty in range(room.y + room.h // 2, room.y + room.h)
                 if not floor.is_wall(rx, ty))
    put_player(run, Vector2((ptile[0] + 0.5) * TILE, (ptile[1] + 0.5) * TILE))
    et = _hidden_tiles(run, room, ptile)[0]
    enemy = add_enemy(run, "draugur", Vector2((et[0] + 0.5) * TILE, (et[1] + 0.5) * TILE),
                      room=room, director=director, state="idle")
    assert not enemy.has_los(run.player)
    enemy.sees_player = lambda: False             # vaknar aldrei: hreyfist ekki
    _take = enemy.take_damage                     # bragur herbergisins (MoodAttack) vekur ekki

    def take(amount, source=None):
        if type(source).__name__ == "MoodAttack":
            return 0
        return _take(amount, source)
    enemy.take_damage = take
    bot = sim.bot
    bot._goal_vector = lambda *a: (None, None)    # venjulegi botinn stendur kyrr í bardaga
    for _ in range(20 * STEPS_PER_S):
        if not enemy.alive or not sim.step():
            break
    assert not enemy.alive, (floor.tile_at(run.player.pos), et, sim.bot.chasing)
    sim.finish()


def test_wide_creature_at_wall_moves():
    """Hurðaskellir (radíus 9, 38 px/s) á miðju tile við vegg skarast 1 px við vegginn;
    skref hans (0,63 px) er styttra, svo hann sat fastur allan bardagann (I07, balance gate
    7002 · atgeir · fresh). Nú losnar hann og eltir Sunnu."""
    from solhvorf.scenes.base import put_player
    from solhvorf.combat.collision import circle_hits_wall
    sim, run, room, director = _fight_sim(biome=3)
    floor = run.floor
    tile = next((tx, room.y) for tx in range(room.x + 2, room.x + room.w - 2)
                if not floor.is_wall(tx, room.y) and not floor.is_wall(tx, room.y + 1))
    e = run.spawn_enemy("hurdaskellir", Vector2((tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE))
    run._flush_spawn_queue()
    director.enemies.append(e)
    e.fsm.set_state("chase")
    assert circle_hits_wall(floor.is_wall, e.pos.x, e.pos.y, e.radius)
    put_player(run, Vector2((room.x + 2.5) * TILE, (room.y + room.h - 1.5) * TILE))
    run.player.iframes_ms = 1e9
    p0 = Vector2(e.pos)
    for _ in range(120):
        e.update(FIXED_DT)
    assert (e.pos - p0).length() > 8.0
    assert not circle_hits_wall(floor.is_wall, e.pos.x, e.pos.y, e.radius)
    sim.finish()


def test_unstick_leaves_free_enemies_alone():
    """Vera sem skarast ekki við vegg hreyfist nákvæmlega eins og áður (move_circle)."""
    from solhvorf.combat.collision import move_circle
    sim, run, room, director = _fight_sim()
    c = room.center_px()
    e = run.spawn_enemy("draugur", Vector2(c))
    run._flush_spawn_queue()
    want = move_circle(run.floor.is_wall, Vector2(e.pos), e.radius, Vector2(0.7, -0.4))[0]
    e._move_by(Vector2(0.7, -0.4))
    assert e.pos == want
    sim.finish()


def test_bow_shoots_quickly_at_hverafugl():
    """Hverafugl er uppi í um 1,2 s: Boginn dregur aðeins short_ms að honum (ekki draw_ms)."""
    from solhvorf.sim import policy
    from solhvorf.sim.perception import Creature
    import random
    from solhvorf.sim.bot import Action, Bot
    b = Bot("byrjandi", "bogi", random.Random(1))
    tac = b.tactics
    player = SimpleNamespace(x=0.0, y=0.0, dead=False, primary_cd_ms=0.0, secondary_cd_ms=1.0,
                             oil=50.0, special_cost=10.0)
    snap = SimpleNamespace(player=player, time_s=1.0, props=())
    for kind, want in (("hverafugl", b.profile["short_ms"]), ("draugur", b.profile["draw_ms"])):
        tgt = Creature(1, kind, 150.0, 0.0, 0.0, 0.0, 5.0, False, "surface", 1.0, False, False,
                       3, True, False, False)
        tac.hold_start = None
        act = Action(b.keys, lmb=True, aim=(150.0, 0.0))
        tac.adjust(snap, tgt, [tgt], [], act)
        assert tac.hold_ms == want, (kind, tac.hold_ms)
    assert "hverafugl" in policy.QUICK_SHOT


@pytest.mark.parametrize("seed, weapon, skill, veteran, gating, steps", [
    # Hurðaskellir fastur við vegg (fresh): I07 s25170 h3
    (7002, "atgeir", "godur", False, True, 25400),
    # Sunna föst í horni á flótta undan Kuldaskýjum (fresh): I07 s13660 h2
    (7003, "rimmugygur", "godur", False, True, 13900),
    # Hverafugl og byrjandi með Boga (veteran): I07 s4510 h1
    (7001, "bogi", "byrjandi", True, None, 4800),
])
def test_gate_runs_round3_no_longer_stall(seed, weapon, skill, veteran, gating, steps):
    from solhvorf.sim.harness import Sim
    sim = Sim(seed, weapon, skill, veteran=veteran, gating=gating, audio=False,
              metrics=False).setup()
    for _ in range(steps):
        if not sim.step():
            break
    bad = [v for v in sim.violations if v.startswith(("I07", "I17"))]
    assert not bad, bad
    assert sim.result != "stuck", sim.stuck_reason
    sim.finish()


@pytest.mark.parametrize("skill", ["byrjandi", "medal", "godur"])
@pytest.mark.parametrize("x0", [137.0, 141.0, 158.0, 163.0])
def test_chase_dir_enters_one_tile_passage(skill, x0):
    """Eins tile breið göng (Kross, súlur): eltingarhamurinn kemst inn í þau úr hvaða stöðu
    sem er fyrir framan þau, líka byrjandi sem ákveður aðeins á 250 ms fresti (áður
    sveiflaðist hann til hliðanna fyrir framan göngin; balance gate 7001 · fotbitur)."""
    import random
    from solhvorf.sim.bot import Bot
    from solhvorf.world.floor import Floor, T_FLOOR
    floor = Floor(16, 12)
    floor.fill_rect(1, 1, 14, 2, T_FLOOR)      # efri salur (y 1–2)
    floor.fill_rect(9, 3, 1, 3, T_FLOOR)       # göng x = 9, y 3–5
    floor.fill_rect(1, 6, 14, 5, T_FLOOR)      # neðri salur (y 6–10)
    floor.seen = {(x, y) for y in range(12) for x in range(16)}
    b = Bot(skill, "atgeir", random.Random(1))
    snap = SimpleNamespace(floor=floor, floor_key=1, time_s=0.0,
                           player=SimpleNamespace(x=x0, y=101.0))
    b.nav.sync(snap, force=True)
    goal_i = 1 * b.nav.W + 8                    # (8, 1) í efri salnum
    x, y = x0, 101.0
    for _ in range(40):
        snap.player = SimpleNamespace(x=x, y=y)
        d = b._chase_dir(snap, goal_i)
        assert d is not None, (x, y)
        x, y = b._sim_move(floor, x, y, d[0], d[1], max(6, b.replan_steps))
        if y < 3 * TILE:
            break
    assert y < 3 * TILE, (skill, x0, x, y)
