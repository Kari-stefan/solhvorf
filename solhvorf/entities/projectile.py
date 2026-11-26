"""Projectile: pooled skot (kafli 20 og 24).

Hreyfingu og árekstra sér CollisionSystem.step_projectiles um (kafli 22,
skref 4–5). Skot eru teiknuð í emissive-laginu svo þau sjáist í myrkri.
"""

import math

import pygame
from pygame.math import Vector2

from ..config import COLORS
from .entity import Entity

DEFAULT_COLOR = COLORS["lamp"]      # litur skots án sprite og án litar

# Skot með sprite er teiknað snúið í flugstefnu; snúnar myndir í cache í 15° þrepum.
ROTATION_STEP_DEG = 15
# Stefna sprite-sins í gridinu (gráður rangsælis frá +x á skjá). Annað: 0 (til hægri).
SPRITE_HEADING_DEG = {"w_atgeir": 45, "w_sax": 45}   # atgeirinn og saxið vísa upp til hægri

_rotated = {}


def heading_deg(velocity):
    """Flugstefna í gráðum rangsælis frá +x á skjá (y vísar niður)."""
    return math.degrees(math.atan2(-velocity.y, velocity.x))


def rotation_step(velocity, sprite):
    """Snúningur sprite-sins (gráður, rangsælis) námundaður í ROTATION_STEP_DEG."""
    angle = heading_deg(velocity) - SPRITE_HEADING_DEG.get(sprite, 0)
    return int(round(angle / ROTATION_STEP_DEG) * ROTATION_STEP_DEG) % 360


def rotated_sprite(assets, sprite, step):
    key = (assets, sprite, step)        # hver AssetFactory hefur eigin sprites
    img = _rotated.get(key)
    if img is None:
        base = assets.sprite(sprite)
        img = base if step == 0 else pygame.transform.rotate(base, step)
        _rotated[key] = img
    return img


class Projectile(Entity):
    def __init__(self):
        super().__init__((0, 0), radius=0.0)
        self.alive = False              # ónotað þar til reset()
        self.velocity = Vector2(0, 0)
        self.damage = 0
        self.bonus = 0.0            # bónusar Sunnu þegar skotinu var kastað (kafli 9, regla 1)
        self.crit = False           # crit kastað þegar skotinu var kastað (regla 2)
        self.owner = "enemy"
        self.pierce = 1
        self.traveled = 0.0
        self.max_range = 0.0
        self.hit_ids = set()
        self.color = None
        self.source = None
        self._source_id = None
        self.light_radius = 0.0
        self.blast_radius = 0.0
        self.light_ms = 0.0         # ljós sprengingar (ms) þegar skot með blast_radius springur
        self.streak = 0.0           # > 0: teiknað sem strik (px) aftur úr skotinu (Ljósör)

    def reset(self, pos, velocity, damage, owner, radius, max_range, pierce=1,
              sprite=None, color=None, source=None, source_id=None,
              light_radius=0.0, blast_radius=0.0, bonus=0.0, crit=False, light_ms=0.0,
              streak=0.0):
        self.pos = Vector2(pos)
        self.prev_pos = Vector2(self.pos)
        self.velocity = Vector2(velocity)
        self.damage = int(damage)
        self.bonus = float(bonus)
        self.crit = bool(crit)
        self.owner = owner
        self.radius = float(radius)
        self.max_range = float(max_range)
        self.pierce = int(pierce)
        self.sprite = sprite
        self.color = color
        self.source = source
        self._source_id = source_id
        self.light_radius = float(light_radius)
        self.blast_radius = float(blast_radius)
        self.light_ms = float(light_ms)
        self.streak = float(streak)
        self.traveled = 0.0
        self.hit_ids = set()
        self.alive = True
        self.anim_ms = 0.0
        if self.velocity.x > 0:
            self.facing = 1
        elif self.velocity.x < 0:
            self.facing = -1
        return self

    @property
    def source_id(self):
        if self._source_id is not None:
            return self._source_id
        return getattr(self.source, "source_id", None)

    def update(self, dt):
        # Hreyfing fer fram í CollisionSystem.step_projectiles.
        self.anim_ms += dt * 1000.0

    def draw(self, surf, cam, alpha):
        pass                            # aðeins emissive-lagið

    def sprite_image(self):
        """Sprite skotsins snúið í flugstefnu (án hraða: óbreytt)."""
        if self.velocity.length_squared() <= 0:
            return Entity.assets.sprite(self.sprite)
        return rotated_sprite(Entity.assets, self.sprite,
                              rotation_step(self.velocity, self.sprite))

    def draw_emissive(self, surf, cam, alpha):
        if not self.alive:
            return
        sx, sy = self.screen_pos(cam, alpha)
        if self.sprite and Entity.assets is not None:
            img = self.sprite_image()
            surf.blit(img, (sx - img.get_width() // 2, sy - img.get_height() // 2))
            return
        color = pygame.Color(self.color if self.color is not None else DEFAULT_COLOR)
        if self.streak > 0 and self.velocity.length_squared() > 0:
            tail = self.velocity.normalize() * self.streak
            width = max(1, round(self.radius / 2))
            pygame.draw.line(surf, color, (sx - round(tail.x), sy - round(tail.y)), (sx, sy),
                             width)
            pygame.draw.circle(surf, color, (sx, sy), width)
            return
        pygame.draw.circle(surf, color, (sx, sy), max(1, round(self.radius)))
