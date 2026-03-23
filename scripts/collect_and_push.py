#!/usr/bin/env python3
"""
采集企业官网招标信息并推送到钉钉AI表格

使用方法：
python scripts/collect_and_push.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from src.collectors.enterprise_official import EnterpriseOfficialCollector, TARGET_ENTERPRISES
from src.services.publisher import DingTalkPublisher


async def collect_and_push():
    """采集并推送数据"""
    print("=" * 70)
    print("🚀 采集企业官网招标信息并推送到钉钉")
    print("=" * 70)

    # 1. 采集数据
    print("\n【1/2】正在采集...")
    collector = EnterpriseOfficialCollector(
        enterprises=TARGET_ENTERPRISES,
        delay_seconds=2.0,
        max_pages_per_site=5
    )

    tenders = await collector.collect()

    if not tenders:
        print("⚠️  未采集到任何数据")
        return

    print(f"✅ 采集到 {len(tenders)} 条招标信息")

    # 2. 推送到钉钉
    print("\n【2/2】正在推送到钉钉AI表格...")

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
    print("【推送完成】")
    print("=" * 70)
    print(f"总计: {len(tenders)} 条")
    print(f"成功: {success_count} 条")
    print(f"失败: {failed_count} 条")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(collect_and_push())
