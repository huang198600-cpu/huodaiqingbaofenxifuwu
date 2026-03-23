import asyncio
from datetime import datetime, timedelta
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.services.publisher import DingTalkPublisher

async def publish_unprocessed_tenders():
    """推送未处理的招标信息到钉钉表格"""
    async with AsyncSessionLocal() as session:
        stmt = select(TenderTable).where(
            TenderTable.is_processed == False
        ).order_by(
            TenderTable.publish_date.desc()
        ).limit(50)

        result = await session.execute(stmt)
        tenders = result.scalars().all()

        if not tenders:
            print("没有需要推送的数据")
            return

        print(f"找到 {len(tenders)} 条未推送数据")

        from src.models.tender import TenderInfo, SourceType, IndustryType
        tender_infos = []
        for t in tenders:
            tender_info = TenderInfo(
                id=t.id,
                title=t.title,
                company_name=t.company_name,
                industry=IndustryType(t.industry),
                source_type=SourceType(t.source_type),
                source_url=t.source_url,
                publish_date=t.publish_date,
                deadline=t.deadline,
                description=t.description,
                contact_info=t.contact_info,
                is_processed=t.is_processed
            )
            tender_infos.append(tender_info)

        publisher = DingTalkPublisher()
        try:
            result = await publisher.publish_tenders(tender_infos)

            if result.get("success") and result.get("count", 0) > 0:
                count = result["count"]
                for tender in tenders[:count]:
                    tender.is_processed = True

                await session.commit()
                print(f"✅ 成功推送并标记 {count} 条数据")
            else:
                print(f"❌ 推送失败: {result.get('message', '未知错误')}")
        finally:
            await publisher.close()

if __name__ == "__main__":
    asyncio.run(publish_unprocessed_tenders())
