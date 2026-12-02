"""tools/run_tests.py: keyrir prófin í N samhliða hópum (V05).

    python tools/run_tests.py [--jobs N] [--fast] [--measure] [--timeout S] [-- pytest-rofar]

Skiptir `tests/test_*.py` í N hópa (sjálfgefið `min(6, os.cpu_count())`) eftir töflunni
`FILE_SECONDS` hér að neðan (óþekkt skrá telst `DEFAULT_SECONDS`): lengsta skrá fyrst, hver
í léttasta hópinn. Hver hópur er keyrður sem

    sys.executable -m pytest -q -p no:cacheprovider --basetemp=build/run_tests/<pid>/tmp<i> <skrár>

úr rót verkefnisins; úttak hvers hóps fer í `build/run_tests/<pid>/g<i>.log`, þar sem <pid>
er ferli þessarar keyrslu (`run_dir()`), svo tvær samtímis keyrslur skrifi ekki hvor yfir
aðra (ákvörðun N, samsetning bylgju 4). Prentar fjölda prófa
og tíma hvers hóps, samtals og veggtíma. Skilar 1 ef einhver hópur fellur EÐA ef samanlagður
fjöldi prófa er annar en `pytest --collect-only -q` gefur (með sömu rofum).

  --fast      bætir við `-m "not slow"` (skiptingin les þá `FAST_SECONDS` á undan
              `FILE_SECONDS`, því slow-prófin eru stærsti hluti sumra skráa).
  --measure   prentar nýja töflu (`FILE_SECONDS`, eða `FAST_SECONDS` með --fast) úr
              tímum þessarar keyrslu, til að líma inn hér.
  --timeout   hámarkstími hvers hóps í sekúndum (sjálfgefið 1800); hópur sem fer yfir
              er stöðvaður og telst fallinn.

Lokahópur í röð (leiðrétting bylgju 6): skrárnar í `SERIAL_FILES` (próf sem mæla veggtíma)
eru teknar úr samhliða hópunum og keyrðar í einum lokahópi (síðasta númerið) eftir að allir
samhliða hóparnir eru búnir, svo ekkert annað prófaferli sé í gangi á meðan.

Fjöldi og tímar hvers hóps eru lesnir úr `build/run_tests/<pid>/g<i>.xml` (`--junitxml`).
Ekkert nýtt safn: aðeins pytest og staðalsafn Python.
"""
import argparse
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
OUT = ROOT / "build" / "run_tests"
DEFAULT_SECONDS = 5.0
DEFAULT_TIMEOUT_S = 1800.0

# Sekúndur per prófunarskrá í heildarkeyrslu (summa tíma prófa skrárinnar, úr junit).
# Mælt með `--jobs 6 --measure` 27.11.2026 (V05) meðan aðrir pakkar keyrðu líka, svo
# tölurnar eru hærri en í einni keyrslu; hlutföllin ráða skiptingunni.
FILE_SECONDS = {
    "test_achievements.py": 0.3,
    "test_assets.py": 0.4,
    "test_audio.py": 2.7,
    "test_boss_phases.py": 1.8,
    "test_bosses.py": 1.0,
    "test_collision.py": 0.4,
    "test_damage.py": 0.0,
    "test_enemies.py": 0.3,
    "test_flow_field.py": 0.0,
    "test_fov.py": 0.2,
    "test_fsm.py": 0.0,
    "test_generator.py": 6.0,
    "test_lantern.py": 0.3,
    "test_light.py": 2.7,
    "test_p01_addons.py": 0.5,
    "test_p02_anim.py": 21.2,
    "test_p03_detail.py": 1.7,
    "test_p04_menu.py": 1.0,
    "test_p05_hub.py": 2.3,
    "test_p06_vfx.py": 0.6,
    "test_p07_atmosphere.py": 2.5,
    "test_p08_decals.py": 5.2,
    "test_p09_camera.py": 0.2,
    "test_p10_hud.py": 2.5,
    "test_p11_natttroll.py": 8.2,
    "test_p12_jolakottur.py": 23.6,
    "test_p13_gryla.py": 14.0,
    "test_p14_bossframe.py": 8.9,
    "test_p15_screens.py": 3.9,
    "test_p16_events.py": 31.8,
    "test_p17_enemies.py": 0.4,
    "test_p18_enemies.py": 6.0,
    "test_p19_moods.py": 47.0,
    "test_p20_staves.py": 26.7,
    "test_p21_events.py": 26.9,
    "test_p22_boli.py": 7.6,
    "test_p24a_detail.py": 1.2,
    "test_p24b_followup.py": 1.9,
    "test_p25_screens.py": 5.9,
    "test_p26_perf.py": 46.4,
    "test_p27_balance.py": 0.5,
    "test_p28_fixes.py": 26.7,
    "test_p29_teacher_doc.py": 9.8,
    "test_p30_softlight.py": 6.5,
    "test_p31_cat_hall.py": 6.3,
    "test_player_movement.py": 1.1,
    "test_pool.py": 0.0,
    "test_progression.py": 0.0,
    "test_runes.py": 4.3,
    "test_save.py": 0.1,
    "test_scenes.py": 129.2,
    "test_spawner.py": 0.3,
    "test_state_core.py": 46.7,
    "test_state_m6.py": 81.7,
    "test_state_m7.py": 111.5,
    "test_state_m8.py": 80.7,
    "test_state_m9.py": 57.7,
    "test_stats.py": 0.0,
    "test_teacher_doc.py": 0.3,
    "test_teacher_doc_creatures.py": 0.4,
    "test_teacher_doc_facts.py": 1.5,
    "test_v01_confinement.py": 405.8,
    "test_v02_leaks.py": 90.4,
    "test_v02_watchdog.py": 5.0,
    "test_v03_content.py": 0.5,
    "test_v04_split.py": 0.0,
    "test_v05_infra.py": 1.8,
    "test_v07_analysis.py": 29.0,      # samsetning bylgju 3 (V15/V16)
    "test_v07_audio.py": 8.7,
    "test_v12_fixes.py": 2.2,
    "test_v15_music.py": 160.0,        # samsetning bylgju 6 (V30 C; var 55, bylgja 3)
    "test_v30_music.py": 95.0,         # ── V30 ── samsetning bylgju 6
    # ── bylgja 5 (samsetning b5): mælt einu sinni hver, eitt ferli ──
    "test_v23_runir.py": 9.0,
    "test_v24_krossgotur.py": 30.0,
    "test_v25_elite.py": 15.0,
    "test_v26_skammdegi.py": 9.0,
    "test_v27_metrics.py": 17.0,
    "test_v27_playlog.py": 30.0,
    "test_v3b5_fixes.py": 4.0,
    # ── bylgja 6 (samsetning b6): mælt einu sinni hver, eitt ferli ──
    "test_v28_vopn.py": 2.0,
    "test_v29_verur.py": 12.0,
    "test_v31_pakkun.py": 5.0,
    "test_v32_templates.py": 20.0,
    "test_v32_variants.py": 17.0,
    "test_v3b6_fixes.py": 3.0,
    # ── bylgja 7 (samsetning b7): mælt einu sinni hver, eitt ferli ──
    "test_v33_bossar.py": 21.0,
    "test_v34_djakni.py": 6.0,
    "test_v36_amma.py": 5.0,
    "test_v37_voices.py": 14.0,
    # ── bylgja 8 (samsetning b8) ──
    "test_v35_ormur.py": 14.0,
    "test_v38_sagnakver.py": 2.0,
    "test_v39_atburdir.py": 13.0,
    "test_v40_gamepad.py": 1.0,
    "test_v40_rebind.py": 1.0,
    "test_v42_verur.py": 27.0,
    # ── bylgja 9 (samsetning b9) ──
    "test_v41_saga.py": 14.0,
    "test_v43_nesti.py": 2.0,
    "test_v44_replay.py": 30.0,
    "test_v44_seed.py": 15.0,
    "test_v45_ambience.py": 10.0,
    "test_v45_positional.py": 4.0,
    "test_v46_feel.py": 3.0,
    # ── bylgja 10 (samsetning b10) ──
    "test_v3b9_hverafugl.py": 5.0,
    "test_v47_overrides.py": 2.0,
    "test_v48_utgafa.py": 2.0,
    "test_v49_practice.py": 6.0,
    "test_v50_lokayfirferd.py": 20.0,
    "test_weapons.py": 0.1,
}

# Sekúndur per skrá með --fast (`-m "not slow"`); skrá sem vantar hér les FILE_SECONDS.
# Mælt með `--jobs 6 --fast --measure` 27.11.2026 (V05), sama álag og að ofan.
FAST_SECONDS = {
    "test_achievements.py": 0.4,
    "test_assets.py": 0.4,
    "test_audio.py": 2.9,
    "test_boss_phases.py": 1.8,
    "test_bosses.py": 1.0,
    "test_collision.py": 0.4,
    "test_damage.py": 0.0,
    "test_enemies.py": 0.2,
    "test_flow_field.py": 0.0,
    "test_fov.py": 0.6,
    "test_fsm.py": 0.0,
    "test_generator.py": 6.2,
    "test_lantern.py": 0.2,
    "test_light.py": 2.3,
    "test_p01_addons.py": 0.6,
    "test_p02_anim.py": 21.4,
    "test_p03_detail.py": 2.0,
    "test_p04_menu.py": 1.0,
    "test_p05_hub.py": 1.9,
    "test_p06_vfx.py": 0.6,
    "test_p07_atmosphere.py": 2.0,
    "test_p08_decals.py": 5.5,
    "test_p09_camera.py": 0.3,
    "test_p10_hud.py": 2.4,
    "test_p11_natttroll.py": 8.0,
    "test_p12_jolakottur.py": 9.5,
    "test_p13_gryla.py": 13.3,
    "test_p14_bossframe.py": 8.3,
    "test_p15_screens.py": 3.9,
    "test_p16_events.py": 4.8,
    "test_p17_enemies.py": 0.4,
    "test_p18_enemies.py": 5.7,
    "test_p19_moods.py": 21.7,
    "test_p20_staves.py": 2.8,
    "test_p21_events.py": 2.4,
    "test_p22_boli.py": 7.6,
    "test_p24a_detail.py": 1.2,
    "test_p24b_followup.py": 1.8,
    "test_p25_screens.py": 4.2,
    "test_p26_perf.py": 0.0,
    "test_p27_balance.py": 0.5,
    "test_p28_fixes.py": 25.1,
    "test_p29_teacher_doc.py": 8.7,
    "test_p30_softlight.py": 6.2,
    "test_p31_cat_hall.py": 6.3,
    "test_player_movement.py": 1.0,
    "test_pool.py": 0.0,
    "test_progression.py": 0.0,
    "test_runes.py": 4.1,
    "test_save.py": 0.1,
    "test_scenes.py": 0.0,
    "test_spawner.py": 0.4,
    "test_state_core.py": 37.0,
    "test_state_m6.py": 18.2,
    "test_state_m7.py": 32.9,
    "test_state_m8.py": 22.2,
    "test_state_m9.py": 22.6,
    "test_stats.py": 0.0,
    "test_teacher_doc.py": 0.3,
    "test_teacher_doc_creatures.py": 0.5,
    "test_teacher_doc_facts.py": 1.4,
    "test_v01_confinement.py": 1.6,
    "test_v02_leaks.py": 3.3,
    "test_v02_watchdog.py": 4.5,
    "test_v03_content.py": 0.5,
    "test_v04_split.py": 0.0,
    "test_v05_infra.py": 2.4,
    "test_v06_invariants.py": 13.3,
    "test_v07_analysis.py": 5.5,
    "test_v07_audio.py": 7.5,
    "test_v12_fixes.py": 2.1,
    # ── bylgja 5 (samsetning b5): mælt einu sinni hver, eitt ferli ──
    "test_v23_runir.py": 9.0,
    "test_v24_krossgotur.py": 30.0,
    "test_v25_elite.py": 15.0,
    "test_v26_skammdegi.py": 9.0,
    "test_v27_metrics.py": 17.0,
    "test_v27_playlog.py": 30.0,
    "test_v3b5_fixes.py": 4.0,
    # ── bylgja 6 (samsetning b6): mælt einu sinni hver, eitt ferli ──
    "test_v28_vopn.py": 2.0,
    "test_v29_verur.py": 12.0,
    "test_v31_pakkun.py": 5.0,
    "test_v32_templates.py": 20.0,
    "test_v32_variants.py": 17.0,
    "test_v3b6_fixes.py": 3.0,
    "test_v30_music.py": 95.0,          # (slow-prófið eitt; mælt án -m)
    # ── bylgja 7 (samsetning b7) ──
    "test_v33_bossar.py": 21.0,
    "test_v34_djakni.py": 6.0,
    "test_v36_amma.py": 5.0,
    "test_v37_voices.py": 14.0,
    # ── bylgja 8 (samsetning b8) ──
    "test_v35_ormur.py": 14.0,
    "test_v38_sagnakver.py": 2.0,
    "test_v39_atburdir.py": 13.0,
    "test_v40_gamepad.py": 1.0,
    "test_v40_rebind.py": 1.0,
    "test_v42_verur.py": 27.0,
    # ── bylgja 9 (samsetning b9) ──
    "test_v41_saga.py": 14.0,
    "test_v43_nesti.py": 2.0,
    "test_v44_replay.py": 30.0,
    "test_v44_seed.py": 15.0,
    "test_v45_ambience.py": 10.0,
    "test_v45_positional.py": 4.0,
    "test_v46_feel.py": 3.0,
    # ── bylgja 10 (samsetning b10) ──
    "test_v3b9_hverafugl.py": 5.0,
    "test_v47_overrides.py": 2.0,
    "test_v48_utgafa.py": 2.0,
    "test_v49_practice.py": 6.0,
    "test_v50_lokayfirferd.py": 20.0,
    "test_weapons.py": 0.2,
}

# Prófunarskrár sem keyrðar eru EINAR, í lokahópi á eftir samhliða hópunum (leiðrétting
# bylgju 6). Viðmið: skráin mælir veggtíma (`time.perf_counter`) og fullyrðir um hann með
# föstum mörkum (ms á ramma, ms á skref, s á smíði); undir álagi samhliða hópa fóru slík
# próf yfir mörkin (test_builder_steps í v15/v30: 7,0–8,6 ms á móti 5 ms) þótt þau standist
# ein. test_p26_perf.py mælir ekki tíma (telur úthlutanir og cache) og er ekki hér.
# test_v18_villur.py mælir ekki tíma en féll vegna atburða (WINDOWFOCUSLOST) sem
# test_v08_vistun.py::test_tests_never_read_project_save skilur eftir í biðröð pygame í sama
# ferli (röðunarháð, ekki álag): lokahópurinn keyrir hana án test_v08_vistun.py.
SERIAL_FILES = (
    "test_audio.py",                 # smíði allra hljóða < 3 s
    "test_p03_detail.py",            # bökun < BAKE_MS_MAX
    "test_p04_menu.py",              # rammi valmyndar < 2,5 ms
    "test_p05_hub.py",               # rammi baðstofu < 3 ms
    "test_p14_bossframe.py",         # rammi Boss-salar < 3 ms
    "test_p15_screens.py",           # rammi skjáa < FRAME_BUDGET_MS
    "test_p21_events.py",            # < 0,5 ms á kall
    "test_p25_screens.py",           # rammi skjáa < 3 ms
    "test_teacher_doc_creatures.py", # < 50 ms á mynd
    "test_v07_audio.py",             # < 0,1 ms á spilun
    "test_v15_music.py",             # test_builder_steps: skref ≤ 5 ms; p95 ≤ 2,5 ms
    "test_v16_remix.py",             # smíði allra hljóða ≤ BUILD_ALL_MAX_S
    "test_v18_villur.py",            # biðröð atburða (ekki tími), sjá að ofan
    "test_v21_hub_features.py",      # rammi < 3 ms
    "test_v30_music.py",             # test_builder_steps: skref ≤ 5 ms; stingers ≤ 1,5 s
    "test_v32_templates.py",         # versta smíði < 30 ms
    "test_v36_amma.py",              # ── bylgja 7 ── blaðran < 3 ms (test_bubble_cached_…)
    "test_v38_sagnakver.py",         # ── bylgja 8 ── Sagnakverið < 3 ms (test_codex_draw_…)
    "test_v43_nesti.py",             # ── bylgja 9 ── spjöldin hröð (test_panels_draw_inside_and_fast)
    "test_v46_feel.py",              # ── bylgja 9 ── void < 1,0 ms (test_void_frame_time)
    "test_v50_lokayfirferd.py",      # ── bylgja 10 ── grátónn ≤ 0,4 × gamla (test_draw_gray_cost)
)

_COLLECTED = re.compile(r"(\d+)(?:/\d+)? tests? collected")
_NONE_COLLECTED = re.compile(r"no tests collected")
_ERRORS = re.compile(r"(\d+) errors?\b")


def list_test_files(root=TESTS):
    """Nöfn prófunarskráa (`test_*.py`) í `root`, í stafrófsröð."""
    return sorted(p.name for p in Path(root).glob("test_*.py"))


def file_seconds(fast=False):
    """Taflan sem skiptingin les: FAST_SECONDS ofan á FILE_SECONDS með --fast."""
    table = dict(FILE_SECONDS)
    if fast:
        table.update(FAST_SECONDS)
    return table


def split(files, jobs, seconds=None, default=DEFAULT_SECONDS):
    """Lengsta-fyrst-gráðug skipting í mest `jobs` hópa.

    Skrárnar eru teknar í röð eftir áætluðum tíma (lengst fyrst, svo eftir nafni) og hver
    fer í hópinn sem hefur minnst fyrir (lægsta númer ef jafnt). Skilar (hópar, álag): hver
    hópur er listi skráa í stafrófsröð; tómir hópar eru ekki með. Sama inntak gefur alltaf
    sömu hópa, óháð röð `files`.
    """
    seconds = FILE_SECONDS if seconds is None else seconds
    names = sorted(set(files))
    n = max(1, min(int(jobs), len(names)))
    groups = [[] for _ in range(n)]
    loads = [0.0] * n
    for name in sorted(names, key=lambda f: (-seconds.get(f, default), f)):
        i = min(range(n), key=lambda k: (loads[k], k))
        groups[i].append(name)
        loads[i] += seconds.get(name, default)
    pairs = [(sorted(g), load) for g, load in zip(groups, loads) if g]
    return [g for g, _ in pairs], [load for _, load in pairs]


def plan(files, jobs, seconds=None, default=DEFAULT_SECONDS, serial=SERIAL_FILES):
    """(hópar, álag, lokahópur): skrárnar utan `serial` skiptast með `split` í mest `jobs`
    samhliða hópa; skrárnar í `serial` (sem eru í `files`) mynda lokahópinn, í stafrófsröð
    (tómur listi ef engin). Hver skrá er í nákvæmlega einum hópi."""
    seconds = FILE_SECONDS if seconds is None else seconds
    names = sorted(set(files))
    serial_set = set(serial)
    groups, loads = split([f for f in names if f not in serial_set], jobs, seconds, default)
    return groups, loads, [f for f in names if f in serial_set]


def run_dir(pid=None):
    """Mappa keyrslunnar: build/run_tests/<pid>/ (log, junit og basetemp hópanna), svo
    tvær samtímis keyrslur skrifi ekki hvor yfir aðra (ákvörðun N)."""
    return OUT / str(os.getpid() if pid is None else pid)


def _pytest_cmd(extra):
    return [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *extra]


def _env():
    """Umhverfi undirferla: úttak pytest í UTF-8 (íslenskir stafir í villuboðum)."""
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def collect_count(extra, timeout=600):
    """(fjöldi, vandi) úr `pytest --collect-only -q` með sömu rofum og hóparnir."""
    proc = subprocess.run(_pytest_cmd(["--collect-only", *extra]), cwd=ROOT, env=_env(),
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    last = lines[-1] if lines else ""
    m = _COLLECTED.search(last)
    count = int(m.group(1)) if m else (0 if _NONE_COLLECTED.search(last) else None)
    problem = None
    if count is None or _ERRORS.search(last) or proc.returncode not in (0, 5):
        problem = f"collect-only skilaði {proc.returncode}: {last}"
    return count, problem


def _file_of(classname):
    """'tests.test_audio' eða 'tests.test_x.TestY' → 'test_x.py'."""
    parts = classname.split(".")
    for part in parts:
        if part.startswith("test_"):
            return part + ".py"
    return parts[-1] + ".py"


def read_junit(path):
    """(fjöldi prófa, {skrá: sekúndur}) úr junit-skrá hóps; (None, {}) ef hún er ekki til."""
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return None, {}
    count, per_file = 0, {}
    for case in root.iter("testcase"):
        count += 1
        f = _file_of(case.get("classname", ""))
        per_file[f] = per_file.get(f, 0.0) + float(case.get("time", 0.0) or 0.0)
    return count, per_file


def _log_lines(log_path):
    try:
        return Path(log_path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def _summary_line(log_path):
    for line in reversed(_log_lines(log_path)):
        if line.strip():
            return line.strip().strip("=").strip()
    return ""


def _failed_lines(log_path, limit=20):
    return [ln for ln in _log_lines(log_path) if ln.startswith(("FAILED ", "ERROR "))][:limit]


def format_table(name, per_file, files=()):
    """Tafla til að líma inn: allar skrár í `files` (0.0 ef ekkert próf þeirra keyrði)."""
    table = {f: 0.0 for f in files}
    table.update(per_file)
    rows = [f'    "{f}": {table[f]:.1f},' for f in sorted(table)]
    return "\n".join([f"{name} = {{", *rows, "}"])


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description="Keyrir prófin í samhliða hópum.")
    ap.add_argument("--jobs", type=int, default=min(6, os.cpu_count() or 1))
    ap.add_argument("--fast", action="store_true", help='bætir við -m "not slow"')
    ap.add_argument("--measure", action="store_true", help="prentar nýja tímatöflu")
    ap.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S,
                    help="hámarkstími hvers hóps í sekúndum")
    argv = list(sys.argv[1:] if argv is None else argv)
    extra = []
    if "--" in argv:
        i = argv.index("--")
        argv, extra = argv[:i], argv[i + 1:]
    args = ap.parse_args(argv)
    if args.fast:
        extra = ["-m", "not slow", *extra]

    files = list_test_files()
    seconds = file_seconds(args.fast)
    groups, loads, serial = plan(files, args.jobs, seconds)
    out = run_dir()                                 # ── ákvörðun N ── eigin mappa
    out.mkdir(parents=True, exist_ok=True)
    mode = " (--fast)" if args.fast else ""
    n_groups = len(groups) + (1 if serial else 0)
    print(f"{len(files)} prófunarskrár í {n_groups} hópum{mode}")
    for i, (g, load) in enumerate(zip(groups, loads), start=1):
        print(f"  hópur {i} (~{load:.0f} s): {', '.join(g)}")
    if serial:
        load = sum(seconds.get(f, DEFAULT_SECONDS) for f in serial)
        print(f"  hópur {len(groups) + 1} (einn, á eftir hinum, ~{load:.0f} s): "
              f"{', '.join(serial)}")
    sys.stdout.flush()

    procs, results = [], []

    def launch(i, g):
        log = open(out / f"g{i}.log", "w", encoding="utf-8", errors="replace")
        junit = out / f"g{i}.xml"
        if junit.exists():
            junit.unlink()
        cmd = _pytest_cmd([f"--basetemp={out / f'tmp{i}'}", f"--junitxml={junit}",
                           *extra, *[f"tests/{f}" for f in g]])
        p = subprocess.Popen(cmd, cwd=ROOT, env=_env(), stdout=log,
                             stderr=subprocess.STDOUT)
        entry = (i, p, log, time.perf_counter(), junit)
        procs.append(entry)
        return entry

    def wait(entry):
        i, p, log, start, junit = entry
        remaining = max(1.0, args.timeout - (time.perf_counter() - start))
        timed_out = False
        try:
            rc = p.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            p.kill()
            rc = p.wait()
            timed_out = True
        results.append((i, rc, timed_out, time.perf_counter() - start, junit))
        log.close()

    t0 = time.perf_counter()
    try:
        started = [launch(i, g) for i, g in enumerate(groups, start=1)]
        expected, collect_problem = collect_count(extra)
        for entry in started:
            wait(entry)
        if serial:                  # lokahópurinn: einn, eftir að hinir eru búnir
            wait(launch(len(groups) + 1, serial))
    finally:
        for _, p, log, _, _ in procs:
            if p.poll() is None:
                p.kill()
                p.wait()
            log.close()
    wall = time.perf_counter() - t0

    failed = False
    total = 0
    measured = {}
    for i, rc, timed_out, elapsed, junit in results:
        count, per_file = read_junit(junit)
        measured.update(per_file)
        # Skilakóði 5: hópurinn safnaði engu prófi (t.d. allt afvalið með --fast).
        ok = (rc == 0 or (rc == 5 and count == 0)) and count is not None and not timed_out
        failed |= not ok
        total += count or 0
        status = "í lagi" if ok else ("TÍMAMÖRK" if timed_out else f"FELL (skilakóði {rc})")
        n = "?" if count is None else count
        log_path = out / f"g{i}.log"
        print(f"hópur {i}: {n} próf, {elapsed:.1f} s, {status} · {_summary_line(log_path)}")
        if not ok:
            for line in _failed_lines(log_path):
                print(f"    {line}")
            print(f"    úttak: {log_path}")

    if collect_problem:
        print(collect_problem)
        failed = True
    if expected is not None and total != expected:
        print(f"FJÖLDI: hóparnir keyrðu {total} próf en --collect-only safnar {expected}")
        failed = True
    print(f"samtals: {total} próf (--collect-only: {expected}), veggtími {wall:.1f} s, "
          f"{'FELL' if failed else 'grænt'}")
    if args.measure:
        print()
        print(format_table("FAST_SECONDS" if args.fast else "FILE_SECONDS", measured, files))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
