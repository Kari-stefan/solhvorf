"""Krossgötur (v3 · V24): hrein gögn og dráttur spilanna. Flytur ekki inn pygame.

Tvö spil, hvort með einni gjöf og einni kvöð, eru dregin úr opnum gjöfum og kvöðum með
eigin slembiröð `Random(mix_seed(seed, hæð) ^ CROSSROADS["salt"])` (aldrei `run.rng`);
spilin tvö hafa ólíka gjöf og ólíka kvöð. Þriðji kosturinn („Þegja til dögunar“) er
alltaf til og er ekki spil.

- `gift_ids()` / `curse_ids()`: auðkennin í röð taflnanna í `config.CROSSROADS`.
- `open_curses(game)`: kvaðirnar sem gáttin (V21) leyfir (`gate_of(game).allowed("kvod",
  …)`); gjafir eru allar opnar.
- `draw_cards(seed, biome_index, open_gifts, open_curses) -> [(gift, curse), (gift, curse)]`.
- `variety_on(game)`: vistunin á minnst eitt lokið run (`save_data["run_history"]` ekki
  tómt). Sama skilyrði og `world/variety.py::variety_on` (V25); athugað hér sjálfstætt.
- `stat_mods(gift, curse)`: {stat: [(aðgerð, gildi)]} sem gilda á næstu hæð.
- `apply_op(value, op, amount)`, `gift_text(id)`, `curse_text(id)`, `banner_text(id)`.
"""

import random

from .. import config, strings
from ..core.rng import mix_seed

CARDS = 2                           # spil á krossgötunum (þriðji kosturinn er að þegja)
KIND_CURSE = "kvod"                 # tegund kvaðar í gáttinni (V21)
OPS = ("add", "mul", "set")
ELF_SPRITE = "kv_alfur"             # álfurinn (16 × 16) í EXTRA_SPRITES


def _cfg():
    return config.CROSSROADS


def gift_ids():
    return tuple(_cfg()["gifts"])


def curse_ids():
    return tuple(_cfg()["curses"])


def card_rng(seed, biome_index):
    """Eigin slembiröð krossgatna hæðarinnar."""
    return random.Random(mix_seed(seed, biome_index) ^ int(_cfg()["salt"]))


def draw_cards(seed, biome_index, open_gifts, open_curses):
    """Tvö spil [(gjöf, kvöð), (gjöf, kvöð)]: ólíkar gjafir og ólíkar kvaðir úr opnu
    listunum (í röð þeirra). Sama seed og hæð gefa sömu spil. Séu færri en tvær opnar
    gjafir eða kvaðir verða spilin jafnmörg og það sem er til (mest CARDS)."""
    gifts = list(dict.fromkeys(open_gifts))
    curses = list(dict.fromkeys(open_curses))
    n = min(CARDS, len(gifts), len(curses))
    if n <= 0:
        return []
    rng = card_rng(seed, biome_index)
    picked_gifts = rng.sample(gifts, n)
    picked_curses = rng.sample(curses, n)
    return list(zip(picked_gifts, picked_curses))


def open_curses(game):
    """Kvaðirnar sem eru opnar í leiknum (V21: læstar detta út; hlið af: allar)."""
    from ..meta.unlocks import gate_of
    return gate_of(game).allowed(KIND_CURSE, curse_ids())


def variety_on(game):
    """True ef vistun leiksins á minnst eitt lokið run (run_history ekki tómt)."""
    data = getattr(game, "save_data", None)
    if not isinstance(data, dict):
        return False
    history = data.get("run_history")
    return isinstance(history, list) and len(history) > 0


def apply_op(value, op, amount):
    if op == "add":
        return value + amount
    if op == "mul":
        return value * amount
    if op == "set":
        return amount
    raise ValueError(f"óþekkt aðgerð {op!r}")


def stat_mods(gift, curse):
    """{stat: [(aðgerð, gildi), …]}: tölurnar sem gjöfin og kvöðin breyta á næstu hæð."""
    out = {}
    cfg = _cfg()
    for table, ident in (("gifts", gift), ("curses", curse)):
        if ident is None:
            continue
        for name, (op, amount) in cfg[table][ident].get("stats", {}).items():
            if op not in OPS:
                raise ValueError(f"CROSSROADS {table}.{ident}.{name}: óþekkt aðgerð {op!r}")
            out.setdefault(name, []).append((op, amount))
    return out


def gift_text(gift):
    return strings.CROSSROADS["gifts"][gift]


def curse_text(curse):
    return strings.CROSSROADS["curses"][curse]


def banner_text(curse):
    """„Kvöð: {name}. {text}“ (borðinn í byrjun hæðarinnar)."""
    t = curse_text(curse)
    return strings.CROSSROADS["banner"].format(name=t["name"], text=t["text"])


def icon_name(curse):
    """Sprite táknsins (6 × 6) í EXTRA_SPRITES."""
    return f"kv_{curse}"
