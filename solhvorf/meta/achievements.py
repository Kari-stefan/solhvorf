"""AchievementManager: 16 achievements (kafli 18) og afrek efnispakka (v3 · V21).

Hlustar á EventBus og veit ekkert um leikinn að öðru leyti. Vinnur beint á
save_data["achievements"] (og les save_data["meta"] og save_data["stats"]).
Hvert achievement opnast einu sinni: unlocked=True, date=ISO 8601 (sekúndur) og
atburðurinn `achievement_unlocked(achievement_id=…)` er sendur (Game vistar strax
og sýnir toast). `progress` teljara-achievements fer aldrei yfir markið.

v3 · V21: afrek sem efnispakkar skrá (`reg.achievement(..., check, target)`) koma aftast
í ACHIEVEMENTS (í skráningarröð) með markið sitt. `check(save) → int` er hreint fall af
vistuninni og er metið í `_on_run_ended` og `_on_purchase` (á eftir reglum afrekanna 16)
þegar `content_checks` er á; afrekið opnast þegar check ≥ mark. Game kveikir á því
(`AchievementManager(..., content_checks=True)`); sjálfgefið er það af, svo
AchievementManager einn og sér (próf kafla 18) hagar sér eins og áður. progress
check-afreka er reiknað lifandi úr vistuninni (skjárinn sýnir „n / N“).
"""

from datetime import datetime

from .. import content
from ..config import GARMENTS, WEAPONS
from .save import _ACHIEVEMENT_IDS, _BASE_ACHIEVEMENT_IDS, default_save
from . import unlocks as _unlocks   # noqa: F401  (V21: uppfærsla eldri vistunar skráð)

# ── Mörk (kafli 18) ──────────────────────────────────
DARK_KILLS_IN_RUN = 30          # in_the_dark: óvinir utan ljóss í einu runi
LAST_DROP_OIL = 5               # last_drop: lýsi eftir (eða minna) þegar Boss fellur
THIEVES_CAUGHT = 10             # thief_caught: þjófar með stolið lýsi (samtals)
DAYBREAKS_IN_FIGHT = 3          # stone_garden: Nátttröllið dagar uppi í sama bardaga
WEAPON_COUNT = len(WEAPONS)     # collector og master: öll 4 vopn
BEFORE_DAWN_S = 900             # before_dawn: sigur á innan við 15:00
RUNES_IN_RUN = 6                # rune_master: rúnir í einu runi
GARMENT_LEVELS = sum(len(cfg["costs"]) for cfg in GARMENTS.values())   # knitting: 17
DANCER_DODGES = 100             # dancer: i-frame-forðanir (samtals)
RUNS_FINISHED = 10              # perseverance: lokin run (sigur eða tap)

THIEF_IDS = ("tilberi", "kertasnikir")
NATTTROLL, JOLAKOTTUR = "natttroll", "jolakottur"
FINISHED_RESULTS = ("victory", "death")
VICTORY = "victory"
EVENT = "achievement_unlocked"

# id → mark teljarans (None: ekkert progress), í röð kafla 18.
ACHIEVEMENTS = {
    "first_light": None,
    "daybreak": None,
    "new_clothes": None,
    "solstice": None,
    "untouched": None,
    "in_the_dark": DARK_KILLS_IN_RUN,
    "last_drop": None,
    "thief_caught": THIEVES_CAUGHT,
    "stone_garden": None,
    "collector": WEAPON_COUNT,
    "master": WEAPON_COUNT,
    "before_dawn": None,
    "rune_master": RUNES_IN_RUN,
    "knitting": GARMENT_LEVELS,
    "dancer": DANCER_DODGES,
    "perseverance": RUNS_FINISHED,
}
# V21: afrek efnispakka aftast, í skráningarröð, með markið sitt (á undan fullyrðingunni).
for _aid in content.REGISTRY.achievements:
    if _aid not in ACHIEVEMENTS:
        ACHIEVEMENTS[_aid] = content.REGISTRY.achievement_targets.get(_aid)
assert tuple(ACHIEVEMENTS) == _ACHIEVEMENT_IDS
BASE_IDS = _BASE_ACHIEVEMENT_IDS

ISO_TIMESPEC = "seconds"


def iso_now(now):
    """ISO 8601 með sekúndum úr fallinu now()."""
    return now().replace(microsecond=0).isoformat(timespec=ISO_TIMESPEC)


def content_checks():
    """{id: check} afreka efnispakka sem hafa check (lesið við hvert kall, svo
    reg.achievement_check síðari pakka sést)."""
    return {aid: fn for aid, fn in content.REGISTRY.achievements.items()
            if fn is not None and aid in ACHIEVEMENTS}


def check_value(check, data):
    """Gildi check(save) sem heiltala ≥ 0 (gallað check eða gildi → 0)."""
    try:
        value = check(data)
    except Exception:                   # check efnispakka má aldrei stöðva leikinn
        return 0
    if isinstance(value, bool):
        return int(value)
    try:
        return max(0, int(value))
    except (TypeError, ValueError, OverflowError):
        return 0


class AchievementManager:
    def __init__(self, events, save_data, now=None, content_checks=False):
        self.events = events
        self.data = save_data
        self.now = now if now is not None else datetime.now
        self.content_checks = bool(content_checks)      # V21: Game setur True
        defaults = default_save()
        if not isinstance(save_data.get("achievements"), dict):
            save_data["achievements"] = defaults["achievements"]
        store = save_data["achievements"]
        for aid, entry in defaults["achievements"].items():
            if not isinstance(store.get(aid), dict):
                store[aid] = entry
            else:
                for key, value in entry.items():
                    store[aid].setdefault(key, value)
        # Ástand innan runs og bardaga (ekki vistað).
        self.run_weapon = None
        self.dark_kills = 0
        self.runes = 0
        self.daybreaks = 0
        self._sync_derived()
        if events is not None:
            sub = events.subscribe
            sub("run_started", self._on_run_started, owner=self)
            sub("brazier_changed", self._on_brazier_changed, owner=self)
            sub("boss_started", self._on_boss_started, owner=self)
            sub("boss_defeated", self._on_boss_defeated, owner=self)
            sub("daybreak", self._on_daybreak, owner=self)
            sub("enemy_killed", self._on_enemy_killed, owner=self)
            sub("rune_taken", self._on_rune_taken, owner=self)
            sub("iframe_dodge", self._on_iframe_dodge, owner=self)
            sub("purchase", self._on_purchase, owner=self)
            sub("run_ended", self._on_run_ended, owner=self)

    # ── Fyrirspurnir ──────────────────────────────
    def _entry(self, aid):
        return self.data["achievements"][aid]

    def unlocked(self, aid):
        return bool(self._entry(aid).get("unlocked"))

    def progress(self, aid):
        """Vistað progress; V21: læst check-afrek með marki sýnir lifandi gildi check
        (mest markið), svo skjárinn fylgi tölfræðinni."""
        stored = int(self._entry(aid).get("progress") or 0)
        if aid in BASE_IDS or self.unlocked(aid):
            return stored
        check = content.REGISTRY.achievements.get(aid)
        target = ACHIEVEMENTS.get(aid)
        if check is None or target is None:
            return stored
        return max(0, min(target, check_value(check, self.data)))

    def target(self, aid):
        return ACHIEVEMENTS[aid]

    def count(self):
        return sum(1 for aid in ACHIEVEMENTS if self.unlocked(aid))

    def date(self, aid):
        return self._entry(aid).get("date")

    # ── Breytingar ────────────────────────────────
    def unlock(self, aid):
        """Opnar achievement ef það er læst; True ef það opnaðist núna."""
        entry = self._entry(aid)
        if entry.get("unlocked"):
            return False
        entry["unlocked"] = True
        entry["date"] = iso_now(self.now)
        target = ACHIEVEMENTS[aid]
        if target is not None:
            entry["progress"] = target
        if self.events is not None:
            self.events.emit(EVENT, achievement_id=aid)
        return True

    def _set_progress(self, aid, value):
        """progress (mest markið); opnar þegar markinu er náð. Opið: óbreytt."""
        if self.unlocked(aid):
            return
        target = ACHIEVEMENTS[aid]
        value = max(0, min(target, int(value)))
        self._entry(aid)["progress"] = value
        if value >= target:
            self.unlock(aid)

    def evaluate_checks(self):
        """V21: hvert læst afrek efnispakka með check: progress = check(save) (mest
        markið) og opnast þegar check ≥ mark (án marks: check ≥ 1). Skilar afrekunum sem
        opnuðust. Gerir ekkert nema content_checks sé á."""
        if not self.content_checks:
            return []
        opened = []
        for aid, check in content_checks().items():
            if self.unlocked(aid):
                continue
            value = check_value(check, self.data)
            target = ACHIEVEMENTS.get(aid)
            if target is None:
                if value >= 1 and self.unlock(aid):
                    opened.append(aid)
                continue
            self._set_progress(aid, value)
            if self.unlocked(aid):
                opened.append(aid)
        return opened

    def _add_progress(self, aid, n=1):
        if not self.unlocked(aid):
            self._set_progress(aid, self.progress(aid) + n)

    # ── Afleidd gögn úr meta og stats ─────────────
    def _meta(self):
        meta = self.data.get("meta")
        return meta if isinstance(meta, dict) else {}

    def _stats(self):
        stats = self.data.get("stats")
        return stats if isinstance(stats, dict) else {}

    def _weapons_unlocked(self):
        return {w for w in self._meta().get("weapons_unlocked", ()) if w in WEAPONS}

    def _garment_levels(self):
        garments = self._meta().get("garments", {})
        return sum(min(len(cfg["costs"]), int(garments.get(gid, 0) or 0))
                   for gid, cfg in GARMENTS.items())

    def _won_weapons(self):
        wins = self._stats().get("wins_by_weapon", {})
        return {w for w, n in wins.items() if w in WEAPONS and (n or 0) > 0}

    def _sync_derived(self):
        """progress safnara-achievements fylgir vistuninni (birtist á skjánum)."""
        for aid, value in (("collector", len(self._weapons_unlocked())),
                           ("knitting", self._garment_levels()),
                           ("master", len(self._won_weapons()))):
            if not self.unlocked(aid):
                target = ACHIEVEMENTS[aid]
                self._entry(aid)["progress"] = max(0, min(target, value))

    # ── Hlustendur ────────────────────────────────
    def _on_run_started(self, weapon=None, **_):
        self.run_weapon = weapon
        self.dark_kills = 0
        self.runes = 0
        self.daybreaks = 0
        for aid in ("in_the_dark", "rune_master"):
            if not self.unlocked(aid):
                self._entry(aid)["progress"] = 0

    def _on_brazier_changed(self, lit=False, **_):
        if lit:
            self.unlock("first_light")

    def _on_boss_started(self, **_):
        self.daybreaks = 0

    def _on_daybreak(self, **_):
        self.daybreaks += 1
        if self.daybreaks >= DAYBREAKS_IN_FIGHT:
            self.unlock("stone_garden")

    def _on_boss_defeated(self, boss_id=None, no_hit=False, oil_left=None, **_):
        if boss_id == NATTTROLL:
            self.unlock("daybreak")
        if boss_id == JOLAKOTTUR:
            garments = self._meta().get("garments", {})
            if sum(int(v or 0) for v in garments.values()) >= 1:
                self.unlock("new_clothes")
        if no_hit:
            self.unlock("untouched")
        if oil_left is not None and oil_left <= LAST_DROP_OIL:
            self.unlock("last_drop")

    def _on_enemy_killed(self, enemy_id=None, lit=True, had_loot=False, **_):
        if not lit:
            self.dark_kills += 1
            self._set_progress("in_the_dark", self.dark_kills)
        if enemy_id in THIEF_IDS and had_loot:
            self._add_progress("thief_caught")

    def _on_rune_taken(self, **_):
        self.runes += 1
        self._set_progress("rune_master", self.runes)

    def _on_iframe_dodge(self, **_):
        self._add_progress("dancer")

    def _on_purchase(self, kind=None, **_):
        if kind == "weapon":
            self._set_progress("collector", len(self._weapons_unlocked()))
        elif kind == "garment":
            self._set_progress("knitting", self._garment_levels())
        self.evaluate_checks()                          # V21

    def _on_run_ended(self, result=None, time_s=None, **_):
        if result in FINISHED_RESULTS:
            self._add_progress("perseverance")
        if result == VICTORY:
            self.unlock("solstice")
            if time_s is not None and time_s < BEFORE_DAWN_S:
                self.unlock("before_dawn")
            # Eldri sigrar úr stats ∪ vopn þessa runs: óháð röð hlustenda.
            won = self._won_weapons()
            if self.run_weapon in WEAPONS:
                won.add(self.run_weapon)
            self._set_progress("master", len(won))
        self.run_weapon = None
        self.evaluate_checks()                          # V21
