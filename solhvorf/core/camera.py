"""Camera: fylgir leikmanni, klemmd við jaðra hæðar, screen shake (kafli 16).

Hristingur: max_offset_px × trauma² × noise(time × freq_hz) × shake_scale,
þar sem noise er deterministic summa af sínusum og skilar (x, y) í [-1, 1].
"""

import math

from pygame.math import Vector2

from ..config import SHAKE, VIEW

# Lögun noise-fallsins (ekki spilunartölur): tvær sínusbylgjur per ás.
# Vægin summast í 1.0 svo útkoman er alltaf í [-1, 1].
_NOISE_X = ((0.6, 1.0, 0.0), (0.4, 2.17, 1.3))   # (vægi, tíðni, fasi)
_NOISE_Y = ((0.6, 1.13, 2.1), (0.4, 2.71, 0.4))


def _wave(t, parts):
    return sum(w * math.sin(f * t + p) for w, f, p in parts)


def noise(t):
    """Deterministic 2D noise í [-1, 1] × [-1, 1]."""
    return _wave(t, _NOISE_X), _wave(t, _NOISE_Y)


class Camera:
    def __init__(self, view=VIEW):
        self.view = (int(view[0]), int(view[1]))
        self.pos = Vector2(0, 0)
        self.prev_pos = Vector2(0, 0)
        self.trauma = 0.0
        self.shake_scale = 1.0
        self.time = 0.0
        self.world_w = self.view[0]
        self.world_h = self.view[1]
        self.locked = None  # (x, y, w, h) í heims-px eða None

    # ── Jaðrar ────────────────────────────────────
    def set_bounds(self, world_w, world_h):
        self.world_w = world_w
        self.world_h = world_h

    def lock(self, rect=None):
        """Læsir sýn við rétthyrning (x, y, w, h); None aflæsir."""
        if rect is None:
            self.locked = None
        else:
            x, y, w, h = rect[0], rect[1], rect[2], rect[3]
            self.locked = (x, y, w, h)

    def _bounds(self):
        if self.locked is not None:
            return self.locked
        return (0, 0, self.world_w, self.world_h)

    @staticmethod
    def _clamp_axis(value, lo, size, view):
        if size <= view:
            return lo + (size - view) / 2
        return max(lo, min(lo + size - view, value))

    # ── Hreyfing ──────────────────────────────────
    def follow(self, target):
        bx, by, bw, bh = self._bounds()
        x = target[0] - self.view[0] / 2
        y = target[1] - self.view[1] / 2
        self.pos.x = self._clamp_axis(x, bx, bw, self.view[0])
        self.pos.y = self._clamp_axis(y, by, bh, self.view[1])

    def snap(self):
        self.prev_pos = Vector2(self.pos)

    # ── Hristingur ────────────────────────────────
    def add_trauma(self, amount):
        self.trauma = min(1.0, self.trauma + amount)

    def update(self, dt):
        self.prev_pos = Vector2(self.pos)
        self.trauma = max(0.0, self.trauma - SHAKE["decay_per_s"] * dt)
        self.time += dt

    def shake(self):
        """Núverandi hliðrun hristings í heims-px (x, y)."""
        if self.trauma <= 0.0 or self.shake_scale <= 0.0:
            return 0.0, 0.0
        amp = SHAKE["max_offset_px"] * self.trauma ** 2 * self.shake_scale
        nx, ny = noise(self.time * SHAKE["freq_hz"])
        return amp * nx, amp * ny

    def offset(self, alpha=1.0):
        x = self.prev_pos.x + (self.pos.x - self.prev_pos.x) * alpha
        y = self.prev_pos.y + (self.pos.y - self.prev_pos.y) * alpha
        sx, sy = self.shake()
        return int(round(x + sx)), int(round(y + sy))
