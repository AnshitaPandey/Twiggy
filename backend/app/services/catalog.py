from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.catalog import cuisine_filter, normalize_city, with_extra_allergens
from app.core.config import settings
from app.core.errors import AppError
from app.guardrails.availability import accepting_orders
from app.guardrails.diet import blocked_reason
from app.models.dish import Dish
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.catalog import (
    DishOut,
    MenuResponse,
    RestaurantOut,
    RestaurantResult,
    SearchResponse,
)
from app.services.eta import distance_km, eta_minutes
from app.services.matching import DishFilters, match_dishes

TOP_DISHES = 5


async def delivery_point(db: AsyncSession, user: User, city: str) -> tuple[float, float]:
    """The user's saved coordinates, or the city centre when browsing elsewhere."""
    address = user.address or {}
    if city == user.city:
        try:
            return float(address["lat"]), float(address["lng"])
        except (KeyError, TypeError, ValueError):
            pass  # no usable saved coordinates: use the city centre
    result = await db.execute(
        select(func.avg(Restaurant.lat), func.avg(Restaurant.lng)).where(Restaurant.city == city)
    )
    lat, lng = result.one()
    if lat is None or lng is None:
        raise AppError("NO_RESTAURANTS", f"No restaurants loaded for {city}.", 503)
    return float(lat), float(lng)


def _restaurant_out(restaurant: Restaurant, km: float) -> RestaurantOut:
    return RestaurantOut(
        id=restaurant.id,
        name=restaurant.name,
        city=restaurant.city,
        cuisine=restaurant.cuisine,
        rating=restaurant.rating,
        price_band=restaurant.price_band,
        accepting_orders=accepting_orders(
            restaurant.is_open, restaurant.open_hours, settings.ENFORCE_OPEN_HOURS
        ),
        distance_km=round(km, 2),
    )


def _dish_out(dish: Dish, eta: int, reason: Optional[str] = None) -> DishOut:
    return DishOut(
        id=dish.id,
        name=dish.name,
        veg_type=dish.veg_type,
        jain_friendly=dish.jain_friendly,
        spice_level=dish.spice_level,
        allergens=dish.allergens,
        price=dish.price,
        prep_minutes=dish.prep_minutes,
        rating=dish.rating,
        eta_minutes=eta,
        blocked_reason=reason,
    )


async def search_restaurants(
    db: AsyncSession,
    user: User,
    filters: DishFilters,
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    min_rating: Optional[float] = None,
    open_only: bool = True,
    limit: int = 10,
    exclude_allergens: Optional[list[str]] = None,
    name: Optional[str] = None,
) -> SearchResponse:
    allergens = with_extra_allergens(user.allergens, exclude_allergens)
    wanted = city or user.city
    if not wanted:
        raise AppError("CITY_REQUIRED", "Set a city in your profile or pass one.")
    try:
        wanted = normalize_city(wanted)
    except ValueError as error:
        raise AppError("UNSUPPORTED_CITY", str(error), 422)

    lat, lng = await delivery_point(db, user, wanted)
    query = (
        select(Restaurant)
        .where(Restaurant.city == wanted)
        .options(selectinload(Restaurant.dishes))
    )
    cuisine = cuisine_filter(cuisine, user.diet)
    if cuisine:
        query = query.where(func.lower(Restaurant.cuisine) == cuisine)
    wanted_name = (name or "").strip().lower()
    if wanted_name:
        query = query.where(func.lower(Restaurant.name).contains(wanted_name, autoescape=True))
    if min_rating is not None:
        query = query.where(Restaurant.rating >= min_rating)
    restaurants = (await db.execute(query)).scalars().all()

    results: list[RestaurantResult] = []
    for restaurant in restaurants:
        km = distance_km(lat, lng, restaurant.lat, restaurant.lng)
        base = _restaurant_out(restaurant, km)
        # A restaurant asked for by name is reported even if closed or nothing is safe.
        if open_only and not wanted_name and not base.accepting_orders:
            continue
        matches = match_dishes(
            restaurant.dishes,
            user.diet,
            allergens,
            filters,
            km,
            settings.DELIVERY_SPEED_KMH,
        )
        if not matches and not wanted_name:
            continue
        results.append(
            RestaurantResult(
                **base.model_dump(),
                eta_minutes=min(
                    (eta for _, eta in matches),
                    default=eta_minutes(0, km, settings.DELIVERY_SPEED_KMH),
                ),
                matching_dish_count=len(matches),
                top_dishes=[_dish_out(dish, eta) for dish, eta in matches[:TOP_DISHES]],
            )
        )

    results.sort(key=lambda item: (-item.rating, item.eta_minutes, item.id))
    if filters.sort_by in {"price_high", "price_low"}:
        sign = -1 if filters.sort_by == "price_high" else 1
        results.sort(key=lambda r: sign * r.top_dishes[0].price if r.top_dishes else 10**9)
    if wanted_name:
        results.sort(key=lambda item: item.name.lower() != wanted_name)  # exact name first
    results = results[:limit]
    return SearchResponse(city=wanted, count=len(results), restaurants=results)


async def get_menu(
    db: AsyncSession, user: User, restaurant_id: str, include_unsafe: bool = False,
    exclude_allergens: Optional[list[str]] = None,
) -> MenuResponse:
    allergens = with_extra_allergens(user.allergens, exclude_allergens)
    result = await db.execute(
        select(Restaurant)
        .where(Restaurant.id == restaurant_id.upper())
        .options(selectinload(Restaurant.dishes))
    )
    restaurant = result.scalar_one_or_none()
    if restaurant is None:
        raise AppError("RESTAURANT_NOT_FOUND", f"No restaurant {restaurant_id}.", 404)

    lat, lng = await delivery_point(db, user, restaurant.city)
    km = distance_km(lat, lng, restaurant.lat, restaurant.lng)
    dishes: list[DishOut] = []
    hidden = 0
    for dish in sorted(restaurant.dishes, key=lambda item: item.id):
        reason = blocked_reason(
            user.diet, allergens, dish.veg_type, dish.jain_friendly, dish.allergens
        )
        if reason and not include_unsafe:
            hidden += 1
            continue
        eta = eta_minutes(dish.prep_minutes, km, settings.DELIVERY_SPEED_KMH)
        dishes.append(_dish_out(dish, eta, reason))

    return MenuResponse(
        restaurant=_restaurant_out(restaurant, km), hidden_unsafe_count=hidden, dishes=dishes
    )