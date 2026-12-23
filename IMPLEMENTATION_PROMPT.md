# Implementation Prompt: GraphRAG for Firm Identity

You are implementing a production-oriented, explainable GraphRAG system for firm identity resolution and corporate knowledge management. Build the application incrementally; do not hide uncertainty behind prose or claim that hallucinations are eliminated. Every answer, extracted fact, entity merge, and graph path must be traceable to evidence and confidence.

## Product objective

Resolve firms across filings, registries, news, contracts, and CRM records despite aliases, former names, subsidiaries, acquisitions, and similar names. Answer identity, ownership, leadership, jurisdiction, and M&A questions with temporal semantics, source citations, and an auditable explanation of how the result was obtained.

## Default architecture (replaceable)

Use Python with FastAPI, Pydantic, typed settings, and a clear application/domain/infrastructure split. Use LangGraph for orchestration or implement an equivalent router abstraction with explicit state and checkpoints. Use an Amazon Neptune-compatible graph adapter; isolate Cypher/Gremlin differences behind repository methods and a query abstraction. Use PostgreSQL plus pgvector for document metadata, embeddings, review state, and evaluation data. Use S3-compatible object storage for raw and normalized documents. Define provider-agnostic LLM and embedding ports with adapters selected by configuration. These are defaults, not permanent vendor lock-in.

## Functional requirements

### 1. Graph schema and provenance

Implement typed schemas and migrations for these node labels:

- `Firm`: canonical ID, legal name, normalized name, LEI/CIK/DUNS and other identifiers, status, confidence, timestamps.
- `Alias`: value, normalized value, kind (DBA, former name, ticker, spelling variant), language, confidence.
- `Jurisdiction`: country/state/registry code and normalized name.
- `Executive` and `BoardMember`: stable person ID, name, role metadata, and confidence. They may share a person representation but must preserve the required semantic labels.
- `DocumentChunk`: document ID, source URI, publisher, publication/effective dates, content hash, text or object key, offsets/page/section, embedding ID, and ingestion run.

Implement these directed relationships: `HAS_ALIAS`, `SUBSIDIARY_OF`, `ACQUIRED_BY`, `REGISTERED_IN`, `LED_BY`, and `MENTIONED_IN`. Relationship properties must include stable ID, confidence, source/chunk provenance, extraction run, `observed_at`, `valid_from`, `valid_to`, and review status where applicable. Ownership and acquisition edges must support consideration/status metadata without conflating announced, completed, and historical events. Do not discard contradictory evidence; retain it with provenance and resolution state.

### 2. Ingestion and structure-aware chunking

Create an ingestion interface for local files, HTTP/object-storage objects, and a synthetic fixture loader. Preserve source metadata, content hashes, idempotency keys, and raw artifacts. Parse headings, tables, filing sections, article boundaries, and page/character offsets. Chunk by structure with bounded token size and overlap only when useful; never split an identifier, table row, sentence-level evidence span, or relationship statement unnecessarily. Make chunking deterministic and test it.

### 3. Structured LLM extraction

Define JSON/Pydantic extraction contracts for candidate firms, aliases, people, jurisdictions, relationships, temporal qualifiers, identifiers, evidence spans, and confidence. Require schema validation, retry/repair with bounded attempts, model/version capture, and post-extraction filtering. Treat LLM output as a candidate, not truth. Reject generic terms, impossible dates, invalid identifiers, and evidence spans that cannot be located in the chunk. Make prompts versioned and provider-agnostic.

### 4. Entity resolution and human review

Implement a deterministic, explainable pipeline:

1. Exact-match trusted identifiers when normalized and jurisdiction/source rules permit it.
2. Generate candidates with blocking on normalized names, identifier prefixes, jurisdiction, address/domain where available, and embedding/name similarity. Bound candidate counts and record why each candidate was considered.
3. Score pairs using transparent features plus an optional cross-encoder or LLM judge. Calibrate thresholds on labeled data; return match, non-match, and uncertain decisions with feature-level reasons.
4. Route uncertain or high-risk merges to a review queue. Support approve, reject, split, merge, notes, reviewer, timestamp, and audit history. Never auto-merge solely because names are similar.
5. Make merges idempotent and reversible through lineage-preserving canonical IDs.

### 5. Hybrid graph/vector retrieval

Build a router abstraction with local, multi-hop, global, and hybrid routes. Local routes use exact identifiers/aliases and bounded neighborhood traversal. Multi-hop routes answer ownership/acquisition chains with returned paths, temporal filters, cycle protection, and a configurable hop limit. Global routes use community detection (Leiden or replaceable algorithm) and hierarchical summaries. Hybrid context assembly combines graph paths with top-k pgvector `DocumentChunk` results, removes duplicates, ranks evidence, and preserves source spans. Add semantic/result caching with query normalization, model/index/config keys, TTL, invalidation on relevant graph/document updates, and hit/miss metrics.

### 6. Query abstraction

Expose graph operations through interfaces such as `find_firm`, `resolve_alias`, `traverse_ownership`, `find_acquisitions`, `find_leadership`, and `find_communities`. Provide Neptune-compatible Cypher/Gremlin implementations as appropriate, a mock adapter for unit tests, and integration tests for the selected graph engine. Application code must not embed vendor-specific query strings in route handlers. All temporal queries must accept an explicit `as_of` timestamp or document that current-time semantics are being used.

### 7. Answer generation

Generate concise answers from a structured context object containing graph facts, paths, document evidence, dates, confidence, and citations. Each material claim must carry one or more citation references to a `DocumentChunk` and evidence span, or to a graph fact whose provenance resolves to such a chunk. When evidence conflicts, is stale, or is insufficient, say so and expose the conflict. Return route, entity IDs, paths, citations, confidence, latency, and cache metadata for observability. The system must detect and decline unsupported claims; it must not promise zero hallucinations.

### 8. API surface

Provide versioned FastAPI endpoints with OpenAPI documentation, validation, correlation IDs, and consistent errors:

- `POST /v1/ingestion/jobs` and `GET /v1/ingestion/jobs/{id}`
- `POST /v1/entity-resolution/candidates` and `POST /v1/entity-resolution/reviews`
- `POST /v1/query` for answer plus provenance
- `GET /v1/firms/{firm_id}`, `/aliases`, `/relationships`, and `/timeline`
- `GET /v1/communities/{community_id}`
- `GET /healthz` and `/readyz`

Document authentication/authorization boundaries and avoid returning secrets or raw restricted content by default.

## Non-functional requirements

- Tests: unit tests for normalization, chunking, schema validation, temporal predicates, scoring, routing, caching, and citation assembly; integration tests for PostgreSQL/pgvector, object storage, and graph adapters; API contract tests; deterministic synthetic end-to-end tests.
- Quality: type checking, linting, formatting, migration checks, dependency scanning, secret scanning, and a CI workflow that runs tests and evaluation smoke tests.
- Observability: structured logs with redaction, metrics for ingestion, extraction, resolution, route choice, graph/vector latency, cache behavior, token/cost proxy, review outcomes, and unsupported-answer rate; distributed traces where practical.
- Security: least-privilege service credentials, environment-based secrets, encryption in transit/at rest assumptions, tenant/source authorization hooks, prompt-injection-resistant document handling, PII minimization, input limits, rate limiting, audit logs, and no secrets in logs or fixtures.
- Incremental updates: content-hash/idempotency checks, upserts, relationship validity changes, stale-summary invalidation, embedding refresh policy, and replayable ingestion runs. Preserve prior evidence and audit history.

## Local developer experience

Add `docker-compose.yml` (or a clearly documented equivalent) for PostgreSQL with pgvector and an S3-compatible service. Make graph integration optional locally through a mock adapter and provide a documented Neptune-compatible environment configuration. Add `.env.example`, Makefile/task commands, database migrations, health checks, and a small synthetic corpus containing same-name firms, aliases, a subsidiary, an acquisition, a rebrand, an executive, a jurisdiction, temporal changes, and a contradictory source. Never include real sensitive data or credentials.

## Evaluation and baseline

Implement a reproducible vector-only RAG baseline using the same document chunks, embeddings/LLM configuration, top-k budget, and test questions. Report pairwise entity-resolution precision/recall/F1, false merges, context recall, entity coverage, answer faithfulness, citation accuracy, p50/p95 latency, error rate, cache hit rate, and token/cost proxy. Evaluate local, multi-hop, and global question classes. Store dataset/version/config metadata and sampled adjudication records. Do not hard-code invented targets: make acceptance thresholds configurable, agree them from the labeled validation set, and fail CI on regression beyond tolerance. A passing system demonstrates measurable improvement or a documented trade-off against the baseline; it does not claim hallucinations are eliminated.

## Definition of done

The implementation is complete only when:

1. A clean local setup can ingest the synthetic corpus and answer documented sample queries.
2. Every returned answer has inspectable route metadata, graph paths where applicable, and valid source citations.
3. Temporal `as_of` queries produce different, test-verified results when relationships change over time.
4. Entity resolution exposes exact-match, candidate, score, and review decisions, including uncertain cases.
5. The graph/vector baseline evaluation runs reproducibly and publishes the required comparisons.
6. Tests, lint/type checks, CI, observability, security controls, incremental-update behavior, and documentation are present.

## Phased milestones

1. Foundation: repository layout, settings, domain schemas, migrations, Docker Compose, synthetic data, CI, health endpoints.
2. Indexing: object ingestion, structure-aware chunking, extraction contracts, provenance, embeddings, graph/vector adapters.
3. Resolution: identifiers, blocking, candidate scoring, review queue, merge lineage, temporal relationships.
4. Retrieval: local/multi-hop/global router, community summaries, hybrid context, caching, answer citations.
5. Evaluation and hardening: vector-only baseline, metrics/reporting, integration tests, observability, security, incremental updates, and deployment documentation.

At the end of each milestone, include a runnable demo, tests, known limitations, and measurable evidence. Keep the modules replaceable and preserve auditability as the primary design constraint.
