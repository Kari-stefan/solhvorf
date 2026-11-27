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

# Lyklar Shift (fyrir F7 + Shift).
_SHIFT_KEYS = (pygame.K_LSHIFT, pygame.K_RSHIFT)
# Glugginn missir fókus eða er lágmarkaður (v3 · V09): öllum lyklum og tökkum sleppt.
_RELEASE_ALL_EVENTS = (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED)


class InputManager:
    def __init__(self):
        # lykilkóði -> listi aðgerða (sami lykill má tilheyra fleiri aðgerðum)
        self.key_actions = {}
        # aðgerð -> mengi inntaka ("k", kóði) eða ("m", takki) sem virkja hana
        self.action_inputs = {}
        bindings = {action: list(names) for action, names in KEYS.items()}
        for action, names in EXTRA_BINDINGS.items():        # ── V19 ── á eftir KEYS
            current = bindings.setdefault(action, [])
            for name in names:
                if name not in current:
                    current.append(name)
        for action, name in DEBUG_KEYS.items():
            bindings[action] = [name]
        for action, names in bindings.items():
            self.action_inputs.setdefault(action, set())
            for name in names:
                code = pygame.key.key_code(name)
                self.key_actions.setdefault(code, []).append(action)
                self.action_inputs[action].add(("k", code))
        for button, action in MOUSE_ACTIONS.items():
            self.action_inputs.setdefault(action, set()).add(("m", button))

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

    # ── Rammi ─────────────────────────────────────
    def begin_frame(self):
        self._pressed.clear()
        self._released.clear()
        self.wheel = 0

    def _actions_for(self, inp):
        kind, code = inp
        if kind == "k":
            return self.key_actions.get(code, ())
        action = MOUSE_ACTIONS.get(code)
        return (action,) if action else ()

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
            self._press(("k", event.key))
        elif t == pygame.KEYUP:
            self._release(("k", event.key))
        elif t == pygame.MOUSEBUTTONDOWN:
            if hasattr(event, "pos"):
                self.mouse_pos = (int(event.pos[0]), int(event.pos[1]))
            self.mouse_used = True                  # ákvörðun C: smellt (líka án pos)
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
        inputs = self.action_inputs.get(action)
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
