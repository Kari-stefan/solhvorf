"""V42 · Verur fá teiknaða ramma: senur rammanna (prófunarherbergið, fast seed).

v42_probe_utilegumadur_strip: Útilegumaður gengur (sýnistaða), miðar (windup) og kastar
    (attack, fyrstu 140 ms hvíldar), svo kyrr. Ræman sýnir veruna eina, ×4.
v42_b1_frames_strip, v42_b23_frames_strip, v42_v3_frames_strip: grunnur, _w1, _tele og
    _atk veranna (rammar ræmunnar), hlið við hlið í sömu lýsingu.
v42_rim_b2: ljósa brúnin: Nykur, Skotta og Skuggabaldur á dökku gólfi 2. hæðar í
    lampaljósi (Nykur vinstra megin við Sunnu, Skotta hægra megin, Skuggabaldur ofan við).
"""

import math

from pygame.math import Vector2

from . import scene
from .base import TEST_CENTER, add_enemy, new_run, place, protect, veteran

PROBE_AT = Vector2(-40, 0)              # Útilegumaðurinn miðað við Sunnu
PROBE_RECT = (TEST_CENTER[0] - 40 - 24, TEST_CENTER[1] - 18, 48, 28)
PROBE_WALK_MS = 700.0                   # gengur fyrstu 700 ms, svo aðdragandi og kast
PROBE_WALK_PERIOD_MS = 700.0
PROBE_WALK_SPEED = 32
RIM_RECT = (TEST_CENTER[0] - 80, TEST_CENTER[1] - 56, 160, 76)


def _test_run(game, biome=1):
    veteran(game)
    run = new_run(game, biome=biome, test_room=True)
    protect(run, oil=100)
    return run


def _hold(enemy):
    """Kyrr staða (aðeins teikning): FSM gerir ekkert."""
    enemy.fsm.add("hold", update=lambda dt: None)
    enemy.chase_state = "hold"
    enemy.fsm.set_state("hold")


def _probe(enemy):
    """Gengur fram og aftur í PROBE_WALK_MS, fer svo í windup (raunverulegi aðdragandinn,
    árásin og hvíldin); eftir hvíldina stendur hún kyrr (hold)."""
    enemy.fsm.add("hold", update=lambda dt: None)
    enemy.chase_state = "hold"

    def update(dt):
        t = enemy.fsm.time_ms
        if t >= PROBE_WALK_MS:
            enemy.fsm.set_state("windup")
            return
        d = 1 if math.sin(2 * math.pi * t / PROBE_WALK_PERIOD_MS) >= 0 else -1
        enemy.move_dir(Vector2(d, 0), dt, PROBE_WALK_SPEED)

    enemy.fsm.add("probe", update=update)
    enemy.fsm.set_state("probe")


@scene("v42_probe_utilegumadur_strip", steps=1,
       strip=dict(frames=28, every=4, rect=PROBE_RECT, scale=4))
def v42_probe_utilegumadur_strip(game):
    """Útilegumaður: gengur (grunngrid og utilegumadur_w1 til skiptis eftir vegalengd),
    miðar (utilegumadur_tele), kastar (utilegumadur_atk) og stendur svo kyrr."""
    run = _test_run(game)
    p = run.player.pos
    ut = add_enemy(run, "utilegumadur", p + PROBE_AT)
    place(ut, p + PROBE_AT)
    ut.cooldown_left_ms = 0.0
    _probe(ut)


# ── Öll grid veranna hlið við hlið (grunnur, _w1, _tele, _atk), í sömu lýsingu ──
FRAME_SUFFIXES = ("", "_w1", "_tele", "_atk")
FRAME_EVERY = 9                         # skref milli ramma í ræmunum
FRAME_MS = 150.0                        # = FRAME_EVERY skref á 60 Hz
FULL_LIGHT_MULT = 3.0                   # lampinn lýsir allar verurnar jafnt
HOLD_ANIM_MS = 1000.0                   # eftir spawn; leiktíminn stendur svo kyrr
ROW_GAP_PX = 32
ROW_DY = -40                            # röðin miðað við Sunnu
B1_KINDS = ("utilegumadur", "draugur", "tilberi", "utburdur", "haugbui", "skuggabaldur",
            "sending")


def _row_rect(n):
    w = n * ROW_GAP_PX
    return (TEST_CENTER[0] - w // 2, TEST_CENTER[1] + ROW_DY - 30, w, 44)


def _hold_frames(enemy, names, lit=True):
    """Veran stendur kyrr (FSM og leiktími stöðvuð, aðeins teikning), snýr til hægri og
    sýnir gridin `names` eitt af öðru, FRAME_MS hvert."""
    clock = {"ms": 0.0}
    enemy.anim_ms = HOLD_ANIM_MS
    enemy.facing = 1

    def update(dt):
        clock["ms"] += dt * 1000.0
        enemy.lit = lit
        enemy.prev_pos = Vector2(enemy.pos)

    def frame_name():
        return names[min(len(names) - 1, int(clock["ms"] // FRAME_MS))]

    enemy.update = update
    enemy.frame_name = frame_name


ELITE_ONLY = ("leppaludi", "tilberamodir", "gattathefur")    # aðeins til sem Elite
B23_ROWS = (("nykur", "skoffin", "skotta", "thorgeirsboli", "stufur"),
            ("hurdaskellir", "ketkrokur", "gluggagaegir", "kertasnikir", "leppaludi"))
V3_KINDS = ("afturganga", "hverafugl", "svipur", "skeljaskrimsli", "bjugnakraekir",
            "skyrgamur", "tilberamodir", "gattathefur")
WIDE_GAP_PX = 40                        # Þorgeirsboli er 32 px breiður
ROW_STEP_PX = 36                        # bil milli raða (efri röðin ofar)


def _visible(enemy):
    """Veran sést (ekki í gröf, kafi eða horfin, ekki uppi í rjáfri) og FSM gerir ekkert."""
    enemy.fsm.add("hold", update=lambda dt: None)
    enemy.chase_state = "hold"
    enemy.fsm.set_state("hold")
    if hasattr(enemy, "grave_ms"):
        enemy.grave_ms = None
    for attr in ("under", "gone"):
        if getattr(enemy, attr, False):
            setattr(enemy, attr, False)


def _frames_rows(game, rows, gap=ROW_GAP_PX):
    run = _test_run(game)
    run.player.lantern.light_mult = FULL_LIGHT_MULT
    p = run.player.pos
    for r, kinds in enumerate(rows):
        n = len(kinds)
        dy = ROW_DY - (len(rows) - 1 - r) * ROW_STEP_PX
        for i, kind in enumerate(kinds):
            at = p + Vector2((i - (n - 1) / 2.0) * gap, dy)
            e = add_enemy(run, kind, at, elite=kind in ELITE_ONLY)
            place(e, at)
            _visible(e)
            _hold_frames(e, tuple(kind + s for s in FRAME_SUFFIXES))
    return run


def _rows_rect(rows, gap=ROW_GAP_PX):
    w = max(len(k) for k in rows) * gap
    h = 44 + (len(rows) - 1) * ROW_STEP_PX
    return (TEST_CENTER[0] - w // 2, TEST_CENTER[1] + ROW_DY - 30 - (len(rows) - 1) * ROW_STEP_PX,
            w, h)


@scene("v42_b1_frames_strip", steps=1,
       strip=dict(frames=len(FRAME_SUFFIXES), every=FRAME_EVERY, rect=_row_rect(len(B1_KINDS)),
                  scale=4))
def v42_b1_frames_strip(game):
    """Útilegumaður, Draugur, Tilberi, Útburður, Haugbúi, Skuggabaldur og Sending hlið við
    hlið í sömu lýsingu; rammar ræmunnar: grunnur, _w1, _tele, _atk."""
    _frames_rows(game, (B1_KINDS,))


@scene("v42_b23_frames_strip", steps=1,
       strip=dict(frames=len(FRAME_SUFFIXES), every=FRAME_EVERY,
                  rect=_rows_rect(B23_ROWS, WIDE_GAP_PX), scale=4))
def v42_b23_frames_strip(game):
    """Verur 2. og 3. hæðar, Kertasníkir og Leppalúði (Elite) í tveimur röðum, í sömu
    lýsingu; rammar ræmunnar: grunnur, _w1, _tele, _atk."""
    _frames_rows(game, B23_ROWS, WIDE_GAP_PX)


@scene("v42_v3_frames_strip", steps=1,
       strip=dict(frames=len(FRAME_SUFFIXES), every=FRAME_EVERY, rect=_row_rect(len(V3_KINDS)),
                  scale=4))
def v42_v3_frames_strip(game):
    """Verur V29 og Elite-verur V25 (Tilberamóðir, Gáttaþefur) hlið við hlið í sömu
    lýsingu; rammar ræmunnar: grunnur, _w1, _tele, _atk."""
    _frames_rows(game, (V3_KINDS,))


@scene("v42_rim_b2", steps=16,
       strip=dict(frames=2, every=8, rect=RIM_RECT, scale=4))
def v42_rim_b2(game):
    """Ljós brún á dökku gólfi 2. hæðar: Nykur vinstra megin við Sunnu (lampinn til
    hægri), Skotta hægra megin (lampinn til vinstri), Skuggabaldur ofan við; kyrr."""
    run = _test_run(game, biome=2)
    p = run.player.pos
    for eid, off in (("nykur", (-52, -10)), ("skotta", (46, -10)),
                     ("skuggabaldur", (0, -36))):
        e = add_enemy(run, eid, p + Vector2(off))
        place(e, p + Vector2(off))
        _hold(e)
