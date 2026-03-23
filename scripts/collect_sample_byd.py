import asyncio
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.models.tender import IndustryType

BYD_TENDERS = [
    {
        "title": "比亚迪2024年度国内物流服务招标",
        "company_name": "比亚迪股份有限公司",
        "industry": IndustryType.AUTOMOTIVE,
        "source_type": "manual",
        "source_url": "https://byd.com/tender/2024/logistics",
        "publish_date": "2024-01-15",
        "deadline": "2024-02-15",
        "description": "邀请合格的物流服务商参与比亚迪2024年度国内物流服务投标",
        "contact_info": "采购部 李经理 0755-89888888"
    },
    {
        "title": "比亚迪储能项目海运服务招标",
        "company_name": "比亚迪股份有限公司",
        "industry": IndustryType.NEW_ENERGY,
        "source_type": "manual",
        "source_url": "https://byd.com/tender/2024/shipping",
        "publish_date": "2024-01-20",
        "deadline": "2024-03-01",
        "description": "储能产品出口海运服务，主要航线欧洲、美洲",
        "contact_info": "物流部 王经理 0755-89888889"
    }
]

async def import_byd_tenders():
    """导入比亚迪招标数据"""
    async with AsyncSessionLocal() as session:
        for tender_data in BYD_TENDERS:
            from sqlalchemy import select
            stmt = select(TenderTable).where(
                TenderTable.source_url == tender_data["source_url"]
            )
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()

            if existing:
                print(f"跳过已存在: {tender_data['title']}")
                continue

            tender = TenderTable(
                title=tender_data["title"],
                company_name=tender_data["company_name"],
                industry=tender_data["industry"].value,
                source_type=tender_data["source_type"],
                source_url=tender_data["source_url"],
                publish_date=datetime.fromisoformat(tender_data["publish_date"]),
                deadline=datetime.fromisoformat(tender_data["deadline"]) if tender_data.get("deadline") else None,
                description=tender_data.get("description"),
                contact_info=tender_data.get("contact_info")
            )

            session.add(tender)
            print(f"添加: {tender_data['title']}")

        await session.commit()
        print(f"\n成功导入 {len(BYD_TENDERS)} 条招标数据")

if __name__ == "__main__":
    asyncio.run(import_byd_tenders())
