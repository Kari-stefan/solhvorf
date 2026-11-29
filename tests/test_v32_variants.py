# tests/test_v32_variants.py: V32 · afbrigði sérherbergja (Blótsteinn, Álagablettur,
# leyniherbergi), á hreinum föllum og á alvöru hæð (RunState).
import math

import pytest
from pygame.math import Vector2

from solhvorf import content
from solhvorf.config import FIXED_DT, TILE
from solhvorf.world import templates as T
from solhvorf.world import variants as wv
from solhvorf.world.floor import T_WALL
from solhvorf.world.generator import FloorGenerator

content.ensure_loaded()

FREQ_SEEDS = range(1, 2001)
TOLERANCE = 0.05


def _cfg(vid):
    return wv.config()[vid]


@pytest.fixture(scope="module")
def sample():
    out = []
    for s in FREQ_SEEDS:
        n = s % 3 + 1
        floor = FloorGenerator().generate(s, n)
        T.apply(floor, s, n)
        base = [row[:] for row in floor.tiles]
        got = wv.apply(floor, s, n)
        out.append((s, n, base, floor, got))
    return out


@pytest.mark.parametrize("vid", wv.VARIANT_IDS)
def test_variant_frequency_2000_seeds(sample, vid):
    share = sum(1 for *_, got in sample if vid in got) / len(sample)
    assert abs(share - float(_cfg(vid)["chance"])) <= TOLERANCE, share


def test_variants_keep_room_types(sample):
    for s, n, base, floor, got in sample[:300]:
        ref = FloorGenerator().generate(s, n)
        assert [r.type for r in floor.rooms] == [r.type for r in ref.rooms]
        assert len(floor.rooms) == 10
        if "blotsteinn" in got:
            assert got["blotsteinn"].type == "chest"
        if "alagablettur" in got:
            assert got["alagablettur"].type == "combat"


def test_secret_never_in_a_room(sample):
    found = 0
    for s, n, base, floor, got in sample:
        for secret in wv.secrets_of(floor):
            found += 1
            x, y, w, h = secret.rect
            assert (w, h) == tuple(_cfg("leyniherbergi")["size"])
            for room in floor.rooms:
                # innra gólfið og veggurinn í kring snerta ekkert herbergi
                for tx in range(x - 1, x + w + 1):
                    for ty in range(y - 1, y + h + 1):
                        assert not room.contains_tile(tx, ty), (s, n, secret, room)
            # hringurinn er fast berg; gólf 2 tiles frá er aðeins á hlið opsins
            ring = [(tx, ty) for ty in range(y - 1, y + h + 1) for tx in range(x - 1, x + w + 1)
                    if not secret.contains_tile(tx, ty)]
            assert all(floor.tiles[ty][tx] == T_WALL for tx, ty in ring)
            opens = [(tx, ty) for ty in range(y - 2, y + h + 2) for tx in range(x - 2, x + w + 2)
                     if floor.tiles[ty][tx] != T_WALL and not secret.contains_tile(tx, ty)]
            ox, oy = secret.outside
            wx, wy = secret.wall
            if wx == ox:
                assert all(ty == oy for _, ty in opens), (s, n, opens)
            else:
                assert all(tx == ox for tx, _ in opens), (s, n, opens)
            assert secret.outside in opens
            wx, wy = secret.wall
            assert floor.tiles[wy][wx] == T_WALL
            out_room = next((r for r in floor.rooms if r.contains_tile(*secret.outside)), None)
            assert out_room is None or out_room.type not in wv.LOCKED_TYPES
    assert found > 500


def test_secret_tiles_only_change_outside_rooms(sample):
    for s, n, base, floor, got in sample:
        allowed = set()
        for secret in wv.secrets_of(floor):
            allowed.update(secret.tiles)
            allowed.add(secret.wall)
        for ty in range(floor.h):
            for tx in range(floor.w):
                if floor.tiles[ty][tx] != base[ty][tx]:
                    assert (tx, ty) in allowed, (s, n, (tx, ty))
                    assert not any(r.contains_tile(tx, ty) for r in floor.rooms)


def test_closed_variants_never_come(sample):
    for s, n, *_ in sample[:200]:
        floor = FloorGenerator().generate(s, n)
        assert wv.apply(floor, s, n, open_ids=()) == {}
        assert all(r.variant is None for r in floor.rooms) and not floor.secrets


def test_same_seed_same_variants():
    for s in (4, 40, 400):
        a, b = FloorGenerator().generate(s, 2), FloorGenerator().generate(s, 2)
        ga, gb = wv.apply(a, s, 2), wv.apply(b, s, 2)
        assert sorted(ga) == sorted(gb)
        assert [r.variant for r in a.rooms] == [r.variant for r in b.rooms]
        assert [x.rect for x in a.secrets] == [x.rect for x in b.secrets]


def test_unlocks_registered():
    reg = content.REGISTRY
    assert reg.unlocks[("variant", "blotsteinn")] == "fylgja5"
    assert reg.unlocks[("variant", "alagablettur")] == "weather"
    assert reg.unlocks[("variant", "leyniherbergi")] == "flares10"


# ── Á alvöru hæð ───────────────────────────────────
@pytest.fixture
def game():
    from solhvorf.game import Game
    return Game(headless=True)


def _forced(game, force, biome=1, seeds=range(1, 60), want=None):
    from solhvorf.scenes.base import new_run
    for s in seeds:
        run = new_run(game, biome=biome, seed=s)
        run.layout_force = force
        run.load_floor()
        if want is None or want(run):
            return run
    raise AssertionError("engin hæð fannst")


def _addon(run, name):
    return next(a for a in run.addons.addons if type(a).__module__.endswith(name))


def _props(run, cls):
    return [p for p in run.props if isinstance(p, cls) and p.alive]


# Blótsteinn
def _altar_run(game):
    from solhvorf.entities.props import Altar
    from solhvorf.scenes.base import protect
    run = _forced(game, {"variants": {"blotsteinn": True}})
    protect(run, oil=100)
    return run, _props(run, Altar)[0]


def test_altar_replaces_chest(game):
    from solhvorf.entities.props import Chest, Npc, RuneStone
    run, altar = _altar_run(game)
    room = next(r for r in run.floor.rooms if r.type == "chest")
    assert room.variant == "blotsteinn"
    assert not _props(run, Chest)
    assert len(_props(run, RuneStone)) == 1 and len(_props(run, Npc)) == 1
    assert run.floor.tile_at(altar.pos) == room.center_tile()
    assert altar.prompt_key == "v32_altar"
    assert _addon(run, ".haunts").haug is None         # enginn haugur við blótstein


@pytest.mark.parametrize("option", ("hp", "oil", "silver"))
def test_altar_each_sacrifice_once(game, option):
    from solhvorf.states import altar as A
    run, altar = _altar_run(game)
    cfg = _cfg("blotsteinn")
    p = run.player
    run.ctx.silver = 100
    p.hp = p.max_hp = 6
    oil0 = p.lantern.oil
    out = A.sacrifice(run, altar, option)
    assert out is not None and altar.used and altar.prompt_key is None
    if option == "hp":
        assert p.hp == 6 - int(cfg["hp_cost"])
    elif option == "oil":
        assert math.isclose(p.lantern.oil, oil0 - float(cfg["oil_cost"]))
        assert out["page"] is not None
    else:
        assert run.ctx.silver == 100 - int(cfg["silver_cost"])
        assert p.max_hp == 6 + int(cfg["max_hp_gain"])
    for other in A.OPTIONS[:3]:                     # aðeins ein fórn
        assert not A.can_sacrifice(run, altar, other)
        assert A.sacrifice(run, altar, other) is None


def test_altar_limits(game):
    from solhvorf.states import altar as A
    run, altar = _altar_run(game)
    cfg = _cfg("blotsteinn")
    p = run.player
    p.hp = int(cfg["hp_min"]) - 1
    assert not A.can_sacrifice(run, altar, "hp")
    p.hp = int(cfg["hp_min"])
    assert A.can_sacrifice(run, altar, "hp")
    run.ctx.silver = int(cfg["silver_cost"]) - 1
    assert not A.can_sacrifice(run, altar, "silver")
    run.ctx.silver = int(cfg["silver_cost"])
    p.max_hp = int(cfg["max_hp_cap"])
    assert not A.can_sacrifice(run, altar, "silver")
    p.max_hp = int(cfg["max_hp_cap"]) - 1
    A.sacrifice(run, altar, "silver")
    assert p.max_hp == int(cfg["max_hp_cap"])           # mest 10
    p.lantern.oil = float(cfg["oil_cost"]) - 1
    assert not A.can_sacrifice(run, altar, "oil")


def test_altar_state_hp_opens_rune_choice(game):
    from solhvorf.states.altar import AltarState
    from solhvorf.states.rune_choice import RuneChoiceState
    run, altar = _altar_run(game)
    run.player.hp = 6
    altar.interact(run.player)
    assert isinstance(game.stack.top, AltarState)
    game.stack.top.choose(0)
    assert isinstance(game.stack.top, RuneChoiceState)
    assert len(game.stack.top.offer) == int(_cfg("blotsteinn")["rune_offer"])
    assert altar.used


def test_altar_leave_keeps_altar(game):
    from solhvorf.states.altar import OPTIONS, AltarState
    run, altar = _altar_run(game)
    altar.interact(run.player)
    game.stack.top.choose(OPTIONS.index("leave"))
    assert game.stack.top is run and not altar.used
    assert AltarState is not None


def test_sacrifice_is_not_a_hit(game):
    from solhvorf.states import altar as A
    run, altar = _altar_run(game)
    p = run.player
    p.hp = 6
    p.iframes_ms = 0.0
    hits = []
    game.events.subscribe("player_hit", lambda **d: hits.append(d), owner=hits)
    staves = _addon(run, ".staves")
    staves.take("rosahringur")
    staves._in_fight = True
    staves._ring_left = 1
    ring0 = staves.ring_count
    lost0 = game.save_data["stats"]["hearts_lost"]
    A.sacrifice(run, altar, "hp")
    for _ in range(3):
        game.step_frame(FIXED_DT, [])
    assert hits == []
    assert p.iframes_ms == 0.0
    assert game.save_data["stats"]["hearts_lost"] == lost0
    assert staves.ring_count == ring0 and p.hp == 4


# Álagablettur
def _curse_run(game, curse):
    from solhvorf.addons.v32_herbergi import CurseMark
    from solhvorf.scenes.base import protect, put_player
    run = _forced(game, {"variants": {"alagablettur": True}},
                  want=lambda r: any(isinstance(p, CurseMark) for p in r.props))
    protect(run, oil=100)
    addon = _addon(run, ".v32_herbergi")
    addon.curse = curse
    mark = addon.mark
    room = mark.room
    assert room.variant == "alagablettur" and room.type == "combat"
    room.state = "cleared"
    put_player(run, Vector2(mark.pos) + Vector2(0, 0))
    return run, addon, mark, room


def _kill_all(run):
    for e in list(run.director.enemies):
        e.alive = False


def _finish(game, run, kill=True, max_steps=4000):
    for _ in range(max_steps):
        if kill:
            _kill_all(run)
        game.step_frame(FIXED_DT, [])
        if not run.director.active:
            return True
    return False


def _gates_closed(run, room):
    return [g.closed for g in run.room_gates.get(room.index, ())]


@pytest.mark.parametrize("curse", ("myrkur", "tvofalt", "timi"))
def test_curse_fight_state_and_doors(game, curse):
    run, addon, mark, room = _curse_run(game, curse)
    spawned = []
    real = run.spawn_pickup

    def spy(kind, pos, amount):
        spawned.append((kind, amount))
        return real(kind, pos, amount)

    run.spawn_pickup = spy
    cleared = []
    game.events.subscribe("room_cleared", lambda **d: cleared.append(d), owner=cleared)
    seals = run.ctx.seals
    assert mark.prompt_key == "v32_curse"
    mark.interact(run.player)
    assert room.state == "cursed" and run.director.active and run.director.room is room
    assert all(_gates_closed(run, room)) and _gates_closed(run, room)
    if curse == "tvofalt":
        assert run.director.waves == []
    assert _finish(game, run)
    game.step_frame(FIXED_DT, [])
    assert room.state == "cleared"
    assert not any(_gates_closed(run, room))
    assert cleared and cleared[-1].get("cursed") is True and cleared[-1]["seal"] is False
    assert run.ctx.seals == seals
    cfg = _cfg("alagablettur")
    assert ("heart", int(cfg["reward_heart"])) in spawned
    silver = [a for k, a in spawned if k == "silver"]
    lo, hi = cfg["reward_silver"]
    assert len(silver) == 1 and lo <= silver[0] <= hi
    assert mark.prompt_key is None                      # aðeins einu sinni


def test_curse_dark_dims_and_snuffs(game):
    run, addon, mark, room = _curse_run(game, "myrkur")
    floor = run.floor
    braziers = [b for b in run.braziers if room.contains_tile(*floor.tile_at(b.pos))]
    for b in braziers:
        b.ignite()
    base = run.player.lantern.light_mult
    mark.interact(run.player)
    assert math.isclose(run.player.lantern.light_mult,
                        base * float(_cfg("alagablettur")["dark_light_mult"]))
    assert braziers and not any(b.lit for b in braziers)
    _finish(game, run)
    game.step_frame(FIXED_DT, [])
    assert math.isclose(run.player.lantern.light_mult, base)


def test_curse_double_budget(game):
    run, addon, mark, room = _curse_run(game, "tvofalt")
    addon.budget = 6
    mark.interact(run.player)
    assert run.director.budget == round(6 * float(_cfg("alagablettur")["double_budget_mult"]))
    assert run.director.waves == []


def test_curse_sendings_warned_and_capped(game):
    cfg = _cfg("alagablettur")
    run, addon, mark, room = _curse_run(game, "timi")
    mark.interact(run.player)
    director = run.director
    eid = cfg["timed_enemy"]
    # Allar venjulegu verurnar eru komnar (engin bið)
    for _ in range(200):
        game.step_frame(FIXED_DT, [])
        if not director.pending and not director.waves:
            break
    addon.curse_ms = float(cfg["timed_ms"])
    seen_warn = []
    peak = 0
    for _ in range(int(30.0 / FIXED_DT)):
        before = {id(p) for p in director.pending}
        game.step_frame(FIXED_DT, [])
        for p in director.pending:
            if id(p) not in before and p[0] == eid:
                seen_warn.append(p[2])
        alive = [e for e in director.enemies if e.alive and not e.dead and e.enemy_id == eid]
        pend = [p for p in director.pending if p[0] == eid]
        peak = max(peak, len(alive) + len(pend))
        assert all(getattr(e, "extra", False) for e in alive)
        assert len([e for e in director.enemies if e.alive and not e.dead]) <= 14
        # haltu einni venjulegri veru á lífi svo Sendingar haldi áfram að koma
        if not any(e.alive and not e.dead and e.enemy_id != eid for e in director.enemies):
            break
    assert seen_warn, "engin Sending kom"
    # 800 ms viðvörun: nýjar færslur hafa (næstum) fullan tíma þegar þær sjást fyrst
    assert all(w >= float(cfg["warn_ms"]) - 1000 * FIXED_DT - 1e-6 for w in seen_warn)
    assert peak <= int(cfg["timed_max"])


# Leyniherbergi
def _secret_run(game, reward="silver"):
    from solhvorf.scenes.base import protect, put_player
    run = _forced(game, {"variants": {"leyniherbergi": True, "leyniherbergi_reward": reward}},
                  want=lambda r: bool(wv.secrets_of(r.floor)))
    protect(run, oil=100)
    secret = wv.secrets_of(run.floor)[0]
    ox, oy = secret.outside
    put_player(run, Vector2((ox + 0.5) * TILE, (oy + 0.5) * TILE))
    return run, secret, _addon(run, ".v32_herbergi")


def test_secret_opens_with_flare(game):
    run, secret, addon = _secret_run(game)
    assert run.floor.is_wall(*secret.wall)
    assert run.player.flare()
    game.step_frame(FIXED_DT, [])
    assert secret.opened and not run.floor.is_wall(*secret.wall)


def test_secret_not_opened_by_far_flare(game):
    run, secret, addon = _secret_run(game)
    wall = Vector2((secret.wall[0] + 0.5) * TILE, (secret.wall[1] + 0.5) * TILE)
    far = float(_cfg("leyniherbergi")["flare_px"]) + 8
    game.events.emit("flare_used", pos=wall + Vector2(far, 0), cooldown_ms=0)
    game.events.flush()
    assert not secret.opened


def test_secret_opens_after_three_hits_not_before(game):
    run, secret, addon = _secret_run(game)
    hits = int(_cfg("leyniherbergi")["hits"])
    origin = Vector2(run.player.pos)
    wall = Vector2((secret.wall[0] + 0.5) * TILE, (secret.wall[1] + 0.5) * TILE)
    d = wall - origin
    angle = math.degrees(math.atan2(d.y, d.x))
    for k in range(hits):
        assert not secret.opened, k
        game.events.emit("weapon_swing", pos=Vector2(origin), angle=angle, hit=False,
                         weapon="atgeir")
        game.events.flush()
    assert secret.opened
    # Högg í ranga átt telja ekki
    run2, secret2, _ = _secret_run(game)
    o2 = Vector2(run2.player.pos)
    w2 = Vector2((secret2.wall[0] + 0.5) * TILE, (secret2.wall[1] + 0.5) * TILE)
    away = math.degrees(math.atan2(-(w2 - o2).y, -(w2 - o2).x))
    for _ in range(hits + 2):
        game.events.emit("weapon_swing", pos=Vector2(o2), angle=away, hit=False)
        game.events.flush()
    assert not secret2.opened


def test_secret_rebakes_floor_once(game):
    run, secret, addon = _secret_run(game)
    before = run.floor_image
    addon.open_secret(addon.walls[0])
    assert run.floor_image is not before
    again = run.floor_image
    assert addon.open_secret(addon.walls[0]) is False
    assert run.floor_image is again


def test_secret_gift_is_not_npc(game):
    from solhvorf.entities.props import Npc, StaveGift
    run, secret, addon = _secret_run(game, reward="gift")
    addon.open_secret(addon.walls[0])
    gifts = _props(run, StaveGift)
    assert len(gifts) == 1 and not isinstance(gifts[0], Npc)
    assert len(_props(run, Npc)) == 1
    gifts[0].interact(run.player)
    assert gifts[0].used and gifts[0].prompt_key is None


def test_secret_runes_offer_two(game):
    from solhvorf.addons.v32_herbergi import SecretRunes
    from solhvorf.entities.props import RuneStone
    from solhvorf.states.rune_choice import RuneChoiceState
    run, secret, addon = _secret_run(game, reward="runes")
    addon.open_secret(addon.walls[0])
    prop = _props(run, SecretRunes)[0]
    assert not isinstance(prop, RuneStone) and len(_props(run, RuneStone)) == 1
    prop.interact(run.player)
    assert isinstance(game.stack.top, RuneChoiceState)
    assert len(game.stack.top.offer) == int(_cfg("leyniherbergi")["rune_offer"])


def test_fylgja_points_at_secret_wall(game):
    run, secret, addon = _secret_run(game)
    fylgja = _addon(run, ".fylgja")
    fylgja.summon("floor", run.player.pos)
    for _ in range(3):
        game.step_frame(FIXED_DT, [])
    wall = addon.walls[0]
    if (wall.pos - fylgja.pos).length() <= float(_cfg("leyniherbergi")["fylgja_px"]):
        assert fylgja.target is wall
    addon.open_secret(wall)
    game.step_frame(FIXED_DT, [])
    assert fylgja.target is not wall


def test_minimap_shows_secret_only_when_open(game):
    import pygame
    from solhvorf.ui.minimap import Minimap
    run, secret, addon = _secret_run(game)
    mm = Minimap(game.assets)
    surf = pygame.Surface((80 * 4, 48 * 4))
    x, y, w, h = secret.rect
    probe = (int((x + w / 2) * 4), int((y + h / 2) * 4))
    surf.fill((0, 0, 0))
    mm.draw_large(surf, surf.get_rect(), run.floor, None, 4, reveal_all=True)
    closed = tuple(surf.get_at(probe))
    addon.open_secret(addon.walls[0])
    surf.fill((0, 0, 0))
    mm.draw_large(surf, surf.get_rect(), run.floor, None, 4, reveal_all=True)
    assert closed[:3] == (0, 0, 0)
    assert tuple(surf.get_at(probe))[:3] != (0, 0, 0)


# Almennt
def test_templates_only_in_combat_rooms(game):
    run = _forced(game, {"templates": "kross", "variants": {"leyniherbergi": False}})
    ref = FloorGenerator().generate(run.ctx.seed, run.ctx.biome_index)
    for room, old in zip(run.floor.rooms, ref.rooms):
        if room.type != "combat":
            assert room.template is None
            for tx, ty in room.interior_tiles():
                assert run.floor.tiles[ty][tx] == ref.tiles[ty][tx]
    assert any(r.template for r in run.floor.rooms if r.type == "combat")
    assert run.layout_ms < 30.0


def test_no_variants_on_new_save(game):
    from solhvorf.entities.props import Altar, Chest
    from solhvorf.scenes.base import new_run
    for s in (1, 2, 3, 4, 5):
        run = new_run(game, biome=1, seed=s)
        assert not getattr(run.floor, "secrets", None)
        assert all(r.variant is None and r.template is None for r in run.floor.rooms)
        assert _props(run, Chest) and not _props(run, Altar)
        assert _addon(run, ".v32_herbergi").mark is None


def test_variety_save_gets_layout(game):
    from solhvorf.scenes.base import new_run
    game.save_data["run_history"] = [{"result": "death"}]
    found = False
    for s in range(1, 12):
        run = new_run(game, biome=1, seed=s)
        if any(r.template for r in run.floor.rooms):
            found = True
            break
    assert found
