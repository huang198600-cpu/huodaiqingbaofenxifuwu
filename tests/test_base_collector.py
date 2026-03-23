import pytest
from src.collectors.base import BaseCollector
from src.models.tender import TenderInfo, SourceType, IndustryType
from datetime import datetime

class MockCollector(BaseCollector):
    async def collect(self):
        return []

def test_base_collector_validation():
    collector = MockCollector("test")

    # 有效的招标信息
    valid_tender = TenderInfo(
        title="有效招标标题",
        company_name="测试公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.MANUAL,
        source_url="https://test.com",
        publish_date=datetime.now()
    )
    assert collector.validate_tender(valid_tender) is True

def test_base_collector_invalid_title():
    collector = MockCollector("test")

    # 标题太短
    short_title_tender = TenderInfo(
        title="短",
        company_name="测试公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.MANUAL,
        source_url="https://test.com",
        publish_date=datetime.now()
    )
    assert collector.validate_tender(short_title_tender) is False

def test_base_collector_empty_title():
    collector = MockCollector("test")

    # 标题为空
    empty_title_tender = TenderInfo(
        title="",
        company_name="测试公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.MANUAL,
        source_url="https://test.com",
        publish_date=datetime.now()
    )
    assert collector.validate_tender(empty_title_tender) is False

def test_base_collector_no_company():
    collector = MockCollector("test")

    # 缺少公司名称
    no_company_tender = TenderInfo(
        title="有效招标标题",
        company_name="",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.MANUAL,
        source_url="https://test.com",
        publish_date=datetime.now()
    )
    assert collector.validate_tender(no_company_tender) is False

def test_base_collector_no_url():
    collector = MockCollector("test")

    # 缺少URL
    no_url_tender = TenderInfo(
        title="有效招标标题",
        company_name="测试公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.MANUAL,
        source_url="",
        publish_date=datetime.now()
    )
    assert collector.validate_tender(no_url_tender) is False

def test_base_collector_name():
    collector = MockCollector("测试采集器")
    assert collector.name == "测试采集器"
