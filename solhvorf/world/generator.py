"""FloorGenerator: býr til hæð úr seed (kafli 13, reikniritið í átta skrefum).

Hreint rökfræðifall: ekkert pygame.display og engin teikning. Allt handahóf
kemur úr einu `random.Random(seed)` á hverja tilraun, svo sama seed gefur
alltaf sömu hæð.
"""

import random
from collections import deque

from ..config import BIOMES, WORLD
from ..core.rng import mix_seed
from .biome import BIOME_ORDER
from .floor import Floor, T_BONES, T_CRACK, T_DOOR, T_FLOOR, T_ICE, T_WALL
from .room import Room

# Kafli 13, skref 1: Boss-reitur og hliðarreitur eru 32 × 24 hvor.
BOSS_CELL = (32, 24)
# Kafli 13: bein í biome 3 eru aðeins skraut; líkur á hvert gólf-tile.
BONES_ONE_IN = 30
# Hámark tilrauna til að finna stað fyrir eina súlu / tunnu.
PLACE_TRIES = 60
# Lágmarks sameiginleg brún tveggja reita svo þeir teljist aðliggjandi.
MIN_SHARED_EDGE = 6
# Fjöldi aukatenginga umfram spanning tree.
EXTRA_LINKS = (1, 2)
# Eldstæði: tiles inn frá veggjum herbergis (Boss-salur: 4).
BRAZIER_INSET = 1
BOSS_BRAZIER_INSET = 4
# Súlur: lágmarksfjarlægð frá veggjum og bil milli súlna, í tiles.
PILLAR_SIZE = 2
PILLAR_WALL_GAP = 2
PILLAR_GAP = 1

SPECIAL_ORDER = ("elite", "chest", "rune", "merchant")


class _Reject(Exception):
    """Tilraun mistókst; næsta seed er reynt."""


class FloorGenerator:
    def generate(self, run_seed, biome):
        biome = int(biome)
        base = mix_seed(run_seed, biome)
        fallback_base = mix_seed(WORLD["fallback_seed"], biome)
        on_fallback = base == fallback_base
        attempts = 0
        n = 0
        self.used_fallback = False
        while True:
            seed = base + n
            attempts += 1
            try:
                floor = self._attempt(seed, biome)
            except _Reject:
                n += 1
                if not on_fallback and n >= WORLD["max_tries"]:
                    # Kafli 13, skref 7: eftir max_tries er fallback_seed notað.
                    base, n, on_fallback = fallback_base, 0, True
                    self.used_fallback = True
                continue
            floor.seed = seed
            floor.attempts = attempts
            return floor

    # ── Ein tilraun ───────────────────────────────
    def _attempt(self, seed, biome):
        rng = random.Random(seed)
        fw, fh = WORLD["floor_w"], WORLD["floor_h"]

        cells, boss_i = self._cells(rng, fw, fh)
        rooms = self._rooms(rng, cells, boss_i)
        self._mirror(rng, rooms, fw, fh)

        edges = self._adjacency(rooms)
        links, corridors = self._links(rng, edges, rooms, boss_i)
        for a, b in links:
            rooms[a].connections.append(b)
            rooms[b].connections.append(a)
        start_i = self._assign_types(rooms, boss_i)

        floor = Floor(fw, fh)
        floor.biome = biome
        floor.rooms = rooms
        floor.connections = [tuple(sorted(l)) for l in links]
        floor.start_room = rooms[start_i]
        floor.boss_room = rooms[boss_i]

        self._dig(floor, corridors)
        self._doors(floor)
        self._pillars(rng, floor)
        self._check_connected(floor)
        self._braziers(rng, floor)
        self._barrels(rng, floor)
        self._biome_tiles(rng, floor, biome)
        return floor

    # ── Skref 1: reitir ───────────────────────────
    @staticmethod
    def _split_axes(cell):
        """Ásar ("x" = lóðrétt skurðlína) sem má kljúfa reitinn eftir án þess
        að hluti verði minni en leaf_min. Lengri hliðin gengur fyrir; ef ekki
        er hægt að kljúfa þvert á hana er hinn ásinn notaður (ákvörðun
        aðallotu, M2-1). Ef hliðar eru jafnar eru báðir ásar í boði."""
        _, _, w, h = cell
        min_w, min_h = WORLD["leaf_min"]
        can_x = w >= 2 * min_w and h >= min_h
        can_y = h >= 2 * min_h and w >= min_w
        if w == h:
            return [a for a, ok in (("x", can_x), ("y", can_y)) if ok]
        longer, other = (("x", can_x), ("y", can_y)) if w > h else (("y", can_y), ("x", can_x))
        if longer[1]:
            return [longer[0]]
        if other[1]:
            return [other[0]]
        return []

    @classmethod
    def _can_split(cls, cell):
        return bool(cls._split_axes(cell))

    @classmethod
    def _split(cls, rng, cell):
        """Klýfur reit þvert á lengri hlið; enginn hluti minni en leaf_min."""
        axes = cls._split_axes(cell)
        if not axes:
            raise _Reject
        axis = axes[0] if len(axes) == 1 else rng.choice(axes)
        x, y, w, h = cell
        min_w, min_h = WORLD["leaf_min"]
        if axis == "x":
            c = rng.randint(min_w, w - min_w)
            return (x, y, c, h), (x + c, y, w - c, h)
        c = rng.randint(min_h, h - min_h)
        return (x, y, w, c), (x, y + c, w, h - c)

    def _cells(self, rng, fw, fh):
        bw, bh = BOSS_CELL
        rest_w = fw - bw
        boss = (rest_w, 0, bw, bh)
        side = (rest_w, bh, bw, fh - bh)
        side_a, side_b = self._split(rng, side)

        leaves = [(0, 0, rest_w, fh)]
        target = WORLD["rooms"] - 3
        while len(leaves) < target:
            # Stærsti reitur sem hægt er að kljúfa (ákvörðun aðallotu, M2-1).
            splittable = [i for i in range(len(leaves)) if self._can_split(leaves[i])]
            if not splittable:
                raise _Reject
            best = max(splittable,
                       key=lambda i: (leaves[i][2] * leaves[i][3], -i))
            a, b = self._split(rng, leaves[best])
            leaves[best:best + 1] = [a, b]
        return [boss, side_a, side_b] + leaves, 0

    # ── Skref 2: herbergi ─────────────────────────
    @staticmethod
    def _rooms(rng, cells, boss_i):
        (min_w, min_h), (max_w, max_h) = WORLD["room_min"], WORLD["room_max"]
        rooms = []
        for i, cell in enumerate(cells):
            cx, cy, cw, ch = cell
            if i == boss_i:
                w, h = WORLD["hall"]
            else:
                w = rng.randint(min_w, min(max_w, cw - 2))
                h = rng.randint(min_h, min(max_h, ch - 2))
            if w > cw - 2 or h > ch - 2:
                raise _Reject
            x = rng.randint(cx + 1, cx + cw - 1 - w)
            y = rng.randint(cy + 1, cy + ch - 1 - h)
            rooms.append(Room(i, x, y, w, h, cell))
        return rooms

    @staticmethod
    def _mirror(rng, rooms, fw, fh):
        flip_x = rng.random() < 0.5
        flip_y = rng.random() < 0.5
        for r in rooms:
            cx, cy, cw, ch = r.cell
            if flip_x:
                r.x = fw - r.x - r.w
                cx = fw - cx - cw
            if flip_y:
                r.y = fh - r.y - r.h
                cy = fh - cy - ch
            r.cell = (cx, cy, cw, ch)

    # ── Skref 3: aðliggjandi reitir ───────────────
    @staticmethod
    def _adjacency(rooms):
        edges = []
        for i in range(len(rooms)):
            ax, ay, aw, ah = rooms[i].cell
            for j in range(i + 1, len(rooms)):
                bx, by, bw, bh = rooms[j].cell
                shared = 0
                if ax + aw == bx or bx + bw == ax:
                    shared = min(ay + ah, by + bh) - max(ay, by)
                elif ay + ah == by or by + bh == ay:
                    shared = min(ax + aw, bx + bw) - max(ax, bx)
                if shared >= MIN_SHARED_EDGE:
                    edges.append((i, j))
        return edges

    # ── Skref 3–5: tengingar, gangar og dyr ───────
    # Hver tenging fær L-laga gang sem er skipulagður um leið og tengingin
    # er valin. Báðar L-stefnur eru reyndar (röð valin af handahófi); stefna
    # er gild ef gangurinn snertir hvorki veggjahring né innra gólf annarra
    # herbergja og sker veggjahring beggja enda í nákvæmlega einum hópi af
    # door_w tiles, sem myndar líka hópa af nákvæmlega door_w með dyrum sem
    # fyrir eru. Tenging í spanning tree sem á engan gildan gang er ekki
    # notuð (Kruskal heldur áfram með næstu brún); ef tréð klárast ekki er
    # tilrauninni hafnað.
    @staticmethod
    def _corridor_tiles(a, b, horizontal_first):
        cw = WORLD["corridor_w"]
        ax, ay = a.center_tile()
        bx, by = b.center_tile()
        x0, x1 = min(ax, bx), max(ax, bx)
        y0, y1 = min(ay, by), max(ay, by)
        if horizontal_first:
            # lárétt (í línu a), svo lóðrétt (í dálki b)
            rects = ((x0, ay, x1 - x0 + cw, cw), (bx, y0, cw, y1 - y0 + cw))
        else:
            # lóðrétt (í dálki a), svo lárétt (í línu b)
            rects = ((ax, y0, cw, y1 - y0 + cw), (x0, by, x1 - x0 + cw, cw))
        tiles = set()
        for rx, ry, rw, rh in rects:
            for ty in range(ry, ry + rh):
                for tx in range(rx, rx + rw):
                    tiles.add((tx, ty))
        return tiles

    @staticmethod
    def _groups(tiles):
        """Samliggjandi hópar (4-nágrannar) tile-mengis, sem listi af listum."""
        left = set(tiles)
        groups = []
        while left:
            first = min(left)
            left.discard(first)
            group = [first]
            stack = [first]
            while stack:
                tx, ty = stack.pop()
                for n in ((tx + 1, ty), (tx - 1, ty), (tx, ty + 1), (tx, ty - 1)):
                    if n in left:
                        left.discard(n)
                        group.append(n)
                        stack.append(n)
            groups.append(sorted(group))
        return groups

    def _plan(self, rng, rooms, a, b, owner, rings, open_ring):
        """Gildur gangur milli a og b, eða None."""
        door_w = WORLD["door_w"]
        first = rng.random() < 0.5
        for horizontal_first in (first, not first):
            tiles = self._corridor_tiles(rooms[a], rooms[b], horizontal_first)
            ok = True
            for t in tiles:
                o = owner.get(t)
                if o is not None and o != a and o != b:
                    ok = False
                    break
            if not ok:
                continue
            new = {}
            for r in (a, b):
                hit = tiles & rings[r]
                groups = self._groups(hit)
                if len(groups) != 1 or len(groups[0]) != door_w:
                    ok = False
                    break
                if any(len(g) != door_w for g in self._groups(open_ring[r] | hit)):
                    ok = False
                    break
                new[r] = hit
            if ok:
                return tiles, new
        return None

    def _links(self, rng, edges, rooms, boss_i):
        count = len(rooms)
        rings = [set(self._ring(r)) for r in rooms]
        owner = {}
        for r in rooms:
            for t in rings[r.index]:
                owner[t] = r.index
            for t in r.interior_tiles():
                owner[t] = r.index
        open_ring = [set() for _ in rooms]

        order = list(edges)
        rng.shuffle(order)
        parent = list(range(count))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        links, corridors = [], []

        def accept(a, b, plan):
            tiles, new = plan
            for r, hit in new.items():
                open_ring[r] |= hit
            links.append((a, b))
            corridors.append(tiles)

        boss_linked = False
        for a, b in order:
            touches_boss = boss_i in (a, b)
            if touches_boss and boss_linked:
                continue
            ra, rb = find(a), find(b)
            if ra == rb:
                continue
            plan = self._plan(rng, rooms, a, b, owner, rings, open_ring)
            if plan is None:
                continue
            parent[ra] = rb
            accept(a, b, plan)
            if touches_boss:
                boss_linked = True
        if len(links) != count - 1:
            raise _Reject

        tree_set = set(links)
        extra_pool = [e for e in order if e not in tree_set and boss_i not in e]
        wanted = rng.randint(*EXTRA_LINKS)
        extras = 0
        for a, b in extra_pool:
            if extras >= wanted:
                break
            plan = self._plan(rng, rooms, a, b, owner, rings, open_ring)
            if plan is not None:
                accept(a, b, plan)
                extras += 1
        if extras == 0:
            raise _Reject              # hringleið verður að vera til
        return links, corridors

    # ── Skref 6 (og graf-hluti skrefs 7): tegundir ──
    @staticmethod
    def _graph_dist(rooms, src, removed=None):
        dist = [-1] * len(rooms)
        dist[src] = 0
        q = deque([src])
        while q:
            i = q.popleft()
            for j in rooms[i].connections:
                if j != removed and dist[j] < 0:
                    dist[j] = dist[i] + 1
                    q.append(j)
        return dist

    def _is_cut_vertex(self, rooms, i):
        src = 0 if i != 0 else 1
        dist = self._graph_dist(rooms, src, removed=i)
        return any(d < 0 for j, d in enumerate(dist) if j != i)

    def _assign_types(self, rooms, boss_i):
        from_boss = self._graph_dist(rooms, boss_i)
        start_i = max((i for i in range(len(rooms)) if i != boss_i),
                      key=lambda i: (from_boss[i], -i))
        if from_boss[start_i] < WORLD["min_start_boss_rooms"]:
            raise _Reject
        from_start = self._graph_dist(rooms, start_i)
        # Sérherbergi: botnlangar fyrst (fjærstu frá byrjun fyrst), svo önnur
        # herbergi fjærst byrjun fyrst. Elite verður að vera valfrjálst, svo
        # það fær fyrsta herbergið sem er ekki skurðpunktur (ákvarðanir
        # aðallotu, M2-1).
        order = [i for i in range(len(rooms)) if i not in (boss_i, start_i)]
        order.sort(key=lambda i: (len(rooms[i].connections) != 1, -from_start[i], i))
        elite_i = next((i for i in order if not self._is_cut_vertex(rooms, i)), None)
        if elite_i is None:
            raise _Reject
        order.remove(elite_i)
        for r in rooms:
            r.type = "combat"
        rooms[boss_i].type = "boss"
        rooms[start_i].type = "start"
        rooms[elite_i].type = SPECIAL_ORDER[0]
        for room_type, i in zip(SPECIAL_ORDER[1:], order):
            rooms[i].type = room_type
        if sum(1 for r in rooms if r.type == "combat") != len(rooms) - 2 - len(SPECIAL_ORDER):
            raise _Reject
        return start_i

    @staticmethod
    def _dig(floor, corridors):
        for r in floor.rooms:
            floor.fill_rect(r.x, r.y, r.w, r.h, T_FLOOR)
        tiles = floor.tiles
        for corridor in corridors:
            for tx, ty in corridor:
                tiles[ty][tx] = T_FLOOR

    @staticmethod
    def _ring(room):
        x0, y0, x1, y1 = room.x - 1, room.y - 1, room.x + room.w, room.y + room.h
        ring = []
        for tx in range(x0, x1 + 1):
            ring.append((tx, y0))
            ring.append((tx, y1))
        for ty in range(y0 + 1, y1):
            ring.append((x0, ty))
            ring.append((x1, ty))
        return ring

    def _doors(self, floor):
        """Lokaprófun dyra: hver hópur nákvæmlega door_w tiles; 1 til fjöldi
        tenginga dyra á herbergi (gangar mega deila dyrum); Boss-salur
        nákvæmlega einar."""
        door_w = WORLD["door_w"]
        tiles = floor.tiles
        for room in floor.rooms:
            open_ring = {(tx, ty) for tx, ty in self._ring(room)
                         if floor.in_bounds(tx, ty) and tiles[ty][tx] != T_WALL}
            groups = self._groups(open_ring)
            if any(len(g) != door_w for g in groups):
                raise _Reject
            if not 1 <= len(groups) <= len(room.connections):
                raise _Reject
            if room.type == "boss" and len(groups) != 1:
                raise _Reject
            groups.sort()
            room.doors = groups
        for room in floor.rooms:
            for door in room.doors:
                for tx, ty in door:
                    tiles[ty][tx] = T_DOOR

    # ── Skref 8: skraut ───────────────────────────
    @staticmethod
    def _pillars(rng, floor):
        lo, hi = WORLD["pillars"]
        for room in floor.rooms:
            if room.type != "combat":
                continue
            x_min = room.x + PILLAR_WALL_GAP
            x_max = room.x + room.w - PILLAR_WALL_GAP - PILLAR_SIZE
            y_min = room.y + PILLAR_WALL_GAP
            y_max = room.y + room.h - PILLAR_WALL_GAP - PILLAR_SIZE
            if x_max < x_min or y_max < y_min:
                raise _Reject
            wanted = rng.randint(lo, hi)
            sep = PILLAR_SIZE + PILLAR_GAP
            placed = []
            for _ in range(wanted * PLACE_TRIES):
                if len(placed) >= wanted:
                    break
                px = rng.randint(x_min, x_max)
                py = rng.randint(y_min, y_max)
                if all(abs(px - qx) >= sep or abs(py - qy) >= sep for qx, qy in placed):
                    placed.append((px, py))
            if not placed:
                raise _Reject
            for px, py in placed:
                floor.fill_rect(px, py, PILLAR_SIZE, PILLAR_SIZE, T_WALL)
            room.pillars = placed

    @staticmethod
    def _check_connected(floor):
        tiles = floor.tiles
        w, h = floor.w, floor.h
        total = sum(1 for row in tiles for t in row if t != T_WALL)
        sx, sy = floor.start_room.center_tile()
        if tiles[sy][sx] == T_WALL:
            raise _Reject
        seen = {(sx, sy)}
        stack = [(sx, sy)]
        while stack:
            tx, ty = stack.pop()
            for nx, ny in ((tx + 1, ty), (tx - 1, ty), (tx, ty + 1), (tx, ty - 1)):
                if 0 <= nx < w and 0 <= ny < h and tiles[ny][nx] != T_WALL \
                        and (nx, ny) not in seen:
                    seen.add((nx, ny))
                    stack.append((nx, ny))
        if len(seen) != total:
            raise _Reject

    @staticmethod
    def _braziers(rng, floor):
        counts = WORLD["brazier_count"]
        for room in floor.rooms:
            d = BOSS_BRAZIER_INSET if room.type == "boss" else BRAZIER_INSET
            x0, y0 = room.x + d, room.y + d
            x1, y1 = room.x + room.w - 1 - d, room.y + room.h - 1 - d
            corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]   # réttsælis
            first = rng.randrange(len(corners))
            n = counts[room.type]
            room.braziers = [corners[(first + k) % len(corners)] for k in range(n)]

    @staticmethod
    def _near_door(room, tx, ty):
        for door in room.doors:
            for dx, dy in door:
                if abs(dx - tx) <= 1 and abs(dy - ty) <= 1:
                    return True
        return False

    def _barrels(self, rng, floor):
        lo, hi = WORLD["barrels"]
        wanted = rng.randint(lo, hi)
        candidates = [r for r in floor.rooms if r.type != "boss"]
        barrels = []
        tiles = floor.tiles
        for _ in range(wanted * PLACE_TRIES):
            if len(barrels) >= wanted:
                break
            room = rng.choice(candidates)
            tx = rng.randint(room.x, room.x + room.w - 1)
            ty = rng.randint(room.y, room.y + room.h - 1)
            if tiles[ty][tx] != T_FLOOR or (tx, ty) in barrels:
                continue
            if (tx, ty) in room.braziers or (tx, ty) == room.center_tile():
                continue
            if self._near_door(room, tx, ty):
                continue
            barrels.append((tx, ty))
        if len(barrels) < wanted:
            raise _Reject
        floor.barrels = barrels

    @staticmethod
    def _biome_tiles(rng, floor, biome):
        biome_id = BIOME_ORDER[biome - 1] if 1 <= biome <= len(BIOME_ORDER) else None
        rules = BIOMES[biome_id] if biome_id else {}
        tiles = floor.tiles
        barrels = set(floor.barrels)
        if "crack_one_in" in rules:
            one_in = rules["crack_one_in"]
            for room in floor.rooms:
                if room.type == "start":
                    continue
                skip = set(room.braziers) | {room.center_tile()}
                for tx, ty in room.interior_tiles():
                    if tiles[ty][tx] != T_FLOOR or (tx, ty) in skip or (tx, ty) in barrels:
                        continue
                    if rng.randrange(one_in) == 0:
                        tiles[ty][tx] = T_CRACK
        elif "ice_block" in rules:
            bw, bh = rules["ice_block"]
            mod = rules["ice_mod"]
            for room in floor.rooms:
                for tx, ty in room.interior_tiles():
                    if tiles[ty][tx] == T_FLOOR and (tx // bw + ty // bh) % mod == 0:
                        tiles[ty][tx] = T_ICE
        elif biome_id == "hellir":
            for room in floor.rooms:
                for tx, ty in room.interior_tiles():
                    if tiles[ty][tx] == T_FLOOR and rng.randrange(BONES_ONE_IN) == 0:
                        tiles[ty][tx] = T_BONES
