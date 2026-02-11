"""Tests for publisher feedback fields."""
import pytest
from datetime import datetime
from src.services.publisher import tender_to_dingtalk_fields


def test_publisher_includes_feedback_fields():
    """Test that publisher includes feedback fields in output."""
    tender_data = {
        "title": "Test Tender",
        "company_name": "Test Company",
        "industry": "automotive",
        "source_type": "tavily_search",
        "publish_date": datetime.now(),
        "deadline": None,
        "description": "Test description",
        "contact_info": "test@example.com",
        "source_url": "https://example.com/test-123"
    }

    fields = tender_to_dingtalk_fields(tender_data)

    # Should include feedback-related fields
    assert "有用性" in fields
    assert "反馈说明" in fields
    assert "反馈时间" in fields

    # Default values
    assert fields["有用性"]["text"] == "未评价"


def test_publisher_maps_feedback_values():
    """Test that publisher correctly maps feedback values."""
    tender_data = {
        "title": "Test Tender",
        "company_name": "Test Company",
        "industry": "automotive",
        "source_type": "tavily_search",
        "publish_date": datetime.now(),
        "deadline": None,
        "description": "Test description",
        "contact_info": "test@example.com",
        "source_url": "https://example.com/test-456",
        "is_useful": True,
        "feedback_reason": "Great opportunity",
        "feedback_time": datetime.now()
    }

    fields = tender_to_dingtalk_fields(tender_data)

    assert fields["有用性"]["text"] == "有用"
    assert fields["反馈说明"]["text"] == "Great opportunity"


def test_publisher_maps_useless_feedback():
    """Test that publisher correctly maps 'useless' feedback."""
    tender_data = {
        "title": "Test Tender",
        "company_name": "Test Company",
        "industry": "automotive",
        "source_type": "tavily_search",
        "publish_date": datetime.now(),
        "deadline": None,
        "description": "Test description",
        "contact_info": "test@example.com",
        "source_url": "https://example.com/test-789",
        "is_useful": False,
        "feedback_reason": "Not relevant",
        "feedback_time": datetime.now()
    }

    fields = tender_to_dingtalk_fields(tender_data)

    assert fields["有用性"]["text"] == "无用"
    assert fields["反馈说明"]["text"] == "Not relevant"


def test_publisher_formats_feedback_time():
    """Test that publisher formats feedback time correctly."""
    feedback_time = datetime(2026, 2, 11, 14, 30)
    tender_data = {
        "title": "Test Tender",
        "company_name": "Test Company",
        "industry": "automotive",
        "source_type": "tavily_search",
        "publish_date": datetime.now(),
        "deadline": None,
        "description": "Test description",
        "contact_info": "test@example.com",
        "source_url": "https://example.com/test-time",
        "is_useful": True,
        "feedback_time": feedback_time
    }

    fields = tender_to_dingtalk_fields(tender_data)

    assert "反馈时间" in fields
    assert fields["反馈时间"]["text"] == "2026-02-11 14:30"
