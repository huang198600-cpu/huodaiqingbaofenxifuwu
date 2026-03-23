"""
导入直客招标数据（第3次）
能源、科技、综合制造
"""
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timedelta
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.models.tender import SourceType, IndustryType

now = datetime.now()

TENDERS_BATCH_3 = [
    {
        "title": "中国船舶股份有限公司2026年度国际物流服务采购",
        "company_name": "中国船舶股份有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://qxb-pdf-osscache.qixin.com/AnBaseinfo/70377b72097c7410641b15b0ff5d1198.pdf",
        "publish_date": "2025-12-01",
        "deadline": (now + timedelta(days=28)).strftime('%Y-%m-%d'),
        "description": "中国船舶2026年度国际物流服务采购，船舶制造企业国际运输，大型设备出口国际海运。",
        "contact_info": "中国船舶采购部"
    },
    {
        "title": "大连港集发物流2026年集装箱水平运输作业外包项目",
        "company_name": "大连港集发物流有限责任公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://dzzb.ciesco.com.cn/oldPortalGgDetail?guid=197ab16a-1c61-4335-9cd6-b5005f1cc554",
        "publish_date": "2025-11-15",
        "deadline": (now + timedelta(days=14)).strftime('%Y-%m-%d'),
        "description": "集装箱水平运输作业外包，港口物流服务，集装箱码头运输。",
        "contact_info": "详见招标公告"
    },
]

async def import_batch3():
    async with AsyncSessionLocal() as session:
        stmt = select(TenderTable.source_url)
        result = await session.execute(stmt)
        existing_urls = set(row[0] for row in result.all())
        added = 0
        for tender in TENDERS_BATCH_3:
            if tender["source_url"] in existing_urls:
                continue
            db_tender = TenderTable(
                title=tender["title"], company_name=tender["company_name"],
                industry=tender["industry"].value, source_type=tender["source_type"].value,
                source_url=tender["source_url"], publish_date=datetime.fromisoformat(tender["publish_date"]),
                deadline=datetime.fromisoformat(tender["deadline"]), description=tender["description"],
                contact_info=tender["contact_info"], is_processed=False
            )
            session.add(db_tender)
            added += 1
            print(f"✓ {tender['company_name'][:20]}...")
        await session.commit()
        return added

async def main():
    count = await import_batch3()
    print(f"\n第3次完成！新增 {count} 条")

if __name__ == "__main__":
    asyncio.run(main())
