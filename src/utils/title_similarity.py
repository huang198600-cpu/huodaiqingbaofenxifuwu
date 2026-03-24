"""
标题相似度检测工具 - 用于去重

功能:
- 标题规范化：移除噪音词（【招标】等标签）
- 相似度检测：SequenceMatcher，默认阈值 0.85
- MD5 签名生成
"""
import hashlib
import re
from difflib import SequenceMatcher
from typing import List, Optional, Set


# 需要移除的噪音前缀/后缀
NOISE_PATTERNS = [
    # 招标相关标签
    r"^【[^】]+】",          # 【招标】
    r"^〖[^〗]+〗",          # 〖公告〗
    r"^\[[^\]]+\]",          # [采购]
    r"^（[^）]+）",          # （公告）
    r"^\([^)]+\)",           # (招标)
    # 序号
    r"^\d+[\.、]\s*",        # 1. 或 1、
    r"^第\d+[期次]",         # 第1期、第2次
    # 空格
    r"^\s+",
    r"\s+$",
]

# 需要移除的噪音词汇
NOISE_WORDS = [
    "招标公告", "采购公告", "中标公告", "竞争性谈判",
    "公开招标", "邀请招标", "询价公告",
]


class TitleSimilarityChecker:
    """标题相似度检测器"""

    def __init__(
        self,
        similarity_threshold: float = 0.85,
        normalize_titles: bool = True
    ):
        """
        初始化标题相似度检测器

        Args:
            similarity_threshold: 相似度阈值（0-1），默认 0.85
            normalize_titles: 是否规范化标题
        """
        self.similarity_threshold = similarity_threshold
        self.normalize_titles = normalize_titles
        self._seen_titles: Set[str] = set()

    def normalize(self, title: str) -> str:
        """
        规范化标题

        Args:
            title: 原始标题

        Returns:
            str: 规范化后的标题
        """
        if not title:
            return ""

        result = title.strip()

        # 应用噪音模式移除
        for pattern in NOISE_PATTERNS:
            result = re.sub(pattern, "", result, flags=re.IGNORECASE)

        # 移除噪音词汇
        for word in NOISE_WORDS:
            result = re.sub(re.escape(word), "", result, flags=re.IGNORECASE)

        # 再次清理空白
        result = re.sub(r"\s+", " ", result).strip()

        # 转小写用于比较
        return result.lower()

    def calculate_similarity(self, title1: str, title2: str) -> float:
        """
        计算两个标题的相似度

        Args:
            title1: 第一个标题
            title2: 第二个标题

        Returns:
            float: 相似度（0-1）
        """
        # 规范化
        if self.normalize_titles:
            t1 = self.normalize(title1)
            t2 = self.normalize(title2)
        else:
            t1 = title1.lower()
            t2 = title2.lower()

        # 快速检查：完全相同
        if t1 == t2:
            return 1.0

        # 快速检查：一个是另一个的子串
        if t1 in t2 or t2 in t1:
            return 0.95

        # 使用 SequenceMatcher 计算相似度
        return SequenceMatcher(None, t1, t2).ratio()

    def is_similar(self, title: str, other_titles: Optional[List[str]] = None) -> bool:
        """
        检查标题是否与已知标题相似

        Args:
            title: 待检查的标题
            other_titles: 用于比较的标题列表（None 则使用内部缓存）

        Returns:
            bool: 是否存在相似标题
        """
        if not title:
            return False

        compare_titles = other_titles if other_titles is not None else list(self._seen_titles)

        for seen_title in compare_titles:
            similarity = self.calculate_similarity(title, seen_title)
            if similarity >= self.similarity_threshold:
                return True

        return False

    def find_similar(
        self,
        title: str,
        candidates: List[str]
    ) -> List[tuple]:
        """
        在候选列表中找出所有相似的标题

        Args:
            title: 待检查的标题
            candidates: 候选标题列表

        Returns:
            List[tuple]: 相似标题列表 [(title, similarity), ...]
        """
        similar = []
        for candidate in candidates:
            similarity = self.calculate_similarity(title, candidate)
            if similarity >= self.similarity_threshold:
                similar.append((candidate, similarity))

        # 按相似度排序
        similar.sort(key=lambda x: x[1], reverse=True)
        return similar

    def add_title(self, title: str) -> None:
        """
        添加标题到已见集合

        Args:
            title: 标题
        """
        if title:
            normalized = self.normalize(title) if self.normalize_titles else title.lower()
            self._seen_titles.add(normalized)

    def make_signature(self, title: str) -> str:
        """
        生成标题的 MD5 签名

        Args:
            title: 原始标题

        Returns:
            str: MD5 哈希值（32字符）
        """
        normalized = self.normalize(title) if self.normalize_titles else title.lower().strip()
        return hashlib.md5(normalized.encode("utf-8")).hexdigest()

    def reset(self) -> None:
        """重置已见标题集合"""
        self._seen_titles.clear()

    def get_seen_count(self) -> int:
        """获取已见标题数量"""
        return len(self._seen_titles)


# 默认实例
_default_checker = TitleSimilarityChecker()


def normalize_title(title: str) -> str:
    """
    规范化标题（便捷函数）

    Args:
        title: 原始标题

    Returns:
        str: 规范化后的标题
    """
    return _default_checker.normalize(title)


def calculate_title_similarity(title1: str, title2: str) -> float:
    """
    计算标题相似度（便捷函数）

    Args:
        title1: 第一个标题
        title2: 第二个标题

    Returns:
        float: 相似度（0-1）
    """
    return _default_checker.calculate_similarity(title1, title2)


def is_title_similar(title: str, candidates: List[str]) -> bool:
    """
    检查标题是否相似（便捷函数）

    Args:
        title: 待检查的标题
        candidates: 候选标题列表

    Returns:
        bool: 是否存在相似标题
    """
    return _default_checker.is_similar(title, candidates)


def make_title_signature(title: str) -> str:
    """
    生成标题的 MD5 签名（便捷函数）

    Args:
        title: 原始标题

    Returns:
        str: MD5 哈希值
    """
    return _default_checker.make_signature(title)
