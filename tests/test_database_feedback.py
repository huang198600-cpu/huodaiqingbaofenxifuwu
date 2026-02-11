"""Tests for feedback fields in TenderTable."""
import pytest
from datetime import datetime
from sqlalchemy import select, delete
from src.models.database import TenderTable, async_session_maker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
import uuid


@pytest.mark.asyncio
async def test_tender_table_has_feedback_fields():
    """Test that TenderTable has feedback-related fields."""
    # Use unique URL to avoid conflicts
    unique_url = f"https://example.com/test-{uuid.uuid4()}"

    async with async_session_maker() as session:
        tender = TenderTable(
            title="Test Tender",
            company_name="Test Company",
            industry="automotive",
            source_type="test",
            source_url=unique_url,
            publish_date=datetime.now(),
            is_useful=True,
            feedback_reason="Good lead",
            feedback_time=datetime.now(),
            feedback_source="dingtalk"
        )

        session.add(tender)
        await session.commit()

        try:
            # Retrieve and verify
            stmt = select(TenderTable).where(TenderTable.source_url == unique_url)
            result = await session.execute(stmt)
            retrieved = result.scalar_one()

            assert retrieved.is_useful is True
            assert retrieved.feedback_reason == "Good lead"
            assert retrieved.feedback_time is not None
            assert retrieved.feedback_source == "dingtalk"
        finally:
            # Cleanup: Delete test data
            await session.execute(delete(TenderTable).where(TenderTable.source_url == unique_url))
            await session.commit()


@pytest.mark.asyncio
async def test_feedback_fields_are_nullable():
    """Test that feedback fields can be None (no feedback yet)."""
    # Use unique URL to avoid conflicts
    unique_url = f"https://example.com/test-{uuid.uuid4()}"

    async with async_session_maker() as session:
        tender = TenderTable(
            title="Test Tender 2",
            company_name="Test Company 2",
            industry="logistics",
            source_type="test",
            source_url=unique_url,
            publish_date=datetime.now()
            # No feedback fields
        )

        session.add(tender)
        await session.commit()

        try:
            stmt = select(TenderTable).where(TenderTable.source_url == unique_url)
            result = await session.execute(stmt)
            retrieved = result.scalar_one()

            assert retrieved.is_useful is None
            assert retrieved.feedback_reason is None
            assert retrieved.feedback_time is None
        finally:
            # Cleanup: Delete test data
            await session.execute(delete(TenderTable).where(TenderTable.source_url == unique_url))
            await session.commit()


@pytest.mark.asyncio
async def test_feedback_source_default():
    """Test that feedback_source defaults to 'dingtalk' when not specified."""
    # Use unique URL to avoid conflicts
    unique_url = f"https://example.com/test-{uuid.uuid4()}"

    async with async_session_maker() as session:
        tender = TenderTable(
            title="Test Tender 3",
            company_name="Test Company 3",
            industry="automotive",
            source_type="test",
            source_url=unique_url,
            publish_date=datetime.now(),
            is_useful=True,
            feedback_reason="Test feedback",
            feedback_time=datetime.now()
            # NOT specifying feedback_source
        )

        session.add(tender)
        await session.commit()

        try:
            # Retrieve and verify default value
            stmt = select(TenderTable).where(TenderTable.source_url == unique_url)
            result = await session.execute(stmt)
            retrieved = result.scalar_one()

            assert retrieved.feedback_source == "dingtalk"
        finally:
            # Cleanup: Delete test data
            await session.execute(delete(TenderTable).where(TenderTable.source_url == unique_url))
            await session.commit()
