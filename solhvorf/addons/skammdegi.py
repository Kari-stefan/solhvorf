"""V26 · Skammdegi (PLAN-V3.md, V26): reglurnar sem fara ekki um grunngildi tölu.

- `modify_stat` svarar AÐEINS krókunum þremur í `WaveDirector.start` (V21):
  `fight_budget` (Giljagaur, stig 2: +1), `fight_pool` (Stúfur, stig 3: bætist í pool 1. og
  2. hæðar) og `next_wave_alive` (Hurðaskellir, stig 7: 4). Allar aðrar tölur fara
  óbreyttar í gegn; reglur sem eru tölur breyta GRUNNGILDINU í `RunState.base_stat`
  (`world/skammdegi.value`), ekki hér.
- `order = 90` (fast): á eftir óvættavali V29 (`order = 80`), svo Stúfur bætist við EFTIR
  valið.
- Stig 13 (Kertasníkir): teljari í Boss-bardaga (`boss_started` → `boss_defeated`); sá
  fyrsti eftir `first_s`, svo á `every_s` fresti, og mest `max_alive` lifandi frá
  viðbótinni (sé hann enn á lífi fellur sá tími niður). Hann birtist rétt innan við hlið
  salarins (`run.spawn_enemy`) og fær `extra = True` (invariant I10 undanskilur hann).

Á stigi 0 gerir viðbótin ekkert: sama gildi úr öllum krókum, engin áskrift, ekkert teiknað.
"""

from pygame.math import Vector2

from ..config import TILE
from ..world import skammdegi
from . import Addon

INSIDE_PX = 24                  # Kertasníkir: svona langt inn fyrir hliðið (eins og sena V12)
INSIDE_MAX_TILES = 4            # leitað að opnu gólfi svona langt inn
_EPS_MS = 1e-6


class Skammdegi(Addon):
    order = 90                  # á eftir v29_verur (80): Stúfur bætist við eftir óvættavalið

    def __init__(self, run):
        super().__init__(run)
        self.level = 0
        self._bus = None
        self._boss = None           # regla stigs 13 (dict) eða None
        self._clear_fight()

    def _clear_fight(self):
        self.boss_ms = None         # tími frá upphafi Boss-bardaga (None: enginn bardagi)
        self.slots = 0              # tímar sem hafa liðið (fyrsti, svo á every_s fresti)
        self.kertasnikir = None     # sá sem viðbótin kallaði á síðast
        self.spawned = 0            # fjöldi í þessum bardaga

    # ── Krókar ────────────────────────────────────
    def on_enter(self):
        self.level = int(skammdegi.run_level(self.run) or 0)
        self._boss = skammdegi.boss_extra(self.level) if self.level > 0 else None
        self._clear_fight()
        bus = getattr(self.run, "bus", None)
        if self._boss is None or bus is None:
            return
        self._bus = bus
        bus.subscribe("boss_started", self._on_boss_started, owner=self)
        bus.subscribe("boss_defeated", self._on_boss_defeated, owner=self)

    def on_exit(self):
        if self._bus is not None:
            self._bus.unsubscribe_owner(self)
        self._bus = None
        self._clear_fight()

    def on_floor(self):
        self._clear_fight()

    def modify_stat(self, name, value):
        if self.level <= 0 or name not in skammdegi.HOOK_KEYS:
            return value
        ctx = getattr(self.run, "ctx", None)
        floor = getattr(ctx, "biome_index", None)
        return skammdegi.hook(self.level, name, value, floor=floor)

    def update(self, dt):
        if self.boss_ms is None:
            return
        self.boss_ms += dt * 1000.0
        rule = self._boss
        due = (float(rule["first_s"]) + self.slots * float(rule["every_s"])) * 1000.0
        if self.boss_ms < due - _EPS_MS:
            return
        self.slots += 1
        if self.alive_count() >= int(rule["max_alive"]):
            return                  # einn í einu: þessi tími fellur niður
        boss = getattr(self.run, "boss", None)
        player = getattr(self.run, "player", None)
        if boss is None or getattr(boss, "dead", False) or player is None or player.dead:
            return
        self.spawn()

    # ── Kertasníkir (stig 13) ─────────────────────
    def _on_boss_started(self, **_):
        self._clear_fight()
        self.boss_ms = 0.0

    def _on_boss_defeated(self, **_):
        self.boss_ms = None

    def alive_count(self):
        e = self.kertasnikir
        return int(e is not None and e.alive and not getattr(e, "dead", False))

    def spawn_pos(self):
        """Rétt innan við hlið salarins: INSIDE_PX frá hliðinu í átt að miðju salarins, á
        opnu gólfi innan salarins (leitað lengra inn ef þarf); annars miðja salarins."""
        run = self.run
        floor = run.floor
        hall = floor.boss_room
        center = Vector2(hall.center_px())
        gates = getattr(run, "boss_gates", None) or ()
        if not gates:
            return center
        gate = Vector2(gates[0].pos)
        d = center - gate
        if d.length_squared() == 0:
            return center
        d = d.normalize()
        for k in range(INSIDE_MAX_TILES + 1):
            pos = gate + d * (INSIDE_PX + k * TILE)
            tx, ty = floor.tile_at(pos)
            if (hall.contains_tile(tx, ty) and floor.is_floor_tile(tx, ty)
                    and not floor.is_wall(tx, ty)):
                return pos
        return center

    def spawn(self):
        rule = self._boss
        enemy = self.run.spawn_enemy(rule["boss_extra"], self.spawn_pos())
        enemy.extra = True          # ekki úr pool bardagans (I10)
        self.kertasnikir = enemy
        self.spawned += 1
        return enemy


ADDON = Skammdegi
