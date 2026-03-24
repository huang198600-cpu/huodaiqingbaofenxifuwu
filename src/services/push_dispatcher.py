"""
推送分发器 - 统一管理多渠道推送

支持推送到:
- 钉钉群机器人 (Webhook)
- 钉钉 AI 表格 (Spreadsheet)

Layer 3 去重：推送前检查钉钉表格是否已存在
"""
import logging
from typing import List, Dict, Optional, Any
from src.models.tender import TenderInfo
from src.config import settings

logger = logging.getLogger(__name__)


class PushDispatcher:
    """推送分发器 - 管理钉钉群和AI表格双渠道"""

    def __init__(
        self,
        enable_webhook: bool = True,
        enable_spreadsheet: bool = True,
        webhook_url: Optional[str] = None,
        enable_layer3_dedup: bool = True
    ):
        """初始化推送分发器

        Args:
            enable_webhook: 是否启用群机器人推送
            enable_spreadsheet: 是否启用AI表格推送
            webhook_url: 自定义webhook URL（可选）
            enable_layer3_dedup: 是否启用 Layer 3 去重（推送前检查钉钉表格）
        """
        self.enable_webhook = enable_webhook
        self.enable_spreadsheet = enable_spreadsheet
        self.webhook_url = webhook_url or settings.dingtalk_webhook_url
        self.enable_layer3_dedup = enable_layer3_dedup

        # 延迟初始化推送器（避免循环导入和减少资源占用）
        self._webhook_publisher = None
        self._spreadsheet_publisher = None
        self._dingtalk_checker = None

    async def dispatch(self, tenders: List[TenderInfo]) -> Dict[str, Any]:
        """分发招标信息到各渠道

        Args:
            tenders: 招标信息列表

        Returns:
            dict: {
                "webhook": bool or None,  # None表示未启用
                "spreadsheet": bool or None,
                "total": int,  # 输入总数
                "pushed": int,  # 实际推送数量
                "duplicates_filtered": int  # Layer 3 过滤的重复数量
            }
        """
        if not tenders:
            return {
                "webhook": None,
                "spreadsheet": None,
                "total": 0,
                "pushed": 0,
                "duplicates_filtered": 0
            }

        total_input = len(tenders)
        duplicates_filtered = 0

        # Layer 3 去重：推送前检查钉钉表格
        if self.enable_layer3_dedup and self.enable_spreadsheet:
            tenders = await self._layer3_deduplicate(tenders)
            duplicates_filtered = total_input - len(tenders)

        result = {
            "webhook": None,
            "spreadsheet": None,
            "total": total_input,
            "pushed": len(tenders),
            "duplicates_filtered": duplicates_filtered
        }

        # 如果全部被过滤，直接返回
        if not tenders:
            logger.info(f"Layer 3 去重：全部 {total_input} 条记录已存在于钉钉表格")
            return result

        # 推送到钉钉群
        if self.enable_webhook:
            try:
                result["webhook"] = await self._push_to_webhook(tenders)
            except Exception as e:
                logger.error(f"Webhook推送失败: {e}")
                result["webhook"] = False

        # 推送到AI表格
        if self.enable_spreadsheet:
            try:
                result["spreadsheet"] = await self._push_to_spreadsheet(tenders)
            except Exception as e:
                logger.error(f"AI表格推送失败: {e}")
                result["spreadsheet"] = False

        return result

    async def _layer3_deduplicate(
        self,
        tenders: List[TenderInfo]
    ) -> List[TenderInfo]:
        """
        Layer 3 去重：检查钉钉表格是否已存在

        Args:
            tenders: 待推送的招标信息列表

        Returns:
            List[TenderInfo]: 过滤后的列表
        """
        if not tenders:
            return tenders

        # 延迟初始化钉钉记录检查器
        if self._dingtalk_checker is None:
            try:
                from src.services.dingtalk_record_checker import DingTalkRecordChecker
                self._dingtalk_checker = DingTalkRecordChecker()
            except ImportError:
                logger.warning("无法导入 DingTalkRecordChecker，跳过 Layer 3 去重")
                return tenders

        # 转换为字典格式
        tenders_dict = [self._tender_to_dict(t) for t in tenders]

        # 过滤已存在的记录
        try:
            new_records = await self._dingtalk_checker.filter_new_records(
                tenders_dict,
                url_key="source_url"
            )

            # 如果有过滤，记录日志
            filtered_count = len(tenders) - len(new_records)
            if filtered_count > 0:
                logger.info(f"Layer 3 去重：过滤了 {filtered_count} 条已存在的记录")

            # 将字典转回 TenderInfo（简化处理：返回原始 tenders 中未被过滤的）
            # 由于 filter_new_records 返回的是字典，我们需要匹配
            new_urls = {r["source_url"] for r in new_records}
            return [t for t in tenders if t.source_url in new_urls]

        except Exception as e:
            logger.error(f"Layer 3 去重失败: {e}")
            # 出错时返回原始列表，不阻断推送
            return tenders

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

    def _tender_to_dict(self, tender: Any) -> Dict[str, Any]:
        """将TenderInfo对象或字典转换为字典

        Args:
            tender: 招标信息对象或字典

        Returns:
            dict: 招标信息字典
        """
        # 如果已经是字典，直接返回
        if isinstance(tender, dict):
            # 确保必要字段存在
            result = {
                "title": tender.get("title", ""),
                "company_name": tender.get("company_name", ""),
                "industry": tender.get("industry", "other"),
                "source_type": tender.get("source_type", "unknown"),
                "source_url": tender.get("source_url", ""),
                "publish_date": self._format_date(tender.get("publish_date")),
            }

            if tender.get("deadline"):
                result["deadline"] = self._format_date(tender.get("deadline"))

            if tender.get("description"):
                result["description"] = tender.get("description")

            if tender.get("contact_info"):
                result["contact_info"] = tender.get("contact_info")

            return result

        # TenderInfo 对象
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

    def _format_webhook_message(self, tender: Any) -> str:
        """格式化群消息内容

        Args:
            tender: 招标信息对象或字典

        Returns:
            str: 格式化的消息文本
        """
        # 如果是字典，直接使用 get 方法
        if isinstance(tender, dict):
            parts = []
            parts.append(f"【招标】{tender.get('title', '')}")
            parts.append(f"公司：{tender.get('company_name', '')}")
            parts.append(f"行业：{tender.get('industry', '未知')}")

            if tender.get('publish_date'):
                parts.append(f"发布日期：{self._format_date(tender.get('publish_date'))}")

            if tender.get('deadline'):
                parts.append(f"截止日期：{self._format_date(tender.get('deadline'))}")

            desc = tender.get('description', '')
            if desc:
                desc_short = desc[:100]
                if len(desc) > 100:
                    desc_short += "..."
                parts.append(f"描述：{desc_short}")

            if tender.get('contact_info'):
                parts.append(f"联系方式：{tender.get('contact_info')}")

            parts.append(f"来源：{tender.get('source_url', '')}")

            return "\n".join(parts)

        # TenderInfo 对象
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

    def invalidate_cache(self):
        """使钉钉记录缓存失效"""
        if self._dingtalk_checker:
            self._dingtalk_checker.invalidate_cache()


# 单例实例
push_dispatcher = PushDispatcher()
