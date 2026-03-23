"""
并行代理调度器 - 同时搜索多个企业官网的招标信息

这个模块实现了一个并行代理系统，可以同时调度多个采集任务，
每个agent负责一个或多个企业的招标信息搜索。

使用场景：
- 快速扫描多个企业官网
- 分布式采集，提高效率
- 故障隔离，单个失败不影响其他任务
"""
import asyncio
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
import logging

from .enterprise_official import EnterpriseOfficialCollector, EnterpriseConfig, TARGET_ENTERPRISES
from src.models.tender import TenderInfo

logger = logging.getLogger(__name__)


@dataclass
class AgentTask:
    """代理任务"""
    agent_id: int
    enterprises: List[EnterpriseConfig]
    status: str = "pending"  # pending, running, completed, failed
    result_count: int = 0
    error_message: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


@dataclass
class CollectionStats:
    """采集统计"""
    total_agents: int
    completed_agents: int
    total_enterprises: int
    successful_enterprises: int
    total_tenders: int
    failed_agents: List[Dict[str, Any]] = field(default_factory=list)
    per_agent_results: Dict[int, List[TenderInfo]] = field(default_factory=dict)


class ParallelAgentDispatcher:
    """
    并行代理调度器

    功能：
    - 将企业列表分配给多个代理
    - 并发执行采集任务
    - 实时统计和进度报告
    - 故障隔离和重试机制
    """

    def __init__(
        self,
        enterprises: List[EnterpriseConfig],
        num_agents: int = 4,
        delay_seconds: float = 2.0,
        max_pages_per_site: int = 5,
        progress_callback: Optional[Callable[[int, int, str], None]] = None
    ):
        """
        初始化并行代理调度器

        Args:
            enterprises: 要采集的企业列表
            num_agents: 并发代理数量
            delay_seconds: 请求间隔（秒）
            max_pages_per_site: 每个站点最多页面数
            progress_callback: 进度回调函数(agent_id, completed_count, status)
        """
        self.enterprises = enterprises
        self.num_agents = num_agents
        self.delay_seconds = delay_seconds
        self.max_pages_per_site = max_pages_per_site
        self.progress_callback = progress_callback

        # 计算每个agent负责的企业数量
        self.enterprises_per_agent = max(1, len(enterprises) // num_agents)

    def _distribute_tasks(self) -> List[AgentTask]:
        """将企业分配给不同的代理"""
        tasks = []
        for i in range(self.num_agents):
            start_idx = i * self.enterprises_per_agent
            end_idx = start_idx + self.enterprises_per_agent if i < self.num_agents - 1 else len(self.enterprises)

            agent_enterprises = self.enterprises[start_idx:end_idx]
            if agent_enterprises:
                tasks.append(AgentTask(
                    agent_id=i + 1,
                    enterprises=agent_enterprises
                ))

        return tasks

    async def _agent_worker(
        self,
        task: AgentTask,
        semaphore: asyncio.Semaphore
    ) -> List[TenderInfo]:
        """
        代理工作协程

        每个代理负责采集分配给它的企业列表
        """
        async with semaphore:
            task.status = "running"
            task.start_time = datetime.now()

            enterprise_names = ", ".join([e.name for e in task.enterprises])
            logger.info(f"🤖 Agent-{task.agent_id} 开始采集: {enterprise_names}")

            if self.progress_callback:
                self.progress_callback(task.agent_id, 0, "started")

            try:
                # 创建采集器
                collector = EnterpriseOfficialCollector(
                    enterprises=task.enterprises,
                    delay_seconds=self.delay_seconds,
                    max_pages_per_site=self.max_pages_per_site
                )

                # 执行采集
                tenders = await collector.collect()

                task.result_count = len(tenders)
                task.status = "completed"
                task.end_time = datetime.now()

                duration = (task.end_time - task.start_time).total_seconds()

                logger.info(
                    f"✅ Agent-{task.agent_id} 完成: "
                    f"采集到 {len(tenders)} 条数据, "
                    f"耗时 {duration:.1f}秒"
                )

                if self.progress_callback:
                    self.progress_callback(task.agent_id, len(tenders), "completed")

                return tenders

            except Exception as e:
                task.status = "failed"
                task.error_message = str(e)
                task.end_time = datetime.now()

                logger.error(f"❌ Agent-{task.agent_id} 失败: {e}")

                if self.progress_callback:
                    self.progress_callback(task.agent_id, 0, "failed")

                return []

    async def collect(self) -> CollectionStats:
        """
        并发执行所有采集任务

        Returns:
            CollectionStats: 采集统计信息
        """
        print("=" * 70)
        print("🚀 并行代理调度器启动")
        print("=" * 70)
        print(f"总企业数: {len(self.enterprises)}")
        print(f"代理数量: {self.num_agents}")
        print(f"每代理企业数: {self.enterprises_per_agent}")
        print("=" * 70)

        # 分配任务
        tasks = self._distribute_tasks()
        print(f"\n已创建 {len(tasks)} 个采集任务\n")

        # 创建信号量控制并发数
        semaphore = asyncio.Semaphore(self.num_agents)

        # 并发执行所有任务
        all_tenders = []
        agent_results = {}

        start_time = datetime.now()

        # 创建任务列表
        coroutines = [
            self._agent_worker(task, semaphore)
            for task in tasks
        ]

        # 使用asyncio.gather并发执行
        results = await asyncio.gather(*coroutines, return_exceptions=True)

        # 收集结果
        failed_agents = []
        successful_count = 0

        for i, (task, result) in enumerate(zip(tasks, results)):
            if isinstance(result, Exception):
                failed_agents.append({
                    "agent_id": task.agent_id,
                    "enterprises": [e.name for e in task.enterprises],
                    "error": str(result)
                })
            elif result is not None:
                agent_results[task.agent_id] = result
                all_tenders.extend(result)
                if result:
                    successful_count += 1

        end_time = datetime.now()
        total_duration = (end_time - start_time).total_seconds()

        # 创建统计信息
        stats = CollectionStats(
            total_agents=len(tasks),
            completed_agents=sum(1 for t in tasks if t.status == "completed"),
            total_enterprises=len(self.enterprises),
            successful_enterprises=successful_count,
            total_tenders=len(all_tenders),
            failed_agents=failed_agents,
            per_agent_results=agent_results
        )

        # 打印统计结果
        self._print_stats(stats, total_duration)

        return stats

    def _print_stats(self, stats: CollectionStats, duration: float):
        """打印统计信息"""
        print("\n" + "=" * 70)
        print("【采集完成】")
        print("=" * 70)
        print(f"总耗时: {duration:.1f}秒")
        print(f"代理数量: {stats.total_agents}")
        print(f"完成代理: {stats.completed_agents}")
        print(f"总企业数: {stats.total_enterprises}")
        print(f"成功企业: {stats.successful_enterprises}")
        print(f"总采集数: {stats.total_tenders}条")
        print(f"平均速度: {stats.total_tenders / max(duration, 1):.2f}条/秒")

        if stats.per_agent_results:
            print(f"\n各代理采集结果:")
            for agent_id, tenders in sorted(stats.per_agent_results.items()):
                if tenders:
                    print(f"  Agent-{agent_id}: {len(tenders)} 条")
                    # 显示该agent采集的企业
                    for task in self._distribute_tasks():
                        if task.agent_id == agent_id:
                            print(f"    企业: {', '.join([e.name for e in task.enterprises])}")
                            break

        if stats.failed_agents:
            print(f"\n失败的代理:")
            for failed in stats.failed_agents:
                print(f"  Agent-{failed['agent_id']}: {failed['enterprises']}")
                print(f"    错误: {failed['error']}")

        if stats.total_tenders > 0:
            print(f"\n数据分布:")
            company_stats = {}
            # 从所有agent的结果中统计
            for tenders in stats.per_agent_results.values():
                for tender in tenders:
                    company = tender.company_name
                    company_stats[company] = company_stats.get(company, 0) + 1

            for company, count in sorted(company_stats.items(), key=lambda x: x[1], reverse=True):
                print(f"  {company}: {count}条")

        print("=" * 70)


# 便捷函数
async def collect_with_parallel_agents(
    num_agents: int = 4,
    delay_seconds: float = 2.0,
    max_pages_per_site: int = 5,
    enterprises: Optional[List[EnterpriseConfig]] = None
) -> List[TenderInfo]:
    """
    使用并行代理采集数据

    Args:
        num_agents: 并发代理数量
        delay_seconds: 请求间隔（秒）
        max_pages_per_site: 每个站点最多页面数
        enterprises: 要采集的企业列表（默认使用TARGET_ENTERPRISES）

    Returns:
        List[TenderInfo]: 采集到的所有招标信息
    """
    if enterprises is None:
        enterprises = TARGET_ENTERPRISES

    dispatcher = ParallelAgentDispatcher(
        enterprises=enterprises,
        num_agents=num_agents,
        delay_seconds=delay_seconds,
        max_pages_per_site=max_pages_per_site
    )

    stats = await dispatcher.collect()

    # 合并所有结果
    all_tenders = []
    for tenders in stats.per_agent_results.values():
        all_tenders.extend(tenders)

    return all_tenders
