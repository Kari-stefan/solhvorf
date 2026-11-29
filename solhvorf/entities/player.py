"""Player: Sunna (kafli 8). Ganga og Dash í M1, lampi, líf og Blossi í M3; erfir Actor frá M4
(damage, i-frames eftir högg, knockback og dauði).

Allar spilunartölur koma úr PLAYER í config.py. Tímamælar eru í ms.

v3 · V22 (hljóð): `healed(amount)` þegar heal hækkar hp, `player_step(pos)` á hverjum
STEP_PX px göngu (ekki í Dash, kyrr né dauð) og `cooldown_ready(slot="flare")` þegar
Blossi verður tilbúinn eftir bið ≥ COOLDOWN_READY_MIN_MS. Ekkert þeirra notar slembitölur.

v3 · V28: `guard_hook` (fall(player, amount, source) -> bool, við hlið revive_hook): skili hann
True skilar take_damage False (Fótbítur ber af sér). `slide(direction, distance_px, ms,
iframes_ms)`: hreyfing eins og Dash (staðan "dash", sama árekstur við veggi og læstar dyr) en
með eigin vegalengd og tíma; sendir EKKI `dash_used` og breytir ekki Dash-cooldown (Skrið
Rimmugýgs). `pay_hp(n, source)` (V32): hp = max(1, hp − n) og hp_changed; ekkert player_hit,
engar i-frames, ekki talið í hearts_lost.
"""

import math
import weakref

import pygame
from pygame.math import Vector2

from ..combat.collision import move_circle
from ..config import FIXED_DT, FLARE, PALETTE, PLAYER
from ..render import anim, handheld
from ..sprites import EXTRA_SPRITES, SPRITES
from ..world.floor import T_ICE
from .actor import _TIMER_EPS, Actor, tick as _tick
from .entity import Entity
from .lantern import Lantern

# ── Dash-eftirmyndir (kafli 15 og 16), ekki í config.py ──
AFTERIMAGE_COUNT = 3
AFTERIMAGE_ALPHA = 120      # alpha 120 → 0
AFTERIMAGE_MS = 220         # á 220 ms

# ── Blikk í i-frames eftir högg (kafli 8 og 16), ekki í config.py ──
HURT_BLINK_HZ = 10          # sýnilegt/ósýnilegt til skiptis, 10 sinnum á sekúndu

# ── Svell (kafli 13): hraðinn nálgast óskhraðann um ice_accel af mismuninum á
#    hverjum 1/60 s (óháð dt) ──
ICE_REF_DT = FIXED_DT
_ICE_STOP_EPS = 1e-9         # hraði (px/s) undir þessu telst kyrr á svelli

# ── Staðan "attack" (mynd 6), ekki í config.py ──
ATTACK_STATE_MS = 120       # frá því árás hefst; hreyfing er ekki læst á meðan

# ── Hreyfimyndir Sunnu (áfangi 2, P02), aðeins útlit ──
DEATH_BUCKLE_MS = 100       # dauði: kiknar í hnjánum ...
DEATH_TILT_MS = 200         # ... hallar 45° ...
DEATH_FADE_FROM_MS = 500    # ... liggur á hliðinni og dofnar frá 500 ms
DEATH_FADE_MS = 1000        # á 1000 ms
DEATH_MIN_ALPHA = 90        # niður í þetta alpha (hverfur ekki alveg)
HOOK_TREMBLE_MS = 60

# ── V11 · teiknaðir rammar Sunnu (render.anim.FRAMESETS["sunna"]), aðeins útlit ──
SUNNA = "sunna"             # grunnmyndin; notuð ef rammagrid vantar
IDLE_FRAME_MS = 800         # kyrr: idle_0 / idle_1 á 800 ms fresti (andardráttur)
ATK_FOLLOW_MS = 60          # árás: atk_0 fyrstu 60 ms, svo atk_1 til ATTACK_STATE_MS
FLARE_ANIM_MS = 240         # Blossi: lampinn á lofti fyrstu 240 ms ...
FLARE_HIGH_MS = 120         # ... flare_0 til 120 ms, svo flare_1 (hærra)
LAMP_PIXEL = PALETTE["Y"]   # logi lampans: nákvæmlega einn Y-pixill í ramma

# ── v3 · V22: hljóð Sunnu (viðbót ritara), ekki í config.py ──
STEP_PX = 22                # fótatak á 22 px fresti í göngu (hljóðið `step`)
COOLDOWN_READY_MIN_MS = 1000    # `ready` aðeins eftir langa bið (Blossi: 3000 ms)

_lamp_pixels = weakref.WeakKeyDictionary()      # rammamynd → (x, y) Y-pixilsins eða None


def _has_grid(name):
    return name in SPRITES or name in EXTRA_SPRITES


def _find_lamp_pixel(img):
    """(x, y) fyrsta Y-pixilsins í myndinni (línu fyrir línu), eða None; í cache."""
    hit = _lamp_pixels.get(img, False)
    if hit is not False:
        return hit
    want = pygame.Color(LAMP_PIXEL)
    found = None
    w, h = img.get_size()
    for y in range(h):
        for x in range(w):
            c = img.get_at((x, y))
            if c.a and (c.r, c.g, c.b) == (want.r, want.g, want.b):
                found = (x, y)
                break
        if found is not None:
            break
    _lamp_pixels[img] = found
    return found


def source_id_of(source):
    """source_id atburða: strengurinn sjálfur (t.d. "lava") eða source.source_id."""
    if source is None:
        return None
    if isinstance(source, str):
        return source
    return getattr(source, "source_id", None)


class Player(Actor):
    def __init__(self, pos, floor, bus=None):
        super().__init__(pos, radius=PLAYER["radius"], sprite="sunna",
                         max_hp=PLAYER["max_hp"], floor=floor, bus=bus)
        self.hurt_ms = 0.0          # i-frames eftir högg (blikka); Dash-i-frames blikka ekki
        self._hurt_total_ms = float(PLAYER["iframes_ms"])   # ── V23 ── i-frames síðasta höggs
        self.flare_cooldown_ms = 0.0
        self.lantern = Lantern(bus)
        self.move_input = Vector2(0, 0)
        self.aim = Vector2(self.pos)
        self.velocity = Vector2(0, 0)
        self.state = "move"
        self.iframes_ms = 0.0
        self.dash_cooldown_ms = 0.0
        self.dash_left_ms = 0.0
        self.dash_dir = Vector2(1, 0)
        self.dash_elapsed_ms = 0.0
        self._afterimages_spawned = 0
        self.afterimages = []       # [pos: Vector2, rammanafn, speglun: bool, age_ms: float]
        self._death_look = None     # V11: stefnan fryst við dauða (líkið speglast ekki)
        # Ákvörðun C (samsetning bylgju 2): RunState og HubState setja look_from_aim =
        # InputManager.mouse_used í hverju skrefi; False → stefnan úr síðustu hreyfingu.
        self.look_from_aim = True
        self._move_look = Vector2(0, 0)     # síðasta hreyfingarstefna (ganga eða Dash)
        self.flare_anim_ms = None   # V11: tími frá síðasta Blossa (aðeins hreyfimynd)
        self.target_prop = None     # næsti Prop innan interact_radius (RunState setur)
        self.weapon = None
        self.attack_ms = 0.0        # tími eftir í stöðunni "attack"
        self.stat_source = None     # hlutur með stat(name, base) (RuneManager), eða None
        self.revive_hook = None     # fall(player) -> bool: True = Sunna deyr ekki (rúnin Maður)
        self.guard_hook = None      # ── V28 ── fall(player, amount, source) -> bool: True = ver
        self.sliding = False        # ── V28 ── hreyfingin í staðnum "dash" er Skrið
        self._slide_speed = None    # ── V28 ── px/s Skriðs (None = venjulegt Dash)
        self.slows = []             # [[fraction, ms eftir]] (t.d. Kuldaský); hægir göngu
        self.ice_vel = Vector2(0, 0)    # gönguhraði (px/s) sem svellið ber áfram
        self.hooked_by = None       # vera sem heldur Sunnu í stöðunni "hooked" (Ketkrókur)
        self.hook_root_ms = None    # None meðan dregið er; svo festutíminn sem eftir er
        self.dead_anim_ms = 0.0     # tími frá dauða (aðeins hreyfimynd)
        self.step_px = 0.0          # V22: ganga frá síðasta fótataki (px)
        self._flare_wait_ms = 0.0   # V22: biðin sem Blossi fékk síðast (cooldown_ready)

    # ── Eiginleikar ───────────────────────────────
    @property
    def invulnerable(self):
        return self.iframes_ms > 0

    @property
    def hooked(self):
        return self.state == "hooked"

    @property
    def hurt_blink_hidden(self):
        """True þá ramma sem sprite-ið er falið meðan i-frames eftir högg líða."""
        if self.hurt_ms <= 0 or self.dead:
            return False
        elapsed = self._hurt_total_ms - self.hurt_ms        # ── V23 ── Elgur
        half_period = 1000.0 / (2 * HURT_BLINK_HZ)
        return int(elapsed // half_period) % 2 == 1

    def stat(self, name, base):
        """Breytt tala: stat_source (flíkur og rúnir) fyrst, svo passive vopnsins
        (weapon.modify_stat). Hafi stat_source `base_stat` (RunState, þar sem stat
        fer sjálft í gegnum vopnið) er það notað svo vopnið gildi aðeins einu sinni."""
        value = base
        source = self.stat_source
        if source is not None:
            value = getattr(source, "base_stat", source.stat)(name, base)
        weapon = self.weapon
        modify = getattr(weapon, "modify_stat", None) if weapon is not None else None
        if modify is not None:
            value = modify(name, value)
        return value

    @property
    def walk_speed(self):
        return PLAYER["speed"] * self.stat("speed_mult", 1.0)

    @property
    def slow_mult(self):
        """1 − sterkasta virka hægingin (gildir um göngu, ekki Dash)."""
        if not self.slows:
            return 1.0
        return max(0.0, 1.0 - max(f for f, _ in self.slows))

    def on_ice(self):
        """True ef miðja Sunnu er á T_ICE-tile."""
        floor = self.floor
        if floor is None:
            return False
        tx, ty = floor.tile_at(self.pos)
        return floor.in_bounds(tx, ty) and floor.tiles[ty][tx] == T_ICE

    @property
    def flare_cost(self):
        return self.stat("flare_cost", FLARE["cost"])

    @property
    def dash_speed(self):
        if self._slide_speed is not None:           # ── V28 ── Skrið
            return self._slide_speed
        return PLAYER["dash_distance"] / (PLAYER["dash_ms"] / 1000.0)

    # ── Aðgerðir ──────────────────────────────────
    def can_dash(self):
        return (not self.dead and self.state not in ("dash", "hooked")
                and self.dash_cooldown_ms <= 0)

    def _dash_direction(self):
        if self.move_input.length_squared() > 0:
            return self.move_input.normalize()
        to_aim = Vector2(self.aim) - self.pos
        if to_aim.length_squared() > 0:
            return to_aim.normalize()
        return Vector2(self.facing, 0)

    def dash(self):
        if not self.can_dash():
            return False
        self.dash_dir = self._dash_direction()
        self.state = "dash"
        self.sliding = False                # ── V28 ──
        self._slide_speed = None
        self.dash_left_ms = float(PLAYER["dash_ms"])
        self.dash_elapsed_ms = 0.0
        self.dash_cooldown_ms = float(PLAYER["dash_cooldown_ms"]) * self.stat("dash_cd_mult", 1.0)
        self.attack_ms = 0.0            # Dash hættir við árás (mynd 6)
        self.iframes_ms = max(self.iframes_ms, float(PLAYER["dash_iframes_ms"]))
        self._afterimages_spawned = 0
        self._update_facing(self.dash_dir.x)
        self._move_look = Vector2(self.dash_dir)     # ákvörðun C: síðasta hreyfing
        self._emit("dash_used", cooldown_ms=self.dash_cooldown_ms, pos=Vector2(self.pos))
        return True

    # ── V28 · Skrið (Rimmugýgur) ─────────────────
    def slide(self, direction, distance_px, ms, iframes_ms):
        """Rennur distance_px á ms í stefnu direction (staðan "dash": veggir og læstar dyr
        stöðva eins og í Dash) með i-frames iframes_ms. Sendir ekki dash_used og breytir ekki
        Dash-cooldown. False ef Sunna getur ekki hreyft sig (dauð, í Dash eða krók)."""
        if self.dead or self.state in ("dash", "hooked") or ms <= 0:
            return False
        d = Vector2(direction)
        if d.length_squared() <= 0:
            d = Vector2(self.facing, 0)
        d = d.normalize()
        self.dash_dir = d
        self.state = "dash"
        self.sliding = True
        self._slide_speed = float(distance_px) / (float(ms) / 1000.0)
        self.dash_left_ms = float(ms)
        self.dash_elapsed_ms = 0.0
        self.attack_ms = 0.0
        self.iframes_ms = max(self.iframes_ms, float(iframes_ms))
        self._afterimages_spawned = 0
        self._update_facing(d.x)
        self._move_look = Vector2(d)
        return True

    def can_flare(self):
        """Cooldown búið og lýsi ≥ kostnaður (Blossi virkar ekki án lýsis)."""
        return (not self.dead and not self.hooked and self.flare_cooldown_ms <= 0
                and not self.lantern.empty
                and self.lantern.oil >= self.flare_cost)

    def flare(self, free=False):
        """Blossi (kafli 8): kostar flare_cost lýsi; áhrifin fara í gegnum flare_used.
        free=True (rúnin Maður): enginn kostnaður og cooldown hunsað."""
        if free:
            if self.dead:                   # virkar líka þótt Sunna sé föst í króki
                return False
        else:
            if not self.can_flare():
                return False
            if not self.lantern.spend(self.flare_cost, "flare"):
                return False
        self.flare_cooldown_ms = float(self.stat("flare_cooldown_ms", FLARE["cooldown_ms"]))
        self._flare_wait_ms = self.flare_cooldown_ms
        self.flare_anim_ms = 0.0
        self._emit("flare_used", pos=Vector2(self.pos), cooldown_ms=self.flare_cooldown_ms)
        return True

    def hook(self, source):
        """Staðan "hooked" (mynd 6): krókur Ketkróks hitti. Gerir ekkert ef Sunna er
        dauð eða ósæranleg (i-frames). Meðan hún varir eru hreyfing, Dash, árásir og
        Blossi hunsuð; damage er tekið eins og venjulega. Skilar True ef hún festist."""
        if self.dead or self.invulnerable:
            return False
        self.state = "hooked"
        self.hooked_by = source
        self.hook_root_ms = None
        self.dash_left_ms = 0.0
        self.sliding = False            # ── V28 ── Skrið stöðvast í króki
        self._slide_speed = None
        self.attack_ms = 0.0
        self.velocity = Vector2(0, 0)
        self.ice_vel = Vector2(0, 0)
        return True

    def release_hook(self, root_ms=0):
        """Drættinum lýkur: Sunna er föst í root_ms (enn "hooked") og fer svo í "move".
        root_ms = 0 losar hana strax (líka meðan hún er föst)."""
        if self.state != "hooked":
            return
        if root_ms <= 0:
            self._unhook()
            return
        self.hook_root_ms = float(root_ms)

    def _unhook(self):
        self.hooked_by = None
        self.hook_root_ms = None
        if self.state == "hooked":
            self.state = "move"

    def slow(self, fraction, ms):
        """Hægir göngu um fraction í ms; sterkasta virka hægingin gildir."""
        if self.dead or ms <= 0 or fraction <= 0:
            return
        self.slows.append([float(fraction), float(ms)])

    def heal(self, amount):
        """Læknar, klemmt við max_hp; skilar því sem bættist við. V22: healed(amount)
        þegar hp hækkar (hljóðið `heart`)."""
        before = self.hp
        self.hp = min(self.max_hp, self.hp + max(0, amount))
        if self.hp != before:
            self._emit("hp_changed", hp=self.hp, max_hp=self.max_hp)
            if self.hp > before:
                self._emit("healed", amount=self.hp - before)
        return self.hp - before

    def revive(self, hp):
        """Lifnar við með hp líf (rúnin Maður); i-frames eftir högg haldast og
        Sunna losnar úr króki (staðan "move")."""
        if self.state == "hooked":
            self._unhook()
        self.hp = max(1, min(self.max_hp, int(hp)))
        self.dead = False
        self._death_look = None
        self.iframes_ms = max(self.iframes_ms, float(PLAYER["iframes_ms"]))
        self.hurt_ms = max(self.hurt_ms, float(PLAYER["iframes_ms"]))
        self._emit("hp_changed", hp=self.hp, max_hp=self.max_hp)

    def take_damage(self, amount, source=None):
        """False í i-frames (líka Dash) eða dauð; annars hp lækkar, 800 ms i-frames,
        knockback frá source og atburðirnir player_hit og hp_changed.
        V28: guard_hook(player, amount, source) sem skilar True ver höggið (False)."""
        if self.iframes_ms > 0:
            return False
        hook = self.guard_hook
        if (hook is not None and not self.dead and amount > 0
                and hook(self, amount, source)):
            return False
        return super().take_damage(amount, source)

    def pay_hp(self, n, source=None):
        """── V28 (fyrir V32) ── Líf greitt (fórn): hp = max(1, hp − n) og hp_changed;
        ekkert player_hit, engar i-frames, ekki talið í hearts_lost. Skilar því sem var
        greitt."""
        if self.dead:
            return 0
        before = self.hp
        self.hp = max(1, self.hp - max(0, int(n)))
        self._emit("hp_changed", hp=self.hp, max_hp=self.max_hp)
        return before - self.hp

    def on_hurt(self, amount, source):
        self._hurt_total_ms = float(self.stat("iframes_ms", PLAYER["iframes_ms"]))  # ── V23 ── Elgur
        self.iframes_ms = self._hurt_total_ms
        self.hurt_ms = self._hurt_total_ms
        src_pos = getattr(source, "pos", None) if not isinstance(source, str) else None
        if src_pos is not None:
            away = self.pos - Vector2(src_pos)
            if away.length_squared() > 0:
                self.apply_knockback(away.normalize() * PLAYER["hurt_knockback_px"])
        self._emit("player_hit", amount=amount, source_id=source_id_of(source))
        self._emit("hp_changed", hp=self.hp, max_hp=self.max_hp)

    def die(self, source=None):
        if self.dead:
            return
        hook = self.revive_hook
        if hook is not None and hook(self):
            return                      # rúnin Maður: Sunna deyr ekki
        self._death_look = self._look()
        super().die(source)
        self.dead_anim_ms = 0.0
        self.hooked_by = None
        self.hook_root_ms = None
        self.state = "dead"
        self.dash_left_ms = 0.0
        self.sliding = False            # ── V28 ──
        self._slide_speed = None
        self.attack_ms = 0.0
        self._emit("player_died", source_id=source_id_of(source))

    def place(self, pos, floor):
        """Ný hæð: sama Sunna á nýjum stað. Hraði, knockback, Dash-hreyfing og
        target_prop núllstillt; líf, lampi, vopn, i-frames og cooldowns haldast."""
        self.floor = floor
        self.pos = Vector2(pos)
        self.prev_pos = Vector2(self.pos)
        self.velocity = Vector2(0, 0)
        self.move_input = Vector2(0, 0)
        self.moving = False
        self._kb_vel = Vector2(0, 0)
        self._kb_left_ms = 0.0
        self.dash_left_ms = 0.0
        self.dash_elapsed_ms = 0.0
        self.sliding = False                # ── V28 ──
        self._slide_speed = None
        self.attack_ms = 0.0
        self.afterimages = []
        self.target_prop = None
        self.slows = []
        self.ice_vel = Vector2(0, 0)
        self.aim = Vector2(self.pos)
        self.hooked_by = None
        self.hook_root_ms = None
        self.step_px = 0.0              # V22: fótatakið byrjar upp á nýtt á nýrri hæð
        if not self.dead:
            self.state = "move"

    def equip(self, weapon):
        """Setur vopnið (Weapon); Player.update kallar á weapon.update(dt)."""
        self.weapon = weapon

    def begin_attack(self):
        """Árás hófst (Weapon kallar): staðan "attack" í ATTACK_STATE_MS (mynd 6)."""
        if self.dead or self.state in ("dash", "hooked"):
            return
        self.state = "attack"
        self.attack_ms = float(ATTACK_STATE_MS)

    def interact(self):
        """Notar Prop-ið sem RunState valdi (target_prop), ef það er til."""
        if self.target_prop is not None:
            self.target_prop.interact(self)

    # ── Uppfærsla ─────────────────────────────────
    def _update_facing(self, x):
        if x > 0:
            self.facing = 1
        elif x < 0:
            self.facing = -1

    def _move(self, delta):
        self.pos, hit_x, hit_y = move_circle(self.floor.is_wall, self.pos, self.radius, delta)
        return hit_x, hit_y

    def _walk(self, walk_ms):
        """Ganga: á venjulegu gólfi er hraðinn settur beint; á svelli nálgast hann
        óskhraðann um PLAYER["ice_accel"] af mismuninum á hverjum 1/60 s."""
        direction = Vector2(self.move_input)
        if direction.length_squared() > 0:
            direction.normalize_ip()
            self._update_facing(direction.x)
            self._move_look = Vector2(direction)     # ákvörðun C: síðasta hreyfing
        desired = direction * (self.walk_speed * self.slow_mult)
        dt = walk_ms / 1000.0
        if self.on_ice():
            k = 1.0 - (1.0 - PLAYER["ice_accel"]) ** (dt / ICE_REF_DT)
            self.ice_vel += (desired - self.ice_vel) * k
            if self.ice_vel.length_squared() <= _ICE_STOP_EPS:
                self.ice_vel = Vector2(0, 0)
        else:
            self.ice_vel = Vector2(desired)
        if self.ice_vel.length_squared() <= 0:
            return
        hit_x, hit_y = self._move(self.ice_vel * dt)
        if hit_x:
            self.ice_vel.x = 0.0
        if hit_y:
            self.ice_vel.y = 0.0

    def _spawn_afterimages(self):
        """Eftirmyndir eru skildar eftir jafnt dreift yfir Dash."""
        interval = PLAYER["dash_ms"] / AFTERIMAGE_COUNT
        while (self._afterimages_spawned < AFTERIMAGE_COUNT
               and self.dash_elapsed_ms >= self._afterimages_spawned * interval):
            self.afterimages.append([Vector2(self.pos), self.frame_name(), self.look_flip, 0.0])
            self._afterimages_spawned += 1

    # ── V11 · stefna eftir miðun ──────────────────
    def _look(self):
        """(look, look_flip) úr aim − pos: |dx| ≥ |dy| → "s", annars "u" ef dy < 0, annars
        "d". Speglun: á hlið dx < 0 (facing ræður þegar dx == 0); fram og baki í ræður
        facing (frávik frá PLAN-V3.md, sjá skýrslu V11: lampinn og vopnahöndin skipta ekki
        um hlið þegar músin fer yfir lóðréttu línuna fyrir ofan eða neðan Sunnu).
        Reiknað við hverja notkun (aim er sett í hverju update), svo stefnan fylgir alltaf
        miðun og facing; fryst við dauða. facing breytist ekki.
        Ákvörðun C (samsetning bylgju 2): look_from_aim False (músin hvorki hreyfð né
        smellt í runinu) → sama regla á síðustu hreyfingarstefnu (_move_look; kyrr: sú
        síðasta; engin enn: á hlið eftir facing) en ekki á miðun."""
        frozen = self._death_look
        if frozen is not None:
            return frozen
        if self.look_from_aim:
            dx = self.aim[0] - self.pos.x
            dy = self.aim[1] - self.pos.y
        else:
            dx, dy = self._move_look.x, self._move_look.y
        if abs(dx) >= abs(dy):
            return "s", (dx < 0 if dx != 0 else self.facing < 0)
        return ("u" if dy < 0 else "d"), self.facing < 0

    @property
    def look(self):
        """V11: "d" snýr fram, "u" baki í, "s" á hlið (horfir til hægri)."""
        return self._look()[0]

    @property
    def look_flip(self):
        """V11: True þegar ramminn er speglaður (snýr til vinstri)."""
        return self._look()[1]

    def update(self, dt):
        if self.dead:
            # Dauð Sunna stendur kyrr: hvorki ganga, Dash, knockback né Blossi.
            Entity.update(self, dt)
            step_ms = dt * 1000.0
            self.dead_anim_ms += step_ms
            self.hit_flash_ms = _tick(self.hit_flash_ms, step_ms)
            self.velocity = Vector2(0, 0)
            self.moving = False
            self.afterimages = []
            return
        super().update(dt)          # Actor: hit flash, stun og knockback
        step_ms = dt * 1000.0
        if self.flare_anim_ms is not None:
            self.flare_anim_ms += step_ms
            if self.flare_anim_ms >= FLARE_ANIM_MS:
                self.flare_anim_ms = None
        self.hurt_ms = _tick(self.hurt_ms, step_ms)
        self.iframes_ms = _tick(self.iframes_ms, step_ms)
        self.dash_cooldown_ms = _tick(self.dash_cooldown_ms, step_ms)
        flare_waiting = self.flare_cooldown_ms > 0
        self.flare_cooldown_ms = _tick(self.flare_cooldown_ms, step_ms)
        if (flare_waiting and self.flare_cooldown_ms <= 0
                and self._flare_wait_ms >= COOLDOWN_READY_MIN_MS):
            self._emit("cooldown_ready", slot="flare")      # V22: hljóðið `ready`
        self.lantern.update(dt)         # kafli 22, skref 2: Lantern brennur
        if self.weapon is not None:
            self.weapon.update(dt)
        if self.state == "attack":
            self.attack_ms = _tick(self.attack_ms, step_ms)
            if self.attack_ms <= 0:
                self.state = "move"
        if self.state == "hooked":
            src = self.hooked_by
            if src is not None and (not getattr(src, "alive", True)
                                    or getattr(src, "dead", False)):
                self._unhook()          # öryggi: veran sem hélt henni er horfin
            elif self.hook_root_ms is not None:
                self.hook_root_ms = _tick(self.hook_root_ms, step_ms)
                if self.hook_root_ms <= 0:
                    self._unhook()

        for img in self.afterimages:
            img[3] += step_ms
        self.afterimages = [a for a in self.afterimages if a[3] < AFTERIMAGE_MS]

        start = Vector2(self.pos)
        walk_ms = step_ms
        if self.state == "dash":
            self._spawn_afterimages()
            t = min(step_ms, self.dash_left_ms)
            self._move(self.dash_dir * (self.dash_speed * t / 1000.0))
            self.dash_left_ms -= t
            self.dash_elapsed_ms += t
            walk_ms = step_ms - t
            if self.dash_left_ms <= _TIMER_EPS:
                self.dash_left_ms = 0.0
                self.state = "move"
                self.sliding = False        # ── V28 ──
                self._slide_speed = None
                # Eftir Dash heldur Sunna gönguhraða í Dash-stefnu (rennur á svelli).
                self.ice_vel = self.dash_dir * (self.walk_speed * self.slow_mult)
            else:
                walk_ms = 0.0

        if self.state in ("move", "attack") and walk_ms > 0:
            wx, wy = self.pos.x, self.pos.y
            self._walk(walk_ms)
            if self.move_input.length_squared() > 0:
                self._count_steps(math.hypot(self.pos.x - wx, self.pos.y - wy))
        if self.slows:
            for s in self.slows:
                s[1] -= step_ms
            self.slows = [s for s in self.slows if s[1] > _TIMER_EPS]

        moved = self.pos - start
        self.velocity = moved / dt if dt > 0 else Vector2(0, 0)
        self.moving = moved.length_squared() > 1e-12

    def _count_steps(self, walked):
        """V22: player_step á hverjum STEP_PX px göngu (aðeins ganga með inntaki; Dash,
        bakslag og renna á svelli án inntaks telja ekki)."""
        self.step_px += walked
        while self.step_px >= STEP_PX:
            self.step_px -= STEP_PX
            self._emit("player_step", pos=Vector2(self.pos))

    # ── Hreyfimyndir (P02, V11) ───────────────────
    def _frame_key(self):
        """V11: grid-nafn rammans úr anim.FRAMESETS["sunna"] (forgangsröð: dauði, Dash,
        högg, Blossi, árás, ganga, kyrr)."""
        if self.dead:
            ms = self.dead_anim_ms
            i = (0 if ms < DEATH_BUCKLE_MS else 1 if ms < DEATH_TILT_MS
                 else 2 if ms < DEATH_FADE_FROM_MS else 3)
            return anim.pick(SUNNA, "death", i)
        look = self.look
        if self.state == "dash":
            return anim.pick(SUNNA, f"{look}_dash")
        if self.hit_flash_ms > 0:
            return anim.pick(SUNNA, "hurt")
        if self.flare_anim_ms is not None and self.flare_anim_ms < FLARE_ANIM_MS:
            return anim.pick(SUNNA, "flare", 0 if self.flare_anim_ms < FLARE_HIGH_MS else 1)
        if self.state == "attack":
            elapsed = ATTACK_STATE_MS - self.attack_ms
            return anim.pick(SUNNA, f"{look}_atk", 0 if elapsed < ATK_FOLLOW_MS else 1)
        if self.moving:
            return anim.pick(SUNNA, f"{look}_walk",
                             int(self.anim_dist // anim.STRIDE_PX[anim.WALK]))
        return anim.pick(SUNNA, f"{look}_idle", int(self.anim_ms // IDLE_FRAME_MS))

    def frame_name(self):
        """V11: grid-nafn rammans sem er teiknaður; "sunna" ef gridið vantar."""
        if self.sprite != SUNNA:
            return self.sprite
        name = self._frame_key()
        return name if _has_grid(name) else SUNNA

    def sprite_image(self):
        return Entity.assets.sprite(self.frame_name(), flip=self.look_flip,
                                    white=self.hit_flash_ms > 0)

    def anim_geometry(self, elite=False):
        return anim.geometry(Entity.assets, self.frame_name(), flip=self.look_flip,
                             elite=elite)

    def lamp_offset(self):
        """V11: (dx, dy) Y-pixilsins (logi lampans) í teiknuðum ramma miðað við
        round(render_pos), eða None (enginn logi, t.d. sunna_death_3). Í hvítu
        höggblikki er sami rammi í lit notaður (sama rúmfræði). Cache eftir rammamynd."""
        assets = Entity.assets
        if assets is None or not self.sprite:
            return None
        src = assets.sprite(self.frame_name(), flip=self.look_flip)
        pose = self.anim_pose()
        frame, ox, oy = anim.frame(src, pose, self.anim_geometry())
        hit = _find_lamp_pixel(frame)
        if hit is None:
            # Kremja/teygja getur fellt röð eða dálk logans út í stöku ramma: þá gildir
            # staða hans í óbreyttum ramma (enginn logi þar → lampinn er slokknaður).
            hit = _find_lamp_pixel(src)
            if hit is None:
                return None
            ox = oy = 0
        gw, gh = src.get_width() - 2, src.get_height() - 2
        left = -(gw // 2) - 1
        top = int(round(self.radius)) - gh - 1
        return left + ox + pose.dx + hit[0], top + oy + pose.dy + hit[1]

    def _v11_frames(self):
        return self.sprite == SUNNA and self.frame_name() != SUNNA

    def anim_pose(self):
        """Staða hreyfimyndar Sunnu (render.anim.Pose) ofan á rammann: Dash-teygja,
        framstökk í árás, kremja við högg og titringur í krók. Með teiknuðum römmum
        (V11) bera rammarnir skrefin, andardráttinn og dauðann: í göngu eru lift, spread
        og lamp 0 (dy og lean haldast), kyrrstaða og dauði eru óbreytt staða. Án þeirra
        gilda P02-stöðurnar (göngulota, andardráttur, fall í dauða)."""
        v11 = self._v11_frames()
        if self.dead:
            if v11:
                return anim.NEUTRAL
            ms = self.dead_anim_ms
            if ms < DEATH_BUCKLE_MS:
                return anim.Pose(dh=-2, dw=1)
            turn = 1 if self.facing >= 0 else -1
            if ms < DEATH_TILT_MS:
                return anim.Pose(rot=turn)
            return anim.Pose(rot=2 * turn)
        if self.state == "dash":
            d = self.dash_dir
            dw, dh = (3, -2) if abs(d.x) >= abs(d.y) else (-1, 2)
            return anim.Pose(dw=dw, dh=dh, lean=anim.sign(d.x))
        if self.state == "hooked":
            src = self.hooked_by
            dx = getattr(src, "pos", self.pos).x - self.pos.x if src is not None else 0
            q = 1 if int(self.anim_ms // HOOK_TREMBLE_MS) % 2 else -1
            return anim.Pose(lean=anim.sign(dx), dh=-1, dx=q)
        mdx = self.velocity.x
        pose = anim.locomotion(anim.style_of(self.sprite), self.moving, self.anim_dist,
                               self.anim_ms, mdx)
        if v11:
            pose = (pose._replace(lift=0, spread=0, lamp=0) if self.moving
                    else anim.NEUTRAL)
        if self.state == "attack":
            d = Vector2(self.aim) - self.pos
            if d.length_squared() <= 0:
                d = Vector2(self.facing, 0)
            elapsed = ATTACK_STATE_MS - self.attack_ms
            recoil = elapsed >= ATTACK_STATE_MS * 0.6
            pose = anim.attack_pose((d.x, d.y), elapsed * 1.0, base=pose, recoil=recoil)
            if not recoil:
                pose = pose._replace(dw=min(pose.dw, 1), dh=max(pose.dh, -1))
        if self.hit_flash_ms > 0:
            pose = anim.hit_pose(pose)._replace(dx=-self.facing)
        return pose

    def death_alpha(self):
        if not self.dead or self.dead_anim_ms <= DEATH_FADE_FROM_MS:
            return 255
        t = min(1.0, (self.dead_anim_ms - DEATH_FADE_FROM_MS) / DEATH_FADE_MS)
        return int(round(255 - (255 - DEATH_MIN_ALPHA) * t))

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, cam, alpha):
        if not self.sprite or Entity.assets is None:
            return
        for pos, name, flip, age in self.afterimages:
            a = int(AFTERIMAGE_ALPHA * (1.0 - age / AFTERIMAGE_MS))
            if a <= 0:
                continue
            img = Entity.assets.sprite(name, flip=flip)
            sx, sy = round(pos.x) - cam[0], round(pos.y) - cam[1]
            Entity.blit_alpha(surf, img, self.sprite_topleft(img, sx, sy), a)
        sx, sy = self.screen_pos(cam, alpha)
        pose = self.anim_pose()
        if not pose.rot:
            self.draw_shadow(surf, sx, sy, pose)
        if self.hurt_blink_hidden:
            return
        img = self.sprite_image()
        left, top = self.sprite_topleft(img, sx, sy)
        held = self.held_weapon(left, top, pose)
        behind = held is not None and self.look == "u"
        if behind:                      # snýr baki í: vopnið á bak við líkamann
            surf.blit(*held)
        self.blit_posed(surf, img, pose, self.anim_geometry(), left, top, self.death_alpha())
        if held is not None and not behind:
            surf.blit(*held)

    def held_weapon(self, left, top, pose, eyes=False):
        """V11: (mynd, staða) vopnsins í hendi (render.handheld), eða None: ekkert vopn,
        vopn án grids, Atgeirinn á flugi, dauð Sunna eða gamla grunnmyndin."""
        if self.dead or self.weapon is None or not self._v11_frames():
            return None
        return handheld.placed(Entity.assets, self.weapon, self.look, self.look_flip,
                               left, top, pose.dx, pose.dy, eyes=eyes)

    def draw_emissive(self, surf, cam, alpha):
        super().draw_emissive(surf, cam, alpha)
        if (not self.sprite or Entity.assets is None or self.hurt_blink_hidden
                or not handheld.glows(self.weapon)):
            return
        sx, sy = self.screen_pos(cam, alpha)
        img = self.sprite_image()
        left, top = self.sprite_topleft(img, sx, sy)
        held = self.held_weapon(left, top, self.anim_pose(), eyes=True)
        if held is not None:            # oddur Galdrastafsins (`*`) lýsir
            surf.blit(*held)
