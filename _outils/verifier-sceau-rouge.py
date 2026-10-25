#!/usr/bin/env python3
"""
verifier-sceau-rouge.py : contrôle des données de l'outil Sceau rouge (_data/sceau_rouge/).

Usage :
    py -3.12 _outils/verifier-sceau-rouge.py            (erreurs : code de sortie 1)
    py -3.12 _outils/verifier-sceau-rouge.py --strict   (les avertissements comptent aussi comme des erreurs)

meta.json :
  - blocs A à D, tâches numérotées de 1 à N sans trou, sous-tâches <tâche>.01, .02... sans trou ;
  - codes uniques, intitulés renseignés ;
  - somme des questions des tâches = questions du bloc, somme des blocs = questions de l'examen ;
  - note de passage et version courte cohérentes ; aucun tiret cadratin.
  Affiche la pondération et la répartition de la version courte (au prorata, plus forts restes).

bloc_a.json à bloc_d.json (liste de questions, format de _specs/sceau-rouge.md, section 6) :
  - champs obligatoires, id unique au format <bloc><tâche>-<numéro> (ex. B7-012), cohérent avec « tache » ;
  - « tache » = une sous-tâche de meta.json, du bloc du fichier ;
  - difficulte (facile, moyen, difficile), statut (brouillon, valide, retire), date « maj » valide ;
  - 4 choix non vides et distincts, « reponse » entre 0 et 3 ;
  - « pourquoi_faux » renseigné pour chaque mauvais choix, et seulement pour eux ;
  - pas de « toutes ces réponses » ni « aucune de ces réponses », aucun tiret cadratin ;
  - aucun id déjà commité ne disparaît (un id publié est réservé à vie : passer la question à « retire ») ;
  - champ « niveau » (1, 2 ou 3) et répartition des niveaux, au total et par bloc (cible : un tiers chacun) ;
  - « melanger_choix » facultatif : false pour des choix chiffrés, qui doivent alors être dans l'ordre croissant ;
  - répartition des bonnes réponses entre A, B, C et D, au total et pour les questions à choix non mélangés ;
  - nombre de questions valides par tâche comparé à la pondération officielle.

_data/lexique.json (termes de chantier affichés entre parenthèses dans le quiz) :
  - champs, id en minuscules (ancre de /lexique-soudure/), statut, date, formes non vides ;
  - « france » (terme employé en France, vide en cas de doute) et « a_confirmer » (booléen) ;
  - une forme n'appartient qu'à un seul terme ; nombre de questions qui emploient chaque terme.
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DOSSIER = RACINE / "_data" / "sceau_rouge"  # remplaçable par --dossier (tests)
TIRET = "\u2014"  # tiret cadratin
CHAMPS = ["id", "tache", "niveau", "difficulte", "statut", "enonce", "choix", "reponse", "explication",
          "pourquoi_faux", "astuce", "source", "maj"]
FACULTATIFS = ["melanger_choix"]  # false : choix affichés dans l'ordre du fichier (choix chiffrés, ordre croissant)
NIVEAUX = {1, 2, 3}
DIFFICULTES = {"facile", "moyen", "difficile"}
STATUTS = {"brouillon", "valide", "retire"}
INTERDITS = re.compile(r"(?i)\b(toutes|aucune) (de )?(ces|les|des) (réponses|choix|propositions)\b")
LETTRES = "ABCD"

erreurs, avertissements = [], []


def erreur(msg):
    erreurs.append(msg)


def avert(msg):
    avertissements.append(msg)


def chaines(obj, chemin=""):
    """Toutes les chaînes d'un objet JSON, avec leur chemin."""
    if isinstance(obj, str):
        yield chemin, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from chaines(v, f"{chemin}.{k}" if chemin else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from chaines(v, f"{chemin}[{i}]")


def charger(fichier):
    try:
        return json.loads(fichier.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        erreur(f"{fichier.name} : JSON illisible ({e})")
        return None


def prorata(poids, total):
    """Répartition entière au prorata (méthode des plus forts restes)."""
    somme = sum(poids.values())
    bruts = {k: v * total / somme for k, v in poids.items()}
    parts = {k: int(b) for k, b in bruts.items()}
    reste = total - sum(parts.values())
    for k in sorted(bruts, key=lambda k: (bruts[k] - parts[k], poids[k]), reverse=True)[:reste]:
        parts[k] += 1
    return parts


# ---------------------------------------------------------------- meta.json
def verifier_meta(meta):
    sous_taches, taches = {}, {}
    for chemin, s in chaines(meta):
        if TIRET in s:
            erreur(f"meta.json : tiret cadratin dans {chemin}")
    if not isinstance(meta.get("format"), int):
        erreur("meta.json : « format » doit être un entier")
    ex = meta.get("examen", {})
    total, note, courte = ex.get("questions"), ex.get("note_passage"), ex.get("questions_version_courte")
    if not isinstance(total, int) or total <= 0:
        erreur("meta.json : examen.questions doit être un entier positif")
    if not isinstance(note, (int, float)) or not 0 < note <= 100:
        erreur("meta.json : examen.note_passage doit être un pourcentage entre 0 et 100")
    if not isinstance(courte, int) or not 0 < courte <= (total or 0):
        erreur("meta.json : examen.questions_version_courte doit être entre 1 et examen.questions")
    try:
        date.fromisoformat(meta.get("maj", ""))
    except ValueError:
        erreur("meta.json : « maj » doit être une date AAAA-MM-JJ")
    for i, src in enumerate(meta.get("sources", [])):
        if not str(src.get("url", "")).startswith("https://"):
            erreur(f"meta.json : sources[{i}] sans URL https")

    blocs = meta.get("blocs", [])
    if [b.get("code") for b in blocs] != list(LETTRES):
        erreur(f"meta.json : blocs attendus A, B, C, D dans l'ordre (trouvés : {[b.get('code') for b in blocs]})")
    numero_attendu = 1
    somme_blocs = 0
    for b in blocs:
        bc = b.get("code", "?")
        if not b.get("intitule"):
            erreur(f"meta.json : bloc {bc} sans intitulé")
        somme_taches = 0
        for t in b.get("taches", []):
            tc = t.get("code", "")
            m = re.fullmatch(rf"{bc}-(\d+)", tc)
            if not m:
                erreur(f"meta.json : code de tâche « {tc} » invalide dans le bloc {bc}")
                continue
            if int(m.group(1)) != numero_attendu:
                erreur(f"meta.json : tâche {tc} trouvée, tâche n° {numero_attendu} attendue")
            numero_attendu = int(m.group(1)) + 1
            if tc in taches:
                erreur(f"meta.json : tâche {tc} en double")
            if not t.get("intitule"):
                erreur(f"meta.json : tâche {tc} sans intitulé")
            q = t.get("questions")
            if not isinstance(q, int) or q < 0:
                erreur(f"meta.json : tâche {tc}, « questions » doit être un entier positif ou nul")
                q = 0
            somme_taches += q
            taches[tc] = {"bloc": bc, "questions": q, "intitule": t.get("intitule", ""), "sous_taches": []}
            for j, st in enumerate(t.get("sous_taches", []), 1):
                sc = st.get("code", "")
                if sc != f"{tc}.{j:02d}":
                    erreur(f"meta.json : sous-tâche « {sc} » trouvée, « {tc}.{j:02d} » attendue")
                if sc in sous_taches:
                    erreur(f"meta.json : sous-tâche {sc} en double")
                if not st.get("intitule"):
                    erreur(f"meta.json : sous-tâche {sc} sans intitulé")
                sous_taches[sc] = tc
                taches[tc]["sous_taches"].append(sc)
            if not taches[tc]["sous_taches"]:
                erreur(f"meta.json : tâche {tc} sans sous-tâche")
        if somme_taches != b.get("questions"):
            erreur(f"meta.json : bloc {bc}, somme des tâches = {somme_taches}, bloc = {b.get('questions')}")
        somme_blocs += b.get("questions") or 0
    if total is not None and somme_blocs != total:
        erreur(f"meta.json : somme des blocs = {somme_blocs}, examen = {total}")

    # Rapport de pondération
    if isinstance(total, int) and isinstance(courte, int) and taches:
        # Version courte : prorata des blocs, puis des tâches à l'intérieur de chaque bloc
        court_blocs = prorata({b["code"]: b["questions"] for b in blocs}, courte)
        court = {}
        for b in blocs:
            poids = {tc: t["questions"] for tc, t in taches.items() if t["bloc"] == b["code"] and t["questions"] > 0}
            if poids:
                court.update(prorata(poids, court_blocs[b["code"]]))
        print(f"Examen : {total} questions, note de passage {note} %, version courte {courte} questions")
        print(f"{'':6}{'Questions':>10}{'Part':>7}{'Courte':>8}  Intitulé")
        for b in blocs:
            bt = [tc for tc, t in taches.items() if t["bloc"] == b["code"]]
            print(f"{b['code']:6}{b['questions']:>10}{b['questions'] / total * 100:>6.0f} %"
                  f"{sum(court.get(tc, 0) for tc in bt):>8}  {b['intitule']}")
            for tc in bt:
                t = taches[tc]
                print(f"  {tc:<6}{t['questions']:>8}{t['questions'] / total * 100:>6.1f} %"
                      f"{court.get(tc, 0):>8}  {t['intitule'][:70]} ({len(t['sous_taches'])} sous-tâches)")
        print(f"{'Total':6}{somme_blocs:>10}{'':>7}{sum(court.values()):>8}")
    return sous_taches, taches


# ---------------------------------------------------------------- questions
def ids_commites(fichier):
    """Ids présents dans la version commitée du fichier (vide si le fichier n'est pas encore commité)."""
    try:
        chemin = fichier.resolve().relative_to(RACINE).as_posix()
    except ValueError:
        return set()  # dossier de test hors du dépôt
    r = subprocess.run(["git", "show", f"HEAD:{chemin}"], cwd=RACINE, capture_output=True,
                       text=True, encoding="utf-8")
    if r.returncode != 0:
        return set()
    try:
        return {q.get("id") for q in json.loads(r.stdout) if isinstance(q, dict)}
    except json.JSONDecodeError:
        return set()


def verifier_questions(sous_taches, taches):
    toutes, vus, enonces = [], {}, {}
    fichiers = sorted(DOSSIER.glob("bloc_*.json"))
    for f in fichiers:
        m = re.fullmatch(r"bloc_([a-d])\.json", f.name)
        if not m:
            erreur(f"{f.name} : nom attendu bloc_a.json à bloc_d.json")
            continue
        bloc = m.group(1).upper()
        data = charger(f)
        if data is None:
            continue
        if not isinstance(data, list):
            erreur(f"{f.name} : le fichier doit contenir une liste de questions")
            continue
        presents = set()
        for n, q in enumerate(data):
            ref = f"{f.name}[{n}]"
            if not isinstance(q, dict):
                erreur(f"{ref} : une question doit être un objet")
                continue
            qid = q.get("id", "")
            ref = f"{f.name} {qid or f'[{n}]'}"
            presents.add(qid)
            for c in CHAMPS:
                if c not in q:
                    erreur(f"{ref} : champ « {c} » manquant")
            for c in set(q) - set(CHAMPS) - set(FACULTATIFS):
                avert(f"{ref} : champ inconnu « {c} »")
            for chemin, s in chaines(q):
                if TIRET in s:
                    erreur(f"{ref} : tiret cadratin dans « {chemin} »")
            # id et tâche
            mid = re.fullmatch(r"([A-D])(\d{1,2})-(\d{3})", qid)
            if not mid:
                erreur(f"{ref} : id invalide (format attendu : B7-012)")
            if qid in vus:
                erreur(f"{ref} : id déjà utilisé dans {vus[qid]}")
            vus[qid] = f.name
            st = q.get("tache", "")
            if st not in sous_taches:
                erreur(f"{ref} : sous-tâche « {st} » absente de meta.json")
            else:
                tc = sous_taches[st]
                if taches[tc]["bloc"] != bloc:
                    erreur(f"{ref} : sous-tâche {st} hors du bloc {bloc}")
                if mid and (mid.group(1) != taches[tc]["bloc"] or f"{mid.group(1)}-{int(mid.group(2))}" != tc):
                    erreur(f"{ref} : l'id ne correspond pas à la tâche {tc}")
                if taches[tc]["questions"] == 0:
                    avert(f"{ref} : la tâche {tc} ne compte aucune question à l'examen")
            # valeurs
            niveau = q.get("niveau")
            if not isinstance(niveau, int) or isinstance(niveau, bool) or niveau not in NIVEAUX:
                erreur(f"{ref} : niveau « {niveau} » invalide (1, 2 ou 3)")
            if "melanger_choix" in q:
                if not isinstance(q["melanger_choix"], bool):
                    erreur(f"{ref} : « melanger_choix » doit valoir true ou false")
                elif q["melanger_choix"] is False and isinstance(q.get("choix"), list):
                    valeurs = [premier_nombre(c) for c in q["choix"]]
                    if None in valeurs:
                        avert(f"{ref} : choix non mélangés, mais tous ne commencent pas par une valeur chiffrée")
                    elif valeurs != sorted(valeurs):
                        erreur(f"{ref} : choix non mélangés qui ne sont pas dans l'ordre croissant")
            if q.get("difficulte") not in DIFFICULTES:
                erreur(f"{ref} : difficulte « {q.get('difficulte')} » invalide")
            if q.get("statut") not in STATUTS:
                erreur(f"{ref} : statut « {q.get('statut')} » invalide")
            try:
                date.fromisoformat(q.get("maj", ""))
            except (TypeError, ValueError):
                erreur(f"{ref} : « maj » doit être une date AAAA-MM-JJ")
            for c in ("enonce", "explication", "source"):
                if not str(q.get(c, "")).strip():
                    erreur(f"{ref} : « {c} » vide")
            choix = q.get("choix")
            if not (isinstance(choix, list) and len(choix) == 4 and all(isinstance(c, str) and c.strip() for c in choix)):
                erreur(f"{ref} : « choix » doit contenir 4 textes non vides")
                choix = None
            elif len({c.strip().lower() for c in choix}) < 4:
                erreur(f"{ref} : deux choix identiques")
            rep = q.get("reponse")
            if not isinstance(rep, int) or isinstance(rep, bool) or not 0 <= rep <= 3:
                erreur(f"{ref} : « reponse » doit être un entier de 0 à 3")
                rep = None
            pf = q.get("pourquoi_faux")
            if not isinstance(pf, dict):
                erreur(f"{ref} : « pourquoi_faux » doit être un objet")
            elif rep is not None:
                attendus = {str(i) for i in range(4) if i != rep}
                if set(pf) != attendus:
                    erreur(f"{ref} : « pourquoi_faux » attendu pour les choix {sorted(attendus)}, trouvé {sorted(pf)}")
                for k, v in pf.items():
                    if not str(v).strip():
                        erreur(f"{ref} : « pourquoi_faux » vide pour le choix {k}")
            textes = [q.get("enonce", "")] + (choix or [])
            if any(INTERDITS.search(str(t)) for t in textes):
                erreur(f"{ref} : choix du type « toutes / aucune de ces réponses » interdit")
            cle = re.sub(r"\W+", " ", str(q.get("enonce", "")).lower()).strip()
            if cle and cle in enonces:
                avert(f"{ref} : même énoncé que {enonces[cle]}")
            enonces[cle] = qid
            toutes.append({**q, "_bloc": bloc})
        for perdu in sorted(i for i in ids_commites(f) - presents if i):
            erreur(f"{f.name} : l'id {perdu} a disparu (un id commité est réservé : passer la question à « retire »)")
    return fichiers, toutes


def premier_nombre(texte):
    """Valeur de la première mesure d'un choix : « 6 pi 2 1/4 po (1 885 mm) » -> 74,25 (pouces) ; « 1 885 mm » -> 1885."""
    s = str(texte).replace("\u00a0", " ")
    m = re.match(r"\s*(\d+)\s*pi\b(?:\s+(\d+)?(?:\s*(\d+)/(\d+))?\s*po)?", s)  # « 6 pi 2 1/4 po », « 12 pi »
    if m:
        return int(m.group(1)) * 12 + int(m.group(2) or 0) + (int(m.group(3)) / int(m.group(4)) if m.group(3) else 0)
    m = re.match(r"\s*(\d+)?(?:\s+)?(\d+)/(\d+)\s*po", s)
    if m:
        return int(m.group(1) or 0) + int(m.group(2)) / int(m.group(3))
    m = re.match(r"\s*(\d{1,3}(?: \d{3})*(?:,\d+)?|\d+(?:,\d+)?)", s)
    if m:
        return float(m.group(1).replace(" ", "").replace(",", "."))
    return None


def repartition(questions, titre, seuil_n, ecart):
    """Affiche la répartition des bonnes réponses A/B/C/D et avertit si une position domine."""
    compte = [sum(q["reponse"] == i for q in questions) for i in range(4)]
    print(f"{titre} : " + ", ".join(f"{LETTRES[i]} {compte[i]}" for i in range(4)))
    if len(questions) >= seuil_n:
        for i, c in enumerate(compte):
            part = c / len(questions) * 100
            if part - 25 > ecart:
                avert(f"{titre.lower()} : la position {LETTRES[i]} domine ({part:.0f} % des bonnes réponses, cible 25 %)")


def rapport_questions(toutes, taches):
    actives = [q for q in toutes if q.get("statut") != "retire" and isinstance(q.get("reponse"), int)]
    par_statut = {s: sum(q.get("statut") == s for q in toutes) for s in sorted(STATUTS)}
    print(f"\nQuestions : {len(toutes)} ({', '.join(f'{s} {n}' for s, n in par_statut.items())})")
    # Répartition des bonnes réponses
    if actives:
        compte = [sum(q["reponse"] == i for q in actives) for i in range(4)]
        print("Bonnes réponses (hors retirées) : " + ", ".join(f"{LETTRES[i]} {compte[i]}" for i in range(4)))
        if len(actives) >= 20:
            for i, c in enumerate(compte):
                part = c / len(actives) * 100
                if abs(part - 25) > 7:
                    avert(f"répartition déséquilibrée : {LETTRES[i]} = {part:.0f} % des bonnes réponses (cible 25 %)")
    # Bonnes réponses des questions à choix non mélangés (ordre croissant) : la position ne doit pas trahir la réponse
    fixes = [q for q in actives if q.get("melanger_choix") is False]
    if fixes:
        repartition(fixes, f"Choix non mélangés ({len(fixes)} questions)", seuil_n=8, ecart=15)
    # Niveaux : environ un tiers de chaque, sur la banque et par bloc
    avec_niveau = [q for q in actives if q.get("niveau") in NIVEAUX]
    if avec_niveau:
        def ligne(qs):
            return ", ".join(f"niveau {n} : {sum(q['niveau'] == n for q in qs)}" for n in sorted(NIVEAUX))
        print("Niveaux (hors retirées) : " + ligne(avec_niveau))
        for b in sorted({q["_bloc"] for q in avec_niveau}):
            qs = [q for q in avec_niveau if q["_bloc"] == b]
            print(f"  bloc {b} ({len(qs)}) : " + ligne(qs))
            if len(qs) >= 15:
                for n in sorted(NIVEAUX):
                    part = sum(q["niveau"] == n for q in qs) / len(qs) * 100
                    if abs(part - 100 / 3) > 15:
                        avert(f"bloc {b} : niveau {n} = {part:.0f} % des questions (cible environ 33 %)")
    # Couverture par tâche (questions valides)
    print(f"\n{'Tâche':<7}{'Examen':>7}{'Valides':>9}{'Brouillons':>12}")
    for tc, t in taches.items():
        valides = sum(q.get("statut") == "valide" and q.get("tache", "").startswith(tc + ".") for q in toutes)
        brouillons = sum(q.get("statut") == "brouillon" and q.get("tache", "").startswith(tc + ".") for q in toutes)
        marque = "" if valides >= t["questions"] else f"   il manque {t['questions'] - valides} valide(s) pour un examen blanc complet"
        print(f"{tc:<7}{t['questions']:>7}{valides:>9}{brouillons:>12}{marque}")


# ---------------------------------------------------------------- lexique
CHAMPS_LEXIQUE = ["id", "officiel", "formes", "chantier", "france", "a_confirmer", "definition", "statut", "source", "maj"]


def verifier_lexique(fichier, questions):
    """Lexique des termes de chantier (_data/lexique.json) : format, formes uniques, emploi dans les questions."""
    if not fichier.exists():
        print("\nLexique : aucun fichier (_data/lexique.json).")
        return
    lex = charger(fichier)
    if lex is None:
        return
    if not isinstance(lex, list):
        erreur("lexique.json : le fichier doit contenir une liste de termes")
        return
    ids, formes = set(), {}
    for n, e in enumerate(lex):
        ref = f"lexique.json {e.get('id') or f'[{n}]'}" if isinstance(e, dict) else f"lexique.json [{n}]"
        if not isinstance(e, dict):
            erreur(f"{ref} : un terme doit être un objet")
            continue
        for c in CHAMPS_LEXIQUE:
            if c not in e:
                erreur(f"{ref} : champ « {c} » manquant")
        for c in set(e) - set(CHAMPS_LEXIQUE):
            avert(f"{ref} : champ inconnu « {c} »")
        for chemin, s in chaines(e):
            if TIRET in s:
                erreur(f"{ref} : tiret cadratin dans « {chemin} »")
        eid = e.get("id", "")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", str(eid)):
            erreur(f"{ref} : id invalide (minuscules, chiffres et tirets : il sert d'ancre dans /lexique-soudure/)")
        if eid in ids:
            erreur(f"{ref} : id en double")
        ids.add(eid)
        for c in ("officiel", "chantier", "definition", "source"):
            if not str(e.get(c, "")).strip():
                erreur(f"{ref} : « {c} » vide")
        if not isinstance(e.get("france", ""), str):
            erreur(f"{ref} : « france » doit être un texte (vide en cas de doute)")
        if not isinstance(e.get("a_confirmer"), bool):
            erreur(f"{ref} : « a_confirmer » doit valoir true ou false")
        elif e.get("a_confirmer") and e.get("statut") == "valide":
            avert(f"{ref} : terme validé mais encore « a_confirmer »")
        if e.get("statut") not in STATUTS:
            erreur(f"{ref} : statut « {e.get('statut')} » invalide")
        try:
            date.fromisoformat(e.get("maj", ""))
        except (TypeError, ValueError):
            erreur(f"{ref} : « maj » doit être une date AAAA-MM-JJ")
        fs = e.get("formes")
        if not (isinstance(fs, list) and fs and all(isinstance(f, str) and f.strip() for f in fs)):
            erreur(f"{ref} : « formes » doit être une liste de textes non vides")
            continue
        if e.get("officiel") not in fs:
            avert(f"{ref} : le terme officiel « {e.get('officiel')} » ne figure pas dans ses formes")
        for f in fs:
            cle = f.lower()
            if cle in formes and formes[cle] != eid:
                erreur(f"{ref} : la forme « {f} » appartient déjà au terme {formes[cle]}")
            formes[cle] = eid

    # Emploi dans les questions actives (même reconnaissance que js/quiz.js : mots entiers, élision)
    actives = [q for q in questions if q.get("statut") != "retire"]
    textes = {q.get("id"): " ".join([str(q.get("enonce", "")), *map(str, q.get("choix") or []), str(q.get("explication", "")),
                                     str(q.get("astuce", "")), *map(str, (q.get("pourquoi_faux") or {}).values())])
              for q in actives}
    par_statut = ", ".join(f"{s} {sum(isinstance(e, dict) and e.get('statut') == s for e in lex)}" for s in sorted(STATUTS))
    a_conf = sum(1 for e in lex if isinstance(e, dict) and e.get("a_confirmer") is True)
    sans_fr = sum(1 for e in lex if isinstance(e, dict) and not str(e.get("france", "")).strip())
    print(f"\nLexique : {len(lex)} termes ({par_statut}) ; {a_conf} à confirmer ; {sans_fr} sans terme de France")
    jamais = []
    for e in lex:
        if not isinstance(e, dict) or not isinstance(e.get("formes"), list):
            continue
        motif = re.compile(r"(?<![\w])(?:" + "|".join(re.escape(f).replace("'", "['’]") for f in sorted(e["formes"], key=len, reverse=True)) + r")(?![\w])", re.I)
        n = sum(1 for tx in textes.values() if motif.search(tx.replace("\u00a0", " ")))
        if n == 0:
            jamais.append(e.get("id"))
        print(f"  {e.get('id', '?'):<22} {e.get('officiel', ''):<26} ({e.get('chantier', '')}) : {n} question(s)")
    if jamais:
        print("  Termes employés dans aucune question pour l'instant : " + ", ".join(jamais))

    # Choix : le moteur les annote en tout ou rien (seulement si les quatre contiennent un terme du lexique),
    # pour ne jamais distinguer un choix. On liste les questions où les choix restent sans annotation.
    toutes_formes = sorted({f for e in lex if isinstance(e, dict) and isinstance(e.get("formes"), list) for f in e["formes"]},
                           key=len, reverse=True)
    if toutes_formes:
        motif_tous = re.compile(r"(?<![\w])(?:" + "|".join(re.escape(f).replace("'", "['’]") for f in toutes_formes) + r")(?![\w])", re.I)
        partiels = []
        for q in actives:
            choix = q.get("choix") or []
            n = sum(1 for c in choix if motif_tous.search(str(c).replace("\u00a0", " ")))
            if 0 < n < len(choix):
                partiels.append(f"{q.get('id')} ({n}/{len(choix)})")
        if partiels:
            print("  Choix non annotés (tout ou rien : certains choix seulement ont un terme du lexique) : " + ", ".join(partiels))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    p.add_argument("--strict", action="store_true", help="les avertissements comptent comme des erreurs")
    p.add_argument("--dossier", help="dossier de données à contrôler (par défaut : _data/sceau_rouge)")
    a = p.parse_args()
    global DOSSIER
    if a.dossier:
        DOSSIER = Path(a.dossier).resolve()

    meta = charger(DOSSIER / "meta.json") if (DOSSIER / "meta.json").exists() else None
    if meta is None:
        erreur("meta.json introuvable ou illisible")
        sous_taches, taches = {}, {}
    else:
        sous_taches, taches = verifier_meta(meta)
    fichiers, toutes = verifier_questions(sous_taches, taches)
    if fichiers:
        rapport_questions(toutes, taches)
    else:
        print("\nAucun fichier de questions (bloc_a.json à bloc_d.json) pour l'instant.")
    # Lexique : _data/lexique.json (ou lexique.json du dossier de test passé avec --dossier)
    verifier_lexique((DOSSIER / "lexique.json") if a.dossier else (RACINE / "_data" / "lexique.json"), toutes)

    for av in avertissements:
        print("AVERTISSEMENT :", av)
    if erreurs or (a.strict and avertissements):
        print("À CORRIGER :")
        for e in erreurs:
            print("  -", e)
        sys.exit(1)
    print(f"OK : données Sceau rouge conformes ({len(sous_taches)} sous-tâches, {len(toutes)} questions).")


if __name__ == "__main__":
    main()
