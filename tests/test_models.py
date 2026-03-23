import pytest
from datetime import datetime
from src.models.tender import TenderInfo, SourceType, IndustryType

def test_create_tender_info():
    tender = TenderInfo(
        title="比亚迪2024年度物流服务招标",
        company_name="比亚迪股份有限公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.MANUAL,
        source_url="https://example.com/tender/123",
        publish_date=datetime.now()
    )
    assert tender.title == "比亚迪2024年度物流服务招标"
    assert tender.is_processed is False

def test_source_type_enum():
    assert SourceType.MANUAL == "manual"
    assert SourceType.ALIBABA_1688 == "1688"
    assert SourceType.JD == "jd"
    assert SourceType.TMALL == "tmall"
    assert SourceType.OFFICIAL == "official"

def test_industry_type_enum():
    assert IndustryType.NEW_ENERGY == "new_energy"
    assert IndustryType.PV == "pv"
    assert IndustryType.AUTOMOTIVE == "automotive"
    assert IndustryType.FURNITURE == "furniture"

def test_tender_info_with_all_fields():
    now = datetime.now()
    tender = TenderInfo(
        id=1,
        title="完整招标信息",
        company_name="测试公司",
        industry=IndustryType.NEW_ENERGY,
        source_type=SourceType.OFFICIAL,
        source_url="https://test.com/tender/1",
        publish_date=now,
        deadline=now,
        description="这是一个测试招标",
        contact_info="张三 13800138000",
        is_processed=True
    )
    assert tender.id == 1
    assert tender.title == "完整招标信息"
    assert tender.deadline == now
    assert tender.description == "这是一个测试招标"
    assert tender.contact_info == "张三 13800138000"
    assert tender.is_processed is True
