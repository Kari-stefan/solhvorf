"""V40 · Stýripinni og endurkortlagning takka (PLAN-V3.md, V40): efni pakkans.

Einingin flytur ekki inn pygame (X17).

- Vistun: `controls` (efsti lykill, svo `settings_defaults` haldist 16 lyklar):
  `{"keys": {}, "pad": {}, "vibration": 1.0, "aim_assist": True, "deadzone": 0.25}`.
  `keys` geymir aðeins breyttar aðgerðir ({aðgerð: [nöfn]}); `InputManager.load_bindings`
  hunsar það sem er ógilt (skemmd vistun fellir ekkert). `clamp_controls` lagar tegundir
  efstu lyklanna (ógilt → sjálfgildi); innihald `keys` metur `load_bindings`.
- `config.CONTROLS`: færanlegu aðgerðirnar ellefu í röð línanna á flipanum „Stýring“,
  tveir lyklar á hverja, og mál línanna á flipanum.
- `strings.SETTINGS["tab_styring"]` („Stýring“), `strings.CONTROLS` (heiti aðgerðanna í
  línu, „Ýttu á takka …“, „Sjálfgefnir takkar“) og `strings.KEY_NAMES` (heiti lykla í
  texta og á flipanum; `ui/keylabels.py` les þau).
- Skref 2 (stýripinni): tölur pinnans í `config.CONTROLS` (miðun 72 px, dauðsvæði
  miðunar 0,30, valmynd við 0,5 og endurtekning 350 / 120 ms, gikkur 0,5, aðstoð 25° og
  140 px, miðunarör 20 px), `config.RUMBLE` (titringur atburða: styrkur og ms) og
  `strings.PAD_NAMES` (heiti hnappa pinnans í takkamerkjum).
"""

SAVE_PATH = ("controls",)
SAVE_VALUE = {"keys": {}, "pad": {}, "vibration": 1.0, "aim_assist": True, "deadzone": 0.25}
DEADZONE_RANGE = (0.10, 0.40)        # sleðinn Dauðsvæði 10–40 % (skref 2)

# Færanlegu aðgerðirnar ellefu, í röð línanna (pakkalýsingin, taflan í skrefi 1)
REBINDABLE = ("move_up", "move_down", "move_left", "move_right", "primary", "secondary",
              "dash", "flare", "interact", "map", "pause")

CONTROLS_CONFIG = {
    "rebindable": REBINDABLE,
    "slots": 2,                      # tveir lyklar á hverja aðgerð
    # Flipinn „Stýring“: tveir reitir hægra megin í hverri línu (dx frá hægri brún línu)
    "cell_w": 200,
    "cell_h": 24,
    "cell_gap": 12,
    "cell_right_dx": 20,
    "cell_text_size": 18,
    "label_dx": 20,                  # heiti aðgerðar, vinstrijafnað
    "label_size": 22,
    "reset_w": 320,                  # „Sjálfgefnir takkar“: hnappur í neðstu línunni
    # ── Skref 2: stýripinni ──
    "aim_distance": 72,              # miðið er 72 px frá Sunnu í átt pinnans
    "aim_deadzone": 0.30,            # dauðsvæði hægri pinnans
    "menu_threshold": 0.5,           # pinni í valmynd: move_* við 0,5
    "repeat_first_ms": 350,          # endurtekið eftir 350 ms …
    "repeat_ms": 120,                # … og svo á 120 ms fresti
    "trigger_threshold": 0.5,        # gikkur telst niðri yfir 0,5
    "mouse_switch_px": 2,            # músarhreyfing yfir 2 px → lyklaborð og mús
    "assist_angle": 25,              # miðunaraðstoð: innan 25° frá áttinni …
    "assist_range": 140,             # … og innan 140 px
    "arrow_dist": 30,                # miðunarörin 30 px frá Sunnu (samsetning b8: utan vopnsins)
    "arrow_dirs": 16,                # 16 áttir bakaðar
    "deadzone_range": DEADZONE_RANGE,
}

# Titringur: atburður → (styrkur, ms), × controls.vibration, aðeins með pinna
RUMBLE = {
    "player_hit": (0.6, 180),
    "boss_phase": (0.8, 300),
    "flare_used": (0.3, 120),
}

# Heiti hnappa pinnans í takkamerkjum (Xbox-heiti, staðlað skipulag SDL); örvar fyrir krossinn
PAD_NAMES = {
    "a": "A", "b": "B", "x": "X", "y": "Y",
    "lb": "LB", "rb": "RB", "lt": "LT", "rt": "RT",
    "back": "Back", "start": "Start",
    "dpad_up": "↑", "dpad_down": "↓", "dpad_left": "←", "dpad_right": "→",
    "stick": "LS",
}

ACTION_LABELS = {
    "move_up": "Upp",
    "move_down": "Niður",
    "move_left": "Vinstri",
    "move_right": "Hægri",
    "primary": "Árás",
    "secondary": "Sérárás",
    "dash": "Dash",
    "flare": "Blossi",
    "interact": "Nota",
    "map": "Kort",
    "pause": "Pása",
}
CONTROLS_TEXTS = {
    **{"action_" + k: v for k, v in ACTION_LABELS.items()},
    "press_key": "Ýttu á takka …",
    "reset": "Sjálfgefnir takkar",
    "vibration": "Titringur",
    "aim_assist": "Miðunaraðstoð",
    "deadzone": "Dauðsvæði",
}

# Heiti lykla (lykill: nafn úr pygame.key.name eða "mouse1"–"mouse5"). Stakir stafir
# verða hástafir og önnur nöfn fá hástaf fremst (ui/keylabels.py); hér eru aðeins þau
# sem hafa eigið heiti. "long:" = heiti á flipanum „Stýring“ þar sem það er annað.
KEY_NAMES = {
    "space": "Bil",
    "return": "Enter",
    "escape": "Esc",
    "tab": "Tab",
    "left shift": "Shift",
    "right shift": "Shift",
    "left ctrl": "Ctrl",
    "right ctrl": "Ctrl",
    "left alt": "Alt",
    "right alt": "Alt",
    "mouse1": "LMB",
    "mouse2": "MMB",
    "mouse3": "RMB",
    "mouse4": "M4",
    "mouse5": "M5",
    "up": "Upp",
    "down": "Niður",
    "left": "Vinstri",
    "right": "Hægri",
    "arrows": "Örvar",
    "long:mouse1": "Vinstri smellur",
    "long:mouse3": "Hægri smellur",
}


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def clamp_controls(value):
    """Tegundir efstu lyklanna lagaðar: dict fyrir keys og pad, tala 0–1 fyrir vibration,
    bool fyrir aim_assist og tala innan DEADZONE_RANGE fyrir deadzone; annað → sjálfgildi.
    Innihaldi `keys` er haldið (load_bindings metur það)."""
    if not isinstance(value, dict):
        return {k: (dict(v) if isinstance(v, dict) else v) for k, v in SAVE_VALUE.items()}
    out = dict(value)
    for key in ("keys", "pad"):
        if not isinstance(out.get(key), dict):
            out[key] = {}
    vib = out.get("vibration")
    out["vibration"] = (max(0.0, min(1.0, float(vib))) if _is_number(vib)
                        else SAVE_VALUE["vibration"])
    if not isinstance(out.get("aim_assist"), bool):
        out["aim_assist"] = SAVE_VALUE["aim_assist"]
    dz = out.get("deadzone")
    lo, hi = DEADZONE_RANGE
    out["deadzone"] = (max(lo, min(hi, float(dz))) if _is_number(dz)
                       else SAVE_VALUE["deadzone"])
    return out


def register(reg):
    reg.save_default(SAVE_PATH, {k: (dict(v) if isinstance(v, dict) else v)
                                 for k, v in SAVE_VALUE.items()}, clamp=clamp_controls)
    reg.config("CONTROLS", dict(CONTROLS_CONFIG))
    reg.strings("SETTINGS", {"tab_styring": "Stýring"})
    reg.strings("CONTROLS", dict(CONTROLS_TEXTS))
    reg.strings("KEY_NAMES", dict(KEY_NAMES))
    reg.config("RUMBLE", dict(RUMBLE))
    reg.strings("PAD_NAMES", dict(PAD_NAMES))
