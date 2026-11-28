#!/usr/bin/env python3
"""Loomlurch : la nature commune au rez-de-chaussée et à l'étage, écrite dans les deux fichiers de carte.

Le repaire est un arbre tombé couché du sud-ouest (souche et racines au bord du lit de rivière) au
nord-est (cime cassée hors de la carte), d'après la carte du livre. Ce script possède les couches de
nature (sol, eau, berges, bois de l'arbre, forêt, ambiance de lumière) ; les pièces, murs, portes,
mobilier et lumières des pièces restent écrits dans les fichiers JSON et ne sont pas touchés.

    python3 maps/loomlurch_nature.py      (depuis la racine de mapkit), puis cli.py render maps/loomlurch_rdc.json
"""
import json
import sys
from pathlib import Path

from shapely.geometry import Point, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from loomlurch_outdoor import TRAILS, decor  # noqa: E402
from loomlurch_relief import elevation  # noqa: E402
from loomlurch_tree import BRIDGES, PARTS, cleared, pieces  # noqa: E402

FILES = {"rdc": HERE / "loomlurch_rdc.json", "etage": HERE / "loomlurch_etage.json"}
GRASS = "H0qJGoEK/texture-grass-b-15x15-light"
WATER = "H0qJGoEK/texture-water-8x8-light"
DIRT_DARK = "H0qJGoEK/texture-dirt-15x15-dark"
DIRT_LIGHT = "H0qJGoEK/texture-dirt-15x15-light"
# arbres peints (cimes irrégulières), teintés d'automne ou laissés verts ; les grands dominent, les petits poussent dessous
TREE_PACK = "WFWMFRDX/"
BIG_TREES = [TREE_PACK + n for n in ("elm-tree-large-01-a", "elm-tree-large-02-a", "oak-tree-large-01-a", "oak-tree-large-02-a",
                                     "maple-tree-large-01-a", "maple-tree-large-02-a", "birch-tree-large-01-a",
                                     "sessile-oak-tree-large-01-a", "black-alder-tree-large-01-a", "cherry-tree-large-01-a")]
MID_TREES = [TREE_PACK + n for n in ("elm-tree-4x4-01-a", "oak-tree-4x4-01-a", "maple-tree-4x4-01-a", "birch-tree-4x4-01-a")]
SMALL_TREES = [TREE_PACK + n for n in ("elm-tree-small-01-a", "oak-tree-small-01-a", "maple-tree-small-01-a", "birch-tree-small-01-a",
                                       "sessile-oak-tree-small-01-a", "black-alder-tree-small-01-a", "cherry-tree-small-01-a")]
# verts de forêt dense, quelques cimes plus claires ou roussies pour rompre la masse
FOLIAGE = ["#4f7e3a", "#5a8a40", "#3f6e36", "#6a9a44", "#3a6438", "#58803c", "#7a9a42", "#8a8a3a"]
FOREST_GAP = 2.2  # bande d'herbe libre autour du bois de l'arbre, comme une allée
CANOPY_SHADOW = {"offset": 0.5, "blur": 0.35, "opacity": 0.65}
SMALL_SHADOW = {"offset": 0.3, "blur": 0.3, "opacity": 0.42}
UNDERGROWTH = ["Hk3gdwPN/forestfloor-bush-2-green-1", "Hk3gdwPN/forestfloor-bush-4-green-2", "Hk3gdwPN/forestfloor-bush-5-green-1",
               "Hk3gdwPN/forestfloor-bush-8-green-1", "Hk3gdwPN/forestfloor-bush-1-red", "Hk3gdwPN/forestfloor-bush-9-yellow",
               "Hk3gdwPN/forestfloor-fern-3-green-1", "Hk3gdwPN/forestfloor-fern-4-green-1"]
FLOWERS = ["Hk3gdwPN/forestfloor-flowers-1", "Hk3gdwPN/forestfloor-flowers-3", "Hk3gdwPN/forestfloor-flowers-5",
           "Hk3gdwPN/forestfloor-flower-5-green-3", "Hk3gdwPN/forestfloor-foliage-10-green-1", "Hk3gdwPN/forestfloor-foliage-12-green-1"]

RIVERBED = [[-1, 65.2], [6, 66.2], [12, 68.6], [20, 70.2], [28, 69.0], [36, 67.0], [46, 66.0], [56, 66.6], [65, 65.6], [65, 81], [-1, 81]]
RIVER = [[13, -1], [18, 1.6], [24, 3.0], [30, 3.6], [35, 3.4], [39.5, 4.6], [43.5, 3.6], [46.5, 1.2], [48, -1]]
POND = [[51.5, 9.8], [53.5, 7.4], [56.5, 6.0], [60.5, 5.6], [65, 5.2], [65, 19.5], [61.5, 18.6], [58.5, 16.4], [55.5, 14.2], [53, 12.4]]
GARDEN = [[8, 38], [14, 33], [20, 28], [24, 22], [27, 17.5], [32, 17], [33, 22], [32.5, 30], [29, 34.2], [23, 34.6], [21.2, 44],
          [19.2, 50], [16.2, 55.5], [11, 59], [5.5, 59.5], [1.5, 56], [1.2, 45], [4, 40]]
MARKET = [[29, 47], [36, 45.5], [44, 47.5], [46.5, 54], [44, 62.5], [37, 66], [29.5, 65], [27, 60.5]]
STREAM = [[-1, 72.6], [6, 73.4], [12, 75.4], [19, 76.6], [26, 75.4], [33, 74.0], [41, 73.8], [49, 74.6], [57, 73.2], [65, 73.8]]
TRAIL = [[29.5, 69.0], [30.5, 66.5], [32.5, 63.5], [35.5, 60.5]]
GROVES = {
    "west": [[-1, 9], [6, 8], [12, 10], [16, 14], [17, 20], [13, 25], [10, 31], [7, 36], [3, 40], [-1, 41]],
    "northwest": [[-1, -1], [12, -1], [17, 3], [24, 5.2], [29, 6.6], [30, 11], [26, 15.5], [21, 17], [16, 13], [11, 8], [4, 6.5], [-1, 7.5]],
    "east": [[49, 41], [56, 42.5], [65, 42], [65, 64], [56, 64.6], [48, 62.5], [47.5, 55], [48, 47]],
    "northeast": [[56, 19], [65, 20], [65, 33], [59, 33.5], [53.5, 30.5], [52.5, 22]],
    "southwest": [[-1, 58.5], [3, 59.5], [7, 61.5], [8, 64], [5, 65.6], [-1, 64.8]],
    "north": [[36.5, 5.5], [42, 6], [46, 4], [48.5, 2], [47.5, 7.5], [44.5, 11], [41, 13], [38, 11]],
}
RIVER_ROCKS = [f"6jqRoRFL/river-rocks-{i}" for i in range(1, 6)]
STONES = ["Hk3gdwPN/forestfloor-stone-1", "Hk3gdwPN/forestfloor-stone-2", "Hk3gdwPN/forestfloor-stone-3",
          "GRO1O8KM/rocks-2-base", "GRO1O8KM/rocks-8-base", "GRO1O8KM/rocks-10-base"]
BEDS = [{"polygon": [[20.82, 35.33], [18.82, 44.33], [20.38, 44.67], [22.38, 35.67]]},
        {"polygon": [[18.66, 44.18], [15.66, 51.18], [17.14, 51.82], [20.14, 44.82]]},
        {"polygon": [[15.89, 46.13], [12.49, 52.63], [13.91, 53.37], [17.31, 46.87]]},
        {"polygon": [[12.88, 41.66], [10.08, 47.66], [11.52, 48.34], [14.32, 42.34]]}]
PENS = [[2.4, 43.5, 6.1, 7.1], [3.3, 51.2, 6.2, 6.5]]
FENCE = "w6YfnEeY/walls/castle-walls-fence-wood-b-wall"
PUMPKINS = [[25.5, 18.5], [31.5, 17.5], [32.6, 24], [30.4, 28.6], [26.6, 27.6]]
FIELD = {"circle": [59.4, 25.6, 3.8]}
# épouvantails en ligne et tas de compost (posés à la main dans le JSON) : la forêt les laisse visibles
SET_PIECES = [{"line": [[19.4, 31.8], [27.0, 29.4]], "width": 7.0}, {"circle": [25.6, 27.2, 4.0]}]  # avec la portée des cimes
# le bois de l'arbre, sans racine qui traverse un enclos
TREE = cleared(PARTS, unary_union([box(x, y, x + w, y + h) for x, y, w, h in PENS]))


# crépuscule bleu-vert dehors ; les pièces gardent une lueur chaude, lanternes et feux font le reste
DUSK = {"ambient": "#7a90b0", "ambient_intensity": 0.62}
INDOORS = {"ambient": "#b8b0a8", "ambient_intensity": 0.5, "feather": 0.6}
# nuit claire (choix de l'utilisateur, 2026-11-28 : « Clear night ») : lune froide qui couche les ombres vers le
# sud-est, nuages qui passent ; les pièces fermées restent hors de la météo
CLEAR_NIGHT = {"sun": {"direction": 60, "length": 0.7, "softness": 1.3, "shadows": 0.85, "color": "#b9c8f0", "intensity": 0.12},
               "clouds": {"cover": 0.35, "grain": 14, "opacity": 0.3, "color": "#1c2436", "seed": 4}}


def poly(points, smooth=True):
    return {"polygon": points, "smooth": smooth}


def wood_outline():
    """Contour approché du bois (tronc, branches, racines, ponts) : la forêt ne pousse pas dessus."""
    return unary_union([geom for part in TREE + BRIDGES for geom, _ in pieces(part)]).buffer(0.6).simplify(0.25)


def as_shape(geom):
    parts = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    return {"union": [{"polygon": [[round(x, 2), round(y, 2)] for x, y in p.exterior.coords][:-1]} for p in parts if p.area > 0.5]}


def ground():
    """Sol : herbe peinte, sous-bois plus sombre sous les bosquets, jardin, clairière du marché, lit de rivière, eau."""
    layers = [
        {"texture": "Hk3gdwPN/forestfloor-texture-close-hatches-green-grass", "shape": "full", "opacity": 0.22, "seed": 2},
        # prairie tachetée : herbe plus claire par endroits, herbe drue et sombre dans les creux
        {"texture": "Hk3gdwPN/forestfloor-texture-close-hatches-green-grass", "shape": "full", "opacity": 0.45, "tint": "#7a9a48",
         "tint_strength": 0.3, "seed": 3, "mottle": {"grain": 9, "cover": 0.3, "soft": 0.5}},
        {"texture": "Hk3gdwPN/forestfloor-texture-mossy-floor-green-1", "shape": "full", "opacity": 0.6, "tint": "#4c7a30",
         "tint_strength": 0.3, "seed": 4, "scale": 1.6, "mottle": {"grain": 6, "cover": 0.42, "soft": 0.6}},
    ]
    for name, pts in GROVES.items():
        layers.append({"texture": "Hk3gdwPN/forestfloor-texture-mossy-floor-green-1", "shape": poly(pts), "feather": 1.6,
                       "roughness": 1.2, "opacity": 0.55, "tint": "#3f5a2a", "tint_strength": 0.35, "seed": len(name)})
    layers += [
        {"texture": "Hk3gdwPN/forestfloor-texture-wide-hatches-dry-grass", "shape": poly(GARDEN), "feather": 1.0, "roughness": 1.0,
         "opacity": 0.5, "seed": 5},
        {"texture": DIRT_LIGHT, "shape": {"union": BEDS, "grow": 0.35}, "feather": 0.1, "roughness": 0.15, "tint": "#6b4a30",
         "tint_strength": 0.45, "seed": 15, "edge": {"color": "#2a1a0e", "width": 0.3, "opacity": 0.5}},
        {"texture": DIRT_LIGHT, "shape": poly(PUMPKINS), "feather": 0.5, "roughness": 0.5, "opacity": 0.75, "tint": "#6b4a30",
         "tint_strength": 0.4, "seed": 16},
        {"texture": DIRT_DARK, "shape": {"union": [{"rect": r} for r in PENS]}, "feather": 0.3, "roughness": 0.3, "tint": "#4a3420",
         "tint_strength": 0.4, "opacity": 0.85, "seed": 17},
        {"texture": DIRT_LIGHT, "shape": poly(MARKET), "feather": 1.4, "roughness": 1.2, "opacity": 0.7, "seed": 6},
        {"texture": DIRT_LIGHT, "shape": {"line": TRAIL, "width": 2.2}, "feather": 0.7, "roughness": 0.6, "opacity": 0.75, "seed": 7},
        {"texture": "GRO1O8KM/materials/floor-texture-soil", "shape": FIELD, "feather": 0.9, "roughness": 0.8, "seed": 8},
        {"texture": DIRT_LIGHT, "shape": poly(RIVERBED, False), "roughness": 1.3, "feather": 0.7, "grain": 2.5, "seed": 9,
         "tint": "#8a7a5c", "tint_strength": 0.3},
        {"texture": "5pQfK3RV/materials/texture-dirt-and-stone", "shape": poly(RIVERBED, False), "roughness": 1.3, "feather": 0.7,
         "grain": 2.5, "opacity": 0.6, "seed": 10, "mottle": {"grain": 4, "cover": 0.55, "soft": 0.5}},
        {"texture": "Hk3gdwPN/forestfloor-texture-mossy-floor-green-1", "shape": poly(RIVERBED, False), "opacity": 0.45, "seed": 18,
         "tint": "#5a7a34", "tint_strength": 0.3, "mottle": {"grain": 3, "cover": 0.4, "soft": 0.5}},
        {"texture": DIRT_DARK, "shape": {"line": STREAM, "width": 3.6}, "feather": 1.0, "roughness": 0.8, "opacity": 0.65, "seed": 14},
        {"texture": WATER, "shape": {"line": STREAM, "width": 1.5}, "feather": 0.15, "roughness": 0.3, "seed": 11,
         "edge": {"color": "#1d3a4a", "width": 0.35, "opacity": 0.45}},
        {"texture": WATER, "shape": {"line": RIVER, "width": 3.4}, "feather": 0.15, "roughness": 0.35, "seed": 12,
         "edge": {"color": "#1d3a4a", "width": 0.8, "opacity": 0.5}},
        {"texture": WATER, "shape": poly(POND), "feather": 0.15, "roughness": 0.35, "seed": 13,
         "edge": {"color": "#1d3a4a", "width": 1.2, "opacity": 0.55}},
    ]
    return layers


def banks():
    """Berges : corniche herbeuse au-dessus du lit de rivière, galets au bord de l'eau (posées sous le bois)."""
    top = [p for p in RIVERBED if p[1] < 70.5]
    river_left = [[x, y + 1.7] for x, y in RIVER]
    river_right = [[x, y - 1.7] for x, y in RIVER]
    return [
        {"texture": "H0qJGoEK/paths/grassy-ledge-dark", "points": top, "width": 1.3, "smooth": True, "z": -2, "nature": True},
        {"texture": "H0qJGoEK/paths/stone-ledge-2-light", "points": river_left, "width": 0.8, "smooth": True, "z": -2, "nature": True},
        {"texture": "H0qJGoEK/paths/stone-ledge-2-light", "points": river_right, "width": 0.8, "smooth": True, "z": -2, "nature": True},
        {"texture": "H0qJGoEK/paths/stone-ledge-2-light", "points": POND[:5] + [[65, 5.2]], "width": 0.8, "smooth": True, "z": -2, "nature": True},
        {"texture": "H0qJGoEK/paths/stone-ledge-2-light", "points": [[65, 19.5]] + POND[6:] + [POND[0]], "width": 0.8, "smooth": True,
         "z": -2, "nature": True},
    ]


def bark():
    style = {"color": "#8a5d38", "dark": "#24150b", "light": "#c49a6a", "grain": 0.42, "outline": 0.07, "seed": 7,
             "moss": {"color": "#56662c", "amount": 0.25}}
    return [{**style, "parts": TREE + BRIDGES}]


def vegetation(wood):
    """Forêt dense hors des clairières, sous-bois, fleurs, roches du lit de rivière."""
    water = [poly(RIVERBED, False), {"line": RIVER, "width": 4.5}, poly(POND), FIELD]
    clear = [wood, poly(GARDEN), poly(MARKET), {"line": TRAIL, "width": 2.4}] + water
    pens = {"rect": [1.8, 43, 8.4, 15.4]}
    groves = {"union": [poly(p) for p in GROVES.values()], "grow": 2.0}
    land = poly([[0, 0], [64, 0], [64, 66], [0, 66]], False)
    tree = {"rot": "random", "flip": True, "tint": FOLIAGE, "tint_strength": 0.4, "z": 3, "nature": True}
    out = []
    # la forêt couvre tout ce qui n'est pas dégagé : sous-étage d'abord, les grandes cimes le recouvrent en partie
    # le jardin reste dégagé en son cœur, la forêt mord sur ses bords
    forest = [c for c in clear if c != poly(GARDEN)] + [{"union": [poly(GARDEN)], "grow": -2.5}, {"union": BEDS, "grow": 1.2}, {"union": [wood], "grow": FOREST_GAP}, {"line": RIVER, "width": 6}, pens, poly(PUMPKINS, False)]
    forest += [{"line": t, "width": 2.6} for t in TRAILS]
    forest += SET_PIECES
    out.append({**tree, "in": land, "objects": SMALL_TREES + MID_TREES, "density": 0.05, "min_dist": 2.4, "scale": [0.8, 1.15],
                "seed": 40, "avoid": forest, "shadow": SMALL_SHADOW})
    out.append({**tree, "in": land, "objects": BIG_TREES, "density": 0.03, "min_dist": 4.0, "scale": [0.6, 0.9], "seed": 50,
                "avoid": forest, "shadow": CANOPY_SHADOW})
    far_bank = poly([[-1, 78.2], [20, 79.0], [40, 78.0], [65, 77.6], [65, 83], [-1, 83]], False)  # lisière au-delà du ruisseau
    out.append({**tree, "in": far_bank, "objects": BIG_TREES + MID_TREES, "density": 0.06, "min_dist": 3.4, "scale": [0.6, 0.9],
                "seed": 52, "avoid": [{"union": [wood], "grow": 1.0}], "shadow": CANOPY_SHADOW})
    out += [
        {"in": groves, "objects": UNDERGROWTH, "density": 0.03, "min_dist": 1.4, "scale": [0.8, 1.3], "seed": 61,
         "avoid": clear + [pens], "z": -1, "nature": True},
        {"in": poly([[0, 0], [64, 0], [64, 66], [0, 66]], False), "objects": UNDERGROWTH, "density": 0.016, "min_dist": 2.0,
         "scale": [0.7, 1.1], "seed": 66, "avoid": clear + [pens], "z": -1, "nature": True},
        {"in": poly([[0, 0], [64, 0], [64, 66], [0, 66]], False), "objects": FLOWERS, "density": 0.022, "min_dist": 1.3,
         "scale": [0.7, 1.0], "seed": 62, "avoid": clear + [pens], "z": -1, "nature": True},
        {"in": groves, "objects": STONES, "density": 0.004, "min_dist": 4, "scale": [0.8, 1.2], "seed": 67, "avoid": clear,
         "nature": True},
        {"in": poly(RIVERBED, False), "objects": RIVER_ROCKS, "count": 8, "min_dist": 5, "scale": [0.6, 0.9], "seed": 63,
         "avoid": [wood, {"line": STREAM, "width": 1.6}], "nature": True},
        {"in": poly(RIVERBED, False), "objects": STONES, "count": 18, "min_dist": 2.5, "scale": [0.9, 1.5], "seed": 64,
         "avoid": [wood, {"line": STREAM, "width": 1.6}], "nature": True},
        {"in": {"line": STREAM, "width": 1.4}, "objects": ["6jqRoRFL/river-river-rock-1", "6jqRoRFL/river-river-rock-2",
         "6jqRoRFL/river-river-rock-3"], "count": 7, "min_dist": 6, "scale": [0.5, 0.7], "rot": 0, "seed": 68, "avoid": [wood],
         "nature": True},
        {"in": poly(RIVERBED, False), "objects": UNDERGROWTH[:4], "count": 12, "min_dist": 2.5, "scale": [0.6, 0.9], "seed": 65,
         "avoid": [wood, {"line": STREAM, "width": 1.8}], "z": -1, "nature": True},
    ]
    return out


OLD_TERRAIN_KEEP = "RalZbcAy/wooden-floor"
OLD_PATHS = ("nmDBW79R/paths/root-wall-path", "upLVvmXZ/paths/water-ripple")
OLD_OBJECTS = ("nmDBW79R/tree-root-",)


def strip(spec):
    """Retire la nature d'avant (et celle d'un passage précédent du script) ; les balcons en bois deviennent des pièces."""
    balconies = [t for t in spec.get("terrain", []) if t["texture"] == OLD_TERRAIN_KEEP]
    rooms = spec.get("rooms", [])
    for rank, terrain in enumerate(balconies):
        rooms.append({"id": f"balcony_{len(rooms)}", "shape": terrain["shape"], "floor": OLD_TERRAIN_KEEP, "tint": terrain.get("tint"),
                      "tint_strength": terrain.get("tint_strength", 0.15), "depth": 0.3, "z": 1})
    spec["rooms"] = rooms
    spec["paths"] = [p for p in spec.get("paths", []) if not p.get("nature") and not p["texture"].startswith(OLD_PATHS)]
    spec["objects"] = [o for o in spec.get("objects", []) if not o.get("nature") and not o["object"].startswith(OLD_OBJECTS)]
    spec["scatter"] = [s for s in spec.get("scatter", []) if not s.get("nature") and keep_scatter(s)]


def keep_scatter(group):
    """Semis du jardin (citrouilles, plates-bandes) gardés ; forêt, buissons, roches et vieux champignons d'avant retirés
    (les champignons du jardin viennent de `loomlurch_outdoor`)."""
    objects = " ".join(group["objects"])
    return "pumpkin" in objects or group.get("count") == 60


def fences():
    """Enclos à cochons et à chèvres : une clôture de bois avec une ouverture côté jardin."""
    out = []
    for x, y, w, h in PENS:
        out.append({"texture": FENCE, "points": [[x, y + 1.2], [x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y + 2.4]],
                    "width": 0.3, "nature": True})
    return out


def exterior(rdc, wood_geom):
    """Ce que le rez-de-chaussée pose dehors (étals, bêtes, épouvantails, semis du jardin, lanternes) : l'étage
    voit le même sol, on le lui recopie."""
    inside = wood_geom.buffer(-0.3)
    outside = [o for o in rdc["objects"] if not o.get("night") and not inside.contains(Point(o["x"], o["y"]))]
    lights = [s for s in rdc["lighting"]["sources"]
              if not s.get("nature") and not s.get("night") and not inside.contains(Point(s["x"], s["y"]))]
    scatter = [g for g in rdc["scatter"] if not g.get("night")]
    return [{**o, "nature": True} for o in outside], [{**g, "nature": True} for g in scatter], lights


def zones():
    """Formes que le décor du dehors (`loomlurch_outdoor`) évite ou remplit."""
    return {"riverbed": poly(RIVERBED, False), "river": {"line": RIVER, "width": 2.6}, "pond": poly(POND),
            "stream": {"line": STREAM, "width": 1.8}, "market": poly(MARKET), "garden": poly(GARDEN),
            "pens": {"rect": [1.8, 43, 8.4, 15.4]}, "beds": {"union": BEDS, "grow": 0.6},
            "bed_edges": {"union": [{"union": BEDS, "grow": 1.4}], "subtract": [{"union": BEDS, "grow": 0.3}]},
            "groves": {"union": [poly(p) for p in GROVES.values()]},
            "pond_edge": {"union": [{"union": [poly(POND)], "grow": 0.6}], "subtract": [{"union": [poly(POND)], "grow": -0.2}]}}


def add_decor(spec, wood):
    objects, scatter, trails, lights = decor(wood, zones())
    spec["objects"] += [{**o, "nature": True} for o in objects]
    spec["scatter"] += [{**g, "nature": True} for g in scatter]
    spec["terrain"] += trails
    sources = spec.setdefault("lighting", {}).setdefault("sources", [])
    spec["lighting"]["sources"] = [s for s in sources if not s.get("nature")] + [{**s, "nature": True} for s in lights]


def apply(spec, rdc=None):
    strip(spec)
    spec["walls"] = [w for w in spec.get("walls", []) if not w.get("nature") and w["texture"] != "upLVvmXZ/walls/woodwall1"] + fences()
    wood = as_shape(wood_outline())
    spec["background"] = GRASS
    spec["terrain"] = ground()
    spec["bark"] = bark()
    spec["paths"] = banks() + spec["paths"]
    if rdc is not None:
        objects, scatter, lights = exterior(rdc, wood_outline())
        spec["objects"] += objects
        spec["scatter"] += scatter
        known = {(s["x"], s["y"]) for s in spec["lighting"]["sources"]}
        spec["lighting"]["sources"] += [s for s in lights if (s["x"], s["y"]) not in known]
    spec["scatter"] = spec["scatter"] + vegetation(wood)
    add_decor(spec, wood)
    light = spec.setdefault("lighting", {})
    light.update(DUSK)
    indoors = [r["id"] for r in spec["rooms"] if not r["id"].startswith("balcony")]
    light["zones"] = [{**INDOORS, "rooms": indoors}]
    spec["weather"] = {**CLEAR_NIGHT, "avoid": indoors}
    spec["elevation"] = elevation(spec, TREE, zones(), upstairs=rdc is not None)


def main():
    rdc = json.loads(FILES["rdc"].read_text(encoding="utf-8"))
    apply(rdc)
    etage = json.loads(FILES["etage"].read_text(encoding="utf-8"))
    apply(etage, {**rdc, "scatter": [g for g in rdc["scatter"] if not g.get("nature")],
                  "objects": [o for o in rdc["objects"] if not o.get("nature")]})
    for path, spec in ((FILES["rdc"], rdc), (FILES["etage"], etage)):
        path.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{path.name} : nature réécrite")


if __name__ == "__main__":
    main()
