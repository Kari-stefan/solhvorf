"""Stýripinni (v3 · V40, skref 2): staðlað skipulag SDL (`pygame._sdl2.controller`).

Aðeins föll sem eru til bæði í pygame 2.6.1 og pygame-ce 2.5.8: `controller.init`,
`Controller(index)`, `get_axis`, `get_button`, `rumble`, `quit`, og atburðirnir
`CONTROLLERDEVICEADDED/REMOVED`, `CONTROLLERAXISMOTION`, `CONTROLLERBUTTONDOWN/UP`.
Innflutningur og hvert kall eru í `try`: leikurinn virkar án pinna og án einingarinnar
(dummy-rekill í headless: enginn pinni).

- Inntök pinnans í `InputManager`: ("c", hnappur), ("t", "lt"/"rt") gikkur yfir 0,5 og
  ("s", átt) vinstri pinni yfir 0,5 (aðeins bundið í valmynd).
- Tvær töflur: `GAME_TABLE` (í leik) og `MENU_TABLE` (í valmynd); `Game` setur
  `input.menu_mode`.
- `assist_target(origin, direction, targets)`: miðunaraðstoð (upplýstur óvinur innan 25°
  frá áttinni og innan 140 px; minnsta horn).
"""

import math

import pygame
from pygame.math import Vector2


try:                                     # til í pygame 2.6.1 og pygame-ce
    from pygame._sdl2 import controller as _controller
except Exception:                        # pragma: no cover - eldra/annað pygame
    _controller = None

AXIS_MAX = 32767.0


def _const(name, default):
    return getattr(pygame, name, default)


# Atburðir (−1: ekki til í þessu pygame, enginn atburður hefur þá tegund)
DEVICE_ADDED = _const("CONTROLLERDEVICEADDED", -1)
DEVICE_REMOVED = _const("CONTROLLERDEVICEREMOVED", -1)
AXIS_MOTION = _const("CONTROLLERAXISMOTION", -1)
BUTTON_DOWN = _const("CONTROLLERBUTTONDOWN", -1)
BUTTON_UP = _const("CONTROLLERBUTTONUP", -1)
PAD_EVENTS = frozenset((DEVICE_ADDED, DEVICE_REMOVED, AXIS_MOTION, BUTTON_DOWN, BUTTON_UP))

# Ásar (staðlað skipulag SDL)
AXIS_LX = _const("CONTROLLER_AXIS_LEFTX", 0)
AXIS_LY = _const("CONTROLLER_AXIS_LEFTY", 1)
AXIS_RX = _const("CONTROLLER_AXIS_RIGHTX", 2)
AXIS_RY = _const("CONTROLLER_AXIS_RIGHTY", 3)
AXIS_LT = _const("CONTROLLER_AXIS_TRIGGERLEFT", 4)
AXIS_RT = _const("CONTROLLER_AXIS_TRIGGERRIGHT", 5)
TRIGGER_AXES = {AXIS_LT: "lt", AXIS_RT: "rt"}

# Hnappar → nöfn
BUTTON_NAMES = {
    _const("CONTROLLER_BUTTON_A", 0): "a",
    _const("CONTROLLER_BUTTON_B", 1): "b",
    _const("CONTROLLER_BUTTON_X", 2): "x",
    _const("CONTROLLER_BUTTON_Y", 3): "y",
    _const("CONTROLLER_BUTTON_BACK", 4): "back",
    _const("CONTROLLER_BUTTON_START", 6): "start",
    _const("CONTROLLER_BUTTON_LEFTSHOULDER", 9): "lb",
    _const("CONTROLLER_BUTTON_RIGHTSHOULDER", 10): "rb",
    _const("CONTROLLER_BUTTON_DPAD_UP", 11): "dpad_up",
    _const("CONTROLLER_BUTTON_DPAD_DOWN", 12): "dpad_down",
    _const("CONTROLLER_BUTTON_DPAD_LEFT", 13): "dpad_left",
    _const("CONTROLLER_BUTTON_DPAD_RIGHT", 14): "dpad_right",
}
BUTTON_CODES = {name: code for code, name in BUTTON_NAMES.items()}

MOVES = ("move_up", "move_down", "move_left", "move_right")
DIRS = ("up", "down", "left", "right")
_DPAD = {("c", "dpad_" + d): (m,) for d, m in zip(DIRS, MOVES)}
_STICK = {("s", d): (m,) for d, m in zip(DIRS, MOVES)}

# Sjálfgefið skipulag (pakkalýsingin): inntak → aðgerðir
GAME_TABLE = {
    ("c", "a"): ("dash",), ("c", "lb"): ("dash",),
    ("c", "b"): ("flare",), ("c", "rb"): ("flare",),
    ("c", "x"): ("interact",),
    ("t", "lt"): ("secondary",), ("c", "y"): ("secondary",),
    ("t", "rt"): ("primary",),
    ("c", "back"): ("map",),
    ("c", "start"): ("pause",),
    **_DPAD,
}
MENU_TABLE = {
    ("c", "a"): ("confirm",),
    ("c", "b"): ("pause",), ("c", "start"): ("pause",),
    ("c", "x"): ("interact",),
    ("c", "lb"): ("tab_prev",), ("c", "rb"): ("tab_next",),
    **_DPAD,
    **_STICK,
}
PAD_KINDS = ("c", "t", "s")


# Sjálfgildi (sömu tölur og efnispakkinn v40_controls skráir í config.CONTROLS; einingin
# flytur pakkann ekki inn, svo efnisskráin hlaðist aðeins á sínum tíma)
DEFAULTS = {
    "aim_distance": 72, "aim_deadzone": 0.30, "menu_threshold": 0.5,
    "repeat_first_ms": 350, "repeat_ms": 120, "trigger_threshold": 0.5,
    "mouse_switch_px": 2, "assist_angle": 25, "assist_range": 140,
    "arrow_dist": 30, "arrow_dirs": 16, "deadzone_range": (0.10, 0.40),
}


def spec(key):
    """Tala úr config.CONTROLS (efnispakkinn), annars DEFAULTS."""
    from .. import config
    table = getattr(config, "CONTROLS", None) or {}
    return table.get(key, DEFAULTS[key])


def table_inputs(table):
    """{aðgerð: mengi inntaka} úr töflu inntak → aðgerðir."""
    out = {}
    for inp, actions in table.items():
        for action in actions:
            out.setdefault(action, set()).add(inp)
    return out


def first_input(table, action):
    """Fyrsta inntak töflunnar sem gefur aðgerðina (röð töflunnar), eða None."""
    for inp, actions in table.items():
        if action in actions:
            return inp
    return None


# ── Tæki ──────────────────────────────────────────
_STATE = {"init": False}


def init():
    """controller.init() einu sinni (í try); False ef einingin er ekki til eða brást."""
    if _controller is None:
        return False
    if _STATE["init"]:
        return True
    try:
        _controller.init()
    except Exception:
        return False
    _STATE["init"] = True
    return True


def open_controller(device_index):
    """Controller(device_index), eða None ef það tekst ekki."""
    if _controller is None or not init():
        return None
    try:
        return _controller.Controller(int(device_index))
    except Exception:
        return None


def close_controller(pad):
    if pad is None:
        return
    try:
        pad.quit()
    except Exception:
        pass


def rumble(pad, strength, ms):
    """Controller.rumble(lágt, hátt, ms) í try; True ef kallið tókst."""
    if pad is None or strength <= 0 or ms <= 0:
        return False
    s = max(0.0, min(1.0, float(strength)))
    try:
        pad.rumble(s, s, int(ms))
    except Exception:
        return False
    return True


def axis_value(raw):
    """Gildi áss −1..1 (atburðurinn gefur −32768..32767)."""
    return max(-1.0, min(1.0, float(raw) / AXIS_MAX))


# ── Hamur ─────────────────────────────────────────
def play_mode(game):
    """True ef leikurinn tekur við inntaki leiks (RunState, eða HubState án spjalds, efst;
    sama regla og bendill V09); annars valmynd (`input.menu_mode = not play_mode(game)`)."""
    from ..states.hub import HubState
    from ..states.run import RunState
    top = getattr(getattr(game, "stack", None), "top", None)
    if isinstance(top, RunState):
        return True
    return isinstance(top, HubState) and getattr(top, "panel", None) is None


# ── Aftenging ─────────────────────────────────────
def dispatch_focus_lost(game):
    """Fáninn `input.focus_lost` (virki pinninn aftengdist): efsti skjárinn fær sama boð og
    þegar glugginn missir fókus (V09, `on_focus_lost`), svo runið pásast. Game kallar á
    þetta á eftir inntaki rammans (bútur í game.py); True ef fáninn var uppi."""
    inp = getattr(game, "input", None)
    if inp is None or not getattr(inp, "focus_lost", False):
        return False
    inp.focus_lost = False
    top = getattr(getattr(game, "stack", None), "top", None)
    hook = getattr(top, "on_focus_lost", None)
    if callable(hook):
        hook()
    return True


# ── Miðunaraðstoð ─────────────────────────────────
def assist_target(origin, direction, targets, angle_deg=None, reach=None):
    """Upplýstur, lifandi óvinur innan `angle_deg` frá `direction` og innan `reach` px frá
    `origin` með minnst horn, eða None. `targets`: hlutir með pos, lit og dead."""
    if angle_deg is None:
        angle_deg = spec("assist_angle")
    if reach is None:
        reach = spec("assist_range")
    d = Vector2(direction)
    if d.length_squared() <= 0:
        return None
    d = d.normalize()
    cos_max = math.cos(math.radians(angle_deg))
    r2 = reach * reach
    best, best_cos = None, -2.0
    for t in targets:
        if t is None or getattr(t, "dead", False) or not getattr(t, "lit", False):
            continue
        v = Vector2(t.pos) - Vector2(origin)
        dist2 = v.length_squared()
        if dist2 <= 0 or dist2 > r2:
            continue
        c = v.dot(d) / math.sqrt(dist2)
        if c >= cos_max and c > best_cos:
            best, best_cos = t, c
    return best


def assist_aim(player, enemies, boss=None):
    """Miðið á upplýstan óvin (assist_target frá player.pos í átt player.aim), eða None."""
    d = Vector2(player.aim) - Vector2(player.pos)
    targets = list(enemies)
    if boss is not None and boss not in targets:
        targets.append(boss)
    target = assist_target(player.pos, d, targets)
    return None if target is None else Vector2(target.pos)


__all__ = ["GAME_TABLE", "MENU_TABLE", "BUTTON_NAMES", "BUTTON_CODES", "PAD_EVENTS",
           "init", "open_controller", "close_controller", "rumble", "assist_target",
           "dispatch_focus_lost", "assist_aim", "play_mode"]
