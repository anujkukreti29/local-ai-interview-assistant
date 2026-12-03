"""Best-effort Windows capture privacy, never a security guarantee."""
import ctypes
from ctypes import wintypes as w
import os
import sys

WDA_NONE = 0
WDA_MONITOR = 1
WDA_EXCLUDEFROMCAPTURE = 0x11


def set_capture_privacy(hwnd, enabled):
    """Return (verified success, human-readable result); never raise."""
    try:
        if sys.platform != 'win32':
            return False, 'Capture privacy requires Windows.'
        if enabled and sys.getwindowsversion().build < 19041:
            return False, 'Capture privacy requires Windows 10 version 2004 or later.'
        user = ctypes.WinDLL('user32', use_last_error=True)
        dwm = ctypes.WinDLL('dwmapi', use_last_error=True)
        for name, args, ret in (
            ('IsWindow', [w.HWND], w.BOOL),
            ('GetAncestor', [w.HWND, w.UINT], w.HWND),
            ('GetWindowThreadProcessId', [w.HWND, ctypes.POINTER(w.DWORD)], w.DWORD),
            ('SetWindowDisplayAffinity', [w.HWND, w.DWORD], w.BOOL),
            ('GetWindowDisplayAffinity', [w.HWND, ctypes.POINTER(w.DWORD)], w.BOOL),
        ):
            fn = getattr(user, name)
            fn.argtypes, fn.restype = args, ret
        dwm.DwmIsCompositionEnabled.argtypes = [ctypes.POINTER(w.BOOL)]
        dwm.DwmIsCompositionEnabled.restype = ctypes.c_long
        pid = w.DWORD()
        user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if (not user.IsWindow(hwnd) or user.GetAncestor(hwnd, 2) != hwnd
                or pid.value != os.getpid()):
            return False, 'Capture privacy requires an owned top-level window.'
        composition = w.BOOL()
        if enabled and (dwm.DwmIsCompositionEnabled(ctypes.byref(composition)) != 0
                        or not composition.value):
            return False, 'Desktop composition is unavailable.'
        desired = WDA_EXCLUDEFROMCAPTURE if enabled else WDA_NONE
        if not user.SetWindowDisplayAffinity(hwnd, desired):
            raise ctypes.WinError(ctypes.get_last_error())
        actual = w.DWORD()
        if not user.GetWindowDisplayAffinity(hwnd, ctypes.byref(actual)):
            raise ctypes.WinError(ctypes.get_last_error())
        if actual.value != desired:
            return False, f'Capture privacy verification mismatch: {actual.value:#x}'
        return True, ('Capture privacy enabled (best effort)' if enabled
                      else 'Capture privacy off')
    except Exception as exc:
        return False, f'Capture privacy unavailable: {exc}'
