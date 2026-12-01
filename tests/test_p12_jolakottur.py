# tests/test_p12_jolakottur.py: P12 · Jólakötturinn sem atriði (POLISH.md U5)
import math

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons
from solhvorf.addons import addon_name, discover
from solhvorf.addons import show_jolakottur as sj
from solhvorf.addons.detail import DetailAddon
from solhvorf.addons.show_jolakottur import JolakotturShow
from solhvorf.config import FIXED_DT, FLARE, LAMP, TILE, WORLD
from solhvorf.entities.bosses import Jolakottur
from solhvorf.entities.bosses import jolakottur as jk
from solhvorf.entities.entity import Entity
from solhvorf.render import anim
from solhvorf.render.assets import AssetFactory
from solhvorf.world.floor import T_ICE

import test_boss_phases as tbp

SEED = WORLD["fallback_seed"]
SIM_STEPS = 2000


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    Entity.assets = Entity.assets or AssetFactory()
    yield
    addons.select(None)


def start_run(biome=2, test_room=False, classes=(DetailAddon, JolakotturShow), seed=SEED):
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True, save_path=None, audio=False)
    run = RunState(game)
    game.stack.switch(run, seed=seed, biome_index=biome, test_room=test_room,
                      addon_classes=classes)
    protect(run)
    return game, run


def protect(run):
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0


def show_of(run):
    return run.addons.get("show_jolakottur")


def frame(game, n=1):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def fight(classes=(DetailAddon, JolakotturShow), seed=SEED):
    """Boss-bardagi 2. hæðar hafinn (F10-leiðin), innkomunni sleppt."""
    game, run = start_run(2, classes=classes, seed=seed)
    run.ctx.bosses_defeated.append("natttroll")
    run._debug_boss()
    frame(game, 2)
    boss = run.boss
    assert isinstance(boss, Jolakottur)
    boss.skip_intro()
    frame(game)
    protect(run)
    return game, run, boss


def place(e, pos):
    e.pos = Vector2(pos)
    e.prev_pos = Vector2(pos)


def force(boss, pattern):
    boss.pattern = boss.last_pattern = pattern
    boss.fsm.set_state("telegraph")


def rgb(surf):
    return pygame.image.tobytes(surf, "RGB")


def layer(size, alpha=True):
    if alpha:
        s = pygame.Surface(size, pygame.SRCALPHA)
        s.fill((0, 0, 0, 0))
    else:
        s = pygame.Surface(size)
        s.fill((0, 0, 0))
    return s


def pixels(surf, alpha=True):
    w, h = surf.get_size()
    out = {}
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if (c.a if alpha else (c.r or c.g or c.b)):
                out[(x, y)] = (c.r, c.g, c.b)
    return out


# ── Uppgötvun og óvirkni ─────────────────────────────
def test_discovered_by_name():
    classes = discover()
    assert JolakotturShow in classes
    assert addon_name(JolakotturShow) == "show_jolakottur"
    assert 20 < JolakotturShow.order < 30


@pytest.mark.parametrize("biome,test_room", [(1, False), (3, False), (2, True)])
def test_does_nothing_elsewhere(biome, test_room):
    game, run = start_run(biome, test_room=test_room)
    ref_game, ref = start_run(biome, test_room=test_room, classes=(DetailAddon,))
    try:
        show = show_of(run)
        assert not show.on and show.counts["hall"] == 0
        if not test_room:
            assert rgb(run.floor_image) == rgb(ref.floor_image)
        frame(game, 30)
        assert not show.parts and show.cat is None
        surf = layer((640, 360))
        show.draw_over(surf, (0, 0), 1.0)
        show.draw_emissive(surf, (0, 0), 1.0)
        assert pixels(surf) == {}
    finally:
        game.close()
        ref_game.close()


# ── Salurinn ─────────────────────────────────────────
def test_hall_bake_changes_hall_but_not_braziers_gate_or_ice():
    game, run = start_run(2)
    ref_game, ref = start_run(2, classes=(DetailAddon,))
    try:
        assert show_of(run).counts["hall"] == 1
        fl = run.floor
        assert rgb(fl.surface) == rgb(ref.floor.surface)          # floor.surface ósnert
        img, base = run.floor_image, ref.floor_image
        hall = fl.boss_room
        changed = 0
        for ty in range(hall.y, hall.y + hall.h):
            for tx in range(hall.x, hall.x + hall.w):
                r = (tx * TILE, ty * TILE, TILE, TILE)
                if rgb(img.subsurface(r)) != rgb(base.subsurface(r)):
                    changed += 1
        assert changed > 40
        guarded = set()
        for b in run.hall_braziers():
            guarded.add(fl.tile_at(b.pos))
        for gate in run.boss_gates:
            guarded.update(gate.tiles)
        ice = {(tx, ty) for ty in range(hall.y, hall.y + hall.h)
               for tx in range(hall.x, hall.x + hall.w) if fl.tiles[ty][tx] == T_ICE}
        assert ice and guarded
        for tx, ty in guarded | ice:
            r = (tx * TILE, ty * TILE, TILE, TILE)
            assert rgb(img.subsurface(r)) == rgb(base.subsurface(r)), (tx, ty)
    finally:
        game.close()
        ref_game.close()


def test_hall_same_seed_same_image():
    g1, r1 = start_run(2)
    g2, r2 = start_run(2)
    try:
        assert rgb(r1.floor_image) == rgb(r2.floor_image)
    finally:
        g1.close()
        g2.close()


# ── Myrkur ───────────────────────────────────────────
@pytest.mark.slow
def test_dark_cat_nothing_on_main_layer_only_near_eyes_on_emissive():
    game, run, boss = fight()
    try:
        show = show_of(run)
        hall = run.floor.boss_room
        player = run.player
        far = Vector2((hall.x + 1.5) * TILE, (hall.y + hall.h - 1.5) * TILE)
        if (far - player.pos).length() < 250:
            far = Vector2((hall.x + hall.w - 1.5) * TILE, (hall.y + hall.h - 1.5) * TILE)
        place(boss, far)
        boss.fsm.set_state("idle")
        frame(game, 2)
        cam = run.camera.offset(1.0)
        checked = 0
        size = (run.floor.w * TILE, run.floor.h * TILE)
        for _ in range(40):
            frame(game)
            if boss.lit or boss.show_sprite() or boss.hidden or not boss.seen():
                continue
            main = layer(size)
            boss.draw(main, (0, 0), 1.0)
            show.draw_over(main, (0, 0), 1.0)
            assert pixels(main) == {}
            em = layer(size, alpha=False)
            show.draw_emissive(em, (0, 0), 1.0)
            px = pixels(em, alpha=False)
            _, (bx, by), rects = show.eye_spots(boss)
            centers = [(bx + r.centerx, by + r.centery) for r in rects]
            assert centers
            for (x, y) in px:
                assert min(math.hypot(x - cx, y - cy) for cx, cy in centers) \
                    <= sj.EYE_REACH_PX, (x, y)
            checked += 1
        assert checked >= 10
        assert cam is not None
    finally:
        game.close()


def test_dark_trail_follows_moving_eyes():
    game, run, boss = fight()
    try:
        show = show_of(run)
        hall = run.floor.boss_room
        place(boss, ((hall.x + 2.5) * TILE, (hall.y + hall.h - 2.5) * TILE))
        boss.fsm.set_state("idle")
        seen = 0
        for _ in range(40):
            frame(game)
            if not boss.show_sprite() and boss.moving:
                seen = max(seen, len(show.trail))
        assert 2 <= seen <= sj.TRAIL_KEEP
    finally:
        game.close()


# ── Upplýstur og Blossi ──────────────────────────────
def _light_pixels(img, color):
    c = pygame.Color(color)
    w, h = img.get_size()
    left = right = top = bottom = 0
    for y in range(h):
        for x in range(w):
            p = img.get_at((x, y))
            if p.a and (p.r, p.g, p.b) == (c.r, c.g, c.b):
                if x < w // 2:
                    left += 1
                else:
                    right += 1
                if y < h // 2:
                    top += 1
                else:
                    bottom += 1
    return left, right, top, bottom


@pytest.mark.parametrize("flip", [False, True])
def test_gloss_on_the_side_of_the_light(flip):
    a = Entity.assets
    r = jk.fur_image(a, "jolakottur", flip, (1, -1), False)
    l = jk.fur_image(a, "jolakottur", flip, (-1, 1), False)
    rl, rr, rt, rb = _light_pixels(r, jk.GLOSS_RIM)
    ll, lr, lt, lb = _light_pixels(l, jk.GLOSS_RIM)
    assert rr > rl and rt > rb
    assert ll > lr and lb > lt
    eyes = a.sprite("jolakottur", flip=flip, eyes=True)
    for img in (r, l):          # augun óbreytt
        for y in range(eyes.get_height()):
            for x in range(eyes.get_width()):
                if eyes.get_at((x, y)).a:
                    assert img.get_at((x, y)) == eyes.get_at((x, y))


def test_lit_cat_uses_gloss_toward_light():
    world = tbp.make_world(player_pos=(300, tbp.CY), lamp=False)
    c = Jolakottur(world, Vector2(200, tbp.CY))
    c.skip_intro()
    world.lightmap.add_light((260, tbp.CY - 30), 120, LAMP["color"], kind="lamp")
    tbp.step(world, c)
    assert c.lit and c.gloss_dir() == (1, -1)
    assert c.sprite_image() is jk.fur_image(Entity.assets, "jolakottur", c.facing == -1,
                                            (1, -1), False)


def test_flare_shows_outline_briefly():
    world = tbp.make_world(player_pos=(300, tbp.CY), lamp=False)
    c = Jolakottur(world, Vector2(120, tbp.CY))
    c.skip_intro()
    tbp.step(world, c)
    colors = {tuple(pygame.Color(x))[:3] for x in jk.FLARE_OUTLINE_COLORS}

    def outline_px():
        em = layer((640, 360))
        c.draw_emissive(em, (0, 0), 1.0)
        return [p for p, col in pixels(em).items() if col in colors]

    assert not outline_px()
    c.on_flare()
    tbp.step(world, c)
    assert len(outline_px()) > 60
    tbp.step(world, c, int(jk.FLARE_OUTLINE_MS / (FIXED_DT * 1000)) + 2)
    assert c.revealed and not outline_px()


def test_ruffled_from_phase_2():
    world = tbp.make_world(lamp=True)
    c = Jolakottur(world, Vector2(120, tbp.CY))
    c.skip_intro()
    tbp.step(world, c)
    calm = c.sprite_image()
    c.phase = 2
    rough = c.sprite_image()
    assert rough is not calm
    n_calm = sum(1 for y in range(calm.get_height()) for x in range(calm.get_width())
                 if calm.get_at((x, y)).a)
    n_rough = sum(1 for y in range(rough.get_height()) for x in range(rough.get_width())
                  if rough.get_at((x, y)).a)
    assert n_rough > n_calm                 # tennt útlína stendur út


# ── Árásir ───────────────────────────────────────────
def _until(game, cond, limit=300):
    for _ in range(limit):
        frame(game)
        if cond():
            return True
    return False


@pytest.mark.parametrize("pattern", ["pounce", "claw", "hiss"])
def test_attack_effects_once(pattern):
    game, run, boss = fight()
    try:
        show = show_of(run)
        c = Vector2(run.floor.boss_room.center_px())
        place(run.player, c + Vector2(30, 0))
        place(boss, c - Vector2(10, 0))
        protect(run)
        force(boss, pattern)
        assert show.counts[pattern] == 0
        assert _until(game, lambda: boss.fsm.state == "active")
        frame(game, 2)
        assert show.counts[pattern] == 1
        if pattern == "claw":
            assert len(show.claws) == 3
        if pattern == "hiss":
            assert any(p[8] == sj.L_EMIT for p in show.parts)
        assert _until(game, lambda: boss.fsm.state in ("idle", "recover"))
        if pattern == "pounce":
            assert show.counts["jump"] >= 1 and show.counts["land"] == show.counts["jump"]
        assert _until(game, lambda: boss.fsm.state == "idle")
        assert show.counts[pattern] == 1
    finally:
        game.close()


def test_snuff_smoke_from_snuffed_brazier():
    game, run, boss = fight()
    try:
        show = show_of(run)
        boss.phase = 3
        run.hall_braziers()[0].ignite()
        frame(game, 2)
        force(boss, "snuff")
        assert _until(game, lambda: boss.fsm.state == "recover")
        frame(game, 2)
        assert show.counts["snuff"] == 1 and show.counts["smoke"] == 1
    finally:
        game.close()


# ── Dauði ────────────────────────────────────────────
def test_remains_on_floor_image_after_boss_is_gone():
    game, run, boss = fight()
    try:
        show = show_of(run)
        c = Vector2(run.floor.boss_room.center_px())
        place(boss, c + Vector2(-60, 30))
        place(run.player, c + Vector2(-20, 30))
        frame(game)
        before = run.floor_image.copy()
        boss.hp = 1
        run.collision.deal_damage(boss, 5, source=run.player)
        assert _until(game, lambda: not boss.alive, limit=800)
        frame(game, 2)
        assert show.counts["remains"] == 1 and show.counts["death"] == 1
        p = show.remains_pos
        r = pygame.Rect(int(p.x) - 20, int(p.y) - 16, 40, 32)
        assert rgb(run.floor_image.subsurface(r)) != rgb(before.subsurface(r))
    finally:
        game.close()


# ── Engin spilun breytist ────────────────────────────
def _simulate(classes):
    game, run, boss = fight(classes=classes)
    try:
        run.hall_braziers()[0].ignite()
        log = []
        for i in range(SIM_STEPS):
            protect(run)
            if i in (400, 1100):
                run.collision.deal_damage(boss, boss.hp - (700 if i == 400 else 300),
                                          source=run.player)
            frame(game)
            log.append((boss.fsm.state, boss.pattern, boss.phase, boss.hp,
                        round(boss.pos.x, 3), round(boss.pos.y, 3)))
        return log, run.rng.getstate()
    finally:
        game.close()


def test_gameplay_identical_with_and_without_addon():
    with_log, with_rng = _simulate((DetailAddon, JolakotturShow))
    without_log, without_rng = _simulate((DetailAddon,))
    assert with_log == without_log
    assert with_rng == without_rng
    assert {s[2] for s in with_log} == {1, 2, 3}


# ── Afköst ───────────────────────────────────────────
def test_no_new_surfaces_per_frame():
    game, run, boss = fight()
    try:
        frame(game, 240)
        n = sj.alloc_count()
        k = len(sj._HALO_CACHE)
        frame(game, 240)
        assert sj.alloc_count() == n
        assert len(sj._HALO_CACHE) == k
        # X30 (V33): kötturinn hefur nú sjö grid og hvert á eigin tilbrigði í cache;
        # mörkin á grid eru þau sömu og áður (voru reiknuð fyrir eitt grid: 32)
        grids = {f for fs in anim.FRAMESETS["jolakottur"].values() for f in fs} | {"jolakottur"}
        assert jk.fur_cache_size() <= ((4 * 2 * 2 + 2 * 2 * len(jk.FLARE_OUTLINE_COLORS))
                                       * len(grids) + 8)
    finally:
        game.close()
