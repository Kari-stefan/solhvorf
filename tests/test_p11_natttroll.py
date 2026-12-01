# tests/test_p11_natttroll.py: P11 · Nátttröllið sem atriði (POLISH.md U5)
import pygame
import pytest
from pygame.math import Vector2

import test_boss_phases as tbp
from solhvorf import addons
from solhvorf.addons import addon_name, discover
from solhvorf.addons import show_natttroll as show
from solhvorf.addons.detail import DetailAddon
from solhvorf.addons.show_natttroll import ShowNatttroll
from solhvorf.config import BOSSES, FIXED_DT, TILE, VIEW, WORLD
from solhvorf.entities.bosses import natttroll as troll_mod
from solhvorf.entities.entity import Entity
from solhvorf.render import anim
from solhvorf.render.assets import AssetFactory
from solhvorf.world.floor import T_FLOOR

SEED = WORLD["fallback_seed"]
CFG = BOSSES["natttroll"]
EYE = (0xFF, 0xB3, 0x47)
MS = FIXED_DT * 1000.0


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


@pytest.fixture
def assets():
    old = Entity.assets
    Entity.assets = AssetFactory()
    yield Entity.assets
    Entity.assets = old


def start_run(biome=1, test_room=False, classes=(DetailAddon, ShowNatttroll), seed=SEED):
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True, save_path=None, audio=False)
    run = RunState(game)
    game.stack.switch(run, seed=seed, biome_index=biome, test_room=test_room,
                      addon_classes=classes)
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0
    return game, run


def show_of(run):
    return run.addons.get("show_natttroll")


def rgb(surf):
    return pygame.image.tobytes(surf, "RGB")


def blank(alpha=False):
    if alpha:
        s = pygame.Surface(VIEW, pygame.SRCALPHA)
        s.fill((0, 0, 0, 0))
    else:
        s = pygame.Surface(VIEW)
        s.fill((0, 0, 0))
    return s


def tile_bytes(surf, tx, ty):
    return pygame.image.tobytes(surf.subsurface((tx * TILE, ty * TILE, TILE, TILE)), "RGB")


def fight(game, run, skip=True):
    run.ctx.seals = 99
    run._debug_boss()
    game.step_frame(FIXED_DT, [])
    boss = run.boss
    assert boss is not None and boss.boss_id == "natttroll"
    if skip:
        boss.skip_intro()
    return boss


def protect(run):
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def opaque_pixels(surf):
    out = []
    w, h = surf.get_size()
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if c.a:
                out.append((c.r, c.g, c.b))
    return out


def lit_pixels(surf):
    out = []
    w, h = surf.get_size()
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if c.r or c.g or c.b:
                out.append(((x, y), (c.r, c.g, c.b)))
    return out


# ── Viðbótin ──────────────────────────────────────
def test_discovered_as_show_natttroll():
    found = discover()
    assert ShowNatttroll in found
    assert addon_name(ShowNatttroll) == "show_natttroll"
    assert DetailAddon.order < ShowNatttroll.order


@pytest.mark.parametrize("biome,test_room", [(2, False), (3, False), (1, True)])
def test_does_nothing_elsewhere(biome, test_room):
    g1, r1 = start_run(biome, test_room, classes=(DetailAddon,))
    g2, r2 = start_run(biome, test_room)
    try:
        a = show_of(r2)
        assert not a.active and not a.baked and a.bake_count == 0
        assert rgb(r1.floor_image) == rgb(r2.floor_image)
        for _ in range(30):
            r2.update(FIXED_DT)
        for hook in (a.draw_floor, a.draw_over, a.draw_emissive):
            s = blank()
            hook(s, (0, 0), 1.0)
            assert rgb(s) == rgb(blank())
        assert a.effects == []
    finally:
        g1.close()
        g2.close()


# ── Salurinn ──────────────────────────────────────
def test_hall_bake_changes_hall_but_not_braziers_gate_or_hazards():
    g1, r1 = start_run(classes=(DetailAddon,))
    g2, r2 = start_run()
    try:
        assert show_of(r2).baked
        assert rgb(r1.floor.surface) == rgb(r2.floor.surface)        # floor.surface ósnert
        fl = r2.floor
        hall = fl.boss_room
        hall_px = pygame.Rect(hall.x * TILE, hall.y * TILE, hall.w * TILE, hall.h * TILE)
        a = r1.floor_image.subsurface(hall_px)
        b = r2.floor_image.subsurface(hall_px)
        assert rgb(a) != rgb(b)
        changed = sum(1 for ty in range(hall.y, hall.y + hall.h)
                      for tx in range(hall.x, hall.x + hall.w)
                      if tile_bytes(r1.floor_image, tx, ty) != tile_bytes(r2.floor_image, tx, ty))
        assert changed >= 40
        keep = set(hall.braziers)
        keep |= {fl.tile_at(b.pos) for b in r2.hall_braziers()}
        keep |= {t for pair in hall.doors for t in pair}
        hazards = 0
        for ty in range(hall.y - 2, hall.y + hall.h + 2):
            for tx in range(hall.x - 2, hall.x + hall.w + 2):
                if fl.in_bounds(tx, ty) and fl.tiles[ty][tx] not in (T_FLOOR, 0):
                    keep.add((tx, ty))
                    hazards += 1
        assert hazards >= 3 and len(hall.braziers) == 4
        for (tx, ty) in keep:
            assert tile_bytes(r1.floor_image, tx, ty) == tile_bytes(r2.floor_image, tx, ty), \
                (tx, ty)
        # ekkert utan salarins (+2 tiles) breytist
        region = pygame.Rect((hall.x - 2) * TILE, (hall.y - 2) * TILE,
                             (hall.w + 4) * TILE, (hall.h + 4) * TILE)
        merged = r1.floor_image.copy()
        merged.blit(r2.floor_image, region, region)
        assert rgb(merged) == rgb(r2.floor_image)
    finally:
        g1.close()
        g2.close()


def test_hall_bake_same_seed_same_image():
    g1, r1 = start_run()
    g2, r2 = start_run()
    try:
        assert rgb(r1.floor_image) == rgb(r2.floor_image)
    finally:
        g1.close()
        g2.close()


# ── Innkoma ───────────────────────────────────────
def test_intro_times_unchanged():
    assert CFG["intro_ms"] == 3200
    world = tbp.make_world()
    t = tbp.make_troll(world, intro=True)
    n = 0
    while t.fsm.state == "intro":
        tbp.step(world, t)
        n += 1
    assert n == tbp.steps_for(CFG["intro_ms"]) or n == tbp.steps_for(CFG["intro_ms"]) + 1


def _draw_troll(t):
    body, em = blank(alpha=True), blank()
    t.draw(body, (0, 0), 1.0)
    t.draw_emissive(em, (0, 0), 1.0)
    return body, em


def test_intro_eyes_kindle_before_card_and_body_is_dark(assets):
    world = tbp.make_world()
    t = tbp.make_troll(world, intro=True)
    tbp.step(world, t, tbp.steps_for(900))
    body, em = _draw_troll(t)
    assert lit_pixels(em) == []                     # augun ekki kviknuð
    assert opaque_pixels(body)
    tbp.step(world, t, tbp.steps_for(800))          # ~1700 ms < 2200 (nafnspjald)
    assert t.fsm.time_ms < 2200
    body, em = _draw_troll(t)
    eyes = [c for _, c in lit_pixels(em) if c == EYE]
    assert len(eyes) >= 4
    dark = opaque_pixels(body)
    mean_dark = sum(lum(c) for c in dark) / len(dark)
    tbp.step(world, t, tbp.steps_for(1700))
    assert t.fsm.state != "intro"
    body, _ = _draw_troll(t)
    lit = opaque_pixels(body)
    mean_lit = sum(lum(c) for c in lit) / len(lit)
    assert mean_dark < 0.6 * mean_lit


# ── Dagar uppi ────────────────────────────────────
def _changed_px(a, b):
    ra, rb = pygame.image.tobytes(a, "RGBA"), pygame.image.tobytes(b, "RGBA")
    return sum(1 for i in range(0, len(ra), 4) if ra[i:i + 4] != rb[i:i + 4])


def test_daybreak_beam_and_stone_spreads_then_normal():
    from solhvorf.scenes.base import tap
    game, run = start_run()
    try:
        boss = fight(game, run)
        a = show_of(run)
        c = Vector2(run.floor.boss_room.center_px())
        for _ in range(5):
            game.step_frame(FIXED_DT, [])
        protect(run)
        boss.pos = c + Vector2(0, -30)
        boss.prev_pos = Vector2(boss.pos)
        tbp.force(boss, "charge")
        for _ in range(300):
            protect(run)
            game.step_frame(FIXED_DT, [])
            if boss.fsm.state == "recover":
                break
        boss.pos = c + Vector2(0, -30)
        boss.prev_pos = Vector2(boss.pos)
        run.player.pos = c + Vector2(-6, 4)
        run.player.prev_pos = Vector2(run.player.pos)
        run._last_tile = None
        tap(game, "q")
        for _ in range(60):
            if boss.daybreak:
                break
            protect(run)
            game.step_frame(FIXED_DT, [])
        assert boss.daybreak
        base = Entity.assets.sprite(boss.sprite, flip=boss.facing == -1)
        counts = []
        for _ in range(8):
            run.update(FIXED_DT)
            if boss.hit_flash_ms <= 0:
                counts.append(_changed_px(boss.sprite_image(), base))
        assert counts[-1] > counts[0] > 0 or (counts[0] == 0 and counts[-1] > 0)
        assert counts == sorted(counts)
        # ljósgeisli á emissive yfir tröllinu
        em = blank()
        cam = run.camera.offset()
        a.draw_emissive(em, cam, 1.0)
        top = int(boss.pos.y - cam[1]) - 40
        above = [p for p, col in lit_pixels(em) if p[1] < top
                 and abs(p[0] - (boss.pos.x - cam[0])) < 40]
        assert len(above) > 100
        # þegar vankið endar er teikningin eins og venjulega (1. fasi)
        for _ in range(400):
            run.update(FIXED_DT)
            if not boss.daybreak:
                break
        assert not boss.daybreak and boss.fsm.state != "recover"
        boss.hit_flash_ms = 0
        img = boss.sprite_image()
        # V33: ramminn fylgir stöðunni (var: assets.sprite(boss.sprite, …))
        base = Entity.assets.sprite(boss.frame_name(), flip=boss.facing == -1)
        assert pygame.image.tobytes(img, "RGBA") == pygame.image.tobytes(base, "RGBA")
        assert any(e.kind == "debris" for e in a.effects)          # steinskelin brotnar af
    finally:
        game.close()


# ── Fasar ─────────────────────────────────────────
def _hold(t):
    t.fsm.add("hold", update=lambda dt: None)
    t.fsm.set_state("hold")


def _glow_count(t):
    em = blank()
    t.draw_emissive(em, (0, 0), 1.0)
    return len([1 for _, c in lit_pixels(em) if c != EYE])


def test_phase3_has_more_glowing_pixels_than_phase1(assets):
    world = tbp.make_world()
    t1 = tbp.make_troll(world, pos=(120, tbp.CY))
    tbp.step(world, t1, 2)
    _hold(t1)
    t3 = tbp.make_troll(world, pos=(120, tbp.CY))
    t3.hp = 200
    for _ in range(400):
        tbp.step(world, t3)
        if t3.phase == 3 and t3.fsm.state == "idle":
            break
    assert t3.phase == 3
    _hold(t3)
    t3.anim_ms = t1.anim_ms = 0.0
    g1 = max(_glow_count(t1) for _ in range(1))
    g3 = _glow_count(t3)
    assert g1 == 0 or g3 > g1
    assert g3 > g1 + 20


# ── Dauði ─────────────────────────────────────────
def test_death_leaves_rubble_heap_on_floor_image_and_draws_nothing_after():
    game, run = start_run()
    try:
        boss = fight(game, run)
        a = show_of(run)
        for _ in range(5):
            game.step_frame(FIXED_DT, [])
        before = run.floor_image.copy()
        pos = Vector2(boss.pos)
        boss.hp = 1
        run.collision.deal_damage(boss, 50)
        assert boss.dead
        for _ in range(600):
            protect(run)
            run.update(FIXED_DT)
            if not boss.alive and run.boss is None:
                break
        run.update(FIXED_DT)
        assert not boss.alive and a.death is None and a.heap_baked is not None
        x, y = int(pos.x), int(pos.y + boss.radius)
        r = pygame.Rect(x - 30, y - 30, 60, 36)
        assert rgb(before.subsurface(r)) != rgb(run.floor_image.subsurface(r))
        after = run.floor_image.copy()
        for _ in range(30):
            run.update(FIXED_DT)
        assert rgb(after) == rgb(run.floor_image)        # bökuð einu sinni
        for _ in range(60):
            run.update(FIXED_DT)
        assert a.effects == []
        for hook in (a.draw_floor, a.draw_over, a.draw_emissive):
            s = blank()
            hook(s, run.camera.offset(), 1.0)
            assert rgb(s) == rgb(blank())
    finally:
        game.close()


# ── Engin spilun breytist ─────────────────────────
def _simulate(classes):
    game, run = start_run(classes=classes)
    try:
        boss = fight(game, run)
        trace = []
        for i in range(2000):
            protect(run)
            if i == 700:
                boss.hp = 500
            if i == 1300:
                boss.hp = 200
            game.step_frame(FIXED_DT, [])
            trace.append((boss.fsm.state, boss.hp, round(boss.pos.x, 3), round(boss.pos.y, 3),
                          boss.pattern, boss.phase, boss.daybreak,
                          round(run.player.pos.x, 3), round(run.player.pos.y, 3)))
        return trace, run.rng.getstate()
    finally:
        game.close()


def test_gameplay_identical_with_and_without_addon():
    t0, rng0 = _simulate((DetailAddon,))
    t1, rng1 = _simulate((DetailAddon, ShowNatttroll))
    assert len(t0) == 2000
    assert {s[1] for s in t0} >= {500, 200}
    assert t0 == t1
    assert rng0 == rng1


# ── Engin ný Surface per ramma ────────────────────
def test_no_new_surfaces_in_steady_state():
    game, run = start_run()
    try:
        boss = fight(game, run)
        boss.hp = 200
        for _ in range(400):
            protect(run)
            game.step_frame(FIXED_DT, [])
            if boss.phase == 3 and boss.fsm.state == "idle":
                break
        _hold(boss)
        for _ in range(150):
            protect(run)
            game.step_frame(FIXED_DT, [])
        built = anim.build_count()
        made = [show.alloc_count(), troll_mod.alloc_count()]
        for _ in range(150):
            protect(run)
            game.step_frame(FIXED_DT, [])
        assert [show.alloc_count(), troll_mod.alloc_count()] == made
        assert anim.build_count() == built
    finally:
        game.close()
