"""Saison (`weather.season`) : les verts de la carte (herbe, feuillage, mousse) changent de teinte, objets compris.

`"spring"` (vert tendre), `"summer"` (vert profond), `"autumn"` (roux, or et rouge mêlés par taches), `"winter"`
(verts éteints, herbe sèche), ou `{"name","strength" (0..1),"grain" (cases, taille des taches d'automne),"seed"}`.
Seuls les pixels verts changent : la pierre, le bois, l'eau et les intérieurs (`weather.avoid`) gardent leur couleur.
Les objets (feuillage) prennent la saison pleine, le sol une version adoucie. Posé avant la lumière : la teinte du soir
s'y ajoute."""
import numpy as np

from .geometry import SpecError
from .raster import noise_field
from .weather import put_rgb, region

# (teintes visées en degrés, mêlées par taches ; facteur de saturation ; facteur de clarté), pour les objets
# (feuillage) puis pour le sol (herbe) : l'herbe d'automne jaunit, elle ne rougit pas comme les feuilles.
SEASONS = {
    "spring": (((92,), 1.15, 1.05), ((95,), 1.1, 1.04)),
    "summer": (((112,), 1.05, 0.96), ((105,), 1.0, 0.97)),
    "autumn": (((32, 14, 46), 1.25, 1.0), ((62, 50, 72), 0.9, 0.98)),
    "winter": (((48,), 0.4, 0.95), ((52,), 0.35, 0.95)),
}
# Écart de chromaticité (couleur divisée par sa somme) au-delà duquel un pixel est tenu pour couvert par un objet :
# une ombre portée assombrit sans changer la chromaticité, elle reste du sol.
CHANGED = 0.03
GREEN = (55, 175)  # teintes (degrés) tenues pour du vert


def hsv(rgb):
    """Teinte (degrés), saturation, valeur (0..1) de pixels RGB 0..255."""
    rgb = rgb / 255
    high, low = rgb.max(axis=-1), rgb.min(axis=-1)
    span = np.maximum(high - low, 1e-6)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    hue = np.where(high == r, (g - b) / span % 6, np.where(high == g, (b - r) / span + 2, (r - g) / span + 4)) * 60
    return hue, np.where(high > 0, (high - low) / np.maximum(high, 1e-6), 0), high


def rgb_of_hsv(hue, sat, val):
    """Pixels RGB 0..255 d'une teinte (degrés), saturation et valeur (0..1)."""
    h = (hue % 360) / 60
    c = val * sat
    x = c * (1 - np.abs(h % 2 - 1))
    zero = np.zeros_like(h)
    sector = np.floor(h).astype(int) % 6
    table = [(c, x, zero), (x, c, zero), (zero, c, x), (zero, x, c), (x, zero, c), (c, zero, x)]
    out = np.zeros(h.shape + (3,), dtype=np.float32)
    for k, (r, g, b) in enumerate(table):
        pick = sector == k
        out[pick] = np.stack([r[pick], g[pick], b[pick]], axis=-1)
    return (out + (val - c)[..., None]) * 255


def target_hue(ctx, cfg, hues):
    """Teinte visée en chaque point : une seule, ou plusieurs mêlées par taches de bruit (feuilles d'automne)."""
    if len(hues) == 1:
        return np.float32(hues[0])
    noise = noise_field(ctx.size, cfg.get("grain", 2.5) * ctx.ppc, cfg.get("seed", 1) + 41, octaves=3) * 0.5 + 0.5
    return np.interp(noise, np.linspace(0, 1, len(hues)), hues).astype(np.float32)


def chroma(rgb):
    return rgb / np.maximum(rgb.sum(axis=-1, keepdims=True), 30)


def graded(ctx, cfg, rgb, weight, grade):
    hues, sat_gain, val_gain = grade
    hue, sat, val = hsv(rgb)
    green = np.clip((hue - GREEN[0]) / 15, 0, 1) * np.clip((GREEN[1] - hue) / 15, 0, 1) * np.clip((sat - 0.08) / 0.12, 0, 1)
    w = green * weight
    return rgb_of_hsv(hue + (target_hue(ctx, cfg, hues) - hue) * w, np.clip(sat * (1 + (sat_gain - 1) * w), 0, 1),
                      np.clip(val * (1 + (val_gain - 1) * w), 0, 1))


def apply_season(ctx, canvas, weather, ground):
    """`ground` : image RGB (tableau) du sol avant les objets ; ce qui a changé depuis est un objet."""
    season = weather.get("season")
    if not season:
        return
    cfg = season if isinstance(season, dict) else {"name": season}
    if cfg.get("name") not in SEASONS:
        raise SpecError(f"weather.season : une de {sorted(SEASONS)}, reçu {cfg.get('name')!r}")
    foliage, soil = SEASONS[cfg["name"]]
    rgb = np.asarray(canvas.convert("RGB"), dtype=np.float32)
    weight = cfg.get("strength", 0.85) * region(ctx, avoid=weather.get("avoid", []), feather=0.3)
    on_object = np.clip(np.abs(chroma(rgb) - chroma(ground)).max(axis=-1) / CHANGED - 0.5, 0, 1)[..., None]
    put_rgb(canvas, graded(ctx, cfg, rgb, weight, foliage) * on_object + graded(ctx, cfg, rgb, weight, soil) * (1 - on_object))
