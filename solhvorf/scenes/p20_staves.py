"""Senur P20: galdrastafir (áfangi 2).

stave_page                Rauðskinnublað á gólfi Elite-herbergisins (hreinsað), Sunna við
                          það og [E]-ábendingin.
stave_choice              valskjárinn opinn með tveimur skinnblöðum.
stave_sheet               öll sex blöðin (táknin stór, nöfn, uppruni og áhrif) hlið við hlið.
stave_hud                 bardagi á 1. hæð (eins og fight_b1) og Sunna á fjóra stafi:
                          táknaröðin vinstra megin fyrir neðan silfrið.
stave_rosahringur_strip   Rosahringur endurgeldur fyrsta höggið: hringurinn brotnar
                          (6 rammar).
"""

import pygame
from pygame.math import Vector2

from ..states.base import GameState
from . import scene
from .base import (add_enemy, begin_fight, new_run, open_tile_center, protect, put_player,
                   room_of, setup_fight_b1, step, tap, veteran)

PAGE_OFFSET = (22, -6)              # blaðið aðeins til hægri við miðju herbergisins
PLAYER_OFFSET = (-14, 8)            # Sunna stendur við blaðið (vinstra megin, neðar)
HUD_STAVES = ("kaupaloki", "rosahringur", "thjofastafur", "draumstafur")
FIGHT_ROOM = 7                      # sama bardagaherbergi og fight_b1
RING_ENEMY_OFFSET = Vector2(-20, 0)
SHEET_W, SHEET_H = 196, 264         # hvert blað smækkað í blaðröðinni
SHEET_GAP = 8
SHEET_Y = 228
SHEET_TITLE_Y = 150


def _page_setup(game):
    veteran(game)
    run = new_run(game)
    protect(run)
    room = room_of(run, "elite")
    room.state = "cleared"          # enginn bardagi hefst þegar Sunna gengur inn
    addon = run.addons.get("staves")
    page = addon.drop_page(Vector2(room.center_px()) + Vector2(PAGE_OFFSET))
    put_player(run, open_tile_center(run, page.pos + Vector2(PLAYER_OFFSET), room=room))
    run.player.pos = page.pos + Vector2(PLAYER_OFFSET)
    run.player.prev_pos = Vector2(run.player.pos)
    run.player.facing = 1
    step(game, 12)
    return run, addon, page


@scene("stave_page", steps=20)
def stave_page(game):
    """Rauðskinnublað á gólfi hreinsaðs Elite-herbergis, Sunna við það og ábendingin."""
    _page_setup(game)


@scene("stave_choice", steps=40)
def stave_choice(game):
    """Valskjárinn: tvö skinnblöð (stafir sem Sunna á ekki), fyrra í fókus."""
    _page_setup(game)
    tap(game, "e")


class _SheetState(GameState):
    """Aðeins sena: öll sex blöðin í röð (smækkuð), yfir runinu."""

    is_overlay = True

    def enter(self, **kwargs):
        self._img = None

    def _build(self):
        from ..config import WINDOW
        from ..states import stave_choice as sc
        from ..ui import layout
        from ..ui.widgets import glow_text
        from ..world import staves as st
        assets = self.game.assets
        img = pygame.Surface(WINDOW, pygame.SRCALPHA)
        img.fill((0, 0, 0, layout.DIM_ALPHA + 40))
        glow, text = glow_text(assets, st.STAVE_TEXT["ui"]["title"], sc.TITLE_SIZE,
                               "#FFF1B8", sc.TITLE_GLOW, spread=14, strength=2)
        r = text.get_rect(center=(WINDOW[0] // 2, SHEET_TITLE_Y))
        img.blit(glow, r)
        img.blit(text, r)
        n = len(st.STAVE_IDS)
        x0 = (WINDOW[0] - (n * SHEET_W + (n - 1) * SHEET_GAP)) // 2
        for i, sid in enumerate(st.STAVE_IDS):
            page = sc.page_surface(assets, sid)
            small = pygame.transform.smoothscale(page, (SHEET_W, SHEET_H))
            img.blit(small, (x0 + i * (SHEET_W + SHEET_GAP), SHEET_Y))
        self._img = img

    def draw(self, surf, alpha):
        if self._img is None:
            self._build()
        surf.blit(self._img, (0, 0))


@scene("stave_sheet", steps=4)
def stave_sheet(game):
    """Öll sex galdrastafablöðin hlið við hlið (tákn, nafn, uppruni, áhrif)."""
    veteran(game)
    run = new_run(game)
    protect(run)
    step(game, 4)
    game.stack.push(_SheetState(game))


@scene("stave_hud", steps=3)
def stave_hud(game):
    """Bardagi á 1. hæð og Sunna á fjóra stafi: táknaröðin vinstra megin undir silfri."""
    run, _ = setup_fight_b1(game, oil=68)
    addon = run.addons.get("staves")
    for sid in HUD_STAVES:
        addon.take(sid)
        addon._taken_at[sid] = -1000.0      # löngu fengnir: engin innkoma í myndinni


@scene("stave_rosahringur_strip", steps=1,
       strip=dict(frames=6, every=7, rect=(292, 206, 80, 64), scale=4))
def stave_rosahringur_strip(game):
    """Rosahringur: draugur slær Sunnu í fyrsta sinn í bardaganum; lífið kemur strax aftur
    og ljóshringur brotnar utan um hana (6 rammar, 7 skref á milli)."""
    veteran(game)
    run = new_run(game)
    room = room_of(run, "combat", index=FIGHT_ROOM)
    director = begin_fight(game, run, room)
    addon = run.addons.get("staves")
    addon.take("rosahringur")
    addon._taken_at["rosahringur"] = -1000.0
    p = run.player
    enemy = add_enemy(run, "draugur", p.pos + RING_ENEMY_OFFSET, room=room, director=director)
    enemy.stun(5000)
    step(game, 2)
    p.iframes_ms = 0.0
    p.take_damage(1, source=enemy)
