"""Skipti milli skjáa (v3 · V41): iris, spjald milli hæða og rennsli milli valmynda.

`PostFX.start_fade(snapshot, ms, iris=None, card=None, slide=None)` (render/fx.py) geymir
færibreyturnar í `Transition` (`make`), og `PostFX.draw` lætur hann teikna fade-ið þegar
`iris`, `card` eða `slide` er gefið; annars er alpha-fade PostFX óbreytt. `fading` er
satt til 2 × `ms` eins og áður og ekkert hér bíður: aðeins teikning, svo rökfræði og
atburðarás leiksins eru þær sömu með og án skiptanna (`--smoke`).

- **Stigi** (`ms` = TIMING["stair_fade_ms"] = 800, alls 1600 ms): 0–300 ms lokast iris á
  Sunnu yfir gömlu myndinni (radíus 760 → 0 í 2 px þrepum); 300–1100 ms spjald hæðar á
  svörtu („2. hæð“, heiti hæðar í hástöfum, lína hæðar og merki); 1100–1400 ms opnast iris
  um nýja stöðu Sunnu yfir nýju hæðinni; eftir það ekkert. Aðrar lengdir skalast.
- **Dauði** (`PostFX.fade_out(ms, iris=…)`): `draw_death_iris` lokar hring á lampanum;
  radíus = (1 − alpha / 255) × 760 px í 2 px þrepum, alpha úr `fade_out_alpha()` (sama ferli).
- **Rennsli** (`slide` = +1 áfram, −1 til baka; `UI_SLIDE_MS` = 120): gamla myndin rennur
  út til hliðar í 2 px þrepum yfir lifandi nýju myndina; eftir 120 ms ekkert.

Iris er teiknaður á EINN forúthlutaðan maska í stærð skjásins (litlykill, enginn
per-pixel alfa): hringur í lit lykilsins á svörtu, endurteiknaður aðeins þegar miðja eða
radíus breytist. Maskinn og spjaldið losna þegar skiptunum lýkur (`release`).

`fade`, `fade_out` og `slide` eru hjálparföll fyrir kallendur: þau nota nýju undirskrift
`Game.fade`/`PostFX` ef hún er til og falla annars á þá gömlu (án iris, spjalds og
rennslis), svo kóðinn virkar líka án krókanna í fx.py og game.py.
"""

import inspect
import weakref

import pygame

from .. import strings
from ..config import COLORS, PALETTE, SCALE, UI, WINDOW
from ..sprites import EXTRA_SPRITES, SPRITES
from ..ui.pixelfont import PixelFont

UI_SLIDE_MS = 120               # rennsli milli valmyndaskjáa (í stað 250 ms fade)
UI_PX = 2                       # 2 px þrep (net viðmótsins)

# ── Iris ──
IRIS_MAX_R = 760                # radíus opins iris (px á skjá)
IRIS_KEY = (255, 0, 255)        # litlykill maskans (gegnsætt)
BLACK = (0, 0, 0)

# ── Tímalína stigans (miðað við 2 × 800 = 1600 ms; aðrar lengdir skalast) ──
STAIR_TOTAL_MS = 1600.0
IRIS_CLOSE_END = 300.0          # iris lokast á gömlu hæðinni
CARD_END = 1100.0               # spjaldið á svörtu
IRIS_OPEN_END = 1400.0          # iris opnast á nýju hæðinni

# ── Spjaldið milli hæða ──
CARD_FLOOR_SCALE = 4            # „2. hæð“ í STORT ×4
CARD_NAME_SCALE = 6             # heiti hæðar í STORT ×6 (V13: aðeins jafnir margfaldarar)
CARD_LINE_SCALE = 2             # lína hæðar í STORT ×2
EMBLEM_SCALE = 4                # merki hæðar 32 × 32 → 128 × 128
CARD_GAPS = (16, 12, 18)        # bil: merki–hæð, hæð–heiti, heiti–lína
CARD_PAD = 8
CARD_FLOOR_COLOR = UI["text_dim"]
CARD_NAME_COLOR = UI["text"]
CARD_LINE_COLOR = COLORS["focus"]
EMBLEMS = {"hraun": "emblem_hraun", "is": "emblem_is", "hellir": "emblem_hellir"}

_SIG_CACHE = {}                 # (fall, nafn) -> bool (undirskrift þekkt)


# ── Hjálparföll kallenda ──────────────────────────
def _accepts(fn, name):
    """True ef kallanlega `fn` tekur lykilorðið `name` (nýja undirskriftin)."""
    func = getattr(fn, "__func__", fn)
    key = (func, name)
    hit = _SIG_CACHE.get(key)
    if hit is None:
        try:
            params = inspect.signature(fn).parameters
        except (TypeError, ValueError):
            hit = False
        else:
            hit = name in params or any(p.kind is p.VAR_KEYWORD for p in params.values())
        _SIG_CACHE[key] = hit
    return hit


def fade(game, ms, iris=None, card=None):
    """`game.fade(ms, iris=…, card=…)`; án krókanna: `fx.start_fade(…, iris=…, card=…)` ef
    PostFX tekur þau, annars venjulegt `game.fade(ms)`."""
    if iris is None and card is None:
        game.fade(ms)
        return
    if _accepts(game.fade, "iris"):
        game.fade(ms, iris=iris, card=card)
        return
    fx = getattr(game, "fx", None)
    if fx is not None and _accepts(fx.start_fade, "iris"):
        fx.start_fade(game.screen.copy(), ms, iris=iris, card=card)
        return
    game.fade(ms)


def fade_out(fx, ms, iris=None):
    """`fx.fade_out(ms, iris=…)`; án króksins venjulegt `fx.fade_out(ms)`."""
    if iris is not None and _accepts(fx.fade_out, "iris"):
        fx.fade_out(ms, iris=iris)
    else:
        fx.fade_out(ms)


def slide(game, direction=1):
    """`game.slide(direction)`; án króksins `fx.start_fade(…, slide=…)` ef PostFX tekur það,
    annars venjulegt `game.fade()`."""
    fn = getattr(game, "slide", None)
    if fn is not None:
        fn(direction)
        return
    fx = getattr(game, "fx", None)
    if fx is not None and _accepts(fx.start_fade, "slide"):
        fx.start_fade(game.screen.copy(), UI_SLIDE_MS, slide=direction)
        return
    game.fade()


def player_point(run):
    """Kallanlegt sem skilar skjástöðu Sunnu í runinu (miðja í 2 px þrepum), eða None.
    Heldur aðeins veikri tilvísun í runið (ekkert á Game heldur liðnu runi lifandi)."""
    ref = weakref.ref(run)

    def point():
        r = ref()
        if r is None:
            return None
        player = getattr(r, "player", None)
        camera = getattr(r, "camera", None)
        if player is None or camera is None:
            return None
        ox, oy = camera.offset()
        return _snap(((player.pos.x - ox) * SCALE, (player.pos.y - oy) * SCALE))

    return point


def lamp_point(run):
    """Skjástaða lampans (Player.lamp_offset, V11) núna; miðja Sunnu ef enginn logi."""
    player, camera = run.player, run.camera
    ox, oy = camera.offset()
    off = player.lamp_offset() if hasattr(player, "lamp_offset") else None
    x, y = round(player.pos.x), round(player.pos.y)
    if off is not None:
        x, y = x + off[0], y + off[1]
    return _snap(((x - ox) * SCALE, (y - oy) * SCALE))


def _snap(pos):
    return (int(pos[0]) // UI_PX * UI_PX, int(pos[1]) // UI_PX * UI_PX)


def _point(iris):
    """Staða iris: tuple eða kallanlegt (None ef óþekkt)."""
    if iris is None:
        return None
    p = iris() if callable(iris) else iris
    return None if p is None else _snap(p)


def iris_radius(fraction):
    """Radíus iris fyrir hlutfall 0 (lokað) – 1 (opið), í 2 px þrepum."""
    f = max(0.0, min(1.0, float(fraction)))
    return int(IRIS_MAX_R * f) // UI_PX * UI_PX


def death_radius(alpha):
    """Radíus dauða-iris fyrir alpha fade_out (0–255): (1 − alpha / 255) × 760."""
    return iris_radius(1.0 - max(0, min(255, int(alpha))) / 255.0)


# ── Maskinn (einn, sameiginlegur) ─────────────────
_MASK = {"surf": None, "state": None}


def release():
    """Maskinn losaður (skiptunum lokið, runið hætt); næsta iris smíðar hann aftur."""
    _MASK["surf"] = None
    _MASK["state"] = None


def mask_allocated():
    return _MASK["surf"] is not None


def _far_corner(size, center):
    w, h = size
    cx, cy = center
    return max((cx - x) ** 2 + (cy - y) ** 2 for x in (0, w) for y in (0, h)) ** 0.5


def draw_iris(surf, center, radius):
    """Svart utan hrings (center, radius) á `surf`; ekkert ef hringurinn nær yfir allt."""
    size = surf.get_size()
    if center is None:
        center = (size[0] // 2, size[1] // 2)
    if radius <= 0:
        surf.fill(BLACK)
        return
    if radius >= _far_corner(size, center):
        return
    mask = _MASK["surf"]
    if mask is None or mask.get_size() != size:
        mask = pygame.Surface(size)
        mask.set_colorkey(IRIS_KEY)
        _MASK["surf"] = mask
        _MASK["state"] = None
    state = (tuple(center), int(radius))
    if _MASK["state"] != state:
        mask.fill(BLACK)
        pygame.draw.circle(mask, IRIS_KEY, center, int(radius))
        _MASK["state"] = state
    surf.blit(mask, (0, 0))


def draw_death_iris(surf, iris, alpha):
    """Dauðinn: iris lokast á lampann (`iris`: staða eða kallanlegt) eftir alpha fade_out."""
    a = max(0, min(255, int(alpha)))
    if a <= 0:
        return
    draw_iris(surf, _point(iris), death_radius(a))


# ── Spjaldið ──────────────────────────────────────
def grid_image(name, scale):
    """Mynd grids `name` (SPRITES/EXTRA_SPRITES) ×scale án útlínu (SRCALPHA); None ef vantar."""
    spec = SPRITES.get(name) or EXTRA_SPRITES.get(name)
    if spec is None:
        return None
    rows = spec["grid"]
    w, h = len(rows[0]), len(rows)
    img = pygame.Surface((w * scale, h * scale), pygame.SRCALPHA)
    img.fill((0, 0, 0, 0))
    eye = spec.get("eye")
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            color = eye if ch == "*" and eye else PALETTE.get(ch)
            if color is None:
                continue
            img.fill(pygame.Color(color), (x * scale, y * scale, scale, scale))
    return img


def card_texts(n, biome_id):
    """(„{n}. hæð“, HEITI, lína) spjaldsins."""
    saga = getattr(strings, "SAGA", {}) or {}
    floor = saga.get("floor_title", "{n}. hæð").format(n=n)
    name = strings.BIOME_NAMES.get(biome_id, "").upper()
    line = (saga.get("floor_lines") or {}).get(biome_id, "")
    return floor, name, line


def build_card(n, biome_id, bg=BLACK):
    """Spjald hæðar á svörtu (ógegnsæ mynd): merki ×4, „{n}. hæð“ ×4, HEITI ×6, lína ×2."""
    floor, name, line = card_texts(n, biome_id)
    parts = []
    emblem = grid_image(EMBLEMS.get(biome_id, ""), EMBLEM_SCALE)
    if emblem is not None:
        parts.append(emblem)
    for text, scale, color in ((floor, CARD_FLOOR_SCALE, CARD_FLOOR_COLOR),
                               (name, CARD_NAME_SCALE, CARD_NAME_COLOR),
                               (line, CARD_LINE_SCALE, CARD_LINE_COLOR)):
        if text:
            parts.append(PixelFont("stort", scale).render(text, False, pygame.Color(color)))
    gaps = list(CARD_GAPS[-(len(parts) - 1):]) if len(parts) > 1 else []
    w = max(p.get_width() for p in parts) + 2 * CARD_PAD
    h = sum(p.get_height() for p in parts) + sum(gaps) + 2 * CARD_PAD
    w, h = (w + 1) // UI_PX * UI_PX, (h + 1) // UI_PX * UI_PX
    img = pygame.Surface((w, h))
    img.fill(bg)
    y = CARD_PAD
    for i, part in enumerate(parts):
        x = (w - part.get_width()) // 2 // UI_PX * UI_PX
        img.blit(part, (x, y))
        y += part.get_height() + (gaps[i] if i < len(gaps) else 0)
    return img


# ── Skiptin ───────────────────────────────────────
class Transition:
    """Teiknar eitt fade PostFX með iris, spjaldi eða rennsli (sjá einingarlýsinguna)."""

    def __init__(self, ms, iris=None, card=None, slide=None):
        self.ms = float(ms)
        self.iris = iris
        self.card = card
        self.slide = slide
        k = 2.0 * self.ms / STAIR_TOTAL_MS
        self.close_end = IRIS_CLOSE_END * k
        self.card_end = CARD_END * k
        self.open_end = IRIS_OPEN_END * k
        self.close_pos = _point(iris)          # staða Sunnu á gömlu myndinni
        self._card_img = None
        self.done = False

    # ── Fasar (ms frá upphafi) ──
    def phase(self, t):
        """"slide", "close", "card", "open" eða "done"."""
        if self.slide is not None:
            return "slide" if t < self.ms else "done"
        if t < self.close_end:
            return "close"
        if t < self.card_end:
            return "card"
        if t < self.open_end:
            return "open"
        return "done"

    def card_image(self):
        if self._card_img is None and self.card is not None:
            n, biome_id = self.card
            self._card_img = build_card(n, biome_id)
        return self._card_img

    def release(self):
        self._card_img = None
        release()

    def slide_dx(self, t, width):
        """Hliðrun gömlu myndarinnar (px, 2 px þrep): 0 → ±width á self.ms."""
        k = max(0.0, min(1.0, t / self.ms)) if self.ms > 0 else 1.0
        k = 1.0 - (1.0 - k) ** 2
        dx = int(width * k) // UI_PX * UI_PX
        return -dx if (self.slide or 1) > 0 else dx

    def draw(self, surf, snapshot, t):
        phase = self.phase(t)
        if phase == "done":
            if not self.done:
                self.done = True
                self.release()
            return
        if phase == "slide":
            if snapshot is not None:
                surf.blit(snapshot, (self.slide_dx(t, surf.get_width()), 0))
            return
        if phase == "close":
            if snapshot is not None:
                surf.blit(snapshot, (0, 0))
            if self.iris is not None:
                k = 1.0 - t / self.close_end if self.close_end > 0 else 0.0
                draw_iris(surf, self.close_pos, iris_radius(k))
            else:
                _alpha_black(surf, t / self.close_end if self.close_end > 0 else 1.0)
            return
        if phase == "card":
            surf.fill(BLACK)
            img = self.card_image()
            if img is not None:
                w, h = surf.get_size()
                surf.blit(img, ((w - img.get_width()) // 2 // UI_PX * UI_PX,
                                (h - img.get_height()) // 2 // UI_PX * UI_PX))
            return
        # open
        span = self.open_end - self.card_end
        k = (t - self.card_end) / span if span > 0 else 1.0
        if self.iris is not None:
            draw_iris(surf, _point(self.iris), iris_radius(k))
        else:
            _alpha_black(surf, 1.0 - k)


def _alpha_black(surf, k):
    """Svart með alpha k (0–1) yfir allan skjáinn (sama mynd og PostFX notar)."""
    a = int(round(255 * max(0.0, min(1.0, k))))
    if a <= 0:
        return
    from .fx import _black_surf
    black = _black_surf(surf.get_size())
    black.set_alpha(a)
    surf.blit(black, (0, 0))


def make(ms, iris=None, card=None, slide=None):
    """Transition ef iris, card eða slide er gefið, annars None (alpha-fade PostFX)."""
    if ms <= 0 or (iris is None and card is None and slide is None):
        return None
    return Transition(ms, iris=iris, card=card, slide=slide)


__all__ = ["Transition", "UI_SLIDE_MS", "make", "fade", "fade_out", "slide", "release",
           "draw_iris", "draw_death_iris", "build_card", "card_texts", "iris_radius",
           "death_radius", "player_point", "lamp_point", "grid_image"]
