"""Viðbætur (áfangi 2, POLISH.md kafli 2): sjálfstæðar einingar sem RunState hýsir.

Hver eining í solhvorf/addons/ flytur út einn klasa undir nafninu ADDON (undirklasa
Addon). Einingar sem byrja á „_“ eru hjálpareiningar og eru ekki skoðaðar.
discover() finnur klasana og raðar eftir (order, nafni einingar); select() takmarkar
hverjar eru notaðar (--no-addons og --addons A,B). AddonHost býr til eitt tilvik af
hverri viðbót per RunState og kallar á krókana í röð.

Villur í viðbótum eru ekki gleyptar: enginn try/except utan um krókana.
"""

import importlib
import inspect
import pkgutil


class Addon:
    order = 100                               # röð viðbóta (lægri fyrst; svo eftir nafni einingar)

    def __init__(self, run):
        self.run = run

    def on_enter(self):
        pass

    def on_floor(self):
        pass

    def on_exit(self):
        pass

    def update(self, dt):
        pass

    def update_always(self, dt):
        pass

    def modify_stat(self, name, value):
        return value

    def add_lights(self, lightmap):
        pass

    def bake_floor(self, surf):
        pass

    def draw_floor(self, surf, cam, alpha):
        pass

    def draw_over(self, surf, cam, alpha):
        pass

    def draw_emissive(self, surf, cam, alpha):
        pass

    def draw_screen(self, surf):
        pass


HOOKS = ("on_enter", "on_floor", "on_exit", "update", "update_always", "modify_stat",
         "add_lights", "bake_floor", "draw_floor", "draw_over", "draw_emissive",
         "draw_screen")

_selected = None                # None = allar; tuple af einingarnöfnum annars
_names = {}                     # klasi -> nafn einingar (fyllt af discover)


def addon_name(cls):
    """Nafn einingarinnar sem flytur klasann út (síðasti hluti __module__ ef óþekkt)."""
    name = _names.get(cls)
    if name is None:
        name = cls.__module__.rsplit(".", 1)[-1]
    return name


def _package_modules():
    for info in pkgutil.iter_modules(__path__):
        if info.name.startswith("_"):
            continue
        yield info.name, importlib.import_module(f"{__name__}.{info.name}")


def discover(modules=None) -> list:
    """Allir ADDON-klasar (undirklasar Addon) eininganna í solhvorf/addons/, raðað eftir
    (order, nafni einingar). `modules` (aðeins próf): listi af (nafn, eining) í stað
    þess að leita í möppunni."""
    found = []
    source = _package_modules() if modules is None else modules
    for name, module in source:
        if name.startswith("_"):
            continue
        cls = getattr(module, "ADDON", None)
        if not (inspect.isclass(cls) and issubclass(cls, Addon) and cls is not Addon):
            continue
        _names[cls] = name
        found.append((cls.order, name, cls))
    found.sort(key=lambda t: (t[0], t[1]))
    return [cls for _, _, cls in found]


def select(names):
    """None = allar viðbætur (sjálfgefið); [] eða () = engar; listi = aðeins þær einingar."""
    global _selected
    _selected = None if names is None else tuple(names)


def selected():
    """Núverandi val: None (allar) eða tuple af einingarnöfnum."""
    return _selected


class AddonHost:
    """Eitt tilvik af hverri viðbót fyrir einn RunState; krókarnir kalla á þær í röð."""

    def __init__(self, run, classes=None):
        self.run = run
        if classes is None:
            classes = discover()
            if _selected is not None:
                classes = [c for c in classes if addon_name(c) in _selected]
        self.addons = [cls(run) for cls in classes]
        self._by_name = {}
        for addon in self.addons:
            self._by_name.setdefault(addon_name(type(addon)), addon)
        # Aðeins viðbætur sem yfirskrifa krókinn eru kallaðar (tómar lykkjur annars).
        self._hooks = {}
        for hook in HOOKS:
            base = getattr(Addon, hook)
            self._hooks[hook] = tuple(
                getattr(a, hook) for a in self.addons
                if hook in vars(a) or getattr(type(a), hook) is not base)

    def get(self, name):
        return self._by_name.get(name)

    def __len__(self):
        return len(self.addons)

    def __bool__(self):
        return True

    # ── Krókar ────────────────────────────────────
    def on_enter(self):
        for f in self._hooks["on_enter"]:
            f()

    def on_floor(self):
        for f in self._hooks["on_floor"]:
            f()

    def on_exit(self):
        for f in self._hooks["on_exit"]:
            f()

    def update(self, dt):
        for f in self._hooks["update"]:
            f(dt)

    def update_always(self, dt):
        for f in self._hooks["update_always"]:
            f(dt)

    def modify_stat(self, name, value):
        for f in self._hooks["modify_stat"]:
            value = f(name, value)
        return value

    def add_lights(self, lightmap):
        for f in self._hooks["add_lights"]:
            f(lightmap)

    def bake_floor(self, surf):
        for f in self._hooks["bake_floor"]:
            f(surf)

    def draw_floor(self, surf, cam, alpha):
        for f in self._hooks["draw_floor"]:
            f(surf, cam, alpha)

    def draw_over(self, surf, cam, alpha):
        for f in self._hooks["draw_over"]:
            f(surf, cam, alpha)

    def draw_emissive(self, surf, cam, alpha):
        for f in self._hooks["draw_emissive"]:
            f(surf, cam, alpha)

    def draw_screen(self, surf):
        for f in self._hooks["draw_screen"]:
            f(surf)
