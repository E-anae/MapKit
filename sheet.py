"""Planches de vignettes étiquetées : voir ce qu'on choisit avant de le poser."""
from PIL import Image, ImageDraw, ImageFont

from catalog import GALLERY, file_of

CELL = 168
LABEL_LINES = 3


def _font():
    for name in ("DejaVuSans.ttf", "LiberationSans-Regular.ttf"):
        try:
            return ImageFont.truetype(name, 11)
        except OSError:
            continue
    return ImageFont.load_default()


def _thumb(item):
    for field in ("thumb", "image"):
        path = GALLERY / item[field] if item.get(field) else None
        if path and path.exists():
            return Image.open(path).convert("RGBA")
    return Image.new("RGBA", (8, 8))


def _label(item):
    """Trois lignes : rang, identifiant court, taille ou type."""
    short = item["id"].split("/", 1)[-1]
    extra = ("COLORABLE " if item.get("colorable") else "") + (item.get("portal") or item.get("kind") or item.get("type") or "")
    size = f"{item['cells']} cases" if "cells" in item else (f"{item['width']}x{item['height']}px" if "width" in item else "")
    return [short[:26], short[26:52], f"{extra} {size}".strip()[:28]]


def contact_sheet(items, columns=6):
    """Image de toutes les vignettes en grille, chacune sur un damier, avec son identifiant dessous."""
    font = _font()
    rows = max(1, -(-len(items) // columns))
    sheet = Image.new("RGB", (columns * CELL, rows * (CELL + 14 * LABEL_LINES)), (40, 40, 44))
    draw = ImageDraw.Draw(sheet)
    for rank, item in enumerate(items):
        left, top = (rank % columns) * CELL, (rank // columns) * (CELL + 14 * LABEL_LINES)
        thumb = _thumb(item)
        thumb.thumbnail((CELL - 8, CELL - 8))
        back = Image.new("RGB", (CELL - 8, CELL - 8), (120, 120, 126))
        sheet.paste(back, (left + 4, top + 4))
        sheet.paste(thumb, (left + 4 + (CELL - 8 - thumb.width) // 2, top + 4 + (CELL - 8 - thumb.height) // 2), thumb)
        draw.text((left + 4, top + 2), str(rank), fill=(255, 220, 90), font=font)
        for line, text in enumerate(_label(item)):
            draw.text((left + 4, top + CELL + line * 13), text, fill=(235, 235, 235), font=font)
    return sheet
