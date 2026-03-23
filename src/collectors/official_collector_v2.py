# src/collectors/official_collector_v2.py
"""
官网采集器v2 - 基于企业库采集官网招标信息

主要功能：
1. 从企业库读取需要监控的企业
2. 访问企业官网招标页面
3. 解析招标信息
4. 返回结构化数据

核心原则：
- 不造数据，宁缺毋滥
- 保留原始内容用于追溯
"""

import re
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from urllib.parse import urljoin, urlparse
import httpx
from bs4 import BeautifulSoup

from src.models.enterprise import Enterprise
from src.collectors.base import BaseCollector

logger = logging.getLogger(__name__)


class OfficialSiteCollectorV2(BaseCollector):
    """官网采集器v2"""

    def __init__(self, timeout: int = 30):
        super().__init__("官网采集器v2")
        self.timeout = timeout

    async def collect(self) -> List[Dict[str, Any]]:
        """
        采集招标信息（实现基类接口）

        Returns:
            招标信息列表
        """
        # 这个方法需要从数据库读取企业列表
        # 在实际使用中，建议使用 collect_batch 方法
        raise NotImplementedError("请使用 collect_batch(enterprises) 方法")

    async def collect_from_enterprise(
        self,
        enterprise: Enterprise
    ) -> List[Dict[str, Any]]:
        """
        从单个企业采集招标信息

        Args:
            enterprise: 企业对象

        Returns:
            招标信息列表
        """
        if not enterprise.tender_page_url and not enterprise.official_website:
            logger.warning(f"企业 {enterprise.name} 没有配置官网或招标页面URL")
            return []

        url = enterprise.tender_page_url or enterprise.official_website

        try:
            async with self._create_client() as client:
                response = await client.get(url, follow_redirects=True)
                response.raise_for_status()

                html = response.text
                tenders = self._parse_tender_list(
                    html,
                    enterprise,
                    base_url=url
                )

                logger.info(
                    f"从 {enterprise.name} 采集到 {len(tenders)} 条招标信息"
                )
                return tenders

        except Exception as e:
            logger.error(f"采集 {enterprise.name} 失败: {e}")
            return []

    async def collect_batch(
        self,
        enterprises: List[Enterprise]
    ) -> Dict[str, Any]:
        """
        批量采集多个企业的招标信息

        Args:
            enterprises: 企业列表

        Returns:
            {
                "total": 总企业数,
                "success": 成功数,
                "failed": 失败数,
                "tenders": [招标信息列表]
            }
        """
        all_tenders = []
        success_count = 0
        failed_count = 0

        async with self._create_client() as client:
            for enterprise in enterprises:
                try:
                    tenders = await self._collect_single(client, enterprise)
                    all_tenders.extend(tenders)
                    success_count += 1
                except Exception as e:
                    logger.error(f"采集 {enterprise.name} 失败: {e}")
                    failed_count += 1

        return {
            "total": len(enterprises),
            "success": success_count,
            "failed": failed_count,
            "tenders": all_tenders
        }

    async def _collect_single(
        self,
        client: httpx.AsyncClient,
        enterprise: Enterprise
    ) -> List[Dict[str, Any]]:
        """采集单个企业"""
        url = enterprise.tender_page_url or enterprise.official_website

        if not url:
            return []

        response = await client.get(url, follow_redirects=True)
        response.raise_for_status()

        return self._parse_tender_list(
            response.text,
            enterprise,
            base_url=url
        )

    def _create_client(self) -> httpx.AsyncClient:
        """创建HTTP客户端"""
        return httpx.AsyncClient(
            timeout=self.timeout,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            },
            follow_redirects=True
        )

    def _parse_tender_list(
        self,
        html: str,
        enterprise: Enterprise,
        base_url: str
    ) -> List[Dict[str, Any]]:
        """
        解析招标列表

        Args:
            html: HTML内容
            enterprise: 企业对象
            base_url: 基础URL

        Returns:
            招标信息列表
        """
        soup = BeautifulSoup(html, 'html.parser')
        tenders = []

        # 尝试多种常见的选择器
        selectors = [
            ('div.tender-item', 'h3 a', '.date', '.content'),
            ('div.bid-item', 'a.title', '.time', '.summary'),
            ('li.tender', 'a', '.date', '.desc'),
            ('div.list-item', 'a.title', '.publish-date', '.intro'),
            ('tr', 'a', 'td:nth-child(2)', 'td:nth-child(3)'),  # 表格形式
        ]

        for container_sel, title_sel, date_sel, content_sel in selectors:
            items = soup.select(container_sel)
            if items:
                for item in items:
                    tender = self._parse_tender_item(
                        item,
                        enterprise,
                        base_url,
                        title_sel,
                        date_sel,
                        content_sel
                    )
                    if tender:
                        tenders.append(tender)
                break  # 找到匹配的选择器就停止

        # 如果没有找到，尝试通用的链接提取
        if not tenders:
            tenders = self._extract_generic_tenders(soup, enterprise, base_url)

        return tenders

    def _parse_tender_item(
        self,
        item,
        enterprise: Enterprise,
        base_url: str,
        title_sel: str,
        date_sel: str,
        content_sel: str
    ) -> Optional[Dict[str, Any]]:
        """解析单个招标项"""
        try:
            # 提取标题和链接
            title_elem = item.select_one(title_sel)
            if not title_elem:
                return None

            title = title_elem.get_text(strip=True)
            href = title_elem.get('href', '')

            # 过滤非招标相关内容
            if not self._is_tender_related(title):
                return None

            # 构建完整URL
            source_url = self._build_absolute_url(href, base_url)

            # 提取日期
            date_elem = item.select_one(date_sel)
            date_text = date_elem.get_text(strip=True) if date_elem else ""
            publish_date = self._extract_date(date_text) or datetime.now()

            # 提取内容
            content_elem = item.select_one(content_sel)
            content = content_elem.get_text(strip=True) if content_elem else ""

            # 提取联系方式
            contact = self._extract_contact(f"{title} {content}")

            return {
                "title": title,
                "company_name": enterprise.name,
                "industry": enterprise.industry,
                "source_type": "official",
                "source_url": source_url,
                "publish_date": publish_date,
                "content": content,
                "contact_info": contact,
                "raw_content": str(item),
                "collected_at": datetime.now()
            }

        except Exception as e:
            logger.debug(f"解析招标项失败: {e}")
            return None

    def _extract_generic_tenders(
        self,
        soup: BeautifulSoup,
        enterprise: Enterprise,
        base_url: str
    ) -> List[Dict[str, Any]]:
        """通用招标信息提取"""
        tenders = []

        # 查找包含"招标"、"采购"等关键词的链接
        keywords = ['招标', '采购', '询价', '竞价', '投标', '公告']

        for link in soup.find_all('a', href=True):
            text = link.get_text(strip=True)
            href = link.get('href')

            if any(kw in text for kw in keywords) and len(text) > 5:
                source_url = self._build_absolute_url(href, base_url)

                tenders.append({
                    "title": text[:200],
                    "company_name": enterprise.name,
                    "industry": enterprise.industry,
                    "source_type": "official",
                    "source_url": source_url,
                    "publish_date": datetime.now(),
                    "content": "",
                    "contact_info": None,
                    "raw_content": str(link),
                    "collected_at": datetime.now()
                })

        return tenders

    def _is_tender_related(self, title: str) -> bool:
        """判断是否与招标相关"""
        keywords = ['招标', '采购', '询价', '竞价', '投标', '公告', '询价', '招商']
        exclude_keywords = ['招聘', '求职', '人才', '简历']

        has_keyword = any(kw in title for kw in keywords)
        has_exclude = any(kw in title for kw in exclude_keywords)

        return has_keyword and not has_exclude

    def _build_absolute_url(self, href: str, base_url: str) -> str:
        """构建绝对URL"""
        if not href:
            return base_url

        if href.startswith('http://') or href.startswith('https://'):
            return href

        return urljoin(base_url, href)

    def _extract_tender_links(self, html: str, base_url: str) -> List[str]:
        """从HTML提取招标链接"""
        soup = BeautifulSoup(html, 'html.parser')
        links = []

        for link in soup.find_all('a', href=True):
            href = link.get('href')
            absolute_url = self._build_absolute_url(href, base_url)
            links.append(absolute_url)

        return links

    def _extract_date(self, text: str) -> Optional[datetime]:
        """
        从文本提取日期

        支持格式：
        - 2026-03-20
        - 2026年3月20日
        - 2026/03/20
        """
        if not text:
            return None

        # 清理文本
        text = text.strip()

        # 尝试多种日期格式
        patterns = [
            (r'(\d{4})-(\d{1,2})-(\d{1,2})', '%Y-%m-%d'),
            (r'(\d{4})/(\d{1,2})/(\d{1,2})', '%Y/%m/%d'),
            (r'(\d{4})年(\d{1,2})月(\d{1,2})日', None),  # 特殊处理
        ]

        for pattern, date_format in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    if date_format:
                        return datetime.strptime(match.group(0), date_format)
                    else:
                        # 处理中文日期
                        year, month, day = match.groups()
                        return datetime(int(year), int(month), int(day))
                except (ValueError, TypeError):
                    continue

        return None

    def _extract_contact(self, text: str) -> Optional[Dict[str, str]]:
        """
        从文本提取联系方式

        Returns:
            {"phone": "...", "email": "...", "name": "..."} 或 None
        """
        if not text:
            return None

        contact = {}

        # 提取电话
        phone_patterns = [
            r'电话[：:]\s*([\d-]+)',
            r'联系电话[：:]\s*([\d-]+)',
            r'(\d{3,4}[-\s]?\d{7,8})',
            r'(1[3-9]\d{9})',  # 手机号
        ]

        for pattern in phone_patterns:
            match = re.search(pattern, text)
            if match:
                contact['phone'] = match.group(1)
                break

        # 提取邮箱
        email_pattern = r'[\w.-]+@[\w.-]+\.\w+'
        email_match = re.search(email_pattern, text)
        if email_match:
            contact['email'] = email_match.group(0)

        # 提取联系人
        name_patterns = [
            r'联系人[：:]\s*([^\s,，]+)',
            r'联系人员[：:]\s*([^\s,，]+)',
        ]

        for pattern in name_patterns:
            match = re.search(pattern, text)
            if match:
                contact['name'] = match.group(1)
                break

        return contact if contact else None
