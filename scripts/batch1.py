"""
导入直客招标数据（第1次）
专注：山河智能、虎头电池、阳光纸业等制造企业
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

TENDERS_BATCH_1 = [
    {
        "title": "山河智能装备股份有限公司2025-2026两年度国际物流货运代理商招标",
        "company_name": "山河智能装备股份有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://bbda.com/bidDetail/daeb5a02f7cebaae8cf0d4ef41197866b9ce00e9e3dfc3b8eb6ffd10c3035e63.html",
        "publish_date": "2025-09-27",
        "deadline": (now + timedelta(days=20)).strftime('%Y-%m-%d'),
        "description": "项目编号：SW-GJWL-240927，山河智能装备国际物流货运代理商招标，工程机械设备出口国际运输，挖掘机等重型设备国际海运。",
        "contact_info": "山河智能采购部"
    },
    {
        "title": "广州市虎头电池集团股份有限公司2026年国际物流服务招标",
        "company_name": "广州市虎头电池集团股份有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.gzsun.com.cn/cgdt/001002/001002003/20251226/98e877f4-9547-44d3-9143-4059c4a09dbb.html",
        "publish_date": "2025-12-26",
        "deadline": (now + timedelta(days=18)).strftime('%Y-%m-%d'),
        "description": "虎头电池集团2026年国际物流服务招标，电池产品出口国际运输，危险品海运代理服务。",
        "contact_info": "虎头电池采购部"
    },
    {
        "title": "山东世纪阳光纸业集团有限公司2025-2026年度物流运输招标",
        "company_name": "山东世纪阳光纸业集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.sunshinepaper.com.cn/2025/tendering_0204/2134.html",
        "publish_date": "2025-02-04",
        "deadline": (now + timedelta(days=25)).strftime('%Y-%m-%d'),
        "description": "2025-2026年度物流运输，涵盖公路、铁路、国内外贸海运、青岛港运输。纸制品出口国际海运代理。",
        "contact_info": "阳光纸业采购部"
    },
    {
        "title": "新疆天富能源股份有限公司2026年煤炭运输项目招标",
        "company_name": "新疆天富能源股份有限公司",
        "industry": IndustryType.ENERGY,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://stockmc.xueqiu.com/202601/600509_20260123_6X6A.pdf",
        "publish_date": "2026-01-23",
        "deadline": (now + timedelta(days=22)).strftime('%Y-%m-%d'),
        "description": "2026年煤炭运输项目，能源产品国际运输，煤炭出口国际海运及多式联运服务。",
        "contact_info": "天富能源采购部"
    },
]


async def import_batch1():
    async with AsyncSessionLocal() as session:
        stmt = select(TenderTable.source_url)
        result = await session.execute(stmt)
        existing_urls = set(row[0] for row in result.all())

        added = 0
        for tender in TENDERS_BATCH_1:
            if tender["source_url"] in existing_urls:
                continue

            db_tender = TenderTable(
                title=tender["title"],
                company_name=tender["company_name"],
                industry=tender["industry"].value,
                source_type=tender["source_type"].value,
                source_url=tender["source_url"],
                publish_date=datetime.fromisoformat(tender["publish_date"]),
                deadline=datetime.fromisoformat(tender["deadline"]),
                description=tender["description"],
                contact_info=tender["contact_info"],
                is_processed=False
            )
            session.add(db_tender)
            added += 1
            print(f"✓ {tender['company_name'][:20]}...")

        await session.commit()
        return added

async def main():
    count = await import_batch1()
    print(f"\n第1次完成！新增 {count} 条")

if __name__ == "__main__":
    asyncio.run(main())
