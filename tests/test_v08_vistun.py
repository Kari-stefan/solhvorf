"""test_v08_vistun.py (v3 · V08): slóðir, uppfærsla 1 → 2, afrit og sýnileg mistök.

Öll próf vinna í tmp_path eða í notendamöppu prófanna (SOLHVORF_HOME =
build/test_home/<pid>, tests/conftest.py). Ekkert próf les, breytir, afritar né eyðir
neinu í save/ verkefnisins eða í %APPDATA%\\Solhvorf: próf sem fjarlægja SOLHVORF_HOME
setja app_dir, cwd og APPDATA á tmp_path fyrst og staðfesta slóðirnar áður en nokkuð er
kallað.

Próf sem þurfa kóðabúta V08 í solhvorf/game.py og solhvorf/ui/hud.py (samsetning):
test_failed_save_toasts_once, test_notices_become_toasts, test_text_toast_*,
test_tests_never_read_project_save (Game í glugga notar paths.game_save_path).
"""

import builtins
import copy
import io
import json
import logging
import os
import shutil
import sys
from types import SimpleNamespace

import pytest

from solhvorf import config, content
from solhvorf.config import SAVE_VERSION
from solhvorf.core import paths
from solhvorf.meta import save as save_mod
from solhvorf.meta.save import (SaveManager, clamp, default_save, migrate,
                                migrate_0_to_1, migrate_1_to_2)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_SAVE_DIR = os.path.join(ROOT, "save")

# ── Föst v1-gögn (DESIGN.md kafli 25), óháð kóðanum ──
_ACH_IDS_16 = ("first_light", "daybreak", "new_clothes", "solstice", "untouched",
               "in_the_dark", "last_drop", "thief_caught", "stone_garden", "collector",
               "master", "before_dawn", "rune_master", "knitting", "dancer",
               "perseverance")
V1_SECTION_25 = {
    "version": 1,
    "meta": {
        "silver": 0,
        "garments": {"vettlingar": 0, "hufa": 0, "skor": 0, "sokkar": 0, "trefill": 0,
                     "peysa": 0},
        "weapons_unlocked": ["atgeir"],
        "selected_weapon": "atgeir",
        "bosses_defeated": {"natttroll": 0, "jolakottur": 0, "gryla": 0},
        "intros_seen": [],
        "hints_seen": [],
    },
    "settings": {"master_volume": 0.8, "sfx_volume": 1.0, "music_volume": 0.6,
                 "muted": False, "fullscreen": False, "vsync": True, "screen_shake": 1.0,
                 "damage_numbers": True, "show_fps": False},
    "achievements": {aid: {"unlocked": False, "date": None, "progress": 0}
                     for aid in _ACH_IDS_16},
    "stats": {"runs_started": 0, "runs_won": 0, "total_kills": 0, "kills_by_enemy": {},
              "bosses_defeated": {}, "deaths_by_source": {}, "total_silver": 0,
              "playtime_s": 0, "best_time_s": None, "highest_biome": 0, "damage_dealt": 0,
              "hearts_lost": 0, "dashes": 0, "iframe_dodges": 0, "dark_kills": 0,
              "braziers_lit": 0, "flares": 0, "oil_stolen_back": 0, "runs_by_weapon": {},
              "wins_by_weapon": {}},
    "run_history": [],
}


def _v1_with_progress():
    d = copy.deepcopy(V1_SECTION_25)
    m = d["meta"]
    m["silver"] = 345
    m["garments"].update({"vettlingar": 3, "hufa": 2, "peysa": 1})
    m["weapons_unlocked"] = ["atgeir", "sax", "slongva"]
    m["selected_weapon"] = "slongva"
    m["bosses_defeated"] = {"natttroll": 4, "jolakottur": 2, "gryla": 1}
    m["intros_seen"] = ["natttroll"]
    m["hints_seen"] = ["Ljósið þitt dvínar — þú sérð"]
    d["settings"]["music_volume"] = 0.25
    d["settings"]["muted"] = True
    d["achievements"]["first_light"] = {"unlocked": True, "date": "2026-12-21T16:42:10",
                                        "progress": 0}
    d["achievements"]["dancer"] = {"unlocked": False, "date": None, "progress": 37}
    s = d["stats"]
    s.update({"runs_started": 12, "runs_won": 1, "total_kills": 480,
              "kills_by_enemy": {"draugur": 200, "nykur": 30}, "best_time_s": 1312.5,
              "highest_biome": 3, "runs_by_weapon": {"atgeir": 10, "sax": 2}})
    d["run_history"] = [{"date": "2026-12-21T16:42:10", "weapon": "atgeir",
                         "result": "death", "biome_reached": 2, "rooms_cleared": 7,
                         "time_s": 644.2, "kills": 49, "silver": 131,
                         "runes": ["sol", "tyr"], "seed": 20261221,
                         "killed_by": "jolakottur"}]
    return d


def _write_json(path, data):
    text = json.dumps(data, ensure_ascii=False, indent=2)
    path.write_text(text, encoding="utf-8")
    return path.read_bytes()


def _contains(big, small, where="data"):
    """Allt í small er óbreytt í big (big má hafa fleiri lykla í dict)."""
    if isinstance(small, dict):
        assert isinstance(big, dict), where
        for key, value in small.items():
            assert key in big, f"{where}.{key} vantar"
            _contains(big[key], value, f"{where}.{key}")
    else:
        assert big == small, where


def _temp_registry(monkeypatch, achievements=False):
    """Tímabundin Registry sem meta/save.py les (í stað content.REGISTRY)."""
    targets = SimpleNamespace(strings=SimpleNamespace(ACHIEVEMENTS={})) if achievements \
        else SimpleNamespace()
    reg = content.Registry(targets=targets)
    monkeypatch.setattr(save_mod, "_registry", lambda: reg)
    return reg


def _isolate_paths(monkeypatch, tmp_path):
    """Fjarlægir SOLHVORF_HOME EFTIR að app_dir, cwd, APPDATA, XDG og heimamappan hafa
    verið sett á tmp_path; staðfestir að allar slóðir paths eru undir tmp_path."""
    app = tmp_path / "app"
    app.mkdir()
    appdata = tmp_path / "appdata"
    home = tmp_path / "home"
    monkeypatch.setattr(paths, "app_dir", lambda: str(app))
    monkeypatch.chdir(app)
    monkeypatch.setenv("APPDATA", str(appdata))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.delenv("SOLHVORF_HOME", raising=False)
    root = os.path.normcase(str(tmp_path))
    for p in [paths.user_dir(), paths.save_file(), *paths.legacy_saves(), os.getcwd()]:
        assert os.path.commonpath([os.path.normcase(os.path.abspath(p)), root]) == root, p
    return app, appdata


# ── Slóðir ────────────────────────────────────────
def test_user_dir_order(tmp_path, monkeypatch):
    app = tmp_path / "app"
    app.mkdir()
    home = tmp_path / "home"
    monkeypatch.setattr(paths, "app_dir", lambda: str(app))
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(sys, "platform", "win32")
    # 1. SOLHVORF_HOME ræður öllu, líka portable.txt
    (app / "portable.txt").write_text("", encoding="utf-8")
    monkeypatch.setenv("SOLHVORF_HOME", str(tmp_path / "heima"))
    assert paths.user_dir() == str(tmp_path / "heima")
    assert paths.save_file() == str(tmp_path / "heima" / "save.json")
    assert paths.log_dir() == str(tmp_path / "heima" / "logs")
    # 2. portable.txt → <app_dir>/save
    monkeypatch.delenv("SOLHVORF_HOME")
    assert paths.user_dir() == str(app / "save")
    (app / "portable.txt").unlink()
    # 3. Windows: %APPDATA%\Solhvorf; vanti APPDATA: ~\AppData\Roaming\Solhvorf
    assert paths.user_dir() == str(tmp_path / "appdata" / "Solhvorf")
    monkeypatch.delenv("APPDATA")
    assert paths.user_dir() == str(home / "AppData" / "Roaming" / "Solhvorf")
    # 4. macOS
    monkeypatch.setattr(sys, "platform", "darwin")
    assert paths.user_dir() == str(home / "Library" / "Application Support" / "Solhvorf")
    # 5. Annað: $XDG_DATA_HOME/solhvorf, sjálfgefið ~/.local/share/solhvorf
    monkeypatch.setattr(sys, "platform", "linux")
    assert paths.user_dir() == str(tmp_path / "xdg" / "solhvorf")
    monkeypatch.delenv("XDG_DATA_HOME")
    assert paths.user_dir() == str(home / ".local" / "share" / "solhvorf")
    # Býr ekki til möppuna
    assert sorted(os.listdir(tmp_path)) == ["app"]


def test_app_dir_frozen(tmp_path, monkeypatch):
    assert paths.app_dir() == ROOT
    exe = tmp_path / "Solhvorf" / "Solhvorf.exe"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe))
    assert paths.app_dir() == str(tmp_path / "Solhvorf")


def test_legacy_saves_empty_with_home():
    home = os.environ.get("SOLHVORF_HOME")
    assert home, "tests/conftest.py setur SOLHVORF_HOME"
    base = os.path.normcase(os.path.join(ROOT, "build", "test_home"))
    assert os.path.dirname(os.path.normcase(os.path.abspath(home))) == base
    assert paths.legacy_saves() == []
    assert paths.user_dir() == os.path.abspath(home)
    assert paths.game_save_path(True) is None


def test_legacy_save_copied_once_never_modified(tmp_path, monkeypatch):
    app, appdata = _isolate_paths(monkeypatch, tmp_path)
    legacy = app / "save" / "save.json"
    legacy.parent.mkdir()
    original = _write_json(legacy, _v1_with_progress())
    os.utime(legacy, ns=(1_700_000_000_000_000_000, 1_700_000_000_000_000_000))
    before = os.stat(legacy)
    # cwd/save er sama skrá og app_dir/save: aðeins ein
    assert paths.legacy_saves() == [str(legacy)]
    target = appdata / "Solhvorf" / "save.json"
    assert paths.save_file() == str(target)

    assert paths.import_legacy_save() == str(legacy)
    assert target.read_bytes() == original
    assert paths.import_legacy_save() is None           # annað kall: þegar til
    # Leikurinn hleður og vistar afritið: upprunaskráin er óbreytt
    assert paths.game_save_path(False) == str(target)
    sm = SaveManager(paths.game_save_path(False))
    data = sm.load()
    data["meta"]["silver"] += 1
    assert sm.save(data)
    after = os.stat(legacy)
    assert after.st_mtime_ns == before.st_mtime_ns
    assert after.st_size == before.st_size
    assert legacy.read_bytes() == original
    assert sorted(os.listdir(legacy.parent)) == ["save.json"]
    # portable-hamur: save_file() er sjálf eldri slóðin og er ekki talin með
    (app / "portable.txt").write_text("", encoding="utf-8")
    assert paths.save_file() == str(legacy)
    assert paths.legacy_saves() == []


def test_legacy_save_prefers_app_dir_then_cwd(tmp_path, monkeypatch):
    app, appdata = _isolate_paths(monkeypatch, tmp_path)
    other = tmp_path / "annad"
    (other / "save").mkdir(parents=True)
    in_cwd = _write_json(other / "save" / "save.json", {"version": 1, "meta": {"silver": 7}})
    monkeypatch.chdir(other)
    assert paths.legacy_saves() == [str(other / "save" / "save.json")]
    (app / "save").mkdir()
    _write_json(app / "save" / "save.json", {"version": 1, "meta": {"silver": 3}})
    assert paths.legacy_saves() == [str(app / "save" / "save.json"),
                                    str(other / "save" / "save.json")]
    assert paths.import_legacy_save() == str(app / "save" / "save.json")
    assert json.loads((appdata / "Solhvorf" / "save.json").read_text("utf-8"))["meta"] \
        == {"silver": 3}
    assert (other / "save" / "save.json").read_bytes() == in_cwd


def test_legacy_copy_failure_returns_none(tmp_path, monkeypatch, caplog):
    app, appdata = _isolate_paths(monkeypatch, tmp_path)
    (app / "save").mkdir()
    original = _write_json(app / "save" / "save.json", _v1_with_progress())

    def broken(src, dst, **kw):
        raise PermissionError("gervivilla")

    monkeypatch.setattr(paths.shutil, "copy2", broken)
    with caplog.at_level(logging.WARNING, logger="solhvorf.save"):
        assert paths.import_legacy_save() is None
    assert any("gervivilla" in r.getMessage() for r in caplog.records)
    assert not (appdata / "Solhvorf" / "save.json").exists()
    assert (app / "save" / "save.json").read_bytes() == original


# ── Útgáfa og uppfærsla ───────────────────────────
def test_save_version_is_2():
    assert SAVE_VERSION == 2 == config.SAVE_VERSION
    assert default_save()["version"] == 2
    assert save_mod.MIGRATIONS == {0: migrate_0_to_1, 1: migrate_1_to_2}


def test_migrate_1_to_2_is_pure():
    src = {"version": 1, "meta": {"silver": 5}}
    out = migrate_1_to_2(src)
    assert out == {"version": 2, "meta": {"silver": 5}, "upgrades": []}
    assert src == {"version": 1, "meta": {"silver": 5}}
    assert migrate_0_to_1({"meta": {"silver": 1}})["version"] == 1
    assert migrate({"meta": {"silver": 1}})["version"] == 2


def test_v1_to_v2_keeps_everything(tmp_path):
    path = tmp_path / "save.json"
    v1 = _v1_with_progress()
    original = _write_json(path, v1)
    sm = SaveManager(path)
    data = sm.load()
    assert data["version"] == 2
    assert data["upgrades"] == [uid for uid, _ in content.REGISTRY.save_upgrades]
    expected = copy.deepcopy(v1)
    del expected["version"]
    _contains(data, expected)
    assert sm.notices == []
    assert not (tmp_path / "save.v1.bak.json").exists()     # ekkert skrifað við hleðslu
    assert path.read_bytes() == original

    assert sm.save(data)
    v1_bak = tmp_path / "save.v1.bak.json"
    assert v1_bak.read_bytes() == original
    assert (tmp_path / "save.bak.json").read_bytes() == original
    assert json.loads(path.read_text("utf-8"))["version"] == 2
    data["meta"]["silver"] = 999
    assert sm.save(data)
    assert v1_bak.read_bytes() == original
    # Næsta keyrsla: v2 á diski, v1-afritið helst
    sm2 = SaveManager(path)
    again = sm2.load()
    assert again["meta"]["silver"] == 999
    again["meta"]["silver"] = 1000
    assert sm2.save(again)
    assert v1_bak.read_bytes() == original
    assert sorted(os.listdir(tmp_path)) == ["save.bak.json", "save.json", "save.v1.bak.json"]


def test_v1_bak_never_overwritten(tmp_path):
    path = tmp_path / "save.json"
    (tmp_path / "save.v1.bak.json").write_text("eldra afrit", encoding="utf-8")
    _write_json(path, _v1_with_progress())
    sm = SaveManager(path)
    assert sm.save(sm.load())
    assert (tmp_path / "save.v1.bak.json").read_text("utf-8") == "eldra afrit"


def test_v1_without_progress_equals_default(tmp_path):
    # default_save() með ÖLLUM skráningum efnispakkanna (conftest kallar ensure_loaded)
    assert content.REGISTRY.loaded
    for i, v1 in enumerate(({"version": 1}, V1_SECTION_25)):
        path = tmp_path / f"s{i}" / "save.json"
        path.parent.mkdir()
        _write_json(path, v1)
        data = SaveManager(path).load()
        assert data == default_save()


def test_v0_to_v2(tmp_path):
    path = tmp_path / "save.json"
    original = _write_json(path, {"meta": {"silver": 50, "garments": {"hufa": 2}}})
    sm = SaveManager(path)
    data = sm.load()
    assert data["version"] == 2
    assert data["meta"]["silver"] == 50 and data["meta"]["garments"]["hufa"] == 2
    assert data["upgrades"] == default_save()["upgrades"]
    expected = default_save()
    expected["meta"]["silver"] = 50
    expected["meta"]["garments"]["hufa"] = 2
    assert data == expected
    assert sm.save(data)
    assert (tmp_path / "save.v0.bak.json").read_bytes() == original


def test_newer_version_copied_and_kept(tmp_path):
    path = tmp_path / "save.json"
    newer = {"version": 3, "framtid": {"a": [1, 2]}, "meta": {"silver": 9, "nytt": True},
             "upgrades": ["v99_framtid"]}
    original = _write_json(path, newer)
    sm = SaveManager(path)
    data = sm.load()
    assert data["version"] == 3
    assert data["framtid"] == {"a": [1, 2]}
    assert data["meta"]["silver"] == 9 and data["meta"]["nytt"] is True
    assert data["meta"]["garments"] == default_save()["meta"]["garments"]
    assert "v99_framtid" in data["upgrades"]
    assert sm.notices == [("newer", {"name": "save.v3.newer.json"})]
    copy_path = tmp_path / "save.v3.newer.json"
    assert copy_path.read_bytes() == original
    assert sm.save(data)
    assert json.loads(path.read_text("utf-8"))["version"] == 3
    # Önnur ræsing með breyttri skrá: hreina afritið er ekki yfirskrifað
    data["meta"]["silver"] = 10
    assert sm.save(data)
    sm2 = SaveManager(path)
    assert sm2.load()["meta"]["silver"] == 10
    assert sm2.notices == [("newer", {"name": "save.v3.newer.json"})]
    assert copy_path.read_bytes() == original


# ── Afrit og skemmdar skrár ───────────────────────
def test_bak_written_once_per_manager(tmp_path):
    path = tmp_path / "save.json"
    bak = tmp_path / "save.bak.json"
    sm1 = SaveManager(path)
    d = sm1.load()                       # ný skrá: ekkert á diski til að afrita
    d["meta"]["silver"] = 1
    assert sm1.save(d)
    assert not bak.exists()
    sm2 = SaveManager(path)
    d = sm2.load()
    d["meta"]["silver"] = 2
    assert sm2.save(d)
    assert json.loads(bak.read_text("utf-8"))["meta"]["silver"] == 1
    d["meta"]["silver"] = 3
    assert sm2.save(d)
    assert json.loads(bak.read_text("utf-8"))["meta"]["silver"] == 1
    sm3 = SaveManager(path)
    d = sm3.load()
    d["meta"]["silver"] = 4
    assert sm3.save(d)
    assert json.loads(bak.read_text("utf-8"))["meta"]["silver"] == 3
    assert sorted(os.listdir(tmp_path)) == ["save.bak.json", "save.json"]


def test_failed_first_save_still_backs_up_next_time(tmp_path, monkeypatch):
    path = tmp_path / "save.json"
    bak = tmp_path / "save.bak.json"
    SaveManager(path).load()
    sm = SaveManager(path)
    d = sm.load()
    d["meta"]["silver"] = 5
    d["ekki_json"] = {1, 2}              # json.dump bregst: ekkert skrifað
    assert sm.save(d) is False
    del d["ekki_json"]
    assert sm.save(d) is True
    assert json.loads(bak.read_text("utf-8"))["meta"]["silver"] == 0
    assert json.loads(path.read_text("utf-8"))["meta"]["silver"] == 5


@pytest.mark.parametrize("bad", ['{"meta": ', "[1, 2]", "", "null", '"texti"'])
def test_corrupt_falls_back_to_bak(tmp_path, bad):
    path = tmp_path / "save.json"
    good = default_save()
    good["meta"]["silver"] = 123
    bak_bytes = _write_json(tmp_path / "save.bak.json", good)
    path.write_text(bad, encoding="utf-8")
    sm = SaveManager(path)
    data = sm.load()
    assert data["meta"]["silver"] == 123
    assert data == clamp(copy.deepcopy(good))
    assert sm.notices == [("from_backup", {})]
    assert (tmp_path / "save.corrupt.json").read_text("utf-8") == bad
    assert json.loads(path.read_text("utf-8")) == data
    assert (tmp_path / "save.bak.json").read_bytes() == bak_bytes
    data["meta"]["silver"] = 124
    assert sm.save(data)
    assert (tmp_path / "save.bak.json").read_bytes() == bak_bytes


def test_corrupt_with_type_error_falls_back_to_bak(tmp_path, monkeypatch):
    path = tmp_path / "save.json"
    good = default_save()
    good["meta"]["silver"] = 77
    _write_json(tmp_path / "save.bak.json", good)
    _write_json(path, {"version": 2, "meta": {"silver": 1}})
    real = save_mod.clamp
    calls = []

    def fragile(data):
        calls.append(data["meta"]["silver"])
        if data["meta"]["silver"] == 1:
            raise TypeError("gervitegundavilla")
        return real(data)

    monkeypatch.setattr(save_mod, "clamp", fragile)
    sm = SaveManager(path)
    data = sm.load()
    assert data["meta"]["silver"] == 77
    assert sm.notices == [("from_backup", {})]
    assert (tmp_path / "save.corrupt.json").exists()


def test_corrupt_bak_v1_is_upgraded(tmp_path):
    path = tmp_path / "save.json"
    bak_bytes = _write_json(tmp_path / "save.bak.json", _v1_with_progress())
    path.write_text("{ ónýtt", encoding="utf-8")
    sm = SaveManager(path)
    data = sm.load()
    assert data["version"] == 2 and data["meta"]["silver"] == 345
    assert sm.notices == [("from_backup", {})]
    assert (tmp_path / "save.v1.bak.json").read_bytes() == bak_bytes


def test_corrupt_without_usable_bak_gives_defaults(tmp_path):
    path = tmp_path / "save.json"
    (tmp_path / "save.bak.json").write_text("[ líka ónýtt", encoding="utf-8")
    path.write_text("{ ónýtt", encoding="utf-8")
    sm = SaveManager(path)
    assert sm.load() == default_save()
    assert sm.notices == [("corrupt", {})]
    assert (tmp_path / "save.corrupt.json").read_text("utf-8") == "{ ónýtt"
    assert (tmp_path / "save.bak.json").read_text("utf-8") == "[ líka ónýtt"
    assert json.loads(path.read_text("utf-8")) == default_save()


def test_corrupt_file_never_overwrites_bak(tmp_path, monkeypatch):
    """Endurnefning skemmdu skrárinnar bregst: hún fer samt aldrei yfir save.bak.json."""
    path = tmp_path / "save.json"
    good = default_save()
    good["meta"]["silver"] = 55
    bak_bytes = _write_json(tmp_path / "save.bak.json", good)
    path.write_text("{ ónýtt", encoding="utf-8")
    real_replace = os.replace
    corrupt = os.fspath(tmp_path / "save.corrupt.json")

    def no_rename(src, dst, *a, **kw):
        if os.fspath(dst) == corrupt:
            raise PermissionError("gervivilla")
        return real_replace(src, dst, *a, **kw)

    monkeypatch.setattr(os, "replace", no_rename)
    sm = SaveManager(path)
    data = sm.load()
    assert data["meta"]["silver"] == 55
    data["meta"]["silver"] = 56
    assert sm.save(data)
    assert (tmp_path / "save.bak.json").read_bytes() == bak_bytes


def test_fsync_called(tmp_path, monkeypatch):
    calls = []
    real_fsync, real_replace = os.fsync, os.replace

    def fsync(fd):
        calls.append("fsync")
        return real_fsync(fd)

    def replace(src, dst, *a, **kw):
        calls.append(("replace", os.path.basename(os.fspath(src)),
                      os.path.basename(os.fspath(dst))))
        return real_replace(src, dst, *a, **kw)

    monkeypatch.setattr(os, "fsync", fsync)
    monkeypatch.setattr(os, "replace", replace)
    path = tmp_path / "save.json"
    assert SaveManager(path).save(default_save())
    assert calls == ["fsync", ("replace", "save.tmp", "save.json")]


def test_notices_reset_each_load(tmp_path):
    path = tmp_path / "save.json"
    path.write_text("{ ónýtt", encoding="utf-8")
    sm = SaveManager(path)
    sm.load()
    assert sm.notices == [("corrupt", {})]
    sm.load()
    assert sm.notices == []
    assert SaveManager(None).notices == []


# ── Vistunarlyklar efnispakka ─────────────────────
def test_save_default_and_upgrade(tmp_path, monkeypatch):
    reg = _temp_registry(monkeypatch)
    reg.save_default(("settings", "mono"), False)
    reg.save_default(("meta", "level"), 3, clamp=lambda v: max(0, min(5, v)))
    reg.save_default(("meta", "unlocks"), [])
    reg.save_default(("meta", "brothaett"), 1, clamp=lambda v: 1 // (v - 7))
    reg.save_default(("v08", "frjalst"), None)
    d = default_save()
    assert d["settings"]["mono"] is False and d["meta"]["level"] == 3
    assert d["meta"]["unlocks"] == [] and d["v08"] == {"frjalst": None}
    d["meta"]["unlocks"].append("x")
    assert default_save()["meta"]["unlocks"] == []          # djúpt afrit
    # Tvítekning → ValueError (við skráningu)
    with pytest.raises(ValueError):
        reg.save_default(("settings", "mono"), True)
    with pytest.raises(ValueError):
        reg.save_default(("meta", "tuple"), (1, 2))          # breytist í JSON
    with pytest.raises(ValueError):
        reg.save_default(("meta", "mengi"), {1, 2})
    with pytest.raises(ValueError):
        reg.save_default(("meta", "ekki_fall"), 1, clamp=5)

    # Sjálfgildi fyllt, röng tegund → sjálfgildi, clamp keyrt (kast → sjálfgildi)
    path = tmp_path / "save.json"
    _write_json(path, {"version": 2, "upgrades": [],
                       "settings": {"mono": "já"},
                       "meta": {"level": 9, "brothaett": 7, "unlocks": "rangt"},
                       "v08": {"frjalst": {"hvad": "sem er"}}})
    data = SaveManager(path).load()
    assert data["settings"]["mono"] is False
    assert data["meta"]["level"] == 5
    assert data["meta"]["brothaett"] == 1
    assert data["meta"]["unlocks"] == []
    assert data["v08"]["frjalst"] == {"hvad": "sem er"}
    _write_json(path, {"version": 2, "meta": {"level": "x"}})
    assert SaveManager(path).load()["meta"]["level"] == 3
    _write_json(path, {"version": 2, "meta": {"level": True}})
    assert SaveManager(path).load()["meta"]["level"] == 3
    _write_json(path, {"version": 2, "meta": {"level": -2.5}})
    assert SaveManager(path).load()["meta"]["level"] == 0

    # Uppfærsla keyrir einu sinni og aldrei á nýrri vistun
    runs = []

    def gift(data):
        runs.append(data["meta"]["silver"])
        data["meta"]["silver"] += 100

    reg.save_upgrade("v08_gjof", gift)
    with pytest.raises(ValueError):
        reg.save_upgrade("v08_gjof", gift)
    with pytest.raises(ValueError):
        reg.save_upgrade("v08_ekki_fall", None)
    assert default_save()["upgrades"] == ["v08_gjof"]
    _write_json(path, {"version": 2, "upgrades": [], "meta": {"silver": 5}})
    sm = SaveManager(path)
    data = sm.load()
    assert data["meta"]["silver"] == 105 and data["upgrades"] == ["v08_gjof"]
    assert sm.save(data)
    assert SaveManager(path).load()["meta"]["silver"] == 105
    assert runs == [5]
    fresh = tmp_path / "ny" / "save.json"
    assert SaveManager(fresh).load()["upgrades"] == ["v08_gjof"]
    assert runs == [5]
    v1 = tmp_path / "v1.json"
    _write_json(v1, {"version": 1, "meta": {"silver": 1}})
    assert SaveManager(v1).load()["meta"]["silver"] == 101
    assert runs == [5, 1]

    # Uppfærsla sem kastar skemmir ekkert: sleppt, ekki merkt, reynd næst
    tries = []

    def broken(data):
        tries.append(1)
        data["meta"]["silver"] = -1
        data["meta"]["weapons_unlocked"] = "ónýtt"
        raise RuntimeError("gervivilla")

    reg.save_upgrade("v08_brotin", broken)
    _write_json(path, {"version": 2, "upgrades": ["v08_gjof"], "meta": {"silver": 7}})
    sm = SaveManager(path)
    data = sm.load()
    assert data["meta"]["silver"] == 7
    assert data["meta"]["weapons_unlocked"] == ["atgeir"]
    assert data["upgrades"] == ["v08_gjof"]
    assert isinstance(sm.last_error, RuntimeError)
    assert sm.notices == [] and not (tmp_path / "save.corrupt.json").exists()
    assert sm.save(data)
    SaveManager(path).load()
    assert len(tries) == 2


def test_save_default_path_in_section_25_raises(monkeypatch):
    for bad in (("settings", "fullscreen"), ("meta",), ("meta", "silver", "x"),
                ("stats", "best_time_s", "x"), ("version",), ("upgrades",),
                ("upgrades", "x"), ("achievements", "first_light")):
        reg = _temp_registry(monkeypatch)
        reg.save_default(bad, 0)
        with pytest.raises(ValueError):
            default_save()
    reg = _temp_registry(monkeypatch)
    reg.save_default(("stats", "kills_by_enemy", "v08_vera"), 0)   # foreldri er dict
    assert default_save()["stats"]["kills_by_enemy"] == {"v08_vera": 0}


def test_registration_error_is_not_a_corrupt_save(tmp_path, monkeypatch):
    path = tmp_path / "save.json"
    original = _write_json(path, _v1_with_progress())
    reg = _temp_registry(monkeypatch)
    reg.save_default(("settings", "fullscreen"), 0)
    with pytest.raises(ValueError):
        SaveManager(path).load()
    assert path.read_bytes() == original
    assert sorted(os.listdir(tmp_path)) == ["save.json"]


def test_string_path_is_top_level_key(monkeypatch):
    reg = _temp_registry(monkeypatch)
    reg.save_default("controls", {"dash": "space"})
    assert reg.save_defaults == [(("controls",), {"dash": "space"})]
    with pytest.raises(ValueError):
        reg.save_default("settings.mono", False)
    assert reg.save_defaults == [(("controls",), {"dash": "space"})]
    d = default_save()
    assert d["controls"] == {"dash": "space"}
    assert "settings.mono" not in d and "mono" not in d["settings"]


def test_registered_achievements_in_default_save(monkeypatch):
    reg = _temp_registry(monkeypatch, achievements=True)
    reg.achievement("v08_afrek", "Afrek", "Skilyrði.", check=lambda *a: False)
    achievements = default_save()["achievements"]
    assert tuple(achievements)[:16] == save_mod._BASE_ACHIEVEMENT_IDS == _ACH_IDS_16
    assert list(achievements)[-1] == "v08_afrek"
    assert achievements["v08_afrek"] == {"unlocked": False, "date": None, "progress": 0}
    # Raunverulega skráin: _ACHIEVEMENT_IDS = grunnurinn + afrek pakkanna
    assert save_mod._ACHIEVEMENT_IDS == _ACH_IDS_16 + tuple(
        a for a in content.REGISTRY.achievements if a not in _ACH_IDS_16)


def test_registered_values_roundtrip(tmp_path, monkeypatch):
    for i, make in enumerate((lambda: None, lambda: _temp_registry(monkeypatch))):
        reg = make()
        if reg is not None:
            reg.save_default(("settings", "mono"), False)
            reg.save_default("controls", {"dash": "space", "listi": [1, 2.5, None]})
            reg.save_default(("meta", "unlocks"), ["a"], clamp=list)
            reg.save_upgrade("v08_u", lambda d: d)
        path = tmp_path / f"r{i}" / "save.json"
        d = default_save()
        assert SaveManager(path).save(d)
        assert SaveManager(path).load() == d == default_save()


# ── Leikurinn og notendamappan ────────────────────
def _under(path, folder):
    try:
        p = os.path.normcase(os.path.abspath(os.fsdecode(path)))
    except TypeError:
        return False
    f = os.path.normcase(os.path.abspath(folder))
    try:
        return os.path.commonpath([p, f]) == f
    except ValueError:
        return False


def test_tests_never_read_project_save(monkeypatch):
    """Game í glugga (dummy-rekill) með SOLHVORF_HOME úr conftest: hleðsla, vistun og
    lokun snerta ekkert undir <app_dir>/save. Hvert kall þangað er skráð og STÖÐVAÐ
    (PermissionError) áður en það nær á diskinn, svo prófið sjálft snertir save/ ekki."""
    from solhvorf.game import Game
    import pygame
    forbidden = os.path.join(paths.app_dir(), "save")
    assert _under(os.path.join(ROOT, "save", "save.json"), forbidden)
    seen = []

    def guard(name, real, arg_index=(0,)):
        def wrapper(*args, **kwargs):
            for i in arg_index:
                if i < len(args) and isinstance(args[i], (str, bytes, os.PathLike)) \
                        and _under(args[i], forbidden):
                    seen.append((name, os.fsdecode(args[i])))
                    raise PermissionError(f"V08-próf: {name} á save/ verkefnisins")
            return real(*args, **kwargs)
        return wrapper

    monkeypatch.setattr(builtins, "open", guard("open", builtins.open))
    monkeypatch.setattr(io, "open", guard("io.open", io.open))
    monkeypatch.setattr(os, "open", guard("os.open", os.open))
    monkeypatch.setattr(os, "stat", guard("os.stat", os.stat))
    monkeypatch.setattr(os, "lstat", guard("os.lstat", os.lstat))
    monkeypatch.setattr(os, "mkdir", guard("os.mkdir", os.mkdir))
    monkeypatch.setattr(os, "remove", guard("os.remove", os.remove))
    monkeypatch.setattr(os, "replace", guard("os.replace", os.replace, (0, 1)))
    monkeypatch.setattr(os, "rename", guard("os.rename", os.rename, (0, 1)))
    monkeypatch.setattr(shutil, "copy2", guard("shutil.copy2", shutil.copy2, (0, 1)))
    home = os.environ["SOLHVORF_HOME"]
    before = set(os.listdir(home)) if os.path.isdir(home) else set()
    game = None
    try:
        game = Game(headless=False, audio=False)
        game.save()
        game.close()
    finally:
        monkeypatch.undo()
        pygame.display.set_mode((1, 1))
        pygame.event.clear()        # atburðir gluggans (WindowFocusLost) leka ekki í næsta próf
        # Skrár sem prófið bjó til í build/test_home/<pid> eru fjarlægðar (önnur próf
        # sömu keyrslu sjá notendamöppuna eins og hún var).
        if os.path.isdir(home):
            for name in set(os.listdir(home)) - before:
                full = os.path.join(home, name)
                if os.path.isfile(full):
                    os.remove(full)
    assert seen == []
    assert game is not None and game.saves.path == paths.save_file()
    assert _under(game.saves.path, home)


def test_headless_never_touches_user_dir(tmp_path, monkeypatch):
    from solhvorf.game import Game
    appdata = tmp_path / "appdata"
    home = tmp_path / "home"
    cwd = tmp_path / "cwd"
    for folder in (appdata, home, cwd):
        folder.mkdir()
    monkeypatch.setenv("APPDATA", str(appdata))
    monkeypatch.setenv("SOLHVORF_HOME", str(home))
    monkeypatch.chdir(cwd)
    game = Game(headless=True)
    assert game.saves.path is None
    game.save_data["meta"]["silver"] = 3
    game.save()
    game.close()
    assert [os.listdir(f) for f in (appdata, home, cwd)] == [[], [], []]


def test_failed_save_toasts_once(tmp_path, caplog):
    """Eftir samsetningu (Game.notify og toast þegar vistun bregst)."""
    from solhvorf.game import Game
    folder = tmp_path / "er_mappa"
    folder.mkdir()
    game = Game(headless=True, save_path=folder, audio=False)
    game.toasts.clear()
    with caplog.at_level(logging.WARNING, logger="solhvorf.save"):
        assert game.save() is False
        assert game.save() is False
    texts = [t for t in game.toasts if isinstance(t, tuple)]
    assert texts == [("text", "Ekki tókst að vista", os.path.dirname(os.fspath(folder)))]
    assert sum(r.name == "solhvorf.save" for r in caplog.records) >= 2
    assert folder.is_dir() and os.listdir(folder) == []


def test_notices_become_toasts(tmp_path):
    """Eftir samsetningu: SaveManager.notices fara í Game.toasts sem ("text", …)."""
    from solhvorf.game import Game
    path = tmp_path / "save.json"
    path.write_text("{ ónýtt", encoding="utf-8")
    game = Game(headless=True, save_path=path, audio=False)
    assert ("text", "Vistunin var skemmd",
            "Byrjað upp á nýtt · save.corrupt.json geymd") in game.toasts
    path2 = tmp_path / "n" / "save.json"
    path2.parent.mkdir()
    _write_json(path2, {"version": 3})
    game2 = Game(headless=True, save_path=path2, audio=False)
    assert ("text", "Vistun úr nýrri útgáfu", "Afrit: save.v3.newer.json") in game2.toasts


def test_toast_texts_registered():
    from solhvorf import strings
    for key in ("save_failed", "from_backup", "corrupt", "newer"):
        assert strings.TOAST[key + "_title"] and key + "_body" in strings.TOAST
    assert strings.TOAST["save_failed_title"] == "Ekki tókst að vista"
    assert strings.TOAST["save_failed_body"].format(folder="C:/x") == "C:/x"
    assert strings.TOAST["newer_body"].format(name="save.v3.newer.json") \
        == "Afrit: save.v3.newer.json"
    assert strings.TOAST["title"] == "Achievement opnað"


def test_text_toast_has_danger_border():
    """Eftir samsetningu (draw_toast teiknar ("text", titill, lína))."""
    import pygame
    from solhvorf.config import UI
    from solhvorf.render.assets import AssetFactory
    from solhvorf.ui.hud import draw_toast, toast_rect
    surf = pygame.Surface((1280, 720))
    assets = AssetFactory()
    long_line = "C:\\" + "\\".join(["mjog_long_mappa"] * 20)
    rect = draw_toast(surf, assets, ("text", "Ekki tókst að vista", long_line), 1000.0)
    assert rect == toast_rect()
    assert tuple(surf.get_at((rect.x, rect.y + rect.h // 2)))[:3] \
        == tuple(pygame.Color(UI["danger"]))[:3]
    ach = pygame.Surface((1280, 720))
    rect2 = draw_toast(ach, assets, "first_light", 1000.0)
    assert tuple(ach.get_at((rect2.x, rect2.y + rect2.h // 2)))[:3] \
        == tuple(pygame.Color(UI["ok"]))[:3]


def test_text_toast_line_shortened_from_left():
    """Eftir samsetningu: of löng lína stytt frá vinstri með „…“ að toast_rect().w − 20."""
    from solhvorf.render.assets import AssetFactory
    from solhvorf.ui.hud import TOAST_L, toast_line_fit, toast_rect
    font = AssetFactory().font(TOAST_L["name"]["size"])
    max_w = toast_rect().w - 20
    assert toast_line_fit(font, "C:/stutt", max_w) == "C:/stutt"
    long_line = "C:/" + "/".join(["mjog_long_mappa"] * 20) + "/Solhvorf"
    fitted = toast_line_fit(font, long_line, max_w)
    assert fitted.startswith("…") and fitted.endswith("/Solhvorf")
    assert font.size(fitted)[0] <= max_w
    assert long_line.endswith(fitted[1:])
    assert font.size("…" + long_line[-(len(fitted)):])[0] > max_w


# ── Samsetning bylgju 2: ákvarðanir A og B (vernd framvindu) ──
# Allar skrár þessara prófa eru í tímabundinni möppu undir build/test_tmp/ (búin til
# hér og fjarlægð í lokin); ekkert er lesið, skrifað né afritað í save/ verkefnisins eða
# í notendamöppu leiksins.
BUILD_TMP = os.path.join(ROOT, "build", "test_tmp")


@pytest.fixture
def build_tmp():
    import pathlib
    import tempfile
    os.makedirs(BUILD_TMP, exist_ok=True)
    folder = tempfile.mkdtemp(prefix="v08_", dir=BUILD_TMP)
    try:
        yield pathlib.Path(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _broken_copy2(src, dst, **kw):
    raise PermissionError("gervivilla: afritun")


def _all_files(folder):
    return sorted(os.path.relpath(os.path.join(d, f), folder)
                  for d, _dirs, files in os.walk(folder) for f in files)


def test_legacy_copy_failure_gives_memory_only(build_tmp, monkeypatch, caplog):
    """A: eldri vistun til, afritun bregst → game_save_path None, tilkynningin
    legacy_failed og engin save.json í notendamöppunni."""
    app, appdata = _isolate_paths(monkeypatch, build_tmp)
    legacy = app / "save" / "save.json"
    legacy.parent.mkdir()
    original = _write_json(legacy, _v1_with_progress())
    monkeypatch.setattr(paths.shutil, "copy2", _broken_copy2)
    target = appdata / "Solhvorf" / "save.json"
    assert paths.save_file() == str(target)
    notices = []
    with caplog.at_level(logging.WARNING, logger="solhvorf.save"):
        assert paths.game_save_path(False, notices=notices) is None
    assert notices == [("legacy_failed", {"folder": str(appdata / "Solhvorf")})]
    assert any("gervivilla" in r.getMessage() for r in caplog.records)
    assert paths.game_save_path(False) is None              # án lista: líka None
    assert not target.exists()
    assert _all_files(appdata) == []
    assert legacy.read_bytes() == original
    assert _all_files(app) == [os.path.join("save", "save.json")]
    # Headless: None án tilkynningar (ekkert skoðað)
    headless_notices = []
    assert paths.game_save_path(True, notices=headless_notices) is None
    assert headless_notices == []


def test_legacy_copy_ok_or_absent_gives_save_file(build_tmp, monkeypatch):
    """A: afritun sem tekst, eða engin eldri vistun, gefur save_file() og enga
    tilkynningu."""
    app, appdata = _isolate_paths(monkeypatch, build_tmp)
    target = appdata / "Solhvorf" / "save.json"
    notices = []
    assert paths.game_save_path(False, notices=notices) == str(target)   # engin eldri
    assert notices == [] and not target.exists()
    legacy = app / "save" / "save.json"
    legacy.parent.mkdir()
    original = _write_json(legacy, _v1_with_progress())
    assert paths.game_save_path(False, notices=notices) == str(target)
    assert notices == []
    assert target.read_bytes() == original == legacy.read_bytes()


def test_legacy_copy_failure_game_toasts_once(build_tmp, monkeypatch):
    """A í Game: vistun aðeins í minni, tilkynningin birtist einu sinni, og hvorki
    vistun né lokun býr til save.json sem tæki við af eldri vistuninni."""
    from solhvorf.game import Game
    app, appdata = _isolate_paths(monkeypatch, build_tmp)
    legacy = app / "save" / "save.json"
    legacy.parent.mkdir()
    original = _write_json(legacy, _v1_with_progress())
    monkeypatch.setattr(paths.shutil, "copy2", _broken_copy2)
    real = paths.game_save_path
    calls = []

    def windowed_path(headless, notices=None):
        calls.append(headless)
        return real(False, notices=notices)      # eins og í glugga; Game sjálfur headless

    monkeypatch.setattr(paths, "game_save_path", windowed_path)
    game = Game(headless=True, audio=False)
    assert calls == [True]
    assert game.saves.path is None
    expected = ("text", "Eldri vistun ekki afrituð",
                "Framvinda vistast ekki í þessari keyrslu: " + str(appdata / "Solhvorf"))
    assert [t for t in game.toasts if isinstance(t, tuple)] == [expected]
    game.save_data["meta"]["silver"] += 1
    assert game.save() is True                   # í minni: engin „Ekki tókst að vista“
    game.close()
    assert [t for t in game.toasts if isinstance(t, tuple)] == [expected]
    assert _all_files(appdata) == []
    assert legacy.read_bytes() == original


def _deny_reading(monkeypatch, path):
    """open í meta/save.py kastar PermissionError þegar save.json er LESIN; skrif
    (save.tmp) eru leyfð, svo prófið sýnir að read_only stöðvar skrifin."""
    real_open = builtins.open
    target = os.path.normcase(os.path.abspath(os.fspath(path)))
    reads = []

    def guarded(file, mode="r", *args, **kwargs):
        if isinstance(file, (str, bytes, os.PathLike)) and "r" in mode \
                and os.path.normcase(os.path.abspath(os.fsdecode(file))) == target:
            reads.append(mode)
            raise PermissionError("gervivilla: læst")
        return real_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(save_mod, "open", guarded, raising=False)
    return reads


def test_unreadable_save_is_read_only(build_tmp, monkeypatch):
    """B: save.json til en ólæsileg (PermissionError) → sjálfgildi í minni, read_only,
    tilkynningin save_unreadable, og skráin er bæti fyrir bæti óbreytt eftir save()."""
    path = build_tmp / "save.json"
    original = _write_json(path, _v1_with_progress())
    reads = _deny_reading(monkeypatch, path)
    sm = SaveManager(path)
    data = sm.load()
    assert reads
    assert data == default_save()
    assert sm.read_only is True
    assert isinstance(sm.last_error, PermissionError)
    assert sm.notices == [("save_unreadable", {"folder": str(build_tmp)})]
    data["meta"]["silver"] = 999
    assert sm.save(data) is False
    assert sm.save(data) is False
    assert path.read_bytes() == original
    assert sorted(os.listdir(build_tmp)) == ["save.json"]   # hvorki tmp, bak né corrupt
    # Næsta keyrsla, skráin læsileg: framvindan öll til staðar og read_only af
    monkeypatch.undo()
    sm2 = SaveManager(path)
    again = sm2.load()
    assert sm2.read_only is False and sm2.notices == []
    assert again["meta"]["silver"] == 345
    # load() aftur á sama SaveManager núllar read_only
    _deny_reading(monkeypatch, path)
    assert sm2.load() == default_save() and sm2.read_only is True
    monkeypatch.undo()
    sm2.load()
    assert sm2.read_only is False


def test_corrupt_save_is_not_read_only(build_tmp):
    """B: skemmt JSON fer áfram í save.corrupt.json (ekki read_only)."""
    path = build_tmp / "save.json"
    path.write_text("{ ónýtt", encoding="utf-8")
    sm = SaveManager(path)
    assert sm.load() == default_save()
    assert sm.read_only is False
    assert sm.notices == [("corrupt", {})]
    assert (build_tmp / "save.corrupt.json").read_text("utf-8") == "{ ónýtt"
    assert sm.save(default_save()) is True


def test_unreadable_save_game_toasts(build_tmp, monkeypatch):
    """B í Game: „Vistun ólæsileg“ birtist, vistun skrifar ekkert og skráin stendur."""
    from solhvorf.game import Game
    path = build_tmp / "save.json"
    original = _write_json(path, _v1_with_progress())
    _deny_reading(monkeypatch, path)
    game = Game(headless=True, save_path=path, audio=False)
    texts = [t for t in game.toasts if isinstance(t, tuple)]
    assert texts == [("text", "Vistun ólæsileg",
                      "Ekki skrifað yfir hana í þessari keyrslu: " + str(build_tmp))]
    assert game.saves.read_only is True
    assert game.save() is False
    game.close()
    assert path.read_bytes() == original
    assert sorted(os.listdir(build_tmp)) == ["save.json"]


def test_decision_toast_texts_registered():
    from solhvorf import strings
    assert strings.TOAST["legacy_failed_title"] == "Eldri vistun ekki afrituð"
    assert strings.TOAST["legacy_failed_body"].format(folder="C:/x") \
        == "Framvinda vistast ekki í þessari keyrslu: C:/x"
    assert strings.TOAST["save_unreadable_title"] == "Vistun ólæsileg"
    assert strings.TOAST["save_unreadable_body"].format(folder="C:/x") \
        == "Ekki skrifað yfir hana í þessari keyrslu: C:/x"
