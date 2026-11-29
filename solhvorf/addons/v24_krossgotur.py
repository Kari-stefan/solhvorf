"""Krossgötur (v3 · V24; PLAN-V3.md, pakki V24): stiginn, gjafirnar, kvaðirnar og táknið.

Þegar Sunna notar stigann eftir Boss 1. og 2. hæðar (á eftir rúnavalinu) opnast
`CrossroadsState` (states/crossroads.py) í stað hæðaskiptanna. Viðbótin vefur `on_use`
stigans (`run.stairs()`, athugað í `update`), svo `run.next_floor()`, sem próf og smoke
kalla beint á, skiptir áfram um hæð í einu skrefi. Krossgötur koma aðeins ef vistunin á
minnst eitt lokið run (`world.crossroads.variety_on`; regla fyrsta runs), aldrei eftir
Grýlu (síðasta hæð) og aðeins ef yfirlag má opnast.

Val (`resolve`): spil gefur gjöf og kvöð á NÆSTU hæð (sum áhrif gjafa strax: Hjartagull,
Álfagull, lampinn fylltur, Kefli álfanna); „Þegja til dögunar“ (líka Esc og pop án vals)
gefur +1 líf. Hæðaskiptin fara svo fram (`next_floor`; eftir Kefli álfanna þegar
rúnavalinu er lokað).

Á næstu hæð (`on_floor`): tölur gegnum `modify_stat` (CROSSROADS["…"]["stats"]),
Brothætt (max_hp −2, minnst 2, líf klemmt án player_hit; +2 aftur á hæðinni á eftir, engin
lækning), Eltur (lýsi lækkað í 60), Villuljós (`Minimap.blind`), Álfablað
(`staves.drop_page` við fætur Sunnu), Gustur (eldstæði sem kviknar slokknar 20 000 ms
síðar) og borðinn „Kvöð: {name}. {text}“. Kvöðin hverfur í byrjun hæðarinnar þar á eftir.

Teikning: tákn kvaðarinnar (6 × 6 grid ×2, 12 × 12, á 2 px neti) í CROSSROADS
["curse_icon_pos"] undir galdrastöfunum, með 2 px ramma; ekkert annars.

`order` 100: á eftir galdrastöfunum (72), svo blaðið lifi on_floor þeirra af.
"""

import pygame
from pygame.math import Vector2

from .. import config
from ..config import PLAYER, UI
from ..ui.widgets import mix
from ..world import crossroads as cw
from ..world.biome import BIOME_ORDER
from . import Addon

ICON_SCALE = 2                      # 6 × 6 grid → 12 × 12 á skjá
ICON_FRAME_PX = 2                   # rammi um táknið (2 px net)
ICON_BG = UI["panel"]
ICON_FRAME = mix(UI["line"], UI["text_dim"], 0.6)     # grár rammi (eins og stafirnir, ekki gylltur)
OIL_REASON = "crossroads"           # ástæða lýsisbreytinga (oil_changed)
_EPS_MS = 1e-6


def _cfg():
    """config.CROSSROADS (skráð af efnispakkanum; lesið letilega)."""
    return config.CROSSROADS


class CrossroadsAddon(Addon):
    order = 100

    def __init__(self, run):
        super().__init__(run)
        self.pending = None         # {"floor", "gift", "curse"}: gildir á næstu hæð
        self.active = None          # {"floor", "gift", "curse"}: gildir á þessari hæð
        self.history = []           # [(hæð, gjöf, kvöð)] í runinu; (hæð, None, None) = þögn
        self.state = None           # CrossroadsState sem er opið
        self.opened = 0             # hve oft krossgöturnar hafa opnast í runinu
        self._mods = {}             # stat -> [(aðgerð, gildi)] virku hæðarinnar
        self._hp_cut = 0            # Brothætt: hve mikið var tekið af max_hp
        self._snuff = []            # Gustur: [[eldstæði, ms eftir]]
        self._stairs = None         # stiginn sem var vafinn
        self._advance = None        # upprunalegt on_use stigans (hæðaskiptin)
        self._scan_key = None
        self._icons = {}

    # ── Krókar ────────────────────────────────────
    def on_enter(self):
        bus = self.run.bus
        if bus is not None:
            bus.subscribe("brazier_changed", self._on_brazier_changed, owner=self)

    def on_exit(self):
        bus = self.run.bus
        if bus is not None:
            bus.unsubscribe_owner(self)

    def on_floor(self):
        run = self.run
        self._stairs = None
        self._advance = None
        self._scan_key = None
        self._snuff = []
        if run.test_room or run.floor is None or run.player is None:
            return
        changed = self._end_active()
        entry = self.pending
        if entry is not None and entry["floor"] <= run.ctx.biome_index:
            self.pending = None
            if entry["floor"] == run.ctx.biome_index:
                self._begin(entry)
                changed = True
        if changed:
            run._apply_rune_stats()     # lampinn fær tölur hæðarinnar (drain_mult)

    def modify_stat(self, name, value):
        mods = self._mods
        if not mods:
            return value
        ops = mods.get(name)
        if ops is None:
            return value
        active = self.active
        if active is None or self.run.ctx.biome_index != active["floor"]:
            return value
        for op, amount in ops:
            value = cw.apply_op(value, op, amount)
        return value

    def update(self, dt):
        self._wrap_stairs()
        if self._snuff:
            self._tick_snuff(dt * 1000.0)

    # ── Stiginn ───────────────────────────────────
    def _wrap_stairs(self):
        run = self.run
        if run.test_room or run.floor is None:
            return
        if run.ctx.biome_index >= len(BIOME_ORDER):
            return                      # ekki eftir Grýlu
        key = (id(run.floor), len(run.ctx.bosses_defeated))
        if key == self._scan_key:
            return
        self._scan_key = key
        stairs = run.stairs()
        if stairs is None or stairs is self._stairs:
            return
        self._wrap(stairs)

    def _wrap(self, stairs):
        original = stairs.on_use
        addon = self

        def on_use():
            if addon.enabled() and addon.open():
                return
            if original is not None:
                original()

        self._stairs = stairs
        self._advance = original
        stairs.on_use = on_use

    def enabled(self):
        """False ef varnarhamur (V18) hefur tekið viðbótina úr umferð."""
        return any(a is self for a in getattr(self.run.addons, "addons", ()))

    def can_open(self):
        run = self.run
        game = run.game
        if game is None or run.test_room or run.floor is None:
            return False
        if not cw.variety_on(game):
            return False                # regla fyrsta runs (S16)
        if run.ctx.biome_index >= len(BIOME_ORDER):
            return False                # ekki eftir Grýlu
        if getattr(run, "_pending_next_floor", False) or self.state is not None:
            return False
        return run.can_open_overlay()

    def cards(self):
        """Spil krossgatna hæðarinnar (sama seed og hæð → sömu spil)."""
        run = self.run
        return cw.draw_cards(run.ctx.seed, run.ctx.biome_index, cw.gift_ids(),
                             cw.open_curses(run.game))

    def open(self):
        """Opnar CrossroadsState ef það má; skilar True ef það opnaðist."""
        if not self.can_open():
            return False
        from ..states.crossroads import CrossroadsState
        run = self.run
        state = CrossroadsState(run.game)
        self.state = state
        self.opened += 1
        run.game.stack.push(state, run=run, addon=self, cards=self.cards())
        return True

    # ── Valið ─────────────────────────────────────
    def resolve(self, cards, choice):
        """Niðurstaða krossgatnanna (CrossroadsState.exit kallar einu sinni): `choice` er
        vísir spils eða None („Þegja til dögunar“, Esc, pop án vals). Skilar (gjöf, kvöð)
        eða None."""
        self.state = None
        run = self.run
        player = run.player
        floor = run.ctx.biome_index
        cards = list(cards or ())
        if choice is None or not (0 <= choice < len(cards)):
            self.history.append((floor, None, None))
            if player is not None and not player.dead:
                player.heal(int(_cfg()["silence"]["heal"]))
            self._next_floor()
            return None
        gift, curse = cards[choice]
        self.history.append((floor, gift, curse))
        self.pending = {"floor": floor + 1, "gift": gift, "curse": curse}
        self._gift_now(gift)
        self._next_floor()              # hæðaskiptin bíða þar til yfirlögin eru farin
        if gift == "run":
            run.open_rune_choice(int(_cfg()["gifts"]["run"]["offer"]),
                                 source="crossroads", can_skip=False)
        return gift, curse

    def _next_floor(self):
        advance = self._advance if callable(self._advance) else self.run.next_floor
        advance()

    def _gift_now(self, gift):
        """Áhrif gjafarinnar sem gerast strax (á hæðinni þar sem valið var)."""
        run = self.run
        player = run.player
        cfg = _cfg()["gifts"].get(gift, {})
        if gift == "hjarta" and player is not None:
            before = player.max_hp
            player.max_hp = int(min(PLAYER["hp_cap"], player.max_hp + int(cfg["max_hp"])))
            healed = player.heal(player.max_hp)
            if player.max_hp != before and not healed:
                player._emit("hp_changed", hp=player.hp, max_hp=player.max_hp)
        elif gift == "silfur":
            run.ctx.silver += int(cfg["silver"])
            run._emit("silver_changed", silver=run.ctx.silver)
        elif gift == "lysi" and player is not None:
            lantern = player.lantern
            lantern.gain(lantern.max_oil - lantern.oil, OIL_REASON)

    # ── Næsta hæð ─────────────────────────────────
    def _begin(self, entry):
        run = self.run
        player = run.player
        self.active = entry
        gift, curse = entry["gift"], entry["curse"]
        self._mods = cw.stat_mods(gift, curse)
        curses = _cfg()["curses"]
        if curse == "brothaett":
            cfg = curses["brothaett"]
            new = max(int(cfg["min_max_hp"]), player.max_hp + int(cfg["max_hp"]))
            cut = max(0, player.max_hp - new)
            if cut:
                player.max_hp -= cut
                player.hp = min(player.hp, player.max_hp)
                player._emit("hp_changed", hp=player.hp, max_hp=player.max_hp)
            self._hp_cut = cut
        elif curse == "eltur":
            cap = float(curses["eltur"]["oil_max"])
            lantern = player.lantern
            if lantern.oil > cap:
                lantern.spend(lantern.oil - cap, OIL_REASON)
        elif curse == "villuljos":
            self._set_blind(True)
        if gift == "blad":
            staves = run.addons.get("staves")
            if staves is not None and hasattr(staves, "drop_page"):
                staves.drop_page(Vector2(player.pos))
        hud = run.hud
        if hud is not None and curse is not None:
            hud.banner(cw.banner_text(curse), ms=hud.long_banner_ms())

    def _end_active(self):
        """Kvöð fyrri hæðar hverfur (byrjun hæðarinnar þar á eftir). True ef eitthvað var."""
        active = self.active
        if active is None:
            return False
        player = self.run.player
        if self._hp_cut and player is not None:
            player.max_hp = int(min(PLAYER["hp_cap"], player.max_hp + self._hp_cut))
            player._emit("hp_changed", hp=player.hp, max_hp=player.max_hp)
        self._hp_cut = 0
        if active["curse"] == "villuljos":
            self._set_blind(False)
        self.active = None
        self._mods = {}
        return True

    def _set_blind(self, on):
        minimap = getattr(self.run, "minimap", None)
        if minimap is not None:
            minimap.blind = bool(on)

    def curse(self):
        """Kvöð hæðarinnar (id) eða None."""
        active = self.active
        if active is None or self.run.ctx.biome_index != active["floor"]:
            return None
        return active["curse"]

    # ── Gustur ────────────────────────────────────
    def _on_brazier_changed(self, pos=None, lit=False, **_):
        if self.curse() != "gustur" or pos is None:
            return
        run = self.run
        target = Vector2(pos)
        brazier = next((b for b in run.braziers if b.pos == target), None)
        if brazier is None:
            return
        self._snuff = [item for item in self._snuff if item[0] is not brazier]
        if lit:
            self._snuff.append([brazier, float(_cfg()["curses"]["gustur"]["snuff_ms"])])

    def _tick_snuff(self, ms):
        keep = []
        for item in self._snuff:
            item[1] -= ms
            if item[1] <= _EPS_MS:
                if item[0].lit:
                    item[0].snuff()
            else:
                keep.append(item)
        self._snuff = keep

    # ── Teikning ──────────────────────────────────
    def icon_image(self, curse):
        """Tákn kvaðarinnar með ramma: (12 + 2 × 2) px á hvorn veg (cache)."""
        img = self._icons.get(curse)
        if img is None:
            assets = self.run.game.assets
            base = assets.sprite(cw.icon_name(curse), outline=False)
            w, h = base.get_size()
            big = pygame.transform.scale(base, (w * ICON_SCALE, h * ICON_SCALE))
            f = ICON_FRAME_PX
            img = pygame.Surface((big.get_width() + 2 * f, big.get_height() + 2 * f))
            img.fill(pygame.Color(ICON_FRAME))
            img.fill(pygame.Color(ICON_BG), img.get_rect().inflate(-2 * f, -2 * f))
            img.blit(big, (f, f))
            self._icons[curse] = img
        return img

    def icon_rect(self):
        """Rammi táknsins sjálfs (12 × 12) á skjánum."""
        x, y = _cfg()["curse_icon_pos"]
        return pygame.Rect(x, y, 6 * ICON_SCALE, 6 * ICON_SCALE)

    def draw_screen(self, surf):
        curse = self.curse()
        if curse is None or self.run.test_room or self.run.game is None:
            return
        x, y = _cfg()["curse_icon_pos"]
        surf.blit(self.icon_image(curse), (x - ICON_FRAME_PX, y - ICON_FRAME_PX))


ADDON = CrossroadsAddon
