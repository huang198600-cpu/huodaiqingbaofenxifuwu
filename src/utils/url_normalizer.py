"""
URL 规范化工具 - 用于去重

功能:
- URL 规范化：协议统一、www前缀处理、追踪参数移除、查询参数排序
- SHA256 签名生成
"""
import hashlib
from typing import Optional, Set
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode


# 常见的追踪参数（需要移除）
TRACKING_PARAMS: Set[str] = {
    # 通用追踪参数
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "fbclid", "gclid", "ref", "source", "from",
    # 时间戳和随机数
    "t", "timestamp", "_t", "_time", "rand", "random",
    # 会话相关
    "session_id", "sid", "sessionid",
    # 其他追踪
    "spm", "track", "tracker", "affiliate", "aff",
}


class URLNormalizer:
    """URL 规范化器"""

    def __init__(self, remove_tracking: bool = True, sort_params: bool = True):
        """
        初始化 URL 规范化器

        Args:
            remove_tracking: 是否移除追踪参数
            sort_params: 是否排序查询参数
        """
        self.remove_tracking = remove_tracking
        self.sort_params = sort_params

    def normalize(self, url: str) -> str:
        """
        规范化 URL

        Args:
            url: 原始 URL

        Returns:
            str: 规范化后的 URL
        """
        if not url:
            return ""

        try:
            parsed = urlparse(url)

            # 1. 协议统一为小写
            scheme = parsed.scheme.lower()

            # 2. 域名统一为小写
            netloc = parsed.netloc.lower()

            # 3. 移除默认端口
            if netloc.endswith(":80") and scheme == "http":
                netloc = netloc[:-3]
            elif netloc.endswith(":443") and scheme == "https":
                netloc = netloc[:-4]

            # 4. 标准化 www 前缀（移除 www.）
            if netloc.startswith("www."):
                netloc = netloc[4:]

            # 5. 路径规范化
            path = parsed.path
            if not path:
                path = "/"
            # 移除末尾斜杠（根路径除外）
            if path != "/" and path.endswith("/"):
                path = path[:-1]

            # 6. 处理查询参数
            query = self._normalize_query(parsed.query)

            # 7. 移除 fragment（锚点）
            fragment = ""

            # 重建 URL
            normalized = urlunparse((scheme, netloc, path, "", query, fragment))
            return normalized

        except Exception:
            # 解析失败，返回原始 URL 的小写版本
            return url.lower().strip()

    def _normalize_query(self, query: str) -> str:
        """
        规范化查询参数

        Args:
            query: 查询字符串

        Returns:
            str: 规范化后的查询字符串
        """
        if not query:
            return ""

        # 解析查询参数
        params = parse_qsl(query, keep_blank_values=True)

        # 过滤追踪参数
        if self.remove_tracking:
            params = [
                (k, v) for k, v in params
                if k.lower() not in TRACKING_PARAMS
            ]

        # 排序参数
        if self.sort_params:
            params = sorted(params, key=lambda x: (x[0].lower(), x[1]))

        # 重建查询字符串
        return urlencode(params, doseq=True)

    def make_signature(self, url: str) -> str:
        """
        生成 URL 的 SHA256 签名

        Args:
            url: 原始 URL

        Returns:
            str: SHA256 哈希值（64字符）
        """
        normalized = self.normalize(url)
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    def make_short_signature(self, url: str, length: int = 16) -> str:
        """
        生成 URL 的短签名

        Args:
            url: 原始 URL
            length: 签名长度（默认16）

        Returns:
            str: 短签名
        """
        return self.make_signature(url)[:length]


# 默认实例
_default_normalizer = URLNormalizer()


def normalize_url(url: str) -> str:
    """
    规范化 URL（便捷函数）

    Args:
        url: 原始 URL

    Returns:
        str: 规范化后的 URL
    """
    return _default_normalizer.normalize(url)


def make_url_signature(url: str) -> str:
    """
    生成 URL 的 SHA256 签名（便捷函数）

    Args:
        url: 原始 URL

    Returns:
        str: SHA256 哈希值
    """
    return _default_normalizer.make_signature(url)
