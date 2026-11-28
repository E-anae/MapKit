import pytest

from mapkit.context import Context
from mapkit.elevation import build_heights, march, parallax
from mapkit.geometry import shape

PLATEAU = {"rect": [2, 2, 6, 4]}  # cases 2..8 en x, 2..6 en y


def heights_of(zones, **extra):
    ctx = Context(12, 12, 16)
    ctx.geoms["room"] = shape({"rect": [9, 9, 2, 2]})
    build_heights(ctx, {"elevation": {"zones": zones, **extra}})
    return ctx


def test_plateau_is_high_inside_and_flat_outside():
    ctx = heights_of([{"shape": PLATEAU, "height": 2}])
    assert ctx.heights.at(5, 4) == pytest.approx(2, abs=0.01)
    assert ctx.heights.at(10, 1) == pytest.approx(0, abs=0.01)


def test_modes_add_set_and_max():
    ctx = heights_of([{"shape": PLATEAU, "height": 2}, {"shape": {"rect": [4, 3, 2, 2]}, "height": 1, "mode": "add"},
                      {"shape": {"rect": [2, 2, 1, 1]}, "height": 0.5, "mode": "max"}, {"shape": "room", "height": -1}])
    assert ctx.heights.at(5, 4) == pytest.approx(3, abs=0.01)  # add : sur le plateau
    assert ctx.heights.at(2.5, 2.5) == pytest.approx(2, abs=0.01)  # max n'abaisse pas
    assert ctx.heights.at(10, 10) == pytest.approx(-1, abs=0.01)  # set sur une pièce citée par son id


def test_slope_softens_the_edge_without_leaking_far():
    ctx = heights_of([{"shape": {"circle": [6, 6, 4]}, "height": 2, "slope": 2}])
    assert ctx.heights.at(6, 6) == pytest.approx(2, abs=0.05)
    assert 0.2 < ctx.heights.at(9, 6) < 1.8  # dans la pente
    assert ctx.heights.at(11.5, 6) == pytest.approx(0, abs=0.01)


def test_cliff_face_shows_below_the_south_edge_only():
    ctx = heights_of([{"shape": PLATEAU, "height": 2}])
    covered, first, rise = march(ctx.heights, (0, -1), 0.5, threshold=0.3)
    px = ctx.heights.px
    assert covered[int(6.4 * px), int(5 * px)]  # sous le bord sud : paroi (2 x 0.5 = 1 case)
    assert not covered[int(7.3 * px), int(5 * px)]  # au-delà du pied
    assert not covered[int(1.5 * px), int(5 * px)]  # au nord : rien
    assert rise[int(6.4 * px), int(5 * px)] == pytest.approx(2, abs=0.05)


def test_parallax_grows_objects_up_high():
    ctx = heights_of([{"shape": PLATEAU, "height": 2}])
    assert parallax(ctx, 5, 4) > 1 > parallax(ctx, 10, 10) - 0.001
    off = heights_of([{"shape": PLATEAU, "height": 2}], parallax=False)
    assert parallax(off, 5, 4) == 1.0
