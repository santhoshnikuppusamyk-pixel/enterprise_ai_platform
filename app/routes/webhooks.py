import hashlib

import hmac

import os

from fastapi import APIRouter, Header, HTTPException, Request

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])

def verify_webhook_signature(

    payload: bytes,

    signature: str,

    secret: str,

) -> bool:

    if not secret or not signature:

        return False

    expected = hmac.new(

        secret.encode("utf-8"),

        payload,

        hashlib.sha256,

    ).hexdigest()

    supplied = signature.removeprefix("sha256=")

    return hmac.compare_digest(expected, supplied)

@router.post("/{provider}")

async def receive_webhook(

    provider: str,

    request: Request,

    x_webhook_signature: str = Header(default=""),

):

    if provider.lower() not in {"jira", "hubspot", "salesforce"}:

        raise HTTPException(status_code=404, detail="Unsupported provider")

    secret = os.getenv("WEBHOOK_SECRET", "")

    payload = await request.body()

    if not verify_webhook_signature(

        payload,

        x_webhook_signature,

        secret,

    ):

        raise HTTPException(

            status_code=401,

            detail="Invalid webhook signature",

        )

    return {

        "received": True,

        "provider": provider.lower(),

        "message": "Webhook signature verified",

    }