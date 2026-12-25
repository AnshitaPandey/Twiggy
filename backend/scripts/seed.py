"""
Seed the database with the official Twiggy dataset.
120 restaurants + 3000 dishes.

Usage:
    cd backend
    python -m scripts.seed
    # or with force re-seed:
    python -m scripts.seed --force
"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import AsyncSession

# Make sure we can import app
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.catalog import ALLERGENS
from app.db.session import AsyncSessionLocal, engine
from app.models.restaurant import Restaurant
from app.models.dish import Dish


def find_dataset_dir() -> Path:
    """Locate the dataset directory (Docker or local)."""
    roots = [Path("/"), *Path(__file__).resolve().parents]
    for root in roots:
        path = root / "dataset" / "twiggy_genie_v1"
        if (path / "restaurants.json").exists() and (path / "dishes.json").exists():
            return path
    raise FileNotFoundError(
        "Could not find dataset. Expected restaurants.json + dishes.json "
        "under dataset/twiggy_genie_v1/"
    )


def valid_dishes(rows: list[dict]) -> list[dict]:
    """Drop dishes whose allergen data cannot be trusted, and say which."""
    good: list[dict] = []
    for row in rows:
        allergens = row.get("allergens")
        if isinstance(allergens, list) and all(a in ALLERGENS for a in allergens):
            good.append(row)
        else:
            print(f"   ⚠️  Rejected {row.get('id')}: bad allergens {allergens!r}")
    return good


async def clear_data(session: AsyncSession) -> None:
    """Delete all restaurants and dishes (cascade will clean related rows)."""
    print("🗑️  Clearing existing restaurants & dishes...")
    await session.execute(text("DELETE FROM dishes"))
    await session.execute(text("DELETE FROM restaurants"))
    await session.commit()
    print("   ✅ Cleared")


async def seed(force: bool = False) -> None:
    dataset_dir = find_dataset_dir()
    restaurants_path = dataset_dir / "restaurants.json"
    dishes_path = dataset_dir / "dishes.json"

    print(f"📂 Loading data from {dataset_dir}")

    with open(restaurants_path, encoding="utf-8") as f:
        restaurants_data = json.load(f)

    with open(dishes_path, encoding="utf-8") as f:
        dishes_data = valid_dishes(json.load(f))

    print(f"   Found {len(restaurants_data)} restaurants")
    print(f"   Found {len(dishes_data)} dishes")

    async with AsyncSessionLocal() as session:
        # Check if already seeded
        result = await session.execute(select(func.count()).select_from(Restaurant))
        existing_count = result.scalar_one()

        if existing_count > 0 and not force:
            print(f"⚠️  Database already has {existing_count} restaurants. Skipping seed.")
            print("   To re-seed, run with --force")
            return

        if existing_count > 0 and force:
            await clear_data(session)

        # Insert restaurants
        print("🍽️  Inserting restaurants...")
        for r in restaurants_data:
            restaurant = Restaurant(
                id=r["id"],
                name=r["name"],
                city=r["city"],
                cuisine=r["cuisine"],
                description=r.get("description"),
                lat=float(r["lat"]),
                lng=float(r["lng"]),
                rating=float(r.get("rating", 0.0)),
                open_hours=r.get("open_hours"),
                is_open=bool(r.get("is_open", True)),
                price_band=int(r.get("price_band", 2)),
            )
            session.add(restaurant)

        await session.flush()
        print(f"   ✅ {len(restaurants_data)} restaurants inserted")

        # Insert dishes in batches
        print("🍛 Inserting dishes...")
        batch_size = 500
        for i in range(0, len(dishes_data), batch_size):
            batch = dishes_data[i : i + batch_size]
            for d in batch:
                dish = Dish(
                    id=d["id"],
                    restaurant_id=d["restaurant_id"],
                    name=d["name"],
                    veg_type=d["veg_type"],
                    jain_friendly=bool(d.get("jain_friendly", False)),
                    spice_level=int(d.get("spice_level", 0)),
                    allergens=d["allergens"],
                    price=int(d["price"]),
                    prep_minutes=int(d.get("prep_minutes", 15)),
                    rating=float(d.get("rating", 0.0)),
                )
                session.add(dish)
            await session.flush()
            print(f"   ... {min(i + batch_size, len(dishes_data))}/{len(dishes_data)}")

        await session.commit()
        print(f"   ✅ {len(dishes_data)} dishes inserted")
        print("🎉 Seed completed successfully!")


async def verify() -> None:
    """Print counts to confirm seeding worked."""
    async with AsyncSessionLocal() as session:
        r_count = (await session.execute(select(func.count()).select_from(Restaurant))).scalar_one()
        d_count = (await session.execute(select(func.count()).select_from(Dish))).scalar_one()
        open_count = (
            await session.execute(
                select(func.count()).select_from(Restaurant).where(Restaurant.is_open == True)
            )
        ).scalar_one()

        print("\n📊 Verification")
        print(f"   Restaurants : {r_count} (expected 120)")
        print(f"   Open        : {open_count}")
        print(f"   Dishes      : {d_count} (expected 3000)")

        if r_count == 120 and d_count == 3000:
            print("   ✅ Counts look correct")
        else:
            print("   ⚠️  Counts do not match expected values")


async def main() -> None:
    parser = argparse.ArgumentParser(description="Seed Twiggy database")
    parser.add_argument("--force", action="store_true", help="Clear existing data and re-seed")
    parser.add_argument("--verify-only", action="store_true", help="Only run verification")
    args = parser.parse_args()

    if args.verify_only:
        await verify()
        await engine.dispose()
        return

    await seed(force=args.force)
    await verify()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())