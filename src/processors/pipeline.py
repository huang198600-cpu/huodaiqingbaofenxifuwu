from typing import List
from src.models.tender import TenderInfo
from src.processors.filters import KeywordFilter
from src.processors.deduplication import DeduplicationProcessor

class ProcessingPipeline:
    """数据处理管道"""

    def __init__(self):
        self.keyword_filter = KeywordFilter()
        self.deduplication = DeduplicationProcessor()

    def process(self, tenders: List[TenderInfo]) -> List[TenderInfo]:
        """执行处理流程"""
        print(f"原始数据: {len(tenders)} 条")

        # 1. 过滤货代同行
        filtered = self.keyword_filter.filter_competitors(tenders)
        print(f"过滤后: {len(filtered)} 条")

        # 2. 去重
        unique = self.deduplication.deduplicate(filtered)
        print(f"去重后: {len(unique)} 条")

        return unique

    def reset(self):
        """重置处理管道状态"""
        self.deduplication.reset()
