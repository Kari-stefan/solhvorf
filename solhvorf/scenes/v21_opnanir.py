"""Senur V21 · Opnanir: afrekaskjárinn (31 spjald, skrun, línan „Opnar“) og lokaskjáir
með opnunum runsins. Hlið á efni eru á (meta.unlocks.install), eins og nýr leikmaður
sér leikinn; vistun í minni og föst klukka.

v21_ach_top            efstu fjórar raðirnar: opnað, bíður og læst með „Opnar: …“.
v21_ach_bottom         skrunað neðst (scroll 4): nýju afrekin 17–31.
v21_unlock_gameover    Game over eftir fyrsta run nýrrar vistunar: tvær opnanir tilkynntar.
v21_unlock_victory     sigurskjár þar sem tvær opnanir eru tilkynntar.
"""

from pygame.math import Vector2

from . import scene
from .base import _menu, _summary_ctx, add_enemy, fixed_clock, new_run, step, tap, veteran

DATE = "2026-12-21T16:42:10"
SCROLL_STEPS = 6
ANNOUNCED = ("first_light", "daybreak", "first_night", "draugar10")   # opnuð og tilkynnt
WAITING = ("weather",)                                                # opið, ekki tilkynnt
PROGRESS = {"runs_started": 2, "kills_by_enemy": {"draugur": 7}, "flares": 4,
            "total_silver": 180, "iframe_dodges": 9, "hearts_lost": 22, "braziers_lit": 12,
            "highest_biome": 2}


def _gated(game):
    from ..meta.unlocks import install
    fixed_clock(game)
    return install(game, gating=True)


def _open(game, aids):
    a = game.save_data["achievements"]
    for aid in aids:
        a[aid].update(unlocked=True, date=DATE)


def _ach_state(game):
    from ..meta import unlocks as U
    from ..states.achievements import AchievementsState
    _menu(game)
    um = _gated(game)
    stats = game.save_data["stats"]
    for key, value in PROGRESS.items():
        stats[key] = dict(value) if isinstance(value, dict) else value
    _open(game, ANNOUNCED + WAITING)
    meta = game.save_data["meta"]
    for aid in ANNOUNCED:
        for kind, ident in U.items_of(aid):
            meta["unlocks"].append(U.key_of(kind, ident))
    um.collect()                                    # weather: bíður næsta runs
    step(game, 5)
    state = AchievementsState(game)
    game.stack.push(state)
    return state


@scene("v21_ach_top", steps=40)
def v21_ach_top(game):
    """Efstu raðirnar fjórar: opnað, bíður og læst með „Opnar: …“."""
    _ach_state(game)


@scene("v21_ach_bottom", steps=30)
def v21_ach_bottom(game):
    """Skrunað neðst (scroll í hámarki): nýju afrekin og teljarinn „n / 31“."""
    _ach_state(game)
    step(game, 2)
    for _ in range(SCROLL_STEPS):
        tap(game, "s")


@scene("v21_unlock_gameover", steps=240)
def v21_unlock_gameover(game):
    """Game over eftir fyrsta run nýrrar vistunar: Útburður og Ginfaxi tilkynnt."""
    from ..states.game_over import GameOverState
    veteran(game, achievements=False)
    _gated(game)
    game.save_data["stats"]["kills_by_enemy"] = {"draugur": 12}
    run = new_run(game, biome=1)
    _summary_ctx(run, kills=23, time_s=412.3, rooms=3, silver=41, damage=980)
    draugur = add_enemy(run, "draugur", run.player.pos + Vector2(26, 0))
    run.player.iframes_ms = 0.0
    run.player.take_damage(run.player.hp, draugur)
    for _ in range(200):
        step(game)
        if isinstance(game.stack.top, GameOverState):
            break
    game.fx.clear()


@scene("v21_unlock_victory", steps=600)
def v21_unlock_victory(game):
    """Sigurskjár: Vegvísir og bragirnir þrír tilkynntir í lok runsins."""
    from ..meta import unlocks as U
    veteran(game, achievements=False)
    _gated(game)
    stats = game.save_data["stats"]
    stats["runs_started"] = 3                       # Veðrabrigði opnast í lok runsins
    _open(game, ("first_night",))                   # þegar tilkynnt í fyrra runi
    game.save_data["meta"]["unlocks"].append(U.key_of("enemy", "utburdur"))
    run = new_run(game, biome=3)
    _summary_ctx(run, kills=118, time_s=1544.2, rooms=19, silver=164, damage=7420)
    run.ctx.bosses_defeated.extend(["natttroll", "jolakottur", "gryla"])
    run._finish_run_victory()
    game.fx.clear()
