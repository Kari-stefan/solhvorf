"""Galdrastafir (áfangi 2 · P20): gögn og rökfræði.

Nýr flokkur safnanlegra áhrifa (ekki rúnir): sex íslenskir galdrastafir úr
galdrabókum (Rauðskinnu o.fl.). Hver stafur hefur EINA reglu og gildir út runið.
Þeir fást af Rauðskinnublöðum: blað liggur eftir þegar Elite hæðarinnar deyr (og
þar sem aðrir pakkar kalla á `StavesAddon.drop_page`). E opnar valskjá með tveimur
stöfum sem Sunna á ekki (einum ef aðeins einn er eftir).

Allt hér er hreint (engin pygame-teikning, enginn RunState): hvaða stafir eru í
boði (`offer`), hvernig stat-áhrifin leggjast á (`apply_stat`), stysta leið að
Boss-salnum (`boss_path`), næsti lausi gólfreitur (`free_tile_near`) og textar
(`effect_text`, `banner_text`). Viðbótin `addons/staves.py` beitir þessu á runið
og `states/stave_choice.py` sýnir valskjáinn.

Slembiröð: stafir nota ALDREI `run.rng`. `stave_rng(seed, biome_index, counter)`
býr til eigin `random.Random` úr seed runsins, númeri hæðar og teljara blaðsins.

Gögnin eru í config.py, strings.py og sprites.py (kafli P20). Kóðinn les þau aðeins
í gegnum nöfnin STAVES, STAVE_GLYPHS, STAVE_TEXT og GRIDS.
"""

import random
from collections import deque

from ..config import STAVE_GLYPH_GRID, STAVE_GLYPHS, STAVES  # noqa: F401 (st.STAVE_GLYPHS …)
from ..core.rng import mix_seed
from ..sprites import EXTRA_SPRITES
from ..strings import STAVE_TEXT
from .floor import T_BONES, T_FLOOR, T_ICE

# ══ Gögn pakkans eru í config.py (STAVES, STAVE_GLYPH_GRID, STAVE_GLYPHS), strings.py
# (STAVE_TEXT, PROMPTS["stave_page"]) og sprites.py (kafli P20 í EXTRA_SPRITES).
# GRIDS er sýn á gridin þar.
GRIDS = {name: EXTRA_SPRITES[name] for name in ("gs_page_0", "gs_page_1", "gs_mark")}
STAVE_PROMPT_KEY = "stave_page"           # ábendingin er í strings.PROMPTS undir þessum lykli


# ══ Rökfræði ══════════════════════════════════════
STAVE_IDS = tuple(STAVES["order"])
PAGE_TILES = (T_FLOOR, T_ICE, T_BONES)      # blaðið liggur ekki á sprungu né í dyrum


def stave_rng(seed, biome_index, counter):
    """Eigin slembiröð stafa: Random(mix_seed(seed, hæð) ^ seed_salt ^ teljari)."""
    return random.Random(mix_seed(seed, biome_index) ^ STAVES["seed_salt"]
                         ^ ((int(counter) + 1) * 0x9E3779B1 & 0xFFFFFFFF))


def remaining(owned, allowed=None):
    """Stafir sem Sunna á ekki, í fastri röð. V21: `allowed` (opnir stafir) eða None
    (allir)."""
    have = set(owned)
    if allowed is not None:
        allowed = set(allowed)
    return [s for s in STAVE_IDS if s not in have and (allowed is None or s in allowed)]


def offer(owned, seed, biome_index, counter, count=None, allowed=None, fresh=()):
    """Tilboð blaðs númer `counter` á hæð `biome_index`: mest `count` (STAVES["offer"])
    ólíkir stafir sem Sunna á ekki, dregnir með eigin slembiröð. Sama seed, hæð,
    teljari og eign gefa sama tilboð. Tómt ef hún á alla.

    V21: `allowed` takmarkar við opna stafi; `fresh` (nýopnaðir stafir) eru fremst í
    tilboðinu (sama fjöldi; dregið eins og áður og nýju stafirnir færðir fram)."""
    pool = remaining(owned, allowed)
    n = min(int(STAVES["offer"] if count is None else count), len(pool))
    if n <= 0:
        return []
    picks = stave_rng(seed, biome_index, counter).sample(pool, n)
    first = [s for s in fresh if s in pool]
    if not first:
        return picks
    first = list(dict.fromkeys(first))[:n]
    return first + [s for s in picks if s not in first][:n - len(first)]


def cfg(stave_id):
    return STAVES[stave_id]


def apply_stat(owned, name, value):
    """Stat-áhrif stafanna sem Sunna á (í fastri röð): mul margfaldar, add leggur við."""
    for sid in STAVE_IDS:
        if sid not in owned:
            continue
        c = STAVES[sid]
        if c.get("stat") != name:
            continue
        if "mul" in c:
            value = value * c["mul"]
        if "add" in c:
            value = value + c["add"]
    return value


def _fmt_num(x):
    x = round(float(x), 6)
    return str(int(x)) if x.is_integer() else f"{x:g}"


def text_values(stave_id):
    """Tölurnar sem textar stafsins sýna, reiknaðar úr STAVES (ekkert harðkóðað)."""
    c = STAVES[stave_id]
    out = {}
    if "mul" in c:
        out["pct"] = _fmt_num(abs(c["mul"] - 1.0) * 100)
    if "add" in c:
        out["pts"] = _fmt_num(abs(c["add"]) * 100)
    return out


def name(stave_id):
    return STAVE_TEXT[stave_id]["name"]


def origin_text(stave_id):
    return STAVE_TEXT[stave_id]["origin"]


def effect_text(stave_id):
    return STAVE_TEXT[stave_id]["effect"].format(**text_values(stave_id))


def banner_text(stave_id):
    return STAVE_TEXT[stave_id]["banner"].format(**text_values(stave_id))


# ── Draumstafur: stysta leið að Boss-salnum ───────
def boss_path(floor):
    """Herbergin á stystu leið (BFS um floor.connections, föst röð) frá byrjunarherbergi
    að Boss-salnum, að báðum meðtöldum. Tómt ef hæðin hefur ekki bæði."""
    start, boss = getattr(floor, "start_room", None), getattr(floor, "boss_room", None)
    if start is None or boss is None:
        return []
    by_index = {r.index: r for r in floor.rooms}
    adj = {r.index: set() for r in floor.rooms}
    for a, b in floor.connections:
        if a in adj and b in adj:
            adj[a].add(b)
            adj[b].add(a)
    for r in floor.rooms:
        for b in getattr(r, "connections", ()):
            if b in adj:
                adj[r.index].add(b)
                adj[b].add(r.index)
    prev = {start.index: None}
    queue = deque([start.index])
    while queue:
        cur = queue.popleft()
        if cur == boss.index:
            break
        for nxt in sorted(adj[cur]):
            if nxt not in prev:
                prev[nxt] = cur
                queue.append(nxt)
    if boss.index not in prev:
        return []
    path = []
    cur = boss.index
    while cur is not None:
        path.append(by_index[cur])
        cur = prev[cur]
    path.reverse()
    return path


# ── Blaðið: næsti lausi gólfreitur ────────────────
def free_tile_near(floor, tile, blocked=(), radius=None):
    """Næsti reitur við `tile` (innan radius, Chebyshev) sem er venjulegt gólf, svell
    eða bein, ekki lokaður (floor.is_wall) og ekki í `blocked`. Fjarlægð evklíðsk,
    jafntefli eftir (ty, tx). None ef enginn finnst."""
    radius = int(STAVES["page_search_tiles"] if radius is None else radius)
    tx0, ty0 = int(tile[0]), int(tile[1])
    blocked = set(blocked)
    best, best_key = None, None
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            tx, ty = tx0 + dx, ty0 + dy
            if not floor.in_bounds(tx, ty) or floor.tiles[ty][tx] not in PAGE_TILES:
                continue
            if floor.is_wall(tx, ty) or (tx, ty) in blocked:
                continue
            key = (dx * dx + dy * dy, ty, tx)
            if best_key is None or key < best_key:
                best, best_key = (tx, ty), key
    return best
