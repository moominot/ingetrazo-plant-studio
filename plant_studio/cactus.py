# SPDX-License-Identifier: GPL-3.0-or-later
"""The cactus engine: four succulent shapes from a dict of settings (see params.py).

kind 0  columnar cactus: a ribbed trunk with arms that go out and then up
kind 1  prickly pear: flat pads, each one carrying a few more at its top edge
kind 2  barrel cactus: a ribbed ball
kind 3  agave: a rosette of long pointed leaves

All of them are built with a handful of triangles and wear ONE named material ("<name> - body") plus, for the first
three, small flowers or fruits ("<name> - flowers"). Same settings and variant give the same plant. The result is a
component, as in ``engine.build``.
"""
from __future__ import annotations

import math
import random

from . import params
from .engine import _norm, hide_outline


def soften(mesh, face) -> None:
    """Mark the edges of a face soft: the render shades the surface round instead of in flat facets."""
    loop = face.loop
    for i in range(len(loop)):
        e = mesh.find_edge(loop[i], loop[(i + 1) % len(loop)])
        if e is not None:
            e.soft = True

KINDS = ("columnar", "pear", "barrel", "agave")


def material_names(name: str, values: dict | None = None) -> list:
    v = params.resolve(values)
    names = [f"{name} - body"]
    if v["flowers.count"] and v["cactus.kind"] != 3:
        names.append(f"{name} - flowers")
    return names


def build(values: dict | None = None, name: str = "Cactus", materials: dict | None = None):
    from PySide6.QtGui import QMatrix4x4, QVector3D
    from core.group import Group
    from core.materials import Material, register
    from core.mesh import Mesh

    v = params.resolve(values)
    rnd = random.Random(v["shape.seed"])
    R, H = v["shape.radius"], v["shape.height"]
    kind, parts = v["cactus.kind"], v["cactus.parts"]
    body_col, flower_col = v["leaves.colour"], v["flowers.colour"]
    two_sided = v["budget.two_sided"]
    ez = QVector3D(0, 0, 1)
    mesh = Mesh()
    paints: dict = {}

    def paint(role, col):
        if role not in paints:
            if materials is None:
                paints[role] = {"color": tuple(col) + (1.0,)}
            else:
                mat = Material(f"{name} - {role}", color=tuple(col), finish="matte")
                paints[role] = materials[register(materials, mat)].face_attrs()
        return paints[role]

    def add(pts, attrs, ref, back=False, hide=True, smooth=False):          # no outlines: the shading of the faces gives the ribs
        n = QVector3D.crossProduct(pts[1] - pts[0], pts[2] - pts[0])
        if QVector3D.dotProduct(n, ref) < 0:
            pts = pts[::-1]
        f = mesh.add_face(pts)
        f.attrs.update(attrs)
        if hide:
            hide_outline(mesh, f)
        if smooth:
            soften(mesh, f)
        if back:
            f.attrs["back"] = True

    body = paint("body", body_col)

    def ring_points(c, s, w, r, ribs):
        """A ring of ``2 * ribs`` points around ``c`` in the plane spanned by s and w: ribs alternate with grooves."""
        return [c + (s * math.cos(math.pi * i / ribs) + w * math.sin(math.pi * i / ribs)) * (r if i % 2 == 0 else r * 0.8)
                for i in range(2 * ribs)]

    def tube(path, radii, ribs=6, cap=True):
        """A ribbed tube along a polyline, its end closed with a fan."""
        rings = []
        for i, c in enumerate(path):
            t = _norm((path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]))
            s = _norm(QVector3D.crossProduct(t, ez if abs(t.z()) < 0.95 else QVector3D(1, 0, 0)))
            w = _norm(QVector3D.crossProduct(s, t))
            rings.append(ring_points(c, s, w, radii[i], ribs))
        n = len(rings[0])
        for i in range(len(rings) - 1):
            mid = (path[i] + path[i + 1]) * 0.5
            for k in range(n):
                k2 = (k + 1) % n
                a, b, c, d = rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]
                ref = (a + b + c + d) * 0.25 - mid
                add([a, b, c], body, ref, smooth=True)
                add([a, c, d], body, ref, smooth=True)
        if cap:
            top = rings[-1]
            apex = path[-1] + _norm(path[-1] - path[-2]) * radii[-1] * 0.5
            for k in range(n):
                add([top[k], top[(k + 1) % n], apex], body, apex - path[-1])

    flower_sites: list = []                # (position, normal) where flowers or fruits can go

    if kind == 0:                          # columnar
        r0 = max(0.02, min(R * 0.3, H * 0.1))
        top = QVector3D(0, 0, H)
        tube([QVector3D(0, 0, 0), QVector3D(0, 0, H * 0.5), top], [r0, r0, r0 * 0.9], ribs=10)
        flower_sites.append((top, ez))
        for k in range(parts):
            ang = 2 * math.pi * k / max(1, parts) + rnd.uniform(-0.3, 0.3)
            d = QVector3D(math.cos(ang), math.sin(ang), 0)
            z0 = H * rnd.uniform(0.3, 0.6)
            out = max(r0 * 2.0, R * rnd.uniform(0.6, 0.95))
            z1 = min(H * 0.95, z0 + H * rnd.uniform(0.3, 0.5))
            ar = r0 * 0.72
            p = [QVector3D(0, 0, z0) + d * r0 * 0.5, QVector3D(0, 0, z0) + d * out * 0.7 + QVector3D(0, 0, ar * 0.5),
                 QVector3D(0, 0, z0) + d * out + QVector3D(0, 0, ar * 2.2), QVector3D(0, 0, 0) + d * out + QVector3D(0, 0, z1)]
            tube(p, [ar, ar, ar, ar * 0.9], ribs=8)
            flower_sites.append((p[-1], ez))
    elif kind == 1:                        # prickly pear: a bushy heap of fat pads
        n = 12
        want = max(1, parts)
        pads = [(QVector3D(0, 0, 0), 0.0, rnd.uniform(0, math.pi), H / 2.4, 0)]       # base, tilt, yaw, size, depth
        todo = 0
        while todo < len(pads) and len(pads) < want:
            base, tilt, yaw, size, depth = pads[todo]
            todo += 1
            a_p = QVector3D(math.sin(tilt) * math.cos(yaw), math.sin(tilt) * math.sin(yaw), math.cos(tilt))
            w_p = QVector3D(-math.sin(yaw), math.cos(yaw), 0)
            for _ in range(rnd.choice((2, 2, 3, 3, 4))):
                if len(pads) >= want:
                    break
                at = base + a_p * size * rnd.uniform(0.78, 0.98) + w_p * size * rnd.uniform(-0.28, 0.28)
                pads.append((at, tilt * 0.3 + rnd.choice((-1, 1)) * rnd.uniform(0.35, 1.15),
                             yaw + rnd.uniform(-1.5, 1.5), size * rnd.uniform(0.74, 0.92), depth + 1))
        for base, tilt, yaw, size, _d in pads:
            a = QVector3D(math.sin(tilt) * math.cos(yaw), math.sin(tilt) * math.sin(yaw), math.cos(tilt))   # along the pad
            wide = _norm(QVector3D.crossProduct(a, QVector3D(-math.sin(yaw), math.cos(yaw), 0) if abs(a.z()) < 0.99
                                                else QVector3D(1, 0, 0)))
            nrm = _norm(QVector3D.crossProduct(wide, a))
            c = base + a * size * 0.5
            half_w, half_h, th = size * 0.42, size * 0.5, size * 0.07
            rim = [c + wide * (half_w * math.cos(2 * math.pi * i / n)) + a * (half_h * math.sin(2 * math.pi * i / n))
                   for i in range(n)]
            puff = th * 1.0                              # the face bulges: a pad is a cushion, not a sheet
            for i in range(n):
                j = (i + 1) % n
                add([c + nrm * puff, rim[i] + nrm * th * 0.3, rim[j] + nrm * th * 0.3], body, nrm, smooth=True)
                add([c - nrm * puff, rim[i] - nrm * th * 0.3, rim[j] - nrm * th * 0.3], body, -nrm, smooth=True)
                out = _norm(rim[i] + rim[j] - c * 2)
                add([rim[i] + nrm * th * 0.3, rim[j] + nrm * th * 0.3, rim[j] - nrm * th * 0.3], body, out, smooth=True)
                add([rim[i] + nrm * th * 0.3, rim[j] - nrm * th * 0.3, rim[i] - nrm * th * 0.3], body, out, smooth=True)
            flower_sites.append((c + a * half_h * 0.9, nrm))
    elif kind == 2:                        # barrel
        ribs = max(8, parts)
        rings = 7
        grid = []
        for k in range(rings + 1):
            phi = math.pi * k / rings
            z = H * (1 - math.cos(phi)) / 2
            r = R * math.sin(phi)
            grid.append([QVector3D(r * math.cos(2 * math.pi * i / (2 * ribs)) * (1 if i % 2 == 0 else 0.86),
                                   r * math.sin(2 * math.pi * i / (2 * ribs)) * (1 if i % 2 == 0 else 0.86), z)
                         for i in range(2 * ribs)])
        centre = QVector3D(0, 0, H / 2)
        n = 2 * ribs
        for k in range(rings):
            for i in range(n):
                a, b, c, d = grid[k][i], grid[k][(i + 1) % n], grid[k + 1][(i + 1) % n], grid[k + 1][i]
                ref = (a + b + c + d) * 0.25 - centre
                add([a, b, c], body, ref, smooth=True)
                add([a, c, d], body, ref, smooth=True)
        flower_sites.append((QVector3D(0, 0, H), ez))
    elif kind == 3:                        # agave
        reach = math.hypot(R, H)
        for k in range(max(3, parts)):
            ang = k * 2.39996 + rnd.uniform(-0.1, 0.1)                   # the golden angle: no two leaves alike
            inner = k / max(3, parts)                                    # the youngest leaves stand up
            e = math.radians(28 + 55 * inner + rnd.uniform(-5, 5))
            L = reach * rnd.uniform(0.85, 1.0) * (1 - 0.35 * inner)
            d = QVector3D(math.cos(ang), math.sin(ang), 0)
            b0 = d * R * 0.05 + QVector3D(0, 0, H * 0.02)
            dirv = d * math.cos(e) + ez * math.sin(e)
            p1 = b0 + dirv * L * 0.45
            p2 = b0 + dirv * L * 0.85 - ez * L * 0.18 * (1 - inner) + d * L * 0.06
            tip = b0 + dirv * L - ez * L * 0.3 * (1 - inner)
            side = _norm(QVector3D.crossProduct(dirv, ez))
            wmax = L * 0.075
            keel = side * 0
            L0, R0 = b0 + side * wmax * 0.55, b0 - side * wmax * 0.55
            L1, R1 = p1 + side * wmax, p1 - side * wmax
            L2, R2 = p2 + side * wmax * 0.6, p2 - side * wmax * 0.6
            m0, m1, m2 = b0 + ez * wmax * 0.25, p1 + ez * wmax * 0.35, p2 + ez * wmax * 0.2
            up = _norm(QVector3D.crossProduct(side, dirv))
            for (a, b, c) in ((L0, m0, m1), (L0, m1, L1), (L1, m1, m2), (L1, m2, L2), (L2, m2, tip)):
                add([a, b, c], body, up, back=True)
            for (a, b, c) in ((R0, m1, m0), (R0, R1, m1), (R1, m2, m1), (R1, R2, m2), (R2, tip, m2)):
                add([a, b, c], body, up, back=True)

    if kind == 4:                          # strelitzia: a clump of long petioles, each with a big oval blade
        n_leaf = max(3, parts)
        for k in range(n_leaf):
            ang = k * 2.39996 + rnd.uniform(-0.15, 0.15)
            lean = math.radians(7 + 26 * rnd.random())
            out = QVector3D(math.cos(ang), math.sin(ang), 0)
            d = out * math.sin(lean) + ez * math.cos(lean)
            P = H * rnd.uniform(0.5, 0.72)                                   # petiole
            L = H * rnd.uniform(0.3, 0.42)                                   # blade length
            base = out * R * 0.06
            top_pt = base + d * P
            tube([base, base + d * P * 0.5, top_pt], [H * 0.016, H * 0.013, H * 0.011], ribs=2, cap=False)
            bd = _norm(d * 0.55 + out * 0.6 + ez * 0.1)
            side = _norm(QVector3D.crossProduct(bd, ez))
            up = _norm(QVector3D.crossProduct(side, bd))
            profile = ((0.0, 0.06), (0.18, 0.55), (0.45, 1.0), (0.72, 0.78), (1.0, 0.0))
            st = []
            for t_, w_ in profile:
                p_ = top_pt + bd * L * t_ - ez * L * 0.1 * t_ * t_
                st.append((p_, L * 0.2 * w_))
            for i in range(len(st) - 1):
                (p0, w0), (p1, w1) = st[i], st[i + 1]
                m0, m1 = p0 + up * w0 * 0.12, p1 + up * w1 * 0.12
                a0, a1, b0, b1 = p0 + side * w0, p1 + side * w1, p0 - side * w0, p1 - side * w1
                add([a0, m0, m1], body, up, back=True, smooth=True)
                add([a0, m1, a1], body, up, back=True, smooth=True)
                add([b0, m1, m0], body, up, back=True, smooth=True)
                add([b0, b1, m1], body, up, back=True, smooth=True)
            if k % 4 == 0:
                flower_sites.append((top_pt + ez * 0.05, ez))

    # -- flowers or fruits (not on the agave): five-petal stars at the tips and pads
    if v["flowers.count"] and kind != 3 and flower_sites:
        fcol = paint("flowers", flower_col)
        for _ in range(v["flowers.count"]):
            site, nrm = flower_sites[rnd.randrange(len(flower_sites))]
            s = _norm(QVector3D.crossProduct(nrm, ez if abs(nrm.z()) < 0.95 else QVector3D(1, 0, 0)))
            u = _norm(QVector3D.crossProduct(nrm, s))
            f0 = site + (s * rnd.gauss(0, 1) + u * rnd.gauss(0, 1)) * (v["flowers.size"] * 0.8) + nrm * 0.01
            big = v["flowers.size"] * rnd.uniform(0.8, 1.2)
            apex = f0 + nrm * big * 0.3
            ring = [f0 + (s * math.cos(i * math.pi / 5) + u * math.sin(i * math.pi / 5)) * (big if i % 2 == 0 else big * 0.45)
                    for i in range(10)]
            for i in range(10):
                add([apex, ring[i], ring[(i + 1) % 10]], fcol, nrm, back=two_sided, hide=True)

    group = Group(mesh, name=name)
    group.xform = QMatrix4x4()
    return group
