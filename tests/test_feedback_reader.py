"""Tests for feedback reader service."""
import pytest
from datetime import datetime, timedelta
from src.services.feedback_reader import fetch_feedback_from_dingtalk


@pytest.mark.asyncio
async def test_fetch_feedback_returns_list():
    """Test that fetch_feedback_from_dingtalk returns a list."""
    since = datetime.now() - timedelta(hours=1)
    results = await fetch_feedback_from_dingtalk(since)

    assert isinstance(results, list)


@pytest.mark.asyncio
async def test_fetch_feedback_filters_by_time():
    """Test that fetch_feedback only returns records updated after given time."""
    # Test with very recent time (should return empty)
    since = datetime.now() + timedelta(hours=1)  # Future time
    results = await fetch_feedback_from_dingtalk(since)

    assert len(results) == 0


@pytest.mark.asyncio
async def test_feedback_record_structure():
    """Test that feedback records have required fields."""
    since = datetime.now() - timedelta(days=30)  # Look back 30 days

    # This test might return empty if no feedback exists, that's ok
    results = await fetch_feedback_from_dingtalk(since)

    for record in results:
        assert "source_url" in record
        assert "is_useful" in record
        assert "feedback_time" in record
        assert isinstance(record["source_url"], str)
        assert isinstance(record["is_useful"], bool) or record["is_useful"] in [True, False]
