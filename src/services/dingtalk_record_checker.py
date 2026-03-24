"""
钉钉记录检查器 - Layer 3 推送去重

功能：
- 缓存钉钉表格已存在的 URL 签名
- TTL 缓存机制（默认30分钟）
- 检查记录是否已存在于钉钉表格
"""
import asyncio
import logging
import time
from typing import Dict, List, Optional, Set
from dataclasses import dataclass

from src.utils.url_normalizer import URLNormalizer, make_url_signature

logger = logging.getLogger(__name__)

# 尝试导入钉钉 SDK
try:
    from alibabacloud_dingtalk.notable_1_0 import models as notable_models
    from alibabacloud_tea_util import models as util_models
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False


@dataclass
class CacheEntry:
    """缓存条目"""
    signatures: Set[str]
    fetched_at: float
    record_count: int


class DingTalkRecordChecker:
    """
    钉钉记录检查器

    使用缓存机制避免频繁调用钉钉 API
    """

    def __init__(
        self,
        cache_ttl_seconds: int = 1800,  # 30分钟
        url_field_name: str = "来源URL"
    ):
        """
        初始化钉钉记录检查器

        Args:
            cache_ttl_seconds: 缓存 TTL（秒）
            url_field_name: 钉钉表格中 URL 字段的名称
        """
        self.cache_ttl = cache_ttl_seconds
        self.url_field_name = url_field_name
        self.url_normalizer = URLNormalizer()

        # 缓存
        self._cache: Optional[CacheEntry] = None
        self._cache_lock = asyncio.Lock()

        # 统计
        self._stats = {
            "cache_hits": 0,
            "cache_misses": 0,
            "api_calls": 0,
        }

    async def is_url_exists(self, url: str) -> bool:
        """
        检查 URL 是否已存在于钉钉表格

        Args:
            url: 待检查的 URL

        Returns:
            bool: 是否存在
        """
        # 获取缓存
        cached_signatures = await self._get_cached_signatures()

        # 生成签名
        signature = self.url_normalizer.make_signature(url)

        # 检查
        exists = signature in cached_signatures

        if exists:
            self._stats["cache_hits"] += 1
            logger.debug(f"URL 已存在于钉钉表格: {url}")
        else:
            self._stats["cache_misses"] += 1

        return exists

    async def filter_new_records(
        self,
        records: List[Dict],
        url_key: str = "source_url"
    ) -> List[Dict]:
        """
        过滤出钉钉表格中不存在的新记录

        Args:
            records: 记录列表
            url_key: URL 字段的键名

        Returns:
            List[Dict]: 新记录列表
        """
        if not records:
            return []

        # 获取缓存
        cached_signatures = await self._get_cached_signatures()

        # 过滤
        new_records = []
        duplicates_filtered = 0

        for record in records:
            url = record.get(url_key, "")
            if not url:
                new_records.append(record)
                continue

            signature = self.url_normalizer.make_signature(url)

            if signature in cached_signatures:
                duplicates_filtered += 1
                logger.debug(f"过滤重复记录: {url}")
            else:
                new_records.append(record)

        if duplicates_filtered > 0:
            logger.info(f"Layer 3 去重：过滤了 {duplicates_filtered} 条重复记录")

        return new_records

    async def _get_cached_signatures(self) -> Set[str]:
        """
        获取缓存的签名集合

        Returns:
            Set[str]: URL 签名集合
        """
        async with self._cache_lock:
            # 检查缓存是否有效
            if self._cache is not None:
                elapsed = time.time() - self._cache.fetched_at
                if elapsed < self.cache_ttl:
                    logger.debug(f"使用缓存（已缓存 {elapsed:.0f} 秒）")
                    return self._cache.signatures

            # 缓存过期或不存在，重新获取
            logger.info("缓存过期或不存在，从钉钉获取记录...")
            signatures = await self._fetch_signatures_from_dingtalk()

            # 更新缓存
            self._cache = CacheEntry(
                signatures=signatures,
                fetched_at=time.time(),
                record_count=len(signatures)
            )

            logger.info(f"缓存已更新：{len(signatures)} 条记录")
            return signatures

    async def _fetch_signatures_from_dingtalk(self) -> Set[str]:
        """
        从钉钉表格获取所有 URL 签名

        Returns:
            Set[str]: URL 签名集合
        """
        self._stats["api_calls"] += 1

        if not SDK_AVAILABLE:
            logger.warning("钉钉 SDK 不可用，跳过 Layer 3 去重")
            return set()

        try:
            from src.services.dingtalk import DingTalkClient

            client = DingTalkClient()
            token = client.get_access_token()

            # 设置请求头
            headers = notable_models.GetRecordsHeaders()
            headers.x_acs_dingtalk_access_token = token

            # 构建请求
            request = notable_models.GetRecordsRequest(
                operator_id=client.operator_id
            )

            # 调用 API
            response = client._sdk_client.get_records_with_options(
                client.base_id,
                client.sheet_id,
                request,
                headers,
                util_models.RuntimeOptions()
            )

            # 解析响应
            if not response or not response.records:
                return set()

            signatures = set()
            for record in response.records:
                fields = record.fields if hasattr(record, 'fields') else {}

                # 获取 URL
                url_field = fields.get(self.url_field_name, {})
                url = url_field.text if hasattr(url_field, 'text') else str(url_field)

                if url and url != self.url_field_name:
                    # 生成签名
                    signature = self.url_normalizer.make_signature(url)
                    signatures.add(signature)

            return signatures

        except Exception as e:
            logger.error(f"从钉钉获取记录失败: {e}")
            # 返回空集合，允许继续推送
            return set()

    def invalidate_cache(self) -> None:
        """使缓存失效"""
        self._cache = None
        logger.info("缓存已清除")

    def get_stats(self) -> Dict:
        """获取统计信息"""
        return {
            **self._stats,
            "cache_valid": self._cache is not None,
            "cache_record_count": self._cache.record_count if self._cache else 0,
            "cache_age_seconds": (
                time.time() - self._cache.fetched_at
            ) if self._cache else 0,
        }

    def reset_stats(self) -> None:
        """重置统计信息"""
        self._stats = {
            "cache_hits": 0,
            "cache_misses": 0,
            "api_calls": 0,
        }


# 默认实例
_default_checker: Optional[DingTalkRecordChecker] = None


def get_dingtalk_checker() -> DingTalkRecordChecker:
    """获取默认的钉钉记录检查器"""
    global _default_checker
    if _default_checker is None:
        _default_checker = DingTalkRecordChecker()
    return _default_checker


async def is_url_in_dingtalk(url: str) -> bool:
    """
    检查 URL 是否已存在于钉钉表格（便捷函数）

    Args:
        url: 待检查的 URL

    Returns:
        bool: 是否存在
    """
    checker = get_dingtalk_checker()
    return await checker.is_url_exists(url)


async def filter_new_dingtalk_records(
    records: List[Dict],
    url_key: str = "source_url"
) -> List[Dict]:
    """
    过滤出钉钉表格中不存在的新记录（便捷函数）

    Args:
        records: 记录列表
        url_key: URL 字段的键名

    Returns:
        List[Dict]: 新记录列表
    """
    checker = get_dingtalk_checker()
    return await checker.filter_new_records(records, url_key)
