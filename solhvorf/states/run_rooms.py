"""Bardagaherbergi og Skuggabaldur í RunState: RoomFightMixin (v3 · V04).

Færð orðrétt úr states/run.py (sama röð, sömu docstrings og athugasemdir).
Mixin-klasinn hefur hvorki __init__ né eigin gögn: allt ástand er sett í
RunState.__init__ (run.py).
"""

import math

from pygame.math import Vector2

from ..combat.collision import circle_hits_wall
from ..config import ELITE, ENEMIES, LAMP, TILE, TIMING, WAVES
from ..entities.enemies.base import HEART_HP
from ..world.run_context import SEALS_REQUIRED
from .run_parts import GATED_ROOM_TYPES, REWARD_KINDS, SHADOW_ID, GATE_CLEAR_EPS, _TIMER_EPS_MS


class RoomFightMixin:
    """Bardagaherbergi (hurðir, WaveDirector, innsigli, verðlaun) og Skuggabaldur."""

    # ── Bardagaherbergi (kafli 5, mynd 3; kafli 13, „Innsigli“) ──
    def _close_gates(self, room, gates):
        """Hurðir herbergis eða hlið salar lokast (eina leiðin, kafli 12 og 13); Sunna
        er alltaf inni í herberginu og laus á eftir (_free_from_gates)."""
        for gate in gates:
            gate.close()
        self._free_from_gates(room, gates)

    def _free_from_gates(self, room, gates):
        """Skarist hringur Sunnu við lokuð tile, eða sé miðja hennar utan herbergisins
        (í dyrunum eða í ganginum), er hún færð stystu leið inn: inn fyrir brún
        herbergisins með GATE_CLEAR_EPS bili. Annars er hún ekki færð.

        Óvinir lenda ekki í lokuðum tiles: í bardagaherbergjum spawna þeir eftir
        læsinguna, Bossinn eftir að hliðið lokast og Skuggabaldur fer í gegnum veggi."""
        player = self.player
        floor = self.floor
        if player is None or room is None or floor is None:
            return
        closing = {t for g in gates for t in g.tiles}
        x, y, r = player.pos.x, player.pos.y, player.radius
        inside = room.contains_tile(*floor.tile_at(player.pos))
        if inside and not circle_hits_wall(lambda tx, ty: (tx, ty) in closing, x, y, r):
            return
        m = r + GATE_CLEAR_EPS
        x0, x1 = room.x * TILE + m, (room.x + room.w) * TILE - m
        y0, y1 = room.y * TILE + m, (room.y + room.h) * TILE - m
        nx, ny = min(max(x, x0), x1), min(max(y, y0), y1)
        if circle_hits_wall(floor.is_wall, nx, ny, r):
            # Varaleið (t.d. stólpi innan við dyrnar): næsta lausa tile herbergisins.
            free = [(tx, ty) for tx, ty in room.interior_tiles()
                    if not circle_hits_wall(floor.is_wall, (tx + 0.5) * TILE,
                                            (ty + 0.5) * TILE, r)]
            if not free:
                return
            tx, ty = min(free, key=lambda t: ((t[0] + 0.5) * TILE - x) ** 2
                         + ((t[1] + 0.5) * TILE - y) ** 2)
            nx, ny = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        player.pos = Vector2(nx, ny)
        player.prev_pos = Vector2(player.pos)

    def _gates_changed(self):
        """Hurð eða hlið opnaðist eða lokaðist: sjónlína strax endurreiknuð."""
        self._last_tile = None
        for b in self.braziers:
            if b.lit:
                b.refresh_sight()

    def _update_rooms(self, dt):
        """Skref 3: núverandi herbergi, læsing hurða og WaveDirector."""
        floor = self.floor
        if self.test_room or floor is None or not floor.rooms:
            return
        player = self.player
        tile = floor.tile_at(player.pos)
        if tile != self._room_tile:
            self._room_tile = tile
            room = floor.room_at(player.pos)
            if room is not self.room:
                self.room = room
                if room is not None:
                    self._emit("room_entered", room_type=room.type, index=room.index)
        room = self.room
        self._check_boss_fight()
        self.watchdog.update(dt)            # v3 · V02: bardagi sem getur ekki klárast
        director = self.director
        if director.active:
            self.confinement.update(dt)     # v3 · V01: vera utan herbergis kemur til baka
            waves_left = len(director.waves)
            director.update(dt)
            if len(director.waves) < waves_left:
                self._hint("flare")             # önnur wave hófst
            if director.cleared:
                self._finish_fight()
            return
        if (self._lock_room is None and room is not None and room.type in GATED_ROOM_TYPES
                and room.state != "cleared" and not player.dead):
            self._lock_room = room
            self._lock_ms = float(TIMING["door_lock_ms"])
        if self._lock_room is not None:
            self._lock_ms -= dt * 1000.0
            if self._lock_ms <= _TIMER_EPS_MS:
                lock_room, self._lock_room = self._lock_room, None
                # Sunna gæti hafa stigið aftur út á 150 ms: þá læsist ekkert.
                if lock_room is room:
                    self._start_fight(lock_room)

    def fight_pool(self):
        """Pool biome óbreytt úr config (allar tegundir eru til sem klasar)."""
        return self.ctx.biome.pool

    def _start_fight(self, room):
        self._close_gates(room, self.room_gates.get(room.index, ()))
        self._gates_changed()
        self._emit("doors_locked", index=room.index)
        self._fights_begun += 1
        self._hint("attack", urgent=True)   # ── V10 ── tekur við strax (innan 0,3 s)
        if self._fights_begun >= 2:
            self._hint("flare")
        ctx = self.ctx
        biome = ctx.biome
        elite_id = None
        if room.type == "elite":
            budget = biome.elite_budget
            elite_id = ELITE["names"][ctx.biome_index][0]
        else:
            budgets = biome.budgets
            budget = budgets[min(ctx.fights_started, len(budgets) - 1)]
            ctx.fights_started += 1
        self._fight_room = room
        self._fight_budget = budget
        self.director.start(room, budget, self.rng, elite_id, pool=self.fight_pool())

    def _finish_fight(self):
        room = self._fight_room
        self._fight_room = None
        if room is None:
            return
        for gate in self.room_gates.get(room.index, ()):
            gate.open()
        room.state = "cleared"
        ctx = self.ctx
        ctx.rooms_cleared += 1
        opened = False
        if room.type == "combat":
            ctx.seals += 1
            if ctx.seals == SEALS_REQUIRED:
                for gate in self.boss_gates:
                    gate.open()
                opened = True
        self._gates_changed()
        self._emit("room_cleared", index=room.index, seals=ctx.seals)
        if room.type == "combat":
            self._banner("gate_open" if opened else "seal_broken")
        self.roll_reward(room, self._fight_budget)

    def roll_reward(self, room, budget):
        """Með líkum WAVES["reward_chance"]: einn pickup í miðju herbergis (lýsi,
        hjarta eða silfur = budget, jafnar líkur). Skilar pickup eða None."""
        rng = self.rng
        if rng.random() >= WAVES["reward_chance"]:
            return None
        kind = rng.choice(REWARD_KINDS)
        amount = {"oil": LAMP["drop_oil"], "heart": HEART_HP, "silver": int(budget)}[kind]
        return self.spawn_pickup(kind, Vector2(room.center_px()), amount)

    def _awake(self, enemy, player_room):
        """Kafli 24: verur sofa nema í herbergi Sunnu eða á gangi; Skuggabaldur sefur aldrei."""
        if player_room is None or enemy.enemy_id == SHADOW_ID or enemy is self.boss:
            return True
        if self.director.active and enemy in self.director.enemies:
            return True                     # v3 · V01: verur virks bardaga sofa aldrei
        room = self.floor.room_at(enemy.pos)
        return room is None or room is player_room

    # ── Skuggabaldur (kafli 8, „Þegar lýsið klárast“) ──
    def _update_shadow(self, dt):
        if self._shadow_ms is None or self.shadow is not None or self.player.dead:
            return
        self._shadow_ms += dt * 1000.0
        if self._shadow_ms >= LAMP["shadow_delay_ms"] - _TIMER_EPS_MS:
            self._shadow_ms = None
            self.shadow = self.spawn_enemy(SHADOW_ID, self._shadow_spawn_pos())
            self._emit("shadow_appeared")

    def _shadow_spawn_pos(self):
        player = self.player
        angle = self.rng.uniform(0.0, 2.0 * math.pi)
        dist = ENEMIES[SHADOW_ID]["spawn_dist"]
        pos = player.pos + Vector2(math.cos(angle), math.sin(angle)) * dist
        floor = self.floor
        if floor is not None:
            r = ENEMIES[SHADOW_ID]["radius"]
            pos.x = max(r, min(floor.w * TILE - r, pos.x))
            pos.y = max(r, min(floor.h * TILE - r, pos.y))
        return pos

    def _on_oil_empty(self, **_):
        if self.shadow is None and self._shadow_ms is None:
            self._shadow_ms = 0.0

    def _dismiss_shadow(self):
        self._shadow_ms = None
        if self.shadow is not None:
            self.shadow.alive = False
            self.shadow = None
            # ── V10 ── svörun: borðinn, og HUD og kortið hætta að púlsa og blikka
            self._banner("shadow_gone")
            self._emit("shadow_gone")
