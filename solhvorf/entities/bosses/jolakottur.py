"""Jólakötturinn (kafli 12, „Boss 2: Jólakötturinn“): Stökk, Klór, Íshvæs og Skuggastökk.

Kjarnareglan: ósýnilegur utan ljóss, aðeins gulu augun sjást (kafli 8: „alveg
ósýnilegur nema augun“). Blossi vankar hann ekki en afhjúpar hann í
FLARE["reveal_ms"]. Logandi eldstæði taka frá honum felustaðina og ef hann er í
ljósi þegar Recover hefst lengist það um `lit_recover_extra_ms`.

Í hléi gengur hann í hring um Sunnu, ORBIT_MIN_PX–ORBIT_MAX_PX frá henni.
"""

import math

import pygame
from pygame.math import Vector2

from ...combat.collision import Attack, circle_hits_wall, move_circle, raycast_wall
from ...config import COLORS, FLARE, OUTLINE, PALETTE, TILE
from ...render import anim
from ...render.lighting import LIT_KINDS
from ..enemies.utilegumadur import AIM_DASH_PX, AIM_GAP_PX, AIM_LINE_WIDTH
from ..entity import Entity
from .base import Boss

# ── Úr kafla 12 (taflan um phases og innkomuna), ekki í config.py ──
ORBIT_MIN_PX = 110              # „Gengur í hring 110–140 px frá þér“
ORBIT_MAX_PX = 140
INTRO_EYES_MS = 800             # innkoma: 800–2600 ms opnast augun og hann færist í hring
SNUFF_APPEAR_PX = TILE          # Skuggastökk: birtist einu tile frá eldstæðinu (í átt að Sunnu)
_BLOCKED_FRACTION = 0.5         # hringgangan snýr við ef hann komst minna en helming leiðar
_EPS_MS = 1e-6

RED_EYES_CACHE_MAX = 128            # V50: þak á _red_eyes_cache (rammar × spegill)


class _FifoCache(dict):
    """V50: dict með þaki; ný færsla í fullt skyndiminni ýtir þeirri elstu út (myndirnar
    eru hrein föll af lyklinum og verða til aftur eins)."""

    def __init__(self, cap):
        super().__init__()
        self.cap = cap

    def __setitem__(self, key, value):
        if key not in self:
            while len(self) >= self.cap:
                del self[next(iter(self))]
        super().__setitem__(key, value)


_red_eyes_cache = _FifoCache(RED_EYES_CACHE_MAX)

# ── P12 · Teikning (aðeins útlit; engin áhrif á spilun) ──
GLOSS_RIM = "#7C86AA"           # ljós brún feldsins þeim megin sem ljósið er
GLOSS_MID = "#474E6C"           # annað þrep brúnarinnar
GLOSS_SHEEN = "#363C55"         # glansrákir í feldinum (í átt að ljósinu)
GLOSS_SHEEN_EVERY = 5           # glansrák á um það bil fimmta hverjum pixli
GLOSS_SHEEN_DEPTH = (3, 7)      # fjarlægð glansráka frá brún (px)
GLOSS_NEAR_PX = 4.0             # ljós nær en þetta: ljós ofan frá vinstri
FUR_BODY_CHARS = ("K", "x")     # stafir gridsins sem eru feldur (ekki augu, trýni, klær)
RUFFLE_FROM_PHASE = 2           # feldurinn ýfist (tennt útlína) frá 2. fasa
RUFFLE_EVERY = 3                # tönn á þriðja hverjum brúnarpixli
RUFFLE_MAX_ROW = 0.72           # aðeins efri hluti útlínunnar (hlutfall hæðar)
FLARE_OUTLINE_MS = 520          # Blossi: hvítblá útlína fyrstu ms afhjúpunarinnar
FLARE_OUTLINE_BLINK_MS = 80
FLARE_OUTLINE_COLORS = ("#FFFFFF", "#7FD3E8")

_fur_cache = {}
_outline_cache = {}

# ── V33 · teiknaðir rammar (gridin í content/packs/v33_bossar.py; X17: settið er fyllt
# hér). Gangan: grunnur, walk_0, grunnur, walk_1. ──
anim.FRAMESETS.setdefault("jolakottur", {
    "walk": ("jolakottur", "jolakottur_walk_0", "jolakottur", "jolakottur_walk_1"),
    "telegraph_pounce": ("jolakottur_crouch",),
    "active_pounce": ("jolakottur_leap",),
    "recover_pounce": ("jolakottur_crouch",),           # fyrstu 140 ms hvíldar
    "telegraph_snuff": ("jolakottur_crouch",),
    "active_snuff": ("jolakottur_leap",),
    "recover_snuff": ("jolakottur_crouch",),
    "telegraph_claw": ("jolakottur_claw",),
    "active_claw": ("jolakottur_claw",),
    "telegraph_hiss": ("jolakottur_hiss",),
    "active_hiss": ("jolakottur_hiss",),
})


def _grid_inside(name):
    """Mengi (x, y) í hnitum útlínumyndar (grid + 1) sem eru hluti verunnar."""
    from ...render.assets import sprite_data
    grid = sprite_data(name)["grid"]
    inside = {}
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch != ".":
                inside[(x + 1, y + 1)] = ch
    return inside


def _ruffle(img, inside):
    """Tennt útlína: þriðji hver útlínupixill efri hlutans verður feldur og útlínan
    færist út um 1 px (ýfður feldur). Breytir img og inside."""
    w, h = img.get_size()
    outline = pygame.Color(OUTLINE)
    body = pygame.Color(PALETTE["K"])
    max_y = int(h * RUFFLE_MAX_ROW)
    edge = []
    for y in range(1, max_y):
        for x in range(1, w - 1):
            if (x, y) in inside or img.get_at((x, y)).a == 0:
                continue
            out = [(x + dx, y + dy) for dx, dy in ((0, -1), (-1, 0), (1, 0))
                   if img.get_at((x + dx, y + dy)).a == 0]
            if out:
                edge.append(((x, y), out))
    for (x, y), out in edge:
        if (x * 2 + y * 3) % RUFFLE_EVERY:
            continue
        img.set_at((x, y), body)
        inside[(x, y)] = "K"
        for o in out:
            img.set_at(o, outline)


def _gloss(img, inside, dx, dy):
    """Ljós brún og glansrákir á feldinum í átt (dx, dy) (hvor um sig −1 eða 1)."""
    rim, mid, sheen = (pygame.Color(c) for c in (GLOSS_RIM, GLOSS_MID, GLOSS_SHEEN))
    d0, d1 = GLOSS_SHEEN_DEPTH
    for (x, y), ch in list(inside.items()):
        if ch not in FUR_BODY_CHARS:
            continue
        hx = (x + dx, y) not in inside
        hy = (x, y + dy) not in inside
        if hx or hy:
            img.set_at((x, y), rim)
            continue
        if (x + 2 * dx, y) not in inside or (x, y + 2 * dy) not in inside:
            img.set_at((x, y), mid)
            continue
        if (x + y) % GLOSS_SHEEN_EVERY:
            continue
        for k in range(d0, d1 + 1):
            if (x + k * dx, y) not in inside or (x, y + k * dy) not in inside:
                img.set_at((x, y), sheen)
                break


def fur_image(assets, name, flip, light, ruffled):
    """Sprite kattarins með glans (light = (dx, dy) eða None) og/eða ýfðum feldi;
    búið til einu sinni per samsetningu (cache). Augnapixlar eru óbreyttir."""
    key = (name, bool(flip), light, bool(ruffled))
    out = _fur_cache.get(key)
    if out is not None:
        return out
    base = assets.sprite(name, flip=False)
    img = base.copy()
    inside = _grid_inside(name)
    if ruffled:
        _ruffle(img, inside)
    if light is not None:
        lx, ly = light
        _gloss(img, inside, -lx if flip else lx, ly)
    if flip:
        img = pygame.transform.flip(img, True, False)
    _fur_cache[key] = out = img
    return out


def outline_image(assets, name, flip, ruffled, color):
    """Útlína kattarins í lit (Blossi): aðeins ystu pixlarnir (cache)."""
    key = (name, bool(flip), bool(ruffled), color)
    out = _outline_cache.get(key)
    if out is not None:
        return out
    src = fur_image(assets, name, flip, None, ruffled) if ruffled \
        else assets.sprite(name, flip=flip)
    w, h = src.get_size()
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    c = pygame.Color(color)
    for y in range(h):
        for x in range(w):
            if src.get_at((x, y)).a == 0:
                continue
            if any(not (0 <= x + ox < w and 0 <= y + oy < h)
                   or src.get_at((x + ox, y + oy)).a == 0
                   for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.set_at((x, y), c)
    _outline_cache[key] = out
    return out


def fur_cache_size():
    return len(_fur_cache) + len(_outline_cache)


def red_eyes(img, key):
    """Augnalagið í COLORS["danger"] (alpha óbreytt); búið til einu sinni (cache)."""
    out = _red_eyes_cache.get(key)
    if out is not None:
        return out
    out = img.copy()
    c = pygame.Color(COLORS["danger"])
    w, h = out.get_size()
    for y in range(h):
        for x in range(w):
            a = out.get_at((x, y)).a
            if a:
                out.set_at((x, y), (c.r, c.g, c.b, a))
    _red_eyes_cache[key] = out
    return out


def draw_dashed_line(surf, color, a, b):
    """Rauð brotalína eins og miðunarlína Útilegumanns (AIM_DASH_PX strik, AIM_GAP_PX bil)."""
    a, b = Vector2(a), Vector2(b)
    d = b - a
    length = d.length()
    if length <= 0:
        return
    u = d / length
    t = 0.0
    period = AIM_DASH_PX + AIM_GAP_PX
    while t < length:
        s = a + u * t
        e = a + u * min(length, t + AIM_DASH_PX)
        pygame.draw.line(surf, color, s, e, AIM_LINE_WIDTH)
        t += period


class _LinkedArc(Attack):
    """Geiri Klórs: allir geirar eins Klórs deila `resolved` (mest 1 líf af Klóri)."""

    def __init__(self, group, *args, **kwargs):
        self._group = group
        super().__init__(*args, **kwargs)

    @property
    def resolved(self):
        return self._group[0]

    @resolved.setter
    def resolved(self, value):
        self._group[0] = bool(value)


class Jolakottur(Boss):
    boss_id = "jolakottur"

    def __init__(self, world, pos):
        self.orbit_sign = 1             # 1 / −1: rangsælis eða réttsælis um Sunnu
        self.reveal_ms = 0.0            # afhjúpaður af Blossa (sést líka utan ljóss)
        self.snuff_cd_ms = 0.0          # tími þar til Skuggastökk má koma aftur
        # Stökk
        self.pounce_dir = Vector2(1, 0)
        self.pounce_count = 1
        self.pounce_index = 0
        self.pounce_sub = None          # "aim" (viðvörun), "jump" eða "gap" (miðar aftur)
        self._pounce_t = 0.0
        self._pounce_moved = 0.0
        self._pounce_blocked = False
        self._pounce_resolved = False
        # Íshvæs
        self.hiss_attack = None
        self._hiss_applied = False
        super().__init__(world, pos)

    # ── Eiginleikar ───────────────────────────────
    @property
    def hidden(self):
        """Horfinn: í Skuggastökks-viðvörun og fyrstu INTRO_EYES_MS innkomunnar."""
        if self.dead:
            return False
        state = self.fsm.state
        if state == "telegraph" and self.pattern == "snuff":
            return True
        return state == "intro" and self.fsm.time_ms < INTRO_EYES_MS - _EPS_MS

    @property
    def invulnerable(self):
        if super().invulnerable:
            return True
        return self.fsm.state == "telegraph" and self.pattern == "snuff"

    @property
    def revealed(self):
        return self.reveal_ms > 0

    @property
    def eyes_red(self):
        """Augun rauð meðan Stökk miðar (viðvörun og bilin í keðju)."""
        if self.dead or self.pattern != "pounce":
            return False
        return self.pounce_aiming()

    def pounce_aiming(self):
        if self.pattern != "pounce":
            return False
        state = self.fsm.state
        if state == "telegraph":
            return True
        return state == "active" and self.pounce_sub == "gap"

    def show_sprite(self):
        if self.hidden:
            return False
        return self.lit or self.revealed or getattr(self.world, "see_all", False)

    # ── Blossi ────────────────────────────────────
    def on_flare(self):
        """Vankast ekki; sést í FLARE["reveal_ms"], líka utan ljóss (kafli 8)."""
        if self.dead:
            return
        self.reveal_ms = max(self.reveal_ms, float(FLARE["reveal_ms"]))

    # ── Hringgangan (hlé og innkoma) ──────────────
    def orbit(self, dt):
        p = self.player
        if p is None:
            return
        d = self.pos - p.pos
        dist = d.length()
        if dist <= 1e-9:
            d = Vector2(self.facing, 0)
        if dist < ORBIT_MIN_PX:
            self.move_dir(d, dt, self.speed)
        elif dist > ORBIT_MAX_PX:
            self.steer_to(p, dt)
        else:
            tangent = Vector2(-d.y, d.x) * self.orbit_sign
            before = Vector2(self.pos)
            self.move_dir(tangent, dt, self.speed)
            if (self.pos - before).length() < self.speed * dt * _BLOCKED_FRACTION:
                self.orbit_sign = -self.orbit_sign

    def state_intro(self, dt):
        if self.fsm.elapsed(INTRO_EYES_MS) and self.player_alive():
            self.orbit(dt)
        super().state_intro(dt)

    def enter_idle(self):
        super().enter_idle()
        self.pounce_sub = None
        rng = getattr(self.world, "rng", None)
        if rng is not None:
            self.orbit_sign = 1 if rng.random() < 0.5 else -1

    def state_idle(self, dt):
        if self._needs_transition():
            self.start_transition()
            return
        if self.player_alive():
            self.orbit(dt)
        if self.fsm.elapsed(self.idle_ms):
            self.pattern = self.choose_pattern()
            self.fsm.set_state("telegraph")

    # ── Mynsturval ────────────────────────────────
    def lit_braziers(self):
        """Logandi eldstæði sem Skuggastökk tekur til. P31: þegar heimurinn hefur
        Boss-sal (alvöru run) aðeins þau innan salarins, svo kötturinn fari aldrei
        út úr honum; annars (gerviheimar, test_room) öll logandi eldstæði."""
        return [b for b in getattr(self.world, "braziers", ())
                if b.lit and self._in_hall(b.pos)]

    def can_use(self, pattern):
        if pattern == "snuff":
            return self.snuff_cd_ms <= 0 and bool(self.lit_braziers())
        return True

    def enter_recover(self):
        super().enter_recover()
        if self.fsm.state == "recover" and self.lit:
            self.recover_ms += self.pattern_cfg("pounce")["lit_recover_extra_ms"]

    # ── Stökk ─────────────────────────────────────
    def _aim(self):
        p = self.player
        d = Vector2(p.pos) - self.pos if p is not None else Vector2(0, 0)
        if d.length_squared() <= 1e-9:
            d = Vector2(self.facing, 0)
        self.pounce_dir = d.normalize()

    def pounce_line(self):
        """(upphaf, endir) Stökksins: `dist` px eða að vegg."""
        p0 = Vector2(self.pos)
        p1 = p0 + self.pounce_dir * self.pattern_cfg("pounce")["dist"]
        hit = raycast_wall(self._is_wall, p0, p1)
        return p0, (Vector2(hit) if hit is not None else p1)

    def threat_shapes(self):
        """v3 · V06: sjálfgildi Enemy og, meðan Stökkið miðar (`pounce_aiming()`) eða
        áhlaupið stendur, lína þess: Attack("segment", damage=0) úr `pounce_line()` með
        breidd kattarins (snerting = radíus kattarins + radíus Sunnu). Breytir engu."""
        shapes = super().threat_shapes()
        if self.dead or self.pattern != "pounce":
            return shapes
        jumping = self.fsm.state == "active" and self.pounce_sub == "jump"
        if not (self.pounce_aiming() or jumping):
            return shapes
        p0, p1 = self.pounce_line()
        cfg = self.pattern_cfg("pounce")
        shapes.append(Attack("segment", damage=0, telegraph_ms=cfg["tele"], active_ms=0,
                             source=self, p0=p0, p1=p1, width=2 * self.radius))
        return shapes

    def tele_pounce(self):
        cfg = self.pattern_cfg("pounce")
        self.pounce_count = int(cfg["chain"][self.phase - 1])
        self.pounce_index = 0
        self.pounce_sub = "aim"
        self._aim()

    def enter_active_pounce(self):
        cfg = self.pattern_cfg("pounce")
        n = self.pounce_count
        self.active_ms = n * cfg["active"] + (n - 1) * cfg["chain_gap_ms"]
        if n > 1:
            self.recover_ms = float(cfg["chain_recover_ms"])
        self._start_jump()

    def _start_jump(self):
        self.pounce_sub = "jump"
        self._pounce_t = 0.0
        self._pounce_moved = 0.0
        self._pounce_blocked = False
        self._pounce_resolved = False

    def active_pounce(self, dt):
        cfg = self.pattern_cfg("pounce")
        ms = dt * 1000.0
        if self.pounce_sub == "jump":
            self._jump_step(cfg, dt)
            self._pounce_t += ms
            if self._pounce_t >= cfg["active"] - _EPS_MS:
                self.pounce_index += 1
                if self.pounce_index < self.pounce_count:
                    self.pounce_sub = "gap"
                    self._pounce_t = 0.0
                    self._aim()
                else:
                    self.pounce_sub = None
        elif self.pounce_sub == "gap":
            self._pounce_t += ms
            if self._pounce_t >= cfg["chain_gap_ms"] - _EPS_MS:
                self._start_jump()

    def _jump_step(self, cfg, dt):
        if not self._pounce_blocked:
            speed = cfg["dist"] / (cfg["active"] / 1000.0)
            step = min(speed * dt, max(0.0, cfg["dist"] - self._pounce_moved))
            if step > 0:
                delta = self.pounce_dir * step
                floor = self.world.floor
                before = Vector2(self.pos)
                if floor is not None:
                    self.pos, hit_x, hit_y = move_circle(floor.is_wall, self.pos,
                                                         self.radius, delta)
                else:
                    self.pos += delta
                    hit_x = hit_y = False
                self._pounce_moved += (self.pos - before).length()
                if hit_x or hit_y:
                    self._pounce_blocked = True
        self._pounce_contact(cfg)

    def _pounce_contact(self, cfg):
        if self._pounce_resolved or not self.player_alive():
            return
        p = self.player
        if (p.pos - self.pos).length() > self.radius + p.radius:
            return
        if p.invulnerable:
            self._pounce_resolved = True
            self._emit("iframe_dodge", source_id=self.source_id)
        elif p.take_damage(cfg["damage"], self):
            self._pounce_resolved = True

    # ── Klór ──────────────────────────────────────
    def claw_directions(self, base_deg):
        cfg = self.pattern_cfg("claw")
        n = int(cfg["arcs"])
        return [base_deg + (i - (n - 1) / 2) * cfg["arc"] for i in range(n)]

    def _deg_to_player(self):
        p = self.player
        d = Vector2(p.pos) - self.pos if p is not None else Vector2(0, 0)
        if d.length_squared() <= 1e-9:
            d = Vector2(self.facing, 0)
        return math.degrees(math.atan2(d.y, d.x))

    def tele_claw(self):
        cfg = self.pattern_cfg("claw")
        group = [False]
        for deg in self.claw_directions(self._deg_to_player()):
            self.add_attack(_LinkedArc(group, "sector", damage=cfg["damage"],
                                       telegraph_ms=cfg["tele"], active_ms=cfg["active"],
                                       source=self, origin=Vector2(self.pos), direction_deg=deg,
                                       arc_deg=cfg["arc"], range_px=cfg["range"]))

    # ── Íshvæs ────────────────────────────────────
    def tele_hiss(self):
        cfg = self.pattern_cfg("hiss")
        self._hiss_applied = False
        self.hiss_attack = self.add_attack(Attack(
            "sector", damage=cfg["damage"], telegraph_ms=cfg["tele"], active_ms=cfg["active"],
            source=self, origin=Vector2(self.pos), direction_deg=self._deg_to_player(),
            arc_deg=cfg["arc"], range_px=cfg["range"]))

    def _check_hiss(self):
        """Íshvæs sem hitti (ekki forðast í i-frames): hæging og tvöfaldur bruni."""
        a = self.hiss_attack
        if a is None:
            return
        if a.resolved and not a.dodged and not self._hiss_applied:
            self._hiss_applied = True
            cfg = self.pattern_cfg("hiss")
            p = self.player
            if p is not None and not getattr(p, "dead", False):
                p.slow(cfg["slow"], cfg["slow_ms"])
                lantern = getattr(p, "lantern", None)
                if lantern is not None:
                    lantern.boost_drain(cfg["drain_mult"], cfg["slow_ms"])
        if a.resolved or a.done:
            self.hiss_attack = None

    # ── Skuggastökk ───────────────────────────────
    def _free(self, pos):
        floor = self.world.floor
        if floor is None:
            return True
        tx, ty = floor.tile_at(pos)
        if not floor.in_bounds(tx, ty) or floor.is_wall(tx, ty):
            return False
        return not circle_hits_wall(floor.is_wall, pos.x, pos.y, self.radius)

    def _in_hall(self, pos):
        """P31: er staðurinn innan Boss-salarins? Satt þegar enginn salur er til."""
        world = self.world
        floor = getattr(world, "floor", None)
        hall = getattr(floor, "boss_room", None)
        if hall is None or getattr(world, "test_room", False):
            return True
        return hall.contains_tile(*floor.tile_at(pos))

    def enter_active_snuff(self):
        cfg = self.pattern_cfg("snuff")
        self.snuff_cd_ms = float(cfg["cooldown_ms"])
        lit = self.lit_braziers()
        if not lit:
            return
        p = self.player
        ref = Vector2(p.pos) if p is not None else Vector2(self.pos)
        b = max(lit, key=lambda br: (br.pos - ref).length_squared())
        toward = ref - b.pos
        if toward.length_squared() <= 1e-9:
            toward = Vector2(1, 0)
        spot = b.pos + toward.normalize() * SNUFF_APPEAR_PX
        if not self._free(spot) or not self._in_hall(spot):
            spot = Vector2(b.pos)
        self.pos = Vector2(spot)
        self.prev_pos = Vector2(spot)
        b.snuff()

    # ── Lotan ─────────────────────────────────────
    def cancel_attacks(self, all_phases=False):
        a = self.hiss_attack
        super().cancel_attacks(all_phases)
        if a is not None and (all_phases or a.phase == "telegraph"):
            self.hiss_attack = None

    def update(self, dt):
        if not self.dead:
            ms = dt * 1000.0
            self.reveal_ms = max(0.0, self.reveal_ms - ms)
            self.snuff_cd_ms = max(0.0, self.snuff_cd_ms - ms)
            self._check_hiss()
        super().update(dt)

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, cam, alpha):
        if self.hidden:
            return
        super().draw(surf, cam, alpha)

    def ruffled(self):
        """Feldurinn ýfður (tennt útlína) frá RUFFLE_FROM_PHASE."""
        return self.phase >= RUFFLE_FROM_PHASE

    def gloss_dir(self):
        """(dx, dy) í átt að ljósinu sem lýsir hann (næsta ljós í LIT_KINDS sem nær
        til hans), hvor um sig −1 eða 1; None ef hann er ekki upplýstur."""
        if not self.lit:
            return None
        best, best_d2 = None, None
        lights = getattr(getattr(self.world, "lightmap", None), "lights", None) or ()
        px, py = self.pos.x, self.pos.y
        for light in lights:
            if getattr(light, "kind", None) not in LIT_KINDS:
                continue
            dx, dy = light.x - px, light.y - py
            d2 = dx * dx + dy * dy
            if d2 > light.radius * light.radius:
                continue
            if best_d2 is None or d2 < best_d2:
                best, best_d2 = (dx, dy), d2
        if best is None:
            p = self.player
            best = (p.pos.x - px, p.pos.y - py) if p is not None else (-1.0, -1.0)
        dx, dy = best
        if dx * dx + dy * dy < GLOSS_NEAR_PX * GLOSS_NEAR_PX:
            return (-1, -1)
        return (1 if dx > 0 else -1, 1 if dy > 0 else -1)

    def sprite_image(self):
        """Upplýstur: glansandi feldur (ljós brún í átt að ljósinu); ýfður frá 2. fasa.
        Hvíta útgáfan (högg, fasaskipti) og augun eru óbreytt."""
        white = self.hit_flash_ms > 0 or self.transition_white()
        if white or Entity.assets is None:
            return super().sprite_image()
        light = self.gloss_dir()
        ruffled = self.ruffled()
        if light is None and not ruffled:
            return super().sprite_image()
        return fur_image(Entity.assets, self.frame_name(), self.facing == -1, light, ruffled)

    def flare_outline_color(self):
        """Litur útlínunnar sem Blossi kveikir (fyrstu FLARE_OUTLINE_MS), annars None."""
        if not self.revealed or self.dead:
            return None
        t = float(FLARE["reveal_ms"]) - self.reveal_ms
        if t < 0 or t >= FLARE_OUTLINE_MS:
            return None
        return FLARE_OUTLINE_COLORS[int(t // FLARE_OUTLINE_BLINK_MS) % 2]

    def draw_emissive(self, surf, cam, alpha):
        if self.hidden or not self.sprite or Entity.assets is None or not self.seen():
            return
        a = self.fade_alpha()
        if a <= 0:
            return
        sx, sy = self.screen_pos(cam, alpha)
        flip = self.facing == -1
        pose = self.anim_pose()
        geom = self.anim_geometry()
        color = self.flare_outline_color()
        frame = self.frame_name()
        if color is not None:
            ring = outline_image(Entity.assets, frame, flip, self.ruffled(), color)
            left, top = self.sprite_topleft(ring, sx, sy)
            self.blit_posed(surf, ring, pose, geom, left, top, a)
        eyes = Entity.assets.sprite(frame, flip=flip, eyes=True)
        if self.eyes_red:
            eyes = red_eyes(eyes, (frame, flip))
        left, top = self.sprite_topleft(eyes, sx, sy)
        # Augun fá sömu umbreytingu og líkaminn (sama pose og rúmfræði).
        self.blit_posed(surf, eyes, pose, geom, left, top, a)
        if self.dead:
            return
        if self.pounce_aiming():
            p0, p1 = self.pounce_line()
            rp = self.render_pos(alpha)
            off = rp - self.pos
            draw_dashed_line(surf, pygame.Color(COLORS["danger"]),
                             (rp.x - cam[0], rp.y - cam[1]),
                             (p1.x + off.x - cam[0], p1.y + off.y - cam[1]))


__all__ = ["Jolakottur", "ORBIT_MIN_PX", "ORBIT_MAX_PX", "INTRO_EYES_MS", "red_eyes"]
