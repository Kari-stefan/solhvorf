"""Senur P10: viðbrögð HUD og skjááhrif (áfangi 2).

hud_strip       Sunna missir heilt hjarta og notar sérárás: hjartað blikkar og brotnar,
                lýsisstikan skilur eftir draug (8 rammar, 3 skref á milli; efra vinstra
                horn skjásins í raunstærð).
hud_gain_strip  tunna opnuð og silfur tekið: glampi á lýsisstiku, silfur telur upp og
                „+n“ svífur upp (sama svæði).
bossbar_strip   Boss-stikan fyllist frá vinstri í innkomu, fær svo högg sem fer yfir
                þröskuld: draugur eltir og strikið blikkar (ræman í raunstærð).
hurt_fx         Sunna slegin frá vinstri: rauður roði á vinstri jaðri.
lowhp_fx        Sunna á eitt líf: hjartsláttur á jaðri skjásins (í slagi).
minimap_icons   öll herbergi hæðarinnar hafa sést: tákn sérherbergja á kortinu og
                stóra kortið í pásu.

Ræmurnar nota scale=2 (1 skjápixill á pixil), svo rect í heimshnitum × 2 er skjásvæðið.

Stefnuroðinn og hjartslátturinn koma úr raunverulegu leiðinni í RunState
(`_on_player_hit` → `PostFX.hurt_from(_hurt_direction())`, `hp_changed` → `set_low_hp`).
"""

from pygame.math import Vector2

from . import scene
from .base import (add_enemy, aim, barrels_in, boss_hall, new_run, open_tile_center,
                   place, press_mouse, protect, put_player, room_of, set_oil, step, tap,
                   veteran)

# Svæði ræmanna í heimshnitum (640 × 360); scale=2 gefur skjápixla óbreytta.
HUD_CORNER_RECT = (0, 0, 160, 72)       # skjár (0, 0)–(320, 144): hjörtu, lýsi, silfur
BOSS_BAR_RECT = (196, 312, 248, 36)     # skjár (392, 624)–(888, 696): nafn og stika
STRIP_SCALE = 2
HURT_DAMAGE = 2                         # heilt hjarta (enginn óvinur gerir meira)
LOWHP_DAMAGE = 5                        # 6 → 1 líf
GAIN_OIL = 40                           # lýsi áður en tunnan er opnuð
GAIN_SILVER = 7
BOSS_HIT_STEP = 34                      # skref (frá upphafi ræmunnar) þegar höggið kemur
BOSS_HIT = 400                          # 900 → 500: fer yfir þröskuldinn 540
LEFT_OFFSET = Vector2(-18, 0)           # óvinurinn vinstra megin við Sunnu
SETTLE_STEPS = 45                       # > 600 ms: hreyfingar uppsetningar búnar
LOWHP_STEPS = 64                        # ~67 ms inn í aðra lotu: rétt eftir fyrsta slag


def _after(game, at_step, fn):
    """fn() kallað rétt fyrir skref númer at_step héðan í frá (ræmur senunnar)."""
    orig = game.step_frame
    count = [0]

    def wrapped(frame_dt, events):
        count[0] += 1
        if count[0] == at_step:
            fn()
        return orig(frame_dt, events)

    game.step_frame = wrapped


def _hurt(run, amount, source=None):
    """Raunverulega leiðin (take_damage): i-frames af, höggið, svo ósæranleg aftur."""
    p = run.player
    p.iframes_ms = 0.0
    p.take_damage(amount, source)
    protect(run)


def _start(game, oil=None):
    veteran(game)
    run = new_run(game)
    protect(run, oil=oil)
    step(game, SETTLE_STEPS)
    return run


@scene("hud_strip", steps=1, strip=dict(frames=8, every=3, rect=HUD_CORNER_RECT,
                                         scale=STRIP_SCALE))
def hud_strip(game):
    """Sunna missir heilt hjarta og notar sérárás (RMB, 8 lýsi) á sama augnabliki."""
    run = _start(game, oil=80)
    aim(game, run, run.player.pos + Vector2(60, 0))
    step(game, 1)
    _hurt(run, HURT_DAMAGE)
    press_mouse(game, 3, game.input.mouse_pos)


@scene("hud_gain_strip", steps=1, strip=dict(frames=8, every=4, rect=HUD_CORNER_RECT,
                                              scale=STRIP_SCALE))
def hud_gain_strip(game):
    """Tunna opnuð (+30 lýsi) og silfur tekið (+7) í sama skrefi."""
    veteran(game)
    run = new_run(game)
    room = next(r for r in run.floor.rooms if r.type == "combat" and barrels_in(run, r))
    room.state = "cleared"                  # enginn bardagi
    protect(run, oil=GAIN_OIL)
    barrel = barrels_in(run, room)[0]
    put_player(run, open_tile_center(run, barrel.pos + Vector2(0, 14), room))
    step(game, SETTLE_STEPS)                # draugur lækkunarinnar í 40 er horfinn
    barrel.interact(run.player)
    run.spawn_pickup("silver", run.player.pos, GAIN_SILVER)


@scene("bossbar_strip", steps=1, strip=dict(frames=8, every=9, rect=BOSS_BAR_RECT,
                                             scale=STRIP_SCALE))
def bossbar_strip(game):
    """Nátttröllið: stikan fyllist frá vinstri eftir boss_started; svo högg (900 → 500)
    yfir þröskuldinn 540: draugur, blikk á stikunni og strikinu."""
    run, boss = boss_hall(game)

    def hit():
        boss.take_damage(BOSS_HIT)
    _after(game, BOSS_HIT_STEP, hit)


@scene("hurt_fx", steps=4)
def hurt_fx(game):
    """Draugur slær Sunnu frá vinstri: rauður roði á vinstri jaðri (og leiftrið)."""
    run = _start(game)
    room = room_of(run, "start")
    enemy = add_enemy(run, "draugur", run.player.pos + LEFT_OFFSET, room=room)
    place(enemy, run.player.pos + LEFT_OFFSET)
    enemy.stun(1e9)
    step(game, 1)
    _hurt(run, 1, source=enemy)


@scene("lowhp_fx", steps=LOWHP_STEPS)
def lowhp_fx(game):
    """Sunna á eitt líf eftir (hálft hjarta): jaðarinn púlsar dauft rautt."""
    run = _start(game)
    _hurt(run, LOWHP_DAMAGE)


@scene("minimap_icons", steps=3)
def minimap_icons(game):
    """Öll herbergi hæðarinnar hafa sést (gólfið líka): tákn kistu, rúnar, búðar,
    Elite og Boss á litla kortinu, og stóra kortið í pásu."""
    run = _start(game)
    floor = run.floor
    current = floor.room_at(run.player.pos)
    for room in floor.rooms:
        if room is not current:
            room.state = "cleared"
        floor.seen.update(room.interior_tiles())
    set_oil(run, 100)
    step(game, 30)
    tap(game, "escape")
