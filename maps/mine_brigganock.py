#!/usr/bin/env python3
"""Mine de Brigganock, gouffre du Souhait-Fendu (Wild Beyond the Witchlight, chapitre 4, Yon) : carte de combat.

D'après le croquis : une galerie de mine traverse la carte d'ouest en est ; au milieu, le gouffre du
Souhait-Fendu (60 m de fond, où luisent les pierres de souhait malignes) est franchi par un long pont de
bois à garde-corps. Corniches rocheuses de part et d'autre, outils et étais des brigganocks. 1 case = 1,50 m,
70 px par case comme les autres cartes de combat de la campagne.

    python3 maps/mine_brigganock.py   (depuis la racine du dépôt), puis python3 cli.py render maps/mine_brigganock.json
"""
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "mine_brigganock.json"
W, H = 36, 18
WFW = "WFWMFRDX/"
NWC = "H0qJGoEK/"
BRIDGE_Y = 9.0
BRIDGE_X = (7.6, 28.4)

ROCK = NWC + "texture-stone-15x15-dark"
CAVE = NWC + "caves/dark-cave-wall-1"
ABYSS = NWC + "texture-cutaway-15x15-dark"
CLIFF = NWC + "paths/stone-cliff-1-dark"
GRAVEL = WFW + "gravel-02-a"
DIRT = WFW + "dirt-01-a"
WISH = ["#8a5cff", "#a46bff", "#6f4dff", "#b47cff"]

# galerie : bords nord et sud irréguliers, plus larges au-dessus du gouffre
GALLERY = [[-2, 2.4], [3, 1.8], [8, 2.6], [12, 1.2], [18, 1.0], [24, 1.3], [28, 2.2], [33, 1.6], [38, 2.2],
           [38, 15.8], [33, 16.5], [28, 15.6], [24, 16.9], [18, 16.6], [12, 16.8], [8, 15.4], [3, 16.2], [-2, 15.6]]
CHASM = [[8.4, 1.0], [12, 0.4], [18, 0.6], [24, 0.3], [27.6, 1.2], [28.4, 4.5], [27.2, 7.2], [28.0, 11.0],
         [27.3, 14.2], [28.3, 17.5], [22, 17.8], [16, 17.6], [9.0, 17.6], [7.7, 14.0], [8.6, 11.2], [7.4, 6.8], [8.3, 4.0]]


def ledges():
    """Les deux corniches praticables : la galerie moins le gouffre."""
    return {"polygon": GALLERY, "smooth": True, "subtract": [{"polygon": CHASM, "smooth": True}]}


def ground():
    return [
        {"texture": GRAVEL, "shape": ledges(), "seed": 3, "opacity": 0.6, "tint": "#6e6a78", "tint_strength": 0.4,
         "mottle": {"grain": 1.8, "cover": 0.45, "soft": 0.6}},
        {"texture": DIRT, "shape": {"union": [{"line": [[-1, BRIDGE_Y], [8, BRIDGE_Y]], "width": 3.0},
                                              {"line": [[28, BRIDGE_Y], [37, BRIDGE_Y]], "width": 3.0}]},
         "feather": 0.8, "roughness": 0.6, "seed": 5, "opacity": 0.7, "tint": "#5b4e48", "tint_strength": 0.5},
    ]


def rooms():
    return [
        {"id": "galerie", "shape": {"polygon": GALLERY, "smooth": True}, "cave": CAVE, "tint": "#5a5650", "tint_strength": 0.7,
         "depth": 0.9},
        {"id": "gouffre", "shape": {"polygon": CHASM, "smooth": True}, "floor": ABYSS, "tint": "#050508", "tint_strength": 0.85,
         "depth": 2.5, "depth_opacity": 0.9},
    ]


def paths():
    """Bord du gouffre en falaise, puis le pont : tablier, deux cordes de garde-corps, et le treillis en zigzag."""
    west = [[8.3, 0.0], [8.3, 4.0], [7.4, 6.8], [8.6, 11.2], [7.7, 14.0], [9.0, 18.0]]
    east = [[27.6, 0.0], [28.4, 4.5], [27.2, 7.2], [28.0, 11.0], [27.3, 14.2], [28.3, 18.0]]
    x0, x1 = BRIDGE_X
    items = [{"texture": CLIFF, "points": west, "smooth": True, "width": 1.4},
             {"texture": CLIFF, "points": east, "smooth": True, "width": 1.4},
             {"texture": WFW + "paths/deck-straight-large-01-a-ashen", "points": [[x0, BRIDGE_Y], [x1, BRIDGE_Y]], "width": 2.2}]
    beam = WFW + "paths/deck-straight-narrow-01-a-ashen"
    for side in (-1, 1):
        items.append({"texture": beam, "points": [[x0 + 0.3, BRIDGE_Y + side * 1.6], [x1 - 0.3, BRIDGE_Y + side * 1.6]], "width": 0.2})
        zig = [[round(x0 + 0.5 + k * (x1 - x0 - 1.0) / 24, 2), BRIDGE_Y + side * (1.6 if k % 2 else 1.1)] for k in range(25)]
        items.append({"texture": beam, "points": zig, "smooth": False, "width": 0.14})
    return items


def bridge_posts():
    x0, x1 = BRIDGE_X
    posts = []
    for x in (x0 + 0.3, x1 - 0.3):
        for side in (-1.55, 1.55):
            posts.append({"object": WFW + "wooden-pillar-01-a-ashen", "x": x, "y": BRIDGE_Y + side, "w": 0.45, "fixed": True})
    return posts


def mining_props():
    """Ce que les brigganocks ont laissé : lanternes au départ du pont, pioches, planches, cordes, os."""
    return [
        {"object": WFW + "lantern-01-a", "x": 6.6, "y": 7.0, "w": 0.6, "z": 1},
        {"object": WFW + "lantern-02-a", "x": 29.4, "y": 11.0, "w": 0.6, "z": 1},
        {"object": WFW + "pickaxe-01-a-ashen", "x": 3.2, "y": 12.6, "w": 0.6, "rot": 35, "z": 1},
        {"object": WFW + "pickaxe-01-a-ashen", "x": 33.1, "y": 5.2, "w": 0.6, "rot": -70, "z": 1},
        {"object": WFW + "rope-coil-01-a", "x": 5.4, "y": 11.8, "w": 0.8, "z": 1},
        {"object": WFW + "wood-boards-debris-pile-01-a", "x": 2.6, "y": 5.0, "w": 1.8, "rot": 20},
        {"object": WFW + "wood-boards-debris-pile-02-a", "x": 31.8, "y": 13.0, "w": 1.8, "rot": -15},
        {"object": WFW + "bone-human-skull-01-a", "x": 1.6, "y": 8.4, "w": 0.4, "rot": 40, "z": 1},
        {"object": WFW + "bone-human-leg-01-a", "x": 33.6, "y": 9.6, "w": 0.2, "rot": 70, "z": 1, "fixed": True},
        {"object": WFW + "skull-human-01-a", "x": 34.4, "y": 11.2, "w": 0.4, "rot": -20, "z": 1},
        {"object": WFW + "bone-pile-01-a", "x": 13.0, "y": 9.2, "w": 0.9, "z": 1, "rot": 30},
        {"object": WFW + "bone-human-arm-01-a", "x": 21.2, "y": 8.4, "w": 0.18, "z": 1, "rot": 80, "fixed": True},
    ]


def wishing_stones():
    """Pierres de souhait : grappes de cristal violet aux bords du gouffre et sur les corniches, éclats perdus dans le noir."""
    rnd = random.Random(11)
    spots = [(8.9, 2.4), (11.5, 1.6), (17.0, 1.4), (23.0, 1.5), (26.8, 2.6), (9.6, 15.8), (14.5, 16.5), (20.3, 16.2),
             (26.5, 15.4)]
    objs = []
    for k, (x, y) in enumerate(spots):
        sprite = WFW + ("crystal-cluster-0%d-a" % (1 + k % 4))
        objs.append({"object": sprite, "x": x, "y": y, "w": rnd.uniform(0.7, 1.3), "rot": rnd.randint(0, 359),
                     "tint": rnd.choice(WISH), "tint_strength": 0.85})
    return objs


def scatter():
    shards = [WFW + "tiny-crystal-0%d-a" % k for k in range(1, 6)]
    pebbles = [WFW + "river-rock-large-0%d-a" % k for k in range(1, 5)] + [WFW + "river-rock-medium-01-a", WFW + "river-rock-medium-02-a"]
    keep_clear = [{"line": [[-2, BRIDGE_Y], [38, BRIDGE_Y]], "width": 3.2}, {"polygon": CHASM, "smooth": True, "grow": 0.4}]
    return [
        {"in": ledges(), "avoid": keep_clear, "objects": pebbles, "density": 0.22, "min_dist": 1.1, "scale": [0.9, 2.0],
         "rot": "random", "seed": 21, "tint": ["#5e5a54", "#545049", "#66625b"], "tint_strength": 0.65},
        {"in": ledges(), "avoid": [{"polygon": CHASM, "smooth": True, "grow": 0.3}],
         "objects": [WFW + "pebble-scatter-01-a", WFW + "pebble-scatter-02-a", WFW + "stone-block-pieces-tiny-01-a"],
         "density": 0.12, "min_dist": 1.0, "scale": [0.6, 1.0], "rot": "random", "seed": 22, "z": -1,
         "tint": "#6e6a64", "tint_strength": 0.4},
        {"in": {"polygon": CHASM, "smooth": True, "grow": -1.5}, "avoid": [{"line": [[0, BRIDGE_Y], [36, BRIDGE_Y]], "width": 3.4}],
         "objects": shards, "count": 26, "min_dist": 1.6, "scale": [1.2, 2.2], "rot": "random", "seed": 24,
         "tint": WISH, "tint_strength": 0.9, "z": -1, "shadow": False},
    ]


def glow_spots():
    """Lueurs des pierres de souhait au fond du gouffre : (x, y, rayon)."""
    rnd = random.Random(5)
    return [(round(rnd.uniform(9.5, 26.5), 1), round(rnd.choice([rnd.uniform(1.5, 7.0), rnd.uniform(11.0, 16.5)]), 1),
             round(rnd.uniform(0.5, 1.1), 1)) for _ in range(30)]


def glows():
    """Halo violet posé sous la lumière : le fond du gouffre est noir, une source seule n'y éclairerait rien."""
    return [{"object": WFW + "round-light-overlay-01-a", "x": x, "y": y, "w": r * 1.5, "tint": "#8a4cf0", "tint_strength": 0.85,
             "shadow": False, "z": -1, "fixed": True} for x, y, r in glow_spots()]


def lighting():
    """Galerie éclairée d'une lumière neutre, gouffre noir où flottent les lueurs violettes des pierres de souhait."""
    sources = [{"x": 6.6, "y": 7.0, "radius": 3.0, "color": "#ffb05a", "intensity": 0.3, "shadows": True},
               {"x": 29.4, "y": 11.0, "radius": 3.0, "color": "#ffb05a", "intensity": 0.3, "shadows": True}]
    for x, y in [(8.9, 2.4), (17.0, 1.4), (26.8, 2.6), (9.6, 15.8), (20.3, 16.2), (26.5, 15.4)]:
        sources.append({"x": x, "y": y, "radius": 1.8, "color": "#b07aff", "intensity": 0.8, "shadows": False})
    for x, y, r in glow_spots():
        sources.append({"x": x, "y": y, "radius": r * 1.3, "color": "#9a5cff", "intensity": 0.45, "falloff": 0.1, "shadows": False})
    chasm = {"polygon": CHASM, "smooth": True, "grow": -0.3,
             "subtract": [{"line": [[0, BRIDGE_Y], [W, BRIDGE_Y]], "width": 4.2}]}
    return {"ambient": "#cdc9d4", "ambient_intensity": 0.85, "sources": sources,
            "zones": [{"shape": chasm, "ambient": "#000000", "ambient_intensity": 0.0, "feather": 1.2}]}


def weather():
    return {"fog": [{"in": {"polygon": CHASM, "smooth": True, "grow": -0.6}, "avoid": [{"line": [[0, BRIDGE_Y], [W, BRIDGE_Y]], "width": 4.2}],
                     "feather": 1.5, "opacity": 0.25, "color": "#2a1f45", "grain": 4, "cover": 0.6, "seed": 6}]}


def build():
    spec = {
        "title": "Mine de Brigganock", "size": [W, H], "ppc": 70,
        "background": ROCK,
        "terrain": ground(),
        "rooms": rooms(),
        "paths": paths(),
        "objects": bridge_posts() + mining_props() + wishing_stones() + glows(),
        "scatter": scatter(),
        "props": {"scale": 1.2, "upto": 2.0, "min": 0.4},
        "lighting": lighting(),
        "weather": weather(),
    }
    OUT.write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"écrit : {OUT}")


if __name__ == "__main__":
    build()
