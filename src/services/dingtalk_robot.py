"""
钉钉机器人推送服务

通过钉钉群机器人webhook推送招标信息到群聊

使用方法：
1. 在钉钉群中添加自定义机器人
2. 获取webhook地址
3. 配置DINGTALK_ROBOT_WEBHOOK环境变量
"""
import os
import json
import logging
from typing import List, Dict, Optional
from dataclasses import dataclass
from datetime import datetime

import httpx

from src.models.tender import TenderInfo

logger = logging.getLogger(__name__)


@dataclass
class RobotMessage:
    """机器人消息"""
    title: str
    text: str
    url: Optional[str] = None


class DingTalkRobot:
    """
    钉钉群机器人推送服务

    支持多种消息类型：
    - text: 纯文本
    - markdown: Markdown格式
    - link: 链接消息
    - actionCard: 卡片消息
    """

    def __init__(self, webhook_url: Optional[str] = None):
        """
        初始化钉钉机器人

        Args:
            webhook_url: 机器人webhook地址（不传则从环境变量读取）
        """
        self.webhook_url = webhook_url or os.getenv("DINGTALK_ROBOT_WEBHOOK")
        if not self.webhook_url:
            logger.warning("未配置钉钉机器人webhook地址")

        self.client = httpx.AsyncClient(timeout=30.0)

    async def close(self):
        """关闭客户端"""
        await self.client.aclose()

    async def send_text(self, content: str, at_mobiles: Optional[List[str]] = None) -> Dict:
        """
        发送文本消息

        Args:
            content: 消息内容
            at_mobiles: @的手机号列表

        Returns:
            Dict: 发送结果
        """
        if not self.webhook_url:
            return {"success": False, "message": "未配置webhook地址"}

        data = {
            "msgtype": "text",
            "text": {
                "content": content
            }
        }

        if at_mobiles:
            data["at"] = {
                "atMobiles": at_mobiles,
                "isAtAll": False
            }

        return await self._send(data)

    async def send_markdown(self, title: str, text: str) -> Dict:
        """
        发送Markdown消息

        Args:
            title: 消息标题
            text: Markdown格式内容

        Returns:
            Dict: 发送结果
        """
        if not self.webhook_url:
            return {"success": False, "message": "未配置webhook地址"}

        data = {
            "msgtype": "markdown",
            "markdown": {
                "title": title,
                "text": text
            }
        }

        return await self._send(data)

    async def send_link(self, title: str, text: str, url: str, pic_url: Optional[str] = None) -> Dict:
        """
        发送链接消息

        Args:
            title: 消息标题
            text: 消息内容
            url: 跳转链接
            pic_url: 图片链接

        Returns:
            Dict: 发送结果
        """
        if not self.webhook_url:
            return {"success": False, "message": "未配置webhook地址"}

        data = {
            "msgtype": "link",
            "link": {
                "title": title,
                "text": text,
                "messageUrl": url
            }
        }

        if pic_url:
            data["link"]["picUrl"] = pic_url

        return await self._send(data)

    async def send_action_card(self, title: str, text: str, btn_orientation: str = "0",
                               btn_title: Optional[str] = None, btn_url: Optional[str] = None) -> Dict:
        """
        发送卡片消息

        Args:
            title: 标题
            text: 内容
            btn_orientation: 按钮排列方向，0-竖直，1-横向
            btn_title: 按钮标题
            btn_url: 按钮跳转链接

        Returns:
            Dict: 发送结果
        """
        if not self.webhook_url:
            return {"success": False, "message": "未配置webhook地址"}

        data = {
            "msgtype": "actionCard",
            "actionCard": {
                "title": title,
                "text": text,
                "btnOrientation": btn_orientation
            }
        }

        if btn_title and btn_url:
            data["actionCard"]["btns"] = [
                {"title": btn_title, "actionURL": btn_url}
            ]

        return await self._send(data)

    async def send_tenders(self, tenders: List[TenderInfo]) -> Dict:
        """
        发送招标信息列表

        Args:
            tenders: 招标信息列表

        Returns:
            Dict: 发送结果
        """
        if not tenders:
            return {"success": False, "message": "没有招标信息"}

        if not self.webhook_url:
            return {"success": False, "message": "未配置webhook地址"}

        # 构建Markdown消息
        title = f"🚢 物流招标信息 ({len(tenders)}条)"

        lines = [
            f"# {title}",
            f"**时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
            "## 招标列表",
            ""
        ]

        for i, tender in enumerate(tenders[:10], 1):  # 最多显示10条
            # 判断是否物流相关
            from src.processors.logistics_filter import LogisticsKeywordFilter
            matches, keywords = LogisticsKeywordFilter.matches_logistics(tender)
            kw_display = keywords if matches else ""

            lines.append(f"### {i}. {tender.title[:50]}")
            lines.append(f"- **公司**: {tender.company_name}")
            lines.append(f"- **行业**: {tender.industry.value}")
            if kw_display:
                lines.append(f"- **关键词**: {kw_display}")
            lines.append(f"- **链接**: [查看详情]({tender.source_url})")
            lines.append("")

        if len(tenders) > 10:
            lines.append(f"\n... 还有 {len(tenders) - 10} 条")

        lines.append("---")
        lines.append(f"💡 共 {len(tenders)} 条物流相关招标信息")

        return await self.send_markdown(title, "\n".join(lines))

    async def send_new_tenders(self, tenders: List[TenderInfo], enterprise_name: Optional[str] = None) -> Dict:
        """
        发送新发现的招标信息

        Args:
            tenders: 新发现的招标信息
            enterprise_name: 企业名称（可选）

        Returns:
            Dict: 发送结果
        """
        if not tenders:
            return {"success": False, "message": "没有新招标"}

        if not self.webhook_url:
            return {"success": False, "message": "未配置webhook地址"}

        # 获取关键词
        from src.processors.logistics_filter import LogisticsKeywordFilter

        # 统计关键词
        keyword_stats = {}
        for tender in tenders:
            matches, keywords = LogisticsKeywordFilter.matches_logistics(tender)
            if matches:
                for kw in keywords.split(', '):
                    keyword_stats[kw] = keyword_stats.get(kw, 0) + 1

        top_keywords = sorted(keyword_stats.items(), key=lambda x: x[1], reverse=True)[:5]

        # 构建消息
        title = f"🆕 新发现 {len(tenders)} 条物流招标"
        if enterprise_name:
            title = f"🆕 {enterprise_name} 新发现 {len(tenders)} 条物流招标"

        lines = [
            f"## {title}",
            "",
            f"**发现时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
        ]

        if top_keywords:
            lines.append("**热门关键词**: " + ", ".join([f"{kw}({count}次)" for kw, count in top_keywords]))
            lines.append("")

        lines.append("### 招标详情")
        lines.append("")

        for i, tender in enumerate(tenders[:5], 1):
            matches, keywords = LogisticsKeywordFilter.matches_logistics(tender)

            lines.append(f"**{i}. {tender.title[:40]}...**")
            lines.append(f"- 公司: {tender.company_name}")
            if matches:
                lines.append(f"- 匹配: {keywords}")
            lines.append(f"- [查看详情]({tender.source_url})")
            lines.append("")

        if len(tenders) > 5:
            lines.append(f"... 还有 {len(tenders) - 5} 条")

        lines.append("---")
        lines.append("🎉 建议尽快联系，争取商机！")

        return await self.send_markdown(title, "\n".join(lines))

    async def _send(self, data: dict) -> Dict:
        """
        发送消息到钉钉

        Args:
            data: 消息数据

        Returns:
            Dict: 发送结果
        """
        try:
            response = await self.client.post(
                self.webhook_url,
                json=data,
                headers={"Content-Type": "application/json"}
            )

            result = response.json()

            if result.get("errcode") == 0:
                return {
                    "success": True,
                    "message": "发送成功"
                }
            else:
                return {
                    "success": False,
                    "message": result.get("errmsg", "未知错误")
                }

        except Exception as e:
            logger.error(f"发送钉钉消息失败: {e}")
            return {
                "success": False,
                "message": str(e)
            }

    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()


# 便捷函数
async def send_to_robot(content: str, webhook_url: Optional[str] = None) -> Dict:
    """
    发送文本消息到钉钉机器人

    Args:
        content: 消息内容
        webhook_url: webhook地址（可选）

    Returns:
        Dict: 发送结果
    """
    robot = DingTalkRobot(webhook_url)
    result = await robot.send_text(content)
    await robot.close()
    return result
