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
from ..entities.enemies.v25_elites import choose_floor_elite     # ── V25 ──
from ..world.confinement import EXEMPT_IDS as GATE_EXEMPT_IDS
from ..world.run_context import SEALS_REQUIRED
from .run_parts import GATED_ROOM_TYPES, REWARD_KINDS, SHADOW_ID, GATE_CLEAR_EPS, _TIMER_EPS_MS

# Samsetning bylgju 3 (V17, F): vera utan bardagans sem lokast í dyrum fer á laust tile
# utan herbergisins, mest þetta mörg tiles frá dyra-tile-inu (annars inn í herbergið).
GATE_FREE_SEARCH_TILES = 4


def _spawns_variants(run):
    """── V25 ── True þegar RunState.spawn_enemy velur ELITE_CLASSES (kóðabútur V25 í
    states/run.py). Fram að samsetningu spawnar Elite-herbergið grunnveru afbrigðisins,
    svo leikurinn rekst aldrei á auðkenni sem spawn_enemy þekkir ekki."""
    code = getattr(getattr(type(run), "spawn_enemy", None), "__code__", None)
    return code is not None and "ELITE_CLASSES" in code.co_names


class RoomFightMixin:
    """Bardagaherbergi (hurðir, WaveDirector, innsigli, verðlaun) og Skuggabaldur."""

    # ── Bardagaherbergi (kafli 5, mynd 3; kafli 13, „Innsigli“) ──
    def _close_gates(self, room, gates):
        """Hurðir herbergis eða hlið salar lokast (eina leiðin, kafli 12 og 13); Sunna
        er alltaf inni í herberginu og laus á eftir (_free_from_gates)."""
        for gate in gates:
            gate.close()
        self._free_from_gates(room, gates)
        self._free_enemies_from_gates(room, gates)     # samsetning bylgju 3 (V17, F)

    def _free_enemies_from_gates(self, room, gates):
        """Samsetning bylgju 3 (V17, F; invariant I04): lifandi vera sem skarast við
        lokað dyra-tile er færð á miðju næsta lausa gólf-tile, innan herbergisins ef hún
        tilheyrir bardaganum (eða er Bossinn), annars utan þess. Sama regla og þegar
        Sunna er losuð (næsta tile sem hringurinn rúmast á, mælt frá miðju verunnar);
        engin slembitala. Verur sem fara gegnum veggi (EXEMPT_IDS) eru látnar vera."""
        floor = self.floor
        if room is None or floor is None:
            return
        closing = {t for g in gates for t in g.tiles}
        if not closing:
            return
        director = self.director
        fight = director.enemies if director.active else ()
        for enemy in list(self.enemies) + list(self.spawn_queue):
            if (not enemy.alive or getattr(enemy, "dead", False)
                    or getattr(enemy, "enemy_id", None) in GATE_EXEMPT_IDS):
                continue
            x, y, r = enemy.pos.x, enemy.pos.y, enemy.radius
            if not circle_hits_wall(lambda tx, ty: (tx, ty) in closing, x, y, r):
                continue
            inside = enemy is self.boss or enemy in fight
            tile = self._gate_free_tile(room, closing, x, y, r, inside)
            if tile is None and not inside:
                tile = self._gate_free_tile(room, closing, x, y, r, True)
            if tile is None:
                continue
            enemy.pos = Vector2((tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE)
            enemy.prev_pos = Vector2(enemy.pos)

    def _gate_free_tile(self, room, closing, x, y, r, inside):
        """Næsta laust gólf-tile (hringur r rúmast á miðju þess) við (x, y): í herberginu
        (inside), eða utan þess og tengt dyrunum (mest GATE_FREE_SEARCH_TILES skref frá
        lokuðu dyra-tile-unum eftir opnu gólfi). Jafnt: lægra (ty, tx). None ef ekkert."""
        floor = self.floor

        def open_floor(tx, ty):
            return floor.is_floor_tile(tx, ty) and not floor.is_wall(tx, ty)

        if inside:
            tiles = [t for t in room.interior_tiles() if open_floor(*t)]
        else:
            tiles, frontier = set(), set(closing)
            for _ in range(GATE_FREE_SEARCH_TILES):
                nxt = {(tx + dx, ty + dy) for tx, ty in frontier
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
                frontier = {t for t in nxt if t not in tiles and t not in closing
                            and not room.contains_tile(*t) and open_floor(*t)}
                tiles |= frontier
        free = [(tx, ty) for tx, ty in tiles
                if not circle_hits_wall(floor.is_wall, (tx + 0.5) * TILE,
                                        (ty + 0.5) * TILE, r)]
        if not free:
            return None
        return min(free, key=lambda t: (((t[0] + 0.5) * TILE - x) ** 2
                                        + ((t[1] + 0.5) * TILE - y) ** 2, t[1], t[0]))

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

    # ── V25 ── Elite-afbrigði hæðarinnar
    def floor_elite(self):
        """Elite-afbrigði hæðarinnar (variant_id, t.d. "mori"), reiknað einu sinni á hæð
        og geymt í ctx.floor_elites[hæð] (load_floor kallar á þetta). Sjálfgildið (Móri,
        Vatnanykur, Leppalúði) nema vistunin eigi lokið run (world/variety.py); próf
        þvinga afbrigði með ctx.floor_elites."""
        ctx = self.ctx
        table = getattr(ctx, "floor_elites", None)
        if table is None:
            table = ctx.floor_elites = {}
        floor = ctx.biome_index
        if floor not in table:
            table[floor] = choose_floor_elite(self.game, ctx.seed, floor)
        return table[floor]

    def _elite_spawn_id(self):
        """Auðkennið sem WaveDirector spawnar sem Elite: afbrigði hæðarinnar (í
        ctx.fight_elite), eða grunnvera ELITE["names"] ef afbrigðið vantar eða spawn_enemy
        þekkir ekki afbrigði enn (ctx.fight_elite = None)."""
        ctx = self.ctx
        variant = self.floor_elite()
        if variant is not None and _spawns_variants(self):
            ctx.fight_elite = variant
            return variant
        ctx.fight_elite = None
        return ELITE["names"][ctx.biome_index][0]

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
            elite_id = self._elite_spawn_id()           # ── V25 ──
        else:
            budgets = biome.budgets
            budget = budgets[min(ctx.fights_started, len(budgets) - 1)]
            ctx.fights_started += 1
        self._fight_room = room
        self._fight_budget = budget
        self.director.start(room, budget, self.rng, elite_id, pool=self.fight_pool())

    def _finish_fight(self):
        room = self._fight_room
        if room is not None and room.state == "cursed":
            return self._finish_curse_fight(room)       # ── V32 (samsetning b6) ──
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
        # ── V22 ── seal: innsigli brotið (bardagaherbergi); gate: fjórða opnaði hliðin
        self._emit("room_cleared", index=room.index, seals=ctx.seals,
                   seal=room.type == "combat", gate=opened)
        if room.type == "combat":
            self._banner("gate_open" if opened else "seal_broken")
        self.roll_reward(room, self._fight_budget)

    def _finish_curse_fight(self, room):
        """── V32 ── Bölvuð bylgja (Álagablettur): hurðir opnast, room_cleared(cursed=True)
        og room.state = "cleared" (ekkert innsigli, engin venjuleg verðlaun). Flutt úr
        RunState._finish_fight í samsetningu bylgju 6."""
        self._fight_room = None
        for gate in self.room_gates.get(room.index, ()):
            gate.open()
        room.state = "cleared"
        self.curse = None
        self._gates_changed()
        self._emit("room_cleared", index=room.index, seals=self.ctx.seals, seal=False,
                   gate=False, cursed=True)
        return None

    def roll_reward(self, room, budget):
        """Með líkum WAVES["reward_chance"]: einn pickup í miðju herbergis (lýsi,
        hjarta eða silfur = budget, jafnar líkur). Skilar pickup eða None."""
        rng = self.rng
        if rng.random() >= self.stat("reward_chance", WAVES["reward_chance"]):   # ── V23 ──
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
        delay_ms = self.stat("shadow_delay_ms", LAMP["shadow_delay_ms"])   # ── V23 ── V24 ──
        if self._shadow_ms >= delay_ms - _TIMER_EPS_MS:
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
            # ── V37 ── shadow_warn: 8 s niðurtalningin byrjar
            self._emit("shadow_near",
                       ms=self.stat("shadow_delay_ms", LAMP["shadow_delay_ms"]))

    def _dismiss_shadow(self):
        self._shadow_ms = None
        if self.shadow is not None:
            self.shadow.alive = False
            self.shadow = None
            # ── V10 ── svörun: borðinn, og HUD og kortið hætta að púlsa og blikka
            self._banner("shadow_gone")
            self._emit("shadow_gone")
