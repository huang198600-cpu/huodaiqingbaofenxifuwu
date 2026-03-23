"""URL 验证器 - 并发验证网址可访问性"""
import asyncio
import httpx
from typing import List, Dict, Any, Tuple
import logging

logger = logging.getLogger(__name__)


class URLVerifier:
    """并发验证网址可访问性"""

    DEFAULT_MAX_CONCURRENT = 5
    DEFAULT_TIMEOUT = 10

    def __init__(self, max_concurrent: int = DEFAULT_MAX_CONCURRENT, timeout: int = DEFAULT_TIMEOUT):
        self.max_concurrent = max_concurrent
        self.timeout = timeout

    async def verify_single_url(self, client: httpx.AsyncClient, url: str) -> Tuple[str, bool, int]:
        """
        验证单个网址

        Args:
            client: httpx 异步客户端
            url: 要验证的网址

        Returns:
            (url, is_valid, status_code)
        """
        try:
            response = await client.head(url, timeout=self.timeout, follow_redirects=True)
            is_valid = response.status_code == 200
            return (url, is_valid, response.status_code)
        except httpx.TimeoutException:
            logger.warning(f"超时: {url}")
            return (url, False, None)
        except Exception as e:
            logger.warning(f"错误 {url}: {e}")
            return (url, False, None)

    async def verify_urls_batch(self, urls: List[str]) -> List[Tuple[str, bool, int]]:
        """
        并发验证一批网址

        Args:
            urls: 网址列表

        Returns:
            [(url, is_valid, status_code), ...]
        """
        semaphore = asyncio.Semaphore(self.max_concurrent)

        async def verify_with_semaphore(client: httpx.AsyncClient, url: str):
            async with semaphore:
                return await self.verify_single_url(client, url)

        async with httpx.AsyncClient() as client:
            tasks = [verify_with_semaphore(client, url) for url in urls]
            results = await asyncio.gather(*tasks)

        return results

    def verify_urls(self, urls: List[str]) -> List[Tuple[str, bool, int]]:
        """
        同步接口：验证一批网址

        Args:
            urls: 网址列表

        Returns:
            [(url, is_valid, status_code), ...]
        """
        return asyncio.run(self.verify_urls_batch(urls))

    async def filter_valid_urls_async(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        过滤出有效网址的结果（异步版本）

        Args:
            results: Tavily 搜索结果列表

        Returns:
            只包含有效网址的结果列表
        """
        urls = [r.get('url') for r in results if r.get('url')]

        if not urls:
            logger.warning("没有找到需要验证的 URL")
            return []

        logger.info(f"开始验证 {len(urls)} 个网址...")

        verification_results = await self.verify_urls_batch(urls)
        url_status = {url: (is_valid, status_code) for url, is_valid, status_code in verification_results}

        valid_results = []
        for result in results:
            url = result.get('url')
            if url and url in url_status:
                is_valid, status_code = url_status[url]
                if is_valid:
                    valid_results.append(result)
                    logger.debug(f"✓ HTTP 200: {url}")
                else:
                    logger.debug(f"✗ HTTP {status_code}: {url}")

        logger.info(f"验证完成：{len(valid_results)}/{len(urls)} 个网址有效")

        return valid_results


# 全局验证器实例
_verifier = None


def get_verifier() -> URLVerifier:
    """获取全局验证器实例"""
    global _verifier
    if _verifier is None:
        _verifier = URLVerifier()
    return _verifier
