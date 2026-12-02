# SPDX-License-Identifier: GPL-3.0-or-later
"""Plant presets: a name and the settings that differ from the default.

The built-in ones are JSON files in ``presets/``; the user's are the same files
anywhere on disk (a preset is exported by writing it, imported by reading it).
Pure Python: no Qt, no IngeTrazo.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import params

FORMAT = "plant-studio-preset"
VERSION = 1
BUILTIN_DIR = Path(__file__).with_name("presets")


def _to_json(values: dict) -> dict:
    return {k: (list(v) if isinstance(v, tuple) else v) for k, v in params.changed(values).items()}


def _from_json(raw: dict) -> dict:
    return params.resolve({k: (tuple(v) if isinstance(v, list) else v) for k, v in raw.items()})


def read(path) -> dict:
    """A preset file as ``{"id", "name", "names", "values"}``, values complete. ValueError if it is not one."""
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise ValueError(f"{path.name} is not a Plant Studio preset")
    if int(data.get("version", 0)) > VERSION:
        raise ValueError(f"{path.name} was made by a newer Plant Studio")
    try:
        values = _from_json(data.get("values", {}))
    except KeyError as exc:
        raise ValueError(f"{path.name}: unknown setting {exc}") from exc
    return {"id": path.stem, "name": data.get("name", path.stem), "names": data.get("names", {}), "values": values}


def write(path, name: str, values: dict, names: dict | None = None) -> None:
    """Save a preset (only what differs from the default)."""
    doc = {"format": FORMAT, "version": VERSION, "name": name, "names": names or {}, "values": _to_json(values)}
    Path(path).write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def builtin() -> list:
    """The built-in presets, in the order of their file names."""
    return [read(p) for p in sorted(BUILTIN_DIR.glob("*.json"))]


def get(preset_id: str) -> dict:
    for p in builtin():
        if p["id"] == preset_id:
            return p
    raise KeyError(preset_id)


def label(preset: dict, language: str = "en") -> str:
    return preset.get("names", {}).get(language) or preset["name"]
