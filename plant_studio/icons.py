# SPDX-License-Identifier: GPL-3.0-or-later
"""Icons in the style of IngeTrazo's own, drawn by code in a 48 box (the base is the style guide's): the theme's ink
and one detail in the accent colour. No emoji, no pictures."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QIconEngine, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QApplication

_PX = 48
_WIDTH = 3.0 * 0.65                   # as IngeTrazo draws it: about 1 px at 24 px


def _ink() -> QColor:
    try:
        from views.theme import icon_ink
        return icon_ink()
    except Exception:  # noqa: BLE001 - outside the app
        app = QApplication.instance()
        if app is not None:
            c = app.palette().windowText().color()
            return QColor(c.red(), c.green(), c.blue())
        return QColor(40, 44, 52)


def _accent() -> QColor:
    try:
        from views.theme import accent_color
        return accent_color()
    except Exception:  # noqa: BLE001
        return QColor(232, 116, 42)


def _pen(color: QColor, width: float = _WIDTH) -> QPen:
    pen = QPen(color, width)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    return pen


def _fill(p: QPainter, shape, alpha: int = 70) -> None:
    """``shape`` (a path) filled with the accent, faint, then outlined with the ink."""
    c = _accent()
    c.setAlpha(alpha)
    p.fillPath(shape, c)
    p.drawPath(shape)


def _dot(p: QPainter, x: float, y: float, r: float = 3.0) -> None:
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(_accent())
    p.drawEllipse(QPointF(x, y), r, r)
    p.restore()


def _leaf_path(x0, y0, x1, y1, bulge) -> QPainterPath:
    """A leaf from its base (x0, y0) to its tip (x1, y1): two curves bulging ``bulge`` to either side."""
    dx, dy = x1 - x0, y1 - y0
    n = (dy, -dx)
    path = QPainterPath(QPointF(x0, y0))
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    path.quadTo(QPointF(mx + n[0] * bulge, my + n[1] * bulge), QPointF(x1, y1))
    path.quadTo(QPointF(mx - n[0] * bulge, my - n[1] * bulge), QPointF(x0, y0))
    return path


def _shape(p, ink):                      # the dome the plant fills
    path = QPainterPath(QPointF(6, 38))
    path.cubicTo(QPointF(6, 6), QPointF(42, 6), QPointF(42, 38))
    path.closeSubpath()
    _fill(p, path, 50)
    _dot(p, 24, 38 - 0.0, 2.6)


def _leaves(p, ink):
    _fill(p, _leaf_path(10, 38, 36, 10, 0.2), 80)
    p.drawLine(QPointF(10, 38), QPointF(30, 17))


def _stems(p, ink):
    for x in (9, 24, 39):
        p.drawLine(QPointF(24, 41), QPointF(x, 12))
        _dot(p, x, 11, 3.0)


def _flowers(p, ink):
    import math
    for i in range(5):
        a = math.radians(90 + i * 72)
        p.drawEllipse(QPointF(24 + 10 * math.cos(a), 24 - 10 * math.sin(a)), 6.5, 6.5)
    _dot(p, 24, 24, 4.2)


def _detail(p, ink):                     # a triangle cut up: what the budget buys
    path = QPainterPath(QPointF(24, 6))
    path.lineTo(QPointF(6, 40))
    path.lineTo(QPointF(42, 40))
    path.closeSubpath()
    _fill(p, path, 40)
    p.drawLine(QPointF(15, 23), QPointF(33, 23))
    p.drawLine(QPointF(24, 40), QPointF(15, 23))
    p.drawLine(QPointF(24, 40), QPointF(33, 23))


def _plant(p, ink):                      # a shrub: the panel's icon
    p.drawLine(QPointF(24, 42), QPointF(24, 22))
    p.drawLine(QPointF(24, 36), QPointF(14, 24))
    p.drawLine(QPointF(24, 34), QPointF(35, 21))
    _fill(p, _leaf_path(24, 22, 24, 6, 0.28), 90)
    _fill(p, _leaf_path(14, 24, 5, 12, 0.3), 70)
    _fill(p, _leaf_path(35, 21, 43, 9, 0.3), 70)
    p.drawLine(QPointF(8, 42), QPointF(40, 42))


def _save(p, ink):                       # an arrow going into a tray
    p.drawLine(QPointF(24, 8), QPointF(24, 28))
    p.drawPolyline([QPointF(15, 20), QPointF(24, 29), QPointF(33, 20)])
    p.drawPolyline([QPointF(9, 30), QPointF(9, 41), QPointF(39, 41), QPointF(39, 30)])
    _dot(p, 24, 8, 3.0)


def _open(p, ink):                       # an arrow coming out of a tray
    p.drawLine(QPointF(24, 29), QPointF(24, 9))
    p.drawPolyline([QPointF(15, 17), QPointF(24, 8), QPointF(33, 17)])
    p.drawPolyline([QPointF(9, 30), QPointF(9, 41), QPointF(39, 41), QPointF(39, 30)])
    _dot(p, 24, 29, 3.0)


def _reset(p, ink):                      # a circular arrow
    rect = QRectF(10, 10, 28, 28)
    p.drawArc(rect, 100 * 16, 270 * 16)
    p.drawPolyline([QPointF(18, 7), QPointF(24, 11), QPointF(19, 16)])
    _dot(p, 24, 24, 2.4)


def _expert(p, ink):                     # three sliders
    for y, x in ((12, 30), (24, 17), (36, 26)):
        p.drawLine(QPointF(8, y), QPointF(40, y))
        p.save()
        p.setBrush(_accent())
        p.drawEllipse(QPointF(x, y), 4.2, 4.2)
        p.restore()


def _help(p, ink):
    p.save()
    f = p.font()
    f.setPixelSize(34)
    f.setBold(True)
    p.setFont(f)
    p.setPen(ink)
    p.drawText(QRectF(0, 0, 48, 46), Qt.AlignCenter, "?")
    p.restore()
    _dot(p, 24, 41, 0.1)


def _cover(p, ink):                      # a wall with a leafy corner: what a climber covers
    p.drawRect(QRectF(7, 8, 34, 32))
    _fill(p, _leaf_path(7, 40, 22, 22, 0.3), 90)
    _fill(p, _leaf_path(7, 40, 28, 38, 0.3), 70)
    _fill(p, _leaf_path(15, 30, 14, 14, 0.3), 70)
    _dot(p, 34, 14, 2.6)


def _rectangle(p, ink):
    p.drawRect(QRectF(8, 12, 32, 24))
    _dot(p, 8, 12, 2.6)
    _dot(p, 40, 36, 2.6)


def _silhouette(p, ink):
    path = QPainterPath(QPointF(8, 34))
    path.lineTo(QPointF(14, 14))
    path.lineTo(QPointF(26, 22))
    path.lineTo(QPointF(36, 8))
    path.lineTo(QPointF(41, 32))
    path.closeSubpath()
    p.drawPath(path)
    _dot(p, 8, 34, 2.6)


def _cactus(p, ink):                     # a columnar cactus with two arms
    body = QPainterPath(QPointF(20, 42))
    body.lineTo(QPointF(20, 10))
    body.quadTo(QPointF(24, 4), QPointF(28, 10))
    body.lineTo(QPointF(28, 42))
    _fill(p, body, 70)
    arm = QPainterPath(QPointF(20, 30))
    arm.lineTo(QPointF(12, 30))
    arm.lineTo(QPointF(12, 18))
    p.drawPath(arm)
    arm2 = QPainterPath(QPointF(28, 26))
    arm2.lineTo(QPointF(36, 26))
    arm2.lineTo(QPointF(36, 14))
    p.drawPath(arm2)
    _dot(p, 24, 7, 2.4)
    p.drawLine(QPointF(8, 42), QPointF(40, 42))


def _tree(p, ink):                       # a trunk under a round crown
    p.drawLine(QPointF(24, 42), QPointF(24, 26))
    p.drawLine(QPointF(24, 34), QPointF(31, 28))
    crown = QPainterPath()
    crown.addEllipse(QPointF(24, 17), 15, 12)
    _fill(p, crown, 70)
    _dot(p, 18, 15, 2.2)
    _dot(p, 29, 19, 2.2)
    p.drawLine(QPointF(14, 42), QPointF(34, 42))


def _dice(p, ink):                       # a die
    p.drawRoundedRect(QRectF(8, 8, 32, 32), 6, 6)
    for x, y in ((17, 17), (31, 31), (31, 17), (17, 31)):
        _dot(p, x, y, 3.0)


_DRAW = {"dice": _dice, "tree": _tree, "cover": _cover, "rectangle": _rectangle, "silhouette": _silhouette, "cactus": _cactus, "plant": _plant, "shape": _shape, "leaves": _leaves, "stems": _stems, "flowers": _flowers,
         "budget": _detail, "save": _save, "open": _open, "reset": _reset, "expert": _expert, "help": _help}


class _Engine(QIconEngine):
    """Paints the drawing at whatever size is asked, with the ink and the accent of the moment."""

    def __init__(self, key: str) -> None:
        super().__init__()
        self._key = key

    def clone(self):
        return _Engine(self._key)

    def key(self):
        return "ingetrazo-ext-icon"

    def paint(self, painter, rect, mode, state):
        draw = _DRAW.get(self._key)
        if draw is None:
            return
        ink = _ink()
        painter.save()
        if mode == QIcon.Disabled:
            painter.setOpacity(painter.opacity() * 0.35)        # all of it: half of it lit looks usable
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.translate(rect.x(), rect.y())
        painter.scale(rect.width() / _PX, rect.height() / _PX)
        painter.setPen(_pen(ink))
        painter.setBrush(Qt.NoBrush)
        draw(painter, ink)
        painter.restore()

    def pixmap(self, size, mode, state):
        pm = QPixmap(size)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        self.paint(p, QRect(QPoint(0, 0), size), mode, state)
        p.end()
        return pm


def icon(key: str) -> QIcon:
    """The icon for ``key`` (a null icon for an unknown key)."""
    return QIcon(_Engine(key)) if key in _DRAW else QIcon()


def panel_icon(app, key: str) -> dict:
    """``{"icon": icon(key)}`` to splat into ``app.add_panel(...)`` when this IngeTrazo takes one."""
    import inspect
    try:
        if "icon" in inspect.signature(app.add_panel).parameters:
            return {"icon": icon(key)}
    except (TypeError, ValueError):
        pass
    return {}
