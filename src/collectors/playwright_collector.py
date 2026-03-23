"""
基于Playwright的动态采集器

支持JavaScript渲染的网站采集，适用于：
- 动态加载内容的网站
- 需要交互才能显示内容的网站
- 反爬虫机制较强的网站

特性：
- 自动等待内容加载
- 智能重试和容错
- 截图调试支持
- 性能优化（无头模式）
"""
import asyncio
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from dataclasses import dataclass

from playwright.async_api import async_playwright, Browser, Page, BrowserContext
from bs4 import BeautifulSoup

from src.collectors.base import BaseCollector
from src.models.tender import TenderInfo, SourceType, IndustryType

logger = logging.getLogger(__name__)


@dataclass
class PageConfig:
    """页面配置"""
    url: str
    wait_for_selector: Optional[str] = None
    wait_for_timeout: int = 5000  # 毫秒
    screenshot: bool = False
    execute_scripts: List[str] = None


class PlaywrightCollector(BaseCollector):
    """
    基于Playwright的动态采集器

    支持采集需要JavaScript渲染的招标网站
    """

    def __init__(
        self,
        headless: bool = True,
        timeout: int = 30000,
        user_agent: Optional[str] = None
    ):
        """
        初始化Playwright采集器

        Args:
            headless: 是否使用无头模式
            timeout: 页面超时时间（毫秒）
            user_agent: 自定义User-Agent
        """
        super().__init__("Playwright动态采集器")
        self.headless = headless
        self.timeout = timeout
        self.user_agent = user_agent or (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/122.0.0.0 Safari/537.36"
        )
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None

    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()

    async def start(self):
        """启动浏览器"""
        if self.browser is None:
            playwright = await async_playwright().start()
            self.browser = await playwright.chromium.launch(
                headless=self.headless,
                args=['--disable-blink-features=AutomationControlled']
            )

            # 创建上下文
            self.context = await self.browser.new_context(
                user_agent=self.user_agent,
                viewport={'width': 1920, 'height': 1080},
                locale='zh-CN'
            )

            # 设置超时
            self.context.set_default_timeout(self.timeout)

            logger.info("Playwright浏览器已启动")

    async def close(self):
        """关闭浏览器"""
        if self.context:
            await self.context.close()
            self.context = None

        if self.browser:
            await self.browser.close()
            self.browser = None

        logger.info("Playwright浏览器已关闭")

    async def _create_page(self) -> Page:
        """创建新页面"""
        if self.context is None:
            await self.start()

        page = await self.context.new_page()

        # 监听请求
        page.on('requestfailed', lambda request: logger.debug(
            f"请求失败: {request.url}"
        ))

        return page

    async def _scrape_page(
        self,
        config: PageConfig,
        page: Optional[Page] = None
    ) -> str:
        """
        采集单个页面

        Args:
            config: 页面配置
            page: 可选的Page对象（复用）

        Returns:
            str: 页面HTML内容
        """
        should_close = page is None

        try:
            if page is None:
                page = await self._create_page()

            # 访问URL
            logger.info(f"正在访问: {config.url}")
            await page.goto(config.url, wait_until='domcontentloaded', timeout=self.timeout)

            # 等待选择器
            if config.wait_for_selector:
                try:
                    await page.wait_for_selector(
                        config.wait_for_selector,
                        timeout=config.wait_for_timeout
                    )
                    logger.debug(f"找到选择器: {config.wait_for_selector}")
                except Exception as e:
                    logger.warning(f"等待选择器超时: {config.wait_for_selector}")

            # 执行自定义脚本
            if config.execute_scripts:
                for script in config.execute_scripts:
                    try:
                        await page.evaluate(script)
                    except Exception as e:
                        logger.warning(f"执行脚本失败: {e}")

            # 额外等待确保动态内容加载
            await page.wait_for_timeout(2000)

            # 截图
            if config.screenshot:
                screenshot_path = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                await page.screenshot(path=screenshot_path)
                logger.info(f"截图保存到: {screenshot_path}")

            # 获取HTML
            html = await page.content()

            return html

        finally:
            if should_close and page:
                await page.close()

    async def _scrape_multiple_pages(
        self,
        configs: List[PageConfig]
    ) -> List[str]:
        """
        采集多个页面

        Args:
            configs: 页面配置列表

        Returns:
            List[str]: 页面HTML内容列表
        """
        htmls = []

        async with self:
            page = await self._create_page()

            for i, config in enumerate(configs, 1):
                logger.info(f"采集进度: {i}/{len(configs)}")

                try:
                    html = await self._scrape_page(config, page)
                    htmls.append(html)
                except Exception as e:
                    logger.error(f"采集失败: {config.url}, 错误: {e}")
                    htmls.append("")

            await page.close()

        return htmls

    def _parse_html(self, html: str, url: str) -> List[TenderInfo]:
        """从HTML中解析招标信息"""
        tenders = []

        try:
            soup = BeautifulSoup(html, 'lxml')

            # 通用解析逻辑
            # 查找招标信息列表
            selectors = [
                ('table', {'class': lambda x: x and any(
                    kw in str(x).lower() for kw in ['tender', 'list', 'bid']
                )}),
                ('div', {'class': lambda x: x and any(
                    kw in str(x).lower() for kw in ['item', 'list', 'row']
                )}),
                ('tbody', {}),
                ('ul', {'class': lambda x: x and 'list' in str(x).lower()}),
            ]

            for tag, attrs in selectors:
                elements = soup.find_all(tag, attrs=attrs, limit=10)

                if elements:
                    logger.info(f"找到 {len(elements)} 个 {tag} 元素")

                    for elem in elements:
                        tender = self._parse_element(elem, url)
                        if tender:
                            tenders.append(tender)

                    if tenders:
                        break

        except Exception as e:
            logger.error(f"解析HTML失败: {e}")

        return tenders

    def _parse_element(self, element, base_url: str) -> Optional[TenderInfo]:
        """解析单个元素"""
        try:
            # 查找链接
            link = element.find('a', href=True)
            if not link:
                return None

            title = link.get_text(strip=True)
            href = link.get('href')

            if not title or not href:
                return None

            # 构建完整URL
            if not href.startswith('http'):
                from urllib.parse import urljoin
                href = urljoin(base_url, href)

            # 查找时间信息
            time_elem = element.find(['time', 'span', 'td'], class_=lambda x: x and any(
                kw in str(x).lower() for kw in ['time', 'date', '时间', '日期']
            ))
            publish_date = datetime.now()
            if time_elem:
                time_str = time_elem.get_text(strip=True)
                publish_date = self._parse_date(time_str)

            # 创建招标信息
            tender = TenderInfo(
                title=title[:200],  # 限制长度
                company_name="待定",  # 可以进一步解析
                industry=self._classify_industry(title),
                source_type=SourceType.BIDCENTER,
                source_url=href,
                publish_date=publish_date,
                description=element.get_text(strip=True)[:500] if element else ""
            )

            return tender

        except Exception as e:
            logger.debug(f"解析元素失败: {e}")
            return None

    def _parse_date(self, date_str: str) -> datetime:
        """解析日期字符串"""
        # 简化版日期解析
        return datetime.now()

    def _classify_industry(self, title: str) -> IndustryType:
        """根据标题分类行业"""
        title_lower = title.lower()

        if any(kw in title_lower for kw in ['物流', '运输', '货运', 'logistics', 'shipping']):
            return IndustryType.LOGISTICS

        if any(kw in title_lower for kw in ['汽车', 'automotive', 'auto']):
            return IndustryType.AUTOMOTIVE

        if any(kw in title_lower for kw in ['制造', '生产', 'manufacturing']):
            return IndustryType.MANUFACTURING

        return IndustryType.OTHER

    async def collect_urls(self, urls: List[str]) -> List[TenderInfo]:
        """
        从URL列表采集招标信息

        Args:
            urls: URL列表

        Returns:
            List[TenderInfo]: 招标信息列表
        """
        all_tenders = []

        # 创建页面配置
        configs = [
            PageConfig(
                url=url,
                wait_for_selector='table, tbody, .list, .item',
                wait_for_timeout=5000
            )
            for url in urls
        ]

        # 采集页面
        htmls = await self._scrape_multiple_pages(configs)

        # 解析HTML
        for html, config in zip(htmls, configs):
            tenders = self._parse_html(html, config.url)
            all_tenders.extend(tenders)

        return all_tenders

    async def collect(self) -> List[TenderInfo]:
        """
        采集招标信息（默认实现）

        Returns:
            List[TenderInfo]: 招标信息列表
        """
        # 默认采集一些常见的招标网站
        urls = [
            "https://www.bidcenter.com.cn",
            # 可以添加更多URL
        ]

        return await self.collect_urls(urls)


# 便捷函数
async def collect_with_playwright(
    urls: List[str],
    headless: bool = True,
    timeout: int = 30000
) -> List[TenderInfo]:
    """
    使用Playwright采集URL列表

    Args:
        urls: URL列表
        headless: 是否无头模式
        timeout: 超时时间（毫秒）

    Returns:
        List[TenderInfo]: 招标信息列表
    """
    collector = PlaywrightCollector(headless=headless, timeout=timeout)
    return await collector.collect_urls(urls)
