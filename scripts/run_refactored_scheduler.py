#!/usr/bin/env python
"""
重构调度器 - 整合AI分析、质量过滤和推送

功能:
1. 官网采集 (定时)
2. 智能搜索 (定时)
3. 企业发现 (定时)
4. AI分析流水线 (采集后自动)
5. 优化建议生成 (定时)
6. 推送A级招标 (实时)
7. 提交B级审批 (实时)
"""

import asyncio
import argparse
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)


class SchedulerConfig(BaseModel):
    """调度器配置"""
    # 采集时间
    official_times: List[str] = ["6:00", "14:00"]
    search_times: List[str] = ["10:00", "18:00"]
    discovery_times: List[str] = ["22:00"]

    # 分析间隔
    analysis_interval_hours: int = 6

    # 优化建议间隔
    optimization_interval_hours: int = 12

    # 推送配置
    auto_push_level_a: bool = True
    auto_submit_level_b: bool = True


class TaskResult(BaseModel):
    """任务结果"""
    task_name: str
    success: bool
    count: int
    message: str
    timestamp: datetime = None

    def __init__(self, **data):
        super().__init__(**data)
        if self.timestamp is None:
            self.timestamp = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_name": self.task_name,
            "success": self.success,
            "count": self.count,
            "message": self.message,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None
        }


class RefactoredScheduler:
    """重构调度器"""

    def __init__(self, config: Optional[SchedulerConfig] = None):
        self.config = config or SchedulerConfig()
        self._setup_components()

    def _setup_components(self):
        """设置组件"""
        # 延迟导入避免循环依赖
        pass

    async def run_official_collection(self) -> TaskResult:
        """运行官网采集"""
        from src.orchestrator import orchestrator

        try:
            logger.info("开始官网采集...")
            result = await orchestrator.run_official_collection()

            total = result.get("total", 0)
            valid = result.get("valid", 0)

            logger.info(f"官网采集完成: 总数={total}, 有效={valid}")

            return TaskResult(
                task_name="official",
                success=True,
                count=valid,
                message=f"采集 {total} 条，有效 {valid} 条"
            )

        except Exception as e:
            logger.error(f"官网采集失败: {e}")
            return TaskResult(
                task_name="official",
                success=False,
                count=0,
                message=str(e)
            )

    async def run_smart_search(self, companies=None, keywords=None) -> TaskResult:
        """运行智能搜索"""
        from src.orchestrator import orchestrator

        try:
            logger.info(f"开始智能搜索: companies={companies}, keywords={keywords}")
            result = await orchestrator.run_smart_search(
                companies=companies,
                keywords=keywords
            )

            total = result.get("total", 0)
            valid = result.get("valid", 0)

            logger.info(f"智能搜索完成: 总数={total}, 有效={valid}")

            return TaskResult(
                task_name="search",
                success=True,
                count=valid,
                message=f"搜索 {total} 条，有效 {valid} 条"
            )

        except Exception as e:
            logger.error(f"智能搜索失败: {e}")
            return TaskResult(
                task_name="search",
                success=False,
                count=0,
                message=str(e)
            )

    async def run_enterprise_discovery(self) -> TaskResult:
        """运行企业发现"""
        from src.orchestrator import orchestrator

        try:
            logger.info("开始企业发现...")
            result = await orchestrator.run_enterprise_discovery()

            discovered = result.get("discovered", 0)

            logger.info(f"企业发现完成: 发现 {discovered} 家新企业")

            return TaskResult(
                task_name="discovery",
                success=True,
                count=discovered,
                message=f"发现 {discovered} 家新企业"
            )

        except Exception as e:
            logger.error(f"企业发现失败: {e}")
            return TaskResult(
                task_name="discovery",
                success=False,
                count=0,
                message=str(e)
            )

    async def run_analysis_pipeline(self) -> TaskResult:
        """运行分析流水线"""
        from src.processors.analysis_pipeline import AnalysisPipeline
        from src.models.database import TenderTable, async_session_maker
        from sqlalchemy import select

        try:
            logger.info("开始分析流水线...")
            pipeline = AnalysisPipeline()

            # 获取待分析的招标
            async with async_session_maker() as session:
                stmt = select(TenderTable).where(
                    TenderTable.analyzed_at == None
                ).limit(100)
                result = await session.execute(stmt)
                tenders = result.scalars().all()

                if not tenders:
                    logger.info("没有待分析的招标")
                    return TaskResult(
                        task_name="analysis",
                        success=True,
                        count=0,
                        message="没有待分析的招标"
                    )

                # 批量处理
                tender_data = [
                    {
                        "title": t.title,
                        "source_url": t.source_url,
                        "content": t.description or "",
                        "company_name": t.company_name,
                        "industry": t.industry,
                        "source_type": t.source_type,
                        "publish_date": t.publish_date
                    }
                    for t in tenders
                ]

                batch_result = await pipeline.process_batch(tender_data)

                # 更新数据库
                for i, tender in enumerate(tenders):
                    proc_result = batch_result["results"][i]
                    if proc_result["passed"] and proc_result["analysis"]:
                        analysis = proc_result["analysis"]
                        tender.is_logistics_company = analysis.is_logistics_company
                        tender.ai_industry = analysis.industry
                        tender.ai_confidence = analysis.confidence
                        tender.ai_relevance_score = analysis.relevance_score
                        tender.quality_level = proc_result["level"]
                        tender.ai_summary = analysis.summary
                        tender.analyzed_at = datetime.now()

                await session.commit()

                logger.info(
                    f"分析流水线完成: 总数={batch_result['total']}, "
                    f"通过={batch_result['passed']}, "
                    f"A级={batch_result['level_a']}, B级={batch_result['level_b']}"
                )

                return TaskResult(
                    task_name="analysis",
                    success=True,
                    count=batch_result["passed"],
                    message=f"分析 {batch_result['total']} 条，通过 {batch_result['passed']} 条"
                )

        except Exception as e:
            logger.error(f"分析流水线失败: {e}")
            return TaskResult(
                task_name="analysis",
                success=False,
                count=0,
                message=str(e)
            )

    async def run_optimization_suggestions(self) -> TaskResult:
        """运行优化建议生成"""
        from src.services.optimization_suggester import OptimizationSuggester

        try:
            logger.info("生成优化建议...")
            suggester = OptimizationSuggester()
            suggestions = await suggester.generate_suggestions()

            report = suggester.format_report(suggestions)

            logger.info(f"生成 {len(suggestions)} 条优化建议")

            return TaskResult(
                task_name="optimization",
                success=True,
                count=len(suggestions),
                message=report[:200]
            )

        except Exception as e:
            logger.error(f"生成优化建议失败: {e}")
            return TaskResult(
                task_name="optimization",
                success=False,
                count=0,
                message=str(e)
            )

    async def run_push_level_a(self) -> TaskResult:
        """推送A级招标"""
        from src.services.push_dispatcher import PushDispatcher
        from src.models.database import TenderTable, async_session_maker
        from sqlalchemy import select

        try:
            logger.info("推送A级招标...")

            async with async_session_maker() as session:
                stmt = select(TenderTable).where(
                    TenderTable.quality_level == "A",
                    TenderTable.is_processed == False
                ).limit(50)
                result = await session.execute(stmt)
                tenders = result.scalars().all()

                if not tenders:
                    logger.info("没有待推送的A级招标")
                    return TaskResult(
                        task_name="push",
                        success=True,
                        count=0,
                        message="没有待推送的A级招标"
                    )

                # 推送
                dispatcher = PushDispatcher(
                    enable_webhook=True,
                    enable_spreadsheet=True
                )

                # 转换为字典列表
                tender_list = [t.to_dict() for t in tenders]
                push_result = await dispatcher.dispatch(tender_list)

                # 标记为已处理
                for tender in tenders:
                    tender.is_processed = True
                await session.commit()

                logger.info(f"推送完成: 成功={push_result.get('success', 0)}")

                return TaskResult(
                    task_name="push",
                    success=True,
                    count=push_result.get("success", 0),
                    message=f"推送 {len(tenders)} 条A级招标"
                )

        except Exception as e:
            logger.error(f"推送A级招标失败: {e}")
            return TaskResult(
                task_name="push",
                success=False,
                count=0,
                message=str(e)
            )

    async def run_full_pipeline(self) -> List[TaskResult]:
        """运行完整流水线"""
        results = []

        # 1. 采集
        results.append(await self.run_official_collection())
        results.append(await self.run_smart_search())

        # 2. 分析
        results.append(await self.run_analysis_pipeline())

        # 3. 推送
        results.append(await self.run_push_level_a())

        # 4. 生成摘要
        summary = self.format_summary(results)
        logger.info(f"\n{summary}")

        return results

    def format_summary(self, results: List[TaskResult]) -> str:
        """格式化执行摘要"""
        lines = ["=" * 50, "执行摘要", "=" * 50]

        total_success = 0
        total_count = 0

        for result in results:
            status = "✅" if result.success else "❌"
            lines.append(f"{status} {result.task_name}: {result.message}")
            if result.success:
                total_success += 1
                total_count += result.count

        lines.append("-" * 50)
        lines.append(f"成功任务: {total_success}/{len(results)}")
        lines.append(f"处理数量: {total_count}")
        lines.append("=" * 50)

        return "\n".join(lines)


async def run_task(task_name: str, **kwargs):
    """运行指定任务"""
    scheduler = RefactoredScheduler()

    if task_name == "official":
        result = await scheduler.run_official_collection()
    elif task_name == "search":
        result = await scheduler.run_smart_search(**kwargs)
    elif task_name == "discovery":
        result = await scheduler.run_enterprise_discovery()
    elif task_name == "analysis":
        result = await scheduler.run_analysis_pipeline()
    elif task_name == "optimization":
        result = await scheduler.run_optimization_suggestions()
    elif task_name == "push":
        result = await scheduler.run_push_level_a()
    elif task_name == "full":
        results = await scheduler.run_full_pipeline()
        result = results[-1] if results else TaskResult(
            task_name="full",
            success=False,
            count=0,
            message="无结果"
        )
    else:
        logger.error(f"未知任务: {task_name}")
        return

    print(f"\n任务结果: {result.to_dict()}")


async def run_schedule():
    """运行定时调度"""
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
    except ImportError:
        logger.error("请安装 apscheduler: pip install apscheduler")
        return

    scheduler = RefactoredScheduler()
    apscheduler = AsyncIOScheduler()

    # 解析时间并添加任务
    def parse_time(time_str: str) -> dict:
        """解析时间字符串"""
        parts = time_str.split(":")
        return {"hour": int(parts[0]), "minute": int(parts[1]) if len(parts) > 1 else 0}

    # 官网采集
    for time_str in scheduler.config.official_times:
        apscheduler.add_job(
            scheduler.run_official_collection,
            "cron",
            **parse_time(time_str),
            id=f"official_{time_str}"
        )

    # 智能搜索
    for time_str in scheduler.config.search_times:
        apscheduler.add_job(
            scheduler.run_smart_search,
            "cron",
            **parse_time(time_str),
            id=f"search_{time_str}"
        )

    # 企业发现
    for time_str in scheduler.config.discovery_times:
        apscheduler.add_job(
            scheduler.run_enterprise_discovery,
            "cron",
            **parse_time(time_str),
            id=f"discovery_{time_str}"
        )

    # 分析流水线 (每6小时)
    apscheduler.add_job(
        scheduler.run_analysis_pipeline,
        "interval",
        hours=scheduler.config.analysis_interval_hours,
        id="analysis_pipeline"
    )

    # 优化建议 (每12小时)
    apscheduler.add_job(
        scheduler.run_optimization_suggestions,
        "interval",
        hours=scheduler.config.optimization_interval_hours,
        id="optimization_suggestions"
    )

    apscheduler.start()
    logger.info("调度器已启动")
    logger.info("  - 官网采集: " + ", ".join(scheduler.config.official_times))
    logger.info("  - 智能搜索: " + ", ".join(scheduler.config.search_times))
    logger.info("  - 企业发现: " + ", ".join(scheduler.config.discovery_times))
    logger.info("  - 分析流水线: 每 %d 小时" % scheduler.config.analysis_interval_hours)
    logger.info("  - 优化建议: 每 %d 小时" % scheduler.config.optimization_interval_hours)
    logger.info("按 Ctrl+C 停止")

    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        apscheduler.shutdown()
        logger.info("调度器已停止")


def main():
    parser = argparse.ArgumentParser(
        description="重构调度器 - 整合AI分析和质量过滤"
    )
    parser.add_argument(
        "command",
        choices=[
            "official", "search", "discovery", "analysis",
            "optimization", "push", "full", "schedule"
        ],
        help="要运行的任务"
    )
    parser.add_argument(
        "--companies",
        nargs="+",
        help="搜索的公司列表"
    )
    parser.add_argument(
        "--keywords",
        nargs="+",
        help="搜索关键词列表"
    )

    args = parser.parse_args()

    if args.command == "schedule":
        asyncio.run(run_schedule())
    else:
        kwargs = {}
        if args.companies:
            kwargs["companies"] = args.companies
        if args.keywords:
            kwargs["keywords"] = args.keywords
        asyncio.run(run_task(args.command, **kwargs))


if __name__ == "__main__":
    main()
