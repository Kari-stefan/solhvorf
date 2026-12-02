"""Heiðarlegi botinn (v3 · V17): `Bot(skill, weapon, rng).decide(snapshot) -> Action`.

Botinn les AÐEINS `perception.Snapshot` (það sem sést á skjánum) og gefur AÐEINS inntak sem
leikmaður gæti gefið: `Action.to_events(camera)` býr til sömu pygame-atburði og lyklaborð
og mús (fyrsti lykill hverrar aðgerðar í `config.KEYS`, mús í 1280 × 720). Aldrei F-takkar,
Tab né debug-aðgerðir.

Lögin í forgangsröð (PLAN-V3.md, V17):
  1. lifa: út úr hættusvæði gangandi ef tíminn dugar, annars Dash í gegn (i-frames);
     Blossi ef 3 verur eða fleiri eru innan 80 px og lýsið dugar;
  2. berjast: skotmark (Tilberi með feng fyrst, svo skyttur, svo næsta vera), fjarlægð
     eftir vopni (`PROFILES`);
  3. lýsi: tunna þegar lýsi < 60; eldstæði eftir færnistigi (Boss-salir og langir bardagar);
  4. kanna: næsta ókláraða herbergi eftir Dijkstra yfir séð tiles (`Nav`), annars jaðar
     þess sem hefur sést; svo salurinn, svo stiginn;
  5. yfirlög (`policy.py`).

Færnistigin (`SKILLS`): viðbragðstími (viðvörun er tekin eftir þegar hún hefur sést svo
lengi), ákvörðun endurmetin á fresti, skekkja í miði, líkur á að taka ekki eftir viðvörun eða
halda áfram að ráðast á, Dash, Blossi, eldstæði og hvað sést af óupplýstum verum.

Endurtakanleiki: allt slembi úr `rng` (random.Random, ótengt leiknum); tími í skrefum; engin
röðun eða slembi eftir id() hluta (aðeins lyklar `perception.Memory`).
"""

import heapq
import math

import pygame

from ..combat.collision import circle_hits_wall, has_los, move_circle
from ..config import (ENEMIES, FIXED_DT, FLARE, KEYS, LAMP, PLAYER, RUNES, SCALE, TILE, WEAPONS,
                      WINDOW)
from ..world.floor import T_CRACK, T_ICE
from .perception import hits

# ══ Færnistigin (upphafsgildi; V44 og V49 bera þau saman við mannlega spilun) ══
SKILLS = {
    "byrjandi": {"reaction_ms": 450, "replan_ms": 250, "aim_sigma_deg": 25.0,
                 "miss": 0.25, "greedy": 0.50, "dash": "panic", "dash_forget": 0.40,
                 "flare": "never", "brazier": "never", "eyes": "none", "elite": False,
                 "overlay_ms": 1200},
    "medal": {"reaction_ms": 280, "replan_ms": 150, "aim_sigma_deg": 12.0,
              "miss": 0.10, "greedy": 0.25, "dash": "dodge", "dash_forget": 0.0,
              "flare": "surrounded", "brazier": "boss", "eyes": "pos", "elite": True,
              "overlay_ms": 900},
    "godur": {"reaction_ms": 180, "replan_ms": 100, "aim_sigma_deg": 5.0,
              "miss": 0.03, "greedy": 0.05, "dash": "through", "dash_forget": 0.0,
              "flare": "tactical", "brazier": "worth", "eyes": "dir", "elite": True,
              "overlay_ms": 600},
}
SKILL_ORDER = tuple(SKILLS)

# ══ Vopnaprófílar: fjarlægð (lo, hi) í px frá miðju skotmarks og sérárás ══
from .policy import WEAPON_PROFILES as PROFILES  # noqa: E402  ── V28 ──
from .policy import QUICK_SHOT  # noqa: E402  ── v3-b9 ──
DEFAULT_PROFILE = {"kind": "melee", "lo": 22.0, "hi": 28.0, "rmb": "none", "dash_gap": False}

# ══ Tölur botsins (stýra aðeins botinum, ekki spiluninni) ══
PR = float(PLAYER["radius"])
DANGER_MARGIN = 2.0
SPEED = float(PLAYER["speed"])
DASH_PX = float(PLAYER["dash_distance"])
DASH_S = PLAYER["dash_ms"] / 1000.0
DASH_IFRAMES_S = PLAYER["dash_iframes_ms"] / 1000.0
INTERACT_PX = 12.0
INTERACT_COOLDOWN_STEPS = 18
PROP_GIVE_UP_S = 1.5            # E nær ekki til hlutarins svona lengi: hætt við hann
OIL_BARREL_AT = 60.0            # lag 3: tunna þegar lýsi < 60
OIL_NEAR_BARREL = 85.0          # ... eða < 85 og tunnan er nálægt
NEAR_BARREL_TILES = 8.0
OIL_RESERVE = 15.0              # sérárás/Blossi aðeins ef lýsi ≥ kostnaður + þetta
FLARE_SURROUND_N = 3
FLARE_SURROUND_PX = 80.0
FIGHT_BRAZIER_OIL = 50.0        # lag 3: eldstæði í bardaga ef lýsi ≥ 50 ...
FIGHT_BRAZIER_S = 10.0          # ... og bardaginn hefur staðið yfir 10 s
EXPLORE_REPLAN_S = 0.5
PICKUP_NEAR_TILES = 10.0
ENGAGE_PX = 110.0               # vera utan bardaga sem kemur svona nærri er barin
DEFAULT_ENEMY_REACH = 16.0      # radíus árásar óvinar sem ekki hefur hit_range
WINDUP_BACKOFF_PX = 46.0
BLIND_SIGHT_MARGIN_PX = 10.0    # v3-b5: eyes "none" + skotvopn: hörfar ekki nær ljósjaðri
JOLA_WAIT_BAND = (105.0, 135.0)     # melee gegn Jólakettinum meðan hann miðar
STUCK_JIGGLE_S = 0.6
LOST_TARGET_S = 1.5             # v3-b6: vera utan bardaga sem hvarf: gengið að staðnum svona lengi
LOST_TARGET_NEAR_PX = 12.0
CHASE_AFTER_S = 7.0             # v3-b6: læstur bardagi án sýnilegrar framvindu svona lengi: elt
CHASE_MEMORY_S = 12.0           # eltingarhamur: staður veru sem sást síðast gildir svona lengi
ALIGN_AHEAD = 2                 # eltingarhamur: stefnt að reit svona mörgum skrefum framar
CHASE_GRID = 3                  # eltingarhamur: leitarreitir á 3 tiles fresti
CHASE_DASH_PX = (40.0, 110.0)   # eltingarhamur: Dash að veru í þessari fjarlægð
LAST_TARGET_BONUS_S = 0.5      # v3-b6: leit: síðasta skotmarkið telst svona miklu nýrra
SHOT_BACK_PX = 110.0            # v3-b6: leit að ósýnilegri skyttu: svona aftur eftir braut steins
LOST_SWITCH_PX = 20.0           # v3-b6: horfið skotmark fyrst nema nýtt sé svona miklu nær
SWEEP_POINT_S = 8.0             # v3-b6: leitarpunktur sem næst ekki svona lengi: næsti
PATH_STALL_S = 4.0              # engin framvinda eftir leið svona lengi: hnikað
CRACK_STEP_PENALTY = 0.05       # skref inn á sprungu (meiðir aðeins ef staðið er á henni)
# v3-b9: síðast séður staður telst skoðaður innan max(SEEN_REACHED_PX, hálft skref botsins
# milli ákvarðana + SEEN_REACHED_SLACK_PX). Byrjandi gengur 22,5 px á milli ákvarðana (250 ms
# á 90 px/s) og hittir því aldrei innan 10 px: hann sveiflaðist yfir staðnum í 6–12 s
SEEN_REACHED_PX = 10.0
SEEN_REACHED_SLACK_PX = 2.0
# v3-b9: skytta (prófíll með quick_hi) gegn verum QUICK_SHOT sem sjást ekki: stendur innan
# QUICK_WATCH_PX frá varðstað sem sér flestar sprungur herbergisins innan QUICK_WATCH_REACH_PX
QUICK_WATCH_PX = 12.0
QUICK_WATCH_REACH_PX = 80.0
BRAZIER_COST = float(LAMP["brazier_cost"])
# ── V34 ── Djákninn: klukkan
BELL_SAFE_PX = 56.0
BELL_BRAZIER_PX = 30.0
BELL_RETRY_S = (9.0, 9.0, 7.0)


def brazier_cost(snap):
    """── V23 ── D: virkur kostnaður eldstæðis eftir rúnunum sem HUD sýnir (snap.runes):
    rún með `stat == "brazier_cost"` og `set` (Dagur) ræður; annars BRAZIER_COST."""
    cost = BRAZIER_COST
    for rid in getattr(snap, "runes", ()) or ():
        cfg = RUNES.get(rid) or {}
        if cfg.get("stat") == "brazier_cost" and "set" in cfg:
            cost = float(cfg["set"])
    return cost


DIRS8 = tuple((math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 360, 45))
DIRS16 = tuple((math.cos(math.radians(a)), math.sin(math.radians(a)))
               for a in range(0, 360, 22))
MOVE_ACTIONS = ("move_up", "move_down", "move_left", "move_right")
PRIORITY_KILL = ("tilberi", "kertasnikir")
# v3-b6: návígi stekkur (Dash, með i-frames) að verum sem næst annars aldrei á göngu:
# Skotta hörfar og Blinkar (heldur 100–160 px); Hverafugl er aðeins uppi í 1,2 s, kemur
# upp allt að 160 px frá Sunnu og bunan hans liggur eftir leiðinni að honum
DASH_TO = {"skotta": (40.0, 100.0), "hverafugl": (36.0, 110.0)}
SHADOW = "skuggabaldur"
DIAG = 1.4142
ATTACK_STATES = ("windup", "telegraph", "attack", "charge", "active", "slam", "hook", "cast")


# ══ Inntak: Action og lyklarnir ════════════════════
def _code(action):
    return pygame.key.key_code(KEYS[action][0])


class KeyState:
    """Það sem botinn heldur niðri (lyklar, LMB), staða músar og útgáfur sem bíða."""

    def __init__(self):
        self.moves = ()
        self.lmb = False
        self.mouse = (WINDOW[0] // 2, WINDOW[1] // 2)
        self.release = []           # [("k", kóði) | ("m", takki)] næsta ramma
        self.sent_codes = []        # allir lykilkóðar sem hafa farið niður (próf)
        self._codes = {}
        self.holds = ()             # ── V34 ── lyklar haldið niðri (E við klukkuna)

    def code(self, action):
        c = self._codes.get(action)
        if c is None:
            c = self._codes[action] = _code(action)
        return c


class Action:
    """Ein ákvörðun: hreyfing í 8 áttir (mengi af MOVE_ACTIONS), mið (heims-px), LMB haldið,
    RMB smellt, og lyklar sem ýtt er á einu sinni (dash, flare, interact, pick_1–3, confirm,
    pause, move_*)."""

    __slots__ = ("move", "aim", "lmb", "rmb", "taps", "keys", "hold")     # ── V34 ── hold

    def __init__(self, keys, move=(), aim=None, lmb=False, rmb=False, taps=(), hold=()):
        self.keys = keys
        self.move = tuple(move)
        self.aim = aim
        self.lmb = bool(lmb)
        self.rmb = bool(rmb)
        self.taps = tuple(taps)
        self.hold = tuple(hold)             # ── V34 ──

    def to_events(self, camera):
        """Sömu pygame-atburðir og lyklaborð og mús. `camera`: Camera (offset()) eða
        (ox, oy) í heims-px."""
        k = self.keys
        out = []
        for kind, code in k.release:
            if kind == "k":
                out.append(pygame.event.Event(pygame.KEYUP, key=code, mod=0, unicode="",
                                              scancode=0))
            else:
                out.append(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=k.mouse, button=code))
        k.release = []
        want = self.move
        for name in MOVE_ACTIONS:
            if name in k.moves and name not in want:
                out.append(pygame.event.Event(pygame.KEYUP, key=k.code(name), mod=0,
                                              unicode="", scancode=0))
        for name in MOVE_ACTIONS:
            if name in want and name not in k.moves:
                code = k.code(name)
                k.sent_codes.append(code)
                out.append(pygame.event.Event(pygame.KEYDOWN, key=code, mod=0, unicode="",
                                              scancode=0))
        k.moves = want
        if self.aim is not None:
            if hasattr(camera, "offset"):
                ox, oy = camera.offset()
            else:
                ox, oy = camera
            x = int(round((self.aim[0] - ox) * SCALE))
            y = int(round((self.aim[1] - oy) * SCALE))
            x = max(0, min(WINDOW[0] - 1, x))
            y = max(0, min(WINDOW[1] - 1, y))
            if (x, y) != k.mouse:
                k.mouse = (x, y)
                out.append(pygame.event.Event(pygame.MOUSEMOTION, pos=k.mouse, rel=(0, 0),
                                              buttons=(1 if k.lmb else 0, 0, 0)))
        if self.lmb and not k.lmb:
            k.lmb = True
            out.append(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=k.mouse, button=1))
        elif not self.lmb and k.lmb:
            k.lmb = False
            out.append(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=k.mouse, button=1))
        if self.rmb:
            out.append(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=k.mouse, button=3))
            k.release.append(("m", 3))
        for name in self.taps:
            code = k.code(name)
            k.sent_codes.append(code)
            out.append(pygame.event.Event(pygame.KEYDOWN, key=code, mod=0, unicode="",
                                          scancode=0))
            k.release.append(("k", code))
        # ── V34 ── lyklar haldið niðri (hold): KEYUP þegar sleppt, KEYDOWN þegar byrjað
        for name in k.holds:
            if name not in self.hold:
                out.append(pygame.event.Event(pygame.KEYUP, key=k.code(name), mod=0,
                                              unicode="", scancode=0))
        for name in self.hold:
            if name not in k.holds:
                code = k.code(name)
                k.sent_codes.append(code)
                out.append(pygame.event.Event(pygame.KEYDOWN, key=code, mod=0, unicode="",
                                              scancode=0))
        k.holds = self.hold
        return out


# ══ Leiðir yfir séð tiles ══════════════════════════
class Nav:
    """Kortið eins og leikmaður þekkir það: séð gólf-tiles (`floor.seen`) sem eru ekki
    veggir eða lokaðar hurðir. Dijkstra (8 áttir, ekki skáhallt fram hjá horni) með
    aukakostnaði á glóandi sprungum, svelli og við veggi (probe.py:333–360)."""

    def __init__(self):
        self.floor = None
        self.floor_key = None
        self.W = self.H = 0
        self.static_wall = None
        self.extra = None
        self.walk = None
        self.seen_n = -1
        self.blocked = None
        self.version = 0
        self._fields = {}
        self._from = None
        self.last_known_sync = -1e9

    def sync(self, snap, force=False):
        floor = snap.floor
        if snap.floor_key != self.floor_key or floor is not self.floor:
            self.floor = floor
            self.floor_key = snap.floor_key
            W, H = floor.w, floor.h
            self.W, self.H = W, H
            wall = bytearray(W * H)
            extra = [0.0] * (W * H)
            tiles = floor.tiles
            for y in range(H):
                row = tiles[y]
                for x in range(W):
                    t = row[x]
                    if t == 0 or x == 0 or y == 0 or x == W - 1 or y == H - 1:
                        wall[y * W + x] = 1
            for y in range(H):
                row = tiles[y]
                for x in range(W):
                    i = y * W + x
                    if wall[i]:
                        continue
                    t = row[x]
                    c = 0.0
                    if t == T_CRACK:
                        c += 3.0
                    elif t == T_ICE:
                        c += 0.6
                    if wall[i - 1] or wall[i + 1] or wall[i - W] or wall[i + W]:
                        c += 0.25
                    extra[i] = c
            self.static_wall = wall
            self.extra = extra
            self.seen_n = -1
            self.blocked = None
            self._fields = {}
            self._from = None
        blocked = frozenset(floor.blocked)
        n = len(floor.seen)
        changed = blocked != self.blocked
        if n != self.seen_n and (force or changed or snap.time_s - self.last_known_sync >= 0.4
                                 or self.seen_n < 0):
            changed = True
        if not changed:
            return
        self.blocked = blocked
        self.seen_n = n
        self.last_known_sync = snap.time_s
        W = self.W
        walk = bytearray(W * self.H)
        wall = self.static_wall
        for (x, y) in floor.seen:
            if 0 <= x < W and 0 <= y < self.H:
                i = y * W + x
                if not wall[i]:
                    walk[i] = 1
        for (x, y) in blocked:
            if 0 <= x < W and 0 <= y < self.H:
                walk[y * W + x] = 0
        self.walk = walk
        self.version += 1
        self._fields = {}
        self._from = None

    def idx(self, x, y):
        return int(y // TILE) * self.W + int(x // TILE)

    def known(self, i):
        return self.walk is not None and 0 <= i < len(self.walk) and self.walk[i] == 1

    def _dijkstra(self, sources):
        W = self.W
        walk = self.walk
        extra = self.extra
        n_all = len(walk)
        INF = 1e18
        dist = [INF] * n_all
        heap = []
        for s in sources:
            if 0 <= s < n_all:
                dist[s] = 0.0
                heap.append((0.0, s))
        heapq.heapify(heap)
        pop, push = heapq.heappop, heapq.heappush
        while heap:
            d, i = pop(heap)
            if d > dist[i]:
                continue
            e = walk
            for j, c in ((i + 1, 1.0), (i - 1, 1.0), (i + W, 1.0), (i - W, 1.0)):
                if e[j]:
                    nd = d + c + extra[j]
                    if nd < dist[j]:
                        dist[j] = nd
                        push(heap, (nd, j))
            r, l, dn, up = e[i + 1], e[i - 1], e[i + W], e[i - W]
            if r and dn and e[i + W + 1]:
                j = i + W + 1
                nd = d + DIAG + extra[j]
                if nd < dist[j]:
                    dist[j] = nd
                    push(heap, (nd, j))
            if l and dn and e[i + W - 1]:
                j = i + W - 1
                nd = d + DIAG + extra[j]
                if nd < dist[j]:
                    dist[j] = nd
                    push(heap, (nd, j))
            if r and up and e[i - W + 1]:
                j = i - W + 1
                nd = d + DIAG + extra[j]
                if nd < dist[j]:
                    dist[j] = nd
                    push(heap, (nd, j))
            if l and up and e[i - W - 1]:
                j = i - W - 1
                nd = d + DIAG + extra[j]
                if nd < dist[j]:
                    dist[j] = nd
                    push(heap, (nd, j))
        return dist

    def field(self, goal_i):
        """Fjarlægðarsvið frá goal (tile-vísir); geymt eftir útgáfu kortsins."""
        f = self._fields.get(goal_i)
        if f is None:
            if len(self._fields) > 10:
                self._fields = {}
            f = self._fields[goal_i] = self._dijkstra([goal_i])
        return f

    def from_tile(self, start_i):
        """Fjarlægðir frá tile Sunnu (geymt meðan hún er á sama tile og kortið óbreytt)."""
        if self._from is not None and self._from[0] == start_i:
            return self._from[1]
        d = self._dijkstra([start_i])
        self._from = (start_i, d)
        return d

    def nearest_known(self, i):
        """Næsti þekkti gólfreitur við i (i sjálfur ef þekktur)."""
        if self.known(i):
            return i
        W = self.W
        x0, y0 = i % W, i // W
        for r in range(1, 4):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    j = (y0 + dy) * W + (x0 + dx)
                    if self.known(j):
                        return j
        return i

    def center(self, i):
        W = self.W
        return ((i % W + 0.5) * TILE, (i // W + 0.5) * TILE)

    def frontier(self, dist):
        """Þekktir gólfreitir með óséðan nágranna (jaðar þess sem hefur sést), raðað
        eftir fjarlægð frá Sunnu: [(fjarlægð, vísir)]."""
        floor = self.floor
        seen = floor.seen
        W, H = self.W, self.H
        walk = self.walk
        out = []
        for (x, y) in seen:
            if not (0 < x < W - 1 and 0 < y < H - 1):
                continue
            i = y * W + x
            if not walk[i]:
                continue
            d = dist[i]
            if d >= 1e17:
                continue
            if (x + 1, y) not in seen or (x - 1, y) not in seen or \
                    (x, y + 1) not in seen or (x, y - 1) not in seen:
                out.append((d, i))
        out.sort()
        return out


# ══ Botinn ═════════════════════════════════════════
class Bot:
    def __init__(self, skill, weapon, rng):
        if skill not in SKILLS:
            raise ValueError(f"óþekkt færnistig {skill!r}")
        self.skill = skill
        self.cfg = SKILLS[skill]
        self.weapon = weapon
        self.profile = dict(PROFILES.get(weapon, DEFAULT_PROFILE))
        lmb = WEAPONS.get(weapon, {}).get("lmb", {})
        self.reach = float(lmb.get("range", 30))
        self.arc = float(lmb.get("arc", 90))
        self.proj_speed = float(lmb.get("speed", 0) or 0)
        self.rng = rng
        self.keys = KeyState()
        self.nav = Nav()
        from .policy import OverlayPolicy, WeaponTactics
        self.policy = OverlayPolicy(self)
        self.tactics = WeaponTactics(self)          # ── V28 ── vopn á slepptu og vörn
        self.replan_steps = max(1, int(round(self.cfg["replan_ms"] / (FIXED_DT * 1000.0))))
        self.reaction_s = self.cfg["reaction_ms"] / 1000.0
        # ── v3-b9 ── síðast séður staður telst skoðaður innan þessarar fjarlægðar (px)
        self.seen_reached_px = max(SEEN_REACHED_PX, 0.5 * SPEED * self.replan_steps * FIXED_DT
                                   + SEEN_REACHED_SLACK_PX)
        self.last_step = -10 ** 9
        self.step = 0
        self.cont = Action(self.keys)
        # minni botsins
        self.rolls = {}             # lykill hættu -> (tekur ekki eftir, heldur áfram)
        self.target_key = None
        self.goal = None            # (x, y)
        self.goal_kind = None
        self.goal_key = None
        self.goal_until = -1.0
        self.no_path = False
        self.visited_merchant = set()
        self.ignored = set()        # hlutir sem E nær ekki til (annar hlutur á sama stað)
        self.blocked_prop = None
        self.blocked_t = 0.0
        self.last_seen = {}         # lykill veru -> (x, y, tími) í bardaga
        self.fight_room = -1
        self.fight_t0 = 0.0
        self.sweep_i = 0
        self.fight_lost = None      # ── v3-b6 ── (x, y, tími, lykill, fjarlægð) skotmarks bardaga
        self.lost_target = None     # ── v3-b6 ── (x, y, tími) veru utan bardaga sem sást síðast
        self.sweep_key = None       # ── v3-b6 ── (herbergi, punktur) leitarinnar og upphaf hans
        self.sweep_t = 0.0
        self.interact_step = -10 ** 9
        self.jiggle_until = -1.0
        self.jiggle_dir = None
        self.stall_t = 0.0
        self.stall_pos = None
        self.dash_forgot = {}
        self.boss_flare_t = -10.0
        self.prog_goal = None       # framvinda að markmiði leiðar (sveiflast botinn?)
        self.prog_best = 1e18
        self.prog_t = 0.0
        # ── v3-b6 ── stöðnunarbrjótur (sjá _fight_stalled)
        self.stall_fight = -1           # herbergið sem er fylgst með
        self.stall_prog_t = 0.0         # síðasta framvinda sem sást (s)
        self.stall_hp = None            # líf Sunnu síðast
        self.stall_seen_hp = {}         # lykill veru -> hp-hlutfall síðast séð
        self.chasing = False
        self.chase_visited = set()      # leitarreitir herbergisins sem Sunna hefur staðið á
        # ── v3-b9 ── staðir (tile) þar sem vera QUICK_SHOT hefur sést uppi í bardaganum
        self.quick_room = -1
        self.quick_spots = set()
        self._watch_cache = None        # (lykill, varðstaður) sjá _watch_spot
        self.mode = "start"
        # ── V34 ── klukka Djáknans
        self.bell_hold = False
        self.bell_fell = False
        self.bell_retry_t = -1.0

    # ── Viðmótið ──────────────────────────────────
    def wants_snapshot(self, step):
        return step - self.last_step >= self.replan_steps

    def decide(self, snap):
        if snap is None:
            return self._continue()
        self.step = snap.step
        if snap.overlay is not None:
            act = self.policy.decide(snap)
            self.cont = Action(self.keys, aim=None, lmb=False)
            return act
        self.policy.reset()
        p = snap.player
        if p is None or p.dead:
            self.cont = Action(self.keys)
            return self.cont
        self.last_step = snap.step
        act = self._think(snap)
        self.cont = Action(self.keys, move=act.move, aim=None, lmb=act.lmb,
                           hold=act.hold)       # ── V34 ──
        return act

    def _continue(self):
        c = self.cont
        return Action(self.keys, move=c.move, aim=None, lmb=c.lmb, hold=c.hold)   # ── V34 ──

    # ── Hættur ────────────────────────────────────
    def _roll(self, key):
        r = self.rolls.get(key)
        if r is None:
            miss = self.rng.random() < self.cfg["miss"]
            greedy = self.rng.random() < self.cfg["greedy"]
            r = self.rolls[key] = (miss, greedy)
            if len(self.rolls) > 4000:
                self.rolls = {key: r}
        return r

    def _noticed(self, threats):
        """Hættur sem botinn hefur tekið eftir: sést nógu lengi (viðbragðstími) og ekki
        „misst af“ (líkur `miss`). Gjarðir og skot sjást alltaf (viðvörunin var á undan)."""
        out = []
        react = self.reaction_s
        for t in threats:
            if t.shape != "ring" and t.age < react - 1e-9 and t.t_left > 0.0:
                continue
            if self._roll(t.key)[0]:
                continue
            out.append(t)
        return out

    @staticmethod
    def _hits_any(threats, x, y, r, horizon=None):
        for t in threats:
            if horizon is not None and t.t_left > horizon:
                continue
            if hits(t, x, y, r):
                return t
        return None

    def _clear(self, floor, ax, ay, bx, by, r=PR + 0.5):
        dx, dy = bx - ax, by - ay
        n = max(1, int(math.hypot(dx, dy) / 3))
        wall = floor.is_wall
        for i in range(1, n + 1):
            f = i / n
            if circle_hits_wall(wall, ax + dx * f, ay + dy * f, r):
                return False
        return True

    def _dodge(self, snap, threats, attacking):
        """(stefna, dash) ef Sunna er í hættusvæði sem hún forðast, annars None."""
        p = snap.player
        x, y = p.x, p.y
        rr = PR + DANGER_MARGIN
        inside = []
        for t in threats:
            if t.shape == "ring":
                if self._ring_close(t, x, y):
                    inside.append(t)
                continue
            if hits(t, x, y, rr):
                if attacking and not t.soft and self._roll(t.key)[1]:
                    continue        # heldur áfram að ráðast á (líkur greedy)
                inside.append(t)
        if not inside:
            return None
        hard = [t for t in inside if not t.soft]
        rings = [t for t in hard if t.shape == "ring"]
        floor = snap.floor
        if rings and p.can_dash:
            # Gjörð nálgast: Dash í gegnum hana (i-frames), í átt að miðju hennar
            t = rings[0]
            dx, dy = t.a[0] - x, t.a[1] - y
            n = math.hypot(dx, dy) or 1.0
            return ((dx / n, dy / n), self._may_dash(t.key))
        tmin = min((t.t_left for t in hard), default=9.0)
        best = None
        for dx, dy in DIRS16:
            for s in range(6, 96, 6):
                cx, cy = x + dx * s, y + dy * s
                if circle_hits_wall(floor.is_wall, cx, cy, PR):
                    break
                bad = False
                for t in threats:
                    if t.shape == "ring":
                        continue
                    if hits(t, cx, cy, rr):
                        bad = True
                        break
                if not bad:
                    pen = s + (8 if self._crack(floor, cx, cy) else 0)
                    if best is None or pen < best[0]:
                        best = (pen, s, (dx, dy))
                    break
        if best is None:
            return ((0.0, 0.0), False) if not hard else (self._away(snap, hard), False)
        _, s, d = best
        if not hard:
            return (d, False)
        walk_s = s / max(1.0, p.speed)
        if walk_s <= tmin - 0.03:
            return (d, False)
        # Gangan dugar ekki: Dash (i-frames) ef hægt
        if p.can_dash and self._may_dash(hard[0].key):
            dash = None
            for ddx, ddy in DIRS8:
                cx, cy = x + ddx * DASH_PX, y + ddy * DASH_PX
                if not self._clear(floor, x, y, cx, cy, PR):
                    continue
                if self._hits_any([t for t in threats if t.shape != "ring"], cx, cy, rr):
                    if self.cfg["dash"] != "through":
                        continue
                    pen = 200.0
                else:
                    pen = 0.0
                ang = abs(math.degrees(math.atan2(ddx * d[1] - ddy * d[0],
                                                  ddx * d[0] + ddy * d[1])))
                pen += ang
                if dash is None or pen < dash[0]:
                    dash = (pen, (ddx, ddy))
            if dash is not None and (tmin <= DASH_S + DASH_IFRAMES_S or dash[0] < 200):
                return (dash[1], True)
        return (d, False)

    def _may_dash(self, key):
        mode = self.cfg["dash"]
        if mode != "panic":
            return True
        r = self.dash_forgot.get(key)
        if r is None:
            r = self.dash_forgot[key] = self.rng.random() < self.cfg["dash_forget"]
            if len(self.dash_forgot) > 2000:
                self.dash_forgot = {key: r}
        return not r

    @staticmethod
    def _ring_close(t, x, y):
        """Gjörð sem nær Sunnu innan 0,22 s (eða er á henni)."""
        cx, cy, rad, thick, speed, mx = t.a
        d = math.hypot(x - cx, y - cy)
        edge = rad + thick / 2 + PR + 1.0
        if d < rad - thick / 2 - PR - 1.0:
            return False                    # gjörðin er komin fram hjá
        if mx > 0 and d > mx + thick / 2 + PR + 1.0:
            return False                    # nær aldrei svona langt
        if d <= edge:
            return True
        if speed <= 0:
            return False
        return (d - edge) / speed <= 0.22

    def _away(self, snap, hard):
        p = snap.player
        ax = ay = 0.0
        for t in hard:
            dx, dy = p.x - t.a[0], p.y - t.a[1]
            n = math.hypot(dx, dy) or 1.0
            ax += dx / n
            ay += dy / n
        n = math.hypot(ax, ay)
        if n <= 1e-9:
            return (1.0, 0.0)
        return (ax / n, ay / n)

    @staticmethod
    def _crack(floor, x, y):
        tx, ty = int(x // TILE), int(y // TILE)
        return floor.in_bounds(tx, ty) and floor.tiles[ty][tx] == T_CRACK

    # ── Hreyfing ──────────────────────────────────
    def _sim_move(self, floor, x, y, dx, dy, frames):
        q = move_circle(floor.is_wall, (x, y), PR, (dx * SPEED * FIXED_DT * frames,
                                                     dy * SPEED * FIXED_DT * frames))[0]
        return q.x, q.y

    def _choose_dir(self, snap, desired, threats):
        """Átt (af 8) næst óskinni sem fer ekki inn í hættu og helst ekki á sprungu."""
        p = snap.player
        floor = snap.floor
        x, y = p.x, p.y
        if desired is None or math.hypot(*desired) < 0.15:
            if self._crack(floor, x, y):
                desired = (1.0, 0.0)
            else:
                return None
        n = math.hypot(*desired)
        ux, uy = desired[0] / n, desired[1] / n
        rr = PR + DANGER_MARGIN
        live = [t for t in threats if t.shape != "ring"]
        in_now = self._hits_any(live, x, y, rr) is not None
        best, bs = None, -1e9
        full = SPEED * FIXED_DT * 4
        for dx, dy in DIRS8:
            qx, qy = self._sim_move(floor, x, y, dx, dy, 4)
            prog = math.hypot(qx - x, qy - y) / full
            if prog < 0.3:
                s = -2.0
            else:
                s = ((qx - x) * ux + (qy - y) * uy) / (full * 1.0)
            if live and not in_now:
                ax, ay = x + dx * SPEED * 0.25, y + dy * SPEED * 0.25
                t = self._hits_any(live, ax, ay, rr, horizon=0.6)
                if t is not None:
                    s -= 1.0 if t.soft else 5.0
            if self._crack(floor, x + dx * 10, y + dy * 10) and not self._crack(floor, x, y):
                s -= CRACK_STEP_PENALTY
            if s > bs:
                best, bs = (dx, dy), s
        if bs < -1.0:
            return None
        return best

    @staticmethod
    def _moves(d):
        if d is None:
            return ()
        dx, dy = d
        out = []
        if dx > 0.3:
            out.append("move_right")
        elif dx < -0.3:
            out.append("move_left")
        if dy > 0.3:
            out.append("move_down")
        elif dy < -0.3:
            out.append("move_up")
        return tuple(out)

    def _steer(self, snap, gx, gy):
        """Stefna að (gx, gy) eftir fjarlægðarsviðinu (hermt skref; probe.py `_steer_path`)."""
        p = snap.player
        nav = self.nav
        floor = snap.floor
        x, y = p.x, p.y
        if math.hypot(gx - x, gy - y) < 2.0:
            return None
        if math.hypot(gx - x, gy - y) < 2 * TILE and self._clear(floor, x, y, gx, gy, PR):
            return (gx - x, gy - y)
        goal_i = nav.nearest_known(nav.idx(gx, gy))
        field = nav.field(goal_i)
        here = self._potential(field, x, y)
        self._watch_progress(snap, goal_i, here)
        if here >= 1e17:
            # Óþekkt leið: beint ef sést, annars ekkert
            if self._clear(floor, x, y, gx, gy, PR):
                return (gx - x, gy - y)
            self.no_path = True
            return (gx - x, gy - y)
        best, bv = None, here - 0.02
        for dx, dy in DIRS8:
            qx, qy = self._sim_move(floor, x, y, dx, dy, 6)
            v = self._potential(field, qx, qy)
            if self._crack(floor, qx, qy):
                v += 0.15
            if v < bv:
                best, bv = (dx, dy), v
        if best is None:
            return (gx - x, gy - y)
        return best

    def _watch_progress(self, snap, goal_i, here):
        """Lækkar fjarlægðin að markinu ekki um tile á PATH_STALL_S (botinn sveiflast við
        horn eða sprungu): hnikað í handahófsátt (slembi botsins) í smástund."""
        now = snap.time_s
        if goal_i != self.prog_goal:
            self.prog_goal, self.prog_best, self.prog_t = goal_i, here, now
            return
        if here < self.prog_best - 0.75:
            self.prog_best, self.prog_t = here, now
            return
        if now - self.prog_t > PATH_STALL_S:
            align = self._align_dir(snap, goal_i) if self.chasing else None
            # ── v3-b6 ── í eltingarham: að miðju næsta reits leiðarinnar (inn í eins tile
            # breið göng, sem átta áttir og hermt skref hitta ekki), annars handahófsátt
            self.jiggle_dir = align if align is not None else DIRS8[self.rng.randrange(8)]
            self.jiggle_until = now + STUCK_JIGGLE_S
            self.prog_t = now
            self.prog_best = here

    def _align_dir(self, snap, goal_i):
        """── v3-b6 ── Stefna (einingarvigur) að miðju reitsins ALIGN_AHEAD skrefum framar á
        sviðinu (nágranni næst markinu, ská eins og í Dijkstra), eða None ef leið er óþekkt.
        Markið framar gerir stefnuna nær samsíða göngum, svo Sunna rennur inn í eins tile
        breið göng í stað þess að sveiflast fyrir framan þau (átta áttir, gróft skref)."""
        nav = self.nav
        p = snap.player
        field = nav.field(goal_i)
        W = nav.W
        i = nav.idx(p.x, p.y)
        if not (0 <= i < len(field)) or field[i] >= 1e17:
            return None
        cur = i
        for _ in range(ALIGN_AHEAD):
            nxt = cur
            for j in (cur + 1, cur - 1, cur + W, cur - W):
                if nav.known(j) and field[j] < field[nxt]:
                    nxt = j
            # ská-skref eins og Dijkstra sviðsins (báðir hliðarreitir gengir): annars er reitur
            # sem náðist á ská staðbundið lágmark og Sunna sveiflast í honum
            for dx, dy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                j = cur + dy * W + dx
                if (nav.known(j) and nav.known(cur + dx) and nav.known(cur + dy * W)
                        and field[j] < field[nxt]):
                    nxt = j
            if nxt == cur:
                break
            cur = nxt
        cx, cy = nav.center(cur)
        dx, dy = cx - p.x, cy - p.y
        L = math.hypot(dx, dy)
        if L < 0.5:
            return None
        return (dx / L, dy / L)

    def _potential(self, field, x, y):
        W = self.nav.W
        wall = self.nav.static_wall
        tx, ty = int(x // TILE), int(y // TILE)
        best = 1e18
        n = len(field)
        for oy in (-1, 0, 1):
            for ox in (-1, 0, 1):
                i = (ty + oy) * W + (tx + ox)
                if i < 0 or i >= n:
                    continue
                if ox and oy and wall is not None:
                    # ── v3-b6 ── ská-nágranni handan horns (veggur á öðrum hvorum
                    # hliðarreitnum) telst ekki: annars virðist hornið sjálft nær markinu og
                    # botinn hjakkar í skoti (t.d. við klett Hólms)
                    a, b = ty * W + tx + ox, (ty + oy) * W + tx
                    if 0 <= a < n and 0 <= b < n and (wall[a] or wall[b]):
                        continue
                d = field[i]
                if d >= 1e17:
                    continue
                cx, cy = (tx + ox + 0.5) * TILE, (ty + oy + 0.5) * TILE
                v = d + math.hypot(x - cx, y - cy) / TILE
                if v < best:
                    best = v
        return best

    def path_dist(self, snap, x, y):
        nav = self.nav
        start = nav.idx(snap.player.x, snap.player.y)
        if not nav.known(start):
            start = nav.nearest_known(start)
        dist = nav.from_tile(start)
        i = nav.nearest_known(nav.idx(x, y))
        if 0 <= i < len(dist):
            d = dist[i]
            return None if d >= 1e17 else d
        return None

    # ── Hugsunin ──────────────────────────────────
    def _think(self, snap):
        self.bell_hold = False                                  # ── V34 ──
        p = snap.player
        self.nav.sync(snap)
        self.no_path = False if snap.time_s >= self.goal_until else self.no_path
        threats = self._noticed(snap.threats)
        targets = self._targets(snap)
        tgt = self._pick_target(snap, targets)
        if self._fight_stalled(snap):                   # ── v3-b6 ── stöðnunarbrjótur
            return self._chase(snap, targets, threats)
        self.target_key = tgt.key if tgt is not None else None
        in_range = tgt is not None and self._in_reach(snap, tgt)
        taps = []
        # ── 1. lifa ──
        dodge = self._dodge(snap, threats, attacking=in_range)
        flare = self._want_flare(snap, targets)
        if flare:
            taps.append("flare")
        # ── 2–4. markmið ──
        desired, goal_prop = self._goal_vector(snap, tgt, targets, threats)
        move_dir = None
        if dodge is not None:
            move_dir, dash = dodge
            if dash:
                taps.append("dash")
        else:
            if self.jiggle_until > snap.time_s and self.jiggle_dir is not None:
                move_dir = self.jiggle_dir
            else:
                move_dir = self._choose_dir(snap, desired, threats)
            # ── v3-b6 ── návígi stekkur líka að verum DASH_TO (aðdragandi þeirra stöðvar
            # ekki: Kuldaský Skottu meiðir ekki og Dash hefur i-frames gegn bunu Hverafugls)
            kiter = (tgt is not None and getattr(tgt, "kind", None) in DASH_TO
                     and self.profile["kind"] == "melee")
            if (tgt is not None and (self.profile["dash_gap"] or kiter) and p.can_dash
                    and self.cfg["dash"] != "panic"):
                d = math.hypot(tgt.x - p.x, tgt.y - p.y)
                lo_d, hi_d = DASH_TO[tgt.kind] if kiter else (50.0, 90.0)
                if lo_d < d < hi_d and (kiter or tgt.state not in ATTACK_STATES):
                    if self._clear(snap.floor, p.x, p.y, tgt.x, tgt.y):
                        mx, my = tgt.x - p.x, tgt.y - p.y
                        move_dir = (mx / d, my / d)
                        taps.append("dash")
        self._track_stall(snap, move_dir)
        # ── árásir ──
        aim = None
        lmb = False
        rmb = False
        if tgt is not None:
            aim, lmb = self._attack(snap, tgt)
            special = self._want_special(snap, tgt, targets)
            if special is not None:
                aim, rmb = special, True
        if goal_prop is not None and goal_prop.kind == "barrel" and self.profile["kind"] == "melee":
            # tunna innan seilingar: sveifla á hana (E nær kannski öðrum hlut)
            if math.hypot(goal_prop.x - p.x, goal_prop.y - p.y) <= self.reach - 4 \
                    and p.primary_cd_ms <= 0 and tgt is None:
                aim, lmb = (goal_prop.x, goal_prop.y), True
        if aim is None and tgt is not None:
            aim = (tgt.x, tgt.y)
        # ── E ── (nær E ekki til hlutarins, t.d. stigi á sama stað: hætt við hann)
        if goal_prop is not None and snap.prompt != goal_prop.key and \
                math.hypot(goal_prop.x - p.x, goal_prop.y - p.y) <= INTERACT_PX + 2.0:
            if self.blocked_prop != goal_prop.key:
                self.blocked_prop, self.blocked_t = goal_prop.key, snap.time_s
            elif goal_prop.kind == "stairs":
                # Stiginn er aldrei gefinn upp: E notar hlutinn sem er ofan á honum fyrst
                if snap.prompt >= 0 and snap.step - self.interact_step >= INTERACT_COOLDOWN_STEPS:
                    taps.append("interact")
                    self.interact_step = snap.step
            elif snap.time_s - self.blocked_t > PROP_GIVE_UP_S:
                self.ignored.add(goal_prop.key)
                self.goal_until = -1.0
                self.blocked_prop = None
        else:
            self.blocked_prop = None
        if goal_prop is not None and snap.prompt == goal_prop.key \
                and snap.step - self.interact_step >= INTERACT_COOLDOWN_STEPS:
            if goal_prop.kind != "brazier" or p.oil >= brazier_cost(snap) + 1:
                taps.append("interact")
                self.interact_step = snap.step
                if goal_prop.kind == "merchant":
                    self.visited_merchant.add((snap.floor_key, goal_prop.key))
        act = Action(self.keys, move=self._moves(move_dir), aim=aim, lmb=lmb, rmb=rmb,
                     taps=taps)
        if self.bell_hold and snap.boss_fight:                  # ── V34 ── E haldið við klukkuna
            act.taps = tuple(t for t in act.taps if t != "interact")
            act.hold = ("interact",)
            act.move = ()
        return self.tactics.adjust(snap, tgt, targets, threats, act)    # ── V28 ──

    # ── v3-b6 · stöðnunarbrjótur ──────────────────
    def _fight_stalled(self, snap):
        """True meðan botinn er í eltingarham: læstur bardagi (ekki Boss) þar sem ekkert
        hefur sést gerast í CHASE_AFTER_S. Framvinda er aðeins það sem leikmaður sér: Sunna
        missir líf, eða líflína veru sem sést lækkar. Hamurinn hættir við fyrstu framvindu
        og þegar bardaganum lýkur."""
        if snap.fight_room < 0 or snap.boss_fight or snap.player is None:
            self.stall_fight = -1
            self.chasing = False
            return False
        p = snap.player
        now = snap.time_s
        if self.stall_fight != snap.fight_room:
            self.stall_fight = snap.fight_room
            self.stall_prog_t = now
            self.stall_hp = p.hp
            self.stall_seen_hp = {}
            self.chase_visited = set()
            self.chasing = False
            return False
        prog = self.stall_hp is not None and p.hp < self.stall_hp
        self.stall_hp = p.hp
        seen = self.stall_seen_hp
        for c in snap.creatures:
            if c.hp_frac < 0:
                continue
            old = seen.get(c.key)
            if old is not None and c.hp_frac < old - 1e-6:
                prog = True
            seen[c.key] = c.hp_frac
        if prog:
            self.stall_prog_t = now
            if self.chasing:
                self.chasing = False
                self.chase_visited = set()
            return False
        if now - self.stall_prog_t >= CHASE_AFTER_S:
            self.chasing = True
        return self.chasing

    def _chase_goal(self, snap, targets):
        """(x, y, skotmark eða None): næsta vera sem sést (stysta leið), annars staðurinn þar
        sem vera sást síðast eða steinn kom frá (aðeins staðir sem leið er að á þekktu
        korti), annars óséður hluti herbergisins, annars næsti leitarreitur herbergisins sem
        Sunna hefur ekki staðið á (reit fyrir reit)."""
        p = snap.player
        now = snap.time_s
        for t in snap.threats:                  # steinn ósýnilegrar skyttu (sjá _sweep)
            if t.source != "projectile" or t.speed <= 0:
                continue
            ax, ay, bx, by = t.a[0], t.a[1], t.a[2], t.a[3]
            L = math.hypot(bx - ax, by - ay)
            if L >= 1e-6:
                self.last_seen[("shot", t.key)] = (ax - (bx - ax) / L * SHOT_BACK_PX,
                                                   ay - (by - ay) / L * SHOT_BACK_PX, now)
        best = None
        for c in targets:
            d = self.path_dist(snap, c.x, c.y)
            if d is None:
                continue                        # sést en engin þekkt leið: leitað að henni
            if best is None or d < best[0]:
                best = (d, c)
        if best is not None:
            return best[1].x, best[1].y, best[1]
        recent = None
        for key, v in list(self.last_seen.items()):
            x, y, t = v[0], v[1], v[2]
            if now - t > CHASE_MEMORY_S:
                continue
            if math.hypot(x - p.x, y - p.y) < self.seen_reached_px:
                # ── v3-b9 ── staðurinn hefur verið skoðaður: gleymdur (eins og í _sweep),
                # annars togast botinn á milli hans og næsta markmiðs þar til minnið rennur út
                del self.last_seen[key]
                continue
            if recent is not None and t <= recent[2]:
                continue
            if self.path_dist(snap, x, y) is None:
                continue                        # engin þekkt leið: ekki markmið
            recent = (x, y, t)
        if recent is not None:
            return recent[0], recent[1], None
        room = next((r for r in snap.rooms if r.index == snap.fight_room), None)
        if room is None:
            return None
        front = self._room_frontier(snap, room)
        if front is not None:
            return front[0], front[1], None
        nav = self.nav
        here = (int(p.x // TILE), int(p.y // TILE))
        cells = []
        for ty in range(room.y + 1, room.y + room.h, CHASE_GRID):
            for tx in range(room.x + 1, room.x + room.w, CHASE_GRID):
                i = nav.nearest_known(ty * nav.W + tx)
                if nav.known(i):
                    cells.append((i % nav.W, i // nav.W))
        for c in cells:
            if abs(c[0] - here[0]) <= 1 and abs(c[1] - here[1]) <= 1:
                self.chase_visited.add(c)
        todo = [c for c in cells if c not in self.chase_visited]
        if not todo:
            self.chase_visited = set()
            todo = cells
        near = None
        for c in todo:
            gx, gy = (c[0] + 0.5) * TILE, (c[1] + 0.5) * TILE
            d = self.path_dist(snap, gx, gy)
            if d is not None and (near is None or d < near[0]):
                near = (d, gx, gy)
        return (near[1], near[2], None) if near is not None else None

    def _chase_dir(self, snap, goal_i):
        """── v3-b6 ── Átt af átta sem lækkar mætti sviðsins mest eftir eitt ákvörðunarbil
        botsins (replan_steps ramma, minnst 6), eða None ef leið er óþekkt eða engin átt
        kemst nær."""
        nav = self.nav
        p = snap.player
        field = nav.field(goal_i)
        here = self._potential(field, p.x, p.y)
        if here >= 1e17:
            return None
        frames = max(6, self.replan_steps)
        best, bv = None, here - 0.05
        for dx, dy in DIRS8:
            qx, qy = self._sim_move(snap.floor, p.x, p.y, dx, dy, frames)
            v = self._potential(field, qx, qy)
            if v < bv:
                best, bv = (dx, dy), v
        return best

    def _chase(self, snap, targets, threats):
        """Eltingarhamur: stysta leið að markinu úr _chase_goal, engin fjarlægðarbönd,
        hörfun né undanbrögð; slær eða skýtur þegar færi gefst; Dash til að loka bili;
        hnikað ef Sunna situr föst."""
        p = snap.player
        goal = self._chase_goal(snap, targets)
        tgt = goal[2] if goal is not None else None
        if tgt is None and targets:                 # sést en engin leið: samt slegið/skotið
            tgt = min(targets, key=lambda c: math.hypot(c.x - p.x, c.y - p.y))
        self.target_key = tgt.key if tgt is not None else None
        move_dir = None
        taps = []
        if goal is not None:
            if self.jiggle_until > snap.time_s and self.jiggle_dir is not None:
                move_dir = self.jiggle_dir
            else:
                gx, gy = goal[0], goal[1]
                v = None
                if not (math.hypot(gx - p.x, gy - p.y) < 2 * TILE
                        and self._clear(snap.floor, p.x, p.y, gx, gy, PR)):
                    # eftir sviðinu, hermt yfir heilt ákvörðunarbil (rennur með horni inn í
                    # eins tile göng sem stutt hermt skref sér ekki)
                    v = self._chase_dir(snap, self.nav.nearest_known(self.nav.idx(gx, gy)))
                if v is not None:
                    move_dir = v
                else:
                    v = self._steer(snap, gx, gy)
                    if v is not None:
                        move_dir = self._choose_dir(snap, v, ())
            if tgt is not None and p.can_dash and self.cfg["dash"] != "panic":
                d = math.hypot(tgt.x - p.x, tgt.y - p.y)
                if (CHASE_DASH_PX[0] < d < CHASE_DASH_PX[1]
                        and self._clear(snap.floor, p.x, p.y, tgt.x, tgt.y)):
                    move_dir = ((tgt.x - p.x) / d, (tgt.y - p.y) / d)
                    taps.append("dash")
        self._track_stall(snap, move_dir)
        aim, lmb, rmb = None, False, False
        if tgt is not None:
            aim, lmb = self._attack(snap, tgt)
            special = self._want_special(snap, tgt, targets)
            if special is not None:
                aim, rmb = special, True
            if aim is None:
                aim = (tgt.x, tgt.y)
        act = Action(self.keys, move=self._moves(move_dir), aim=aim, lmb=lmb, rmb=rmb,
                     taps=taps)
        return self.tactics.adjust(snap, tgt, targets, threats, act)

    def _track_stall(self, snap, move_dir):
        """Hreyfist Sunna ekki þótt hún reyni (fast við horn): hnikað í 0,6 s."""
        p = snap.player
        if move_dir is None:
            self.stall_t = snap.time_s
            self.stall_pos = (p.x, p.y)
            return
        if self.stall_pos is None or math.hypot(p.x - self.stall_pos[0],
                                                p.y - self.stall_pos[1]) > 6.0:
            self.stall_pos = (p.x, p.y)
            self.stall_t = snap.time_s
            return
        if snap.time_s - self.stall_t > 1.5:
            self.jiggle_dir = DIRS8[self.rng.randrange(8)]
            self.jiggle_until = snap.time_s + STUCK_JIGGLE_S
            self.stall_t = snap.time_s
            self.nav.sync(snap, force=True)

    # ── Skotmörk ──────────────────────────────────
    def _targets(self, snap):
        p = snap.player
        out = []
        fight = snap.fight_room
        boss = snap.boss
        for c in snap.creatures:
            if c.kind == SHADOW:
                continue
            if c.eyes_only and self.cfg["eyes"] == "none":
                continue
            if fight >= 0:
                if c.fight or c.room == fight or snap.boss_fight:
                    out.append(c)
                    continue
            d = math.hypot(c.x - p.x, c.y - p.y)
            if snap.boss_fight:
                out.append(c)
            elif (c.room == snap.room or c.room < 0) and d <= ENGAGE_PX:
                out.append(c)
            elif d <= 60.0:
                out.append(c)
        if boss is not None and snap.boss_fight and not boss.hidden and not boss.dead \
                and not (boss.eyes_only and self.cfg["eyes"] == "none"):
            out.append(boss)
        if fight >= 0:
            now = snap.time_s
            if self.quick_room != fight:                # ── v3-b9 ──
                self.quick_room = fight
                self.quick_spots = set()
            for c in out:
                self.last_seen[c.key] = (c.x, c.y, now)
                if getattr(c, "kind", None) in QUICK_SHOT:
                    self.quick_spots.add((int(c.x // TILE), int(c.y // TILE)))
        return out

    def _pick_target(self, snap, targets):
        p = snap.player
        best, bs = None, 1e18
        for e in targets:
            d = math.hypot(e.x - p.x, e.y - p.y)
            score = d
            kind = getattr(e, "kind", None)
            if isinstance(e, tuple) and hasattr(e, "boss_id"):
                kind = e.boss_id
                score += 30.0               # synir og verur fyrst ef þær eru nærri
                if e.invulnerable or e.shielded:
                    score += 400.0
            else:
                if getattr(e, "loot", False) or kind in PRIORITY_KILL:
                    score -= 45.0
                elif getattr(e, "shooter", False):
                    score -= 25.0
                if getattr(e, "invulnerable", False):
                    score += 60.0
            if e.key == self.target_key:
                score -= 15.0
            if score < bs:
                best, bs = e, score
        return best

    def _enemy_reach(self, kind):
        cfg = ENEMIES.get(kind, {})
        r = cfg.get("hit_range")
        if r is None:
            return DEFAULT_ENEMY_REACH
        return float(r)

    def _band(self, snap, tgt):
        """(lo, hi): fjarlægð frá miðju skotmarks sem vopnið vill halda."""
        prof = self.profile
        rad = tgt.radius
        if prof["kind"] == "ranged":
            lo, hi = prof["lo"], prof["hi"]
            if "quick_hi" in prof and getattr(tgt, "kind", None) in QUICK_SHOT:
                # ── v3-b9 ── uppi í 1,2 s: skotið af stuttu færi (stutt skot hittir áður en
                # veran stingur sér, og miðskekkjan munar minna)
                danger = self._enemy_reach(tgt.kind) + PR + 1.5
                lo = max(prof["quick_lo"], danger)
                return lo, max(prof["quick_hi"], lo + 3.0)
            if self.cfg["eyes"] == "none" and not hasattr(tgt, "boss_id"):
                # v3-b5: sér ekki augu í myrkri (byrjandi), svo hörfar ekki með veruna út úr
                # eigin ljóshring (lamp_radius, sem leikmaðurinn sér á skjánum): annars
                # hverfur hún, botinn gengur að síðasta stað, lýsir hana og hörfar aftur.
                sight = snap.player.lamp_radius - BLIND_SIGHT_MARGIN_PX
                danger = self._enemy_reach(tgt.kind) + PR + 1.5
                lo = max(min(lo, sight), danger)
                hi = max(hi, lo + 3.0)
            return lo, hi
        reach = self.reach + rad - 2.0
        if hasattr(tgt, "boss_id"):
            lo, hi = reach - 10.0, reach - 2.0
            near = (max(rad + PR + 2.0, lo), hi)
            if tgt.boss_id == "jolakottur":
                # Kötturinn: haldið frá meðan hann gengur í hring og miðar (Stökkið lendir
                # þá rétt hjá), sótt að honum þegar hann jafnar sig.
                if tgt.state == "recover" or (tgt.state == "active" and tgt.pattern == "claw"):
                    return near
                return JOLA_WAIT_BAND
            return near
        danger = self._enemy_reach(tgt.kind) + PR + 1.5
        lo = max(prof["lo"] + (rad - 6.0), danger)
        hi = max(prof["hi"] + (rad - 6.0), lo + 3.0)
        hi = min(hi, reach - 1.0)
        if lo > hi - 2.0:
            lo = hi - 3.0
        return lo, hi

    def _in_reach(self, snap, tgt):
        p = snap.player
        d = math.hypot(tgt.x - p.x, tgt.y - p.y)
        if self.profile["kind"] == "ranged":
            return d <= WEAPONS.get(self.weapon, {}).get("lmb", {}).get("range", 190) - 10
        return d <= self.reach + tgt.radius - 1.0

    def _attack(self, snap, tgt):
        """(mið, LMB haldið) gegn skotmarki."""
        p = snap.player
        floor = snap.floor
        d = math.hypot(tgt.x - p.x, tgt.y - p.y)
        tx, ty = tgt.x, tgt.y
        if self.profile["kind"] == "ranged" and self.proj_speed > 0:
            t = d / self.proj_speed
            tx, ty = tgt.x + tgt.vx * t, tgt.y + tgt.vy * t
        if getattr(tgt, "invulnerable", False) or getattr(tgt, "shielded", False):
            return (tx, ty), False
        ang = math.atan2(ty - p.y, tx - p.x)
        sigma = self.cfg["aim_sigma_deg"]
        if sigma > 0:
            ang += math.radians(self.rng.gauss(0.0, sigma))
        dist = max(20.0, d)
        aim = (p.x + math.cos(ang) * dist, p.y + math.sin(ang) * dist)
        if not self._in_reach(snap, tgt):
            return aim, False
        if not has_los(floor.is_wall, (p.x, p.y), (tgt.x, tgt.y)):
            return aim, False
        return aim, True

    def _want_special(self, snap, tgt, targets):
        """Mið sérárásar (RMB) eða None."""
        p = snap.player
        kind = self.profile["rmb"]
        if kind == "none" or p.secondary_cd_ms > 0:
            return None
        if p.oil < p.special_cost + OIL_RESERVE:
            return None
        floor = snap.floor
        d = math.hypot(tgt.x - p.x, tgt.y - p.y)
        if not has_los(floor.is_wall, (p.x, p.y), (tgt.x, tgt.y)):
            return None
        is_boss = hasattr(tgt, "boss_id")
        rng_px = float(WEAPONS.get(self.weapon, {}).get("rmb", {}).get("range", 200))
        if d > rng_px - 10:
            return None
        if is_boss:
            if tgt.invulnerable or tgt.shielded:
                return None
            reserve = 70.0 if snap.boss is not None and snap.boss.boss_id == "gryla" else 55.0
            if p.oil < reserve:
                return None
            if kind in ("throw", "arrow", "ember", "knives") and (tgt.dazed or tgt.daybreak
                                                                   or tgt.state == "recover"):
                return self._lead(snap, tgt, kind)
            return None
        if kind == "throw":
            if tgt.loot or (tgt.shooter and d >= 60.0):
                return self._lead(snap, tgt, kind)
            return None
        if kind == "knives":
            if tgt.loot or (tgt.shooter and 40.0 <= d <= 140.0):
                return self._lead(snap, tgt, kind)
            return None
        if kind == "ember":
            near = sum(1 for o in targets if math.hypot(o.x - tgt.x, o.y - tgt.y) <= 30.0)
            if near >= 2 or tgt.loot or getattr(tgt, "elite", False):
                return self._lead(snap, tgt, kind)
            return None
        if kind == "arrow":
            line = 0
            dx, dy = (tgt.x - p.x) / max(d, 1e-6), (tgt.y - p.y) / max(d, 1e-6)
            for o in targets:
                ox, oy = o.x - p.x, o.y - p.y
                along = ox * dx + oy * dy
                if 0 < along < rng_px and abs(ox * dy - oy * dx) <= 10.0:
                    line += 1
            if line >= 2 or tgt.loot or (tgt.shooter and d >= 60.0):
                return self._lead(snap, tgt, kind)
        return None

    def _lead(self, snap, tgt, kind):
        p = snap.player
        speed = float(WEAPONS.get(self.weapon, {}).get("rmb", {}).get("speed", 250) or 250)
        d = math.hypot(tgt.x - p.x, tgt.y - p.y)
        t = d / speed
        return (tgt.x + tgt.vx * t, tgt.y + tgt.vy * t)

    def _want_flare(self, snap, targets):
        p = snap.player
        mode = self.cfg["flare"]
        if mode == "never" or not p.can_flare or p.oil < p.flare_cost + 10.0:
            return False
        near = [t for t in targets if not hasattr(t, "boss_id")
                and math.hypot(t.x - p.x, t.y - p.y) <= FLARE_SURROUND_PX]
        if len(near) >= FLARE_SURROUND_N:
            return True
        if mode != "tactical":
            return False
        boss = snap.boss
        if boss is not None and snap.boss_fight and not boss.dead:
            d = math.hypot(boss.x - p.x, boss.y - p.y)
            if boss.boss_id == "natttroll" and boss.dazed and not boss.daybreak \
                    and d <= FLARE["radius"] - 12 and p.oil >= p.flare_cost + 20.0:
                return True
            if boss.boss_id == "jolakottur" and boss.eyes_only and boss.state == "recover" \
                    and d <= FLARE["radius"] - 10 and p.oil >= p.flare_cost + 40.0 \
                    and snap.time_s - self.boss_flare_t > 6.0:
                self.boss_flare_t = snap.time_s
                return True
        return False

    # ── Markmið (lög 2–4) ─────────────────────────
    def _goal_vector(self, snap, tgt, targets, threats):
        """(ósk um stefnu, hlutur sem E á að nota eða None)."""
        p = snap.player
        if snap.boss_fight:
            return self._boss_goal(snap, tgt, targets)
        if snap.fight_room >= 0:
            if self.fight_room != snap.fight_room:
                self.fight_room = snap.fight_room
                self.fight_t0 = snap.time_s
            brz = self._fight_brazier(snap)
            if brz is not None and (tgt is None or math.hypot(tgt.x - p.x, tgt.y - p.y) > 50):
                return self._go_prop(snap, brz)
            if tgt is not None:
                lost = self._fight_lost(snap, tgt)
                if lost is not None:
                    return self._steer(snap, lost[0], lost[1]), None
                return self._fight_vector(snap, tgt, targets), None
            watch = self._quick_watch(snap)             # ── v3-b9 ──
            if watch is not None:
                return watch, None
            return self._sweep(snap), None
        self.fight_room = -1
        if tgt is not None:
            self.lost_target = (tgt.x, tgt.y, snap.time_s)
            return self._fight_vector(snap, tgt, targets), None
        # ── v3-b6 ── vera utan bardaga sem hvarf úr augsýn rétt í þessu (augu á ljósjaðri):
        # gengið að staðnum þar sem hún sást í stað þess að snúa strax við (annars sveiflast
        # botinn á milli hennar og markmiðs síns og stendur í raun kyrr)
        lost = self.lost_target
        if lost is not None:
            if (snap.time_s - lost[2] <= LOST_TARGET_S
                    and math.hypot(lost[0] - p.x, lost[1] - p.y) > LOST_TARGET_NEAR_PX):
                return self._steer(snap, lost[0], lost[1]), None
            self.lost_target = None
        return self._explore(snap)

    def _fight_lost(self, snap, tgt):
        """── v3-b6 ── Skotmarkið hvarf úr augsýn (bak við súlu, eða Sunna fór yfir tile-skil
        og sér nú aðra veru) og annað, ekki nær, tók við: gengið að staðnum þar sem það
        fyrra sást í LOST_TARGET_S í stað þess að snúa við, annars sveiflast botinn á milli
        þeirra og stendur í raun kyrr. Vera sem er LOST_SWITCH_PX nær tekur strax við.
        Skilar (x, y, ...) staðarins eða None."""
        p = snap.player
        now = snap.time_s
        d = math.hypot(tgt.x - p.x, tgt.y - p.y)
        fl = self.fight_lost
        if (fl is not None and fl[3] != tgt.key and now - fl[2] <= LOST_TARGET_S
                and d > fl[4] - LOST_SWITCH_PX
                and not any(c.key == fl[3] for c in snap.creatures)
                and math.hypot(fl[0] - p.x, fl[1] - p.y) > LOST_TARGET_NEAR_PX):
            return fl
        self.fight_lost = (tgt.x, tgt.y, now, tgt.key, d)
        return None

    def _quick_watch(self, snap):
        """── v3-b9 ── Skytta (prófíll með quick_hi) í bardaga þar sem vera QUICK_SHOT
        (Hverafugl) hefur sést en engin vera sést núna: (ósk um stefnu) að varðstað, eða ()
        ef Sunna stendur þar (bíður). Varðstaðurinn er þekktur gólfreitur herbergisins (ekki
        sprunga) þaðan sem flestar séðar sprungur herbergisins eru í sjónlínu innan
        QUICK_WATCH_REACH_PX (og minnst surface_min_px frá, þar sem fuglinn kemur ekki upp),
        styst að þeim að meðaltali, svo næsta uppkoma sé innan færis og ljóss. None ef þetta
        á ekki við. Aðeins það sem leikmaður sér: fuglinn þegar hann var uppi, glóandi
        sprungurnar á gólfinu og veggirnir."""
        if "quick_hi" not in self.profile or not self.quick_spots                 or self.quick_room != snap.fight_room:
            return None
        nav = self.nav
        if nav.walk is None:
            return None
        spot = self._watch_spot(snap)
        if spot is None:
            return None
        gx, gy = spot
        p = snap.player
        if math.hypot(gx - p.x, gy - p.y) <= QUICK_WATCH_PX:
            return ()
        return self._steer(snap, gx, gy)

    def _watch_spot(self, snap):
        """── v3-b9 ── (x, y) varðstaðarins (sjá _quick_watch), geymt eftir herbergi og
        séðum sprungum; None ef engin séð sprunga sést frá þekktum reit."""
        room = next((r for r in snap.rooms if r.index == snap.fight_room), None)
        if room is None:
            return None
        floor = snap.floor
        nav = self.nav
        seen = floor.seen
        tiles = floor.tiles
        cracks = tuple((tx, ty) for ty in range(room.y, room.y + room.h)
                       for tx in range(room.x, room.x + room.w)
                       if (tx, ty) in seen and tiles[ty][tx] == T_CRACK)
        key = (snap.floor_key, room.index, cracks)
        cached = self._watch_cache
        if cached is not None and cached[0] == key:
            return cached[1]
        lo = float(ENEMIES.get(QUICK_SHOT[0], {}).get("surface_min_px", 24.0))
        centers = [((tx + 0.5) * TILE, (ty + 0.5) * TILE) for tx, ty in cracks]
        best = None
        for ty in range(room.y, room.y + room.h):
            for tx in range(room.x, room.x + room.w):
                if not nav.known(ty * nav.W + tx) or tiles[ty][tx] == T_CRACK:
                    continue
                x, y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
                n, tot = 0, 0.0
                for cx, cy in centers:
                    d = math.hypot(cx - x, cy - y)
                    if lo <= d <= QUICK_WATCH_REACH_PX and has_los(floor.is_wall, (x, y),
                                                                   (cx, cy)):
                        n += 1
                        tot += d
                if n == 0:
                    continue
                score = (-n, tot / n, ty, tx)
                if best is None or score < best[0]:
                    best = (score, (x, y))
        spot = best[1] if best is not None else None
        self._watch_cache = (key, spot)
        return spot

    def _go_prop(self, snap, prop):
        p = snap.player
        if math.hypot(prop.x - p.x, prop.y - p.y) <= INTERACT_PX:
            return None, prop
        return self._steer(snap, prop.x, prop.y), prop

    def _fight_vector(self, snap, e, targets):
        p = snap.player
        floor = snap.floor
        dx, dy = e.x - p.x, e.y - p.y
        d = math.hypot(dx, dy)
        if d < 1e-6:
            return (1.0, 0.0)
        if not has_los(floor.is_wall, (p.x, p.y), (e.x, e.y)) or d > 6 * TILE:
            return self._steer(snap, e.x, e.y)
        ux, uy = dx / d, dy / d
        lo, hi = self._band(snap, e)
        state = e.state
        if self.profile["kind"] == "melee" and state in ("windup", "telegraph") \
                and not hasattr(e, "boss_id"):
            if self._enemy_reach(e.kind) + PR + 2.0 > self.reach + e.radius - 2.0:
                lo, hi = WINDUP_BACKOFF_PX, WINDUP_BACKOFF_PX + 10.0
        vx = vy = 0.0
        if d > hi:
            k = min(1.0, (d - hi) / 8.0 + 0.4)
            vx += ux * k
            vy += uy * k
        elif d < lo:
            k = min(1.0, (lo - d) / 6.0 + 0.4)
            vx -= ux * k
            vy -= uy * k
        ranged = self.profile["kind"] == "ranged"
        for o in targets:
            if o is e or hasattr(o, "boss_id"):
                continue
            ox, oy = o.x - p.x, o.y - p.y
            L = math.hypot(ox, oy)
            lim = 60.0 if ranged else 22.0
            if 0 < L < lim:
                vx -= ox / L * (lim - L) / lim
                vy -= oy / L * (lim - L) / lim
        if math.hypot(vx, vy) < 0.15:
            return None
        return (vx, vy)

    def _sweep(self, snap):
        """Bardagi en engin vera sést: síðast séði staður, svo horn herbergisins."""
        p = snap.player
        now = snap.time_s
        best = None
        # ── v3-b6 ── skytta sem sést ekki (í myrkri utan ljóssins, augu ekki greind): steinn
        # hennar sést fljúga, og hún stendur aftur eftir braut hans
        for t in snap.threats:
            if t.source != "projectile" or t.speed <= 0:
                continue
            ax, ay, bx, by = t.a[0], t.a[1], t.a[2], t.a[3]
            L = math.hypot(bx - ax, by - ay)
            if L < 1e-6:
                continue
            self.last_seen[("shot", t.key)] = (ax - (bx - ax) / L * SHOT_BACK_PX,
                                               ay - (by - ay) / L * SHOT_BACK_PX, now)
        for key, (x, y, t) in list(self.last_seen.items()):
            if now - t > 6.0:
                del self.last_seen[key]
                continue
            d = math.hypot(x - p.x, y - p.y)
            if d < self.seen_reached_px:                # ── v3-b9 ── (var 10 px)
                del self.last_seen[key]
                continue
            # ── v3-b6 ── jafnnýlegar: síðasta skotmarkið fyrst (annars fer botinn að veru
            # hinum megin, sér skotmarkið aftur og sveiflast á milli)
            score = t + (LAST_TARGET_BONUS_S if self.fight_lost is not None
                         and key == self.fight_lost[3] else 0.0)
            if best is None or score > best[3]:
                best = (x, y, t, score)
        if best is not None:
            return self._steer(snap, best[0], best[1])
        room = next((r for r in snap.rooms if r.index == snap.fight_room), None)
        if room is None:
            return None
        front = self._room_frontier(snap, room)
        if front is not None:
            return self._steer(snap, front[0], front[1])
        pts = ((room.x + 2, room.y + 2), (room.x + room.w - 3, room.y + 2),
               (room.x + room.w - 3, room.y + room.h - 3), (room.x + 2, room.y + room.h - 3),
               (room.x + room.w // 2, room.y + room.h // 2))
        key = (snap.fight_room, self.sweep_i)
        if self.sweep_key != key:
            self.sweep_key, self.sweep_t = key, now
        tx, ty = pts[self.sweep_i % len(pts)]
        gx, gy = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        # ── v3-b6 ── punktur á vegg (sniðmát V32, t.d. miðja Hólms): næsti þekkti gólfreitur,
        # og punktur sem næst ekki á SWEEP_POINT_S: næsti punktur (annars stendur botinn kyrr)
        nav = self.nav
        i = nav.idx(gx, gy)
        if nav.static_wall is not None and 0 <= i < len(nav.static_wall) and nav.static_wall[i]:
            j = nav.nearest_known(i)
            if nav.known(j):
                gx, gy = nav.center(j)
        if math.hypot(gx - p.x, gy - p.y) < 24.0 or now - self.sweep_t > SWEEP_POINT_S:
            self.sweep_i += 1
        return self._steer(snap, gx, gy)

    def _room_frontier(self, snap, room):
        """── v3-b6 ── Óséður hluti bardagaherbergisins (skot bak við vegg sniðmáts V32,
        þar sem vera bíður sem sér ekki Sunnu): miðja næsta þekkta gólfreits herbergisins
        sem á óséðan gólf-nágranna í herberginu, eða None. Aðeins `floor.seen` og veggir
        (það sem leikmaður sér á skjánum og kortinu)."""
        nav = self.nav
        if nav.walk is None:
            return None
        p = snap.player
        seen = nav.floor.seen
        wall = nav.static_wall
        W = nav.W
        start = nav.idx(p.x, p.y)
        if not nav.known(start):
            start = nav.nearest_known(start)
        dist = nav.from_tile(start)
        best = None
        x0, y0, x1, y1 = room.x, room.y, room.x + room.w, room.y + room.h
        for ty in range(y0, y1):
            for tx in range(x0, x1):
                i = ty * W + tx
                if not nav.known(i):
                    continue
                d = dist[i]
                if d >= 1e17 or d < 1.0 or (best is not None and d >= best[0]):
                    continue
                for nx, ny in ((tx + 1, ty), (tx - 1, ty), (tx, ty + 1), (tx, ty - 1)):
                    if (x0 <= nx < x1 and y0 <= ny < y1 and (nx, ny) not in seen
                            and not wall[ny * W + nx]):
                        best = (d, i)
                        break
        if best is None:
            return None
        return nav.center(best[1])

    def _fight_brazier(self, snap):
        """Lag 3: eldstæði í bardagaherbergi (godur: lýsi ≥ 50 og bardaginn > 10 s)."""
        if self.cfg["brazier"] != "worth":
            return None
        p = snap.player
        if p.oil < FIGHT_BRAZIER_OIL or snap.time_s - self.fight_t0 < FIGHT_BRAZIER_S:
            return None
        best = None
        for b in snap.props:
            if b.kind != "brazier" or b.lit or b.room != snap.fight_room:
                continue
            d = math.hypot(b.x - p.x, b.y - p.y)
            if d < 120.0 and (best is None or d < best[0]):
                best = (d, b)
        return best[1] if best is not None else None

    # ── Boss ──────────────────────────────────────
    # ── V34 ──
    def _djakni_goal(self, snap, boss, bd, cost):
        """V34: logi eldstæðið við klukkuna og Djákninn er á baki: að klukkunni og E haldið
        (`self.bell_hold`); slökkt: kveikt á því (ef færnistigið kveikir). Tíminn þar til
        hringja má aftur er munaður frá því að hann féll (leikmaður sér það)."""
        self.bell_hold = False
        p = snap.player
        bell = next((b for b in snap.props if b.kind == "bell" and b.in_hall), None)
        if boss.dazed:
            if not self.bell_fell:
                self.bell_fell = True
                self.bell_retry_t = snap.time_s + BELL_RETRY_S[max(0, boss.phase - 1)]
            return None
        self.bell_fell = False
        if bell is None or boss.state in ("intro", "transition", "death")                 or snap.time_s < self.bell_retry_t:
            return None
        safe = bd > BELL_SAFE_PX or boss.state == "recover"
        if not bell.lit:
            if self.cfg["brazier"] == "never" or p.oil < cost + 1:
                return None
            brz = min((b for b in snap.props if b.kind == "brazier" and b.in_hall
                       and not b.lit), default=None,
                      key=lambda b: math.hypot(b.x - bell.x, b.y - bell.y))
            if brz is None or math.hypot(brz.x - bell.x, brz.y - bell.y) > BELL_BRAZIER_PX:
                return None
            return self._go_prop(snap, brz) if safe else None
        d = math.hypot(bell.x - p.x, bell.y - p.y)
        if d > INTERACT_PX:
            return (self._steer(snap, bell.x, bell.y), None) if safe or d < 40.0 else None
        if snap.prompt == bell.key:
            self.bell_hold = True
        return (None, None)

    def _boss_goal(self, snap, tgt, targets):
        p = snap.player
        boss = snap.boss
        hall_brz = [b for b in snap.props if b.kind == "brazier" and b.in_hall]
        unlit = [b for b in hall_brz if not b.lit]
        if boss is None or boss.dead:
            pk = self._near_pickup(snap)
            if pk is not None:
                return self._steer(snap, pk.x, pk.y), None
            return None, None
        unseen = boss.hidden or (boss.eyes_only and self.cfg["eyes"] == "none")
        if unseen:
            # Bossinn sést ekki (Skuggastökk, eða augu sem byrjandi sér ekki): bíður
            if tgt is not None and not hasattr(tgt, "boss_id"):
                return self._fight_vector(snap, tgt, targets), None
            return None, None
        bd = math.hypot(boss.x - p.x, boss.y - p.y)
        mode = self.cfg["brazier"]
        cost = brazier_cost(snap)          # ── V23 ── D
        if boss.boss_id == "djakni":                            # ── V34 ──
            goal = self._djakni_goal(snap, boss, bd, cost)
            if goal is not None:
                return goal
        want_light = False
        if mode != "never" and unlit:
            if boss.boss_id == "gryla" and boss.shielded:
                want_light = True
            elif boss.boss_id == "jolakottur" and mode in ("boss", "worth"):
                want_light = p.oil >= cost + 30.0
            elif boss.boss_id == "ormur" and mode in ("boss", "worth"):     # ── V35 ──
                want_light = p.oil >= cost + 30.0
            elif boss.boss_id == "natttroll" and boss.phase >= 3 and mode in ("boss", "worth"):
                want_light = p.oil >= cost + 30.0
            elif mode == "worth" and boss.boss_id == "natttroll":
                want_light = p.oil >= cost + 60.0
        # Lýsi: tunna í salnum
        barrel = None
        if p.oil < OIL_BARREL_AT or (want_light and p.oil < cost + 2):
            barrel = self._nearest_prop(snap, "barrel", hall_only=True)
        # Synir Grýlu og aðrar verur fyrst ef nærri
        if tgt is not None and not hasattr(tgt, "boss_id"):
            dt = math.hypot(tgt.x - p.x, tgt.y - p.y)
            if dt < 120.0 or boss.shielded or boss.invulnerable:
                return self._fight_vector(snap, tgt, targets), None
        if barrel is not None:
            if boss.state != "telegraph" or bd > 90.0:
                return self._go_prop(snap, barrel)
        if want_light and p.oil >= cost + 1:
            best = min(unlit, key=lambda b: math.hypot(b.x - p.x, b.y - p.y))
            safe = boss.boss_id == "gryla" or bd > 50.0 or boss.state in ("recover", "dazed")
            if safe:
                return self._go_prop(snap, best)
        if boss.shielded:
            # bíður: heldur fjarlægð frá Grýlu
            if bd < 90.0:
                return (p.x - boss.x, p.y - boss.y), None
            return None, None
        return self._fight_vector(snap, boss, targets), None

    def _nearest_prop(self, snap, kind, hall_only=False):
        p = snap.player
        best = None
        for pr in snap.props:
            if pr.kind != kind or (hall_only and not pr.in_hall) or pr.key in self.ignored:
                continue
            d = math.hypot(pr.x - p.x, pr.y - p.y)
            if best is None or d < best[0]:
                best = (d, pr)
        return best[1] if best is not None else None

    def _near_pickup(self, snap):
        p = snap.player
        best = None
        for pk in snap.pickups:
            if pk.kind == "oil" and p.oil >= p.max_oil - 2:
                continue
            if pk.kind == "heart" and p.hp >= p.max_hp:
                continue
            d = math.hypot(pk.x - p.x, pk.y - p.y)
            if d > PICKUP_NEAR_TILES * TILE:
                continue
            if best is None or d < best[0]:
                best = (d, pk)
        return best[1] if best is not None else None

    # ── Könnun (lag 3 og 4) ───────────────────────
    def _explore(self, snap):
        p = snap.player
        # pickups nærri
        pk = self._near_pickup(snap)
        if pk is not None:
            return self._steer(snap, pk.x, pk.y), None
        if snap.time_s < self.goal_until and self.goal is not None and self._goal_valid(snap):
            return self._follow_goal(snap)
        self.goal_until = snap.time_s + EXPLORE_REPLAN_S
        self.goal, self.goal_kind, self.goal_key = None, None, None
        props = {pr.key: pr for pr in snap.props}
        # lag 3: tunnur
        cands = []
        for pr in snap.props:
            if pr.kind != "barrel" or pr.key in self.ignored:
                continue
            d = self.path_dist(snap, pr.x, pr.y)
            if d is None:
                continue
            if p.oil < OIL_BARREL_AT or (p.oil < OIL_NEAR_BARREL and d <= NEAR_BARREL_TILES):
                cands.append((d, pr.key))
        if cands:
            cands.sort()
            pr = props[cands[0][1]]
            self._set_goal(snap, (pr.x, pr.y), "barrel", pr.key)
            return self._follow_goal(snap)
        # stiginn
        if snap.stairs is not None:
            st = snap.stairs
            self._set_goal(snap, (st.x, st.y), "stairs", st.key)
            return self._follow_goal(snap)
        # síða úr Rauðskinnu
        if self.cfg["elite"]:
            for pr in snap.props:
                if pr.kind == "page" and not pr.used and pr.key not in self.ignored:
                    if self.path_dist(snap, pr.x, pr.y) is not None:
                        self._set_goal(snap, (pr.x, pr.y), "page", pr.key)
                        return self._follow_goal(snap)
        # lag 4: herbergi sem eftir eru
        todo = []
        for room in snap.rooms:
            goal = self._room_goal(snap, room, props)
            if goal is None:
                continue
            gx, gy, kind, key = goal
            d = self.path_dist(snap, gx, gy)
            if d is None:
                continue
            todo.append((d, room.index, gx, gy, kind, key))
        if todo:
            todo.sort()
            d, _, gx, gy, kind, key = todo[0]
            self._set_goal(snap, (gx, gy), kind, key)
            return self._follow_goal(snap)
        # salurinn
        hall = snap.hall
        if hall is not None and snap.seals >= snap.seals_needed:
            gx, gy = (hall.x + hall.w / 2) * TILE, (hall.y + hall.h / 2) * TILE
            if self.path_dist(snap, gx, gy) is not None:
                self._set_goal(snap, (gx, gy), "hall", None)
                return self._follow_goal(snap)
        # jaðarinn
        nav = self.nav
        start = nav.idx(p.x, p.y)
        if not nav.known(start):
            start = nav.nearest_known(start)
        dist = nav.from_tile(start)
        front = nav.frontier(dist)
        for d, i in front:
            if d < 2.0:
                continue
            gx, gy = nav.center(i)
            self._set_goal(snap, (gx, gy), "frontier", None)
            self.goal_until = snap.time_s + 1.5
            return self._follow_goal(snap)
        self.no_path = True
        return None, None

    def _room_goal(self, snap, room, props):
        t = room.type
        cx, cy = (room.x + room.w / 2) * TILE, (room.y + room.h / 2) * TILE
        if t in ("start", "boss"):
            return None
        if t in ("combat", "elite"):
            if room.state == "cleared":
                return None
            if t == "elite" and not self.cfg["elite"]:
                return None
            return self._room_entry(snap, room) + ("room", None)
        if t == "chest":
            for pr in snap.props:
                if pr.kind == "chest" and pr.room == room.index:
                    return (pr.x, pr.y, "chest", pr.key)
            return None
        if t == "rune":
            for pr in snap.props:
                if pr.kind == "rune_stone" and pr.room == room.index and not pr.used:
                    return (pr.x, pr.y, "rune_stone", pr.key)
            return None
        if t == "merchant":
            for pr in snap.props:
                if pr.kind == "merchant" and pr.room == room.index:
                    if (snap.floor_key, pr.key) in self.visited_merchant:
                        return None
                    if snap.silver < 20:
                        return None
                    return (pr.x, pr.y, "merchant", pr.key)
            return None
        return None

    def _room_entry(self, snap, room):
        """Gólfreitur í herberginu næst miðju sem botinn þekkir."""
        nav = self.nav
        cx, cy = room.x + room.w // 2, room.y + room.h // 2
        best = None
        for ty in range(room.y + 1, room.y + room.h - 1):
            for tx in range(room.x + 1, room.x + room.w - 1):
                i = ty * nav.W + tx
                if not nav.known(i):
                    continue
                d = (tx - cx) ** 2 + (ty - cy) ** 2
                if best is None or d < best[0]:
                    best = (d, tx, ty)
        if best is None:
            return ((cx + 0.5) * TILE, (cy + 0.5) * TILE)
        return ((best[1] + 0.5) * TILE, (best[2] + 0.5) * TILE)

    def _set_goal(self, snap, pos, kind, key):
        self.goal = pos
        self.goal_kind = kind
        self.goal_key = key
        self.mode = kind

    def _goal_valid(self, snap):
        if self.goal_key is None:
            if self.goal_kind == "frontier":
                p = snap.player
                return math.hypot(self.goal[0] - p.x, self.goal[1] - p.y) > 12.0
            return True
        return any(pr.key == self.goal_key and not pr.used for pr in snap.props)

    def _follow_goal(self, snap):
        p = snap.player
        gx, gy = self.goal
        prop = None
        if self.goal_key is not None:
            prop = next((pr for pr in snap.props if pr.key == self.goal_key), None)
        if prop is not None and math.hypot(gx - p.x, gy - p.y) <= INTERACT_PX:
            return None, prop
        return self._steer(snap, gx, gy), prop


__all__ = ["Action", "Bot", "KeyState", "Nav", "PROFILES", "SKILLS", "SKILL_ORDER"]
