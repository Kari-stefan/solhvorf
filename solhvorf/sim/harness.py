"""Sim: eitt run heiðarlega botsins án teikningar (v3 · V17; V27: mælingar).

`Sim(seed, weapon, skill, biome=1, garments="none", start="run", audio=True,
max_minutes=40, veteran=False, runes=(), gating=None, metrics=True, save=None)`:

- Býr til `Game(headless=True, save_path=None, audio=audio)` (vistun aðeins í minni; hljóð
  á dummy-rekli eins og `--smoke`) og byrjar run beint án baðstofu eins og `new_run`
  (`solhvorf/scenes/base.py`). `garments="all"`: hver flík á hámarki í vistuninni í minni.
  `veteran=True`: eitt lokið run (`run_started`, svo `run_ended` með `result="death"` á 1.
  hæð, gegnum `StatsTracker` eins og í leiknum) áður en keyrslan hefst.
- `start="hall"` (aðeins próf): Boss-salurinn eftir F10-leiðinni (`RunState._debug_boss`) við
  uppsetningu; debug-köllin eru talin frá og með lokum uppsetningar (eiga að vera 0).
- Stígur með `Game.advance_logic(events)` (V06; `draw=True` í `step` notar `step_frame`).
  Tími er talinn í skrefum (`FIXED_DT`); engin veggklukka nema í `wall_s`.
- Invariants V06 í collect-ham á 10 skrefa fresti; `watchdog`- og `enemy_returned`-atburðir
  taldir; `events_sha1` yfir (skref, heiti, gögn) allra atburða á EventBus, sama snið og
  `tools/v3/trace_hash.py`.
- Festa: 60 s án framvindu (damage gefið, nýtt herbergi, herbergi hreinsað, pickup, tunna
  opnuð, ný hæð, eldstæði kveikt) endar runið sem `stuck` með `stuck_reason`; sama yfirlag efst í 10 s:
  `yfirlag`. Yfir `max_minutes`: `timeout`. Exception: `error`.

`Sim.run() -> dict` (JSON-línan, `format` 1). Botinn breytir engu í leiknum: hann les aðeins
`perception.snapshot` og gefur inntak gegnum `Action.to_events`.

V27 (PLAN-V3.md, V27):
- `runes`: rúnir gefnar við upphaf runs eins og þær væru valdar í rúnavali
  (`RunState.take_rune`, á undan fyrsta flush); þvinguð rún.
- `gating=True`: hlið V21 á (`Game(gating=True)`), eins og nýr leikmaður sér leikinn
  (`--fresh`). `None`: eins og `Game` (af í headless).
- `metrics=True`: `RunMetrics` (`solhvorf/core/metrics.py`) hlustar frá upphafi runsins;
  `sample(run)` á 60 skrefa fresti, `watch` og viðbragðsmælirinn (`ReactionMeter`) í hverju
  skrefi. Línan fær `metrics` (`RunMetrics.to_dict()` og `reaction_ms`), `gating` og `runes`.
- `save` (dict, `tools/balance.py campaign`): vistunin sem runið byrjar á (afrit; sett Á
  STAÐNUM í vistun leiksins eins og „Eyða vistun“ gerir, svo hlustendur haldi tilvísunum);
  `Sim.save_data()` skilar vistuninni eftir runið. `run_with_save(...)` -> (lína, vistun).

V47 (PLAN-V3.md, V47; nýjar valkvæðar breytur aftast):
- `overrides` ({slóð: gildi}, `solhvorf/sim/overrides.py`): beitt í `setup` og skilað í
  `finish` (próf í sama ferli). `run_one(overrides=...)` (undirferli mælinga) setur
  `SOLHVORF_OVERRIDES` og beitir þeim ÁÐUR en leikurinn er fluttur inn
  (`overrides.install`), svo gildi sem eru afrituð við innflutning breytist líka.
- `skammdegi=N`: runið á Skammdegi-stigi N (`world/skammdegi.force` á vistunina í minni,
  eins og `--smoke --skammdegi N`, V26).
- `boss_floor`: hæðin sem `boss` er þvingaður á (sjálfgefið `biome`, eins og V34).
- Línan fær `overrides` ({} ef engar) og `skammdegi` (0 ef ekkert).
"""

import copy
import hashlib
import random
import time
import traceback

from ..config import BOSSES, FIXED_DT, GARMENTS, WEAPONS    # ── V34 ── BOSSES
from ..core.metrics import ReactionMeter, RunMetrics
from ..core.rng import mix_seed

FORMAT = 1
STEPS_PER_S = int(round(1.0 / FIXED_DT))
INVARIANT_EVERY = 10
STUCK_S = 60
OVERLAY_STUCK_S = 10
END_GRACE_STEPS = 400           # skref eftir dauða/sigur þar til run_ended berst
BOT_SEED_BASE = 97
BOT_SEED_SKILL = 16
SOUND_KEYS = ("snuff", "petrify", "boss_phase", "crit")
# ── v3-b6 ── barrel_opened: lýsistunna gefur lýsi beint (enginn pickup_taken), og botinn
# sem gengur hæðina á enda að tunnum taldist fastur (herferð 11000, run 10)
PROGRESS = ("room_cleared", "pickup_taken", "floor_entered", "boss_phase", "boss_defeated",
            "barrel_opened")
RESULTS = ("victory", "death", "stuck", "timeout", "error")
STUCK_REASONS = ("vera_utan_herbergis", "boss_utan_salar", "engin_leid", "yfirlag", "botinn")
BOSS_MARGIN_PX = 16
VIOLATIONS_KEEP = 5
VETERAN_SEED = 1
VETERAN_TIME_S = 120.0


def bot_seed(seed, skill, weapon):
    """mix_seed(seed, 97 + 16 · i_skill + i_weapon): slembi botsins, ótengt leiknum."""
    from .bot import SKILL_ORDER
    i_skill = SKILL_ORDER.index(skill) if skill in SKILL_ORDER else 0
    weapons = list(WEAPONS)
    i_weapon = weapons.index(weapon) if weapon in weapons else 0
    return mix_seed(seed, BOT_SEED_BASE + BOT_SEED_SKILL * i_skill + i_weapon)


def _fmt(event, step, data):
    parts = [str(step), event]
    for k in sorted(data):
        v = data[k]
        if isinstance(v, bool) or v is None or isinstance(v, (int, str)):
            parts.append("%s=%s" % (k, v))
        elif isinstance(v, float):
            parts.append("%s=%.4f" % (k, v))
        elif hasattr(v, "x") and hasattr(v, "y"):
            parts.append("%s=%.3f,%.3f" % (k, v.x, v.y))
    return "|".join(parts).encode("utf-8")


def _load_save(game, data):
    """V27: vistunin `data` (afrit) í vistun leiksins Á STAÐNUM (dict .clear() + .update(),
    listi [:]), eins og `states/settings.reset_save_data`, svo MetaProgression,
    StatsTracker, AchievementManager og UnlockManager haldi tilvísunum sínum."""
    target = game.save_data
    for key, value in copy.deepcopy(data).items():
        current = target.get(key)
        if isinstance(current, dict) and isinstance(value, dict):
            current.clear()
            current.update(value)
        elif isinstance(current, list) and isinstance(value, list):
            current[:] = value
        else:
            target[key] = value


class Sim:
    def __init__(self, seed, weapon, skill, biome=1, garments="none", start="run",
                 audio=True, max_minutes=40, veteran=False, runes=(), gating=None,
                 metrics=True, save=None, boss=None,
                 practice=None,  # ── V49 ── (á undan V47-breytunum: test_v47 festir þær aftast)
                 overrides=None, skammdegi=None, boss_floor=None):
        self.seed = int(seed)
        self.weapon = weapon
        self.skill = skill
        self.biome = int(biome)
        self.garments = garments
        self.start = start
        self.audio = bool(audio)
        self.max_minutes = float(max_minutes)
        self.veteran = bool(veteran)
        # ── V27 ──
        self.runes = tuple(runes or ())
        self.gating = gating
        self.metrics_on = bool(metrics)
        self.save = save
        self.boss = boss                    # ── V34 ── þvingaður Boss á hæð self.biome
        # ── V49 ── æfing (solhvorf/practice.py): seed, vopn, hæð og hlið eftir SPEC
        self.practice = None
        if practice is not None:
            from ..practice import Practice
            self.practice = Practice.for_sim(practice, self)
        # ── V47 ── yfirskriftir, Skammdegi-stig og hæð þvingaða Bossins
        self.overrides = dict(overrides or {})
        self.skammdegi = int(skammdegi or 0)
        self.boss_floor = int(boss_floor) if boss_floor else None
        self._undo = None
        self.metrics = None
        self.meter = None
        self.game = None
        self.run_state = None
        self.bot = None
        self.memory = None
        self.inv = None
        self.steps = 0
        self.result = None
        self.stuck_reason = None
        self.error = None
        self.debug_calls = 0
        self.watchdog = 0
        self.enemy_returned = 0
        self.hp_lost = 0
        self.kills = 0
        self.killed_by = None
        self.last_hit_by = None
        self.bosses = {}
        self.biome_reached = self.biome
        self.start_stats = None
        self.rooms_entered = set()
        self.violations = []            # fyrstu brotin: "id s<skref> h<hæð>: lýsing"
        self._sha = hashlib.sha1()
        self._progress_step = 0
        self._overlay_key = None
        self._overlay_step = 0
        self._ended = None
        self._end_step = None
        self._wall0 = None
        self._closed = False
        self._counting = False

    # ── Uppsetning ────────────────────────────────
    def setup(self):
        from ..game import Game
        from ..qa.invariants import MODES, Invariants
        from ..states.run import RunState
        from .bot import Bot
        from .perception import Memory
        self._wall0 = time.perf_counter()
        if self.overrides:                  # ── V47 ── á undan Game (og RunState)
            from . import overrides as _ov
            self._undo = _ov.apply(self.overrides)
        game = self.game = Game(headless=True, save_path=None, audio=self.audio,
                                gating=self.gating)
        self._boot(game)
        if self.save is not None:           # ── V27 ── campaign: vistun fyrra runs
            _load_save(game, self.save)
        if self.garments == "all":
            levels = game.save_data["meta"]["garments"]
            for gid, spec in GARMENTS.items():
                levels[gid] = len(spec["costs"])
        if self.veteran:
            self._veteran(game)
        if self.skammdegi:                  # ── V47 ── eins og --smoke --skammdegi N (V26)
            from ..world import skammdegi as _sk
            _sk.force(game.save_data, self.skammdegi)
        st = game.save_data["stats"]
        self.start_stats = (int(st.get("runs_started", 0)), len(game.save_data["run_history"]))
        self.inv = Invariants(game, modes={rid: "collect" for rid in MODES}, draw=False)
        self._hook_events(game)
        if self.metrics_on:                 # ── V27 ── á undan run_started
            self.metrics = RunMetrics(game.events)
            self.meter = ReactionMeter()
        run = self.run_state = RunState(game)
        if self.metrics is not None:
            self.metrics.bind(run)
        if self.practice is not None:       # ── V49 ── æfingaleiðin (Practice.restart)
            self.practice.install(game)
            self.practice.restart(game, run=run)
        else:
            game.stack.switch(run, seed=self.seed, biome_index=self.biome, weapon=self.weapon,
                              forced_boss=({self.boss_floor or self.biome: self.boss}   # V34, V47
                                           if self.boss else None))
        for rune_id in self.runes:          # ── V27 ── þvinguð rún, eins og valin í rúnavali
            run.take_rune(rune_id)
        game.fx.clear()
        game.events.flush()
        if self.metrics is not None:
            self.metrics.runes_forced = list(self.runes)
        if self.start == "hall":
            run._debug_boss()           # aðeins próf: F10-leiðin við uppsetningu
        self._count_debug(run)
        self.memory = Memory()
        self.bot = Bot(self.skill, self.weapon, random.Random(bot_seed(self.seed, self.skill,
                                                                        self.weapon)))
        self._counting = True
        return self

    @staticmethod
    def _boot(game):
        """BootState til enda án inntaks og án teikningar (sprites og, ef hljóðið er virkt,
        öll hljóð), eins og `--smoke` gerir á undan fyrsta runi."""
        from ..game import SMOKE_BOOT_MAX_STEPS
        from ..states.boot import BootState
        boot = BootState(game)
        game.stack.switch(boot, on_done=lambda: None)
        for _ in range(SMOKE_BOOT_MAX_STEPS):
            if boot.done:
                break
            game.advance_logic([])
        game.accumulator = 0.0
        game.stack.clear()
        game.running = True

    def _veteran(self, game):
        """Eitt lokið run áður en keyrslan hefst (G1.5): StatsTracker skráir það eins og í
        leiknum (runs_started = 1, ein færsla í run_history: death á 1. hæð)."""
        bus = game.events
        bus.emit("run_started", weapon=self.weapon, seed=VETERAN_SEED)
        bus.flush()
        bus.emit("run_ended", result="death", time_s=VETERAN_TIME_S, silver=0, biome=1)
        bus.flush()

    def _count_debug(self, run):
        """Öll debug_*/_debug_*-köll RunState eftir uppsetningu eru talin (eiga að vera 0)."""
        sim = self
        for name in dir(type(run)):
            if not (name.startswith("debug_") or name.startswith("_debug_")):
                continue
            fn = getattr(run, name, None)
            if not callable(fn):
                continue

            def wrap(*a, _fn=fn, **kw):
                if sim._counting:
                    sim.debug_calls += 1
                return _fn(*a, **kw)
            setattr(run, name, wrap)

    def _hook_events(self, game):
        bus = game.events
        emit = bus.emit
        sim = self

        def rec(event, **data):
            sim._sha.update(_fmt(event, sim.steps, data))
            sim._observe(event, data)
            return emit(event, **data)
        bus.emit = rec

    def _observe(self, event, data):
        run = self.run_state
        if event == "damage_dealt":
            target = data.get("target")
            if run is not None and target is not run.player and (data.get("amount") or 0) > 0:
                self._progress_step = self.steps
                boss = run.boss
                if boss is not None and target is boss:
                    rec = self.bosses.get(boss.boss_id)
                    if rec is not None:
                        rec["damage"] += int(data.get("amount") or 0)
        elif event in PROGRESS:
            self._progress_step = self.steps
            if event == "floor_entered":
                if run is not None:
                    self.biome_reached = max(self.biome_reached, int(run.ctx.biome_index))
            elif event == "boss_phase":
                rec = self.bosses.get(data.get("boss_id"))
                if rec is not None:
                    rec["phase_max"] = max(rec["phase_max"], int(data.get("phase") or 1))
            elif event == "boss_defeated":
                rec = self.bosses.get(data.get("boss_id"))
                if rec is not None:
                    rec["defeated"] = True
        elif event == "room_entered":
            key = (run.ctx.biome_index if run is not None else 0, data.get("index"))
            if key not in self.rooms_entered:
                self.rooms_entered.add(key)
                self._progress_step = self.steps
        elif event == "brazier_changed" and data.get("lit"):
            self._progress_step = self.steps
        elif event == "boss_started":
            bid = data.get("boss_id")
            self.bosses.setdefault(bid, {"phase_max": 1, "defeated": False, "damage": 0})
            self._progress_step = self.steps
        elif event == "player_hit":
            self.hp_lost += int(data.get("amount") or 0)
            self.last_hit_by = data.get("source_id")
        elif event == "player_died":
            self.killed_by = data.get("source_id") or self.last_hit_by
        elif event == "enemy_killed":
            if data.get("enemy_id") not in self.bosses and data.get("enemy_id") not in (
                    tuple(BOSSES)):                 # ── V34 ── allir Bossar, líka varabossar
                self.kills += 1
        elif event == "watchdog":
            self.watchdog += 1
        elif event == "enemy_returned":
            self.enemy_returned += 1
        elif event == "run_ended" and self._counting:
            self._ended = data.get("result")

    # ── Keyrslan ──────────────────────────────────
    @property
    def events_sha1(self):
        """sha1 yfir (skref, heiti, gögn) allra atburða hingað til."""
        return self._sha.hexdigest()

    @property
    def max_steps(self):
        return int(self.max_minutes * 60 * STEPS_PER_S)

    def step(self, draw=False):
        """Eitt skref: skynjun (ef botinn vill), ákvörðun, inntak og leikurinn. Skilar
        True meðan runið heldur áfram."""
        if self.result is not None:
            return False
        from ..qa.invariants import find_run
        from .perception import snapshot
        game, run = self.game, self.run_state
        top = game.stack.top
        bot = self.bot
        snap = None
        if top is not run or bot.wants_snapshot(self.steps):
            if find_run(game) is run:
                snap = snapshot(run, self.skill, memory=self.memory, game=game, step=self.steps)
        action = bot.decide(snap)
        events = action.to_events(run.camera)
        if draw:
            game.step_frame(FIXED_DT, events)
        else:
            game.advance_logic(events)
            if len(game.stack) == 0:
                game.running = False
        self.steps += 1
        if self.metrics is not None:        # ── V27 ──
            self._measure(run)
        if self.steps % INVARIANT_EVERY == 0:
            n = len(self.inv.collected)
            self.inv.after_step(self.steps)
            for v in self.inv.collected[n:]:
                if len(self.violations) < VIOLATIONS_KEEP:
                    self.violations.append("%s s%d h%d: %s" % (
                        v.id, self.steps, run.ctx.biome_index, v.msg))
        self._check_end(top)
        return self.result is None

    def _measure(self, run):
        """V27: yfirlög og innkoma (hvert skref), viðbragðstími meðan runið er efst og
        Sunna lifir, lýsissýni á 60 skrefa fresti."""
        game = self.game
        top = game.stack.top
        self.metrics.watch(top, run)
        player = run.player
        if top is run and player is not None and not player.dead and run.floor is not None:
            self.meter.update(run, game.input, FIXED_DT)
        else:
            self.meter.pause()
        if self.steps % STEPS_PER_S == 0:
            self.metrics.sample(run)

    def _check_end(self, top_before):
        game, run = self.game, self.run_state
        if self._ended is not None:
            self.result = "victory" if self._ended == "victory" else (
                "death" if self._ended == "death" else self._ended)
            return
        player = run.player
        if player is not None and player.dead:
            if self._end_step is None:
                self._end_step = self.steps
            elif self.steps - self._end_step > END_GRACE_STEPS:
                self.result = "death"
            return
        top = game.stack.top
        if top is not run and top is not None:
            if top is not self._overlay_key:
                self._overlay_key = top
                self._overlay_step = self.steps
            elif self.steps - self._overlay_step >= OVERLAY_STUCK_S * STEPS_PER_S:
                self.result, self.stuck_reason = "stuck", "yfirlag"
                return
            self._progress_step += 1        # tími í yfirlagi telst ekki til festu
        else:
            self._overlay_key = None
        if self.steps - self._progress_step >= STUCK_S * STEPS_PER_S:
            self.result = "stuck"
            self.stuck_reason = self._stuck_reason()
            return
        if self.steps >= self.max_steps:
            self.result = "timeout"

    def _stuck_reason(self):
        run = self.run_state
        director = run.director
        floor = run.floor
        if director.active and director.room is not None and floor is not None:
            for e in director.enemies:
                if not e.alive or getattr(e, "dead", False):
                    continue
                if e.enemy_id in ("sending", "skuggabaldur"):
                    continue
                if floor.room_at(e.pos) is not director.room:
                    return "vera_utan_herbergis"
        boss = run.boss
        if run.ctx.boss_fight and boss is not None and boss.alive and not boss.dead:
            x, y, w, h = run.hall_rect_px()
            m = BOSS_MARGIN_PX
            if not (x - m <= boss.pos.x <= x + w + m and y - m <= boss.pos.y <= y + h + m):
                return "boss_utan_salar"
        if self.bot is not None and self.bot.no_path:
            return "engin_leid"
        return "botinn"

    def run(self, draw=False):
        """Allt runið; skilar JSON-línunni (dict)."""
        try:
            if self.game is None:
                self.setup()
            while self.step(draw=draw):
                pass
        except Exception:
            self.result = "error"
            self.error = traceback.format_exc()[-2000:]
        return self.finish()

    def finish(self):
        """Lokar leiknum (run í gangi endar sem abandoned) og skilar JSON-línunni."""
        if not self._closed and self.game is not None:
            self._closed = True
            self._counting = False
            try:
                self.game.close()
                if self.inv is not None:
                    self.inv.finish()
            except Exception:
                if self.result is None:
                    self.result = "error"
                    self.error = traceback.format_exc()[-2000:]
            if self._undo is not None:      # ── V47 ── gildin aftur (próf í sama ferli)
                from . import overrides as _ov
                _ov.restore(self._undo)
                self._undo = None
        return self.line()

    def line(self):
        run = self.run_state
        audio = getattr(self.game, "audio", None)
        counts = getattr(audio, "counts", {}) or {}
        inv = self.inv
        time_s = float(run.ctx.time_s) if run is not None else 0.0
        out = {
            "format": FORMAT,
            "seed": self.seed, "weapon": self.weapon, "skill": self.skill,
            "biome_start": self.biome, "garments": self.garments,
            "result": self.result or "timeout",
            "stuck_reason": self.stuck_reason,
            "biome_reached": int(self.biome_reached),
            "steps": int(self.steps),
            "time_s": round(time_s, 2),
            "bosses": {bid: dict(rec) for bid, rec in self.bosses.items()},
            "hp_lost": int(self.hp_lost),
            "kills": int(self.kills),
            "sounds": {k: int(counts.get(k, 0)) for k in SOUND_KEYS},
            "invariants": int(inv.total_collected) if inv is not None else 0,
            "invariant_ids": dict(sorted(inv.counts.items())) if inv is not None else {},
            "violations": list(self.violations),
            "watchdog": int(self.watchdog),
            "enemy_returned": int(self.enemy_returned),
            "unknown_overlay": int(self.bot.policy.unknown) if self.bot is not None else 0,
            "debug_calls": int(self.debug_calls),
            "killed_by": self.killed_by if self.result == "death" else None,
            "veteran": self.veteran,
            "events_sha1": self.events_sha1,
            "wall_s": round(time.perf_counter() - (self._wall0 or time.perf_counter()), 2),
        }
        # ── V27 ── hlið, þvingaðar rúnir og mælingarnar
        out["gating"] = bool(getattr(self.game, "gating", False))
        out["runes"] = list(self.runes)
        if self.practice is not None:       # ── V49 ── æfingin (SPEC)
            out["practice"] = self.practice.spec.text()
        out["overrides"] = dict(self.overrides)         # ── V47 ──
        out["skammdegi"] = (int(getattr(run, "skammdegi_level", self.skammdegi) or 0)
                            if run is not None else self.skammdegi)
        if self.metrics is not None:
            m = self.metrics.to_dict()
            m["reaction_ms"] = self.meter.median() if self.meter is not None else None
            m["reaction_n"] = len(self.meter.samples) if self.meter is not None else 0
            out["metrics"] = m
        if self.error:
            out["error"] = self.error
        return out

    def save_data(self):
        """V27: afrit af vistun leiksins (eftir finish: runið lagt inn)."""
        if self.game is None:
            return None
        return copy.deepcopy(self.game.save_data)


def run_one(seed, weapon, skill, biome=1, garments="none", audio=True, max_minutes=40,
            veteran=False, runes=(), gating=None, metrics=True, boss=None,
            practice=None,  # ── V49 ── (á undan V47-breytunum: test_v47 festir þær aftast)
            overrides=None, skammdegi=None, boss_floor=None):
    """Eitt run í þessu ferli (play.py kallar á þetta í eigin ferli). ── V47 ──
    `overrides`: SOLHVORF_OVERRIDES og yfirskriftirnar á undan leiknum (overrides.install)."""
    if overrides:
        from . import overrides as _ov
        _ov.install(overrides)
    return Sim(seed, weapon, skill, biome=biome, garments=garments, audio=audio,
               max_minutes=max_minutes, veteran=veteran, runes=runes, gating=gating,
               metrics=metrics, boss=boss, overrides=overrides, skammdegi=skammdegi,
               boss_floor=boss_floor, practice=practice).run()      # ── V34 ── boss · ── V47 ──


def shop_options(meta):
    """V27: það sem botinn hefur efni á í baðstofunni, ódýrast fyrst: [(verð, röð, tegund,
    id)]; flík á undan vopni á sama verði, svo röð töflunnar (GARMENTS, WEAPONS)."""
    out = []
    for n, gid in enumerate(GARMENTS):
        if meta.can_buy_garment(gid):
            out.append((int(meta.garment_cost(gid)), 0, n, "garment", gid))
    for n, wid in enumerate(WEAPONS):
        if meta.can_buy_weapon(wid):
            out.append((int(WEAPONS[wid]["cost"]), 1, n, "weapon", wid))
    out.sort()
    return [(cost, order, kind, ident) for cost, order, _n, kind, ident in out]


def buy_cheapest(meta):
    """V27 (`campaign`): kaupir ódýrasta hlutinn sem botinn hefur efni á, aftur og aftur
    (MetaProgression.can_buy_garment, buy_garment, can_buy_weapon, buy_weapon), og velur
    síðasta keypta vopnið. Skilar [[tegund, id, verð]] í kauparöð."""
    bought = []
    last_weapon = None
    while True:
        options = shop_options(meta)
        if not options:
            break
        cost, _order, kind, ident = options[0]
        ok = meta.buy_garment(ident) if kind == "garment" else meta.buy_weapon(ident)
        if not ok:                          # á ekki að gerast (can_buy sagði já)
            break
        bought.append([kind, ident, cost])
        if kind == "weapon":
            last_weapon = ident
    if last_weapon is not None:
        meta.select_weapon(last_weapon)
    return bought


def all_bought(meta):
    """V27: allar flíkur á hámarki og öll vopn opin."""
    return (all(meta.garment_level(g) >= meta.garment_max(g) for g in GARMENTS)
            and all(meta.weapon_unlocked(w) for w in WEAPONS))


def run_with_save(seed, weapon, skill, save=None, biome=1, garments="none", audio=True,
                  max_minutes=40, veteran=False, runes=(), gating=None, metrics=True,
                  buy=False):
    """V27 (`tools/balance.py campaign`): eitt run á vistuninni `save`; með `buy=True`
    kaupir botinn svo í baðstofunni (`buy_cheapest`, gegnum game.meta svo `purchase`
    berist afrekum og opnunum). Skilar (lína, vistun eftir runið); línan fær `bought`."""
    sim = Sim(seed, weapon, skill, biome=biome, garments=garments, audio=audio,
              max_minutes=max_minutes, veteran=veteran, runes=runes, gating=gating,
              metrics=metrics, save=save)
    line = sim.run()
    if buy and sim.game is not None:
        try:
            line["bought"] = buy_cheapest(sim.game.meta)
            sim.game.events.flush()
        except Exception:
            line["bought_error"] = traceback.format_exc()[-2000:]
    return line, sim.save_data()


__all__ = ["FORMAT", "RESULTS", "STUCK_REASONS", "Sim", "all_bought", "bot_seed",
           "buy_cheapest", "run_one", "run_with_save", "shop_options"]

