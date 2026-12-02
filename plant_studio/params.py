# SPDX-License-Identifier: GPL-3.0-or-later
"""The register of Plant Studio's settings: each one described ONCE.

Same idea as Render Studio's ``params.py``: a setting says its key, where it
belongs (tab and group), its name, its kind, its limits and default, and whether
the simple view shows it. The panel, the expert view, the presets and the reset
buttons are to be made from this list, so a new setting is added here and
nowhere else. Pure Python: no Qt, no IngeTrazo.

A plant is a dict ``{key: value}``; only what differs from the default is ever
stored (in a preset file, in a drawing).
"""
from __future__ import annotations

from dataclasses import dataclass

#: Tabs and their groups, in the order they are shown.
TABS = {"plant": ("Plant", ("shape", "leaves", "stems", "flowers", "budget"))}
GROUPS = {"shape": "Shape", "leaves": "Leaves", "stems": "Stems", "flowers": "Flowers", "budget": "Detail"}

KINDS = ("number", "int", "colour", "bool")

#: Colours are sRGB triples 0..1, as seen.
Colour = tuple


@dataclass(frozen=True)
class Param:
    key: str
    group: str
    label: str
    kind: str
    default: object
    lo: float | None = None
    hi: float | None = None
    simple: bool = False          # shown in the simple view
    hint: str = ""                # the tooltip
    step: float = 0.0             # of its slider
    fmt: str = ""                 # how the value is written ("m", "%", …)

    @property
    def tab(self) -> str:
        for tab, (_name, groups) in TABS.items():
            if self.group in groups:
                return tab
        return "plant"


PARAMS: tuple = (
    # -- Shape: the dome the plant fills
    Param("shape.radius", "shape", "Radius", "number", 0.6, 0.05, 3.0, simple=True, step=0.05, fmt="m",
          hint="Half the width of the dome the leaves fill."),
    Param("shape.height", "shape", "Height", "number", 0.8, 0.05, 4.0, simple=True, step=0.05, fmt="m"),
    Param("shape.seed", "shape", "Variant", "int", 1, 0, 9999, simple=True,
          hint="Same settings and same variant give the same plant."),
    # -- Leaves
    Param("leaves.length", "leaves", "Length", "number", 0.09, 0.01, 0.6, simple=True, step=0.005, fmt="m"),
    Param("leaves.width", "leaves", "Width", "number", 0.6, 0.15, 1.5, step=0.05,
          hint="As a fraction of the length."),
    Param("leaves.fold", "leaves", "Fold", "number", 0.15, 0.0, 0.6, step=0.05,
          hint="How much each leaf is folded along its midrib."),
    Param("leaves.colour", "leaves", "Colour", "colour", (0.22, 0.46, 0.18), simple=True),
    Param("leaves.variation", "leaves", "Colour variation", "number", 0.2, 0.0, 0.6, step=0.05),
    # -- Stems
    Param("stems.count", "stems", "Stems", "int", 22, 4, 80, simple=True,
          hint="Each stem ends in a tuft of leaves."),
    Param("stems.thickness", "stems", "Thickness", "number", 1.0, 0.3, 3.0, step=0.1, hint="At the base, times 1."),
    Param("stems.colour", "stems", "Colour", "colour", (0.38, 0.26, 0.15)),
    # -- Flowers
    Param("flowers.count", "flowers", "Flowers", "int", 0, 0, 120, simple=True),
    Param("flowers.size", "flowers", "Size", "number", 0.07, 0.01, 0.4, step=0.005, fmt="m", hint="Radius."),
    Param("flowers.colour", "flowers", "Colour", "colour", (0.95, 0.45, 0.65), simple=True),
    Param("flowers.group", "flowers", "Per cluster", "int", 3, 1, 8,
          hint="Flowers that share a spot, like an inflorescence."),
    # -- Detail
    Param("budget.triangles", "budget", "Triangles", "int", 2000, 200, 20000, simple=True,
          hint="What the plant may cost: leaves fill whatever stems and flowers leave."),
    Param("budget.two_sided", "budget", "Two-sided leaves", "bool", True,
          hint="Leaves wear their colour on both sides."),
)

BY_KEY = {p.key: p for p in PARAMS}


def defaults() -> dict:
    return {p.key: p.default for p in PARAMS}


def clamp(param: Param, value):
    """The value forced into the setting's kind and limits."""
    if param.kind == "bool":
        return bool(value)
    if param.kind == "colour":
        rgb = tuple(float(c) for c in value)[:3]
        if len(rgb) != 3:
            raise ValueError(param.key)
        return tuple(min(1.0, max(0.0, c)) for c in rgb)
    v = int(round(float(value))) if param.kind == "int" else float(value)
    if param.lo is not None:
        v = max(param.lo, v)
    if param.hi is not None:
        v = min(param.hi, v)
    return int(v) if param.kind == "int" else float(v)


def resolve(overrides: dict | None = None) -> dict:
    """Every setting: the defaults, then ``overrides`` clamped. Unknown keys raise KeyError."""
    out = defaults()
    for key, value in (overrides or {}).items():
        out[key] = clamp(BY_KEY[key], value)
    return out


def changed(values: dict) -> dict:
    """Only what differs from the default: what a preset or a drawing keeps."""
    full = resolve(values)
    base = defaults()
    return {k: v for k, v in full.items() if v != base[k]}


def simple_keys() -> list:
    return [p.key for p in PARAMS if p.simple]
