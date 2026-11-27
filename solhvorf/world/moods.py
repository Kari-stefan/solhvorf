"""P19 · Herbergisbragur (POLISH.md U9): umhverfið sjálft tekur þátt í bardaganum.

Á hverri hæð fær EITT bardagaherbergjanna (tegund "combat") brag með líkum
MOODS["chance"]; valið kemur úr eigin slembiröð (run-seed og númer hæðar, ALDREI
run.rng). Einn bragur per biome:

  1 · Hrunhætta (Hraunhellar): dropasteinar falla með rauðri hringviðvörun.
  2 · Skafrenningur (Íshellar): vindhviður úr einni af fjórum áttum ýta öllu (ekkert
      damage; viðvörunin er ekki rauð).
  3 · Glóðagos (Grýluhellir): fastir gígar gjósa til skiptis með rauðri viðvörun.

Bragurinn er aðeins virkur meðan bardaginn í herberginu stendur (RunState setur
_fight_room í _start_fight og hreinsar í _finish_fight). Hættur eru `Attack` (sama
viðvörun, damage, i-frames og iframe_dodge og hjá óvinum); damage á óvini fer um
CollisionSystem.deal_damage. Aldrei er nema ein hætta bragsins lifandi í einu og engin
fyrstu MOODS["safe_ms"] bardagans.

Þessi eining er gögn og rökfræði (engin teikning); addons/moods.py tengir hana við
leikinn og teiknar.
"""

import math
import random

from pygame.math import Vector2

from ..combat.collision import Attack, move_circle
from ..config import MOODS, TILE
from ..sprites import EXTRA_SPRITES
from ..strings import MOOD_TEXT
from .floor import T_FLOOR

# ══ Gögn pakkans eru í config.py (MOODS), strings.py (MOOD_TEXT, nöfn upptaka í ENEMY_NAMES)
# og sprites.py (kafli P19 í EXTRA_SPRITES). GRIDS er sýn á gridin þar.
GRIDS = {name: EXTRA_SPRITES[name]["grid"] for name in ("m_rock",)}

WIND_DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))     # vindáttir (hvert vindurinn blæs)
_EPS = 1e-6


# ══ Val herbergis ════════════════════════════════════
def mood_seed(run_seed, floor_no):
    """Seed eigin slembiraðar bragsins á hæðinni (óháð run.rng og kortagerð)."""
    return ((int(run_seed) * 1000003 + int(floor_no) * 7919) & 0xFFFFFFFF) ^ MOODS["seed_salt"]


def pick_mood(run_seed, floor_no, floor, allowed=None, fresh=()):
    """(herbergi, mood_id) eða (None, None). Með líkum MOODS["chance"] fær eitt
    bardagaherbergi hæðarinnar brag biome-sins.

    V21: læstur bragur (ekki í `allowed`) gefur (None, None); nýopnaður (í `fresh`)
    hunsar líkurnar á hæð bragsins."""
    rng = random.Random(mood_seed(run_seed, floor_no))
    mood_id = MOODS["biome_mood"].get(int(floor_no))
    forced = mood_id is not None and mood_id in fresh
    if rng.random() >= MOODS["chance"] and not forced:
        return None, None
    if mood_id is None or floor is None:
        return None, None
    if allowed is not None and mood_id not in allowed:
        return None, None
    rooms = sorted((r for r in floor.rooms if r.type in MOODS["room_types"]),
                   key=lambda r: r.index)
    if not rooms:
        return None, None
    return rooms[rng.randrange(len(rooms))], mood_id


def interval(rng, spec):
    """Næsta millibil (ms) með flökti."""
    j = float(spec["jitter_ms"])
    return float(spec["interval_ms"]) + rng.uniform(-j, j)


# ══ Hætta ════════════════════════════════════════════
class MoodAttack(Attack):
    """Attack bragsins: hverfur strax (phase "done") þegar bragurinn hættir."""

    def __init__(self, mood, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.mood = mood
        self.hit_enemies = set()        # id óvina sem hafa tekið damage af þessari hættu

    def update(self, dt):
        if not self.mood.running:
            self.phase = "done"
            return
        super().update(dt)


class Mood:
    """Grunnur: tími bardagans (ms), ein hætta í einu, damage á óvini."""

    mood_id = ""

    def __init__(self, world, room, rng):
        self.world = world              # RunState (player, enemies, floor, collision)
        self.room = room
        self.rng = rng
        self.spec = MOODS[self.mood_id]
        self.t = 0.0                    # ms frá upphafi bardagans
        self.running = False
        self.hazard = None              # MoodAttack sem er lifandi (mest ein)
        self.events = []                # (heiti, gögn) fyrir teikningu; tæmt af viðbótinni

    # ── Líftími ───────────────────────────────────
    def start(self):
        self.running = True
        self.t = 0.0

    def stop(self):
        self.running = False
        coll = getattr(self.world, "collision", None)
        if coll is not None and coll.attacks:
            coll.attacks = [a for a in coll.attacks if getattr(a, "mood", None) is not self]
        if self.hazard is not None:
            self.hazard.phase = "done"
        self.hazard = None

    def update(self, dt):
        if not self.running:
            return
        self.t += dt * 1000.0
        self._step(dt)

    def _step(self, dt):
        pass

    # ── Hjálparföll ───────────────────────────────
    def hazard_live(self):
        h = self.hazard
        return h is not None and h.phase != "done"

    def alive_enemies(self):
        return [e for e in self.world.enemies if e.alive and not getattr(e, "dead", False)]

    def open_tile(self, tx, ty):
        floor = self.world.floor
        return floor.is_floor_tile(tx, ty) and not floor.is_wall(tx, ty)

    def room_open_tiles(self):
        room = self.room
        return [(tx, ty) for tx, ty in room.interior_tiles() if self.open_tile(tx, ty)]

    def snap(self, pos):
        """Næsti opni gólfpunktur í herberginu (miðja tile ef staðurinn er í vegg)."""
        floor = self.world.floor
        room = self.room
        x = min(max(float(pos[0]), room.x * TILE + 1), (room.x + room.w) * TILE - 1)
        y = min(max(float(pos[1]), room.y * TILE + 1), (room.y + room.h) * TILE - 1)
        tx, ty = floor.tile_at((x, y))
        if self.open_tile(tx, ty):
            return Vector2(x, y)
        tiles = self.room_open_tiles()
        if not tiles:
            return Vector2(x, y)
        tx, ty = min(tiles, key=lambda t: (((t[0] + 0.5) * TILE - x) ** 2
                                           + ((t[1] + 0.5) * TILE - y) ** 2, t))
        return Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)

    def add_hazard(self, center, spec, **extra):
        a = MoodAttack(self, "circle", spec["player_damage"], spec["telegraph_ms"],
                       spec["active_ms"], source_id=spec["source_id"],
                       center=Vector2(center), radius=spec["radius"])
        for k, v in extra.items():
            setattr(a, k, v)
        self.hazard = a
        self.world.collision.add_attack(a)
        return a

    def hit_enemies(self, attack, damage):
        """Óvinir innan formsins taka damage einu sinni per hættu (meðan hún er virk).
        Skilar fjölda sem tók damage."""
        if attack.phase != "active":
            return 0
        coll = self.world.collision
        n = 0
        for e in self.alive_enemies():
            if id(e) in attack.hit_enemies:
                continue
            if not attack.shape_hits(e.pos, e.radius):
                continue
            attack.hit_enemies.add(id(e))
            if coll.deal_damage(e, damage, source=attack):
                n += 1
        return n


# ══ 1 · Hrunhætta ════════════════════════════════════
class Hrun(Mood):
    mood_id = "hrun"

    def start(self):
        super().start()
        self.next_ms = float(MOODS["safe_ms"])
        self.drops = 0

    def _step(self, dt):
        spec = self.spec
        h = self.hazard
        if h is not None:
            if h.phase == "active":
                if not getattr(h, "landed", False):
                    h.landed = True
                    self.events.append(("impact", Vector2(h.center)))
                self.hit_enemies(h, spec["enemy_damage"])
            elif h.phase == "done":
                if not getattr(h, "landed", False):
                    h.landed = True
                    self.events.append(("impact", Vector2(h.center)))
                self.hazard = None
        if self.t + _EPS >= self.next_ms and not self.hazard_live():
            self.drop_at(self.pick_target())
            self.next_ms = self.t + interval(self.rng, spec)

    def pick_target(self):
        """~60% á Sunnu eða þar sem hún stefnir, ~20% á óvin, annars staður í herberginu."""
        spec = self.spec
        rng = self.rng
        roll = rng.random()
        player = self.world.player
        enemies = self.alive_enemies()
        if roll < spec["on_player"] and player is not None:
            base = Vector2(player.pos) + Vector2(player.velocity) * spec["lead_s"]
        elif roll < spec["on_player"] + spec["on_enemy"] and enemies:
            base = Vector2(enemies[rng.randrange(len(enemies))].pos)
        else:
            tiles = self.room_open_tiles()
            tx, ty = tiles[rng.randrange(len(tiles))] if tiles else self.room.center_tile()
            base = Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)
        a = rng.uniform(0.0, 2.0 * math.pi)
        d = rng.uniform(0.0, spec["scatter_px"])
        return self.snap(base + Vector2(math.cos(a), math.sin(a)) * d)

    def drop_at(self, pos):
        """Dropasteinn yfir pos: viðvörun telegraph_ms, svo höggið."""
        self.drops += 1
        a = self.add_hazard(pos, self.spec, landed=False, seed=self.rng.randrange(1 << 30))
        self.events.append(("drop", Vector2(a.center)))
        return a


# ══ 2 · Skafrenningur ════════════════════════════════
class Skafrenningur(Mood):
    mood_id = "skafrenningur"

    def start(self):
        super().start()
        self.next_ms = float(MOODS["safe_ms"])
        self.phase = "idle"             # "idle" | "warn" | "gust"
        self.phase_ms = 0.0
        self.wind = Vector2(1, 0)
        self.gusts = 0
        self.after_ms = 0.0             # tími frá því hviðunni lauk (teikning dvínar)

    def stop(self):
        super().stop()
        self.phase = "idle"

    def strength(self):
        """0 → 1: styrkur hviðunnar núna (0 utan hennar)."""
        if self.phase != "gust":
            return 0.0
        spec = self.spec
        ramp = max(1.0, float(spec["ramp_ms"]))
        t = self.phase_ms
        return max(0.0, min(1.0, t / ramp, (spec["gust_ms"] - t) / ramp))

    def begin_gust(self, direction=None):
        """Viðvörun hefst (áttin valin úr eigin slembiröð ef ekki gefin)."""
        if direction is None:
            direction = WIND_DIRS[self.rng.randrange(len(WIND_DIRS))]
        self.wind = Vector2(direction)
        self.phase = "warn"
        self.phase_ms = 0.0
        self.gusts += 1
        self.events.append(("warn", Vector2(self.wind)))

    def _step(self, dt):
        spec = self.spec
        if self.phase == "idle":
            self.after_ms += dt * 1000.0
            if self.t + _EPS >= self.next_ms:
                self.next_ms = self.t + interval(self.rng, spec)
                self.begin_gust()
            return
        self.phase_ms += dt * 1000.0
        if self.phase == "warn":
            if self.phase_ms + _EPS >= spec["warn_ms"]:
                self.phase_ms -= spec["warn_ms"]
                self.phase = "gust"
                self.events.append(("gust", Vector2(self.wind)))
            else:
                return
        if self.phase == "gust":
            self.push(dt)
            if self.phase_ms + _EPS >= spec["gust_ms"]:
                self.phase = "idle"
                self.phase_ms = 0.0
                self.after_ms = 0.0

    def push(self, dt):
        """Ýtir Sunnu, óvinum, skotum, skýjum og ögnum í vindáttina (aldrei í vegg)."""
        k = self.strength()
        if k <= 0:
            return
        spec = self.spec
        world = self.world
        floor = world.floor
        step = self.wind * (spec["push_px_s"] * k * dt)
        player = world.player
        if player is not None and not player.dead and not getattr(player, "hooked", False):
            d = step * spec["ice_mult"] if player.on_ice() else step
            player.pos, _, _ = move_circle(floor.is_wall, player.pos, player.radius, d)
        for e in self.alive_enemies():
            move = getattr(e, "_move_by", None)
            if move is not None:
                move(step)
            else:
                e.pos, _, _ = move_circle(floor.is_wall, e.pos, e.radius, step)
        pool = getattr(world, "projectiles", None)
        for p in (pool.active if pool is not None else ()):
            if not p.alive:
                continue
            nx, ny = p.pos.x + step.x, p.pos.y + step.y
            if not floor.is_wall(int(nx // TILE), int(ny // TILE)):
                p.pos.x, p.pos.y = nx, ny
        for z in getattr(world, "zones", ()):
            nx, ny = z.pos.x + step.x, z.pos.y + step.y
            if not floor.is_wall(int(nx // TILE), int(ny // TILE)):
                z.pos.x, z.pos.y = nx, ny
        ps = getattr(world, "particles", None)
        if ps is not None and ps.count:
            sx, sy = step.x, step.y
            xs, ys, txs = ps.x, ps.y, ps.tx
            for i in range(ps.count):
                if txs[i] is None:
                    xs[i] += sx
                    ys[i] += sy


# ══ 3 · Glóðagos ═════════════════════════════════════
class Crater:
    __slots__ = ("pos", "tile", "glow_ms", "erupting", "seed")

    def __init__(self, tile, seed):
        self.tile = tile
        self.pos = Vector2((tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE)
        self.glow_ms = 0.0              # ljós eftir gos (ms eftir)
        self.erupting = None            # MoodAttack meðan viðvörun eða gos stendur
        self.seed = seed


_HALF = TILE / 2 - 1


def footprint(floor, obj):
    """P28 · tiles sem hlutur stendur á: `obj.tiles` ef til (hlið), annars tile miðjunnar
    og tile-in hálfu tile til hliðar (hlutur á mörkum tveggja tiles, t.d. húð bola)."""
    out = {tuple(t) for t in getattr(obj, "tiles", ()) or ()}
    pos = getattr(obj, "pos", None)
    if pos is not None:
        x, y = pos[0], pos[1]
        for dx, dy in ((0, 0), (-_HALF, 0), (_HALF, 0), (0, -_HALF), (0, _HALF)):
            out.add(tuple(floor.tile_at((x + dx, y + dy))))
    return out


def occupied_tiles(world):
    """P28 · tiles sem hlutir standa á þegar bardaginn hefst: allt lifandi í
    world.props (tunnur, atburðir, fundir, húð bola, hlið ...) og verur utan bylgna
    (í world.enemies og world.spawn_queue, ekki í world.director.enemies)."""
    floor = world.floor
    out = set()
    for p in getattr(world, "props", ()) or ():
        if getattr(p, "alive", True):
            out |= footprint(floor, p)
    director = getattr(world, "director", None)
    wave = {id(e) for e in getattr(director, "enemies", ()) or ()}
    for e in list(getattr(world, "enemies", ()) or ()) + list(getattr(world, "spawn_queue", ()) or ()):
        if id(e) in wave or not getattr(e, "alive", True) or getattr(e, "dead", False):
            continue
        out.add(tuple(floor.tile_at(e.pos)))
    return out


def crater_tiles(world, room, rng, spec=None, avoid=None):
    """4–6 gígar á venjulegum gólf-tile-um herbergisins, ekki við dyr né eldstæði, og
    hvorki á né við (1 tile) hluti og verur utan bylgna (`avoid`; sjálfgefið
    occupied_tiles(world)). Fyrst er krafist að allir átta nágrannar séu opnir og
    spacing_tiles á milli; í litlum herbergjum er slakað á (nágrannar, svo
    spacing_min_tiles) þar til lágmarkið næst, en aldrei á fjarlægð frá hlutum.
    Endurtakanlegt eftir rng."""
    spec = MOODS["glodagos"] if spec is None else spec
    floor = world.floor
    lo, hi = (int(v) for v in spec["craters"])
    n = rng.randint(lo, hi)
    door_tiles = [t for door in room.doors for t in door]
    dc = int(spec["door_clear_tiles"])
    bc = int(spec["brazier_clear_tiles"])
    avoid = occupied_tiles(world) if avoid is None else {tuple(t) for t in avoid}

    def base_ok(tx, ty):
        if floor.tiles[ty][tx] != T_FLOOR or floor.is_wall(tx, ty):
            return False
        if any(max(abs(tx - x), abs(ty - y)) <= dc for x, y in door_tiles):
            return False
        if any(max(abs(tx - x), abs(ty - y)) <= bc for x, y in room.braziers):
            return False
        return True

    def free(tx, ty):
        return not any((tx + dx, ty + dy) in avoid for dy in (-1, 0, 1) for dx in (-1, 0, 1))

    def open_around(tx, ty):
        return not any(floor.is_wall(tx + dx, ty + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1))

    cands = [t for t in room.interior_tiles() if base_ok(*t)]
    rng.shuffle(cands)
    # P28: síað EFTIR uppstokkun, svo herbergi án hluta fá sömu gíga og áður
    cands = [t for t in cands if free(*t)]
    roomy = [t for t in cands if open_around(*t)]
    sp, sp_min = int(spec["spacing_tiles"]), int(spec["spacing_min_tiles"])
    best = []
    for pool, gap in ((roomy, sp), (cands, sp), (cands, sp_min)):
        out = []
        for t in pool:
            if all(max(abs(t[0] - o[0]), abs(t[1] - o[1])) >= gap for o in out):
                out.append(t)
                if len(out) >= n:
                    break
        if len(out) > len(best):
            best = out
        if len(best) >= lo:
            break                       # nóg: betra bil frekar en fleiri gígar
    return best


class Glodagos(Mood):
    mood_id = "glodagos"

    def start(self):
        super().start()
        self.craters = [Crater(t, self.rng.randrange(1 << 30))
                        for t in crater_tiles(self.world, self.room, self.rng, self.spec)]
        self.next_ms = float(MOODS["safe_ms"])
        self.last = None
        self.eruptions = 0

    def stop(self):
        super().stop()
        for c in getattr(self, "craters", ()):
            c.erupting = None

    def _step(self, dt):
        spec = self.spec
        step_ms = dt * 1000.0
        for c in self.craters:
            if c.glow_ms > 0:
                c.glow_ms = max(0.0, c.glow_ms - step_ms)
        h = self.hazard
        if h is not None:
            crater = h.crater
            if h.phase == "active":
                if not h.blown:
                    h.blown = True
                    self.events.append(("erupt", Vector2(h.center)))
                crater.glow_ms = float(spec["glow_ms"])
                self.hit_enemies(h, spec["enemy_damage"])
            elif h.phase == "done":
                crater.erupting = None
                crater.glow_ms = float(spec["glow_ms"])
                self.hazard = None
        if self.t + _EPS >= self.next_ms and not self.hazard_live() and self.craters:
            self.erupt(self.pick_crater())
            self.next_ms = self.t + interval(self.rng, spec)

    def pick_crater(self):
        """Gígur sem gaus ekki síðast (til skiptis)."""
        choices = [c for c in self.craters if c is not self.last] or self.craters
        return choices[self.rng.randrange(len(choices))]

    def erupt(self, crater):
        self.last = crater
        self.eruptions += 1
        a = self.add_hazard(crater.pos, self.spec, crater=crater, blown=False)
        crater.erupting = a
        self.events.append(("rumble", Vector2(crater.pos)))
        return a


MOOD_CLASSES = {"hrun": Hrun, "skafrenningur": Skafrenningur, "glodagos": Glodagos}
