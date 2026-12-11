"""Run settings. Everything can be set from the CLI or environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

DEFAULT_MODELS = {
    "hf-local": "Qwen/Qwen2.5-1.5B-Instruct",
    "anthropic": "claude-opus-5-5",
    "openai": "gpt-5-mini",
    "gemini": "gemini-2.5-flash",
    "extractive": "",
}


@dataclass
class Settings:
    # LLM used by the Planner and Writer agents. Swappable.
    llm_provider: str = field(default_factory=lambda: os.getenv("VERIMED_LLM_PROVIDER", "hf-local"))
    llm_model: str = field(default_factory=lambda: os.getenv("VERIMED_LLM_MODEL", ""))
    # NLI model used by the Verifier agent. Always local and free.
    nli_model: str = field(
        default_factory=lambda: os.getenv(
            "VERIMED_NLI_MODEL", "MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli"
        )
    )
    papers_per_query: int = 5
    max_subquestions: int = 3
    # Verifier decision thresholds (tuned on the SciFact train split, see eval/).
    support_threshold: float = 0.45
    contradict_threshold: float = 0.95
    # Re-citing a claim to a different source needs stronger support.
    reattribute_threshold: float = 0.7
    # Abstain when fewer than this many claims survive verification.
    min_supported_claims: int = 1

    def resolved_model(self) -> str:
        return self.llm_model or DEFAULT_MODELS.get(self.llm_provider, "")
