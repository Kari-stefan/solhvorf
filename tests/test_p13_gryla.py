# tests/test_p13_gryla.py: Grýla sem atriði (POLISH.md P13)
import random

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons
from solhvorf.addons import discover
from solhvorf.addons import show_gryla as sg
from solhvorf.addons.show_gryla import GRIDS, ShowGrylaAddon
from solhvorf.config import FIXED_DT, PALETTE, TILE, WORLD
from solhvorf.world.floor import T_BONES

SEED = WORLD["fallback_seed"]


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def start_run(biome=3, test_room=False, classes=(ShowGrylaAddon,), seed=SEED):
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True, save_path=None, audio=False)
    run = RunState(game)
    game.stack.switch(run, seed=seed, biome_index=biome, test_room=test_room,
                      addon_classes=classes)
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0
    return game, run


def show(run):
    return run.addons.get("show_gryla")


def step(game, run, n=1):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])
        run.player.iframes_ms = 1e9


def gryla_fight(classes=(ShowGrylaAddon,), skip=True):
    game, run = start_run(3, classes=classes)
    run.ctx.bosses_defeated.extend(("natttroll", "jolakottur"))
    run._debug_boss()
    step(game, run, 3)
    boss = run.boss
    assert boss is not None and boss.boss_id == "gryla"
    if skip:
        boss.skip_intro()
        step(game, run, 1)
    return game, run, boss


def to_darkness(game, run, boss):
    boss.hp = 577
    for _ in range(900):
        step(game, run)
        if boss.shielded:
            return
    raise AssertionError("Myrkrið hófst ekki")


def rgb(surf):
    return pygame.image.tobytes(surf, "RGB")


def tile_bytes(surf, tx, ty):
    return pygame.image.tobytes(surf.subsurface((tx * TILE, ty * TILE, TILE, TILE)), "RGB")


# ── Viðbótin og hvar hún vinnur ─────────────────────
def test_discovered_by_name():
    classes = discover()
    assert ShowGrylaAddon in classes
    assert addons.addon_name(ShowGrylaAddon) == "show_gryla"
    assert 20 < ShowGrylaAddon.order < 30


def test_grids_valid_and_registered():
    from solhvorf.sprites import EXTRA_SPRITES, SPRITES
    for name, grid in GRIDS.items():
        assert name.startswith("g_")
        assert len({len(r) for r in grid}) == 1, name
        assert all(ch == "." or ch in PALETTE for row in grid for ch in row), name
        assert EXTRA_SPRITES[name]["grid"] == list(grid)
        assert name not in SPRITES
    assert len(GRIDS["g_gryla_dazed"]) == len(SPRITES["gryla"]["grid"])


@pytest.mark.parametrize("biome,test_room", [(1, False), (2, False), (3, True)])
def test_inactive_elsewhere(biome, test_room):
    game, run = start_run(biome, test_room=test_room)
    s = show(run)
    assert not s.active
    # bökun og teikning gera ekkert
    img = run.floor_image.copy() if run.floor_image is not None else None
    if img is not None:
        before = rgb(img)
        s.bake_floor(img)
        assert rgb(img) == before
    surf = pygame.Surface((640, 360))
    surf.fill((90, 90, 90))
    before = rgb(surf)
    for hook in (s.draw_floor, s.draw_over, s.draw_emissive):
        hook(surf, (0, 0), 1.0)
    assert rgb(surf) == before
    step(game, run, 5)
    assert s.fx == [] and s.t == 0.0
    game.close()


# ── Salurinn ───────────────────────────────────────
def test_hall_bake_changes_pixels_but_not_protected_tiles():
    game0, plain = start_run(3, classes=())
    game, run = start_run(3)
    s = show(run)
    assert s.active and s.layout["pot"] is not None and s.layout["cage"] is not None
    a, b = plain.floor_image, run.floor_image
    hall = run.floor.boss_room
    # potturinn við norðurvegg: pixlar breytast þar
    bx, by = s.layout["pot"]
    r = pygame.Rect(bx - 20, hall.y * TILE - 10, 40, 22)
    assert rgb(a.subsurface(r)) != rgb(b.subsurface(r))
    assert abs(by - hall.y * TILE) < TILE
    # eldstæði, hlið og bein-tile ósnert
    floor = run.floor
    tiles = [floor.tile_at(br.pos) for br in run.hall_braziers()]
    for g in run.boss_gates:
        tiles += list(g.tiles)
    tiles += [(x, y) for y, row in enumerate(floor.tiles) for x, t in enumerate(row)
              if t == T_BONES and hall.contains_tile(x, y)]
    assert len(tiles) > 6
    for tx, ty in tiles:
        assert tile_bytes(a, tx, ty) == tile_bytes(b, tx, ty), (tx, ty)
    # floor.surface ósnert og blocked óbreytt
    assert rgb(floor.surface) == rgb(plain.floor.surface)
    assert floor.blocked == plain.floor.blocked
    game0.close()
    game.close()


def test_hall_bake_same_seed_same_image():
    g1, r1 = start_run(3)
    g2, r2 = start_run(3)
    assert rgb(r1.floor_image) == rgb(r2.floor_image)
    g1.close()
    g2.close()


# ── Potturinn ──────────────────────────────────────
def _pot_crop(game, run):
    s = show(run)
    surf = game.screen
    cam = run.camera.offset(1.0)
    bx, by = s.layout["pot"]
    x = (bx - 30 - int(cam[0])) * 2
    y = (by - 48 - int(cam[1])) * 2
    return rgb(surf.subsurface((x, y, 120, 130)))


def _hall_view(seed=SEED):
    game, run = start_run(3, seed=seed)
    run.ctx.bosses_defeated.extend(("natttroll", "jolakottur", "gryla"))
    run._debug_boss()
    step(game, run, 2)
    c = Vector2(run.floor.boss_room.center_px())
    run.player.pos = Vector2(c.x - 88, c.y - 60)
    run.player.prev_pos = Vector2(run.player.pos)
    run._last_tile = None
    run._update_sight()
    run.camera.lock(run.hall_rect_px())
    run.camera.follow(run.player.pos)
    run.camera.snap()
    return game, run


def test_pot_lives_and_is_deterministic():
    game, run = _hall_view()
    step(game, run, 30)
    a = _pot_crop(game, run)
    step(game, run, 20)
    b = _pot_crop(game, run)
    assert a != b
    game2, run2 = _hall_view()
    step(game2, run2, 30)
    assert _pot_crop(game2, run2) == a
    game.close()
    game2.close()


# ── Myrkrið ────────────────────────────────────────
def _dark_counts(s, run):
    """Dekkir pixlar (draw_floor á jöfnum gráum fleti) í jaðri og miðju hvers fjórðungs."""
    lay = s.layout
    surf = pygame.Surface((run.floor.w * TILE, run.floor.h * TILE))
    surf.fill((200, 200, 200))
    s.draw_floor(surf, (0, 0), 1.0)
    bx, by = lay["pot"]
    surf.fill((200, 200, 200), (bx - 80, by - 40, 160, 64))     # potturinn lifir: ekki talinn
    out = []
    for q in range(4):
        rect = lay["quads"][q]
        right, bottom = q % 2 == 1, q >= 2
        ex = rect.right - 30 if right else rect.x + 16
        ey = rect.bottom - 30 if bottom else rect.y + 16
        edge = pygame.Rect(ex, ey, 14, 14)
        cx = lay["cx"] + (20 if right else -34)
        cy = lay["cy"] + (20 if bottom else -34)
        mid = pygame.Rect(cx, cy, 14, 14)

        def dark(r):
            return sum(1 for y in range(r.y, r.bottom) for x in range(r.x, r.right)
                       if surf.get_at((x, y))[0] < 150)
        whole = sum(1 for y in range(rect.y, rect.bottom, 2) for x in range(rect.x, rect.right, 2)
                    if surf.get_at((x, y))[0] < 150)
        out.append((dark(edge), dark(mid), whole))
    return out


def test_darkness_edges_quadrants_and_flood():
    game, run, boss = gryla_fight()
    s = show(run)
    before = _dark_counts(s, run)
    assert all(w == 0 for _, _, w in before)
    to_darkness(game, run, boss)
    step(game, run, 150)                 # Myrkrið hefur skriðið inn
    counts = _dark_counts(s, run)
    for edge, mid, whole in counts:
        assert edge > mid
        assert whole > 0
    # eitt eldstæði kviknar: dekkingin í fjórðungi þess minnkar
    braz = run.hall_braziers()
    b0 = braz[0]
    q0 = s.quadrant_of(b0.pos)
    b0.ignite()
    step(game, run, 40)
    after = _dark_counts(s, run)
    assert after[q0][2] < counts[q0][2]
    for q in range(4):
        if q != q0 and all(s.quadrant_of(b.pos) != q or b is b0 for b in braz):
            assert after[q][2] >= counts[q][2] * 0.9
    # öll fjögur: engin dekking og gullið ljós bætist við (emissive)
    for b in braz:
        if not b.lit:
            b.ignite()
    step(game, run, 4)
    assert s.fx and any(f.kind == "shred" for f in s.fx)     # Myrkrið rifnar í tætlur
    step(game, run, 56)
    assert boss.dazed
    assert all(w == 0 for _, _, w in _dark_counts(s, run))
    em = pygame.Surface((run.floor.w * TILE, run.floor.h * TILE))
    em.fill((0, 0, 0))
    s.draw_emissive(em, (0, 0), 1.0)
    hall = run.floor.boss_room
    gold = 0
    for y in range(hall.y * TILE, (hall.y + hall.h) * TILE, 3):
        for x in range(hall.x * TILE, (hall.x + hall.w) * TILE, 3):
            r, g, b, _ = em.get_at((x, y))
            if r > 30 and r > b + 20 and g > b:
                gold += 1
    assert gold > 200
    game.close()


def test_darkness_does_not_dim_telegraph_emissive(monkeypatch):
    """Myrkrið er teiknað á undan ljósi (draw_floor); emissive-lagið (viðvaranir) er
    eins með og án viðbótarinnar nema þar sem hún bætir við (ADD)."""
    results = []
    for classes in ((ShowGrylaAddon,), ()):
        game, run, boss = gryla_fight(classes=classes)
        to_darkness(game, run, boss)
        step(game, run, 120)
        run.player.pos = boss.pos + Vector2(-34, 20)
        run.player.prev_pos = Vector2(run.player.pos)
        boss.pattern = boss.last_pattern = "sack"
        boss.fsm.set_state("telegraph")
        step(game, run, 20)
        run.draw(game.screen, 1.0)
        em = game.renderer.emissive.copy()
        results.append((em, game.screen.copy()))
        game.close()
    (em_with, scr_with), (em_without, scr_without) = results
    w, h = em_with.get_size()
    red = 0
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            a = em_without.get_at((x, y))
            if a[0] > 150 and a[0] > a[1] + 60:
                red += 1
                b = em_with.get_at((x, y))
                assert b[0] >= a[0] and b[1] >= a[1] and b[2] >= a[2]
    assert red > 20


# ── Skjöldur ───────────────────────────────────────
def _boss_pixels(boss, run, shielded=None):
    surf = pygame.Surface((640, 360))
    surf.fill((100, 100, 100))
    cam = (int(boss.pos.x) - 320, int(boss.pos.y) - 180)
    keep = boss.shielded
    if shielded is not None:
        boss.shielded = shielded
    boss.draw(surf, cam, 1.0)
    boss.shielded = keep
    return surf


def test_shroud_only_while_shielded():
    game, run, boss = gryla_fight()
    to_darkness(game, run, boss)
    step(game, run, 10)
    assert boss.shielded and boss.invulnerable
    with_s = _boss_pixels(boss, run)
    without = _boss_pixels(boss, run, shielded=False)
    # hringur kringum hana (utan sprite-sins)
    changed = 0
    for y in range(140, 200):
        for x in range(280, 360):
            if with_s.get_at((x, y)) != without.get_at((x, y)):
                changed += 1
    assert changed > 60
    for b in run.hall_braziers():
        if not b.lit:
            b.ignite()
    step(game, run, 5)
    assert boss.dazed and not boss.shielded
    dazed = _boss_pixels(boss, run)
    plain = _boss_pixels(boss, run, shielded=False)
    assert rgb(dazed) == rgb(plain)
    game.close()


# ── Dauði ──────────────────────────────────────────
def test_death_bakes_cold_pot_open_cage_and_only_silver():
    game, run, boss = gryla_fight()
    s = show(run)
    lay = s.layout
    bx, by = lay["pot"]
    pot_r = pygame.Rect(bx - 20, by - 16, 40, 30)
    cx, cy = lay["cage"]
    cage_r = pygame.Rect(cx, cy, len(GRIDS["g_cage"][0]), len(GRIDS["g_cage"]))
    hot_pot = rgb(run.floor_image.subsurface(pot_r))
    closed = rgb(run.floor_image.subsurface(cage_r))
    pickups_before = list(run.pickups) if hasattr(run, "pickups") else []
    boss.hp = 1
    run.collision.deal_damage(boss, 10, source=run.player)
    image = run.floor_image
    for _ in range(600):
        step(game, run)
        if run.boss is None:
            break
    assert run.boss is None
    assert s.cold
    assert rgb(image.subsurface(pot_r)) != hot_pot
    assert rgb(image.subsurface(cage_r)) != closed
    # opna búrið: ekkert gull eftir í búrinu
    gold = _gold_px(image, cage_r)
    assert gold == 0
    assert _gold_px(_fresh_hall_image(), cage_r) > 0
    new = [p for p in getattr(run, "pickups", []) if p not in pickups_before]
    assert new and all(p.kind == "silver" for p in new)
    game.close()


def _gold_px(surf, r):
    y = pygame.Color(PALETTE["y"])
    yy = pygame.Color(PALETTE["Y"])
    n = 0
    for py in range(r.y, r.bottom):
        for px in range(r.x, r.right):
            c = surf.get_at((px, py))
            if (c.r, c.g, c.b) in ((y.r, y.g, y.b), (yy.r, yy.g, yy.b)):
                n += 1
    return n


def _fresh_hall_image():
    game, run = start_run(3)
    img = run.floor_image.copy()
    game.close()
    return img


# ── Engin spilun breytist ──────────────────────────
def _simulate(classes):
    game, run, boss = gryla_fight(classes=classes, skip=False)
    log = []
    rng = random.Random(7)
    for i in range(3000):
        if i == 900:
            boss.hp = min(boss.hp, 1100)
        if i == 1700:
            boss.hp = min(boss.hp, 570)
        if i % 400 == 399:
            for b in run.hall_braziers():
                if not b.lit and rng.random() < 0.6:
                    b.ignite()
        step(game, run)
        log.append((boss.fsm.state, boss.pattern, boss.phase, round(boss.hp, 3),
                    round(boss.pos.x, 3), round(boss.pos.y, 3), boss.shielded, boss.dazed,
                    len(run.enemies), sum(1 for p in run.projectiles.active if p.alive),
                    round(run.player.lantern.dim, 3)))
    state = run.rng.getstate()
    game.close()
    return log, state


def test_no_gameplay_change_3000_steps():
    a, sa = _simulate((ShowGrylaAddon,))
    b, sb = _simulate(())
    assert a == b
    assert sa == sb
    phases = {e[2] for e in a}
    assert 3 in phases and any(e[6] for e in a)


def test_run_rng_untouched_by_addon_hooks():
    game, run, boss = gryla_fight()
    to_darkness(game, run, boss)
    s = show(run)
    state = run.rng.getstate()
    surf = pygame.Surface((run.floor.w * TILE, run.floor.h * TILE))
    for _ in range(20):
        s.update(FIXED_DT)
        s.draw_floor(surf, (0, 0), 1.0)
        s.draw_over(surf, (0, 0), 1.0)
        s.draw_emissive(surf, (0, 0), 1.0)
    assert run.rng.getstate() == state
    game.close()


def test_no_new_surfaces_per_frame_steady_state():
    game, run, boss = gryla_fight()
    step(game, run, 60)
    for _ in range(3):
        run.draw(game.screen, 1.0)
    to_darkness(game, run, boss)
    for _ in range(150):
        step(game, run)
        run.draw(game.screen, 1.0)
    n = sg.alloc_count()
    for _ in range(90):
        step(game, run)
        run.draw(game.screen, 1.0)
    assert sg.alloc_count() == n
    game.close()
