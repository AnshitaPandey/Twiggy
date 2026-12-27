import uuid
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.auth import EvalTokenRequest, UserSignup, UserUpdate


async def get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
    result = await db.execute(select(User).where(User.email == email.lower()))
    return result.scalar_one_or_none()


async def get_user_by_id(db: AsyncSession, user_id: uuid.UUID) -> Optional[User]:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def _save(db: AsyncSession, user: User) -> User:
    # Commit before the response is built, so a returned token is usable at once.
    await db.commit()
    await db.refresh(user)
    return user


async def create_user(db: AsyncSession, data: UserSignup) -> User:
    if await get_user_by_email(db, data.email):
        raise ValueError("Email already registered")

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        name=data.name,
        diet=data.diet,
        allergens=data.allergens,
        default_budget=data.default_budget,
        city=data.city,
        address=await _with_coords(db, data.address, data.city or "Bengaluru"),
        is_eval_user=False,
    )
    db.add(user)
    try:
        return await _save(db, user)
    except IntegrityError:
        # Two signups with the same email arrived together.
        await db.rollback()
        raise ValueError("Email already registered")


async def authenticate_user(db: AsyncSession, email: str, password: str) -> Optional[User]:
    user = await get_user_by_email(db, email)
    if not user or not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


async def update_user(db: AsyncSession, user: User, data: UserUpdate) -> User:
    update_data = data.model_dump(exclude_unset=True)
    # A saved address belongs to the old city, so drop it when only the city changes.
    city_changed = "city" in update_data and update_data["city"] != user.city
    if city_changed and "address" not in update_data:
        update_data["address"] = None
    if update_data.get("address"):
        city = update_data.get("city") or user.city or "Bengaluru"
        update_data["address"] = await _with_coords(db, update_data["address"], city)
    for field, value in update_data.items():
        setattr(user, field, value)
    return await _save(db, user)


async def _city_address(db: AsyncSession, city: str) -> dict:
    """Default delivery point: the centre of the city's seeded restaurants."""
    result = await db.execute(
        select(func.avg(Restaurant.lat), func.avg(Restaurant.lng)).where(Restaurant.city == city)
    )
    lat, lng = result.one()
    address: dict = {"line1": "Eval Address", "city": city}
    if lat is not None and lng is not None:
        address.update(lat=round(float(lat), 6), lng=round(float(lng), 6))
    return address


async def _with_coords(db: AsyncSession, address: dict, city: str) -> dict:
    """Keep the typed address; use the city centre when no coordinates are given."""
    return {**await _city_address(db, city), **address, "city": city}


async def create_eval_user(db: AsyncSession, data: EvalTokenRequest) -> User:
    """Create a fresh disposable user for evaluation and MCP testing."""
    user = User(
        email=f"eval_{uuid.uuid4().hex[:12]}@twiggy.local",
        password_hash=hash_password(uuid.uuid4().hex),  # random, unusable password
        name=data.name or f"Eval User ({data.diet})",
        diet=data.diet,
        allergens=data.allergens,
        default_budget=data.budget,
        city=data.city,
        address=await _city_address(db, data.city),
        is_eval_user=True,
        is_active=True,
    )
    db.add(user)
    return await _save(db, user)


def issue_tokens(user: User) -> dict:
    return {
        "access_token": create_access_token(subject=str(user.id)),
        "refresh_token": create_refresh_token(subject=str(user.id)),
        "token_type": "bearer",
    }