"""Camera: fylgir leikmanni, klemmd við jaðra hæðar, screen shake (kafli 16).

Hristingur: max_offset_px × trauma² × noise(time × freq_hz) × shake_scale,
þar sem noise er deterministic summa af sínusum og skilar (x, y) í [-1, 1].

Áfangi 2 · P09: tveir aukaliðir í offset(), sjálfgildi núll (þá er allt eins og áður):
- framsýn (look): hliðrun í miðunarátt, nálgast set_look-markið mjúklega í update();
  klemmd svo sýnin fari ekki út fyrir mörkin; engin þegar sýnin er læst eða svæðið
  er minna en skjárinn. Hún er ekki hristingur og skalast ekki með shake_scale.
- bakslag (kick): kippur sem dofnar hratt; skalast með shake_scale eins og hristingur.
`pos` er óbreytt: leikurinn stýrir því og próf lesa það.
"""

import math

from pygame.math import Vector2

from ..config import SHAKE, VIEW

# Lögun noise-fallsins (ekki spilunartölur): tvær sínusbylgjur per ás.
# Vægin summast í 1.0 svo útkoman er alltaf í [-1, 1].
_NOISE_X = ((0.6, 1.0, 0.0), (0.4, 2.17, 1.3))   # (vægi, tíðni, fasi)
_NOISE_Y = ((0.6, 1.13, 2.1), (0.4, 2.71, 0.4))

# ── Áfangi 2 · P09: sjónrænir fastar (ekki spilun) ──
LOOK_MAX_PX = 24.0          # mesta framsýn í heims-px
LOOK_TAU_S = 0.12           # tímafasti eftirfylgdar framsýnar
LOOK_EPS_PX = 0.01          # nær markinu nákvæmlega þegar munurinn er minni
KICK_TAU_S = 0.05           # tímafasti bakslags (horfið á ~100–150 ms)
KICK_EPS_PX = 0.1           # bakslag minna en þetta verður 0
KICK_MAX_PX = 6.0           # samanlagt bakslag fer aldrei yfir þetta


def _wave(t, parts):
    return sum(w * math.sin(f * t + p) for w, f, p in parts)


def noise(t):
    """Deterministic 2D noise í [-1, 1] × [-1, 1]."""
    return _wave(t, _NOISE_X), _wave(t, _NOISE_Y)


def _clamp_len(vec, limit):
    if limit <= 0:
        return Vector2(0, 0)
    ls = vec.length_squared()
    if ls > limit * limit:
        vec = vec * (limit / math.sqrt(ls))
    return vec


class Camera:
    def __init__(self, view=VIEW):
        self.view = (int(view[0]), int(view[1]))
        self.pos = Vector2(0, 0)
        self.prev_pos = Vector2(0, 0)
        self.trauma = 0.0
        self.shake_scale = 1.0
        self.time = 0.0
        self.world_w = self.view[0]
        self.world_h = self.view[1]
        self.locked = None  # (x, y, w, h) í heims-px eða None
        # P09: framsýn og bakslag (heims-px), sjálfgildi núll
        self.look = Vector2(0, 0)
        self.prev_look = Vector2(0, 0)
        self.look_target = Vector2(0, 0)
        self.kick_vec = Vector2(0, 0)
        self.prev_kick = Vector2(0, 0)

    # ── Jaðrar ────────────────────────────────────
    def set_bounds(self, world_w, world_h):
        self.world_w = world_w
        self.world_h = world_h

    def lock(self, rect=None):
        """Læsir sýn við rétthyrning (x, y, w, h); None aflæsir."""
        if rect is None:
            self.locked = None
        else:
            x, y, w, h = rect[0], rect[1], rect[2], rect[3]
            self.locked = (x, y, w, h)

    def _bounds(self):
        if self.locked is not None:
            return self.locked
        return (0, 0, self.world_w, self.world_h)

    @staticmethod
    def _clamp_axis(value, lo, size, view):
        if size <= view:
            return lo + (size - view) / 2
        return max(lo, min(lo + size - view, value))

    # ── Hreyfing ──────────────────────────────────
    def follow(self, target):
        bx, by, bw, bh = self._bounds()
        x = target[0] - self.view[0] / 2
        y = target[1] - self.view[1] / 2
        self.pos.x = self._clamp_axis(x, bx, bw, self.view[0])
        self.pos.y = self._clamp_axis(y, by, bh, self.view[1])

    def snap(self):
        self.prev_pos = Vector2(self.pos)
        # P09: framsýn og bakslag byrja í núlli eftir stökk (ný hæð, salur, debug)
        self.look = Vector2(0, 0)
        self.prev_look = Vector2(0, 0)
        self.kick_vec = Vector2(0, 0)
        self.prev_kick = Vector2(0, 0)

    # ── Framsýn og bakslag (P09) ──────────────────
    def set_look(self, vec):
        """Mark framsýnar í heims-px (klemmt við LOOK_MAX_PX); update() nálgast það."""
        self.look_target = _clamp_len(Vector2(vec), LOOK_MAX_PX)

    def kick(self, vec):
        """Kippur í stefnu vec (heims-px). Bakslög leggjast saman en fara ekki yfir
        það stærsta af núverandi og nýja (og aldrei yfir KICK_MAX_PX)."""
        vec = Vector2(vec)
        limit = min(KICK_MAX_PX, max(self.kick_vec.length(), vec.length()))
        self.kick_vec = _clamp_len(self.kick_vec + vec, limit)

    def _update_look(self, dt):
        target = self.look_target if self.locked is None else Vector2(0, 0)
        diff = target - self.look
        if diff.length_squared() <= LOOK_EPS_PX * LOOK_EPS_PX:
            self.look = Vector2(target)
        elif dt > 0:
            self.look += diff * (1.0 - math.exp(-dt / LOOK_TAU_S))

    def _update_kick(self, dt):
        if self.kick_vec.x == 0.0 and self.kick_vec.y == 0.0:
            return
        if dt > 0:
            self.kick_vec *= math.exp(-dt / KICK_TAU_S)
        if self.kick_vec.length_squared() < KICK_EPS_PX * KICK_EPS_PX:
            self.kick_vec = Vector2(0, 0)

    # ── Hristingur ────────────────────────────────
    def add_trauma(self, amount):
        self.trauma = min(1.0, self.trauma + amount)

    def update(self, dt):
        self.prev_pos = Vector2(self.pos)
        self.trauma = max(0.0, self.trauma - SHAKE["decay_per_s"] * dt)
        self.time += dt
        self.prev_look = Vector2(self.look)
        self.prev_kick = Vector2(self.kick_vec)
        self._update_look(dt)
        self._update_kick(dt)

    def shake(self):
        """Núverandi hliðrun hristings í heims-px (x, y)."""
        if self.trauma <= 0.0 or self.shake_scale <= 0.0:
            return 0.0, 0.0
        amp = SHAKE["max_offset_px"] * self.trauma ** 2 * self.shake_scale
        nx, ny = noise(self.time * SHAKE["freq_hz"])
        return amp * nx, amp * ny

    def _look_axis(self, value, look, lo, size, view):
        """value + look klemmt við mörkin (en aldrei verr en value sjálft)."""
        if look == 0.0 or size <= view:
            return value
        hi = lo + size - view
        return max(min(lo, value), min(max(hi, value), value + look))

    def kick_offset(self, alpha=1.0):
        """Bakslag í heims-px, skalað með shake_scale (0 við Screen shake 0%)."""
        if self.shake_scale <= 0.0:
            return 0.0, 0.0
        kx = self.prev_kick.x + (self.kick_vec.x - self.prev_kick.x) * alpha
        ky = self.prev_kick.y + (self.kick_vec.y - self.prev_kick.y) * alpha
        return kx * self.shake_scale, ky * self.shake_scale

    def offset(self, alpha=1.0):
        x = self.prev_pos.x + (self.pos.x - self.prev_pos.x) * alpha
        y = self.prev_pos.y + (self.pos.y - self.prev_pos.y) * alpha
        if self.locked is None and (self.look.x or self.look.y
                                    or self.prev_look.x or self.prev_look.y):
            lx = self.prev_look.x + (self.look.x - self.prev_look.x) * alpha
            ly = self.prev_look.y + (self.look.y - self.prev_look.y) * alpha
            bx, by, bw, bh = self._bounds()
            x = self._look_axis(x, lx, bx, bw, self.view[0])
            y = self._look_axis(y, ly, by, bh, self.view[1])
        sx, sy = self.shake()
        kx, ky = self.kick_offset(alpha)
        return int(round(x + sx + kx)), int(round(y + sy + ky))
