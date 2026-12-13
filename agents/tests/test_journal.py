import pytest

import journal

CHAPITRE = {"titre": "La lettre sans timbre", "memoire": "Une mouette livre le courrier.",
            "choix": [{"id": "A", "texte": "Suivre la mouette"}, {"id": "B", "texte": "Ouvrir la lettre"}]}


@pytest.fixture(autouse=True)
def dossier_temporaire(tmp_path, monkeypatch):
    # Jamais d'écriture dans journaux/
    monkeypatch.setattr(journal, "DOSSIER_JOURNAUX", tmp_path / "journaux")


def test_journal_vide():
    assert journal.lire_journal("Nina") == ""
    assert journal.prochain_numero("Nina") == 1


def test_ajout_et_numerotation():
    journal.ajouter_au_journal("Inès", 1, CHAPITRE, "Je veux une mouette !", "analyse 8.1 (2 itérations)")
    journal.ajouter_au_journal("ines", 2, CHAPITRE, "Encore !", "analyse 7.5 (1 itération)")
    texte = journal.lire_journal("INÈS")
    assert journal.chemin("Inès").name == "ines.md"
    assert "## Chapitre 1 — La lettre sans timbre" in texte
    assert "- Choix proposés : A) Suivre la mouette / B) Ouvrir la lettre" in texte
    assert journal.prochain_numero("Inès") == 3
