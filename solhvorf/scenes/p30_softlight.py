"""Senur P30 (mjúkt myrkur): sjónlínumaskinn mjúkur í rúmi og tíma.

soft_edges        bardagaherbergi í Hraunhellum með fjórum súlum, Sunna kyrr neðst til
                  vinstri með lýsi 45: skuggar súlnanna og brún sjónlínunnar.
soft_ring         öll 1. hæð hefur sést; Sunna á gangi út frá upphafsherberginu: engin
                  brún á að sjást í 12 tiles fjarlægð (sýnilegt rennur í séð).
soft_walk_strip   Sunna gengur eftir gangi inn í óséð herbergi: 6 rammar, 4 skref á milli
                  (ný tiles birtast mjúklega).
soft_brazier      logandi eldstæði í horni við súlu: klippta ljósið með mjúkri brún.
"""

from collections import deque

from pygame.math import Vector2

from ..config import TILE
from . import scene
from .base import key_down, new_run, protect, put_player, room_of, step, veteran

PILLAR_ROOM_B1 = 3                  # bardagaherbergi 1. hæðar með fjórum súlum
EDGES_TILE = (68, 10)               # neðst til vinstri í herberginu
EDGES_OIL = 45
BRAZIER_ROOM_B1 = 7                 # bardagaherbergi 1. hæðar með tveimur súlum
BRAZIER_TILE = (53, 44)             # eldstæðið neðst til vinstri, súla (55, 42) við hliðina
BRAZIER_PLAYER_TILE = (54, 38)
SETTLE_STEPS = 30                   # dofnanir búnar (fade_ms 160, sjónfjarlægð 400 ms)


def _center(t):
    return Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)


def _pillar_room(game, oil=EDGES_OIL, index=PILLAR_ROOM_B1):
    """Herbergið hreinsað fyrir fram (enginn bardagi, engar viðvaranir í myndinni)."""
    veteran(game)
    run = new_run(game)
    protect(run, oil=oil)
    room = room_of(run, "combat", index=index)
    room.state = "cleared"
    return run, room


@scene("soft_edges", steps=2)
def soft_edges(game):
    """Súlur í Hraunhellum með lýsi 45: mjúkir skuggar og mjúk brún sjónlínunnar."""
    run, _ = _pillar_room(game)
    put_player(run, _center(EDGES_TILE))
    step(game, SETTLE_STEPS)
    protect(run, oil=EDGES_OIL)


def _corridor_path(run, room, door_index=0):
    """Leið (tiles) frá dyrum `room` eftir gangi að fyrsta tile annars herbergis."""
    floor = run.floor
    rooms = floor.rooms
    door = sorted(room.doors[door_index])[0]
    prev = {door: None}
    queue = deque([door])
    while queue:
        t = queue.popleft()
        other = next((r for r in rooms if r is not room and r.contains_tile(*t)), None)
        if other is not None:
            path = []
            while t is not None:
                path.append(t)
                t = prev[t]
            return path[::-1], other
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (t[0] + dx, t[1] + dy)
            if n in prev or room.contains_tile(*n) or floor.is_wall(*n) \
                    or not floor.is_floor_tile(*n):
                continue
            prev[n] = t
            queue.append(n)
    return [door], room


@scene("soft_ring", steps=2)
def soft_ring(game):
    """Öll hæðin séð áður; Sunna á gangi: engin hringbrún í 12 tiles fjarlægð."""
    veteran(game)
    run = new_run(game)
    protect(run)
    floor = run.floor
    floor.seen.update((x, y) for y in range(floor.h) for x in range(floor.w)
                      if floor.is_floor_tile(x, y) or floor.is_wall(x, y))
    for r in floor.rooms:
        if r.state == "unseen":
            r.state = "active"
    path, _ = _corridor_path(run, floor.start_room)
    put_player(run, _center(path[len(path) // 2]))
    step(game, SETTLE_STEPS)


WALK_BACK = 6                       # tiles frá dyrum hins herbergisins
WALK_ROOM, WALK_DOOR = 5, 2         # beinn gangur (x = 58) úr herbergi 5 niður í herbergi 7


def _key_toward(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    if abs(dx) >= abs(dy):
        return "d" if dx > 0 else "a"
    return "s" if dy > 0 else "w"


@scene("soft_walk_strip", steps=1,
       strip=dict(frames=6, every=4, rect=(200, 120, 240, 232), scale=2))
def soft_walk_strip(game):
    """Sunna gengur eftir gangi inn í óséð herbergi (ný tiles birtast mjúklega)."""
    veteran(game)
    run = new_run(game)
    protect(run)
    path, _ = _corridor_path(run, room_of(run, "combat", index=WALK_ROOM), WALK_DOOR)
    k = max(0, len(path) - 1 - WALK_BACK)
    put_player(run, _center(path[k]))
    step(game, SETTLE_STEPS)
    key_down(game, _key_toward(path[k], path[min(len(path) - 1, k + 1)]))
    step(game, 6)


@scene("soft_brazier", steps=2)
def soft_brazier(game):
    """Logandi eldstæði við súlu: ljósið klippt við sjónlínu þess, með mjúkri brún."""
    run, _ = _pillar_room(game, oil=30, index=BRAZIER_ROOM_B1)
    target = _center(BRAZIER_TILE)
    for b in run.braziers:
        if (b.pos - target).length() < 1:
            b.ignite()
    put_player(run, _center(BRAZIER_PLAYER_TILE))
    step(game, SETTLE_STEPS)
    protect(run, oil=30)
