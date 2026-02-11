"""Integration tests for feedback workflow."""
import pytest
from datetime import datetime, timedelta
from sqlalchemy import select
from src.models.database import TenderTable, async_session_maker
from scripts.analyze_and_optimize import main as analyze_and_optimize_main


@pytest.mark.asyncio
async def test_full_feedback_workflow():
    """Test the complete feedback → optimize workflow."""
    # Clean up test data first
    async with async_session_maker() as session:
        # Delete any existing test tenders
        result = await session.execute(
            select(TenderTable).where(TenderTable.source_url.like("https://integration-test-%"))
        )
        for tender in result.scalars():
            await session.delete(tender)
        await session.commit()

    # Create test tenders with feedback
    async with async_session_maker() as session:
        for i in range(10):
            tender = TenderTable(
                title=f"比亚迪国际物流服务招标 {i}",
                company_name="比亚迪股份有限公司",
                industry="automotive",
                source_type="test",
                source_url=f"https://integration-test-{i}.com",
                publish_date=datetime.now(),
                is_useful=(i % 2 == 0),  # Half useful, half useless
                feedback_time=datetime.now()
            )
            session.add(tender)

        await session.commit()

    # Run analysis
    from scripts.analyze_and_optimize import analyze_and_optimize
    result = await analyze_and_optimize()

    # Should generate suggestions
    assert "new_search_terms" in result
    assert "new_filter_keywords" in result
    assert "trusted_domains" in result

    # Cleanup
    async with async_session_maker() as session:
        result = await session.execute(
            select(TenderTable).where(TenderTable.source_url.like("https://integration-test-%"))
        )
        for tender in result.scalars():
            await session.delete(tender)
        await session.commit()
