#!/usr/bin/env python3
"""
测试并行代理调度器

使用多个并发代理同时采集多个企业官网的招标信息

使用方法：
python scripts/test_parallel_agents.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from src.collectors.parallel_agents import (
    ParallelAgentDispatcher,
    collect_with_parallel_agents
)
from src.collectors.enterprise_official import TARGET_ENTERPRISES


async def test_parallel_agents():
    """测试并行代理调度器"""
    print("=" * 70)
    print("🧪 测试并行代理调度器")
    print("=" * 70)

    # 测试配置
    num_agents = 4  # 并发代理数量
    delay_seconds = 2.0
    max_pages_per_site = 3

    print(f"\n配置:")
    print(f"  并发代理数: {num_agents}")
    print(f"  请求间隔: {delay_seconds}秒")
    print(f"  每站点最大页面数: {max_pages_per_site}")
    print(f"  总企业数: {len(TARGET_ENTERPRISES)}")

    print("\n企业列表:")
    for i, e in enumerate(TARGET_ENTERPRISES, 1):
        print(f"  {i}. {e.name} ({e.industry.value})")

    # 使用并行代理调度器
    dispatcher = ParallelAgentDispatcher(
        enterprises=TARGET_ENTERPRISES,
        num_agents=num_agents,
        delay_seconds=delay_seconds,
        max_pages_per_site=max_pages_per_site,
        progress_callback=lambda agent_id, count, status: print(
            f"  📊 Agent-{agent_id}: {status} ({count} 条)"
        )
    )

    stats = await dispatcher.collect()

    # 详细结果
    print("\n" + "=" * 70)
    print("【详细数据】")
    print("=" * 70)

    if stats.total_tenders > 0:
        # 按企业分组显示
        all_tenders = []
        for tenders in stats.per_agent_results.values():
            all_tenders.extend(tenders)

        # 按公司分组
        company_tenders = {}
        for tender in all_tenders:
            company = tender.company_name
            if company not in company_tenders:
                company_tenders[company] = []
            company_tenders[company].append(tender)

        # 显示每个企业的数据
        for company, tenders in sorted(company_tenders.items()):
            print(f"\n📦 {company} ({len(tenders)} 条)")
            for i, tender in enumerate(tenders[:3], 1):  # 只显示前3条
                print(f"  {i}. {tender.title}")
                print(f"     发布时间: {tender.publish_date}")
                print(f"     来源: {tender.source_url[:80]}...")
            if len(tenders) > 3:
                print(f"  ... 还有 {len(tenders) - 3} 条")

    else:
        print("\n❌ 未采集到任何招标信息")
        print("\n💡 分析:")
        print("   大多数制造企业不会在官网主页公开招标信息")
        print("   招标信息通常发布在:")
        print("   1. 专业招标平台（采招网、千里马等）")
        print("   2. SRM供应商系统（需要登录）")
        print("   3. 邮件/微信推送（需要注册为供应商）")

    # 性能分析
    print("\n" + "=" * 70)
    print("【性能分析】")
    print("=" * 70)

    # 计算理论串行时间
    theoretical_serial_time = len(TARGET_ENTERPRISES) * delay_seconds * max_pages_per_site

    # 计算实际并发时间（从stats中获取）
    # 由于我们没有在stats中记录总耗时，这里估算
    actual_parallel_time = theoretical_serial_time / num_agents

    print(f"理论串行耗时: {theoretical_serial_time:.1f}秒")
    print(f"预计并发耗时: {actual_parallel_time:.1f}秒")
    print(f"理论加速比: {num_agents}x")

    print("\n" + "=" * 70)


async def test_simple_usage():
    """测试简单用法"""
    print("\n" + "=" * 70)
    print("🧪 测试简单用法")
    print("=" * 70)

    # 使用便捷函数
    tenders = await collect_with_parallel_agents(
        num_agents=4,
        delay_seconds=2.0,
        max_pages_per_site=3
    )

    print(f"\n✅ 采集完成，共 {len(tenders)} 条数据")


if __name__ == "__main__":
    # 选择测试模式
    print("请选择测试模式:")
    print("1. 完整测试（详细输出）")
    print("2. 简单测试（简洁输出）")

    choice = input("请输入选项 (1/2，默认1): ").strip() or "1"

    if choice == "2":
        asyncio.run(test_simple_usage())
    else:
        asyncio.run(test_parallel_agents())
