"""Loomlurch : le relief des deux niveaux (clé `elevation`), appelé par `loomlurch_nature.py`.

Choix de l'utilisateur (2026-11-28) : « Trunk and branches, Lowered river beds, Roots as mounds, Upstairs rooms in a
pit », tronc haut de « 3 cases (4.5 m) ».

- Le bois (tronc, renflements, branches, racines) est bombé : chaque tronçon monte à une hauteur qui suit sa largeur
  (3 cases pour le tronc, moins pour une branche ou une racine qui s'affine), avec une pente douce qui le fait lire
  comme un cylindre. Les tronçons sont regroupés par tranches de hauteur (une zone par tranche, en `max`) pour que le
  rendu reste rapide.
- Les lits de rivière, la rivière du nord et l'étang sont creusés sous la forêt ; les ponts de racines passent
  au-dessus du lit, au niveau du sol.
- Rez-de-chaussée : les pièces sont au niveau du sol, creusées dans le tronc et montrées en coupe : ni ombrage, ni
  ombre portée, ni paroi n'y entrent (`avoid`). Étage : les pièces et les balcons sont un creux dans le dessus du
  tronc, dont la paroi se voit."""
from shapely.ops import unary_union

from loomlurch_tree import BRIDGES, pieces

TRUNK_HEIGHT = 3.0
TRUNK_WIDTH = 11.0  # largeur (cases) à partir de laquelle un tronçon atteint TRUNK_HEIGHT
BAND = 0.25  # tranche de hauteur des zones du bois
ROOM_DEPTH = 1.5  # à l'étage, profondeur des pièces sous le dessus du tronc
BED_DEPTH = -1.0
STREAM_DEPTH = -0.4


def as_zone(geom, height, slope, mode="max"):
    parts = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    shape = {"union": [{"polygon": [[round(x, 2), round(y, 2)] for x, y in p.exterior.coords][:-1]} for p in parts if p.area > 0.05]}
    return {"shape": shape, "height": round(height, 2), "slope": round(slope, 2), "mode": mode}


def wood_zones(parts):
    """Le bois en tranches de hauteur : un tronçon large de w monte à TRUNK_HEIGHT * w / TRUNK_WIDTH (au plus
    TRUNK_HEIGHT), sa pente vaut à peu près la moitié de sa largeur pour un profil de cylindre."""
    bands = {}
    for part in parts:
        for geom, width in pieces(part):
            height = min(TRUNK_HEIGHT, TRUNK_HEIGHT * width / TRUNK_WIDTH)
            band = max(1, round(height / BAND))
            bands.setdefault(band, []).append(geom)
    zones = []
    for band in sorted(bands):
        height = band * BAND
        slope = min(3.5, 0.45 * height * TRUNK_WIDTH / TRUNK_HEIGHT)
        zones.append(as_zone(unary_union(bands[band]), height, slope))
    return zones


def water_zones(water):
    """Lits creusés : `water` donne les formes (riverbed, river, pond, stream) déjà écrites pour le décor."""
    return [
        {"shape": water["riverbed"], "height": BED_DEPTH, "slope": 0.4, "mode": "set"},
        {"shape": water["river"], "height": BED_DEPTH, "slope": 0.5, "mode": "set"},
        {"shape": water["pond"], "height": BED_DEPTH, "slope": 0.6, "mode": "set"},
        {"shape": water["stream"], "height": STREAM_DEPTH, "slope": 0.5, "mode": "add"},
    ]


def bridge_zones():
    """Les ponts de racines enjambent le lit au niveau du sol."""
    return [as_zone(unary_union([g for part in BRIDGES for g, _ in pieces(part)]), 0.0, 0.2, mode="set")]


def elevation(spec, parts, water, upstairs):
    """Clé `elevation` d'un niveau ; `parts` : les parties de bois de l'arbre (sans les ponts)."""
    rooms = [r["id"] for r in spec["rooms"]]
    zones = water_zones(water) + bridge_zones() + wood_zones(parts)
    cfg = {"zones": zones, "relief": {"strength": 0.6}, "cliffs": {"color": "#5a3c24", "tint_strength": 0.5}}
    if upstairs:
        zones += [{"shape": room, "height": TRUNK_HEIGHT - ROOM_DEPTH, "slope": 0, "mode": "set"} for room in rooms]
        cfg["depth"] = {"ref": TRUNK_HEIGHT - ROOM_DEPTH}
    else:
        zones += [{"shape": room, "height": 0, "slope": 0, "mode": "set"} for room in rooms]
        cfg["avoid"] = rooms
    return cfg
