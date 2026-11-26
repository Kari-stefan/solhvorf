"""Senur P25: skjáirnir sem eftir voru (achievements, tölfræði, stillingar og spjöldin
tvö í baðstofunni).

ach_full        16 spjöld: 9 opin (eitt opnað í dag og glitrar), 4 með framvindu, 3 læst.
ach_empty       ný vistun: ekkert opið.
stats_full      raunhæf tölfræði og 20 runs, run-sagan skrunuð um þrjár línur.
stats_empty     ný vistun.
settings_strip  fókus færður niður listann: 4 rammar þar sem forskoðunin breytist
                (Heild → Hljóð af → Damage numbers → Screen shake), hálf stærð.
amma_strip      spjald Ömmu opið og ein flík keypt í fyrsta skrefi: 6 rammar, 6 skref á milli.
amma_full       öll level keypt.
chest_full      Atgeir og Slöngva opin (Atgeir valinn), Sax til sölu, Galdrastafur læstur.
chest_all       öll vopn opin, Galdrastafur valinn.
"""

import pygame
from pygame.math import Vector2

from ..config import GARMENTS, WEAPONS
from . import scene
from .base import _hub, _key_event, _menu, fill_stats, step, tap

FULL_SCREEN = (0, 0, 640, 360)      # heimshnit: allur skjárinn
HALF = 1                            # scale=1: ræman í hálfri stærð skjásins
SETTLE_STEPS = 5

ACH_OPEN = {"first_light": "2026-12-02T20:11:00", "daybreak": "2026-12-04T21:40:00",
            "solstice": "2026-12-19T23:02:00", "untouched": "2026-12-06T19:15:00",
            "last_drop": "2026-12-09T22:47:00", "before_dawn": "2026-12-19T23:02:00",
            "collector": "2026-12-14T18:30:00", "in_the_dark": "2026-12-11T20:05:00",
            "perseverance": "2026-12-21T16:20:00"}         # sami dagur og FIXED_NOW: glitrar
ACH_PROGRESS = {"thief_caught": 4, "rune_master": 3, "knitting": 9, "dancer": 63, "master": 0}

SETTINGS_PRESS_AT = ((1, 3, 5), (1, 3, 5), (1, 3))   # 's' niðri í þessum skrefum innan hvers bils
                                                    # (upp í næsta): fókus 0 → 3 → 6 → 8
SETTINGS_EVERY = 12


def _press_schedule(game, schedule):
    """schedule: {skref: lykill}. Lykli ýtt niður í því skrefi og sleppt í því næsta
    (skref talin frá því að fallið er kallað)."""
    orig = game.step_frame
    count = [0]
    ups = {}

    def wrapped(frame_dt, events):
        count[0] += 1
        events = list(events)
        n = count[0]
        if n in schedule:
            events.append(_key_event(pygame.KEYDOWN, schedule[n]))
            ups[n + 1] = schedule[n]
        if n in ups:
            events.append(_key_event(pygame.KEYUP, ups.pop(n)))
        return orig(frame_dt, events)

    game.step_frame = wrapped


# ── Achievements ─────────────────────────────────
def _ach(game, opened=None, progress=None):
    from ..states.achievements import AchievementsState
    _menu(game)
    a = game.save_data["achievements"]
    for aid, date in (opened or {}).items():
        a[aid].update(unlocked=True, date=date)
    for aid, n in (progress or {}).items():
        a[aid]["progress"] = n
    step(game, SETTLE_STEPS)
    game.stack.push(AchievementsState(game))


@scene("ach_full", steps=40)
def ach_full(game):
    """9 opin (eitt í dag), 4 með framvindu og 3 læst."""
    _ach(game, ACH_OPEN, ACH_PROGRESS)


@scene("ach_empty", steps=40)
def ach_empty(game):
    """Ný vistun: öll læst."""
    _ach(game)


# ── Tölfræði ─────────────────────────────────────
@scene("stats_full", steps=20)
def stats_full(game):
    """Raunhæf tölfræði og 20 runs; skrunað um þrjár línur."""
    from ..states.stats import StatsState
    _menu(game)
    fill_stats(game)
    step(game, SETTLE_STEPS)
    game.stack.push(StatsState(game))
    step(game, 2)
    for _ in range(3):
        tap(game, "s")


@scene("stats_empty", steps=20)
def stats_empty(game):
    """Ný vistun: engar tölur og engin run."""
    from ..states.stats import StatsState
    _menu(game)
    step(game, SETTLE_STEPS)
    game.stack.push(StatsState(game))


# ── Stillingar ───────────────────────────────────
@scene("settings_strip", steps=2, strip=dict(frames=4, every=SETTINGS_EVERY, rect=FULL_SCREEN,
                                             scale=HALF))
def settings_strip(game):
    """Fókus færður niður listann: þrjár línur á milli ramma."""
    menu = _menu(game)
    step(game, 10)
    menu._settings()
    step(game, 2)
    # Fyrsti rammi eftir 2 skref (fókus á Heild); svo 's' á milli ramma.
    sched = {}
    for f, presses in enumerate(SETTINGS_PRESS_AT):
        base = 2 + f * SETTINGS_EVERY
        for k in presses:
            sched[base + k] = "s"
    _press_schedule(game, sched)


# ── Baðstofan: Amma ──────────────────────────────
def _amma(game, silver, garments):
    hub = _hub(game, silver=silver)
    game.save_data["meta"]["garments"].update(garments)
    hub.player.pos = hub.amma.pos + Vector2(16, 8)
    hub.player.prev_pos = Vector2(hub.player.pos)
    step(game, 2)
    tap(game, "e")
    return hub


@scene("amma_strip", steps=1, strip=dict(frames=6, every=6, rect=FULL_SCREEN, scale=HALF))
def amma_strip(game):
    """Spjaldið opið, Vettlingar keyptir (Enter) í fyrsta skrefi: garnið rennur í línuna."""
    _amma(game, 300, dict(vettlingar=1, hufa=2, skor=0, sokkar=1, trefill=0, peysa=0))
    step(game, 30)
    _press_schedule(game, {1: "return"})


@scene("amma_full", steps=40)
def amma_full(game):
    """Öll level keypt: „Fullt“ í hverri línu."""
    full = {gid: len(cfg["costs"]) for gid, cfg in GARMENTS.items()}
    _amma(game, 85, full)
    tap(game, "s")


# ── Baðstofan: vopnakistan ───────────────────────
def _chest(game, silver, unlocked, selected, bosses):
    hub = _hub(game, silver=silver)
    meta = game.save_data["meta"]
    meta["weapons_unlocked"] = list(unlocked)
    meta["selected_weapon"] = selected
    meta["bosses_defeated"].update(bosses)
    hub.player.pos = hub.chest.pos + Vector2(-16, 8)
    hub.player.prev_pos = Vector2(hub.player.pos)
    step(game, 2)
    tap(game, "e")
    return hub


@scene("chest_full", steps=40)
def chest_full(game):
    """Atgeir valinn, Sax til sölu (nóg silfur), Slöngva opin, Galdrastafur læstur."""
    _chest(game, 210, ("atgeir", "slongva"), "atgeir",
           dict(natttroll=2, jolakottur=0, gryla=0))
    tap(game, "s")
    tap(game, "s")


@scene("chest_all", steps=40)
def chest_all(game):
    """Öll vopn opin, Galdrastafur valinn; fókus á Sax."""
    _chest(game, 40, tuple(WEAPONS), "stafur", dict(natttroll=3, jolakottur=2, gryla=1))
    tap(game, "s")
