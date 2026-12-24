# SPDX-License-Identifier: GPL-3.0-or-later
"""Plant Studio: garden plants for IngeTrazo, light enough to plant by the hundred.

Plants are generated, not downloaded: a rounded shrub (stems, 3D leaves, flowers)
from a handful of settings, with a triangle budget. Built-in presets give the
usual shrubs; every setting is open in expert mode and any plant can be saved
as a preset file. A plant is a component, so its copies share one mesh, and its
colours are materials with a name, so editing one recolours every copy.

The plants are schematic: they suggest a garden and do not aim to look true to
life.

An extension for IngeTrazo (setup(app), docs/plugins.md).

Install: copy the ``plant_studio`` folder into IngeTrazo's plugins folder
(Extensions ▸ Open plugins folder) and restart IngeTrazo.
"""
from __future__ import annotations

__version__ = "0.3.1"


def _language() -> str:
    from core.i18n import current_language
    return current_language()


def setup(app) -> None:
    from . import icons, texts
    texts.LANGUAGE = _language
    from .panel import PlantPanel
    panel = PlantPanel(app)
    dock = app.add_panel(texts.tr("Plant Studio"), panel, **icons.panel_icon(app, "plant"))
    app.add_menu_action(texts.tr("Plant Studio…"), lambda: app.show_panel(dock),
                        tip=texts.tr("Show the tab: garden plants, light enough to plant by the hundred."))
