"""Quadrillage et textes posés par-dessus la carte."""
from PIL import Image, ImageDraw, ImageFont

from .raster import hex_color


def font(size_px, bold=True):
    for name in ("DejaVuSerif-Bold.ttf" if bold else "DejaVuSerif.ttf", "DejaVuSans-Bold.ttf", "LiberationSerif-Bold.ttf"):
        try:
            return ImageFont.truetype(name, max(6, round(size_px)))
        except OSError:
            continue
    return ImageFont.load_default()


def draw_grid(ctx, canvas, grid):
    """Quadrillage d'une case : `grid` vaut true ou {color, opacity, width}."""
    spec = grid if isinstance(grid, dict) else {}
    color = hex_color(spec.get("color", "#000000"))[:3] + (round(255 * spec.get("opacity", 0.28)),)
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    width = max(1, round(spec.get("width", 0.025) * ctx.ppc))
    for i in range(int(ctx.cols) + 1):
        draw.line([(i * ctx.ppc, 0), (i * ctx.ppc, canvas.height)], fill=color, width=width)
    for j in range(int(ctx.rows) + 1):
        draw.line([(0, j * ctx.ppc), (canvas.width, j * ctx.ppc)], fill=color, width=width)
    canvas.alpha_composite(layer)


def draw_labels(ctx, canvas, labels):
    """Texte centré en (x, y) : size (hauteur des lettres, en cases), color, pill (pastille derrière), outline."""
    draw = ImageDraw.Draw(canvas)
    for spec in labels:
        f = font(spec.get("size", 0.6) * ctx.ppc)
        cx, cy = spec["x"] * ctx.ppc, spec["y"] * ctx.ppc
        box = draw.textbbox((cx, cy), spec["text"], font=f, anchor="mm")
        if spec.get("pill"):
            pad = f.size * 0.45
            draw.rounded_rectangle((box[0] - pad, box[1] - pad * 0.6, box[2] + pad, box[3] + pad * 0.6), radius=f.size, fill=hex_color(spec.get("pill_color", "#1c1a17"))[:3] + (215,))
        stroke = 0 if spec.get("pill") else max(1, round(f.size / 9))
        draw.text((cx, cy), spec["text"], font=f, anchor="mm", fill=hex_color(spec.get("color", "#f4ead0")), stroke_width=stroke, stroke_fill=(20, 16, 12))
