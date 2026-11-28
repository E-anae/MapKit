"""Poser une image tournée sur une carte : objets, portails, pions."""
import math
from functools import lru_cache

import numpy as np
from PIL import Image

from .catalog import file_of
from .raster import hex_color, load, shadow_of

OBJECT_PX_PER_CELL = 256


def recolor(image, color):
    """Teinte d'un objet « colorable » : la part de rouge de chaque point prend `color` (comme l'éditeur)."""
    data = np.asarray(image, dtype=np.float32).copy()
    red, green, blue = (c / 255 for c in hex_color(color))
    share = np.clip(data[..., 0] - np.maximum(data[..., 1], data[..., 2]), 0, None)
    data[..., 0] += share * (red - 1)
    data[..., 1] += share * green
    data[..., 2] += share * blue
    return Image.fromarray(data.clip(0, 255).astype(np.uint8), "RGBA")


def retint(image, color, strength):
    """Teinte d'un objet peint (non colorable) : chaque point glisse vers `color`, ombres et reflets gardés autour de la
    clarté moyenne de l'objet (un arbre vert devient roux d'automne sans perdre son dessin)."""
    data = np.asarray(image, dtype=np.float32).copy()
    target = np.array(hex_color(color)[:3], dtype=np.float32)
    weights = np.array([0.299, 0.587, 0.114], dtype=np.float32)
    lum = data[..., :3] @ weights
    opaque = data[..., 3] > 128
    mean = float(lum[opaque].mean()) if opaque.any() else 128.0
    shade = lum[..., None] / max(mean, 1.0) * target  # la clarté moyenne de l'objet prend celle de `color`
    data[..., :3] = data[..., :3] * (1 - strength) + shade * strength
    return Image.fromarray(data.clip(0, 255).astype(np.uint8), "RGBA")


def rotate_about(image, pivot, angle):
    """Image tournée de `angle` degrés (sens horaire à l'écran) autour de `pivot` (px de l'image) ; rend (image, pivot dans l'image)."""
    w, h = image.size
    half = math.ceil(math.hypot(max(pivot[0], w - pivot[0]), max(pivot[1], h - pivot[1])))  # contient toute rotation
    padded = Image.new("RGBA", (2 * half, 2 * half))
    padded.paste(image, (half - round(pivot[0]), half - round(pivot[1])))
    return padded.rotate(-angle, resample=Image.BICUBIC), (half, half)


def paste_clipped(canvas, image, x, y):
    left, top = max(0, -x), max(0, -y)
    right, bottom = min(image.width, canvas.width - x), min(image.height, canvas.height - y)
    if right > left and bottom > top:
        canvas.alpha_composite(image.crop((left, top, right, bottom)), (x + left, y + top))


def place(canvas, image, world, pivot, angle, shadow=None):
    """Pose `image` pour que son `pivot` tombe sur `world` (px du canevas), tournée de `angle` degrés.

    shadow : (décalage x px, décalage y px, flou px, opacité, étirée) ou None ; une ombre étirée part de la base de
    l'objet (objet haut), sinon c'est la silhouette décalée."""
    turned, center = rotate_about(image, pivot, angle)
    x, y = round(world[0] - center[0]), round(world[1] - center[1])
    if shadow:
        dx, dy, blur_px, opacity = shadow[:4]
        pad = math.ceil(max(abs(dx), abs(dy)) + 2 * blur_px) + 1
        padded = Image.new("RGBA", (turned.width + 2 * pad, turned.height + 2 * pad))
        padded.paste(turned, (pad, pad))
        cast = shadow_of(padded, (dx, dy), blur_px, opacity, smear=len(shadow) > 4 and shadow[4])
        paste_clipped(canvas, cast, x - pad, y - pad)
    paste_clipped(canvas, turned, x, y)


@lru_cache(maxsize=512)
def reduced(path, step, color, tint=None):
    """Image d'un objet réduite au palier `step` (px de large, jamais agrandie) puis teinte : un semis
    de 200 arbres ne réduit qu'une fois chaque grande image par palier et par couleur."""
    image = load(path)
    if step < image.width:
        image = image.resize((step, max(1, round(image.height * step / image.width))), Image.LANCZOS)
    image = recolor(image, color) if color else image
    return retint(image, *tint) if tint else image


def width_step(width_px):
    """Plus petit palier (puissance de 2^(1/4)) au moins aussi large que `width_px`."""
    return max(8, math.ceil(2 ** (math.ceil(math.log2(max(width_px, 1)) * 4) / 4)))


def object_image(item, width_px, flip_x=False, flip_y=False, color=None, tint=None):
    """`tint` : (couleur, force) pour un objet peint, voir `retint`."""
    image = reduced(file_of(item), width_step(width_px), color if color and item.get("colorable") else None, tint)
    scale = width_px / image.width
    image = image.resize((max(1, round(width_px)), max(1, round(image.height * scale))), Image.BICUBIC)
    if flip_x:
        image = image.transpose(Image.FLIP_LEFT_RIGHT)
    if flip_y:
        image = image.transpose(Image.FLIP_TOP_BOTTOM)
    return image
