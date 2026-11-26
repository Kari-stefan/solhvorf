"""BootState: hleðsluskjár (kafli 14, „Aðrir skjáir“: Hleðsla; kafli 21).

Býr til öll sprites (eitt grid úr sprites.py í einu) og svo öll hljóð (ef
game.audio er virkt), EITT atriði í hverju update, og sýnir titilinn og
hleðslustiku sem fyllist. Tekur ekki við inntaki. Þegar allt er búið: on_done
ef gefið, annars fade og MainMenuState.
"""

import time

import pygame

from .. import strings
from ..audio import sounds
from ..config import COLORS, TITLE, UI
from ..sprites import SPRITES
from ..ui import layout
from ..ui.widgets import draw_text_spec
from .base import GameState

L = layout.BOOT
BAR_FILL = COLORS["focus"]     # lýsislitur #FFD166 (eins og fylling lýsismælis; COLORS hefur ekki "oil")
BAR_BORDER_PX = 1


class BootState(GameState):
    def __init__(self, game=None):
        super().__init__(game)
        self.items = []              # [("sprite" | "sound", nafn)]
        self.index = 0
        self.done = False
        self.sound_build_s = 0.0
        self.on_done = None

    @property
    def audio(self):
        return getattr(self.game, "audio", None)

    def enter(self, on_done=None, **kwargs):
        self.on_done = on_done
        self.items = [("sprite", name) for name in SPRITES]
        audio = self.audio
        if audio is not None and audio.enabled:
            self.items += [("sound", sid) for sid in sounds.ALL_IDS]
        self.index = 0
        self.done = False
        self.sound_build_s = 0.0

    @property
    def progress(self):
        if not self.items:
            return 1.0 if self.done else 0.0
        return self.index / len(self.items)

    def _load(self, kind, name):
        game = self.game
        if kind == "sprite":
            if game is not None:
                game.assets.sprite(name)
            return
        audio = self.audio
        if audio is None or not audio.enabled:
            return
        t = time.perf_counter()
        samples = sounds.build(name)
        self.sound_build_s += time.perf_counter() - t
        audio.load(name, samples)

    def update(self, dt):
        if self.done:
            return
        if self.index < len(self.items):
            kind, name = self.items[self.index]
            self._load(kind, name)
            self.index += 1
        if self.index >= len(self.items):
            self._finish()

    def _finish(self):
        self.done = True
        if self.on_done is not None:
            self.on_done()
            return
        from .main_menu import MainMenuState
        self.game.fade()
        self.game.stack.switch(MainMenuState(self.game))

    def draw(self, surf, alpha):
        surf.fill(pygame.Color(COLORS["bg"]))
        assets = self.game.assets
        draw_text_spec(surf, assets, TITLE, L["title"], UI["text"])
        bar = pygame.Rect(L["bar"]["rect"])
        pygame.draw.rect(surf, pygame.Color(UI["panel"]), bar)
        fill_w = int(round(bar.width * min(1.0, self.progress)))
        if fill_w > 0:
            pygame.draw.rect(surf, pygame.Color(BAR_FILL),
                             (bar.x, bar.y, fill_w, bar.height))
        pygame.draw.rect(surf, pygame.Color(UI["line"]), bar, BAR_BORDER_PX)
        draw_text_spec(surf, assets, strings.BOOT["loading"], L["label"], UI["text_dim"])
