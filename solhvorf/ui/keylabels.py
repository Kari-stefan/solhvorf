"""Takkamerki (v3 · V40): takkaheitin í textum leiksins fylgja bindingunni og tækinu.

- `label(action, device=None, upper=False, long=False)`: heiti fyrsta lykils aðgerðar
  („E“, „Bil“, „LMB“, „Esc“, „Upp“ …); `upper=True` (merkin undir reitunum fjórum:
  „LMB“, „RMB“, „Q“, „BIL“); `long=True` á flipanum „Stýring“ („Vinstri smellur“).
- `render(text)`: skiptir út táknunum „[E]“, „[Esc]“, „[Enter]“, „[W/S]“, „[A/D]“ hvar sem
  er í textanum og forskeytunum „WASD:“, „LMB:“, „RMB:“, „Bil:“, „E:“, „Q:“, „Tab:“ í
  upphafi hans. `PixelFont.render`/`size` kalla á þetta á undan cache, svo allur texti fer
  hér um. Með lyklaborði og sjálfgefnum tökkum er úttakið stafrétt eins og inntakið.

Með stýripinna (`device == "pad"`, skref 2) koma heitin úr töflu pinnans í núverandi ham
(`strings.PAD_NAMES`): „[E]“ → „[X]“, „LMB“ → „RT“, „BIL“ → „A“, „[Esc]“ → „[B]“ í valmynd
og „[Start]“ í leik; krossinn er örvar og „WASD:“ verður „LS:“. Aðgerð sem pinninn hefur
ekki í hamnum fær heiti hins hamsins, annars lyklaborðsins.

Heiti lykla eru í `strings.KEY_NAMES` (efnispakkinn v40_controls); stakir stafir verða
hástafir og önnur nöfn fá hástaf fremst. Niðurstöður eru geymdar eftir texta og
hreinsaðar þegar bindingar eða tæki breytast (`InputManager.version`), svo ekkert er
reiknað aftur í hverjum ramma.
"""

import weakref

from .. import strings

KBM, PAD = "kbm", "pad"
CACHE_MAX = 2048
ARROWS = ("up", "down", "left", "right")
WASD_ORDER = ("move_up", "move_left", "move_down", "move_right")      # W A S D
LONG_PREFIX = "long:"

# Tákn hvar sem er í texta: tákn → aðgerðir (fleiri en ein: heitin með „/“)
TOKENS = (
    ("[E]", ("interact",)),
    ("[Esc]", ("pause",)),
    ("[Enter]", ("confirm",)),
    ("[W/S]", ("move_up", "move_down")),
    ("[A/D]", ("move_left", "move_right")),
)
# Forskeyti í upphafi strengs: forskeyti → aðgerð ("wasd": áttirnar fjórar)
PREFIXES = (
    ("WASD:", "wasd"),
    ("LMB:", "primary"),
    ("RMB:", "secondary"),
    ("Bil:", "dash"),
    ("E:", "interact"),
    ("Q:", "flare"),
    ("Tab:", "map"),
)

# Sjálfgefin nöfn ef enginn InputManager er til (sama og core/input.default_names)
_FALLBACK = {"move_up": ["w", "up"], "move_down": ["s", "down"], "move_left": ["a", "left"],
             "move_right": ["d", "right"], "primary": ["mouse1"], "secondary": ["mouse3"],
             "dash": ["space"], "flare": ["q"], "interact": ["e"], "map": ["tab"],
             "pause": ["escape"], "confirm": ["return"]}

# Lokayfirferð (V50): "src" er `weakref.ref` á síðasta InputManager (eða None), eins og
# `core/input.py::_ACTIVE`, svo merki teiknað með fyrri leik heldur honum ekki á lífi.
_state = {"src": None, "ver": None, "dev": None, "menu": None}
_render_cache = {}
_label_cache = {}


_ACTIVE_FN = []


def _source():
    if not _ACTIVE_FN:
        from ..core.input import active_input
        _ACTIVE_FN.append(active_input)
    return _ACTIVE_FN[0]()


def _check():
    """Cache hreinsað ef annar InputManager, aðrar bindingar eða annað tæki."""
    src = _source()
    ver = getattr(src, "version", None)
    dev = getattr(src, "device", KBM)
    menu = getattr(src, "menu_mode", False)
    st = _state
    ref = st["src"]
    old = ref() if ref is not None else None
    if (old is not src or (ref is None) != (src is None)
            or st["ver"] != ver or st["dev"] != dev or st["menu"] != menu):
        try:
            new_ref = weakref.ref(src) if src is not None else None
        except TypeError:                      # hlutur sem leyfir ekki weakref (prófhermar)
            new_ref = (lambda s=src: s)
        st["src"], st["ver"], st["dev"], st["menu"] = new_ref, ver, dev, menu
        _render_cache.clear()
        _label_cache.clear()
    return src


def clear_cache():
    _state["src"] = _state["ver"] = _state["dev"] = _state["menu"] = None
    _render_cache.clear()
    _label_cache.clear()


def _names(src, action):
    if src is not None:
        return src.names(action)
    return list(_FALLBACK.get(action, []))


def _key_names():
    table = getattr(strings, "KEY_NAMES", None)
    if table is None:
        from .. import content
        content.ensure_loaded()
        table = getattr(strings, "KEY_NAMES", {})
    return table


def key_label(name, long=False):
    """Heiti eins lykils / músartakka (nafn úr pygame.key.name eða „mouse1“–„mouse5“)."""
    table = _key_names()
    if long and (LONG_PREFIX + name) in table:
        return table[LONG_PREFIX + name]
    if name in table:
        return table[name]
    if len(name) == 1:
        return name.upper()
    return name[:1].upper() + name[1:]


def _pad_names():
    table = getattr(strings, "PAD_NAMES", None)
    if table is None:
        from .. import content
        content.ensure_loaded()
        table = getattr(strings, "PAD_NAMES", {})
    return table


def pad_label(src, action):
    """Heiti hnapps pinnans fyrir aðgerðina (núverandi hamur, svo hinn), eða None."""
    from ..core import pad
    menu = bool(getattr(src, "menu_mode", False))
    tables = (pad.MENU_TABLE, pad.GAME_TABLE) if menu else (pad.GAME_TABLE, pad.MENU_TABLE)
    for table in tables:
        inp = pad.first_input(table, action)
        if inp is not None:
            return _pad_names().get(inp[1], inp[1].upper())
    return None


def _device(src, device):
    if device is not None:
        return device
    return getattr(src, "device", KBM)


def label(action, device=None, upper=False, long=False):
    """Heiti fyrsta lykils aðgerðarinnar (tómt ef hún hefur engan); með pinna heiti
    hnappsins."""
    src = _check()
    key = (action, device, upper, long)
    out = _label_cache.get(key)
    if out is None:
        out = pad_label(src, action) if _device(src, device) == PAD else None
        if out is None:
            names = _names(src, action)
            out = key_label(names[0], long) if names else ""
        if upper:
            out = out.upper()
        _label_cache[key] = out
    return out


def _wasd(src):
    if _device(src, None) == PAD:
        return _pad_names().get("stick", "LS")
    firsts = []
    for action in WASD_ORDER:
        names = _names(src, action)
        firsts.append(names[0] if names else "")
    if all(len(n) == 1 for n in firsts):
        return "".join(n.upper() for n in firsts)
    if sorted(firsts) == sorted(ARROWS):
        return key_label("arrows")
    return "/".join(key_label(n) if n else "" for n in firsts)


def _substitute(text, src):
    for prefix, action in PREFIXES:
        if text.startswith(prefix):
            head = _wasd(src) if action == "wasd" else label(action)
            text = head + ":" + text[len(prefix):]
            break
    if "[" in text:
        for token, actions in TOKENS:
            if token in text:
                text = text.replace(token, "[" + "/".join(label(a) for a in actions) + "]")
    return text


def render(text):
    """Textinn með takkaheitunum sem bindingarnar og tækið gefa (sjá docstring)."""
    if not text or not isinstance(text, str):
        return text
    src = _check()
    out = _render_cache.get(text)
    if out is None:
        out = _substitute(text, src)
        while len(_render_cache) >= CACHE_MAX:      # V50: elsta færslan fer fyrst
            _render_cache.pop(next(iter(_render_cache)))
        _render_cache[text] = out
    return out


__all__ = ["label", "key_label", "render", "clear_cache", "TOKENS", "PREFIXES"]
