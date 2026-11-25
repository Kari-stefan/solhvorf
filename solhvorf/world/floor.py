"""Floor: tile-grid hæðar (kafli 20). Lágmarksútgáfa; klárast í M2.

Hreint gagnalíkan: flytur ekki inn pygame.display og teiknar ekkert.
Gólfmyndin (`surface`) er búin til af AssetFactory.floor_surface().
"""

T_WALL, T_FLOOR, T_DOOR, T_CRACK, T_ICE, T_BONES = 0, 1, 2, 3, 4, 5


class Floor:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.tiles = [[T_WALL] * w for _ in range(h)]  # tiles[ty][tx]
        self.rooms = []
        self.seen = set()
        self.surface = None

    def in_bounds(self, tx, ty):
        return 0 <= tx < self.w and 0 <= ty < self.h

    def is_wall(self, tx, ty):
        if not self.in_bounds(tx, ty):
            return True
        return self.tiles[ty][tx] == T_WALL

    def fill_rect(self, tx, ty, w, h, tile):
        for y in range(max(0, ty), min(self.h, ty + h)):
            row = self.tiles[y]
            for x in range(max(0, tx), min(self.w, tx + w)):
                row[x] = tile
