# tests/test_dingtalk_approval.py
"""
钉钉审批服务测试
"""

import pytest
from datetime import datetime
from unittest.mock import MagicMock, patch, AsyncMock
from src.services.dingtalk_approval import (
    ApprovalService,
    ApprovalRequest,
    ApprovalStatus,
    ApprovalResult
)


class TestApprovalRequest:
    """测试审批请求模型"""

    def test_approval_request_creation(self):
        """测试审批请求创建"""
        request = ApprovalRequest(
            tender_id=123,
            title="比亚迪国际物流招标",
            company_name="比亚迪股份有限公司",
            source_url="https://www.byd.com/tender/001",
            ai_summary="比亚迪寻找海运物流服务商",
            confidence=75,
            relevance_score=80,
            requested_at=datetime.now()
        )

        assert request.tender_id == 123
        assert request.title == "比亚迪国际物流招标"
        assert request.status == ApprovalStatus.PENDING

    def test_approval_request_to_dict(self):
        """测试审批请求序列化"""
        request = ApprovalRequest(
            tender_id=456,
            title="测试招标",
            company_name="测试公司",
            source_url="https://example.com",
            ai_summary="测试摘要",
            confidence=85,
            relevance_score=90,
            requested_at=datetime(2026, 3, 23, 10, 0, 0)
        )

        result = request.to_dict()

        assert result["tender_id"] == 456
        assert result["title"] == "测试招标"
        assert result["status"] == "pending"


class TestApprovalStatus:
    """测试审批状态"""

    def test_status_values(self):
        """测试状态值"""
        assert ApprovalStatus.PENDING.value == "pending"
        assert ApprovalStatus.APPROVED.value == "approved"
        assert ApprovalStatus.REJECTED.value == "rejected"
        assert ApprovalStatus.EXPIRED.value == "expired"


class TestApprovalResult:
    """测试审批结果"""

    def test_approval_result_approved(self):
        """测试审批通过结果"""
        result = ApprovalResult(
            tender_id=123,
            status=ApprovalStatus.APPROVED,
            reviewer="张三",
            reviewed_at=datetime.now(),
            comment="确认是优质直客"
        )

        assert result.status == ApprovalStatus.APPROVED
        assert result.reviewer == "张三"

    def test_approval_result_rejected(self):
        """测试审批拒绝结果"""
        result = ApprovalResult(
            tender_id=456,
            status=ApprovalStatus.REJECTED,
            reviewer="李四",
            reviewed_at=datetime.now(),
            comment="实际是货代公司"
        )

        assert result.status == ApprovalStatus.REJECTED
        assert "货代" in result.comment


class TestApprovalService:
    """测试审批服务"""

    @pytest.fixture
    def service(self):
        """创建服务实例"""
        return ApprovalService()

    def test_service_creation(self, service):
        """测试服务创建"""
        assert service is not None

    @pytest.mark.asyncio
    async def test_submit_for_approval(self, service):
        """测试提交审批"""
        request = ApprovalRequest(
            tender_id=789,
            title="测试招标",
            company_name="测试公司",
            source_url="https://example.com",
            ai_summary="测试摘要",
            confidence=75,
            relevance_score=80,
            requested_at=datetime.now()
        )

        with patch.object(service, '_send_to_dingtalk', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = {"success": True, "message_id": "msg_123"}

            with patch.object(service, '_record_approval_request', new_callable=AsyncMock) as mock_record:
                mock_record.return_value = None

                result = await service.submit_for_approval(request)

                assert result is not None
                mock_send.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_pending_approvals(self, service):
        """测试获取待审批列表"""
        with patch.object(service, '_fetch_pending', new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = [
                {"tender_id": 1, "title": "招标1"},
                {"tender_id": 2, "title": "招标2"}
            ]

            pending = await service.get_pending_approvals()

            assert len(pending) == 2

    @pytest.mark.asyncio
    async def test_process_approval_approved(self, service):
        """测试处理审批通过"""
        with patch.object(service, '_update_status', new_callable=AsyncMock) as mock_update:
            mock_update.return_value = True

            result = await service.process_approval(
                tender_id=123,
                approved=True,
                reviewer="张三",
                comment="确认有效"
            )

            assert result.status == ApprovalStatus.APPROVED

    @pytest.mark.asyncio
    async def test_process_approval_rejected(self, service):
        """测试处理审批拒绝"""
        with patch.object(service, '_update_status', new_callable=AsyncMock) as mock_update:
            mock_update.return_value = True

            result = await service.process_approval(
                tender_id=456,
                approved=False,
                reviewer="李四",
                comment="无效招标"
            )

            assert result.status == ApprovalStatus.REJECTED

    def test_format_approval_message(self, service):
        """测试格式化审批消息"""
        request = ApprovalRequest(
            tender_id=123,
            title="比亚迪国际物流招标",
            company_name="比亚迪股份有限公司",
            source_url="https://www.byd.com/tender/001",
            ai_summary="比亚迪寻找海运物流服务商",
            confidence=75,
            relevance_score=80,
            requested_at=datetime(2026, 3, 23, 10, 0, 0)
        )

        message = service._format_approval_message(request)

        assert "比亚迪" in message
        assert "75" in message  # confidence
        assert "80" in message  # relevance score

    @pytest.mark.asyncio
    async def test_auto_expire_old_requests(self, service):
        """测试自动过期旧请求"""
        with patch.object(service, '_expire_old_requests', new_callable=AsyncMock) as mock_expire:
            mock_expire.return_value = 5

            expired_count = await service.auto_expire_old_requests(hours=24)

            assert expired_count == 5

    @pytest.mark.asyncio
    async def test_get_approval_statistics(self, service):
        """测试获取审批统计"""
        with patch.object(service, '_fetch_statistics', new_callable=AsyncMock) as mock_stats:
            mock_stats.return_value = {
                "total": 100,
                "pending": 20,
                "approved": 60,
                "rejected": 20
            }

            stats = await service.get_approval_statistics()

            assert stats["total"] == 100
            assert stats["approved"] == 60
