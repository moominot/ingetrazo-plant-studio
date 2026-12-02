"""A contact sheet of built-in presets, drawn OFFSCREEN with a plain painter's algorithm (no IngeTrazo viewport: flat
shading, no lights). Only to look at shapes and colours.

    INGETRAZO_SRC=<IngeTrazo source> QT_QPA_PLATFORM=offscreen python tools/contact.py [id-prefix ...]
"""
import math
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
if os.environ.get("INGETRAZO_SRC"):
    sys.path.insert(0, os.environ["INGETRAZO_SRC"])
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPolygonF, QVector3D
from PySide6.QtWidgets import QApplication

from plant_studio import cactus, climber, engine, params, presets, tree

app = QApplication.instance() or QApplication([])
CELL = 300


def built(preset):
    v = preset["values"]
    mode = params.engine_of(v)
    if mode == "climber":
        u, vv, n = climber.frame_for(QVector3D(0, -1, 0))
        g = climber.build([(0, 0), (2.4, 0), (2.4, 1.6), (1.2, 2.4), (0, 1.6)], (QVector3D(0, 0, 0), u, vv, n), v)
    else:
        g = {"cactus": cactus, "tree": tree}.get(mode, engine).build(v)
    return g, mode


def draw(p, g, mode, ox, oy):
    yaw, pitch = (0.0, 0.0) if mode == "climber" else (math.radians(35), math.radians(18))
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    m = g.xform

    def proj(q):
        w = m.map(q)
        x, y, z = w.x(), w.y(), w.z()
        x, y = x * cy - y * sy, x * sy + y * cy
        return x, z * cp - y * sp, y * cp + z * sp                 # screen x, screen up, depth
    faces = []
    for f in g.mesh.faces:
        pts = [proj(q) for q in f.vertices]
        faces.append((sum(q[2] for q in pts) / len(pts), pts, f.attrs.get("color", (0.5, 0.5, 0.5, 1))))
    xs = [q[0] for _d, pts, _c in faces for q in pts]
    ys = [q[1] for _d, pts, _c in faces for q in pts]
    s = (CELL - 30) / max(max(xs) - min(xs), max(ys) - min(ys), 0.01)
    cx, cyy = (max(xs) + min(xs)) / 2, min(ys)
    for _d, pts, col in sorted(faces, key=lambda t: -t[0]):
        poly = QPolygonF([QPointF(ox + CELL / 2 + (q[0] - cx) * s, oy + CELL - 12 - (q[1] - cyy) * s) for q in pts])
        c = QColor.fromRgbF(*[min(1.0, c) for c in col[:3]])
        p.setBrush(c.darker(105))
        p.setPen(c.darker(150))
        p.drawPolygon(poly)


want = sys.argv[1:]
chosen = [x for x in presets.builtin() if not want or any(x["id"].startswith(w) for w in want)]
cols = 4
rows = math.ceil(len(chosen) / cols)
img = QImage(cols * CELL, rows * CELL, QImage.Format_RGB32)
img.fill(QColor(236, 238, 240))
p = QPainter(img)
p.setRenderHint(QPainter.Antialiasing)
for i, pre in enumerate(chosen):
    g, mode = built(pre)
    ox, oy = (i % cols) * CELL, (i // cols) * CELL
    p.setPen(QColor(60, 60, 60))
    p.drawText(ox + 8, oy + 16, f"{pre['name']}  ({engine.triangles(g)} tris)")
    draw(p, g, mode, ox, oy)
p.end()
out = REPO / "docs" / "shots"
out.mkdir(parents=True, exist_ok=True)
name = "contact-" + ("-".join(want) if want else "all") + ".png"
img.save(str(out / name))
print(out / name)
