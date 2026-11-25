"""Room: eitt herbergi á hæð (kafli 13 og 20)."""

from ..config import TILE


class Room:
    def __init__(self, index, x, y, w, h, cell, room_type="combat"):
        self.index = index
        self.x = x                 # innra gólf í tiles (án veggja)
        self.y = y
        self.w = w
        self.h = h
        self.cell = cell           # (x, y, w, h) reitsins
        self.type = room_type
        self.state = "unseen"      # "unseen" | "active" | "cleared"
        self.connections = []      # index tengdra herbergja
        self.doors = []            # hverjar dyr: [(tx, ty), (tx, ty)]
        self.braziers = []         # (tx, ty)
        self.pillars = []          # (tx, ty) efra vinstra horns 2 × 2 súlu

    def contains_tile(self, tx, ty):
        return self.x <= tx < self.x + self.w and self.y <= ty < self.y + self.h

    def center_tile(self):
        return (self.x + self.w // 2, self.y + self.h // 2)

    def center_px(self):
        return ((self.x + self.w / 2) * TILE, (self.y + self.h / 2) * TILE)

    def interior_tiles(self):
        for ty in range(self.y, self.y + self.h):
            for tx in range(self.x, self.x + self.w):
                yield tx, ty

    def __repr__(self):
        return (f"Room({self.index}, {self.type}, x={self.x}, y={self.y}, "
                f"w={self.w}, h={self.h})")
