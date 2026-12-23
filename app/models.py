from __future__ import annotations

from datetime import date, datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class RelationshipType(StrEnum):
    HAS_ALIAS = "HAS_ALIAS"
    SUBSIDIARY_OF = "SUBSIDIARY_OF"
    ACQUIRED_BY = "ACQUIRED_BY"
    REGISTERED_IN = "REGISTERED_IN"
    LED_BY = "LED_BY"
    MENTIONED_IN = "MENTIONED_IN"


class Node(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID = Field(default_factory=uuid4)
    label: str
    properties: dict[str, Any] = Field(default_factory=dict)


class Firm(Node):
    label: str = "Firm"
    legal_name: str
    normalized_name: str
    identifiers: dict[str, str] = Field(default_factory=dict)
    status: str = "active"
    confidence: float = 1.0


class Alias(Node):
    label: str = "Alias"
    value: str
    normalized_value: str
    kind: str = "other"
    confidence: float = 1.0


class Jurisdiction(Node):
    label: str = "Jurisdiction"
    name: str
    code: str


class Person(Node):
    label: str = "Executive"
    name: str
    role: str = "Executive"


class DocumentChunk(Node):
    label: str = "DocumentChunk"
    document_id: str
    source_uri: str
    text: str
    content_hash: str
    publisher: str | None = None
    published_at: date | None = None
    section: str | None = None
    start_offset: int = 0
    end_offset: int = 0
    embedding: list[float] | None = None


class Provenance(BaseModel):
    source_uri: str
    document_id: str
    chunk_id: UUID
    evidence: str
    extraction_run: str
    model: str = "deterministic"


class Relationship(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    type: RelationshipType
    source_id: UUID
    target_id: UUID
    confidence: float = Field(ge=0, le=1)
    provenance: list[Provenance] = Field(default_factory=list)
    observed_at: datetime = Field(default_factory=utc_now)
    valid_from: date | None = None
    valid_to: date | None = None
    review_status: str = "accepted"
    properties: dict[str, Any] = Field(default_factory=dict)

    def valid_at(self, as_of: date | None) -> bool:
        if as_of is None:
            return True
        return (self.valid_from is None or self.valid_from <= as_of) and (
            self.valid_to is None or as_of <= self.valid_to
        )


class ExtractedEntity(BaseModel):
    kind: str
    name: str
    identifiers: dict[str, str] = Field(default_factory=dict)
    evidence: str
    confidence: float = Field(ge=0, le=1)


class ExtractedRelationship(BaseModel):
    type: RelationshipType
    source_name: str
    target_name: str
    evidence: str
    confidence: float = Field(ge=0, le=1)
    valid_from: date | None = None
    valid_to: date | None = None
    properties: dict[str, Any] = Field(default_factory=dict)


class ExtractionResult(BaseModel):
    entities: list[ExtractedEntity] = Field(default_factory=list)
    relationships: list[ExtractedRelationship] = Field(default_factory=list)
    model: str = "deterministic"
    extraction_run: str


class IngestionRequest(BaseModel):
    document_id: str
    source_uri: str
    text: str = Field(min_length=1, max_length=1_000_000)
    publisher: str | None = None
    published_at: date | None = None


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2_000)
    as_of: date | None = None
    top_k: int = Field(default=5, ge=1, le=20)
    max_hops: int = Field(default=5, ge=1, le=10)


class Citation(BaseModel):
    chunk_id: UUID
    source_uri: str
    evidence: str


class QueryResponse(BaseModel):
    answer: str
    route: str
    entity_ids: list[UUID]
    paths: list[list[UUID]] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    confidence: float
    cache_hit: bool = False
    unsupported: bool = False
    latency_ms: float


class ResolutionCandidate(BaseModel):
    candidate_id: UUID
    name: str
    decision: str
    score: float
    reasons: list[str]


class ReviewRequest(BaseModel):
    source_id: UUID
    candidate_id: UUID
    decision: str = Field(pattern="^(approve|reject|split)$")
    reviewer: str = "local-user"
    notes: str = ""
