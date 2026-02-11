"""Tests for feedback sync script."""
import pytest
from datetime import datetime
from sqlalchemy import select
from src.models.database import TenderTable, async_session_maker
from scripts.sync_feedback import sync_feedback_to_db


@pytest.mark.asyncio
async def test_sync_feedback_updates_existing_tender():
    """Test that syncing feedback updates an existing tender record."""
    # Create a test tender
    async with async_session_maker() as session:
        tender = TenderTable(
            title="Test Tender",
            company_name="Test Company",
            industry="automotive",
            source_type="test",
            source_url="https://example.com/test-sync-123",
            publish_date=datetime.now()
        )
        session.add(tender)
        await session.commit()

    # Sync feedback
    feedback_data = [{
        "source_url": "https://example.com/test-sync-123",
        "is_useful": True,
        "feedback_reason": "Great opportunity",
        "feedback_time": datetime.now()
    }]

    await sync_feedback_to_db(feedback_data)

    # Verify update
    async with async_session_maker() as session:
        stmt = select(TenderTable).where(TenderTable.source_url == "https://example.com/test-sync-123")
        result = await session.execute(stmt)
        updated = result.scalar_one()

        assert updated.is_useful is True
        assert updated.feedback_reason == "Great opportunity"
        assert updated.feedback_time is not None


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
