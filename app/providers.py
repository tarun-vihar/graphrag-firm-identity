from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol


class EmbeddingProvider(Protocol):
    model_name: str

    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


class LLMProvider(Protocol):
    model_name: str

    def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, object]: ...


class DeterministicEmbeddingProvider:
    """Stable hash embeddings for offline tests; replace with a model adapter in production."""

    model_name = "deterministic-hash-v1"

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            values = [0.0] * 8
            for index, char in enumerate(text.casefold()):
                values[index % len(values)] += (ord(char) % 31) / 31
            norm = max(sum(value * value for value in values) ** 0.5, 1e-9)
            vectors.append([round(value / norm, 6) for value in values])
        return vectors
