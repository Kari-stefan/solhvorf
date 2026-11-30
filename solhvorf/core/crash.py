"""Villuskrá, villugluggi og björgun (v3 · V18; PLAN-V3.md V18).

Villa í leik leikmannsins lokar ekki glugganum orðalaust: `Game.play()` grípur hana og
kallar á `handle_crash`, sem skrifar villuskýrslu, leggur silfur runsins inn óskert og
vistar, sýnir glugga með slóð skýrslunnar og skráir í log. `--smoke`, `--scenes` og
`--benchmark` nota þetta ekki (traceback á stderr og skilakóði 1 eins og áður).

- `install_logging(game)`: logger "solhvorf" (INFO, propagate = False) í
  `paths.log_dir()/solhvorf.log` (RotatingFileHandler, 256 KiB × 3), haus með útgáfum,
  kerfi, skjá, slóð vistunar og hljóði, og `faulthandler` í `log_dir()/faults.txt`.
  Kallað AÐEINS úr `Game.play()` í glugga. Mistakist að búa til möppuna eða skrána:
  enginn handler og leikurinn heldur áfram. `uninstall_logging()` tekur það til baka.
  Heimamappan (`~`) er falin í hverri línu loggsins (`hide_home`).
- `report_text(game, exc)` (hreint fall): kaflarnir í REPORT_SECTIONS, í þeirri röð;
  með `game=None` aðeins Traceback, útgáfur og kerfi. Heimamöppunni er skipt út fyrir
  `~` alls staðar (skýrslan er gerð til að senda áfram).
- `write_report(text)`: `log_dir()/crash-ÁÁÁÁMMDD-HHMMSS.txt` (UTF-8); heldur
  CRASH_KEEP nýjustu `crash-*.txt`.
- `handle_crash(game, exc) -> int`: (1) skýrslan, (2) `game.close(full_silver=True)` í
  try, (3) `pygame.display.message_box` í try (ekki headless: þá fer villan á stderr),
  (4) færsla í log; skilar 1.
- `crash_test_seconds()`: `SOLHVORF_CRASH_TEST=<s>` (Game.play kastar eftir s sekúndur).

Flytur pygame aðeins inn innan falla.
"""

import datetime
import faulthandler
import logging
import os
import platform
import re
import traceback
from logging.handlers import RotatingFileHandler

from .. import config
from . import paths

LOGGER_NAME = "solhvorf"
LOG_NAME = "solhvorf.log"
LOG_MAX_BYTES = 262144
LOG_BACKUPS = 3
LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
FAULTS_NAME = "faults.txt"

CRASH_PREFIX = "crash-"
CRASH_SUFFIX = ".txt"
CRASH_TIME_FORMAT = "%Y%m%d-%H%M%S"
CRASH_RE = re.compile(r"^crash-(\d{8}-\d{6})(?:-(\d+))?\.txt$")
CRASH_KEEP = 10

ENV_CRASH_TEST = "SOLHVORF_CRASH_TEST"
CRASH_TEST_MESSAGE = "prófun á villuglugga"

RECENT_MAX = 64                     # síðustu atburðir í skýrslunni (EventBus.recent)
HOME_MARK = "~"
MISSING = "-"

# Kaflar skýrslunnar, í þessari röð (PLAN-V3.md V18 liður 1).
SEC_TRACEBACK, SEC_VERSION, SEC_PYTHON, SEC_PYGAME, SEC_SDL, SEC_SYSTEM = (
    "Traceback", "Útgáfa", "Python", "pygame", "SDL", "Kerfi")
SEC_SEED, SEC_BIOME, SEC_STACK, SEC_EVENTS, SEC_ADDONS, SEC_SETTINGS = (
    "Seed", "Hæð", "Staflinn", "Síðustu atburðir", "Viðbætur", "Stillingar")
REPORT_SECTIONS = (SEC_TRACEBACK, SEC_VERSION, SEC_PYTHON, SEC_PYGAME, SEC_SDL, SEC_SYSTEM,
                   SEC_SEED, SEC_BIOME, SEC_STACK, SEC_EVENTS, SEC_ADDONS, SEC_SETTINGS)
REPORT_TITLE = "{title} · villuskýrsla"
SECTION_HEAD = "## {name}"
ADDONS_ON = "virkar: {names}"
ADDONS_OFF = "óvirkar: {names}"
ADDONS_NO_RUN = "ekkert run í gangi; val: {names}"
ADDONS_ALL = "allar"
SECTION_ERROR = "(ekki tókst að lesa: {exc})"

# Haus loggsins: ein lína hver.
HEADER_LINES = (
    ("útgáfa", "version"), ("Python", "python"), ("pygame", "pygame"), ("SDL", "sdl"),
    ("kerfi", "system"), ("skjár", "screen"), ("vistun", "save"), ("hljóð", "audio"))
HEADER_LINE = "{label}: {value}"
SAVE_IN_MEMORY = "aðeins í minni"
AUDIO_ON = "virkt"
AUDIO_OFF = "óvirkt"
AUDIO_OFF_REASON = "óvirkt ({reason})"
LOG_CRASH = "Villa: leiknum lokað ({key}); villuskýrsla: {path}"
LOG_CLOSE_FAILED = "Ekki tókst að loka leiknum og vista eftir villu"

_installed = {"handler": None, "faults": None}


# ── Heimamappan ───────────────────────────────────
def _home_patterns():
    """Regex fyrir heimamöppuna (os.path.expanduser("~")) með báðum gerðum skástriks;
    tómt ef hún er óþekkt eða of stutt til að skipta út (t.d. „/“)."""
    home = os.path.expanduser(HOME_MARK)
    if not home or home == HOME_MARK:
        return []
    home = home.rstrip("\\/")
    if len(home) < 3:
        return []
    variants = sorted({home, home.replace("\\", "/"), home.replace("/", "\\")},
                      key=len, reverse=True)
    flags = re.IGNORECASE if os.name == "nt" else 0
    return [re.compile(re.escape(v) + r"(?![\w.\-])", flags) for v in variants]


def hide_home(text):
    """Heimamöppunni skipt út fyrir „~“ alls staðar í textanum."""
    for pattern in _home_patterns():
        text = pattern.sub(HOME_MARK, text)
    return text


class _HomeFormatter(logging.Formatter):
    def format(self, record):
        return hide_home(super().format(record))


# ── Útgáfur og kerfi ──────────────────────────────
def _pygame_version():
    import pygame
    return str(pygame.version.ver)


def _sdl_version():
    import pygame
    return ".".join(str(n) for n in pygame.get_sdl_version())


def _screen_sizes():
    import pygame
    return str(pygame.display.get_desktop_sizes())


def _safe(fn):
    try:
        return str(fn())
    except Exception as exc:
        return SECTION_ERROR.format(exc=repr(exc))


def _save_path(game):
    path = getattr(getattr(game, "saves", None), "path", None)
    return SAVE_IN_MEMORY if path is None else str(path)


def _audio_state(game):
    audio = getattr(game, "audio", None)
    if audio is not None and getattr(audio, "enabled", False):
        return AUDIO_ON
    reason = getattr(audio, "disabled_reason", None)
    return AUDIO_OFF if reason is None else AUDIO_OFF_REASON.format(reason=reason)


def header_lines(game):
    """Línur haussins í logginum (útgáfa, Python, pygame, SDL, kerfi, skjár, vistun,
    hljóð), heimamappan falin."""
    values = {
        "version": lambda: config.VERSION,
        "python": platform.python_version,
        "pygame": _pygame_version,
        "sdl": _sdl_version,
        "system": platform.platform,
        "screen": _screen_sizes,
        "save": lambda: _save_path(game),
        "audio": lambda: _audio_state(game),
    }
    return [hide_home(HEADER_LINE.format(label=label, value=_safe(values[key])))
            for label, key in HEADER_LINES]


# ── Log ───────────────────────────────────────────
def install_logging(game):
    """Logger "solhvorf" í log_dir()/solhvorf.log með haus; faulthandler í faults.txt.
    Skilar handlernum, eða None ef mappan eða skráin varð ekki til (leikurinn heldur
    áfram án loggs). Annað kall kemur í stað þess fyrra."""
    uninstall_logging()
    try:
        folder = paths.log_dir()
        os.makedirs(folder, exist_ok=True)
        handler = RotatingFileHandler(os.path.join(folder, LOG_NAME),
                                      maxBytes=LOG_MAX_BYTES, backupCount=LOG_BACKUPS,
                                      encoding="utf-8")
    except Exception:
        return None
    handler.setFormatter(_HomeFormatter(LOG_FORMAT))
    logger = logging.getLogger(LOGGER_NAME)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    _installed["handler"] = handler
    for line in header_lines(game):
        logger.info(line)
    _enable_faulthandler(folder)
    return handler


def _enable_faulthandler(folder):
    """Hrun í SDL (segfault) er annars líka hljóðlaust: faulthandler í faults.txt."""
    try:
        fh = open(os.path.join(folder, FAULTS_NAME), "a", encoding="utf-8")
    except OSError:
        return False
    try:
        faulthandler.enable(file=fh, all_threads=True)
    except Exception:
        fh.close()
        return False
    _installed["faults"] = fh
    return True


def uninstall_logging():
    """Tekur install_logging til baka (handler, propagate, stig og faulthandler)."""
    handler = _installed["handler"]
    _installed["handler"] = None
    if handler is not None:
        logger = logging.getLogger(LOGGER_NAME)
        logger.removeHandler(handler)
        handler.close()
        logger.propagate = True
        logger.setLevel(logging.NOTSET)
    fh = _installed["faults"]
    _installed["faults"] = None
    if fh is not None:
        try:
            faulthandler.disable()
        except Exception:
            pass
        fh.close()


# ── Skýrslan ──────────────────────────────────────
def _traceback(exc):
    if exc is None:
        return MISSING
    return "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)).rstrip()


def _find_run(game):
    states = list(getattr(getattr(game, "stack", None), "states", ()) or ())
    try:
        from ..states.run import RunState
    except Exception:
        return None
    return next((s for s in reversed(states) if isinstance(s, RunState)), None)


def _ctx_value(run, name):
    ctx = getattr(run, "ctx", None)
    value = getattr(ctx, name, None) if ctx is not None else None
    return MISSING if value is None else str(value)


def _stack_lines(game):
    states = list(getattr(getattr(game, "stack", None), "states", ()) or ())
    return [type(s).__name__ for s in states] or [MISSING]


def _event_lines(game):
    recent = list(getattr(getattr(game, "events", None), "recent", ()) or ())[-RECENT_MAX:]
    lines = []
    for event, keys in recent:
        lines.append(f"{event}: {', '.join(str(k) for k in keys)}".rstrip())
    return lines or [MISSING]


def _names(items):
    items = list(items)
    return ", ".join(items) if items else MISSING


def _addon_lines(game, run):
    from .. import addons
    host = getattr(run, "addons", None) if run is not None else None
    if host is None:
        sel = addons.selected()
        return [ADDONS_NO_RUN.format(names=ADDONS_ALL if sel is None else _names(sel))]
    active = [addons.addon_name(type(a)) for a in getattr(host, "addons", ())]
    return [ADDONS_ON.format(names=_names(active)),
            ADDONS_OFF.format(names=_names(getattr(host, "disabled", ())))]


def _settings_lines(game):
    settings = getattr(game, "settings", None) or {}
    return [f"{k}: {v}" for k, v in settings.items()] or [MISSING]


def _section(name, fn):
    try:
        body = fn()
    except Exception as exc:
        body = SECTION_ERROR.format(exc=repr(exc))
    if isinstance(body, (list, tuple)):
        body = "\n".join(str(line) for line in body)
    return f"{SECTION_HEAD.format(name=name)}\n{body}"


def report_text(game, exc):
    """Texti villuskýrslunnar (hreint fall): kaflarnir í REPORT_SECTIONS í þeirri röð;
    game=None → aðeins Traceback, útgáfur og kerfi. Heimamappan → „~“ alls staðar."""
    sections = [
        (SEC_TRACEBACK, lambda: _traceback(exc)),
        (SEC_VERSION, lambda: config.VERSION),
        (SEC_PYTHON, platform.python_version),
        (SEC_PYGAME, _pygame_version),
        (SEC_SDL, _sdl_version),
        (SEC_SYSTEM, platform.platform),
    ]
    if game is not None:
        run = _find_run(game)
        sections += [
            (SEC_SEED, lambda: _ctx_value(run, "seed")),
            (SEC_BIOME, lambda: _ctx_value(run, "biome_index")),
            (SEC_STACK, lambda: _stack_lines(game)),
            (SEC_EVENTS, lambda: _event_lines(game)),
            (SEC_ADDONS, lambda: _addon_lines(game, run)),
            (SEC_SETTINGS, lambda: _settings_lines(game)),
        ]
    parts = [REPORT_TITLE.format(title=config.TITLE)]
    parts += [_section(name, fn) for name, fn in sections]
    return hide_home("\n\n".join(parts) + "\n")


def _now():
    return datetime.datetime.now()


def _report_key(name):
    m = CRASH_RE.match(name)
    if m is None:
        return None
    return (m.group(1), int(m.group(2) or 0))


def prune_reports(folder, keep=CRASH_KEEP):
    """Heldur `keep` nýjustu crash-*.txt í möppunni (raðað eftir tíma í nafninu); aðrar
    skrár eru ekki snertar. OSError er hunsuð. Skilar slóðum sem var eytt."""
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    found = sorted((key, name) for name in names
                   if (key := _report_key(name)) is not None)
    removed = []
    for _key, name in found[:max(0, len(found) - keep)]:
        path = os.path.join(folder, name)
        try:
            os.remove(path)
        except OSError:
            continue
        removed.append(path)
    return removed


def write_report(text):
    """Skrifar textann í log_dir()/crash-ÁÁÁÁMMDD-HHMMSS.txt (UTF-8; -2, -3, … ef nafnið
    er til) og heldur CRASH_KEEP nýjustu. Skilar slóðinni; OSError gengur áfram."""
    folder = paths.log_dir()
    os.makedirs(folder, exist_ok=True)
    stamp = _now().strftime(CRASH_TIME_FORMAT)
    n = 1
    while True:
        suffix = "" if n == 1 else f"-{n}"
        path = os.path.join(folder, f"{CRASH_PREFIX}{stamp}{suffix}{CRASH_SUFFIX}")
        try:
            with open(path, "x", encoding="utf-8") as fh:
                fh.write(text)
            break
        except FileExistsError:
            n += 1
    prune_reports(folder)
    return path


def _texts():
    from .. import strings
    texts = getattr(strings, "CRASH", None)
    if not isinstance(texts, dict):
        texts = {}
    from ..content.packs.v18_villur import CRASH_TEXTS
    return {**CRASH_TEXTS, **texts}


def crash_message(game, saved, report):
    """Texti gluggans: startup (enginn leikur), saved eða not_saved; {path} er slóð
    skýrslunnar eða CRASH["no_report"]."""
    texts = _texts()
    key = "startup" if game is None else ("saved" if saved else "not_saved")
    path = report if report is not None else texts["no_report"]
    return key, texts[key].format(path=path)


def _print_headless(exc, message):
    """Headless (enginn gluggi): traceback og texti gluggans á stderr, ef það er til."""
    import sys
    stream = sys.stderr
    if stream is None:
        return
    try:
        if exc is not None:
            traceback.print_exception(type(exc), exc, exc.__traceback__, file=stream)
        print(message, file=stream)
    except Exception:
        pass


def handle_crash(game, exc):
    """Villa í leik leikmannsins (Game.play) eða við ræsingu (main.py, game=None).
    (1) villuskýrsla, (2) game.close(full_silver=True) í try (runið endar „abandoned“ með
    óskertu silfri og er vistað), (3) gluggi í try, (4) færsla í log. Skilar 1.
    Headless (`game.headless`): enginn gluggi; traceback og textinn fara á stderr."""
    log = logging.getLogger(LOGGER_NAME)
    try:
        text = report_text(game, exc)
    except Exception:
        text = REPORT_TITLE.format(title=config.TITLE) + "\n\n" + _section(
            SEC_TRACEBACK, lambda: hide_home(_traceback(exc))) + "\n"
    try:
        report = write_report(text)
    except Exception:
        report = None
    saved = False
    if game is not None:
        try:
            saved = game.close(full_silver=True) is not False
        except Exception:
            log.exception(LOG_CLOSE_FAILED)
            saved = False
    try:
        key, message = crash_message(game, saved, report)
    except Exception:
        key, message = "startup", str(report)
    # Ákvörðun aðallotu (samsetning bylgju 4): enginn gluggi í headless; skýrslan er samt
    # skrifuð, villan prentuð á stderr og færslan fer í log.
    if game is not None and getattr(game, "headless", False):
        _print_headless(exc, message)
    else:
        try:
            import pygame
            from solhvorf.core import pgcompat  # noqa: F401  (X27: message_box á upstream pygame)
            pygame.display.message_box(config.TITLE, message, message_type="error")
        except Exception:
            pass
    log.error(LOG_CRASH.format(key=key, path=report if report is not None else MISSING),
              exc_info=(type(exc), exc, exc.__traceback__) if exc is not None else None)
    return 1


def crash_test_seconds(environ=None):
    """SOLHVORF_CRASH_TEST=<s>: sekúndur þar til Game.play kastar
    RuntimeError(CRASH_TEST_MESSAGE); None ef breytan er ekki sett eða ógild."""
    env = os.environ if environ is None else environ
    value = env.get(ENV_CRASH_TEST)
    if not value:
        return None
    try:
        seconds = float(value)
    except ValueError:
        return None
    if seconds != seconds:              # NaN
        return None
    return max(0.0, seconds)
