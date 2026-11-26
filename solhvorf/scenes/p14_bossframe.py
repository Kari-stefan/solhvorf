"""Senur P14: rammi Boss-bardaga og lokaskjáir (áfangi 2).

frame_intro_strip   innkoma Nátttröllsins: rendur renna inn, kastljós og skraut við
                    nafnspjaldið (8 rammar, 24 skref á milli, allur skjárinn).
frame_phase_strip   fasaskipti Nátttröllsins (1 → 2): blossi, rendur blikka og „II“
                    rís og dofnar (6 rammar, 5 skref á milli).
frame_death_strip   Nátttröllið deyr: grátónn í slow motion og ljósbylgjan í lokin
                    (8 rammar, 33 skref á milli).
sunrise_strip       sigurskjárinn frá byrjun (8 rammar, 30 skref á milli).
victory_full        sigurskjárinn eftir 6000 ms: allt komið inn.
gameover_strip      Game over frá byrjun: loginn flöktir og minnkar (8 rammar, 15 skref).
gameover_full       Game over eftir 4000 ms: loginn slokknaður, augu og yfirlit.

Ræmurnar nota scale=1 (hálf stærð skjásins, allur skjárinn í hverjum ramma).
"""

from pygame.math import Vector2

from . import scene
from .base import (boss_hall, game_over, hall_center, hurt, place, protect, put_player,
                   step, victory)

FULL = (0, 0, 640, 360)
INTRO_LEAD_STEPS = 13           # fyrsti rammi ræmunnar um 250 ms inn í innkomuna
DEATH_LEAD_STEPS = 2


def _fight(game):
    run, boss = boss_hall(game)
    c = hall_center(run)
    put_player(run, c + Vector2(-60, 30))
    place(boss, c + Vector2(20, -10))
    step(game, 20)
    protect(run)
    return run, boss


@scene("frame_intro_strip", steps=INTRO_LEAD_STEPS,
       strip=dict(frames=8, every=24, rect=FULL, scale=1))
def frame_intro_strip(game):
    """Innkoma Nátttröllsins frá byrjun (rendur, kastljós, skraut nafnspjaldsins)."""
    run, boss = boss_hall(game, skip=False)
    protect(run)


@scene("frame_phase_strip", steps=1, strip=dict(frames=6, every=5, rect=FULL, scale=1))
def frame_phase_strip(game):
    """Högg sem fer yfir fyrsta þröskuldinn: fasi 2 hefst."""
    run, boss = _fight(game)
    t2, _ = boss.thresholds()
    boss.hp = t2 + 5
    hurt(boss, run, 10)


@scene("frame_death_strip", steps=DEATH_LEAD_STEPS,
       strip=dict(frames=8, every=33, rect=FULL, scale=1))
def frame_death_strip(game):
    """Nátttröllið deyr: grátónn í slow motion, svo ljósbylgja þegar það hverfur."""
    run, boss = _fight(game)
    boss.hp = 1
    hurt(boss, run, 5)


@scene("sunrise_strip", steps=1, strip=dict(frames=8, every=30, rect=FULL, scale=1))
def sunrise_strip(game):
    """Sólarupprásin frá byrjun sigurskjásins."""
    victory(game)


@scene("victory_full", steps=360)
def victory_full(game):
    """Sigurskjárinn eftir 6000 ms: yfirlit, silfur og hnappar komin inn."""
    victory(game)


@scene("gameover_strip", steps=1, strip=dict(frames=8, every=15, rect=FULL, scale=1))
def gameover_strip(game):
    """Game over frá byrjun: lampinn flöktir og loginn minnkar."""
    game_over(game)


@scene("gameover_full", steps=240)
def gameover_full(game):
    """Game over eftir 4000 ms: loginn slokknaður, reykur, augu og yfirlit."""
    game_over(game)
