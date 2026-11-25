"""Player: Sunna (kafli 8). Ganga og Dash í M1, lampi, líf og Blossi í M3; Actor kemur á milli í M4.

Allar spilunartölur koma úr PLAYER í config.py. Tímamælar eru í ms.
"""

from pygame.math import Vector2

from ..combat.collision import move_circle
from ..config import FLARE, PLAYER
from .entity import Entity
from .lantern import Lantern

# ── Dash-eftirmyndir (kafli 15 og 16), ekki í config.py ──
AFTERIMAGE_COUNT = 3
AFTERIMAGE_ALPHA = 120      # alpha 120 → 0
AFTERIMAGE_MS = 220         # á 220 ms

_TIMER_EPS = 1e-6           # tímamælir undir þessu (ms) telst búinn


def _tick(value, step):
    value -= step
    return 0.0 if value <= _TIMER_EPS else value


class Player(Entity):
    def __init__(self, pos, floor, bus=None):
        super().__init__(pos, radius=PLAYER["radius"], sprite="sunna")
        self.floor = floor
        self.bus = bus
        self.max_hp = PLAYER["max_hp"]
        self.hp = PLAYER["max_hp"]
        self.flare_cooldown_ms = 0.0
        self.lantern = Lantern(bus)
        self.move_input = Vector2(0, 0)
        self.aim = Vector2(self.pos)
        self.velocity = Vector2(0, 0)
        self.state = "move"
        self.iframes_ms = 0.0
        self.dash_cooldown_ms = 0.0
        self.dash_left_ms = 0.0
        self.dash_dir = Vector2(1, 0)
        self.dash_elapsed_ms = 0.0
        self._afterimages_spawned = 0
        self.afterimages = []       # [pos: Vector2, facing: int, age_ms: float]
        self.target_prop = None     # næsti Prop innan interact_radius (RunState setur)

    # ── Eiginleikar ───────────────────────────────
    @property
    def invulnerable(self):
        return self.iframes_ms > 0

    @property
    def dash_speed(self):
        return PLAYER["dash_distance"] / (PLAYER["dash_ms"] / 1000.0)

    # ── Aðgerðir ──────────────────────────────────
    def can_dash(self):
        return self.state != "dash" and self.dash_cooldown_ms <= 0

    def _dash_direction(self):
        if self.move_input.length_squared() > 0:
            return self.move_input.normalize()
        to_aim = Vector2(self.aim) - self.pos
        if to_aim.length_squared() > 0:
            return to_aim.normalize()
        return Vector2(self.facing, 0)

    def dash(self):
        if not self.can_dash():
            return False
        self.dash_dir = self._dash_direction()
        self.state = "dash"
        self.dash_left_ms = float(PLAYER["dash_ms"])
        self.dash_elapsed_ms = 0.0
        self.dash_cooldown_ms = float(PLAYER["dash_cooldown_ms"])
        self.iframes_ms = max(self.iframes_ms, float(PLAYER["dash_iframes_ms"]))
        self._afterimages_spawned = 0
        self._update_facing(self.dash_dir.x)
        self._emit("dash_used", cooldown_ms=self.dash_cooldown_ms)
        return True

    def can_flare(self):
        """Cooldown búið og lýsi ≥ kostnaður (Blossi virkar ekki án lýsis)."""
        return (self.flare_cooldown_ms <= 0 and not self.lantern.empty
                and self.lantern.oil >= FLARE["cost"])

    def flare(self):
        """Blossi (kafli 8): kostar FLARE["cost"] lýsi; áhrifin fara í gegnum flare_used."""
        if not self.can_flare():
            return False
        if not self.lantern.spend(FLARE["cost"], "flare"):
            return False
        self.flare_cooldown_ms = float(FLARE["cooldown_ms"])
        self._emit("flare_used", pos=Vector2(self.pos), cooldown_ms=self.flare_cooldown_ms)
        return True

    def heal(self, amount):
        """Læknar, klemmt við max_hp; skilar því sem bættist við."""
        before = self.hp
        self.hp = min(self.max_hp, self.hp + max(0, amount))
        if self.hp != before:
            self._emit("hp_changed", hp=self.hp, max_hp=self.max_hp)
        return self.hp - before

    def _emit(self, event, **data):
        if self.bus is not None:
            self.bus.emit(event, **data)

    def interact(self):
        """Notar Prop-ið sem RunState valdi (target_prop), ef það er til."""
        if self.target_prop is not None:
            self.target_prop.interact(self)

    # ── Uppfærsla ─────────────────────────────────
    def _update_facing(self, x):
        if x > 0:
            self.facing = 1
        elif x < 0:
            self.facing = -1

    def _move(self, delta):
        self.pos, _, _ = move_circle(self.floor.is_wall, self.pos, self.radius, delta)

    def _spawn_afterimages(self):
        """Eftirmyndir eru skildar eftir jafnt dreift yfir Dash."""
        interval = PLAYER["dash_ms"] / AFTERIMAGE_COUNT
        while (self._afterimages_spawned < AFTERIMAGE_COUNT
               and self.dash_elapsed_ms >= self._afterimages_spawned * interval):
            self.afterimages.append([Vector2(self.pos), self.facing, 0.0])
            self._afterimages_spawned += 1

    def update(self, dt):
        super().update(dt)
        step_ms = dt * 1000.0
        self.iframes_ms = _tick(self.iframes_ms, step_ms)
        self.dash_cooldown_ms = _tick(self.dash_cooldown_ms, step_ms)
        self.flare_cooldown_ms = _tick(self.flare_cooldown_ms, step_ms)
        self.lantern.update(dt)         # kafli 22, skref 2: Lantern brennur

        for img in self.afterimages:
            img[2] += step_ms
        self.afterimages = [a for a in self.afterimages if a[2] < AFTERIMAGE_MS]

        start = Vector2(self.pos)
        walk_ms = step_ms
        if self.state == "dash":
            self._spawn_afterimages()
            t = min(step_ms, self.dash_left_ms)
            self._move(self.dash_dir * (self.dash_speed * t / 1000.0))
            self.dash_left_ms -= t
            self.dash_elapsed_ms += t
            walk_ms = step_ms - t
            if self.dash_left_ms <= _TIMER_EPS:
                self.dash_left_ms = 0.0
                self.state = "move"
            else:
                walk_ms = 0.0

        if self.state == "move" and walk_ms > 0:
            direction = Vector2(self.move_input)
            if direction.length_squared() > 0:
                direction.normalize_ip()
                self._update_facing(direction.x)
                self._move(direction * (PLAYER["speed"] * walk_ms / 1000.0))

        moved = self.pos - start
        self.velocity = moved / dt if dt > 0 else Vector2(0, 0)
        self.moving = moved.length_squared() > 1e-12

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, cam, alpha):
        if self.sprite and Entity.assets is not None:
            for pos, facing, age in self.afterimages:
                a = int(AFTERIMAGE_ALPHA * (1.0 - age / AFTERIMAGE_MS))
                if a <= 0:
                    continue
                img = Entity.assets.sprite(self.sprite, flip=facing == -1).copy()
                img.set_alpha(a)
                sx, sy = round(pos.x) - cam[0], round(pos.y) - cam[1]
                surf.blit(img, self.sprite_topleft(img, sx, sy))
        super().draw(surf, cam, alpha)
