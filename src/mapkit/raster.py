"""Images : chargement en cache, remplissage par tuiles, masques de polygones, bruit."""
import math
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .catalog import file_of
from .geometry import polygons

SUPERSAMPLE = 2


@lru_cache(maxsize=256)
def load(path):
    return Image.open(path).convert("RGBA")


def texture_image(item, field="image"):
    return load(file_of(item, field))


def tile_fill(size, texture, cells, ppc, offset=(0, 0), scale=1.0):
    """Image `size` couverte par `texture` répétée, `cells` cases de large, rognée à partir de `offset` (cases)."""
    tile_w = max(2, round(cells * ppc * scale))
    tile_h = max(2, round(tile_w * texture.height / texture.width))
    tile = texture.resize((tile_w, tile_h), Image.LANCZOS if tile_w < texture.width else Image.BICUBIC)
    ox, oy = round(offset[0] * ppc) % tile_w, round(offset[1] * ppc) % tile_h
    out = Image.new("RGBA", size)
    for y in range(-oy, size[1], tile_h):
        for x in range(-ox, size[0], tile_w):
            out.paste(tile, (x, y))
    return out


def geom_mask(size, geom, ppc):
    """Masque 'L' (255 dedans) d'une géométrie en cases, lissé par suréchantillonnage."""
    big = Image.new("L", (size[0] * SUPERSAMPLE, size[1] * SUPERSAMPLE), 0)
    draw = ImageDraw.Draw(big)
    k = ppc * SUPERSAMPLE
    for poly in polygons(geom):
        if poly.geom_type != "Polygon" or poly.is_empty:
            continue
        draw.polygon([(x * k, y * k) for x, y in poly.exterior.coords], fill=255)
        for hole in poly.interiors:
            draw.polygon([(x * k, y * k) for x, y in hole.coords], fill=0)
    return big.resize(size, Image.LANCZOS)


def blur(mask, radius):
    return mask.filter(ImageFilter.GaussianBlur(radius)) if radius > 0.3 else mask


def noise_field(size, grain, seed, octaves=3):
    """Bruit lisse de -1 à 1, `grain` en pixels pour la plus grosse ondulation."""
    rng = np.random.default_rng(seed)
    total = np.zeros((size[1], size[0]), dtype=np.float32)
    amp, weight = 1.0, 0.0
    for octave in range(octaves):
        g = max(2.0, grain / (2 ** octave))
        small = rng.random((max(2, int(size[1] / g) + 2), max(2, int(size[0] / g) + 2))).astype(np.float32)
        img = Image.fromarray(small, mode="F").resize((int(small.shape[1] * g), int(small.shape[0] * g)), Image.BICUBIC)
        total += (np.asarray(img)[: size[1], : size[0]] * 2 - 1) * amp
        weight += amp
        amp *= 0.5
    return total / weight


def organic(mask, feather_px, rough_px, grain_px, seed):
    """Bord de masque adouci (`feather_px`) et déformé par un bruit (`rough_px`, amplitude) : un bord naturel."""
    if feather_px <= 0.3 and rough_px <= 0:
        return mask
    soft = np.asarray(blur(mask, max(feather_px, rough_px, 1.0)), dtype=np.float32) / 255
    if rough_px > 0:
        soft = soft + noise_field(mask.size, grain_px, seed) * 0.5 * min(1.0, rough_px / max(feather_px, 1.0))
        gain = 1.0 + 6 * max(0.0, 1 - feather_px / max(rough_px, 1.0))
        soft = np.clip((soft - 0.5) * gain + 0.5, 0, 1)
    return Image.fromarray((soft * 255).astype(np.uint8), "L")


def mottled(mask, spec, ppc, seed):
    """Masque troué par un bruit lisse : `{"grain" (cases), "cover" (part couverte, 0..1), "soft" (0..1)}`. Une couche
    tachetée (herbe sèche au soleil, mousse à l'ombre) rompt l'aplat d'un grand sol sans formes à dessiner."""
    noise = noise_field(mask.size, spec.get("grain", 6) * ppc, seed + 7) * 0.5 + 0.5
    edge = 1 - spec.get("cover", 0.5)
    soft = max(spec.get("soft", 0.3) * 0.5, 0.01)
    keep = np.clip((noise - edge + soft) / (2 * soft), 0, 1)
    return Image.fromarray((np.asarray(mask, dtype=np.float32) * keep).astype(np.uint8), "L")


def composite(base, layer, mask=None, opacity=1.0):
    """`layer` posé sur `base` (RGBA, même taille) à travers `mask` et l'opacité."""
    alpha = layer.getchannel("A")
    if mask is not None:
        alpha = Image.fromarray((np.asarray(alpha, dtype=np.float32) * np.asarray(mask, dtype=np.float32) / 255).astype(np.uint8), "L")
    if opacity < 1:
        alpha = alpha.point(lambda v: int(v * opacity))
    layer = layer.copy()
    layer.putalpha(alpha)
    base.alpha_composite(layer)


def hex_color(text, default=(255, 255, 255)):
    text = (text or "").lstrip("#")
    if len(text) == 3:
        text = "".join(c * 2 for c in text)
    if len(text) not in (6, 8):
        return default
    return tuple(int(text[i:i + 2], 16) for i in range(0, len(text), 2))


def shadow_of(layer, offset_px, blur_px, opacity, color=(0, 0, 0), smear=False):
    """Ombre portée de l'opacité d'un calque RGBA : un calque noir flou, décalé ; `smear` l'étire de la base jusqu'au
    décalage, comme l'ombre d'un objet haut (menhir, pilier) sous un soleil bas."""
    alpha = layer.getchannel("A")
    if smear:
        alpha, offset_px = smeared(alpha, offset_px), (0, 0)
    alpha = alpha.filter(ImageFilter.GaussianBlur(blur_px)).point(lambda v: int(v * opacity))
    out = Image.new("RGBA", layer.size, color + (0,))
    out.putalpha(alpha)
    return out.transform(layer.size, Image.AFFINE, (1, 0, -offset_px[0], 0, 1, -offset_px[1]))


def smeared(alpha, vector, fade=0.3):
    """Silhouette `alpha` traînée le long de `vector` (px), un peu plus claire vers le bout de l'ombre."""
    steps = max(1, min(48, math.ceil(math.hypot(*vector) / 2)))
    out = np.asarray(alpha, dtype=np.float32)
    for k in range(1, steps + 1):
        t = k / steps
        moved = alpha.transform(alpha.size, Image.AFFINE, (1, 0, -vector[0] * t, 0, 1, -vector[1] * t))
        out = np.maximum(out, np.asarray(moved, dtype=np.float32) * (1 - fade * t))
    return Image.fromarray(out.astype(np.uint8), "L")


def smoothstep_mask(noise, cover, soft):
    """Part d'un bruit gardée, rendue de 0 à 1 : `cover` (0..1) est la part de la surface couverte, `soft` (0..1)
    la largeur du fondu au bord."""
    sample = noise[::7, ::7]
    edge = float(np.quantile(sample, 1 - min(max(cover, 0.0), 1.0)))
    spread = max(soft, 0.01) * float(sample.std()) + 1e-6
    t = np.clip((noise - edge) / spread + 0.5, 0, 1)
    return t * t * (3 - 2 * t)


def direction_offset(degrees, length_px):
    r = math.radians(degrees)
    return math.cos(r) * length_px, math.sin(r) * length_px


def seeded(seed):
    return random.Random(seed)
