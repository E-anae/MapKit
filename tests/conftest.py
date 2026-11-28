"""Galerie synthétique, créée avant tout import de mapkit : les tests tournent sans les vraies images."""
import json
import os
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw


def _texture(path, color, size=64):
    image = Image.new("RGB", (size, size), color)
    draw = ImageDraw.Draw(image)
    for k in range(0, size, 8):  # un motif, pour que la texture ne soit pas un aplat
        draw.line([(k, 0), (0, k)], fill=tuple(max(0, c - 40) for c in color))
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def _object(path, size=128):
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(image).ellipse([16, 16, size - 16, size - 16], fill=(120, 110, 100, 255))
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def build_gallery(root):
    textures = []
    for tid, kind, color in (("test/grass", "terrain", (90, 130, 60)), ("test/stone-floor", "floor", (150, 150, 145)),
                             ("test/dirt", "terrain", (120, 90, 60))):
        _texture(root / f"textures/{tid}.png", color)
        textures.append({"id": tid, "kind": kind, "name": tid.split("/")[1], "pack": "Test Pack", "theme": "nature", "cells": 2.0,
                         "aspect": 1.0, "image": f"textures/{tid}.png", "thumb": f"textures/{tid}.png"})
    _texture(root / "textures/test/stone-wall.png", (70, 70, 75), size=32)
    textures.append({"id": "test/stone-wall", "kind": "wall", "name": "stone wall", "pack": "Test Pack", "theme": "building", "cells": 2.0,
                     "aspect": 0.25, "image": "textures/test/stone-wall.png", "thumb": "textures/test/stone-wall.png"})
    _object(root / "objects/test/boulder.png")
    objects = [{"id": "test/boulder", "name": "Boulder", "pack": "Test Pack", "theme": "nature", "tags": ["Rocks"], "width": 128,
                "height": 128, "image": "objects/test/boulder.png", "thumb": "objects/test/boulder.png"}]
    for name, key, items in (("textures", "textures", textures), ("objects", "objects", objects), ("catalog", "maps", []), ("tokens", "tokens", [])):
        (root / f"{name}.json").write_text(json.dumps({key: items}), encoding="utf-8")


GALLERY = Path(tempfile.mkdtemp(prefix="mapkit-gallery-"))
build_gallery(GALLERY)
os.environ["MAPKIT_GALLERY"] = str(GALLERY)
