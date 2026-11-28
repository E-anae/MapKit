"""mapkit : construire de belles cartes à partir de la galerie, sans navigateur ni serveur.

  mapkit search textures|objects|maps|tokens <mots> [--kind floor] [--theme dungeon] [--genre scifi] [--pack nom] [--limit 40]
  mapkit tags   objects|tokens [mots] [filtres]          (vocabulaire de mots-clés et leur nombre, pour choisir un --tag)
  mapkit search objects [mots] --tag table --tag wooden --not-tag broken
  mapkit sheet  textures|objects|maps|tokens <mots> [mêmes filtres] -o planche.png   (vignettes étiquetées à regarder)
  mapkit render carte.json -o carte.png [--ppc 64] [--crop x,y,l,h] [--grid]
  mapkit heights carte.json -o hauteurs.png [--ppc 32] [--step 1]   (vue de contrôle des hauteurs de `elevation`)
  mapkit packs [nom] [-o style.png]                    (les packs ; avec un seul pack et -o : sa planche de style)
  mapkit info
"""
import argparse
import json
import sys
from pathlib import Path

from . import catalog
from .catalog import AssetError
from .geometry import SpecError


def filters(args):
    return dict(kind=args.kind, theme=args.theme, genre=args.genre, pack=args.pack, tags=args.tag or (), not_tags=args.not_tag or ())


def cmd_search(args):
    items = catalog.search(args.group, " ".join(args.words), limit=args.limit, **filters(args))
    for item in items:
        size = f"{item['cells']}c" if "cells" in item else (f"{item['width']}x{item['height']}" if "width" in item else f"{item.get('cols', '')}x{item.get('rows', '')}")
        kind = item.get("portal") or item.get("kind") or item.get("type") or ""
        mots = ", ".join(sorted({catalog.norm_tag(t) for t in item.get("tags", [])}))
        print(f"{item['id']}\t{kind}\t{item['name']}\t[{item.get('pack', '')}]\t{size}\t{mots}" + ("\tCOLORABLE (poser `color`)" if item.get("colorable") else ""))
    print(f"{len(items)} résultat(s)", file=sys.stderr)


def cmd_tags(args):
    counts = catalog.tag_counts(args.group, " ".join(args.words), **filters(args))
    for tag, number in counts[:args.limit]:
        print(f"{number}\t{tag}")
    print(f"{len(counts)} mot(s)-clé(s), {min(len(counts), args.limit)} affichés ; les utiliser avec --tag", file=sys.stderr)


def cmd_sheet(args):
    from .sheet import contact_sheet
    items = catalog.search(args.group, " ".join(args.words), limit=args.limit, **filters(args))
    if not items:
        raise AssetError("rien à montrer")
    contact_sheet(items, args.columns).save(args.output)
    for rank, item in enumerate(items):
        print(f"{rank}\t{item['id']}")
    print(f"planche écrite : {args.output}", file=sys.stderr)


def cmd_render(args):
    from .render import render_file
    render_file(Path(args.spec), Path(args.output), ppc=args.ppc, crop=args.crop, grid=args.grid)


def cmd_heights(args):
    from .heights_view import height_sheet
    from .spec import load_spec
    height_sheet(load_spec(Path(args.spec)), args.ppc, args.step).convert("RGB").save(args.output)
    print(f"vue des hauteurs écrite : {args.output}", file=sys.stderr)


def cmd_packs(args):
    from . import packs
    found = packs.find(" ".join(args.words))
    if not found:
        raise AssetError("aucun pack ne porte ce nom")
    for name, data in sorted(found.items()):
        kinds = " ".join(f"{k}:{n}" for k, n in sorted(data["textures"].items()))
        print(f"{name}\t{data['theme']}\t{data['genre'] or '-'}\tobjets:{data['objects']}\t{kinds}")
    if args.output:
        if len(found) != 1:
            raise AssetError(f"--output veut un seul pack, {len(found)} trouvés : précise le nom")
        from .sheet import contact_sheet
        contact_sheet(packs.style_board(next(iter(found))), 8).save(args.output)
        print(f"planche de style écrite : {args.output}", file=sys.stderr)


def cmd_info(_):
    for group in ("textures", "objects", "maps", "tokens"):
        try:
            print(f"{group}: {len(catalog.pool(group))}")
        except (AssetError, FileNotFoundError) as error:
            print(f"{group}: {error}")
    kinds = {}
    for item in catalog.textures():
        kinds[item["kind"]] = kinds.get(item["kind"], 0) + 1
    print("types de textures:", json.dumps(kinds))


def add_filters(p):
    p.add_argument("--kind"), p.add_argument("--theme"), p.add_argument("--genre"), p.add_argument("--pack")
    p.add_argument("--tag", action="append", help="mot-clé (un mot, ou une suite de mots, d'un des mots-clés de l'élément ; pluriel admis) ; répétable : tous requis")
    p.add_argument("--not-tag", action="append", help="exclure les éléments qui portent ce mot-clé ; répétable")


def parser():
    top = argparse.ArgumentParser(prog="mapkit", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = top.add_subparsers(dest="command", required=True)
    for name, func in (("search", cmd_search), ("sheet", cmd_sheet)):
        p = sub.add_parser(name)
        p.add_argument("group", choices=["textures", "objects", "maps", "tokens"])
        p.add_argument("words", nargs="*")
        add_filters(p)
        p.add_argument("--limit", type=int, default=40 if name == "search" else 30)
        if name == "sheet":
            p.add_argument("-o", "--output", default="sheet.png")
            p.add_argument("--columns", type=int, default=6)
        p.set_defaults(func=func)
    p = sub.add_parser("render")
    p.add_argument("spec"), p.add_argument("-o", "--output", default="map.png")
    p.add_argument("--ppc", type=int, help="pixels par case (défaut : celui du fichier, sinon 64)")
    p.add_argument("--crop", help="x,y,largeur,hauteur en cases : ne rendre que cette zone, pour inspecter un détail")
    p.add_argument("--grid", action="store_true", help="forcer le quadrillage")
    p.set_defaults(func=cmd_render)
    p = sub.add_parser("heights", help="vue de contrôle des hauteurs : teintes d'altitude, courbes, parois, cotes")
    p.add_argument("spec"), p.add_argument("-o", "--output", default="heights.png")
    p.add_argument("--ppc", type=int, default=32), p.add_argument("--step", type=float, default=1.0)
    p.set_defaults(func=cmd_heights)
    p = sub.add_parser("tags", help="vocabulaire de mots-clés des objets (ou tokens) qui répondent à la recherche, avec leur nombre")
    p.add_argument("group", choices=["objects", "tokens"])
    p.add_argument("words", nargs="*")
    add_filters(p)
    p.add_argument("--limit", type=int, default=60)
    p.set_defaults(func=cmd_tags)
    p = sub.add_parser("packs", help="lister les packs, ou -o planche.png pour voir le style d'un seul")
    p.add_argument("words", nargs="*"), p.add_argument("-o", "--output")
    p.set_defaults(func=cmd_packs)
    sub.add_parser("info").set_defaults(func=cmd_info)
    return top


def main(argv=None):
    """Point d'entrée de la commande `mapkit`."""
    arguments, extra = parser().parse_known_args(argv)
    if extra and hasattr(arguments, "words"):
        arguments.words += [word for word in extra if not word.startswith("-")]
    try:
        arguments.func(arguments)
    except (AssetError, SpecError) as error:
        sys.exit(f"erreur : {error}")


if __name__ == "__main__":
    main()
