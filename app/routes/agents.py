import asyncio

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from pydantic import BaseModel, Field

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.routes import get_current_user

from app.db.models import User

from app.db.postgres import get_db

from app.services.vector_store import search_chunks

from app.agents.approval import (

    ApprovalManager,

    ApprovalNotFoundError,

)

from app.agents.orchestrator import AgentOrchestrator

from app.agents.specialized_agents import (

    KnowledgeAgent,

    OperationsAgent,

    GeneralAgent,

)

from app.security.input_guard import (

    validate_user_input,

    UnsafeInputError,

)

from app.security.audit import record_audit_event

router = APIRouter(prefix="/agents", tags=["AI Agents"])

approval_manager = ApprovalManager()

orchestrator = AgentOrchestrator()

async def knowledge_search(

    query: str,

    tenant_id: str,

) -> list[dict[str, Any]]:

    results = await asyncio.to_thread(

        search_chunks,

        tenant_id,

        query,

        5,

    )

    sources = []

    for result in results:

        payload = result.payload or {}

        sources.append({

            "document_id": payload.get("document_id"),

            "chunk_index": payload.get("chunk_index"),

            "text": payload.get("text", ""),

            "score": result.score,

        })

    return sources

orchestrator.register(

    "knowledge",

    KnowledgeAgent(knowledge_search),

)

orchestrator.register(

    "operations",

    OperationsAgent(approval_manager),

)

orchestrator.register(

    "general",

    GeneralAgent(),

)

class AgentRunRequest(BaseModel):

    message: str = Field(min_length=1, max_length=5000)

class ApprovalReviewRequest(BaseModel):

    approve: bool

@router.post("/run")

async def run_agent(

    request: AgentRunRequest,

    current_user: User = Depends(get_current_user),

    db: AsyncSession = Depends(get_db),

):

    try:

        message = validate_user_input(request.message)

        result = await orchestrator.run(

            message,

            context={

                "tenant_id": str(current_user.tenant_id),

                "user_id": str(current_user.id),

                "db": db,

            },

        )

        record_audit_event(

            event="agent_execution",

            tenant_id=str(current_user.tenant_id),

            user_id=str(current_user.id),

            resource=result.get("agent"),

            outcome=result.get("status", "completed"),

        )

        return result

    except UnsafeInputError as exc:

        raise HTTPException(

            status_code=400,

            detail=str(exc),

        ) from exc

    except ValueError as exc:

        raise HTTPException(

            status_code=400,

            detail=str(exc),

        ) from exc

    except Exception as exc:

        record_audit_event(

            event="agent_execution",

            tenant_id=str(current_user.tenant_id),

            user_id=str(current_user.id),

            outcome="failed",

        )

        raise HTTPException(

            status_code=500,

            detail="Agent execution failed",

        ) from exc

@router.get("/approvals")

async def list_approvals(

    current_user: User = Depends(get_current_user),

    db: AsyncSession = Depends(get_db),

):

    approvals = await approval_manager.list_pending(

        str(current_user.tenant_id),

        db=db,

    )

    return {

        "total": len(approvals),

        "approvals": approvals,

    }

@router.post("/approvals/{approval_id}/review")

async def review_approval(

    approval_id: str,

    request: ApprovalReviewRequest,

    current_user: User = Depends(get_current_user),

    db: AsyncSession = Depends(get_db),

):

    try:

        result = await approval_manager.review(

            approval_id,

            db=db,

            tenant_id=str(current_user.tenant_id),

            reviewer_id=str(current_user.id),

            approve=request.approve,

        )

        record_audit_event(

            event="approval_review",

            tenant_id=str(current_user.tenant_id),

            user_id=str(current_user.id),

            resource=approval_id,

            outcome=result["status"],

        )

        return result

    except ApprovalNotFoundError as exc:

        raise HTTPException(

            status_code=404,

            detail="Approval request not found",

        ) from exc

    except ValueError as exc:

        raise HTTPException(

            status_code=409,

            detail=str(exc),

        ) from exc