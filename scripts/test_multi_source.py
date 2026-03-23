#!/usr/bin/env python3
"""
测试多源智能采集系统

同时从多个数据源采集招标信息，自动去重和合并

使用方法：
python scripts/test_multi_source.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from src.collectors.multi_source_collector import (
    MultiSourceCollector,
    CollectionConfig,
    collect_all_sources
)


async def test_multi_source():
    """测试多源采集"""
    print("=" * 70)
    print("🧪 测试多源智能采集系统")
    print("=" * 70)

    # 配置采集参数
    config = CollectionConfig(
        max_concurrent_sources=3,
        request_timeout=30.0,
        enable_enterprise_official=True,
        enable_bid_platforms=True,
        enable_news_sources=False,
        # 可以指定要采集的企业
        # enterprises=None  # 使用默认企业列表
    )

    print(f"\n采集配置:")
    print(f"  最大并发数: {config.max_concurrent_sources}")
    print(f"  请求超时: {config.request_timeout}秒")
    print(f"  企业官网: {'启用' if config.enable_enterprise_official else '禁用'}")
    print(f"  招标平台: {'启用' if config.enable_bid_platforms else '禁用'}")

    # 创建采集器
    collector = MultiSourceCollector(config)

    # 执行采集
    tenders = await collector.collect(
        progress_callback=lambda name, count, status: print(
            f"  📊 {name}: {status} ({count}条)"
        )
    )

    # 显示结果
    print("\n" + "=" * 70)
    print("【采集结果详情】")
    print("=" * 70)

    if tenders:
        print(f"\n✅ 共采集到 {len(tenders)} 条招标信息（已去重）\n")

        # 按公司分组
        company_tenders = {}
        for tender in tenders:
            company = tender.company_name
            if company not in company_tenders:
                company_tenders[company] = []
            company_tenders[company].append(tender)

        # 显示每个公司的前几条
        for company, company_tender_list in sorted(
            company_tenders.items(),
            key=lambda x: len(x[1]),
            reverse=True
        ):
            print(f"\n📦 {company} ({len(company_tender_list)} 条)")

            for i, tender in enumerate(company_tender_list[:3], 1):
                print(f"  {i}. {tender.title}")
                print(f"     行业: {tender.industry.value}")
                print(f"     时间: {tender.publish_date}")
                print(f"     来源: {tender.source_type.value}")

                if len(company_tender_list) > 3:
                    print(f"  ... 还有 {len(company_tender_list) - 3} 条")

    else:
        print("\n⚠️ 未采集到任何招标信息")
        print("\n💡 可能原因:")
        print("   1. 企业官网不公开招标信息")
        print("   2. 招标平台需要JavaScript渲染")
        print("   3. 网络连接问题")
        print("   4. 目标网站反爬虫机制")

    print("\n" + "=" * 70)


async def test_simple():
    """简单测试"""
    print("🚀 开始多源采集...\n")

    tenders = await collect_all_sources(
        max_concurrent=3,
        progress_callback=lambda name, count, status: print(
            f"  {name}: {status} - {count}条"
        )
    )

    print(f"\n✅ 完成！共采集到 {len(tenders)} 条招标信息")


async def test_comparison():
    """对比测试：单源 vs 多源"""
    print("=" * 70)
    print("🧪 对比测试：单源 vs 多源")
    print("=" * 70)

    # 测试1：仅企业官网
    print("\n【测试1】仅企业官网采集")
    print("-" * 70)

    config1 = CollectionConfig(
        enable_enterprise_official=True,
        enable_bid_platforms=False
    )

    collector1 = MultiSourceCollector(config1)
    tenders1 = await collector1.collect()

    # 测试2：多源采集
    print("\n【测试2】多源采集")
    print("-" * 70)

    config2 = CollectionConfig(
        enable_enterprise_official=True,
        enable_bid_platforms=True
    )

    collector2 = MultiSourceCollector(config2)
    tenders2 = await collector2.collect()

    # 对比结果
    print("\n" + "=" * 70)
    print("【对比结果】")
    print("=" * 70)
    print(f"单源采集（企业官网）: {len(tenders1)}条")
    print(f"多源采集（官网+平台）: {len(tenders2)}条")
    print(f"增量: {len(tenders2) - len(tenders1)}条")
    print("=" * 70)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="测试多源采集系统")
    parser.add_argument(
        "--mode",
        choices=["full", "simple", "compare"],
        default="full",
        help="测试模式: full=完整测试, simple=简单测试, compare=对比测试"
    )

    args = parser.parse_args()

    if args.mode == "simple":
        asyncio.run(test_simple())
    elif args.mode == "compare":
        asyncio.run(test_comparison())
    else:
        asyncio.run(test_multi_source())
