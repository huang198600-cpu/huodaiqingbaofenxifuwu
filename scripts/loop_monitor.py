#!/usr/bin/env python3
"""
循环监控 - 持续搜索招标信息，直到有10条成功推送到钉钉

使用方法：
python scripts/loop_monitor.py --max-iterations 100
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import argparse
from datetime import datetime, timedelta

from src.collectors.enterprise_official import TARGET_ENTERPRISES
from src.collectors.parallel_agents import ParallelAgentDispatcher
from src.processors.logistics_filter import LogisticsKeywordFilter
from src.services.dingtalk_robot import DingTalkRobot


class LoopMonitor:
    """循环监控器 - 持续搜索直到达成目标"""

    def __init__(
        self,
        target_count: int = 10,
        max_iterations: int = 100,
        webhook_url: str = None
    ):
        """
        初始化循环监控器

        Args:
            target_count: 目标推送数量
            max_iterations: 最大迭代次数
            webhook_url: 钉钉webhook地址
        """
        self.target_count = target_count
        self.max_iterations = max_iterations
        self.webhook_url = webhook_url or os.getenv("DINGTALK_ROBOT_WEBHOOK")

        # 统计信息
        self.iteration = 0
        self.total_collected = 0
        self.total_pushed = 0
        self.start_time = None

        # 历史记录（去重用）
        self.seen_urls = set()
        self.pushed_tenders = set()

    def _is_duplicate(self, tender):
        """检查是否重复"""
        url = tender.source_url
        return url in self.seen_urls or url in self.pushed_tenders

    async def _collect_and_push(self, iteration: int) -> dict:
        """
        执行一次采集和推送

        Returns:
            dict: {collected, pushed, success}
        """
        print(f"\n{'='*70}")
        print(f"🔄 第 {iteration} 次搜索")
        print(f"{'='*70}")
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        # 使用所有企业进行采集
        dispatcher = ParallelAgentDispatcher(
            enterprises=TARGET_ENTERPRISES,
            num_agents=4,
            delay_seconds=2.0,
            max_pages_per_site=2  # 减少页面数加快速度
        )

        print(f"\n📊 正在采集 {len(TARGET_ENTERPRISES)} 家企业...")
        print("-" * 70)

        stats = await dispatcher.collect()

        # 收集所有招标
        all_tenders = []
        for agent_tenders in stats.per_agent_results.values():
            all_tenders.extend(agent_tenders)

        # 去重
        new_tenders = []
        for tender in all_tenders:
            if not self._is_duplicate(tender):
                self.seen_urls.add(tender.source_url)
                new_tenders.append(tender)

        # 过滤物流相关
        logistics_tenders = []
        for tender in new_tenders:
            matches, keywords = LogisticsKeywordFilter.matches_logistics(tender)
            if matches:
                logistics_tenders.append(tender)

        print(f"\n📊 本次采集:")
        print(f"  总招标数: {len(all_tenders)}")
        print(f"  新发现: {len(new_tenders)}")
        print(f"  物流相关: {len(logistics_tenders)}")

        # 推送到钉钉
        pushed_count = 0
        if logistics_tenders:
            print(f"\n📤 正在推送到钉钉...")
            print("-" * 70)

            async with DingTalkRobot(self.webhook_url) as robot:
                # 按企业分组推送
                from collections import defaultdict
                by_enterprise = defaultdict(list)

                for tender in logistics_tenders:
                    by_enterprise[tender.company_name].append(tender)

                for enterprise, tenders in by_enterprise.items():
                    result = await robot.send_new_tenders(tenders, enterprise)

                    if result["success"]:
                        for tender in tenders:
                            self.pushed_tenders.add(tender.source_url)
                        pushed_count += len(tenders)
                        print(f"  ✅ {enterprise}: 推送 {len(tenders)} 条")
                    else:
                        print(f"  ❌ {enterprise}: {result['message']}")

        # 更新统计
        self.total_collected += len(all_tenders)
        self.total_pushed += pushed_count

        # 计算进度
        progress = (self.total_pushed / self.target_count) * 100

        print(f"\n📈 累计统计:")
        print(f"  迭代次数: {iteration}/{self.max_iterations}")
        print(f"  累计采集: {self.total_collected} 条")
        print(f"  成功推送: {self.total_pushed}/{self.target_count} 条")
        print(f"  完成度: {progress:.1f}%")

        # 检查是否完成
        is_complete = self.total_pushed >= self.target_count

        return {
            "collected": len(all_tenders),
            "pushed": pushed_count,
            "success": is_complete
        }

    async def run(self):
        """运行循环监控"""
        self.start_time = datetime.now()

        print("=" * 70)
        print("🔄 招标信息循环监控系统")
        print("=" * 70)
        print(f"目标推送: {self.target_count} 条")
        print(f"最大迭代: {self.max_iterations} 次")
        print(f"开始时间: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 70)

        # 计算预计完成时间
        avg_time = 180  # 假设每次3分钟
        estimated_time = avg_time * self.target_count
        print(f"\n⏱️  预计时间: {estimated_time / 60:.1f} 分钟（基于平均3分钟/次）")

        # 循环执行
        for i in range(1, self.max_iterations + 1):
            self.iteration = i

            try:
                result = await self._collect_and_push(i)

                if result["success"]:
                    # 达成目标
                    self._print_summary()
                    return True

                # 检查是否应该继续
                if i < self.max_iterations:
                    print(f"\n⏳ 等待 30 秒后继续...")
                    await asyncio.sleep(30)

            except Exception as e:
                print(f"\n❌ 第 {i} 次执行失败: {e}")
                import traceback
                traceback.print_exc()

        # 未达成目标
        print("\n" + "=" * 70)
        print("⚠️  未达成目标")
        print("=" * 70)
        print(f"最大迭代次数: {self.max_iterations}")
        print(f"实际推送: {self.total_pushed}/{self.target_count}")
        print(f"完成度: {(self.total_pushed / self.target_count) * 100:.1f}%")

        return False

    def _print_summary(self):
        """打印完成摘要"""
        end_time = datetime.now()
        duration = end_time - self.start_time

        print("\n" + "=" * 70)
        print("🎉 目标达成！")
        print("=" * 70)
        print(f"成功推送: {self.total_pushed} 条招标信息")
        print(f"迭代次数: {self.iteration}")
        print(f"总耗时: {duration}")
        print(f"平均每次: {duration.total_seconds() / self.iteration / 60:.1f} 分钟")
        print(f"完成时间: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 70)


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="循环监控招标信息")
    parser.add_argument(
        "--target",
        type=int,
        default=10,
        help="目标推送数量（默认10）"
    )
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=100,
        help="最大迭代次数（默认100）"
    )
    parser.add_argument(
        "--webhook",
        default="https://oapi.dingtalk.com/robot/send?access_token=db8efa925e18fb59fa4bd34434eed1de120c024e8bb3f9f5fb0cc8e7a334ed13",
        help="钉钉webhook地址"
    )

    args = parser.parse_args()

    # 创建监控器
    monitor = LoopMonitor(
        target_count=args.target,
        max_iterations=args.max_iterations,
        webhook_url=args.webhook
    )

    # 运行监控
    success = await monitor.run()

    # 设置完成承诺
    if success:
        print("\n<promise>可用</promise>")

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())
