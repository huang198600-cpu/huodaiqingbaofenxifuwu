"""
官网采集器 - 采集已知企业官网的招标信息

专门从 MonitorCompany 数据库表读取企业信息，采集企业官网招标页面。

特性：
- 从 MonitorCompany 表动态获取监控企业
- 支持多种常见招标页面路径
- 使用 httpx 异步请求 + BeautifulSoup 解析
- 集成域名信任度管理
"""
import asyncio
import logging
import re
from datetime import datetime
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select

from src.collectors.base import BaseCollector
from src.models.tender import TenderInfo, IndustryType, SourceType
from src.models.database import async_session_maker, MonitorCompany
from src.services.domain_trust import domain_trust_manager

logger = logging.getLogger(__name__)


class OfficialSiteCollector(BaseCollector):
    """官网采集器 - 扫描企业官网招标页面

    从 MonitorCompany 数据库表获取需要监控的企业列表，
    然后扫描这些企业官网的招标信息。

    使用方法：
        collector = OfficialSiteCollector()
        tenders = await collector.collect()
    """

    # 常见招标页面路径
    TENDER_PATHS = [
        "/bidding/", "/bidding.html", "/bidding/list",
        "/procurement/", "/procurement/list", "/procurement.html",
        "/supplier/", "/supplier/bidding", "/supplier.html",
        "/purchase/", "/purchase/list", "/purchase.html",
        "/sourcing/", "/tender/", "/tender.html",
        "/zb/", "/zhaobiao/", "/zhaobiao.html",
        "/cg/", "/caigou/", "/caigou.html",
        "/gys/", "/gongyingshang/",
        "/biddetail/", "/bid-detail/",
        "/tenders/", "/tender-list/",
    ]

    def __init__(
        self,
        timeout: float = 30.0,
        delay_seconds: float = 2.0,
        max_pages_per_site: int = 5
    ):
        """初始化采集器

        Args:
            timeout: HTTP 请求超时时间（秒）
            delay_seconds: 请求间隔时间（秒），用于速率限制
            max_pages_per_site: 每个站点最大采集页面数
        """
        super().__init__("官网采集器")
        self.timeout = timeout
        self.delay_seconds = delay_seconds
        self.max_pages_per_site = max_pages_per_site
        self._client: Optional[httpx.AsyncClient] = None
        self._last_request_time: Dict[str, datetime] = {}

        # HTTP 请求头
        self.headers = {
            "User-Agent": "Mozilla/5.0 (compatible; TenderBot/1.0; +https://github.com/tender-bot)",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }

    def get_tender_paths(self) -> List[str]:
        """获取招标页面路径列表

        Returns:
            List[str]: 常见招标页面路径列表
        """
        return self.TENDER_PATHS.copy()

    async def collect(self) -> List[TenderInfo]:
        """采集所有已配置企业的招标信息

        从 MonitorCompany 表获取活跃的企业列表，然后采集招标信息。

        Returns:
            List[TenderInfo]: 采集到的招标信息列表
        """
        all_tenders = []

        # 获取活跃的监控企业
        companies = await self._get_active_companies()

        if not companies:
            logger.info("没有找到活跃的监控企业")
            return all_tenders

        logger.info(f"开始采集 {len(companies)} 家企业的官网招标信息")

        client = await self._get_client()

        for company in companies:
            try:
                logger.info(f"正在采集: {company.name} ({company.website})")

                # 确定要扫描的路径
                paths = self._get_paths_for_company(company)

                # 采集该企业的招标信息
                tenders = await self.collect_from_site(
                    base_url=company.website,
                    paths=paths,
                    company_name=company.name,
                    industry=company.industry or "other"
                )

                all_tenders.extend(tenders)

                # 更新企业的最后检查时间
                await self._update_company_check_status(company.id, len(tenders))

            except Exception as e:
                logger.error(f"采集 {company.name} 失败: {e}")
                continue

        logger.info(f"采集完成，共获取 {len(all_tenders)} 条招标信息")
        return all_tenders

    async def collect_from_site(
        self,
        base_url: str,
        paths: List[str],
        company_name: str = "",
        industry: str = "other"
    ) -> List[Dict]:
        """从单个网站采集招标信息

        Args:
            base_url: 网站基础 URL
            paths: 要扫描的路径列表
            company_name: 公司名称
            industry: 行业类型

        Returns:
            List[Dict]: 采集到的招标信息列表
        """
        tenders = []

        if not base_url:
            return tenders

        client = await self._get_client()

        # 验证域名信任度
        trust_level = domain_trust_manager.get_trust_level(base_url)
        logger.debug(f"{base_url} 信任等级: {trust_level}")

        for path in paths[:self.max_pages_per_site]:
            try:
                # 速率限制
                await self._respect_rate_limit(base_url)

                # 构建完整 URL
                url = self._normalize_url(base_url, path)

                # 获取页面内容
                html = await self._fetch_page(client, url)

                if not html:
                    continue

                # 解析招标列表
                parsed_tenders = self._parse_tender_list(html, base_url, company_name)

                # 转换为 TenderInfo 对象
                for item in parsed_tenders:
                    tender = self._create_tender_info(
                        item, company_name, industry
                    )
                    if tender and self.validate_tender(tender):
                        tenders.append(tender)

            except Exception as e:
                logger.warning(f"解析 {path} 失败: {e}")
                continue

        return tenders

    async def _get_client(self) -> httpx.AsyncClient:
        """获取 HTTP 客户端（单例模式）

        Returns:
            httpx.AsyncClient: HTTP 客户端实例
        """
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=self.timeout,
                headers=self.headers,
                follow_redirects=True
            )
        return self._client

    async def _fetch_page(self, client: httpx.AsyncClient, url: str) -> str:
        """获取页面内容

        Args:
            client: HTTP 客户端
            url: 页面 URL

        Returns:
            str: 页面 HTML 内容，失败时返回空字符串
        """
        try:
            response = await client.get(url)
            response.encoding = response.encoding or 'utf-8'

            if response.status_code == 200:
                return response.text
            else:
                logger.debug(f"请求 {url} 返回状态码: {response.status_code}")
                return ""

        except httpx.TimeoutException:
            logger.warning(f"请求 {url} 超时")
            return ""
        except Exception as e:
            logger.warning(f"请求 {url} 失败: {e}")
            return ""

    def _parse_tender_list(
        self,
        html: str,
        base_url: str,
        company_name: str
    ) -> List[Dict]:
        """解析招标列表页面

        使用 BeautifulSoup 解析 HTML，提取招标信息。

        Args:
            html: 页面 HTML 内容
            base_url: 基础 URL，用于处理相对链接
            company_name: 公司名称

        Returns:
            List[Dict]: 解析出的招标信息列表
        """
        results = []

        try:
            soup = BeautifulSoup(html, 'lxml')

            # 策略1: 查找常见的招标列表容器
            list_selectors = [
                'ul.tender-list', 'ul.procurement-list', 'ul.bid-list',
                'div.tender-list', 'div.procurement-list', 'div.bid-list',
                'table.tender-table', 'table.bid-table',
                '.news-list', '.notice-list', '.list-box',
                'ul.list', 'div.list',
            ]

            container = None
            for selector in list_selectors:
                container = soup.select_one(selector)
                if container:
                    break

            # 策略2: 如果没有找到容器，使用整个页面
            if not container:
                container = soup

            # 查找所有链接
            items = container.find_all(['li', 'tr', 'div'], recursive=True)

            for item in items:
                link = item.find('a', href=True)
                if not link:
                    continue

                title = link.get_text(strip=True)
                href = link.get('href', '')

                # 过滤非招标标题
                if not self._is_tender_title(title):
                    continue

                # 标题太短的跳过
                if len(title) < 10:
                    continue

                # 构建完整 URL
                full_url = urljoin(base_url, href)

                # 尝试提取日期
                date_text = self._extract_date(item)

                results.append({
                    'title': title,
                    'url': full_url,
                    'date': date_text,
                    'company': company_name
                })

            # 去重（基于 URL）
            seen_urls = set()
            unique_results = []
            for item in results:
                if item['url'] not in seen_urls:
                    seen_urls.add(item['url'])
                    unique_results.append(item)

            return unique_results[:20]  # 限制返回数量

        except Exception as e:
            logger.warning(f"解析 HTML 失败: {e}")
            return []

    def _is_tender_title(self, title: str) -> bool:
        """判断标题是否是招标相关

        Args:
            title: 标题文本

        Returns:
            bool: 是否是招标标题
        """
        if not title:
            return False

        title_lower = title.lower()

        # 招标相关关键词
        tender_keywords = [
            "招标", "采购", "中标", "竞标", "询价", "投标",
            "比选", "竞价", "招募", "遴选", "公示", "公告",
            "tender", "bid", "procurement", "purchase", "sourcing"
        ]

        # 排除关键词（招聘、新闻等）
        exclude_keywords = [
            "招聘", "求职", "简历", "人才", "宣讲会",
            "新闻报道", "新闻中心", "媒体中心"
        ]

        # 如果包含排除关键词，则不是招标
        for kw in exclude_keywords:
            if kw in title:
                return False

        # 检查是否包含招标关键词
        return any(kw in title_lower for kw in tender_keywords)

    def _extract_date(self, item) -> Optional[str]:
        """从元素中提取日期

        Args:
            item: BeautifulSoup 元素

        Returns:
            Optional[str]: 日期字符串
        """
        # 查找日期元素
        date_elem = item.find(['span', 'td', 'div', 'time'], class_=re.compile(r'date|time|day', re.I))
        if date_elem:
            return date_elem.get_text(strip=True)

        # 尝试从文本中提取日期
        text = item.get_text()
        date_patterns = [
            r'\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?',
            r'\d{1,2}[-/月]\d{1,2}[日]?'
        ]

        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1) if match.lastindex else match.group(0)

        return None

    def _create_tender_info(
        self,
        item: Dict,
        company_name: str,
        industry: str
    ) -> Optional[TenderInfo]:
        """创建 TenderInfo 对象

        Args:
            item: 解析出的招标信息字典
            company_name: 公司名称
            industry: 行业类型

        Returns:
            Optional[TenderInfo]: 招标信息对象
        """
        try:
            # 解析日期
            publish_date = datetime.now()
            if item.get('date'):
                publish_date = self._parse_date(item['date'])

            # 映射行业
            industry_enum = self._map_industry(industry)

            tender = TenderInfo(
                title=item['title'],
                company_name=company_name or item.get('company', '未知企业'),
                industry=industry_enum,
                source_type=SourceType.OFFICIAL,
                source_url=item['url'],
                publish_date=publish_date,
                description=f"来源: {company_name}官网" if company_name else None,
            )

            return tender

        except Exception as e:
            logger.warning(f"创建 TenderInfo 失败: {e}")
            return None

    def _parse_date(self, date_str: str) -> datetime:
        """解析日期字符串

        Args:
            date_str: 日期字符串

        Returns:
            datetime: 解析后的日期
        """
        if not date_str:
            return datetime.now()

        # 清理字符串
        date_str = date_str.strip()
        date_str = re.sub(r'[年月]', '-', date_str)
        date_str = date_str.replace('日', '')

        # 常见日期格式
        formats = [
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%Y-%m-%d %H:%M",
            "%Y/%m/%d %H:%M",
            "%m-%d",
            "%m/%d",
        ]

        for fmt in formats:
            try:
                parsed = datetime.strptime(date_str, fmt)
                # 如果只解析了月日，补充当前年份
                if parsed.year == 1900:
                    parsed = parsed.replace(year=datetime.now().year)
                return parsed
            except ValueError:
                continue

        return datetime.now()

    def _map_industry(self, industry: str) -> IndustryType:
        """映射行业字符串到枚举

        Args:
            industry: 行业字符串

        Returns:
            IndustryType: 行业枚举
        """
        mapping = {
            'automotive': IndustryType.AUTOMOTIVE,
            'new_energy': IndustryType.NEW_ENERGY,
            'pv': IndustryType.PV,
            'logistics': IndustryType.LOGISTICS,
            'construction': IndustryType.CONSTRUCTION,
            'manufacturing': IndustryType.MANUFACTURING,
            'healthcare': IndustryType.HEALTHCARE,
            'energy': IndustryType.ENERGY,
            'it': IndustryType.IT,
        }
        return mapping.get(industry.lower(), IndustryType.OTHER)

    def _normalize_url(self, base_url: str, path: str) -> str:
        """规范化 URL

        Args:
            base_url: 基础 URL
            path: 路径

        Returns:
            str: 完整的 URL
        """
        # 确保基础 URL 没有尾部斜杠
        base = base_url.rstrip('/')

        # 确保路径以斜杠开头
        if not path.startswith('/'):
            path = '/' + path

        return urljoin(base, path)

    def _get_paths_for_company(self, company) -> List[str]:
        """获取企业的采集路径

        如果企业有配置 bid_page_url，优先使用；
        否则使用常见招标路径。

        Args:
            company: 企业对象

        Returns:
            List[str]: 路径列表
        """
        paths = []

        # 如果企业配置了招标页面 URL
        if company.bid_page_url:
            # 解析出路径部分
            parsed = urlparse(company.bid_page_url)
            if parsed.path:
                paths.append(parsed.path)

        # 添加常见路径
        paths.extend(self.TENDER_PATHS)

        return paths

    async def _respect_rate_limit(self, base_url: str):
        """实现速率限制

        对同一域名的请求之间至少间隔 delay_seconds 秒

        Args:
            base_url: 基础 URL
        """
        domain = urlparse(base_url).netloc

        if domain in self._last_request_time:
            elapsed = (datetime.now() - self._last_request_time[domain]).total_seconds()
            if elapsed < self.delay_seconds:
                await asyncio.sleep(self.delay_seconds - elapsed)

        self._last_request_time[domain] = datetime.now()

    async def _get_active_companies(self) -> List:
        """获取活跃的监控企业列表

        Returns:
            List: MonitorCompany 对象列表
        """
        try:
            async with async_session_maker() as session:
                stmt = select(MonitorCompany).where(
                    MonitorCompany.is_active == True
                )
                result = await session.execute(stmt)
                companies = result.scalars().all()
                return list(companies)
        except Exception as e:
            logger.error(f"获取监控企业失败: {e}")
            return []

    async def _update_company_check_status(self, company_id: int, tender_count: int):
        """更新企业的检查状态

        Args:
            company_id: 企业 ID
            tender_count: 采集到的招标数量
        """
        try:
            async with async_session_maker() as session:
                stmt = select(MonitorCompany).where(MonitorCompany.id == company_id)
                result = await session.execute(stmt)
                company = result.scalar_one_or_none()

                if company:
                    company.last_checked = datetime.now()
                    company.last_tender_count = tender_count
                    await session.commit()
        except Exception as e:
            logger.warning(f"更新企业状态失败: {e}")

    async def close(self):
        """关闭 HTTP 客户端"""
        if self._client:
            await self._client.aclose()
            self._client = None


async def main():
    """测试采集器"""
    collector = OfficialSiteCollector(
        timeout=30.0,
        delay_seconds=2.0,
        max_pages_per_site=3
    )

    try:
        tenders = await collector.collect()

        print(f"\n=== 采集结果 ===")
        print(f"共采集到 {len(tenders)} 条招标信息")

        for i, tender in enumerate(tenders[:10], 1):
            print(f"\n{i}. {tender.title}")
            print(f"   公司: {tender.company_name}")
            print(f"   行业: {tender.industry.value}")
            print(f"   时间: {tender.publish_date}")
            print(f"   链接: {tender.source_url}")

    finally:
        await collector.close()


if __name__ == "__main__":
    asyncio.run(main())
