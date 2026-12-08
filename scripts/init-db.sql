
-- Enable pgvector.
CREATE EXTENSION IF NOT EXISTS vector;

-- Store registered tenants.
CREATE TABLE IF NOT EXISTS tenants (
    id UUID PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Example tenant-owned records table.
CREATE TABLE IF NOT EXISTS tenant_records (
    id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    record_type VARCHAR(100) NOT NULL,
    data JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Index tenant lookups.
CREATE INDEX IF NOT EXISTS ix_tenant_records_tenant_id
    ON tenant_records (tenant_id);

-- Enable and enforce Row-Level Security.
ALTER TABLE tenant_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_records FORCE ROW LEVEL SECURITY;

-- Recreate the policy safely if this script runs again.
DROP POLICY IF EXISTS tenant_records_isolation
    ON tenant_records;

CREATE POLICY tenant_records_isolation
    ON tenant_records
    USING (
        tenant_id = current_setting('app.tenant_id', true)::UUID
    )
    WITH CHECK (
        tenant_id = current_setting('app.tenant_id', true)::UUID
    );
