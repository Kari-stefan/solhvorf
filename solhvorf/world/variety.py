"""Fjölbreytni byrjar í öðru runi (v3 · V25; PLAN-V3.md, ákvörðun S16).

Fyrsta run nýrrar vistunar er kjarninn eins og hann var (kennslan); það sem velur á milli
kosta (Elite-afbrigði V25, Krossgötur, óvættaval V29, sniðmát herbergja V32, varabossar
V34, nýir atburðir V35) byrjar þegar vistunin á minnst eitt lokið run.

- `variety_on(obj)`: True þegar `run_history` vistunar leiksins er ekki tómt. `obj` er
  leikurinn sjálfur eða hlutur sem á hann (`obj.game`, `obj.run.game`); án leiks False.
- `pick(seed, floor, salt, options, weights=None)`: einn kostur dreginn með
  `random.Random(mix_seed(seed, floor) ^ salt)` (sama seed, hæð og salt gefa alltaf sama
  val; snertir enga aðra slembiröð). Jafnar líkur án `weights`. Tómt → None.

Hrein rökfræði: flytur hvorki inn pygame né states/.
"""

import random

from ..core.rng import mix_seed


def _game_of(obj):
    """Leikurinn sem obj tilheyrir (obj sjálfur ef hann á save_data), eða None."""
    if obj is None:
        return None
    if isinstance(getattr(obj, "save_data", None), dict):
        return obj
    for attr in ("game", "run"):
        sub = getattr(obj, attr, None)
        if sub is None or sub is obj:
            continue
        found = _game_of(sub) if attr == "run" else sub
        if found is not None and isinstance(getattr(found, "save_data", None), dict):
            return found
    return None


def variety_on(obj):
    """True ef vistun leiksins á minnst eitt lokið run (`run_history` ekki tómt)."""
    game = _game_of(obj)
    if game is None:
        return False
    history = game.save_data.get("run_history")
    return isinstance(history, list) and len(history) > 0


def pick(seed, floor, salt, options, weights=None):
    """Einn kostur úr `options` (í röð), dreginn með Random(mix_seed(seed, floor) ^ salt).
    `weights` (sama lengd, ≥ 0) gefur vægi; summa 0 eða None: jafnar líkur."""
    options = list(options)
    if not options:
        return None
    rng = random.Random(mix_seed(seed, floor) ^ int(salt))
    if weights is None:
        return options[int(rng.random() * len(options)) % len(options)]
    weights = [max(0.0, float(w)) for w in weights]
    if len(weights) != len(options):
        raise ValueError("pick: weights og options verða að vera jafnlöng")
    total = sum(weights)
    if total <= 0:
        return options[int(rng.random() * len(options)) % len(options)]
    r = rng.random() * total
    for option, w in zip(options, weights):
        r -= w
        if r < 0:
            return option
    return options[-1]


__all__ = ["pick", "variety_on"]
