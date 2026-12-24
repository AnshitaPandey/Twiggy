import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import EvalTokenRequest, UserSignup, UserUpdate


async def get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def get_user_by_id(db: AsyncSession, user_id: uuid.UUID) -> Optional[User]:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def create_user(db: AsyncSession, data: UserSignup) -> User:
    existing = await get_user_by_email(db, data.email)
    if existing:
        raise ValueError("Email already registered")

    user = User(
        email=data.email.lower(),
        password_hash=hash_password(data.password),
        name=data.name,
        diet=data.diet,
        allergens=data.allergens or [],
        default_budget=data.default_budget,
        city=data.city,
        address=data.address,
        is_eval_user=False,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


async def authenticate_user(db: AsyncSession, email: str, password: str) -> Optional[User]:
    user = await get_user_by_email(db, email.lower())
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    if not user.is_active:
        return None
    return user


async def update_user(db: AsyncSession, user: User, data: UserUpdate) -> User:
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    await db.flush()
    await db.refresh(user)
    return user


async def create_eval_user(db: AsyncSession, data: EvalTokenRequest) -> User:
    """
    Create a fresh disposable user for evaluation / MCP testing.
    Email is generated so it never collides with real users.
    """
    unique = uuid.uuid4().hex[:12]
    email = f"eval_{unique}@twiggy.local"

    user = User(
        email=email,
        password_hash=hash_password(uuid.uuid4().hex),  # random unusable password
        name=data.name or f"Eval User ({data.diet})",
        diet=data.diet,
        allergens=data.allergens or [],
        default_budget=data.budget,
        city=data.city,
        address={
            "line1": "Eval Address",
            "city": data.city,
            "lat": 12.9716,   # default Bengaluru coords; can be improved later
            "lng": 77.5946,
        },
        is_eval_user=True,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


def issue_tokens(user: User) -> dict:
    access = create_access_token(subject=str(user.id))
    refresh = create_refresh_token(subject=str(user.id))
    return {
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
    }