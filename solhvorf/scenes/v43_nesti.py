"""Senur V43 · Nesti og ullarlitir. Vistun í minni og föst klukka.

v43_nesti_panel     spjald nestisins (hlið af, 3 lokin run): tvö nesti í boði, 60 silfur svo
                    annað verðið er dauft.
v43_nesti_packed    sama spjald eftir kaup á Rúnakefli: „Í malnum: Rúnakefli · {rún}“.
v43_rokkur_panel    spjald rokksins: Mórautt og Grátt í eigu, Grátt valið, Hvítt opið
                    (Þrettándinn), Sauðsvart læst („Opnast með: Sagnakverið fullt“), 450 silfur.
v43_sunna_looks     Sunna í öllum átta litum (snýr fram, á hlið og baki í), ofan á baðstofunni
                    þar sem Grænt er valið (sést á Sunnu þegar krókurinn í render/assets.py er
                    kominn inn).
v43_sunna_look_run  byrjun runs á 1. hæð með Grænt valið.
v43_hub_bogull      baðstofan með ÖLLU opnu (hlið á, öll afrek, Skammdegi, Sagnakverið, Amma):
                    keypt nesti sést sem böggull á borðinu og Sunna stendur við „[E] Nesti Ömmu“.
"""

import pygame
from pygame.math import Vector2

from .. import strings
from ..hub_features import SLOTS
from ..render import looks
from ..states.base import GameState
from . import scene
from .base import fixed_clock, new_run, place, protect, step, tap, veteran

HISTORY_ENTRY = {
    "date": "2026-12-20T21:42:33", "weapon": "atgeir", "result": "death",
    "biome_reached": 1, "rooms_cleared": 3, "time_s": 312.4, "kills": 17, "silver": 41,
    "runes": [], "seed": 4242, "killed_by": "draugur"}

BOARD_SCALE = 4
BOARD_FRAMES = ("sunna_d_idle_0", "sunna_s_idle_0", "sunna_u_idle_0")
BOARD_RECT = (40, 96, 1200, 470)
BOARD_COL_W = 150
BOARD_TOP = 150
BOARD_ROW_H = 90
BOARD_NAME_Y = 126
BOARD_BG = (12, 14, 22, 228)


def _history(game, n=3):
    game.save_data["run_history"][:] = [dict(HISTORY_ENTRY, seed=4242 + i) for i in range(n)]
    game.save_data["stats"]["runs_started"] = max(n, int(
        game.save_data["stats"].get("runs_started") or 0))


def _hub(game, silver, achievements=False):
    veteran(game, achievements=achievements)
    game.meta.silver = silver
    _history(game)
    game.open_hub()
    game.fx.clear()
    return game.stack.top


def _open(game, hub, slot):
    place(hub.player, Vector2(SLOTS[slot]["pos"]) + Vector2(0, 8))
    step(game, 2)
    tap(game, "e")


@scene("v43_nesti_panel", steps=4)
def v43_nesti_panel(game):
    """Nesti Ömmu: tvö nesti í boði; 60 silfur (dýrara verðið dauft)."""
    hub = _hub(game, silver=60)
    _open(game, hub, "nesti")


@scene("v43_nesti_packed", steps=4)
def v43_nesti_packed(game):
    """Eftir kaup: „Í malnum: …“ og ekkert annað boðið."""
    from ..hub_features import nesti
    hub = _hub(game, silver=300, achievements=True)     # engin toast við kaupin
    stats = game.save_data["stats"]
    gate = nesti.gate_of(game)
    for n in range(3, 200):            # fyrsta fjöldi runa þar sem Rúnakefli er í boði
        stats["runs_started"] = n
        if "runakefli" in nesti.offer(game.save_data, gate):
            break
    nesti.buy(game, "runakefli")
    _open(game, hub, "nesti")


@scene("v43_rokkur_panel", steps=4)
def v43_rokkur_panel(game):
    """Rokkurinn: Grátt valið, Hvítt opið, Sauðsvart læst, 450 silfur."""
    hub = _hub(game, silver=450)
    data = game.save_data
    data["meta"]["looks"] = {"owned": ["raud", "morautt", "gratt"], "selected": "gratt"}
    data["achievements"]["threttandinn"]["unlocked"] = True
    looks.sync(data, game.assets)
    _open(game, hub, "rokkur")
    tap(game, "s")                      # fókus á Grænt (til sölu)


class _LooksBoard(GameState):
    """Yfirlag senunnar: Sunna í öllum litunum (teiknað einu sinni)."""

    is_overlay = True

    def __init__(self, game):
        super().__init__(game)
        self.board = None

    def enter(self, **kwargs):
        from ..states.achievements import scaled
        from ..ui.widgets import draw_text
        surf = pygame.Surface((1280, 720), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        surf.fill(BOARD_BG, BOARD_RECT)
        assets = self.game.assets
        x0 = BOARD_RECT[0] + (BOARD_RECT[2] - BOARD_COL_W * len(looks.look_ids())) // 2
        for c, lid in enumerate(looks.look_ids()):
            cx = x0 + c * BOARD_COL_W + BOARD_COL_W // 2
            draw_text(surf, assets, strings.LOOKS_TEXT["names"][lid], (cx, BOARD_NAME_Y), 18,
                      (244, 239, 226))
            for r, name in enumerate(BOARD_FRAMES):
                img = scaled(looks.preview(lid, name), BOARD_SCALE)
                y = BOARD_TOP + r * (BOARD_ROW_H + 50)
                surf.blit(img, img.get_rect(midtop=(cx, y)))
        self.board = surf

    def exit(self):
        self.board = None

    def draw(self, surf, alpha):
        if self.board is not None:
            surf.blit(self.board, (0, 0))


@scene("v43_sunna_looks", steps=6)
def v43_sunna_looks(game):
    """Sunna í öllum átta litum ofan á baðstofunni (Grænt valið)."""
    hub = _hub(game, silver=0)
    data = game.save_data
    data["meta"]["looks"] = {"owned": ["raud", "graent"], "selected": "graent"}
    looks.sync(data, game.assets)
    place(hub.player, Vector2(SLOTS["rokkur"]["pos"]) + Vector2(24, 40))
    step(game, 2)
    game.stack.push(_LooksBoard(game))


@scene("v43_sunna_look_run", steps=30)
def v43_sunna_look_run(game):
    """Byrjun runs á 1. hæð með Grænt valið."""
    veteran(game)
    data = game.save_data
    data["meta"]["looks"] = {"owned": ["raud", "graent"], "selected": "graent"}
    run = new_run(game)
    protect(run)


@scene("v43_hub_bogull", steps=40)
def v43_hub_bogull(game):
    """Baðstofan með öllu opnu; böggullinn á borðinu; Sunna við „[E] Nesti Ömmu“."""
    from ..meta import unlocks as U
    veteran(game)
    fixed_clock(game)
    U.install(game, gating=True)
    data = game.save_data
    meta = data["meta"]
    meta["unlocks"] = [U.key_of(k, i) for (k, i) in U.unlock_table()]
    meta["skammdegi"] = {"open": 7, "selected": 0, "best": {"atgeir": 6}}
    meta["nesti"] = "kleinur"
    meta["looks"] = {"owned": ["raud", "morautt"], "selected": "morautt"}
    game.meta.silver = 240
    _history(game, n=5)
    game.open_hub()
    game.fx.clear()
    hub = game.stack.top
    place(hub.player, Vector2(SLOTS["nesti"]["pos"]) + Vector2(0, 8))
    step(game, 2)
