#!/usr/bin/env python3
"""
企业定向监控脚本

专门监控有出口需求的大型制造企业，及时发现物流/货运相关招标信息

使用方法：
# 完整监控
python scripts/monitor_customers.py

# 快速监控
python scripts/monitor_customers.py --quick

# 推送到钉钉
python scripts/monitor_customers.py --push
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime

from src.collectors.enterprise_monitor import (
    EnterpriseMonitor,
    TARGET_CUSTOMERS,
    monitor_target_customers,
    quick_monitor
)
from src.services.publisher import DingTalkPublisher


async def full_monitor():
    """完整监控"""
    monitor = EnterpriseMonitor()
    results = await monitor.monitor_all(max_pages=3)

    # 保存新发现的招标信息
    new_tenders = []
    for result in results:
        new_tenders.extend(result.new_tenders)

    if new_tenders:
        print(f"\n🎉 本次发现 {len(new_tenders)} 条新的物流招标！")
        print("建议尽快联系，争取商机。")

    return results


async def quick_monitor_mode():
    """快速监控模式"""
    print("🚀 快速监控模式")
    print("-" * 70)

    new_tenders = await quick_monitor()

    if new_tenders:
        print(f"\n✨ 发现 {len(new_tenders)} 条新物流招标")
        for i, tender in enumerate(new_tenders, 1):
            print(f"{i}. {tender.title}")
            print(f"   {tender.source_url}")
    else:
        print("\n⏳ 暂无新发现")


async def monitor_and_push():
    """监控并推送到钉钉"""
    print("🚀 监控并推送到钉钉")
    print("-" * 70)

    monitor = EnterpriseMonitor()
    results = await monitor.monitor_all(max_pages=3)

    # 收集新发现的物流招标
    new_tenders = []
    for result in results:
        new_tenders.extend(result.new_tenders)

    if not new_tenders:
        print("\n⏳ 暂无新发现，无需推送")
        return

    # 推送到钉钉
    print(f"\n【推送】正在推送 {len(new_tenders)} 条新招标到钉钉...")

    publisher = DingTalkPublisher()
    result = publisher.publish_tenders_sync(new_tenders)

    if result["success"]:
        print(f"✅ 成功推送 {result['count']} 条")
    else:
        print(f"❌ 推送失败: {result['message']}")


async def show_customers():
    """显示监控的企业列表"""
    from src.collectors.enterprise_monitor import TARGET_CUSTOMERS, CUSTOMER_DESCRIPTIONS

    print("=" * 70)
    print("📋 监控的企业列表")
    print("=" * 70)

    # 按行业分组
    from collections import defaultdict
    by_industry = defaultdict(list)

    for customer in TARGET_CUSTOMERS:
        by_industry[customer.industry.value].append(customer)

    for industry, customers in sorted(by_industry.items()):
        print(f"\n【{industry}】 ({len(customers)} 家)")
        print("-" * 70)

        for customer in customers:
            print(f"\n🏢 {customer.name}")
            print(f"   官网: {customer.base_url}")
            description = CUSTOMER_DESCRIPTIONS.get(customer.name, "")
            if description:
                print(f"   说明: {description}")

    print("\n" + "=" * 70)
    print(f"总计: {len(TARGET_CUSTOMERS)} 家企业")
    print("=" * 70)


async def export_results():
    """导出监控结果"""
    monitor = EnterpriseMonitor()
    results = await monitor.monitor_all(max_pages=3)

    # 导出为JSON
    export_data = {
        "export_time": datetime.now().isoformat(),
        "total_enterprises": len(results),
        "total_logistics_tenders": sum(r.logistics_tenders for r in results),
        "new_tenders": sum(len(r.new_tenders) for r in results),
        "results": []
    }

    for result in results:
        export_data["results"].append({
            "enterprise": result.enterprise_name,
            "total_tenders": result.total_tenders,
            "logistics_tenders": result.logistics_tenders,
            "new_tenders": [
                {
                    "title": t.title,
                    "url": t.source_url,
                    "publish_date": t.publish_date.isoformat()
                }
                for t in result.new_tenders
            ],
            "status": result.status,
            "last_check": result.last_check.isoformat()
        })

    import json
    output_file = f"data/monitor/export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    import os
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 结果已导出到: {output_file}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="企业定向监控系统 - 专为货代公司设计",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python scripts/monitor_customers.py              # 完整监控
  python scripts/monitor_customers.py --quick      # 快速监控
  python scripts/monitor_customers.py --push       # 监控并推送到钉钉
  python scripts/monitor_customers.py --list       # 显示监控企业列表
  python scripts/monitor_customers.py --export     # 导出监控结果
        """
    )

    parser.add_argument(
        "--quick",
        action="store_true",
        help="快速监控模式"
    )
    parser.add_argument(
        "--push",
        action="store_true",
        help="监控并推送到钉钉"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="显示监控的企业列表"
    )
    parser.add_argument(
        "--export",
        action="store_true",
        help="导出监控结果到JSON文件"
    )

    args = parser.parse_args()

    if args.list:
        asyncio.run(show_customers())
    elif args.quick:
        asyncio.run(quick_monitor_mode())
    elif args.push:
        asyncio.run(monitor_and_push())
    elif args.export:
        asyncio.run(export_results())
    else:
        asyncio.run(full_monitor())
