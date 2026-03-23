"""
测试招标信息解析功能
"""
import pytest
from datetime import datetime
from src.collectors.enterprise_official import EnterpriseOfficialCollector, EnterpriseConfig
from src.models.tender import IndustryType, SourceType, TenderInfo


def test_is_tender_title():
    """测试招标标题识别"""
    collector = EnterpriseOfficialCollector()

    # 招标相关标题
    assert collector._is_tender_title("某公司设备采购招标公告")
    assert collector._is_tender_title("原材料采购项目")
    assert collector._is_tender_title("Tender for Equipment")

    # 非招标标题
    assert not collector._is_tender_title("公司简介")
    assert not collector._is_tender_title("产品介绍")


def test_parse_date_various_formats():
    """测试各种日期格式的解析"""
    collector = EnterpriseOfficialCollector()

    # 标准格式
    result = collector._parse_date("2026-02-05")
    assert result.year == 2026
    assert result.month == 2
    assert result.day == 5

    # 斜杠格式
    result = collector._parse_date("2026/02/05")
    assert result.year == 2026

    # 中文格式
    result = collector._parse_date("2026年02月05日")
    assert result.year == 2026

    # 只有月日
    result = collector._parse_date("02-05")
    assert result.month == 2
    assert result.day == 5


@pytest.mark.asyncio
async def test_parse_tender_item():
    """测试解析单条招标信息"""
    collector = EnterpriseOfficialCollector()

    config = EnterpriseConfig(
        name="测试企业",
        base_url="https://example.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=[]
    )

    item = {
        'title': '某项目设备采购招标公告',
        'url': 'https://example.com/tender/123',
        'date_text': '2026-02-05'
    }

    tender = await collector._parse_tender_item(config, item, "https://example.com/")

    assert tender is not None
    assert tender.title == '某项目设备采购招标公告'
    assert tender.company_name == '测试企业'
    assert tender.industry == IndustryType.AUTOMOTIVE
    assert tender.source_url == 'https://example.com/tender/123'


def test_validate_tender():
    """测试招标信息验证"""
    collector = EnterpriseOfficialCollector()

    # 有效的招标信息
    valid_tender = TenderInfo(
        title="设备采购招标公告2026",
        company_name="测试公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.OFFICIAL,
        source_url="https://example.com/tender/1",
        publish_date=datetime.now()
    )

    assert collector.validate_tender(valid_tender) is True

    # 无效的招标信息（标题太短）
    invalid_tender = TenderInfo(
        title="招标",
        company_name="测试公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.OFFICIAL,
        source_url="https://example.com/tender/1",
        publish_date=datetime.now()
    )

    assert collector.validate_tender(invalid_tender) is False
