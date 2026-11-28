import json

import pytest

from mapkit.geometry import SpecError
from mapkit.spec import check, load_spec


def test_minimal_spec_is_valid():
    check({"size": [10, 8]})


@pytest.mark.parametrize("spec, message", [
    ({"size": [10, 8], "colour": "red"}, "clés inconnues"),
    ({"size": [2, 8]}, "size"),
    ({"size": [10, 8], "rooms": [{"id": "a", "shape": {"rect": [0, 0, 2, 2]}}, {"id": "a", "shape": {"rect": [3, 3, 2, 2]}}]}, "double"),
    ({"size": [10, 8], "objects": [{"x": 1, "y": 1}]}, "object"),
    ({"size": [10, 8], "weather": {"thunder": True}}, "weather"),
    ({"size": [10, 8], "elevation": {"zones": [{"shape": {"circle": [5, 4, 2]}, "height": 1, "mode": "raise"}]}}, "mode"),
])
def test_invalid_specs_are_rejected_with_a_hint(spec, message):
    with pytest.raises(SpecError, match=message):
        check(spec)


def test_load_spec_reports_bad_json(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{ not json", encoding="utf-8")
    with pytest.raises(SpecError, match="JSON invalide"):
        load_spec(path)


def test_load_spec_reads_a_file(tmp_path):
    path = tmp_path / "map.json"
    path.write_text(json.dumps({"size": [12, 9], "title": "x"}), encoding="utf-8")
    assert load_spec(path)["size"] == [12, 9]
