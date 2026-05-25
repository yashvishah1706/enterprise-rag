-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Documents table
CREATE TABLE IF NOT EXISTS documents (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_type VARCHAR(20) NOT NULL,
    source_uri  TEXT NOT NULL,
    title       TEXT,
    content     TEXT NOT NULL,
    metadata    JSONB DEFAULT '{}',
    created_at  TIMESTAMP DEFAULT NOW(),
    updated_at  TIMESTAMP DEFAULT NOW()
);

-- Chunks table with vector embeddings
CREATE TABLE IF NOT EXISTS chunks (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id  UUID REFERENCES documents(id) ON DELETE CASCADE,
    content      TEXT NOT NULL,
    embedding    vector(768),
    chunk_index  INTEGER,
    metadata     JSONB DEFAULT '{}',
    created_at   TIMESTAMP DEFAULT NOW()
);

-- IVFFlat index for <300ms vector search
CREATE INDEX IF NOT EXISTS chunks_embedding_idx
    ON chunks USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

-- Query audit log
CREATE TABLE IF NOT EXISTS query_logs (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    query         TEXT NOT NULL,
    answer        TEXT,
    model_used    VARCHAR(50),
    input_tokens  INTEGER,
    output_tokens INTEGER,
    cost_usd      DECIMAL(10,6),
    latency_ms    INTEGER,
    safety_passed BOOLEAN,
    safety_flags  JSONB DEFAULT '[]',
    trace         JSONB DEFAULT '{}',
    user_id       TEXT,
    created_at    TIMESTAMP DEFAULT NOW()
);

-- Permissions table
CREATE TABLE IF NOT EXISTS permissions (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     TEXT NOT NULL,
    source_type TEXT,
    document_id UUID REFERENCES documents(id),
    can_read    BOOLEAN DEFAULT true,
    can_ingest  BOOLEAN DEFAULT false,
    created_at  TIMESTAMP DEFAULT NOW()
);
