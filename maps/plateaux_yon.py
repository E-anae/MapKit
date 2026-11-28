#!/usr/bin/env python3
"""Plateaux de Yon (Wild Beyond the Witchlight, chapitre 4) : carte des rencontres aléatoires 2, 3, 4 et 6.

D'après le croquis : une lande herbeuse traversée d'ouest en est par un chemin de terre ; au nord-ouest, un
champ de roche nue et de gros rochers (le galeb duhr y jaillit du sol) ; au nord-est, le socle dallé d'une
tour en ruine cerclé de pierres, les ruches de paille de Mudlump et une souche ; ailleurs, buissons, arbres
épars (quelques-uns aux feuilles bleues, on est en Féerie), fleurs et mares. Plein jour, ciel changeant.
1 case = 1,50 m, 70 px par case comme les autres cartes de combat de la campagne.

    python3 maps/plateaux_yon.py   (depuis la racine du dépôt), puis python3 cli.py render maps/plateaux_yon.json
"""
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "plateaux_yon.json"
W, H = 48, 34
WFW = "WFWMFRDX/"

GRASS = WFW + "grass-01-a"
GRASS_DESAT = WFW + "grass-desaturated-01-a"
GRASS_LONG = WFW + "grass-long-01-a"
MOSS = WFW + "moss-01-a"
DIRT = WFW + "dirt-01-a"
ROCK_GROUND = WFW + "stone-base-texture-01-a"
FLOWERS = WFW + "environmental-overlay-tiny-flowers-01-a"

ROCKFIELD = [[-1, -1], [19.5, -1], [19.0, 2.5], [17.2, 6.0], [14.0, 8.0], [11.0, 9.6], [8.6, 13.0], [6.0, 14.8], [2.0, 14.4], [-1, 14.8]]
ROAD = [[-1, 19.4], [4, 18.4], [8, 19.0], [13, 20.4], [18, 20.8], [22, 20.6], [26, 19.0], [30, 17.4], [35, 17.0], [40, 16.8],
        [44, 17.6], [49, 18.8]]
RUIN = (37.0, 8.0, 3.2)
HIVES = [(31.5, 4.0), (32.6, 12.0), (42.5, 12.5)]
STUMP = (44.6, 5.6)
PONDS = [{"ellipse": [20.0, 13.5, 1.0, 0.55]}, {"ellipse": [6.0, 23.0, 1.0, 0.6]}, {"ellipse": [26.0, 26.5, 1.4, 0.8], "rotate": 10},
         {"ellipse": [40.0, 26.0, 1.9, 1.0], "rotate": -5}]
TREE_TINTS = ["#3e6a2e", "#35602a", "#4a7232", "#2f5626"]
FEY_TINTS = ["#2f8a9a", "#3a9aa8"]
BUSH_TINTS = ["#4a6e30", "#3f6a2e", "#55703a"]
FLOWER_TINTS = ["#b07ac8", "#c890d8", "#9a6ab8"]
ROCK_TINTS = ["#7a7a76", "#6e706a", "#85847e"]
SHARP = ["sharp-rock-01-a", "sharp-rock-02-a", "sharp-stone-01-a", "sharp-stone-02-a", "sharp-stone-03-a", "sharp-boulder-01-a",
         "sharp-boulder-02-a"]


def rockfield():
    return {"polygon": ROCKFIELD, "smooth": True}


def ground():
    """Lande olive tachée de terre sombre, champ de roche craquelée, chemin, halo de terre autour du socle, mares grises."""
    return [
        {"texture": GRASS_DESAT, "shape": "full", "tint": "#454d2c", "tint_strength": 0.55, "seed": 1},
        {"texture": GRASS, "shape": "full", "seed": 2, "opacity": 0.8, "tint": "#4a5a2c", "tint_strength": 0.55,
         "mottle": {"grain": 4.0, "cover": 0.5, "soft": 0.7}},
        {"texture": GRASS_LONG, "shape": "full", "seed": 3, "opacity": 0.6, "mottle": {"grain": 2.6, "cover": 0.3, "soft": 0.6},
         "tint": "#46522a", "tint_strength": 0.5},
        {"texture": DIRT, "shape": "full", "seed": 4, "opacity": 0.6, "tint": "#3e3a2c", "tint_strength": 0.5,
         "mottle": {"grain": 2.2, "cover": 0.28, "soft": 0.4}},
        {"texture": FLOWERS, "shape": "full", "seed": 6, "opacity": 0.9, "mottle": {"grain": 3.0, "cover": 0.5, "soft": 0.6}},
        {"texture": ROCK_GROUND, "shape": rockfield(), "feather": 0.4, "roughness": 1.8, "grain": 2.0, "seed": 7, "tint": "#86847c",
         "tint_strength": 0.5},
        {"texture": WFW + "cracked-stone-01-a", "shape": rockfield(), "feather": 0.4, "roughness": 1.8, "grain": 2.0, "seed": 7,
         "opacity": 0.5, "tint": "#45443e", "tint_strength": 0.55},
        {"texture": DIRT, "shape": {"line": ROAD, "width": 2.2}, "feather": 0.2, "roughness": 0.6, "grain": 0.8, "seed": 9,
         "tint": "#8a6a45", "tint_strength": 0.4, "edge": {"color": "#2e2414", "width": 0.3, "opacity": 0.3}},
        {"texture": DIRT, "shape": {"circle": [RUIN[0], RUIN[1], RUIN[2] + 1.6]}, "feather": 0.3, "roughness": 0.9, "grain": 1.0,
         "seed": 10, "tint": "#8a7048", "tint_strength": 0.45},
        {"texture": WFW + "water-01-a", "shape": {"union": PONDS}, "feather": 0.15, "roughness": 0.4, "grain": 0.6, "seed": 11,
         "tint": "#566676", "tint_strength": 0.75, "edge": {"color": "#26323a", "width": 0.3, "opacity": 0.5}},
    ]


def rooms():
    x, y, r = RUIN
    return [{"id": "ruine", "shape": {"circle": [x, y, r]}, "floor": "dd0MabYE/texture-neutral-stone-6x6-neutral", "floor_scale": 0.8,
             "tint": "#7a7876", "tint_strength": 0.5, "depth": 0.3}]


def ruin_stones():
    """Le cercle de pierres moussues autour du dallage."""
    x, y, r = RUIN
    rnd = random.Random(2)
    objs = []
    for k in range(12):
        a = math.radians(k * 30 + rnd.uniform(-6, 6))
        px, py = round(x + (r + 0.15) * math.cos(a), 2), round(y + (r + 0.15) * math.sin(a), 2)
        objs.append({"object": WFW + rnd.choice(SHARP), "x": px, "y": py, "w": rnd.uniform(1.0, 1.3), "rot": rnd.randint(0, 359),
                     "tint": rnd.choice(ROCK_TINTS), "tint_strength": 0.6})
        objs.append({"object": WFW + "moss-cluster-0%d-a" % rnd.randint(1, 3), "x": px, "y": py, "w": 0.6, "z": 1,
                     "rot": rnd.randint(0, 359), "tint": "#4f6a30", "tint_strength": 0.5})
    return objs


def apiary():
    """Les ruches de terre cuite de Mudlump, des abeilles autour, la souche."""
    objs = []
    for k, (x, y) in enumerate(HIVES):
        objs.append({"object": WFW + "urn-large-02-a", "x": x, "y": y, "w": 1.9, "rot": 40 + k * 70, "tint": "#9a6a60",
                     "tint_strength": 0.7, "fixed": True})
        objs.append({"object": "bQX68SIx/animal-bees-%d" % (1 + k % 2), "x": x + 0.5, "y": y - 0.5, "w": 0.9, "z": 2, "fixed": True,
                     "shadow": False})
    objs.append({"object": "LHSXqd1D/tree-stump", "x": STUMP[0], "y": STUMP[1], "w": 3.0, "tint": "#b08a3a", "tint_strength": 0.55})
    return objs


def scatter():
    keep_road = {"line": ROAD, "width": 3.0}
    ruin_zone = {"circle": [RUIN[0], RUIN[1], RUIN[2] + 2.2]}
    hives = [{"circle": [x, y, 1.6]} for x, y in HIVES] + [{"circle": [STUMP[0], STUMP[1], 1.6]}]
    ponds = [{"union": PONDS, "grow": 0.6}]
    clear = [keep_road, ruin_zone, rockfield()] + hives + ponds
    boulders = [WFW + n for n in SHARP]
    return [
        {"in": rockfield(), "objects": boulders, "density": 0.16, "min_dist": 1.6, "scale": [1.1, 2.6], "rot": "random", "seed": 21,
         "tint": ROCK_TINTS, "tint_strength": 0.6, "flip": True},
        {"in": rockfield(), "objects": [WFW + "sharp-stone-01-a", WFW + "sharp-stone-02-a", WFW + "pebble-scatter-01-a"],
         "density": 0.06, "min_dist": 1.0, "scale": [0.6, 1.0], "rot": "random", "seed": 22, "tint": ROCK_TINTS, "tint_strength": 0.4},
        {"in": {"rect": [0, 0, W, H]}, "avoid": clear, "objects": [WFW + "sharp-stone-01-a", WFW + "sharp-stone-02-a", WFW + "sharp-stone-03-a"],
         "density": 0.012, "min_dist": 3.0, "scale": [0.5, 0.9], "rot": "random", "seed": 23, "tint": ROCK_TINTS, "tint_strength": 0.6},
        {"in": {"rect": [0, 0, W, H]}, "avoid": clear, "objects": [WFW + "bush-02-a", WFW + "bush-03-a", WFW + "bush-rounded-01-a", WFW + "bush-berries-01-a"],
         "density": 0.035, "min_dist": 2.2, "scale": [0.6, 1.0], "rot": "random", "seed": 24, "tint": BUSH_TINTS, "tint_strength": 0.4,
         "flip": True},
        {"in": {"rect": [0, 0, W, H]}, "avoid": clear, "objects": [WFW + "bush-berries-02-a", WFW + "bush-berries-03-a", WFW + "azaleas-01-a"],
         "density": 0.025, "min_dist": 2.5, "scale": [0.5, 0.8], "rot": "random", "seed": 25, "tint": BUSH_TINTS, "tint_strength": 0.35},
        {"in": {"rect": [0, 0, W, H]}, "avoid": [keep_road, ruin_zone] + ponds, "objects": [WFW + "grass-clump-small-01-a", WFW + "wild-plant-small-01-a",
                                                                             WFW + "clover-patch-01-a"],
         "density": 0.12, "min_dist": 0.9, "scale": [0.8, 1.4], "rot": "random", "seed": 26, "tint": BUSH_TINTS, "tint_strength": 0.35,
         "z": -2},
        {"along": [p for p in ROAD], "objects": [WFW + "pebble-scatter-01-a", WFW + "pebble-scatter-02-a"], "spacing": 2.5, "jitter": 0.6,
         "scale": [0.7, 1.0], "rot": "random", "seed": 27, "z": -1},
        {"in": {"rect": [0, 0, W, H]}, "avoid": clear + [{"line": ROAD, "width": 5.0}], "objects": [WFW + "elm-tree-4x4-01-a", WFW + "oak-tree-4x4-01-a",
                                                                                    WFW + "maple-tree-4x4-01-a"],
         "density": 0.012, "min_dist": 4.5, "scale": [0.55, 0.85], "rot": "random", "seed": 28, "tint": TREE_TINTS, "tint_strength": 0.4,
         "flip": True, "z": 3, "shadow": {"offset": 0.45, "blur": 0.3, "opacity": 0.6}},
        {"in": {"rect": [0, 0, W, H]}, "avoid": clear + [{"line": ROAD, "width": 5.0}], "objects": [WFW + "elm-tree-4x4-01-a", WFW + "oak-tree-4x4-01-a"],
         "count": 4, "min_dist": 8.0, "scale": [0.55, 0.75], "rot": "random", "seed": 29, "tint": FEY_TINTS, "tint_strength": 0.6,
         "z": 3, "shadow": {"offset": 0.45, "blur": 0.3, "opacity": 0.6}},
        {"in": {"union": PONDS, "grow": 0.5}, "objects": [WFW + "grass-clump-small-01-a", WFW + "wild-plant-small-01-a"],
         "count": 14, "min_dist": 0.6, "scale": [0.8, 1.2], "rot": "random", "seed": 30, "tint": BUSH_TINTS, "tint_strength": 0.35},
    ]


def weather():
    return {"sun": {"direction": 45, "length": 0.7, "softness": 1.0, "shadows": 1.0, "color": "#fff0c0", "intensity": 0.12},
            "clouds": {"cover": 0.4, "grain": 12, "opacity": 0.25, "seed": 3}}


def build():
    spec = {
        "title": "Plateaux de Yon", "size": [W, H], "ppc": 70,
        "terrain": ground(),
        "rooms": rooms(),
        "objects": ruin_stones() + apiary(),
        "scatter": scatter(),
        "props": {"scale": 1.2, "upto": 2.0, "min": 0.45},
        "lighting": {"ambient": "#f4f0e4", "ambient_intensity": 1.0},
        "weather": weather(),
    }
    OUT.write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"écrit : {OUT}")


if __name__ == "__main__":
    build()
