from __future__ import annotations

import re
from uuid import uuid4

from .models import (
    DocumentChunk,
    ExtractedEntity,
    ExtractedRelationship,
    ExtractionResult,
    RelationshipType,
)


class DeterministicExtractor:
    """Offline-safe extractor used by local development and tests.

    Production providers implement the same contract and return validated JSON.
    """

    def extract(self, chunk: DocumentChunk) -> ExtractionResult:
        entities: list[ExtractedEntity] = []
        known: dict[str, str] = {}
        for match in re.finditer(r"\b([A-Z][A-Za-z0-9&.'-]*(?:\s+[A-Z][A-Za-z0-9&.'-]*){0,5})\b", chunk.text):
            name = match.group(1).strip(".,")
            if name.lower() in {"the", "this", "company", "board", "section"} or len(name) < 3:
                continue
            if name not in known:
                known[name] = name
                entities.append(
                    ExtractedEntity(kind="Firm", name=name, evidence=match.group(0), confidence=0.70)
                )
        relationships: list[ExtractedRelationship] = []
        patterns = [
            (r"(.+?) is a subsidiary of (.+?)(?:\.|$)", RelationshipType.SUBSIDIARY_OF),
            (r"(.+?) owns (.+?)(?:\.|$)", RelationshipType.SUBSIDIARY_OF),
            (r"(.+?) acquired (.+?)(?:\.|$)", RelationshipType.ACQUIRED_BY),
            (r"(.+?) was formerly called (.+?)(?:\.|$)", RelationshipType.HAS_ALIAS),
            (r"(.+?) is registered in (.+?)(?:\.|$)", RelationshipType.REGISTERED_IN),
            (r"(.+?) is led by (.+?)(?:\.|$)", RelationshipType.LED_BY),
        ]
        for pattern, relation in patterns:
            for match in re.finditer(pattern, chunk.text, re.IGNORECASE):
                relationships.append(
                    ExtractedRelationship(
                        type=relation,
                        source_name=match.group(1).strip(),
                        target_name=match.group(2).strip(),
                        evidence=match.group(0),
                        confidence=0.80,
                    )
                )
        return ExtractionResult(entities=entities, relationships=relationships, extraction_run=str(uuid4()))
