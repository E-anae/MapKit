#!/usr/bin/env python3
"""Loomlurch : l'intérieur, dans l'esprit des cartes du Motherhorn (facile à jouer, riche en détails).

Un sol de planches où chaque case se lit, des murs épais et sombres, une lanterne murale tous les quelques pas
avec sa flaque de lumière chaude, du mobilier dans chaque pièce (`loomlurch_furniture.py`) et des pastilles
de sortie. Pour finir, chaque objet reçoit sa couche et la carte sa règle de taille (`loomlurch_layers.py`).
Ce que le script ajoute porte `"furnish": true` et se remplace à chaque passage ; les pièces,
portes et le mobilier écrits à la main restent dans les fichiers JSON.

    python3 maps/loomlurch_nature.py && python3 maps/loomlurch_layout.py && python3 maps/loomlurch_rooms.py      (depuis la racine du dépôt)
"""
import json
import math
import sys
from pathlib import Path

from shapely.geometry import Point
from shapely.ops import nearest_points

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))  # mapkit depuis le dépôt, sans installation
from loomlurch_furniture import LABELS, ROOMS  # noqa: E402
from loomlurch_layers import apply as layer  # noqa: E402
from loomlurch_layout import FLOOR, at, tangent  # noqa: E402
from loomlurch_wear import groups as wear  # noqa: E402

from mapkit.geometry import shape  # noqa: E402

FILES = {"rdc": HERE / "loomlurch_rdc.json", "etage": HERE / "loomlurch_etage.json"}
WALL = "upLVvmXZ/walls/woodwall1darkoak"
OLD_WALL = "RalZbcAy/walls/wooden-wall"
LANTERN = "WFWMFRDX/wall-lantern-02-a"  # fixation à droite de l'image, lanterne à gauche
LANTERN_STEP = 3.4
LIGHT = {"radius": 3.8, "color": "#ffb866", "intensity": 0.85, "shadows": True}


def restyle(spec):
    """Sol de planches lisible et murs épais : seulement les pièces de bois, pas les balcons."""
    for room in spec["rooms"]:
        if is_wood(room):
            room["floor"] = FLOOR
            room["depth"] = 0.25
    for wall in spec["walls"]:
        if wall["texture"] in (OLD_WALL, WALL):
            wall["texture"] = WALL
            wall["width"] = 0.34


def is_wood(room):
    """Pièce du creux de l'arbre : celles du plan (`layout`) au rez-de-chaussée, `inside` à l'étage."""
    return room.get("layout") or room["id"] in ("inside", "l3")


def wood(spec):
    return shape({"union": [r["shape"] for r in spec["rooms"] if is_wood(r)]})


def place(frame, item):
    """Position et rotation d'un objet du mobilier dans le repère de sa pièce."""
    ident, a, b, width, rot = item[:5]
    extra = dict(item[5]) if len(item) > 5 else {}
    fixed = extra.pop("at", None)
    if fixed is not None:
        x, y, angle = fixed[0], fixed[1], 0.0
    elif frame[0] == "trunk":
        x, y = at(a, b)
        ux, uy = tangent(a)
        angle = math.degrees(math.atan2(uy, ux))
    elif frame[0] == "axis":
        _, cx, cy, angle = frame
        t = math.radians(angle)
        x, y = cx + a * math.cos(t) - b * math.sin(t), cy + a * math.sin(t) + b * math.cos(t)
    else:
        _, cx, cy = frame
        t = math.radians(a)
        x, y, angle = cx + b * math.cos(t), cy + b * math.sin(t), a + 90
    return {"object": ident, "x": round(x, 2), "y": round(y, 2), "w": width, "rot": round((angle + rot) % 360, 1), **extra,
            "furnish": True}


def blockers(spec):
    """Points où une lanterne murale gênerait : portes, escaliers, gros meubles."""
    points = [(p["at"][0], p["at"][1], 1.1) for p in spec["portals"]]
    for path in spec["paths"]:
        if "stairs" in path["texture"]:
            points += [(x, y, 1.0) for x, y in path["points"]]
    points += [(o["x"], o["y"], max(0.5, o.get("w", 1) * 0.55)) for o in spec["objects"] if o.get("z", 0) >= 0]
    return points


def wall_lanterns(spec):
    """Une lanterne contre le mur de chaque pièce tous les LANTERN_STEP, avec sa lumière, hors portes et meubles."""
    taken = blockers(spec)
    objects, lights = [], []
    for room in [r for r in spec["rooms"] if is_wood(r)]:
        outline = shape(room["shape"])
        geom = outline.buffer(-0.36)
        for ring in [ring for poly in getattr(geom, "geoms", [geom]) for ring in [poly.exterior, *poly.interiors]]:
            lantern_ring(ring, outline.boundary, taken, objects, lights)
    return objects, lights


def lantern_ring(ring, wall_line, taken, objects, lights):
    count = int(ring.length // LANTERN_STEP)
    for k in range(count):
        p = ring.interpolate((k + 0.5) * ring.length / count)
        if any(math.dist((p.x, p.y), (x, y)) < r for x, y, r in taken):
            continue
        taken.append((p.x, p.y, LANTERN_STEP * 0.6))
        wall = nearest_points(wall_line, p)[0]
        inward = math.degrees(math.atan2(p.y - wall.y, p.x - wall.x))
        objects.append({"object": LANTERN, "x": round(p.x, 2), "y": round(p.y, 2), "w": 0.6, "rot": round(inward - 180, 1),
                        "furnish": True})
        tip = (p.x + 0.25 * math.cos(math.radians(inward)), p.y + 0.25 * math.sin(math.radians(inward)))
        lights.append({"x": round(tip[0], 2), "y": round(tip[1], 2), **LIGHT, "furnish": True})


def floor_wear(spec, inside):
    """Usure et désordre du plancher (`loomlurch_wear`), autour des gros meubles."""
    rooms = {r["id"]: r["shape"] for r in spec["rooms"] if is_wood(r)}
    big = [{"circle": [o["x"], o["y"], o.get("w", 1) * 0.55]} for o in spec["objects"]
           if o.get("z", 0) >= 0 and o.get("w", 0) >= 0.8 and inside.contains(Point(o["x"], o["y"]))]
    return [{**g, "furnish": True} for g in wear(rooms, [{"union": big}] if big else [])]


def furnish(spec, floor):
    spec["scatter"] = [g for g in spec["scatter"] if not g.get("furnish")]
    for key in ("objects", "labels"):
        spec[key] = [e for e in spec.get(key, []) if not e.get("furnish")]
    spec["lighting"]["sources"] = [s for s in spec["lighting"]["sources"] if not s.get("furnish")]
    restyle(spec)
    inside = wood(spec)
    added = [place(frame, item) for frame, items in ROOMS[floor] for item in items]
    outside = [o["object"] for o in added if not inside.buffer(0.3).contains(Point(o["x"], o["y"]))]
    if outside:
        print(f"  attention, hors des pièces : {outside}")
    spec["objects"] += added
    objects, lights = wall_lanterns(spec)
    spec["objects"] += objects
    spec["lighting"]["sources"] += lights
    spec["scatter"] += floor_wear(spec, inside)
    spec["labels"] += [{"text": t, "x": x, "y": y, "size": 0.32, "pill": True, "furnish": True} for t, x, y in LABELS[floor]]
    print(f"{floor} : {len(added)} meubles, {len(objects)} lanternes murales")


def main():
    for floor, path in FILES.items():
        spec = json.loads(path.read_text(encoding="utf-8"))
        furnish(spec, floor)
        layer(spec)
        path.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
