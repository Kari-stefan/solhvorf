"""P22 · Þorgeirsboli: húðin í stærsta bardagaherberginu, innkoman, áhlaupið, slóðin og
baulið.

Senurnar nota 2. hæð með föstu seed (WORLD["fallback_seed"]). Húðin er sett með
`place(force=True)` (líkunum sleppt) svo senan sé alltaf til; herbergið er merkt
hreinsað (enginn bardagi) og myndavélin læst á það, svo hnit ræmanna (heimshnit
640 × 360) eru föst. Togað er með raunverulegu leiðinni (BoliHide.interact).

boli_sheet: prufuherbergið í fullri birtu: bolinn fjórum sinnum (kyrr til beggja átta,
krafsandi og vankaður) við hlið Nykurs og Hurðaskellis.
"""

import math

from pygame.math import Vector2

from ..config import TILE
from . import scene
from .base import (TEST_CENTER, add_enemy, aim, new_run, place, protect, put_player,
                   step, veteran)

BIOME = 2
FULL_LIGHT_MULT = 3.0
VIEW_RECT = (160, 60, 320, 240)
SHEET_RECT = (TEST_CENTER[0] - 150, TEST_CENTER[1] - 64, 300, 64)


def _lock_room(run, room):
    run.camera.lock(((room.x - 1) * TILE, (room.y - 1) * TILE,
                     (room.w + 2) * TILE, (room.h + 2) * TILE))
    run.camera.snap()


def _hide_room(game, oil=90):
    """2. hæð: húðin í stærsta bardagaherberginu, herbergið hreinsað, Sunna við húðina."""
    veteran(game)
    run = new_run(game, biome=BIOME)
    protect(run, oil=oil)
    addon = run.addons.get("boli")
    hide = addon.place(force=True)
    room = hide.room
    room.state = "cleared"
    put_player(run, hide.pos + Vector2(-4, 14))
    _lock_room(run, room)
    run.camera.snap()
    return run, addon, hide


def _summon(game, run, addon, hide):
    """Togað í húðina og beðið þar til hann hefur bitið í hana."""
    hide.interact(run.player)
    for _ in range(400):
        protect(run)
        step(game)
        b = addon.boli
        if b is not None and b.hide_on and b.fetch_target is None:
            return b
    return addon.boli


def _hold(b):
    b.charge_cd_ms = 1e12
    b.near_ms = -1e12


@scene("boli_hide", steps=30)
def boli_hide(game):
    """Húðin í hreinsuðu herbergi (dökk, með daufri rauðleitri gufu); Sunna stendur við
    hana og ábendingin „[E] Toga í húðina“ sést."""
    _hide_room(game)


@scene("boli_arrive_strip", steps=1,
       strip=dict(frames=8, every=14, rect=VIEW_RECT, scale=2))
def boli_arrive_strip(game):
    """Togað: borðinn, jörðin titrar, rauð viðvörun í dimmasta horninu, bolinn kemur
    og hleypur að húðinni sinni."""
    run, addon, hide = _hide_room(game)
    step(game, 4)
    hide.interact(run.player)
    protect(run, oil=90)


@scene("boli_charge_strip", steps=1,
       strip=dict(frames=8, every=11, rect=VIEW_RECT, scale=2))
def boli_charge_strip(game):
    """Áhlaup: aðdragandi með rauðri línuviðvörun (800 ms), hleypur eftir línunni og
    skellur á vegg: vankaður (stjörnur)."""
    run, addon, hide = _hide_room(game)
    b = _summon(game, run, addon, hide)
    if b is None:
        return
    room = hide.room
    x0 = (room.x + 1) * TILE
    cy = (room.y + room.h / 2) * TILE
    start = Vector2(x0 + 140, cy)
    start = _free_spot(run, start)
    place(b, start)
    b.hide_pos = start + Vector2(b.cfg["rope_px"], 0)
    b.clear_trail()
    put_player(run, start + Vector2(-110, 0))
    _lock_room(run, room)
    run.player.iframes_ms = 1e9
    run.player.lantern.light_mult = FULL_LIGHT_MULT
    b.near_ms = -1e12
    b.charge_cd_ms = 0.0
    b.fsm.set_state("chase")
    step(game, 1)
    put_player(run, start + Vector2(-110, 22))   # víkur til hliðar svo hann skelli á vegg
    _lock_room(run, room)


def _free_spot(run, pos):
    floor = run.floor
    best = None
    for r in range(0, 6):
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                p = Vector2(pos) + Vector2(dx, dy) * TILE
                tx, ty = floor.tile_at(p)
                if all(not floor.is_wall(tx + ox, ty + oy) for ox in (-1, 0, 1)
                       for oy in (-1, 0, 1)):
                    best = p
                    break
            if best is not None:
                break
        if best is not None:
            return best
    return Vector2(pos)


def _drive_serpentine(game, run, b, center, steps, amp=48, span=200):
    """Bolinn ekinn í hlykkjum (aðeins hreyfing): slóðin verður til eftir hann."""
    _hold(b)
    b.fsm.set_state("wait")
    b.state_wait = lambda dt: None
    b.state_chase = lambda dt: None
    for i in range(steps):
        t = i / max(1, steps - 1)
        x = center.x - span / 2 + span * t
        y = center.y + math.sin(t * math.pi * 3) * amp
        b.pos = Vector2(x, y)
        protect(run)
        step(game)


@scene("boli_trail", steps=1)
def boli_trail(game):
    """Herbergi með húðslóð í hlykkjum (dökk, rök rák sem dofnar) og Sunnu að hægja á
    sér í henni."""
    run, addon, hide = _hide_room(game)
    b = _summon(game, run, addon, hide)
    if b is None:
        return
    room = hide.room
    c = Vector2(room.center_px())
    _drive_serpentine(game, run, b, c, 140)
    place(b, b.pos)
    put_player(run, c + Vector2(-60, math.sin(0.35 * math.pi * 3) * 48))
    _lock_room(run, room)
    run.player.move_input = Vector2(1, 0)
    step(game, 4)


@scene("boli_roar", steps=1)
def boli_roar(game):
    """Baulið: Sunna of lengi nálægt; rauð hringviðvörun um bolann."""
    run, addon, hide = _hide_room(game)
    b = _summon(game, run, addon, hide)
    if b is None:
        return
    b.clear_trail()
    room = hide.room
    c = _free_spot(run, Vector2(room.center_px()))
    place(b, c)
    b.hide_pos = c + Vector2(-b.cfg["rope_px"], 2)
    put_player(run, c + Vector2(34, 6))
    _lock_room(run, room)
    run.player.iframes_ms = 1e9
    b.charge_cd_ms = 1e12
    b.near_ms = b.cfg["roar_after_ms"]
    b.fsm.set_state("chase")
    step(game, 24)


@scene("boli_sheet", steps=40,
       strip=dict(frames=2, every=1, rect=SHEET_RECT, scale=4))
def boli_sheet(game):
    """Þorgeirsboli ×4 í fullri birtu (kyrr til hægri, kyrr til vinstri, krafsandi,
    vankaður) við hlið Nykurs og Hurðaskellis."""
    veteran(game)
    run = new_run(game, biome=BIOME, test_room=True)
    protect(run, oil=100)
    run.player.lantern.light_mult = FULL_LIGHT_MULT
    p = Vector2(run.player.pos)
    put_player(run, p + Vector2(0, 60))
    row = [("thorgeirsboli", 1, "hold"), ("thorgeirsboli", -1, "hold"),
           ("thorgeirsboli", 1, "windup"), ("thorgeirsboli", -1, "stunned"),
           ("nykur", 1, "hold"), ("hurdaskellir", 1, "hold")]
    for i, (eid, facing, st) in enumerate(row):
        pos = p + Vector2(-122 + 48 * i, -26)
        e = add_enemy(run, eid, pos)
        place(e, pos)
        e.fsm.add("hold", update=lambda dt: None)
        if eid == "thorgeirsboli":
            e.charge_cd_ms = 1e12
            e.near_ms = -1e12
            e.hide_pos = pos + Vector2(-facing * e.cfg["rope_px"], 1)
            e._drop_trail = lambda: None
            e.facing = facing
            e._update_facing = lambda: None
            if st == "windup":
                e.fsm.add("windup", update=lambda dt: None)
                e.fsm.set_state("windup")
                continue
            if st == "stunned":
                e.stun(1e9)
                e.fsm.add("stunned", update=lambda dt: None)
                e.fsm.set_state("stunned")
                continue
        e.fsm.set_state("hold")
    aim(game, run, p + Vector2(0, -26))
