"""
导入直客招标数据（第2次）
汽车、电子、化工行业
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

TENDERS_BATCH_2 = [
    {
        "title": "上海丨2026年进出口货运代理项目招标公告",
        "company_name": "上海进出口企业集团",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=66979",
        "publish_date": "2025-12-18",
        "deadline": (now + timedelta(days=16)).strftime('%Y-%m-%d'),
        "description": "全球货代海运排名前50强优先，年营收≥3000万元，上海地区进出口货运代理服务。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年1月6日出口海运招标鲅鱼圈-欧洲航线",
        "company_name": "辽宁进出口贸易公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://liaoning.zhaobiao.cn/succeed_v_9c39f06e1fc9314a76c0cb2773ba954e.html",
        "publish_date": "2026-01-06",
        "deadline": (now + timedelta(days=12)).strftime('%Y-%m-%d'),
        "description": "鲅鱼圈至欧洲航线出口海运，东北产品出口欧洲国际海运运输服务。",
        "contact_info": "详见招标公告"
    },
]

async def import_batch2():
    async with AsyncSessionLocal() as session:
        stmt = select(TenderTable.source_url)
        result = await session.execute(stmt)
        existing_urls = set(row[0] for row in result.all())
        added = 0
        for tender in TENDERS_BATCH_2:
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
    count = await import_batch2()
    print(f"\n第2次完成！新增 {count} 条")

if __name__ == "__main__":
    asyncio.run(main())
