# SPDX-License-Identifier: GPL-3.0-or-later
"""The shrub engine: a rounded plant from a dict of settings (see params.py).

Many stems rise from the base to tufts of 3D folded leaves (2 triangles each)
that fill a dome; flowers are five-petal stars (10 triangles) at the tufts. The
plant costs what ``budget.triangles`` allows: stems and flowers first, leaves
fill the rest. The same settings and variant always give the same plant.

The result is a component (``xform`` set) so its copies share one mesh. IngeTrazo's
``core`` modules are imported when a plant is built, not before.
"""
from __future__ import annotations

import math
import random

from . import params

#: How far past the dome a leaf may reach (a fraction of it).
DOME_MARGIN = 1.08


def hide_outline(mesh, face) -> None:
    """Hide the edges of a foliage face: in the 3D view the dark outline of thousands of small leaves would drown
    their colour (the edge is drawn on top of every triangle). Hidden edges draw neither as lines nor as profiles."""
    loop = face.loop
    for i in range(len(loop)):
        e = mesh.find_edge(loop[i], loop[(i + 1) % len(loop)])
        if e is not None:
            e.hidden = True


def _norm(v):
    n = v.length()
    return v / n if n > 1e-9 else type(v)(0, 0, 1)


def triangles(group) -> int:
    """Triangles of the plant's mesh (a quad counts two)."""
    return sum(len(f.vertices) - 2 for f in group.mesh.faces)


#: The leaf's tones, by name suffix and by how much of the colour they keep (``leaves.variation`` is the spread).
LEAF_TONES = (("dark", -1), ("", 0), ("light", 1))


def material_names(name: str, values: dict | None = None) -> list:
    """The material names a plant called ``name`` asks for (before the registry renames a clash)."""
    v = params.resolve(values)
    names = [f"{name} - stems"]
    names += [f"{name} - leaves" + (f" ({t})" if t else "") for t, _ in LEAF_TONES] if v["leaves.variation"] > 0 \
        else [f"{name} - leaves"]
    if v["flowers.count"]:
        names.append(f"{name} - flowers")
    return names


def build(values: dict | None = None, name: str = "Plant", materials: dict | None = None):
    """A new component group with the plant. ``values`` may be partial: the rest is the default.

    ``materials`` is the document's material registry (``scene.materials``). Given, the stems, the
    leaves (in three tones) and the flowers wear NAMED materials ("<name> - leaves"…), registered
    there, so that editing one in IngeTrazo recolours every plant that wears it. Without it the
    faces only carry their colour."""
    from PySide6.QtGui import QMatrix4x4, QVector3D
    from core.group import Group
    from core.materials import Material, register
    from core.mesh import Mesh

    v = params.resolve(values)
    radius, height = v["shape.radius"], v["shape.height"]
    leaf_len, leaf_w = v["leaves.length"], v["leaves.width"]
    fold, var = v["leaves.fold"], v["leaves.variation"]
    leaf_col, stem_col, flower_col = v["leaves.colour"], v["stems.colour"], v["flowers.colour"]
    clusters, n_flowers = v["stems.count"], v["flowers.count"]
    per_site = max(1, v["flowers.group"])
    rnd = random.Random(v["shape.seed"])
    two_sided = v["budget.two_sided"]

    mesh = Mesh()
    up = QVector3D(0, 0, 1)
    centre = QVector3D(0, 0, height * 0.5)

    paints: dict = {}

    def paint(role, col, tone=""):
        """The attrs of a face of this role: a named material of the registry, or just the colour."""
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

    def tone_of(col, amount):
        """A leaf's tone, dark / medium / light, by chance; the colour of each is the base times 1 ± amount."""
        t = rnd.uniform(-1.0, 1.0)
        tone, sign = LEAF_TONES[0] if t < -0.33 else LEAF_TONES[2] if t > 0.33 else LEAF_TONES[1]
        if amount <= 0:
            return paint("leaves", col)
        shade = tuple(min(1.0, max(0.0, c * (1 + sign * amount))) for c in col)
        return paint("leaves", shade, tone)

    def inside(p, k=DOME_MARGIN):
        """p kept in the dome (a little past it) and off the ground."""
        q = QVector3D((p.x() - centre.x()) / radius, (p.y() - centre.y()) / radius,
                      (p.z() - centre.z()) / (height * 0.5))
        if q.length() > k:
            p = centre + (p - centre) * (k / q.length())
        p.setZ(max(p.z(), 0.04 * height))
        return p

    def ball(c, rad):
        d = _norm(QVector3D(rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)))
        return c + d * (rad * rnd.random() ** (1 / 3))

    # Where each stem ends: inside the dome, not too low.
    targets = []
    while len(targets) < clusters:
        d = _norm(QVector3D(rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)))
        r = rnd.uniform(0.65, 1.0) ** 0.5
        c = centre + QVector3D(d.x() * radius * r, d.y() * radius * r, d.z() * height * 0.5 * r)
        if c.z() > height * 0.28:
            targets.append(c)

    budget = v["budget.triangles"]
    stem_tris = clusters * 2 * 6
    flower_tris = n_flowers * 10
    per = max(1, (budget - stem_tris - flower_tris) // 2 // clusters)
    thick = 0.009 * v["stems.thickness"]
    ends = []
    for c in targets:
        base = QVector3D(rnd.uniform(-.04, .04), rnd.uniform(-.04, .04), 0)
        out = QVector3D(c.x(), c.y(), 0)
        mid = base + (c - base) * 0.5 - out * 0.12 + QVector3D(0, 0, 0.05)      # a slight arch
        path = [base, mid, c]
        for i in range(2):
            a, b = path[i], path[i + 1]
            t = _norm(b - a)
            s = _norm(QVector3D.crossProduct(t, up) if abs(t.z()) < .95 else QVector3D(1, 0, 0))
            u = _norm(QVector3D.crossProduct(s, t))
            r0 = thick * (1 - i * 0.6) + 0.0012
            r1 = thick * (1 - (i + 1) * 0.6) + 0.0012
            ang = (0, 2.094, 4.189)
            ring0 = [a + (s * math.cos(q) + u * math.sin(q)) * r0 for q in ang]
            ring1 = [b + (s * math.cos(q) + u * math.sin(q)) * r1 for q in ang]
            for k in range(3):
                k2 = (k + 1) % 3
                ref = (ring0[k] + ring0[k2] + ring1[k] + ring1[k2]) * 0.25 - (a + b) * 0.5
                add([ring0[k], ring0[k2], ring1[k2]], paint("stems", stem_col), ref, hide=True)
                add([ring0[k], ring1[k2], ring1[k]], paint("stems", stem_col), ref, hide=True)
        ends.append(c)
        for j in range(per):
            if j % 5 < 3:                                 # most leaves along the last stretch of the stem
                p = ball(mid + (c - mid) * rnd.uniform(0.15, 1.0), leaf_len * 0.8)
            else:                                         # the rest, in a wider tuft at the tip
                p = ball(c, leaf_len * 1.4)
            p = inside(p)
            outward = _norm(p - centre + up * 0.25 * radius)
            d = _norm(outward * 0.8 + QVector3D(rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), rnd.uniform(-.4, .4)))
            ll = leaf_len * rnd.uniform(0.7, 1.2)
            if (p + d * ll).z() < 0.02:                   # no leaf under the ground
                d = _norm(QVector3D(d.x(), d.y(), abs(d.z()) + 0.3))
            w = _norm(QVector3D.crossProduct(d, up if abs(d.z()) < .95 else QVector3D(1, 0, 0)))
            n = _norm(QVector3D.crossProduct(w, d))
            if QVector3D.dotProduct(n, outward + up * 0.3) < 0:
                n = -n
            lw = ll * leaf_w
            tip = p + d * ll
            mid_l = p + d * ll * 0.45
            wl = mid_l + w * (lw / 2) + n * (lw * fold)
            wr = mid_l - w * (lw / 2) + n * (lw * fold)
            col = tone_of(leaf_col, var)
            add([p, wr, tip], col, n, hide=True)
            add([p, tip, wl], col, n, hide=True)

    # Flowers: five-petal stars, in groups at the tips of some stems.
    site = None
    for k in range(n_flowers):
        if k % per_site == 0:
            site = ends[rnd.randrange(len(ends))]
        f0 = inside(ball(site, leaf_len * 0.55), 1.12)
        nrm = _norm(_norm(f0 - centre) * 0.8 + up * 0.5 + QVector3D(rnd.uniform(-.25, .25), rnd.uniform(-.25, .25), 0))
        s = _norm(QVector3D.crossProduct(nrm, up if abs(nrm.z()) < .95 else QVector3D(1, 0, 0)))
        u = _norm(QVector3D.crossProduct(nrm, s))
        big = v["flowers.size"] * rnd.uniform(0.8, 1.2)
        top = f0 + nrm * (big * 0.3)
        ring = [f0 + (s * math.cos(i * math.pi / 5) + u * math.sin(i * math.pi / 5)) * (big if i % 2 == 0 else big * 0.45)
                for i in range(10)]
        col = paint("flowers", flower_col)
        for i in range(10):
            add([top, ring[i], ring[(i + 1) % 10]], col, nrm, hide=True)

    group = Group(mesh, name=name)
    group.xform = QMatrix4x4()
    return group
