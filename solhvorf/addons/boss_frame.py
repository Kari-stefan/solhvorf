"""Rammi Boss-bardaga (áfangi 2 · P14): sameiginleg umgjörð allra þriggja Bossa.

Aðeins sjónrænt, allt í draw_screen (1280 × 720, eftir skölun heimsins og á undan HUD,
svo HUD, Boss-stikan og viðvaranir sjást alltaf ofan á):

  Innkoma     svartar rendur (letterbox, LB_H px) renna inn að ofan og neðan og út þegar
              innkomunni lýkur; meðan nafnspjaldið er uppi dökknar heimurinn utan
              Bossins (kastljós), daufur ljómi er bak við nafnið og skraut (gylltar
              línur með sólarmerki og rúnatíglum) er á brúnum og hliðum borðans.
  Fasaskipti  hvítur blossi í heiminum kringum Bossinn (ekki PostFX), rendurnar blikka
              inn í augnablik og rómversk tala fasans („II“, „III“, teiknuð úr reitum)
              birtist stór yfir Bossinum, rís og dofnar á PHASE_NUM_MS.
  Dauði       meðan slow motion varir missir heimurinn lit (grátónn, dekkri) nema
              Bossinn og Sunna; síðasta hluta dauðans (WAVE_START af death_ms) fer hvít
              ljósbylgja út frá Bossinum yfir skjáinn og dofnar.

Engin áhrif á spilun: viðbótin les aðeins RunState (boss, intro_time_ms,
boss_card_visible, slowmo_ms, camera) og bætir engu við hit stop, trauma né slow
motion. Hún teiknar ekkert þegar enginn Boss-bardagi er í gangi. Tímar úr uppsöfnuðum
dt (update_always: rauntími) eða úr tímum Bossins (fsm.time_ms, death_ms). Öll
yfirborð eru búin til einu sinni (cache).
"""

import math

import pygame

from . import Addon
from .. import strings
from ..config import COLORS, PALETTE, SCALE, WINDOW
from ..render.fx import flash_scale
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

# ── Sjónrænir fastar (ekki spilun) ──
# Letterbox
LB_H = 40                       # hæð hvorrar randar (mest 48 px)
LB_IN_MS = 650                  # rendurnar renna inn í byrjun innkomu (tími Bossins)
LB_OUT_MS = 450                 # … og út eftir innkomuna (rauntími)
LB_COLOR = (0, 0, 0)
LB_EDGE_PX = 2                  # dauf gyllt brún á innri hlið randar
LB_EDGE_COLOR = pygame.Color(COLORS["focus"]).lerp(pygame.Color(COLORS["bg"]), 0.62)
# Fasaskipti
PHASE_NUM_MS = 1600             # talan sést svona lengi (rauntími)
PHASE_NUM_HOLD_MS = 650         # full birta svona lengi, svo dofnar hún
PHASE_NUM_POP_MS = 120          # dofnar inn
PHASE_NUM_RISE = 26             # px sem talan rís á líftímanum
PHASE_NUM_BLOCK = 6             # stærð eins reits í tölunni (px)
PHASE_NUM_GAP = 2               # reitir milli stafa
PHASE_NUM_ABOVE = 18            # px milli efri brúnar Bossins og neðri brúnar tölunnar
PHASE_NUM_MIN_Y = 96            # efri brún tölunnar fer aldrei ofar (borðar, HUD)
PHASE_LB_H = 30                 # rendurnar blikka inn svona djúpt
PHASE_LB_IN_MS, PHASE_LB_HOLD_MS, PHASE_LB_OUT_MS = 90, 160, 260
PHASE_FLASH_MS = 240            # hvítur blossi í heiminum kringum Bossinn
PHASE_FLASH_RADIUS = 170
# P24b: blossinn lagðist ofan á hvíta PostFX-leiftrið (sama ramma) og fyrstu rammarnir
# urðu of bjartir: hann kemur nú PHASE_FLASH_DELAY_MS seinna og er daufari.
PHASE_FLASH_DELAY_MS = 110
PHASE_FLASH_PEAK = 0.7          # hlutfall af fullum styrk (GLOW_LEVELS)
# P24b: banahögg: stutt hvítt leiftur og hringur í heiminum STRAX (rauntími), áður en
# stóra ljósbylgjan kemur í lok dauðans.
KILL_MS = 420                   # líftími (rauntími, slow motion hægir ekki á honum)
KILL_FLASH_MS = 160             # hvítur ljómi um Bossinn fyrstu ms
KILL_FLASH_RADIUS = 120
KILL_RING_R = (24, 230)         # radíus hringsins (skjá-px) í byrjun og lok
KILL_RING_W = (10, 2)           # þykkt hringsins í byrjun og lok
KILL_RING_COLOR = (255, 252, 240)
GLOW_LEVELS = 12                # styrkstig ljóma (cache; ADD-blöndun)
# Nafnspjald (layout.BOSS_CARD: borði y 244–396, nafn (640, 300), stærð 72)
CARD_BAND_TOP, CARD_BAND_BOTTOM = 244, 396
CARD_NAME_Y = 300
CARD_NAME_SIZE = 72
CARD_FADE_MS = 260              # skrautið dofnar inn
CARD_DRAW_MS = 420              # línurnar teiknast út frá miðju
CARD_EDGE_HALF_W = 420          # hálf breidd brúnalínanna
CARD_EDGE_GAP = 150             # efri línan opnast um miðjuna (fætur Bossins)
CARD_SIDE_PAD = 30              # bil frá nafni að hliðarskrauti
CARD_SIDE_LEN = 170             # lengd hliðarlínanna
CARD_SEGMENTS = 12
CARD_GOLD = pygame.Color(COLORS["focus"])
CARD_PALE = pygame.Color(PALETTE["Y"])
CARD_GLOW_COLOR = pygame.Color(COLORS["lamp"])
CARD_GLOW_SIZE = (720, 150)     # sporbaugur bak við nafnið
CARD_GLOW_PEAK = 70             # mesti styrkur ljómans (0–255, ADD)
UI_PX = 2                       # einn viðmótspixill
# Kastljós
SPOT_ALPHA = 80                 # myrkur utan Bossins meðan nafnið er uppi
SPOT_RADIUS = 150               # radíus ljóssins um Bossinn (skjá-px)
SPOT_SOFT = 0.55                # mjúki hluti radíussins (hlutfall)
# Dauði
GRAY_IN_PER_S = 1000.0 / 160.0  # grátónn kemur á 160 ms
GRAY_OUT_PER_S = 1000.0 / 520.0 # … og fer á 520 ms eftir slow motion
GRAY_DARK = (150, 150, 165)     # margfaldari eftir grátón (dekkra, kalt)
GRAY_SCALE = 2                  # V50: grátónað á heimsupplausn (skjárinn er heimurinn × 2)
KEEP_BOSS_R = 120               # radíus litarins sem Bossinn heldur (skjá-px)
KEEP_PLAYER_R = 44              # … og Sunna
KEEP_SOFT = 0.4
WAVE_START = 0.7                # hlutfall af death_ms þegar ljósbylgjan fer af stað
WAVE_REACH = 1500               # radíus bylgjunnar í lokin (skjá-px)
WAVE_RINGS = ((0, 230), (14, 150), (34, 80), (64, 36))   # (innfærsla, alpha) hringja
WAVE_RING_W = 16
WAVE_COLOR = (255, 248, 226)
WAVE_WASH = 115                 # mesta alpha hvítu slæðunnar yfir skjáinn

# Rómverskar tölur úr reitum (# = reitur): I með þverbita efst og neðst.
NUMERAL_I = (
    "#####",
    ".###.",
    ".###.",
    ".###.",
    ".###.",
    ".###.",
    ".###.",
    ".###.",
    ".###.",
    ".###.",
    "#####",
)
NUMERAL_TEXT = {2: "II", 3: "III"}

# Sólarmerki og tígull (2 px reitir, (dálkur, röð) frá miðju), eins og í aðalvalmynd.
SUN_MARK_BODY = ((0, -2), (-1, -1), (0, -1), (1, -1), (-2, 0), (-1, 0), (0, 0), (1, 0),
                 (2, 0), (-1, 1), (0, 1), (1, 1), (0, 2))
SUN_MARK_RAYS = ((0, -4), (0, 4), (-4, 0), (4, 0), (-3, -3), (3, -3), (-3, 3), (3, 3))
DIAMOND = ((0, -2), (-1, -1), (0, -1), (1, -1), (-2, 0), (-1, 0), (1, 0), (2, 0),
           (-1, 1), (0, 1), (1, 1), (0, 2))
DIAMOND_CORE = ((0, 0),)


def _ease_out(k):
    k = max(0.0, min(1.0, k))
    return 1.0 - (1.0 - k) ** 3


def _envelope(t, t_in, hold, t_out):
    """0 → 1 á t_in, 1 í hold, 1 → 0 á t_out (t í ms)."""
    if t < 0:
        return 0.0
    if t < t_in:
        return t / t_in
    t -= t_in
    if t < hold:
        return 1.0
    t -= hold
    if t < t_out:
        return 1.0 - t / t_out
    return 0.0


def _radial(size, color, alpha_at, steps=24):
    """SRCALPHA hringur: alpha_at(f) gefur alpha við hlutfall f af radíus (0 miðja)."""
    r = size // 2
    surf = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
    surf.fill((color[0], color[1], color[2], int(alpha_at(1.0))))
    for i in range(steps, 0, -1):
        f = i / steps
        pygame.draw.circle(surf, (color[0], color[1], color[2], int(alpha_at(f))),
                           (r, r), max(1, int(r * f)))
    return surf


def _glow_levels(radius, color, falloff=1.8):
    """GLOW_LEVELS ógegnsæjar myndir (svartur grunnur) til ADD-blöndunar, styrkur 1/n…1."""
    out = []
    size = 2 * radius
    c = pygame.Color(color)
    for lv in range(1, GLOW_LEVELS + 1):
        k = lv / GLOW_LEVELS
        surf = pygame.Surface((size, size))
        surf.fill((0, 0, 0))
        steps = 22
        for i in range(steps):
            f = i / (steps - 1)                  # 0 jaðar → 1 miðja
            rr = max(1, int(radius * (1.0 - f)))
            s = k * f ** falloff
            pygame.draw.circle(surf, (int(c.r * s), int(c.g * s), int(c.b * s)),
                               (radius, radius), rr)
        out.append(surf)
    return out


def _ellipse_glow_levels(size, color, peak):
    """Sporbaugsljómi bak við nafnið (ADD), GLOW_LEVELS stig."""
    w, h = size
    c = pygame.Color(color)
    out = []
    for lv in range(1, GLOW_LEVELS + 1):
        k = lv / GLOW_LEVELS * peak / 255.0
        surf = pygame.Surface(size)
        surf.fill((0, 0, 0))
        steps = 18
        for i in range(steps):
            f = i / (steps - 1)
            rw, rh = max(2, int(w * (1.0 - f))), max(2, int(h * (1.0 - f)))
            s = k * f ** 1.5
            rect = pygame.Rect(0, 0, rw, rh)
            rect.center = (w // 2, h // 2)
            pygame.draw.ellipse(surf, (int(c.r * s), int(c.g * s), int(c.b * s)), rect)
        out.append(surf)
    return out


def _cells(surf, color, cx, cy, cells, px=UI_PX):
    for col, row in cells:
        fill_clipped(surf, color, (cx + col * px - px // 2, cy + row * px - px // 2, px, px))


def _fading_line(surf, x0, x1, y, color, fade=0.85, px=UI_PX):
    """Lína frá x0 (sterk) að x1 (dofnar), í CARD_SEGMENTS bútum."""
    n = CARD_SEGMENTS
    sign = 1 if x1 >= x0 else -1
    length = abs(x1 - x0)
    c = pygame.Color(color)
    for i in range(n):
        a = int(255 * (1.0 - fade * i / n))
        s0 = int(length * i / n) // px * px
        s1 = int(length * (i + 1) / n) // px * px
        xa = x0 + s0 if sign > 0 else x0 - s1
        surf.fill((c.r, c.g, c.b, a), (xa, y, s1 - s0, px))


def build_numeral(text):
    """Mynd rómversku tölunnar (SRCALPHA): gylltir reitir, ljós vinstri brún, dökk
    útlína og ljómi. Skilar mynd með ljóma í kring."""
    b = PHASE_NUM_BLOCK
    gh, gw = len(NUMERAL_I), len(NUMERAL_I[0])
    n = len(text)
    cols = n * gw + (n - 1) * PHASE_NUM_GAP
    pad = 4 * b
    w, h = cols * b + 2 * pad, gh * b + 2 * pad
    cells = []
    for k in range(n):
        ox = k * (gw + PHASE_NUM_GAP)
        for r, row in enumerate(NUMERAL_I):
            for c, ch in enumerate(row):
                if ch == "#":
                    cells.append((ox + c, r))
    # Ljómi: gylltir reitir smækkaðir og stækkaðir (óskýrt).
    base = pygame.Surface((w, h), pygame.SRCALPHA)
    base.fill((0, 0, 0, 0))
    gold = pygame.Color(COLORS["fire"])
    for c, r in cells:
        base.fill((gold.r, gold.g, gold.b, 255), (pad + c * b, pad + r * b, b, b))
    small = pygame.transform.smoothscale(base, (max(1, w // 8), max(1, h // 8)))
    glow = pygame.transform.smoothscale(small, (w, h))
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    out.blit(glow, (0, 0))
    out.blit(glow, (0, 0))
    dark = pygame.Color(COLORS["bg"])
    for c, r in cells:                                   # útlína (2 px)
        fill_clipped(out, dark, (pad + c * b - 2, pad + r * b - 2, b + 4, b + 4))
    body = pygame.Color(COLORS["focus"])
    hi = pygame.Color(PALETTE["Y"])
    lo = pygame.Color(COLORS["fire"])
    cellset = set(cells)
    for c, r in cells:
        color = body
        if (c - 1, r) not in cellset or (c, r - 1) not in cellset:
            color = hi
        elif (c + 1, r) not in cellset or (c, r + 1) not in cellset:
            color = lo
        out.fill(color, (pad + c * b, pad + r * b, b, b))
    return out


def letterbox_height(intro_ms, out_ms, phase_ms):
    """Hæð randanna (px) úr tíma innkomu (None utan hennar), eftirstöðvum útrennslis
    (ms) og tíma frá fasaskiptum (None ef engin)."""
    h = 0.0
    if intro_ms is not None:
        h = LB_H * _ease_out(intro_ms / LB_IN_MS)
    elif out_ms > 0:
        h = LB_H * _ease_out(out_ms / LB_OUT_MS)
    if phase_ms is not None:
        h = max(h, PHASE_LB_H * _envelope(phase_ms, PHASE_LB_IN_MS, PHASE_LB_HOLD_MS,
                                          PHASE_LB_OUT_MS))
    return int(round(h / UI_PX)) * UI_PX


def phase_numeral_alpha(ms):
    """Gegnsæi tölunnar ms eftir fasaskipti (0 eftir PHASE_NUM_MS)."""
    if ms is None or ms >= PHASE_NUM_MS or ms < 0:
        return 0
    if ms < PHASE_NUM_POP_MS:
        return int(255 * ms / PHASE_NUM_POP_MS)
    if ms < PHASE_NUM_HOLD_MS:
        return 255
    k = (ms - PHASE_NUM_HOLD_MS) / (PHASE_NUM_MS - PHASE_NUM_HOLD_MS)
    return max(0, int(255 * (1.0 - k) ** 1.5))


def wave_progress(boss):
    """0–1 framvinda ljósbylgjunnar úr death_ms Bossins; None utan hennar."""
    if boss is None or not getattr(boss, "dead", False):
        return None
    total = float(boss.cfg["death_ms"])
    p = boss.death_ms / max(1.0, total)
    if p < WAVE_START:
        return None
    return min(1.0, (p - WAVE_START) / (1.0 - WAVE_START))


class BossFrameAddon(Addon):
    order = 150                 # á eftir öðrum skjááhrifum: rendurnar efst (undir HUD)

    def __init__(self, run):
        super().__init__(run)
        self._lb_out_ms = 0.0
        self._was_intro = False
        self._phase = None
        self._phase_ms = None
        self._gray = 0.0
        self._kill_ms = None        # P24b: tími frá banahöggi (rauntími)
        self._kill_pos = None       # staður Bossins í heiminum við banahöggið
        self._cache = {}
        self._card = {}             # boss_id -> (skraut, staður)
        # Minni (bylgja 8): eitt heilskjás-biðminni (SRCALPHA) fyrir kastljósið, ljósbylgjuna,
        # þvottinn og hringinn við banahöggið; hver notkun fyllir það frá grunni.
        self._full = None

    # ── Líftími ───────────────────────────────────
    def on_enter(self):
        bus = self.run.bus
        if bus is not None:
            bus.subscribe("boss_phase", self._on_boss_phase, owner=self)
            bus.subscribe("boss_defeated", self._on_boss_defeated, owner=self)

    def _on_boss_defeated(self, boss_id=None, **_):
        boss = self._boss()
        if boss is None:
            return
        self._kill_ms = 0.0
        self._kill_pos = self._world_center(boss)

    def kill_flash_active(self):
        """True meðan leiftrið og hringurinn við banahöggið sjást."""
        return self._kill_ms is not None and self._kill_ms < KILL_MS

    def on_exit(self):
        bus = self.run.bus
        if bus is not None:
            bus.unsubscribe_owner(self)

    def _on_boss_phase(self, boss_id=None, phase=None, **_):
        if getattr(self.run, "boss", None) is None:
            return
        self._phase = phase
        self._phase_ms = 0.0

    # ── Ástand ────────────────────────────────────
    def _intro_ms(self):
        f = getattr(self.run, "intro_time_ms", None)
        return f() if f is not None else None

    def _boss(self):
        run = self.run
        if not getattr(getattr(run, "ctx", None), "boss_fight", False):
            return None
        return getattr(run, "boss", None)

    def active(self):
        """True meðan eitthvað er teiknað (annars teiknar viðbótin ekkert)."""
        if self._boss() is None:
            return False
        return (self._intro_ms() is not None or self._lb_out_ms > 0
                or self._phase_ms is not None or self._gray > 0
                or self.kill_flash_active()
                or wave_progress(self.run.boss) is not None)

    def letterbox_px(self):
        if self._boss() is None:
            return 0
        return letterbox_height(self._intro_ms(), self._lb_out_ms, self._phase_ms)

    def numeral_alpha(self):
        if self._boss() is None:
            return 0
        return phase_numeral_alpha(self._phase_ms)

    def gray_amount(self):
        return self._gray if self._boss() is not None else 0.0

    def update_always(self, dt):
        ms = dt * 1000.0
        boss = self._boss()
        if boss is None:
            if self._cache or self._card or self._full is not None:
                self.release()          # minni (bylgja 8): Bossinn horfinn
            self._lb_out_ms = 0.0
            self._was_intro = False
            self._phase_ms = None
            self._phase = None
            self._gray = 0.0
            self._kill_ms = None
            return
        if self._kill_ms is not None:
            self._kill_ms += ms
            if self._kill_ms >= KILL_MS:
                self._kill_ms = None
        intro = self._intro_ms() is not None
        if self._was_intro and not intro:
            self._lb_out_ms = LB_OUT_MS
        elif self._lb_out_ms > 0:
            self._lb_out_ms = max(0.0, self._lb_out_ms - ms)
        self._was_intro = intro
        if self._phase_ms is not None:
            self._phase_ms += ms
            if self._phase_ms >= max(PHASE_NUM_MS, PHASE_FLASH_DELAY_MS + PHASE_FLASH_MS,
                                     PHASE_LB_IN_MS + PHASE_LB_HOLD_MS + PHASE_LB_OUT_MS):
                self._phase_ms = None
        dying = boss.dead or boss.fsm.state == "death"
        target = 1.0 if dying and getattr(self.run, "slowmo_ms", 0) > 0 else 0.0
        if self._gray < target:
            self._gray = min(target, self._gray + GRAY_IN_PER_S * dt)
        elif self._gray > target:
            self._gray = max(target, self._gray - GRAY_OUT_PER_S * dt)

    # ── Hjálp ─────────────────────────────────────
    def _screen_of(self, entity, lift=0.5):
        """Skjástaða veru: miðja myndarinnar (lift = hlutfall af hæð upp frá fótum)."""
        cam = self.run.camera.offset()
        h = self._sprite_h(getattr(entity, "sprite", ""))
        r = getattr(entity, "radius", 0)
        x = (entity.pos.x - cam[0]) * SCALE
        y = (entity.pos.y + r - h * lift - cam[1]) * SCALE
        return int(x), int(y), h * SCALE

    def _world_center(self, entity, lift=0.5):
        h = self._sprite_h(getattr(entity, "sprite", ""))
        r = getattr(entity, "radius", 0)
        return (float(entity.pos.x), float(entity.pos.y + r - h * lift))

    def _draw_kill(self, surf):
        """Banahögg (P24b): hvítur ljómi um Bossinn fyrstu KILL_FLASH_MS og hvítur hringur
        sem þenst hratt út og þynnist, á stað Bossins í heiminum."""
        if self._kill_pos is None:
            return
        cam = self.run.camera.offset()
        x = int((self._kill_pos[0] - cam[0]) * SCALE)
        y = int((self._kill_pos[1] - cam[1]) * SCALE)
        t = self._kill_ms
        flash = flash_scale()          # ── V19 (ákvörðun I) ── Skjáleiftur: ljómi og hringur
        if t < KILL_FLASH_MS:
            k = (1.0 - t / KILL_FLASH_MS) * flash
            lv = int(round(k * GLOW_LEVELS))
            if lv > 0:
                levels = self._get("kill_glow", lambda: _glow_levels(KILL_FLASH_RADIUS,
                                                                    (255, 255, 255), 1.2))
                g = levels[lv - 1]
                surf.blit(g, g.get_rect(center=(x, y)), special_flags=pygame.BLEND_RGB_ADD)
        u = t / KILL_MS
        e = _ease_out(u)
        r = int(KILL_RING_R[0] + (KILL_RING_R[1] - KILL_RING_R[0]) * e) // UI_PX * UI_PX
        w = max(UI_PX, int(KILL_RING_W[0] + (KILL_RING_W[1] - KILL_RING_W[0]) * u)
                // UI_PX * UI_PX)
        a = int(255 * (1.0 - u) ** 0.8 * flash)
        if r > w and a > 0:
            box = pygame.Rect(x - r - 2, y - r - 2, 2 * r + 4, 2 * r + 4).clip(
                pygame.Rect((0, 0), WINDOW))
            if box.w <= 0 or box.h <= 0:
                return
            layer = self._screen_buf((0, 0, 0, 0))
            pygame.draw.circle(layer, (*KILL_RING_COLOR, a), (x, y), r, w)
            surf.blit(layer, box.topleft, box)

    def _sprite_h(self, name):
        assets = getattr(getattr(self.run, "game", None), "assets", None)
        try:
            return assets.sprite_size(name) if assets is not None and name else 16
        except KeyError:
            return 16

    def release(self):
        """Minni (bylgja 8): myndir viðbótarinnar losaðar þegar Bossinn er horfinn
        (`update_always`: enginn Boss-bardagi, líka á nýrri hæð); þær eru smíðaðar aftur
        eins og í fyrsta sinn ef Boss birtist aftur."""
        self._cache.clear()
        self._card.clear()
        self._full = None

    def _screen_buf(self, fill):
        """Sameiginlega heilskjás-biðminnið, fyllt með `fill` og án alpha yfirborðsins."""
        buf = self._full
        if buf is None:
            buf = self._full = pygame.Surface(WINDOW, pygame.SRCALPHA)
        buf.set_alpha(255)
        buf.fill(fill)
        return buf

    def _get(self, key, build):
        v = self._cache.get(key)
        if v is None:
            v = build()
            self._cache[key] = v
        return v

    # ── Teikning ──────────────────────────────────
    def draw_screen(self, surf):
        boss = self._boss()
        if boss is None or not self.active():
            return
        intro = self._intro_ms()
        if self._gray > 0:
            self._draw_gray(surf, boss)
        if self.kill_flash_active():
            self._draw_kill(surf)
        wave = wave_progress(boss)
        if wave is not None:
            self._draw_wave(surf, boss, wave)
        if self._phase_ms is not None and \
                PHASE_FLASH_DELAY_MS <= self._phase_ms < PHASE_FLASH_DELAY_MS + PHASE_FLASH_MS:
            self._draw_phase_flash(surf, boss)
        if intro is not None and self.run.boss_card_visible():
            self._draw_card_frame(surf, boss, intro)
        lb = self.letterbox_px()
        if lb > 0:
            self._draw_letterbox(surf, lb)
        a = self.numeral_alpha()
        if a > 0:
            self._draw_numeral(surf, boss, a)

    def _draw_letterbox(self, surf, h):
        w, H = surf.get_size()
        surf.fill(LB_COLOR, (0, 0, w, h))
        surf.fill(LB_COLOR, (0, H - h, w, h))
        if h > LB_EDGE_PX * 2:
            surf.fill(LB_EDGE_COLOR, (0, h - LB_EDGE_PX, w, LB_EDGE_PX))
            surf.fill(LB_EDGE_COLOR, (0, H - h, w, LB_EDGE_PX))

    # Nafnspjaldið: kastljós, ljómi og skraut (borðinn sjálfur kemur frá leiknum ofan á).
    def _card_start(self, boss):
        from ..states.run import BOSS_CARD_MS
        return boss.cfg["intro_ms"] - BOSS_CARD_MS

    def _draw_card_frame(self, surf, boss, intro):
        t = intro - self._card_start(boss)
        k = _ease_out(t / CARD_FADE_MS)
        self._draw_spotlight(surf, boss, k)
        glows = self._get("card_glow", lambda: _ellipse_glow_levels(
            CARD_GLOW_SIZE, CARD_GLOW_COLOR, CARD_GLOW_PEAK))
        lv = int(round(k * GLOW_LEVELS))
        if lv > 0:
            g = glows[lv - 1]
            surf.blit(g, g.get_rect(center=(WINDOW[0] // 2, CARD_NAME_Y)),
                      special_flags=pygame.BLEND_RGB_ADD)
        orn, pos = self._card_ornament(boss.boss_id)
        reveal = _ease_out(t / CARD_DRAW_MS)
        ow, oh = orn.get_size()
        half = int(ow / 2 * reveal)
        if half <= 0:
            return
        orn.set_alpha(int(255 * k))
        surf.blit(orn, (pos[0] + ow // 2 - half, pos[1]), (ow // 2 - half, 0, 2 * half, oh))

    def _card_ornament(self, boss_id):
        card = self._card.get(boss_id)
        if card is not None:
            return card
        w = WINDOW[0]
        top, bottom = CARD_BAND_TOP - 8, CARD_BAND_BOTTOM + 8
        surf = pygame.Surface((w, bottom - top + 2), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        cx = w // 2
        # Brúnalínur utan borðans (full birta): efri opin um miðjuna, neðri með sólarmerki.
        y_top = CARD_BAND_TOP - 4 - top
        y_bot = CARD_BAND_BOTTOM + 2 - top
        _fading_line(surf, cx - CARD_EDGE_GAP // 2, cx - CARD_EDGE_HALF_W, y_top, CARD_GOLD)
        _fading_line(surf, cx + CARD_EDGE_GAP // 2, cx + CARD_EDGE_HALF_W, y_top, CARD_GOLD)
        for sx in (cx - CARD_EDGE_GAP // 2 - 3 * UI_PX, cx + CARD_EDGE_GAP // 2 + 3 * UI_PX):
            _cells(surf, CARD_GOLD, sx, y_top + 1, DIAMOND)
        clear = 8 * UI_PX
        _fading_line(surf, cx + clear, cx + CARD_EDGE_HALF_W, y_bot, CARD_GOLD)
        _fading_line(surf, cx - clear, cx - CARD_EDGE_HALF_W, y_bot, CARD_GOLD)
        _cells(surf, CARD_GOLD, cx, y_bot + 1, SUN_MARK_BODY)
        _cells(surf, CARD_GOLD, cx, y_bot + 1, SUN_MARK_RAYS)
        _cells(surf, CARD_PALE, cx, y_bot + 1, DIAMOND_CORE)
        # Hliðarskraut við nafnið (undir borðanum: ljóst svo það sjáist í gegn).
        assets = getattr(getattr(self.run, "game", None), "assets", None)
        name = strings.ENEMY_NAMES.get(boss_id, boss_id)
        nw = assets.font(CARD_NAME_SIZE).size(name)[0] if assets is not None else 300
        y_n = CARD_NAME_Y - top
        for sign in (-1, 1):
            x0 = cx + sign * (nw // 2 + CARD_SIDE_PAD)
            _cells(surf, CARD_PALE, x0, y_n, DIAMOND)
            _cells(surf, CARD_GOLD, x0, y_n, DIAMOND_CORE)
            x1 = x0 + sign * 5 * UI_PX
            _fading_line(surf, x1, x1 + sign * CARD_SIDE_LEN, y_n - 1, CARD_PALE, fade=0.95)
            _fading_line(surf, x1 + sign * 6 * UI_PX, x1 + sign * (CARD_SIDE_LEN // 2),
                         y_n - 1 - 4 * UI_PX, CARD_GOLD, fade=0.95)
            _fading_line(surf, x1 + sign * 6 * UI_PX, x1 + sign * (CARD_SIDE_LEN // 2),
                         y_n - 1 + 4 * UI_PX, CARD_GOLD, fade=0.95)
            for i in range(1, 4):
                _cells(surf, CARD_GOLD, x1 + sign * (CARD_SIDE_LEN // 4) * i, y_n,
                       ((0, -1), (0, 1)))
        card = (surf, (0, top))
        self._card[boss_id] = card
        return card

    def _draw_spotlight(self, surf, boss, k):
        a = int(SPOT_ALPHA * k)
        if a <= 0:
            return
        dark = self._screen_buf((0, 0, 0, SPOT_ALPHA))
        hole = self._get("spot_hole", lambda: _radial(
            2 * SPOT_RADIUS, (0, 0, 0),
            lambda f: SPOT_ALPHA * max(0.0, min(1.0, (f - (1 - SPOT_SOFT)) / SPOT_SOFT)) ** 1.2))
        dark.set_alpha(int(255 * k))
        hole.set_alpha(int(255 * k))
        x, y, _ = self._screen_of(boss)
        hr = hole.get_rect(center=(x, y))
        self._blit_around(surf, dark, hr)
        surf.blit(hole, hr)

    def _solid(self, rgba):
        s = pygame.Surface(WINDOW, pygame.SRCALPHA)
        s.fill(rgba)
        return s

    @staticmethod
    def _blit_around(surf, full, hole):
        """`full` yfir allan skjáinn nema rétthyrninginn `hole` (fjórar blit-aðgerðir)."""
        w, h = surf.get_size()
        r = hole.clip(surf.get_rect())
        if r.w <= 0 or r.h <= 0:
            surf.blit(full, (0, 0))
            return
        for area in ((0, 0, w, r.top), (0, r.bottom, w, h - r.bottom),
                     (0, r.top, r.left, r.h), (r.right, r.top, w - r.right, r.h)):
            if area[2] > 0 and area[3] > 0:
                surf.blit(full, area[:2], area)

    # Fasaskipti
    def _draw_phase_flash(self, surf, boss):
        k = (1.0 - (self._phase_ms - PHASE_FLASH_DELAY_MS) / PHASE_FLASH_MS) * PHASE_FLASH_PEAK
        k *= flash_scale()             # ── V19 (ákvörðun I) ── Skjáleiftur (0 % slekkur)
        lv = int(round(k * GLOW_LEVELS))
        if lv <= 0:
            return
        levels = self._get("phase_glow", lambda: _glow_levels(PHASE_FLASH_RADIUS,
                                                             (255, 255, 255), 1.4))
        g = levels[lv - 1]
        x, y, _ = self._screen_of(boss)
        surf.blit(g, g.get_rect(center=(x, y)), special_flags=pygame.BLEND_RGB_ADD)

    def _draw_numeral(self, surf, boss, alpha):
        text = NUMERAL_TEXT.get(self._phase)
        if text is None:
            return
        img = self._get(("numeral", text), lambda: build_numeral(text))
        x, y, h = self._screen_of(boss, lift=1.0)
        rise = PHASE_NUM_RISE * min(1.0, self._phase_ms / PHASE_NUM_MS)
        rect = img.get_rect(midbottom=(x, int(y - PHASE_NUM_ABOVE + 4 * PHASE_NUM_BLOCK
                                              - rise)))
        if rect.top < PHASE_NUM_MIN_Y:
            rect.top = PHASE_NUM_MIN_Y
        img.set_alpha(alpha)
        surf.blit(img, rect)

    # Dauði
    def _keep(self, key, radius):
        """(biðminni, gríma) fyrir svæði sem heldur lit."""
        def build():
            buf = pygame.Surface((2 * radius, 2 * radius), pygame.SRCALPHA)
            mask = _radial(2 * radius, (255, 255, 255),
                           lambda f: 255 * max(0.0, min(1.0, (1.0 - f) / KEEP_SOFT)))
            return buf, mask
        return self._get(key, build)

    def _save_keep(self, surf, key, radius, center):
        buf, mask = self._keep(key, radius)
        buf.fill((0, 0, 0, 0))
        rect = pygame.Rect(0, 0, 2 * radius, 2 * radius)
        rect.center = center
        clip = rect.clip(surf.get_rect())
        if clip.w <= 0 or clip.h <= 0:
            return None
        buf.blit(surf, (clip.x - rect.x, clip.y - rect.y), clip)
        buf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        return buf, rect.topleft

    def _draw_gray(self, surf, boss):
        keeps = []
        bx, by, _ = self._screen_of(boss)
        k = self._save_keep(surf, "keep_boss", KEEP_BOSS_R, (bx, by))
        if k is not None:
            keeps.append(k)
        player = getattr(self.run, "player", None)
        if player is not None:
            px, py, _ = self._screen_of(player)
            k = self._save_keep(surf, "keep_player", KEEP_PLAYER_R, (px, py))
            if k is not None:
                keeps.append(k)
        g = self._gray
        mult = tuple(int(255 - (255 - c) * g) for c in GRAY_DARK)
        alpha = int(255 * g)
        w, h = surf.get_size()
        if w % GRAY_SCALE or h % GRAY_SCALE:
            gray = self._get(("gray", (w, h)), lambda: pygame.Surface((w, h)))
            pygame.transform.grayscale(surf, gray)
            gray.fill(mult, special_flags=pygame.BLEND_RGB_MULT)
            gray.set_alpha(alpha)
            surf.blit(gray, (0, 0))
        else:
            # V50 (A2): heimurinn er skalaður ×2 (nearest), svo grátónun og blöndun á
            # 640 × 360 gefur nákvæmlega sömu heimspixla (allar aðgerðirnar eru
            # pixil fyrir pixil); svo skalað upp beint í skjáinn, án alfa.
            small_size = (w // GRAY_SCALE, h // GRAY_SCALE)
            small, gray = self._get(("gray_small", small_size, surf.get_bitsize()), lambda: (
                pygame.Surface(small_size, 0, surf), pygame.Surface(small_size, 0, surf)))
            pygame.transform.scale(surf, small_size, small)
            pygame.transform.grayscale(small, gray)
            gray.fill(mult, special_flags=pygame.BLEND_RGB_MULT)
            if alpha >= 255:
                # fullur grátónn (allt hægið): blit með alfa 255 er afrit, svo grámyndin
                # sjálf fer upp (sparar blöndunina, sem er hægust einmitt við 255)
                pygame.transform.scale(gray, (w, h), surf)
            else:
                gray.set_alpha(alpha)
                small.blit(gray, (0, 0))
                pygame.transform.scale(small, (w, h), surf)
        for buf, pos in keeps:
            surf.blit(buf, pos)

    def _draw_wave(self, surf, boss, k):
        x, y, _ = self._screen_of(boss)
        r = int(WAVE_REACH * _ease_out(k))
        fade = (1.0 - k) ** 1.2 * flash_scale()      # ── V19 ── Skjáleiftur (0 % slekkur)
        # Þvotturinn fyrst (sama röð á skjánum: þvottur, svo hringirnir) því hringirnir
        # eru teiknaðir í sama biðminni (minni, bylgja 8).
        wash = int(WAVE_WASH * math.sin(math.pi * min(1.0, k * 1.15)) * fade ** 0.5)
        if wash > 0:
            inner = self._screen_buf((*WAVE_COLOR, 255))
            inner.set_alpha(wash)
            surf.blit(inner, (0, 0))
        layer = self._screen_buf((0, 0, 0, 0))
        for inset, a in WAVE_RINGS:
            rr = r - inset
            if rr > WAVE_RING_W:
                pygame.draw.circle(layer, (*WAVE_COLOR, int(a * fade)), (x, y), rr, WAVE_RING_W)
        surf.blit(layer, (0, 0))


ADDON = BossFrameAddon
