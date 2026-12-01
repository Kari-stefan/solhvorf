"""Invariants: reglurnar sem sjálfvirka prófunin fellur á (v3 · V06, PLAN-V3.md kafli 6.1).

Hver regla er hrein athugun `check_<id>(game, run, state) -> list[Violation]`: hún les
leikinn (`game` og efsta RunState staflans, `run`, eða None) og breytir honum ekki;
`state` (QAState) er eigið bókhald invariants (teljarar, atburðir síðasta skrefs og
leiktími). Klasinn `Invariants(game, modes=None)` gerist áskrifandi að `game.events` þegar
hann er búinn til (Game.run gerir það ÁÐUR en fyrsta run hefst, svo áskriftin er utan
scope runsins, V02) og `after_step()` keyrir athuganirnar eftir hvert skref í `--smoke`
(aldrei í venjulegum leik).

`MODES` er sjálfgefinn hamur hverrar reglu: "raise" (smoke hættir og skilar 1) eða
"collect" (brotið talið í skýrslunni). Aðallotan færir reglu í "raise" þegar hún hefur
verið hrein í heila bylgju; I03 fer í "raise" frá bylgju 5.

- Tími er leiktími runsins (`ctx.time_s` í ms): hann stendur í pásu, yfirlögum og hit
  stop, eins og klukkur netsins (V01) og varðhundsins (V02).
- Brot sem varir (t.d. vera föst í vegg) er talið einu sinni meðan það varir.
- Athuganirnar halda engum tilvísunum í verur milli skrefa (aðeins id()), svo þær lengja
  ekki líftíma neins (I20 telur lifandi RunState).
"""

import json
import math
from collections import namedtuple

import pygame

from .. import strings
from ..combat.collision import circle_hits_wall
from ..config import FIXED_DT, PLAYER, TILE, WAVES, WINDOW
from ..entities.props import Altar, Chest, Npc, RuneStone, Stairs   # ── V32 ── Altar
from ..world.watchdog import PROGRESS_EVENTS

Violation = namedtuple("Violation", ("id", "msg"))

# Fara gegnum veggi (G6 nefnir eiginleikann `ghost`, sem er ekki til): undanþegnar
# veggreglunum og herbergisreglunni, eins og í öryggisneti V01.
WALL_EXEMPT_IDS = ("sending", "skuggabaldur")
GATED_ROOM_TYPES = ("combat", "elite")          # herbergi sem læsast (sama og í RunState)

MODES = {
    "I01": "raise", "I02": "raise", "I03": "raise", "I04": "collect", "I05": "raise",
    "I06": "raise", "I07": "collect", "I08": "collect", "I09": "raise", "I10": "raise",
    "I11": "collect", "I12": "collect", "I13": "collect", "I14": "raise", "I15": "raise",
    "I16": "collect", "I17": "raise", "I18": "raise", "I19": "collect", "I20": "raise",
    "I21": "raise",
}
RULE_IDS = tuple(sorted(MODES))
MODE_NAMES = ("raise", "collect")

STEP_MS = FIXED_DT * 1000.0
TIME_EPS_MS = 0.5                   # fleytitölusuð í summu leiktíma
WALL_TOLERANCE_PX = 1.0             # I03, I13: hringur Sunnu −1 px má ekki snerta vegg
BOSS_MARGIN_PX = 16                 # I05: salurinn (hall_rect_px) + 16 px
I06_MAX_STEPS = 90                  # I06: mest 90 skref samfellt utan herbergis
I07_IDLE_S = 20                     # I07: bardagi án framvindu
I08_MIN_MS = 250                    # I08: viðvörun minnst 250 ms ...
I08_MAX_MS = 5000                   # ... og mest 5000 ms á undan högginu
I08_EXEMPT = ("skuggabaldur", "lava")
I09_AMOUNTS = (1, 2)                # óvinir gera 1 eða 2 damage
I11_MAX_S = 10
I12_MAX_S = 12
I15_MAX_DEPTH = 3
I18_STILL_S = 45
I20_LISTENER_SLACK = 8
GATES_EVERY = 60                    # I13: hurðir og bardagi bornir saman
FLOOR_EVERY = 60                    # I14: kista, rúnasteinn, Huldukona og stigi
EXITS_EVERY = 60                    # I19: leið út
HUD_EVERY = 600                     # I16: kassarnir í HUD
I19_MAX_TILES = 20000
# I16: svæðin á skjánum (CLAUDE.md, „Það sem prófin festa“; tests/test_p10_hud.py)
HUD_BOXES = {
    "boss_strip": (400, 632, 480, 50),
    "banner": (440, 76, 400, 40),
    "hint": (440, 516, 400, 28),
    "prompt": (440, 556, 400, 28),
}
COLLECT_KEEP = 500                  # söfnuð brot geymd (talningin í counts er alltaf rétt)
# Hvenær hver regla er athuguð (skjölun; athuganirnar ráða því sjálfar):
# "step" eftir hvert skref, "event" við atburð, tala = á þess margra skrefa fresti.
FREQUENCY = {
    "I01": "step", "I02": "step", "I03": "step", "I04": "step", "I05": "step",
    "I06": "step", "I07": "step", "I08": "event", "I09": "event", "I10": "step",
    "I11": "step", "I12": "step", "I13": ("event", GATES_EVERY),
    "I14": ("event", FLOOR_EVERY), "I15": "step", "I16": HUD_EVERY, "I17": "event",
    "I18": "step", "I19": EXITS_EVERY, "I20": "event", "I21": "event",
}
# Atburðir sem invariants skrá (nafn, gögn) fyrir athuganir næsta after_step.
EVENTS = ("player_hit", "telegraph", "room_cleared", "doors_locked", "floor_entered",
          "watchdog", "enemy_returned", "run_started", "run_ended")
FINISH_RULES = ("I09", "I17", "I21")    # athugaðar í finish() (atburðir við lokun)

_NONE = ()
_RUN_CLS = None
_NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _run_cls():
    global _RUN_CLS
    if _RUN_CLS is None:
        from ..states.run import RunState
        _RUN_CLS = RunState
    return _RUN_CLS


def find_run(game):
    """Efsta RunState staflans, eða None."""
    cls = _run_cls()
    for state in reversed(game.stack.states):
        if isinstance(state, cls):
            return state
    return None


def _msg(key, **kw):
    return strings.INVARIANTS[key].format(**kw)


def _who(enemy):
    eid = getattr(enemy, "enemy_id", None)
    return f"{eid} (elite)" if getattr(enemy, "elite", False) else str(eid)


def _tile(pos):
    """Tile staðarins, eða None ef staðan er ekki endanleg (I03 grípur það)."""
    x, y = pos[0], pos[1]
    if not (math.isfinite(x) and math.isfinite(y)):
        return None
    return int(x // TILE), int(y // TILE)


def _stuck(player, floor):
    """Skarast hringur Sunnu (−WALL_TOLERANCE_PX) við vegg eða lokuð hlið?"""
    r = max(0.0, float(player.radius) - WALL_TOLERANCE_PX)
    return circle_hits_wall(floor.is_wall, player.pos.x, player.pos.y, r)


def _living_boss(run):
    boss = run.boss
    if boss is None or not boss.alive or boss.dead:
        return None
    return boss


def _report(st, rule, bad):
    """Brot sem byrja núna (lykill í `bad` sem var ekki brotinn í síðustu athugun)."""
    old = st.bad.get(rule)
    if not bad:
        if old:
            st.bad[rule] = None
        return _NONE
    st.bad[rule] = bad
    if not old:
        return [Violation(rule, m) for m in bad.values()]
    return [Violation(rule, m) for k, m in bad.items() if k not in old]


class QAState:
    """Bókhald invariants (ekki leiksins): skref, atburðir síðasta skrefs, leiktími og
    teljarar reglnanna. `reset_run` hreinsar allt sem á við eitt run."""

    def __init__(self):
        self.step = 0
        self.events = []                # [(nafn, gögn)] síðan síðasta athugun
        self.progress = False           # framvinda bardaga (PROGRESS_EVENTS) í skrefinu
        self.draw = True                # I16 aðeins með teikningu
        self.siege = False              # I18 aðeins í umsátri
        self.listener_base = None       # I20: listener_count() við fyrsta run_started
        self._hud_surf = None           # I16: svart yfirborð sem HUD er teiknað á
        self.reset_run(None)

    def reset_run(self, run):
        self.run = run
        self.ready = False              # run með Sunnu og hæð
        self.now_ms = 0.0
        self.dt_ms = 0.0
        self.last_ms = None
        self.alive = []                 # lifandi verur runsins (þetta skref)
        self.bad = {}                   # regla -> {lykill: lýsing} brota sem vara
        self.player_key = None          # I03: (x, y, hæð, fjöldi lokaðra tiles) síðast
        self.player_wall = False
        self.out_ms = {}                # I06: id(vera) -> ms utan herbergis
        self.fight_room = None          # I07
        self.idle_ms = 0.0
        self.fight_n = 0
        self.warn_starts = {}           # I08: source_id -> [upphaf viðvörunar (ms)]
        self.attack_starts = {}         # I08: id(Attack í telegraph) -> upphaf
        self.threat_since = {}          # I08: id(vera) -> upphaf threat_shapes()
        self.invuln_ms = {}             # I11: id(vera) -> ms ósnertanleg
        self.unseen_boss = None         # I12: id(boss)
        self.unseen_ms = 0.0
        self.still_boss = None          # I18: id(boss)
        self.still_hp = None
        self.still_ms = 0.0
        self.doors = None               # I19: (id(floor), mengi dyra-tiles)

    def hud_surface(self):
        if self._hud_surf is None:
            self._hud_surf = pygame.Surface(WINDOW)
        return self._hud_surf


# ══ Reglurnar ══════════════════════════════════════
def check_I01(game, run, st):
    """0 ≤ lýsi ≤ max_oil (NaN fellur líka)."""
    if not st.ready:
        return _NONE
    lantern = run.player.lantern
    oil, top = lantern.oil, lantern.max_oil
    if 0.0 <= oil <= top:
        return _report(st, "I01", None)
    return _report(st, "I01", {"oil": _msg("I01", oil=oil, max_oil=top)})


def check_I02(game, run, st):
    """0 ≤ HP ≤ max_hp ≤ hp_cap; silfur ≥ 0; engin NaN."""
    if not st.ready:
        return _NONE
    p, ctx = run.player, run.ctx
    hp, mx, cap, silver = p.hp, p.max_hp, PLAYER["hp_cap"], ctx.silver
    oil, time_s = p.lantern.oil, ctx.time_s
    if (0 <= hp <= mx <= cap and silver >= 0 and oil == oil and time_s == time_s):
        return _report(st, "I02", None) if st.bad.get("I02") else _NONE
    bad = {}
    if not (0 <= hp <= mx <= cap):
        bad["hp"] = _msg("I02_hp", hp=hp, max_hp=mx, cap=cap)
    if not (silver >= 0):
        bad["silver"] = _msg("I02_silver", silver=silver)
    for name, v in (("hp", hp), ("max_hp", mx), ("silver", silver), ("oil", oil),
                    ("time_s", time_s)):
        if v != v:
            bad["nan_" + name] = _msg("I02_nan", name=name)
    return _report(st, "I02", bad)


def check_I03(game, run, st):
    """Sunna innan korts og ekki í vegg; allar stöður (Sunna, verur, skot) endanlegar."""
    if not st.ready:
        return _NONE
    isfinite = math.isfinite
    p = run.player
    x, y = p.pos.x, p.pos.y
    bad = None
    if not (isfinite(x) and isfinite(y)):
        bad = {"player": _msg("I03_finite", what="Sunnu", x=x, y=y)}
    else:
        floor = run.floor
        tx, ty = int(x // TILE), int(y // TILE)
        # Sama staða á sömu hæð með sömu lokuðu hliðum: sama niðurstaða og síðast.
        key = (x, y, id(floor), len(floor.blocked))
        if key == st.player_key:
            wall = st.player_wall
        else:
            wall = floor.in_bounds(tx, ty) and _stuck(p, floor)
            st.player_key, st.player_wall = key, wall
        if not floor.in_bounds(tx, ty):
            bad = {"player": _msg("I03_bounds", tile=(tx, ty))}
        elif wall:
            bad = {"player": _msg("I03_wall", x=x, y=y)}
    for e in st.alive:
        ex, ey = e.pos.x, e.pos.y
        if not (isfinite(ex) and isfinite(ey)):
            bad = bad or {}
            bad[id(e)] = _msg("I03_finite", what=_who(e), x=ex, y=ey)
    for proj in run.projectiles.active:
        if proj.alive and not (isfinite(proj.pos.x) and isfinite(proj.pos.y)):
            bad = bad or {}
            bad[id(proj)] = _msg("I03_finite", what="skots", x=proj.pos.x, y=proj.pos.y)
    return _report(st, "I03", bad)


def check_I04(game, run, st):
    """Lifandi vera innan korts og ekki á vegg-tile (nema WALL_EXEMPT_IDS)."""
    if not st.ready or not st.alive:
        return _report(st, "I04", None) if st.ready else _NONE
    floor = run.floor
    in_bounds, is_wall = floor.in_bounds, floor.is_wall
    bad = None
    for e in st.alive:
        if e.enemy_id in WALL_EXEMPT_IDS:
            continue
        t = _tile(e.pos)
        if t is None:
            continue
        if not in_bounds(*t):
            bad = bad or {}
            bad[id(e)] = _msg("I04_bounds", enemy=_who(e), tile=t)
        elif is_wall(*t):
            bad = bad or {}
            bad[id(e)] = _msg("I04_wall", enemy=_who(e), tile=t)
    return _report(st, "I04", bad)


def check_I05(game, run, st):
    """Boss innan hall_rect_px() + 16 px meðan Boss-bardagi stendur (P31)."""
    if not st.ready:
        return _NONE
    boss = _living_boss(run) if run.ctx.boss_fight else None
    if boss is None or run.floor.boss_room is None:
        return _report(st, "I05", None)
    x, y, w, h = run.hall_rect_px()
    m = BOSS_MARGIN_PX
    bx, by = boss.pos.x, boss.pos.y
    if x - m <= bx <= x + w + m and y - m <= by <= y + h + m:
        return _report(st, "I05", None)
    return _report(st, "I05", {"boss": _msg("I05", boss=boss.boss_id, x=bx, y=by)})


def check_I06(game, run, st):
    """Vera virks bardaga í herbergi bardagans; mest I06_MAX_STEPS skref (af leiktíma)
    samfellt utan þess (öryggisnetið, V01, flytur hana til baka á 1500 ms)."""
    if not st.ready:
        return _NONE
    director = run.director
    room = director.room
    if not director.active or room is None:
        if st.out_ms:
            st.out_ms = {}
        return _report(st, "I06", None)
    limit = I06_MAX_STEPS * STEP_MS + TIME_EPS_MS
    old, new = st.out_ms, {}
    dt = st.dt_ms
    bad = None
    for e in director.enemies:
        if not e.alive or e.dead or e.enemy_id in WALL_EXEMPT_IDS:
            continue
        t = _tile(e.pos)
        if t is not None and room.contains_tile(*t):
            continue
        k = id(e)
        ms = old.get(k, 0.0) + dt
        new[k] = ms
        if ms > limit:
            bad = bad or {}
            bad[k] = _msg("I06", enemy=_who(e), ms=ms)
    st.out_ms = new
    return _report(st, "I06", bad)


def check_I07(game, run, st):
    """Virkur bardagi án framvindu (sömu atburðir og varðhundur V02, og ný vera) í 20 s."""
    if not st.ready:
        return _NONE
    director = run.director
    if not director.active:
        st.fight_room = None
        st.idle_ms = 0.0
        return _report(st, "I07", None)
    n = len(director.enemies)
    if director.room is not st.fight_room:
        st.fight_room = director.room
        st.idle_ms = 0.0
    elif st.progress or n > st.fight_n:
        st.idle_ms = 0.0
    else:
        st.idle_ms += st.dt_ms
    st.fight_n = n
    if st.idle_ms < I07_IDLE_S * 1000.0 - TIME_EPS_MS:
        return _report(st, "I07", None)
    room = getattr(director.room, "index", None)
    return _report(st, "I07", {"fight": _msg("I07", room=room, s=st.idle_ms / 1000.0)})


def _warned(starts, now):
    if not starts:
        return False
    lo, hi = I08_MIN_MS - TIME_EPS_MS, I08_MAX_MS + TIME_EPS_MS
    return any(lo <= now - t <= hi for t in starts)


def check_I08(game, run, st):
    """Engin árás án viðvörunar: player_hit frá source_id S krefst þess að S hafi sent
    `telegraph`, átt Attack í telegraph-ástandi í collision.attacks eða viðvörun í
    threat_shapes(), sem hófst 250–5000 ms á undan. Undanþegið: Skuggabaldur og hraun."""
    if not st.ready:
        return _NONE
    now, dt = st.now_ms, st.dt_ms
    starts = st.warn_starts
    out = _NONE
    if st.events:
        for name, data in st.events:
            if name == "telegraph":
                starts.setdefault(data.get("source_id"), []).append(now - dt)
        for name, data in st.events:
            if name != "player_hit":
                continue
            sid = data.get("source_id")
            if sid in I08_EXEMPT or _warned(starts.get(sid), now):
                continue
            if not out:
                out = []
            out.append(Violation("I08", _msg("I08", source=sid)))
    # Bókhald: Attack í telegraph-ástandi (upphaf = nú − tími í fasanum) ...
    attacks = run.collision.attacks
    if attacks or st.attack_starts:
        old, live = st.attack_starts, {}
        for a in attacks:
            if a.phase != "telegraph":
                continue
            k = id(a)
            t0 = old.get(k)
            if t0 is None:
                t0 = now - a.time_ms
                starts.setdefault(a.source_id, []).append(t0)
            live[k] = t0
        st.attack_starts = live
    # ... og viðvaranir utan CollisionSystem (Enemy.threat_shapes()).
    old, live = st.threat_since, {}
    for e in st.alive:
        fn = getattr(e, "threat_shapes", None)
        if fn is None or not fn():
            continue
        k = id(e)
        t0 = old.get(k)
        if t0 is None:
            t0 = now - dt
            starts.setdefault(e.source_id, []).append(t0)
        live[k] = t0
    st.threat_since = live
    if st.step % FLOOR_EVERY == 0 and starts:         # gamlar viðvaranir hverfa
        oldest = now - I08_MAX_MS - TIME_EPS_MS
        for sid in list(starts):
            kept = [t for t in starts[sid] if t >= oldest]
            if kept:
                starts[sid] = kept
            else:
                del starts[sid]
    return out


def check_I09(game, run, st):
    """player_hit.amount er 1 eða 2."""
    out = _NONE
    for name, data in st.events:
        if name == "player_hit" and data.get("amount") not in I09_AMOUNTS:
            if not out:
                out = []
            out.append(Violation("I09", _msg("I09", source=data.get("source_id"),
                                             amount=data.get("amount"))))
    return out


def check_I10(game, run, st):
    """Lifandi verur bardaga ≤ WAVES["max_alive"], og hver í pool bardagans
    (director.pool, eftir krókum viðbóta) eða Elite."""
    if not st.ready:
        return _NONE
    director = run.director
    if not director.active:
        return _report(st, "I10", None)
    living = [e for e in director.enemies if e.alive and not e.dead]
    bad = None
    top = WAVES["max_alive"]
    if len(living) > top:
        bad = {"count": _msg("I10_count", n=len(living), max=top)}
    pool = getattr(director, "pool", None)
    if pool is not None:
        for e in living:
            # ── V26 ── Elite og verur utan pools (extra = True) eru undanskildar
            if not e.elite and not getattr(e, "extra", False) and e.enemy_id not in pool:
                bad = bad or {}
                bad[id(e)] = _msg("I10_pool", enemy=_who(e), pool=", ".join(pool))
    return _report(st, "I10", bad)


def _i11_exempt(e):
    """Skuggabaldur, Boss í innkomu eða fasaskiptum og Grýla í Myrkri (shielded)."""
    if e.enemy_id == "skuggabaldur":
        return True
    if getattr(e, "boss_id", None) is not None:
        if e.fsm.state in ("intro", "transition"):
            return True
        if e.boss_id == "gryla" and getattr(e, "shielded", False):
            return True
    return False


def check_I11(game, run, st):
    """Engin vera ósnertanleg (invulnerable) samfellt lengur en 10 s."""
    if not st.ready:
        return _NONE
    old, new = st.invuln_ms, {}
    dt = st.dt_ms
    limit = I11_MAX_S * 1000.0 + TIME_EPS_MS
    bad = None
    for e in st.alive:
        if not e.invulnerable or _i11_exempt(e):
            continue
        k = id(e)
        ms = old.get(k, 0.0) + dt
        new[k] = ms
        if ms > limit:
            bad = bad or {}
            bad[k] = _msg("I11", enemy=_who(e), s=ms / 1000.0)
    st.invuln_ms = new
    return _report(st, "I11", bad)


def check_I12(game, run, st):
    """Boss skynjanlegur (seen() og ekki hidden) minnst einu sinni á 12 s."""
    if not st.ready:
        return _NONE
    boss = _living_boss(run) if run.ctx.boss_fight else None
    if boss is None:
        st.unseen_boss = None
        st.unseen_ms = 0.0
        return _report(st, "I12", None)
    if id(boss) != st.unseen_boss:
        st.unseen_boss = id(boss)
        st.unseen_ms = 0.0
    if boss.seen() and not getattr(boss, "hidden", False):
        st.unseen_ms = 0.0
    else:
        st.unseen_ms += st.dt_ms
    if st.unseen_ms <= I12_MAX_S * 1000.0 + TIME_EPS_MS:
        return _report(st, "I12", None)
    return _report(st, "I12", {"boss": _msg("I12", boss=boss.boss_id,
                                            s=st.unseen_ms / 1000.0)})


def _room_by_index(floor, index):
    for room in floor.rooms:
        if room.index == index:
            return room
    return None


def check_I13(game, run, st):
    """Eftir room_cleared eru hurðir herbergisins opnar; við doors_locked er Sunna inni og
    laus (#65); á GATES_EVERY skrefa fresti: bardagi virkur í herbergi ⇔ room_gates þess
    læstar (bardaga- og Elite-herbergi; ekki boss_gates, G2.27)."""
    if not st.ready or run.test_room:
        return _NONE
    floor = run.floor
    out = _NONE
    if st.events:
        for name, data in st.events:
            index = data.get("index")
            if name == "room_cleared":
                if any(g.closed for g in run.room_gates.get(index, ())):
                    out = list(out)
                    out.append(Violation("I13", _msg("I13_cleared", room=index)))
            elif name == "doors_locked":
                room = _room_by_index(floor, index)
                p = run.player
                t = _tile(p.pos)
                ok = (room is not None and t is not None and room.contains_tile(*t)
                      and not _stuck(p, floor))
                if not ok:
                    out = list(out)
                    out.append(Violation("I13", _msg("I13_locked", room=index)))
    if st.step % GATES_EVERY == 0:
        director = run.director
        bad = None
        for room in floor.rooms:
            if room.type not in GATED_ROOM_TYPES:
                continue
            if room.state == "cursed":              # ── V32 ── bölvuð bylgja Álagabletts
                continue
            locked = any(g.closed for g in run.room_gates.get(room.index, ()))
            active = bool(director.active) and director.room is room
            if locked != active:
                bad = bad or {}
                bad[room.index] = _msg("I13_gates", room=room.index, locked=locked,
                                       active=active)
        found = _report(st, "I13", bad)
        if found:
            out = list(out) + list(found)
    return out


def check_I14(game, run, st):
    """Einn Chest, einn RuneStone og einn Npc á hæð (líka undirklasar; kistan hverfur
    þegar hún er opnuð); enginn Stairs fyrr en Boss hæðarinnar fellur. Athugað við
    floor_entered (nákvæmlega einn af hverju) og á FLOOR_EVERY skrefa fresti (mest einn)."""
    if not st.ready or run.test_room:
        return _NONE
    entered = bool(st.events) and any(name == "floor_entered" for name, _ in st.events)
    if not entered and st.step % FLOOR_EVERY:
        return _NONE
    counts = {"Chest": 0, "RuneStone": 0, "Npc": 0}
    stairs = 0
    for prop in run.props:
        if not prop.alive:
            continue
        if isinstance(prop, (Chest, Altar)):        # ── V32 ── Blótsteinn í stað kistu
            counts["Chest"] += 1
        elif isinstance(prop, RuneStone):
            counts["RuneStone"] += 1
        elif isinstance(prop, Npc):
            counts["Npc"] += 1
        elif isinstance(prop, Stairs):
            stairs += 1
    ctx = run.ctx
    bad = None
    for kind, n in counts.items():
        if n > 1 or (entered and n != 1):
            bad = bad or {}
            bad[kind] = _msg("I14_count", n=n, kind=kind, biome=ctx.biome_index)
    floor_boss = run.floor_boss() if hasattr(run, "floor_boss") else ctx.biome.boss  # V34
    if stairs and (entered or floor_boss not in ctx.bosses_defeated):
        bad = bad or {}
        bad["stairs"] = _msg("I14_stairs", biome=ctx.biome_index)
    return _report(st, "I14", bad)


def check_I15(game, run, st):
    """RunState eða aðalvalmynd undir hverju yfirlagi; dýpt staflans ≤ 3. Stillingar,
    Achievements og Tölfræði eru líka opnuð úr aðalvalmyndinni (MainMenuState)."""
    states = game.stack.states
    bad = None
    if len(states) > I15_MAX_DEPTH:
        bad = {"depth": _msg("I15_depth", n=len(states), max=I15_MAX_DEPTH)}
    cls = _run_cls()
    below = False
    for state in states:
        if isinstance(state, cls) or type(state).__name__ == "MainMenuState":
            below = True
        elif getattr(state, "is_overlay", False) and not below:
            bad = bad or {}
            bad[id(state)] = _msg("I15_overlay", state=type(state).__name__)
    return _report(st, "I15", bad)


def _black(surf, rect):
    return not pygame.image.tobytes(surf.subsurface(rect), "RGB").strip(b"\x00")


def check_I16(game, run, st):
    """Á HUD_EVERY skrefa fresti (aðeins með teikningu): HUD runsins teiknað eitt á svart
    yfirborð; Boss-ræman er svört án lifandi Boss, borðakassinn án borða (líka fasta
    borða Myrkurs), ábendingakassinn án ábendingar og [E]-kassinn án [E]-ábendingar."""
    if not st.draw or not st.ready or st.step % HUD_EVERY:
        return _NONE
    hud = getattr(run, "hud", None)
    if hud is None:
        return _NONE
    surf = st.hud_surface()
    surf.fill((0, 0, 0))
    hud.draw(surf, run.floor, run.player.pos, run.time_s)
    darkness = getattr(hud, "darkness_text", None)
    empty = {"prompt": True,
             "boss_strip": _living_boss(run) is None,
             # Fasti borði Myrkurs Grýlu (darkness_text) er borði sem sést.
             "banner": hud.banner_text is None and (darkness is None or darkness() is None),
             "hint": hud.hint_text is None}
    bad = None
    for key, rect in HUD_BOXES.items():
        if empty[key] and not _black(surf, rect):
            bad = bad or {}
            bad[key] = _msg("I16", box=strings.INVARIANT_BOXES[key])
    return _report(st, "I16", bad)


def check_I17(game, run, st):
    """Varðhundurinn (watchdog) og öryggisnetið (enemy_returned) grípa aldrei inn í."""
    out = _NONE
    for name, data in st.events:
        if name == "watchdog":
            detail = f"{data.get('kind')} {data.get('enemy_id')}"
        elif name == "enemy_returned":
            detail = f"{data.get('enemy_id')} herbergi {data.get('room')}"
        else:
            continue
        if not out:
            out = []
        out.append(Violation("I17", _msg("I17", event=name, detail=detail)))
    return out


def check_I18(game, run, st):
    """Umsátur: Boss-bardagi virkur, Bossinn ekki invulnerable og HP óbreytt í 45 s
    („Boss óaðgengilegur“). Tíminn stendur meðan Bossinn er ósnertanlegur."""
    if not st.siege or not st.ready:
        return _NONE
    boss = _living_boss(run) if run.ctx.boss_fight else None
    if boss is None:
        st.still_boss = None
        st.still_ms = 0.0
        return _report(st, "I18", None)
    if id(boss) != st.still_boss:
        st.still_boss, st.still_hp, st.still_ms = id(boss), boss.hp, 0.0
    if boss.hp != st.still_hp:
        st.still_hp, st.still_ms = boss.hp, 0.0
    elif not boss.invulnerable:
        st.still_ms += st.dt_ms
    if st.still_ms <= I18_STILL_S * 1000.0 + TIME_EPS_MS:
        return _report(st, "I18", None)
    return _report(st, "I18", {"boss": _msg("I18", boss=boss.boss_id, hp=boss.hp,
                                            s=st.still_ms / 1000.0)})


def _door_tiles(st, floor):
    key = id(floor)
    if st.doors is None or st.doors[0] != key:
        tiles = {tuple(t) for room in floor.rooms for door in room.doors for t in door}
        st.doors = (key, frozenset(tiles))
    return st.doors[1]


def check_I19(game, run, st):
    """Enginn bardagi virkur: leit um gólf frá tile Sunnu nær minnst einum opnum dyrum eða
    stiga (Sunna er aldrei lokuð inni, #65)."""
    if not st.ready or st.step % EXITS_EVERY:
        return _NONE
    floor = run.floor
    if (run.test_room or not floor.rooms or run.director.active or run.ctx.boss_fight
            or run.player.dead):
        return _report(st, "I19", None)
    start = _tile(run.player.pos)
    if start is None:
        return _NONE
    targets = set(_door_tiles(st, floor))
    for prop in run.props:
        if prop.alive and isinstance(prop, Stairs):
            t = _tile(prop.pos)
            if t is not None:
                targets.add(t)
    is_wall = floor.is_wall
    seen = {start}
    frontier = [start]
    found = start in targets and not is_wall(*start)
    while frontier and not found and len(seen) < I19_MAX_TILES:
        nxt = []
        for x, y in frontier:
            for dx, dy in _NEIGHBOURS:
                t = (x + dx, y + dy)
                if t in seen or is_wall(*t):
                    continue
                if t in targets:
                    found = True
                    break
                seen.add(t)
                nxt.append(t)
            if found:
                break
        frontier = nxt
    if found or len(seen) >= I19_MAX_TILES:
        return _report(st, "I19", None)
    return _report(st, "I19", {"stuck": _msg("I19", tile=start)})


def check_I20(game, run, st):
    """Við run_started: eftir gc.collect() er mest 1 RunState á lífi og
    events.listener_count() ≤ grunnlína + 8 (grunnlína = fjöldinn við fyrsta run_started,
    þegar invariants og hlustendur Game eru skráðir; G2.28)."""
    if not st.events or not any(name == "run_started" for name, _ in st.events):
        return _NONE
    from ..game import live_run_states
    out = []
    runs = live_run_states()
    n = game.events.listener_count()
    if st.listener_base is None:
        st.listener_base = n
    if runs > 1:
        out.append(Violation("I20", _msg("I20_runs", runs=runs)))
    if n > st.listener_base + I20_LISTENER_SLACK:
        out.append(Violation("I20", _msg("I20_listeners", n=n, base=st.listener_base,
                                         slack=I20_LISTENER_SLACK)))
    return out


def check_I21(game, run, st):
    """Við run_ended: json.dumps(game.save_data) tekst."""
    out = _NONE
    for name, _ in st.events:
        if name != "run_ended":
            continue
        try:
            json.dumps(game.save_data)
        except (TypeError, ValueError, OverflowError, RecursionError) as exc:
            if not out:
                out = []
            out.append(Violation("I21", _msg("I21", error=exc)))
    return out


CHECKS = {rid: globals()["check_" + rid] for rid in RULE_IDS}


# ══ Invariants ═════════════════════════════════════
class Invariants:
    """Keyrir reglurnar eftir hvert skref; heldur utan um söfnuð brot.

    `modes` breytir hami reglna ({id: "raise" | "collect"}); `draw=False` sleppir I16
    (engin teikning); `siege=True` virkjar I18; `only` takmarkar athuganirnar við þessi
    id (próf). Athuganirnar eru sóttar úr CHECKS þegar klasinn er búinn til.

    Búinn til utan scope runs (Game.run: á undan fyrsta start_run): sé hann búinn til
    meðan run er opið lenda áskriftirnar í scope þess og hverfa þegar runið endar."""

    def __init__(self, game, modes=None, *, draw=True, siege=False, only=None):
        self.game = game
        self.modes = dict(MODES)
        for rid, mode in (modes or {}).items():
            if rid not in MODES or mode not in MODE_NAMES:
                raise ValueError(f"{rid}: {mode}")
            self.modes[rid] = mode
        chosen = RULE_IDS if only is None else tuple(r for r in RULE_IDS if r in set(only))
        self._checks = [(rid, CHECKS[rid]) for rid in chosen]
        self.state = QAState()
        self.state.draw = bool(draw)
        self.state.siege = bool(siege)
        self.collected = []             # söfnuð brot (mest COLLECT_KEEP)
        self.counts = {}                # id -> fjöldi safnaðra brota
        self.raised = []                # brot í raise-ham
        self._bus = game.events
        self._subscribe(self._bus)

    # ── Áskrift (utan scope runsins) ──────────────
    def _subscribe(self, bus):
        for name in EVENTS:
            bus.subscribe(name, self._recorder(name), owner=self)
        for name in PROGRESS_EVENTS:
            bus.subscribe(name, self._on_progress, owner=self)

    def _recorder(self, name):
        state = self.state

        def record(**data):
            state.events.append((name, data))
        return record

    def _on_progress(self, **_):
        self.state.progress = True

    def close(self):
        self._bus.unsubscribe_owner(self)

    # ── Athugun ───────────────────────────────────
    def _refresh(self):
        st = self.state
        run = find_run(self.game)
        if run is not st.run:
            st.reset_run(run)
        if run is None or run.player is None or run.floor is None:
            st.ready = False
            st.alive = []
            return run
        now = run.ctx.time_s * 1000.0
        # Fyrsta athugun runsins kemur eftir eitt skref (mest STEP_MS af leiktíma).
        if st.last_ms is None:
            st.dt_ms = min(max(0.0, now), STEP_MS)
        else:
            st.dt_ms = max(0.0, now - st.last_ms)
        st.last_ms = st.now_ms = now
        st.alive = [e for e in run.enemies if e.alive and not e.dead]
        st.ready = True
        return run

    def after_step(self, step=None):
        """Allar athuganir eftir eitt skref; skilar brotum í raise-ham (tómt ef ekkert)."""
        st = self.state
        st.step = st.step + 1 if step is None else int(step)
        run = self._refresh()
        game = self.game
        found = []
        for _rid, fn in self._checks:
            v = fn(game, run, st)
            if v:
                found.extend(v)
        st.events = []
        st.progress = False
        return self._file(found)

    def finish(self):
        """Atburðir sem bárust eftir síðasta skref (t.d. run_ended þegar leiknum er lokað):
        aðeins atburðareglurnar FINISH_RULES. Skilar brotum í raise-ham."""
        st = self.state
        if not st.events:
            return []
        found = []
        for rid, fn in self._checks:
            if rid in FINISH_RULES:
                found.extend(fn(self.game, None, st))
        st.events = []
        return self._file(found)

    def _file(self, found):
        if not found:
            return []
        raised = []
        for v in found:
            if self.modes.get(v.id) == "raise":
                raised.append(v)
            else:
                self.counts[v.id] = self.counts.get(v.id, 0) + 1
                if len(self.collected) < COLLECT_KEEP:
                    self.collected.append(v)
        self.raised.extend(raised)
        return raised

    # ── Skýrsla ───────────────────────────────────
    @property
    def total_collected(self):
        return sum(self.counts.values())

    def report_line(self):
        """`invariants: {n} brot safnað ({ids})` (--smoke-report)."""
        R = strings.SMOKE_REPORT
        ids = ", ".join(f"{rid}×{n}" for rid, n in sorted(self.counts.items()))
        return R["invariants"].format(n=self.total_collected, ids=ids or R["invariants_none"])


__all__ = ["CHECKS", "FREQUENCY", "Invariants", "MODES", "QAState", "RULE_IDS",
           "Violation", "WALL_EXEMPT_IDS", "find_run"]
