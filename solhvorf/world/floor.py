"""Floor: tile-grid hæðar (kafli 13 og 20).

Hreint gagnalíkan: flytur ekki inn pygame.display og teiknar ekkert.
Gólfmyndin (`surface`) er búin til af AssetFactory.floor_surface().
"""

from ..config import TILE

T_WALL, T_FLOOR, T_DOOR, T_CRACK, T_ICE, T_BONES = 0, 1, 2, 3, 4, 5
FLOOR_TILES = frozenset((T_FLOOR, T_DOOR, T_CRACK, T_ICE, T_BONES))


class Floor:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.tiles = [[T_WALL] * w for _ in range(h)]  # tiles[ty][tx]
        self.rooms = []
        self.seen = set()
        self.surface = None
        self.biome = 0               # 1–3; 0 ef óþekkt (prufuhæð)
        self.seed = 0                # seed tilraunarinnar sem tókst
        self.attempts = 0            # fjöldi tilrauna
        self.connections = []        # (index, index)
        self.barrels = []            # (tx, ty)
        self.blocked = set()         # tiles sem lokuð hlið/hurðir stöðva
        self.start_room = None
        self.boss_room = None

    def in_bounds(self, tx, ty):
        return 0 <= tx < self.w and 0 <= ty < self.h

    def is_wall(self, tx, ty):
        if not (0 <= tx < self.w and 0 <= ty < self.h):
            return True
        if self.tiles[ty][tx] == T_WALL:
            return True
        return bool(self.blocked) and (tx, ty) in self.blocked

    def is_floor_tile(self, tx, ty):
        """Gólf-tegund (óháð `blocked`)."""
        return self.in_bounds(tx, ty) and self.tiles[ty][tx] in FLOOR_TILES

    def fill_rect(self, tx, ty, w, h, tile):
        for y in range(max(0, ty), min(self.h, ty + h)):
            row = self.tiles[y]
            for x in range(max(0, tx), min(self.w, tx + w)):
                row[x] = tile

    def tile_at(self, pos):
        return (int(pos[0] // TILE), int(pos[1] // TILE))

    def room_at(self, pos):
        tx, ty = self.tile_at(pos)
        for room in self.rooms:
            if room.contains_tile(tx, ty):
                return room
        return None

    def rooms_of_type(self, room_type):
        return [r for r in self.rooms if r.type == room_type]
