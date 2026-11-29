"""Árekstrar (kafli 24): hringur á móti tile-AABB, formpróf, DDA, árásir og CollisionSystem.

Færsla fer x-ás fyrst og svo y-ás, svo verur stöðvast við vegg og renna
meðfram honum. Formprófin eru hrein föll (horn í gráðum, 0° til hægri,
y vex niður) og prófuð án teikningar.
"""

import math

import pygame
from pygame.math import Vector2

from ..config import COLORS, TILE, TIMING
from ..core.spatial import SpatialHash
from .damage import compute_damage

# Nákvæmni snertingar: helmingunarleit þar til bilið er minna en þetta (px).
_CONTACT_EPS = 0.001
_SEARCH_ITERS = 40


def circle_hits_wall(is_wall, x, y, radius):
    """True ef hringurinn skarast við eitthvert vegg-tile (snerting telst ekki)."""
    r2 = radius * radius
    tx0 = math.floor((x - radius) / TILE)
    tx1 = math.floor((x + radius) / TILE)
    ty0 = math.floor((y - radius) / TILE)
    ty1 = math.floor((y + radius) / TILE)
    for ty in range(ty0, ty1 + 1):
        top = ty * TILE
        cy = min(max(y, top), top + TILE)
        dy = y - cy
        for tx in range(tx0, tx1 + 1):
            if not is_wall(tx, ty):
                continue
            left = tx * TILE
            cx = min(max(x, left), left + TILE)
            dx = x - cx
            if dx * dx + dy * dy < r2:
                return True
    return False


def _move_axis(is_wall, x, y, radius, d, axis):
    """Færir um d á einum ás. Skilar (nýtt gildi á ásnum, hit)."""
    start = x if axis == 0 else y

    def blocked(v):
        if axis == 0:
            return circle_hits_wall(is_wall, v, y, radius)
        return circle_hits_wall(is_wall, x, v, radius)

    target = start + d
    if not blocked(target):
        return target, False
    if blocked(start):
        # Byrjaði inni í vegg: hreyfist ekki inn í annan vegg.
        return start, True
    lo, hi = 0.0, 1.0          # lo: laust, hi: rekst á
    for _ in range(_SEARCH_ITERS):
        if (hi - lo) * abs(d) < _CONTACT_EPS:
            break
        mid = (lo + hi) / 2
        if blocked(start + d * mid):
            hi = mid
        else:
            lo = mid
    return start + d * lo, True


def move_circle(is_wall, pos, radius, delta):
    """Færir hring um delta (x fyrst, svo y). Skilar (ný staða, hit_x, hit_y).

    Færslunni er skipt í undirskref sem eru styttri en radíusinn svo hringurinn
    fari aldrei í gegnum vegg.
    """
    x, y = float(pos[0]), float(pos[1])
    dx, dy = float(delta[0]), float(delta[1])
    max_step = max(radius * 0.5, 0.5)
    steps = max(1, math.ceil(max(abs(dx), abs(dy)) / max_step))
    sx, sy = dx / steps, dy / steps
    hit_x = hit_y = False
    for _ in range(steps):
        if sx != 0.0:
            x, h = _move_axis(is_wall, x, y, radius, sx, 0)
            hit_x = hit_x or h
        if sy != 0.0:
            y, h = _move_axis(is_wall, x, y, radius, sy, 1)
            hit_y = hit_y or h
    return Vector2(x, y), hit_x, hit_y


# ── Hrein formpróf (kafli 24): horn í gráðum, 0° til hægri, y vex niður ──
def dist_point_segment(p, a, b):
    """Fjarlægð punkts p frá strikinu a→b."""
    px, py = float(p[0]), float(p[1])
    ax, ay = float(a[0]), float(a[1])
    bx, by = float(b[0]), float(b[1])
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 <= 0.0:
        return math.hypot(px - ax, py - ay)
    t = ((px - ax) * dx + (py - ay) * dy) / l2
    t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def angle_diff(a_deg, b_deg):
    """a − b í gráðum, klemmt í [−180, 180)."""
    return (a_deg - b_deg + 180.0) % 360.0 - 180.0


def sector_hit(origin, direction_deg, arc_deg, range_px, target_pos, target_radius=0.0):
    """hit = d <= range + r and abs(a) <= arc / 2 + degrees(asin(min(1, r / d))); d == 0 hittir."""
    dx = float(target_pos[0]) - float(origin[0])
    dy = float(target_pos[1]) - float(origin[1])
    d = math.hypot(dx, dy)
    r = float(target_radius)
    if d == 0.0:
        return True
    if d > range_px + r:
        return False
    a = angle_diff(math.degrees(math.atan2(dy, dx)), direction_deg)
    return abs(a) <= arc_deg / 2 + math.degrees(math.asin(min(1.0, r / d)))


def circle_hit(center, radius, target_pos, target_radius=0.0):
    d = math.hypot(float(target_pos[0]) - float(center[0]),
                   float(target_pos[1]) - float(center[1]))
    return d <= radius + target_radius


def segment_hit(p0, p1, width, target_pos, target_radius=0.0):
    """Strik með breidd: fjarlægð frá strikinu <= width / 2 + r."""
    return dist_point_segment(target_pos, p0, p1) <= width / 2 + target_radius


def ring_hit(center, radius, thickness, target_pos, target_radius=0.0):
    """Gjörð: abs(d − radius) <= thickness / 2 + r."""
    d = math.hypot(float(target_pos[0]) - float(center[0]),
                   float(target_pos[1]) - float(center[1]))
    return abs(d - radius) <= thickness / 2 + target_radius


def swept_hit(p0, p1, proj_radius, target_pos, target_radius):
    """Skot sem fer úr p0 í p1 í einu skrefi: strikið á móti hring (kafli 24)."""
    return dist_point_segment(target_pos, p0, p1) <= proj_radius + target_radius


def raycast_wall(is_wall, p0, p1):
    """DDA-ganga eftir tile-gridinu: fyrsti punktur á p0→p1 inni í vegg-tile (Vector2), eða None."""
    x0, y0 = float(p0[0]), float(p0[1])
    x1, y1 = float(p1[0]), float(p1[1])
    tx, ty = math.floor(x0 / TILE), math.floor(y0 / TILE)
    if is_wall(tx, ty):
        return Vector2(x0, y0)
    dx, dy = x1 - x0, y1 - y0
    if dx == 0.0 and dy == 0.0:
        return None
    inf = math.inf
    if dx > 0:
        step_x, t_max_x, t_dx = 1, ((tx + 1) * TILE - x0) / dx, TILE / dx
    elif dx < 0:
        step_x, t_max_x, t_dx = -1, (tx * TILE - x0) / dx, -TILE / dx
    else:
        step_x, t_max_x, t_dx = 0, inf, inf
    if dy > 0:
        step_y, t_max_y, t_dy = 1, ((ty + 1) * TILE - y0) / dy, TILE / dy
    elif dy < 0:
        step_y, t_max_y, t_dy = -1, (ty * TILE - y0) / dy, -TILE / dy
    else:
        step_y, t_max_y, t_dy = 0, inf, inf
    while True:
        if t_max_x < t_max_y:
            t = t_max_x
            tx += step_x
            t_max_x += t_dx
        else:
            t = t_max_y
            ty += step_y
            t_max_y += t_dy
        if t > 1.0:
            return None
        if is_wall(tx, ty):
            return Vector2(x0 + dx * t, y0 + dy * t)


def has_los(is_wall, p0, p1):
    return raycast_wall(is_wall, p0, p1) is None


# ── Árásarform óvina með telegraph ────────────────
ATTACK_SHAPES = {
    "circle": ("center", "radius"),
    "sector": ("origin", "direction_deg", "arc_deg", "range_px"),
    "segment": ("p0", "p1", "width"),
    "ring": ("center", "radius", "thickness"),
}
_POINT_PARAMS = ("center", "origin", "p0", "p1")
SECTOR_DRAW_STEP_DEG = 8        # bogi geirans teiknaður sem marghyrningur með ≤ 8° bilum
TELEGRAPH_LINE_PX = 1           # útlína formsins meðan á telegraph stendur
TELEGRAPH_CORE_DIM = 0.35       # fyllti kjarninn í telegraph: danger-liturinn × 0.35 (ADD-lagið)
_PHASE_EPS_MS = 1e-6

# ── V19 ── stíll viðvarana (Stillingar → Aðgengi); Game.apply_settings kallar á
# set_telegraph_style. TELEGRAPH_LINE_PX og TELEGRAPH_CORE_DIM eru venjulegi stíllinn.
TELEGRAPH_CLEAR_LINE_PX = 2         # „Skýrari viðvaranir“: útlína 2 px í stað 1 px …
TELEGRAPH_CLEAR_CORE_DIM = 0.5      # … kjarni 50 % í stað 35 % …
TELEGRAPH_CLEAR_INNER = "#FFFFFF"   # … og hvít 1 px lína innan við útlínuna; áfram rautt
TELEGRAPH_STYLE = {"line_px": TELEGRAPH_LINE_PX, "core_dim": TELEGRAPH_CORE_DIM,
                   "inner": None, "blink": True}


def set_telegraph_style(clear=False, blink=True):
    """Stíll allra viðvarana: clear → 2 px útlína, hvít 1 px innri lína og kjarni 50 %;
    blink=False → viðvaranir sem blikka (TIMING["telegraph_blink_hz"]) eru stöðugar."""
    clear = bool(clear)
    TELEGRAPH_STYLE.update(
        line_px=TELEGRAPH_CLEAR_LINE_PX if clear else TELEGRAPH_LINE_PX,
        core_dim=TELEGRAPH_CLEAR_CORE_DIM if clear else TELEGRAPH_CORE_DIM,
        inner=TELEGRAPH_CLEAR_INNER if clear else None,
        blink=bool(blink))
    return dict(TELEGRAPH_STYLE)


def telegraph_blink_on(elapsed_ms):
    """True ef viðvörun sem blikkar sést `elapsed_ms` eftir að hún hófst (fyrri helmingur
    hverrar lotu: `int(t // hálf lota) % 2 == 0`); alltaf True þegar blikk er af."""
    if not TELEGRAPH_STYLE["blink"]:
        return True
    half = 1000.0 / (2 * TIMING["telegraph_blink_hz"])
    return int(elapsed_ms // half) % 2 == 0


def draw_telegraph_ring(surf, color, center, radius):
    """── V19 (ákvörðun J, samsetning bylgju 4) ── viðvörunarhringur utan Attack (spawn-
    staðir bylgna, Þorgeirsboli, Haugbúi, Galdraveður) í stíl TELEGRAPH_STYLE: útlína
    `line_px` í `color` (áfram rautt) og, í „Skýrari viðvaranir“, hvít 1 px lína innan
    við hana ef hringurinn rúmar hana. Venjulegi stíllinn teiknar nákvæmlega það sama og
    `pygame.draw.circle(surf, color, center, radius, TELEGRAPH_LINE_PX)`."""
    style = TELEGRAPH_STYLE
    line = style["line_px"]
    pygame.draw.circle(surf, color, center, radius, line)
    inner = radius - line
    if style["inner"] is not None and inner >= 1:
        pygame.draw.circle(surf, pygame.Color(style["inner"]), center, inner, 1)


class Attack:
    """Árásarform óvinar: "telegraph" → "active" → "done" (kafli 11 og 24).

    Færibreytur formsins eru eigindi (t.d. attack.p1) og mega breytast meðan á
    telegraph stendur. Virka fasinn varir í minnst einn ramma.
    """

    def __init__(self, shape, damage, telegraph_ms, active_ms, source=None,
                 source_id=None, **params):
        if shape not in ATTACK_SHAPES:
            raise ValueError(shape)
        missing = [k for k in ATTACK_SHAPES[shape] if k not in params]
        if missing:
            raise ValueError(missing)
        self.shape = shape
        self.damage = int(damage)
        self.telegraph_ms = float(telegraph_ms)
        self.active_ms = float(active_ms)
        self.source = source
        self._source_id = source_id
        for k, v in params.items():
            setattr(self, k, Vector2(v) if k in _POINT_PARAMS else v)
        self.phase = "telegraph"
        self.time_ms = 0.0          # tími í núverandi fasa
        self.resolved = False
        self.dodged = False

    @property
    def source_id(self):
        if self._source_id is not None:
            return self._source_id
        return getattr(self.source, "source_id", None)

    @property
    def pos(self):
        """Uppruni formsins; knockback Sunnu er frá honum."""
        if self.shape == "sector":
            return self.origin
        if self.shape == "segment":
            return self.p0
        return self.center

    @property
    def active(self):
        return self.phase == "active"

    @property
    def done(self):
        return self.phase == "done"

    def update(self, dt):
        if self.phase == "done":
            return
        self.time_ms += dt * 1000.0
        if self.phase == "telegraph":
            if self.time_ms >= self.telegraph_ms - _PHASE_EPS_MS:
                self.time_ms = max(0.0, self.time_ms - self.telegraph_ms)
                self.phase = "active"
        elif self.time_ms >= self.active_ms - _PHASE_EPS_MS:
            self.phase = "done"

    def shape_hits(self, target_pos, target_radius=0.0):
        s = self.shape
        if s == "circle":
            return circle_hit(self.center, self.radius, target_pos, target_radius)
        if s == "sector":
            return sector_hit(self.origin, self.direction_deg, self.arc_deg,
                              self.range_px, target_pos, target_radius)
        if s == "segment":
            return segment_hit(self.p0, self.p1, self.width, target_pos, target_radius)
        return ring_hit(self.center, self.radius, self.thickness, target_pos, target_radius)

    def hits(self, target_pos, target_radius):
        return self.phase == "active" and self.shape_hits(target_pos, target_radius)

    # ── Teikning (emissive-lagið) ─────────────────
    def telegraph_visible(self):
        """Útlínan sést allan telegraph-tímann (mynd 12: blikkar ekki)."""
        return self.phase == "telegraph"

    def telegraph_fraction(self):
        """Hlutfall telegraph sem er liðið (0 → 1): stærð fyllta kjarnans."""
        if self.phase != "telegraph":
            return 1.0
        if self.telegraph_ms <= 0:
            return 1.0
        return max(0.0, min(1.0, self.time_ms / self.telegraph_ms))

    def draw_emissive(self, surf, cam, alpha=None):
        """Telegraph: heil útlína formsins (TELEGRAPH_LINE_PX) og fylltur kjarni í
        sama formi sem vex línulega úr engu í fulla stærð, dimmari en útlínan
        (TELEGRAPH_CORE_DIM). Virkt: allt formið fyllt í fullum lit (mynd 12)."""
        if self.phase == "done":
            return
        color = pygame.Color(COLORS["danger"])
        if self.phase == "telegraph":
            style = TELEGRAPH_STYLE                      # ── V19 ── set_telegraph_style
            f = self.telegraph_fraction()
            core = pygame.Color(*(int(c * style["core_dim"]) for c in color[:3]))
            if f > 0:
                self._draw_shape(surf, cam, core, 0, f)
            self._draw_shape(surf, cam, color, style["line_px"], 1.0)
            if style["inner"] is not None:
                self._draw_shape(surf, cam, pygame.Color(style["inner"]), 1, 1.0,
                                 inset=style["line_px"])
        else:
            self._draw_shape(surf, cam, color, 0, 1.0)

    def _draw_shape(self, surf, cam, color, width, f, inset=0):
        """Formið með stærðarhlutfalli f (hringur: radíus; geiri: drægni; gjörð:
        þykkt; strik: lengd frá p0). width 0 = fyllt. V19: `inset` px inn fyrir
        útlínuna (hvíta innri línan í „Skýrari viðvaranir“)."""
        ox, oy = cam[0], cam[1]

        def scr(v):
            return (round(v[0] - ox), round(v[1] - oy))

        s = self.shape
        if s == "circle":
            r = round(self.radius * f) - inset
            if r < 1:
                return
            pygame.draw.circle(surf, color, scr(self.center), r, width)
        elif s == "ring":
            c = scr(self.center)
            thick = self.thickness * f
            outer = round(self.radius + thick / 2) - inset
            inner = max(0, round(self.radius - thick / 2))
            if inner > 0:
                inner += inset
            if outer < 1 or (inset and inner >= outer):
                return
            if width:
                pygame.draw.circle(surf, color, c, outer, width)
                if inner > 0:
                    pygame.draw.circle(surf, color, c, inner, width)
            else:
                pygame.draw.circle(surf, color, c, outer, max(1, outer - inner))
        elif s == "sector":
            rng = self.range_px * f - inset
            if rng < 1:
                return
            o = Vector2(self.origin)
            n = max(2, math.ceil(self.arc_deg / SECTOR_DRAW_STEP_DEG) + 1)
            start = self.direction_deg - self.arc_deg / 2
            tip = o
            if inset and self.arc_deg < 180:
                half = math.radians(self.arc_deg / 2)
                a = math.radians(self.direction_deg)
                tip = o + Vector2(math.cos(a), math.sin(a)) * (inset / max(0.2, math.sin(half)))
            pts = [scr(tip)]
            for i in range(n):
                a = math.radians(start + self.arc_deg * i / (n - 1))
                pts.append(scr(o + Vector2(math.cos(a), math.sin(a)) * rng))
            pygame.draw.polygon(surf, color, pts, width)
        else:
            p0, p1 = Vector2(self.p0), Vector2(self.p1)
            d = (p1 - p0) * f
            if d.length_squared() <= 0:
                if f > 0:
                    r = max(1, round(self.width / 2)) - inset
                    if r >= 1:
                        pygame.draw.circle(surf, color, scr(p0), r, width)
                return
            u = d.normalize()
            if inset:
                if d.length() <= 2 * inset or self.width / 2 <= inset:
                    return
                p0 = p0 + u * inset
                d = d - u * (2 * inset)
            p1 = p0 + d
            n = Vector2(-u.y, u.x) * (self.width / 2 - inset)
            pts = [scr(p0 + n), scr(p1 + n), scr(p1 - n), scr(p0 - n)]
            pygame.draw.polygon(surf, color, pts, width)


# ── CollisionSystem (kafli 20 og 24) ──────────────
SEPARATION_SPEED = 60       # óvinir ýtast í sundur á 60 px/s (kafli 11 og 24)
QUERY_MARGIN_PX = 16        # spássía á fyrirspurnum: verur hreyfast eftir rebuild()


def _is_down(obj):
    return not obj.alive or getattr(obj, "dead", False)


def _untouchable(obj):
    """── X22 (samsetning bylgju 6) ── fallin, eða `intangible` (Hverafugl í kafi, Svipur
    horfinn, Bjúgnakrækir uppi í rjáfri, Giljagaur í gili): árásir Sunnu sleppa henni."""
    return _is_down(obj) or getattr(obj, "intangible", False)


class CollisionSystem:
    """Allir árekstrar hvers skrefs: óvinir hver á móti öðrum, árásir og skot.

    v3 · V23: `damage_mods` er listi falla `fn(target) -> margfaldari` (tómur sjálfgefið)
    sem margfaldast við `vulnerable_mult` í deal_damage (rúnin Skelfir; ný hæð fær nýtt
    CollisionSystem, svo sá sem bætir við tengir sig aftur). `deal_damage(..., dot=True)`
    (Sólbruni) sendir `dot=True` í damage_dealt; annars eru gögnin óbreytt."""

    def __init__(self, floor, bus=None):
        self.floor = floor
        self.bus = bus
        self.hash = SpatialHash()
        self.attacks = []
        self._max_radius = 0.0
        self.damage_mods = []           # V23: [fn(target) -> margfaldari]

    def _emit(self, event, **data):
        if self.bus is not None:
            self.bus.emit(event, **data)

    def _is_wall(self, tx, ty):
        return self.floor is not None and self.floor.is_wall(tx, ty)

    # ── SpatialHash ───────────────────────────────
    def rebuild(self, enemies):
        h = self.hash
        h.clear()
        max_r = 0.0
        for e in enemies:
            if not e.alive:
                continue
            h.insert(e, e.pos.x, e.pos.y, e.radius)
            max_r = max(max_r, e.radius)
        self._max_radius = max_r

    def near(self, pos, radius):
        return self.hash.query_circle(float(pos[0]), float(pos[1]), radius + QUERY_MARGIN_PX)

    # ── Óvinur á móti óvini ───────────────────────
    def separate(self, enemies, dt):
        max_move = SEPARATION_SPEED * dt
        if max_move <= 0:
            return
        pushes = []
        order = None                # röð í enemies: jafntefli á sama stað (endurtakanlegt)
        for a in enemies:
            if _is_down(a):
                continue
            push = Vector2(0, 0)
            for b in self.near(a.pos, a.radius + self._max_radius):
                if b is a or _is_down(b):
                    continue
                diff = a.pos - b.pos
                d = diff.length()
                overlap = a.radius + b.radius - d
                if overlap <= 0:
                    continue
                if d > 0:
                    away = diff / d
                else:
                    if order is None:
                        order = {id(e): i for i, e in enumerate(enemies)}
                    ia = order[id(a)]
                    ib = order.get(id(b), len(enemies))
                    away = Vector2(1, 0) if ia < ib else Vector2(-1, 0)
                push += away * (overlap / 2)
            if push.length_squared() > 0:
                if push.length() > max_move:
                    push.scale_to_length(max_move)
                pushes.append((a, push))
        for a, push in pushes:
            if self.floor is not None:
                a.pos, _, _ = move_circle(self.floor.is_wall, a.pos, a.radius, push)
            else:
                a.pos += push

    # ── Árásir Sunnu ──────────────────────────────
    def melee(self, origin, direction_deg, arc_deg, range_px):
        out = []
        for e in self.near(origin, range_px + self._max_radius):
            if _untouchable(e):                     # ── X22 ──
                continue
            if sector_hit(origin, direction_deg, arc_deg, range_px, e.pos, e.radius):
                out.append(e)
        return out

    def deal_damage(self, target, base, bonus=0.0, crit=False, source=None, knockback=None,
                    melee=False, dot=False):
        if _untouchable(target):                    # ── X22 ── ekkert damage_blocked
            return 0
        vulnerable = getattr(target, "vulnerable_mult", 1.0)
        for mod in self.damage_mods:                # V23: tómt sjálfgefið (sama tala)
            vulnerable *= mod(target)
        amount = compute_damage(base, bonus=bonus, crit=crit, vulnerable=vulnerable,
                                dark_draugur=getattr(target, "dark_halved", False))
        if not target.take_damage(amount, source):
            # v3 · V10: höggið hafði engin áhrif (Skuggabaldur, skjöldur, …); damage_dealt
            # er ALDREI sent. RunState (GuideDirector) svarar ef veran sést.
            self._emit("damage_blocked", target=target, pos=Vector2(target.pos),
                       source=source)
            return 0
        if knockback is not None and hasattr(target, "apply_knockback"):
            target.apply_knockback(knockback)
        data = {"amount": amount, "crit": bool(crit), "source": source,
                "pos": Vector2(target.pos), "target": target, "melee": bool(melee)}
        if dot:
            data["dot"] = True                      # V23: Sólbruni (sjá docstring)
        self._emit("damage_dealt", **data)
        return amount

    # ── Árásarform óvina á móti Sunnu ─────────────
    def add_attack(self, attack):
        self.attacks.append(attack)
        return attack

    @staticmethod
    def _can_hit(player):
        return player is not None and not getattr(player, "dead", False)

    def update_attacks(self, dt, player):
        for a in self.attacks:
            a.update(dt)
            if a.phase != "active" or a.resolved or not self._can_hit(player):
                continue
            if not a.hits(player.pos, player.radius):
                continue
            if player.invulnerable:
                a.resolved = True
                a.dodged = True
                self._emit("iframe_dodge", source_id=a.source_id)
            elif player.take_damage(a.damage, a):
                a.resolved = True
                # v3 · V10: árásarform (telegraph) meiddi Sunnu (regluspjaldið "telegraph")
                self._emit("telegraph_hit", source_id=a.source_id)
        if any(a.phase == "done" for a in self.attacks):
            self.attacks = [a for a in self.attacks if a.phase != "done"]

    # ── Skot (kafli 22, skref 4–5) ────────────────
    def step_projectiles(self, projectiles, enemies, player, dt):
        for p in list(projectiles):
            if p.alive:
                self._step_projectile(p, player, dt)

    def _segment_candidates(self, p0, p1, pad):
        x0, x1 = min(p0.x, p1.x) - pad, max(p0.x, p1.x) + pad
        y0, y1 = min(p0.y, p1.y) - pad, max(p0.y, p1.y) + pad
        return self.hash.query(x0, y0, x1, y1)

    def _step_projectile(self, p, player, dt):
        p.prev_pos = Vector2(p.pos)
        p0 = Vector2(p.pos)
        step = p.velocity * dt
        dist = step.length()
        remaining = max(0.0, p.max_range - p.traveled)
        expire = False
        if dist >= remaining:
            if dist > 0:
                step *= remaining / dist
            expire = True
        p1 = p0 + step
        wall = raycast_wall(self._is_wall, p0, p1)
        end = Vector2(wall) if wall is not None else p1
        source = p.source if p.source is not None else p

        if p.owner == "player":
            seg = end - p0
            seg_l2 = seg.length_squared()

            def along(e):
                return (e.pos - p0).dot(seg) / seg_l2 if seg_l2 > 0 else 0.0

            pad = p.radius + self._max_radius + QUERY_MARGIN_PX
            for e in sorted(self._segment_candidates(p0, end, pad), key=along):
                if _untouchable(e) or id(e) in p.hit_ids:     # ── X22 ── skotið fer í gegn
                    continue
                if not swept_hit(p0, end, p.radius, e.pos, e.radius):
                    continue
                p.hit_ids.add(id(e))
                self.deal_damage(e, p.damage, bonus=p.bonus, crit=p.crit, source=source)
                p.pierce -= 1
                if p.pierce <= 0:
                    self._kill_projectile(p, p0 + seg * max(0.0, min(1.0, along(e))), p0)
                    return
        elif p.owner == "enemy" and self._can_hit(player) and "player" not in p.hit_ids:
            if swept_hit(p0, end, p.radius, player.pos, player.radius):
                if player.invulnerable:
                    # Forðast með i-frames: talið einu sinni, skotið heldur áfram.
                    p.hit_ids.add("player")
                    self._emit("iframe_dodge", source_id=p.source_id)
                elif player.take_damage(p.damage, p):
                    p.hit_ids.add("player")
                    self._kill_projectile(p, Vector2(player.pos), p0)
                    return

        if wall is not None:
            self._emit("projectile_hit_wall", pos=Vector2(wall))
            self._kill_projectile(p, end, p0)
        else:
            p.traveled += (end - p0).length()
            p.pos = end
            if expire:
                self._kill_projectile(p, end, p0)

    def _kill_projectile(self, p, pos, p0):
        pos = Vector2(pos)
        if p.pos == p0:
            p.traveled += (pos - p0).length()
        p.pos = pos
        p.alive = False
        if p.owner == "player" and p.blast_radius > 0:
            self._blast(p, pos)
            self._emit("projectile_exploded", pos=Vector2(pos), radius=p.blast_radius,
                       light_ms=p.light_ms)

    def _blast(self, p, center):
        """Skot sem springur: damage á óvini innan blast_radius sem skotið hitti ekki beint."""
        source = p.source if p.source is not None else p
        for e in self.near(center, p.blast_radius + self._max_radius):
            if _untouchable(e) or id(e) in p.hit_ids:         # ── X22 ──
                continue
            if circle_hit(center, p.blast_radius, e.pos, e.radius):
                p.hit_ids.add(id(e))
                self.deal_damage(e, p.damage, bonus=p.bonus, crit=p.crit, source=source)
