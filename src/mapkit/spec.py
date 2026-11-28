"""Lecture et contrôle du fichier de carte (JSON)."""
import json
from pathlib import Path

from .elevation import check_elevation
from .geometry import SpecError
from .weather import check_weather

KEYS = {"title", "size", "ppc", "grid", "background", "terrain", "materials", "rooms", "walls", "portals", "paths", "objects",
        "scatter", "lighting", "labels", "wall_shadow", "comment", "seed", "bark", "props", "weather", "overlays", "elevation"}
MAX_CELLS = 120
MAX_PX = 9000


def load_spec(path):
    try:
        spec = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise SpecError(f"JSON invalide dans {path} : {error}") from error
    check(spec)
    return spec


def check(spec):
    unknown = set(spec) - KEYS
    if unknown:
        raise SpecError(f"clés inconnues : {sorted(unknown)}. Clés admises : {sorted(KEYS)}")
    size = spec.get("size")
    if not (isinstance(size, list) and len(size) == 2 and all(isinstance(v, (int, float)) and 4 <= v <= MAX_CELLS for v in size)):
        raise SpecError(f"size doit être [colonnes, lignes] entre 4 et {MAX_CELLS} : {size!r}")
    if "weather" in spec:
        check_weather(spec["weather"])
    if "elevation" in spec:
        check_elevation(spec["elevation"])
    ids = [room.get("id") for room in spec.get("rooms", [])]
    if any(i is None for i in ids):
        raise SpecError("chaque pièce de `rooms` a besoin d'un `id`")
    if len(set(ids)) != len(ids):
        raise SpecError(f"ids de pièce en double : {sorted(i for i in set(ids) if ids.count(i) > 1)}")
    for key, needs in (("objects", "object"), ("terrain", "texture"), ("materials", "texture"), ("paths", "texture"), ("walls", "texture")):
        for entry in spec.get(key, []):
            if needs not in entry:
                raise SpecError(f"une entrée de `{key}` n'a pas de `{needs}` : {entry}")
    for entry in spec.get("labels", []):
        if not {"text", "x", "y"} <= set(entry):
            raise SpecError(f"un label veut text, x, y : {entry}")
