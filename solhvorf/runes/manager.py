"""RuneManager (kafli 10 og 20): tilboð eftir rarity, rúnir runsins og breyttar tölur.

v3 · V21: læstar rúnir (meta/unlocks.py) detta úr lausa listanum áður en dregið er
(sami fjöldi slembikalla). Nýopnuð rún (tilkynnt í lok síðasta runs) er í sæti 0 í
fyrsta tilboði runsins með ≥ 2 sætum (og næsta nýopnaða í því næsta). Án gáttar (hlutur
án game, --smoke) er tilboðið nákvæmlega eins og áður.

v3 · V23: `offer(count, rng, allowed=None, source=None)`, í þessari röð:
(1) hlið og forgangur V21; (2) RUNE_NEEDS: rún sem vopnið nýtir ekki (Týr og Íss án
melee-grunnárásar, `"arc" not in WEAPONS[wid]["lmb"]`) dettur úr lausa listanum;
(3) venjulegur dráttur eins og áður (bandrúnir, `rarity "band"`, eru ekki í
RARITY_WEIGHTS og dragast aldrei); (4) Gjöf: `count` + extra ef `source` er rúnasteinn eða
Boss; (5) bandrúnarsæti (aðeins steinn og Boss): eigi Sunna báða foreldra bandrúnar sem hún
á ekki, dregur EIGIN slembiröð `Random(mix_seed(seed, hæð) ^ salt ^ n)` (n: teljari
tilboða steina og Bossa í runinu) með líkunum BANDRUNES["slot_chance"] hvort ein þeirra
(jafnar líkur) komi í sæti 0 (sæti 1 ef sæti 0 er nýopnuð rún V21); fjöldinn helst (síðasta
venjulega rúnin víkur). Sé venjulega tilboðið tómt fyllir bandrún það alltaf. Án `world`
og án nýju reglnanna eru köllin á `rng` nákvæmlega eins og áður.
"""

import random

from .. import config
from ..config import RARITY_WEIGHTS, RUNES, WEAPONS
from ..core.rng import mix_seed
from .base import StatRune

FRESH_MIN_SLOTS = 2             # V21: nýopnuð rún fer aðeins í tilboð með ≥ 2 sætum
BAND = "band"                   # V23: sjaldgæfni bandrúna (ekki í RARITY_WEIGHTS)
BAND_SOURCES = ("rune_stone", "boss")   # V23: Gjöf og bandrúnarsæti
GJOF_ID = "gjof"
# V23: sjálfgildi ef efnispakkinn (content/packs/v23_runir.py) er ekki hlaðinn
_BANDRUNES_DEFAULT = {"slot_chance": 0.5, "salt": 0xBA4D}


def _gate(world):
    from ..meta.unlocks import gate_of     # letilega: runes flytur ekki inn meta við ræsingu
    return gate_of(world)


def _needs_met(lmb):
    """V23: kröfurnar í RUNE_NEEDS sem grunnárás vopnsins uppfyllir."""
    return {"melee": "arc" in lmb}


class RuneManager:
    def __init__(self, world=None, bus=None):
        self.world = world
        self.bus = bus
        self.runes = []             # Rune-hlutir í þeirri röð sem þeir fengust
        self.fresh_shown = []       # V21: nýopnaðar rúnir sem hafa verið í sæti 0
        self.band_offers = 0        # V23: tilboð steina og Bossa í runinu (n bandrúnarsætis)

    @property
    def ids(self):
        return [r.id for r in self.runes]

    def has(self, rune_id):
        return any(r.id == rune_id for r in self.runes)

    # ── Tilboð ────────────────────────────────────
    def offer(self, count, rng, allowed=None, source=None):
        """`count` ólíkar rúnir sem leikmaður á ekki: rarity eftir RARITY_WEIGHTS
        (meðal þeirra sem eiga lausa rún), svo jafnt innan rarity.

        V21: `allowed` (opnar rúnir) eða gátt leiksins (gate_of(world)): læstar rúnir
        detta úr lausa listanum. Með gátt fer nýopnuð rún í sæti 0 (sjá _fresh_first).
        V23: RUNE_NEEDS, Gjöf og bandrúnarsætið (sjá docstring einingarinnar)."""
        owned = set(self.ids)
        gate = None
        if allowed is None:
            gate = _gate(self.world)
            if not gate.open_all:
                allowed = gate.allowed("rune", RUNES)
        allowed = None if allowed is None else set(allowed)
        count = max(0, int(count))
        if source in BAND_SOURCES and self.has(GJOF_ID):         # V23 (4): Gjöf
            count += int(RUNES[GJOF_ID].get("extra", 1))
        skip = self._unneeded()                                  # V23 (2): RUNE_NEEDS
        free = {}
        for rune_id, cfg in RUNES.items():
            if (rune_id not in owned and (allowed is None or rune_id in allowed)
                    and rune_id not in skip):
                free.setdefault(cfg["rarity"], []).append(rune_id)
        out = []
        for _ in range(count):
            rarities = [r for r in RARITY_WEIGHTS if free.get(r)]
            if not rarities:
                break
            total = sum(RARITY_WEIGHTS[r] for r in rarities)
            roll = rng.random() * total
            chosen = rarities[-1]
            acc = 0.0
            for r in rarities:
                acc += RARITY_WEIGHTS[r]
                if roll < acc:
                    chosen = r
                    break
            pool = free[chosen]
            out.append(pool.pop(rng.randrange(len(pool))))
        fresh = False
        if gate is not None and not gate.open_all:
            shown = len(self.fresh_shown)
            out = self._fresh_first(out, count, gate, owned, allowed)
            fresh = len(self.fresh_shown) > shown
        if source in BAND_SOURCES and count > 0:                # V23 (5): bandrúnarsæti
            self.band_offers += 1
            out = self._band_slot(out, count, owned, allowed, fresh)
        return out

    def _fresh_first(self, out, count, gate, owned, allowed):
        """V21: í tilboði með ≥ 2 sætum fer fyrsta nýopnaða rúnin sem hefur ekki enn
        verið í sæti 0 í runinu (og Sunna á ekki) í sæti 0; fjöldinn helst."""
        if int(count) < FRESH_MIN_SLOTS or not out:
            return out
        for rune_id in gate.fresh("rune"):
            if (rune_id in self.fresh_shown or rune_id in owned or rune_id not in RUNES
                    or (allowed is not None and rune_id not in allowed)):
                continue
            self.fresh_shown.append(rune_id)
            if rune_id in out:
                out.remove(rune_id)
            else:
                out.pop()
            return [rune_id] + out
        return out

    # ── V23: kröfur vopnsins og bandrúnir ─────────
    def weapon_id(self):
        """Vopn Sunnu (world.player.weapon, svo world.ctx.weapon), eða None."""
        world = self.world
        if world is None:
            return None
        weapon = getattr(getattr(world, "player", None), "weapon", None)
        wid = getattr(weapon, "weapon_id", None)
        if wid is None:
            wid = getattr(getattr(world, "ctx", None), "weapon", None)
        return wid if isinstance(wid, str) else None

    def _unneeded(self):
        """Rúnir sem vopnið nýtir ekki (RUNE_NEEDS); tómt án world eða án vopns."""
        needs = getattr(config, "RUNE_NEEDS", None)
        wid = self.weapon_id()
        if not needs or wid is None or wid not in WEAPONS:
            return frozenset()
        met = _needs_met(WEAPONS[wid].get("lmb", {}))
        return frozenset(rid for rid, need in needs.items() if not met.get(need, True))

    def band_candidates(self, owned=None, allowed=None):
        """Bandrúnir sem Sunna á ekki en á báða foreldra að (röð RUNES)."""
        owned = set(self.ids) if owned is None else owned
        out = []
        for rune_id, cfg in RUNES.items():
            if cfg.get("rarity") != BAND or rune_id in owned:
                continue
            if allowed is not None and rune_id not in allowed:
                continue
            parents = cfg.get("parents", ())
            if parents and all(p in owned for p in parents):
                out.append(rune_id)
        return out

    def _band_rng(self, n):
        ctx = getattr(self.world, "ctx", None)
        if ctx is None:
            return None
        band = getattr(config, "BANDRUNES", _BANDRUNES_DEFAULT)
        seed = mix_seed(getattr(ctx, "seed", 0), getattr(ctx, "biome_index", 1))
        return random.Random(seed ^ int(band["salt"]) ^ int(n))

    def _band_slot(self, out, count, owned, allowed, fresh):
        cands = self.band_candidates(owned, allowed)
        if not cands or self.world is None:
            return out
        rng = self._band_rng(self.band_offers)
        if rng is None:
            return out
        band = getattr(config, "BANDRUNES", _BANDRUNES_DEFAULT)
        hit = rng.random() < float(band["slot_chance"])
        if not out:
            hit = True                  # tómt tilboð: bandrún fyllir það alltaf
        if not hit:
            return out
        pick = cands[rng.randrange(len(cands))]
        new = list(out)
        if len(new) >= count:
            new.pop()                   # fjöldinn helst: síðasta venjulega rúnin víkur
        slot = 1 if (fresh and new) else 0
        new.insert(min(slot, len(new)), pick)
        return new

    # ── Rúnir runsins ─────────────────────────────
    def take(self, rune_id):
        from . import RUNE_CLASSES
        if rune_id not in RUNES:
            raise ValueError(f"óþekkt rún: {rune_id}")
        if self.has(rune_id):
            raise ValueError(f"rúnin er þegar til: {rune_id}")
        rune = RUNE_CLASSES[RUNES[rune_id]["cls"]](rune_id)
        self.runes.append(rune)
        rune.on_acquire(self.world)
        if self.bus is not None:
            self.bus.emit("rune_taken", rune_id=rune_id)
        return rune

    def clear(self):
        """Lok runs: on_remove á öllum rúnum; listinn helst (ctx.runes eftir exit())."""
        for rune in self.runes:
            rune.on_remove(self.world)

    # ── Tölur ─────────────────────────────────────
    def stat(self, name, base):
        """set (síðasta gildir) → öll add lögð saman → öll mul margfölduð → modify hverrar rúnar."""
        value = base
        adds = 0.0
        mul = 1.0
        has_add = has_mul = False
        for rune in self.runes:
            if not isinstance(rune, StatRune):
                continue
            for stat, op, amount in rune.contributions():
                if stat != name:
                    continue
                if op == "set":
                    value = amount
                elif op == "add":
                    adds += amount
                    has_add = True
                else:
                    mul *= amount
                    has_mul = True
        if has_add:
            value = value + adds
        if has_mul:
            value = value * mul
        for rune in self.runes:
            value = rune.modify(name, value, self.world)
        return value
