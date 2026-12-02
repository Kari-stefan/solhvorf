"""Endurspilun (v3 · V44; PLAN-V3.md, V44): upptaka runa leikmannsins og `--replay`.

Í `core/`, ekki `sim/`: leikurinn flytur aldrei inn `solhvorf.sim` (V17).

Upptakan (`Recorder`) fylgir sömu reglu og spilunarskrá V27 (`core/playlog.py`): á AÐEINS í
`Game.play()` í glugga (`Game(record=None)`; aldrei headless, `--smoke`, `--play`,
`--benchmark`, `--scenes`, `--selfcheck` né próf, sem senda `record=True` sjálf), ekki ef
stillingin `settings.record` er af eða `SOLHVORF_NO_RECORD=1`. Hún tekur upp hvert run sem
byrjar með `Game.start_run` (dyrnar, seed-línan, „Aftur út í nóttina“), frá upphafi til
`run_ended`:

- Haus: `format` 1; `version` (`solhvorf.__version__`); `content_hash` (sha1 yfir allar töflur
  í `config` og auðkenni efnisskrárinnar; hvorki nafn né útgáfa pygame); `run` (seed,
  `biome_index` og annað sem `start_run` sendi RunState); `seed`, `biome`, `weapon`, `mode`;
  `addons` (val viðbóta, `addons.selected()`), `addons_active`, `addon_guard`, `gating`;
  `save` (afrit af `save_data` við upphaf runs) og `input` (staða InputManager þegar runið
  byrjaði: lyklar niðri, ýtt í rammanum, biðminni, mús, pinni).
- `frames`: ein færsla `[ramma_nr, skref, atburðir]` á hvern ramma með inntaki EÐA öðrum
  skrefafjölda en 1 (rammar án færslu eru eitt skref án atburða). Fyrsta færslan er afgangur
  rammans þar sem runið byrjaði: `[0, skref, None]` (`None`: aðeins skref, inntak rammans var
  þegar unnið). Atburðir eins og `Game.advance_logic` fær þá (mús í 1280 × 720 eftir vörpun
  V09), aðeins hrá gildi: `kd`/`ku` (key), `md`/`mu` (button, x, y), `mm` (x, y), `mw` (x, y),
  `q`, `fl` (WINDOWFOCUSLOST), `mn` (WINDOWMINIMIZED), stýripinni (V40): `ca` (instance_id,
  axis, value), `cb`/`cu` (instance_id, button), `cd` (device_index), `cr` (instance_id).
- Lok: `frames_total`, `steps`, `result`, `events_sha1` (aðferð V17: sha1 yfir (skref, heiti,
  gögn) allra atburða á EventBus frá upphafi runsins), `stop` (atburðurinn sem endurspilunin
  stöðvast á: `run_ended`, eða `watchdog` númer n, eða `crash`).

JSON þjappað með `zlib` í `<user_dir()>/replays/ÁÁÁÁMMDD-HHMMSS_<seed>_<result>.replay`.
Skrifað við lok runs, við hrun (`write_crash`, í `except`-grein `Game.play()` á undan
`crash.handle_crash`) og við inngrip varðhundsins (`..._watchdog.replay`; runið heldur
áfram). Mest `config.REPLAY["keep"]` (20) skrár; elstu eytt.

`python main.py --replay SKRÁ [--headless] [--until SKREF] [--screenshot PATH]` (`main`):
skilakóði 0 ef `result` og `events_sha1` passa, 2 ef þau víkja frá, 3 fyrir skemmda skrá eða
annan `version` eða `content_hash`; alltaf skýr skilaboð og ekkert traceback. Í glugga
sýnt á rauntíma; headless án teikningar og síðasti ramminn teiknaður fyrir `--screenshot`.
`--until N` stöðvar eftir N skref (prentar sha1 hingað til; skilakóði 0).

Flytur pygame aðeins inn innan falla.
"""

import copy
import hashlib
import json
import logging
import os
import zlib
from datetime import datetime

from . import paths

FORMAT = 1
DIR_NAME = "replays"
SUFFIX = ".replay"
KEEP = 20
TIME_FORMAT = "%Y%m%d-%H%M%S"
EXIT_OK, EXIT_MISMATCH, EXIT_BAD = 0, 2, 3
STOP_RUN_ENDED, STOP_WATCHDOG, STOP_CRASH = "run_ended", "watchdog", "crash"
RESULT_WATCHDOG, RESULT_CRASH = "watchdog", "crash"
MODE_NORMAL = "normal"

log = logging.getLogger("solhvorf.replay")


class ReplayError(Exception):
    """Skemmd skrá, annað snið, önnur útgáfa eða annað efni (skilakóði 3)."""


def _spec(key, default):
    from .. import config
    table = getattr(config, "REPLAY", None) or {}
    return table.get(key, default)


def _text(key):
    from .. import strings
    texts = getattr(strings, "REPLAY_CLI", None) or {}
    if key in texts:
        return texts[key]
    from ..content.packs.v44_seed import REPLAY_CLI
    return REPLAY_CLI[key]




# ── Slóðir ────────────────────────────────────────
def replay_dir():
    return os.path.join(paths.user_dir(), _spec("dir", DIR_NAME))


def list_files(folder=None):
    """Endurspilunarskrár möppunnar, elsta fyrst (raðað eftir nafni: tíminn er fremst)."""
    folder = replay_dir() if folder is None else folder
    suffix = _spec("suffix", SUFFIX)
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    return [os.path.join(folder, n) for n in sorted(names) if n.endswith(suffix)]


def prune(folder=None, keep=None):
    """Heldur `keep` nýjustu skránum; skilar slóðum sem var eytt."""
    keep = int(_spec("keep", KEEP) if keep is None else keep)
    files = list_files(folder)
    removed = []
    for path in files[:max(0, len(files) - keep)]:
        try:
            os.remove(path)
        except OSError:
            continue
        removed.append(path)
    return removed


# ── content_hash ──────────────────────────────────
def _canon(value, depth=0):
    """Gildi sem json-strengur með fastri röð (engin minnisföng: föll og klasar sem nöfn)."""
    if depth > 64:
        return "<djúpt>"
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return repr(value)
    if isinstance(value, dict):
        items = [(json.dumps(_canon(k, depth + 1), sort_keys=True), _canon(v, depth + 1))
                 for k, v in value.items()]
        items.sort(key=lambda kv: kv[0])
        return {"__d": items}
    if isinstance(value, (list, tuple)):
        return [_canon(v, depth + 1) for v in value]
    if isinstance(value, (set, frozenset)):
        return {"__s": sorted(json.dumps(_canon(v, depth + 1), sort_keys=True) for v in value)}
    name = getattr(value, "__qualname__", None) or getattr(value, "__name__", None)
    if name is not None:
        return "<%s.%s>" % (getattr(value, "__module__", "?"), name)
    return "<%s>" % type(value).__name__


def content_hash():
    """sha1 yfir allar töflur í `config` (nöfn með hástöfum) og auðkenni efnisskrárinnar
    (`REGISTRY.packs` og `REGISTRY.entries`). Hvorki nafn né útgáfa pygame."""
    from .. import config, content
    content.ensure_loaded()
    sha = hashlib.sha1()
    for name in sorted(vars(config)):
        if not name.isupper() or name.startswith("_"):
            continue
        value = getattr(config, name)
        if type(value).__name__ == "module":
            continue
        sha.update(name.encode("utf-8"))
        sha.update(json.dumps(_canon(value), sort_keys=True).encode("utf-8"))
    reg = content.REGISTRY
    ident = {"packs": list(getattr(reg, "packs", ())),
             "entries": [list(e) for e in getattr(reg, "entries", ())]}
    sha.update(json.dumps(_canon(ident), sort_keys=True).encode("utf-8"))
    return sha.hexdigest()


# ── events_sha1 (aðferð V17) ──────────────────────
def fmt_event(event, step, data):
    """Sama snið og `solhvorf/sim/harness._fmt` (V17) og `tools/v3/trace_hash.py`."""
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


class Tracer:
    """sha1 yfir (skref, heiti, gögn) allra atburða sem eru sendir á game.events frá
    `start()`; skrefið er talið frá upphafi runsins (`game.logic_steps`)."""

    def __init__(self, game):
        self.game = game
        self.sha = hashlib.sha1()
        self.base = 0
        self.bus = None
        self._orig = None
        self._had_own = False
        self.frozen = None              # sha1 þegar stöðvað (freeze)

    def start(self):
        game = self.game
        self.base = int(getattr(game, "logic_steps", 0))
        bus = self.bus = game.events
        self._had_own = "emit" in vars(bus)
        orig = self._orig = bus.emit
        tracer = self

        def emit(event, **data):
            if tracer.frozen is None:
                step = int(getattr(game, "logic_steps", 0)) - tracer.base
                tracer.sha.update(fmt_event(event, step, data))
            return orig(event, **data)
        self._wrapper = emit
        bus.emit = emit
        return self

    @property
    def steps(self):
        return int(getattr(self.game, "logic_steps", 0)) - self.base

    def hexdigest(self):
        return self.frozen if self.frozen is not None else self.sha.hexdigest()

    def freeze(self):
        if self.frozen is None:
            self.frozen = self.sha.hexdigest()
        return self.frozen

    def stop(self):
        bus = self.bus
        if bus is None:
            return
        if vars(bus).get("emit") is self._wrapper:
            if self._had_own:
                bus.emit = self._orig
            else:
                del bus.emit
        self.bus = None


# ── Inntak: atburðir og staða InputManager ────────
_TYPES = {}


def _types():
    """{tegund pygame: kóði} og öfugt (búið til einu sinni, eftir að pygame er komið inn)."""
    if not _TYPES:
        import pygame
        from . import pad
        pairs = [("kd", pygame.KEYDOWN), ("ku", pygame.KEYUP),
                 ("md", pygame.MOUSEBUTTONDOWN), ("mu", pygame.MOUSEBUTTONUP),
                 ("mm", pygame.MOUSEMOTION), ("mw", pygame.MOUSEWHEEL),
                 ("q", pygame.QUIT), ("fl", pygame.WINDOWFOCUSLOST),
                 ("mn", pygame.WINDOWMINIMIZED),
                 ("ca", pad.AXIS_MOTION), ("cb", pad.BUTTON_DOWN), ("cu", pad.BUTTON_UP),
                 ("cd", pad.DEVICE_ADDED), ("cr", pad.DEVICE_REMOVED)]
        _TYPES["enc"] = {t: code for code, t in pairs if t != -1}
        _TYPES["dec"] = {code: t for code, t in pairs if t != -1}
    return _TYPES


def _i(v):
    try:
        return int(round(float(v)))
    except (TypeError, ValueError):
        return 0


def encode_event(ev):
    """Hrá gildi atburðar sem skipta inntakið máli (listi), eða None (annað)."""
    code = _types()["enc"].get(ev.type)
    if code is None:
        return None
    if code in ("kd", "ku"):
        return [code, _i(getattr(ev, "key", 0))]
    if code in ("md", "mu"):
        pos = getattr(ev, "pos", None)
        if pos is None:
            return [code, _i(getattr(ev, "button", 0))]
        return [code, _i(getattr(ev, "button", 0)), _i(pos[0]), _i(pos[1])]
    if code == "mm":
        pos = getattr(ev, "pos", (0, 0))
        return [code, _i(pos[0]), _i(pos[1])]
    if code == "mw":
        return [code, _i(getattr(ev, "x", 0)), _i(getattr(ev, "y", 0))]
    if code in ("q", "fl", "mn"):
        return [code]
    if code == "ca":
        return [code, _i(getattr(ev, "instance_id", 0)), _i(getattr(ev, "axis", 0)),
                _i(getattr(ev, "value", 0))]
    if code in ("cb", "cu"):
        return [code, _i(getattr(ev, "instance_id", 0)), _i(getattr(ev, "button", 0))]
    if code == "cd":
        return [code, _i(getattr(ev, "device_index", 0))]
    if code == "cr":
        return [code, _i(getattr(ev, "instance_id", 0))]
    return None


def encode_events(events):
    out = []
    for ev in events or ():
        enc = encode_event(ev)
        if enc is not None:
            out.append(enc)
    return out


def decode_event(item):
    import pygame
    code = item[0]
    t = _types()["dec"].get(code)
    if t is None:
        raise ReplayError("atburður %r" % (code,))
    v = list(item[1:])
    if code in ("kd", "ku"):
        return pygame.event.Event(t, key=int(v[0]), mod=0)
    if code in ("md", "mu"):
        if len(v) >= 3:
            return pygame.event.Event(t, button=int(v[0]), pos=(int(v[1]), int(v[2])))
        return pygame.event.Event(t, button=int(v[0]))
    if code == "mm":
        return pygame.event.Event(t, pos=(int(v[0]), int(v[1])), rel=(0, 0), buttons=(0, 0, 0))
    if code == "mw":
        return pygame.event.Event(t, x=int(v[0]), y=int(v[1]))
    if code in ("q", "fl", "mn"):
        return pygame.event.Event(t)
    if code == "ca":
        return pygame.event.Event(t, instance_id=int(v[0]), axis=int(v[1]), value=int(v[2]))
    if code in ("cb", "cu"):
        return pygame.event.Event(t, instance_id=int(v[0]), button=int(v[1]))
    if code == "cd":
        return pygame.event.Event(t, device_index=int(v[0]))
    if code == "cr":
        return pygame.event.Event(t, instance_id=int(v[0]))
    raise ReplayError("atburður %r" % (code,))


def _inp_list(items):
    return sorted([list(x) for x in items], key=lambda x: json.dumps(x))


def capture_input(inp):
    """Staða InputManager (aðeins hrá gildi) þegar runið byrjar."""
    return {
        "down": _inp_list(getattr(inp, "_down", ())),
        "pad_down": _inp_list(getattr(inp, "_pad_down", ())),
        "pressed": sorted(getattr(inp, "_pressed", ())),
        "released": sorted(getattr(inp, "_released", ())),
        "buffer": {k: float(v) for k, v in sorted(getattr(inp, "_buffer", {}).items())},
        "repeat": {k: [float(a), float(b)] for k, (a, b)
                   in sorted(getattr(inp, "_repeat", {}).items())},
        "typed": [list(x) for x in getattr(inp, "_typed", ())],
        "mouse": [int(c) for c in getattr(inp, "_mouse_pos", (0, 0))],
        "mouse_used": bool(getattr(inp, "mouse_used", False)),
        "wheel": int(getattr(inp, "wheel", 0)),
        "device": getattr(inp, "device", "kbm"),
        "menu_mode": bool(getattr(inp, "_menu_mode", False)),
        "axes": [float(a) for a in getattr(inp, "_axes", ())],
        "last_move": [float(c) for c in getattr(inp, "_last_move", (0, 0))],
        "aim_dir": [float(c) for c in getattr(inp, "aim_dir", (1, 0))],
        "pad_id": getattr(inp, "_pad_id", None),
        "pad_connected": bool(getattr(inp, "pad_connected", False)),
        "focus_lost": bool(getattr(inp, "focus_lost", False)),
    }


def _inp_tuple(item):
    kind, code = item[0], item[1]
    return (kind, int(code) if kind in ("k", "m") else code)


def restore_input(inp, state):
    from pygame.math import Vector2
    inp._down = {_inp_tuple(x) for x in state.get("down", ())}
    inp._pad_down = {_inp_tuple(x) for x in state.get("pad_down", ())}
    inp._pressed = set(state.get("pressed", ()))
    inp._released = set(state.get("released", ()))
    inp._buffer = {k: float(v) for k, v in state.get("buffer", {}).items()}
    inp._repeat = {k: [float(a), float(b)] for k, (a, b) in state.get("repeat", {}).items()}
    inp._typed = [_inp_tuple(x) for x in state.get("typed", ())]
    inp._mouse_pos = tuple(int(c) for c in state.get("mouse", (0, 0)))
    inp.mouse_used = bool(state.get("mouse_used", False))
    inp.wheel = int(state.get("wheel", 0))
    inp.device = state.get("device", "kbm")
    inp._menu_mode = bool(state.get("menu_mode", False))
    axes = state.get("axes")
    if axes:
        inp._axes = [float(a) for a in axes]
    inp._last_move = Vector2(state.get("last_move", (0, 0)))
    inp.aim_dir = Vector2(state.get("aim_dir", (1, 0)))
    inp._pad_id = state.get("pad_id")
    inp.pad_connected = bool(state.get("pad_connected", False))
    inp.focus_lost = bool(state.get("focus_lost", False))


def load_save_into(game, data):
    """Vistunin `data` (afrit) í vistun leiksins Á STAÐNUM (dict .clear() + .update(),
    listi [:]), svo MetaProgression, StatsTracker, AchievementManager og UnlockManager haldi
    tilvísunum sínum (sama aðferð og „Eyða vistun“ og V27)."""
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


# ── Upptakan ──────────────────────────────────────
def enabled(game):
    """Sama regla og spilunarskráin (playlog.enabled), auk stillingarinnar „Skrá spilun“."""
    from . import playlog
    return playlog.enabled(game) and playlog.setting_on(game)


def attach(game):
    """Recorder fyrir lykkju leikmannsins (`game.replay_recorder`), eða None ef upptakan er
    af. Game.play() kallar á þetta á undan playlog.attach (línan í runs.jsonl vísar á
    skrána)."""
    from . import playlog
    if not playlog.enabled(game):
        return None
    try:
        rec = Recorder(game)
    except Exception as exc:            # pragma: no cover - upptaka fellir aldrei leikinn
        log.warning("Endurspilun fór ekki í gang: %r", exc)
        return None
    game.replay_recorder = rec
    return rec


def _stamp():
    return datetime.now().strftime(TIME_FORMAT)


def write_file(data, folder=None):
    """`data` (dict) þjappað í `<folder>/ÁÁÁÁMMDD-HHMMSS_<seed>_<result>.replay`; elstu
    skrám umfram KEEP eytt. Skilar slóðinni."""
    folder = replay_dir() if folder is None else folder
    os.makedirs(folder, exist_ok=True)
    blob = zlib.compress(json.dumps(data, separators=(",", ":"), ensure_ascii=False)
                         .encode("utf-8"), 9)
    base = "%s_%s_%s" % (_stamp(), data.get("seed"), data.get("result"))
    suffix = _spec("suffix", SUFFIX)
    n = 1
    while True:
        name = base + ("" if n == 1 else "-%d" % n) + suffix
        path = os.path.join(folder, name)
        try:
            with open(path, "xb") as fh:
                fh.write(blob)
            break
        except FileExistsError:
            n += 1
    prune(folder)
    return path


class Recorder:
    """Tekur upp hvert run sem byrjar með `Game.start_run` (sjá efst)."""

    def __init__(self, game):
        self.game = game
        self.active = False
        self.header = None
        self.tracer = None
        self.frames = []
        self.frame_no = 0
        self._skip = None               # skref rammans á undan upphafi (afgangsrammi)
        self._events = None             # atburðir rammans sem er í gangi
        self.watchdogs = 0
        self.last_name = None           # nafn síðustu skrár runsins (lokaskjár, runs.jsonl)
        self.last_path = None
        self.written = []               # slóðir sem hafa verið skrifaðar
        bus = game.events
        bus.subscribe("run_ended", self._on_run_ended)
        bus.subscribe("watchdog", self._on_watchdog)

    def close(self):
        bus = getattr(self.game, "events", None)
        if bus is not None:
            bus.unsubscribe("run_ended", self._on_run_ended)
            bus.unsubscribe("watchdog", self._on_watchdog)
        self._stop()
        if getattr(self.game, "replay_recorder", None) is self:
            self.game.replay_recorder = None

    def _stop(self):
        if self.tracer is not None:
            self.tracer.stop()
        self.tracer = None
        self.active = False

    # ── Upphaf ────────────────────────────────────
    def begin(self, run_kwargs, mode=MODE_NORMAL):
        """Game.start_run, rétt á undan RunState.enter (gamli skjárinn er farinn)."""
        self._stop()
        self.last_name = self.last_path = None
        if not enabled(self.game):
            return False
        try:
            from .. import __version__, addons
            game = self.game
            run = {k: v for k, v in run_kwargs.items()}
            sel = addons.selected()
            self.header = {
                "format": int(_spec("format", FORMAT)),
                "version": __version__,
                "content_hash": content_hash(),
                "date": datetime.now().replace(microsecond=0).isoformat(),
                "run": run,
                "seed": run.get("seed"),
                "biome": run.get("biome_index", 1),
                "weapon": run.get("weapon"),
                "mode": mode or MODE_NORMAL,
                "addons": None if sel is None else list(sel),
                "addons_active": [],
                "addon_guard": bool(getattr(game, "addon_guard", False)),
                "gating": bool(getattr(game, "gating", False)),
                "save": json.loads(json.dumps(game.save_data)),
                "input": capture_input(game.input),
            }
            self.frames = []
            self.frame_no = 0
            self._skip = int(getattr(game, "_frame_steps", 0)) \
                if getattr(game, "_in_logic", False) else None
            self.watchdogs = 0
            self.tracer = Tracer(game).start()
            self.active = True
        except Exception as exc:        # pragma: no cover
            log.warning("Endurspilun fór ekki í gang: %r", exc)
            self._stop()
            return False
        return True

    def started(self, run):
        """Á eftir RunState.enter: vopnið og virkar viðbætur runsins í hausinn."""
        if not self.active or self.header is None:
            return
        try:
            from .. import addons
            ctx = getattr(run, "ctx", None)
            self.header["weapon"] = getattr(ctx, "weapon", self.header["weapon"])
            host = getattr(run, "addons", None)
            self.header["addons_active"] = [addons.addon_name(type(a))
                                            for a in getattr(host, "addons", ())]
        except Exception:               # pragma: no cover
            pass

    # ── Rammar ────────────────────────────────────
    def frame_begin(self, events):
        self._events = events

    def _entry(self, steps):
        """Færsla rammans sem er í gangi, með `steps` skrefum, eða None (1 skref, ekkert)."""
        if self._skip is not None:
            return [0, max(0, int(steps) - self._skip), None]
        enc = encode_events(self._events)
        if enc or int(steps) != 1:
            return [self.frame_no, int(steps), enc]
        return None

    def frame_end(self, steps):
        if not self.active:
            self._events = None
            return
        try:
            entry = self._entry(steps)
            if entry is not None:
                self.frames.append(entry)
            self._skip = None
            self.frame_no += 1
            self._events = None
        except Exception as exc:        # pragma: no cover
            log.warning("Endurspilun brást: %r", exc)
            self._stop()

    # ── Lok ───────────────────────────────────────
    def _snapshot(self, result, sha, steps, stop, frames, frames_total):
        data = dict(self.header)
        data.update({"frames": frames, "frames_total": int(frames_total),
                     "steps": int(steps), "result": result, "events_sha1": sha,
                     "stop": stop})
        return data

    def _write(self, data):
        from . import playlog
        if not playlog.setting_on(self.game) or playlog.disabled_by_env():
            return None
        try:
            path = write_file(data)
        except OSError as exc:
            log.warning("Endurspilun var ekki skrifuð: %r", exc)
            return None
        self.written.append(path)
        self.last_path = path
        self.last_name = os.path.basename(path)
        return path

    def _in_frame_entry(self):
        """(færslur, fjöldi ramma) með rammanum sem er í gangi (skref hingað til)."""
        game = self.game
        frames = list(self.frames)
        total = self.frame_no
        if getattr(game, "_in_logic", False):
            entry = self._entry(int(getattr(game, "_frame_steps", 0)))
            if entry is None:
                entry = [self.frame_no, 1, []]
            frames.append(entry)
            total += 1
        return frames, total

    def _on_run_ended(self, result=None, **_):
        if not self.active or self.tracer is None:
            return
        # Strax (líka í miðjum ramma: færsla rammans fær skrefin hingað til, og
        # endurspilunin stöðvast á sama atburði), svo lína runs.jsonl og lokaskjárinn, sem
        # hlusta á sama run_ended, fái nafn skrárinnar.
        sha = self.tracer.freeze()
        steps = self.tracer.steps
        frames, total = self._in_frame_entry()
        data = self._snapshot(result or "abandoned", sha, steps, {"event": STOP_RUN_ENDED},
                              frames, total)
        self._stop()
        self._write(data)
        self.frames = []                # ekkert af liðnu runi er geymt
        self.header = None

    def _on_watchdog(self, **_):
        if not self.active or self.tracer is None:
            return
        self.watchdogs += 1
        try:
            frames, total = self._in_frame_entry()
            data = self._snapshot(RESULT_WATCHDOG, self.tracer.hexdigest(), self.tracer.steps,
                                  {"event": STOP_WATCHDOG, "n": self.watchdogs}, frames, total)
            name = self.last_name
            path = self.last_path
            self._write(data)
            self.last_name, self.last_path = name, path     # runið heldur áfram
        except Exception as exc:        # pragma: no cover
            log.warning("Endurspilun varðhundsins var ekki skrifuð: %r", exc)

    def write_crash(self):
        """Í except-grein Game.play(), á undan crash.handle_crash: skráin til og með
        rammanum sem brást. Skilar slóðinni (eða None)."""
        if not self.active or self.tracer is None:
            return None
        try:
            frames, total = self._in_frame_entry()
            sha = self.tracer.freeze()
            data = self._snapshot(RESULT_CRASH, sha, self.tracer.steps,
                                  {"event": STOP_CRASH}, frames, total)
            self._stop()
            return self._write(data)
        except Exception as exc:        # pragma: no cover
            log.warning("Endurspilun við hrun var ekki skrifuð: %r", exc)
            self._stop()
            return None


# ── Lestur ────────────────────────────────────────
REQUIRED = ("format", "version", "content_hash", "run", "save", "input", "frames",
            "frames_total", "result", "events_sha1", "stop")


def read(path):
    """Hausinn og rammarnir (dict). ReplayError ef skráin er ólæsileg eða ekki á sniðinu."""
    try:
        with open(path, "rb") as fh:
            blob = fh.read()
    except OSError as exc:
        raise ReplayError(str(exc)) from None
    try:
        data = json.loads(zlib.decompress(blob).decode("utf-8"))
    except (zlib.error, UnicodeDecodeError, ValueError) as exc:
        raise ReplayError(type(exc).__name__) from None
    if not isinstance(data, dict):
        raise ReplayError("ekki dict")
    missing = [k for k in REQUIRED if k not in data]
    if missing:
        raise ReplayError("vantar " + ", ".join(missing))
    if data["format"] != int(_spec("format", FORMAT)):
        raise ReplayError("format %r" % (data["format"],))
    if not isinstance(data["frames"], list) or not isinstance(data["run"], dict):
        raise ReplayError("frames")
    try:
        for entry in data["frames"]:
            int(entry[0]), int(entry[1])
            if entry[2] is not None:
                for item in entry[2]:
                    if _types()["dec"].get(item[0]) is None:
                        raise ReplayError("atburður %r" % (item[0],))
    except (TypeError, ValueError, IndexError, KeyError):
        raise ReplayError("frames") from None
    return data


# ── Endurspilunin ─────────────────────────────────
class Player:
    """Spilar skrá aftur í nýjum Game (vistun í minni, ekkert hljóð, engin upptaka)."""

    def __init__(self, data, headless=True):
        self.data = data
        self.headless = bool(headless)
        self.game = None
        self.run = None
        self.tracer = None
        self.result = None
        self.sha = None
        self.done = False
        self.error = None
        self._stop = data.get("stop") or {"event": STOP_RUN_ENDED}
        self._watchdogs = 0

    def setup(self):
        from .. import addons
        from ..game import Game, SMOKE_BOOT_MAX_STEPS
        from ..states.boot import BootState
        from ..states.run import RunState
        data = self.data
        sel = data.get("addons")
        addons.select(None if sel is None else list(sel))
        game = self.game = Game(headless=self.headless, save_path=None, audio=False,
                                gating=bool(data.get("gating", False)), record=False)
        boot = BootState(game)
        game.stack.switch(boot, on_done=lambda: None)
        for _ in range(SMOKE_BOOT_MAX_STEPS):
            if boot.done:
                break
            game.advance_logic([])
        game.accumulator = 0.0
        game.stack.clear()
        game.running = True
        load_save_into(game, data["save"])
        if not self.headless:
            game.settings["fullscreen"] = False
        game.input.load_bindings(game.save_data.get("controls"))
        game.apply_settings()
        game.events.flush()
        game.addon_guard = bool(data.get("addon_guard", False))
        mode = data.get("mode") or MODE_NORMAL
        game.run_mode = mode
        stats = getattr(game, "stats", None)
        if stats is not None:
            stats.run_mode = mode
        restore_input(game.input, data["input"])
        game.fx.clear()
        bus = game.events
        bus.subscribe("run_ended", self._on_run_ended)
        bus.subscribe("watchdog", self._on_watchdog)
        self.tracer = Tracer(game).start()
        run = self.run = RunState(game)
        kwargs = dict(data["run"])
        if "biome_index" in kwargs:
            kwargs["biome_index"] = int(kwargs["biome_index"])
        game.stack.push(run, **kwargs)
        spec = kwargs.get("practice")                    # ── V49 ── æfing: salurinn og rúnirnar
        if spec:
            from .. import practice
            game.practice = practice.Practice(spec, seed=kwargs.get("seed"))
            game.practice.after_enter(run)               # og sigurskjár eftir Boss (run_boss)
        return self

    def _on_run_ended(self, result=None, **_):
        if self.done or self._stop.get("event") != STOP_RUN_ENDED:
            return
        self.result = result or "abandoned"
        self.sha = self.tracer.freeze()
        self.done = True

    def _on_watchdog(self, **_):
        if self.done or self._stop.get("event") != STOP_WATCHDOG:
            return
        self._watchdogs += 1
        if self._watchdogs >= int(self._stop.get("n", 1)):
            self.result = RESULT_WATCHDOG
            self.sha = self.tracer.hexdigest()
            self.tracer.freeze()
            self.done = True

    def _window_events(self, events):
        """Krókar gluggans sem Game._window_events kallar á (fókus farinn: pása, V09);
        músin er þegar í 1280 × 720."""
        import pygame
        game = self.game
        for ev in events:
            if ev.type in (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED):
                game._on_focus_lost(minimized=False)

    def _draw(self, frame_dt):
        game = self.game
        game.stack.draw(game.screen, 0.0)
        game.fx.update(frame_dt)
        game.fx.draw(game.screen)

    def play(self, until=None, on_frame=None):
        """Allir rammarnir (eða þar til `until` skref). Skilar True ef stöðvað á `until`."""
        game = self.game
        entries = {int(e[0]): e for e in self.data["frames"]}
        total = int(self.data["frames_total"])
        crash_file = self._stop.get("event") == STOP_CRASH
        try:
            for n in range(total):
                if self.done:
                    break
                entry = entries.get(n)
                if entry is None:
                    events, steps = [], 1
                else:
                    steps = int(entry[1])
                    events = None if entry[2] is None else [decode_event(i) for i in entry[2]]
                if until is not None:
                    left = int(until) - self.tracer.steps
                    if left <= 0:
                        return True
                    steps = min(steps, left)
                if events is None:
                    game.advance_logic(None, steps=steps)
                else:
                    self._window_events(events)
                    game.advance_logic(events, steps=steps)
                if on_frame is not None and on_frame(steps) is False:
                    return None
                if until is not None and self.tracer.steps >= int(until):
                    return True
        except Exception as exc:
            if crash_file and not self.done:
                self.result = RESULT_CRASH
                self.sha = self.tracer.freeze()
                self.done = True
                return False
            self.error = exc
            return False
        if not self.done and self._stop.get("event") == STOP_RUN_ENDED:
            try:
                game.close()                    # runið endar eins og þegar leiknum er lokað
            except Exception as exc:
                self.error = exc
        if not self.done:
            self.result = self.result or "-"
            self.sha = self.tracer.hexdigest()
        return False

    def finish(self):
        game = self.game
        if game is not None:
            try:
                if self.tracer is not None:
                    self.tracer.stop()
                game.close()
            except Exception:
                pass


def replay_file(path, headless=True, until=None, screenshot=None, out=print):
    """Endurspilar skrána; prentar skilaboðin með `out` og skilar skilakóðanum."""
    if not os.path.isfile(path):
        out(_text("missing").format(path=path))
        return EXIT_BAD
    try:
        data = read(path)
    except ReplayError as exc:
        out(_text("bad").format(why=exc))
        return EXIT_BAD
    from .. import __version__
    out(_text("file").format(name=os.path.basename(path)))
    if data["version"] != __version__:
        out(_text("version").format(got=data["version"], want=__version__))
        return EXIT_BAD
    player = Player(data, headless=headless)
    try:
        player.setup()
    except Exception as exc:
        out(_text("error").format(exc=repr(exc)))
        player.finish()
        return EXIT_BAD
    # Á eftir uppsetningu: sömu einingar eru komnar inn og þegar upptakan byrjaði (sumar
    # skrá sig í efnisskrána við innflutning)
    want_hash = content_hash()
    if data["content_hash"] != want_hash:
        out(_text("content").format(got=data["content_hash"], want=want_hash))
        player.finish()
        return EXIT_BAD
    on_frame = None
    if not headless:
        import pygame
        from ..config import FPS
        game = player.game
        clock = pygame.time.Clock()

        def on_frame(_steps):
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    return False
            dt = clock.tick(FPS) / 1000.0
            player._draw(dt)
            game.present()
            pygame.display.flip()
            return True
    stopped = player.play(until=until, on_frame=on_frame)
    if screenshot is not None:
        try:
            player._draw(0.0)
            player.game.save_screenshot(screenshot)
        except Exception as exc:
            out(_text("error").format(exc=repr(exc)))
    steps = player.tracer.steps if player.tracer is not None else 0
    player.finish()
    if stopped is None:
        out(_text("aborted"))
        return EXIT_OK
    if stopped:
        out(_text("until").format(n=steps, sha=player.tracer.hexdigest()))
        return EXIT_OK
    if player.error is not None:
        out(_text("error").format(exc=repr(player.error)))
    out(_text("steps").format(n=steps))
    out(_text("result").format(want=data["result"], got=player.result))
    out(_text("sha").format(want=data["events_sha1"], got=player.sha))
    same = (player.error is None and player.result == data["result"]
            and player.sha == data["events_sha1"])
    out(_text("ok") if same else _text("mismatch"))
    return EXIT_OK if same else EXIT_MISMATCH


def main(argv=None):
    """`--replay SKRÁ [--headless] [--until SKREF] [--screenshot PATH]` (solhvorf/__main__.py)."""
    import argparse
    import sys
    argv = sys.argv[1:] if argv is None else list(argv)
    parser = argparse.ArgumentParser(prog="solhvorf --replay")
    parser.add_argument("--replay", metavar="SKRÁ", required=True)
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--until", type=int, metavar="SKREF", default=None)
    parser.add_argument("--screenshot", metavar="PATH", default=None)
    args, _unknown = parser.parse_known_args(argv)
    if args.headless:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    try:
        return replay_file(args.replay, headless=args.headless, until=args.until,
                           screenshot=args.screenshot, out=lambda s: print(s, flush=True))
    except Exception as exc:            # aldrei traceback (skilaboð og 3)
        print(_text("error").format(exc=repr(exc)), flush=True)
        return EXIT_BAD
    finally:
        pygame.quit()


__all__ = ["EXIT_BAD", "EXIT_MISMATCH", "EXIT_OK", "Player", "Recorder", "ReplayError",
           "Tracer", "attach", "capture_input", "content_hash", "decode_event", "encode_events",
           "list_files", "main", "prune", "read", "replay_dir", "replay_file", "restore_input",
           "write_file"]
