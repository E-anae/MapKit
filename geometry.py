"""Formes en cases (origine en haut à gauche) : lecture des formes du fichier et calculs de polygones (shapely)."""
import math

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

CIRCLE_RES = 48


class SpecError(Exception):
    """Une erreur dans le fichier de carte, avec de quoi la corriger."""


def catmull(points, closed, step=0.25):
    """Courbe qui passe par tous les sommets (Catmull-Rom), échantillonnée tous les `step` cases environ."""
    count = len(points)
    out = []
    span = count if closed else count - 1
    for i in range(span):
        p = [points[(i + k - 1) % count] if closed or 0 <= i + k - 1 < count else points[max(0, min(count - 1, i + k - 1))] for k in range(4)]
        length = math.dist(p[1], p[2])
        for s in range(max(2, int(length / step))):
            t = s / max(2, int(length / step))
            out.append(tuple(0.5 * ((2 * p[1][a]) + (-p[0][a] + p[2][a]) * t + (2 * p[0][a] - 5 * p[1][a] + 4 * p[2][a] - p[3][a]) * t * t + (-p[0][a] + 3 * p[1][a] - 3 * p[2][a] + p[3][a]) * t ** 3) for a in (0, 1)))
    if not closed:
        out.append(tuple(points[-1]))
    return out


def smooth_points(points, closed):
    return catmull([tuple(p) for p in points], closed)


def _basic(spec):
    """Polygone d'une forme simple : rect, circle, ellipse, polygon (et `smooth`), line (bande de `width` cases)."""
    if "rect" in spec:
        x, y, w, h = spec["rect"]
        geom = box(x, y, x + w, y + h)
        return geom.buffer(-spec["round"]).buffer(spec["round"], join_style=1) if spec.get("round") else geom
    if "circle" in spec:
        x, y, r = spec["circle"]
        return Point(x, y).buffer(r, CIRCLE_RES)
    if "ellipse" in spec:
        x, y, rx, ry = spec["ellipse"]
        return affinity.scale(Point(x, y).buffer(1, CIRCLE_RES), rx, ry)
    if "polygon" in spec:
        pts = [tuple(p) for p in spec["polygon"]]
        if len(pts) < 3:
            raise SpecError(f"un polygone veut au moins 3 sommets : {pts}")
        return Polygon(smooth_points(pts, True) if spec.get("smooth") else pts).buffer(0)
    if "line" in spec:
        pts = [tuple(p) for p in spec["line"]]
        if len(pts) < 2 or not spec.get("width"):
            raise SpecError(f"une ligne veut au moins 2 points et une largeur `width` : {spec}")
        return LineString(smooth_points(pts, False) if spec.get("smooth", True) else pts).buffer(spec["width"] / 2, CIRCLE_RES // 4)
    raise SpecError(f"forme inconnue : {spec} (rect, circle, ellipse, polygon, line, union, subtract)")


def shape(spec):
    """Géométrie d'une forme : simple, ou composée par `union` et `subtract`, tournée par `rotate` (degrés, autour de son centre)."""
    if isinstance(spec, list):
        spec = {"polygon": spec}
    if not isinstance(spec, dict):
        raise SpecError(f"forme illisible : {spec!r}")
    if "union" in spec:
        geom = unary_union([shape(part) for part in spec["union"]])
    else:
        geom = _basic(spec)
    for part in spec.get("subtract", []):
        geom = geom.difference(shape(part))
    if spec.get("rotate"):
        geom = affinity.rotate(geom, spec["rotate"], origin="center")
    if spec.get("grow"):
        geom = geom.buffer(spec["grow"], join_style=2 if "rect" in spec else 1)
    return geom


def polygons(geom):
    return list(geom.geoms) if hasattr(geom, "geoms") else [geom] if not geom.is_empty else []


def rings(geom):
    """Tous les contours (extérieurs et intérieurs) d'une géométrie, chacun une liste de points fermée."""
    out = []
    for poly in polygons(geom):
        if poly.geom_type != "Polygon":
            continue
        out.append(list(poly.exterior.coords))
        out.extend(list(hole.coords) for hole in poly.interiors)
    return out


def line(points, closed=False, smooth=False):
    pts = [tuple(p) for p in points]
    if smooth:
        pts = smooth_points(pts, closed)
    return pts + [pts[0]] if closed and pts[0] != pts[-1] else pts


def segments(points):
    return [(points[i], points[i + 1]) for i in range(len(points) - 1) if points[i] != points[i + 1]]


def rotated_rect(x, y, length, thickness, angle):
    """Rectangle de `length` le long de la direction `angle` (degrés), centré sur (x, y)."""
    return affinity.rotate(box(x - length / 2, y - thickness / 2, x + length / 2, y + thickness / 2), angle, origin=(x, y))


def line_difference(points, cutters):
    """Parts d'une polyligne que les polygones `cutters` laissent debout, en segments."""
    if not cutters:
        return segments(points)
    kept = LineString(points).difference(unary_union(cutters))
    out = []
    for part in (kept.geoms if hasattr(kept, "geoms") else [kept]):
        if not part.is_empty:
            out.extend(segments(list(part.coords)))
    return out
