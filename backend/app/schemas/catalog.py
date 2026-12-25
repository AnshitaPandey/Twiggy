from typing import List, Optional

from pydantic import BaseModel


class DishOut(BaseModel):
    id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: List[str]
    price: int
    prep_minutes: int
    rating: float
    eta_minutes: int
    blocked_reason: Optional[str] = None


class RestaurantOut(BaseModel):
    # The description is left out on purpose: it is untrusted text.
    id: str
    name: str
    city: str
    cuisine: str
    rating: float
    price_band: int
    accepting_orders: bool
    distance_km: float


class RestaurantResult(RestaurantOut):
    eta_minutes: int
    matching_dish_count: int
    top_dishes: List[DishOut]


class SearchResponse(BaseModel):
    city: str
    count: int
    restaurants: List[RestaurantResult]


class MenuResponse(BaseModel):
    restaurant: RestaurantOut
    hidden_unsafe_count: int
    dishes: List[DishOut]