"""ConfinementNet: öryggisnet herbergisreglunnar (v3 · V01, PLAN-V3.md kafli 6.0).

Leikur má aldrei festa leikmann: vera bardaga sem lendir utan læsta herbergisins
(Blink, hrinding, galli) kemur til baka eftir FIGHT["stray_ms"] af leiktíma.

- `update(dt)` gerir ekkert nema `run.director.active`. Fyrir hverja lifandi veru í
  `director.enemies` (ekki í EXEMPT_IDS) utan `director.room` safnast leiktími; fari
  hann yfir stray_ms er `relocate(e)` kallað. Teljarinn núllast þegar veran er aftur
  inni, og öllum teljurum er hent þegar bardaganum lýkur.
- `relocate(enemy)` setur veruna á miðju gólf-tile í `director.room` (það sem er
  næst verunni af þeim sem eru minnst WAVES["min_spawn_dist"] frá Sunnu; annars það
  sem er fjærst Sunnu, sama regla og `WaveDirector.choose_spawn`). Engin slembiröð
  er dregin. Árás í aðdraganda fellur niður og veran fer í eltistöðu sína. Agnir á
  báðum stöðum eins og í Blink Skottu og atburðurinn `enemy_returned` einu sinni.

Þar til samsetningin færir FIGHT í config.py les einingin
`getattr(config, "FIGHT", {"stray_ms": 1500})`.
"""

from pygame.math import Vector2

from .. import config
from ..combat.collision import circle_hits_wall
from ..config import TILE
from ..entities.enemies.skotta import BLINK_COLORS, BLINK_PARTICLE_COUNT, BLINK_PARTICLES

EXEMPT_IDS = ("sending", "skuggabaldur")    # fara gegnum veggi; netið lætur þær vera
DEFAULT_FIGHT = {"stray_ms": 1500}
_TIMER_EPS_MS = 1e-6


def stray_ms():
    """Leiktími utan herbergis áður en vera er flutt til baka (ms)."""
    fight = getattr(config, "FIGHT", None) or DEFAULT_FIGHT
    return float(fight.get("stray_ms", DEFAULT_FIGHT["stray_ms"]))


def _alive(enemy):
    return getattr(enemy, "alive", False) and not getattr(enemy, "dead", False)


def _center(tile):
    return Vector2((tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE)


class ConfinementNet:
    EXEMPT_IDS = EXEMPT_IDS

    def __init__(self, run):
        self.run = run
        self._out_ms = {}           # vera -> leiktími utan herbergis (ms)

    # ── Líftími ───────────────────────────────────
    def reset(self):
        """Ný hæð: öllum teljurum hent."""
        self._out_ms = {}

    def out_ms(self, enemy):
        """Leiktími verunnar utan herbergis bardagans (ms; 0 ef inni)."""
        return self._out_ms.get(enemy, 0.0)

    # ── Uppfærsla ─────────────────────────────────
    def update(self, dt):
        director = getattr(self.run, "director", None)
        if director is None or not director.active:
            if self._out_ms:
                self._out_ms = {}       # bardaganum lauk
            return
        floor = getattr(self.run, "floor", None)
        room = director.room
        if floor is None or room is None:
            return
        ms = dt * 1000.0
        limit = stray_ms() - _TIMER_EPS_MS
        out = self._out_ms
        seen = set()
        for enemy in list(director.enemies):
            if not _alive(enemy) or getattr(enemy, "enemy_id", None) in EXEMPT_IDS:
                continue
            if floor.room_at(enemy.pos) is room:
                continue
            seen.add(enemy)
            t = out.get(enemy, 0.0) + ms
            if t >= limit:
                seen.discard(enemy)
                self.relocate(enemy)
            else:
                out[enemy] = t
        # Verur sem eru aftur inni, dauðar eða farnar úr bardaganum: teljarinn núllast.
        self._out_ms = {e: t for e, t in out.items() if e in seen}

    # ── Flutningur ────────────────────────────────
    def _target_tile(self, enemy, room, floor):
        """Tile í herberginu sem veran fer á, eða None ef ekkert rúmar hana."""
        radius = float(getattr(enemy, "radius", 0.0))
        is_wall = floor.is_wall
        tiles = [t for t in room.interior_tiles()
                 if not circle_hits_wall(is_wall, (t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE,
                                         radius)]
        if not tiles:
            return None
        player = getattr(self.run, "player", None)
        ppos = Vector2(player.pos) if player is not None else Vector2(room.center_px())
        min_d2 = config.WAVES["min_spawn_dist"] ** 2
        far = [t for t in tiles if (_center(t) - ppos).length_squared() >= min_d2]
        if far:
            epos = Vector2(enemy.pos)
            return min(far, key=lambda t: (_center(t) - epos).length_squared())
        return max(tiles, key=lambda t: (_center(t) - ppos).length_squared())

    def _particles(self, pos):
        ps = getattr(self.run, "particles", None)
        if ps is not None:
            ps.emit(BLINK_PARTICLES, Vector2(pos), color=list(BLINK_COLORS),
                    count=BLINK_PARTICLE_COUNT)

    def _emit(self, event, **data):
        bus = getattr(self.run, "bus", None)
        if bus is not None:
            bus.emit(event, **data)

    def relocate(self, enemy):
        """Setur veru bardagans aftur inn í herbergi hans; skilar True ef hún var flutt."""
        director = getattr(self.run, "director", None)
        floor = getattr(self.run, "floor", None)
        room = getattr(director, "room", None) if director is not None else None
        if floor is None or room is None or not _alive(enemy):
            return False
        tile = self._target_tile(enemy, room, floor)
        if tile is None:
            return False
        from_pos = Vector2(enemy.pos)
        to_pos = _center(tile)
        self._particles(from_pos)
        enemy.pos = Vector2(to_pos)
        enemy.prev_pos = Vector2(to_pos)
        cancel = getattr(enemy, "cancel_attack", None)
        if callable(cancel):
            cancel()
        fsm = getattr(enemy, "fsm", None)
        chase = getattr(enemy, "chase_state", None)
        if fsm is not None and chase is not None:
            fsm.set_state(chase)
        self._particles(to_pos)
        self._out_ms.pop(enemy, None)
        self._emit("enemy_returned", enemy_id=getattr(enemy, "enemy_id", None),
                   room=room.index, from_pos=from_pos, to_pos=Vector2(to_pos))
        return True


__all__ = ["ConfinementNet", "EXEMPT_IDS", "stray_ms"]
