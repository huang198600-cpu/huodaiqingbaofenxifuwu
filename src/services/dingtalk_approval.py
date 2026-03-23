# src/services/dingtalk_approval.py
"""
钉钉审批服务

处理B级招标的人工审批流程。
"""

import os
import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from sqlalchemy import select, update, and_
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.database import TenderTable, async_session_maker

logger = logging.getLogger(__name__)


class ApprovalStatus(str, Enum):
    """审批状态"""
    PENDING = "pending"      # 待审批
    APPROVED = "approved"    # 已通过
    REJECTED = "rejected"    # 已拒绝
    EXPIRED = "expired"      # 已过期


class ApprovalRequest(BaseModel):
    """审批请求"""
    tender_id: int
    title: str
    company_name: str
    source_url: str
    ai_summary: str
    confidence: int
    relevance_score: int
    requested_at: datetime
    status: ApprovalStatus = ApprovalStatus.PENDING

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典"""
        return {
            "tender_id": self.tender_id,
            "title": self.title,
            "company_name": self.company_name,
            "source_url": self.source_url,
            "ai_summary": self.ai_summary,
            "confidence": self.confidence,
            "relevance_score": self.relevance_score,
            "requested_at": self.requested_at.isoformat(),
            "status": self.status.value
        }


class ApprovalResult(BaseModel):
    """审批结果"""
    tender_id: int
    status: ApprovalStatus
    reviewer: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    comment: Optional[str] = None


class ApprovalService:
    """审批服务"""

    # 配置
    EXPIRE_HOURS = 48  # 审批过期时间（小时）

    def __init__(self, session: Optional[AsyncSession] = None):
        self.session = session

    async def _get_session(self) -> AsyncSession:
        """获取数据库会话"""
        if self.session:
            return self.session
        return async_session_maker()

    async def submit_for_approval(self, request: ApprovalRequest) -> Dict[str, Any]:
        """
        提交审批请求

        Args:
            request: 审批请求

        Returns:
            提交结果
        """
        # 发送到钉钉
        send_result = await self._send_to_dingtalk(request)

        # 记录到数据库
        await self._record_approval_request(request)

        logger.info(
            f"审批请求已提交: tender_id={request.tender_id}, "
            f"title={request.title[:30]}"
        )

        return {
            "success": True,
            "tender_id": request.tender_id,
            "message_id": send_result.get("message_id"),
            "requested_at": request.requested_at.isoformat()
        }

    async def _send_to_dingtalk(self, request: ApprovalRequest) -> Dict[str, Any]:
        """发送审批消息到钉钉"""
        # 使用钉钉Webhook发送审批消息
        webhook_url = os.getenv("DINGTALK_APPROVAL_WEBHOOK_URL")

        if not webhook_url:
            logger.warning("未配置审批Webhook，跳过发送")
            return {"success": True, "message_id": None}

        message = self._format_approval_message(request)

        try:
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    webhook_url,
                    json={
                        "msgtype": "markdown",
                        "markdown": {
                            "title": f"招标审批: {request.title[:30]}",
                            "text": message
                        }
                    },
                    timeout=10.0
                )

                if response.status_code == 200:
                    return {"success": True, "message_id": response.json().get("msgid")}
                else:
                    logger.error(f"发送审批消息失败: {response.text}")
                    return {"success": False, "error": response.text}

        except Exception as e:
            logger.error(f"发送审批消息异常: {e}")
            return {"success": False, "error": str(e)}

    def _format_approval_message(self, request: ApprovalRequest) -> str:
        """格式化审批消息"""
        return f"""## 招标审批请求

**标题**: {request.title}

**公司**: {request.company_name}

**来源**: [查看原文]({request.source_url})

**AI摘要**: {request.ai_summary}

**置信度**: {request.confidence}

**相关性**: {request.relevance_score}

---

**说明**: 此招标置信度较低，请人工审核确认是否为有效直客招标。

**操作**: 请在钉钉表格中标记审批结果。
"""

    async def _record_approval_request(self, request: ApprovalRequest):
        """记录审批请求到数据库"""
        async with await self._get_session() as session:
            # 更新招标记录的审批状态
            stmt = update(TenderTable).where(
                TenderTable.id == request.tender_id
            ).values(
                approval_status=request.status.value,
                approval_requested_at=request.requested_at
            )
            await session.execute(stmt)
            await session.commit()

    async def get_pending_approvals(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        获取待审批列表

        Args:
            limit: 最大返回数量

        Returns:
            待审批列表
        """
        return await self._fetch_pending(limit)

    async def _fetch_pending(self, limit: int) -> List[Dict[str, Any]]:
        """从数据库获取待审批记录"""
        async with await self._get_session() as session:
            stmt = select(TenderTable).where(
                and_(
                    TenderTable.quality_level == "B",
                    TenderTable.approval_status == "pending"
                )
            ).order_by(TenderTable.created_at.desc()).limit(limit)

            result = await session.execute(stmt)
            tenders = result.scalars().all()

            return [t.to_dict() for t in tenders]

    async def process_approval(
        self,
        tender_id: int,
        approved: bool,
        reviewer: str,
        comment: Optional[str] = None
    ) -> ApprovalResult:
        """
        处理审批结果

        Args:
            tender_id: 招标ID
            approved: 是否通过
            reviewer: 审批人
            comment: 审批备注

        Returns:
            ApprovalResult
        """
        status = ApprovalStatus.APPROVED if approved else ApprovalStatus.REJECTED
        reviewed_at = datetime.now()

        # 更新数据库
        await self._update_status(tender_id, status, reviewer, reviewed_at, comment)

        logger.info(
            f"审批已处理: tender_id={tender_id}, "
            f"status={status.value}, reviewer={reviewer}"
        )

        return ApprovalResult(
            tender_id=tender_id,
            status=status,
            reviewer=reviewer,
            reviewed_at=reviewed_at,
            comment=comment
        )

    async def _update_status(
        self,
        tender_id: int,
        status: ApprovalStatus,
        reviewer: str,
        reviewed_at: datetime,
        comment: Optional[str]
    ) -> bool:
        """更新审批状态"""
        async with await self._get_session() as session:
            # 如果审批通过，升级为A级
            new_quality_level = "A" if status == ApprovalStatus.APPROVED else "B"

            stmt = update(TenderTable).where(
                TenderTable.id == tender_id
            ).values(
                approval_status=status.value,
                approval_reviewer=reviewer,
                approval_reviewed_at=reviewed_at,
                approval_comment=comment,
                quality_level=new_quality_level
            )
            await session.execute(stmt)
            await session.commit()

            return True

    async def auto_expire_old_requests(self, hours: int = None) -> int:
        """
        自动过期旧审批请求

        Args:
            hours: 过期时长（小时）

        Returns:
            过期的记录数
        """
        hours = hours or self.EXPIRE_HOURS
        return await self._expire_old_requests(hours)

    async def _expire_old_requests(self, hours: int) -> int:
        """执行过期操作"""
        expire_time = datetime.now() - timedelta(hours=hours)

        async with await self._get_session() as session:
            stmt = update(TenderTable).where(
                and_(
                    TenderTable.approval_status == "pending",
                    TenderTable.approval_requested_at < expire_time
                )
            ).values(approval_status="expired")

            result = await session.execute(stmt)
            await session.commit()

            expired_count = result.rowcount
            if expired_count > 0:
                logger.info(f"已过期 {expired_count} 条审批请求")

            return expired_count

    async def get_approval_statistics(self) -> Dict[str, Any]:
        """
        获取审批统计

        Returns:
            统计数据
        """
        return await self._fetch_statistics()

    async def _fetch_statistics(self) -> Dict[str, Any]:
        """获取审批统计数据"""
        async with await self._get_session() as session:
            from sqlalchemy import func

            # 总数
            total_stmt = select(func.count()).select_from(TenderTable).where(
                TenderTable.quality_level == "B"
            )
            total_result = await session.execute(total_stmt)
            total = total_result.scalar() or 0

            # 待审批
            pending_stmt = select(func.count()).select_from(TenderTable).where(
                and_(
                    TenderTable.quality_level == "B",
                    TenderTable.approval_status == "pending"
                )
            )
            pending_result = await session.execute(pending_stmt)
            pending = pending_result.scalar() or 0

            # 已通过
            approved_stmt = select(func.count()).select_from(TenderTable).where(
                and_(
                    TenderTable.quality_level == "B",
                    TenderTable.approval_status == "approved"
                )
            )
            approved_result = await session.execute(approved_stmt)
            approved = approved_result.scalar() or 0

            # 已拒绝
            rejected_stmt = select(func.count()).select_from(TenderTable).where(
                and_(
                    TenderTable.quality_level == "B",
                    TenderTable.approval_status == "rejected"
                )
            )
            rejected_result = await session.execute(rejected_stmt)
            rejected = rejected_result.scalar() or 0

            return {
                "total": total,
                "pending": pending,
                "approved": approved,
                "rejected": rejected,
                "expired": total - pending - approved - rejected
            }
