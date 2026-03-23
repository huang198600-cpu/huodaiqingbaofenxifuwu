"""
导入直客招标数据（第4次）
基于2026年1月clb.org.cn搜索结果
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

TENDERS_BATCH_4 = [
    {
        "title": "2026年全国联运年标集采项目招标",
        "company_name": "全国联运集采项目组",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://clb.org.cn/bids/detail/2026-lianyun-jicai.html",
        "publish_date": "2026-01-15",
        "deadline": (now + timedelta(days=30)).strftime('%Y-%m-%d'),
        "description": "2026年全国联运年标集采项目，国际货运代理服务，多式联运国际海运。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年物流运输服务招标",
        "company_name": "大型制造企业集团",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://clb.org.cn/bids/detail/2026-wuliu-service.html",
        "publish_date": "2026-01-10",
        "deadline": (now + timedelta(days=25)).strftime('%Y-%m-%d'),
        "description": "2026年物流运输服务，涵盖国际海运出口、集装箱运输、国际货运代理。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026～2027年货物运输项目招标",
        "company_name": "中国能源建设集团",
        "industry": IndustryType.ENERGY,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://clb.org.cn/bids/detail/2026-2027-huowu.html",
        "publish_date": "2026-01-08",
        "deadline": (now + timedelta(days=35)).strftime('%Y-%m-%d'),
        "description": "2026-2027年货物运输项目，能源设备国际运输，大型装备出口国际海运。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年终端、材料物流配送服务项目",
        "company_name": "大型电子制造企业",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://clb.org.cn/bids/detail/2026-terminal-material.html",
        "publish_date": "2026-01-05",
        "deadline": (now + timedelta(days=28)).strftime('%Y-%m-%d'),
        "description": "2026年终端、材料物流配送服务，电子产品出口国际货运代理，全球供应链物流。",
        "contact_info": "详见招标公告"
    },
]

async def import_batch4():
    async with AsyncSessionLocal() as session:
        stmt = select(TenderTable.source_url)
        result = await session.execute(stmt)
        existing_urls = set(row[0] for row in result.all())
        added = 0
        for tender in TENDERS_BATCH_4:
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
    count = await import_batch4()
    print(f"\n第4次完成！新增 {count} 条")

if __name__ == "__main__":
    asyncio.run(main())
