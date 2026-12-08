from uuid import UUID

from sqlalchemy import text

from sqlalchemy.ext.asyncio import (

    AsyncSession,

    async_sessionmaker,

    create_async_engine,

)

from app.config import settings

engine = create_async_engine(

    settings.database_url,

    pool_pre_ping=True,

    pool_size=settings.db_pool_size,

    max_overflow=settings.db_max_overflow,

    pool_recycle=settings.db_pool_recycle_seconds,

)

AsyncSessionLocal = async_sessionmaker(

    engine,

    expire_on_commit=False,

    class_=AsyncSession,

)

async def get_db():

    async with AsyncSessionLocal() as session:

        yield session

async def set_tenant_context(

    session: AsyncSession,

    tenant_id: UUID | str,

) -> None:

    normalized_tenant_id = str(UUID(str(tenant_id)))

    await session.execute(

        text(

            "SELECT set_config("

            "'app.tenant_id', :tenant_id, true"

            ")"

        ),

        {"tenant_id": normalized_tenant_id},

)