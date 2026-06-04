"""
app/main.py
────────────
FastAPI application. On startup:
  1. Connects to MongoDB
  2. Seeds from init_data/events.json if collection is empty
  3. Creates indexes for fast querying
"""

import json
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.core.database import connect_db, close_db, get_events_col
from app.api.routes import router


INIT_DATA_PATH = os.getenv("INIT_DATA_PATH", "/app/init_data/events.json")


async def seed_database():
    """Load init_data/events.json into MongoDB if collection is empty."""
    col   = get_events_col()
    count = await col.count_documents({})
    if count > 0:
        print(f"  DB already has {count} events — skipping seed")
        return

    if not os.path.exists(INIT_DATA_PATH):
        print(f"  ⚠  Init data not found at {INIT_DATA_PATH} — skipping seed")
        return

    with open(INIT_DATA_PATH) as f:
        events = json.load(f)

    docs = [{**e, "_id": e["event_id"]} for e in events]
    result = await col.insert_many(docs, ordered=False)
    print(f"  ✅  Seeded {len(result.inserted_ids)} events from {INIT_DATA_PATH}")


async def create_indexes():
    col = get_events_col()
    await col.create_index("event_id",  unique=True)
    await col.create_index("store_id")
    await col.create_index("visitor_id")
    await col.create_index("timestamp")
    await col.create_index("event_type")
    await col.create_index([("store_id", 1), ("timestamp", -1)])
    await col.create_index([("store_id", 1), ("event_type", 1)])
    await col.create_index([("store_id", 1), ("is_staff", 1), ("timestamp", -1)])
    print("  ✅  Indexes created")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_db()
    await create_indexes()
    await seed_database()
    yield
    # Shutdown
    await close_db()


app = FastAPI(
    title="Store Intelligence API",
    description="Real-time retail analytics from CCTV event streams",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(router)


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc)},
    )
