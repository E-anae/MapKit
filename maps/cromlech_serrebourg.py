#!/usr/bin/env python3
"""Cromlech de Serrebourg (Wild Beyond the Witchlight, chapitre 4, Yon) : carte de combat.

D'après le scénario : au sommet d'un plateau jonché de rochers, sous un ciel d'orage, un cercle de huit
mégalithes de 6 m, chacun d'une roche différente (schiste, craie, silex, granit, ardoise, basalte,
obsidienne, marbre). Au centre, un petit plateau à damier et des pions de pierre (schiste et craie) près
des braises mourantes d'un feu de camp. Le plateau tombe en falaise au nord, dans les nuages ; un sentier
monte du sud. 1 case = 1,50 m, 70 px par case comme les autres cartes de combat de la campagne.

    python3 maps/cromlech_serrebourg.py   (depuis la racine du dépôt), puis python3 cli.py render maps/cromlech_serrebourg.json
"""
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "cromlech_serrebourg.json"
W, H = 36, 32
CX, CY, RADIUS = 18.0, 17.0, 7.6
WFW = "WFWMFRDX/"

ROCK_GROUND = WFW + "stone-base-texture-01-a"
GRASS = WFW + "grass-desaturated-01-a"
GRASS_LONG = WFW + "grass-long-01-a"
MOSS = WFW + "moss-desaturated-01-a"
GRAVEL = WFW + "gravel-02-a"
DIRT = WFW + "dirt-01-a"
DIRT_LIGHT = "H0qJGoEK/texture-dirt-15x15-light"
ABYSS = "H0qJGoEK/texture-cutaway-15x15-dark"
CLIFF = "H0qJGoEK/paths/stone-cliff-1-dark"

# (roche, objet, teinte) dans le sens des aiguilles d'une montre depuis le nord ; Argantle (schiste) et
# Jagu (craie) côte à côte, face au plateau de jeu
MENHIRS = [
    ("schiste", "sharp-stone-02-a", "#55636b"),
    ("craie", "rock-03-a", "#efeadb"),
    ("silex", "sharp-rock-01-a", "#8a6d50"),
    ("granit", "sharp-boulder-01-a", "#a39089"),
    ("ardoise", "sharp-stone-03-a", "#3d4859"),
    ("basalte", "sharp-rock-02-a", "#2c2d31"),
    ("obsidienne", "sharp-stone-01-a", "#1c1424"),
    ("marbre", "sharp-boulder-02-a", "#ece8f0"),
]
ROCK_TINTS = ["#7d7f78", "#6f736c", "#8a8a82", "#6a6e6a", "#7a766d"]
SCRUB_TINTS = ["#6e7a48", "#5f6e44", "#7d7a4a", "#596a42"]
HEATHER_TINTS = ["#8a5a8c", "#9c6a96", "#7a4f80"]

# bord nord du plateau (falaise) ; au-delà, le vide et les nuages
CLIFF_EDGE = [[-1, 3.2], [3, 2.6], [7, 3.6], [11, 3.0], [15, 4.0], [19, 3.4], [23, 2.4], [27, 3.0], [30, 4.4],
              [33, 5.6], [35, 7.6], [37, 8.4]]
# affleurements de roche nue aux bords du plateau, où s'entassent les gros rochers
OUTCROPS = [{"ellipse": [3, 28, 6, 4.5], "rotate": 20}, {"ellipse": [33.5, 27.5, 4.5, 5.5]}, {"ellipse": [1.5, 11, 3.5, 4.5]},
            {"ellipse": [34.5, 14, 3, 3.5]}, {"ellipse": [10, 31.5, 3.5, 2]}, {"ellipse": [28, 32, 4, 2]},
            {"ellipse": [5, 5, 3, 2]}]
TRAIL = [[22.5, 33], [22.8, 30.5], [21.8, 28], [21.4, 25.8], [20.3, 23.8]]


def menhir_spots():
    """Huit positions sur un cercle légèrement irrégulier (le cromlech n'est pas tracé au compas)."""
    rnd = random.Random(8)
    spots = []
    for k in range(8):
        angle = math.radians(-90 + k * 45 + rnd.uniform(-5, 5))
        r = RADIUS + rnd.uniform(-0.4, 0.4)
        spots.append((round(CX + r * math.cos(angle), 2), round(CY + r * math.sin(angle), 2)))
    return spots


def abyss_polygon():
    return CLIFF_EDGE + [[37, -1], [-1, -1]]


def plateau_shape():
    return {"rect": [-1, -1, W + 2, H + 2], "subtract": [{"polygon": abyss_polygon(), "smooth": True}]}


def circle_area(grow=0.0):
    return {"circle": [CX, CY, RADIUS + 1.4 + grow]}


def ground():
    """Sol : roche nue en fond, herbe rase tachée de roche, mousse et herbe haute par plaques, gravier
    au pied des affleurements, piste de danse usée dans l'anneau des pierres, sentier du sud."""
    return [
        {"texture": GRASS, "shape": plateau_shape(), "feather": 1.4, "roughness": 2.0, "seed": 4,
         "mottle": {"grain": 3.0, "cover": 0.62, "soft": 0.6}, "tint": "#8a9160", "tint_strength": 0.35},
        {"texture": GRASS_LONG, "shape": plateau_shape(), "seed": 9, "opacity": 0.85,
         "mottle": {"grain": 2.2, "cover": 0.35, "soft": 0.6}, "tint": "#6f7d4c", "tint_strength": 0.35},
        {"texture": MOSS, "shape": plateau_shape(), "seed": 13, "opacity": 0.7,
         "mottle": {"grain": 1.6, "cover": 0.22, "soft": 0.6}},
        {"texture": GRAVEL, "shape": {"union": [{"ellipse": [2, 30, 7, 5]}, {"ellipse": [34, 29, 7, 6]},
                                                  {"ellipse": [0, 8, 4, 6]}, {"ellipse": [35, 12, 4, 6]}]},
         "feather": 2.5, "roughness": 2.5, "seed": 21, "opacity": 0.8, "mottle": {"grain": 1.8, "cover": 0.55, "soft": 0.6}},
        {"texture": DIRT, "shape": {"line": TRAIL, "width": 1.9}, "feather": 0.45, "roughness": 0.3, "seed": 7,
         "tint": "#9a7a52", "tint_strength": 0.45, "edge": {"color": "#2a2116", "width": 0.35, "opacity": 0.35}},
        {"texture": DIRT_LIGHT, "shape": {"circle": [CX, CY, RADIUS + 0.9], "subtract": [{"circle": [CX, CY, RADIUS - 1.0]}]},
         "feather": 0.6, "roughness": 0.4, "seed": 5, "opacity": 0.9, "mottle": {"grain": 1.0, "cover": 0.8, "soft": 0.4}},
        {"texture": DIRT, "shape": {"ellipse": [CX, CY, 2.6, 2.1]}, "feather": 0.8, "roughness": 1.0, "seed": 6, "opacity": 0.8},
        {"texture": "H0qJGoEK/texture-stone-15x15-light", "shape": {"union": OUTCROPS}, "feather": 1.2, "roughness": 2.2,
         "grain": 1.5, "seed": 17, "tint": "#7c7a70", "tint_strength": 0.55},
        {"texture": MOSS, "shape": {"union": OUTCROPS}, "seed": 18, "opacity": 0.6, "mottle": {"grain": 0.8, "cover": 0.25, "soft": 0.5}},
        {"texture": ABYSS, "shape": {"polygon": abyss_polygon(), "smooth": True}, "feather": 0.2,
         "edge": {"color": "#05070c", "width": 1.2, "opacity": 0.6}},
        {"texture": WFW + "weather-overlay-heavy-cloud-01-a", "shape": {"polygon": abyss_polygon(), "smooth": True},
         "opacity": 0.9, "seed": 2},
    ]


def menhirs():
    """Menhirs de 6 m (4 cases) : leur ombre s'étire depuis la base, dans le sens du soleil de la météo."""
    objects = []
    rnd = random.Random(3)
    for (name, sprite, tint), (x, y) in zip(MENHIRS, menhir_spots()):
        objects.append({"object": WFW + sprite, "x": x, "y": y, "w": 2.7, "rot": rnd.randint(0, 359), "tint": tint,
                        "tint_strength": 0.85, "height": 4, "shadow": {"blur": 0.3, "opacity": 0.6}, "fixed": True})
        if name in ("schiste", "granit", "ardoise", "basalte"):
            objects.append({"object": WFW + "moss-cluster-0%d-a" % rnd.randint(1, 3), "x": x + rnd.uniform(-0.5, 0.5),
                            "y": y + 0.7, "w": 1.0, "rot": rnd.randint(-30, 30), "z": 1, "tint": "#7a8a4a", "tint_strength": 0.4})
    return objects


def campfire_and_game():
    """Braises mourantes au centre, deux pierres-sièges, plateau de Couronnes sur une dalle avec pions de
    schiste (sombres) et de craie (clairs)."""
    fx, fy = CX - 1.0, CY + 0.2
    bx, by = CX + 1.3, CY - 0.3
    items = [
        {"object": WFW + "campfire-embers-01-a", "x": fx, "y": fy, "w": 1.4, "shadow": False},
        {"object": WFW + "river-rock-large-01-a", "x": fx - 1.5, "y": fy + 0.9, "w": 0.9, "tint": "#6a6e6a", "tint_strength": 0.5},
        {"object": WFW + "flat-rock-round-01-a", "x": bx, "y": by, "w": 1.5, "tint": "#6d7276", "tint_strength": 0.6},
        {"object": "JNkYKHgd/chess-board", "x": bx, "y": by, "w": 0.95, "rot": 8, "z": 1, "tint": "#8c8f8e", "tint_strength": 0.55,
         "shadow": False},
        {"object": WFW + "river-rock-medium-01-a", "x": bx + 0.2, "y": by + 1.2, "w": 0.7, "tint": "#55636b", "tint_strength": 0.7},
        {"object": WFW + "river-rock-medium-02-a", "x": bx + 1.25, "y": by - 0.3, "w": 0.7, "tint": "#efeadb", "tint_strength": 0.7},
    ]
    rnd = random.Random(12)
    for k in range(10):
        dark = k % 2 == 0
        on_board = k < 7
        x = bx + rnd.uniform(-0.33, 0.33) if on_board else bx + rnd.uniform(0.55, 0.85)
        y = by + rnd.uniform(-0.33, 0.33) if on_board else by + rnd.uniform(-0.6, 0.6)
        items.append({"object": WFW + "river-rock-small-01-a", "x": round(x, 2), "y": round(y, 2), "w": 0.16, "z": 2,
                      "tint": "#2f3a42" if dark else "#f4f0e2", "tint_strength": 0.9, "fixed": True,
                      "shadow": {"offset": 0.03, "blur": 0.02, "opacity": 0.6}})
    return items


def outcrops():
    """Rochers posés autour du cercle et en amas sur les bords, sans gêner le sentier ni l'anneau."""
    keep_clear = [circle_area(0.6), {"line": TRAIL, "width": 3.0}, {"polygon": abyss_polygon(), "smooth": True, "grow": 0.3}]
    boulders = [WFW + n for n in ("boulder-01-a", "boulder-02-a", "boulder-large-01-a", "rock-large-01-a",
                                   "rock-small-01-a", "rock-small-02-a", "sharp-boulder-02-a", "sharp-rock-02-a")]
    return [
        {"in": {"union": OUTCROPS}, "objects": boulders, "density": 0.2, "min_dist": 1.5, "scale": [0.6, 1.3],
         "rot": "random", "seed": 30, "tint": ROCK_TINTS, "tint_strength": 0.45, "flip": True},
        {"in": plateau_shape(), "avoid": keep_clear + [{"union": OUTCROPS}], "objects": boulders, "density": 0.025, "min_dist": 2.6,
         "scale": [0.5, 1.0], "rot": "random", "seed": 31, "tint": ROCK_TINTS, "tint_strength": 0.45},
        {"in": plateau_shape(), "avoid": keep_clear, "objects": [WFW + "river-rock-large-0%d-a" % k for k in (1, 2, 3, 4)]
         + [WFW + "pebble-scatter-01-a", WFW + "pebble-scatter-02-a"],
         "density": 0.06, "min_dist": 1.2, "scale": [0.5, 0.9], "rot": "random", "seed": 32, "tint": ROCK_TINTS,
         "tint_strength": 0.45},
        {"along": TRAIL[:-1], "objects": [WFW + "pebble-scatter-01-a", WFW + "pebble-scatter-02-a", WFW + "pebble-01-a"],
         "spacing": 1.3, "jitter": 0.5, "scale": [0.7, 1.1], "rot": "random", "seed": 34, "z": -1},
        {"in": circle_area(0.2), "avoid": [{"circle": [CX, CY, 3.2]}], "objects": [WFW + "pebble-01-a", WFW + "pebble-02-a",
                                                                                   WFW + "pebble-03-a"],
         "count": 14, "min_dist": 1.5, "scale": [0.8, 1.2], "rot": "random", "seed": 33, "z": -1},
    ]


def vegetation():
    """Herbes rases du haut plateau : touffes, broussailles sèches, bruyère en fleurs, mousse."""
    keep_clear = [{"circle": [CX, CY, 2.8]}, {"line": TRAIL, "width": 1.6}, {"polygon": abyss_polygon(), "smooth": True, "grow": 0.4}]
    plants = WFW + "%s"
    return [
        {"in": plateau_shape(), "avoid": keep_clear, "objects": [plants % "dry-shrub-01-a", plants % "bush-flat-01-a",
                                                                 plants % "bush-03-a", plants % "tumbleweed-01-a"],
         "density": 0.03, "min_dist": 2.0, "scale": [0.6, 1.1], "rot": "random", "seed": 41, "tint": SCRUB_TINTS,
         "tint_strength": 0.45, "flip": True, "z": -1},
        {"in": plateau_shape(), "avoid": keep_clear, "objects": [plants % "bush-03-a", plants % "bush-flat-02-a",
                                                                 plants % "bush-berries-03-a"],
         "density": 0.025, "min_dist": 2.2, "scale": [0.4, 0.75], "rot": "random", "seed": 42, "tint": HEATHER_TINTS,
         "tint_strength": 0.6, "flip": True, "z": -1},
        {"in": plateau_shape(), "avoid": keep_clear, "objects": [plants % "grass-clump-small-01-a", plants % "wild-plant-small-01-a",
                                                                 plants % "clover-patch-01-a"],
         "density": 0.1, "min_dist": 0.9, "scale": [0.8, 1.4], "rot": "random", "seed": 43, "tint": SCRUB_TINTS,
         "tint_strength": 0.4, "z": -2},
    ]


def weather():
    """Orage : lumière basse et grise venue du nord-ouest (ombres longues et floues), nuages qui passent, pluie
    oblique, herbe mouillée et flaques, brume qui monte du vide au nord."""
    abyss = {"polygon": abyss_polygon(), "smooth": True, "grow": 1.2}
    return {
        "sun": {"direction": 55, "length": 0.8, "softness": 1.4, "shadows": 1.0},
        "clouds": {"cover": 0.45, "grain": 11, "opacity": 0.32, "seed": 3},
        "rain": {"density": 1.6, "angle": 108, "length": 0.7, "opacity": 0.3, "splashes": 0.2, "wet": 0.06, "seed": 4,
                 "puddles": {"in": plateau_shape(), "avoid": [{"union": OUTCROPS}, circle_area(-6.5)], "cover": 0.03,
                             "grain": 2.6, "soft": 0.3, "seed": 5}},
        "fog": [{"in": abyss, "feather": 1.2, "opacity": 0.4, "color": "#8d97a6", "seed": 6},
                {"opacity": 0.08, "grain": 9, "cover": 0.5, "seed": 7}],
    }


def lighting():
    return {"ambient": "#b4bdcb", "ambient_intensity": 0.95,
            "sources": [{"x": CX - 1.0, "y": CY + 0.2, "radius": 4.0, "color": "#ff8a3c", "intensity": 0.45,
                         "falloff": 0.05, "shadows": False}]}


def build():
    spec = {
        "title": "Cromlech de Serrebourg", "size": [W, H], "ppc": 70,
        "background": ROCK_GROUND,
        "terrain": ground(),
        "paths": [{"texture": CLIFF, "points": CLIFF_EDGE, "smooth": True, "width": 1.6, "z": -2}],
        "objects": menhirs() + campfire_and_game(),
        "scatter": outcrops() + vegetation(),
        "lighting": lighting(),
        "weather": weather(),
    }
    OUT.write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"écrit : {OUT}")


if __name__ == "__main__":
    build()
