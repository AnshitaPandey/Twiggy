from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class CartItemAdd(BaseModel):
    dish_id: str = Field(..., min_length=1, max_length=10)
    quantity: int = Field(default=1, ge=0, le=20)
    mode: Literal["add", "set"] = "add"
    replace_cart: bool = False


class CartItemUpdate(BaseModel):
    quantity: int = Field(..., ge=0, le=20)


class CartLine(BaseModel):
    dish_id: str
    name: str
    quantity: int
    unit_price: int
    line_total: int
    blocked_reason: Optional[str] = None


class CartOut(BaseModel):
    restaurant_id: Optional[str] = None
    restaurant_name: Optional[str] = None
    items: List[CartLine] = Field(default_factory=list)
    subtotal: int = 0
    total: int = 0
    eta_minutes: Optional[int] = None
    warnings: List[str] = Field(default_factory=list)