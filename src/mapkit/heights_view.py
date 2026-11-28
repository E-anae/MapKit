"""Vue de contrôle des hauteurs (`cli.py heights`) : la carte en gris sous des teintes d'altitude, des courbes de
niveau, les parois en magenta (hors de `elevation.avoid`), la hauteur au centre de chaque zone et un quadrillage numéroté, pour vérifier ce qui est en hauteur
avant le rendu final et placer les objets hors des parois."""
import numpy as np
from PIL import Image, ImageDraw

from .elevation import open_air
from .geometry import SpecError
from .overlay import font

# Teintes d'altitude, du plus bas au plus haut (hauteur relative 0..1).
RAMP = [(0.0, (40, 70, 140)), (0.35, (70, 150, 170)), (0.5, (110, 170, 90)), (0.7, (200, 180, 90)), (1.0, (240, 240, 235))]
FACE_COLOR = (230, 60, 200)
GRID_COLOR = (0, 0, 0, 60)


def ramp(t):
    """Couleur RGB (flottants) de chaque hauteur relative `t` (0..1)."""
    stops = np.array([s for s, _ in RAMP], dtype=np.float32)
    colors = np.array([c for _, c in RAMP], dtype=np.float32)
    return np.stack([np.interp(t, stops, colors[:, k]) for k in range(3)], axis=-1)


def tinted_map(canvas, heights, low, high):
    gray = np.asarray(canvas.convert("L"), dtype=np.float32)[..., None]
    field = heights.upsample(heights.field, low, high)
    t = (field - low) / max(high - low, 1e-6) if high > low else np.full(field.shape, 0.5, np.float32)
    mixed = gray * 0.5 + ramp(t) * 0.5
    return Image.fromarray(np.clip(mixed, 0, 255).astype(np.uint8), "RGB").convert("RGBA"), field


def contours(field, step):
    """Pixels où la hauteur franchit un multiple de `step`."""
    level = np.floor(np.round(field, 2) / step + 1e-6)
    edge = np.zeros(field.shape, dtype=bool)
    edge[1:, :] |= level[1:, :] != level[:-1, :]
    edge[:, 1:] |= level[:, 1:] != level[:, :-1]
    return edge


def overlay_marks(image, field, faces, step):
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
    rgb[contours(field, step)] = (20, 20, 20)
    rgb = rgb * (1 - faces[..., None] * 0.6) + np.array(FACE_COLOR, np.float32) * faces[..., None] * 0.6
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def grid_and_labels(ctx, image, spec):
    """Quadrillage d'une case, numéros toutes les 5 cases, hauteur réelle du sol au centre de chaque zone (une zone
    en `add` ou `max` n'a pas forcément la hauteur qu'elle déclare)."""
    draw = ImageDraw.Draw(image)
    small = font(max(9, ctx.ppc * 0.35), bold=False)
    for i in range(int(ctx.cols) + 1):
        draw.line([(i * ctx.ppc, 0), (i * ctx.ppc, image.height)], fill=GRID_COLOR)
        if i % 5 == 0:
            draw.text((i * ctx.ppc + 2, 2), str(i), fill=(255, 255, 255), font=small, stroke_width=2, stroke_fill=(0, 0, 0))
    for j in range(int(ctx.rows) + 1):
        draw.line([(0, j * ctx.ppc), (image.width, j * ctx.ppc)], fill=GRID_COLOR)
        if j % 5 == 0 and j:
            draw.text((2, j * ctx.ppc + 2), str(j), fill=(255, 255, 255), font=small, stroke_width=2, stroke_fill=(0, 0, 0))
    big = font(max(11, ctx.ppc * 0.5))
    for zone in spec["elevation"].get("zones", []):
        point = ctx.geom(zone["shape"]).representative_point()
        text = f"{round(ctx.heights.at(point.x, point.y), 1):g}"
        draw.text((point.x * ctx.ppc, point.y * ctx.ppc), text, anchor="mm", fill=(255, 255, 255), font=big, stroke_width=3, stroke_fill=(0, 0, 0))


def height_sheet(spec, ppc, step):
    """Image de contrôle des hauteurs de `spec` rendue à `ppc` pixels par case, courbes tous les `step` cases."""
    from .render import render
    if not spec.get("elevation"):
        raise SpecError("la carte n'a pas de clé `elevation` : rien à montrer")
    canvas, ctx = render(spec, ppc, False)
    heights = ctx.heights
    low, high = float(heights.field.min()), float(heights.field.max())
    image, field = tinted_map(canvas, heights, low, high)
    faces = np.clip(heights.upsample(heights.visible - heights.field, 0, 50) * 4, 0, 1)
    keep = open_air(ctx)
    faces = faces if keep is None else faces * keep
    image = overlay_marks(image, field, faces, step)
    grid_and_labels(ctx, image, spec)
    legend = f"hauteurs {low:g} à {high:g} cases, courbes tous les {step:g}, parois en magenta"
    ImageDraw.Draw(image).text((6, image.height - 6), legend, anchor="ld", fill=(255, 255, 255), font=font(max(10, ppc * 0.4), bold=False), stroke_width=2, stroke_fill=(0, 0, 0))
    return image
