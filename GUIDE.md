# Guide: making a good-looking map with mapkit

The [README](README.md) describes every key of the map format. This guide is about method: how to use those keys so the result is at least as good as the reference you are working from. Commands run from the repository root with a gallery available (`MAPKIT_GALLERY`). They are written `mapkit <command>`; without installing the package, type `python3 cli.py <command>` instead.

Keep a map as a script `maps/<name>.py` that writes `<name>.json` (model: `maps/cromlech_serrebourg.py`), then `mapkit render`. Describe the script in [maps/README.md](maps/README.md).

## 1. Start from a reference, not from an idea

A sketch is not a plan to interpret: it is the visual target. What is on the sketch (shapes, contrast, colours, sizes) must be on the map, done better.

- **Measure the sketch**: its size in pixels divided by pixels per cell gives `size` (campaign notes often say "1 cell = 70 px": `ppc` 70). Draw a grid on it to read every element in cells:
  ```bash
  python3 -c "from PIL import Image,ImageDraw;im=Image.open('sketch.jpg').convert('RGB');d=ImageDraw.Draw(im);p=70
  [d.line([(x,0),(x,im.height)],fill=(255,0,0)) for x in range(0,im.width,p*5)];[d.line([(0,y),(im.width,y)],fill=(255,0,0)) for y in range(0,im.height,p*5)];im.thumbnail((1600,1600));im.save('grid.jpg')"
  ```
  (one line every 5 cells). Then list each element: position, size in cells, material, colour.
- **Sample the palette** of the sketch (ground, water, rock, vegetation) and use it for `tint`:
  ```bash
  python3 -c "from PIL import Image;im=Image.open('sketch.jpg').convert('RGB');x,y,w,h=0,0,300,300;print('#%02x%02x%02x'%im.crop((x,y,x+w,y+h)).resize((1,1),Image.BOX).getpixel((0,0)))"
  ```
- **Without a sketch**, look at finished maps of the same kind in the gallery: `mapkit search maps <word>`, then `mapkit sheet maps <word> -o ref.png`. They show the object density, edges and light to aim for.

## 2. Working loop

1. **Pick a family**: `mapkit packs <word>` lists packs (theme, genre, textures by kind, objects); `mapkit packs "Exact Name" -o style.png` shows a floor, walls, doors and objects of one pack. A pack with floor, wall and objects gives a coherent map; complete it afterwards. WFW (`WFWMFRDX/`) and Natural Walls and Cliffs (`H0qJGoEK/`) go together and cover most outdoor maps.
2. **Search**: `mapkit tags objects [words] [--pack name]` gives the keyword vocabulary; `mapkit search objects --tag tables --tag wooden --not-tag broken` filters (whole words, plurals accepted). Query words search the name, the pack and the keywords, and all of them must match. Textures: `mapkit search textures <word> --kind floor|wall|terrain|path|material|cave|portal`.
3. **Look before choosing**: `mapkit sheet objects|textures <word> [--pack] [--tag] -o sheet.png`, then read the sheet. Choose by sight, never by name: a `boulder` can be a smooth cartoon ball, a `crystal` a red gem, a `stump` a burnt one.
4. **Try a doubtful material or setting on a small map** (20x12 cells, `ppc` 48, renders in about 3 s) before using it on the big one.
5. **Write the script**, run it, render: `mapkit render maps/x.json -o maps/x.png`. A map with `elevation` is checked first with `mapkit heights maps/x.json -o heights.png`: altitude tints, contour lines, cliff faces in magenta, heights and a numbered grid. Read that view before the final render: is what should be high actually high, and is no low-ground object sitting on a cliff face?
6. **Compare side by side with the reference**, at the same framing:
   ```bash
   python3 -c "from PIL import Image;a=Image.open('sketch.jpg').convert('RGB');b=Image.open('maps/x.png').convert('RGB').resize(a.size);c=Image.new('RGB',(a.width*2,a.height));c.paste(a);c.paste(b,(a.width,0));c.thumbnail((2400,2400));c.save('side.jpg')"
   ```
   For each element, note what the reference does better (contrast, crisp edges, size, colour). Then look at details at full resolution: `mapkit render ... --crop x,y,w,h` (in cells).
7. Fix and repeat **until the map no longer loses the comparison**, at least three passes. Do not ship a map that the reference still beats on something visible.

A text query is accepted instead of an id, but the render prints the id it picked: copy it into the file.

## 3. What mapkit does, and when to use it

### Ground (`background`, `terrain`)

- **Texture scale**: `tile` (tile width in cells, otherwise the catalogue's), `scale` (multiplier), `offset` [x, y]. A texture whose repetition or cells show (water `water-01-a`, tiles) is fixed here: look at a full-resolution crop.
- **Edge**: `feather` (fade, cells), `roughness` (noise amplitude, cells), `grain` (noise size). The edge is only firmed up when `roughness` exceeds `feather`: `roughness` > `feather` gives a crisp ragged edge (shore, scree, grass biting into dirt); `feather` > `roughness` gives a wide milky fade that reads as mist. For a readable edge: `feather` 0.2 to 0.5, `roughness` 0.8 to 2.
- **Patches without drawing shapes**: `mottle` `{"grain","cover","soft"}` (grass, moss, gravel, dirt in patches). A large ground is never flat: 3 or 4 mottled layers.
- **Depth**: `edge` `{"color","width","opacity"}` tints the inside along the edge (water darkening offshore, a pond, a ditch).
- A `line` shape with `width` is a smooth band (dirt trail, stream, long cast shadow).

### Bordered materials (`materials`)

A `material` texture is a fill plus its border band drawn outward (`border_width`). The most useful: painted shores `vNMdoonO/materials/ocean-{calm,rough,storm,nighttime,tropical}-{dirt,grass,rivulet}-edge-*` (water and shore in one piece, much nicer than terrain water with a blurred edge), mounds `H0qJGoEK/materials/texture-grass-b-mound-*`, dirt ledges `texture-dirt-*-dirt-ledge`, water `texture-water-*`. Trap: on a small closed shape (a circle under 8 cells) the band comes loose from the fill and leaves a visible ring of background; keep materials for large soft shapes (shores, lake banks) and test on a small map.

### Rooms, walls, caves (`rooms`, `walls`, `portals`)

- A pit or chasm is carved with a room `depth` of 2 to 3 and `depth_opacity` 0.8. A room without `wall` or `cave` is a crisp cut-out floor (ruin paving, chasm), drawn in list order: a later room covers an earlier one.
- A thick wall (`wall_width` 0.8 to 1.4) of large stones reads better than a thin line for a tower or rampart seen from above.
- `light` on a portal: closed but lets light through (a window); `open`: open, lets light through.
- **A round structure is built from nested rooms** (tower, well, altar, brazier): a paved disc, a ring (`circle` with a smaller `subtract`) of large pale slabs edged with a thin wall (`DTJ7xyKp/walls/dungeon-room-builder-dark-thin-wall`, `wall_width` 0.18), a bowl in the middle (tinted `ash-01-a` floor, `upLVvmXZ/walls/woodwall1` wall for a copper rim). Much closer to a sketch than an enlarged brazier object. Example: `maps/balises_feeriques.py`.
- Room ids then work as shapes in `scatter`, `lighting.zones`, `weather`, `elevation` and `paths.clip`, but not in `terrain` (drawn before rooms).

### Paths (`paths`)

`z` -2 on the ground under everything (banks, ledges, cliff edges `H0qJGoEK/paths/stone-cliff-*`, grass borders `WFW paths/grass-border-*`), `z` -1 under raised rooms, `z` 0 over walls (plank bridge `WFW paths/deck-straight-*`, rope `paths/rope-straight-01-a`, chain, rail, rug). A bridge, palisade, quay or railing is better built from paths than from one stretched object.

### Living wood (`bark`)

Trunks, branches, roots, stumps and root bridges in procedural bark that follows the curve. Example: `maps/loomlurch_tree.py`.

### Objects and scatters (`objects`, `scatter`, `props`)

- `color` is mandatory on a COLORABLE object; `tint_strength` 0.4 to 0.9 on painted ones. `height` on a standing stone, pillar or upright rock stretches its shadow along the sun. Objects tagged floor, liquid, debris, light or vegetation have no shadow by default.
- `w` measures the whole image, empty margins included: a brazier at `w` 4 may cover only 3 cells. Check the size on the render, not in the file.
- In a scatter, `in` takes a shape or a room id; use `{"rect":[0,0,W,H]}` for the whole map (`"full"` is not accepted). An id prefix picks among the variants.
- `props` enlarges small objects for readability without touching large ones.

### Light (`lighting`)

Light multiplies the colour below: a source over a black floor (chasm, void) shows nothing. For a glow in the dark, place a tinted halo first (`WFW round-light-overlay-01-a`, `tint`, `z` -1, `shadow` false) and the source on top (`maps/mine_brigganock.py`), or an `overlays` layer with `after_light` (embers: `lava-01-a` with `mottle` grain 0.16). A cone makes a lighthouse or a dark lantern; a rectangle, the light of a window or skylight.

### Height and relief (`elevation`)

A top-down map does not say what is high: `elevation` declares it and the map derives four effects from it. Full example: `examples/relief.json`.

- **Zones** are applied in order: a dais on a plateau comes after it, with `add`. Overlapping parts (trunk, branches and roots of a fallen tree) use `max`, grouped into height bands (one zone per band, not one per piece: each zone costs a full-map mask). `avoid` keeps a room shown in cutaway out of the relief (`maps/loomlurch_relief.py`). Plateau, dais, pit, chasm: `slope` 0. Hill, mound, hollow: `slope` 2 to 4.
- **Slope shading and cast shadows** (`relief`): a gentle hill only reads through them; raise `strength` to 0.8 if it still looks flat.
- **Cliff faces** (`cliffs`): drawn over the low ground below a south edge (or inside the north edge of a pit). Never place a low-ground object on a cliff face: the `heights` view shows faces in magenta.
- **Depth** (`depth`): this is what gives a chasm or a sunken courtyard its depth.
- Relief does not replace material: a rocky plateau keeps its rock texture as `terrain` on the same shape, a pit its dark floor; relief adds the wall and the light.

### Weather (`weather`) and top layers (`overlays`)

- Values that work: README `weather` section and `maps/cromlech_serrebourg.py`.
- `time`: start from a time of day, then change one setting (`"sun": {"direction": 300}`) rather than writing everything.
- `wind`: a storm wants wind (0.7 to 1); a calm night does not.
- `season`: more accurate than tinting trees one by one.
- `smoke` for chimneys, fires and campfires; `ash` for a burning town, a volcano, a pyre.
- `overlays` for what sits over objects; `after_light` for what glows (embers, fireflies). `mapkit search textures overlay`.

### The rest

`labels` belong on a game master's map, never on the players' one; `grid` only if the map goes to a table without its own grid.

## 4. What makes a map good-looking and playable

- **Readable first**: it is a game map seen on a screen. Walkable ground stays clear: `ambient_intensity` 0.9 to 1 outdoors, even at dusk (the cool tint is enough to tell the time); darkness (0.4 to 0.7) goes in `zones` over what is not played (chasm, deep water, back of a cave), never over everything. Night is told by the colour of the ambient and pools of warm light, not by a dark image.
- **Crisp edges**: shore, cliff edge, grass and rock boundary are drawn with a `z` -2 path, a bordered material, or a terrain with `roughness` > `feather`. No soft translucent layer over a ground of different contrast: it reads as fog.
- **One colour per material, taken from the reference**: grass, rock and water tinted to the sampled palette; no acid green (tint grass toward olive `#6a7a45` and lower `tint_strength` on bright layers).
- **Floor and wall from the same family** (same pack), a ground that is never flat, never an empty area: at least 1 object per 8 cells, clutter from `scatter` (rubble, grass, pebbles) with `rot` "random" and varied `scale`.
- **Large structures have weight**: a tower, rampart or plinth has a thick textured edge, blocks and mossy rock at its foot (a dense scatter in a ring around it), and a long cast shadow (a dark `line` band at `opacity` 0.55 to 0.7, `feather` 0.6 to 1, along the sun, or `height` on an object).
- **Objects at the right size**: compare with the reference; `props` grows the small ones.
- **Forest**: WFW painted trees (`elm-tree-4x4-01-a`, `oak-tree-4x4-01-a`, `maple-tree-4x4-01-a`, `*-tree-large-*`; `*-small` and `*-tiny` are one-cell shrubs) in two scatters, `tint` from a list of greens (`tint_strength` 0.4), `flip`, canopy shadow `{"offset":0.5,"blur":0.35,"opacity":0.65}`. Round colorable trees look like identical balls.
- **Water**: the painted `vNMdoonO/ocean-calm-15x15` tinted to the sampled colour (`tint_strength` 0.75 to 0.8 for a night blue, `scale` 0.7), a second darker mottled layer, a lighter turquoise band along the shore (a `line` offset toward open water, `feather` 0.9), then sand on top with a crisp edge (`roughness` 0.5, `grain` 2.5, `feather` 0.15). No `water-small-waves` overlay: its strokes read as rain.
- **Moor, field**: grass tinted dark olive (`#454d2c` to `#4a5a2c`, `tint_strength` 0.55) with dark dirt patches (`mottle` cover 0.28); a rock field in light `stone-base-texture-01-a` plus `cracked-stone-01-a` at 0.5 for cracks, and big dense `sharp-*` rocks (`scale` 1.1 to 2.6).
- **Rocks**: pick angular mossy rocks on a sheet (`sharp-rock-*`, `sharp-boulder-*`, `rock-0*`, `rock-large-01-a`), tinted to the palette; avoid smooth round pebbles (`river-rock-large-*`) in numbers, they make round blotches.
- **Weather** rather than an overlay placed as `terrain` (it would go under objects); snow `cover` 0.6 to 0.7 with `in` on walkable ground, rain `density` 1 to 2, puddles `cover` 0.03.
- **Readable height**: every height difference that matters in play (you climb it, fall from it, gain the high ground) goes in `elevation`; a 1-cell step barely shows, 2 to 3 cells read well. Do not put the whole map in gentle relief: a few sharp breaks (plateau, pit) and one or two hills.
- **Grid** (`"grid": true`) only for play on a table without a grid.

The PNG loads into a virtual tabletop as an image map: 64 or 70 px per cell, the size in cells is `size`.

## 5. Mistakes already made

From a batch of campaign maps where the sketch still looked better than the render:

- A dark ambient over the whole map: a muddy image, unreadable ledges. Fixed by the "readable first" rule.
- Shores and rocky ground as translucent layers with a wide `feather`: a grey fog-like veil instead of a crisp shore.
- `water-01-a` at its catalogue size: clearly repeated turquoise cells, where the sketch had dark calm water.
- A tower as a thin ring on the water, a brazier too small (image margins), a barely visible shadow: the sketch's tower had a thick rim, mossy rocks at its foot and a long hard shadow.
- Smooth round rocks scattered in numbers, objects swapped for others without checking the resemblance, acid green grass.
- Judging the render alone, without placing it next to the sketch: every defect above showed at the first side-by-side.

## Traps

- A COLORABLE object is drawn red in its pack: always set `color` (or a list in a `scatter`). The Skront's Trees pack is entirely colorable.
- Trees are big (3 to 6 cells): `density` 0.01 to 0.04, `min_dist` 3 cells or more.
- `sheet` and `search` require every word given: one sheet per word, not a list of unrelated words.
- A large map (50x40 at 70 px) takes about 40 s to render: tune details with `--crop` or a small test map.
