"""Myndavél og þungi (áfangi 2 · P09): framsýn í miðunarátt og bakslag í höggstefnu.

Viðbótin stýrir aðeins aukaliðum myndavélarinnar (Camera.set_look og Camera.kick);
camera.pos, sem leikurinn stýrir, er aldrei snert. Framsýnin er reiknuð í
update_always (rauntími, svo hún heldur áfram í hit stop eins og hristingurinn) og
Camera.update sér um mjúku nálgunina og dofnun bakslags, allt úr dt.

Miðun helst rétt: RunState reiknar player.aim = mús / SCALE + camera.offset() í hverju
skrefi. Framsýnin er LOOK_FACTOR × (aim − pos), svo með kyrra mús er þetta föst-punkts
ítrun L = k(d + L) sem er samdráttur (k < 1) og sest á L = k·d / (1 − k) (eða á
klemmuna). Þegar framsýnin hefur sest breytist offset() ekki og aim er nákvæmlega
heimspunkturinn undir bendlinum.

v3 · V46: myndavélin að miðju herbergis. Þegar Sunna er í herbergi sem er minna en sýnin á
ás er mark myndavélarinnar á þeim ás 0,5 × Sunna + 0,5 × miðja herbergis (`room_pull`);
framsýnin (mest LOOK_MAX_PX, klemmd eins og áður) og bakslagið leggjast ofan á. Togið er
hluti af framsýnarmarkinu (`camera.look_target`), svo Camera nálgast það mjúklega, læstur
salur hunsar það og klemmun við jaðra hæðar gildir eins og áður. Í göngum og prufuherbergi
er togið 0 (myndavélin fylgir Sunnu eins og áður). Togið er fast meðan Sunna stendur kyrr,
svo föst-punkts ítrunin hér að ofan helst samdráttur og miðun hittir punktinn undir bendlinum.
"""

import math

from pygame.math import Vector2

from ..config import TILE, VIEW
from ..core.camera import LOOK_MAX_PX
from . import Addon

# ── Sjónrænir fastar (ekki spilun) ──
LOOK_FACTOR = 0.15          # hlutfall af (aim − pos) sem myndavélin horfir fram
KICK_HIT_PX = 2.0           # árás Sunnu hittir (í höggstefnu)
KICK_CRIT_PX = 3.0          # crit
KICK_HURT_PX = 4.0          # Sunna meiðist (frá árásaraðila)
KICK_DASH_PX = 2.0          # Dash (í Dash-stefnu)
KICK_BLAST_PX = 3.0         # sprenging og dauði Elite (frá miðju)
KICK_BOSS_PX = 5.0          # fasaskipti og dauði Boss
KICK_BOSS_FALLBACK = (0.0, -1.0)   # stefna ef Boss er ekki til (upp)
ROOM_PULL = 0.5             # ── V46 ── hlutur miðju herbergis í marki myndavélarinnar


def room_pull(room, pos, view=VIEW):
    """── V46 ── Tog að miðju herbergis (heims-px): á hvorum ás þar sem herbergið (innra
    gólf) er minna en sýnin, ROOM_PULL × (miðja − Sunna); annars 0."""
    if room is None or pos is None:
        return Vector2(0, 0)
    cx = (room.x + room.w / 2) * TILE
    cy = (room.y + room.h / 2) * TILE
    px = ROOM_PULL * (cx - pos[0]) if room.w * TILE < view[0] else 0.0
    py = ROOM_PULL * (cy - pos[1]) if room.h * TILE < view[1] else 0.0
    return Vector2(px, py)


def _clamp(vec, limit):
    ls = vec.length_squared()
    if ls > limit * limit:
        return vec * (limit / math.sqrt(ls))
    return vec


def look_target(aim, pos):
    """Mark framsýnar (heims-px) út frá miðun; Camera.set_look klemmir við mestu framsýn."""
    if aim is None or pos is None:
        return Vector2(0, 0)
    d = Vector2(aim) - Vector2(pos)
    return d * LOOK_FACTOR


def _dir(vec):
    """Einingarvigur, eða None ef vigurinn er núll."""
    if vec is None:
        return None
    v = Vector2(vec)
    ls = v.length_squared()
    if ls <= 1e-12:
        return None
    return v / math.sqrt(ls)


class CamFeelAddon(Addon):
    order = 50

    # ── Líftími ───────────────────────────────────
    def on_enter(self):
        self._jump = True               # ── V46 ── togið gildir strax í fyrsta ramma
        bus = self.run.bus
        if bus is None:
            return
        bus.subscribe("damage_dealt", self._on_damage_dealt, owner=self)
        bus.subscribe("player_hit", self._on_player_hit, owner=self)
        bus.subscribe("dash_used", self._on_dash_used, owner=self)
        bus.subscribe("projectile_exploded", self._on_projectile_exploded, owner=self)
        bus.subscribe("enemy_killed", self._on_enemy_killed, owner=self)
        bus.subscribe("boss_phase", self._on_boss, owner=self)
        bus.subscribe("boss_defeated", self._on_boss, owner=self)

    def on_floor(self):
        self._jump = True               # ── V46 ── ný hæð: myndavélin rennur ekki að miðjunni

    def on_exit(self):
        bus = self.run.bus
        if bus is not None:
            bus.unsubscribe_owner(self)

    def update_always(self, dt):
        cam = getattr(self.run, "camera", None)
        player = getattr(self.run, "player", None)
        if cam is None or player is None:
            return
        look = look_target(getattr(player, "aim", None), player.pos)
        pull = self._pull(player)
        if pull.x == 0.0 and pull.y == 0.0:
            cam.set_look(look)
        else:
            # ── V46 ── framsýnin klemmd eins og í set_look; togið leggst við (óklemmt)
            cam.look_target = _clamp(Vector2(look), LOOK_MAX_PX) + pull
        if getattr(self, "_jump", False):
            # Ný hæð eða nýtt run: togið (ekki framsýnin) er komið strax, svo myndin renni
            # ekki að miðju herbergis í byrjun.
            self._jump = False
            if cam.locked is None and (pull.x or pull.y):
                cam.look = Vector2(pull)
                cam.prev_look = Vector2(pull)

    def _pull(self, player):
        run = self.run
        if getattr(run, "test_room", False):
            return Vector2(0, 0)
        floor = getattr(run, "floor", None)
        if floor is None or not hasattr(floor, "room_at"):
            return Vector2(0, 0)
        return room_pull(floor.room_at(player.pos), player.pos)

    # ── Hjálp ─────────────────────────────────────
    def _kick(self, direction, px):
        cam = getattr(self.run, "camera", None)
        d = _dir(direction)
        if cam is None or d is None:
            return
        cam.kick(d * px)

    def _player_pos(self):
        player = getattr(self.run, "player", None)
        return None if player is None else Vector2(player.pos)

    def _attacker_dir(self, source_id):
        """Stefna frá árásaraðila að Sunnu: knockback Sunnu (sem bendir frá honum), eða
        frá næstu veru með sama source_id."""
        player = self.run.player
        if getattr(player, "knockback_active", False):
            kb = getattr(player, "_kb_vel", None)
            if kb is not None and Vector2(kb).length_squared() > 0:
                return Vector2(kb)
        if source_id is None:
            return None
        cands = list(getattr(self.run, "enemies", None) or [])
        boss = getattr(self.run, "boss", None)
        if boss is not None:
            cands.append(boss)
        best = None
        best_d = None
        for e in cands:
            if getattr(e, "source_id", None) != source_id:
                continue
            d = player.pos.distance_squared_to(e.pos)
            if best_d is None or d < best_d:
                best, best_d = e, d
        if best is None:
            return None
        return player.pos - Vector2(best.pos)

    # ── Atburðir ──────────────────────────────────
    def _on_damage_dealt(self, amount=0, crit=False, source=None, pos=None, target=None,
                         dot=False, **_):
        player = getattr(self.run, "player", None)
        if dot:          # ── V23 ── Sólbruni hristir ekki
            return
        if player is None or target is player or pos is None:
            return
        self._kick(Vector2(pos) - player.pos, KICK_CRIT_PX if crit else KICK_HIT_PX)

    def _on_player_hit(self, amount=0, source_id=None, **_):
        if getattr(self.run, "player", None) is None:
            return
        self._kick(self._attacker_dir(source_id), KICK_HURT_PX)

    def _on_dash_used(self, **_):
        player = getattr(self.run, "player", None)
        if player is None:
            return
        self._kick(getattr(player, "dash_dir", None), KICK_DASH_PX)

    def _on_projectile_exploded(self, pos=None, **_):
        me = self._player_pos()
        if me is None or pos is None:
            return
        self._kick(me - Vector2(pos), KICK_BLAST_PX)

    def _on_enemy_killed(self, elite=False, pos=None, **_):
        me = self._player_pos()
        if not elite or me is None or pos is None:
            return
        self._kick(me - Vector2(pos), KICK_BLAST_PX)

    def _on_boss(self, **_):
        me = self._player_pos()
        if me is None:
            return
        boss = getattr(self.run, "boss", None)
        d = None if boss is None else _dir(me - Vector2(boss.pos))
        self._kick(d if d is not None else Vector2(KICK_BOSS_FALLBACK), KICK_BOSS_PX)


ADDON = CamFeelAddon
