#!/usr/bin/env python3
"""
物流招标信息搜索工具

专门为货代公司设计，搜索包含物流、海运、货运等关键词的招标信息

使用方法：
python scripts/search_logistics_tenders.py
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
from src.processors.logistics_filter import LogisticsKeywordFilter


async def search_logistics_tenders():
    """搜索物流相关招标信息"""
    print("=" * 70)
    print("🚢 物流招标信息搜索工具")
    print("=" * 70)
    print("专为货代公司设计，搜索有物流需求的甲方企业")
    print(f"搜索时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    # 配置采集
    config = CollectionConfig(
        max_concurrent_sources=3,
        request_timeout=30.0,
        enable_enterprise_official=False,  # 企业官网物流信息较少
        enable_bid_platforms=True,         # 专注招标平台
    )

    print("\n【第1步】采集招标信息...")
    print("-" * 70)

    collector = MultiSourceCollector(config)
    all_tenders = await collector.collect()

    if not all_tenders:
        print("\n⚠️ 未采集到任何招标信息")
        return

    print(f"\n✅ 采集完成，共 {len(all_tenders)} 条招标信息")

    # 过滤物流相关
    print("\n【第2步】筛选物流相关招标...")
    print("-" * 70)

    filtered_results = LogisticsKeywordFilter.filter_with_details(all_tenders)

    if not filtered_results:
        print("\n⚠️ 未找到物流相关的招标信息")
        return

    print(f"✅ 筛选完成，找到 {len(filtered_results)} 条物流相关招标信息")
    print(f"   筛选率: {len(filtered_results) / len(all_tenders) * 100:.1f}%")

    # 显示结果
    print("\n" + "=" * 70)
    print("【搜索结果】")
    print("=" * 70)

    # 按相关性分组
    high_relevance = [r for r in filtered_results if r['relevance'] >= 50]
    medium_relevance = [r for r in filtered_results if 30 <= r['relevance'] < 50]
    low_relevance = [r for r in filtered_results if r['relevance'] < 30]

    print(f"\n📊 相关性分布:")
    print(f"   🔥 高度相关 (≥50分): {len(high_relevance)} 条")
    print(f"   ⚡ 中度相关 (30-50分): {len(medium_relevance)} 条")
    print(f"   💡 可能相关 (<30分): {len(low_relevance)} 条")

    # 显示高度相关的招标
    if high_relevance:
        print(f"\n🔥 高度相关招标信息 ({len(high_relevance)} 条):")
        print("-" * 70)

        for i, result in enumerate(high_relevance[:10], 1):
            tender = result['tender']
            print(f"\n{i}. {tender.title}")
            print(f"   相关性: {result['relevance']:.0f}分")
            print(f"   匹配关键词: {result['matched_keywords']}")
            print(f"   来源: {tender.source_type.value}")
            print(f"   时间: {tender.publish_date}")
            print(f"   链接: {tender.source_url}")

        if len(high_relevance) > 10:
            print(f"\n   ... 还有 {len(high_relevance) - 10} 条高度相关招标")

    # 显示中度相关的招标
    if medium_relevance:
        print(f"\n⚡ 中度相关招标信息 ({len(medium_relevance)} 条):")
        print("-" * 70)

        for i, result in enumerate(medium_relevance[:5], 1):
            tender = result['tender']
            print(f"\n{i}. {tender.title}")
            print(f"   相关性: {result['relevance']:.0f}分")
            print(f"   匹配关键词: {result['matched_keywords']}")
            print(f"   链接: {tender.source_url[:80]}...")

        if len(medium_relevance) > 5:
            print(f"\n   ... 还有 {len(medium_relevance) - 5} 条中度相关招标")

    # 显示可能相关的招标
    if low_relevance:
        print(f"\n💡 可能相关的招标信息 ({len(low_relevance)} 条):")
        print("-" * 70)

        for i, result in enumerate(low_relevance[:3], 1):
            tender = result['tender']
            print(f"{i}. {tender.title} ({result['matched_keywords']})")

        if len(low_relevance) > 3:
            print(f"   ... 还有 {len(low_relevance) - 3} 条")

    # 关键词统计
    print("\n" + "=" * 70)
    print("【关键词统计】")
    print("=" * 70)

    keyword_stats = {}
    for result in filtered_results:
        for kw in result['matched_keywords'].split(', '):
            keyword_stats[kw] = keyword_stats.get(kw, 0) + 1

    for kw, count in sorted(keyword_stats.items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"  {kw}: {count}次")

    print("\n" + "=" * 70)
    print("✅ 搜索完成！")
    print("=" * 70)


async def quick_search():
    """快速搜索"""
    print("🚢 正在搜索物流相关招标信息...\n")

    config = CollectionConfig(
        max_concurrent_sources=3,
        enable_enterprise_official=False,
        enable_bid_platforms=True,
    )

    collector = MultiSourceCollector(config)
    all_tenders = await collector.collect()

    # 快速过滤
    filtered = LogisticsKeywordFilter.filter_tenders(all_tenders)

    print(f"\n✅ 找到 {len(filtered)} 条物流相关招标信息\n")

    if filtered:
        print("前10条结果:")
        for i, tender in enumerate(filtered[:10], 1):
            print(f"{i}. {tender.title}")
            print(f"   {tender.source_url}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="搜索物流招标信息")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="快速搜索模式"
    )

    args = parser.parse_args()

    if args.quick:
        asyncio.run(quick_search())
    else:
        asyncio.run(search_logistics_tenders())
