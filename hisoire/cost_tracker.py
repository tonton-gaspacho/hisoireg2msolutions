from __future__ import annotations

import time
from dataclasses import dataclass, field


# Tarifs indicatifs configurables (EUR par 1M tokens + par image)
DEFAULT_PRICE_INPUT_PER_1M_EUR = 0.15
DEFAULT_PRICE_OUTPUT_PER_1M_EUR = 0.60
DEFAULT_PRICE_PER_IMAGE_EUR = 0.035


@dataclass
class CostTracker:
    start_time: float = field(default_factory=time.perf_counter)
    llm_calls: int = 0
    image_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0

    def record_llm(self, input_tokens: int, output_tokens: int) -> None:
        self.llm_calls += 1
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens

    def record_image(self, count: int = 1) -> None:
        self.image_calls += count

    @property
    def elapsed_sec(self) -> float:
        return round(time.perf_counter() - self.start_time, 2)

    @property
    def cost_eur(self) -> float:
        text_cost = (
            (self.input_tokens / 1_000_000) * DEFAULT_PRICE_INPUT_PER_1M_EUR
            + (self.output_tokens / 1_000_000) * DEFAULT_PRICE_OUTPUT_PER_1M_EUR
        )
        img_cost = self.image_calls * DEFAULT_PRICE_PER_IMAGE_EUR
        return round(text_cost + img_cost, 4)
