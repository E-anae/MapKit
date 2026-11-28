"""Particules qui flottent au-dessus de tout (flocons, cendres, braises) : ronds flous de tailles mêlées, étirés par le
vent, posés après la lumière."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .raster import hex_color
from .weather import region
from .wind import streak

SUPERSAMPLE = 2


def particle_alpha(ctx, count, size_cells, opacity, seed):
    """Masque 'L' de `count` ronds flous, de taille `size_cells` (cases) à ±40 %."""
    rng = np.random.default_rng(seed)
    k = SUPERSAMPLE
    big = (ctx.size[0] * k, ctx.size[1] * k)
    mask = Image.new("L", big, 0)
    draw = ImageDraw.Draw(mask)
    base = size_cells * ctx.ppc * k
    for _ in range(count):
        x, y, r = rng.uniform(0, big[0]), rng.uniform(0, big[1]), base * rng.uniform(0.4, 1.4)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=int(255 * opacity * rng.uniform(0.5, 1)))
    return mask.filter(ImageFilter.GaussianBlur(max(1.0, base * 0.35))).resize(ctx.size, Image.LANCZOS)


def draw_particles(ctx, canvas, weather, cfg, count, size, color, opacity, seed, glow=False):
    """Pose les particules dans la zone `cfg.in` moins les `avoid` de la météo ; `glow` les ajoute en lumière (braises)."""
    if count <= 0:
        return
    alpha = streak(particle_alpha(ctx, count, size, opacity, seed), ctx, weather)
    area = region(ctx, cfg.get("in"), weather.get("avoid", []) + cfg.get("avoid", []))
    alpha = np.asarray(alpha, dtype=np.float32) / 255 * area
    rgb = np.array(hex_color(color)[:3], dtype=np.float32)
    if glow:
        base = np.asarray(canvas.convert("RGB"), dtype=np.float32)
        lit = np.clip(base + alpha[..., None] * rgb * 1.4, 0, 255)
        out = Image.fromarray(lit.astype(np.uint8), "RGB").convert("RGBA")
        out.putalpha(canvas.getchannel("A"))
        canvas.paste(out)
        return
    layer = Image.new("RGBA", ctx.size, tuple(int(c) for c in rgb) + (0,))
    layer.putalpha(Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8), "L"))
    canvas.alpha_composite(layer)
