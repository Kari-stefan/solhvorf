"""Árekstrar (kafli 24; kafli 27): formpróf, DDA, skot, árásir, CollisionSystem og SpatialHash."""

import math

import pytest
from pygame.math import Vector2

from solhvorf.combat.collision import (Attack, CollisionSystem, SEPARATION_SPEED,
                                       circle_hit, circle_hits_wall, dist_point_segment,
                                       has_los, raycast_wall, ring_hit, sector_hit,
                                       segment_hit, swept_hit)
from solhvorf.config import FIXED_DT, PLAYER, TILE
from solhvorf.core.spatial import SpatialHash
from solhvorf.entities.actor import Actor
from solhvorf.entities.player import Player
from solhvorf.entities.projectile import Projectile
from solhvorf.world.floor import T_FLOOR, T_WALL, Floor

W, H = 30, 12
CY = 6 * TILE + TILE / 2            # miðja raðar 6


class Recorder:
    def __init__(self):
        self.events = []

    def emit(self, event, **data):
        self.events.append((event, data))

    def of(self, name):
        return [d for e, d in self.events if e == name]


def make_floor(wall_col=None):
    f = Floor(W, H)
    f.fill_rect(1, 1, W - 2, H - 2, T_FLOOR)
    if wall_col is not None:
        f.fill_rect(wall_col, 1, 1, H - 2, T_WALL)
    return f


def polar(deg, d):
    a = math.radians(deg)
    return (d * math.cos(a), d * math.sin(a))


# ── Hringur á móti tile-AABB ──────────────────────
def single_wall(tx=5, ty=5):
    return lambda x, y: (x, y) == (tx, ty)


def test_circle_vs_tile_side():
    is_wall = single_wall()         # tile (5, 5): x 80–96, y 80–96
    assert circle_hits_wall(is_wall, 96 + 4.9, 88, 5)
    assert circle_hits_wall(is_wall, 80 - 4.9, 88, 5)
    assert circle_hits_wall(is_wall, 88, 96 + 4.9, 5)
    assert not circle_hits_wall(is_wall, 96 + 5.1, 88, 5)


def test_circle_vs_tile_corner():
    is_wall = single_wall()
    assert circle_hits_wall(is_wall, 96 + 3, 96 + 3, 5)        # 4.24 < 5
    assert not circle_hits_wall(is_wall, 96 + 4, 96 + 4, 5)    # 5.66 > 5


def test_circle_vs_tile_touch_does_not_count():
    is_wall = single_wall()
    assert not circle_hits_wall(is_wall, 96 + 5, 88, 5)
    assert not circle_hits_wall(is_wall, 88, 80 - 5, 5)
    assert not circle_hits_wall(is_wall, 96 + 3, 96 + 4, 5)    # nákvæmlega 5 frá horninu


# ── Bogapróf ──────────────────────────────────────
def test_sector_110_point_target_54_hits_56_misses():
    o = (100, 100)
    for base in (0, 90, -135, 179):
        p54 = Vector2(o) + Vector2(polar(base + 54, 20))
        p56 = Vector2(o) + Vector2(polar(base + 56, 20))
        m54 = Vector2(o) + Vector2(polar(base - 54, 20))
        m56 = Vector2(o) + Vector2(polar(base - 56, 20))
        assert sector_hit(o, base, 110, 30, p54, 0)
        assert sector_hit(o, base, 110, 30, m54, 0)
        assert not sector_hit(o, base, 110, 30, p56, 0)
        assert not sector_hit(o, base, 110, 30, m56, 0)


def test_sector_out_of_range():
    assert not sector_hit((0, 0), 0, 110, 30, (31, 0), 0)
    assert sector_hit((0, 0), 0, 110, 30, (30, 0), 0)


def test_sector_radius_extends_range():
    # range + r = 36: 35 hittir með r = 6 en ekki 37
    assert sector_hit((0, 0), 0, 110, 30, (35, 0), 6)
    assert not sector_hit((0, 0), 0, 110, 30, (37, 0), 6)
    assert not sector_hit((0, 0), 0, 110, 30, (35, 0), 0)


def test_sector_radius_widens_arc():
    d, r = 20, 3
    extra = math.degrees(math.asin(r / d))          # 8.63°
    inside = 55 + extra - 0.2
    outside = 55 + extra + 0.2
    assert not sector_hit((0, 0), 0, 110, 30, polar(60, d), 0)
    assert sector_hit((0, 0), 0, 110, 30, polar(inside, d), r)
    assert not sector_hit((0, 0), 0, 110, 30, polar(outside, d), r)


def test_sector_target_at_origin_hits():
    assert sector_hit((5, 5), 0, 10, 1, (5, 5), 0)


# ── Önnur form ────────────────────────────────────
def test_dist_point_segment():
    assert dist_point_segment((5, 3), (0, 0), (10, 0)) == pytest.approx(3)
    assert dist_point_segment((-3, 4), (0, 0), (10, 0)) == pytest.approx(5)
    assert dist_point_segment((13, 4), (0, 0), (10, 0)) == pytest.approx(5)
    assert dist_point_segment((2, 2), (1, 1), (1, 1)) == pytest.approx(math.sqrt(2))


def test_circle_hit():
    assert circle_hit((0, 0), 10, (5, 0), 0)
    assert circle_hit((0, 0), 10, (10, 0), 0)          # á mörkum
    assert not circle_hit((0, 0), 10, (10.1, 0), 0)
    assert circle_hit((0, 0), 10, (14, 0), 4)
    assert not circle_hit((0, 0), 10, (14.1, 0), 4)


def test_segment_hit():
    assert segment_hit((0, 0), (100, 0), 8, (50, 3), 0)
    assert segment_hit((0, 0), (100, 0), 8, (50, 4), 0)    # á mörkum: width / 2
    assert not segment_hit((0, 0), (100, 0), 8, (50, 4.1), 0)
    assert segment_hit((0, 0), (100, 0), 8, (50, 9), 5)
    assert not segment_hit((0, 0), (100, 0), 8, (109.1, 0), 5)     # út fyrir endann
    assert segment_hit((0, 0), (100, 0), 8, (109, 0), 5)


def test_ring_hit():
    # gjörð: radíus 40, þykkt 10 → 35–45
    assert ring_hit((0, 0), 40, 10, (40, 0), 0)
    assert ring_hit((0, 0), 40, 10, (35, 0), 0)
    assert ring_hit((0, 0), 40, 10, (45, 0), 0)
    assert not ring_hit((0, 0), 40, 10, (34.9, 0), 0)
    assert not ring_hit((0, 0), 40, 10, (45.1, 0), 0)
    assert not ring_hit((0, 0), 40, 10, (0, 0), 0)          # miðjan er örugg
    assert ring_hit((0, 0), 40, 10, (30, 0), 5)


def test_swept_hit_formula():
    assert swept_hit((0, 0), (50, 0), 2, (25, 7), 5)
    assert not swept_hit((0, 0), (50, 0), 2, (25, 7.1), 5)


# ── DDA og sjónlína ───────────────────────────────
def test_raycast_and_los():
    f = make_floor(wall_col=10)
    is_wall = f.is_wall
    a = (5 * TILE, CY)
    b = (15 * TILE, CY)
    hit = raycast_wall(is_wall, a, b)
    assert hit is not None
    assert hit.x == pytest.approx(10 * TILE)
    assert hit.y == pytest.approx(CY)
    assert not has_los(is_wall, a, b)
    # Bein lína á gólfi
    assert raycast_wall(is_wall, (2 * TILE, 3 * TILE), (9 * TILE, 8 * TILE)) is None
    assert has_los(is_wall, (2 * TILE, 3 * TILE), (9 * TILE, 8 * TILE))
    assert has_los(is_wall, (12 * TILE, 2 * TILE), (12 * TILE, 10 * TILE))


def test_raycast_diagonal_and_negative():
    f = make_floor(wall_col=10)
    hit = raycast_wall(f.is_wall, (14 * TILE, 2 * TILE + 3), (6 * TILE, 9 * TILE))
    assert hit is not None
    assert hit.x == pytest.approx(11 * TILE)


# ── Skot á móti veggjum ───────────────────────────
def spawn(pos, vel, owner="player", damage=9, radius=2, max_range=1000, pierce=1, **kw):
    p = Projectile()
    p.reset(pos, vel, damage, owner, radius, max_range, pierce=pierce, **kw)
    return p


@pytest.mark.parametrize("speed", [280, 2000])
def test_projectile_does_not_pass_16px_wall(speed):
    f = make_floor(wall_col=10)
    bus = Recorder()
    cs = CollisionSystem(f, bus)
    cs.rebuild([])
    p = spawn((5 * TILE, CY), (speed, 0))
    for _ in range(600):
        cs.step_projectiles([p], [], None, FIXED_DT)
        assert p.pos.x <= 10 * TILE + 1e-6
        if not p.alive:
            break
    assert not p.alive
    assert p.pos.x == pytest.approx(10 * TILE)
    walls = bus.of("projectile_hit_wall")
    assert len(walls) == 1
    assert walls[0]["pos"].x == pytest.approx(10 * TILE)


def test_projectile_expires_at_max_range():
    f = make_floor()
    cs = CollisionSystem(f, Recorder())
    cs.rebuild([])
    p = spawn((3 * TILE, CY), (280, 0), max_range=100)
    start = Vector2(p.pos)
    for _ in range(200):
        cs.step_projectiles([p], [], None, FIXED_DT)
        if not p.alive:
            break
    assert not p.alive
    assert (p.pos - start).length() == pytest.approx(100)
    assert p.traveled == pytest.approx(100)


# ── Skot Sunnu á móti óvinum ──────────────────────
def dummy(x, hp=100, radius=6, floor=None, **attrs):
    a = Actor((x, CY), radius=radius, max_hp=hp, floor=floor)
    for k, v in attrs.items():
        setattr(a, k, v)
    return a


def run_shot(cs, p, enemies, player=None, steps=300):
    for _ in range(steps):
        cs.rebuild(enemies)
        cs.step_projectiles([p], enemies, player, FIXED_DT)
        if not p.alive:
            break


def test_player_shot_swept_hits_enemy_even_when_jumping_over():
    f = make_floor()
    bus = Recorder()
    cs = CollisionSystem(f, bus)
    e = dummy(100)
    cs.rebuild([e])
    p = spawn((80, CY), (3000, 0), damage=9)        # 50 px í einu skrefi: 80 → 130
    cs.step_projectiles([p], [e], None, FIXED_DT)
    assert e.hp == 91
    assert not p.alive
    dealt = bus.of("damage_dealt")
    assert len(dealt) == 1 and dealt[0]["amount"] == 9 and dealt[0]["crit"] is False


def test_pierce_one_stops_at_first_enemy():
    f = make_floor()
    cs = CollisionSystem(f, Recorder())
    es = [dummy(100), dummy(130), dummy(160)]
    p = spawn((40, CY), (260, 0), damage=20, pierce=1)
    run_shot(cs, p, es)
    assert [e.hp for e in es] == [80, 100, 100]
    assert not p.alive
    assert p.pos.x < 130


def test_pierce_99_hits_three_once_each():
    f = make_floor()
    bus = Recorder()
    cs = CollisionSystem(f, bus)
    es = [dummy(100), dummy(130), dummy(160)]
    p = spawn((40, CY), (260, 0), damage=20, pierce=99, max_range=220)
    run_shot(cs, p, es)
    assert [e.hp for e in es] == [80, 80, 80]
    assert len(bus.of("damage_dealt")) == 3


def test_pierce_order_within_one_step():
    # Öll þrjú á sama skrefi: pierce=2 hittir tvo næstu, ekki þann fjarlægasta.
    f = make_floor()
    cs = CollisionSystem(f, Recorder())
    es = [dummy(160), dummy(100), dummy(130)]
    cs.rebuild(es)
    p = spawn((90, CY), (6000, 0), damage=10, pierce=2)
    cs.step_projectiles([p], es, None, FIXED_DT)
    assert [e.hp for e in es] == [100, 90, 90]
    assert not p.alive


def test_player_shot_wall_protects_enemy_behind():
    f = make_floor(wall_col=10)
    cs = CollisionSystem(f, Recorder())
    e = dummy(11 * TILE + 8)
    p = spawn((5 * TILE, CY), (2000, 0), pierce=99)
    run_shot(cs, p, [e])
    assert e.hp == 100


# ── Árásarform óvina á móti Sunnu ─────────────────
def make_player(x=12 * TILE, floor=None, bus=None):
    floor = floor or make_floor()
    return Player(Vector2(x, CY), floor, bus=bus), floor


def test_attack_telegraph_then_hits_once():
    bus = Recorder()
    player, f = make_player(bus=bus)
    cs = CollisionSystem(f, bus)
    atk = cs.add_attack(Attack("circle", 1, 300, 200, source_id="test",
                               center=player.pos, radius=30))
    hp = player.hp
    telegraph_steps = 0
    while atk.phase == "telegraph":
        cs.update_attacks(FIXED_DT, player)
        if atk.phase == "telegraph":
            telegraph_steps += 1
            assert player.hp == hp
            assert not atk.hits(player.pos, player.radius)
    assert telegraph_steps == 17                # 300 ms → virkt á 18. skrefi
    assert player.hp == hp - 1                  # fyrsti virki rammi
    assert atk.resolved
    while atk in cs.attacks:
        player.pos = Vector2(atk.center)        # stendur í forminu allan tímann
        cs.update_attacks(FIXED_DT, player)
    assert player.hp == hp - 1
    assert len(bus.of("player_hit")) == 1
    assert bus.of("player_hit")[0]["source_id"] == "test"
    assert bus.of("iframe_dodge") == []
    assert cs.attacks == []


def test_attack_in_iframes_dodges_once():
    bus = Recorder()
    player, f = make_player(bus=bus)
    player.iframes_ms = 5000.0
    cs = CollisionSystem(f, bus)
    atk = cs.add_attack(Attack("sector", 2, 250, 300, source_id="draugur",
                               origin=player.pos + Vector2(-10, 0), direction_deg=0,
                               arc_deg=90, range_px=30))
    hp = player.hp
    for _ in range(60):
        cs.update_attacks(FIXED_DT, player)
    assert player.hp == hp
    dodges = bus.of("iframe_dodge")
    assert dodges == [{"source_id": "draugur"}]
    assert bus.of("player_hit") == []
    assert atk.dodged and atk.resolved
    assert cs.attacks == []


def test_attack_misses_when_outside_shape():
    bus = Recorder()
    player, f = make_player(bus=bus)
    cs = CollisionSystem(f, bus)
    cs.add_attack(Attack("ring", 1, 250, 200, center=player.pos, radius=40, thickness=8))
    cs.add_attack(Attack("segment", 1, 250, 200, p0=player.pos + Vector2(0, 20),
                         p1=player.pos + Vector2(100, 20), width=6))
    hp = player.hp
    for _ in range(60):
        cs.update_attacks(FIXED_DT, player)
    assert player.hp == hp
    assert cs.attacks == []


def test_attack_params_can_change_during_telegraph():
    player, f = make_player()
    cs = CollisionSystem(f)
    atk = cs.add_attack(Attack("segment", 1, 300, 100, p0=(0, 0), p1=(0, 0), width=6))
    while atk.phase == "telegraph":
        atk.p1 = Vector2(player.pos)            # miðunarlína fylgir Sunnu
        cs.update_attacks(FIXED_DT, player)
    assert player.hp == PLAYER["max_hp"] - 1


# ── Skot óvina á móti Sunnu ───────────────────────
def test_enemy_projectile_hits_player():
    bus = Recorder()
    player, f = make_player(bus=bus)
    cs = CollisionSystem(f, bus)
    p = spawn(player.pos + Vector2(-60, 0), (280, 0), owner="enemy", damage=1, radius=3,
              source_id="utilegumadur")
    hp = player.hp
    run_shot(cs, p, [], player)
    assert player.hp == hp - 1
    assert not p.alive
    assert bus.of("player_hit")[0]["source_id"] == "utilegumadur"


def test_enemy_projectile_in_iframes_dodges_once_and_continues():
    bus = Recorder()
    player, f = make_player(bus=bus)
    player.iframes_ms = 5000.0
    cs = CollisionSystem(f, bus)
    p = spawn(player.pos + Vector2(-60, 0), (280, 0), owner="enemy", damage=1, radius=3,
              max_range=200, source_id="utilegumadur")
    hp = player.hp
    for _ in range(30):
        cs.step_projectiles([p], [], player, FIXED_DT)
    assert player.hp == hp
    assert bus.of("iframe_dodge") == [{"source_id": "utilegumadur"}]
    assert p.alive and p.pos.x > player.pos.x + 20


# ── Óvinir ýtast í sundur ─────────────────────────
def test_separate_pushes_apart_at_most_60_px_s():
    f = make_floor()
    cs = CollisionSystem(f)
    a = Actor((100, CY), radius=6, floor=f)
    b = Actor((104, CY), radius=6, floor=f)
    a0, b0 = Vector2(a.pos), Vector2(b.pos)
    cs.rebuild([a, b])
    cs.separate([a, b], FIXED_DT)
    lim = SEPARATION_SPEED * FIXED_DT + 1e-6
    assert a.pos.x < a0.x and b.pos.x > b0.x
    assert (a.pos - a0).length() <= lim
    assert (b.pos - b0).length() <= lim
    d = (b.pos - a.pos).length()
    for _ in range(120):
        cs.rebuild([a, b])
        cs.separate([a, b], FIXED_DT)
    assert (b.pos - a.pos).length() > d
    assert (b.pos - a.pos).length() == pytest.approx(12, abs=0.1)


def test_separate_no_damage_and_not_overlapping_untouched():
    f = make_floor()
    cs = CollisionSystem(f)
    a = Actor((100, CY), radius=6, max_hp=5, floor=f)
    b = Actor((140, CY), radius=6, max_hp=5, floor=f)
    cs.rebuild([a, b])
    cs.separate([a, b], FIXED_DT)
    assert a.pos == Vector2(100, CY) and b.pos == Vector2(140, CY)
    assert a.hp == 5 and b.hp == 5


# ── deal_damage ───────────────────────────────────
def test_deal_damage_modifiers():
    bus = Recorder()
    cs = CollisionSystem(make_floor(), bus)
    plain = dummy(100)
    dark = dummy(100, dark_halved=True)
    vuln = dummy(100, vulnerable_mult=2.0)
    assert cs.deal_damage(plain, 12) == 12
    assert cs.deal_damage(dark, 12) == 6
    assert cs.deal_damage(vuln, 12) == 24
    assert cs.deal_damage(plain, 12, bonus=0.2, crit=True, source="atgeir") == 29
    assert [plain.hp, dark.hp, vuln.hp] == [100 - 12 - 29, 94, 76]
    dealt = bus.of("damage_dealt")
    assert [d["amount"] for d in dealt] == [12, 6, 24, 29]
    assert dealt[-1]["crit"] is True and dealt[-1]["source"] == "atgeir"


def test_deal_damage_dead_actor_takes_nothing():
    bus = Recorder()
    cs = CollisionSystem(make_floor(), bus)
    e = dummy(100, hp=5)
    assert cs.deal_damage(e, 12) == 12
    assert e.dead and e.hp == 0
    bus.events.clear()
    assert cs.deal_damage(e, 12) == 0
    assert bus.of("damage_dealt") == []


def test_deal_damage_knockback():
    f = make_floor()
    cs = CollisionSystem(f)
    e = dummy(100, floor=f)
    cs.deal_damage(e, 1, knockback=Vector2(10, 0))
    for _ in range(10):
        e.update(FIXED_DT)
    assert e.pos.x == pytest.approx(110)


def test_melee_uses_sector():
    f = make_floor()
    cs = CollisionSystem(f)
    near = dummy(100 + 20)
    behind = dummy(100 - 20)
    far = dummy(100 + 60)
    cs.rebuild([near, behind, far])
    hit = cs.melee((100, CY), 0, 110, 30)
    assert hit == [near]


# ── SpatialHash ───────────────────────────────────
def test_spatial_hash_query():
    h = SpatialHash()
    assert h.cell == 32
    a, b = object(), object()
    h.insert(a, 40, 40, 6)          # reitur (1, 1)
    h.insert(b, 500, 500, 6)
    assert h.query(33, 33, 60, 60) == [a]
    assert h.query(0, 0, 31, 31) == []          # fjarlægir reitir
    assert h.query_circle(40, 40, 4) == [a]
    assert b not in h.query(0, 0, 200, 200)


def test_spatial_hash_object_in_several_cells_returned_once():
    h = SpatialHash()
    a = object()
    h.insert(a, 32, 32, 10)         # snertir reiti (0,0), (1,0), (0,1), (1,1)
    for cell in ((0, 0), (1, 0), (0, 1), (1, 1)):
        x, y = cell[0] * 32 + 5, cell[1] * 32 + 5
        assert h.query(x, y, x + 1, y + 1) == [a]
    assert h.query(0, 0, 63, 63) == [a]
    h.clear()
    assert h.query(0, 0, 63, 63) == []


def test_separate_tie_same_position_uses_list_order():
    """Tveir óvinir á sama stað: niðurstaðan ræðst af röð í listanum, ekki id()."""
    results = []
    for create_reversed in (False, True):
        f = make_floor()
        cs = CollisionSystem(f)
        if create_reversed:
            b = Actor((100, CY), radius=6, floor=f)
            a = Actor((100, CY), radius=6, floor=f)
        else:
            a = Actor((100, CY), radius=6, floor=f)
            b = Actor((100, CY), radius=6, floor=f)
        for _ in range(10):
            cs.rebuild([a, b])
            cs.separate([a, b], FIXED_DT)
        results.append((tuple(a.pos), tuple(b.pos)))
    assert results[0] == results[1]
    assert results[0][0][0] > results[0][1][0]


# ── Útlit viðvarana (mynd 12): heil útlína og kjarni sem vex ──
def _count_color(surf, color):
    w, h = surf.get_size()
    return sum(1 for y in range(h) for x in range(w)
               if tuple(surf.get_at((x, y)))[:3] == tuple(color)[:3])


@pytest.mark.parametrize("shape,params", [
    ("circle", dict(center=(40, 40), radius=30)),
    ("sector", dict(origin=(10, 40), direction_deg=0, arc_deg=90, range_px=60)),
    ("segment", dict(p0=(5, 40), p1=(75, 40), width=20)),
    ("ring", dict(center=(40, 40), radius=24, thickness=12)),
])
def test_telegraph_outline_always_and_core_grows(shape, params):
    import pygame
    from solhvorf.combat.collision import TELEGRAPH_CORE_DIM
    from solhvorf.config import COLORS
    danger = pygame.Color(COLORS["danger"])
    core = tuple(int(c * TELEGRAPH_CORE_DIM) for c in danger[:3])
    atk = Attack(shape, 1, 600, 100, source_id="test", **params)
    surf = pygame.Surface((80, 80))
    outline_counts, core_counts = [], []
    while atk.phase == "telegraph":
        surf.fill((0, 0, 0))
        atk.draw_emissive(surf, (0, 0))
        outline_counts.append(_count_color(surf, danger))
        core_counts.append(_count_color(surf, core))
        atk.update(FIXED_DT)
    # Útlínan sést í hverjum ramma telegraph (blikkar ekki).
    assert min(outline_counts) > 0
    assert max(outline_counts) - min(outline_counts) <= max(outline_counts) * 0.2
    # Kjarninn vex: enginn í byrjun, stærri seint en snemma.
    assert core_counts[0] == 0
    n = len(core_counts)
    assert core_counts[n * 3 // 4] > core_counts[n // 4] > 0
    # Virkt: allt formið fyllt í fullum lit, enginn dimmur kjarni.
    surf.fill((0, 0, 0))
    atk.draw_emissive(surf, (0, 0))
    assert _count_color(surf, danger) > max(outline_counts)
    assert _count_color(surf, core) == 0
