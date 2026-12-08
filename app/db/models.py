


import uuid


from datetime import datetime



from sqlalchemy import (


    Boolean,


    DateTime,


    ForeignKey,


    String,


    Text,


    UniqueConstraint,


    func,


    text,


)


from sqlalchemy.dialects.postgresql import UUID, JSONB


from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column




class Base(DeclarativeBase):


    pass




class Tenant(Base):


    __tablename__ = "tenants"



    id: Mapped[uuid.UUID] = mapped_column(


        UUID(as_uuid=True),


        primary_key=True,


        default=uuid.uuid4,


    )



    name: Mapped[str] = mapped_column(


        String(200),


        nullable=False,


    )



    created_at: Mapped[datetime] = mapped_column(


        DateTime(timezone=True),


        server_default=func.now(),


        nullable=False,


    )




class User(Base):


    __tablename__ = "users"



    __table_args__ = (


        UniqueConstraint(


            "tenant_id",


            "email",


            name="uq_users_tenant_email",


        ),


    )



    id: Mapped[uuid.UUID] = mapped_column(


        UUID(as_uuid=True),


        primary_key=True,


        default=uuid.uuid4,


    )



    tenant_id: Mapped[uuid.UUID] = mapped_column(


        UUID(as_uuid=True),


        ForeignKey("tenants.id"),


        nullable=False,


        index=True,


    )



    email: Mapped[str] = mapped_column(


        String(255),


        nullable=False,


    )



    password_hash: Mapped[str] = mapped_column(


        String(255),


        nullable=False,


    )



    is_active: Mapped[bool] = mapped_column(


        Boolean,


        default=True,


        server_default=text("true"),


        nullable=False,


    )



    created_at: Mapped[datetime] = mapped_column(


        DateTime(timezone=True),


        server_default=func.now(),


        nullable=False,


    )




class TenantRecord(Base):


    __tablename__ = "tenant_records"



    id: Mapped[uuid.UUID] = mapped_column(


        UUID(as_uuid=True),


        primary_key=True,


        default=uuid.uuid4,


    )



    tenant_id: Mapped[uuid.UUID] = mapped_column(


        UUID(as_uuid=True),


        ForeignKey("tenants.id"),


        nullable=False,


        index=True,


    )



    record_type: Mapped[str] = mapped_column(


        String(100),


        nullable=False,


    )



    data: Mapped[dict] = mapped_column(


        JSONB,


        nullable=False,


        server_default=text("'{}'::jsonb"),


    )



    created_at: Mapped[datetime] = mapped_column(


        DateTime(timezone=True),


        server_default=func.now(),


        nullable=False,


    )



    updated_at: Mapped[datetime] = mapped_column(


        DateTime(timezone=True),


        server_default=func.now(),


        onupdate=func.now(),


        nullable=False,


    )




class ConnectorConnection(Base):


    __tablename__ = "connector_connections"



    __table_args__ = (


        UniqueConstraint(


            "tenant_id",


            "provider",


            name="uq_connector_tenant_provider",


        ),


    )



    id: Mapped[uuid.UUID] = mapped_column(


        UUID(as_uuid=True),


        primary_key=True,


        default=uuid.uuid4,


    )



    tenant_id: Mapped[uuid.UUID] = mapped_column(


        UUID(as_uuid=True),


        ForeignKey("tenants.id"),


        nullable=False,


        index=True,


    )



    provider: Mapped[str] = mapped_column(


        String(50),


        nullable=False,


    )



    external_account_id: Mapped[str | None] = mapped_column(


        String(255),


        nullable=True,


    )



    access_token_encrypted: Mapped[str] = mapped_column(


        Text,


        nullable=False,


    )



    refresh_token_encrypted: Mapped[str | None] = mapped_column(


        Text,


        nullable=True,


    )



    token_expires_at: Mapped[datetime | None] = mapped_column(


        DateTime(timezone=True),


        nullable=True,


    )



    scopes: Mapped[dict] = mapped_column(


        JSONB,


        nullable=False,


        server_default=text("'{}'::jsonb"),


    )



    status: Mapped[str] = mapped_column(


        String(30),


        nullable=False,


        server_default=text("'connected'"),


    )



    last_sync_at: Mapped[datetime | None] = mapped_column(


        DateTime(timezone=True),


        nullable=True,


    )



    created_at: Mapped[datetime] = mapped_column(


        DateTime(timezone=True),


        server_default=func.now(),


        nullable=False,


    )



    updated_at: Mapped[datetime] = mapped_column(


        DateTime(timezone=True),


        server_default=func.now(),


        onupdate=func.now(),


        nullable=False,


    )




class AgentApproval(Base):


    __tablename__ = "agent_approvals"



    id: Mapped[uuid.UUID] = mapped_column(


        UUID(as_uuid=True),


        primary_key=True,


        default=uuid.uuid4,


    )



    tenant_id: Mapped[uuid.UUID] = mapped_column(


        UUID(as_uuid=True),


        ForeignKey("tenants.id"),


        nullable=False,


        index=True,


    )



    requested_by: Mapped[uuid.UUID] = mapped_column(


        UUID(as_uuid=True),


        ForeignKey("users.id"),


        nullable=False,


    )



    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(


        UUID(as_uuid=True),


        ForeignKey("users.id"),


        nullable=True,


    )



    action: Mapped[str] = mapped_column(


        String(100),


        nullable=False,


    )



    details: Mapped[dict] = mapped_column(


        JSONB,


        nullable=False,


        server_default=text("'{}'::jsonb"),


    )



    status: Mapped[str] = mapped_column(


        String(20),


        nullable=False,


        server_default=text("'pending'"),


    )



    created_at: Mapped[datetime] = mapped_column(


        DateTime(timezone=True),


        server_default=func.now(),


        nullable=False,


    )



    reviewed_at: Mapped[datetime | None] = mapped_column(


        DateTime(timezone=True),


        nullable=True,


    )



