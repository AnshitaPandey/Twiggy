from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import CurrentUser
from app.core.security import create_access_token, decode_token
from app.db.session import get_db
from app.schemas.auth import (
    EvalTokenRequest,
    EvalTokenResponse,
    Token,
    UserLogin,
    UserOut,
    UserSignup,
    UserUpdate,
)
from app.services.auth import (
    authenticate_user,
    create_eval_user,
    create_user,
    issue_tokens,
    update_user,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/signup", response_model=Token, status_code=status.HTTP_201_CREATED)
async def signup(data: UserSignup, db: AsyncSession = Depends(get_db)):
    try:
        user = await create_user(db, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return issue_tokens(user)


@router.post("/login", response_model=Token)
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    user = await authenticate_user(db, data.email, data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    return issue_tokens(user)


@router.post("/refresh", response_model=Token)
async def refresh_token(refresh_token: str, db: AsyncSession = Depends(get_db)):
    payload = decode_token(refresh_token)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    from app.services.auth import get_user_by_id
    import uuid

    try:
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, KeyError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user = await get_user_by_id(db, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    return issue_tokens(user)


@router.get("/me", response_model=UserOut)
async def get_me(current_user: CurrentUser):
    return current_user


@router.patch("/me", response_model=UserOut)
async def update_me(
    data: UserUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    user = await update_user(db, current_user, data)
    return user


@router.post("/eval/token", response_model=EvalTokenResponse, tags=["eval"])
async def create_eval_token(data: EvalTokenRequest, db: AsyncSession = Depends(get_db)):
    """
    Create a fresh user with the given profile and return a usable Bearer token.
    Used by evaluation scripts and for connecting Claude / Cursor / MCP Inspector.
    """
    user = await create_eval_user(db, data)
    tokens = issue_tokens(user)
    return EvalTokenResponse(
        token=tokens["access_token"],
        user_id=user.id,
        profile=UserOut.model_validate(user),
    )