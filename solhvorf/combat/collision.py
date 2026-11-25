"""Veggjaárekstur: hringur á móti tile-AABB (kafli 24).

Færsla fer x-ás fyrst og svo y-ás, svo verur stöðvast við vegg og renna
meðfram honum. CollisionSystem kemur í M4.
"""

import math

from pygame.math import Vector2

from ..config import TILE

# Nákvæmni snertingar: helmingunarleit þar til bilið er minna en þetta (px).
_CONTACT_EPS = 0.001
_SEARCH_ITERS = 40


def circle_hits_wall(is_wall, x, y, radius):
    """True ef hringurinn skarast við eitthvert vegg-tile (snerting telst ekki)."""
    r2 = radius * radius
    tx0 = math.floor((x - radius) / TILE)
    tx1 = math.floor((x + radius) / TILE)
    ty0 = math.floor((y - radius) / TILE)
    ty1 = math.floor((y + radius) / TILE)
    for ty in range(ty0, ty1 + 1):
        top = ty * TILE
        cy = min(max(y, top), top + TILE)
        dy = y - cy
        for tx in range(tx0, tx1 + 1):
            if not is_wall(tx, ty):
                continue
            left = tx * TILE
            cx = min(max(x, left), left + TILE)
            dx = x - cx
            if dx * dx + dy * dy < r2:
                return True
    return False


def _move_axis(is_wall, x, y, radius, d, axis):
    """Færir um d á einum ás. Skilar (nýtt gildi á ásnum, hit)."""
    start = x if axis == 0 else y

    def blocked(v):
        if axis == 0:
            return circle_hits_wall(is_wall, v, y, radius)
        return circle_hits_wall(is_wall, x, v, radius)

    target = start + d
    if not blocked(target):
        return target, False
    if blocked(start):
        # Byrjaði inni í vegg: hreyfist ekki inn í annan vegg.
        return start, True
    lo, hi = 0.0, 1.0          # lo: laust, hi: rekst á
    for _ in range(_SEARCH_ITERS):
        if (hi - lo) * abs(d) < _CONTACT_EPS:
            break
        mid = (lo + hi) / 2
        if blocked(start + d * mid):
            hi = mid
        else:
            lo = mid
    return start + d * lo, True


def move_circle(is_wall, pos, radius, delta):
    """Færir hring um delta (x fyrst, svo y). Skilar (ný staða, hit_x, hit_y).

    Færslunni er skipt í undirskref sem eru styttri en radíusinn svo hringurinn
    fari aldrei í gegnum vegg.
    """
    x, y = float(pos[0]), float(pos[1])
    dx, dy = float(delta[0]), float(delta[1])
    max_step = max(radius * 0.5, 0.5)
    steps = max(1, math.ceil(max(abs(dx), abs(dy)) / max_step))
    sx, sy = dx / steps, dy / steps
    hit_x = hit_y = False
    for _ in range(steps):
        if sx != 0.0:
            x, h = _move_axis(is_wall, x, y, radius, sx, 0)
            hit_x = hit_x or h
        if sy != 0.0:
            y, h = _move_axis(is_wall, x, y, radius, sy, 1)
            hit_y = hit_y or h
    return Vector2(x, y), hit_x, hit_y
