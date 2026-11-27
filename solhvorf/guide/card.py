"""GuideCard (v3 · V10): regluspjaldið í `layout.HUD["guide"]`, eitt í einu.

Rammi (392, 124, 496, 56), beint undir borðareitnum (y 76–116): spjald í stíl
viðmótsins (`ui.widgets.panel_surface`), mynd vinstra megin (sprite ×2, ×1 ef hún kemst
ekki fyrir), titill 22 px í `UI["focus"]` og lína 18 px í `UI["text"]`. Lína sem kemst
ekki í `card_text_w` (428 px) brotnar í tvær 16 px línur og ramminn verður
`card_tall_h` (74 px) hár.

Spjaldið rennur inn á `card_in_ms` (niður um `card_slide_px` og dofnar inn), sést í
`card_show_ms` og dofnar á `card_out_ms`. Nýtt spjald meðan annað sést: það gamla dofnar
út á sama stað (víxldofnun). Tíminn líður aðeins í `update` (uppfærsla runsins).
Myndin er sett saman einu sinni per spjald og geymd í cache; teiknað er með blit.
"""

import pygame

from ..config import COLORS, UI
from ..core.easing import ease_out_cubic
from ..combat.collision import TELEGRAPH_CORE_DIM
from ..ui import layout
from ..ui.widgets import panel_surface
from . import G

ALPHA_MAX = 255
IMAGE_CACHE_MAX = 24
# Innra skipulag spjaldsins (px frá efra vinstra horni rammans)
PIC_LEFT = 8                        # myndareiturinn: x 8–58 (innan innri rammans)
PIC_W = 50
PIC_MARGIN = 2                      # myndin má ná að 2 px frá brún rammans lóðrétt
TEXT_X = 60                         # texti byrjar hér; nær `card_text_w` til hægri
TITLE_Y = 18                        # lóðrétt miðja titils
LINE_Y = 39                         # lóðrétt miðja (fyrstu) línu
LINE_STEP = 18                      # tvær 16 px línur: önnur 18 px neðar
RING_R = 7                          # „rautt þýðir hætta“: hringur í heims-px (×2)
RING_SIZE = 2 * RING_R + 3


def wrap_line(font, text, width):
    """Lína sem kemst ekki fyrir brotnar í TVÆR línur: við það orðabil sem gerir lengri
    línuna sem stysta (jafnar línur). Ef engin skipting í tvennt dugar er brotið gráðugt
    í fleiri línur (card_fits hafnar því)."""
    words = str(text).split()
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        widest = max(font.size(a)[0], font.size(b)[0])
        if best is None or widest < best[0]:
            best = (widest, [a, b])
    if best is not None and best[0] <= width:
        return best[1]
    lines, cur = [], ""
    for word in words:
        cand = word if not cur else f"{cur} {word}"
        if cur and font.size(cand)[0] > width:
            lines.append(cur)
            cur = word
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def card_layout(assets, title, line):
    """(hæð, [(texti, stærð, litur, (x, y) miðja-vinstri)]) spjaldsins."""
    text_w = G("card_text_w")
    rows = [(title, G("card_title_size"), UI["focus"], (TEXT_X, TITLE_Y))]
    size = G("card_line_size")
    if assets.font(size).size(line)[0] <= text_w:
        rows.append((line, size, UI["text"], (TEXT_X, LINE_Y)))
        return layout.HUD["guide"]["rect"][3], rows
    small = G("card_small_size")
    for i, part in enumerate(wrap_line(assets.font(small), line, text_w)):
        rows.append((part, small, UI["text"], (TEXT_X, LINE_Y + i * LINE_STEP)))
    return G("card_tall_h"), rows


def card_fits(assets, title, line):
    """True ef titill og lína rúmast í spjaldinu (mest tvær línur í `card_text_w`)."""
    text_w = G("card_text_w")
    if assets.font(G("card_title_size")).size(title)[0] > text_w:
        return False
    if assets.font(G("card_line_size")).size(line)[0] <= text_w:
        return True
    small = assets.font(G("card_small_size"))
    parts = wrap_line(small, line, text_w)
    return len(parts) <= 2 and all(small.size(p)[0] <= text_w for p in parts)


def _ring_image():
    """Rauður hringur eins og telegraph á gólfinu (dökkur kjarni, rauð lína), ×2."""
    color = pygame.Color(COLORS["danger"])
    core = pygame.Color(*(int(c * TELEGRAPH_CORE_DIM) for c in color[:3]))
    small = pygame.Surface((RING_SIZE, RING_SIZE), pygame.SRCALPHA)
    small.fill((0, 0, 0, 0))
    c = RING_SIZE // 2
    pygame.draw.circle(small, core, (c, c), RING_R)
    pygame.draw.circle(small, color, (c, c), RING_R, 1)
    return pygame.transform.scale(small, (RING_SIZE * 2, RING_SIZE * 2))


def picture_image(assets, picture):
    """Mynd spjaldsins (óskölluð að ×2) eða None. picture: nafn sprite, ("eyes", nafn),
    ("elite", nafn), "ring" eða None."""
    if picture is None or assets is None:
        return None
    if picture == "ring":
        return _ring_image()
    try:
        if isinstance(picture, (tuple, list)):
            mode, name = picture
            if mode == "eyes":
                return assets.sprite(name, eyes=True)
            if mode == "elite":
                return assets.sprite(name, elite=True)
            return assets.sprite(name)
        return assets.sprite(picture)
    except KeyError:
        return None


def build_card(assets, title, line, picture):
    """Heil mynd spjaldsins (ógegnsæ) í stærð rammans."""
    w = layout.HUD["guide"]["rect"][2]
    h, rows = card_layout(assets, title, line)
    img = panel_surface((w, h)).copy()
    pic = picture_image(assets, picture)
    if pic is not None:
        pw, ph = pic.get_size()
        scale = G("card_pic_scale")
        if picture != "ring":               # hringurinn er þegar ×2
            if pw * scale > PIC_W or ph * scale > h - 2 * PIC_MARGIN:
                scale = 1
            if scale != 1:
                pic = pygame.transform.scale(pic, (pw * scale, ph * scale))
        pw, ph = pic.get_size()
        img.blit(pic, (PIC_LEFT + (PIC_W - pw) // 2, (h - ph) // 2))
    for text, size, color, (x, y) in rows:
        t = assets.font(size).render(text, True, pygame.Color(color))
        img.blit(t, t.get_rect(midleft=(x, y)))
    return img


class _Shown:
    """Spjald á skjánum: auðkenni, mynd, aldur og dofnun."""

    def __init__(self, card_id, image, urgent, kind):
        self.card_id = card_id
        self.image = image
        self.urgent = bool(urgent)
        self.kind = kind
        self.age_ms = 0.0
        self.fade_ms = None             # ms frá því dofnunin hófst (None = ekki byrjuð)
        self.fade_from = ALPHA_MAX

    def alpha_in(self):
        k = min(1.0, self.age_ms / G("card_in_ms")) if G("card_in_ms") > 0 else 1.0
        return ease_out_cubic(k)

    def alpha(self):
        if self.fade_ms is not None:
            out = G("card_out_ms")
            k = 1.0 - (self.fade_ms / out if out > 0 else 1.0)
            return max(0, int(round(self.fade_from * max(0.0, k))))
        return max(0, min(ALPHA_MAX, int(round(ALPHA_MAX * self.alpha_in()))))

    def offset(self):
        if self.fade_ms is not None:
            return 0
        return -int(round(G("card_slide_px") * (1.0 - self.alpha_in())))

    def start_fade(self):
        if self.fade_ms is None:
            self.fade_from = self.alpha()
            self.fade_ms = 0.0
            return True
        return False

    @property
    def done(self):
        return self.fade_ms is not None and self.fade_ms >= G("card_out_ms")


class GuideCard:
    def __init__(self, assets):
        self.assets = assets
        self.current = None             # _Shown
        self.fading = None              # fyrra spjaldið meðan það dofnar út
        self._images = {}

    # ── Staða ─────────────────────────────────────
    @property
    def idle(self):
        """Ekkert spjald sést (hvorki það sem er sýnt né það sem dofnar)."""
        return self.current is None and self.fading is None

    @property
    def card_id(self):
        return self.current.card_id if self.current is not None else None

    def rect(self, card=None):
        """Rammi spjaldsins á skjánum (án hliðrunar innkomunnar)."""
        card = self.current if card is None else card
        x, y, w, h = layout.HUD["guide"]["rect"]
        if card is not None:
            h = card.image.get_height()
        return pygame.Rect(x, y, w, h)

    # ── Aðgerðir ──────────────────────────────────
    def image(self, card_id, title, line, picture):
        key = (card_id, title, line)
        img = self._images.get(key)
        if img is None:
            if len(self._images) >= IMAGE_CACHE_MAX:
                self._images.clear()
            img = build_card(self.assets, title, line, picture)
            self._images[key] = img
        return img

    def show(self, card_id, title, line, picture, urgent=False, kind="normal"):
        """Nýtt spjald; það sem sást dofnar út á sama stað. Skilar True ef spjald fór að
        dofna við þetta (biðtíminn milli spjalda telst frá því)."""
        faded = False
        cur = self.current
        if cur is not None and cur.card_id == card_id and cur.fade_ms is None:
            # Sama spjald sést þegar: það helst og tíminn byrjar aftur (ekkert tvöfalt).
            cur.age_ms = min(cur.age_ms, float(G("card_in_ms")))
            return False
        if cur is not None:
            faded = cur.start_fade()
            self.fading = cur
        img = self.image(card_id, title, line, picture)
        self.current = _Shown(card_id, img, urgent, kind)
        return faded

    def dismiss(self):
        """Spjaldið sem sést dofnar út (True ef dofnun hófst)."""
        if self.current is None:
            return False
        return self.current.start_fade()

    def update(self, ms):
        """Tíminn líður; skilar True ef spjald fór að dofna sjálft í þessu skrefi."""
        started = False
        fading = self.fading
        if fading is not None:
            fading.fade_ms += ms
            if fading.done:
                self.fading = None
        cur = self.current
        if cur is not None:
            if cur.fade_ms is not None:
                cur.fade_ms += ms
                if cur.done:
                    self.current = None
            else:
                cur.age_ms += ms
                if cur.age_ms >= G("card_in_ms") + G("card_show_ms"):
                    started = cur.start_fade()
        return started

    def clear(self):
        self.current = None
        self.fading = None

    # ── Teikning ──────────────────────────────────
    def _blit(self, surf, card):
        a = card.alpha()
        if a <= 0:
            return
        rect = self.rect(card)
        pos = (rect.x, rect.y + card.offset())
        img = card.image
        if a >= ALPHA_MAX:
            surf.blit(img, pos)
            return
        img.set_alpha(a)
        surf.blit(img, pos)
        img.set_alpha(None)

    def draw(self, surf):
        if self.fading is not None:
            self._blit(surf, self.fading)
        if self.current is not None:
            self._blit(surf, self.current)
