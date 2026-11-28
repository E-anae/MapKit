"""Neige de la météo (`weather.snow`) : couche au sol sous les objets, givre sur toute la carte, flocons par-dessus.

`{"cover" (part du sol couverte, 0..1),"grain" (cases),"soft","color","shade" (bleu des creux et des bords),"opacity",
"in","avoid","walls" (cases : la neige s'amincit au pied des murs),"frost" (blanchit tout, objets compris, 0..1),
"flakes" (flocons par case),"flake_size" (cases),"flake_opacity","seed"}`."""
import numpy as np
from shapely.geometry import LineString
from shapely.ops import unary_union

from .geometry import line
from .particles import draw_particles
from .raster import blur, geom_mask, noise_field
from .weather import noise_mask, paint, put_rgb, region, rgb_of


def near_walls(ctx, spec, reach):
    """Masque 0..1 qui vaut 1 contre les murs des pièces et les murs libres, et s'efface à `reach` cases."""
    lines = [geom.boundary for geom in ctx.geoms.values()]
    lines += [LineString(line(w["points"], w.get("closed", False), w.get("smooth", False))) for w in spec.get("walls", [])]
    if not lines or reach <= 0:
        return 0.0
    band = unary_union(lines).buffer(reach * 0.5)
    mask = blur(geom_mask(ctx.size, band, ctx.ppc), reach * 0.5 * ctx.ppc)
    return np.asarray(mask, dtype=np.float32) / 255


def draw_snow_ground(ctx, canvas, spec):
    """Sous les objets : congères tachetées, bleutées sur les bords, plus minces au pied des murs."""
    weather = spec.get("weather") or {}
    cfg = weather.get("snow")
    if not cfg or cfg.get("cover", 0.6) <= 0:
        return
    area = region(ctx, cfg.get("in"), weather.get("avoid", []) + cfg.get("avoid", []), 0.3)
    snow = noise_mask(ctx, cfg, 3, 0.6, 0.25, seed_shift=11) * area * (1 - 0.8 * near_walls(ctx, spec, cfg.get("walls", 0.8)))
    grain = noise_field(ctx.size, 0.35 * ctx.ppc, cfg.get("seed", 1) + 19, octaves=2) * 0.5 + 0.5  # croûte, traces de vent
    opacity = cfg.get("opacity", 0.95)
    paint(canvas, cfg.get("shade", "#a9b8ce"), snow * opacity)
    paint(canvas, cfg.get("color", "#f4f7fb"), snow ** 2.5 * (0.8 + 0.2 * grain) * opacity)


def apply_frost(ctx, canvas, weather):
    """Avant la lumière : tout blanchit un peu (toits, rochers, cimes), inégalement."""
    cfg = weather.get("snow") or {}
    frost = cfg.get("frost", 0)
    if not frost:
        return
    area = region(ctx, cfg.get("in"), weather.get("avoid", []) + cfg.get("avoid", []), 0.3)
    patchy = 0.55 + 0.45 * (noise_field(ctx.size, 1.5 * ctx.ppc, cfg.get("seed", 1) + 13) * 0.5 + 0.5)
    rgb = np.asarray(canvas.convert("RGB"), dtype=np.float32)
    lum = rgb.mean(axis=2, keepdims=True)
    white = (185 + lum * 0.3) * rgb_of(cfg.get("color", "#f4f7fb"))
    amount = (frost * patchy * area)[..., None]
    put_rgb(canvas, rgb * (1 - amount) + white * amount)


def draw_flakes(ctx, canvas, weather):
    """Après la lumière : flocons ronds et flous, de tailles mêlées, en traînées s'il y a du vent."""
    cfg = weather.get("snow") or {}
    count = round(cfg.get("flakes", 0) * ctx.cols * ctx.rows)
    draw_particles(ctx, canvas, weather, cfg, count, cfg.get("flake_size", 0.06), cfg.get("color", "#f4f7fb"),
                   cfg.get("flake_opacity", 0.8), cfg.get("seed", 1) + 17)
