# Fiches enfants : profil partagé de l'équipe (lecture seule) + compléments propres aux agents
import json
import re

from commun import BASE, normaliser_id

# Seul endroit où le fichier partagé de l'équipe est nommé : il a déjà changé de nom une fois
CHEMIN_PROFILS = BASE.parent / "data" / "children_profiles.json"
DOSSIER_COMPLEMENTS = BASE / "fiches"
NIVEAUX = ("CP", "CE1", "CE2", "CM1", "CM2")


class FicheInconnue(KeyError):
    """Aucun profil ne correspond à ce prénom."""


def normaliser_niveau(valeur: str) -> str:
    """Ramène un niveau scolaire à CP, CE1, CE2, CM1 ou CM2 ; toute autre valeur est une erreur."""
    niveau = re.sub(r"[\s.\-_]", "", normaliser_id(str(valeur))).upper()
    if niveau not in NIVEAUX:
        raise ValueError(f"Niveau de lecture non reconnu : {valeur!r} (attendu : {', '.join(NIVEAUX)})")
    return niveau


def _profils() -> dict[str, dict]:
    # Relu à chaque appel : le fichier partagé peut changer pendant que l'API tourne
    brut = json.loads(CHEMIN_PROFILS.read_text(encoding="utf-8"))
    return {normaliser_id(cle): profil for cle, profil in brut.items()}


def lister_prenoms() -> list[str]:
    return list(_profils())


def charger_fiche(prenom: str) -> dict:
    """Fiche complète : complément de fiches/<id>.json, puis profil partagé qui fait foi en cas de doublon,
    puis id et niveau normalisés."""
    ident = normaliser_id(prenom)
    profil = _profils().get(ident)
    if profil is None:
        raise FicheInconnue(prenom)
    chemin_complement = DOSSIER_COMPLEMENTS / f"{ident}.json"
    complement = json.loads(chemin_complement.read_text(encoding="utf-8")) if chemin_complement.exists() else {}
    return {**complement, **profil, "id": ident, "niveau": normaliser_niveau(profil["grade"])}
