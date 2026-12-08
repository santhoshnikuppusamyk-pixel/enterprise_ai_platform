import json

import logging

from datetime import datetime, timezone

from typing import Any

logger = logging.getLogger("enterprise_audit")

logger.setLevel(logging.INFO)

if not logger.handlers:

    handler = logging.StreamHandler()

    handler.setFormatter(logging.Formatter("%(message)s"))

    logger.addHandler(handler)

def record_audit_event(

    *,

    event: str,

    tenant_id: str,

    user_id: str | None = None,

    resource: str | None = None,

    outcome: str = "success",

    metadata: dict[str, Any] | None = None,

) -> None:

    payload = {

        "timestamp": datetime.now(timezone.utc).isoformat(),

        "event": event,

        "tenant_id": str(tenant_id),

        "user_id": str(user_id) if user_id else None,

        "resource": resource,

        "outcome": outcome,

        "metadata": metadata or {},

    }

    logger.info(json.dumps(payload, default=str))