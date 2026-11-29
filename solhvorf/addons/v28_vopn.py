"""Nýju vopnin (v3 · V28): slóð Skriðs, hringur Hringhöggs og skjöldur Fótbíts.

Les aðeins vopn Sunnu (`run.player.weapon`):
- Rimmugýgur: `trail` ([(x0, y0), (x1, y1), aldur ms]) dofnar á TRAIL_MS; `spin_ms` (aldur
  Hringhöggs) gefur hring sem þenst út að drægni þess; `charged` (haldið ≥ charge_ms) gefur
  daufan tilbúinn-hring.
- Bogi: dregið skot sýnir mið-línu sem lengist með drættinum (`draw_fraction()`).
- Fótbítur: meðan gluggi Bera af sér er opinn (`guarding`) og stutt eftir vörn
  (`parry_ms`) er skjöldurinn (`w_skjoldur`) teiknaður framan við Sunnu.

Allt á emissive-laginu (sést í myrkri eins og sveiflan), með pygame.draw án sléttunar og
sprite úr AssetFactory (cache). Ekkert virkt: ekkert teiknað.
"""

import math

import pygame

from ..combat import weapons as _weapons  # noqa: F401  (á undan v28_vopn, sjá þar)
from ..combat.v28_vopn import SPIN_RING_MS, TRAIL_MS
from ..config import PALETTE
from ..entities.entity import Entity
from . import Addon

TRAIL_COLOR = pygame.Color(PALETTE["c"])      # svellblátt: slóð Skriðs
RING_COLOR = pygame.Color(PALETTE["w"])
READY_COLOR = pygame.Color(PALETTE["y"])
DRAW_COLOR = pygame.Color(PALETTE["t"])
SHIELD_SPRITE = "w_skjoldur"
SHIELD_DIST = 9                               # px frá miðju Sunnu í miðunarátt
DRAW_LINE_PX = (6, 22)                        # mið-lína Boga: lengd við 0 og fullan drátt


def _scaled(color, k):
    k = max(0.0, min(1.0, k))
    return (int(color.r * k), int(color.g * k), int(color.b * k))


class WeaponsAddon(Addon):
    order = 76

    def _weapon(self):
        player = getattr(self.run, "player", None)
        if player is None or getattr(player, "dead", False):
            return None, None
        return player, getattr(player, "weapon", None)

    def draw_emissive(self, surf, cam, alpha):
        player, weapon = self._weapon()
        if weapon is None:
            return
        wid = getattr(weapon, "weapon_id", None)
        if wid == "rimmugygur":
            self._axe(surf, cam, alpha, player, weapon)
        elif wid == "bogi":
            self._bow(surf, cam, alpha, player, weapon)
        elif wid == "fotbitur":
            self._shield(surf, cam, alpha, player, weapon)

    @staticmethod
    def _center(player, cam, alpha):
        c = player.render_pos(alpha) if alpha is not None else player.pos
        return round(c.x) - cam[0], round(c.y) - cam[1]

    def _axe(self, surf, cam, alpha, player, w):
        for (x0, y0), (x1, y1), age in getattr(w, "trail", ()):
            c = _scaled(TRAIL_COLOR, 1.0 - age / TRAIL_MS)
            pygame.draw.line(surf, c, (round(x0) - cam[0], round(y0) - cam[1]),
                             (round(x1) - cam[0], round(y1) - cam[1]), 2)
        spin = getattr(w, "spin_ms", None)
        cx, cy = self._center(player, cam, alpha)
        if spin is not None:
            q = spin / SPIN_RING_MS
            r = int(round(w.cfg["lmb"]["spin"]["range"] * (0.6 + 0.4 * q)))
            pygame.draw.circle(surf, _scaled(RING_COLOR, 1.0 - q), (cx, cy), r, 2)
        elif getattr(w, "charged", False):
            r = int(w.cfg["lmb"]["spin"]["range"])
            pygame.draw.circle(surf, _scaled(READY_COLOR, 0.45), (cx, cy), r, 1)

    def _bow(self, surf, cam, alpha, player, w):
        f = w.draw_fraction() if getattr(w, "drawing", False) else 0.0
        if f <= 0:
            return
        cx, cy = self._center(player, cam, alpha)
        a = math.radians(w.aim_angle())
        length = DRAW_LINE_PX[0] + (DRAW_LINE_PX[1] - DRAW_LINE_PX[0]) * f
        end = (cx + round(math.cos(a) * length), cy + round(math.sin(a) * length))
        start = (cx + round(math.cos(a) * 4), cy + round(math.sin(a) * 4))
        color = READY_COLOR if f >= 1.0 else DRAW_COLOR
        pygame.draw.line(surf, _scaled(color, 0.4 + 0.6 * f), start, end, 1)

    def _shield(self, surf, cam, alpha, player, w):
        flash = getattr(w, "parry_ms", None)
        if not getattr(w, "guarding", False) and flash is None:
            return
        assets = Entity.assets
        if assets is None:
            return
        img = assets.sprite(SHIELD_SPRITE)
        cx, cy = self._center(player, cam, alpha)
        a = math.radians(w.aim_angle())
        x = cx + round(math.cos(a) * SHIELD_DIST) - img.get_width() // 2
        y = cy + round(math.sin(a) * SHIELD_DIST) - img.get_height() // 2
        surf.blit(img, (x, y))
        if flash is not None:
            q = flash / TRAIL_MS
            pygame.draw.circle(surf, _scaled(RING_COLOR, 1.0 - q),
                               (x + img.get_width() // 2, y + img.get_height() // 2),
                               int(8 + 6 * q), 1)


ADDON = WeaponsAddon
