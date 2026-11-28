"""Vent de la météo (`weather.wind`) : `{"direction" (degrés, vers où souffle le vent : 0 est, 90 sud),"strength" (0..1)}`.

Une seule direction pour tout ce qui bouge : la pluie tombe en biais dans son sens (si `rain.angle` n'est pas donné),
les flocons, les cendres et les braises s'étirent en traînées, le brouillard et les nuages s'allongent en bancs,
la fumée part sous le vent."""
import math

import numpy as np
from PIL import Image

from .raster import direction_offset, noise_field, smeared

DEFAULT_WIND = {"direction": 20, "strength": 0.5}


def wind_of(weather):
    wind = (weather or {}).get("wind")
    return {**DEFAULT_WIND, **wind} if wind else None


def windy_rain(weather):
    """Réglages de la pluie, penchés et allongés par le vent quand la pluie ne fixe pas son angle."""
    rain, wind = dict(weather.get("rain") or {}), wind_of(weather)
    if wind and "angle" not in rain:
        rain["angle"] = wind["direction"]
        rain["length"] = rain.get("length", 0.6) * (0.6 + wind["strength"])
    return rain


def streaked_noise(size, grain_px, seed, direction, stretch, octaves=4):
    """Bruit lisse de -1 à 1 allongé de `stretch` fois dans la direction `direction` (degrés)."""
    side = int(math.hypot(*size)) + 4
    narrow = noise_field((max(2, int(side / stretch)), side), grain_px, seed, octaves=octaves)
    wide = Image.fromarray(narrow.astype(np.float32), "F").resize((side, side), Image.BICUBIC).rotate(-direction, Image.BICUBIC)
    left, top = (side - size[0]) // 2, (side - size[1]) // 2
    return np.asarray(wide.crop((left, top, left + size[0], top + size[1])), dtype=np.float32)


def air_noise(ctx, weather, grain_px, seed):
    """Bruit d'un voile (brouillard, nuages) : étiré en bancs par le vent, rond sans vent."""
    wind = wind_of(weather)
    if not wind or wind["strength"] <= 0:
        return noise_field(ctx.size, grain_px, seed, octaves=4)
    return streaked_noise(ctx.size, grain_px, seed, wind["direction"], 1 + 2.5 * wind["strength"])


def streak(alpha, ctx, weather, cells=0.35):
    """Traînée d'un calque de particules (masque 'L') dans le sens du vent, longue de `cells` cases à plein vent."""
    wind = wind_of(weather)
    if not wind or wind["strength"] <= 0:
        return alpha
    return smeared(alpha, direction_offset(wind["direction"], cells * wind["strength"] * ctx.ppc), fade=0.6)
