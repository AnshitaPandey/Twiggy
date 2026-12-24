from datetime import datetime
from typing import Optional, List

from sqlalchemy import String, Float, Boolean, Integer, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base


class Dish(Base):
    __tablename__ = "dishes"

    id: Mapped[str] = mapped_column(String(10), primary_key=True)  # D0001 ... D3000
    restaurant_id: Mapped[str] = mapped_column(
        String(10), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    veg_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # veg | egg | nonveg
    jain_friendly: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    spice_level: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # 0-5
    allergens: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    price: Mapped[int] = mapped_column(Integer, nullable=False)  # in rupees
    prep_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    rating: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    restaurant: Mapped["Restaurant"] = relationship("Restaurant", back_populates="dishes")

    def __repr__(self) -> str:
        return f"<Dish {self.id} {self.name}>"