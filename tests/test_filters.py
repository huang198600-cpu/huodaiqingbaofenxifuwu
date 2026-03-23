import pytest
from datetime import datetime
from src.processors.filters import KeywordFilter
from src.models.tender import TenderInfo, SourceType, IndustryType

def test_filter_competitors():
    filter_obj = KeywordFilter()

    tenders = [
        TenderInfo(
            title="比亚迪物流服务招标",
            company_name="比亚迪",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.MANUAL,
            source_url="https://test1.com",
            publish_date=datetime.now()
        ),
        TenderInfo(
            title="某某货代公司服务介绍",
            company_name="顺风速运",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.MANUAL,
            source_url="https://test2.com",
            publish_date=datetime.now()
        )
    ]

    filtered = filter_obj.filter_competitors(tenders)
    assert len(filtered) == 1
    assert filtered[0].title == "比亚迪物流服务招标"

def test_filter_multiple_keywords():
    filter_obj = KeywordFilter()

    tenders = [
        TenderInfo(
            title="制造业企业原材料运输招标",
            company_name="制造公司",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.MANUAL,
            source_url="https://test1.com",
            publish_date=datetime.now()
        ),
        TenderInfo(
            title="报关行服务项目",
            company_name="ABC报关公司",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.MANUAL,
            source_url="https://test2.com",
            publish_date=datetime.now()
        ),
        TenderInfo(
            title="仓储服务外包",
            company_name="仓储物流",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.MANUAL,
            source_url="https://test3.com",
            publish_date=datetime.now()
        )
    ]

    filtered = filter_obj.filter_competitors(tenders)
    assert len(filtered) == 1
    assert "制造业企业" in filtered[0].title

def test_filter_empty_list():
    filter_obj = KeywordFilter()

    filtered = filter_obj.filter_competitors([])
    assert len(filtered) == 0

def test_filter_all_competitors():
    filter_obj = KeywordFilter()

    tenders = [
        TenderInfo(
            title="货代公司A服务介绍",
            company_name="货代公司A",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.MANUAL,
            source_url="https://test1.com",
            publish_date=datetime.now()
        ),
        TenderInfo(
            title="快递公司B招商",
            company_name="快递公司B",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.MANUAL,
            source_url="https://test2.com",
            publish_date=datetime.now()
        )
    ]

    filtered = filter_obj.filter_competitors(tenders)
    assert len(filtered) == 0

def test_filter_with_description():
    """测试描述中包含物流关键词但公司是直客的情况"""
    filter_obj = KeywordFilter()

    tenders = [
        TenderInfo(
            title="正常招标",
            company_name="制造公司",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.MANUAL,
            source_url="https://test1.com",
            publish_date=datetime.now(),
            description="需要专业的供应链管理服务"
        )
    ]

    filtered = filter_obj.filter_competitors(tenders)
    # 制造公司寻找供应链服务是直客招标，应该保留
    assert len(filtered) == 1
    assert "制造公司" in filtered[0].company_name
