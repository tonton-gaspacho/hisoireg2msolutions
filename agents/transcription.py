# Vocal de l'enfant → texte fidèle, en local avec faster-whisper, sans clé API et sans LLM
import io
import os
import time
from pathlib import Path

from faster_whisper import WhisperModel, decode_audio

import commun  # noqa: F401  (charge agents/.env)

MODELE_DEFAUT = "medium"          # choix arrêté dans docs/CHANTIER.md : qualité en français
DUREE_VOCAL_MAX_DEFAUT_S = 180.0  # hypothèse : un vocal de demande dure bien moins de 3 minutes
LANGUE = "fr"                     # forcée : la détection automatique se trompe sur les voix d'enfant
FREQUENCE_ECHANTILLONNAGE = 16000  # fréquence attendue par Whisper

_modele: WhisperModel | None = None
_nom_modele: str | None = None


class ErreurTranscription(RuntimeError):
    """Vocal inexploitable : illisible, trop long ou sans parole reconnue."""


def _nom_modele_config() -> str:
    return os.environ.get("MODELE_TRANSCRIPTION", "").strip() or MODELE_DEFAUT


def _duree_max_s() -> float:
    brut = os.environ.get("DUREE_VOCAL_MAX_S", "").strip()
    if not brut:
        return DUREE_VOCAL_MAX_DEFAUT_S
    try:
        valeur = float(brut)
    except ValueError:
        raise ErreurTranscription(f"DUREE_VOCAL_MAX_S invalide dans agents/.env : {brut!r} (nombre de secondes attendu).")
    if valeur <= 0:
        raise ErreurTranscription(f"DUREE_VOCAL_MAX_S doit être positive : {brut!r}.")
    return valeur


def charger_modele() -> str:
    """Charge le modèle une seule fois (téléchargement au tout premier lancement) et renvoie son nom.

    Appelée par transcrire() au premier appel ; à lancer à la main avant la démo pour pré-télécharger."""
    global _modele, _nom_modele
    if _modele is None:
        nom = _nom_modele_config()
        _modele = WhisperModel(nom, device="cpu", compute_type="int8")
        _nom_modele = nom
    return _nom_modele


def _decoder(audio: str | os.PathLike | bytes | bytearray):
    # PyAV (dépendance de faster-whisper) embarque les bibliothèques FFmpeg : pas de ffmpeg système
    if isinstance(audio, (bytes, bytearray)):
        if not audio:
            raise ErreurTranscription("Vocal illisible : contenu vide.")
        source = io.BytesIO(audio)
    else:
        source = str(Path(audio))
    try:
        signal = decode_audio(source, sampling_rate=FREQUENCE_ECHANTILLONNAGE)
    except Exception as e:  # fichier absent, format inconnu, flux corrompu : PyAV lève des erreurs variées
        raise ErreurTranscription(f"Vocal illisible ou format non décodable : {e}") from e
    if signal.size == 0:
        raise ErreurTranscription("Vocal illisible : aucun échantillon audio décodé.")
    return signal


def _noms_propres(fiche: dict | None) -> str | None:
    """Prénom du héros et noms complets des proches, pour fiabiliser leur orthographe."""
    if not fiche:
        return None
    noms = [fiche.get("name", "")] + [p.get("name", "") for p in fiche.get("supporting_characters", [])]
    noms = list(dict.fromkeys(n.strip() for n in noms if n and n.strip()))
    return ", ".join(noms) or None


def transcrire(audio: str | os.PathLike | bytes | bytearray, fiche: dict | None = None) -> dict:
    """Transcrit un vocal (chemin de fichier ou contenu brut : m4a, mp3, wav, ogg, webm…).

    Le texte est seulement nettoyé (segments joints, espaces normalisés), jamais corrigé ni reformulé.
    duree_transcription_s couvre le décodage et l'inférence, sans le chargement du modèle au premier appel.
    """
    duree_max = _duree_max_s()
    debut = time.time()
    signal = _decoder(audio)
    duree_audio = signal.shape[0] / FREQUENCE_ECHANTILLONNAGE
    if duree_audio > duree_max:
        raise ErreurTranscription(f"Vocal trop long : {duree_audio:.0f} s, maximum {duree_max:.0f} s.")

    temps_decodage = time.time() - debut
    nom = charger_modele()
    debut = time.time()
    segments, _ = _modele.transcribe(signal, language=LANGUE, vad_filter=True, hotwords=_noms_propres(fiche))
    texte = " ".join(" ".join(s.text for s in segments).split())  # le générateur est consommé ici
    duree_transcription = temps_decodage + time.time() - debut

    if not texte:
        raise ErreurTranscription("Aucune parole reconnue dans le vocal (silence ou voix inaudible).")
    return {
        "texte": texte,
        "langue": LANGUE,
        "mesures": {
            "modele": nom,
            "duree_audio_s": round(duree_audio, 1),
            "duree_transcription_s": round(duree_transcription, 1),
        },
    }
