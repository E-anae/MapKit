import numpy as np
import pytest

from mapkit.daytime import PRESETS, with_time
from mapkit.geometry import SpecError
from mapkit.season import hsv, rgb_of_hsv
from mapkit.wind import windy_rain


def test_time_fills_sun_and_ambient_but_the_file_wins():
    spec = with_time({"size": [8, 8], "weather": {"time": "dusk", "sun": {"direction": 300}}, "lighting": {"ambient_intensity": 1.0}})
    sun, ambient, _ = PRESETS["dusk"]
    assert spec["weather"]["sun"]["direction"] == 300
    assert spec["weather"]["sun"]["length"] == sun["length"]
    assert spec["lighting"] == {"ambient": ambient, "ambient_intensity": 1.0}


def test_unknown_time_is_rejected():
    with pytest.raises(SpecError, match="weather.time"):
        with_time({"weather": {"time": "teatime"}})


def test_spec_without_time_is_untouched():
    spec = {"size": [8, 8], "weather": {"rain": {}}}
    assert with_time(spec) is spec


def test_wind_tilts_rain_unless_the_angle_is_given():
    assert windy_rain({"rain": {}, "wind": {"direction": 30, "strength": 1}})["angle"] == 30
    assert windy_rain({"rain": {"angle": 90}, "wind": {"direction": 30}})["angle"] == 90
    assert "angle" not in windy_rain({"rain": {}})


def test_hsv_round_trip():
    rgb = np.array([[[200, 40, 40], [40, 160, 60], [30, 60, 200], [128, 128, 128]]], dtype=np.float32)
    back = rgb_of_hsv(*hsv(rgb))
    assert np.allclose(back, rgb, atol=1.0)
