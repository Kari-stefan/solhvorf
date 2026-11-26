"""Senur P16: atburðir úr þjóðtrú (áfangi 2).

ev_<nafn>_world   hlutur atburðarins í hreinsuðu herbergi, Sunna við hann og [E]-ábendingin.
ev_<nafn>_panel   valspjald atburðarins opið (með 40 silfur, svo kostir séu á færi).
ev_result         niðurstöðulína eftir val (Dvergasteinn: vopnið brýnt).
ev_strip          Haugaeldur í heiminum: loginn flöktir (6 rammar).

Nöfn: alfasteinn, haugaeldur, krummi, dvergasteinn, draugaljos.
"""

from pygame.math import Vector2

from . import scene
from .base import new_run, open_tile_center, protect, put_player, step, tap, veteran

EVENT_NAMES = ("alfasteinn", "haugaeldur", "krummi", "dvergasteinn", "draugaljos")
SCENE_SILVER = 40
PLAYER_OFFSET = (-14, 10)           # Sunna stendur við hlutinn (vinstra megin, örlítið neðar)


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
        _setup(game, event_id)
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


for _name in EVENT_NAMES:
    scene(f"ev_{_name}_world", steps=20)(_world(_name))
    scene(f"ev_{_name}_panel", steps=30)(_panel(_name))


@scene("ev_result", steps=30)
def ev_result(game):
    """Dvergasteinn: [1] Láta brýna vopnið valið; niðurstöðulínan sést."""
    _setup(game, "dvergasteinn")
    tap(game, "e")
    step(game, 10)
    tap(game, "1")


@scene("ev_strip", steps=1, strip=dict(frames=6, every=4, rect=(310, 164, 88, 52), scale=4))
def ev_strip(game):
    """Haugaeldur: loginn flöktir og svífur (6 rammar, 4 skref á milli); Sunna og
    myndavélin fyrir neðan og vinstra megin við hauginn."""
    _setup(game, "haugaeldur")
