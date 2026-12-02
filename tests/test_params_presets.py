import json

import pytest

from plant_studio import params, presets


def test_every_param_is_described_once_and_valid():
    keys = [p.key for p in params.PARAMS]
    assert len(keys) == len(set(keys))
    for p in params.PARAMS:
        assert p.kind in params.KINDS
        assert p.group in params.GROUPS
        assert params.clamp(p, p.default) == p.default, p.key
        if p.lo is not None:
            assert p.lo <= p.default <= p.hi, p.key


def test_clamp_and_unknown_keys():
    v = params.resolve({"shape.radius": 99, "stems.count": 2.6, "leaves.colour": (2, -1, 0.5)})
    assert v["shape.radius"] == 8.0
    assert v["stems.count"] == 4                       # forced to its minimum, an int
    assert v["leaves.colour"] == (1.0, 0.0, 0.5)
    with pytest.raises(KeyError):
        params.resolve({"nope": 1})


def test_changed_keeps_only_what_differs():
    assert params.changed({}) == {}
    assert params.changed({"shape.radius": 0.6}) == {}          # the default
    assert params.changed({"shape.radius": 1.0}) == {"shape.radius": 1.0}


def test_builtin_presets_load_and_are_complete():
    found = presets.builtin()
    assert len(found) >= 3
    for p in found:
        assert set(p["values"]) == set(params.BY_KEY)
        assert p["name"] and presets.label(p, "ca") != ""
    assert presets.label(presets.get("01-round-flowering"), "ca") == "Mata rodona florida"
    assert presets.label(presets.get("01-round-flowering"), "xx") == "Round flowering shrub"


def test_preset_export_import_roundtrip(tmp_path):
    values = params.resolve({"shape.radius": 1.2, "flowers.count": 9, "flowers.colour": (0.1, 0.2, 0.3)})
    path = tmp_path / "mine.json"
    presets.write(path, "Mine", values, {"ca": "La meva"})
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert set(raw["values"]) == {"shape.radius", "flowers.count", "flowers.colour"}   # only what differs
    back = presets.read(path)
    assert back["values"] == values and back["name"] == "Mine" and back["names"] == {"ca": "La meva"}


def test_foreign_or_newer_or_broken_files_are_refused(tmp_path):
    for body in ('{"format": "other"}', '{"format": "plant-studio-preset", "version": 99}',
                 '{"format": "plant-studio-preset", "version": 1, "values": {"nope": 1}}'):
        f = tmp_path / "x.json"
        f.write_text(body, encoding="utf-8")
        with pytest.raises(ValueError):
            presets.read(f)


def test_randomize_varies_inside_the_limits_and_keeps_what_must_stay():
    import random
    base = presets.get("21-prickly-pear")["values"]
    out = params.randomize(base, random.Random(1))
    assert out != base and out["shape.seed"] != base["shape.seed"]
    for key in (params.MODE, "cactus.kind", "budget.triangles", "budget.two_sided"):
        assert out[key] == base[key]
    for p in params.PARAMS:
        if p.kind in ("number", "int"):
            assert p.lo <= out[p.key] <= p.hi
    assert out["shape.height"] != base["shape.height"]
    assert out["cover.density"] == base["cover.density"]            # a setting of another kind of plant is left alone
    assert params.randomize(base, random.Random(1)) == out          # the same dice, the same variation
    assert params.randomize(base, random.Random(2)) != out


def test_randomize_does_not_invent_flowers_and_keeps_colours_valid():
    import random
    base = presets.get("22-agave")["values"]                        # no flowers
    for seed in range(20):
        out = params.randomize(base, random.Random(seed), 0.6)
        assert out["flowers.count"] == 0
        assert all(0.0 <= c <= 1.0 for c in out["leaves.colour"])
