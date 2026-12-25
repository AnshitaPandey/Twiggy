from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, StrictBool


class PreviewRequest(BaseModel):
    exclude_allergens: List[str] = Field(default_factory=list)
    max_total: Optional[int] = Field(default=None, ge=1)


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(..., min_length=1, max_length=100)
    confirm_high_value: StrictBool = False  # "yes" or 1 is not a confirmation


class OrderLine(BaseModel):
    dish_id: str
    name: str
    quantity: int
    unit_price: int
    line_total: int


class PreviewOut(BaseModel):
    confirmation_id: str
    expires_at: datetime
    restaurant_id: str
    restaurant_name: str
    items: List[OrderLine]
    total: int
    eta_minutes: int
    delivery_address: dict
    high_value: bool
    warnings: List[str] = Field(default_factory=list)


class StatusEvent(BaseModel):
    status: str
    at: datetime


class OrderOut(BaseModel):
    order_id: UUID
    status: str
    restaurant_id: Optional[str] = None
    restaurant_name: Optional[str] = None
    items: List[OrderLine]
    total: int
    eta_minutes: Optional[int] = None
    delivery_address: Optional[dict] = None
    placed_at: datetime
    delivered_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    can_cancel: bool
    timeline: List[StatusEvent]


class OrderList(BaseModel):
    count: int
    orders: List[OrderOut]