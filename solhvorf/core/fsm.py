"""StateMachine: almenn FSM fyrir verur (kafli 20, „Kjarni“).

Stöður eru föll: `update(dt)`, `enter()` og `exit()`. Ef staða er ekki skráð
með `add()` og `owner` er gefinn eru aðferðirnar `state_<nafn>(dt)`,
`enter_<nafn>()` og `exit_<nafn>()` á owner notaðar ef þær eru til
(Template Method). `time_ms` er tíminn í núverandi stöðu.
"""

# Vikmörk fleytitalna (ms): 21 × (1000 / 60) má ná 350 þótt summan verði 349.999…
ELAPSED_EPS_MS = 1e-6


class StateMachine:
    def __init__(self, owner=None, initial=None):
        self.owner = owner
        self._states = {}           # nafn -> (update, enter, exit)
        self.state = None
        self.prev_state = None
        self.time_ms = 0.0
        if initial is not None:
            self.set_state(initial)

    def add(self, name, update=None, enter=None, exit=None):
        self._states[name] = (update, enter, exit)
        return self

    def _handler(self, name, kind):
        if name is None:
            return None
        entry = self._states.get(name)
        if entry is not None:
            return entry[{"update": 0, "enter": 1, "exit": 2}[kind]]
        if self.owner is None:
            return None
        prefix = "state" if kind == "update" else kind
        return getattr(self.owner, f"{prefix}_{name}", None)

    def set_state(self, name):
        """exit() gömlu stöðu, time_ms = 0, enter() nýju (líka þó nafnið sé það sama)."""
        exit_fn = self._handler(self.state, "exit")
        if exit_fn is not None:
            exit_fn()
        self.prev_state = self.state
        self.state = name
        self.time_ms = 0.0
        enter_fn = self._handler(name, "enter")
        if enter_fn is not None:
            enter_fn()

    def update(self, dt):
        self.time_ms += dt * 1000.0
        fn = self._handler(self.state, "update")
        if fn is not None:
            fn(dt)

    def elapsed(self, ms):
        return self.time_ms >= ms - ELAPSED_EPS_MS

    def is_in(self, *names):
        return self.state in names
