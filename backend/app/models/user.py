import uuid
from datetime import datetime
from typing import Optional, List

from sqlalchemy import String, Integer, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)

    # Profile / preferences
    diet: Mapped[str] = mapped_column(String(20), nullable=False, default="veg")  # veg | nonveg | jain | eggetarian
    allergens: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    default_budget: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    address: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)  # {line1, line2, lat, lng, pincode}

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_eval_user: Mapped[bool] = mapped_column(Boolean, default=False)  # created via /api/eval/token

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    cart: Mapped[Optional["Cart"]] = relationship(
        "Cart", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    orders: Mapped[List["Order"]] = relationship(
        "Order", back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User {self.email} diet={self.diet}>"