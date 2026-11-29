"""MetaProgression: silfur, flíkur Ömmu, opnun vopna og áhrif á byrjunartölur
(kafli 6 og 20).

Vinnur beint á save["meta"] (sama dict og SaveManager vistar). Hlustar á
`boss_defeated` og `run_ended` ef EventBus er gefinn og sendir `purchase` við kaup.
"""

from ..config import BOSSES, GARMENTS, PLAYER, WEAPONS
from .save import DEFAULT_WEAPON, default_save

MAX_HP_GARMENT = "peysa"        # Lopapeysa: +1 hámarkslíf á level (aðeins í start_max_hp)


def _garment_stat(levels, name, base):
    """base + add × level fyrir hverja flík með "stat" == name (ekki max_hp)."""
    value = base
    for gid, cfg in GARMENTS.items():
        if cfg["stat"] == name and gid != MAX_HP_GARMENT:
            value += cfg["add"] * levels.get(gid, 0)
    return value


def _start_max_hp(levels):
    cfg = GARMENTS[MAX_HP_GARMENT]
    hp = PLAYER["max_hp"] + cfg["add"] * levels.get(MAX_HP_GARMENT, 0)
    return int(min(PLAYER["hp_cap"], hp))


class GarmentStats:
    """Afrit af levelum flíkanna í byrjun runs: kaup breyta ekki runi í gangi."""

    def __init__(self, levels):
        self.levels = {gid: int(levels.get(gid, 0)) for gid in GARMENTS}

    def stat(self, name, base):
        return _garment_stat(self.levels, name, base)

    def start_max_hp(self):
        return _start_max_hp(self.levels)


class MetaProgression:
    def __init__(self, data, bus=None):
        self.data = data
        if not isinstance(data.get("meta"), dict):
            data["meta"] = default_save()["meta"]
        meta = data["meta"]
        for key, value in default_save()["meta"].items():
            meta.setdefault(key, value)
        self.bus = bus
        if bus is not None:
            bus.subscribe("boss_defeated", self._on_boss_defeated, owner=self)
            bus.subscribe("run_ended", self._on_run_ended, owner=self)

    @property
    def meta(self):
        return self.data["meta"]

    # ── Silfur ────────────────────────────────────
    @property
    def silver(self):
        return int(self.meta["silver"])

    @silver.setter
    def silver(self, value):
        self.meta["silver"] = max(0, int(value))

    def deposit(self, amount):
        """Leggur silfur inn (neikvæð upphæð er hunsuð)."""
        amount = max(0, int(amount))
        self.silver = self.silver + amount
        return amount

    # ── Flíkur ────────────────────────────────────
    def garment_level(self, gid):
        return int(self.meta["garments"].get(gid, 0))

    def garment_max(self, gid):
        return len(GARMENTS[gid]["costs"])

    def garment_cost(self, gid):
        level = self.garment_level(gid)
        costs = GARMENTS[gid]["costs"]
        return costs[level] if level < len(costs) else None

    def can_buy_garment(self, gid):
        if gid not in GARMENTS:
            return False
        cost = self.garment_cost(gid)
        return cost is not None and self.silver >= cost

    def buy_garment(self, gid):
        if not self.can_buy_garment(gid):
            return False
        cost = self.garment_cost(gid)
        self.silver = self.silver - cost
        self.meta["garments"][gid] = self.garment_level(gid) + 1
        self._emit("purchase", kind="garment", id=gid, cost=cost)
        return True

    # ── Vopn ──────────────────────────────────────
    def weapon_unlocked(self, wid):
        return wid in self.meta["weapons_unlocked"]

    def weapon_requirement_met(self, wid):
        """v3 · V28: `requires` er Boss-id og les sem „Boss hæðar n“: EINHVER Boss sömu
        hæðar (BOSSES[b]["biome"] == BOSSES[req]["biome"]) sigraður minnst einu sinni.
        Óþekkt Boss-id: aðeins sá sjálfur gildir."""
        req = WEAPONS[wid]["requires"]
        if req is None:
            return True
        defeated = self.meta["bosses_defeated"]
        if int(defeated.get(req, 0) or 0) >= 1:
            return True
        biome = BOSSES.get(req, {}).get("biome")
        if biome is None:
            return False
        return any(int(n or 0) >= 1 and BOSSES.get(b, {}).get("biome") == biome
                   for b, n in defeated.items())

    def can_buy_weapon(self, wid):
        return (wid in WEAPONS and not self.weapon_unlocked(wid)
                and self.weapon_requirement_met(wid)
                and self.silver >= WEAPONS[wid]["cost"])

    def buy_weapon(self, wid):
        if not self.can_buy_weapon(wid):
            return False
        cost = WEAPONS[wid]["cost"]
        self.silver = self.silver - cost
        self.meta["weapons_unlocked"].append(wid)
        self._emit("purchase", kind="weapon", id=wid, cost=cost)
        return True

    @property
    def selected_weapon(self):
        wid = self.meta.get("selected_weapon", DEFAULT_WEAPON)
        return wid if self.weapon_unlocked(wid) else DEFAULT_WEAPON

    def select_weapon(self, wid):
        if not self.weapon_unlocked(wid):
            return False
        self.meta["selected_weapon"] = wid
        return True

    # ── Áhrif á run ───────────────────────────────
    def stat(self, name, base):
        """Flíkur: base + add × level fyrir hverja flík með "stat" == name."""
        return _garment_stat(self.meta["garments"], name, base)

    def start_max_hp(self):
        """PLAYER["max_hp"] + level Lopapeysu, mest PLAYER["hp_cap"]."""
        return _start_max_hp(self.meta["garments"])

    def snapshot(self):
        """Afrit af flíkunum fyrir run sem er að byrja (RunState.enter)."""
        return GarmentStats(self.meta["garments"])

    @staticmethod
    def total_cost():
        """Allar flíkur og öll vopn (kafli 6: 2460; v3 · V28: 3660 með vopnunum sjö)."""
        return (sum(sum(cfg["costs"]) for cfg in GARMENTS.values())
                + sum(cfg["cost"] for cfg in WEAPONS.values()))

    # ── Bossar, innkomur og ábendingar ────────────
    def boss_defeated(self, boss_id):
        bosses = self.meta["bosses_defeated"]
        bosses[boss_id] = int(bosses.get(boss_id, 0)) + 1

    def intro_seen(self, boss_id):
        return boss_id in self.meta["intros_seen"]

    def mark_intro_seen(self, boss_id):
        if not self.intro_seen(boss_id):
            self.meta["intros_seen"].append(boss_id)

    def hint_seen(self, hint_id):
        return hint_id in self.meta["hints_seen"]

    def mark_hint_seen(self, hint_id):
        if not self.hint_seen(hint_id):
            self.meta["hints_seen"].append(hint_id)

    # ── EventBus ──────────────────────────────────
    def _emit(self, event, **data):
        if self.bus is not None:
            self.bus.emit(event, **data)

    def _on_boss_defeated(self, boss_id=None, **_):
        if boss_id is not None:
            self.boss_defeated(boss_id)

    def _on_run_ended(self, silver=0, **_):
        self.deposit(silver)
