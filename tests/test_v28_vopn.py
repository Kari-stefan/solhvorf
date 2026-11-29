"""v3 · V28 (PLAN-V3.md, V28): þrjú ný vopn, Rimmugýgur, Bogi og Fótbítur.

Tölur koma úr `WEAPONS[id]` (stillanlegar, V47), ekki bókstöfum; aðeins reglurnar eru
bókstafir (hvaða vopn eru til, röð, „Boss hæðar n“, eitt högg í glugga, ekkert vank á Boss).
Gervi-`world` úr tests/test_enemies.py eins og tests/test_weapons.py; Skrið, svell, veggir,
læstar dyr og eldstæði á ALVÖRU hæðum.

Prófin `test_bot_*` nota policy.WeaponTactics beint (bot.py les WEAPON_PROFILES og kallar á
adjust eftir samsetningu; kóðabútur V28).
"""

import math
import os
import random
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402
from pygame.math import Vector2  # noqa: E402

from solhvorf import config, strings  # noqa: E402
from solhvorf.combat import weapons as _weapons  # noqa: E402,F401  (á undan v28_vopn)
from solhvorf.combat import v28_vopn  # noqa: E402
from solhvorf.combat.collision import circle_hits_wall  # noqa: E402
from solhvorf.combat.v28_vopn import Bogi, Fotbitur, Rimmugygur  # noqa: E402
from solhvorf.combat.weapons import WEAPON_CLASSES, Weapon  # noqa: E402
from solhvorf.config import FIXED_DT, PALETTE, PLAYER, TILE, WEAPONS  # noqa: E402
from solhvorf.content.packs import v28_vopn as pack  # noqa: E402
from solhvorf.entities.enemies import Draugur  # noqa: E402
from solhvorf.entities.entity import Entity  # noqa: E402
from solhvorf.entities.projectile import Projectile  # noqa: E402
from solhvorf.meta.progression import MetaProgression  # noqa: E402
from solhvorf.meta.save import default_save  # noqa: E402
from solhvorf.render import handheld  # noqa: E402
from solhvorf.render.assets import AssetFactory  # noqa: E402
from solhvorf.sim import policy  # noqa: E402
from solhvorf.sim.perception import Threat  # noqa: E402
from solhvorf.sprites import EXTRA_SPRITES  # noqa: E402
from solhvorf.world.floor import T_ICE  # noqa: E402

from test_enemies import CY, make_world  # noqa: E402

NEW = ("rimmugygur", "bogi", "fotbitur")
R, B, F = (WEAPONS[w] for w in NEW)
STEP_MS = FIXED_DT * 1000.0
REPS = 200


@pytest.fixture(autouse=True)
def assets():
    old = Entity.assets
    Entity.assets = AssetFactory()
    yield Entity.assets
    Entity.assets = old


# ══ Hjálparföll (gervi-world) ══════════════════════
def setup(cls, player_x=20 * TILE + 8, oil=50.0, lit=True):
    world = make_world(player_x=player_x, lit=lit)
    world.props = []
    world.braziers = []
    player = world.player
    player.lantern.oil = oil
    weapon = cls(player, world)
    player.equip(weapon)
    aim(player, 0.0)
    return world, player, weapon


def aim(player, deg):
    a = math.radians(deg)
    player.aim = player.pos + Vector2(math.cos(a), math.sin(a)) * 100


def at(player, deg, dist):
    a = math.radians(deg)
    return player.pos + Vector2(math.cos(a), math.sin(a)) * dist


def place(world, pos, radius=None, lit=True):
    d = Draugur(world, Vector2(pos))
    d.lit = lit
    d.hp = d.max_hp = 200
    if radius is not None:
        d.radius = radius
    return d


def hold_release(world, weapon, ms, enemies=()):
    """LMB haldið í ms (eitt kall), svo sleppt; skilar True ef höggið/skotið fór."""
    world.collision.rebuild(list(enemies))
    weapon.primary(pressed=True, held=True, dt=ms / 1000.0)
    return weapon.primary(pressed=False, held=False, dt=FIXED_DT)


def tap_lmb(world, weapon, enemies=()):
    world.collision.rebuild(list(enemies))
    return weapon.primary(pressed=True, held=False, dt=FIXED_DT)


# ══ Skráningin ════════════════════════════════════
def test_registered_after_the_four_in_order():
    assert tuple(WEAPONS)[-3:] == NEW and tuple(WEAPONS)[:4] == (
        "atgeir", "sax", "slongva", "stafur")
    for wid, cls in zip(NEW, (Rimmugygur, Bogi, Fotbitur)):
        assert WEAPON_CLASSES[wid] is cls and cls.__bases__ == (Weapon,)
        assert cls.weapon_id == wid and WEAPONS[wid]["cls"] == cls.__name__
    assert [WEAPONS[w]["cost"] for w in NEW] == [300, 400, 500]
    assert [WEAPONS[w]["requires"] for w in NEW] == ["natttroll", "jolakottur", "gryla"]
    assert [strings.WEAPON_NAMES[w] for w in NEW] == ["Rimmugýgur", "Bogi", "Fótbítur"]
    assert strings.WEAPON_STYLES["rimmugygur"] == "Þungi: hlaðið hringhögg og skrið á svelli."
    assert strings.WEAPON_STYLES["bogi"] == "Drægni: dregið skot og örvar sem kvikna við eldstæði."
    assert strings.WEAPON_STYLES["fotbitur"] == "Vörn: berðu af þér á réttu augnabliki."
    assert [strings.WEAPON_REQUIREMENTS[w] for w in NEW] == [
        "Nátttröllið sigrað einu sinni", "Jólakötturinn sigraður einu sinni",
        "Grýla sigruð einu sinni"]
    assert "arc" not in B["lmb"] and "arc" in R["lmb"] and "arc" in F["lmb"]


def test_total_cost_is_3660():
    assert MetaProgression.total_cost() == 3660


# ══ Rimmugýgur ════════════════════════════════════
def test_rimmugygur_hit_damage():
    world, p, w = setup(Rimmugygur)
    d = place(world, at(p, 0, 20))
    assert hold_release(world, w, 100, [d])
    assert d.hp == 200 - R["lmb"]["damage"] and w.last_strike == "hit"


@pytest.mark.parametrize("off,hit", [(-1, True), (1, False)])
def test_rimmugygur_hit_arc(off, hit):
    world, p, w = setup(Rimmugygur)
    d = place(world, at(p, R["lmb"]["arc"] / 2 + off, 20), radius=0)
    hold_release(world, w, 100, [d])
    assert (d.hp < 200) is hit


@pytest.mark.parametrize("off,hit", [(-0.5, True), (0.5, False)])
def test_rimmugygur_hit_range(off, hit):
    world, p, w = setup(Rimmugygur)
    d = place(world, at(p, 0, R["lmb"]["range"] + 6 + off), radius=6)
    hold_release(world, w, 100, [d])
    assert (d.hp < 200) is hit


def test_rimmugygur_interval_knockback_and_oil():
    world, p, w = setup(Rimmugygur, oil=50.0)
    d = place(world, at(p, 0, 20))
    hold_release(world, w, 100, [d])
    assert w.primary_cd_ms == pytest.approx(R["lmb"]["interval_ms"])
    assert p.lantern.oil == pytest.approx(50.0 + R["lmb"]["oil"])
    assert d._kb_vel.length() > 0
    dps = R["lmb"]["damage"] / (R["lmb"]["interval_ms"] / 1000.0)
    assert dps == pytest.approx(28.6, abs=0.05)


def test_rimmugygur_charge_threshold():
    ms = R["lmb"]["charge_ms"]
    for held, kind in ((ms - 1, "hit"), (ms, "spin")):
        world, p, w = setup(Rimmugygur)
        d = place(world, at(p, 0, 20))
        world.collision.rebuild([d])
        w.primary(pressed=True, held=True, dt=(held / 2) / 1000.0)
        assert w.primary(pressed=False, held=True, dt=(held / 2) / 1000.0) is False
        assert d.hp == 200                              # ekkert högg meðan haldið er
        assert w.primary(pressed=False, held=False, dt=FIXED_DT)
        assert w.last_strike == kind
        dmg = R["lmb"]["spin"]["damage"] if kind == "spin" else R["lmb"]["damage"]
        assert d.hp == 200 - dmg


def test_rimmugygur_spin_numbers():
    spin = R["lmb"]["spin"]
    world, p, w = setup(Rimmugygur, oil=50.0)
    behind = place(world, at(p, 180, spin["range"] + 6 - 0.5), radius=6)
    far = place(world, at(p, 90, spin["range"] + 6 + 0.5), radius=6)
    assert hold_release(world, w, R["lmb"]["charge_ms"], [behind, far])
    assert behind.hp == 200 - spin["damage"] and far.hp == 200
    assert spin["arc"] == 360
    assert p.lantern.oil == pytest.approx(50.0 + spin["oil"])
    assert w.primary_cd_ms == pytest.approx(spin["recover_ms"])
    world2, p2, w2 = setup(Rimmugygur)
    d = place(world2, at(p2, 0, 20))
    hold_release(world2, w2, R["lmb"]["charge_ms"], [d])
    k_spin = d._kb_vel.length()
    world3, p3, w3 = setup(Rimmugygur)
    d3 = place(world3, at(p3, 0, 20))
    hold_release(world3, w3, 100, [d3])
    assert k_spin / d3._kb_vel.length() == pytest.approx(
        spin["knockback_px"] / R["lmb"]["knockback_px"])


def test_rimmugygur_slows_while_charging_and_dash_cd():
    world, p, w = setup(Rimmugygur)
    base = p.walk_speed
    assert p.stat("dash_cd_mult", 1.0) == pytest.approx(R["dash_cooldown_mult"])
    w.primary(pressed=True, held=True, dt=FIXED_DT)
    assert p.walk_speed == pytest.approx(base * R["lmb"]["charge_speed_mult"])
    w.primary(pressed=False, held=False, dt=FIXED_DT)
    assert p.walk_speed == pytest.approx(base)


def _slide_until_done(p, limit=60):
    for _ in range(limit):
        p.update(FIXED_DT)
        if not p.sliding:
            return
    raise AssertionError("Skrið hætti ekki")


def test_skrid_cost_cooldown_iframes_damage_once_no_dash_used():
    rmb = R["rmb"]
    world, p, w = setup(Rimmugygur, oil=50.0)
    on_path = place(world, at(p, 0, 50))
    near = place(world, at(p, 0, 60) + Vector2(0, rmb["radius"] + on_path.radius - 1))
    off = place(world, at(p, 0, 60) + Vector2(0, rmb["radius"] + on_path.radius + 2))
    world.collision.rebuild([on_path, near, off])
    start = Vector2(p.pos)
    assert w.secondary(pressed=True, dt=FIXED_DT)
    assert p.lantern.oil == pytest.approx(50.0 - rmb["cost"])
    assert w.secondary_cd_ms == pytest.approx(rmb["cooldown_ms"])
    assert p.iframes_ms == pytest.approx(rmb["iframes_ms"]) and p.state == "dash"
    _slide_until_done(p)
    assert (p.pos - start).length() == pytest.approx(rmb["distance"], abs=2)
    assert on_path.hp == 200 - rmb["damage"] and near.hp == 200 - rmb["damage"]
    assert off.hp == 200
    assert world.bus.of("dash_used") == []
    assert p.dash_cooldown_ms == 0.0
    assert w.trail                                    # slóðin sést (viðbótin teiknar)


# ── Skrið á ALVÖRU hæð 2 ──
def _game_b2(seed=None):
    from solhvorf.scenes import _new_game
    from solhvorf.scenes.base import new_run, protect
    game = _new_game()
    kw = {} if seed is None else {"seed": seed}
    run = new_run(game, biome=2, weapon="rimmugygur", **kw)
    protect(run, oil=100)
    return game, run


def _center(t):
    return Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)


def _clear_line(floor, a, d, length, r):
    for s in range(0, int(length) + 6, 2):
        q = a + d * s
        if circle_hits_wall(floor.is_wall, q.x, q.y, r):
            return False
    return True


def _find_start(run, want_ice, length):
    floor = run.floor
    for room in floor.rooms:
        for t in room.interior_tiles():
            if not floor.is_floor_tile(*t) or floor.is_wall(*t):
                continue
            if (floor.tiles[t[1]][t[0]] == T_ICE) != want_ice:
                continue
            a = _center(t)
            for deg in range(0, 360, 45):
                d = Vector2(1, 0).rotate(deg)
                if _clear_line(floor, a, d, length, PLAYER["radius"] + 1):
                    return a, d
    return None


def _slide_from(run, pos, d):
    p = run.player
    p.pos = Vector2(pos)
    p.prev_pos = Vector2(pos)
    p.ice_vel = Vector2(0, 0)
    p.move_input = Vector2(0, 0)
    p.aim = p.pos + d * 100
    w = p.weapon
    w.secondary_cd_ms = 0.0
    p.lantern.oil = 100.0
    p.iframes_ms = 0.0
    assert w.secondary(pressed=True, dt=FIXED_DT)
    _slide_until_done(p)
    return (p.pos - Vector2(pos)).length()


def test_skrid_distance_96_and_160_on_ice():
    game, run = _game_b2()
    try:
        assert isinstance(run.player.weapon, Rimmugygur)
        plain = _find_start(run, False, R["rmb"]["distance"])
        ice = _find_start(run, True, R["rmb"]["ice_distance"])
        assert plain is not None and ice is not None
        assert _slide_from(run, *plain) == pytest.approx(R["rmb"]["distance"], abs=2)
        assert run.floor.tiles[int(ice[0].y // TILE)][int(ice[0].x // TILE)] == T_ICE
        assert _slide_from(run, *ice) == pytest.approx(R["rmb"]["ice_distance"], abs=2)
    finally:
        game.close()


def test_skrid_never_through_wall_or_locked_door():
    from solhvorf.scenes.base import begin_fight
    game, run = _game_b2()
    try:
        floor = run.floor
        rooms = [r for r in floor.rooms if r.type == "combat"]
        rooms.sort(key=lambda r: -sum(1 for t in r.interior_tiles()
                                       if floor.tiles[t[1]][t[0]] == T_ICE))
        room = rooms[0]
        begin_fight(game, run, room)
        gates = run.room_gates[room.index]
        assert gates and all(g.closed for g in gates)
        doors = {t for g in gates for t in g.tiles}
        tiles = [t for t in room.interior_tiles()
                 if floor.is_floor_tile(*t) and not floor.is_wall(*t)]
        ice = [t for t in tiles if floor.tiles[t[1]][t[0]] == T_ICE]
        door_adj = [t for t in tiles if any((t[0] + dx, t[1] + dy) in doors
                                            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        corners = [t for t in tiles
                   if sum(floor.is_wall(t[0] + dx, t[1] + dy)
                          for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 2]
        corner_ice = [t for t in corners if t in ice] or corners
        assert door_adj and corners and ice
        rng = random.Random(28)
        p = run.player
        for i in range(REPS):
            pool = (door_adj, corner_ice, ice)[i % 3]
            t = rng.choice(pool)
            a = _center(t)
            if circle_hits_wall(floor.is_wall, a.x, a.y, p.radius):
                continue
            if i % 2 == 0 and doors:
                goal = _center(rng.choice(sorted(doors)))
                d = goal - a
                d = d.normalize() if d.length_squared() > 0 else Vector2(1, 0)
            else:
                d = Vector2(1, 0).rotate(rng.uniform(0, 360))
            _slide_from(run, a, d)
            tile = floor.tile_at(p.pos)
            assert not floor.is_wall(*tile), (i, p.pos)
            assert room.contains_tile(*tile), (i, p.pos)
    finally:
        game.close()


# ══ Bogi ══════════════════════════════════════════
def test_bogi_draw_interpolates():
    lmb = B["lmb"]
    for ms in (0, lmb["draw_ms"] / 2, lmb["draw_ms"]):
        world, p, w = setup(Bogi)
        if ms == 0:
            assert tap_lmb(world, w)
        else:
            assert hold_release(world, w, ms)
        t = ms / lmb["draw_ms"]
        proj = world.projectiles[-1]
        assert proj.damage == round(lmb["damage_min"] + (lmb["damage"] - lmb["damage_min"]) * t)
        assert proj.velocity.length() == pytest.approx(
            lmb["speed_min"] + (lmb["speed"] - lmb["speed_min"]) * t)
        assert proj.max_range == pytest.approx(
            lmb["range_min"] + (lmb["range"] - lmb["range_min"]) * t)
        assert proj.pierce == (lmb["pierce_full"] if t >= 1 else 1)
        assert proj.owner == "player" and proj.sprite == v28_vopn.ARROW_SPRITE
    assert (lmb["damage_min"], lmb["damage"]) == (6, 22)


def test_bogi_interval_and_slow_while_drawing():
    lmb = B["lmb"]
    world, p, w = setup(Bogi)
    base = p.walk_speed
    w.primary(pressed=True, held=True, dt=FIXED_DT)
    assert w.drawing and p.walk_speed == pytest.approx(base * lmb["draw_speed_mult"])
    w.primary(pressed=False, held=False, dt=FIXED_DT)
    assert p.walk_speed == pytest.approx(base)
    assert w.primary_cd_ms == pytest.approx(lmb["interval_ms"])
    assert w.primary(pressed=True, held=True, dt=FIXED_DT) is False     # bið á milli skota
    assert world.bus.of("weapon_shot")[0]["weapon"] == "bogi"


def _fly(world, w, steps=60, enemies=()):
    for _ in range(steps):
        w.update(FIXED_DT)
        world.collision.rebuild(list(enemies))
        world.collision.step_projectiles([q for q in world.projectiles if q.alive],
                                         list(enemies), world.player, FIXED_DT)


def test_bogi_full_draw_hit_gives_oil_partial_does_not():
    for ms, gain in ((B["lmb"]["draw_ms"], B["lmb"]["oil_full"]), (300, 0)):
        world, p, w = setup(Bogi, oil=50.0)
        d = place(world, at(p, 0, 80))
        hold_release(world, w, ms, [d])
        _fly(world, w, enemies=[d])
        assert d.hp < 200
        assert p.lantern.oil == pytest.approx(50.0 + gain)


def test_bogi_volley_five_in_fan():
    rmb = B["rmb"]
    world, p, w = setup(Bogi, oil=50.0)
    assert w.secondary(pressed=True, dt=FIXED_DT)
    shots = world.projectiles
    assert len(shots) == rmb["count"] == 5
    angles = sorted(math.degrees(math.atan2(s.velocity.y, s.velocity.x)) for s in shots)
    assert angles[-1] - angles[0] == pytest.approx(rmb["spread"])
    for s in shots:
        assert s.damage == rmb["damage"] and s.max_range == rmb["range"]
        assert s.velocity.length() == pytest.approx(rmb["speed"])
    assert p.lantern.oil == pytest.approx(50.0 - rmb["cost"])
    assert w.secondary_cd_ms == pytest.approx(rmb["cooldown_ms"])


def test_glodaror_ignites_near_lit_brazier_only():
    from solhvorf.scenes import _new_game
    from solhvorf.scenes.base import new_run, protect, step
    glow = B["glow"]
    game = _new_game()
    try:
        run = new_run(game, biome=1, weapon="bogi")
        protect(run, oil=100)
        floor = run.floor
        p = run.player
        found = None
        for b in run.braziers:
            for deg in range(0, 360, 45):
                d = Vector2(1, 0).rotate(deg)
                start = b.pos - d * 40
                if _clear_line(floor, start, d, 120, 4) and \
                        not circle_hits_wall(floor.is_wall, start.x, start.y, p.radius):
                    found = (b, start, d)
                    break
            if found:
                break
        assert found is not None
        b, start, d = found
        results = {}
        for case in ("lit", "unlit", "away"):
            if case == "unlit":
                if b.lit:
                    b.lit = False
            else:
                b.ignite()
            w = p.weapon
            w.primary_cd_ms = 0.0
            w.arrows = []
            p.pos = Vector2(start)
            p.prev_pos = Vector2(start)
            p.aim = p.pos + (d if case != "away" else -d) * 100
            w.primary(pressed=True, held=True, dt=B["lmb"]["draw_ms"] / 1000.0)
            w.primary(pressed=False, held=False, dt=FIXED_DT)
            proj = w.arrows[-1][0]
            dmg0 = proj.damage
            for _ in range(10):
                p.aim = p.pos + (d if case != "away" else -d) * 100
                step(game)
                protect(run)
            results[case] = (proj.damage, proj.light_radius, dmg0)
        lit_dmg, lit_light, base = results["lit"]
        assert lit_dmg == round(base * glow["damage_mult"])
        assert lit_light == glow["light_radius"]
        assert results["unlit"][:2] == (base, 0.0)
        assert results["away"][:2] == (base, 0.0)
    finally:
        game.close()


# ══ Fótbítur ══════════════════════════════════════
def test_fotbitur_swing_numbers():
    lmb = F["lmb"]
    world, p, w = setup(Fotbitur, oil=50.0)
    d = place(world, at(p, 0, 20))
    edge = place(world, at(p, lmb["arc"] / 2 + 1, 20), radius=0)
    far = place(world, at(p, 0, lmb["range"] + 6 + 0.5), radius=6)
    assert tap_lmb(world, w, [d, edge, far])
    assert d.hp == 200 - lmb["damage"] and edge.hp == 200 and far.hp == 200
    assert w.primary_cd_ms == pytest.approx(lmb["interval_ms"])
    assert p.lantern.oil == pytest.approx(50.0 + lmb["oil"])
    assert lmb["damage"] / (lmb["interval_ms"] / 1000.0) == pytest.approx(29.4, abs=0.05)


def _parry_setup():
    world, p, w = setup(Fotbitur, oil=50.0)
    p.iframes_ms = 0.0
    attacker = place(world, at(p, 0, 14))
    return world, p, w, attacker


@pytest.mark.parametrize("when,blocked", [("before", False), ("inside", True),
                                          ("after", False)])
def test_parry_blocks_exactly_one_hit_inside_window(when, blocked):
    window = F["rmb"]["window_ms"]
    world, p, w, a = _parry_setup()
    hp = p.hp
    if when == "before":
        assert p.take_damage(1, a) is True            # 1 ms áður en ýtt er á RMB
        assert p.hp == hp - 1
        return
    assert w.secondary(pressed=True, dt=FIXED_DT)
    assert p.lantern.oil == pytest.approx(50.0 - F["rmb"]["cost"])
    w.update((window - 1 if when == "inside" else window + 1) / 1000.0)
    got = p.take_damage(1, a)
    assert got is (not blocked)
    assert p.hp == (hp if blocked else hp - 1)
    if blocked:
        assert w.parried == 1 and not w.guarding
        assert p.lantern.oil == pytest.approx(50.0 - F["rmb"]["cost"] + F["rmb"]["oil"])
        assert a.stun_ms == pytest.approx(F["rmb"]["stun_ms"])
        assert world.bus.of("player_hit") == []


def test_parry_second_hit_in_window_hurts():
    world, p, w, a = _parry_setup()
    other = place(world, at(p, 180, 14))
    hp = p.hp
    w.secondary(pressed=True, dt=FIXED_DT)
    w.update(0.05)
    assert p.take_damage(1, a) is False and p.hp == hp
    w.update(0.05)                                    # enn innan 280 ms frá RMB
    assert p.take_damage(1, other) is True and p.hp == hp - 1


def test_parry_stunned_attacker_takes_double():
    world, p, w, a = _parry_setup()
    w.secondary(pressed=True, dt=FIXED_DT)
    p.take_damage(1, a)
    w.update(FIXED_DT)
    w.primary_cd_ms = 0.0
    tap_lmb(world, w, [a])
    assert a.hp == 200 - F["lmb"]["damage"] * F["rmb"]["stun_damage_mult"]
    w.update(F["rmb"]["stun_ms"] / 1000.0)
    w.primary_cd_ms = 0.0
    hp = a.hp
    tap_lmb(world, w, [a])
    assert a.hp == hp - F["lmb"]["damage"]          # vankinu lokið: venjulegt damage


def test_parry_boss_no_stun_double_next_swing():
    world, p, w, _ = _parry_setup()
    stunned = []
    boss = SimpleNamespace(boss_id="natttroll", pos=at(p, 0, 20), dead=False,
                           stun=lambda ms: stunned.append(ms))
    w.secondary(pressed=True, dt=FIXED_DT)
    assert p.take_damage(2, boss) is False
    assert stunned == [] and w.boss_bonus_ms == pytest.approx(F["rmb"]["boss_window_ms"])
    d = place(world, at(p, 0, 20))
    w.update(0.5)
    tap_lmb(world, w, [d])
    assert d.hp == 200 - F["lmb"]["damage"] * F["rmb"]["boss_mult"]
    w.primary_cd_ms = 0.0
    tap_lmb(world, w, [d])                            # aðeins næsta sveifla
    assert d.hp == 200 - F["lmb"]["damage"] * (F["rmb"]["boss_mult"] + 1)
    # Bónusinn fellur niður eftir boss_window_ms
    world2, p2, w2, _ = _parry_setup()
    w2.secondary(pressed=True, dt=FIXED_DT)
    p2.take_damage(2, boss)
    w2.update(F["rmb"]["boss_window_ms"] / 1000.0 + 0.01)
    d2 = place(world2, at(p2, 0, 20))
    tap_lmb(world2, w2, [d2])
    assert d2.hp == 200 - F["lmb"]["damage"]


def test_parry_reflects_enemy_projectile():
    rmb = F["rmb"]
    world, p, w, _ = _parry_setup()
    shooter = place(world, at(p, 0, 120))
    proj = world.spawn_projectile(pos=at(p, 0, rmb["reflect_px"] + p.radius),
                                  velocity=Vector2(-150, 0), damage=1, owner="enemy",
                                  radius=2, max_range=200, source=shooter)
    w.secondary(pressed=True, dt=FIXED_DT)
    w.update(FIXED_DT)
    assert proj.owner == "player" and proj.damage == rmb["reflect_damage"]
    assert proj.velocity.x > 0 and proj.source is p
    assert w.parried == 1 and not w.guarding
    assert shooter.stun_ms == pytest.approx(rmb["stun_ms"])
    # skot sem hittir í glugganum kastast líka til baka
    world2, p2, w2, _ = _parry_setup()
    hit = Projectile().reset(pos=at(p2, 0, 60), velocity=Vector2(-150, 0), damage=1,
                             owner="enemy", radius=2, max_range=200)
    w2.secondary(pressed=True, dt=FIXED_DT)
    hp = p2.hp
    assert p2.take_damage(1, hit) is False and p2.hp == hp
    assert hit.owner == "player" and hit.damage == rmb["reflect_damage"]


def test_guard_hook_and_pay_hp():
    world = make_world()
    p = world.player
    p.iframes_ms = 0.0
    calls = []
    p.guard_hook = lambda pl, amount, src: calls.append((amount, src)) or True
    assert p.take_damage(1, "lava") is False and p.hp == PLAYER["max_hp"]
    assert calls == [(1, "lava")]
    p.guard_hook = None
    # V32: pay_hp — minnst 1 líf, hp_changed, ekkert player_hit, engar i-frames
    world2 = make_world()
    q = world2.player
    q.iframes_ms = 0.0
    assert q.pay_hp(2, "blotsteinn") == 2 and q.hp == PLAYER["max_hp"] - 2
    assert q.iframes_ms == 0.0 and q.hurt_ms == 0.0
    assert world2.bus.of("player_hit") == []
    assert world2.bus.of("hp_changed")[-1]["hp"] == q.hp
    q.hp = 2
    assert q.pay_hp(5, "nykurtjorn") == 1 and q.hp == 1 and not q.dead


# ══ Skilyrði: Boss hæðar n ═══════════════════════
def test_requirement_any_boss_of_floor(monkeypatch):
    monkeypatch.setitem(config.BOSSES, "gervi", {"biome": 1})
    data = default_save()
    meta = MetaProgression(data)
    assert not meta.weapon_requirement_met("slongva")
    assert not meta.weapon_requirement_met("rimmugygur")
    data["meta"]["bosses_defeated"]["gervi"] = 1
    assert meta.weapon_requirement_met("slongva")
    assert meta.weapon_requirement_met("rimmugygur")
    assert not meta.weapon_requirement_met("stafur")
    assert not meta.weapon_requirement_met("bogi")
    assert not meta.weapon_requirement_met("fotbitur")
    data["meta"]["bosses_defeated"]["gryla"] = 1
    assert meta.weapon_requirement_met("fotbitur")
    assert meta.weapon_requirement_met("sax") and meta.weapon_requirement_met("atgeir")


# ══ Vopnakistan og rekkinn ════════════════════════
def _chest_game():
    from solhvorf.scenes import _new_game
    from solhvorf.scenes.base import _hub, _walk_to, tap
    game = _new_game()
    hub = _hub(game, silver=5000)
    game.save_data["meta"]["weapons_unlocked"] = list(WEAPONS)
    _walk_to(game, hub, hub.chest, (-16, 8))
    tap(game, "e")
    assert hub.panel == "weapons"
    return game, hub


def _focus_drawn(game, hub):
    from solhvorf.config import COLORS
    game.step_frame(FIXED_DT, [])
    r = hub.weapon_row_at(hub.focus)
    assert r is not None
    want = tuple(pygame.Color(COLORS["focus"]))[:3]
    return tuple(game.screen.get_at((r.x, r.centery)))[:3] == want


def test_chest_scrolls_seven_rows():
    from solhvorf.scenes.base import tap
    from solhvorf.states.hub import CHEST_VISIBLE, weapon_row_rect
    game, hub = _chest_game()
    try:
        n = len(WEAPONS)
        assert hub.row_count() == n == 7 and CHEST_VISIBLE == 4
        for i in range(4):
            assert weapon_row_rect(i) == pygame.Rect(252, 162 + 103 * i, 776, 85)
        seen = []
        for k in range(1, n):
            tap(game, "s")
            assert hub.focus == k and hub.weapon_visible(hub.focus)
            assert _focus_drawn(game, hub)
            seen.append(hub.weapon_scroll)
        assert seen == [0, 0, 0, 1, 2, 3] and hub.weapon_max_scroll() == 3
        assert hub.weapon_row_at(6) == weapon_row_rect(3) and hub.weapon_row_at(0) is None
        # ▲ sést þegar skrunað er, ▼ ekki neðst
        from solhvorf.ui.layout import WEAPON_CHEST
        arrows = WEAPON_CHEST["arrows"]
        up = (arrows["x"], arrows["up_y"] + 1)
        down = (arrows["x"], arrows["down_y"] + arrows["rows"] * arrows["cell"] - 1)
        from solhvorf.config import COLORS
        gold = tuple(pygame.Color(COLORS["focus"]))[:3]
        assert tuple(game.screen.get_at(up))[:3] == gold
        assert tuple(game.screen.get_at(down))[:3] != gold
        # músarhjólið: upp færir fókusinn upp og skrunar
        for k in range(n - 1):
            ev = pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=1, flipped=False)
            game.step_frame(FIXED_DT, [ev])
            assert hub.focus == n - 2 - k and hub.weapon_visible(hub.focus)
        assert hub.weapon_scroll == 0 and _focus_drawn(game, hub)
        assert tuple(game.screen.get_at(down))[:3] == gold
        # W frá efstu línu fer í síðustu (hringur) og skrunar þangað
        tap(game, "w")
        assert hub.focus == n - 1 and hub.weapon_scroll == 3
        # Enter velur vopnið í fókus (Fótbítur)
        tap(game, "return")
        assert game.meta.selected_weapon == "fotbitur"
    finally:
        game.close()


def test_rack_two_rows_no_overlap():
    from solhvorf.states.hub import RACK_CENTERS, RACK_CENTERS_2, RACK_ROW2_DY, RACK_Y, \
        WEAPON_ORDER, rack_slot
    assert RACK_CENTERS == (228, 242, 256, 270) and RACK_CENTERS_2 == (235, 249, 263)
    assert rack_slot(4) == (235, RACK_Y + RACK_ROW2_DY) and RACK_ROW2_DY == 14
    pts = {}
    for i, wid in enumerate(WEAPON_ORDER):
        img = Entity.assets.sprite("w_" + wid)
        c, y = rack_slot(i)
        x0, y0 = c - img.get_width() // 2, y + 1
        pts[wid] = {(x0 + x, y0 + yy) for yy in range(img.get_height())
                    for x in range(img.get_width()) if img.get_at((x, yy)).a}
        assert pts[wid]
    ids = list(pts)
    assert len(ids) == 7
    for a in range(len(ids)):
        for b in range(a + 1, len(ids)):
            assert not (pts[ids[a]] & pts[ids[b]]), (ids[a], ids[b])


def test_rack_shows_new_weapons_on_second_shelf():
    from solhvorf.scenes import _new_game
    from solhvorf.scenes.base import _hub, step
    from solhvorf.states.hub import RACK_ROW2_DY, RACK_X, RACK_Y
    imgs = []
    for unlocked in (["atgeir"], list(WEAPONS)):
        game = _new_game()
        try:
            hub = _hub(game)
            game.save_data["meta"]["weapons_unlocked"] = unlocked
            step(game, 2)
            room = hub.room
            x, y = room.xy(RACK_X[0], RACK_Y + RACK_ROW2_DY)
            imgs.append(pygame.image.tobytes(
                room._image.subsurface((x, y, RACK_X[1] - RACK_X[0], 16)), "RGB"))
        finally:
            game.close()
    assert imgs[0] != imgs[1]


# ══ Grid ═════════════════════════════════════════
def test_new_grids_palette_and_sizes():
    sizes = {"hw_rimmugygur_e": (16, 7), "hw_rimmugygur_ne": (12, 12),
             "hw_bogi_e": (7, 15), "hw_bogi_ne": (12, 12),
             "hw_fotbitur_e": (14, 5), "hw_fotbitur_ne": (10, 10)}
    for name in ("w_rimmugygur", "w_bogi", "w_fotbitur", "w_or", "w_skjoldur"):
        sizes[name] = (16, 16)
    for name, (w, h) in sizes.items():
        grid = EXTRA_SPRITES[name]["grid"]
        assert len(grid) == h and all(len(r) == w for r in grid), name
        assert set("".join(grid)) <= set(PALETTE) | {"."}, name
        assert pack.SPRITES[name] == grid


@pytest.mark.parametrize("weapon", NEW)
def test_handheld_grids_for_new_weapons(weapon):
    assert handheld.has_grids(weapon)
    world = make_world(player_x=12 * 16, player_y=CY)
    p = world.player
    p.iframes_ms = 1e9
    p.equip(WEAPON_CLASSES[weapon](p, world))
    cam = (100, 20)
    for k in range(8):
        for off in (-20, 0, 20):
            p.aim = p.pos + Vector2(1, 0).rotate(45.0 * k + off) * 80
            p.move_input = Vector2(0, 0)
            p.update(FIXED_DT)
            img = p.sprite_image()
            sx, sy = p.screen_pos(cam, 1.0)
            left, top = p.sprite_topleft(img, sx, sy)
            held = p.held_weapon(left, top, p.anim_pose())
            assert held is not None, (weapon, k)
            himg, (x, y) = held
            area = pygame.Rect(left, top, img.get_width(), img.get_height()).inflate(32, 32)
            n = 0
            for yy in range(himg.get_height()):
                for xx in range(himg.get_width()):
                    if himg.get_at((xx, yy)).a:
                        n += 1
                        assert area.collidepoint(x + xx, y + yy), (weapon, k, off)
            assert n > 0


# ══ Botinn (policy.WeaponTactics) ════════════════
def _pv(**kw):
    base = dict(x=100.0, y=100.0, radius=5.0, hp=6, max_hp=6, oil=80.0, dead=False,
                primary_cd_ms=0.0, secondary_cd_ms=0.0, special_cost=4.0, on_ice=False)
    base.update(kw)
    return SimpleNamespace(**base)


def _creature(x, y, r=6.0):
    return SimpleNamespace(x=x, y=y, radius=r, loot=False, vx=0.0, vy=0.0)


def _snap(t, player, props=()):
    return SimpleNamespace(time_s=t, player=player, props=tuple(props))


def _act(lmb=True, rmb=False, taps=()):
    return SimpleNamespace(lmb=lmb, rmb=rmb, aim=None, move=(), taps=tuple(taps))


def _hold_ms(tac, targets, tgt, player_kw=None, threats=(), step_s=0.1):
    """ms frá því LMB fór niður þar til botinn sleppir (ákvörðun á step_s fresti)."""
    t = 0.0
    p = _pv(**(player_kw or {}))
    a = tac.adjust(_snap(t, p), tgt, targets, list(threats), _act())
    assert a.lmb is True
    while True:
        t += step_s
        a = tac.adjust(_snap(t, p), tgt, targets, list(threats), _act())
        if not a.lmb:
            return t * 1000.0
        assert t < 5.0


def test_bot_profiles_for_new_weapons():
    prof = policy.WEAPON_PROFILES
    assert set(prof) == set(WEAPONS)
    for wid in ("atgeir", "sax", "slongva", "stafur"):
        from solhvorf.sim import bot
        assert prof[wid] == bot.PROFILES[wid]
    bot_r = SimpleNamespace(weapon="rimmugygur")
    pr = prof["rimmugygur"]
    assert (pr["lo"], pr["hi"]) == (20.0, 28.0)
    two = [_creature(120, 100), _creature(100, 125)]
    one = [_creature(120, 100), _creature(220, 100)]
    assert _hold_ms(policy.WeaponTactics(bot_r), two, two[0]) >= pr["hold_ms"]
    assert _hold_ms(policy.WeaponTactics(bot_r), two, two[0]) < pr["hold_ms"] + 101
    assert pr["hold_ms"] == 520 and pr["hold_ms"] >= R["lmb"]["charge_ms"]
    held = _hold_ms(policy.WeaponTactics(bot_r), one, one[0])
    assert pr["tap_ms"] <= held < R["lmb"]["charge_ms"]
    # Skrið aðeins á svelli
    tac = policy.WeaponTactics(bot_r)
    far = _creature(180, 100)
    a = tac.adjust(_snap(0.0, _pv(primary_cd_ms=200.0)), far, [far], [], _act(lmb=False))
    assert a.rmb is False
    a = tac.adjust(_snap(0.0, _pv(primary_cd_ms=200.0, on_ice=True)), far, [far], [],
                   _act(lmb=False))
    assert a.rmb is True and a.aim == (far.x, far.y)
    # Bogi: 700 ms án veru innan 60 px; stutt skot ef vera er nær
    pb = prof["bogi"]
    assert (pb["lo"], pb["hi"]) == (120.0, 200.0)
    bot_b = SimpleNamespace(weapon="bogi", _moves=lambda d: ())
    distant = [_creature(260, 100)]
    assert _hold_ms(policy.WeaponTactics(bot_b), distant, distant[0], step_s=0.1) == \
        pytest.approx(pb["draw_ms"], abs=1)
    close = [_creature(140, 100)]
    assert _hold_ms(policy.WeaponTactics(bot_b), close, close[0]) <= 100.0 + 1e-6
    # helst framhjá logandi eldstæði: lína sem fer framhjá því er þekkt
    lit = SimpleNamespace(kind="brazier", lit=True, x=180.0, y=104.0)
    tb = policy.WeaponTactics(bot_b)
    assert tb.lit_brazier_on_line(_snap(0.0, _pv(), [lit]), 260.0, 100.0) is lit
    # Fótbítur: RMB þegar hætta verður virk innan 200 ms, ekki fyrr
    pf = prof["fotbitur"]
    assert pf["hi"] <= 24.0
    bot_f = SimpleNamespace(weapon="fotbitur")
    for t_left, want in ((0.25, False), (0.2, True), (0.05, True)):
        th = Threat(1, "circle", (100.0, 100.0, 20.0), t_left, 0.5, 1, False, "draugur", 0.0)
        a = policy.WeaponTactics(bot_f).adjust(_snap(0.0, _pv()), None, [], [th],
                                               _act(lmb=False, taps=("dash",)))
        assert a.rmb is want, t_left
        if want:
            assert "dash" not in a.taps
    soft = Threat(2, "circle", (100.0, 100.0, 20.0), 0.0, 0.5, 0, True, "skotta", 0.0)
    a = policy.WeaponTactics(bot_f).adjust(_snap(0.0, _pv()), None, [], [soft], _act(False))
    assert a.rmb is False


# ══ Viðbótin teiknar ekkert án virkra áhrifa ══════
def test_addon_draws_only_when_active():
    from solhvorf.addons.v28_vopn import WeaponsAddon
    world, p, w = setup(Fotbitur)
    run = SimpleNamespace(player=p)
    addon = WeaponsAddon(run)
    surf = pygame.Surface((640, 360))
    surf.fill((0, 0, 0))
    addon.draw_emissive(surf, (0, 0), 1.0)
    assert pygame.mask.from_threshold(surf, (0, 0, 0), (1, 1, 1, 255)).count() == 640 * 360
    p.iframes_ms = 0.0
    w.secondary(pressed=True, dt=FIXED_DT)
    addon.draw_emissive(surf, (int(p.pos.x) - 320, int(p.pos.y) - 180), 1.0)
    assert pygame.mask.from_threshold(surf, (0, 0, 0), (1, 1, 1, 255)).count() < 640 * 360
