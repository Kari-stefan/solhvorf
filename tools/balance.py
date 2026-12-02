"""tools/balance.py: mælingar og markgildi jafnvægis (v3 · V27; PLAN-V3.md V27 og kafli 8).

Keyrir heiðarlega botinn (`solhvorf/sim/`, V17) í undirferlum eins og `--play` (eitt run í
eigin ferli, `ProcessPoolExecutor(max_tasks_per_child=1)`, dummy-reklar SDL) og les
mælingarnar í JSON-línunum (`line["metrics"]`, `solhvorf/core/metrics.py`). Úttak í
`build/balance/v3/`. Tölum leiksins er EKKI breytt eftir botinum (S7): gildi utan
markgilda eru viðvörun í töflunni, og botinum er ekki breytt til að standast þau.

    python tools/balance.py run --skills all --weapons all --seeds 100 --seed-base 5000
                                --garments none|all|both [--rune ID] [--fresh|--veteran]
                                --jobs J --out <nafn>.jsonl [--md <nafn>.md]
    python tools/balance.py report SKRÁ... --out <nafn>.md
    python tools/balance.py campaign --skill medal|all --runs 40 --seed-base 9000 [--fresh]
                                     [--campaigns C] --jobs J --out <nafn>.jsonl
    python tools/balance.py runes --skill medal --seeds 100 [--weapons atgeir] --jobs J
                                  --out <nafn>.jsonl
    python tools/balance.py gate [--wave 5] [--jobs J]
    python tools/balance.py sweep --set SLÓÐ=v1,v2,... [--set …] --skill medal|all
                                  --weapons all --seeds 60 --seed-base 7000
                                  [--garments none|all] [--skammdegi N] [--boss ID]
                                  [--propose] [--min-skills 2] [--from SKRÁ]
                                  --jobs J --out sweep_<nafn>.jsonl

- `run`: vopn × færnistig × seeds (röð `play.plan_runs`: sömu seeds á hvern reit), JSONL.
- `report`: tafla á reit (vopn × færnistig) fyrir hvern mælikvarða, með markgildi og „✓“
  eða „utan“, og staðalskekkju sigurhlutfalls (um 4,6 stig við 100 run). Hópar eftir
  flíkum, vistun (ný / fresh / veteran) og þvinguðum rúnum.
- `campaign`: run í röð á sömu vistun í minni; eftir hvert run kaupir botinn ódýrasta
  hlutinn sem hann hefur efni á, aftur og aftur, og velur síðasta keypta vopnið
  (`solhvorf.sim.harness.buy_cheapest`). Skráir runið þar sem allt er keypt og, með
  `--fresh`, þar sem allt er opnað, og hve mörg ný atriði (opnun, ný vera, Boss, Elite,
  afbrigði, rún, stafur, atburður, bragur sem birtist í fyrsta sinn) hvert run sýnir.
- `runes`: hver rún þvinguð (`Sim(runes=(id,))`) á sömu seeds á móti engri rún (pöruð hönnun).
- `sweep` (V47): hver slóð (`solhvorf/sim/overrides.py`) á hverju gildi, alltaf `--veteran`,
  SÖMU seeds fyrir öll gildi og núverandi gildi (pöruð hönnun). Gildi sem er jafnt núverandi
  gildi notar núverandi run. Tafla í `<out>.md`: hver mælikvarði á hvert gildi, pöruð
  breyting frá núverandi gildi með 95% bili (t-bil á mun para; hópmælikvarðar: bootstrap
  á pörum) og ✓/utan. Slóð úr v2 er merkt „aðeins mæling (S7)“ og fer aldrei í tillögu.
  `--propose` skrifar `build/balance/v3/tillogur_v47.md` (sjá `propose`). `--from SKRÁ`:
  taflan úr eldri keyrslu án nýrra runa.
- `--skammdegi N` (`run`, `sweep`): runið á Skammdegi-stigi N (eins og `--smoke --skammdegi`).
- `gate`: litla taflan í hliði hverrar bylgju frá 5: öll vopn × 3 færnistig × 4 seeds án
  flíka, bæði `--fresh` og `--veteran`; `--play 4 --skill medal --weapon atgeir --fresh`
  (undirferli `main.py`); `godur` með öllum flíkum (sömu run og `--play`-keyrsla hliðsins,
  V17, eða `--godur SKRÁ`); og stutt `campaign --fresh --skill all` (líkur á engu nýju í
  10. runi). Skilakóði 1 aðeins við brot (invariants), `watchdog`, `stuck`, villu eða
  debug-köll; `byrjandi` yfir 12,5% sigra og `godur` (allar flíkur) undir 12,5% eru
  viðvaranir. Taflan í `build/balance/v3/b<n>.md`.

Ekkert nýtt safn: aðeins staðalsafn Python og leikurinn sjálfur.
"""

import argparse
import copy
import json
import math
import os
import subprocess
import sys
import threading
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
OUT_DIR = ROOT / "build" / "balance" / "v3"

SKILLS = ("byrjandi", "medal", "godur")
ALL = "all"
BOSS_ORDER = ("natttroll", "jolakottur", "gryla")
FLOORS = (1, 2, 3)
FAIL_RESULTS = ("stuck", "error")
DEFAULT_MAX_MINUTES = 40
DEFAULT_JOBS = 2                # samhliða ferli ef --jobs er ekki gefið (lágt álag á vélina)
DEFAULT_SEEDS = 100
DEFAULT_SEED_BASE = 5000
CAMPAIGN_SEED_BASE = 9000
CAMPAIGN_STRIDE = 1000          # seed-bil milli herferða sama færnistigs
CAMPAIGN_RUNS = 40
CAMPAIGN_CHECK_RUN = 10         # „líkur á engu nýju í 10. runi“
RUNES_SEED_BASE = 6000
GATE_SEEDS = 4
GATE_SEED_BASE = 7000
GATE_PLAY_ARGS = ("--play", "4", "--skill", "medal", "--weapon", "atgeir", "--fresh")
GATE_GODUR_SEED_BASE = 1000     # = `--play` V17 (sjálfgefið seed_base)
GATE_CAMPAIGN_RUNS = 10
GATE_WAVE = 5
DEFAULT_START_WEAPON = "atgeir"
# Afrek sem eru langtímamarkmið (Skammdegi V26 og Sagnakverið V38): opnanir þeirra teljast
# ekki með í „run til að opna allt“ (PLAN-V3.md, V27).
LONG_TERM_ACHIEVEMENTS = ("skammdegi3", "threttandinn", "codex_full")
LONG_TERM_PREFIXES = ("skammdegi", "codex")
OIL_CURVE_MIN = (1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 18, 20)    # mínútur í lýsisferlinum
NEW_KINDS = ("unlock", "enemy", "boss", "elite", "variant", "rune", "stave", "event", "mood")
SEEN_KINDS = NEW_KINDS[1:]

# ══ Markgildi (PLAN-V3.md, V27 og kafli 8.4): UPPHAFSTÖLUR, hver þarf staðfestingu
# manneskju (spilunarskráin og PLAYTEST.md, V49). (lægst, hæst, hæst_með) í einingu
# mælikvarðans; hæst_með=False: „< hæst“. ══
TARGETS = {
    "win_none": {"byrjandi": (0, 3), "medal": (8, 15), "godur": (35, 50)},
    "win_all": {"byrjandi": (5, 10), "medal": (20, 35), "godur": (60, 75)},
    "natttroll_pct": {"byrjandi": (30, 45), "medal": (75, 90), "godur": (95, 100)},
    "oil_stairs1": {"byrjandi": (25, 55), "medal": (40, 70), "godur": (55, 85)},
    "oil_zero_pct": {"byrjandi": (40, 60), "medal": (15, 30), "godur": (0, 10, False)},
    # Líf töpuð í bardagaherbergi (meðal): 0,5 / 1,0 / 1,5 ± 20% (túlkun coder: sama vik
    # og tímaáætlunin, sjá skýrslu V27)
    "fight_hp1": {"medal": (0.4, 0.6)},
    "fight_hp2": {"medal": (0.8, 1.2)},
    "fight_hp3": {"medal": (1.2, 1.8)},
    "fight_t1": {"medal": (21, 31)},
    "fight_t2": {"medal": (27, 41)},
    "fight_t3": {"medal": (34, 50)},
    "boss_t1": {"medal": (75, 110)},
    "boss_t2": {"medal": (95, 140)},
    "boss_t3": {"medal": (115, 170)},
    "win_time_min": {"medal": (15, 20)},
    "death_cause_max_pct": {"medal": (0, 30)},
    "pool_share_pct": {"medal": (2, 35)},
    "weapon_spread_pp": {"medal": (0, 10)},
    "rune_delta_pp": {"medal": (1, 15)},
    "buy_all_runs": {"medal": (15, 25)},
    "unlock_all_runs": {"medal": (10, 15)},
    "no_new_p10_pct": {"byrjandi": (0, 20), "medal": (0, 20), "godur": (0, 20)},
    # ── V47 ── markgildi nýja efnisins (PLAN-V3.md, V47; medal nema annað sé sagt; F5 þar
    # sem pakkalýsingin nefnir það, annars viðbót ritara)
    "weapon_dev_pp": {"medal": (0, 10)},        # sigur hvers vopns frá meðaltali vopnanna (F5)
    "elite_hp_ratio": {"medal": (1, 2)},        # líf í Elite-herbergi / í bardagaherbergi hæðar
    "bandrune_delta_pp": {"medal": (3, 20)},    # þvinguð bandrún (rúnir: rune_delta_pp, F5)
    "crossroads_delta_pp": {"medal": (-8, 8)},  # spil Krossgatna miðað við að þegja
    "skammdegi_step_pp": {"godur": (2, 8)},     # godur, allar flíkur: fall á stig
    "skammdegi6_win_pct": {"godur": (20, 100)},
    "skammdegi13_win_pct": {"godur": (5, 100)},
    "alt_boss_fell_pp": {"medal": (0, 10)},     # |fellir varaboss − fellir Bossinn sem hann leysir af|
    "silver_delta_pct": {"medal": (-15, 15)},   # atburðir, fundir og herbergi: silfur á run
    "oil_delta_pct": {"medal": (-15, 15)},      # … og lýsi á run (við stigann á 1. hæð)
}
# Víð mörk litlu töflunnar (viðvörun, ekki fall hliðsins)
GATE_LIMITS = {"byrjandi_none_max_pct": 12.5, "godur_all_min_pct": 12.5}

OK_MARK = "✓"
OUT_MARK = "utan"
NA = "–"


# ══ Hjálparföll ══════════════════════════════════════
def _boot_game_modules():
    """Dummy-reklar og efnisskráin (WEAPONS, RUNES og opnanir sjá alla efnispakka)."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    from solhvorf import content
    content.ensure_loaded()


def out_path(name, suffix=None):
    """Nafn án möppu fer í build/balance/v3/; slóð er notuð eins og hún er."""
    p = Path(name)
    if suffix and not p.suffix:
        p = p.with_suffix(suffix)
    if not p.is_absolute() and len(p.parts) == 1:
        p = OUT_DIR / p
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def metrics_of(line):
    """Mælingar línunnar: `line["metrics"]` (bot) eða línan sjálf (spilunarskráin)."""
    m = line.get("metrics")
    if isinstance(m, dict):
        return m
    return line if "mformat" in line else {}


def read_jsonl(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            raw = raw.strip()
            if raw:
                try:
                    out.append(json.loads(raw))
                except ValueError:
                    continue
    return out


def write_jsonl(path, lines):
    with open(path, "w", encoding="utf-8") as fh:
        for ln in lines:
            fh.write(json.dumps(ln, ensure_ascii=False) + "\n")


def mean(values):
    vals = [float(v) for v in values if v is not None]
    return sum(vals) / len(vals) if vals else None


def median(values):
    vals = sorted(float(v) for v in values if v is not None)
    n = len(vals)
    if not n:
        return None
    return vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2.0


def pct(k, n):
    return 100.0 * k / n if n else None


def win_se(p_pct, n):
    """Staðalskekkja sigurhlutfalls í prósentustigum: √(p(1−p)/n)."""
    if p_pct is None or not n:
        return None
    p = p_pct / 100.0
    return 100.0 * math.sqrt(max(0.0, p * (1.0 - p)) / n)


def target_for(key, skill):
    spec = TARGETS.get(key, {}).get(skill)
    if spec is None:
        return None
    lo, hi = spec[0], spec[1]
    hi_incl = spec[2] if len(spec) > 2 else True
    return lo, hi, hi_incl


def in_target(value, target):
    if value is None or target is None:
        return None
    lo, hi, hi_incl = target
    if lo is not None and value < lo:
        return False
    if hi is not None:
        if hi_incl and value > hi:
            return False
        if not hi_incl and value >= hi:
            return False
    return True


def fmt_target(target):
    if target is None:
        return NA
    lo, hi, hi_incl = target
    if not hi_incl and (lo is None or lo == 0):
        return "< %s" % _num(hi)
    if hi in (100,) and lo is not None and lo > 0 and hi_incl:
        return "≥ %s" % _num(lo)
    if lo in (None, 0) and hi_incl:
        return "≤ %s" % _num(hi)
    return "%s–%s" % (_num(lo), _num(hi))


def _num(v):
    if v is None:
        return NA
    if float(v).is_integer():
        return "%d" % int(v)
    return ("%.1f" % v).replace(".", ",")


def _f(v, nd=1):
    if v is None:
        return NA
    return ("%.*f" % (nd, v)).replace(".", ",")


def run_failed(line):
    return (line.get("invariants", 0) > 0 or line.get("watchdog", 0) > 0
            or line.get("result") in FAIL_RESULTS or line.get("debug_calls", 0) > 0)


def mode_of(line):
    if line.get("gating"):
        return "fresh"
    if line.get("veteran"):
        return "veteran"
    return "ny"


MODE_NAMES = {"fresh": "ný vistun með hliðum (--fresh)", "veteran": "eitt lokið run (--veteran)",
              "ny": "ný vistun án hliða"}
GARMENT_NAMES = {"none": "án flíka", "all": "með allar flíkur"}


# ══ Tölfræði reits ══════════════════════════════════
def cell_stats(lines):
    """Mælikvarðar hóps af runum (reitur: vopn × færnistig, eða fleiri saman)."""
    n = len(lines)
    s = {"n": n}
    wins = sum(1 for ln in lines if ln.get("result") == "victory")
    s["wins"] = wins
    s["win_pct"] = pct(wins, n)
    s["win_se"] = win_se(s["win_pct"], n)
    ms = [metrics_of(ln) for ln in lines]
    # Nátttröllið: hlutfall runa (sem byrja á 1. hæð) sem fella það
    first = [(ln, m) for ln, m in zip(lines, ms) if int(ln.get("biome_start", 1) or 1) == 1]
    fell = 0
    for ln, m in first:
        rec = (m.get("bosses") or {}).get("natttroll") or (ln.get("bosses") or {}).get(
            "natttroll") or {}
        fell += 1 if rec.get("defeated") else 0
    s["natttroll_pct"] = pct(fell, len(first))
    s["bosses_fell"] = {}
    for b in BOSS_ORDER:
        s["bosses_fell"][b] = sum(1 for ln in lines
                                  if ((metrics_of(ln).get("bosses") or {}).get(b) or {}).get(
                                      "defeated"))
    stairs1 = [((m.get("floors") or {}).get("1") or {}).get("oil_stairs") for m in ms]
    stairs1 = [v for v in stairs1 if v is not None]
    s["oil_stairs1"] = median(stairs1)
    s["oil_stairs1_n"] = len(stairs1)
    stairs2 = [((m.get("floors") or {}).get("2") or {}).get("oil_stairs") for m in ms]
    s["oil_stairs2"] = median(v for v in stairs2 if v is not None)
    with_m = [m for m in ms if m]
    # Lýsisferill: miðgildi lýsis eftir k mínútur (sýni k·60 − 1), meðal runa sem ná þangað
    curve = []
    for k in OIL_CURVE_MIN:
        vals = []
        for m in with_m:
            samples = (m.get("oil") or {}).get("samples") or ()
            i = k * 60 - 1
            if i < len(samples) and samples[i] is not None:
                vals.append(samples[i])
        curve.append((median(vals), len(vals)))
    s["oil_curve"] = curve
    s["oil_zero_pct"] = pct(sum(1 for m in with_m if (m.get("oil") or {}).get("zero_n", 0) >= 1),
                            len(with_m))
    s["oil_zero_s"] = mean((m.get("oil") or {}).get("zero_s") for m in with_m)
    s["shadow_pct"] = pct(sum(1 for m in with_m if (m.get("oil") or {}).get("shadow", 0) >= 1),
                          len(with_m))
    for b in FLOORS:
        fights = [f for m in with_m for f in (m.get("fights") or ())
                  if f.get("b") == b and f.get("type", "combat") == "combat"]
        s["fight_hp%d" % b] = mean(f.get("hp", 0) for f in fights)
        s["fight_n%d" % b] = len(fights)
        done = [f for f in fights if f.get("done")]
        s["fight_t%d" % b] = mean(f.get("t") for f in done)
        elites = [f for m in with_m for f in (m.get("fights") or ())
                  if f.get("b") == b and f.get("type") == "elite" and f.get("done")]
        s["elite_t%d" % b] = mean(f.get("t") for f in elites)
        boss_id = BOSS_ORDER[b - 1]
        recs = [((m.get("bosses") or {}).get(boss_id)) for m in with_m]
        recs = [r for r in recs if r and r.get("defeated")]
        s["boss_t%d" % b] = mean(r.get("t") for r in recs)
        s["boss_fight_t%d" % b] = mean(r.get("fight_s") for r in recs)
        s["boss_n%d" % b] = len(recs)
        floor_t = [((m.get("floors") or {}).get(str(b)) or {}).get("t") for m in with_m]
        s["floor_t%d" % b] = mean(floor_t)
    victories = [ln for ln in lines if ln.get("result") == "victory"]
    s["win_time_min"] = mean((metrics_of(ln).get("time_s") or ln.get("time_s") or 0) / 60.0
                             for ln in victories) if victories else None
    s["time_min"] = mean((ln.get("time_s") or 0) / 60.0 for ln in lines) if lines else None
    causes = Counter()
    deaths_by_floor = Counter()
    for ln, m in zip(lines, ms):
        if ln.get("result") != "death":
            continue
        d = m.get("death") or {}
        src = d.get("source") or ln.get("killed_by") or "?"
        key = src + (":" + d["pattern"] if d.get("pattern") else "")
        causes[key] += 1
        deaths_by_floor[int(d.get("b") or ln.get("biome_reached") or 0)] += 1
    s["causes"] = causes
    s["deaths"] = sum(causes.values())
    s["deaths_by_floor"] = deaths_by_floor
    top = causes.most_common(1)
    s["death_cause_max_pct"] = pct(top[0][1], s["deaths"]) if top else None
    s["death_cause_top"] = top[0][0] if top else None
    # Líf töpuð eftir uppruna á hverri hæð
    floor_src = {b: Counter() for b in FLOORS}
    for m in with_m:
        for b, srcs in ((m.get("hp") or {}).get("floor_source") or {}).items():
            try:
                bi = int(b)
            except ValueError:
                continue
            if bi in floor_src:
                floor_src[bi].update({k: int(v) for k, v in srcs.items()})
    s["floor_source"] = floor_src
    s["hp_total"] = mean((m.get("hp") or {}).get("total", 0) for m in with_m)
    for key in ("dash", "flare", "brazier", "barrel"):
        s["use_" + key] = mean((m.get("use") or {}).get(key, 0) for m in with_m)
    s["reaction_ms"] = median(m.get("reaction_ms") for m in with_m)
    s["silver_end"] = mean(m.get("silver_end") for m in with_m)
    s["stuck"] = sum(1 for ln in lines if ln.get("result") == "stuck")
    s["errors"] = sum(1 for ln in lines if ln.get("result") == "error")
    s["timeouts"] = sum(1 for ln in lines if ln.get("result") == "timeout")
    s["invariants"] = sum(int(ln.get("invariants", 0) or 0) for ln in lines)
    s["watchdog"] = sum(int(ln.get("watchdog", 0) or 0) for ln in lines)
    s["debug_calls"] = sum(int(ln.get("debug_calls", 0) or 0) for ln in lines)
    s["failed"] = sum(1 for ln in lines if run_failed(ln))
    return s


def pool_of(floor):
    """Verur í pool hæðarinnar (config.WAVES), í röð töflunnar."""
    from solhvorf.config import WAVES
    return list((WAVES.get("pools") or {}).get(floor, {}))


def pool_shares(stats, floor):
    """{vera: hlutfall (%) af töpuðu lífi hæðarinnar} fyrir verur í pool."""
    src = stats["floor_source"].get(floor) or Counter()
    total = sum(src.values())
    out = {}
    for e in pool_of(floor):
        out[e] = pct(src.get(e, 0), total) if total else None
    return out, total


# ══ Skýrslan ═══════════════════════════════════════
def _group_key(line):
    runes = tuple(line.get("runes") or ())
    return (line.get("garments", "none") or "none", mode_of(line), runes,
            str(line.get("batch") or ""))


def _group_title(key):
    garments, mode, runes, batch = key
    t = "%s · %s" % (GARMENT_NAMES.get(garments, garments), MODE_NAMES.get(mode, mode))
    if runes:
        t += " · þvinguð rún: %s" % ", ".join(runes)
    if batch:
        t += " · %s" % batch
    return t


class Flags:
    """Gildi utan markgilda (viðvaranir)."""

    def __init__(self):
        self.items = []

    def mark(self, value, target, where, record=True):
        ok = in_target(value, target)
        if ok is None:
            return ""
        if not ok:
            if record:
                self.items.append("%s: %s (markgildi %s)" % (where, _f(value),
                                                             fmt_target(target)))
            return " " + OUT_MARK
        return " " + OK_MARK


def _cell(value, target, flags, where, nd=1):
    if value is None:
        return NA
    return _f(value, nd) + flags.mark(value, target, where)


METRIC_ROWS = (
    # (lykill, heiti, aukastafir, markgildislykill (None = enginn))
    ("natttroll_pct", "Fellir Nátttröllið (% runa)", 1, "natttroll_pct"),
    ("oil_stairs1", "Lýsi við stigann á 1. hæð (miðgildi)", 1, "oil_stairs1"),
    ("oil_zero_pct", "Run þar sem lýsið fer í 0 minnst einu sinni (%)", 1, "oil_zero_pct"),
    ("fight_hp1", "Líf töpuð í bardagaherbergi, 1. hæð (meðal)", 2, "fight_hp1"),
    ("fight_hp2", "Líf töpuð í bardagaherbergi, 2. hæð (meðal)", 2, "fight_hp2"),
    ("fight_hp3", "Líf töpuð í bardagaherbergi, 3. hæð (meðal)", 2, "fight_hp3"),
    ("fight_t1", "Bardagaherbergi, 1. hæð (s, hreinsuð)", 1, "fight_t1"),
    ("fight_t2", "Bardagaherbergi, 2. hæð (s, hreinsuð)", 1, "fight_t2"),
    ("fight_t3", "Bardagaherbergi, 3. hæð (s, hreinsuð)", 1, "fight_t3"),
    ("boss_t1", "Nátttröllið með innkomu (s, fellt)", 1, "boss_t1"),
    ("boss_t2", "Jólakötturinn með innkomu (s, felldur)", 1, "boss_t2"),
    ("boss_t3", "Grýla með innkomu (s, felld)", 1, "boss_t3"),
    ("boss_fight_t1", "Nátttröllið án innkomu (s)", 1, None),
    ("boss_fight_t2", "Jólakötturinn án innkomu (s)", 1, None),
    ("boss_fight_t3", "Grýla án innkomu (s)", 1, None),
    ("win_time_min", "Sigur-run (mínútur)", 1, "win_time_min"),
    ("death_cause_max_pct", "Algengasta dauðaorsök (% dauðsfalla)", 1, "death_cause_max_pct"),
    ("time_min", "Lengd runs (mínútur, öll)", 1, None),
    ("floor_t1", "Tími á 1. hæð (s)", 1, None),
    ("floor_t2", "Tími á 2. hæð (s)", 1, None),
    ("floor_t3", "Tími á 3. hæð (s)", 1, None),
    ("elite_t1", "Elite-herbergi, 1. hæð (s)", 1, None),
    ("elite_t2", "Elite-herbergi, 2. hæð (s)", 1, None),
    ("elite_t3", "Elite-herbergi, 3. hæð (s)", 1, None),
    ("oil_zero_s", "Tími í 0 lýsi (s á run)", 1, None),
    ("shadow_pct", "Run þar sem Skuggabaldur birtist (%)", 1, None),
    ("hp_total", "Líf töpuð á run", 1, None),
    ("use_dash", "Dash á run", 1, None),
    ("use_flare", "Blossar á run", 1, None),
    ("use_brazier", "Eldstæði kveikt á run", 1, None),
    ("use_barrel", "Tunnur opnaðar á run", 1, None),
    ("reaction_ms", "Viðbragðstími (ms, miðgildi)", 0, None),
    ("silver_end", "Silfur lagt inn við lok", 0, None),
)


def _by_cell(lines):
    weapons, skills = [], []
    cells = {}
    for ln in lines:
        w, s = ln.get("weapon"), ln.get("skill")
        if w not in weapons:
            weapons.append(w)
        if s not in skills:
            skills.append(s)
        cells.setdefault((w, s), []).append(ln)
    skills = [s for s in SKILLS if s in skills] + [s for s in skills if s not in SKILLS]
    return weapons, skills, cells


def _table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return out


def report_group(lines, title, flags):
    """Markdown-línur eins hóps (sömu flíkur, vistun og rúnir)."""
    weapons, skills, cells = _by_cell(lines)
    garments = lines[0].get("garments", "none") if lines else "none"
    win_key = "win_all" if garments == "all" else "win_none"
    stats = {k: cell_stats(v) for k, v in cells.items()}
    per_skill = {s: cell_stats([ln for ln in lines if ln.get("skill") == s]) for s in skills}
    out = ["## %s (%d run)" % (title, len(lines)), ""]
    # Yfirlit (öll vopn saman); merkin hér eru ekki talin aftur í „Utan marka“
    out.append("### Yfirlit (öll vopn saman)")
    out.append("")
    rows = []
    row = ["Sigurhlutfall (%)"]
    for s in skills:
        st = per_skill[s]
        row.append("%s ± %s%s · %s" % (_f(st["win_pct"]), _f(st["win_se"]), flags.mark(
            st["win_pct"], target_for(win_key, s), "", record=False),
            fmt_target(target_for(win_key, s))))
    rows.append(row)
    for key, name, nd, tkey in METRIC_ROWS:
        row = [name]
        for s in skills:
            v = per_skill[s].get(key)
            target = target_for(tkey, s) if tkey else None
            cell = _f(v, nd) + (flags.mark(v, target, "", record=False) if v is not None
                                else "")
            if target is not None:
                cell += " · " + fmt_target(target)
            row.append(cell)
        rows.append(row)
    out += _table(["mælikvarði (gildi · markgildi)"] + skills, rows) + [""]
    # Sigurhlutfall
    out.append("### Sigurhlutfall %s (%%, ± staðalskekkja, sigrar/run)" % (
        GARMENT_NAMES.get(garments, garments)))
    out.append("")
    rows = [["*markgildi*"] + [fmt_target(target_for(win_key, s)) for s in skills]]
    for w in weapons + [None]:
        row = [w or "**öll vopn**"]
        for s in skills:
            st = stats.get((w, s)) if w is not None else per_skill.get(s)
            if not st or not st["n"]:
                row.append(NA)
                continue
            mark = flags.mark(st["win_pct"], target_for(win_key, s),
                              "%s · sigur %s/%s" % (title, w or "öll", s))
            row.append("%s ± %s (%d/%d)%s" % (_f(st["win_pct"]), _f(st["win_se"]),
                                             st["wins"], st["n"], mark))
        rows.append(row)
    out += _table(["vopn"] + skills, rows) + [""]
    # Munur milli vopna
    spread_row = ["mest − minnst (prósentustig)"]
    for s in skills:
        vals = [stats[(w, s)]["win_pct"] for w in weapons if (w, s) in stats]
        if len(vals) >= 2:
            spread = max(vals) - min(vals)
            spread_row.append(_f(spread) + flags.mark(spread, target_for("weapon_spread_pp", s),
                                                      "%s · munur vopna %s" % (title, s)))
        else:
            spread_row.append(NA)
    out.append("### Munur á sigurhlutfalli milli vopna")
    out.append("")
    out += _table(["", *skills], [["*markgildi*"] + [fmt_target(target_for(
        "weapon_spread_pp", s)) for s in skills], spread_row]) + [""]
    # Aðrir mælikvarðar
    for key, name, nd, tkey in METRIC_ROWS:
        out.append("### " + name)
        out.append("")
        rows = [["*markgildi*"] + [fmt_target(target_for(tkey, s)) if tkey else NA
                                   for s in skills]]
        for w in weapons + [None]:
            row = [w or "**öll vopn**"]
            for s in skills:
                st = stats.get((w, s)) if w is not None else per_skill.get(s)
                if not st or not st["n"]:
                    row.append(NA)
                    continue
                target = target_for(tkey, s) if tkey else None
                row.append(_cell(st.get(key), target, flags,
                                 "%s · %s · %s/%s" % (title, name, w or "öll", s), nd))
            rows.append(row)
        out += _table(["vopn"] + skills, rows) + [""]
    # Lýsisferill
    out.append("### Lýsisferill (miðgildi lýsis eftir mínútum leiktíma; öll vopn; run sem "
               "ná þangað í sviga)")
    out.append("")
    rows = []
    for s in skills:
        st = per_skill[s]
        rows.append([s] + ["%s (%d)" % (_f(v, 0), n) if v is not None else NA
                           for v, n in st["oil_curve"]]
                    + [_f(st["oil_stairs1"]), _f(st["oil_stairs2"])])
    out += _table(["færnistig"] + ["%d mín" % k for k in OIL_CURVE_MIN]
                  + ["stigi 1", "stigi 2"], rows) + [""]
    # Dauðaorsakir
    out.append("### Dauðaorsakir (vera[:mynstur Bossins], % dauðsfalla; öll vopn)")
    out.append("")
    rows = []
    for s in skills:
        st = per_skill[s]
        top = ", ".join("%s %s%%" % (k, _f(pct(v, st["deaths"]), 0))
                        for k, v in st["causes"].most_common(6)) or NA
        floors = " / ".join(str(st["deaths_by_floor"].get(b, 0)) for b in FLOORS)
        rows.append([s, st["deaths"], floors, top])
    out += _table(["færnistig", "dauðsföll", "á hæð 1/2/3", "algengastar"], rows) + [""]
    # Hlutur vera í töpuðu lífi hæðar
    for b in FLOORS:
        out.append("### Hlutur vera í töpuðu lífi %d. hæðar (%%; öll vopn)" % b)
        out.append("")
        head = ["vera"] + skills
        rows = [["*markgildi*"] + [fmt_target(target_for("pool_share_pct", s)) for s in skills]]
        shares = {s: pool_shares(per_skill[s], b) for s in skills}
        for e in pool_of(b):
            row = [e]
            for s in skills:
                share, total = shares[s]
                v = share.get(e)
                row.append(_cell(v, target_for("pool_share_pct", s), flags,
                                 "%s · hlutur %s á %d. hæð/%s" % (title, e, b, s))
                           if total else NA)
            rows.append(row)
        rows.append(["*líf töpuð alls*"] + [str(shares[s][1]) for s in skills])
        out += _table(head, rows) + [""]
    # Bossar felldir
    out.append("### Bossar felldir (run; öll vopn)")
    out.append("")
    rows = [[s] + [per_skill[s]["bosses_fell"][b] for b in BOSS_ORDER] + [per_skill[s]["n"]]
            for s in skills]
    out += _table(["færnistig", *BOSS_ORDER, "run"], rows) + [""]
    # Vandamál
    out.append("### Vandamál (hlið: 0 brot, 0 varðhundur, 0 föst)")
    out.append("")
    rows = [[s, per_skill[s]["failed"], per_skill[s]["stuck"], per_skill[s]["errors"],
             per_skill[s]["timeouts"], per_skill[s]["invariants"], per_skill[s]["watchdog"],
             per_skill[s]["debug_calls"]] for s in skills]
    out += _table(["færnistig", "féllu", "föst", "villur", "timeout", "brot", "varðhundur",
                   "debug"], rows) + [""]
    return out


def report(lines, title="Jafnvægi", sources=(), extra=None):
    """Markdown-tafla allra hópa; skilar (texti, Flags)."""
    flags = Flags()
    groups = {}
    for ln in lines:
        groups.setdefault(_group_key(ln), []).append(ln)
    out = ["# " + title, ""]
    out.append("Búið til %s úr %s (%d run). Markgildin eru UPPHAFSTÖLUR (PLAN-V3.md kafli 8.4) "
               "og þarfnast staðfestingar manneskju; „%s“ = utan markgilda (viðvörun, ekki fall). "
               "Tölum leiksins er ekki breytt eftir botinum (S7)." % (
                   datetime.now().strftime("%Y-%m-%d %H:%M"),
                   ", ".join(str(s) for s in sources) or "línum", len(lines), OUT_MARK))
    out.append("")
    if extra:
        out += list(extra) + [""]
    for key in sorted(groups, key=lambda k: (k[0] != "none", k[3], k[1], k[2])):
        out += report_group(groups[key], _group_title(key), flags)
    out.append("## Utan marka (%d)" % len(flags.items))
    out.append("")
    out += ["- " + item for item in flags.items] or ["- ekkert"]
    out.append("")
    return "\n".join(out), flags


# ══ Keyrsla ═══════════════════════════════════════
def plan(skills, weapons, seeds, seed_base, garments="none", runes=(), gating=None,
         veteran=False, max_minutes=DEFAULT_MAX_MINUTES, audio=False, skammdegi=None,
         overrides=None, boss=None, boss_floor=None):
    """kwargs `harness.run_one` í röð `play.plan_runs` (sömu seeds á hvern reit). ── V47 ──
    skammdegi, overrides, boss og boss_floor bætast aðeins við kwargs þegar þau eru gefin."""
    from solhvorf.sim.play import plan_runs
    out = []
    for _k, seed, w, s in plan_runs(None, int(seeds), list(weapons), list(skills),
                                    int(seed_base)):
        kw = {"seed": seed, "weapon": w, "skill": s, "garments": garments,
              "runes": list(runes), "gating": gating, "veteran": bool(veteran),
              "max_minutes": float(max_minutes), "audio": bool(audio)}
        if skammdegi:
            kw["skammdegi"] = int(skammdegi)
        if overrides:
            kw["overrides"] = dict(overrides)
        if boss:
            kw["boss"] = boss
            if boss_floor:
                kw["boss_floor"] = int(boss_floor)
        out.append(kw)
    return out


def _jobs(jobs):
    if jobs is not None:
        return max(1, int(jobs))
    return DEFAULT_JOBS


def _progress(label, done, total, t0):
    el = time.perf_counter() - t0
    eta = el / done * (total - done) if done else 0.0
    print("[%s] %d/%d run · %.0f s · eftir um %.0f s" % (label, done, total, el, eta),
          file=sys.stderr, flush=True)


def run_batch(payload, jobs=None, out=None, label="run"):
    """Hvert run í eigin ferli (`play.run_job`); línur í röð payload (líka í `out`)."""
    from concurrent.futures import ProcessPoolExecutor, as_completed
    from solhvorf.sim import play
    lines = [None] * len(payload)
    if not payload:
        return []
    fh = open(out, "w", encoding="utf-8") if out else None
    t0 = time.perf_counter()
    nxt = done = 0
    step = max(1, len(payload) // 20)
    try:
        with ProcessPoolExecutor(max_workers=min(_jobs(jobs), len(payload)),
                                 max_tasks_per_child=1) as pool:
            futs = {pool.submit(play.run_job, p): i for i, p in enumerate(payload)}
            for fut in as_completed(futs):
                i = futs[fut]
                try:
                    lines[i] = fut.result()
                except Exception as exc:         # ferlið dó
                    lines[i] = play.error_line(payload[i], exc)
                done += 1
                if done % step == 0 or done == len(payload):
                    _progress(label, done, len(payload), t0)
                while nxt < len(lines) and lines[nxt] is not None:
                    if fh is not None:
                        fh.write(json.dumps(lines[nxt], ensure_ascii=False) + "\n")
                        fh.flush()
                    nxt += 1
    finally:
        if fh is not None:
            fh.close()
    return lines


def _resolve(value, choices):
    if value in (None, ALL):
        return list(choices)
    return [v.strip() for v in str(value).split(",") if v.strip()]


# ══ Herferð (campaign) ═══════════════════════════════
def unlock_keys_all(reg=None):
    """Lyklar („kind:id“) alls sem afrekin opna, nema langtímamarkmiðin."""
    from solhvorf.meta.unlocks import key_of, unlock_table
    out = []
    for (kind, ident), aid in unlock_table(reg).items():
        if aid in LONG_TERM_ACHIEVEMENTS or str(aid).startswith(LONG_TERM_PREFIXES):
            continue
        out.append(key_of(kind, ident))
    return out


def save_unlocks(save):
    meta = (save or {}).get("meta") or {}
    value = meta.get("unlocks")
    return set(v for v in value if isinstance(v, str)) if isinstance(value, list) else set()


def all_unlocked(save, keys=None):
    keys = unlock_keys_all() if keys is None else keys
    have = save_unlocks(save)
    return all(k in have for k in keys)


def save_all_bought(save):
    from solhvorf.meta.progression import MetaProgression
    from solhvorf.sim.harness import all_bought
    return all_bought(MetaProgression(copy.deepcopy(save)))


def new_things(line, seen, unlocks_before, unlocks_after):
    """Ný atriði sem runið sýndi (fyrsta sinn í herferðinni): opnanir tilkynntar í lok
    runsins, og verur, Bossar, Elite, afbrigði, rúnir, stafir, atburðir og bragir sem sáust.
    `seen` (mengi (tegund, id)) uppfærist."""
    m = metrics_of(line)
    out = {k: 0 for k in NEW_KINDS}
    out["unlock"] = len(set(unlocks_after) - set(unlocks_before))
    for kind in SEEN_KINDS:
        for ident in (m.get("seen") or {}).get(kind) or ():
            key = (kind, ident)
            if key not in seen:
                seen.add(key)
                out[kind] += 1
    return out


def run_campaign(skill, runs, seed_base, fresh=False, runner=None, start_weapon=None,
                 max_minutes=DEFAULT_MAX_MINUTES, campaign=0, on_line=None, save=None):
    """Run í röð á sömu vistun. runner(kwargs) -> (lína, vistun eftir run og kaup).
    Skilar lista af færslum (ein á run)."""
    from solhvorf.meta.save import default_save
    save = copy.deepcopy(save) if save is not None else default_save()
    keys = unlock_keys_all() if fresh else None
    seen = set()
    out = []
    bought_all_at = unlocked_all_at = None
    for k in range(1, int(runs) + 1):
        meta = save.get("meta") or {}
        weapon = meta.get("selected_weapon") or start_weapon or DEFAULT_START_WEAPON
        if weapon not in (meta.get("weapons_unlocked") or [weapon]):
            weapon = DEFAULT_START_WEAPON
        before = save_unlocks(save)
        kwargs = {"seed": int(seed_base) + k - 1, "weapon": weapon, "skill": skill,
                  "save": save, "buy": True, "gating": True if fresh else None,
                  "max_minutes": float(max_minutes), "audio": False}
        line, save_after = runner(kwargs)
        if save_after is None:
            save_after = save
        after = save_unlocks(save_after)
        new = new_things(line, seen, before, after)
        bought = save_all_bought(save_after)
        if bought and bought_all_at is None:
            bought_all_at = k
        unlocked = all_unlocked(save_after, keys) if fresh else None
        if unlocked and unlocked_all_at is None:
            unlocked_all_at = k
        rec = {"campaign": campaign, "skill": skill, "k": k, "seed": kwargs["seed"],
               "weapon": weapon, "fresh": bool(fresh), "result": line.get("result"),
               "biome_reached": line.get("biome_reached"),
               "silver_end": metrics_of(line).get("silver_end"),
               "silver_bank": int(((save_after.get("meta") or {}).get("silver")) or 0),
               "bought": line.get("bought") or [], "all_bought": bool(bought),
               "all_unlocked": unlocked, "unlocks": len(after),
               "unlocks_total": len(keys) if keys is not None else None,
               "new": new, "new_total": sum(new.values()),
               "failed": run_failed(line), "line": line}
        out.append(rec)
        if on_line is not None:
            on_line(rec)
        save = save_after
    return out


def campaign_summary(records, check_run=CAMPAIGN_CHECK_RUN):
    """Samantekt herferða: run til að kaupa allt, til að opna allt, ný atriði á run og
    líkur á engu nýju í run `check_run` (hlutfall herferða)."""
    by = {}
    for r in records:
        by.setdefault((r["skill"], r["campaign"]), []).append(r)
    out = {"campaigns": [], "check_run": check_run}
    zero_at_check = total_at_check = 0
    for (skill, c), recs in sorted(by.items()):
        recs = sorted(recs, key=lambda r: r["k"])
        buy_at = next((r["k"] for r in recs if r["all_bought"]), None)
        unl_at = next((r["k"] for r in recs if r.get("all_unlocked")), None)
        at = next((r for r in recs if r["k"] == check_run), None)
        if at is not None and at.get("result") == "error":
            at = None                       # ferlið dó: runið segir ekkert um ný atriði
        if at is not None:
            total_at_check += 1
            zero_at_check += 1 if at["new_total"] == 0 else 0
        out["campaigns"].append({
            "skill": skill, "campaign": c, "runs": len(recs),
            "fresh": any(r.get("fresh") for r in recs), "buy_all_at": buy_at,
            "unlock_all_at": unl_at, "wins": sum(1 for r in recs if r["result"] == "victory"),
            "new_per_run": [r["new_total"] for r in recs],
            "zero_new_runs": [r["k"] for r in recs if r["new_total"] == 0
                              and r.get("result") != "error"],
            "errors": sum(1 for r in recs if r.get("result") == "error"),
            "failed": sum(1 for r in recs if r["failed"])})
    out["no_new_at_check_pct"] = pct(zero_at_check, total_at_check)
    out["no_new_at_check_n"] = total_at_check
    return out


def campaign_md(summary, flags=None, title="Herferð"):
    flags = flags if flags is not None else Flags()
    out = ["## %s" % title, ""]
    rows = []

    def at_cell(value, runs, key, skill, what):
        """„k“ með merki, eða „ekki á N run“ (utan ef N nær yfir efri mörk markgildisins)."""
        target = target_for(key, skill)
        where = "%s · %s (%s)" % (title, what, skill)
        if value is not None:
            return "%d" % value + flags.mark(value, target, where)
        text = "ekki á %d run" % runs
        if target is not None and target[1] is not None and runs > target[1]:
            flags.items.append("%s: %s (markgildi %s)" % (where, text, fmt_target(target)))
            text += " " + OUT_MARK
        return text

    for c in summary["campaigns"]:
        s = c["skill"]
        unl = (at_cell(c["unlock_all_at"], c["runs"], "unlock_all_runs", s,
                       "run til að opna allt") if c.get("fresh") else NA)
        rows.append([s, c["campaign"], c["runs"], c["wins"],
                     at_cell(c["buy_all_at"], c["runs"], "buy_all_runs", s,
                             "run til að kaupa allt"), unl,
                     " ".join(str(v) for v in c["new_per_run"]),
                     ", ".join(str(k) for k in c["zero_new_runs"]) or NA, c["failed"]])
    out += _table(["færnistig", "herferð", "run", "sigrar", "allt keypt í runi",
                   "allt opnað í runi", "ný atriði á run", "run án nýs", "féllu"], rows)
    out.append("")
    p = summary["no_new_at_check_pct"]
    target = target_for("no_new_p10_pct", "medal")
    out.append("Líkur á engu nýju í %d. runi: %s (%d herferðir)%s" % (
        summary["check_run"], _f(p) + " %" if p is not None else NA,
        summary["no_new_at_check_n"],
        flags.mark(p, target, "%s · líkur á engu nýju í %d. runi" % (title,
                                                                    summary["check_run"]))
        if p is not None else ""))
    out.append("")
    out.append("Markgildi: allt keypt %s run, allt opnað %s run (nema langtímamarkmið: %s), "
               "líkur á engu nýju í %d. runi %s." % (
                   fmt_target(target_for("buy_all_runs", "medal")),
                   fmt_target(target_for("unlock_all_runs", "medal")),
                   ", ".join(LONG_TERM_ACHIEVEMENTS), summary["check_run"],
                   fmt_target(target)))
    out.append("")
    return out, flags


def campaigns_parallel(skills, runs, seed_base, fresh, campaigns=1, jobs=None, out=None,
                       max_minutes=DEFAULT_MAX_MINUTES):
    """Herferðir samhliða (ein á færnistig og herferð); hvert run í eigin ferli."""
    from concurrent.futures import ProcessPoolExecutor
    from solhvorf.sim import play
    records = []
    lock = threading.Lock()
    fh = open(out, "w", encoding="utf-8") if out else None
    t0 = time.perf_counter()
    total = len(skills) * int(campaigns) * int(runs)
    workers = min(_jobs(jobs), max(1, len(skills) * int(campaigns)))

    def on_line(rec):
        with lock:
            records.append(rec)
            if fh is not None:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush()
            _progress("campaign", len(records), total, t0)

    try:
        with ProcessPoolExecutor(max_workers=workers, max_tasks_per_child=1) as pool:
            from concurrent.futures.process import BrokenProcessPool

            def runner(kwargs):
                try:
                    return pool.submit(play.run_job, kwargs).result()
                except BrokenProcessPool:
                    raise                       # ferlin dóu öll: herferðin stöðvast
                except Exception as exc:
                    return play.error_line(kwargs, exc), None

            errors = []

            def one(**kw):
                try:
                    run_campaign(**kw)
                except Exception:               # villa í herferðinni sjálfri: skráð
                    import traceback
                    errors.append(traceback.format_exc())

            threads = []
            for si, skill in enumerate(skills):
                for c in range(int(campaigns)):
                    base = int(seed_base) + CAMPAIGN_STRIDE * (si * int(campaigns) + c)
                    th = threading.Thread(target=one, kwargs={
                        "skill": skill, "runs": runs, "seed_base": base, "fresh": fresh,
                        "runner": runner, "max_minutes": max_minutes, "campaign": c,
                        "on_line": on_line})
                    th.start()
                    threads.append(th)
            for th in threads:
                th.join()
            for err in errors:
                print(err, file=sys.stderr)
            if errors:
                raise RuntimeError("campaign: %d herferðir brugðust" % len(errors))
    finally:
        if fh is not None:
            fh.close()
    return records


# ══ Rúnir (pöruð hönnun) ══════════════════════════════
def runes_md(lines, flags=None, title="Rúnir"):
    """Sigurhlutfall hverrar þvingaðrar rúnar á móti engri rún á sömu seeds."""
    flags = flags if flags is not None else Flags()
    base = {}
    by_rune = {}
    for ln in lines:
        runes = tuple(ln.get("runes") or ())
        key = (ln.get("seed"), ln.get("weapon"), ln.get("skill"))
        if not runes:
            base[key] = ln.get("result") == "victory"
        else:
            by_rune.setdefault(runes[0], {})[key] = ln.get("result") == "victory"
    n_base = len(base)
    base_pct = pct(sum(base.values()), n_base)
    out = ["## %s (pöruð hönnun: sömu seeds, vopn og færnistig)" % title, "",
           "Án rúnar: %s %% (%d/%d)." % (_f(base_pct), sum(base.values()), n_base), ""]
    rows = []
    for rune, res in sorted(by_rune.items()):
        keys = [k for k in res if k in base]
        n = len(keys)
        wins = sum(1 for k in keys if res[k])
        b_wins = sum(1 for k in keys if base[k])
        gained = sum(1 for k in keys if res[k] and not base[k])
        lost = sum(1 for k in keys if base[k] and not res[k])
        delta = pct(wins - b_wins, n)
        skill = keys[0][2] if keys else "medal"
        rows.append([rune, n, _f(pct(wins, n)), _f(delta) + flags.mark(
            delta, target_for("rune_delta_pp", skill), "%s · %s" % (title, rune)),
            gained, lost])
    out += _table(["rún", "run", "sigur %", "munur (prósentustig)", "unnið við rún",
                   "tapað við rún"], rows)
    out.append("")
    out.append("Markgildi (meðal): hver rún %s prósentustig." % fmt_target(
        target_for("rune_delta_pp", "medal")))
    out.append("")
    return out, flags


# ══ Hliðið (litla taflan) ═════════════════════════════
def gate_checks(fresh, veteran, play_lines, godur_lines):
    """Víð mörk litlu töflunnar: (föll, viðvaranir). Föll: brot, varðhundur, föst, villur,
    debug-köll. Viðvaranir: byrjandi > 12,5% sigra (án flíka) og godur < 12,5% (allar)."""
    fails, warns = [], []
    groups = (("fresh", fresh), ("veteran", veteran), ("play --fresh", play_lines),
              ("godur allar flíkur", godur_lines))
    for name, lines in groups:
        bad = [ln for ln in lines if run_failed(ln)]
        if bad:
            st = cell_stats(lines)
            fails.append("%s: %d run féllu (föst %d, villur %d, brot %d, varðhundur %d, "
                         "debug %d)" % (name, len(bad), st["stuck"], st["errors"],
                                        st["invariants"], st["watchdog"], st["debug_calls"]))
    for name, lines in (("fresh", fresh), ("veteran", veteran)):
        beg = [ln for ln in lines if ln.get("skill") == "byrjandi"]
        p = pct(sum(1 for ln in beg if ln.get("result") == "victory"), len(beg))
        if p is not None and p > GATE_LIMITS["byrjandi_none_max_pct"]:
            warns.append("%s: byrjandi án flíka %s %% sigra (mest %s %%)" % (
                name, _f(p), _f(GATE_LIMITS["byrjandi_none_max_pct"])))
    if godur_lines:
        p = pct(sum(1 for ln in godur_lines if ln.get("result") == "victory"), len(godur_lines))
        if p is not None and p < GATE_LIMITS["godur_all_min_pct"]:
            warns.append("godur með öllum flíkum: %s %% sigra (minnst %s %%)" % (
                _f(p), _f(GATE_LIMITS["godur_all_min_pct"])))
    return fails, warns


def _run_play_subprocess(args, out, timeout=1800):
    """`main.py --play ...` í undirferli (eins og hliðið keyrir það); (skilakóði, línur)."""
    env = dict(os.environ, PYGAME_HIDE_SUPPORT_PROMPT="1")
    cmd = [sys.executable, str(ROOT / "main.py")] + list(args) + ["--play-out", str(out)]
    try:
        proc = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout)
        code = proc.returncode
    except subprocess.TimeoutExpired:
        code = 124
    lines = read_jsonl(out) if os.path.isfile(out) else []
    return code, lines


def gate(wave=GATE_WAVE, jobs=None, seeds=GATE_SEEDS, seed_base=GATE_SEED_BASE,
         godur_file=None, godur=True, campaign_runs=GATE_CAMPAIGN_RUNS):
    """Litla taflan: skrifar build/balance/v3/b<wave>.md (og JSONL hvers hluta); skilakóði."""
    from solhvorf.config import WEAPONS
    t0 = time.perf_counter()
    weapons = list(WEAPONS)
    name = "b%d" % int(wave)
    p_fresh = out_path(name + "_fresh.jsonl")
    p_vet = out_path(name + "_veteran.jsonl")
    p_play = out_path(name + "_play.jsonl")
    p_godur = out_path(name + "_godur.jsonl")
    p_camp = out_path(name + "_campaign.jsonl")
    fresh = run_batch(plan(SKILLS, weapons, seeds, seed_base, gating=True), jobs, p_fresh,
                      "gate fresh")
    veteran = run_batch(plan(SKILLS, weapons, seeds, seed_base, veteran=True), jobs, p_vet,
                        "gate veteran")
    play_code, play_lines = _run_play_subprocess(GATE_PLAY_ARGS, p_play)
    if godur_file:
        godur_lines = [ln for ln in read_jsonl(godur_file)]
    elif godur:
        godur_lines = run_batch(plan(("godur",), weapons, seeds, GATE_GODUR_SEED_BASE,
                                     garments="all", audio=True), jobs, p_godur,
                                "gate godur")
    else:
        godur_lines = []
    camp = []
    if campaign_runs:
        camp = campaigns_parallel(list(SKILLS), campaign_runs, CAMPAIGN_SEED_BASE, True, 1,
                                  jobs, p_camp)
    for batch, lines in (("litla taflan", fresh), ("litla taflan", veteran),
                         ("main.py " + " ".join(GATE_PLAY_ARGS), play_lines),
                         ("--play-keyrsla hliðsins (V17)", godur_lines)):
        for ln in lines:
            ln["batch"] = batch
    fails, warns = gate_checks(fresh, veteran, play_lines, godur_lines)
    if play_code not in (0, 1):
        fails.append("main.py %s skilaði %d" % (" ".join(GATE_PLAY_ARGS), play_code))
    camp_failed = sum(1 for r in camp if r["failed"])
    if camp_failed:
        fails.append("campaign: %d run féllu" % camp_failed)
    head = ["## Hliðið (bylgja %d)" % int(wave), "",
            "- fresh: %d run · veteran: %d run · `main.py %s`: %d run (skilakóði %d) · godur "
            "með öllum flíkum: %d run · campaign --fresh --skill all: %d run" % (
                len(fresh), len(veteran), " ".join(GATE_PLAY_ARGS), len(play_lines),
                play_code, len(godur_lines), len(camp)),
            "- Föll hliðsins (brot, varðhundur, föst, villur, debug): %s" % (
                "; ".join(fails) if fails else "0"),
            "- Viðvaranir (víð mörk; ekki fall, skráð í PROGRESS.md): %s" % (
                "; ".join(warns) if warns else "engin"),
            "- Veggtími: %.0f s" % (time.perf_counter() - t0), ""]
    camp_md = []
    flags_extra = Flags()
    if camp:
        camp_md, flags_extra = campaign_md(campaign_summary(camp), title=(
            "Herferð --fresh --skill all (%d run)" % campaign_runs))
    text, flags = report(list(fresh) + list(veteran) + list(play_lines) + list(godur_lines),
                         title="Litla taflan · bylgja %d" % int(wave),
                         sources=[p.name for p in (p_fresh, p_vet, p_play, p_godur)],
                         extra=head + camp_md)
    if flags_extra.items:
        text += "\n" + "\n".join("- " + i for i in flags_extra.items) + "\n"
    md = out_path(name + ".md")
    md.write_text(text, encoding="utf-8")
    print("\n".join(head))
    print("Tafla: %s · utan marka: %d" % (md, len(flags.items) + len(flags_extra.items)))
    return 1 if fails else 0


# ══ Sweep (V47) ═══════════════════════════════════
SWEEP_SEEDS = 60
SWEEP_SEED_BASE = 7000
SWEEP_BOOT = 200                # bootstrap-úrtök fyrir hópmælikvarða (pöruð)
SWEEP_BOOT_SEED = 47
PROPOSE_FILE = "tillogur_v47.md"
PROPOSE_MIN_SKILLS = 2          # regla F6: minnst tvö færnistig
S7_LABEL = "aðeins mæling (S7)"
CURRENT = "núverandi"
UNCHANGED = "óbreytt"
TOO_FEW = "óbreytt (of fá run)"
# Töflur atburða, funda og herbergja (V32, V39) og Krossgatna (V24): silfur og lýsi á run
EVENT_TABLES = ("EVENTS", "EVENTS_P21", "ROOM_TEMPLATES", "ROOM_VARIANTS", "CROSSROADS")
# t-gildi (tvíhliða 95%) eftir frígráðum; stærri frígráður: 1,96
_T95 = ((1, 12.706), (2, 4.303), (3, 3.182), (4, 2.776), (5, 2.571), (6, 2.447),
        (7, 2.365), (8, 2.306), (9, 2.262), (10, 2.228), (12, 2.179), (15, 2.131),
        (20, 2.086), (25, 2.060), (30, 2.042), (40, 2.021), (60, 2.000), (120, 1.980))

# (lykill, heiti, gerð, markgildislykill): gerð "run" = gildi á run (t-bil á mun para),
# "group" = hópgildi (bootstrap á pörum). "win" = win_none eða win_all eftir flíkum.
SWEEP_METRICS = (
    ("win_pct", "Sigurhlutfall (%)", "run", "win"),
    ("natttroll_pct", "Fellir Nátttröllið (% runa)", "run", "natttroll_pct"),
    ("oil_stairs1", "Lýsi við stigann á 1. hæð", "run", "oil_stairs1"),
    ("oil_zero_pct", "Lýsið í 0 minnst einu sinni (% runa)", "run", "oil_zero_pct"),
    ("fight_hp1", "Líf töpuð í bardagaherbergi, 1. hæð", "run", "fight_hp1"),
    ("fight_hp2", "Líf töpuð í bardagaherbergi, 2. hæð", "run", "fight_hp2"),
    ("fight_hp3", "Líf töpuð í bardagaherbergi, 3. hæð", "run", "fight_hp3"),
    ("fight_t1", "Bardagaherbergi, 1. hæð (s)", "run", "fight_t1"),
    ("fight_t2", "Bardagaherbergi, 2. hæð (s)", "run", "fight_t2"),
    ("fight_t3", "Bardagaherbergi, 3. hæð (s)", "run", "fight_t3"),
    ("boss_t1", "Boss 1. hæðar með innkomu (s, felldur)", "run", "boss_t1"),
    ("boss_t2", "Boss 2. hæðar með innkomu (s, felldur)", "run", "boss_t2"),
    ("boss_t3", "Boss 3. hæðar með innkomu (s, felldur)", "run", "boss_t3"),
    ("boss_fell1", "Fellir Boss 1. hæðar (% runa)", "run", None),
    ("boss_fell2", "Fellir Boss 2. hæðar (% runa)", "run", None),
    ("boss_fell3", "Fellir Boss 3. hæðar (% runa)", "run", None),
    ("win_time_min", "Sigur-run (mínútur)", "run", "win_time_min"),
    ("death_cause_max_pct", "Algengasta dauðaorsök (% dauðsfalla)", "group",
     "death_cause_max_pct"),
    ("elite_hp_ratio1", "Líf í Elite-herbergi / bardagaherbergi, 1. hæð", "group",
     "elite_hp_ratio"),
    ("elite_hp_ratio2", "Líf í Elite-herbergi / bardagaherbergi, 2. hæð", "group",
     "elite_hp_ratio"),
    ("elite_hp_ratio3", "Líf í Elite-herbergi / bardagaherbergi, 3. hæð", "group",
     "elite_hp_ratio"),
    ("weapon_dev_pp", "Mesta frávik vopns frá meðalsigri (prósentustig)", "group",
     "weapon_dev_pp"),
    ("silver_end", "Silfur lagt inn við lok", "run", None),
    ("hp_total", "Líf töpuð á run", "run", None),
    ("time_min", "Lengd runs (mínútur)", "run", None),
)
SWEEP_MEDIAN = ("oil_stairs1",)     # miðgildi eins og V27; annað meðaltal


def t95(df):
    """t-gildi 95% fyrir df frígráður (næsta lægri lína töflunnar; yfir 120: 1,96)."""
    if df < 1:
        return None
    if df > _T95[-1][0]:
        return 1.96
    out = _T95[0][1]
    for d, t in _T95:
        if d <= df:
            out = t
    return out


def paired_ci(diffs):
    """(meðaltal, lægra, hærra, n) 95% t-bils á mun para; bil None ef n < 2."""
    d = [float(x) for x in diffs if x is not None]
    n = len(d)
    if not n:
        return None, None, None, 0
    m = sum(d) / n
    if n < 2:
        return m, None, None, n
    var = sum((x - m) ** 2 for x in d) / (n - 1)
    half = t95(n - 1) * math.sqrt(var / n)
    return m, m - half, m + half, n


def excludes_zero(lo, hi):
    return lo is not None and hi is not None and (lo > 0 or hi < 0)


def run_summary(line):
    """Gildi eins runs fyrir sweep: {mælikvarði: gildi eða None} og hjálpargögn hópa."""
    m = metrics_of(line)
    res = line.get("result")
    out = {"_weapon": line.get("weapon"), "_skill": line.get("skill"),
           "_failed": run_failed(line)}
    out["win_pct"] = 100.0 if res == "victory" else 0.0
    if int(line.get("biome_start", 1) or 1) == 1:
        rec = (m.get("bosses") or {}).get("natttroll") or (line.get("bosses") or {}).get(
            "natttroll") or {}
        out["natttroll_pct"] = 100.0 if rec.get("defeated") else 0.0
    else:
        out["natttroll_pct"] = None
    floors = m.get("floors") or {}
    out["oil_stairs1"] = (floors.get("1") or {}).get("oil_stairs")
    oil = m.get("oil") or {}
    out["oil_zero_pct"] = (100.0 if oil.get("zero_n", 0) >= 1 else 0.0) if m else None
    fights = m.get("fights") or ()
    bosses = m.get("bosses") or {}
    out["_elite"], out["_combat"] = {}, {}
    for b in FLOORS:
        combat = [f for f in fights if f.get("b") == b and f.get("type", "combat") == "combat"]
        out["fight_hp%d" % b] = mean(f.get("hp", 0) for f in combat) if combat else None
        done = [f.get("t") for f in combat if f.get("done")]
        out["fight_t%d" % b] = mean(done) if done else None
        elite = [f for f in fights if f.get("b") == b and f.get("type") == "elite"]
        out["_elite"][b] = (sum(float(f.get("hp", 0) or 0) for f in elite), len(elite))
        out["_combat"][b] = (sum(float(f.get("hp", 0) or 0) for f in combat), len(combat))
        recs = [r for r in bosses.values() if int(r.get("b") or 0) == b]
        fell = [r for r in recs if r.get("defeated")]
        out["boss_t%d" % b] = fell[0].get("t") if fell else None
        out["boss_fell%d" % b] = 100.0 if fell else 0.0
    t = metrics_of(line).get("time_s") or line.get("time_s") or 0
    out["win_time_min"] = float(t) / 60.0 if res == "victory" else None
    out["time_min"] = float(line.get("time_s") or 0) / 60.0
    out["silver_end"] = m.get("silver_end")
    out["hp_total"] = (m.get("hp") or {}).get("total") if m else None
    src = {}
    for b, srcs in ((m.get("hp") or {}).get("floor_source") or {}).items():
        try:
            src[int(b)] = {k: int(v) for k, v in srcs.items()}
        except (TypeError, ValueError):
            continue
    out["_src"] = src
    cause = None
    if res == "death":
        d = m.get("death") or {}
        cause = (d.get("source") or line.get("killed_by") or "?") + (
            ":" + d["pattern"] if d.get("pattern") else "")
    out["_cause"] = cause
    return out


def group_value(key, runs, extra=None):
    """Hópgildi mælikvarðans `key` yfir run (listi af run_summary)."""
    if key == "death_cause_max_pct":
        causes = Counter(r["_cause"] for r in runs if r["_cause"])
        total = sum(causes.values())
        return pct(causes.most_common(1)[0][1], total) if total else None
    if key.startswith("elite_hp_ratio"):
        b = int(key[-1])
        es = sum(r["_elite"].get(b, (0, 0))[0] for r in runs)
        en = sum(r["_elite"].get(b, (0, 0))[1] for r in runs)
        cs = sum(r["_combat"].get(b, (0, 0))[0] for r in runs)
        cn = sum(r["_combat"].get(b, (0, 0))[1] for r in runs)
        if not en or not cn or not cs:
            return None
        return (es / en) / (cs / cn)
    if key == "weapon_dev_pp":
        by = {}
        for r in runs:
            by.setdefault(r["_weapon"], []).append(r["win_pct"])
        if len(by) < 2:
            return None
        rates = [sum(v) / len(v) for v in by.values()]
        avg = sum(rates) / len(rates)
        return max(abs(x - avg) for x in rates)
    if key.startswith("pool_share:"):
        _p, enemy, floor = key.split(":")
        floor = int(floor)
        total = sum(sum(r["_src"].get(floor, {}).values()) for r in runs)
        got = sum(r["_src"].get(floor, {}).get(enemy, 0) for r in runs)
        return pct(got, total) if total else None
    if key == "silver_change_pct" or key == "oil_change_pct":
        base = (extra or {}).get(key)
        field = "silver_end" if key == "silver_change_pct" else "oil_stairs1"
        v = mean(r[field] for r in runs)
        if v is None or not base:
            return None
        return 100.0 * (v - base) / base
    vals = [r.get(key) for r in runs]
    if key in SWEEP_MEDIAN:
        return median(vals)
    return mean(vals)


def sweep_target(key, tkey, skill, garments, skammdegi=0):
    if tkey == "win":
        if skammdegi in (6, 13):
            return target_for("skammdegi%d_win_pct" % skammdegi, skill)
        return target_for("win_all" if garments == "all" else "win_none", skill)
    return target_for(tkey, skill) if tkey else None


def sweep_values(path, values, current):
    """[(merki, gildi eða None)]: núverandi gildi fyrst (engin yfirskrift), svo hin í
    röðinni sem gefin var; gildi jafnt núverandi notar núverandi run."""
    out = [(CURRENT, None)]
    for v in values:
        if v == current or any(v == x for _l, x in out[1:]):
            continue
        out.append((v, v))
    return out


def sweep_plan(sets, current, skills, weapons, seeds, seed_base, garments="none",
               skammdegi=None, boss=None, boss_floor=None, max_minutes=DEFAULT_MAX_MINUTES):
    """kwargs `run_one` allra runa sweep: núverandi gildi einu sinni, svo hvert gildi hverrar
    slóðar (ein slóð í senn), alltaf --veteran og SÖMU (seed, vopn, færnistig) fyrir öll
    gildi. sets: [(slóð, [gildi])]; current: {slóð: núverandi gildi}."""
    common = dict(garments=garments, veteran=True, max_minutes=max_minutes,
                  skammdegi=skammdegi, boss=boss, boss_floor=boss_floor)
    payload = plan(skills, weapons, seeds, seed_base, **common)
    for path, values in sets:
        for _label, v in sweep_values(path, values, current.get(path))[1:]:
            payload += plan(skills, weapons, seeds, seed_base, overrides={path: v}, **common)
    return payload


def _line_key(line):
    return (line.get("seed"), line.get("weapon"), line.get("skill"))


def _line_override(line):
    ov = line.get("overrides") or {}
    if len(ov) == 1:
        return next(iter(ov.items()))
    return None, None


def _ci_text(mid, lo, hi, nd):
    if mid is None:
        return NA
    sign = "+" if mid >= 0 else ""
    if lo is None:
        return "Δ %s%s [of fá run]" % (sign, _f(mid, nd))
    return "Δ %s%s [%s; %s]" % (sign, _f(mid, nd), _f(lo, nd), _f(hi, nd))


def _bootstrap(key, pairs, extra_v=None, extra_b=None, n=SWEEP_BOOT):
    """(meðalmunur, lægra, hærra) hópmælikvarða með bootstrap á pörum."""
    import random as _random
    if len(pairs) < 2:
        return None, None, None
    rng = _random.Random(SWEEP_BOOT_SEED)
    diffs = []
    k = len(pairs)
    for _ in range(n):
        idx = [rng.randrange(k) for _ in range(k)]
        gv = group_value(key, [pairs[i][0] for i in idx], extra_v)
        gb = group_value(key, [pairs[i][1] for i in idx], extra_b)
        if gv is not None and gb is not None:
            diffs.append(gv - gb)
    if len(diffs) < n // 2:
        return None, None, None
    diffs.sort()
    return (sum(diffs) / len(diffs), diffs[int(0.025 * (len(diffs) - 1))],
            diffs[int(round(0.975 * (len(diffs) - 1)))])


def path_metrics(path):
    """Mælikvarðar sweep fyrir slóðina: allir í SWEEP_METRICS, auk hlutar veru í töpuðu lífi
    hæðar hennar (ENEMIES.<vera>…, WAVES.pools.<hæð>.<vera>) og breytingar á silfri og lýsi
    (atburðir, fundir, herbergi og Krossgötur)."""
    from solhvorf.config import ENEMIES, WAVES
    rows = list(SWEEP_METRICS)
    parts = path.split(".")
    enemy = floor = None
    if parts[0] == "ENEMIES" and len(parts) > 1 and parts[1] in ENEMIES:
        enemy = parts[1]
        for f, pool in (WAVES.get("pools") or {}).items():
            if enemy in pool:
                floor = f
    elif parts[:2] == ["WAVES", "pools"] and len(parts) >= 4:
        enemy, floor = parts[3], int(parts[2])
    if enemy and floor:
        rows.append(("pool_share:%s:%d" % (enemy, floor),
                     "Hlutur %s í töpuðu lífi %d. hæðar (%%)" % (enemy, floor), "group",
                     "pool_share_pct"))
    if parts[0] in EVENT_TABLES:
        rows.append(("silver_change_pct", "Silfur á run: breyting frá núverandi (%)", "group",
                     "silver_delta_pct"))
        rows.append(("oil_change_pct", "Lýsi við stigann 1: breyting frá núverandi (%)",
                     "group", "oil_delta_pct"))
    return rows


def sweep_analyse(lines, sets, current, origins, garments="none", skammdegi=0):
    """{slóð: {"origin", "current", "values": [{"label", "value", "n", "skills": {færnistig:
    {mælikvarði: {"v", "d", "lo", "hi", "n", "target", "in"}}}}]}} úr línum sweep."""
    base_runs = {}
    by_value = {}
    for ln in lines:
        path, value = _line_override(ln)
        if not (ln.get("overrides") or {}):
            base_runs[_line_key(ln)] = run_summary(ln)
        elif path is not None:
            by_value.setdefault((path, json.dumps(value)), {})[_line_key(ln)] = run_summary(ln)
    skills = [s for s in SKILLS if any(k[2] == s for k in base_runs)] + sorted(
        {k[2] for k in base_runs} - set(SKILLS))
    out = {}
    for path, values in sets:
        rows = path_metrics(path)
        entry = {"origin": origins.get(path), "current": current.get(path), "values": [],
                 "rows": [(k, name, tkey) for k, name, _kind, tkey in rows]}
        for label, value in sweep_values(path, values, current.get(path)):
            runs = base_runs if value is None else by_value.get((path, json.dumps(value)), {})
            col = {"label": label, "value": value, "n": len(runs), "skills": {},
                   "failed": sum(1 for r in runs.values() if r["_failed"])}
            for s in skills:
                keys = [k for k in runs if k[2] == s]
                pairs = [(runs[k], base_runs[k]) for k in keys if k in base_runs]
                cur = [runs[k] for k in keys]
                base_all = [base_runs[k] for k in base_runs if k[2] == s]
                extra_b = {"silver_change_pct": mean(r["silver_end"] for r in base_all),
                           "oil_change_pct": mean(r["oil_stairs1"] for r in base_all)}
                cells = {}
                for key, _name, kind, tkey in rows:
                    v = group_value(key, cur, extra_b) if (kind == "group") else (
                        group_value(key, cur))
                    if value is None:
                        d = lo = hi = None
                        n = len(cur)
                    elif kind == "run":
                        d, lo, hi, n = paired_ci([(a.get(key) - b.get(key))
                                                  if a.get(key) is not None
                                                  and b.get(key) is not None else None
                                                  for a, b in pairs])
                    else:
                        d, lo, hi = _bootstrap(key, pairs, extra_b, extra_b)
                        n = len(pairs)
                    target = sweep_target(key, tkey, s, garments, skammdegi)
                    cells[key] = {"v": v, "d": d, "lo": lo, "hi": hi, "n": n,
                                  "target": target, "in": in_target(v, target)}
                col["skills"][s] = cells
            entry["values"].append(col)
        out[path] = entry
    return out


def propose(entry, min_skills=PROPOSE_MIN_SKILLS):
    """Tillaga fyrir eina slóð: (gildi eða None, texti). Regla (F6 og verklýsing V47): gildið
    sem færir flesta mælikvarða INN í markgildi hjá minnst `min_skills` færnistigum, þar sem
    paraða bilið útilokar núll, án þess að færa nokkurn annan út (punktmat). Slóð úr v2:
    aldrei tillaga (S7)."""
    if entry.get("origin") == "v2":
        return None, S7_LABEL
    cols = entry["values"]
    if not cols:
        return None, UNCHANGED
    base = cols[0]
    if len(base["skills"]) < min_skills:
        return None, "%s (F6: tillaga þarf %d færnistig; keyrðu --skill all)" % (
            UNCHANGED, min_skills)
    best = None
    too_few = False
    for col in cols[1:]:
        moved_in = {}
        moved_out = []
        for s, cells in col["skills"].items():
            bcells = base["skills"].get(s, {})
            for key, c in cells.items():
                b = bcells.get(key) or {}
                if c["target"] is None or c["in"] is None or b.get("in") is None:
                    continue
                if b["in"] and not c["in"]:
                    moved_out.append("%s/%s" % (key, s))
                elif not b["in"] and c["in"]:
                    if excludes_zero(c["lo"], c["hi"]):
                        moved_in.setdefault(s, []).append(key)
                    else:
                        too_few = True
        if moved_out:
            continue
        if len(moved_in) < min_skills:
            if moved_in:
                too_few = True
            continue
        score = sum(len(v) for v in moved_in.values())
        cur = entry.get("current")
        try:
            dist = abs(float(col["value"]) - float(cur))
        except (TypeError, ValueError):
            dist = 0.0
        cand = (score, -dist, col, moved_in)
        if best is None or cand[:2] > best[:2]:
            best = cand
    if best is None:
        return None, TOO_FEW if too_few else UNCHANGED
    _score, _d, col, moved_in = best
    parts = []
    for s, keys in moved_in.items():
        for key in keys:
            b = base["skills"][s][key]["v"]
            a = col["skills"][s][key]["v"]
            parts.append("%s/%s %s → %s (markgildi %s)" % (
                key, s, _f(b), _f(a), fmt_target(col["skills"][s][key]["target"])))
    return col["value"], "; ".join(parts)


def sweep_md(analysis, title, run_count, min_skills=PROPOSE_MIN_SKILLS):
    out = ["# " + title, "",
           "Búið til %s (%d run). Alltaf `--veteran`; sömu seeds, vopn og færnistig fyrir öll "
           "gildi (pöruð hönnun). „Δ“ = pöruð breyting frá núverandi gildi með 95%% bili "
           "(run: t-bil á mun para; hópmælikvarðar: bootstrap á pörum, %d úrtök). "
           "„%s“ = utan markgilda. Tölum leiksins er aðeins breytt í "
           "`content/packs/v47_jafnvaegi.py` (S7: aldrei tala úr v2)." % (
               datetime.now().strftime("%Y-%m-%d %H:%M"), run_count, SWEEP_BOOT, OUT_MARK),
           ""]
    for path, entry in analysis.items():
        origin = entry.get("origin") or "?"
        head = "## `%s` · uppruni %s · núverandi %s" % (path, origin,
                                                        json.dumps(entry.get("current")))
        if origin == "v2":
            head += " · " + S7_LABEL
        out += [head, ""]
        value, text = propose(entry, min_skills)
        out.append("Tillaga: %s" % (("`%s` (%s)" % (json.dumps(value), text))
                                     if value is not None else text))
        out.append("")
        cols = entry["values"]
        out.append("Run á gildi: " + ", ".join("%s: %d (féllu %d)" % (
            c["label"] if c["value"] is None else json.dumps(c["value"]), c["n"], c["failed"])
            for c in cols))
        out.append("")
        skills = list(cols[0]["skills"]) if cols else []
        for s in skills:
            out.append("### %s" % s)
            out.append("")
            head_row = ["mælikvarði", "markgildi"] + [
                ("%s %s" % (CURRENT, json.dumps(entry.get("current"))) if c["value"] is None
                 else json.dumps(c["value"])) for c in cols]
            rows = []
            for key, name, _tkey in entry["rows"]:
                target = cols[0]["skills"][s][key]["target"] if cols else None
                row = [name, fmt_target(target)]
                for c in cols:
                    cell = c["skills"].get(s, {}).get(key)
                    if cell is None or cell["v"] is None:
                        row.append(NA)
                        continue
                    nd = 2 if key.startswith(("fight_hp", "elite_hp")) else 1
                    txt = _f(cell["v"], nd)
                    if cell["in"] is not None:
                        txt += " " + (OK_MARK if cell["in"] else OUT_MARK)
                    if c["value"] is not None:
                        txt += " · " + _ci_text(cell["d"], cell["lo"], cell["hi"], nd) + (
                            " (%d)" % cell["n"])
                    row.append(txt)
                rows.append(row)
            out += _table(head_row, rows) + [""]
    return "\n".join(out)


def write_proposals(analysis, path=None, min_skills=PROPOSE_MIN_SKILLS, source=""):
    """Uppfærir tillogur_v47.md: einn kafli á slóð (kafli sömu slóðar er skrifaður yfir).
    Skilar slóð skrárinnar."""
    target = Path(path) if path else out_path(PROPOSE_FILE)
    target.parent.mkdir(parents=True, exist_ok=True)
    sections = {}
    order = []
    if target.exists():
        cur = None
        for raw in target.read_text(encoding="utf-8").splitlines():
            if raw.startswith("## "):
                cur = raw[3:].strip()
                order.append(cur)
                sections[cur] = []
            elif cur is not None:
                sections[cur].append(raw)
    for p, entry in analysis.items():
        value, text = propose(entry, min_skills)
        name = "`%s`" % p
        body = ["", "- uppruni: %s · núverandi: %s · úr: %s · %s" % (
            entry.get("origin"), json.dumps(entry.get("current")), source,
            datetime.now().strftime("%Y-%m-%d %H:%M"))]
        if value is not None:
            body.append("- tillaga: %s → %s" % (json.dumps(entry.get("current")),
                                                json.dumps(value)))
            body.append("- ástæða: %s" % text)
            body.append("- lína í TUNES: `(%r, %s, %r),`" % (
                p, json.dumps(value), "%s; %s" % (text, PROPOSE_FILE)))
        else:
            body.append("- %s" % text)
        body.append("")
        if name not in sections:
            order.append(name)
        sections[name] = body
    lines = ["# Tillögur V47 (`tools/balance.py sweep --propose`)", "",
             "Regla: gildið sem færir flesta mælikvarða inn í markgildi hjá minnst %d "
             "færnistigum (F6), þar sem paraða 95%% bilið útilokar núll, án þess að færa annan "
             "út; annars „%s“ eða „%s“. Slóð úr v2: „%s“. Aðallotan ákveður og skráir í "
             "PROGRESS.md; tala fer í `solhvorf/content/packs/v47_jafnvaegi.py` (TUNES)." % (
                 min_skills, UNCHANGED, TOO_FEW, S7_LABEL), ""]
    for name in order:
        if name.startswith("Tillögur"):
            continue
        lines.append("## " + name)
        lines += sections[name]
    target.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return target


def sweep(args):
    """`tools/balance.py sweep`: keyrir (eða les `--from`) og skrifar töflu og tillögur."""
    from solhvorf.config import BOSSES, WEAPONS
    from solhvorf.sim import overrides as ov
    sets = [ov.parse_set(s) for s in args.set]
    current, origins = {}, {}
    for path, values in sets:
        cur = ov.get(path)
        current[path] = cur
        origins[path] = ov.origin(path)
        for v in values:
            ov.coerce(path, cur, v)          # TypeError strax, ekki í undirferli
    skills = list(SKILLS) if args.skill == ALL else _resolve(args.skill, SKILLS)
    weapons = _resolve(args.weapons, WEAPONS)
    boss_floor = None
    if args.boss:
        spec = BOSSES.get(args.boss)
        if spec is None:
            raise SystemExit("sweep: óþekktur Boss %r" % args.boss)
        boss_floor = int(spec.get("alt_floor") or spec.get("biome") or 1)
    out = out_path(args.out, ".jsonl")
    if args.from_file:
        lines = read_jsonl(args.from_file)
    else:
        payload = sweep_plan(sets, current, skills, weapons, args.seeds, args.seed_base,
                             garments=args.garments, skammdegi=args.skammdegi,
                             boss=args.boss, boss_floor=boss_floor,
                             max_minutes=args.max_minutes)
        t0 = time.perf_counter()
        lines = run_batch(payload, args.jobs, out, "sweep")
        print("%d run í %s (%.0f s)" % (len(lines), out, time.perf_counter() - t0))
    analysis = sweep_analyse(lines, sets, current, origins, garments=args.garments,
                             skammdegi=int(args.skammdegi or 0))
    title = "Sweep %s" % ", ".join(p for p, _v in sets)
    md = out.with_suffix(".md")
    md.write_text(sweep_md(analysis, title, len(lines), args.min_skills), encoding="utf-8")
    print("Tafla: %s" % md)
    for path, entry in analysis.items():
        value, text = propose(entry, args.min_skills)
        print("%s (%s): %s" % (path, entry["origin"], text if value is None else "%s → %s (%s)"
                               % (json.dumps(entry["current"]), json.dumps(value), text)))
    if args.propose:
        p = write_proposals(analysis, min_skills=args.min_skills, source=out.name)
        print("Tillögur: %s" % p)
    return 1 if any(run_failed(ln) for ln in lines) else 0


# ══ CLI ═══════════════════════════════════════════
def _parser():
    ap = argparse.ArgumentParser(prog="tools/balance.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="vopn × færnistig × seeds, JSONL")
    r.add_argument("--skills", default=ALL)
    r.add_argument("--weapons", default=ALL)
    r.add_argument("--seeds", type=int, default=DEFAULT_SEEDS)
    r.add_argument("--seed-base", type=int, default=DEFAULT_SEED_BASE)
    r.add_argument("--garments", default="none", choices=("none", "all", "both"))
    r.add_argument("--rune", action="append", default=None, metavar="ID")
    g = r.add_mutually_exclusive_group()
    g.add_argument("--fresh", action="store_true")
    g.add_argument("--veteran", action="store_true")
    r.add_argument("--jobs", type=int, default=None)
    r.add_argument("--max-minutes", type=float, default=DEFAULT_MAX_MINUTES)
    r.add_argument("--audio", action="store_true", help="hljóð á dummy-rekli (hægara)")
    r.add_argument("--out", required=True)
    r.add_argument("--md", default=None, help="skrifar líka report í þessa skrá")
    r.add_argument("--skammdegi", type=int, default=None, metavar="N",       # ── V47 ──
                   help="Skammdegi-stig runanna")
    p = sub.add_parser("report", help="markdown-tafla úr JSONL-skrám")
    p.add_argument("files", nargs="+")
    p.add_argument("--out", required=True)
    p.add_argument("--title", default="Jafnvægi")
    c = sub.add_parser("campaign", help="run í röð á sömu vistun; kaup og ný atriði")
    c.add_argument("--skill", default="medal")
    c.add_argument("--runs", type=int, default=CAMPAIGN_RUNS)
    c.add_argument("--seed-base", type=int, default=CAMPAIGN_SEED_BASE)
    c.add_argument("--fresh", action="store_true")
    c.add_argument("--campaigns", type=int, default=1)
    c.add_argument("--jobs", type=int, default=None)
    c.add_argument("--max-minutes", type=float, default=DEFAULT_MAX_MINUTES)
    c.add_argument("--out", default="campaign.jsonl")
    u = sub.add_parser("runes", help="hver rún þvinguð á móti engri (sömu seeds)")
    u.add_argument("--skill", default="medal")
    u.add_argument("--weapons", default="atgeir")
    u.add_argument("--seeds", type=int, default=DEFAULT_SEEDS)
    u.add_argument("--seed-base", type=int, default=RUNES_SEED_BASE)
    u.add_argument("--runes", default=ALL)
    u.add_argument("--jobs", type=int, default=None)
    u.add_argument("--max-minutes", type=float, default=DEFAULT_MAX_MINUTES)
    u.add_argument("--out", default="runes.jsonl")
    t = sub.add_parser("gate", help="litla taflan í hliði bylgju (skilakóði)")
    t.add_argument("--wave", type=int, default=GATE_WAVE)
    t.add_argument("--jobs", type=int, default=None)
    t.add_argument("--seeds", type=int, default=GATE_SEEDS)
    t.add_argument("--seed-base", type=int, default=GATE_SEED_BASE)
    t.add_argument("--godur", default=None, metavar="SKRÁ",
                   help="línur --play-keyrslu hliðsins (godur, allar flíkur)")
    t.add_argument("--no-godur", action="store_true")
    t.add_argument("--campaign-runs", type=int, default=GATE_CAMPAIGN_RUNS)
    w = sub.add_parser("sweep", help="V47: gildi slóðar á sömu seeds (pöruð hönnun), "
                                     "--veteran")
    w.add_argument("--set", action="append", required=True, metavar="SLÓÐ=v1,v2,...")
    w.add_argument("--skill", default="medal")
    w.add_argument("--weapons", default=ALL)
    w.add_argument("--seeds", type=int, default=SWEEP_SEEDS)
    w.add_argument("--seed-base", type=int, default=SWEEP_SEED_BASE)
    w.add_argument("--garments", default="none", choices=("none", "all"))
    w.add_argument("--skammdegi", type=int, default=None, metavar="N")
    w.add_argument("--boss", default=None, metavar="ID",
                   help="þvingaður Boss á sinni hæð (varaboss, V34)")
    w.add_argument("--jobs", type=int, default=None)
    w.add_argument("--max-minutes", type=float, default=DEFAULT_MAX_MINUTES)
    w.add_argument("--propose", action="store_true",
                   help="skrifar build/balance/v3/tillogur_v47.md")
    w.add_argument("--min-skills", type=int, default=PROPOSE_MIN_SKILLS,
                   help="færnistig sem tillaga þarf (F6: 2)")
    w.add_argument("--from", dest="from_file", default=None, metavar="SKRÁ",
                   help="les línur eldri keyrslu í stað þess að keyra")
    w.add_argument("--out", required=True)
    return ap


def main(argv=None):
    for name in ("stdout", "stderr"):           # íslenskir stafir og ✓ á hvaða kóðasíðu sem er
        stream = getattr(sys, name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(errors="replace")
            except (OSError, ValueError):
                pass
    args = _parser().parse_args(argv)
    _boot_game_modules()
    from solhvorf.config import RUNES, WEAPONS
    if args.cmd == "run":
        skills = _resolve(args.skills, SKILLS)
        weapons = _resolve(args.weapons, WEAPONS)
        garments = ("none", "all") if args.garments == "both" else (args.garments,)
        payload = []
        for gar in garments:
            payload += plan(skills, weapons, args.seeds, args.seed_base, garments=gar,
                            runes=args.rune or (), gating=True if args.fresh else None,
                            veteran=args.veteran, max_minutes=args.max_minutes,
                            audio=args.audio, skammdegi=args.skammdegi)
        out = out_path(args.out, ".jsonl")
        lines = run_batch(payload, args.jobs, out, "run")
        print("%d run í %s" % (len(lines), out))
        if args.md:
            text, flags = report(lines, sources=[out.name])
            md = out_path(args.md, ".md")
            md.write_text(text, encoding="utf-8")
            print("Tafla: %s · utan marka: %d" % (md, len(flags.items)))
        return 1 if any(run_failed(ln) for ln in lines) else 0
    if args.cmd == "report":
        lines = []
        for f in args.files:
            lines += read_jsonl(f)
        text, flags = report(lines, title=args.title, sources=[Path(f).name for f in args.files])
        md = out_path(args.out, ".md")
        md.write_text(text, encoding="utf-8")
        print("Tafla: %s · %d run · utan marka: %d" % (md, len(lines), len(flags.items)))
        return 0
    if args.cmd == "campaign":
        skills = list(SKILLS) if args.skill == ALL else _resolve(args.skill, SKILLS)
        out = out_path(args.out, ".jsonl")
        records = campaigns_parallel(skills, args.runs, args.seed_base, args.fresh,
                                     args.campaigns, args.jobs, out, args.max_minutes)
        summary = campaign_summary(records)
        text, flags = campaign_md(summary, title="Herferð%s --skill %s (%d run)" % (
            " --fresh" if args.fresh else "", args.skill, args.runs))
        md = out.with_suffix(".md")
        md.write_text("\n".join(text) + "\n" + "\n".join("- " + i for i in flags.items) + "\n",
                      encoding="utf-8")
        print("\n".join(text))
        return 1 if any(r["failed"] for r in records) else 0
    if args.cmd == "runes":
        skills = _resolve(args.skill, SKILLS)
        weapons = _resolve(args.weapons, WEAPONS)
        runes = list(RUNES) if args.runes == ALL else _resolve(args.runes, RUNES)
        payload = plan(skills, weapons, args.seeds, args.seed_base,
                       max_minutes=args.max_minutes)
        for r in runes:
            payload += plan(skills, weapons, args.seeds, args.seed_base, runes=(r,),
                            max_minutes=args.max_minutes)
        out = out_path(args.out, ".jsonl")
        lines = run_batch(payload, args.jobs, out, "runes")
        text, flags = runes_md(lines)
        md = out.with_suffix(".md")
        md.write_text("\n".join(text) + "\n", encoding="utf-8")
        print("\n".join(text))
        return 1 if any(run_failed(ln) for ln in lines) else 0
    if args.cmd == "sweep":                     # ── V47 ──
        return sweep(args)
    if args.cmd == "gate":
        return gate(args.wave, args.jobs, args.seeds, args.seed_base, args.godur,
                    not args.no_godur, args.campaign_runs)
    return 2


if __name__ == "__main__":
    sys.exit(main())
