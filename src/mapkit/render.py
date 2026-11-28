"""Assemblage d'une carte : l'ordre des couches, de la plus basse à la plus haute."""
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

from .bark import draw_bark
from .cliffs import draw_cliffs
from .context import Context
from .daytime import with_time
from .elevation import build_heights, depth_shade
from .geometry import SpecError
from .lighting import apply_lighting
from .overlay import draw_grid, draw_labels
from .portals import draw_portals, resolve_portals
from .props import draw_object, draw_scatter
from .relief import draw_relief
from .season import apply_season
from .smoke import draw_ash, draw_smoke
from .snow import apply_frost, draw_flakes, draw_snow_ground
from .spec import MAX_PX, load_spec
from .structures import draw_floors, draw_materials, draw_overlays, draw_paths, draw_terrain, draw_walls
from .sun import REFERENCE_LENGTH, shade, sun_of
from .weather import apply_air, apply_sky, draw_puddles

DEFAULT_PPC = 64
DEFAULT_SHADOW = {"length": 0.3, "blur": 0.22, "opacity": 0.5, "direction": 60}


def wall_shadow(spec, sun):
    """(longueur, flou, opacité, direction) de l'ombre des murs, tournée et allongée par le soleil de la météo."""
    shadow = spec.get("wall_shadow", True)
    if not shadow:
        return None
    cfg = {**DEFAULT_SHADOW, **(shadow if isinstance(shadow, dict) else {})}
    if not sun:
        return cfg["length"], cfg["blur"], cfg["opacity"], cfg["direction"]
    blur_cells, opacity = shade(sun, cfg["blur"], cfg["opacity"])
    return cfg["length"] * sun["length"] / REFERENCE_LENGTH, blur_cells, opacity, sun["direction"]


def draw_props(ctx, canvas, spec, below):
    """Objets et semis par couche `z` croissante, sous les murs (z < 0 : feuilles, tapis) ou au-dessus (z >= 0).
    À couche égale, les objets passent avant les semis et gardent l'ordre du fichier."""
    layers = [(o.get("z", 0), 0, k, o) for k, o in enumerate(spec.get("objects", []))]
    layers += [(g.get("z", 0), 1, k, g) for k, g in enumerate(spec.get("scatter", []))]
    for z, kind, _, entry in sorted(layers, key=lambda e: e[:3]):
        if (z < 0) == below:
            (draw_scatter if kind else draw_object)(ctx, canvas, entry)


def render(spec, ppc=None, grid=None):
    """Image RGBA de la carte décrite par `spec`, et la liste des requêtes résolues."""
    spec = with_time(spec)
    ppc = ppc or spec.get("ppc") or DEFAULT_PPC
    ctx = Context(spec["size"][0], spec["size"][1], ppc, props=spec.get("props", {}), sun=sun_of(spec))
    if max(ctx.size) > MAX_PX:
        raise SpecError(f"image de {ctx.size[0]}x{ctx.size[1]} px : trop grande, baisser ppc (max {MAX_PX} px)")
    canvas = Image.new("RGBA", ctx.size, (24, 22, 20, 255))
    terrain = ([{"texture": spec["background"], "shape": "full"}] if spec.get("background") else []) + spec.get("terrain", [])
    draw_terrain(ctx, canvas, terrain)
    draw_materials(ctx, canvas, spec.get("materials", []))
    paths = spec.get("paths", [])
    draw_paths(ctx, canvas, [p for p in paths if p.get("z", 0) <= -2])  # au sol : berges, ruisseaux, sous le bois
    draw_bark(ctx, canvas, spec.get("bark", []))
    rooms = spec.get("rooms", [])
    base_rooms = [r for r in rooms if r.get("z", 0) <= 0]
    top_rooms = [r for r in rooms if r.get("z", 0) > 0]
    draw_floors(ctx, canvas, base_rooms)
    draw_paths(ctx, canvas, [p for p in paths if -2 < p.get("z", 0) < 0])  # sous les pièces surélevées
    draw_floors(ctx, canvas, top_rooms)  # pièce "z" > 0 : sol et murs par-dessus les chemins z < 0
    portals = resolve_portals(ctx, spec.get("portals", []))
    weather = spec.get("weather") or {}
    draw_snow_ground(ctx, canvas, spec)
    draw_puddles(ctx, canvas, weather)
    if build_heights(ctx, spec):
        draw_relief(ctx, canvas)
        draw_cliffs(ctx, canvas)
    ground = np.asarray(canvas.convert("RGB"), dtype=np.float32) if weather.get("season") else None
    draw_props(ctx, canvas, spec, below=True)
    draw_walls(ctx, canvas, base_rooms, spec.get("walls", []), portals, wall_shadow(spec, ctx.sun))
    if top_rooms:
        draw_walls(ctx, canvas, top_rooms, [], portals, wall_shadow(spec, ctx.sun))
    draw_portals(ctx, canvas, portals)
    draw_paths(ctx, canvas, [p for p in paths if p.get("z", 0) >= 0])
    draw_props(ctx, canvas, spec, below=False)
    draw_overlays(ctx, canvas, spec.get("overlays", []), after_light=False)
    apply_season(ctx, canvas, weather, ground)
    draw_smoke(ctx, canvas, weather)
    depth_shade(ctx, canvas)
    apply_frost(ctx, canvas, weather)
    apply_sky(ctx, canvas, weather, ctx.sun)
    if spec.get("lighting"):
        apply_lighting(canvas, ctx, spec["lighting"])
    draw_overlays(ctx, canvas, spec.get("overlays", []), after_light=True)
    apply_air(ctx, canvas, weather)
    draw_flakes(ctx, canvas, weather)
    draw_ash(ctx, canvas, weather)
    show_grid = grid if grid is not None else spec.get("grid")
    if show_grid:
        draw_grid(ctx, canvas, show_grid)
    draw_labels(ctx, canvas, spec.get("labels", []))
    return canvas, ctx


def render_file(spec_path, output, ppc=None, crop=None, grid=None):
    started = time.time()
    spec = load_spec(spec_path)
    image, ctx = render(spec, ppc, True if grid else None)
    if crop:
        x, y, w, h = (float(v) for v in crop.split(","))
        image = image.crop((round(x * ctx.ppc), round(y * ctx.ppc), round((x + w) * ctx.ppc), round((y + h) * ctx.ppc)))
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(output)
    for note in dict.fromkeys(ctx.notes):
        print(f"requête résolue : {note}", file=sys.stderr)
    print(f"{output} : {image.width}x{image.height}px ({ctx.cols:g}x{ctx.rows:g} cases à {ctx.ppc}px) en {time.time() - started:.1f}s")
