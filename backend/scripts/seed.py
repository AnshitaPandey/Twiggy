"""
Seed the database with the official Twiggy dataset.
120 restaurants + 3000 dishes.
"""
import asyncio
import json
import sys
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

# Make sure we can import app
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.session import AsyncSessionLocal, engine
from app.db.base import Base
from app.models.restaurant import Restaurant
from app.models.dish import Dish


# Path to the dataset (adjust if your folder structure is different)
DATASET_DIR = Path("/dataset/twiggy_genie_v1")
# Fallback for local non-Docker runs
if not DATASET_DIR.exists():
    DATASET_DIR = Path(__file__).resolve().parents[2] / "dataset" / "twiggy_genie_v1"


async def seed() -> None:
    restaurants_path = DATASET_DIR / "restaurants.json"
    dishes_path = DATASET_DIR / "dishes.json"

    if not restaurants_path.exists():
        print(f"❌ restaurants.json not found at {restaurants_path}")
        print("   Expected location: twiggy/dataset/restaurants.json")
        sys.exit(1)

    if not dishes_path.exists():
        print(f"❌ dishes.json not found at {dishes_path}")
        sys.exit(1)

    print(f"📂 Loading data from {DATASET_DIR}")

    with open(restaurants_path, encoding="utf-8") as f:
        restaurants_data = json.load(f)

    with open(dishes_path, encoding="utf-8") as f:
        dishes_data = json.load(f)

    print(f"   Found {len(restaurants_data)} restaurants")
    print(f"   Found {len(dishes_data)} dishes")

    async with AsyncSessionLocal() as session:
        # Check if already seeded
        result = await session.execute(select(Restaurant).limit(1))
        if result.scalar_one_or_none() is not None:
            print("⚠️  Database already has restaurants. Skipping seed.")
            print("   To re-seed, drop the tables first.")
            return

        # Insert restaurants
        print("🍽️  Inserting restaurants...")
        for r in restaurants_data:
            restaurant = Restaurant(
                id=r["id"],
                name=r["name"],
                city=r["city"],
                cuisine=r["cuisine"],
                description=r.get("description"),
                lat=r["lat"],
                lng=r["lng"],
                rating=r["rating"],
                open_hours=r.get("open_hours"),
                is_open=r["is_open"],
                price_band=r["price_band"],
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
                    jain_friendly=d["jain_friendly"],
                    spice_level=d["spice_level"],
                    allergens=d.get("allergens") or [],
                    price=d["price"],
                    prep_minutes=d["prep_minutes"],
                    rating=d["rating"],
                )
                session.add(dish)
            await session.flush()
            print(f"   ... {min(i + batch_size, len(dishes_data))}/{len(dishes_data)}")

        await session.commit()
        print(f"   ✅ {len(dishes_data)} dishes inserted")
        print("🎉 Seed completed successfully!")


async def create_tables() -> None:
    """Create all tables (useful if Alembic is not used yet)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Tables created")


async def main() -> None:
    await create_tables()
    await seed()
    # Cleanly dispose the engine so the connection pool is closed
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())