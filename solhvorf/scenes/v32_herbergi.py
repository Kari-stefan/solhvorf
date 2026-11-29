"""Senur V32 · Herbergi með lögun og afbrigði.

room_templates_sheet: sjö bardagaherbergi 1. hæðar (gólfmyndin með viðbótum, í
    heimsstærð), hvert með sínu sniðmáti (þvingað með `run.layout_force`), með nafni.
blotsteinn: kistuherbergi 1. hæðar með Blótsteini; Sunna við steininn og spjaldið opið.
alagablettur: bardagaherbergi 1. hæðar með Álagabletti, hreinsað; Sunna við blettinn
    og [E] Rjúfa álögin.
leyniherbergi: leyniherbergi 1. hæðar, Sunna við sprungna vegginn með Blossa (glitrið),
    svo opnað (veggurinn er gólf og rúnirnar bíða inni).
"""

import pygame
from pygame.math import Vector2

from ..config import TILE
from ..states.base import GameState
from ..ui.widgets import draw_text
from . import scene
from .base import new_run, open_tile_center, protect, put_player, room_of, step, veteran

SHEET_CELL = (426, 240)
SHEET_BG = (14, 14, 20)
LABEL_SIZE = 20
FORCE_SEEDS = (20261221, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)


class _Sheet(GameState):
    """Yfirlag sem sýnir tilbúið blað (fyllir skjáinn)."""
    is_overlay = True

    def enter(self, image=None, **kwargs):
        self.image = image

    def draw(self, surf, alpha):
        if self.image is not None:
            surf.blit(self.image, (0, 0))


def _forced_run(game, force, biome=1, seeds=FORCE_SEEDS):
    """Run þar sem layout_force gildir: hæðin hlaðin aftur með þvinguninni."""
    for seed in seeds:
        run = new_run(game, biome=biome, seed=seed)
        run.layout_force = force
        run.load_floor()
        yield run


@scene("room_templates_sheet", steps=1)
def room_templates_sheet(game):
    """Sjö bardagaherbergi, hvert með sínu sniðmáti (gólfmyndin, heimsstærð)."""
    from .. import strings
    from ..world.templates import TEMPLATE_IDS
    veteran(game)
    sheet = pygame.Surface((1280, 720))
    sheet.fill(SHEET_BG)
    names = {"sulnagong": "Súlnagöng", "hringur": "Hringur", "threngsli": "Þrengsli",
             "kross": "Kross", "holmur": "Hólmur", "rustir": "Rústir", "vinkill": "Vinkill"}
    for i, tid in enumerate(TEMPLATE_IDS):
        cx, cy = (i % 3) * SHEET_CELL[0], (i // 3) * SHEET_CELL[1]
        for run in _forced_run(game, {"templates": tid}):
            room = next((r for r in run.floor.rooms if r.template == tid), None)
            if room is None or run.floor_image is None:
                continue
            rect = pygame.Rect((room.x - 1) * TILE, (room.y - 1) * TILE,
                               (room.w + 2) * TILE, (room.h + 2) * TILE)
            rect = rect.clip(run.floor_image.get_rect())
            crop = run.floor_image.subsurface(rect)
            w, h = crop.get_size()
            k = min(SHEET_CELL[0] / w, (SHEET_CELL[1] - 4) / h, 1.0)
            if k < 1.0:
                crop = pygame.transform.scale(crop, (int(w * k), int(h * k)))
            pos = (cx + (SHEET_CELL[0] - crop.get_width()) // 2,
                   cy + (SHEET_CELL[1] - crop.get_height()) // 2)
            sheet.blit(crop, pos)
            break
        draw_text(sheet, game.assets, names.get(tid, tid), (cx + 8, cy + 14), LABEL_SIZE,
                  (244, 239, 226), "left")
    _ = strings
    game.stack.push(_Sheet(game), image=sheet)


@scene("blotsteinn", steps=20)
def blotsteinn(game):
    """Blótsteinn í kistuherbergi 1. hæðar: spjaldið opið."""
    from ..entities.props import Altar
    veteran(game)
    run = next(_forced_run(game, {"variants": {"blotsteinn": True}}))
    protect(run, oil=80)
    run.ctx.silver = 64
    altar = next(p for p in run.props if isinstance(p, Altar))
    room = room_of(run, "chest")
    put_player(run, open_tile_center(run, altar.pos + Vector2(0, 22), room))
    step(game, 4)
    run._use_altar(altar)


@scene("alagablettur", steps=30)
def alagablettur(game):
    """Hreinsað bardagaherbergi með Álagabletti; Sunna stendur við blettinn."""
    from ..addons.v32_herbergi import CurseMark
    veteran(game)
    mark = None
    for run in _forced_run(game, {"variants": {"alagablettur": True}}):
        mark = next((p for p in run.props if isinstance(p, CurseMark)), None)
        if mark is not None and 12 <= mark.room.x <= 55 and 8 <= mark.room.y <= 28:
            break                       # herbergi fjarri jaðri hæðarinnar (myndavélin)
    protect(run, oil=90)
    if mark is None:
        return
    mark.room.state = "cleared"
    put_player(run, open_tile_center(run, mark.pos + Vector2(14, 6), mark.room))
    for b in run.braziers:              # eldstæði herbergisins logandi (hreinsað herbergi)
        if mark.room.contains_tile(*run.floor.tile_at(b.pos)):
            b.ignite()


@scene("leyniherbergi", steps=24)
def leyniherbergi(game):
    """Leyniherbergi: Blossi við sprungna vegginn opnar hann; rúnirnar bíða inni."""
    from ..world import variants as wv
    veteran(game)
    run = None
    for run in _forced_run(game, {"variants": {"leyniherbergi": True,
                                               "leyniherbergi_reward": "runes"}}):
        if wv.secrets_of(run.floor):
            break
    protect(run, oil=100)
    secret = wv.secrets_of(run.floor)[0]
    ox, oy = secret.outside
    put_player(run, Vector2((ox + 0.5) * TILE, (oy + 0.5) * TILE))
    step(game, 2)
    run.player.flare()
    step(game, 6)
