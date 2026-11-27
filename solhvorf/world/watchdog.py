"""FightWatchdog: bardagi sem getur ekki klárast kostar mest 40 s, ekki runið (v3 · V02, F2).

Talar aðeins við heimsviðmót RunState: `director` (WaveDirector), `floor`, `ctx`,
`boss`, `player`, `hud.minimap`, `hall_rect_px()`, `_banner(key)` og `_emit(...)`.
Notar enga slembitölu og breytir engu nema eitthvað sé fast.

- Framvinda núllstillir klukkuna: atburðirnir í PROGRESS_EVENTS, og þegar
  `len(director.enemies)` hækkar (vera birtist). Klukkan er leiktími: hún gengur
  aðeins þegar `update` er kallað úr `RunState._update_rooms`, svo pása (og hit stop)
  stöðvar hana.
- Bardagaherbergi (athugað á `check_ms` fresti): eftir `warn_s` án framvindu er
  `relocate(e)` kallað á hverja lifandi veru bardagans utan herbergisins og allar
  lifandi verur bardagans merktar á litla kortinu (`kind="warn"`). Eftir `resolve_s`
  hverfa AÐEINS verur sem eru (a) utan herbergis bardagans eða (b) á tile sem Sunna
  kemst ekki að (BFS frá tile Sunnu um gólf-tiles herbergisins, sama veggjaregla og
  hreyfing: `floor.is_wall`). Vera í herberginu sem Sunna nær í hverfur aldrei. Hverfi
  einhver: án herfangs (`alive = False`, ekki `die()`; ekkert `enemy_killed`, ekkert
  loot), `pending` og `waves` tæmast, og sé herbergið þá tómt klárast bardaginn eftir
  venjulegu leiðinni (`room_cleared`, innsigli, hlið og verðlaun herbergisins); borðinn
  „watchdog“ sést (`kind="resolve"`). Hverfi engin gerist ekkert og bardaginn heldur
  áfram (athugað aftur á `check_ms` fresti).
- Boss-bardagi: tími safnast meðan Bossinn er utan salarins (stækkaðs um
  `boss_margin_px`) eða óskynjanlegur; eftir `boss_lost_s` er hann færður í miðju
  salarins (`kind="boss_return"`). Bossinn er aldrei drepinn sjálfkrafa.
- Hvert inngrip sendir atburðinn `watchdog` (kind, enemy_id, biome, seed) og, AÐEINS
  í glugga (ekki headless), eina línu í `log_path()`. Aldrei í `save/`.

Krókurinn `relocate` (fn(enemy) -> bool) er None þar til öryggisnet V01
(`ConfinementNet.relocate`) er tengt; þangað til er flutningi sleppt.
"""

import os
from collections import deque
from datetime import datetime

from pygame.math import Vector2

from .. import config

_EPS_MS = 1e-6
# Rót verkefnisins út frá staðsetningu þessarar skrár (solhvorf/world/watchdog.py),
# ekki vinnumöppunni.
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROGRESS_EVENTS = ("damage_dealt", "player_hit", "enemy_killed", "boss_phase",
                   "iframe_dodge", "doors_locked", "boss_started")
LOG_LINE = "{time} {kind} {enemy_id} biome={biome} seed={seed}"
_NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def log_path():
    """Skrá inngripa í glugga (V18 færir hana í log_dir())."""
    return os.path.join(ROOT, "logs", "watchdog.log")


def write_log_line(line, path=None):
    """Bætir einni línu (UTF-8) aftan við skrána; OSError er hunsuð."""
    path = log_path() if path is None else path
    try:
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        pass


class FightWatchdog:
    def __init__(self, run):
        self.run = run
        self.relocate = None            # krókur V01: fn(enemy) -> bool
        self.interventions = 0          # inngrip í runinu (allar hæðir)
        self.reset()

    # ── Líftími ───────────────────────────────────
    def bind(self, bus):
        """Áskrift að framvindu (kallað úr RunState._subscribe, í scope runsins)."""
        if bus is None:
            return
        bus.unsubscribe_owner(self)
        for event in PROGRESS_EVENTS:
            bus.subscribe(event, self._on_progress, owner=self)
        bus.subscribe("room_cleared", self._on_room_cleared, owner=self)

    def reset(self):
        """Ný hæð: klukkurnar núllast og merkin hverfa."""
        self.idle_ms = 0.0              # leiktími án framvindu í virkum bardaga
        self.boss_lost_ms = 0.0         # leiktími sem Bossinn hefur verið týndur
        self._check_ms = 0.0
        self._fight_on = False
        self._n_enemies = 0
        self.warned = False
        self.marking = False
        self._banner_pending = False
        self._set_marks([])

    # ── Atburðir ──────────────────────────────────
    def _on_progress(self, **_):
        self.idle_ms = 0.0
        self.warned = False

    def _on_room_cleared(self, **_):
        # Borði varðhundsins sést ofan á borða herbergisins (sama skref).
        if self._banner_pending:
            self._banner_pending = False
            self.run._banner("watchdog")

    # ── Uppfærsla ─────────────────────────────────
    def update(self, dt):
        run = self.run
        director = run.director
        player = run.player
        if getattr(run, "benchmark", False) or player is None or player.dead:
            return
        active = bool(director.active)
        if active and not self._fight_on:
            self._start_watch(director)
        elif not active and self._fight_on:
            self._end_watch()
        self._fight_on = active
        boss = self._watched_boss()
        if boss is None:
            self.boss_lost_ms = 0.0
        if not active and boss is None:
            self._check_ms = 0.0
            return
        ms = dt * 1000.0
        if active:
            self.idle_ms += ms
            n = len(director.enemies)
            if n > self._n_enemies:     # vera birtist: framvinda
                self.idle_ms = 0.0
                self.warned = False
            self._n_enemies = n
        cfg = config.WATCHDOG
        check = float(cfg["check_ms"])
        self._check_ms += ms
        if self._check_ms < check - _EPS_MS:
            return
        self._check_ms -= check
        if active:
            self._check_fight(director, cfg)
        if boss is not None:
            self._check_boss(boss, cfg, check)

    def _start_watch(self, director):
        self.idle_ms = 0.0
        self._check_ms = 0.0
        self._n_enemies = len(director.enemies)
        self.warned = False
        self.marking = False

    def _end_watch(self):
        self.idle_ms = 0.0
        self.warned = False
        self.marking = False
        self._banner_pending = False
        self._set_marks([])

    # ── Bardagaherbergi ───────────────────────────
    @staticmethod
    def _fighters(director):
        return [e for e in director.enemies
                if getattr(e, "alive", False) and not getattr(e, "dead", False)]

    def _in_room(self, enemy, room):
        floor = self.run.floor
        return floor is not None and floor.room_at(enemy.pos) is room

    def _reachable(self, room):
        """Tiles herbergisins sem Sunna kemst að: BFS frá tile Sunnu um gólf-tiles
        herbergisins með sömu veggjareglu og hreyfing (`floor.is_wall`: veggir og lokuð
        hlið). Tile Sunnu sjálfrar er upphafið þótt hún standi t.d. í hliði."""
        run = self.run
        floor = run.floor
        player = run.player
        if floor is None or player is None or room is None:
            return set()
        start = floor.tile_at(player.pos)
        reach = {start}
        queue = deque((start,))
        while queue:
            tx, ty = queue.popleft()
            for dx, dy in _NEIGHBOURS:
                t = (tx + dx, ty + dy)
                if t in reach or not room.contains_tile(*t):
                    continue
                if not floor.is_floor_tile(*t) or floor.is_wall(*t):
                    continue
                reach.add(t)
                queue.append(t)
        return reach

    def _removable(self, enemy, room, reach):
        """(a) utan herbergis bardagans, eða (b) á tile sem Sunna kemst ekki að."""
        if not self._in_room(enemy, room):
            return True
        return self.run.floor.tile_at(enemy.pos) not in reach

    def _check_fight(self, director, cfg):
        if self.idle_ms >= cfg["resolve_s"] * 1000.0 - _EPS_MS:
            if self._resolve(director):
                return
        if not self.warned and self.idle_ms >= cfg["warn_s"] * 1000.0 - _EPS_MS:
            self._warn(director)
        if self.marking:
            self._update_marks(director)

    def _warn(self, director):
        self.warned = True
        fighters = self._fighters(director)
        outside = [e for e in fighters if not self._in_room(e, director.room)]
        relocate = self.relocate
        if relocate is not None:
            for enemy in outside:
                relocate(enemy)
        self.marking = True
        self._update_marks(director)
        first = outside[0] if outside else (fighters[0] if fighters else None)
        self._intervene("warn", first)

    def _resolve(self, director):
        """Verur utan herbergisins eða utan seilingar Sunnu hverfa. Skilar True ef
        einhver hvarf; annars gerist ekkert (bardaginn heldur áfram)."""
        fighters = self._fighters(director)
        room = director.room
        reach = self._reachable(room)
        gone = [e for e in fighters if self._removable(e, room, reach)]
        if not gone:
            return False
        director.pending = []
        director.waves = []
        for enemy in gone:
            cancel = getattr(enemy, "cancel_attack", None)
            if callable(cancel):
                cancel()                # engin viðvörun stendur eftir af horfinni veru
            enemy.alive = False         # hverfur: ekki die(), ekkert herfang
        self.idle_ms = 0.0
        self.warned = False
        self.marking = False
        self._set_marks([])
        # Borðinn aftur ofan á borða herbergisins aðeins ef það hreinsast núna.
        self._banner_pending = len(gone) == len(fighters)
        self.run._banner("watchdog")
        self._intervene("resolve", gone[0])
        return True

    def _update_marks(self, director):
        self._set_marks([(e.pos.x, e.pos.y) for e in self._fighters(director)])

    def _set_marks(self, marks):
        minimap = getattr(getattr(self.run, "hud", None), "minimap", None)
        if minimap is not None:
            minimap.marks = list(marks)

    # ── Boss-bardagi ──────────────────────────────
    def _watched_boss(self):
        run = self.run
        boss = run.boss
        if not run.ctx.boss_fight or boss is None:
            return None
        if not getattr(boss, "alive", False) or getattr(boss, "dead", False):
            return None
        floor = run.floor
        if floor is None or floor.boss_room is None:
            return None
        return boss

    def _boss_lost(self, boss, cfg):
        x, y, w, h = self.run.hall_rect_px()
        m = cfg["boss_margin_px"]
        px, py = boss.pos.x, boss.pos.y
        inside = x - m <= px <= x + w + m and y - m <= py <= y + h + m
        return not inside or not boss.seen() or bool(getattr(boss, "hidden", False))

    def _check_boss(self, boss, cfg, check):
        if self._boss_lost(boss, cfg):
            self.boss_lost_ms += check
        else:
            self.boss_lost_ms = 0.0
            return
        if self.boss_lost_ms < cfg["boss_lost_s"] * 1000.0 - _EPS_MS:
            return
        self.boss_lost_ms = 0.0
        center = Vector2(self.run.floor.boss_room.center_px())
        boss.pos = Vector2(center)
        boss.prev_pos = Vector2(center)
        self._intervene("boss_return", boss)

    # ── Inngrip ───────────────────────────────────
    def _intervene(self, kind, enemy):
        run = self.run
        self.interventions += 1
        enemy_id = getattr(enemy, "enemy_id", None) if enemy is not None else None
        ctx = run.ctx
        biome = ctx.biome.id
        seed = ctx.seed
        run._emit("watchdog", kind=kind, enemy_id=enemy_id, biome=biome, seed=seed)
        game = run.game
        if game is not None and not getattr(game, "headless", True):
            write_log_line(LOG_LINE.format(time=datetime.now().isoformat(timespec="seconds"),
                                           kind=kind, enemy_id=enemy_id, biome=biome,
                                           seed=seed))
