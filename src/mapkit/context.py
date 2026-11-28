"""État partagé d'un rendu : taille, échelle, notes sur les requêtes résolues, murs qui arrêtent la lumière."""
from dataclasses import dataclass, field

from . import catalog
from .geometry import SpecError, shape


@dataclass
class Context:
    cols: float
    rows: float
    ppc: int
    notes: list = field(default_factory=list)
    geoms: dict = field(default_factory=dict)
    occluders: list = field(default_factory=list)
    portal_gaps: list = field(default_factory=list)
    wall_layer_pieces: int = 0
    props: dict = field(default_factory=dict)
    sun: dict = None  # soleil de la météo (direction et longueur des ombres), None sans soleil déclaré
    heights: object = None  # champ de hauteurs de `elevation` (elevation.Heights), None sans relief déclaré

    @property
    def size(self):
        return round(self.cols * self.ppc), round(self.rows * self.ppc)

    def texture(self, ref, kinds=None):
        """Texture désignée par un identifiant ou une requête ; `kinds` : types admis."""
        item = catalog.resolve("textures", ref, kind=None if kinds is None or len(kinds) != 1 else kinds[0], notes=self.notes)
        if kinds and item["kind"] not in kinds:
            raise SpecError(f"{item['id']} est de type {item['kind']}, il faut {'/'.join(kinds)}")
        return item

    def obj(self, ref):
        return catalog.resolve("objects", ref, notes=self.notes)

    def geom(self, spec):
        """Forme du fichier, ou une pièce déjà déclarée par son id."""
        if isinstance(spec, str):
            if spec not in self.geoms:
                raise SpecError(f"pièce inconnue : {spec!r} (connues : {', '.join(self.geoms) or 'aucune'})")
            return self.geoms[spec]
        return shape(spec)
