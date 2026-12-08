"""add persistent agent approvals"""

from alembic import op

import sqlalchemy as sa

from sqlalchemy.dialects import postgresql

revision = "d4b821c9a610"

down_revision = "c2a5133af002"

branch_labels = None

depends_on = None

def upgrade() -> None:

    op.create_table(

        "agent_approvals",

        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),

        sa.Column("tenant_id", postgresql.UUID(as_uuid=True),

                  sa.ForeignKey("tenants.id"), nullable=False),

        sa.Column("requested_by", postgresql.UUID(as_uuid=True),

                  sa.ForeignKey("users.id"), nullable=False),

        sa.Column("reviewed_by", postgresql.UUID(as_uuid=True),

                  sa.ForeignKey("users.id"), nullable=True),

        sa.Column("action", sa.String(100), nullable=False),

        sa.Column("details", postgresql.JSONB, nullable=False,

                  server_default=sa.text("'{}'::jsonb")),

        sa.Column("status", sa.String(20), nullable=False,

                  server_default=sa.text("'pending'")),

        sa.Column("created_at", sa.DateTime(timezone=True),

                  nullable=False, server_default=sa.func.now()),

        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),

    )

    op.create_index(

        "ix_agent_approvals_tenant_id",

        "agent_approvals",

        ["tenant_id"],

    )

    op.create_index(

        "ix_agent_approvals_tenant_status",

        "agent_approvals",

        ["tenant_id", "status"],

    )

    op.execute("ALTER TABLE agent_approvals ENABLE ROW LEVEL SECURITY")

    op.execute("ALTER TABLE agent_approvals FORCE ROW LEVEL SECURITY")

    op.execute("""

        CREATE POLICY agent_approvals_tenant_policy

        ON agent_approvals

        USING (

            tenant_id = current_setting('app.tenant_id', true)::uuid

        )

        WITH CHECK (

            tenant_id = current_setting('app.tenant_id', true)::uuid

        )

    """)

    op.execute(

        "GRANT SELECT, INSERT, UPDATE, DELETE "

        "ON agent_approvals TO app_user"

    )

def downgrade() -> None:

    op.drop_table("agent_approvals")

