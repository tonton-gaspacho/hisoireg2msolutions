import json

import pytest

import fiches
from commun import normaliser_id


def test_normaliser_id():
    assert normaliser_id("Inès") == "ines"
    assert normaliser_id(" LÉO ") == "leo"


@pytest.mark.parametrize("valeur, attendu", [("CP", "CP"), ("ce1", "CE1"), ("Ce 2", "CE2"), ("CM-1", "CM1"), ("cm2", "CM2")])
def test_normaliser_niveau(valeur, attendu):
    assert fiches.normaliser_niveau(valeur) == attendu


@pytest.mark.parametrize("valeur", ["6e", "CE3", "", "maternelle"])
def test_niveau_inconnu(valeur):
    with pytest.raises(ValueError):
        fiches.normaliser_niveau(valeur)


def test_liste_des_quatre_prenoms():
    assert sorted(fiches.lister_prenoms()) == ["ines", "leo", "nina", "sacha"]


@pytest.mark.parametrize("prenom", ["Inès", "ines", "INÈS"])
def test_fiche_ines_fusionnee(prenom):
    fiche = fiches.charger_fiche(prenom)
    profil = json.loads(fiches.CHEMIN_PROFILS.read_text(encoding="utf-8"))["ines"]
    for cle, valeur in profil.items():
        assert fiche[cle] == valeur
    assert fiche["id"] == "ines" and fiche["niveau"] == "CE1"
    assert set(fiche["regles_parents"]) == {"interdits", "valeurs_a_glisser", "sensibilite", "duree_lecture_minutes"}
    assert set(fiche["univers"]) == {"lieu", "ton"}


def test_tous_les_niveaux_se_normalisent():
    for prenom in fiches.lister_prenoms():
        assert fiches.charger_fiche(prenom)["niveau"] in fiches.NIVEAUX


def test_profil_partage_fait_foi(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir()
    profils = tmp_path / "data" / "profils.json"
    profils.write_text(json.dumps({"zoe": {"name": "Zoé", "age": 8, "grade": "CE2"}}), encoding="utf-8")
    (tmp_path / "fiches").mkdir()
    (tmp_path / "fiches" / "zoe.json").write_text(json.dumps({"age": 99, "regles_parents": {"interdits": []}}), encoding="utf-8")
    monkeypatch.setattr(fiches, "CHEMIN_PROFILS", profils)
    monkeypatch.setattr(fiches, "DOSSIER_COMPLEMENTS", tmp_path / "fiches")
    fiche = fiches.charger_fiche("Zoé")
    assert fiche["age"] == 8
    assert fiche["regles_parents"] == {"interdits": []}
    assert fiche["niveau"] == "CE2"


def test_prenom_inconnu():
    with pytest.raises(fiches.FicheInconnue):
        fiches.charger_fiche("Gaston")
