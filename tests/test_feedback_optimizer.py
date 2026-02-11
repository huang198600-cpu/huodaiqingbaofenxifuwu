"""Tests for feedback optimizer."""
import pytest
from datetime import datetime
from src.services.feedback_optimizer import FeedbackOptimizer, extract_keywords_from_text


def test_extract_keywords_from_text():
    """Test keyword extraction from Chinese text."""
    text = "比亚迪股份有限公司国际物流服务采购招标"
    keywords = extract_keywords_from_text(text)

    assert "比亚迪" in keywords
    assert len(keywords) > 0


def test_extract_keywords_removes_common_words():
    """Test that common words are filtered out."""
    text = "招标采购国际物流服务有限公司"
    keywords = extract_keywords_from_text(text)

    # Should filter out common words
    assert "招标" not in keywords or len(keywords) < 5


@pytest.mark.asyncio
async def test_optimizer_requires_minimum_feedback():
    """Test that optimizer doesn't run with insufficient feedback."""
    optimizer = FeedbackOptimizer()

    # Create mock feedback below threshold
    mock_tenders = []

    suggestions = await optimizer.analyze_feedback(mock_tenders)

    # Should return empty suggestions when below threshold
    assert suggestions["new_search_terms"] == []
    assert suggestions["new_filter_keywords"] == []
