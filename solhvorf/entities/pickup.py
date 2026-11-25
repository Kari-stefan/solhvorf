"""Pickup: lýsisdropi, silfur eða hjarta sem sogast að leikmanni (kafli 8, 20 og 24).

Segull: innan PLAYER["magnet_radius"] færist pickup beint að markinu á
PLAYER["magnet_speed"] (engin veggjaprófun); innan PLAYER["pickup_radius"]
er hann tekinn upp og `pickup_taken(kind, amount, pos)` sendur. Pickup beitir
áhrifunum ekki sjálfur. Eftir TIMING["pickup_life_ms"] hverfur hann án atburðar.
"""

from pygame.math import Vector2

from ..config import PLAYER, TIMING
from .entity import Entity

SPRITES = {"oil": "dropi", "silver": "silfur", "heart": "hjarta"}
PICKUP_RADIUS = 4.0         # hitbox (útlit og skuggi); upptaka fer eftir pickup_radius


class Pickup(Entity):
    def __init__(self, kind="oil", pos=(0, 0), amount=0, target=None, bus=None):
        super().__init__(pos, radius=PICKUP_RADIUS, sprite=SPRITES[kind])
        self.reset(kind, pos, amount, target, bus)

    def reset(self, kind, pos, amount, target, bus=None):
        """Endurnýting (object pool kemur í M4)."""
        self.kind = kind
        self.sprite = SPRITES[kind]
        self.pos = Vector2(pos)
        self.prev_pos = Vector2(self.pos)
        self.amount = int(amount)
        self.target = target
        self.bus = bus
        self.life_ms = float(TIMING["pickup_life_ms"])
        self.alive = True
        self.moving = False
        self.anim_ms = 0.0

    def _take(self):
        self.alive = False
        if self.bus is not None:
            self.bus.emit("pickup_taken", kind=self.kind, amount=self.amount,
                          pos=Vector2(self.pos))

    def _distance(self):
        return (Vector2(self.target.pos) - self.pos).length()

    def update(self, dt):
        if not self.alive:
            return
        super().update(dt)
        self.life_ms -= dt * 1000.0
        if self.life_ms <= 0:
            self.life_ms = 0.0
            self.alive = False
            return
        self.moving = False
        if self.target is None or not getattr(self.target, "alive", True):
            return
        d = self._distance()
        if d <= PLAYER["pickup_radius"]:
            self._take()
            return
        if d <= PLAYER["magnet_radius"]:
            step = min(PLAYER["magnet_speed"] * dt, d)
            self.pos += (Vector2(self.target.pos) - self.pos) / d * step
            self.moving = True
            if self._distance() <= PLAYER["pickup_radius"]:
                self._take()
