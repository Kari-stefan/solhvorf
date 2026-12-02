"""Samhæfni við upstream pygame (X27).

Leikurinn var skrifaður fyrir pygame-ce og keyrir líka á venjulegu `pygame` (2.6.1, sem
`pip install pygame` setur upp). Þessi eining fyllir í það fáa sem upstream vantar og
snertir aldrei pygame-ce: `install()` bætir AÐEINS við eigindum sem eru ekki til
(`hasattr`), svo hún skrifar heldur aldrei yfir eigind sem próf hefur skipt út.

- `pygame.display.message_box(title, message, message_type, parent_window, buttons,
  return_button, escape_button)` → `pygame._sdl2.messagebox(...)` (`message_box`).
- `pygame.Window` = `Window`, undirklasi `pygame._sdl2.video.Window`: hlutmengi API
  pygame-ce (`from_display_module`, `set_fullscreen(desktop=)`, `set_windowed`, `size`,
  `position`) auk `minimum_size` (lesið og sett), sem kallar `SDL_GetWindowFromID` og
  `SDL_Get/SetWindowMinimumSize` gegnum ctypes (staðalsafn) á þann libSDL2 sem pygame
  hlóð (Linux: `/proc/self/maps`; Windows: `pygame/SDL2.dll`; macOS:
  `pygame/.dylibs/libSDL2-2.0.0.dylib`). Leitin keyrir einu sinni, þegar `minimum_size`
  er fyrst notað (ekki við innflutning), og er geymd í `_SDL_CACHE`. Finnist safnið ekki,
  eða sé enginn SDL-gluggi með þetta id: AttributeError (kallarar grípa það).
  `from_display_module()` geymir nýjasta hlutinn (`_DISPLAY_WINDOW`): upstream skráir
  hann í SDL-gluggann án tilvísunar og ferlið hryndi við næsta gluggaatburð ef hann
  hyrfi meðan glugginn lifir.
- `pygame.WINDOWPOS_CENTERED` = `pygame._sdl2.video.WINDOWPOS_CENTERED`.
- Mistakist innflutningur `pygame._sdl2` eða `pygame._sdl2.video` er ekki fyllt í.

`channel(i)`: `pygame.mixer.Channel(i)` á pygame-ce; á upstream `IdChannel(i)`, léttur
vafningur með `.id == i` (upstream `Channel` hefur ekkert `.id` og er ekki hægt að erfa
frá). `pygame.mixer.Channel` sjálfum er ekki breytt.

`fill_clipped(surf, color, rect, special_flags=0)` (V50): `Surface.fill` með rect klipptan
á flötinn (venjulegt pygame fyllir of stórt svæði við neikvætt x/y); sama útkoma á pygame-ce.

`IS_CE` og `DIST_NAME` ("pygame-ce" eða "pygame") segja hvort er uppsett (--selfcheck).

`install()` er kallað einu sinni við innflutning og má kalla aftur (idempotent).
"""

import ctypes
import importlib
import os
import sys

import pygame

IS_CE = bool(getattr(pygame, "IS_CE", False))
DIST_NAME = "pygame-ce" if IS_CE else "pygame"

MESSAGE_TYPES = ("info", "warn", "error")
SDL2_NO_BUTTON = -1          # pygame._sdl2.messagebox: -1 = enginn hnappur


# ── message_box ───────────────────────────────────
def _button_index(index, count):
    """Vísir pygame-ce (neikvæður telur aftan frá, eins og listar) → vísir SDL."""
    index = int(index)
    return index + count if index < 0 else index


def message_box(title, message=None, message_type="info", parent_window=None,
                buttons=("OK",), return_button=0, escape_button=None):
    """pygame.display.message_box pygame-ce ofan á pygame._sdl2.messagebox (upstream).
    message=None: titillinn er skilaboðin; escape_button=None: enginn hnappur. Skilar
    vísi hnappsins sem var valinn (það sem messagebox skilar)."""
    if message_type not in MESSAGE_TYPES:
        raise ValueError(f"message_type must be one of {MESSAGE_TYPES!r}")
    sdl2 = importlib.import_module("pygame._sdl2")
    buttons = tuple(buttons)
    count = len(buttons)
    escape = SDL2_NO_BUTTON if escape_button is None else _button_index(escape_button, count)
    return sdl2.messagebox(
        title, title if message is None else message, window=parent_window,
        info=message_type == "info", warn=message_type == "warn",
        error=message_type == "error", buttons=buttons,
        return_button=_button_index(return_button, count), escape_button=escape)


# ── Hljóðrásir ────────────────────────────────────
class IdChannel:
    """pygame.mixer.Channel(i) með `.id == i` (upstream pygame). Allt annað er framsent
    til rásarinnar: sömu föll, sama hegðun, sama villa (IndexError) fyrir ógilt i.
    Jöfnuður er eftir hlut, eins og Channel í pygame-ce (Channel(3) != Channel(3))."""

    __slots__ = ("id", "_ch")

    def __init__(self, i):
        self._ch = pygame.mixer.Channel(i)
        self.id = i

    def play(self, *args, **kwargs):
        return self._ch.play(*args, **kwargs)

    def stop(self):
        return self._ch.stop()

    def pause(self):
        return self._ch.pause()

    def unpause(self):
        return self._ch.unpause()

    def fadeout(self, time):
        return self._ch.fadeout(time)

    def queue(self, sound):
        return self._ch.queue(sound)

    def get_queue(self):
        return self._ch.get_queue()

    def get_busy(self):
        return self._ch.get_busy()

    def get_sound(self):
        return self._ch.get_sound()

    def set_volume(self, *args):
        return self._ch.set_volume(*args)

    def get_volume(self):
        return self._ch.get_volume()

    def set_endevent(self, *args):
        return self._ch.set_endevent(*args)

    def get_endevent(self):
        return self._ch.get_endevent()

    def __getattr__(self, name):
        if name in IdChannel.__slots__:
            raise AttributeError(name)
        return getattr(self._ch, name)

    def __repr__(self):
        return f"<IdChannel id={self.id} {self._ch!r}>"


def channel(i):
    """Rás i: pygame.mixer.Channel(i) á pygame-ce (óbreytt), IdChannel(i) á upstream."""
    if IS_CE:
        return pygame.mixer.Channel(i)
    return IdChannel(i)


# ── Window.minimum_size (upstream) ────────────────
_SDL_CACHE = {}              # "lib": ctypes.CDLL eða None (leitað einu sinni, _sdl())
SDL_MACOS_LIB = os.path.join(".dylibs", "libSDL2-2.0.0.dylib")
SDL_WINDOWS_LIB = "SDL2.dll"
Window = None                # upstream: undirklasi pygame._sdl2.video.Window (install)
# Upstream from_display_module() skráir hlutinn í SDL-gluggann (SDL_SetWindowData) án
# tilvísunar; sé hluturinn hreinsaður meðan glugginn lifir les næsti gluggaatburður
# (event.window) frían bendi og ferlið hrynur. Nýjasti hluturinn er því geymdur hér.
_DISPLAY_WINDOW = [None]


def fill_clipped(surf, color, rect, special_flags=0):
    """V50: `surf.fill(color, rect, special_flags)` með rect klipptan á flötinn fyrst.

    Venjulegt pygame 2.6.1 fyllir of stórt svæði þegar rect hefur neikvætt x eða y (x
    verður 0 en breiddin minnkar ekki; sama um y). pygame-ce klippir rétt, svo á því er
    útkoman bæti fyrir bæti sú sama og `surf.fill(color, rect, special_flags)`. Tómur
    rect (eftir klippingu): ekkert fyllt. Skilar svæðinu sem var fyllt."""
    r = pygame.Rect(rect).clip(surf.get_rect())
    if r.w <= 0 or r.h <= 0:
        return pygame.Rect(r.x, r.y, 0, 0)
    return surf.fill(color, r, special_flags)


def _sdl_candidates():
    """Slóðir libSDL2 sem pygame hlóð (líklegast fyrst)."""
    base = os.path.dirname(pygame.__file__)
    if sys.platform.startswith("win"):
        return [os.path.join(base, SDL_WINDOWS_LIB)]
    if sys.platform == "darwin":
        return [os.path.join(base, SDL_MACOS_LIB)]
    found = []
    try:
        with open("/proc/self/maps", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                parts = line.split(None, 5)
                if len(parts) < 6:
                    continue
                path = parts[5].strip()
                name = os.path.basename(path)
                # libSDL2-2…, libSDL2-2.0.so…; ekki libSDL2_image/_mixer/_ttf
                if name.startswith("libSDL2") and not name.startswith("libSDL2_") \
                        and ".so" in name and path not in found:
                    found.append(path)
    except OSError:
        pass
    return found


def _load_sdl():
    """ctypes.CDLL fyrir libSDL2 pygame með skýrum argtypes/restype, eða None."""
    for path in _sdl_candidates():
        try:
            lib = ctypes.CDLL(path)
            lib.SDL_GetWindowFromID.argtypes = [ctypes.c_uint32]
            lib.SDL_GetWindowFromID.restype = ctypes.c_void_p
            lib.SDL_SetWindowMinimumSize.argtypes = [ctypes.c_void_p, ctypes.c_int,
                                                     ctypes.c_int]
            lib.SDL_SetWindowMinimumSize.restype = None
            lib.SDL_GetWindowMinimumSize.argtypes = [ctypes.c_void_p,
                                                     ctypes.POINTER(ctypes.c_int),
                                                     ctypes.POINTER(ctypes.c_int)]
            lib.SDL_GetWindowMinimumSize.restype = None
        except (OSError, AttributeError):
            continue
        return lib
    return None


def _sdl():
    """libSDL2 pygame (leitað einu sinni og geymt), eða None."""
    if "lib" not in _SDL_CACHE:
        _SDL_CACHE["lib"] = _load_sdl()
    return _SDL_CACHE["lib"]


def _sdl_window(win):
    """(lib, SDL_Window*) gluggans; AttributeError ef safnið eða glugginn finnst ekki."""
    lib = _sdl()
    if lib is None:
        raise AttributeError("minimum_size: libSDL2 fannst ekki")
    ptr = lib.SDL_GetWindowFromID(int(win.id))
    if not ptr:
        raise AttributeError("minimum_size: enginn SDL-gluggi")
    return lib, ptr


def _window_class(base):
    """Undirklasi pygame._sdl2.video.Window með minimum_size (búinn til einu sinni)."""
    global Window
    if Window is None or Window.__mro__[1] is not base:

        class Window(base):         # noqa: F811  (global: bindur Window einingarinnar)
            """pygame._sdl2.video.Window (upstream pygame) með `minimum_size` eins og
            pygame.Window í pygame-ce: SDL_Get/SetWindowMinimumSize gegnum ctypes.
            AttributeError ef libSDL2 eða SDL-glugginn finnst ekki."""

            @classmethod
            def from_display_module(cls):
                win = super().from_display_module()
                _DISPLAY_WINDOW[0] = win        # lifir meðan SDL vísar á hann
                return win

            @property
            def minimum_size(self):
                lib, ptr = _sdl_window(self)
                w, h = ctypes.c_int(0), ctypes.c_int(0)
                lib.SDL_GetWindowMinimumSize(ptr, ctypes.byref(w), ctypes.byref(h))
                return (w.value, h.value)

            @minimum_size.setter
            def minimum_size(self, size):
                w, h = (int(v) for v in size)
                if w < 0 or h < 0:
                    raise ValueError("minimum_size cannot be negative")
                lib, ptr = _sdl_window(self)
                lib.SDL_SetWindowMinimumSize(ptr, w, h)

        Window.__module__ = __name__
    return Window


# ── Uppsetning ────────────────────────────────────
def _module(name):
    """Eining pygame._sdl2…, eða None ef hún fæst ekki."""
    try:
        return importlib.import_module(name)
    except Exception:
        return None


def install():
    """Fyllir í það sem upstream pygame vantar; bætir aðeins við eigindum sem eru ekki
    til (snertir ekki pygame-ce né eigindi sem próf hafa skipt út). Idempotent."""
    if not hasattr(pygame.display, "message_box"):
        sdl2 = _module("pygame._sdl2")
        if sdl2 is not None and hasattr(sdl2, "messagebox"):
            pygame.display.message_box = message_box
    if not hasattr(pygame, "Window") or not hasattr(pygame, "WINDOWPOS_CENTERED"):
        video = _module("pygame._sdl2.video")
        if video is not None:
            if not hasattr(pygame, "Window") and hasattr(video, "Window"):
                pygame.Window = _window_class(video.Window)
            if not hasattr(pygame, "WINDOWPOS_CENTERED") \
                    and hasattr(video, "WINDOWPOS_CENTERED"):
                pygame.WINDOWPOS_CENTERED = video.WINDOWPOS_CENTERED


install()
