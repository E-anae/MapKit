# mapkit : cartes à partir de la galerie, en ligne de commande

Rendu sans navigateur ni serveur : un fichier JSON décrit la carte (en cases, origine en haut à gauche), `cli.py render` produit un PNG. Prévu pour que des agents construisent des cartes en boucle : chercher, voir, écrire, rendre, regarder, corriger. La méthode pour faire une belle carte est dans [GUIDE.md](GUIDE.md).

Le dépôt ne contient que le code, les exemples et les scripts de cartes : aucune image de la galerie ni rendu. Licence du code : MIT ([LICENSE](LICENSE)).

## Installation

```bash
pip install -r requirements.txt        # Pillow, numpy, shapely (Python 3.10 ou plus)
export MAPKIT_GALLERY=/chemin/vers/gallery
python3 cli.py info
```

La galerie est un dossier `textures.json`, `objects.json`, `catalog.json`, `tokens.json` et leurs images (`textures/<pack>/...`, `objects/<pack>/...`), construit à partir de packs Dungeondraft (voir « Ajouter des packs Dungeondraft »). Ses images restent sous la licence de leurs auteurs (pour la plupart CC BY-NC) et ne sont pas publiées ici. mapkit la cherche, dans l'ordre : `MAPKIT_GALLERY`, `gallery/` à la racine du dépôt (ignoré par git), puis `../../backend/uploads/gallery` (mapkit en sous-module de dndbuilder, sous `scripts/mapkit`). Les tokens (`tokens/`, 125 000 fichiers) ne sont pas encore utilisés par l'outil.

## Commandes

```bash
python3 cli.py info
python3 cli.py packs forest                                  # packs : thème, genre, contenu
python3 cli.py packs "Dungeon Room Builder" -o style.png   # planche de style d'un pack
python3 cli.py tags objects --pack Furniture                 # vocabulaire de mots-clés et leur nombre
python3 cli.py search objects --tag tables --tag wooden --not-tag broken
python3 cli.py search textures --kind floor stone
python3 cli.py sheet objects barrel crate -o planche.png     # vignettes numérotées à lire
python3 cli.py render examples/dungeon.json -o carte.png [--ppc 96] [--crop 4,4,12,8] [--grid]
python3 cli.py heights examples/relief.json -o hauteurs.png [--ppc 32] [--step 1]   # vue de contrôle du relief
```

## Format du fichier

Clés : `size` [cols, rows] (4 à 120), `ppc` (pixels par case, 64 par défaut), `grid`, `background`, `terrain`, `materials`, `rooms`, `walls`, `portals`, `paths`, `objects`, `scatter`, `lighting`, `labels`, `wall_shadow`, `bark`, `props`, `weather`, `overlays`, `elevation`.

- **Forme** (partout où il en faut) : `{"rect":[x,y,l,h],"round":r}`, `{"circle":[x,y,r]}`, `{"ellipse":[x,y,rx,ry]}`, `{"polygon":[[x,y],...],"smooth":true}`, `{"line":[[x,y],...],"width":w}` (bande lissée : ruisseau, sentier), composée par `{"union":[...],"subtract":[...]}`, avec `rotate`, `grow`. Une pièce déjà déclarée se cite par son `id`.
- **terrain** : `{"texture","shape":"full"|forme,"feather","roughness","grain","opacity","tint","tint_strength","scale","seed","edge","mottle"}` ; `edge` `{"color","width","opacity"}` teinte le dedans le long du bord (profondeur d'une eau) ; `mottle` `{"grain" (cases),"cover" (0..1),"soft"}` troue la couche par un bruit lisse (taches d'herbe, de mousse, de gravier sans formes à dessiner) ; `background` est un terrain plein.
- **materials** : `{"texture" (kind material),"shape","border_width"}` : remplissage bordé de sa bande vers l'extérieur.
- **rooms** : `{"id","shape","floor","wall","wall_width","cave"}`. `floor` : texture floor, terrain ou cave ; `wall` : texture wall ; `cave` : texture cave (sol et paroi rocheuse). `depth` règle l'ombre intérieure le long des murs. Les murs suivent le contour de la forme (anneaux et trous compris).
- **walls** : murs libres `{"texture","points","closed","smooth","width"}`.
- **portals** : `{"room","side":"north|south|east|west","pos"}` ou `{"at":[x,y],"rotation":0|90}` ; `texture` ou `kind` (door, window, broken), `width`, `open`, `flipped`, `light` (laisse passer la lumière). Le mur est percé à cet endroit.
- **paths** : `{"texture" (kind path),"points","smooth","closed","width","z"}`, au-dessus des murs ; `z` -1 : sous les pièces surélevées ; `z` -2 : au sol, sous le bois (berges, corniches).
- **bark** : bois vivant en écorce procédurale (tronc, branches, racines, ponts de racines), dessiné après le sol et sous les pièces. Chaque groupe `{"parts":[{"points","width"}],"color","dark","light","grain","outline","relief","moss":{"color","amount"},"shadow","seed"}` ; `width` est un nombre ou une liste du pied au bout (la partie s'affine) ; un seul point donne une loupe ronde. Les parties d'un groupe se fondent (la plus haute l'emporte, les fourches se creusent) et le grain suit chaque partie. Exemple : `maps/loomlurch_tree.py`.
- **objects** : `{"object","x","y","w" (largeur en cases) ou "scale","rot","flip_x","flip_y","color" (objets colorable),"tint","tint_strength" (objets peints : la clarté moyenne prend la teinte, le dessin reste),"shadow","height","z","fixed"}` ; `shadow` est un booléen ou `{"offset","blur","opacity"}` en cases (grande ombre douce d'une cime) ; `height` (cases) étire l'ombre depuis la base d'un objet haut et plein (menhir, pilier, rocher dressé), dans le sens et à la longueur du soleil de `weather` ; une cime d'arbre garde `offset`.
- **scatter** : `{"objects":[ids ou requêtes],"in":forme|id, "count"|"density","min_dist","inset","avoid":[...]}` ou `{"along":[points],"spacing","jitter"}` ; `scale` [min,max], `rot` "random", `seed`, `variants`, `z`, `color` et `tint` (un hex ou une liste tirée au hasard), `tint_strength`, `flip` (miroir au hasard), `shadow`, `height` (multipliée par l'échelle tirée).
- **Couches** : objets et semis se dessinent par `z` croissant (à `z` égal, les objets d'abord, dans l'ordre du fichier) ; `z` < 0 passe sous les murs. Usage conseillé : -2 au sol à plat (feuilles, foin, gravats), -1 tapis et sous-bois, 0 meubles et roches, 1 ce qui est posé dessus (outils, vaisselle, auvent), 2 ce qui est accroché (lanternes, cadres), 3 cimes des arbres.
- **props** : `{"scale","upto","min"}` agrandit pour la lecture les objets et semis à `z` >= 0 : chacun grandit de `scale` sans dépasser `upto` cases (un objet déjà plus grand ne change pas), et son plus grand côté visible fait au moins `min` cases. Un objet `"fixed": true` garde sa taille.
- **lighting** : `{"ambient":"#hex","ambient_intensity":0..1,"sources":[{"x","y","radius","color","intensity","falloff","softness","shape":"circle|cone|rect","rotation","angle","shadows":true}],"zones":[{"shape" ou "rooms":[ids],"ambient","ambient_intensity","feather"}]}` ; une zone remplace l'ambiance dans sa forme (crépuscule dehors, lueur chaude dans les pièces).
- **elevation** : hauteurs de la carte, en cases (`elevation.py`, `relief.py`, `cliffs.py`). `{"base","zones":[{"shape" (forme ou id de pièce),"height","slope" (largeur de pente en cases, 0 : à pic),"mode" ("set" remplace, "add" ajoute, "max" relève sans abaisser),"noise","grain","seed"}],"relief","cliffs","depth","parallax","avoid"}` ; `avoid` (formes ou ids de pièce) : ni ombrage, ni ombre portée, ni paroi (pièce vue en coupe, sous un toit) ; chacun des quatre effets est un objet de réglages, ou `false` pour l'éteindre.
  - `relief` `{"strength","altitude" (degrés),"direction" (défaut : celle du soleil),"soft","shadows" (opacité de l'ombre portée du relief),"length" (défaut : celle du soleil),"blur"}` : ombrage des pentes et ombre portée, sur le sol avant les objets.
  - `cliffs` `{"tilt" (cases de paroi par case de dénivelé, 0.5),"min","texture","tile","color","tint","tint_strength","dark","strata","cracks","rough","rim","foot","foot_opacity","seed"}` : paroi des marches qui descendent vers le bas de l'image, posée sur le sol bas.
  - `depth` `{"ref","light","dark","haze","haze_per_cell","max_haze"}` : clarté et voile selon la hauteur, objets compris (le haut d'une paroi a la hauteur du plateau).
  - `parallax` `{"scale","max"}` : taille des objets selon la hauteur du sol sous leur centre.
  - Le champ est calculé à demi-résolution ; `cli.py heights` le montre (teintes d'altitude, courbes tous les `--step` cases, parois en magenta, cotes des zones, quadrillage numéroté toutes les 5 cases).
- **weather** : `{"sun","clouds","rain","fog","snow","avoid","wind","time","season","smoke","ash"}`, tout en bruit lisse (pas de texture), `seed` dans chaque effet. `avoid` (formes, ids de pièce, ou `"rooms"` pour toutes les pièces) garde les intérieurs au sec et sans nuages.
  - `sun` `{"direction" (degrés, où tombent les ombres : 0 est, 90 sud),"length" (cases d'ombre par case de hauteur : 0.5 vers midi, 1.5 à 3 au couchant),"softness","shadows" (flou et opacité des ombres, multipliés),"color","intensity" (teinte chaude hors des nuages)}` : une seule direction pour les ombres des objets, des murs et du bois, allongées avec `length`. Sans `sun`, chaque ombre garde ses réglages.
  - `clouds` `{"cover" (part couverte, 0..1),"grain" (cases),"soft","opacity","color"}` : ombres de nuages sur le sol et les objets, avant la lumière.
  - `rain` `{"density" (traits par case),"angle","length" (cases),"opacity","color","splashes" (ronds par case),"wet" (assombrit le sol, 0..1),"puddles"}` : traits par-dessus tout ; `puddles` `{"in","avoid","cover","grain","soft","color","rim","opacity"}` pose des flaques sous les objets. `density` 0 : sol mouillé et flaques sans traits.
  - `snow` `{"cover" (part du sol couverte),"grain","soft","color","shade" (bleu des bords),"opacity","in","avoid","walls" (cases : plus mince au pied des murs),"frost" (blanchit tout, objets compris, 0..1),"flakes" (flocons par case),"flake_size","flake_opacity"}` : congères sous les objets, givre avant la lumière, flocons par-dessus tout. `cover` 0 : givre et flocons seuls.
  - `fog` : un voile ou une liste `{"in","avoid","feather","cover","grain","soft","opacity","color"}`, après la lumière (brume d'un ravin, d'un marais, de la nuit).
  - `wind` `{"direction" (degrés, vers où il souffle),"strength" (0..1)}` (`wind.py`) : pluie penchée dans son sens si `rain.angle` n'est pas donné, flocons, cendres et braises en traînées, brouillard et nuages étirés en bancs, fumée emportée.
  - `time` : `"dawn"`, `"morning"`, `"noon"`, `"afternoon"`, `"dusk"` ou `"night"` (`daytime.py`) : remplit `sun` et l'ambiance de `lighting` ; les clés données dans le fichier l'emportent une à une.
  - `season` : `"spring"`, `"summer"`, `"autumn"`, `"winter"`, ou `{"name","strength","grain","seed"}` (`season.py`) : change la teinte des verts, pleine sur les objets, adoucie sur le sol (un pixel dont la chromaticité a changé depuis le sol est tenu pour un objet ; une ombre reste du sol), hors de `avoid`, avant la lumière.
  - `smoke` : un panache ou une liste `{"x","y","length","width","spread","direction" (défaut : le vent, sinon 300),"color","dark","shadow","opacity","seed"}` (`smoke.py`), avant la lumière.
  - `ash` `{"density","size","color","opacity","embers" (part de braises),"ember_color","in","avoid","seed"}` : cendres et braises qui luisent, après la lumière (`particles.py`, comme les flocons).
- **overlays** : liste de couches de texture posées par-dessus les objets, mêmes clés qu'une couche de `terrain` (`texture`, `shape`, `opacity`, `feather`, `mottle`, `tint`...) ; `"after_light": true` les pose après la lumière (braises, lucioles : elles luisent dans le noir). Textures utiles : `search textures overlay` (pluie, neige, grêle, cendres, braises, lucioles, papillons, fumée).
- **labels** : `{"text","x","y","size","color","pill","pill_color"}`.

Les identifiants viennent de `search` ; une requête à la place est résolue au meilleur résultat et signalée. Une erreur d'identifiant propose les plus proches.

## Ajouter des packs Dungeondraft

La construction de la galerie vit dans dndbuilder (`scripts/map_assets/`), pas dans ce dépôt. Là-bas : copier les `.dungeondraft_pack` dans `data/raw/dungeondraft/`, les classer dans `data/curated/map_assets/packs.json` (thème, genre), puis lancer `scripts/map_assets/build.py` et `textures_build.py` avec `--out` vers un dossier temporaire (ImageMagick requis : sous Ubuntu il n'y a que `convert`, d'où un petit `~/.local/bin/magick` qui l'appelle). Fusionner ensuite dans `objects.json` et `textures.json` de la galerie et copier les dossiers `objects/<id>` et `textures/<id>`. Ne pas lancer `build.py` sans `--out` avec un sous-ensemble de packs : il réécrit les catalogues entiers et efface les autres packs.

## Cartes construites

`maps/` garde des cartes de campagne (scripts et fichiers JSON ; les rendus PNG ne sont pas versionnés : `cli.py render maps/<nom>.json -o maps/<nom>.png`). Loomlurch (rez-de-chaussée et étage, la nuit de l'attaque) se reconstruit par quatre scripts, dans cet ordre, depuis la racine de mapkit :

```bash
python3 maps/loomlurch_nature.py && python3 maps/loomlurch_layout.py && python3 maps/loomlurch_rooms.py && python3 maps/loomlurch_night.py
```

- `loomlurch_nature.py` : la nature commune aux deux niveaux (sol tacheté, eau, arbre de `loomlurch_tree.py`, forêt dense d'arbres peints hors des clairières, crépuscule dehors et lueur chaude dans les pièces) et le décor du dehors de `loomlurch_outdoor.py` (jardin, marché, lit de rivière, taches d'herbe, feuilles, trèfles, fougères, cailloux, nénuphars, sentiers) ; les racines s'arrêtent avant les enclos (`cleared` de `loomlurch_tree.py`) ; il recopie à l'étage ce que le rez-de-chaussée pose dehors.
- `loomlurch_layout.py` : le plan du rez-de-chaussée, taillé dans le creux du tronc le long de son axe (pièces L3 à L14 qui se suivent, portes entre elles, sorties à travers l'écorce) et l'escalier extérieur vers L8.
- `loomlurch_rooms.py` : l'intérieur dans le style des cartes du Motherhorn (parquet tressé, murs épais, lanterne murale et lumière chaude tous les quelques pas, mobilier de `loomlurch_furniture.py`, usure et désordre du plancher de `loomlurch_wear.py`, pastilles de sortie), puis la couche de chaque objet et la règle de taille `props` de `loomlurch_layers.py`.

- `loomlurch_night.py` : l'état de la nuit de l'attaque (scénario « Loomlurch - Attaque ») : salon L3 saccagé, caserne L7 aux portes arrachées, boîtes de Cradlefall ouvertes, marché éteint (étals bâchés, gobelins couchés, une lanterne, braises), lueur des champignons du jardin, compost fumant, enclos pleins, vignes des citrouilles, four flambant et grille d'Elkhorn en L13.

`loomlurch_nature.py` écrit aussi la météo des deux niveaux (`CLEAR_NIGHT` : nuit claire, lune froide, nuages qui passent ; les pièces fermées en sont exclues) et leur relief, construit par `loomlurch_relief.py` : bois bombé (chaque tronçon monte selon sa largeur, 3 cases pour le tronc, regroupés par tranches de hauteur en zones `max`), lits de rivière et étang creusés, ponts de racines au niveau du sol ; au rez-de-chaussée les pièces sont au sol et hors du relief (`avoid`, vues en coupe), à l'étage elles sont un creux de 1,5 case dans le dessus du tronc. `cli.py heights maps/loomlurch_etage.json --ppc 20` le montre.

Corne-Mère (Motherhorn, chapitre 4) : les quatre cartes `motherhorn_*.json` sont écrites à la main ; `python3 maps/motherhorn_weather.py` y écrit leur météo (orage, pluie sur ce qui est à ciel ouvert, salles couvertes au sec, brume sur la mer de nuages ; sous la scène, la brume seule).

Ce que les scripts ajoutent est marqué (`nature`, `layout`, `furnish`, `night`) et remplacé à chaque passage ; le mobilier posé à la main reste dans les JSON.

Cromlech de Serrebourg (chapitre 4, Yon) : `python3 maps/cromlech_serrebourg.py`, puis `cli.py render maps/cromlech_serrebourg.json`. Plateau sous l'orage, huit menhirs teintés chacun d'une roche, feu mourant et plateau de Couronnes, falaise au nord ; météo par `weather` (ombres longues par `height`, nuages, pluie, flaques, brume du vide).

Trois autres cartes du chapitre 4 se construisent de la même façon (`python3 maps/<nom>.py`, puis `cli.py render maps/<nom>.json`) :

- `balises_feeriques.py` : trois tours rondes à braséro (deux sur un îlot dans le lac, une sur le rivage, seule la première allumée), plage et roche craquelée, barque. Chaque tour est trois pièces emboîtées (dallage, anneau de grosses dalles, bol de cuivre) ; braises du bol allumé par `overlays` `after_light` (lave tachetée et braises), ombres longues des tours en bandes sombres sur l'eau, eau claire en bande le long de la rive.
- `plateaux_yon.py` : lande des rencontres aléatoires de Yon, chemin de terre, champ de rochers, socle de tour en ruine cerclé de pierres, ruches de terre cuite de Mudlump (`urn-large-02-a` teinté), mares, arbres dont quelques-uns bleus.
- `mine_brigganock.py` : galerie de mine coupée par le gouffre du Souhait-Fendu (pièce sans mur au sol de vide, posée après la galerie), pont de bois par chemins (tablier, cordes, treillis en zigzag), galets ronds sur les corniches, pierres de souhait en cristaux violets au bord ; une `zone` noire couvre le gouffre sauf la bande du pont, et ses lueurs violettes sont des halos (`round-light-overlay-01-a` teinté) posés sous des sources de lumière.

## Limites connues

Pas de lecture ni d'écriture du document de l'éditeur de l'application : la sortie est une image à importer. Les embouts de mur, les portes doubles et les escaliers ne sont pas gérés à part (un chemin ou un objet s'y substitue). Les parois du relief ne se montrent que vers le bas de l'image (vue penchée vers le haut) : un bord nord de plateau ou un bord sud de fosse se lit par l'ombrage et l'ombre portée seulement. Le temps de calcul du relief croît avec le plus grand dénivelé de la carte.
