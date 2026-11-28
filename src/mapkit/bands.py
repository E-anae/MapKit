"""Bandes de texture le long d'un tracé : murs, chemins, bordures de matière."""
import math

import numpy as np
from PIL import Image

from .raster import texture_image

STEP_CAP = 0.5


def band_strip(item, thickness_px, field="image", aspect=None, outward=False):
    """Bande d'une texture (la part visible, entre bandTop et bandBottom), mise à l'épaisseur voulue."""
    image = texture_image(item, field)
    top, bottom = (0.0, 1.0) if outward and field == "border" else (item.get("bandTop") or 0.0, item.get("bandBottom") or 1.0)
    band = image.crop((0, round(top * image.height), image.width, max(round(bottom * image.height), round(top * image.height) + 1)))
    if item.get("kind") == "wall":
        band = opaque_rows(band)
    scale = thickness_px / band.height
    return band.resize((max(2, round(band.width * scale)), max(2, round(thickness_px))), Image.BICUBIC)


def opaque_rows(band, threshold=8):
    """Bande réduite à ses lignes visibles : un bandTop/bandBottom trop large décentrerait le mur et ferait
    dépasser ses coins (le mur sombre de Dungeon Room Builder annonce 0.97 pour une partie visible qui finit à 0.56)."""
    alpha = np.asarray(band.getchannel("A"), dtype=np.float32).mean(axis=1)
    rows = np.flatnonzero(alpha > threshold)
    if len(rows) < 2:
        return band
    return band.crop((0, int(rows[0]), band.width, int(rows[-1]) + 1))


def _tiled_row(band, length_px, phase_px):
    row = Image.new("RGBA", (max(1, math.ceil(length_px)), band.height))
    x = -(phase_px % band.width)
    while x < row.width:
        row.paste(band, (round(x), 0))
        x += band.width
    return row


def stroke_segment(layer, band, a, b, ppc, phase_px, cap_px, offset_px=0.0, flip=False):
    """Pose la bande sur le segment a-b (cases) ; `cap_px` la prolonge aux deux bouts pour combler les coins."""
    length = math.dist(a, b) * ppc
    if length < 1:
        return
    angle = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    row = _tiled_row(band, length + 2 * cap_px, phase_px - cap_px)
    row = row.rotate(-angle + (180 if flip else 0), expand=True, resample=Image.BICUBIC)
    mid_x, mid_y = (a[0] + b[0]) / 2 * ppc, (a[1] + b[1]) / 2 * ppc
    ang = math.radians(angle)
    _paste_clipped(layer, row, mid_x + math.sin(ang) * offset_px, mid_y - math.cos(ang) * offset_px)


def _paste_clipped(layer, row, cx, cy):
    """alpha_composite qui accepte une image qui dépasse du calque."""
    x, y = round(cx - row.width / 2), round(cy - row.height / 2)
    left, top = max(0, -x), max(0, -y)
    right, bottom = min(row.width, layer.width - x), min(row.height, layer.height - y)
    if right <= left or bottom <= top:
        return
    layer.alpha_composite(row.crop((left, top, right, bottom)), (x + left, y + top))


def stroke_path(layer, band, pieces, ppc, cap_cells=0.0, outward=None):
    """Bande le long d'une suite de segments (cases) ; la répétition de la texture se poursuit d'un segment au suivant.

    `outward(a, b)` rend +1 ou -1 : le côté de (sin, -cos) du segment qui est le dehors ; la bande se pose alors
    de ce côté, son haut vers le dehors (matières et grottes)."""
    phase = 0.0
    for a, b in pieces:
        sign = outward(a, b) if outward else 0
        stroke_segment(layer, band, a, b, ppc, phase, cap_cells * ppc, sign * band.height / 2, sign < 0)
        phase += math.dist(a, b) * ppc
