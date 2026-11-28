import numpy as np
import pytest

from mapkit.catalog import AssetError
from mapkit.cli import main
from mapkit.render import render

SPEC = {
    "size": [12, 10], "ppc": 16, "background": "test/grass",
    "terrain": [{"texture": "test/dirt", "shape": {"circle": [9, 7, 2]}, "feather": 0.3, "roughness": 0.6}],
    "rooms": [{"id": "hall", "shape": {"rect": [1, 1, 4, 3]}, "floor": "test/stone-floor", "wall": "test/stone-wall"}],
    "objects": [{"object": "test/boulder", "x": 8, "y": 3, "w": 1.5}],
    "elevation": {"zones": [{"shape": {"rect": [6, 1, 5, 4]}, "height": 2}]},
    "weather": {"time": "afternoon", "season": "autumn", "wind": {"direction": 20, "strength": 0.6},
                "smoke": [{"x": 3, "y": 8}], "rain": {"density": 0.5}},
}


def test_full_render_has_the_right_size_and_is_not_flat():
    image, ctx = render(SPEC)
    assert image.size == (12 * 16, 10 * 16)
    pixels = np.asarray(image.convert("RGB"), dtype=np.float32)
    assert pixels.std() > 5
    assert ctx.heights.at(8, 3) == pytest.approx(2, abs=0.01)


def test_cliff_face_is_drawn_below_the_plateau_and_nowhere_else():
    zones = {"zones": [{"shape": {"rect": [6, 1, 5, 4]}, "height": 2}], "relief": False, "depth": False, "parallax": False}
    with_cliff, _ = render({**SPEC, "objects": [], "weather": {}, "elevation": zones})
    without, _ = render({**SPEC, "objects": [], "weather": {}, "elevation": {**zones, "cliffs": False}})
    diff = np.abs(np.asarray(with_cliff.convert("L"), np.float32) - np.asarray(without.convert("L"), np.float32))
    face = diff[int(5.1 * 16):int(5.9 * 16), int(7 * 16):int(10 * 16)]  # paroi : 2 cases x 0.5 sous le bord sud
    north = diff[0:int(0.9 * 16), int(7 * 16):int(10 * 16)]
    assert face.mean() > 15
    assert north.max() == 0


def test_unknown_asset_suggests_close_ids():
    with pytest.raises(AssetError, match="proches"):
        render({"size": [6, 6], "background": "test/stone-flor"})


def test_cli_render_and_heights_write_files(tmp_path, capsys):
    import json
    spec = tmp_path / "map.json"
    spec.write_text(json.dumps({k: v for k, v in SPEC.items() if k != "weather"}), encoding="utf-8")
    main(["render", str(spec), "-o", str(tmp_path / "map.png")])
    main(["heights", str(spec), "-o", str(tmp_path / "heights.png"), "--ppc", "16"])
    main(["info"])
    assert (tmp_path / "map.png").exists() and (tmp_path / "heights.png").exists()
    assert "objects: 1" in capsys.readouterr().out
