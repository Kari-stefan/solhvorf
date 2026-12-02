"""AboutState: „Um leikinn“ (v3 · V48; PLAN-V3.md, V48 liður 2).

Yfirlag yfir aðalvalmyndinni í sama stíl og Stillingar (V19): dimmt lag, skraut og titill
með púlsandi bjarma (`achievements.Chrome`), spjald (`blit_panel`) og „Loka“-hnappurinn.
Opnast með F1 (`config.KEYS["about"]`) eða smelli á útgáfutextann neðst til vinstri í
aðalvalmyndinni; lokast með Esc, hægri smelli, „Loka“ eða F1.

Línurnar (`strings.ABOUT`, efnispakkinn `v48_um`) eru teiknaðar EINU SINNI í `enter()` á lag
Chrome; `draw` blittar aðeins lagið, titilinn og hnappinn (engin ný `Surface` í stöðugu
ástandi). Slóðir (vistun, villuskýrslur, endurspilanir) eru aðeins LESNAR úr `core.paths`
og `core.replay.replay_dir()`; ekkert er lesið né skrifað á diski. Slóð sem rúmast ekki er
stytt frá vinstri með „…“. Myndirnar losna í `exit()`.
"""

import platform

import pygame

from .. import strings
from ..config import COLORS, UI, VERSION
from ..ui import layout
from ..ui.widgets import (UI_BACK, CloseButton, anchored_rect, blit_panel, close_requested,
                          play_ui)
from .achievements import Chrome, wrap_text
from .base import GameState

L = layout.SETTINGS                     # sami rammi og Stillingar: titill, spjald, ábending
PANEL = L["list"]["rect"]               # (240, 150, 800, 414)
TEXT_PAD_X = 32                         # texti innan spjaldsins (hvor hlið)
TOP_PAD = 30                            # fyrsta lína: efri brún frá efri brún spjalds
LINE_GAP = 10                           # bil milli lína í hópi
GROUP_GAP = 22                          # bil milli hópa
RECORD_MAX_LINES = 2
ELLIPSIS = "…"

# Hópar línanna: (lykill í ABOUT, leturstærð, litur). Röð pakkalýsingarinnar.
SIZE_BIG = 24
SIZE = 18
GROUPS = (
    (("subtitle", SIZE_BIG, COLORS["lamp"]),
     ("version", 22, UI["text"]),
     ("author", SIZE, UI["text"]),
     ("made_year", SIZE, UI["text_dim"]),
     ("folklore", SIZE, UI["text_dim"])),
    (("tech", SIZE, UI["text_dim"]),
     ("made", SIZE, UI["text_dim"]),
     ("licenses", SIZE, UI["text_dim"])),
    (("save", SIZE, UI["text"]),
     ("logs", SIZE, UI["text"]),
     ("replays", SIZE, UI["text"])),
    (("record", SIZE, UI["text_dim"]),),
)
PATH_KEYS = ("save", "logs", "replays")


def about_texts():
    """strings.ABOUT (efnispakkinn v48_um); taflan úr pakkanum ef efnisskráin er óhlaðin."""
    table = getattr(strings, "ABOUT", None)
    if table is None:
        from ..content.packs.v48_um import ABOUT_TEXTS
        table = ABOUT_TEXTS
    return table


def tech_values():
    """{py, dist, pg, sdl}: útgáfur Python, pygame (eða pygame-ce) og SDL."""
    from ..core import pgcompat
    return {"py": platform.python_version(), "dist": pgcompat.DIST_NAME,
            "pg": pygame.version.ver,
            "sdl": ".".join(str(n) for n in pygame.get_sdl_version())}


def path_values():
    """{save, logs, replays}: möppurnar, aðeins lesnar (ekkert búið til)."""
    from ..core import paths, replay
    return {"save": paths.user_dir(), "logs": paths.log_dir(),
            "replays": replay.replay_dir()}


def about_lines():
    """[(lykill, texti)] í röð: línurnar sem yfirlagið sýnir (óstyttar). Línunni
    `author` er sleppt þegar `author_name` er tómt."""
    A = about_texts()
    tech = tech_values()
    where = path_values()
    out = []
    for group in GROUPS:
        for key, _size, _color in group:
            if key == "author":
                name = A.get("author_name", "")
                if not name:
                    continue
                text = A["author"].format(name=name)
            elif key == "version":
                text = A["version"].format(v=VERSION)
            elif key == "tech":
                text = A["tech"].format(**tech)
            elif key in PATH_KEYS:
                text = A[key].format(path=where[key])
            else:
                text = A[key]
            out.append((key, text))
    return out


def fit_left(font, prefix, path, width, ellipsis=ELLIPSIS):
    """prefix + path ef það rúmast í width px; annars er slóðin stytt frá vinstri:
    prefix + „…“ + endir slóðarinnar (eins langur og rúmast)."""
    if font.size(prefix + path)[0] <= width:
        return prefix + path
    for k in range(1, len(path) + 1):
        candidate = prefix + ellipsis + path[k:]
        if font.size(candidate)[0] <= width:
            return candidate
    return prefix + ellipsis


class AboutState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.age_ms = 0.0
        self.close_button = CloseButton()
        self._chrome = None
        self.shown = []                 # [(lykill, texti)] eins og teiknað (styttar slóðir)

    # ── Líftími ───────────────────────────────────
    def enter(self, **kwargs):
        self.age_ms = 0.0
        if self.game is not None and getattr(self.game, "assets", None) is not None:
            self._build()

    def exit(self):
        """Myndirnar losna þegar yfirlagið lokast."""
        self._chrome = None
        if self.game is not None:
            from ..core.input import BUFFERED_ACTIONS
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    def close(self):
        play_ui(self.game, UI_BACK)
        self.game.stack.pop()

    # ── Inntak ────────────────────────────────────
    def handle_input(self, inp):
        self.close_button.hover(tuple(inp.mouse_pos))
        if (inp.pressed("pause") or inp.pressed("about")
                or close_requested(inp, self.close_button)):
            self.close()

    def update(self, dt):
        self.age_ms += dt * 1000.0

    # ── Teikning ──────────────────────────────────
    def _build(self):
        """Chrome (dimma, skraut, titill, ábending) og spjaldið með öllum línunum: einu
        sinni, í eitt lag."""
        assets = self.game.assets
        A = about_texts()
        chrome = Chrome(assets, A["title"], L["title"], A["hint"], L["hint"],
                        layout.LIST_DIM_ALPHA)
        layer = chrome.layer
        panel = pygame.Rect(PANEL)
        blit_panel(layer, panel)
        width = panel.w - 2 * TEXT_PAD_X
        texts = dict(about_lines())
        y = panel.y + TOP_PAD
        shown = []
        first = True
        for group in GROUPS:
            keys = [g for g in group if g[0] in texts]
            if not keys:
                continue
            if not first:
                y += GROUP_GAP - LINE_GAP
            first = False
            for key, size, color in keys:
                font = assets.font(size)
                text = texts[key]
                if key in PATH_KEYS:
                    prefix = about_texts()[key].split("{path}")[0]
                    parts = [fit_left(font, prefix, text[len(prefix):], width)]
                elif key == "record":
                    parts = wrap_text(font, text, width, RECORD_MAX_LINES)
                else:
                    parts = [text]
                for part in parts:
                    img = font.render(part, True, pygame.Color(color))
                    rect = anchored_rect(img.get_size(),
                                         (panel.centerx, y + img.get_height() // 2))
                    layer.blit(img, rect)
                    y += img.get_height() + LINE_GAP
                shown.append((key, " ".join(parts)))
        self.shown = shown
        self.bottom = y
        self._chrome = chrome

    def draw(self, surf, alpha):
        if self._chrome is None:
            self._build()
        self._chrome.draw(surf, self.age_ms)
        self.close_button.draw(surf, self.game.assets)
