"""Fuzz yfir mörg seeds (v3 · V06, PLAN-V3.md kafli 6.1).

    .venv/Scripts/python tools/fuzz.py --seeds 20 --steps 6000 --jobs N [--seed-base 1]
                                       [--draw] [--timeout S]

Keyrir `main.py --smoke STEPS --smoke-seed S --smoke-weapon-offset S --invariants
--smoke-nodraw --smoke-report` í undirferlum, eitt seed per ferli (S = seed-base,
seed-base + 1, ...), mest N í einu.
Prentar eina línu per seed: fyrsta brot þess (í raise-ham), villu (traceback eða annar
skilakóði), eða „í lagi“ með fjölda safnaðra brota. Skilar 1 ef eitthvert seed brást,
annars 0. Vopnahringur smoke hliðrast um seed-ið (leiðrétting bylgju 6), svo seeds 8, 9 og 10
(og 19, 20) byrja á nýju vopnunum (Rimmugýgi, Boga, Fótbít). `--draw` sleppir
--smoke-nodraw (teiknað, um 4 × hægar). Skrifar ekkert á disk.
"""

import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN = os.path.join(ROOT, "main.py")
VIOLATION_PREFIX = "BROT "
REPORT_PREFIX = "invariants:"
DEFAULT_TIMEOUT_S = 3600
TAIL_LINES = 6


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="tools/fuzz.py")
    p.add_argument("--seeds", type=int, default=20, help="fjöldi seeds")
    p.add_argument("--steps", type=int, default=6000, help="smoke-skref per seed")
    p.add_argument("--jobs", type=int, default=None,
                   help="mest svona mörg ferli í einu (sjálfgefið: fjöldi kjarna)")
    p.add_argument("--seed-base", type=int, default=1, help="fyrsta seed")
    p.add_argument("--draw", action="store_true", help="með teikningu (ekki --smoke-nodraw)")
    p.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_S,
                   help="hámarkstími hvers ferlis (s)")
    return p.parse_args(argv)


def command(seed, steps, draw=False):
    cmd = [sys.executable, MAIN, "--smoke", str(steps), "--smoke-seed", str(seed),
           "--smoke-weapon-offset", str(seed), "--invariants", "--smoke-report"]
    if not draw:
        cmd.append("--smoke-nodraw")
    return cmd


def run_seed(seed, steps, draw=False, timeout=DEFAULT_TIMEOUT_S):
    """Eitt seed í undirferli; skilar (seed, kóði, lína, sekúndur)."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", SDL_VIDEODRIVER="dummy",
               SDL_AUDIODRIVER="dummy")
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(command(seed, steps, draw), cwd=ROOT, env=env,
                              capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return seed, 1, f"tími rann út eftir {timeout} s", time.perf_counter() - t0
    wall = time.perf_counter() - t0
    out = proc.stdout.decode("utf-8", errors="replace").splitlines()
    err = proc.stderr.decode("utf-8", errors="replace").splitlines()
    violation = next((ln for ln in out if ln.startswith(VIOLATION_PREFIX)), None)
    report = next((ln for ln in out if ln.startswith(REPORT_PREFIX)), "")
    if violation is not None:
        return seed, proc.returncode or 1, violation, wall
    if proc.returncode != 0:
        tail = " | ".join(err[-TAIL_LINES:]) or " | ".join(out[-TAIL_LINES:])
        return seed, proc.returncode, f"villa (kóði {proc.returncode}): {tail}", wall
    return seed, 0, f"í lagi · {report}".rstrip(" ·"), wall


def main(argv=None):
    args = parse_args(argv)
    seeds = [args.seed_base + k for k in range(max(0, args.seeds))]
    jobs = args.jobs or os.cpu_count() or 1
    jobs = max(1, min(jobs, len(seeds) or 1))
    print(f"fuzz: {len(seeds)} seeds × {args.steps} skref, {jobs} í einu", flush=True)
    t0 = time.perf_counter()
    failed = []
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        futures = [pool.submit(run_seed, s, args.steps, args.draw, args.timeout)
                   for s in seeds]
        for fut in futures:
            seed, code, line, wall = fut.result()
            print(f"seed {seed:>4}: {line} ({wall:.0f} s)", flush=True)
            if code != 0:
                failed.append(seed)
    total = time.perf_counter() - t0
    if failed:
        print(f"fuzz: {len(failed)} af {len(seeds)} seeds brugðust "
              f"({', '.join(map(str, failed))}) · {total:.0f} s")
        return 1
    print(f"fuzz: öll {len(seeds)} seeds í lagi · {total:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
