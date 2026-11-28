import pytest

from mapkit.context import Context
from mapkit.geometry import SpecError, shape


def test_rect_and_circle_areas():
    assert shape({"rect": [0, 0, 4, 3]}).area == pytest.approx(12)
    assert shape({"circle": [0, 0, 2]}).area == pytest.approx(3.14159 * 4, rel=0.01)


def test_union_and_subtract_compose():
    ring = shape({"circle": [0, 0, 3], "subtract": [{"circle": [0, 0, 2]}]})
    assert ring.area == pytest.approx(3.14159 * 5, rel=0.02)
    both = shape({"union": [{"rect": [0, 0, 2, 2]}, {"rect": [1, 0, 2, 2]}]})
    assert both.area == pytest.approx(6)


def test_line_has_its_width():
    band = shape({"line": [[0, 0], [10, 0]], "width": 2})
    assert band.bounds[3] - band.bounds[1] == pytest.approx(2, abs=0.05)


def test_room_ids_resolve_and_unknown_ids_fail():
    ctx = Context(10, 10, 16)
    ctx.geoms["hall"] = shape({"rect": [1, 1, 3, 3]})
    assert ctx.geom("hall").area == pytest.approx(9)
    with pytest.raises(SpecError, match="pièce inconnue"):
        ctx.geom("cellar")
