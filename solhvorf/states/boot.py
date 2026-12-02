"""BootState: hleðsluskjár (kafli 14, „Aðrir skjáir“: Hleðsla; kafli 21).

Býr til öll sprites (eitt grid úr sprites.py í einu) og svo öll hljóð (ef
game.audio er virkt), EITT atriði í hverju update, og sýnir titilinn og
hleðslustiku sem fyllist. Tekur ekki við inntaki. Þegar allt er búið: on_done
ef gefið, annars fade og MainMenuState.

v3 · V41: í fyrsta sinn (`intro.should_play`: `game.gating` og `runs_started == 0`) fer
hleðslan í upphafsatriðið (IntroState) í stað aðalvalmyndarinnar; annars rennur
aðalvalmyndin inn (`render/transitions.slide`, 120 ms).
"""

import time

import pygame

from .. import strings
from ..audio import sounds
from ..config import COLORS, PALETTE, TITLE, UI
from ..sprites import SPRITES
from ..ui import layout
from ..ui.widgets import PX, draw_text_spec, glow_text, mix
from .base import GameState

L = layout.BOOT
BAR_FILL = COLORS["focus"]     # lýsislitur #FFD166 (eins og fylling lýsismælis; COLORS hefur ekki "oil")
BAR_BORDER_PX = 1
# ── Áfangi 2 · P04: titill með bjarma og skraut utan um stikuna ──
TITLE_GLOW_COLOR = COLORS["lamp"]
TITLE_GLOW_SPREAD = 16
TITLE_GLOW_STRENGTH = 1
FRAME_GAP = 3 * PX               # bil frá stikunni að skrautrammanum (stikan sjálf óbreytt)
FRAME_COLOR = mix(UI["line"], COLORS["bg"], 0.35)
CAP_COLOR = COLORS["focus"]      # tíglar við enda stikunnar
CAP_CORE = PALETTE["Y"]
CAP_CELLS = ((0, -2), (-1, -1), (0, -1), (1, -1), (-2, 0), (-1, 0), (1, 0), (2, 0),
             (-1, 1), (0, 1), (1, 1), (0, 2))


class BootState(GameState):
    def __init__(self, game=None):
        super().__init__(game)
        self.items = []              # [("sprite" | "sound", nafn)]
        self.index = 0
        self.done = False
        self.sound_build_s = 0.0
        self.on_done = None
        self._title = None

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
        audio = self.audio                  # ── V45 ── mono-afrit hljóðanna úr minni (í glugga)
        if audio is not None and audio.enabled and not getattr(self.game, "headless", False):
            audio.release_build_cache()
        if self.on_done is not None:
            self.on_done()
            return
        # ── V41 ── upphafsatriðið í fyrsta sinn (gating og runs_started == 0), annars
        # rennur aðalvalmyndin inn (render/transitions.slide)
        from .intro import IntroState, should_play
        if should_play(self.game):
            self.game.fade()
            self.game.stack.switch(IntroState(self.game))
            return
        from ..render import transitions
        from .main_menu import MainMenuState
        transitions.slide(self.game, 1)
        self.game.stack.switch(MainMenuState(self.game))

    def _title_layers(self, assets):
        if self._title is None:
            spec = L["title"]
            glow, text = glow_text(assets, TITLE, spec["size"], UI["text"], TITLE_GLOW_COLOR,
                                   TITLE_GLOW_SPREAD, TITLE_GLOW_STRENGTH)
            self._title = (glow, text, text.get_rect(center=spec["pos"]).topleft)
        return self._title

    @staticmethod
    def _draw_frame(surf, bar):
        """Skraut utan við stikuna: þunnur rammi og tígull við hvorn enda."""
        frame = bar.inflate(2 * FRAME_GAP, 2 * FRAME_GAP)
        pygame.draw.rect(surf, FRAME_COLOR, frame, PX)
        gold, core = pygame.Color(CAP_COLOR), pygame.Color(CAP_CORE)
        cy = bar.centery - PX // 2
        for cx in (frame.left - PX // 2, frame.right - PX // 2):
            surf.fill(pygame.Color(COLORS["bg"]), (cx - 3 * PX, cy - 3 * PX, 7 * PX, 7 * PX))
            for col, row in CAP_CELLS:
                surf.fill(gold, (cx + col * PX, cy + row * PX, PX, PX))
            surf.fill(core, (cx, cy, PX, PX))

    def draw(self, surf, alpha):
        surf.fill(pygame.Color(COLORS["bg"]))
        assets = self.game.assets
        glow, text, pos = self._title_layers(assets)
        surf.blit(glow, pos)
        surf.blit(text, pos)
        bar = pygame.Rect(L["bar"]["rect"])
        self._draw_frame(surf, bar)
        pygame.draw.rect(surf, pygame.Color(UI["panel"]), bar)
        fill_w = int(round(bar.width * min(1.0, self.progress)))
        if fill_w > 0:
            pygame.draw.rect(surf, pygame.Color(BAR_FILL),
                             (bar.x, bar.y, fill_w, bar.height))
        pygame.draw.rect(surf, pygame.Color(UI["line"]), bar, BAR_BORDER_PX)
        draw_text_spec(surf, assets, strings.BOOT["loading"], L["label"], UI["text_dim"])
