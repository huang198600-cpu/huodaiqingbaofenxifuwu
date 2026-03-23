from typing import List, Set
from src.models.tender import TenderInfo

class DeduplicationProcessor:
    """去重处理器"""

    def __init__(self):
        self.seen_urls: Set[str] = set()
        self.seen_titles: Set[str] = set()

    def deduplicate(self, tenders: List[TenderInfo]) -> List[TenderInfo]:
        """去重"""
        unique_tenders = []

        for tender in tenders:
            if tender.source_url in self.seen_urls:
                print(f"重复URL: {tender.source_url}")
                continue

            if self._is_similar_title(tender.title):
                print(f"重复标题: {tender.title}")
                continue

            unique_tenders.append(tender)
            self.seen_urls.add(tender.source_url)
            self.seen_titles.add(tender.title.lower())

        return unique_tenders

    def _is_similar_title(self, title: str) -> bool:
        """判断标题是否相似"""
        title_lower = title.lower()

        for seen_title in self.seen_titles:
            if title_lower in seen_title or seen_title in title_lower:
                return True

        return False

    def reset(self):
        """重置去重状态"""
        self.seen_urls.clear()
        self.seen_titles.clear()
