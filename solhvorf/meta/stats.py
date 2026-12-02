"""StatsTracker: 20 heildartölur og run-saga (kafli 18 og 25).

Hlustar á EventBus og veit ekkert um leikinn að öðru leyti. Vinnur beint á
save_data["stats"] og save_data["run_history"] (nýjasta fremst, mest
RUN_HISTORY_MAX færslur).
"""

from datetime import datetime

from ..config import BIOMES, RUN_HISTORY_MAX
from .achievements import THIEF_IDS, iso_now
from .save import default_save

VICTORY, DEATH = "victory", "death"
DEFAULT_RESULT = "abandoned"
TIME_DECIMALS = 1              # time_s í run-sögu: einn aukastafur (dæmið í kafla 25)
FIRST_BIOME = 1
# Lyklar færslu í run-sögu, í röð kafla 18/25.
HISTORY_KEYS = ("date", "weapon", "result", "biome_reached", "rooms_cleared", "time_s",
                "kills", "silver", "runes", "seed", "killed_by", "mode")     # ── V44 ── mode
MODE_NORMAL = "normal"         # ── V44 ── Game.run_mode: "normal" / "seed" (V49: "practice")


def biome_index(biome):
    """floor_entered(biome=…): index (1–3) eða id ("is") → index, annars None."""
    if isinstance(biome, bool):
        return None
    if isinstance(biome, int):
        return biome
    order = tuple(BIOMES)        # sama röð og world.biome.BIOME_ORDER
    return order.index(biome) + 1 if biome in order else None


def _bump(d, key, n=1):
    d[key] = d.get(key, 0) + n


class StatsTracker:
    def __init__(self, events, save_data, now=None):
        self.events = events
        self.data = save_data
        self.now = now if now is not None else datetime.now
        defaults = default_save()
        if not isinstance(save_data.get("stats"), dict):
            save_data["stats"] = defaults["stats"]
        for key, value in defaults["stats"].items():
            save_data["stats"].setdefault(key, value)
        if not isinstance(save_data.get("run_history"), list):
            save_data["run_history"] = []
        self.current = None          # færsla runsins í smíðum
        self.run_mode = MODE_NORMAL  # ── V44 ── Game.start_run setur; lesið í run_started
        if events is not None:
            sub = events.subscribe
            for event, fn in (
                    ("run_started", self._on_run_started),
                    ("floor_entered", self._on_floor_entered),
                    ("room_cleared", self._on_room_cleared),
                    ("enemy_killed", self._on_enemy_killed),
                    ("boss_defeated", self._on_boss_defeated),
                    ("damage_dealt", self._on_damage_dealt),
                    ("player_hit", self._on_player_hit),
                    ("player_died", self._on_player_died),
                    ("dash_used", self._on_dash_used),
                    ("iframe_dodge", self._on_iframe_dodge),
                    ("brazier_changed", self._on_brazier_changed),
                    ("flare_used", self._on_flare_used),
                    ("rune_taken", self._on_rune_taken),
                    ("run_ended", self._on_run_ended)):
                sub(event, fn, owner=self)

    @property
    def stats(self):
        return self.data["stats"]

    @property
    def history(self):
        return self.data["run_history"]

    # ── Run í smíðum ──────────────────────────────
    @staticmethod
    def _new_entry(weapon=None, seed=None, mode=MODE_NORMAL):
        return {"weapon": weapon, "seed": seed, "kills": 0, "rooms_cleared": 0,
                "runes": [], "biome_reached": FIRST_BIOME, "killed_by": None,
                "mode": mode}                                       # ── V44 ──

    def _run(self):
        if self.current is None:
            self.current = self._new_entry()
        return self.current

    def _reach(self, index):
        if index is None:
            return
        run = self._run()
        run["biome_reached"] = max(int(run["biome_reached"]), index)
        self.stats["highest_biome"] = max(int(self.stats.get("highest_biome") or 0), index)

    # ── Hlustendur ────────────────────────────────
    def _on_run_started(self, weapon=None, seed=None, **_):
        s = self.stats
        s["runs_started"] += 1
        if weapon is not None:
            _bump(s["runs_by_weapon"], weapon)
        self.current = self._new_entry(weapon, seed, self.run_mode or MODE_NORMAL)   # ── V44 ──
        self._reach(FIRST_BIOME)

    def _on_floor_entered(self, biome=None, **_):
        self._reach(biome_index(biome))

    def _on_room_cleared(self, **_):
        self._run()["rooms_cleared"] += 1

    def _on_enemy_killed(self, enemy_id=None, lit=True, had_loot=False, **_):
        s = self.stats
        s["total_kills"] += 1
        if enemy_id is not None:
            _bump(s["kills_by_enemy"], enemy_id)
        self._run()["kills"] += 1
        if not lit:
            s["dark_kills"] += 1
        if enemy_id in THIEF_IDS and had_loot:
            s["oil_stolen_back"] += 1

    def _on_boss_defeated(self, boss_id=None, **_):
        if boss_id is not None:
            _bump(self.stats["bosses_defeated"], boss_id)

    def _on_damage_dealt(self, amount=0, **_):
        self.stats["damage_dealt"] += int(round(amount))

    def _on_player_hit(self, amount=0, **_):
        self.stats["hearts_lost"] += int(round(amount))

    def _on_player_died(self, source_id=None, **_):
        if source_id is not None:
            _bump(self.stats["deaths_by_source"], source_id)
        self._run()["killed_by"] = source_id

    def _on_dash_used(self, **_):
        self.stats["dashes"] += 1

    def _on_iframe_dodge(self, **_):
        self.stats["iframe_dodges"] += 1

    def _on_brazier_changed(self, lit=False, **_):
        if lit:
            self.stats["braziers_lit"] += 1

    def _on_flare_used(self, **_):
        self.stats["flares"] += 1

    def _on_rune_taken(self, rune_id=None, **_):
        self._run()["runes"].append(rune_id)

    def _on_run_ended(self, result=DEFAULT_RESULT, time_s=0.0, silver=0, biome=None, mode=None,
                      **_):
        s = self.stats
        time_s = float(time_s or 0.0)
        silver = int(silver or 0)
        s["total_silver"] += silver
        s["playtime_s"] += time_s
        self._reach(biome_index(biome))
        run = self._run()
        mode = mode or run.get("mode") or MODE_NORMAL                   # ── V44 ──
        if result == VICTORY:
            s["runs_won"] += 1
            if run["weapon"] is not None:
                _bump(s["wins_by_weapon"], run["weapon"])
            best = s.get("best_time_s")
            if mode == MODE_NORMAL and (best is None or time_s < best):   # ── V44 ──
                s["best_time_s"] = time_s
        entry = {
            "date": iso_now(self.now),
            "weapon": run["weapon"],
            "result": result,
            "biome_reached": int(run["biome_reached"]),
            "rooms_cleared": int(run["rooms_cleared"]),
            "time_s": round(time_s, TIME_DECIMALS),
            "kills": int(run["kills"]),
            "silver": silver,
            "runes": list(run["runes"]),
            "seed": run["seed"],
            "killed_by": run["killed_by"] if result == DEATH else None,
            "mode": mode,                                               # ── V44 ──
        }
        history = self.history
        history.insert(0, entry)
        del history[RUN_HISTORY_MAX:]
        self.current = None
