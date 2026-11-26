"""Senur P21: fundir (Fylgja og Óskasteinn) og fylgjan sjálf (áfangi 2).

ev_fylgja_world        tófan situr í hreinsuðu herbergi, Sunna við hana og [E]-ábendingin.
ev_fylgja_panel        valspjald Fylgju opið (40 silfur, svo allir kostir séu á færi).
ev_oskasteinn_world    hreiðrið með óskasteininum, Sunna við það.
ev_oskasteinn_panel    valspjald Óskasteinsins (Sunna hefur misst líf, svo „líf“ er virkt).
fylgja_follow_strip    fylgjan trítlar á eftir Sunnu í prófunarherberginu (8 rammar).
fylgja_warn            dimmt bardagaherbergi, lýsi lágt, tveir óupplýstir draugar: fylgjan
                       bendir á þann sem er nær.
fylgja_calm            sama herbergi og lýsi án óvina: fylgjan situr róleg.
"""

from pygame.math import Vector2

from . import scene
from .base import (TEST_CENTER, add_enemy, begin_fight, key_down, new_run, open_tile_center,
                   place, protect, put_player, room_of, step, veteran)
from .p16_events import _setup

SCENE_OIL = 10                      # lítið ljós: myrkrið sést
WARN_ROOM = 7                       # sama bardagaherbergi og fight_b1 / dark_b1
NEAR = (-62, -22)                   # draugurinn sem er nær (px frá Sunnu)
FAR = (96, 34)                      # og sá sem er fjær
FOX_AT = (-14, 8)                   # fylgjan situr hjá Sunnu


def _world(event_id):
    def func(game):
        _setup(game, event_id)
    func.__doc__ = f"{event_id}: hluturinn í hreinsuðu herbergi, Sunna við hann og ábendingin."
    func.__qualname__ = f"ev_{event_id}_world"
    return func


def _panel(event_id, hurt=0):
    def func(game):
        run, addon, prop = _setup(game, event_id)
        if hurt:
            p = run.player
            p.hp = p.max_hp - hurt
            run._emit("hp_changed", hp=p.hp, max_hp=p.max_hp)
            game.events.flush()
        from .base import tap
        tap(game, "e")
    func.__doc__ = f"{event_id}: valspjaldið opið."
    func.__qualname__ = f"ev_{event_id}_panel"
    return func


scene("ev_fylgja_world", steps=20)(_world("fylgja"))
scene("ev_fylgja_panel", steps=30)(_panel("fylgja"))
scene("ev_oskasteinn_world", steps=20)(_world("oskasteinn"))
scene("ev_oskasteinn_panel", steps=30)(_panel("oskasteinn", hurt=2))


@scene("fylgja_follow_strip", steps=1,
       strip=dict(frames=8, every=4, rect=(TEST_CENTER[0] - 72, TEST_CENTER[1] - 28, 128, 48)))
def fylgja_follow_strip(game):
    """Fylgjan trítlar á eftir Sunnu (Sunna gengur til hægri í prófunarherberginu)."""
    veteran(game)
    run = new_run(game, test_room=True)
    protect(run)
    put_player(run, run.player.pos + Vector2(-48, 0))
    fylgja = run.addons.get("fylgja")
    fylgja.summon("floor", run.player.pos + Vector2(-18, 2))
    step(game, 20)
    key_down(game, "d")
    step(game, 12)


def _dark_room(game):
    veteran(game)
    run = new_run(game)
    room = room_of(run, "combat", index=WARN_ROOM)
    director = begin_fight(game, run, room)
    protect(run, oil=SCENE_OIL)
    fylgja = run.addons.get("fylgja")
    fylgja.summon("run", run.player.pos + Vector2(FOX_AT))
    return run, room, director, fylgja


@scene("fylgja_warn", steps=3)
def fylgja_warn(game):
    """Lýsi lágt; tveir draugar utan ljóssins (aðeins augun sjást): fylgjan rís, snýr
    trýninu að þeim sem er nær og neistinn bendir í átt hans."""
    run, room, director, fylgja = _dark_room(game)
    p = run.player.pos
    near = add_enemy(run, "draugur", p + Vector2(NEAR), room=room, director=director,
                     state="idle")
    far = add_enemy(run, "draugur", p + Vector2(FAR), room=room, director=director,
                    state="idle")
    for _ in range(20):
        step(game)
        for e, off in ((near, NEAR), (far, FAR)):
            place(e, open_tile_center(run, p + Vector2(off), room))
            e.fsm.set_state("idle")
    protect(run, oil=SCENE_OIL)


@scene("fylgja_calm", steps=3)
def fylgja_calm(game):
    """Sama herbergi og lýsi án óvina: fylgjan situr róleg hjá Sunnu."""
    run, room, director, fylgja = _dark_room(game)
    put_player(run, run.player.pos)
    step(game, 20)
    protect(run, oil=SCENE_OIL)
