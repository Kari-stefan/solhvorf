# tests/test_p24a_detail.py: P24a · eftirfylgni við útlit hæða (gólf og veggir)
import pygame
import pytest

from solhvorf import addons
from solhvorf.addons import detail
from solhvorf.addons.detail import DetailAddon, palette_for, stair_tread_colors
from solhvorf.config import TILE, WORLD
from solhvorf.render.assets import WALL_VISIBLE_TILES
from solhvorf.world.floor import T_FLOOR, T_ICE, T_WALL

SEED = WORLD["fallback_seed"]
JOINT_FRAC = (0.02, 0.16)       # hlutfall samskeyta-pixla (dökkar línur) á venjulegu gólfi
BLOB_MAX = 2000                 # stærsti samfelldi blettur í gólflit 2 (px); felulitir voru 4600–7900
WALL_COLORS_MIN = 3             # ólíkir litir á topp-tile við gólf
WALL_DOMINANT_MAX = 0.6         # algengasti liturinn þekur minna en þetta af tile
EXT_COLORS_MIN = 4              # ólíkir litir á hækkaðri framhlið (tile fyrir ofan)
STAIR_PX_MIN = 12               # pixlar í þrepalitum á hvoru tile uppgangsins


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def start_run(seed=SEED, biome=1):
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True, save_path=None, audio=False)
    run = RunState(game)
    game.stack.switch(run, seed=seed, biome_index=biome, test_room=False,
                      addon_classes=(DetailAddon,))
    return game, run


@pytest.fixture(scope="module")
def runs():
    out = {}
    games = []
    for b in (1, 2, 3):
        game, run = start_run(biome=b)
        games.append(game)
        out[b] = run
    yield out
    for g in games:
        g.close()


def is_floor(fl, tx, ty):
    return fl.in_bounds(tx, ty) and fl.tiles[ty][tx] != T_WALL


def tile_pixels(surf, tx, ty, rows=range(TILE)):
    return [tuple(surf.get_at((tx * TILE + x, ty * TILE + y)))[:3]
            for y in rows for x in range(TILE)]


def regular_mask(fl, rooms):
    m = pygame.mask.Mask((fl.w * TILE, fl.h * TILE))
    full = pygame.mask.Mask((TILE, TILE), fill=True)
    for room in rooms:
        for tx, ty in room.interior_tiles():
            if fl.tiles[ty][tx] == T_FLOOR:
                m.draw(full, (tx * TILE, ty * TILE))
    return m


def color_mask(surf, color):
    return pygame.mask.from_threshold(surf, tuple(color) + (255,), (1, 1, 1, 255))


def drawable(fl, tx, ty):
    r = WALL_VISIBLE_TILES
    return any(is_floor(fl, tx + dx, ty + dy) for dy in range(-r, r + 1) for dx in range(-r, r + 1))


# ── 1. Gólfið hefur strúktúr (samskeyti), ekki felulitabletti ──
@pytest.mark.parametrize("where", ("rooms", "boss"))
@pytest.mark.parametrize("biome", (1, 2, 3))
def test_floor_has_joints_not_camouflage(runs, biome, where):
    run = runs[biome]
    fl = run.floor
    pal = palette_for(run.ctx.biome)
    rooms = [fl.boss_room] if where == "boss" else [r for r in fl.rooms if r.type != "boss"]
    reg = regular_mask(fl, rooms)
    total = reg.count()
    assert total > 1000
    joints = color_mask(run.floor_image, pal["D"]).overlap_mask(reg, (0, 0)).count()
    frac = joints / total
    assert JOINT_FRAC[0] <= frac <= JOINT_FRAC[1], frac
    floor2 = color_mask(run.floor_image, pal["d"]).overlap_mask(reg, (0, 0))   # gólflitur 2
    biggest = max((c.count() for c in floor2.connected_components()), default=0)
    assert biggest < BLOB_MAX, biggest


# ── 2. Hliðar- og suðurveggir hafa áferð og brún ──
@pytest.mark.parametrize("biome", (1, 2, 3))
def test_side_and_south_walls_textured(runs, biome):
    run = runs[biome]
    fl = run.floor
    checked = ok = 0
    for ty in range(1, fl.h - 1):
        for tx in range(1, fl.w - 1):
            if fl.tiles[ty][tx] != T_WALL or is_floor(fl, tx, ty + 1):
                continue
            if not (is_floor(fl, tx - 1, ty) or is_floor(fl, tx + 1, ty) or is_floor(fl, tx, ty - 1)):
                continue
            px = tile_pixels(run.floor_image, tx, ty)
            checked += 1
            counts = {}
            for c in px:
                counts[c] = counts.get(c, 0) + 1
            if len(counts) >= WALL_COLORS_MIN and max(counts.values()) / len(px) < WALL_DOMINANT_MAX:
                ok += 1
    assert checked > 50
    assert ok == checked, (ok, checked)


@pytest.mark.parametrize("biome", (1, 2, 3))
def test_wall_top_has_light_rim_toward_floor(runs, biome):
    """Brúnin gólfmegin er ljósari en hlið topp-tile sem snýr frá gólfi."""
    run = runs[biome]
    fl = run.floor
    lighter = total = 0

    def lum(c):
        return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

    for ty in range(1, fl.h - 1):
        for tx in range(1, fl.w - 1):
            if fl.tiles[ty][tx] != T_WALL or is_floor(fl, tx, ty + 1) or is_floor(fl, tx, ty - 1):
                continue
            if is_floor(fl, tx + 1, ty) and not is_floor(fl, tx - 1, ty):
                near_x, far_x = range(TILE - 5, TILE - 1), range(0, 4)
            elif is_floor(fl, tx - 1, ty) and not is_floor(fl, tx + 1, ty):
                near_x, far_x = range(1, 5), range(TILE - 4, TILE)
            else:
                continue
            img = run.floor_image
            near = [lum(img.get_at((tx * TILE + x, ty * TILE + y))) for x in near_x for y in range(TILE)]
            far = [lum(img.get_at((tx * TILE + x, ty * TILE + y))) for x in far_x for y in range(TILE)]
            total += 1
            lighter += sum(near) / len(near) > sum(far) / len(far) + 4
    assert total > 20
    assert lighter / total > 0.95


# ── 3. Hærri veggir: framhliðin nær upp á tile fyrir ofan ──
@pytest.mark.parametrize("biome", (1, 2, 3))
def test_face_extends_onto_tile_above(runs, biome):
    run = runs[biome]
    fl = run.floor
    checked = ok = 0
    for ty in range(2, fl.h - 1):
        for tx in range(1, fl.w - 1):
            if fl.tiles[ty][tx] != T_WALL or not is_floor(fl, tx, ty + 1):
                continue
            ux, uy = tx, ty - 1
            if is_floor(fl, ux, uy) or not drawable(fl, ux, uy):
                continue
            if is_floor(fl, ux - 1, uy) or is_floor(fl, ux + 1, uy) or is_floor(fl, ux, uy - 1):
                continue
            checked += 1
            low = tile_pixels(run.floor_image, ux, uy, rows=range(TILE - detail.FACE_EXT, TILE))
            if len(set(low)) >= EXT_COLORS_MIN and (0, 0, 0) not in low:
                ok += 1
    assert checked > 20
    assert ok / checked > 0.95, (ok, checked)


# ── 5. Uppgangurinn í byrjunarherberginu er 2 tiles á breidd ──
@pytest.mark.parametrize("biome", (1, 2, 3))
def test_start_stairs_two_tiles_wide(runs, biome):
    run = runs[biome]
    addon = DetailAddon(run)
    surf = run.floor.surface.copy()
    addon.bake_floor(surf)
    assert addon.stairs is not None
    tx, ty = addon.stairs
    room = run.floor.start_room
    assert ty == room.y - 1 and room.x <= tx and tx + 1 < room.x + room.w
    treads = set(stair_tread_colors(palette_for(run.ctx.biome)))
    for k in (0, 1):
        px = tile_pixels(surf, tx + k, ty)
        assert sum(c in treads for c in px) >= STAIR_PX_MIN, k


# ── Aukalega: norðurskuggi fjarar út að svelli ──
def test_north_shadow_tapers_next_to_ice(runs):
    """Efsta lína norðurskuggans er ljósust næst svelli (miðað við miðgildi tile-sins)."""
    run = runs[2]
    fl = run.floor
    img = run.floor_image
    found = ok = 0
    for ty in range(1, fl.h):
        for tx in range(1, fl.w - 1):
            if fl.tiles[ty][tx] != T_FLOOR or is_floor(fl, tx, ty - 1):
                continue
            if fl.tiles[ty][tx + 1] != T_ICE or is_floor(fl, tx + 1, ty - 1):
                continue
            x, y = tx * TILE, ty * TILE
            row = sorted(img.get_at((x + c, y))[1] for c in range(3, 11))
            found += 1
            ok += img.get_at((x + TILE - 1, y))[1] > row[len(row) // 2]
    if not found:
        pytest.skip("ekkert svell upp við norðurvegg á þessari hæð")
    assert ok / found >= 0.75, (ok, found)


# ── Cache breytir ekki mynd ──
def test_cache_does_not_change_image(runs):
    run = runs[1]
    detail._SPRITE_CACHE.clear()
    surf = run.floor.surface.copy()
    DetailAddon(run).bake_floor(surf)
    assert pygame.image.tobytes(surf, "RGB") == pygame.image.tobytes(run.floor_image, "RGB")
