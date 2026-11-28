"""Fumée et cendres de la météo.

- `weather.smoke` : panache ou liste de panaches `{"x","y" (source, cases),"length" (cases),"width" (cases à la
  source),"spread" (élargissement au bout, fois la largeur),"direction" (degrés ; par défaut celle du vent, sinon 300 :
  vers le haut à droite),"color" (bouffées claires),"dark" (corps sombre dessous),"shadow" (opacité de l'ombre au
  sol),"opacity","seed"}` : cheminée, incendie, feu de camp, bûcher. Posé avant la lumière,
  qui l'assombrit la nuit et le dore près d'un feu.
- `weather.ash` : `{"density" (particules par case),"size" (cases),"color","opacity","embers" (part de braises,
  0..1),"ember_color","in","avoid","seed"}` : cendres qui tombent, braises qui luisent, après la lumière."""
import math

import numpy as np

from .elevation import shifted
from .particles import draw_particles
from .raster import noise_field
from .sun import shadow_vector
from .weather import paint
from .wind import wind_of

DEFAULT_PLUME = {"length": 6, "width": 1.4, "spread": 3.0, "color": "#d6d2cc", "dark": "#5e5955", "shadow": 0.4,
                 "opacity": 0.85, "seed": 1}
DEFAULT_ASH = {"density": 0.6, "size": 0.035, "color": "#3e3a37", "opacity": 0.7, "embers": 0.15, "ember_color": "#ff9a40", "seed": 1}


def plume_alpha(ctx, cfg, direction):
    """Densité 0..1 d'un panache sur toute la carte : gaussienne qui s'élargit et s'efface, ondulée et trouée."""
    length, width = cfg["length"], cfg["width"]
    reach = length + width * cfg["spread"]
    x0, y0 = cfg["x"] - reach, cfg["y"] - reach
    left, top = max(0, int(x0 * ctx.ppc)), max(0, int(y0 * ctx.ppc))
    right, bottom = min(ctx.size[0], int((cfg["x"] + reach) * ctx.ppc)), min(ctx.size[1], int((cfg["y"] + reach) * ctx.ppc))
    alpha = np.zeros(ctx.size[::-1], dtype=np.float32)
    if right <= left or bottom <= top:
        return alpha
    ys, xs = np.mgrid[top:bottom, left:right].astype(np.float32) / ctx.ppc
    d = math.radians(direction)
    u = (xs - cfg["x"]) * math.cos(d) + (ys - cfg["y"]) * math.sin(d)
    v = -(xs - cfg["x"]) * math.sin(d) + (ys - cfg["y"]) * math.cos(d)
    t = np.clip(u / length, 0, 1)
    v = v - np.sin(t * math.pi * 1.4 + cfg["seed"]) * width * 0.5 * t  # le panache ondule en montant
    half = width / 2 * (1 + (cfg["spread"] - 1) * t)
    body = np.exp(-1.6 * (v / half) ** 2) * (1 - t ** 1.6) * np.clip(u / (width * 0.4) + 1, 0, 1) * (u < length)
    billow = noise_field((right - left, bottom - top), width * 0.9 * ctx.ppc, cfg["seed"] + 51, octaves=3) * 0.5 + 0.5
    puffs = np.zeros_like(alpha)
    alpha[top:bottom, left:right] = body
    puffs[top:bottom, left:right] = body * np.clip(billow * 2 - 0.15, 0, 1)
    return np.clip(alpha, 0, 1), np.clip(puffs, 0, 1)


def draw_smoke(ctx, canvas, weather):
    plumes = weather.get("smoke") or []
    wind = wind_of(weather)
    for plume in plumes if isinstance(plumes, list) else [plumes]:
        cfg = {**DEFAULT_PLUME, **plume}
        direction = cfg.get("direction", wind["direction"] if wind else 300)
        if wind and "length" not in plume:
            cfg["length"] *= 0.7 + wind["strength"]
        body, puffs = plume_alpha(ctx, cfg, direction)
        dx, dy = (round(v) for v in shadow_vector(ctx.sun, 0.9, ctx.ppc))
        paint(canvas, "#000000", shifted(body, -dx, -dy, 0) * (1 - body) * cfg["shadow"])  # ombre au sol, hors du panache
        paint(canvas, cfg["dark"], body * cfg["opacity"] * 0.45)
        paint(canvas, cfg["color"], puffs * cfg["opacity"])


def draw_ash(ctx, canvas, weather):
    if not weather.get("ash"):
        return
    cfg = {**DEFAULT_ASH, **weather["ash"]}
    total = round(cfg["density"] * ctx.cols * ctx.rows)
    embers = round(total * cfg["embers"])
    draw_particles(ctx, canvas, weather, cfg, total - embers, cfg["size"], cfg["color"], cfg["opacity"], cfg["seed"] + 61)
    draw_particles(ctx, canvas, weather, cfg, embers, cfg["size"] * 0.8, cfg["ember_color"], 1.0, cfg["seed"] + 67, glow=True)
