"""Loomlurch : le décor du dehors (jardin L5, marché gobelin L2, lit de rivière, étang, forêt), commun aux deux
niveaux. `decor` rend des objets, des semis, des sentiers et des lumières que `loomlurch_nature.py` marque `nature`.

Les positions sont en cases sur la carte ; `zones` donne les formes de `loomlurch_nature` (jardin, marché, eau)."""
import random

LEAVES = ["GRO1O8KM/leaves-2-red", "GRO1O8KM/leaves-5-red", "GRO1O8KM/leaves-8-red", "GRO1O8KM/leaves-3-yellow",
          "GRO1O8KM/leaves-6-yellow", "GRO1O8KM/leaves-1-green"]
FOREST_FLOOR = ["neR7yhvj/stump", "WFWMFRDX/boulder-01-a", "ZDgfk0je/rocks-1", "neR7yhvj/rock-2", "neR7yhvj/firewood-pile"]
MUSHROOMS = ["FontQjv9/forestfungiassets-mushroom-11-red", "FontQjv9/forestfungiassets-mushroom-12-red"]
# les cinq champignons du jardin de Skabatha (scénario L5) : selle-de-papillon jaune, bonnet vieillissant blanc et gris,
# capuchon du bourreau noir, hummingbrella orangé, pricklenoggin rouge à épines
GARDEN_FUNGI = ["FontQjv9/forestfungiassets-mushroom-3-yellow", "FontQjv9/forestfungiassets-mushroom-4-yellow",
                "FontQjv9/forestfungiassets-mushroom-19-white", "FontQjv9/forestfungiassets-mushroom-20-white",
                "FontQjv9/forestfungiassets-mushroom-8-orange", "FontQjv9/forestfungiassets-mushroom-9-orange",
                "FontQjv9/forestfungiassets-mushroom-13-red", "FontQjv9/forestfungiassets-mushroom-14-red"]
HANGMAN = ["FontQjv9/forestfungiassets-mushroom-6-brown", "FontQjv9/forestfungiassets-mushroom-7-brown"]
LILIES = ["6jqRoRFL/river-lily-pads", "WFWMFRDX/lily-pad-01-a", "6jqRoRFL/river-lily-pad-1", "6jqRoRFL/river-lily-pad-2"]
TRAIL_DIRT = "H0qJGoEK/texture-dirt-15x15-light"
CLOVER = [f"GRO1O8KM/clover-{k}" for k in range(1, 9)]
FERNS = ["GRO1O8KM/ferns-2-dark", "GRO1O8KM/ferns-4-dark", "GRO1O8KM/ferns-6-dark", "GRO1O8KM/ferns-3-bright", "GRO1O8KM/ferns-5-bright",
         "WFWMFRDX/fern-01-a", "WFWMFRDX/fern-02-a", "WFWMFRDX/fern-03-a"]
PEBBLES = ["ZDgfk0je/rocks-1", "ZDgfk0je/rocks-11", "ZDgfk0je/rocks-14", "WFWMFRDX/rock-01-a", "WFWMFRDX/rock-02-a", "neR7yhvj/rock-1"]
# taches du sol (texture, teinte, nombre, graine) : herbe sèche et herbe drue rompent l'aplat de la prairie
PATCHES = [("Hk3gdwPN/forestfloor-texture-wide-hatches-dry-grass", "#b39a4a", 22, 70),
           ("Hk3gdwPN/forestfloor-texture-mossy-floor-green-1", "#3c5a2a", 18, 71)]

# (objet, x, y, largeur, rotation)
GARDEN = [
    ("LHSXqd1D/wooden-wheelbarrow", 17.6, 41.2, 1.2, 250), ("22AxTo7J/pumpkin-3", 17.5, 41.0, 0.4, 0),
    ("WFWMFRDX/woodchips-pile-01-a", 12.6, 55.4, 1.8, 0), ("WFWMFRDX/woodchips-pile-02-a", 14.0, 56.4, 1.4, 70),
    ("LJjEhMpg/haybale-1-1x1", 10.8, 45.6, 1.0, 10), ("LJjEhMpg/haybale-2-1x1", 10.9, 46.8, 1.0, 95),
    ("WFWMFRDX/hay-scatter-01-a", 5.4, 46.2, 2.2, 0), ("WFWMFRDX/hay-scatter-01-a", 6.4, 54.6, 2.2, 140),
    ("WFWMFRDX/forge-quenching-trough-full-01-a-ashen", 8.4, 49.8, 1.4, 0), ("WFWMFRDX/forge-quenching-trough-full-01-a-ashen", 6.0, 57.0, 1.4, 90),
    ("WFWMFRDX/well-01-a", 13.8, 38.2, 1.5, 0), ("neR7yhvj/bucket", 14.9, 38.9, 0.35, 0),
    ("WFWMFRDX/prefab-garden-flowerbed-round-01-a", 8.4, 39.8, 1.8, 0), ("WFWMFRDX/prefab-garden-flowerbed-round-02-a", 21.4, 34.6, 1.6, 0),
    ("neR7yhvj/firewood-pile", 11.0, 50.0, 1.4, 60), ("WFWMFRDX/rake-01-a", 15.2, 44.0, 0.45, 30),
]

MARKET = [
    ("WFWMFRDX/campfire-embers-01-a", 43.2, 58.8, 1.2, 0), ("LHSXqd1D/fallen-log-seat", 44.8, 58.2, 1.4, 80),
    ("LHSXqd1D/fallen-log-seat", 42.0, 60.4, 1.4, 20), ("LHSXqd1D/fallen-log-seat", 41.8, 57.4, 1.3, 150),
    ("LHSXqd1D/bandit-cart-1", 44.4, 51.4, 2.4, 100), ("jCwF3Fwl/barrels-stacked-pile", 36.4, 48.8, 1.4, 20),
    ("jCwF3Fwl/crate-box-pile-1", 42.6, 48.6, 1.3, 70), ("jCwF3Fwl/crate-box-pile-2", 33.2, 60.0, 1.2, 10),
    ("LHSXqd1D/sacks", 41.6, 54.0, 0.9, 0), ("e9xUAq0F/barrel", 37.8, 54.2, 0.6, 0), ("e9xUAq0F/barrel", 38.4, 59.6, 0.6, 0),
    ("neR7yhvj/cart-small", 31.2, 55.4, 1.6, 300), ("WFWMFRDX/sign-wooden-shop-a", 33.6, 64.0, 1.0, 330),
]

RIVERBED = [
    ("GRO1O8KM/fallen-log-log", 8.0, 70.6, 3.0, 15), ("GRO1O8KM/fallen-log-log", 41.0, 70.2, 2.6, 170),
    ("GRO1O8KM/fallen-log-log", 55.6, 77.4, 2.8, 60), ("WFWMFRDX/boulder-01-a", 35.2, 77.6, 1.6, 0),
    ("WFWMFRDX/boulder-02-a", 48.6, 70.4, 1.4, 90), ("WFWMFRDX/boulder-01-a", 2.6, 77.0, 1.3, 200),
]

TRAILS = [  # sentiers battus depuis les portes de l'arbre
    [[18.5, 49.0], [16.4, 48.6], [14.6, 49.6]],          # L4 vers le jardin
    [[36.0, 19.6], [36.4, 18.4]],                        # L11 vers le cheval à bascule (L6)
    [[52.4, 16.9], [55.0, 18.2], [57.6, 21.6]],          # L13 vers le champ des redcaps
    [[35.5, 60.5], [40.0, 58.0], [43.0, 56.0], [44.0, 52.0]],  # à travers le marché
]

FIRE_LIGHT = {"x": 43.2, "y": 58.8, "radius": 1.8, "color": "#ff5a20", "intensity": 0.5, "shadows": True}  # braises de la nuit


def patches(wood, zones):
    """Taches d'herbe sèche ou drue, en ellipses éparses aux bords déchiquetés (terrain), hors de l'eau et du bois."""
    keep_off = [wood] + [zones[k] for k in ("market", "beds", "pens", "riverbed", "river", "pond", "stream")]
    out = []
    for texture, tint, count, seed in PATCHES:
        rng = random.Random(seed)
        blobs = [{"ellipse": [round(rng.uniform(0, 64), 1), round(rng.uniform(0, 66), 1), round(rng.uniform(1.5, 3.5), 1),
                              round(rng.uniform(1.0, 2.4), 1)]} for _ in range(count)]
        out.append({"texture": texture, "shape": {"union": blobs, "subtract": keep_off}, "feather": 1.0, "roughness": 1.4,
                    "opacity": 0.65, "tint": tint, "tint_strength": 0.3, "seed": seed})
    return out


def objects():
    return [{"object": o, "x": x, "y": y, "w": w, "rot": r} for o, x, y, w, r in GARDEN + MARKET + RIVERBED]


def scatter(wood, zones):
    """Feuilles mortes partout, souches, troncs couchés et roches en forêt, nénuphars sur l'eau."""
    water = [zones["riverbed"], zones["river"], zones["pond"], zones["stream"]]
    busy = [wood, zones["market"], zones["pens"], zones["beds"]] + water
    land = {"polygon": [[0, 0], [64, 0], [64, 66], [0, 66]]}
    return [
        {"in": land, "objects": LEAVES, "density": 0.08, "min_dist": 1.0, "scale": [0.2, 0.3], "rot": "random", "seed": 80,
         "avoid": [wood] + water, "z": -1},
        {"in": zones["market"], "objects": LEAVES, "density": 0.05, "min_dist": 1.0, "scale": [0.2, 0.28], "rot": "random", "seed": 81,
         "z": -1},
        {"in": zones["groves"], "objects": FOREST_FLOOR, "density": 0.012, "min_dist": 3.0, "scale": [0.8, 1.2], "rot": "random",
         "seed": 82, "avoid": busy},
        {"in": land, "objects": FOREST_FLOOR[:2], "count": 10, "min_dist": 6.0, "scale": [0.8, 1.1], "rot": "random", "seed": 83,
         "avoid": busy + [zones["groves"], zones["garden"]]},
        {"in": zones["groves"], "objects": MUSHROOMS, "count": 24, "min_dist": 2.0, "scale": [0.3, 0.5], "rot": "random",
         "seed": 87, "avoid": busy},
        {"in": zones["bed_edges"], "objects": GARDEN_FUNGI, "count": 26, "min_dist": 0.9, "scale": [0.3, 0.45], "rot": "random",
         "seed": 93},
        {"in": zones["bed_edges"], "objects": HANGMAN, "count": 6, "min_dist": 1.5, "scale": [0.3, 0.4], "rot": "random",
         "tint": "#2c2826", "tint_strength": 0.7, "seed": 94},
        {"in": zones["pond"], "objects": LILIES, "density": 0.08, "min_dist": 1.2, "scale": [0.6, 1.1], "rot": "random", "seed": 84,
         "inset": 0.8},
        {"in": zones["river"], "objects": LILIES, "count": 10, "min_dist": 2.5, "scale": [0.5, 0.8], "rot": "random", "seed": 85,
         "inset": 0.6},
        {"in": land, "objects": CLOVER, "density": 0.03, "min_dist": 1.2, "scale": [0.22, 0.32], "rot": "random", "seed": 89,
         "avoid": busy, "z": -1},
        {"in": land, "objects": FERNS, "density": 0.025, "min_dist": 1.6, "scale": [0.5, 0.8], "rot": "random", "seed": 91,
         "avoid": busy, "z": -1},
        {"in": land, "objects": PEBBLES, "density": 0.012, "min_dist": 2.2, "scale": [0.5, 0.8], "rot": "random", "seed": 92,
         "avoid": busy},
        {"in": zones["pond_edge"], "objects": ["WFWMFRDX/cattail-head-01-a"], "count": 26, "min_dist": 0.7, "scale": [0.4, 0.6],
         "rot": "random", "seed": 86},
    ]


def trails():
    return [{"texture": TRAIL_DIRT, "shape": {"line": t, "width": 1.6}, "feather": 0.6, "roughness": 0.6, "opacity": 0.6, "seed": 90 + k}
            for k, t in enumerate(TRAILS)]


def decor(wood, zones):
    """Objets, semis, sentiers (terrain) et lumières du dehors."""
    return objects(), scatter(wood, zones), patches(wood, zones) + trails(), [FIRE_LIGHT]
