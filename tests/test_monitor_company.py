# tests/test_monitor_company.py
import pytest
from datetime import datetime
from sqlalchemy import select
from src.models.database import async_session_maker, MonitorCompany

@pytest.mark.asyncio
async def test_create_monitor_company():
    """测试创建监控公司记录"""
    async with async_session_maker() as session:
        company = MonitorCompany(
            name="测试公司",
            website="https://test.com",
            industry="automotive",
            trust_level="high",
            discovery_source="manual"
        )
        session.add(company)
        await session.commit()

        stmt = select(MonitorCompany).where(MonitorCompany.name == "测试公司")
        result = await session.execute(stmt)
        found = result.scalar_one()

        assert found.name == "测试公司"
        assert found.website == "https://test.com"
        assert found.trust_level == "high"
        assert found.is_active == True
        assert found.discovered_at is not None

@pytest.mark.asyncio
async def test_default_values():
    """测试默认值"""
    async with async_session_maker() as session:
        company = MonitorCompany(name="默认测试公司")
        session.add(company)
        await session.commit()

        assert company.is_active == True
        assert company.trust_level == "medium"
        assert company.last_tender_count == 0
        assert company.discovery_source == "manual"
