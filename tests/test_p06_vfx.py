# tests/test_p06_vfx.py: P06 · Áhrifakerfi (POLISH.md U4)
import types

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons
from solhvorf.addons import vfx as vfx_mod
from solhvorf.addons.vfx import VfxAddon
from solhvorf.config import FIXED_DT, TILE, VIEW, WORLD


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def start_run(test_room=True, **kwargs):
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True, save_path=None, audio=False)
    kwargs.setdefault("seed", WORLD["fallback_seed"])
    game.stack.switch(RunState(game), addon_classes=[VfxAddon], test_room=test_room, **kwargs)
    run = game.stack.top
    return game, run, run.addons.get("vfx")


def handler(run, vfx, event):
    """Hlustandi viðbótarinnar á atburðinn (staðfestir að hann sé skráður á bus)."""
    fns = [f for f in run.bus.listeners(event) if getattr(f, "__self__", None) is vfx]
    assert len(fns) == 1, event
    return fns[0]


def fire(run, vfx, event, **data):
    handler(run, vfx, event)(**data)


def near(e, pos, tol=12):
    return abs(e.x - pos[0]) <= tol and abs(e.y - pos[1]) <= tol


def step(vfx, ms):
    n = int(ms / (FIXED_DT * 1000)) + 1
    for _ in range(n):
        vfx.update(FIXED_DT)


def surf_bytes(s):
    return pygame.image.tobytes(s, "RGB")


def draw_layers(run, vfx, base=(40, 36, 50)):
    over = pygame.Surface(VIEW)
    over.fill(base)
    emi = pygame.Surface(VIEW)
    emi.fill((0, 0, 0))
    cam = run.camera.offset(1.0)
    vfx.draw_over(over, cam, 1.0)
    vfx.draw_emissive(emi, cam, 1.0)
    return over, emi


# ── Uppgötvun og lífsferill ──────────────────────
def test_discovered_as_vfx():
    found = addons.discover()
    assert VfxAddon in found
    assert addons.addon_name(VfxAddon) == "vfx"
    assert vfx_mod.ADDON is VfxAddon


def test_listeners_removed_on_exit():
    game, run, vfx = start_run()
    assert isinstance(vfx, VfxAddon)
    events = ("damage_dealt", "enemy_killed", "weapon_swing", "dash_used", "flare_used",
              "brazier_changed", "pickup_taken", "barrel_opened", "chest_opened",
              "rune_taken", "room_cleared", "doors_locked", "projectile_hit_wall",
              "projectile_exploded", "player_hit", "player_revived", "boss_phase",
              "boss_defeated")
    for ev in events:
        handler(run, vfx, ev)
    run.exit()
    for ev in events:
        assert not [f for f in run.bus.listeners(ev) if getattr(f, "__self__", None) is vfx]
    assert len(vfx) == 0


# ── Hver atburður: rétt áhrif á réttum stað ──────
def _target(run, enemy_id="draugur", dx=30):
    pos = run.player.pos + Vector2(dx, 0)
    e = run.spawn_enemy(enemy_id, pos)
    run._flush_spawn_queue()
    return e


def test_hit_creates_sparks_ring_star_at_target():
    game, run, vfx = start_run()
    e = _target(run)
    fire(run, vfx, "damage_dealt", amount=12, crit=False, source=run.player,
         pos=Vector2(e.pos), target=e, melee=True)
    c = vfx.counts()
    assert c == {"sparks": 1, "ring": 1, "star": 1}
    assert all(near(x, e.pos) for x in vfx.active)
    # neistar þeytast frá Sunnu (til hægri)
    sparks = vfx.of_kind("sparks")[0]
    assert sum(dx for dx, *_ in sparks.data) > 0


def test_crit_bigger_than_normal_hit():
    game, run, vfx = start_run()
    e = _target(run)
    fire(run, vfx, "damage_dealt", amount=12, crit=False, source=run.player,
         pos=Vector2(e.pos), target=e, melee=True)
    normal = {k: list(vfx.of_kind(k)) for k in ("sparks", "ring", "star")}
    n_sparks = len(normal["sparks"][0].data)
    n_ring = normal["ring"][0].size
    n_star = normal["star"][0].size
    vfx.clear()
    fire(run, vfx, "damage_dealt", amount=24, crit=True, source=run.player,
         pos=Vector2(e.pos), target=e, melee=True)
    c = vfx.counts()
    assert c.get("rays") == 1                   # krossgeisli aðeins við crit
    assert len(vfx.of_kind("sparks")[0].data) > n_sparks
    assert vfx.of_kind("ring")[0].size > n_ring
    assert vfx.of_kind("star")[0].size > n_star


def test_death_by_style():
    game, run, vfx = start_run()
    p = Vector2(run.player.pos) + Vector2(20, 0)
    fire(run, vfx, "enemy_killed", enemy_id="draugur", elite=False, lit=True,
         had_loot=False, pos=p)
    hover = vfx.counts()
    assert hover == {"wisps": 1}
    vfx.clear()
    fire(run, vfx, "enemy_killed", enemy_id="utilegumadur", elite=False, lit=True,
         had_loot=False, pos=p)
    man = vfx.counts()
    assert man == {"smoke": 1, "shards": 1}
    assert set(hover) != set(man)
    vfx.clear()
    fire(run, vfx, "enemy_killed", enemy_id="skotta", elite=False, lit=True,
         had_loot=False, pos=p)
    assert vfx.counts() == {"wisps": 1}
    vfx.clear()
    fire(run, vfx, "enemy_killed", enemy_id="skuggabaldur", elite=False, lit=True,
         had_loot=False, pos=p)
    assert vfx.counts() == {"smoke": 1}
    assert vfx.of_kind("smoke")[0].color[0] == vfx_mod.SHADOW_SMOKE   # svartur reykur
    vfx.clear()
    fire(run, vfx, "enemy_killed", enemy_id="utilegumadur", elite=False, lit=True,
         had_loot=False, pos=p)
    plain_life = vfx.of_kind("smoke")[0].life
    plain_puffs = len(vfx.of_kind("smoke")[0].data)
    vfx.clear()
    fire(run, vfx, "enemy_killed", enemy_id="utilegumadur", elite=True, lit=True,
         had_loot=False, pos=p)
    c = vfx.counts()
    assert c.get("ring") == 1                   # Elite: hringur
    assert vfx.of_kind("smoke")[0].life > plain_life
    assert len(vfx.of_kind("smoke")[0].data) > plain_puffs
    assert all(near(x, p, 16) for x in vfx.active)


def test_swing_dash_flare():
    game, run, vfx = start_run()
    p = Vector2(run.player.pos)
    fire(run, vfx, "weapon_swing", pos=p, angle=0.0, hit=True)
    sw = vfx.of_kind("swing")
    assert len(sw) == 1
    assert sw[0].size == run.player.weapon.cfg["lmb"]["range"]
    vfx.clear()
    fire(run, vfx, "dash_used", cooldown_ms=900, pos=p)
    assert vfx.counts() == {"dust": 1} and near(vfx.active[0], p)
    vfx.clear()
    fire(run, vfx, "flare_used", pos=p, cooldown_ms=3000)
    c = vfx.counts()
    assert c == {"ring": 2, "rays": 1}
    from solhvorf.config import FLARE
    assert max(r.size for r in vfx.of_kind("ring")) == FLARE["radius"]
    assert vfx.of_kind("rays")[0].data == 8
    assert all(near(x, p) for x in vfx.active)


def test_dash_streaks_and_end_dust_walk_dust():
    game, run, vfx = start_run()
    player = run.player
    vfx.update(FIXED_DT)                         # staða Sunnu skráð
    player.state = "dash"
    player.pos = player.pos + Vector2(8, 0)
    vfx.update(FIXED_DT)
    assert vfx.counts().get("streak") == 1
    player.state = "move"
    player.moving = False
    vfx.update(FIXED_DT)
    assert vfx.counts().get("dust") == 1         # minna ský þar sem hún stoppar
    vfx.clear()
    player.moving = True
    for _ in range(4):
        player.pos = player.pos + Vector2(4, 0)
        vfx.update(FIXED_DT)
    assert vfx.counts().get("dust") == 1         # 16 px: eitt rykský (annað hvert skref)


def test_brazier_pickup_barrel_chest_rune():
    game, run, vfx = start_run()
    p = Vector2(run.player.pos) + Vector2(0, -30)
    fire(run, vfx, "brazier_changed", pos=p, lit=True)
    assert vfx.counts() == {"sparks": 1, "flame": 1}
    vfx.clear()
    fire(run, vfx, "brazier_changed", pos=p, lit=False)
    assert vfx.counts() == {"smoke": 1}
    vfx.clear()
    for kind, color in (("oil", vfx_mod.GOLD), ("silver", vfx_mod.WHITE),
                        ("heart", vfx_mod.RED)):
        fire(run, vfx, "pickup_taken", kind=kind, amount=1, pos=p)
        assert vfx.counts() == {"glint": 1, "rise": 1}
        assert vfx.of_kind("rise")[0].color == color
        assert 2 <= len(vfx.of_kind("rise")[0].data) <= 3
        vfx.clear()
    fire(run, vfx, "barrel_opened", pos=p)
    assert vfx.counts() == {"shards": 2, "dust": 1}
    vfx.clear()
    fire(run, vfx, "chest_opened", pos=p, silver=6, oil=20)
    assert vfx.counts() == {"lid": 1, "beam": 1, "shards": 1, "sparks": 1}
    assert all(near(x, p) for x in vfx.active)
    vfx.clear()
    fire(run, vfx, "rune_taken", rune_id="kaun")
    assert vfx.counts() == {"ring": 1, "converge": 1}
    from solhvorf.config import RARITY_COLORS
    want = pygame.Color(RARITY_COLORS["rare"])
    assert vfx.of_kind("converge")[0].color == (want.r, want.g, want.b)
    assert near(vfx.active[0], run.player.pos)


def test_room_cleared_and_doors_locked():
    game, run, vfx = start_run(test_room=False)
    room = next(r for r in run.floor.rooms if r.type == "combat")
    doors = [t for g in room.doors for t in g]
    assert doors
    fire(run, vfx, "room_cleared", index=room.index, seals=1)
    c = vfx.counts()
    assert c.get("ring") == 1 and c.get("sparks") == len(doors)
    ring = vfx.of_kind("ring")[0]
    assert near(ring, room.center_px(), 1)
    # neistar við dyr koma þegar bylgjan nær þeim
    assert any(s.delay > 0 for s in vfx.of_kind("sparks"))
    vfx.clear()
    fire(run, vfx, "doors_locked", index=room.index)
    assert vfx.counts() == {"dust": len(doors)}
    for e, (tx, ty) in zip(vfx.active, doors):
        assert near(e, ((tx + 0.5) * TILE, (ty + 0.5) * TILE), 1)


def test_projectiles_trail_wall_and_blast():
    game, run, vfx = start_run()
    p0 = Vector2(run.player.pos)
    proj = run.spawn_projectile(pos=p0, velocity=Vector2(200, 0), damage=5, owner="player",
                                radius=2, max_range=200, color="#8B90A3")
    proj.prev_pos = Vector2(p0)
    proj.pos = p0 + Vector2(5, 0)
    vfx.update(FIXED_DT)
    assert vfx.counts() == {"trail": 1}
    vfx.clear()
    wall = p0 + Vector2(40, 0)
    proj.alive = False
    proj.pos = Vector2(wall)
    fire(run, vfx, "projectile_hit_wall", pos=Vector2(wall))
    assert vfx.counts() == {"sparks": 1, "star": 1}
    assert all(near(x, wall) for x in vfx.active)
    vfx.clear()
    proj.owner = "enemy"                        # skot óvinar: ekkert
    fire(run, vfx, "projectile_hit_wall", pos=Vector2(wall))
    assert len(vfx) == 0
    fire(run, vfx, "projectile_exploded", pos=Vector2(wall), radius=24, light_ms=300)
    c = vfx.counts()
    assert c == {"ring": 1, "sparks": 1, "star": 1, "smoke": 1}
    assert vfx.of_kind("ring")[0].size == 24


def test_player_hit_revive_boss():
    game, run, vfx = start_run()
    fire(run, vfx, "player_hit", amount=1, source_id="draugur")
    assert vfx.counts() == {"sparks": 1, "ring": 1}
    assert vfx.of_kind("ring")[0].color == vfx_mod.DANGER_RED
    assert near(vfx.active[0], run.player.pos)
    vfx.clear()
    fire(run, vfx, "player_revived")
    assert vfx.counts() == {"ring": 2, "sparks": 1}
    assert vfx.of_kind("ring")[0].color == vfx_mod.GOLD
    vfx.clear()
    bpos = Vector2(run.player.pos) + Vector2(60, -20)
    run.boss = types.SimpleNamespace(pos=bpos, sprite="natttroll")
    fire(run, vfx, "boss_phase", boss_id="natttroll", phase=2)
    assert vfx.counts() == {"ring": 2}
    assert max(r.size for r in vfx.of_kind("ring")) == vfx_mod.PHASE_RING[1]
    assert all(near(r, bpos, 30) for r in vfx.active)
    vfx.clear()
    fire(run, vfx, "boss_defeated", boss_id="natttroll", no_hit=False, oil_left=10)
    c = vfx.counts()
    assert c.get("chain") == 1 and c.get("ring") == 1      # fyrsta sprengingin strax
    assert near(vfx.of_kind("ring")[0], bpos, 30)
    chain = vfx.of_kind("chain")[0]
    seen = set()
    for _ in range(int(vfx_mod.BOSS_DEATH_MS / (FIXED_DT * 1000)) + 3):
        vfx.update(FIXED_DT)
        if vfx.counts().get("chain"):
            seen.add(chain.data[0])             # fjöldi sprenginga hingað til
    assert len(seen) >= 4                       # sprengingar í röð, ekki allar í einu
    assert max(seen) == vfx_mod.BOSS_DEATH_BURSTS
    assert vfx.counts().get("chain", 0) == 0    # ... á um það bil 1 s
    run.boss = None


# ── Pool ─────────────────────────────────────────
def test_pool_never_exceeds_capacity_and_drains():
    game, run, vfx = start_run()
    e = _target(run)
    for i in range(1000):
        fire(run, vfx, "damage_dealt", amount=5, crit=i % 3 == 0, source=run.player,
             pos=Vector2(e.pos), target=e, melee=True)
        assert len(vfx) <= vfx.capacity == vfx_mod.VFX_POOL
        if i % 50 == 0:
            vfx.update(FIXED_DT)
    assert len(vfx) == vfx.capacity
    step(vfx, 3000)
    assert len(vfx) == 0
    assert len(vfx._free) == vfx.capacity        # ekkert tapast úr poolinu


# ── Teikning ─────────────────────────────────────
def test_no_effects_draws_nothing():
    game, run, vfx = start_run()
    over = pygame.Surface(VIEW)
    over.fill((40, 36, 50))
    emi = pygame.Surface(VIEW)
    ref_o, ref_e = surf_bytes(over), surf_bytes(emi)
    assert len(vfx) == 0
    vfx.draw_over(over, run.camera.offset(1.0), 1.0)
    vfx.draw_emissive(emi, run.camera.offset(1.0), 1.0)
    assert surf_bytes(over) == ref_o and surf_bytes(emi) == ref_e
    # ... og aftur eftir að áhrif hafa lifað og dáið
    fire(run, vfx, "chest_opened", pos=Vector2(run.player.pos), silver=5, oil=20)
    step(vfx, 3000)
    vfx.draw_over(over, run.camera.offset(1.0), 1.0)
    vfx.draw_emissive(emi, run.camera.offset(1.0), 1.0)
    assert surf_bytes(over) == ref_o and surf_bytes(emi) == ref_e


def test_effects_draw_something():
    game, run, vfx = start_run()
    e = _target(run)
    fire(run, vfx, "damage_dealt", amount=12, crit=True, source=run.player,
         pos=Vector2(e.pos), target=e, melee=True)
    fire(run, vfx, "enemy_killed", enemy_id="utilegumadur", elite=False, lit=True,
         had_loot=False, pos=Vector2(e.pos))
    step(vfx, 60)
    over, emi = draw_layers(run, vfx)
    base = pygame.Surface(VIEW)
    base.fill((40, 36, 50))
    assert surf_bytes(over) != surf_bytes(base)
    assert pygame.mask.from_threshold(emi, (0, 0, 0), (1, 1, 1, 255)).count() < VIEW[0] * VIEW[1]


def _sequence(run, vfx):
    e = _target(run)
    p = Vector2(run.player.pos)
    fire(run, vfx, "damage_dealt", amount=12, crit=False, source=run.player,
         pos=Vector2(e.pos), target=e, melee=True)
    fire(run, vfx, "weapon_swing", pos=p, angle=10.0, hit=True)
    fire(run, vfx, "enemy_killed", enemy_id="draugur", elite=False, lit=True,
         had_loot=False, pos=Vector2(e.pos))
    fire(run, vfx, "barrel_opened", pos=p + Vector2(-20, 10))
    fire(run, vfx, "flare_used", pos=p, cooldown_ms=3000)


def test_frozen_without_update_and_in_hit_stop():
    game, run, vfx = start_run()
    _sequence(run, vfx)
    step(vfx, 50)
    ages = [e.age for e in vfx.active]
    a1 = draw_layers(run, vfx)
    a2 = draw_layers(run, vfx)
    assert [surf_bytes(s) for s in a1] == [surf_bytes(s) for s in a2]
    run.hit_stop(1000)
    run.update(FIXED_DT)
    run.update(FIXED_DT)
    assert [e.age for e in vfx.active][:len(ages)] == ages


def test_repeatable_same_events_same_pixels():
    shots = []
    for _ in range(2):
        game, run, vfx = start_run()
        _sequence(run, vfx)
        step(vfx, 80)
        shots.append([surf_bytes(s) for s in draw_layers(run, vfx)])
    assert shots[0] == shots[1]


def test_cache_stable_no_new_surfaces_in_steady_state():
    game, run, vfx = start_run()
    for _ in range(2):
        _sequence(run, vfx)
        for _ in range(60):
            vfx.update(FIXED_DT)
            draw_layers(run, vfx)
    size = len(vfx._puffs)
    assert size > 0
    for _ in range(3):
        _sequence(run, vfx)
        for _ in range(60):
            vfx.update(FIXED_DT)
            draw_layers(run, vfx)
    assert len(vfx._puffs) == size


def test_does_not_use_run_rng():
    game, run, vfx = start_run()
    e = _target(run)
    state = run.rng.getstate()
    for i in range(100):
        fire(run, vfx, "damage_dealt", amount=5, crit=i % 2 == 0, source=run.player,
             pos=Vector2(e.pos), target=e, melee=True)
        fire(run, vfx, "enemy_killed", enemy_id="utilegumadur", elite=i % 5 == 0, lit=True,
             had_loot=False, pos=Vector2(e.pos))
        fire(run, vfx, "chest_opened", pos=Vector2(e.pos), silver=5, oil=20)
        vfx.update(FIXED_DT)
        draw_layers(run, vfx)
    assert run.rng.getstate() == state


def test_invisible_tile_not_drawn():
    game, run, vfx = start_run(test_room=False)
    assert run.visible
    p = run.player.pos
    ptile = (int(p.x // TILE), int(p.y // TILE))
    cam = run.camera.offset(1.0)
    hidden = None
    for ty in range(ptile[1] - 8, ptile[1] + 9):
        for tx in range(ptile[0] - 14, ptile[0] + 15):
            if (tx, ty) in run.visible:
                continue
            x, y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
            if 30 <= x - cam[0] <= VIEW[0] - 30 and 30 <= y - cam[1] <= VIEW[1] - 30:
                hidden = Vector2(x, y)
                break
        if hidden is not None:
            break
    assert hidden is not None
    fire(run, vfx, "projectile_exploded", pos=hidden, radius=10, light_ms=200)
    fire(run, vfx, "enemy_killed", enemy_id="utilegumadur", elite=True, lit=False,
         had_loot=False, pos=hidden)
    assert len(vfx) > 0
    step(vfx, 30)
    over, emi = draw_layers(run, vfx)
    base = pygame.Surface(VIEW)
    base.fill((40, 36, 50))
    assert surf_bytes(over) == surf_bytes(base)
    assert surf_bytes(emi) == surf_bytes(pygame.Surface(VIEW))
    # sami atburður á sýnilegu tile er teiknaður
    vfx.clear()
    fire(run, vfx, "projectile_exploded", pos=Vector2(p), radius=10, light_ms=200)
    step(vfx, 30)
    over, emi = draw_layers(run, vfx)
    assert surf_bytes(emi) != surf_bytes(pygame.Surface(VIEW))
