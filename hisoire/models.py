from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class HeroProfile(BaseModel):
    id: str
    prenom: str
    age: int
    classe: str
    niveau_lecture: str
    apparence: str
    caractere: str
    univers: str
    style_graphique: str
    proches: list[str]
    gouts_enfant: str = ""
    valeurs_parent: str = ""


class StorySituation(BaseModel):
    id: str
    hero_id: str
    chapitre_cible: int
    resume_precedent: str = ""
    options_proposees: list[str] = Field(default_factory=list)
    choix_enfant: str = ""
    avis_precedent: str = ""
    avis_parent: str = ""
    vocal_enfant_texte: str = ""
    vocal_enfant_path: str | None = None
    dessin_enfant_path: str | None = None
    deadline_reponse: str = "Mercredi 18h00 (auto-génération si dépassée)"


class VoiceBlock(BaseModel):
    voix: Literal["PARENT", "ENFANT"]
    texte: str


class Enigma(BaseModel):
    consigne: str
    indice: str
    solution: str


class IllustrationSpec(BaseModel):
    legende_fr: str
    image_prompt_en: str
    image_path: str | None = None


class ReviewDetails(BaseModel):
    envie_de_lire: int = Field(ge=0, le=25)
    coherence_histoire: int = Field(ge=0, le=25)
    niveau_lecture: int = Field(ge=0, le=20)
    coherence_visuelle: int = Field(ge=0, le=15)
    securite_ton: int = Field(ge=0, le=15)


class ReviewResult(BaseModel):
    score_total: int = Field(ge=0, le=100)
    details: ReviewDetails
    statut: Literal["VALIDE", "A_CORRIGER"]
    agents_a_relancer: list[str] = Field(default_factory=list)
    remarques: str


class ChapterDraft(BaseModel):
    titre_chapitre: str
    accroche: str
    blocs: list[VoiceBlock]
    choix_suivants: list[str]
    enigme_papier: Enigma
    sujet_dessin_enfant: str = "Dessine le lieu où ton héros va arriver au prochain chapitre !"
    nouveau_resume: str
    character_sheet_prompt: str
    illustrations: list[IllustrationSpec]


class IterationRecord(BaseModel):
    iteration: int
    draft: ChapterDraft
    review: ReviewResult
    cost_eur: float
    duration_sec: float
    llm_calls: int


class GenerationOutput(BaseModel):
    hero: HeroProfile
    situation: StorySituation
    best_draft: ChapterDraft
    best_review: ReviewResult
    iterations: list[IterationRecord]
    total_cost_eur: float
    total_duration_sec: float
    total_llm_calls: int
    reached_threshold: bool
