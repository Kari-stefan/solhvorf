"""Grýla (kafli 12, „Boss 3: Grýla“): Pokasveifla, Sleifakast, Stapp og Kallar á syni sína.

Kjarnareglan Myrkrið (phase 3): um leið og transition í phase 3 lýkur (og aftur
eftir hvert vank) kemur viðvörun í `darkness.tele` ms; svo slokkna öll eldstæði
salarins, ljósradíus Sunnu helmingast (`Lantern.dim`) og Grýla tekur ekkert damage
(`shielded`) en heldur áfram lotunni. Á `snuff_every_ms` fresti blæs hún á eitt
logandi eldstæði (það sem er næst henni). Þegar öll eldstæði salarins loga er hún
vönkuð í `stun_ms` (staðan "dazed") og tekur `stun_damage_mult` × damage; svo byrjar
Myrkrið aftur.

Atburðurinn `darkness_changed(active, lit, total)` fylgir Myrkrinu (HUD sýnir fastan
borða meðan `active` er True).

Eldstæði salarins koma úr `world.hall_braziers()` ef það er til, annars
`world.braziers`. Synirnir (Kertasníkir) koma inn rétt innan við hlið salarins
(`world.boss_gates`), annars við hlið Grýlu.
"""

import math

import pygame
from pygame.math import Vector2

from ...combat.collision import Attack
from ...config import COLORS, PALETTE, TILE
from ...render import anim
from ...sprites import EXTRA_SPRITES
from ..entity import Entity
from .base import Boss, surface_tint
from ...core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

# ── Úr verklýsingu/kafla 12, ekki í config.py ──
LADLE_RADIUS = 3                # sleif: radíus skots (px)
LADLE_COLOR = PALETTE["n"]      # sleifin er brún
LADLE_WARN_PX = 60              # viðvörun Sleifakasts: mjóar rauðar línur, 60 px langar
LADLE_WARN_WIDTH = 1
DARK_WARN_COLOR = PALETTE["P"]  # viðvörun Myrkursins: dökkur hringur sem dregst saman
DARK_WARN_START_PX = 120        # radíus hringsins í byrjun viðvörunar
DARK_WARN_WIDTH = 2
SON_ID = "kertasnikir"
_EPS_MS = 1e-6

# ── Útlit (P13): aðeins teikning ──
DAZED_SPRITE = "g_gryla_dazed"  # hendur fyrir augum (grid í kafla P13)

# ── V33 · teiknaðir rammar (gridin í content/packs/v33_bossar.py; X17: settið er fyllt
# hér). Bolur og höfuð eru eins í öllum römmum (augun á sama stað: EYE_GRID_PX).
# Vönkuð notar hún áfram DAZED_SPRITE. ──
anim.FRAMESETS.setdefault("gryla", {
    "walk": ("gryla", "gryla_walk_0", "gryla", "gryla_walk_1"),
    "telegraph_sack": ("gryla_sack_back",),
    "active_sack": ("gryla_sack_swing",),
    "recover_sack": ("gryla_sack_swing",),              # fyrstu 140 ms hvíldar
    "telegraph_ladles": ("gryla_ladle",),
    "active_ladles": ("gryla_ladle",),
    "telegraph_stomp": ("gryla_stomp_up",),
    "active_stomp": ("gryla_stomp_down",),
})
INTRO_RISE_MS = (800, 2800)     # rís upp úr gufunni (innkoman, kafli 12)
INTRO_RISE_PX = 22              # hve djúpt hún byrjar
INTRO_ALPHA_STEPS = (70, 130, 190, 255)
INTRO_EYES_MS = 1600            # augun kvikna
INTRO_SACK_GLOW_MS = (1800, 3500)
SACK_GLOW_PX = ((38, 18), (40, 17), (42, 19), (39, 21), (43, 22), (41, 23), (37, 24),
                (44, 20), (40, 25), (42, 26))
SACK_GLOW = ((150, 110, 30), (90, 64, 16))
EYE_GRID_PX = ((17, 10), (18, 10), (17, 11), (18, 11), (31, 10), (32, 10), (31, 11),
               (32, 11))
EYE_GLOW = ((96, 20, 26), (60, 12, 16))
EYE_GLOW_PULSE_MS = 420
SHROUD_WISPS = 12
SHROUD_SPEED = 1.6              # rad/s
SHROUD_RX, SHROUD_RY = 27, 20
SHROUD_CENTER_DY = 18           # miðja hjúpsins ofan við fætur
SHROUD_TAIL = 4
SHROUD_COLORS = ((4, 3, 8), (20, 12, 32), (46, 28, 74), (74, 47, 120))
SHROUD_GLOW = (40, 18, 64)
SHROUD_HAZE = (120, 108, 136)   # margföldun: dekkir gólfið um hana
BURN_START = 0.22               # hlutfall dauðans: svartnar fyrst, brennur svo
BURN_END = 0.92
BLACKEN_STEPS = (60, 120, 180, 235)
BURN_EDGE = ((0, (255, 180, 70)), (1, (240, 110, 40)), (-1, (150, 70, 20)))
BURN_EMBERS = 10
BURN_EMBER_RISE = 14
BURN_CACHE_MAX = 256                # V50: þak á _BURN_CACHE (rammar × spegill × raðir)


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


_BURN_CACHE = _FifoCache(BURN_CACHE_MAX)


class Gryla(Boss):
    boss_id = "gryla"

    def __init__(self, world, pos):
        self.warning = None             # viðvörun Stapps (Attack sem aðeins er teiknað)
        self.stomp_ring = None          # gjörð Stapps meðan hún lifir
        self.ladle_deg = 0.0            # stefnan að Sunnu, læst við upphaf Sleifakasts
        self.summon_cd_ms = 0.0         # tími þar til hún má kalla á syni sína aftur
        self.sons = []                  # Kertasníkir sem hún kallaði á
        # Myrkrið
        self.darkness_started = False   # Myrkrið hefur byrjað (phase 3)
        self.shielded = False           # ósæranleg þar til öll eldstæði loga
        self.dazed = False
        self.snuff_ms = 0.0             # tími frá síðasta blæstri (meðan shielded)
        self._last_lit = None           # fjöldi logandi eldstæða í síðasta darkness_changed
        super().__init__(world, pos)

    # ── Eiginleikar ───────────────────────────────
    @property
    def invulnerable(self):
        return super().invulnerable or self.shielded

    def darkness_cfg(self):
        return self.pattern_cfg("darkness")

    # ── Eldstæði salarins ─────────────────────────
    def hall_braziers(self):
        fn = getattr(self.world, "hall_braziers", None)
        if callable(fn):
            return list(fn())
        return list(getattr(self.world, "braziers", ()) or ())

    def _lit_count(self, braziers):
        return sum(1 for b in braziers if b.lit)

    def _set_dim(self, value):
        p = self.player
        lantern = getattr(p, "lantern", None) if p is not None else None
        if lantern is not None:
            lantern.dim = float(value)

    def _emit_darkness(self, active, lit, total):
        self._last_lit = lit if active else None
        self._emit("darkness_changed", active=bool(active), lit=int(lit), total=int(total))

    # ── Myrkrið ───────────────────────────────────
    def start_darkness(self):
        """Viðvörun Myrkursins (tele ms; hún stendur kyrr)."""
        self.darkness_started = True
        self.dazed = False
        self.vulnerable_mult = 1.0
        self.pattern = "darkness"
        self.fsm.set_state("telegraph")

    def enter_active_darkness(self):
        braziers = self.hall_braziers()
        for b in braziers:
            b.snuff()
        self._set_dim(self.darkness_cfg()["light_mult"])
        self.shielded = True
        self.snuff_ms = 0.0
        self._emit_darkness(True, self._lit_count(braziers), len(braziers))

    def _update_darkness(self, dt):
        """Meðan shielded: blæs á eitt eldstæði á snuff_every_ms fresti, fylgist með
        fjölda logandi og vankast þegar öll loga."""
        cfg = self.darkness_cfg()
        braziers = self.hall_braziers()
        total = len(braziers)
        self.snuff_ms += dt * 1000.0
        if self.snuff_ms >= cfg["snuff_every_ms"] - _EPS_MS:
            self.snuff_ms -= cfg["snuff_every_ms"]
            lit = [b for b in braziers if b.lit]
            if lit and len(lit) < total:
                min(lit, key=lambda b: (Vector2(b.pos) - self.pos).length_squared()).snuff()
        n = self._lit_count(braziers)
        if n >= total:
            self._daze(n, total)
        elif n != self._last_lit:
            self._emit_darkness(True, n, total)

    def _daze(self, lit, total):
        cfg = self.darkness_cfg()
        self.shielded = False
        self.cancel_attacks()
        self.pattern = None
        self.dazed = True
        self.vulnerable_mult = cfg["stun_damage_mult"]
        self._set_dim(1.0)
        self._emit_darkness(False, lit, total)
        self.fsm.set_state("dazed")

    def state_dazed(self, dt):
        if self.fsm.elapsed(self.darkness_cfg()["stun_ms"]):
            self.start_darkness()

    # ── Pokasveifla ───────────────────────────────
    def _deg_to_player(self):
        p = self.player
        d = Vector2(p.pos) - self.pos if p is not None else Vector2(0, 0)
        if d.length_squared() <= 1e-9:
            d = Vector2(self.facing, 0)
        return math.degrees(math.atan2(d.y, d.x))

    def tele_sack(self):
        cfg = self.pattern_cfg("sack")
        self.add_attack(Attack("sector", damage=cfg["damage"], telegraph_ms=cfg["tele"],
                               active_ms=cfg["active"], source=self, origin=Vector2(self.pos),
                               direction_deg=self._deg_to_player(), arc_deg=cfg["arc"],
                               range_px=cfg["range"]))

    # ── Sleifakast ────────────────────────────────
    def ladle_directions(self):
        """Kaststefnur (gráður): count[phase − 1] sleifar jafnt í spread[phase − 1]°."""
        cfg = self.pattern_cfg("ladles")
        n = int(cfg["count"][self.phase - 1])
        spread = float(cfg["spread"][self.phase - 1])
        if n <= 1:
            return [self.ladle_deg]
        return [self.ladle_deg - spread / 2 + spread * i / (n - 1) for i in range(n)]

    def tele_ladles(self):
        self.ladle_deg = self._deg_to_player()

    def enter_active_ladles(self):
        cfg = self.pattern_cfg("ladles")
        spawn = getattr(self.world, "spawn_projectile", None)
        if spawn is None:
            return
        for deg in self.ladle_directions():
            a = math.radians(deg)
            d = Vector2(math.cos(a), math.sin(a))
            spawn(pos=Vector2(self.pos), velocity=d * cfg["speed"], damage=cfg["damage"],
                  owner="enemy", radius=LADLE_RADIUS, max_range=cfg["range"], source=self,
                  color=LADLE_COLOR)

    # ── Stapp ─────────────────────────────────────
    def tele_stomp(self):
        cfg = self.pattern_cfg("stomp")
        self.warning = Attack("circle", damage=0, telegraph_ms=cfg["tele"], active_ms=0,
                              source=self, center=Vector2(self.pos), radius=cfg["max_radius"])

    def telegraph_stomp(self, dt):
        if self.warning is not None:
            self.warning.update(dt)

    def enter_active_stomp(self):
        cfg = self.pattern_cfg("stomp")
        self.warning = None
        self.stomp_ring = self.add_attack(Attack(
            "ring", damage=cfg["damage"], telegraph_ms=0, active_ms=cfg["active"], source=self,
            center=Vector2(self.pos), radius=0.0, thickness=cfg["thickness"]))

    def _update_ring(self, dt):
        """Gjörðin stækkar um speed px/s upp í max_radius (óháð stöðu Grýlu). Árásarformin
        uppfærast á eftir Bossinum (kafli 22): radíusinn miðast við tímann eftir skrefið."""
        ring = self.stomp_ring
        if ring is None:
            return
        if ring.done:
            self.stomp_ring = None
            return
        cfg = self.pattern_cfg("stomp")
        t = ring.time_ms + dt * 1000.0
        ring.radius = min(float(cfg["max_radius"]), cfg["speed"] * t / 1000.0)

    # ── Kallar á syni sína ────────────────────────
    def living_sons(self):
        """Allir lifandi Kertasníkir (í world.enemies, spawn_queue og þeir sem hún kallaði á)."""
        found = {}
        world = self.world
        for group in (getattr(world, "enemies", None) or (),
                      getattr(world, "spawn_queue", None) or (), self.sons):
            for e in group:
                if getattr(e, "enemy_id", None) == SON_ID and e.alive \
                        and not getattr(e, "dead", False):
                    found[id(e)] = e
        return list(found.values())

    def can_use(self, pattern):
        if pattern == "summon":
            cfg = self.pattern_cfg("summon")
            return self.summon_cd_ms <= 0 and len(self.living_sons()) < cfg["max_alive"]
        return True

    def door_points(self, n):
        """n staðir á gólfi rétt innan við hlið salarins, hlið við hlið."""
        world = self.world
        floor = getattr(world, "floor", None)
        gates = getattr(world, "boss_gates", None) or ()
        pts = []
        if gates and floor is not None:
            gate = gates[0]
            tiles = list(gate.tiles)
            row = all(ty == tiles[0][1] for _, ty in tiles) and len(tiles) > 1
            if row:
                d = (0, 1 if self.pos.y >= gate.pos.y else -1)
            else:
                d = (1 if self.pos.x >= gate.pos.x else -1, 0)
            for tx, ty in tiles:
                ix, iy = tx + d[0], ty + d[1]
                if floor.in_bounds(ix, iy) and not floor.is_wall(ix, iy):
                    pts.append(Vector2((ix + 0.5) * TILE, (iy + 0.5) * TILE))
        if not pts:
            pts = [self.pos + Vector2(-TILE, 0), self.pos + Vector2(TILE, 0)]
        return [Vector2(pts[i % len(pts)]) for i in range(n)]

    def enter_active_summon(self):
        cfg = self.pattern_cfg("summon")
        self.summon_cd_ms = float(cfg["cooldown_ms"])
        spawn = getattr(self.world, "spawn_enemy", None)
        if spawn is None:
            return
        n = min(int(cfg["count"]), int(cfg["max_alive"]) - len(self.living_sons()))
        for pos in self.door_points(max(0, n)):
            son = spawn(SON_ID, pos)
            if son is not None:
                self.sons.append(son)

    # ── Lotan ─────────────────────────────────────
    def cancel_attacks(self, all_phases=False):
        ring = self.stomp_ring
        super().cancel_attacks(all_phases)
        self.warning = None
        if all_phases and ring is not None:
            self.stomp_ring = None

    def enter_idle(self):
        super().enter_idle()
        self.warning = None

    def state_idle(self, dt):
        if self.phase >= 3 and not self.darkness_started and not self._needs_transition():
            self.start_darkness()
            return
        super().state_idle(dt)

    def state_transition(self, dt):
        if self.fsm.elapsed(self.cfg["transition_ms"]):
            if self.phase >= 3 and not self.darkness_started:
                self.start_darkness()
            else:
                self.fsm.set_state("idle")

    def die(self, source=None):
        if self.dead:
            return
        braziers = self.hall_braziers()
        self.shielded = False
        self.dazed = False
        self._set_dim(1.0)
        self._emit_darkness(False, self._lit_count(braziers), len(braziers))
        # Synirnir hverfa með henni (án loot).
        for son in self.living_sons():
            son.alive = False
        super().die(source)

    def update(self, dt):
        if not self.dead:
            self.summon_cd_ms = max(0.0, self.summon_cd_ms - dt * 1000.0)
            if self.shielded:
                self._update_darkness(dt)
        super().update(dt)
        if not self.dead:
            self._update_ring(dt)

    # ── Teikning ──────────────────────────────────
    # (P13: aðeins útlit. Innkoma úr gufunni, hjúpur Myrkursins, hendur fyrir augum
    # þegar hún er vönkuð, glóandi augu frá 2. fasa og svartur skuggi sem brennur upp.)
    def _visual_intro_ms(self):
        if self.dead or self.fsm.state != "intro":
            return None
        return self.fsm.time_ms

    def sprite_image(self):
        if self.dazed and not self.dead and DAZED_SPRITE in EXTRA_SPRITES:
            white = self.hit_flash_ms > 0
            return Entity.assets.sprite(DAZED_SPRITE, flip=self.facing == -1, white=white)
        return super().sprite_image()

    def draw(self, surf, cam, alpha):
        if not self.sprite or Entity.assets is None:
            return
        if self.dead:
            self._draw_burning(surf, cam, alpha)
            return
        ti = self._visual_intro_ms()
        if ti is not None and ti < INTRO_RISE_MS[1]:
            self._draw_rising(surf, cam, alpha, ti)
            return
        shroud = self.shielded and self.seen()
        if shroud:
            self._draw_shroud(surf, cam, alpha, front=False)
        super().draw(surf, cam, alpha)
        if shroud:
            self._draw_shroud(surf, cam, alpha, front=True)

    def _draw_rising(self, surf, cam, alpha, ti):
        """Innkoma: hún rís upp úr gufunni (neðri hluti hulinn, birtist í þrepum)."""
        if ti < INTRO_RISE_MS[0] or not self.seen():
            return
        f = (ti - INTRO_RISE_MS[0]) / (INTRO_RISE_MS[1] - INTRO_RISE_MS[0])
        sx, sy = self.screen_pos(cam, alpha)
        img = self.sprite_image()
        left, top = self.sprite_topleft(img, sx, sy)
        sink = int(round(INTRO_RISE_PX * (1.0 - f)))
        h = img.get_height() - sink
        if h <= 0:
            return
        if f > 0.35:
            self.draw_shadow(surf, sx, sy)
        a = INTRO_ALPHA_STEPS[min(len(INTRO_ALPHA_STEPS) - 1, int(f * len(INTRO_ALPHA_STEPS)))]
        prev = img.get_alpha()
        img.set_alpha(a)
        surf.blit(img, (left, top + sink), (0, 0, img.get_width(), h))
        img.set_alpha(prev)

    def _shroud_wisps(self, cam, alpha):
        sx, sy = self.screen_pos(cam, alpha)
        cy = sy - SHROUD_CENTER_DY
        t = self.anim_ms / 1000.0
        for i in range(SHROUD_WISPS):
            sp = SHROUD_SPEED * (1.0 + 0.35 * ((i * 7) % 5) / 4.0) * (1 if i % 2 else -1)
            a = t * sp + i * 2 * math.pi / SHROUD_WISPS
            rx = SHROUD_RX + 3 * math.sin(t * 1.7 + i)
            ry = SHROUD_RY + 2 * math.cos(t * 1.3 + i * 2)
            yield i, a, sp, sx, cy, rx, ry

    def _draw_shroud(self, surf, cam, alpha, front):
        """Dökkur, iðandi hjúpur (skjöldur Myrkursins): slæður sem hringsóla um hana;
        aftari helmingurinn á undan sprite-inu, fremri á eftir."""
        if not front:
            sx, sy = self.screen_pos(cam, alpha)
            haze = _shroud_haze()
            surf.blit(haze, (sx - haze.get_width() // 2,
                             sy - SHROUD_CENTER_DY - haze.get_height() // 2),
                      special_flags=pygame.BLEND_RGB_MULT)
        for i, a, sp, sx, cy, rx, ry in self._shroud_wisps(cam, alpha):
            if (math.sin(a) > 0) != front:
                continue
            step = -0.16 if sp > 0 else 0.16
            for k in range(SHROUD_TAIL):
                aa = a + step * k
                x = round(sx + math.cos(aa) * rx)
                y = round(cy + math.sin(aa) * ry)
                size = max(1, SHROUD_TAIL - k)
                color = SHROUD_COLORS[min(k, len(SHROUD_COLORS) - 1)]
                fill_clipped(surf, color, (x - size // 2, y - size // 2, size, size))

    def _silhouette(self):
        img = Entity.assets.sprite(self.sprite, flip=self.facing == -1)
        key = ("gryla_silhouette", self.facing == -1)
        out = surface_tint(img, (0, 0, 0), _BURN_CACHE, key)
        rows = _BURN_CACHE.get(("rows",) + key)
        if rows is None:
            rows = {}
            for y in range(out.get_height()):
                xs = [x for x in range(out.get_width()) if out.get_at((x, y)).a > 0]
                if xs:
                    rows[y] = (min(xs), max(xs))
            _BURN_CACHE[("rows",) + key] = rows
        return out, rows

    def _burn(self):
        """(t 0..1 dauðans, hve langt brunalínan er komin niður 0..1)."""
        t = min(1.0, self.death_ms / max(1.0, float(self.cfg["death_ms"])))
        b = min(1.0, max(0.0, (t - BURN_START) / (BURN_END - BURN_START)))
        return t, b

    def _draw_burning(self, surf, cam, alpha):
        """Dauðinn: hún verður að svörtum skugga sem brennur upp ofan frá í ljósinu."""
        if not self.seen():
            return
        t, b = self._burn()
        if b >= 1.0:
            return
        sx, sy = self.screen_pos(cam, alpha)
        if t < BURN_START:
            sx += anim.shiver_dx(self.death_ms)
        img = Entity.assets.sprite(self.sprite, flip=self.facing == -1)
        left, top = self.sprite_topleft(img, sx, sy)
        sil, _ = self._silhouette()
        if t < BURN_START:
            self.draw_shadow(surf, sx, sy)
            surf.blit(img, (left, top))
            k = t / BURN_START
            a = BLACKEN_STEPS[min(len(BLACKEN_STEPS) - 1, int(k * len(BLACKEN_STEPS)))]
            Entity.blit_alpha(surf, sil, (left, top), a)
            return
        h = sil.get_height()
        cut = int(round(h * b))
        surf.blit(sil, (left, top + cut), (0, cut, sil.get_width(), h - cut))

    def _draw_burn_emissive(self, surf, cam, alpha):
        if not self.seen():
            return
        t, b = self._burn()
        if t < BURN_START or b >= 1.0:
            return
        sx, sy = self.screen_pos(cam, alpha)
        sil, rows = self._silhouette()
        left, top = self.sprite_topleft(sil, sx, sy)
        h = sil.get_height()
        cut = int(round(h * b))
        for dy, color in BURN_EDGE:
            y = cut + dy
            span = rows.get(y)
            if span is None:
                continue
            x0, x1 = span
            for x in range(x0, x1 + 1):
                if dy and (x + dy) % 2:
                    continue
                if sil.get_at((x, y)).a:
                    surf.fill(color, (left + x, top + y, 1, 1))
        # glóð sem stígur upp af brunalínunni
        span = rows.get(cut) or rows.get(cut + 1)
        if span is None:
            return
        x0, x1 = span
        ms = self.death_ms
        for i in range(BURN_EMBERS):
            life = 500.0 + 300.0 * ((i * 37) % 7) / 6.0
            u = ((ms + i * 131.0) % life) / life
            bx = x0 + ((i * 53 + int((ms + i * 131.0) // life) * 29) % max(1, x1 - x0 + 1))
            x = left + bx + round(math.sin(u * 6 + i) * 2)
            y = top + cut - round(u * BURN_EMBER_RISE)
            surf.fill(BURN_EDGE[0][1] if u < 0.5 else BURN_EDGE[-1][1], (x, y, 1, 1))

    def _eye_points(self, img, left, top):
        w = img.get_width()
        flip = self.facing == -1
        for gx, gy in EYE_GRID_PX:
            ix = (w - 2 - gx) if flip else (gx + 1)
            yield left + ix, top + gy + 1

    def draw_emissive(self, surf, cam, alpha):
        if self.dead:
            if Entity.assets is not None and self.sprite:
                self._draw_burn_emissive(surf, cam, alpha)
            return
        ti = self._visual_intro_ms()
        if ti is not None and ti < INTRO_EYES_MS:
            return
        if self.dazed:
            if self.seen():
                self.draw_stun_stars(surf, cam, alpha)        # hendur fyrir augum: engin augu
            return
        super().draw_emissive(surf, cam, alpha)
        if not self.seen():
            return
        if Entity.assets is not None and self.sprite:
            if ti is not None:
                self._draw_sack_glow(surf, cam, alpha, ti)
            if self.phase >= 2:
                self._draw_eye_glow(surf, cam, alpha)
            if self.shielded:
                for i, a, sp, sx, cy, rx, ry in self._shroud_wisps(cam, alpha):
                    x = round(sx + math.cos(a) * rx)
                    y = round(cy + math.sin(a) * ry)
                    surf.fill(SHROUD_GLOW, (x, y, 1, 1))
        if self.fsm.state != "telegraph":
            return
        rp = self.render_pos(alpha)
        c = (round(rp.x - cam[0]), round(rp.y - cam[1]))
        if self.pattern == "stomp" and self.warning is not None:
            self.warning.draw_emissive(surf, cam, alpha)
        elif self.pattern == "ladles":
            color = pygame.Color(COLORS["danger"])
            for deg in self.ladle_directions():
                a = math.radians(deg)
                end = (c[0] + math.cos(a) * LADLE_WARN_PX, c[1] + math.sin(a) * LADLE_WARN_PX)
                pygame.draw.line(surf, color, c, end, LADLE_WARN_WIDTH)
        elif self.pattern == "darkness":
            f = min(1.0, self.fsm.time_ms / max(1.0, self.tele_ms))
            r = round(self.radius + (DARK_WARN_START_PX - self.radius) * (1.0 - f))
            if r > 0:
                pygame.draw.circle(surf, pygame.Color(DARK_WARN_COLOR), c, r,
                                   min(DARK_WARN_WIDTH, r))

    def _draw_eye_glow(self, surf, cam, alpha):
        """2. og 3. fasi: augun glóa (daufur bjarmi kringum augnapixlana)."""
        sx, sy = self.screen_pos(cam, alpha)
        pose = self.anim_pose()
        img = self.sprite_image()
        left, top = self.sprite_topleft(img, sx, sy)
        left += pose.dx
        top += pose.dy
        hi = int(self.anim_ms // EYE_GLOW_PULSE_MS) % 2 == 0
        color = EYE_GLOW[0] if hi else EYE_GLOW[1]
        for x, y in self._eye_points(img, left, top):
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                surf.fill(color, (x + dx, y + dy, 1, 1))

    def _draw_sack_glow(self, surf, cam, alpha, ti):
        """Innkoma: pokinn glóir að innan þegar hún lyftir honum."""
        a, b = INTRO_SACK_GLOW_MS
        if not (a <= ti < b):
            return
        sx, sy = self.screen_pos(cam, alpha)
        img = self.sprite_image()
        left, top = self.sprite_topleft(img, sx, sy)
        w = img.get_width()
        flip = self.facing == -1
        k = int((ti - a) // 90)
        for i, (gx, gy) in enumerate(SACK_GLOW_PX):
            if (i + k) % 3 == 0:
                continue
            ix = (w - 2 - gx) if flip else (gx + 1)
            surf.fill(SACK_GLOW[(i + k) % 2], (left + ix, top + gy + 1, 1, 1))


def _shroud_haze():
    """Dithered margföldunarmynd: hjúpurinn dekkir gólfið kringum hana (í cache)."""
    img = _BURN_CACHE.get("haze")
    if img is None:
        w, h = 2 * SHROUD_RX + 10, 2 * SHROUD_RY + 10
        img = pygame.Surface((w, h))
        img.fill((255, 255, 255))
        cx, cy = w / 2, h / 2
        for y in range(h):
            for x in range(w):
                d = ((x - cx) / (w / 2)) ** 2 + ((y - cy) / (h / 2)) ** 2
                if d < 1.0 and ((x + y) % 2 == 0 or d < 0.45):
                    img.set_at((x, y), SHROUD_HAZE)
        _BURN_CACHE["haze"] = img
    return img


__all__ = ["Gryla", "LADLE_RADIUS", "LADLE_WARN_PX"]
