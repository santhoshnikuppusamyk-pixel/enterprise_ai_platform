from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status

from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from sqlalchemy import select

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.schemas import (

    LoginRequest,

    RegisterRequest,

    RegisterResponse,

    TokenResponse,

    UserResponse,

)

from app.auth.security import (

    create_access_token,

    decode_access_token,

    hash_password,

    verify_password,

)

from app.db.models import Tenant, User

from app.db.postgres import get_db, set_tenant_context

router = APIRouter(prefix="/auth", tags=["authentication"])

bearer_scheme = HTTPBearer(auto_error=False)

@router.post(

    "/register",

    response_model=RegisterResponse,

    status_code=status.HTTP_201_CREATED,

)

async def register(

    request: RegisterRequest,

    db: AsyncSession = Depends(get_db),

):

    email = request.email.strip().lower()

    async with db.begin():

        tenant_id = uuid4()

        # Set tenant context BEFORE inserting the tenant.

        await set_tenant_context(db, tenant_id)

        tenant = Tenant(

            id=tenant_id,

            name=request.tenant_name.strip(),

        )

        db.add(tenant)

        await db.flush()

        user = User(

            tenant_id=tenant_id,

            email=email,

            password_hash=hash_password(request.password),

        )

        db.add(user)

        await db.flush()

        response = RegisterResponse(

            message="Tenant and user registered successfully",

            tenant_id=tenant.id,

            user_id=user.id,

        )

    return response

@router.post("/login", response_model=TokenResponse)

async def login(

    request: LoginRequest,

    db: AsyncSession = Depends(get_db),

):

    email = request.email.strip().lower()

    async with db.begin():

        await set_tenant_context(db, request.tenant_id)

        result = await db.execute(

            select(User).where(

                User.tenant_id == request.tenant_id,

                User.email == email,

                User.is_active.is_(True),

            )

        )

        user = result.scalar_one_or_none()

        if user is None or not verify_password(

            request.password,

            user.password_hash,

        ):

            raise HTTPException(

                status_code=status.HTTP_401_UNAUTHORIZED,

                detail="Invalid tenant ID, email or password",

            )

        token = create_access_token(

            subject=str(user.id),

            tenant_id=str(user.tenant_id),

        )

    return TokenResponse(access_token=token)

async def get_current_user(

    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),

    db: AsyncSession = Depends(get_db),

) -> User:

    if credentials is None:

        raise HTTPException(

            status_code=status.HTTP_401_UNAUTHORIZED,

            detail="Authentication required",

        )

    claims = decode_access_token(credentials.credentials)

    if not claims or not claims.get("sub") or not claims.get("tenant_id"):

        raise HTTPException(

            status_code=status.HTTP_401_UNAUTHORIZED,

            detail="Invalid or expired access token",

        )

    try:

        user_id = UUID(claims["sub"])

        tenant_id = UUID(claims["tenant_id"])

    except (ValueError, TypeError):

        raise HTTPException(

            status_code=status.HTTP_401_UNAUTHORIZED,

            detail="Invalid token claims",

        )

    await set_tenant_context(db, tenant_id)

    result = await db.execute(

        select(User).where(

            User.id == user_id,

            User.tenant_id == tenant_id,

            User.is_active.is_(True),

        )

    )

    user = result.scalar_one_or_none()

    if user is None:

        raise HTTPException(

            status_code=status.HTTP_401_UNAUTHORIZED,

            detail="User not found or inactive",

        )

    return user

@router.get("/me", response_model=UserResponse)

async def get_me(

    current_user: User = Depends(get_current_user),

):

    return UserResponse(

        id=current_user.id,

        tenant_id=current_user.tenant_id,

        email=current_user.email,

        is_active=current_user.is_active,

    )