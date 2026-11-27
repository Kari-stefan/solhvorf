"""Senur V10 (leiðsögn og svörun).

guide_shadow: Skuggabaldur er kominn (lampinn tómur): ★-spjaldið „Skuggabaldur“ undir
borðanum, tómur lýsismælirinn púlsar og næsta tunna blikkar á kortinu.

guide_first_fight: fyrsti bardagi með nýrri vistun: hurðirnar læsast, „LMB: árás“ tekur
strax við á dökkum grunni og regluspjald fyrstu verunnar í ljósi birtist.

guide_boss_jolakottur: salur Jólakattarins eftir innkomuna, Bossinn ósigraður:
Boss-spjaldið „Jólakötturinn“.

feedback_blocked (ræma): Sunna slær Skuggabaldur; grár neisti og „Ósæranlegur“ svífur upp.
"""

from pygame.math import Vector2

from .. import guide
from ..config import LAMP, VIEW
from . import scene
from .base import (FIGHT_ROOM_B1, aim, fixed_clock, new_run, open_tile_center, press_mouse,
                   protect, put_player, room_of, set_oil, step, veteran)

CARD_STEPS = 30                     # spjaldið hefur runnið inn (180 ms) og sést að fullu
SHADOW_NEAR = Vector2(16, 0)        # Skuggabaldur við hlið Sunnu (innan lampaljóssins)
STRIP_RECT = (VIEW[0] // 2 - 56, VIEW[1] // 2 - 54, 112, 72)    # Sunna í miðri mynd


def _seen_all(game, keep=()):
    """Allar ábendingar og spjöld séð nema `keep` (Bossar ósigraðir í vistuninni)."""
    fixed_clock(game)
    meta = game.meta
    for sid in guide.seen_ids():
        if sid not in keep and not meta.hint_seen(sid):
            meta.mark_hint_seen(sid)
    for entry in game.save_data["achievements"].values():
        entry["unlocked"] = True


def _summon_shadow(game, run):
    set_oil(run, 0)
    run._shadow_ms = LAMP["shadow_delay_ms"] - 1.0
    step(game, 2)
    shadow = run.shadow
    shadow.pos = run.player.pos + SHADOW_NEAR
    shadow.prev_pos = Vector2(shadow.pos)
    return shadow


@scene("guide_shadow", steps=CARD_STEPS)
def guide_shadow(game):
    """Skuggabaldur kominn: ★-spjaldið, mælirinn púlsar, tunnan blikkar á kortinu."""
    veteran(game)
    run = new_run(game)
    protect(run)
    room = room_of(run, "combat", index=FIGHT_ROOM_B1)
    room.state = "cleared"
    put_player(run, open_tile_center(run, room.center_px(), room))
    _summon_shadow(game, run)
    run.shadow.pos = run.player.pos + Vector2(-70, -30)
    run.shadow.prev_pos = Vector2(run.shadow.pos)


@scene("guide_first_fight", steps=6)
def guide_first_fight(game):
    """Ný vistun, fyrsti bardagi: „LMB: árás“ á grunni og regluspjald verunnar."""
    fixed_clock(game)
    run = new_run(game)
    protect(run)
    room = room_of(run, "combat", index=FIGHT_ROOM_B1)
    put_player(run, open_tile_center(run, room.center_px(), room))
    for _ in range(240):
        protect(run)
        step(game)
        if run.guide.card.card_id is not None and run.guide.card.current.age_ms > 300:
            break


@scene("guide_boss_jolakottur", steps=CARD_STEPS)
def guide_boss_jolakottur(game):
    """Salur Jólakattarins, innkoman búin, Bossinn ósigraður: Boss-spjaldið."""
    _seen_all(game)
    run = new_run(game, biome=2, weapon="sax")
    protect(run)
    run.ctx.bosses_defeated.append("natttroll")
    run._debug_boss()
    step(game, 2)
    for b in run.hall_braziers()[:2]:
        b.ignite()
    run.boss.skip_intro()
    step(game, 1)
    protect(run)


@scene("feedback_blocked", steps=1,
       strip=dict(frames=8, every=4, rect=STRIP_RECT, scale=3))
def feedback_blocked(game):
    """Sunna slær Skuggabaldur: grár neisti og „Ósæranlegur“ (ræma)."""
    veteran(game)
    run = new_run(game)
    protect(run)
    room = room_of(run, "combat", index=FIGHT_ROOM_B1)
    room.state = "cleared"
    put_player(run, open_tile_center(run, room.center_px(), room))
    p = run.player.pos                      # myndavélin læst svo Sunna sé í miðri ræmunni
    run.camera.lock((p.x - VIEW[0] / 2, p.y - VIEW[1] / 2, VIEW[0], VIEW[1]))
    run.camera.follow(p)
    run.camera.snap()
    shadow = _summon_shadow(game, run)
    run.guide.card.clear()                  # ★-spjöldin sjást í guide_shadow
    step(game, 1)
    shadow.pos = run.player.pos + SHADOW_NEAR
    shadow.prev_pos = Vector2(shadow.pos)
    aim(game, run, shadow.pos)
    press_mouse(game, 1, game.input.mouse_pos)
