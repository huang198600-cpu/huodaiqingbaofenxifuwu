from typing import List
from datetime import datetime
from src.collectors.base import BaseCollector
from src.models.tender import TenderInfo, SourceType, IndustryType

class ManualCollector(BaseCollector):
    """人工采集器"""

    def __init__(self):
        super().__init__("人工采集")

    async def collect(self) -> List[TenderInfo]:
        return []

    async def add_manual_tender(
        self,
        title: str,
        company_name: str,
        industry: IndustryType,
        source_url: str,
        publish_date: datetime,
        description: str = None,
        contact_info: str = None
    ) -> TenderInfo:
        tender = TenderInfo(
            title=title,
            company_name=company_name,
            industry=industry,
            source_type=SourceType.MANUAL,
            source_url=source_url,
            publish_date=publish_date,
            description=description,
            contact_info=contact_info
        )

        if self.validate_tender(tender):
            return tender
        raise ValueError("无效的招标信息")
