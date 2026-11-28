"""Ombrage du relief (`elevation.relief`) : les pentes tournées vers la lumière s'éclairent, les autres s'assombrissent,
et ce qui est haut jette son ombre sur ce qui est bas, dans le sens du soleil de la météo.

`{"strength" (0..1, force de l'ombrage des pentes),"altitude" (degrés du soleil au-dessus de l'horizon),"direction"
(degrés, où tombent les ombres ; par défaut celle du soleil),"soft" (cases : arrondit les arêtes),"shadows" (opacité
de l'ombre portée du relief, 0 pour l'éteindre),"length" (cases d'ombre par case de hauteur ; par défaut celle du
soleil),"blur" (cases)}`, ou false. Rien dans `elevation.avoid`. Dessiné sur le sol, sous les objets."""
import math

import numpy as np
from PIL import Image, ImageFilter

from .elevation import blur_array, march, open_air
from .sun import DEFAULT_SUN
from .weather import put_rgb

DEFAULT_RELIEF = {"strength": 0.55, "altitude": 40, "soft": 0.05, "shadows": 0.45, "blur": 0.15}


def relief_config(ctx):
    cfg = ctx.heights.cfg.get("relief") if ctx.heights else False
    if cfg is False or ctx.heights is None:
        return None
    sun = ctx.sun or DEFAULT_SUN
    cfg = {**DEFAULT_RELIEF, **(cfg if isinstance(cfg, dict) else {})}
    cfg.setdefault("direction", sun["direction"])
    cfg.setdefault("length", max(sun["length"], 0.6))
    return cfg


def slope_light(heights, cfg):
    """Facteur de clarté de chaque point du champ selon l'orientation de sa pente (1 sur le plat)."""
    field = heights.field
    if cfg["soft"] > 0:
        field = blur_array(field, cfg["soft"] * heights.px)
    gy, gx = np.gradient(field)
    gx, gy = gx * heights.px, gy * heights.px  # hauteur gagnée par case
    d, alt = math.radians(cfg["direction"]), math.radians(cfg["altitude"])
    lx, ly, lz = -math.cos(d) * math.cos(alt), -math.sin(d) * math.cos(alt), math.sin(alt)
    shade = (-gx * lx - gy * ly + lz) / np.sqrt(gx * gx + gy * gy + 1)
    return np.clip(1 + cfg["strength"] * (shade - lz) / lz, 0.3, 1.6)


def cast_shadow(heights, cfg):
    """Part 0..1 de l'ombre portée du relief en chaque point du champ."""
    if cfg["shadows"] <= 0:
        return np.zeros(heights.field.shape, dtype=np.float32)
    d = math.radians(cfg["direction"])
    covered, _, _ = march(heights, (-math.cos(d), -math.sin(d)), cfg["length"], threshold=0.1)
    mask = Image.fromarray((covered * 255).astype(np.uint8), "L")
    mask = mask.filter(ImageFilter.GaussianBlur(max(0.5, cfg["blur"] * heights.px)))
    return np.asarray(mask, dtype=np.float32) / 255 * cfg["shadows"]


def draw_relief(ctx, canvas):
    """Ombrage des pentes et ombre portée du relief, posés sur le sol avant les objets."""
    cfg = relief_config(ctx)
    if not cfg:
        return
    heights = ctx.heights
    factor = slope_light(heights, cfg) * (1 - cast_shadow(heights, cfg))
    big = heights.upsample(factor, 0, 2)
    keep = open_air(ctx)
    if keep is not None:
        big = 1 + (big - 1) * keep
    put_rgb(canvas, np.asarray(canvas.convert("RGB"), dtype=np.float32) * big[..., None])
