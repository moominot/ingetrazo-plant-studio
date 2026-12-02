# SPDX-License-Identifier: GPL-3.0-or-later
"""The tree engine: a trunk that forks, branches that branch again, and foliage in clumps at the twig tips.

Shape of a species comes from a few settings (see params.py):

* the trunk: height, thickness, lean and twist, and ``tree.leaders`` (an olive splits into several stems low down);
* the branching: ``tree.branches`` primary branches leave the top of the trunk at ``tree.spread`` degrees from the
  vertical (a stone pine's are nearly flat, a lemon tree's steep), ``tree.fine`` more generations fork off them, and
  ``tree.droop`` bends the twigs down or up;
* the crown: round, umbrella or conical, which only limits how far the branches may reach;
* the foliage: ``leaves.length`` and friends; every twig tip carries a clump of leaves bursting outwards from it, so
  the crown reads as a mass, not as scattered leaves.

Like the other engines the cost is bounded by ``budget.triangles``: wood and flowers first, leaves fill the rest. The
result is a component, as in ``engine.build``.
"""
from __future__ import annotations

import math
import random

from . import params
from .engine import LEAF_TONES, _norm, hide_outline

CROWNS = ("round", "umbrella", "conical")


def material_names(name: str, values: dict | None = None) -> list:
    v = params.resolve(values)
    names = [f"{name} - trunk"]
    names += [f"{name} - leaves" + (f" ({t})" if t else "") for t, _ in LEAF_TONES] if v["leaves.variation"] > 0 \
        else [f"{name} - leaves"]
    if v["flowers.count"]:
        names.append(f"{name} - flowers")
    return names


def build(values: dict | None = None, name: str = "Tree", materials: dict | None = None):
    from PySide6.QtGui import QMatrix4x4, QVector3D
    from core.group import Group
    from core.materials import Material, register
    from core.mesh import Mesh

    v = params.resolve(values)
    rnd = random.Random(v["shape.seed"])
    R, H = v["shape.radius"], v["shape.height"]
    trunk_h = min(v["tree.trunk"], H * 0.85)
    r0 = v["tree.trunk_radius"]
    n_prim, crown, lean = v["tree.branches"], v["tree.crown"], v["tree.lean"]
    spread, fine, droop, leaders = math.radians(v["tree.spread"]), v["tree.fine"], v["tree.droop"], v["tree.leaders"]
    leaf_len, leaf_w, fold, var = v["leaves.length"], v["leaves.width"], v["leaves.fold"], v["leaves.variation"]
    leaf_col, wood_col, flower_col = v["leaves.colour"], v["stems.colour"], v["flowers.colour"]
    n_flowers = v["flowers.count"]
    two_sided = v["budget.two_sided"]
    budget = v["budget.triangles"]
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

    def add(pts, attrs, ref, back=False, hide=False):
        n = QVector3D.crossProduct(pts[1] - pts[0], pts[2] - pts[0])
        if QVector3D.dotProduct(n, ref) < 0:
            pts = pts[::-1]
        f = mesh.add_face(pts)
        f.attrs.update(attrs)
        if hide:
            hide_outline(mesh, f)
        if back:
            f.attrs["back"] = True

    def tone_of():
        if var <= 0:
            return paint("leaves", leaf_col)
        t = rnd.uniform(-1.0, 1.0)
        tone, sign = LEAF_TONES[0] if t < -0.33 else LEAF_TONES[2] if t > 0.33 else LEAF_TONES[1]
        return paint("leaves", tuple(min(1.0, max(0.0, c * (1 + sign * var))) for c in leaf_col), tone)

    wood = paint("trunk", wood_col)

    def tube(path, radii, sides, hide=False):
        """A tapered tube along a polyline."""
        rings = []
        for i, c in enumerate(path):
            t = _norm(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
            s = _norm(QVector3D.crossProduct(t, ez if abs(t.z()) < 0.95 else QVector3D(1, 0, 0)))
            w = _norm(QVector3D.crossProduct(s, t))
            rings.append([c + (s * math.cos(2 * math.pi * k / sides) + w * math.sin(2 * math.pi * k / sides)) * radii[i]
                          for k in range(sides)])
        for i in range(len(rings) - 1):
            mid = (path[i] + path[i + 1]) * 0.5
            for k in range(sides):
                k2 = (k + 1) % sides
                a, b, c, d = rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]
                ref = (a + b + c + d) * 0.25 - mid
                add([a, b, c], wood, ref, hide=hide)
                add([a, c, d], wood, ref, hide=hide)

    # -- the trunk: leaning, twisting, flared at the foot; with several leaders it stops where they part
    crown_h = max(0.3, H - trunk_h)
    split = leaders > 1
    t_h = trunk_h * (0.62 if split else 1.0)
    steps = max(2, int(math.ceil(t_h / 0.55)))
    flare = 1.2 + 0.3 * lean
    sway, ang = lean * trunk_h * 0.35, rnd.uniform(0, 2 * math.pi)
    path, radii = [QVector3D(0, 0, 0)], [r0 * flare]
    for i in range(1, steps + 1):
        t = i / steps
        a2 = ang + lean * 2.2 * t
        path.append(QVector3D(math.cos(a2) * sway * t * t * 0.5 + rnd.gauss(0, lean * 0.02 * trunk_h),
                              math.sin(a2) * sway * t * t * 0.5 + rnd.gauss(0, lean * 0.02 * trunk_h), t_h * t))
        radii.append(r0 * (flare - (flare - (0.8 if split else 0.65)) * t))
    tube(path, radii, 8, hide=True)
    top = QVector3D(path[-1])
    top_r = radii[-1]

    def trunk_at(z):
        for a, b in zip(path, path[1:]):
            if a.z() <= z <= b.z():
                return a + (b - a) * ((z - a.z()) / max(1e-6, b.z() - a.z()))
        return QVector3D(top)

    # -- the envelope: how far the branches may reach
    cz = trunk_h + crown_h * (0.5 if crown != 1 else 0.55)

    def inside(p, margin=1.1) -> bool:
        dx, dy = p.x() - top.x(), p.y() - top.y()
        h = math.hypot(dx, dy)
        if crown == 2:                                                 # conical
            frac = (p.z() - trunk_h) / crown_h
            return -0.05 <= frac <= 1.05 and h <= R * (1.0 - min(1.0, frac)) * margin + 0.05
        ch = crown_h * (0.5 if crown == 0 else 0.42)
        return (h / R) ** 2 + ((p.z() - cz) / ch) ** 2 <= margin * margin

    clumps: list = []                                                  # (centre, outward direction)
    ends: list = []

    def grow(p, d, length, radius, level, sides):
        segs = 3
        pts, rad = [p], [radius]
        cur, dirv = QVector3D(p), QVector3D(d)
        for i in range(segs):
            dirv = _norm(dirv + QVector3D(rnd.gauss(0, .16), rnd.gauss(0, .16), rnd.gauss(0, .12))
                         + ez * (0.12 - droop * 0.32) * (0.5 + level * 0.5))
            cur = cur + dirv * (length / segs)
            if cur.z() < trunk_h * 0.45:                              # nothing grows into the ground
                cur.setZ(trunk_h * 0.45)
            pts.append(QVector3D(cur))
            rad.append(max(0.004, radius * (1 - 0.55 * (i + 1) / segs)))
        tube(pts, rad, sides, hide=True)
        if level < fine and inside(pts[-1], 1.0):
            for k in range(3 if level == 0 else 2):                   # side shoots from the upper nodes
                node = pts[1 + k % segs]
                az = rnd.uniform(0, 2 * math.pi)
                side = _norm(QVector3D.crossProduct(dirv, ez if abs(dirv.z()) < .95 else QVector3D(1, 0, 0)))
                side2 = _norm(QVector3D.crossProduct(dirv, side))
                tilt = math.radians(rnd.uniform(28, 58))
                cd = _norm(dirv * math.cos(tilt) + (side * math.cos(az) + side2 * math.sin(az)) * math.sin(tilt))
                grow(node, cd, length * rnd.uniform(0.5, 0.72), radius * 0.5, level + 1, 3)
            grow(pts[-1], _norm(dirv + ez * 0.05), length * 0.6, radius * 0.55, level + 1, 3)       # the tip goes on
        else:
            clumps.append((pts[-1], dirv))
            ends.append(pts[-1])

    reach = max(R, crown_h * 0.5)
    prim_len = reach * (0.55 if fine >= 2 else 0.8) / (1.0 + 0.25 * max(0, fine - 1))
    for i in range(n_prim):
        lead = i < leaders and split
        base_z = top.z() if lead else top.z() - rnd.uniform(0.0, crown_h * (0.12 if crown == 1 else 0.35))
        p = QVector3D(top) if lead else trunk_at(max(0.0, min(base_z, top.z())))
        az = 2.39996 * i + rnd.uniform(-0.3, 0.3)
        el = math.radians(rnd.uniform(18, 32)) if lead else spread + math.radians(rnd.uniform(-10, 10))
        d = _norm(QVector3D(math.sin(el) * math.cos(az), math.sin(el) * math.sin(az), math.cos(el)))
        grow(p, d, prim_len * (1.25 if lead else rnd.uniform(0.8, 1.15)), top_r * (0.75 if lead else 0.5), 0,
             4 if lead else 3)

    # -- the leaves fill what the wood and the flowers leave of the budget
    flower_tris = n_flowers * 10
    leaves_left = max(0, (budget - len(mesh.faces) - flower_tris) // 2)
    per = max(1, leaves_left // max(1, len(clumps)))
    clump_r = max(leaf_len * 1.6, reach * 0.9 / (len(clumps) ** (1 / 3)) if clumps else leaf_len)

    for centre_c, dirv in clumps:
        for _ in range(per):
            off = _norm(QVector3D(rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1) * 0.8))
            p = centre_c + off * (clump_r * rnd.random() ** (1 / 3)) + dirv * (clump_r * 0.25)
            dx, dy = p.x() - top.x(), p.y() - top.y()
            h = math.hypot(dx, dy)
            if h > R * 1.2:                                            # no tuft far outside the crown
                p.setX(top.x() + dx * R * 1.2 / h)
                p.setY(top.y() + dy * R * 1.2 / h)
            p.setZ(min(max(p.z(), trunk_h * 0.5), H * 1.05))
            out = _norm(p - centre_c + dirv * 0.4 * clump_r)           # a burst: leaves point away from the clump's heart
            d = _norm(out * 0.9 + QVector3D(rnd.uniform(-.4, .4), rnd.uniform(-.4, .4), rnd.uniform(-.3, .3)))
            ll = leaf_len * rnd.uniform(0.75, 1.2)
            w = _norm(QVector3D.crossProduct(d, ez if abs(d.z()) < .95 else QVector3D(1, 0, 0)))
            n = _norm(QVector3D.crossProduct(w, d))
            if QVector3D.dotProduct(n, ez * 0.6 + out) < 0:
                n = -n
            lw = ll * leaf_w
            tip, mid_l = p + d * ll, p + d * ll * 0.45
            wl, wr = mid_l + w * (lw / 2) + n * (lw * fold), mid_l - w * (lw / 2) + n * (lw * fold)
            col = tone_of()
            add([p, wr, tip], col, n, back=two_sided, hide=True)
            add([p, tip, wl], col, n, back=two_sided, hide=True)

    # -- flowers or fruits: five-petal stars at the clumps
    if n_flowers and ends:
        fcol = paint("flowers", flower_col)
        per_site = max(1, v["flowers.group"])
        site = None
        for k in range(n_flowers):
            if k % per_site == 0:
                site = ends[rnd.randrange(len(ends))]
            f0 = site + _norm(QVector3D(rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * (clump_r * rnd.random() ** (1 / 3))
            nrm = _norm(_norm(f0 - QVector3D(top.x(), top.y(), cz)) * 0.8 + ez * 0.4)
            s = _norm(QVector3D.crossProduct(nrm, ez if abs(nrm.z()) < .95 else QVector3D(1, 0, 0)))
            u = _norm(QVector3D.crossProduct(nrm, s))
            big = v["flowers.size"] * rnd.uniform(0.8, 1.2)
            apex = f0 + nrm * (big * 0.3)
            ring = [f0 + (s * math.cos(i * math.pi / 5) + u * math.sin(i * math.pi / 5)) * (big if i % 2 == 0 else big * 0.45)
                    for i in range(10)]
            for i in range(10):
                add([apex, ring[i], ring[(i + 1) % 10]], fcol, nrm, back=two_sided, hide=True)

    group = Group(mesh, name=name)
    group.xform = QMatrix4x4()
    return group
