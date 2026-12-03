# Overlay validation and Windows behavior

User instructions are in [README.md](README.md). Current test results, measurements and findings are in [AUDIT_REPORT.md](AUDIT_REPORT.md).

## Window and capture behavior

The overlay runs in one Qt process, connected to Tkinter through private local pipes. Tkinter alone owns audio, Whisper, Ollama, context and conversation history. Coalesced snapshots prevent duplicate stream text; request IDs reject outdated answers. Closing or restarting Qt does not restart the backend.

Settings is a scrollable child panel in the same top-level HWND as the answer. Hover hints also stay inside the overlay. It creates no QMenu or separate settings window. Text and spin-box context menus are disabled to avoid additional popups. Capture affinity is reapplied when Qt changes the native handle or topmost flag. It is never applied to another application's windows.

The capture-privacy helper checks Windows version, window ownership, top-level eligibility, DWM composition, API results and readback. Enable requests `WDA_EXCLUDEFROMCAPTURE` (0x11); disable restores `WDA_NONE` (0). Windows before version 10 2004/build 19041 is reported unsupported rather than silently falling back to blank-content `WDA_MONITOR`. The Settings panel displays the actual result, including failures.

Official references: [SetWindowDisplayAffinity](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwindowdisplayaffinity), [GetWindowDisplayAffinity](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindowdisplayaffinity), [Qt window flags](https://doc.qt.io/qt-6/qt.html#WindowType-enum), and [Ollama timing fields](https://docs.ollama.com/api/chat).


## Manual recording and desktop checklist

1. Use synthetic text, keep the Tkinter main window out of the recording region, and choose the capture app and capture mode you actually intend to use.
2. With privacy OFF, record the answer, open Settings, scroll through its controls, then close Settings. Both views should be visible.
3. Turn privacy ON. Check the reported result, then repeat for both views. Verify the recorded output separately from what is visible on the monitor.
4. Turn privacy OFF again and confirm both views return in the recording. Repeat after toggling topmost and after minimize/restore.
5. Repeat for whole-display and window capture. Record the application/version and mode. Teams, Meet, Zoom and OBS have not been tested here. An unsuccessful exclusion must be treated as visible content.
6. Test Alt+Tab between normal apps, typing while text streams, title dragging, the resize grip, mixed-DPI monitors and physical monitor disconnection. Native flags and geometry are tested automatically, but these hardware/gesture scenarios still need manual checks.
7. Test both real audio sources, natural pauses, acknowledgements, a genuine follow-up, freeze with several held questions, and closing the main app during generation.

Capture privacy is for legitimate privacy and permitted assistance, not monitoring or proctoring evasion. It provides no protection against photographing the screen and no universal capture guarantee.
