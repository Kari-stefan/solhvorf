"""Skynjun heiðarlega botsins (v3 · V17): `snapshot(run, skill) -> Snapshot`.

Snapshot er frosin mynd (NamedTuple) af því sem leikmaður sér á skjánum í þessum ramma, og
EKKERT annað: engin slembiröð, ekkert utan `run.visible`.

- Sunna: staða, líf, lýsi, cooldown vopns, Dash og Blossa, i-frames (HUD og útlit).
- Verur á tiles í `run.visible`. Upplýst vera (eða sýnd með Blossa): staða, gerð, FSM-staða
  og HP-hlutfall (útlit hennar og líflína). Óupplýst vera: aðeins augun (`eyes_only`):
  `medal` sér staðsetningu, `godur` staðsetningu og stefnu (hraða), `byrjandi` ekkert.
- Hættur (`Threat`): `enemy.threat_shapes()` (V06), `run.collision.attacks` (lögun og ms
  þar til virk; upprunatile í sjónlínu, sama regla og teikning viðvarana), miðunarlínur
  vera í Windup (Útilegumaður, Skoffín, Ketkrókur: rauða línan), áhlaup sem stendur
  (Nykur, Þorgeirsboli, Nátttröll), skot óvina (`run.projectiles.active`) og svæði á gólfi
  (Kuldaský; `soft`, meiðir ekki). Sprungur og svell eru í `floor` (kortið).
- Hlutir: eldstæði, tunnur og kista á séðum tiles, pickups í sjónlínu, rúnasteinar,
  Huldukona, stigi, hurðir og hlið, herbergi sem hafa sést (eða Vegvísir) og [E]-ábendingin
  (`prompt`: hluturinn sem E myndi nota, sá sem HUD nefnir).
- Yfirlag efst í staflanum (`Overlay`): tegund og það sem spjaldið sýnir.

`memory` (`Memory`) gefur hverjum hlut fast lykilnúmer í röð (svo botinn noti aldrei id()
í röðun eða slembi) og er eina ástandið milli ramma. Snapshot vísar í `floor` (kortið:
veggir, sprungur, svell og `floor.seen`, sem leikmaðurinn sér á kortinu) en ekki í verur.
"""

import math
import weakref
from typing import NamedTuple

from ..config import FIXED_DT, LAMP, TILE, WEAPONS

SKILL_EYES = {"byrjandi": "none", "medal": "pos", "godur": "dir"}
EYES_NONE, EYES_POS, EYES_DIR = "none", "pos", "dir"
# Miðunarlína í Windup: (lykill í cfg fyrir drægni, lykill fyrir breidd, sjálfgefin breidd)
AIM_RANGE_KEYS = ("beam_range", "proj_range", "hook_range")
AIM_WIDTH_KEYS = ("beam_width",)
AIM_DEFAULT_WIDTH = 8.0
SPEED_KEYS = ("proj_speed", "hook_speed")
CHARGE_STATES = ("charge", "slide")
CHARGE_WIDTH = 20.0
PROJ_MIN_SPEED = 1e-6
SHOOTERS = ("utilegumadur", "skoffin", "ketkrokur", "skotta")


# ══ Myndirnar ══════════════════════════════════════
class PlayerView(NamedTuple):
    x: float
    y: float
    radius: float
    hp: int
    max_hp: int
    oil: float
    max_oil: float
    dead: bool
    state: str
    hooked: bool
    iframes_ms: float
    weapon: str
    primary_cd_ms: float
    secondary_cd_ms: float
    special_cost: float
    can_dash: bool
    dash_cd_ms: float
    can_flare: bool
    flare_cost: float
    speed: float
    on_ice: bool
    lamp_radius: float


class Creature(NamedTuple):
    key: int
    kind: str
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    eyes_only: bool
    state: str              # "" ef aðeins augu sjást
    hp_frac: float          # -1.0 ef aðeins augu sjást
    elite: bool
    loot: bool              # Tilberi með feng
    room: int               # -1 á gangi
    fight: bool             # vera í læstum bardaga
    invulnerable: bool      # sést (blikkar, hjúpur)
    shooter: bool


class BossView(NamedTuple):
    key: int
    boss_id: str
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    phase: int
    state: str
    state_ms: float
    pattern: str            # "" ef ekkert
    last_pattern: str
    hp_frac: float
    eyes_only: bool
    invulnerable: bool
    dazed: bool
    daybreak: bool
    shielded: bool
    hidden: bool
    revealed: bool
    lit: bool
    dead: bool


class Threat(NamedTuple):
    key: int                # lykill hlutarins (Attack, skot eða vera) í Memory
    shape: str              # "circle" | "sector" | "segment" | "ring"
    a: tuple                # færibreytur formsins (sjá hits)
    t_left: float           # s þar til formið meiðir (0 = virkt núna)
    age: float              # s sem viðvörunin hefur sést (fylling hennar)
    damage: int
    soft: bool              # meiðir ekki (svæði, væl, öskur): forðast, aldrei Dash
    source: str
    speed: float            # vöxtur gjarðar eða hraði skots (px/s)


class Prop(NamedTuple):
    key: int
    kind: str               # brazier, barrel, chest, rune_stone, merchant, stairs, page, event
    x: float
    y: float
    lit: bool
    used: bool
    room: int
    in_hall: bool


class Pickup(NamedTuple):
    key: int
    kind: str
    x: float
    y: float
    life_ms: float


class RoomView(NamedTuple):
    index: int
    type: str
    state: str
    x: int
    y: int
    w: int
    h: int


class Overlay(NamedTuple):
    key: int
    name: str
    offer: tuple            # rúnir / stafir / valkostir
    enabled: tuple          # (bool, …) per valkost (atburður) eða kaup (búð)
    focus: int
    can_skip: bool
    outcome: bool           # atburður: búið að velja
    busy: bool              # atburður: grefur enn (bíða)
    silver: int
    age_ms: float


class Snapshot(NamedTuple):
    step: int
    time_s: float
    skill: str
    overlay: object         # Overlay eða None
    player: object          # PlayerView eða None
    creatures: tuple
    boss: object            # BossView eða None
    threats: tuple
    props: tuple
    pickups: tuple
    rooms: tuple
    floor: object           # Floor (kortið)
    floor_key: int
    biome: int
    hall: object            # RoomView salarins eða None
    room: int               # herbergi Sunnu (-1 á gangi)
    fight_room: int         # læst bardagaherbergi (-1 ef ekkert)
    boss_fight: bool
    seals: int
    seals_needed: int
    silver: int
    prompt: int             # lykill hlutarins sem [E] nefnir (-1 ef enginn)
    camera: tuple           # offset myndavélar (heims-px)
    shadow: bool            # Skuggabaldur á ferli (HUD púlsar)
    map_reveal: bool
    stairs: object          # Prop stigans eða None
    runes: tuple


# ══ Minni (lyklar) ═════════════════════════════════
class Memory:
    """Fast lykilnúmer á hvern hlut (í þeirri röð sem hann sést fyrst). Heldur engum
    hlut á lífi (WeakKeyDictionary)."""

    def __init__(self):
        self._keys = weakref.WeakKeyDictionary()
        self._next = 1
        self._first = {}            # (lykill, nr) -> fyrsta skref sem viðvörunin sást
        self._seen_step = -1

    def first_seen(self, tag, step):
        """Fyrsta skrefið sem viðvörunin `tag` sást samfellt (síðasta skynjun hafði hana)."""
        entry = self._first.get(tag)
        if entry is None or entry[1] < self._seen_step:
            entry = (step, step)
        else:
            entry = (entry[0], step)
        self._first[tag] = entry
        return entry[0]

    def advance(self, step):
        """Kallað í lok hverrar skynjunar: viðvaranir sem sáust ekki núna gleymast."""
        if len(self._first) > 512:
            self._first = {k: v for k, v in self._first.items() if v[1] >= step}
        self._seen_step = step

    def key(self, obj):
        try:
            k = self._keys.get(obj)
        except TypeError:
            return 0
        if k is None:
            k = self._next
            self._next += 1
            try:
                self._keys[obj] = k
            except TypeError:
                return 0
        return k


# ══ Formpróf (sömu reglur og collision.py, án Vector2) ══
def hits(threat, x, y, r=0.0, radius_bonus=0.0):
    """Hittir formið hring (x, y, r)? radius_bonus stækkar gjörð/hring (spá fram í tíma)."""
    s, a = threat.shape, threat.a
    if s == "circle":
        dx, dy = x - a[0], y - a[1]
        rr = a[2] + r + radius_bonus
        return dx * dx + dy * dy <= rr * rr
    if s == "segment":
        return _seg_dist(x, y, a[0], a[1], a[2], a[3]) <= a[4] / 2 + r
    if s == "sector":
        dx, dy = x - a[0], y - a[1]
        d = math.hypot(dx, dy)
        if d == 0.0:
            return True
        if d > a[4] + r:
            return False
        ang = (math.degrees(math.atan2(dy, dx)) - a[2] + 180.0) % 360.0 - 180.0
        return abs(ang) <= a[3] / 2 + math.degrees(math.asin(min(1.0, r / d)))
    # ring: (cx, cy, radius, thickness, speed, max_radius)
    d = math.hypot(x - a[0], y - a[1])
    rad = min(a[5], a[2] + radius_bonus) if a[5] > 0 else a[2] + radius_bonus
    return abs(d - rad) <= a[3] / 2 + r


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 <= 0.0:
        return math.hypot(px - ax, py - ay)
    t = ((px - ax) * dx + (py - ay) * dy) / l2
    t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


# ══ Skynjunin ══════════════════════════════════════
def _top_overlay(game, run, memory):
    top = game.stack.top if game is not None else None
    if top is None or top is run:
        return None
    name = type(top).__name__
    offer, enabled, focus = (), (), int(getattr(top, "focus", 0) or 0)
    can_skip, outcome, busy = bool(getattr(top, "can_skip", True)), False, False
    silver = int(run.ctx.silver) if run is not None else 0
    if name in ("RuneChoiceState", "StaveChoiceState"):
        offer = tuple(getattr(top, "offer", ()) or ())
    elif name == "EventState":
        options = tuple(getattr(top, "options", ()) or ())
        offer = tuple(str(o) for o in options)
        enabled = tuple(bool(top.enabled(i)) for i in range(len(options)))
        outcome = getattr(top, "outcome", None) is not None
        busy = bool(getattr(top, "digging", False))
    elif name == "MerchantState":
        kinds = ("flask", "heart", "rune")
        try:
            from ..states.merchant import KINDS as kinds
        except ImportError:
            pass
        offer = tuple(kinds)
        enabled = tuple(bool(top.can_buy(k)) for k in kinds)
    age = float(getattr(top, "age_ms", 0.0) or 0.0)
    return Overlay(memory.key(top), name, offer, enabled, focus, can_skip, outcome, busy,
                   silver, age)


def _player_view(run):
    p = run.player
    if p is None:
        return None
    w = p.weapon
    lantern = p.lantern
    try:
        lamp_r = float(lantern.radius)
    except Exception:          # pragma: no cover - lampi án radíus
        lamp_r = float(LAMP["radius_min"])
    on_ice = False
    try:
        on_ice = bool(p.on_ice())
    except Exception:          # pragma: no cover
        pass
    special = float(w.special_cost()) if w is not None and hasattr(w, "special_cost") else 0.0
    return PlayerView(
        float(p.pos.x), float(p.pos.y), float(p.radius), int(p.hp), int(p.max_hp),
        float(lantern.oil), float(lantern.max_oil), bool(p.dead), str(p.state),
        bool(getattr(p, "hooked", False)), float(p.iframes_ms),
        str(getattr(w, "weapon_id", "") or ""),
        float(getattr(w, "primary_cd_ms", 0.0) or 0.0),
        float(getattr(w, "secondary_cd_ms", 0.0) or 0.0), special, bool(p.can_dash()),
        float(p.dash_cooldown_ms), bool(p.can_flare()), float(p.flare_cost),
        float(p.walk_speed), on_ice, lamp_r)


def _room_index(floor, x, y):
    tx, ty = int(x // TILE), int(y // TILE)
    for room in floor.rooms:
        if room.x <= tx < room.x + room.w and room.y <= ty < room.y + room.h:
            return room.index
    return -1


def _vel(e):
    prev = getattr(e, "prev_pos", None)
    if prev is None:
        return 0.0, 0.0
    return (e.pos.x - prev.x) / FIXED_DT, (e.pos.y - prev.y) / FIXED_DT


def _hp_frac(e):
    mx = float(getattr(e, "max_hp", 0) or 0)
    if mx <= 0:
        return 1.0
    return max(0.0, min(1.0, float(e.hp) / mx))


def _attack_threat(memory, a, source=""):
    shape = a.shape
    if shape == "circle":
        params = (a.center.x, a.center.y, float(a.radius))
    elif shape == "sector":
        params = (a.origin.x, a.origin.y, float(a.direction_deg), float(a.arc_deg),
                  float(a.range_px))
    elif shape == "segment":
        params = (a.p0.x, a.p0.y, a.p1.x, a.p1.y, float(a.width))
    else:
        params = (a.center.x, a.center.y, float(a.radius), float(a.thickness), 0.0, 0.0)
    if a.phase == "telegraph":
        t_left = max(0.0, (a.telegraph_ms - a.time_ms) / 1000.0)
        age = a.time_ms / 1000.0
    else:
        t_left = 0.0
        age = (a.telegraph_ms + a.time_ms) / 1000.0
    dmg = int(getattr(a, "damage", 0) or 0)
    return Threat(memory.key(a), shape, params, t_left, age, dmg, False,
                  str(source or a.source_id or ""), 0.0)


def _ring_speed(e):
    cfg = getattr(e, "cfg", None) or {}
    pats = cfg.get("patterns") if isinstance(cfg, dict) else None
    if pats and "stomp" in pats:
        return float(pats["stomp"].get("speed", 0.0)), float(pats["stomp"].get("max_radius", 0.0))
    if isinstance(cfg, dict) and "wave_radius" in cfg:
        ms = float(cfg.get("wave_ms", 300) or 300)
        return float(cfg["wave_radius"]) / (ms / 1000.0), float(cfg["wave_radius"])
    return 0.0, 0.0


def _draws_nothing(e):
    """V50: vera sem teiknar hvorki líkama né augu núna (botinn sér aðeins það sem er
    teiknað): Svipur horfinn (`gone`) og Skotta meðan hún blikkar (`blink_ms > 0`).
    Hverafugl í kafi (`under`) er tekinn út á undan; Bjúgnakrækir uppi og Afturganga í
    gröf teikna skugga eða moldarhrúgu og eru því áfram í myndinni."""
    if getattr(e, "dead", False) is True:
        return False
    if getattr(e, "gone", False) is True:
        return True
    blink = getattr(e, "blink_ms", 0.0)
    return isinstance(blink, (int, float)) and blink > 0.0


def snapshot(run, skill="godur", memory=None, game=None, step=0):
    """Frosin mynd af því sem leikmaður sér (sjá docstring einingarinnar)."""
    memory = memory if memory is not None else Memory()
    game = game if game is not None else getattr(run, "game", None)
    eyes_mode = SKILL_EYES.get(skill, EYES_POS)
    overlay = _top_overlay(game, run, memory)
    floor = run.floor
    player = _player_view(run)
    ctx = run.ctx
    if floor is None or player is None:
        return Snapshot(step, float(ctx.time_s), skill, overlay, player, (), None, (), (), (),
                        (), floor, 0, int(ctx.biome_index), None, -1, -1, False, 0, 4, 0, -1,
                        (0, 0), False, False, None, ())
    visible = run.visible
    see_all = bool(getattr(run, "see_all", False))
    tile_at = floor.tile_at
    reveal = bool(getattr(run, "map_reveal", False))
    director = run.director
    fight_set = set(id(e) for e in director.enemies) if director.active else ()
    boss_obj = run.boss
    creatures = []
    threats = []
    boss_view = None
    for e in run.enemies:
        if not e.alive or getattr(e, "dead", False):
            continue
        if not (see_all or tile_at(e.pos) in visible):
            continue
        if getattr(e, "under", False) and e is not boss_obj:
            # ── v3-b9 ── Hverafugl í kafi teiknar ekkert (ekki einu sinni augu): leikmaður sér
            # aðeins tóma sprunguna. Áður var hann í myndinni á gamla staðnum og botinn beið
            # við tóma sprungu eftir fugli sem kom upp annars staðar
            continue
        if e is not boss_obj and _draws_nothing(e):
            # ── V50 ── sama um aðrar verur sem teikna ekkert um stund: Svipur horfinn
            # (`gone`) og Skotta í blikki (`blink_ms`; aðeins agnirnar sjást)
            continue
        is_boss = e is boss_obj
        lit = bool(getattr(e, "lit", True))
        shown = bool(e.show_sprite()) if hasattr(e, "show_sprite") else lit
        hidden = bool(getattr(e, "hidden", False))
        eyes_only = not shown
        # ── V35 ── Lagarfljótsormurinn: upplýstur sést hann (skugginn undir ísnum eða
        # höfuðið); í kafi utan ljóss sést ekkert af honum (viðvaranir hans sjást samt, svo
        # `hidden` sjálft er óbreytt), og í kafi bítur ekkert á hann (leikmaður sér
        # „Ósæranlegur“)
        view_hidden = hidden
        view_invuln = bool(getattr(e, "invulnerable", False))
        if is_boss and getattr(e, "boss_id", None) == "ormur":
            shown = lit or see_all
            eyes_only = not shown
            if getattr(e, "submerged", False):
                view_hidden = hidden or not shown
                view_invuln = True
        key = memory.key(e)
        x, y = float(e.pos.x), float(e.pos.y)
        if eyes_only and not is_boss and eyes_mode == EYES_NONE:
            continue
        vx, vy = _vel(e)
        if eyes_only and eyes_mode != EYES_DIR:
            vx = vy = 0.0
        if is_boss:
            boss_view = BossView(
                key, str(e.boss_id), x, y, vx, vy, float(e.radius), int(e.phase),
                "" if (eyes_only and eyes_mode == EYES_NONE) else str(e.fsm.state),
                float(e.fsm.time_ms), str(e.pattern or ""), str(e.last_pattern or ""),
                _hp_frac(e), eyes_only, view_invuln,                        # ── V35 ──
                bool(getattr(e, "dazed", False)), bool(getattr(e, "daybreak", False)),
                bool(getattr(e, "shielded", False)), view_hidden,           # ── V35 ──
                bool(getattr(e, "revealed", False)), lit, False)
        else:
            eid = str(e.enemy_id)
            creatures.append(Creature(
                key, eid, x, y, vx, vy, float(e.radius), eyes_only,
                "" if eyes_only else str(e.fsm.state),
                -1.0 if eyes_only else _hp_frac(e), bool(getattr(e, "elite", False)),
                bool(getattr(e, "has_loot", False)) and not eyes_only,
                _room_index(floor, x, y), id(e) in fight_set,
                bool(getattr(e, "invulnerable", False)) and not eyes_only,
                eid in SHOOTERS))
        # ── V35 ── opna vök Ormsins sést (vatnið er teiknað): ófært svæði sem botinn
        # forðast (mjúk hætta: meiðir ekki, aldrei Dash), líka þegar Ormurinn sjálfur sést ekki
        water = getattr(e, "water_attack", None) if is_boss else None
        if callable(water):
            wa = water()
            if wa is not None:
                wkey = _episode_key(key, 11, memory.first_seen((key, "vok"), step))
                threats.append(_attack_threat(memory, wa, e.enemy_id)._replace(
                    key=wkey, soft=True, t_left=0.0))
        if hidden:
            continue
        # Viðvaranir utan CollisionSystem (V06) og miðunarlínur
        try:
            shapes = e.threat_shapes()
        except Exception:      # pragma: no cover - vera án threat_shapes
            shapes = ()
        for n, a in enumerate(shapes):
            t = _attack_threat(memory, a, e.enemy_id)
            soft = t.damage <= 0 and _soft_warning(e, a)
            t_left, age, first = _warning_timing(e, a, memory, (key, n), step)
            if a is getattr(e, "warning", None):
                tkey = memory.key(a)
            else:
                tkey = _episode_key(key, n, first)
            threats.append(t._replace(soft=soft, t_left=t_left, age=age, key=tkey))
        state = getattr(e, "fsm", None)
        state = state.state if state is not None else ""
        cfg = getattr(e, "cfg", None) or {}
        if state == "windup" and hasattr(e, "aim_dir") and isinstance(cfg, dict):
            rng_px = next((float(cfg[k]) for k in AIM_RANGE_KEYS if k in cfg), 0.0)
            if rng_px > 0:
                width = next((float(cfg[k]) for k in AIM_WIDTH_KEYS if k in cfg),
                             AIM_DEFAULT_WIDTH)
                d = e.aim_dir
                speed = next((float(cfg[k]) for k in SPEED_KEYS if k in cfg), 0.0)
                tl = max(0.0, (float(cfg.get("windup_ms", 600)) - e.fsm.time_ms) / 1000.0)
                if speed > 0:
                    tl += math.hypot(player.x - x, player.y - y) / speed
                ekey = _episode_key(key, 8, memory.first_seen((key, "aim"), step))
                threats.append(Threat(ekey, "segment", (x, y, x + d.x * rng_px,
                                                        y + d.y * rng_px, width),
                                      tl, e.fsm.time_ms / 1000.0,
                                      int(cfg.get("damage", 1) or 1), False, str(e.enemy_id),
                                      speed))
        elif state == "hook" and hasattr(e, "aim_dir"):
            reach = float(getattr(e, "hook_max", cfg.get("hook_range", 150)) or 150)
            d = e.aim_dir
            ekey = _episode_key(key, 9, memory.first_seen((key, "hook"), step))
            threats.append(Threat(ekey, "segment", (x, y, x + d.x * reach, y + d.y * reach,
                                                    AIM_DEFAULT_WIDTH), 0.0, 1.0, 1, False,
                                  str(e.enemy_id), 0.0))
        charge = state in CHARGE_STATES or (is_boss and getattr(e, "pattern", None) == "charge"
                                            and state == "active")
        if charge and hasattr(e, "charge_dir"):
            d = e.charge_dir
            far = _wall_point(floor, x, y, d.x, d.y)
            width = CHARGE_WIDTH
            if is_boss:
                width = float(e.pattern_cfg("charge").get("width", 36))
            ekey = _episode_key(key, 10, memory.first_seen((key, "charge"), step))
            threats.append(Threat(ekey, "segment", (x, y, far[0], far[1], width + 2 * e.radius
                                                    if not is_boss else width),
                                  0.0, 1.0, int(cfg.get("damage", 2) or 2), False,
                                  str(e.enemy_id), 0.0))
    # Árásarform í CollisionSystem (upprunatile í sjónlínu, eins og teikningin)
    for a in run.collision.attacks:
        if a.phase == "done" or (a.damage <= 0):
            continue
        if not (see_all or tile_at(a.pos) in visible):
            continue
        t = _attack_threat(memory, a)
        if a.shape == "ring":
            spd, mx = (0.0, 0.0)
            src = getattr(a, "source", None)
            if src is not None:
                spd, mx = _ring_speed(src)
            t = t._replace(a=(t.a[0], t.a[1], t.a[2], t.a[3], spd, mx), speed=spd)
        threats.append(t)
    # Skot óvina
    for p in run.projectiles.active:
        if not p.alive or p.owner != "enemy":
            continue
        if not (see_all or tile_at(p.pos) in visible):
            continue
        vx, vy = float(p.velocity.x), float(p.velocity.y)
        sp = math.hypot(vx, vy)
        if sp <= PROJ_MIN_SPEED:
            continue
        rem = max(0.0, float(p.max_range) - float(p.traveled))
        ux, uy = vx / sp, vy / sp
        px, py = float(p.pos.x), float(p.pos.y)
        d = math.hypot(player.x - px, player.y - py)
        pkey = memory.key(p)
        pkey = _episode_key(pkey, 11, memory.first_seen((pkey, "proj"), step))
        threats.append(Threat(pkey, "segment",
                              (px, py, px + ux * rem, py + uy * rem, 2.0 * float(p.radius)),
                              d / sp, 1.0, int(getattr(p, "damage", 1) or 1), False,
                              "projectile", sp))
    # Svæði á gólfi (Kuldaský): meiða ekki en draga lýsi og hægja
    for z in run.zones:
        if not getattr(z, "alive", True):
            continue
        if not (see_all or tile_at(z.pos) in visible):
            continue
        threats.append(Threat(memory.key(z), "circle", (float(z.pos.x), float(z.pos.y),
                                                        float(z.radius)),
                              0.0, 1.0, 0, True, str(getattr(z, "kind", "zone")), 0.0))
    # Hlutir
    hall = floor.boss_room
    props = []
    seen = floor.seen
    stairs_view = None
    for prop in run.props:
        if not prop.alive:
            continue
        name = type(prop).__name__
        kind = _PROP_KINDS.get(name)
        if kind is None:
            continue
        x, y = float(prop.pos.x), float(prop.pos.y)
        tile = tile_at(prop.pos)
        if not (see_all or tile in seen or reveal and kind in ("chest", "rune_stone", "merchant")):
            continue
        in_hall = hall is not None and hall.contains_tile(*tile)
        lit = bool(getattr(prop, "lit", False))
        used = bool(getattr(prop, "used", False))
        if kind == "page":
            used = getattr(prop, "prompt_key", None) is None
        view = Prop(memory.key(prop), kind, x, y, lit, used, _room_index(floor, x, y), in_hall)
        props.append(view)
        if kind == "stairs":
            stairs_view = view
    pickups = []
    for pk in run.pickups:
        if not pk.alive:
            continue
        if not (see_all or tile_at(pk.pos) in visible):
            continue
        pickups.append(Pickup(memory.key(pk), str(pk.kind), float(pk.pos.x), float(pk.pos.y),
                              float(pk.life_ms)))
    rooms = []
    hall_view = None
    for room in floor.rooms:
        if room.state == "unseen" and not reveal:
            continue
        rv = RoomView(room.index, room.type, room.state, room.x, room.y, room.w, room.h)
        rooms.append(rv)
        if room is hall:
            hall_view = rv
    target = run.player.target_prop
    prompt = memory.key(target) if target is not None and target.alive else -1
    memory.advance(step)
    cam = run.camera.offset() if run.camera is not None else (0, 0)
    cur = run.room
    from ..world.run_context import SEALS_REQUIRED
    return Snapshot(
        step, float(ctx.time_s), skill, overlay, player, tuple(creatures), boss_view,
        tuple(threats), tuple(props), tuple(pickups), tuple(rooms), floor, memory.key(floor),
        int(ctx.biome_index), hall_view, cur.index if cur is not None else -1,
        director.room.index if director.active and director.room is not None else -1,
        bool(ctx.boss_fight), int(ctx.seals), int(SEALS_REQUIRED), int(ctx.silver), prompt,
        (float(cam[0]), float(cam[1])), run.shadow is not None, reveal, stairs_view,
        tuple(ctx.runes))


_PROP_KINDS = {"Brazier": "brazier", "Barrel": "barrel", "Chest": "chest",
               "RuneStone": "rune_stone", "Npc": "merchant", "Stairs": "stairs",
               "StavePage": "page", "EventProp": "event", "EncounterProp": "event",
               "BoliHide": "hide",
               "Bell": "bell"}                  # ── V34 ── klukka Djáknans (lit = eldstæðið logar)


def _episode_key(key, n, first):
    """Lykill einnar viðvörunar veru (vera, tegund, fyrsta skref): hver ný viðvörun fær sitt
    eigið kast um hvort botinn tekur eftir henni."""
    return (int(key) * 16 + int(n)) * 1000003 + int(first) + 10 ** 7


def _warning_timing(enemy, attack, memory, tag, step):
    """(t_left, age) viðvörunar úr threat_shapes(): eigin tími hennar ef hún telur (t.d.
    áhlaupslína Nátttröllsins), annars staða verunnar (Windup/telegraph), áhlaup
    Jólakattarins (stökk eða bil í keðju), og annars hve lengi hún hefur sést samfellt."""
    tele_s = float(attack.telegraph_ms) / 1000.0
    first = memory.first_seen(tag, step)
    t_left, age = _warning_times(enemy, attack, tele_s, (step - first) * FIXED_DT)
    return t_left, age, first


def _warning_times(enemy, attack, tele_s, seen_s):
    if attack.phase != "telegraph":
        return 0.0, tele_s + attack.time_ms / 1000.0
    if attack.time_ms > 0.0:
        return max(0.0, tele_s - attack.time_ms / 1000.0), attack.time_ms / 1000.0
    fsm = getattr(enemy, "fsm", None)
    state = fsm.state if fsm is not None else ""
    sub = getattr(enemy, "pounce_sub", None)
    if sub == "jump":
        return 0.0, max(seen_s, 1.0)
    if sub == "gap":
        cfg = enemy.pattern_cfg("pounce")
        left = max(0.0, (float(cfg["chain_gap_ms"]) - float(enemy._pounce_t)) / 1000.0)
        return left, max(seen_s, 1.0)
    if state in ("windup", "telegraph") and fsm is not None:
        el = fsm.time_ms / 1000.0
        return max(0.0, tele_s - el), max(el, seen_s)
    return max(0.0, tele_s - seen_s), seen_s


def _soft_warning(enemy, attack):
    """Viðvörun sem boðar ekkert damage (væl Útburðar, Kuldaský Skottu, Öskur Nátttröllsins)."""
    name = type(attack).__name__
    if name == "WailWarning":
        return True
    eid = getattr(enemy, "enemy_id", "")
    if eid == "skotta":
        return True
    if getattr(enemy, "pattern", None) == "roar":
        return True
    return False


def _wall_point(floor, x, y, dx, dy):
    """Fyrsti veggur á línunni frá (x, y) í stefnu (dx, dy) (gróft, 4 px skref)."""
    n = math.hypot(dx, dy)
    if n <= 1e-9:
        return x, y
    dx, dy = dx / n, dy / n
    step = 4.0
    for i in range(1, 200):
        px, py = x + dx * step * i, y + dy * step * i
        if floor.is_wall(int(px // TILE), int(py // TILE)):
            return px, py
    return x + dx * 800.0, y + dy * 800.0


def weapon_profile_range(weapon_id):
    """Drægni grunnárásar vopnsins (px) úr config (aðeins lesið)."""
    cfg = WEAPONS.get(weapon_id, {}).get("lmb", {})
    return float(cfg.get("range", 30))


__all__ = ["BossView", "Creature", "Memory", "Overlay", "Pickup", "PlayerView", "Prop",
           "RoomView", "Snapshot", "Threat", "hits", "snapshot", "SKILL_EYES"]
