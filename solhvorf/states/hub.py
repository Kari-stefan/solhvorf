"""HubState: baðstofan (kafli 6, 14 og 21).

Lítið herbergi (HUB["size_tiles"], 1 tile af vegg allt í kring) þar sem Sunna
gengur milli Ömmu (spjaldið „Amma prjónar“), vopnakistunnar (spjaldið
„Vopnakistan“) og dyranna út í nóttina (`game.start_run()`). Eldurinn logar
og lýsir herbergið. Ekki overlay; spjöldin eru hluti af HubState.

Sunna gengur og Dash-ar eins og í runi en hefur ekkert vopn, Blossi gerir
ekkert og lýsið brennur ekki (kafli 8: ekki á valskjám). Kaup vistast strax
(`purchase` → Game.save); val á vopni vistast strax (`game.save()`).
"""

import pygame
from pygame.math import Vector2

from .. import strings
from ..config import COLORS, GARMENTS, HUB, LAMP, PALETTE, TILE, UI, WEAPONS, WINDOW
from ..core.camera import Camera
from ..core.input import BUFFERED_ACTIONS
from ..entities.player import Player
from ..entities.props import Brazier, Npc, Prop
from ..render.lighting import LightMap
from ..render.particles import ParticleSystem
from ..ui import layout
from ..ui.layout import HUD as HUD_L, HUD_SPRITE_SCALE, HUD_TEXT_GAP
from ..ui.widgets import (UI_BACK, UI_MOVE, UI_SELECT, draw_panel, draw_text, draw_text_spec,
                          play_ui)
from ..world.floor import T_DOOR, T_FLOOR, Floor
from .base import GameState

LA = layout.AMMA
LW = layout.WEAPON_CHEST
GARMENT_ORDER = tuple(GARMENTS)          # vettlingar, hufa, skor, sokkar, trefill, peysa
WEAPON_ORDER = tuple(WEAPONS)            # atgeir, sax, slongva, stafur
WALL_TILES = 1                           # 1 tile af vegg allt í kring

# ── Útlit baðstofunnar (PALETTE, kafli 15; ekki spilunartölur) ──
HUB_FLOOR = PALETTE["n"]                 # #7A4E2D
HUB_FLOOR2 = PALETTE["N"]                # #4A2F1D
HUB_WALL = PALETTE["T"]                  # #9A7848
HUB_EDGE = PALETTE["N"]
HUB_AMBIENT = (70, 56, 48)               # hlýtt og dimmt
HEARTH_LIGHT_MULT = 1.5                  # eldurinn: radíus eldstæðis × 1.5
HEARTH_FLAME_OFFSET = (0, -7)            # loginn ofan á eldstæðinu (eins og í runi)
LAMP_EMBER_OFFSET = (4, -3)              # lampinn í hendi Sunnu (eins og í runi)
DOOR_FRAME_PX = 2                        # dyrnar í efri veggnum: karmur
DOOR_NIGHT = PALETTE["k"]                # nóttin fyrir utan
DOOR_FRAME = PALETTE["N"]
DOOR_STARS = ((5, 4), (10, 8))           # tvær stjörnur í dyragættinni (px í tile)
DOOR_STAR = PALETTE["s"]
PARTICLE_SEED = 0xBAD5                   # agnir eldsins og lampans
NO_PANEL = None


class HubLook:
    """Litir baðstofunnar á sniði Biome (floor_surface og LightMap)."""

    id = "hub"
    floor = HUB_FLOOR
    floor2 = HUB_FLOOR2
    wall = HUB_WALL
    edge = HUB_EDGE
    ambient = HUB_AMBIENT


def tile_center(tile):
    tx, ty = tile
    return Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)


def build_hub_floor():
    """Floor (HUB["size_tiles"]) með gólfi innan í og dyrunum (T_DOOR) í HUB["door"]."""
    w, h = HUB["size_tiles"]
    floor = Floor(w, h)
    floor.fill_rect(WALL_TILES, WALL_TILES, w - 2 * WALL_TILES, h - 2 * WALL_TILES, T_FLOOR)
    dx, dy = HUB["door"]
    floor.tiles[dy][dx] = T_DOOR
    return floor


def amma_row_rect(i):
    """Lína i (0..5) hjá Ömmu: (252, 162 + i × 69), 776 × 60."""
    x, y, w, _ = LA["list"]["rect"]
    pad = LA["row_pad"]
    return pygame.Rect(x + pad, y + LA["row_top"] + i * LA["row_pitch"], w - 2 * pad, LA["row_h"])


def amma_buy_rect(i):
    """Hnappurinn btn_buy í línu i: (880, 172 + i × 69), 140 × 40."""
    x, y, w, h = LA["btn_buy"]["rect"]
    return pygame.Rect(x, y + i * LA["row_pitch"], w, h)


def weapon_row_rect(i):
    """Lína i (0..3) í vopnakistunni: (252, 162 + i × 103), 776 × 85."""
    x, y, w, _ = LW["list"]["rect"]
    pad = LW["row_pad"]
    return pygame.Rect(x + pad, y + pad + i * LW["row_pitch"], w - 2 * pad, LW["row_h"])


class HubProp(Prop):
    """Hlutur í baðstofunni sem má nota með E (vopnakistan, dyrnar)."""

    def __init__(self, pos, prompt_key, on_use=None, sprite=None):
        super().__init__(pos, sprite=sprite)
        self.prompt_key = prompt_key
        self.on_use = on_use

    def interact(self, player):
        if self.on_use is not None:
            self.on_use(self)


class HubState(GameState):
    is_overlay = False

    def __init__(self, game=None):
        super().__init__(game)
        self.floor = None
        self.player = None
        self.camera = None
        self.amma = None
        self.chest = None
        self.door = None
        self.hearth = None
        self.props = []
        self.entities = []
        self.lightmap = None
        self.particles = None
        self.panel = NO_PANEL            # None, "amma" eða "weapons"
        self.focus = 0
        self._mouse = None
        self._dim = None
        self._sprites = {}

    # ── Líftími ───────────────────────────────────
    def enter(self, **kwargs):
        floor = build_hub_floor()
        self.floor = floor
        if self.game is not None:
            self.game.assets.floor_surface(floor, HubLook)
            self._draw_door(floor)
        self.player = Player(tile_center(HUB["player_spawn"]), floor)
        self.player.lantern.drain_mult = 0.0     # lýsið brennur ekki í baðstofunni
        self.amma = Npc(tile_center(HUB["amma"]), kind="amma", on_use=self._open_amma)
        self.chest = HubProp(tile_center(HUB["weapon_chest"]), "weapon_chest",
                             on_use=self._open_weapons, sprite="kista")
        self.door = HubProp(tile_center(HUB["door"]), "door", on_use=self._go_out)
        self.hearth = Brazier(tile_center(HUB["hearth"]), floor, lit=True)
        self.props = [self.amma, self.chest, self.door, self.hearth]
        self.entities = [self.player] + self.props
        self.camera = Camera()
        settings = getattr(self.game, "settings", None)
        if isinstance(settings, dict) and "screen_shake" in settings:
            self.camera.shake_scale = float(settings["screen_shake"])     # kafli 16
        if self.game is not None:
            self.game.events.unsubscribe_owner(self)
            self.game.events.subscribe("settings_changed", self._on_settings_changed,
                                       owner=self)
        self.camera.set_bounds(floor.w * TILE, floor.h * TILE)
        self.camera.follow(self.player.pos)      # herbergið er minna en sýnin: miðjað
        self.camera.snap()
        self.lightmap = LightMap()
        self.particles = ParticleSystem(seed=PARTICLE_SEED)
        self.panel = NO_PANEL
        self.focus = 0
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None
        self._clear_buffer()
        audio = getattr(self.game, "audio", None)
        if audio is not None:
            audio.set_music(None)       # baðstofan er án tónlistar

    def exit(self):
        self._clear_buffer()
        if self.game is not None:
            self.game.events.unsubscribe_owner(self)

    def _on_settings_changed(self, settings=None, **_):
        if settings and self.camera is not None and "screen_shake" in settings:
            self.camera.shake_scale = float(settings["screen_shake"])

    def _clear_buffer(self):
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    @staticmethod
    def _draw_door(floor):
        """Dyrnar út í nóttina: gætt í efri veggnum fyrir ofan dyra-tile-ið."""
        surf = floor.surface
        if surf is None:
            return
        dx, dy = HUB["door"]
        px, py = dx * TILE, (dy - 1) * TILE
        surf.fill(pygame.Color(DOOR_FRAME), (px, py, TILE, TILE))
        f = DOOR_FRAME_PX
        surf.fill(pygame.Color(DOOR_NIGHT), (px + f, py + f, TILE - 2 * f, TILE - f))
        for sx, sy in DOOR_STARS:
            surf.fill(pygame.Color(DOOR_STAR), (px + sx, py + sy, 1, 1))

    # ── Aðgerðir ──────────────────────────────────
    @property
    def meta(self):
        return self.game.meta

    def _open_amma(self, _npc=None):
        self._open_panel("amma")

    def _open_weapons(self, _prop=None):
        self._open_panel("weapons")

    def _open_panel(self, panel):
        self.panel = panel
        self.focus = 0
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None
        player = self.player
        player.move_input = Vector2(0, 0)
        player.prev_pos = Vector2(player.pos)
        self._clear_buffer()

    def close_panel(self):
        self.panel = NO_PANEL
        self._clear_buffer()

    def _go_out(self, _prop=None):
        self.game.start_run()            # hæð 1, nýtt seed, vopnið sem er valið

    def _to_menu(self):
        from .main_menu import MainMenuState
        self.game.fade()
        self.game.stack.switch(MainMenuState(self.game))

    def nearest_prop(self):
        """Næsti hlutur sem má nota innan HUB["interact_radius"] frá Sunnu."""
        best, best_d2 = None, HUB["interact_radius"] ** 2
        pos = self.player.pos
        for prop in self.props:
            if not prop.alive or prop.prompt_key is None:
                continue
            d2 = (prop.pos - pos).length_squared()
            if d2 <= best_d2:
                best, best_d2 = prop, d2
        return best

    def prompt_text(self):
        """[E]-ábendingin fyrir hlutinn sem Sunna stendur við, eða None."""
        if self.panel is not NO_PANEL:
            return None
        prop = self.nearest_prop()
        if prop is None:
            return None
        return strings.PROMPTS.get(prop.prompt_key)

    # ── Spjöld: kaup og val ───────────────────────
    def row_count(self):
        return len(GARMENT_ORDER) if self.panel == "amma" else len(WEAPON_ORDER)

    def buy_garment(self, index):
        """Næsta level flíkur í línu index (meta.buy_garment); False ef ekki hægt."""
        if not (0 <= index < len(GARMENT_ORDER)):
            return False
        return self.meta.buy_garment(GARMENT_ORDER[index])

    def weapon_status(self, wid):
        """"selected", "select", "buy", "poor" (læst, skilyrði uppfyllt, of lítið
        silfur) eða "locked" (skilyrðið ekki uppfyllt)."""
        meta = self.meta
        if meta.weapon_unlocked(wid):
            return "selected" if meta.selected_weapon == wid else "select"
        if not meta.weapon_requirement_met(wid):
            return "locked"
        return "buy" if meta.can_buy_weapon(wid) else "poor"

    def choose_weapon(self, index):
        """Opið vopn: valið; læst vopn sem má kaupa: keypt og valið. Vistast strax."""
        if not (0 <= index < len(WEAPON_ORDER)):
            return False
        wid = WEAPON_ORDER[index]
        meta = self.meta
        if not meta.weapon_unlocked(wid):
            if not meta.buy_weapon(wid):
                return False
        if not meta.select_weapon(wid):
            return False
        self.game.save()
        return True

    def _activate(self, index):
        if self.panel == "amma":
            return self.buy_garment(index)
        return self.choose_weapon(index)

    def _row_rect(self, i):
        return amma_row_rect(i) if self.panel == "amma" else weapon_row_rect(i)

    def _panel_input(self, inp):
        if inp.pressed("pause"):
            play_ui(self.game, UI_BACK)
            self.close_panel()
            return
        n = self.row_count()
        before = self.focus
        if inp.pressed("move_up"):
            self.focus = (self.focus - 1) % n
        if inp.pressed("move_down"):
            self.focus = (self.focus + 1) % n
        mouse = tuple(inp.mouse_pos)
        if self._mouse is not None and mouse != self._mouse:
            for i in range(n):
                if self._row_rect(i).collidepoint(mouse):
                    self.focus = i
                    break
        self._mouse = mouse
        if self.focus != before:
            play_ui(self.game, UI_MOVE)
        if inp.pressed("primary"):
            for i in range(n):
                if self._row_rect(i).collidepoint(mouse):
                    self.focus = i
                    hit = (amma_buy_rect(i).collidepoint(mouse) if self.panel == "amma"
                           else True)
                    if hit:
                        play_ui(self.game, UI_SELECT)
                        self._activate(i)
                    return
        if inp.pressed("confirm"):
            play_ui(self.game, UI_SELECT)
            self._activate(self.focus)

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        if self.panel is not NO_PANEL:
            self._panel_input(inp)
            return
        if inp.pressed("pause"):
            play_ui(self.game, UI_BACK)
            self._to_menu()

    def update(self, dt):
        game = self.game
        player = self.player
        if self.panel is NO_PANEL and game.stack.top is self:
            inp = game.input
            player.move_input = inp.move_vector()
            player.aim = inp.aim_world(self.camera.offset())
            # Ekkert vopn og enginn Blossi í baðstofunni: inntakið gerir ekkert.
            for action in ("primary", "secondary", "flare"):
                inp.consume(action)
            if inp.buffered("dash") and player.can_dash():
                player.dash()
                inp.consume("dash")
            player.target_prop = self.nearest_prop()
            if inp.buffered("interact"):
                inp.consume("interact")
                if player.target_prop is not None:
                    player.interact()
                    if game.stack.top is not self:
                        return                  # dyrnar: runið er byrjað
            if self.panel is NO_PANEL:
                player.update(dt)
        else:
            player.prev_pos = Vector2(player.pos)
        for prop in self.props:
            prop.update(dt)
        self._update_particles(dt)
        game.events.flush()

    def _update_particles(self, dt):
        ps = self.particles
        ps.update(dt)
        p = self.player
        ps.emit_rate("ember", (p.pos.x + LAMP_EMBER_OFFSET[0] * p.facing,
                               p.pos.y + LAMP_EMBER_OFFSET[1]), dt)
        h = self.hearth
        ps.emit_rate("brazier", (h.pos.x + HEARTH_FLAME_OFFSET[0],
                                 h.pos.y + HEARTH_FLAME_OFFSET[1]), dt, key=h)

    # ── Teikning ──────────────────────────────────
    def _collect_lights(self, alpha):
        lm = self.lightmap
        lm.begin(HubLook.ambient)
        p = self.player
        lm.add_light(p.render_pos(alpha), p.lantern.visual_radius(), LAMP["color"], kind="lamp")
        lm.add_light(self.hearth.pos, LAMP["brazier_radius"] * HEARTH_LIGHT_MULT,
                     LAMP["brazier_color"], kind="brazier")

    def draw(self, surf, alpha):
        game = self.game
        self._collect_lights(alpha)
        game.renderer.draw_world(surf, self.floor, self.entities, self.camera, alpha,
                                 lightmap=self.lightmap, particles=self.particles)
        self._draw_silver(surf)
        prompt = self.prompt_text()
        if prompt:
            spec = HUD_L["prompt"]
            draw_text_spec(surf, game.assets, prompt, spec, UI["text"])
        if self.panel == "amma":
            self._draw_amma(surf)
        elif self.panel == "weapons":
            self._draw_weapons(surf)

    def _sprite(self, name, scale):
        key = (name, scale)
        img = self._sprites.get(key)
        if img is None:
            base = self.game.assets.sprite(name)
            img = pygame.transform.scale(base, (base.get_width() * scale,
                                                base.get_height() * scale))
            self._sprites[key] = img
        return img

    def _draw_silver(self, surf):
        """„Silfur: n“ með silfurtákninu á sama stað og HUD-eining 3."""
        spec = HUD_L["silver"]
        rect = pygame.Rect(spec["rect"])
        icon = self._sprite("silfur", HUD_SPRITE_SCALE)
        surf.blit(icon, icon.get_rect(center=rect.center))
        draw_text(surf, self.game.assets, strings.HUB["silver"].format(n=self.meta.silver),
                  (rect.right + HUD_TEXT_GAP, rect.centery), spec["text_size"], UI["text"],
                  "left")

    def _draw_dim(self, surf):
        if self._dim is None:
            self._dim = pygame.Surface(WINDOW, pygame.SRCALPHA)
            self._dim.fill((0, 0, 0, layout.DIM_ALPHA))
        surf.blit(self._dim, (0, 0))

    def _draw_frame(self, surf, L, S):
        assets = self.game.assets
        self._draw_dim(surf)
        draw_text_spec(surf, assets, S["title"], L["title"], UI["text"])
        draw_text_spec(surf, assets, S["silver"].format(n=self.meta.silver), L["silver"],
                       UI["text"])
        draw_panel(surf, L["list"]["rect"])
        draw_text_spec(surf, assets, S["hint"], L["hint"], UI["text_dim"])

    # Amma prjónar
    def _draw_amma(self, surf):
        self._draw_frame(surf, LA, strings.AMMA)
        box = pygame.Rect(LA["amma"]["rect"])
        img = self._sprite("amma", LA["amma"]["sprite_scale"])
        surf.blit(img, img.get_rect(center=box.center))
        for i, gid in enumerate(GARMENT_ORDER):
            self._draw_garment_row(surf, i, gid)

    def _draw_garment_row(self, surf, i, gid):
        assets = self.game.assets
        meta = self.meta
        rect = amma_row_rect(i)
        focused = i == self.focus
        draw_panel(surf, rect, focused=focused)
        n, e = LA["name"], LA["effect"]
        draw_text(surf, assets, strings.GARMENT_NAMES[gid], (rect.x + n["dx"], rect.centery),
                  n["size"], UI["text"], "left")
        draw_text(surf, assets, strings.GARMENT_EFFECTS[gid], (rect.x + e["dx"], rect.centery),
                  e["size"], UI["text_dim"], "left")

        d = LA["dots"]
        level, top = meta.garment_level(gid), meta.garment_max(gid)
        r = d["radius"]
        for k in range(top):
            cx = d["right"] - r - (top - 1 - k) * d["gap"]
            if k < level:
                pygame.draw.circle(surf, pygame.Color(COLORS["focus"]), (cx, rect.centery), r)
            else:
                pygame.draw.circle(surf, pygame.Color(UI["text_dim"]), (cx, rect.centery), r,
                                   d["width"])

        btn = amma_buy_rect(i)
        draw_panel(surf, btn)
        cost = meta.garment_cost(gid)
        if cost is None:
            label, color = strings.AMMA["full"], UI["text_dim"]
        else:
            label = str(cost)
            color = UI["text"] if meta.can_buy_garment(gid) else UI["text_dim"]
        draw_text(surf, assets, label, btn.center, LA["btn_size"], color)

    # Vopnakistan
    def _draw_weapons(self, surf):
        self._draw_frame(surf, LW, strings.WEAPON_CHEST)
        for i, wid in enumerate(WEAPON_ORDER):
            self._draw_weapon_row(surf, i, wid)

    def _draw_weapon_row(self, surf, i, wid):
        assets = self.game.assets
        rect = weapon_row_rect(i)
        draw_panel(surf, rect, focused=i == self.focus)
        ic = LW["icon"]
        iw, ih = ic["size"]
        box = pygame.Rect(rect.x + ic["dx"], rect.centery - ih // 2, iw, ih)
        img = self._sprite("w_" + wid, ic["sprite_scale"])
        surf.blit(img, img.get_rect(center=box.center))
        n, st = LW["name"], LW["style"]
        draw_text(surf, assets, strings.WEAPON_NAMES[wid], (rect.x + n["dx"], rect.y + n["dy"]),
                  n["size"], UI["text"], "left")
        draw_text(surf, assets, strings.WEAPON_STYLES[wid],
                  (rect.x + st["dx"], rect.y + st["dy"]), st["size"], UI["text_dim"], "left")
        text, color = self.weapon_status_text(wid)
        s = LW["status"]
        draw_text(surf, assets, text, (rect.right - s["dx"], rect.y + s["dy"]), s["size"],
                  color, "right")

    def weapon_status_text(self, wid):
        """(texti, litur) hægra megin í línu vopnsins."""
        W = strings.WEAPON_CHEST
        status = self.weapon_status(wid)
        if status == "selected":
            return W["selected"], COLORS["ok"]
        if status == "select":
            return W["select"], UI["text"]
        if status == "locked":
            return strings.WEAPON_REQUIREMENTS[wid], UI["text_dim"]
        cost = str(WEAPONS[wid]["cost"])
        return cost, (UI["text"] if status == "buy" else UI["text_dim"])
