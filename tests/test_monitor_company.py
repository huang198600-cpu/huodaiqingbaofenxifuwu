# tests/test_monitor_company.py
import pytest
import uuid
from datetime import datetime
from sqlalchemy import select, delete
from src.models.database import async_session_maker, MonitorCompany

@pytest.mark.asyncio
async def test_create_monitor_company():
    """测试创建监控公司记录"""
    unique_name = f"测试公司_{uuid.uuid4().hex[:8]}"
    async with async_session_maker() as session:
        company = MonitorCompany(
            name=unique_name,
            website="https://test.com",
            industry="automotive",
            trust_level="high",
            discovery_source="manual"
        )
        session.add(company)
        await session.commit()

        stmt = select(MonitorCompany).where(MonitorCompany.name == unique_name)
        result = await session.execute(stmt)
        found = result.scalar_one()

        assert found.name == unique_name
        assert found.website == "https://test.com"
        assert found.trust_level == "high"
        assert found.is_active == True
        assert found.discovered_at is not None

        # 清理测试数据
        await session.execute(delete(MonitorCompany).where(MonitorCompany.id == found.id))
        await session.commit()

@pytest.mark.asyncio
async def test_default_values():
    """测试默认值"""
    unique_name = f"默认测试公司_{uuid.uuid4().hex[:8]}"
    async with async_session_maker() as session:
        company = MonitorCompany(name=unique_name)
        session.add(company)
        await session.commit()

        assert company.is_active == True
        assert company.trust_level == "medium"
        assert company.last_tender_count == 0
        assert company.discovery_source == "manual"

        # 清理测试数据
        await session.execute(delete(MonitorCompany).where(MonitorCompany.id == company.id))
        await session.commit()
