"""Spilunarskráin (v3 · V27; PLAN-V3.md V27, færð úr V44): ein JSON-lína á run leikmannsins.

Við lok hvers runs í leið leikmannsins (`Game.play()`, V18) bætist ein lína við
`<log_dir()>/runs.jsonl` (`core/paths.py`, V08): `RunMetrics.to_dict()` (`core/metrics.py`)
auk `source: "human"`, `mode` (`"normal"` eða `"seed"`, V44: `game.run_mode` þegar runið
byrjaði), `replay` (V44: nafn endurspilunarskrár runsins, `core/replay.py`, eða None),
`reaction_ms` (miðgildi viðbragðstímans, `ReactionMeter`), `reaction_n`, `gating` og `date`.
Mest `MAX_LINES` línur; elstu fara. Allt er á vél notandans; ekkert er sent.

- `enabled(game)`: `SOLHVORF_NO_RECORD=1` slekkur alltaf. Annars `game.record`: `None` = á
  aðeins í glugga (aldrei headless: `--smoke`, `--play`, `--benchmark` og próf fara ekki
  gegnum `Game.play()` í glugga); `True` = á (próf); `False` = af.
- `setting_on(game)` (V44): stillingin „Skrá spilun“ (`settings.record`, sjálfgefið True).
  Af: hvorki lína hér né endurspilun (lesið þegar línan er skrifuð).
- `attach(game, path=None) -> Recorder | None`: `Game.play()` kallar á þetta einu sinni á
  undan lykkjunni og `recorder.frame()` eftir hvern ramma. Recorder gerist áskrifandi án
  eiganda (scope runsins tekur hann ekki með sér) og skrifar línuna í `run_ended`.
- `append_line(path, line, max_lines)`: bætir línu aftast; fari fjöldinn yfir max_lines er
  skráin skrifuð aftur með nýjustu línunum (bráðabirgðaskrá og `os.replace`).

Mæling eða skrif sem bregðast fella aldrei leikinn (viðvörun í log `solhvorf.playlog`).
Flytur hvorki inn pygame né `solhvorf.sim`.
"""

import json
import logging
import os
from datetime import datetime

from . import paths
from .metrics import ReactionMeter, RunMetrics

FILE_NAME = "runs.jsonl"
MAX_LINES = 1000
ENV_NO_RECORD = "SOLHVORF_NO_RECORD"
SOURCE_HUMAN = "human"
MODE_NORMAL = "normal"
FORMAT = 1
TMP_SUFFIX = ".tmp"
RUN_STATE = "RunState"
SETTING_RECORD = "record"               # ── V44 ── settings.record („Skrá spilun“)

log = logging.getLogger("solhvorf.playlog")


def log_path():
    return os.path.join(paths.log_dir(), FILE_NAME)


def disabled_by_env():
    value = os.environ.get(ENV_NO_RECORD, "")
    return value.strip() not in ("", "0")


def enabled(game):
    if disabled_by_env():
        return False
    record = getattr(game, "record", None)
    if record is None:
        return not bool(getattr(game, "headless", True))
    return bool(record)


def setting_on(game):
    """── V44 ── stillingin „Skrá spilun“ (settings.record; vantar → True)."""
    save = getattr(game, "save_data", None)
    settings = save.get("settings") if isinstance(save, dict) else None
    if not isinstance(settings, dict):
        return True
    return bool(settings.get(SETTING_RECORD, True))


def attach(game, path=None):
    """Recorder fyrir lykkju leikmannsins, eða None ef skráin er af."""
    if not enabled(game):
        return None
    try:
        return Recorder(game, path)
    except Exception as exc:            # pragma: no cover - mæling fellir aldrei leikinn
        log.warning("Spilunarskráin fór ekki í gang: %r", exc)
        return None


def read_lines(path):
    """Línurnar í skránni (dict); ólæsilegar línur sleppt."""
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for raw in fh:
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    out.append(json.loads(raw))
                except ValueError:
                    continue
    except OSError:
        return []
    return out


def append_line(path, line, max_lines=MAX_LINES):
    """Lína aftast í skrána; mest max_lines (elstu fara). Skilar True ef tókst."""
    text = json.dumps(line, ensure_ascii=False)
    try:
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        existing = []
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as fh:
                existing = [ln.rstrip("\n") for ln in fh if ln.strip()]
        if len(existing) + 1 <= max_lines:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(text + "\n")
            return True
        keep = (existing + [text])[-max_lines:]
        tmp = path + TMP_SUFFIX
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write("\n".join(keep) + "\n")
        os.replace(tmp, path)
        return True
    except OSError as exc:
        log.warning("Spilunarskráin var ekki skrifuð (%s): %r", path, exc)
        return False


def find_run(game):
    """Efsta RunState í stafla leiksins (eftir heiti klasans: flytur ekki inn states)."""
    stack = getattr(game, "stack", None)
    for state in reversed(list(getattr(stack, "states", ()) or ())):
        if type(state).__name__ == RUN_STATE:
            return state
    return None


class Recorder:
    def __init__(self, game, path=None, max_lines=MAX_LINES):
        self.game = game
        self.path = path or log_path()
        self.max_lines = int(max_lines)
        self.metrics = RunMetrics(game.events, safe=True)
        self.meter = ReactionMeter()
        self.run = None
        self.mode = MODE_NORMAL         # ── V44 ── game.run_mode þegar runið byrjaði
        self.lines = 0
        self.broken = False
        bus = game.events
        # Á eftir RunMetrics: run_started núllstillir mælinguna á undan, og run_ended er
        # komið inn í hana þegar línan er skrifuð.
        bus.subscribe("run_started", self._on_run_started)
        bus.subscribe("run_ended", self._on_run_ended)

    def close(self):
        bus = getattr(self.game, "events", None)
        if bus is not None:
            bus.unsubscribe("run_started", self._on_run_started)
            bus.unsubscribe("run_ended", self._on_run_ended)
        self.metrics.close()

    def _on_run_started(self, **_):
        try:
            self.run = find_run(self.game)
            self.mode = getattr(self.game, "run_mode", None) or MODE_NORMAL     # ── V44 ──
            self.metrics.bind(self.run)
            self.meter = ReactionMeter()
        except Exception as exc:        # pragma: no cover
            self._fail(exc)

    def frame(self):
        """Eftir hvern ramma Game.play(): yfirlög, lýsissýni og viðbragðstími."""
        run = self.run
        if run is None or self.broken:
            return
        try:
            game = self.game
            top = game.stack.top
            self.metrics.watch(top, run)
            player = getattr(run, "player", None)
            if top is run and player is not None and not player.dead \
                    and getattr(run, "floor", None) is not None:
                self.meter.update(run, game.input, getattr(game, "frame_dt", 0.0) or 0.0)
                self.metrics.sample(run)
            else:
                self.meter.pause()
        except Exception as exc:        # pragma: no cover - mæling fellir aldrei leikinn
            self._fail(exc)

    def _fail(self, exc):
        self.broken = True
        log.warning("Mæling runsins brást: %r", exc)

    def line(self):
        out = {"format": FORMAT, "source": SOURCE_HUMAN, "mode": self.mode,
               "date": datetime.now().replace(microsecond=0).isoformat(),
               "gating": bool(getattr(self.game, "gating", False))}
        out.update(self.metrics.to_dict())
        out["reaction_ms"] = self.meter.median()
        out["reaction_n"] = len(self.meter.samples)
        # ── V44 ── nafn endurspilunarskrár runsins (skrifuð á undan, í sama run_ended)
        rec = getattr(self.game, "replay_recorder", None)
        out["replay"] = getattr(rec, "last_name", None) if rec is not None else None
        return out

    def _on_run_ended(self, **_):
        if not self.metrics.ended:
            return
        if not setting_on(self.game):           # ── V44 ── „Skrá spilun“ af
            self.run = None
            return
        try:
            if append_line(self.path, self.line(), self.max_lines):
                self.lines += 1
        except Exception as exc:        # pragma: no cover
            log.warning("Spilunarskráin var ekki skrifuð: %r", exc)
        self.run = None


__all__ = ["ENV_NO_RECORD", "FILE_NAME", "MAX_LINES", "Recorder", "append_line", "attach",
           "enabled", "find_run", "log_path", "read_lines", "setting_on"]
