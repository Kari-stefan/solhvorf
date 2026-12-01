"""V38 · Sagnakverið í baðstofunni (PLAN-V3.md, V38).

Virkt AÐEINS þegar `game.gating` er á (leikmannshamur) og ekki í `--smoke`, eins og
`amma_talar.py` og `gluggi.py`: headless, `--smoke` og prófin sem eru til sjá baðstofuna
óbreytta (aðalvalmyndin heldur fimm hnöppum; kverið er aðeins hér).

- Kverið liggur á gólfinu undir hillunni (`SLOTS["sagnakver"]`, sprite `v38_kver`,
  bakað á kyrrstæðu mynd herbergisins) með „[E] Sagnakverið“ (`PROMPTS["sagnakver"]`).
  E opnar `CodexState` (overlay ofan á baðstofunni).
- Hillan (`SLOTS["hilla"]`) glóir meðan `meta.codex.new` er ekki tómt: sama glóð og
  hlutirnir sem má nota í baðstofunni (`states/hub.GLOW_COLORS`, hringir eftir
  `GLOW_SIZE`, púls `GLOW_PULSE_MS`), á emissive-laginu innan reits hillunnar, svo hún
  hylur hvorki gluggann (`SLOTS["gluggi"]`), blöðru Ömmu (`SLOTS["bladra"]`) né kertin.
  Myndirnar (GLOW_LEVELS + 1) eru teiknaðar einu sinni; ekkert nýtt Surface per ramma.
"""

import math

import pygame
from pygame.math import Vector2

from ..meta import codex
from . import SLOTS, HubFeature

PROMPT_KEY = "sagnakver"
BOOK_SPRITE = "v38_kver"
GLOW_KIND = "chest"                     # gyllt glóð (sami litur og vopnakistan)
GLOW_RINGS = 4
GLOW_SHRINK = 0.22                      # hver hringur minni (sama og states/hub.py)
GLOW_LIFT = 4                           # glóðin situr svona ofan við fjöl hillunnar (px)
SHELF_BOARD_ROW = 9                     # röð fjalarinnar í hub_hilla (TTTT…)


def _scale(color, f):
    return tuple(max(0, min(255, int(round(c * f)))) for c in color)


class Sagnakver(HubFeature):
    order = 100

    def __init__(self, hub):
        super().__init__(hub)
        self.prop = None
        self._glows = None

    # ── Staða ─────────────────────────────────────
    @property
    def game(self):
        return getattr(self.hub, "game", None)

    @property
    def save(self):
        return getattr(self.game, "save_data", None)

    def active(self):
        game = self.game
        if game is None or getattr(game, "smoke", False):
            return False
        return getattr(game, "gating", False) is True

    def glowing(self):
        return codex.has_new(self.save)

    # ── Hlutur og herbergið ───────────────────────
    def props(self):
        from ..states.hub import HubProp
        self.prop = HubProp(Vector2(SLOTS["sagnakver"]["pos"]), PROMPT_KEY,
                            on_use=lambda _p: self.open())
        return [self.prop]

    def open(self):
        from ..states.codex import CodexState
        game = self.game
        if game is None or game.stack.top is not self.hub:
            return None
        state = CodexState(game)
        game.stack.push(state)
        return state

    def room_key(self):
        return (PROMPT_KEY,)

    def book_topleft(self, img):
        """Efra vinstra horn kversins (heimshnit): miðjað á reitinn, neðri brún 3 px neðar."""
        x, y = SLOTS["sagnakver"]["pos"]
        return x - img.get_width() // 2, y + 3 - img.get_height()

    def bake_room(self, surf, assets):
        img = assets.sprite(BOOK_SPRITE)
        x, y = self.book_topleft(img)
        surf.blit(img, self.hub.room.xy(x, y))

    # ── Glóð hillunnar ────────────────────────────
    def glow_rect(self):
        """Reitur glóðarmyndarinnar (heimshnit): innan SLOTS["hilla"]."""
        hx, hy, hw, hh = SLOTS["hilla"]["rect"]
        from ..states.hub import GLOW_SIZE
        gw = min(hw, GLOW_SIZE[0] + 6)
        gh = min(hh, GLOW_SIZE[1] + 4)
        cy = hy + SHELF_BOARD_ROW - GLOW_LIFT
        top = max(hy, min(hy + hh - gh, cy - gh // 2))
        return pygame.Rect(hx + (hw - gw) // 2, top, gw, gh)

    def _build_glows(self):
        from ..states.hub import GLOW_COLORS, GLOW_LEVELS
        rect = self.glow_rect()
        gw, gh = rect.size
        out = []
        for lv in range(GLOW_LEVELS + 1):
            f = 0.55 + 0.45 * lv / GLOW_LEVELS
            img = pygame.Surface((gw, gh))
            img.fill((0, 0, 0))
            base = _scale(GLOW_COLORS[GLOW_KIND], f)
            for ring in range(GLOW_RINGS):
                k = (ring + 1) / GLOW_RINGS
                r = pygame.Rect(0, 0, int(gw * (1 - ring * GLOW_SHRINK)),
                                int(gh * (1 - ring * GLOW_SHRINK)))
                r.center = (gw // 2, gh // 2)
                pygame.draw.ellipse(img, _scale(base, k), r)
            out.append(img)
        self._glows = out

    def glow_level(self):
        from ..states.hub import GLOW_LEVELS, GLOW_PULSE_MS
        room = getattr(self.hub, "room", None)
        t = room.t_ms if room is not None else 0.0
        s = 0.5 + 0.5 * math.sin(2 * math.pi * t / GLOW_PULSE_MS + 1.0)
        return int(round(s * GLOW_LEVELS))

    def draw_emissive(self, surf, cam, alpha):
        if not self.glowing():
            return
        if self._glows is None:
            self._build_glows()
        rect = self.glow_rect()
        ox, oy = cam
        surf.blit(self._glows[self.glow_level()], (rect.x - ox, rect.y - oy))


FEATURE = Sagnakver
