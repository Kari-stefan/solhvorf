"""Senur V19 (valmyndir og stillingar).

settings_tab_leikur      Stillingar úr aðalvalmynd, flipinn „Leikur“ (E): línurnar fjórar og
                         „Eyða vistun“ neðst; fókus á Ábendingum.
settings_tab_adgengi     Flipinn „Aðgengi“: Skjáleiftur 60 %, Skýrari viðvaranir á (fókus,
                         forskoðun með rauðum hring í skýrari stílnum).
settings_tab_leidarvisir Flipinn „Leiðarvísir“ hjá leikmanni sem hefur séð öll regluspjöldin
                         (fyrstu níu línurnar).
settings_reset_confirm   „Eyða vistun“ opnað og Enter haldið í 1 s: stikan hálffull.
stats_close              Tölfræði (raunhæfar tölur, 20 runs) með músina yfir „Loka“.

Senan `settings` (fyrsti flipi, base.py) breytist aðeins um flipastikuna og „Loka“.
"""

import pygame

from . import scene
from .base import _key_event, _menu, fill_stats, step, tap, veteran

SETTLE = 10
RESET_HOLD_STEPS = 59           # + 1 skref í uppsetningu: 1000 ms af 2000, hálffull


def _settings(game, tabs=0):
    """Stillingar opnaðar úr aðalvalmyndinni og E ýtt `tabs` sinnum."""
    menu = _menu(game)
    step(game, SETTLE)
    menu._settings()
    for _ in range(tabs):
        tap(game, "e")
    return game.stack.top


@scene("settings_tab_leikur", steps=3)
def settings_tab_leikur(game):
    """Flipinn „Leikur“ úr aðalvalmynd (með „Eyða vistun“)."""
    _settings(game, tabs=1)


@scene("settings_tab_adgengi", steps=3)
def settings_tab_adgengi(game):
    """Flipinn „Aðgengi“: Skjáleiftur 60 % og Skýrari viðvaranir á, fókus á þeim."""
    game.settings["flash"] = 0.6
    game.settings["clear_warnings"] = True
    game.apply_settings()
    top = _settings(game, tabs=2)
    while top.keys[top.focus] != "clear_warnings":
        tap(game, "s")


@scene("settings_tab_leidarvisir", steps=3)
def settings_tab_leidarvisir(game):
    """Flipinn „Leiðarvísir“ hjá reyndum leikmanni (öll spjöld séð)."""
    veteran(game, achievements=False)
    _settings(game, tabs=3)


@scene("settings_reset_confirm", steps=RESET_HOLD_STEPS)
def settings_reset_confirm(game):
    """Spjaldið „Eyða allri vistun?“ með Enter haldið hálfa leið."""
    top = _settings(game, tabs=1)
    while top.keys[top.focus] != "reset_save":
        tap(game, "s")
    tap(game, "return")
    # Nýtt Enter (KEYDOWN í skrefi, svo spjaldið sjái ýtinguna), haldið í senuskrefunum.
    step(game, 1, [_key_event(pygame.KEYDOWN, "return")])


@scene("stats_close", steps=3)
def stats_close(game):
    """Tölfræði með músina yfir „Loka“ (rammi í fókus)."""
    from ..states.stats import StatsState
    from ..ui.widgets import list_close_rect
    _menu(game)
    fill_stats(game)
    step(game, 5)
    game.stack.push(StatsState(game))
    pos = list_close_rect().center
    step(game, 1, [pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0),
                                      buttons=(0, 0, 0))])

