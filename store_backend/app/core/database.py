"""
app/core/database.py
─────────────────────
MongoDB connection using motor (async driver).
"""

import os
from motor.motor_asyncio import AsyncIOMotorClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongo:27017")
DB_NAME   = os.getenv("DB_NAME", "store_intelligence")

client: AsyncIOMotorClient = None


async def connect_db():
    global client
    client = AsyncIOMotorClient(MONGO_URI)
    print(f"✅  MongoDB connected: {MONGO_URI}/{DB_NAME}")


async def close_db():
    global client
    if client:
        client.close()


def get_db():
    return client[DB_NAME]


def get_events_col():
    return get_db()["events"]
