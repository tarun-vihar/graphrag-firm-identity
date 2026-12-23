from __future__ import annotations

from .config import Settings
from .models import ResolutionCandidate
from .store import GraphRepository
from .text import similarity


class EntityResolver:
    def __init__(self, graph: GraphRepository, settings: Settings) -> None:
        self.graph, self.settings = graph, settings

    def candidates(self, name: str, identifiers: dict[str, str] | None = None) -> list[ResolutionCandidate]:
        identifiers = identifiers or {}
        result: list[ResolutionCandidate] = []
        for firm in self.graph.firms():
            reasons: list[str] = []
            score = similarity(name, firm.legal_name)
            if any(k in firm.identifiers and firm.identifiers[k] == v for k, v in identifiers.items()):
                score, reasons = 1.0, ["trusted identifier exact match"]
            elif score >= 0.65:
                reasons.append("name token overlap")
            if score < self.settings.review_uncertain_threshold:
                continue
            decision = "match" if score >= self.settings.review_match_threshold else "uncertain"
            result.append(ResolutionCandidate(candidate_id=firm.id, name=firm.legal_name, decision=decision, score=round(score, 4), reasons=reasons))
        return sorted(result, key=lambda item: item.score, reverse=True)
