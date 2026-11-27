"""Senur V13 (pixel-letur og eitt viðmótskerfi).

v13_font_sheet   Öll tákn beggja leturgerða (STORT og SMATT) ×2 og ×4, og prófunarorðin
                 („LJÓSIÐ SLOKKNAÐI“, „ekki“, „Hraunhellar“, „Silfur“, „damage“,
                 „Grýluhellir“) í báðum letrum ×2 og STORT ×4 og ×6.
v13_logo         Merki leiksins (`logo_solhvorf` ×8) með þrepuðum bjarma á dökkum grunni,
                 og merkið ×4 á aðalvalmyndarhimni til samanburðar.
v13_hud_states   HUD á 2 px neti: fullt lýsi, Boss-stika með fasamerkjum, fimm rúnir og
                 kort; í miðjunni lýsisstikan við 10 lýsi og tómt lýsi (eftirmyndir efra
                 vinstra horns HUD).

Senurnar teikna kyrrstæða mynd (einu sinni í cache) og nota engar slembitölur.
"""

import pygame

from ..config import COLORS, UI
from ..core.events import EventBus
from ..states.base import GameState
from ..ui.font_data import FACES
from ..ui.pixelfont import PixelFont
from . import scene
from .base import new_run, veteran

SAMPLES = ("LJÓSIÐ SLOKKNAÐI", "ekki", "Hraunhellar", "Silfur", "damage", "Grýluhellir")
SHEET_MARGIN = 16
SHEET_GAP = 10                  # bil milli hluta blaðsins
WORD_GAP = 28                   # bil milli prófunarorða í línu
HUD_RUNES = ("sol", "kaun", "tyr", "bjarkan", "fe")
HUD_TIME_S = 61.0
HUD_CORNER = (0, 0, 336, 130)   # efra vinstra horn HUD (hjörtu, lýsi, silfur)
HUD_VARIANT_POS = ((472, 230), (472, 380))
HUD_VARIANTS = ((10.0, 3, 0.05), (0.0, 1, 0.05))    # (lýsi, líf, klukka HUD)


class _SheetState(GameState):
    """Kyrrstæð mynd sem `build(game)` teiknar einu sinni."""

    def __init__(self, game, build):
        super().__init__(game)
        self._build = build
        self._img = None

    def draw(self, surf, alpha):
        if self._img is None:
            self._img = self._build(self.game)
        surf.blit(self._img, (0, 0))


def _lines(font, text, width):
    """Textinn brotinn í línur sem eru mest `width` px (stafur fyrir staf)."""
    out, cur = [], ""
    for ch in text:
        if cur and font.size(cur + ch)[0] > width:
            out.append(cur)
            cur = ""
        cur += ch
    if cur:
        out.append(cur)
    return out


def _font_sheet(game):
    w, h = game.screen.get_size()
    surf = pygame.Surface((w, h))
    surf.fill(pygame.Color(COLORS["bg"]))
    color = pygame.Color(UI["text"])
    x, y = SHEET_MARGIN, SHEET_MARGIN
    width = w - 2 * SHEET_MARGIN
    for face in ("stort", "smatt"):
        chars = "".join(ch for ch in FACES[face]["glyphs"] if ch != " ")
        for scale in (2, 4):
            font = PixelFont(face, scale)
            for line in _lines(font, chars, width):
                surf.blit(font.render(line, False, color), (x, y))
                y += font.get_linesize()
            y += SHEET_GAP
    for face, scale in (("stort", 2), ("smatt", 2), ("stort", 4)):
        font = PixelFont(face, scale)
        cx = x
        for word in SAMPLES:
            img = font.render(word, False, color)
            if cx > x and cx + img.get_width() > x + width:
                cx = x
                y += font.get_linesize()
            surf.blit(img, (cx, y))
            cx += img.get_width() + WORD_GAP
        y += font.get_linesize() + SHEET_GAP // 2
    font = PixelFont("stort", 6)
    surf.blit(font.render(SAMPLES[0], False, color), (x, y))
    return surf


def _logo_sheet(game):
    from ..states.main_menu import _layers, _draw_animated_background, logo_layers
    w, h = game.screen.get_size()
    surf = pygame.Surface((w, h))
    _draw_animated_background(surf, _layers((w, h)), 0.0)
    glow, logo = logo_layers(game.assets)
    pos = ((w - logo.get_width()) // 2 & ~1, (h // 2 - logo.get_height()) // 2 & ~1)
    surf.fill(pygame.Color(COLORS["bg"]), (0, 0, w, h // 2))
    surf.blit(glow, pos)
    surf.blit(logo, pos)
    small = pygame.transform.scale(logo, (logo.get_width() // 2, logo.get_height() // 2))
    sglow = pygame.transform.scale(glow, small.get_size())
    spos = ((w - small.get_width()) // 2 & ~1, (h // 2 + h // 4 - small.get_height() // 2) & ~1)
    surf.blit(sglow, spos)
    surf.blit(small, spos)
    return surf


def _hud(game, oil, hp, clock):
    from ..ui.hud import HUD
    from ..ui.minimap import Minimap
    hud = HUD(game.assets, EventBus(), Minimap(game.assets))
    hud.reset(hp, 6, oil, 37, 1, "Hraunhellar", runes=list(HUD_RUNES))
    hud.time = clock
    hud.seals = 2
    return hud


def _hud_sheet(game, floor, ppos):
    w, h = game.screen.get_size()
    surf = pygame.Surface((w, h))
    surf.fill((0, 0, 0))
    hud = _hud(game, 100.0, 6, 0.0)
    hud.boss_id = "natttroll"
    hud.boss_max_hp, hud.boss_hp = 900, 600
    hud.boss_thresholds = (540, 225)
    hud.draw(surf, floor, ppos, HUD_TIME_S)
    for (oil, hp, clock), pos in zip(HUD_VARIANTS, HUD_VARIANT_POS):
        tmp = pygame.Surface((w, h))
        tmp.fill((0, 0, 0))
        _hud(game, oil, hp, clock).draw(tmp, None, None, HUD_TIME_S)
        surf.blit(tmp, pos, HUD_CORNER)
    return surf


@scene("v13_font_sheet", steps=1)
def v13_font_sheet(game):
    """Öll tákn STORT og SMATT ×2 og ×4 og prófunarorðin."""
    game.stack.switch(_SheetState(game, _font_sheet))


@scene("v13_logo", steps=1)
def v13_logo(game):
    """Merkið ×8 með bjarma á dökkum grunni, og ×4 á himni aðalvalmyndarinnar."""
    game.stack.switch(_SheetState(game, _logo_sheet))


@scene("v13_hud_states", steps=1)
def v13_hud_states(game):
    """HUD: fullt lýsi, Boss-stika, rúnir og kort; lýsi 10 og 0 í miðjunni."""
    veteran(game)
    run = new_run(game)
    floor, ppos = run.floor, tuple(run.player.pos)
    game.stack.switch(_SheetState(game, lambda g: _hud_sheet(g, floor, ppos)))
