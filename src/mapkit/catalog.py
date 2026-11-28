"""Catalogue de la galerie : textures, objets, cartes. Recherche et résolution d'identifiants."""
import difflib
import json
import os
import re
from functools import cache
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]  # racine du dépôt quand mapkit est installé en mode éditable


def gallery_dir():
    """Dossier de la galerie, dans l'ordre : `MAPKIT_GALLERY`, `gallery/` du dossier courant, `gallery/` à la racine du
    dépôt, puis celui de dndbuilder quand mapkit y est en sous-module (`scripts/mapkit` -> `backend/uploads/gallery`)."""
    if os.environ.get("MAPKIT_GALLERY"):
        return Path(os.environ["MAPKIT_GALLERY"]).expanduser()
    candidates = (Path.cwd() / "gallery", REPO / "gallery", REPO.parents[1] / "backend" / "uploads" / "gallery")
    return next((path for path in candidates if (path / "objects.json").exists()), Path.cwd() / "gallery")


GALLERY = gallery_dir()


class AssetError(Exception):
    """Un identifiant ou une requête qui ne mène à aucun élément de la galerie."""


@cache
def _load(name, key):
    path = GALLERY / f"{name}.json"
    if not path.exists():
        raise AssetError(f"{path} manque : poser MAPKIT_GALLERY, ou mettre la galerie dans ./gallery")
    return json.loads(path.read_text(encoding="utf-8"))[key]


def textures():
    return _load("textures", "textures")


def objects():
    return _load("objects", "objects")


def gallery_maps():
    return _load("catalog", "maps")


def tokens():
    return _load("tokens", "tokens")


def pool(group):
    return {"textures": textures, "objects": objects, "maps": gallery_maps, "tokens": tokens}[group]()


def words(text):
    return [w for w in re.split(r"[^a-z0-9]+", text.lower()) if w]


def haystack(item):
    """Texte où chercher : nom, pack, thème, genre, marques et type."""
    parts = [item["id"].replace("/", " "), item.get("name", ""), item.get("pack", ""), item.get("theme", ""), item.get("genre") or "", item.get("kind", ""), item.get("type", "")]
    parts += item.get("tags", [])
    return " ".join(parts)


def score(item, terms):
    """Nombre de mots trouvés, tous requis ; les mots du nom comptent double. 0 : écarté."""
    text = haystack(item).lower()
    name = (item.get("name", "") + " " + item["id"].split("/")[-1]).lower()
    total = 0
    for term in terms:
        if term not in text:
            return 0
        total += 2 if term in name else 1
    return total - len(name) / 1000


def norm_tag(tag):
    """Mot-clé sans la marque de l'éditeur en tête (`[WFW] Furniture - Tables` devient `furniture - tables`)."""
    return re.sub(r"^\[[^\]]+\]\s*", "", tag).strip().lower()


def has_tags(item, needles):
    """Vrai si chaque `needle` est un mot (ou suite de mots, pluriel admis) d'un mot-clé de l'élément : `table` trouve `tables`, pas `vegetables`."""
    mine = [norm_tag(t) for t in item.get("tags", [])]
    patterns = [re.compile(rf"(?<![a-z0-9]){re.escape(n)}s?(?![a-z0-9])") for n in needles]
    return all(any(p.search(tag) for tag in mine) for p in patterns)


def search(group, query="", kind=None, theme=None, genre=None, pack=None, colorable=None, tags=(), not_tags=(), limit=40):
    """Éléments qui portent tous les mots de la requête et tous les `tags`, aucun des `not_tags`, les meilleurs d'abord."""
    terms = words(query)
    tags, not_tags = [t.lower() for t in tags], [t.lower() for t in not_tags]
    found = []
    for item in pool(group):
        if tags and not has_tags(item, tags):
            continue
        if not_tags and any(has_tags(item, [n]) for n in not_tags):
            continue
        if kind and item.get("kind") != kind:
            continue
        if theme and item.get("theme") != theme:
            continue
        if genre and (item.get("genre") or "fantasy") != genre:
            continue
        if pack and pack.lower() not in item.get("pack", "").lower():
            continue
        if colorable is not None and bool(item.get("colorable")) != colorable:
            continue
        points = score(item, terms) if terms else 1
        if points:
            found.append((points, item))
    found.sort(key=lambda pair: -pair[0])
    return [item for _, item in found[:limit]] if limit else [item for _, item in found]


@cache
def by_id(group):
    return {item["id"]: item for item in pool(group)}


def resolve(group, ref, kind=None, notes=None):
    """Élément désigné par un identifiant exact, sinon par la meilleure réponse à une requête.

    Une requête résolue est notée dans `notes` : le rendu la montre pour que l'agent fixe l'identifiant."""
    exact = by_id(group).get(ref)
    if exact:
        return exact
    hits = search(group, ref, kind=kind, limit=3)
    if not hits:
        close = difflib.get_close_matches(ref, list(by_id(group)), n=4, cutoff=0.5)
        if not close:
            tail = ref.split("/")[-1]
            close = [item["id"] for item in search(group, tail, kind=kind, limit=4)] or [item["id"] for item in search(group, " ".join(words(tail)[:1]), kind=kind, limit=4)]
        hint = f" ; proches : {', '.join(close)}" if close else " ; chercher avec `cli.py search`"
        raise AssetError(f"{group[:-1]} introuvable : {ref!r}" + (f" (type {kind})" if kind else "") + hint)
    if notes is not None:
        notes.append(f"{ref!r} -> {hits[0]['id']}")
    return hits[0]


def file_of(item, field="image"):
    return GALLERY / item[field]


def tag_counts(group, query="", **filters):
    """Mots-clés des éléments qui répondent à la recherche, avec leur nombre : le vocabulaire à utiliser avec `--tag`."""
    counts, items = {}, search(group, query, limit=0, **filters)
    for item in items:
        for tag in {norm_tag(t) for t in item.get("tags", [])}:
            counts[tag] = counts.get(tag, 0) + 1
    # Un mot-clé que portent tous les résultats ne départage rien : écarté (sauf s'il n'y a qu'un résultat).
    return sorted(((t, n) for t, n in counts.items() if n < len(items) or len(items) < 2), key=lambda pair: (-pair[1], pair[0]))
