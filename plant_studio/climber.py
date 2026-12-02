# SPDX-License-Identifier: GPL-3.0-or-later
"""The climber engine: ivy and other climbing plants that cover a drawn outline (a rectangle on a wall, a silhouette).

The outline lives in a frame of the surface: ``u`` along it, ``v`` up it (on a wall) and the normal out of it. Thin
vines grow up from the bottom of the outline, branching, and stay inside it; leaves sit along the vines and fill the
gaps; flowers, if asked, are scattered in small groups. The cost is bounded by ``budget.triangles``: vines and flowers
first, leaves fill the rest. Same settings, same outline and same variant give the same plant.

The result is a component whose matrix is the surface frame, so the geometry is built flat in its own (u, v) plane.
"""
from __future__ import annotations

import math
import random

from . import params
from .engine import LEAF_TONES, _norm, hide_outline

STEP = 0.12            # length of a vine segment, m
MAX_VINE = 8.0         # a vine never grows longer than this, m


def frame_for(normal):
    """``(u, v, n)`` of a surface with this normal: on a wall ``v`` is UP; on a floor or ceiling ``u`` is world X."""
    from PySide6.QtGui import QVector3D
    n = _norm(QVector3D(normal))
    up = QVector3D(0, 0, 1)
    if abs(n.z()) < 0.9:
        v = _norm(up - n * QVector3D.dotProduct(up, n))
        u = _norm(QVector3D.crossProduct(v, n))
    else:
        u = QVector3D(1, 0, 0)
        u = _norm(u - n * QVector3D.dotProduct(u, n))
        v = _norm(QVector3D.crossProduct(n, u))
    return u, v, n


def area(poly) -> float:
    """Area of a (u, v) polygon, m²."""
    a = 0.0
    for i, (x0, y0) in enumerate(poly):
        x1, y1 = poly[(i + 1) % len(poly)]
        a += x0 * y1 - x1 * y0
    return abs(a) / 2.0


def contains(poly, x: float, y: float) -> bool:
    """Whether (x, y) is inside the polygon (even-odd)."""
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def material_names(name: str, values: dict | None = None) -> list:
    v = params.resolve(values)
    names = [f"{name} - stems"]
    names += [f"{name} - leaves" + (f" ({t})" if t else "") for t, _ in LEAF_TONES] if v["leaves.variation"] > 0 \
        else [f"{name} - leaves"]
    if v["cover.flowers"]:
        names.append(f"{name} - flowers")
    return names


def build(outline, frame, values: dict | None = None, name: str = "Climber", materials: dict | None = None):
    """A component with the climber covering ``outline`` (a list of (u, v) points, at least three).

    ``frame`` is ``(origin, u, v, n)`` as QVector3D: where the outline's (0, 0) is in the drawing and its axes. The
    component's matrix is that frame, so the mesh itself is flat on z = 0 (plus the offset). ``materials`` is the
    document's registry, as in ``engine.build``."""
    from PySide6.QtGui import QMatrix4x4, QVector3D
    from core.group import Group
    from core.materials import Material, register
    from core.mesh import Mesh

    if len(outline) < 3 or area(outline) < 1e-4:
        raise ValueError("the outline has no area")
    v = params.resolve(values)
    rnd = random.Random(v["shape.seed"])
    leaf_len, leaf_w, fold, var = v["leaves.length"], v["leaves.width"], v["leaves.fold"], v["leaves.variation"]
    flat, off = v["cover.flat"], v["cover.offset"]
    two_sided = v["budget.two_sided"]
    leaf_col, stem_col, flower_col = v["leaves.colour"], v["stems.colour"], v["flowers.colour"]
    ez = QVector3D(0, 0, 1)
    mesh = Mesh()
    paints: dict = {}

    def paint(role, col, tone=""):
        key = (role, tone)
        if key not in paints:
            if materials is None:
                paints[key] = {"color": tuple(col) + (1.0,)}
            else:
                label = f"{name} - {role}" + (f" ({tone})" if tone else "")
                mat = Material(label, color=tuple(col), finish="matte")
                paints[key] = materials[register(materials, mat)].face_attrs()
        return paints[key]

    def add(pts, attrs, ref, hide=False):
        n = QVector3D.crossProduct(pts[1] - pts[0], pts[2] - pts[0])
        if QVector3D.dotProduct(n, ref) < 0:
            pts = pts[::-1]
        f = mesh.add_face(pts)
        f.attrs.update(attrs)
        if hide:
            hide_outline(mesh, f)
        if two_sided:
            f.attrs["back"] = True

    def tone_of():
        if var <= 0:
            return paint("leaves", leaf_col)
        t = rnd.uniform(-1.0, 1.0)
        tone, sign = LEAF_TONES[0] if t < -0.33 else LEAF_TONES[2] if t > 0.33 else LEAF_TONES[1]
        return paint("leaves", tuple(min(1.0, max(0.0, c * (1 + sign * var))) for c in leaf_col), tone)

    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    A = area(outline)
    budget = v["budget.triangles"]

    # -- vines: from the bottom of the outline upwards, branching, never leaving it
    thick = 0.004 * v["stems.thickness"] + 0.001
    vine_budget = int(budget * 0.3) // 6                      # segments
    n_flowers = int(round(v["cover.flowers"] * A))
    segments: list = []                                       # [(a, b)] in (u, v)

    def start_points():
        n = max(1, int(round((x1 - x0) / max(0.1, v["cover.vines"]))))
        out = []
        for k in range(n):
            x = x0 + (k + rnd.uniform(0.15, 0.85)) * (x1 - x0) / n
            y = y0
            while y < y1 and not contains(outline, x, y):
                y += 0.03
            if y < y1:
                out.append((x, y))
        return out or [((x0 + x1) / 2, (y0 + y1) / 2)]

    def grow(x, y, heading, depth):
        length = 0.0
        while length < MAX_VINE and len(segments) < vine_budget:
            heading += rnd.gauss(0, 0.45) + (math.pi / 2 - heading) * 0.25      # wander, but climb
            nx, ny = x + STEP * math.cos(heading), y + STEP * math.sin(heading)
            if not contains(outline, nx, ny):
                heading = math.pi / 2 + rnd.uniform(-0.6, 0.6)
                nx, ny = x + STEP * math.cos(heading), y + STEP * math.sin(heading)
                if not contains(outline, nx, ny):
                    return
            segments.append(((x, y), (nx, ny)))
            if depth < 2 and rnd.random() < 0.12:
                grow(nx, ny, heading + rnd.choice((-1, 1)) * rnd.uniform(0.7, 1.1), depth + 1)
            x, y, length = nx, ny, length + STEP

    for x, y in start_points():
        grow(x, y, math.pi / 2 + rnd.uniform(-0.3, 0.3), 0)

    stem_attrs = paint("stems", stem_col)
    for (ax, ay), (bx, by) in segments:
        a, b = QVector3D(ax, ay, off * 0.5), QVector3D(bx, by, off * 0.5)
        t = _norm(b - a)
        s = _norm(QVector3D.crossProduct(t, ez))
        w = _norm(QVector3D.crossProduct(s, t))
        ring0 = [a + (s * math.cos(q) + w * math.sin(q)) * thick for q in (0, 2.094, 4.189)]
        ring1 = [b + (s * math.cos(q) + w * math.sin(q)) * thick * 0.9 for q in (0, 2.094, 4.189)]
        for k in range(3):
            k2 = (k + 1) % 3
            ref = (ring0[k] + ring0[k2] + ring1[k] + ring1[k2]) * 0.25 - (a + b) * 0.5
            add([ring0[k], ring0[k2], ring1[k2]], stem_attrs, ref, hide=True)
            add([ring0[k], ring1[k2], ring1[k]], stem_attrs, ref, hide=True)

    # -- leaves: along the vines and filling the gaps
    leaf_budget = (budget - len(segments) * 6 - n_flowers * 10) // 2
    n_leaves = max(0, min(int(v["cover.density"] * A), leaf_budget))

    def leaf(px, py):
        theta = rnd.uniform(0, 2 * math.pi)
        if rnd.random() < 0.5:                                # ivy hangs: many leaves point down
            theta = -math.pi / 2 + rnd.gauss(0, 0.9)
        ll = leaf_len * rnd.uniform(0.75, 1.2)
        lift = (1.0 - flat) * rnd.uniform(0.2, 1.0)
        d = _norm(QVector3D(math.cos(theta), math.sin(theta), lift))
        p = QVector3D(px, py, off + rnd.uniform(0.0, 0.03 + leaf_len * 0.4 * (1.0 - flat)))
        w = _norm(QVector3D.crossProduct(d, ez))
        n = _norm(QVector3D.crossProduct(w, d))
        if n.z() < 0:
            n = -n
        lw = ll * leaf_w
        tip, mid = p + d * ll, p + d * ll * 0.45
        wl, wr = mid + w * (lw / 2) + n * (lw * fold), mid - w * (lw / 2) + n * (lw * fold)
        col = tone_of()
        add([p, wr, tip], col, n, hide=True)
        add([p, tip, wl], col, n, hide=True)

    along = min(n_leaves * 55 // 100, len(segments) * 6) if segments else 0
    made = 0
    for _ in range(along):
        (ax, ay), (bx, by) = segments[rnd.randrange(len(segments))]
        t = rnd.random()
        px = ax + (bx - ax) * t + rnd.gauss(0, leaf_len * 0.5)
        py = ay + (by - ay) * t + rnd.gauss(0, leaf_len * 0.5)
        if contains(outline, px, py):
            leaf(px, py)
            made += 1
    rest = n_leaves - made                                   # the gaps: a jittered grid, so none is bare
    cell = math.sqrt(A / max(1, rest))
    gx = int(math.ceil((x1 - x0) / cell)) + 1
    gy = int(math.ceil((y1 - y0) / cell)) + 1
    cells = [(i, j) for i in range(gx) for j in range(gy)]
    rnd.shuffle(cells)
    for i, j in cells:
        if made >= n_leaves:
            break
        px, py = x0 + (i + rnd.random()) * cell, y0 + (j + rnd.random()) * cell
        if contains(outline, px, py):
            leaf(px, py)
            made += 1

    # -- flowers: five-petal stars in small groups
    per_site = max(1, v["flowers.group"])
    site = None
    for k in range(n_flowers):
        if k % per_site == 0:
            for _ in range(40):
                site = (rnd.uniform(x0, x1), rnd.uniform(y0, y1))
                if contains(outline, *site):
                    break
        fx, fy = site[0] + rnd.gauss(0, 0.07), site[1] + rnd.gauss(0, 0.07)
        if not contains(outline, fx, fy):
            fx, fy = site
        big = v["flowers.size"] * rnd.uniform(0.8, 1.2)
        f0 = QVector3D(fx, fy, off + 0.045)
        top = f0 + ez * (big * 0.3)
        rot = rnd.uniform(0, math.pi)
        ring = [f0 + QVector3D(math.cos(rot + i * math.pi / 5), math.sin(rot + i * math.pi / 5), 0)
                * (big if i % 2 == 0 else big * 0.45) for i in range(10)]
        col = paint("flowers", flower_col)
        for i in range(10):
            add([top, ring[i], ring[(i + 1) % 10]], col, ez, hide=True)

    origin, u, vv, n = frame
    m = QMatrix4x4(u.x(), vv.x(), n.x(), origin.x(),
                   u.y(), vv.y(), n.y(), origin.y(),
                   u.z(), vv.z(), n.z(), origin.z(),
                   0, 0, 0, 1)
    group = Group(mesh, name=name)
    group.xform = m
    return group
