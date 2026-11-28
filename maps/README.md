# Campaign maps

Full maps built with mapkit for a home campaign, kept as scripts that write their JSON file. They are larger and denser than `examples/` and show most features working together. Rendered PNGs are not versioned:

```bash
python3 cli.py render maps/<name>.json -o maps/<name>.png
```

Run the scripts from the repository root; they need no installation (`mapkit` works the same if installed). What a script adds is tagged (`nature`, `layout`, `furnish`, `night`) and replaced on each run; anything placed by hand in the JSON stays. Names and labels are in French.

## Loomlurch (ground floor and upper floor, night of the attack)

A giant fallen tree lying from south-west to north-east, its rooms carved inside the hollow trunk. Rebuilt by four scripts, in this order:

```bash
python3 maps/loomlurch_nature.py && python3 maps/loomlurch_layout.py && python3 maps/loomlurch_rooms.py && python3 maps/loomlurch_night.py
```

- `loomlurch_nature.py`: what both levels share: mottled ground, water, the tree from `loomlurch_tree.py`, a dense painted forest outside the clearings, dusk outside and warm light inside; the outdoor decor from `loomlurch_outdoor.py` (garden, market, river bed, grass patches, leaves, ferns, pebbles, water lilies, trails). Roots stop before the pens (`cleared` in `loomlurch_tree.py`). It copies to the upper floor what the ground floor places outside. It also writes the weather (clear night, cold moon, passing clouds; closed rooms excluded) and the elevation from `loomlurch_relief.py`.
- `loomlurch_relief.py`: the wood is rounded (each segment rises with its width, 3 cells for the trunk, grouped into height bands as `max` zones); river beds and pond are sunken; root bridges cross at ground level. On the ground floor, rooms sit at ground level and are excluded from the relief (`avoid`, shown in cutaway); upstairs they are a 1.5-cell hollow in the top of the trunk. `python3 cli.py heights maps/loomlurch_etage.json --ppc 20` shows it.
- `loomlurch_layout.py`: the ground floor plan carved along the trunk axis (rooms L3 to L14 in a row, doors between them, exits through the bark) and the outer stairs to L8.
- `loomlurch_rooms.py`: the interiors (woven parquet, thick walls, wall lanterns and warm light every few steps, furniture from `loomlurch_furniture.py`, floor wear from `loomlurch_wear.py`, exit markers), then each object's layer and the `props` size rule from `loomlurch_layers.py`.
- `loomlurch_night.py`: the night of the attack: ransacked parlor, barracks with torn-off doors, opened boxes, market shut down (covered stalls, a lantern, embers), glowing garden mushrooms, steaming compost, full pens, pumpkin vines, a blazing oven.

## Motherhorn

The four `motherhorn_*.json` maps are written by hand; `python3 maps/motherhorn_weather.py` writes their weather (storm, rain on what is open to the sky, covered halls kept dry, mist over the sea of clouds; under the stage, mist only).

## Other maps

Each one: `python3 maps/<name>.py`, then `python3 cli.py render maps/<name>.json`.

- `cromlech_serrebourg.py`: a stone circle on a plateau under a storm, eight standing stones each tinted as a different rock, a dying fire, a cliff to the north; long shadows from `height`, clouds, rain, puddles, mist over the drop.
- `balises_feeriques.py`: three round beacon towers with braziers (two on an islet in a lake, one on the shore, only the first one lit), beach and cracked rock, a rowboat. Each tower is three nested rooms (paving, a ring of large slabs, a copper bowl); embers of the lit bowl through `overlays` with `after_light`; long tower shadows as dark bands on the water.
- `plateaux_yon.py`: a moor for random encounters, a dirt trail, a boulder field, the base of a ruined tower ringed with stones, terracotta hives, ponds, a few blue trees.
- `mine_brigganock.py`: a mine gallery cut by a chasm (a wall-less room with a void floor, placed after the gallery), a wooden bridge made of paths (deck, ropes, zigzag truss), pebbles on the ledges, purple crystals at the edge; a black lighting zone covers the chasm except the bridge, and its purple glows are tinted halo objects under light sources.
