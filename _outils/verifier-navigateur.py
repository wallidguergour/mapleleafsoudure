#!/usr/bin/env python3
"""
verifier-navigateur.py : contrôles dans Chrome (bandeau de cookies, liens, page de vente, vidéo d'un article).

Usage :
    py -3.12 _outils/verifier-navigateur.py
    py -3.12 _outils/verifier-navigateur.py --article /formation-soudure/mon-article/

Le script construit le site (bundle exec jekyll build) dans un dossier temporaire et le sert lui-même.
Prérequis : py -3.12 -m pip install --user playwright (utilise le Chrome installé, aucun téléchargement).

Contrôles :
  1. Liens internes et ancres de toutes les pages (les liens provisoires « [[ ... ]] » sont signalés à part).
  2. Bandeau sur chaque page : visible, aucune requête Google Tag Manager ou Analytics avant le choix,
     boutons « Tout accepter » et « Tout refuser » de même taille, aucune erreur JavaScript.
  3. Refus, acceptation (GTM chargé, analytics_storage granted) et retrait du consentement.
  4. Page de vente : 99 € par défaut, 69 € et code AERO avec ?src=yt-module33.
  5. Avec --article : position du lecteur vidéo (visible sans défiler), sur ordinateur et sur mobile.
  6. Outil Sceau rouge (/sceau-rouge/entrainement/) : série complète, reprise après rechargement,
     progression enregistrée, filtre « Mes erreurs », fonctionnement sans stockage du navigateur.
Code de sortie 1 en cas de problème.
"""

import argparse
import functools
import html.parser
import http.server
import re
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright

RACINE = Path(__file__).resolve().parent.parent
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
GOOGLE = ("googletagmanager.com", "google-analytics.com", "analytics.google.com")
PORT = 4011


class Liens(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.liens, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        for k in ("href", "src"):
            if a.get(k):
                self.liens.append(a[k])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--article", help="URL relative d'un article à contrôler (position de la vidéo)")
    a = p.parse_args()
    problemes, provisoires = [], []

    # Build et serveur local
    site = Path(tempfile.mkdtemp(prefix="site-verif-"))
    print("Build du site...")
    if subprocess.run("bundle exec jekyll build -q -d " + f'"{site}"', shell=True, cwd=RACINE,
                      capture_output=True).returncode != 0:
        sys.exit("ÉCHEC : le build Jekyll a échoué.")
    class Silencieux(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    handler = functools.partial(Silencieux, directory=str(site))
    serveur = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{PORT}"

    pages = sorted("/" + str(f.relative_to(site)).replace("\\", "/").replace("index.html", "")
                   for f in site.rglob("*.html")
                   if 'http-equiv="refresh"' not in f.read_text(encoding="utf-8", errors="ignore"))
    print(f"{len(pages)} pages")

    # 1. Liens
    cache = {}

    def get(url):
        if url not in cache:
            try:
                with urllib.request.urlopen(url, timeout=15) as r:
                    cache[url] = (r.status, r.read())
            except urllib.error.HTTPError as e:
                cache[url] = (e.code, b"")
        return cache[url]

    for page in pages:
        parseur = Liens()
        parseur.feed(get(base + page)[1].decode("utf-8"))
        for lien in parseur.liens:
            u = urlparse(urljoin(base + page, lien))
            if u.netloc != f"127.0.0.1:{PORT}" or lien.startswith(("mailto:", "data:")):
                continue
            if "[[" in lien:
                provisoires.append(f"{page} : {lien}")
                continue
            statut, corps = get(u._replace(fragment="").geturl())
            if statut != 200:
                problemes.append(f"lien {page} -> {lien} : {statut}")
            elif u.fragment:
                cible = Liens()
                cible.feed(corps.decode("utf-8"))
                if u.fragment not in cible.ids:
                    problemes.append(f"ancre introuvable {page} -> {lien}")

    with sync_playwright() as pw:
        navigateur = pw.chromium.launch(executable_path=CHROME, headless=True)

        def contexte(**kw):
            c = navigateur.new_context(user_agent=UA, **kw)
            # CookieConsent masque le bandeau aux robots : on se présente comme un visiteur normal
            c.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => false});")
            return c

        # 2. Bandeau sur chaque page
        for page in pages:
            c = contexte(viewport={"width": 1366, "height": 850})
            requetes, erreurs, echecs = [], [], []
            c.on("request", lambda r: requetes.append(r.url))
            # Ressources du site qui échouent (réseau ou statut HTTP) : expliquent une erreur JavaScript éventuelle
            c.on("requestfailed", lambda r: echecs.append(f"{r.url.rsplit('/', 1)[-1]} ({r.failure})") if r.url.startswith(base) else None)
            c.on("response", lambda r: echecs.append(f"{r.url.rsplit('/', 1)[-1]} (HTTP {r.status})") if r.url.startswith(base) and r.status >= 400 else None)
            pg = c.new_page()
            pg.on("pageerror", lambda e: erreurs.append(str(e)[:80]))
            pg.goto(base + page, wait_until="load")
            pg.wait_for_timeout(2500)
            if not pg.locator("#cc-main .cm").is_visible():
                problemes.append(f"bandeau absent : {page}")
            else:
                acc = pg.get_by_role("button", name="Tout accepter").first.bounding_box()
                ref = pg.get_by_role("button", name="Tout refuser").first.bounding_box()
                if not (acc and ref and abs(acc["width"] - ref["width"]) < 1 and abs(acc["height"] - ref["height"]) < 1):
                    problemes.append(f"boutons du bandeau inégaux : {page}")
            google = [u for u in requetes if any(d in u for d in GOOGLE)]
            if google:
                problemes.append(f"requête Google avant consentement : {page} ({google[0][:60]})")
            if erreurs:
                cause = f" ; ressources non chargées : {', '.join(echecs)}" if echecs else ""
                problemes.append(f"erreur JavaScript : {page} ({erreurs[0]}){cause}")
            elif echecs:
                problemes.append(f"ressources non chargées : {page} ({', '.join(echecs)})")
            c.close()

        # 3. Refus, acceptation, retrait
        c = contexte()
        requetes = []
        c.on("request", lambda r: requetes.append(r.url))
        pg = c.new_page()
        pg.goto(base + "/", wait_until="load")
        pg.wait_for_timeout(2000)
        pg.get_by_role("button", name="Tout refuser").first.click()
        pg.wait_for_timeout(800)
        pg.goto(base + "/blog/", wait_until="load")
        pg.wait_for_timeout(2000)
        if any(any(d in u for d in GOOGLE) for u in requetes):
            problemes.append("requête Google après refus")
        c.close()

        c = contexte()
        requetes = []
        c.on("request", lambda r: requetes.append(r.url))
        pg = c.new_page()
        pg.goto(base + "/", wait_until="load")
        pg.wait_for_timeout(2000)
        pg.get_by_role("button", name="Tout accepter").first.click()
        pg.wait_for_timeout(3000)
        if not any("googletagmanager.com/gtm.js" in u for u in requetes):
            problemes.append("GTM non chargé après acceptation")
        if "granted" not in pg.evaluate("JSON.stringify(dataLayer.filter(e => e && e[0]==='consent' && e[1]==='update'))"):
            problemes.append("Consent Mode non mis à jour après acceptation")
        pg.get_by_role("button", name="Gérer mes cookies").click()
        pg.wait_for_timeout(800)
        pg.locator("#cc-main .pm").get_by_role("button", name="Tout refuser").click()
        pg.wait_for_timeout(2500)
        requetes.clear()
        pg.goto(base + "/", wait_until="load")
        pg.wait_for_timeout(2000)
        if any("googletagmanager.com" in u for u in requetes):
            problemes.append("GTM chargé après retrait du consentement")
        c.close()

        # 4. Page de vente
        for q, prix_attendu, lien_attendu, bandeau_attendu in (
                ("", "99 €", "https://mapleleafwelding.gumroad.com/l/mtmqyo", False),
                ("?src=yt-module33", "69 €", "https://mapleleafwelding.gumroad.com/l/mtmqyo/AERO", True)):
            c = contexte()
            pg = c.new_page()
            pg.goto(base + "/soudeur-a-coup-sur/" + q, wait_until="load")
            pg.wait_for_timeout(2500)
            prix = set(pg.locator(".cvio-price__amount").all_inner_texts())
            liens = {h.split("?")[0] for h in pg.eval_on_selector_all("[data-gumroad-overlay-checkout]", "els => els.map(e => e.href)")}
            bandeau = pg.locator("#section-accroche").is_visible()
            if prix != {prix_attendu} or liens != {lien_attendu} or bandeau != bandeau_attendu:
                problemes.append(f"page de vente {q or '(défaut)'} : prix {prix}, liens {liens}, bandeau {bandeau}")
            c.close()

        # 5. Vidéo d'un article
        if a.article:
            for largeur, hauteur in ((1366, 850), (390, 844)):
                c = contexte(viewport={"width": largeur, "height": hauteur})
                pg = c.new_page()
                pg.goto(base + a.article, wait_until="load")
                pg.wait_for_timeout(2500)
                if pg.locator("#cc-main .cm").is_visible():
                    pg.get_by_role("button", name="Tout refuser").first.click()
                    pg.wait_for_timeout(500)
                cadre = pg.locator(".mls-video__frame iframe").first  # lecteur principal (en haut)
                if pg.locator(".mls-video__frame iframe").count() == 0:
                    problemes.append(f"article {a.article} : lecteur vidéo absent")
                else:
                    bx = cadre.bounding_box()
                    visible = max(0, min(bx["y"] + bx["height"], hauteur) - bx["y"]) / bx["height"] * 100
                    print(f"Vidéo {largeur}x{hauteur} : haut du lecteur à {bx['y']:.0f} px, visible sans défiler à {visible:.0f} %")
                    if bx["y"] >= hauteur:
                        problemes.append(f"article {a.article} ({largeur}x{hauteur}) : lecteur hors du premier écran")
                c.close()
        # 6. Outil Sceau rouge (build local : les brouillons sont inclus)
        #    série d'entraînement complète, reprise après rechargement, progression enregistrée,
        #    filtre « Mes erreurs », puis fonctionnement sans stockage du navigateur
        quiz = "/sceau-rouge/entrainement/"
        if quiz in pages:
            def ouvrir_quiz(c, erreurs):
                pg = c.new_page()
                pg.on("pageerror", lambda e: erreurs.append(str(e)[:80]))
                pg.on("dialog", lambda d: d.accept())
                pg.goto(base + quiz, wait_until="load")
                pg.wait_for_timeout(2500)
                if pg.locator("#cc-main .cm").is_visible():
                    pg.get_by_role("button", name="Tout refuser").first.click()
                    pg.wait_for_timeout(500)
                return pg

            def repondre(pg, juste):
                """Choisit la bonne réponse (juste=True) ou une mauvaise, d'après les données de la page."""
                rep = pg.evaluate("""() => {
                    const d = JSON.parse(document.getElementById('sr-donnees').textContent);
                    const id = document.getElementById('sr-enonce').dataset.id;
                    return d.questions.find(q => q.id === id).reponse; }""")
                origs = [int(x) for x in pg.eval_on_selector_all(".sr-choix__item", "els => els.map(e => e.dataset.orig)")]
                i = origs.index(rep) if juste else next(k for k, o in enumerate(origs) if o != rep)
                pg.locator(".sr-choix__item").nth(i).click()

            for largeur, hauteur in ((1366, 850), (390, 844)):
                nom = f"quiz ({largeur}x{hauteur})"
                c = contexte(viewport={"width": largeur, "height": hauteur})
                erreurs = []
                pg = ouvrir_quiz(c, erreurs)
                if pg.locator("#sr-commencer").is_disabled():
                    print(f"Quiz {largeur}x{hauteur} : aucune question disponible, test sauté")
                    c.close()
                    continue
                pg.click("#sr-commencer")
                pg.wait_for_timeout(300)
                total = int(pg.locator("#sr-compteur").inner_text().split()[-1])
                # Question 1 fausse, puis rechargement : la série doit pouvoir reprendre à la question 2
                repondre(pg, juste=False)
                pg.click("#sr-valider")
                pg.click("#sr-suivant")
                pg.wait_for_timeout(200)
                pg.reload(wait_until="load")
                pg.wait_for_timeout(1500)
                if not pg.locator("#sr-reprise").is_visible() or f"question 2 sur {total}" not in pg.locator("#sr-reprise-texte").inner_text():
                    problemes.append(f"{nom} : reprise de la série non proposée après rechargement")
                else:
                    pg.click("#sr-reprendre")
                    pg.wait_for_timeout(300)
                    if not pg.locator("#sr-compteur").inner_text().lower().startswith(f"question 2 sur {total}"):
                        problemes.append(f"{nom} : la série ne reprend pas à la question 2")
                # Fin de la série, réponses justes
                for _ in range(total - 1):
                    repondre(pg, juste=True)
                    pg.click("#sr-valider")
                    if not pg.locator("#sr-correction").is_visible() or pg.locator(".est-correct").count() != 1:
                        problemes.append(f"{nom} : correction absente après validation")
                        break
                    pg.click("#sr-suivant")
                    pg.wait_for_timeout(150)
                if pg.url != base + quiz:
                    problemes.append(f"{nom} : navigation inattendue vers {pg.url}")
                elif not pg.locator("#sr-resultats").is_visible():
                    problemes.append(f"{nom} : résultats non affichés")
                else:
                    score = pg.locator("#sr-score").inner_text()
                    # Progression enregistrée et filtre « Mes erreurs » : une seule erreur à revoir
                    pg.click("#sr-nouvelle")
                    pg.wait_for_timeout(300)
                    progres = pg.locator("#sr-progres-blocs").inner_text()
                    pg.locator("label.sr-puce", has_text="Mes erreurs").click()
                    pg.wait_for_timeout(200)
                    pg.click("#sr-commencer")
                    pg.wait_for_timeout(300)
                    compteur = pg.locator("#sr-compteur").inner_text().lower()
                    # Questions vues (somme des \u00ab vues / disponibles \u00bb par bloc) = taille de la s\u00e9rie jou\u00e9e
                    vues = sum(int(n) for n in re.findall(r"(\d+) / \d+", progres.replace("\u00a0", " ")))
                    if vues != total:
                        problemes.append(f"{nom} : progression non enregistrée ({progres!r})")
                    elif compteur != "question 1 sur 1":
                        problemes.append(f"{nom} : filtre « Mes erreurs » incorrect ({compteur})")
                    else:
                        print(f"Quiz {largeur}x{hauteur} : série de {total} questions ({score}), reprise, progression et filtre « Mes erreurs » conformes")
                if erreurs:
                    problemes.append(f"{nom} : erreur JavaScript ({erreurs[0]})")
                c.close()

            # Termes de chantier : énoncés annotés en entraînement, choix en tout ou rien,
            # interrupteur mémorisé par mode, aucune annotation par défaut en examen blanc
            c = contexte()
            erreurs = []
            pg = ouvrir_quiz(c, erreurs)
            a_lexique = pg.evaluate("JSON.parse(document.getElementById('sr-donnees').textContent).lexique.length") > 0
            if a_lexique and not pg.locator("#sr-commencer").is_disabled():
                pg.locator("label.sr-puce:has(input[name=sr-nombre][value='50'])").click()
                pg.click("#sr-commencer")
                pg.wait_for_timeout(300)
                total = int(pg.locator("#sr-compteur").inner_text().split()[-1])
                # Réglage TERMES_PRESENTATION de js/quiz.js : « tout-ou-rien » ou « ligne »
                presentation = pg.get_attribute("#sr-app", "data-termes-presentation")
                enonces_annotes, inegaux, lignes, annotes_ligne = 0, [], 0, 0
                for _ in range(total):
                    if pg.locator("#sr-enonce .sr-terme").count():
                        enonces_annotes += 1
                    n = pg.eval_on_selector_all(".sr-choix__item", "els => els.filter(e => e.querySelector('.sr-terme')).length")
                    if n not in (0, 4):
                        inegaux.append(pg.locator("#sr-enonce").inner_text()[:40])
                    if pg.locator("#sr-termes-ligne").is_visible():
                        lignes += 1
                    annotes_ligne += n
                    repondre(pg, juste=True)
                    pg.click("#sr-valider")
                    pg.click("#sr-suivant")
                    pg.wait_for_timeout(100)
                if presentation == "ligne":
                    if not lignes:
                        problemes.append("termes de chantier (ligne) : aucune ligne « Termes de chantier » affichée")
                    if enonces_annotes or annotes_ligne:
                        problemes.append("termes de chantier (ligne) : parenthèses dans un énoncé ou un choix")
                    resume = f"{lignes} lignes « Termes de chantier » sur {total} questions"
                else:
                    if lignes:
                        problemes.append("termes de chantier (tout-ou-rien) : ligne de termes affichée")
                    if not enonces_annotes:
                        problemes.append("termes de chantier : aucun énoncé annoté en entraînement")
                    resume = f"{enonces_annotes} énoncés annotés sur {total}, choix en tout ou rien"
                if inegaux:
                    problemes.append(f"termes de chantier : choix annotés de façon inégale ({inegaux[0]}...)")
                # Interrupteur désactivé en entraînement, mémorisé après rechargement
                pg.click("#sr-nouvelle")
                pg.click("#sr-commencer")
                pg.wait_for_timeout(300)
                pg.locator("label.sr-interrupteur").click()
                pg.wait_for_timeout(200)
                pg.reload(wait_until="load")
                pg.wait_for_timeout(1500)
                pg.click("#sr-reprendre")
                pg.wait_for_timeout(300)
                if pg.locator("#sr-termes").is_checked() or pg.locator("#sr-enonce .sr-terme").count() or pg.locator("#sr-termes-ligne").is_visible():
                    problemes.append("termes de chantier : interrupteur non mémorisé en entraînement")
                # Examen blanc : désactivé par défaut
                pg.click("#sr-abandonner")
                pg.locator("label.sr-carte", has_text="Examen blanc").click()
                pg.click("#sr-commencer")
                pg.wait_for_timeout(300)
                if pg.locator("#sr-termes").is_checked() or pg.locator(".sr-terme").count() or pg.locator("#sr-termes-ligne").is_visible():
                    problemes.append("termes de chantier : annotation active par défaut en examen blanc")
                else:
                    print(f"Termes de chantier ({presentation}) : {resume}, "
                          "interrupteur mémorisé, désactivé par défaut en examen blanc")
            if erreurs:
                problemes.append(f"termes de chantier : erreur JavaScript ({erreurs[0]})")
            c.close()

            # Stockage du navigateur indisponible : l'outil doit fonctionner et le signaler
            c = contexte()
            c.add_init_script("Storage.prototype.setItem = function () { throw new Error('bloqué'); };"
                              "Storage.prototype.getItem = function () { throw new Error('bloqué'); };")
            erreurs = []
            pg = ouvrir_quiz(c, erreurs)
            if not pg.locator("#sr-commencer").is_disabled():
                pg.click("#sr-commencer")
                pg.wait_for_timeout(300)
                repondre(pg, juste=True)
                pg.click("#sr-valider")
                if not pg.locator("#sr-correction").is_visible():
                    problemes.append("quiz sans stockage : la série ne fonctionne pas")
                pg.click("#sr-abandonner")
                pg.wait_for_timeout(300)
                if "ne permet pas d'enregistrer" not in pg.locator("#sr-progres-note").inner_text():
                    problemes.append("quiz sans stockage : avertissement absent")
                else:
                    print("Quiz sans stockage : fonctionne, avertissement affiché")
            if erreurs:
                problemes.append(f"quiz sans stockage : erreur JavaScript ({erreurs[0]})")
            c.close()
        navigateur.close()
    serveur.shutdown()

    for l in provisoires:
        print("Lien provisoire :", l)
    if problemes:
        print("À CORRIGER :")
        for pb in problemes:
            print("  -", pb)
        sys.exit(1)
    print("OK : bandeau, consentement, liens et page de vente conformes.")


if __name__ == "__main__":
    main()
