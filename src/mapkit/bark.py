"""Bois vivant : tronc, branches et racines dessinés en écorce procédurale qui suit leur courbe.

Chaque groupe de `bark` est un champ de hauteur : chaque partie est un cylindre (une ligne et sa largeur,
qui peut s'affiner) ou un dôme (un seul point, pour une loupe ou une souche). Là où deux parties se
rejoignent, la plus haute l'emporte : les fourches et les tresses de racines se creusent d'elles-mêmes.
Le relief vient de ce champ (lumière du nord-ouest, comme l'ombre des murs), le grain de l'écorce est un
bruit étiré le long de chaque partie, et un trait sombre cerne le tout comme le reste de la galerie."""
import math

import numpy as np
from PIL import Image

from .geometry import SpecError, smooth_points
from .raster import hex_color, shadow_of
from .sun import shade, shadow_vector

WORK = 2  # le champ est calculé à 1/WORK de la résolution, puis interpolé
CHUNK = 384  # lignes de pixels traitées à la fois à pleine résolution
LIGHT = np.array([-0.42, -0.62, 0.66])
DEFAULTS = {"color": "#6b4a2f", "dark": "#24160d", "light": "#a8835a", "grain": 0.45, "outline": 0.07,
            "relief": 1.0, "seed": 1, "shadow": {"length": 0.55, "blur": 0.35, "opacity": 0.55, "direction": 60}}


def resample(points, widths):
    """Points de la ligne lissée tous les ~0.25 case, avec la demi-largeur interpolée le long de la ligne."""
    raw = [tuple(p) for p in points]
    lengths = np.concatenate([[0.0], np.cumsum([math.dist(a, b) for a, b in zip(raw, raw[1:])])])
    if not isinstance(widths, list):
        widths = [widths]
    if len(widths) == 1:
        widths = widths * 2
    stops = np.linspace(0, lengths[-1], len(widths))
    pts = smooth_points(raw, False) if len(raw) > 2 else raw
    dense = np.concatenate([[0.0], np.cumsum([math.dist(a, b) for a, b in zip(pts, pts[1:])])])
    radius = np.interp(dense / max(dense[-1], 1e-6) * lengths[-1], stops, widths) / 2
    return np.array(pts, dtype=np.float64), np.maximum(radius, 0.02), dense


class Field:
    """Champ de hauteur d'un groupe, en cases, sur une grille de travail ; garde pour chaque point la partie
    la plus haute : abscisse le long d'elle, position en travers, marge jusqu'à son bord."""

    def __init__(self, bounds, scale):
        self.x0, self.y0 = bounds[0], bounds[1]
        self.scale = scale
        w, h = max(2, math.ceil((bounds[2] - bounds[0]) * scale)), max(2, math.ceil((bounds[3] - bounds[1]) * scale))
        self.height = np.zeros((h, w), dtype=np.float32)
        self.along = np.zeros((h, w), dtype=np.float32)
        self.across = np.zeros((h, w), dtype=np.float32)
        self.margin = np.full((h, w), -1.0, dtype=np.float32)

    def window(self, x0, y0, x1, y1):
        """Tranches de la grille et coordonnées (cases) des centres de ses points dans la fenêtre donnée."""
        c0, r0 = max(0, int((x0 - self.x0) * self.scale)), max(0, int((y0 - self.y0) * self.scale))
        c1, r1 = min(self.height.shape[1], math.ceil((x1 - self.x0) * self.scale) + 1), min(self.height.shape[0], math.ceil((y1 - self.y0) * self.scale) + 1)
        if c1 <= c0 or r1 <= r0:
            return None
        ys, xs = np.mgrid[r0:r1, c0:c1].astype(np.float64)
        return (slice(r0, r1), slice(c0, c1)), self.x0 + (xs + 0.5) / self.scale, self.y0 + (ys + 0.5) / self.scale

    def merge(self, sl, h, margin, along, across):
        win = h > self.height[sl]
        for target, value in ((self.height, h), (self.along, along), (self.across, across)):
            target[sl] = np.where(win, value, target[sl])
        self.margin[sl] = np.maximum(self.margin[sl], margin)

    def add_line(self, pts, radius, dist, offset):
        """Une partie : chaque point prend le segment le plus proche de la ligne (pas le plus haut, sinon une
        partie qui s'affine figerait son grain sur le bout le plus large), puis la partie rejoint le groupe.
        Un segment ne regarde que sa fenêtre : le plus proche segment d'un point du bois est toujours à portée."""
        reach = float(radius.max())
        found = self.window(pts[:, 0].min() - reach, pts[:, 1].min() - reach, pts[:, 0].max() + reach, pts[:, 1].max() + reach)
        if not found:
            return
        (rows, cols), xs, ys = found
        best = np.full(xs.shape, np.inf)
        along, side, r = np.zeros(xs.shape), np.zeros(xs.shape), np.ones(xs.shape)
        for i in range(len(pts) - 1):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            seg = max(radius[i], radius[i + 1])
            r0 = max(0, int((min(ay, by) - seg - self.y0) * self.scale) - rows.start)
            r1 = min(xs.shape[0], int((max(ay, by) + seg - self.y0) * self.scale) + 2 - rows.start)
            c0 = max(0, int((min(ax, bx) - seg - self.x0) * self.scale) - cols.start)
            c1 = min(xs.shape[1], int((max(ax, bx) + seg - self.x0) * self.scale) + 2 - cols.start)
            if r1 <= r0 or c1 <= c0:
                continue
            w = (slice(r0, r1), slice(c0, c1))
            px, py = xs[w], ys[w]
            ex, ey = bx - ax, by - ay
            length = math.hypot(ex, ey) or 1e-6
            u = np.clip(((px - ax) * ex + (py - ay) * ey) / (length * length), 0, 1)
            d = np.hypot(px - (ax + u * ex), py - (ay + u * ey))
            closer = d < best[w]
            best[w] = np.where(closer, d, best[w])
            along[w] = np.where(closer, dist[i] + u * length + offset, along[w])
            side[w] = np.where(closer, ((px - ax) * ey - (py - ay) * ex) / length, side[w])
            r[w] = np.where(closer, radius[i] + (radius[i + 1] - radius[i]) * u, r[w])
        best = np.where(np.isfinite(best), best, 1e6)
        h = np.sqrt(np.clip(r * r - best * best, 0, None))
        across = r * np.arcsin(np.clip(side / r, -1, 1))
        self.merge((rows, cols), h.astype(np.float32), (r - best).astype(np.float32), along.astype(np.float32), across.astype(np.float32))

    def add_dome(self, c, r):
        found = self.window(c[0] - r, c[1] - r, c[0] + r, c[1] + r)
        if not found:
            return
        sl, xs, ys = found
        dist = np.hypot(xs - c[0], ys - c[1])
        h = np.sqrt(np.clip(r * r - dist * dist, 0, None))
        # sur une loupe, les fibres tournent autour du centre : cernes concentriques
        self.merge(sl, h.astype(np.float32), (r - dist).astype(np.float32), ((xs + ys) * 0.3).astype(np.float32), dist.astype(np.float32))


def build_field(parts, ppc):
    lines = []
    for part in parts:
        if "points" not in part or "width" not in part:
            raise SpecError(f"une partie de `bark` veut `points` et `width` : {part}")
        lines.append(resample(part["points"], part["width"]))
    xs = np.concatenate([pts[:, 0] for pts, _, _ in lines])
    ys = np.concatenate([pts[:, 1] for pts, _, _ in lines])
    pad = max(float(r.max()) for _, r, _ in lines) + 1
    field = Field((xs.min() - pad, ys.min() - pad, xs.max() + pad, ys.max() + pad), ppc / WORK)
    for (pts, radius, dist), part in zip(lines, parts):
        offset = part.get("grain_offset", len(pts) * 7.31)  # chaque partie a son propre départ de grain
        if len(pts) == 1:
            field.add_dome(pts[0], radius[0])
            continue
        field.add_line(pts, radius, dist, offset)
    return field


def noise_table(seed, size=256):
    return np.random.default_rng(seed).random((size, size)).astype(np.float32)


def value_noise(table, u, v):
    """Bruit lisse (0..1) aux coordonnées réelles u, v : table périodique interpolée."""
    n = table.shape[0]
    iu, iv = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
    fu, fv = u - iu, v - iv
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    iu, iv = iu % n, iv % n
    ju, jv = (iu + 1) % n, (iv + 1) % n
    top = table[iv, iu] * (1 - fu) + table[iv, ju] * fu
    bottom = table[jv, iu] * (1 - fu) + table[jv, ju] * fu
    return top * (1 - fv) + bottom * fv


def fbm(table, u, v, octaves=3):
    total, amp, weight = 0.0, 1.0, 0.0
    for octave in range(octaves):
        total = total + value_noise(table, u * 2 ** octave + octave * 17.3, v * 2 ** octave + octave * 5.1) * amp
        weight += amp
        amp *= 0.5
    return total / weight


def bilinear(grid, fy, fx):
    """Valeurs de `grid` aux positions réelles (lignes fy, colonnes fx), interpolées."""
    h, w = grid.shape
    fy, fx = np.clip(fy, 0, h - 1.001), np.clip(fx, 0, w - 1.001)
    y0, x0 = fy.astype(np.int64), fx.astype(np.int64)
    dy, dx = fy - y0, fx - x0
    return (grid[y0, x0] * (1 - dx) + grid[y0, x0 + 1] * dx) * (1 - dy) + (grid[y0 + 1, x0] * (1 - dx) + grid[y0 + 1, x0 + 1] * dx) * dy


def box(grid, radius, axis):
    pad = [(0, 0), (0, 0)]
    pad[axis] = (radius + 1, radius)
    total = np.cumsum(np.pad(grid, pad, mode="edge"), axis=axis, dtype=np.float64)
    upper = np.take(total, range(2 * radius + 1, total.shape[axis]), axis=axis)
    lower = np.take(total, range(0, total.shape[axis] - 2 * radius - 1), axis=axis)
    return ((upper - lower) / (2 * radius + 1)).astype(np.float32)


def smooth(grid, radius, passes=3):
    """Flou quasi gaussien d'un tableau de réels (trois flous en boîte dans chaque sens)."""
    for _ in range(passes):
        grid = box(box(grid, radius, 0), radius, 1)
    return grid


def shading(field, ppc, relief):
    """Éclairage (1 = à plat) et creux (0..1) du champ de hauteur, sur la grille de travail."""
    gy, gx = np.gradient(field.height * field.scale)
    normal = np.stack([-gx * relief, -gy * relief, np.ones_like(gx)], axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    light = LIGHT / np.linalg.norm(LIGHT)
    lambert = np.clip(normal @ light, 0, 1) / light[2]
    soft = smooth(field.height, max(1, round(0.45 * field.scale)))
    cavity = np.clip((soft - field.height) * 0.9, 0, 0.75)
    return (0.3 + 0.7 * lambert).astype(np.float32), cavity.astype(np.float32)


def bark_pattern(table, along, across, wx, wy, grain):
    """Écorce : des fibres sombres continues qui suivent la partie et ondulent, coupées par endroits,
    des plaques plus claires entre elles, et de grandes taches de couleur."""
    warp = fbm(table, along / 3.0, across / 1.4) - 0.5
    phase = across / grain + warp * 4.0 + (fbm(table, along / 7.0 + 31, across / 4.0 + 13, 2) - 0.5) * 3.0
    wave = 0.5 + 0.5 * np.cos(phase * 2 * math.pi)
    breaks = np.clip((fbm(table, along / 1.6 + 70, across / (grain * 1.5) + 70, 2) - 0.32) * 4, 0, 1)
    fissure = np.clip((wave - 0.8) / 0.2, 0, 1) ** 1.1 * breaks
    ridge = np.clip((wave - 0.55) / 0.2, 0, 1) * np.clip((0.8 - wave) / 0.08, 0, 1) * breaks  # lèvre claire au bord de la fente
    plates = fbm(table, along / 1.2 + 40, across / (grain * 1.2) + 40, 2) + ridge * 0.35
    patches = fbm(table, wx / 5 + 90, wy / 5 + 90, 2)
    return fissure, plates, patches


def colorize(style, fissure, plates, patches, shade, cavity, ink):
    base, dark, light = (np.array(hex_color(style[k])[:3], dtype=np.float32) for k in ("color", "dark", "light"))
    tone = (patches - 0.5)[..., None] * 0.5 + (plates - 0.5)[..., None] * 0.6
    rgb = base + np.where(tone > 0, tone * (light - base), -tone * (dark - base) * 0.6)
    rgb = rgb + (dark - rgb) * (fissure[..., None] * 0.9)
    moss = style.get("moss")
    if moss:
        amount = np.clip((patches - 1 + moss.get("amount", 0.3) * 1.6) * 3, 0, 1) * np.clip(shade - 0.9, 0, 1) * 3
        rgb = rgb + (np.array(hex_color(moss.get("color", "#5f6b2c"))[:3], dtype=np.float32) - rgb) * np.clip(amount, 0, 0.8)[..., None]
    rgb = rgb * shade[..., None] * (1 - cavity[..., None])
    return rgb + (dark * 0.6 - rgb) * ink[..., None]


def paint(field, style, ppc, table):
    """Image RGBA du groupe à pleine résolution, et sa position (px) sur la carte."""
    shade, cavity = shading(field, ppc, style["relief"])
    left, top = round(field.x0 * ppc), round(field.y0 * ppc)
    h_grid, w_grid = field.height.shape
    width, height = w_grid * WORK, h_grid * WORK
    out = np.zeros((height, width, 4), dtype=np.uint8)
    cols = np.arange(width, dtype=np.float64)
    for row0 in range(0, height, CHUNK):
        rows = np.arange(row0, min(height, row0 + CHUNK), dtype=np.float64)
        py, px = np.meshgrid(rows, cols, indexing="ij")
        fy, fx = (py + 0.5) / WORK - 0.5, (px + 0.5) / WORK - 0.5
        margin = bilinear(field.margin, fy, fx)
        wood = margin > -1 / ppc
        if not wood.any():
            continue
        fy, fx, py, px, margin = fy[wood], fx[wood], py[wood], px[wood], margin[wood]
        sample = {name: bilinear(getattr(field, name), fy, fx) for name in ("along", "across")}
        fissure, plates, patches = bark_pattern(table, sample["along"], sample["across"], (left + px) / ppc, (top + py) / ppc, style["grain"])
        ink = np.clip(1 - margin / max(style["outline"], 1e-3), 0, 1)
        rgb = colorize(style, fissure, plates, patches, bilinear(shade, fy, fx), bilinear(cavity, fy, fx), ink)
        block = out[row0:row0 + len(rows)]
        block[wood, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
        block[wood, 3] = (np.clip(margin * ppc + 0.5, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA"), (left, top)


def draw_bark(ctx, canvas, groups):
    """Chaque groupe : son ombre portée, puis son bois."""
    for spec in groups:
        style = {**DEFAULTS, **spec, "shadow": spec.get("shadow", DEFAULTS["shadow"])}
        field = build_field(spec.get("parts", []), ctx.ppc)
        image, (left, top) = paint(field, style, ctx.ppc, noise_table(style["seed"]))
        layer = Image.new("RGBA", canvas.size)
        layer.alpha_composite(image, (max(0, left), max(0, top)), (max(0, -left), max(0, -top)))
        if style["shadow"]:
            cfg = {**DEFAULTS["shadow"], **style["shadow"]}
            offset = shadow_vector(ctx.sun, cfg["length"], ctx.ppc, cfg["direction"])
            canvas.alpha_composite(shadow_of(layer, offset, *shade(ctx.sun, cfg["blur"] * ctx.ppc, cfg["opacity"])))
        canvas.alpha_composite(layer)
