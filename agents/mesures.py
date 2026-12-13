# Mesures calculées en code, sans LLM : contrôle d'un chapitre du Scénariste avant l'Analyse et le Relecteur
import os
import re
import unicodedata

from commun import normaliser_id

# Crans de calibrage des répliques de l'enfant (docs/CHANTIER.md §4) : (libellé, min, max) en mots.
# Le max s'applique à chaque réplique, le min à leur moyenne (une réplique courte comme « Oui ! » reste admise).
# « CE2 et plus » n'a pas de minimum : la règle ne fixe qu'un plafond de 12 mots.
CRANS = (("CP", 3, 6), ("CE1", 4, 8), ("CE2 et plus", 1, 12))
CRAN_DU_NIVEAU = {"CP": 0, "CE1": 1, "CE2": 2, "CM1": 2, "CM2": 2}
DECALAGE_AVIS = {None: 0, "parfait": 0, "trop_dur": -1, "trop_facile": 1}
VOIX = ("parent", "enfant")
NB_SCENES = NB_CHOIX = 2

DEBIT_DEFAUT = 120        # mots lus par minute à voix haute : hypothèse, voir README
TOLERANCE_DEFAUT = 0.25   # écart relatif admis sur la longueur totale : hypothèse, voir README


def _sans_accents(texte: str) -> str:
    return normaliser_id(texte)  # minuscules, sans accent


def compter_mots(texte: str) -> int:
    """Mots séparés par des espaces et contenant au moins une lettre ou un chiffre :
    la ponctuation isolée ne compte pas, « l'eau » et « peut-être » comptent pour un mot."""
    return sum(1 for jeton in texte.split() if any(c.isalnum() for c in jeton))


def _mots(texte: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", _sans_accents(texte))


def _motif_partie(partie: str) -> str:
    # Pluriel simple : « araignée » trouve « araignées », « caillou » trouve « cailloux » (et inversement)
    racine = partie[:-1] if len(partie) > 3 and partie[-1] in "sx" else partie
    return re.escape(racine) + "[sx]?"


def _motif_interdit(interdit: str) -> str | None:
    """Motif d'un interdit d'un seul mot, trait d'union compris (« loup-garou ») ; None pour une expression."""
    normalise = _sans_accents(interdit).strip()
    if not normalise or re.search(r"\s", normalise):
        return None
    parties = re.findall(r"[a-z0-9]+", normalise)
    if not parties:
        return None
    # Les parties d'un mot composé peuvent être séparées par un trait d'union, une apostrophe ou un espace
    corps = r"[-‐‑'’\s]+".join(_motif_partie(p) for p in parties)
    return rf"(?<![a-z0-9]){corps}(?![a-z0-9])"


def _mesure(nom: str, valeur, attendu, conforme: bool | None) -> dict:
    return {"nom": nom, "valeur": valeur, "attendu": attendu, "conforme": conforme}


def _parametre(nom: str, defaut: float) -> float:
    brut = os.environ.get(nom, "").strip()
    try:
        valeur = float(brut) if brut else defaut
    except ValueError:
        raise ValueError(f"{nom} doit être un nombre dans agents/.env (reçu : {brut!r})") from None
    if valeur < 0 or (nom == "DEBIT_LECTURE_MOTS_MIN" and valeur == 0):
        raise ValueError(f"{nom} doit être positif dans agents/.env (reçu : {brut!r})")
    return valeur


def fourchette_repliques(niveau: str, avis: str | None) -> tuple[str, int, int]:
    """Fourchette (libellé, min, max) du niveau normalisé, décalée d'un cran par l'avis, bornée aux extrémités."""
    if avis not in DECALAGE_AVIS:
        raise ValueError(f"Avis de niveau inconnu : {avis!r} (attendu : parfait, trop_dur, trop_facile)")
    cran = min(max(CRAN_DU_NIVEAU[niveau] + DECALAGE_AVIS[avis], 0), len(CRANS) - 1)
    return CRANS[cran]


def _mesures_repliques(blocs: list[dict], niveau: str, avis: str | None) -> list[dict]:
    libelle, mini, maxi = fourchette_repliques(niveau, avis)
    resultat, longueurs = [], []
    for i, bloc in enumerate(blocs):
        if bloc.get("voix") == "enfant":
            n = compter_mots(bloc.get("texte", ""))
            longueurs.append(n)
            resultat.append(_mesure(f"longueur_replique_enfant[{i}]", n, {"niveau": libelle, "max": maxi}, n <= maxi))
    # Sans réplique, la moyenne n'existe pas : le manque est déjà compté par la mesure repliques_enfant
    moyenne = round(sum(longueurs) / len(longueurs), 1) if longueurs else None
    resultat.append(_mesure("moyenne_repliques_enfant", moyenne, {"niveau": libelle, "min": mini},
                            moyenne >= mini if longueurs else None))
    return resultat


def _calibrage_longueur(fiche: dict) -> dict:
    # Seule source du calcul de longueur : longueur_cible() pour le Scénariste, la mesure longueur_totale pour le contrôle
    minutes = fiche["regles_parents"]["duree_lecture_minutes"]
    debit = _parametre("DEBIT_LECTURE_MOTS_MIN", DEBIT_DEFAUT)
    tolerance = _parametre("TOLERANCE_LONGUEUR", TOLERANCE_DEFAUT)
    cible = minutes * debit
    return {"minutes": minutes, "debit_mots_min": debit, "tolerance": tolerance, "cible": round(cible),
            "min": round(cible * (1 - tolerance)), "max": round(cible * (1 + tolerance))}


def longueur_cible(fiche: dict) -> tuple[int, int, int]:
    """(minimum, cible, maximum) en mots lus à voix haute, d'après la durée de lecture de la fiche,
    le débit et la tolérance de .env : exactement les bornes de la mesure longueur_totale."""
    c = _calibrage_longueur(fiche)
    return c["min"], c["cible"], c["max"]


def _mesure_longueur(texte_lu: str, fiche: dict) -> dict:
    attendu = _calibrage_longueur(fiche)
    n = compter_mots(texte_lu)
    return _mesure("longueur_totale", n, attendu, attendu["min"] <= n <= attendu["max"])


def _mesure_proches(texte_lu: str, proches: list[dict]) -> dict:
    mots = " ".join(_mots(texte_lu))
    presence = {}
    for proche in proches:
        nom_mots = " ".join(_mots(proche["name"]))
        presence[proche["name"]] = bool(nom_mots) and re.search(rf"\b{nom_mots}\b", mots) is not None
    return _mesure("proches", presence, "au moins un proche présent", any(presence.values()))


def _mesures_interdits(texte_complet: str, interdits: list[str]) -> list[dict]:
    texte = _sans_accents(texte_complet)
    resultat = []
    for interdit in interdits:
        nom = f"interdit[{interdit}]"
        motif = _motif_interdit(interdit)
        if motif is None:
            # Expression (« perte d'un parent ») : jugée par l'Analyse, jamais comptée comme non-conformité
            resultat.append(_mesure(nom, "non_mesurable", "absent, à juger par l'Analyse", None))
            continue
        trouves = sorted(set(re.findall(motif, texte)))
        resultat.append(_mesure(nom, trouves, "absent", not trouves))
    return resultat


def _mesures_structure(chapitre: dict) -> list[dict]:
    blocs = chapitre.get("blocs") or []
    scenes = chapitre.get("scenes_illustrees") or []
    choix = chapitre.get("choix") or []
    renvois = [s.get("apres_bloc") for s in scenes]
    renvois_invalides = [r for r in renvois
                         if not isinstance(r, int) or isinstance(r, bool) or not 0 <= r < len(blocs)]
    voix_inconnues = sorted({str(b.get("voix")) for b in blocs} - set(VOIX))
    nb_enfant = sum(1 for b in blocs if b.get("voix") == "enfant")
    return [
        _mesure("nombre_scenes", len(scenes), NB_SCENES, len(scenes) == NB_SCENES),
        _mesure("nombre_choix", len(choix), NB_CHOIX, len(choix) == NB_CHOIX),
        _mesure("renvois_scenes", renvois_invalides, f"blocs existants (0 à {len(blocs) - 1})",
                not renvois_invalides),
        _mesure("voix", voix_inconnues, list(VOIX), not voix_inconnues),
        _mesure("repliques_enfant", nb_enfant, "au moins 1", nb_enfant >= 1),
    ]


def mesurer(chapitre: dict, fiche: dict, avis: str | None = None) -> dict:
    """Contrôle un chapitre (sortie brute du Scénariste) avec la fiche fusionnée de fiches.py et l'avis de niveau.

    Retourne {"conforme": bool, "mesures": [{nom, valeur, attendu, conforme}]}.
    conforme vaut None pour ce qui n'est pas mesurable en code : ignoré par l'indicateur global.
    """
    blocs = chapitre.get("blocs") or []
    regles = fiche.get("regles_parents", {})
    textes_lus = [chapitre.get("titre", ""), *(b.get("texte", "") for b in blocs),
                  *(c.get("texte", "") for c in chapitre.get("choix") or [])]
    texte_lu = "\n".join(textes_lus)
    texte_complet = "\n".join([texte_lu, chapitre.get("memoire", ""),
                               *(s.get("description", "") for s in chapitre.get("scenes_illustrees") or [])])

    mesures = [
        *_mesures_structure(chapitre),
        *_mesures_repliques(blocs, fiche["niveau"], avis),
        _mesure_longueur(texte_lu, fiche),
        _mesure_proches(texte_lu, fiche.get("supporting_characters", [])),
        *_mesures_interdits(texte_complet, regles.get("interdits", [])),
    ]
    return {"conforme": all(m["conforme"] is not False for m in mesures), "mesures": mesures}
