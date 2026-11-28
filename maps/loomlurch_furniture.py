"""Loomlurch : le mobilier ajouté à chaque pièce, d'après les descriptions du scénario (L3 à L17).

Une pièce est un repère : ("trunk",) pour l'axe du tronc de `loomlurch_layout` (a = s depuis la souche, b = t en
travers, positif vers le sud-est, `rot` relatif à l'axe), ("axis", cx, cy, angle) pour une pièce longue (u le long de l'arbre vers la cime,
v en travers vers le sud-est, `rot` relatif à l'axe) ou ("polar", cx, cy) pour une pièce ronde (position par
angle en degrés et rayon depuis le centre, `rot` relatif à la tangente : 0 = dos au mur).
Un objet : (identifiant, a, b, largeur en cases, rot) avec un dictionnaire d'options en sixième place."""

HALL = ("axis", 26.5, 51.0, -60.5)
KITCHEN = ("axis", 47.1, 14.1, -60.9)
TRUNK = ("trunk",)
L3 = ("polar", 18.6, 64.1)
L7 = ("polar", 32.4, 38.6)
L11 = ("polar", 41.9, 23.0)
L14 = ("polar", 51.8, 5.2)
L16 = ("polar", 51.8, 5.2)

SHELF = "JNkYKHgd/shelves-bookshelf-1"
BENCH = "h8QTDPjN/table-rectangle-1-dark"
CASE = "VY4kgmOg/storage-display-case-1-dark-broken"
BARREL = "e9xUAq0F/barrel"
CRATE = "LHSXqd1D/crate-2"

WORKSHOP = [  # L4 : établis chargés de jouets à moitié faits, vitrines, étagères
    (SHELF, -8.6, -4.3, 1.6, 0), (SHELF, -6.4, -4.3, 1.6, 0), (SHELF, -3.4, -4.3, 1.6, 0),
    (CASE, -8.4, 3.5, 1.5, 180), (CASE, -5.6, 3.6, 1.5, 180), (CASE, 6.2, 4.0, 1.5, 180),
    (BENCH, 3.8, 1.2, 2.2, 90), (BENCH, 6.8, 1.2, 2.2, 90),
    ("WFWMFRDX/clamp-01-a", 3.5, 0.9, 0.5, 20), ("WFWMFRDX/chisel-01-a", 4.3, 1.9, 0.25, 70),
    ("WFWMFRDX/hammer-small-01-a", 3.2, 2.0, 0.3, -30), ("JNkYKHgd/misc-doll", 4.0, 0.3, 0.35, 10),
    ("WFWMFRDX/jack-in-the-box-closed-01-a-ashen", 6.6, 0.5, 0.5, 15), ("WFWMFRDX/drawknife-01-a", 7.2, 1.8, 0.45, 80),
    ("WFWMFRDX/yarn-01-a", 6.9, 0.9, 0.25, 0), ("JNkYKHgd/misc-doll", 7.4, 2.2, 0.35, 140),
    (BARREL, -9.4, 2.6, 0.7, 0), (CRATE, 8.6, 3.4, 0.8, 15), (CRATE, 9.0, 2.4, 0.6, 40),
    ("WFWMFRDX/toy-ball-01", -4.8, 1.2, 0.2, 0), ("JNkYKHgd/misc-doll", 1.8, -3.4, 0.35, 200),
    ("WFWMFRDX/cloth-01-a", -6.8, -2.6, 0.7, 30),
]

KITCHEN_ITEMS = [  # L13 : plans de travail, provisions, cage d'Elkhorn
    ("JNkYKHgd/kitchen-counter", -3.0, 2.25, 1.6, 180), ("JNkYKHgd/kitchen-counter", 2.0, 2.25, 1.6, 180),
    ("jCwF3Fwl/table-kitchen-butcher", -2.8, -1.9, 1.3, 0),
    ("jCwF3Fwl/sack-pile-kitchen", -3.6, -2.2, 0.9, 30), ("jCwF3Fwl/pots-pans-kitchen", 1.9, 2.3, 0.8, 0),
    ("jCwF3Fwl/clutter-food-ingredients-suspended-kitchen", -2.9, 2.3, 0.9, 0),
    ("LJjEhMpg/cage-iron-2x2", 3.6, 1.6, 1.6, 0), (BARREL, 3.8, -2.2, 0.6, 0),
    ("WFWMFRDX/kitchen-knife-bloody-01-a", -2.7, -1.8, 0.35, 40), ("WFWMFRDX/ladle-01-a", 2.3, -1.2, 0.3, 60),
]

CLOSET_ITEMS = [  # L10 : placards de part et d'autre du couloir
    ("JNkYKHgd/shelves-bookshelf-2", 35.6, -4.2, 1.5, 0), ("VY4kgmOg/storage-shelf-dark-broken", 38.0, -4.2, 1.4, 0),
    ("JNkYKHgd/shelves-cabinet-1", 40.4, -4.0, 1.2, 0), ("LHSXqd1D/sacks", 42.0, -2.6, 0.9, 30), (BARREL, 36.0, -1.7, 0.6, 0),
    ("RalZbcAy/basket-b", 39.6, -1.8, 0.5, 0), ("e9xUAq0F/shelf", 35.4, 4.2, 1.3, 180), ("WFWMFRDX/worn-cupboard-01-a-ashen", 38.4, 4.2, 1.2, 180),
    (CRATE, 36.4, 2.0, 0.7, 20), (CRATE, 39.2, 2.2, 0.6, 50), ("jCwF3Fwl/barrel-1", 41.4, 3.4, 0.6, 0), ("LHSXqd1D/crate-4", 42.0, 1.7, 0.7, 10),
    ("WFWMFRDX/bucket-01-a-ashen", 37.4, 3.4, 0.35, 0),
]

STUMP = [  # L3 : le fond de la souche, cheminée et meubles éventrés
    ("JNkYKHgd/fireplace-1a", -4.4, 0, 1.6, 90), ("JNkYKHgd/shelves-bookshelf-3", 2.4, -4.1, 1.4, 0),
    ("WFWMFRDX/worn-cupboard-02-a-ashen", 2.4, 4.1, 1.2, 180), ("VY4kgmOg/chair-sofa-1-a-broken", -2.6, 3.0, 1.4, 150),
    ("VY4kgmOg/chair-2-dark-broken", -2.4, -3.2, 0.7, 40), ("VY4kgmOg/storage-cabinet-2-dark-broken", 3.6, -3.4, 1.0, 0),
    ("WFWMFRDX/tipped-ceramic-plate-cracked-faded-01-a", -1.2, 2.2, 0.3, 0), ("WFWMFRDX/porcelain-bowl-01-a", 1.4, -1.8, 0.25, 0),
]

SEWING = [  # L9 : un recoin en croissant entre L7 et l'écorce du lobe (t de -7 à -5)
    ("JNkYKHgd/shelves-cabinet-2", 27.6, -6.8, 1.2, 90), ("RalZbcAy/basket-c", 28.6, -5.4, 0.5, 0),
    ("WFWMFRDX/yarn-01-a", 28.7, -5.2, 0.25, 0), ("WFWMFRDX/yarn-02-a", 28.4, -5.7, 0.25, 0),
    ("h8QTDPjN/feature-spinning-wheel", 29.7, -6.0, 0.9, 200), ("WFWMFRDX/cloth-02-a", 30.6, -6.2, 0.8, 0),
    ("WFWMFRDX/mannequin-01-a", 31.2, -6.0, 0.7, 0), ("WFWMFRDX/mannequin-02-a", 32.3, -5.3, 0.7, 30),
]

KITCHEN_MORE = [  # L13 : provisions le long des murs
    (BARREL, 52.8, 3.4, 0.6, 0), (BARREL, 53.4, 4.0, 0.55, 0), ("jCwF3Fwl/sack-pile-kitchen", 62.8, -3.4, 0.9, 0),
    ("JNkYKHgd/kitchen-stovetop-1", 55.0, -4.0, 1.0, 0), ("JNkYKHgd/kitchen-sink", 61.2, 3.8, 1.0, 180),
    ("WFWMFRDX/worn-cupboard-shallow-01-a-ashen", 62.6, 3.0, 1.1, 180), ("RalZbcAy/basket-d", 54.2, -2.6, 0.5, 0),
]

PARLOR = [  # L3 : salon dévasté, porcelaine brisée et rembourrage
    ("WFWMFRDX/tipped-ceramic-plate-cracked-01-a", 60, 1.4, 0.35, 0),
    ("WFWMFRDX/porcelain-tea-cup-01-a", 40, 1.6, 0.2, 0), ("WFWMFRDX/porcelain-saucer-01-a", 200, 1.5, 0.25, 0),
    ("WFWMFRDX/broken-chair-01-ashen", 140, 2.2, 0.7, 20), ("h8QTDPjN/table-end-3-dark", 300, 2.4, 0.6, 0),
]

BARRACKS = [  # L7 : ferraille devant les maisons vides
    ("1fD6DhC4/debris-1-2x2", 200, 2.6, 0.9, 0), ("1fD6DhC4/debris-4-2x2", 330, 2.5, 0.8, 0),
]

FAMILY_TREE = [  # L11 : ronces sous les portraits, tapis
    ("JNkYKHgd/rug-1b", 0, 0, 3.0, 0, {"z": -1}),
    ("Hk3gdwPN/forestfloor-thorns-2", 200, 3.4, 1.0, 0), ("Hk3gdwPN/forestfloor-thorns-4", 235, 3.4, 1.0, 0),
    ("Hk3gdwPN/forestfloor-thorns-1", 270, 3.4, 1.0, 0), ("Hk3gdwPN/forestfloor-thorns-3", 305, 3.4, 1.0, 0),
]

STUDY = [  # L14 : miroir ovale, fauteuil, livres
    ("upLVvmXZ/mirror1", 115, 3.2, 0.9, 0), ("JNkYKHgd/chair-armchair-3", 0, 0.9, 0.8, 90),
    ("JNkYKHgd/rug-4a", -20, 0.6, 1.8, 90, {"z": -1}), ("h8QTDPjN/clutter-book-pile-2-a", 60, 2.2, 0.4, 0),
    ("h8QTDPjN/clutter-book-pile-4-a", 250, 2.4, 0.4, 0), ("upLVvmXZ/candle", 5, 1.9, 0.2, 0),
]

DORM = [  # L8 : seau d'eau, coffres au pied des lits
    ("WFWMFRDX/bucket-filled-01-a", 0, 0, 0.4, 0, {"at": (32.9, 36.3)}),
    ("e9xUAq0F/chest-tiny", 0, 0, 0.45, 0, {"at": (30.2, 37.6)}), ("e9xUAq0F/chest-tiny", 0, 0, 0.45, 0, {"at": (34.6, 37.6)}),
]

MILL = [  # L12 : rouet et pelotes
    ("h8QTDPjN/feature-spinning-wheel", 0, 0, 0.9, 30, {"at": (38.9, 21.6)}),
    ("RalZbcAy/basket-c", 0, 0, 0.5, 0, {"at": (42.4, 21.5)}), ("WFWMFRDX/yarn-02-a", 0, 0, 0.25, 0, {"at": (40.0, 21.9)}),
]

BEDROOM = [  # L16 : tapis, commode, chaise
    ("JNkYKHgd/rug-3c", 0, 1.0, 1.9, 90, {"z": -1}), ("JNkYKHgd/chair-armchair-1", 330, 2.4, 0.7, 180),
    ("h8QTDPjN/clutter-book-pile-1-a", 30, 2.6, 0.35, 0),
]

ROOMS = {
    "rdc": [(HALL, WORKSHOP), (KITCHEN, KITCHEN_ITEMS), (TRUNK, CLOSET_ITEMS), (TRUNK, STUMP), (TRUNK, SEWING), (TRUNK, KITCHEN_MORE), (L3, PARLOR), (L7, BARRACKS),
            (L11, FAMILY_TREE), (L14, STUDY)],
    "etage": [(L7, DORM), (L11, MILL), (L16, BEDROOM)],
}

# Sorties, comme les pastilles « Vers M11 » du Motherhorn : (texte, x, y)
LABELS = {
    "rdc": [("Vers L8", 28.6, 37.0), ("Vers L12", 45.4, 25.6), ("Vers L16", 50.2, 1.4), ("Escalier vers L8", 31.0, 22.2)],
    "etage": [("Vers L7", 32.4, 41.4), ("Vers L11", 41.0, 26.0), ("Vers L14", 50.2, 1.4), ("Escalier du jardin", 31.0, 22.2)],
}
