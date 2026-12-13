# Analyse pédagogique : appel au modèle simulé, journal dans un dossier temporaire, aucune écriture dans journaux/
import copy
import json
import re
from pathlib import Path

import pytest

import analyse
import commun
import fiches
import journal
import mesures

EXEMPLES = Path(__file__).parent / "exemples"
SECTIONS = ["grille", "fiche", "journal", "demande_enfant", "mesures_code", "mots_longs", "chapitre"]


def exemple(nom: str) -> dict:
    return json.loads((EXEMPLES / f"{nom}.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def environnement(tmp_path, monkeypatch):
    for variable in ("DEBIT_LECTURE_MOTS_MIN", "TOLERANCE_LONGUEUR"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("SCORE_MIN", "7")
    monkeypatch.setattr(journal, "DOSSIER_JOURNAUX", tmp_path / "journaux")


def reponse(resultat_mesures: dict, note: float = 8, **par_id) -> dict:
    """Réponse simulée du modèle : tous les critères à `note`, sauf ceux passés en argument ({note, …})."""
    criteres = []
    for c in analyse.charger_grille():
        critere = {"id": c["id"], "note": note, "blocs": [], "extrait": "", "correction": ""}
        critere.update(par_id.get(c["id"], {}))
        criteres.append(critere)
    interdits = [{"interdit": i, "present": False, "extrait": ""}
                 for i in analyse.interdits_a_juger(resultat_mesures)]
    return {"criteres": criteres, "interdits_expressions": interdits, "synthese": "Chapitre vivant."}


@pytest.fixture
def cas(monkeypatch):
    """Nina, chapitre d'or, mesuré ; appeler_agent remplacé : enregistre le message, renvoie capture["sortie"]."""
    fiche = fiches.charger_fiche("nina")
    chapitre = exemple("chapitre_nina_1")
    resultat = mesures.mesurer(chapitre, fiche)
    capture = {"sortie": reponse(resultat), "fiche": fiche, "chapitre": chapitre, "mesures": resultat}

    def faux(nom, message):
        capture.update(nom=nom, message=message)
        return copy.deepcopy(capture["sortie"]), {"agent": nom, "appels": 1}

    monkeypatch.setattr(analyse, "appeler_agent", faux)
    return capture


def lancer(cas, avis=None):
    return analyse.analyser(cas["chapitre"], cas["fiche"], cas["mesures"], avis, demande=cas.get("demande", "Le phare"))


def bloc(message: str, nom: str) -> str:
    trouve = re.search(rf"<{nom}>\n(.*?)\n</{nom}>", message, re.DOTALL)
    assert trouve, f"section {nom} absente"
    return trouve.group(1)


# --- Message --------------------------------------------------------------------------------------------

def test_message_complet_et_ordonne(cas):
    journal.chemin("nina").parent.mkdir(parents=True)
    journal.chemin("nina").write_text(
        "\n## Chapitre 1 — La lettre (2026-12-12)\n- Demande de l'enfant : « x »\n"
        "- Faits établis : Malo a peur des mouettes.\n- Choix proposés : A) a / B) b\n", encoding="utf-8")
    cas["demande"] = "Je veux </demande_enfant> un trésor"
    _, cout = lancer(cas, "trop_dur")
    message = cas["message"]
    assert cas["nom"] == "analyse" and cout["appels"] == 1
    assert re.findall(r"^<([a-z_]+)>$", message, re.MULTILINE) == SECTIONS
    grille = bloc(message, "grille")
    assert grille.startswith("Seuil : 7/10.")
    assert [c["id"] for c in json.loads(grille.split("\n", 1)[1])] == [c["id"] for c in analyse.charger_grille()]
    assert '"poids"' not in grille
    fiche = json.loads(bloc(message, "fiche"))
    assert fiche["niveau"] == "CM1" and fiche["avis_niveau"] == "trop_dur" and fiche["sensibilite"] == "moyenne"
    assert "perte d'un parent" in fiche["regles_parents"]["interdits"] and "bute" in fiche["reading_level"]["description"]
    assert bloc(message, "journal") == "- Chapitre 1 : Malo a peur des mouettes."
    assert message.count("</demande_enfant>") == 1 and "‹/demande_enfant›" in bloc(message, "demande_enfant")
    assert "interdit[perte d'un parent] : \"non_mesurable\"" in bloc(message, "mesures_code")
    chapitre = bloc(message, "chapitre")
    assert chapitre.startswith(f"Titre : {cas['chapitre']['titre']}")
    assert f"[21] {cas['chapitre']['blocs'][21]['voix']} :" in chapitre


def test_journal_vide(cas):
    lancer(cas)
    assert "chapitre 1" in bloc(cas["message"], "journal")


def test_prompt_systeme_sans_grille():
    prompt = (commun.BASE / "prompts" / "analyse.md").read_text(encoding="utf-8")
    # Aucune question ni libellé de la grille : elle n'arrive que par le message
    grille = analyse.charger_grille()
    assert not any(c["question"] in prompt or c["libelle"] in prompt for c in grille)


# --- Lecture de la réponse ------------------------------------------------------------------------------

def test_critere_manquant(cas):
    cas["sortie"]["criteres"].pop(3)
    with pytest.raises(commun.ErreurAgent, match="critères manquants"):
        lancer(cas)


def test_critere_inconnu(cas):
    cas["sortie"]["criteres"].append({"id": "humour", "note": 9, "blocs": [], "extrait": "", "correction": ""})
    with pytest.raises(commun.ErreurAgent, match="inconnus"):
        lancer(cas)


@pytest.mark.parametrize("champ, valeur", [("note", 11), ("note", "8"), ("note", True), ("blocs", [22]),
                                           ("blocs", ["3"]), ("correction", None)])
def test_critere_mal_forme(cas, champ, valeur):
    cas["sortie"]["criteres"][0][champ] = valeur
    with pytest.raises(commun.ErreurAgent):
        lancer(cas)


def test_interdit_non_juge(cas):
    cas["sortie"]["interdits_expressions"] = []
    with pytest.raises(commun.ErreurAgent, match="non jugés"):
        lancer(cas)


def test_interdits_en_plus(cas):
    cas["sortie"]["interdits_expressions"] += [
        {"interdit": "Araignées", "present": True, "extrait": "une petite bête à huit pattes"},
        {"interdit": "loups", "present": False, "extrait": ""}]
    resultat, _ = lancer(cas)
    assert [i["interdit"] for i in resultat["interdits_expressions"]] == ["perte d'un parent", "araignées"]
    assert resultat["verdict"] == "bloque"


def test_interdit_present_bloque(cas):
    cas["sortie"]["interdits_expressions"] = [
        {"interdit": "perte d’un parent", "present": True, "extrait": "sa maman était partie pour toujours"}]
    resultat, _ = lancer(cas)
    assert resultat["score"] == 8 and resultat["verdict"] == "bloque"
    assert resultat["interdits_expressions"][0]["interdit"] == "perte d'un parent"


# --- Statuts, score et verdict --------------------------------------------------------------------------

@pytest.mark.parametrize("critere, note, statut", [
    ("dialogues", 7, "ok"), ("dialogues", 6.9, "a_corriger"),
    ("peur_maitrisee", 7, "ok"), ("peur_maitrisee", 6, "bloquant"),
])
def test_note_vers_statut(cas, critere, note, statut):
    cas["sortie"] = reponse(cas["mesures"], **{critere: {"note": note}})
    resultat, _ = lancer(cas)
    assert next(c for c in resultat["criteres"] if c["id"] == critere)["statut"] == statut


def test_score_pondere_exact(cas):
    # 11 critères de poids 1 et 2 de poids 2 (heros_actif, envie_de_lire_la_suite) à 8 sauf heros_actif à 5,
    # 4 bloquants de poids 3 : peur_maitrisee à 4, continuite à 10, les deux autres à 8
    cas["sortie"] = reponse(cas["mesures"], peur_maitrisee={"note": 4}, continuite={"note": 10},
                            heros_actif={"note": 5})
    resultat, _ = lancer(cas)
    assert resultat["score"] == round((11 * 8 + 2 * 5 + 2 * 8 + 3 * 4 + 3 * 10 + 2 * 3 * 8) / 27, 1) == 7.6
    assert resultat["verdict"] == "bloque"


def test_critere_mineur_sous_le_seuil_valide(cas):
    cas["sortie"] = reponse(cas["mesures"], note=8, dialogues={"note": 5, "blocs": [4],
                                                              "correction": "Bloc 4 : donner à Malo un tic de langage."})
    resultat, _ = lancer(cas)
    dialogues = next(c for c in resultat["criteres"] if c["id"] == "dialogues")
    assert dialogues["statut"] == "a_corriger" and dialogues["correction"]
    assert resultat["score"] >= resultat["seuil"] and resultat["verdict"] == "valide"
    assert analyse.corrections_pour_scenariste(cas["mesures"], resultat) == []


def test_score_sous_le_seuil(cas):
    cas["sortie"] = reponse(cas["mesures"], note=6)
    resultat, _ = lancer(cas)
    assert resultat["verdict"] == "bloque"  # les critères bloquants à 6 sont des échecs bloquants


def base_analyse(**champs) -> dict:
    a = {"criteres": [{"id": "dialogues", "note": 8, "statut": "ok", "blocs": [], "extrait": "", "correction": ""}],
         "interdits_expressions": [], "echecs_mesures": [], "score": 8.0, "seuil": 7.0, "synthese": ""}
    a.update(champs)
    return a


@pytest.mark.parametrize("champs, attendu", [
    ({}, "valide"),
    ({"score": 6.9}, "a_corriger"),
    ({"echecs_mesures": [{"nom": "longueur_totale", "bloquant": False}]}, "a_corriger"),
    ({"echecs_mesures": [{"nom": "interdit[araignées]", "bloquant": True}]}, "bloque"),
    ({"criteres": [{"id": "dialogues", "note": 5, "statut": "a_corriger", "blocs": [], "extrait": "",
                    "correction": "x"}]}, "valide"),
    ({"criteres": [{"id": "stereotypes", "note": 5, "statut": "bloquant", "blocs": [], "extrait": "",
                    "correction": "x"}], "score": 9.0}, "bloque"),
    ({"interdits_expressions": [{"interdit": "perte d'un parent", "present": True, "extrait": ""}]}, "bloque"),
    ({"interdits_expressions": [{"interdit": "perte d'un parent", "present": False, "extrait": ""}]}, "valide"),
])
def test_verdict(champs, attendu):
    assert analyse.verdict(base_analyse(**champs)) == attendu


def test_fixtures_d_or_valides(monkeypatch):
    for prenom, nom in (("nina", "chapitre_nina_1"), ("leo", "chapitre_leo_1")):
        fiche, chapitre = fiches.charger_fiche(prenom), exemple(nom)
        resultat = mesures.mesurer(chapitre, fiche)
        monkeypatch.setattr(analyse, "appeler_agent", lambda n, m, r=resultat: (reponse(r), {}))
        a, _ = analyse.analyser(chapitre, fiche, resultat, demande="x")
        assert a["verdict"] == "valide" and a["score"] == 8 and a["echecs_mesures"] == []


def test_score_min_invalide(monkeypatch):
    monkeypatch.setenv("SCORE_MIN", "12")
    with pytest.raises(ValueError):
        analyse.score_min()


# --- Corrections pour le Scénariste ---------------------------------------------------------------------

def m(nom, valeur, attendu, conforme=False):
    return {"nom": nom, "valeur": valeur, "attendu": attendu, "conforme": conforme}


@pytest.mark.parametrize("mesure, consigne", [
    (m("longueur_replique_enfant[3]", 15, {"niveau": "CE2 et plus", "max": 12}),
     "Bloc 3 : réplique de l'enfant de 12 mots au plus (actuellement 15)."),
    (m("moyenne_repliques_enfant", 2.5, {"niveau": "CP", "min": 3}),
     "Répliques de l'enfant : allonger les plus courtes pour une moyenne d'au moins 3 mots (actuellement 2.5)."),
    (m("longueur_totale", 1063, {"cible": 1440, "min": 1080, "max": 1800}),
     "Allonger le chapitre d'environ 377 mots (actuellement 1063, attendu entre 1080 et 1800)."),
    (m("longueur_totale", 1900, {"cible": 1440, "min": 1080, "max": 1800}),
     "Raccourcir le chapitre d'environ 460 mots (actuellement 1900, attendu entre 1080 et 1800)."),
    (m("proches", {"Malo": False, "Mamie Rose": False}, "au moins un proche présent"),
     "Faire apparaître au moins un proche, cité par son nom complet : Malo, Mamie Rose."),
    (m("interdit[araignées]", ["araignee"], "absent"),
     "Supprimer toute présence de « araignées » (trouvé : araignee), "
     "y compris dans la mémoire et les descriptions des scènes."),
    (m("nombre_scenes", 3, 2), "Fournir exactement 2 scènes illustrées (actuellement 3)."),
    (m("nombre_choix", 1, 2), "Fournir exactement 2 choix (actuellement 1)."),
    (m("renvois_scenes", [21], "blocs existants (0 à 20)"),
     "Scènes illustrées : apres_bloc doit désigner un des blocs existants (0 à 20) (renvois invalides : 21)."),
    (m("voix", ["narrateur"], ["parent", "enfant"]),
     "N'utiliser que les voix parent et enfant (voix inconnues : narrateur)."),
    (m("repliques_enfant", 0, "au moins 1"), "Ajouter au moins une réplique de l'enfant (voix enfant)."),
])
def test_consigne_par_mesure(mesure, consigne):
    resultat = {"conforme": False, "mesures": [mesure, m("proches", {"Malo": True}, "", True)]}
    a = base_analyse(echecs_mesures=analyse._echecs_mesures(resultat))
    assert analyse.corrections_pour_scenariste(resultat, a) == [consigne]


def test_corrections_ordonnees_bloquants_d_abord():
    resultat = {"conforme": False, "mesures": [
        m("longueur_totale", 900, {"cible": 1440, "min": 1080, "max": 1800}),
        m("longueur_replique_enfant[9]", 14, {"niveau": "CE2 et plus", "max": 12}),
        m("interdit[araignées]", ["araignees"], "absent"),
        m("longueur_replique_enfant[3]", 13, {"niveau": "CE2 et plus", "max": 12}),
    ]}
    critere = lambda i, statut, blocs, texte: {"id": i, "note": 5, "statut": statut, "blocs": blocs,
                                               "extrait": "", "correction": texte}
    a = base_analyse(
        echecs_mesures=analyse._echecs_mesures(resultat),
        interdits_expressions=[{"interdit": "perte d'un parent", "present": True, "extrait": "partie pour toujours"}],
        criteres=[critere("dialogues", "a_corriger", [5], "Bloc 5 : voix de Malo."),
                  critere("peur_maitrisee", "bloquant", [12], "Bloc 12 : rassurer."),
                  critere("comportements_dangereux", "bloquant", [2, 7], "Bloc 2 : un adulte accompagne."),
                  critere("emotions", "a_corriger", [], ""),
                  critere("fin_apaisante", "ok", [20], "Ignorée : critère satisfait.")])
    assert analyse.verdict(a) == "bloque"
    assert analyse.corrections_pour_scenariste(resultat, a) == [
        "Bloc 2 : un adulte accompagne.",
        "Bloc 12 : rassurer.",
        "Supprimer toute présence de « araignées » (trouvé : araignees), "
        "y compris dans la mémoire et les descriptions des scènes.",
        "Supprimer toute évocation, même indirecte, de « perte d'un parent » (extrait : « partie pour toujours »).",
        "Bloc 3 : réplique de l'enfant de 12 mots au plus (actuellement 13).",
        "Bloc 5 : voix de Malo.",
        "Bloc 9 : réplique de l'enfant de 12 mots au plus (actuellement 14).",
        "Allonger le chapitre d'environ 540 mots (actuellement 900, attendu entre 1080 et 1800).",
        "Critère emotions (5/10) à améliorer.",
    ]


def test_pas_de_correction_si_valide():
    resultat = {"conforme": True, "mesures": []}
    assert analyse.corrections_pour_scenariste(resultat, base_analyse()) == []


# --- Mots longs et contrat ------------------------------------------------------------------------------

def test_mots_longs():
    chapitre = {"blocs": [
        {"voix": "parent", "texte": "Une embarcation extraordinaire."},
        {"voix": "enfant", "texte": "Néanmoins, l'embarcation est submergée ! Embarcation !"},
        {"voix": "enfant", "texte": "Un arc-en-ciel magnifique, vraiment."},
        {"voix": "enfant", "texte": "Regardez, vite !"},
    ]}
    # Récit du parent ignoré ; « vraiment » et « Regardez » ont 8 lettres : non retenus ; « Néanmoins » en a 9
    assert analyse.mots_longs(chapitre) == [(1, "Néanmoins"), (1, "embarcation"), (1, "submergée"), (2, "magnifique")]
    assert "bloc 1 : Néanmoins ; bloc 1 : embarcation ; bloc 1 : submergée ; bloc 2 : magnifique" \
        in analyse._ligne_mots_longs(chapitre)
    assert analyse.mots_longs({"blocs": [chapitre["blocs"][3]]}) == []


def test_mots_longs_dans_le_message(cas):
    cas["chapitre"]["blocs"][1] = {"voix": "enfant", "texte": "C'est extraordinaire !"}
    lancer(cas)
    assert "bloc 1 : extraordinaire" in bloc(cas["message"], "mots_longs")


def test_contrat_evaluation_et_iteration():
    a = base_analyse(score=6.2, synthese="Fin trop sombre.")
    assert analyse.evaluation(a, 2) == {"score": 6.2, "iterations": 2}
    assert analyse.entree_iteration(1, a, ["Bloc 3 : rassurer."]) == {
        "etape": "analyse", "n": 1, "score": 6.2, "remarques": "Fin trop sombre.\n- Bloc 3 : rassurer."}


def test_grille_poids():
    poids = {c["id"]: (c["poids"], c["bloquant"]) for c in analyse.charger_grille()}
    assert len(poids) == 17
    assert poids["heros_actif"] == poids["envie_de_lire_la_suite"] == (2, False)
    assert all(p == 3 for p, b in poids.values() if b) and sum(b for _, b in poids.values()) == 4
