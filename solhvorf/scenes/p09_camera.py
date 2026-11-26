"""Senur P09 (myndavél og þungi): framsýn í miðunarátt og bakslag þegar högg hittir.

camera_look_strip: Sunna kyrr í herbergi Huldukonunnar á 1. hæð (fjarri jöðrum
heimsins); músin fer til hægri, svo upp, svo til vinstri. Allur skjárinn smækkaður (scale=1), svo framsýnin sést sem
hliðrun heimsins milli ramma.
camera_kick_strip: sveifla sem hittir draug; rammar með 1 skrefs bili frá högginu.
"""

from pygame.math import Vector2

from ..config import VIEW
from . import scene
from .base import (TEST_CENTER, add_enemy, aim, new_run, open_tile_center, place,
                   press_mouse, protect, put_player, room_of, step, to_screen, veteran)

LOOK_ROOM_TYPE = "merchant"  # herbergi 1. hæðar nálægt miðju heimsins (fast seed)
LOOK_MOUSE_DX = 260         # skjá-px frá Sunnu (til hægri / vinstri)
LOOK_MOUSE_DY = 170         # skjá-px frá Sunnu (upp)
LOOK_PHASE_STEPS = 20       # skref í hverri stefnu (2 rammar með 10 skrefa bili)
KICK_TARGET_DX = 22         # draugurinn hægra megin við Sunnu (heims-px)
KICK_MAX_WAIT = 30          # mest skref sem beðið er eftir högginu


def _mouse_schedule(game, run, points, phase):
    """Músin færist eftir `points` (skjá-px), `phase` skref á hverjum stað. Aðeins
    senan: run.update tilviksins er vafið svo músin færist í föstum skrefum."""
    inner = run.update
    count = [0]

    def update(dt):
        i = min(len(points) - 1, count[0] // phase)
        game.input.mouse_pos = points[i]
        count[0] += 1
        inner(dt)

    run.update = update


@scene("camera_look_strip", steps=1,
       strip=dict(frames=6, every=10, rect=(0, 0, VIEW[0], VIEW[1]), scale=1))
def camera_look_strip(game):
    """Framsýn: músin til hægri, upp og til vinstri (6 rammar, 10 skrefa bil)."""
    veteran(game)
    run = new_run(game)
    protect(run, oil=100)
    room = room_of(run, LOOK_ROOM_TYPE)        # fjarri jöðrum heimsins: engin klemmun
    put_player(run, open_tile_center(run, room.center_px(), room))
    aim(game, run, run.player.pos)
    step(game, 20)
    cx, cy = (int(round(v)) for v in to_screen(run, run.player.pos))
    points = [(cx + LOOK_MOUSE_DX, cy), (cx, cy - LOOK_MOUSE_DY), (cx - LOOK_MOUSE_DX, cy)]
    _mouse_schedule(game, run, points, LOOK_PHASE_STEPS)


@scene("camera_kick_strip", steps=1,
       strip=dict(frames=6, every=1, rect=(TEST_CENTER[0] - 60, TEST_CENTER[1] - 34, 120, 68),
                  scale=3))
def camera_kick_strip(game):
    """Bakslag: sveifla Sunnu hittir draug; rammar 1 skref í sundur frá högginu."""
    veteran(game)
    run = new_run(game, test_room=True)
    protect(run, oil=100)
    step(game, 20)
    p = run.player.pos
    dr = add_enemy(run, "draugur", p + Vector2(KICK_TARGET_DX, 0))
    place(dr, p + Vector2(KICK_TARGET_DX, 0))
    dr.stun(10_000)
    aim(game, run, p + Vector2(KICK_TARGET_DX, 0))
    press_mouse(game, 1, game.input.mouse_pos)
    for _ in range(KICK_MAX_WAIT):
        step(game, 1)
        if run.camera.kick_vec.length_squared() > 0:
            break
