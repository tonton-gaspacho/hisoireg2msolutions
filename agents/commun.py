# Code partagé : chemins, identifiants normalisés, appel d'un agent texte avec sortie JSON et mesures de coût
import json
import os
import time
import unicodedata
from pathlib import Path

import anthropic
from dotenv import load_dotenv

BASE = Path(__file__).parent          # = Hackathon/agents, quel que soit le dossier courant
load_dotenv(BASE / ".env")

MAX_TOKENS_DEFAUT = 32000             # plafond réflexion + réponse ; diffusé, donc sans la limite du SDK (21 333 en non diffusé)
EFFORTS = ("low", "medium", "high", "xhigh", "max")
CONSIGNE_RELANCE = (
    "Ta réponse précédente n'était pas un JSON valide ({erreur}). "
    "Renvoie uniquement le JSON demandé, sans texte autour."
)

_client: anthropic.Anthropic | None = None


class ErreurAgent(RuntimeError):
    """Appel d'agent impossible ou inexploitable (configuration, refus, réponse tronquée, JSON invalide).

    mesures : mesures de l'appel au moment de l'échec (jetons déjà consommés), ou None avant tout appel.
    """

    def __init__(self, message: str, mesures: dict | None = None):
        super().__init__(message)
        self.mesures = mesures


def normaliser_id(prenom: str) -> str:
    """Identifiant unique d'un prénom pour les routes, les fichiers et le journal : « Inès » → « ines »."""
    decompose = unicodedata.normalize("NFKD", prenom.strip())
    return "".join(c for c in decompose if not unicodedata.combining(c)).lower()


def neutraliser(texte: str) -> str:
    """Remplace les chevrons par ‹ › : un texte transmis à un agent (demande dictée, chapitre)
    ne peut ni fermer sa section du message ni en ouvrir une autre."""
    return texte.replace("<", "‹").replace(">", "›")


def section(nom: str, contenu: str) -> str:
    """Section délimitée d'un message d'agent : <nom>, contenu, </nom>."""
    return f"<{nom}>\n{contenu.strip()}\n</{nom}>"


def _client_api() -> anthropic.Anthropic:
    # Créé au premier appel : l'API démarre même sans clé, seuls les appels aux agents en ont besoin
    global _client
    if _client is None:
        _client = anthropic.Anthropic()
    return _client


def _modele(nom: str) -> str:
    """Modèle de l'agent : MODELE_<AGENT> s'il est renseigné (ex. MODELE_SCENARISTE), sinon MODELE_TEXTE."""
    dedie = os.environ.get(f"MODELE_{normaliser_id(nom).upper()}", "").strip()
    if dedie:
        return dedie
    modele = os.environ.get("MODELE_TEXTE", "").strip()
    if not modele:
        raise ErreurAgent("MODELE_TEXTE est absent ou vide dans agents/.env : renseignez l'identifiant du modèle texte.")
    return modele


def _effort(nom: str) -> str | None:
    """Niveau d'effort de l'agent : EFFORT_<AGENT> s'il est renseigné (ex. EFFORT_SCENARISTE), sinon None :
    le paramètre n'est pas envoyé et le défaut du modèle s'applique."""
    cle = f"EFFORT_{normaliser_id(nom).upper()}"
    effort = os.environ.get(cle, "").strip().lower()
    if effort and effort not in EFFORTS:
        raise ErreurAgent(f"{cle} invalide ({effort!r}) dans agents/.env : valeurs possibles {', '.join(EFFORTS)}, ou vide.")
    return effort or None


def _texte_reponse(rep, mesures: dict) -> str:
    # La réponse est une liste de blocs (texte, réflexion…) : on ne garde que le texte
    if rep.stop_reason == "refusal":
        raise ErreurAgent("Le modèle a refusé de répondre.", mesures)
    if rep.stop_reason == "max_tokens":
        raise ErreurAgent(f"Réponse tronquée : max_tokens atteint après {mesures['tokens_sortie']} jetons "
                          f"de sortie ({mesures['appels']} appel(s)).", mesures)
    return "".join(b.text for b in rep.content if b.type == "text").strip()


def _lire_json(texte: str) -> dict:
    texte = texte.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        return json.loads(texte)
    except json.JSONDecodeError:
        debut, fin = texte.find("{"), texte.rfind("}")
        if debut == -1 or fin <= debut:
            raise
        return json.loads(texte[debut:fin + 1])


def appeler_agent(nom: str, message: str | list[dict],
                  max_tokens: int = MAX_TOKENS_DEFAUT) -> tuple[dict, dict]:
    """Appelle l'agent dont le prompt système est prompts/<nom>.md, avec le modèle de _modele(nom)
    et l'effort de _effort(nom). L'appel est diffusé (streaming) pour que max_tokens puisse dépasser
    la limite des requêtes non diffusées du SDK ; seul le message final est lu.

    message : texte, ou liste de blocs de contenu (texte, image…) pour les agents qui reçoivent des images.
    Un JSON invalide est relancé une seule fois ; la relance est comptée dans les mesures.
    Retourne (sortie JSON, mesures pour le coût). Toute ErreurAgent levée après un appel porte les mesures.
    """
    modele = _modele(nom)
    options = {"output_config": {"effort": effort}} if (effort := _effort(nom)) else {}
    systeme = (BASE / "prompts" / f"{nom}.md").read_text(encoding="utf-8")
    messages: list[dict] = [{"role": "user", "content": message}]
    mesures = {"agent": nom, "modele": modele, "effort": effort, "appels": 0, "relances_json": 0,
               "tokens_entree": 0, "tokens_sortie": 0, "duree_s": 0.0}
    debut = time.time()
    try:
        for tentative in range(2):
            with _client_api().messages.stream(model=modele, max_tokens=max_tokens, system=systeme,
                                               messages=messages, **options) as flux:
                rep = flux.get_final_message()
            mesures["appels"] += 1
            mesures["tokens_entree"] += rep.usage.input_tokens
            mesures["tokens_sortie"] += rep.usage.output_tokens
            texte = _texte_reponse(rep, mesures)
            try:
                return _lire_json(texte), mesures
            except json.JSONDecodeError as e:
                if tentative == 1:
                    raise ErreurAgent(f"JSON invalide après une relance : {e}", mesures) from e
                mesures["relances_json"] += 1
                messages += [{"role": "assistant", "content": texte or "(réponse vide)"},
                             {"role": "user", "content": CONSIGNE_RELANCE.format(erreur=e)}]
    finally:
        mesures["duree_s"] = round(time.time() - debut, 1)
    raise AssertionError("inatteignable")
