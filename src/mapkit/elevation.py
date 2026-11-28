"""Hauteurs d'une carte vue de dessus (clé `elevation`) : un champ de hauteurs en cases, lu par le relief (`relief.py`),
les parois (`cliffs.py`), la clarté par la hauteur et la parallaxe des objets.

`{"base" (hauteur du sol, 0), "zones":[{"shape" (forme ou id de pièce),"height" (cases ; 1 case = 1,5 m),"slope"
(largeur de la pente en cases, 0 : à pic),"mode" ("set" remplace, "add" ajoute, "max" relève sans
jamais abaisser : parties d'un même relief qui se chevauchent),"noise" (bosses, cases),"grain","seed"}], "relief",
"cliffs", "depth", "parallax", "avoid" (formes ou ids de pièce où ni ombrage, ni ombre portée, ni paroi ne se
dessinent : une pièce montrée en coupe, sous un toit)}`. Les zones se posent dans l'ordre : une butte sur un plateau se
déclare après lui. Le champ est calculé à 1/HALF de la résolution."""
import numpy as np
from PIL import Image

from .geometry import SpecError
from .raster import geom_mask, noise_field
from .weather import put_rgb, region, rgb_of

KEYS = {"base", "zones", "relief", "cliffs", "depth", "parallax", "avoid"}
ZONE_KEYS = {"shape", "height", "slope", "mode", "noise", "grain", "seed", "comment"}
HALF = 2
SLOPE_PX = 6  # pixels de la grille réduite par demi-pente : assez pour un ombrage lisse
DEFAULT_DEPTH = {"ref": 0.0, "light": 0.05, "dark": 0.12, "haze": "#4a5566", "haze_per_cell": 0.1, "max_haze": 0.6}
DEFAULT_PARALLAX = {"scale": 0.04, "max": 1.3}


def check_elevation(cfg):
    if not isinstance(cfg, dict) or set(cfg) - KEYS:
        raise SpecError(f"elevation : clés admises {sorted(KEYS)}, reçu {cfg!r}")
    for zone in cfg.get("zones", []):
        if "shape" not in zone or "height" not in zone or set(zone) - ZONE_KEYS:
            raise SpecError(f"une zone d'`elevation` veut shape et height (clés admises {sorted(ZONE_KEYS)}) : {zone}")
        if zone.get("mode", "set") not in ("set", "add", "max"):
            raise SpecError(f"`mode` d'une zone d'`elevation` : set, add ou max, reçu {zone['mode']!r}")


class Heights:
    """Champ de hauteurs (cases) à 1/HALF de la résolution ; `visible` y ajoute la hauteur montrée par les parois."""

    def __init__(self, ctx, field, cfg):
        self.cfg = cfg
        self.field = field
        self.visible = field
        self.px = ctx.ppc / HALF  # pixels du champ par case
        self.full_size = ctx.size

    def at(self, x, y):
        """Hauteur (cases) au point (x, y) en cases."""
        h, w = self.field.shape
        return float(self.field[min(h - 1, max(0, int(y * self.px))), min(w - 1, max(0, int(x * self.px)))])

    def upsample(self, array, low=0.0, high=1.0):
        """Tableau du champ remis à la taille de l'image, en flottants."""
        img = Image.fromarray(np.clip(array, low, high).astype(np.float32), "F")
        return np.clip(np.asarray(img.resize(self.full_size, Image.BICUBIC), dtype=np.float32), low, high)


def zone_mask(ctx, zone, size, px):
    """Part 0..1 de la zone en chaque point du champ ; `slope` adoucit le bord en pente.

    Une pente large est lisse : elle se calcule sur une grille réduite (SLOPE_PX pixels par demi-pente) puis
    s'agrandit, ce qui rend le calcul indépendant de la résolution."""
    slope = zone.get("slope", 0) * px
    shrink = max(1.0, slope / 2 / SLOPE_PX)
    small = (max(2, round(size[0] / shrink)), max(2, round(size[1] / shrink)))
    mask = np.asarray(geom_mask(small, ctx.geom(zone["shape"]), px / shrink), dtype=np.float32) / 255
    if slope > 0.5:
        # en flottants (un masque 8 bits ferait des marches visibles dans l'ombrage) ; le flou centré sur le bord
        # ferait déborder la pente : on rétrécit d'abord le masque de la moitié de la pente
        radius = slope / 2 / shrink
        mask = np.clip((blur_array(mask, radius) - 0.5) * 2, 0, 1)
        mask = np.clip(blur_array(mask, radius), 0, 1)
    if shrink > 1:
        mask = np.clip(np.asarray(Image.fromarray(mask, "F").resize(size, Image.BILINEAR), dtype=np.float32), 0, 1)
    mask[mask < 1e-3] = 0
    return mask


def build_heights(ctx, spec):
    """Champ de hauteurs de la carte, rangé dans `ctx.heights` ; None si la carte ne déclare pas d'`elevation`."""
    cfg = spec.get("elevation")
    if not cfg:
        return None
    px = ctx.ppc / HALF
    size = (max(2, round(ctx.size[0] / HALF)), max(2, round(ctx.size[1] / HALF)))
    field = np.full((size[1], size[0]), float(cfg.get("base", 0)), dtype=np.float32)
    for zone in cfg.get("zones", []):
        mask = zone_mask(ctx, zone, size, px)
        height = np.float32(zone["height"])
        if zone.get("noise"):
            height = height + noise_field(size, zone.get("grain", 3) * px, zone.get("seed", 1)) * zone["noise"]
        if zone.get("mode", "set") == "add":
            field += height * mask
        elif zone.get("mode") == "max":
            field = np.maximum(field, field * (1 - mask) + height * mask)
        else:
            field = field * (1 - mask) + height * mask
    ctx.heights = Heights(ctx, np.round(field, 3), cfg)  # arrondi : le flou laisse des miettes qui feraient des courbes
    return ctx.heights


def blur_array(array, radius_px):
    """Flou d'un tableau de flottants : trois passes de moyenne glissante, proche d'un flou gaussien de rayon `radius_px`."""
    r = int(round(radius_px / 1.7))
    if r < 1:
        return array
    out = array.astype(np.float32)
    for axis in (0, 1):
        for _ in range(3):
            pad = np.pad(out, [(r + 1, r) if a == axis else (0, 0) for a in (0, 1)], mode="edge")
            total = np.cumsum(pad, axis=axis, dtype=np.float64)
            hi = np.take(total, range(2 * r + 1, total.shape[axis]), axis=axis)
            lo = np.take(total, range(0, total.shape[axis] - 2 * r - 1), axis=axis)
            out = ((hi - lo) / (2 * r + 1)).astype(np.float32)
    return out


def open_air(ctx):
    """Part 0..1 de la carte où le relief se dessine : 1 partout sauf dans `elevation.avoid`, à pleine résolution."""
    avoid = ctx.heights.cfg.get("avoid") or []
    if not avoid:
        return None
    return region(ctx, avoid=avoid, feather=0.15)


def shifted(array, dx, dy, fill):
    """`out[y, x] = array[y + dy, x + dx]`, `fill` hors du tableau."""
    h, w = array.shape
    out = np.full_like(array, fill)
    xs, xd = (slice(dx, w), slice(0, w - dx)) if dx >= 0 else (slice(0, w + dx), slice(-dx, w))
    ys, yd = (slice(dy, h), slice(0, h - dy)) if dy >= 0 else (slice(0, h + dy), slice(-dy, h))
    if abs(dx) < w and abs(dy) < h:
        out[yd, xd] = array[ys, xs]
    return out


def march(heights, direction, ratio, threshold=0.05):
    """Ce qui dépasse en remontant `direction` (vecteur unité, en pixels du champ) : un point est couvert s'il existe
    une distance t (cases) où la hauteur dépasse la sienne d'au moins t / `ratio`. Rend (couvert, distance du premier
    bord en cases, plus grand dépassement en cases), tous à la taille du champ.

    Sert à l'ombre portée du relief (direction : vers le soleil, ratio : longueur d'ombre par case de hauteur) et aux
    parois vues en biais (direction : vers le haut de l'image, ratio : paroi montrée par case de hauteur)."""
    field = heights.field
    drop = float(field.max() - field.min())
    covered = np.zeros(field.shape, dtype=bool)
    first = np.full(field.shape, np.inf, dtype=np.float32)
    rise = np.zeros(field.shape, dtype=np.float32)
    if drop <= threshold or ratio <= 0:
        return covered, first, rise
    step = max(1.0, heights.px / 24)
    for k in range(1, int(drop * ratio * heights.px / step) + 2):
        t_px = k * step
        dx, dy = round(direction[0] * t_px), round(direction[1] * t_px)
        diff = shifted(field, dx, dy, -1e9) - field
        t = t_px / heights.px
        hit = diff >= max(t / ratio, threshold)
        first = np.where(hit & ~covered, t, first)
        rise = np.maximum(rise, np.where(hit, diff, 0))
        covered |= hit
    return covered, first, rise


def depth_shade(ctx, canvas):
    """Clarté par la hauteur (`elevation.depth`) : ce qui est haut s'éclaircit, ce qui est bas s'assombrit et se voile
    (`haze`), objets compris. `{"ref" (hauteur neutre),"light" (gain par case au-dessus),"dark" (perte par case en
    dessous),"haze","haze_per_cell","max_haze"}`. Lit la hauteur montrée par les parois (le haut d'une paroi est clair)."""
    heights = ctx.heights
    cfg = heights.cfg.get("depth") if heights else False
    if heights is None or cfg is False:
        return
    cfg = {**DEFAULT_DEPTH, **(cfg if isinstance(cfg, dict) else {})}
    rel = heights.upsample(heights.visible - cfg["ref"], -20, 20)
    gain = np.where(rel >= 0, 1 + np.minimum(rel * cfg["light"], 0.35), np.maximum(1 + rel * cfg["dark"], 0.25))
    haze = np.clip(-rel * cfg["haze_per_cell"], 0, cfg["max_haze"])[..., None]
    rgb = np.asarray(canvas.convert("RGB"), dtype=np.float32) * gain[..., None]
    put_rgb(canvas, rgb * (1 - haze) + rgb_of(cfg["haze"]) * 255 * haze)


def parallax(ctx, x, y):
    """Facteur de taille d'un objet posé en (x, y) : plus grand en hauteur, plus petit au fond d'un creux
    (`elevation.parallax` `{"scale" (par case au-dessus de `depth.ref`),"max"}`, false pour l'éteindre)."""
    heights = ctx.heights
    cfg = heights.cfg.get("parallax") if heights else False
    if heights is None or cfg is False:
        return 1.0
    cfg = {**DEFAULT_PARALLAX, **(cfg if isinstance(cfg, dict) else {})}
    depth = heights.cfg.get("depth")
    ref = depth.get("ref", 0.0) if isinstance(depth, dict) else 0.0
    return float(min(cfg["max"], max(1 / cfg["max"], 1 + (heights.at(x, y) - ref) * cfg["scale"])))
