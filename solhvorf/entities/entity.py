"""Entity: grunnklasi allra vera og hluta í heiminum (kafli 20).

`pos` er miðja hitbox-hringsins. Teikning: neðri brún sprite-gridsins
(án útlínurammans) er í pos.y + radius og gridið er miðjað í x.
"""

import pygame
from pygame.math import Vector2

# ── Fastar úr kafla 15 („Hreyfing án aukaramma“), ekki í config.py ──
IDLE_BOB_MS = 400           # kyrr: 1 px upp og niður á 400 ms fresti
WALK_BOB_MS = 150           # ganga: 1 px hopp á 150 ms fresti
BOB_PX = 1
# Skuggi (kafli 15, lag 1: „skuggi (ellipse) undir hverri“)
SHADOW_ALPHA = 90
SHADOW_COLOR = (0, 0, 0)
SHADOW_W_PAD = 2            # breidd = 2 × radius + pad
SHADOW_H_MIN = 3            # hæð = max(radius, SHADOW_H_MIN)

_shadow_cache = {}


def shadow_surface(radius):
    """Hálfgegnsæ dökk ellipse; geymd í cache eftir radíus."""
    w = max(2, int(round(2 * radius)) + SHADOW_W_PAD)
    h = max(SHADOW_H_MIN, int(round(radius)))
    key = (w, h)
    surf = _shadow_cache.get(key)
    if surf is None:
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        pygame.draw.ellipse(surf, (*SHADOW_COLOR, SHADOW_ALPHA), surf.get_rect())
        _shadow_cache[key] = surf
    return surf


class Entity:
    assets = None   # AssetFactory; Game setur við ræsingu (Entity.assets = ...)

    def __init__(self, pos, radius=0.0, sprite=None):
        self.pos = Vector2(pos)
        self.prev_pos = Vector2(self.pos)
        self.radius = float(radius)
        self.sprite = sprite
        self.alive = True
        self.facing = 1
        self.moving = False
        self.anim_ms = 0.0

    def update(self, dt):
        self.prev_pos = Vector2(self.pos)
        self.anim_ms += dt * 1000.0

    def render_pos(self, alpha):
        return self.prev_pos + (self.pos - self.prev_pos) * alpha

    def bob_offset(self):
        """Lóðrétt hliðrun sprite-sins (0 eða −BOB_PX)."""
        period = WALK_BOB_MS if self.moving else IDLE_BOB_MS
        return -BOB_PX if int(self.anim_ms // period) % 2 else 0

    def screen_pos(self, cam, alpha):
        rp = self.render_pos(alpha)
        return round(rp.x) - cam[0], round(rp.y) - cam[1]

    def sprite_image(self):
        return Entity.assets.sprite(self.sprite, flip=self.facing == -1)

    def sprite_topleft(self, img, sx, sy):
        """Efra vinstra horn sprite-myndar (með útlínu) fyrir skjástöðu (sx, sy)."""
        gw = img.get_width() - 2
        gh = img.get_height() - 2
        left = sx - gw // 2 - 1
        top = sy + int(round(self.radius)) - gh - 1
        return left, top

    def draw_shadow(self, surf, sx, sy):
        sh = shadow_surface(self.radius)
        bottom = sy + int(round(self.radius))
        surf.blit(sh, (sx - sh.get_width() // 2, bottom - sh.get_height() // 2 - 1))

    def draw(self, surf, cam, alpha):
        if not self.sprite or Entity.assets is None:
            return
        sx, sy = self.screen_pos(cam, alpha)
        self.draw_shadow(surf, sx, sy)
        img = self.sprite_image()
        left, top = self.sprite_topleft(img, sx, sy)
        surf.blit(img, (left, top + self.bob_offset()))

    def draw_emissive(self, surf, cam, alpha):
        # Augnalag (emissive) kemur í M3/M4.
        pass
