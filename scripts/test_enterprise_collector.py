#!/usr/bin/env python3
"""
测试企业官网采集器

使用方法：
python scripts/test_enterprise_collector.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from src.collectors.enterprise_official import EnterpriseOfficialCollector, EnterpriseConfig, TARGET_ENTERPRISES
from src.models.tender import IndustryType


async def test_single_enterprise():
    """测试单个企业采集"""
    print("=" * 70)
    print("🧪 单个企业采集测试")
    print("=" * 70)

    # 只测试比亚迪
    test_config = EnterpriseConfig(
        name="比亚迪",
        base_url="https://www.byd.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    )

    collector = EnterpriseOfficialCollector(
        enterprises=[test_config],
        delay_seconds=2.0,
        max_pages_per_site=3
    )

    tenders = await collector.collect()

    print(f"\n=== 采集结果 ===")
    print(f"总计: {len(tenders)} 条")

    for i, tender in enumerate(tenders[:10], 1):
        print(f"\n{i}. {tender.title}")
        print(f"   公司: {tender.company_name}")
        print(f"   行业: {tender.industry.value}")
        print(f"   时间: {tender.publish_date}")
        print(f"   链接: {tender.source_url}")

    return tenders


async def test_multiple_enterprises():
    """测试多个企业采集"""
    print("\n" + "=" * 70)
    print("🧪 多个企业采集测试")
    print("=" * 70)

    # 测试前5个企业
    test_enterprises = TARGET_ENTERPRISES[:5]

    collector = EnterpriseOfficialCollector(
        enterprises=test_enterprises,
        delay_seconds=2.0,
        max_pages_per_site=3
    )

    tenders = await collector.collect()

    print(f"\n=== 采集结果统计 ===")
    print(f"总计: {len(tenders)} 条")

    # 按公司统计
    company_stats = {}
    for tender in tenders:
        company = tender.company_name
        company_stats[company] = company_stats.get(company, 0) + 1

    print(f"\n按公司统计:")
    for company, count in sorted(company_stats.items(), key=lambda x: x[1], reverse=True):
        print(f"  {company}: {count} 条")

    return tenders


async def test_discovery_only():
    """仅测试招标板块发现功能"""
    print("\n" + "=" * 70)
    print("🧪 招标板块发现测试")
    print("=" * 70)

    import httpx
    from src.collectors.enterprise_official import TARGET_ENTERPRISES

    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; TenderBot/1.0)",
    }

    async with httpx.AsyncClient(timeout=30.0, headers=headers, follow_redirects=True) as client:
        for enterprise in TARGET_ENTERPRISES[:5]:
            print(f"\n检测: {enterprise.name}")
            print(f"官网: {enterprise.base_url}")

            # 检查 robots.txt
            robots_url = f"{enterprise.base_url}/robots.txt"
            try:
                response = await client.get(robots_url, timeout=5.0)
                if response.status_code == 200:
                    print(f"  ✅ robots.txt 存在")
                else:
                    print(f"  ⚠️  robots.txt 不存在")
            except:
                print(f"  ⚠️  无法访问 robots.txt")

            # 尝试常见路径
            found_paths = []
            for path in enterprise.tender_paths[:3]:  # 只测试前3个
                url = f"{enterprise.base_url}{path}"
                try:
                    response = await client.head(url, timeout=5.0)
                    if response.status_code == 200:
                        found_paths.append(url)
                        print(f"  ✅ 发现: {url}")
                except:
                    pass

            if not found_paths:
                print(f"  ❌ 未发现招标板块")


async def main():
    """主函数"""
    print("\n请选择测试模式:")
    print("1. 单个企业采集测试（推荐先运行此测试）")
    print("2. 多个企业采集测试")
    print("3. 仅测试招标板块发现")
    print("4. 退出")

    choice = input("\n请输入选项 (1-4): ").strip()

    if choice == "1":
        await test_single_enterprise()
    elif choice == "2":
        await test_multiple_enterprises()
    elif choice == "3":
        await test_discovery_only()
    else:
        print("退出测试")


if __name__ == "__main__":
    asyncio.run(main())
