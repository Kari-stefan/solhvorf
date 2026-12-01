"""SettingsState: stillingar (kafli 14, „Aðrir skjáir“; kafli 21 og 25).

Overlay í listaramma Ömmu: níu línur, 46 px hver (þrír sleðar fyrir hljóðstyrk,
fimm rofar og sleði fyrir screen shake). Hver breyting er skrifuð strax í
save_data["settings"], Game.apply_settings() beitir henni og Game.save() vistar;
vistað er aftur þegar skjánum er lokað (kafli 21).

Útlit (áfangi 2 · P25): titill með bjarma og skrautlínu; hver lína hefur
táknmynd vinstra megin við heitið (hátalari, hljóðbrella, nóta, þögn, skjár,
VSync, sverð, mælir, hjarta sem hristist), dauf skilrúm skipta listanum í hópa
(hljóð · skjár · leikur) og hægra megin við listann er lítil LIFANDI forskoðun
sem fylgir línunni í fókus: hljóðbylgja sem stækkar með sleðanum, nótur, skjár í
glugga eða fullum skjá, rifin mynd án VSync, „12“ yfir óvini, FPS-tala og kassi
sem hristist. Línurnar sjálfar (Slider / Toggle: hnit, rofi, braut, gildi) eru
óbreyttar; heitið er aðeins fært til hægri um táknið. Kyrrstætt efni er í einu
lagi; forskoðunin er teiknuð með formum og myndum í cache (ekkert nýtt per ramma).

v3 · V19:
- Flipar (`TabBar` í layout.SETTINGS_TABS): „Almennt“ (línurnar níu, óbreyttar, sömu
  hnit), „Leikur“ (ábendingar, sjálfvirk pása, miðunarkross, þögn utan glugga; neðst
  „Eyða vistun“ aðeins þegar opnað úr aðalvalmynd), „Aðgengi“ (skjáleiftur, skýrari
  viðvaranir, blikk) og „Leiðarvísir“ (regluspjöldin sem hafa birst). Q/E (`tab_prev`,
  `tab_next`) eða smellur skiptir. `tab` er virki flipinn, `rows` línur hans.
  Línur síðari pakka koma úr `config.SETTINGS_ROWS_EXTRA` ({lykill: {"tab", "kind",
  "label"}}).
- `SettingsState(game, context="pause")` úr pásu: engin eyðing vistunar.
- Lokast með Esc, hægri smelli eða „Loka“ (`CloseButton`, layout.LIST_CLOSE).
- Eyðing vistunar: spjald; Enter (eða vinstri músarhnappur á hnappinum) haldið í
  `MENUS["reset_hold_ms"]` (2000 ms), sleppt fyrr: ekkert; Esc / hægri smellur hættir
  við. Svo `game.reset_save()` (stillingarnar haldast) og aðalvalmyndin opnuð upp á nýtt.
- B10: sleðinn Hljóðbrellur spilar `hit`; Tónlist `sting_run` ef það hljóð er til og
  engin tónlist er í gangi, annars `ui_move`.

v3 · V40 (skref 1):
- Fimmti flipinn „Stýring“ (`CONTROLS_TAB`): línur færanlegu aðgerðanna ellefu
  (`config.CONTROLS["rebindable"]`) með tveimur reitum hver og neðst „Sjálfgefnir takkar“.
  W/S velja línu, A/D reit; Enter eða smellur á reit → „Ýttu á takka …“; næsti lykill
  eða músartakki (ekki hjól) bindur (`InputManager.rebind`, víxl við aðra aðgerð), Esc
  hættir við. Fleiri en 9 línur: W/S og hjólið skruna. Breyttar bindingar fara strax í
  `save_data["controls"]["keys"]` (`changed_bindings`) og vistast.
- Skref 2: með stýripinna tengdan (`input.pad_connected`) bætast við Titringur (sleði),
  Miðunaraðstoð (rofi) og Dauðsvæði (sleði 10–40 %) á undan „Sjálfgefnir takkar“;
  `change_pad_setting` skrifar í `save_data["controls"]` og `input.apply_controls`.
"""

import math

import pygame

from .. import config, content, guide, strings
from ..combat import collision
from ..config import COLORS, PALETTE, UI, WINDOW
from ..content.packs.v19_menus import ROW_ICONS as V19_ROW_ICONS
from ..content.packs.v19_menus import SETTINGS_DEFAULTS as V19_DEFAULTS
from ..core.input import BUFFERED_ACTIONS
from ..ui import layout
from ..ui.layout import SETTINGS_ROW
from ..ui.widgets import (PX, UI_BACK, UI_MOVE, UI_SELECT, Button, CloseButton, HoldButton,
                          Slider, TabBar, Toggle, anchored_rect, blit_panel, close_requested,
                          mix, play_ui, settings_tabs_rect)
from .achievements import Chrome, TextCache, diamond, scaled, trimmed, wrap_text
from .base import GameState

content.ensure_loaded()

L = layout.SETTINGS
PERCENT = 100                # sleði 0–100 ↔ stilling 0.0–1.0
MS_PER_S = 1000.0

# (lykill í save_data["settings"], tegund línu) í þeirri röð sem línurnar birtast.
ROWS = (
    ("master_volume", Slider),
    ("sfx_volume", Slider),
    ("music_volume", Slider),
    ("muted", Toggle),
    ("fullscreen", Toggle),
    ("vsync", Toggle),
    ("damage_numbers", Toggle),
    ("show_fps", Toggle),
    ("screen_shake", Slider),
)

# ── V19: flipar og línur þeirra ───────────────────
TAB_IDS = ("almennt", "leikur", "adgengi", "leidarvisir", "styring")    # ── V40 ── Stýring
GUIDE_TAB = "leidarvisir"
CONTROLS_TAB = "styring"                 # ── V40 ──
TAB_ROWS = {
    "almennt": ROWS,
    "leikur": (("hints", Toggle), ("auto_pause", Toggle), ("crosshair", Toggle),
               ("mute_unfocused", Toggle)),
    "adgengi": (("flash", Slider), ("clear_warnings", Toggle), ("telegraph_blink", Toggle)),
    "leidarvisir": (),
    "styring": (),                       # ── V40 ── teiknað sér (_draw_controls)
}
EXTRA_KINDS = {"toggle": Toggle, "slider": Slider}    # config.SETTINGS_ROWS_EXTRA[...]["kind"]
CONTEXT_MENU, CONTEXT_PAUSE = "menu", "pause"
RESET_KEY = "reset_save"     # „Eyða vistun“ neðst á „Leikur“ (aðeins úr aðalvalmynd)
RESET_TAB = "leikur"
RESET_ROW = 8                # neðsta línan í listanum
RESET_BUTTON_W = 320
KEEP_ON_RESET = ("settings", "version", "controls")   # ── V40 ── takkarnir haldast eins og stillingar
# B10: sleðar sem spila sitt eigið hljóð þegar þeim er breytt með A/D
SFX_SLIDER_SOUND = "hit"
MUSIC_SLIDER_SOUND = "sting_run"

# ── P25: tákn, heiti og hópar ─────────────────────
ROW_ICONS = {
    "master_volume": "u_s_heild", "sfx_volume": "u_s_brellur", "music_volume": "u_s_tonlist",
    "muted": "u_s_thogn", "fullscreen": "u_s_skjar", "vsync": "u_s_vsync",
    "damage_numbers": "u_s_tala", "show_fps": "u_s_fps", "screen_shake": "u_s_hristingur",
    **V19_ROW_ICONS,
}
ICON_SCALE = 2
ICON_CX = 32                 # miðja táknsins (dx frá vinstri brún línu)
LABEL_DX = 56                # heitið færist úr dx 20 í dx 56 (táknið vinstra megin)
LABEL_FOCUS = COLORS["focus"]
GROUP_ENDS = ("muted", "vsync")          # skilrúm á eftir þessum línum: hljóð · skjár · leikur
DIVIDER_COLOR = mix(UI["line"], COLORS["focus"], 0.25)
DIVIDER_INSET = 24
DIVIDER_ALPHA = 200

# ── P25: forskoðun ────────────────────────────────
PREVIEW_X = 1052
PREVIEW_SIZE = (212, 156)
PREVIEW_PAD = 14
PREVIEW_FOLLOW = 10.0        # hve hratt forskoðunin eltir línuna í fókus (1/s)
POINTER_COLOR = COLORS["focus"]
SKY_TOP = PALETTE["B"]
SKY_BOTTOM = mix(PALETTE["B"], PALETTE["P"], 0.5)
GROUND = PALETTE["K"]
MOUNTAIN = mix(PALETTE["B"], COLORS["bg"], 0.45)
SUN = PALETTE["y"]
MONITOR = PALETTE["G"]
MONITOR_HI = PALETTE["g"]
SCREEN_BG = COLORS["bg"]
BAR_COLOR = COLORS["focus"]
BAR_HI = PALETTE["Y"]
BAR_DIM = mix(UI["line"], UI["panel"], 0.2)
EQ_BARS = 15
EQ_BAR_W = 6
EQ_GAP = 3
RING_COLOR = PALETTE["o"]
NOTE_COLOR = PALETTE["c"]
MUTE_X = UI["danger"]
OK_MARK = UI["ok"]
TEAR_PX = 10
HIT_PERIOD_S = 1.3
HIT_FLASH_S = 0.12
DAMAGE_TEXT = "12"           # forskoðun: tala sem birtist yfir óvini (ekki texti, mynd)
DAMAGE_SIZE = 30
DAMAGE_RISE = 30
FPS_TEXT = "60"
FPS_SIZE = 22
SHAKE_PERIOD_S = 1.1
SHAKE_PX = 9                 # mesta hristing við 100 %
ENEMY_SPRITE = "draugur"
HERO_SPRITE = "sunna"
PREVIEW_SPRITE_SCALE = 3

# ── V19: forskoðun nýju línanna ───────────────────
FLASH_PV_PERIOD_S = 1.4      # skjárinn blikkar einu sinni á lotu …
FLASH_PV_DECAY_S = 0.35      # … og dofnar á þessum tíma
FLASH_PV_ALPHA = 230         # mesta alpha við 100 %
FLASH_PV_COLOR = PALETTE["W"]
PV_FLOOR = mix(COLORS["bg"], PALETTE["K"], 0.6)
PV_RING_R = 20               # radíus viðvörunarhringsins í heims-px (teiknaður ×2)
PV_RING_PERIOD_S = 1.2       # kjarninn vex úr engu í fullan hring á lotu
PV_RING_LEVELS = 12          # stærðarþrep kjarnans (myndir í cache)
# Stíll viðvarana (sömu tölur og combat/collision.py fær í samsetningu V19)
CLEAR_LINE_PX = getattr(collision, "TELEGRAPH_CLEAR_LINE_PX", 2)
CLEAR_CORE_DIM = getattr(collision, "TELEGRAPH_CLEAR_CORE_DIM", 0.5)
CLEAR_INNER = getattr(collision, "TELEGRAPH_CLEAR_INNER", "#FFFFFF")
BASE_LINE_PX = collision.TELEGRAPH_LINE_PX
BASE_CORE_DIM = collision.TELEGRAPH_CORE_DIM

# ── V19: Leiðarvísir ──────────────────────────────
GUIDE_TITLE_SIZE = 22
GUIDE_LINE_SIZE = 16
GUIDE_TITLE_DY = 11          # lóðrétt miðja titils frá efri brún línu
GUIDE_LINE_DY = 30           # lóðrétt miðja línunnar
GUIDE_PIC_BOX = (48, 36)     # mynd ×2 ef hún rúmast hér, annars ×1
GUIDE_BAND = mix(UI["panel"], UI["panel_hi"], 0.55)
GUIDE_EMPTY_SIZE = 22
SCROLL_X = 1048              # skrunstikan hægra megin við rammann (eins og í Tölfræði)
SCROLL_W = 4
SCROLL_TRACK = mix(UI["line"], COLORS["bg"], 0.2)
SCROLL_THUMB = UI["text_dim"]

# ── V19: spjald eyðingar ──────────────────────────
RESET_PANEL = (340, 236, 600, 252)
RESET_TITLE_Y = 278
RESET_TITLE_SIZE = 28
RESET_BODY_Y = 318
RESET_BODY_SIZE = 22
RESET_BODY_LINE_H = 26
RESET_BODY_W = 540
RESET_HOLD = (440, 384, 400, 44)
RESET_HINT_Y = 456
RESET_HINT_SIZE = 18
RESET_DIM_ALPHA = 150
HOLD_KEY, HOLD_MOUSE = "key", "mouse"

# ── V40: flipinn „Stýring“ ────────────────────────
CTRL_EMPTY = "–"             # tómur reitur (tákn, ekki texti)
CTRL_EMPTY_COLOR = UI["text_dim"]
UI_DENY = "ui_deny"          # lykill sem má ekki binda (F11, M, debug)
CTRL_RESET = "reset_controls"            # neðsta línan: „Sjálfgefnir takkar“
PAD_ROWS = ("vibration", "aim_assist", "deadzone")   # skref 2: aðeins með pinna tengdan
PAD_SLIDER_STEP = 5                      # A/D: 5 %
DEADZONE_LIMITS = (0.10, 0.40)           # Dauðsvæði 10–40 %


def row_rect(i):
    """Lína i (0..8): (252, 154 + i × 46), 776 × 40."""
    x, y, w, _ = L["list"]["rect"]
    pad = L["row_pad"]
    return pygame.Rect(x + pad, y + L["row_top"] + i * L["row_pitch"], w - 2 * pad,
                       L["row_h"])


def reset_button_rect():
    """„Eyða vistun“: neðsta línan í listanum, miðjuð (320 × 40)."""
    r = row_rect(RESET_ROW)
    return pygame.Rect(r.centerx - RESET_BUTTON_W // 2, r.y, RESET_BUTTON_W, r.h)


def to_widget(kind, value):
    if kind is Slider:
        return int(round(float(value) * PERCENT))
    return bool(value)


def to_setting(kind, value):
    if kind is Slider:
        return value / PERCENT
    return bool(value)


def preview_target_y(focus, rect=None):
    """Efri brún forskoðunar þegar línan focus er í fókus: miðjuð á línuna, innan listans."""
    lst = pygame.Rect(L["list"]["rect"])
    rect = row_rect(focus) if rect is None else pygame.Rect(rect)
    y = rect.centery - PREVIEW_SIZE[1] // 2
    return max(lst.top, min(lst.bottom - PREVIEW_SIZE[1], y))


def controls_actions():
    """── V40 ── færanlegu aðgerðirnar í röð línanna (config.CONTROLS, annars input.py)."""
    from ..core.input import REBINDABLE
    return tuple(getattr(config, "CONTROLS", {}).get("rebindable", REBINDABLE))


def controls_spec():
    from ..content.packs.v40_controls import CONTROLS_CONFIG
    spec = dict(CONTROLS_CONFIG)
    spec.update(getattr(config, "CONTROLS", {}))
    return spec


def control_cell_rect(row, slot):
    """── V40 ── reitur `slot` (0/1) í línunni `row` (Rect): tveir reitir hægra megin."""
    spec = controls_spec()
    w, h, gap = spec["cell_w"], spec["cell_h"], spec["cell_gap"]
    row = pygame.Rect(row)
    x0 = row.right - spec["cell_right_dx"] - 2 * w - gap
    r = pygame.Rect(x0 + slot * (w + gap), 0, w, h)
    r.centery = row.centery
    return r


def control_reset_rect(row):
    r = pygame.Rect(row)
    w = controls_spec()["reset_w"]
    return pygame.Rect(r.centerx - w // 2, r.y, w, r.h)


def tab_label(tab):
    return strings.SETTINGS["tab_" + tab]


def extra_rows(tab):
    """[(lykill, tegund, heiti)] línur síðari pakka í flipanum `tab`
    (config.SETTINGS_ROWS_EXTRA, í skráningarröð)."""
    out = []
    for key, spec in getattr(config, "SETTINGS_ROWS_EXTRA", {}).items():
        if spec.get("tab") != tab:
            continue
        kind = EXTRA_KINDS.get(spec.get("kind"), Toggle)
        out.append((key, kind, spec.get("label", key)))
    return out


def tab_rows(tab, context=CONTEXT_MENU):
    """[(lykill, tegund, heiti)] flipans `tab`; „Eyða vistun“ (tegund Button) aftast í
    „Leikur“ aðeins úr aðalvalmynd."""
    out = [(key, kind, strings.SETTINGS[key]) for key, kind in TAB_ROWS.get(tab, ())]
    out += extra_rows(tab)
    if tab == RESET_TAB and context == CONTEXT_MENU:
        out.append((RESET_KEY, Button, strings.SETTINGS["reset_button"]))
    return out


def default_value(key):
    """Sjálfgildi stillingar sem gæti vantað í settings (eldri vistun í minni)."""
    if key in V19_DEFAULTS:
        return V19_DEFAULTS[key]
    spec = getattr(config, "SETTINGS_ROWS_EXTRA", {}).get(key, {})
    return 0.0 if spec.get("kind") == "slider" else False


def reset_save_data(game):
    """Hver efsti lykill vistunarinnar nema settings, version og controls (V40) hreinsaður
    Á STAÐNUM úr default_save() (dict .clear() + .update(), listi [:]), svo MetaProgression,
    StatsTracker og AchievementManager haldi tilvísunum sínum; svo vistað.
    Notað ef Game hefur ekki reset_save() (samsetning V19 setur það í game.py)."""
    from ..meta.save import default_save
    fresh = default_save()
    data = game.save_data
    for key, value in fresh.items():
        if key in KEEP_ON_RESET:
            continue
        current = data.get(key)
        if isinstance(current, dict) and isinstance(value, dict):
            current.clear()
            current.update(value)
        elif isinstance(current, list) and isinstance(value, list):
            current[:] = value
        else:
            data[key] = value
    return game.save()


def card_picture(card_id):
    """Mynd regluspjalds (eins og GuideDirector velur hana): GUIDE_CARDS[id]["picture"],
    sprite veru eða Boss (`e:<id>`, `b:<id>`), annars None."""
    from .. import sprites
    rule = getattr(config, "GUIDE_CARDS", {}).get(card_id)
    if rule is not None:
        return rule["picture"]
    _kind, sep, ident = str(card_id).partition(":")
    if sep and (ident in sprites.SPRITES or ident in sprites.EXTRA_SPRITES):
        return ident
    return None


def seen_cards(hints_seen):
    """Auðkenni spjaldanna sem hafa birst, í röð fyrstu birtingar: `g:<id>` í
    meta.hints_seen (`g:low_oil:n` → low_oil); auðkenni án texta (t.d. gólfmerking) sleppt."""
    out = []
    prefix = guide.SEEN_PREFIX
    for entry in hints_seen:
        entry = str(entry)
        if not entry.startswith(prefix):
            continue
        cid = entry[len(prefix):]
        if cid.startswith(guide.LOW_OIL_ID + ":"):
            cid = guide.LOW_OIL_ID
        if cid in out or guide.card_text(cid) is None:
            continue
        out.append(cid)
    return out


def _music_playing(audio):
    return (getattr(audio, "music", None) is not None
            or getattr(audio, "track", None) is not None)


class SettingsState(GameState):
    is_overlay = True

    def __init__(self, game=None, context=CONTEXT_MENU):
        super().__init__(game)
        self.context = context
        self.tab = TAB_IDS[0]
        self.rows = []               # [(lykill, widget)]
        self.focus = 0
        self._mouse = None
        self._drag = None            # Slider sem verið er að draga
        self.age_ms = 0.0
        self.preview_y = float(preview_target_y(0))
        self._chrome = None
        self._texts = None
        self._imgs = {}
        self.tabs = TabBar(settings_tabs_rect(), [tab_label(t) for t in TAB_IDS])
        self.close_button = CloseButton()
        self.guide_scroll = 0
        self._guide_key = None
        self._guide_ids = []
        self._guide_strip = None
        self.reset_open = False
        self.hold = HoldButton(RESET_HOLD, strings.SETTINGS["reset_button"],
                               config.MENUS["reset_hold_ms"])
        self._hold_src = None
        self._reset_dim = None
        # ── V40 ── flipinn „Stýring“
        self.ctrl_focus = 0          # lína (0..10 aðgerðir, 11 „Sjálfgefnir takkar“)
        self.ctrl_slot = 0           # reitur 0/1
        self.ctrl_scroll = 0
        self.capture = None          # (aðgerð, reitur) meðan beðið er eftir takka
        self.ctrl_reset = Button(row_rect(0), "", self.reset_controls)
        self._pad_widgets = {}       # skref 2: sleðar / rofi pinnans

    # ── Líftími ───────────────────────────────────
    def enter(self, context=None, tab=None, **kwargs):
        if context is not None:
            self.context = context
        self._set_tab(tab if tab in TAB_IDS else TAB_IDS[0])
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None
        self.reset_open = False
        self._hold_src = None
        self.hold.release()

    def exit(self):
        self.capture = None                  # ── V40 ──
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    @property
    def settings(self):
        return self.game.settings

    @property
    def widgets(self):
        return [w for _, w in self.rows]

    @property
    def keys(self):
        return [k for k, _ in self.rows]

    @property
    def tab_index(self):
        return TAB_IDS.index(self.tab)

    def _build_rows(self):
        self.rows = []
        for i, (key, kind, label) in enumerate(tab_rows(self.tab, self.context)):
            if kind is Button:
                widget = Button(reset_button_rect(), label, self.open_reset)
            elif kind is Slider:
                widget = Slider(row_rect(i), label)
            else:
                widget = Toggle(row_rect(i), label)
            self.rows.append((key, widget))

    def _set_tab(self, tab):
        self.tab = tab
        self.tabs.index = TAB_IDS.index(tab)
        self._build_rows()
        self.focus = 0
        self._drag = None
        self.guide_scroll = 0
        self.ctrl_focus = self.ctrl_slot = self.ctrl_scroll = 0     # ── V40 ──
        self.capture = None
        if self.game is not None:
            self._sync()
        self.preview_y = float(self._preview_target())

    def switch_tab(self, direction):
        """Q/E: flipinn á undan / eftir (í hring)."""
        i = (self.tab_index + direction) % len(TAB_IDS)
        self._set_tab(TAB_IDS[i])
        play_ui(self.game, UI_MOVE)

    def _is_setting(self, widget):
        return isinstance(widget, (Slider, Toggle))

    def _sync(self):
        """Widgetin fylgja vistuninni (t.d. ef M eða F11 breytti stillingu)."""
        settings = self.settings
        for i, (key, widget) in enumerate(self.rows):
            if self._is_setting(widget):
                value = to_widget(type(widget), settings.get(key, default_value(key)))
                if isinstance(widget, Slider):
                    if widget is not self._drag:
                        widget.set(value)
                else:
                    widget.value = value
            widget.focused = i == self.focus

    # ── Breytingar ────────────────────────────────
    def commit(self, index):
        """Gildi línu index skrifað í stillingarnar, beitt strax og vistað strax."""
        key, widget = self.rows[index]
        if not self._is_setting(widget):
            return False
        value = to_setting(type(widget), widget.value)
        if self.settings.get(key) == value:
            return False
        self.settings[key] = value
        self.game.apply_settings()
        self.game.save()
        return True

    def change(self, index, direction):
        """A/D (direction −1/+1): sleði um eitt skref, rofi víxlast."""
        _, widget = self.rows[index]
        if isinstance(widget, Slider):
            widget.adjust(direction)
        elif isinstance(widget, Toggle):
            widget.toggle()
        else:
            return False
        return self.commit(index)

    def _slider_sound(self, key):
        """B10: Hljóðbrellur → hit; Tónlist → sting_run ef það er til og engin tónlist
        er í gangi; annars ui_move."""
        if key == "sfx_volume":
            return SFX_SLIDER_SOUND
        if key == "music_volume":
            audio = getattr(self.game, "audio", None)
            if (audio is not None and MUSIC_SLIDER_SOUND in getattr(audio, "sounds", {})
                    and not _music_playing(audio)):
                return MUSIC_SLIDER_SOUND
        return UI_MOVE

    def _change_with_sound(self, index, direction):
        """A/D eða Enter: rofi → ui_select; sleði sem breytist → ui_move (B10: sjá
        _slider_sound)."""
        key, widget = self.rows[index]
        if not self._is_setting(widget):
            return False
        is_toggle = isinstance(widget, Toggle)
        changed = self.change(index, direction)
        if is_toggle:
            play_ui(self.game, UI_SELECT)
        elif changed:
            play_ui(self.game, self._slider_sound(key))
        return changed

    def close(self):
        self._drag = None
        self.game.save()             # kafli 21: vistast þegar skjánum er lokað
        self.game.stack.pop()

    # ── Eyðing vistunar ───────────────────────────
    def open_reset(self):
        if self.context != CONTEXT_MENU:
            return
        self.reset_open = True
        self._hold_src = None
        self.hold.done = False
        self.hold.release()

    def cancel_reset(self):
        self.reset_open = False
        self._hold_src = None
        self.hold.release()

    def _do_reset(self):
        game = self.game
        reset = getattr(game, "reset_save", None)
        if callable(reset):
            reset()
        else:
            reset_save_data(game)
        play_ui(game, UI_SELECT)
        self.reset_open = False
        from .main_menu import MainMenuState
        game.fade()
        game.stack.clear()
        game.stack.push(MainMenuState(game))

    def _reset_input(self, inp):
        mouse = tuple(inp.mouse_pos)
        self.hold.focused = self.hold.hit(mouse) or self._hold_src == HOLD_KEY
        if inp.pressed("pause") or inp.pressed("secondary"):
            play_ui(self.game, UI_BACK)
            self.cancel_reset()
            return
        if self._hold_src is None:
            if inp.pressed("confirm"):
                self._hold_src = HOLD_KEY
            elif inp.pressed("primary") and self.hold.hit(mouse):
                self._hold_src = HOLD_MOUSE

    def _holding(self):
        inp = self.game.input
        if self._hold_src == HOLD_KEY:
            return inp.held("confirm")
        if self._hold_src == HOLD_MOUSE:
            return inp.held("primary") and self.hold.hit(inp.mouse_pos)
        return False

    # ── Inntak ────────────────────────────────────
    def handle_input(self, inp):
        if self.reset_open:
            self._reset_input(inp)
            return
        if self.capture is not None:         # ── V40 ── tekur næsta takka
            self._capture_input(inp)
            self._mouse = tuple(inp.mouse_pos)
            return
        mouse = tuple(inp.mouse_pos)
        self.close_button.hover(mouse)
        self.tabs.hover = self.tabs.hit(mouse)
        if inp.pressed("pause") or close_requested(inp, self.close_button):
            play_ui(self.game, UI_BACK)
            self.close()
            return
        if inp.pressed("tab_prev"):
            self.switch_tab(-1)
        elif inp.pressed("tab_next"):
            self.switch_tab(1)
        elif inp.pressed("primary") and self.tabs.hover >= 0 and self._drag is None:
            if self.tabs.hover != self.tab_index:
                self._set_tab(TAB_IDS[self.tabs.hover])
                play_ui(self.game, UI_MOVE)
            self._mouse = mouse
            return
        if self.tab == GUIDE_TAB:
            self._guide_input(inp)
            self._mouse = mouse
            return
        if self.tab == CONTROLS_TAB:         # ── V40 ──
            self._controls_input(inp, mouse)
            self._mouse = mouse
            return
        self._rows_input(inp, mouse)

    def _rows_input(self, inp, mouse):
        self._sync()
        n = len(self.rows)
        if n == 0:
            self._mouse = mouse
            return
        before = self.focus
        if inp.pressed("move_up"):
            self.focus = (self.focus - 1) % n
        if inp.pressed("move_down"):
            self.focus = (self.focus + 1) % n

        if self._mouse is not None and mouse != self._mouse and self._drag is None:
            for i, (_, widget) in enumerate(self.rows):
                if widget.rect.collidepoint(mouse):
                    self.focus = i
                    break
        self._mouse = mouse
        if self.focus != before:
            play_ui(self.game, UI_MOVE)

        if inp.pressed("primary"):
            for i, (_, widget) in enumerate(self.rows):
                if not widget.rect.collidepoint(mouse):
                    continue
                self.focus = i
                if isinstance(widget, Toggle):
                    play_ui(self.game, UI_SELECT)
                    widget.toggle()
                    self.commit(i)
                elif isinstance(widget, Slider):
                    if widget.hit_track(mouse):
                        self._drag = widget
                        widget.set_from_x(mouse[0])
                        self.commit(i)
                else:
                    play_ui(self.game, UI_SELECT)
                    widget.activate()
                break
        elif self._drag is not None:
            if inp.held("primary"):
                self._drag.set_from_x(mouse[0])
                self.commit(self.widgets.index(self._drag))
            else:
                self._drag = None

        if self.reset_open:
            return
        if inp.pressed("move_left"):
            self._change_with_sound(self.focus, -1)
        if inp.pressed("move_right"):
            self._change_with_sound(self.focus, 1)
        if inp.pressed("confirm"):
            widget = self.rows[self.focus][1]
            if isinstance(widget, Toggle):
                self._change_with_sound(self.focus, 1)
            elif isinstance(widget, Button):
                play_ui(self.game, UI_SELECT)
                widget.activate()
        for i, (_, widget) in enumerate(self.rows):
            widget.focused = i == self.focus

    def update(self, dt):
        """Klukka forskoðunar, forskoðunin eltir línuna í fókus og haldið á „Eyða vistun“."""
        self.age_ms += dt * MS_PER_S
        if self.reset_open:
            if self._holding():
                if self.hold.hold(dt * MS_PER_S):
                    self._do_reset()
                    return
            elif self._hold_src is not None or self.hold.held_ms > 0:
                self._hold_src = None
                self.hold.release()
        target = self._preview_target() if self.rows else self.preview_y
        k = min(1.0, dt * PREVIEW_FOLLOW)
        self.preview_y += (target - self.preview_y) * k
        if abs(target - self.preview_y) < 0.5:
            self.preview_y = float(target)

    def _preview_target(self):
        if not self.rows or not (0 <= self.focus < len(self.rows)):
            return preview_target_y(0)
        return preview_target_y(self.focus, self.rows[self.focus][1].rect)

    # ── V40: Stýring ──────────────────────────────
    def ctrl_items(self):
        """Línur flipans í röð: aðgerðirnar ellefu, með pinna tengdan Titringur,
        Miðunaraðstoð og Dauðsvæði (skref 2), og neðst „Sjálfgefnir takkar“."""
        items = list(controls_actions())
        if getattr(self.game.input, "pad_connected", False):
            items += list(PAD_ROWS)
        items.append(CTRL_RESET)
        return items

    def ctrl_rows(self):
        """Fjöldi lína á flipanum."""
        return len(self.ctrl_items())

    def ctrl_max_scroll(self):
        return max(0, self.ctrl_rows() - self.guide_visible_rows())

    def _ctrl_show_focus(self):
        vis = self.guide_visible_rows()
        self.ctrl_focus = max(0, min(self.ctrl_rows() - 1, self.ctrl_focus))
        if self.ctrl_focus < self.ctrl_scroll:
            self.ctrl_scroll = self.ctrl_focus
        elif self.ctrl_focus >= self.ctrl_scroll + vis:
            self.ctrl_scroll = self.ctrl_focus - vis + 1
        self.ctrl_scroll = max(0, min(self.ctrl_max_scroll(), self.ctrl_scroll))

    def ctrl_row_rect(self, index):
        """Rammi línu `index` miðað við skrunið, eða None ef hún sést ekki."""
        i = index - self.ctrl_scroll
        if not 0 <= i < self.guide_visible_rows():
            return None
        return row_rect(i)

    def _pad_widget(self, key, rect):
        """Sleði / rofi stillingar pinnans, með gildinu úr save_data["controls"]."""
        w = self._pad_widgets.get(key)
        if w is None:
            label = strings.CONTROLS[key]
            w = Toggle(rect, label) if key == "aim_assist" else Slider(rect, label)
            self._pad_widgets[key] = w
        w.rect = pygame.Rect(rect)
        controls = self._controls_data()
        if key == "aim_assist":
            w.value = bool(controls.get("aim_assist", True))
        else:
            w.set(to_widget(Slider, controls.get(key, 0.0)))
        return w

    def _ctrl_hit(self, pos):
        """(lína, reitur) undir `pos`: reitur 0/1 í línu aðgerðar, -1 annars; None."""
        items = self.ctrl_items()
        for index, item in enumerate(items):
            r = self.ctrl_row_rect(index)
            if r is None:
                continue
            if item == CTRL_RESET:
                if control_reset_rect(r).collidepoint(pos):
                    return index, -1
                continue
            if item in PAD_ROWS:
                if r.collidepoint(pos):
                    return index, -1
                continue
            for slot in range(2):
                if control_cell_rect(r, slot).collidepoint(pos):
                    return index, slot
        return None

    def start_capture(self, index=None, slot=None):
        """Reiturinn bíður eftir takka („Ýttu á takka …“)."""
        items = self.ctrl_items()
        index = self.ctrl_focus if index is None else index
        slot = self.ctrl_slot if slot is None else slot
        if not 0 <= index < len(items) or items[index] not in controls_actions():
            return False
        self.ctrl_focus, self.ctrl_slot = index, slot
        self._ctrl_show_focus()
        self.capture = (items[index], slot)
        play_ui(self.game, UI_SELECT)
        return True

    def cancel_capture(self):
        self.capture = None

    def _capture_input(self, inp):
        """Næsti lykill eða músartakki (ekki hjól) bindur; Esc hættir við."""
        action, slot = self.capture
        for name in inp.typed_keys(mouse=True):
            if name == "escape":
                play_ui(self.game, UI_BACK)
                self.capture = None
                return
            if inp.rebind(action, name, slot):
                self.capture = None
                play_ui(self.game, UI_SELECT)
                self.save_controls()
                return
            play_ui(self.game, UI_DENY)

    def _controls_data(self):
        data = self.game.save_data
        controls = data.get("controls")
        if not isinstance(controls, dict):
            from ..content.packs.v40_controls import clamp_controls
            controls = data["controls"] = clamp_controls(None)
        return controls

    def save_controls(self):
        """Breyttar bindingar í save_data["controls"]["keys"] og vistað."""
        game = self.game
        self._controls_data()["keys"] = game.input.changed_bindings()
        game.save()

    def reset_controls(self):
        """„Sjálfgefnir takkar“: allar færanlegar aðgerðir fá sjálfgefna lykla."""
        self.capture = None
        self.game.input.reset_bindings()
        self.save_controls()

    def change_pad_setting(self, key, direction=0, value=None):
        """Titringur / Dauðsvæði (sleði, skref 5 %; Dauðsvæði 10–40 %) eða Miðunaraðstoð
        (rofi): skrifað í save_data["controls"], beitt á inntakið og vistað."""
        controls = self._controls_data()
        if key == "aim_assist":
            controls[key] = (not bool(controls.get(key, True))) if value is None else bool(value)
        else:
            step = PAD_SLIDER_STEP / PERCENT
            v = float(controls.get(key, 0.0)) if value is None else float(value)
            if value is None:
                v += step * (1 if direction > 0 else -1)
            lo, hi = (0.0, 1.0) if key == "vibration" else DEADZONE_LIMITS
            controls[key] = round(max(lo, min(hi, v)), 2)
        inp = self.game.input
        if hasattr(inp, "apply_controls"):
            inp.apply_controls(controls)
        self.game.save()
        return controls[key]

    def _controls_input(self, inp, mouse):
        items = self.ctrl_items()
        n = len(items)
        before = (self.ctrl_focus, self.ctrl_slot)
        if inp.pressed("move_up"):
            self.ctrl_focus = (self.ctrl_focus - 1) % n
        if inp.pressed("move_down"):
            self.ctrl_focus = (self.ctrl_focus + 1) % n
        self.ctrl_focus = min(self.ctrl_focus, n - 1)
        item = items[self.ctrl_focus]
        if item in PAD_ROWS:
            if inp.pressed("move_left"):
                self.change_pad_setting(item, -1)
                play_ui(self.game, UI_MOVE)
            if inp.pressed("move_right"):
                self.change_pad_setting(item, 1)
                play_ui(self.game, UI_MOVE)
        elif item != CTRL_RESET:
            if inp.pressed("move_left"):
                self.ctrl_slot = 0
            if inp.pressed("move_right"):
                self.ctrl_slot = 1
        if (self.ctrl_focus, self.ctrl_slot) != before:
            self._ctrl_show_focus()
        wheel = getattr(inp, "wheel", 0)
        if wheel:
            self.ctrl_scroll = max(0, min(self.ctrl_max_scroll(),
                                          self.ctrl_scroll - wheel * config.MENUS["wheel_lines"]))
        hit = self._ctrl_hit(mouse)
        if hit is not None and self._mouse is not None and mouse != self._mouse:
            self.ctrl_focus = hit[0]
            if hit[1] >= 0:
                self.ctrl_slot = hit[1]
        if (self.ctrl_focus, self.ctrl_slot) != before:
            play_ui(self.game, UI_MOVE)
        if inp.pressed("primary") and hit is not None:
            index, slot = hit
            item = items[index]
            if item == CTRL_RESET:
                play_ui(self.game, UI_SELECT)
                self.reset_controls()
            elif item == "aim_assist":
                play_ui(self.game, UI_SELECT)
                self.change_pad_setting(item)
            elif item in PAD_ROWS:
                w = self._pad_widget(item, self.ctrl_row_rect(index))
                if w.hit_track(mouse):
                    w.set_from_x(mouse[0])
                    self.change_pad_setting(item, value=w.value / PERCENT)
            else:
                self.start_capture(index, slot)
            return
        if inp.pressed("confirm"):
            item = items[self.ctrl_focus]
            if item == CTRL_RESET:
                play_ui(self.game, UI_SELECT)
                self.reset_controls()
            elif item == "aim_assist":
                play_ui(self.game, UI_SELECT)
                self.change_pad_setting(item)
            elif item not in PAD_ROWS:
                self.start_capture()

    def _draw_controls(self, surf):
        assets = self.game.assets
        spec = controls_spec()
        items = self.ctrl_items()
        names = self.game.input.bindings()
        texts = self._texts
        C = strings.CONTROLS
        from ..ui import keylabels
        for index, item in enumerate(items):
            r = self.ctrl_row_rect(index)
            if r is None:
                continue
            focused_row = index == self.ctrl_focus
            if item == CTRL_RESET:
                b = self.ctrl_reset
                b.rect = control_reset_rect(r)
                b.label = C["reset"]
                b.focused = focused_row
                b.draw(surf, assets)
                continue
            if item in PAD_ROWS:
                w = self._pad_widget(item, r)
                w.focused = focused_row
                w.draw(surf, assets)
                continue
            action = item
            blit_panel(surf, r, "normal")
            color = LABEL_FOCUS if focused_row else UI["text"]
            img = texts.get(C["action_" + action], spec["label_size"], color)
            surf.blit(img, anchored_rect(img.get_size(), (r.x + spec["label_dx"], r.centery),
                                         "left"))
            keys = names.get(action, [])
            for slot in range(2):
                cell = control_cell_rect(r, slot)
                focused = focused_row and slot == self.ctrl_slot
                blit_panel(surf, cell, "focus" if focused else "normal")
                if self.capture == (action, slot):
                    text, tcolor = C["press_key"], UI["focus"]
                elif slot < len(keys):
                    text = keylabels.key_label(keys[slot], long=True)
                    tcolor = UI["focus"] if focused else UI["text"]
                else:
                    text, tcolor = CTRL_EMPTY, CTRL_EMPTY_COLOR
                img = texts.get(text, spec["cell_text_size"], tcolor)
                surf.blit(img, anchored_rect(img.get_size(), cell.center))
        total, vis = len(items), self.guide_visible_rows()
        if total > vis:
            lst = pygame.Rect(L["list"]["rect"])
            track = pygame.Rect(SCROLL_X, lst.y + PX, SCROLL_W, lst.h - 2 * PX)
            h = max(3 * PX, int(round(track.h * vis / total)))
            y = track.y + int(round((track.h - h) * self.ctrl_scroll
                                    / max(1, self.ctrl_max_scroll())))
            surf.fill(pygame.Color(SCROLL_TRACK), track)
            surf.fill(pygame.Color(SCROLL_THUMB), (track.x, y, track.w, h))

    # ── Leiðarvísir ───────────────────────────────
    def guide_ids(self):
        """Spjöldin sem hafa birst (seen_cards), endurreiknuð aðeins ef hints_seen breytist."""
        seen = self.game.meta.meta.get("hints_seen", [])
        key = tuple(seen)
        if key != self._guide_key:
            self._guide_key = key
            self._guide_ids = seen_cards(seen)
            self._guide_strip = None
            self.guide_scroll = min(self.guide_scroll, self.guide_max_scroll())
        return self._guide_ids

    @staticmethod
    def guide_visible_rows():
        return L["list"]["rect"][3] // L["row_pitch"]

    def guide_max_scroll(self):
        return max(0, len(self._guide_ids) - self.guide_visible_rows())

    def guide_scroll_by(self, n):
        self.guide_ids()
        before = self.guide_scroll
        self.guide_scroll = max(0, min(self.guide_max_scroll(), self.guide_scroll + n))
        return self.guide_scroll != before

    def _guide_input(self, inp):
        moved = False
        if inp.pressed("move_up"):
            moved = self.guide_scroll_by(-1) or moved
        if inp.pressed("move_down"):
            moved = self.guide_scroll_by(1) or moved
        wheel = getattr(inp, "wheel", 0)
        if wheel:
            moved = self.guide_scroll_by(-wheel * config.MENUS["wheel_lines"]) or moved
        if moved:
            play_ui(self.game, UI_MOVE)

    def _picture(self, card_id):
        key = ("guide_pic", card_id)
        if key in self._imgs:
            return self._imgs[key]
        pic = guide.card.picture_image(self.game.assets, card_picture(card_id))
        if pic is not None and card_picture(card_id) != "ring":
            bw, bh = GUIDE_PIC_BOX
            pic = trimmed(pic)
            if pic.get_width() * 2 <= bw and pic.get_height() * 2 <= bh:
                pic = scaled(pic, 2)
        self._imgs[key] = pic
        return pic

    def _build_guide_strip(self):
        ids = self._guide_ids
        pitch = L["row_pitch"]
        w = row_rect(0).w
        strip = pygame.Surface((w, max(1, len(ids)) * pitch))
        strip.fill(pygame.Color(UI["panel"]))
        assets = self.game.assets
        for i, cid in enumerate(ids):
            top = i * pitch
            if i % 2 == 0:
                strip.fill(pygame.Color(GUIDE_BAND), (0, top, w, L["row_h"]))
            pic = self._picture(cid)
            if pic is not None:
                strip.blit(pic, pic.get_rect(center=(ICON_CX, top + L["row_h"] // 2)))
            text = guide.card_text(cid)
            title = assets.font(GUIDE_TITLE_SIZE).render(text["title"], True,
                                                         pygame.Color(UI["focus"]))
            strip.blit(title, anchored_rect(title.get_size(), (LABEL_DX, top + GUIDE_TITLE_DY),
                                            "left"))
            line = assets.font(GUIDE_LINE_SIZE).render(text["line"], True,
                                                       pygame.Color(UI["text"]))
            strip.blit(line, anchored_rect(line.get_size(), (LABEL_DX, top + GUIDE_LINE_DY),
                                           "left"))
        self._guide_strip = strip

    def _draw_guide(self, surf):
        ids = self.guide_ids()
        if not ids:
            lst = pygame.Rect(L["list"]["rect"])
            img = self._texts.get(strings.SETTINGS["guide_empty"], GUIDE_EMPTY_SIZE,
                                  UI["text_dim"])
            surf.blit(img, anchored_rect(img.get_size(), lst.center))
            return
        if self._guide_strip is None:
            self._build_guide_strip()
        pitch = L["row_pitch"]
        rows = min(self.guide_visible_rows(), len(ids) - self.guide_scroll)
        top = row_rect(0)
        area = pygame.Rect(0, self.guide_scroll * pitch, top.w, rows * pitch - (pitch - L["row_h"]))
        surf.blit(self._guide_strip, top.topleft, area)
        total, vis = len(ids), self.guide_visible_rows()
        if total > vis:
            lst = pygame.Rect(L["list"]["rect"])
            track = pygame.Rect(SCROLL_X, lst.y + PX, SCROLL_W, lst.h - 2 * PX)
            h = max(3 * PX, int(round(track.h * vis / total)))
            y = track.y + int(round((track.h - h) * self.guide_scroll
                                    / max(1, self.guide_max_scroll())))
            surf.fill(pygame.Color(SCROLL_TRACK), track)
            surf.fill(pygame.Color(SCROLL_THUMB), (track.x, y, track.w, h))

    # ── Cache ─────────────────────────────────────
    def _img(self, name, scale, white=False, outline=True):
        key = (name, scale, white, outline)
        img = self._imgs.get(key)
        if img is None:
            img = scaled(trimmed(self.game.assets.sprite(name, white=white, outline=outline)),
                         scale)
            self._imgs[key] = img
        return img

    def _build_chrome(self):
        assets = self.game.assets
        S = strings.SETTINGS
        self._texts = TextCache(assets)
        # ── V19 (ákvörðun K) ── ábendingalínan nefnir flipana: „[Q/E] flipar“
        self._chrome = Chrome(assets, S["title"], L["title"], S.get("hint_tabs", S["hint"]),
                              L["hint"], layout.LIST_DIM_ALPHA)
        layer = self._chrome.layer
        blit_panel(layer, L["list"]["rect"])
        # Skilrúm milli hópa, í 6 px bilinu milli lína („Almennt“; teiknuð í draw).
        c = pygame.Color(DIVIDER_COLOR)
        self._dividers = []
        for i, (key, _) in enumerate(ROWS):
            if key not in GROUP_ENDS:
                continue
            r = row_rect(i)
            y = r.bottom + (L["row_pitch"] - L["row_h"]) // 2 - 1
            x0, x1 = r.x + DIVIDER_INSET, r.right - DIVIDER_INSET
            cx = (x0 + x1) // 2
            line = pygame.Surface((x1 - x0, PX), pygame.SRCALPHA)
            for x in range(0, x1 - x0, PX):
                d = abs(x0 + x - cx) / ((x1 - x0) / 2)
                line.fill((c.r, c.g, c.b, int(DIVIDER_ALPHA * (1.0 - d) ** 0.6)), (x, 0, PX, PX))
            self._dividers.append((line, (x0, y), (cx, y + 1)))

    def _draw_dividers(self, surf):
        c = pygame.Color(DIVIDER_COLOR)
        for line, pos, mid in self._dividers:
            surf.blit(line, pos)
            diamond(surf, c, mid, 1)

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        if self._chrome is None:
            self._build_chrome()
        assets = self.game.assets
        self._chrome.draw(surf, self.age_ms)
        self.tabs.draw(surf, assets)
        self.close_button.draw(surf, assets)
        if self.tab == GUIDE_TAB:
            self._draw_guide(surf)
        elif self.tab == CONTROLS_TAB:       # ── V40 ──
            self._draw_controls(surf)
        else:
            self._sync()
            if self.tab == TAB_IDS[0]:
                self._draw_dividers(surf)
            self._draw_rows(surf)
            self._draw_preview(surf)
        if self.reset_open:
            self._draw_reset(surf)

    def _draw_rows(self, surf):
        assets = self.game.assets
        spec = SETTINGS_ROW["label"]
        for key, widget in self.rows:
            if not self._is_setting(widget):
                widget.draw(surf, assets)
                continue
            label = widget.label
            widget.label = ""                # heitið er teiknað hér, hægra megin við táknið
            try:
                widget.draw(surf, assets)
            finally:
                widget.label = label
            r = widget.rect
            icon_name = ROW_ICONS.get(key)
            if icon_name is not None:
                icon = self._img(icon_name, ICON_SCALE)
                surf.blit(icon, icon.get_rect(center=(r.x + ICON_CX, r.centery)))
            color = LABEL_FOCUS if widget.focused else UI["text"]
            img = self._texts.get(label, spec["size"], color)
            surf.blit(img, img.get_rect(midleft=(r.x + LABEL_DX, r.centery)))

    def _draw_reset(self, surf):
        if self._reset_dim is None:
            self._reset_dim = pygame.Surface(WINDOW, pygame.SRCALPHA)
            self._reset_dim.fill((0, 0, 0, RESET_DIM_ALPHA))
        surf.blit(self._reset_dim, (0, 0))
        panel = pygame.Rect(RESET_PANEL)
        blit_panel(surf, panel, "focus")
        S = strings.SETTINGS
        texts = self._texts
        img = texts.get(S["reset_title"], RESET_TITLE_SIZE, UI["text"])
        surf.blit(img, anchored_rect(img.get_size(), (panel.centerx, RESET_TITLE_Y)))
        font = self.game.assets.font(RESET_BODY_SIZE)
        for i, line in enumerate(wrap_text(font, S["reset_body"], RESET_BODY_W, 3)):
            img = texts.get(line, RESET_BODY_SIZE, UI["text_dim"])
            surf.blit(img, anchored_rect(img.get_size(),
                                         (panel.centerx, RESET_BODY_Y + i * RESET_BODY_LINE_H)))
        self.hold.draw(surf, self.game.assets)
        img = texts.get(S["reset_hint"], RESET_HINT_SIZE, UI["text_dim"])
        surf.blit(img, anchored_rect(img.get_size(), (panel.centerx, RESET_HINT_Y)))

    # ── Forskoðun ─────────────────────────────────
    def preview_rect(self):
        return pygame.Rect(PREVIEW_X, int(round(self.preview_y)), *PREVIEW_SIZE)

    def _value(self, key):
        for k, w in self.rows:
            if k == key:
                return w.value
        return 0

    def _draw_preview(self, surf):
        if not self.rows or not (0 <= self.focus < len(self.rows)):
            return
        key, widget = self.rows[self.focus]
        if not self._is_setting(widget):
            return                           # „Eyða vistun“: engin forskoðun
        rect = self.preview_rect()
        blit_panel(surf, rect)
        # Bendill frá línunni í fókus að forskoðuninni.
        row = widget.rect
        y = max(rect.top + 10, min(rect.bottom - 10, row.centery))
        pc = pygame.Color(POINTER_COLOR)
        for k in range(4):
            surf.fill(pc, (rect.x - 2 * k * PX - PX, y - k * PX, PX, (2 * k + 1) * PX))
        inner = rect.inflate(-2 * PREVIEW_PAD, -2 * PREVIEW_PAD)
        t = self.age_ms / MS_PER_S
        draw = getattr(self, "_pv_" + key, None)
        if draw is None:
            return                           # nýjar línur án forskoðunar: tómt spjald
        old_clip = surf.get_clip()
        surf.set_clip(inner)
        try:
            draw(surf, inner, t)
        finally:
            surf.set_clip(old_clip)

    def _muted(self):
        return bool(self._value("muted"))

    def _volume(self, key):
        v = self._value(key) / PERCENT
        if key != "master_volume":
            v *= self._value("master_volume") / PERCENT
        return 0.0 if self._muted() else v

    def _eq(self, surf, area, t, level, speed=1.0):
        """Jafnvægisstikur (equalizer) sem hækka með level (0..1)."""
        n = EQ_BARS
        w = n * EQ_BAR_W + (n - 1) * EQ_GAP
        x0 = area.centerx - w // 2
        half = area.h // 2 - 4
        for i in range(n):
            env = math.sin(math.pi * (i + 0.5) / n)
            wob = 0.55 + 0.45 * math.sin(2 * math.pi * (t * 1.7 * speed + i * 0.31)) \
                * math.sin(2 * math.pi * (t * 0.6 * speed + i * 0.13))
            h = int(round(PX + level * half * env * wob))
            h -= h % PX
            x = x0 + i * (EQ_BAR_W + EQ_GAP)
            if level <= 0:
                surf.fill(pygame.Color(BAR_DIM), (x, area.centery - 1, EQ_BAR_W, PX))
                continue
            surf.fill(pygame.Color(BAR_COLOR), (x, area.centery - h, EQ_BAR_W, 2 * h))
            surf.fill(pygame.Color(BAR_HI), (x, area.centery - h, EQ_BAR_W, PX))

    def _speaker(self, surf, area, name="u_s_heild"):
        img = self._img(name, 3)
        r = img.get_rect(midleft=(area.x, area.centery))
        surf.blit(img, r)
        return r

    def _pv_master_volume(self, surf, inner, t):
        self._eq(surf, inner, t, self._volume("master_volume"))
        if self._muted():
            self._mute_x(surf, inner.center, 14)

    def _pv_sfx_volume(self, surf, inner, t):
        level = self._volume("sfx_volume")
        img = self._img("u_s_brellur", 4)
        c = inner.center
        n = int(math.ceil(level * 4))
        for k in range(n):
            u = (t / 1.2 + k / 4.0) % 1.0
            radius = int(img.get_width() // 2 + u * (inner.h // 2 + 10) * (0.4 + 0.6 * level))
            col = mix(RING_COLOR, UI["panel"], u)
            pygame.draw.circle(surf, col, c, radius, PX)
        bounce = int(round(2 * level * math.sin(2 * math.pi * t * 2.2)))
        surf.blit(img, img.get_rect(center=(c[0], c[1] + bounce)))
        if self._muted():
            self._mute_x(surf, c, 14)

    def _pv_music_volume(self, surf, inner, t):
        level = self._volume("music_volume")
        low = pygame.Rect(inner.x, inner.centery, inner.w, inner.h // 2)
        self._eq(surf, low, t, level * 0.8, speed=0.7)
        note = self._img("u_s_tonlist", 3)
        n = int(math.ceil(level * 3))
        for k in range(n):
            u = (t / 2.4 + k / 3.0) % 1.0
            x = inner.x + 30 + k * 58 + int(10 * math.sin(2 * math.pi * (u + k * 0.3)))
            y = inner.centery + 6 - int(u * (inner.h // 2 + 18))
            note.set_alpha(int(255 * math.sin(math.pi * u)))
            surf.blit(note, note.get_rect(center=(x, y)))
        note.set_alpha(255)
        if self._muted():
            self._mute_x(surf, inner.center, 14)

    def _mute_x(self, surf, center, r):
        cx, cy = center
        col = pygame.Color(MUTE_X)
        for d in range(-r, r + 1, PX):
            surf.fill(col, (cx + d - PX, cy + d - PX, 2 * PX, 2 * PX))
            surf.fill(col, (cx + d - PX, cy - d - PX, 2 * PX, 2 * PX))

    def _pv_muted(self, surf, inner, t):
        if self._muted():
            img = self._img("u_s_thogn", 5)
            surf.blit(img, img.get_rect(center=inner.center))
            return
        img = self._img("u_s_heild", 5)
        r = img.get_rect(center=(inner.centerx - 12, inner.centery))
        surf.blit(img, r)
        col = pygame.Color(BAR_COLOR)
        for k in range(3):
            u = (t / 1.0 + k / 3.0) % 1.0
            rad = 34 + int(u * 30)
            rr = pygame.Rect(0, 0, 2 * rad, 2 * rad)
            rr.center = (r.centerx - 8, inner.centery)
            pygame.draw.arc(surf, mix(col, UI["panel"], u), rr, -0.8, 0.8, PX)

    def _scene(self, surf, area, t, hero=True):
        """Lítil næturmynd: himinn, fjöll, sól og Sunna (í area, klippt)."""
        old = surf.get_clip()
        surf.set_clip(area.clip(old))
        try:
            hsky = area.h * 2 // 3
            for k in range(0, hsky, PX):
                surf.fill(mix(SKY_TOP, SKY_BOTTOM, k / max(1, hsky)),
                          (area.x, area.y + k, area.w, PX))
            sun = (area.x + area.w * 3 // 4, area.y + hsky // 2)
            pygame.draw.circle(surf, pygame.Color(SUN), sun, max(3, area.h // 9))
            base = area.y + hsky
            pts = [(area.x, base)]
            for k in range(7):
                x = area.x + k * area.w // 6
                y = base - (area.h // 5 if k % 2 else area.h // 12)
                pts.append((x, y))
            pts.append((area.right, base))
            pygame.draw.polygon(surf, pygame.Color(MOUNTAIN), pts)
            surf.fill(pygame.Color(GROUND), (area.x, base, area.w, area.bottom - base))
            if hero:
                scale = 2 if area.h > 50 else 1
                img = self._img(HERO_SPRITE, scale)
                x = area.x + int((area.w - img.get_width()) * (0.5 + 0.4 * math.sin(t * 0.9)))
                surf.blit(img, (x, base - img.get_height() + 2 * scale))
        finally:
            surf.set_clip(old)

    def _monitor(self, surf, inner):
        """Skjár með fæti; skilar myndfletinum."""
        mon = pygame.Rect(0, 0, inner.w - 24, inner.h - 22)
        mon.midtop = (inner.centerx, inner.y)
        surf.fill(pygame.Color(MONITOR), mon)
        surf.fill(pygame.Color(MONITOR_HI), (mon.x, mon.y, mon.w, PX))
        stand = pygame.Rect(0, 0, 16, 10)
        stand.midtop = (mon.centerx, mon.bottom)
        surf.fill(pygame.Color(MONITOR), stand)
        foot = pygame.Rect(0, 0, 56, 6)
        foot.midtop = (mon.centerx, stand.bottom)
        surf.fill(pygame.Color(MONITOR), foot)
        screen = mon.inflate(-4 * PX, -4 * PX)
        surf.fill(pygame.Color(SCREEN_BG), screen)
        return screen

    def _pv_fullscreen(self, surf, inner, t):
        screen = self._monitor(surf, inner)
        if self._value("fullscreen"):
            self._scene(surf, screen, t)
            return
        win = screen.inflate(-screen.w // 3, -screen.h // 3)
        win.y += 4
        bar = pygame.Rect(win.x, win.y - 8, win.w, 8)
        surf.fill(pygame.Color(MONITOR_HI), bar)
        surf.fill(pygame.Color(UI["danger"]), (bar.right - 7, bar.y + 2, 4, 4))
        self._scene(surf, win, t)

    def _pv_vsync(self, surf, inner, t):
        screen = self._monitor(surf, inner)
        self._scene(surf, screen, t, hero=False)
        u = (t / 1.6) % 1.0
        x = screen.x + int(u * (screen.w + 20)) - 20
        bar = pygame.Rect(x, screen.y, 14, screen.h)
        col = pygame.Color(UI["text"])
        if self._value("vsync"):
            surf.fill(col, bar.clip(screen))
            self._check(surf, (screen.right - 14, screen.y + 10))
            return
        tear = screen.y + int(((t * 0.83) % 1.0) * screen.h)
        top = pygame.Rect(bar.x, screen.y, bar.w, tear - screen.y)
        low = pygame.Rect(bar.x - TEAR_PX, tear, bar.w, screen.bottom - tear)
        surf.fill(col, top.clip(screen))
        surf.fill(col, low.clip(screen))
        surf.fill(pygame.Color(UI["danger"]), (screen.x, tear, screen.w, 1))

    def _check(self, surf, pos):
        x, y = pos
        col = pygame.Color(OK_MARK)
        for k, (dx, dy) in enumerate(((0, 0), (1, 1), (2, 2), (3, 1), (4, 0), (5, -1), (6, -2))):
            surf.fill(col, (x + dx * PX - 6, y + dy * PX, PX + 1, PX + 1))

    def _pv_damage_numbers(self, surf, inner, t):
        u = (t % HIT_PERIOD_S) / HIT_PERIOD_S
        hit_s = t % HIT_PERIOD_S
        white = hit_s < HIT_FLASH_S
        img = self._img(ENEMY_SPRITE, PREVIEW_SPRITE_SCALE, white=white)
        shake = int(round(3 * math.sin(hit_s * 90))) if hit_s < 0.25 else 0
        bob = int(round(3 * math.sin(2 * math.pi * t * 0.8)))
        r = img.get_rect(midbottom=(inner.centerx + shake, inner.bottom - 4 + bob))
        surf.blit(img, r)
        if not self._value("damage_numbers"):
            return
        num = self._texts.get(DAMAGE_TEXT, DAMAGE_SIZE, COLORS["focus"])
        num.set_alpha(int(255 * max(0.0, min(1.0, 1.6 * (1.0 - u)))))
        nr = num.get_rect(midbottom=(inner.centerx + 26, r.top + 6 - int(u * DAMAGE_RISE)))
        surf.blit(num, nr)
        num.set_alpha(255)

    def _pv_show_fps(self, surf, inner, t):
        screen = self._monitor(surf, inner)
        self._scene(surf, screen, t)
        if self._value("show_fps"):
            img = self._texts.get(FPS_TEXT, FPS_SIZE, UI["ok"])
            surf.blit(img, (screen.x + 4, screen.y + 3))

    def _pv_screen_shake(self, surf, inner, t):
        amount = self._value("screen_shake") / PERCENT
        u = (t % SHAKE_PERIOD_S) / SHAKE_PERIOD_S
        decay = max(0.0, 1.0 - u * 2.5)
        dx = int(round(SHAKE_PX * amount * decay * math.sin(t * 61.0)))
        dy = int(round(SHAKE_PX * amount * decay * 0.6 * math.cos(t * 47.0)))
        box = inner.inflate(-20, -12).move(dx, dy)
        self._scene(surf, box, t)
        pygame.draw.rect(surf, pygame.Color(MONITOR_HI), box, PX)
        if decay > 0 and amount > 0:
            heart = self._img("u_s_hristingur", 2)
            surf.blit(heart, heart.get_rect(center=(box.centerx, box.y + 16)))

    # ── V19: forskoðun Aðgengis ───────────────────
    def _white(self, size):
        key = ("white", size)
        img = self._imgs.get(key)
        if img is None:
            img = pygame.Surface(size)
            img.fill(pygame.Color(FLASH_PV_COLOR))
            self._imgs[key] = img
        return img

    def _pv_flash(self, surf, inner, t):
        """Skjár sem blikkar hvítt einu sinni á lotu, með alpha × sleðanum (0 %: ekkert)."""
        screen = self._monitor(surf, inner)
        self._scene(surf, screen, t)
        level = self._value("flash") / PERCENT
        u = (t % FLASH_PV_PERIOD_S)
        k = max(0.0, 1.0 - u / FLASH_PV_DECAY_S)
        a = int(round(FLASH_PV_ALPHA * level * k))
        if a > 0:
            white = self._white(screen.size)
            white.set_alpha(a)
            surf.blit(white, screen)

    def _ring_img(self, clear, level, outline=True):
        """Viðvörunarhringur í heims-px, ×2: kjarni level/PV_RING_LEVELS, útlína í stíl
        `clear` (2 px og hvít innri lína) eða venjulegum (1 px)."""
        key = ("ring", bool(clear), int(level), bool(outline))
        img = self._imgs.get(key)
        if img is not None:
            return img
        r = PV_RING_R
        size = 2 * r + 6
        small = pygame.Surface((size, size), pygame.SRCALPHA)
        small.fill((0, 0, 0, 0))
        c = size // 2
        danger = pygame.Color(COLORS["danger"])
        dim = CLEAR_CORE_DIM if clear else BASE_CORE_DIM
        core = pygame.Color(*(int(v * dim) for v in danger[:3]))
        rc = int(round(r * level / PV_RING_LEVELS))
        if rc >= 1:
            pygame.draw.circle(small, core, (c, c), rc)
        if outline:
            lw = CLEAR_LINE_PX if clear else BASE_LINE_PX
            pygame.draw.circle(small, danger, (c, c), r, lw)
            if clear:
                pygame.draw.circle(small, pygame.Color(CLEAR_INNER), (c, c), r - lw, 1)
        img = pygame.transform.scale(small, (2 * size, 2 * size))
        self._imgs[key] = img
        return img

    def _pv_floor(self, surf, inner):
        surf.fill(pygame.Color(PV_FLOOR), inner)

    def _pv_clear_warnings(self, surf, inner, t):
        """Viðvörun Attack: kjarninn vex og útlínan í völdum stíl."""
        self._pv_floor(surf, inner)
        clear = bool(self._value("clear_warnings"))
        level = int(((t % PV_RING_PERIOD_S) / PV_RING_PERIOD_S) * PV_RING_LEVELS)
        img = self._ring_img(clear, level)
        surf.blit(img, img.get_rect(center=inner.center))

    def _pv_telegraph_blink(self, surf, inner, t):
        """Hringur þar sem óvinur birtist: blikkar 8 Hz þegar á, stöðugur þegar af."""
        self._pv_floor(surf, inner)
        clear = bool(self._value("clear_warnings"))
        if self._value("telegraph_blink"):
            half = 1.0 / (2 * config.TIMING["telegraph_blink_hz"])
            if int(t // half) % 2:
                return
        img = self._ring_img(clear, 0)
        surf.blit(img, img.get_rect(center=inner.center))
