"""
多源智能采集系统

结合多种数据源和采集策略，智能采集招标信息：
1. 企业官网采集（已有）
2. 招标平台采集（采招网、千里马等）
3. 新闻公告采集
4. 智能发现和跟踪

支持：
- 并发采集多个数据源
- 自动去重和合并
- 智能重试和容错
- 实时进度监控
"""
import asyncio
import logging
from typing import List, Dict, Optional, Callable, Set
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import hashlib

from src.collectors.base import BaseCollector
from src.collectors.enterprise_official import EnterpriseOfficialCollector, EnterpriseConfig
from src.models.tender import TenderInfo

logger = logging.getLogger(__name__)


class SourceStatus(Enum):
    """数据源状态"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class SourceResult:
    """数据源采集结果"""
    source_name: str
    status: SourceStatus
    tender_count: int
    duration: float = 0.0
    error_message: Optional[str] = None
    tenders: List[TenderInfo] = field(default_factory=list)


@dataclass
class CollectionConfig:
    """采集配置"""
    # 并发控制
    max_concurrent_sources: int = 3
    request_timeout: float = 30.0
    retry_times: int = 2
    retry_delay: float = 5.0

    # 数据源配置
    enable_enterprise_official: bool = True
    enable_bid_platforms: bool = True
    enable_news_sources: bool = False

    # 企业配置
    enterprises: Optional[List[EnterpriseConfig]] = None

    # 过滤配置
    min_tender_age_days: int = 30  # 只采集最近N天的招标
    require_contact_info: bool = False  # 是否必须有联系方式


class MultiSourceCollector:
    """
    多源智能采集系统

    功能：
    - 同时采集多个数据源
    - 自动去重和合并结果
    - 智能重试失败的数据源
    - 实时统计和报告
    """

    def __init__(self, config: Optional[CollectionConfig] = None):
        """
        初始化多源采集器

        Args:
            config: 采集配置
        """
        self.config = config or CollectionConfig()
        self.results: List[SourceResult] = []
        self.all_tenders: List[TenderInfo] = []
        self.seen_urls: Set[str] = set()
        self.seen_titles: Set[str] = set()

    def _make_url_signature(self, url: str) -> str:
        """生成URL签名用于去重"""
        return hashlib.md5(url.encode()).hexdigest()

    def _make_title_signature(self, title: str) -> str:
        """生成标题签名用于去重"""
        # 简化标题用于比较
        simplified = title.lower().strip()
        # 移除常见的变化部分
        for prefix in ["【", "〖", "(", "（"]:
            if simplified.startswith(prefix):
                simplified = simplified[1:]
        return hashlib.md5(simplified.encode()).hexdigest()

    def _is_duplicate(self, tender: TenderInfo) -> bool:
        """检查是否重复"""
        url_sig = self._make_url_signature(tender.source_url)
        title_sig = self._make_title_signature(tender.title)

        if url_sig in self.seen_urls:
            return True

        if title_sig in self.seen_titles:
            return True

        return False

    def _add_tender(self, tender: TenderInfo) -> bool:
        """
        添加招标信息（自动去重）

        Returns:
            bool: 是否添加成功（False表示重复）
        """
        if self._is_duplicate(tender):
            return False

        self.seen_urls.add(self._make_url_signature(tender.source_url))
        self.seen_titles.add(self._make_title_signature(tender.title))
        self.all_tenders.append(tender)
        return True

    async def _collect_from_enterprise_official(self) -> SourceResult:
        """从企业官网采集"""
        if not self.config.enable_enterprise_official:
            return SourceResult("企业官网", SourceStatus.SKIPPED, 0)

        start_time = datetime.now()

        try:
            # 使用并行代理调度器
            from src.collectors.parallel_agents import ParallelAgentDispatcher

            enterprises = self.config.enterprises
            if not enterprises:
                from src.collectors.enterprise_official import TARGET_ENTERPRISES
                enterprises = TARGET_ENTERPRISES

            dispatcher = ParallelAgentDispatcher(
                enterprises=enterprises,
                num_agents=min(self.config.max_concurrent_sources, 4),
                delay_seconds=2.0,
                max_pages_per_site=3
            )

            stats = await dispatcher.collect()

            # 收集所有结果
            tenders = []
            for agent_tenders in stats.per_agent_results.values():
                tenders.extend(agent_tenders)

            duration = (datetime.now() - start_time).total_seconds()

            return SourceResult(
                source_name="企业官网",
                status=SourceStatus.SUCCESS,
                tender_count=len(tenders),
                duration=duration,
                tenders=tenders
            )

        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            logger.error(f"企业官网采集失败: {e}")

            return SourceResult(
                source_name="企业官网",
                status=SourceStatus.FAILED,
                tender_count=0,
                duration=duration,
                error_message=str(e)
            )

    async def _collect_from_bid_platforms(self) -> SourceResult:
        """从招标平台采集"""
        if not self.config.enable_bid_platforms:
            return SourceResult("招标平台", SourceStatus.SKIPPED, 0)

        start_time = datetime.now()

        try:
            # 尝试多个招标平台
            platforms = [
                ("采招网", self._collect_bidcenter_playwright),
                ("中国招标网", self._collect_chinabidding),
            ]

            all_tenders = []
            errors = []

            for platform_name, collector_func in platforms:
                try:
                    platform_tenders = await collector_func()
                    all_tenders.extend(platform_tenders)
                    logger.info(f"{platform_name}: 采集到 {len(platform_tenders)} 条")
                except Exception as e:
                    error_msg = f"{platform_name}: {str(e)}"
                    errors.append(error_msg)
                    logger.warning(error_msg)

            duration = (datetime.now() - start_time).total_seconds()

            return SourceResult(
                source_name="招标平台",
                status=SourceStatus.SUCCESS if all_tenders else SourceStatus.FAILED,
                tender_count=len(all_tenders),
                duration=duration,
                error_message="; ".join(errors) if errors else None,
                tenders=all_tenders
            )

        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()

            return SourceResult(
                source_name="招标平台",
                status=SourceStatus.FAILED,
                tender_count=0,
                duration=duration,
                error_message=str(e)
            )

    async def _collect_bidcenter_playwright(self) -> List[TenderInfo]:
        """使用Playwright采集采招网"""
        try:
            from src.collectors.playwright_collector import PlaywrightCollector, PageConfig

            urls = [
                "https://www.bidcenter.com.cn/zbpage-1-1.html",
                "https://www.bidcenter.com.cn/zbpage-2-1.html",
            ]

            async with PlaywrightCollector(headless=True) as collector:
                configs = [
                    PageConfig(
                        url=url,
                        wait_for_selector="table, tbody",
                        wait_for_timeout=5000
                    )
                    for url in urls
                ]

                htmls = await collector._scrape_multiple_pages(configs)

                all_tenders = []
                for html, config in zip(htmls, configs):
                    tenders = collector._parse_html(html, config.url)
                    all_tenders.extend(tenders)

                return all_tenders

        except Exception as e:
            logger.error(f"采招网采集失败: {e}")
            return []

    async def _collect_chinabidding(self) -> List[TenderInfo]:
        """采集中国招标网"""
        try:
            from src.collectors.playwright_collector import PlaywrightCollector, PageConfig

            config = PageConfig(
                url="https://www.chinabidding.cn",
                wait_for_timeout=5000
            )

            async with PlaywrightCollector(headless=True) as collector:
                html = await collector._scrape_page(config)
                tenders = collector._parse_html(html, config.url)

                return tenders

        except Exception as e:
            logger.error(f"中国招标网采集失败: {e}")
            return []

    async def collect(
        self,
        progress_callback: Optional[Callable[[str, int, str], None]] = None
    ) -> List[TenderInfo]:
        """
        执行多源采集

        Args:
            progress_callback: 进度回调 (source_name, count, status)

        Returns:
            List[TenderInfo]: 去重后的所有招标信息
        """
        print("=" * 70)
        print("🚀 多源智能采集系统启动")
        print("=" * 70)

        # 定义采集任务
        tasks = [
            self._collect_from_enterprise_official(),
            self._collect_from_bid_platforms(),
        ]

        # 并发执行
        for coro in asyncio.as_completed(tasks):
            result = await coro
            self.results.append(result)

            # 报告进度
            if progress_callback:
                progress_callback(
                    result.source_name,
                    result.tender_count,
                    result.status.value
                )

            # 处理结果
            print(f"\n{'✅' if result.status == SourceStatus.SUCCESS else '⚠️'} {result.source_name}: {result.tender_count}条")
            if result.error_message:
                print(f"   错误: {result.error_message}")

            # 合并结果
            for tender in result.tenders:
                self._add_tender(tender)

        # 打印统计
        self._print_summary()

        return self.all_tenders

    def _print_summary(self):
        """打印采集摘要"""
        print("\n" + "=" * 70)
        print("【采集摘要】")
        print("=" * 70)

        total_sources = len(self.results)
        successful_sources = sum(1 for r in self.results if r.status == SourceStatus.SUCCESS)
        total_tenders = len(self.all_tenders)
        duplicates_removed = sum(r.tender_count for r in self.results) - total_tenders

        print(f"数据源总数: {total_sources}")
        print(f"成功数据源: {successful_sources}")
        print(f"原始数据量: {sum(r.tender_count for r in self.results)}条")
        print(f"去重后数据: {total_tenders}条")
        print(f"去重数量: {duplicates_removed}条")

        print(f"\n各数据源详情:")
        for result in self.results:
            status_icon = {
                SourceStatus.SUCCESS: "✅",
                SourceStatus.FAILED: "❌",
                SourceStatus.SKIPPED: "⏭️",
                SourceStatus.PENDING: "⏳",
            }.get(result.status, "❓")

            print(f"  {status_icon} {result.source_name}:")
            print(f"     状态: {result.status.value}")
            print(f"     数据量: {result.tender_count}条")
            print(f"     耗时: {result.duration:.1f}秒")
            if result.error_message:
                print(f"     错误: {result.error_message}")

        # 按行业统计
        if self.all_tenders:
            print(f"\n行业分布:")
            industry_stats = {}
            for tender in self.all_tenders:
                industry = tender.industry.value
                industry_stats[industry] = industry_stats.get(industry, 0) + 1

            for industry, count in sorted(industry_stats.items(), key=lambda x: x[1], reverse=True):
                print(f"  {industry}: {count}条")

        print("=" * 70)


# 便捷函数
async def collect_all_sources(
    enterprises: Optional[List[EnterpriseConfig]] = None,
    max_concurrent: int = 3,
    progress_callback: Optional[Callable[[str, int, str], None]] = None
) -> List[TenderInfo]:
    """
    从所有数据源采集招标信息

    Args:
        enterprises: 企业列表（用于官网采集）
        max_concurrent: 最大并发数
        progress_callback: 进度回调

    Returns:
        List[TenderInfo]: 去重后的所有招标信息
    """
    config = CollectionConfig(
        enterprises=enterprises,
        max_concurrent_sources=max_concurrent
    )

    collector = MultiSourceCollector(config)
    return await collector.collect(progress_callback)
