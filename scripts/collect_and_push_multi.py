#!/usr/bin/env python3
"""
多源采集并推送到钉钉

结合企业官网和招标平台，智能采集招标信息并推送到钉钉AI表格

使用方法：
python scripts/collect_and_push_multi.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime

from src.collectors.multi_source_collector import (
    MultiSourceCollector,
    CollectionConfig
)
from src.services.publisher import DingTalkPublisher


async def collect_and_push():
    """采集并推送数据"""
    print("=" * 70)
    print("🚀 多源采集并推送到钉钉")
    print("=" * 70)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # 配置采集参数
    config = CollectionConfig(
        max_concurrent_sources=3,
        request_timeout=30.0,
        enable_enterprise_official=True,
        enable_bid_platforms=True,
        enable_news_sources=False,
    )

    # 创建采集器
    collector = MultiSourceCollector(config)

    # 执行采集
    print("\n【第1步】采集招标信息...")
    print("-" * 70)

    tenders = await collector.collect(
        progress_callback=lambda name, count, status: print(
            f"  📊 {name}: {status} ({count}条)"
        )
    )

    if not tenders:
        print("\n⚠️ 未采集到任何数据，退出")
        return

    print(f"\n✅ 采集完成！共 {len(tenders)} 条招标信息")

    # 推送到钉钉
    print("\n【第2步】推送到钉钉AI表格...")
    print("-" * 70)

    publisher = DingTalkPublisher()

    # 批量推送（每批10条）
    batch_size = 10
    success_count = 0
    failed_count = 0

    for i in range(0, len(tenders), batch_size):
        batch = tenders[i:i + batch_size]
        batch_num = i // batch_size + 1
        total_batches = (len(tenders) + batch_size - 1) // batch_size

        print(f"\n   批次 {batch_num}/{total_batches} ({len(batch)} 条)...")

        result = publisher.publish_tenders_sync(batch)

        if result["success"]:
            success_count += result["count"]
            print(f"   ✅ 成功推送 {result['count']} 条")
        else:
            failed_count += len(batch)
            print(f"   ❌ 推送失败: {result['message']}")

    # 总结
    print("\n" + "=" * 70)
    print("【执行完成】")
    print("=" * 70)
    print(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"\n数据采集:")
    print(f"  总计: {len(tenders)} 条")
    print(f"\n数据推送:")
    print(f"  成功: {success_count} 条")
    print(f"  失败: {failed_count} 条")

    # 显示数据分布
    if tenders:
        print(f"\n行业分布:")
        industry_stats = {}
        for tender in tenders:
            industry = tender.industry.value
            industry_stats[industry] = industry_stats.get(industry, 0) + 1

        for industry, count in sorted(industry_stats.items(), key=lambda x: x[1], reverse=True):
            print(f"  {industry}: {count}条")

    print("=" * 70)


async def collect_only():
    """仅采集不推送"""
    print("=" * 70)
    print("🔍 多源采集（仅查看）")
    print("=" * 70)

    config = CollectionConfig(
        max_concurrent_sources=3,
        enable_enterprise_official=True,
        enable_bid_platforms=True,
    )

    collector = MultiSourceCollector(config)
    tenders = await collector.collect()

    # 显示前10条
    if tenders:
        print(f"\n前10条数据:")
        for i, tender in enumerate(tenders[:10], 1):
            print(f"\n{i}. {tender.title}")
            print(f"   公司: {tender.company_name}")
            print(f"   行业: {tender.industry.value}")
            print(f"   来源: {tender.source_type.value}")
            print(f"   链接: {tender.source_url[:80]}...")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="多源采集并推送")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅采集不推送"
    )

    args = parser.parse_args()

    if args.dry_run:
        asyncio.run(collect_only())
    else:
        asyncio.run(collect_and_push())
