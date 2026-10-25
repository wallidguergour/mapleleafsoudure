# Spécification : outil d'entraînement Sceau rouge Soudeur

À placer dans `_specs/sceau-rouge.md` (dossier ignoré par Jekyll, donc jamais publié).

## 1. Objectif

Un outil gratuit d'entraînement à l'examen interprovincial du Sceau rouge Soudeur/soudeuse, en français, sur mapleleafsoudure.com.

- Public : soudeurs francophones qui préparent le Sceau rouge, y compris ceux qui viennent de France et visent le Canada.
- Rôle stratégique : attirer du trafic par la qualité, construire la crédibilité de Maple Leaf Soudure, puis orienter naturellement vers les formations et livres payants. L'outil reste 100 % gratuit et ne bloque jamais l'accès derrière un email.
- Principe directeur : la justesse et le réalisme des questions comptent plus que leur nombre.

## 2. Contraintes techniques

- Site Jekyll hébergé sur GitHub Pages : tout est statique, aucun serveur, aucune base de données.
- Aucun compte, aucune session. La progression est gardée dans le navigateur avec `localStorage` (pas de cookies).
- Toutes les lectures et écritures dans `localStorage` sont entourées de `try/catch`, et l'outil fonctionne normalement si le stockage est vide ou indisponible.
- Pas de dépendance JavaScript externe sauf nécessité absolue. JavaScript vanilla.
- Responsive (mobile d'abord : beaucoup de soudeurs réviseront sur leur téléphone en pause).
- Accessible : navigation clavier, focus visible, contrastes suffisants, `prefers-reduced-motion` respecté.

## 3. Respecter le design existant

AVANT d'écrire la moindre ligne :

1. Lire les layouts (`_layouts/`), les includes (`_includes/`), les feuilles de style et le fichier de contexte principal du site.
2. Réutiliser le layout de base du site (header, footer, typographie, couleurs, espacements, boutons). Ne pas introduire de nouvelle police ni de nouvelle palette.
3. Les styles propres au quiz vont dans un fichier séparé (par exemple `assets/css/quiz.css`) qui s'appuie sur les variables CSS existantes du site.
4. Si un composant manque dans le design system (états « bonne réponse » / « mauvaise réponse », barre de progression), le dessiner dans l'esprit du site et le signaler.

## 4. Arborescence

```
_data/sceau_rouge/
  meta.json            # blocs, tâches, pondération officielle
  bloc_a.json          # questions du bloc A
  bloc_b.json
  bloc_c.json
  bloc_d.json
_layouts/quiz.html     # ou un include, selon la structure existante
_includes/quiz-*.html  # si utile
assets/js/quiz.js
assets/css/quiz.css
sceau-rouge/index.md          # page pilier SEO
sceau-rouge/entrainement.md   # l'outil lui-même
```

Les questions sont injectées dans la page avec `{{ site.data.sceau_rouge | jsonify }}`, filtrées pour ne garder que le statut `valide` (voir section 6).

## 5. Structure officielle de l'examen (source : guide d'autoévaluation Sceau rouge Soudeur)

125 questions, note de passage 70 %.

| Bloc | Intitulé | Questions |
|---|---|---|
| A | Mettre en pratique les compétences professionnelles communes | 20 |
| B | Tracer et fabriquer des composants pour le soudage | 28 |
| C | Faire le coupage et le gougeage | 23 |
| D | Utiliser des procédés de soudage | 54 |

Détail par tâche :

- A : tâche 1 entretien des outils et de l'équipement (4), tâche 2 équipement d'accès et de manutention (3), tâche 3 sécurité (4), tâche 4 organiser le travail, dont lecture de dessins et symboles (3), tâche 5 tâches courantes du métier (6), tâche 6 communication et mentorat (0).
- B : tâche 7 traçage (12), tâche 8 fabrication des composants (16).
- C : tâche 9 coupage et meulage non thermiques (6), tâche 10 oxycoupage OFC (7), tâche 11 plasma PAC (6), tâche 12 arc-air CAC-A (4).
- D : tâche 13 SMAW (18), tâche 14 FCAW / MCAW / GMAW (18), tâche 15 GTAW (13), tâche 16 SAW (5).

`meta.json` reprend ce tableau (codes, intitulés, nombre de questions) pour que l'examen blanc respecte automatiquement la pondération.

Référence : https://www.red-seal.ca/_conf/assets/custom/docms/welder/auto-evaluation.pdf
On utilise la structure (codes et intitulés de tâches, pondération). On ne recopie aucun paragraphe des documents officiels.

## 6. Format d'une question

```json
{
  "id": "B7-012",
  "tache": "B-7.02",
  "niveau": 2,
  "difficulte": "moyen",
  "statut": "brouillon",
  "enonce": "Texte de la question.",
  "choix": ["Choix A", "Choix B", "Choix C", "Choix D"],
  "reponse": 2,
  "explication": "Pourquoi la bonne réponse est la bonne.",
  "pourquoi_faux": {
    "0": "Pourquoi A est faux.",
    "1": "Pourquoi B est faux.",
    "3": "Pourquoi D est faux."
  },
  "astuce": "",
  "source": "Référence vérifiable (norme, manuel, fiche fabricant) ou « expérience terrain »",
  "maj": "2026-10-25"
}
```

- `id` : stable et unique, ne change jamais une fois publié (la progression des visiteurs en dépend). Format `<bloc><tâche>-<numéro>`.
- `niveau` : niveau de la question au sens des examens Sceau rouge, `1`, `2` ou `3` (critères détaillés dans `_specs/calibrage.md`, section 4) :
  - `1` connaissances et rappel : la réponse est un fait, un terme, une valeur ou une définition à connaître ;
  - `2` procédures et application : choisir ou ordonner une procédure, un réglage ou une méthode dans une situation donnée ;
  - `3` pensée critique : diagnostiquer une cause, interpréter un dessin ou une donnée, ou faire un calcul en plusieurs étapes.
  Cible : environ un tiers de chaque niveau sur l'ensemble de la banque, et à peu près dans chaque bloc.
- `difficulte` : `facile`, `moyen` ou `difficile` (difficulté ressentie, indépendante du niveau).
- `statut` : `brouillon` (rédigé, pas relu), `valide` (relu et approuvé par Maple Leaf), `retire` (ne plus afficher, mais ne pas supprimer pour garder l'id réservé). Seules les questions `valide` sont publiées.
- `reponse` : index (0 à 3) dans `choix`. Les choix sont mélangés à l'affichage, mais on stocke l'ordre d'origine.
- `melanger_choix` (facultatif) : `false` pour des choix chiffrés, qui sont alors affichés dans l'ordre du fichier, rangés dans l'ordre croissant comme à l'examen. Le script vérifie cet ordre et la répartition des bonnes réponses de ces questions entre A, B, C et D, pour qu'aucune position ne domine.

## 7. Règles de rédaction des questions

Contenu :

- 100 % original. Ne jamais reprendre, traduire ou reformuler de près des questions de banques existantes (sites de préparation, livres, examens). S'inspirer d'un sujet est permis, copier une question ne l'est pas.
- Chaque question est rattachée à une sous-tâche de la NPSR.
- Privilégier les mises en situation de chantier ou d'atelier (« Tu dois... Que fais-tu en premier ? ») plutôt que les définitions de manuel, mais en une phrase courte.
- Énoncés courts et directs, comme à l'examen : une question, ou une phrase de contexte suivie de la question. Environ 25 mots, 35 pour un calcul ; c'est un repère (le calibrage est une boussole), dépassable exceptionnellement si la question l'exige. L'énoncé contient toutes les données nécessaires, et aucune donnée inutile.
- Choix courts (une dizaine de mots au plus), de même famille et de même construction grammaticale. Les choix chiffrés sont présentés dans l'ordre croissant.
- Inclure des questions de calcul pour le traçage et la fabrication (développés, conversions, poids, angles, gabarits).
- Dosage du calcul : dans le bloc B, environ un tiers de questions de calcul et deux tiers de questions de méthode et de jugement d'atelier. Dans les blocs A, C et D, très peu de calcul.
- Quand il y a un calcul, privilégier les questions en deux étapes (par exemple convertir, puis en déduire un jeu, une épaisseur ou une surépaisseur) plutôt qu'une simple conversion.
- Calculs : données et choix donnés en impérial et en métrique. L'impérial s'exprime en pieds et pouces au 1/16 po près (ex. 6 pi 2 1/4 po), le métrique en millimètres. Le calcul doit pouvoir se faire avec une calculatrice scientifique de base (celle fournie à l'examen).
- Les quatre choix sont plausibles pour quelqu'un qui hésite. Aucun choix absurde ou hors sujet.
- La bonne réponse doit être répartie équitablement entre A, B, C et D dans les données (vérifier par un script).
- Une seule bonne réponse défendable. Éviter « toutes ces réponses » et « aucune de ces réponses ».
- Les normes (CSA W47.1, W59, W48, W178.2, AWS) sont paraphrasées, jamais citées longuement.

Langue :

- Français standard, terminologie canadienne du métier, celle de l'examen en français : SIMDUT, FDS, DMOS (WPS), ZAT, caniveau, débordement, magnétoscopie, ressuage, gougeage arc-air, antiretour de flamme, etc.
- On garde les sigles des procédés (SMAW, GMAW, FCAW, MCAW, GTAW, SAW, OFC, PAC, CAC-A) et des polarités (DCEP, DCEN), comme dans les documents Sceau rouge.
- Unités : métriques avec l'équivalent impérial entre parenthèses quand le métier utilise couramment l'impérial (po, pi³/h, psi) ; températures sous la forme « °C / °F ». Pour les calculs, voir la règle ci-dessus (impérial au 1/16 po et métrique).
- Tutoiement dans les énoncés.
- Jamais de tiret cadratin (—). Utiliser des virgules, des deux-points ou des parenthèses.

Processus :

1. Claude Code rédige des lots de questions par tâche, toutes en `statut: "brouillon"`.
2. Maple Leaf relit, corrige et passe chaque question à `valide`.
3. Claude Code ne passe JAMAIS une question à `valide` lui-même.

Prévoir un petit script (Python) qui vérifie les fichiers : ids uniques, `reponse` entre 0 et 3, `pourquoi_faux` présent pour chaque mauvais choix, répartition des bonnes réponses, nombre de questions valides par tâche comparé à la pondération, absence de tiret cadratin, `niveau` renseigné (1, 2 ou 3) et répartition des niveaux.

Calibrage et couverture : `_specs/calibrage.md` (forme des questions officielles, niveaux, calculs, distracteurs) et `_specs/couverture.md` (liste de contrôle des sujets par sous-tâche).

## 8. Fonctionnement du quiz

Écran d'accueil :

- Choix du mode : **Entraînement** (correction et explication après chaque question) ou **Examen blanc** (correction à la fin).
- Filtres en mode entraînement : bloc (ou tous), type de questions (toutes / seulement mes erreurs / jamais vues), nombre (10, 25, 50).
- L'examen blanc tire 125 questions selon la pondération officielle (ou une version courte de 50 questions au prorata), avec le seuil de 70 %.
- Tableau de progression : par bloc, nombre de questions maîtrisées (dernière réponse bonne), vues, erreurs à revoir.
- Bouton pour remettre la progression à zéro (avec confirmation).

Pendant la série :

- Les questions et l'ordre des choix sont mélangés à chaque série.
- Barre de progression, numéro de question, bloc et tâche affichés.
- En entraînement : après validation, afficher la bonne réponse, l'explication, la raison pour laquelle le choix fait est faux, et l'astuce s'il y en a une.
- Bouton « Signaler une erreur » sur chaque question : ouvre un lien `mailto:` (ou un formulaire Brevo) prérempli avec l'id de la question.

Sauvegarde (`localStorage`, une seule clé, par exemple `mls-sceau-rouge-v1`) :

- Par question : nombre de fois vue, nombre de bonnes réponses, dernier résultat.
- La série en cours (liste des ids, ordre des choix, réponses déjà données, mode, position) pour pouvoir la reprendre. Au retour, proposer « Reprendre ta série (6/10) » ou « Nouvelle série ».
- Un numéro de version du format pour migrer proprement plus tard.
- Option (phase 2) : bouton « Copier mon code de progression » / « Importer un code » pour passer d'un appareil à l'autre sans compte.

Fin de série :

- Score, verdict par rapport à 70 %, résultat par bloc.
- Liste des questions ratées avec leur explication.
- Un encart discret et utile vers les contenus payants, adapté au contexte (par exemple vers la formation sur la carrière au Canada). Jamais de pop-up, jamais de blocage.
- Une invitation facultative à laisser son email (formulaire Brevo) pour recevoir un plan de révision ou les nouvelles questions.

Mesure d'audience (Google Analytics 4, via le Tag Manager du site) :

- Événements : `quiz_start` (mode, bloc, nombre), `quiz_complete` (mode, score), `question_report` (id). Aucune donnée personnelle.

Termes de chantier (lexique) :

- Les fichiers de questions restent en français officiel, celui de l'examen. Le moteur ajoute à l'affichage, entre parenthèses, le terme de chantier québécois à côté de chaque terme officiel reconnu du lexique : « caniveau (undercut) ».
- Seuls les termes du lexique au statut `valide` sont utilisés (comme pour les questions, les brouillons ne s'affichent qu'en local).
- L'annotation s'applique aux énoncés, aux choix et aux explications, de façon uniforme : à tous les termes reconnus et à tous les choix, sans tenir compte de la bonne réponse, pour ne jamais donner d'indice.
- Un interrupteur « Termes de chantier » contrôle cet affichage : activé par défaut en entraînement, désactivé par défaut en examen blanc (comme le jour de l'examen). Le choix du visiteur est mémorisé dans `localStorage` (dans la clé unique de l'outil).
- Dans les explications, le terme annoté renvoie aussi à son ancre dans la page `/lexique-soudure/`. Pas de lien dans les énoncés ni dans les choix (pas d'interruption pendant la réponse).
- Prérequis : le lexique (données) et la page `/lexique-soudure/` doivent exister avant l'activation. Tant que la page n'existe pas, aucun lien n'est créé (règle du site : jamais de lien vers une URL inexistante).
- Décisions du 25 octobre 2026 :
  - Lexique : `_data/lexique.json` (au niveau du site, il servira aussi à `/lexique-soudure/`). Champs : `id` (ancre, minuscules et tirets), `officiel`, `formes`, `chantier`, `definition`, `statut`, `source`, `maj`. Claude rédige les termes en `brouillon`, l'éditeur les valide.
  - Variantes : chaque terme liste ses formes (singulier, pluriel). Le moteur gère seulement la majuscule initiale et l'élision. Une forme n'appartient qu'à un seul terme ; la forme la plus longue l'emporte (« cordon de finition » avant « cordon »).
  - Première occurrence de chaque terme seulement, dans chaque champ (énoncé, chaque choix, explication, pourquoi_faux, astuce).
  - Interrupteur mémorisé par mode (entraînement, examen blanc), dans `preferences.termes` de la clé unique.
  - Choix : tout ou rien par question. Les choix ne sont annotés que si les quatre contiennent un terme du lexique ; sinon aucun ne l'est. Des parenthèses sur certains choix seulement pourraient désigner la bonne réponse. Le script de vérification liste les questions concernées.
  - Variante à tester (réglage `TERMES_PRESENTATION` en tête de `js/quiz.js`) : `"tout-ou-rien"` (par défaut) ou `"ligne"`. En `"ligne"`, l'énoncé et les choix restent sans parenthèses, et une ligne « Termes de chantier : X = Y, Z = W » sous l'énoncé regroupe, par ordre alphabétique, les termes trouvés dans l'énoncé et les quatre choix, sans les rattacher à un choix. Dans les deux cas, les explications gardent les parenthèses. L'éditeur choisira après essai.
  - Champs ajoutés : `france` (terme employé en France, vide en cas de doute) et `a_confirmer` (booléen). Aucun terme ne passe en `valide` avant la relecture complète du lexique par l'éditeur.
  - « bride » garde son sens officiel (flange, tuyauterie) ; l'outil de serrage est « serre-joint » (clamp).

## 9. Page pilier SEO

`/sceau-rouge/` : « Examen Sceau rouge soudeur : le guide complet en français ».

- Ce qu'est l'examen, qui peut le passer, format (125 questions, 70 %), pondération par bloc.
- Comment se préparer, liens vers les documents officiels (guide d'autoévaluation, NPSR, guide de préparation).
- Lien bien visible vers l'outil d'entraînement.
- Le parcours de Maple Leaf (sans nommer de clients, « plus de dix ans » d'expérience).
- FAQ avec balisage `FAQPage` en JSON-LD.
- Mention claire : « Outil indépendant, non affilié au programme Sceau rouge ni au gouvernement du Canada. »

## 10. Ordre de réalisation

1. Lire le site existant et proposer l'intégration (layout, styles) avant de coder.
2. `meta.json` et le script de vérification.
3. Le moteur du quiz (`quiz.js`) avec quelques questions d'exemple marquées `brouillon` et affichées seulement en local.
4. La sauvegarde et la reprise de série.
5. Les lots de questions, en commençant par le bloc B (traçage et fabrication), le moins bien couvert par les ressources existantes.
6. La page pilier SEO.
7. Phase 2 : code de transfert de progression, nouvelles questions, ajustements selon les stats.
