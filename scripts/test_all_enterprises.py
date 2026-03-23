#!/usr/bin/env python3
"""
批量测试所有预配置制造业企业
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from src.collectors.enterprise_official import EnterpriseOfficialCollector, TARGET_ENTERPRISES


async def test_all_enterprises():
    """测试所有预配置企业"""
    print("=" * 70)
    print("🔍 批量测试所有预配置制造业企业")
    print("=" * 70)

    print(f"\n共配置 {len(TARGET_ENTERPRISES)} 家企业")

    # 按行业分组统计
    industry_stats = {}
    for e in TARGET_ENTERPRISES:
        ind = e.industry.value
        industry_stats[ind] = industry_stats.get(ind, 0) + 1

    print(f"\n行业分布:")
    for ind, count in sorted(industry_stats.items(), key=lambda x: x[1], reverse=True):
        print(f"  {ind}: {count} 家")

    print(f"\n企业列表:")
    for i, e in enumerate(TARGET_ENTERPRISES, 1):
        print(f"  {i}. {e.name} ({e.industry.value}) - {e.base_url}")

    print("\n" + "=" * 70)
    print("开始采集...")
    print("=" * 70)

    collector = EnterpriseOfficialCollector(
        enterprises=TARGET_ENTERPRISES,
        delay_seconds=2.0,
        max_pages_per_site=3
    )

    tenders = await collector.collect()

    print("\n" + "=" * 70)
    print("【最终结果】")
    print("=" * 70)
    print(f"总计采集到: {len(tenders)} 条招标信息")

    if tenders:
        print(f"\n按公司统计:")
        company_stats = {}
        for t in tenders:
            company = t.company_name
            company_stats[company] = company_stats.get(company, 0) + 1

        for company, count in sorted(company_stats.items(), key=lambda x: x[1], reverse=True):
            print(f"  {company}: {count} 条")

        print(f"\n前5条数据:")
        for i, tender in enumerate(tenders[:5], 1):
            print(f"\n{i}. {tender.title}")
            print(f"   公司: {tender.company_name}")
            print(f"   行业: {tender.industry.value}")
            print(f"   链接: {tender.source_url}")
    else:
        print("\n❌ 所有企业均未采集到招标信息")
        print("\n💡 可能原因:")
        print("   1. 招标信息需要登录才能查看")
        print("   2. 使用JavaScript动态加载")
        print("   3. 招标信息发布在其他平台")
        print("   4. 需要注册为供应商才能查看")


if __name__ == "__main__":
    asyncio.run(test_all_enterprises())
