"""Galdrastafir (áfangi 2 · P20): blaðið í heiminum, áhrifin, teikning og HUD-tákn.

Gögn og hrein rökfræði eru í `world/staves.py`; valskjárinn í `states/stave_choice.py`.

Blaðið (`StavePage`, Prop en ekki Chest/RuneStone/Npc/Stairs): þegar Elite hæðarinnar
deyr (`enemy_killed` með elite=True og id Elite hæðarinnar) liggur Rauðskinnublað á
næsta lausa gólfreit; sama gildir um verurnar í STAVES["page_enemies"] (Haugbúi).
`StavesAddon.drop_page(pos)` gerir það sama fyrir aðra pakka (Þorgeirsboli, P22).
E opnar valskjáinn; val gefur stafinn (einu sinni) og blaðið hverfur, Esc skilur
það eftir. Blað hverfur líka ef ekkert er eftir til að bjóða.

Áhrifin:
  Kaupaloki, Veiðistafur, Ginfaxi   modify_stat (STAVES[id]["stat"], mul / add)
  Rosahringur minni   fyrsta player_hit í hverjum bardaga (doors_locked → room_cleared,
                      boss_started → boss_defeated) er endurgoldið: lífin koma aftur í
                      sama skrefi (þegar atburðurinn er afhentur) og hringur brotnar.
                      Líka banahögg: vafningur um player.revive_hook (hringurinn á undan
                      rúninni Manni) lífgar hana með lífið fyrir höggið; ekkert
                      player_died. Vafningurinn er tekinn af í on_exit.
  Þjófastafur         oil_stolen → sama magn aftur í lampann; þjófurinn glóir í glow_ms.
  Draumstafur         strax þegar hann fæst og í byrjun hverrar hæðar: Boss-salurinn og
                      stysta leið að honum merkt séð (room.state "unseen" → "active").

Stafir lifa aðeins í runinu (eitt tilvik viðbótarinnar per RunState): þeir hverfa við
dauða, sigur og nýtt run, haldast milli hæða og eru aldrei vistaðir. Allt slembi kemur
úr eigin slembiröð (world.staves.stave_rng), aldrei run.rng.

Teikning: táknin eru línur og hringir úr STAVE_GLYPHS (8 × 8 net); myndir þeirra og
bjarmi eru í cache. HUD-táknin (draw_screen) eru í röð vinstra megin fyrir neðan
silfurteljarann og skarast ekki við neinn ramma í layout.HUD.
"""

import math

import pygame
from pygame.math import Vector2

from .. import config
from ..config import COLORS, ELITE, TILE, VIEW
from ..entities.entity import Entity
from ..entities.props import Prop
from ..ui.widgets import mix
from ..world import staves as st
from . import Addon
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

# ── Útlit (ekki spilunartölur) ────────────────────
PAGE_RADIUS = 6
PAGE_SIZE = (13, 11)                # grid blaðsins (gs_page_0/1)
PAGE_FLUTTER_S = 3.4                # blaðið bærist öðru hverju
PAGE_FLUTTER_ON = 0.35              # (hluti tímabilsins sem annar ramminn sést)
PAGE_GLOW_COLOR = (150, 52, 22)     # daufur rauðgylltur bjarmi (emissive, ADD)
PAGE_GLOW_RADIUS = 14
PAGE_GLOW_MIN, PAGE_GLOW_MAX = 0.18, 0.42
PAGE_GLOW_PULSE_S = 2.2
PAGE_LIGHT_COLOR = (70, 34, 16)
LIGHT_KIND = "stave"                # telur ekki í is_lit (ekki í LIT_KINDS)
GLOW_LEVELS = 8
MOTES = 4                           # gylltir deplar sem stíga frá blaðinu
MOTE_RISE = 12
MOTE_S = 2.6
MOTE_COLOR = (230, 150, 60)

MARK_OFFSET_Y = 16                  # merki Þjófastafs: px fyrir ofan miðju þjófsins
MARK_LEVELS = 4
MARK_BLINK_LAST_MS = 600            # blikkar síðustu 600 ms
MARK_GLOW_COLOR = (140, 60, 20)
MARK_GLOW_RADIUS = 9

RING_MS = 720                       # Rosahringur brotnar á 720 ms
RING_R0 = 12                        # radíus hringsins (heims-px)
RING_SPREAD = 20                    # brotin fljúga svona langt út
RING_SHARDS = 12
RING_SHARD_DEG = 18
RING_COLOR = (255, 214, 120)
RING_CORE = (255, 250, 230)
RING_FLASH = 0.14                   # heill hringur fyrstu 14 % tímans
RING_SPARKS = ("#FFE7A0", "#FFD166")    # neistar þegar hringurinn brotnar (forskriftin crit)
RING_LIFT = 6                       # miðja hringsins: örlítið ofan við fætur Sunnu

# HUD-táknin (1280 × 720): röð vinstra megin fyrir neðan silfurteljarann.
HUD_ICON_SIZE = 22
HUD_ICON_GAP = 6
HUD_ICON_POS = (32, 140)            # silfurramminn (20, 84, 48, 48) endar í y = 132
HUD_ICON_BG = COLORS["panel"]
HUD_ICON_FRAME = mix(COLORS["line"], COLORS["focus"], 0.55)
HUD_ICON_INK = COLORS["focus"]
HUD_GLYPH_PAD = 2
HUD_GLYPH_W = 5                     # strik í 4× upplausn (HUD_GLYPH_SS), smækkað
HUD_GLYPH_SS = 4
HUD_POP_MS = 360                    # nýr stafur sprettur inn ...
HUD_POP_STEPS = 8
HUD_POP_FROM = 0.35                 # ... úr þessari stærð, yfir 1 (fjöður) og í 1
HUD_POP_OVER = 0.22
HUD_GLOW_MS = 1600                  # ... og bjarminn dofnar á þessum tíma
HUD_GLOW_SPREAD = 6
HUD_GLOW_LEVELS = 8

# ── Teikning táknanna ─────────────────────────────
GLYPH_CACHE_MAX = 96
CORE_WHITE = (255, 255, 255)
_IMAGE_CACHE = {}
_GLOW_CACHE = {}


def _hash01(*values):
    h = 2166136261
    for v in values:
        h = ((h ^ (int(v) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return (h % 100003) / 100003.0


def glyph_parts(stave_id, rect, unit=None):
    """(línur, hringir) táknsins í skjáhnitum: línur [((x1, y1), (x2, y2))] og hringir
    [((cx, cy), r)]. Einingin er min(rect.w, rect.h) / STAVE_GLYPH_GRID (eða unit)."""
    rect = pygame.Rect(rect)
    n = st.STAVE_GLYPH_GRID
    if unit is None:
        unit = min(rect.w, rect.h) / n
    ox = rect.x + (rect.w - n * unit) / 2
    oy = rect.y + (rect.h - n * unit) / 2
    lines, rings = [], []
    for item in st.STAVE_GLYPHS[stave_id]:
        if len(item) == 4:
            x1, y1, x2, y2 = item
            lines.append(((ox + x1 * unit, oy + y1 * unit), (ox + x2 * unit, oy + y2 * unit)))
        else:
            cx, cy, r = item
            rings.append(((ox + cx * unit, oy + cy * unit), r * unit))
    return lines, rings


def _stroke(surf, color, lines, rings, width):
    r = max(1, width // 2)
    for a, b in lines:
        pygame.draw.line(surf, color, a, b, width)
    if width >= 3:
        for a, b in lines:
            for p in (a, b):
                pygame.draw.circle(surf, color, (round(p[0]), round(p[1])), r)
    for (cx, cy), rad in rings:
        rad_px = max(1, int(round(rad)))
        w = min(width, rad_px)
        pygame.draw.circle(surf, color, (round(cx), round(cy)), rad_px + width // 2, w)


def draw_stave_glyph(surf, stave_id, rect, color, width=2, unit=None, core=0.0, core_width=1):
    """Teiknar galdrastafinn í rect (klippt við rect). core > 0: ljósari kjarni."""
    rect = pygame.Rect(rect)
    color = pygame.Color(color)
    lines, rings = glyph_parts(stave_id, rect, unit)
    old = surf.get_clip()
    surf.set_clip(rect.clip(old))
    try:
        _stroke(surf, color, lines, rings, width)
        if core > 0 and 0 < core_width < width:
            _stroke(surf, color.lerp(CORE_WHITE, min(1.0, core)), lines, rings, core_width)
    finally:
        surf.set_clip(old)


def _cache_put(cache, key, img):
    if len(cache) >= GLYPH_CACHE_MAX:
        cache.clear()
    cache[key] = img
    return img


def stave_glyph_image(stave_id, size, color, width=2, core=0.0, core_width=1, ss=1):
    """Táknið á gegnsærri mynd af stærð size (cache). ss > 1: teiknað í ss-faldri
    upplausn (strik `width` þar) og smækkað mjúklega, svo lítil tákn haldist læsileg."""
    key = (stave_id, tuple(size), tuple(pygame.Color(color)), width, core, core_width, ss)
    img = _IMAGE_CACHE.get(key)
    if img is None:
        big = (size[0] * ss, size[1] * ss)
        c = pygame.Color(color)
        img = pygame.Surface(big, pygame.SRCALPHA)
        img.fill((c.r, c.g, c.b, 0))
        draw_stave_glyph(img, stave_id, img.get_rect(), color, width, None, core, core_width)
        if ss > 1:
            img = pygame.transform.smoothscale(img, tuple(size))
        _cache_put(_IMAGE_CACHE, key, img)
    return img


def glow_pad(spread):
    return spread * 2


def stave_glyph_glow(stave_id, size, color, width=2, spread=8, strength=2):
    """Mjúkur bjarmi táknsins (cache); myndin er size + 2 × glow_pad(spread) á hvorn veg."""
    key = (stave_id, tuple(size), tuple(pygame.Color(color)), width, spread, strength)
    img = _GLOW_CACHE.get(key)
    if img is not None:
        return img
    pad = glow_pad(spread)
    w, h = size
    out = (w + 2 * pad, h + 2 * pad)
    c = pygame.Color(color)
    base = pygame.Surface(out, pygame.SRCALPHA)
    base.fill((c.r, c.g, c.b, 0))
    lines, rings = glyph_parts(stave_id, pygame.Rect(pad, pad, w, h))
    _stroke(base, c, lines, rings, width + 4)
    img = pygame.Surface(out, pygame.SRCALPHA)
    img.fill((c.r, c.g, c.b, 0))
    for k in (max(2, spread // 2), max(3, spread)):
        small = pygame.transform.smoothscale(base, (max(1, out[0] // k), max(1, out[1] // k)))
        blur = pygame.transform.smoothscale(small, out)
        for _ in range(strength):
            img.blit(blur, (0, 0))
    return _cache_put(_GLOW_CACHE, key, img)


# ── Blaðið í heiminum ─────────────────────────────
class StavePage(Prop):
    """Rauðskinnublað á gólfinu. prompt_key aðeins meðan eitthvað er í boði."""

    def __init__(self, pos, addon, serial):
        super().__init__(pos, radius=PAGE_RADIUS)
        self.addon = addon
        self.serial = int(serial)

    @property
    def prompt_key(self):
        if not self.alive or not self.addon.page_offer(self):
            return None
        return st.STAVE_PROMPT_KEY

    def interact(self, player):
        if self.alive:
            self.addon.open_page(self)

    def frame(self, t):
        u = ((t + _hash01(self.serial, 5) * PAGE_FLUTTER_S) % PAGE_FLUTTER_S) / PAGE_FLUTTER_S
        return 1 if u < PAGE_FLUTTER_ON and int(u * 20) % 2 == 0 else 0

    def topleft(self, cam, alpha):
        sx, sy = self.screen_pos(cam, alpha)
        return sx - PAGE_SIZE[0] // 2 - 1, sy + PAGE_RADIUS - PAGE_SIZE[1] - 1

    def draw(self, surf, cam, alpha):
        if not self.alive or Entity.assets is None:
            return
        img = Entity.assets.sprite(f"gs_page_{self.frame(self.addon.t)}")
        surf.blit(img, self.topleft(cam, alpha))


# ── Viðbótin ──────────────────────────────────────
class StavesAddon(Addon):
    order = 72

    def __init__(self, run):
        super().__init__(run)
        self.t = 0.0
        self._owned = []                # stafir í þeirri röð sem þeir fengust
        self._taken_at = {}             # stave_id -> self.t þegar hann fékkst (HUD)
        self.pages = []
        self.counter = 0                # teljari blaða í runinu (slembiröð tilboða)
        self._elite_floor = None        # hæðin þar sem Elite hefur skilið eftir blað
        self._in_fight = False
        self._ring_left = 0             # högg sem Rosahringur endurgeldur enn í bardaganum
        self.ring_fx = None             # [Vector2, ms] hringurinn brotnar
        self.ring_count = 0             # hve oft hringurinn hefur endurgoldið högg
        self.marks = {}                 # id(enemy) -> [enemy, ms eftir]
        self.dreamed = []               # herbergi sem Draumstafur merkti á þessari hæð
        self.open_state = None
        # Rosahringur og banahögg: vafningur um player.revive_hook (rúnin Maður á eftir)
        self._hook_fn = self._ring_hook  # sama hlutur alltaf (borið saman með `is`)
        self._hook_player = None        # Sunna sem vafningurinn situr á
        self._inner_hook = None         # krókurinn sem var þar á undan (t.d. Maður)
        self._hp_seen = None            # líf Sunnu í lok síðasta skrefs (líf fyrir höggið)
        self._skip_at = None            # skref banahöggs sem hringurinn galt (player_hit þess
                                        # er í biðröð og er hunsað þegar það kemur)
        self._steps = 0                 # skref (update_always) frá upphafi
        self._glows = {}
        self._scratch = {}
        self._hud = {}

    # ── Opinbert viðmót ───────────────────────────
    @property
    def owned(self):
        return list(self._owned)

    def has(self, stave_id):
        return stave_id in self._owned

    def take(self, stave_id):
        """Gefur Sunnu stafinn (einu sinni). True ef hann bættist við."""
        if stave_id not in st.STAVE_IDS or stave_id in self._owned:
            return False
        self._owned.append(stave_id)
        self._taken_at[stave_id] = self.t
        run = self.run
        run._emit("stave_taken", stave_id=stave_id)     # ── V38 ── Sagnakverið (einu sinni á staf)
        if st.STAVES[stave_id].get("stat"):
            run._apply_rune_stats()     # lampinn og HUD fá nýju töluna
        if stave_id == "rosahringur":
            if self._in_fight:
                self._ring_left = int(st.STAVES["rosahringur"]["per_fight"])
            self._note_hp()
            self._wrap_hook()
        if stave_id == "draumstafur":
            self.dream()                # leiðin sést strax á þessari hæð (og á hverri nýrri)
        self._prune_pages()
        return True

    # ── V21: hlið á galdrastöfum ──────────────────
    def _gate(self):
        from ..meta.unlocks import gate_of
        return gate_of(self.run)

    def allowed_staves(self):
        """Opnir stafir (None: allir; hlið af)."""
        gate = self._gate()
        return None if gate.open_all else gate.allowed("stave", st.STAVE_IDS)

    def drop_page(self, pos):
        """Rauðskinnublað á næsta lausa gólfreit við pos. None ef Sunna á alla stafina
        eða enginn reitur er laus. V21: ekkert opið (sem hún á ekki): ekkert blað."""
        run = self.run
        floor = run.floor
        if floor is None or not st.remaining(self._owned, self.allowed_staves()):
            return None
        tile = floor.tile_at(Vector2(pos))
        gap = int(st.STAVES["page_gap_tiles"])
        blocked = set()
        for prop in run.props:
            if not getattr(prop, "alive", True):
                continue
            px, py = floor.tile_at(prop.pos)
            if isinstance(prop, StavePage):
                blocked.add((px, py))
                continue
            for dy in range(-gap, gap + 1):
                for dx in range(-gap, gap + 1):
                    blocked.add((px + dx, py + dy))
        spot = st.free_tile_near(floor, tile, blocked)
        if spot is None:
            spot = st.free_tile_near(floor, tile)
        if spot is None:
            return None
        page = StavePage(((spot[0] + 0.5) * TILE, (spot[1] + 0.5) * TILE), self, self.counter)
        self.counter += 1
        self.pages.append(page)
        run.props.append(page)
        run.entities.append(page)
        return page

    def page_offer(self, page):
        """Tilboð blaðsins (sama á meðan eignin breytist ekki). V21: aðeins opnir stafir;
        fyrsta blað runsins býður nýopnuðu stafina fyrst."""
        run = self.run
        gate = self._gate()
        if gate.open_all:
            return st.offer(self._owned, run.ctx.seed, run.ctx.biome_index, page.serial)
        fresh = gate.fresh("stave") if page.serial == 0 else ()
        return st.offer(self._owned, run.ctx.seed, run.ctx.biome_index, page.serial,
                        allowed=gate.allowed("stave", st.STAVE_IDS), fresh=fresh)

    def open_page(self, page):
        run = self.run
        if page not in self.pages or not page.alive or not run.can_open_overlay():
            return None
        offer = self.page_offer(page)
        if not offer:
            return None
        from ..states.stave_choice import StaveChoiceState
        state = StaveChoiceState(run.game)
        run.game.stack.push(state, run=run, addon=self, page=page, offer=offer)
        return state

    def choose(self, page, stave_id):
        """Val á valskjánum: stafurinn fæst (einu sinni) og blaðið hverfur."""
        if page not in self.pages or not page.alive:
            return False
        if stave_id not in self.page_offer(page):
            return False
        if not self.take(stave_id):
            return False
        self._remove_page(page)
        self._announce(stave_id, page.pos)
        return True

    def _announce(self, stave_id, pos):
        run = self.run
        if run.hud is not None:
            run.hud.banner(st.banner_text(stave_id))
        audio = getattr(run.game, "audio", None) if run.game is not None else None
        if audio is not None:
            audio.play("rune")
        if run.particles is not None:
            target = run.player.pos if run.player is not None else None
            run.particles.emit("pickup", Vector2(pos) - Vector2(0, 4),
                               color=["#FFD166", "#D8413A"], target=target)

    def _remove_page(self, page):
        page.alive = False
        if page in self.pages:
            self.pages.remove(page)
        run = self.run
        if page in run.props:
            run.props.remove(page)
        if page in run.entities:
            run.entities.remove(page)

    def _prune_pages(self):
        if st.remaining(self._owned, self.allowed_staves()):
            return
        for page in list(self.pages):
            self._remove_page(page)

    # ── Krókar ────────────────────────────────────
    def on_enter(self):
        bus = self.run.bus
        if bus is None:
            return
        bus.subscribe("enemy_killed", self._on_enemy_killed, owner=self)
        bus.subscribe("player_hit", self._on_player_hit, owner=self)
        bus.subscribe("oil_stolen", self._on_oil_stolen, owner=self)
        bus.subscribe("doors_locked", self._on_fight_start, owner=self)
        bus.subscribe("boss_started", self._on_fight_start, owner=self)
        bus.subscribe("room_cleared", self._on_fight_end, owner=self)
        bus.subscribe("boss_defeated", self._on_fight_end, owner=self)

    def on_exit(self):
        bus = self.run.bus
        if bus is not None:
            bus.unsubscribe_owner(self)
        self._unwrap_hook()

    def on_floor(self):
        # run.props er ný listi á nýrri hæð: blöð fyrri hæðar eru horfin.
        for page in self.pages:
            page.alive = False
        self.pages = []
        self._in_fight = False
        self._ring_left = 0
        self.ring_fx = None
        self.marks = {}
        self.dreamed = []
        self._skip_at = None
        self._note_hp()
        self._wrap_hook()
        if self.has("draumstafur"):
            self.dream()

    def dream(self):
        """Draumstafur: Boss-salurinn og stysta leið að honum merkt séð (kortið)."""
        run = self.run
        floor = run.floor
        if run.test_room or floor is None or not floor.rooms:
            return []
        marked = []
        for room in st.boss_path(floor):
            if room.state == "unseen":
                room.state = "active"
                marked.append(room)
        self.dreamed = marked
        return marked

    def update_always(self, dt):
        self.t += dt
        self._steps += 1
        self._note_hp()
        self._wrap_hook()

    # ── Rosahringur og banahögg ───────────────────
    def _note_hp(self):
        player = self.run.player
        if player is not None and not player.dead and player.hp > 0:
            self._hp_seen = int(player.hp)

    def _wrap_hook(self):
        """Sunna á Rosahring: player.revive_hook verður vafningurinn (hringurinn fyrst,
        svo krókurinn sem var þar, t.d. rúnin Maður). Vefur aftur ef annar setti krók."""
        player = self.run.player
        if self._hook_player is not None and self._hook_player is not player:
            self._unwrap_hook()
        if player is None or not self.has("rosahringur"):
            return
        hook = getattr(player, "revive_hook", None)
        if hook is self._hook_fn:
            return
        self._inner_hook = hook
        self._hook_player = player
        player.revive_hook = self._hook_fn

    def _unwrap_hook(self):
        """Tekur vafninginn af og skilar króknum sem var undir (ef enginn annar breytti)."""
        player = self._hook_player
        if player is not None and getattr(player, "revive_hook", None) is self._hook_fn:
            player.revive_hook = self._inner_hook
        self._hook_player = None
        self._inner_hook = None

    def _ring_ready(self):
        return self.has("rosahringur") and self._in_fight and self._ring_left > 0

    def _ring_hook(self, player):
        """revive_hook: Sunna ætti að deyja. Hringurinn á hleðslu í bardaganum → höggið
        er endurgoldið (lífið fyrir höggið kemur aftur) og hringurinn brotnar; annars
        ræður krókurinn undir (rúnin Maður). True = hún lifir."""
        if player is self.run.player and self._ring_ready():
            hp = self._hp_seen if self._hp_seen else 1
            self._use_ring(player)
            player.revive(hp)
            self._skip_at = self._steps     # player_hit höggsins er í biðröð: þegar goldið
            self._note_hp()
            return True
        inner = self._inner_hook
        if inner is None:
            return False
        return bool(inner(player))

    def _use_ring(self, player):
        self._ring_left -= 1
        self.ring_count += 1
        self.ring_fx = [Vector2(player.pos), 0.0]
        particles = self.run.particles
        if particles is not None:
            particles.emit("crit", Vector2(player.pos) - Vector2(0, RING_LIFT),
                           color=list(RING_SPARKS))

    def update(self, dt):
        self._note_hp()
        ms = dt * 1000.0
        if self.ring_fx is not None:
            self.ring_fx[1] += ms
            if self.ring_fx[1] >= RING_MS:
                self.ring_fx = None
        if self.marks:
            keep = {}
            for key, item in self.marks.items():
                item[1] -= ms
                enemy = item[0]
                if item[1] > 0 and enemy.alive and not getattr(enemy, "dead", False):
                    keep[key] = item
            self.marks = keep

    def modify_stat(self, name, value):
        if not self._owned:
            return value
        return st.apply_stat(self._owned, name, value)

    # ── Atburðir ──────────────────────────────────
    def _on_enemy_killed(self, enemy_id=None, elite=False, pos=None, **_):
        run = self.run
        if pos is None or run.test_room:
            return
        if enemy_id in st.STAVES.get("page_enemies", ()):
            self.drop_page(pos)         # Haugbúi (P18): blað í hvert sinn (ekkert ef hún á alla)
            return
        if not elite or not st.STAVES["elite_page"]:
            return
        names = ELITE["names"].get(run.ctx.biome_index)
        if names is not None and enemy_id != names[0] \
                and enemy_id != self._variant_base(run):     # ── V25 ──
            return
        floor_key = (id(run.floor), run.ctx.biome_index)
        if self._elite_floor == floor_key:
            return
        self._elite_floor = floor_key
        self.drop_page(pos)

    @staticmethod
    def _variant_base(run):
        """── V25 ── Grunnvera Elite-afbrigðis hæðarinnar (ELITE_VARIANTS[floor_elite()]
        ["base"]), eða None (enginn floor_elite eða afbrigði)."""
        floor_elite = getattr(run, "floor_elite", None)
        if not callable(floor_elite):
            return None
        variant = floor_elite()
        entry = getattr(config, "ELITE_VARIANTS", {}).get(variant) if variant else None
        return entry.get("base") if entry else None

    def _on_fight_start(self, **_):
        self._in_fight = True
        self._ring_left = int(st.STAVES["rosahringur"]["per_fight"]) \
            if self.has("rosahringur") else 0

    def _on_fight_end(self, **_):
        self._in_fight = False
        self._ring_left = 0

    def _on_player_hit(self, amount=0, **_):
        if self._skip_at is not None:
            fresh = self._steps - self._skip_at <= 1
            self._skip_at = None
            if fresh:
                return                  # banahöggið sem _ring_hook hefur þegar goldið
        player = self.run.player
        if (not self._ring_ready() or player is None or player.dead or amount <= 0):
            return
        self._use_ring(player)
        player.heal(int(amount))
        self._note_hp()

    def _on_oil_stolen(self, amount=0.0, **_):
        if not self.has("thjofastafur"):
            return
        run = self.run
        player = run.player
        if player is None or amount <= 0:
            return
        cfg = st.STAVES["thjofastafur"]
        player.lantern.gain(float(amount) * cfg["refund_mult"], "stave")
        thief = self._thief()
        if thief is not None:
            self.marks[id(thief)] = [thief, float(cfg["glow_ms"])]

    def _thief(self):
        """Þjófurinn: næsti óvinur með þýfi (has_loot) sem er ekki þegar merktur."""
        run = self.run
        ppos = run.player.pos
        best, best_d = None, None
        for e in list(run.enemies) + list(run.spawn_queue):
            if not getattr(e, "has_loot", False) or not e.alive or id(e) in self.marks:
                continue
            d = (e.pos - ppos).length_squared()
            if best_d is None or d < best_d:
                best, best_d = e, d
        return best

    # ── Ljós og teikning í heiminum ───────────────
    def add_lights(self, lightmap):
        if not self.pages:
            return
        ox, oy = self.run.camera.offset()
        r = st.STAVES["page_light_radius"]
        for page in self.pages:
            x, y = page.pos.x, page.pos.y - 2
            if ox - r <= x <= ox + VIEW[0] + r and oy - r <= y <= oy + VIEW[1] + r:
                lightmap.add_light((x, y), r, PAGE_LIGHT_COLOR, kind=LIGHT_KIND)

    def tile_visible(self, pos):
        run = self.run
        if run.see_all or run.floor is None:
            return True
        return run.floor.tile_at(pos) in run.visible

    def glow_image(self, color, radius, level):
        q = max(0, min(GLOW_LEVELS, int(round(level * GLOW_LEVELS))))
        key = (color, radius, q)
        img = self._glows.get(key)
        if img is None:
            img = pygame.Surface((2 * radius, 2 * radius))
            img.fill((0, 0, 0))
            f = q / GLOW_LEVELS
            for r in range(radius, 0, -1):
                k = (1.0 - r / radius) ** 1.6 * f
                pygame.draw.circle(img, tuple(int(ch * k) for ch in color), (radius, radius), r)
            self._glows[key] = img
        return img

    def blit_clipped(self, surf, img, topleft, cam):
        """ADD-blit á emissive-lagið; ekkert lendir á reit sem er ekki í sjónlínu."""
        run = self.run
        if run.see_all or run.floor is None:
            surf.blit(img, topleft, special_flags=pygame.BLEND_RGB_ADD)
            return
        w, h = img.get_size()
        x0, y0 = topleft
        wx0, wy0 = x0 + cam[0], y0 + cam[1]
        tx0, ty0 = int(wx0 // TILE), int(wy0 // TILE)
        tx1, ty1 = int((wx0 + w - 1) // TILE), int((wy0 + h - 1) // TILE)
        visible = run.visible
        hidden = [(tx, ty) for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)
                  if (tx, ty) not in visible]
        if not hidden:
            surf.blit(img, topleft, special_flags=pygame.BLEND_RGB_ADD)
            return
        if len(hidden) == (tx1 - tx0 + 1) * (ty1 - ty0 + 1):
            return
        key = (w, h, img.get_flags() & pygame.SRCALPHA)
        scratch = self._scratch.get(key)
        if scratch is None:
            scratch = pygame.Surface((w, h), img.get_flags() & pygame.SRCALPHA)
            self._scratch[key] = scratch
        scratch.fill((0, 0, 0, 0))
        scratch.blit(img, (0, 0))
        for tx, ty in hidden:
            fill_clipped(scratch, (0, 0, 0, 0), (tx * TILE - wx0, ty * TILE - wy0, TILE, TILE))
        surf.blit(scratch, topleft, special_flags=pygame.BLEND_RGB_ADD)

    def _mark_image(self, level):
        key = ("mark", level)
        img = self._glows.get(key)
        if img is None:
            base = Entity.assets.sprite("gs_mark", eyes=True, outline=False)
            img = pygame.Surface(base.get_size())
            img.fill((0, 0, 0))
            img.blit(base, (0, 0))
            f = (level + 1) / MARK_LEVELS
            img.fill((int(255 * f),) * 3, special_flags=pygame.BLEND_RGB_MULT)
            self._glows[key] = img
        return img

    def draw_emissive(self, surf, cam, alpha):
        assets = Entity.assets
        if assets is None:
            return
        # Blöðin: daufur rauðgylltur bjarmi, glóandi blek og deplar sem stíga.
        for page in self.pages:
            if not page.alive or not self.tile_visible(page.pos):
                continue
            sx, sy = page.screen_pos(cam, alpha)
            pulse = 0.5 + 0.5 * math.sin(2 * math.pi * (self.t / PAGE_GLOW_PULSE_S
                                                      + _hash01(page.serial, 9)))
            level = PAGE_GLOW_MIN + (PAGE_GLOW_MAX - PAGE_GLOW_MIN) * pulse
            glow = self.glow_image(PAGE_GLOW_COLOR, PAGE_GLOW_RADIUS, level)
            self.blit_clipped(surf, glow, (sx - PAGE_GLOW_RADIUS, sy - 2 - PAGE_GLOW_RADIUS),
                              cam)
            img = assets.sprite(f"gs_page_{page.frame(self.t)}", eyes=True)
            self.blit_clipped(surf, img, page.topleft(cam, alpha), cam)
            for i in range(MOTES):
                u = (self.t / MOTE_S + _hash01(page.serial, i, 7)) % 1.0
                x = sx + int(round((_hash01(page.serial, i, 3) - 0.5) * 14
                                   + 1.5 * math.sin(self.t * 2 + i)))
                y = sy - 2 - int(round(MOTE_RISE * u))
                f = math.sin(math.pi * u)
                if f < 0.2 or not self.tile_visible((x + cam[0], y + cam[1])):
                    continue
                surf.fill(tuple(int(c * f) for c in MOTE_COLOR), (x, y, 1, 1))
        # Merki Þjófastafs yfir þjófnum.
        for enemy, ms in self.marks.values():
            if ms < MARK_BLINK_LAST_MS and int(ms / 100) % 2:
                continue
            pos = Vector2(enemy.render_pos(alpha)) if hasattr(enemy, "render_pos") \
                else Vector2(enemy.pos)
            if not self.tile_visible(pos):
                continue
            pulse = 0.5 + 0.5 * math.sin(self.t * 6.0)
            x, y = round(pos.x) - cam[0], round(pos.y) - cam[1] - MARK_OFFSET_Y
            glow = self.glow_image(MARK_GLOW_COLOR, MARK_GLOW_RADIUS, 0.5 + 0.4 * pulse)
            surf.blit(glow, (x - MARK_GLOW_RADIUS, y - MARK_GLOW_RADIUS),
                      special_flags=pygame.BLEND_RGB_ADD)
            img = self._mark_image(min(MARK_LEVELS - 1, 1 + int(pulse * (MARK_LEVELS - 1))))
            surf.blit(img, (x - img.get_width() // 2, y - img.get_height() // 2),
                      special_flags=pygame.BLEND_RGB_ADD)
        # Rosahringur brotnar.
        if self.ring_fx is not None:
            self._draw_ring(surf, cam)

    def ring_progress(self):
        return None if self.ring_fx is None else min(1.0, self.ring_fx[1] / RING_MS)

    def _draw_ring(self, surf, cam):
        center, ms = self.ring_fx
        player = self.run.player
        if player is not None:
            center = player.pos
        p = min(1.0, ms / RING_MS)
        cx = round(center.x) - cam[0]
        cy = round(center.y) - cam[1] - RING_LIFT
        fade = (1.0 - p) ** 1.2
        if p < RING_FLASH:
            k = 1.0 - p / RING_FLASH
            color = tuple(int(a + (b - a) * k) for a, b in zip(RING_COLOR, RING_CORE))
            pygame.draw.circle(surf, color, (cx, cy), RING_R0, 1)
            pygame.draw.circle(surf, tuple(int(c * 0.45) for c in RING_COLOR), (cx, cy),
                               RING_R0 + 1, 1)
            return
        q = (p - RING_FLASH) / (1.0 - RING_FLASH)
        ease = 1.0 - (1.0 - q) ** 2
        r = RING_R0 + RING_SPREAD * ease
        color = tuple(int(c * fade) for c in RING_COLOR)
        core = tuple(int(c * fade) for c in RING_CORE)
        step = 360.0 / RING_SHARDS
        for s in range(RING_SHARDS):
            a0 = s * step + (_hash01(s, 1) - 0.5) * 8
            half = RING_SHARD_DEG * (1.0 - 0.5 * q) / 2
            rr = r * (0.9 + 0.2 * _hash01(s, 2))
            npx = max(2, int(rr * math.radians(2 * half)))
            for j in range(npx + 1):
                a = math.radians(a0 - half + 2 * half * j / max(1, npx))
                ca, sa = math.cos(a), math.sin(a)
                x = cx + int(round(rr * ca))
                y = cy + int(round(rr * sa))
                surf.fill(core if abs(j - npx // 2) <= 1 else color, (x, y, 1, 1))
                surf.fill(color, (cx + int(round((rr + 1) * ca)),
                                  cy + int(round((rr + 1) * sa)), 1, 1))

    # ── HUD-táknin (1280 × 720) ───────────────────
    @staticmethod
    def icon_rect(i):
        x0, y0 = HUD_ICON_POS
        return pygame.Rect(x0 + i * (HUD_ICON_SIZE + HUD_ICON_GAP), y0, HUD_ICON_SIZE,
                           HUD_ICON_SIZE)

    def icon_rects(self):
        return [self.icon_rect(i) for i in range(len(self._owned))]

    def _icon(self, stave_id):
        key = ("icon", stave_id)
        img = self._hud.get(key)
        if img is None:
            s = HUD_ICON_SIZE
            img = pygame.Surface((s, s), pygame.SRCALPHA)
            img.fill(pygame.Color(HUD_ICON_BG))
            pygame.draw.rect(img, pygame.Color(HUD_ICON_FRAME), img.get_rect(), 1)
            inner = img.get_rect().inflate(-2 * HUD_GLYPH_PAD, -2 * HUD_GLYPH_PAD)
            glyph = stave_glyph_image(stave_id, inner.size, HUD_ICON_INK, HUD_GLYPH_W,
                                      ss=HUD_GLYPH_SS)
            img.blit(glyph, inner)
            self._hud[key] = img
        return img

    def _icon_scaled(self, stave_id, n):
        key = ("pop", stave_id, n)
        img = self._hud.get(key)
        if img is None:
            u = n / HUD_POP_STEPS
            k = HUD_POP_FROM + (1.0 - HUD_POP_FROM) * u + HUD_POP_OVER * math.sin(math.pi * u)
            size = max(2, int(round(HUD_ICON_SIZE * k)))
            img = pygame.transform.scale(self._icon(stave_id), (size, size))
            self._hud[key] = img
        return img

    def _icon_glow(self, stave_id, level):
        key = ("glow", stave_id, level)
        img = self._hud.get(key)
        if img is None:
            base = stave_glyph_glow(stave_id, (HUD_ICON_SIZE, HUD_ICON_SIZE), HUD_ICON_INK,
                                    2, HUD_GLOW_SPREAD, 2)
            img = base.copy()
            img.set_alpha(int(255 * level / HUD_GLOW_LEVELS))
            self._hud[key] = img
        return img

    def draw_screen(self, surf):
        if not self._owned:
            return
        for i, sid in enumerate(self._owned):
            rect = self.icon_rect(i)
            age_ms = (self.t - self._taken_at.get(sid, -1e9)) * 1000.0
            if 0 <= age_ms < HUD_GLOW_MS:
                level = int(round(HUD_GLOW_LEVELS * (1.0 - age_ms / HUD_GLOW_MS)))
                if level > 0:
                    glow = self._icon_glow(sid, level)
                    surf.blit(glow, glow.get_rect(center=rect.center))
            if 0 <= age_ms < HUD_POP_MS:
                n = min(HUD_POP_STEPS, int(age_ms / HUD_POP_MS * HUD_POP_STEPS))
                img = self._icon_scaled(sid, n)
                surf.blit(img, img.get_rect(center=rect.center))
            else:
                surf.blit(self._icon(sid), rect)


ADDON = StavesAddon
