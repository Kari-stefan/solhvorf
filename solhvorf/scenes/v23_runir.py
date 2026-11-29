"""Senur V23 · Rúnir og bandrúnir (PLAN-V3.md, V23).

rune_choice_bandrun  rúnaval með bandrún (Sólbruni: Sunna á Sól og Kaun) í sæti 0, við hlið
                     algengrar og Magnaðrar rúnar; fókus á bandrúninni.
rune_choice_four     Boss-tilboð með Gjöf: fjögur spjöld (raunverulegt tilboð RuneManager).
runes_26_sheet       öll 36 táknin í lit sjaldgæfni sinnar, með nafni, í röð RUNES.
"""

import pygame

from .. import strings
from ..config import COLORS, RARITY_COLORS, RUNE_OFFERS, RUNES, UI, WINDOW
from ..states.base import GameState
from . import scene
from .base import new_run, protect, step, veteran

SETTLE_STEPS = 20
BAND_OFFER = ("solbruni", "jor", "dagur")        # bandrún, algeng, Mögnuð
BAND_PARENTS = ("sol", "kaun")
FOUR_OWNED = ("gjof", "sol", "kaun")

# ── Blaðið (aðeins úttektartól) ──
SHEET_COLS = 9
SHEET_TOP = 40
SHEET_CELL = (140, 168)
SHEET_GLYPH = (48, 72)
SHEET_UNIT = 12
SHEET_WIDTH = 5
SHEET_NAME_SIZE = 16
SHEET_RARITY_SIZE = 16
SHEET_NAME_DY = 96
SHEET_RARITY_DY = 118


def _run(game, runes=()):
    veteran(game)
    run = new_run(game)
    protect(run)
    for rid in runes:
        run.take_rune(rid)
    protect(run)
    step(game, SETTLE_STEPS)
    return run


@scene("rune_choice_bandrun", steps=40)
def rune_choice_bandrun(game):
    """Bandrún í sæti 0 (Sunna á báða foreldra), algeng og Mögnuð rún við hlið."""
    run = _run(game, BAND_PARENTS)
    run.open_rune_choice(len(BAND_OFFER), offer=list(BAND_OFFER))


@scene("rune_choice_four", steps=40)
def rune_choice_four(game):
    """Boss-tilboð með Gjöf: RuneManager.offer(3, source="boss") gefur fjögur spjöld."""
    run = _run(game, FOUR_OWNED)
    offer = run.ctx.rune_manager.offer(RUNE_OFFERS["boss"], run.rng, source="boss")
    run.open_rune_choice(len(offer), source="boss", can_skip=False, offer=offer)


class RuneSheetState(GameState):
    """Öll tákn RUNES á einu blaði (sena runes_26_sheet)."""

    def __init__(self, game=None):
        super().__init__(game)
        self._img = None

    def _build(self):
        from ..states.rune_choice import rarity_name
        from ..ui.glyphs import glyph_image
        assets = self.game.assets
        img = pygame.Surface(WINDOW)
        img.fill(pygame.Color(COLORS["bg"]))
        cw, ch = SHEET_CELL
        x0 = (WINDOW[0] - SHEET_COLS * cw) // 2
        for i, rid in enumerate(RUNES):
            col, row = i % SHEET_COLS, i // SHEET_COLS
            cx = x0 + col * cw + cw // 2
            top = SHEET_TOP + row * ch
            rarity = RUNES[rid]["rarity"]
            color = RARITY_COLORS[rarity]
            glyph = glyph_image(rid, SHEET_GLYPH, color, SHEET_WIDTH, SHEET_UNIT)
            img.blit(glyph, glyph.get_rect(midtop=(cx, top)))
            for text, dy, size, c in (
                    (strings.RUNES[rid]["name"], SHEET_NAME_DY, SHEET_NAME_SIZE, UI["text"]),
                    (rarity_name(rarity), SHEET_RARITY_DY, SHEET_RARITY_SIZE, color)):
                t = assets.font(size).render(text, True, pygame.Color(c))
                img.blit(t, t.get_rect(midtop=(cx, top + dy)))
        self._img = img

    def draw(self, surf, alpha):
        if self._img is None:
            self._build()
        surf.blit(self._img, (0, 0))


@scene("runes_26_sheet", steps=2)
def runes_26_sheet(game):
    """Öll 36 táknin (18 + 8 fornrúnir + 10 bandrúnir) í lit sjaldgæfni sinnar."""
    game.stack.switch(RuneSheetState(game))
