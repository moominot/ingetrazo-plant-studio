import math

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("core.mesh", reason="set INGETRAZO_SRC to IngeTrazo's source")

from PySide6.QtWidgets import QApplication

from plant_studio import engine, params, presets

_app = QApplication.instance() or QApplication([])


def points(group):
    return [p for f in group.mesh.faces for p in f.vertices]


@pytest.mark.parametrize("preset", presets.builtin(), ids=lambda p: p["id"])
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
