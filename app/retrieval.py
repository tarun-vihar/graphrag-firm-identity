from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from .models import Citation, QueryResponse
from .store import GraphRepository
from .text import similarity


@dataclass
class CacheEntry:
    expires_at: float
    response: QueryResponse


class HybridRetriever:
    def __init__(self, graph: GraphRepository, ttl_seconds: int = 300) -> None:
        self.graph, self.ttl_seconds = graph, ttl_seconds
        self.cache: dict[str, CacheEntry] = {}

    def query(self, question: str, as_of: date | None, top_k: int, max_hops: int) -> QueryResponse:
        started = time.perf_counter()
        key = hashlib.sha256(f"{question.casefold()}|{as_of}|{top_k}|{max_hops}".encode()).hexdigest()
        cached = self.cache.get(key)
        if cached and cached.expires_at > time.time():
            return cached.response.model_copy(
                update={
                    "cache_hit": True,
                    "latency_ms": round((time.perf_counter() - started) * 1000, 2),
                }
            )
        route = "global" if any(word in question.casefold() for word in ("summarize", "network", "activity")) else "multi-hop"
        firms = sorted(self.graph.firms(), key=lambda firm: similarity(question, firm.legal_name), reverse=True)
        entity_ids = [firm.id for firm in firms if similarity(question, firm.legal_name) > 0][:3]
        paths: list[list[UUID]] = []
        if entity_ids:
            paths = self.graph.traverse_ownership(entity_ids[0], as_of, max_hops)
        chunks = sorted(self.graph.chunks(), key=lambda chunk: similarity(question, chunk.text), reverse=True)[:top_k]
        citations = [Citation(chunk_id=chunk.id, source_uri=chunk.source_uri, evidence=chunk.text) for chunk in chunks if similarity(question, chunk.text) > 0]
        if paths and len(paths[0]) > 1:
            names = []
            for node_id in paths[0]:
                node = self.graph.get(node_id)
                names.append(node.properties.get("legal_name", str(node_id)) if node else str(node_id))
            answer = "Ownership path: " + " -> ".join(names)
        elif citations:
            answer = "The strongest available evidence is in the cited source chunks."
        else:
            answer = "I could not find sufficient supported evidence for that question."
        response = QueryResponse(answer=answer, route=route, entity_ids=entity_ids, paths=paths, citations=citations, confidence=0.75 if citations or paths else 0.0, unsupported=not bool(citations or paths), latency_ms=round((time.perf_counter() - started) * 1000, 2))
        self.cache[key] = CacheEntry(time.time() + self.ttl_seconds, response)
        return response
