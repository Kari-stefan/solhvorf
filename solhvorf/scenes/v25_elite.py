"""Senur V25 · Elite-afbrigði með reglu.

elite_sheet: öll níu afbrigðin hlið við hlið í Boss-sal 1. hæðar (Bossinn felldur, svo
    enginn bardagi hefst): efri röðin í lampaljósi, neðri röðin í myrkri (aðeins augu).
    Hver vera stendur kyrr („hold“) með `lit` sett eins og röðin segir.
elite_banner: Elite-herbergi 1. hæðar læsist: Móri og fylgdarmenn hans, borði reglunnar
    „Móri · draugarnir rísa uns hann fellur“.
elite_card: Elite-herbergi 3. hæðar með Gáttaþef (afbrigðið þvingað): innsogið og
    regluspjald nýju verunnar (vistun þar sem allt annað hefur sést).

Senurnar spawna afbrigðin með raunverulegu leiðinni (WaveDirector → spawn_enemy) nema
elite_sheet, sem býr klasana til beint úr ELITE_CLASSES.
"""

from pygame.math import Vector2

from .. import guide
from ..config import FIXED_DT, TILE
from . import scene
from .base import new_run, open_tile_center, protect, put_player, room_of, set_oil, step, veteran

SHEET_ORDER = ("mori", "eyvindur", "tilberamodir", "vatnanykur", "myvatnsskotta",
               "finngalkn", "leppaludi", "giljagaur", "gattathefur")
SHEET_SPACING = 24                  # px milli vera í röð
SHEET_PLAYER_DY = -76               # Sunna ofan við miðju salarins
SHEET_LIT_DY = -50                  # efri röðin (í lampaljósi)
SHEET_DARK_DY = 52                  # neðri röðin (utan ljóss, innan sjónlínu)
WAIT_STEPS = 240                    # mest þetta mörg skref eftir Elite


def _hold(enemy, lit):
    """Veran stendur kyrr og `lit` er sett eftir hvert skref (á eftir Enemy.update)."""
    def hold(dt, e=enemy, value=lit):
        e.lit = value
    enemy.fsm.add("hold", update=hold)
    enemy.fsm.set_state("hold")


@scene("elite_sheet", steps=20)
def elite_sheet(game):
    """Öll níu Elite-afbrigðin: upplýst (efri röð) og óupplýst (neðri röð, aðeins augu)."""
    from ..entities.enemies.v25_elites import ELITE_CLASSES
    veteran(game)
    run = new_run(game)
    protect(run, oil=100)
    run.ctx.bosses_defeated.append(run.ctx.biome.boss)      # salurinn er tómur
    hall = run.floor.boss_room
    c = Vector2(hall.center_px())
    put_player(run, open_tile_center(run, c + Vector2(0, SHEET_PLAYER_DY), hall))
    half = (len(SHEET_ORDER) - 1) / 2
    for dy, lit in ((SHEET_LIT_DY, True), (SHEET_DARK_DY, False)):
        for i, vid in enumerate(SHEET_ORDER):
            pos = c + Vector2((i - half) * SHEET_SPACING, dy)
            e = ELITE_CLASSES[vid](run, pos, biome_index=run.ctx.biome_index, elite=True)
            if hasattr(e, "escorts_out"):
                e.escorts_out = True                 # Móri: engir fylgdarmenn á blaðinu
            if hasattr(e, "send_left_ms"):
                e.send_left_ms = 1e9                 # Tilberamóðir sendir engan
            e.facing = 1
            _hold(e, lit)
            run.spawn_queue.append(e)
    run._flush_spawn_queue()
    step(game, 2)


def _elite_room_fight(game, biome, variant=None, oil=100):
    run = new_run(game, biome=biome)
    protect(run, oil=oil)
    if variant is not None:
        run.ctx.floor_elites = {biome: variant}
    room = room_of(run, "elite")
    put_player(run, open_tile_center(run, room.center_px(), room))
    return run, room


def _wait_elite(game, run):
    for _ in range(WAIT_STEPS):
        step(game)
        protect(run)
        elite = next((e for e in run.director.enemies if e.elite and e.alive), None)
        if elite is not None:
            return elite
    return None


@scene("elite_banner", steps=4)
def elite_banner(game):
    """Hurðirnar læsast í Elite-herbergi 1. hæðar: Móri, fylgdarmennirnir og borðinn."""
    veteran(game)
    run, room = _elite_room_fight(game, 1)
    _wait_elite(game, run)
    step(game, 6)


@scene("elite_card", steps=6)
def elite_card(game):
    """Gáttaþefur í Elite-herbergi 3. hæðar: innsogið og regluspjald hans."""
    from .v10_guide import _seen_all
    keep = tuple(sid for sid in guide.seen_ids() if sid.endswith("gattathefur"))
    _seen_all(game, keep=keep)
    run, room = _elite_room_fight(game, 3, variant="gattathefur")
    set_oil(run, 100)
    elite = _wait_elite(game, run)
    if elite is None:
        return
    for e in list(run.director.enemies):
        if not e.elite:
            e.alive = False                      # aðeins hann (svo spjaldið sé hans)
    run.director.pending = []
    run.director.waves = []
    p = run.player.pos
    gap = Vector2(elite.pos) - p
    if gap.length_squared() > 0:
        gap.scale_to_length(min(gap.length(), 3 * TILE + 10))
    elite.pos = Vector2(open_tile_center(run, p + gap, room))
    elite.prev_pos = Vector2(elite.pos)
    elite.cooldown_left_ms = 0.0
    for _ in range(round(1000 / (FIXED_DT * 1000))):
        step(game)
        protect(run)
        if elite.fsm.state == "sniff" and elite.fsm.time_ms > 300:
            break
