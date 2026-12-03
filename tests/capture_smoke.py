"""Opt-in Windows screen-capture check using synthetic windows; saves no images."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtTest import QTest
from overlay_window import OverlayWindow
from overlay_bridge import preferences
from display_affinity import set_capture_privacy


def main():
    if sys.platform != 'win32':
        raise SystemExit('This capture check requires Windows.')
    app = QApplication([])
    screen = app.primaryScreen()
    area = screen.availableGeometry()
    x, y = area.x() + 40, area.y() + 40
    backdrop = QWidget()
    backdrop.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
    backdrop.setStyleSheet('background: rgb(230, 40, 180);')
    backdrop.setGeometry(x - 20, y - 20, 600, 380)
    backdrop.show()
    window = OverlayWindow(lambda _: None)
    state = dict(visible=True, preferences=preferences(dict(x=x, y=y)), frozen=False,
                 question='Synthetic test question', answer='Synthetic test answer.', status='Ready')
    window.update_state(state)
    window.raise_()

    def backdrop_visible():
        QTest.qWait(300)
        shot = screen.grabWindow(0, x, y, 560, 340).toImage()
        if shot.isNull():
            raise RuntimeError('Screen capture unavailable.')
        ratio = shot.devicePixelRatio()
        # Sample the interior margin, outside text and controls.
        colors = [shot.pixelColor(round(8 * ratio), round(py * ratio)) for py in (80, 140, 200)]
        return all(c.red() > 200 and c.blue() > 150 and c.green() < 70 for c in colors)

    results = {}
    try:
        for panel in ('answer', 'settings'):
            if panel == 'settings':
                window.open_settings()
            for enabled in (False, True, False):
                window.change_setting('capture_privacy', enabled)
                app.processEvents()
                ok, message = set_capture_privacy(int(window.winId()), enabled)
                if not ok:
                    raise RuntimeError(message)
                visible = backdrop_visible()
                assert visible == enabled, f'{panel}, privacy={enabled}: capture did not match expectation'
            results[panel] = 'off/on/off passed'
        print(json.dumps({'method': 'Qt QScreen.grabWindow(0) on Windows', **results}))
    finally:
        set_capture_privacy(int(window.winId()), False)
        window.hide()
        backdrop.close()
        app.processEvents()


if __name__ == '__main__':
    main()
