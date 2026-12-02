"""AssetFactory: býr til sprites og gólfmynd í kóða (kafli 15).

Sprites eru búin til úr gridunum í sprites.py: grunnmynd með 1 px útlínu,
spegilmynd, hvít útgáfa (hit flash), augnalag (emissive) og Elite-útgáfa.
Allt er geymt í cache eftir (name, flip, white, eyes, elite, outline).
Nöfn eru leituð í SPRITES og svo EXTRA_SPRITES (áfangi 2; stærð frjáls).
"""

import pygame

from ..config import ELITE, OUTLINE, PALETTE, TILE
from ..sprites import EXTRA_SPRITES, SPRITES
from ..ui.pixelfont import PixelFont
from . import looks                     # ── V43 ── litur á húfu og peysu Sunnu
from ..world.floor import T_BONES, T_CRACK, T_DOOR, T_ICE, T_WALL

# ── Letur (v3 · V13): leturstærð → (letur, heiltölukvarði) ──
# (hæsta stærð bilsins, letur, kvarði); stærðir yfir síðasta bili fá FONT_TOP.
FONT_SIZE_MAP = ((18, "smatt", 2), (34, "stort", 2), (60, "stort", 4), (100, "stort", 6))
FONT_TOP = ("stort", 8)


def font_face_for(size):
    """(letur, kvarði) fyrir leturstærðina `size` (FONT_SIZE_MAP)."""
    for top, face, scale in FONT_SIZE_MAP:
        if size <= top:
            return face, scale
    return FONT_TOP

# ── Fastar úr kafla 15 („Tiles, ljós og lög“) sem eru ekki í config.py ──
WALL_VISIBLE_TILES = 2      # veggir innan 2 tiles (Chebyshev) frá gólfi eru teiknaðir
FLOOR2_ONE_IN = 7           # sjöunda hvert gólf-tile fær gólflit 2
FLOOR_SPOT_SIZE = (2, 1)    # einn 2 × 1 px blettur á hverju gólf-tile
WALL_LIP_PX = 7             # neðri 7 px veggjar með gólf fyrir neðan: brúnarlitur
WALL_LIP_STRIPE_PX = 4      # 1 px lóðrétt strik á 4 px fresti (stuðlaberg)
WALL_MARK_POS = (4, 2)      # stutt lóðrétt strik ofarlega til vinstri
WALL_MARK_SIZE = (1, 4)     # 1 × 4 px
# Sérstök tiles (kafli 15): litir sem eru ekki í config.py
CRACK_COLOR = "#E0752D"     # sprunga (biome 1): fjögurra punkta brotalína
CRACK_POINTS = 4
CRACK_MARGIN = 2            # punktar brotalínu eru 2 px frá brún tile
ICE_COLOR = "#6FA6CB"       # svell (biome 2)
ICE_GLINT_COLOR = "#D6F0FA"
ICE_GLINT_SIZE = (5, 1)     # 5 × 1 px glampi
BONE_COLOR = "#D9D4C3"      # bein (biome 3): 8 px lárétt strik með endum
BONE_LEN = 8
BONE_END_PX = 1             # endarnir ná 1 px upp og niður
BONE_MARGIN = 2             # fjarlægð frá brún tile (lóðrétt)
DOOR_THRESHOLD_POS = TILE // 2   # 1 px þröskuldur þvert á gönguleið, mitt í tile

# Deterministic heiltöluhash af tile-hnitum (fmix32 úr MurmurHash3).
_HASH_X = 0x9E3779B1
_HASH_Y = 0x85EBCA77
_FMIX_1 = 0x85EBCA6B
_FMIX_2 = 0xC2B2AE35
_MASK32 = 0xFFFFFFFF

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)


def tile_hash(tx, ty):
    """Deterministic 32 bita hash af (tx, ty); óháð hash() og random."""
    h = ((tx * _HASH_X) ^ (ty * _HASH_Y)) & _MASK32
    h ^= h >> 16
    h = (h * _FMIX_1) & _MASK32
    h ^= h >> 13
    h = (h * _FMIX_2) & _MASK32
    h ^= h >> 16
    return h


def sprite_data(name):
    """Gögn sprite-sins (eye, grid) úr SPRITES eða EXTRA_SPRITES."""
    data = SPRITES.get(name)
    if data is None:
        data = EXTRA_SPRITES.get(name)
        if data is None:
            raise KeyError(f"óþekkt sprite: {name!r} (hvorki í SPRITES né EXTRA_SPRITES)")
    return data


def _rgb(hex_color):
    c = pygame.Color(hex_color)
    return (c.r, c.g, c.b)


class AssetFactory:
    def __init__(self):
        self._sprites = {}
        self._fonts = {}
        self._colors = {}

    def sprite_colors(self, name):
        """RGB-litir sem sprite-ið notar (án augna), í röð fyrstu notkunar; í cache."""
        cached = self._colors.get(name)
        if cached is not None:
            return list(cached)
        out = []
        for row in sprite_data(name)["grid"]:
            for ch in row:
                if ch in ".*":
                    continue
                c = _rgb(PALETTE[ch])
                if c not in out:
                    out.append(c)
        self._colors[name] = tuple(out)
        return list(out)

    # ── Sprites ───────────────────────────────────
    def sprite_size(self, name):
        """Hæð gridsins í px (án útlínu)."""
        return len(sprite_data(name)["grid"])

    def _colored(self, name, white=False, eyes=False):
        """Litað grid (breidd × hæð) án útlínu."""
        data = sprite_data(name)
        grid = data["grid"]
        eye = _rgb(data["eye"])
        n = len(grid)
        surf = pygame.Surface((len(grid[0]), n), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        for y, row in enumerate(grid):
            for x, ch in enumerate(row):
                if ch == ".":
                    continue
                if eyes:
                    if ch == "*":
                        surf.set_at((x, y), eye)
                    continue
                if white:
                    color = WHITE
                elif ch == "*":
                    color = eye
                else:
                    color = _rgb(PALETTE[ch])
                surf.set_at((x, y), color)
        return surf

    @staticmethod
    def _outlined(src, outline):
        """Ný Surface (w + 2) × (h + 2) með src í (1, 1) og 1 px útlínu."""
        w, h = src.get_size()
        out = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
        out.fill((0, 0, 0, 0))
        out.blit(src, (1, 1))
        if outline is None:
            return out
        color = _rgb(outline)
        opaque = [[src.get_at((x, y)).a > 0 for x in range(w)] for y in range(h)]

        def solid(x, y):
            return 0 <= x < w and 0 <= y < h and opaque[y][x]

        for oy in range(h + 2):
            for ox in range(w + 2):
                x, y = ox - 1, oy - 1
                if solid(x, y):
                    continue
                if solid(x - 1, y) or solid(x + 1, y) or solid(x, y - 1) or solid(x, y + 1):
                    out.set_at((ox, oy), color)
        return out

    def sprite(self, name, flip=False, white=False, eyes=False, elite=False, outline=True):
        """`outline=False`: myndin án 1 px útlínunnar (stærð gridsins, eða Elite-stærð)."""
        # ── V43 ── litur á húfu og peysu Sunnu (render/looks.py); None: grunnmyndin
        if looks.SELECTED:
            img = looks.sprite_hook(self, name, flip, white, eyes, elite, outline)
            if img is not None:
                return img
        key = (name, bool(flip), bool(white), bool(eyes), bool(elite), bool(outline))
        cached = self._sprites.get(key)
        if cached is not None:
            return cached
        img = self._colored(name, white=white, eyes=eyes)
        if elite:
            w, h = img.get_size()
            size = (round(w * ELITE["size_mult"]), round(h * ELITE["size_mult"]))
            img = pygame.transform.scale(img, size)
            color = ELITE["outline"]
        else:
            color = OUTLINE
        if outline:
            img = self._outlined(img, None if eyes else color)
        if flip:
            img = pygame.transform.flip(img, True, False)
        self._sprites[key] = img
        return img

    # ── Letur (v3 · V13: pixel-letur ui/pixelfont.py) ──
    def font(self, size):
        """PixelFont fyrir leturstærð `size` (gamla pygame-stærðin), sjá FONT_SIZE_MAP:
        ≤ 18 → SMATT ×2 · 19–34 → STORT ×2 · 35–60 → STORT ×4 · 61–100 → STORT ×6 ·
        ≥ 101 → STORT ×8. Aðeins jafnir margfaldarar: hver pixill letursins er heill
        reitur á 2 px neti viðmótsins."""
        f = self._fonts.get(size)
        if f is None:
            f = self.pixel_font(*font_face_for(size))
            self._fonts[size] = f
        return f

    def pixel_font(self, face, scale):
        """PixelFont(face, scale), eitt eintak á (face, scale); face "stort"/"smatt"."""
        key = (face, int(scale))
        f = self._fonts.get(key)
        if f is None:
            f = PixelFont(face, scale)
            self._fonts[key] = f
        return f

    # ── Gólfmynd ──────────────────────────────────
    def floor_surface(self, floor, biome):
        """Teiknar alla hæðina einu sinni í Surface (floor.w × floor.h tiles).

        `biome` er Biome-hlutur (eigindi floor, floor2, wall og edge).
        """
        floor_c = _rgb(biome.floor)
        floor2_c = _rgb(biome.floor2)
        wall_c = _rgb(biome.wall)
        edge_c = _rgb(biome.edge)
        surf = pygame.Surface((floor.w * TILE, floor.h * TILE))
        surf.fill(BLACK)
        tiles = floor.tiles

        def is_floor(tx, ty):
            return floor.in_bounds(tx, ty) and tiles[ty][tx] != T_WALL

        r = WALL_VISIBLE_TILES
        for ty in range(floor.h):
            for tx in range(floor.w):
                px, py = tx * TILE, ty * TILE
                if is_floor(tx, ty):
                    tile = tiles[ty][tx]
                    h = tile_hash(tx, ty)
                    if tile == T_ICE:
                        self._draw_ice(surf, px, py, h)
                        continue
                    self._draw_floor_tile(surf, px, py, h, floor_c, floor2_c)
                    if tile == T_DOOR:
                        self._draw_threshold(surf, floor, tx, ty, px, py, edge_c)
                    elif tile == T_CRACK:
                        self._draw_crack(surf, px, py, h)
                    elif tile == T_BONES:
                        self._draw_bones(surf, px, py, h)
                    continue
                near = any(
                    is_floor(tx + dx, ty + dy)
                    for dy in range(-r, r + 1)
                    for dx in range(-r, r + 1)
                )
                if not near:
                    continue
                surf.fill(wall_c, (px, py, TILE, TILE))
                mx, my = WALL_MARK_POS
                mw, mh = WALL_MARK_SIZE
                surf.fill(edge_c, (px + mx, py + my, mw, mh))
                if is_floor(tx, ty + 1):
                    lip_y = py + TILE - WALL_LIP_PX
                    surf.fill(edge_c, (px, lip_y, TILE, WALL_LIP_PX))
                    for x in range(0, TILE, WALL_LIP_STRIPE_PX):
                        surf.fill(wall_c, (px + x, lip_y, 1, WALL_LIP_PX))
                else:
                    surf.fill(edge_c, (px, py + TILE - 1, TILE, 1))
        floor.surface = surf
        return surf

    # ── Einstök tiles ─────────────────────────────
    @staticmethod
    def _draw_floor_tile(surf, px, py, h, floor_c, floor2_c):
        if h % FLOOR2_ONE_IN == 0:
            base, spot = floor2_c, floor_c
        else:
            base, spot = floor_c, floor2_c
        surf.fill(base, (px, py, TILE, TILE))
        sw, sh = FLOOR_SPOT_SIZE
        sx = (h >> 8) % (TILE - sw + 1)
        sy = (h >> 16) % (TILE - sh + 1)
        surf.fill(spot, (px + sx, py + sy, sw, sh))

    @staticmethod
    def _draw_threshold(surf, floor, tx, ty, px, py, edge_c):
        """1 px þröskuldur þvert á gönguleiðina.

        Dyra-tile hlið við hlið (lárétt): gengið lóðrétt í gegn, lárétt lína.
        Hvort ofan á öðru: lóðrétt lína.
        """
        def is_door(x, y):
            return floor.in_bounds(x, y) and floor.tiles[y][x] == T_DOOR

        if is_door(tx - 1, ty) or is_door(tx + 1, ty):
            surf.fill(edge_c, (px, py + DOOR_THRESHOLD_POS, TILE, 1))
        else:
            surf.fill(edge_c, (px + DOOR_THRESHOLD_POS, py, 1, TILE))

    @staticmethod
    def _draw_crack(surf, px, py, h):
        span = TILE - 2 * CRACK_MARGIN
        step = span / (CRACK_POINTS - 1)
        points = []
        for i in range(CRACK_POINTS):
            x = px + CRACK_MARGIN + round(i * step)
            y = py + CRACK_MARGIN + (h >> (4 * i + 3)) % (span + 1)
            points.append((x, y))
        pygame.draw.lines(surf, _rgb(CRACK_COLOR), False, points)

    @staticmethod
    def _draw_ice(surf, px, py, h):
        surf.fill(_rgb(ICE_COLOR), (px, py, TILE, TILE))
        gw, gh = ICE_GLINT_SIZE
        gx = (h >> 8) % (TILE - gw + 1)
        gy = (h >> 16) % (TILE - gh + 1)
        surf.fill(_rgb(ICE_GLINT_COLOR), (px + gx, py + gy, gw, gh))

    @staticmethod
    def _draw_bones(surf, px, py, h):
        color = _rgb(BONE_COLOR)
        x0 = px + (h >> 8) % (TILE - BONE_LEN + 1)
        span = TILE - 2 * BONE_MARGIN
        y = py + BONE_MARGIN + (h >> 16) % span
        surf.fill(color, (x0, y, BONE_LEN, 1))
        for x in (x0, x0 + BONE_LEN - 1):
            surf.fill(color, (x, y - BONE_END_PX, 1, 2 * BONE_END_PX + 1))
