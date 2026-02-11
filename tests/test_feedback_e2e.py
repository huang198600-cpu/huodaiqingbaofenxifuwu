"""End-to-end integration test for feedback system."""
import pytest
from datetime import datetime
from sqlalchemy import select
from src.models.database import TenderTable, async_session_maker


@pytest.mark.asyncio
@pytest.mark.integration
async def test_e2e_feedback_system():
    """
    Complete end-to-end test:
    1. Create test tender
    2. Simulate DingTalk feedback
    3. Run sync script
    4. Verify database updated
    5. Run optimizer
    6. Verify suggestions generated
    """
    # Generate unique URL for this test run to avoid conflicts
    test_timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    test_url = f"https://e2e-test-byd.com/tender/{test_timestamp}"

    # Cleanup any existing test data first
    async with async_session_maker() as session:
        stmt = select(TenderTable).where(TenderTable.source_url.like("https://e2e-test-byd.com/tender/%"))
        result = await session.execute(stmt)
        existing_tenders = result.scalars().all()
        for tender in existing_tenders:
            await session.delete(tender)
        await session.commit()

    # Step 1: Create test tender
    async with async_session_maker() as session:
        tender = TenderTable(
            title="比亚迪国际物流服务年度采购招标",
            company_name="比亚迪股份有限公司",
            industry="automotive",
            source_type="test",
            source_url=test_url,
            publish_date=datetime.now()
        )
        session.add(tender)
        await session.commit()

    # Step 2: Simulate feedback (normally from DingTalk)
    feedback_data = [{
        "source_url": test_url,
        "is_useful": True,
        "feedback_reason": "高质量客户",
        "feedback_time": datetime.now()
    }]

    # Step 3: Sync feedback
    from scripts.sync_feedback import sync_feedback_to_db
    updated = await sync_feedback_to_db(feedback_data)
    assert updated == 1

    # Step 4: Verify database updated
    async with async_session_maker() as session:
        stmt = select(TenderTable).where(TenderTable.source_url == test_url)
        result = await session.execute(stmt)
        tender = result.scalar_one()

        assert tender.is_useful is True
        assert tender.feedback_reason == "高质量客户"
        assert tender.feedback_time is not None

    # Step 5: Run optimizer
    from src.services.feedback_optimizer import FeedbackOptimizer
    optimizer = FeedbackOptimizer()

    # Fetch tenders with feedback for optimizer
    async with async_session_maker() as session:
        stmt = select(TenderTable).where(TenderTable.is_useful.isnot(None))
        result = await session.execute(stmt)
        feedback_tenders = result.scalars().all()

    suggestions = await optimizer.analyze_feedback(feedback_tenders)

    # Step 6: Verify suggestions (may be empty if below threshold)
    assert "new_search_terms" in suggestions
    assert "new_filter_keywords" in suggestions
    assert "trusted_domains" in suggestions

    # Cleanup
    async with async_session_maker() as session:
        stmt = select(TenderTable).where(TenderTable.source_url == test_url)
        result = await session.execute(stmt)
        tender = result.scalar_one()
        await session.delete(tender)
        await session.commit()


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_e2e_feedback_system())
    print("✅ E2E test passed!")
