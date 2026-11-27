"""Senur V14 (sléttir skuggar): geo-skuggarnir og varaleiðin hlið við hlið.

v14_pillar_walk_strip   Sunna gengur til hægri milli súlnaraðanna í bardagaherbergi 1.
                        hæðar (fjórar súlur, hreinsað; herbergið við hægri jaðar hæðar,
                        svo myndavélin stendur kyrr): 6 rammar, 8 skref á milli; ræman
                        sýnir neðri helminginn (kortið er yfir þeim efri): skuggar neðri
                        súlnaraðarinnar snúast.
v14_tile_fight_b2       sama uppstilling og fight_b2 með varaleiðinni (LightMap(shadows="tile")).
v14_tile_soft_brazier   sama uppstilling og soft_brazier með varaleiðinni.
"""

from pygame.math import Vector2

from ..config import TILE
from ..render.lighting import LightMap
from . import scene
from .base import fight_b2, key_down, protect, put_player, step
from .p30_softlight import EDGES_OIL, PILLAR_ROOM_B1, SETTLE_STEPS, _pillar_room, soft_brazier

WALK_KEY = "d"                      # Sunna gengur til hægri fram hjá súlunni
WALK_START = (-3, 2)                # tiles frá efra vinstra horni fyrstu súlunnar: röðin
                                    # milli súlnaraðanna, við vinstri vegg herbergisins


def _pillars(run, room):
    """Efri vinstri tile 2 × 2 súlna (vegg-tiles inni í herberginu), í röð."""
    floor = run.floor
    out = []
    for ty in range(room.y + 1, room.y + room.h - 1):
        for tx in range(room.x + 1, room.x + room.w - 1):
            if floor.is_wall(tx, ty) and not floor.is_wall(tx - 1, ty) \
                    and not floor.is_wall(tx, ty - 1):
                out.append((tx, ty))
    return out


@scene("v14_pillar_walk_strip", steps=1,
       strip=dict(frames=6, every=8, rect=(432, 92, 208, 100), scale=2))
def v14_pillar_walk_strip(game):
    """Sunna gengur til hægri fram hjá súlu (lýsi 45): skugginn snýst samfellt."""
    run, room = _pillar_room(game, oil=EDGES_OIL, index=PILLAR_ROOM_B1)
    pillars = _pillars(run, room)
    px, py = pillars[0]
    start = (px + WALK_START[0], py + WALK_START[1])
    put_player(run, Vector2((start[0] + 0.5) * TILE, (start[1] + 0.5) * TILE))
    step(game, SETTLE_STEPS)
    protect(run, oil=EDGES_OIL)
    key_down(game, WALK_KEY)


def _tile_lightmap(game):
    """Varaleiðin: LightMap(shadows="tile") í stað geo-leiðarinnar í runinu sem er virkt
    (sjónlínan sett strax, eins og á nýrri hæð)."""
    from ..states.run import RunState
    run = next(s for s in reversed(game.stack.states) if isinstance(s, RunState))
    lm = LightMap(shadows="tile")
    lm.update(0.0)
    run.lightmap = lm
    run._last_tile = None
    run._update_sight()
    return run


@scene("v14_tile_fight_b2", steps=8)
def v14_tile_fight_b2(game):
    """fight_b2 með varaleiðinni (mjúkir tile-maskar P30), til samanburðar."""
    fight_b2(game)
    _tile_lightmap(game)


@scene("v14_tile_soft_brazier", steps=2)
def v14_tile_soft_brazier(game):
    """soft_brazier með varaleiðinni (mjúkir tile-maskar P30), til samanburðar."""
    soft_brazier(game)
    _tile_lightmap(game)
