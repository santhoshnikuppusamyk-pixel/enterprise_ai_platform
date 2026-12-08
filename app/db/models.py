import uuid

from datetime import datetime

from sqlalchemy import (

    Boolean,

    DateTime,

    ForeignKey,

    String,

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

        nullable=False,

    )