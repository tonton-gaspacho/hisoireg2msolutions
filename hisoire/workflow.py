from __future__ import annotations

from hisoire.agents import LLMClient, run_agents_pipeline
from hisoire.cost_tracker import CostTracker
from hisoire.models import (
    GenerationOutput,
    HeroProfile,
    IterationRecord,
    StorySituation,
)


def generate_chapter(
    hero: HeroProfile,
    situation: StorySituation,
    min_score: int = 80,
    max_iterations: int = 3,
) -> GenerationOutput:
    """Boucle jusqu'à atteindre `min_score` ou `max_iterations`, sans jamais échouer."""
    total_tracker = CostTracker()
    client = LLMClient(total_tracker)

    iterations: list[IterationRecord] = []
    previous_feedback: str | None = None
    best_record: IterationRecord | None = None

    for i in range(1, max_iterations + 1):
        iter_tracker = CostTracker()
        client.tracker = iter_tracker

        draft, review = run_agents_pipeline(
            client=client,
            hero=hero,
            situation=situation,
            iteration=i,
            previous_feedback=previous_feedback,
        )

        # Cumule dans le tracker global
        total_tracker.llm_calls += iter_tracker.llm_calls
        total_tracker.image_calls += iter_tracker.image_calls
        total_tracker.input_tokens += iter_tracker.input_tokens
        total_tracker.output_tokens += iter_tracker.output_tokens

        record = IterationRecord(
            iteration=i,
            draft=draft,
            review=review,
            cost_eur=iter_tracker.cost_eur,
            duration_sec=iter_tracker.elapsed_sec,
            llm_calls=iter_tracker.llm_calls,
        )
        iterations.append(record)

        if best_record is None or review.score_total > best_record.review.score_total:
            best_record = record

        if review.score_total >= min_score and review.statut == "VALIDE":
            break

        previous_feedback = review.remarques

    assert best_record is not None
    return GenerationOutput(
        hero=hero,
        situation=situation,
        best_draft=best_record.draft,
        best_review=best_record.review,
        iterations=iterations,
        total_cost_eur=total_tracker.cost_eur,
        total_duration_sec=total_tracker.elapsed_sec,
        total_llm_calls=total_tracker.llm_calls,
        reached_threshold=best_record.review.score_total >= min_score,
    )
