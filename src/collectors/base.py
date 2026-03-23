from abc import ABC, abstractmethod
from typing import List
from src.models.tender import TenderInfo

class BaseCollector(ABC):
    """采集器基类"""

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    async def collect(self) -> List[TenderInfo]:
        """采集数据"""
        pass

    def validate_tender(self, tender: TenderInfo) -> bool:
        """验证招标信息有效性"""
        if not tender.title or len(tender.title) < 5:
            return False
        if not tender.company_name:
            return False
        if not tender.source_url:
            return False
        return True
