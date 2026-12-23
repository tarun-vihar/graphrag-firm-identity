-- Reference PostgreSQL/pgvector schema. The memory backend is used by default locally.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS document_chunks (
  id uuid PRIMARY KEY,
  document_id text NOT NULL,
  source_uri text NOT NULL,
  publisher text,
  published_at date,
  section text,
  content text NOT NULL,
  content_hash text NOT NULL UNIQUE,
  embedding vector(1536),
  start_offset integer NOT NULL DEFAULT 0,
  end_offset integer NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS document_chunks_document_id_idx ON document_chunks(document_id);
CREATE INDEX IF NOT EXISTS document_chunks_embedding_idx ON document_chunks
  USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS entity_reviews (
  id uuid PRIMARY KEY,
  source_id uuid NOT NULL,
  candidate_id uuid NOT NULL,
  decision text NOT NULL CHECK (decision IN ('approve', 'reject', 'split')),
  reviewer text NOT NULL,
  notes text NOT NULL DEFAULT '',
  reviewed_at timestamptz NOT NULL DEFAULT now()
);
