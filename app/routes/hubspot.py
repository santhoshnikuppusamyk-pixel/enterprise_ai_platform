from datetime import datetime, timedelta, timezone

from uuid import UUID

import httpx

from fastapi import APIRouter, Depends, HTTPException

from fastapi.responses import RedirectResponse

from sqlalchemy import select

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.routes import get_current_user

from app.config import settings

from app.connectors.crypto import encrypt_token, decrypt_token

from app.connectors.crm import HubSpotConnector, CRMConnectorError

from app.db.models import ConnectorConnection, User

from app.db.postgres import get_db, set_tenant_context

from app.routes.salesforce import create_state, verify_state

router = APIRouter(prefix="/connectors/hubspot", tags=["HubSpot"])

@router.get("/authorize")

async def hubspot_authorize(

    current_user: User = Depends(get_current_user),

):

    if not settings.hubspot_client_id or not settings.hubspot_client_secret:

        raise HTTPException(

            status_code=503,

            detail="HubSpot OAuth credentials are not configured",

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

    params = httpx.QueryParams({

        "client_id": settings.hubspot_client_id,

        "redirect_uri": settings.hubspot_redirect_uri,

        "scope": "oauth crm.objects.contacts.read crm.objects.companies.read",

        "state": state,

    })

    return RedirectResponse(

        f"https://app.hubspot.com/oauth/authorize?{params}"

    )

@router.get("/callback")

async def hubspot_callback(

    code: str | None = None,

    state: str | None = None,

    error: str | None = None,

    db: AsyncSession = Depends(get_db),

):

    if error:

        raise HTTPException(

            status_code=400,

            detail="HubSpot authorization was denied or failed",

        )

    if not code or not state:

        raise HTTPException(

            status_code=400,

            detail="HubSpot authorization code or state is missing",

        )

    if not settings.hubspot_client_id or not settings.hubspot_client_secret:

        raise HTTPException(

            status_code=503,

            detail="HubSpot OAuth credentials are not configured",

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

    if user_result.scalar_one_or_none() is None:

        raise HTTPException(

            status_code=401,

            detail="User is no longer active",

        )

    try:

        async with httpx.AsyncClient(timeout=20.0) as client:

            response = await client.post(

                "https://api.hubapi.com/oauth/v3/token",

                data={

                    "grant_type": "authorization_code",

                    "code": code,

                    "redirect_uri": settings.hubspot_redirect_uri,

                    "client_id": settings.hubspot_client_id,

                    "client_secret": settings.hubspot_client_secret,

                },

                headers={

                    "Content-Type": "application/x-www-form-urlencoded",

                    "Accept": "application/json",

                },

            )

            response.raise_for_status()

            token_data = response.json()

    except httpx.HTTPStatusError as exc:

        raise HTTPException(

            status_code=502,

            detail="HubSpot rejected the authorization code",

        ) from exc

    except httpx.RequestError as exc:

        raise HTTPException(

            status_code=502,

            detail="Unable to reach HubSpot token service",

        ) from exc

    access_token = token_data.get("access_token")

    refresh_token = token_data.get("refresh_token")

    if not access_token:

        raise HTTPException(

            status_code=502,

            detail="HubSpot returned an invalid token response",

        )

    result = await db.execute(

        select(ConnectorConnection).where(

            ConnectorConnection.tenant_id == tenant_id,

            ConnectorConnection.provider == "hubspot",

        )

    )

    connection = result.scalar_one_or_none()

    expires_in = int(token_data.get("expires_in", 1800))

    expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

    if connection is None:

        connection = ConnectorConnection(

            tenant_id=tenant_id,

            provider="hubspot",

            access_token_encrypted=encrypt_token(access_token),

            refresh_token_encrypted=(

                encrypt_token(refresh_token) if refresh_token else None

            ),

            token_expires_at=expires_at,

            external_account_id=str(token_data.get("hub_id", "")) or None,

            scopes={

                "scopes": token_data.get("scopes", []),

            },

            status="connected",

        )

        db.add(connection)

    else:

        connection.access_token_encrypted = encrypt_token(access_token)

        if refresh_token:

            connection.refresh_token_encrypted = encrypt_token(refresh_token)

        connection.token_expires_at = expires_at

        connection.external_account_id = (

            str(token_data.get("hub_id"))

            if token_data.get("hub_id") is not None

            else connection.external_account_id

        )

        connection.scopes = {

            "scopes": token_data.get("scopes", []),

        }

        connection.status = "connected"

    await db.commit()

    return {

        "status": "connected",

        "provider": "hubspot",

        "message": "HubSpot account connected successfully",

    }

async def get_hubspot_connection(

    current_user: User,

    db: AsyncSession,

):

    await set_tenant_context(db, current_user.tenant_id)

    result = await db.execute(

        select(ConnectorConnection).where(

            ConnectorConnection.tenant_id == current_user.tenant_id,

            ConnectorConnection.provider == "hubspot",

            ConnectorConnection.status == "connected",

        )

    )

    connection = result.scalar_one_or_none()

    if connection is None:

        raise HTTPException(

            status_code=404,

            detail="HubSpot account is not connected",

        )

    try:

        access_token = decrypt_token(connection.access_token_encrypted)

    except Exception as exc:

        raise HTTPException(

            status_code=500,

            detail="Unable to decrypt HubSpot credentials",

        ) from exc

    return HubSpotConnector(access_token=access_token)

@router.get("/contacts")

async def hubspot_contacts(

    limit: int = 100,

    current_user: User = Depends(get_current_user),

    db: AsyncSession = Depends(get_db),

):

    connector = await get_hubspot_connection(current_user, db)

    try:

        return await connector.get_contacts(limit)

    except CRMConnectorError as exc:

        raise HTTPException(status_code=502, detail=str(exc)) from exc

@router.get("/companies")

async def hubspot_companies(

    limit: int = 100,

    current_user: User = Depends(get_current_user),

    db: AsyncSession = Depends(get_db),

):

    connector = await get_hubspot_connection(current_user, db)

    try:

        return await connector.get_companies(limit)

    except CRMConnectorError as exc:

        raise HTTPException(status_code=502, detail=str(exc)) from exc