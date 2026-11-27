"""GuideDirector (v3 · V10): regluspjöld, takkaábendingar sem hverfa og svörun.

Búinn til í `RunState.enter` (ekki viðbót: fjöldi viðbóta helst). Hlustar á atburði
runsins og skoðar verur og hluti á `GUIDE["scan_ms"]` fresti. Allt sem birtist líður í
`update` (rauntími úr `RunState._update_always`), svo spjöldin bíða meðan yfirlag er
ofan á runinu. Ekkert hér notar `run.rng` né breytir neinu í spilun: aðeins HUD, kortið,
agnir (eigið slembi ParticleSystem) og `meta.hints_seen`.

Spjöldin:
- Eitt í einu. Venjulegt spjald bíður (mest `queue_max`, mest `queue_wait_ms`; þá fellur
  það út ómerkt og getur komið aftur) þar til ekkert sést og `card_gap_ms` eru liðnar
  frá því síðasta spjald fór að dofna; mest `card_max` venjuleg spjöld í runi.
- ★ (`low_oil`, `empty`, `shadow`) birtist alltaf strax (í næstu uppfærslu): spjaldið
  sem sést dofnar út. Líka þótt slökkt sé á ábendingum (`settings["hints"]`).
- Boss-spjöld (`b:<id>`) teljast ekki með í `card_max`, bíða ekki eftir `card_gap_ms` og
  víkja venjulegu spjaldi (en ekki ★).
- „Séð“: `g:<id>` í `meta.hints_seen` þegar spjaldið birtist; `low_oil` notar
  `g:low_oil:1–3`. `ui_move` spilast.

Takkaábendingar: `RunState._hint` skráir textann hér (`note_hint`) og hann hverfur
(`HUD.dismiss_hint`) þegar hluturinn er gerður. Nýjar: `secondary` (eftir þrjú högg sem
hitta, ef lýsi ≥ 30) og `map` (þriðja ólíka herbergið).

Svörun (E2): `damage_blocked` → grár neisti og „Ósæranlegur“ ef veran er teiknuð á
aðallagið (mest einu sinni á `blocked_ms` per veru); `flare_denied` og `special_denied`
úr `handle_input`; lýsi sem breytist um `oil_float_min` eða meira svífur upp frá Sunnu;
meðan Skuggabaldur er á ferli blikkar næsta tunna á kortinu (`Minimap.blink`).
"""

from pygame.math import Vector2

from .. import config, sprites, strings
from ..config import COLORS, PALETTE, PLAYER, UI
from ..entities.props import Npc, RuneStone, Stairs
from ..ui.widgets import play_ui
from ..world.run_context import SEALS_REQUIRED
from . import (G, SEEN_PREFIX, SHADOW_ID, boss_card_id, card_text, enemy_card_id,
               floor_marks, floor_seen_id, low_oil_seen_id)
from .card import GuideCard
from .float_text import FloatTexts

NORMAL, BOSS, URGENT = "normal", "boss", "urgent"
CARD_SOUND = "ui_move"
STAVE_STATE = "StaveChoiceState"        # Rauðskinnuvalið (states/stave_choice.py)
BOLI_ID = "thorgeirsboli"               # hefur _clang (P28): aðeins orðið, enginn neisti
DEBUG_REASON = "debug"                  # F7 og senur: lýsið breytist án tölu við Sunnu
_EPS = 1e-6


def drawn_on_main_layer(target):
    """True ef veran er teiknuð á aðallagið núna (sést og er í ljósi eða sýnd); óupplýst
    vera og Jólakötturinn í myrkri teikna aðeins augu (regla óupplýstra vera)."""
    if getattr(target, "dead", False):
        return False
    seen = getattr(target, "seen", None)
    if callable(seen) and not seen():
        return False
    show = getattr(target, "show_sprite", None)
    if callable(show) and not show():
        return False
    return True


class _Request:
    __slots__ = ("card_id", "kind", "waited_ms")

    def __init__(self, card_id, kind):
        self.card_id = card_id
        self.kind = kind
        self.waited_ms = 0.0


class GuideDirector:
    def __init__(self, run):
        self.run = run
        game = getattr(run, "game", None)
        self.game = game
        self.bus = getattr(game, "events", None)
        assets = getattr(game, "assets", None)
        self.card = GuideCard(assets)
        self.floats = FloatTexts(assets)
        self.queue = []                 # [_Request] venjuleg spjöld og Boss-spjöld
        self.normal_shown = 0           # venjuleg spjöld sem hafa birst í runinu
        self.since_fade_ms = None       # ms frá því síðasta spjald fór að dofna
        self._urgent = None             # (card_id, séð-auðkenni) sem birtist næst
        self._done = set()              # spjöld sem hafa birst eða eru séð (þetta run)
        self._scan_ms = 0.0
        self._dark_ms = None            # ms sem vakandi óvinur hefur verið utan ljóss nærri
        self.player_hits = 0
        self.hits_landed = 0            # högg Sunnu sem hittu (damage_dealt)
        self.rooms = set()              # (hæð, herbergi) sem Sunna hefur gengið inn í
        self._boss_for = None           # Bossinn sem spjald var athugað fyrir (bardaginn)
        self._blocked = {}              # id(veru) → klukka (ms) síðustu svörunar
        self.hint_texts = {}            # takkaábending → textinn sem fór í HUD
        self._move_done = False
        self.clock_ms = 0.0             # rauntími leiðsagnarinnar (update)
        self.shadow_active = False
        self.floor_marks = False        # gólfmerking í þessu runi
        self.marks_baked = 0            # hlutir gólfmerkingar í síðustu floor_image
        self._bake_target = None        # floor_image sem gólfmerkingin fer á í næsta skrefi
        self._floor_seen = None         # g:floor:n: merkt þegar Sunna fer úr upphafsherberginu
        self.closed = False
        self._choose_floor_marks()
        if self.bus is not None:
            self._subscribe(self.bus)

    # ── Líftími ───────────────────────────────────
    def _subscribe(self, bus):
        for event, fn in (
                ("oil_changed", self._on_oil_changed), ("oil_low", self._on_oil_low),
                ("oil_empty", self._on_oil_empty),
                ("shadow_appeared", self._on_shadow_appeared),
                ("shadow_gone", self._on_shadow_gone),
                ("player_hit", self._on_player_hit), ("telegraph_hit", self._on_telegraph_hit),
                ("room_entered", self._on_room_entered), ("room_cleared", self._on_room_cleared),
                ("brazier_changed", self._on_brazier_changed),
                ("flare_used", self._on_flare_used), ("pickup_taken", self._on_pickup_taken),
                ("boss_started", self._on_boss_started),
                ("damage_blocked", self._on_damage_blocked),
                ("damage_dealt", self._on_damage_dealt), ("dash_used", self._on_dash_used),
                ("attack_used", self._on_attack_used), ("barrel_opened", self._on_barrel_opened),
                ("floor_entered", self._on_floor_entered)):
            bus.subscribe(event, fn, owner=self)

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self.bus is not None:
            self.bus.unsubscribe_owner(self)
        self.card.clear()
        self.floats.clear()
        self.queue = []
        minimap = getattr(self.run, "minimap", None)
        if minimap is not None:
            minimap.blink = None

    # ── Vistun og stillingar ──────────────────────
    def _meta(self):
        return getattr(self.game, "meta", None)

    def _is_seen(self, seen_id):
        meta = self._meta()
        return meta is None or meta.hint_seen(seen_id)

    def _mark(self, seen_id):
        meta = self._meta()
        if meta is not None and seen_id is not None:
            meta.mark_hint_seen(seen_id)

    def hints_on(self):
        """Stillingin „Ábendingar“ (V19; sjálfgefið á). Af: aðeins ★-spjöldin."""
        setting = getattr(self.run, "_setting", None)
        return bool(setting("hints", True)) if callable(setting) else True

    # ── Spjöldin ──────────────────────────────────
    def _pending(self, card_id):
        if self.card.card_id == card_id:
            return True
        if self._urgent is not None and self._urgent[0] == card_id:
            return True
        return any(r.card_id == card_id for r in self.queue)

    def request(self, card_id, kind=NORMAL):
        """Biður um spjald (venjulegt eða Boss). Skilar True ef það fór í biðröð."""
        if self.closed or not self.hints_on() or card_id in self._done:
            return False
        if kind == NORMAL and self._is_seen(SEEN_PREFIX + card_id):
            self._done.add(card_id)
            return False
        if self._pending(card_id) or card_text(card_id) is None:
            return False
        if kind == NORMAL:
            if self.normal_shown >= G("card_max"):
                return False
            if sum(1 for r in self.queue if r.kind == NORMAL) >= G("queue_max"):
                return False                # fellur út ómerkt (getur komið aftur)
            self.queue.append(_Request(card_id, kind))
        else:
            self.queue.insert(0, _Request(card_id, kind))
        return True

    def urgent(self, card_id, seen_id):
        """★-spjald: birtist í næstu uppfærslu hvað sem öðru líður."""
        if self.closed:
            return
        self._urgent = (card_id, seen_id)

    def _picture(self, card_id):
        rule = getattr(config, "GUIDE_CARDS", {}).get(card_id)
        if rule is not None:
            return rule["picture"]
        kind, sep, ident = card_id.partition(":")
        if sep and (ident in sprites.SPRITES or ident in sprites.EXTRA_SPRITES):
            return ident
        return None

    def _show(self, card_id, seen_id, kind):
        text = card_text(card_id)
        if text is None:
            return False
        cur = self.card.current
        again = cur is not None and cur.card_id == card_id and cur.fade_ms is None
        if self.card.show(card_id, text["title"], text["line"], self._picture(card_id),
                          urgent=kind == URGENT, kind=kind):
            self.since_fade_ms = 0.0
        self._mark(seen_id)
        if again:
            return True                     # sama spjald sést þegar: helst, ekkert hljóð
        if kind == NORMAL:
            self.normal_shown += 1
            self._done.add(card_id)
        play_ui(self.game, CARD_SOUND)
        return True

    def _pump(self):
        """Næsta spjald ef má: ★ fyrst, svo Boss-spjald, svo venjulegt."""
        if self._urgent is not None:
            card_id, seen_id = self._urgent
            self._urgent = None
            self._show(card_id, seen_id, URGENT)
        if not self.queue:
            return
        head = self.queue[0]
        if head.kind == BOSS:
            cur = self.card.current
            if cur is None or not cur.urgent:
                self.queue.pop(0)
                self._show(head.card_id, SEEN_PREFIX + head.card_id, BOSS)
            return
        if not self.card.idle:
            return
        if self.since_fade_ms is not None and self.since_fade_ms < G("card_gap_ms") - _EPS:
            return
        if self.normal_shown >= G("card_max"):
            self.queue = [r for r in self.queue if r.kind != NORMAL]
            return
        self.queue.pop(0)
        self._show(head.card_id, SEEN_PREFIX + head.card_id, NORMAL)

    def _age_queue(self, ms):
        if not self.queue:
            return
        wait = G("queue_wait_ms")
        for r in self.queue:
            r.waited_ms += ms
        self.queue = [r for r in self.queue if r.kind != NORMAL or r.waited_ms < wait - _EPS]

    # ── Uppfærsla (rauntími, skref 8) ─────────────
    def update(self, dt):
        if self.closed:
            return
        ms = dt * 1000.0
        self.clock_ms += ms
        if self._bake_target is not None:
            self._bake_pending()
        self.floats.update(dt)
        if self.card.update(ms):
            self.since_fade_ms = 0.0
        elif self.since_fade_ms is not None:
            self.since_fade_ms += ms
        self._age_queue(ms)
        self._check_move()
        self._check_stave()
        self._check_boss()
        self._scan_ms -= ms
        if self._scan_ms <= _EPS:
            interval = float(G("scan_ms"))
            self._scan_ms = interval
            self._scan(interval)
        self._update_blink()
        self._pump()

    def _check_move(self):
        if self._move_done:
            return
        if getattr(self.run, "_walked_px", 0.0) >= G("move_done_px"):
            self._move_done = True
            self.dismiss_hint("move")

    def _check_stave(self):
        stack = getattr(self.game, "stack", None)
        top = stack.top if stack is not None else None
        if top is not None and type(top).__name__ == STAVE_STATE:
            self.request("stave")

    def _check_boss(self):
        run = self.run
        boss = getattr(run, "boss", None)
        if boss is None or boss is self._boss_for or not run.ctx.boss_fight:
            return
        if boss.dead or not boss.alive or boss.fsm.state == "intro":
            return
        self._boss_for = boss               # einu sinni í hverjum bardaga
        meta = self._meta()
        if meta is None or meta.meta["bosses_defeated"].get(boss.boss_id, 0) > 0:
            return
        self.request(boss_card_id(boss.boss_id), kind=BOSS)

    def _scan(self, interval):
        run = self.run
        player = getattr(run, "player", None)
        floor = getattr(run, "floor", None)
        if player is None or floor is None or player.dead:
            return
        pos = player.pos
        start = getattr(floor, "start_room", None)
        if self._floor_seen is not None and start is not None \
                and floor.room_at(pos) is not start:
            self._mark(self._floor_seen)    # gólfmerkingin hefur sést í þessu runi
            self._floor_seen = None
        if self._blocked:
            keep = G("blocked_ms")
            self._blocked = {k: t for k, t in self._blocked.items()
                             if self.clock_ms - t < keep}
        if not self.hints_on():
            return
        self._scan_enemies(pos, interval)
        self._scan_props(pos)

    def _scan_enemies(self, pos, interval):
        run = self.run
        dark_r2 = G("dark_px") ** 2
        dark = False
        room = getattr(run, "room", None)
        awake = getattr(run, "_awake", None)
        for e in run.enemies:
            if not e.alive or e.dead or e.enemy_id == SHADOW_ID or e is run.boss \
                    or getattr(e, "boss_id", None) is not None:
                continue
            if drawn_on_main_layer(e):
                self.request(enemy_card_id(e.enemy_id))
            elif (not dark and not e.lit and (e.pos - pos).length_squared() <= dark_r2
                  and (not callable(getattr(e, "seen", None)) or e.seen())
                  and (awake is None or awake(e, room))):
                dark = True
        if dark:
            self._dark_ms = 0.0 if self._dark_ms is None else self._dark_ms + interval
            if self._dark_ms >= G("dark_ms") - _EPS:
                self.request("dark")
        else:
            self._dark_ms = None

    def _scan_props(self, pos):
        r2 = G("prop_px") ** 2
        for prop in self.run.props:
            if not prop.alive:
                continue
            if isinstance(prop, RuneStone):
                card_id = "rune"
            elif isinstance(prop, Stairs):
                card_id = "stairs"
            elif isinstance(prop, Npc) and prop.kind == "merchant":
                card_id = "merchant"
            else:
                continue
            if (prop.pos - pos).length_squared() <= r2:
                self.request(card_id)

    def _update_blink(self):
        """Meðan Skuggabaldur er á ferli: næsta tunna blikkar á kortinu."""
        minimap = getattr(self.run, "minimap", None)
        if minimap is None:
            return
        target = None
        player = getattr(self.run, "player", None)
        if self.shadow_active and player is not None:
            best = None
            for b in self.run.barrels:
                if not b.alive:
                    continue
                d2 = (b.pos - player.pos).length_squared()
                if best is None or d2 < best[0]:
                    best = (d2, b)
            if best is not None:
                target = (best[1].pos.x, best[1].pos.y)
        minimap.blink = target

    # ── Inntak (einu sinni á ramma, úr RunState.handle_input) ──
    def handle_input(self, inp):
        if self.closed:
            return
        if inp.pressed("map"):
            self.dismiss_hint("map")
        player = getattr(self.run, "player", None)
        if player is None or player.dead:
            return
        if inp.pressed("flare"):
            reason = self.flare_denied_reason(player)
            if reason is not None:
                self._emit("flare_denied", reason=reason, cost=player.flare_cost)
        if inp.pressed("secondary"):
            weapon = player.weapon
            if (weapon is not None and hasattr(weapon, "special_cost")
                    and weapon.secondary_cd_ms <= 0
                    and player.lantern.oil < weapon.special_cost()):
                self._emit("special_denied", cost=weapon.special_cost())

    @staticmethod
    def flare_denied_reason(player):
        """"oil" eða "cooldown" ef Q gerir ekkert (of lítið lýsi eða í cooldown), annars
        None. Cooldown sem klárast innan input-buffersins telst ekki neitun (Blossinn
        fer þá af stað um leið)."""
        if player.can_flare() or getattr(player, "hooked", False):
            return None
        lantern = player.lantern
        if lantern.empty or lantern.oil < player.flare_cost:
            return "oil"
        if player.flare_cooldown_ms > PLAYER["input_buffer_ms"]:
            return "cooldown"
        return None

    def _emit(self, event, **data):
        if self.bus is not None:
            self.bus.emit(event, **data)

    # ── Takkaábendingar ───────────────────────────
    def note_hint(self, hint_id, text):
        """RunState._hint: textinn sem fór í HUD (svo dismiss_hint finni hann)."""
        self.hint_texts[hint_id] = text

    def dismiss_hint(self, hint_id):
        text = self.hint_texts.pop(hint_id, None)
        hud = getattr(self.run, "hud", None)
        if text is not None and hud is not None:
            hud.dismiss_hint(text)

    def _hint(self, hint_id, **kwargs):
        hint = getattr(self.run, "_hint", None)
        if callable(hint):
            hint(hint_id, **kwargs)

    # ── Gólfmerking ───────────────────────────────
    def _choose_floor_marks(self):
        run = self.run
        if getattr(run, "test_room", False) or run.ctx.biome_index != 1:
            return
        meta = self._meta()
        if meta is None or not self.hints_on():
            return
        for n in range(1, G("floor_runs") + 1):
            if not meta.hint_seen(floor_seen_id(n)):
                self.floor_marks = True
                self._floor_seen = floor_seen_id(n)
                return

    def bake_floor(self, image):
        """Á eftir addons.bake_floor (run._floor_hooks): gólfmerkingin fer á floor_image
        í fyrstu uppfærslu hæðarinnar (`_bake_pending`), aldrei á floor.surface.

        Frestað um eitt skref svo floor_image sé nákvæmlega gólfið + viðbæturnar þegar
        krókarnir hafa keyrt (tests/test_p01_addons.py, test_p24a_detail.py); fade
        nýrrar hæðar/runs hylur það skref."""
        run = self.run
        floor = getattr(run, "floor", None)
        self.marks_baked = 0
        self._bake_target = None
        if (not self.floor_marks or image is None or floor is None or run.test_room
                or run.ctx.biome_index != 1 or getattr(floor, "start_room", None) is None):
            return False
        self._bake_target = image
        return True

    def _bake_pending(self):
        image, self._bake_target = self._bake_target, None
        run = self.run
        floor = getattr(run, "floor", None)
        if image is None or image is not getattr(run, "floor_image", None) or floor is None:
            return
        assets = getattr(self.game, "assets", None)
        self.marks_baked = floor_marks.bake(image, assets, floor.start_room.center_px())

    # ── Teikning (1280 × 720) ─────────────────────
    def draw(self, surf, cam):
        """Orð og tölur í heiminum, svo spjaldið (undir HUD og Tab-kortinu)."""
        if self.closed:
            return
        self.floats.draw(surf, cam)
        self.card.draw(surf)

    # ── Hlustendur ────────────────────────────────
    def _on_oil_changed(self, oil=None, delta=0.0, reason="", **_):
        if oil is not None:
            if oil < G("oil_below"):
                self.request("oil")
            if oil < G("oil_get_below"):
                self.request("oil_get")
        if reason == DEBUG_REASON or abs(delta) < G("oil_float_min") - _EPS:
            return
        player = getattr(self.run, "player", None)
        if player is None:
            return
        words = strings.GUIDE_WORDS
        text = (words["oil_gain"] if delta > 0 else words["oil_loss"]).format(
            n=int(round(abs(delta))))
        self.floats.spawn(text, Vector2(player.pos), COLORS["focus"])

    def _on_oil_low(self, **_):
        meta = self._meta()
        if meta is None:
            return
        for n in range(1, G("low_oil_times") + 1):
            if not meta.hint_seen(low_oil_seen_id(n)):
                self.urgent("low_oil", low_oil_seen_id(n))
                return

    def _on_oil_empty(self, **_):
        self.urgent("empty", SEEN_PREFIX + "empty")

    def _on_shadow_appeared(self, **_):
        self.shadow_active = True
        self.urgent("shadow", SEEN_PREFIX + "shadow")

    def _on_shadow_gone(self, **_):
        self.shadow_active = False

    def _on_floor_entered(self, **_):
        self.shadow_active = False          # Skuggabaldur fylgir ekki milli hæða
        self._dark_ms = None
        self._blocked = {}

    def _on_player_hit(self, **_):
        self.player_hits += 1
        if self.player_hits >= G("dash_safe_hits"):
            self.request("dash_safe")

    def _on_telegraph_hit(self, **_):
        self.request("telegraph")

    def _on_room_entered(self, room_type=None, index=None, **_):
        self.rooms.add((self.run.ctx.biome_index, index))
        if room_type == "elite":
            self.request("elite")
        if len(self.rooms) >= G("map_rooms"):
            self._hint("map")

    def _on_room_cleared(self, index=None, seals=0, **_):
        floor = getattr(self.run, "floor", None)
        room = next((r for r in getattr(floor, "rooms", ()) if r.index == index), None)
        if room is None or room.type != "combat":
            return
        self.request("gate" if int(seals) >= SEALS_REQUIRED else "seal")

    def _on_brazier_changed(self, lit=False, **_):
        if not lit:
            return
        self.dismiss_hint("brazier")
        self.request("brazier_lit")

    def _on_flare_used(self, **_):
        self.dismiss_hint("flare")
        self.request("flare_what")

    def _on_pickup_taken(self, kind=None, **_):
        if kind == "silver":
            self.request("silver")

    def _on_boss_started(self, **_):
        self._boss_for = None               # nýr bardagi: spjaldið þegar innkoman er búin

    def _on_dash_used(self, **_):
        self.dismiss_hint("dash")

    def _on_barrel_opened(self, **_):
        self.dismiss_hint("barrel")

    def _on_attack_used(self, slot=None, **_):
        if slot == "lmb":
            self.dismiss_hint("attack")
        elif slot == "rmb":
            self.dismiss_hint("secondary")

    def _on_damage_dealt(self, source=None, target=None, **_):
        player = getattr(self.run, "player", None)
        if player is None or source is not player or target is player:
            return
        self.hits_landed += 1
        if self.hits_landed < G("secondary_hits"):
            return
        if player.lantern.oil < G("secondary_min_oil"):
            return
        weapon = player.weapon
        if weapon is None or not hasattr(weapon, "special_cost"):
            return
        self._hint("secondary", cost=round(weapon.special_cost()))

    def _on_damage_blocked(self, target=None, pos=None, **_):
        """Höggið hafði engin áhrif: grár neisti og „Ósæranlegur“, aðeins ef veran er
        teiknuð á aðallagið, mest einu sinni á blocked_ms per veru."""
        if target is None or not drawn_on_main_layer(target):
            return
        key = id(target)
        last = self._blocked.get(key)
        if last is not None and self.clock_ms - last < G("blocked_ms") - _EPS:
            return
        self._blocked[key] = self.clock_ms
        where = Vector2(pos) if pos is not None else Vector2(target.pos)
        particles = getattr(self.run, "particles", None)
        if particles is not None and getattr(target, "enemy_id", None) != BOLI_ID:
            particles.emit("hit", where, count=G("blocked_sparks"), color=PALETTE["s"])
        self.floats.spawn(strings.GUIDE_WORDS["blocked"], where, UI["text_dim"])
