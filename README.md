# Plant Studio

**Website of the extensions:** <https://moominot.github.io/extensions-ingetrazo/>

Garden plants for [IngeTrazo](https://github.com/moominot), light enough to plant by the hundred.

> **The plants are schematic.** They suggest a garden at a low cost and do not aim to be faithful to real species.

Plants are **generated**, not downloaded: a rounded shrub (stems, 3D folded leaves, flowers) from a handful of settings, with a **triangle budget** you choose. A plant is a component, so its copies share one mesh: in the file, in Blender and in the 3D view.

## State: first panel (gallery, four kinds of plant)

| Done | Not yet |
|---|---|
| Shrub engine (`plant_studio/engine.py`) | Scatter beds |
| One register of settings (`params.py`) | Edit a planted plant in place |
| Built-in presets as JSON files, export/import | Expert view: eye, search, saved layouts |
| Panel: presets, simple view, expert view, Plant, Save, Import | Grasses |
| Colours as named materials (leaves in three tones) | |
| Plant tool: click where to plant, Esc to finish |
| Offline tests and offscreen pictures (`tools/shots.py`) | |

The Plant tool waits for a click in the drawing and plants there, one undo step per plant. Offline pictures are outside IngeTrazo: its theme and its tray header are not there.

## Presets

A preset is a small JSON file with a name and the settings that differ from the default. Built-in: round flowering shrub, large-leaf shrub, low white-flowered shrub. Any plant can be saved as one and shared.

## Install

Copy the `plant_studio` folder into IngeTrazo's plugins folder (Extensions ▸ Open plugins folder) and restart.

## Tests

```bash
INGETRAZO_SRC=<IngeTrazo source> QT_QPA_PLATFORM=offscreen python -m pytest tests
```

## Licence

GPL-3.0-or-later.


## Languages

English, Catalan and Spanish, and 18 more in `plant_studio/locale/` (Arabic, Bulgarian, Chinese, French, German, Indonesian, Italian, Japanese, Korean, Lao, Polish, Portuguese, Russian, Thai, Turkish, Ukrainian, Vietnamese). Those 18 have not been checked by a native speaker.

## Kinds of plant

Shrub, climber (draw a rectangle or a silhouette on a wall and it covers it), cactus (columnar, prickly pear, barrel, agave) and tree. The panel's **gallery** groups the 34 built-in presets by kind, has a **Randomize** button (a variation of the chosen plant, never drifting) and a **Custom** category to build any kind from its defaults.
