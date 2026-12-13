import pytest
from fastapi.testclient import TestClient

import journal
from api import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def dossier_temporaire(tmp_path, monkeypatch):
    monkeypatch.setattr(journal, "DOSSIER_JOURNAUX", tmp_path / "journaux")


def test_fiches():
    rep = client.get("/fiches")
    assert rep.status_code == 200
    assert sorted(rep.json()) == ["ines", "leo", "nina", "sacha"]


def test_journal_nina_vide():
    rep = client.get("/journal/Nina")
    assert rep.status_code == 200
    assert rep.json() == {"prenom": "nina", "journal": ""}


def test_journal_prenom_inconnu():
    assert client.get("/journal/gaston").status_code == 404
