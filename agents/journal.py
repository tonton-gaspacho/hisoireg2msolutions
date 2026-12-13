# Journal Markdown par enfant : mémoire de l'histoire, écrit seulement après validation
import re
from datetime import date
from pathlib import Path

from commun import BASE, normaliser_id

DOSSIER_JOURNAUX = BASE / "journaux"
_TITRE_CHAPITRE = re.compile(r"^## Chapitre (\d+)\b", re.MULTILINE)


def chemin(prenom: str) -> Path:
    return DOSSIER_JOURNAUX / f"{normaliser_id(prenom)}.md"


def lire_journal(prenom: str) -> str:
    p = chemin(prenom)
    return p.read_text(encoding="utf-8") if p.exists() else ""


def prochain_numero(prenom: str) -> int:
    """Numéro du prochain chapitre : le plus grand numéro du journal + 1, ou 1 si le journal est vide."""
    numeros = [int(n) for n in _TITRE_CHAPITRE.findall(lire_journal(prenom))]
    return max(numeros, default=0) + 1


def ajouter_au_journal(prenom: str, numero: int, chapitre: dict, demande: str, scores: str) -> None:
    choix = " / ".join(f"{c['id']}) {c['texte']}" for c in chapitre["choix"])
    entree = (
        f"\n## Chapitre {numero} — {chapitre['titre']} ({date.today().isoformat()})\n"
        f"- Demande de l'enfant : « {demande} »\n"
        f"- Faits établis : {chapitre['memoire']}\n"
        f"- Choix proposés : {choix}\n"
        f"- Scores : {scores}\n"
    )
    p = chemin(prenom)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(entree)
