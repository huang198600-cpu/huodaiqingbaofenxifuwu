# src/models/enterprise.py
"""
企业库数据模型

用于管理需要监控的企业信息，包括：
- 企业基本信息（名称、行业、官网）
- 采集优先级和检查频率
- 发现来源和统计信息
"""

from datetime import datetime, timedelta
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field
from urllib.parse import urlparse


class EnterprisePriority(str, Enum):
    """企业优先级"""
    A = "A"  # 出口百强，每2小时检查
    B = "B"  # 行业龙头，每6小时检查
    C = "C"  # 一般企业，每12小时检查

    @property
    def check_frequency_hours(self) -> int:
        """获取检查频率（小时）"""
        frequencies = {
            EnterprisePriority.A: 2,
            EnterprisePriority.B: 6,
            EnterprisePriority.C: 12
        }
        return frequencies[self]


class EnterpriseStatus(str, Enum):
    """企业状态"""
    ACTIVE = "active"      # 正常监控
    INACTIVE = "inactive"  # 暂停监控
    ERROR = "error"        # 采集错误


class Enterprise(BaseModel):
    """企业模型"""

    # 基本信息
    name: str = Field(..., description="企业名称")
    industry: Optional[str] = Field(None, description="所属行业")
    official_website: Optional[str] = Field(None, description="企业官网")
    tender_page_url: Optional[str] = Field(None, description="招标页面URL")

    # 分类信息
    is_export_enterprise: bool = Field(False, description="是否为出口企业")
    priority: EnterprisePriority = Field(EnterprisePriority.C, description="优先级")

    # 状态
    status: EnterpriseStatus = Field(EnterpriseStatus.ACTIVE, description="状态")

    # 发现信息
    discovery_source: Optional[str] = Field(None, description="发现来源：glm_generated/manual/import/search")
    discovered_at: Optional[datetime] = Field(None, description="发现时间")

    # 检查信息
    last_checked_at: Optional[datetime] = Field(None, description="上次检查时间")
    last_tender_count: int = Field(0, description="上次发现的招标数")
    last_valid_count: int = Field(0, description="上次发现的有效招标数")
    last_error: Optional[str] = Field(None, description="上次错误信息")

    # 统计信息
    total_tenders_found: int = Field(0, description="累计发现招标数")
    valid_tenders_found: int = Field(0, description="累计有效招标数")
    consecutive_errors: int = Field(0, description="连续错误次数")

    # 时间戳
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")

    @property
    def check_frequency_hours(self) -> int:
        """获取检查频率（小时）"""
        return self.priority.check_frequency_hours

    @property
    def valid_rate(self) -> float:
        """计算有效率"""
        if self.total_tenders_found == 0:
            return 0.0
        return self.valid_tenders_found / self.total_tenders_found

    def should_check(self) -> bool:
        """
        判断是否应该检查

        Returns:
            True 如果应该检查，False 如果不需要检查
        """
        # 非活跃状态不检查
        if self.status != EnterpriseStatus.ACTIVE:
            return False

        # 从未检查过，应该检查
        if self.last_checked_at is None:
            return True

        # 检查是否超过检查频率
        next_check_time = self.last_checked_at + timedelta(hours=self.check_frequency_hours)
        return datetime.now() >= next_check_time

    def mark_checked(self, tenders_found: int = 0, valid_found: int = 0):
        """
        标记已检查

        Args:
            tenders_found: 本次发现的招标数
            valid_found: 本次发现的有效招标数
        """
        self.last_checked_at = datetime.now()
        self.last_tender_count = tenders_found
        self.last_valid_count = valid_found
        self.last_error = None
        self.consecutive_errors = 0
        self.updated_at = datetime.now()

    def mark_error(self, error_message: str):
        """
        标记错误

        Args:
            error_message: 错误信息
        """
        self.last_checked_at = datetime.now()
        self.last_error = error_message
        self.consecutive_errors += 1
        self.updated_at = datetime.now()

        # 连续错误超过5次，自动暂停
        if self.consecutive_errors >= 5:
            self.status = EnterpriseStatus.INACTIVE

    def update_statistics(self, tenders_found: int, valid_found: int):
        """
        更新统计信息（累加）

        Args:
            tenders_found: 本次发现的招标数
            valid_found: 本次发现的有效招标数
        """
        self.total_tenders_found += tenders_found
        self.valid_tenders_found += valid_found
        self.updated_at = datetime.now()

    def is_valid_website(self) -> bool:
        """
        验证官网URL是否有效

        Returns:
            True 如果URL有效
        """
        if not self.official_website:
            return False

        try:
            result = urlparse(self.official_website)
            return all([result.scheme in ('http', 'https'), result.netloc])
        except:
            return False

    def to_dict(self) -> dict:
        """序列化为字典"""
        return {
            "name": self.name,
            "industry": self.industry,
            "official_website": self.official_website,
            "tender_page_url": self.tender_page_url,
            "is_export_enterprise": self.is_export_enterprise,
            "priority": self.priority.value,
            "status": self.status.value,
            "discovery_source": self.discovery_source,
            "discovered_at": self.discovered_at.isoformat() if self.discovered_at else None,
            "last_checked_at": self.last_checked_at.isoformat() if self.last_checked_at else None,
            "last_tender_count": self.last_tender_count,
            "last_valid_count": self.last_valid_count,
            "total_tenders_found": self.total_tenders_found,
            "valid_tenders_found": self.valid_tenders_found,
            "valid_rate": self.valid_rate,
            "check_frequency_hours": self.check_frequency_hours,
            "consecutive_errors": self.consecutive_errors,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Enterprise":
        """从字典创建"""
        # 处理枚举值
        if "priority" in data and isinstance(data["priority"], str):
            data["priority"] = EnterprisePriority(data["priority"])
        if "status" in data and isinstance(data["status"], str):
            data["status"] = EnterpriseStatus(data["status"])

        # 处理日期
        if "discovered_at" in data and isinstance(data["discovered_at"], str):
            data["discovered_at"] = datetime.fromisoformat(data["discovered_at"])
        if "last_checked_at" in data and isinstance(data["last_checked_at"], str):
            data["last_checked_at"] = datetime.fromisoformat(data["last_checked_at"])

        return cls(**data)


class EnterpriseDatabase:
    """企业数据库表（SQLAlchemy）"""

    __tablename__ = "enterprises"

    # 这个类在 database.py 中实现
    # 这里只是定义接口规范
    pass
