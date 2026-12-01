"""InputManager: eini staðurinn sem les lykla og mús (kafli 7).

Atburðadrifinn: heldur sjálfur utan um hvaða lyklar eru niðri út frá
KEYDOWN/KEYUP og les hvorki pygame.key.get_pressed() né
pygame.mouse.get_pos(), svo smoke-bot og próf geti matað hann með
tilbúnum pygame.event.Event.

Input buffer (kafli 7): árás, Dash, Blossi og E eru geymd í
PLAYER["input_buffer_ms"] eftir að ýtt var og framkvæmd um leið og hægt er.

v3 · V19: örvatakkarnir eru AUKABINDINGAR hreyfiaðgerðanna (EXTRA_BINDINGS), bætt aftan
við bindingarnar úr KEYS; KEYS sjálft og KEYS[...][0] eru óbreytt (smoke og V17 nota
áfram W/A/S/D). `wheel` er summa MOUSEWHEEL.y í rammanum (núllstillt í begin_frame).

v3 · V40 (skref 1, inntakslag v2): öll inntök í einni töflu `_bind: {(tegund, kóði):
[aðgerðir]}` („k“ lykill, „m“ mús; „c“ og „t“ bætast við í skrefi 2) og `_actions_for` er
uppfletting. Bindingarnar eru nöfn (`pygame.key.name`, „mouse1“–„mouse5“) í `_names`;
ellefu aðgerðir (REBINDABLE) má færa, tvo lykla á hverja: `rebind`, `reset_bindings`,
`bindings`, `changed_bindings` (það sem fer í vistun), `load_bindings(controls)`.
`typed_keys()` skilar hráum lyklainntökum rammans. `confirm` (Enter og Bil) er ekki
færanleg. `version` hækkar við hverja breytingu (ui/keylabels.py).

v3 · V40 (skref 2, stýripinni; core/pad.py): inntök pinnans ("c" hnappur, "t" gikkur, "s"
vinstri pinni í valmynd) í tveimur töflum (`pad.GAME_TABLE` / `pad.MENU_TABLE`) eftir
`menu_mode` (Game setur). `device` er "kbm" eða "pad" eftir síðasta inntaki; skipti
hækka `version` og senda `input_device_changed` á `bus` (Game.events). Aftenging virka
pinnans sleppir inntökum hans, setur `focus_lost` (Game: `pad.dispatch_focus_lost`) og sendir
`input_device_removed` á `bus`. `move_vector()`: lyklar eða kross, annars einingarvigur
vinstri pinna (dauðsvæði `deadzone`). `aim_world(cam, origin)`: með pinna `origin` + átt
× 72 px (hægri pinni, síðasta hreyfiátt eða snúningur Sunnu). Í valmynd endurtekur
pinni / kross `move_*` eftir 350 ms og svo á 120 ms fresti.
"""

import weakref

import pygame
from pygame.math import Vector2

from ..config import KEYS, PLAYER, SCALE
from . import pad as _pad

DEBUG_KEYS = {"debug_fps": "f3", "debug_skip_room": "f5", "debug_reveal": "f6",
              "debug_oil": "f7", "debug_spawn": "f8", "debug_rune": "f9", "debug_boss": "f10"}
MOUSE_ACTIONS = {1: "primary", 3: "secondary"}          # vinstri og hægri músartakki
BUFFERED_ACTIONS = ("primary", "secondary", "dash", "flare", "interact")
# ── V19 ── örvatakkar virka alls staðar: aukabindingar á eftir KEYS (KEYS óbreytt)
EXTRA_BINDINGS = {"move_up": ["up"], "move_down": ["down"], "move_left": ["left"],
                  "move_right": ["right"]}

# ── V40 ── færanlegar aðgerðir (röð línanna á flipanum „Stýring“), tveir lyklar á hverja
REBINDABLE = ("move_up", "move_down", "move_left", "move_right", "primary", "secondary",
              "dash", "flare", "interact", "map", "pause")
SLOTS = 2
# Lyklar sem víxla stillingu hvar sem er (Game.GLOBAL_TOGGLES) og debug: ekki bindanlegir
RESERVED_ACTIONS = ("fullscreen", "mute")
# Músartakkar: nafn ↔ takki pygame. 4 og 5 eru hjólið í pygame 2 (ekki bindanleg);
# hliðartakkarnir X1 / X2 (6 / 7) heita „mouse4“ / „mouse5“.
MOUSE_NAMES = {1: "mouse1", 2: "mouse2", 3: "mouse3", 6: "mouse4", 7: "mouse5"}
MOUSE_BUTTONS = {name: button for button, name in MOUSE_NAMES.items()}

# Lyklar Shift (fyrir F7 + Shift).
_SHIFT_KEYS = (pygame.K_LSHIFT, pygame.K_RSHIFT)
# Glugginn missir fókus eða er lágmarkaður (v3 · V09): öllum lyklum og tökkum sleppt.
_RELEASE_ALL_EVENTS = (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED)

_ACTIVE = [None]                         # ── V40 ── síðasti InputManager (ui/keylabels.py)
# Minni (bylgja 8): `_ACTIVE` geymir `weakref.ref`, svo síðasti InputManager (og `bus`, þ.e.
# Game.events og þar með leikurinn) lifi ekki eftir að eigandinn er farinn. Sé hann farinn
# skilar `active_input` einum sameiginlegum InputManager með sjálfgefnum bindingum (`_SPARE`),
# eins og sá sem var síðast búinn til og hent (t.d. `InputManager()` í prófum) hefði gert.
_SPARE = [None]


def active_input():
    """── V40 ── InputManager sem var síðast búinn til (Game.input), eða None."""
    ref = _ACTIVE[0]
    if ref is None:
        return None
    inp = ref()
    if inp is None:
        inp = _SPARE[0]
        if inp is None:
            inp = InputManager()            # sjálfgefnar bindingar, engin bus
            _SPARE[0] = inp
        _ACTIVE[0] = ref                    # aukamaðurinn tekur ekki sætið
    return inp


def name_to_input(name):
    """("k", kóði) eða ("m", takki) fyrir nafn lykils / músartakka; None ef ógilt."""
    if not isinstance(name, str) or not name:
        return None
    button = MOUSE_BUTTONS.get(name)
    if button is not None:
        return ("m", button)
    try:
        return ("k", pygame.key.key_code(name))
    except (ValueError, pygame.error):
        return None


def input_to_name(inp):
    """Nafn inntaks ("k"/"m"), eða None (hjól, óþekktur lykill)."""
    kind, code = inp
    if kind == "m":
        return MOUSE_NAMES.get(code)
    if kind == "k":
        try:
            name = pygame.key.name(code)
        except (ValueError, pygame.error):
            return None
        return name or None
    return None


def default_names():
    """{aðgerð: [nöfn]} sjálfgefinna bindinga: KEYS, örvarnar (V19), debug og músin."""
    names = {action: list(keys) for action, keys in KEYS.items()}
    for action, extra in EXTRA_BINDINGS.items():        # ── V19 ── á eftir KEYS
        current = names.setdefault(action, [])
        for name in extra:
            if name not in current:
                current.append(name)
    for action, name in DEBUG_KEYS.items():
        names[action] = [name]
    for button, action in MOUSE_ACTIONS.items():
        names.setdefault(action, []).append(MOUSE_NAMES[button])
    return names


class InputManager:
    def __init__(self):
        self._defaults = default_names()
        self._names = {a: list(n) for a, n in self._defaults.items()}
        self._bind = {}             # (tegund, kóði) -> [aðgerðir]
        self._inputs = {}           # aðgerð -> mengi inntaka
        self.version = 0            # hækkar við hverja breytingu bindinga eða tækis
        self.device = "kbm"         # ── V40 ── "kbm" / "pad" (skref 2)
        self._typed = []            # hrá inntök sem fóru niður í rammanum (í röð)
        self._rebuild()
        _ACTIVE[0] = weakref.ref(self)
        # ── V40 (skref 2) ── stýripinni
        self.bus = None             # Game.events (bútur í game.py); None: engir atburðir
        self._menu_mode = False
        self._pad_tables = (_pad.GAME_TABLE, _pad.MENU_TABLE)
        self._pad_inputs = (_pad.table_inputs(_pad.GAME_TABLE),
                            _pad.table_inputs(_pad.MENU_TABLE))
        self.pad = None             # opinn Controller (sá sem síðast tengdist)
        self.pad_connected = False
        self._pad_id = None         # instance_id pinnans sem síðast var notaður
        self._axes = [0.0] * 6
        self._pad_down = set()      # inntök pinnans sem eru niðri
        self._repeat = {}           # aðgerð -> [ms haldið, næsta endurtekning] (valmynd)
        self._last_move = Vector2()
        self.aim_dir = Vector2(1, 0)
        self.focus_lost = False     # pinninn var aftengdur (fáni; RunState pásar)
        self.deadzone = 0.25        # controls.deadzone
        self.vibration = 1.0        # controls.vibration
        self.aim_assist = True      # controls.aim_assist
        _pad.init()

        self._mouse_pos = (0, 0)
        # Ákvörðun C (samsetning bylgju 2): músin hefur hreyfst eða verið smellt (hver
        # ný staða músar, líka bein stilling mouse_pos); RunState núllar við upphaf runs.
        self.mouse_used = False
        self._down = set()          # inntök sem eru niðri: ("k", kóði) / ("m", takki)
        self._pressed = set()       # aðgerðir sem fóru niður í þessum ramma
        self._released = set()      # aðgerðir sem fóru upp í þessum ramma
        self._buffer = {}           # aðgerð -> ms eftir
        self.wheel = 0              # ── V19 ── summa MOUSEWHEEL.y í rammanum (+ = upp)

    @property
    def mouse_pos(self):
        return self._mouse_pos

    @mouse_pos.setter
    def mouse_pos(self, pos):
        """Ný staða músar (MOUSEMOTION, MOUSEBUTTONDOWN/UP eða bein stilling): mouse_used."""
        self._mouse_pos = pos
        self.mouse_used = True

    # ── Bindingar (V40) ───────────────────────────
    def _rebuild(self):
        """`_bind` og `_inputs` úr `_names`."""
        bind, inputs = {}, {}
        for action, keys in self._names.items():
            inputs.setdefault(action, set())
            for name in keys:
                inp = name_to_input(name)
                if inp is None:
                    continue
                acts = bind.setdefault(inp, [])
                if action not in acts:
                    acts.append(action)
                inputs[action].add(inp)
        self._bind = bind
        self._inputs = inputs
        self.version += 1

    @staticmethod
    def _slots(names):
        out = list(names[:SLOTS])
        return out + [None] * (SLOTS - len(out))

    def reserved_names(self):
        """Nöfn sem má ekki binda: lyklar fullscreen, mute og debug."""
        out = set()
        for action in RESERVED_ACTIONS:
            out.update(self._defaults.get(action, ()))
        out.update(DEBUG_KEYS.values())
        return out

    def bindable(self, name):
        return name_to_input(name) is not None and name not in self.reserved_names()

    def rebind(self, action, name, slot=0):
        """Lykillinn `name` á sæti `slot` (0/1) aðgerðarinnar `action`. Sé hann bundinn
        annarri færanlegri aðgerð víxlast hann við hana: sú fær gamla lykilinn í sama
        sæti (væri hún annars lyklalaus er hætt við). True ef bindingin stendur."""
        if action not in REBINDABLE or slot not in range(SLOTS) or not self.bindable(name):
            return False
        cur = self._slots(self._names.get(action, []))
        if cur[slot] == name:
            return True
        old = cur[slot]
        holder = None
        for other in REBINDABLE:
            slots = self._slots(self._names.get(other, []))
            if name in slots:
                holder = (other, slots.index(name), slots)
                break
        if holder is not None:
            other, t, slots = holder
            if other == action:
                cur[t] = old
            else:
                slots[t] = old
                if not any(slots):
                    return False
                self._names[other] = [n for n in slots if n]
        cur[slot] = name
        self._names[action] = [n for n in cur if n]
        self._rebuild()
        return True

    def reset_bindings(self):
        """Allar færanlegar aðgerðir fá sjálfgefnu lyklana."""
        for action in REBINDABLE:
            self._names[action] = list(self._defaults.get(action, []))
        self._rebuild()

    def bindings(self):
        """{aðgerð: [nöfn]} færanlegu aðgerðanna (afrit)."""
        return {action: list(self._names.get(action, [])) for action in REBINDABLE}

    def default_bindings(self):
        return {action: list(self._defaults.get(action, [])) for action in REBINDABLE}

    def names(self, action):
        """Nöfn bindinga aðgerðar (líka ófæranlegra), í röð sæta."""
        return list(self._names.get(action, []))

    def changed_bindings(self):
        """Aðeins aðgerðir sem víkja frá sjálfgildinu: það sem fer í controls["keys"]."""
        return {action: list(names) for action, names in self.bindings().items()
                if names != self._defaults.get(action, [])}

    def load_bindings(self, controls):
        """Bindingar úr vistuninni (`controls` = save_data["controls"]). Óþekkt aðgerð,
        annað en listi, of margir lyklar, ógilt eða frátekið nafn: sjálfgildið fyrir þá
        aðgerð; sami lykill á tveimur aðgerðum: allt sjálfgefið. Fellir aldrei."""
        self.reset_bindings()
        self.apply_controls(controls)                    # skref 2: stillingar pinnans
        keys = controls.get("keys") if isinstance(controls, dict) else None
        if not isinstance(keys, dict):
            return False
        reserved = self.reserved_names()
        changed = False
        for action, names in keys.items():
            if action not in REBINDABLE or not isinstance(names, list):
                continue
            if not 1 <= len(names) <= SLOTS or len(set(map(str, names))) != len(names):
                continue
            if not all(isinstance(n, str) and name_to_input(n) is not None
                       and n not in reserved for n in names):
                continue
            self._names[action] = list(names)
            changed = True
        used = [n for action in REBINDABLE for n in self._names.get(action, [])]
        if len(used) != len(set(used)):
            for action in REBINDABLE:
                self._names[action] = list(self._defaults.get(action, []))
            changed = False
        self._rebuild()
        return changed

    def typed_keys(self, mouse=False):
        """Nöfn hrárra inntaka sem fóru niður í þessum ramma, í röð: lyklar, og með
        `mouse=True` líka músartakkar ("mouse1"–"mouse5"; ekki hjólið)."""
        out = []
        for inp in self._typed:
            if inp[0] == "m" and not mouse:
                continue
            name = input_to_name(inp)
            if name:
                out.append(name)
        return out

    # ── Rammi ─────────────────────────────────────
    def begin_frame(self):
        self._pressed.clear()
        self._released.clear()
        self.wheel = 0
        self._typed.clear()
        if self._repeat:                                 # ── V40 ── endurtekning í valmynd
            step = _pad.spec("repeat_ms")
            for action, rep in self._repeat.items():
                if rep[0] >= rep[1]:
                    self._pressed.add(action)
                    rep[1] += step

    def _actions_for(self, inp):
        if inp[0] in _pad.PAD_KINDS:                    # ── V40 ── pinni: tafla hamsins
            return self.pad_table().get(inp, ())
        return self._bind.get(inp, ())

    # ── Stýripinni (V40, skref 2) ─────────────────
    @property
    def menu_mode(self):
        return self._menu_mode

    @menu_mode.setter
    def menu_mode(self, value):
        """Valmynd (True) eða leikur: inntök pinnans sem eru niðri sleppa hljóðlaust (svo
        hnappur sem var haldið í leik virki ekki í valmynd og öfugt)."""
        value = bool(value)
        if value == self._menu_mode:
            return
        self._menu_mode = value
        self._down -= self._pad_down
        self._pad_down.clear()
        self._repeat.clear()
        if self.device == "pad":
            self.version += 1                 # merkin: [B] í valmynd, [Start] í leik

    def pad_table(self):
        return self._pad_tables[1 if self._menu_mode else 0]

    def pad_inputs(self, action):
        """Inntök pinnans sem gefa aðgerðina í núverandi ham (röð töflunnar)."""
        return [inp for inp, acts in self.pad_table().items() if action in acts]

    def set_device(self, device):
        if device == self.device:
            return False
        self.device = device
        self.version += 1
        if self.bus is not None:
            self.bus.emit("input_device_changed", device=device)
        return True

    def apply_controls(self, controls):
        """Stillingar pinnans úr save_data["controls"] (vibration, aim_assist, deadzone)."""
        if not isinstance(controls, dict):
            return
        lo, hi = _pad.spec("deadzone_range")
        dz = controls.get("deadzone")
        if isinstance(dz, (int, float)) and not isinstance(dz, bool):
            self.deadzone = max(lo, min(hi, float(dz)))
        vib = controls.get("vibration")
        if isinstance(vib, (int, float)) and not isinstance(vib, bool):
            self.vibration = max(0.0, min(1.0, float(vib)))
        if isinstance(controls.get("aim_assist"), bool):
            self.aim_assist = controls["aim_assist"]

    def _pad_set(self, inp, down):
        if down:
            if inp not in self._down:
                self._pad_down.add(inp)
                self._press(inp)
        elif inp in self._down:
            self._release(inp)
            self._pad_down.discard(inp)

    def _release_pad(self):
        for inp in list(self._pad_down):
            self._release(inp)
        self._pad_down.clear()
        self._axes = [0.0] * 6
        self._repeat.clear()

    def _pad_event(self, event):
        t = event.type
        if t == _pad.DEVICE_ADDED:
            pad = _pad.open_controller(getattr(event, "device_index", 0))
            if pad is not None:
                self.pad = pad
            self.pad_connected = True
            self.version += 1
            return
        iid = getattr(event, "instance_id", None)
        if t == _pad.DEVICE_REMOVED:
            if self._pad_id is not None and iid is not None and iid != self._pad_id:
                return                          # annar pinni en sá sem var í notkun
            was_pad = self.device == "pad" or self._pad_down
            self._release_pad()
            _pad.close_controller(self.pad)
            self.pad = None
            self.pad_connected = False
            self._pad_id = None
            self.set_device("kbm")
            self.version += 1
            if was_pad:
                self.focus_lost = True
                if self.bus is not None:
                    self.bus.emit("input_device_removed")
            return
        self._pad_id = iid
        if t == _pad.AXIS_MOTION:
            axis = getattr(event, "axis", -1)
            if not 0 <= axis < len(self._axes):
                return
            v = _pad.axis_value(getattr(event, "value", 0))
            self._axes[axis] = v
            trigger = _pad.TRIGGER_AXES.get(axis)
            if trigger is not None:
                on = v > _pad.spec("trigger_threshold")
                self._pad_set(("t", trigger), on)
                if on:
                    self.set_device("pad")
                return
            if axis in (_pad.AXIS_LX, _pad.AXIS_LY):
                th = _pad.spec("menu_threshold")
                x, y = self._axes[_pad.AXIS_LX], self._axes[_pad.AXIS_LY]
                self._pad_set(("s", "left"), x < -th)
                self._pad_set(("s", "right"), x > th)
                self._pad_set(("s", "up"), y < -th)
                self._pad_set(("s", "down"), y > th)
                if Vector2(x, y).length() > self.deadzone:
                    self.set_device("pad")
            elif Vector2(self._axes[_pad.AXIS_RX],
                         self._axes[_pad.AXIS_RY]).length() > _pad.spec("aim_deadzone"):
                self.set_device("pad")
            return
        name = _pad.BUTTON_NAMES.get(getattr(event, "button", -1))
        if name is None:
            return
        if t == _pad.BUTTON_DOWN:
            self._pad_set(("c", name), True)
            self.set_device("pad")
        else:
            self._pad_set(("c", name), False)

    def stick(self):
        """Vinstri pinni (x, y) í −1..1."""
        return Vector2(self._axes[_pad.AXIS_LX], self._axes[_pad.AXIS_LY])

    def right_stick(self):
        return Vector2(self._axes[_pad.AXIS_RX], self._axes[_pad.AXIS_RY])

    def _press(self, inp):
        if inp in self._down:
            return
        was = {a for a in self._actions_for(inp) if self.held(a)}
        self._down.add(inp)
        for action in self._actions_for(inp):
            if action in was:
                continue
            self._pressed.add(action)
            if action in BUFFERED_ACTIONS:
                self._buffer[action] = float(PLAYER["input_buffer_ms"])

    def _release(self, inp):
        if inp not in self._down:
            return
        self._down.discard(inp)
        for action in self._actions_for(inp):
            if not self.held(action):
                self._released.add(action)

    def _release_all(self):
        for inp in list(self._down):
            self._release(inp)
        self._pad_down.clear()                           # ── V40 ──
        self._repeat.clear()

    def process_event(self, event):
        t = event.type
        if t in _pad.PAD_EVENTS:                         # ── V40 ── stýripinni
            self._pad_event(event)
            return
        if t == pygame.KEYDOWN:
            self._typed.append(("k", event.key))
            if self.device != "kbm":
                self.set_device("kbm")
            self._press(("k", event.key))
        elif t == pygame.KEYUP:
            self._release(("k", event.key))
        elif t == pygame.MOUSEBUTTONDOWN:
            if hasattr(event, "pos"):
                self.mouse_pos = (int(event.pos[0]), int(event.pos[1]))
            self.mouse_used = True                  # ákvörðun C: smellt (líka án pos)
            self._typed.append(("m", event.button))
            if self.device != "kbm":
                self.set_device("kbm")
            self._press(("m", event.button))
        elif t == pygame.MOUSEBUTTONUP:
            if hasattr(event, "pos"):
                self.mouse_pos = (int(event.pos[0]), int(event.pos[1]))
            self._release(("m", event.button))
        elif t == pygame.MOUSEMOTION:
            pos = (int(event.pos[0]), int(event.pos[1]))
            if self.device != "kbm":                    # ── V40 ── hreyfing yfir 2 px
                lim = _pad.spec("mouse_switch_px")
                if abs(pos[0] - self._mouse_pos[0]) > lim or abs(pos[1] - self._mouse_pos[1]) > lim:
                    self.set_device("kbm")
            self.mouse_pos = pos
        elif t == pygame.MOUSEWHEEL:            # ── V19 ── eitt hak = ±1
            self.wheel += int(getattr(event, "y", 0))
        elif t in _RELEASE_ALL_EVENTS:          # v3 · V09: líka við lágmörkun
            self._release_all()

    def update(self, dt):
        step = dt * 1000.0
        if self._menu_mode and self._pad_down:          # ── V40 ── endurtekning í valmynd
            first = _pad.spec("repeat_first_ms")
            for action in _pad.MOVES:
                if any(inp in self._pad_down for inp in self.pad_inputs(action)):
                    rep = self._repeat.setdefault(action, [0.0, float(first)])
                    rep[0] += step
                else:
                    self._repeat.pop(action, None)
        elif self._repeat:
            self._repeat.clear()
        for action in list(self._buffer):
            left = self._buffer[action] - step
            if left <= 0.0:
                del self._buffer[action]
            else:
                self._buffer[action] = left

    # ── Fyrirspurnir ──────────────────────────────
    def held(self, action):
        inputs = self._inputs.get(action)
        if inputs and any(inp in self._down for inp in inputs):
            return True
        if self._pad_down:                               # ── V40 ── pinni
            pads = self._pad_inputs[1 if self._menu_mode else 0].get(action)
            return bool(pads) and any(inp in self._down for inp in pads)
        return False

    def pressed(self, action):
        return action in self._pressed

    def released(self, action):
        return action in self._released

    def buffered(self, action):
        return self._buffer.get(action, 0.0) > 0.0

    def consume(self, action):
        self._buffer.pop(action, None)

    def move_vector(self):
        """Lyklaborð (eða kross) ef einhver hreyfilykill er niðri, annars einingarvigur
        vinstri pinnans utan dauðsvæðis (alltaf fullur hraði), annars núll."""
        x = int(self.held("move_right")) - int(self.held("move_left"))
        y = int(self.held("move_down")) - int(self.held("move_up"))
        v = Vector2(x, y)
        if v.length_squared() > 0:
            v.normalize_ip()
            self._last_move = Vector2(v)
            return v
        stick = self.stick()                             # ── V40 ── vinstri pinni
        if stick.length() > self.deadzone:
            v = stick.normalize()
            self._last_move = Vector2(v)
        return v

    def aim_world(self, camera_offset, origin=None, facing=None):
        """world = mouse / SCALE + camera (kafli 7). ── V40 ── Með pinna og `origin`:
        origin + átt × 72 px; átt = hægri pinni utan dauðsvæðis, annars síðasta
        hreyfiátt, annars snúningur Sunnu (`facing`, ±1)."""
        if origin is not None and self.device == "pad":
            r = self.right_stick()
            if r.length() > _pad.spec("aim_deadzone"):
                d = r.normalize()
            elif self._last_move.length_squared() > 0:
                d = Vector2(self._last_move)
            else:
                d = Vector2(-1 if (facing or 1) < 0 else 1, 0)
            self.aim_dir = Vector2(d)
            return Vector2(origin) + d * _pad.spec("aim_distance")
        return Vector2(self.mouse_pos[0] / SCALE + camera_offset[0],
                       self.mouse_pos[1] / SCALE + camera_offset[1])

    def shift_held(self):
        return any(("k", k) in self._down for k in _SHIFT_KEYS)

    def reset(self):
        self._down.clear()
        self._pressed.clear()
        self._released.clear()
        self._buffer.clear()
        self.wheel = 0
        self._typed.clear()                 # ── V40 ──
        self._pad_down.clear()
        self._repeat.clear()
        self._axes = [0.0] * 6
