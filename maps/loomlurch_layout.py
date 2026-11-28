#!/usr/bin/env python3
"""Loomlurch : le plan du rez-de-chaussée, taillé dans le creux du tronc comme sur la carte du livre.

Le creux est le tronc (et le lobe de L9) moins une écorce de RIM cases. Il est découpé le long de l'axe
du tronc (s depuis le bout de la souche, t en travers, positif vers le sud-est) en pièces qui se suivent et
communiquent : L3 (souche), L4, L9 et L7, L10 (couloir et placards), L11, L13, L14. Les sorties traversent
l'écorce par un court passage. Remplace les pièces, murs et portes de bois du fichier ; les balcons, rambardes,
clôtures et escaliers restent.

    python3 maps/loomlurch_layout.py      (depuis la racine du dépôt, après loomlurch_nature.py, avant loomlurch_rooms.py)
"""
import json
import math
import sys
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))  # mapkit depuis le dépôt, sans installation
from loomlurch_tree import SWELLINGS, TRUNK  # noqa: E402

from mapkit.geometry import shape  # noqa: E402

FILES = {"rdc": HERE / "loomlurch_rdc.json", "etage": HERE / "loomlurch_etage.json"}
RIM = 1.3
FLOOR = "WFWMFRDX/fancy-wood-tile-floor-01-a-ashen"  # parquet tressé des pièces du creux
WALL = "upLVvmXZ/walls/woodwall1darkoak"
DOOR = "c6RRF2AB/portals/castle-keep-door"
# escalier du champ de citrouilles vers le balcon de L8 : il longe l'écorce ouest, l'étage le prolonge jusqu'au balcon
OUTER_STAIRS = [[33.05, 22.93], [30.92, 26.73], [28.69, 30.27]]
BALCONY_LANDING = [29.9, 33.4]
# sortie de L9 : tout droit vers l'ouest à travers l'écorce du lobe, sans mordre sur L4
L9_DOOR, BALCONY = (26.8, 36.4), (23.4, 37.4)

POINTS = TRUNK["points"]
CUM = [0.0]
for a, b in zip(POINTS, POINTS[1:]):
    CUM.append(CUM[-1] + math.dist(a, b))


def raw_tangent(s):
    k = max(0, min(len(POINTS) - 2, next((i for i in range(len(CUM) - 1) if s < CUM[i + 1]), len(CUM) - 2)))
    (x0, y0), (x1, y1) = POINTS[k], POINTS[k + 1]
    n = math.dist(POINTS[k], POINTS[k + 1])
    return k, (x1 - x0) / n, (y1 - y0) / n


def tangent(s):
    """Direction de l'axe, lissée sur trois cases pour que les coupes ne cassent pas aux sommets."""
    ux = uy = 0.0
    for d in (-1.5, 0, 1.5):
        _, x, y = raw_tangent(s + d)
        ux, uy = ux + x, uy + y
    n = math.hypot(ux, uy)
    return ux / n, uy / n


def at(s, t=0.0):
    """Point de l'axe à l'abscisse s (prolongé en ligne droite avant la souche et après la cime), décalé de t."""
    k, ux, uy = raw_tangent(s)
    base = POINTS[k]
    x, y = base[0] + ux * (s - CUM[k]), base[1] + uy * (s - CUM[k])
    nx, ny = tangent(s)
    return x - ny * t, y + nx * t


def width(s):
    s = max(0.0, min(CUM[-1], s))
    k = next((i for i in range(len(CUM) - 1) if s <= CUM[i + 1]), len(CUM) - 2)
    f = (s - CUM[k]) / (CUM[k + 1] - CUM[k])
    return TRUNK["width"][k] * (1 - f) + TRUNK["width"][k + 1] * f


def band(s0, s1, t0=-12.0, t1=12.0):
    """Tranche de l'axe entre deux coupes perpendiculaires, limitée en travers à [t0, t1]."""
    steps = max(2, int((s1 - s0) / 0.5))
    ss = [s0 + (s1 - s0) * i / steps for i in range(steps + 1)]
    return Polygon([at(s, t0) for s in ss] + [at(s, t1) for s in reversed(ss)]).buffer(0)


def hollow():
    """Creux du tronc et du lobe de L9, moins l'escalier extérieur qui longe l'écorce."""
    ss = [CUM[-1] * i / 160 for i in range(161)]
    trunk = Polygon([at(s, -(width(s) / 2 - RIM)) for s in ss] + [at(s, width(s) / 2 - RIM) for s in reversed(ss)])
    parts = [trunk.buffer(0), Point(POINTS[0]).buffer(width(0) / 2 - RIM)]
    lobe = SWELLINGS[0]
    circles = [Point(p).buffer(w / 2 - RIM) for p, w in zip(lobe["points"], lobe["width"])]
    parts += [unary_union([a, b]).convex_hull for a, b in zip(circles, circles[1:])]
    return unary_union(parts).difference(LineString(OUTER_STAIRS).buffer(0.9))


def circle(s, r):
    return Point(at(s)).buffer(r, 64)


def tunnel(s, side, length=RIM + 1.2, w=1.3):
    """Passage à travers l'écorce depuis le bord du creux, du côté `side` (-1 ouest, 1 est)."""
    hw = width(s) / 2 - RIM - 0.4
    inner, outer = at(s, side * hw), at(s, side * (hw + length))
    return LineString([inner, outer]).buffer(w / 2, cap_style=2), (inner, outer)


def toward(center, target, w=1.3):
    """Passage droit depuis `center` vers `target` (sorties de la souche vers les ponts de racines)."""
    return LineString([center, target]).buffer(w / 2, cap_style=2), (center, target)


C7, C11, C14 = circle(29.3, 4.6), circle(47.5, 4.5), circle(67.9, 3.9)


def solid(geom, least=8.0):
    """Sans les éclats que laissent les découpes (coins de tranche hors d'un cercle, bout de la cime)."""
    return unary_union([p for p in getattr(geom, "geoms", [geom]) if p.area >= least])


def rooms():
    """Les pièces du rez-de-chaussée, dans l'ordre du tronc, et leurs sorties vers l'extérieur."""
    h = hollow()
    garden, garden_out = tunnel(13, -1)
    l6, l6_out = tunnel(47.5, -1)
    yard, yard_out = tunnel(58, 1)
    west_bridge, wb_out = toward(at(0), (13.4, 67.0))
    east_bridge, eb_out = toward(at(0), (25.8, 65.2))
    l9 = solid(h.intersection(band(26, 33.5, -12, 0.5)).difference(C7))
    balcony, balcony_out = toward(L9_DOOR, BALCONY)
    out = {
        "l3": unary_union([h.intersection(band(-12, 5)), west_bridge, east_bridge]),
        "l4": unary_union([h.intersection(band(5, 26)).difference(C7), garden]),
        "l7": unary_union([C7, h.intersection(band(26, 33.5, 0.5, 12))]),
        "l9": unary_union([l9, balcony]),
        "l10_corridor": h.intersection(band(33.5, 47.5, -1, 1)).difference(C7).difference(C11),
        "l10_west": h.intersection(band(33.5, 47.5, -12, -1)).difference(C7).difference(C11),
        "l10_east_a": h.intersection(band(33.5, 40.5, 1, 12)).difference(C7),
        "l10_east_b": h.intersection(band(40.5, 47.5, 1, 12)).difference(C11),
        "l11": unary_union([C11, l6]),
        "l13": unary_union([h.intersection(band(47.5, 72)).difference(C11).difference(C14), yard]),
        "l14": C14,
    }
    out = {k: solid(g) for k, g in out.items()}
    exits = [garden_out, l6_out, yard_out, wb_out, eb_out, balcony_out]
    return out, exits


def across(s, t):
    """Porte dans une cloison perpendiculaire à l'axe."""
    ux, uy = tangent(s)
    return {"at": [round(v, 2) for v in at(s, t)], "rotation": round(math.degrees(math.atan2(ux, -uy)), 1)}


def along(s, t):
    """Porte dans une cloison parallèle à l'axe (placards du couloir)."""
    ux, uy = tangent(s)
    return {"at": [round(v, 2) for v in at(s, t)], "rotation": round(math.degrees(math.atan2(uy, ux)), 1)}


def doors(exits):
    inner = [across(5, 0), across(24.7, 0), across(26, -3.0), across(33.9, 0), along(38, -1), along(37.2, 1), along(41.8, 1),
             across(43.0, 0), across(52.0, 0), across(64.0, 0)]
    return inner, [exit_door(a, b) for a, b in exits]


def exit_door(inner, outer):
    """Porte au bout d'une sortie, posée en travers du passage (comme `across` pour l'axe du tronc)."""
    dx, dy = outer[0] - inner[0], outer[1] - inner[1]
    return {"at": [round(outer[0], 2), round(outer[1], 2)], "rotation": round(math.degrees(math.atan2(dx, -dy)), 1)}


def as_spec(geom):
    geom = geom.simplify(0.03)
    polys = list(getattr(geom, "geoms", [geom]))
    shapes = [{"polygon": [[round(x, 2), round(y, 2)] for x, y in p.exterior.coords[:-1]]} for p in polys]
    return shapes[0] if len(shapes) == 1 else {"union": shapes}


def clipped(room):
    """Un balcon s'arrête à l'écorce, il ne passe pas dessous (une fois coupé, il ne change plus)."""
    bark = hollow().buffer(RIM)
    geom = shape(room["shape"])
    return {**room, "shape": as_spec(geom.difference(bark))} if geom.intersection(bark).area > 0.05 else room


def apply(spec):
    geoms, exits = rooms()
    hollow_zone = unary_union(list(geoms.values())).buffer(1.5)
    keep = [clipped(r) for r in spec["rooms"] if r["id"].startswith("balcony")]
    spec["rooms"] = [{"id": k, "shape": as_spec(g), "floor": FLOOR, "wall": WALL, "wall_width": 0.34, "depth": 0.25, "z": 1,
                      "layout": True} for k, g in geoms.items()] + keep
    spec["walls"] = [w for w in spec["walls"] if w["texture"] not in (WALL, "RalZbcAy/walls/wooden-wall")]
    spec["portals"] = [p for p in spec["portals"] if not hollow_zone.contains(Point(p["at"]))]
    inner, outer = doors(exits)
    spec["portals"] += [{**d, "texture": DOOR, "width": 0.9} for d in inner + outer]


def outer_stairs(spec, floor):
    """Repose l'escalier extérieur (repéré par `outer_stairs`, ou par son ancien départ au jardin)."""
    points = OUTER_STAIRS + ([BALCONY_LANDING] if floor == "etage" else [])
    for path in spec["paths"]:
        if path.get("outer_stairs") or ("stairs" in path["texture"] and any(math.dist(p, (32.6, 25.8)) < 1 for p in path["points"])):
            path.update({"points": points, "smooth": True, "width": 1.0, "outer_stairs": True})


def main():
    for floor, path in FILES.items():
        spec = json.loads(path.read_text(encoding="utf-8"))
        if floor == "rdc":
            apply(spec)
        outer_stairs(spec, floor)
        path.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{path.name} : {len(spec['rooms'])} pièces, {len(spec['portals'])} portes")


if __name__ == "__main__":
    main()
