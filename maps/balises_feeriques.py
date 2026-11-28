#!/usr/bin/env python3
"""Balises féeriques (Wild Beyond the Witchlight, chapitre 4, Yon) : carte de combat.

D'après le croquis : trois tours rondes de pierre portent chacune un grand braséro de cuivre ; deux se dressent
sur un îlot rocheux dans l'eau sombre du lac, la troisième sur le rivage. Seule la première est allumée (le prince
Alagarthas va de l'une à l'autre). Plage de sable, roche craquelée au sud, une barque tirée au bord. Longues
ombres des tours sur l'eau. 1 case = 1,50 m, 70 px par case comme les autres cartes de combat de la campagne.

    python3 maps/balises_feeriques.py   (depuis la racine du dépôt), puis python3 cli.py render maps/balises_feeriques.json
"""
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "balises_feeriques.json"
W, H = 50, 40
WFW = "WFWMFRDX/"
NWC = "H0qJGoEK/"
TOWER_R = 3.9
BOWL_R = 2.3
# (id, x, y, allumée)
TOWERS = [("balise_ouest", 13.0, 13.0, True), ("balise_est", 41.3, 11.0, False), ("balise_rivage", 26.5, 37.0, False)]
SUN_DIR = 52  # où tombent les ombres (degrés, 0 est, 90 sud)

WATER = "vNMdoonO/ocean-calm-15x15"
SAND = WFW + "sand-01-a"
ROCK = NWC + "texture-stone-15x15-light"
CRACKS = WFW + "cracked-stone-01-a"
MOSS = WFW + "moss-desaturated-01-a"
ROCK_TINTS = ["#6f706b", "#7a7a74", "#666863", "#80807a"]
GRASS_TINTS = ["#5f7a3a", "#6e8a42", "#556e34"]

SHORE = [[-1, 30.0], [3, 29.6], [7, 30.8], [11, 31.6], [14, 32.4], [17, 31.6], [21, 30.8], [25, 31.6], [29, 31.2],
         [32, 30.4], [35, 30.0], [38, 29.2], [42, 28.8], [46, 28.0], [51, 27.4]]
ROCK_LINE = [[-1, 34.6], [6, 34.2], [12, 35.0], [18, 34.6], [24, 34.0], [30, 34.6], [36, 33.6], [42, 34.2], [51, 33.2]]


def land():
    return {"polygon": SHORE + [[51, 41], [-1, 41]], "smooth": True}


def lake():
    return {"polygon": SHORE + [[51, -1], [-1, -1]], "smooth": True}


def rocky():
    return {"polygon": ROCK_LINE + [[51, 41], [-1, 41]], "smooth": True}


def islet(x, y, seed):
    """Îlot de roche sous une tour : un cercle bosselé un peu plus large que la tour."""
    rnd = random.Random(seed)
    pts = []
    for k in range(14):
        a = math.radians(k * 360 / 14 + rnd.uniform(-8, 8))
        r = TOWER_R + rnd.uniform(0.3, 0.8)
        pts.append([round(x + r * math.cos(a), 2), round(y + r * math.sin(a), 2)])
    return {"polygon": pts, "smooth": True}


def shadow_band(x, y, length):
    a = math.radians(SUN_DIR)
    start = [round(x + 1.5 * math.cos(a), 2), round(y + 1.5 * math.sin(a), 2)]
    return {"line": [start, [round(x + length * math.cos(a), 2), round(y + length * math.sin(a), 2)]], "width": TOWER_R * 1.9}


def ground():
    layers = [
        {"texture": WATER, "shape": "full", "tint": "#0a2242", "tint_strength": 0.78, "scale": 0.7, "seed": 2},
        {"texture": WATER, "shape": lake(), "tint": "#081a30", "tint_strength": 0.8, "scale": 0.7, "opacity": 0.5, "seed": 3,
         "mottle": {"grain": 7, "cover": 0.45, "soft": 0.7}},
    ]
    for _, x, y, _ in TOWERS[:2]:
        layers.append({"texture": NWC + "texture-cutaway-15x15-dark", "shape": shadow_band(x, y, 20), "feather": 0.6,
                       "opacity": 0.85, "seed": 10})
    layers.append({"texture": WATER, "shape": {"line": [[px, py - 0.9] for px, py in SHORE], "width": 2.6}, "feather": 0.9,
                   "tint": "#1a5a78", "tint_strength": 0.7, "scale": 0.7, "opacity": 0.8, "seed": 4})
    layers += [
        {"texture": SAND, "shape": land(), "feather": 0.15, "roughness": 0.5, "grain": 2.5, "seed": 5, "tint": "#736c5c",
         "tint_strength": 0.72, "edge": {"color": "#3a3528", "width": 0.5, "opacity": 0.35}},
        {"texture": ROCK, "shape": rocky(), "feather": 0.25, "roughness": 1.4, "grain": 1.4, "seed": 7, "tint": "#7c7a74",
         "tint_strength": 0.55},
        {"texture": CRACKS, "shape": rocky(), "seed": 8, "opacity": 0.45, "tint": "#3e3c38", "tint_strength": 0.55},
        {"texture": MOSS, "shape": rocky(), "seed": 9, "opacity": 0.4, "mottle": {"grain": 1.4, "cover": 0.15, "soft": 0.5}},
    ]
    for k, (_, x, y, _) in enumerate(TOWERS[:2]):
        layers.append({"texture": ROCK, "shape": islet(x, y, k), "feather": 0.2, "roughness": 0.6, "grain": 0.8, "seed": 11 + k,
                       "tint": "#55565a", "tint_strength": 0.65, "edge": {"color": "#1d1f22", "width": 0.4, "opacity": 0.5}})
    return layers


def rooms():
    """Chaque tour : dallage intérieur, rebord de grosses pierres claires, bol de cuivre au centre."""
    out = []
    for tid, x, y, lit in TOWERS:
        out.append({"id": tid, "shape": {"circle": [x, y, TOWER_R]}, "floor": WFW + "stone-tile-floor-01-a", "tint": "#a8a8a2",
                    "tint_strength": 0.45, "depth": 0.4})
        out.append({"id": tid + "_rebord", "shape": {"circle": [x, y, TOWER_R], "subtract": [{"circle": [x, y, TOWER_R - 1.0]}]},
                    "floor": "tvoXFkvg/citystreet-flagstone-texture", "tint": "#a9a8a2", "tint_strength": 0.6,
                    "wall": "DTJ7xyKp/walls/dungeon-room-builder-dark-thin-wall", "wall_width": 0.18, "depth": 0.25})
        out.append({"id": tid + "_bol", "shape": {"circle": [x, y, BOWL_R]}, "floor": WFW + "ash-01-a",
                    "tint": "#3a2214" if lit else "#3a2618", "tint_strength": 0.6, "wall": "upLVvmXZ/walls/woodwall1",
                    "wall_width": 0.45, "depth": 0.7, "depth_opacity": 0.5})
    return out


def tower_dressing():
    """Braises ou cendres froides dans chaque bol, mousse et pierres tombées sur le dallage."""
    rnd = random.Random(4)
    objs = []
    for _tid, x, y, lit in TOWERS:
        for k in range(0):
            a, r = math.radians(rnd.uniform(0, 360)), rnd.uniform(0, BOWL_R - 0.6)
            sprite = WFW + ("lava-rock-small-0%d-a" % (1 + k % 7) if lit else "burnt-log-0%d-a" % (1 + k % 2))
            objs.append({"object": sprite, "x": round(x + r * math.cos(a), 2), "y": round(y + r * math.sin(a), 2),
                         "w": rnd.uniform(0.45, 0.8), "rot": rnd.randint(0, 359), "z": 1, "fixed": True,
                         "tint": None if lit else "#2a2420", "tint_strength": 0.5})
        for k in range(3):
            a = math.radians(rnd.uniform(0, 360))
            objs.append({"object": WFW + "moss-cluster-0%d-a" % (1 + k), "x": round(x + 3.0 * math.cos(a), 2),
                         "y": round(y + 3.0 * math.sin(a), 2), "w": 0.8, "rot": rnd.randint(0, 359), "z": 1,
                         "tint": "#55703a", "tint_strength": 0.4})
    return [{k: v for k, v in o.items() if v is not None} for o in objs]


def shore_props():
    return [
        {"object": WFW + "rowboat-01-a-ashen", "x": 20.0, "y": 30.6, "w": 1.5, "rot": 112},
        {"object": WFW + "rowboat-oar-01-a-ashen", "x": 18.6, "y": 32.6, "w": 0.3, "rot": 70, "z": 1},
        {"object": WFW + "rope-coil-02-a", "x": 21.6, "y": 32.8, "w": 0.7, "z": 1},
    ]


def scatter():
    sharp = [WFW + n for n in ("sharp-rock-01-a", "sharp-rock-02-a", "sharp-boulder-01-a", "sharp-boulder-02-a", "rock-03-a",
                                "rock-02-a")]
    rings = [{"circle": [x, y, TOWER_R + 1.3], "subtract": [{"circle": [x, y, TOWER_R + 0.2]}]} for _, x, y, _ in TOWERS]
    towers = [{"circle": [x, y, TOWER_R + 0.8]} for _, x, y, _ in TOWERS]
    landing = {"ellipse": [20.5, 32, 3.5, 2.5]}
    return [
        {"in": {"union": rings}, "objects": sharp, "count": 28, "min_dist": 1.1, "scale": [0.9, 1.5], "rot": "random",
         "seed": 11, "tint": ROCK_TINTS, "tint_strength": 0.55, "flip": True},
        {"in": land(), "avoid": towers + [landing], "objects": sharp, "density": 0.045, "min_dist": 2.2, "scale": [0.8, 1.5],
         "rot": "random", "seed": 12, "tint": ROCK_TINTS, "tint_strength": 0.55, "flip": True},
        {"in": land(), "avoid": towers, "objects": [WFW + "pebble-scatter-01-a", WFW + "pebble-scatter-02-a", WFW + "pebble-01-a"],
         "density": 0.12, "min_dist": 1.0, "scale": [0.6, 1.0], "rot": "random", "seed": 13, "z": -1, "tint": "#8a8478",
         "tint_strength": 0.4},
        {"along": [[x, y + 1.2] for x, y in SHORE], "objects": [WFW + "grass-clump-small-01-a", WFW + "wild-plant-small-01-a"],
         "spacing": 1.1, "jitter": 1.2, "scale": [0.8, 1.3], "rot": "random", "seed": 14, "tint": GRASS_TINTS, "tint_strength": 0.4},
        {"in": {"line": [[px, py - 1.2] for px, py in SHORE], "width": 2.2}, "objects": [WFW + "grass-clump-small-01-a"], "count": 28,
         "min_dist": 0.8, "scale": [0.7, 1.1], "rot": "random", "seed": 16, "tint": GRASS_TINTS, "tint_strength": 0.4, "z": -1},
        {"in": rocky(), "avoid": towers, "objects": [WFW + "grass-clump-small-01-a", WFW + "moss-cluster-01-a", WFW + "moss-cluster-02-a"],
         "density": 0.06, "min_dist": 1.4, "scale": [0.6, 1.0], "rot": "random", "seed": 15, "tint": GRASS_TINTS,
         "tint_strength": 0.4, "z": -1},
    ]


def lighting():
    sources = []
    for _, x, y, lit in TOWERS:
        if lit:
            sources.append({"x": x, "y": y, "radius": 6.0, "color": "#ff8a2c", "intensity": 0.55, "falloff": 0.3, "shadows": False})
    return {"ambient": "#b8c2d6", "ambient_intensity": 0.95, "sources": sources}


def overlays():
    x, y = TOWERS[0][1], TOWERS[0][2]
    return [{"texture": WFW + "lava-01-a", "shape": {"circle": [x, y, BOWL_R - 0.25]}, "after_light": True, "seed": 6,
             "mottle": {"grain": 0.16, "cover": 0.3, "soft": 0.1}},
            *[{"texture": WFW + "ash-01-a", "shape": {"circle": [tx, ty, BOWL_R - 0.25]}, "tint": "#120c08", "tint_strength": 0.8,
               "seed": 7, "mottle": {"grain": 0.16, "cover": 0.3, "soft": 0.1}} for _, tx, ty, lit in TOWERS if not lit],
            {"texture": WFW + "environmental-overlay-fire-embers-01-a", "shape": {"circle": [TOWERS[0][1], TOWERS[0][2], BOWL_R - 0.2]},
             "opacity": 1.0, "after_light": True, "seed": 5}]


def build():
    spec = {
        "title": "Balises féeriques", "size": [W, H], "ppc": 70,
        "terrain": ground(),
        "rooms": rooms(),
        "objects": tower_dressing() + shore_props(),
        "scatter": scatter(),
        "props": {"scale": 1.15, "upto": 2.0, "min": 0.45},
        "lighting": lighting(),
        "weather": {"sun": {"direction": SUN_DIR, "length": 1.0, "softness": 1.0, "shadows": 1.1}},
        "overlays": overlays(),
    }
    OUT.write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"écrit : {OUT}")


if __name__ == "__main__":
    build()
