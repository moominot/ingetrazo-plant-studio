# SPDX-License-Identifier: GPL-3.0-or-later
"""The «Plant Studio» tab: presets, the settings of the plant (main ones, or all of them in expert mode), and the foot
with the actions: Plant, Save preset, Import preset. Built from the register (params.py), after the extensions' style
guide: narrow panel, cards, flat buttons with icons, expert mode in the tray's header."""
from __future__ import annotations

import json
import logging
from pathlib import Path

from PySide6.QtCore import QSettings, QSize, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QDoubleSpinBox, QFileDialog, QHBoxLayout, QLabel, QMessageBox,
                               QScrollArea, QSizePolicy, QSpinBox, QToolButton, QVBoxLayout, QWidget)

from . import engine, icons, params, presets, texts, wheel_guard
from .header_tools import HeaderTools
from .tool import PlantTool
from .texts import tr
from .ui import Card, CentredButton, flat_style

_log = logging.getLogger(__name__)
_STATE = "plant_studio/state"
_EXPERT = "plant_studio/expert"
_SMALL = "QToolButton { padding: 2px 6px; font-size: 11px; }"


def _lang() -> str:
    return str(texts.LANGUAGE() or "en")[:2].lower()


class ColourButton(QToolButton):
    """A swatch of the colour; a click opens the colour dialog."""

    changed = Signal(tuple)

    def __init__(self, rgb=(1.0, 1.0, 1.0), parent=None) -> None:
        super().__init__(parent)
        self._rgb = tuple(rgb)
        self.setMinimumHeight(24)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(self._pick)
        self.set_colour(rgb)

    def colour(self) -> tuple:
        return self._rgb

    def set_colour(self, rgb) -> None:
        self._rgb = tuple(float(c) for c in rgb)
        c = QColor.fromRgbF(*self._rgb)
        self.setStyleSheet(f"QToolButton {{ background: {c.name()}; border: 1px solid rgba(128,128,128,140); "
                           f"border-radius: 5px; }} QToolButton:hover {{ border: 1px solid rgba(128,128,128,220); }}")

    def _pick(self, _checked=False) -> None:
        c = QColorDialog.getColor(QColor.fromRgbF(*self._rgb), self, tr("Choose a colour"))
        if c.isValid():
            self.set_colour((c.redF(), c.greenF(), c.blueF()))
            self.changed.emit(self._rgb)


def _button(text, icon_key, tip="", height=28, icon=18, checkable=False) -> CentredButton:
    b = CentredButton()
    b.setText(text)
    b.setIcon(icons.icon(icon_key))
    b.setToolTip(tip)
    b.setCheckable(checkable)
    b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
    b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
    b.setIconSize(QSize(icon, icon))
    b.setMinimumHeight(height)
    return b


class PlantPanel(QScrollArea):
    def __init__(self, app, persist: bool = True) -> None:
        super().__init__()
        self.app = app
        self._persist = persist
        self.rows: dict = {}                 # key -> {"param", "box", "editor", "reset", "card"}
        self.cards: dict = {}
        self.preset_buttons: dict = {}
        self._loading = True
        self.tool = PlantTool(self.plant_at, self._tool_state, self.stop)
        self.values = params.defaults()
        self.expert = False
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        page = QWidget()
        page.setStyleSheet(flat_style())
        self.setWidget(page)
        lay = QVBoxLayout(page)
        lay.setContentsMargins(6, 8, 6, 6)
        lay.setSpacing(6)

        # the tray's header: expert mode and help
        self.expert_button = QToolButton()
        self.expert_button.setText(tr("Expert mode"))
        self.expert_button.setIcon(icons.icon("expert"))
        self.expert_button.setIconSize(QSize(14, 14))
        self.expert_button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.expert_button.setCheckable(True)
        self.expert_button.setToolTip(tr("Show every setting, not only the main ones."))
        self.expert_button.setStyleSheet(_SMALL)
        self.expert_button.toggled.connect(self.set_expert)
        self.help_button = QToolButton()
        self.help_button.setIcon(icons.icon("help"))
        self.help_button.setIconSize(QSize(14, 14))
        self.help_button.setToolTip(tr("Help"))
        self.help_button.setStyleSheet(_SMALL)
        self.help_button.clicked.connect(self.show_help)
        self.header = HeaderTools(self, [self.expert_button, self.help_button])
        lay.addWidget(self.header.own_row)

        self._build_presets(lay)
        for group in params.TABS["plant"][1]:
            card = Card(tr(params.GROUPS[group]), key=group, icon=group, kind="form")
            self.cards[group] = card
            for p in (q for q in params.PARAMS if q.group == group):
                self._add_row(card, p)
            lay.addWidget(card)
        self._build_foot(lay)
        lay.addStretch(1)

        self._load_state()
        self._loading = False
        self._sync_all()
        self.expert_button.setChecked(self.expert)
        self._apply_view()
        wheel_guard.watch(self)

    # -- building ---------------------------------------------------------------------------
    def _build_presets(self, lay) -> None:
        card = Card(tr("Presets"), key="presets", icon="plant", kind="column")
        self.presets_card = card
        for p in presets.builtin():
            b = _button(presets.label(p, _lang()), "plant", presets.label(p, _lang()), checkable=True)   # (its tip says all of a long name)
            b.clicked.connect(lambda _c=False, pid=p["id"]: self.apply_preset(pid))
            card.body_layout.addWidget(b)
            self.preset_buttons[p["id"]] = b
        lay.addWidget(card)

    def _add_row(self, card, p) -> None:
        editor = self._make_editor(p)
        reset = QToolButton()
        reset.setIcon(icons.icon("reset"))
        reset.setIconSize(QSize(14, 14))
        reset.setFixedSize(22, 22)
        reset.setToolTip(tr("Back to the default"))
        reset.clicked.connect(lambda _c=False, key=p.key: self.set_value(key, params.BY_KEY[key].default))
        box = QWidget()
        h = QHBoxLayout(box)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(2)
        h.addWidget(editor, 1)
        h.addWidget(reset)
        label = QLabel(tr(p.label))
        if p.hint:
            label.setToolTip(tr(p.hint))
            editor.setToolTip(tr(p.hint))
        card.form.addRow(label, box)
        self.rows[p.key] = {"param": p, "box": box, "editor": editor, "reset": reset, "card": card, "label": label}

    def _make_editor(self, p):
        key = p.key
        if p.kind == "colour":
            e = ColourButton(p.default)
            e.changed.connect(lambda rgb, k=key: self.set_value(k, rgb))
        elif p.kind == "bool":
            e = QCheckBox()
            e.toggled.connect(lambda on, k=key: self.set_value(k, on))
        elif p.kind == "int":
            e = QSpinBox()
            e.setRange(int(p.lo), int(p.hi))
            e.setKeyboardTracking(False)
            e.valueChanged.connect(lambda v, k=key: self.set_value(k, v))
        else:
            e = QDoubleSpinBox()
            e.setDecimals(3 if p.step and p.step < 0.01 else 2)
            e.setRange(p.lo, p.hi)
            e.setSingleStep(p.step or 0.05)
            if p.fmt == "m":
                e.setSuffix(" m")
            e.setKeyboardTracking(False)
            e.valueChanged.connect(lambda v, k=key: self.set_value(k, v))
        e.setSizePolicy(QSizePolicy.Ignored if p.kind != "bool" else QSizePolicy.Preferred, QSizePolicy.Fixed)
        if p.kind != "bool":
            e.setMinimumWidth(96)       # room for «0.090 m» and the arrows: a row whose label is long wraps under it
        return e

    def _build_foot(self, lay) -> None:
        self.save_button = _button(tr("Save…"), "save", tr("Save these settings as a preset file."))
        self.import_button = _button(tr("Import…"), "open",
                                     tr("Use a preset file: these settings take its values."))
        self.plant_button = _button(tr("Plant"), "plant", tr("Click in the drawing where to plant it; Esc to finish."),
                                    height=42, icon=22, checkable=True)
        self.save_button.clicked.connect(lambda _c=False: self.save_preset_dialog())
        self.import_button.clicked.connect(lambda _c=False: self.import_preset_dialog())
        self.plant_button.clicked.connect(lambda _c=False: self.toggle_tool())
        row = QHBoxLayout()
        row.setSpacing(4)
        row.addWidget(self.save_button)
        row.addWidget(self.import_button)
        lay.addLayout(row)
        lay.addWidget(self.plant_button)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        self.message.setStyleSheet("color: palette(mid);")
        lay.addWidget(self.message)

    # -- values -----------------------------------------------------------------------------
    def set_value(self, key: str, value) -> None:
        p = params.BY_KEY[key]
        v = params.clamp(p, value)
        if self.values.get(key) == v:
            self._sync_row(key)
            return
        self.values[key] = v
        self._sync_row(key)
        self._refresh_presets()
        self._save_state()

    def apply_values(self, values: dict) -> None:
        self.values = params.resolve(values)
        self._sync_all()
        self._save_state()

    def apply_preset(self, preset_id: str) -> None:
        self.apply_values(presets.get(preset_id)["values"])

    def _sync_row(self, key: str) -> None:
        row = self.rows[key]
        p, v, e = row["param"], self.values[key], row["editor"]
        e.blockSignals(True)
        try:
            if p.kind == "colour":
                e.set_colour(v)
            elif p.kind == "bool":
                e.setChecked(bool(v))
            else:
                e.setValue(v)
        finally:
            e.blockSignals(False)
        row["reset"].setVisible(v != p.default)
        row["label"].setStyleSheet("" if v == p.default else "font-weight: bold;")

    def _sync_all(self) -> None:
        for key in self.rows:
            self._sync_row(key)
        self._refresh_presets()

    def current_preset_id(self):
        for p in presets.builtin():
            if p["values"] == self.values:
                return p["id"]
        return None

    def _refresh_presets(self) -> None:
        now = self.current_preset_id()
        for pid, b in self.preset_buttons.items():
            b.setChecked(pid == now)

    # -- view -------------------------------------------------------------------------------
    def set_expert(self, on: bool) -> None:
        self.expert = bool(on)
        if self.expert_button.isChecked() != self.expert:
            self.expert_button.setChecked(self.expert)
        self._apply_view()
        if self._persist and not self._loading:
            QSettings().setValue(_EXPERT, "true" if self.expert else "false")

    def _apply_view(self) -> None:
        for key, row in self.rows.items():
            row["card"].form.setRowVisible(row["box"], self.expert or row["param"].simple)
        for group, card in self.cards.items():
            card.setVisible(any(self.expert or r["param"].simple for r in self.rows.values() if r["card"] is card))

    def show_help(self) -> None:
        QMessageBox.information(self, tr("Plant Studio"), tr(
            "<b>Plant Studio</b> makes light garden plants: a shrub from a few settings and a triangle budget. "
            "Pick a preset, change what you want and press <b>Plant</b>. A plant is a component: copy it and the copies "
            "share one mesh. Its colours are materials with a name (…- leaves, …- stems, …- flowers): edit them in the "
            "materials window and every copy changes. <b>Expert mode</b> shows every setting."))

    # -- state kept between sessions ---------------------------------------------------------
    def _load_state(self) -> None:
        first = presets.builtin()[0]["values"] if presets.builtin() else params.defaults()
        values = first
        if self._persist:
            s = QSettings()
            try:
                values = params.resolve(json.loads(str(s.value(_STATE, "") or "{}")) or first)
            except (ValueError, KeyError, TypeError):
                values = first
            self.expert = str(s.value(_EXPERT, "false")).lower() == "true"
        self.values = params.resolve(values)

    def _save_state(self) -> None:
        if self._persist and not self._loading:
            QSettings().setValue(_STATE, json.dumps(params.changed(self.values)))

    # -- actions ----------------------------------------------------------------------------
    def say(self, text: str) -> None:
        self.message.setText(text)

    def _name(self) -> str:
        pid = self.current_preset_id()
        return presets.label(presets.get(pid), _lang()) if pid else tr("Plant")

    # -- the tool: the click says where ---------------------------------------------------------
    def _active(self) -> bool:
        return getattr(self.app.viewport, "active_tool", None) is self.tool

    def toggle_tool(self) -> None:
        self.stop() if self._active() else self.start()

    def start(self) -> None:
        """Take up the Plant tool: the next click in the drawing plants."""
        vp = self.app.viewport
        if not self._active():
            vp.set_active_tool(self.tool)
        self.plant_button.setChecked(True)
        self.say(tr("Click where to plant. Esc to finish."))
        focus = getattr(vp, "setFocus", None)
        if callable(focus):
            focus()

    def stop(self) -> None:
        """Leave the Plant tool (the Select tool comes back)."""
        vp = self.app.viewport
        if not self._active():
            self.plant_button.setChecked(False)
            return
        go = getattr(getattr(self.app, "window", None), "_activate_tool", None)
        if callable(go):
            go("select")
        else:
            vp.set_active_tool(None)

    def _tool_state(self, active: bool) -> None:
        self.plant_button.setChecked(active)
        if not active and self.message.text() == tr("Click where to plant. Esc to finish."):
            self.message.clear()

    def plant_at(self, point, viewport=None):
        """Plant the shrub with the current settings with its base at ``point``: ONE undo step. Returns the group or None."""
        from core.history import SnapshotImport
        vp = viewport or self.app.viewport
        values, name, made = dict(self.values), self._name(), []

        def mutate(scene) -> None:
            g = engine.build(values, name=name, materials=scene.materials)
            g.xform.translate(point.x(), point.y(), point.z())
            scene.groups.append(g)
            made.append(g)

        try:
            ok = vp.history.execute(SnapshotImport(mutate))
        except Exception as exc:  # noqa: BLE001 - say it, never break the program
            _log.exception("could not plant")
            self.say(tr("Could not plant: {why}").format(why=exc))
            return None
        if ok is False or not made:
            self.say(tr("Could not plant: {why}").format(why=getattr(vp.history, "last_error", "") or "?"))
            return None
        notify = getattr(vp, "notify_scene_changed", None)
        if notify is not None:
            notify()
        self.say(tr("Planted «{name}», {n} triangles.").format(name=name, n=engine.triangles(made[0])))
        return made[0]

    def save_preset(self, path) -> None:
        path = Path(path)
        if path.suffix.lower() != ".json":
            path = path.with_suffix(".json")
        presets.write(path, path.stem, self.values)
        self.say(tr("Preset saved: {name}").format(name=path.stem))

    def import_preset(self, path) -> bool:
        try:
            preset = presets.read(path)
        except (ValueError, OSError) as exc:
            self.say(tr("Not a Plant Studio preset: {why}").format(why=exc))
            return False
        self.apply_values(preset["values"])
        self.say(tr("Preset imported: {name}").format(name=preset["name"]))
        return True

    def save_preset_dialog(self) -> None:
        path, _f = QFileDialog.getSaveFileName(self, tr("Save preset…"), "", tr("Plant Studio preset") + " (*.json)")
        if path:
            self.save_preset(path)

    def import_preset_dialog(self) -> None:
        path, _f = QFileDialog.getOpenFileName(self, tr("Import preset…"), "", tr("Plant Studio preset") + " (*.json)")
        if path:
            self.import_preset(path)
