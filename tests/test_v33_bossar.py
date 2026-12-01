# tests/test_v33_bossar.py: V33 · Bossarnir þrír fá teiknaða ramma (PLAN-V3.md, V33)
import pygame
import pytest
from pygame.math import Vector2

from solhvorf import content
from solhvorf.config import COLORS, FIXED_DT
from solhvorf.content.packs import v33_bossar as pack
from solhvorf.entities.bosses import Jolakottur
from solhvorf.entities.bosses import gryla as gr
from solhvorf.entities.bosses import jolakottur as jk
from solhvorf.entities.bosses import natttroll as nt
from solhvorf.entities.bosses.base import RECOVER_FRAME_MS
from solhvorf.entities.entity import Entity
from solhvorf.qa import siege as sg
from solhvorf.render import anim
from solhvorf.render.assets import AssetFactory
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import boss_hall, force_pattern, protect, step
from solhvorf.sprites import EXTRA_SPRITES, SPRITES

import test_boss_phases as tbp

content.ensure_loaded()

BOSS_IDS = ("natttroll", "jolakottur", "gryla")
BIOME = {"natttroll": 1, "jolakottur": 2, "gryla": 3}
WALK = {"natttroll": ("natttroll_step_0", "natttroll_step_1"),
        "jolakottur": ("jolakottur_walk_0", "jolakottur_walk_1"),
        "gryla": ("gryla_walk_0", "gryla_walk_1")}
# Taflan í pakkalýsingunni: mynstur -> (aðdragandi, árás, fyrstu 140 ms hvíldar);
# None = grunngridið (eða gönguramminn ef Bossinn er á ferð).
TABLE = {
    "natttroll": {
        "slam": ("natttroll_slam_up", "natttroll_slam_down", "natttroll_slam_down"),
        "boulders": ("natttroll_throw", None, None),
        "charge": ("natttroll_charge", "natttroll_charge", None),
        "roar": ("natttroll_roar", "natttroll_roar", None),
    },
    "jolakottur": {
        "pounce": ("jolakottur_crouch", "jolakottur_leap", "jolakottur_crouch"),
        "snuff": ("jolakottur_crouch", "jolakottur_leap", "jolakottur_crouch"),
        "claw": ("jolakottur_claw", "jolakottur_claw", None),
        "hiss": ("jolakottur_hiss", "jolakottur_hiss", None),
    },
    "gryla": {
        "sack": ("gryla_sack_back", "gryla_sack_swing", "gryla_sack_swing"),
        "ladles": ("gryla_ladle", "gryla_ladle", None),
        "stomp": ("gryla_stomp_up", "gryla_stomp_down", None),
    },
}
CYCLE = {"natttroll": "slam", "jolakottur": "pounce", "gryla": "sack"}


@pytest.fixture(autouse=True)
def _assets():
    """Prófin skilja ekki eftir myndir í sameiginlegu cache (anim, Entity.assets) sem
    önnur próf í sama ferli mæla."""
    prev = Entity.assets
    Entity.assets = prev or AssetFactory()
    yield
    Entity.assets = prev
    anim.clear_cache()
    for cache in (jk._fur_cache, jk._outline_cache, jk._red_eyes_cache, nt._variants,
                  gr._BURN_CACHE):
        cache.clear()


def _base_of(name):
    return next(b for b in BOSS_IDS if name.startswith(b + "_"))


def _count(grid):
    return sum(1 for r in grid for c in r if c != ".")


def _widest(grid):
    best = 0
    for r in grid:
        idx = [i for i, c in enumerate(r) if c != "."]
        if idx:
            best = max(best, idx[-1] - idx[0] + 1)
    return best


# ── Gridin ────────────────────────────────────────
def test_20_grids_shape_letters_and_eyes():
    names = set(pack.GRIDS)
    expected = {n for frames in WALK.values() for n in frames}
    expected |= {n for t in TABLE.values() for row in t.values() for n in row if n}
    assert names == expected and len(names) == 20
    for name, data in pack.GRIDS.items():
        assert EXTRA_SPRITES[name] is data and name not in SPRITES
        base = SPRITES[_base_of(name)]
        grid, bgrid = data["grid"], base["grid"]
        assert len(grid) == 48 and all(len(r) == 48 for r in grid), name
        assert data["eye"] == base["eye"], name
        assert sum(r.count("*") for r in grid) == sum(r.count("*") for r in bgrid), name
        letters = set("".join(bgrid)) | {"."}
        assert set("".join(grid)) <= letters, name
        # útlimir færast en hverfa ekki
        assert abs(_count(grid) / _count(bgrid) - 1.0) <= 0.12, name
        assert _widest(grid) >= 0.8 * _widest(bgrid), name
    # rammasettin vísa aðeins í grid sem eru til
    for boss in BOSS_IDS:
        for frames in anim.FRAMESETS[boss].values():
            for f in frames:
                assert f in SPRITES or f in EXTRA_SPRITES


def test_walk_frames_share_upper_rows():
    for boss, frames in WALK.items():
        base = SPRITES[boss]["grid"]
        for name in frames:
            assert pack.GRIDS[name]["grid"][:28] == base[:28], name
        assert anim.FRAMESETS[boss]["walk"] == (boss, frames[0], boss, frames[1])


# ── Rammaval í alvöru sal ─────────────────────────
def _expected(boss_id, boss):
    """Ramminn sem taflan segir til um í stöðu Bossins núna; None: grunngrid/ganga."""
    state = boss.fsm.state
    row = TABLE[boss_id].get(boss.pattern)
    if boss.dead or row is None or getattr(boss, "dazed", False) \
            or getattr(boss, "daybreak", False):
        return None
    if state == "telegraph":
        if boss_id == "natttroll" and boss.pattern == "slam" \
                and boss.fsm.time_ms / boss.tele_ms < nt.SLAM_RISE_FROM:
            return None
        return row[0]
    if state == "active":
        return row[1]
    if state == "recover" and boss.fsm.time_ms < RECOVER_FRAME_MS:
        return row[2]
    return None


@pytest.mark.parametrize("boss_id", BOSS_IDS)
def test_frame_follows_state(boss_id):
    game = _new_game()
    try:
        run, boss = boss_hall(game, biome=BIOME[boss_id])
        seen = set()
        for pattern in TABLE[boss_id]:
            step(game, 2)
            protect(run)
            boss.hp = boss.max_hp
            force_pattern(boss, pattern)
            was_recover = False
            for _ in range(600):
                protect(run)
                step(game)
                if boss.fsm.state == "recover":
                    was_recover = True
                frame = boss.frame_name()
                want = _expected(boss_id, boss)
                if want is None:
                    allowed = {boss_id} | (set(WALK[boss_id]) if boss.moving else set())
                    assert frame in allowed, (pattern, boss.fsm.state, frame)
                else:
                    assert frame == want, (pattern, boss.fsm.state, boss.fsm.time_ms, frame)
                    seen.add(frame)
                assert boss.sprite == boss_id
                if was_recover and boss.fsm.state not in ("recover", "active", "telegraph"):
                    break
        must = {n for row in TABLE[boss_id].values() for n in row if n}
        assert seen == must
    finally:
        game.close()


@pytest.mark.parametrize("boss_id", BOSS_IDS)
def test_three_grids_per_attack_cycle(boss_id):
    game = _new_game()
    try:
        run, boss = boss_hall(game, biome=BIOME[boss_id])
        step(game, 2)
        protect(run)
        force_pattern(boss, CYCLE[boss_id])
        frames = []
        seen_recover = False
        for _ in range(600):
            protect(run)
            step(game)
            frames.append(boss.frame_name())
            seen_recover = seen_recover or boss.fsm.state == "recover"
            if seen_recover and boss.fsm.state == "idle":
                break
        assert seen_recover
        assert len(set(frames)) >= 3, set(frames)
    finally:
        game.close()


# ── Óupplýstur Jólaköttur ─────────────────────────
def _pixels(surf):
    w, h = surf.get_size()
    out = {}
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if c.a:
                out[(x, y)] = (c.r, c.g, c.b)
    return out


def test_unlit_cat_frames_only_eyes():
    world = tbp.make_world(player_pos=(300, tbp.CY), lamp=False)
    c = Jolakottur(world, Vector2(150, tbp.CY))
    c.skip_intro()
    tbp.step(world, c)
    assert not c.lit and not c.show_sprite()
    eye = pygame.Color(SPRITES["jolakottur"]["eye"])
    eye_colors = {(eye.r, eye.g, eye.b), tuple(pygame.Color(COLORS["danger"]))[:3]}
    names = {"jolakottur"} | {f for fs in anim.FRAMESETS["jolakottur"].values() for f in fs}
    assert len(names) == 7
    for name in sorted(names):
        for facing in (1, -1):
            c.frame_name = lambda n=name: n
            c.facing = facing
            main = pygame.Surface((640, 360), pygame.SRCALPHA)
            main.fill((0, 0, 0, 0))
            c.draw(main, (0, 0), 1.0)
            assert _pixels(main) == {}, name           # ekkert á aðallagið, ekki skuggi
            em = pygame.Surface((640, 360), pygame.SRCALPHA)
            em.fill((0, 0, 0, 0))
            c.draw_emissive(em, (0, 0), 1.0)
            px = _pixels(em)
            stars = sum(r.count("*") for r in (pack.GRIDS.get(name)
                                               or SPRITES[name])["grid"])
            assert px and set(px.values()) <= eye_colors, name
            assert len(px) <= stars * 2, name           # aðeins augnapixlar (með kremju)


# ── Grunngridið helst ─────────────────────────────
def test_daybreak_and_intro_use_base_grid():
    world = tbp.make_world()
    t = tbp.make_troll(world, intro=True)
    for _ in range(30):
        tbp.step(world, t)
        assert t.fsm.state == "intro" and t.frame_name() == "natttroll"
    t.skip_intro()
    tbp.force(t, "charge")
    for _ in range(400):
        tbp.step(world, t)
        if t.fsm.state == "recover":
            break
    assert t.fsm.state == "recover"
    t.daybreak = True
    assert t.frame_name() == "natttroll"
    t.daybreak = False
    t.start_transition()
    assert t.fsm.state == "transition" and t.frame_name() == "natttroll"
    t.die()
    assert t.frame_name() == "natttroll"
    # vönkuð Grýla notar áfram hendur fyrir augum
    game = _new_game()
    try:
        run, g = boss_hall(game, biome=3)
        g.dazed = True
        g.hit_flash_ms = 0
        assert g.frame_name() == "gryla"
        assert g.sprite_image() is Entity.assets.sprite(gr.DAZED_SPRITE,
                                                        flip=g.facing == -1, white=False)
    finally:
        game.close()


# ── Engin ný Surface eftir upphitun ───────────────
def _caches():
    a = Entity.assets
    return (len(a._sprites), anim.build_count(), nt.alloc_count(), jk.fur_cache_size(),
            len(jk._red_eyes_cache), len(gr._BURN_CACHE))


@pytest.mark.parametrize("boss_id", BOSS_IDS)
def test_no_new_surface_after_warmup(boss_id):
    """Umsátur (V06): 600 rammar upphitun, svo 600 rammar þar sem Bossinn er teiknaður
    aftur í hverjum ramma í sömu stöðu og leikurinn teiknaði hann: myndir rammanna koma
    úr cache (assets, anim og cache Bossanna), engin ný Surface."""
    game = _new_game()
    try:
        run, boss = boss_hall(game, biome=BIOME[boss_id])
        bot = sg.SiegeBot(BIOME[boss_id])
        main = pygame.Surface((640, 360), pygame.SRCALPHA)
        em = pygame.Surface((640, 360), pygame.SRCALPHA)
        frames = set()
        for i in range(1200):
            protect(run)
            if boss.hp < boss.max_hp // 3:           # umsátur: Bossinn lifir
                boss.hp = boss.max_hp // 3
            step(game, 1, bot.events(i, overlay=False, game=game))
            if i < 600:
                continue
            frames.add(boss.frame_name())
            cam = run.camera.offset(1.0)
            before = _caches()
            boss.draw(main, cam, 1.0)
            boss.draw_emissive(em, cam, 1.0)
            assert _caches() == before, (i, boss.fsm.state, boss.frame_name())
        assert len(frames) >= 3, frames
    finally:
        game.close()


# ── Rökfræðin óbreytt ─────────────────────────────
def _plain(v):
    """Gildi atburðar sem bera má saman milli keyrslna (hlutir: nafn klasans)."""
    if v is None or isinstance(v, (str, int, float, bool)):
        return v
    if isinstance(v, Vector2):
        return (round(v.x, 4), round(v.y, 4))
    if isinstance(v, (list, tuple)):
        return tuple(_plain(x) for x in v)
    if isinstance(v, dict):
        return tuple(sorted((str(k), _plain(x)) for k, x in v.items()))
    return type(v).__name__


def _trace(steps):
    from solhvorf.game import Game
    game = Game(headless=True)
    log = []
    emit = game.events.emit

    def rec(event, **data):
        log.append((event, _plain(data)))
        return emit(event, **data)

    game.events.emit = rec
    assert game.run(smoke_steps=steps) == 0
    return log


def test_logic_unchanged():
    full = _trace(1800)
    saved = {b: anim.FRAMESETS.pop(b) for b in BOSS_IDS}
    try:
        empty = _trace(1800)
    finally:
        anim.FRAMESETS.update(saved)
    assert full == empty
