"""Slóðir vistunar (v3 · V08; PLAN-V3.md kafli 4 og V08).

Leikurinn vistar í notendamöppu óháð því hvaðan hann er ræstur. Eldri vistun
(`save/save.json` við hlið leiksins eða í núverandi möppu, `config.SAVE_PATH`) er
afrituð þangað EINU SINNI; upprunaskráin er aðeins lesin, aldrei færð né breytt.

- `app_dir()`: mappa keyrsluskrárinnar ef leikurinn er frosinn (`sys.frozen`), annars
  rót verkefnisins (mappan fyrir ofan `solhvorf/`).
- `user_dir()`, í þessari röð: `SOLHVORF_HOME` ef sett; `<app_dir>/save` ef
  `<app_dir>/portable.txt` er til; Windows `%APPDATA%\\Solhvorf` (vanti `APPDATA`:
  `~\\AppData\\Roaming\\Solhvorf`); macOS `~/Library/Application Support/Solhvorf`;
  annars `$XDG_DATA_HOME/solhvorf` (sjálfgefið `~/.local/share/solhvorf`). Býr ekki til
  möppuna.
- `save_file()` = `user_dir()/save.json`; `log_dir()` = `user_dir()/logs`.
- `legacy_saves()`: eldri vistanir sem eru til (`<app_dir>/<SAVE_PATH>`, svo
  `<cwd>/<SAVE_PATH>`), án tvítekninga og án `save_file()` sjálfrar. `[]` ef
  `SOLHVORF_HOME` er sett (próf og tól lesa aldrei `save/` notandans).
- `import_legacy_save()`: afritar fyrstu eldri vistunina í `save_file()` ef hún er ekki
  til; skilar upprunaslóðinni, annars `None`.
- `game_save_path(headless, notices=None)`: `None` ef headless (vistun í minni),
  annars `import_legacy_save()` og svo `save_file()`; `None` líka ef eldri vistun er
  til en afritun hennar brást (ákvörðun A: tilkynningin `legacy_failed` í `notices`).

Flytur ekki inn pygame.
"""

import logging
import os
import shutil
import sys

from .. import config

ENV_HOME = "SOLHVORF_HOME"          # próf og tól: notendamappan sjálf
PORTABLE_FLAG = "portable.txt"      # <app_dir>/portable.txt → vistun í <app_dir>/save
PORTABLE_DIR = "save"
APP_DIR_NAME = "Solhvorf"           # Windows og macOS
XDG_DIR_NAME = "solhvorf"           # Linux og annað
SAVE_NAME = "save.json"
LOG_DIR_NAME = "logs"
IMPORT_TMP_SUFFIX = ".import.tmp"   # afritið fer fyrst hingað og svo os.replace()
NOTICE_LEGACY_FAILED = "legacy_failed"   # ákvörðun A: strings.TOAST["legacy_failed_*"]

log = logging.getLogger("solhvorf.save")


def _home_env():
    """Gildi SOLHVORF_HOME, eða None ef breytan er ekki sett (eða tóm)."""
    value = os.environ.get(ENV_HOME)
    return value if value else None


def _norm(path):
    """Slóð til samanburðar (án þess að snerta diskinn)."""
    return os.path.normcase(os.path.abspath(path))


def app_dir():
    """Mappa leiksins: við hlið keyrsluskrárinnar ef frosinn, annars rót verkefnisins."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    here = os.path.dirname(os.path.abspath(__file__))          # solhvorf/core
    return os.path.dirname(os.path.dirname(here))             # rót verkefnisins


def user_dir():
    """Notendamappa vistunar (sjá röðina efst). Býr ekki til möppuna."""
    home = _home_env()
    if home is not None:
        return os.path.abspath(home)
    base = app_dir()
    if os.path.isfile(os.path.join(base, PORTABLE_FLAG)):
        return os.path.join(base, PORTABLE_DIR)
    if sys.platform.startswith("win"):
        appdata = os.environ.get("APPDATA")
        if not appdata:
            appdata = os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
        return os.path.join(appdata, APP_DIR_NAME)
    if sys.platform == "darwin":
        return os.path.join(os.path.expanduser("~"), "Library", "Application Support",
                            APP_DIR_NAME)
    data_home = os.environ.get("XDG_DATA_HOME")
    if not data_home:
        data_home = os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(data_home, XDG_DIR_NAME)


def save_file():
    return os.path.join(user_dir(), SAVE_NAME)


def log_dir():
    return os.path.join(user_dir(), LOG_DIR_NAME)


def legacy_saves():
    """Eldri vistanir sem eru til: `<app_dir>/<SAVE_PATH>` og `<cwd>/<SAVE_PATH>`, í
    þeirri röð, án tvítekninga og án `save_file()` sjálfrar (portable-hamur). `[]` ef
    SOLHVORF_HOME er sett: þá er ekkert skoðað á diski."""
    if _home_env() is not None:
        return []
    own = _norm(save_file())
    seen = {own}
    found = []
    for base in (app_dir(), os.getcwd()):
        path = os.path.normpath(os.path.join(base, config.SAVE_PATH))
        key = _norm(path)
        if key in seen:
            continue
        seen.add(key)
        if os.path.isfile(path):
            found.append(path)
    return found


def import_legacy_save():
    """Sé `save_file()` ekki til en eldri vistun til: afrituð þangað (mappan búin til) og
    upprunaslóðinni skilað; annars None. Upprunaskráin er AÐEINS lesin (`shutil.copy2`
    í bráðabirgðaskrá og svo `os.replace`, svo hálft afrit verður aldrei `save.json`).
    OSError → None og viðvörun í log."""
    target = save_file()
    source = None
    tmp = target + IMPORT_TMP_SUFFIX
    try:
        if os.path.exists(target):
            return None
        sources = legacy_saves()
        if not sources:
            return None
        source = sources[0]
        folder = os.path.dirname(target)
        if folder:
            os.makedirs(folder, exist_ok=True)
        shutil.copy2(source, tmp)
        os.replace(tmp, target)
    except OSError as exc:
        log.warning("Eldri vistun var ekki afrituð (%s -> %s): %s", source, target, exc)
        try:
            if os.path.isfile(tmp):
                os.remove(tmp)
        except OSError:
            pass
        return None
    log.info("Eldri vistun afrituð: %s -> %s", source, target)
    return source


def game_save_path(headless, notices=None):
    """Slóðin sem `Game` vistar í: None ef headless (aðeins í minni), annars eldri
    vistun afrituð (einu sinni) og `save_file()`.

    Ákvörðun A (samsetning bylgju 2): sé eldri vistun til en `save_file()` enn ekki til
    eftir tilraunina (afritun brást) er skilað None (vistun aðeins í minni þessa
    keyrslu), svo leikurinn búi ALDREI til tóma vistun sem tekur við af þeirri gömlu.
    Þá bætist `(NOTICE_LEGACY_FAILED, {"folder": <notendamappan>})` við `notices` (listi,
    ef gefinn), sem `Game` birtir einu sinni."""
    if headless:
        return None
    import_legacy_save()
    target = save_file()
    if not os.path.exists(target):
        sources = legacy_saves()
        if sources:
            log.warning("Eldri vistun (%s) var ekki afrituð í %s: vistað aðeins í minni "
                        "í þessari keyrslu", sources[0], target)
            if notices is not None:
                notices.append((NOTICE_LEGACY_FAILED,
                                {"folder": os.path.dirname(os.path.abspath(target))}))
            return None
    return target
