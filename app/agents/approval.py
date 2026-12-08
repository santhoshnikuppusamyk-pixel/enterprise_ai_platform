import asyncio

from datetime import datetime, timezone

from enum import Enum

from typing import Any

from uuid import uuid4

class ApprovalStatus(str, Enum):

    PENDING = "pending"

    APPROVED = "approved"

    REJECTED = "rejected"

class ApprovalNotFoundError(Exception):

    pass

class ApprovalManager:

    """In-memory approval manager for assessment/demo workflows."""

    def __init__(self):

        self._items: dict[str, dict[str, Any]] = {}

        self._lock = asyncio.Lock()

    async def request(

        self,

        *,

        tenant_id: str,

        requested_by: str,

        action: str,

        details: dict[str, Any],

    ) -> dict[str, Any]:

        approval_id = str(uuid4())

        item = {

            "id": approval_id,

            "tenant_id": tenant_id,

            "requested_by": requested_by,

            "action": action,

            "details": details,

            "status": ApprovalStatus.PENDING.value,

            "created_at": datetime.now(timezone.utc).isoformat(),

            "reviewed_at": None,

            "reviewed_by": None,

        }

        async with self._lock:

            self._items[approval_id] = item

        return item.copy()

    async def review(

        self,

        approval_id: str,

        *,

        tenant_id: str,

        reviewer_id: str,

        approve: bool,

    ) -> dict[str, Any]:

        async with self._lock:

            item = self._items.get(approval_id)

            if item is None or item["tenant_id"] != tenant_id:

                raise ApprovalNotFoundError("Approval request not found")

            if item["status"] != ApprovalStatus.PENDING.value:

                raise ValueError("Approval request has already been reviewed")

            item["status"] = (

                ApprovalStatus.APPROVED.value

                if approve

                else ApprovalStatus.REJECTED.value

            )

            item["reviewed_at"] = datetime.now(timezone.utc).isoformat()

            item["reviewed_by"] = reviewer_id

            return item.copy()

    async def list_pending(self, tenant_id: str) -> list[dict[str, Any]]:

        async with self._lock:

            return [

                item.copy()

                for item in self._items.values()

                if item["tenant_id"] == tenant_id

                and item["status"] == ApprovalStatus.PENDING.value

            ]