import base64

import hashlib

import hmac

import json

import time

from uuid import UUID

import httpx

from fastapi import APIRouter, Depends, HTTPException

from fastapi.responses import RedirectResponse

from sqlalchemy import select

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.routes import get_current_user

from app.config import settings

from app.connectors.crypto import encrypt_token, decrypt_token

from app.connectors.crm import SalesforceConnector, CRMConnectorError

from app.db.models import ConnectorConnection, User

from app.db.postgres import get_db, set_tenant_context

router = APIRouter(prefix="/connectors/salesforce", tags=["Salesforce"])

USED_STATES: set[str] = set()

def create_state(tenant_id: str, user_id: str) -> str:

    payload = {

        "tenant_id": tenant_id,

        "user_id": user_id,

        "timestamp": int(time.time()),

    }

    raw = json.dumps(payload, separators=(",", ":")).encode()

    encoded = base64.urlsafe_b64encode(raw).decode().rstrip("=")

    signature = hmac.new(

        settings.jwt_secret.encode(),

        encoded.encode(),

        hashlib.sha256,

    ).hexdigest()

    return f"{encoded}.{signature}"

def verify_state(state: str) -> dict:

    try:

        encoded, supplied_signature = state.split(".", 1)

        expected_signature = hmac.new(

            settings.jwt_secret.encode(),

            encoded.encode(),

            hashlib.sha256,

        ).hexdigest()

        if not hmac.compare_digest(supplied_signature, expected_signature):

            raise ValueError("Invalid OAuth state")

        if state in USED_STATES:

            raise ValueError("OAuth state already used")

        padding = "=" * (-len(encoded) % 4)

        payload = json.loads(

            base64.urlsafe_b64decode(encoded + padding)

        )

        if int(time.time()) - payload["timestamp"] > 600:

            raise ValueError("OAuth state expired")

        UUID(payload["tenant_id"])

        UUID(payload["user_id"])

        USED_STATES.add(state)

        return payload

    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:

        raise HTTPException(

            status_code=400,

            detail="Invalid or expired Salesforce OAuth state",

        ) from exc

@router.get("/authorize")

async def salesforce_authorize(

    current_user: User = Depends(get_current_user),

):

    if not settings.salesforce_client_id or not settings.salesforce_client_secret:

        raise HTTPException(

            status_code=503,

            detail="Salesforce OAuth credentials are not configured",

        )

    if not settings.connector_encryption_key:

        raise HTTPException(

            status_code=503,

            detail="Connector encryption key is not configured",

        )

    state = create_state(

        str(current_user.tenant_id),

        str(current_user.id),

    )

    authorization_url = (

        f"{settings.salesforce_login_url.rstrip('/')}"

        "/services/oauth2/authorize"

    )

    return RedirectResponse(

        url=authorization_url

        + "?"

        + httpx.QueryParams({

            "response_type": "code",

            "client_id": settings.salesforce_client_id,

            "redirect_uri": settings.salesforce_redirect_uri,

            "scope": "api refresh_token",

            "state": state,

        }).__str__()

    )

@router.get("/callback")

async def salesforce_callback(

    code: str | None = None,

    state: str | None = None,

    error: str | None = None,

    db: AsyncSession = Depends(get_db),

):

    if error:

        raise HTTPException(

            status_code=400,

            detail="Salesforce authorization was denied or failed",

        )

    if not code or not state:

        raise HTTPException(

            status_code=400,

            detail="Salesforce authorization code or state is missing",

        )

    if not settings.salesforce_client_id or not settings.salesforce_client_secret:

        raise HTTPException(

            status_code=503,

            detail="Salesforce OAuth credentials are not configured",

        )

    if not settings.connector_encryption_key:

        raise HTTPException(

            status_code=503,

            detail="Connector encryption key is not configured",

        )

    state_data = verify_state(state)

    tenant_id = UUID(state_data["tenant_id"])

    user_id = UUID(state_data["user_id"])

    await set_tenant_context(db, tenant_id)

    user_result = await db.execute(

        select(User).where(

            User.id == user_id,

            User.tenant_id == tenant_id,

            User.is_active.is_(True),

        )

    )

    user = user_result.scalar_one_or_none()

    if user is None:

        raise HTTPException(status_code=401, detail="User is no longer active")

    token_url = (

        f"{settings.salesforce_login_url.rstrip('/')}"

        "/services/oauth2/token"

    )

    try:

        async with httpx.AsyncClient(timeout=20.0) as client:

            response = await client.post(

                token_url,

                data={

                    "grant_type": "authorization_code",

                    "code": code,

                    "client_id": settings.salesforce_client_id,

                    "client_secret": settings.salesforce_client_secret,

                    "redirect_uri": settings.salesforce_redirect_uri,

                },

                headers={"Accept": "application/json"},

            )

            response.raise_for_status()

            token_data = response.json()

    except httpx.HTTPStatusError as exc:

        raise HTTPException(

            status_code=502,

            detail="Salesforce rejected the authorization code",

        ) from exc

    except httpx.RequestError as exc:

        raise HTTPException(

            status_code=502,

            detail="Unable to reach Salesforce token service",

        ) from exc

    access_token = token_data.get("access_token")

    instance_url = token_data.get("instance_url")

    if not access_token or not instance_url or not instance_url.startswith("https://"):

        raise HTTPException(

            status_code=502,

            detail="Salesforce returned an invalid token response",

        )

    result = await db.execute(

        select(ConnectorConnection).where(

            ConnectorConnection.tenant_id == tenant_id,

            ConnectorConnection.provider == "salesforce",

        )

    )

    connection = result.scalar_one_or_none()

    if connection is None:

        connection = ConnectorConnection(

            tenant_id=tenant_id,

            provider="salesforce",

            access_token_encrypted=encrypt_token(access_token),

            refresh_token_encrypted=(

                encrypt_token(token_data["refresh_token"])

                if token_data.get("refresh_token")

                else None

            ),

            external_account_id=token_data.get("id"),

            scopes={

                "scope": token_data.get("scope", ""),

                "instance_url": instance_url,

            },

            status="connected",

        )

        db.add(connection)

    else:

        connection.access_token_encrypted = encrypt_token(access_token)

        if token_data.get("refresh_token"):

            connection.refresh_token_encrypted = encrypt_token(

                token_data["refresh_token"]

            )

        connection.external_account_id = token_data.get("id")

        connection.scopes = {

            "scope": token_data.get("scope", ""),

            "instance_url": instance_url,

        }

        connection.status = "connected"

    await db.commit()

    return {

        "status": "connected",

        "provider": "salesforce",

        "message": "Salesforce account connected successfully",

    }
async def get_salesforce_connection(

    current_user: User,

    db: AsyncSession,

):

    await set_tenant_context(db, current_user.tenant_id)

    result = await db.execute(

        select(ConnectorConnection).where(

            ConnectorConnection.tenant_id == current_user.tenant_id,

            ConnectorConnection.provider == "salesforce",

            ConnectorConnection.status == "connected",

        )

    )

    connection = result.scalar_one_or_none()

    if not connection:

        raise HTTPException(

            status_code=404,

            detail="Salesforce account is not connected",

        )

    try:

        access_token = decrypt_token(connection.access_token_encrypted)

    except Exception as exc:

        raise HTTPException(

            status_code=500,

            detail="Unable to decrypt Salesforce credentials",

        ) from exc

    instance_url = (connection.scopes or {}).get("instance_url")

    if not instance_url:

        raise HTTPException(

            status_code=500,

            detail="Salesforce instance URL is missing",

        )

    return SalesforceConnector(

        access_token=access_token,

        instance_url=instance_url,

    )

@router.get("/accounts")

async def salesforce_accounts(

    limit: int = 100,

    current_user: User = Depends(get_current_user),

    db: AsyncSession = Depends(get_db),

):

    connector = await get_salesforce_connection(current_user, db)

    try:

        return await connector.get_accounts(limit)

    except CRMConnectorError as exc:

        raise HTTPException(status_code=502, detail=str(exc)) from exc

@router.get("/contacts")

async def salesforce_contacts(

    limit: int = 100,

    current_user: User = Depends(get_current_user),

    db: AsyncSession = Depends(get_db),

):

    connector = await get_salesforce_connection(current_user, db)

    try:

        return await connector.get_contacts(limit)

    except CRMConnectorError as exc:

        raise HTTPException(status_code=502, detail=str(exc)) from exc