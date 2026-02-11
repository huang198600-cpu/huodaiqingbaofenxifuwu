#!/usr/bin/env python3
"""
Sync feedback from DingTalk spreadsheet to database.
Run this script periodically (every 30 minutes via cron).
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime, timedelta
from sqlalchemy import select
from src.models.database import TenderTable, async_session_maker
from src.services.feedback_reader import fetch_feedback_from_dingtalk


async def sync_feedback_to_db(feedback_records: list) -> int:
    """
    Sync feedback records to database.

    Args:
        feedback_records: List of feedback records from fetch_feedback_from_dingtalk

    Returns:
        Number of records updated
    """
    if not feedback_records:
        print("ℹ️  No feedback records to sync")
        return 0

    updated_count = 0

    async with async_session_maker() as session:
        for record in feedback_records:
            source_url = record["source_url"]

            # Find matching tender by source_url
            stmt = select(TenderTable).where(TenderTable.source_url == source_url)
            result = await session.execute(stmt)
            tender = result.scalar_one_or_none()

            if not tender:
                print(f"⚠️  URL not found in DB: {source_url[:60]}...")
                continue

            # Update feedback fields
            tender.is_useful = record["is_useful"]
            tender.feedback_time = record["feedback_time"]
            tender.feedback_source = "dingtalk"

            if record.get("feedback_reason"):
                tender.feedback_reason = record["feedback_reason"]

            updated_count += 1
            print(f"✓ Updated: {tender.title[:50]}... (useful={record['is_useful']})")

        await session.commit()

    return updated_count


async def main():
    """Main sync function."""
    print("\n" + "="*70)
    print("Feedback Sync from DingTalk")
    print("="*70)

    # Get last sync time (30 minutes ago)
    since = datetime.now() - timedelta(minutes=30)

    print(f"\n📥 Fetching feedback since: {since.strftime('%Y-%m-%d %H:%M')}")

    # Fetch feedback from DingTalk
    feedback_records = await fetch_feedback_from_dingtalk(since)

    if not feedback_records:
        print("ℹ️  No new feedback found")
        return

    print(f"✅ Found {len(feedback_records)} feedback records")

    # Sync to database
    print(f"\n📝 Syncing to database...")
    updated = await sync_feedback_to_db(feedback_records)

    print(f"\n✅ Sync complete: {updated} records updated")
    print("="*70)


if __name__ == "__main__":
    asyncio.run(main())
