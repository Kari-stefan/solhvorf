"""Einnota (úttekt g): minni yfir langa --smoke keyrslu (headless, vistun í minni)."""
import ctypes, gc, os, sys, time
from ctypes import wintypes
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.getcwd())

class PMC(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("a", ctypes.c_size_t), ("b", ctypes.c_size_t), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
k32 = ctypes.WinDLL("kernel32"); ps = ctypes.WinDLL("psapi")
k32.GetCurrentProcess.restype = wintypes.HANDLE
ps.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
def mem():
    pmc = PMC(); pmc.cb = ctypes.sizeof(PMC)
    ps.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    return pmc.WorkingSetSize / 2**20, pmc.PagefileUsage / 2**20

import pygame
from solhvorf.game import Game
steps = int(sys.argv[1]); every = int(sys.argv[2])
g = Game(headless=True, audio=True)
n = [0]; runs = [0]; floors = [0]
g.events.subscribe("run_started", lambda **_: runs.__setitem__(0, runs[0] + 1))
g.events.subscribe("floor_entered", lambda **_: floors.__setitem__(0, floors[0] + 1))
orig = g.step_frame
def surf_bytes():
    tot = 0; cnt = 0
    for o in gc.get_objects():
        if type(o) is pygame.Surface:
            cnt += 1
            try:
                tot += o.get_width() * o.get_height() * o.get_bytesize()
            except pygame.error:
                pass
    return cnt, tot / 2**20
print("step   runs floors  ws_MB commit_MB  gc_objs  surfaces surf_MB(gc-tracked)")
def timed(dt, ev):
    r = orig(dt, ev); n[0] += 1
    if n[0] % every == 0:
        ws, commit = mem(); c, mb = surf_bytes()
        print("%6d %5d %5d %7.0f %7.0f %9d %7d %8.0f" % (n[0], runs[0], floors[0], ws, commit, len(gc.get_objects()), c, mb), flush=True)
    return r
g.step_frame = timed
g.run(smoke_steps=steps)
