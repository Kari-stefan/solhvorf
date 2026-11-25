"""Player: Sunna (kafli 8). Ganga og Dash í M1, lampi, líf og Blossi í M3; erfir Actor frá M4
(damage, i-frames eftir högg, knockback og dauði).

Allar spilunartölur koma úr PLAYER í config.py. Tímamælar eru í ms.
"""

from pygame.math import Vector2

from ..combat.collision import move_circle
from ..config import FLARE, PLAYER
from .actor import _TIMER_EPS, Actor, tick as _tick
from .entity import Entity
from .lantern import Lantern

# ── Dash-eftirmyndir (kafli 15 og 16), ekki í config.py ──
AFTERIMAGE_COUNT = 3
AFTERIMAGE_ALPHA = 120      # alpha 120 → 0
AFTERIMAGE_MS = 220         # á 220 ms

# ── Blikk í i-frames eftir högg (kafli 8 og 16), ekki í config.py ──
HURT_BLINK_HZ = 10          # sýnilegt/ósýnilegt til skiptis, 10 sinnum á sekúndu

# ── Staðan "attack" (mynd 6), ekki í config.py ──
ATTACK_STATE_MS = 120       # frá því árás hefst; hreyfing er ekki læst á meðan


def source_id_of(source):
    """source_id atburða: strengurinn sjálfur (t.d. "lava") eða source.source_id."""
    if source is None:
        return None
    if isinstance(source, str):
        return source
    return getattr(source, "source_id", None)


class Player(Actor):
    def __init__(self, pos, floor, bus=None):
        super().__init__(pos, radius=PLAYER["radius"], sprite="sunna",
                         max_hp=PLAYER["max_hp"], floor=floor, bus=bus)
        self.hurt_ms = 0.0          # i-frames eftir högg (blikka); Dash-i-frames blikka ekki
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
        self.weapon = None
        self.attack_ms = 0.0        # tími eftir í stöðunni "attack"

    # ── Eiginleikar ───────────────────────────────
    @property
    def invulnerable(self):
        return self.iframes_ms > 0

    @property
    def hurt_blink_hidden(self):
        """True þá ramma sem sprite-ið er falið meðan i-frames eftir högg líða."""
        if self.hurt_ms <= 0 or self.dead:
            return False
        elapsed = PLAYER["iframes_ms"] - self.hurt_ms
        half_period = 1000.0 / (2 * HURT_BLINK_HZ)
        return int(elapsed // half_period) % 2 == 1

    @property
    def dash_speed(self):
        return PLAYER["dash_distance"] / (PLAYER["dash_ms"] / 1000.0)

    # ── Aðgerðir ──────────────────────────────────
    def can_dash(self):
        return not self.dead and self.state != "dash" and self.dash_cooldown_ms <= 0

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
        self.attack_ms = 0.0            # Dash hættir við árás (mynd 6)
        self.iframes_ms = max(self.iframes_ms, float(PLAYER["dash_iframes_ms"]))
        self._afterimages_spawned = 0
        self._update_facing(self.dash_dir.x)
        self._emit("dash_used", cooldown_ms=self.dash_cooldown_ms)
        return True

    def can_flare(self):
        """Cooldown búið og lýsi ≥ kostnaður (Blossi virkar ekki án lýsis)."""
        return (not self.dead and self.flare_cooldown_ms <= 0 and not self.lantern.empty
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

    def take_damage(self, amount, source=None):
        """False í i-frames (líka Dash) eða dauð; annars hp lækkar, 800 ms i-frames,
        knockback frá source og atburðirnir player_hit og hp_changed."""
        if self.iframes_ms > 0:
            return False
        return super().take_damage(amount, source)

    def on_hurt(self, amount, source):
        self.iframes_ms = float(PLAYER["iframes_ms"])
        self.hurt_ms = float(PLAYER["iframes_ms"])
        src_pos = getattr(source, "pos", None) if not isinstance(source, str) else None
        if src_pos is not None:
            away = self.pos - Vector2(src_pos)
            if away.length_squared() > 0:
                self.apply_knockback(away.normalize() * PLAYER["hurt_knockback_px"])
        self._emit("player_hit", amount=amount, source_id=source_id_of(source))
        self._emit("hp_changed", hp=self.hp, max_hp=self.max_hp)

    def die(self, source=None):
        if self.dead:
            return
        super().die(source)
        self.state = "dead"
        self.dash_left_ms = 0.0
        self.attack_ms = 0.0
        self._emit("player_died", source_id=source_id_of(source))

    def equip(self, weapon):
        """Setur vopnið (Weapon); Player.update kallar á weapon.update(dt)."""
        self.weapon = weapon

    def begin_attack(self):
        """Árás hófst (Weapon kallar): staðan "attack" í ATTACK_STATE_MS (mynd 6)."""
        if self.dead or self.state == "dash":
            return
        self.state = "attack"
        self.attack_ms = float(ATTACK_STATE_MS)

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
        if self.dead:
            # Dauð Sunna stendur kyrr: hvorki ganga, Dash, knockback né Blossi.
            Entity.update(self, dt)
            step_ms = dt * 1000.0
            self.hit_flash_ms = _tick(self.hit_flash_ms, step_ms)
            self.velocity = Vector2(0, 0)
            self.moving = False
            self.afterimages = []
            return
        super().update(dt)          # Actor: hit flash, stun og knockback
        step_ms = dt * 1000.0
        self.hurt_ms = _tick(self.hurt_ms, step_ms)
        self.iframes_ms = _tick(self.iframes_ms, step_ms)
        self.dash_cooldown_ms = _tick(self.dash_cooldown_ms, step_ms)
        self.flare_cooldown_ms = _tick(self.flare_cooldown_ms, step_ms)
        self.lantern.update(dt)         # kafli 22, skref 2: Lantern brennur
        if self.weapon is not None:
            self.weapon.update(dt)
        if self.state == "attack":
            self.attack_ms = _tick(self.attack_ms, step_ms)
            if self.attack_ms <= 0:
                self.state = "move"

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

        if self.state in ("move", "attack") and walk_ms > 0:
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
        if self.hurt_blink_hidden:
            if self.sprite and Entity.assets is not None:
                sx, sy = self.screen_pos(cam, alpha)
                self.draw_shadow(surf, sx, sy)
            return
        super().draw(surf, cam, alpha)
