"""
测试招标板块发现功能
"""
import pytest
from unittest.mock import AsyncMock, Mock
from bs4 import BeautifulSoup
from src.collectors.enterprise_official import EnterpriseOfficialCollector, EnterpriseConfig
from src.models.tender import IndustryType
import httpx


@pytest.mark.asyncio
async def test_discover_from_predefined_paths():
    """测试从预定义路径发现招标板块"""
    collector = EnterpriseOfficialCollector()

    config = EnterpriseConfig(
        name="测试企业",
        base_url="https://example.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase"]
    )

    # 模拟 HEAD 请求响应
    async def mock_head(url, **kwargs):
        response = Mock()
        if "/supplier" in url:
            response.status_code = 200
        elif "/purchase" in url:
            response.status_code = 404
        else:
            response.status_code = 404
        return response

    mock_client = AsyncMock()
    mock_client.head = AsyncMock(side_effect=mock_head)

    urls = await collector._discover_tender_sections(mock_client, config)

    # 应该发现 /supplier 路径
    assert any("/supplier" in url for url in urls)
    # 不应该包含 /purchase（返回404）
    assert not any("/purchase" in url for url in urls)


@pytest.mark.asyncio
async def test_discover_from_navigation():
    """测试从首页导航发现招标板块"""
    collector = EnterpriseOfficialCollector()

    config = EnterpriseConfig(
        name="测试企业",
        base_url="https://example.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=[]
    )

    # 模拟首页 HTML
    homepage_html = """
    <html>
    <body>
        <nav>
            <a href="/suppliers">供应商门户</a>
            <a href="/about">关于我们</a>
            <a href="/purchase-info">采购信息</a>
        </nav>
    </body>
    </html>
    """

    async def mock_get(url, **kwargs):
        response = Mock()
        if url == config.base_url:
            response.status_code = 200
            response.text = homepage_html
        else:
            response.status_code = 404
        return response

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(side_effect=mock_get)

    urls = await collector._discover_tender_sections(mock_client, config)

    # 应该从导航中发现招标相关链接
    assert len(urls) >= 1
    assert any("supplier" in url or "purchase" in url for url in urls)
