# SPDX-License-Identifier: GPL-3.0-or-later
"""The Plant tool: it waits for a click in the drawing and plants there. The click is IngeTrazo's own (snapped to the
ground, a face or a point), and the tool stays on, so several plants are a click each, until Esc."""
from __future__ import annotations

from tools.base import Tool

from .texts import tr


class PlantTool(Tool):
    name = "Plant"
    description = "Plant a garden plant where you click."

    def __init__(self, on_place, on_state=None, on_finish=None) -> None:
        self.on_place = on_place            # called with (point, viewport) at every click
        self.on_state = on_state            # told True when the tool is taken up, False when it is left
        self.on_finish = on_finish          # Esc: the panel puts the Select tool back

    def on_activate(self, viewport) -> None:
        self.name = tr("Plant")
        if self.on_state is not None:
            self.on_state(True)
        viewport.flash_status(tr("Click where to plant. Esc to finish."), 6000)

    def on_deactivate(self, viewport) -> None:
        if self.on_state is not None:
            self.on_state(False)

    def on_click(self, ctx) -> None:
        self.on_place(ctx.world, ctx.viewport)

    def on_cancel(self, viewport) -> None:
        if self.on_finish is not None:
            self.on_finish()
