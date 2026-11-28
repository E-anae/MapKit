"""Terrains, matières, pièces et murs, chemins : tout ce qui se dessine avec des textures."""
import numpy as np
from PIL import Image
from shapely.geometry import Point, box
from shapely.prepared import prep

from .bands import band_strip, stroke_path
from .geometry import line, line_difference, rings, segments
from .raster import blur, composite, direction_offset, geom_mask, hex_color, mottled, organic, shadow_of, texture_image, tile_fill

FILL_KINDS = ("floor", "terrain", "material", "cave")
WALL_WIDTH = 0.35
CAVE_WALL = 1.2


def tinted(layer, color, strength):
    """Teinte un calque : mélange de sa couleur avec `color`."""
    if not color or strength <= 0:
        return layer
    tint = Image.new("RGBA", layer.size, hex_color(color) + (255,))
    mixed = Image.blend(layer.convert("RGB"), tint.convert("RGB"), strength).convert("RGBA")
    mixed.putalpha(layer.getchannel("A"))
    return mixed


def fill_geom(ctx, canvas, geom, item, spec, mask_edge=None):
    """Remplit `geom` de la texture `item` (tuiles), avec teinte et bord organique facultatifs."""
    cells = spec.get("tile") or item["cells"]
    layer = tile_fill(ctx.size, texture_image(item), cells, ctx.ppc, offset=spec.get("offset", (0, 0)), scale=spec.get("scale", 1.0))
    layer = tinted(layer, spec.get("tint"), spec.get("tint_strength", 0.3))
    mask = geom_mask(ctx.size, geom, ctx.ppc)
    mask = organic(mask, spec.get("feather", 0) * ctx.ppc, spec.get("roughness", 0) * ctx.ppc, spec.get("grain", 3) * ctx.ppc, spec.get("seed", 1))
    if spec.get("mottle"):
        mask = mottled(mask, spec["mottle"], ctx.ppc, spec.get("seed", 1))
    composite(canvas, layer, mask, spec.get("opacity", 1.0))
    return mask


def outward_fn(geom):
    """Pour un segment : +1 si le dehors de la géométrie est du côté de (sin, -cos), -1 sinon."""
    prepared = prep(geom)

    def side(a, b):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        dx, dy = b[0] - a[0], b[1] - a[1]
        norm = (dx * dx + dy * dy) ** 0.5 or 1
        nx, ny = dy / norm, -dx / norm
        return -1 if prepared.contains(Point(mx + nx * 0.05, my + ny * 0.05)) else 1
    return side


def fill_layer(ctx, canvas, layer):
    """Une couche de texture sur sa forme (toute la carte par défaut) ; rend sa géométrie."""
    item = ctx.texture(layer["texture"], FILL_KINDS)
    geom = ctx.geom(layer["shape"]) if layer.get("shape", "full") != "full" else full_map(ctx)
    fill_geom(ctx, canvas, geom, item, layer)
    return geom


def draw_overlays(ctx, canvas, overlays, after_light):
    """Textures posées par-dessus les objets (pluie, neige, cendres, braises, lucioles), mêmes clés qu'une couche
    de `terrain` ; `"after_light": true` les pose après la lumière (ce qui luit ou flotte hors de l'ombre)."""
    for layer in overlays:
        if bool(layer.get("after_light")) == after_light:
            fill_layer(ctx, canvas, layer)


def draw_terrain(ctx, canvas, terrain):
    for layer in terrain:
        geom = fill_layer(ctx, canvas, layer)
        edge = layer.get("edge")
        if edge:  # liseré intérieur : la profondeur d'une eau, un bord de pré plus sombre
            inner_shadow(ctx, canvas, geom, edge.get("opacity", 0.4), edge.get("width", 0.8), edge.get("color", "#000000"))


def full_map(ctx):
    return box(0, 0, ctx.cols, ctx.rows)


def draw_materials(ctx, canvas, materials):
    """Matière : un remplissage bordé par sa bande, posée au dehors du contour."""
    for spec in materials:
        item = ctx.texture(spec["texture"], ("material", "terrain", "floor"))
        geom = ctx.geom(spec["shape"])
        fill_geom(ctx, canvas, geom, item, spec)
        if item.get("border"):
            width = spec.get("border_width") or min(3.0, max(0.2, item["cells"] * item["borderAspect"]))
            border = Image.new("RGBA", ctx.size)
            band = band_strip(item, round(width * ctx.ppc), field="border", outward=True)
            for ring in rings(geom):
                stroke_path(border, band, segments(ring), ctx.ppc, cap_cells=width / 2, outward=outward_fn(geom))
            canvas.alpha_composite(border)


def inner_shadow(ctx, canvas, geom, opacity, depth, color="#000000"):
    """Assombrit (ou teinte de `color`) le dedans de `geom` près de son bord : de la profondeur sans lumière dynamique."""
    inside = geom_mask(ctx.size, geom, ctx.ppc)
    edge = np.asarray(blur(Image.fromarray(255 - np.asarray(inside), "L"), depth * ctx.ppc), dtype=np.float32) / 255
    dark = (edge * np.asarray(inside, dtype=np.float32) / 255 * opacity * 2).clip(0, opacity)
    layer = Image.new("RGBA", ctx.size, hex_color(color)[:3] + (0,))
    layer.putalpha(Image.fromarray((dark * 255).astype(np.uint8), "L"))
    canvas.alpha_composite(layer)


def draw_floors(ctx, canvas, rooms):
    for room in rooms:
        ctx.geoms[room["id"]] = ctx.geom(room["shape"])
        ref = room.get("floor") or room.get("cave")
        if not ref:
            continue
        item = ctx.texture(ref, FILL_KINDS)
        fill_geom(ctx, canvas, ctx.geoms[room["id"]], item, {**room, "tile": room.get("floor_tile"), "scale": room.get("floor_scale", 1.0)})
        if room.get("depth", 0.6) > 0:
            inner_shadow(ctx, canvas, ctx.geoms[room["id"]], room.get("depth_opacity", 0.38), room.get("depth", 0.6))


def wall_pieces(ctx, points, gaps_pass):
    """Segments d'un mur que les portails ouverts laissent debout pour la lumière (ajoutés aux arrêts de lumière)."""
    ctx.occluders.extend(line_difference(points, gaps_pass))


def draw_wall_ring(ctx, layer, points, item, width, gaps_all, geom=None, field="image"):
    pieces = line_difference(points, gaps_all)
    if item["kind"] == "cave":
        band = band_strip(item, round(width * ctx.ppc), field="border", outward=True)
        stroke_path(layer, band, pieces, ctx.ppc, cap_cells=width / 2, outward=outward_fn(geom))
    else:
        stroke_path(layer, band_strip(item, round(width * ctx.ppc)), pieces, ctx.ppc, cap_cells=width / 2)


def draw_walls(ctx, canvas, rooms, walls, portals, lighting_shadow):
    """Murs des pièces et murs libres, avec un trou pour chaque portail, et leur ombre portée."""
    layer = Image.new("RGBA", ctx.size, (0, 0, 0, 0))
    gaps_all = [p["rect"] for p in portals]
    gaps_open = [p["rect"] for p in portals if p["passable"]]
    todo = []
    for room in rooms:
        ref = room.get("wall") or room.get("cave")
        if ref:
            item = ctx.texture(ref, ("wall", "cave", "path") if room.get("wall") else ("cave",))
            width = room.get("wall_width") or (CAVE_WALL if item["kind"] == "cave" else WALL_WIDTH)
            for ring in rings(ctx.geoms[room["id"]]):
                todo.append((ring, item, width, ctx.geoms[room["id"]]))
    for wall in walls:
        item = ctx.texture(wall["texture"], ("wall", "path"))
        pts = line(wall["points"], wall.get("closed", False), wall.get("smooth", False))
        todo.append((pts, item, wall.get("width") or WALL_WIDTH, None))
    for pts, item, width, geom in todo:
        draw_wall_ring(ctx, layer, pts, item, width, gaps_all, geom)
        if item["kind"] != "cave":
            wall_pieces(ctx, pts, gaps_open)
    if lighting_shadow:
        length, blur_cells, opacity, direction = lighting_shadow
        canvas.alpha_composite(shadow_of(layer, direction_offset(direction, length * ctx.ppc), blur_cells * ctx.ppc, opacity))
    canvas.alpha_composite(layer)


def draw_paths(ctx, canvas, paths):
    for spec in paths:
        item = ctx.texture(spec["texture"], ("path", "wall"))
        width = spec.get("width") or min(4.0, max(0.2, item["cells"] * item["aspect"] * ((item.get("bandBottom") or 1) - (item.get("bandTop") or 0))))
        pts = line(spec["points"], spec.get("closed", False), spec.get("smooth", True))
        layer = Image.new("RGBA", ctx.size, (0, 0, 0, 0))
        stroke_path(layer, band_strip(item, round(width * ctx.ppc)), segments(pts), ctx.ppc, cap_cells=width / 2)
        clip = spec.get("clip")
        if clip:  # "clip": ids de pièces : le chemin est coupé net aux contours de leur réunion
            from shapely.ops import unary_union
            region = unary_union([ctx.geoms[i] for i in ([clip] if isinstance(clip, str) else clip)]).buffer(spec.get("clip_grow", 0.05))
            alpha = np.asarray(layer.getchannel("A"), dtype=np.float32) * np.asarray(geom_mask(ctx.size, region, ctx.ppc), dtype=np.float32) / 255
            layer.putalpha(Image.fromarray(alpha.astype(np.uint8), "L"))
        canvas.alpha_composite(layer)
