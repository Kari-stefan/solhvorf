"""P17 · Galdraveður: fyrirsát Sendinga (áfangi 2, POLISH.md U9).

Á 2. og 3. hæð, með líkum GALDRAVEDUR["chance"] per hæð, EINU SINNI: þegar Sunna
hefur hreinsað GALDRAVEDUR["cleared_needed"] bardagaherbergi og gengur á gangi milli
herbergja (enginn bardagi, enginn Boss-bardagi) kemur borði, vindhviða (rákir) og
GALDRAVEDUR["count"] Sendingar svífa inn úr myrkrinu úr jafndreifðum áttum,
GALDRAVEDUR["dist"] px frá Sunnu, eftir GALDRAVEDUR["telegraph_ms"] spawn-viðvörun
(rauður hringur sem blikkar, eins og aðrar spawn-viðvaranir; hann sést líka inni í
veggjum því Sendingar koma í gegnum þá). Engar hurðir læsast; þær elta þar til þær
eru drepnar. Aldrei á 1. hæð, í prufuherbergi eða í álagsprófi.

Slembi: eigin random.Random úr run.ctx.seed og hæð (ALDREI run.rng). Ákvörðunin er
tekin í on_floor (`decide`), svo hún er óháð því sem gerist á hæðinni.

Sendingar elta Sunnu hvert sem er: RunState lætur verur utan herbergis Sunnu sofa,
svo viðbótin uppfærir þær Sendingar sem leikurinn uppfærir ekki í þessu skrefi.
"""

import math
import random

import pygame
from pygame.math import Vector2

from .. import strings
from ..combat.collision import draw_telegraph_ring, telegraph_blink_on
from ..config import COLORS, GALDRAVEDUR, PALETTE, TILE, VIEW
from ..core.rng import mix_seed
from ..entities.enemies import ENEMY_CLASSES        # noqa: F401  (skráir Sendingu)
from . import Addon

SEED_SALT = 0x6A1DB0      # slembiröð fyrirsátarinnar (óháð öðrum viðbótum)
EDGE_MARGIN_PX = TILE     # spawn-staðir innan marka hæðarinnar
ROTATE_STEP_DEG = 10      # leit að snúningi sem heldur öllum stöðum innan hæðarinnar

# Útlit (aðeins teikning)
SPAWN_RING_RADIUS = 8
SPAWN_RING_COLOR = COLORS["danger"]
GUST_STREAKS = 26
GUST_COLORS = (PALETTE["s"], PALETTE["g"], PALETTE["c"])
GUST_DIM = 0.55
GUST_LEN = (18, 46)
GUST_SPEED = (420, 640)    # px/s (skjáhnit heimsins, 640 × 360)
GUST_SLANT = 0.18          # rákirnar hallast örlítið niður
DISSOLVE_PARTICLES = "dash"        # reykur þegar Sending leysist upp (forskrift sem er til)
DISSOLVE_COLORS = (PALETTE["c"], PALETTE["g"])
DISSOLVE_COUNT = 8
GUST_FADE = 0.25           # fyrstu og síðustu 25% dofna inn og út


def floor_rng(seed, biome):
    return random.Random(mix_seed(seed, biome) ^ SEED_SALT)


def decide(seed, biome, test_room=False):
    """(kemur galdraveður á þessari hæð, horn fyrstu Sendingar í gráðum, rng)."""
    rng = floor_rng(seed, biome)
    roll = rng.random()
    angle = rng.uniform(0.0, 360.0)
    happens = (not test_room and int(biome) in GALDRAVEDUR["biomes"]
               and roll < GALDRAVEDUR["chance"])
    return happens, angle, rng


def spawn_points(center, angle_deg, floor=None, count=None, dist=None):
    """count staðir dist frá center, jafndreift um hring (byrjað í angle_deg)."""
    count = GALDRAVEDUR["count"] if count is None else count
    dist = GALDRAVEDUR["dist"] if dist is None else dist

    def ring(start):
        pts = []
        for i in range(count):
            a = math.radians(start + 360.0 * i / count)
            pts.append(Vector2(center) + Vector2(math.cos(a), math.sin(a)) * dist)
        return pts

    if floor is None:
        return ring(angle_deg)
    x0, y0 = EDGE_MARGIN_PX, EDGE_MARGIN_PX
    x1, y1 = floor.w * TILE - EDGE_MARGIN_PX, floor.h * TILE - EDGE_MARGIN_PX
    # Hringnum er snúið (í ROTATE_STEP_DEG skrefum) þar til allir staðirnir eru innan
    # hæðarinnar; annars eru þeir klemmdir að jaðrinum.
    for k in range(0, 360, ROTATE_STEP_DEG):
        pts = ring(angle_deg + k)
        if all(x0 <= p.x <= x1 and y0 <= p.y <= y1 for p in pts):
            return pts
    pts = ring(angle_deg)
    for p in pts:
        p.x = min(max(p.x, x0), x1)
        p.y = min(max(p.y, y0), y1)
    return pts


class GaldravedurAddon(Addon):
    order = 140

    def __init__(self, run):
        super().__init__(run)
        self.armed = False          # kemur á þessari hæð og hefur ekki komið enn
        self.fired = False
        self.times = 0              # hve oft á þessari hæð (mest 1)
        self.angle = 0.0
        self.pending = []           # [[pos, ms eftir]]
        self.spawned = []           # Sendingar fyrirsátarinnar
        self.gust_ms = None
        self.streaks = []           # (y, lengd, hraði, fasi, litur)
        self._rng = None

    # ── Hæð ───────────────────────────────────────
    def on_floor(self):
        run = self.run
        ctx = run.ctx
        test_room = bool(getattr(run, "test_room", False)) or bool(getattr(run, "benchmark",
                                                                           False))
        happens, angle, rng = decide(ctx.seed, ctx.biome_index, test_room)
        self.armed = happens
        self.fired = False
        self.times = 0
        self.angle = angle
        self._rng = rng
        self.pending = []
        self.spawned = []
        self.gust_ms = None
        self.streaks = []

    def on_enter(self):
        bus = getattr(self.run, "bus", None)
        if bus is not None:
            bus.subscribe("boss_started", self._on_boss_started, owner=self)

    def on_exit(self):
        bus = getattr(self.run, "bus", None)
        if bus is not None:
            bus.unsubscribe_owner(self)

    def _on_boss_started(self, **_):
        self.dissolve_sendings()

    def dissolve_sendings(self):
        """Boss-bardagi hefst: allar Sendingar leysast upp í reyk (án herfangs og án
        enemy_killed, svo þær teljast ekki drepnar) og biðröð fyrirsátarinnar tæmist."""
        run = self.run
        self.pending = []
        enemy_id = GALDRAVEDUR["enemy"]
        particles = getattr(run, "particles", None)
        out = 0
        for e in list(run.enemies) + list(getattr(run, "spawn_queue", ())):
            if e.enemy_id != enemy_id or not e.alive or e.dead:
                continue
            e.cancel_attack()
            e.dead = True               # Actor-dauði: Enemy.die (atburður, herfang) sleppt
            e.death_ms = 0.0
            if particles is not None:
                particles.emit(DISSOLVE_PARTICLES, Vector2(e.pos), color=list(DISSOLVE_COLORS),
                               count=DISSOLVE_COUNT)
            out += 1
        return out

    # ── Skilyrði ──────────────────────────────────
    def cleared_combat_rooms(self):
        floor = self.run.floor
        if floor is None:
            return 0
        return sum(1 for r in floor.rooms if r.type == "combat" and r.state == "cleared")

    def in_corridor(self):
        run = self.run
        floor = run.floor
        if floor is None or not floor.rooms or run.player is None:
            return False
        return floor.room_at(run.player.pos) is None

    def should_fire(self):
        run = self.run
        if not self.armed or self.fired:
            return False
        if getattr(run, "test_room", False) or getattr(run, "benchmark", False):
            return False
        player = run.player
        if player is None or player.dead:
            return False
        if run.ctx.boss_fight or run.boss is not None:
            return False
        director = getattr(run, "director", None)
        if director is not None and director.active:
            return False
        if getattr(run, "_lock_room", None) is not None:
            return False
        if self.cleared_combat_rooms() < GALDRAVEDUR["cleared_needed"]:
            return False
        return self.in_corridor()

    def fire(self):
        """Borðinn, vindhviðan og spawn-viðvaranirnar (Sendingarnar koma eftir þær)."""
        run = self.run
        self.fired = True
        self.armed = False
        self.times += 1
        ms = float(GALDRAVEDUR["telegraph_ms"])
        self.pending = [[p, ms] for p in spawn_points(run.player.pos, self.angle, run.floor)]
        hud = getattr(run, "hud", None)
        if hud is not None:
            hud.banner(strings.BANNERS["galdravedur"], ms=hud.long_banner_ms())  # V10
            # Borðinn lifir þar til Sendingarnar eru komnar inn (og venjulegan tíma á eftir).
            hud.banner_ms = float(hud.banner_ms) + ms
        bus = getattr(run, "bus", None)
        if bus is not None:
            bus.emit("telegraph", source_id=GALDRAVEDUR["enemy"])     # hljóð sem er til
            bus.emit("mood_started", mood_id="galdravedur")     # ── V38 ── Sagnakverið
        rng = self._rng or floor_rng(run.ctx.seed, run.ctx.biome_index)
        self.streaks = [
            (rng.uniform(0, VIEW[1]), rng.uniform(*GUST_LEN), rng.uniform(*GUST_SPEED),
             rng.uniform(0, VIEW[0]), rng.choice(GUST_COLORS))
            for _ in range(GUST_STREAKS)]
        self.gust_ms = 0.0

    # ── Uppfærsla ─────────────────────────────────
    def update(self, dt):
        run = self.run
        ms = dt * 1000.0
        if self.should_fire():
            self.fire()
        if self.gust_ms is not None:
            self.gust_ms += ms
            if self.gust_ms >= GALDRAVEDUR["gust_ms"]:
                self.gust_ms = None
        if self.pending:
            still = []
            for entry in self.pending:
                entry[1] -= ms
                if entry[1] <= 1e-6:
                    self.spawned.append(run.spawn_enemy(GALDRAVEDUR["enemy"],
                                                        Vector2(entry[0])))
                else:
                    still.append(entry)
            self.pending = still
        self._wake_sendings(dt)

    def _wake_sendings(self, dt):
        """Sendingar sem RunState lét sofa (utan herbergis Sunnu) eru uppfærðar hér."""
        run = self.run
        awake = getattr(run, "_awake", None)
        if awake is None:
            return
        room = run.room
        for e in run.enemies:
            if e.enemy_id == GALDRAVEDUR["enemy"] and e.alive and not awake(e, room):
                e.update(dt)

    # ── Teikning ──────────────────────────────────
    def draw_emissive(self, surf, cam, alpha):
        if self.pending:
            total = float(GALDRAVEDUR["telegraph_ms"])
            color = pygame.Color(SPAWN_RING_COLOR)
            for pos, left in self.pending:
                if not telegraph_blink_on(max(0.0, total - left)):   # ── V19 ──
                    continue
                c = (round(pos.x - cam[0]), round(pos.y - cam[1]))
                draw_telegraph_ring(surf, color, c, SPAWN_RING_RADIUS)   # ── V19 (J) ──
        if self.gust_ms is not None and self.streaks:
            self._draw_gust(surf)

    def _draw_gust(self, surf):
        """Vindhviða: daufar rákir sem þjóta yfir skjáinn (í heimsupplausn, ADD-lagið)."""
        total = float(GALDRAVEDUR["gust_ms"])
        t = self.gust_ms / total
        fade = min(1.0, t / GUST_FADE, (1.0 - t) / GUST_FADE)
        if fade <= 0:
            return
        s = self.gust_ms / 1000.0
        w = VIEW[0]
        for y, length, speed, phase, col in self.streaks:
            x = (phase + speed * s) % (w + length) - length
            yy = y + x * GUST_SLANT * 0.25     # rákin færist örlítið niður á leiðinni
            c = pygame.Color(col)
            k = fade * GUST_DIM
            color = (int(c.r * k), int(c.g * k), int(c.b * k))
            pygame.draw.line(surf, color, (round(x), round(yy)),
                             (round(x + length), round(yy + length * GUST_SLANT)), 1)


ADDON = GaldravedurAddon

__all__ = ["GaldravedurAddon", "GALDRAVEDUR", "decide", "spawn_points", "floor_rng"]
