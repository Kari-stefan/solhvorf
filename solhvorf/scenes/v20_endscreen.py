"""Senur V20 (lokaskjár sem kennir og selur næsta run).

game_over_next       Game over eftir dauða á 2. hæð fyrir Draugi utan ljóssins: „RÁÐ ÖMMU“
                     (utan ljóss), „NÆST“ (Þú hefur efni á … og afrekið næst marki),
                     „Nýtt“ (afrek opnað og Lengst náð: 2. hæð), mynd Draugsins ×3 og
                     þrír hnappar; allt komið inn.
victory_next         Sigurskjárinn eftir 6000 ms með „NÆST“ og „Nýtt“ (Besti tími).
gameover_tip_shadow  Skuggabaldur drap Sunnu með tóman lampa: ráð 1 og mynd hans.
pause_confirm        „Hætta í runi?“ ofan á pásu eftir 40 s í runi (Nei í fókus).
rune_choice_guard    Rúnaval eftir Boss frá fyrsta ramma (ræma): fókusinn kviknar eftir
                     500 ms.

Senurnar nota raunverulegar leiðir leiksins (take_damage, run_ended, open_rune_choice);
föst seed og föst klukka, engin veggklukka.
"""

from pygame.math import Vector2

from ..config import RUNE_OFFERS
from . import scene
from .base import (_summary_ctx, add_enemy, fixed_clock, new_run, protect, set_oil, step,
                   tap, veteran)

FULL = (0, 0, 640, 360)
DEATH_MAX_STEPS = 200
NEXT_SILVER = 70                    # meta-silfur fyrir dauðann: Sokkar (30) á færi eftir
NEXT_DANCER = 63                    # Dansari 63 / 100 (framvinda í „NÆST“)
REVEALED_STEPS_GO = 260             # Game over: allt komið inn (3,4 s)
REVEALED_STEPS_VIC = 360            # sigur: allt komið inn (5,6 s)


def _fresh_player(game, silver=NEXT_SILVER):
    """Vistun leikmanns sem hefur spilað nokkur run: ábendingar séðar, afrekin ólæst
    nema þrjú, Dansari á 63 / 100 og silfur í baðstofunni."""
    veteran(game, achievements=False)
    fixed_clock(game)
    store = game.save_data["achievements"]
    for aid in ("daybreak", "untouched", "collector"):
        store[aid]["unlocked"] = True
        store[aid]["date"] = "2026-12-20T20:00:00"
    store["dancer"]["progress"] = NEXT_DANCER
    game.save_data["stats"]["highest_biome"] = 1
    game.meta.silver = silver


def _die(game, run, source):
    from ..states.game_over import GameOverState
    run.player.iframes_ms = 0.0
    run.player.take_damage(run.player.hp, source)
    for _ in range(DEATH_MAX_STEPS):
        step(game)
        if isinstance(game.stack.top, GameOverState):
            break
    game.fx.clear()


@scene("game_over_next", steps=REVEALED_STEPS_GO)
def game_over_next(game):
    """Game over: ráð (Draugur utan ljóssins), „NÆST“, „Nýtt“ og mynd banamannsins."""
    _fresh_player(game)
    run = new_run(game, biome=2)
    run.take_rune("sol")
    _summary_ctx(run, kills=23, time_s=402.0, rooms=5, silver=48, damage=1260)
    game.achievements.unlock("first_light")         # opnaðist í runinu
    game.events.flush()
    draugur = add_enemy(run, "draugur", run.player.pos + Vector2(28, 0))
    draugur.lit = False                              # utan ljóssins þegar höggið kom
    _die(game, run, draugur)


@scene("victory_next", steps=REVEALED_STEPS_VIC)
def victory_next(game):
    """Sigur eftir 6000 ms: „NÆST“ og „Nýtt“ (Besti tími), engin „RÁÐ ÖMMU“."""
    _fresh_player(game, silver=40)
    game.save_data["stats"]["highest_biome"] = 3
    game.save_data["stats"]["best_time_s"] = 1720.0
    run = new_run(game, biome=3)
    for rid in ("sol", "kaun", "iss"):
        run.take_rune(rid)
    _summary_ctx(run, kills=118, time_s=1544.2, rooms=19, silver=164, damage=7420)
    run.ctx.bosses_defeated.extend(["natttroll", "jolakottur", "gryla"])
    run._finish_run_victory()
    game.fx.clear()


@scene("gameover_tip_shadow", steps=REVEALED_STEPS_GO)
def gameover_tip_shadow(game):
    """Skuggabaldur drap Sunnu með tóman lampa: ráð 1 („verður ekki drepinn“)."""
    _fresh_player(game, silver=0)
    run = new_run(game, biome=1)
    _summary_ctx(run, kills=6, time_s=188.0, rooms=1, silver=12, damage=310)
    set_oil(run, 0)
    shadow = add_enemy(run, "skuggabaldur", run.player.pos + Vector2(24, 0))
    _die(game, run, shadow)


@scene("pause_confirm", steps=3)
def pause_confirm(game):
    """„Hætta í runi?“ ofan á pásu eftir 40 s í runi með 25 silfur (12 leggst inn)."""
    from ..states.confirm import ask_end_run
    veteran(game)
    run = new_run(game)
    protect(run)
    step(game, 10)
    run.ctx.time_s = 40.0
    run.ctx.silver = 25
    tap(game, "escape")
    pause = game.stack.top
    ask_end_run(game, run, pause._abandon)


@scene("rune_choice_guard", steps=1, strip=dict(frames=8, every=6, rect=FULL, scale=1))
def rune_choice_guard(game):
    """Rúnaval eftir Boss: fyrstu 500 ms er enginn fókus; svo lyftist miðjuspjaldið ekki,
    heldur það fyrsta (fókus 0) og bjarminn kviknar."""
    veteran(game)
    run = new_run(game)
    protect(run)
    step(game, 20)
    run.open_rune_choice(RUNE_OFFERS["boss"], source="boss", can_skip=False)
