"""The panel, offscreen: built from the register, simple and expert views, presets, planting (one undo step) and
preset files. Needs IngeTrazo's source (INGETRAZO_SRC) and PySide6."""
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("core.history", reason="set INGETRAZO_SRC to IngeTrazo's source")

from PySide6.QtGui import QVector3D
from PySide6.QtWidgets import QApplication

from core.history import History
from core.scene import Scene

from plant_studio import params, presets
from plant_studio.panel import PlantPanel

_app = QApplication.instance() or QApplication([])


class Camera:
    target = QVector3D(3.0, 4.0, 0.0)


class Viewport:
    """What the panel and the tool ask of IngeTrazo's viewport."""

    def __init__(self, scene):
        self.history = History(scene)
        self.camera = Camera()
        self.notified = 0
        self.active_tool = None
        self.status = []

    def set_active_tool(self, tool):
        old, self.active_tool = self.active_tool, tool
        if old is not None and old is not tool:
            old.on_deactivate(self)
        if tool is not None and tool is not old:
            tool.on_activate(self)

    def flash_status(self, text, ms=0):
        self.status.append(text)

    def setFocus(self):
        pass

    def update(self):
        pass

    def notify_scene_changed(self):
        self.notified += 1


class Window:
    def __init__(self, viewport):
        self.viewport = viewport

    def _activate_tool(self, name):                      # "select": whatever was active is left
        self.viewport.set_active_tool(None)


class App:
    def __init__(self):
        self.scene = Scene()
        self.viewport = Viewport(self.scene)
        self.window = Window(self.viewport)


class Click:
    """A tool context: the snapped point of a click and the viewport."""

    def __init__(self, viewport, x, y, z):
        self.viewport, self.world = viewport, QVector3D(x, y, z)


@pytest.fixture
def panel():
    p = PlantPanel(App(), persist=False)
    p.resize(240, 900)
    p.show()
    yield p
    p.close()


def shown(panel, key):
    return panel.rows[key]["box"].isVisibleTo(panel.widget())


def test_every_setting_of_the_register_has_a_row(panel):
    assert set(panel.rows) == set(params.BY_KEY) - {params.MODE}          # the kind of plant is three buttons


def test_simple_view_shows_the_main_settings_expert_shows_all(panel):
    simple = {p.key for p in params.PARAMS if p.simple and params.applies(p, "shrub")}
    assert {k for k in panel.rows if shown(panel, k)} == simple
    panel.set_expert(True)
    assert {k for k in panel.rows if shown(panel, k)} == {p.key for p in params.PARAMS if p.key != params.MODE
                                                          and params.applies(p, "shrub")}
    assert panel.expert_button.isChecked()
    panel.set_expert(False)
    assert {k for k in panel.rows if shown(panel, k)} == simple


def test_a_card_with_nothing_to_show_is_hidden():
    p = PlantPanel(App(), persist=False)
    p.show()
    simple_groups = {q.group for q in params.PARAMS if q.simple and params.applies(q, "shrub")}
    for group, card in p.cards.items():
        assert card.isVisibleTo(p.widget()) == (group in simple_groups)


def test_it_starts_on_the_first_preset(panel):
    first = presets.builtin()[0]
    assert panel.values == first["values"] and panel.current_preset_id() == first["id"]
    assert panel.preset_buttons[first["id"]].isChecked()


def test_editing_a_value_updates_the_editor_the_reset_and_the_preset(panel):
    key = "shape.radius"
    panel.rows[key]["editor"].setValue(1.25)                       # as the user does
    assert panel.values[key] == 1.25
    assert panel.rows[key]["reset"].isVisibleTo(panel.widget())
    assert panel.current_preset_id() is None                       # no longer a preset: none lit
    panel.rows[key]["reset"].click()
    assert panel.values[key] == params.BY_KEY[key].default
    assert not panel.rows[key]["reset"].isVisibleTo(panel.widget())


def test_a_colour_change_goes_to_the_values(panel):
    panel.rows["flowers.colour"]["editor"].changed.emit((0.1, 0.2, 0.3))
    assert panel.values["flowers.colour"] == (0.1, 0.2, 0.3)


def test_clicking_a_preset_applies_it_and_lights_only_it(panel):
    second = presets.builtin()[1]
    panel.preset_buttons[second["id"]].click()
    assert panel.values == second["values"]
    assert [pid for pid, b in panel.preset_buttons.items() if b.isChecked()] == [second["id"]]
    assert panel.rows["leaves.length"]["editor"].value() == pytest.approx(second["values"]["leaves.length"])


def test_plant_button_takes_up_the_tool_and_waits_for_a_click(panel):
    app = panel.app
    assert app.viewport.active_tool is None and not app.scene.groups
    panel.plant_button.click()
    assert app.viewport.active_tool is panel.tool and panel.plant_button.isChecked()
    assert any("Click where to plant" in t for t in app.viewport.status)
    assert not app.scene.groups                                    # nothing is planted until the click
    panel.plant_button.click()                                     # a second press leaves it
    assert app.viewport.active_tool is None and not panel.plant_button.isChecked()


def test_a_click_plants_there_one_undo_step_with_named_materials(panel):
    app = panel.app
    panel.start()
    panel.tool.on_click(Click(app.viewport, 5.0, -2.0, 0.5))
    g = app.scene.groups[-1]
    m = g.xform.map(QVector3D(0, 0, 0))
    assert (round(m.x(), 3), round(m.y(), 3), round(m.z(), 3)) == (5.0, -2.0, 0.5)   # not the camera's (3, 4)
    assert app.viewport.notified == 1 and app.viewport.active_tool is panel.tool      # still on: the next click plants
    name = presets.label(presets.builtin()[0], "en")
    assert g.name == name
    assert f"{name} - leaves" in app.scene.materials and {f.attrs["mat"] for f in g.mesh.faces} <= set(app.scene.materials)
    assert "triangles" in panel.message.text()
    app.viewport.history.undo()
    assert g not in app.scene.groups


def test_several_clicks_plant_several_sharing_their_materials(panel):
    app = panel.app
    panel.start()
    for x in (0.0, 2.0, 4.0):
        panel.tool.on_click(Click(app.viewport, x, 0.0, 0.0))
    assert len(app.scene.groups) == 3
    assert len([n for n in app.scene.materials if "(2)" in n]) == 0       # the same recipe: no duplicates


def test_the_outline_follows_the_cursor_and_the_settings(panel):
    app = panel.app
    panel.start()
    assert panel.tool.rubber_band_lines() == []                    # no hover yet
    panel.set_value("shape.radius", 0.5)
    panel.set_value("shape.height", 0.8)
    panel.tool.on_hover(Click(app.viewport, 5.0, -2.0, 0.0))
    segs = panel.tool.rubber_band_lines()
    assert 0 < len(segs) < 200
    pts = [p for s in segs for p in s]
    assert max(p.z() for p in pts) == pytest.approx(0.8) and min(p.z() for p in pts) == 0.0
    assert max(p.x() for p in pts) == pytest.approx(5.5) and min(p.y() for p in pts) == pytest.approx(-2.5)
    assert not app.scene.groups                                    # looking is not planting


def test_esc_leaves_the_tool(panel):
    panel.start()
    panel.tool.on_cancel(panel.app.viewport)
    assert panel.app.viewport.active_tool is None and not panel.plant_button.isChecked()


def test_picking_another_tool_unchecks_the_button(panel):
    panel.start()
    panel.app.viewport.set_active_tool(object.__new__(type("Other", (), {"on_activate": lambda s, v: None,
                                                                         "on_deactivate": lambda s, v: None})))
    assert not panel.plant_button.isChecked()


def test_a_custom_plant_is_called_plant(panel):
    panel.set_value("shape.radius", 1.1)
    assert panel.plant_at(QVector3D(0, 0, 0)).name == "Plant"


def test_save_and_import_a_preset_file(panel, tmp_path):
    panel.set_value("shape.radius", 1.4)
    panel.set_value("flowers.count", 7)
    panel.save_preset(tmp_path / "mine")                           # the extension is added
    assert (tmp_path / "mine.json").exists()
    panel.apply_preset(presets.builtin()[0]["id"])
    assert panel.values["shape.radius"] != 1.4
    assert panel.import_preset(tmp_path / "mine.json")
    assert panel.values["shape.radius"] == 1.4 and panel.values["flowers.count"] == 7
    assert "mine" in panel.message.text()


def test_importing_what_is_not_a_preset_says_so_and_changes_nothing(panel, tmp_path):
    bad = tmp_path / "x.json"
    bad.write_text('{"format": "other"}', encoding="utf-8")
    before = dict(panel.values)
    assert not panel.import_preset(bad) and panel.values == before
    assert "Not a Plant Studio preset" in panel.message.text()
    assert not panel.import_preset(tmp_path / "missing.json") and panel.values == before


def test_settings_are_kept_between_sessions(tmp_path):
    from PySide6.QtCore import QSettings
    QSettings.setPath(QSettings.NativeFormat, QSettings.UserScope, str(tmp_path))
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path))
    QApplication.setOrganizationName("PlantStudioTest")
    QApplication.setApplicationName("tests")
    a = PlantPanel(App(), persist=True)
    a.set_value("shape.radius", 1.7)
    a.set_expert(True)
    b = PlantPanel(App(), persist=True)
    assert b.values["shape.radius"] == 1.7 and b.expert
    QSettings().clear()


def click_at(app, x, y, z):
    return Click(app.viewport, x, y, z)


def test_switching_the_kind_of_plant_loads_its_first_preset_and_changes_the_view(panel):
    panel.set_mode(1)
    assert panel.mode == "climber" and panel.values[params.MODE] == 1
    assert panel.mode_buttons["climber"].isChecked() and not panel.mode_buttons["shrub"].isChecked()
    assert shown(panel, "cover.density") and not shown(panel, "shape.radius")
    assert panel.shape_box.isVisibleTo(panel) and panel.plant_button.text() == "Cover"
    assert panel.tool is panel.cover_tool
    visible = [pid for pid, b in panel.preset_buttons.items() if b.isVisibleTo(panel.widget())]
    assert visible and all(presets.get(pid)["values"][params.MODE] == 1 for pid in visible)
    panel.set_mode(2)
    assert shown(panel, "cactus.kind") and not shown(panel, "cover.density")
    assert panel.tool is panel.plant_tool and panel.plant_button.text() == "Plant"
    panel.set_mode(3)
    assert shown(panel, "tree.trunk") and shown(panel, "shape.radius") and not shown(panel, "cactus.kind")
    assert panel.tool is panel.plant_tool
    panel.set_mode(0)
    assert shown(panel, "shape.radius") and not shown(panel, "cactus.kind") and not panel.shape_box.isVisibleTo(panel)


def test_a_cactus_is_planted_where_clicked(panel):
    app = panel.app
    panel.set_mode(2)
    panel.start()
    panel.tool.on_click(click_at(app, 1.0, 2.0, 0.0))
    g = app.scene.groups[-1]
    assert f"{g.name} - body" in app.scene.materials


def test_a_rectangle_is_covered_with_one_undo_step(panel):
    app = panel.app
    panel.set_mode(1)
    panel.set_cover_shape("rectangle")
    panel.start()
    assert app.viewport.active_tool is panel.cover_tool
    panel.tool.on_click(click_at(app, 0.0, 0.0, 0.0))
    assert not app.scene.groups                                    # one corner is not a drawing yet
    panel.tool.on_hover(click_at(app, 3.0, 2.0, 0.0))
    assert len(panel.tool.rubber_band_lines()) == 4
    panel.tool.on_click(click_at(app, 3.0, 2.0, 0.0))
    assert len(app.scene.groups) == 1 and "Covered" in panel.message.text()
    assert any(" - leaves" in n for n in app.scene.materials)
    assert app.viewport.active_tool is panel.cover_tool            # still on, for the next one
    app.viewport.history.undo()
    assert not app.scene.groups


def test_a_silhouette_closes_on_its_first_point_or_with_enter(panel):
    from PySide6.QtCore import Qt
    app = panel.app
    panel.set_mode(1)
    panel.set_cover_shape("silhouette")
    panel.start()
    for x, y in ((0, 0), (3, 0), (3, 2)):
        panel.tool.on_click(click_at(app, x, y, 0.0))
    assert not app.scene.groups
    panel.tool.on_click(click_at(app, 0.01, 0.0, 0.0))             # back on the first point
    assert len(app.scene.groups) == 1
    for x, y in ((5, 0), (8, 0), (8, 2)):
        panel.tool.on_click(click_at(app, x, y, 0.0))
    assert panel.tool.on_key(app.viewport, int(Qt.Key_Return), 0)
    assert len(app.scene.groups) == 2


def test_esc_drops_the_drawing_first_then_leaves_the_tool(panel):
    app = panel.app
    panel.set_mode(1)
    panel.start()
    panel.tool.on_click(click_at(app, 0.0, 0.0, 0.0))
    panel.tool.on_cancel(app.viewport)
    assert app.viewport.active_tool is panel.cover_tool and not panel.tool.points
    panel.tool.on_cancel(app.viewport)
    assert app.viewport.active_tool is None


def test_gallery_categories_show_their_presets_and_custom_shows_the_type(panel):
    import random
    assert panel.category == "shrub" and panel.category_buttons["shrub"].isChecked()
    assert not panel.type_card.isVisibleTo(panel.widget())
    panel.set_category("tree")
    assert panel.mode == "tree" and panel.category_buttons["tree"].isChecked() and not panel.category_buttons["shrub"].isChecked()
    shown_presets = [pid for pid, b in panel.preset_buttons.items() if b.isVisibleTo(panel.widget())]
    assert shown_presets and all(presets.get(pid)["values"][params.MODE] == 3 for pid in shown_presets)
    panel.set_category("custom")
    assert panel.type_card.isVisibleTo(panel.widget())
    assert not any(b.isVisibleTo(panel.widget()) for b in panel.preset_buttons.values())     # no presets: it is yours
    assert panel.mode == "tree"                                      # the plant stays as it was
    panel.set_mode(2)                                                # a new kind starts from ITS defaults
    assert panel.mode == "cactus" and panel.values == params.resolve({params.MODE: 2})
    panel.set_category("shrub")
    assert panel.mode == "shrub" and panel.current_preset_id() == presets.builtin()[0]["id"]


def test_importing_a_preset_of_another_kind_moves_the_gallery(panel, tmp_path):
    panel.set_category("cactus")
    panel.save_preset(tmp_path / "cactus")
    panel.set_category("shrub")
    assert panel.import_preset(tmp_path / "cactus.json")
    assert panel.category == "cactus" and panel.mode == "cactus"


def test_randomize_varies_the_chosen_plant_and_never_drifts(panel):
    import random
    panel.set_category("tree")
    base = dict(panel.values)
    panel.rng = random.Random(5)
    panel.randomize()
    first = dict(panel.values)
    assert first != base and first["shape.seed"] != base["shape.seed"]
    assert first[params.MODE] == base[params.MODE] and first["budget.triangles"] == base["budget.triangles"]
    assert panel.rows["shape.height"]["editor"].value() == pytest.approx(first["shape.height"])      # the panel shows it
    assert panel.current_preset_id() is None
    panel.randomize()
    assert panel.values != first
    # always from the plant chosen: the second variation is within the same band of the base, not of the first
    assert 0.5 * base["shape.height"] <= panel.values["shape.height"] <= 1.5 * base["shape.height"]
    panel.set_value("shape.radius", 2.0)                             # an edit is the new starting point
    panel.randomize()
    assert panel.values["shape.radius"] != 2.0 and 1.0 <= panel.values["shape.radius"] <= 3.0


def test_a_randomized_plant_is_planted_with_the_generic_name(panel):
    import random
    panel.set_category("cactus")
    panel.rng = random.Random(2)
    panel.randomize()
    assert panel._name() == "Cactus"
    g = panel.plant_at(QVector3D(0, 0, 0))
    assert g.name == "Cactus" and "Cactus - body" in panel.app.scene.materials


def test_the_category_is_kept_between_sessions(tmp_path):
    from PySide6.QtCore import QSettings
    QSettings.setPath(QSettings.NativeFormat, QSettings.UserScope, str(tmp_path))
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path))
    QApplication.setOrganizationName("PlantStudioTest2")
    QApplication.setApplicationName("tests2")
    a = PlantPanel(App(), persist=True)
    a.set_category("custom")
    a.set_mode(3)
    b = PlantPanel(App(), persist=True)
    assert b.category == "custom" and b.mode == "tree"
    QSettings().clear()
