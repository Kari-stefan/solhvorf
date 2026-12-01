"""Almennt val varabossa (v3 · V34; PLAN-V3.md, V34).

Varaboss er hver Boss í `config.BOSSES` með lykilinn `"alt_floor"` (hæðin sem hann getur
komið á; Djákninn 1, Lagarfljótsormurinn V35 2). Engin sameiginleg tafla.

`select(game, ctx, floor)` -> boss_id hæðarinnar `floor`:

1. `ctx.forced_boss = {hæð: id}` þvingar (próf, umsátur V06, `Sim(boss=...)`, debug).
2. Annars upprunalegi Bossinn (`Biome.boss` hæðarinnar), nema ÖLL þessi skilyrði gildi:
   (a) varabossinn er opinn (`gate_of(game).is_open("boss", id)`, V21),
   (b) `variety_on(game)` (vistunin á lokið run, V25),
   (c) upprunalegi Bossinn hefur `meta["bosses_defeated"][id] ≥ 1`.
   Þá: nýopnaður varaboss (`gate.fresh("boss")`) kemur örugglega; annars jafnar líkur
   með `random.Random(mix_seed(seed, hæð) ^ SALT)`, en sá eða þeir sem sjaldnast hafa
   verið sigraðir fá samtals FAVOR (65 %) og hinir afganginn (með tveimur kostum: 65 / 35).

Ný vistun og vistun þar sem upprunalegi Bossinn er ósigraður fá því ALLTAF hann. Valið
notar eigin slembiröð og snertir hvorki `run.rng` né slembiröð `FloorGenerator`. RunState
reiknar það einu sinni í `load_floor` og geymir í `ctx.floor_boss[hæð]`.

Flytur ekki inn pygame.
"""

import random

from ..config import BOSSES
from ..core.rng import mix_seed
from .variety import variety_on

SALT = 0xB055
FAVOR = 0.65                    # samanlagðar líkur þeirra sem sjaldnast hafa verið sigraðir
ALT_KEY = "alt_floor"
KIND = "boss"


def original(floor):
    """Upprunalegi Boss hæðarinnar (`Biome.boss`), eða None."""
    from .biome import BIOME_ORDER, Biome
    if not 1 <= int(floor) <= len(BIOME_ORDER):
        return None
    return Biome.get(int(floor)).boss


def alternates(floor):
    """Varabossar hæðarinnar í röð config.BOSSES."""
    return [bid for bid, cfg in BOSSES.items() if cfg.get(ALT_KEY) == int(floor)]


def _defeated(game):
    data = getattr(game, "save_data", None)
    meta = data.get("meta") if isinstance(data, dict) else None
    table = meta.get("bosses_defeated") if isinstance(meta, dict) else None
    return table if isinstance(table, dict) else {}


def _count(table, bid):
    try:
        return int(table.get(bid, 0) or 0)
    except (TypeError, ValueError):
        return 0


def forced(ctx, floor):
    """Þvingaður Boss hæðarinnar úr `ctx.forced_boss`, eða None."""
    table = getattr(ctx, "forced_boss", None)
    if isinstance(table, dict):
        return table.get(int(floor))
    return None


def options(game, floor):
    """(upprunalegi, [opnir varabossar sem koma til greina]) eftir skilyrðum (a)–(c)."""
    base = original(floor)
    alts = alternates(floor)
    if base is None or not alts or not variety_on(game):
        return base, []
    defeated = _defeated(game)
    if _count(defeated, base) < 1:
        return base, []
    from ..meta.unlocks import gate_of
    gate = gate_of(game)
    return base, [a for a in alts if gate.is_open(KIND, a)]


def weights(game, candidates):
    """Vægi kostanna: jöfn ef allir hafa verið sigraðir jafn oft; annars fá þeir sem
    sjaldnast hafa verið sigraðir samtals FAVOR og hinir 1 − FAVOR."""
    defeated = _defeated(game)
    counts = [_count(defeated, b) for b in candidates]
    low = min(counts)
    n_low = sum(1 for c in counts if c == low)
    if n_low == len(candidates):
        return [1.0] * len(candidates)
    n_high = len(candidates) - n_low
    return [FAVOR / n_low if c == low else (1.0 - FAVOR) / n_high for c in counts]


def select(game, ctx, floor):
    """boss_id hæðarinnar (sjá docstring einingarinnar)."""
    floor = int(floor)
    pinned = forced(ctx, floor)
    if pinned is not None:
        return pinned
    base, alts = options(game, floor)
    if not alts:
        return base
    from ..meta.unlocks import gate_of
    for bid in gate_of(game).fresh(KIND):
        if bid in alts:
            return bid
    candidates = [base] + alts
    w = weights(game, candidates)
    rng = random.Random(mix_seed(int(getattr(ctx, "seed", 0)), floor) ^ SALT)
    r = rng.random() * sum(w)
    for bid, wi in zip(candidates, w):
        r -= wi
        if r < 0:
            return bid
    return candidates[-1]


__all__ = ["ALT_KEY", "FAVOR", "SALT", "alternates", "forced", "options", "original",
           "select", "weights"]
