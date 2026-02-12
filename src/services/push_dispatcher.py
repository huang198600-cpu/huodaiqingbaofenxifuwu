"""
推送分发器 - 统一管理多渠道推送

支持推送到:
- 钉钉群机器人 (Webhook)
- 钉钉 AI 表格 (Spreadsheet)
"""
from typing import List, Dict, Optional, Any
from src.models.tender import TenderInfo
from src.config import settings


class PushDispatcher:
    """推送分发器 - 管理钉钉群和AI表格双渠道"""

    def __init__(
        self,
        enable_webhook: bool = True,
        enable_spreadsheet: bool = True,
        webhook_url: Optional[str] = None
    ):
        """初始化推送分发器

        Args:
            enable_webhook: 是否启用群机器人推送
            enable_spreadsheet: 是否启用AI表格推送
            webhook_url: 自定义webhook URL（可选）
        """
        self.enable_webhook = enable_webhook
        self.enable_spreadsheet = enable_spreadsheet
        self.webhook_url = webhook_url or settings.dingtalk_webhook_url

        # 延迟初始化推送器（避免循环导入和减少资源占用）
        self._webhook_publisher = None
        self._spreadsheet_publisher = None

    async def dispatch(self, tenders: List[TenderInfo]) -> Dict[str, Optional[bool]]:
        """分发招标信息到各渠道

        Args:
            tenders: 招标信息列表

        Returns:
            dict: {
                "webhook": bool or None,  # None表示未启用
                "spreadsheet": bool or None,
                "total": int  # 总共推送的招标数量
            }
        """
        if not tenders:
            return {
                "webhook": None,
                "spreadsheet": None,
                "total": 0
            }

        result = {
            "webhook": None,
            "spreadsheet": None,
            "total": len(tenders)
        }

        # 推送到钉钉群
        if self.enable_webhook:
            try:
                result["webhook"] = await self._push_to_webhook(tenders)
            except Exception as e:
                print(f"❌ Webhook推送失败: {e}")
                result["webhook"] = False

        # 推送到AI表格
        if self.enable_spreadsheet:
            try:
                result["spreadsheet"] = await self._push_to_spreadsheet(tenders)
            except Exception as e:
                print(f"❌ AI表格推送失败: {e}")
                result["spreadsheet"] = False

        return result

    async def _push_to_webhook(self, tenders: List[TenderInfo]) -> bool:
        """推送到钉钉群机器人

        Args:
            tenders: 招标信息列表

        Returns:
            bool: 是否推送成功
        """
        if not tenders:
            return False

        # 延迟导入避免循环依赖
        from src.services.dingtalk_webhook import DingTalkWebhookPublisher

        # 初始化推送器
        if self._webhook_publisher is None:
            self._webhook_publisher = DingTalkWebhookPublisher(
                webhook_url=self.webhook_url
            )

        # 转换为字典格式
        tenders_dict = [self._tender_to_dict(t) for t in tenders]

        # 使用同步方法推送（webhook服务当前实现是同步的）
        return self._webhook_publisher.send_tenders_sync(tenders_dict)

    async def _push_to_spreadsheet(self, tenders: List[TenderInfo]) -> bool:
        """推送到钉钉AI表格

        Args:
            tenders: 招标信息列表

        Returns:
            bool: 是否推送成功
        """
        if not tenders:
            return False

        # 延迟导入避免循环依赖
        from src.services.publisher import DingTalkPublisher

        # 初始化推送器
        if self._spreadsheet_publisher is None:
            self._spreadsheet_publisher = DingTalkPublisher()

        # 使用同步方法推送（publisher服务当前实现是同步的）
        result = self._spreadsheet_publisher.publish_tenders_sync(tenders)

        return result.get("success", False)

    def _tender_to_dict(self, tender: TenderInfo) -> Dict[str, Any]:
        """将TenderInfo对象转换为字典

        Args:
            tender: 招标信息对象

        Returns:
            dict: 招标信息字典
        """
        result = {
            "title": tender.title,
            "company_name": tender.company_name,
            "industry": tender.industry.value if tender.industry else "other",
            "source_type": tender.source_type.value if tender.source_type else "unknown",
            "source_url": tender.source_url,
            "publish_date": self._format_date(tender.publish_date),
        }

        # 添加可选字段
        if tender.deadline:
            result["deadline"] = self._format_date(tender.deadline)

        if tender.description:
            result["description"] = tender.description

        if tender.contact_info:
            result["contact_info"] = tender.contact_info

        return result

    def _format_date(self, date_value) -> str:
        """格式化日期

        Args:
            date_value: 日期值（datetime或str）

        Returns:
            str: 格式化后的日期字符串
        """
        from datetime import datetime

        if isinstance(date_value, datetime):
            return date_value.strftime("%Y-%m-%d")
        elif isinstance(date_value, str):
            return date_value
        else:
            return str(date_value) if date_value else ""

    def _format_webhook_message(self, tender: TenderInfo) -> str:
        """格式化群消息内容

        Args:
            tender: 招标信息对象

        Returns:
            str: 格式化的消息文本
        """
        parts = []

        # 标题
        parts.append(f"【招标】{tender.title}")

        # 公司
        parts.append(f"公司：{tender.company_name}")

        # 行业
        parts.append(f"行业：{tender.industry.value if tender.industry else '未知'}")

        # 发布日期
        if tender.publish_date:
            parts.append(f"发布日期：{self._format_date(tender.publish_date)}")

        # 截止日期
        if tender.deadline:
            parts.append(f"截止日期：{self._format_date(tender.deadline)}")

        # 描述（截取前100字符）
        if tender.description:
            desc = tender.description[:100]
            if len(tender.description) > 100:
                desc += "..."
            parts.append(f"描述：{desc}")

        # 联系方式
        if tender.contact_info:
            parts.append(f"联系方式：{tender.contact_info}")

        # 来源URL
        parts.append(f"来源：{tender.source_url}")

        return "\n".join(parts)

    async def close(self):
        """关闭推送器，释放资源"""
        if self._webhook_publisher:
            try:
                await self._webhook_publisher.close()
            except Exception:
                pass

        # DingTalkPublisher 没有需要关闭的资源


# 单例实例
push_dispatcher = PushDispatcher()
