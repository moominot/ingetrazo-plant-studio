# SPDX-License-Identifier: GPL-3.0-or-later
"""The Plant tool: it waits for a click in the drawing and plants there. The click is IngeTrazo's own (snapped to the
ground, a face or a point), and the tool stays on, so several plants are a click each, until Esc."""
from __future__ import annotations

import math

from PySide6.QtCore import Qt
from PySide6.QtGui import QVector3D

from tools.base import PlaneLock, Tool

from .texts import tr


class PlantTool(Tool):
    name = "Plant"
    description = "Plant a garden plant where you click."
    wireframe_color = (0.20, 0.55, 0.25, 1.0)     # the outline before the click is green
    wireframe_depth_tested = False                # and floats on top, like Place component

    def __init__(self, on_place, on_state=None, on_finish=None, on_size=None) -> None:
        self.on_size = on_size              # () -> (radius, height) of the plant the panel would plant now
        self.point = None                   # where the cursor is, snapped; None until the first hover
        self.on_place = on_place            # called with (point, viewport) at every click
        self.on_state = on_state            # told True when the tool is taken up, False when it is left
        self.on_finish = on_finish          # Esc: the panel puts the Select tool back

    def on_activate(self, viewport) -> None:
        self.name = tr("Plant")
        if self.on_state is not None:
            self.on_state(True)
        viewport.flash_status(tr("Click where to plant. Esc to finish."), 6000)

    def on_deactivate(self, viewport) -> None:
        if self.on_state is not None:
            self.on_state(False)

    def on_hover(self, ctx) -> None:
        self.point = QVector3D(ctx.world)
        ctx.viewport.update()

    def rubber_band_lines(self) -> list:
        """The plant's outline at the cursor: its circle on the ground, two dome arcs and a cross. A few dozen
        segments, so it costs nothing however heavy the plant is."""
        if self.point is None or self.on_size is None:
            return []
        return outline(self.point, *self.on_size())

    def on_click(self, ctx) -> None:
        self.on_place(ctx.world, ctx.viewport)

    def on_cancel(self, viewport) -> None:
        if self.on_finish is not None:
            self.on_finish()


def outline(at, radius: float, height: float, steps: int = 32) -> list:
    """Segments ``(a, b)`` of a plant's outline with its base at ``at``: the circle of its radius on the ground, the
    two vertical half-ellipses of its dome (radius x height) and a small cross at the base."""
    def ring(f):
        pts = [f(2 * math.pi * i / steps) for i in range(steps + 1)]
        return list(zip(pts[:-1], pts[1:]))

    x, y, z = at.x(), at.y(), at.z()
    out = ring(lambda t: QVector3D(x + radius * math.cos(t), y + radius * math.sin(t), z))
    half = steps // 2
    for dx, dy in ((1.0, 0.0), (0.0, 1.0)):
        arc = [QVector3D(x + dx * radius * math.cos(math.pi * i / half), y + dy * radius * math.cos(math.pi * i / half),
                         z + height * math.sin(math.pi * i / half)) for i in range(half + 1)]
        out += list(zip(arc[:-1], arc[1:]))
    c = min(0.1, radius * 0.2)
    out += [(QVector3D(x - c, y, z), QVector3D(x + c, y, z)), (QVector3D(x, y - c, z), QVector3D(x, y + c, z))]
    return out


class CoverTool(PlaneLock, Tool):
    """The Cover tool: draw a rectangle (two corners) or a silhouette (a click per point; Enter, or a click on the
    first point, closes it) on a wall, a face or the ground, and the climber grows over it. The surface is the face
    under the first click, or the plane an arrow key locks (``PlaneLock``). The tool stays on for the next drawing."""

    name = "Cover"
    description = "Cover a drawn rectangle or silhouette with a climbing plant."
    wireframe_color = (0.20, 0.55, 0.25, 1.0)
    wireframe_depth_tested = False
    CLOSE = 0.08                                   # a click this close to the first point closes the silhouette, m

    def __init__(self, on_cover, on_state=None, on_finish=None, get_shape=None) -> None:
        self.on_cover = on_cover                   # (points, normal, viewport): the drawing is done
        self.on_state = on_state
        self.on_finish = on_finish
        self.get_shape = get_shape or (lambda: "rectangle")      # "rectangle" or "silhouette"
        self.points: list = []
        self.start_point = None                    # PlaneLock reads these
        self.chain_first_point = None
        self.hover_point = None
        self.work_plane = None

    def _reset(self) -> None:
        self.points, self.start_point, self.chain_first_point = [], None, None
        self.hover_point, self.work_plane = None, None

    def on_activate(self, viewport) -> None:
        self._reset()
        self.name = tr("Cover")
        if self.on_state is not None:
            self.on_state(True)
        viewport.flash_status(tr("Draw the area to cover. Esc to finish."), 6000)

    def on_deactivate(self, viewport) -> None:
        self._reset()
        if self.on_state is not None:
            self.on_state(False)

    def plane_points(self) -> list:
        return list(self.points) + ([self.hover_point] if self.hover_point is not None else [])

    def _flat(self, p):
        """``p`` brought onto the drawing plane."""
        o, n = self.drawing_plane()
        n = QVector3D(n).normalized()
        return QVector3D(p) - n * QVector3D.dotProduct(QVector3D(p) - QVector3D(o), n)

    def on_hover(self, ctx) -> None:
        self.note_plane(ctx.viewport)
        self.hover_point = QVector3D(ctx.world)
        self.wireframe_color = self.lock_color()
        ctx.viewport.update()

    def on_click(self, ctx) -> None:
        self.note_plane(ctx.viewport)
        p = QVector3D(ctx.world)
        if not self.points:
            self.start_point = p
            self.chain_first_point = p
            self.work_plane = self.locked_work_plane(p)
            self.points.append(p)
            return
        if self.get_shape() == "rectangle":
            self.hover_point = p
            self._finish(self._rect(self._flat(p)), ctx.viewport)
            return
        if len(self.points) >= 3 and (p - self.points[0]).length() < self.CLOSE:
            self._finish(list(self.points), ctx.viewport)
            return
        self.points.append(p)

    def on_key(self, viewport, key: int, modifiers) -> bool:
        if key in (Qt.Key_Return, Qt.Key_Enter) and self.get_shape() == "silhouette" and len(self.points) >= 3:
            self._finish(list(self.points), viewport)
            return True
        if key == Qt.Key_Backspace and self.points:
            self.points.pop()
            if not self.points:
                self._reset()
            viewport.update()
            return True
        return False

    def on_cancel(self, viewport) -> None:
        if self.points:                            # the first Esc drops the drawing, the next leaves the tool
            self._reset()
            viewport.update()
        elif self.on_finish is not None:
            self.on_finish()

    def axes(self):
        from .climber import frame_for
        return frame_for(self.drawing_plane()[1])

    def _rect(self, far) -> list:
        a = self._flat(self.points[0])
        u, v, _n = self.axes()
        d = far - a
        du, dv = QVector3D.dotProduct(d, u), QVector3D.dotProduct(d, v)
        return [a, a + u * du, a + u * du + v * dv, a + v * dv]

    def _finish(self, corners: list, viewport) -> None:
        normal = QVector3D(self.drawing_plane()[1]).normalized()
        flat = [self._flat(p) for p in corners]
        self._reset()
        self.on_cover(flat, normal, viewport)
        viewport.update()

    def rubber_band_lines(self) -> list:
        if not self.points or self.hover_point is None:
            return []
        if self.get_shape() == "rectangle":
            c = self._rect(self._flat(self.hover_point))
            return list(zip(c, c[1:] + c[:1]))
        pts = [self._flat(p) for p in self.points] + [self._flat(self.hover_point)]
        lines = list(zip(pts[:-1], pts[1:]))
        if len(self.points) >= 2:
            lines.append((pts[-1], pts[0]))        # where it would close
        return lines
