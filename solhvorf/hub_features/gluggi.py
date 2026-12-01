"""V36 · Glugginn (PLAN-V3.md, V36): morgunroði eftir sigur og jólastjarnan.

Virkt AÐEINS þegar `game.gating` er á og ekki í `--smoke` (headless og prófin sem eru til
sjá gluggann óbreyttan).

- Morgunroði: í heimsókninni eftir sigur (`meta/story.take_homecoming(game, "gluggi") ==
  "victory"`) skín roði í rúðum gluggans (`SLOTS["gluggi"]`, sprite `hub_gluggi`) í stað
  norðurljósanna: rúðurnar fá lit dögunar á emissive-laginu (ein mynd í cache, teiknuð
  ofan á norðurljósin). Neðstu rúðuraðirnar (11–12, þar sem smákerti V26 loga) eru
  dimmar og einingin teiknar Á UNDAN `kertin.py` (sama `order`, nafnið fyrr í stafrófinu),
  svo logar kertanna sjást alltaf.
- Jólastjarnan: logar í efri rúðu hægra megin til frambúðar þegar `story.endings` hefur
  "threttandinn" eða gáttin (V21) hefur opnað `decor:jolastjarna` (afrekið `threttandinn`).
  Hún er ofan við raðir kertanna (raðir 3–7), svo hún hylur þau aldrei.
"""

import pygame

from ..meta import story
from ..meta.unlocks import gate_of
from ..sprites import EXTRA_SPRITES
from . import SLOTS, HubFeature

PANE = "k"                                  # rúðustafur gridsins hub_gluggi
CANDLE_ROWS = (11, 12)                      # raðir loga smákertanna (kertin.py)
DAWN_ROWS = (                               # (efsta röð, litur): ofan frá að sjóndeild
    (0, (46, 26, 70)),
    (5, (92, 40, 74)),
    (7, (150, 62, 60)),
    (9, (200, 104, 56)),
    (10, (236, 150, 70)),
    (11, (70, 34, 30)),                     # dimmt þar sem kertin loga
)
STAR_CENTER = (19, 5)                       # efri rúða hægra megin (hnit gluggans)
STAR_CORE = (255, 241, 184)
STAR_ARM = (255, 209, 102)
STAR_TIP = (150, 110, 50)
STAR_TWINKLE_MS = 700
DECOR = ("decor", "jolastjarna")


def _dawn_color(row):
    color = DAWN_ROWS[0][1]
    for top, c in DAWN_ROWS:
        if row >= top:
            color = c
    return color


class Gluggi(HubFeature):
    order = 100

    def __init__(self, hub):
        super().__init__(hub)
        self.dawn = False
        self._img = None
        self._t = 0.0

    @property
    def game(self):
        return getattr(self.hub, "game", None)

    def active(self):
        game = self.game
        if game is None or getattr(game, "smoke", False):
            return False
        return getattr(game, "gating", False) is True

    def props(self):
        """HubState.enter: morgunroðinn aðeins í heimsókninni eftir sigur."""
        self.dawn = story.take_homecoming(self.game, "gluggi") == "victory"
        self._t = 0.0
        return []

    def star(self):
        save = getattr(self.game, "save_data", None)
        if story.ENDING_THRETTANDINN in story.endings_of(save):
            return True
        gate = gate_of(self.hub)                # OPEN (hlið af / engin gátt): engin stjarna
        return not gate.open_all and gate.is_open(*DECOR)

    def update(self, dt):
        self._t += dt * 1000.0

    def dawn_image(self):
        """Rúður gluggans í lit dögunar (colorkey: aðeins rúðurnar teiknast)."""
        if self._img is None:
            grid = EXTRA_SPRITES["hub_gluggi"]["grid"]
            img = pygame.Surface((len(grid[0]), len(grid)))
            img.fill((0, 0, 0))
            img.set_colorkey((0, 0, 0))
            for y, row in enumerate(grid):
                for x, ch in enumerate(row):
                    if ch == PANE:
                        img.set_at((x, y), _dawn_color(y))
            self._img = img
        return self._img

    def draw_emissive(self, surf, cam, alpha):
        ox, oy = cam
        wx, wy = SLOTS["gluggi"]["rect"][:2]
        if self.dawn:
            surf.blit(self.dawn_image(), (wx - ox, wy - oy))
        if self.star():
            cx, cy = wx + STAR_CENTER[0] - ox, wy + STAR_CENTER[1] - oy
            surf.fill(STAR_CORE, (cx, cy, 1, 1))
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                surf.fill(STAR_ARM, (cx + dx, cy + dy, 1, 1))
            if int(self._t // STAR_TWINKLE_MS) % 2 == 0:
                for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                    surf.fill(STAR_TIP, (cx + dx, cy + dy, 1, 1))


FEATURE = Gluggi
