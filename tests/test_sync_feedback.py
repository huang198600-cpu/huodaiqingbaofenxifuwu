"""Tests for feedback sync script."""
import pytest
from datetime import datetime
from sqlalchemy import select, delete
from src.models.database import TenderTable, async_session_maker
from scripts.sync_feedback import sync_feedback_to_db
import uuid


@pytest.mark.asyncio
async def test_sync_feedback_updates_existing_tender():
    """Test that syncing feedback updates an existing tender record."""
    # Use unique URL to avoid conflicts
    unique_url = f"https://example.com/test-sync-{uuid.uuid4()}"

    # Create a test tender
    async with async_session_maker() as session:
        tender = TenderTable(
            title="Test Tender",
            company_name="Test Company",
            industry="automotive",
            source_type="test",
            source_url=unique_url,
            publish_date=datetime.now()
        )
        session.add(tender)
        await session.commit()

        try:
            # Sync feedback
            feedback_data = [{
                "source_url": unique_url,
                "is_useful": True,
                "feedback_reason": "Great opportunity",
                "feedback_time": datetime.now()
            }]

            await sync_feedback_to_db(feedback_data)

            # Verify update
            stmt = select(TenderTable).where(TenderTable.source_url == unique_url)
            result = await session.execute(stmt)
            updated = result.scalar_one()

            assert updated.is_useful is True
            assert updated.feedback_reason == "Great opportunity"
            assert updated.feedback_time is not None
        finally:
            # Cleanup: Delete test data
            await session.execute(delete(TenderTable).where(TenderTable.source_url == unique_url))
            await session.commit()


@pytest.mark.asyncio
async def test_sync_feedback_skips_unknown_urls():
    """Test that syncing feedback doesn't create records for unknown URLs."""
    feedback_data = [{
        "source_url": "https://example.com/does-not-exist",
        "is_useful": True,
        "feedback_time": datetime.now()
    }]

    synced_count = await sync_feedback_to_db(feedback_data)

    # Should not create new records, only update existing
    assert synced_count == 0
