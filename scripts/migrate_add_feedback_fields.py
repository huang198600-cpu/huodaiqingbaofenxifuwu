#!/usr/bin/env python3
"""
Add feedback fields to existing database.
Run this once to migrate existing databases.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from sqlalchemy import inspect, text
from src.models.database import async_engine


async def migrate():
    """Add feedback columns to tenders table if they don't exist."""
    async with async_engine.begin() as conn:
        # Use SQLAlchemy inspector for database-agnostic column detection
        inspector = inspect(conn)
        columns = [col['name'] for col in await inspector.get_columns('tenders')]

        if 'is_useful' not in columns:
            print("Adding feedback fields...")
            await conn.execute(text(
                "ALTER TABLE tenders ADD COLUMN is_useful BOOLEAN"
            ))
            await conn.execute(text(
                "ALTER TABLE tenders ADD COLUMN feedback_reason VARCHAR(200)"
            ))
            await conn.execute(text(
                "ALTER TABLE tenders ADD COLUMN feedback_time DATETIME"
            ))
            await conn.execute(text(
                "ALTER TABLE tenders ADD COLUMN feedback_source VARCHAR(50) DEFAULT 'dingtalk'"
            ))
            print("✅ Migration complete")
        else:
            print("ℹ️  Feedback fields already exist")


if __name__ == "__main__":
    asyncio.run(migrate())
