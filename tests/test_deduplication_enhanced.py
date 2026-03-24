"""
三层防护去重架构测试

测试内容：
1. URL 规范化测试
2. 标题相似度测试
3. 三层去重集成测试
"""
import pytest
from datetime import datetime
from typing import List

from src.utils.url_normalizer import (
    URLNormalizer,
    normalize_url,
    make_url_signature
)
from src.utils.title_similarity import (
    TitleSimilarityChecker,
    normalize_title,
    calculate_title_similarity,
    is_title_similar,
    make_title_signature
)
from src.processors.deduplication import (
    DeduplicationProcessor,
    DeduplicationStats,
    deduplicate_tenders
)
from src.models.tender import TenderInfo, IndustryType, SourceType


# ============================================================
# URL 规范化测试
# ============================================================

class TestURLNormalizer:
    """URL 规范化测试"""

    def test_normalize_protocol(self):
        """测试协议规范化"""
        normalizer = URLNormalizer()
        # 协议统一为小写，路径规范化会添加 /
        assert normalizer.normalize("HTTP://example.com") == "http://example.com/"
        assert normalizer.normalize("Https://example.com") == "https://example.com/"

    def test_normalize_www_prefix(self):
        """测试 www 前缀处理"""
        normalizer = URLNormalizer()
        # www 前缀被移除，路径规范化会添加 /
        assert normalizer.normalize("http://www.example.com") == "http://example.com/"
        assert normalizer.normalize("https://www.example.com/path") == "https://example.com/path"

    def test_normalize_tracking_params(self):
        """测试追踪参数移除"""
        normalizer = URLNormalizer()
        url1 = "http://example.com/page?id=123&utm_source=google"
        url2 = "http://example.com/page?id=123"

        assert normalizer.normalize(url1) == normalizer.normalize(url2)

    def test_normalize_query_sorting(self):
        """测试查询参数排序"""
        normalizer = URLNormalizer()
        url1 = "http://example.com?b=2&a=1"
        url2 = "http://example.com?a=1&b=2"

        assert normalizer.normalize(url1) == normalizer.normalize(url2)

    def test_normalize_trailing_slash(self):
        """测试末尾斜杠处理"""
        normalizer = URLNormalizer()
        assert normalizer.normalize("http://example.com/path/") == "http://example.com/path"
        assert normalizer.normalize("http://example.com/") == "http://example.com/"

    def test_signature_consistency(self):
        """测试签名一致性"""
        normalizer = URLNormalizer()

        # 不同形式但语义相同的 URL 应该产生相同的签名
        # 注意：HTTP 和 HTTPS 是不同的协议，不会产生相同签名
        urls = [
            "http://www.example.com/page?id=123&utm_source=test",
            "http://EXAMPLE.COM/page?id=123",
            "http://example.com/page/?id=123",
        ]

        signatures = [normalizer.make_signature(url) for url in urls]
        assert len(set(signatures)) == 1, "相同语义的 URL 应该产生相同的签名"

    def test_signature_uniqueness(self):
        """测试签名唯一性"""
        normalizer = URLNormalizer()

        # 不同的 URL 应该产生不同的签名
        url1 = "http://example.com/page1"
        url2 = "http://example.com/page2"

        assert normalizer.make_signature(url1) != normalizer.make_signature(url2)

    def test_empty_url(self):
        """测试空 URL"""
        normalizer = URLNormalizer()
        assert normalizer.normalize("") == ""
        assert normalizer.make_signature("") != normalizer.make_signature("http://example.com")


# ============================================================
# 标题相似度测试
# ============================================================

class TestTitleSimilarity:
    """标题相似度测试"""

    def test_normalize_noise_prefix(self):
        """测试噪音前缀移除"""
        checker = TitleSimilarityChecker()

        # 移除招标标签
        title1 = "【招标】比亚迪国际物流服务采购"
        title2 = "比亚迪国际物流服务采购"

        assert checker.normalize(title1) == checker.normalize(title2)

    def test_normalize_brackets(self):
        """测试不同括号处理"""
        checker = TitleSimilarityChecker()

        titles = [
            "【招标】测试标题",
            "〖公告〗测试标题",
            "[采购]测试标题",
            "（公告）测试标题",
        ]

        normalized = [checker.normalize(t) for t in titles]
        assert len(set(normalized)) == 1, "不同括号形式的标题应该规范化为相同"

    def test_similarity_identical(self):
        """测试完全相同的标题"""
        checker = TitleSimilarityChecker()

        title = "比亚迪国际物流服务采购公告"
        assert checker.calculate_similarity(title, title) == 1.0

    def test_similarity_subset(self):
        """测试子串关系"""
        checker = TitleSimilarityChecker()

        title1 = "比亚迪国际物流服务采购"
        title2 = "比亚迪国际物流服务采购公告"

        # 互为子串应该返回高相似度
        similarity = checker.calculate_similarity(title1, title2)
        assert similarity >= 0.95

    def test_similarity_different(self):
        """测试不同的标题"""
        checker = TitleSimilarityChecker()

        title1 = "比亚迪国际物流服务采购"
        title2 = "华为电子元器件招标"

        similarity = checker.calculate_similarity(title1, title2)
        assert similarity < 0.5

    def test_similarity_threshold(self):
        """测试相似度阈值"""
        checker = TitleSimilarityChecker(similarity_threshold=0.85)

        # 相似但不完全相同
        title1 = "比亚迪国际物流服务采购项目"
        title2 = "比亚迪国际物流服务采购"

        # 应该判定为相似
        assert checker.calculate_similarity(title1, title2) >= 0.85

    def test_signature_consistency(self):
        """测试签名一致性"""
        checker = TitleSimilarityChecker()

        # 规范化后相同的标题应该产生相同的签名
        titles = [
            "【招标】测试标题",
            "〖公告〗测试标题",
            "测试标题",
        ]

        signatures = [checker.make_signature(t) for t in titles]
        assert len(set(signatures)) == 1, "规范化后相同的标题应该产生相同的签名"

    def test_empty_title(self):
        """测试空标题"""
        checker = TitleSimilarityChecker()
        assert checker.normalize("") == ""
        assert checker.make_signature("") != checker.make_signature("测试标题")


# ============================================================
# Layer 1 内存去重测试
# ============================================================

class TestLayer1Deduplication:
    """Layer 1 内存去重测试"""

    def _create_tender(self, title: str, url: str) -> TenderInfo:
        """创建测试用的 TenderInfo"""
        return TenderInfo(
            title=title,
            company_name="测试公司",
            industry=IndustryType.OTHER,
            source_type=SourceType.OFFICIAL,
            source_url=url,
            publish_date=datetime.now()
        )

    def test_deduplicate_by_url(self):
        """测试 URL 去重"""
        processor = DeduplicationProcessor()

        tenders = [
            self._create_tender("标题1", "http://example.com/page1"),
            self._create_tender("标题2", "http://example.com/page1"),  # 相同 URL
            self._create_tender("标题3", "http://example.com/page2"),
        ]

        result = processor.deduplicate(tenders)

        assert len(result) == 2
        assert result[0].title == "标题1"
        assert result[1].title == "标题3"

    def test_deduplicate_by_normalized_url(self):
        """测试规范化后的 URL 去重"""
        processor = DeduplicationProcessor()

        # 使用相同协议的 URL（HTTP 和 HTTPS 会被视为不同）
        # 注意：utm_source 是追踪参数，会被移除
        tenders = [
            self._create_tender("标题1", "http://www.example.com/page?id=1&utm_source=test"),
            self._create_tender("标题2", "http://EXAMPLE.COM/page?id=1"),  # 规范化后相同
        ]

        result = processor.deduplicate(tenders)

        assert len(result) == 1

    def test_deduplicate_by_title(self):
        """测试标题去重"""
        processor = DeduplicationProcessor()

        tenders = [
            self._create_tender("【招标】测试标题", "http://example.com/1"),
            self._create_tender("测试标题", "http://example.com/2"),  # 规范化后相同
            self._create_tender("不同标题", "http://example.com/3"),
        ]

        result = processor.deduplicate(tenders)

        assert len(result) == 2

    def test_stats(self):
        """测试统计信息"""
        processor = DeduplicationProcessor()

        tenders = [
            self._create_tender("标题1", "http://example.com/1"),
            self._create_tender("标题1", "http://example.com/1"),  # URL 重复
            self._create_tender("标题2", "http://example.com/2"),
        ]

        processor.deduplicate(tenders)
        stats = processor.get_stats_dict()

        assert stats["total_input"] == 3
        assert stats["url_duplicates"] == 1
        assert stats["unique_output"] == 2

    def test_reset(self):
        """测试重置"""
        processor = DeduplicationProcessor()

        tenders = [
            self._create_tender("标题1", "http://example.com/1"),
        ]

        processor.deduplicate(tenders)
        assert processor.get_seen_count() == 1

        processor.reset()
        assert processor.get_seen_count() == 0

    def test_is_duplicate_url(self):
        """测试 URL 重复检查"""
        processor = DeduplicationProcessor()

        url = "http://example.com/page"

        # 初始不存在
        assert not processor.is_duplicate_url(url)

        # 添加后存在
        processor.add_seen(url, "标题")
        assert processor.is_duplicate_url(url)

    def test_is_duplicate_title(self):
        """测试标题重复检查"""
        processor = DeduplicationProcessor()

        title = "测试标题"

        # 初始不存在
        assert not processor.is_duplicate_title(title)

        # 添加后存在
        processor.add_seen("http://example.com", title)
        assert processor.is_duplicate_title(title)


# ============================================================
# 集成测试
# ============================================================

class TestIntegration:
    """集成测试"""

    def _create_tender(self, title: str, url: str, company: str = "测试公司") -> TenderInfo:
        """创建测试用的 TenderInfo"""
        return TenderInfo(
            title=title,
            company_name=company,
            industry=IndustryType.OTHER,
            source_type=SourceType.OFFICIAL,
            source_url=url,
            publish_date=datetime.now()
        )

    def test_three_layer_scenario(self):
        """测试三层去重场景"""
        # Layer 1: 内存去重
        processor = DeduplicationProcessor()

        tenders = [
            # 原始数据
            self._create_tender("【招标】比亚迪国际物流采购", "http://byd.com/tender/1"),
            self._create_tender("比亚迪国际物流采购", "http://byd.com/tender/1?utm=ga"),  # URL 规范化后重复
            self._create_tender("华为电子元器件采购", "http://huawei.com/tender/1"),
            self._create_tender("【公告】华为电子元器件采购", "http://huawei.com/tender/2"),  # 标题相似
            self._create_tender("小米手机配件招标", "http://xiaomi.com/tender/1"),
        ]

        result = processor.deduplicate(tenders)
        stats = processor.get_stats_dict()

        # 应该过滤掉 2 条重复
        assert len(result) == 3
        assert stats["url_duplicates"] + stats["title_duplicates"] == 2

    def test_convenience_functions(self):
        """测试便捷函数"""
        # URL 规范化 - 使用相同协议，utm_source 是追踪参数会被移除
        url1 = "http://www.example.com/page?id=1&utm_source=test"
        url2 = "http://example.com/page?id=1"

        assert normalize_url(url1) == normalize_url(url2)
        assert make_url_signature(url1) == make_url_signature(url2)

        # 标题相似度
        title1 = "【招标】测试标题"
        title2 = "测试标题"

        assert normalize_title(title1) == normalize_title(title2)
        assert make_title_signature(title1) == make_title_signature(title2)
        assert calculate_title_similarity(title1, title2) >= 0.95

    def test_empty_input(self):
        """测试空输入"""
        processor = DeduplicationProcessor()

        result = processor.deduplicate([])
        assert result == []

        stats = processor.get_stats_dict()
        assert stats["total_input"] == 0
        assert stats["unique_output"] == 0


# ============================================================
# 运行测试
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
