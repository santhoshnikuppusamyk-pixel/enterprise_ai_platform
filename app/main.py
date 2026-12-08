from fastapi import FastAPI

from app.config import settings

from app.routes.health import router as health_router

from app.routes.documents import router as documents_router

from app.auth.routes import router as auth_router

from app.routes.rag import router as rag_router

from app.routes.jira import router as jira_router

from app.routes.agents import router as agents_router

from app.routes.salesforce import router as salesforce_router

from app.routes.hubspot import router as hubspot_router

app = FastAPI(

    title=settings.app_name,

    version="0.5.0",

    description="Multi-tenant enterprise AI operations and knowledge platform",

)

# Operations

app.include_router(health_router, tags=["operations"])

# Authentication

app.include_router(auth_router)

# Document management

app.include_router(documents_router)

# Retrieval augmented generation

app.include_router(rag_router)

# Jira integration

app.include_router(jira_router)

# Multi-agent orchestration and human approvals

app.include_router(agents_router)

# Salesforce integration

app.include_router(salesforce_router)

# HubSpot integration

app.include_router(hubspot_router)

@app.get("/", tags=["operations"])

async def root() -> dict[str, str]:

    return {

        "service": settings.app_name,

        "status": "running",

        "docs": "/docs",

    }