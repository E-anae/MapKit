# mapkit

[![CI](https://github.com/E-anae/MapKit/actions/workflows/ci.yml/badge.svg)](https://github.com/E-anae/MapKit/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

Render top-down battle and exploration maps (dungeons, taverns, caves, forests, lakes, mines) to PNG from a JSON description and a gallery of painted textures and objects. No browser, no server, no editor: write a file, run one command, look at the image, adjust.

mapkit is built for an iterative loop, by a person or by an agent: **search** the gallery, **look** at contact sheets, **write** the map, **render**, **compare**, **correct**. [GUIDE.md](GUIDE.md) explains how to make a map that actually looks good.

What it draws:

- textured ground with organic edges, mottling and tinting; bordered materials (shorelines, mounds)
- rooms with floors, textured walls, caves, doors, windows and breaches; free-standing walls; textured paths (bridges, ropes, ledges)
- procedural living wood (trunks, branches, roots that taper and merge)
- objects and scatters (forests, rubble, furniture) with layering, tinting and directional shadows
- lighting: ambient, zones, point, cone and rectangular lights stopped by walls
- weather: sun, clouds, rain and puddles, snow and frost, fog, wind, time of day, seasons, smoke plumes, ash and embers
- **elevation**: plateaus, pits and hills with slope shading, cast shadows, cliff faces seen at a slight tilt, depth haze and parallax, plus a control view to check heights

## Installation

```bash
git clone https://github.com/E-anae/MapKit.git mapkit
cd mapkit
pip install pillow numpy shapely
python3 cli.py --help       # runs straight from the checkout, nothing to install
```

Or install the package to get a `mapkit` command anywhere:

```bash
pip install -e .            # or: pip install -e ".[dev]" for tests and lint
mapkit --help
```

`python3 cli.py <command>` and `mapkit <command>` are the same thing; the map scripts in `maps/` also run from a plain checkout. Python 3.10 or newer. Dependencies: Pillow, numpy, shapely.

### The gallery

The repository ships code only, **no images**. mapkit reads a gallery folder:

```
gallery/
  textures.json   {"textures": [{"id", "kind", "name", "pack", "cells", "image", "thumb", ...}]}
  objects.json    {"objects":  [{"id", "name", "pack", "theme", "tags", "width", "height", "image", "thumb", "colorable"?}]}
  catalog.json    {"maps": [...]}      finished maps, for reference
  tokens.json     {"tokens": [...]}    not used yet
  textures/...  objects/...            the images
```

It is built from Dungeondraft asset packs, whose images stay under their authors' licenses (mostly CC BY-NC); that is why they are not published here. `kind` is one of `floor`, `wall`, `terrain`, `path`, `material`, `cave`, `portal`; `cells` is the width of one texture tile in grid cells. `tests/conftest.py` builds a tiny synthetic gallery and is a working example of the format.

mapkit looks for the gallery in this order: `$MAPKIT_GALLERY`, `./gallery`, `gallery/` at the repository root, then `../../backend/uploads/gallery` (mapkit as a submodule of dndbuilder under `scripts/mapkit`).

```bash
export MAPKIT_GALLERY=/path/to/gallery
mapkit info
```

## Quick start

```bash
mapkit search textures --kind floor stone                     # find assets
mapkit sheet objects barrel crate -o sheet.png                 # see them before choosing
mapkit render examples/dungeon.json -o dungeon.png             # render a map
mapkit render examples/relief.json -o relief.png --crop 1,5,11,5 --ppc 96   # inspect a detail
mapkit heights examples/relief.json -o heights.png             # check the elevation
```

A minimal map:

```json
{
  "size": [20, 14],
  "ppc": 64,
  "background": "NWslhRg9/grass-texture",
  "rooms": [{"id": "hall", "shape": {"rect": [3, 3, 8, 6]}, "floor": "WFWMFRDX/stone-base-texture-01-a",
             "wall": "DTJ7xyKp/walls/dungeon-room-builder-dark-thin-wall"}],
  "portals": [{"room": "hall", "side": "south", "kind": "door"}],
  "objects": [{"object": "WFWMFRDX/oak-tree-4x4-01-a", "x": 15, "y": 5, "w": 3.5}],
  "elevation": {"zones": [{"shape": {"ellipse": [15, 5, 4, 3]}, "height": 2, "slope": 3}]},
  "weather": {"time": "dusk", "wind": {"direction": 20, "strength": 0.5}}
}
```

From Python:

```python
from mapkit.render import render
from mapkit.spec import load_spec

image, ctx = render(load_spec("examples/forest.json"), ppc=48)
image.convert("RGB").save("forest.png")
```

## Commands

| Command | What it does |
|---|---|
| `mapkit info` | gallery size, texture kinds |
| `mapkit packs [name] [-o style.png]` | list packs (theme, genre, contents); with one pack and `-o`, a style board |
| `mapkit tags objects [words] [--pack]` | keyword vocabulary with counts, to pick a `--tag` |
| `mapkit search textures\|objects\|maps <words> [--kind] [--tag] [--not-tag] [--pack] [--theme] [--genre]` | find ids; all words must match |
| `mapkit sheet textures\|objects\|maps <words> [filters] -o sheet.png` | numbered contact sheet of the results |
| `mapkit render map.json -o map.png [--ppc] [--crop x,y,w,h] [--grid]` | render; `--crop` is in cells |
| `mapkit heights map.json -o heights.png [--ppc 32] [--step 1]` | elevation control view: altitude tints, contour lines, cliff faces in magenta, heights, numbered grid |

`python3 cli.py` (from a checkout) and `python -m mapkit` (installed) work too. A text query is accepted in place of an id: it is resolved to the best match and the render prints the id it chose, so you can pin it. An unknown id fails with the closest ids.

## Map format

Everything is in grid cells, origin at the top left. Top-level keys: `size` [cols, rows] (4 to 120), `ppc` (pixels per cell, default 64), `grid`, `background`, `terrain`, `materials`, `rooms`, `walls`, `portals`, `paths`, `objects`, `scatter`, `lighting`, `labels`, `wall_shadow`, `bark`, `props`, `weather`, `overlays`, `elevation`, `title`, `comment`, `seed`.

**Shapes** (wherever one is needed): `{"rect":[x,y,w,h],"round":r}`, `{"circle":[x,y,r]}`, `{"ellipse":[x,y,rx,ry]}`, `{"polygon":[[x,y],...],"smooth":true}`, `{"line":[[x,y],...],"width":w}` (a smoothed band: stream, trail), combined with `{"union":[...],"subtract":[...]}`, plus `rotate` and `grow`. A room already declared can be referenced by its `id`.

Drawing order: background and `terrain`, `materials`, paths `z` -2, `bark`, room floors, paths `z` -1, raised rooms, snow and puddles, elevation (slope shading, cast shadows, cliff faces), objects `z` < 0, walls and their shadow, portals, paths `z` >= 0, objects `z` >= 0, `overlays`, season, smoke, depth haze, frost, clouds and sun, lighting, `overlays` with `after_light`, fog and rain, snowflakes, ash and embers, grid, `labels`.

### Ground

- **terrain**: `{"texture","shape":"full"|shape,"feather","roughness","grain","opacity","tint","tint_strength","tile","scale","offset","seed","edge","mottle"}`. `roughness` > `feather` gives a crisp ragged edge (shore, scree); `feather` > `roughness` a wide soft fade. `edge` `{"color","width","opacity"}` tints the inside along the edge (water getting deeper). `mottle` `{"grain","cover","soft"}` breaks the layer into patches with smooth noise. `background` is a full terrain layer.
- **materials**: `{"texture" (kind material),"shape","border_width"}`: a fill with its painted border band drawn outward (shorelines, mounds, ledges).
- **overlays**: texture layers drawn over objects, same keys as `terrain`; `"after_light": true` draws them after lighting (embers, fireflies glow in the dark).

### Structures

- **rooms**: `{"id","shape","floor","wall","wall_width","cave","depth","depth_opacity","floor_tile","floor_scale","tint","z"}`. `floor`: a floor, terrain, material or cave texture; `wall`: a wall texture; `cave`: a cave texture (floor and thick rock wall). Walls follow the whole outline, holes included. A room without `wall` or `cave` is a crisp cut-out floor.
- **walls**: free walls `{"texture","points","closed","smooth","width"}` (low walls, palisades, parapets).
- **portals**: `{"room","side":"north|south|east|west","pos"}` (`pos`: the x or y coordinate along that side, middle by default) or `{"at":[x,y],"rotation"}`; `texture` or `kind` (`door`, `window`, `broken`), `width`, `thickness`, `open`, `flipped`, `light` (lets light through). The wall is cut there.
- **paths**: `{"texture" (kind path),"points","width","smooth","closed","z","clip","clip_grow"}`: a texture stretched along a line. `z` -2 on the ground (banks, cliff edges), -1 under raised rooms, >= 0 over walls (bridges, ropes, rails). `clip` cuts the path at room outlines.
- **bark**: procedural living wood. Each group `{"parts":[{"points","width"}],"color","dark","light","grain","outline","relief","moss":{"color","amount"},"shadow","seed"}`; `width` is a number or a list from base to tip; one point makes a round burl. Parts of a group merge, forks are carved.
- **wall_shadow**: `false` or `{"length","blur","opacity","direction"}`; replaced by the weather sun when there is one.

### Objects

- **objects**: `{"object","x","y","w" (width in cells) or "scale","rot","flip_x","flip_y","color" (colorable objects),"tint","tint_strength" (painted objects),"shadow","height","z","fixed"}`. `w` measures the whole image, empty margins included. `shadow` is a boolean or `{"offset","blur","opacity"}`; `height` (cells) stretches the shadow from the base of a tall solid object (standing stone, pillar) along the sun.
- **scatter**: `{"objects":[ids, queries or id prefixes],"in":shape|id,"avoid":[...],"inset","count"|"density","min_dist"}` or along a line `{"along":[points],"spacing","jitter","closed","smooth"}`; then `scale` [min,max], `rot` ("random" or degrees), `flip`, `color` and `tint` (a hex or a list picked at random), `tint_strength`, `shadow`, `height`, `variants`, `z`, `seed`.
- **Layers**: objects and scatters draw by increasing `z` (objects first at equal `z`, in file order); `z` < 0 goes under walls. Suggested: -2 flat on the ground (leaves, straw), -1 rugs and undergrowth, 0 furniture and rocks, 1 things placed on top, 2 hanging things (lanterns), 3 tree canopies.
- **props**: `{"scale","upto","min"}` enlarges objects at `z` >= 0 for readability, up to `upto` cells, with a minimum visible size `min`; `"fixed": true` opts out.

### Lighting

`{"ambient":"#hex","ambient_intensity":0..1,"sources":[...],"zones":[...]}`. A source is `{"x","y","radius","color","intensity","falloff","softness","shadows","shape":"circle|cone|rect","rotation","angle","width","height"}`; light is stopped by walls. A zone `{"shape" or "rooms":[ids],"ambient","ambient_intensity","feather"}` replaces the ambient inside it (daylight outside, warm glow in the rooms). Light multiplies what is below: a light on a black floor shows nothing, put a tinted glow object under it.

### Elevation

`{"base","zones":[...],"relief","cliffs","depth","parallax","avoid"}`. Heights are in cells (1 cell = 5 ft).

- **zones**: `{"shape" (shape or room id),"height","slope" (width of the slope in cells, 0 for a sheer edge),"mode","noise","grain","seed"}`, applied in order. `mode`: `set` replaces, `add` adds (a dais on a plateau), `max` raises without ever lowering (overlapping parts of one landform).
- **relief** `{"strength","altitude","direction","soft","shadows","length","blur"}`: slopes facing the sun get lighter, the others darker; high ground casts its shadow on low ground, along the weather sun.
- **cliffs** `{"tilt","min","texture","tile","color","tint","tint_strength","dark","strata","cracks","rough","rim","foot","foot_opacity","seed"}`: the map is seen slightly tilted toward the top of the image, so where the ground drops toward the bottom (south edge of a plateau, north edge of a pit) the wall shows, `tilt` cells tall per cell of drop, drawn over the low ground. The grid does not move.
- **depth** `{"ref","light","dark","haze","haze_per_cell","max_haze"}`: higher is lighter, lower is darker and hazier, objects included.
- **parallax** `{"scale","max"}`: objects standing high are slightly larger.
- **avoid**: shapes or room ids where no shading, shadow or cliff is drawn (rooms shown in cutaway, under a roof).

Each effect takes a settings object, or `false` to switch it off. Use `mapkit heights` to check the result before the final render.

### Weather

`{"sun","clouds","rain","fog","snow","wind","time","season","smoke","ash","avoid"}`, all procedural (smooth noise, no textures), each with its own `seed`. `avoid` (shapes, room ids, or `"rooms"` for all rooms) keeps interiors dry and cloud-free.

- **sun** `{"direction" (degrees, where shadows fall: 0 east, 90 south),"length" (cells of shadow per cell of height),"softness","shadows","color","intensity"}`: one direction for every shadow on the map.
- **clouds** `{"cover","grain","soft","opacity","color"}`: cloud shadows over everything, before lighting.
- **rain** `{"density","angle","length","opacity","color","splashes","wet","puddles"}`; `puddles` `{"in","avoid","cover","grain","soft","color","rim","opacity"}` are drawn under objects. `density` 0 gives wet ground and puddles only.
- **snow** `{"cover","grain","soft","color","shade","opacity","in","avoid","walls","frost","flakes","flake_size","flake_opacity"}`: drifts under objects, frost on everything, flakes on top.
- **fog**: one veil or a list `{"in","avoid","feather","cover","grain","soft","opacity","color"}`, after lighting.
- **wind** `{"direction" (degrees, where it blows to),"strength" (0..1)}`: tilts the rain (unless `rain.angle` is set), streaks flakes, ash and embers, stretches fog and clouds into banks, carries smoke.
- **time**: `"dawn"`, `"morning"`, `"noon"`, `"afternoon"`, `"dusk"` or `"night"`; fills `sun` and the lighting ambient. Keys written in the file win, one by one.
- **season**: `"spring"`, `"summer"`, `"autumn"`, `"winter"`, or `{"name","strength","grain","seed"}`; shifts greens only, fully on objects (foliage), softer on the ground (grass).
- **smoke**: one plume or a list `{"x","y","length","width","spread","direction","color","dark","shadow","opacity","seed"}`; follows the wind.
- **ash** `{"density","size","color","opacity","embers","ember_color","in","avoid","seed"}`: falling ash and glowing embers.

### Labels and grid

**labels** `{"text","x","y","size","color","pill","pill_color"}` for a game master's map. **grid** `true` or `{"color","opacity","width"}`.

## Examples

`examples/` has small maps to start from: `dungeon.json`, `tavern.json`, `forest.json`, `relief.json` (plateau, pit, hill, smoke, autumn). `maps/` holds full campaign maps built by scripts, see [maps/README.md](maps/README.md).

## Development

```bash
pip install -e ".[dev]"      # or just: pip install pytest ruff (tests find src/ by themselves)
pytest
ruff check .
```

The tests run against a synthetic gallery (`tests/conftest.py`), so they need no assets. Code comments, docstrings and CLI messages are in French.

## Known limits

- The output is an image; there is no import or export of an editor format.
- Wall end caps, double doors and stairs have no dedicated feature (use a path or an object).
- Cliff faces only show toward the bottom of the image; a north plateau edge reads through shading and shadow only.
- Elevation time grows with the largest height difference on the map.

## License

Code: MIT, see [LICENSE](LICENSE). Gallery assets are not part of this repository and keep their own licenses.
