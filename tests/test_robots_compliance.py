"""
测试 robots.txt 合规性检查

确保 EnterpriseOfficialCollector 正确遵守网站的 robots.txt 规则
"""
import pytest
from unittest.mock import AsyncMock, Mock
from src.collectors.enterprise_official import EnterpriseOfficialCollector
import httpx


@pytest.mark.asyncio
async def test_check_robots_txt_allows():
    """测试 robots.txt 允许采集的情况"""
    collector = EnterpriseOfficialCollector()

    # 模拟允许的 robots.txt 响应
    # 只禁止 /private 路径，允许其他路径
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.text = "User-agent: *\nDisallow: /private\nDisallow: /admin\n"

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_response)

    result = await collector._check_robots_txt(mock_client, "https://example.com")

    # 应该允许采集首页
    assert result is True


@pytest.mark.asyncio
async def test_check_robots_txt_disallows():
    """测试 robots.txt 禁止采集的情况"""
    collector = EnterpriseOfficialCollector()

    # 模拟禁止所有爬取的 robots.txt 响应
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.text = "User-agent: *\nDisallow: /\n"

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_response)

    result = await collector._check_robots_txt(mock_client, "https://example.com")

    # 应该禁止采集
    assert result is False


@pytest.mark.asyncio
async def test_check_robots_txt_missing():
    """测试没有 robots.txt 的情况（404）"""
    collector = EnterpriseOfficialCollector()

    # 模拟 404 响应（robots.txt 不存在）
    mock_response = Mock()
    mock_response.status_code = 404

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_response)

    result = await collector._check_robots_txt(mock_client, "https://example.com")

    # 没有 robots.txt 时默认允许
    assert result is True


@pytest.mark.asyncio
async def test_check_robots_txt_network_error():
    """测试网络错误的情况"""
    collector = EnterpriseOfficialCollector()

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(side_effect=httpx.RequestError("Network error"))

    result = await collector._check_robots_txt(mock_client, "https://example.com")

    # 出错时默认允许（保守策略）
    assert result is True
