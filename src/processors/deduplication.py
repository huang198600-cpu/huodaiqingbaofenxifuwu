"""
去重处理器 - Layer 1 内存去重

使用规范化签名进行去重，替代原始字符串比较：
- URL: 使用 SHA256 签名
- 标题: 使用相似度检测 + MD5 签名
"""
from typing import List, Dict, Set, Optional
from dataclasses import dataclass, field

from src.models.tender import TenderInfo
from src.utils.url_normalizer import URLNormalizer, make_url_signature
from src.utils.title_similarity import TitleSimilarityChecker, make_title_signature


@dataclass
class DeduplicationStats:
    """去重统计信息"""
    total_input: int = 0
    url_duplicates: int = 0
    title_duplicates: int = 0
    unique_output: int = 0

    def to_dict(self) -> Dict:
        return {
            "total_input": self.total_input,
            "url_duplicates": self.url_duplicates,
            "title_duplicates": self.title_duplicates,
            "unique_output": self.unique_output,
        }


class DeduplicationProcessor:
    """
    去重处理器 - Layer 1 内存去重

    功能：
    - URL 规范化签名去重
    - 标题相似度检测去重
    - 统计信息收集
    """

    def __init__(
        self,
        url_normalizer: Optional[URLNormalizer] = None,
        title_checker: Optional[TitleSimilarityChecker] = None
    ):
        """
        初始化去重处理器

        Args:
            url_normalizer: URL 规范化器（可选）
            title_checker: 标题相似度检测器（可选）
        """
        self.url_normalizer = url_normalizer or URLNormalizer()
        self.title_checker = title_checker or TitleSimilarityChecker()

        # 存储已见签名
        self._seen_url_signatures: Set[str] = set()
        self._seen_title_signatures: Set[str] = set()
        # 存储原始标题（用于相似度检测）
        self._seen_titles: List[str] = []

        # 统计信息
        self._stats = DeduplicationStats()

    def deduplicate(self, tenders: List[TenderInfo]) -> List[TenderInfo]:
        """
        去重

        Args:
            tenders: 待去重的招标信息列表

        Returns:
            List[TenderInfo]: 去重后的列表
        """
        self._stats.total_input = len(tenders)
        unique_tenders = []

        for tender in tenders:
            # 生成 URL 签名
            url_signature = self.url_normalizer.make_signature(tender.source_url)

            # 检查 URL 重复
            if url_signature in self._seen_url_signatures:
                print(f"重复URL: {tender.source_url}")
                self._stats.url_duplicates += 1
                continue

            # 生成标题签名
            title_signature = self.title_checker.make_signature(tender.title)

            # 检查标题重复（使用签名快速比较）
            if title_signature in self._seen_title_signatures:
                print(f"重复标题: {tender.title}")
                self._stats.title_duplicates += 1
                continue

            # 额外检查：标题相似度检测（针对轻微变化的标题）
            if self._is_similar_to_seen(tender.title):
                print(f"相似标题: {tender.title}")
                self._stats.title_duplicates += 1
                continue

            # 通过所有检查，添加到唯一列表
            unique_tenders.append(tender)
            self._seen_url_signatures.add(url_signature)
            self._seen_title_signatures.add(title_signature)
            self._seen_titles.append(tender.title)  # 保存原始标题用于相似度检测

        self._stats.unique_output = len(unique_tenders)
        return unique_tenders

    def _is_similar_to_seen(self, title: str) -> bool:
        """
        检查标题是否与已见标题相似

        Args:
            title: 待检查的标题

        Returns:
            bool: 是否相似
        """
        # 如果没有已见标题，直接返回 False
        if not self._seen_titles:
            return False

        # 使用标题检查器进行相似度检测
        return self.title_checker.is_similar(title, self._seen_titles)

    def is_duplicate_url(self, url: str) -> bool:
        """
        检查 URL 是否重复

        Args:
            url: 待检查的 URL

        Returns:
            bool: 是否重复
        """
        signature = self.url_normalizer.make_signature(url)
        return signature in self._seen_url_signatures

    def is_duplicate_title(self, title: str) -> bool:
        """
        检查标题是否重复

        Args:
            title: 待检查的标题

        Returns:
            bool: 是否重复
        """
        signature = self.title_checker.make_signature(title)
        return signature in self._seen_title_signatures

    def add_seen(self, url: str, title: str) -> None:
        """
        手动添加已见的 URL 和标题

        Args:
            url: URL
            title: 标题
        """
        self._seen_url_signatures.add(self.url_normalizer.make_signature(url))
        self._seen_title_signatures.add(self.title_checker.make_signature(title))
        self._seen_titles.append(title)

    def get_stats(self) -> DeduplicationStats:
        """
        获取统计信息

        Returns:
            DeduplicationStats: 统计信息
        """
        return self._stats

    def get_stats_dict(self) -> Dict:
        """
        获取统计信息字典

        Returns:
            Dict: 统计信息
        """
        return self._stats.to_dict()

    def reset(self) -> None:
        """重置去重状态"""
        self._seen_url_signatures.clear()
        self._seen_title_signatures.clear()
        self._seen_titles.clear()
        self._stats = DeduplicationStats()

    def get_seen_count(self) -> int:
        """获取已见记录数量"""
        return len(self._seen_url_signatures)


class BatchDeduplicationProcessor(DeduplicationProcessor):
    """
    批量去重处理器 - 支持分批处理

    功能：
    - 继承 DeduplicationProcessor 的所有功能
    - 支持按批次处理大量数据
    """

    def deduplicate_batch(
        self,
        tenders: List[TenderInfo],
        batch_size: int = 100
    ) -> List[TenderInfo]:
        """
        分批去重

        Args:
            tenders: 待去重的招标信息列表
            batch_size: 批次大小

        Returns:
            List[TenderInfo]: 去重后的列表
        """
        all_unique = []

        for i in range(0, len(tenders), batch_size):
            batch = tenders[i:i + batch_size]
            unique_batch = self.deduplicate(batch)
            all_unique.extend(unique_batch)

        return all_unique


# 便捷函数
def deduplicate_tenders(tenders: List[TenderInfo]) -> List[TenderInfo]:
    """
    去重招标信息（便捷函数）

    Args:
        tenders: 待去重的招标信息列表

    Returns:
        List[TenderInfo]: 去重后的列表
    """
    processor = DeduplicationProcessor()
    return processor.deduplicate(tenders)
