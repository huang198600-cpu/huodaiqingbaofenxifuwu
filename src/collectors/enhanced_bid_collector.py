"""
增强版招标平台采集器

支持更多招标平台，优化解析逻辑，专门针对物流相关招标信息
"""
import asyncio
import logging
from typing import List, Optional
from datetime import datetime
from urllib.parse import urljoin

from playwright.async_api import async_playwright, Page

from src.collectors.base import BaseCollector
from src.models.tender import TenderInfo, SourceType, IndustryType

logger = logging.getLogger(__name__)


class EnhancedBidCollector(BaseCollector):
    """
    增强版招标平台采集器

    支持多个招标平台，智能解析物流相关招标信息
    """

    # 招标平台配置
    PLATFORMS = {
        "千里马": {
            "url": "https://www.qianlima.com",
            "list_url": "https://www.qianlima.com/zb/index_%page.html",
            "name": "千里马招标网"
        },
        "采招网": {
            "url": "https://www.bidcenter.com.cn",
            "list_url": "https://www.bidcenter.com.cn/zbpage-%page-1.html",
            "name": "采招网"
        },
    }

    # 物流关键词（用于标题过滤）
    LOGISTICS_KEYWORDS = [
        '物流', '货运', '运输', '配送', '海运', '空运', '铁路',
        '集装箱', '仓储', '仓库', '报关', '清关', '货代',
        '进出口', '外贸', '航运', '船运', '港口', '码头',
        'logistics', 'shipping', 'freight', 'cargo', 'transport',
        'warehouse', 'customs', 'forwarding'
    ]

    def __init__(self, max_pages: int = 3):
        super().__init__("增强招标采集器")
        self.max_pages = max_pages
        self.playwright = None
        self.browser = None

    async def __aenter__(self):
        """异步上下文管理器入口"""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=True)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    async def _collect_from_platform(
        self,
        platform_name: str,
        platform_config: dict
    ) -> List[TenderInfo]:
        """从单个平台采集"""
        tenders = []
        base_url = platform_config["url"]
        list_url_template = platform_config["list_url"]

        print(f"\n📡 正在采集 {platform_config['name']}...")

        try:
            context = await self.browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                viewport={"width": 1920, "height": 1080}
            )

            for page_num in range(1, self.max_pages + 1):
                try:
                    page = await context.new_page()
                    url = list_url_template.replace("%page", str(page_num))

                    print(f"   正在采集第 {page_num} 页...")

                    await page.goto(url, wait_until='domcontentloaded', timeout=30000)
                    await page.wait_for_timeout(3000)  # 等待动态内容

                    # 获取页面内容
                    content = await page.content()

                    # 解析招标信息
                    page_tenders = await self._parse_page(content, base_url, platform_name)

                    if page_tenders:
                        print(f"   ✅ 第 {page_num} 页找到 {len(page_tenders)} 条")
                        tenders.extend(page_tenders)
                    else:
                        print(f"   ⚠️ 第 {page_num} 页未找到数据")

                    await page.close()

                    # 如果这一页没有数据，可能已经到最后一页
                    if not page_tenders and page_num > 1:
                        break

                except Exception as e:
                    logger.error(f"采集第 {page_num} 页失败: {e}")
                    continue

            await context.close()

        except Exception as e:
            logger.error(f"采集 {platform_name} 失败: {e}")

        return tenders

    async def _parse_page(
        self,
        html: str,
        base_url: str,
        platform_name: str
    ) -> List[TenderInfo]:
        """解析页面内容"""
        from bs4 import BeautifulSoup

        tenders = []
        soup = BeautifulSoup(html, 'lxml')

        # 查找招标信息列表
        # 尝试多种选择器
        selectors = [
            ('tr', {'class': None}),  # 表格行
            ('div', {'class': lambda x: x and 'item' in str(x).lower()}),  # 列表项
            ('li', {'class': lambda x: x and 'item' in str(x).lower()}),
            ('a', {'class': lambda x: x and 'title' in str(x).lower()}),
        ]

        for tag, attrs in selectors:
            elements = soup.find_all(tag, attrs, limit=50)

            if elements:
                for elem in elements:
                    tender = self._parse_element(elem, base_url, platform_name)
                    if tender:
                        # 过滤物流相关的
                        if self._is_logistics_related(tender):
                            tenders.append(tender)

                if tenders:
                    break

        return tenders

    def _parse_element(self, element, base_url: str, platform_name: str) -> Optional[TenderInfo]:
        """解析单个元素"""
        try:
            # 查找链接
            link = element.find('a', href=True)
            if not link:
                # 如果当前元素就是链接
                if element.name == 'a' and element.get('href'):
                    link = element
                else:
                    return None

            title = link.get_text(strip=True)
            href = link.get('href')

            if not title or not href:
                return None

            # 过滤太短的标题
            if len(title) < 10:
                return None

            # 构建完整URL
            if not href.startswith('http'):
                href = urljoin(base_url, href)

            # 查找时间信息
            time_elem = element.find(['time', 'span', 'td'], class_=lambda x: x and any(
                kw in str(x).lower() for kw in ['time', 'date', '时间', '日期']
            ))

            publish_date = datetime.now()
            if time_elem:
                time_str = time_elem.get_text(strip=True)
                publish_date = self._parse_date(time_str)

            # 提取公司名称（从标题中）
            company_name = self._extract_company_from_title(title)

            # 判断行业
            industry = self._classify_industry(title)

            tender = TenderInfo(
                title=title[:200],
                company_name=company_name,
                industry=industry,
                source_type=SourceType.BIDCENTER,
                source_url=href,
                publish_date=publish_date,
                description=f"来源: {platform_name}"
            )

            return tender

        except Exception as e:
            logger.debug(f"解析元素失败: {e}")
            return None

    def _is_logistics_related(self, tender: TenderInfo) -> bool:
        """判断是否物流相关"""
        text = f"{tender.title} {tender.description or ''}".lower()

        for keyword in self.LOGISTICS_KEYWORDS:
            if keyword.lower() in text:
                return True

        return False

    def _extract_company_from_title(self, title: str) -> str:
        """从标题提取公司名称"""
        # 常见的公司名称结尾
        suffixes = [
            '有限公司', '股份有限公司', '集团', '公司',
            'Co.', 'Ltd.', 'Inc.', 'Corp.'
        ]

        for suffix in suffixes:
            if suffix in title:
                # 找到公司名称的位置
                idx = title.index(suffix)
                # 向前查找公司名称的开始
                start = max(0, idx - 30)
                company = title[start:idx + len(suffix)]
                # 清理
                import re
                company = re.sub(r'^[^a-zA-Z\u4e00-\u9fa5]+', '', company)
                if len(company) > 5:
                    return company.strip()

        return "待定"

    def _classify_industry(self, title: str) -> IndustryType:
        """分类行业"""
        title_lower = title.lower()

        if any(kw in title_lower for kw in ['物流', '货运', '运输', 'logistics', 'shipping', 'freight']):
            return IndustryType.LOGISTICS

        if any(kw in title_lower for kw in ['汽车', 'automotive', 'auto']):
            return IndustryType.AUTOMOTIVE

        if any(kw in title_lower for kw in ['制造', '生产', 'manufacturing']):
            return IndustryType.MANUFACTURING

        return IndustryType.OTHER

    def _parse_date(self, date_str: str) -> datetime:
        """解析日期"""
        # 简化处理，返回当前时间
        return datetime.now()

    async def collect(self) -> List[TenderInfo]:
        """采集所有平台的招标信息"""
        all_tenders = []

        async with self:
            for platform_name, platform_config in self.PLATFORMS.items():
                try:
                    platform_tenders = await self._collect_from_platform(
                        platform_name,
                        platform_config
                    )
                    all_tenders.extend(platform_tenders)
                except Exception as e:
                    logger.error(f"采集 {platform_name} 失败: {e}")
                    continue

        return all_tenders


# 便捷函数
async def collect_logistics_tenders(max_pages: int = 3) -> List[TenderInfo]:
    """
    采集物流相关招标信息

    Args:
        max_pages: 每个平台最多采集页数

    Returns:
        List[TenderInfo]: 物流相关招标信息
    """
    collector = EnhancedBidCollector(max_pages=max_pages)
    return await collector.collect()
