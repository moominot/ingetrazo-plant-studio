import math

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("core.mesh", reason="set INGETRAZO_SRC to IngeTrazo's source")

from PySide6.QtWidgets import QApplication

from plant_studio import cactus, climber, engine, params, presets, tree

_app = QApplication.instance() or QApplication([])


def points(group):
    return [p for f in group.mesh.faces for p in f.vertices]


def of_kind(mode):
    return [p for p in presets.builtin() if p["values"][params.MODE] == mode]


@pytest.mark.parametrize("preset", of_kind(0), ids=lambda p: p["id"])
def test_presets_build_within_budget_and_limits(preset):
    v = preset["values"]
    g = engine.build(v)
    tris = engine.triangles(g)
    assert v["budget.triangles"] * 0.9 <= tris <= v["budget.triangles"] + 40, tris
    pts = points(g)
    assert min(p.z() for p in pts) > -0.02                           # nothing under the ground
    r, h = v["shape.radius"], v["shape.height"]
    assert max(math.hypot(p.x(), p.y()) for p in pts) < r * 1.45 + 0.1      # nothing flying far out
    assert max(p.z() for p in pts) < h * 1.3 + 0.1
    assert g.xform is not None                                        # a component: copies share the mesh


def test_same_settings_same_plant_other_variant_other_plant():
    a, b = engine.build({"shape.seed": 5}), engine.build({"shape.seed": 5})
    assert [tuple(p.toTuple()) for p in points(a)] == [tuple(p.toTuple()) for p in points(b)]
    c = engine.build({"shape.seed": 6})
    assert [tuple(p.toTuple()) for p in points(a)] != [tuple(p.toTuple()) for p in points(c)]


def test_budget_is_what_it_costs_and_flowers_come_out_of_it():
    small = engine.triangles(engine.build({"budget.triangles": 600}))
    big = engine.triangles(engine.build({"budget.triangles": 6000}))
    assert small < 700 and 5400 < big < 6100
    with_flowers = engine.build({"flowers.count": 20, "budget.triangles": 2000})
    assert engine.triangles(with_flowers) <= 2040                    # flowers do not add to the budget


def test_two_sided_is_a_setting():
    on = engine.build({"budget.two_sided": True})
    off = engine.build({"budget.two_sided": False})
    assert all(f.attrs.get("back") for f in on.mesh.faces)
    assert not any(f.attrs.get("back") for f in off.mesh.faces)


def test_named_materials_are_registered_and_worn_by_every_face():
    reg = {}
    g = engine.build({"flowers.count": 9}, name="Test", materials=reg)
    assert set(reg) == set(engine.material_names("Test", {"flowers.count": 9}))
    assert "Test - leaves" in reg and "Test - leaves (dark)" in reg and "Test - leaves (light)" in reg
    worn = {f.attrs["mat"] for f in g.mesh.faces}
    assert worn <= set(reg) and "Test - stems" in worn and "Test - flowers" in worn
    for f in g.mesh.faces:                                   # the baked colour is the material's own
        assert tuple(f.attrs["color"][:3]) == tuple(reg[f.attrs["mat"]].color)
    assert all(m.finish == "matte" for m in reg.values())


def test_no_variation_means_one_leaf_material_and_no_flowers_no_flower_material():
    reg = {}
    engine.build({"leaves.variation": 0.0, "flowers.count": 0}, name="Flat", materials=reg)
    assert set(reg) == {"Flat - stems", "Flat - leaves"}


def test_leaf_tones_differ_in_brightness_only():
    reg = {}
    engine.build({"leaves.variation": 0.3}, name="Tone", materials=reg)
    dark, mid, light = (sum(reg[f"Tone - leaves{s}"].color) for s in (" (dark)", "", " (light)"))
    assert dark < mid < light


def test_without_a_registry_faces_only_carry_a_colour():
    g = engine.build({})
    assert all("mat" not in f.attrs and "color" in f.attrs for f in g.mesh.faces)


def test_replanting_after_the_user_edited_a_material_does_not_overwrite_it():
    from core.materials import Material
    reg = {}
    engine.build({}, name="Mine", materials=reg)
    reg["Mine - leaves"] = Material("Mine - leaves", color=(1.0, 0.0, 0.0), finish="matte")      # the user's edit
    engine.build({}, name="Mine", materials=reg)
    assert reg["Mine - leaves"].color == (1.0, 0.0, 0.0)     # kept; the new plant got "(2)"


@pytest.mark.parametrize("preset", of_kind(2), ids=lambda p: p["id"])
def test_cactus_presets_build_inside_their_size(preset):
    v = preset["values"]
    g = cactus.build(v)
    pts = points(g)
    assert 0 < engine.triangles(g) < 3000
    assert min(p.z() for p in pts) > -0.06
    assert max(p.z() for p in pts) < v["shape.height"] * 1.3 + 0.1
    assert max(math.hypot(p.x(), p.y()) for p in pts) < max(v["shape.radius"], v["shape.height"]) * 1.4 + 0.1
    assert g.xform is not None


@pytest.mark.parametrize("preset", of_kind(1), ids=lambda p: p["id"])
def test_climber_presets_stay_in_the_outline_and_in_the_budget(preset):
    from PySide6.QtGui import QVector3D as V
    v = preset["values"]
    outline = [(0, 0), (3, 0), (3, 1.5), (1.5, 2.5), (0, 1.5)]            # a house-shaped silhouette
    u, vv, n = climber.frame_for(V(0, -1, 0))
    g = climber.build(outline, (V(0, 0, 0), u, vv, n), v)
    assert 0 < engine.triangles(g) <= v["budget.triangles"] + 40
    pts = points(g)
    assert min(p.x() for p in pts) > -0.3 and max(p.x() for p in pts) < 3.3
    assert min(p.y() for p in pts) > -0.3 and max(p.y() for p in pts) < 2.8
    assert max(p.z() for p in pts) < 0.6                                   # it stays against the wall


def test_climber_frame_has_up_on_a_wall_and_x_on_the_ground():
    from PySide6.QtGui import QVector3D as V
    for normal in (V(0, -1, 0), V(0, 1, 0), V(1, 0, 0)):
        u, v, n = climber.frame_for(normal)
        assert v.z() == pytest.approx(1.0) and abs(V.dotProduct(u, n)) < 1e-6
    u, v, n = climber.frame_for(V(0, 0, 1))
    assert u.x() == pytest.approx(1.0) and n.z() == pytest.approx(1.0)


def test_a_climber_without_area_is_refused():
    from PySide6.QtGui import QVector3D as V
    u, v, n = climber.frame_for(V(0, -1, 0))
    with pytest.raises(ValueError):
        climber.build([(0, 0), (1, 0), (2, 0)], (V(0, 0, 0), u, v, n))


def test_climber_density_changes_the_leaf_count_and_the_budget_caps_it():
    from PySide6.QtGui import QVector3D as V
    u, v, n = climber.frame_for(V(0, -1, 0))
    rect = [(0, 0), (2, 0), (2, 2), (0, 2)]
    few = engine.triangles(climber.build(rect, (V(0, 0, 0), u, v, n), {"cover.density": 30, "budget.triangles": 20000}))
    many = engine.triangles(climber.build(rect, (V(0, 0, 0), u, v, n), {"cover.density": 300, "budget.triangles": 20000}))
    capped = engine.triangles(climber.build(rect, (V(0, 0, 0), u, v, n), {"cover.density": 300, "budget.triangles": 1000}))
    assert few < many and capped <= 1040


@pytest.mark.parametrize("preset", of_kind(3), ids=lambda p: p["id"])
def test_tree_presets_build_within_budget_and_size(preset):
    v = preset["values"]
    g = tree.build(v)
    pts = points(g)
    assert v["budget.triangles"] * 0.85 <= engine.triangles(g) <= v["budget.triangles"] + 60
    assert min(p.z() for p in pts) > -0.1
    assert max(p.z() for p in pts) < v["shape.height"] * 1.2 + 0.2
    assert max(math.hypot(p.x(), p.y()) for p in pts) < v["shape.radius"] * 1.5 + 0.5
    assert g.xform is not None


WIDE = [(0, 0), (0, 2.64), (1.4, 2.74), (2.4, 1.94), (4.0, 2.34), (5.2, 1.24), (7.0, 1.44), (7.3, 0)]       # 14.3 m²


def by_role(group):
    """The triangles of each role ("stems", "leaves", "flowers") as the x of their centres."""
    out = {"stems": [], "leaves": [], "flowers": []}
    for f in group.mesh.faces:
        role = next(r for r in out if f" - {r}" in f.attrs["mat"])
        out[role].append(sum(p.x() for p in f.vertices) / 3)
    return out


@pytest.mark.parametrize("outline", [WIDE, [(0, 0), (12, 0), (12, 4), (0, 4)]], ids=["silhouette", "wall"])
@pytest.mark.parametrize("preset", of_kind(1), ids=lambda p: p["id"])
def test_a_climber_on_a_large_wall_is_even_leafy_and_in_the_budget(preset, outline):
    from PySide6.QtGui import QVector3D as V
    v, width = preset["values"], max(x for x, _y in outline)
    u, vv, n = climber.frame_for(V(0, -1, 0))
    g = climber.build(outline, (V(0, 0, 0), u, vv, n), v, materials={})
    assert engine.triangles(g) <= v["budget.triangles"]
    parts = by_role(g)
    # each half has the leaves and vines its share of the area calls for
    for role in ("leaves", "stems"):
        xs = parts[role]
        assert xs, role
        inside = [(i + 0.5) * width / 200 for i in range(200) for j in range(60)
                  if climber.contains(outline, (i + 0.5) * width / 200, (j + 0.5) * 4 / 60)]
        share = sum(x > width / 2 for x in inside) / len(inside)
        got = sum(x > width / 2 for x in xs) / len(xs)
        assert share * 0.7 < got < share * 1.3 + 0.05, (role, got, share)
    if v.get("cover.flowers"):
        wanted = v["cover.flowers"] / v["cover.density"]
        assert len(parts["flowers"]) / 10 / (len(parts["leaves"]) / 2) == pytest.approx(wanted, rel=0.05)
