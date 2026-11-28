"""Portes et fenêtres posées dans les murs : leur trou, leur image."""
import math

from . import catalog
from .catalog import file_of
from .geometry import SpecError, rotated_rect
from .raster import load
from .sprites import place

DEFAULT_THICKNESS = 0.5
OPEN_ANGLE = 90
SIDES = ("north", "south", "west", "east")


def default_portal(kind):
    """Premier portail de ce genre (door, window, broken) de la galerie."""
    for item in catalog.textures():
        if item["kind"] == "portal" and item.get("portal") == kind:
            return item
    raise SpecError(f"aucun portail de genre {kind!r} dans la galerie")


def place_on_room(ctx, spec):
    """x, y et rotation d'un portail posé sur le bord d'une pièce rectangulaire : side north|south|east|west, pos en cases."""
    min_x, min_y, max_x, max_y = ctx.geom(spec["room"]).bounds
    side, pos = spec["side"], spec.get("pos")
    if side not in SIDES:
        raise SpecError(f"side doit valoir north, south, east ou west, pas {side!r}")
    if side in ("north", "south"):
        return (pos if pos is not None else (min_x + max_x) / 2), (min_y if side == "north" else max_y), 0
    return (min_x if side == "west" else max_x), (pos if pos is not None else (min_y + max_y) / 2), 90


def resolve_portals(ctx, specs):
    """Chaque portail du fichier devient une pose : texture, centre, rotation, trou (rect) et passage de la lumière."""
    out = []
    for spec in specs:
        item = ctx.texture(spec["texture"], ("portal",)) if spec.get("texture") else default_portal(spec.get("kind", "door"))
        x, y, rotation = place_on_room(ctx, spec) if "room" in spec else (*spec["at"], 0)
        rotation = spec.get("rotation", rotation)
        width = spec.get("width") or item["cells"]
        thickness = spec.get("thickness") or (item["aspect"] * width if item.get("portal") == "broken" else DEFAULT_THICKNESS)
        rect = rotated_rect(x, y, width, max(thickness, DEFAULT_THICKNESS) * 1.1, rotation)
        passable = bool(spec.get("open") or spec.get("light") or item.get("portal") == "broken")
        out.append({"item": item, "x": x, "y": y, "rotation": rotation, "width": width, "rect": rect, "passable": passable,
                    "flipped": spec.get("flipped", False), "open": spec.get("open", False)})
    return out


def draw_portals(ctx, canvas, portals):
    ppc = ctx.ppc
    for p in portals:
        item = p["item"]
        image = load(file_of(item))
        width_px = p["width"] * ppc
        image = image.resize((max(2, round(width_px)), max(2, round(width_px * image.height / image.width))))
        anchor = ((item.get("bandTop") or 0) + (item.get("bandBottom") or 1)) / 2
        direction = p["rotation"] + (180 if p["flipped"] else 0)
        d = math.radians(direction)
        hinge = ((p["x"] - math.cos(d) * p["width"] / 2) * ppc, (p["y"] - math.sin(d) * p["width"] / 2) * ppc)
        place(canvas, image, hinge, (0, anchor * image.height), direction - (OPEN_ANGLE if p["open"] else 0), shadow=(2, 2, ppc * 0.05, 0.35))
