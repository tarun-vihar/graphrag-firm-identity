# GraphRAG for Firm Identity

An explainable GraphRAG system for firm identity resolution, corporate hierarchies, and entity knowledge management.

## What this project is

The system combines a temporal knowledge graph with document embeddings to resolve firms across filings, registries, news, contracts, and CRM records. It is designed to make identity decisions and multi-hop corporate answers inspectable through source citations, graph paths, confidence scores, and review workflows.

This repository contains the implementation brief and project scaffold. The application is intentionally not implemented yet.

## Reference stack (defaults, replaceable)

- Python, FastAPI, Pydantic, and SQLAlchemy/Alembic
- LangGraph or an equivalent clean router/orchestration abstraction
- Amazon Neptune-compatible graph adapter, with Cypher/Gremlin capability isolated behind an interface
- PostgreSQL with pgvector for document metadata, embeddings, review state, and evaluation data
- S3-compatible object storage for raw and normalized documents
- Provider-agnostic LLM and embedding interfaces
- Docker Compose for local development

These are pragmatic defaults, not hard dependencies. Each external service must be accessed through an interface so deployments can substitute Neo4j, another graph engine, a different vector store, object storage, model provider, or workflow engine.

## Project documents

- [Implementation prompt](IMPLEMENTATION_PROMPT.md)
- [Architecture](docs/architecture.md)
- [Evaluation plan](docs/evaluation.md)

## Status

Runnable vertical slice implemented: deterministic synthetic ingestion, structure-aware chunking, provenance-aware in-memory graph operations, explainable candidate resolution, temporal traversal, hybrid retrieval, caching, and FastAPI endpoints. Neptune, PostgreSQL/pgvector, S3, and hosted model adapters remain replaceable integration work. See `IMPLEMENTATION_PROMPT.md` for the full delivery plan.

## Quick start

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/python -m app.seed
.venv/bin/uvicorn app.main:app --reload
```

Run `.venv/bin/pytest -q` for the deterministic test suite. `docker compose up -d` starts the optional PostgreSQL/pgvector and MinIO local services.

## License

MIT. See [LICENSE](LICENSE).
