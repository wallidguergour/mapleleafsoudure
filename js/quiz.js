/* ================================================
   quiz.js : outil d'entraînement Sceau rouge (/sceau-rouge/entrainement/)
   JavaScript sans dépendance. Données : <script id="sr-donnees"> (_includes/quiz-donnees.html).
   Modes : entraînement (correction après chaque question) et examen blanc
   (pondération officielle de meta.json, correction à la fin).
   Mesure d'audience : événements poussés dans dataLayer (transmis seulement
   si les statistiques sont acceptées, Tag Manager ne se chargeant qu'après).
   Progression : localStorage, une seule clé (mls-sceau-rouge-v1), lectures et
   écritures dans des try/catch ; sans stockage, l'outil fonctionne sans mémoire.
================================================ */
(function () {
  "use strict";

  var source = document.getElementById("sr-donnees");
  var app = document.getElementById("sr-app");
  if (!source || !app) return;

  var D;
  try {
    D = JSON.parse(source.textContent);
  } catch (e) {
    app.innerHTML = '<p class="sr-note sr-note--alerte">Les questions n\'ont pas pu être chargées. Recharge la page.</p>';
    return;
  }

  var META = D.meta;
  var LETTRES = ["A", "B", "C", "D"];
  var NOTE = META.examen.note_passage;

  // ---- Index : sous-tâche -> tâche et bloc ; id -> question
  var SOUS_TACHES = {}, TACHES = {}, BLOCS = {};
  META.blocs.forEach(function (b) {
    BLOCS[b.code] = b;
    b.taches.forEach(function (t) {
      TACHES[t.code] = { bloc: b.code, intitule: t.intitule, questions: t.questions };
      t.sous_taches.forEach(function (st) {
        SOUS_TACHES[st.code] = { tache: t.code, bloc: b.code, intitule: st.intitule };
      });
    });
  });
  var QUESTIONS = {};
  var LISTE = D.questions.filter(function (q) {
    return SOUS_TACHES[q.tache] && Array.isArray(q.choix) && q.choix.length === 4;
  });
  LISTE.forEach(function (q) { QUESTIONS[q.id] = q; });

  // ---- RÉGLAGE : présentation des termes de chantier pour l'énoncé et les choix
  //   "tout-ou-rien" : terme entre parenthèses dans l'énoncé ; dans les choix, seulement si les quatre
  //                    contiennent un terme du lexique (sinon aucun choix n'est annoté).
  //   "ligne"        : énoncé et choix sans parenthèses ; une ligne « Termes de chantier : X = Y, Z = W »
  //                    sous l'énoncé regroupe, par ordre alphabétique, les termes trouvés dans l'énoncé et
  //                    les quatre choix, sans les rattacher à un choix.
  //   Dans les deux cas, les explications (affichées après la réponse) gardent les parenthèses.
  var TERMES_PRESENTATION = "tout-ou-rien";

  // ---- Lexique : termes de chantier ajoutés entre parenthèses à l'affichage
  // Les questions restent en français officiel. Chaque entrée liste ses formes (« caniveau », « caniveaux ») ;
  // le moteur gère la majuscule initiale et l'élision (« l'écartement »). Première occurrence par champ seulement.
  // L'annotation dépend uniquement du texte, jamais de la bonne réponse : aucun indice.
  var LEXIQUE = (D.lexique || []).filter(function (e) {
    return e && e.id && e.officiel && e.chantier && Array.isArray(e.formes) && e.formes.length;
  });
  var PAR_FORME = {}, FORMES = [];
  LEXIQUE.forEach(function (e) {
    e.formes.forEach(function (f) {
      var maj = f.charAt(0).toUpperCase() + f.slice(1);
      [f, maj].forEach(function (v) {
        if (!PAR_FORME[v]) { PAR_FORME[v] = e; FORMES.push(v); }
      });
    });
  });
  FORMES.sort(function (a, b) { return b.length - a.length; });  // la forme la plus longue l'emporte
  var RE_TERMES = null;
  try {
    if (FORMES.length) {
      RE_TERMES = new RegExp("(^|[^\\p{L}\\p{N}])(" + FORMES.map(function (f) {
        return f.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/'/g, "['’]");
      }).join("|") + ")(?![\\p{L}\\p{N}])", "gu");
    }
  } catch (e) {
    RE_TERMES = null;  // navigateur sans \p{L} : on affiche simplement le texte officiel
  }

  // ---- Éléments
  function $(id) { return document.getElementById(id); }
  var vues = { accueil: $("sr-accueil"), serie: $("sr-serie"), resultats: $("sr-resultats") };
  var el = {
    dispo: $("sr-dispo"), note: $("sr-note"), commencer: $("sr-commencer"),
    compteur: $("sr-compteur"), contexte: $("sr-contexte"), progression: $("sr-progression"),
    barre: $("sr-progression-barre"), badges: $("sr-badges"), enonce: $("sr-enonce"),
    choix: $("sr-choix"), liste: $("sr-choix-liste"), correction: $("sr-correction"),
    noteSerie: $("sr-note-serie"), precedent: $("sr-precedent"), valider: $("sr-valider"),
    suivant: $("sr-suivant"), suivantTexte: $("sr-suivant-texte"), terminer: $("sr-terminer"),
    signaler: $("sr-signaler"), abandonner: $("sr-abandonner"),
    titreResultats: $("sr-resultats-titre"), score: $("sr-score"), verdict: $("sr-verdict"),
    noteResultats: $("sr-note-resultats"), parBloc: $("sr-par-bloc"), ratees: $("sr-ratees"),
    refaire: $("sr-refaire"), nouvelle: $("sr-nouvelle"),
    reprise: $("sr-reprise"), repriseTexte: $("sr-reprise-texte"), reprendre: $("sr-reprendre"),
    oublier: $("sr-oublier"), progres: $("sr-progres"), progresNote: $("sr-progres-note"),
    progresBlocs: $("sr-progres-blocs"), raz: $("sr-raz"),
    termesBloc: $("sr-termes-bloc"), termes: $("sr-termes"), termesLigne: $("sr-termes-ligne")
  };
  app.setAttribute("data-termes-presentation", TERMES_PRESENTATION);

  // ---- Outils
  function melanger(t) {
    var a = t.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var x = a[i]; a[i] = a[j]; a[j] = x;
    }
    return a;
  }

  function texte(s) {
    var d = document.createElement("div");
    d.textContent = s == null ? "" : String(s);
    return d.innerHTML;
  }

  function valeur(nom) {
    var c = app.querySelector('input[name="' + nom + '"]:checked');
    return c ? c.value : null;
  }

  function suivre(evenement, donnees) {
    try {
      window.dataLayer = window.dataLayer || [];
      var o = { event: evenement };
      for (var k in donnees) o[k] = donnees[k];
      window.dataLayer.push(o);
    } catch (e) { /* mesure facultative */ }
  }

  function pluriel(n, mot) { return n + " " + mot + (n > 1 ? "s" : ""); }

  // Répartition entière au prorata (plus forts restes), comme _outils/verifier-sceau-rouge.py
  function prorata(poids, total) {
    var somme = 0, k, parts = {}, restes = [];
    for (k in poids) somme += poids[k];
    if (!somme) return parts;
    for (k in poids) {
      var brut = poids[k] * total / somme;
      parts[k] = Math.floor(brut);
      restes.push({ k: k, r: brut - parts[k], p: poids[k] });
    }
    var reste = total;
    for (k in parts) reste -= parts[k];
    restes.sort(function (a, b) { return b.r - a.r || b.p - a.p; });
    for (var i = 0; i < reste; i++) parts[restes[i].k] += 1;
    return parts;
  }

  function afficher(nom) {
    for (var v in vues) vues[v].hidden = v !== nom;
    window.scrollTo(0, app.getBoundingClientRect().top + window.pageYOffset - 100);
  }

  // ---- État de la série en cours
  var serie = null;

  // ================================================ Sauvegarde (localStorage)
  // Format : { format: 1, questions: { <id>: { vues, bonnes, dernier: 1|0 } }, serie: <série en cours> | null }
  var CLE = "mls-sceau-rouge-v1";
  var FORMAT = 1;
  var stockageOk = true;

  function etatVide() { return { format: FORMAT, questions: {}, serie: null }; }

  // Point d'entrée des futures migrations de format (format 2, 3...)
  function migrer(d) {
    if (d && d.format === FORMAT && d.questions && typeof d.questions === "object") return d;
    return etatVide();
  }

  function lire() {
    try {
      var brut = window.localStorage.getItem(CLE);
      return brut ? migrer(JSON.parse(brut)) : etatVide();
    } catch (e) {
      stockageOk = false;
      return etatVide();
    }
  }

  function ecrire() {
    try {
      window.localStorage.setItem(CLE, JSON.stringify(ETAT));
      stockageOk = true;
    } catch (e) {
      stockageOk = false;
    }
  }

  var ETAT = lire();
  try {
    window.localStorage.setItem(CLE + "-test", "1");
    window.localStorage.removeItem(CLE + "-test");
  } catch (e) {
    stockageOk = false;
  }

  function stats(id) { return ETAT.questions[id] || null; }

  function noter(id, bon) {
    var s = ETAT.questions[id] || { vues: 0, bonnes: 0, dernier: null };
    s.vues += 1;
    if (bon) s.bonnes += 1;
    s.dernier = bon ? 1 : 0;
    ETAT.questions[id] = s;
  }

  function sauverSerie() {
    ETAT.serie = serie ? { mode: serie.mode, items: serie.items, pos: serie.pos, details: serie.details } : null;
    ecrire();
  }

  // Une série sauvegardée n'est reprise que si toutes ses questions existent encore
  function serieValide(s) {
    if (!s || (s.mode !== "entrainement" && s.mode !== "examen") || !Array.isArray(s.items) || !s.items.length) return false;
    if (typeof s.pos !== "number" || s.pos < 0 || s.pos >= s.items.length) return false;
    return s.items.every(function (it) {
      return it && QUESTIONS[it.id] && Array.isArray(it.ordre) && it.ordre.length === 4 &&
        it.ordre.slice().sort().join() === "0,1,2,3" && (it.choix === null || [0, 1, 2, 3].indexOf(it.choix) >= 0);
    });
  }
  if (ETAT.serie && !serieValide(ETAT.serie)) {
    ETAT.serie = null;
    ecrire();
  }

  // ---- Interrupteur « Termes de chantier », mémorisé par mode
  // (activé par défaut en entraînement, désactivé en examen blanc, comme le jour de l'examen)
  var TERMES_DEFAUT = { entrainement: true, examen: false };

  function termesActifs() {
    if (!RE_TERMES || !serie) return false;
    var p = ETAT.preferences && ETAT.preferences.termes;
    if (p && typeof p[serie.mode] === "boolean") return p[serie.mode];
    return TERMES_DEFAUT[serie.mode];
  }

  function changerTermes(actif) {
    if (!serie) return;
    ETAT.preferences = ETAT.preferences || {};
    ETAT.preferences.termes = ETAT.preferences.termes || {};
    ETAT.preferences.termes[serie.mode] = actif;
    ecrire();
  }

  // Texte échappé, avec le terme de chantier après la première occurrence de chaque terme reconnu.
  // liens = true (explications) : le terme renvoie à son ancre dans /lexique-soudure/, si la page existe.
  function annoter(s, liens) {
    s = s == null ? "" : String(s);
    if (!termesActifs()) return texte(s);
    var vus = {}, html = "", dernier = 0, m;
    RE_TERMES.lastIndex = 0;
    while ((m = RE_TERMES.exec(s)) !== null) {
      var debut = m.index + m[1].length, forme = m[2];
      var e = PAR_FORME[forme] || PAR_FORME[forme.replace(/’/g, "'")];
      if (!e || vus[e.id]) continue;
      vus[e.id] = true;
      var terme = texte(forme) + ' <span class="sr-terme__chantier">(' + texte(e.chantier) + ")</span>";
      html += texte(s.slice(dernier, debut)) + (liens && D.lexique_page
        ? '<a class="sr-terme sr-terme--lien" href="/lexique-soudure/#' + encodeURIComponent(e.id) + '">' + terme + "</a>"
        : '<span class="sr-terme">' + terme + "</span>");
      dernier = debut + forme.length;
    }
    return html + texte(s.slice(dernier));
  }

  function contientTerme(s) {
    if (!RE_TERMES) return false;
    RE_TERMES.lastIndex = 0;
    var ok = RE_TERMES.test(String(s == null ? "" : s));
    RE_TERMES.lastIndex = 0;
    return ok;
  }

  // Choix : tout ou rien par question. Ils ne sont annotés que si les quatre contiennent un terme du lexique ;
  // sinon, des parenthèses sur certains choix seulement pourraient désigner la bonne réponse.
  function choixAnnotables(q) {
    return TERMES_PRESENTATION === "tout-ou-rien" && termesActifs() && q.choix.every(contientTerme);
  }

  function texteEnonce(q) {
    return TERMES_PRESENTATION === "ligne" ? texte(q.enonce) : annoter(q.enonce, false);
  }

  // Termes reconnus dans plusieurs textes, sans doublon, triés par ordre alphabétique (aucun lien avec un choix)
  function termesTrouves(textes) {
    var vus = {}, liste = [];
    textes.forEach(function (s) {
      var m;
      RE_TERMES.lastIndex = 0;
      while ((m = RE_TERMES.exec(String(s == null ? "" : s))) !== null) {
        var e = PAR_FORME[m[2]] || PAR_FORME[m[2].replace(/’/g, "'")];
        if (e && !vus[e.id]) { vus[e.id] = true; liste.push(e); }
      }
    });
    RE_TERMES.lastIndex = 0;
    return liste.sort(function (a, b) { return a.officiel.localeCompare(b.officiel, "fr"); });
  }

  function majLigneTermes(q) {
    var liste = (TERMES_PRESENTATION === "ligne" && termesActifs()) ? termesTrouves([q.enonce].concat(q.choix)) : [];
    el.termesLigne.hidden = !liste.length;
    el.termesLigne.innerHTML = liste.length ? "<strong>Termes de chantier :</strong> " + liste.map(function (e) {
      return texte(e.officiel) + ' = <span class="sr-terme__chantier">' + texte(e.chantier) + "</span>";
    }).join(", ") : "";
  }

  function texteChoix(q, i) {
    return choixAnnotables(q) ? annoter(q.choix[i], false) : texte(q.choix[i]);
  }

  // ================================================ Accueil
  function majAccueil() {
    var mode = valeur("sr-mode");
    app.querySelectorAll(".sr-options").forEach(function (o) {
      o.hidden = o.getAttribute("data-mode") !== mode;
    });
    app.querySelectorAll(".sr-carte").forEach(function (c) {
      c.classList.toggle("est-choisi", c.querySelector("input").checked);
    });
    el.note.textContent = "";
    el.note.classList.remove("sr-note--alerte");

    var n = LISTE.length;
    var brouillons = LISTE.filter(function (q) { return q.statut === "brouillon"; }).length;
    el.dispo.textContent = n
      ? pluriel(n, "question") + " disponible" + (n > 1 ? "s" : "") +
        (D.brouillons && brouillons ? " (dont " + brouillons + " en brouillon, visibles seulement en local)." : ".")
      : "Les premières questions sont en cours de relecture. Reviens bientôt.";
    el.commencer.disabled = n === 0;
    majReprise();
    majProgres();

    if (mode === "entrainement") {
      var type = valeur("sr-type");
      var pool = filtrer(valeur("sr-bloc"), type);
      var voulu = parseInt(valeur("sr-nombre"), 10);
      if (!pool.length) {
        alerte(type === "erreurs" ? "Aucune erreur à revoir pour ce choix." :
          type === "jamais" ? "Tu as déjà vu toutes les questions de ce choix." :
          "Aucune question disponible pour ce bloc pour l'instant.");
        el.commencer.disabled = true;
      } else if (pool.length < voulu) {
        alerte("Seulement " + pluriel(pool.length, "question") + " pour ce choix : la série en comptera " + pool.length + ".");
      }
    } else {
      var plan = planExamen(valeur("sr-format"));
      if (plan.ids.length < plan.voulu) {
        alerte("Examen incomplet : " + pluriel(plan.ids.length, "question") + " disponible" +
          (plan.ids.length > 1 ? "s" : "") + " sur " + plan.voulu + " prévues par la pondération officielle.");
      }
      if (!plan.ids.length) el.commencer.disabled = true;
    }
  }

  function majReprise() {
    var s = ETAT.serie;
    el.reprise.hidden = !s;
    if (s) {
      el.repriseTexte.textContent = (s.mode === "examen" ? "examen blanc" : "entraînement") +
        ", question " + (s.pos + 1) + " sur " + s.items.length;
    }
  }

  function majProgres() {
    el.progres.hidden = LISTE.length === 0;
    var lignes = "";
    META.blocs.forEach(function (b) {
      var qs = LISTE.filter(function (q) { return SOUS_TACHES[q.tache].bloc === b.code; });
      if (!qs.length) return;
      var vuesN = 0, ok = 0, ko = 0;
      qs.forEach(function (q) {
        var s = stats(q.id);
        if (!s) return;
        vuesN += 1;
        if (s.dernier === 1) ok += 1; else if (s.dernier === 0) ko += 1;
      });
      lignes += '<tr><th scope="row">Bloc ' + b.code + " : " + texte(b.intitule) + "</th><td>" + vuesN + " / " + qs.length +
        "</td><td>" + ok + "</td><td>" + ko + "</td></tr>";
    });
    el.progresBlocs.innerHTML = lignes;
    el.progresNote.textContent = stockageOk ? "" :
      "Ton navigateur ne permet pas d'enregistrer ta progression (navigation privée ou stockage bloqué). L'outil fonctionne, mais rien ne sera gardé.";
    el.raz.hidden = !stockageOk;
  }

  function alerte(msg) {
    el.note.textContent = msg;
    el.note.classList.add("sr-note--alerte");
  }

  // type : toutes, erreurs (dernière réponse fausse), jamais (jamais vues)
  function filtrer(bloc, type) {
    return LISTE.filter(function (q) {
      if (bloc !== "tous" && SOUS_TACHES[q.tache].bloc !== bloc) return false;
      var s = stats(q.id);
      if (type === "erreurs") return !!s && s.dernier === 0;
      if (type === "jamais") return !s;
      return true;
    });
  }

  // Examen blanc : quotas par tâche (complet = pondération ; court = prorata des blocs, puis des tâches)
  function planExamen(format) {
    var quotas = {}, voulu;
    if (format === "court") {
      voulu = META.examen.questions_version_courte;
      var parBloc = {};
      META.blocs.forEach(function (b) { parBloc[b.code] = b.questions; });
      var quotaBlocs = prorata(parBloc, voulu);
      META.blocs.forEach(function (b) {
        var poids = {};
        b.taches.forEach(function (t) { if (t.questions > 0) poids[t.code] = t.questions; });
        var q = prorata(poids, quotaBlocs[b.code]);
        for (var k in q) quotas[k] = q[k];
      });
    } else {
      voulu = META.examen.questions;
      for (var t in TACHES) quotas[t] = TACHES[t].questions;
    }
    var ids = [];
    for (var tc in quotas) {
      var dispo = melanger(LISTE.filter(function (q) { return SOUS_TACHES[q.tache].tache === tc; }));
      dispo.slice(0, quotas[tc]).forEach(function (q) { ids.push(q.id); });
    }
    return { ids: melanger(ids), voulu: voulu };
  }

  function nouvelleSerie(mode, ids, details) {
    serie = {
      mode: mode,
      items: ids.map(function (id) {
        // melanger_choix: false (choix chiffrés) : ordre du fichier, croissant comme à l'examen
        var ordre = QUESTIONS[id].melanger_choix === false ? [0, 1, 2, 3] : melanger([0, 1, 2, 3]);
        return { id: id, ordre: ordre, choix: null, valide: false };
      }),
      pos: 0,
      details: details
    };
    suivre("quiz_start", { quiz_mode: mode, quiz_bloc: details.bloc, quiz_nombre: ids.length });
    sauverSerie();
    afficher("serie");
    afficherQuestion(true);
  }

  function commencer() {
    var mode = valeur("sr-mode");
    if (mode === "entrainement") {
      var bloc = valeur("sr-bloc");
      var type = valeur("sr-type");
      var pool = melanger(filtrer(bloc, type));
      var nombre = Math.min(parseInt(valeur("sr-nombre"), 10), pool.length);
      if (!nombre) return;
      nouvelleSerie("entrainement", pool.slice(0, nombre).map(function (q) { return q.id; }), { bloc: bloc, type: type });
    } else {
      var format = valeur("sr-format");
      var plan = planExamen(format);
      if (!plan.ids.length) return;
      nouvelleSerie("examen", plan.ids, { bloc: "tous", format: format, voulu: plan.voulu });
    }
  }

  // ================================================ Série
  function itemCourant() { return serie.items[serie.pos]; }

  function afficherQuestion(focus) {
    var it = itemCourant();
    var q = QUESTIONS[it.id];
    var st = SOUS_TACHES[q.tache];
    var total = serie.items.length;

    el.compteur.textContent = "Question " + (serie.pos + 1) + " sur " + total;
    el.contexte.textContent = "Bloc " + st.bloc + ", tâche " + st.tache.split("-")[1] + " : " +
      TACHES[st.tache].intitule + " (" + q.tache + ")";
    el.progression.setAttribute("aria-valuemax", total);
    el.progression.setAttribute("aria-valuenow", serie.pos + 1);
    el.progression.setAttribute("aria-valuetext", "Question " + (serie.pos + 1) + " sur " + total);
    el.barre.style.width = ((serie.pos + 1) / total * 100) + "%";

    var badges = '<span class="cvio-badge cvio-badge--pending">Niveau : ' + texte(q.difficulte) + "</span>";
    if (q.statut === "brouillon") badges += '<span class="cvio-badge">Brouillon</span>';
    el.badges.innerHTML = badges;
    el.termesBloc.hidden = !RE_TERMES;
    el.termes.checked = termesActifs();
    el.enonce.innerHTML = texteEnonce(q);
    majLigneTermes(q);
    el.enonce.setAttribute("data-id", q.id);

    var html = "";
    it.ordre.forEach(function (orig, i) {
      var id = "sr-rep-" + i;
      html += '<label class="sr-choix__item" for="' + id + '" data-orig="' + orig + '">' +
        '<input type="radio" name="sr-reponse" id="' + id + '" value="' + orig + '"' +
        (it.choix === orig ? " checked" : "") + ">" +
        '<span class="sr-choix__lettre" aria-hidden="true">' + LETTRES[i] + "</span>" +
        '<span class="sr-choix__texte"><span class="sr-visuel-masque">' + LETTRES[i] + " : </span>" + texteChoix(q, orig) + "</span>" +
        '<span class="sr-choix__etat"></span></label>';
    });
    el.liste.innerHTML = html;
    el.choix.classList.remove("sr-choix--verrouille");
    el.correction.hidden = true;
    el.correction.innerHTML = "";
    el.noteSerie.textContent = "";
    marquerChoisi();

    var dernier = serie.pos === total - 1;
    if (serie.mode === "entrainement") {
      el.precedent.hidden = true;
      el.terminer.hidden = true;
      if (it.valide) {
        corriger(false);
      } else {
        el.valider.hidden = false;
        el.suivant.hidden = true;
      }
    } else {
      el.valider.hidden = true;
      el.precedent.hidden = serie.pos === 0;
      el.suivant.hidden = dernier;
      el.suivantTexte.textContent = "Question suivante";
      el.terminer.hidden = !dernier;
    }
    if (focus) el.enonce.focus({ preventScroll: true });
  }

  function marquerChoisi() {
    el.liste.querySelectorAll(".sr-choix__item").forEach(function (l) {
      l.classList.toggle("est-choisi", l.querySelector("input").checked);
    });
  }

  function choisir(orig) {
    var it = itemCourant();
    if (serie.mode === "entrainement" && it.valide) return;
    it.choix = orig;
    var input = el.liste.querySelector('input[value="' + orig + '"]');
    if (input) input.checked = true;
    marquerChoisi();
    el.noteSerie.textContent = "";
    sauverSerie();
  }

  function valider() {
    var it = itemCourant();
    if (it.choix === null) {
      el.noteSerie.textContent = "Choisis une réponse avant de valider.";
      return;
    }
    it.valide = true;
    noter(it.id, it.choix === QUESTIONS[it.id].reponse);
    sauverSerie();
    corriger(true);
  }

  // Entraînement : états des choix + explication
  function corriger(focus) {
    var it = itemCourant();
    var q = QUESTIONS[it.id];
    var bon = it.choix === q.reponse;
    var lettreBonne = LETTRES[it.ordre.indexOf(q.reponse)];
    var lettreChoix = LETTRES[it.ordre.indexOf(it.choix)];

    el.choix.classList.add("sr-choix--verrouille");
    el.liste.querySelectorAll(".sr-choix__item").forEach(function (l) {
      var orig = parseInt(l.getAttribute("data-orig"), 10);
      var etat = l.querySelector(".sr-choix__etat");
      l.querySelector("input").disabled = true;
      if (orig === q.reponse) {
        l.classList.add("est-correct");
        etat.innerHTML = '<i class="fas fa-check-circle" aria-hidden="true"></i> Bonne réponse';
      } else if (orig === it.choix) {
        l.classList.add("est-incorrect");
        etat.innerHTML = '<i class="fas fa-times-circle" aria-hidden="true"></i> Ton choix';
      }
    });

    var h = bon
      ? '<p class="sr-verdict-q sr-verdict-q--ok"><i class="fas fa-check-circle" aria-hidden="true"></i> Bonne réponse.</p>'
      : '<p class="sr-verdict-q sr-verdict-q--ko"><i class="fas fa-times-circle" aria-hidden="true"></i> Mauvaise réponse. La bonne réponse est ' + lettreBonne + ".</p>";
    h += "<p><strong>Explication :</strong> " + annoter(q.explication, true) + "</p>";
    if (!bon && q.pourquoi_faux && q.pourquoi_faux[String(it.choix)]) {
      h += "<p><strong>Pourquoi " + lettreChoix + " est faux :</strong> " + annoter(q.pourquoi_faux[String(it.choix)], true) + "</p>";
    }
    if (q.astuce) {
      h += '<p class="sr-astuce"><i class="fas fa-lightbulb" aria-hidden="true"></i> <strong>Astuce :</strong> ' + annoter(q.astuce, true) + "</p>";
    }
    if (q.source) h += '<p class="sr-source">Source : ' + texte(q.source) + "</p>";
    el.correction.innerHTML = h;
    el.correction.className = "sr-correction " + (bon ? "sr-correction--ok" : "sr-correction--ko");
    el.correction.hidden = false;

    var dernier = serie.pos === serie.items.length - 1;
    el.valider.hidden = true;
    el.suivant.hidden = false;
    el.suivantTexte.textContent = dernier ? "Voir mes résultats" : "Question suivante";
    if (focus) el.correction.focus({ preventScroll: false });
  }

  function suivant() {
    if (serie.pos < serie.items.length - 1) {
      serie.pos += 1;
      sauverSerie();
      afficherQuestion(true);
      window.scrollTo(0, app.getBoundingClientRect().top + window.pageYOffset - 100);
    } else {
      terminer();
    }
  }

  function precedent() {
    if (serie.pos > 0) {
      serie.pos -= 1;
      sauverSerie();
      afficherQuestion(true);
    }
  }

  function terminer() {
    if (serie.mode === "examen") {
      var vides = serie.items.filter(function (it) { return it.choix === null; }).length;
      if (vides && !window.confirm("Il reste " + pluriel(vides, "question") + " sans réponse. Terminer l'examen quand même ?")) return;
    }
    afficherResultats();
  }

  function abandonner() {
    if (!window.confirm("Abandonner cette série ? Elle ne pourra plus être reprise.")) return;
    serie = null;
    sauverSerie();
    afficher("accueil");
    majAccueil();
  }

  function signaler(e) {
    e.preventDefault();
    if (!serie) return;
    var id = itemCourant().id;
    suivre("question_report", { quiz_question: id });
    var sujet = "Sceau rouge : erreur dans la question " + id;
    var corps = "Question " + id + "\n\nDécris l'erreur que tu as repérée :\n\n";
    window.location.href = "mailto:" + (D.contact || "") + "?subject=" + encodeURIComponent(sujet) +
      "&body=" + encodeURIComponent(corps);
  }

  // ================================================ Résultats
  function afficherResultats() {
    var total = serie.items.length, bonnes = 0, parBloc = {}, ratees = [];
    serie.items.forEach(function (it) {
      var q = QUESTIONS[it.id];
      var b = SOUS_TACHES[q.tache].bloc;
      parBloc[b] = parBloc[b] || { n: 0, ok: 0 };
      parBloc[b].n += 1;
      if (it.choix === q.reponse) { bonnes += 1; parBloc[b].ok += 1; } else ratees.push(it);
    });
    var pct = Math.round(bonnes / total * 100);

    // Examen blanc : les réponses données sont enregistrées à la fin (en entraînement, à chaque validation)
    if (serie.mode === "examen") {
      serie.items.forEach(function (it) {
        if (it.choix !== null) noter(it.id, it.choix === QUESTIONS[it.id].reponse);
      });
    }
    ETAT.serie = null;
    ecrire();

    el.score.textContent = bonnes + " / " + total + " (" + pct + " %)";
    var reussi = pct >= NOTE;
    el.verdict.className = "sr-score__verdict " + (reussi ? "sr-score__verdict--ok" : "sr-score__verdict--ko");
    el.verdict.innerHTML = reussi
      ? '<i class="fas fa-check-circle" aria-hidden="true"></i> Au-dessus du seuil de réussite de ' + NOTE + " %."
      : '<i class="fas fa-times-circle" aria-hidden="true"></i> Sous le seuil de réussite de ' + NOTE + " % : revois les questions ratées.";
    el.noteResultats.textContent = serie.mode === "examen" && serie.details.voulu > total
      ? "Examen incomplet : score calculé sur " + pluriel(total, "question") + " au lieu de " + serie.details.voulu + "."
      : "";

    var lignes = "";
    META.blocs.forEach(function (b) {
      var r = parBloc[b.code];
      if (!r) return;
      lignes += '<tr><th scope="row">Bloc ' + b.code + " : " + texte(b.intitule) + "</th><td>" + r.ok + " / " + r.n +
        "</td><td>" + Math.round(r.ok / r.n * 100) + " %</td></tr>";
    });
    el.parBloc.innerHTML = lignes;

    var h = "";
    if (ratees.length) {
      h += "<h3>" + (ratees.length > 1 ? "Les " + ratees.length + " questions à revoir" : "La question à revoir") + "</h3>";
      ratees.forEach(function (it) {
        var q = QUESTIONS[it.id];
        var lb = LETTRES[it.ordre.indexOf(q.reponse)];
        h += '<div class="sr-ratee"><p class="sr-ratee__enonce">' + texteEnonce(q) + "</p>";
        if (it.choix === null) {
          h += '<p class="sr-ratee__ko"><i class="fas fa-times-circle" aria-hidden="true"></i> Sans réponse.</p>';
        } else {
          h += '<p class="sr-ratee__ko"><i class="fas fa-times-circle" aria-hidden="true"></i> Ton choix (' +
            LETTRES[it.ordre.indexOf(it.choix)] + ") : " + texteChoix(q, it.choix) + "</p>";
        }
        h += '<p class="sr-ratee__ok"><i class="fas fa-check-circle" aria-hidden="true"></i> Bonne réponse (' + lb + ") : " +
          texteChoix(q, q.reponse) + "</p>";
        h += "<p><strong>Explication :</strong> " + annoter(q.explication, true) + "</p></div>";
      });
    } else {
      h += "<p>Aucune erreur sur cette série. Bravo.</p>";
    }
    el.ratees.innerHTML = h;
    el.refaire.hidden = !ratees.length;
    el.refaire.onclick = function () {
      nouvelleSerie("entrainement", melanger(ratees.map(function (it) { return it.id; })), { bloc: "ratees" });
    };

    suivre("quiz_complete", { quiz_mode: serie.mode, quiz_score: pct, quiz_nombre: total });
    afficher("resultats");
    el.titreResultats.focus({ preventScroll: true });
  }

  // ================================================ Événements
  app.addEventListener("change", function (e) {
    var t = e.target;
    if (t.name === "sr-reponse") choisir(parseInt(t.value, 10));
    else if (t.name && t.name.indexOf("sr-") === 0) majAccueil();
  });
  el.commencer.addEventListener("click", commencer);
  el.valider.addEventListener("click", valider);
  el.suivant.addEventListener("click", suivant);
  el.precedent.addEventListener("click", precedent);
  el.terminer.addEventListener("click", terminer);
  el.abandonner.addEventListener("click", abandonner);
  el.signaler.addEventListener("click", signaler);
  el.nouvelle.addEventListener("click", function () {
    serie = null;
    afficher("accueil");
    majAccueil();
  });
  el.termes.addEventListener("change", function () {
    changerTermes(el.termes.checked);
    afficherQuestion(false);  // réaffiche la question en gardant la réponse et la correction
    el.termes.focus();
  });
  el.reprendre.addEventListener("click", function () {
    if (!serieValide(ETAT.serie)) {
      ETAT.serie = null;
      ecrire();
      majAccueil();
      return;
    }
    serie = ETAT.serie;
    afficher("serie");
    afficherQuestion(true);
  });
  el.oublier.addEventListener("click", function () {
    ETAT.serie = null;
    ecrire();
    majAccueil();
    el.commencer.focus();
  });
  el.raz.addEventListener("click", function () {
    if (!window.confirm("Remettre ta progression à zéro ? Les questions vues, tes erreurs et ta série en cours seront effacées de ce navigateur.")) return;
    ETAT = etatVide();
    try { window.localStorage.removeItem(CLE); } catch (e) { stockageOk = false; }
    majAccueil();
  });

  // Clavier : 1 à 4 ou A à D pour choisir, Entrée sur un choix pour valider ou passer à la suite
  document.addEventListener("keydown", function (e) {
    if (!serie || vues.serie.hidden || e.altKey || e.ctrlKey || e.metaKey) return;
    var cible = e.target;
    if (cible && (cible.tagName === "TEXTAREA" || (cible.tagName === "INPUT" && cible.type === "text"))) return;
    var k = e.key ? e.key.toLowerCase() : "";
    var i = "1234".indexOf(k) >= 0 ? "1234".indexOf(k) : "abcd".indexOf(k);
    if (k.length === 1 && i >= 0) {
      var it = itemCourant();
      if (serie.mode === "entrainement" && it.valide) return;
      e.preventDefault();
      choisir(it.ordre[i]);
      var input = el.liste.querySelector('input[value="' + it.ordre[i] + '"]');
      if (input) input.focus();
    } else if (k === "enter" && cible && cible.name === "sr-reponse") {
      e.preventDefault();
      if (!el.valider.hidden) valider();
      else if (!el.suivant.hidden) suivant();
      else if (!el.terminer.hidden) terminer();
    }
  });

  majAccueil();
})();
