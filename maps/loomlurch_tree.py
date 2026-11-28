"""Loomlurch : le bois de l'arbre tombé, en parties de `bark` (lignes en cases et largeurs du pied au bout).

Le tronc suit la file des pièces (L3 dans la souche, L4, L7, L10, L11, L13, L14) et doit les couvrir ;
les branches et racines reprennent celles de la carte du livre. Les ponts de racines (L1) sont des
tresses de trois brins qui enjambent le lit de rivière."""
import math
import random

from shapely.geometry import Point
from shapely.ops import unary_union

TRUNK = {
    "points": [[18.7, 64.4], [20.4, 61.2], [23, 55.5], [26.8, 49.5], [30, 44], [32.4, 38.6], [35.2, 33.8], [38.5, 28.6],
               [41.9, 23], [44.6, 18.2], [47.2, 13.6], [49.8, 9], [51.8, 5.2], [53.6, 1.2], [55.2, -2.5], [56.5, -5]],
    "width": [12.6, 13.4, 13, 12.6, 12.4, 12.2, 11.8, 11.6, 12, 11.2, 10.8, 10.6, 10.4, 9.6, 8.8, 8.2],
}

SWELLINGS = [
    {"points": [[26, 45], [27.4, 40.2], [29, 34.5]], "width": [8.6, 10.2, 7.6]},  # le lobe qui porte L9, fibres le long du tronc
    {"points": [[41.9, 23], [44.2, 25.5]], "width": [10.5, 6]},
]

BRANCHES = [
    # grande branche ouest, au pied de laquelle se tient le cheval à bascule (L6)
    {"points": [[40, 21.5], [37.6, 17], [35.6, 12], [34.2, 6.5], [33.2, 1.5], [32.5, -3]], "width": [5.8, 4.6, 3.8, 3.2, 2.6, 2.2]},
    {"points": [[35.4, 11.2], [32.5, 9.5], [29.8, 6.2], [28.6, 3]], "width": [2.2, 1.4, 0.8, 0.25]},
    {"points": [[34.0, 4.5], [31.2, 2.5], [29.5, -0.5]], "width": [1.6, 0.9, 0.25]},
    {"points": [[37.0, 15.6], [34.2, 15.0], [31.6, 13.2], [30.0, 13.8]], "width": [1.8, 1.0, 0.5, 0.2]},
    {"points": [[36.0, 13.5], [38.4, 10.5], [39.0, 7.8]], "width": [1.4, 0.7, 0.2]},
    # branche est, de L7 vers le champ des redcaps
    {"points": [[36, 37], [41, 36], [46, 35.2], [51, 34.6], [56, 35.6], [60, 37.4], [64.5, 39]], "width": [5.4, 4.2, 3.6, 3.2, 2.6, 2.0, 1.6]},
    {"points": [[47.5, 35], [50.5, 31.8], [53.6, 30.4], [55.8, 28.4]], "width": [1.8, 1.2, 0.7, 0.2]},
    {"points": [[55, 35.5], [58, 39.2], [61.5, 40.8]], "width": [1.3, 0.7, 0.2]},
    {"points": [[42, 36.2], [44.5, 39.5], [44.6, 42.2]], "width": [1.6, 0.9, 0.25]},
    # branche nord-est, de L13 vers l'étang
    {"points": [[48.6, 15.4], [53, 13.6], [57.5, 11.8], [61.5, 10.6], [65, 10.4]], "width": [4.8, 3.6, 2.8, 2.0, 1.6]},
    {"points": [[56.5, 12.2], [58.6, 8.8], [60.6, 7.6]], "width": [1.2, 0.6, 0.2]},
    {"points": [[60, 11], [62, 13.6], [63.5, 14.4]], "width": [0.9, 0.5, 0.15]},
    # moignons noueux
    {"points": [[45.5, 24.5], [49.5, 24.8], [52.5, 27], [55, 26.2]], "width": [3.0, 2.0, 1.2, 0.35]},
    {"points": [[49.8, 24.9], [51.5, 21.8], [53.8, 20.8]], "width": [1.2, 0.6, 0.2]},
    {"points": [[34.5, 31], [31.5, 29.6], [29.6, 30.4]], "width": [2.6, 1.2, 0.3]},
    {"points": [[38.4, 24.5], [35.8, 25.5], [34.6, 27.6]], "width": [2.4, 1.2, 0.3]},
    # cime cassée, qui sort de la carte
    {"points": [[53.4, 2.5], [57.5, -0.5], [60, -3]], "width": [4.0, 3.0, 2.5]},
    {"points": [[50.5, 1], [47.5, -1.5], [46, -4]], "width": [3.0, 2.2, 1.8]},
]

def fan(center, heading, spread, count, seed):
    """Souche : des racines épaisses qui partent toutes du centre, en éventail autour de `heading` (degrés),
    serpentent et s'affinent ; leur réunion forme la motte."""
    rng = random.Random(seed)
    roots = []
    for k in range(count):
        angle = math.radians(heading - spread / 2 + spread * (k + rng.uniform(0.25, 0.75)) / count)
        length = rng.uniform(11, 17)
        bend, amp, freq = rng.uniform(-0.45, 0.45), rng.uniform(0.6, 1.3), rng.uniform(1.2, 2.0)
        pts = []
        for i in range(9):
            t = i / 8
            a = angle + bend * t * t
            d = 4.6 + length * t  # chaque racine naît sous le bord du bout du tronc
            wobble = math.sin(t * math.pi * freq + k * 1.7) * amp * t
            pts.append([round(center[0] + math.cos(a) * d - math.sin(a) * wobble, 2), round(center[1] + math.sin(a) * d + math.cos(a) * wobble, 2)])
        base = rng.uniform(6.4, 7.6)
        roots.append({"points": pts, "width": [base, base * 0.72, base * 0.46, base * 0.32, base * 0.22, base * 0.15, base * 0.09, 0.3, 0.1]})
        roots.append(rootlet(pts[4], angle + bend * 0.25 + rng.choice((-1, 1)) * rng.uniform(0.6, 1.0), rng.uniform(3.5, 5.5), base * 0.13))
    return roots


def rootlet(start, angle, length, width):
    """Radicelle qui part d'une grosse racine, de biais."""
    pts = [[round(start[0] + math.cos(angle + 0.15 * t) * length * t, 2), round(start[1] + math.sin(angle + 0.15 * t) * length * t, 2)]
           for t in (0, 0.35, 0.7, 1.0)]
    return {"points": pts, "width": [width, width * 0.6, width * 0.3, 0.1]}


ROOTS = fan((18.7, 64.4), 120, 235, 11, seed=4)


def braid(start, end, strands=3, amplitude=0.7, period=3.6, width=1.1):
    """Pont de racines : `strands` brins qui se croisent le long de start-end, chacun déphasé."""
    length = math.dist(start, end)
    ux, uy = (end[0] - start[0]) / length, (end[1] - start[1]) / length
    steps = max(4, int(length / 0.8))
    out = []
    for k in range(strands):
        phase = 2 * math.pi * k / strands
        pts = []
        for i in range(steps + 1):
            t = i / steps
            off = amplitude * math.sin(2 * math.pi * t * length / period + phase)
            pts.append([round(start[0] + ux * t * length - uy * off, 2), round(start[1] + uy * t * length + ux * off, 2)])
        out.append({"points": pts, "width": [width * 1.3, width, width, width * 1.2], "grain_offset": 11.0 * k})
    return out


BRIDGES = braid((13.4, 67.0), (8.6, 81.5)) + braid((25.8, 65.2), (30.2, 81.5))
PARTS = [TRUNK] + SWELLINGS + BRANCHES + ROOTS


def interp(values, t):
    pos = t * (len(values) - 1)
    i = min(int(pos), len(values) - 2)
    return values[i] + (values[i + 1] - values[i]) * (pos - i)


def pieces(part):
    """Morceaux d'une partie de bois : (polygone shapely d'un tronçon entre deux points, largeur moyenne en cases)."""
    pts = part["points"]
    widths = part["width"] if isinstance(part["width"], list) else [part["width"]] * 2
    if len(pts) == 1:
        return [(Point(pts[0]).buffer(widths[0] / 2), widths[0])]
    out = []
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        wa, wb = interp(widths, i / (len(pts) - 1)), interp(widths, (i + 1) / (len(pts) - 1))
        out.append((unary_union([Point(a).buffer(wa / 2), Point(b).buffer(wb / 2)]).convex_hull, (wa + wb) / 2))
    return out


def cleared(parts, keep_out):
    """Les parties s'arrêtent avant `keep_out` (forme shapely : les enclos) et gardent leur affinement ; une partie
    qui n'y touche pas reste telle quelle, une qui y touche dès son pied disparaît."""
    out = []
    for part in parts:
        pts = part["points"]
        widths = part["width"] if isinstance(part["width"], list) else [part["width"]] * 2
        hit = next((i for i, p in enumerate(pts) if keep_out.distance(Point(p)) < interp(widths, i / max(1, len(pts) - 1)) / 2 + 0.3),
                   None)
        if hit is None:
            out.append(part)
        elif hit >= 2:
            out.append({**part, "points": pts[:hit], "width": [round(interp(widths, i / (hit - 1)), 2) for i in range(hit)]})
    return out
