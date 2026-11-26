"""test_save.py (kafli 27, M8): SaveManager og vistunarsniðið (kafli 25).

Öll próf nota tmp_path; ekkert er skrifað í save/ í verkefnismöppunni.
"""

import json
import os

import pytest

from solhvorf.config import GARMENTS, RUN_HISTORY_MAX, SAVE_VERSION
from solhvorf.meta.save import (SaveManager, clamp, deep_merge, default_save,
                                migrate_0_to_1)

ACHIEVEMENTS_16 = {
    "first_light", "daybreak", "new_clothes", "solstice", "untouched", "in_the_dark",
    "last_drop", "thief_caught", "stone_garden", "collector", "master", "before_dawn",
    "rune_master", "knitting", "dancer", "perseverance",
}
STAT_KEYS = {
    "runs_started", "runs_won", "total_kills", "kills_by_enemy", "bosses_defeated",
    "deaths_by_source", "total_silver", "playtime_s", "best_time_s", "highest_biome",
    "damage_dealt", "hearts_lost", "dashes", "iframe_dodges", "dark_kills",
    "braziers_lit", "flares", "oil_stolen_back", "runs_by_weapon", "wins_by_weapon",
}


def _write(path, text):
    path.write_text(text, encoding="utf-8")


def _history_entry(n=0):
    return {"date": "2026-12-21T16:42:10", "weapon": "atgeir", "result": "death",
            "biome_reached": 2, "rooms_cleared": 7, "time_s": 644.2, "kills": 49,
            "silver": 131 + n, "runes": ["sol", "tyr", "reid"], "seed": 20261221,
            "killed_by": "jolakottur"}


# ── Sjálfgildi ────────────────────────────────────
def test_default_save_matches_section_25():
    d = default_save()
    assert d["version"] == 1 == SAVE_VERSION
    meta = d["meta"]
    assert meta["silver"] == 0
    assert meta["garments"] == {g: 0 for g in
                                ("vettlingar", "hufa", "skor", "sokkar", "trefill", "peysa")}
    assert meta["weapons_unlocked"] == ["atgeir"] and meta["selected_weapon"] == "atgeir"
    assert meta["bosses_defeated"] == {"natttroll": 0, "jolakottur": 0, "gryla": 0}
    assert meta["intros_seen"] == [] and meta["hints_seen"] == []
    assert d["settings"] == {
        "master_volume": 0.8, "sfx_volume": 1.0, "music_volume": 0.6, "muted": False,
        "fullscreen": False, "vsync": True, "screen_shake": 1.0, "damage_numbers": True,
        "show_fps": False,
    }
    assert set(d["achievements"]) == ACHIEVEMENTS_16
    for a in d["achievements"].values():
        assert a == {"unlocked": False, "date": None, "progress": 0}
    assert set(d["stats"]) == STAT_KEYS
    assert d["stats"]["best_time_s"] is None and d["stats"]["kills_by_enemy"] == {}
    assert d["run_history"] == []


def test_default_save_is_fresh_copy():
    a = default_save()
    a["meta"]["garments"]["hufa"] = 3
    a["meta"]["weapons_unlocked"].append("sax")
    b = default_save()
    assert b["meta"]["garments"]["hufa"] == 0
    assert b["meta"]["weapons_unlocked"] == ["atgeir"]


# ── Vista og lesa ─────────────────────────────────
def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "save.json"
    sm = SaveManager(path)
    data = sm.load()
    data["meta"]["silver"] = 345
    data["meta"]["garments"]["vettlingar"] = 2
    data["settings"]["music_volume"] = 0.25
    data["settings"]["muted"] = True
    data["run_history"].insert(0, _history_entry())
    assert sm.save(data) is True
    loaded = SaveManager(path).load()
    assert loaded == data
    assert loaded["meta"]["silver"] == 345
    assert loaded["run_history"][0]["killed_by"] == "jolakottur"


def test_new_install_creates_default_file(tmp_path):
    path = tmp_path / "sub" / "save.json"
    assert not path.exists()
    data = SaveManager(path).load()
    assert data == default_save()
    assert path.exists()
    on_disk = json.loads(path.read_text(encoding="utf-8"))
    assert on_disk == default_save()
    assert on_disk["version"] == 1
    assert set(on_disk["achievements"]) == ACHIEVEMENTS_16 and len(on_disk["achievements"]) == 16
    assert set(on_disk["stats"]) == STAT_KEYS


# ── Skemmd skrá ───────────────────────────────────
@pytest.mark.parametrize("text", ['{"meta": ', "[1, 2]", "", "null", '"texti"'])
def test_corrupt_file_renamed_and_defaults_written(tmp_path, text):
    path = tmp_path / "save.json"
    _write(path, text)
    data = SaveManager(path).load()
    assert data == default_save()
    corrupt = tmp_path / "save.corrupt.json"
    assert corrupt.exists()
    assert corrupt.read_text(encoding="utf-8") == text
    assert json.loads(path.read_text(encoding="utf-8")) == default_save()


def test_corrupt_file_overwrites_older_corrupt_copy(tmp_path):
    path = tmp_path / "save.json"
    _write(tmp_path / "save.corrupt.json", "gamalt")
    _write(path, "{ nýtt")
    SaveManager(path).load()
    assert (tmp_path / "save.corrupt.json").read_text(encoding="utf-8") == "{ nýtt"


def test_non_utf8_file_is_corrupt(tmp_path):
    path = tmp_path / "save.json"
    path.write_bytes(b'{"meta": "\xff\xfe"}')
    assert SaveManager(path).load() == default_save()
    assert (tmp_path / "save.corrupt.json").exists()


def test_wrong_types_never_crash(tmp_path):
    path = tmp_path / "save.json"
    _write(path, json.dumps({"version": 1, "meta": 5, "settings": [], "run_history": {}}))
    data = SaveManager(path).load()
    assert data["meta"] == default_save()["meta"]
    assert data["settings"] == default_save()["settings"]
    assert data["run_history"] == []


# ── Deep merge og migrate ─────────────────────────
def test_deep_merge_fills_missing_keys(tmp_path):
    path = tmp_path / "save.json"
    _write(path, json.dumps({"version": 1, "meta": {"silver": 77}}))
    data = SaveManager(path).load()
    expected = default_save()
    expected["meta"]["silver"] = 77
    assert data == expected


def test_deep_merge_keeps_unknown_keys(tmp_path):
    path = tmp_path / "save.json"
    _write(path, json.dumps({"version": 1, "framtid": {"a": 1},
                             "meta": {"silver": 5, "oþekkt": [1, 2]},
                             "settings": {"nytt": True}}))
    data = SaveManager(path).load()
    assert data["framtid"] == {"a": 1}
    assert data["meta"]["oþekkt"] == [1, 2]
    assert data["settings"]["nytt"] is True
    assert data["settings"]["master_volume"] == 0.8


def test_deep_merge_function():
    defaults = {"a": 1, "b": {"c": 2, "d": 3}}
    out = deep_merge(defaults, {"b": {"c": 9}, "x": 0})
    assert out == {"a": 1, "b": {"c": 9, "d": 3}, "x": 0}
    assert defaults == {"a": 1, "b": {"c": 2, "d": 3}}


def test_version_0_migrated_to_1(tmp_path):
    path = tmp_path / "save.json"
    _write(path, json.dumps({"meta": {"silver": 50}}))
    data = SaveManager(path).load()
    assert data["version"] == 1
    assert data["meta"]["silver"] == 50
    assert data["meta"]["garments"] == default_save()["meta"]["garments"]
    assert set(data["achievements"]) == ACHIEVEMENTS_16


def test_migrate_0_to_1_function():
    out = migrate_0_to_1({"meta": {"silver": 50}})
    assert out["version"] == 1 and out["meta"]["silver"] == 50
    assert out["settings"] == default_save()["settings"]


# ── Klemmun ───────────────────────────────────────
def test_clamp_values_out_of_range(tmp_path):
    path = tmp_path / "save.json"
    d = default_save()
    d["settings"]["master_volume"] = 7.0
    d["settings"]["sfx_volume"] = -1
    d["settings"]["screen_shake"] = 3
    d["settings"]["muted"] = 1
    d["settings"]["vsync"] = 0
    d["meta"]["garments"]["vettlingar"] = 9
    d["meta"]["garments"]["peysa"] = 9
    d["meta"]["garments"]["hufa"] = -2
    d["meta"]["silver"] = -40
    d["meta"]["selected_weapon"] = "slongva"
    d["meta"]["weapons_unlocked"] = ["sax", "banani", "sax"]
    d["run_history"] = [_history_entry(n) for n in range(30)]
    _write(path, json.dumps(d))
    data = SaveManager(path).load()
    s = data["settings"]
    assert s["master_volume"] == 1.0 and s["sfx_volume"] == 0.0 and s["screen_shake"] == 1.0
    assert s["muted"] is True and s["vsync"] is False
    g = data["meta"]["garments"]
    assert g["vettlingar"] == len(GARMENTS["vettlingar"]["costs"]) == 3
    assert g["peysa"] == len(GARMENTS["peysa"]["costs"]) == 2
    assert g["hufa"] == 0
    assert data["meta"]["silver"] == 0
    assert data["meta"]["selected_weapon"] == "atgeir"
    assert data["meta"]["weapons_unlocked"] == ["atgeir", "sax"]
    assert len(data["run_history"]) == RUN_HISTORY_MAX == 20
    assert data["run_history"][0]["silver"] == 131           # nýjasta fremst helst


def test_clamp_keeps_selected_weapon_if_unlocked():
    d = default_save()
    d["meta"]["weapons_unlocked"] = ["atgeir", "sax"]
    d["meta"]["selected_weapon"] = "sax"
    assert clamp(d)["meta"]["selected_weapon"] == "sax"


# ── Skrif ─────────────────────────────────────────
def test_save_leaves_no_tmp_and_writes_utf8(tmp_path):
    path = tmp_path / "save.json"
    sm = SaveManager(path)
    data = sm.load()
    data["meta"]["hints_seen"].append("Ljósið þitt dvínar — þú sérð")
    assert sm.save(data)
    assert not (tmp_path / "save.tmp").exists()
    raw = path.read_bytes()
    assert "Ljósið þitt dvínar — þú sérð".encode("utf-8") in raw       # ensure_ascii=False
    assert SaveManager(path).load()["meta"]["hints_seen"] == ["Ljósið þitt dvínar — þú sérð"]
    assert json.loads(raw.decode("utf-8"))["version"] == 1


def test_save_replaces_existing_file(tmp_path):
    path = tmp_path / "save.json"
    sm = SaveManager(path)
    data = sm.load()
    data["meta"]["silver"] = 1
    sm.save(data)
    data["meta"]["silver"] = 2
    sm.save(data)
    assert json.loads(path.read_text(encoding="utf-8"))["meta"]["silver"] == 2
    assert sorted(os.listdir(tmp_path)) == ["save.json"]


def test_path_none_touches_no_disk(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    sm = SaveManager(None)
    assert sm.path is None
    data = sm.load()
    assert data == default_save()
    data["meta"]["silver"] = 10
    assert sm.save(data) is True
    assert os.listdir(tmp_path) == []


def test_failed_write_does_not_raise(tmp_path):
    folder = tmp_path / "er_mappa"
    folder.mkdir()
    sm = SaveManager(folder)                  # slóðin er mappa: os.replace bregst
    assert sm.save(default_save()) is False
    assert sm.last_error is not None
    assert not (tmp_path / "save.tmp").exists()
    assert folder.is_dir()


def test_unreadable_path_gives_defaults(tmp_path):
    folder = tmp_path / "er_mappa"
    folder.mkdir()
    assert SaveManager(folder).load() == default_save()
    assert folder.is_dir()
