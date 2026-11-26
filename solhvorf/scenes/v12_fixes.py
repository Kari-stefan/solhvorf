"""Senur V12 (skyndilagfæringar á útliti): Sunna í eigin lampaljósi og svellbrúnir.

v12_sunna_lamp_strip: Sunna gengur til hægri í myrku herbergi á 1. hæð (öll eldstæði
slökkt, fullt lýsi); ræman sýnir hana stækkaða ×4, svo sést að bjarmi lampans gerir hana
ekki að gulhvítri klessu (gat í bjarmann, logi lampans helst).

v12_ice_edges: salur Jólakattarins án Boss í fullu ljósi; ræman klippir svæði með
svellflekum: óregluleg hrímbrún á gólfinu meðfram svellinu og glampar sem liggja yfir
brúnina.
"""

from pygame.math import Vector2

from ..config import TILE, VIEW
from . import scene
from .base import (braziers_in, hall_center, key_down, new_run, open_tile_center, protect,
                   put_player, room_of, step, veteran)

LAMP_OIL = 100
SUNNA_WALK_FROM = (-24, 0)          # Sunna byrjar vinstra megin við miðju herbergisins
WALK_CLEAR_TILES = 4                # opin tiles til hægri (ræman: um 50 px gangur)
SUNNA_RECT = (VIEW[0] // 2 - 16, VIEW[1] // 2 - 26, 72, 48)    # um Sunnu (myndavélin fylgir)
ICE_RECT = (232, 168, 176, 108)     # salurinn er í miðjum skjá (læst myndavél)
FULL_LIGHT_MULT = 3.0


def _centered(run, room):
    """Myndavélin nær að miðja Sunnu í herberginu (ekki klemmd við jaðar hæðar)."""
    cx, cy = room.center_px()
    fw, fh = run.floor.w * TILE, run.floor.h * TILE
    return (VIEW[0] / 2 + 48 <= cx <= fw - VIEW[0] / 2 - 48) and (
        VIEW[1] / 2 <= cy <= fh - VIEW[1] / 2)


def _walk_start(run, room):
    """Opið gólf-tile næst miðju herbergisins (vinstra megin) með WALK_CLEAR_TILES opin
    tiles til hægri, svo Sunna gangi alla ræmuna án þess að rekast á stólpa."""
    floor = run.floor
    open_tiles = set(run._open_tiles(floor, room.interior_tiles()))
    c = Vector2(room.center_px()) + Vector2(SUNNA_WALK_FROM)
    good = [(tx, ty) for tx, ty in open_tiles
            if all((tx + k, ty) in open_tiles for k in range(1, WALK_CLEAR_TILES + 1))]
    if not good:
        return open_tile_center(run, c, room)
    tx, ty = min(good, key=lambda t: (((t[0] + 0.5) * TILE - c.x) ** 2
                                      + ((t[1] + 0.5) * TILE - c.y) ** 2, t))
    return Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)


@scene("v12_sunna_lamp_strip", steps=8,
       strip=dict(frames=8, every=4, rect=SUNNA_RECT, scale=4))
def v12_sunna_lamp_strip(game):
    """Sunna gengur í eigin lampaljósi (lýsi 100, eldstæðin slökkt), ×4."""
    veteran(game)
    run = new_run(game, biome=1)
    rooms = [r for r in run.floor.rooms if r.type == "combat" and _centered(run, r)]
    room = rooms[0] if rooms else room_of(run, "combat")
    room.state = "cleared"              # enginn bardagi hefst
    protect(run, oil=LAMP_OIL)
    for b in run.braziers:
        if b.lit:
            b.snuff()
    put_player(run, _walk_start(run, room))
    step(game, 2)
    for b in braziers_in(run, room):
        if b.lit:
            b.snuff()
    protect(run, oil=LAMP_OIL)
    key_down(game, "d")


@scene("v12_ice_edges", steps=30,
       strip=dict(frames=4, every=20, rect=ICE_RECT, scale=3))
def v12_ice_edges(game):
    """Svellbrúnir í sal Jólakattarins (án Boss, fullt ljós): hrímbrún og glampar."""
    veteran(game)
    run = new_run(game, biome=2, weapon="sax")
    protect(run)
    run.ctx.bosses_defeated.extend(("natttroll", "jolakottur"))
    run._debug_boss()
    step(game, 2)
    run.camera.lock(run.hall_rect_px())
    put_player(run, hall_center(run) + Vector2(0, 40))
    protect(run)
    for b in run.hall_braziers():
        if not b.lit:
            b.ignite()
    run.player.lantern.light_mult = FULL_LIGHT_MULT
