"""add connector connections

Revision ID: c2a5133af002

Revises: 136717fd82ea

"""

from typing import Sequence, Union

from alembic import op

import sqlalchemy as sa

from sqlalchemy.dialects import postgresql

revision: str = "c2a5133af002"

down_revision: Union[str, Sequence[str], None] = "136717fd82ea"

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:

    op.create_table(

        "connector_connections",

        sa.Column("id", sa.UUID(), nullable=False),

        sa.Column("tenant_id", sa.UUID(), nullable=False),

        sa.Column("provider", sa.String(length=50), nullable=False),

        sa.Column("external_account_id", sa.String(length=255), nullable=True),

        sa.Column("access_token_encrypted", sa.Text(), nullable=False),

        sa.Column("refresh_token_encrypted", sa.Text(), nullable=True),

        sa.Column("token_expires_at", sa.DateTime(timezone=True), nullable=True),

        sa.Column(

            "scopes",

            postgresql.JSONB(astext_type=sa.Text()),

            server_default=sa.text("'{}'::jsonb"),

            nullable=False,

        ),

        sa.Column(

            "status",

            sa.String(length=30),

            server_default=sa.text("'connected'"),

            nullable=False,

        ),

        sa.Column("last_sync_at", sa.DateTime(timezone=True), nullable=True),

        sa.Column(

            "created_at",

            sa.DateTime(timezone=True),

            server_default=sa.text("now()"),

            nullable=False,

        ),

        sa.Column(

            "updated_at",

            sa.DateTime(timezone=True),

            server_default=sa.text("now()"),

            nullable=False,

        ),

        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),

        sa.PrimaryKeyConstraint("id"),

        sa.UniqueConstraint(

            "tenant_id",

            "provider",

            name="uq_connector_tenant_provider",

        ),

    )

    op.create_index(

        "ix_connector_connections_tenant_id",

        "connector_connections",

        ["tenant_id"],

        unique=False,

    )

    op.execute(

        "ALTER TABLE connector_connections ENABLE ROW LEVEL SECURITY"

    )

    op.execute(

        "ALTER TABLE connector_connections FORCE ROW LEVEL SECURITY"

    )

    op.execute("""

        CREATE POLICY connector_connections_tenant_isolation

        ON connector_connections

        USING (

            tenant_id = current_setting('app.tenant_id', true)::uuid

        )

        WITH CHECK (

            tenant_id = current_setting('app.tenant_id', true)::uuid

        )

    """)

def downgrade() -> None:

    op.execute(

        "DROP POLICY IF EXISTS connector_connections_tenant_isolation "

        "ON connector_connections"

    )

    op.drop_index(

        "ix_connector_connections_tenant_id",

        table_name="connector_connections",

    )

    op.drop_table("connector_connections")

