"""Pictures of the panel, OFFSCREEN (outside IngeTrazo: its own theme and header are not there), in docs/shots/.

    INGETRAZO_SRC=<IngeTrazo source> QT_QPA_PLATFORM=offscreen python tools/shots.py
"""
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
if os.environ.get("INGETRAZO_SRC"):
    sys.path.insert(0, os.environ["INGETRAZO_SRC"])
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")        # the offscreen platform has no fonts of its own: boxes

from PySide6.QtGui import QColor, QPalette, QVector3D
from PySide6.QtWidgets import QApplication

from core.history import History
from core.scene import Scene

from plant_studio import texts
from plant_studio.panel import PlantPanel

app = QApplication.instance() or QApplication([])
app.setStyle("Fusion")
OUT = REPO / "docs" / "shots"
OUT.mkdir(parents=True, exist_ok=True)


class _Camera:
    target = QVector3D(0, 0, 0)


class _Viewport:
    def __init__(self, scene):
        self.history, self.camera = History(scene), _Camera()


class _App:
    def __init__(self):
        self.scene = Scene()
        self.viewport = _Viewport(self.scene)


def palette(dark: bool) -> QPalette:
    p = QPalette()
    if dark:
        p.setColor(QPalette.Window, QColor(45, 47, 52))
        p.setColor(QPalette.WindowText, QColor(225, 228, 232))
        p.setColor(QPalette.Base, QColor(37, 39, 43))
        p.setColor(QPalette.Text, QColor(225, 228, 232))
        p.setColor(QPalette.Button, QColor(58, 60, 66))
        p.setColor(QPalette.ButtonText, QColor(225, 228, 232))
        p.setColor(QPalette.Mid, QColor(120, 124, 130))
    else:
        p.setColor(QPalette.Window, QColor(240, 240, 242))
        p.setColor(QPalette.WindowText, QColor(30, 33, 38))
        p.setColor(QPalette.Base, QColor(255, 255, 255))
        p.setColor(QPalette.Text, QColor(30, 33, 38))
        p.setColor(QPalette.Button, QColor(228, 229, 232))
        p.setColor(QPalette.ButtonText, QColor(30, 33, 38))
        p.setColor(QPalette.Mid, QColor(130, 134, 140))
    return p


def shot(name, dark=False, expert=False, language="en", width=240):
    app.setPalette(palette(dark))
    texts.LANGUAGE = lambda: language
    panel = PlantPanel(_App(), persist=False)
    panel.resize(width, 400)
    panel.show()
    panel.set_expert(expert)
    app.processEvents()
    panel.resize(width, panel.widget().sizeHint().height() + 4)
    app.processEvents()
    ok = panel.grab().save(str(OUT / f"{name}.png"))
    print("OK" if ok else "FAIL", name)
    panel.close()


shot("simple-clar")
shot("simple-fosc", dark=True)
shot("expert-clar", expert=True)
shot("simple-clar-ca", language="ca")
shot("simple-clar-ample", width=360)
