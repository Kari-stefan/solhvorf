"""P03 · Dýpt og skraut hæða: senur í fullri birtu til að sjá skrautið sjálft.

Herbergin eru án óvina: Sunna stendur í herberginu, öll eldstæði þess loga, lýsið
er 100 og lampinn lýsir langt (light_mult), svo veggir, gólf og skraut sjáist.
Grunnsenurnar (fight_b1 o.fl.) sýna sama skraut í venjulegu ljósi.
"""

from pygame.math import Vector2

from . import scene
from .base import (FIGHT_ROOM_B1, FIGHT_ROOM_B2, FIGHT_ROOM_B3, braziers_in, new_run,
                   open_tile_center, protect, put_player, room_of, step, veteran)

FULL_LIGHT_MULT = 3.0           # lampinn lýsir allt herbergið
DETAIL_STEPS = 20


def _full_light(run, room, extra=()):
    for b in list(braziers_in(run, room)) + list(extra):
        if not b.lit:
            b.ignite()
    protect(run, oil=100)
    run.player.lantern.light_mult = FULL_LIGHT_MULT


def _quiet_room(game, biome, rtype, index=None, offset=(0, 0)):
    """Sunna í herbergi án óvina (herbergið merkt hreinsað svo bardagi hefjist ekki)."""
    veteran(game)
    run = new_run(game, biome=biome)
    room = room_of(run, rtype, index=index)
    room.state = "cleared"
    protect(run)
    c = Vector2(room.center_px()) + Vector2(offset)
    put_player(run, open_tile_center(run, c, room))
    _full_light(run, room)
    step(game, 2)
    _full_light(run, room)
    return run, room


@scene("detail_b1", steps=DETAIL_STEPS)
def detail_b1(game):
    """Hraunhellar: bardagaherbergið úr fight_b1 án óvina, í fullri birtu."""
    _quiet_room(game, 1, "combat", index=FIGHT_ROOM_B1)


@scene("detail_b2", steps=DETAIL_STEPS)
def detail_b2(game):
    """Íshellar: bardagaherbergið úr fight_b2 án óvina, í fullri birtu."""
    _quiet_room(game, 2, "combat", index=FIGHT_ROOM_B2)


@scene("detail_b3", steps=DETAIL_STEPS)
def detail_b3(game):
    """Grýluhellir: bardagaherbergið úr fight_b3 án óvina, í fullri birtu."""
    _quiet_room(game, 3, "combat", index=FIGHT_ROOM_B3)


@scene("detail_special", steps=DETAIL_STEPS)
def detail_special(game):
    """Rúnaherbergið á 1. hæð í fullri birtu: rúnahringurinn um steininn."""
    _quiet_room(game, 1, "rune", offset=(0, 48))


@scene("detail_boss", steps=DETAIL_STEPS)
def detail_boss(game):
    """Boss-salur 1. hæðar án Boss (Nátttröllið sigrað), í fullri birtu: merkið í miðju."""
    veteran(game)
    run = new_run(game, biome=1)
    protect(run)
    run.ctx.bosses_defeated.append("natttroll")
    run._debug_boss()
    hall = run.floor.boss_room
    put_player(run, open_tile_center(run, Vector2(hall.center_px()) + Vector2(0, 72), hall))
    run.camera.lock(run.hall_rect_px())
    run.camera.follow(run.player.pos)
    run.camera.snap()
    _full_light(run, hall, run.hall_braziers())
    step(game, 2)
    _full_light(run, hall)
