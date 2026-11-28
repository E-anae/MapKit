"""Météo d'une carte (clé `weather`) : nuages, teinte du soleil, pluie (traits, éclaboussures, sol mouillé, flaques),
brouillard. Le soleil et ses ombres sont dans `sun.py`, la neige dans `snow.py`, le vent dans `wind.py`, l'heure dans
`daytime.py`, la saison dans `season.py`, la fumée et les cendres dans `smoke.py`.

Tout se calcule par bruit lisse, sans texture : `seed` change le tirage. `weather.avoid` (formes, ids de pièce, ou
"rooms" pour toutes les pièces) garde l'intérieur des bâtiments au sec et à l'abri des nuages."""
import math

import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import box
from shapely.ops import unary_union

from .geometry import SpecError
from .raster import blur, geom_mask, hex_color, noise_field, smoothstep_mask
from .wind import air_noise, windy_rain

KEYS = {"sun", "clouds", "rain", "fog", "snow", "avoid", "wind", "time", "season", "smoke", "ash"}
RAIN_SUPERSAMPLE = 2


def check_weather(weather):
    if not isinstance(weather, dict) or set(weather) - KEYS:
        raise SpecError(f"weather : clés admises {sorted(KEYS)}, reçu {weather!r}")


def region(ctx, shape=None, avoid=(), feather=0.0):
    """Masque 0..1 de `shape` (toute la carte sinon), moins chaque forme de `avoid` ("rooms" : toutes les pièces)."""
    geom = ctx.geom(shape) if shape else box(0, 0, ctx.cols, ctx.rows)
    for ref in avoid:
        cut = unary_union(list(ctx.geoms.values())) if ref == "rooms" else ctx.geom(ref)
        geom = geom.difference(cut)
    mask = blur(geom_mask(ctx.size, geom, ctx.ppc), feather * ctx.ppc)
    return np.asarray(mask, dtype=np.float32) / 255


def noise_mask(ctx, cfg, grain, cover, soft, seed_shift=0, weather=None):
    """Taches de bruit lisse ; avec `weather`, étirées en bancs par le vent (nuages, brouillard)."""
    grain_px, seed = cfg.get("grain", grain) * ctx.ppc, cfg.get("seed", 1) + seed_shift
    noise = air_noise(ctx, weather, grain_px, seed) if weather else noise_field(ctx.size, grain_px, seed, octaves=4)
    return smoothstep_mask(noise, cfg.get("cover", cover), cfg.get("soft", soft))


def rgb_of(color):
    return np.array(hex_color(color)[:3], dtype=np.float32) / 255


def put_rgb(canvas, rgb):
    out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    out.putalpha(canvas.getchannel("A"))
    canvas.paste(out)


def paint(canvas, color, alpha):
    """Pose une couleur unie à travers `alpha` (0..1)."""
    layer = Image.new("RGBA", canvas.size, hex_color(color)[:3] + (0,))
    layer.putalpha(Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8), "L"))
    canvas.alpha_composite(layer)


def apply_sky(ctx, canvas, weather, sun):
    """Avant la lumière : ombre des nuages `{"cover","grain" (cases),"soft","opacity","color","seed"}`, teinte chaude
    du soleil hors des nuages, assombrissement du sol mouillé (`rain.wet`, 0..1)."""
    clouds, wet = weather.get("clouds"), (weather.get("rain") or {}).get("wet", 0)
    warm = sun["intensity"] if sun else 0
    if not (clouds or wet or warm):
        return
    outside = region(ctx, avoid=weather.get("avoid", []), feather=0.4)
    rgb = np.asarray(canvas.convert("RGB"), dtype=np.float32)
    shadow = noise_mask(ctx, clouds, 12, 0.45, 0.6, weather=weather) * outside if clouds else np.zeros(outside.shape, np.float32)
    if clouds:
        strength = shadow * clouds.get("opacity", 0.35)
        rgb *= 1 - strength[..., None] * (1 - rgb_of(clouds.get("color", "#3c4658")))
    if warm:
        light = warm * (1 - shadow) * outside
        rgb *= 1 + light[..., None] * (rgb_of(sun["color"]) * 1.15 - 1)
    if wet:
        rgb *= 1 - wet * outside[..., None]
    put_rgb(canvas, rgb)


def draw_puddles(ctx, canvas, weather):
    """Flaques sous les objets : `rain.puddles` `{"cover","grain","soft","in","avoid","color","rim","opacity","seed"}`,
    eau sombre qui reflète le ciel, bord clair."""
    cfg = (weather.get("rain") or {}).get("puddles")
    if not cfg:
        return
    area = region(ctx, cfg.get("in"), weather.get("avoid", []) + cfg.get("avoid", []))
    water = noise_mask(ctx, cfg, 2.5, 0.12, 0.05, seed_shift=3) * area
    halo = np.asarray(blur(Image.fromarray((water * 255).astype(np.uint8), "L"), 0.3 * ctx.ppc), dtype=np.float32) / 255
    paint(canvas, "#1c2016", halo * 0.35)  # terre détrempée autour de l'eau
    paint(canvas, cfg.get("color", "#3f4b5a"), water * cfg.get("opacity", 0.75))
    paint(canvas, cfg.get("rim", "#c9d3de"), (water * (1 - water) * 4) ** 2 * 0.35)


def draw_fog(ctx, canvas, weather, avoid):
    """Après la lumière : un ou plusieurs voiles `{"in","feather","cover","grain","soft","opacity","color","seed"}`."""
    fogs = weather["fog"]
    for cfg in fogs if isinstance(fogs, list) else [fogs]:
        area = region(ctx, cfg.get("in"), avoid + cfg.get("avoid", []), cfg.get("feather", 1.5))
        veil = (0.35 + 0.65 * noise_mask(ctx, cfg, 7, 0.6, 0.8, seed_shift=5, weather=weather)) * area
        paint(canvas, cfg.get("color", "#c9cfd8"), veil * cfg.get("opacity", 0.45))


def rain_layer(ctx, cfg):
    """Traits de pluie et ronds d'éclaboussure, dessinés en suréchantillonné puis réduits."""
    k = RAIN_SUPERSAMPLE
    rng = np.random.default_rng(cfg.get("seed", 1))
    size = (ctx.size[0] * k, ctx.size[1] * k)
    layer = Image.new("RGBA", size, hex_color(cfg.get("color", "#d4dde8"))[:3] + (0,))
    draw = ImageDraw.Draw(layer)
    rgb, opacity = hex_color(cfg.get("color", "#d4dde8"))[:3], cfg.get("opacity", 0.35)
    angle = math.radians(cfg.get("angle", 105))
    length = cfg.get("length", 0.6) * ctx.ppc * k
    width = max(1, round(ctx.ppc * k / 45))
    cells = ctx.cols * ctx.rows
    for _ in range(round(cfg.get("density", 1.2) * cells)):
        x, y, stroke = rng.uniform(0, size[0]), rng.uniform(0, size[1]), length * rng.uniform(0.5, 1.2)
        draw.line([(x, y), (x + math.cos(angle) * stroke, y + math.sin(angle) * stroke)], fill=rgb + (int(255 * opacity * rng.uniform(0.4, 1)),), width=width)
    for _ in range(round(cfg.get("splashes", 0.25) * cells)):
        x, y, r = rng.uniform(0, size[0]), rng.uniform(0, size[1]), rng.uniform(0.03, 0.08) * ctx.ppc * k
        draw.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], outline=rgb + (int(255 * opacity * 0.8),), width=width)
    return layer.resize(ctx.size, Image.LANCZOS)


def draw_rain(ctx, canvas, cfg, avoid):
    """Après la lumière : `{"density" (traits par case),"angle","length" (cases),"opacity","color","splashes","seed"}`."""
    layer = rain_layer(ctx, cfg)
    alpha = np.asarray(layer.getchannel("A"), dtype=np.float32) * region(ctx, cfg.get("in"), avoid)
    layer.putalpha(Image.fromarray(alpha.astype(np.uint8), "L"))
    canvas.alpha_composite(layer)


def apply_air(ctx, canvas, weather):
    """Ce qui flotte au-dessus de tout, éclairé par sa propre couleur : brouillard puis pluie."""
    avoid = weather.get("avoid", [])
    if weather.get("fog"):
        draw_fog(ctx, canvas, weather, avoid)
    if weather.get("rain") and weather["rain"].get("density", 1.2) > 0:
        draw_rain(ctx, canvas, windy_rain(weather), avoid)
