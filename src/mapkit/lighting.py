"""Ambiance et sources de lumière, arrêtées par les murs : calculées en tableaux, à demi-résolution."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from shapely.ops import unary_union

from .raster import blur, geom_mask, hex_color

RAYS = 720
HALF = 2  # la lumière est calculée à 1/HALF de la résolution puis agrandie : un halo n'a pas besoin de finesse


def visibility(origin, radius, occluders):
    """Polygone de ce que voit `origin` dans `radius` (cases), arrêté par les segments `occluders`."""
    angles = np.linspace(0, 2 * math.pi, RAYS, endpoint=False)
    dx, dy = np.cos(angles), np.sin(angles)
    dist = np.full(RAYS, radius, dtype=np.float64)
    ox, oy = origin
    for (ax, ay), (bx, by) in occluders:
        if min(ax, bx) > ox + radius or max(ax, bx) < ox - radius or min(ay, by) > oy + radius or max(ay, by) < oy - radius:
            continue
        ex, ey = bx - ax, by - ay
        denom = dx * ey - dy * ex
        with np.errstate(divide="ignore", invalid="ignore"):
            t = ((ax - ox) * ey - (ay - oy) * ex) / denom
            u = ((ax - ox) * dy - (ay - oy) * dx) / denom
        hit = (np.abs(denom) > 1e-9) & (t > 1e-6) & (u >= -1e-6) & (u <= 1 + 1e-6)
        dist = np.where(hit, np.minimum(dist, t), dist)
    return [(ox + dx[i] * dist[i], oy + dy[i] * dist[i]) for i in range(RAYS)]


def falloff_map(shape, xs, ys, light):
    """Intensité de 0 à 1 d'une source en chaque point : pleine jusqu'à `falloff` de sa portée, puis fondue."""
    x, y = xs - light["x"], ys - light["y"]
    kind = light.get("shape", "circle")
    radius = max(light.get("radius", 4), 0.01)
    if kind == "rect":
        w, h = light.get("width", 4), light.get("height", 4)
        r = math.radians(light.get("rotation", 0))
        u, v = x * math.cos(r) + y * math.sin(r), -x * math.sin(r) + y * math.cos(r)
        d = np.maximum(np.abs(u) / (w / 2), np.abs(v) / (h / 2))
    else:
        d = np.hypot(x, y) / radius
    if kind == "cone":
        r = math.radians(light.get("rotation", 0))
        cone = math.radians(light.get("angle", 90) / 2)
        diff = np.abs((np.arctan2(y, x) - r + math.pi) % (2 * math.pi) - math.pi)
        d = np.where(diff <= cone, d, 9.0)
    flat = light.get("falloff", 0.25)
    t = np.clip((d - flat) / max(1 - flat, 0.01), 0, 1)
    return 1 - t * t * (3 - 2 * t)


def occlusion_mask(light, ppc, occluders, shape):
    """Masque 0..1 des points que la source voit (derrière un mur : 0) ; flou selon `softness`."""
    reach = light.get("radius", 4) if light.get("shape", "circle") != "rect" else max(light.get("width", 4), light.get("height", 4))
    poly = visibility((light["x"], light["y"]), reach * 1.05, occluders)
    img = Image.new("L", (shape[1], shape[0]), 0)
    k = ppc / HALF
    ImageDraw.Draw(img).polygon([(x * k, y * k) for x, y in poly], fill=255)
    return np.asarray(img.filter(ImageFilter.GaussianBlur(max(1.0, light.get("softness", 0.3) * k))), dtype=np.float32) / 255


def ambient_of(spec):
    return np.array(hex_color(spec.get("ambient", "#ffffff"))[:3], dtype=np.float32) / 255 * spec.get("ambient_intensity", 1.0)


def zoned_ambient(ctx, lighting, shape):
    """Ambiance de base, remplacée dans chaque zone `{"shape" ou "rooms" (ids),"ambient","ambient_intensity","feather"}` :
    plein jour dehors et pénombre dans les pièces sur la même carte."""
    light_map = np.ones(shape + (3,), dtype=np.float32) * ambient_of(lighting)
    k = ctx.ppc / HALF
    for zone in lighting.get("zones", []):
        geom = unary_union([ctx.geom(r) for r in zone["rooms"]]) if "rooms" in zone else ctx.geom(zone["shape"])
        mask = blur(geom_mask((shape[1], shape[0]), geom, k), zone.get("feather", 1.0) * k)
        m = np.asarray(mask, dtype=np.float32)[..., None] / 255
        light_map = light_map * (1 - m) + ambient_of(zone) * m
    return light_map


def apply_lighting(canvas, ctx, lighting):
    """Assombrit `canvas` par l'ambiance et y ajoute chaque source (couleur, intensité, portée), murs arrêtant la lumière."""
    w, h = canvas.size
    shape = (h // HALF + 1, w // HALF + 1)
    light_map = zoned_ambient(ctx, lighting, shape)
    ys, xs = np.mgrid[0:shape[0], 0:shape[1]].astype(np.float32)
    xs, ys = xs * HALF / ctx.ppc, ys * HALF / ctx.ppc
    for light in lighting.get("sources", []):
        gain = falloff_map(shape, xs, ys, light)
        if light.get("shadows", True) and ctx.occluders:
            gain = gain * occlusion_mask(light, ctx.ppc, ctx.occluders, shape)
        color = np.array(hex_color(light.get("color", "#ffd9a0"))[:3], dtype=np.float32) / 255
        light_map += gain[..., None] * color * light.get("intensity", 1.0)
    big = Image.fromarray((np.clip(light_map, 0, 2) * 127.5).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    base = np.asarray(canvas.convert("RGB"), dtype=np.float32)
    lit = np.clip(base * (np.asarray(big, dtype=np.float32) / 127.5), 0, 255)
    out = Image.fromarray(lit.astype(np.uint8)).convert("RGBA")
    out.putalpha(canvas.getchannel("A"))
    canvas.paste(out)
