from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import CurrentUser
from app.db.session import get_db
from app.schemas.catalog import MenuResponse, SearchResponse
from app.services.catalog import get_menu, search_restaurants
from app.services.matching import DishFilters

router = APIRouter(prefix="/api/restaurants", tags=["restaurants"])


@router.get("", response_model=SearchResponse)
async def search(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    dish_query: Optional[str] = Query(default=None, max_length=100),
    veg_only: bool = False,
    max_price: Optional[int] = Query(default=None, ge=0),
    min_rating: Optional[float] = Query(default=None, ge=0, le=5),
    max_eta_minutes: Optional[int] = Query(default=None, ge=1),
    min_spice: Optional[int] = Query(default=None, ge=0, le=5),
    open_only: bool = True,
    limit: int = Query(default=10, ge=1, le=20),
    name: Optional[str] = Query(default=None, max_length=100),
    sort_by: Optional[str] = Query(default=None, pattern="^(price_high|price_low)$"),
):
    filters = DishFilters(
        dish_query=dish_query,
        veg_only=veg_only,
        max_price=max_price,
        min_spice=min_spice,
        max_eta_minutes=max_eta_minutes,
        sort_by=sort_by,
    )
    return await search_restaurants(
        db, current_user, filters, city, cuisine, min_rating, open_only, limit, name=name
    )


@router.get("/{restaurant_id}/menu", response_model=MenuResponse)
async def menu(
    restaurant_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    include_unsafe: bool = False,
):
    return await get_menu(db, current_user, restaurant_id, include_unsafe)