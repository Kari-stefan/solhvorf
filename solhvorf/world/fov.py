"""Fov: sjónlína með samhverfu shadowcasting (kafli 13, „Sjónlína og leiðarval“).

Útgáfa af „symmetric shadowcasting“ (Albert Ford): ef gólf-tile A sér
gólf-tile B þá sér B líka A. Hallatölur eru geymdar sem heiltölubrot
(teljari, nefnari > 0) svo samanburður sé nákvæmur. `floor.is_wall` ræður
hvað stöðvar sjón, svo tile í `floor.blocked` stöðva hana líka.
"""

# (depth-ás, col-ás) -> heimshnit: (dx_col, dy_col, dx_depth, dy_depth)
_QUADRANTS = (
    (1, 0, 0, -1),   # norður
    (1, 0, 0, 1),    # suður
    (0, 1, 1, 0),    # austur
    (0, 1, -1, 0),   # vestur
)


def _round_ties_up(num, den):
    """floor(num/den + 1/2), den > 0."""
    return (2 * num + den) // (2 * den)


def _round_ties_down(num, den):
    """ceil(num/den - 1/2), den > 0."""
    return -((den - 2 * num) // (2 * den))


class Fov:
    @staticmethod
    def compute(floor, tx, ty, radius):
        visible = {(tx, ty)}
        r2 = radius * radius
        is_wall = floor.is_wall

        for cx, cy, dx, dy in _QUADRANTS:
            def to_world(depth, col):
                return tx + col * cx + depth * dx, ty + col * cy + depth * dy

            # Hver röð: (depth, start_num, start_den, end_num, end_den)
            stack = [(1, -1, 1, 1, 1)]
            while stack:
                depth, sn, sd, en, ed = stack.pop()
                if depth > radius:
                    continue
                min_col = _round_ties_up(depth * sn, sd)
                max_col = _round_ties_down(depth * en, ed)
                prev_wall = None          # None = ekkert fyrra tile í röðinni
                for col in range(min_col, max_col + 1):
                    wx, wy = to_world(depth, col)
                    wall = is_wall(wx, wy)
                    in_range = depth * depth + col * col <= r2
                    if in_range and (wall or (col * sd >= depth * sn
                                              and col * ed <= depth * en)):
                        visible.add((wx, wy))
                    if prev_wall is True and not wall:
                        # ný byrjunarhalla: slope(tile) = (2col - 1) / (2depth)
                        sn, sd = 2 * col - 1, 2 * depth
                    if prev_wall is False and wall:
                        stack.append((depth + 1, sn, sd, 2 * col - 1, 2 * depth))
                    prev_wall = wall
                if prev_wall is False:
                    stack.append((depth + 1, sn, sd, en, ed))
        return visible
