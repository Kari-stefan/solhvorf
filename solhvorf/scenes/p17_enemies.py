"""Senur P17 (nýir óvinir I): Útburður og Sending, og fyrirsátin Galdraveður.

utburdur_fight og utburdur_wail_strip nota bardagaherbergi 1. hæðar (ljósið skiptir
máli: vælið dofnar lampann). sending_strip og new_enemies_sheet nota prófunarherbergið
(full birta, Sunna í miðjum skjá). galdravedur er á gangi 2. hæðar eftir tvö hreinsuð
bardagaherbergi; senan vopnar viðbótina beint (líkurnar ráðast annars af seed).
"""

from pygame.math import Vector2

from ..config import TILE
from . import scene
from .base import (FIGHT_ROOM_B1, TEST_CENTER, _corridor_tile, add_enemy, begin_fight,
                   braziers_in, new_run, place, protect, put_player, room_of, step,
                   veteran)

WAIL_OIL = 100
FIGHT_OIL = 80
GALDRA_STEPS_AFTER = 58         # skref eftir að fyrirsátin hefst (Sendingar komnar inn)
SHEET_GAP = 22                  # bil milli vera í new_enemies_sheet (heimshnit)
SHEET_ROW_DY = 22
SCENE_WAIL_CD_MS = 60000
WAIL_VIEW = (337, 250)          # Sunna á skjánum (heimshnit) í bardagaherbergi 1. hæðar


def _fight_room(game, oil):
    veteran(game)
    run = new_run(game)
    room = room_of(run, "combat", index=FIGHT_ROOM_B1)
    braz = braziers_in(run, room)
    if braz:
        min(braz, key=lambda b: (b.pos.y, b.pos.x)).ignite()
    director = begin_fight(game, run, room)
    protect(run, oil=oil)
    return run, room, director


@scene("utburdur_fight", steps=3)
def utburdur_fight(game):
    """Bardagaherbergi á 1. hæð: tveir Útburðir. Annar (vinstra megin) er í miðjum
    væl-aðdraganda (fölblái hringurinn, ekki rauður), hinn skríður að Sunnu frá hægri.
    Draugur til samanburðar fyrir ofan. Lýsi 80."""
    run, room, director = _fight_room(game, FIGHT_OIL)
    p = Vector2(run.player.pos)
    wailer = add_enemy(run, "utburdur", p + Vector2(-46, 10), room=room, director=director)
    crawler = add_enemy(run, "utburdur", p + Vector2(60, 22), room=room, director=director)
    ghost = add_enemy(run, "draugur", p + Vector2(10, -58), room=room, director=director)
    crawler.wail_cd_ms = SCENE_WAIL_CD_MS       # hinn hefur nýlega vælt: skríður
    for e in (crawler, ghost):
        e.fsm.set_state("chase")
    wailer.wail_cd_ms = 0.0
    wailer.start_windup("wail")
    step(game, 24)
    protect(run, oil=FIGHT_OIL)


@scene("utburdur_wail_strip", steps=1,
       strip=dict(frames=8, every=9, rect=(WAIL_VIEW[0] - 100, WAIL_VIEW[1] - 70, 180, 120),
                  scale=2))
def utburdur_wail_strip(game):
    """Vælið frá upphafi aðdraganda (900 ms) til þess að ljósið dofnar: 8 rammar með
    9 skrefa bili. Sunna stendur kyrr innan hringsins og er ekki í i-frames; ljós-
    hringurinn minnkar í 55% þegar vælið gellur og hljóðbylgjur fara út."""
    run, room, director = _fight_room(game, WAIL_OIL)
    p = Vector2(run.player.pos)
    u = add_enemy(run, "utburdur", p + Vector2(-40, 24), room=room, director=director)
    place(u, p + Vector2(-40, 24))
    player = run.player
    player.iframes_ms = 0.0
    u.wail_cd_ms = 0.0
    u.start_windup("wail")


@scene("sending_strip", steps=1,
       strip=dict(frames=8, every=5, rect=(TEST_CENTER[0] - 64, TEST_CENTER[1] - 28, 112, 48),
                  scale=4))
def sending_strip(game):
    """Sending miðar (rauð lína í 450 ms) og stingur sér eftir henni, svo hvíld: 8 rammar
    með 5 skrefa bili. Prófunarherbergið (full birta)."""
    veteran(game)
    run = new_run(game, test_room=True)
    protect(run, oil=100)
    p = Vector2(run.player.pos)
    s = add_enemy(run, "sending", p + Vector2(-40, 0))
    place(s, p + Vector2(-40, 0))
    s.fsm.set_state("windup")


@scene("galdravedur", steps=1)
def galdravedur(game):
    """Gangur á 2. hæð eftir tvö hreinsuð bardagaherbergi: Galdraveður skellur á,
    borðinn er uppi, rákir vindhviðunnar og þrjár Sendingar svífa inn úr myrkrinu."""
    veteran(game)
    run = new_run(game, biome=2)
    protect(run, oil=90)
    combats = [r for r in run.floor.rooms if r.type == "combat"]
    for r in combats[:2]:
        r.state = "cleared"
    tile, _door = _corridor_tile(run, run.floor.start_room, steps_out=4)
    put_player(run, ((tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE))
    step(game, 4)
    addon = run.addons.get("galdravedur")
    if addon is not None:
        addon.armed = True
        addon.fired = False
    step(game, GALDRA_STEPS_AFTER)
    protect(run, oil=90)


@scene("new_enemies_sheet", steps=30,
       strip=dict(frames=2, every=40, rect=(TEST_CENTER[0] - 44, TEST_CENTER[1] - 40, 88, 36),
                  scale=4))
def new_enemies_sheet(game):
    """Útburður, Sending og Draugur hlið við hlið í fullri birtu (prófunarherbergið),
    kyrr (sýnistaða sem gerir ekkert); ræman stækkar þau ×4 í tveimur römmum (andardráttur)."""
    veteran(game)
    run = new_run(game, test_room=True)
    protect(run, oil=100)
    p = Vector2(run.player.pos)
    for i, eid in enumerate(("utburdur", "sending", "draugur")):
        pos = p + Vector2((i - 1) * SHEET_GAP * 1.4, -SHEET_ROW_DY)
        e = add_enemy(run, eid, pos)
        place(e, pos)
        e.fsm.add("idle_demo", update=lambda dt: None)
        e.fsm.set_state("idle_demo")
