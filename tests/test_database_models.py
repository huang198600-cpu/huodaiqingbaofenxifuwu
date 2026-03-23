import pytest
from src.models.database import TenderTable, Base

def test_tender_table_structure():
    """测试TenderTable表结构"""
    assert hasattr(TenderTable, '__tablename__')
    assert TenderTable.__tablename__ == "tenders"

    # 检查所有列是否存在
    columns = [c.name for c in TenderTable.__table__.columns]
    expected_columns = [
        'id', 'title', 'company_name', 'industry', 'source_type',
        'source_url', 'publish_date', 'deadline', 'description',
        'contact_info', 'is_processed', 'created_at', 'updated_at'
    ]

    for col in expected_columns:
        assert col in columns, f"列 {col} 不存在"

def test_tender_table_to_dict():
    """测试to_dict方法"""
    from datetime import datetime

    # 创建一个模拟对象
    tender = TenderTable(
        id=1,
        title="测试招标",
        company_name="测试公司",
        industry="automotive",
        source_type="manual",
        source_url="https://test.com",
        publish_date=datetime.now(),
        deadline=None,
        description="测试描述",
        contact_info="测试联系方式",
        is_processed=False,
        created_at=datetime.now()
    )

    result = tender.to_dict()

    assert result['id'] == 1
    assert result['title'] == "测试招标"
    assert result['company_name'] == "测试公司"
    assert result['industry'] == "automotive"
    assert result['source_type'] == "manual"
    assert isinstance(result['publish_date'], str)
    assert result['is_processed'] is False
