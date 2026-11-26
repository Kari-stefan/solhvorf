"""Senur P07 (ljós og andrúmsloft): bjarmi, logar og loft hvers biome.

atmo_b1–b3: bardagaherbergi hvers biome án óvina, lýsi 80, eitt eldstæði logandi og
annað slökkt, Sunna nálægt miðju. Ræmurnar sýna hreyfingu: atmo_strip (Hraunhellar:
eldstæði og sprungur), snow_strip (Íshellar: snjór og glit) og lamp_low_strip (lýsi 12:
lampinn flöktir og sótar).
"""

from pygame.math import Vector2

from ..config import TILE, VIEW
from ..world.floor import T_CRACK
from . import scene
from .base import (FIGHT_ROOM_B1, FIGHT_ROOM_B2, FIGHT_ROOM_B3, TEST_CENTER, braziers_in,
                   new_run, open_tile_center, protect, put_player, room_of, step, veteran)

ATMO_OIL = 80
LOW_OIL = 12
ATMO_STEPS = 30
STRIP_RECT = (TEST_CENTER[0] - 150, TEST_CENTER[1] - 90, 300, 180)
LAMP_RECT = (TEST_CENTER[0] - 40, TEST_CENTER[1] - 34, 80, 56)
PLAYER_FROM_BRAZIER = 40       # atmo_strip: Sunna um 2.5 tile frá eldstæðinu
PLAYER_OFFSET = (12, 20)        # Sunna aðeins neðan við miðju (eldstæði sjást ofar)


def _quiet(run, room):
    room.state = "cleared"      # enginn bardagi hefst


def _one_lit(run, room):
    """Eitt eldstæði herbergisins logar (það efra), hin eru slökkt."""
    braz = sorted(braziers_in(run, room), key=lambda b: (b.pos.y, b.pos.x))
    for i, b in enumerate(braz):
        if i == 0:
            if not b.lit:
                b.ignite()
        elif b.lit:
            b.snuff()


def _atmo_room(game, biome, index, oil=ATMO_OIL):
    veteran(game)
    run = new_run(game, biome=biome)
    room = room_of(run, "combat", index=index)
    _quiet(run, room)
    protect(run, oil=oil)
    c = Vector2(room.center_px()) + Vector2(PLAYER_OFFSET)
    put_player(run, open_tile_center(run, c, room))
    _one_lit(run, room)
    step(game, 2)
    _one_lit(run, room)
    return run, room


@scene("atmo_b1", steps=ATMO_STEPS)
def atmo_b1(game):
    """Hraunhellar: bjarmi lampa og eldstæðis, sprungur sem glóa, glóð og ryk."""
    _atmo_room(game, 1, FIGHT_ROOM_B1)


@scene("atmo_b2", steps=ATMO_STEPS)
def atmo_b2(game):
    """Íshellar: snjókorn í tveimur lögum, glit á svelli, andardráttur Sunnu."""
    _atmo_room(game, 2, FIGHT_ROOM_B2)


@scene("atmo_b3", steps=ATMO_STEPS)
def atmo_b3(game):
    """Grýluhellir: aska og sót, glóð sem berst frá eldstæðinu, glóð í hornum."""
    _atmo_room(game, 3, FIGHT_ROOM_B3)


def _centered(run, room):
    """Myndavélin nær að miðja Sunnu í miðju herbergisins (ekki klemmd við jaðar hæðar)."""
    cx, cy = room.center_px()
    fw, fh = run.floor.w * TILE, run.floor.h * TILE
    return (VIEW[0] / 2 <= cx <= fw - VIEW[0] / 2) and (VIEW[1] / 2 <= cy <= fh - VIEW[1] / 2)


def _strip_room(game, biome, oil):
    """Herbergi (ekki Boss-salur) með eldstæði þar sem Sunna er í miðjum skjá."""
    veteran(game)
    run = new_run(game, biome=biome)
    rooms = [r for r in run.floor.rooms if r.type != "boss" and braziers_in(run, r)]
    room = next((r for r in rooms if r.type == "combat" and _centered(run, r)),
                next((r for r in rooms if _centered(run, r)), rooms[0]))
    _quiet(run, room)
    protect(run, oil=oil)
    put_player(run, open_tile_center(run, Vector2(room.center_px()), room))
    _one_lit(run, room)
    step(game, 2)
    _one_lit(run, room)
    return run, room


def _crack_room(run):
    """Herbergi 1. hæðar með eldstæði og flestum sprungum (fast val út frá hæðinni)."""
    floor = run.floor
    best, best_n = None, -1
    for room in floor.rooms:
        if room.type in ("boss",) or not braziers_in(run, room) or not _centered(run, room):
            continue
        n = sum(1 for tx, ty in room.interior_tiles() if floor.tiles[ty][tx] == T_CRACK)
        if n > best_n:
            best, best_n = room, n
    return best


@scene("atmo_strip", steps=4,
       strip=dict(frames=6, every=15, rect=STRIP_RECT, scale=3))
def atmo_strip(game):
    """Hraunhellar: eldstæði og sprungur, 6 rammar með 15 skrefa bili."""
    veteran(game)
    run = new_run(game, biome=1)
    room = _crack_room(run)
    _quiet(run, room)
    protect(run, oil=ATMO_OIL)
    floor = run.floor
    braz = sorted(braziers_in(run, room), key=lambda b: (b.pos.y, b.pos.x))
    for b in braz:
        if not b.lit:
            b.ignite()
    cracks = [Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)
              for tx, ty in room.interior_tiles() if floor.tiles[ty][tx] == T_CRACK]
    target = braz[0].pos
    if cracks:
        near = min(cracks, key=lambda c: ((c - target).length_squared(), c.x, c.y))
        d = near - target
        if d.length() > 1:
            target = target + d.normalize() * min(d.length() / 2 + 8, PLAYER_FROM_BRAZIER)
    else:
        target = target + Vector2(0, PLAYER_FROM_BRAZIER)
    put_player(run, open_tile_center(run, target, room))
    step(game, 2)


@scene("snow_strip", steps=4,
       strip=dict(frames=6, every=15, rect=STRIP_RECT, scale=3))
def snow_strip(game):
    """Íshellar: snjórinn fellur og svellið glampar, 6 rammar með 15 skrefa bili."""
    _strip_room(game, 2, ATMO_OIL)


@scene("lamp_low_strip", steps=4,
       strip=dict(frames=8, every=6, rect=LAMP_RECT, scale=4))
def lamp_low_strip(game):
    """Lýsi 12: lampinn flöktir óreglulega, dökknar í kippum og sótar."""
    _strip_room(game, 1, LOW_OIL)
