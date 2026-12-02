"""Boss-salurinn í RunState (kafli 12): BossHallMixin (v3 · V04).

Færð orðrétt úr states/run.py (sama röð, sömu docstrings og athugasemdir).
Mixin-klasinn hefur hvorki __init__ né eigin gögn: allt ástand er sett í
RunState.__init__ (run.py).
Nafnspjaldið (_draw_boss_card) er áfram í run.py: próf skipta út
`solhvorf.states.run.draw_text` og lesa textana.
"""

from pygame.math import Vector2

from ..config import HALL_BARREL_S, RUNE_OFFERS, TILE
from ..entities.bosses import BOSS_CLASSES
from ..entities.props import Barrel, Stairs
from ..world import boss_select
from .run_parts import (BOSS_SPAWN_OFFSET_TILES, BOSS_HALL_WALL_TILES, INTRO_QUAKE_MS,
                        BOSS_CARD_MS, DARK_HALL_BOSSES, DARK_HALL_MULT, DARK_HALL_FADE_MS,
                        INTRO_TRAUMA, INTRO_ROCK_MS, INTRO_ROCK_COUNT, INTRO_GATE_DUST,
                        NO_RUNE_CHOICE_BOSSES, _TIMER_EPS_MS)

# Samsetning bylgju 3 (V17, G): stiginn og tunna salarins eru minnst þetta mörg tiles
# hvort frá öðru (tunnan er í miðjum sal; stiginn víkur ef hún stendur þar).
HALL_STAIRS_CLEAR_TILES = 2


class BossHallMixin:
    """Boss-salur: hlið, myndavél, innkoma, tunna salarins og lok bardagans."""

    # ── Boss-salur (kafli 12) ─────────────────────
    def hall_boss_id(self, floor=None):
        """boss_id hæðarinnar ef hann er til sem klasi og er ósigraður, annars None.
        ── V34 ── Bossinn er `floor_boss()` (varaboss eða upprunalegi), ekki ctx.biome.boss."""
        floor = self.floor if floor is None else floor
        if self.test_room or floor is None or floor.boss_room is None:
            return None
        boss_id = self.floor_boss()
        if boss_id not in BOSS_CLASSES or boss_id in self.ctx.bosses_defeated:
            return None
        return boss_id

    # ── V34 ── varabossar (world/boss_select.py)
    def floor_boss(self, index=None):
        """Boss hæðarinnar `index` (sjálfgefið núverandi hæð): `ctx.forced_boss[hæð]` ef
        hann er þvingaður, annars valið sem load_floor reiknaði einu sinni og geymdi í
        `ctx.floor_boss[hæð]` (reiknað hér ef það vantar). Upprunalegi Bossinn
        (`ctx.biome.boss`) nema varaboss hafi verið valinn."""
        ctx = self.ctx
        index = ctx.biome_index if index is None else int(index)
        pinned = boss_select.forced(ctx, index)
        if pinned is not None:
            return pinned
        table = getattr(ctx, "floor_boss", None)
        if not isinstance(table, dict):
            table = ctx.floor_boss = {}
        if index not in table:
            table[index] = boss_select.select(self.game, ctx, index)
        return table[index]

    def _hall_boss_class(self, floor=None):
        """Klasi Boss hæðarinnar (floor_boss), eða None (prufuherbergi, enginn salur)."""
        floor = self.floor if floor is None else floor
        if self.test_room or floor is None or floor.boss_room is None:
            return None
        return BOSS_CLASSES.get(self.floor_boss())

    def _prepare_hall(self, floor):
        """load_floor, á undan floor_surface: `prepare_hall(floor)` á klasa Bossins ef hann
        er til (sjálfgefið ekkert; Ormurinn V35 breytir salnum)."""
        cls = self._hall_boss_class(floor)
        prep = getattr(cls, "prepare_hall", None) if cls is not None else None
        if callable(prep):
            prep(floor)

    def _hall_props(self, floor):
        """load_floor: hlutir salarins sem Boss hæðarinnar leggur til (`hall_props(run,
        floor)` á klasanum, t.d. klukka Djáknans), eða []."""
        cls = self._hall_boss_class(floor)
        fn = getattr(cls, "hall_props", None) if cls is not None else None
        return list(fn(self, floor) or ()) if callable(fn) else []

    def in_boss_hall(self, pos=None):
        """Er staðurinn (sjálfgefið Sunna) á innra gólfi Boss-salar?"""
        floor = self.floor
        if self.test_room or floor is None or floor.boss_room is None:
            return False
        pos = self.player.pos if pos is None else pos
        return floor.boss_room.contains_tile(*floor.tile_at(pos))

    def hall_braziers(self):
        """Eldstæðin innan Boss-salarins (Grýla og HUD nota fjölda þeirra)."""
        floor = self.floor
        if self.test_room or floor is None or floor.boss_room is None:
            return []
        hall, tile_at = floor.boss_room, floor.tile_at
        return [b for b in self.braziers if hall.contains_tile(*tile_at(b.pos))]

    def hall_rect_px(self):
        """Rétthyrningur salarins í px með BOSS_HALL_WALL_TILES af vegg í kring."""
        hall = self.floor.boss_room
        m = BOSS_HALL_WALL_TILES
        return ((hall.x - m) * TILE, (hall.y - m) * TILE,
                (hall.w + 2 * m) * TILE, (hall.h + 2 * m) * TILE)

    def boss_spawn_pos(self):
        """Miðja salarins hliðruð um BOSS_SPAWN_OFFSET_TILES frá hliðinu (eftir ásnum
        frá hliði að miðju)."""
        hall = self.floor.boss_room
        center = Vector2(hall.center_px())
        if not self.boss_gates:
            return center
        d = center - self.boss_gates[0].pos
        if abs(d.x) >= abs(d.y):
            axis = Vector2(1 if d.x >= 0 else -1, 0)
        else:
            axis = Vector2(0, 1 if d.y >= 0 else -1)
        return center + axis * (BOSS_SPAWN_OFFSET_TILES * TILE)

    def intro_time_ms(self):
        """Tími frá upphafi innkomu (ms) meðan Boss-bardaginn er í innkomu, annars None."""
        boss = self.boss
        if not self.ctx.boss_fight or boss is None or boss.dead \
                or boss.fsm.state != "intro":
            return None
        return boss.fsm.time_ms

    def boss_card_visible(self):
        """Nafnspjaldið sést síðustu BOSS_CARD_MS innkomunnar."""
        t = self.intro_time_ms()
        if t is None:
            return False
        start = self.boss.cfg["intro_ms"] - BOSS_CARD_MS
        return t >= start - _TIMER_EPS_MS

    def ambient_mult(self):
        """Margfaldari ambient: dimmur salur (Jólakötturinn) frá upphafi bardagans þar til
        Bossinn deyr; dofnar línulega á DARK_HALL_FADE_MS í byrjun innkomunnar."""
        boss = self.boss
        if not self.ctx.boss_fight or boss is None or boss.dead                 or boss.boss_id not in DARK_HALL_BOSSES:
            return 1.0
        if boss.fsm.state == "intro":
            f = min(1.0, boss.fsm.time_ms / DARK_HALL_FADE_MS)
            return 1.0 - (1.0 - DARK_HALL_MULT) * f
        return DARK_HALL_MULT

    def _check_boss_fight(self):
        """Bardaginn hefst þegar Sunna er á innra gólfi salarins, Boss hæðarinnar er
        ósigraður og enginn Boss er til."""
        if self.ctx.boss_fight or self.boss is not None or self.player.dead or self.benchmark:
            return
        boss_id = self.hall_boss_id()
        if boss_id is not None and self.in_boss_hall():
            self._start_boss_fight(boss_id)

    def _start_boss_fight(self, boss_id):
        ctx = self.ctx
        self._close_gates(self.floor.boss_room, self.boss_gates)
        for gate in self.boss_gates:
            self.particles.emit("petrify", gate.pos, count=INTRO_GATE_DUST)
        self._gates_changed()
        # ── V07 ── hliðin lokast: door_lock gegnum EVENT_SOUNDS (V22: gate_slam)
        self._emit("gates_closed", boss_id=boss_id)
        self.camera.lock(self.hall_rect_px())
        self.camera.follow(self.player.pos)
        self.camera.snap()
        boss = self.spawn_boss(boss_id, self.boss_spawn_pos())
        ctx.boss_fight = True
        meta = getattr(self.game, "meta", None)
        self._intro_skippable = meta is not None and meta.intro_seen(boss_id)
        if meta is not None:
            meta.mark_intro_seen(boss_id)
        self._intro_rock_ms = 0.0
        self._hall_barrel_ms = 0.0
        self._emit("boss_started", boss_id=boss_id, max_hp=boss.max_hp,
                   thresholds=tuple(boss.thresholds()))

    def _hall_barrel_alive(self):
        hall = self.floor.boss_room
        tile_at = self.floor.tile_at
        return any(b.alive and hall.contains_tile(*tile_at(b.pos)) for b in self.barrels)

    def _spawn_hall_barrel(self):
        barrel = Barrel(self.floor.boss_room.center_px(), bus=self._bus)
        self.barrels.append(barrel)
        self.props.append(barrel)
        self.entities.append(barrel)
        return barrel

    def _update_boss_fight(self, dt):
        """Skref 3: innkoman (nötur og grjót), tunnan og lok bardagans."""
        ctx = self.ctx
        if not ctx.boss_fight:
            return
        boss = self.boss
        if boss is None:
            ctx.boss_fight = False
            return
        if not boss.alive:
            self._finish_boss_fight(boss)
            return
        ms = dt * 1000.0
        t = self.intro_time_ms()
        quake = INTRO_QUAKE_MS.get(boss.boss_id)
        if t is not None and quake is not None and quake[0] <= t < quake[1]:
            cam = self.camera
            if cam.trauma < INTRO_TRAUMA:
                cam.add_trauma(INTRO_TRAUMA - cam.trauma)
            self._intro_rock_ms += ms
            while self._intro_rock_ms >= INTRO_ROCK_MS - _TIMER_EPS_MS:
                self._intro_rock_ms -= INTRO_ROCK_MS
                self._drop_rock()
        if self._hall_barrel_alive():
            self._hall_barrel_ms = 0.0
        else:
            self._hall_barrel_ms += ms
            if self._hall_barrel_ms >= HALL_BARREL_S[boss.boss_id] * 1000.0 - _TIMER_EPS_MS:
                self._hall_barrel_ms = 0.0
                self._spawn_hall_barrel()

    def _drop_rock(self):
        hall = self.floor.boss_room
        rng = self._intro_rng
        x = (hall.x + rng.random() * hall.w) * TILE
        y = (hall.y + rng.random() * hall.h) * TILE
        self.particles.emit("petrify", (x, y), count=INTRO_ROCK_COUNT)

    def _finish_boss_fight(self, boss):
        """Dauðafade Bossins er búið: hliðið opnast, myndavélin aflæsist, stiginn
        birtist í miðjum sal og rúnaval opnast. Eftir Grýlu: enginn stigi og ekkert
        rúnaval; runið endar í lok skrefsins (_finish_run_victory)."""
        ctx = self.ctx
        ctx.boss_fight = False
        ctx.bosses_defeated.append(boss.boss_id)
        self.boss = None
        practice = getattr(self.game, "practice", None)    # ── V49 ── æfing: sigurskjár
        if boss.boss_id in NO_RUNE_CHOICE_BOSSES or (practice is not None
                                                     and practice.boss_ends_run()):
            self._pending_victory = True
            return
        for gate in self.boss_gates:
            gate.open()
        self._gates_changed()
        self.camera.lock(None)
        stairs = Stairs(self._hall_stairs_pos(), on_use=self.next_floor)  # bylgja 3 (V17, G)
        self.props.append(stairs)
        self.entities.append(stairs)
        if boss.boss_id not in NO_RUNE_CHOICE_BOSSES:
            self.open_rune_choice(RUNE_OFFERS["boss"], source="boss", can_skip=False)

    def _hall_stairs_pos(self):
        """Samsetning bylgju 3 (V17, G): staður stigans eftir fall Bossins. Miðja salarins,
        nema lifandi tunna standi nær henni en HALL_STAIRS_CLEAR_TILES tiles (tunna
        salarins er í miðjunni; próf festa bæði hana og stigann þar): þá miðja næsta lausa
        gólf-tile salarins (enginn hlutur á því) sem er minnst HALL_STAIRS_CLEAR_TILES
        tiles frá miðjunni og frá hverri lifandi tunnu, svo E velji ekki alltaf stigann.
        Jafnt: lægra (ty, tx). Engin slembitala."""
        floor = self.floor
        hall = floor.boss_room
        center = Vector2(hall.center_px())
        clear2 = (HALL_STAIRS_CLEAR_TILES * TILE) ** 2
        barrels = [Vector2(b.pos) for b in self.barrels if b.alive]
        if not any((b - center).length_squared() < clear2 for b in barrels):
            return center
        tile_at = floor.tile_at
        taken = {tile_at(p.pos) for p in self.props if p.alive}
        best = None
        for tx, ty in hall.interior_tiles():
            if ((tx, ty) in taken or not floor.is_floor_tile(tx, ty)
                    or floor.is_wall(tx, ty)):
                continue
            c = Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)
            d2 = (c - center).length_squared()
            if d2 < clear2 or any((c - b).length_squared() < clear2 for b in barrels):
                continue
            key = (d2, ty, tx)
            if best is None or key < best[0]:
                best = (key, c)
        return center if best is None else best[1]

    def _try_skip_intro(self, inp):
        """Bil í innkomu sleppir henni ef Bossinn hefur sést áður; bilið er étið."""
        if not self._intro_skippable or not inp.buffered("dash"):
            return
        if self.intro_time_ms() is None:
            return
        self.boss.skip_intro()
        inp.consume("dash")
