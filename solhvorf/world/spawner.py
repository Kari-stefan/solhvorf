"""WaveDirector: fyllir bardagaherbergi eftir threat budget (kafli 5, mynd 3; kafli 11,
„Hvernig herbergi eru fyllt“).

Hrein rökfræði sem talar aðeins við heimsviðmótið: `world.player` (með `pos`),
`world.floor` og `world.spawn_enemy(enemy_id, pos, elite=False)`. Flytur
ekki inn úr states/, ui/, render/ né entities/.

1. `plan_purchases` kaupir óvini úr pool biome eftir vægi þar til ekkert kemst
   lengur fyrir (hámark per tegund talið í verum; Stúfur kemur í hópum).
2. Budget ≥ WAVES["split_at"] skiptist í tvær waves (WAVES["split"]).
3. Hver vera fær gólf-tile í herberginu minnst WAVES["min_spawn_dist"] frá
   Sunnu og birtist eftir WAVES["telegraph_ms"] viðvörun (`pending`).
4. Aldrei fleiri en WAVES["max_alive"] á lífi; næsta wave þegar
   ≤ WAVES["next_wave_alive"] lifa eða WAVES["next_wave_timeout_ms"] eru liðnar.

v3 · V21: krókar fyrir síðari pakka í `start` (gildi óbreytt án viðbótar):
`pool = addons.modify_stat("fight_pool", dict(pool))`, `budget =
addons.modify_stat("fight_budget", budget)` (aðeins án Elite) og `self.next_alive =
addons.modify_stat("next_wave_alive", WAVES["next_wave_alive"])` (lesið í `update`).
Læstar verur (meta/unlocks.py) detta úr pool eftir krókana og á undan `self.pool`
(invariant I10 ber saman við pool eftir króka). Nýopnuð vera (tilkynnt í lok síðasta runs)
er fyrsta kaup fyrstu bylgju fyrsta bardaga hverrar hæðar.
"""

from pygame.math import Vector2

from ..config import ENEMIES, TILE, WAVES

_TIMER_EPS_MS = 1e-6


def enemy_radius(enemy_id):
    """Radíus veru (config.ENEMIES; afbrigði Elite eftir grunnveru sinni), 0 ef óþekkt."""
    cfg = ENEMIES.get(enemy_id)
    if cfg is None:
        from .. import config
        base = (getattr(config, "ELITE_VARIANTS", None) or {}).get(enemy_id, {}).get("base")
        cfg = ENEMIES.get(base) or {}
    return float(cfg.get("radius", 0) or 0)


def _fitting_tiles(floor, tiles, radius):
    """── v3-b6 ── tiles þar sem vera með `radius` situr ekki föst: fyrir radíus > TILE / 2
    ekki tile með vegg á báðum andstæðum hliðum (lárétt eða lóðrétt)."""
    if radius <= TILE / 2.0 or floor is None:
        return list(tiles)
    wall = floor.is_wall
    return [(tx, ty) for tx, ty in tiles
            if not (wall(tx - 1, ty) and wall(tx + 1, ty))
            and not (wall(tx, ty - 1) and wall(tx, ty + 1))]


def threat_of(enemy_id):
    return int(ENEMIES[enemy_id].get("threat", 0) or 0)


def group_of(enemy_id):
    """Fjöldi vera fyrir eitt kaup (Stúfur: 3)."""
    return int(ENEMIES[enemy_id].get("group", 1) or 1)


def available(budget, pool, caps, counts):
    """Tegundir úr pool (í röð pools) sem komast fyrir: threat ≤ budget og hámark ekki náð."""
    out = []
    for enemy_id, weight in pool.items():
        if weight <= 0 or threat_of(enemy_id) > budget:
            continue
        cap = caps.get(enemy_id)
        if cap is not None and counts.get(enemy_id, 0) + group_of(enemy_id) > cap:
            continue
        out.append((enemy_id, weight))
    return out


def plan_purchases(budget, pool, caps, rng, counts=None):
    """Kaupir óvini úr pool eftir vægi þar til ekkert kemst lengur fyrir.

    Skilar lista af enemy_id, einu per KAUP. `counts` (vera per tegund) er
    uppfært og heldur utan um hámarkið yfir allar waves herbergis.
    """
    counts = {} if counts is None else counts
    remaining = int(budget)
    out = []
    while True:
        options = available(remaining, pool, caps, counts)
        if not options:
            break
        total = sum(w for _, w in options)
        r = rng.random() * total
        choice = options[-1][0]
        for enemy_id, weight in options:
            r -= weight
            if r < 0:
                choice = enemy_id
                break
        remaining -= threat_of(choice)
        counts[choice] = counts.get(choice, 0) + group_of(choice)
        out.append(choice)
    return out


def split_budget(budget):
    """Budget ≥ split_at: [round(budget × split[0]), afgangurinn]; annars [budget]."""
    budget = int(budget)
    if budget >= WAVES["split_at"]:
        first = int(round(budget * WAVES["split"][0]))
        return [first, budget - first]
    return [budget]


def expand(purchases):
    """Kaup → verur (Stúfur gefur `group` verur fyrir eitt kaup)."""
    out = []
    for enemy_id in purchases:
        out.extend([enemy_id] * group_of(enemy_id))
    return out


def plan_waves(budget, pool, caps, rng):
    """Waves herbergis: listi af listum af enemy_id, einu per veru."""
    counts = {}
    return [expand(plan_purchases(b, pool, caps, rng, counts)) for b in split_budget(budget)]


def _gate(world):
    from ..meta.unlocks import gate_of     # V21 (letilega)
    return gate_of(world)


def fresh_first(waves, enemy_id):
    """V21: `enemy_id` er fyrsta kaup fyrstu bylgju. Sé veran þegar í fyrstu bylgju er
    hópurinn hennar færður fremst; sé hún í síðari bylgju er einn hópur færður fremst í
    þá fyrstu; annars kemur hún í stað fyrsta kaups fyrstu bylgju (hámark tegundar
    helst). Nýr listi."""
    waves = [list(w) for w in waves]
    group = [enemy_id] * group_of(enemy_id)
    if not waves:
        return [group]
    first = waves[0]
    holder = next((w for w in waves if enemy_id in w), None)
    if holder is not None:
        i = holder.index(enemy_id)
        del holder[i:i + len(group)]
    elif first:
        del first[:group_of(first[0])]
    first[:0] = group
    return [w for i, w in enumerate(waves) if w or i == 0]


class WaveDirector:
    def __init__(self, world):
        self.world = world
        self.active = False
        self.cleared = False
        self.room = None
        self.budget = 0
        self.wave_budgets = []
        self.waves = []
        self.pending = []            # [enemy_id, pos (Vector2), ms eftir, elite]
        self.enemies = []
        self.rng = None
        self.elite_id = None
        self.pool = {}               # v3 · V06: pool bardagans (eftir krókum; invariant I10)
        self.next_alive = WAVES["next_wave_alive"]   # V21: eftir krókinn next_wave_alive
        self._fresh_floor = None     # V21: hæðin þar sem fyrsti bardaginn er hafinn
        self._tiles = []             # gólf-tiles herbergisins (tx, ty)
        self._since_wave_ms = 0.0    # tími síðan síðasta wave var öll komin

    # ── Líftími ───────────────────────────────────
    def reset(self):
        self.active = False
        self.cleared = False
        self.room = None
        self.waves = []
        self.pending = []
        self.enemies = []
        self.pool = {}               # v3 · V06
        self._tiles = []
        self._since_wave_ms = 0.0

    def start(self, room, budget, rng, elite_id=None, pool=None, caps=None):
        """Byrjar bardaga í `room`; fyrsta wave (og Elite) fer strax í `pending`.

        `pool` er sjálfgefið pool biome hæðarinnar (`floor.biome`, 1 ef óþekkt)."""
        self.reset()
        floor = self.world.floor
        if pool is None:
            biome = getattr(floor, "biome", 0) or 1
            pool = WAVES["pools"][biome]
        caps = WAVES["caps"] if caps is None else caps
        # ── V21: krókar síðari pakka og hlið á verum ──
        addons = getattr(self.world, "addons", None)
        self.next_alive = WAVES["next_wave_alive"]
        if addons is not None and hasattr(addons, "modify_stat"):
            pool = addons.modify_stat("fight_pool", dict(pool))
            if elite_id is None:
                budget = addons.modify_stat("fight_budget", budget)
            self.next_alive = addons.modify_stat("next_wave_alive", self.next_alive)
        gate = _gate(self.world)
        fresh = ()
        if not gate.open_all:
            pool = {e: w for e, w in pool.items() if gate.is_open("enemy", e)}
            if floor is not self._fresh_floor:
                self._fresh_floor = floor            # fyrsti bardagi hæðarinnar
                fresh = tuple(e for e in gate.fresh("enemy") if pool.get(e, 0) > 0)
        self.room = room
        self.budget = int(budget)
        self.rng = rng
        self.elite_id = elite_id
        self.wave_budgets = split_budget(budget)
        self.pool = dict(pool)       # v3 · V06: raunverulegt pool bardagans (I10 les það)
        self.waves = plan_waves(budget, pool, caps, rng)
        if fresh:
            self.waves = fresh_first(self.waves, fresh[0])
        self._tiles = [(tx, ty) for tx, ty in room.interior_tiles()
                       if floor.is_floor_tile(tx, ty) and not floor.is_wall(tx, ty)]
        self.active = True
        first = self.waves.pop(0) if self.waves else []
        self._launch(first, elite_id)

    # ── Staða ─────────────────────────────────────
    @staticmethod
    def _is_alive(enemy):
        return getattr(enemy, "alive", False) and not getattr(enemy, "dead", False)

    def alive_count(self):
        return sum(1 for e in self.enemies if self._is_alive(e))

    # ── Spawn ─────────────────────────────────────
    def choose_spawn(self, enemy_id=None):
        """Gólf-tile í herberginu minnst min_spawn_dist frá Sunnu (miðja tile í px).

        Tile sem önnur vera bíður á eru notuð síðast. Ef ekkert tile er nógu
        langt frá: það tile sem er fjærst Sunnu.

        v3-b6: í herbergi með sniðmáti (V32, `room.template`) fær vera sem er breiðari en
        tile (radíus > TILE / 2) aldrei tile í eins tile breiðri rás (veggur báðum megin,
        t.d. milli súlu Súlnaganga og veggjar): þar kemst hún hvorki fram né aftur. Án
        sniðmáts er valið óbreytt."""
        tiles = self._tiles
        if not tiles:
            return Vector2(self.room.center_px())
        if enemy_id is not None and getattr(self.room, "template", None) is not None:
            fit = _fitting_tiles(self.world.floor, tiles, enemy_radius(enemy_id))
            if fit:
                tiles = fit
        player = getattr(self.world, "player", None)
        ppos = Vector2(player.pos) if player is not None else Vector2(self.room.center_px())
        min_d2 = WAVES["min_spawn_dist"] ** 2
        used = {(int(p[1].x // TILE), int(p[1].y // TILE)) for p in self.pending}

        def center(t):
            return Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)

        far = [t for t in tiles if (center(t) - ppos).length_squared() >= min_d2]
        if far:
            free = [t for t in far if t not in used]
            tile = self.rng.choice(free or far)
        else:
            tile = max(tiles, key=lambda t: (center(t) - ppos).length_squared())
        return center(tile)

    def _launch(self, wave, elite_id=None):
        ms = float(WAVES["telegraph_ms"])
        if elite_id is not None:
            self.pending.append([elite_id, self.choose_spawn(elite_id), ms, True])
        for enemy_id in wave:
            self.pending.append([enemy_id, self.choose_spawn(enemy_id), ms, False])
        self._since_wave_ms = 0.0

    # ── Uppfærsla ─────────────────────────────────
    def update(self, dt):
        if not self.active:
            return
        ms = dt * 1000.0
        alive = self.alive_count()
        if self.pending:
            still = []
            for entry in self.pending:
                entry[2] -= ms
                if entry[2] <= _TIMER_EPS_MS and alive < WAVES["max_alive"]:
                    enemy = self.world.spawn_enemy(entry[0], Vector2(entry[1]), elite=entry[3])
                    if enemy is not None:
                        self.enemies.append(enemy)
                        alive += 1
                else:
                    still.append(entry)
            self.pending = still
            return                   # (ef wave er öll komin byrjar tíminn í næsta skrefi)
        if self.waves:
            self._since_wave_ms += ms
            timeout = WAVES["next_wave_timeout_ms"] - _TIMER_EPS_MS
            if alive <= self.next_alive or self._since_wave_ms >= timeout:
                self._launch(self.waves.pop(0))
            return
        if alive == 0:
            self.active = False
            self.cleared = True
