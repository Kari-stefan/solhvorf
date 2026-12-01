"""V40 · Stýripinni og endurkortlagning takka (PLAN-V3.md, V40): efni pakkans (skref 1).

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
