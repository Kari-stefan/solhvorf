"""V36 · Amma talar (PLAN-V3.md, V36): talblaðra Ömmu, gyllt merki og lína undir silfrinu.

Virkt AÐEINS þegar `game.gating` er á (leikmannshamur) og ekki í `--smoke`: headless,
`--smoke` og prófin sem eru til sjá baðstofuna óbreytta.

- Línan er `meta/story.amma_choice(vistun)`, reiknuð einu sinni þegar baðstofan opnast.
- Blaðran (`SLOTS["bladra"]`): yfir Ömmu, neðri brún `gap` px ofan við höfuð hennar,
  miðjuð á x 72 og klemmd innan x 16–304 (heimshnit); mest 300 px breið (skjápixlar) í
  letri V13 (`assets.font(16)`, smátt ×2) og mest 3 línur (efnisskjal V36: lína sem rúmast
  ekki í 2 línum fær 3; textinn er aldrei styttur). Hún sést í 5 s þegar baðstofan opnast
  eftir run og í fyrstu heimsókn, og aftur (sama lína) þegar Sunna kemur innan
  `HUB["interact_radius"]` frá Ömmu, mest einu sinni á 5 s. Stæði Sunna þar sem blaðran
  er fer hún undir stól Ömmu í staðinn (hylur aldrei Sunnu). Blokkar ekkert; E opnar
  áfram spjaldið. Þegar hún birtist skráir einingin söguáfanga í `story.said` og kaup í
  `story.mentioned` (`story.record_shown`).
- Kaup: gyllt merki yfir Ömmu (flík) eða vopnakistunni (vopn), á emissive-laginu, þar til
  það spjald hefur verið opnað í heimsókninni (ekki meðan blaðran er yfir Ömmu).
- Sama lína neðst í spjaldinu „Amma prjónar“ (y = 588), `draw_panel_overlay("amma", …)`.
- Fyrsta heimsókn (engin run): „Dyrnar út í nóttina eru efst í stofunni.“ undir silfrinu
  (`draw_screen`) þar til Sunna hefur gengið 60 px.

Myndirnar (blaðran í tveimur stefnum, línan í spjaldinu, línan undir silfrinu) eru teiknaðar
einu sinni í cache; ekkert nýtt `Surface` í stöðugu ástandi.
"""

import pygame

from ..config import COLORS, HUB, PALETTE, SCALE, UI
from ..meta import story
from . import SLOTS, HubFeature

PX = 2                          # 2 px net viðmótsins
FONT_SIZE = 16                  # smátt ×2 (letur V13)
BUBBLE_MAX_W = 300              # skjápixlar, með ramma
BUBBLE_PAD_X = 10               # textinn: mest 280 px
BUBBLE_PAD_Y = 8
BUBBLE_MAX_LINES = 3            # efnisskjal V36: 3 línur leyfðar þegar 2 duga ekki
BUBBLE_TAIL = 3                 # skref (2 px hvert) í halanum
BUBBLE_MS = 5000                # sést í 5 s (E3)
BUBBLE_FADE_MS = 200
BUBBLE_GAP_MS = 5000            # mest einu sinni á 5 s
CACHE_MAX = 32                  # V50: blöðrur og textamyndir í _cache (elsta fer fyrst)
BUBBLE_BG = UI["panel"]
BUBBLE_EDGE = PALETTE["o"]
BUBBLE_TEXT = UI["text"]
PANEL_LINE = {"pos": (640, 588), "size": 18}     # neðst í spjaldinu „Amma prjónar“
PANEL_LINE_COLOR = UI["text_dim"]
HINT_POS = (20, 148)            # undir silfrinu (HUD-eining 3: 20, 84, 48 × 48)
HINT_SIZE = 16
HINT_COLOR = UI["text_dim"]
HINT_WALK_PX = 60               # línan hverfur þegar Sunna hefur gengið 60 px
MARK_COLOR = COLORS["focus"]    # gyllt
MARK_HI = PALETTE["Y"]
MARK_DY = 6                     # merkið: svona langt ofan við efri brún hlutarins
MARK_BOB_MS = 900
MARK_CELLS = ((0, -2), (-1, -1), (0, -1), (1, -1), (0, 0), (0, 2))   # tígull og punktur
SUNNA_BOX = (8, 22, 8, 4)       # vinstri, upp, hægri, niður frá pos Sunnu (heims-px)
CHAIR_BOTTOM = 14               # neðri brún stóls Ömmu miðað við pos.y (states/hub.py)
AMMA_HEAD_DY = 11               # efri brún höfuðs Ömmu ofan við pos.y (sprite hub_amma_*)


def wrap_lines(font, text, width):
    """Orð í línur sem hver er ≤ width px; ekkert stytt (orð lengra en línan stendur
    eitt)."""
    lines, line = [], ""
    for word in text.split():
        trial = word if not line else line + " " + word
        if font.size(trial)[0] <= width:
            line = trial
            continue
        if line:
            lines.append(line)
        line = word
    if line:
        lines.append(line)
    return lines


def _snap(v):
    return int(v) // PX * PX


class AmmaTalar(HubFeature):
    order = 100

    def __init__(self, hub):
        super().__init__(hub)
        self.choice = None
        self.shown_ms = None            # hvenær blaðran birtist síðast (room-tími)
        self.mark = None                # "amma" / "weapons": gyllt merki þar til opnað
        self.walked = 0.0
        self.hint = False
        self._last_pos = None
        self._near = False
        self._t = 0.0
        self._cache = {}

    # ── Staða ─────────────────────────────────────
    @property
    def game(self):
        return getattr(self.hub, "game", None)

    @property
    def save(self):
        return getattr(self.game, "save_data", None)

    def active(self):
        game = self.game
        if game is None or getattr(game, "smoke", False):
            return False
        return getattr(game, "gating", False) is True

    # ── Heimsóknin byrjar (props() er kallað í HubState.enter) ──
    def props(self):
        self._begin()
        return []

    def _begin(self):
        save = self.save
        story.sync_year(save)
        home = story.take_homecoming(self.game, "amma_talar")
        first = story.milestone_applies("first_visit", save)
        self.choice = story.amma_choice(save)
        self.shown_ms = None
        self.mark = None
        self.walked = 0.0
        self.hint = first and bool(story.line_options(story.FIRST_VISIT_HINT))
        self._last_pos = None
        self._near = False
        self._t = 0.0
        if home is not None or first:
            self.show()

    def show(self):
        """Blaðran birtist (5 s); söguáfangi/kaup skráð og merki sett."""
        if self.choice is None or not self.choice.text:
            return False
        self.shown_ms = self._t
        if story.record_shown(self.save, self.choice):
            game = self.game
            if hasattr(game, "save"):
                game.save()
        if self.choice.kind == story.PURCHASE:
            self.mark = self.choice.panel
        return True

    def bubble_visible(self):
        return self.shown_ms is not None and self._t - self.shown_ms < BUBBLE_MS

    # ── Uppfærsla ─────────────────────────────────
    def update(self, dt):
        self._t += dt * 1000.0
        hub = self.hub
        player, amma = getattr(hub, "player", None), getattr(hub, "amma", None)
        if player is None or amma is None:
            return
        pos = (float(player.pos.x), float(player.pos.y))
        if self._last_pos is not None:
            dx, dy = pos[0] - self._last_pos[0], pos[1] - self._last_pos[1]
            self.walked += (dx * dx + dy * dy) ** 0.5
        self._last_pos = pos
        if self.hint and self.walked >= HINT_WALK_PX:
            self.hint = False
        r = HUB["interact_radius"]
        near = (player.pos - amma.pos).length_squared() <= r * r
        if near and not self._near and not self.bubble_visible():
            if self.shown_ms is None or self._t - self.shown_ms >= BUBBLE_GAP_MS:
                self.show()
        self._near = near
        if self.mark is not None and getattr(hub, "panel", None) == self.mark:
            self.mark = None

    # ── Myndir (cache) ────────────────────────────
    def _font(self, size=FONT_SIZE):
        return self.game.assets.font(size)

    def lines(self, text=None):
        text = self.choice.text if text is None else text
        return wrap_lines(self._font(), text, BUBBLE_MAX_W - 2 * BUBBLE_PAD_X)

    def bubble_image(self, below=False):
        key = ("bubble", self.choice.text, below)
        img = self._cache.get(key)
        if img is None:
            img = self._build_bubble(self.lines(), below)
            self._remember(key, img)
        return img

    def _build_bubble(self, lines, below):
        font = self._font()
        lh = font.get_linesize()
        tw = max((font.size(line)[0] for line in lines), default=0)
        w = min(BUBBLE_MAX_W, _snap(tw + 2 * BUBBLE_PAD_X + PX - 1))
        h = _snap(len(lines) * lh - (lh - font.get_height()) + 2 * BUBBLE_PAD_Y + PX - 1)
        tail = BUBBLE_TAIL * PX
        img = pygame.Surface((w, h + tail), pygame.SRCALPHA)
        img.fill((0, 0, 0, 0))
        by = tail if below else 0
        edge, bg = pygame.Color(BUBBLE_EDGE), pygame.Color(BUBBLE_BG)
        # Kassi með skornum hornum (2 px net) og 2 px ramma.
        img.fill(edge, (PX, by, w - 2 * PX, h))
        img.fill(edge, (0, by + PX, w, h - 2 * PX))
        img.fill(bg, (2 * PX, by + PX, w - 4 * PX, h - 2 * PX))
        img.fill(bg, (PX, by + 2 * PX, w - 2 * PX, h - 4 * PX))
        # Halinn: þrep að Ömmu (miðja kassans).
        cx = _snap(w // 2)
        for i in range(BUBBLE_TAIL):
            half = (BUBBLE_TAIL - i) * PX
            y = (by + h - PX + i * PX) if not below else (tail - PX - i * PX)
            width = max(PX, half - PX)
            img.fill(edge, (cx - width, y, 2 * width, PX))
            if i < BUBBLE_TAIL - 1 and width > PX:
                img.fill(bg, (cx - width + PX, y, 2 * width - 2 * PX, PX))
        color = pygame.Color(BUBBLE_TEXT)
        for k, line in enumerate(lines):
            text = font.render(line, False, color)
            img.blit(text, ((w - text.get_width()) // 2, by + BUBBLE_PAD_Y + k * lh))
        return img

    def _text_image(self, key, text, size, color):
        ck = (key, text, size)
        img = self._cache.get(ck)
        if img is None:
            img = self._font(size).render(text, False, pygame.Color(color)).copy()
            self._remember(ck, img)
        return img

    def _remember(self, key, img):
        """V50: í _cache með þaki CACHE_MAX; elsta færslan fer fyrst."""
        cache = self._cache
        while len(cache) >= CACHE_MAX:
            cache.pop(next(iter(cache)))
        cache[key] = img

    # ── Staðsetning ───────────────────────────────
    def _cam(self):
        cam = getattr(self.hub, "camera", None)
        return cam.offset() if cam is not None else (0, 0)

    def bubble_rect(self, below=False):
        """(rect á skjánum, below): blaðran yfir Ömmu, eða undir stólnum ef hún myndi
        hylja Sunnu."""
        img = self.bubble_image(below)
        slot = SLOTS["bladra"]
        ox, oy = self._cam()
        amma = self.hub.amma
        ww = img.get_width() // SCALE
        left = slot["center_x"] - ww // 2
        lo, hi = slot["clamp_x"]
        left = max(lo, min(left, hi - ww))
        if below:
            top = int(amma.pos.y) + CHAIR_BOTTOM + slot["gap"]
        else:
            top = int(amma.pos.y) - AMMA_HEAD_DY - slot["gap"] - img.get_height() // SCALE
        return pygame.Rect((left - ox) * SCALE, (top - oy) * SCALE,
                           img.get_width(), img.get_height())

    def _covers_sunna(self, rect):
        p = getattr(self.hub, "player", None)
        if p is None:
            return False
        ox, oy = self._cam()
        l, u, r, d = SUNNA_BOX
        box = pygame.Rect((int(p.pos.x) - l - ox) * SCALE, (int(p.pos.y) - u - oy) * SCALE,
                          (l + r) * SCALE, (u + d) * SCALE)
        return rect.colliderect(box)

    def placement(self):
        rect = self.bubble_rect(False)
        if self._covers_sunna(rect):
            return self.bubble_rect(True), True
        return rect, False

    # ── Teikning ──────────────────────────────────
    def _alpha(self):
        age = self._t - self.shown_ms
        k = min(1.0, age / BUBBLE_FADE_MS, (BUBBLE_MS - age) / BUBBLE_FADE_MS)
        return max(0, min(255, int(255 * k)))

    def draw_screen(self, surf):
        if getattr(self.hub, "panel", None) is None and self.bubble_visible():
            rect, below = self.placement()
            img = self.bubble_image(below)
            img.set_alpha(self._alpha())
            surf.blit(img, rect)
        if self.hint:
            text = story.line_options(story.FIRST_VISIT_HINT)[0]
            img = self._text_image("hint", text, HINT_SIZE, HINT_COLOR)
            surf.blit(img, HINT_POS)

    def draw_emissive(self, surf, cam, alpha):
        if self.mark is None:
            return
        hub = self.hub
        prop = hub.amma if self.mark == "amma" else hub.chest
        if prop is None or (self.mark == "amma" and self.bubble_visible()):
            return
        ox, oy = cam
        bob = 1 if int(self._t // MARK_BOB_MS) % 2 else 0
        top = int(prop.pos.y) - (AMMA_HEAD_DY if self.mark == "amma" else 8)
        x0, y0 = int(prop.pos.x) - ox, top - MARK_DY - bob - oy
        for i, (dx, dy) in enumerate(MARK_CELLS):
            surf.fill(MARK_HI if i == 2 else MARK_COLOR, (x0 + dx, y0 + dy, 1, 1))

    def draw_panel_overlay(self, panel_id, surf):
        if panel_id != "amma" or self.choice is None or not self.choice.text:
            return
        img = self._text_image("panel", self.choice.text, PANEL_LINE["size"], PANEL_LINE_COLOR)
        surf.blit(img, img.get_rect(center=PANEL_LINE["pos"]))


FEATURE = AmmaTalar


def bubble_line_count(assets, text):
    """Línufjöldi textans í blöðrunni (prófið test_every_line_fits_bubble)."""
    return len(wrap_lines(assets.font(FONT_SIZE), text, BUBBLE_MAX_W - 2 * BUBBLE_PAD_X))


__all__ = ["AmmaTalar", "FEATURE", "wrap_lines", "bubble_line_count"]
