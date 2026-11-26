# tests/test_p05_hub.py: baðstofan (áfangi 2 · P05)
import time

import pygame
import pytest
from pygame.math import Vector2

from solhvorf.config import FIXED_DT, GARMENTS, HUB, PALETTE, TILE, WEAPONS


def _key(name):
    return pygame.key.key_code(name)


def kdown(name):
    return pygame.event.Event(pygame.KEYDOWN, key=_key(name), mod=0, unicode="", scancode=0)


def kup(name):
    return pygame.event.Event(pygame.KEYUP, key=_key(name), mod=0, unicode="", scancode=0)


def _hub_game(garments=None, weapons=None, selected=None):
    from solhvorf.game import Game
    from solhvorf.states.hub import HubState
    game = Game(headless=True, audio=False)
    meta = game.save_data["meta"]
    if garments:
        meta["garments"].update(garments)
    if weapons is not None:
        meta["weapons_unlocked"] = list(weapons)
    if selected is not None:
        meta["selected_weapon"] = selected
    game.stack.switch(HubState(game))
    hub = game.stack.top
    assert isinstance(hub, HubState)
    return game, hub


def _steps(game, n):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def _shot(game):
    """Teiknar baðstofuna (efsta state) og skilar skjánum. Allir Game-hlutir deila
    sama skjá-yfirborði, svo alltaf er teiknað rétt áður en lesið er."""
    game.stack.top.draw(game.screen, 1.0)
    return pygame.image.tobytes(game.screen, "RGB")


def _region(game, rect):
    game.stack.top.draw(game.screen, 1.0)
    return pygame.image.tobytes(game.screen.subsurface(rect).copy(), "RGB")


def _world_rect(hub, x, y, w, h):
    """Heimshnit → skjárétthyrningur (×2)."""
    ox, oy = hub.camera.offset()
    return pygame.Rect((x - ox) * 2, (y - oy) * 2, w * 2, h * 2)


def _tile_center(t):
    return Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)


ALL_GARMENTS = {g: len(cfg["costs"]) for g, cfg in GARMENTS.items()}


# ── Grid ──────────────────────────────────────────
def _hub_grids():
    """Öll grid baðstofunnar (kafli P05 í sprites.py, forskeytið hub_)."""
    from solhvorf.sprites import EXTRA_SPRITES
    return {name: data for name, data in EXTRA_SPRITES.items() if name.startswith("hub_")}


def test_grids_use_palette_and_even_rows():
    import re
    from pathlib import Path

    import solhvorf.states.hub as hub_mod
    from solhvorf.sprites import SPRITES
    grids = _hub_grids()
    assert len(grids) == 41
    assert not any(name.startswith("hub_") for name in SPRITES)
    # Hvert hub_-nafn sem baðstofan notar er til í EXTRA_SPRITES.
    used = set(re.findall(r'"(hub_[a-z0-9_]+)"', Path(hub_mod.__file__).read_text("utf-8")))
    assert used and used <= set(grids)
    allowed = set(PALETTE) | {".", "*"}
    for name, data in grids.items():
        grid = data["grid"]
        assert grid and len({len(row) for row in grid}) == 1, name
        assert set("".join(grid)) <= allowed, name
        pygame.Color(data["eye"])


def test_grids_render_as_sprites():
    from solhvorf.render.assets import AssetFactory
    assets = AssetFactory()
    for name, data in _hub_grids().items():
        img = assets.sprite(name, outline=False)
        assert img.get_size() == (len(data["grid"][0]), len(data["grid"]))


# ── Teikning og hreyfing ──────────────────────────
@pytest.mark.parametrize("full", [False, True])
def test_hub_draws_empty_and_full(full):
    if full:
        game, hub = _hub_game(ALL_GARMENTS, list(WEAPONS), "sax")
    else:
        game, hub = _hub_game()
    _steps(game, 3)
    hub.draw(game.screen, 1.0)
    # Herbergið er teiknað (ekki svartur skjár) og miðja eldsins er björt.
    hx, hy = hub.hearth.pos
    r = _world_rect(hub, hx - 4, hy - 8, 8, 8)
    px = [game.screen.get_at((x, y)) for x in range(r.left, r.right, 2)
          for y in range(r.top, r.bottom, 2)]
    assert max(c.r + c.g for c in px) > 300
    game.close()


def test_frames_differ_over_time_but_are_deterministic():
    game, hub = _hub_game()
    _steps(game, 30)
    a = _shot(game)
    hearth = _world_rect(hub, 150, 88, 36, 26)
    amma = _world_rect(hub, 60, 60, 24, 24)
    window = _world_rect(hub, 82, -14, 28, 18)
    ra = [_region(game, r) for r in (hearth, amma, window)]
    _steps(game, 30)
    b = _shot(game)
    rb = [_region(game, r) for r in (hearth, amma, window)]
    assert a != b
    # Hreyfing kemur fram (yfir lengri tíma) í eldinum, hjá Ömmu og í glugganum.
    changed = [x != y for x, y in zip(ra, rb)]
    seen = list(changed)
    for _ in range(6):
        _steps(game, 17)
        rc = [_region(game, r) for r in (hearth, amma, window)]
        seen = [s or (x != y) for s, x, y in zip(seen, ra, rc)]
    assert all(seen), seen
    game.close()

    game2, _ = _hub_game()
    _steps(game2, 30)
    assert _shot(game2) == a
    game2.close()


def test_amma_knits_and_looks_up_when_sunna_is_near():
    from solhvorf.states.hub import AMMA_KNIT_FRAMES, AMMA_UP_FRAMES
    game, hub = _hub_game()
    frames = set()
    for _ in range(40):
        _steps(game, 1)
        frames.add(hub.amma.frame_name())
    assert len(frames & set(AMMA_KNIT_FRAMES)) >= 3
    assert not hub.amma.looking
    hub.player.pos = hub.amma.pos + Vector2(HUB["interact_radius"] - 1, 0)
    hub.player.prev_pos = Vector2(hub.player.pos)
    _steps(game, 1)
    assert hub.amma.looking and hub.amma.frame_name() in AMMA_UP_FRAMES
    game.close()


# ── Hnit og gönguleiðir ───────────────────────────
def test_positions_unchanged():
    game, hub = _hub_game()
    floor = hub.floor
    assert (floor.w, floor.h) == HUB["size_tiles"] == (20, 12)
    assert floor.tile_at(hub.amma.pos) == HUB["amma"] == (4, 4)
    assert floor.tile_at(hub.chest.pos) == HUB["weapon_chest"] == (15, 4)
    assert floor.tile_at(hub.door.pos) == HUB["door"] == (10, 1)
    assert floor.tile_at(hub.hearth.pos) == HUB["hearth"] == (10, 6)
    assert hub.player.pos == _tile_center(HUB["player_spawn"])
    assert hub.amma.kind == "amma" and hub.chest.sprite == "kista"
    assert hub.hearth.lit and hub.hearth.prompt_key is None
    game.close()


def _walk_to(game, hub, target, limit=900):
    """Sunna gengur (WASD, raunveruleg hreyfing) þar til ábending birtist fyrir target."""
    held = set()
    for _ in range(limit):
        if hub.nearest_prop() is target:
            break
        d = target.pos - hub.player.pos
        want = set()
        if d.x > 3:
            want.add("d")
        elif d.x < -3:
            want.add("a")
        if d.y > 3:
            want.add("s")
        elif d.y < -3:
            want.add("w")
        events = [kup(k) for k in held - want] + [kdown(k) for k in want - held]
        held = want
        game.step_frame(FIXED_DT, events)
    game.step_frame(FIXED_DT, [kup(k) for k in held])


@pytest.mark.parametrize("which,key", [("amma", "amma"), ("chest", "weapon_chest"),
                                        ("door", "door")])
def test_sunna_walks_to_each_prop(which, key):
    from solhvorf import strings
    game, hub = _hub_game()
    target = getattr(hub, which)
    start = Vector2(hub.player.pos)
    _walk_to(game, hub, target)
    assert hub.player.pos != start
    assert (hub.player.pos - target.pos).length() <= HUB["interact_radius"]
    assert hub.prompt_text() == strings.PROMPTS[key]
    tx, ty = hub.floor.tile_at(hub.player.pos)
    assert 1 <= tx <= 18 and 1 <= ty <= 10
    game.close()


# ── Framfarir sjást ───────────────────────────────
def test_bought_garment_is_visible():
    game_a, hub_a = _hub_game()
    game_b, hub_b = _hub_game({"peysa": 1})
    _steps(game_a, 10)
    _steps(game_b, 10)
    assert _shot(game_a) != _shot(game_b)
    game_a.close()
    game_b.close()


def test_garment_appears_after_purchase_in_same_hub():
    game, hub = _hub_game()
    _steps(game, 2)
    before = pygame.image.tobytes(hub.room._image, "RGB")
    game.meta.silver = 1000
    assert game.meta.buy_garment("vettlingar")
    _steps(game, 2)
    assert pygame.image.tobytes(hub.room._image, "RGB") != before
    game.close()


def test_unlocked_weapons_shown_at_chest():
    from solhvorf.states.hub import RACK_CENTERS, RACK_X, RACK_Y
    game_a, hub_a = _hub_game()
    game_b, hub_b = _hub_game(weapons=list(WEAPONS), selected="atgeir")
    _steps(game_a, 4)
    _steps(game_b, 4)
    rack = _world_rect(hub_a, RACK_X[0], RACK_Y, RACK_X[1] - RACK_X[0], 20)
    assert _region(game_a, rack) != _region(game_b, rack)
    # Rekkinn er beint yfir kistunni.
    mid = (RACK_CENTERS[0] + RACK_CENTERS[-1]) / 2
    assert abs(mid - hub_a.chest.pos.x) <= TILE // 2
    game_a.close()
    game_b.close()


# ── Afköst og cache ───────────────────────────────
def _cache_sizes(game, hub):
    lm = hub.lightmap
    return (len(game.assets._sprites), len(lm._radial), len(lm._bases), len(lm._clipped),
            hub.room.cache_size(), len(hub.hearth._dim), len(hub._sprites))


def test_no_new_surfaces_in_steady_state():
    game, hub = _hub_game(ALL_GARMENTS, list(WEAPONS), "sax")
    _steps(game, 400)                      # upphitun: allir rammar komnir í cache
    sizes = _cache_sizes(game, hub)
    for _ in range(300):
        _steps(game, 1)
    assert _cache_sizes(game, hub) == sizes
    assert len(hub.lightmap._bases) <= 16
    game.close()


def test_hub_draw_under_3_ms():
    game, hub = _hub_game(ALL_GARMENTS, list(WEAPONS), "sax")
    _steps(game, 400)
    n = 120
    best = None
    for _ in range(3):
        t0 = time.perf_counter()
        for _ in range(n):
            hub.draw(game.screen, 1.0)
        ms = (time.perf_counter() - t0) * 1000.0 / n
        best = ms if best is None else min(best, ms)
    assert best < 3.0, best
    game.close()
