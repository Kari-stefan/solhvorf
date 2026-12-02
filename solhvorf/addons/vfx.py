"""P06 · Áhrifakerfi (VFX) (POLISH.md U4): stutt, skörp pixel-art áhrif eftir atburðum.

Lítið, poolað kerfi (ekki agnakerfið): fastur hámarksfjöldi áhrifa (VFX_POOL); þegar
poolið er fullt víkur elsta áhrifið. Hvert áhrif er eitt „Effect“ með tegund, stað,
aldri og líftíma; hreyfing hluta þess (neistar, brot, slæður ...) er reiknuð úr
lokaðri formúlu (aldur → staða), svo ekkert ástand breytist í teikningu og sama
atburðarás gefur sömu pixla. Slembi úr eigin random.Random (ALDREI run.rng).

Lög:
  draw_emissive (ADD, glóir): neistar, hringir, höggstjörnur, slóðir, glit, logatunga,
                              ljósgeisli kistu, rúnaneistar, ljósbylgja, rákir Dash
  draw_over (lýst af ljósi):  ryk, reykur, brot, slæður, mynt og lok kistu
Áhrif uppfærast í update(dt) og frjósa því í hit stop. Ekkert er teiknað á tile
sem er ekki sýnilegt (run.visible), og án virkra áhrifa er ekkert teiknað.
Engin ný Surface per ramma: reykhnoðrar eru forteiknaðir í cache (fáir lyklar).

v3 · V46: kveikjur nýju agnaforskriftanna (ParticleSystem run.particles; `PRESETS` í
render/particles.py, tölur í content/packs/v46_feel.py), lesnar af eigindum veranna:
- `dust_step`: þungt skref (hreyfistíll HEAVY, eða radíus ≥ HEAVY_RADIUS og hvorki svif né
  skrið), á skrefi verunnar (þegar göngurammi `anim_dist // stride` skiptir), upplýst og
  sýnileg; og rykgusa við dyr í biome 1 við room_cleared.
- `snow_puff` / `ash_puff`: rykgusa við hverjar dyr við room_cleared í biome 2 / 3.
- `spark_wall`: skot lendir á vegg (projectile_hit_wall), sýnilegt tile.
- `ecto`: upplýst svífandi vera (HOVER) á ferð, 6/s; aldrei óupplýst.
- `bone_chip`: enemy_killed á upplýstri veru í flokknum andi (audio/voices.py), eða þurs með
  þung skref (Haugbúi).
- `coin_burst`: pickup_taken með kind == "silver" (min(8, amount) agnir) að silfurtákninu.
- `heal`: hp_changed þegar hp hækkar.
- `ember` (6) úr lampanum við oil_low.
Síðasta dráp herbergis (room_cleared): rykgusa við hverjar dyr (slow motion var skorið,
ákvörðun aðallotu: hann breytti atburðarás eftir hreinsun).
"""

import math
import random

import pygame

from pygame.math import Vector2

from .. import config
from ..audio import voices
from ..config import FLARE, PALETTE, RARITY_COLORS, RUNES, TILE
from ..render import anim
from ..ui import layout
from . import Addon
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

# ══ Sjónrænir fastar ════════════════════════════════
VFX_POOL = 256                  # hámarksfjöldi virkra áhrifa
VFX_SEED_SALT = 0x0F6E_C7A5
VFX_SEED_MUL = 1000003
VFX_FLOOR_MUL = 7919
FADE_LEVELS = (1.0, 0.62, 0.30)     # birta í þremur þrepum (pixel art: engin samfelld dofnun)


def _rgb(hex_or_tuple):
    c = pygame.Color(hex_or_tuple)
    return (c.r, c.g, c.b)


WHITE = _rgb(PALETTE["W"])
CREAM = _rgb(PALETTE["w"])
GOLD = _rgb(PALETTE["y"])
PALE_GOLD = _rgb(PALETTE["Y"])
ORANGE = _rgb(PALETTE["o"])
RED = _rgb(PALETTE["r"])
DANGER_RED = _rgb("#FF3B4E")        # COLORS["danger"]: aðeins högg á Sunnu
ICE = _rgb(PALETTE["c"])
SMOKE = _rgb(PALETTE["G"])
SMOKE_HI = _rgb(PALETTE["g"])
SHADOW_SMOKE = _rgb(PALETTE["k"])
SHADOW_SMOKE_HI = _rgb(PALETTE["K"])
WOOD = _rgb(PALETTE["n"])
WOOD_DARK = _rgb(PALETTE["N"])
WOOD_LIGHT = _rgb(PALETTE["T"])

# Högg (damage_dealt)
HIT_SPARKS = 7
HIT_SPARK_DIST = 17             # px sem neisti fer
HIT_SPARK_SPREAD = 75           # gráður
HIT_SPARK_LEN = 3
HIT_SPARK_MS = 200
HIT_RING = (4, 11, 1)           # r0, r1, þykkt
HIT_RING_MS = 150
HIT_STAR = 5                    # armar höggstjörnu
HIT_STAR_MS = 34                # einn til tveir rammar (lengur í hit stop)
CRIT_SPARKS = 11
CRIT_SPARK_DIST = 22
CRIT_SPARK_MS = 280
CRIT_RING = (4, 17, 2)
CRIT_RING_MS = 210
CRIT_STAR = 8
CRIT_RAYS = 13                  # lengd krossgeisla
CRIT_RAYS_MS = 110
SPARK_WHITE_MIX = 0.45          # litir neista: litur veru blandaður við hvítt
SPARK_START_PX = 3              # neistar byrja utan við miðju (sjást í hit stop)
# P24b: neistar og höggstjarna byrja UTAN við útlínu verunnar (í höggstefnu), í gylltum
# og appelsínugulum lit með dökkri brún (sjást á hvítu höggblikki verunnar í hit stop).
HIT_OUTSIDE_PAD = 2             # px utan við hálfa breidd sprite-sins
HIT_OUTSIDE_MAX = 11            # mest þetta frá miðju (stærri verur)
HIT_SPARK_COLORS = (PALE_GOLD, GOLD, ORANGE)
HIT_EDGE_COLOR = _rgb(PALETTE["k"])     # dökk brún undir neistum (heimslag)
HIT_STAR_COLOR = GOLD
CRIT_STAR_COLOR = PALE_GOLD

# Sveifla
SWING_TRAIL_MS = 150
SWING_SWEEP = 0.55              # hluti líftímans sem höfuðið fer yfir bogann
SWING_TAIL = ((0.14, 3, 1.0), (0.30, 2, 0.62), (0.50, 1, 0.30))   # (lengd, þykkt, birta)
SWING_COLORS = {"atgeir": CREAM, "sax": CREAM, "stafur": ICE}

# Skot
TRAIL_MS = 90
WALL_SPARKS = 5
WALL_SPARK_MS = 170
WALL_STAR = 3
BLAST_SPARKS = 10
BLAST_MS = 260

# Dash
DASH_DUST_START = 4             # hnoðrar þar sem Sunna leggur af stað (lágt, breitt ský)
DASH_DUST_END = 3
DASH_DUST_MS = 380
DASH_CLOUD_MS = 440             # skýið við upphaf: þenst og þynnist
DASH_CLOUD_W = 7                # hálf breidd skýsins (px)
DASH_CLOUD_R = (2, 5)           # radíus hnoðranna (byrjun, lok)
DASH_STREAK_MS = 130
DASH_STREAK_ROWS = (-7, -3, 2)  # y-hliðrun ráka (px frá miðju Sunnu)
DASH_STREAK_LEVEL = 0.55
DASH_STREAK_GAP = 7          # rákirnar enda 7 px fyrir aftan Sunnu
WALK_DUST_EVERY_PX = 12.0       # annað hvert skref (STRIDE 6 px)
WALK_DUST_MS = 340
WALK_DUST_PUFFS = 2
FEET_DY = 6
DUST_COLORS = {1: (_rgb(PALETTE["g"]), _rgb(PALETTE["s"])),
               2: (_rgb(PALETTE["s"]), _rgb(PALETTE["w"])),
               3: (_rgb(PALETTE["T"]), _rgb(PALETTE["t"]))}

# Dauði óvina (P24b: stærri, skýrari lögun og lengri en lituðu korn agnakerfisins)
DEATH_SMOKE_MS = 560            # reykur annars staðar (Blossi, sprengingar)
DEATH_COLUMN_MS = 950           # ryksúla þar sem óvinur dó
DEATH_COLUMN_DELAY = 40         # súlan rís rétt á eftir kornunum
DEATH_COLUMN_H = 14             # hæð súlunnar (px) í byrjun
DEATH_SHARD_MS = 520            # brot úr tunnum
DEATH_BIG_SHARD_MS = 1000       # stór brot úr óvini liggja lengur
DEATH_BIG_SHARDS = 3            # 2–3 stór brot ...
DEATH_SMALL_SHARDS = 3          # ... og fáein smá
DEATH_WISP_MS = 1050            # vofa sem stígur upp og leysist upp
DEATH_GHOST_RISE = 16           # px sem vofan rís
DEATH_GHOST_STEPS = 4           # upplausn í 4 römmum
DEATH_GHOST_COLOR = tuple(int(a + (b - a) * 0.35) for a, b in zip(CREAM, ICE))
DEATH_GHOST_EDGE = _rgb(PALETTE["s"])
DEATH_PUFFS = 4
DEATH_WISPS = 4
ELITE_MULT = 1.7
ELITE_RING = (5, 22, 2)
ELITE_RING_MS = 320
SHADOW_ID = "skuggabaldur"

# Blossi
FLARE_RING_MS = 380
FLARE_RING2_DELAY = 90
FLARE_RAYS_MS = 70
FLARE_RAY_LEN = 22

# Eldstæði
IGNITE_SPARKS = 12
IGNITE_MS = 320
FLAME_MS = 300
FLAME_H = 15
FLAME_DY = -7                   # loginn ofan á eldstæðinu
SNUFF_MS = 600

# Pickup, tunna, kista, rún
PICKUP_COLORS = {"oil": GOLD, "silver": WHITE, "heart": RED}
GLINT_MS = 300
RISE_MS = 420
BARREL_STAVES = 7
BARREL_DROPS = 4
CHEST_COINS = 8
CHEST_MS = 700
# Lok kistunnar (P24b): skýst upp og til hliðar, lendir á gólfinu og dofnar þar strax.
LID_VY = -80.0                  # px/s upp
LID_VX = 26.0                   # px/s til hliðar
LID_GRAVITY = 600.0
LID_GROUND = 6.0                # px neðan við upphafsstað (gólfið við kistuna)
LID_FADE_MS = 120               # dofnar (dither) á þessum tíma eftir lendingu
LID_LAND_MS = 1000.0 * (-LID_VY + math.sqrt(LID_VY * LID_VY + 2 * LID_GRAVITY * LID_GROUND)) \
    / LID_GRAVITY
LID_MS = LID_LAND_MS + LID_FADE_MS
BEAM_MS = 560
BEAM_H = 34
BEAM_W = 9                      # breidd geislans neðst (keila: mjókkar upp)
RUNE_RING_MS = 420
RUNE_SPARKS = 10
RUNE_CONVERGE_MS = 480
RUNE_CONVERGE_R = 30

# Herbergi
WAVE_MS = 700
DOOR_SPARKS = 6
DOOR_DUST_MS = 420

# Sunna
PLAYER_HIT_SPARKS = 7
PLAYER_HIT_MS = 220
PLAYER_HIT_RING = (4, 12, 1)
REVIVE_RING = (6, 52, 3)
REVIVE_MS = 520

# Boss
PHASE_RING = (10, 120, 3)
PHASE_MS = 600
BOSS_DEATH_MS = 1000
BOSS_DEATH_BURSTS = 9
BOSS_BURST_R = 26
BOSS_BURST_MS = 300

GRAVITY = 260.0                 # px/s² fyrir brot og mynt

# ── V46 ── kveikjur nýju agnanna (sjónrænir fastar)
HEAVY_RADIUS = 9                # vera með þennan radíus eða stærri stígur þungt
STEP_STYLES_LIGHT = (anim.HOVER, anim.CRAWL)    # svífa / skríða: engin þung skref
DOOR_GUST_COUNT = 10            # agnir rykgusunnar við hverjar dyr (room_cleared)
DOOR_GUST_PRESET = {1: "dust_step", 2: "snow_puff", 3: "ash_puff"}
COIN_BURST_MAX = 8
OIL_LOW_EMBERS = 6              # lampinn hóstar: ember með count=6
LAMP_EMBER_OFFSET = (4, -3)     # eins og í runi ef teiknaður rammi gefur engan loga

EMISSIVE = 0
OVER = 1
CHAIN = 2                       # ósýnilegt: sendir frá sér áhrif (dauði Boss)


def _scale(c, k):
    return (int(c[0] * k), int(c[1] * k), int(c[2] * k))


def _mix(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


def _level(f):
    """Birtuþrep eftir hlutfalli líftíma (0 → 1)."""
    if f < 0.45:
        return FADE_LEVELS[0]
    if f < 0.75:
        return FADE_LEVELS[1]
    return FADE_LEVELS[2]


def _dither_step(f):
    """0 heilt, 1 köflótt, 2 strjált (dofnun í heimslagi)."""
    return 0 if f < 0.35 else (1 if f < 0.68 else 2)


def _ease_out(f):
    return 1.0 - (1.0 - f) * (1.0 - f)


class Effect:
    __slots__ = ("kind", "layer", "x", "y", "age", "life", "delay", "angle", "size",
                 "color", "data", "edge")

    def __init__(self):
        self.data = None
        self.edge = False           # P24b: dökk brún á heimslaginu undir (neistar, stjarna)


class VfxAddon(Addon):
    order = 60

    def __init__(self, run):
        super().__init__(run)
        self.capacity = VFX_POOL
        self._free = [Effect() for _ in range(VFX_POOL)]
        self.active = []
        self.rng = random.Random(VFX_SEED_SALT)
        self._puffs = {}            # (r, color, hi, dither) -> Surface (cache)
        self._ghosts = {}           # (sprite, þrep) -> vofumynd (cache)
        self._colors = {}           # sprite -> neistalitir
        self._halfw = {}            # sprite -> hálf breidd (px)
        self._draw = {
            "sparks": self._d_sparks, "ring": self._d_ring, "star": self._d_star,
            "rays": self._d_rays, "swing": self._d_swing, "trail": self._d_trail,
            "streak": self._d_trail, "glint": self._d_glint, "rise": self._d_rise,
            "flame": self._d_flame, "beam": self._d_beam, "converge": self._d_converge,
            "dust": self._d_puffs, "smoke": self._d_puffs, "shards": self._d_shards,
            "wisps": self._d_wisps, "lid": self._d_lid,
        }
        self._reset_tracking()

    # ── Lífsferill ────────────────────────────────
    def _reset_tracking(self):
        self._last_ppos = None
        self._walk_px = 0.0
        self._was_dash = False
        self._reset_v46()

    # ── V46 ── ástand kveiknanna (veikt: haldið aðeins um verur sem lifa núna)
    def _reset_v46(self):
        self._steps = {}            # vera -> síðasti gönguramminn (anim_dist // stride)
        self._ecto = {}             # vera -> brot sem safnast (6/s)
        player = self._player()
        self._hp = getattr(player, "hp", None)

    def _reseed(self):
        ctx = getattr(self.run, "ctx", None)
        seed = getattr(ctx, "seed", 0) or 0
        floor_no = getattr(ctx, "biome_index", 1) or 1
        self.rng = random.Random((int(seed) * VFX_SEED_MUL) ^ VFX_SEED_SALT
                                 ^ (int(floor_no) * VFX_FLOOR_MUL))

    def on_enter(self):
        self._reseed()
        bus = self.run.bus
        for event, fn in (
                ("damage_dealt", self._on_damage), ("enemy_killed", self._on_killed),
                ("weapon_swing", self._on_swing), ("dash_used", self._on_dash),
                ("flare_used", self._on_flare), ("brazier_changed", self._on_brazier),
                ("pickup_taken", self._on_pickup), ("barrel_opened", self._on_barrel),
                ("chest_opened", self._on_chest), ("rune_taken", self._on_rune),
                ("room_cleared", self._on_room_cleared), ("doors_locked", self._on_doors),
                ("projectile_hit_wall", self._on_wall), ("projectile_exploded", self._on_blast),
                ("player_hit", self._on_player_hit), ("player_revived", self._on_revive),
                ("boss_phase", self._on_boss_phase), ("boss_defeated", self._on_boss_dead),
                ("hp_changed", self._on_hp_v46), ("oil_low", self._on_oil_low_v46)):
            bus.subscribe(event, fn, owner=self)
        self._reset_v46()

    def on_floor(self):
        self.clear()
        self._reseed()
        self._reset_tracking()

    def on_exit(self):
        self.run.bus.unsubscribe_owner(self)
        self.clear()
        self._steps = {}
        self._ecto = {}

    # ── Pool ──────────────────────────────────────
    def clear(self):
        self._free.extend(self.active)
        self.active = []

    def __len__(self):
        return len(self.active)

    def counts(self):
        out = {}
        for e in self.active:
            out[e.kind] = out.get(e.kind, 0) + 1
        return out

    def of_kind(self, kind):
        return [e for e in self.active if e.kind == kind]

    def spawn(self, kind, pos, life, layer=EMISSIVE, delay=0.0, angle=0.0, size=0.0,
              color=WHITE, data=None, edge=False):
        if self._free:
            e = self._free.pop()
        else:
            e = self.active.pop(0)          # elsta víkur
        e.kind, e.layer = kind, layer
        e.x, e.y = float(pos[0]), float(pos[1])
        e.age, e.life, e.delay = 0.0, float(life), float(delay)
        e.angle, e.size, e.color, e.data = float(angle), float(size), color, data
        e.edge = edge
        self.active.append(e)
        return e

    # ── Hjálparföll ───────────────────────────────
    def _player(self):
        return getattr(self.run, "player", None)

    def _biome(self):
        ctx = getattr(self.run, "ctx", None)
        return getattr(ctx, "biome_index", 1) or 1

    def visible(self, x, y):
        run = self.run
        if getattr(run, "test_room", False) or getattr(run, "reveal_all", False):
            return True
        try:
            if run.see_all:
                return True
        except AttributeError:
            pass
        floor = getattr(run, "floor", None)
        if floor is None:
            return True
        return (int(x // TILE), int(y // TILE)) in run.visible

    def _sprite_colors(self, name):
        cols = self._colors.get(name)
        if cols is None:
            raw = []
            assets = getattr(getattr(self.run, "game", None), "assets", None)
            if assets is not None and name:
                try:
                    raw = assets.sprite_colors(name)
                except KeyError:
                    raw = []
            # bjartari litirnir fyrst; blandaðir við hvítt
            raw = sorted(raw, key=lambda c: -(c[0] + c[1] + c[2]))[:3] or [CREAM]
            cols = tuple(_mix(c, WHITE, SPARK_WHITE_MIX) for c in raw)
            self._colors[name] = cols
            self._colors[("raw", name)] = tuple(raw)
        return cols

    def _raw_colors(self, name):
        self._sprite_colors(name)
        return self._colors[("raw", name)]

    def _sprite_h(self, name):
        assets = getattr(getattr(self.run, "game", None), "assets", None)
        try:
            return assets.sprite_size(name) if assets is not None else 16
        except KeyError:
            return 16

    def _assets(self):
        return getattr(getattr(self.run, "game", None), "assets", None)

    def _half_width(self, name):
        """Hálf breidd sýnilega hluta sprite-sins (px, án útlínu); í cache."""
        hw = self._halfw.get(name)
        if hw is None:
            hw = 7
            assets = self._assets()
            if assets is not None and name:
                try:
                    img = assets.sprite(name, outline=False)
                    r = img.get_bounding_rect()
                    if r.w > 0:
                        hw = max(3, (r.w + 1) // 2)
                except KeyError:
                    pass
            self._halfw[name] = hw
        return hw

    def _ghost(self, name, step):
        """Vofa veru: ljós skuggamynd sprite-sins sem leysist upp í DEATH_GHOST_STEPS
        þrepum (heil, köflótt, strjál, örfáir pixlar) og teygist upp; í cache."""
        key = (name, step)
        img = self._ghosts.get(key)
        if img is not None:
            return img
        assets = self._assets()
        src = None
        if assets is not None and name:
            try:
                src = assets.sprite(name, outline=False)
            except KeyError:
                src = None
        if src is None:
            src = pygame.Surface((9, 10), pygame.SRCALPHA)
            src.fill((255, 255, 255, 255))
        w, h = src.get_size()
        stretch = step                          # teygist upp um 1 px per þrep
        img = pygame.Surface((w, h + stretch), pygame.SRCALPHA)
        img.fill((0, 0, 0, 0))
        solid = set()
        for y in range(h):
            for x in range(w):
                if src.get_at((x, y)).a:
                    solid.add((x, y))
        for (x, y) in solid:
            yy = y + stretch - (stretch * (h - y)) // max(1, h)    # efri hluti teygist
            if step == 1 and (x + y) % 2:
                continue
            if step == 2 and (x % 2 or (y + x // 2) % 2):
                continue
            if step >= 3 and ((x * 7 + y * 3) % 5):
                continue
            edge = any((x + dx, y + dy) not in solid
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            img.set_at((x, yy), (*(DEATH_GHOST_EDGE if edge else DEATH_GHOST_COLOR), 255))
        self._ghosts[key] = img
        return img

    def _spark_data(self, n, angle, spread, dist, colors, length=HIT_SPARK_LEN):
        rng = self.rng
        out = []
        for i in range(n):
            a = math.radians(angle + rng.uniform(-spread / 2, spread / 2))
            d = dist * rng.uniform(0.55, 1.0)
            out.append((math.cos(a), math.sin(a), d, colors[i % len(colors)],
                        rng.randint(max(1, length - 1), length + 1)))
        return out

    def _sparks(self, pos, n, angle, spread, dist, colors, life, gravity=0.0, delay=0.0,
                length=HIT_SPARK_LEN, edge=False):
        return self.spawn("sparks", pos, life, delay=delay, size=gravity, edge=edge,
                          data=self._spark_data(n, angle, spread, dist, colors, length))

    def _puff_data(self, n, spread_x, spread_y, r0, r1, rise, drift=(0.0, 0.0)):
        rng = self.rng
        # Radíusar eru heiltölur (ekki slembnar): fáir, fastir lyklar í hnoðra-cache.
        r0, r1 = int(r0), int(r1)
        return [(rng.uniform(-spread_x, spread_x), rng.uniform(-spread_y, spread_y),
                 r0, r1 + (i % 2),
                 rise * rng.uniform(0.6, 1.0),
                 drift[0] * rng.uniform(0.5, 1.0), drift[1] * rng.uniform(0.5, 1.0))
                for i in range(n)]

    def _dust(self, pos, n, life, spread=(4, 2), radius=(1, 3), rise=3.0, drift=(0, 0),
              kind="dust", colors=None, delay=0.0):
        cols = colors or DUST_COLORS.get(self._biome(), DUST_COLORS[1])
        return self.spawn(kind, pos, life, layer=OVER, color=cols, delay=delay,
                          data=self._puff_data(n, spread[0], spread[1], radius[0],
                                               radius[1], rise, drift))

    def _column(self, base, n, life, k, colors):
        """Ryksúla: hnoðrar raðaðir upp frá fótum veru, efri hnoðrar rísa hærra og
        breiðast meira (lögunin les sem súla sem leysist upp)."""
        rng = self.rng
        data = []
        for i in range(n):
            t = i / max(1, n - 1)                    # 0 neðst … 1 efst
            dy = -t * DEATH_COLUMN_H * k
            r0 = 2 if t > 0.3 else 3
            r1 = int(3 + 2 * k * t) + (i % 2)
            rise = (4 + 14 * t) * k * rng.uniform(0.8, 1.0)
            side = -1 if i % 2 else 1
            x0 = side * (5 - 3 * t) * k * rng.uniform(0.6, 1.0)    # breiðari neðst
            vx = side * rng.uniform(2.0, 6.0) * (1.4 - t) * k
            data.append((x0, dy, r0, r1, rise, vx, 0.0))
        return self.spawn("smoke", base, life, layer=OVER, color=colors,
                          delay=DEATH_COLUMN_DELAY, size=2.0, data=data)

    def _death_shards(self, raw, k):
        """2–3 stór brot (með dökkri brún) sem þeytast út og lenda, og fáein smá."""
        rng = self.rng
        out = []
        big = DEATH_BIG_SHARDS if k <= 1.0 else DEATH_BIG_SHARDS + 1
        for i in range(big + DEATH_SMALL_SHARDS):
            is_big = i < big
            a = math.tau * (i + rng.uniform(0.1, 0.9)) / (big if is_big else DEATH_SMALL_SHARDS)
            s = (38 if is_big else 52) * k * rng.uniform(0.6, 1.0)
            col = raw[i % len(raw)]
            size = (3 + (i % 2)) if is_big else 1 + (i % 2)
            out.append((math.cos(a) * s, math.sin(a) * s * 0.5 - (55 if is_big else 40)
                        * rng.uniform(0.7, 1.0), col, size, rng.uniform(4, 8)))
        return out

    def _shard_data(self, n, colors, speed, up, size=1, angle=None, spread=360):
        rng = self.rng
        out = []
        for i in range(n):
            if angle is None:
                a = rng.uniform(0, 2 * math.pi)
            else:
                a = math.radians(angle + rng.uniform(-spread / 2, spread / 2))
            s = speed * rng.uniform(0.5, 1.0)
            out.append((math.cos(a) * s, math.sin(a) * s * 0.5 - up * rng.uniform(0.6, 1.0),
                        colors[i % len(colors)], size + (i % 2 if size > 1 else 0),
                        rng.uniform(4, 8)))
        return out

    # ── Atburðir ──────────────────────────────────
    def _on_damage(self, amount=0, crit=False, source=None, pos=None, target=None,
                   melee=False, dot=False, **_):
        if pos is None or dot:      # ── V23 ── Sólbruni: engar agnir
            return
        player = self._player()
        origin = getattr(player, "pos", None)
        if origin is not None and (pos - origin).length_squared() > 0:
            ang = math.degrees(math.atan2(pos.y - origin.y, pos.x - origin.x))
        else:
            ang = 0.0
        name = getattr(target, "sprite", None)
        y = pos.y - 2
        p = (pos.x, y)
        # P24b: neistar og höggstjarna byrja utan við útlínu verunnar, í höggstefnu
        # (sjást á hvítu höggblikkinu í hit stop); gyllt/appelsínugult með dökkri brún.
        a = math.radians(ang)
        out = min(HIT_OUTSIDE_MAX, self._half_width(name) + HIT_OUTSIDE_PAD)
        ex = (pos.x + math.cos(a) * out, y + math.sin(a) * out)
        if crit:
            self._sparks(ex, CRIT_SPARKS, ang, HIT_SPARK_SPREAD + 25, CRIT_SPARK_DIST,
                         HIT_SPARK_COLORS, CRIT_SPARK_MS, length=HIT_SPARK_LEN + 1,
                         edge=True)
            r0, r1, w = CRIT_RING
            self.spawn("ring", p, CRIT_RING_MS, size=r1, color=GOLD, data=(r0, w))
            self.spawn("star", ex, HIT_STAR_MS, size=CRIT_STAR, color=CRIT_STAR_COLOR,
                       edge=True)
            self.spawn("rays", p, CRIT_RAYS_MS, size=CRIT_RAYS, angle=45, color=GOLD,
                       data=4)
        else:
            self._sparks(ex, HIT_SPARKS, ang, HIT_SPARK_SPREAD, HIT_SPARK_DIST,
                         HIT_SPARK_COLORS, HIT_SPARK_MS, edge=True)
            r0, r1, w = HIT_RING
            self.spawn("ring", p, HIT_RING_MS, size=r1, color=CREAM, data=(r0, w))
            self.spawn("star", ex, HIT_STAR_MS, size=HIT_STAR, color=HIT_STAR_COLOR,
                       edge=True)

    def _on_killed(self, enemy_id=None, elite=False, lit=True, had_loot=False, pos=None, **_):
        if pos is None:
            return
        if lit and bones_of(enemy_id) and self.visible(pos.x, pos.y):      # ── V46 ──
            self._emit("bone_chip", (pos.x, pos.y - self._sprite_h(enemy_id) * 0.3))
        k = ELITE_MULT if elite else 1.0
        h = self._sprite_h(enemy_id)
        cy = pos.y - h * 0.3
        raw = self._raw_colors(enemy_id)
        if enemy_id == SHADOW_ID:
            self._dust((pos.x, cy), int(DEATH_PUFFS * k) + 2, DEATH_SMOKE_MS * k,
                       spread=(5 * k, 4 * k), radius=(2, 4 * k), rise=12 * k,
                       kind="smoke", colors=(SHADOW_SMOKE, SHADOW_SMOKE_HI))
        elif anim.style_of(enemy_id) == anim.HOVER:
            # Vofa: ljós skuggamynd verunnar stígur upp og leysist upp í 4 römmum,
            # með slæðum sem fylgja henni.
            light = (CREAM, _mix(raw[0], WHITE, 0.4), _rgb(PALETTE["s"]))
            rng = self.rng
            n = int(DEATH_WISPS * k)
            wisps = [((i - (n - 1) / 2) * 4.0 + rng.uniform(-1, 1), rng.uniform(-2, 4),
                      rng.uniform(14, 24) * k, rng.uniform(0, 6.28), rng.randint(6, 9),
                      light[i % len(light)])
                     for i in range(n)]
            self.spawn("wisps", (pos.x, cy), DEATH_WISP_MS * k, layer=OVER,
                       size=DEATH_GHOST_RISE * k, data=(enemy_id, pos.y, wisps))
        else:
            # Ryksúla (hnoðrar í lóðréttri súlu sem rísa og breiðast) og 2–3 stór brot.
            mid = raw[min(1, len(raw) - 1)]
            smoke = (_mix(SMOKE_HI, mid, 0.25), _mix(_rgb(PALETTE["s"]), mid, 0.15))
            self._column((pos.x, pos.y + 2), int(DEATH_PUFFS * k) + 2, DEATH_COLUMN_MS * k,
                         k, smoke)
            self.spawn("shards", (pos.x, cy), DEATH_BIG_SHARD_MS * k, layer=OVER,
                       size=h * 0.3 + 2,
                       data=self._death_shards(raw, k))
        if elite:
            r0, r1, w = ELITE_RING
            self.spawn("ring", (pos.x, cy), ELITE_RING_MS, size=r1, color=GOLD, data=(r0, w))

    def _on_swing(self, pos=None, angle=0.0, hit=False, **_):
        player = self._player()
        weapon = getattr(player, "weapon", None)
        if weapon is None:
            return
        lmb = weapon.cfg.get("lmb", {})
        arc, rng_px = lmb.get("arc"), lmb.get("range")
        if arc is None or rng_px is None:
            return
        color = SWING_COLORS.get(weapon.weapon_id, CREAM)
        self.spawn("swing", (0, 0), SWING_TRAIL_MS, angle=angle, size=float(rng_px),
                   color=color, data=float(arc))

    def _on_dash(self, cooldown_ms=0, pos=None, **_):
        player = self._player()
        if pos is None or player is None:
            return
        d = getattr(player, "dash_dir", None)
        bx, by = (-d.x, -d.y) if d is not None and d.length_squared() else (-1.0, 0.0)
        # P24b: lágt, breitt ský (3–4 flatir hnoðrar) sem þenst út til hliðanna og
        # þynnist; ekki hnöttóttur steinn.
        rng = self.rng
        n = DASH_DUST_START
        data = []
        for i in range(n):
            side = -1 if i % 2 == 0 else 1
            dx = side * (1 + (i // 2) * DASH_CLOUD_W * 0.6) + rng.uniform(-1, 1)
            data.append((dx, rng.uniform(-0.5, 0.5), DASH_CLOUD_R[0], DASH_CLOUD_R[1] + (i % 2),
                         rng.uniform(1.0, 2.5),
                         side * rng.uniform(4, 7) + bx * 6, by * 3))
        cols = DUST_COLORS.get(self._biome(), DUST_COLORS[1])
        self.spawn("dust", (pos.x, pos.y + FEET_DY - 1), DASH_CLOUD_MS, layer=OVER, color=cols,
                   size=1.0, data=data)

    def _on_flare(self, pos=None, **_):
        if pos is None:
            return
        r = float(FLARE["radius"])
        p = (pos.x, pos.y - 4)
        self.spawn("ring", p, FLARE_RING_MS, size=r, color=PALE_GOLD, data=(4, 3))
        self.spawn("ring", p, FLARE_RING_MS, size=r * 0.8, color=GOLD, data=(2, 1),
                   delay=FLARE_RING2_DELAY)
        self.spawn("rays", p, FLARE_RAYS_MS, size=FLARE_RAY_LEN, angle=0, color=WHITE, data=8)

    def _on_brazier(self, pos=None, lit=True, **_):
        if pos is None:
            return
        p = (pos.x, pos.y + FLAME_DY)
        if lit:
            self._sparks(p, IGNITE_SPARKS, -90, 360, 20, (PALE_GOLD, GOLD, ORANGE), IGNITE_MS,
                         gravity=-10, length=3)
            self.spawn("flame", p, FLAME_MS, size=FLAME_H)
        else:
            self._dust(p, 4, SNUFF_MS, spread=(2, 1), radius=(1, 3), rise=14, kind="smoke",
                       colors=(SMOKE, SMOKE_HI))

    def _on_pickup(self, kind=None, amount=0, pos=None, **_):
        player = self._player()
        p = pos if pos is not None else getattr(player, "pos", None)
        if p is None:
            return
        color = PICKUP_COLORS.get(kind, CREAM)
        if kind == "silver":                                            # ── V46 ──
            n = min(COIN_BURST_MAX, int(amount or 0))
            if n > 0:
                self._emit("coin_burst", (p.x, p.y - 3), count=n, target=self._silver_target())
        self.spawn("glint", (p.x, p.y - 3), GLINT_MS, color=color)
        rng = self.rng
        motes = [(rng.uniform(-4, 4), rng.uniform(8, 14), rng.uniform(0, 6.28))
                 for _ in range(3)]
        self.spawn("rise", (p.x, p.y - 2), RISE_MS, color=color, data=motes)

    def _on_barrel(self, pos=None, **_):
        if pos is None:
            return
        p = (pos.x, pos.y - 4)
        self.spawn("shards", p, DEATH_SHARD_MS, layer=OVER, size=6,
                   data=self._shard_data(BARREL_STAVES, (WOOD, WOOD_LIGHT, WOOD_DARK), 60,
                                         55, size=2))
        self.spawn("shards", p, DEATH_SHARD_MS, layer=OVER, size=5,
                   data=self._shard_data(BARREL_DROPS, (GOLD, ORANGE), 40, 65))
        self._dust((pos.x, pos.y + 2), 3, DASH_DUST_MS, spread=(4, 1), radius=(1, 3))

    def _on_chest(self, pos=None, silver=0, **_):
        if pos is None:
            return
        p = (pos.x, pos.y - 4)
        self.spawn("lid", p, LID_MS, layer=OVER, data=1 if self.rng.random() < 0.5 else -1)
        self.spawn("beam", p, BEAM_MS, size=BEAM_H, color=PALE_GOLD)
        n = max(3, min(CHEST_COINS, int(silver) or CHEST_COINS))
        self.spawn("shards", p, CHEST_MS, layer=OVER, size=7,
                   data=self._shard_data(n, (GOLD, PALE_GOLD), 50, 95, size=1,
                                         angle=-90, spread=150))
        self._sparks(p, 6, -90, 120, 18, (PALE_GOLD, GOLD), CHEST_MS * 0.6, length=2)

    def _on_rune(self, rune_id=None, **_):
        player = self._player()
        if player is None:
            return
        rarity = RUNES.get(rune_id, {}).get("rarity", "common")
        color = _rgb(RARITY_COLORS.get(rarity, RARITY_COLORS["common"]))
        p = (player.pos.x, player.pos.y - 4)
        self.spawn("ring", p, RUNE_RING_MS, size=RUNE_CONVERGE_R, color=color, data=(4, 2))
        rng = self.rng
        sparks = [(rng.uniform(0, 2 * math.pi), RUNE_CONVERGE_R * rng.uniform(0.7, 1.1),
                   rng.uniform(0.0, 0.25)) for _ in range(RUNE_SPARKS)]
        self.spawn("converge", p, RUNE_CONVERGE_MS, color=color, data=sparks)

    def _room(self, index):
        floor = getattr(self.run, "floor", None)
        for room in getattr(floor, "rooms", ()) or ():
            if room.index == index:
                return room
        return None

    def _on_room_cleared(self, index=None, seals=0, **_):
        room = self._room(index)
        if room is None:
            return
        self._last_kill(room)                                           # ── V46 ──
        cx, cy = room.center_px()
        doors = [((tx + 0.5) * TILE, (ty + 0.5) * TILE)
                 for group in room.doors for (tx, ty) in group]
        far = max((math.hypot(x - cx, y - cy) for x, y in doors), default=TILE * 4)
        self.spawn("ring", (cx, cy), WAVE_MS, size=far, color=GOLD, data=(2, 2))
        for x, y in doors:
            t = math.hypot(x - cx, y - cy) / far if far else 1.0
            self._sparks((x, y), DOOR_SPARKS, -90, 360, 10, (PALE_GOLD, GOLD), 260,
                         delay=WAVE_MS * _ease_inv(t), length=2)

    def _on_doors(self, index=None, **_):
        room = self._room(index)
        if room is None:
            return
        for group in room.doors:
            for tx, ty in group:
                self._dust(((tx + 0.5) * TILE, (ty + 0.5) * TILE), 3, DOOR_DUST_MS,
                           spread=(6, 5), radius=(2, 4), rise=5)

    def _find_projectile(self, pos):
        pool = getattr(self.run, "projectiles", None)
        for p in getattr(pool, "active", ()) or ():
            if not p.alive and p.pos == pos:
                return p
        return None

    def _on_wall(self, pos=None, **_):
        if pos is None:
            return
        proj = self._find_projectile(pos)
        if self.visible(pos.x, pos.y):                                  # ── V46 ──
            v = getattr(proj, "velocity", None)
            back = None
            if v is not None and v.length_squared() > 0:
                back = Vector2(-v.x, -v.y)
            self._emit("spark_wall", (pos.x, pos.y), direction=back)
        if proj is None or proj.owner != "player":
            return
        color = _proj_color(proj)
        v = proj.velocity
        back = math.degrees(math.atan2(-v.y, -v.x)) if v.length_squared() else 0.0
        self._sparks((pos.x, pos.y), WALL_SPARKS, back, 110, 9, (WHITE, color), WALL_SPARK_MS,
                     length=2)
        self.spawn("star", (pos.x, pos.y), HIT_STAR_MS, size=WALL_STAR, color=color)

    def _on_blast(self, pos=None, radius=0, light_ms=0, **_):
        if pos is None:
            return
        p = (pos.x, pos.y)
        self.spawn("ring", p, BLAST_MS, size=max(4.0, float(radius)), color=ORANGE, data=(3, 2))
        self._sparks(p, BLAST_SPARKS, 0, 360, max(8.0, radius * 0.8), (PALE_GOLD, GOLD, ORANGE),
                     BLAST_MS)
        self.spawn("star", p, HIT_STAR_MS * 2, size=6, color=PALE_GOLD)
        self._dust(p, 4, DEATH_SMOKE_MS, spread=(radius * 0.4, radius * 0.3), radius=(2, 4),
                   rise=8, kind="smoke", colors=(SMOKE, SMOKE_HI))

    def _on_player_hit(self, amount=0, source_id=None, **_):
        player = self._player()
        if player is None:
            return
        p = (player.pos.x, player.pos.y - 4)
        self._sparks(p, PLAYER_HIT_SPARKS, 0, 360, 11, (WHITE, DANGER_RED, RED), PLAYER_HIT_MS)
        r0, r1, w = PLAYER_HIT_RING
        self.spawn("ring", p, PLAYER_HIT_MS, size=r1, color=DANGER_RED, data=(r0, w))

    def _on_revive(self, **_):
        player = self._player()
        if player is None:
            return
        p = (player.pos.x, player.pos.y - 4)
        r0, r1, w = REVIVE_RING
        self.spawn("ring", p, REVIVE_MS, size=r1, color=GOLD, data=(r0, w))
        self.spawn("ring", p, REVIVE_MS, size=r1 * 0.6, color=PALE_GOLD, data=(r0, 1),
                   delay=90)
        self._sparks(p, 12, 0, 360, 26, (PALE_GOLD, GOLD), REVIVE_MS)

    def _boss_pos(self):
        boss = getattr(self.run, "boss", None)
        if boss is None:
            return None
        return (boss.pos.x, boss.pos.y - self._sprite_h(getattr(boss, "sprite", "")) * 0.35)

    def _on_boss_phase(self, boss_id=None, phase=0, **_):
        p = self._boss_pos()
        if p is None:
            return
        r0, r1, w = PHASE_RING
        self.spawn("ring", p, PHASE_MS, size=r1, color=CREAM, data=(r0, w))
        self.spawn("ring", p, PHASE_MS, size=r1 * 0.7, color=GOLD, data=(r0, 2), delay=120)

    def _on_boss_dead(self, boss_id=None, **_):
        p = self._boss_pos()
        if p is None:
            return
        rng = self.rng
        times = sorted(rng.uniform(0, BOSS_DEATH_MS * 0.85) for _ in range(BOSS_DEATH_BURSTS))
        times[0] = 0.0
        offs = [(rng.uniform(-BOSS_BURST_R, BOSS_BURST_R),
                 rng.uniform(-BOSS_BURST_R * 0.8, BOSS_BURST_R * 0.6)) for _ in times]
        offs[0] = (0.0, 0.0)
        chain = self.spawn("chain", p, BOSS_DEATH_MS, layer=CHAIN, data=[0, times, offs])
        self._run_chain(chain)          # fyrsta sprengingin strax (sést í hit stop)

    # ── Uppfærsla ─────────────────────────────────
    def update(self, dt):
        ms = dt * 1000.0
        if self.active:
            keep = []
            chains = []
            for e in self.active:
                e.age += ms
                if e.age >= e.delay + e.life:
                    self._free.append(e)
                else:
                    keep.append(e)
                    if e.layer == CHAIN:
                        chains.append(e)
            self.active = keep
            for e in chains:
                self._run_chain(e)
        self._track_player()
        self._track_projectiles()
        self._track_creatures(dt)                                       # ── V46 ──

    def _run_chain(self, e):
        i, times, offs = e.data
        while i < len(times) and e.age >= times[i]:
            ox, oy = offs[i]
            p = (e.x + ox, e.y + oy)
            big = i == 0 or i == len(times) - 1
            r = 14 if not big else 26
            self.spawn("ring", p, BOSS_BURST_MS, size=r, color=ORANGE if i % 2 else GOLD,
                       data=(8 if big else 2, 3 if big else 2))
            self._sparks(p, 7 if not big else 12, 0, 360, r, (PALE_GOLD, GOLD, ORANGE),
                         BOSS_BURST_MS)
            self.spawn("star", p, HIT_STAR_MS * 2, size=5 if not big else 8, color=PALE_GOLD)
            self._dust(p, 3, DEATH_SMOKE_MS, spread=(5, 4), radius=(2, 4), rise=10,
                       kind="smoke", colors=(SMOKE, SMOKE_HI))
            i += 1
        e.data[0] = i

    def _track_player(self):
        player = self._player()
        if player is None:
            return
        pos = player.pos
        last = self._last_ppos
        self._last_ppos = (pos.x, pos.y)
        state = getattr(player, "state", None)
        if state == "dash":
            self._was_dash = True
            if last is not None and (last[0] != pos.x or last[1] != pos.y):
                d = getattr(player, "dash_dir", None)
                bx, by = (d.x * DASH_STREAK_GAP, d.y * DASH_STREAK_GAP) if d is not None else (0, 0)
                segs = [(last[0] - bx, last[1] + dy - by, pos.x - bx, pos.y + dy - by)
                        for dy in DASH_STREAK_ROWS]
                self.spawn("streak", (pos.x, pos.y), DASH_STREAK_MS, color=CREAM,
                           size=DASH_STREAK_LEVEL, data=segs)
            return
        if self._was_dash:
            self._was_dash = False
            e = self._dust((pos.x, pos.y + FEET_DY - 1), DASH_DUST_END, DASH_DUST_MS * 0.8,
                           spread=(5, 0), radius=(1, 3), rise=2)
            e.size = 1.0                # P24b: lágt ryk þar sem hún stoppar (ekki krossar)
        if last is None or state != "move" or not getattr(player, "moving", False):
            return
        self._walk_px += math.hypot(pos.x - last[0], pos.y - last[1])
        if self._walk_px >= WALK_DUST_EVERY_PX:
            self._walk_px -= WALK_DUST_EVERY_PX
            if self._walk_px > WALK_DUST_EVERY_PX:
                self._walk_px = 0.0
            # P24b: tveir litlir, flatir hnoðrar (sést en lágstemmt)
            mvx = pos.x - last[0]
            back = -6.0 if mvx > 0 else (6.0 if mvx < 0 else 0.0)
            e = self._dust((pos.x, pos.y + FEET_DY), WALK_DUST_PUFFS, WALK_DUST_MS,
                           spread=(2, 0), radius=(1, 2), rise=2, drift=(back, 0))
            e.size = 1.0

    def _track_projectiles(self):
        pool = getattr(self.run, "projectiles", None)
        for p in getattr(pool, "active", ()) or ():
            if not p.alive or p.owner != "player":
                continue
            a, b = p.prev_pos, p.pos
            if a == b:
                continue
            self.spawn("trail", (b.x, b.y), TRAIL_MS, color=_proj_color(p), size=0.8,
                       data=[(a.x, a.y, b.x, b.y)])

    # ── V46 · kveikjur nýju agnanna ──────────────
    def _emit(self, preset, pos, **kw):
        ps = getattr(self.run, "particles", None)
        if ps is None:
            return
        ps.emit(preset, pos, **kw)

    def _silver_target(self):
        """Heimsstaða silfurtáknsins í HUD (layout.HUD["silver"]) núna."""
        cam = getattr(self.run, "camera", None)
        ox, oy = cam.offset() if cam is not None else (0, 0)
        rect = pygame.Rect(layout.HUD["silver"]["rect"])
        scale = config.SCALE
        return (ox + rect.centerx / scale, oy + rect.centery / scale)

    def _on_hp_v46(self, hp=None, **_):
        old, self._hp = self._hp, hp
        if hp is None or old is None or hp <= old:
            return
        player = self._player()
        if player is not None:
            self._emit("heal", (player.pos.x, player.pos.y - 4))

    def _on_oil_low_v46(self, **_):
        player = self._player()
        if player is None:
            return
        off = player.lamp_offset() if hasattr(player, "lamp_offset") else None
        if off is not None:
            p = (player.pos.x + off[0], player.pos.y + off[1])
        else:
            p = (player.pos.x + LAMP_EMBER_OFFSET[0] * getattr(player, "facing", 1),
                 player.pos.y + LAMP_EMBER_OFFSET[1])
        self._emit("ember", p, count=OIL_LOW_EMBERS)

    def _last_kill(self, room):
        """Síðasta dráp herbergis: rykgusa við hverjar dyr (eftir biome)."""
        biome = self._biome()
        preset = DOOR_GUST_PRESET.get(biome, DOOR_GUST_PRESET[1])
        color = self._floor_color() if preset == "dust_step" else None
        for group in room.doors:
            if not group:
                continue
            x = sum((tx + 0.5) * TILE for tx, _ in group) / len(group)
            y = sum((ty + 0.5) * TILE for _, ty in group) / len(group)
            self._emit(preset, (x, y), color=color, count=DOOR_GUST_COUNT)

    def _floor_color(self):
        ctx = getattr(self.run, "ctx", None)
        biome = getattr(ctx, "biome", None)
        col = getattr(biome, "floor", None)
        return _rgb(col) if col is not None else None

    def _creatures(self):
        out = [e for e in getattr(self.run, "enemies", ()) or ()]
        boss = getattr(self.run, "boss", None)
        if boss is not None:
            out.append(boss)
        return out

    def _track_creatures(self, dt):
        """Þung skref (dust_step á skrefi) og ecto (6/s) eftir eigindum veranna."""
        if getattr(self.run, "particles", None) is None:
            self._steps, self._ecto = {}, {}
            return
        steps, ecto = {}, {}
        rate = None
        color = None
        for e in self._creatures():
            if not getattr(e, "alive", False) or getattr(e, "dead", False):
                continue
            name = getattr(e, "sprite", None)
            style = anim.style_of(name)
            lit = getattr(e, "lit", True) is True
            moving = bool(getattr(e, "moving", False))
            if heavy_steps(name, getattr(e, "radius", 0)):
                stride = anim.STRIDE_PX.get(style, anim.STRIDE_PX[anim.WALK])
                idx = int(getattr(e, "anim_dist", 0.0) // stride)
                last = self._steps.get(e)
                steps[e] = idx
                if (moving and last is not None and idx != last and lit
                        and self.visible(e.pos.x, e.pos.y)):
                    if color is None:
                        color = self._floor_color()
                    self._emit("dust_step", (e.pos.x, e.pos.y + e.radius), color=color)
            elif style == anim.HOVER:
                if not (moving and lit and self.visible(e.pos.x, e.pos.y)):
                    continue                    # aldrei óupplýst; safnast ekki upp
                if rate is None:
                    from ..render.particles import rate_of
                    rate = rate_of("ecto")
                acc = self._ecto.get(e, 0.0) + rate * dt
                n = int(acc + 1e-9)
                ecto[e] = acc - n
                if n > 0:
                    self._emit("ecto", (e.pos.x, e.pos.y), count=n,
                               area=(e.pos.x - 3, e.pos.y - 4, 6, 8))
        self._steps, self._ecto = steps, ecto

    # ── Teikning ──────────────────────────────────
    def draw_over(self, surf, cam, alpha):
        if self.active:
            self._draw_layer(surf, cam, alpha, OVER)
            self._draw_edges(surf, cam)

    def _draw_edges(self, surf, cam):
        """Dökk brún á heimslaginu undir neistum og höggstjörnu sem eru merkt `edge`
        (meðan þau eru í fullri birtu): emissive-liturinn leggst ofan á dökkan grunn og
        sker sig því frá hvítu höggblikki verunnar."""
        ox, oy = cam
        vis = self.visible
        dark = HIT_EDGE_COLOR
        line = pygame.draw.line
        for e in self.active:
            if not e.edge or e.age < e.delay or not vis(e.x, e.y):
                continue
            f = min(1.0, (e.age - e.delay) / e.life) if e.life > 0 else 1.0
            if f >= 0.45:
                continue
            x, y = e.x - ox, e.y - oy
            if e.kind == "sparks":
                ease = _ease_out(f)
                grav = e.size * f * f
                for dx, dy, dist, _col, ln in e.data:
                    d = SPARK_START_PX + dist * ease
                    hx, hy = x + dx * d, y + dy * d + grav
                    tail = max(1.0, ln * (1.0 - f))
                    line(surf, dark, (round(hx), round(hy)),
                         (round(hx - dx * tail), round(hy - dy * tail)), 3)
            elif e.kind == "star":
                s = int(e.size)
                cx, cy = round(x), round(y)
                fill_clipped(surf, dark, (cx - s - 1, cy - 1, 2 * s + 3, 3))
                fill_clipped(surf, dark, (cx - 1, cy - s - 1, 3, 2 * s + 3))

    def draw_emissive(self, surf, cam, alpha):
        if self.active:
            self._draw_layer(surf, cam, alpha, EMISSIVE)

    def _draw_layer(self, surf, cam, alpha, layer):
        ox, oy = cam
        vis = self.visible
        draw = self._draw
        for e in self.active:
            if e.layer != layer or e.age < e.delay:
                continue
            if e.kind != "swing" and not vis(e.x, e.y):
                continue
            f = min(1.0, (e.age - e.delay) / e.life) if e.life > 0 else 1.0
            draw[e.kind](surf, e, e.x - ox, e.y - oy, f, cam, alpha)

    # Emissive
    def _d_sparks(self, surf, e, x, y, f, cam, alpha):
        ease = _ease_out(f)
        lvl = _level(f)
        grav = e.size * f * f
        line = pygame.draw.line
        first = PALE_GOLD if e.edge else WHITE
        for dx, dy, dist, col, ln in e.data:
            d = SPARK_START_PX + dist * ease
            hx, hy = x + dx * d, y + dy * d + grav
            c = _scale(first if f < 0.2 else col, lvl)
            tail = max(1.0, ln * (1.0 - f))
            line(surf, c, (round(hx), round(hy)), (round(hx - dx * tail), round(hy - dy * tail)))

    def _d_ring(self, surf, e, x, y, f, cam, alpha):
        r0, w = e.data
        r = int(r0 + (e.size - r0) * _ease_out(f))
        width = max(1, int(round(w * (1.0 - f * 0.6))))
        if r < 1:
            return
        pygame.draw.circle(surf, _scale(e.color, _level(f)), (round(x), round(y)), r,
                           min(width, r))

    def _d_star(self, surf, e, x, y, f, cam, alpha):
        s = int(e.size)
        cx, cy = round(x), round(y)
        c = e.color
        dim = _scale(c, 0.55)
        fill = surf.fill
        fill(c, (cx - s, cy, 2 * s + 1, 1))
        fill(c, (cx, cy - s, 1, 2 * s + 1))
        d = max(1, s * 2 // 3)
        for i in range(1, d + 1):
            for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                surf.set_at((cx + sx * i, cy + sy * i), dim)
        fill(PALE_GOLD if e.edge else WHITE, (cx - 1, cy - 1, 3, 3))

    def _d_rays(self, surf, e, x, y, f, cam, alpha):
        n = int(e.data)
        length = e.size * (0.6 + 0.4 * _ease_out(f))
        inner = e.size * 0.7 * f
        c = _scale(e.color, _level(f))
        for i in range(n):
            a = math.radians(e.angle + 360.0 * i / n)
            ca, sa = math.cos(a), math.sin(a)
            pygame.draw.line(surf, c, (round(x + ca * (2 + inner)), round(y + sa * (2 + inner))),
                             (round(x + ca * length), round(y + sa * length)))

    def _d_swing(self, surf, e, x, y, f, cam, alpha):
        player = self._player()
        if player is None:
            return
        center = player.render_pos(alpha) if alpha is not None else player.pos
        cx, cy = center.x - cam[0], center.y - cam[1]
        if not self.visible(center.x, center.y):
            return
        arc = e.data
        start = e.angle - arc / 2
        head = min(1.0, f / SWING_SWEEP)
        fade = 1.0 if f < SWING_SWEEP else max(0.0, 1.0 - (f - SWING_SWEEP) / (1 - SWING_SWEEP))
        r = e.size + 1
        prev = head
        for length, width, lvl in SWING_TAIL:
            t0 = max(0.0, head - length)
            if prev <= t0:
                break
            k = lvl * (0.35 + 0.65 * fade)
            if fade < 1.0:
                width = max(1, width - 1)
            self._arc_band(surf, cx, cy, r, width, start + arc * t0, start + arc * prev,
                           _scale(e.color, k))
            prev = t0

    @staticmethod
    def _arc_band(surf, cx, cy, r, width, a0, a1, color):
        if a1 - a0 <= 0.5:
            return
        n = max(2, int((a1 - a0) / 6) + 2)
        outer, inner = [], []
        for i in range(n):
            a = math.radians(a0 + (a1 - a0) * i / (n - 1))
            ca, sa = math.cos(a), math.sin(a)
            outer.append((round(cx + ca * r), round(cy + sa * r)))
            inner.append((round(cx + ca * (r - width)), round(cy + sa * (r - width))))
        pygame.draw.polygon(surf, color, outer + inner[::-1])

    def _d_trail(self, surf, e, x, y, f, cam, alpha):
        ox, oy = cam
        c = _scale(e.color, e.size * _level(f))
        for x0, y0, x1, y1 in e.data:
            pygame.draw.line(surf, c, (round(x0 - ox), round(y0 - oy)),
                             (round(x1 - ox), round(y1 - oy)))

    def _d_glint(self, surf, e, x, y, f, cam, alpha):
        cx, cy = round(x), round(y - 4 * f)
        s = 2 if f < 0.25 else (3 if f < 0.6 else 1)
        c = _scale(e.color, _level(f))
        frame = int(e.age // 50) % 2
        if frame == 0:
            fill_clipped(surf, c, (cx - s, cy, 2 * s + 1, 1))
            fill_clipped(surf, c, (cx, cy - s, 1, 2 * s + 1))
        else:
            for i in range(-s + 1, s):
                surf.set_at((cx + i, cy + i), c)
                surf.set_at((cx + i, cy - i), c)
        surf.set_at((cx, cy), WHITE)

    def _d_rise(self, surf, e, x, y, f, cam, alpha):
        c = _scale(e.color, _level(f))
        for dx, h, ph in e.data:
            px = x + dx + math.sin(ph + f * 6.0)
            py = y - h * _ease_out(f)
            surf.set_at((round(px), round(py)), c)

    def _d_flame(self, surf, e, x, y, f, cam, alpha):
        h = int(e.size * math.sin(math.pi * min(1.0, f * 1.3)))
        if h < 1:
            return
        cx, base = round(x), round(y)
        lvl = _level(f)
        fill_clipped(surf, _scale(ORANGE, lvl), (cx - 1, base - h, 3, h))
        hi = max(1, int(h * 0.75))
        fill_clipped(surf, _scale(GOLD, lvl), (cx, base - hi, 1, hi))
        surf.set_at((cx, base - h - 1), _scale(PALE_GOLD, lvl))
        surf.set_at((cx, base - h - 3), _scale(GOLD, lvl * 0.7))

    def _d_beam(self, surf, e, x, y, f, cam, alpha):
        """Ljósgeisli kistunnar (P24b): keila sem mjókkar upp og dofnar upp á við og
        með tímanum; strjálli (dithered) ofarlega, bjartur kjarni neðst."""
        h = int(e.size * _ease_out(min(1.0, f * 2.0)))
        if h < 2:
            return
        cx, base = round(x), round(y)
        lvl = _level(f)
        w0 = BEAM_W - int(4 * f)                 # keilan þrengist þegar hún dofnar
        fill = surf.fill
        for i in range(h):
            u = i / h                            # 0 neðst … 1 efst
            half = max(0, int(round((w0 / 2.0) * (1.0 - u) ** 1.3)))
            k = (0.6 * (1.0 - u) ** 1.4 + 0.05) * lvl
            yy = base - 1 - i
            if u > 0.55 and (i + int(e.age // 60)) % 2:
                continue                         # dither efst
            if half > 0:
                fill(_scale(e.color, k), (cx - half, yy, 2 * half + 1, 1))
            fill(_scale(WHITE, min(1.0, k + 0.25)), (cx, yy, 1, 1))      # kjarni
        fill(_scale(WHITE, 0.6 * lvl), (cx - 2, base - 2, 5, 2))

    def _d_converge(self, surf, e, x, y, f, cam, alpha):
        player = self._player()
        if player is not None:
            tp = player.render_pos(alpha) if alpha is not None else player.pos
            tx, ty = tp.x - cam[0], tp.y - 4 - cam[1]
        else:
            tx, ty = x, y
        for ang, r, lag in e.data:
            g = max(0.0, min(1.0, (f - lag) / (1.0 - lag)))
            k = g * g
            sx, sy = x + math.cos(ang) * r, y + math.sin(ang) * r
            px, py = sx + (tx - sx) * k, sy + (ty - sy) * k
            dx, dy = tx - px, ty - py
            dl = math.hypot(dx, dy) or 1.0
            c = e.color if g < 0.85 else WHITE
            pygame.draw.line(surf, c, (round(px), round(py)),
                             (round(px - dx / dl * 2), round(py - dy / dl * 2)))

    # Heimslag (lýst)
    def _puff(self, r, color, hi, dither, flat=False):
        key = (r, color, hi, dither, flat)
        img = self._puffs.get(key)
        if img is None:
            size = 2 * r + 1
            img = pygame.Surface((size, size), pygame.SRCALPHA)
            lim = r * r + r * 0.8
            core = (r - 1) * (r - 1) + (r - 1) * 0.8
            for py in range(-r, r + 1):
                for px in range(-r, r + 1):
                    d2 = px * px + py * py
                    if flat:                    # flatur hnoðri: lágur sporbaugur (ryk við gólf)
                        if py > 0:
                            continue
                        e2 = px * px + (1.35 * py) * (1.35 * py)
                        if e2 > lim:
                            continue
                        if e2 > (r - 0.6) * (r - 0.6) and (px + py) % 2:
                            continue
                        if dither == 1 and (px + py) % 2:
                            continue
                        if dither == 2 and (px % 2 or py % 2):
                            continue
                        img.set_at((px + r, py + r), hi if py <= -r * 0.35 else color)
                        continue
                    if d2 > lim:
                        continue
                    if r > 1 and d2 > core and (px + py) % 2:   # mjúkur, dithered jaðar
                        continue
                    if dither == 1 and (px + py) % 2:
                        continue
                    if dither == 2 and (px % 2 or py % 2):
                        continue
                    c = hi if (px + py) < -r * 0.5 else color
                    img.set_at((px + r, py + r), c)
            self._puffs[key] = img
        return img

    def _d_puffs(self, surf, e, x, y, f, cam, alpha):
        color, hi = e.color
        dither = _dither_step(f)
        ease = _ease_out(f)
        flat = e.size == 1.0
        airy = e.size == 2.0                    # ryksúla: efri hnoðrar þynnri frá byrjun
        for dx, dy, r0, r1, rise, vx, vy in e.data:
            r = int(r0 + (r1 - r0) * ease)
            if r < 1:
                r = 1
            if f > 0.85 and not flat:
                r = max(1, r - 1)
            d = min(2, dither + 1) if airy and dy < -4 else dither
            img = self._puff(r, color, hi, d, flat)
            px = x + dx + vx * ease
            py = y + dy + vy * ease - rise * ease
            surf.blit(img, (round(px) - r, round(py) - r))

    def _d_shards(self, surf, e, x, y, f, cam, alpha):
        t = e.age - e.delay
        t = t / 1000.0
        ground = e.size
        dither = _dither_step(f)
        for i, (vx, vy, col, sz, _bounce) in enumerate(e.data):
            if dither == 1 and i % 2:
                continue
            if dither == 2 and i % 3:
                continue
            px = x + vx * t
            py = y + vy * t + 0.5 * GRAVITY * t * t
            if py > y + ground:
                # lent: kyrrt á gólfinu (rennur örlítið)
                tl = _land_time(vy, ground)
                px = x + vx * (tl + min(t - tl, 0.08) * 0.5)
                py = y + ground
            rx, ry = round(px), round(py)
            if sz >= 3:
                # stórt brot: dökk brún, litur og ljós punktur efst til vinstri
                hgt = sz - 1
                fill_clipped(surf, HIT_EDGE_COLOR, (rx - 1, ry - 1, sz + 2, hgt + 2))
                fill_clipped(surf, col, (rx, ry, sz, hgt))
                surf.fill(_mix(col, WHITE, 0.45), (rx, ry, 1, 1))
                fill_clipped(surf, _scale(col, 0.6), (rx + 1, ry + hgt - 1, sz - 1, 1))
            else:
                fill_clipped(surf, col, (rx, ry, sz, 1 if sz == 1 else max(1, sz - 1)))

    def _d_wisps(self, surf, e, x, y, f, cam, alpha):
        dither = _dither_step(f)
        # Slæða: borði sem stígur og bylgjast; breiðari neðst, mjókkar upp í odd.
        ease = _ease_out(f)
        data = e.data
        if isinstance(data, tuple):
            name, foot_y, data = data
            # Vofan: skuggamynd verunnar stígur upp og leysist upp í 4 þrepum.
            step = min(DEATH_GHOST_STEPS - 1, int(f * DEATH_GHOST_STEPS * 1.15))
            if f < 0.92:
                img = self._ghost(name, step)
                gw, gh = img.get_size()
                rise = e.size * ease
                sway = round(math.sin(f * 7.0) * 1.2)
                gy = foot_y - (e.y - y) + 6 - gh - rise
                surf.blit(img, (round(x - gw / 2) + sway, round(gy)))
        for i, (dx, dy, rise, ph, ln, col) in enumerate(data):
            if dither == 2 and i % 2:
                continue
            base_y = y + dy - rise * ease
            length = max(2, int(ln * (1.0 - 0.4 * f)))
            dim = _mix(col, SMOKE, 0.45)
            for j in range(length):
                if dither >= 1 and (j + i) % 2:
                    continue
                up = length - j                      # 0 neðst ... length efst
                sway = round(math.sin(ph + f * 5.0 + j * 0.5) * (0.4 + 1.2 * up / length))
                px, py = round(x + dx + sway), round(base_y + j)
                c = dim if j == 0 else col
                surf.set_at((px, py), c)
                if dither == 0 and 0 < j < length - 1:
                    surf.set_at((px + 1, py), dim)

    def _d_lid(self, surf, e, x, y, f, cam, alpha):
        """Lokið skýst upp og til hliðar, snýst (breidd), lendir á gólfinu við kistuna
        og dofnar þar á LID_FADE_MS (dither); situr aldrei blikkandi."""
        ms = e.age - e.delay
        side = e.data if e.data in (1, -1) else 1
        landed = ms >= LID_LAND_MS
        t = min(ms, LID_LAND_MS) / 1000.0
        dy = LID_VY * t + 0.5 * LID_GRAVITY * t * t
        dx = side * LID_VX * t
        if landed:
            dy = LID_GROUND
            fade = (ms - LID_LAND_MS) / LID_FADE_MS
            if fade >= 1.0:
                return
            w = 10
        else:
            fade = 0.0
            w = max(2, int(round(10 * abs(math.cos(ms / LID_LAND_MS * math.pi * 1.5)))))
        lx, ly = round(x + dx - w / 2), round(y - 4 + dy)
        if fade <= 0.0:
            fill_clipped(surf, WOOD_DARK, (lx - 1, ly - 1, w + 2, 5))
            fill_clipped(surf, WOOD, (lx, ly, w, 3))
            fill_clipped(surf, GOLD, (lx, ly + 1, w, 1))
            return
        # dofnar: köflótt, svo strjált
        sparse = fade >= 0.5
        for i in range(-1, w + 1):
            for j in range(-1, 4):
                if sparse and (i % 3 or j % 2):
                    continue
                if not sparse and (i + j) % 2:
                    continue
                c = WOOD_DARK if (i < 0 or i >= w or j < 0 or j > 2) else (
                    GOLD if j == 1 else WOOD)
                surf.set_at((lx + i, ly + j), c)


def heavy_steps(name, radius=0):
    """── V46 ── Stígur veran þungt (dust_step á skrefi)? Hreyfistíll HEAVY, eða radíus ≥
    HEAVY_RADIUS og hvorki svif né skrið."""
    style = anim.style_of(name)
    if style == anim.HEAVY:
        return True
    return style not in STEP_STYLES_LIGHT and float(radius or 0) >= HEAVY_RADIUS


def bones_of(enemy_id):
    """── V46 ── Brotna bein úr verunni við dauða (bone_chip)? Andi (audio/voices.py), eða
    þurs sem stígur þungt (Haugbúi)."""
    if enemy_id is None:
        return False
    cls = voices.voice_class(enemy_id)
    if cls == voices.ANDI:
        return True
    return cls == voices.THURS and anim.style_of(enemy_id) == anim.HEAVY


def _land_time(vy, ground):
    """Tíminn (s) þegar y + vy t + ½ g t² = ground (seinni rótin)."""
    a = 0.5 * GRAVITY
    disc = vy * vy + 4 * a * ground
    return (-vy + math.sqrt(max(0.0, disc))) / (2 * a)


def _ease_inv(t):
    """Hvenær (hlutfall) ease-out bylgjan nær t (0..1)."""
    t = max(0.0, min(1.0, t))
    return 1.0 - math.sqrt(1.0 - t)


def _proj_color(p):
    col = getattr(p, "color", None)
    if col is not None:
        return _rgb(col)
    return CREAM


ADDON = VfxAddon
