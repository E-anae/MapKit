#!/usr/bin/env python3
"""Corne-Mère (Motherhorn, chapitre 4, Yon) : la météo des quatre cartes, écrite dans leur clé `weather`.

Choix de l'utilisateur (2026-11-28 : « Storm, rain outside ») : orage, pluie sur ce qui est à ciel ouvert
(l'amphithéâtre et la scène, le ponton, les balcons M15 et M16, le roc du sommet), pierre mouillée et flaques ;
les salles couvertes restent au sec ; brume sur la mer de nuages sur les quatre cartes, et seulement elle sous la
scène. D'après le livre : « L'amphithéâtre et les balcons sont à ciel ouvert », ciel orageux au-dessus de la scène.

    python3 maps/motherhorn_weather.py   (depuis la racine du dépôt), puis python3 cli.py render maps/motherhorn_<carte>.json
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
# parties de la pièce `stage` (union) à ciel ouvert : l'amphithéâtre et sa scène
STAGE_OPEN_PARTS = {9}
# parties de la pièce `tower` du niveau 1 à ciel ouvert : les moitiés intérieures des balcons M15 et M16
TOUR1_OPEN_PARTS = {18, 19, 20}
STORM_CLOUDS = {"cover": 0.4, "grain": 10, "opacity": 0.28, "color": "#2a3244", "seed": 8}
RAIN = {"density": 1.4, "angle": 106, "length": 0.6, "opacity": 0.28, "splashes": 0.2, "wet": 0.06, "seed": 9}
PUDDLES = {"cover": 0.03, "grain": 2.0, "soft": 0.3, "seed": 10}


def rock(spec):
    """Roc du sommet : la première couche de terrain ; au-delà, la mer de nuages."""
    return spec["terrain"][0]["shape"]


def cloud_sea_mist(spec, seed):
    cols, rows = spec["size"]
    sea = {"rect": [-1, -1, cols + 2, rows + 2], "subtract": [rock(spec)]}
    return {"in": sea, "feather": 1.2, "opacity": 0.38, "color": "#dfe4ee", "grain": 6, "cover": 0.65, "seed": seed}


def roofed_parts(spec, room_id, open_parts):
    """Parties couvertes d'une pièce faite d'une union : toutes sauf celles à ciel ouvert."""
    room = next(r for r in spec["rooms"] if r["id"] == room_id)
    return [part for k, part in enumerate(room["shape"]["union"]) if k not in open_parts]


def storm(spec, roofed, seed):
    """Orage complet : nuages, pluie hors des salles couvertes, flaques sur le roc et à ciel ouvert, brume."""
    return {"clouds": {**STORM_CLOUDS, "seed": seed}, "avoid": roofed,
            "rain": {**RAIN, "seed": seed + 1, "puddles": {**PUDDLES, "in": rock(spec), "seed": seed + 2}},
            "fog": cloud_sea_mist(spec, seed + 3)}


def weather_for(name, spec):
    if name == "stage":
        return storm(spec, roofed_parts(spec, "stage", STAGE_OPEN_PARTS) + ["m10dark", "m10scene"], 20)
    if name == "tour1":
        return storm(spec, roofed_parts(spec, "tower", TOUR1_OPEN_PARTS) + ["dais"], 30)
    if name == "tour2":
        return storm(spec, ["rooms"], 40)
    return {"fog": cloud_sea_mist(spec, 50)}  # sous la scène : rien qu'au-dehors, la brume


def main():
    for name in ("stage", "sous_scene", "tour1", "tour2"):
        path = HERE / f"motherhorn_{name}.json"
        spec = json.loads(path.read_text(encoding="utf-8"))
        spec["weather"] = weather_for(name, spec)
        path.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{path.name} : météo écrite")


if __name__ == "__main__":
    main()
