"""
测试速率限制功能
"""
import pytest
import asyncio
from src.collectors.enterprise_official import EnterpriseOfficialCollector
from datetime import datetime
import time


@pytest.mark.asyncio
async def test_rate_limit_delays_requests():
    """测试速率限制会延迟请求"""
    collector = EnterpriseOfficialCollector(delay_seconds=1.0)

    domain = "example.com"

    # 第一次请求（应该立即执行）
    start = time.time()
    await collector._respect_rate_limit(f"https://{domain}/")
    first_duration = time.time() - start

    # 第二次请求（应该被延迟）
    start = time.time()
    await collector._respect_rate_limit(f"https://{domain}/")
    second_duration = time.time() - start

    # 第一次应该很快，第二次应该被延迟
    assert first_duration < 0.5  # 第一次请求应该很快
    assert second_duration >= 0.8  # 第二次应该被延迟约1秒


@pytest.mark.asyncio
async def test_rate_limit_different_domains():
    """测试不同域名不受速率限制影响"""
    collector = EnterpriseOfficialCollector(delay_seconds=2.0)

    # 对不同域名的请求应该互不影响
    start = time.time()
    await collector._respect_rate_limit("https://example1.com/")
    await collector._respect_rate_limit("https://example2.com/")
    duration = time.time() - start

    # 两个不同域名，应该没有明显延迟
    assert duration < 1.0


@pytest.mark.asyncio
async def test_rate_limit_updates_last_request_time():
    """测试速率限制更新最后请求时间"""
    collector = EnterpriseOfficialCollector(delay_seconds=1.0)
    domain = "example.com"

    await collector._respect_rate_limit(f"https://{domain}/")

    assert domain in collector.last_request_time
    assert isinstance(collector.last_request_time[domain], datetime)
