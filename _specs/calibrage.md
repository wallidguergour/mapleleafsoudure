# Calibrage de la banque Sceau rouge

Document interne (dossier `_specs/`, ignoré par Jekyll). Il décrit la forme des questions officielles pour que nos questions s'en rapprochent. **Aucune question officielle n'y est reprise, traduite ni reformulée** : on ne note que des mesures et des observations de forme. Les copies de travail des documents officiels sont dans `_specs/references-privees/`, qui n'est jamais versionné.

Analyse faite le 25 octobre 2026. Rapport validé par l'éditeur le 25 octobre 2026.

**Ce calibrage est une boussole, pas une règle stricte.** Les longueurs indiquées sont des repères : une question peut les dépasser exceptionnellement quand son contenu l'exige (par exemple un calcul dont les données sont données en impérial et en métrique).

## 1. Sources consultées

| Source | Date | Ce qu'on en tire |
|---|---|---|
| [Questions d'entraînement Sceau rouge, soudeur](https://red-seal.ca/eng/questions.shtml?tid=250) (20 questions, en anglais et en français, chargées en JavaScript depuis un fichier JSON) | page publiée le 14 mai 2025 | Longueur des énoncés et des choix, style des distracteurs, unités, place du calcul |
| [Guide d'étude de Terre-Neuve-et-Labrador, soudeur](https://www.gov.nl.ca/atcd/files/SG_RSOS-2023_Welder_V14_April-2026.pdf) (RSOS 2023, version 14) | avril 2026 | Définition des trois niveaux de questions, format de l'examen, calculatrice fournie, exemple de calcul avec réponse en impérial et en métrique |
| [Plan de formation (POT) du soudeur de Terre-Neuve-et-Labrador](https://www.gov.nl.ca/atcd/designated-trades/pots-aacs/plans-of-training-pot/) (AACS, 51 unités) | avril 2016 | Sujets enseignés : voir `couverture.md` |
| [Guide d'auto-évaluation](https://red-seal.ca/_conf/assets/custom/docms/welder/auto-evaluation.pdf) | 16 janvier 2026 | Pondération (déjà dans `meta.json`) |
| [Norme professionnelle du Sceau rouge (NPSR), en français](https://www.red-seal.ca/_conf/assets/custom/docms/welder/rsos-fra.pdf) | 2023 | Champs d'application des sous-tâches : voir `couverture.md` |

## 2. Format de l'examen

- Questions à choix multiples : un énoncé complet, puis quatre choix (A à D), dont une seule bonne réponse et trois distracteurs.
- **L'énoncé contient toutes les informations nécessaires pour répondre.** Aucune donnée n'est à chercher dans un document annexe.
- Une calculatrice scientifique de base est fournie le jour de l'examen (le guide cite les modèles Casio FX-260 et FX-300MS). Les calculs doivent donc se faire avec π, les racines, les puissances et la trigonométrie de base, sans fonctions avancées.
- Note de passage : 70 %. Le candidat reçoit son pourcentage et le nombre de bonnes réponses par bloc.

## 3. Longueur et forme des énoncés

Mesures sur les 20 questions officielles, en français :

| Mesure | Questions officielles | Nos 5 questions B7 |
|---|---|---|
| Mots par énoncé | 4 à 28, **médiane 14** | 24 à 45, médiane 31 |
| Phrases par énoncé | 1 (18 questions), 2 (2 questions) | 2 à 3 |
| Mots par choix | 2 à 18, **médiane 5** | 2 à 3 (choix numériques) ; 12 à 23 (choix rédigés) |

Observations :

- L'énoncé est presque toujours **une seule question directe**, introduite par « Quel », « Que », « Quand », « Comment » ou « À quoi ».
- Quand il y a une mise en situation, elle tient en une courte phrase, suivie de la question.
- Le ton est impersonnel (« on », « doit-on »). Nous gardons le tutoiement (règle du site), mais avec la même brièveté.
- Les questions de procédure prennent souvent la forme « que doit-on faire en premier » ou « comment fait-on pour » : elles testent l'ordre des gestes ou le bon réglage, sans long récit.

**Repère pour nous :** une ou deux phrases, 25 mots environ en général, 35 pour une question de calcul (dépassement possible si la question l'exige). Les données utiles sont dans l'énoncé, et rien d'autre.

## 4. Les trois niveaux de questions

Le guide d'étude définit trois niveaux (paraphrase) :

| Niveau | Nom | Ce qu'il teste |
|---|---|---|
| 1 | Connaissances et rappel | Se souvenir d'une définition, d'un fait, d'un principe |
| 2 | Procédures et application | Appliquer une procédure connue à une situation nouvelle |
| 3 | Pensée critique | Interpréter des données, résoudre un problème, tirer une conclusion valable |

Observations :

- La proportion de chaque niveau dans l'examen n'est pas publiée.
- Le classement officiel des exemples du guide n'est pas toujours intuitif : une question qui semble de pure mémoire y est parfois classée au niveau 2 ou 3. On ne peut donc pas déduire le niveau de la seule forme de la question.

**Critères opérationnels pour notre banque** (champ `niveau`) :

- **Niveau 1** : la réponse est un fait, un terme, une valeur ou une définition à connaître (par exemple : quel outil, quelle classification, quelle température de stockage).
- **Niveau 2** : choisir ou ordonner une procédure, un réglage ou une méthode dans une situation donnée (par exemple : que fais-tu en premier, quel réglage corrige ce problème).
- **Niveau 3** : diagnostiquer une cause à partir de symptômes, interpréter un dessin ou une donnée, ou faire un calcul en plusieurs étapes.
- **Cible :** environ un tiers de chaque niveau sur l'ensemble de la banque, et à peu près dans chaque bloc.

## 5. Place des calculs

- **Échantillon officiel :** 1 question de calcul sur 20 (5 %), une géométrie simple de traçage. 4 questions sur 20 ont des choix chiffrés, mais ce sont des valeurs à connaître (plages, températures), sans calcul.
- **Guide d'étude :** son exemple de niveau 3 avec calcul est un problème de traçage sur une circonférence. La réponse est demandée **en pieds et pouces au 1/16 po près, et en métrique**, et les quatre choix sont donnés dans les deux systèmes.
- **Conséquences pour nous** (règles déjà dans la spécification) :
  - bloc B : environ un tiers de questions de calcul ;
  - blocs A, C et D : très peu de calcul ;
  - calculs de préférence en deux étapes ;
  - données et choix en impérial (au 1/16 po près) et en métrique ;
  - un calcul se fait avec une calculatrice de base, en moins de deux minutes.

## 6. Style des distracteurs

Observations sur l'échantillon officiel :

- **Même famille :** les quatre choix sont du même type (quatre températures, quatre méthodes d'essai, quatre unités électriques, quatre procédés). Aucun choix n'est hors sujet.
- **Forme parallèle :** même construction grammaticale, longueurs proches, choix courts (médiane de 5 mots), terminés par un point.
- **Choix chiffrés rangés dans l'ordre croissant**, souvent des valeurs voisines ou des plages contiguës.
- **Combinaisons symétriques :** pour un réglage, on croise souvent deux variables et deux sens (augmenter ou diminuer, courant ou tension ; borne positive ou négative).
- **Termes proches :** les distracteurs utilisent des mots voisins du bon (des gestes d'entretien proches, des équipements de protection proches) pour tester la précision du vocabulaire.
- **Pas de piège sur la formulation :** pas de double négation, pas de « toutes ces réponses » ni « aucune de ces réponses ».
- **Sans explication :** l'échantillon ne fournit aucune explication des choix. Les nôtres en ont une, c'est notre valeur ajoutée pédagogique.
- **Répartition :** dans l'échantillon, la bonne réponse n'est pas équilibrée entre A et D. Nous gardons l'équilibre (contrôlé par le script).

## 7. Unités et typographie

- **Métrique d'abord**, avec l'impérial entre parenthèses pour les tailles du métier (ex. diamètre d'électrode en mm et en po), ou sous la forme « °C / °F » pour les températures.
- Certaines tailles restent en impérial seul quand c'est l'usage (fractions de pouce).
- **Pour les calculs :** données et choix dans les deux systèmes ; impérial en pieds et pouces au 1/16 po près.
- **Typographie française :** virgule décimale, espace insécable avant les unités, sigles des procédés (SMAW, GMAW, CAC-A…) et des normes (CSA W59…) conservés.

## 8. Ce qu'il faut changer dans nos 5 questions B7

| Id | Niveau proposé | Calcul | Changements |
|---|---|---|---|
| B7-001 (développé de virole) | 3 | oui, 2 étapes (diamètre moyen, puis × π) | Énoncé de 45 à 25 mots environ : une phrase de données, une question. Données et choix en impérial (24 po, 3/8 po, réponse en pi-po au 1/16 po) et en métrique. Choix rangés dans l'ordre croissant. |
| B7-002 (diagonale d'équerrage) | 1 | non | Transformer en question de méthode : comment vérifier qu'un rectangle tracé est d'équerre (diagonales égales). Le calcul de Pythagore sort, ce qui ramène le lot à 2 calculs sur 5. |
| B7-003 (gabarit pour 40 goussets) | 2 | non | Choix de 12 à 23 mots ramenés à 8 mots environ, parallèles (« Fabriquer un gabarit… », « Tracer chaque pièce… »). Énoncé déjà court. |
| B7-004 (cotes en chaîne) | 2 | non | Énoncé ramené à une phrase. Choix ramenés à 8 à 10 mots, même construction. |
| B7-005 (conversion pi-po en mm) | 3 | oui, 2 étapes | Remplacer la simple conversion par un calcul en deux étapes : convertir, puis déduire un jeu ou une surépaisseur. Choix en pi-po au 1/16 po et en mm, rangés dans l'ordre croissant. |

Résultat attendu sur le lot : niveaux 1 / 2 / 3 = 1 / 2 / 2, et 2 calculs sur 5 (40 %, proche du tiers sur un si petit lot).

**Dans le moteur du quiz :** le champ facultatif `melanger_choix: false` (validé le 25 octobre 2026) affiche les choix chiffrés dans l'ordre du fichier, croissant comme à l'examen. Le script vérifie cet ordre, et contrôle que la bonne réponse de ces questions ne se concentre pas sur une même position.
