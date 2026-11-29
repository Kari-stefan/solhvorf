"""Sérrúnirnar átta (kafli 10 og 20): undirklasar af Rune.

Þær sem hlusta á EventBus skrá sig í on_acquire með owner=self og afskrá sig
í on_remove. Allar tölur koma úr RUNES[id] í config.py.

v3 · V23: HailRune, NeedRune og HarvestRune lesa `hail_radius`, `need_hp`, `harvest_heal`
og `harvest_oil` gegnum `world.stat` (bandrúnirnar Hrímhagl, Berserksgangur og
Jötunmóður breyta þeim); gerviheimur án `stat` fær grunngildið úr RUNES.
"""

from pygame.math import Vector2

from ..config import FLARE, SLOWMO
from .base import Rune


def _world_stat(world, name, base):
    """V23: world.stat(name, base), eða base ef heimurinn hefur ekkert stat."""
    stat = getattr(world, "stat", None) if world is not None else None
    return stat(name, base) if stat is not None else base


def _alive_enemies(world):
    for e in list(getattr(world, "enemies", ()) or ()):
        if e.alive and not getattr(e, "dead", False) and not getattr(e, "intangible", False):
            yield e                 # ── X22 (bylgja 6) ── ósnertanleg vera er ekki skotmark


class _ListeningRune(Rune):
    """Rún sem hlustar á einn eða fleiri atburði á EventBus."""

    events = ()                     # [(atburður, nafn aðferðar)]

    def __init__(self, rune_id):
        super().__init__(rune_id)
        self.world = None
        self._subscribed_bus = None

    def on_acquire(self, world):
        self.world = world
        bus = self._bus(world)
        if bus is None or not hasattr(bus, "subscribe"):
            return
        for event, method in self.events:
            bus.subscribe(event, getattr(self, method), owner=self)
        self._subscribed_bus = bus

    def on_remove(self, world):
        bus = self._subscribed_bus
        if bus is not None:
            bus.unsubscribe_owner(self)
        self._subscribed_bus = None


class CritRune(Rune):
    """Kaun: crit-líkur."""

    def modify(self, name, value, world):
        if name == "crit_chance":
            return value + self.cfg["chance"]
        return value


class HailRune(_ListeningRune):
    """Hagall: Dash skilur eftir haglél á upphafsstað."""

    events = (("dash_used", "_on_dash_used"),)

    def _on_dash_used(self, pos=None, **_):
        world = self.world
        if world is None or pos is None:
            return
        collision = getattr(world, "collision", None)
        if collision is None:
            return
        center = Vector2(pos)
        r2 = float(_world_stat(world, "hail_radius", self.cfg["radius"])) ** 2     # V23
        player = self._player(world)
        for e in _alive_enemies(world):
            if (e.pos - center).length_squared() <= r2:
                collision.deal_damage(e, self.cfg["damage"], source=player)


class NeedRune(Rune):
    """Nauð: bónus við lágt líf."""

    def _active(self, world):
        player = self._player(world)
        if player is None:
            return False
        return player.hp <= _world_stat(world, "need_hp", self.cfg["hp"])     # V23

    def modify(self, name, value, world):
        if name == "damage_bonus" and self._active(world):
            return value + self.cfg["damage"]
        if name == "speed_mult" and self._active(world):
            return value + self.cfg["speed"]
        return value


class FrostRune(_ListeningRune):
    """Íss: melee-högg Sunnu hægja á óvinum."""

    events = (("damage_dealt", "_on_damage_dealt"),)

    def _on_damage_dealt(self, target=None, source=None, melee=False, **_):
        if not melee or target is None:
            return
        player = self._player(self.world)
        if player is not None and source is not player:
            return
        slow = getattr(target, "slow", None)
        if slow is not None:
            slow(self.cfg["slow"], self.cfg["ms"])


class HarvestRune(_ListeningRune):
    """Ár: læknar í byrjun hverrar hæðar."""

    events = (("floor_entered", "_on_floor_entered"),)

    def _on_floor_entered(self, **_):
        player = self._player(self.world)
        if player is not None and not getattr(player, "dead", False):
            world = self.world
            player.heal(int(round(_world_stat(world, "harvest_heal", self.cfg["heal"]))))
            oil = _world_stat(world, "harvest_oil", self.cfg.get("oil", 0))     # V23
            if oil > 0:
                player.lantern.gain(oil, "harvest")


class ReviveRune(Rune):
    """Maður: lífgar Sunnu einu sinni í runi."""

    def __init__(self, rune_id):
        super().__init__(rune_id)
        self.world = None
        self.used = False

    def on_acquire(self, world):
        self.world = world
        player = self._player(world)
        if player is not None and not self.used:
            player.revive_hook = self.revive

    def on_remove(self, world):
        player = self._player(world)
        if player is not None and getattr(player, "revive_hook", None) == self.revive:
            player.revive_hook = None

    def revive(self, player):
        """Kallað af Player þegar hún ætti að deyja; True = hún lifir."""
        if self.used:
            return False
        self.used = True
        player.revive_hook = None
        player.revive(self.cfg["hp"])
        player.flare(free=True)
        world = self.world
        slow_motion = getattr(world, "slow_motion", None)
        if slow_motion is not None:
            slow_motion(SLOWMO["revive_scale"], SLOWMO["revive_ms"])
        bus = self._bus(world)
        if bus is not None:
            bus.emit("player_revived")
        return True


class TerrorRune(_ListeningRune):
    """Ægishjálmur: óvinir flýja eftir Blossa; styttri Blossi cooldown."""

    events = (("flare_used", "_on_flare_used"),)

    def modify(self, name, value, world):
        if name == "flare_cooldown_ms":
            return self.cfg["cooldown_ms"]
        return value

    def _on_flare_used(self, pos=None, **_):
        world = self.world
        if world is None or pos is None:
            return
        center = Vector2(pos)
        r2 = float(FLARE["radius"]) ** 2
        for e in _alive_enemies(world):
            if (e.pos - center).length_squared() <= r2:
                fear = getattr(e, "fear", None)
                if fear is not None:
                    fear(self.cfg["flee_ms"])


class WayfinderRune(Rune):
    """Vegvísir: kortið sýnir öll herbergi og tegund þeirra."""

    def on_acquire(self, world):
        if world is not None:
            world.reveal_map = True
