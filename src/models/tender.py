from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional


class SourceType(str, Enum):
    """数据源类型"""
    MANUAL = "manual"
    ALIBABA_1688 = "1688"
    JD = "jd"
    TMALL = "tmall"
    OFFICIAL = "official"
    BIDCENTER = "bidcenter"  # 采招网
    CHINABIDDING = "chinabidding"  # 中国采购与招标网


class IndustryType(str, Enum):
    """目标行业"""
    NEW_ENERGY = "new_energy"
    PV = "pv"
    AUTOMOTIVE = "automotive"
    FURNITURE = "furniture"
    LOGISTICS = "logistics"  # 物流运输
    CONSTRUCTION = "construction"  # 工程建设
    MANUFACTURING = "manufacturing"  # 机械设备
    HEALTHCARE = "healthcare"  # 医疗卫生
    ENERGY = "energy"  # 能源电力
    IT = "it"  # IT科技
    OTHER = "other"  # 其他


class TenderAnalysis(BaseModel):
    """AI分析结果模型"""
    is_logistics_company: bool = False
    industry: str = "未知"
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    deadline: Optional[datetime] = None
    relevance_score: int = 0
    confidence: int = 0
    summary: str = ""
    analyzed_at: datetime = Field(default_factory=datetime.now)


class TenderInfo(BaseModel):
    """招标信息模型"""

    class Config:
        anystr_strip_whitespace = True

    id: Optional[int] = None
    title: str = Field(..., description="招标标题")
    company_name: str = Field(..., description="发布公司名称")
    industry: IndustryType = Field(..., description="所属行业")
    source_type: SourceType = Field(..., description="数据源类型")
    source_url: str = Field(..., description="来源URL")
    publish_date: datetime = Field(..., description="发布日期")
    deadline: Optional[datetime] = Field(None, description="截止日期")
    description: Optional[str] = Field(None, description="招标描述")
    contact_info: Optional[str] = Field(None, description="联系方式")
    is_processed: bool = Field(False, description="是否已处理")
    created_at: datetime = Field(default_factory=datetime.now)

    # AI分析字段（新增）
    is_logistics_company: Optional[bool] = None
    ai_industry: Optional[str] = None
    ai_confidence: Optional[int] = None
    ai_relevance_score: Optional[int] = None
    quality_level: Optional[str] = None  # A/B/C
    ai_summary: Optional[str] = None
    analyzed_at: Optional[datetime] = None

    # 原始内容（用于追溯）
    raw_content: Optional[str] = None

    def serialize_datetime(dt: Optional[datetime]) -> Optional[str]:
        """序列化datetime为ISO格式字符串"""
        return dt.isoformat() if dt else None
