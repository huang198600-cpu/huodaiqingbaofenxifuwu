#!/usr/bin/env python3
"""
将数据库中的招标数据批量导入到钉钉AI表格
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.models.tender import TenderInfo, SourceType, IndustryType
from src.services.publisher import DingTalkPublisher
from sqlalchemy import select


async def import_tenders_to_dingtalk(batch_size: int = 10):
    """批量导入招标数据到钉钉AI表格

    Args:
        batch_size: 每批导入的数量
    """
    print("=" * 70)
    print("📦 批量导入招标数据到钉钉AI表格")
    print("=" * 70)

    # 1. 查询所有数据
    print("\n【1】查询数据库...")
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(TenderTable))
        db_tenders = result.scalars().all()

    print(f"✅ 找到 {len(db_tenders)} 条招标记录")

    if not db_tenders:
        print("⚠️  没有数据需要导入")
        return

    # 2. 转换为业务模型
    print("\n【2】转换数据格式...")
    tenders = []
    for db_tender in db_tenders:
        try:
            tender = TenderInfo(
                title=db_tender.title,
                company_name=db_tender.company_name,
                industry=IndustryType(db_tender.industry),
                source_type=SourceType(db_tender.source_type),
                publish_date=db_tender.publish_date,
                deadline=db_tender.deadline,
                description=db_tender.description,
                contact_info=db_tender.contact_info,
                source_url=db_tender.source_url
            )
            tenders.append(tender)
        except Exception as e:
            print(f"⚠️  跳过无效记录: {db_tender.title} - {e}")

    print(f"✅ 成功转换 {len(tenders)} 条记录")

    # 3. 批量导入
    print("\n【3】开始批量导入...")
    print(f"   每批 {batch_size} 条记录")

    publisher = DingTalkPublisher()

    success_count = 0
    failed_count = 0
    total_batches = (len(tenders) + batch_size - 1) // batch_size

    for i in range(0, len(tenders), batch_size):
        batch = tenders[i:i + batch_size]
        batch_num = i // batch_size + 1

        print(f"\n   批次 {batch_num}/{total_batches} ({len(batch)} 条记录)...")

        try:
            result = publisher.publish_tenders_sync(batch)

            if result["success"]:
                success_count += result["count"]
                print(f"   ✅ 成功导入 {result['count']} 条")
            else:
                failed_count += len(batch)
                print(f"   ❌ 导入失败: {result['message']}")
        except Exception as e:
            failed_count += len(batch)
            print(f"   ❌ 导入异常: {e}")

    # 4. 总结
    print("\n" + "=" * 70)
    print("【导入完成】")
    print("=" * 70)
    print(f"总计: {len(tenders)} 条记录")
    print(f"成功: {success_count} 条")
    print(f"失败: {failed_count} 条")
    print("=" * 70)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="导入招标数据到钉钉AI表格")
    parser.add_argument("--batch", "-b", type=int, default=10, help="每批导入数量（默认10）")

    args = parser.parse_args()

    asyncio.run(import_tenders_to_dingtalk(batch_size=args.batch))
