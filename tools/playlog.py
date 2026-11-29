"""tools/playlog.py: spilunarskráin lesin (v3 · V27; PLAN-V3.md V27, færð úr V44).

    python tools/playlog.py summary <runs.jsonl>
    python tools/playlog.py compare <runs.jsonl> build/balance/v3/<tafla>.jsonl [--weapon W]

`runs.jsonl` er skráin sem leikurinn skrifar á vél notandans (`<notendamappa>/logs/
runs.jsonl`, `solhvorf/core/playlog.py`): ein lína á run leikmannsins (`source: "human"`).
Slóðin er alltaf gefin; tólið les enga möppu sjálft.

- `summary`: fjöldi runa og úrslit, sigurhlutfall (af lokuðum runum: sigur eða dauði),
  viðbragðstími (miðgildi), líf töpuð og tími á bardagaherbergi (á hæð og alls), lýsi við
  stigann á 1. hæð, run þar sem lýsið fór í 0, dauðaorsakir.
- `compare`: sömu mælikvarðar fyrir hvert færnistig botsins í töflunni (`tools/balance.py
  run`, JSONL) og hvaða færnistig er næst manneskjunni: fjarlægð = rót meðaltals af
  ((maður − bot) / kvarði)² yfir mælikvarðana sem bæði hafa, þar sem kvarðinn er bilið milli
  færnistiganna (eða |bot| + 1 ef það er 0).

Aðeins staðalsafn Python og `tools/balance.py` (sömu reikniaðferðir og taflan).
"""

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import balance  # noqa: E402  (tools/balance.py)

FINISHED = ("victory", "death")
COMPARE = (
    ("reaction_ms", "Viðbragðstími (ms, miðgildi)", 0),
    ("fight_hp", "Líf töpuð á bardagaherbergi (meðal)", 2),
    ("fight_t", "Tími á bardagaherbergi (s, meðal)", 1),
    ("oil_stairs1", "Lýsi við stigann á 1. hæð (miðgildi)", 1),
    ("win_pct", "Sigurhlutfall (% lokinna runa)", 1),
)


def read(path):
    return balance.read_jsonl(path)


def stats(lines):
    """Mælikvarðar spilunarskrárinnar (og sams konar fyrir línur botsins)."""
    ms = [balance.metrics_of(ln) for ln in lines]
    finished = [ln for ln in lines if (ln.get("result") or balance.metrics_of(ln).get(
        "result")) in FINISHED]
    s = balance.cell_stats(lines)
    wins = sum(1 for ln in finished if ln.get("result") == "victory")
    s["finished"] = len(finished)
    s["win_pct"] = balance.pct(wins, len(finished))
    s["win_se"] = balance.win_se(s["win_pct"], len(finished))
    fights = [f for m in ms for f in (m.get("fights") or ())
              if f.get("type", "combat") == "combat"]
    s["fight_hp"] = balance.mean(f.get("hp", 0) for f in fights)
    s["fight_t"] = balance.mean(f.get("t") for f in fights if f.get("done"))
    s["fights"] = len(fights)
    s["results"] = {}
    for ln in lines:
        r = ln.get("result") or "?"
        s["results"][r] = s["results"].get(r, 0) + 1
    dates = sorted(str(ln.get("date")) for ln in lines if ln.get("date"))
    s["first"], s["last"] = (dates[0], dates[-1]) if dates else (None, None)
    return s


def summary_lines(lines):
    s = stats(lines)
    f = balance._f
    out = ["Spilunarskrá: %d run (%s)%s" % (
        s["n"], ", ".join("%s %d" % kv for kv in sorted(s["results"].items())) or "engin",
        " · %s – %s" % (s["first"], s["last"]) if s["first"] else "")]
    out.append("Sigurhlutfall: %s %% ± %s (%d af %d lokuðum runum)" % (
        f(s["win_pct"]), f(s["win_se"]), sum(1 for ln in lines if ln.get("result") ==
                                              "victory"), s["finished"]))
    out.append("Viðbragðstími (miðgildi): %s ms" % f(s["reaction_ms"], 0))
    out.append("Líf töpuð á bardagaherbergi: %s alls (%d herbergi) · hæð 1/2/3: %s" % (
        f(s["fight_hp"], 2), s["fights"],
        " / ".join(f(s["fight_hp%d" % b], 2) for b in balance.FLOORS)))
    out.append("Tími á bardagaherbergi: %s s alls · hæð 1/2/3: %s s" % (
        f(s["fight_t"]), " / ".join(f(s["fight_t%d" % b]) for b in balance.FLOORS)))
    out.append("Lýsi við stigann á 1. hæð (miðgildi): %s (%d run)" % (
        f(s["oil_stairs1"]), s["oil_stairs1_n"]))
    out.append("Run þar sem lýsið fór í 0: %s %%" % f(s["oil_zero_pct"]))
    out.append("Lengd runs: %s mín" % f(s["time_min"]))
    causes = ", ".join("%s %d" % kv for kv in s["causes"].most_common(6)) or "engar"
    out.append("Dauðaorsakir: %s" % causes)
    return out


def compare(human_lines, bot_lines, weapon=None):
    """{"human": stats, "skills": {færnistig: stats}, "distance": {færnistig: d},
    "nearest": færnistig eða None}."""
    if weapon:
        bot_lines = [ln for ln in bot_lines if ln.get("weapon") == weapon]
    skills = []
    for ln in bot_lines:
        s = ln.get("skill")
        if s and s not in skills:
            skills.append(s)
    skills = [s for s in balance.SKILLS if s in skills] + [s for s in skills
                                                           if s not in balance.SKILLS]
    h = stats(human_lines)
    by = {s: stats([ln for ln in bot_lines if ln.get("skill") == s]) for s in skills}
    dist = {}
    for s in skills:
        terms = []
        for key, _name, _nd in COMPARE:
            hv, bv = h.get(key), by[s].get(key)
            if hv is None or bv is None:
                continue
            vals = [by[k].get(key) for k in skills if by[k].get(key) is not None]
            scale = (max(vals) - min(vals)) if len(vals) >= 2 else 0.0
            if scale <= 0:
                scale = abs(bv) + 1.0
            terms.append(((hv - bv) / scale) ** 2)
        dist[s] = math.sqrt(sum(terms) / len(terms)) if terms else None
    known = [s for s in skills if dist[s] is not None]
    nearest = min(known, key=lambda s: dist[s]) if known else None
    return {"human": h, "skills": by, "distance": dist, "nearest": nearest}


def compare_lines(result):
    f = balance._f
    skills = list(result["skills"])
    head = ["mælikvarði", "maður"] + skills
    rows = []
    for key, name, nd in COMPARE:
        rows.append([name, f(result["human"].get(key), nd)]
                    + [f(result["skills"][s].get(key), nd) for s in skills])
    rows.append(["run", str(result["human"]["n"])]
                + [str(result["skills"][s]["n"]) for s in skills])
    rows.append(["fjarlægð", ""] + [f(result["distance"][s], 2) for s in skills])
    out = balance._table(head, rows)
    out.append("")
    out.append("Næst manneskjunni: %s" % (result["nearest"] or "ekkert (of fá gögn)"))
    return out


def main(argv=None):
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(errors="replace")
            except (OSError, ValueError):
                pass
    ap = argparse.ArgumentParser(prog="tools/playlog.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("summary")
    s.add_argument("runs")
    c = sub.add_parser("compare")
    c.add_argument("runs")
    c.add_argument("table")
    c.add_argument("--weapon", default=None)
    args = ap.parse_args(argv)
    human = [ln for ln in read(args.runs) if ln.get("source", "human") == "human"]
    if args.cmd == "summary":
        print("\n".join(summary_lines(human)))
        return 0
    result = compare(human, read(args.table), weapon=args.weapon)
    print("\n".join(compare_lines(result)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
