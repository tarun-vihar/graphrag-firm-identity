from __future__ import annotations

from datetime import date, datetime, timezone
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException

from .chunking import StructureAwareChunker
from .config import get_settings
from .extraction import DeterministicExtractor
from .models import (
    Alias,
    Firm,
    IngestionRequest,
    Jurisdiction,
    Node,
    Person,
    Provenance,
    QueryRequest,
    QueryResponse,
    Relationship,
    RelationshipType,
    ResolutionCandidate,
    ReviewRequest,
)
from .resolution import EntityResolver
from .retrieval import HybridRetriever
from .store import GraphRepository
from .text import normalize_text

app = FastAPI(title="GraphRAG for Firm Identity", version="0.1.0")
settings = get_settings()
graph = GraphRepository()
chunker = StructureAwareChunker(settings.max_chunk_tokens)
extractor = DeterministicExtractor()
resolver = EntityResolver(graph, settings)
retriever = HybridRetriever(graph)
jobs: dict[str, dict[str, object]] = {}
reviews: list[dict[str, object]] = []


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/readyz")
def readyz() -> dict[str, object]:
    return {"status": "ready", "graph_backend": settings.graph_backend, "vector_backend": settings.vector_backend}


@app.post("/v1/ingestion/jobs")
def ingest(request: IngestionRequest) -> dict[str, object]:
    job_id = str(uuid4())
    jobs[job_id] = {"status": "running", "document_id": request.document_id}
    chunks = chunker.chunk(request)
    for chunk in chunks:
        graph.upsert_node(chunk)
        result = extractor.extract(chunk)
        firms: dict[str, Firm] = {}
        for entity in result.entities:
            normalized = normalize_text(entity.name)
            if len(normalized) < 3:
                continue
            firm = next((item for item in graph.firms() if item.normalized_name == normalized), None)
            if firm is None:
                firm = Firm(legal_name=entity.name, normalized_name=normalized, identifiers=entity.identifiers, confidence=entity.confidence, properties={"legal_name": entity.name})
                graph.upsert_node(firm)
            firms[entity.name] = firm
            graph.add_relationship(Relationship(type=RelationshipType.MENTIONED_IN, source_id=firm.id, target_id=chunk.id, confidence=entity.confidence, provenance=[Provenance(source_uri=chunk.source_uri, document_id=chunk.document_id, chunk_id=chunk.id, evidence=entity.evidence, extraction_run=result.extraction_run)]))
        for item in result.relationships:
            source = firms.get(item.source_name)
            target: Node | None = firms.get(item.target_name)
            if source and item.type == RelationshipType.HAS_ALIAS:
                target = Alias(
                    value=item.target_name,
                    normalized_value=normalize_text(item.target_name),
                    kind="former_name",
                    confidence=item.confidence,
                )
                graph.upsert_node(target)
            elif source and item.type == RelationshipType.REGISTERED_IN:
                target = Jurisdiction(
                    name=item.target_name,
                    code=normalize_text(item.target_name).replace(" ", "-").upper(),
                )
                graph.upsert_node(target)
            elif source and item.type == RelationshipType.LED_BY:
                target = Person(name=item.target_name, role="Executive")
                graph.upsert_node(target)
            if source and target:
                graph.add_relationship(Relationship(type=item.type, source_id=source.id, target_id=target.id, confidence=item.confidence, valid_from=item.valid_from, valid_to=item.valid_to, properties=item.properties, provenance=[Provenance(source_uri=chunk.source_uri, document_id=chunk.document_id, chunk_id=chunk.id, evidence=item.evidence, extraction_run=result.extraction_run)]))
    jobs[job_id] = {"status": "completed", "document_id": request.document_id, "chunks": len(chunks), "completed_at": datetime.now(timezone.utc).isoformat()}
    return {"job_id": job_id, **jobs[job_id]}


@app.get("/v1/ingestion/jobs/{job_id}")
def get_job(job_id: str) -> dict[str, object]:
    if job_id not in jobs:
        raise HTTPException(404, "ingestion job not found")
    return {"job_id": job_id, **jobs[job_id]}


@app.post("/v1/entity-resolution/candidates")
def candidates(
    name: str, identifier_type: str | None = None, identifier: str | None = None
) -> list[ResolutionCandidate]:
    return resolver.candidates(name, {identifier_type: identifier} if identifier_type and identifier else {})


@app.post("/v1/entity-resolution/reviews")
def review(request: ReviewRequest) -> dict[str, object]:
    record = {"review_id": str(uuid4()), **request.model_dump(), "reviewed_at": datetime.now(timezone.utc).isoformat()}
    reviews.append(record)
    return record


@app.post("/v1/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    return retriever.query(request.question, request.as_of, request.top_k, request.max_hops)


@app.get("/v1/firms/{firm_id}")
def get_firm(firm_id: UUID) -> Firm:
    firm = graph.get(firm_id)
    if not isinstance(firm, Firm):
        raise HTTPException(404, "firm not found")
    return firm


@app.get("/v1/firms/{firm_id}/relationships")
def get_relationships(firm_id: UUID, as_of: str | None = None) -> list[Relationship]:
    point_in_time = date.fromisoformat(as_of) if as_of else None
    return [
        edge
        for edge in graph.relationships.values()
        if (edge.source_id == firm_id or edge.target_id == firm_id)
        and edge.valid_at(point_in_time)
    ]


@app.get("/v1/firms/{firm_id}/aliases")
def get_aliases(firm_id: UUID) -> list[Alias]:
    aliases: list[Alias] = []
    for edge in graph.outgoing(firm_id, {RelationshipType.HAS_ALIAS}):
        node = graph.get(edge.target_id)
        if isinstance(node, Alias):
            aliases.append(node)
    return aliases


@app.get("/v1/firms/{firm_id}/timeline")
def timeline(firm_id: UUID) -> list[Relationship]:
    return sorted(get_relationships(firm_id), key=lambda edge: edge.valid_from or edge.observed_at.date())


@app.get("/v1/communities/{community_id}")
def community(community_id: str) -> dict[str, object]:
    return {"community_id": community_id, "status": "summary-not-yet-materialized", "members": []}
