"""Objets posés sur la carte, et semis d'objets (forêts, gravats, mobilier répété)."""
import math
from functools import lru_cache

from shapely.geometry import Point
from shapely.prepared import prep

from . import catalog
from .elevation import parallax
from .geometry import SpecError, line
from .raster import load, seeded
from .sprites import OBJECT_PX_PER_CELL, object_image, place
from .sun import object_shadow

# Objets posés à plat sur le sol : sans ombre portée.
FLAT_TAGS = {"Floor", "Liquid", "Gore", "Debris", "Light", "Elements", "Spells", "Magic", "Ocean", "Vegetation"}
# Teinte d'un objet colorable (dessiné en rouge dans les packs) quand le fichier n'en donne pas.
DEFAULT_TINT = "#5b8a3c"
SHADOW_CELLS = 0.07
SHADOW_BLUR = 0.07
SHADOW_OPACITY = 0.38


def casts_shadow(item):
    return not (set(item.get("tags", [])) & FLAT_TAGS) and item.get("theme") != "effects"


@lru_cache(maxsize=4096)
def visible_share(path):
    """Plus grand côté visible de l'image (pixels assez opaques), en part de sa largeur : les marges vides ne comptent pas."""
    image = load(path)
    box = image.getchannel("A").point(lambda a: 255 if a > 32 else 0).getbbox()
    return max(box[2] - box[0], box[3] - box[1]) / image.width if box else 1.0


def readable(ctx, item, spec, width):
    """Largeur après la règle `props` de la carte : un objet posé au sol (z >= 0) grandit de `scale` sans dépasser
    `upto` cases (s'il était déjà plus grand, il ne change pas) et son plus grand côté visible fait au moins `min` cases."""
    rule = ctx.props
    if not rule or spec.get("z", 0) < 0 or spec.get("fixed"):
        return width
    share = visible_share(catalog.file_of(item))
    size = width * share
    grown = size * rule.get("scale", 1.0)
    size = grown if grown <= rule.get("upto", 3.0) else max(size, rule.get("upto", 3.0))
    return max(size, rule.get("min", 0.0)) / share


def shadow_effect(ctx, item, spec):
    """Ombre portée : `shadow` true/false (ombre courte par défaut), ou {"offset","blur","opacity"} en cases (une cime
    d'arbre jette une grande ombre douce) ; `height` (cases) étire l'ombre depuis la base d'un objet haut (menhir,
    pilier). Le soleil de la météo en donne la direction et la longueur."""
    shadow, height = spec.get("shadow"), spec.get("height")
    if shadow is False or (shadow is None and not height and not casts_shadow(item)):
        return None
    cfg = shadow if isinstance(shadow, dict) else {}
    return object_shadow(ctx.sun, cfg.get("offset", SHADOW_CELLS), cfg.get("blur", SHADOW_BLUR) * ctx.ppc,
                         cfg.get("opacity", SHADOW_OPACITY), ctx.ppc, height)


def draw_object(ctx, canvas, spec):
    """Pose un objet : x, y centre en cases ; w largeur en cases (sinon sa taille naturelle) ; scale ; rot degrés ; flip_x, flip_y ;
    color (objet colorable) ; tint et tint_strength (objet peint) ; shadow."""
    item = ctx.obj(spec["object"])
    color = spec.get("color")
    if item.get("colorable") and not color:
        color = DEFAULT_TINT
        ctx.notes.append(f"{item['id']} est colorable : teinte par défaut {DEFAULT_TINT}, ajouter `color`")
    width = readable(ctx, item, spec, spec.get("w") or item["width"] / OBJECT_PX_PER_CELL * spec.get("scale", 1.0))
    width *= parallax(ctx, spec["x"], spec["y"])
    tint = (spec["tint"], spec.get("tint_strength", 0.5)) if spec.get("tint") else None
    image = object_image(item, width * ctx.ppc, spec.get("flip_x", spec.get("flip", False)), spec.get("flip_y", False), color, tint)
    effect = shadow_effect(ctx, item, spec)
    place(canvas, image, (spec["x"] * ctx.ppc, spec["y"] * ctx.ppc), (image.width / 2, image.height / 2), spec.get("rot", 0), shadow=effect)


def along_points(spec, rng):
    pts = line(spec["along"], spec.get("closed", False), spec.get("smooth", False))
    spacing, jitter = spec.get("spacing", 1.5), spec.get("jitter", 0.0)
    out, carry = [], 0.0
    for a, b in zip(pts, pts[1:]):
        length = math.dist(a, b)
        t = carry
        while t < length:
            out.append((a[0] + (b[0] - a[0]) * t / length + rng.uniform(-jitter, jitter), a[1] + (b[1] - a[1]) * t / length + rng.uniform(-jitter, jitter)))
            t += spacing
        carry = t - length
    return out


def scatter_points(ctx, spec, rng):
    """Positions d'un semis : `count` (ou `density` par case) dans une zone `in`, ou tous les `spacing` cases le long d'une ligne `along`."""
    if "along" in spec:
        return along_points(spec, rng)
    zone = ctx.geom(spec["in"])
    if spec.get("inset"):
        zone = zone.buffer(-spec["inset"])
    avoid = [prep(ctx.geom(a)) for a in spec.get("avoid", [])]
    ready = prep(zone)
    min_x, min_y, max_x, max_y = zone.bounds
    count = spec.get("count") or round(zone.area * spec.get("density", 0.1))
    gap = spec.get("min_dist", 0.0)
    out, tries = [], 0
    while len(out) < count and tries < count * 60:
        tries += 1
        p = (rng.uniform(min_x, max_x), rng.uniform(min_y, max_y))
        if not ready.contains(Point(p)) or any(a.contains(Point(p)) for a in avoid) or any(math.dist(p, q) < gap for q in out):
            continue
        out.append(p)
    return out


def scatter_pool(spec):
    pool = []
    for ref in spec["objects"]:
        exact = catalog.by_id("objects").get(ref)
        pool += [exact["id"]] if exact else [item["id"] for item in catalog.search("objects", ref, limit=spec.get("variants", 4))]
    if not pool:
        raise SpecError(f"semis sans objet : {spec['objects']}")
    return pool


def draw_scatter(ctx, canvas, spec):
    """Semis : `objects` (identifiants ou requêtes, tirés au hasard), `scale` [min, max], `rot` 'random' ou degrés, `color` (un hex ou
    une liste tirée au hasard, pour les objets colorable), `tint` (idem, objets peints, avec `tint_strength`), `flip` (miroir au hasard),
    `height` (cases, multipliée par l'échelle tirée : ombre étirée), `seed`."""
    rng = seeded(spec.get("seed", 1))
    pool = scatter_pool(spec)
    low, high = spec.get("scale", (0.9, 1.1))
    for x, y in sorted(scatter_points(ctx, spec, rng), key=lambda p: p[1]):
        rot = rng.uniform(0, 360) if spec.get("rot", "random") == "random" else spec.get("rot", 0)
        tint = spec.get("color")
        tint = rng.choice(tint) if isinstance(tint, list) else tint
        item = {"object": rng.choice(pool), "x": x, "y": y, "scale": rng.uniform(low, high), "rot": rot, "color": tint,
                "z": spec.get("z", 0), "flip_x": bool(spec.get("flip")) and rng.random() < 0.5}
        if spec.get("tint"):
            item["tint"] = rng.choice(spec["tint"]) if isinstance(spec["tint"], list) else spec["tint"]
            item["tint_strength"] = spec.get("tint_strength", 0.5)
        if "shadow" in spec:
            item["shadow"] = spec["shadow"]
        if spec.get("height"):
            item["height"] = spec["height"] * item["scale"]
        draw_object(ctx, canvas, item)
