"""Senur V29 · Sex nýjar verur og óvættaval.

new_creatures_v29_sheet: verurnar sex hlið við hlið í Boss-sal 1. hæðar (Bossinn felldur,
    svo enginn bardagi hefst): efri röðin í lampaljósi, neðri röðin í myrkri (aðeins augu).
    Hver vera stendur kyrr („hold“) með `lit` sett eins og röðin segir.
enemy_windup_strip_v29: viðvörun hverrar veru (ræma): verurnar sex í hring um Sunnu í
    Boss-sal 1. hæðar, allar settar í windup í sama skrefi.
rotation_banner: óvættaval virkt (vistun með einu loknu runi): 1. hæð byrjar og borðinn
    „Á kreiki í nótt: …“ stendur.
"""

from pygame.math import Vector2

from . import scene
from .base import new_run, open_tile_center, protect, put_player, step, veteran

SHEET_ORDER = ("afturganga", "hverafugl", "svipur", "skeljaskrimsli", "bjugnakraekir",
               "skyrgamur")
SHEET_SPACING = 32                  # px milli vera í röð
SHEET_PLAYER_DY = -76               # Sunna ofan við miðju salarins
SHEET_LIT_DY = -50                  # efri röðin (í lampaljósi)
SHEET_DARK_DY = 52                  # neðri röðin (utan ljóss, innan sjónlínu)
RING = ((-56, -34), (0, -40), (56, -34), (-56, 34), (0, 40), (56, 34))
STRIP_RECT = (160, 118, 200, 120)   # heimshnit á skjánum (Sunna nærri miðju; myndavélin klemmd)


def _hold(enemy, lit):
    """Veran stendur kyrr og `lit` er sett eftir hvert skref (á eftir Enemy.update)."""
    def hold(dt, e=enemy, value=lit):
        e.lit = value
    enemy.fsm.add("hold", update=hold)
    enemy.fsm.set_state("hold")


def _empty_hall(game):
    veteran(game)
    run = new_run(game)
    protect(run, oil=100)
    run.ctx.bosses_defeated.append(run.ctx.biome.boss)      # salurinn er tómur
    hall = run.floor.boss_room
    return run, hall, Vector2(hall.center_px())


def _make(run, eid, pos):
    from ..entities.enemies import ENEMY_CLASSES
    e = ENEMY_CLASSES[eid](run, Vector2(pos), biome_index=run.ctx.biome_index)
    if eid == "hverafugl":
        e.crack = None                  # situr þar sem hann er settur (engin sprunga)
        e.pos = Vector2(pos)
        e.prev_pos = Vector2(pos)
    e.facing = 1
    run.spawn_queue.append(e)
    return e


@scene("new_creatures_v29_sheet", steps=20)
def new_creatures_v29_sheet(game):
    """Verurnar sex: upplýstar (efri röð) og óupplýstar (neðri röð, aðeins augu)."""
    run, hall, c = _empty_hall(game)
    put_player(run, open_tile_center(run, c + Vector2(0, SHEET_PLAYER_DY), hall))
    half = (len(SHEET_ORDER) - 1) / 2
    for dy, lit in ((SHEET_LIT_DY, True), (SHEET_DARK_DY, False)):
        for i, eid in enumerate(SHEET_ORDER):
            e = _make(run, eid, c + Vector2((i - half) * SHEET_SPACING, dy))
            _hold(e, lit)
    run._flush_spawn_queue()
    step(game, 2)


@scene("enemy_windup_strip_v29", steps=1, strip=dict(frames=8, every=5, rect=STRIP_RECT,
                                                     scale=3))
def enemy_windup_strip_v29(game):
    """Viðvörun hverrar nýju verunnar: allar sex fara í windup í sama skrefi."""
    run, hall, c = _empty_hall(game)
    put_player(run, open_tile_center(run, c, hall))
    p = Vector2(run.player.pos)
    made = []
    for eid, (dx, dy) in zip(SHEET_ORDER, RING):
        made.append(_make(run, eid, open_tile_center(run, p + Vector2(dx, dy), hall)))
    run._flush_spawn_queue()
    for e in made:
        if e.enemy_id == "skeljaskrimsli":
            d = p - e.pos
            if d.length_squared() > 0:
                e.heading = d.normalize()
        e.fsm.set_state("windup")


@scene("rotation_banner", steps=20)
def rotation_banner(game):
    """Óvættaval virkt: 1. hæð byrjar og borðinn „Á kreiki í nótt: …“ stendur."""
    veteran(game)
    game.save_data["run_history"] = [{"result": "death"}]
    run = new_run(game)
    protect(run, oil=100)
