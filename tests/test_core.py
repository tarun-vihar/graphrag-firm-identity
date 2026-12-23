from datetime import date
from uuid import uuid4

from fastapi.testclient import TestClient

from app.chunking import StructureAwareChunker
from app.main import app
from app.models import Relationship, RelationshipType
from app.text import normalize_text, similarity


def test_normalization_and_similarity():
    assert normalize_text("Acme, Inc.") == "acme inc"
    assert similarity("Northwind Analytics", "Northwind Analytics LLC") > 0.5


def test_temporal_relationships():
    source, target = uuid4(), uuid4()
    edge = Relationship(type=RelationshipType.SUBSIDIARY_OF, source_id=source, target_id=target, confidence=1, valid_from=date(2020, 1, 1), valid_to=date(2022, 12, 31))
    assert edge.valid_at(date(2021, 1, 1))
    assert not edge.valid_at(date(2023, 1, 1))


def test_chunking_is_deterministic():
    from app.models import IngestionRequest
    request = IngestionRequest(document_id="doc-1", source_uri="synthetic://doc-1", text="# Filing\nAcme owns Beta.")
    first = StructureAwareChunker(10).chunk(request)
    second = StructureAwareChunker(10).chunk(request)
    assert [chunk.content_hash for chunk in first] == [chunk.content_hash for chunk in second]


def test_api_ingestion_and_query():
    client = TestClient(app)
    response = client.post("/v1/ingestion/jobs", json={"document_id": "test-doc", "source_uri": "synthetic://test", "text": "Northwind Holdings owns Northwind Analytics."})
    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    query = client.post("/v1/query", json={"question": "Northwind Holdings"})
    assert query.status_code == 200
    assert "citations" in query.json()
