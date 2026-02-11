"""
钉钉 AI 表格推送服务
使用官方SDK和正确的字段映射
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from src.models.tender import TenderInfo
from src.services.dingtalk import DingTalkClient


class DingTalkPublisher:
    """钉钉 AI 表格推送服务"""

    def __init__(self):
        self.client = DingTalkClient()

    async def publish_tenders(self, tenders: List[TenderInfo]) -> dict:
        """推送招标信息到钉钉表格（异步接口，内部使用同步方法）

        Args:
            tenders: 招标信息列表

        Returns:
            dict: {
                "success": bool,
                "count": int,
                "message": str,
                "failed": int
            }
        """
        return self.publish_tenders_sync(tenders)

    def publish_tenders_sync(self, tenders: List[TenderInfo]) -> dict:
        """同步方式推送招标信息（推荐用于批量导入）

        Args:
            tenders: 招标信息列表

        Returns:
            dict: {
                "success": bool,
                "count": int,
                "message": str,
                "failed": int
            }
        """
        if not tenders:
            return {
                "success": True,
                "count": 0,
                "message": "没有数据需要推送",
                "failed": 0
            }

        # 转换为字段映射格式
        rows = [self._tender_to_row(t) for t in tenders]

        # 调用 API 插入记录
        success, message, response = self.client.insert_records_sync(rows)

        if success:
            print(f"✅ 成功推送 {len(tenders)} 条数据到钉钉表格")
            return {
                "success": True,
                "count": len(tenders),
                "message": message,
                "failed": 0,
                "response": response
            }
        else:
            print(f"❌ 推送失败: {message}")
            return {
                "success": False,
                "count": 0,
                "message": message,
                "failed": len(tenders)
            }

    def _tender_to_row(self, tender: TenderInfo) -> dict:
        """将招标信息转换为表格行（字段映射格式）

        Args:
            tender: 招标信息

        Returns:
            dict: 字段名到值的映射
        """
        # 提取纯电话号码（从联系信息中提取数字）
        phone = self._extract_phone(tender.contact_info)

        # 使用所有确认有效的字段
        result = {
            "客户": tender.company_name,
            "所在行业": self._map_industry(tender.industry.value),
        }

        # 可选字段，只在有值时添加
        if phone:
            result["联系方式"] = phone

        if tender.description:
            result["描述"] = tender.description

        # 网址链接 - 文本类型，直接存储URL
        if tender.source_url:
            result["网址链接"] = tender.source_url

        if tender.deadline:
            result["招标到期日期"] = tender.deadline.strftime("%Y-%m-%d")

        # 尝试从标题中提取联系人信息
        contact_name = self._extract_contact_name(tender.contact_info)
        if contact_name:
            result["联系人"] = contact_name

        return result

    def _extract_phone(self, contact_info: Optional[str]) -> str:
        """从联系信息中提取电话号码

        Args:
            contact_info: 联系信息字符串

        Returns:
            str: 提取的电话号码，如果无效则返回空字符串
        """
        if not contact_info:
            return ""

        import re
        # 匹配手机号或固话（更严格的验证）
        phone_patterns = [
            r'1[3-9]\d{9}',  # 手机号：11位，1开头，第二位3-9
            r'0\d{2,3}-\d{7,8}',  # 固话带区号：010-12345678 或 0755-12345678
        ]

        for pattern in phone_patterns:
            match = re.search(pattern, contact_info)
            if match:
                return match.group()

        # 如果没有匹配到有效电话号码，返回空字符串而不是无效数字
        return ""

    def _extract_contact_name(self, contact_info: Optional[str]) -> str:
        """从联系信息中提取联系人姓名

        Args:
            contact_info: 联系信息字符串（如 "李经理 13800138000"）

        Returns:
            str: 提取的联系人姓名
        """
        if not contact_info:
            return ""

        import re
        # 匹配常见的姓名格式：中文姓名、姓氏+职位等
        # 先移除电话号码，剩下的就是姓名
        without_phone = re.sub(r'1[3-9]\d{9}|\d{3,4}-\d{7,8}|\d{7,8}', '', contact_info)
        # 清理空格和特殊字符
        name = without_phone.strip().replace('、', '').replace('，', '').replace(',', '')
        # 如果结果太长，可能不是纯姓名，返回空
        if len(name) > 10:
            return ""
        return name

    def _map_industry(self, industry_value: str) -> str:
        """映射行业代码到中文描述

        Args:
            industry_value: 行业代码

        Returns:
            str: 中文行业描述
        """
        industry_map = {
            "automotive": "汽车制造",
            "electronics": "电子制造",
            "chemical": "化工",
            "machinery": "机械制造",
            "textile": "纺织",
            "food": "食品加工",
            "pharmaceutical": "医药",
            "construction": "建筑工程",
            "logistics": "物流运输",
            "energy": "能源电力",
            "steel": "钢铁冶金",
            "other": "其他"
        }
        return industry_map.get(industry_value, industry_value)

    async def close(self):
        """关闭客户端（兼容旧接口）"""
        pass  # 新版 SDK 不需要手动关闭


def tender_to_dingtalk_fields(tender: Dict[str, Any]) -> Dict[str, Any]:
    """
    将招标信息字典转换为钉钉表格字段格式（包含反馈字段）

    Args:
        tender: 招标信息字典，可包含以下字段：
            - title: 标题
            - company_name: 公司名称
            - industry: 行业
            - source_type: 数据源
            - publish_date: 发布日期
            - deadline: 截止日期
            - description: 描述
            - contact_info: 联系方式
            - source_url: 来源URL
            - is_useful: 是否有用（反馈字段）
            - feedback_reason: 反馈说明
            - feedback_time: 反馈时间

    Returns:
        dict: 钉钉表格字段映射，格式为 {"字段名": {"text": "值", "type": "字段类型"}}
    """
    # 处理日期格式
    def format_date(date_value):
        if isinstance(date_value, datetime):
            return date_value.strftime('%Y-%m-%d %H:%M')
        elif isinstance(date_value, str):
            return date_value
        else:
            return ''

    # 基础字段
    fields = {
        '标题': {'text': tender.get('title', ''), 'type': 'text'},
        '公司名称': {'text': tender.get('company_name', ''), 'type': 'text'},
        '行业': {'text': tender.get('industry', '未分类'), 'type': 'single_select'},
        '数据源': {'text': tender.get('source_type', '未知'), 'type': 'single_select'},
        '发布日期': {'text': format_date(tender.get('publish_date')), 'type': 'date'},
        '截止日期': {'text': format_date(tender.get('deadline')), 'type': 'date'},
        '描述': {'text': tender.get('description', ''), 'type': 'text'},
        '联系方式': {'text': tender.get('contact_info', ''), 'type': 'text'},
        '来源URL': {'text': tender.get('source_url', ''), 'type': 'url'},
    }

    # 添加反馈字段
    if tender.get("is_useful") is True:
        useful_text = "有用"
    elif tender.get("is_useful") is False:
        useful_text = "无用"
    else:
        useful_text = "未评价"

    fields["有用性"] = {
        "text": useful_text,
        "type": "single_select"
    }

    if tender.get("feedback_reason"):
        fields["反馈说明"] = {
            "text": tender["feedback_reason"],
            "type": "text"
        }
    else:
        fields["反馈说明"] = {
            "text": "",
            "type": "text"
        }

    if tender.get("feedback_time"):
        fields["反馈时间"] = {
            "text": format_date(tender["feedback_time"]),
            "type": "date"
        }
    else:
        fields["反馈时间"] = {
            "text": "",
            "type": "date"
        }

    return fields
