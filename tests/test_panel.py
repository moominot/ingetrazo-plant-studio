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
    assert set(panel.rows) == set(params.BY_KEY)


def test_simple_view_shows_the_main_settings_expert_shows_all(panel):
    simple = {p.key for p in params.PARAMS if p.simple}
    assert {k for k in panel.rows if shown(panel, k)} == simple
    panel.set_expert(True)
    assert all(shown(panel, k) for k in panel.rows)
    assert panel.expert_button.isChecked()
    panel.set_expert(False)
    assert {k for k in panel.rows if shown(panel, k)} == simple


def test_a_card_with_nothing_to_show_is_hidden():
    p = PlantPanel(App(), persist=False)
    p.show()
    simple_groups = {q.group for q in params.PARAMS if q.simple}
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
