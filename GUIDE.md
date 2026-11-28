# Guide : faire une belle carte avec mapkit

Outil : ce dépôt (Python, Pillow, numpy, shapely ; `pip install -r requirements.txt`). Galerie de textures et d'objets : voir le README (`MAPKIT_GALLERY`). Format complet du fichier : `README.md` ; ce guide dit comment s'en servir pour que le rendu soit au moins aussi beau que la référence. Les commandes se lancent depuis la racine du dépôt.

Une carte se garde comme un script `maps/<nom>.py` qui écrit `<nom>.json` (modèle : `maps/cromlech_serrebourg.py`), puis `cli.py render`. Le script se décrit dans la section « Cartes construites » du README.

## 1. Partir d'une référence, pas d'une idée

Le croquis de l'utilisateur n'est pas un plan à interpréter : c'est l'objectif visuel. Ce qui est sur le croquis (formes, contrastes, couleurs, tailles des choses) doit se retrouver sur la carte, en mieux.

- **Mesurer le croquis** : taille en pixels divisée par les pixels par case donne `size` (les notes de campagne disent « 1 case = 70 px » : `ppc` 70). Poser une grille sur le croquis pour relever chaque élément en cases :
  ```bash
  python3 -c "from PIL import Image,ImageDraw;im=Image.open('croquis.jpg').convert('RGB');d=ImageDraw.Draw(im);p=70
  [d.line([(x,0),(x,im.height)],fill=(255,0,0)) for x in range(0,im.width,p*5)];[d.line([(0,y),(im.width,y)],fill=(255,0,0)) for y in range(0,im.height,p*5)];im.thumbnail((1600,1600));im.save('grille.jpg')"
  ```
  (un trait toutes les 5 cases). Lister ensuite chaque élément : position, taille en cases, matière, couleur.
- **Relever la palette** du croquis (sol, eau, roche, végétation) et s'en servir pour les `tint` :
  ```bash
  python3 -c "from PIL import Image;im=Image.open('croquis.jpg').convert('RGB');x,y,w,h=0,0,300,300;print('#%02x%02x%02x'%im.crop((x,y,x+w,y+h)).resize((1,1),Image.BOX).getpixel((0,0)))"
  ```
- **Sans croquis**, regarder des cartes finies du même genre dans la galerie : `cli.py search maps <mot>` puis `cli.py sheet maps <mot> -o ref.png` (842 cartes : lac, pont, mine, forêt, taverne...). Elles montrent la densité d'objets, les bords et la lumière à viser.

## 2. Boucle de travail

1. **Choisir une famille** : `cli.py packs <mot>` liste les packs (thème, genre, textures par type, objets) ; `cli.py packs "Nom exact" -o style.png` montre un sol, des murs, des portes et des objets du pack. Un pack qui a sol, mur et objets donne une carte cohérente ; le compléter ensuite. WFW (`WFWMFRDX/`) et Natural Walls and Cliffs (`H0qJGoEK/`) vont ensemble et couvrent la plupart des extérieurs.
2. **Chercher** : `cli.py tags objects [mots] [--pack nom]` donne le vocabulaire de mots-clés ; `search objects --tag tables --tag wooden --not-tag broken` filtre (mot entier, pluriel admis). Les mots de la requête cherchent dans le nom, le pack et les mots-clés ; plusieurs mots doivent tous correspondre. Textures : `search textures <mot> --kind floor|wall|terrain|path|material|cave|portal`.
3. **Voir avant de choisir** : `cli.py sheet objects|textures <mot> [--pack] [--tag] -o planche.png`, puis lire la planche. Choisir par la vue, jamais par le nom : `boulder` peut être une boule lisse de dessin animé, `crystal` un cristal rouge, `stump` une souche brûlée.
4. **Tester une matière ou un réglage douteux sur une petite carte** (20x12 cases, `ppc` 48, rendu en 3 s) avant de le poser sur la grande.
5. **Écrire le script**, le lancer, rendre : `cli.py render maps/x.json -o maps/x.png`. Une carte qui a du relief (`elevation`) se vérifie d'abord par `cli.py heights maps/x.json -o hauteurs.png` : teintes d'altitude, courbes de niveau, parois en magenta, cote de chaque zone et quadrillage numéroté. Lire cette vue avant le rendu final : ce qui doit être en hauteur l'est-il, aucun objet du sol bas n'est-il posé sur une paroi.
6. **Comparer côte à côte avec la référence**, au même cadrage :
   ```bash
   python3 -c "from PIL import Image;a=Image.open('croquis.jpg').convert('RGB');b=Image.open('maps/x.png').convert('RGB').resize(a.size);c=Image.new('RGB',(a.width*2,a.height));c.paste(a);c.paste(b,(a.width,0));c.thumbnail((2400,2400));c.save('cote.jpg')"
   ```
   Lire `cote.jpg` et noter, pour chaque élément, ce que la référence fait mieux (contraste, netteté des bords, taille, couleur). Puis regarder les détails à pleine résolution : `render --crop x,y,l,h` (en cases).
7. Corriger et recommencer **jusqu'à ce que la carte ne perde plus la comparaison**, au moins 3 passages. Ne pas rendre une carte que la référence bat encore sur un point visible.

Une requête texte à la place d'un identifiant est acceptée, mais le rendu affiche l'identifiant retenu : le recopier dans le fichier.

## 3. Ce que mapkit sait faire, et quand s'en servir

Ordre de dessin : fond et `terrain`, `materials`, chemins `z` -2, `bark`, sols des pièces, chemins `z` -1, pièces `z` > 0, flaques et neige au sol, relief (ombrage des pentes, ombre portée, parois), objets `z` < 0, murs et leur ombre, portes, chemins `z` >= 0, objets `z` >= 0, `overlays`, saison, fumée, clarté par la hauteur, givre, nuages et soleil, lumière, `overlays` `after_light`, brouillard et pluie, flocons, cendres et braises, grille, `labels`.

### Sols et terrains (`background`, `terrain`)

Chaque couche : `texture`, `shape` (forme ou `"full"`), `opacity`, `tint` + `tint_strength`, `seed`.
- **Échelle de la texture** : `tile` (largeur d'une tuile en cases, sinon celle du catalogue), `scale` (multiplie), `offset` [x, y]. Une texture dont on voit la répétition ou les cellules (eau `water-01-a`, carrelage) se règle ici : regarder un crop à pleine résolution.
- **Bord** : `feather` (fondu, cases) et `roughness` (amplitude du bruit, cases), `grain` (taille du bruit). Le code n'affermit le bord que si `roughness` dépasse `feather` : `roughness` > `feather` donne un bord net et déchiqueté (rive, éboulis, herbe qui mord la terre) ; `feather` > `roughness` donne un fondu large et laiteux qui se lit comme de la brume. Pour un bord lisible : `feather` 0.2 à 0.5, `roughness` 0.8 à 2.
- **Taches sans dessiner de formes** : `mottle` `{"grain","cover","soft"}` (herbe, mousse, gravier, terre par plaques). Un grand sol n'est jamais un aplat : 3 ou 4 couches tachetées.
- **Profondeur** : `edge` `{"color","width","opacity"}` teinte le dedans le long du bord (eau qui fonce vers le large, mare, fossé).
- Une forme `line` avec `width` fait une bande lissée (chemin de terre, ruisseau, ombre portée longue).

### Matières bordées (`materials`)

Texture de type `material` : un remplissage et sa bande de bord dessinée vers l'extérieur (`border_width`). Les plus utiles : rivages peints `vNMdoonO/materials/ocean-{calm,rough,storm,nighttime,tropical}-{dirt,grass,rivulet}-edge-*` (eau et rive d'un seul tenant, bien plus belle qu'une eau de `terrain` avec un bord flou), buttes `H0qJGoEK/materials/texture-grass-b-mound-*`, corniches de terre `texture-dirt-*-dirt-ledge`, eau `texture-water-*`. Piège : sur une petite forme fermée (cercle de moins de 8 cases), la bande se décolle du remplissage et laisse un anneau de fond visible ; réserver les matières aux grandes formes douces (rivage, rive de lac) et tester sur une petite carte.

### Pièces, murs, grottes (`rooms`, `walls`, `portals`)

- Pièce : `id`, `shape`, `floor` (texture floor, terrain, material ou cave), `wall` (texture wall) ou `cave` (sol et paroi rocheuse épaisse), `wall_width`, `depth` et `depth_opacity` (ombre intérieure le long du bord : une fosse, un gouffre se creusent avec `depth` 2 à 3 et `depth_opacity` 0.8), `floor_tile`, `floor_scale`, `tint`, `z` (pièce surélevée dessinée par-dessus les chemins `z` -1). Une pièce sans `wall` ni `cave` est un sol découpé net (dallage d'une ruine, gouffre), posé dans l'ordre de la liste : une pièce citée après une autre la recouvre.
- Les murs suivent tout le contour, trous compris. Un mur épais (`wall_width` 0.8 à 1.4) en grosses pierres se lit mieux qu'un trait fin pour une tour ou un rempart vus de haut.
- Murs libres `walls` : `points`, `closed`, `smooth`, `width` (muret, palissade, parapet).
- `portals` : `{"room","side","pos"}` (pièce rectangulaire) ou `{"at":[x,y],"rotation"}` ; `kind` door, window ou broken (brèche), ou `texture` ; `width`, `thickness`, `open` (ouverte, laisse passer la lumière), `light` (fermée mais laisse passer la lumière : fenêtre), `flipped`.
- `wall_shadow` : `false`, ou `{"length","blur","opacity","direction"}` (défaut 0.3, 0.22, 0.5, 60 degrés) ; le soleil de `weather` le remplace.
- **Une structure ronde se construit en pièces emboîtées** (tour, puits, autel, braséro) : un disque de dallage, un anneau (`circle` moins `subtract` d'un cercle plus petit) au sol de grosses dalles claires bordé d'un mur fin (`DTJ7xyKp/walls/dungeon-room-builder-dark-thin-wall`, `wall_width` 0.18), un bol au centre (sol `ash-01-a` teinté, mur `upLVvmXZ/walls/woodwall1` pour un rebord de cuivre). C'est bien plus fidèle à un croquis qu'un objet de braséro agrandi. Exemple : `maps/balises_feeriques.py`.
- Les ids de pièce servent ensuite de formes dans `scatter`, `lighting.zones`, `weather` et `paths.clip`, pas dans `terrain` (dessiné avant les pièces).

### Chemins (`paths`)

Texture de type path étirée le long d'une ligne : `points`, `width`, `smooth` (vrai par défaut), `closed`, `z`. `z` -2 au sol sous tout (berges, corniches, bord de falaise `H0qJGoEK/paths/stone-cliff-*`, bord d'herbe `WFW paths/grass-border-*`), `z` -1 sous les pièces surélevées, `z` 0 par-dessus les murs (pont en planches `WFW paths/deck-straight-*`, corde `paths/rope-straight-01-a`, chaîne, rail, tapis). `clip` (id ou liste d'ids de pièces) coupe le chemin net aux contours de ces pièces, `clip_grow` élargit la découpe. Un pont, une palissade, un quai, une rambarde se construisent mieux en chemins qu'en un seul objet étiré.

### Bois vivant (`bark`)

Tronc, branches, racines, souche, pont de racines en écorce procédurale qui suit la courbe : groupes de `parts` (`points`, `width` nombre ou liste du pied au bout ; un seul point fait une loupe ou une souche), `color`, `dark`, `light`, `grain`, `outline`, `relief`, `moss`, `shadow`, `seed`. Exemple : `maps/loomlurch_tree.py`.

### Objets et semis (`objects`, `scatter`, `props`)

- Objet : `object`, `x`, `y` (centre, cases), `w` (largeur en cases) ou `scale`, `rot`, `flip_x`, `flip_y`, `color` (objet COLORABLE : obligatoire), `tint` + `tint_strength` (objet peint : 0.4 à 0.9), `shadow` (booléen ou `{"offset","blur","opacity"}` en cases), `height` (cases : ombre étirée depuis la base, dans le sens du soleil, pour un menhir, un pilier, un rocher dressé), `z`, `fixed` (échappe à `props`). Les objets marqués sol, liquide, débris, lumière, végétation n'ont pas d'ombre par défaut.
- `w` mesure l'image entière, marges vides comprises : un braséro à `w` 4 peut ne couvrir que 3 cases. Vérifier la taille obtenue sur le rendu, pas dans le fichier.
- Semis : `objects` (ids, requêtes, ou préfixe d'id qui tire parmi les variantes ; `variants` nombre de résultats gardés pour une requête), dans `in` (forme ou id de pièce ; `{"rect":[0,0,W,H]}` pour toute la carte, `"full"` n'est pas admis) moins `avoid` (liste), rétréci de `inset` ; `count` ou `density` (par case), `min_dist` ; ou le long d'une ligne `along` avec `spacing`, `jitter`, `closed`, `smooth`. Puis `scale` [min, max], `rot` ("random" ou degrés), `flip`, `color` et `tint` (un hex ou une liste tirée au hasard), `tint_strength`, `shadow`, `height` (multipliée par l'échelle), `z`, `seed`.
- `props` `{"scale","upto","min"}` agrandit pour la lecture les objets `z` >= 0 sans toucher aux grands.

### Lumière (`lighting`)

La lumière multiplie la couleur du dessous : une source sur un sol noir (gouffre, vide) ne montre rien. Pour une lueur dans le noir, poser d'abord un halo teinté (`WFW round-light-overlay-01-a`, `tint`, `z` -1, `shadow` false) puis la source par-dessus (`maps/mine_brigganock.py`), ou une couche `overlays` `after_light` (braises : `lava-01-a` avec `mottle` à grain 0.16).

`ambient` + `ambient_intensity` pour toute la carte ; `zones` `[{"shape" ou "rooms":[ids],"ambient","ambient_intensity","feather"}]` la remplacent par endroits (pièces chaudes, gouffre noir) ; `sources` `[{"x","y","radius","color","intensity","falloff" (part pleine avant le fondu, 0.25),"softness","shadows" (arrêtée par les murs),"shape":"circle|cone|rect","rotation","angle","width","height"}]`. Un cône fait un phare, une lanterne sourde ; un rectangle, la lumière d'une fenêtre ou d'une lucarne.

### Hauteur et relief (`elevation`)

Une carte vue de dessus ne dit pas ce qui est haut : `elevation` le déclare et la carte en tire quatre effets, tous réglables ou coupés (`false`). Exemple complet : `examples/relief.json`.

- **Zones** : `{"shape" (forme ou id de pièce),"height" (cases, 1 case = 1,5 m ; négatif pour une fosse),"slope" (largeur de la pente en cases, 0 : à pic),"mode" ("set" ou "add"),"noise","grain"}`, posées dans l'ordre : une estrade sur un plateau se déclare après lui, en `add` ; des parties qui se chevauchent (tronc, branches, racines d'un arbre couché) se posent en `max`, regroupées par tranches de hauteur (une zone par tranche, pas une par morceau : chaque zone coûte un masque pleine carte). `avoid` garde hors du relief une pièce vue en coupe (`maps/loomlurch_relief.py`). Un plateau, une estrade, une fosse, un gouffre : `slope` 0. Une colline, une butte, une cuvette : `slope` 2 à 4.
- **Ombrage des pentes et ombre portée** (`relief`) : les pentes face au soleil s'éclairent, les autres foncent (`strength` 0.55), et ce qui est haut jette son ombre sur ce qui est bas, dans le sens et à la longueur du soleil de `weather` (`shadows` 0.45). Une colline à pente douce ne se lit que par là : monter `strength` à 0.8 si elle reste plate.
- **Parois** (`cliffs`) : la carte est vue un peu penchée vers le haut de l'image, donc le bord sud d'un plateau et le bord nord d'une fosse montrent leur paroi, haute de `tilt` (0.5) case par case de dénivelé, posée sur le sol bas (le plan des cases ne bouge pas). Roche procédurale (stries, fissures, pied irrégulier, liseré clair au sommet, ombre au pied) teintée par `color`, ou une texture (`texture`, `tint`). Ne pas poser d'objet du sol bas sur une paroi : la vue `heights` la montre en magenta.
- **Clarté par la hauteur** (`depth`) : ce qui est haut s'éclaircit (`light` par case), ce qui est bas fonce (`dark`) et se voile (`haze`, `haze_per_cell`), objets compris. C'est ce qui donne la profondeur d'un gouffre ou d'une cour en contrebas.
- **Parallaxe** (`parallax`) : un objet posé en hauteur est un peu plus grand (`scale` 0.04 par case), au fond d'une fosse un peu plus petit.
- Le relief ne remplace pas la matière : un plateau rocheux garde sa texture de roche en `terrain` sur la même forme, une fosse son sol sombre ; le relief ajoute la paroi et la lumière.

### Météo (`weather`) et couches du dessus (`overlays`)

- `sun` (direction et longueur des ombres de tout, teinte chaude), `clouds`, `rain` (traits, éclaboussures, `wet`, `puddles`), `snow` (congères, `frost`, flocons), `fog` (un voile ou une liste, `in`, `avoid`), `avoid` (garde les pièces au sec). Valeurs qui marchent : README, section `weather`, et `maps/cromlech_serrebourg.py`.
- `time` (`dawn`, `morning`, `noon`, `afternoon`, `dusk`, `night`) : règle le soleil et l'ambiance d'un mot ; ce que le fichier donne (`sun`, `lighting.ambient`) l'emporte clé par clé. Partir d'une heure, puis corriger un seul réglage (`"sun": {"direction": 300}`) plutôt que tout écrire.
- `wind` `{"direction" (vers où il souffle),"strength"}` : penche la pluie, étire flocons, cendres et braises en traînées, allonge brouillard et nuages en bancs, emporte la fumée. Un orage veut du vent (0.7 à 1) ; une nuit calme, pas.
- `season` (`spring`, `summer`, `autumn`, `winter`, ou `{"name","strength","grain"}`) : change les verts sans toucher pierre, bois, eau ni pièces ; le feuillage (objets) prend la saison pleine, l'herbe au sol une version adoucie (l'herbe d'automne jaunit, les feuilles rougissent). Plus juste que des arbres teintés un par un.
- `smoke` (un panache ou une liste `{"x","y","length","width","spread","direction","color","dark","shadow","opacity"}`) : cheminée, incendie, feu de camp ; bouffées claires sur un corps sombre, ombre au sol décalée, dans le sens du vent. `ash` `{"density","size","color","embers","ember_color","in","avoid"}` : cendres qui tombent et braises qui luisent (ville en feu, volcan, bûcher).
- `overlays` : couches de texture par-dessus les objets (mêmes clés qu'une couche de `terrain`) ; `after_light` pour ce qui luit (braises, lucioles). `search textures overlay`.

### Le reste

`labels` (`text`, `x`, `y`, `size`, `color`, `pill`, `pill_color`) pour une carte de MJ, jamais sur la carte des joueurs ; `grid` seulement si la carte est destinée à une table sans grille ; `title`, `comment`, `seed`. Les tokens de la galerie ne sont pas utilisés par l'outil.

## 4. Ce qui rend une carte belle et jouable

- **Lisible d'abord** : c'est une carte de jeu vue sur un écran. Le terrain praticable reste clair : `ambient_intensity` 0.9 à 1 en extérieur, même au crépuscule (la teinte froide suffit à dire l'heure) ; la pénombre (0.4 à 0.7) se met en `zones` sur ce qui n'est pas joué (gouffre, eau profonde, fond de grotte), jamais sur tout. Une nuit se dit par la couleur de l'ambiance et des flaques de lumière chaude, pas par une image sombre.
- **Bords nets** : rive, bord de falaise, limite herbe et roche se dessinent par un chemin `z` -2, une matière bordée ou un terrain à `roughness` > `feather`. Pas de couche translucide à bord flou par-dessus un sol de contraste différent : elle se lit comme un brouillard.
- **Une couleur par matière, prise à la référence** : herbe, roche, eau teintées à la palette relevée ; pas de vert acide (teinter l'herbe vers l'olive `#6a7a45` et baisser `tint_strength` des couches vives).
- **Sol et mur de la même famille** (même pack), un fond qui n'est pas un aplat, jamais une zone vide : au moins 1 objet pour 8 cases, désordre par `scatter` (gravats, herbes, cailloux) avec `rot` "random" et `scale` varié.
- **Les grandes structures pèsent** : tour, rempart, socle ont un bord épais et texturé, des blocs et de la roche moussue à leur pied (semis serré dans un anneau autour), une ombre portée longue (bande `line` sombre à `opacity` 0.55 à 0.7, `feather` 0.6 à 1, dans le sens du soleil, ou `height` sur un objet).
- **Objets à la bonne taille** : comparer à la référence ; `props` grossit les petits.
- **Couches** : `z` -2 au sol (feuilles, foin), -1 tapis et sous-bois, 0 meubles et roches, 1 ce qui est posé dessus, 2 lanternes et cadres, 3 cimes des arbres.
- **Forêt** : arbres peints WFW (`elm-tree-4x4-01-a`, `oak-tree-4x4-01-a`, `maple-tree-4x4-01-a`, `*-tree-large-*` ; les `*-small`, `*-tiny` sont des arbustes d'une case) en deux semis, `tint` d'une liste de verts (`tint_strength` 0.4), `flip`, ombre de cime `{"offset":0.5,"blur":0.35,"opacity":0.65}`. Arbres colorable ronds : des boules toutes pareilles.
- **Eau** : texture peinte `vNMdoonO/ocean-calm-15x15` teintée à la couleur relevée (`tint_strength` 0.75 à 0.8 pour un bleu nuit, `scale` 0.7), une seconde couche tachetée plus sombre, une bande plus claire et turquoise le long de la rive (forme `line` décalée vers le large, `feather` 0.9), puis le sable par-dessus à bord net (`roughness` 0.5, `grain` 2.5, `feather` 0.15). Pas de surcouche `water-small-waves` : ses traits se lisent comme de la pluie.
- **Lande, champ** : herbe teintée olive foncé (`#454d2c` à `#4a5a2c`, `tint_strength` 0.55) et taches de terre sombre (`mottle` cover 0.28) ; champ de roche en `stone-base-texture-01-a` clair plus `cracked-stone-01-a` à 0.5 pour les fissures, et rochers `sharp-*` gros (`scale` 1.1 à 2.6) et serrés.
- **Rochers** : choisir sur planche des rochers anguleux à mousse (`sharp-rock-*`, `sharp-boulder-*`, `rock-0*`, `rock-large-01-a`), teintés à la palette ; éviter les galets ronds lisses (`river-rock-large-*`) en grand nombre, ils font des taches rondes.
- **Météo** plutôt qu'overlay posé en `terrain` (il passerait sous les objets) ; neige `cover` 0.6 à 0.7 avec `in` sur le praticable, pluie `density` 1 à 2, flaques `cover` 0.03.
- **Hauteur lisible** : tout dénivelé qui compte pour le jeu (on y grimpe, on en tombe, on y a l'avantage) se déclare en `elevation` ; une marche de 1 case se voit à peine, 2 à 3 cases se lisent bien. Ne pas mettre la carte entière en relief doux : quelques ruptures franches (plateau, fosse) et une ou deux collines.
- **Quadrillage** (`"grid": true`) seulement si la carte est destinée au jeu sur table.

Le PNG se charge dans un outil de table virtuelle comme carte en image : 64 ou 70 px par case, la taille en cases est celle de `size`.

## 5. Erreurs déjà commises (cartes du chapitre 4, 2026-11-28 : le croquis restait plus beau)

- Ambiance sombre sur toute la carte (mine, balises) : image boueuse, corniches illisibles. Corrigé par la règle « lisible d'abord ».
- Rive et sol rocheux en couches translucides à `feather` large : un voile gris comme du brouillard au lieu d'une rive nette.
- Eau `water-01-a` à sa taille de catalogue : cellules turquoise répétées bien visibles ; le croquis avait une eau sombre et calme.
- Tour en anneau mince sur l'eau, braséro trop petit (marges de l'image), ombre portée à peine visible : la tour du croquis avait un rebord épais, des rochers moussus au pied et une ombre longue et franche.
- Rochers ronds lisses semés en nombre, ruches remplacées par des paniers sans vérifier la ressemblance, herbe vert acide.
- Rendu jugé seul, sans le poser à côté du croquis : chaque défaut ci-dessus se voyait au premier côte à côte.

## Pièges

- Un objet COLORABLE est dessiné en rouge dans le pack : toujours poser `color` (ou une liste dans un `scatter`). Le pack Skront's Trees est entièrement colorable.
- Les arbres sont grands (3 à 6 cases) : `density` 0.01 à 0.04, `min_dist` 3 cases ou plus.
- `sheet` et `search` exigent tous les mots donnés : une planche par mot, pas une liste de mots sans rapport.
- Une grande carte (50x40 à 70 px) se rend en 40 s : régler les détails sur des `--crop` ou une petite carte d'essai.
