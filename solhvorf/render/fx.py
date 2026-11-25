"""PostFX (lag 7) og DamageNumbers (lag 5) (kafli 15, „Tiles, ljós og lög“; kafli 16; kafli 20).

- Blossi yfir skjáinn: litur með alpha sem dofnar línulega í 0 (kafli 16).
- Fade milli skjáa (kafli 14): gamla myndin dofnar í svart, svo dofnar svart
  burt. Eingöngu sjónrænt: skipt er um state strax og rökfræðin bíður ekki.
- Vignette við lágt lýsi: forteiknuð Surface sem dekkir jaðrana í
  COLORS["danger"]; miðjan er ósnert.

Allur tími er óskalaður (sekúndur inn í update). Má ekki flytja inn úr states/.
"""

import math

import pygame

from pygame.math import Vector2

from ..config import COLORS, DMG_NUM, OUTLINE, SCALE, UI, WINDOW
from ..core.easing import ease_in_cubic, ease_out_cubic
from ..core.pool import ObjectPool

MS_PER_S = 1000.0
ALPHA_MAX = 255
BLACK = (0, 0, 0)

# ── Vignette (útfærsluatriði, ekki spilunartölur) ──
VIGNETTE_MAX_ALPHA = 70         # mesta alpha við jaðar (strength 1); dauft, sbr. mynd 5
VIGNETTE_INNER = 0.75           # normaðri fjarlægð frá miðju þar sem dökknun byrjar
VIGNETTE_EXP = 1.6              # lögun: hve hratt dökknar út að jaðri
VIGNETTE_SHAPE_P = 3.0          # p-norm fjarlægðar (2 = sporbaugur, stærra = ferhyrndara)
VIGNETTE_GRID = (160, 90)       # reiknað í lítilli upplausn og smoothscale upp


def _build_vignette(size=WINDOW):
    gw, gh = VIGNETTE_GRID
    small = pygame.Surface((gw, gh), pygame.SRCALPHA)
    r, g, b = pygame.Color(COLORS["danger"])[:3]
    p = VIGNETTE_SHAPE_P
    span = 1.0 - VIGNETTE_INNER
    for y in range(gh):
        ny = abs((y + 0.5) / gh * 2.0 - 1.0)
        for x in range(gw):
            nx = abs((x + 0.5) / gw * 2.0 - 1.0)
            d = (nx ** p + ny ** p) ** (1.0 / p)
            t = (d - VIGNETTE_INNER) / span
            if t <= 0:
                a = 0
            else:
                a = int(round(VIGNETTE_MAX_ALPHA * min(1.0, t) ** VIGNETTE_EXP))
            small.set_at((x, y), (r, g, b, a))
    # Miðjan er 0 í litlu myndinni og helst 0 eftir skölun (aðeins brúnin blandast).
    return pygame.transform.smoothscale(small, size)


class PostFX:
    def __init__(self, size=WINDOW):
        self.size = tuple(size)
        # Blossi
        self._flash_color = None
        self._flash_alpha = 0.0
        self._flash_ms = 0.0
        self._flash_t = 0.0
        self._flash_surf = pygame.Surface(self.size)
        self._flash_fill = None
        # Fade
        self._fade_snapshot = None
        self._fade_ms = 0.0
        self._fade_t = 0.0
        self._black = pygame.Surface(self.size)
        self._black.fill(BLACK)
        # Fade út (Game over): svart sem vex og helst
        self._out_ms = 0.0
        self._out_t = 0.0
        self._out_active = False
        # Vignette
        self._vignette = None
        self.vignette_strength = 0.0

    # ── Blossi ────────────────────────────────────
    def flash(self, color, alpha, ms):
        """Litur yfir allan skjáinn; alpha dofnar línulega í 0 á ms."""
        if ms <= 0 or alpha <= 0:
            return
        self._flash_color = tuple(pygame.Color(color))[:3]
        self._flash_alpha = float(alpha)
        self._flash_ms = float(ms)
        self._flash_t = 0.0

    def flash_alpha(self):
        if self._flash_color is None or self._flash_t >= self._flash_ms:
            return 0.0
        return self._flash_alpha * (1.0 - self._flash_t / self._flash_ms)

    # ── Fade ──────────────────────────────────────
    def start_fade(self, snapshot, ms):
        """Snapshot dofnar í svart á ms, svo dofnar svart burt á ms."""
        if ms <= 0:
            return
        self._fade_snapshot = snapshot
        self._fade_ms = float(ms)
        self._fade_t = 0.0

    @property
    def fading(self):
        return self._fade_ms > 0 and self._fade_t < 2 * self._fade_ms

    def fade_out(self, ms):
        """Svart sem vex úr gegnsæju í alsvart á ms og helst (Game over, kafli 14)."""
        self._out_ms = max(0.0, float(ms))
        self._out_t = 0.0
        self._out_active = True

    def fade_out_alpha(self):
        if not self._out_active:
            return 0
        if self._out_ms <= 0:
            return ALPHA_MAX
        return max(0, min(ALPHA_MAX, int(round(ALPHA_MAX * self._out_t / self._out_ms))))

    # ── Vignette ──────────────────────────────────
    def set_vignette(self, strength):
        self.vignette_strength = max(0.0, min(1.0, float(strength)))

    # ── Líftími ───────────────────────────────────
    def update(self, dt):
        ms = dt * MS_PER_S
        if self._flash_color is not None:
            self._flash_t += ms
            if self._flash_t >= self._flash_ms:
                self._flash_color = None
        if self._out_active and self._out_t < self._out_ms:
            self._out_t = min(self._out_ms, self._out_t + ms)
        if self._fade_ms > 0:
            self._fade_t += ms
            if self._fade_t >= 2 * self._fade_ms:
                self._fade_snapshot = None
                self._fade_ms = 0.0
                self._fade_t = 0.0

    def clear(self):
        self._flash_color = None
        self._fade_snapshot = None
        self._fade_ms = 0.0
        self._fade_t = 0.0
        self._out_active = False
        self._out_ms = 0.0
        self._out_t = 0.0
        self.vignette_strength = 0.0

    # ── Teikning (lag 7) ──────────────────────────
    def draw(self, surf):
        if self.vignette_strength > 0:
            if self._vignette is None:
                self._vignette = _build_vignette(self.size)
            a = int(round(ALPHA_MAX * self.vignette_strength))
            if a > 0:
                self._vignette.set_alpha(a)
                surf.blit(self._vignette, (0, 0))

        alpha = self.flash_alpha()
        if alpha > 0:
            if self._flash_fill != self._flash_color:
                self._flash_surf.fill(self._flash_color)
                self._flash_fill = self._flash_color
            a = int(round(alpha))
            if a > 0:
                self._flash_surf.set_alpha(a)
                surf.blit(self._flash_surf, (0, 0))

        if self.fading:
            ms, t = self._fade_ms, self._fade_t
            if t < ms:
                if self._fade_snapshot is not None:
                    surf.blit(self._fade_snapshot, (0, 0))
                a = int(round(ALPHA_MAX * t / ms))
            else:
                a = int(round(ALPHA_MAX * (1.0 - (t - ms) / ms)))
            a = max(0, min(ALPHA_MAX, a))
            if a > 0:
                self._black.set_alpha(a)
                surf.blit(self._black, (0, 0))

        a = self.fade_out_alpha()
        if a > 0:
            self._black.set_alpha(a)
            surf.blit(self._black, (0, 0))


# ── Damage numbers (kafli 16; kafli 24, pool-taflan) ──
DMG_NUM_LIFT_PX = 14            # talan byrjar yfir höfði óvinarins (heims-px), sbr. mynd 1
DMG_NUM_OUTLINE = OUTLINE       # 1 px dökk útlína (fyrir skölun), eins og á sprites
DMG_NUM_CACHE_MAX = 256
_OUTLINE_OFFSETS = ((-1, 0), (1, 0), (0, -1), (0, 1))


class DamageNumber:
    """Ein tala í poolinu: upphæð, staður (heims-px), crit og aldur (ms)."""

    def __init__(self):
        self.amount = 0
        self.pos = Vector2(0, 0)
        self.crit = False
        self.age_ms = 0.0
        self.alive = False

    def reset(self, amount, pos, crit=False):
        self.amount = int(amount)
        self.pos = Vector2(pos)
        self.crit = bool(crit)
        self.age_ms = 0.0
        self.alive = True
        return self

    @property
    def t(self):
        return min(1.0, self.age_ms / DMG_NUM["life_ms"])

    @property
    def rise(self):
        """Hve hátt talan hefur risið (heims-px): rise_px × ease_out_cubic(t)."""
        return DMG_NUM["rise_px"] * ease_out_cubic(self.t)

    @property
    def alpha(self):
        """Læsileg lengst af og dofnar í lokin: 255 × (1 − ease_in_cubic(t)); risið notar ease_out_cubic."""
        return max(0, int(round(ALPHA_MAX * (1.0 - ease_in_cubic(self.t)))))

    @property
    def size(self):
        return DMG_NUM["crit_size"] if self.crit else DMG_NUM["size"]

    @property
    def color(self):
        return COLORS["focus"] if self.crit else UI["text"]

    def world_pos(self):
        """Miðja tölunnar í heims-px."""
        return Vector2(self.pos.x, self.pos.y - DMG_NUM_LIFT_PX - self.rise)


class DamageNumbers:
    """Pooled tölur sem rísa og dofna (lag 5, teiknaðar í 1280 × 720).

    Texti er teiknaður einu sinni í cache eftir (tala, stærð, litur) og skalaður
    × SCALE með nearest-skölun, svo hann fái sama pixlaútlit og heimurinn.
    """

    def __init__(self, assets):
        self.assets = assets
        self.pool = ObjectPool(DamageNumber, DMG_NUM["pool"])
        self._cache = {}

    @property
    def count(self):
        return len(self.pool.active)

    @property
    def entries(self):
        return list(self.pool.active)

    def spawn(self, amount, pos, crit=False):
        """Ný tala; fullt pool endurnýtir þá elstu (kafli 24)."""
        num = self.pool.acquire(steal=lambda n: True)
        if num is None:
            return None
        return num.reset(amount, pos, crit)

    def update(self, dt):
        """Óskalaður tími: tölurnar halda áfram í hit stop."""
        ms = dt * MS_PER_S
        for num in self.pool.active:
            num.age_ms += ms
            if num.age_ms >= DMG_NUM["life_ms"]:
                num.alive = False
        self.pool.release_dead()

    def clear(self):
        for num in self.pool.active:
            num.alive = False
        self.pool.release_dead()

    def image(self, amount, size, color):
        key = (int(amount), int(size), color)
        img = self._cache.get(key)
        if img is not None:
            return img
        if len(self._cache) >= DMG_NUM_CACHE_MAX:
            self._cache.clear()
        font = self.assets.font(size)
        text = str(int(amount))
        body = font.render(text, False, pygame.Color(color))
        edge = font.render(text, False, pygame.Color(DMG_NUM_OUTLINE))
        w, h = body.get_size()
        small = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
        small.fill((0, 0, 0, 0))
        for ox, oy in _OUTLINE_OFFSETS:
            small.blit(edge, (1 + ox, 1 + oy))
        small.blit(body, (1, 1))
        img = pygame.transform.scale(small, (small.get_width() * SCALE,
                                             small.get_height() * SCALE))
        self._cache[key] = img
        return img

    def screen_pos(self, num, cam):
        """Miðja tölunnar á skjá: (heims-px − cam) × SCALE."""
        wp = num.world_pos()
        return ((wp.x - cam[0]) * SCALE, (wp.y - cam[1]) * SCALE)

    def draw(self, surf, cam):
        for num in self.pool.active:
            a = num.alpha
            if a <= 0:
                continue
            img = self.image(num.amount, num.size, num.color)
            x, y = self.screen_pos(num, cam)
            rect = img.get_rect(center=(round(x), round(y)))
            if a < ALPHA_MAX:
                img.set_alpha(a)
                surf.blit(img, rect)
                img.set_alpha(None)
            else:
                surf.blit(img, rect)
