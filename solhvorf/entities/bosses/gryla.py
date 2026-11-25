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
from .base import Boss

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
    def draw_emissive(self, surf, cam, alpha):
        super().draw_emissive(surf, cam, alpha)
        if self.dead or not self.seen():
            return
        if self.dazed:
            self.draw_stun_stars(surf, cam, alpha)
            return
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


__all__ = ["Gryla", "LADLE_RADIUS", "LADLE_WARN_PX"]
