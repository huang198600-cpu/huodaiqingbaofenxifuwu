#!/usr/bin/env python
"""采集调度器运行脚本"""
import asyncio
import argparse
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def run_task(task_name: str, companies=None, keywords=None):
    """运行指定任务"""
    from src.orchestrator import orchestrator

    if task_name == "official":
        result = await orchestrator.run_official_collection()
    elif task_name == "search":
        result = await orchestrator.run_smart_search(companies=companies, keywords=keywords)
    elif task_name == "discovery":
        result = await orchestrator.run_enterprise_discovery()
    elif task_name == "full":
        result = await orchestrator.run_full_pipeline()
    else:
        logger.error(f"未知任务: {task_name}")
        return

    logger.info(f"任务 {task_name} 完成: {result}")


async def run_scheduler():
    """运行定时调度器"""
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
    except ImportError:
        logger.error("请安装 apscheduler: pip install apscheduler")
        return

    from src.orchestrator import orchestrator

    scheduler = AsyncIOScheduler()

    # 官网采集：每天 6:00 和 14:00
    scheduler.add_job(
        orchestrator.run_official_collection,
        "cron",
        hour="6,14",
        id="official_collection"
    )

    # 智能搜索：每天 10:00 和 18:00
    scheduler.add_job(
        orchestrator.run_smart_search,
        "cron",
        hour="10,18",
        id="smart_search"
    )

    # 企业发现：每天 22:00
    scheduler.add_job(
        orchestrator.run_enterprise_discovery,
        "cron",
        hour=22,
        id="enterprise_discovery"
    )

    scheduler.start()
    logger.info("调度器已启动，按 Ctrl+C 停止")

    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        scheduler.shutdown()
        logger.info("调度器已停止")


def main():
    parser = argparse.ArgumentParser(description="采集调度器")
    parser.add_argument(
        "command",
        choices=["official", "search", "discovery", "full", "schedule"],
        help="要运行的任务"
    )
    parser.add_argument(
        "--companies",
        nargs="+",
        help="搜索的公司列表（用于 search 任务）"
    )
    parser.add_argument(
        "--keywords",
        nargs="+",
        help="搜索关键词列表（用于 search 任务）"
    )

    args = parser.parse_args()

    if args.command == "schedule":
        asyncio.run(run_scheduler())
    else:
        asyncio.run(run_task(args.command, companies=args.companies, keywords=args.keywords))


if __name__ == "__main__":
    main()
