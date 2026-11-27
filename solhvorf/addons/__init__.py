"""Viðbætur (áfangi 2, POLISH.md kafli 2): sjálfstæðar einingar sem RunState hýsir.

Hver eining í solhvorf/addons/ flytur út einn klasa undir nafninu ADDON (undirklasa
Addon). Einingar sem byrja á „_“ eru hjálpareiningar og eru ekki skoðaðar.
discover() finnur klasana og raðar eftir (order, nafni einingar); select() takmarkar
hverjar eru notaðar (--no-addons og --addons A,B). AddonHost býr til eitt tilvik af
hverri viðbót per RunState og kallar á krókana í röð.

Villur í viðbótum eru ekki gleyptar nema í varnarham (v3 · V18): `AddonHost(guard=True)`, sem
`Game.play()` kveikir á (`game.addon_guard`); próf, --smoke og senur keyra án hans.
"""

import importlib
import inspect
import logging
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
# v3 · V18: viðbót sem yfirskrifar AÐEINS þessa króka er „sjónræn“ (tilkynningin
# addon_off_visual þegar hún slekkur á sér); aðrar hafa áhrif á spilun (addon_off).
VISUAL_HOOKS = frozenset(("add_lights", "bake_floor", "draw_floor", "draw_over",
                          "draw_emissive", "draw_screen"))
NOTICE_OFF_VISUAL = "addon_off_visual"      # strings.TOAST[... + "_title" / "_body"]
NOTICE_OFF = "addon_off"
_LOG = logging.getLogger("solhvorf.addons")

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


def overridden_hooks(addon):
    """v3 · V18: krókarnir sem viðbótin yfirskrifar (sama regla og AddonHost notar)."""
    own = vars(addon) if hasattr(addon, "__dict__") else {}
    return frozenset(h for h in HOOKS
                     if h in own or getattr(type(addon), h) is not getattr(Addon, h))


def is_visual(addon):
    """v3 · V18: True ef viðbótin yfirskrifar aðeins króka í VISUAL_HOOKS."""
    hooks = overridden_hooks(addon)
    return bool(hooks) and hooks <= VISUAL_HOOKS


class AddonHost:
    """Eitt tilvik af hverri viðbót fyrir einn RunState; krókarnir kalla á þær í röð.

    v3 · V18: `guard` (None → `run.game.addon_guard`, ósatt ef enginn game). Ósatt:
    krókarnir eins og áður, villur ganga áfram. Satt: hvert kall í try; viðbót sem kastar
    er tekin úr ÖLLUM krókum (og úr `addons` og `get`) það sem eftir er runs, nafnið fer
    í `disabled`, ein færsla í log „solhvorf.addons“ og tilkynningin addon_off_visual
    (sjónræn, is_visual) eða addon_off. modify_stat sem kastar skilar gildinu óbreyttu."""

    def __init__(self, run, classes=None, guard=None):
        self.run = run
        if guard is None:
            guard = getattr(getattr(run, "game", None), "addon_guard", False) is True
        self.guard = bool(guard)
        self.disabled = []              # v3 · V18: nöfn viðbóta sem slökktu á sér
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

    # ── Varnarhamur (v3 · V18) ────────────────────
    def _guarded(self, hook, *args):
        for f in self._hooks[hook]:
            try:
                f(*args)
            except Exception as exc:
                self._fail(hook, f, exc)

    def _owner(self, hook, f):
        """Viðbótin sem á krókfallið f (bundin aðferð; annars leitað í self.addons)."""
        owner = getattr(f, "__self__", None)
        if any(a is owner for a in self.addons):
            return owner
        for addon in self.addons:
            if getattr(addon, hook, None) == f:
                return addon
        return None

    def _fail(self, hook, f, exc):
        addon = self._owner(hook, f)
        if addon is not None:
            name = addon_name(type(addon))
        else:
            name = getattr(f, "__qualname__", None) or repr(f)
        visual = addon is not None and is_visual(addon)
        for key, fs in self._hooks.items():
            self._hooks[key] = tuple(
                g for g in fs
                if g is not f and (addon is None or getattr(g, "__self__", None) is not addon))
        if addon is not None:
            self.addons = [a for a in self.addons if a is not addon]
            self._by_name = {k: v for k, v in self._by_name.items() if v is not addon}
        if name not in self.disabled:
            self.disabled.append(name)
        _LOG.exception("Viðbótin %s brást í %s og er óvirk það sem eftir er runs",
                       name, hook, exc_info=exc)
        notify = getattr(getattr(self.run, "game", None), "notify", None)
        if callable(notify):
            try:
                notify(NOTICE_OFF_VISUAL if visual else NOTICE_OFF, name=name)
            except Exception:           # tilkynningin má ekki fella bardagann heldur
                pass

    # ── Krókar ────────────────────────────────────
    def on_enter(self):
        if self.guard:
            return self._guarded("on_enter")
        for f in self._hooks["on_enter"]:
            f()

    def on_floor(self):
        if self.guard:
            return self._guarded("on_floor")
        for f in self._hooks["on_floor"]:
            f()

    def on_exit(self):
        if self.guard:
            return self._guarded("on_exit")
        for f in self._hooks["on_exit"]:
            f()

    def update(self, dt):
        if self.guard:
            return self._guarded("update", dt)
        for f in self._hooks["update"]:
            f(dt)

    def update_always(self, dt):
        if self.guard:
            return self._guarded("update_always", dt)
        for f in self._hooks["update_always"]:
            f(dt)

    def modify_stat(self, name, value):
        if self.guard:
            for f in self._hooks["modify_stat"]:
                try:
                    value = f(name, value)
                except Exception as exc:        # gildið óbreytt frá þessari viðbót
                    self._fail("modify_stat", f, exc)
            return value
        for f in self._hooks["modify_stat"]:
            value = f(name, value)
        return value

    def add_lights(self, lightmap):
        if self.guard:
            return self._guarded("add_lights", lightmap)
        for f in self._hooks["add_lights"]:
            f(lightmap)

    def bake_floor(self, surf):
        if self.guard:
            return self._guarded("bake_floor", surf)
        for f in self._hooks["bake_floor"]:
            f(surf)

    def draw_floor(self, surf, cam, alpha):
        if self.guard:
            return self._guarded("draw_floor", surf, cam, alpha)
        for f in self._hooks["draw_floor"]:
            f(surf, cam, alpha)

    def draw_over(self, surf, cam, alpha):
        if self.guard:
            return self._guarded("draw_over", surf, cam, alpha)
        for f in self._hooks["draw_over"]:
            f(surf, cam, alpha)

    def draw_emissive(self, surf, cam, alpha):
        if self.guard:
            return self._guarded("draw_emissive", surf, cam, alpha)
        for f in self._hooks["draw_emissive"]:
            f(surf, cam, alpha)

    def draw_screen(self, surf):
        if self.guard:
            return self._guarded("draw_screen", surf)
        for f in self._hooks["draw_screen"]:
            f(surf)
