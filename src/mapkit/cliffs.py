"""Parois vues en biais (`elevation.cliffs`) : la carte est vue un peu penchée vers le haut de l'image, donc là où le
sol descend vers le bas de l'image (bord sud d'un plateau, bord nord d'une fosse), la paroi se montre sur le sol bas,
d'autant plus haute que la marche est grande. Le plan des cases ne bouge pas : le haut de la paroi est le bord du
plateau, son pied est à `tilt` cases par case de dénivelé vers le bas de l'image.

`{"tilt" (cases de paroi montrées par case de dénivelé, 0.5),"min" (dénivelé minimal en cases pour une paroi),
"texture" (texture de roche, sinon `color`),"color","tint","tint_strength","dark" (assombrissement au pied, 0..1),
"strata" (stries horizontales, 0..1),"cracks" (fissures verticales, 0..1),"rough" (pied irrégulier, 0..1),"rim" (liseré clair au sommet, 0..1),"foot" (cases d'ombre au pied),
"foot_opacity"}`, ou false. Pas de paroi dans `elevation.avoid`. Dessiné sur le sol, sous les objets : ne pas poser d'objet du sol bas sur une paroi."""
import math

import numpy as np
from PIL import Image

from .elevation import march, open_air, shifted
from .raster import noise_field, texture_image, tile_fill
from .structures import FILL_KINDS, tinted
from .sun import DEFAULT_SUN
from .weather import paint, put_rgb, rgb_of

DEFAULT_CLIFFS = {"tilt": 0.5, "min": 0.3, "color": "#6f655a", "tint_strength": 0.4, "dark": 0.5, "strata": 0.6, "cracks": 0.5, "rough": 0.3,
                  "rim": 0.45, "foot": 0.35, "foot_opacity": 0.55}
RIM_CELLS = 0.07


def cliff_config(ctx):
    cfg = ctx.heights.cfg.get("cliffs", True) if ctx.heights else False
    if cfg is False or ctx.heights is None:
        return None
    return {**DEFAULT_CLIFFS, **(cfg if isinstance(cfg, dict) else {})}


def faces(heights, cfg):
    """(part de paroi, position du sommet (0) au pied (1), longueur de paroi en cases), à la taille du champ.
    Range aussi la hauteur montrée dans `heights.visible` : le haut d'une paroi a la hauteur du plateau."""
    covered, first, rise = march(heights, (0, -1), cfg["tilt"], threshold=cfg["min"])
    wobble = noise_field((heights.field.shape[1], 2), 1.2 * heights.px, cfg.get("seed", 1) + 29, octaves=3)[0]
    length = np.maximum(rise * cfg["tilt"] * (1 + cfg["rough"] * 0.5 * wobble), 1e-3)
    along = np.where(covered, np.clip(first / length, 0, 1), 1.0).astype(np.float32)
    heights.visible = heights.field + np.where(covered, (1 - along) * rise, 0).astype(np.float32)
    return covered.astype(np.float32), along, length.astype(np.float32)


def foot_band(heights, face, reach_cells):
    """Ombre de contact sous le pied des parois, qui s'efface à `reach_cells` cases."""
    steps = max(1, round(reach_cells * heights.px))
    band = np.zeros_like(face)
    for k in range(1, steps + 1):
        band = np.maximum(band, shifted(face, 0, -k, 0) * (1 - k / (steps + 1)))
    return band * (1 - face)


def face_layer(ctx, cfg):
    """Image RGB de la roche des parois (texture teintée, ou couleur unie)."""
    if cfg.get("texture"):
        item = ctx.texture(cfg["texture"], FILL_KINDS + ("wall",))
        layer = tile_fill(ctx.size, texture_image(item), cfg.get("tile") or item.get("cells", 4), ctx.ppc)
        layer = tinted(layer, cfg.get("tint"), cfg["tint_strength"])
        return np.asarray(layer.convert("RGB"), dtype=np.float32)
    return np.ones(ctx.size[::-1] + (3,), dtype=np.float32) * rgb_of(cfg["color"]) * 255


def stretched_noise(ctx, grain, seed, wide):
    """Bruit étiré : `wide` vrai l'allonge en largeur (stries), faux en hauteur (fissures)."""
    small = (max(2, ctx.size[0] // 8), ctx.size[1]) if wide else (ctx.size[0], max(2, ctx.size[1] // 4))
    noise = noise_field(small, grain * ctx.ppc / (1 if wide else 4), seed, octaves=3)
    return np.asarray(Image.fromarray(noise.astype(np.float32), "F").resize(ctx.size, Image.BICUBIC), dtype=np.float32)


def rock_relief(ctx, cfg):
    """Clarté de la roche : stries horizontales et fissures verticales sombres."""
    seed = cfg.get("seed", 1)
    bands = 1 + cfg["strata"] * 0.3 * stretched_noise(ctx, 0.15, seed + 23, True)
    crack = np.clip(1 - np.abs(stretched_noise(ctx, 0.6, seed + 31, False)) * 6, 0, 1)
    return bands * (1 - cfg["cracks"] * 0.55 * crack)


def draw_cliffs(ctx, canvas):
    """Parois des marches du relief, avec liseré au sommet, roche qui fonce vers le pied et ombre de contact."""
    cfg = cliff_config(ctx)
    if not cfg:
        return
    heights = ctx.heights
    face, along, length = faces(heights, cfg)
    if not face.any():
        return
    alpha = heights.upsample(face)
    keep = open_air(ctx)
    if keep is not None:
        alpha = alpha * keep
    along_big = heights.upsample(along)
    rim = np.clip(1 - along_big * heights.upsample(length, 0, 40) / RIM_CELLS, 0, 1) * cfg["rim"]
    d = math.radians((ctx.sun or DEFAULT_SUN)["direction"])
    lit = 1 + 0.25 * -math.sin(d)  # paroi tournée vers le bas de l'image : claire si le soleil vient de là
    shade = (1 - cfg["dark"] * along_big ** 0.8) * rock_relief(ctx, cfg) * lit
    rock = face_layer(ctx, cfg) * shade[..., None]
    rock = rock * (1 - rim[..., None]) + 235 * rim[..., None]
    base = np.asarray(canvas.convert("RGB"), dtype=np.float32)
    put_rgb(canvas, base * (1 - alpha[..., None]) + rock * alpha[..., None])
    foot = heights.upsample(foot_band(heights, face, cfg["foot"])) * (1 if keep is None else keep)
    paint(canvas, "#000000", foot * cfg["foot_opacity"])
