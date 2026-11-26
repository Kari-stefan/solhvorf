# tests/test_p08_decals.py: P08 · spor og ummerki (POLISH.md U4)
import math

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons
from solhvorf.addons import addon_name, discover
from solhvorf.addons import decals as dec
from solhvorf.addons.decals import BOUND, DECAL_MAX, MAX_LUM_DELTA, DecalsAddon
from solhvorf.addons.detail import DetailAddon
from solhvorf.config import FIXED_DT, TILE, WORLD
from solhvorf.world.floor import T_BONES, T_CRACK, T_DOOR, T_FLOOR, T_ICE, T_WALL

SEED = WORLD["fallback_seed"]
CLASSES = (DetailAddon, DecalsAddon)
WALK_PX = 80
MIN_PRINTS = 6
HAZARDS = (T_CRACK, T_ICE, T_BONES, T_DOOR)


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


@pytest.fixture
def b1():
    game, run = start_run(1)
    yield run
    game.close()


def decals_of(run):
    return run.addons.get("decals")


def emit(run, event, **data):
    run.bus.emit(event, **data)
    run.bus.flush()


def rgb(surf):
    return pygame.image.tobytes(surf, "RGB")


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def plain_spot(run, radius_px, skip=()):
    """Miðja gólf-tile þar sem öll tile innan radius_px eru venjulegt gólf."""
    fl = run.floor
    rt = int(math.ceil(radius_px / TILE)) + 1
    for ty in range(rt, fl.h - rt):
        for tx in range(rt, fl.w - rt):
            c = Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)
            if any((c - s).length() < 2 * radius_px + TILE for s in skip):
                continue
            if all(fl.tiles[ty + dy][tx + dx] == T_FLOOR
                   for dy in range(-rt, rt + 1) for dx in range(-rt, rt + 1)):
                return c
    raise AssertionError("ekkert autt gólf")


def changed_pixels(before, after, rect):
    """Pixlar innan rect sem breyttust: listi af ((x, y), fyrir, eftir)."""
    r = pygame.Rect(rect).clip(after.get_rect())
    a = pygame.image.tobytes(before.subsurface(r), "RGB")
    b = pygame.image.tobytes(after.subsurface(r), "RGB")
    out = []
    for i in range(0, len(a), 3):
        if a[i:i + 3] != b[i:i + 3]:
            k = i // 3
            out.append(((r.x + k % r.w, r.y + k // r.w), tuple(a[i:i + 3]), tuple(b[i:i + 3])))
    return out


def only_near(before, after, center, radius):
    """Allt utan ferningsins (center ± radius) er óbreytt; skilar breyttum pixlum innan."""
    rect = pygame.Rect(int(center[0] - radius), int(center[1] - radius),
                       int(2 * radius + 2), int(2 * radius + 2)).clip(after.get_rect())
    merged = before.copy()
    merged.blit(after, rect, rect)
    assert rgb(merged) == rgb(after), "ummerki utan radíuss"
    return changed_pixels(before, after, rect)


def tile_bytes(surf, tx, ty):
    return pygame.image.tobytes(surf.subsurface((tx * TILE, ty * TILE, TILE, TILE)), "RGB")


def tiles_near(run, center, radius, pred):
    fl = run.floor
    rt = int(math.ceil(radius / TILE)) + 1
    cx, cy = int(center[0] // TILE), int(center[1] // TILE)
    return [(tx, ty) for ty in range(cy - rt, cy + rt + 1) for tx in range(cx - rt, cx + rt + 1)
            if fl.in_bounds(tx, ty) and pred(fl.tiles[ty][tx])]


# ── Viðbótin ──────────────────────────────────────
def test_discovered_named_decals_after_detail():
    found = discover()
    assert DecalsAddon in found
    assert addon_name(DecalsAddon) == "decals"
    assert found.index(DetailAddon) < found.index(DecalsAddon)
    assert DecalsAddon.order > DetailAddon.order


def test_listeners_removed_on_exit():
    game, run = start_run(1)
    d = decals_of(run)
    bus = run.bus
    assert any(getattr(fn, "__self__", None) is d for fn in bus.listeners("enemy_killed"))
    run.exit()
    for ev in DecalsAddon.EVENTS:
        assert not any(getattr(fn, "__self__", None) is d for fn in bus.listeners(ev))
    game.close()


# ── Atburðir ──────────────────────────────────────
def _events(run, c):
    wall = Vector2(c)
    return [
        ("enemy_killed", dict(enemy_id="draugur", elite=False, lit=True, had_loot=False,
                              pos=Vector2(c)), BOUND["death"]),
        ("enemy_killed", dict(enemy_id="utilegumadur", elite=True, lit=True, had_loot=False,
                              pos=Vector2(c)), BOUND["elite"]),
        ("flare_used", dict(pos=Vector2(c), cooldown_ms=3000), BOUND["flare"]),
        ("projectile_exploded", dict(pos=Vector2(c), radius=36, light_ms=0.0), BOUND["blast"]),
        ("barrel_opened", dict(pos=Vector2(c)), BOUND["barrel"]),
        ("chest_opened", dict(pos=Vector2(c), silver=3, oil=0), BOUND["chest"]),
        ("projectile_hit_wall", dict(pos=wall), BOUND["chip"]),
    ]


def test_each_event_marks_floor_near_it_only(b1):
    run = b1
    c = plain_spot(run, BOUND["flare"])
    surface_before = rgb(run.floor.surface)
    for ev, data, bound in _events(run, c):
        before = run.floor_image.copy()
        emit(run, ev, **data)
        px = only_near(before, run.floor_image, c, bound)
        assert px, f"{ev} breytti engu"
    # högg á Sunnu: lítil skella undir fótum hennar
    run.player.pos = Vector2(c)
    before = run.floor_image.copy()
    emit(run, "player_hit", amount=1, source_id="draugur")
    assert only_near(before, run.floor_image, (c.x, c.y + dec.FOOT_DY), BOUND["hit"])
    assert rgb(run.floor.surface) == surface_before


def test_projectile_into_wall_leaves_chip_on_floor_beside_it(b1):
    run = b1
    fl = run.floor
    tx, ty = next((x, y) for y in range(1, fl.h - 1) for x in range(1, fl.w - 1)
                  if fl.tiles[y][x] == T_WALL and fl.tiles[y + 1][x] == T_FLOOR)
    pos = Vector2((tx + 0.5) * TILE, (ty + 1) * TILE - 1)     # á vegg-tile, neðst
    walls = tiles_near(run, pos, BOUND["chip"] + TILE, lambda t: t != T_FLOOR)
    wall_before = {t: tile_bytes(run.floor_image, *t) for t in walls}
    before = run.floor_image.copy()
    emit(run, "projectile_hit_wall", pos=pos)
    assert only_near(before, run.floor_image, pos, BOUND["chip"] + 4)
    for t, b in wall_before.items():
        assert tile_bytes(run.floor_image, *t) == b


@pytest.mark.parametrize("biome", [1, 2, 3])
def test_hazard_door_and_wall_tiles_untouched(biome):
    game, run = start_run(biome)
    d = decals_of(run)
    fl = run.floor
    for kind in (T_CRACK, T_ICE, T_BONES, T_DOOR):
        spots = [(x, y) for y in range(fl.h) for x in range(fl.w) if fl.tiles[y][x] == kind]
        if not spots:
            continue
        for tx, ty in spots[:3]:
            c = Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)
            keep = tiles_near(run, c, BOUND["stomp"] + 8, lambda t: t != T_FLOOR)
            saved = {t: tile_bytes(run.floor_image, *t) for t in keep}
            d.flare(c)
            d.death("utilegumadur", c, elite=True)
            d.blast(c, 36)
            d.slam(c, 40)
            d.stomp(c)
            d.streak(c - Vector2(60, 0), c + Vector2(60, 0), "natttroll")
            d.barrel(c)
            d.chest(c)
            for t, b in saved.items():
                assert tile_bytes(run.floor_image, *t) == b, (kind, t)
            # og upprunalegu pixlarnir (floor.surface) á hættu- og dyra-tile
            for (x, y) in keep:
                if fl.tiles[y][x] in HAZARDS:
                    assert tile_bytes(run.floor_image, x, y) == tile_bytes(fl.surface, x, y)
    assert d.count > 0
    game.close()


# ── Óvinir ────────────────────────────────────────
def test_enemy_types_leave_different_marks_and_elite_is_larger(b1):
    run = b1
    d = decals_of(run)
    sigs = {}
    spots = []
    for eid in ("draugur", "utilegumadur", "tilberi", "skoffin", "nykur"):
        c = plain_spot(run, BOUND["elite"], skip=spots)
        spots.append(c)
        before = run.floor_image.copy()
        assert d.death(eid, c)
        px = only_near(before, run.floor_image, c, BOUND["death"] * 1.5)
        # signatúr: hlutfall breytingar (eftir / fyrir) per litarás, raðað
        sigs[eid] = sorted(tuple(round(a[i] and b[i] / a[i], 1) for i in range(3))
                           for _, a, b in px)
    names = list(sigs)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            assert sigs[a] != sigs[b], (a, b)
    assert {"death_frost", "death_bones", "death_rib", "death_ash", "death_wet"} <= set(d.kinds)
    # Elite stærra en venjulegur (sama tegund)
    sizes = {}
    for elite in (False, True):
        c = plain_spot(run, BOUND["elite"], skip=spots)
        spots.append(c)
        before = run.floor_image.copy()
        d.death("draugur", c, elite=elite)
        sizes[elite] = len(only_near(before, run.floor_image, c, BOUND["elite"]))
    assert sizes[True] > sizes[False] * 1.5


def test_oil_thief_leaves_oil_puddle(b1):
    run = b1
    d = decals_of(run)
    c1 = plain_spot(run, BOUND["death"])
    c2 = plain_spot(run, BOUND["death"], skip=[c1])
    emit(run, "enemy_killed", enemy_id="tilberi", elite=False, lit=True, had_loot=False, pos=c1)
    before = run.floor_image.copy()
    emit(run, "enemy_killed", enemy_id="tilberi", elite=False, lit=True, had_loot=True, pos=c2)
    px = only_near(before, run.floor_image, c2, BOUND["death"])
    # gulbrúnn blær: rauð rás eykst meira en blá hjá einhverjum pixlum
    assert any((b[0] - b[2]) > (a[0] - a[2]) + 4 for _, a, b in px)


# ── Árásir Bossa ───────────────────────────────────
def _boss_run(biome=1):
    game, run = start_run(biome)
    run._debug_boss()
    for _ in range(3):
        game.step_frame(FIXED_DT, [])
    boss = run.boss
    assert boss is not None
    boss.skip_intro()
    game.step_frame(FIXED_DT, [])
    run.player.iframes_ms = 1e9
    return game, run, boss


def test_boss_attack_marks_once_when_it_becomes_active():
    game, run, boss = _boss_run(1)
    d = decals_of(run)
    boss.pattern = boss.last_pattern = "slam"
    boss.fsm.set_state("telegraph")
    before = run.floor_image.copy()
    became = None
    for i in range(200):
        game.step_frame(FIXED_DT, [])
        run.player.iframes_ms = 1e9
        if any(a.phase == "active" for a in run.collision.attacks):
            became = i
            break
    assert became is not None
    assert d.kinds.get("slam") == 1
    center = next(a.center for a in run.collision.attacks if a.phase == "active")
    radius = boss.pattern_cfg("slam")["radius"]
    assert only_near(before, run.floor_image, center, radius + BOUND["slam_pad"] + 2)
    snap = rgb(run.floor_image)
    count = d.count
    while any(a.phase == "active" for a in run.collision.attacks):
        game.step_frame(FIXED_DT, [])
        run.player.iframes_ms = 1e9
        assert rgb(run.floor_image) == snap
    assert d.count == count
    assert d.kinds.get("slam") == 1
    game.close()


def test_boulders_leave_rubble_and_charge_leaves_streak():
    game, run, boss = _boss_run(1)
    d = decals_of(run)
    boss.pattern = boss.last_pattern = "boulders"
    boss.fsm.set_state("telegraph")
    for _ in range(200):
        game.step_frame(FIXED_DT, [])
        run.player.iframes_ms = 1e9
        if boss.fsm.state == "recover":
            break
    assert d.kinds.get("rubble", 0) >= 3
    boss.pattern = boss.last_pattern = "charge"
    boss.fsm.set_state("telegraph")
    for _ in range(400):
        game.step_frame(FIXED_DT, [])
        run.player.iframes_ms = 1e9
        if boss.fsm.state == "recover":
            break
    game.step_frame(FIXED_DT, [])
    assert d.kinds.get("streak_natttroll") == 1
    game.close()


# ── Spor ──────────────────────────────────────────
def _walk_line(run, length, need=lambda t: t == T_FLOOR):
    """Lárétt lína (length px + spássía) þar sem öll tile undir fótum uppfylla need."""
    fl = run.floor
    span = int(length // TILE) + 3
    for ty in range(1, fl.h - 1):
        for tx in range(1, fl.w - span - 1):
            if all(need(fl.tiles[ty][tx + i]) and fl.tiles[ty - 1][tx + i] != T_WALL
                   and fl.tiles[ty + 1][tx + i] != T_WALL for i in range(span)):
                return Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE - dec.FOOT_DY)
    raise AssertionError("engin lína")


def _walk(game, run, start, length):
    from solhvorf.scenes.base import key_down, key_up
    run.player.pos = Vector2(start)
    run.player.prev_pos = Vector2(start)
    game.step_frame(FIXED_DT, [])
    x0 = run.player.pos.x
    key_down(game, "d")
    for _ in range(400):
        game.step_frame(FIXED_DT, [])
        if run.player.pos.x - x0 >= length:
            break
    key_up(game, "d")
    game.step_frame(FIXED_DT, [])
    return run.player.pos.x - x0


def test_snow_footprints_alternate_in_biome_2():
    game, run = start_run(2)
    d = decals_of(run)
    start = _walk_line(run, WALK_PX)
    walked = _walk(game, run, start, WALK_PX)
    assert walked >= WALK_PX
    prints = list(d.prints)
    assert len(prints) >= MIN_PRINTS
    sides = [s for _, _, s in prints]
    assert all(a != b for a, b in zip(sides, sides[1:]))
    fl = run.floor
    for x, y, _ in prints:
        assert fl.tiles[y // TILE][x // TILE] == T_FLOOR
    game.close()


def test_no_footprint_on_ice():
    game, run = start_run(2)
    d = decals_of(run)
    fl = run.floor
    ice = [(x, y) for y in range(fl.h) for x in range(fl.w) if fl.tiles[y][x] == T_ICE]
    assert ice
    before = rgb(run.floor_image)
    for tx, ty in ice[:20]:
        pos = Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE - dec.FOOT_DY)
        for side in (-1, 1):
            assert not d.footprint(pos, Vector2(0, 1), side)
    assert rgb(run.floor_image) == before
    game.close()


def test_no_footprints_in_biome_1_without_soot(b1):
    run = b1
    d = decals_of(run)
    game = run.game
    start = _walk_line(run, WALK_PX)
    _walk(game, run, start, WALK_PX)
    assert d.prints == []


def test_soot_prints_after_walking_through_ash(b1):
    run = b1
    d = decals_of(run)
    game = run.game
    start = _walk_line(run, WALK_PX + 40)
    d.death("skoffin", start + Vector2(4, dec.FOOT_DY))
    _walk(game, run, start, WALK_PX)
    assert 1 <= len(d.prints) <= dec.SOOT_STEPS


def test_test_room_has_no_decals():
    game, run = start_run(1, test_room=True)
    d = decals_of(run)
    assert not d.active
    before = rgb(run.floor_image)
    c = Vector2(run.player.pos)
    emit(run, "flare_used", pos=c, cooldown_ms=3000)
    emit(run, "enemy_killed", enemy_id="draugur", elite=True, lit=True, had_loot=False, pos=c)
    emit(run, "barrel_opened", pos=c)
    _walk(game, run, c - Vector2(40, 0), 60)
    assert rgb(run.floor_image) == before
    assert d.count == 0 and d.prints == []
    game.close()


# ── Hámark, ný hæð, endurtekning ───────────────────
def test_cap_stops_small_marks_but_not_event_marks(b1):
    run = b1
    d = decals_of(run)
    c = plain_spot(run, BOUND["flare"])
    d.count = DECAL_MAX
    run.player.pos = Vector2(c)
    before = rgb(run.floor_image)
    emit(run, "player_hit", amount=1, source_id="draugur")
    emit(run, "projectile_hit_wall", pos=Vector2(c))
    assert rgb(run.floor_image) == before
    assert d.small_skipped == 2
    emit(run, "flare_used", pos=Vector2(c), cooldown_ms=3000)
    assert rgb(run.floor_image) != before
    assert d.count == DECAL_MAX + 1


def test_footprints_respect_cap():
    game, run = start_run(2)
    d = decals_of(run)
    d.count = DECAL_MAX
    start = _walk_line(run, WALK_PX)
    _walk(game, run, start, WALK_PX)
    assert d.prints == []
    assert d.small_skipped >= MIN_PRINTS
    game.close()


def test_new_floor_starts_clean(b1):
    run = b1
    d = decals_of(run)
    clean = rgb(run.floor_image)
    c = plain_spot(run, BOUND["flare"])
    d.flare(c)
    d.death("draugur", c, elite=True)
    assert rgb(run.floor_image) != clean and d.count == 2
    run.load_floor()
    assert d.count == 0 and d.kinds == {} and d.active
    assert rgb(run.floor_image) == clean


def _sequence(run):
    d = decals_of(run)
    c = plain_spot(run, BOUND["flare"])
    c2 = plain_spot(run, BOUND["flare"], skip=[c])
    d.flare(c)
    d.death("utilegumadur", c + Vector2(10, 4), elite=True)
    d.death("tilberi", c2, had_loot=True)
    d.blast(c2 + Vector2(-8, 6), 36)
    d.barrel(c + Vector2(-12, -10))
    d.chest(c2 + Vector2(12, -10))
    d.slam(c, 40)
    d.stomp(c2)
    d.claw(c, 30, 44)
    d.streak(c, c2, "nykur")
    return rgb(run.floor_image)


def test_same_sequence_same_image_and_run_rng_untouched():
    g1, r1 = start_run(1)
    g2, r2 = start_run(1)
    state = r1.rng.getstate()
    a = _sequence(r1)
    assert r1.rng.getstate() == state
    b = _sequence(r2)
    assert a == b
    g1.close()
    g2.close()


# ── Birtuskil ─────────────────────────────────────
CONTRAST_CASES = ("ash", "frost", "bones", "rib", "wet", "elite", "flare", "blast", "barrel",
                  "chest", "slam", "rubble", "claw", "stomp", "wave", "hit")


@pytest.mark.parametrize("name", CONTRAST_CASES)
def test_marks_are_low_contrast(name):
    game, run = start_run(1)
    d = decals_of(run)
    c = plain_spot(run, BOUND["flare"])
    before = run.floor_image.copy()
    _apply(name, d, c)
    px = only_near(before, run.floor_image, c, BOUND["stomp"] + 8)
    assert px, name
    delta = sum(lum(b) - lum(a) for _, a, b in px) / len(px)
    assert abs(delta) <= MAX_LUM_DELTA, (name, delta)
    game.close()


def _apply(name, d, c):
    {
        "ash": lambda: d.death("skoffin", c),
        "frost": lambda: d.death("draugur", c),
        "bones": lambda: d.death("utilegumadur", c),
        "rib": lambda: d.death("tilberi", c, had_loot=True),
        "wet": lambda: d.death("nykur", c),
        "elite": lambda: d.death("draugur", c, elite=True),
        "flare": lambda: d.flare(c),
        "blast": lambda: d.blast(c, 36),
        "barrel": lambda: d.barrel(c),
        "chest": lambda: d.chest(c),
        "slam": lambda: d.slam(c, 40),
        "rubble": lambda: d.rubble(c, 20),
        "claw": lambda: d.claw(c, 0, 44),
        "stomp": lambda: d.stomp(c),
        "wave": lambda: d.wave(c),
        "hit": lambda: d.hit(c),
    }[name]()


def test_no_hazard_red_in_decal_colors():
    """Engir litir ummerkja eru rauðir (rautt þýðir hætta)."""
    for name in dir(dec):
        if not name.isupper():
            continue
        v = getattr(dec, name)
        if isinstance(v, str) and v.startswith("#"):
            c = pygame.Color(v)
            assert not (c.r > 150 and c.g < 90 and c.b < 90), name
