CREATE TABLE IF NOT EXISTS documents (
 id UUID PRIMARY KEY, title VARCHAR(250) NOT NULL, description TEXT NOT NULL DEFAULT '', original_name VARCHAR(255) NOT NULL,
 object_key VARCHAR(500) NOT NULL UNIQUE, mime_type VARCHAR(150) NOT NULL,
 size_bytes BIGINT NOT NULL CHECK(size_bytes>0), sha256 CHAR(64) NOT NULL,
 owner_id VARCHAR(180) NOT NULL, visibility VARCHAR(20) NOT NULL CHECK(visibility IN ('private','shared')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS documents_title_idx ON documents(title);
CREATE TABLE IF NOT EXISTS audit_events (
 id BIGSERIAL PRIMARY KEY, actor VARCHAR(180) NOT NULL, action VARCHAR(80) NOT NULL,
 document_id UUID, details JSONB NOT NULL DEFAULT '{}'::jsonb, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS audit_created_at_idx ON audit_events(created_at DESC);
