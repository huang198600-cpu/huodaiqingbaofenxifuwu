"""
企业官网采集器集成测试
"""
import pytest
from unittest.mock import AsyncMock, Mock, patch
from src.collectors.enterprise_official import EnterpriseOfficialCollector, EnterpriseConfig
from src.models.tender import IndustryType, SourceType
import httpx


@pytest.mark.asyncio
async def test_full_collection_flow():
    """测试完整的采集流程"""
    # 配置单个测试企业
    config = EnterpriseConfig(
        name="测试企业",
        base_url="https://test.example.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier"]
    )

    collector = EnterpriseOfficialCollector(
        enterprises=[config],
        delay_seconds=0.1,  # 测试时使用较短的延迟
        max_pages_per_site=1
    )

    # 模拟 HTTP 响应
    async def mock_get(url, **kwargs):
        response = Mock()
        if "/robots.txt" in url:
            response.status_code = 200
            response.text = "User-agent: *\nDisallow: /private\n"
        elif "/supplier" in url:
            # 使用更简单的HTML结构，确保能被解析
            response.status_code = 200
            response.text = """
            <html>
            <body>
                <a href="/tender/1">设备采购招标公告2026</a>
                <span>2026-02-05</span>
                <br>
                <a href="/tender/2">原材料采购项目招标</a>
                <span>2026-02-04</span>
            </body>
            </html>
            """
        else:
            response.status_code = 404
        return response

    async def mock_head(url, **kwargs):
        response = Mock()
        if "/supplier" in url:
            response.status_code = 200
        else:
            response.status_code = 404
        return response

    # 使用 patch 正确 mock httpx.AsyncClient
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(side_effect=mock_get)
        mock_client.head = AsyncMock(side_effect=mock_head)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock()

        mock_client_class.return_value = mock_client

        tenders = await collector.collect()

        # 验证采集结果
        assert len(tenders) >= 1
        assert all(t.company_name == "测试企业" for t in tenders)
        assert all(t.industry == IndustryType.AUTOMOTIVE for t in tenders)
        assert all(t.source_type == SourceType.OFFICIAL for t in tenders)


@pytest.mark.asyncio
async def test_collection_respects_robots_txt():
    """测试采集流程尊重 robots.txt"""
    config = EnterpriseConfig(
        name="禁止爬取的企业",
        base_url="https://no-bots.example.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier"]
    )

    collector = EnterpriseOfficialCollector(
        enterprises=[config],
        delay_seconds=0.1
    )

    # 模拟禁止爬取的 robots.txt
    async def mock_get(url, **kwargs):
        response = Mock()
        if "/robots.txt" in url:
            response.status_code = 200
            response.text = "User-agent: *\nDisallow: /\n"
        else:
            response.status_code = 200
        return response

    # 使用 patch 正确 mock httpx.AsyncClient
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(side_effect=mock_get)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock()

        mock_client_class.return_value = mock_client

        tenders = await collector.collect()

        # 应该跳过该企业，不采集任何数据
        assert len(tenders) == 0
