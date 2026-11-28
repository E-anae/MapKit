"""Soleil de la météo : une direction et une longueur d'ombre pour toute la carte (objets, murs, bois).

`weather.sun` : `{"direction" (degrés, où tombent les ombres : 0 est, 90 sud), "length" (cases d'ombre par case de
hauteur, 0.5 vers midi, 2 à 3 au soleil couchant), "softness" (flou des ombres, multiplié), "shadows" (opacité des
ombres, multipliée), "color", "intensity" (teinte chaude de la lumière hors des nuages)}`. Sans soleil déclaré, les
ombres gardent leurs réglages propres (objets vers le sud-est, murs et bois à 60 degrés)."""
import math

from .raster import direction_offset

DEFAULT_SUN = {"direction": 45, "length": 0.5, "softness": 1.0, "shadows": 1.0, "color": "#ffe3b3", "intensity": 0.0}
REFERENCE_LENGTH = 0.5  # longueur pour laquelle les ombres gardent la taille réglée sans soleil
OBJECT_DIRECTION = 45  # ombres d'objets sans soleil : vers le sud-est


def sun_of(spec):
    """Soleil complété de ses valeurs par défaut, ou None si la carte n'en déclare pas."""
    sun = (spec.get("weather") or {}).get("sun")
    return {**DEFAULT_SUN, **sun} if sun else None


def shadow_vector(sun, length_cells, ppc, direction=OBJECT_DIRECTION):
    """Décalage (px) d'une ombre réglée à `length_cells` sans soleil : tournée et allongée par le soleil."""
    if sun:
        direction = sun["direction"]
        length_cells *= sun["length"] / REFERENCE_LENGTH
    return direction_offset(direction, length_cells * ppc)


def height_vector(sun, height, ppc):
    """Décalage (px) du bout de l'ombre d'un objet haut de `height` cases."""
    sun = sun or DEFAULT_SUN
    return direction_offset(sun["direction"], height * sun["length"] * ppc)


def shade(sun, blur_px, opacity):
    """Flou et opacité d'une ombre, adoucis ou renforcés par le soleil."""
    if not sun:
        return blur_px, opacity
    return blur_px * sun["softness"], min(1.0, opacity * sun["shadows"])


def object_shadow(sun, offset_cells, blur_px, opacity, ppc, height=None):
    """Ombre d'un objet pour `sprites.place` : silhouette décalée, ou étirée depuis la base pour un objet haut."""
    blur_px, opacity = shade(sun, blur_px, opacity)
    if height:
        return (*height_vector(sun, height, ppc), blur_px, opacity, True)
    return (*shadow_vector(sun, offset_cells * math.sqrt(2), ppc), blur_px, opacity)
