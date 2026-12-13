# Modèle Whisper simulé : aucun téléchargement ; l'audio est fabriqué en mémoire, aucun fichier dans le dépôt
import io
import wave
from types import SimpleNamespace

import pytest

import transcription
from transcription import ErreurTranscription, transcrire


def wav(duree_s: float, frequence: int = 16000) -> bytes:
    """WAV mono 16 bits de silence, décodé pour de vrai par PyAV."""
    tampon = io.BytesIO()
    with wave.open(tampon, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(frequence)
        f.writeframes(b"\x00\x00" * int(duree_s * frequence))
    return tampon.getvalue()


class FauxModele:
    instances = 0

    def __init__(self, nom, **options):
        FauxModele.instances += 1
        self.nom, self.options, self.appels = nom, options, []
        self.textes = [" Je veux que Nina ", "  aille au   phare. ", "\tAvec Mamie Rose !\n"]

    def transcribe(self, audio, **kwargs):
        self.appels.append(kwargs)
        return (SimpleNamespace(text=t) for t in self.textes), SimpleNamespace(language="fr")


@pytest.fixture
def modele(monkeypatch):
    FauxModele.instances = 0
    monkeypatch.setattr(transcription, "WhisperModel", FauxModele)
    monkeypatch.setattr(transcription, "_modele", None)
    monkeypatch.setattr(transcription, "_nom_modele", None)
    monkeypatch.delenv("MODELE_TRANSCRIPTION", raising=False)
    monkeypatch.delenv("DUREE_VOCAL_MAX_S", raising=False)
    return lambda: transcription._modele


def test_chargement_unique(modele):
    for _ in range(3):
        transcrire(wav(1))
    assert FauxModele.instances == 1
    assert len(modele().appels) == 3
    assert modele().nom == "medium"
    assert modele().options == {"device": "cpu", "compute_type": "int8"}


def test_nom_du_modele_lu_dans_env(modele, monkeypatch):
    monkeypatch.setenv("MODELE_TRANSCRIPTION", "small")
    assert transcrire(wav(1))["mesures"]["modele"] == "small"
    assert modele().nom == "small"


def test_francais_et_vad(modele):
    transcrire(wav(1))
    appel = modele().appels[0]
    assert appel["language"] == "fr"
    assert appel["vad_filter"] is True


def test_noms_de_la_fiche_transmis(modele):
    fiche = {"name": "Nina", "supporting_characters": [
        {"name": "Malo", "relation": "Petit frère"}, {"name": "Mamie Rose", "relation": "Grand-mère"}]}
    transcrire(wav(1), fiche=fiche)
    assert modele().appels[0]["hotwords"] == "Nina, Malo, Mamie Rose"
    assert "initial_prompt" not in modele().appels[0]


def test_sans_fiche_aucun_nom(modele):
    transcrire(wav(1))
    assert modele().appels[0]["hotwords"] is None


def test_segments_joints_espaces_normalises(modele):
    assert transcrire(wav(1))["texte"] == "Je veux que Nina aille au phare. Avec Mamie Rose !"


def test_chemin_de_fichier(modele, tmp_path):
    chemin = tmp_path / "vocal.wav"
    chemin.write_bytes(wav(1))
    assert transcrire(chemin)["texte"].startswith("Je veux")


@pytest.mark.parametrize("audio", [b"pas du son du tout", b"", "/chemin/inexistant.m4a"])
def test_fichier_illisible(modele, audio):
    with pytest.raises(ErreurTranscription, match="illisible"):
        transcrire(audio)
    assert FauxModele.instances == 0


def test_duree_maximale(modele, monkeypatch):
    monkeypatch.setenv("DUREE_VOCAL_MAX_S", "2")
    transcrire(wav(1.5))
    with pytest.raises(ErreurTranscription, match="trop long"):
        transcrire(wav(3))


def test_duree_maximale_par_defaut(modele):
    with pytest.raises(ErreurTranscription, match="trop long"):
        transcrire(wav(181, frequence=8000))


def test_texte_vide(modele):
    transcription.charger_modele()
    modele().textes = ["   ", "\n"]
    with pytest.raises(ErreurTranscription, match="Aucune parole"):
        transcrire(wav(1))


def test_mesures(modele):
    sortie = transcrire(wav(2))
    assert set(sortie) == {"texte", "langue", "mesures"}
    assert sortie["langue"] == "fr"
    mesures = sortie["mesures"]
    assert set(mesures) == {"modele", "duree_audio_s", "duree_transcription_s"}
    assert mesures["modele"] == "medium"
    assert isinstance(mesures["duree_audio_s"], float) and mesures["duree_audio_s"] == 2.0
    assert isinstance(mesures["duree_transcription_s"], float) and mesures["duree_transcription_s"] >= 0
