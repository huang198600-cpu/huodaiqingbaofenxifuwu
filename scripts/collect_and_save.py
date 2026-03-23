#!/usr/bin/env python3
"""
采集企业官网招标信息并保存到数据库

使用方法：
python scripts/collect_and_save.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.models.tender import TenderInfo, IndustryType
from src.collectors.enterprise_official import EnterpriseOfficialCollector, TARGET_ENTERPRISES
from src.processors.deduplication import DeduplicationProcessor


async def collect_and_save():
    """采集并保存数据"""
    print("=" * 70)
    print("🚀 开始采集企业官网招标信息")
    print("=" * 70)

    # 1. 采集数据
    print("\n【1/3】正在采集...")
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

    # 2. 去重
    print("\n【2/3】正在去重...")
    deduplicator = DeduplicationProcessor()

    async with AsyncSessionLocal() as session:
        # 获取现有数据的 URL
        result = await session.execute(
            select(TenderTable.source_url)
        )
        existing_urls = {row[0] for row in result.all()}

        # 过滤重复数据
        new_tenders = []
        for tender in tenders:
            if not deduplicator.is_duplicate(tender, existing_urls):
                new_tenders.append(tender)

    print(f"✅ 去重后剩余 {len(new_tenders)} 条新数据")

    if not new_tenders:
        print("⚠️  没有新数据需要保存")
        return

    # 3. 保存到数据库
    print("\n【3/3】正在保存到数据库...")
    saved_count = 0

    async with AsyncSessionLocal() as session:
        for tender in new_tenders:
            try:
                db_tender = TenderTable(
                    title=tender.title,
                    company_name=tender.company_name,
                    industry=tender.industry.value,
                    source_type=tender.source_type.value,
                    source_url=tender.source_url,
                    publish_date=tender.publish_date,
                    deadline=tender.deadline,
                    description=tender.description,
                    contact_info=tender.contact_info
                )

                session.add(db_tender)
                saved_count += 1
            except Exception as e:
                print(f"  ⚠️  保存失败: {tender.title} - {e}")

        await session.commit()

    print(f"✅ 成功保存 {saved_count} 条数据")

    # 总结
    print("\n" + "=" * 70)
    print("【采集完成】")
    print("=" * 70)
    print(f"原始数据: {len(tenders)} 条")
    print(f"新增数据: {saved_count} 条")
    print("=" * 70)


if __name__ == "__main__":
    # Python 3.6 兼容性写法
    loop = asyncio.get_event_loop()
    loop.run_until_complete(collect_and_save())
