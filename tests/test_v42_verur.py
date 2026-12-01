"""V42 · Verur fá teiknaða ramma (PLAN-V3.md, V42).

Skref 1: rammakerfið, ljósa brúnin og gridin þrjú fyrir Útilegumann. Tegundirnar í
DONE stækka í skrefum 2–4 upp í allar 25 (FRAME_ENEMIES) og gridin í 75.
"""

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import content
from solhvorf.config import ENEMIES, OUTLINE, TILE
from solhvorf.content.packs import v42_verur as pack
from solhvorf.entities.enemies import ENEMY_CLASSES
from solhvorf.entities.enemies.v25_elites import ELITE_CLASSES
from solhvorf.entities.enemies import base as eb
from solhvorf.entities.entity import Entity
from solhvorf.render import anim
from solhvorf.render.assets import AssetFactory
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import (add_enemy, aim, begin_fight, new_run, open_tile_center, protect,
                                  put_player, room_of, step)
from solhvorf.sprites import EXTRA_SPRITES, SPRITES

from test_enemies import CY, make_world
from test_enemies import step as wstep

content.ensure_loaded()

# Allar 25 tegundirnar (75 grid). Elite-verur V25 (og Leppalúði, Elite Hurðaskellis)
# eru búnar til sem Elite úr ELITE_CLASSES.
DONE = eb.FRAME_ENEMIES
ELITE_ONLY = ("leppaludi", "tilberamodir", "gattathefur")
BIOME_OF = {"leppaludi": 3, "kertasnikir": 3}
SUFFIXES = ("_w1", "_tele", "_atk")
MAIN = (640, 360)


@pytest.fixture(autouse=True)
def _assets():
    prev = Entity.assets
    Entity.assets = prev or AssetFactory()
    yield
    Entity.assets = prev
    anim.clear_cache()
    eb._rim_cache.clear()


def _make(kind, world, pos):
    if kind in ELITE_ONLY:
        return ELITE_CLASSES[kind](world, pos, elite=True)
    return ENEMY_CLASSES[kind](world, pos)


def _biome(kind):
    return BIOME_OF.get(kind) or ENEMIES[kind].get("biome") or 1


def _count(grid):
    return sum(1 for r in grid for c in r if c != ".")


def _widest(grid):
    best = 0
    for r in grid:
        idx = [i for i, c in enumerate(r) if c != "."]
        if idx:
            best = max(best, idx[-1] - idx[0] + 1)
    return best


def _base_grid(kind):
    return (SPRITES.get(kind) or EXTRA_SPRITES[kind])


def _layer():
    s = pygame.Surface(MAIN, pygame.SRCALPHA)
    s.fill((0, 0, 0, 0))
    return s


def _pixels(surf):
    w, h = surf.get_size()
    out = {}
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if c.a:
                out[(x, y)] = (c.r, c.g, c.b)
    return out


# ── Gridin ────────────────────────────────────────
def test_75_grids_shape_letters_and_eyes():
    expected = {k + s for k in DONE for s in SUFFIXES}
    assert set(pack.GRIDS) == expected and len(pack.GRIDS) == 75 == 3 * len(DONE)
    for name, data in pack.GRIDS.items():
        assert EXTRA_SPRITES[name] is data and name not in SPRITES
        kind = name.rsplit("_", 1)[0]
        base = _base_grid(kind)
        grid, bgrid = data["grid"], base["grid"]
        assert len(grid) == len(bgrid) and all(len(r) == len(bgrid[0]) for r in grid), name
        assert data["eye"] == base["eye"], name
        assert sum(r.count("*") for r in grid) == sum(r.count("*") for r in bgrid), name
        assert set("".join(grid)) <= set("".join(bgrid)) | {"."}, name
        # útlimir færast en hverfa ekki
        assert abs(_count(grid) / _count(bgrid) - 1.0) <= 0.12, name
        assert _widest(grid) >= 0.8 * _widest(bgrid), name
    for kind in eb.FRAME_ENEMIES:
        assert anim.FRAMESETS[kind] == eb.frameset(kind)


@pytest.mark.parametrize("kind", DONE)
def test_tele_outline_differs_from_idle(kind):
    a = Entity.assets
    idle = a.sprite(kind, outline=False)
    tele = a.sprite(f"{kind}_tele", outline=False)
    w, h = idle.get_size()
    diff = sum(1 for y in range(h) for x in range(w)
               if (idle.get_at((x, y)).a > 0) != (tele.get_at((x, y)).a > 0))
    assert diff >= 6, (kind, diff)


# ── Rammaval ──────────────────────────────────────
def test_frame_follows_state():
    world = make_world(player_x=300)
    e = ENEMY_CLASSES["utilegumadur"](world, (100, CY))
    wstep(world, [e], 20)                    # eftir spawn
    e.fsm.add("hold", update=lambda dt: None)
    e.fsm.set_state("hold")
    wstep(world, [e])
    assert e.frame_name() == "utilegumadur" and e.sprite == "utilegumadur"
    e.fsm.set_state("windup")
    assert e.frame_name() == "utilegumadur_tele"
    e.fsm.set_state("attack")
    assert e.frame_name() == "utilegumadur_atk"
    e.fsm.set_state("recover")
    assert e.frame_name() == "utilegumadur_atk"
    e.fsm.time_ms = eb.FRAME_RECOVER_MS + 1
    assert e.frame_name() == "utilegumadur"
    e.fsm.set_state("windup")
    e.stun(500)
    assert e.frame_name() == "utilegumadur"
    e.stun_ms = 0
    # á ferð: grunngrid og _w1 til skiptis eftir vegalengd, lift og spread 0
    e.fsm.add("walk", update=lambda dt: e.move_dir(Vector2(1, 0), dt, 40))
    e.fsm.set_state("walk")
    names = set()
    stride = anim.STRIDE_PX[anim.WALK]
    for _ in range(60):
        wstep(world, [e])
        want = ("utilegumadur", "utilegumadur_w1")[int(e.anim_dist // stride) % 2]
        assert e.frame_name() == want
        names.add(e.frame_name())
        pose = e.anim_pose()
        assert pose.lift == 0 and pose.spread == 0
    assert names == {"utilegumadur", "utilegumadur_w1"}
    assert e.sprite == "utilegumadur"


def test_missing_grid_falls_back_to_base(monkeypatch):
    world = make_world(player_x=300)
    e = ENEMY_CLASSES["draugur"](world, (100, CY))
    wstep(world, [e], 20)
    e.fsm.set_state("windup")
    assert e.frame_name() == "draugur_tele"
    monkeypatch.setitem(anim.FRAMESETS, "draugur", {"tele": ("draugur_er_ekki_til",)})
    assert e.frame_name() == "draugur"
    assert not e.has_walk_frames()
    monkeypatch.delitem(anim.FRAMESETS, "draugur")
    assert e.frame_name() == "draugur"


# ── Alvöru hæð: aðdragandi → árás → hvíld ─────────
SPOT_DIST = {"utilegumadur": 115}       # skyttur: innan færis (range_min–range_max)
NEAR_DIST = {"tilberamodir": 22,         # kyrrstæð: slær aðeins innan strike_range
             "kertasnikir": 90, "tilberi": 90}   # aðdragandinn sést eftir spawn
LOOK_AWAY = ("gluggagaegir",)           # hreyfist aðeins þegar Sunna snýr frá honum
SPOT_DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1))


def _spot(run, room, kind):
    """Opinn staður í herberginu í SPOT_DIST frá Sunnu (eða 40 px) með sjónlínu; sá
    fyrsti í föstu röðinni SPOT_DIRS sem lendir sem næst fjarlægðinni."""
    from solhvorf.combat.collision import has_los
    if kind in SPOT_DIST:               # skytta: Sunna í horni svo færið komist fyrir
        tiles = sorted(room.interior_tiles(), key=lambda t: (t[0] + t[1], t))
        put_player(run, open_tile_center(run, Vector2((tiles[0][0] + 1.5) * TILE,
                                                      (tiles[0][1] + 1.5) * TILE), room))
    p = Vector2(run.player.pos)
    want = SPOT_DIST.get(kind) or NEAR_DIST.get(kind, 40)
    best = None
    for dx, dy in SPOT_DIRS:
        q = open_tile_center(run, p + Vector2(dx, dy).normalize() * want, room)
        if not has_los(run.floor.is_wall, p, q):
            continue
        err = abs((q - p).length() - want)
        if best is None or err < best[0]:
            best = (err, q)
    assert best is not None
    return best[1]


NO_IFRAMES = ("tilberi", "kertasnikir")   # stela aðeins af Sunnu sem er ekki ósæranleg


@pytest.mark.parametrize("kind", DONE)
def test_three_grids_per_attack_cycle(kind):
    """Á alvöru hæð í bardagaherbergi biome verunnar: aðdragandi (`_tele`), árás (`_atk`)
    og svo hvíld eða ganga; lotan notar minnst þrjú ólík grid."""
    game = _new_game()
    try:
        run = new_run(game, biome=_biome(kind))
        room = room_of(run, "combat")
        director = begin_fight(game, run, room)
        for old in list(director.enemies):
            old.alive = False
        step(game, 2)
        e = add_enemy(run, kind, _spot(run, room, kind), director=director,
                      elite=kind in ELITE_ONLY)
        tele, atk = f"{kind}_tele", f"{kind}_atk"
        frames = []
        after = False
        for _ in range(900):
            protect(run)
            if kind in LOOK_AWAY:
                p = Vector2(run.player.pos)
                aim(game, run, p + (p - e.pos))
            if kind in NO_IFRAMES:
                run.player.iframes_ms = 0.0
                run.player.hp = run.player.max_hp
            step(game)
            frame = e.frame_name()
            frames.append(frame)
            assert e.sprite in (kind, getattr(e, "STONE_SPRITE", kind))
            if not e.alive:
                break
            if tele in frames and atk in frames and frame != atk:      # árásin búin
                after = True
                break
        assert tele in frames and atk in frames and after, set(frames)
        assert frames.index(tele) < frames.index(atk)
        assert len(set(frames)) >= 3, set(frames)
    finally:
        game.close()


# ── Utan ljóss: ekkert á aðallagið, aðeins augu ───
@pytest.mark.parametrize("kind", DONE)
def test_unlit_frames_only_eyes(kind):
    world = make_world(player_x=300, lit=False)
    e = _make(kind, world, (100, CY))
    wstep(world, [e], 20)
    e.fsm.add("hold", update=lambda dt: None)
    e.fsm.set_state("hold")          # engin viðvörun (miðlína o.fl.) á emissive-laginu
    assert not e.lit
    data = _base_grid(kind)
    eye = pygame.Color(data["eye"])
    stars = sum(r.count("*") for r in data["grid"])
    for name in (kind,) + tuple(kind + s for s in SUFFIXES):
        for facing in (1, -1):
            e.frame_name = lambda n=name: n
            e.facing = facing
            main = _layer()
            e.draw(main, (0, 0), 1.0)
            assert _pixels(main) == {}, name
            em = _layer()
            e.draw_emissive(em, (0, 0), 1.0)
            px = _pixels(em)
            if stars:
                assert px and set(px.values()) == {(eye.r, eye.g, eye.b)}, name
                assert len(px) <= stars * (4 if e.elite else 2), name
            else:
                assert px == {}, name


# ── Ljós brún ─────────────────────────────────────
def _rim_px(surf):
    return {p for p, c in _pixels(surf).items() if c == eb.RIM_COLOR}


def test_rim_only_when_lit_not_eyes_not_elite():
    a = Entity.assets
    for player_x, side in ((300, 1), (20, -1)):
        world = make_world(player_x=player_x)
        e = ENEMY_CLASSES["skuggabaldur"](world, (100, CY))
        wstep(world, [e], 20)
        e.fsm.add("hold", update=lambda dt: None)
        e.fsm.set_state("hold")
        e.hit_flash_ms = 0
        assert e.lit and e.rim_side() == side
        main = _layer()
        e.draw(main, (0, 0), 1.0)
        rim = _rim_px(main)
        assert rim
        xs = [x for x, _ in rim]
        body = [x for x, _ in _pixels(main)]
        mid = (min(body) + max(body)) / 2
        # fleiri brúnapixlar á hlið lampans
        near = sum(1 for x in xs if (x - mid) * side > 0)
        far = sum(1 for x in xs if (x - mid) * side < 0)
        assert near > far, (side, near, far)
        # augnapixlar óbreyttir: emissive-lagið eins og án brúnar
        em = _layer()
        e.draw_emissive(em, (0, 0), 1.0)
        eye = pygame.Color(SPRITES["skuggabaldur"]["eye"])
        for p in _pixels(em):
            assert main.get_at(p)[:3] == (eye.r, eye.g, eye.b)
        # brúnin er aðeins á útlínupixlum: myndin með brún og án hennar eins utan þeirra
        img = eb.rim_image(a, e.frame_name(), e.facing == -1, side)
        src = a.sprite(e.frame_name(), flip=e.facing == -1)
        for y in range(img.get_height()):
            for x in range(img.get_width()):
                if img.get_at((x, y)) != src.get_at((x, y)):
                    assert src.get_at((x, y))[:3] == tuple(pygame.Color(OUTLINE))[:3]
    # óupplýst: ekkert
    world = make_world(player_x=300, lit=False)
    e = ENEMY_CLASSES["skuggabaldur"](world, (100, CY))
    wstep(world, [e], 20)
    main = _layer()
    e.draw(main, (0, 0), 1.0)
    assert _pixels(main) == {}
    # Elite: gull-útlínan helst, engin brún
    world = make_world(player_x=300)
    e = ENEMY_CLASSES["skuggabaldur"](world, (100, CY), elite=True)
    wstep(world, [e], 20)
    e.hit_flash_ms = 0
    assert not e.rim_enabled()
    main = _layer()
    e.draw(main, (0, 0), 1.0)
    assert _rim_px(main) == set()


def test_rim_cache_is_bounded():
    a = Entity.assets
    eb._rim_cache.clear()
    names = [n for n in SPRITES][:20]
    for n in names:
        for flip in (False, True):
            for side in (-1, 0, 1):
                eb.rim_image(a, n, flip, side)
    assert len(eb._rim_cache) <= eb.RIM_CACHE_MAX
    first = eb.rim_image(a, names[-1], True, 1)
    assert eb.rim_image(a, names[-1], True, 1) is first


# ── Engin ný Surface eftir upphitun ───────────────
def _caches():
    return (len(Entity.assets._sprites), anim.build_count(), len(eb._rim_cache))


@pytest.mark.parametrize("kind", DONE)
def test_no_new_surface_after_warmup(kind, monkeypatch):
    """Veran eltir, býr sig undir og ræðst á Sunnu (ósæranlega) á eigin forsendum. Eftir
    600 ramma upphitun er hún teiknuð aftur í hverjum ramma í sömu stöðu og fyrri teikningin:
    myndirnar koma úr cache (assets, anim, ljós brún), engin ný Surface (eins og V33)."""
    world = make_world(player_x=100 + (115 if kind in SPOT_DIST else 30))
    world.player.iframes_ms = 1e9
    e = _make(kind, world, (100, CY))
    main, em = _layer(), _layer()
    names = set()
    real = pygame.Surface
    for i in range(1200):
        wstep(world, [e])
        e.draw(main, (0, 0), 1.0)
        e.draw_emissive(em, (0, 0), 1.0)
        if i < 600:
            continue
        names.add(e.frame_name())
        before = _caches()
        made = []
        monkeypatch.setattr(anim.pygame, "Surface",
                            lambda *a, **k: made.append(1) or real(*a, **k))
        monkeypatch.setattr(eb.pygame, "Surface",
                            lambda *a, **k: made.append(1) or real(*a, **k))
        e.draw(main, (0, 0), 1.0)
        e.draw_emissive(em, (0, 0), 1.0)
        monkeypatch.undo()
        assert _caches() == before and not made, (i, e.fsm.state, e.frame_name())
    assert names


# ── Rökfræðin óbreytt ─────────────────────────────
def _plain(v):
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
    saved = {k: anim.FRAMESETS.pop(k) for k in eb.FRAME_ENEMIES}
    try:
        empty = _trace(1800)
    finally:
        anim.FRAMESETS.update(saved)
    assert full == empty
