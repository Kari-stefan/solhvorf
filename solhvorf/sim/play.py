"""Rofinn `--play` (v3 · V17): heiðarlegi botinn spilar N run, hvert í eigin ferli.

    python main.py --play [N] [--runs-per-weapon K] [--skill byrjandi|medal|godur|all]
                   [--weapon <id>|all] [--seed-base 1000] [--biome 1] [--garments none|all]
                   [--veteran] [--fresh] [--jobs J] [--min-wins K] [--play-report]
                   [--play-out SKRÁ] [--no-audio]

V49: `--practice SPEC` (sama SPEC og `python -m solhvorf --practice SPEC`, `solhvorf/practice.py`):
hvert run er æfingin (`Sim(..., practice=SPEC)`); `weapon=` í SPEC ræður vopninu (í stað
`--weapon`). Ógilt SPEC: skilaboð á stderr og skilakóði 2, ekkert run.

V27: `--fresh` (sama merking og `--smoke --fresh`): hlið á efni á (`Sim(gating=True)`) og ný
vistun í minni, eins og nýr leikmaður sér leikinn. `--veteran` fer áfram í `Sim` og
`tools/balance.py`. Hver JSON-lína fær mælingar runsins (`line["metrics"]`,
`solhvorf/core/metrics.py`). `run_job(kwargs)` keyrir eitt run í eigin ferli fyrir
`tools/balance.py` (sömu dummy-reklar).

Allir `--play`-rofar búa hér (main.py fær eina línu), svo V27, V47 og V49 þurfi ekki
main.py. Run k: vopn `W[k % nW]`, færnistig `S[(k // nW) % nS]`, seed
`seed_base + k // (nW · nS)` (sömu seeds á hvert vopn). `--runs-per-weapon K`: N = K × nW × nS
(ræður ef N er líka gefið). Hvert run í eigin ferli (`ProcessPoolExecutor(
max_tasks_per_child=1)`; SDL_VIDEODRIVER og SDL_AUDIODRIVER = dummy áður en pygame er flutt
inn). Ein JSON-lína á run (`harness.Sim.line`), í röð k, á stdout og í `--play-out`.

Skilakóði 1 ef run fékk invariant-brot, `watchdog`, `stuck`, `error`, `debug_calls > 0` eða
vopn færri sigra en `--min-wins`; annars 0. Textar í `strings.CLI` (`content/packs/v17_sim.py`).
"""

import argparse
import json
import os
import sys

DEFAULT_SEED_BASE = 1000
DEFAULT_SKILL = "godur"
ALL = "all"
FAIL_RESULTS = ("stuck", "error")
BOSS_ORDER = ("natttroll", "jolakottur", "gryla")
DEFAULT_MAX_MINUTES = 40
DEFAULT_JOBS = 2                # V27: samhliða ferli ef --jobs er ekki gefið (lágt álag)


def _dummy_drivers():
    """Á undan innflutningi pygame (líka í hverju ferli): enginn gluggi, ekkert hljóðkort,
    og kveðja pygame ekki prentuð einu sinni á ferli."""
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")


def _cli():
    from .. import content
    content.ensure_loaded()
    from ..strings import CLI
    return CLI


def parse_args(argv):
    C = _cli()
    from ..config import WEAPONS
    from .bot import SKILL_ORDER
    ap = argparse.ArgumentParser(prog="main.py --play", description=C["play"])
    ap.add_argument("--play", nargs="?", type=int, const=None, default=None, metavar="N",
                    help=C["play"])
    ap.add_argument("--runs-per-weapon", type=int, default=None, metavar="K",
                    help=C["play_runs_per_weapon"])
    ap.add_argument("--skill", default=DEFAULT_SKILL, choices=list(SKILL_ORDER) + [ALL],
                    help=C["play_skill"])
    ap.add_argument("--weapon", default=ALL, choices=list(WEAPONS) + [ALL],
                    help=C["play_weapon"])
    ap.add_argument("--seed-base", type=int, default=DEFAULT_SEED_BASE, metavar="S",
                    help=C["play_seed_base"])
    ap.add_argument("--biome", type=int, default=1, choices=(1, 2, 3), help=C["play_biome"])
    ap.add_argument("--garments", default="none", choices=("none", "all"),
                    help=C["play_garments"])
    ap.add_argument("--veteran", action="store_true", help=C["play_veteran"])
    ap.add_argument("--fresh", action="store_true",                  # ── V27 ──
                    help=C.get("play_fresh") or C.get("fresh"))
    ap.add_argument("--jobs", type=int, default=None, metavar="J", help=C["play_jobs"])
    ap.add_argument("--min-wins", type=int, default=0, metavar="K", help=C["play_min_wins"])
    ap.add_argument("--play-report", action="store_true", help=C["play_report"])
    ap.add_argument("--play-out", default=None, metavar="SKRA", help=C["play_out"])
    ap.add_argument("--no-audio", action="store_true", help=C["play_no_audio"])
    ap.add_argument("--max-minutes", type=float, default=DEFAULT_MAX_MINUTES,
                    help=C["play_max_minutes"])
    ap.add_argument("--boss", default=None, metavar="ID", help=C["play_boss"])   # ── V34 ──
    ap.add_argument("--practice", default=None, metavar="SPEC",                 # ── V49 ──
                    help=C.get("play_practice"))
    return ap.parse_args([a for a in argv])


def plan_runs(n=None, runs_per_weapon=None, weapons=(), skills=(), seed_base=DEFAULT_SEED_BASE):
    """[(k, seed, vopn, færnistig)]: run k fær vopn W[k % nW], færnistig S[(k // nW) % nS] og
    seed seed_base + k // (nW · nS). runs_per_weapon=K: N = K × nW × nS."""
    W, S = list(weapons), list(skills)
    nW, nS = max(1, len(W)), max(1, len(S))
    if runs_per_weapon is not None:
        n = int(runs_per_weapon) * nW * nS
    elif n is None:
        n = nW * nS
    out = []
    for k in range(int(n)):
        out.append((k, seed_base + k // (nW * nS), W[k % nW], S[(k // nW) % nS]))
    return out


def _job(args):
    """Eitt run í eigin ferli (ProcessPoolExecutor). args: dict af rofum `run_one`
    (V27; áður tuple af átta gildum, sem er enn tekið)."""
    if not isinstance(args, dict):
        keys = ("seed", "weapon", "skill", "biome", "garments", "audio", "max_minutes",
                "veteran", "gating")
        args = dict(zip(keys, args))
    return run_job(args)


def run_job(kwargs):
    """V27: eitt run í þessu ferli með dummy-reklum (ProcessPoolExecutor í play.py og
    tools/balance.py). kwargs: rofar `harness.run_one`; með `"save"` (dict eða None) er
    `harness.run_with_save` keyrt og (lína, vistun) skilað."""
    _dummy_drivers()
    import pygame                           # noqa: F401  (á eftir dummy-reklunum)
    from .harness import run_one, run_with_save
    kwargs = dict(kwargs)
    if "save" in kwargs:
        return run_with_save(**kwargs)
    return run_one(**kwargs)


def error_line(kwargs, exc):
    """Lína fyrir run þar sem ferlið dó (sama snið og play.main)."""
    return {"format": 1, "seed": kwargs.get("seed"), "weapon": kwargs.get("weapon"),
            "skill": kwargs.get("skill"), "garments": kwargs.get("garments", "none"),
            "veteran": bool(kwargs.get("veteran", False)),
            "gating": bool(kwargs.get("gating")), "runes": list(kwargs.get("runes") or ()),
            "result": "error", "error": repr(exc), "bosses": {}, "sounds": {},
            "time_s": 0.0, "wall_s": 0.0, "invariants": 0, "watchdog": 0, "debug_calls": 0}


def run_failed(line, min_wins_ok=True):
    """Telst runið fall hliðsins (brot, varðhundur, festa, villa, debug-köll)?"""
    return (line.get("invariants", 0) > 0 or line.get("watchdog", 0) > 0
            or line.get("result") in FAIL_RESULTS or line.get("debug_calls", 0) > 0)


def exit_code(lines, min_wins=0, weapons=None):
    """1 ef eitthvert run féll (run_failed) eða vopn hefur færri sigra en min_wins."""
    if any(run_failed(ln) for ln in lines):
        return 1
    if min_wins > 0:
        weapons = list(weapons) if weapons is not None else sorted({ln["weapon"] for ln in lines})
        for w in weapons:
            wins = sum(1 for ln in lines if ln["weapon"] == w and ln["result"] == "victory")
            if wins < min_wins:
                return 1
    return 0


def report_lines(lines, weapons, skills):
    """Ein lína á (vopn, færnistig), svo hljóð, dauðaorsakir og vandamál."""
    C = _cli()
    out = []
    for w in weapons:
        for s in skills:
            group = [ln for ln in lines if ln["weapon"] == w and ln["skill"] == s]
            if not group:
                continue
            fell = []
            phase3 = []
            for b in BOSS_ORDER:
                fell.append(str(sum(1 for ln in group
                                    if ln["bosses"].get(b, {}).get("defeated"))))
                phase3.append(str(sum(1 for ln in group
                                      if ln["bosses"].get(b, {}).get("phase_max", 0) >= 3)))
            mean_s = sum(ln["time_s"] for ln in group) / len(group)
            wall = sum(ln["wall_s"] for ln in group) / len(group)
            out.append(C["play_line"].format(
                weapon=w, skill=s, n=len(group),
                wins=sum(1 for ln in group if ln["result"] == "victory"),
                deaths=sum(1 for ln in group if ln["result"] == "death"),
                stuck=sum(1 for ln in group if ln["result"] == "stuck"),
                fell="/".join(fell), phase3="/".join(phase3), time=mean_s, wall=wall))
    snd = {k: sum(ln["sounds"].get(k, 0) for ln in lines) for k in ("snuff", "petrify",
                                                                   "boss_phase", "crit")}
    out.append(C["play_sounds"].format(**snd))
    causes = {}
    for ln in lines:
        if ln["result"] == "death":
            key = "%s@%d" % (ln.get("killed_by") or "?", ln.get("biome_reached", 0))
            causes[key] = causes.get(key, 0) + 1
    if causes:
        out.append(C["play_deaths"].format(
            causes=", ".join("%s×%d" % (k, v) for k, v in sorted(causes.items(),
                                                                key=lambda kv: -kv[1]))))
    bad = [ln for ln in lines if run_failed(ln)]
    out.append(C["play_problems"].format(
        n=len(bad), stuck=sum(1 for ln in lines if ln["result"] == "stuck"),
        errors=sum(1 for ln in lines if ln["result"] == "error"),
        invariants=sum(ln.get("invariants", 0) for ln in lines),
        watchdog=sum(ln.get("watchdog", 0) for ln in lines),
        returned=sum(ln.get("enemy_returned", 0) for ln in lines),
        debug=sum(ln.get("debug_calls", 0) for ln in lines),
        unknown=sum(ln.get("unknown_overlay", 0) for ln in lines)))
    for ln in bad:
        out.append(C["play_bad"].format(seed=ln["seed"], weapon=ln["weapon"], skill=ln["skill"],
                                        result=ln["result"], reason=ln.get("stuck_reason"),
                                        ids=ln.get("invariant_ids"), watchdog=ln["watchdog"]))
    return out


def main(argv=None):
    _dummy_drivers()
    argv = sys.argv[1:] if argv is None else list(argv)
    args = parse_args(argv)
    from ..config import WEAPONS
    from .bot import SKILL_ORDER
    spec = None
    if args.practice is not None:           # ── V49 ── æfing: SPEC athugað áður en run byrja
        from ..practice import SpecError, parse_spec
        try:
            spec = parse_spec(args.practice)
        except SpecError as exc:
            print(str(exc), file=sys.stderr)
            return 2
    weapons = list(WEAPONS) if args.weapon == ALL else [args.weapon]
    if spec is not None and spec.weapon:
        weapons = [spec.weapon]
    skills = list(SKILL_ORDER) if args.skill == ALL else [args.skill]
    runs = plan_runs(args.play, args.runs_per_weapon, weapons, skills, args.seed_base)
    jobs = args.jobs if args.jobs is not None else DEFAULT_JOBS
    jobs = max(1, min(int(jobs), len(runs) or 1))
    payload = [{"seed": seed, "weapon": w, "skill": s, "biome": args.biome,
                "garments": args.garments, "audio": not args.no_audio,
                "max_minutes": args.max_minutes, "veteran": args.veteran,
                "gating": True if args.fresh else None,            # ── V27 ──
                "boss": args.boss}                                  # ── V34 ──
               for (_k, seed, w, s) in runs]
    if spec is not None:                    # ── V49 ── aðeins þá (run_one án practice annars)
        for p in payload:
            p["practice"] = spec.text()
    lines = [None] * len(payload)
    out_fh = open(args.play_out, "w", encoding="utf-8") if args.play_out else None
    try:
        from concurrent.futures import ProcessPoolExecutor, as_completed
        nxt = 0
        with ProcessPoolExecutor(max_workers=jobs, max_tasks_per_child=1) as pool:
            futs = {pool.submit(_job, p): i for i, p in enumerate(payload)}
            for fut in as_completed(futs):
                i = futs[fut]
                try:
                    lines[i] = fut.result()
                except Exception as exc:     # ferlið dó
                    lines[i] = error_line(payload[i], exc)
                while nxt < len(lines) and lines[nxt] is not None:
                    text = json.dumps(lines[nxt], ensure_ascii=False)
                    print(text, flush=True)
                    if out_fh is not None:
                        out_fh.write(text + "\n")
                        out_fh.flush()
                    nxt += 1
    finally:
        if out_fh is not None:
            out_fh.close()
    if args.play_report:
        for text in report_lines(lines, weapons, skills):
            print(text, flush=True)
    return exit_code(lines, args.min_wins, weapons)


__all__ = ["error_line", "exit_code", "main", "plan_runs", "report_lines", "run_failed",
           "run_job"]
