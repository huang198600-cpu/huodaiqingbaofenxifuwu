"""招标信息提取器 - 从 HTML 内容中提取结构化数据"""
import logging
import re
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class TenderExtractor:
    """从搜索结果的 HTML 内容中提取结构化招标信息"""

    # 日期正则表达式
    DATE_PATTERNS = [
        r'(\d{4})[年\-/.](\d{1,2})[月\-/.](\d{1,2})[日]?',  # 2026年01月15日 或 2026-01-15
        r'(\d{1,2})[月\-/.](\d{1,2})[日\-/.](\d{4})',  # 01-15-2026
        r'(\d{4})/(\d{1,2})/(\d{1,2})',  # 2026/01/15
    ]

    # 联系方式正则
    CONTACT_PATTERNS = [
        r'(联系电话|电话|联系人|手机|TEL|Phone|Contact)[:：]\s*([^\n\r]{5,30})',
        r'(\d{3,4}[-\s]?\d{7,8})',  # 电话号码
        r'(1[3-9]\d{9})',  # 手机号码
        r'[\w\.-]+@[\w\.-]+\.\w+',  # 邮箱
    ]

    # 公司名关键词
    COMPANY_KEYWORDS = [
        '公司', '集团', '有限', '股份', 'Co\.', 'Ltd', 'Inc', 'Corp',
        '供应商', '采购', '招标', '供应链'
    ]


    def extract_title(self, result: Dict[str, Any]) -> str:
        """
        提取标题

        Args:
            result: Tavily 搜索结果

        Returns:
            标题字符串
        """
        # 优先使用 title 字段
        title = result.get('title', '')
        if title:
            return title[:200]  # 限制长度

        # 从 content 中提取第一句话
        content = result.get('content', '')
        if content:
            sentences = re.split(r'[。！？.!?]', content)
            if sentences:
                return sentences[0][:200]

        return '未命名招标'

    def extract_company_name(self, result: Dict[str, Any], search_query: str = '') -> str:
        """
        提取公司名称

        Args:
            result: Tavily 搜索结果
            search_query: 搜索关键词（包含公司名）

        Returns:
            公司名称
        """
        # 首先尝试从搜索关键词中提取
        if search_query:
            # 移除常见关键词
            cleaned = re.sub(r'["\']|(招标|采购|供应商|平台|物流|国际|服务)', '', search_query)
            if cleaned and len(cleaned) >= 2:
                return cleaned.strip()[:100]

        # 从标题中提取
        title = result.get('title', '')
        for keyword in self.COMPANY_KEYWORDS:
            pattern = r'(.{{2,20}}{}[^\w]{{0,5}})'.format(keyword)
            match = re.search(pattern, title)
            if match:
                return match.group(1)[:100]

        # 从内容中提取
        content = result.get('content', '')
        for keyword in self.COMPANY_KEYWORDS:
            pattern = r'(.{{2,20}}{}[^\w]{{0,5}})'.format(keyword)
            match = re.search(pattern, content)
            if match:
                return match.group(1)[:100]

        return '未知公司'

    def extract_description(self, result: Dict[str, Any]) -> str:
        """
        提取描述

        Args:
            result: Tavily 搜索结果

        Returns:
            描述字符串
        """
        # 优先使用 content 字段
        content = result.get('content', '')
        if content:
            # 清理 HTML 标签
            clean_content = re.sub(r'<[^>]+>', ' ', content)
            clean_content = re.sub(r'\s+', ' ', clean_content)
            return clean_content.strip()[:1000]

        # 使用 raw_content 的前 500 字符
        raw_content = result.get('raw_content', '')
        if raw_content:
            # 清理 HTML 标签
            clean_content = re.sub(r'<[^>]+>', ' ', raw_content)
            clean_content = re.sub(r'\s+', ' ', clean_content)
            return clean_content.strip()[:1000]

        # 使用 snippet
        snippet = result.get('snippet', '')
        if snippet:
            return snippet[:500]

        return '暂无描述'

    def extract_dates(self, result: Dict[str, Any]) -> Dict[str, Optional[str]]:
        """
        提取日期信息

        Args:
            result: Tavily 搜索结果

        Returns:
            {'publish_date': str, 'deadline': str}
        """
        publish_date = None
        deadline = None

        # 合并所有文本内容（确保所有字段都是字符串）
        text = ' '.join([
            str(result.get('title') or ''),
            str(result.get('content') or ''),
            str(result.get('raw_content') or ''),
            str(result.get('snippet') or '')
        ])

        # 提取所有日期
        dates_found = []
        for pattern in self.DATE_PATTERNS:
            matches = re.finditer(pattern, text)
            for match in matches:
                try:
                    groups = match.groups()
                    if len(groups) == 3:
                        year, month, day = groups
                        date_str = '{}-{}-{}'.format(
                            year.zfill(4),
                            month.zfill(2),
                            day.zfill(2)
                        )
                        dates_found.append((date_str, match.start()))
                except (ValueError, IndexError):
                    continue

        # 排序并取第一个作为发布日期，最后一个作为截止日期
        if dates_found:
            dates_found.sort(key=lambda x: x[1])
            publish_date = dates_found[0][0]
            if len(dates_found) > 1:
                deadline = dates_found[-1][0]

        # 如果没有找到，尝试从发布日期字段获取
        if not publish_date:
            # 尝试从 Tavily 的 publish_date 或 date 字段
            publish_date = result.get('publish_date') or result.get('date')

        return {
            'publish_date': publish_date,
            'deadline': deadline
        }

    def extract_contact_info(self, result: Dict[str, Any]) -> Optional[str]:
        """
        提取联系方式

        Args:
            result: Tavily 搜索结果

        Returns:
            联系方式字符串或 None
        """
        # 合并所有文本内容（确保所有字段都是字符串）
        text = ' '.join([
            str(result.get('content') or ''),
            str(result.get('raw_content') or ''),
            str(result.get('snippet') or '')
        ])

        # 尝试所有联系方式模式
        for pattern in self.CONTACT_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                contact = match.group(0)
                # 清理提取的文本
                contact = re.sub(r'\s+', ' ', contact).strip()
                if len(contact) >= 5:
                    return contact[:100]

        return None

    def extract_logistics_contact(self, result: Dict[str, Any]) -> Dict[str, Optional[str]]:
        """
        专门提取物流部联系方式和联系人

        Args:
            result: Tavily 搜索结果

        Returns:
            {
                'logistics_contact': str,  # 物流部联系人
                'logistics_phone': str,     # 物流部电话
                'logistics_email': str,     # 物流部邮箱
                'logistics_department': str # 物流部门名称
            }
        """
        # 合并所有文本内容
        text = ' '.join([
            str(result.get('content') or ''),
            str(result.get('raw_content') or ''),
            str(result.get('snippet') or '')
        ])

        result_data = {
            'logistics_contact': None,
            'logistics_phone': None,
            'logistics_email': None,
            'logistics_department': None
        }

        # 物流部门关键词
        logistics_dept_keywords = [
            r'(物流部|供应链部|采购部|运输部|仓储部|配送部|物流中心|供应链中心)',
            r'(物流事业部|物流管理部|物流运营部|物流服务部)',
            r'(物流分公司|物流集团|国际物流|国内物流)'
        ]

        # 1. 提取物流部门名称
        for pattern in logistics_dept_keywords:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                result_data['logistics_department'] = match.group(1)
                break

        # 2. 提取物流部联系人（在物流部门上下文中）
        # 模式：物流部联系人：XXX / 物流部 联系人：XXX
        contact_patterns = [
            r'(物流部|供应链|采购|运输|仓储|配送).{0,20}?联系人[:：\s]{0,5}([^\s\n,。;]{2,10})',
            r'(物流部|供应链|采购|运输|仓储|配送).{0,20}?联系人[是为][:：\s]{0,5}([^\s\n,。;]{2,10})',
            r'联系人[:：]\s*([^\s\n,。;]{2,10})\s*[(\[]?(物流|供应链|采购)',
            r'(物流|供应链|采购).{0,10}联系人[:：]\s*([^\s\n,。;]{2,10})',
        ]

        for pattern in contact_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                result_data['logistics_contact'] = match.group(2) if len(match.groups()) >= 2 else match.group(1)
                # 清理姓名
                if result_data['logistics_contact']:
                    result_data['logistics_contact'] = re.sub(r'[^\u4e00-\u9fa5a-zA-Z]', '', result_data['logistics_contact'])
                    if len(result_data['logistics_contact']) >= 2:
                        break

        # 3. 提取物流部电话
        phone_patterns = [
            r'(物流部|供应链|采购|运输|仓储|配送).{0,20}?电话[:：\s]{0,5}([\d\-()]{7,20})',
            r'(物流部|供应链|采购|运输|仓储|配送).{0,20}?TEL[:：\s]{0,5}([\d\-()]{7,20})',
            r'(物流|供应链|采购).{0,10}电话[:：]\s*([\d\-()]{7,20})',
            r'物流(?:专线)?(?:电话)?[:：]\s*([\d\-()]{7,20})',
        ]

        for pattern in phone_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                result_data['logistics_phone'] = match.group(2) if len(match.groups()) >= 2 else match.group(1)
                if result_data['logistics_phone']:
                    break

        # 4. 提取物流部邮箱
        email_patterns = [
            r'(物流部|供应链|采购|运输|仓储|配送).{0,20}?邮箱[:：\s]{0,5}([\w\.-]+@[\w\.-]+\.\w+)',
            r'(物流部|供应链|采购|运输|仓储|配送).{0,20}?E-?MAIL[:：\s]{0,5}([\w\.-]+@[\w\.-]+\.\w+)',
            r'(物流|供应链|采购).{0,10}(?:邮箱|email|E-?MAIL)[:：]\s*([\w\.-]+@[\w\.-]+\.\w+)',
        ]

        for pattern in email_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                result_data['logistics_email'] = match.group(2) if len(match.groups()) >= 2 else match.group(1)
                if result_data['logistics_email']:
                    break

        # 5. 如果没有找到物流专用联系方式，尝试查找在物流内容附近的通用联系方式
        if not any([result_data['logistics_contact'], result_data['logistics_phone'], result_data['logistics_email']]):
            # 查找物流段落中的联系方式
            logistics_section = self._extract_logistics_section(text)
            if logistics_section:
                # 在物流段落中查找联系人
                contact_match = re.search(r'(?:联系人|业务代表|经办人|负责人)[:：]\s*([^\s\n,。;]{2,10})', logistics_section)
                if contact_match:
                    result_data['logistics_contact'] = contact_match.group(1)

                # 在物流段落中查找电话
                phone_match = re.search(r'(?:电话|TEL|手机|联系方式)[:：]\s*([\d\-()]{7,20})', logistics_section)
                if phone_match:
                    result_data['logistics_phone'] = phone_match.group(1)

                # 在物流段落中查找邮箱
                email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', logistics_section)
                if email_match:
                    result_data['logistics_email'] = email_match.group(0)

        return result_data

    def _extract_logistics_section(self, text: str) -> Optional[str]:
        """
        提取包含物流相关内容的段落

        Args:
            text: 完整文本

        Returns:
            物流段落文本或 None
        """
        # 查找包含物流关键词的段落（以句号、换行等分隔）
        logistics_keywords = ['物流', '供应链', '运输', '仓储', '配送', '货运', '国际物流', '国内物流']

        # 按句子分割
        sentences = re.split(r'[。！？.!\n\r]', text)

        logistics_sentences = []
        for sentence in sentences:
            if any(keyword in sentence for keyword in logistics_keywords):
                logistics_sentences.append(sentence)

        if logistics_sentences:
            return '。'.join(logistics_sentences)

        return None

    def extract(self, result: Dict[str, Any], search_query: str = '') -> Dict[str, Any]:
        """
        完整提取招标信息

        Args:
            result: Tavily 搜索结果
            search_query: 搜索关键词

        Returns:
            结构化的招标信息字典
        """
        title = self.extract_title(result)
        company_name = self.extract_company_name(result, search_query)
        description = self.extract_description(result)
        dates = self.extract_dates(result)
        contact_info = self.extract_contact_info(result)

        # 提取物流部联系方式
        logistics_contact = self.extract_logistics_contact(result)

        extracted = {
            'title': title,
            'company_name': company_name,
            'description': description,
            'publish_date': dates.get('publish_date'),
            'deadline': dates.get('deadline'),
            'contact_info': contact_info,
            'source_url': result.get('url', ''),
            'source_type': 'Tavily搜索',
            # 新增：物流部联系方式字段
            'logistics_contact': logistics_contact.get('logistics_contact'),
            'logistics_phone': logistics_contact.get('logistics_phone'),
            'logistics_email': logistics_contact.get('logistics_email'),
            'logistics_department': logistics_contact.get('logistics_department')
        }

        # 日期验证：检查是否为2026年及以后
        extracted['is_valid_date'] = self.validate_date_after_2026(extracted.get('publish_date'))

        logger.debug(u"提取结果: {}".format(extracted))

        return extracted

    def validate_date_after_2026(self, publish_date_str) -> bool:
        """
        验证发布日期是否在2026年及以后

        Args:
            publish_date_str: 发布日期字符串

        Returns:
            True if date is 2026-01-01 or later
        """
        if not publish_date_str:
            return True

        try:
            if isinstance(publish_date_str, str):
                date_formats = ['%Y-%m-%d', '%Y/%m/%d', '%Y年%m月%d日']

                parsed_date = None
                for fmt in date_formats:
                    try:
                        parsed_date = datetime.strptime(publish_date_str, fmt)
                        break
                    except ValueError:
                        continue

                if parsed_date:
                    cutoff_date = datetime(2026, 1, 1)
                    is_valid = parsed_date >= cutoff_date
                    if not is_valid:
                        logger.debug(f"日期 {publish_date_str} 早于2026年，将被过滤")
                    return is_valid

            elif isinstance(publish_date_str, datetime):
                cutoff_date = datetime(2026, 1, 1)
                is_valid = publish_date_str >= cutoff_date
                if not is_valid:
                    logger.debug(f"日期 {publish_date_str} 早于2026年，将被过滤")
                return is_valid

            return True

        except Exception as e:
            logger.warning(f"日期验证失败 {publish_date_str}: {e}")
            return True


# 全局提取器实例
_extractor = None


def get_extractor() -> TenderExtractor:
    """获取全局提取器实例"""
    global _extractor
    if _extractor is None:
        _extractor = TenderExtractor()
    return _extractor
