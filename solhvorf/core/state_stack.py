"""StateStack: stafli af game states (kafli 21).

`switch` skiptir efsta state út, `push` leggur ofan á (state undir frýs en
er teiknað áfram ef það efra er overlay) og `pop` tekur það efsta af.
Aðeins efsta state fær inntak og update(). Duck typing: flytur ekki inn
GameState.
"""


class StateStack:
    def __init__(self):
        self.states = []  # neðsta fyrst

    @property
    def top(self):
        return self.states[-1] if self.states else None

    def __len__(self):
        return len(self.states)

    def push(self, state, **kwargs):
        self.states.append(state)
        state.enter(**kwargs)

    def pop(self):
        if not self.states:
            return None
        state = self.states.pop()
        state.exit()
        return state

    def switch(self, state, **kwargs):
        if self.states:
            old = self.states.pop()
            old.exit()
        self.states.append(state)
        state.enter(**kwargs)

    def clear(self):
        while self.states:
            self.pop()

    def handle_input(self, inp):
        top = self.top
        if top is not None:
            top.handle_input(inp)

    def update(self, dt):
        top = self.top
        if top is not None:
            top.update(dt)

    def _visible(self):
        """States sem eru teiknuð, neðan frá og upp."""
        start = 0
        for i in range(len(self.states) - 1, -1, -1):
            if not getattr(self.states[i], "is_overlay", False):
                start = i
                break
        return self.states[start:]

    def draw(self, surf, alpha):
        for state in self._visible():
            state.draw(surf, alpha)
