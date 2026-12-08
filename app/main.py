
from fastapi import FastAPI

from app.config import settings

from app.routes.health import router as health_router

from app.routes.documents import router as documents_router

from app.auth.routes import router as auth_router
from app.routes.rag import router as rag_router
from app.routes.jira import router as jira_router

app = FastAPI(

    title=settings.app_name,

    version="0.2.0",

    description="Multi-tenant enterprise AI operations and knowledge platform",

)

app.include_router(health_router, tags=["operations"])

app.include_router(auth_router)

app.include_router(documents_router)
app.include_router(rag_router)
app.include_router(jira_router)

@app.get("/", tags=["operations"])

async def root() -> dict[str, str]:

    return {

        "service": settings.app_name,

        "status": "running",

        "docs": "/docs",

    }


