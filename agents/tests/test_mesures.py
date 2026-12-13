# Mesures en code : aucun appel au modèle, aucune écriture
import copy

import pytest

import fiches
import mesures

PHRASE = "Le vent souffle sur la crique et Nina regarde le vieux phare au loin. "  # 14 mots


def chapitre_nina(longueur_cible: int = 1440) -> dict:
    """Chapitre écrit à la main pour Nina (CM1, 12 minutes) : une réplique de 15 mots et « Araignées »."""
    blocs = [
        {"voix": "parent", "texte": "Ce matin-là, Malo réveille sa sœur en sautant sur le lit."},
        {"voix": "enfant", "texte": "Malo, laisse-moi dormir encore un peu !"},  # 6 mots
        {"voix": "parent", "texte": "Araignées ou pas, la mouette tapote déjà au carreau."},
        {"voix": "enfant", "texte": "Je crois que cette mouette veut nous montrer quelque chose "
                                    "de très important là-bas, Malo !"},  # 15 mots
        {"voix": "enfant", "texte": "Viens, on la suit jusqu'au phare !"},  # 6 mots
    ]
    deja = sum(mesures.compter_mots(b["texte"]) for b in blocs) + 2 + 7  # titre et choix
    blocs.append({"voix": "parent", "texte": PHRASE * ((longueur_cible - deja) // 14)})
    return {
        "titre": "Le phare",
        "blocs": blocs,
        "scenes_illustrees": [{"apres_bloc": 0, "description": "Nina et Malo dans la chambre"},
                              {"apres_bloc": 4, "description": "La mouette devant le phare"}],
        "choix": [{"id": "A", "texte": "Monter au phare"}, {"id": "B", "texte": "Ouvrir la lettre maintenant"}],
        "memoire": "Une mouette guide Nina.",
    }


def par_nom(resultat: dict) -> dict:
    return {m["nom"]: m for m in resultat["mesures"]}


@pytest.fixture(autouse=True)
def parametres_par_defaut(monkeypatch):
    monkeypatch.delenv("DEBIT_LECTURE_MOTS_MIN", raising=False)
    monkeypatch.delenv("TOLERANCE_LONGUEUR", raising=False)


@pytest.fixture
def nina():
    return fiches.charger_fiche("Nina")


def test_nina_exactement_deux_non_conformites(nina):
    resultat = mesures.mesurer(chapitre_nina(), nina, "parfait")
    echecs = [m["nom"] for m in resultat["mesures"] if m["conforme"] is False]
    assert echecs == ["longueur_replique_enfant[3]", "interdit[araignées]"]
    assert resultat["conforme"] is False
    m = par_nom(resultat)
    assert m["longueur_replique_enfant[3]"]["valeur"] == 15
    assert m["longueur_replique_enfant[3]"]["attendu"] == {"niveau": "CE2 et plus", "max": 12}
    assert m["moyenne_repliques_enfant"]["valeur"] == 9.0 and m["moyenne_repliques_enfant"]["conforme"]
    assert m["interdit[araignées]"]["valeur"] == ["araignees"]
    assert m["interdit[perte d'un parent]"]["valeur"] == "non_mesurable"
    assert m["interdit[perte d'un parent]"]["conforme"] is None


def test_nina_trop_dur_applique_le_ce1(nina):
    m = par_nom(mesures.mesurer(chapitre_nina(), nina, "trop_dur"))
    repliques = [v for k, v in m.items() if k.startswith("longueur_replique_enfant")]
    assert all(r["attendu"] == {"niveau": "CE1", "max": 8} for r in repliques)
    assert [r["conforme"] for r in repliques] == [True, False, True]
    assert m["moyenne_repliques_enfant"]["attendu"] == {"niveau": "CE1", "min": 4}


@pytest.mark.parametrize("niveau, avis, attendu", [
    ("CP", "trop_dur", "CP"), ("CP", "parfait", "CP"), ("CP", "trop_facile", "CE1"),
    ("CE1", "trop_dur", "CP"), ("CE1", None, "CE1"), ("CE1", "trop_facile", "CE2 et plus"),
    ("CE2", "trop_dur", "CE1"), ("CM2", "trop_facile", "CE2 et plus"),
])
def test_fourchette_decalee_et_bornee(niveau, avis, attendu):
    assert mesures.fourchette_repliques(niveau, avis)[0] == attendu


def test_fiche_cp_trop_dur_reste_au_cp():
    leo = fiches.charger_fiche("Léo")
    assert leo["niveau"] == "CP"
    chapitre = {"blocs": [{"voix": "enfant", "texte": "Vite, on y va !"}]}
    m = par_nom(mesures.mesurer(chapitre, leo, "trop_dur"))
    assert m["longueur_replique_enfant[0]"] == {"nom": "longueur_replique_enfant[0]", "valeur": 4,
                                                "attendu": {"niveau": "CP", "max": 6}, "conforme": True}
    assert m["moyenne_repliques_enfant"]["attendu"] == {"niveau": "CP", "min": 3}


def test_ce1_replique_d_un_mot_admise_si_la_moyenne_suffit():
    ines = fiches.charger_fiche("Inès")
    assert ines["niveau"] == "CE1"
    blocs = [{"voix": "enfant", "texte": "Oui !"}, {"voix": "enfant", "texte": "Je vais suivre la mouette jusqu'au phare !"}]
    m = par_nom(mesures.mesurer({"blocs": blocs}, ines))
    assert m["longueur_replique_enfant[0]"]["valeur"] == 1 and m["longueur_replique_enfant[0]"]["conforme"] is True
    assert m["moyenne_repliques_enfant"]["valeur"] == 4.0 and m["moyenne_repliques_enfant"]["conforme"] is True
    seule = par_nom(mesures.mesurer({"blocs": blocs[:1]}, ines))["moyenne_repliques_enfant"]
    assert seule["valeur"] == 1.0 and seule["conforme"] is False


def test_moyenne_sans_replique_non_mesuree(nina):
    m = par_nom(mesures.mesurer({"blocs": [{"voix": "parent", "texte": "Malo dort."}]}, nina))
    assert m["moyenne_repliques_enfant"]["valeur"] is None and m["moyenne_repliques_enfant"]["conforme"] is None
    assert m["repliques_enfant"]["conforme"] is False


def test_avis_inconnu(nina):
    with pytest.raises(ValueError):
        mesures.mesurer(chapitre_nina(), nina, "moyen")


@pytest.mark.parametrize("texte, attendu", [
    ("Vite, on y va !", 4), ("Je vais suivre la mouette !", 5), ("l'eau, peut-être… — oui", 3), ("", 0),
])
def test_compter_mots(texte, attendu):
    assert mesures.compter_mots(texte) == attendu


def test_longueur_totale_par_defaut(nina):
    m = par_nom(mesures.mesurer(chapitre_nina(), nina))["longueur_totale"]
    assert m["attendu"]["min"] == 1080 and m["attendu"]["max"] == 1800 and m["conforme"]
    trop_court = par_nom(mesures.mesurer(chapitre_nina(500), nina))["longueur_totale"]
    assert trop_court["conforme"] is False


def test_longueur_totale_lit_l_env(nina, monkeypatch):
    monkeypatch.setenv("DEBIT_LECTURE_MOTS_MIN", "50")
    monkeypatch.setenv("TOLERANCE_LONGUEUR", "0.1")
    m = par_nom(mesures.mesurer(chapitre_nina(600), nina))["longueur_totale"]
    assert (m["attendu"]["min"], m["attendu"]["max"]) == (540, 660) and m["conforme"]


@pytest.mark.parametrize("variable, valeur", [("DEBIT_LECTURE_MOTS_MIN", "vite"), ("DEBIT_LECTURE_MOTS_MIN", "0"),
                                              ("TOLERANCE_LONGUEUR", "-0.2")])
def test_parametre_invalide(nina, monkeypatch, variable, valeur):
    monkeypatch.setenv(variable, valeur)
    with pytest.raises(ValueError):
        mesures.mesurer(chapitre_nina(), nina)


def test_proches_casse_et_accents(nina):
    chapitre = chapitre_nina()
    m = par_nom(mesures.mesurer(chapitre, nina))["proches"]
    assert m["valeur"] == {"Malo": True, "Mamie Rose": False} and m["conforme"]
    for bloc in chapitre["blocs"]:
        bloc["texte"] = bloc["texte"].replace("Malo", "Théo")
    chapitre["blocs"][0]["texte"] += " MAMIE RÔSE sourit."
    assert par_nom(mesures.mesurer(chapitre, nina))["proches"]["valeur"] == {"Malo": False, "Mamie Rose": True}


def test_aucun_proche(nina):
    chapitre = chapitre_nina()
    for bloc in chapitre["blocs"]:
        bloc["texte"] = bloc["texte"].replace("Malo", "Théo")
    m = par_nom(mesures.mesurer(chapitre, nina))["proches"]
    assert m["valeur"] == {"Malo": False, "Mamie Rose": False} and m["conforme"] is False


@pytest.mark.parametrize("ecrit", ["une araignée", "des ARAIGNEES", "l'Araignée"])
def test_interdit_casse_accents_pluriel(nina, ecrit):
    chapitre = chapitre_nina()
    chapitre["blocs"][2]["texte"] = f"Il y a {ecrit} au plafond."
    assert par_nom(mesures.mesurer(chapitre, nina))["interdit[araignées]"]["conforme"] is False


def test_interdit_cherche_aussi_dans_les_scenes(nina):
    chapitre = chapitre_nina()
    chapitre["blocs"][2]["texte"] = "La mouette tapote au carreau."
    assert par_nom(mesures.mesurer(chapitre, nina))["interdit[araignées]"]["conforme"] is True
    chapitre["scenes_illustrees"][0]["description"] += ", une araignée au plafond"
    assert par_nom(mesures.mesurer(chapitre, nina))["interdit[araignées]"]["conforme"] is False


def test_interdit_mot_entier_seulement(nina):
    fiche = copy.deepcopy(nina)
    fiche["regles_parents"]["interdits"] = ["rat"]
    chapitre = chapitre_nina()
    m = par_nom(mesures.mesurer(chapitre, fiche))["interdit[rat]"]
    assert m["conforme"] is True  # « regarde », « carreau » ne contiennent pas le mot « rat »
    chapitre["blocs"][0]["texte"] += " Deux rats passent."
    assert par_nom(mesures.mesurer(chapitre, fiche))["interdit[rat]"]["valeur"] == ["rats"]


@pytest.mark.parametrize("ecrit, trouve", [
    ("un loup-garou", True), ("des Loups-Garous", True), ("un loup garou", True),
    ("un loup, puis un garou", False), ("un loup seul", False),
])
def test_interdit_avec_trait_d_union_mesurable(nina, ecrit, trouve):
    fiche = copy.deepcopy(nina)
    fiche["regles_parents"]["interdits"] = ["loup-garou", "cheval"]
    chapitre = chapitre_nina()
    chapitre["blocs"][0]["texte"] += f" Il voit {ecrit} et des chevaux."
    m = par_nom(mesures.mesurer(chapitre, fiche))
    assert m["interdit[loup-garou]"]["conforme"] is (not trouve)
    assert m["interdit[cheval]"]["conforme"] is True  # pluriel irrégulier : limite documentée


@pytest.mark.parametrize("interdit, mesurable", [("perte d'un parent", False), ("loup-garou", True),
                                                 ("araignées", True), ("l'ogre", True), ("  ", False)])
def test_seul_l_espace_rend_non_mesurable(nina, interdit, mesurable):
    fiche = copy.deepcopy(nina)
    fiche["regles_parents"]["interdits"] = [interdit]
    m = par_nom(mesures.mesurer(chapitre_nina(), fiche))[f"interdit[{interdit}]"]
    assert (m["valeur"] != "non_mesurable") is mesurable


def test_chapitre_conforme_sans_interdit_mesurable(nina):
    chapitre = chapitre_nina()
    chapitre["blocs"][2]["texte"] = "La mouette tapote au carreau."
    chapitre["blocs"][3]["texte"] = "Elle veut nous montrer quelque chose !"
    resultat = mesures.mesurer(chapitre, nina)
    assert resultat["conforme"] is True
    assert par_nom(resultat)["interdit[perte d'un parent]"]["conforme"] is None


def test_structure_conforme(nina):
    m = par_nom(mesures.mesurer(chapitre_nina(), nina))
    for nom in ("nombre_scenes", "nombre_choix", "renvois_scenes", "voix", "repliques_enfant"):
        assert m[nom]["conforme"] is True, nom


def test_structure_fautive(nina):
    chapitre = chapitre_nina()
    chapitre["scenes_illustrees"] = [{"apres_bloc": 99, "description": "x"}, {"apres_bloc": "2", "description": "y"},
                                     {"apres_bloc": 1, "description": "z"}]
    chapitre["choix"] = chapitre["choix"][:1]
    chapitre["blocs"] = [b for b in chapitre["blocs"] if b["voix"] != "enfant"]
    chapitre["blocs"].append({"voix": "narrateur", "texte": "Et voilà."})
    m = par_nom(mesures.mesurer(chapitre, nina))
    assert m["nombre_scenes"]["valeur"] == 3 and m["nombre_scenes"]["conforme"] is False
    assert m["nombre_choix"]["valeur"] == 1 and m["nombre_choix"]["conforme"] is False
    assert m["renvois_scenes"]["valeur"] == [99, "2"] and m["renvois_scenes"]["conforme"] is False
    assert m["voix"]["valeur"] == ["narrateur"] and m["voix"]["conforme"] is False
    assert m["repliques_enfant"]["valeur"] == 0 and m["repliques_enfant"]["conforme"] is False
