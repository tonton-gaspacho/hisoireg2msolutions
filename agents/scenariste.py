# Scénariste : écrit le chapitre suivant, ou réécrit une version précédente selon des corrections.
# Le prompt système (prompts/scenariste.md) est stable ; tout ce qui varie passe par le message construit ici.
import json
import re

from commun import ErreurAgent, appeler_agent, neutraliser, section
from journal import lire_journal
from mesures import VOIX, compter_mots, fourchette_repliques, longueur_cible

# Champs de la fiche transmis au modèle : ni visual_style (pour l'Illustrateur) ni grade (remplacé par niveau)
CHAMPS_FICHE = ("name", "age", "niveau", "reading_level", "appearance", "personality",
                "universe", "univers", "supporting_characters", "regles_parents")
SEUIL_JOURNAL_MOTS = 4000   # au-delà, le journal est tronqué : hypothèse, voir README
CHAPITRES_GARDES = 5
MOTS_PAR_BLOC_PARENT = 70  # repère de découpage donné au modèle, pas une règle mesurée
MARGE_REPLIQUE = 1         # mots retirés du plafond annoncé (marge de comptage du modèle)
PLAFOND_SANS_MARGE = 4     # un plafond à 4 mots ou moins est annoncé tel quel
_ENTREE = re.compile(r"^## Chapitre \d+", re.MULTILINE)
_FAIT = re.compile(r"^- Faits établis : (.*)$", re.MULTILINE)


def _fiche(fiche: dict) -> str:
    utile = {cle: fiche[cle] for cle in CHAMPS_FICHE if cle in fiche}
    return json.dumps(utile, ensure_ascii=False, indent=2)


def plafond_annonce(maxi: int) -> int:
    """Plafond de mots par réplique annoncé au modèle : un mot de marge de comptage, sauf pour un plafond déjà bas.
    mesurer() contrôle toujours le vrai plafond."""
    return maxi - MARGE_REPLIQUE if maxi > PLAFOND_SANS_MARGE else maxi


def _calibrage(fiche: dict, avis: str | None) -> str:
    # Chiffres annoncés plus exigeants que les bornes de mesurer() : le modèle vise le minimum et compte mal
    libelle, mini, maxi = fourchette_repliques(fiche["niveau"], avis)
    _, lg_cible, lg_max = longueur_cible(fiche)
    return (
        f"Répliques de l'enfant (niveau {libelle}) : {plafond_annonce(maxi)} mots au plus par réplique, "
        f"moyenne d'au moins {mini} mots.\n"
        f"Longueur totale lue (titre, blocs et choix) : entre {lg_cible} et {lg_max} mots.\n"
        f"Repère : au moins {round(lg_cible / MOTS_PAR_BLOC_PARENT)} blocs parent d'au moins {MOTS_PAR_BLOC_PARENT} mots "
        f"chacun, en plus des répliques de l'enfant. Les auteurs sous-estiment presque toujours leur longueur."
    )


def journal_pour_message(journal: str) -> str:
    """Journal complet jusqu'au seuil ; au-delà, les entrées des derniers chapitres
    précédées de la liste de tous les faits établis, pour qu'aucun fait ne se perde."""
    if not journal.strip():
        return "Aucun chapitre précédent : c'est le chapitre 1."
    if compter_mots(journal) <= SEUIL_JOURNAL_MOTS:
        return journal
    debuts = [m.start() for m in _ENTREE.finditer(journal)]
    if len(debuts) <= CHAPITRES_GARDES:
        return journal
    faits = "\n".join(f"- {f.strip()}" for f in _FAIT.findall(journal))
    recents = journal[debuts[-CHAPITRES_GARDES]:]
    return (f"Faits établis de tous les chapitres :\n{faits}\n\n"
            f"Entrées des {CHAPITRES_GARDES} derniers chapitres :\n{recents}")


def _choix(choix_precedent: str | dict | None) -> str:
    if not choix_precedent:
        return "Aucun."
    if isinstance(choix_precedent, dict):
        choix_precedent = f"{choix_precedent.get('id', '?')}) {choix_precedent.get('texte', '')}"
    return neutraliser(str(choix_precedent))


def _corrections(corrections: str | list[str]) -> str:
    if isinstance(corrections, str):
        return corrections
    return "\n".join(f"- {c}" for c in corrections)


def construire_message(fiche: dict, demande: str, avis: str | None = None,
                       choix_precedent: str | dict | None = None,
                       version_precedente: dict | None = None,
                       corrections: str | list[str] | None = None) -> str:
    """Message utilisateur du Scénariste : sections délimitées, toujours dans le même ordre."""
    if (version_precedente is None) != (not corrections):
        raise ValueError("Mode correction : version_precedente et corrections vont ensemble.")
    sections = [
        section("fiche", _fiche(fiche)),
        section("calibrage", _calibrage(fiche, avis)),
        section("journal", journal_pour_message(lire_journal(fiche["id"]))),
        section("choix_precedent", _choix(choix_precedent)),
        section("demande_enfant", neutraliser(demande) or "(vide)"),
    ]
    if version_precedente is not None:
        sections += [
            section("version_precedente", json.dumps(version_precedente, ensure_ascii=False, indent=2)),
            section("corrections", _corrections(corrections)),
        ]
    return "\n\n".join(sections)


def _liste_d_objets(chapitre: dict, cle: str, champs: dict[str, type]) -> list[str]:
    valeur = chapitre[cle]
    if not isinstance(valeur, list):
        return [f"{cle} doit être une liste"]
    erreurs = []
    for i, el in enumerate(valeur):
        if not isinstance(el, dict):
            erreurs.append(f"{cle}[{i}] doit être un objet")
            continue
        for champ, type_attendu in champs.items():
            v = el.get(champ)
            if not isinstance(v, type_attendu) or isinstance(v, bool):
                erreurs.append(f"{cle}[{i}].{champ} absent ou de type incorrect")
    return erreurs


def valider_structure(chapitre) -> None:
    """Contrôle de forme : clés, types et voix. Les valeurs (longueurs, nombre de scènes…) relèvent de mesurer()."""
    if not isinstance(chapitre, dict):
        raise ErreurAgent("Structure du chapitre invalide : la sortie n'est pas un objet JSON.")
    attendues = ("titre", "blocs", "scenes_illustrees", "choix", "memoire")
    manquantes = [c for c in attendues if c not in chapitre]
    if manquantes:
        raise ErreurAgent(f"Structure du chapitre invalide : clés absentes {manquantes}.")
    erreurs = [f"{c} doit être une chaîne" for c in ("titre", "memoire") if not isinstance(chapitre[c], str)]
    erreurs += _liste_d_objets(chapitre, "blocs", {"voix": str, "texte": str})
    erreurs += _liste_d_objets(chapitre, "scenes_illustrees", {"apres_bloc": int, "description": str})
    erreurs += _liste_d_objets(chapitre, "choix", {"id": str, "texte": str})
    if isinstance(chapitre["blocs"], list):
        erreurs += [f"blocs[{i}].voix inconnue : {b['voix']!r}" for i, b in enumerate(chapitre["blocs"])
                    if isinstance(b, dict) and isinstance(b.get("voix"), str) and b["voix"] not in VOIX]
    if erreurs:
        raise ErreurAgent("Structure du chapitre invalide : " + " ; ".join(erreurs))


def ecrire_chapitre(fiche: dict, demande: str, avis: str | None = None,
                    choix_precedent: str | dict | None = None,
                    version_precedente: dict | None = None,
                    corrections: str | list[str] | None = None) -> tuple[dict, dict]:
    """Écrit le chapitre suivant (journal relu depuis journaux/<id>.md), ou corrige version_precedente.

    Retourne (chapitre brut {titre, blocs, scenes_illustrees, choix, memoire}, mesures de coût).
    Lève ErreurAgent si l'appel échoue ou si la structure renvoyée est invalide.
    """
    message = construire_message(fiche, demande, avis, choix_precedent, version_precedente, corrections)
    chapitre, cout = appeler_agent("scenariste", message)
    valider_structure(chapitre)
    return chapitre, cout
