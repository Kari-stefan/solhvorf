"""Entity: grunnklasi allra vera og hluta í heiminum (kafli 20).

`pos` er miðja hitbox-hringsins. Teikning: neðri brún sprite-gridsins
(án útlínurammans) er í pos.y + radius og gridið er miðjað í x.
"""

import pygame
from pygame.math import Vector2

from ..render import anim

# ── Fastar úr kafla 15 („Hreyfing án aukaramma“), ekki í config.py ──
IDLE_BOB_MS = 400           # kyrr: 1 px upp og niður á 400 ms fresti
WALK_BOB_MS = 150           # ganga: 1 px hopp á 150 ms fresti
BOB_PX = 1
# Skuggi (kafli 15, lag 1: „skuggi (ellipse) undir hverri“)
SHADOW_ALPHA = 90
SHADOW_COLOR = (0, 0, 0)
SHADOW_W_PAD = 2            # breidd = 2 × radius + pad
SHADOW_H_MIN = 3            # hæð = max(radius, SHADOW_H_MIN)
# Hreyfimyndir (áfangi 2, P02): vegalengd sem göngulotan fylgir. Stökk yfir
# ANIM_TELEPORT_PX í einu skrefi (staðsetning, hæðaskipti) teljast ekki með.
ANIM_TELEPORT_PX = 12.0
SHADOW_LIFT_SHRINK_PX = 2   # skuggi mjókkar um 2 px fyrir hvern px sem veran lyftist

_shadow_cache = {}


def shadow_size(radius):
    return (max(2, int(round(2 * radius)) + SHADOW_W_PAD),
            max(SHADOW_H_MIN, int(round(radius))))


def shadow_surface(radius):
    """Hálfgegnsæ dökk ellipse; geymd í cache eftir radíus."""
    return shadow_surface_wh(*shadow_size(radius))


def shadow_surface_wh(w, h):
    """Skuggi af stærðinni w × h (í cache)."""
    w, h = max(2, int(w)), max(1, int(h))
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
        self.anim_dist = 0.0        # uppsöfnuð vegalengd (px): göngulotan fylgir henni

    def update(self, dt):
        moved = (self.pos - self.prev_pos).length()
        if moved <= ANIM_TELEPORT_PX:
            self.anim_dist += moved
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

    def draw_shadow(self, surf, sx, sy, pose=None):
        """Skuggi undir verunni. `pose` (render.anim.Pose): skugginn minnkar þegar
        veran lyftist (dy < 0), breikkar/mjókkar með kremju (dw) og fylgir dx."""
        if pose is None:
            sh = shadow_surface(self.radius)
        else:
            w, h = shadow_size(self.radius)
            lift = max(0, -pose.dy)
            w += pose.dw - SHADOW_LIFT_SHRINK_PX * lift
            if lift >= 2:
                h -= 1
            sh = shadow_surface_wh(max(2, w), max(2, h))
            sx += pose.dx
        bottom = sy + int(round(self.radius))
        surf.blit(sh, (sx - sh.get_width() // 2, bottom - sh.get_height() // 2 - 1))

    def anim_geometry(self, elite=False):
        """Rúmfræði sprite-sins fyrir hreyfimyndir (fætur, halli, lampi)."""
        return anim.geometry(Entity.assets, self.sprite, flip=self.facing == -1, elite=elite)

    @staticmethod
    def blit_alpha(surf, img, pos, alpha=255):
        """Blittar img með heildar-alpha án þess að afrita (alpha er sett og skilað)."""
        if alpha >= 255:
            surf.blit(img, pos)
            return
        prev = img.get_alpha()
        img.set_alpha(alpha)
        surf.blit(img, pos)
        img.set_alpha(prev)

    def blit_posed(self, surf, img, pose, geom, left, top, alpha=255):
        """Teiknar img í stöðunni pose (render.anim), þar sem (left, top) er staða
        óbreyttrar myndar. Rammar koma úr cache (engin ný Surface eftir upphitun)."""
        frame, ox, oy = anim.frame(img, pose, geom)
        self.blit_alpha(surf, frame, (left + ox + pose.dx, top + oy + pose.dy), alpha)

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
