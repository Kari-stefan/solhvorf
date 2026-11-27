"""HubFeature (v3 · V21): einingar sem bæta hlutum og spjöldum í baðstofuna.

Sama mynstur og `solhvorf/addons/`: hver eining í `solhvorf/hub_features/` flytur út
einn klasa undir nafninu FEATURE (undirklasa HubFeature); einingar sem byrja á „_“ eru
hjálpareiningar. `discover()` raðar klösunum eftir (order, nafni einingar).
`HubState(game, features=None)` býr til eitt tilvik af hverri (`features` í prófum:
listi af klösum eða tilvikum; [] = engin). Engin eining fylgir V21: baðstofan er bæti
fyrir bæti óbreytt án þeirra. V26, V36, V38 og V43 byggja á þessu.

Krókar (allir valkvæðir; aðeins virkar einingar, `active()`, eru kallaðar):
  props() → [HubProp]      hlutir með [E] (bætast í hub.props í enter)
  room_key()                bætist í HubRoom.progress_key(): breyting bakar herbergið aftur
  bake_room(surf, assets)   teiknar á kyrrstæðu mynd herbergisins (hnit: hub.room.xy(x, y))
  add_lights(lm)            ljós í LightMap baðstofunnar
  update(dt)
  draw_over(surf, cam, alpha), draw_emissive(surf, cam, alpha)   teiknilög heimsins
  draw_screen(surf)         ofan á skjáinn (1280 × 720), á undan spjöldum
  panel_id                  auðkenni eigin spjalds (None: ekkert); hub.open_panel(panel_id)
  handle_panel_input(inp), draw_panel(surf), on_panel_open(), on_panel_close()
  draw_panel_overlay(panel_id, surf)   ofan á spjöldin "amma" og "weapons"

SLOTS: fastir staðir í baðstofunni (heimshnit í px) fyrir hluti sem koma síðar, svo
pakkarnir velji ekki eigin hnit. Staður með [E] ("interact": True) er `HubProp.pos`
(HUB["interact_radius"] 22); allir eru minnst 20 px hver frá öðrum og frá Ömmu, vopnakistunni,
dyrunum, eldstæðinu og upphafsstað Sunnu, og á gólfi sem Sunna nær (miðja hennar innan
x 21–299, y 21–171).
"""

import importlib
import inspect
import pkgutil


class HubFeature:
    order = 100                     # röð eininga (lægri fyrst; svo eftir nafni einingar)
    panel_id = None                 # eigið spjald (None: ekkert)

    def __init__(self, hub):
        self.hub = hub

    def active(self):
        return True

    def props(self):
        return []

    def room_key(self):
        return None

    def bake_room(self, surf, assets):
        pass

    def add_lights(self, lightmap):
        pass

    def update(self, dt):
        pass

    def draw_over(self, surf, cam, alpha):
        pass

    def draw_emissive(self, surf, cam, alpha):
        pass

    def draw_screen(self, surf):
        pass

    def handle_panel_input(self, inp):
        pass

    def draw_panel(self, surf):
        pass

    def draw_panel_overlay(self, panel_id, surf):
        pass

    def on_panel_open(self):
        pass

    def on_panel_close(self):
        pass


# ── Reitirnir (PLAN-V3.md, V21; heimshnit í px) ──
SLOTS = {
    # V26: sunnan við kertisenda borðsins (TABLE_POS (279, 84), CANDLE_POS (296, 85))
    "kertin": {"pack": "V26", "interact": True, "pos": (297, 106)},
    # V43: vestan við borðið, við askinn (ASKUR_POS (283, 86))
    "nesti": {"pack": "V43", "interact": True, "pos": (270, 88)},
    # V43: böggull nestis á borðinu milli asks og kertis; aðeins teikning, mest 5 × 5 px
    "bogull": {"pack": "V43", "interact": False, "topleft": (290, 88), "max_size": (5, 5)},
    # V43: við rokkinn (ROKKUR_POS (19, 17))
    "rokkur": {"pack": "V43", "interact": True, "pos": (27, 28)},
    # V38: á gólfinu undir hægri hluta hillunnar (SHELF_POS (22, −13))
    "sagnakver": {"pack": "V38", "interact": True, "pos": (50, 24)},
    # V38: glóð hillunnar meðan nýtt er í kverinu; aðeins teikning (x 22–56, y −13–9)
    "hilla": {"pack": "V38", "interact": False, "rect": (22, -13, 34, 22)},
    # V36: talblaðra Ömmu; neðri brún 4 px ofan við höfuð hennar, miðjuð á x 72, klemmd
    # innan x 16–304; aðeins teikning (E við Ömmu opnar áfram spjaldið)
    "bladra": {"pack": "V36", "interact": False, "center_x": 72, "gap": 4,
               "clamp_x": (16, 304)},
    # V36 og V26: glugginn (WINDOW_POS (82, −14), 28 × 18); aðeins teikning
    "gluggi": {"pack": "V36, V26", "interact": False, "rect": (82, -14, 28, 18)},
}
SLOT_MIN_GAP = 20                   # px milli [E]-staða (og frá stöðunum fimm sem eru til)
REACH_X = (21, 299)                 # miðja Sunnu nær þessu
REACH_Y = (21, 171)

_names = {}                         # klasi -> nafn einingar (fyllt af discover)


def feature_name(cls):
    name = _names.get(cls)
    if name is None:
        name = cls.__module__.rsplit(".", 1)[-1]
    return name


def _package_modules():
    for info in pkgutil.iter_modules(__path__):
        if info.name.startswith("_"):
            continue
        yield info.name, importlib.import_module(f"{__name__}.{info.name}")


def discover(modules=None):
    """Allir FEATURE-klasar (undirklasar HubFeature) eininganna í solhvorf/hub_features/,
    raðað eftir (order, nafni einingar). `modules` (aðeins próf): listi af (nafn,
    eining)."""
    found = []
    source = _package_modules() if modules is None else modules
    for name, module in source:
        if name.startswith("_"):
            continue
        cls = getattr(module, "FEATURE", None)
        if not (inspect.isclass(cls) and issubclass(cls, HubFeature) and cls is not HubFeature):
            continue
        _names[cls] = name
        found.append((cls.order, name, cls))
    found.sort(key=lambda t: (t[0], t[1]))
    return [cls for _, _, cls in found]


def build(hub, features=None):
    """Tilvik eininganna fyrir HubState: features=None → discover(); annars listi af
    klösum (búin til með hub) eða tilvikum (hub sett á þau)."""
    if features is None:
        features = discover()
    out = []
    for item in features:
        if inspect.isclass(item):
            out.append(item(hub))
        else:
            item.hub = hub
            out.append(item)
    return out
