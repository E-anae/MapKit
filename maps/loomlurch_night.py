#!/usr/bin/env python3
"""Loomlurch : l'état de la nuit de l'attaque (scénario « Loomlurch - Attaque »), posé en dernier sur les deux niveaux.

Ce qui a changé depuis le repérage des PJ : salon L3 saccagé (fauteuils éventrés, table renversée, porcelaine
brisée, boîte ouverte et vide), caserne L7 aux portes arrachées et au tambour crevé, boîtes de Cradlefall
ouvertes. La nuit : marché L2 éteint (étals bâchés, gobelins couchés dessous, une lanterne près de Chucklehead,
braises), jardin L5 dans le noir sauf la lueur verte des champignons autour des lits de plantes, compost fumant
(le monticule rampant), enclos pleins (7 chèvres, 5 cochons, Oink), vignes du champ de citrouilles, cuisine L13
autour du four où brûle l'élémentaire de feu (grille d'Elkhorn, chaîne de Mishka).

Ce que le script ajoute est marqué `night` et remplacé à chaque passage ; les échanges d'objets sont idempotents.

    python3 maps/loomlurch_night.py      (depuis la racine de mapkit, après loomlurch_rooms.py)
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from loomlurch_nature import BEDS, PENS, PUMPKINS, poly  # noqa: E402

FILES = {"rdc": HERE / "loomlurch_rdc.json", "etage": HERE / "loomlurch_etage.json"}
# objet d'avant -> (objet de la nuit, options) : le saccage du repérage, la boîte de Cradlefall vide, la grille d'Elkhorn
SWAPS = {
    "e9xUAq0F/chair-armchair-1-colorable": ("VY4kgmOg/chair-armchair-1-b-broken-colorable", {"color": "#7a3a34"}),
    "e9xUAq0F/table-rounded-small": ("WFWMFRDX/flipped-table-round-01-ashen", {"w": 0.9, "rot": 35}),
    "WFWMFRDX/jack-in-the-box-closed-01-a-ashen": ("WFWMFRDX/jack-in-the-box-01-a-ashen", {}),
    "jCwF3Fwl/trapdoor": ("jCwF3Fwl/grate", {"w": 0.9}),
    "WFWMFRDX/hay-pile-01-a": ("WFWMFRDX/hay-pile-01-a", {"tint": "#4a3a22", "tint_strength": 0.55}),
}
CLOSED_STALL = ("WFWMFRDX/candy-bowl-01-a", "WFWMFRDX/candy-bag-01-a", "WFWMFRDX/candy-bag-02-a", "WFWMFRDX/drum-instrument-upright-01-a")
STALLS = [(39.6, 51.0, -30), (39.6, 56.8, -30), (35.4, 61.5, -25)]
SALON, BARRACKS, KITCHEN_TABLE = (18.6, 64.1), (32.4, 38.6), (47.3, 11.6)
OVEN, COMPOST = (46.6, 14.2), (25.6, 27.2)
GLOW = {"color": "#7dffa0", "intensity": 0.32, "radius": 2.4, "falloff": 0.1, "softness": 0.6, "shadows": False}
FUNGI = ["WFWMFRDX/fairy-cap-glowing-01-a", "WFWMFRDX/fairy-cap-glowing-02-a", "WFWMFRDX/gelnet-glowing-01-a",
         "WFWMFRDX/tube-trumpet-glowing-01-a", "WFWMFRDX/tube-trumpet-tiny-glowing-01-a", "WFWMFRDX/gelnet-tiny-glowing-01-a"]


def item(obj, x, y, w, rot=0, z=0, **more):
    return {"object": obj, "x": round(x, 2), "y": round(y, 2), "w": w, "rot": round(rot, 1), "z": z, "night": True, **more}


def around(center, radius, angle):
    return center[0] + radius * math.cos(math.radians(angle)), center[1] + radius * math.sin(math.radians(angle))


def market():
    """Étals bâchés et fermés, deux gobelins couchés sous chacun, une lanterne au piquet près de Chucklehead."""
    out = []
    for k, (x, y, rot) in enumerate(STALLS):
        for side, (du, dv) in enumerate(((1.4, -0.7), (1.3, 0.6))):
            a = math.radians(rot)
            px, py = x + du * math.cos(a) - dv * math.sin(a), y + du * math.sin(a) + dv * math.cos(a)
            out.append(item(f"LHSXqd1D/bedroll-{1 + (k + side) % 4}", px, py, 0.7, rot + 90 + side * 14))
    out.append(item("WFWMFRDX/lantern-01-a", 41.7, 55.4, 0.35, 0, 2))
    lights = [{"x": 41.7, "y": 55.4, "radius": 3.2, "color": "#ffc070", "intensity": 0.85, "night": True}]
    return out, lights


def garden():
    """Lueur des champignons autour des lits de plantes, compost fumant, enclos pleins, vignes des citrouilles."""
    objects = [item("anKPvdUX/smoke-1-white", COMPOST[0] + dx, COMPOST[1] + dy, 1.6, r, 2)
               for dx, dy, r in ((0.3, -0.5, 20), (-0.6, 0.2, 140), (0.5, 0.6, 260))]
    goats = [(3.6, 49.4, 40), (7.4, 44.8, 200), (4.0, 44.4, 300), (7.6, 49.0, 120)]
    objects += [item(f"bQX68SIx/animal-goat-{2 + k}", x, y, 0.8, r) for k, (x, y, r) in enumerate(goats)]
    objects += [item("bQX68SIx/animal-pig-2", 4.4, 52.4, 0.7, 30), item("bQX68SIx/animal-pig-3", 8.4, 56.8, 0.7, 250)]
    lights = []
    for bed in BEDS:
        pts = bed["polygon"]
        cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        lights.append({"x": round(cx, 2), "y": round(cy, 2), **GLOW, "night": True})
    scatter = [
        {"in": {"union": BEDS, "grow": 0.9}, "objects": FUNGI, "count": 22, "min_dist": 0.8, "scale": [0.35, 0.55], "rot": "random",
         "tint": ["#8cff9a", "#b6ff7a", "#7affc8"], "tint_strength": 0.6, "seed": 140, "night": True},
        {"in": poly(PUMPKINS, False), "objects": ["WFWMFRDX/ivy-vine-01-a", "WFWMFRDX/ivy-vine-02-a", "WFWMFRDX/ivy-vine-03-a"],
         "count": 14, "min_dist": 1.4, "scale": [0.7, 1.0], "rot": "random", "tint": "#5a8a3a", "tint_strength": 0.3, "z": -1,
         "seed": 141, "night": True},
    ]
    return objects, lights, scatter


def salon():
    """L3 après le repérage : porcelaine brisée et rembourrage arraché autour de la table renversée."""
    out = [item("WFWMFRDX/tipped-ceramic-plate-cracked-01-a", *around(SALON, 1.1, a), 0.3, a * 2, 1) for a in (15, 140, 250)]
    out += [item("WFWMFRDX/feather-large-0" + str(1 + k % 5), *around(SALON, 1.5 + 0.3 * (k % 2), 40 + k * 55), 0.3, k * 67, -1,
                 fixed=True) for k in range(6)]
    return out


def barracks(spec):
    """L7 : six portes de maisonnettes arrachées au sol, ferraille et lambeaux du tambour au centre."""
    houses = sorted((o for o in spec["objects"] if o["object"] == "e9xUAq0F/covered-3-colorable"), key=lambda o: o["rot"])
    out = []
    for k, house in enumerate(houses[:10:2] + houses[1:2]):
        dx, dy = BARRACKS[0] - house["x"], BARRACKS[1] - house["y"]
        n = math.hypot(dx, dy) or 1
        out.append(item(f"VY4kgmOg/door-dark-broken-{1 + k % 4}", house["x"] + dx / n * 0.9, house["y"] + dy / n * 0.9, 0.55,
                        house["rot"] + 70 + k * 23, -1))
    out += [item("WFWMFRDX/hide-scrap-0" + str(1 + k % 2), *around(BARRACKS, 0.5 + 0.2 * k, 30 + k * 95), 0.4, k * 80, -1)
            for k in range(4)]
    out += [item("viwSxECN/scrap-corrugated-metal-" + str(6 + k), *around(BARRACKS, 1.6, 200 + k * 50), 0.55, k * 40)
            for k in range(3)]
    return out


def kitchen(spec):
    """L13 : le four flambe (élémentaire de feu), chaîne et pommes de terre sur la table de Mishka."""
    out = [item("WFWMFRDX/chain-cuffs-01-a", KITCHEN_TABLE[0] - 0.2, KITCHEN_TABLE[1] + 0.1, 0.5, 30, 1),
           item("22AxTo7J/potatoes", KITCHEN_TABLE[0] + 0.25, KITCHEN_TABLE[1] - 0.2, 0.4, 0, 1)]
    for light in spec["lighting"]["sources"]:
        if math.dist((light["x"], light["y"]), OVEN) < 0.2 and not light.get("night"):
            light.update({"radius": 5.0, "intensity": 1.1, "color": "#ff7a2a"})
    lights = [{"x": OVEN[0], "y": OVEN[1], "radius": 1.8, "color": "#ffd070", "intensity": 0.7, "night": True}]
    return out, lights


def strip(spec):
    for key in ("objects", "scatter"):
        spec[key] = [e for e in spec[key] if not e.get("night")]
    spec["lighting"]["sources"] = [s for s in spec["lighting"]["sources"] if not s.get("night") and not stall_light(s)]
    spec["objects"] = [o for o in spec["objects"] if o["object"] not in CLOSED_STALL]
    for obj in spec["objects"]:
        if obj["object"] in SWAPS and not obj.get("furnish"):
            new, options = SWAPS[obj["object"]]
            obj.update({"object": new, **options})


def stall_light(source):
    """Lumières des trois étals du marché : éteintes la nuit."""
    return any(math.dist((source["x"], source["y"]), (x, y)) < 0.2 for x, y, _ in STALLS)


def apply(spec, floor):
    strip(spec)
    objects, lights = market()
    garden_objects, garden_lights, scatter = garden()
    objects, lights = objects + garden_objects, lights + garden_lights
    if floor == "rdc":
        kitchen_objects, kitchen_lights = kitchen(spec)
        objects += salon() + barracks(spec) + kitchen_objects
        lights += kitchen_lights
    spec["objects"] += objects
    spec["scatter"] += scatter
    spec["lighting"]["sources"] += lights
    return len(objects), len(lights)


def main():
    for floor, path in FILES.items():
        spec = json.loads(path.read_text(encoding="utf-8"))
        count, lights = apply(spec, floor)
        path.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{path.name} : nuit de l'attaque, {count} objets, {lights} lumières")


if __name__ == "__main__":
    main()
