#!/usr/bin/env python3
"""
测试企业官网采集器 - 直接运行版本
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from src.collectors.enterprise_official import EnterpriseOfficialCollector, TARGET_ENTERPRISES


async def test_single_enterprise():
    """测试单个企业采集"""
    print("=" * 70)
    print("🧪 测试企业官网采集器")
    print("=" * 70)

    # 只测试比亚迪（第一个企业）
    test_enterprises = [TARGET_ENTERPRISES[0]]

    print(f"\n测试企业: {test_enterprises[0].name}")
    print(f"官网: {test_enterprises[0].base_url}")
    print(f"行业: {test_enterprises[0].industry.value}")

    collector = EnterpriseOfficialCollector(
        enterprises=test_enterprises,
        delay_seconds=2.0,
        max_pages_per_site=3
    )

    print("\n开始采集...")
    tenders = await collector.collect()

    print(f"\n" + "=" * 70)
    print(f"【采集结果】")
    print("=" * 70)
    print(f"总计: {len(tenders)} 条")

    if tenders:
        print(f"\n前5条数据:")
        for i, tender in enumerate(tenders[:5], 1):
            print(f"\n{i}. {tender.title}")
            print(f"   公司: {tender.company_name}")
            print(f"   行业: {tender.industry.value}")
            print(f"   时间: {tender.publish_date}")
            print(f"   链接: {tender.source_url}")
    else:
        print("未采集到数据")


if __name__ == "__main__":
    asyncio.run(test_single_enterprise())
