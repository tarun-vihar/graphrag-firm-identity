# Architecture

## Intent

GraphRAG for Firm Identity has two cooperating pipelines: indexing builds governed evidence, and querying assembles graph structure plus source text before generation.

```text
Sources -> object storage -> ingestion -> structure-aware chunks -> extraction
                                      |                         |
                                      v                         v
                              PostgreSQL/pgvector       entity resolution
                                                              |
                                                              v
                                                     graph adapter -> communities

Query -> router -> local/multi-hop graph | global community summaries | hybrid
                                      \              |                /
                                       -> context assembly -> answer + citations
```

## Canonical model

Required node labels are `Firm`, `Alias`, `Jurisdiction`, `Executive`, `BoardMember`, and `DocumentChunk`. Required relationships are `HAS_ALIAS`, `SUBSIDIARY_OF`, `ACQUIRED_BY`, `REGISTERED_IN`, `LED_BY`, and `MENTIONED_IN`.

Every extracted fact carries provenance: source document ID, chunk ID, character/page offsets when available, extraction run, model/version, confidence, and review status. Time-aware relationships support `valid_from`, `valid_to`, `observed_at`, and `as_of` query semantics.

## Boundaries

The graph adapter owns graph query syntax and transactions. The vector repository owns embeddings and similarity search. The router selects retrieval modes but does not embed vendor-specific Cypher, Gremlin, or SQL in API handlers. LLM and embedding providers are ports with configuration-selected adapters.

## Retrieval modes

- Local: alias, identifier, leadership, jurisdiction, and direct-neighbor lookups.
- Multi-hop: bounded ownership/acquisition traversal with temporal filters and returned paths.
- Global: community detection and hierarchical summaries for thematic questions.
- Hybrid: graph paths and top-k document chunks are deduplicated, ranked, and passed to generation with provenance preserved.

## Local development

Provide a Docker Compose profile for PostgreSQL/pgvector and an S3-compatible service such as MinIO. The graph adapter must support a mock/in-memory mode for unit tests and a documented Neptune-compatible configuration for integration tests. No cloud credentials belong in the repository.
