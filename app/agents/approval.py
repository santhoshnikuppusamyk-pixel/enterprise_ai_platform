from datetime import datetime, timezone

from enum import Enum

from typing import Any

from uuid import UUID

from sqlalchemy import select

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AgentApproval

from app.db.postgres import set_tenant_context

class ApprovalStatus(str, Enum):

    PENDING = "pending"

    APPROVED = "approved"

    REJECTED = "rejected"

class ApprovalNotFoundError(Exception):

    pass

def serialize_approval(item: AgentApproval) -> dict[str, Any]:

    return {

        "id": str(item.id),

        "tenant_id": str(item.tenant_id),

        "requested_by": str(item.requested_by),

        "action": item.action,

        "details": item.details,

        "status": item.status,

        "created_at": (

            item.created_at.isoformat() if item.created_at else None

        ),

        "reviewed_at": (

            item.reviewed_at.isoformat() if item.reviewed_at else None

        ),

        "reviewed_by": (

            str(item.reviewed_by) if item.reviewed_by else None

        ),

    }

class ApprovalManager:

    async def request(

        self,

        *,

        db: AsyncSession,

        tenant_id: str,

        requested_by: str,

        action: str,

        details: dict[str, Any],

    ) -> dict[str, Any]:

        try:

            tenant_uuid = UUID(str(tenant_id))

            user_uuid = UUID(str(requested_by))

            await set_tenant_context(db, tenant_uuid)

            item = AgentApproval(

                tenant_id=tenant_uuid,

                requested_by=user_uuid,

                action=action,

                details=details,

                status=ApprovalStatus.PENDING.value,

            )

            db.add(item)

            await db.flush()

            await db.commit()

            await db.refresh(item)

            return serialize_approval(item)

        except Exception:

            await db.rollback()

            raise

    async def review(

        self,

        approval_id: str,

        *,

        db: AsyncSession,

        tenant_id: str,

        reviewer_id: str,

        approve: bool,

    ) -> dict[str, Any]:

        try:

            tenant_uuid = UUID(str(tenant_id))

            reviewer_uuid = UUID(str(reviewer_id))

            try:

                approval_uuid = UUID(str(approval_id))

            except ValueError:

                raise ApprovalNotFoundError(approval_id)

            await set_tenant_context(db, tenant_uuid)

            result = await db.execute(

                select(AgentApproval)

                .where(

                    AgentApproval.id == approval_uuid,

                    AgentApproval.tenant_id == tenant_uuid,

                )

                .with_for_update()

            )

            item = result.scalar_one_or_none()

            if item is None:

                raise ApprovalNotFoundError(approval_id)

            if item.status != ApprovalStatus.PENDING.value:

                raise ValueError("Approval has already been reviewed")

            item.status = (

                ApprovalStatus.APPROVED.value

                if approve

                else ApprovalStatus.REJECTED.value

            )

            item.reviewed_at = datetime.now(timezone.utc)

            item.reviewed_by = reviewer_uuid

            await db.commit()

            await db.refresh(item)

            return serialize_approval(item)

        except Exception:

            await db.rollback()

            raise

    async def list_pending(

        self,

        tenant_id: str,

        *,

        db: AsyncSession,

    ) -> list[dict[str, Any]]:

        tenant_uuid = UUID(str(tenant_id))

        await set_tenant_context(db, tenant_uuid)

        result = await db.execute(

            select(AgentApproval)

            .where(

                AgentApproval.tenant_id == tenant_uuid,

                AgentApproval.status == ApprovalStatus.PENDING.value,

            )

            .order_by(AgentApproval.created_at.desc())

        )

        return [

            serialize_approval(item)

            for item in result.scalars().all()

        ]