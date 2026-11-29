"""Óvættaval (v3 · V29; PLAN-V3.md, V29): hvaða verur hæðin notar í þessu runi.

Frá öðru runi (`world/variety.variety_on`) notar hver hæð einkennisveru sína
(`ROTATION["signature"]`: Draugur, Nykur, Stúfur) og `ROTATION["others"][hæð]` (3 / 4 / 4)
aðrar OPNAR verur úr pool hæðarinnar, dregnar án endurtekningar (jafnar líkur) með
`Random(mix_seed(seed, 0) ^ ROTATION["salt"])` fyrir allt runið í einu (hæð 1, 2, 3 í röð).
Vægið í pool er áfram vægið úr config.

- Nýopnuð vera (forgangur V21, `fresh`) er alltaf í úrvali hæðar sinnar (talin með í
  fjöldanum) og stendur fremst í borðanum.
- Úrval sem getur ekki eytt hverju mögulegu budget hæðarinnar NÁKVÆMLEGA með
  `plan_waves` (engin röð kaupa endar á 0; hámörkin í WAVES["caps"] og skipting budgets
  í tvær bylgjur gilda) er dregið aftur, mest `RETRIES` sinnum; svo fullt (opið) pool.
  Mögulegt budget: grunnur hæðarinnar og Elite, auk 0–`BUDGET_EXTRA` frá krókunum
  `fight_budget` (Mannfagnaður V24, Skammdegi 2 V26). Úrvalið er líka athugað án vera
  sem herbergisreglan (`can_spawn_in`) getur tekið út.
- `apply(pool, chosen, floor_pool)`: pool bardagans án þeirra vera hæðarinnar sem eru
  utan úrvalsins (verur sem aðrir krókar bættu við haldast; röð og vægi óbreytt).

Hrein rökfræði: flytur hvorki inn pygame né states/. Tölurnar eru stillanlegar í
`config.ROTATION` (skráð í content/packs/v29_verur.py); sjálfgildin eru hér.
"""

import random
from functools import lru_cache

from .. import config
from ..core.rng import mix_seed

ROTATION = {"signature": {1: "draugur", 2: "nykur", 3: "stufur"},
            "others": {1: 3, 2: 4, 3: 4}, "salt": 0x0E77A}
RETRIES = 20                # úrval dregið aftur mest þetta oft; svo fullt pool
BUDGET_EXTRA = 4            # mest +4 frá krókum fight_budget (öll budget 4–21)
FLOORS = (1, 2, 3)


def cfg():
    """Tölur óvættavalsins: config.ROTATION ef skráð, annars sjálfgildin."""
    return getattr(config, "ROTATION", None) or ROTATION


def _threat(eid):
    return int(config.ENEMIES[eid].get("threat", 0) or 0)


def _group(eid):
    return int(config.ENEMIES[eid].get("group", 1) or 1)


def budgets_of(floor):
    """Öll budget sem bardagi hæðarinnar getur fengið (raðað)."""
    waves = config.WAVES
    base = list(waves["budgets"].get(floor, ())) + [waves["elite_budget"].get(floor, 0)]
    out = set()
    for b in base:
        for k in range(BUDGET_EXTRA + 1):
            if b + k > 0:
                out.add(int(b + k))
    return tuple(sorted(out))


def _parts(budget):
    """Hlutar budgets eins og spawner.split_budget (sú eining flytur inn pygame.math)."""
    waves = config.WAVES
    budget = int(budget)
    if budget >= waves["split_at"]:
        first = int(round(budget * waves["split"][0]))
        return (first, budget - first)
    return (budget,)


@lru_cache(maxsize=None)
def _spends(info, parts):
    """True ef til er röð kaupa sem plan_waves getur valið (pool `info`: tuple af (id,
    threat, hópur, hámark); hámörkin gilda yfir báða hluta budgets) sem endar á 0 í
    hverjum hluta. plan_purchases kaupir uns ekkert kemst fyrir, svo leið sem endar á 0
    er leið sem slembiröðin getur farið."""
    seen = {}

    def ok(part, remaining, counts):
        key = (part, remaining, counts)
        hit = seen.get(key)
        if hit is not None:
            return hit
        if remaining == 0:
            result = True if part + 1 >= len(parts) else ok(part + 1, parts[part + 1],
                                                              counts)
        else:
            result = False
            for i, (_eid, t, g, cap) in enumerate(info):
                if 0 < t <= remaining and (cap is None or counts[i] + g <= cap):
                    nxt = counts[:i] + (counts[i] + g,) + counts[i + 1:]
                    if ok(part, remaining - t, nxt):
                        result = True
                        break
        seen[key] = result
        return result

    if not parts:
        return True
    return ok(0, parts[0], tuple(0 for _ in info))


def spends_exactly(ids, budget, caps=None):
    """True ef pool með verunum `ids` getur eytt `budget` nákvæmlega (plan_waves)."""
    caps = config.WAVES["caps"] if caps is None else caps
    ids = frozenset(e for e in ids if _threat(e) > 0)
    if not ids:
        return int(budget) <= 0
    info = tuple(sorted((e, _threat(e), _group(e),
                         None if caps.get(e) is None else int(caps[e])) for e in ids))
    return _spends(info, _parts(int(budget)))


def selection_ok(ids, floor, restricted=(), caps=None):
    """Úrvalið eyðir hverju budget hæðarinnar nákvæmlega, líka án vera í `restricted`
    (herbergisreglan getur tekið þær út)."""
    variants = [frozenset(ids)]
    cut = frozenset(ids) - frozenset(restricted)
    if cut != variants[0]:
        variants.append(cut)
    for v in variants:
        for b in budgets_of(floor):
            if not spends_exactly(v, b, caps):
                return False
    return True


def choose(seed, pools=None, is_open=None, fresh=(), restricted=(), caps=None):
    """{hæð: tuple af verum} fyrir allt runið: einkennisveran, nýopnaðar verur hæðarinnar
    og svo dregnar verur, í röð pool. `is_open(eid)` → bool (None: allt opið); `fresh`:
    nýopnaðar verur (V21); `restricted`: verur sem herbergisregla getur tekið út."""
    c = cfg()
    pools = config.WAVES["pools"] if pools is None else pools
    is_open = (lambda _eid: True) if is_open is None else is_open
    rng = random.Random(mix_seed(int(seed), 0) ^ int(c["salt"]))
    out = {}
    for floor in FLOORS:
        pool = pools.get(floor)
        if not pool:
            continue
        sig = c["signature"].get(floor)
        opened = [e for e, w in pool.items() if w > 0 and is_open(e)]
        lead = [sig] if sig in opened else []
        forced = [e for e in fresh if e in opened and e not in lead]
        rest = [e for e in opened if e not in lead and e not in forced]
        k = max(0, int(c["others"].get(floor, len(rest))) - len(forced))
        chosen = None
        for _ in range(RETRIES):
            picked = rng.sample(rest, min(k, len(rest)))
            ids = set(lead) | set(forced) | set(picked)
            if selection_ok(ids, floor, restricted, caps):
                chosen = ids
                break
        if chosen is None:
            chosen = set(opened)                    # fullt (opið) pool
        out[floor] = tuple(e for e in pool if e in chosen)
    return out


def apply(pool, chosen, floor_pool):
    """Pool bardagans án vera hæðarinnar (`floor_pool`) sem eru utan `chosen`."""
    chosen = set(chosen)
    return {e: w for e, w in pool.items() if e not in floor_pool or e in chosen}


def banner_names(chosen, floor, fresh=()):
    """Verur borðans: úrvalið án einkennisverunnar, nýopnaðar fremst."""
    sig = cfg()["signature"].get(floor)
    others = [e for e in chosen if e != sig]
    first = [e for e in fresh if e in others]
    return first + [e for e in others if e not in first]


def banner_text(names, text, fits=None):
    """„Á kreiki í nótt: A, B og C“; rúmist hann ekki (`fits(texti)` → bool) eru nöfn
    tekin aftan af uns „Á kreiki í nótt: A, B o.fl.“ rúmast (minnst eitt nafn)."""
    names = list(names)
    if not names:
        return None
    sep, last = text["sep"], text["last"]
    if len(names) == 1:
        joined = names[0]
    else:
        joined = sep.join(names[:-1]) + last + names[-1]
    full = text["banner"].format(names=joined)
    if fits is None or fits(full):
        return full
    for n in range(len(names) - 1, 0, -1):
        short = text["banner"].format(names=sep.join(names[:n])) + text["more"]
        if fits(short) or n == 1:
            return short
    return full


__all__ = ["ROTATION", "RETRIES", "apply", "banner_names", "banner_text", "budgets_of",
           "cfg", "choose", "selection_ok", "spends_exactly"]
