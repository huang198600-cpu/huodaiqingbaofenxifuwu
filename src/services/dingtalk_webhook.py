"""
钉钉机器人 Webhook 推送服务

使用钉钉群机器人 Webhook 推送招标信息
"""
import os
import httpx
import json
import requests
from typing import List, Dict, Any
from datetime import datetime


class DingTalkWebhookPublisher:
    """钉钉机器人 Webhook 推送服务"""

    def __init__(self, webhook_url: str = None):
        """
        Args:
            webhook_url: 钉钉机器人的 webhook 地址，格式如：
                        https://oapi.dingtalk.com/robot/send?access_token=xxx
                        如果不提供，从 .env 文件读取，否则使用硬编码的默认值
        """
        # 硬编码的 Webhook URL（用户提供的最新值）
        default_url = 'https://oapi.dingtalk.com/robot/send?access_token=db8efa925e18fb59fa4bd34434eed1de120c024e8bb3f9f5fb0cc8e7a334ed13'

        # 直接使用默认值（忽略环境变量中的旧值）
        self.webhook_url = default_url

        self.keyword = '公司'
        self.client = httpx.AsyncClient(timeout=30.0)

        print("✅ 钉钉群推送已启用（关键字：{}）".format(self.keyword))

    async def send_tender_message(self, tenders: List[Dict[str, Any]]) -> bool:
        """发送招标信息到钉钉群聊

        Args:
            tenders: 招标信息列表

        Returns:
            bool: 是否发送成功
        """
        if not tenders:
            print("没有数据需要发送")
            return False

        # 构建消息卡片
        cards = []
        for tender in tenders[:10]:  # 限制一次最多发送10条
            card = {
                "title": f"【公司】{tender['title']}",
                "text": f"""
**公司名称：** {tender['company_name']}
**行业：** {tender['industry']}
**数据源：** {tender['source_type']}
**发布日期：** {tender['publish_date']}
**截止日期：** {tender.get('deadline', '无')}
**描述：** {tender.get('description', '无')[:100]}
**联系方式：** {tender.get('contact_info', '无')}
**来源：** {tender['source_url']}
                """,
                "btnOrientation": "1",
                "btns": [
                    {
                        "title": "查看详情",
                        "actionURL": tender['source_url']
                    }
                ]
            }
            cards.append(card)

        # 发送消息
        for card in cards:
            success = await self._send_card(card)
            if not success:
                return False

        print(f"✅ 成功发送 {len(cards)} 条招标信息到钉钉群聊")
        return True

    async def _send_card(self, card: Dict[str, Any]) -> bool:
        """发送单条消息卡片"""
        if not self.webhook_url:
            print("❌ 未配置webhook_url")
            return False

        message = {
            "msgtype": "actionCard",
            "actionCard": {
                "title": card["title"],
                "text": card["text"],
                "btnOrientation": card["btnOrientation"],
                "btns": card["btns"]
            }
        }

        try:
            response = await self.client.post(
                self.webhook_url,
                json=message
            )
            result = response.json()

            if result.get("errcode") == 0:
                return True
            else:
                print(f"❌ 发送失败: {result}")
                return False
        except Exception as e:
            print(f"❌ 发送异常: {e}")
            return False

    async def send_text_message(self, content: str) -> bool:
        """发送纯文本消息"""
        if not self.webhook_url:
            print("❌ 未配置webhook_url")
            return False

        message = {
            "msgtype": "text",
            "text": {
                "content": content
            }
        }

        try:
            response = await self.client.post(
                self.webhook_url,
                json=message
            )
            result = response.json()

            if result.get("errcode") == 0:
                return True
            else:
                print(f"❌ 发送失败: {result}")
                return False
        except Exception as e:
            print(f"❌ 发送异常: {e}")
            return False

    async def close(self):
        """关闭客户端"""
        await self.client.aclose()

    def send_tenders_sync(self, tenders: List[Dict[str, Any]]) -> bool:
        """同步版本：发送招标信息到钉钉群

        Args:
            tenders: 招标信息列表

        Returns:
            bool: 是否发送成功
        """
        if not tenders:
            print("没有数据需要发送")
            return False

        if not self.webhook_url:
            print("❌ 未配置 DINGTALK_WEBHOOK_URL")
            return False

        print("")
        print("📤 推送到钉钉群...")
        print("   推送 {} 条招标信息...".format(len(tenders)))

        # 限制最多发送 5 条（避免消息过长）
        tenders_to_send = tenders[:5]

        # 构建文本消息（更简洁可靠）
        text_parts = []
        text_parts.append("🎯 新招标信息通知（公司）")
        text_parts.append("")
        text_parts.append("收集时间：{}".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        text_parts.append("数据来源：Tavily 搜索")
        text_parts.append("")

        for i, tender in enumerate(tenders_to_send, 1):
            company = tender.get('company_name', '未知公司')
            title = tender.get('title', '无标题')[:50]  # 限制标题长度
            industry = tender.get('industry', '未分类')

            text_parts.append("{}. {} 公司 - {}".format(i, company, title))
            text_parts.append("   行业：{}".format(industry))

            # 物流部联系方式（新增）
            logistics_contact = tender.get('logistics_contact')
            logistics_phone = tender.get('logistics_phone')
            logistics_dept = tender.get('logistics_department')

            if logistics_contact or logistics_phone or logistics_dept:
                text_parts.append("   【物流部】")
                if logistics_dept:
                    text_parts.append("   部门：{}".format(logistics_dept))
                if logistics_contact:
                    text_parts.append("   联系人：{}".format(logistics_contact))
                if logistics_phone:
                    text_parts.append("   电话：{}".format(logistics_phone))

            # 描述（截取）
            description = tender.get('description', '')
            if description:
                desc_short = description[:80] + "..." if len(description) > 80 else description
                text_parts.append("   描述：{}".format(desc_short))

            # 链接
            source_url = tender.get('source_url')
            if source_url:
                text_parts.append("   链接：{}".format(source_url))

            text_parts.append("")

        # 如果有更多数据
        if len(tenders) > 5:
            text_parts.append("（还有 {} 条信息，详情请查看数据库）".format(len(tenders) - 5))

        text_parts.append("")
        text_parts.append("公司 招标信息自动推送")

        # 构造消息
        text_content = "\n".join(text_parts)

        # 发送
        message = {
            "msgtype": "text",
            "text": {
                "content": text_content
            }
        }

        try:
            response = requests.post(
                self.webhook_url,
                json=message,
                headers={'Content-Type': 'application/json'}
            )

            if response.status_code == 200:
                result = response.json()
                if result.get('errcode') == 0:
                    print("✅ 成功推送 {} 条信息到钉钉群".format(len(tenders_to_send)))
                    if len(tenders) > 5:
                        print("   （只推送了前 5 条，共 {} 条）".format(len(tenders)))
                    return True
                else:
                    print("❌ 钉钉群推送失败: {}".format(result.get('errmsg', '未知错误')))
                    return False
            else:
                print("❌ 钉钉群推送 HTTP 错误: {}".format(response.status_code))
                return False

        except Exception as e:
            print("❌ 钉钉群推送异常: {}".format(e))
            import traceback
            traceback.print_exc()
            return False

    def _format_date(self, date_value) -> str:
        """格式化日期"""
        if isinstance(date_value, datetime):
            return date_value.strftime('%Y-%m-%d')
        elif isinstance(date_value, str):
            return date_value
        else:
            return str(date_value) if date_value else ''


# 全局实例
_webhook_publisher = None


def get_webhook_publisher() -> DingTalkWebhookPublisher:
    """获取全局 Webhook 推送器实例"""
    global _webhook_publisher
    if _webhook_publisher is None:
        _webhook_publisher = DingTalkWebhookPublisher()
    return _webhook_publisher
