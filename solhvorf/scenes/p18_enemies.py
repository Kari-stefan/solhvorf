"""P18 · Nýir óvinir II: Haugbúi (haugurinn við kistuna) og Gluggagægir.

Haugbúa-senurnar nota 3. hæð með föstu seed (WORLD["fallback_seed"]): þar er haugur
við kistuna (plan_haug úr viðbótinni haunts). Myndavélin er læst á kistuherbergið svo
herbergið er í miðjum skjá og hnit ræmanna (heimshnit 640 × 360) eru föst. Kistan er
opnuð með raunverulegu leiðinni (Chest.interact → chest_opened → viðbótin).

Gluggagægis-senurnar nota byrjunarherbergi 3. hæðar (enginn bardagi), ljós lampans og
miðun Sunnu (músin): upplýstur og séður er hann stytta, upplýstur á bak við hana
læðist hann í lit, í myrkri sjást aðeins augun. Ræman lætur Sunnu snúa frá honum og
að honum aftur.

p18_sheet: prufuherbergið í fullri birtu, verurnar tvær ásamt Hurðaskelli og Stúfi.
"""

from pygame.math import Vector2

from ..config import TILE
from . import scene
from .base import (TEST_CENTER, add_enemy, aim, new_run, place, protect, put_player,
                   step, veteran)

BIOME = 3
FULL_LIGHT_MULT = 3.0
TURN_AWAY_STEP = 16                 # ræman: Sunna snýr frá honum ...
TURN_BACK_STEP = 50                 # ... og að honum aftur
# Kistuherbergið með læstri myndavél: kistan í miðjum skjá (320, 180).
ROOM_RECT = (240, 110, 160, 96)
GLUGG_RECT = (240, 130, 160, 80)
SHEET_RECT = (TEST_CENTER[0] - 72, TEST_CENTER[1] - 56, 144, 48)


def _haunts(run):
    return run.addons.get("haunts")


def _chest(run):
    from ..entities.props import Chest
    return next(p for p in run.props if isinstance(p, Chest))


def _lock_room(run, room):
    run.camera.lock(((room.x - 1) * TILE, (room.y - 1) * TILE,
                     (room.w + 2) * TILE, (room.h + 2) * TILE))
    run.camera.snap()


def _haug_room(game, oil=90):
    """3. hæð, Sunna í kistuherberginu neðan við kistuna; haugurinn sefur."""
    veteran(game)
    run = new_run(game, biome=BIOME)
    protect(run, oil=oil)
    h = _haunts(run)
    chest = _chest(run)
    room = run.floor.room_at(chest.pos)
    put_player(run, chest.pos + Vector2(-6, 30))
    _lock_room(run, room)
    return run, h, chest


def _open_chest(game, run, chest):
    put_player(run, chest.pos + Vector2(0, 16))
    chest.interact(run.player)
    step(game)


@scene("haugur_room", steps=30)
def haugur_room(game):
    """Kistuherbergið á 3. hæð: grasi gróinn haugur með bláum haugaeldi við hlið
    kistunnar (kistan óopnuð)."""
    _haug_room(game)


@scene("haugbui_rise_strip", steps=1,
       strip=dict(frames=8, every=8, rect=ROOM_RECT, scale=3))
def haugbui_rise_strip(game):
    """Kistan opnuð: borðinn, haugurinn titrar, jörðin opnast og Haugbúinn rís."""
    run, h, chest = _haug_room(game)
    step(game, 10)
    _open_chest(game, run, chest)
    protect(run, oil=90)


@scene("haugbui_fight", steps=1)
def haugbui_fight(game):
    """Haugbúinn í aðdraganda höggs (rauður hringur) með Sunnu í taumfæri; blár logi á
    leið að fyrri stað hennar."""
    run, h, chest = _haug_room(game)
    step(game, 10)
    _open_chest(game, run, chest)
    hb = None
    for _ in range(80):
        protect(run, oil=90)
        step(game)
        hb = h.haugbui if h is not None else None
        if hb is not None and hb in run.enemies:
            break
    if hb is None:
        return
    home = Vector2(hb.home)
    put_player(run, home + Vector2(-58, 34))
    hb.fsm.set_state("chase")
    hb.flame_cd_ms = 0.0
    step(game, 1)
    hb.flame_cd_ms = 1e9
    step(game, 4)
    place(hb, home + Vector2(-14, 8))
    put_player(run, home + Vector2(-34, 22))
    hb.fsm.set_state("windup")
    step(game, 22)
    protect(run, oil=90)


def _glugg_room(game, oil, dist):
    """Byrjunarherbergi 3. hæðar: Sunna í miðjunni, Gluggagægir `dist` px til hægri."""
    veteran(game)
    run = new_run(game, biome=BIOME)
    protect(run, oil=oil)
    start = run.floor.start_room
    c = Vector2(start.center_px())
    put_player(run, c + Vector2(-40, 0))
    _lock_room(run, start)
    g = add_enemy(run, "gluggagaegir", run.player.pos + Vector2(dist, -6))
    place(g, run.player.pos + Vector2(dist, -6))
    g.fsm.set_state("stalk")
    return run, g


def _face(game, run, target):
    """Sunna miðar á target (músin yfir heimsstaðnum; myndavélin er læst)."""
    aim(game, run, Vector2(target))


def _hold_aim(game, run, g, target):
    """Músin er sett aftur í hverju skrefi (inntakið les hana annars upp á nýtt):
    target(n) gefur heimsstaðinn í skrefi n."""
    orig = g.update
    count = [0]

    def update(dt):
        count[0] += 1
        _face(game, run, target(count[0]))
        orig(dt)

    g.update = update
    _face(game, run, target(0))


@scene("gluggagaegir_lit", steps=20)
def gluggagaegir_lit(game):
    """Sunna snýr að Gluggagægi í ljósi lampans: hann er séður og stendur grár og
    stjarfur eins og stytta."""
    run, g = _glugg_room(game, oil=100, dist=62)
    _hold_aim(game, run, g, lambda n: g.pos)


@scene("gluggagaegir_behind", steps=40)
def gluggagaegir_behind(game):
    """Sunna snýr baki í hann (miðar til vinstri) í fullu ljósi: hann er óséður og
    læðist í lit, lágur og boginn, að baki hennar."""
    run, g = _glugg_room(game, oil=100, dist=70)
    away = run.player.pos + Vector2(-80, 0)
    _hold_aim(game, run, g, lambda n: away)


@scene("gluggagaegir_dark", steps=12)
def gluggagaegir_dark(game):
    """Lítið lýsi: Gluggagægir utan ljóssins á leið að Sunnu (aðeins augun sjást)."""
    run, g = _glugg_room(game, oil=3, dist=130)
    _hold_aim(game, run, g, lambda n: g.pos)


@scene("gluggagaegir_strip", steps=12,
       strip=dict(frames=8, every=6, rect=GLUGG_RECT, scale=3))
def gluggagaegir_strip(game):
    """Sunna snýr að honum (stytta) → snýr frá (hann þiðnar og læðist nær í lit) →
    snýr að honum aftur (stytta)."""
    run, g = _glugg_room(game, oil=100, dist=76)
    run.player.iframes_ms = 1e9
    away = run.player.pos + Vector2(-80, 0)
    _hold_aim(game, run, g, lambda n: away if TURN_AWAY_STEP <= n < TURN_BACK_STEP else g.pos)


@scene("p18_sheet", steps=40,
       strip=dict(frames=2, every=1, rect=SHEET_RECT, scale=4))
def p18_sheet(game):
    """Haugbúi, Gluggagægir (í ljósi: steinn), Hurðaskellir og Stúfur í fullri birtu."""
    veteran(game)
    run = new_run(game, biome=BIOME, test_room=True)
    protect(run, oil=100)
    run.player.lantern.light_mult = FULL_LIGHT_MULT
    p = Vector2(run.player.pos)
    put_player(run, p + Vector2(0, 60))
    for i, eid in enumerate(("haugbui", "gluggagaegir", "hurdaskellir", "stufur")):
        pos = p + Vector2(-48 + 32 * i, -26)
        e = add_enemy(run, eid, pos)
        place(e, pos)
        e.fsm.add("hold", update=lambda dt: None)
        e.fsm.set_state("hold")
    aim(game, run, p + Vector2(0, -26))     # Sunna horfir á röðina: Gluggagægir er steinn
