"""
采集调度器 - 统一管理所有采集任务

协调官网采集、智能搜索、企业发现等任务，
提供定时调度和手动触发功能。
"""
import logging
from datetime import datetime
from typing import Dict, List, Optional

from sqlalchemy import select

from src.collectors.official_site_collector import OfficialSiteCollector
from src.collectors.enterprise_discovery import EnterpriseDiscovery
from src.services.smart_searcher import SmartSearcher
from src.services.push_dispatcher import PushDispatcher
from src.processors.filters import TenderFilter
from src.models.tender import TenderInfo, IndustryType, SourceType
from src.models.database import async_session_maker, TenderTable
from src.utils.url_normalizer import make_url_signature
from src.utils.title_similarity import make_title_signature

logger = logging.getLogger(__name__)


class CollectionOrchestrator:
    """采集调度器 - 协调官网采集、智能搜索、企业发现"""

    def __init__(self):
        """初始化调度器"""
        self.official_collector = OfficialSiteCollector()
        self.smart_searcher = SmartSearcher()
        self.enterprise_discovery = EnterpriseDiscovery()
        self.push_dispatcher = PushDispatcher()
        self.filter = TenderFilter()

    def get_schedule_config(self) -> Dict:
        """获取调度配置

        Returns:
            Dict: 调度配置
        """
        return {
            "official_sites": {
                "times": ["06:00", "14:00"],
                "description": "官网采集（每天2次）"
            },
            "smart_search": {
                "times": ["10:00", "18:00"],
                "description": "智能搜索（每天2次）"
            },
            "discovery": {
                "times": ["22:00"],
                "description": "企业发现（每天1次）"
            },
            "cleanup": {
                "times": ["23:00"],
                "description": "数据清理（每天1次）"
            }
        }

    async def run_official_collection(self) -> Dict:
        """运行官网采集

        Returns:
            Dict: 采集结果
        """
        start_time = datetime.now()
        logger.info("开始官网采集...")

        try:
            tenders = await self.official_collector.collect()

            # 过滤和保存
            filtered = self.filter.filter_tenders(tenders)
            saved = await self._save_tenders(filtered)

            duration = (datetime.now() - start_time).total_seconds()

            return {
                "tenders_count": len(tenders),
                "filtered_count": len(filtered),
                "saved_count": saved,
                "duration": duration
            }
        except Exception as e:
            logger.error(f"官网采集失败: {e}")
            return {"error": str(e)}

    async def run_smart_search(
        self,
        companies: Optional[List[str]] = None,
        keywords: Optional[List[str]] = None
    ) -> Dict:
        """运行智能搜索

        Args:
            companies: 公司列表
            keywords: 关键词列表

        Returns:
            Dict: 搜索结果
        """
        start_time = datetime.now()
        logger.info("开始智能搜索...")

        all_results = []

        try:
            if companies:
                for company in companies:
                    results = await self.smart_searcher.search_by_company(company)
                    all_results.extend(results)

            if keywords:
                for keyword in keywords:
                    query = self.smart_searcher.build_query(
                        query_type="general",
                        extra_keywords=[keyword]
                    )
                    results = await self.smart_searcher.search(query)
                    all_results.extend(results)

            # 转换为 TenderInfo 并保存
            tenders = self._convert_to_tenders(all_results)
            filtered = self.filter.filter_tenders(tenders)
            saved = await self._save_tenders(filtered)

            duration = (datetime.now() - start_time).total_seconds()

            return {
                "results_count": len(all_results),
                "filtered_count": len(filtered),
                "saved_count": saved,
                "duration": duration
            }
        except Exception as e:
            logger.error(f"智能搜索失败: {e}")
            return {"error": str(e)}

    async def run_enterprise_discovery(self, max_companies: int = 20) -> Dict:
        """运行企业发现

        Args:
            max_companies: 最多发现企业数

        Returns:
            Dict: 发现结果
        """
        start_time = datetime.now()
        logger.info("开始企业发现...")

        try:
            companies = await self.enterprise_discovery.discover(max_companies=max_companies)
            saved = await self.enterprise_discovery.save_discovered_companies(companies)

            duration = (datetime.now() - start_time).total_seconds()

            return {
                "discovered_count": len(companies),
                "saved_count": saved,
                "duration": duration
            }
        except Exception as e:
            logger.error(f"企业发现失败: {e}")
            return {"error": str(e)}

    async def run_full_pipeline(self) -> Dict:
        """运行完整流水线

        Returns:
            Dict: 流水线结果
        """
        logger.info("开始完整采集流水线...")

        results = {}

        # 1. 官网采集
        official_result = await self.run_official_collection()
        results["official_count"] = official_result.get("saved_count", 0)

        # 2. 智能搜索
        search_result = await self.run_smart_search()
        results["search_count"] = search_result.get("saved_count", 0)

        # 3. 推送
        push_result = await self._push_pending_tenders()
        results["push_result"] = push_result

        return results

    async def _save_tenders(self, tenders: List[TenderInfo]) -> int:
        """保存招标信息到数据库

        使用 source_url_hash 进行去重检查，提高查询效率

        Args:
            tenders: 招标信息列表

        Returns:
            int: 保存数量
        """
        saved = 0
        async with async_session_maker() as session:
            for tender in tenders:
                # 生成 URL 哈希
                url_hash = make_url_signature(tender.source_url)

                # 使用哈希检查是否已存在（更高效）
                stmt = select(TenderTable).where(
                    TenderTable.source_url_hash == url_hash
                )
                result = await session.execute(stmt)
                if result.scalar_one_or_none():
                    logger.debug(f"URL已存在: {tender.source_url}")
                    continue

                # 生成标题哈希
                title_hash = make_title_signature(tender.title)

                # 创建新记录
                db_tender = TenderTable(
                    title=tender.title,
                    company_name=tender.company_name,
                    industry=tender.industry.value,
                    source_type=tender.source_type.value,
                    source_url=tender.source_url,
                    source_url_hash=url_hash,
                    title_hash=title_hash,
                    publish_date=tender.publish_date,
                    deadline=tender.deadline,
                    description=tender.description,
                    contact_info=tender.contact_info
                )
                session.add(db_tender)
                saved += 1

            await session.commit()

        logger.info(f"保存了 {saved} 条新招标信息")
        return saved

    def _convert_to_tenders(self, results: List[Dict]) -> List[TenderInfo]:
        """将搜索结果转换为 TenderInfo

        Args:
            results: 搜索结果列表

        Returns:
            List[TenderInfo]: 招标信息列表
        """
        tenders = []

        for item in results:
            try:
                tender = TenderInfo(
                    title=item.get("title", ""),
                    company_name=item.get("company", "未知公司"),
                    industry=IndustryType.OTHER,
                    source_type=SourceType.OFFICIAL,
                    source_url=item.get("url", ""),
                    publish_date=datetime.now(),
                    description=item.get("content", "")
                )
                tenders.append(tender)
            except Exception:
                continue

        return tenders

    async def _push_pending_tenders(self) -> Dict:
        """推送待处理的招标信息

        Returns:
            Dict: 推送结果
        """
        async with async_session_maker() as session:
            stmt = select(TenderTable).where(
                TenderTable.is_processed == False
            ).limit(50)
            result = await session.execute(stmt)
            tenders = result.scalars().all()

            if not tenders:
                return {"webhook": None, "spreadsheet": None}

            # 转换为 TenderInfo
            tender_infos = []
            for t in tenders:
                tender_infos.append(TenderInfo(
                    id=t.id,
                    title=t.title,
                    company_name=t.company_name,
                    industry=IndustryType(t.industry),
                    source_type=SourceType(t.source_type),
                    source_url=t.source_url,
                    publish_date=t.publish_date,
                    deadline=t.deadline,
                    description=t.description,
                    contact_info=t.contact_info
                ))

            # 推送
            push_result = await self.push_dispatcher.dispatch(tender_infos)

            # 标记为已处理
            for t in tenders:
                t.is_processed = True
            await session.commit()

            return push_result


# 单例
orchestrator = CollectionOrchestrator()
