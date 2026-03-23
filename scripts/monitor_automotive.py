#!/usr/bin/env python3
"""
快速监控 - 只监控汽车行业（29家）

使用4代理并行模式，预计5-8分钟完成

使用方法：
python scripts/monitor_automotive.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime

from src.collectors.enterprise_official import TARGET_ENTERPRISES, EnterpriseOfficialCollector
from src.collectors.parallel_agents import ParallelAgentDispatcher
from src.processors.logistics_filter import LogisticsKeywordFilter
from src.services.dingtalk_robot import DingTalkRobot


async def monitor_automotive_parallel():
    """并行监控汽车行业"""
    # 筛选汽车企业
    automotive_enterprises = [
        e for e in TARGET_ENTERPRISES
        if e.industry.value == "automotive"
    ]

    print("=" * 70)
    print("🚗 汽车行业快速监控（并行模式）")
    print("=" * 70)
    print(f"企业数量: {len(automotive_enterprises)}")
    print(f"并行代理: 4个")
    print(f"预计耗时: 5-8分钟")
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    print(f"\n监控企业列表:")
    for i, e in enumerate(automotive_enterprises, 1):
        print(f"  {i:2d}. {e.name}")
    print()

    # 清除历史记录（为了看到效果）
    import os
    history_file = "data/monitor/tender_history.json"
    if os.path.exists(history_file):
        backup = history_file + ".backup"
        os.rename(history_file, backup)
        print(f"✅ 历史记录已备份到: {backup}")

    # 使用并行代理调度器
    print("\n开始并行采集...")
    print("-" * 70)

    dispatcher = ParallelAgentDispatcher(
        enterprises=automotive_enterprises,
        num_agents=4,  # 4个并行代理
        delay_seconds=2.0,
        max_pages_per_site=3
    )

    stats = await dispatcher.collect()

    # 分析结果
    print("\n" + "=" * 70)
    print("【监控结果】")
    print("=" * 70)

    # 收集所有招标
    all_tenders = []
    for agent_tenders in stats.per_agent_results.values():
        all_tenders.extend(agent_tenders)

    # 过滤物流相关
    logistics_tenders = []
    for tender in all_tenders:
        matches, keywords = LogisticsKeywordFilter.matches_logistics(tender)
        if matches:
            logistics_tenders.append(tender)

    print(f"总招标数: {len(all_tenders)}条")
    print(f"物流相关: {len(logistics_tenders)}条")
    print(f"总耗时: {stats.total_tenders if hasattr(stats, 'total_tenders') else 0}秒")

    # 显示有招标的企业
    if all_tenders:
        print(f"\n📦 有招标的企业:")
        from collections import defaultdict
        company_tenders = defaultdict(list)
        for tender in all_tenders:
            company_tenders[tender.company_name].append(tender)

        for company, tenders in sorted(company_tenders.items(), key=lambda x: len(x[1]), reverse=True):
            print(f"  {company}: {len(tenders)}条")

    # 显示物流相关招标
    if logistics_tenders:
        print(f"\n🚢 物流相关招标:")
        for i, tender in enumerate(logistics_tenders[:5], 1):
            print(f"\n{i}. {tender.title}")
            print(f"   公司: {tender.company_name}")
            print(f"   关键词: ", end="")
            matches, keywords = LogisticsKeywordFilter.matches_logistics(tender)
            print(keywords if matches else "无")
            print(f"   链接: {tender.source_url[:60]}...")

        if len(logistics_tenders) > 5:
            print(f"\n... 还有 {len(logistics_tenders) - 5} 条")

    # 推送到钉钉
    if logistics_tenders:
        print("\n" + "=" * 70)
        print("【推送到钉钉】")
        print("=" * 70)

        webhook = os.getenv("DINGTALK_ROBOT_WEBHOOK")
        if not webhook:
            webhook = "https://oapi.dingtalk.com/robot/send?access_token=db8efa925e18fb59fa4bd34434eed1de120c024e8bb3f9f5fb0cc8e7a334ed13"

        async with DingTalkRobot(webhook) as robot:
            # 按企业分组推送
            from collections import defaultdict
            by_enterprise = defaultdict(list)

            for tender in logistics_tenders:
                by_enterprise[tender.company_name].append(tender)

            print(f"准备推送 {len(by_enterprise)} 个企业的招标...")

            for enterprise, tenders in by_enterprise.items():
                result = await robot.send_new_tenders(tenders, enterprise)
                if result["success"]:
                    print(f"  ✅ {enterprise}: 推送成功")
                else:
                    print(f"  ❌ {enterprise}: {result['message']}")

    # 总结
    print("\n" + "=" * 70)
    print("【完成】")
    print("=" * 70)
    print(f"完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    asyncio.run(monitor_automotive_parallel())
