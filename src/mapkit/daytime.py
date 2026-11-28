"""Heure du jour (`weather.time`) : un préréglage qui remplit le soleil de la météo et l'ambiance de la lumière.

`"dawn"`, `"morning"`, `"noon"`, `"afternoon"`, `"dusk"` ou `"night"`. Ce que le fichier donne lui-même (`weather.sun`,
`lighting.ambient`, `lighting.ambient_intensity`) l'emporte sur le préréglage, clé par clé : `"time": "dusk"` avec
`"sun": {"direction": 300}` garde la lumière du couchant et change seulement le sens des ombres. Les zones et les sources
de `lighting` ne changent pas. La carte reste lisible : l'ambiance ne descend pas sous 0,85, la nuit se dit par sa
couleur (règle « lisible d'abord » du README)."""
from .geometry import SpecError

# direction : où tombent les ombres (0 est, 90 sud) ; le soleil se lève à l'est, donc les ombres de l'aube vont vers l'ouest.
PRESETS = {
    "dawn": ({"direction": 190, "length": 2.2, "color": "#ffd0b4", "intensity": 0.22, "softness": 1.2, "shadows": 0.85}, "#efe0d8", 0.92),
    "morning": ({"direction": 215, "length": 1.0, "color": "#fff0d2", "intensity": 0.18}, "#fbf5ec", 1.0),
    "noon": ({"direction": 80, "length": 0.35, "color": "#fff6e2", "intensity": 0.12, "shadows": 1.1}, "#ffffff", 1.0),
    "afternoon": ({"direction": 325, "length": 1.0, "color": "#ffe6bf", "intensity": 0.22}, "#fdf3e6", 1.0),
    "dusk": ({"direction": 350, "length": 2.6, "color": "#ffbf94", "intensity": 0.28, "softness": 1.3}, "#ead8cc", 0.9),
    "night": ({"direction": 60, "length": 0.7, "color": "#b9c8f0", "intensity": 0.12, "softness": 1.3, "shadows": 0.8}, "#8e9dcb", 0.85),
}


def with_time(spec):
    """Copie de `spec` où `weather.time` a rempli `weather.sun` et l'ambiance de `lighting` ; `spec` sans heure : inchangée."""
    weather = spec.get("weather") or {}
    name = weather.get("time")
    if not name:
        return spec
    if name not in PRESETS:
        raise SpecError(f"weather.time : une de {sorted(PRESETS)}, reçu {name!r}")
    sun, ambient, intensity = PRESETS[name]
    lighting = {"ambient": ambient, "ambient_intensity": intensity, **(spec.get("lighting") or {})}
    return {**spec, "weather": {**weather, "sun": {**sun, **(weather.get("sun") or {})}}, "lighting": lighting}
