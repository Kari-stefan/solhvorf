"""FlowField: BFS-fjarlægð frá einu tile yfir alla hæðina (kafli 13).

4 nágrannar, engin ská-skref. Veggir og tile sem nást ekki fá -1.
"""

from collections import deque

_NEIGHBOURS = ((0, -1), (1, 0), (0, 1), (-1, 0))


class FlowField:
    def __init__(self):
        self.w = 0
        self.h = 0
        self.dist = []
        self.origin = None

    def compute(self, floor, tx, ty):
        w, h = floor.w, floor.h
        dist = [[-1] * w for _ in range(h)]
        self.w, self.h, self.dist, self.origin = w, h, dist, (tx, ty)
        if floor.is_wall(tx, ty):
            return
        is_wall = floor.is_wall
        dist[ty][tx] = 0
        q = deque([(tx, ty)])
        while q:
            x, y = q.popleft()
            d = dist[y][x] + 1
            for ox, oy in _NEIGHBOURS:
                nx, ny = x + ox, y + oy
                if 0 <= nx < w and 0 <= ny < h and dist[ny][nx] < 0 \
                        and not is_wall(nx, ny):
                    dist[ny][nx] = d
                    q.append((nx, ny))

    def value(self, tx, ty):
        if 0 <= tx < self.w and 0 <= ty < self.h:
            return self.dist[ty][tx]
        return -1

    def next_step(self, tx, ty):
        best = self.value(tx, ty)
        step = (tx, ty)
        if best < 0:
            return step
        for ox, oy in _NEIGHBOURS:
            v = self.value(tx + ox, ty + oy)
            if 0 <= v < best:
                best = v
                step = (tx + ox, ty + oy)
        return step
