"""
从采招网采集招标信息并存储到数据库
"""
import asyncio
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.models.tender import SourceType
from src.collectors.bidcenter import BidCenterCollector
from src.processors.pipeline import ProcessingPipeline


async def collect_and_store():
    """采集并存储招标信息"""
    print("=" * 60)
    print("开始从采招网采集招标信息...")
    print("=" * 60)

    # 采集数据
    collector = BidCenterCollector(max_pages=2)
    raw_tenders = await collector.collect()

    if not raw_tenders:
        print("❌ 没有采集到数据")
        return

    print(f"\n采集到 {len(raw_tenders)} 条原始数据")

    # 处理数据（过滤和去重）
    print("\n开始数据处理...")
    pipeline = ProcessingPipeline()

    async with AsyncSessionLocal() as session:
        # 检查数据库中已存在的URL
        stmt = select(TenderTable.source_url)
        result = await session.execute(stmt)
        existing_urls = set(row[0] for row in result.all())

        print(f"数据库中已有 {len(existing_urls)} 条记录")

        # 处理每条数据
        added_count = 0
        skipped_count = 0

        for tender in raw_tenders:
            # 去重检查
            if tender.source_url in existing_urls:
                skipped_count += 1
                continue

            # 过滤检查
            if not pipeline.apply_filters(tender):
                skipped_count += 1
                continue

            # 保存到数据库
            db_tender = TenderTable(
                title=tender.title,
                company_name=tender.company_name,
                industry=tender.industry.value,
                source_type=tender.source_type.value,
                source_url=tender.source_url,
                publish_date=tender.publish_date,
                deadline=tender.deadline,
                description=tender.description,
                contact_info=tender.contact_info,
                is_processed=False  # 新数据未处理
            )

            session.add(db_tender)
            existing_urls.add(tender.source_url)
            added_count += 1
            print(f"  ✓ 新增: {tender.title[:50]}...")

        # 提交事务
        await session.commit()

    print("\n" + "=" * 60)
    print(f"采集完成！")
    print(f"  新增: {added_count} 条")
    print(f"  跳过: {skipped_count} 条 (重复或被过滤)")
    print("=" * 60)

    return added_count if added_count > 0 else 0


async def main():
    """主函数"""
    try:
        count = await collect_and_store() or 0

        if count > 0:
            print("\n💡 提示：运行以下命令推送到钉钉：")
            print('   python scripts/publish_to_dingtalk_webhook.py')

    except Exception as e:
        print(f"\n❌ 采集失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # Python 3.6 兼容性写法
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
