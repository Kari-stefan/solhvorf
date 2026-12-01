"""Senur V39: fimm atburðir og þrír sjaldgæfir fundir.

ev_<id>_world   hlutur atburðarins (fundarins) í hreinsuðu herbergi, Sunna við hann og
                [E]-ábendingin. Huldufólk: lestin gengur hjá (Standa kyrr valið).
ev_<id>_panel   valspjaldið opið (með 40 silfur, svo kostir séu á færi).

Nöfn: dys, tilberasmjor, nykurtjorn, baeli, graskinna, saemundur, marbendill, huldufolk.
"""

from pygame.math import Vector2

from . import scene
from .base import new_run, open_tile_center, protect, put_player, step, tap, veteran

V39_NAMES = ("dys", "tilberasmjor", "nykurtjorn", "baeli", "graskinna",
             "saemundur", "marbendill", "huldufolk")
SCENE_SILVER = 40
PLAYER_OFFSET = (-16, 10)           # Sunna stendur við hlutinn (vinstra megin, örlítið neðar)
TRAIN_STEPS = 110                   # lestin hálfnuð framhjá hlutnum


def _setup(game, event_id, silver=SCENE_SILVER):
    veteran(game)
    run = new_run(game)
    protect(run)
    addon = run.addons.get("events")
    prop = addon.force_event(event_id)
    prop.room.state = "cleared"
    run.ctx.silver = silver
    run._emit("silver_changed", silver=silver)
    put_player(run, open_tile_center(run, prop.pos + Vector2(PLAYER_OFFSET), room=prop.room))
    run.player.pos = prop.pos + Vector2(PLAYER_OFFSET)
    run.player.prev_pos = Vector2(run.player.pos)
    run.player.facing = 1
    step(game, 12)
    return run, addon, prop


def _world(event_id):
    def func(game):
        run, addon, prop = _setup(game, event_id)
        if event_id == "huldufolk":
            addon.choose("kyrr", prop)
            step(game, TRAIN_STEPS)
    func.__doc__ = f"{event_id}: hluturinn í hreinsuðu herbergi, Sunna við hann og ábendingin."
    func.__qualname__ = f"ev_{event_id}_world"
    return func


def _panel(event_id):
    def func(game):
        _setup(game, event_id)
        tap(game, "e")
    func.__doc__ = f"{event_id}: valspjaldið opið."
    func.__qualname__ = f"ev_{event_id}_panel"
    return func


for _name in V39_NAMES:
    scene(f"ev_{_name}_world", steps=20)(_world(_name))
    scene(f"ev_{_name}_panel", steps=30)(_panel(_name))
