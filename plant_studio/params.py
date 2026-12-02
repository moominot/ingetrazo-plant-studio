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
TABS = {"plant": ("Plant", ("shape", "cover", "cactus", "tree", "leaves", "stems", "flowers", "budget"))}
GROUPS = {"mode": "Type", "shape": "Shape", "cover": "Cover", "cactus": "Cactus", "tree": "Tree", "leaves": "Leaves", "stems": "Stems", "flowers": "Flowers", "budget": "Detail"}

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
    vary: bool = True             # whether Randomize may change it (not the budget, the kind, the crown shape…)
    engine: str = ""              # the kinds of plant that have it, comma-separated ("shrub,cactus"); "" = all

    @property
    def tab(self) -> str:
        for tab, (_name, groups) in TABS.items():
            if self.group in groups:
                return tab
        return "plant"


#: Which kind of plant: 0 a rounded shrub, 1 a climber that covers a drawn rectangle or silhouette, 2 a cactus or
#: succulent, 3 a tree. Not a row of the panel: four buttons choose it.
MODE = "plant.mode"
ENGINES = ("shrub", "climber", "cactus", "tree")

PARAMS: tuple = (
    Param(MODE, "mode", "Type", "int", 0, 0, 3, vary=False),
    # -- Shape: the dome the plant fills
    Param("shape.radius", "shape", "Radius", "number", 0.6, 0.05, 8.0, simple=True, step=0.05, fmt="m",
          hint="Half the width of the dome the leaves fill.", engine="shrub,cactus,tree"),
    Param("shape.height", "shape", "Height", "number", 0.8, 0.05, 20.0, simple=True, step=0.05, fmt="m", engine="shrub,cactus,tree"),
    Param("shape.seed", "shape", "Variant", "int", 1, 0, 9999, simple=True,
          hint="Same settings and same variant give the same plant.", vary=False),
    # -- Cover: what a climber does to the surface it is drawn on
    Param("cover.density", "cover", "Leaves per m²", "int", 120, 5, 800, simple=True, engine="climber",
          hint="How thickly the leaves grow. The budget below may allow fewer."),
    Param("cover.vines", "cover", "Vine spacing", "number", 0.45, 0.1, 3.0, step=0.05, fmt="m", engine="climber",
          hint="About how far apart the main stems start along the bottom."),
    Param("cover.offset", "cover", "Off the surface", "number", 0.03, 0.0, 0.3, step=0.01, fmt="m", engine="climber",
          hint="How far the plant stands from the wall or ground."),
    Param("cover.flat", "cover", "Leaves flat", "number", 0.8, 0.0, 1.0, step=0.05, engine="climber",
          hint="1 = leaves lie against the surface, 0 = they stick out."),
    Param("cover.flowers", "cover", "Flowers per m²", "int", 0, 0, 120, simple=True, engine="climber",
          hint="Flowers use the size and colour set under Flowers."),
    # -- Cactus: the succulents
    Param("cactus.kind", "cactus", "Kind", "int", 0, 0, 4, simple=True, engine="cactus",
          hint="0 columnar (with arms), 1 prickly pear (pads), 2 barrel, 3 agave (rosette), 4 large-leaf clump (strelitzia).", vary=False),
    Param("cactus.parts", "cactus", "Arms, pads or leaves", "int", 4, 0, 40, simple=True, engine="cactus",
          hint="Arms of a columnar cactus, pads of a prickly pear, leaves of an agave, ribs of a barrel cactus."),
    # -- Tree
    Param("tree.trunk", "tree", "Trunk height", "number", 1.2, 0.1, 10.0, simple=True, step=0.1, fmt="m", engine="tree",
          hint="Bare trunk below the crown."),
    Param("tree.trunk_radius", "tree", "Trunk radius", "number", 0.12, 0.02, 0.8, simple=True, step=0.01, fmt="m",
          engine="tree", hint="At the base."),
    Param("tree.branches", "tree", "Branches", "int", 10, 3, 40, simple=True, engine="tree",
          hint="Each branch carries a tuft of leaves: more branches, a fuller crown."),
    Param("tree.crown", "tree", "Crown", "int", 0, 0, 2, engine="tree", hint="0 round, 1 umbrella (stone pine), 2 conical.", vary=False),
    Param("tree.spread", "tree", "Branch angle", "number", 50.0, 15.0, 85.0, step=5.0, engine="tree",
          hint="Degrees from the vertical at which the main branches leave: a stone pine's are nearly flat."),
    Param("tree.fine", "tree", "Fineness", "int", 2, 1, 3, engine="tree",
          hint="How many times the branches fork again: more is a finer, fuller crown (and more triangles of wood)."),
    Param("tree.droop", "tree", "Droop", "number", 0.0, -0.5, 1.0, step=0.05, engine="tree",
          hint="Bends the twigs down (positive) or up (negative)."),
    Param("tree.leaders", "tree", "Stems", "int", 1, 1, 4, engine="tree",
          hint="The trunk parts into this many stems low down, like an olive tree."),
    Param("tree.lean", "tree", "Lean and twist", "number", 0.3, 0.0, 1.0, step=0.05, engine="tree",
          hint="How much the trunk leans and twists: olive trees are gnarled."),
    # -- Leaves
    Param("leaves.length", "leaves", "Length", "number", 0.09, 0.01, 0.6, simple=True, step=0.005, fmt="m", engine="shrub,climber,tree"),
    Param("leaves.width", "leaves", "Width", "number", 0.6, 0.15, 1.5, step=0.05,
          hint="As a fraction of the length.", engine="shrub,climber,tree"),
    Param("leaves.fold", "leaves", "Fold", "number", 0.15, 0.0, 0.6, step=0.05,
          hint="How much each leaf is folded along its midrib.", engine="shrub,climber,tree"),
    Param("leaves.colour", "leaves", "Colour", "colour", (0.22, 0.46, 0.18), simple=True),
    Param("leaves.variation", "leaves", "Colour variation", "number", 0.2, 0.0, 0.6, step=0.05, engine="shrub,climber,tree"),
    # -- Stems
    Param("stems.count", "stems", "Stems", "int", 22, 4, 80, simple=True,
          hint="Each stem ends in a tuft of leaves.", engine="shrub"),
    Param("stems.thickness", "stems", "Thickness", "number", 1.0, 0.3, 3.0, step=0.1, hint="At the base, times 1.", engine="shrub,climber"),
    Param("stems.colour", "stems", "Colour", "colour", (0.38, 0.26, 0.15), engine="shrub,climber,tree"),
    # -- Flowers
    Param("flowers.count", "flowers", "Flowers", "int", 0, 0, 120, simple=True, engine="shrub,cactus,tree"),
    Param("flowers.size", "flowers", "Size", "number", 0.07, 0.01, 0.4, step=0.005, fmt="m", hint="Radius."),
    Param("flowers.colour", "flowers", "Colour", "colour", (0.95, 0.45, 0.65), simple=True),
    Param("flowers.group", "flowers", "Per cluster", "int", 3, 1, 8,
          hint="Flowers that share a spot, like an inflorescence.", engine="shrub,tree"),
    # -- Detail
    Param("budget.triangles", "budget", "Triangles", "int", 2000, 200, 20000, simple=True,
          hint="What the plant may cost: leaves fill whatever stems and flowers leave.", vary=False),
    Param("budget.two_sided", "budget", "Two-sided leaves", "bool", True,
          hint="Leaves wear their colour on both sides.", vary=False),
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


def engine_of(values: dict) -> str:
    return ENGINES[int(resolve(values)[MODE])]


def applies(param: Param, engine: str) -> bool:
    """Whether the kind of plant ``engine`` has this setting."""
    return not param.engine or engine in param.engine.split(",")


def randomize(values: dict, rnd, amount: float = 0.25) -> dict:
    """A variation of ``values``: a new variant number and every setting that may vary (``Param.vary``) of the
    plant's kind moved by up to ``amount`` (a fraction: numbers are scaled by 1 ± amount, colours shift a little in
    hue, saturation and brightness), always inside the limits. ``rnd`` is a ``random.Random``. Deterministic for a
    given ``rnd`` state. The kind of plant, the budget and the shape of the crown or cactus are kept."""
    import colorsys
    base = resolve(values)
    out = dict(base)
    engine = engine_of(base)
    out["shape.seed"] = rnd.randrange(0, 10000)
    for p in PARAMS:
        if not p.vary or not applies(p, engine):
            continue
        v = base[p.key]
        if p.kind == "colour":
            h, sat, val = colorsys.rgb_to_hsv(*v)
            h = (h + rnd.uniform(-1, 1) * 0.06 * amount / 0.25) % 1.0
            sat = min(1.0, max(0.0, sat * (1 + rnd.uniform(-1, 1) * amount)))
            val = min(1.0, max(0.0, val * (1 + rnd.uniform(-1, 1) * amount * 0.6)))
            out[p.key] = clamp(p, colorsys.hsv_to_rgb(h, sat, val))
        elif p.kind in ("number", "int"):
            if v == 0:
                continue                                   # nothing to scale (no flowers stay none)
            moved = v * (1 + rnd.uniform(-1, 1) * amount)
            if p.kind == "number":                          # as many decimals as the panel shows
                moved = round(moved, 3 if p.step and p.step < 0.01 else 2)
            out[p.key] = clamp(p, moved)
    return out
