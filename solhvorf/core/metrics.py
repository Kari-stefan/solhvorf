"""Mælingar á hverju runi (v3 · V27; PLAN-V3.md V27 og kafli 8.4).

Í `core/`, ekki `sim/`, svo leikurinn (spilunarskráin, `core/playlog.py`) noti þetta án þess
að flytja inn heiðarlega botinn (`solhvorf/sim/`, V17). Flytur hvorki inn pygame né
`solhvorf.sim`; aðeins `solhvorf.config`.

`RunMetrics(bus, clock=None, safe=False)` hlustar á EventBus (`run_started`, `floor_entered`,
`room_entered`, `doors_locked`, `room_cleared`, `boss_started`, `boss_phase`,
`boss_defeated`, `player_hit`, `player_died`, `damage_dealt`, `enemy_killed`, `dash_used`,
`flare_used`, `brazier_changed`, `barrel_opened`, `oil_empty`, `shadow_appeared`,
`rune_taken`, `purchase`, `run_ended`; auk þess `oil_changed` (hvenær lýsið fer úr 0) og
`enemy_spawned` (verur sem sáust)). Áskriftirnar hafa engan eiganda (`owner=None`), svo
scope runsins (V02) taki þær ekki með sér þegar RunState fer: `run_ended` kemur frá Game over
og sigurskjánum á eftir. `close()` aftengir.

- `bind(run)`: RunState runsins. Tími atburðar er `run.ctx.time_s` (leiktími runsins: stendur
  í yfirlögum og hit stop), lýsið `run.player.lantern.oil`, hæðin `run.ctx.biome_index`,
  herbergið `run.floor.room_at(Sunna)` og mynstur Bossins `run.boss.pattern`. `clock`
  (fall → s) kemur í stað tímans ef gefið (próf).
- `sample(run)`: harness kallar á 60 skrefa fresti og spilunarskráin í hverjum ramma; eitt
  lýsissýni þegar leiktíminn fer yfir heila sekúndu (svo bæði gefa eitt sýni á sekúndu).
- `watch(top, run)`: í hverju skrefi (harness) eða ramma (spilunarskrá): yfirlagið efst
  (rúnir og stafir sem buðust, stafur sem var valinn, atburðir) og lok innkomu Bossins.
- `to_dict()`: mælikvarðarnir (kafli 8.4), JSON-hæft. Harness setur þá í `line["metrics"]`
  (JSON-lína V17); spilunarskráin skrifar þá beint í línuna.

Dauðaorsök: `source_id` síðasta `player_hit` og, sé uppruninn Bossinn, `boss.pattern` (eða
`last_pattern`) á þeirri stundu.

`ReactionMeter`: viðbragðstími (spilunarskráin, `reaction_ms`; harness mælir eins): tíminn
frá því viðvörun (`Attack` í telegraph í `run.collision.attacks` með damage, eða `warning`
veru í telegraph) birtist á sýnilegu tile innan `REACTION_RADIUS_PX` frá Sunnu að fyrstu
breytingu á inntaki (lykill eða músartakki niður eða upp). Viðvörun sem fær ekkert svar á
`REACTION_MAX_MS` telst ekki. Miðgildi í ms.
"""

import math

from ..config import BIOMES, BOSSES

FORMAT = 1
SAMPLE_EVERY_S = 1.0
SAMPLE_EPS = 1e-6                   # fleytitöluskekkja í summu FIXED_DT
REACTION_RADIUS_PX = 120.0          # viðbót ritara (PLAN-V3, V27): viðvörun innan 120 px
REACTION_MAX_MS = 2000.0            # viðvörun án svars á 2 s telst ekki (viðbót coder)
BIOME_IDS = tuple(BIOMES.keys())    # ("hraun", "is", "hellir") = hæð 1, 2, 3
CORRIDOR = -1                       # herbergisvísir á gangi
SEEN_KINDS = ("enemy", "boss", "elite", "variant", "rune", "stave", "event", "mood")
USE_KEYS = ("dash", "flare", "brazier", "brazier_out", "barrel")
OVERLAY_RUNES = "RuneChoiceState"
OVERLAY_STAVES = "StaveChoiceState"
OVERLAY_EVENT = "EventState"
# Yfirlög sem eru ekki efni (pása, búð, stillingar, staðfesting)
PLAIN_OVERLAYS = ("PauseState", "MerchantState", "SettingsState", "ConfirmState",
                  "GameOverState", "VictoryState")
EVENTS = ("run_started", "floor_entered", "room_entered", "doors_locked", "room_cleared",
          "boss_started", "boss_phase", "boss_defeated", "player_hit", "player_died",
          "damage_dealt", "enemy_killed", "dash_used", "flare_used", "brazier_changed",
          "barrel_opened", "oil_empty", "oil_changed", "shadow_appeared", "rune_taken",
          "purchase", "run_ended", "enemy_spawned")


def _r(value, nd=2):
    return None if value is None else round(float(value), nd)


def _bump(table, key, amount=1):
    table[key] = table.get(key, 0) + amount


def median(values):
    vals = sorted(v for v in values if v is not None)
    n = len(vals)
    if not n:
        return None
    mid = n // 2
    return float(vals[mid]) if n % 2 else (vals[mid - 1] + vals[mid]) / 2.0


class RunMetrics:
    def __init__(self, bus=None, clock=None, safe=False):
        self.bus = bus
        self.clock = clock
        self.safe = bool(safe)
        self.run = None
        self._t = 0.0
        self._handlers = []
        self.reset()
        if bus is not None:
            for event in EVENTS:
                fn = getattr(self, "_on_" + event)
                if self.safe:
                    fn = self._guard(fn)
                self._handlers.append((event, fn))
                bus.subscribe(event, fn)

    # ── Líftími ───────────────────────────────────
    @staticmethod
    def _guard(fn):
        """Spilunarskráin: mæling má aldrei fella leik leikmannsins."""
        def safe(**data):
            try:
                fn(**data)
            except Exception:           # pragma: no cover - aðeins ef mæling er gölluð
                pass
        return safe

    def close(self):
        bus = self.bus
        if bus is not None:
            for event, fn in self._handlers:
                bus.unsubscribe(event, fn)
        self._handlers = []
        self.bus = None

    def bind(self, run):
        self.run = run
        return self

    def reset(self, weapon=None, seed=None):
        self.started = False
        self.ended = False
        self.weapon = weapon
        self.seed = seed
        self.result = None
        self.time_s = None
        self.silver_end = None
        self.silver_run = None
        self.biome_start = None
        self.biome_reached = 0
        self.floors = {}                # hæð -> {"t0", "t", "oil_in", "oil_stairs"}
        self._floor = None
        self.fights = []                # [{"b", "i", "t", "hp", "done"}]
        self._fight = None
        self.bosses = {}                # boss_id -> {"b", "t0", "intro_end", "t", ...}
        self._boss = None
        self.hp_total = 0
        self.hp_source = {}
        self.hp_floor_source = {}
        self.hp_room = {}
        self.dmg = {}
        self.kills = {}
        self.death = None
        self._last_hit = None
        self.oil_samples = []
        self._sampled = 0               # heilar sekúndur sem hafa fengið sýni
        self.zero_s = 0.0
        self.zero_n = 0
        self._zero_t0 = None
        self.shadows = 0
        self.oil_stairs = []
        self.use = {k: 0 for k in USE_KEYS}
        self.runes_offered = []
        self.runes_taken = []
        self.runes_forced = []
        self.staves_offered = []
        self.staves_taken = []
        self.events_seen = []
        self.purchases = []
        self.seen = {k: [] for k in SEEN_KINDS}
        self.rooms = {}                 # (hæð, vísir) -> tegund
        self._room = None               # (hæð, vísir, tegund) síðasta room_entered
        self.rooms_entered = 0
        self.rooms_cleared = 0
        self._top = None
        self._oil = None

    # ── Ástand runsins ────────────────────────────
    def now(self):
        if self.clock is not None:
            self._t = float(self.clock())
            return self._t
        ctx = getattr(self.run, "ctx", None)
        if ctx is not None:
            self._t = float(getattr(ctx, "time_s", 0.0) or 0.0)
        return self._t

    def _player(self):
        return getattr(self.run, "player", None)

    def oil_now(self):
        p = self._player()
        lantern = getattr(p, "lantern", None)
        if lantern is not None:
            return float(lantern.oil)
        return self._oil

    def _biome(self, biome_id=None):
        ctx = getattr(self.run, "ctx", None)
        if ctx is not None and getattr(ctx, "biome_index", None):
            return int(ctx.biome_index)
        if biome_id in BIOME_IDS:
            return BIOME_IDS.index(biome_id) + 1
        if self._floor is not None:
            return self._floor
        return self.biome_start or 1

    def _room_now(self):
        """(vísir, tegund) herbergisins sem Sunna er í (-1 á gangi)."""
        run = self.run
        floor = getattr(run, "floor", None)
        p = self._player()
        if floor is not None and p is not None and hasattr(floor, "room_at"):
            room = floor.room_at(p.pos)
            if room is None:
                return CORRIDOR, None
            return int(room.index), str(room.type)
        if self._room is not None:
            return self._room[1], self._room[2]
        return CORRIDOR, None

    def _see(self, kind, ident):
        if ident is None:
            return
        lst = self.seen[kind]
        ident = str(ident)
        if ident not in lst:
            lst.append(ident)

    def _boss_pattern(self, source_id):
        boss = getattr(self.run, "boss", None)
        if boss is None or source_id is None:
            return None
        if getattr(boss, "boss_id", None) != source_id:
            return None
        pat = getattr(boss, "pattern", None) or getattr(boss, "last_pattern", None)
        return str(pat) if pat else None

    # ── Sýni og yfirlög ───────────────────────────
    def sample(self, run=None):
        """Eitt lýsissýni þegar leiktíminn fer yfir heila sekúndu; skilar True ef tekið."""
        if run is not None and self.run is None:
            self.run = run
        if not self.started or self.ended:
            return False
        k = int(math.floor(self.now() / SAMPLE_EVERY_S + SAMPLE_EPS))
        if k <= self._sampled:
            return False
        self._sampled = k
        oil = self.oil_now()
        self.oil_samples.append(int(round(oil)) if oil is not None else None)
        self._sample_seen(run if run is not None else self.run)
        return True

    def _sample_seen(self, run):
        """Bragur í gangi (viðbót með `mood` og `mood_id`) og afbrigði vera sem sjást
        (`variant_id`, V25), einu sinni á sekúndu."""
        host = getattr(run, "addons", None)
        for addon in getattr(host, "addons", ()) or ():
            if getattr(addon, "mood", None) is not None and getattr(addon, "mood_id", None):
                self._see("mood", addon.mood_id)
        visible = getattr(run, "visible", None)
        floor = getattr(run, "floor", None)
        for e in getattr(run, "enemies", ()) or ():
            vid = getattr(e, "variant_id", None)
            if not vid or not getattr(e, "alive", True):
                continue
            if visible is not None and floor is not None and hasattr(floor, "tile_at") \
                    and floor.tile_at(e.pos) not in visible:
                continue
            self._see("variant", vid)

    def watch(self, top=None, run=None):
        """Yfirlagið efst (tilboð rúna og stafa, valinn stafur, atburðir) og lok innkomu."""
        if not self.started or self.ended:
            self._top = top
            return
        run = run if run is not None else self.run
        if top is not self._top:
            prev, self._top = self._top, top
            self._overlay_left(prev)
            self._overlay_seen(top)
        rec = self.bosses.get(self._boss) if self._boss is not None else None
        if rec is not None and rec.get("intro_end") is None:
            boss = getattr(run, "boss", None)
            fsm = getattr(boss, "fsm", None)
            if fsm is not None and getattr(fsm, "state", "intro") != "intro":
                rec["intro_end"] = self.now()

    def _overlay_seen(self, top):
        name = type(top).__name__ if top is not None else ""
        if name == OVERLAY_RUNES:
            offer = [str(r) for r in (getattr(top, "offer", None) or ())]
            if offer:
                self.runes_offered.append(offer)
                for r in offer:
                    self._see("rune", r)
        elif name == OVERLAY_STAVES:
            offer = [str(s) for s in (getattr(top, "offer", None) or ())]
            if offer:
                self.staves_offered.append(offer)
                for s in offer:
                    self._see("stave", s)
        elif name == OVERLAY_EVENT:
            eid = getattr(top, "event_id", None)
            if eid is not None:
                self.events_seen.append(str(eid))
                self._see("event", eid)
        elif name and getattr(top, "is_overlay", False) and name not in PLAIN_OVERLAYS:
            # Annað yfirlag í runinu (t.d. Krossgötur, V24): telst atburður sem sást
            self.events_seen.append(name)
            self._see("event", name)

    def _overlay_left(self, prev):
        if prev is not None and type(prev).__name__ == OVERLAY_STAVES:
            taken = getattr(prev, "taken", None)
            if taken:
                self.staves_taken.append(str(taken))

    # ── Atburðir ──────────────────────────────────
    def _on_run_started(self, weapon=None, seed=None, **_):
        self.reset(weapon, seed)
        self.started = True
        ctx = getattr(self.run, "ctx", None)
        if ctx is not None and getattr(ctx, "biome_index", None):
            self.biome_start = int(ctx.biome_index)
        self._sampled = 0               # heilar sekúndur sem hafa fengið sýni

    def _close_floor(self, t, oil_stairs):
        b = self._floor
        if b is None:
            return
        rec = self.floors.get(b)
        if rec is not None and rec.get("t") is None:
            rec["t"] = t - rec["t0"]
            rec["oil_stairs"] = oil_stairs
        self._floor = None

    def _on_floor_entered(self, biome=None, **_):
        if not self.started or self.ended:
            return
        t = self.now()
        oil = self.oil_now()
        if self._floor is not None:
            self._close_fight(t, done=False)
            self._close_floor(t, oil)
            self.oil_stairs.append(_r(oil, 1))
        b = self._biome(biome)
        if self.biome_start is None:
            self.biome_start = b
        self.biome_reached = max(self.biome_reached, b)
        self._floor = b
        self.floors[b] = {"t0": t, "t": None, "oil_in": oil, "oil_stairs": None}
        self._room = None

    def _on_room_entered(self, room_type=None, index=None, **_):
        if not self.started or self.ended:
            return
        b = self._biome()
        self.rooms[(b, index)] = room_type
        self._room = (b, index, room_type)
        self.rooms_entered += 1

    def _on_doors_locked(self, index=None, **_):
        if not self.started or self.ended:
            return
        t = self.now()
        self._close_fight(t, done=False)
        b = self._biome()
        self._fight = {"b": b, "i": index, "type": self.rooms.get((b, index)), "t0": t,
                       "hp": 0}

    def _close_fight(self, t, done):
        f = self._fight
        if f is None:
            return
        self._fight = None
        self.fights.append({"b": f["b"], "i": f["i"], "type": f["type"],
                            "t": _r(t - f["t0"]), "hp": int(f["hp"]), "done": bool(done)})

    def _on_room_cleared(self, index=None, **_):
        if not self.started or self.ended:
            return
        self.rooms_cleared += 1
        f = self._fight
        if f is not None and (index is None or f["i"] == index):
            self._close_fight(self.now(), done=True)

    def _on_boss_started(self, boss_id=None, **_):
        if not self.started or self.ended:
            return
        t = self.now()
        self._close_boss(t, defeated=False)
        self.bosses[boss_id] = {"b": self._biome(), "t0": t, "intro_end": None, "t": None,
                                "fight_s": None, "phase": 1, "defeated": False, "hp": 0}
        self._boss = boss_id
        self._see("boss", boss_id)

    def _on_boss_phase(self, boss_id=None, phase=1, **_):
        rec = self.bosses.get(boss_id)
        if rec is not None:
            rec["phase"] = max(int(rec["phase"]), int(phase or 1))

    def _close_boss(self, t, defeated):
        bid = self._boss
        if bid is None:
            return
        self._boss = None
        rec = self.bosses.get(bid)
        if rec is None or rec.get("t") is not None:
            return
        rec["t"] = t - rec["t0"]
        intro_end = rec.get("intro_end")
        if intro_end is None:
            intro_end = rec["t0"] + BOSSES.get(bid, {}).get("intro_ms", 0) / 1000.0
        rec["fight_s"] = max(0.0, t - intro_end)
        rec["defeated"] = bool(defeated)

    def _on_boss_defeated(self, boss_id=None, **_):
        if not self.started or self.ended:
            return
        if boss_id is not None and boss_id != self._boss and boss_id in self.bosses:
            return
        self._close_boss(self.now(), defeated=True)

    def _on_player_hit(self, amount=0, source_id=None, **_):
        if not self.started or self.ended:
            return
        amount = int(amount or 0)
        b = self._biome()
        src = str(source_id) if source_id is not None else "?"
        self.hp_total += amount
        _bump(self.hp_source, src, amount)
        _bump(self.hp_floor_source.setdefault(b, {}), src, amount)
        idx, _rtype = self._room_now()
        _bump(self.hp_room, "%d:%d" % (b, idx if idx is not None else CORRIDOR), amount)
        if self._fight is not None:
            self._fight["hp"] += amount
        rec = self.bosses.get(self._boss) if self._boss is not None else None
        if rec is not None:
            rec["hp"] += amount
        self._last_hit = (src if source_id is not None else None,
                          self._boss_pattern(source_id))

    def _on_player_died(self, source_id=None, **_):
        if not self.started or self.ended or self.death is not None:
            return
        idx, rtype = self._room_now()
        src, pattern = self._last_hit if self._last_hit is not None else (None, None)
        if src is None:
            src = str(source_id) if source_id is not None else None
            pattern = self._boss_pattern(source_id)
        self.death = {"b": self._biome(), "room": idx, "room_type": rtype, "source": src,
                      "pattern": pattern, "t": _r(self.now())}

    def _on_damage_dealt(self, amount=0, target=None, **_):
        if not self.started or self.ended or target is None:
            return
        if target is self._player():
            return
        kind = getattr(target, "boss_id", None) or getattr(target, "enemy_id", None)
        if kind is None:
            return
        _bump(self.dmg, str(kind), int(amount or 0))

    def _on_enemy_killed(self, enemy_id=None, elite=False, **_):
        if not self.started or self.ended or enemy_id is None:
            return
        _bump(self.kills, str(enemy_id))
        if elite:
            self._see("elite", enemy_id)

    def _on_enemy_spawned(self, enemy_id=None, **data):
        if not self.started or self.ended:
            return
        self._see("enemy", enemy_id)
        if data.get("variant"):
            self._see("variant", data.get("variant"))

    def _on_dash_used(self, **_):
        if self.started and not self.ended:
            self.use["dash"] += 1

    def _on_flare_used(self, **_):
        if self.started and not self.ended:
            self.use["flare"] += 1

    def _on_brazier_changed(self, lit=False, **_):
        if self.started and not self.ended:
            self.use["brazier" if lit else "brazier_out"] += 1

    def _on_barrel_opened(self, **_):
        if self.started and not self.ended:
            self.use["barrel"] += 1

    def _on_oil_empty(self, **_):
        if not self.started or self.ended:
            return
        self.zero_n += 1
        if self._zero_t0 is None:
            self._zero_t0 = self.now()

    def _on_oil_changed(self, oil=None, **_):
        if oil is not None:
            self._oil = float(oil)
        if not self.started or self.ended:
            return
        if self._zero_t0 is not None and oil is not None and float(oil) > 0:
            self.zero_s += max(0.0, self.now() - self._zero_t0)
            self._zero_t0 = None

    def _on_shadow_appeared(self, **_):
        if self.started and not self.ended:
            self.shadows += 1

    def _on_rune_taken(self, rune_id=None, **_):
        if not self.started or self.ended or rune_id is None:
            return
        self.runes_taken.append(str(rune_id))
        self._see("rune", rune_id)

    def _on_purchase(self, kind=None, id=None, cost=0, **_):     # noqa: A002 (gögn atburðar)
        if self.started and not self.ended:
            self.purchases.append([kind, id, int(cost or 0)])

    def _on_run_ended(self, result=None, time_s=None, silver=None, biome=None, **_):
        if not self.started or self.ended:
            return
        t = self.now()
        if time_s is not None:
            t = max(t, float(time_s))
        self.result = result
        self.time_s = float(time_s) if time_s is not None else t
        self.silver_end = int(silver) if silver is not None else None
        ctx = getattr(self.run, "ctx", None)
        if ctx is not None and hasattr(ctx, "silver"):
            self.silver_run = int(ctx.silver)
        if biome is not None:
            self.biome_reached = max(self.biome_reached, int(biome))
        self._close_fight(t, done=False)
        self._close_boss(t, defeated=False)
        self._close_floor(t, None)
        if self._zero_t0 is not None:
            self.zero_s += max(0.0, t - self._zero_t0)
            self._zero_t0 = None
        self.ended = True

    # ── Úttak ─────────────────────────────────────
    def to_dict(self):
        """Mælikvarðar runsins (kafli 8.4), JSON-hæfir; lyklar hæða eru strengir."""
        t_end = self.time_s if self.time_s is not None else self.now()
        floors = {}
        for b, rec in sorted(self.floors.items()):
            t = rec["t"] if rec["t"] is not None else t_end - rec["t0"]
            floors[str(b)] = {"t": _r(t), "oil_in": _r(rec["oil_in"], 1),
                              "oil_stairs": _r(rec["oil_stairs"], 1)}
        fights = list(self.fights)
        if self._fight is not None:
            f = self._fight
            fights.append({"b": f["b"], "i": f["i"], "type": f["type"],
                           "t": _r(t_end - f["t0"]), "hp": int(f["hp"]), "done": False})
        bosses = {}
        for bid, rec in self.bosses.items():
            t = rec["t"] if rec["t"] is not None else t_end - rec["t0"]
            fight_s = rec["fight_s"]
            if fight_s is None:
                ie = rec.get("intro_end")
                fight_s = t_end - ie if ie is not None else None
            bosses[bid] = {"b": rec["b"], "t": _r(t), "fight_s": _r(fight_s),
                           "intro_s": _r(rec["intro_end"] - rec["t0"])
                           if rec.get("intro_end") is not None else None,
                           "phase": int(rec["phase"]), "defeated": bool(rec["defeated"]),
                           "hp": int(rec["hp"])}
        zero_s = self.zero_s
        if self._zero_t0 is not None:
            zero_s += max(0.0, t_end - self._zero_t0)
        return {
            "mformat": FORMAT,
            "weapon": self.weapon, "seed": self.seed,
            "result": self.result, "time_s": _r(t_end),
            "biome_start": self.biome_start, "biome_reached": int(self.biome_reached),
            "silver_end": self.silver_end, "silver_run": self.silver_run,
            "death": dict(self.death) if self.death is not None else None,
            "floors": floors,
            "fights": fights,
            "bosses": bosses,
            "hp": {"total": int(self.hp_total), "source": dict(sorted(self.hp_source.items())),
                   "floor_source": {str(b): dict(sorted(v.items()))
                                    for b, v in sorted(self.hp_floor_source.items())},
                   "room": dict(sorted(self.hp_room.items()))},
            "dmg": dict(sorted(self.dmg.items())),
            "kills": dict(sorted(self.kills.items())),
            "oil": {"samples": list(self.oil_samples), "zero_s": _r(zero_s),
                    "zero_n": int(self.zero_n), "shadow": int(self.shadows),
                    "stairs": list(self.oil_stairs)},
            "use": dict(self.use),
            "rooms": {"entered": int(self.rooms_entered), "cleared": int(self.rooms_cleared)},
            "runes": {"offered": [list(o) for o in self.runes_offered],
                      "taken": list(self.runes_taken), "forced": list(self.runes_forced)},
            "staves": {"offered": [list(o) for o in self.staves_offered],
                       "taken": list(self.staves_taken)},
            "events": list(self.events_seen),
            "purchases": [list(p) for p in self.purchases],
            "seen": {k: list(v) for k, v in self.seen.items()},
        }


# ══ Viðbragðstími ═════════════════════════════════
def input_signature(inp):
    """Inntökin sem eru niðri (lyklar og músartakkar) í InputManager."""
    return frozenset(getattr(inp, "_down", ()) or ())


def warnings_near(run, radius_px=REACTION_RADIUS_PX):
    """{id(viðvörun): viðvörun} fyrir hverja viðvörun í telegraph á sýnilegu tile innan
    radius_px frá Sunnu: árásarform CollisionSystem (damage > 0) og `warning` vera.
    Hlutirnir sjálfir fylgja, svo id endurnýtist ekki meðan þeir eru geymdir."""
    player = getattr(run, "player", None)
    floor = getattr(run, "floor", None)
    if player is None or floor is None:
        return {}
    visible = getattr(run, "visible", None) or ()
    see_all = bool(getattr(run, "see_all", False))
    tile_at = floor.tile_at
    px, py = float(player.pos.x), float(player.pos.y)
    r2 = float(radius_px) * float(radius_px)
    out = {}

    def near(a):
        pos = a.pos
        dx, dy = float(pos.x) - px, float(pos.y) - py
        if dx * dx + dy * dy > r2:
            return False
        return see_all or tile_at(pos) in visible

    collision = getattr(run, "collision", None)
    for a in getattr(collision, "attacks", ()) or ():
        if getattr(a, "phase", None) != "telegraph" or (getattr(a, "damage", 0) or 0) <= 0:
            continue
        if near(a):
            out[id(a)] = a
    for e in getattr(run, "enemies", ()) or ():
        w = getattr(e, "warning", None)
        if w is None or getattr(w, "phase", None) != "telegraph":
            continue
        if not getattr(e, "alive", True) or getattr(e, "dead", False):
            continue
        if near(w):
            out[id(w)] = w
    return out


class ReactionMeter:
    def __init__(self, radius_px=REACTION_RADIUS_PX, max_ms=REACTION_MAX_MS):
        self.radius_px = float(radius_px)
        self.max_ms = float(max_ms)
        self.t_ms = 0.0
        self.samples = []
        self._active = {}
        self._pending = None
        self._sig = None

    def pause(self):
        """Yfirlag eða Sunna dauð: viðvörun sem beið fellur niður."""
        self._pending = None
        self._active = {}

    def update(self, run, inp, dt):
        """Eitt skref eða rammi (dt í s): fyrst inntakið (svar við eldri viðvörun), svo nýjar
        viðvaranir (birtast í þessum ramma; svar kemur í síðari ramma)."""
        self.t_ms += float(dt) * 1000.0
        sig = input_signature(inp)
        changed = (self._sig is not None and sig != self._sig) or bool(
            getattr(inp, "_pressed", None)) or bool(getattr(inp, "_released", None))
        self._sig = sig
        if self._pending is not None:
            if changed:
                self.samples.append(self.t_ms - self._pending)
                self._pending = None
            elif self.t_ms - self._pending > self.max_ms:
                self._pending = None
        current = warnings_near(run, self.radius_px)
        if self._pending is None and any(k not in self._active for k in current):
            self._pending = self.t_ms
        self._active = current

    def median(self):
        m = median(self.samples)
        return None if m is None else round(m, 1)


__all__ = ["EVENTS", "FORMAT", "REACTION_MAX_MS", "REACTION_RADIUS_PX", "ReactionMeter",
           "RunMetrics", "median", "warnings_near"]
