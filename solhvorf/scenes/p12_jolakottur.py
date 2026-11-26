"""Senur P12 (Jólakötturinn sem atriði): salurinn, innkoman, augun í myrkri, árásir,
3. fasi og dauðinn.

Allt í Boss-sal 2. hæðar (Íshellar) með föstu seed. Myndavélin er læst við salinn,
svo miðja salarins er í miðjum skjá (320, 180 í heimshnitum skjásins) og ræmurnar
klippa fasta reiti úr honum.
"""

from pygame.math import Vector2

from . import scene
from .base import (boss_hall, force_pattern, hall_center, hurt, new_run, place, protect,
                   put_player, step, veteran)

HALL_SCREEN = (104, 44, 432, 272)       # salurinn á skjánum (heimshnit 640 × 360)
FULL_LIGHT_MULT = 3.0
DEATH_EVERY = 34                        # dauðinn (með slow motion) endar í 8. ramma
INTRO_EVERY = 27                        # 8 rammar × 27 skref ≈ 3600 ms innkomunnar


def _bright(run):
    for b in run.hall_braziers():
        if not b.lit:
            b.ignite()
    run.player.lantern.light_mult = FULL_LIGHT_MULT


def _brazier(run, sx, sy):
    """Eldstæði salarins: sx, sy = −1 (vinstri/efri) eða 1 (hægri/neðri)."""
    return max(run.hall_braziers(), key=lambda b: (b.pos.x * sx + b.pos.y * sy))


def _cat(game, skip=True):
    run, boss = boss_hall(game, biome=2, weapon="sax", skip=skip)
    return run, boss


@scene("j_hall", steps=30)
def j_hall(game):
    """Salur Jólakattarins án Boss í fullu ljósi: skaflar, loppuför í hringjum,
    klóruð ísblokk, frosnar flíkur og grýlukerti."""
    veteran(game)
    run = new_run(game, biome=2, weapon="sax")
    protect(run)
    run.ctx.bosses_defeated.extend(("natttroll", "jolakottur"))
    run._debug_boss()
    step(game, 2)
    run.camera.lock(run.hall_rect_px())
    put_player(run, hall_center(run) + Vector2(0, 40))
    protect(run)
    _bright(run)


@scene("j_intro_strip", steps=1,
       strip=dict(frames=8, every=INTRO_EVERY, rect=HALL_SCREEN, scale=1))
def j_intro_strip(game):
    """Innkoman frá upphafi: myrkur, augun opnast, lokast og opnast annars staðar,
    mal sem daufar bylgjur, svo nafnspjaldið."""
    run, boss = _cat(game, skip=False)
    protect(run)


@scene("j_eyes_strip", steps=4,
       strip=dict(frames=8, every=3, rect=(100, 60, 220, 150), scale=2))
def j_eyes_strip(game):
    """Kötturinn gengur í hring í myrkrinu: aðeins augun og dauf slóð þeirra."""
    run, boss = _cat(game)
    c = hall_center(run)
    put_player(run, c + Vector2(30, 20))
    protect(run)
    place(boss, c + Vector2(-110, -40))
    boss.fsm.set_state("idle")


@scene("j_pounce_strip", steps=2,
       strip=dict(frames=8, every=7, rect=(140, 80, 260, 150), scale=2))
def j_pounce_strip(game):
    """Stökk frá viðvörun (rauð augu, brotalína) til lendingar (snjógusa), í ljósi."""
    run, boss = _cat(game)
    c = hall_center(run)
    b = _brazier(run, -1, -1)
    b.ignite()
    step(game, 30)
    put_player(run, c + Vector2(40, 10))
    protect(run)
    place(boss, b.pos + Vector2(26, 10))
    force_pattern(boss, "pounce")


@scene("j_claw", steps=27)
def j_claw(game):
    """Klór í ljósi lampans: þrjár hvítar klórákir blika í boganum."""
    run, boss = _cat(game)
    c = hall_center(run)
    put_player(run, c + Vector2(24, 0))
    protect(run)
    place(boss, c + Vector2(-14, 0))
    force_pattern(boss, "claw")


@scene("j_hiss", steps=66)
def j_hiss(game):
    """Íshvæs við logandi eldstæði: kuldabylgja af ískornum sem feykir snjó."""
    run, boss = _cat(game)
    c = hall_center(run)
    b = _brazier(run, -1, 1)
    b.ignite()
    step(game, 30)
    put_player(run, c + Vector2(10, 0))
    protect(run)
    place(boss, b.pos + Vector2(30, -14))
    force_pattern(boss, "hiss")


@scene("j_phase3", steps=12)
def j_phase3(game):
    """3. fasi við logandi eldstæði: ýfður feldur, glans og rauðleitur augnbjarmi."""
    run, boss = _cat(game)
    c = hall_center(run)
    b = _brazier(run, 1, 1)
    b.ignite()
    step(game, 30)
    put_player(run, c + Vector2(-20, -10))
    protect(run)
    boss.hp = 300
    boss.start_transition()
    for _ in range(200):
        protect(run)
        step(game)
        if boss.fsm.state != "transition":
            break
    place(boss, b.pos + Vector2(-30, -8))
    boss.fsm.set_state("idle")


@scene("j_death_strip", steps=1,
       strip=dict(frames=8, every=DEATH_EVERY, rect=(200, 90, 200, 130), scale=2))
def j_death_strip(game):
    """Dauðinn: kötturinn hniprar sig, feldurinn verður að skafrenningi; eftir sitja
    hnykill og rifin flík."""
    run, boss = _cat(game)
    c = hall_center(run)
    put_player(run, c + Vector2(30, 10))
    protect(run)
    place(boss, c + Vector2(-20, 0))
    step(game, 20)
    protect(run)
    boss.hp = 1
    hurt(boss, run, 5)
