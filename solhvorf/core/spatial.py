"""SpatialHash: grid með 32 px reitum sem finnur nágranna hratt (kafli 24)."""

import math

CELL_PX = 32                # reitastærð (kafli 24)


class SpatialHash:
    def __init__(self, cell=CELL_PX):
        self.cell = cell
        self._cells = {}

    def clear(self):
        self._cells.clear()

    def _range(self, x0, y0, x1, y1):
        c = self.cell
        return (math.floor(x0 / c), math.floor(y0 / c),
                math.floor(x1 / c), math.floor(y1 / c))

    def insert(self, obj, x, y, radius):
        cx0, cy0, cx1, cy1 = self._range(x - radius, y - radius, x + radius, y + radius)
        cells = self._cells
        for cy in range(cy0, cy1 + 1):
            for cx in range(cx0, cx1 + 1):
                cells.setdefault((cx, cy), []).append(obj)

    def query(self, x0, y0, x1, y1):
        cx0, cy0, cx1, cy1 = self._range(x0, y0, x1, y1)
        out, seen = [], set()
        cells = self._cells
        for cy in range(cy0, cy1 + 1):
            for cx in range(cx0, cx1 + 1):
                for obj in cells.get((cx, cy), ()):
                    oid = id(obj)
                    if oid not in seen:
                        seen.add(oid)
                        out.append(obj)
        return out

    def query_circle(self, x, y, radius):
        return self.query(x - radius, y - radius, x + radius, y + radius)
