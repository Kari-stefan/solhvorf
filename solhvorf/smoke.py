"""SmokeBot: sjálfvirkt gerviinntak fyrir `--smoke` (leyfð viðbót í CLAUDE.md).

Býr til tilbúin pygame.event.Event sem fara í gegnum
InputManager.process_event eins og alvöru inntak. Eigin random.Random(seed):
sama seed gefur sömu atburðarás. Ýtir aldrei á F-takka eða Tab, og á Esc
aðeins þegar yfirlag (rúnaval eða búð) er efst, svo það lokist aftur (M5).
Tölurnar hér stýra aðeins botnum, ekki spiluninni.
"""

import random

import pygame

from .config import KEYS, WINDOW

MOVE_ACTIONS = ("move_up", "move_down", "move_left", "move_right")
TAP_ACTIONS = ("dash", "flare", "interact", "confirm")

MOVE_CHANGE_STEPS = (20, 60)          # skipt um hreyfitakka á 20–60 skrefa fresti
MOVE_KEY_WEIGHTS = (0.15, 0.45, 0.40)  # líkur á 0, 1 og 2 hreyfitökkum niðri
MOUSE_MOVE_STEPS = (10, 40)           # músin færð á 10–40 skrefa fresti
ATTACK_CHANCE = 0.04                  # líkur á árás í hverju skrefi (per takka)
ATTACK_LONG_CHANCE = 0.3              # líkur á að árás sé haldið
ATTACK_SHORT_STEPS = (1, 4)
ATTACK_LONG_STEPS = (20, 60)
TAP_CHANCE = {"dash": 0.012, "flare": 0.006, "interact": 0.006, "confirm": 0.006}
TAP_STEPS = (2, 6)                    # KEYUP 2–6 skrefum eftir KEYDOWN
OVERLAY_ESC_CHANCE = 0.01             # yfirlag efst: líkur á Esc í hverju skrefi
ESC_KEY = "escape"
MOUSE_BUTTONS = (1, 3)                # vinstri og hægri músartakki


def _key(action):
    """Fyrsti lykill aðgerðar í KEYS (t.d. confirm -> return)."""
    return pygame.key.key_code(KEYS[action][0])


class SmokeBot:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.move_codes = {a: _key(a) for a in MOVE_ACTIONS}
        self.tap_codes = {a: _key(a) for a in TAP_ACTIONS}
        self.mouse_pos = (WINDOW[0] // 2, WINDOW[1] // 2)
        self.held_moves = set()       # lykilkóðar hreyfitakka niðri
        self.keys_down = set()        # aðrir lyklar niðri (bíða KEYUP)
        self.buttons_down = set()
        self.next_move_step = 0
        self.next_mouse_step = 0
        self.pending = {}             # skref -> listi af (tegund, kóði)

    # ── Hjálparföll ───────────────────────────────
    def _schedule(self, step, kind, code):
        self.pending.setdefault(step, []).append((kind, code))

    @staticmethod
    def _key_event(etype, code):
        return pygame.event.Event(etype, key=code, mod=0, unicode="", scancode=0)

    def _mouse_event(self, etype, button):
        return pygame.event.Event(etype, pos=self.mouse_pos, button=button)

    def _choose_moves(self):
        r = self.rng.random()
        count, acc = 0, 0.0
        for n, w in enumerate(MOVE_KEY_WEIGHTS):
            acc += w
            if r < acc:
                count = n
                break
        else:
            count = len(MOVE_KEY_WEIGHTS) - 1
        actions = self.rng.sample(MOVE_ACTIONS, count)
        return {self.move_codes[a] for a in actions}

    # ── Atburðir eins skrefs ──────────────────────
    def events(self, step, overlay=False):
        """Atburðir skrefs `step`; `overlay=True` ef yfirlag (ekki RunState) er efst."""
        rng = self.rng
        out = []

        # Útrunnar ýtingar: KEYUP / MOUSEBUTTONUP.
        for kind, code in self.pending.pop(step, ()):
            if kind == "k":
                self.keys_down.discard(code)
                out.append(self._key_event(pygame.KEYUP, code))
            else:
                self.buttons_down.discard(code)
                out.append(self._mouse_event(pygame.MOUSEBUTTONUP, code))

        # Hreyfing.
        if step >= self.next_move_step:
            new = self._choose_moves()
            for code in sorted(self.held_moves - new):
                out.append(self._key_event(pygame.KEYUP, code))
            for code in sorted(new - self.held_moves):
                out.append(self._key_event(pygame.KEYDOWN, code))
            self.held_moves = new
            self.next_move_step = step + rng.randint(*MOVE_CHANGE_STEPS)

        # Mús.
        if step >= self.next_mouse_step:
            self.mouse_pos = (rng.randrange(WINDOW[0]), rng.randrange(WINDOW[1]))
            out.append(pygame.event.Event(pygame.MOUSEMOTION, pos=self.mouse_pos,
                                          rel=(0, 0), buttons=(0, 0, 0)))
            self.next_mouse_step = step + rng.randint(*MOUSE_MOVE_STEPS)

        # Árásir.
        for button in MOUSE_BUTTONS:
            if button in self.buttons_down or rng.random() >= ATTACK_CHANCE:
                continue
            span = ATTACK_LONG_STEPS if rng.random() < ATTACK_LONG_CHANCE else ATTACK_SHORT_STEPS
            self.buttons_down.add(button)
            out.append(self._mouse_event(pygame.MOUSEBUTTONDOWN, button))
            self._schedule(step + rng.randint(*span), "m", button)

        # Stuttar ýtingar: Dash, Blossi, E og Enter.
        for action in TAP_ACTIONS:
            code = self.tap_codes[action]
            if code in self.keys_down or rng.random() >= TAP_CHANCE[action]:
                continue
            self.keys_down.add(code)
            out.append(self._key_event(pygame.KEYDOWN, code))
            self._schedule(step + rng.randint(*TAP_STEPS), "k", code)

        # Esc lokar rúnavali og búð (aðeins þegar yfirlag er efst).
        if overlay:
            code = pygame.key.key_code(ESC_KEY)
            if code not in self.keys_down and rng.random() < OVERLAY_ESC_CHANCE:
                self.keys_down.add(code)
                out.append(self._key_event(pygame.KEYDOWN, code))
                self._schedule(step + rng.randint(*TAP_STEPS), "k", code)

        return out
