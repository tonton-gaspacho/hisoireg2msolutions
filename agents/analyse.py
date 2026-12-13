# Analyse pédagogique : juge ce que le code ne mesure pas, selon grilles/grille_pedagogique.json.
# Le modèle note chaque critère ; statuts, score, verdict et corrections sont calculés ici, en code.
import json
import math
import os
import re

from commun import BASE, ErreurAgent, appeler_agent, neutraliser, normaliser_id, section
from journal import lire_journal

CHEMIN_GRILLE = BASE / "grilles" / "grille_pedagogique.json"
SCORE_MIN_DEFAUT = 7.0
SEUIL_MOT_LONG = 8            # un mot long a plus de 8 lettres : hypothèse, voir README
STATUTS = ("ok", "a_corriger", "bloquant")
VERDICTS = ("valide", "a_corriger", "bloque")
_ENTREE = re.compile(r"^## Chapitre (\d+)[^\n]*$", re.MULTILINE)
_FAIT = re.compile(r"^- Faits établis : (.*)$", re.MULTILINE)
_LETTRES = re.compile(r"[^\W\d_]+")
_INDICE = re.compile(r"\[(\d+)\]$")


# --- Paramètres et grille -------------------------------------------------------------------------------

def score_min() -> float:
    """Seuil de validation SCORE_MIN de .env, entre 0 et 10 (7 par défaut)."""
    brut = os.environ.get("SCORE_MIN", "").strip()
    try:
        valeur = float(brut) if brut else SCORE_MIN_DEFAUT
    except ValueError:
        raise ValueError(f"SCORE_MIN doit être un nombre dans agents/.env (reçu : {brut!r})") from None
    if not 0 <= valeur <= 10:
        raise ValueError(f"SCORE_MIN doit être compris entre 0 et 10 dans agents/.env (reçu : {brut!r})")
    return valeur


def charger_grille() -> list[dict]:
    """Critères {id, libelle, question, bloquant, poids}, relus à chaque appel pour qu'une modification
    de la grille s'applique sans redémarrer l'API."""
    grille = json.loads(CHEMIN_GRILLE.read_text(encoding="utf-8"))
    ids = [c["id"] for c in grille]
    if len(set(ids)) != len(ids):
        raise ValueError("grille_pedagogique.json : identifiants de critères en double.")
    for c in grille:
        if not isinstance(c.get("bloquant"), bool) or not isinstance(c.get("poids"), (int, float)) or c["poids"] <= 0:
            raise ValueError(f"grille_pedagogique.json : critère {c['id']!r} sans bloquant booléen ou poids positif.")
    return grille


# --- Construction du message ----------------------------------------------------------------------------

def mots_longs(chapitre: dict, seuil: int = SEUIL_MOT_LONG) -> list[tuple[int, str]]:
    """Mots de plus de `seuil` lettres dans les répliques de l'enfant, que l'enfant lit lui-même :
    (indice du bloc, mot), dans l'ordre de lecture, sans doublon dans un même bloc.
    Seules les lettres comptent : apostrophes et traits d'union séparent les mots (« l'embarcation »
    donne « embarcation », « arc-en-ciel » ne donne rien)."""
    trouves = []
    for i, bloc in enumerate(chapitre.get("blocs") or []):
        if bloc.get("voix") != "enfant":
            continue
        vus = set()
        for mot in _LETTRES.findall(bloc.get("texte", "")):
            if len(mot) > seuil and mot.lower() not in vus:
                vus.add(mot.lower())
                trouves.append((i, mot))
    return trouves


def _ligne_mots_longs(chapitre: dict) -> str:
    trouves = mots_longs(chapitre)
    if not trouves:
        return f"Aucun mot de plus de {SEUIL_MOT_LONG} lettres dans les répliques de l'enfant."
    return f"Répliques de l'enfant, mots de plus de {SEUIL_MOT_LONG} lettres : " + " ; ".join(
        f"bloc {i} : {neutraliser(mot)}" for i, mot in trouves)


def _grille(grille: list[dict], seuil: float) -> str:
    utile = [{k: c[k] for k in ("id", "libelle", "question", "bloquant")} for c in grille]
    return (f"Seuil : {seuil:g}/10. Une note sous le seuil est un défaut à corriger.\n"
            + json.dumps(utile, ensure_ascii=False, indent=2))


def _fiche(fiche: dict, avis: str | None) -> str:
    regles = fiche.get("regles_parents", {})
    utile = {"name": fiche.get("name"), "age": fiche.get("age"), "niveau": fiche["niveau"],
             "reading_level": fiche.get("reading_level"), "avis_niveau": avis or "aucun",
             "sensibilite": regles.get("sensibilite"), "regles_parents": regles}
    return json.dumps(utile, ensure_ascii=False, indent=2)


def faits_etablis(journal: str) -> str:
    """Faits établis de chaque chapitre validé du journal, un par ligne, avec le numéro du chapitre."""
    debuts = list(_ENTREE.finditer(journal))
    if not debuts:
        return "Aucun chapitre précédent : c'est le chapitre 1, aucun fait établi."
    lignes = []
    for k, entree in enumerate(debuts):
        fin = debuts[k + 1].start() if k + 1 < len(debuts) else len(journal)
        faits = _FAIT.findall(journal, entree.end(), fin)
        lignes += [f"- Chapitre {entree.group(1)} : {f.strip()}" for f in faits]
    return "\n".join(lignes) or "Aucun fait établi dans le journal."


def _mesures(resultat_mesures: dict) -> str:
    etat = {True: "conforme", False: "NON CONFORME", None: "à juger par l'Analyse"}
    lignes = [f"Indicateur global : {'conforme' if resultat_mesures['conforme'] else 'non conforme'}"]
    for m in resultat_mesures["mesures"]:
        lignes.append(f"- {m['nom']} : {json.dumps(m['valeur'], ensure_ascii=False)} "
                      f"(attendu : {json.dumps(m['attendu'], ensure_ascii=False)}) → {etat[m['conforme']]}")
    return "\n".join(lignes)


def _chapitre(chapitre: dict) -> str:
    """Chapitre lisible, blocs numérotés par leur indice : le modèle cite ces indices."""
    lignes = [f"Titre : {chapitre.get('titre', '')}", "", "Blocs :"]
    lignes += [f"[{i}] {b.get('voix')} : {b.get('texte', '')}" for i, b in enumerate(chapitre.get("blocs") or [])]
    lignes += ["", "Scènes illustrées :"]
    lignes += [f"- après le bloc {s.get('apres_bloc')} : {s.get('description', '')}"
               for s in chapitre.get("scenes_illustrees") or []]
    lignes += ["", "Choix :"]
    lignes += [f"{c.get('id')}) {c.get('texte', '')}" for c in chapitre.get("choix") or []]
    lignes += ["", f"Mémoire : {chapitre.get('memoire', '')}"]
    return neutraliser("\n".join(lignes))


def construire_message(chapitre: dict, fiche: dict, resultat_mesures: dict, demande: str,
                       avis: str | None = None, grille: list[dict] | None = None,
                       seuil: float | None = None) -> str:
    """Message utilisateur de l'Analyse : sections délimitées, toujours dans le même ordre."""
    grille = charger_grille() if grille is None else grille
    seuil = score_min() if seuil is None else seuil
    return "\n\n".join([
        section("grille", _grille(grille, seuil)),
        section("fiche", _fiche(fiche, avis)),
        section("journal", faits_etablis(lire_journal(fiche["id"]))),
        section("demande_enfant", neutraliser(demande) or "(vide)"),
        section("mesures_code", _mesures(resultat_mesures)),
        section("mots_longs", _ligne_mots_longs(chapitre)),
        section("chapitre", _chapitre(chapitre)),
    ])


# --- Lecture et complément de la réponse ----------------------------------------------------------------

def _cle_interdit(texte: str) -> str:
    return " ".join(normaliser_id(texte.replace("’", "'")).split())


def interdits_a_juger(resultat_mesures: dict) -> list[str]:
    """Interdits que mesurer() n'a pas pu chercher (expressions) : l'Analyse doit les juger."""
    return [m["nom"][len("interdit["):-1] for m in resultat_mesures["mesures"]
            if m["nom"].startswith("interdit[") and m["valeur"] == "non_mesurable"]


def _est_nombre(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _criteres(reponse: dict, grille: list[dict], nb_blocs: int, seuil: float) -> list[dict]:
    recus = reponse.get("criteres")
    if not isinstance(recus, list) or not all(isinstance(c, dict) for c in recus):
        raise ErreurAgent("Réponse de l'Analyse invalide : « criteres » doit être une liste d'objets.")
    par_id = {c["id"]: c for c in grille}
    ids_recus = [c.get("id") if isinstance(c.get("id"), str) else repr(c.get("id")) for c in recus]
    inconnus = [i for i in ids_recus if i not in par_id]
    manquants = [i for i in par_id if i not in ids_recus]
    doubles = sorted({i for i in ids_recus if ids_recus.count(i) > 1 and i in par_id})
    if inconnus or manquants or doubles:
        raise ErreurAgent(f"Réponse de l'Analyse invalide : critères manquants {manquants}, "
                          f"inconnus {inconnus}, en double {doubles}.")
    criteres = []
    for regle, recu in ((par_id[i], next(c for c in recus if c["id"] == i)) for i in par_id):
        note, blocs = recu.get("note"), recu.get("blocs", [])
        extrait, correction = recu.get("extrait", ""), recu.get("correction", "")
        if not _est_nombre(note) or not 0 <= note <= 10:
            raise ErreurAgent(f"Réponse de l'Analyse invalide : note de {regle['id']} hors de 0 à 10 ({note!r}).")
        if (not isinstance(blocs, list)
                or not all(isinstance(b, int) and not isinstance(b, bool) and 0 <= b < nb_blocs for b in blocs)):
            raise ErreurAgent(f"Réponse de l'Analyse invalide : blocs de {regle['id']} hors du chapitre ({blocs!r}).")
        if not isinstance(extrait, str) or not isinstance(correction, str):
            raise ErreurAgent(f"Réponse de l'Analyse invalide : extrait ou correction de {regle['id']} non textuels.")
        if note >= seuil:
            statut = "ok"
        else:
            statut = "bloquant" if regle["bloquant"] else "a_corriger"
        criteres.append({"id": regle["id"], "note": note, "statut": statut, "blocs": sorted(set(blocs)),
                         "extrait": extrait.strip(), "correction": correction.strip()})
    return criteres


def _interdits(reponse: dict, attendus: list[str], fiche_interdits: list[str]) -> list[dict]:
    """Jugement des interdits : chaque expression attendue doit être jugée, sinon ErreurAgent.
    Un autre interdit de la fiche jugé en plus est gardé (évocation indirecte que le code ne voit pas) ;
    un interdit absent de la fiche est ignoré."""
    recus = reponse.get("interdits_expressions", [])
    if not isinstance(recus, list) or not all(isinstance(r, dict) for r in recus):
        raise ErreurAgent("Réponse de l'Analyse invalide : « interdits_expressions » doit être une liste d'objets.")
    par_cle = {}
    for r in recus:
        if not isinstance(r.get("interdit"), str) or not isinstance(r.get("present"), bool):
            raise ErreurAgent(f"Réponse de l'Analyse invalide : interdit mal formé ({r!r}).")
        par_cle[_cle_interdit(r["interdit"])] = r
    cles_attendues = {_cle_interdit(a): a for a in attendus}
    manquants = [a for c, a in cles_attendues.items() if c not in par_cle]
    if manquants:
        raise ErreurAgent(f"Réponse de l'Analyse invalide : interdits non jugés {manquants}.")
    retenus = {**cles_attendues, **{_cle_interdit(i): i for i in fiche_interdits
                                    if _cle_interdit(i) in par_cle and _cle_interdit(i) not in cles_attendues}}
    resultat = []
    for cle, interdit in retenus.items():
        r = par_cle[cle]
        extrait = r.get("extrait", "")
        resultat.append({"interdit": interdit, "present": r["present"],
                         "extrait": extrait.strip() if isinstance(extrait, str) else ""})
    return resultat


def _echecs_mesures(resultat_mesures: dict) -> list[dict]:
    # Un mot interdit trouvé en code est un échec bloquant, comme une expression interdite jugée présente
    return [{"nom": m["nom"], "bloquant": m["nom"].startswith("interdit[")}
            for m in resultat_mesures["mesures"] if m["conforme"] is False]


def score_pondere(criteres: list[dict], grille: list[dict]) -> float:
    """Moyenne des notes pondérée par les poids de la grille, arrondie à 0,1."""
    poids = {c["id"]: c["poids"] for c in grille}
    total = sum(poids[c["id"]] for c in criteres)
    return round(sum(c["note"] * poids[c["id"]] for c in criteres) / total, 1)


def verdict(analyse: dict) -> str:
    """bloque : au moins un échec bloquant (critère bloquant sous le seuil, interdit présent ou trouvé en code).
    valide : score ≥ seuil, aucun échec bloquant et aucune mesure en code non conforme.
    a_corriger : tous les autres cas. Un critère mineur sous le seuil ne suffit donc pas à refuser."""
    bloquant = (any(c["statut"] == "bloquant" for c in analyse["criteres"])
                or any(i["present"] for i in analyse["interdits_expressions"])
                or any(e["bloquant"] for e in analyse["echecs_mesures"]))
    if bloquant:
        return "bloque"
    if analyse["score"] >= analyse["seuil"] and not analyse["echecs_mesures"]:
        return "valide"
    return "a_corriger"


def analyser(chapitre: dict, fiche: dict, resultat_mesures: dict, avis: str | None = None,
             *, demande: str) -> tuple[dict, dict]:
    """Analyse pédagogique d'un chapitre du Scénariste, avec les résultats de mesurer() sur ce chapitre.

    Retourne (analyse, mesures de coût). L'analyse contient :
    criteres [{id, note, statut, blocs, extrait, correction}] dans l'ordre de la grille,
    interdits_expressions [{interdit, present, extrait}], synthese,
    echecs_mesures [{nom, bloquant}], score, seuil, verdict.
    Lève ErreurAgent si l'appel échoue ou si un critère ou un interdit à juger manque ou est inconnu.
    """
    grille, seuil = charger_grille(), score_min()
    message = construire_message(chapitre, fiche, resultat_mesures, demande, avis, grille, seuil)
    reponse, cout = appeler_agent("analyse", message)
    if not isinstance(reponse, dict):
        raise ErreurAgent("Réponse de l'Analyse invalide : la sortie n'est pas un objet JSON.")
    criteres = _criteres(reponse, grille, len(chapitre.get("blocs") or []), seuil)
    synthese = reponse.get("synthese", "")
    analyse = {
        "criteres": criteres,
        "interdits_expressions": _interdits(reponse, interdits_a_juger(resultat_mesures),
                                            fiche.get("regles_parents", {}).get("interdits", [])),
        "synthese": synthese.strip() if isinstance(synthese, str) else "",
        "echecs_mesures": _echecs_mesures(resultat_mesures),
        "score": score_pondere(criteres, grille),
        "seuil": seuil,
    }
    analyse["verdict"] = verdict(analyse)
    return analyse, cout


# --- Corrections pour le Scénariste ---------------------------------------------------------------------

def _consigne_mesure(m: dict) -> tuple[int | None, str]:
    """(bloc concerné ou None, consigne chiffrée) pour une mesure non conforme."""
    nom, valeur, attendu = m["nom"], m["valeur"], m["attendu"]
    indice = _INDICE.search(nom)
    if nom.startswith("longueur_replique_enfant["):
        i = int(indice.group(1))
        return i, f"Bloc {i} : réplique de l'enfant de {attendu['max']} mots au plus (actuellement {valeur})."
    if nom == "moyenne_repliques_enfant":
        return None, (f"Répliques de l'enfant : allonger les plus courtes pour une moyenne d'au moins "
                      f"{attendu['min']} mots (actuellement {valeur:g}).")
    if nom == "longueur_totale":
        sens, ecart = ("Allonger", attendu["cible"] - valeur) if valeur < attendu["min"] else \
                      ("Raccourcir", valeur - attendu["cible"])
        return None, (f"{sens} le chapitre d'environ {ecart} mots (actuellement {valeur}, "
                      f"attendu entre {attendu['min']} et {attendu['max']}).")
    if nom == "proches":
        noms = ", ".join(valeur)
        return None, f"Faire apparaître au moins un proche, cité par son nom complet : {noms}."
    if nom.startswith("interdit["):
        interdit = nom[len("interdit["):-1]
        return None, (f"Supprimer toute présence de « {interdit} » (trouvé : {', '.join(valeur)}), "
                      f"y compris dans la mémoire et les descriptions des scènes.")
    if nom in ("nombre_scenes", "nombre_choix"):
        objet = "scènes illustrées" if nom == "nombre_scenes" else "choix"
        return None, f"Fournir exactement {attendu} {objet} (actuellement {valeur})."
    if nom == "renvois_scenes":
        renvois = ", ".join(str(r) for r in valeur)
        return None, (f"Scènes illustrées : apres_bloc doit désigner un des {attendu} "
                      f"(renvois invalides : {renvois}).")
    if nom == "voix":
        return None, f"N'utiliser que les voix parent et enfant (voix inconnues : {', '.join(valeur)})."
    if nom == "repliques_enfant":
        return None, "Ajouter au moins une réplique de l'enfant (voix enfant)."
    return None, (f"Mesure {nom} non conforme : {json.dumps(valeur, ensure_ascii=False)} "
                  f"(attendu : {json.dumps(attendu, ensure_ascii=False)}).")


def corrections_pour_scenariste(resultat_mesures: dict, analyse: dict) -> list[str]:
    """Consignes pour le mode correction du Scénariste, déterministes ; liste vide si le verdict est valide.

    Mesures non conformes traduites en consignes chiffrées, interdits présents, puis corrections des critères
    sous le seuil. Tri : échecs bloquants d'abord, puis par premier bloc concerné (consignes sans bloc
    en dernier), à égalité dans l'ordre mesures, interdits, critères de la grille.
    """
    if verdict(analyse) == "valide":
        return []
    consignes = []  # (bloquant, bloc, texte)
    for m in resultat_mesures["mesures"]:
        if m["conforme"] is False:
            bloc, texte = _consigne_mesure(m)
            consignes.append((m["nom"].startswith("interdit["), bloc, texte))
    for i in analyse["interdits_expressions"]:
        if i["present"]:
            extrait = f" (extrait : « {i['extrait']} »)" if i["extrait"] else ""
            consignes.append((True, None, f"Supprimer toute évocation, même indirecte, "
                                          f"de « {i['interdit']} »{extrait}."))
    for c in analyse["criteres"]:
        if c["statut"] != "ok":
            texte = c["correction"] or (
                f"Critère {c['id']} ({c['note']:g}/10) à améliorer"
                + (f", blocs {', '.join(map(str, c['blocs']))}" if c["blocs"] else "") + ".")
            consignes.append((c["statut"] == "bloquant", c["blocs"][0] if c["blocs"] else None, texte))
    ordre = sorted(range(len(consignes)), key=lambda k: (
        not consignes[k][0], consignes[k][1] if consignes[k][1] is not None else math.inf, k))
    return [consignes[k][2] for k in ordre]


# --- Contrat du chapitre (docs/CHANTIER.md §5) ----------------------------------------------------------

def entree_iteration(n: int, analyse: dict, corrections: list[str]) -> dict:
    """Élément de iterations[] du contrat : {etape, n, score, remarques}."""
    remarques = "\n".join([analyse["synthese"], *(f"- {c}" for c in corrections)]).strip()
    return {"etape": "analyse", "n": n, "score": analyse["score"], "remarques": remarques}


def evaluation(analyse: dict, iterations: int) -> dict:
    """Valeur de evaluation.analyse du contrat : {score, iterations}."""
    return {"score": analyse["score"], "iterations": iterations}
