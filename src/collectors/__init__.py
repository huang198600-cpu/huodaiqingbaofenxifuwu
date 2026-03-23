"""
招标信息采集器
"""
from src.collectors.base import BaseCollector
from src.collectors.manual import ManualCollector
from src.collectors.bidcenter import BidCenterCollector
from src.collectors.enterprise_official import (
    EnterpriseOfficialCollector,
    EnterpriseConfig,
    TARGET_ENTERPRISES
)

__all__ = [
    "BaseCollector",
    "ManualCollector",
    "BidCenterCollector",
    "EnterpriseOfficialCollector",
    "EnterpriseConfig",
    "TARGET_ENTERPRISES",
]
