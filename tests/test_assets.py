"""AssetFactory og sprite-gögn: grid, útlína, speglun, afbrigði og gólfmynd."""

import re

import pygame
import pytest

from solhvorf.config import ELITE, OUTLINE, PALETTE, TILE
from solhvorf.render.assets import AssetFactory
from solhvorf.sprites import SPRITES
from solhvorf.world.biome import Biome
from solhvorf.world.floor import T_CRACK, T_DOOR, T_FLOOR, T_ICE, Floor

from expected_counts import EXPECTED

NAMES = [
    "sunna", "amma", "huldukona", "draugur", "tilberi", "utilegumadur",
    "skoffin", "skotta", "stufur", "ketkrokur", "kertasnikir", "skuggabaldur",
    "tunna", "eldstaedi", "eldstaedi_lit", "kista", "runasteinn", "stigi",
    "hjarta", "dropi", "silfur", "w_atgeir", "w_sax", "w_slongva", "w_stafur",
    "nykur", "hurdaskellir", "leppaludi", "natttroll", "jolakottur", "gryla",
]
SIZE_24 = {"nykur", "hurdaskellir", "leppaludi"}
SIZE_48 = {"natttroll", "jolakottur", "gryla"}


def rgb(hex_color):
    c = pygame.Color(hex_color)
    return (c.r, c.g, c.b)


@pytest.fixture(scope="module")
def assets():
    return AssetFactory()


def test_all_31_sprites_exist_in_order():
    assert list(SPRITES) == NAMES
    assert len(SPRITES) == EXPECTED["sprites"]


@pytest.mark.parametrize("name", NAMES)
def test_grid_is_square_of_right_size(name, assets):
    grid = SPRITES[name]["grid"]
    expected = 48 if name in SIZE_48 else 24 if name in SIZE_24 else 16
    assert len(grid) == expected
    assert all(len(row) == expected for row in grid)
    assert assets.sprite_size(name) == expected


@pytest.mark.parametrize("name", NAMES)
def test_only_palette_chars_and_valid_eye(name):
    allowed = set(PALETTE) | {".", "*"}
    for row in SPRITES[name]["grid"]:
        assert set(row) <= allowed, (name, set(row) - allowed)
    assert re.fullmatch(r"#[0-9A-Fa-f]{6}", SPRITES[name]["eye"])


@pytest.mark.parametrize("name", NAMES)
def test_outline_added(name, assets):
    grid = SPRITES[name]["grid"]
    n = len(grid)
    img = assets.sprite(name)
    assert img.get_size() == (n + 2, n + 2)
    eye = rgb(SPRITES[name]["eye"])
    outline = rgb(OUTLINE)

    def colored(x, y):
        return 0 <= x < n and 0 <= y < n and grid[y][x] != "."

    checked_outline = checked_color = False
    for y in range(n):
        for x in range(n):
            px = img.get_at((x + 1, y + 1))
            ch = grid[y][x]
            if ch == ".":
                if any(colored(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    assert tuple(px)[:3] == outline and px.a == 255
                    checked_outline = True
                else:
                    assert px.a == 0
            else:
                want = eye if ch == "*" else rgb(PALETTE[ch])
                assert tuple(px)[:3] == want and px.a == 255
                checked_color = True
    assert checked_outline and checked_color
    # Jaðarramminn: útlína aðeins þar sem litaður pixill er við brún gridsins.
    for x in range(n):
        top = img.get_at((x + 1, 0))
        assert (top.a > 0) == colored(x, 0)


@pytest.mark.parametrize("name", NAMES)
def test_flip_is_mirror(name, assets):
    base = assets.sprite(name)
    flipped = assets.sprite(name, flip=True)
    w, h = base.get_size()
    assert flipped.get_size() == (w, h)
    for y in range(h):
        for x in range(w):
            assert base.get_at((x, y)) == flipped.get_at((w - 1 - x, y))


def test_eyes_layer_only_eye_pixels(assets):
    for name in NAMES:
        grid = SPRITES[name]["grid"]
        n = len(grid)
        img = assets.sprite(name, eyes=True)
        assert img.get_size() == (n + 2, n + 2)
        eye = rgb(SPRITES[name]["eye"])
        for y in range(n + 2):
            for x in range(n + 2):
                px = img.get_at((x, y))
                inside = 1 <= x <= n and 1 <= y <= n
                if inside and grid[y - 1][x - 1] == "*":
                    assert tuple(px)[:3] == eye and px.a == 255
                else:
                    assert px.a == 0


def test_some_sprites_have_eyes():
    assert any("*" in "".join(SPRITES[n]["grid"]) for n in NAMES)


def test_white_makes_colored_pixels_white(assets):
    name = "draugur"
    grid = SPRITES[name]["grid"]
    n = len(grid)
    base = assets.sprite(name)
    img = assets.sprite(name, white=True)
    assert img.get_size() == base.get_size()
    for y in range(n):
        for x in range(n):
            px = img.get_at((x + 1, y + 1))
            if grid[y][x] != ".":
                assert tuple(px) == (255, 255, 255, 255)
            else:
                # Útlína og gegnsæi haldast eins og í grunnmyndinni.
                assert px == base.get_at((x + 1, y + 1))


def test_elite_is_bigger_with_gold_outline(assets):
    for name in ("draugur", "nykur"):
        n = assets.sprite_size(name)
        base = assets.sprite(name)
        elite = assets.sprite(name, elite=True)
        m = round(n * ELITE["size_mult"])
        assert elite.get_size() == (m + 2, m + 2)
        assert elite.get_width() > base.get_width()
        gold = rgb(ELITE["outline"])
        pixels = {tuple(elite.get_at((x, y)))[:3]
                  for y in range(m + 2) for x in range(m + 2)
                  if elite.get_at((x, y)).a > 0}
        assert gold in pixels


def test_flags_combine(assets):
    img = assets.sprite("nykur", flip=True, white=True, elite=True)
    m = round(24 * ELITE["size_mult"])
    assert img.get_size() == (m + 2, m + 2)
    eyes_elite = assets.sprite("nykur", eyes=True, elite=True)
    assert eyes_elite.get_size() == (m + 2, m + 2)


def test_cache_returns_same_object(assets):
    assert assets.sprite("sunna") is assets.sprite("sunna")
    assert assets.sprite("sunna", flip=True) is assets.sprite("sunna", flip=True)
    assert assets.sprite("sunna", flip=True) is not assets.sprite("sunna")


def test_font_cached(assets):
    from solhvorf.ui.pixelfont import PixelFont      # v3 · V13: letrið er pixel-letur
    assert assets.font(18) is assets.font(18)
    assert isinstance(assets.font(18), PixelFont)


# ── Gólfmynd ────────────────────────────────────

def make_floor():
    floor = Floor(20, 12)
    floor.fill_rect(2, 2, 6, 4, T_FLOOR)
    return floor


def test_floor_surface_size_and_sets_attribute(assets):
    floor = make_floor()
    surf = assets.floor_surface(floor, Biome.get("hraun"))
    assert surf.get_size() == (20 * TILE, 12 * TILE)
    assert floor.surface is surf


def test_floor_tile_gets_floor_colors(assets):
    floor = make_floor()
    biome = Biome.get("hraun")
    surf = assets.floor_surface(floor, biome)
    allowed = {rgb(biome.floor), rgb(biome.floor2)}
    for ty in range(2, 6):
        for tx in range(2, 8):
            colors = {tuple(surf.get_at((tx * TILE + x, ty * TILE + y)))[:3]
                      for y in range(TILE) for x in range(TILE)}
            assert colors <= allowed
            assert len(colors) == 2  # grunnlitur + 2 × 1 px blettur


def test_far_wall_is_black_near_wall_drawn(assets):
    floor = make_floor()
    biome = Biome.get("hraun")
    surf = assets.floor_surface(floor, biome)
    # (15, 10) er > 2 tiles frá gólfi (gólf í x 2–7, y 2–5).
    far = {tuple(surf.get_at((15 * TILE + x, 10 * TILE + y)))[:3]
           for y in range(TILE) for x in range(TILE)}
    assert far == {(0, 0, 0)}
    # (9, 3) er 2 tiles frá gólfi: teiknaður með vegglit.
    near = {tuple(surf.get_at((9 * TILE + x, 3 * TILE + y)))[:3]
            for y in range(TILE) for x in range(TILE)}
    assert rgb(biome.wall) in near
    # Veggur beint fyrir ofan gólf (4, 1): neðri 7 px í brúnarlit (stuðlaberg).
    lip = {tuple(surf.get_at((4 * TILE + x, 1 * TILE + TILE - 1)))[:3]
           for x in range(TILE)}
    assert rgb(biome.edge) in lip and rgb(biome.wall) in lip


def test_floor_surface_deterministic(assets):
    floor = make_floor()
    biome = Biome.get("hraun")
    a = assets.floor_surface(floor, biome)
    a_bytes = pygame.image.tobytes(a, "RGB")
    b = assets.floor_surface(floor, biome)
    assert pygame.image.tobytes(b, "RGB") == a_bytes
    other = AssetFactory().floor_surface(make_floor(), biome)
    assert pygame.image.tobytes(other, "RGB") == a_bytes


def test_floor2_used_on_some_tiles(assets):
    floor = Floor(30, 30)
    floor.fill_rect(0, 0, 30, 30, T_FLOOR)
    biome = Biome.get("is")
    surf = assets.floor_surface(floor, biome)
    f2 = rgb(biome.floor2)
    count = sum(
        1 for ty in range(30) for tx in range(30)
        if tuple(surf.get_at((tx * TILE + 15, ty * TILE + 15)))[:3] == f2
        or tuple(surf.get_at((tx * TILE, ty * TILE)))[:3] == f2
    )
    # Um sjöunda hvert tile (900 / 7 ≈ 129); blettir geta bætt örfáum við.
    assert 60 < count < 220


# ── Sérstök tiles (M2, kafli 15) ────────────────

def tile_colors(surf, tx, ty):
    return {tuple(surf.get_at((tx * TILE + x, ty * TILE + y)))[:3]
            for y in range(TILE) for x in range(TILE)}


def test_ice_tile_gets_ice_color(assets):
    floor = make_floor()
    floor.tiles[3][4] = T_ICE
    biome = Biome.get("is")
    surf = assets.floor_surface(floor, biome)
    colors = tile_colors(surf, 4, 3)
    assert colors == {rgb("#6FA6CB"), rgb("#D6F0FA")}
    # glampinn er 5 × 1 px
    glint = sum(1 for y in range(TILE) for x in range(TILE)
                if tuple(surf.get_at((4 * TILE + x, 3 * TILE + y)))[:3] == rgb("#D6F0FA"))
    assert glint == 5


def test_door_tile_gets_edge_threshold(assets):
    floor = make_floor()
    # Dyr hlið við hlið í efri vegg (lárétt): þröskuldur er lárétt lína.
    floor.tiles[1][4] = T_DOOR
    floor.tiles[1][5] = T_DOOR
    # Dyr hvor ofan á annarri í vinstri vegg: lóðrétt lína.
    floor.tiles[3][1] = T_DOOR
    floor.tiles[4][1] = T_DOOR
    biome = Biome.get("hraun")
    surf = assets.floor_surface(floor, biome)
    edge = rgb(biome.edge)
    allowed = {rgb(biome.floor), rgb(biome.floor2), edge}
    for tx, ty in ((4, 1), (5, 1), (1, 3), (1, 4)):
        assert edge in tile_colors(surf, tx, ty)
        assert tile_colors(surf, tx, ty) <= allowed
    # lárétt: heil röð í brúnarlit
    rows = [y for y in range(TILE)
            if all(tuple(surf.get_at((4 * TILE + x, 1 * TILE + y)))[:3] == edge
                   for x in range(TILE))]
    assert len(rows) == 1
    # lóðrétt: heill dálkur í brúnarlit
    cols = [x for x in range(TILE)
            if all(tuple(surf.get_at((1 * TILE + x, 3 * TILE + y)))[:3] == edge
                   for y in range(TILE))]
    assert len(cols) == 1


def test_crack_tile_contains_crack_color(assets):
    floor = make_floor()
    floor.tiles[3][4] = T_CRACK
    surf = assets.floor_surface(floor, Biome.get("hraun"))
    assert rgb("#E0752D") in tile_colors(surf, 4, 3)
    # venjulegt gólf við hliðina fær ekki sprungulit
    assert rgb("#E0752D") not in tile_colors(surf, 5, 3)


def test_bones_tile_contains_bone_color(assets):
    from solhvorf.world.floor import T_BONES
    floor = make_floor()
    floor.tiles[3][4] = T_BONES
    surf = assets.floor_surface(floor, Biome.get("hellir"))
    bone = rgb("#D9D4C3")
    count = sum(1 for y in range(TILE) for x in range(TILE)
                if tuple(surf.get_at((4 * TILE + x, 3 * TILE + y)))[:3] == bone)
    assert count == 8 + 4      # 8 px strik + 1 px upp og niður á hvorum enda
