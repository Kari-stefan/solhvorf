"""PostFX (lag 7) og DamageNumbers (lag 5) (kafli 15, „Tiles, ljós og lög“; kafli 16; kafli 20).

- Blossi yfir skjáinn: litur með alpha sem dofnar línulega í 0 (kafli 16).
- Fade milli skjáa (kafli 14): gamla myndin dofnar í svart, svo dofnar svart
  burt. Eingöngu sjónrænt: skipt er um state strax og rökfræðin bíður ekki.
- Vignette við lágt lýsi: forteiknuð Surface sem dekkir jaðrana í
  COLORS["danger"]; miðjan er ósnert.
- Stefnuroði við högg (P10): `hurt_from(direction)` litar jaðarinn sem höggið kom
  frá rauðan og hann dofnar á HURT_EDGE_MS; óþekkt stefna litar alla jaðra.
- Hjartsláttur (P10): `set_low_hp(True)` lætur jaðrana púlsa dauft rautt í
  hjartsláttartakti. Miðjan er ósnert; án virkra áhrifa breytir PostFX engu.
- Skjáleiftur (v3 · V19, Stillingar → Aðgengi): `flash_scale` (0–1, sjálfgefið 1)
  margfaldar alpha Blossans (`flash_alpha`); 0 slekkur á honum. Gildið er SAMEIGINLEGT
  öllum eintökum (Game og RunState hafa hvort sitt PostFX): `fx.flash_scale = k` á hvaða
  eintaki sem er og `set_flash_scale(k)` gera það sama. `Game.apply_settings` setur það;
  `addons/boss_frame.py` les það líka (`flash_scale()`, hvíta bylgjan).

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

# ── Stefnuroði og hjartsláttur (áfangi 2 · P10; sjónrænir fastar) ──
EDGE_DEPTH = (150, 100)         # dýpt roðans inn frá vinstri/hægri (px) og efri/neðri jaðri
EDGE_EXP = 2.0                  # lögun: sterkast við jaðarinn
HURT_EDGE_MS = 500              # stefnuroði við högg (P24b: 400 → 500 ms; próf festa ≤ 500)
HURT_EDGE_ALPHA = 200           # mesta alpha jaðarsins sem höggið kom frá (P24b: 150 → 200)
# P24b: roðinn nær hámarki EFTIR að rauða leiftrið (200 ms) dofnar, svo hann drukkni ekki
# í því: byrjar í HURT_EDGE_START, rís í 1 á HURT_EDGE_PEAK_MS, helst til HURT_EDGE_HOLD_MS
# og dofnar svo í 0 við HURT_EDGE_MS.
HURT_EDGE_START = 0.55
HURT_EDGE_PEAK_MS = 190
HURT_EDGE_HOLD_MS = 290
HURT_EDGE_DEEP = 1.35           # jaðarinn sem höggið kom frá nær dýpra inn (× EDGE_DEPTH)
HURT_EDGE_UNKNOWN = 0.7         # stefna óþekkt: allir jaðrar með þessum styrk
HURT_EDGE_SIDE_MIN = 0.12       # stefna undir þessu á ás telst ekki koma frá þeim jaðri
HEARTBEAT_PERIOD_MS = 1000.0    # 60 slög á mínútu
HEARTBEAT_BEATS = ((0.0, 1.0), (220.0, 0.65))    # (ms frá upphafi lotu, styrkur): „lub-dub“
HEARTBEAT_DECAY_MS = 140.0      # hvert slag dofnar á þessum tíma
HEARTBEAT_ALPHA = 70            # mesta alpha jaðarsins í slagi (dauft)
HEARTBEAT_EDGE = 0.75           # hjartslátturinn notar grynnri jaðar (hlutfall af EDGE_DEPTH)
LOW_HP_LIVES = 1                # hjartsláttur meðan Sunna á 1 líf eftir


def low_hp(hp):
    """True ef hjartslátturinn á að vera virkur: Sunna lifandi með LOW_HP_LIVES líf eða færri."""
    return 0 < hp <= LOW_HP_LIVES


def _build_edge(side, depth, size=WINDOW):
    """Rauður (COLORS["danger"]) halli við einn jaðar: alpha 255 við jaðarinn → 0 í
    `depth` px. side er "left", "right", "top" eða "bottom"."""
    r, g, b = pygame.Color(COLORS["danger"])[:3]
    w, h = size
    horizontal = side in ("left", "right")
    length = depth
    line = pygame.Surface((length, 1) if horizontal else (1, length), pygame.SRCALPHA)
    for i in range(length):
        a = int(round(ALPHA_MAX * (1.0 - (i + 0.5) / length) ** EDGE_EXP))
        pos = (i, 0) if horizontal else (0, i)
        line.set_at(pos, (r, g, b, a))
    if side in ("right", "bottom"):
        line = pygame.transform.flip(line, side == "right", side == "bottom")
    surf = pygame.transform.scale(line, (length, h) if horizontal else (w, length))
    x = w - length if side == "right" else 0
    y = h - length if side == "bottom" else 0
    return surf, (x, y)


def hurt_envelope(t_ms):
    """Styrkur stefnuroðans (0–1) t_ms eftir högg (P24b): byrjar sýnilegur, nær hámarki
    eftir rauða leiftrið, helst augnablik og dofnar í 0 við HURT_EDGE_MS."""
    if t_ms < 0 or t_ms >= HURT_EDGE_MS:
        return 0.0
    if t_ms < HURT_EDGE_PEAK_MS:
        u = t_ms / HURT_EDGE_PEAK_MS
        return HURT_EDGE_START + (1.0 - HURT_EDGE_START) * u
    if t_ms < HURT_EDGE_HOLD_MS:
        return 1.0
    u = (t_ms - HURT_EDGE_HOLD_MS) / (HURT_EDGE_MS - HURT_EDGE_HOLD_MS)
    return (1.0 - u) ** 1.6


def edge_weights(direction):
    """Styrkur hvers jaðars (left, right, top, bottom) fyrir högg úr stefnu `direction`
    (vigur frá Sunnu að upptökum höggsins; None = óþekkt: allir jaðrar)."""
    if direction is None:
        return {k: HURT_EDGE_UNKNOWN for k in ("left", "right", "top", "bottom")}
    dx, dy = float(direction[0]), float(direction[1])
    n = math.hypot(dx, dy)
    if n <= 0:
        return edge_weights(None)
    dx, dy = dx / n, dy / n

    def w(v):
        return v if v > HURT_EDGE_SIDE_MIN else 0.0
    return {"left": w(-dx), "right": w(dx), "top": w(-dy), "bottom": w(dy)}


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


# ── V19 ── Skjáleiftur: eitt gildi fyrir öll PostFX-eintök (Game.fx og RunState.fx)
_FLASH = {"scale": 1.0}


def set_flash_scale(scale):
    """Skjáleiftur (Stillingar → Aðgengi): margfaldari alpha allra Blossa (0–1),
    sameiginlegur öllum PostFX-eintökum og hvítu bylgjunni við dauða Boss. Ógilt gildi →
    1. Skilar gildinu sem var sett."""
    try:
        k = float(scale)
    except (TypeError, ValueError):
        k = 1.0
    if not math.isfinite(k):
        k = 1.0
    _FLASH["scale"] = max(0.0, min(1.0, k))
    return _FLASH["scale"]


def flash_scale():
    """Núverandi Skjáleiftur (0–1)."""
    return _FLASH["scale"]


# Minni (bylgja 8): svarta myndin og myndin fyrir Blossann eru búnar til við fyrstu notkun og
# deilt milli allra PostFX-eintaka (Game.fx og RunState.fx), ein á stærð. Myndin er sú sama
# því `set_alpha` er sett fyrir hvert blit og Blossamyndin er fyllt þegar liturinn breytist.
_FULL = {}                      # ("black" | "flash", stærð) -> Surface
_FLASH_FILL = {}                # stærð -> litur sem Blossamyndin er fyllt með


def _black_surf(size):
    img = _FULL.get(("black", size))
    if img is None:
        img = pygame.Surface(size)
        img.fill(BLACK)
        _FULL[("black", size)] = img
    return img


def _flash_surf(size, color):
    img = _FULL.get(("flash", size))
    if img is None:
        img = pygame.Surface(size)
        _FULL[("flash", size)] = img
        _FLASH_FILL.pop(size, None)
    if _FLASH_FILL.get(size) != color:
        img.fill(color)
        _FLASH_FILL[size] = color
    return img


class PostFX:
    # ── V19 ── `fx.flash_scale = k` (hvaða eintak sem er) setur sameiginlega gildið.
    @property
    def flash_scale(self):
        return _FLASH["scale"]

    @flash_scale.setter
    def flash_scale(self, value):
        set_flash_scale(value)

    def __init__(self, size=WINDOW):
        self.size = tuple(size)
        # Blossi
        self._flash_color = None
        self._flash_alpha = 0.0
        self._flash_ms = 0.0
        self._flash_t = 0.0
        # Fade
        self._fade_snapshot = None
        self._fade_ms = 0.0
        self._fade_t = 0.0
        self._transition = None        # ── V41 ── render/transitions.Transition (iris, spjald, rennsli)
        # Fade út (Game over): svart sem vex og helst
        self._out_ms = 0.0
        self._out_t = 0.0
        self._out_active = False
        self._out_iris = None          # ── V41 ── iris dauðans (staða lampans)
        # Vignette
        self._vignette = None
        self.vignette_strength = 0.0
        # Stefnuroði við högg og hjartsláttur við 1 líf (P10)
        self._edges = None                  # {side: (Surface, pos)} í cache
        self._hurt_weights = None           # {side: styrkur} meðan roðinn varir
        self._hurt_t = 0.0
        self.low_hp = False
        self._beat_t = 0.0

    # ── Stefnuroði og hjartsláttur (P10) ──────────
    def hurt_from(self, direction=None):
        """Rauður roði á jaðrinum sem höggið kom frá; dofnar á HURT_EDGE_MS.

        direction: vigur frá Sunnu að upptökum höggsins (t.d. (-1, 0) = frá vinstri),
        eða None ef stefnan er óþekkt (þá allir jaðrar)."""
        self._hurt_weights = edge_weights(direction)
        self._hurt_t = 0.0

    def hurt_alpha(self, side):
        """Alpha roðans á jaðrinum `side` núna (0 ef enginn)."""
        if self._hurt_weights is None or self._hurt_t >= HURT_EDGE_MS:
            return 0
        return int(round(HURT_EDGE_ALPHA * self._hurt_weights.get(side, 0.0)
                         * hurt_envelope(self._hurt_t)))

    def set_low_hp(self, on):
        """Hjartsláttur á jaðri skjásins meðan on (Sunna á 1 líf eftir)."""
        on = bool(on)
        if on and not self.low_hp:
            self._beat_t = 0.0
        self.low_hp = on

    def heartbeat_alpha(self):
        """Alpha hjartsláttarins núna (0 þegar hann er ekki virkur eða milli slaga)."""
        if not self.low_hp:
            return 0
        t = self._beat_t % HEARTBEAT_PERIOD_MS
        level = 0.0
        for start, strength in HEARTBEAT_BEATS:
            d = t - start
            if 0 <= d < HEARTBEAT_DECAY_MS * 3:
                level = max(level, strength * math.exp(-d / HEARTBEAT_DECAY_MS))
        return int(round(HEARTBEAT_ALPHA * level))

    def _edge_surfs(self):
        if self._edges is None:
            dx, dy = EDGE_DEPTH
            self._edges = {}
            for side, depth in (("left", dx), ("right", dx), ("top", dy), ("bottom", dy)):
                self._edges[side] = _build_edge(side, depth, self.size)
                beat_depth = max(1, int(round(depth * HEARTBEAT_EDGE)))
                self._edges["beat_" + side] = _build_edge(side, beat_depth, self.size)
                deep = int(round(depth * HURT_EDGE_DEEP))
                self._edges["deep_" + side] = _build_edge(side, deep, self.size)
        return self._edges

    def _draw_edges(self, surf):
        beat = self.heartbeat_alpha()
        hurt = self._hurt_weights is not None and self._hurt_t < HURT_EDGE_MS
        if beat <= 0 and not hurt:
            return
        edges = self._edge_surfs()
        main = None
        if hurt:
            w = self._hurt_weights
            best = max(w.values())
            # P24b: jaðarinn sem höggið kom frá nær dýpra inn (ekki þegar stefnan er óþekkt)
            if best > 0 and sum(1 for v in w.values() if v >= best - 1e-9) == 1:
                main = max(w, key=w.get)
        for side in ("left", "right", "top", "bottom"):
            if beat > 0:
                img, pos = edges["beat_" + side]
                img.set_alpha(beat)
                surf.blit(img, pos)
            a = self.hurt_alpha(side) if hurt else 0
            if a > 0:
                img, pos = edges[("deep_" + side) if side == main else side]
                img.set_alpha(a)
                surf.blit(img, pos)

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
        """Alpha Blossans núna, margfaldað með Skjáleiftri (flash_scale, V19)."""
        if self._flash_color is None or self._flash_t >= self._flash_ms:
            return 0.0
        return self._flash_alpha * (1.0 - self._flash_t / self._flash_ms) * _FLASH["scale"]

    # ── Fade ──────────────────────────────────────
    def start_fade(self, snapshot, ms, iris=None, card=None, slide=None):
        """Snapshot dofnar í svart á ms, svo dofnar svart burt á ms. ── V41 ── iris, card
        eða slide: render/transitions.py teiknar skiptin í stað alpha-fade (fading og
        _fade_ms eins og áður)."""
        if ms <= 0:
            return
        self._fade_snapshot = snapshot
        self._fade_ms = float(ms)
        self._fade_t = 0.0
        from . import transitions
        self._transition = transitions.make(ms, iris=iris, card=card, slide=slide)

    @property
    def fading(self):
        return self._fade_ms > 0 and self._fade_t < 2 * self._fade_ms

    def fade_out(self, ms, iris=None):
        """Svart sem vex úr gegnsæju í alsvart á ms og helst (Game over, kafli 14).
        ── V41 ── iris (staða eða kallanlegt): hringur lokast á staðinn í stað svarts."""
        self._out_ms = max(0.0, float(ms))
        self._out_t = 0.0
        self._out_active = True
        self._out_iris = iris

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
        if self._hurt_weights is not None:
            self._hurt_t += ms
            if self._hurt_t >= HURT_EDGE_MS:
                self._hurt_weights = None
        if self.low_hp:
            self._beat_t = (self._beat_t + ms) % HEARTBEAT_PERIOD_MS
        if self._fade_ms > 0:
            self._fade_t += ms
            if self._fade_t >= 2 * self._fade_ms:
                self._fade_snapshot = None
                self._fade_ms = 0.0
                self._fade_t = 0.0
                self._transition = None        # ── V41 ──

    def clear(self):
        self._flash_color = None
        self._fade_snapshot = None
        self._fade_ms = 0.0
        self._fade_t = 0.0
        self._out_active = False
        self._out_ms = 0.0
        self._out_t = 0.0
        self.vignette_strength = 0.0
        self._hurt_weights = None
        self._hurt_t = 0.0
        self.low_hp = False
        self._beat_t = 0.0
        self._transition = None        # ── V41 ──
        self._out_iris = None

    # ── Teikning (lag 7) ──────────────────────────
    def draw(self, surf):
        if self.vignette_strength > 0:
            if self._vignette is None:
                self._vignette = _build_vignette(self.size)
            a = int(round(ALPHA_MAX * self.vignette_strength))
            if a > 0:
                self._vignette.set_alpha(a)
                surf.blit(self._vignette, (0, 0))

        self._draw_edges(surf)

        alpha = self.flash_alpha()
        if alpha > 0:
            a = int(round(alpha))
            if a > 0:
                img = _flash_surf(self.size, self._flash_color)
                img.set_alpha(a)
                surf.blit(img, (0, 0))

        if self.fading:
            if self._transition is not None:           # ── V41 ── iris, spjald eða rennsli
                self._transition.draw(surf, self._fade_snapshot, self._fade_t)
            else:
                ms, t = self._fade_ms, self._fade_t
                if t < ms:
                    if self._fade_snapshot is not None:
                        surf.blit(self._fade_snapshot, (0, 0))
                    a = int(round(ALPHA_MAX * t / ms))
                else:
                    a = int(round(ALPHA_MAX * (1.0 - (t - ms) / ms)))
                a = max(0, min(ALPHA_MAX, a))
                if a > 0:
                    black = _black_surf(self.size)
                    black.set_alpha(a)
                    surf.blit(black, (0, 0))

        a = self.fade_out_alpha()
        if a > 0:
            if self._out_iris is not None:             # ── V41 ── iris lokast á lampann
                from . import transitions
                transitions.draw_death_iris(surf, self._out_iris, a)
            else:
                black = _black_surf(self.size)
                black.set_alpha(a)
                surf.blit(black, (0, 0))


# ── Damage numbers (kafli 16; kafli 24, pool-taflan) ──
DMG_NUM_LIFT_PX = 14            # talan byrjar yfir höfði óvinarins (heims-px), sbr. mynd 1
DMG_NUM_OUTLINE = OUTLINE       # 1 px dökk útlína (fyrir skölun), eins og á sprites
DMG_NUM_CACHE_MAX = 256
_OUTLINE_OFFSETS = ((-1, 0), (1, 0), (0, -1), (0, 1))
# ── V46 ── pixel-letur, spretta, samlagning og „helmingur í myrkri“ (sjónrænir fastar)
DMG_FONT = "stort"              # assets.pixel_font("stort", kvarði)
DMG_SCALE = 2                   # venjuleg tala: ×2 (einn leturpixill = 2 skjápixlar)
DMG_CRIT_SCALE = 4              # crit: ×4 (A8: ×3; V13 leyfir aðeins jafna margfaldara)
DMG_POP_MS = 80                 # fyrstu 80 ms einum margfaldara stærri (×4, crit ×6)
DMG_POP_STEP = 2
DMG_MERGE_MS = 250              # högg á sömu veru innan 250 ms leggjast saman
DMG_SHIFT_PX = 4                # talan hliðrast 4 px (heims-px) frá höggstefnu
DMG_DARK_COLOR = "#8B90A3"      # PALETTE["g"]: högg á veru utan ljóss
DMG_MOON = "dmg_moon"           # tunglmerkið (5 × 5) vinstra megin við gráu töluna
DMG_MOON_GAP = 1                # leturpixlar milli tungls og tölu
DMG_GRID = 2                    # efra vinstra horn tölunnar er á 2 px neti


class DamageNumber:
    """Ein tala í poolinu: upphæð, staður (heims-px), crit og aldur (ms).

    V46: `key` (veran sem var hitt; samlagning), `dark` (veran var utan ljóss: grá tala
    með tungli) og `offset` (hliðrun frá höggstefnu, heims-px)."""

    def __init__(self):
        self.amount = 0
        self.pos = Vector2(0, 0)
        self.crit = False
        self.age_ms = 0.0
        self.alive = False
        self.key = None
        self.dark = False
        self.offset = Vector2(0, 0)

    def reset(self, amount, pos, crit=False, key=None, dark=False, direction=None):
        self.amount = int(amount)
        self.pos = Vector2(pos)
        self.crit = bool(crit)
        self.age_ms = 0.0
        self.alive = True
        self.key = key
        self.dark = bool(dark)
        self.offset = _shift(direction)
        return self

    @property
    def scale(self):
        """Kvarði letursins núna: ×2 (crit ×4), einum margfaldara stærri fyrstu 80 ms."""
        base = DMG_CRIT_SCALE if self.crit else DMG_SCALE
        return base + (DMG_POP_STEP if self.age_ms < DMG_POP_MS else 0)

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
        if self.dark:
            return DMG_DARK_COLOR
        return COLORS["focus"] if self.crit else UI["text"]

    def world_pos(self):
        """Miðja tölunnar í heims-px."""
        return Vector2(self.pos.x + self.offset.x,
                       self.pos.y + self.offset.y - DMG_NUM_LIFT_PX - self.rise)


def _shift(direction):
    """V46: hliðrun tölunnar, DMG_SHIFT_PX í höggstefnu (frá árásaraðila); 0 án stefnu."""
    if direction is None:
        return Vector2(0, 0)
    d = Vector2(direction)
    ls = d.length_squared()
    if ls <= 1e-12:
        return Vector2(0, 0)
    return d * (DMG_SHIFT_PX / math.sqrt(ls))


class DamageNumbers:
    """Pooled tölur sem rísa og dofna (lag 5, teiknaðar í 1280 × 720).

    Texti er teiknaður einu sinni í cache eftir (tala, stærð, litur) og skalaður
    × SCALE með nearest-skölun, svo hann fái sama pixlaútlit og heimurinn.
    V46: pixel-letrið „stort“ (×2, crit ×4, einum margfaldara stærra fyrstu 80 ms),
    samlagning högga á sömu veru og grá tala með tungli á veru utan ljóss.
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

    def spawn(self, amount, pos, crit=False, key=None, dark=False, direction=None):
        """Ný tala; fullt pool endurnýtir þá elstu (kafli 24).

        V46: með `key` (veran) og lifandi tölu með sama `key` yngri en DMG_MERGE_MS
        bætist upphæðin við hana (crit ef annað hvort er crit, grá aðeins ef bæði högg
        voru í myrkri) og líftími hennar byrjar aftur; án `key` engin samlagning."""
        if key is not None:
            for num in self.pool.active:
                if num.alive and num.key is key and num.age_ms < DMG_MERGE_MS:
                    num.amount += int(amount)
                    num.crit = num.crit or bool(crit)
                    num.dark = num.dark and bool(dark)
                    num.age_ms = 0.0
                    return num
        num = self.pool.acquire(steal=lambda n: True)
        if num is None:
            return None
        return num.reset(amount, pos, crit, key=key, dark=dark, direction=direction)

    def update(self, dt):
        """Óskalaður tími: tölurnar halda áfram í hit stop."""
        ms = dt * MS_PER_S
        for num in self.pool.active:
            num.age_ms += ms
            if num.age_ms >= DMG_NUM["life_ms"]:
                num.alive = False
                num.key = None          # V46: heldur ekki í veru sem er horfin
        self.pool.release_dead()

    def clear(self):
        for num in self.pool.active:
            num.alive = False
            num.key = None
        self.pool.release_dead()

    def image(self, amount, size, color, scale=None, moon=False):
        """Mynd tölunnar (í cache): pixel-letrið „stort“ í 1 px með 1 px útlínu, stækkuð
        heiltölusinnum (`scale`; sjálfgefið ×2, crit-stærð ×4). `moon`: tunglmerkið
        vinstra megin (högg í myrkri)."""
        if scale is None:
            scale = DMG_CRIT_SCALE if size >= DMG_NUM["crit_size"] else DMG_SCALE
        scale = int(scale)
        key = (int(amount), int(size), color, scale, bool(moon))
        img = self._cache.get(key)
        if img is not None:
            return img
        while len(self._cache) >= DMG_NUM_CACHE_MAX:     # V50: elsta fer fyrst
            self._cache.pop(next(iter(self._cache)))
        font = self.assets.pixel_font(DMG_FONT, 1)
        text = str(int(amount))
        body = font.render(text, False, pygame.Color(color))
        edge = font.render(text, False, pygame.Color(DMG_NUM_OUTLINE))
        w, h = body.get_size()
        icon = None
        mx = 0
        if moon:
            try:
                icon = self.assets.sprite(DMG_MOON, outline=False)
            except KeyError:
                icon = None
            if icon is not None:
                mx = icon.get_width() + DMG_MOON_GAP
                h = max(h, icon.get_height())
        small = pygame.Surface((mx + w + 2, h + 2), pygame.SRCALPHA)
        small.fill((0, 0, 0, 0))
        ty = 1 + (h - body.get_height()) // 2
        if icon is not None:
            iy = 1 + (h - icon.get_height()) // 2
            mask = pygame.mask.from_surface(icon)
            dark = mask.to_surface(setcolor=pygame.Color(DMG_NUM_OUTLINE),
                                   unsetcolor=(0, 0, 0, 0))
            for ox, oy in _OUTLINE_OFFSETS:
                small.blit(dark, (1 + ox, iy + oy))
            small.blit(icon, (1, iy))
        for ox, oy in _OUTLINE_OFFSETS:
            small.blit(edge, (1 + mx + ox, ty + oy))
        small.blit(body, (1 + mx, ty))
        img = pygame.transform.scale(small, (small.get_width() * scale,
                                             small.get_height() * scale))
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
            img = self.image(num.amount, num.size, num.color, scale=num.scale, moon=num.dark)
            x, y = self.screen_pos(num, cam)
            rect = img.get_rect(center=(round(x), round(y)))
            rect.x -= rect.x % DMG_GRID          # V46: á 2 px neti viðmótsins
            rect.y -= rect.y % DMG_GRID
            if a < ALPHA_MAX:
                img.set_alpha(a)
                surf.blit(img, rect)
                img.set_alpha(None)
            else:
                surf.blit(img, rect)
