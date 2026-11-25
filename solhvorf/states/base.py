"""GameState: abstrakt grunnklasi allra game states (kafli 20 og 21)."""


class GameState:
    """Grunnklasi: enter(), exit(), handle_input(), update(), draw().

    is_overlay=True þýðir að state-ið undir er teiknað áfram (en frýs).
    """

    is_overlay: bool = False

    def __init__(self, game=None):
        self.game = game

    def enter(self, **kwargs):
        pass

    def exit(self):
        pass

    def handle_input(self, inp):
        pass

    def update(self, dt):
        pass

    def draw(self, surf, alpha):
        pass
