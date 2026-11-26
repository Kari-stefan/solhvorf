"""Einnota mæling (úttekt v3, svið d): hve mörg run þarf til að kaupa allt?

Notar raunverulegan MetaProgression (vistun aðeins í minni; snertir ekki save/) og
silfurtölur úr build/balance/census.json (P27, talning yfir 500 seeds, "typical").
Forsendur eru prentaðar. Keyrsla: .venv/Scripts/python build/v3/d/economy_sim.py
"""
import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

from solhvorf.config import GARMENTS, SILVER, WEAPONS  # noqa: E402
from solhvorf.meta.progression import MetaProgression  # noqa: E402
from solhvorf.meta.save import default_save  # noqa: E402

with open(os.path.join(ROOT, "tools", "v3", "census.json"), encoding="utf-8") as fh:
    ECON = json.load(fh)["economy"]

base = ECON["baseline_silver_per_floor"]
typ = ECON["new_content"]["typical"]
F = {i: base[str(i)]["total"] + typ["per_floor"][str(i)]["silver"] for i in (1, 2, 3)}
BOSS = dict(zip((1, 2, 3), SILVER["boss"]))
KAUP = typ["kaupaloki_extra_silver_per_victory_run"]
VICT = F[1] + F[2] + F[3] + KAUP + SILVER["victory_bonus"]

# Brúttósilfur eftir því hvar runið endar (stig) og hvaða Bossar eru þá fallnir.
STAGES = {
    "mid1": (0.5 * (F[1] - BOSS[1]), ()),
    "boss1": (F[1] - BOSS[1], ()),
    "mid2": (F[1] + 0.5 * (F[2] - BOSS[2]), ("natttroll",)),
    "boss2": (F[1] + F[2] - BOSS[2] + KAUP / 3, ("natttroll",)),
    "mid3": (F[1] + F[2] + 0.5 * (F[3] - BOSS[3]) + KAUP / 2, ("natttroll", "jolakottur")),
    "boss3": (F[1] + F[2] + F[3] - BOSS[3] + KAUP, ("natttroll", "jolakottur")),
    "win": (VICT, ("natttroll", "jolakottur", "gryla")),
}
FLOORS_REACHED = {"mid1": 1, "boss1": 1, "mid2": 2, "boss2": 2, "mid3": 3, "boss3": 3, "win": 3}

PROFILES = {
    "byrjandi": ["mid1"] * 3 + ["boss1"] * 2 + ["mid2"] * 3 + ["boss2"] * 2 + ["mid3"] * 3
                + ["boss3"] + ["win"] * 40,
    "vanur": ["boss1", "mid2", "mid2", "boss2", "mid3", "boss3"] + ["win"] * 40,
    "serfraedingur": ["win"] * 40,
}


def buy_all_affordable(m, log, run_no):
    """Ódýrast fyrst, þar til ekkert er hægt að kaupa."""
    while True:
        options = []
        for gid in GARMENTS:
            if m.can_buy_garment(gid):
                options.append((m.garment_cost(gid), "flik", gid))
        for wid in WEAPONS:
            if m.can_buy_weapon(wid):
                options.append((WEAPONS[wid]["cost"], "vopn", wid))
        if not options:
            return
        cost, kind, ident = min(options)
        if kind == "flik":
            m.buy_garment(ident)
            ident = f"{ident} lv{m.garment_level(ident)}"
        else:
            m.buy_weapon(ident)
        log.append((run_no, kind, ident, cost))


def all_bought(m):
    return (all(m.garment_cost(g) is None for g in GARMENTS)
            and all(m.weapon_unlocked(w) for w in WEAPONS))


def simulate(profile, spend_per_floor):
    data = default_save()
    m = MetaProgression(data)
    log, total, minutes = [], 0.0, 0.0
    for run_no, stage in enumerate(profile, 1):
        gross, bosses = STAGES[stage]
        mult = 1.0 + 0.1 * m.garment_level("trefill")      # Trefill: +10% silfur á level
        net = max(0, round(gross * mult - spend_per_floor * FLOORS_REACHED[stage]))
        for b in bosses:
            m.boss_defeated(b)
        m.deposit(net)
        total += net
        buy_all_affordable(m, log, run_no)
        if all_bought(m):
            return run_no, total, m.silver, log
    return None, total, m.silver, log


def main():
    print("Forsendur (census.json, 'typical' val í nýju efni, án rúnarinnar Fé):")
    print("  silfur per hæð (öll herbergi + Boss):", {k: round(v, 1) for k, v in F.items()})
    print("  sigur-run brúttó:", round(VICT, 1), "| Kaupaloki-auki per sigur:", KAUP)
    print("  stig:", {k: round(v[0]) for k, v in STAGES.items()})
    print("  heildarkostnaður:", MetaProgression.total_cost(),
          "(flíkur", sum(sum(c["costs"]) for c in GARMENTS.values()),
          "+ vopn", sum(w["cost"] for w in WEAPONS.values()), ")")
    for name, profile in PROFILES.items():
        for spend in (0, 40):
            n, total, left, log = simulate(profile, spend)
            print(f"\n== {name}, eytt hjá Huldukonu {spend}/hæð: allt keypt eftir run {n} "
                  f"(silfur alls {round(total)}, afgangur {left})")
            if spend == 0:
                by_run = {}
                for run_no, kind, ident, cost in log:
                    by_run.setdefault(run_no, []).append(f"{ident} ({cost})")
                for run_no in sorted(by_run):
                    print(f"   run {run_no:>2} [{profile[run_no - 1]}]: " + ", ".join(by_run[run_no]))
    # Hvað safnast eftir að allt er keypt (ekkert til að eyða í)?
    n, total, left, _ = simulate(PROFILES["vanur"], 0)
    after = round(STAGES["win"][0] * 1.3)
    print(f"\nEftir að allt er keypt ('vanur', run {n}): hvert sigur-run leggur inn um {after} "
          f"silfur (Trefill lv3) sem ekkert er hægt að kaupa fyrir.")


if __name__ == "__main__":
    main()
