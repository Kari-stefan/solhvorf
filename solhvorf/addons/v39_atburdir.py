"""V39 · Fimm atburðir og þrír sjaldgæfir fundir: áhrif sem endast (PLAN-V3.md, V39).

`addons/events.py` velur atburðinn, beitir því sem gerist strax og kallar á þessa viðbót
fyrir það sem endist út hæð eða run, eða bíður þess að spjaldið lokist:

- Dys (`kasta`): næstu verðlaun hreinsaðs bardagaherbergis eru örugg: `reward_chance`
  `set` 1,0 (viðbætur koma síðast í `RunState.base_stat`, svo líka á Skammdegi 4) þar til
  `room_cleared` (ekki bölvaður bardagi) hefur komið; þá hefur verðlaunum verið kastað.
- Tilberasmjör (`borda`): einn Tilberi bætist við fyrstu bylgju hvers bardagaherbergis
  hæðarinnar (`doors_locked`), utan budget: `extra = True` og í `director.enemies`, með
  sömu rauðu viðvörun og aðrar verur atburða (EVENTS["spawn_warn_ms"]).
- Nykurinn (`setjast`, ferðin): Sunna flutt á gólf-tile rétt utan við hlið Boss-salarins
  (`ride_target`: ekki í vegg, ekki í Boss-salnum, ekki í óopnuðu leyniherbergi; gangur
  fyrst, svo hreinsað herbergi, svo óséð; aldrei inn í læst herbergi), með fade.
- Gráskinna (`lesa`): val úr galdrastöfum (`StaveChoiceState`, eigin slembiröð stafa).
- Marbendill (`borga`): kortið sýnir kistuherbergið, Elite-herbergið og leyniherbergi
  hæðarinnar (`Minimap.show`).
- Huldufólk (`kyrr`): lestin (sex smáar verur, 8 × 12) gengur hjá í EVENTS_P21 ms; hreyfi
  Sunna sig meira en still_px, ráðist, Dash-i eða noti Blossa slokknar hún. Í lokin opnast
  spjaldið aftur á niðurstöðunni og, hafi hún staðið kyrr, rúnaval (1 rún, ekki hægt að
  sleppa).

Teiknar aðeins meðan lestin gengur (myndir úr cache: engin ný Surface í ramma). Allt slembi
kemur úr eigin slembiröðum atburðanna (aldrei run.rng); rúnavalið sjálft fer um
`run.open_rune_choice` eins og annars staðar.
"""

from pygame.math import Vector2

from ..config import EVENTS_P21, LAMP, TILE
from ..entities.entity import Entity
from ..world import events as ev
from ..world.floor import T_BONES, T_FLOOR, T_ICE
from . import Addon

EVENTS_ADDON = "events"
RIDE_TILES = (T_FLOOR, T_ICE, T_BONES)      # ekki sprunga (hraun) né dyr
RIDE_SEARCH = 3                             # tiles umfram gap í kringum hverjar dyr
LOCKED_STATES = ("active", "cursed")        # læst herbergi (bardagi í gangi)
STAVE_COUNTER = 9039                        # teljari stafaslembiraðar Gráskinnu (ekki blað)
# ── Útlit lestarinnar (ekki spilunartölur) ────────
TRAIN_HALF_W = 110                          # px hvoru megin við hlutinn
TRAIN_GAP = 18                              # px milli vera
TRAIN_DY = (-6, -2, -7, -3, -5, -1)         # lóðrétt hliðrun hverrar veru
TRAIN_STEP_HZ = 5                           # skref í sekúndu (rammaskipti)
TRAIN_GLOW = (70, 140, 230)
TRAIN_GLOW_R = 6
TRAIN_GLOW_LEVEL = 0.8
WALKER_W, WALKER_H = 8, 12
LAMP_DX, LAMP_DY = 6, 4                     # ljósið á stönginni (miðað við efra vinstra horn)


def ride_target(run, gap):
    """(tx, ty) gólf-tile rétt utan við hlið Boss-salarins, eða None. Ekki í vegg (né lokuðu
    hliði), ekki í salnum, ekki í óopnuðu leyniherbergi og aldrei í læstu herbergi
    (bardagi í gangi); gangur gengur fyrir, svo hreinsað herbergi, svo herbergi sem
    hefur ekki sést (liggi dyr salarins beint inn í það). Nálægast dyrunum (minnst `gap`
    tiles frá þeim); jafntefli eftir röð tiles (engin slembiröð)."""
    floor = run.floor
    hall = getattr(floor, "boss_room", None) if floor is not None else None
    if hall is None or not hall.doors:
        return None
    hidden = {tuple(t) for s in (getattr(floor, "secrets", None) or ())
              if not s.opened for t in s.tiles}
    doors = [tuple(t) for door in hall.doors for t in door]
    best = None
    reach = int(gap) + RIDE_SEARCH
    seen = set()
    for dx0, dy0 in doors:
        for ty in range(dy0 - reach, dy0 + reach + 1):
            for tx in range(dx0 - reach, dx0 + reach + 1):
                if (tx, ty) in seen:
                    continue
                seen.add((tx, ty))
                if not floor.in_bounds(tx, ty) or floor.tiles[ty][tx] not in RIDE_TILES:
                    continue
                if floor.is_wall(tx, ty) or (tx, ty) in hidden:
                    continue
                if hall.x - 1 <= tx <= hall.x + hall.w and hall.y - 1 <= ty <= hall.y + hall.h:
                    continue
                room = None
                for r in floor.rooms:
                    if r.contains_tile(tx, ty):
                        room = r
                        break
                if room is not None and room.state in LOCKED_STATES:
                    continue
                d = min(max(abs(tx - a), abs(ty - b)) for a, b in doors)
                if d < gap:
                    continue
                rank = 0 if room is None else (1 if room.state == "cleared" else 2)
                key = (rank, d, ty, tx)
                if best is None or key < best[0]:
                    best = (key, (tx, ty))
    return None if best is None else best[1]


class _BookChoice:
    """Gráskinna: StaveChoiceState kallar á `choose(page, stave_id)`, `t` og `open_state`
    eins og hjá galdrastafaviðbótinni; stafurinn fæst þar (`staves.take`)."""

    def __init__(self, staves, offer, pos):
        self.staves = staves
        self.offer = list(offer)
        self.pos = Vector2(pos)
        self.t = 0.0
        self.open_state = None
        self.taken = None

    def choose(self, page, stave_id):
        if stave_id not in self.offer or self.taken is not None:
            return False
        if not self.staves.take(stave_id):
            return False
        self.taken = stave_id
        announce = getattr(self.staves, "_announce", None)
        if callable(announce):
            announce(stave_id, self.pos)
        return True


class V39Addon(Addon):
    order = 71                          # á eftir events (70)

    def __init__(self, run):
        super().__init__(run)
        self.reward_safe = False        # Dys: næstu verðlaun örugg (út runið, þar til þau falla)
        self.tilberi = None             # (vera, fjöldi) aukatilberi á þessari hæð
        self.train = None               # Huldufólk: lestin á ferð (dict) eða None
        self.result = None              # (hlutur, niðurstaða, ok) bíður þess að spjald opnist
        self.book = None                # _BookChoice Gráskinnu (síðasta val)
        self.t = 0.0

    # ── Krókar ────────────────────────────────────
    def on_enter(self):
        bus = self.run.bus
        if bus is not None:
            bus.subscribe("room_cleared", self._on_room_cleared, owner=self)
            bus.subscribe("doors_locked", self._on_doors_locked, owner=self)
            for name in ("attack_used", "dash_used", "flare_used"):
                bus.subscribe(name, self._on_action, owner=self)

    def on_exit(self):
        bus = self.run.bus
        if bus is not None:
            bus.unsubscribe_owner(self)

    def on_floor(self):
        run = self.run
        self.tilberi = None
        self.train = None
        self.result = None
        minimap = getattr(run, "minimap", None)
        if minimap is not None and hasattr(minimap, "clear_shown"):
            minimap.clear_shown()
        player = run.player
        if player is not None and player.lantern.max_oil != float(LAMP["max_oil"]):
            run._emit("max_oil_changed", max_oil=player.lantern.max_oil)   # HUD á nýrri hæð

    def modify_stat(self, name, value):
        if name == "reward_chance" and self.reward_safe:
            return float(ev.option_cfg("dys", "kasta")["reward_chance"])
        return value

    def update(self, dt):
        self.t += dt
        if self.train is not None:
            self._update_train(dt * 1000.0)
        if self.result is not None:
            self._show_result()

    # ── Dys ───────────────────────────────────────
    def safe_reward(self):
        self.reward_safe = True

    def _on_room_cleared(self, cursed=False, **_):
        if not cursed:
            self.reward_safe = False    # verðlaununum var kastað með reward_chance 1,0

    # ── Tilberasmjör ──────────────────────────────
    def floor_extra(self, enemy_id, count):
        self.tilberi = (enemy_id, int(count))

    def _on_doors_locked(self, index=None, cursed=False, **_):
        run = self.run
        if self.tilberi is None or cursed or run.floor is None:
            return
        room = next((r for r in run.floor.rooms if r.index == index), None)
        events = run.addons.get(EVENTS_ADDON)
        if room is None or room.type != "combat" or events is None or events.rng is None:
            return
        enemy_id, count = self.tilberi
        events._queue_spawn((enemy_id, enemy_id, False, count), Vector2(room.center_px()),
                            extra=True, room=room, join=True)

    # ── Nykurinn ──────────────────────────────────
    def ride(self, fade_ms):
        """Sunna flutt rétt utan við hlið Boss-salarins. Skilar (tx, ty) eða None."""
        run = self.run
        player = run.player
        if player is None or player.dead:
            return None
        gap = int(ev.option_cfg("nykurtjorn", "setjast")["gate_gap_tiles"])
        tile = ride_target(run, gap)
        if tile is None:
            return None
        game = run.game
        if game is not None and getattr(game, "screen", None) is not None:
            game.fade(int(fade_ms))
        pos = Vector2((tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE)
        player.place(pos, run.floor)
        run._last_tile = None
        run._update_sight()
        if run.camera is not None:
            run.camera.follow(player.pos)
            run.camera.snap()
        return tile

    # ── Gráskinna ─────────────────────────────────
    def _staves(self):
        return self.run.addons.get("staves")

    def _stave_offer(self, count):
        from ..world import staves as st
        staves = self._staves()
        if staves is None:
            return []
        run = self.run
        return st.offer(staves.owned, run.ctx.seed, run.ctx.biome_index, STAVE_COUNTER,
                        count=count, allowed=staves.allowed_staves())

    def stave_offer_possible(self):
        """Á Sunna eftir staf sem má bjóða? (True ef galdrastafirnir eru ekki í runinu)."""
        if self._staves() is None:
            return True
        return bool(self._stave_offer(int(ev.option_cfg("graskinna", "lesa")["offer"])))

    def open_staves(self, count):
        run = self.run
        offer = self._stave_offer(count)
        if not offer or not run.can_open_overlay():
            return None
        from ..states.stave_choice import StaveChoiceState
        self.book = _BookChoice(self._staves(), offer, run.player.pos)
        state = StaveChoiceState(run.game)
        run.game.stack.push(state, run=run, addon=self.book, page=None, offer=offer)
        return state

    # ── Marbendill ────────────────────────────────
    def show_rooms(self, kinds):
        run = self.run
        floor = run.floor
        minimap = getattr(run, "minimap", None)
        if floor is None:
            return ()
        rooms = tuple(r.index for r in floor.rooms if r.type in kinds)
        if minimap is not None and hasattr(minimap, "show"):
            minimap.show(floor, rooms, secrets="secret" in kinds)
        return rooms

    # ── Huldufólk ─────────────────────────────────
    def start_train(self, prop):
        player = self.run.player
        if player is None or player.dead:
            return None
        self.train = {"prop": prop, "ms": 0.0, "start": Vector2(player.pos), "failed": False}
        return self.train

    def _on_action(self, **_):
        if self.train is not None:
            self.train["failed"] = True

    def _update_train(self, ms):
        train = self.train
        cfg = EVENTS_P21["huldufolk"]["kyrr"]
        player = self.run.player
        if player is None or player.dead:
            self.train = None
            return
        train["ms"] += ms
        if (player.pos - train["start"]).length() > float(cfg["still_px"]):
            train["failed"] = True
        if train["failed"]:
            self._finish_train(False)
        elif train["ms"] >= float(cfg["ms"]):
            self._finish_train(True)

    def _finish_train(self, ok):
        prop = self.train["prop"]
        self.train = None
        outcome = {"event": "huldufolk", "option": "kyrr",
                   "result": "kyrr_ok" if ok else "kyrr_fail", "n": None, "dig_ms": 0}
        self.result = (prop, outcome, ok)
        self._show_result()

    def _show_result(self):
        """Spjaldið opnast aftur á niðurstöðunni (þegar ekkert annað yfirlag er efst); eftir
        það rúnaval ef Sunna stóð kyrr."""
        run = self.run
        prop, outcome, ok = self.result
        player = run.player
        if player is None or player.dead:
            self.result = None
            return
        events = run.addons.get(EVENTS_ADDON)
        if events is None or run.game is None:
            self.result = None
            if ok:
                self._reward()
            return
        if not run.can_open_overlay():
            return
        self.result = None
        events.open_result(prop, outcome)
        if ok:
            events._later(self._reward)

    def _reward(self):
        run = self.run
        offer = int(EVENTS_P21["huldufolk"]["kyrr"]["offer"])
        if run.game is not None and run.can_open_overlay():
            run.open_rune_choice(offer, source="encounter", can_skip=False)

    def walkers(self):
        """[(x, y, rammi)] veranna í lestinni (heimshnit efra vinstra horns), tómt ef engin."""
        train = self.train
        if train is None:
            return []
        prop = train["prop"]
        cfg = EVENTS_P21["huldufolk"]["kyrr"]
        n = int(cfg["walkers"])
        p = min(1.0, train["ms"] / float(cfg["ms"]))
        span = 2 * TRAIN_HALF_W + n * TRAIN_GAP
        x0 = prop.pos.x - TRAIN_HALF_W
        frame = int(train["ms"] / 1000.0 * TRAIN_STEP_HZ) % 2
        out = []
        for i in range(n):
            x = x0 + span * p - i * TRAIN_GAP
            if not (x0 <= x <= prop.pos.x + TRAIN_HALF_W):
                continue
            y = prop.pos.y - WALKER_H + TRAIN_DY[i % len(TRAIN_DY)]
            out.append((x - WALKER_W / 2, y, (frame + i) % 2))
        return out

    # ── Teikning ──────────────────────────────────
    def draw_over(self, surf, cam, alpha):
        if self.train is None or Entity.assets is None:
            return
        events = self.run.addons.get(EVENTS_ADDON)
        for x, y, frame in self.walkers():
            if events is not None and not events.tile_visible((x + WALKER_W / 2, y + WALKER_H)):
                continue
            img = Entity.assets.sprite(f"v39_huldu_{frame}")
            surf.blit(img, (round(x - cam[0]) - 1, round(y - cam[1]) - 1))

    def draw_emissive(self, surf, cam, alpha):
        if self.train is None or Entity.assets is None:
            return
        events = self.run.addons.get(EVENTS_ADDON)
        if events is None:
            return
        glow = events.glow_image(TRAIN_GLOW, TRAIN_GLOW_R, TRAIN_GLOW_LEVEL)
        for x, y, frame in self.walkers():
            if not events.tile_visible((x + WALKER_W / 2, y + WALKER_H)):
                continue
            lx = round(x - cam[0]) + LAMP_DX + frame - TRAIN_GLOW_R
            ly = round(y - cam[1]) + LAMP_DY - TRAIN_GLOW_R
            events.blit_clipped(surf, glow, (lx, ly), cam)
            img = Entity.assets.sprite(f"v39_huldu_{frame}", eyes=True)
            events.blit_clipped(surf, img, (round(x - cam[0]) - 1, round(y - cam[1]) - 1), cam)


ADDON = V39Addon
