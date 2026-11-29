"""Debug (F5, F8, F10, smoke) og álagspróf í RunState: RunDebugMixin
(v3 · V04).

Færð orðrétt úr states/run.py (sama röð, sömu docstrings og athugasemdir).
Mixin-klasinn hefur hvorki __init__ né eigin gögn: allt ástand er sett í
RunState.__init__ (run.py).
"""

import math

from pygame.math import Vector2

from ..config import ENEMIES, PARTICLES, TILE
from ..entities.props import Stairs
from ..world.run_context import SEALS_REQUIRED
from .run_parts import (BENCH_ENEMY_IDS, BENCH_MIN_PLAYER_DIST, BENCH_IFRAMES_MS,
                        BENCH_PROJ_RADIUS, BENCH_PROJ_COLOR, BENCH_PARTICLE_PRESETS,
                        BENCH_RATE_BURST, DEBUG_SPAWN_COUNT, DEBUG_SPAWN_ID,
                        DEBUG_SPAWN_RADIUS_TILES)


class RunDebugMixin:
    """Debug-aðgerðir (kafli 27) og --benchmark."""

    # ── Debug: F5 og F8 (kafli 27) ──
    @staticmethod
    def _open_tiles(floor, tiles):
        return [(tx, ty) for tx, ty in tiles
                if floor.is_floor_tile(tx, ty) and not floor.is_wall(tx, ty)]

    def _debug_kill_all(self):
        """Allir lifandi óvinir og Boss deyja (die()), svo virkt bardagaherbergi og
        Boss-bardagi ljúki eðlilega. Skuggabaldur fylgir lýsinu, ekki herbergjum."""
        for enemy in list(self.enemies) + list(self.spawn_queue):
            if enemy.alive and not enemy.dead and enemy is not self.shadow:
                enemy.die()
        director = self.director
        if director.active:
            director.pending = []
            director.waves = []

    def debug_skip_room(self):
        """F5 (og smoke): ef stiginn er kominn er hann notaður (næsta hæð, eða
        Krossgötur, V24); annars er hreinsað fyrst og Sunna færð í næsta herbergi."""
        self._debug_skip_room()

    def debug_boss_step(self):
        """Smoke, Boss-ham: einu skrefi nær sigri. Stigi til → næsta hæð; Boss
        hæðarinnar lifandi í bardaga → hann deyr (eins og F5: die()); annars, ef
        Bossinn er ósigraður → Sunna inn í salinn (eins og F10). Skilar heiti
        aðgerðarinnar ("stairs", "kill", "hall") eða None (bíður, t.d. dauðafade)."""
        if self.test_room or self.floor is None or self.player is None or self.player.dead:
            return None
        stairs = self.stairs()
        if stairs is not None:
            stairs.interact(self.player)    # ── V24 B ── um stigann: Krossgötur geta opnast
            return "stairs"
        boss = self.boss
        if self.ctx.boss_fight:
            if boss is not None and not boss.dead:
                self._debug_kill_all()
                return "kill"
            return None
        if boss is None and self.hall_boss_id() is not None:
            self._debug_boss()
            return "hall"
        return None

    def stairs(self):
        """Stigi hæðarinnar (birtist eftir sigur á Boss), eða None."""
        return next((p for p in self.props if isinstance(p, Stairs) and p.alive), None)

    def _debug_skip_room(self):
        floor = self.floor
        if self.test_room or floor is None or not floor.rooms:
            return
        stairs = self.stairs()
        if stairs is not None:
            stairs.interact(self.player)    # ── V24 B ── um stigann: Krossgötur geta opnast
            return
        self._debug_kill_all()
        rooms = sorted(floor.rooms, key=lambda r: r.index)
        current = floor.room_at(self.player.pos)
        i = rooms.index(current) if current in rooms else -1
        room = rooms[(i + 1) % len(rooms)]
        cx, cy = room.center_px()
        tiles = self._open_tiles(floor, room.interior_tiles())
        if tiles:
            tx, ty = min(tiles, key=lambda t: ((t[0] + 0.5) * TILE - cx) ** 2
                         + ((t[1] + 0.5) * TILE - cy) ** 2)
            cx, cy = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        player = self.player
        player.pos = Vector2(cx, cy)
        player.prev_pos = Vector2(player.pos)
        self.camera.follow(player.pos)
        self.camera.snap()
        self._last_tile = None

    def _debug_boss(self):
        """F10: öll innsigli brotin, hliðið opið, virkur bardagi hreinsaður burt og
        Sunna á innra tile salarins næst hliðinu."""
        floor = self.floor
        if self.test_room or floor is None or floor.boss_room is None:
            return
        self.ctx.seals = max(self.ctx.seals, SEALS_REQUIRED)
        self._emit("seals_changed", seals=self.ctx.seals)
        director = self.director
        if director.active:
            for enemy in director.enemies:
                enemy.alive = False
            director.reset()
        room = self._fight_room
        if room is not None:
            for gate in self.room_gates.get(room.index, ()):
                gate.open()
        self._fight_room = None
        self._lock_room = None
        for gate in self.boss_gates:
            gate.open()
        self._gates_changed()
        hall = floor.boss_room
        tiles = self._open_tiles(floor, hall.interior_tiles())
        if not tiles:
            return
        ref = self.boss_gates[0].pos if self.boss_gates else Vector2(hall.center_px())
        tx, ty = min(tiles, key=lambda t: ((t[0] + 0.5) * TILE - ref.x) ** 2
                     + ((t[1] + 0.5) * TILE - ref.y) ** 2)
        player = self.player
        player.pos = Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)
        player.prev_pos = Vector2(player.pos)
        self.camera.follow(player.pos)
        self.camera.snap()
        self._last_tile = None

    def _debug_spawn(self):
        floor = self.floor
        player = self.player
        room = floor.room_at(player.pos) if floor.rooms else None
        if room is not None:
            tiles = self._open_tiles(floor, room.interior_tiles())
        else:
            px, py = floor.tile_at(player.pos)
            r = DEBUG_SPAWN_RADIUS_TILES
            near = [(x, y) for y in range(py - r, py + r + 1) for x in range(px - r, px + r + 1)
                    if (x - px) ** 2 + (y - py) ** 2 <= r * r]
            tiles = self._open_tiles(floor, near)
        if not tiles:
            return
        for _ in range(DEBUG_SPAWN_COUNT):
            tx, ty = self.rng.choice(tiles)
            self.spawn_enemy(DEBUG_SPAWN_ID, ((tx + 0.5) * TILE, (ty + 0.5) * TILE))

    # ── Álagspróf (--benchmark, kafli 27) ─────────
    def setup_benchmark(self, enemies, projectiles, particles):
        """Sunna í Boss-salinn (eins og F10) án Boss-bardaga; fyllt upp í óvini, skot og
        agnir (benchmark_fill). Tölur umfram stærð poolanna eru klipptar við hana.
        Skilar (óvinir, skot, agnir) sem fyllt er upp í."""
        self.benchmark = True
        self._debug_boss()
        floor, player = self.floor, self.player
        # Myndavélin læst við salinn eins og í Boss-bardaga: allur salurinn á skjánum.
        self.camera.lock(self.hall_rect_px())
        self.camera.follow(player.pos)
        self.camera.snap()
        hall = floor.boss_room
        lo2 = BENCH_MIN_PLAYER_DIST ** 2
        self._bench_tiles = [
            ((tx + 0.5) * TILE, (ty + 0.5) * TILE)
            for tx, ty in self._open_tiles(floor, hall.interior_tiles())
            if ((tx + 0.5) * TILE - player.pos.x) ** 2
            + ((ty + 0.5) * TILE - player.pos.y) ** 2 >= lo2]
        self._bench_area = (hall.x * TILE, hall.y * TILE,
                            (hall.x + hall.w) * TILE, (hall.y + hall.h) * TILE)
        self._bench = (int(enemies), min(int(projectiles), self.projectiles.size),
                       min(int(particles), self.particles.capacity))
        self.benchmark_fill()
        self._flush_spawn_queue()
        return self._bench

    def _bench_keep_player(self):
        """Sunna má ekki deyja og runið má ekki enda: i-frames, fullt líf og fullt lýsi
        (enginn Skuggabaldur)."""
        player = self.player
        player.iframes_ms = max(player.iframes_ms, BENCH_IFRAMES_MS)
        player.hp = player.max_hp
        lantern = player.lantern
        if lantern.oil < lantern.max_oil:
            lantern.gain(lantern.max_oil - lantern.oil, "debug")

    def benchmark_fill(self):
        """Fyllir upp í lifandi óvini (jafnt úr BENCH_ENEMY_IDS), skot og agnir; kallað
        fyrir hvern ramma álagsprófsins. Skilar {"enemies", "projectiles", "particles",
        "by_type"} eftir áfyllinguna."""
        n_enemies, n_proj, n_part = self._bench
        self._bench_keep_player()
        rng = self.rng
        # Óvinir: 16 eða 17 af hverri tegund (fyrstu tegundirnar fá afganginn).
        ids = BENCH_ENEMY_IDS
        base, extra = divmod(n_enemies, len(ids))
        by_type = dict.fromkeys(ids, 0)
        for e in self.enemies + self.spawn_queue:
            if e.alive and not e.dead and e.enemy_id in by_type and e is not self.boss:
                by_type[e.enemy_id] += 1
        for i, eid in enumerate(ids):
            want = base + (1 if i < extra else 0)
            while by_type[eid] < want and self._bench_tiles:
                self.spawn_enemy(eid, rng.choice(self._bench_tiles))
                by_type[eid] += 1
        # Skot: óvinaskot úr handahófskenndum stöðum í handahófskenndar áttir.
        x0, y0, x1, y1 = self._bench_area
        live = sum(1 for p in self.projectiles.active if p.alive)
        cfg = ENEMIES["utilegumadur"]
        while live < n_proj:
            angle = rng.uniform(0.0, 2.0 * math.pi)
            pos = (rng.uniform(x0, x1), rng.uniform(y0, y1))
            vel = Vector2(math.cos(angle), math.sin(angle)) * cfg["proj_speed"]
            if self.spawn_projectile(pos=pos, velocity=vel, damage=cfg["damage"],
                                     owner="enemy", radius=BENCH_PROJ_RADIUS,
                                     max_range=cfg["proj_range"],
                                     color=BENCH_PROJ_COLOR) is None:
                break
            live += 1
        # Agnir: blanda af forskriftum úr PARTICLES.
        ps = self.particles
        while ps.count < n_part:
            before = ps.count
            preset = rng.choice(BENCH_PARTICLE_PRESETS)
            spec = PARTICLES[preset]
            count = spec["count"] if isinstance(spec["count"], int) else BENCH_RATE_BURST
            ps.emit(preset, (rng.uniform(x0, x1), rng.uniform(y0, y1)),
                    count=min(count, n_part - ps.count))
            if ps.count == before:
                break
        enemies = sum(by_type.values())
        return {"enemies": enemies, "by_type": by_type,
                "projectiles": n_proj if live >= n_proj else live,
                "particles": n_part if ps.count >= n_part else ps.count}
