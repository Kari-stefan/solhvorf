"""P13 · Grýla sem atriði: eldhúsið, potturinn, innkoman, árásirnar, Myrkrið og dauðinn.

Senurnar nota raunverulegar leiðir leiksins (F10 inn í salinn, innkoman, FSM-stöður
og mynstur Grýlu, ignite á eldstæðum, take_damage) og stilla aðeins staði og lýsi.
Salurinn er á 3. hæð með föstu seed: myndavélin er læst á salinn, svo hnit ræmanna
(heimshnit 640 × 360) eru föst.
"""

from pygame.math import Vector2

from . import scene
from .base import (boss_hall, force_pattern, hall_center, hurt, new_run, place, protect,
                   put_player, open_tile_center, step, veteran)

FULL_LIGHT_MULT = 3.0
HALL_RECT = (96, 36, 448, 288)       # salurinn á skjánum (heimshnit) með læstri myndavél
POT_RECT = (196, 10, 72, 64)         # potturinn og gufan
STOMP_RECT = (220, 64, 300, 260)


def _hall_only(game):
    """Salur Grýlu án Boss (sigruð í ctx svo enginn bardagi hefst), fullt ljós."""
    veteran(game)
    run = new_run(game, biome=3, weapon="stafur")
    protect(run, oil=100)
    run.ctx.bosses_defeated.extend(("natttroll", "jolakottur", "gryla"))
    run._debug_boss()
    step(game, 2)
    c = hall_center(run)
    put_player(run, open_tile_center(run, c + Vector2(-40, 30)))
    run.camera.lock(run.hall_rect_px())
    for b in run.hall_braziers():
        if not b.lit:
            b.ignite()
    protect(run, oil=100)
    run.player.lantern.light_mult = FULL_LIGHT_MULT
    return run


def _gryla(game):
    run, boss = boss_hall(game, biome=3, weapon="stafur")
    run.camera.lock(run.hall_rect_px())
    return run, boss


def _to_state(game, run, boss, pattern, state, max_steps=300):
    force_pattern(boss, pattern)
    for _ in range(max_steps):
        protect(run)
        step(game)
        if boss.fsm.state == state:
            return True
    return False


def _darkness(game, run, boss):
    """Grýla í 3. fasa þar til Myrkrið er virkt (shielded)."""
    boss.hp = 577
    for _ in range(900):
        protect(run)
        step(game)
        if boss.shielded:
            return True
    return False


@scene("g_hall", steps=40)
def g_hall(game):
    """Eldhús Grýlu án Boss í fullu ljósi: risapotturinn á hlóðum, sólin í búrinu,
    sleifahengi, pokar, bein og hálmbæli Leppalúða."""
    _hall_only(game)


@scene("g_pot_strip", steps=20,
       strip=dict(frames=6, every=10, rect=POT_RECT, scale=3))
def g_pot_strip(game):
    """Potturinn kraumar: yfirborð, loftbólur, gufa og glóð (6 rammar, 10 skref)."""
    _hall_only(game)


@scene("g_intro_strip", steps=1,
       strip=dict(frames=8, every=34, rect=HALL_RECT, scale=0.5))
def g_intro_strip(game):
    """Innkoman: Grýla stígur fram úr gufunni frá pottinum, skugginn teygist, hún
    lyftir pokanum og blæs á eldstæðin (8 rammar, 34 skref)."""
    run, boss = boss_hall(game, biome=3, weapon="stafur", skip=False)
    run.camera.lock(run.hall_rect_px())
    braz = run.hall_braziers()
    if braz:
        braz[0].ignite()
    protect(run, oil=100)


@scene("g_sack", steps=1)
def g_sack(game):
    """Pokasveifla: brúnn, þungur bogi og rykgusa."""
    run, boss = _gryla(game)
    c = hall_center(run)
    braz = run.hall_braziers()
    braz[0].ignite()
    braz[1].ignite()
    place(boss, c + Vector2(30, 0))
    put_player(run, c + Vector2(-14, 26))
    step(game, 20)
    protect(run)
    put_player(run, boss.pos + Vector2(-40, 18))
    _to_state(game, run, boss, "sack", "recover")
    step(game, 3)
    protect(run)


@scene("g_ladles", steps=1)
def g_ladles(game):
    """Sleifakast (2. fasi): fimm ausur snúast á flugi með slóð."""
    run, boss = _gryla(game)
    boss.hp = 1100
    for _ in range(300):
        protect(run)
        step(game)
        if boss.phase == 2 and boss.fsm.state == "idle":
            break
    c = hall_center(run)
    braz = run.hall_braziers()
    braz[0].ignite()
    place(boss, c + Vector2(60, -20))
    put_player(run, c + Vector2(-110, 30))
    _to_state(game, run, boss, "ladles", "active")
    step(game, 22)
    protect(run)


@scene("g_stomp_strip", steps=1,
       strip=dict(frames=6, every=14, rect=STOMP_RECT, scale=1))
def g_stomp_strip(game):
    """Stapp: rykhringur þenst með höggbylgjunni, lokin glamra (6 rammar)."""
    run, boss = _gryla(game)
    boss.hp = 1100
    for _ in range(300):
        protect(run)
        step(game)
        if boss.phase == 2 and boss.fsm.state == "idle":
            break
    c = hall_center(run)
    for b in run.hall_braziers()[:2]:
        b.ignite()
    place(boss, c + Vector2(48, 10))
    put_player(run, c + Vector2(-60, 40))
    _to_state(game, run, boss, "stomp", "telegraph")
    step(game, 30)
    protect(run)


@scene("g_darkness_strip", steps=1,
       strip=dict(frames=8, every=15, rect=HALL_RECT, scale=0.5))
def g_darkness_strip(game):
    """Myrkrið hefst: ljósið sogast úr salnum og fálmarar skríða inn frá jöðrunum."""
    run, boss = _gryla(game)
    boss.hp = 577
    for _ in range(900):
        protect(run)
        step(game)
        if boss.pattern == "darkness" and boss.fsm.state == "telegraph":
            break
    run.player.lantern.oil = 80.0
    put_player(run, hall_center(run) + Vector2(-60, 30))
    protect(run)


@scene("g_darkness_lit", steps=30)
def g_darkness_lit(game):
    """Myrkrið með þrjú eldstæði logandi: fjórði fjórðungurinn enn í myrkri,
    slökkta eldstæðið kallar á Sunnu, hjúpurinn um Grýlu."""
    run, boss = _gryla(game)
    _darkness(game, run, boss)
    step(game, 90)
    run.player.lantern.oil = 70.0
    braz = sorted(run.hall_braziers(), key=lambda b: (b.pos.y, b.pos.x))
    for b in braz[:3]:
        b.ignite()
    put_player(run, braz[2].pos + Vector2(26, -20))
    protect(run)
    force_pattern(boss, "sack")


@scene("g_dazed", steps=40)
def g_dazed(game):
    """Öll fjögur eldstæðin loga: Myrkrið rifið, gullið ljós flæðir frá búrinu og
    Grýla stendur vönkuð með hendur fyrir augum."""
    run, boss = _gryla(game)
    _darkness(game, run, boss)
    step(game, 60)
    run.player.lantern.oil = 70.0
    put_player(run, hall_center(run) + Vector2(-70, 40))
    for b in run.hall_braziers():
        b.ignite()
    protect(run)


@scene("g_death_strip", steps=1,
       strip=dict(frames=8, every=30, rect=HALL_RECT, scale=0.5))
def g_death_strip(game):
    """Dauðinn: búrið brotnar, sólargeislinn vex yfir salinn og Grýla brennur upp."""
    run, boss = _gryla(game)
    c = hall_center(run)
    braz = run.hall_braziers()
    braz[0].ignite()
    braz[2].ignite()
    place(boss, c + Vector2(20, 10))
    put_player(run, c + Vector2(-70, 30))
    step(game, 20)
    protect(run)
    boss.hp = 1
    hurt(boss, run, 5)
