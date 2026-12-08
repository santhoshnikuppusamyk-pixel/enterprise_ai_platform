-- Store users belonging to individual tenants.
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_users_tenant_email UNIQUE (tenant_id, email)
);

-- Index tenant-based user lookups.
CREATE INDEX IF NOT EXISTS ix_users_tenant_id
    ON users (tenant_id);

-- Enable tenant isolation.
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE users FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS users_tenant_isolation ON users;

CREATE POLICY users_tenant_isolation
    ON users
    USING (
        tenant_id = current_setting('app.tenant_id', true)::UUID
    )
    WITH CHECK (
        tenant_id = current_setting('app.tenant_id', true)::UUID
    );