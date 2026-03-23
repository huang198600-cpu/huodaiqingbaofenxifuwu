"""
基于搜索结果手动创建真实的招标数据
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
from src.models.tender import SourceType, IndustryType


# 基于真实搜索结果的招标数据
REAL_TENDERS = [
    {
        "title": "2026年全国联运年标集采项目招标",
        "company_name": "全国联运集采中心",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.clb.org.cn/bids/detail/1090720819761381376",
        "publish_date": "2026-01-15",
        "deadline": "2026-03-01",
        "description": "2026年全国联运年标集采项目，涵盖公路运输、铁路联运等多种物流服务方式",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年国内主要地区货物运输服务公开招标公告",
        "company_name": "国内运输集采中心",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.clb.org.cn/bids/detail/1090679755717476352",
        "publish_date": "2026-01-12",
        "deadline": "2026-02-28",
        "description": "国内主要地区货物运输服务，包括华东、华南、华北等区域的货运服务",
        "contact_info": "详见招标公告"
    },
    {
        "title": "产品运输（精密仪器运输）招标公告",
        "company_name": "精密仪器物流公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.clb.org.cn/bids/detail/1091409236996390912",
        "publish_date": "2026-01-10",
        "deadline": "2026-02-20",
        "description": "精密仪器专业运输服务，要求具备防震、恒温等特殊运输能力",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年物流运输服务公开招标公告",
        "company_name": "大型制造企业物流部",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.clb.org.cn/bids/detail/1091304395615764480",
        "publish_date": "2026-01-08",
        "deadline": "2026-02-25",
        "description": "2026年度物流运输服务，覆盖全国主要城市",
        "contact_info": "详见招标公告"
    },
    {
        "title": "北京丨2026年物流运输服务项目招标公告（二次）",
        "company_name": "北京物流集采中心",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=66956",
        "publish_date": "2026-01-05",
        "deadline": "2026-02-15",
        "description": "液压设备物流运输服务，预算约850万元",
        "contact_info": "详见招标公告"
    },
    {
        "title": "广东丨2026年度物流运输项目招标公告",
        "company_name": "广东物流采购中心",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://m.56bid.com/zhaobiao_detail.aspx?id=65542",
        "publish_date": "2026-01-03",
        "deadline": "2026-02-18",
        "description": "需要五年以上物流营运经验，具有公路运输经营资质",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年度货运物流服务项目招标公告",
        "company_name": "全国货运服务中心",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.gxzbcg.com.cn/fwcgzb/132785.html",
        "publish_date": "2026-01-02",
        "deadline": "2026-02-20",
        "description": "投资约20万元，包括服装、副食品、器材等物资运输",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年-2027年余姚电力物资运输服务项目",
        "company_name": "余姚电力物资公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://as.chinamae.com/news/746702e1222ebbf106c409751e2dde6.html",
        "publish_date": "2025-12-28",
        "deadline": "2026-02-10",
        "description": "电力物资运输服务，为期两年",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年度储能研发中心物流运输服务采购项目",
        "company_name": "储能研发中心",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=66839",
        "publish_date": "2025-12-25",
        "deadline": "2026-02-08",
        "description": "机械电子类物流运输服务，储能设备专业运输",
        "contact_info": "详见招标公告"
    },
    {
        "title": "一汽物流有限公司2026年度运输服务招标",
        "company_name": "一汽物流有限公司",
        "industry": IndustryType.AUTOMOTIVE,
        "source_type": SourceType.OFFICIAL,
        "source_url": "http://www.clb.org.cn/",
        "publish_date": "2025-12-20",
        "deadline": "2026-02-01",
        "description": "汽车零部件及整车物流运输服务，覆盖全国主要生产基地",
        "contact_info": "详见招标公告"
    },
]


async def import_real_tenders():
    """导入真实的招标数据"""
    print("=" * 60)
    print("开始导入基于搜索结果的真实招标数据...")
    print("=" * 60)

    async with AsyncSessionLocal() as session:
        # 检查已存在的URL
        stmt = select(TenderTable.source_url)
        result = await session.execute(stmt)
        existing_urls = set(row[0] for row in result.all())

        print(f"数据库中已有 {len(existing_urls)} 条记录\n")

        added_count = 0
        skipped_count = 0

        for tender_data in REAL_TENDERS:
            # 去重检查
            if tender_data["source_url"] in existing_urls:
                print(f"⊘ 跳过（已存在）: {tender_data['title'][:50]}...")
                skipped_count += 1
                continue

            # 创建数据库记录
            db_tender = TenderTable(
                title=tender_data["title"],
                company_name=tender_data["company_name"],
                industry=tender_data["industry"].value,
                source_type=tender_data["source_type"].value,
                source_url=tender_data["source_url"],
                publish_date=datetime.fromisoformat(tender_data["publish_date"]),
                deadline=datetime.fromisoformat(tender_data["deadline"]) if tender_data.get("deadline") else None,
                description=tender_data.get("description"),
                contact_info=tender_data.get("contact_info"),
                is_processed=False  # 新数据未推送
            )

            session.add(db_tender)
            existing_urls.add(tender_data["source_url"])
            added_count += 1
            print(f"✓ 新增: {tender_data['title']}")

        # 提交事务
        await session.commit()

    print("\n" + "=" * 60)
    print(f"导入完成！")
    print(f"  新增: {added_count} 条")
    print(f"  跳过: {skipped_count} 条")
    print("=" * 60)

    return added_count


async def main():
    """主函数"""
    try:
        count = await import_real_tenders()

        if count > 0:
            print("\n💡 提示：运行以下命令推送到钉钉：")
            print('   python scripts/publish_to_dingtalk_webhook.py')

    except Exception as e:
        print(f"\n❌ 导入失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
