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
"""

import pygame
from pygame.math import Vector2

from ..config import KEYS, PLAYER, SCALE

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


def active_input():
    """── V40 ── InputManager sem var síðast búinn til (Game.input), eða None."""
    return _ACTIVE[0]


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
        _ACTIVE[0] = self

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

    def _actions_for(self, inp):
        return self._bind.get(inp, ())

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

    def process_event(self, event):
        t = event.type
        if t == pygame.KEYDOWN:
            self._typed.append(("k", event.key))
            self._press(("k", event.key))
        elif t == pygame.KEYUP:
            self._release(("k", event.key))
        elif t == pygame.MOUSEBUTTONDOWN:
            if hasattr(event, "pos"):
                self.mouse_pos = (int(event.pos[0]), int(event.pos[1]))
            self.mouse_used = True                  # ákvörðun C: smellt (líka án pos)
            self._typed.append(("m", event.button))
            self._press(("m", event.button))
        elif t == pygame.MOUSEBUTTONUP:
            if hasattr(event, "pos"):
                self.mouse_pos = (int(event.pos[0]), int(event.pos[1]))
            self._release(("m", event.button))
        elif t == pygame.MOUSEMOTION:
            self.mouse_pos = (int(event.pos[0]), int(event.pos[1]))
        elif t == pygame.MOUSEWHEEL:            # ── V19 ── eitt hak = ±1
            self.wheel += int(getattr(event, "y", 0))
        elif t in _RELEASE_ALL_EVENTS:          # v3 · V09: líka við lágmörkun
            self._release_all()

    def update(self, dt):
        step = dt * 1000.0
        for action in list(self._buffer):
            left = self._buffer[action] - step
            if left <= 0.0:
                del self._buffer[action]
            else:
                self._buffer[action] = left

    # ── Fyrirspurnir ──────────────────────────────
    def held(self, action):
        inputs = self._inputs.get(action)
        if not inputs:
            return False
        return any(inp in self._down for inp in inputs)

    def pressed(self, action):
        return action in self._pressed

    def released(self, action):
        return action in self._released

    def buffered(self, action):
        return self._buffer.get(action, 0.0) > 0.0

    def consume(self, action):
        self._buffer.pop(action, None)

    def move_vector(self):
        x = int(self.held("move_right")) - int(self.held("move_left"))
        y = int(self.held("move_down")) - int(self.held("move_up"))
        v = Vector2(x, y)
        if v.length_squared() > 0:
            v.normalize_ip()
        return v

    def aim_world(self, camera_offset):
        """world = mouse / SCALE + camera (kafli 7)."""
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
