from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, create_engine
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./tender_service.db")

# 创建异步引擎
async_engine = create_async_engine(
    DATABASE_URL,
    echo=False
)

# 创建异步会话工厂
async_session_maker = sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# 同步支持（用于向后兼容）
sync_engine = create_engine(
    DATABASE_URL.replace("+aiosqlite", ""),
    echo=False
)

Base = declarative_base()

class TenderTable(Base):
    """招标信息数据库表"""
    __tablename__ = "tenders"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False, index=True)
    company_name = Column(String(200), nullable=False, index=True)
    industry = Column(String(50), nullable=False)
    source_type = Column(String(50), nullable=False)
    source_url = Column(String(1000), nullable=False, unique=True)

    # 去重哈希字段
    source_url_hash = Column(String(64), nullable=True, unique=True, index=True)  # SHA256
    title_hash = Column(String(32), nullable=True, index=True)  # MD5

    publish_date = Column(DateTime, nullable=False)
    deadline = Column(DateTime, nullable=True)
    description = Column(Text, nullable=True)
    contact_info = Column(String(500), nullable=True)
    is_processed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # Feedback fields
    is_useful = Column(Boolean, nullable=True)  # True=useful, False=useless, None=no feedback
    feedback_reason = Column(String(200), nullable=True)  # Optional feedback explanation
    feedback_time = Column(DateTime, nullable=True)  # When feedback was given
    feedback_source = Column(String(50), nullable=True, default="dingtalk")  # Where feedback came from

    # AI分析字段（新增）
    is_logistics_company = Column(Boolean, nullable=True, default=False)
    ai_industry = Column(String(50), nullable=True)
    ai_confidence = Column(Integer, nullable=True)
    ai_relevance_score = Column(Integer, nullable=True)
    quality_level = Column(String(1), nullable=True)  # A/B/C
    ai_summary = Column(String(200), nullable=True)
    analyzed_at = Column(DateTime, nullable=True)

    # 原始内容
    raw_content = Column(Text, nullable=True)

    # 审批字段
    approval_status = Column(String(20), nullable=True, default="pending")  # pending/approved/rejected/expired
    approval_requested_at = Column(DateTime, nullable=True)
    approval_reviewer = Column(String(100), nullable=True)
    approval_reviewed_at = Column(DateTime, nullable=True)
    approval_comment = Column(String(500), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "company_name": self.company_name,
            "industry": self.industry,
            "source_type": self.source_type,
            "source_url": self.source_url,
            "source_url_hash": self.source_url_hash,
            "title_hash": self.title_hash,
            "publish_date": self.publish_date.isoformat() if self.publish_date else None,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "description": self.description,
            "contact_info": self.contact_info,
            "is_processed": self.is_processed,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "is_useful": self.is_useful,
            "feedback_reason": self.feedback_reason,
            "feedback_time": self.feedback_time.isoformat() if self.feedback_time else None,
            "feedback_source": self.feedback_source,
            # AI分析字段
            "is_logistics_company": self.is_logistics_company,
            "ai_industry": self.ai_industry,
            "ai_confidence": self.ai_confidence,
            "ai_relevance_score": self.ai_relevance_score,
            "quality_level": self.quality_level,
            "ai_summary": self.ai_summary,
            "analyzed_at": self.analyzed_at.isoformat() if self.analyzed_at else None,
            # 审批字段
            "approval_status": self.approval_status,
            "approval_requested_at": self.approval_requested_at.isoformat() if self.approval_requested_at else None,
            "approval_reviewer": self.approval_reviewer,
            "approval_reviewed_at": self.approval_reviewed_at.isoformat() if self.approval_reviewed_at else None,
            "approval_comment": self.approval_comment,
        }


class MonitorCompany(Base):
    """监控公司表 - 存储需要监控的企业信息"""
    __tablename__ = "monitor_companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, unique=True, index=True)
    website = Column(String(500), nullable=True)
    industry = Column(String(50), nullable=True)
    bid_page_url = Column(String(500), nullable=True)  # 招标页面URL
    trust_level = Column(String(20), default="medium")  # high/medium/low
    discovered_at = Column(DateTime, default=datetime.now)
    discovery_source = Column(String(50), default="manual")  # search/manual/import
    is_active = Column(Boolean, default=True)
    last_checked = Column(DateTime, nullable=True)
    last_tender_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class EnterpriseTable(Base):
    """企业库表 - 存储需要监控的出口企业信息"""
    __tablename__ = "enterprises"

    id = Column(Integer, primary_key=True, index=True)

    # 基本信息
    name = Column(String(200), nullable=False, unique=True, index=True)
    industry = Column(String(50), nullable=True)
    official_website = Column(String(500), nullable=True)
    tender_page_url = Column(String(500), nullable=True)

    # 分类信息
    is_export_enterprise = Column(Boolean, default=True)
    priority = Column(String(1), default="C")  # A/B/C

    # 状态
    status = Column(String(20), default="active")  # active/inactive/error

    # 发现信息
    discovery_source = Column(String(50), nullable=True)  # glm_generated/manual/import
    discovered_at = Column(DateTime, default=datetime.now)

    # 检查信息
    last_checked_at = Column(DateTime, nullable=True)
    last_tender_count = Column(Integer, default=0)
    last_valid_count = Column(Integer, default=0)
    last_error = Column(String(500), nullable=True)

    # 统计信息
    total_tenders_found = Column(Integer, default=0)
    valid_tenders_found = Column(Integer, default=0)
    consecutive_errors = Column(Integer, default=0)

    # 时间戳
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "industry": self.industry,
            "official_website": self.official_website,
            "tender_page_url": self.tender_page_url,
            "is_export_enterprise": self.is_export_enterprise,
            "priority": self.priority,
            "status": self.status,
            "discovery_source": self.discovery_source,
            "discovered_at": self.discovered_at.isoformat() if self.discovered_at else None,
            "last_checked_at": self.last_checked_at.isoformat() if self.last_checked_at else None,
            "last_tender_count": self.last_tender_count,
            "last_valid_count": self.last_valid_count,
            "total_tenders_found": self.total_tenders_found,
            "valid_tenders_found": self.valid_tenders_found,
            "consecutive_errors": self.consecutive_errors,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
