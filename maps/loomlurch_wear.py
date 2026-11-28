"""Loomlurch : l'usure et le désordre des pièces, en semis par-dessus le plancher (taches, rayures, miettes, suie,
jouets épars). Sans eux, un grand plancher uni paraît vide même meublé. Les semis évitent les gros meubles."""

DIRT = ["anKPvdUX/dirt-mess-small-1", "anKPvdUX/dirt-mess-small-2", "anKPvdUX/dirt-mess-medium-1", "anKPvdUX/dirt-mess-medium-2"]
SCRATCHES = ["anKPvdUX/cracks-scratches-drag-marks-9-brush", "anKPvdUX/dirt-drag-marks-single-door"]
CRUMBS = ["anKPvdUX/crumbs-1", "anKPvdUX/crumbs-2", "anKPvdUX/crumbs-3", "anKPvdUX/crumbs-6", "anKPvdUX/bread-crumbs"]
SOOT = ["anKPvdUX/soot-stains-2", "anKPvdUX/soot-stains-4", "anKPvdUX/soot-stains-6"]
TOYS = ["WFWMFRDX/toy-soldier-01-a", "WFWMFRDX/toy-soldier-02-a", "WFWMFRDX/miniature-toy-horse-01-a", "WFWMFRDX/miniature-toy-cart-01-a",
        "WFWMFRDX/miniature-toy-pig-01-a", "WFWMFRDX/miniature-toy-sheep-01-a", "WFWMFRDX/toy-boat-01-a-ashen", "WFWMFRDX/toy-ball-01",
        "WFWMFRDX/horse-stick-toy-01-a-ashen", "WFWMFRDX/toy-tea-pot-01-a", "WFWMFRDX/rope-toy-01-a", "JNkYKHgd/misc-doll"]


def groups(rooms, furniture):
    """`rooms` : {id: forme} des pièces du creux ; `furniture` : formes des gros meubles à ne pas recouvrir."""
    floor = {"union": list(rooms.values())}
    pick = [rooms[k] for k in ("l4", "l7", "l10_corridor", "l11") if k in rooms]
    out = [
        {"in": floor, "objects": DIRT, "density": 0.035, "min_dist": 2.4, "scale": [0.25, 0.4], "rot": "random", "seed": 120, "z": -2},
        {"in": floor, "objects": SCRATCHES, "density": 0.012, "min_dist": 3.0, "scale": [0.3, 0.5], "rot": "random", "seed": 121,
         "z": -2},
    ]
    if "l4" in rooms:
        out += [
            {"in": rooms["l4"], "objects": TOYS, "count": 24, "min_dist": 1.2, "scale": [0.8, 1.0], "rot": "random", "seed": 123,
             "inset": 0.6, "avoid": furniture},
        ]
    if "l13" in rooms:
        out.append({"in": rooms["l13"], "objects": CRUMBS, "count": 14, "min_dist": 1.4, "scale": [0.8, 1.1], "rot": "random",
                    "seed": 124, "z": -2})
    if "l3" in rooms:
        out.append({"in": rooms["l3"], "objects": SOOT, "count": 5, "min_dist": 2.0, "scale": [1.0, 1.4], "rot": "random", "seed": 125,
                    "z": -2})
    if pick:
        out.append({"in": {"union": pick}, "objects": TOYS, "count": 10, "min_dist": 2.0, "scale": [0.8, 1.0], "rot": "random",
                    "seed": 126, "inset": 0.6, "avoid": furniture})
    return out
