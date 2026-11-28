"""Loomlurch : quelle couche pour quel objet, et la règle de taille qui rend les petits objets lisibles.

Couches (`z`), de bas en haut :
  -2  au sol, à plat : feuilles mortes, foin épars, copeaux, gravats ;
  -1  tapis, ronces, nénuphars, sous-bois et fleurs (sous les murs) ;
   0  meubles, charrettes, bêtes, roches, souches (par défaut) ;
   1  posé dessus : outils sur l'établi, vaisselle, livres, marmite sur le feu, auvent sur l'étal ;
   2  accroché : lanternes, cadres, miroir ;
   3  cimes des arbres, au-dessus de tout.
Une règle trouve un objet par un morceau de son identifiant ; la première qui convient l'emporte."""

PROPS = {"scale": 1.3, "upto": 2.6, "min": 0.55}

LAYERS = [
    (-2, ("leaves-", "hay-scatter", "woodchips", "debris-")),
    (-1, ("rug-", "leaf-rug", "forestfloor-thorns", "lily-pad", "forestfloor-bush", "forestfloor-flowers", "cloth-0")),
    (3, ("tree-", "willow")),
    (2, ("lantern", "picture-frame", "mirror")),
    (1, ("clamp-", "chisel-", "hammer-", "drawknife-", "yarn-", "misc-doll", "toy-ball", "cauldron", "candy-", "tent-awning",
         "campfire-pot", "dotd-skull", "candle", "clutter-book", "porcelain-", "ceramic-plate", "kitchen-knife", "ladle-",
         "pots-pans", "clutter-food", "candelabrum", "thread-spool", "cloth-spool")),
]


def layer_of(names):
    for z, parts in LAYERS:
        if any(p in name for name in names for p in parts):
            return z
    return None


def apply(spec):
    """Pose `z` sur chaque objet et chaque semis d'après LAYERS, et la règle de taille de la carte."""
    for entry in spec["objects"]:
        z = layer_of([entry["object"]])
        if z is not None:
            entry["z"] = z
    for group in spec["scatter"]:
        z = layer_of(group["objects"])
        if z is not None:
            group["z"] = z
    spec["props"] = PROPS
