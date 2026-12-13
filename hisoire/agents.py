from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from hisoire.cost_tracker import CostTracker
from hisoire.models import (
    ChapterDraft,
    Enigma,
    HeroProfile,
    IllustrationSpec,
    ReviewDetails,
    ReviewResult,
    StorySituation,
    VoiceBlock,
)

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


def load_prompt(filename: str) -> str:
    return (PROMPTS_DIR / filename).read_text(encoding="utf-8")


class LLMClient:
    """Client unifié compatible OpenAI (OpenAI, Mistral, Groq, OpenRouter, etc.) avec mode mock."""

    def __init__(self, tracker: CostTracker) -> None:
        self.tracker = tracker
        self.api_key = os.getenv("OPENAI_API_KEY", "").strip()
        self.base_url = os.getenv("OPENAI_BASE_URL", "").strip() or None
        self.model = os.getenv("HISOIRE_MODEL", "gpt-4o-mini").strip()
        self._client = None

        if self.api_key:
            from openai import OpenAI

            self._client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    @property
    def is_mock(self) -> bool:
        return self._client is None

    def call_json(self, system_prompt: str, user_payload: dict[str, Any]) -> dict[str, Any]:
        if self._client is None:
            raise RuntimeError("OPENAI_API_KEY manquant : utilisez le mode mock ou configurez .env.")

        response = self._client.chat.completions.create(
            model=self.model,
            response_format={"type": "json_object"},
            temperature=0.7,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False, indent=2)},
            ],
        )
        usage = response.usage
        if usage:
            self.tracker.record_llm(usage.prompt_tokens or 0, usage.completion_tokens or 0)
        else:
            self.tracker.record_llm(800, 400)

        content = response.choices[0].message.content or "{}"
        return json.loads(content)


def run_agents_pipeline(
    client: LLMClient,
    hero: HeroProfile,
    situation: StorySituation,
    iteration: int,
    previous_feedback: str | None = None,
) -> tuple[ChapterDraft, ReviewResult]:
    """Exécute les 5 agents (Scénariste -> Rédacteur -> Adaptateur -> Dessinateur -> Relecteur)."""
    if client.is_mock:
        return _mock_pipeline(client.tracker, hero, situation, iteration, previous_feedback)

    base_context = {
        "hero": hero.model_dump(),
        "situation": situation.model_dump(),
        "iteration": iteration,
        "remarques_relecteur": previous_feedback or "Aucune.",
    }

    # 1. Scénariste
    scenario = client.call_json(load_prompt("01_scenariste.md"), base_context)

    # 2. Rédacteur
    redaction = client.call_json(
        load_prompt("02_redacteur.md"),
        {**base_context, "scenario": scenario},
    )

    # 3. Adaptateur de niveau
    adapte = client.call_json(
        load_prompt("03_adaptateur.md"),
        {**base_context, "redaction": redaction},
    )

    # 4. Dessinateur (prompts cohérents + character sheet)
    visuels = client.call_json(
        load_prompt("04_dessinateur.md"),
        {
            "hero": hero.model_dump(),
            "indications_illustrations": adapte.get("indications_illustrations", []),
        },
    )

    draft = ChapterDraft(
        titre_chapitre=adapte["titre_chapitre"],
        accroche=adapte["accroche"],
        blocs=[VoiceBlock(**b) for b in adapte["blocs"]],
        choix_suivants=scenario["choix_suivants"][:2],
        enigme_papier=Enigma(**scenario["enigme_papier"]),
        sujet_dessin_enfant=scenario.get(
            "sujet_dessin_enfant",
            "Dessine le décor mystérieux que ton héros va découvrir au prochain épisode !",
        ),
        nouveau_resume=scenario["nouveau_resume"],
        character_sheet_prompt=visuels["character_sheet_prompt"],
        illustrations=[IllustrationSpec(**ill) for ill in visuels["illustrations"]],
    )

    # 5. Relecteur
    review_raw = client.call_json(
        load_prompt("05_relecteur.md"),
        {
            "hero": hero.model_dump(),
            "situation": situation.model_dump(),
            "chapitre_genere": draft.model_dump(),
        },
    )
    review = ReviewResult(**review_raw)
    return draft, review


def _mock_pipeline(
    tracker: CostTracker,
    hero: HeroProfile,
    situation: StorySituation,
    iteration: int,
    previous_feedback: str | None,
) -> tuple[ChapterDraft, ReviewResult]:
    """Simulation réaliste sans clé API pour tester la boucle, le score et le rendu A4."""
    for _ in range(5):
        tracker.record_llm(950, 420)

    choix = situation.choix_enfant or "Début de l'aventure"
    proche = hero.proches[0] if hero.proches else "son ami fidèle"

    draft = ChapterDraft(
        titre_chapitre=f"Chapitre {situation.chapitre_cible} : Le secret de {hero.univers.lower()}",
        accroche=f"« Attention {hero.prenom}, ça bouge juste devant nous ! »",
        blocs=[
            VoiceBlock(
                voix="PARENT",
                texte=f"Suite à ton choix ({choix}), {hero.prenom} avance prudemment avec {proche}. "
                f"Dans l'univers {hero.univers.lower()}, chaque ombre semble cacher un indice.",
            ),
            VoiceBlock(
                voix="ENFANT",
                texte=f"« Regarde ! J'ai trouvé une piste ! »",
            ),
            VoiceBlock(
                voix="PARENT",
                texte=f"Soudain, un bruit mystérieux résonne derrière la porte. {proche} retient son souffle.",
            ),
            VoiceBlock(
                voix="ENFANT",
                texte="« On ouvre ensemble ? Un, deux, trois ! »",
            ),
        ],
        choix_suivants=[
            "Entrer discrètement dans la salle secrète.",
            f"Demander de l'aide à {proche} avant d'avancer.",
        ],
        enigme_papier=Enigma(
            consigne="Décode le mot secret en prenant la 1ère lettre de chaque mot : Lune - Étoile - Ours.",
            indice="Assemble les 3 majuscules !",
            solution="LÉO",
        ),
        sujet_dessin_enfant=f"Dessine le paysage secret que {hero.prenom} va explorer après avoir ouvert la porte !",
        nouveau_resume=(
            f"{situation.resume_precedent} "
            f"Au chapitre {situation.chapitre_cible}, {hero.prenom} a suivi '{choix}' avec {proche} "
            "et a découvert une porte mystérieuse."
        ).strip(),
        character_sheet_prompt=(
            f"{hero.style_graphique} character sheet of {hero.prenom}, {hero.age}yo child, "
            f"{hero.apparence}, neutral background, consistent design"
        ),
        illustrations=[
            IllustrationSpec(
                legende_fr=f"{hero.prenom} découvre l'indice avec {proche}.",
                image_prompt_en=f"{hero.style_graphique}, {hero.apparence}, discovering a glowing clue, {hero.univers} setting",
            ),
            IllustrationSpec(
                legende_fr=f"Devant la porte mystérieuse...",
                image_prompt_en=f"{hero.style_graphique}, {hero.apparence}, standing in front of a mysterious door, suspenseful lighting",
            ),
        ],
    )

    # Simule une convergence de score : itération 1 = 74/100, itération 2+ = 88/100
    if iteration == 1:
        review = ReviewResult(
            score_total=74,
            details=ReviewDetails(
                envie_de_lire=18,
                coherence_histoire=20,
                niveau_lecture=14,
                coherence_visuelle=11,
                securite_ton=11,
            ),
            statut="A_CORRIGER",
            agents_a_relancer=["redacteur", "adaptateur"],
            remarques="Renforcer le cliffhanger final et raccourcir la deuxième réplique enfant.",
        )
    else:
        review = ReviewResult(
            score_total=88,
            details=ReviewDetails(
                envie_de_lire=22,
                coherence_histoire=23,
                niveau_lecture=18,
                coherence_visuelle=13,
                securite_ton=12,
            ),
            statut="VALIDE",
            agents_a_relancer=[],
            remarques="Chapitre rythmé, répliques adaptées au niveau et choix respecté.",
        )
    return draft, review
