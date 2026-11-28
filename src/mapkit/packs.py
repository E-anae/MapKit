"""Packs de la galerie : ce qu'ils contiennent, et une planche de style pour choisir d'abord une famille cohérente."""
from collections import Counter, defaultdict

from . import catalog

STYLE_KINDS = ("floor", "terrain", "wall", "portal", "cave", "material", "path")


def summary():
    """Un résumé par pack : thème, genre, nombre de textures par type et d'objets."""
    packs = defaultdict(lambda: {"textures": Counter(), "objects": 0, "theme": "", "genre": ""})
    for item in catalog.textures():
        pack = packs[item["pack"]]
        pack["textures"][item["kind"]] += 1
        pack["theme"], pack["genre"] = item.get("theme", ""), item.get("genre") or ""
    for item in catalog.objects():
        pack = packs[item["pack"]]
        pack["objects"] += 1
        pack["theme"] = pack["theme"] or item.get("theme", "")
        pack["genre"] = pack["genre"] or item.get("genre") or ""
    return packs


def find(query):
    """Packs dont le nom porte tous les mots de la requête."""
    terms = catalog.words(query)
    return {name: data for name, data in summary().items() if all(t in name.lower() for t in terms)}


def style_board(name, objects_shown=24):
    """Éléments à montrer pour juger un pack : un de chaque type de texture, puis ses objets les plus variés."""
    board = []
    for kind in STYLE_KINDS:
        board += catalog.search("textures", pack=name, kind=kind, limit=3)
    seen, objs = set(), []
    for item in catalog.search("objects", pack=name, limit=0):
        key = item["name"].split(" ")[0].lower()
        if key not in seen:
            seen.add(key)
            objs.append(item)
    step = max(1, len(objs) // objects_shown)
    return board + objs[::step][:objects_shown]
