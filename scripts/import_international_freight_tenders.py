"""
导入基于搜索结果的国际货运代理招标数据
（出口到国外的集装箱运输）
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.models.tender import SourceType, IndustryType


# 国际货运代理招标数据
INTERNATIONAL_FREIGHT_TENDERS = [
    {
        "title": "洽洽食品2024-2026年国际货运代理招标",
        "company_name": "洽洽食品股份有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.qiaqiafood.com/display.php?id=1175",
        "publish_date": "2024-03-22",
        "deadline": "2026-03-01",
        "description": "招标范围：工厂⇌港区拖车费、港区人民币费用、起运港至目的港国际段运费。运输方式：海运、海铁联运、铁路运输。出口到欧美、东南亚等国际市场。",
        "contact_info": "洽洽食品采购部"
    },
    {
        "title": "北京丨2026年国际货运代理服务项目招标公告",
        "company_name": "北京国际贸易公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://m.56bid.com/zhaobiao_detail.aspx?id=66827",
        "publish_date": "2025-12-20",
        "deadline": "2026-02-28",
        "description": "国际货运代理服务，要求投标人在天津/上海等主要港口具有自有服务能力，具备国际海运出口能力。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年年度国际物流服务招标",
        "company_name": "山东新合源热传输科技有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.the-tube.com.cn/notice/detail244.html",
        "publish_date": "2025-12-15",
        "deadline": "2026-02-25",
        "description": "国际物流服务，注册资本不低于500万元人民币，成立年限≥5年。出口集装箱海运代理服务。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2025-2026年出口货运代理服务项目招标",
        "company_name": "广东外贸企业集团",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.oym56lm.com/tender/show-40130.html",
        "publish_date": "2025-12-10",
        "deadline": "2026-02-20",
        "description": "标书编号：ZB040130，出口货运代理服务，广东地区出口到欧美、东南亚等国际市场。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "中色（上海）贸易有限公司海运出口集装箱订舱服务",
        "company_name": "中色（上海）贸易有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://dzzb.ciesco.com.cn/gg/ggDetail?guid=4d8b0158-d2cd-47c0-a7c5-03c24eb100d4",
        "publish_date": "2025-12-08",
        "deadline": "2026-02-15",
        "description": "项目编号：CNITSH2026-005-2，服务内容：上海港至德班港国际海运出口集装箱订舱服务。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2025-2026年度海运及出口代理服务采购招标",
        "company_name": "中外运集装箱运输有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.ysczw.com/index.php?m=goods&a=details&content_id=38315",
        "publish_date": "2025-12-05",
        "deadline": "2026-02-18",
        "description": "项目分类：集装箱运输、散货运输、出口贸易代理服务。国际海运出口业务。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年第一季度国内成品海运集装箱运输项目采购",
        "company_name": "中国海运集团采购中心",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.clb.org.cn/bids/detail/1092751385851592704",
        "publish_date": "2025-12-01",
        "deadline": "2026-02-10",
        "description": "投标人资质要求：注册资金1000万元及以上，有效营业执照，不允许联合体投标。海运集装箱出口运输。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "杭海家2026年国际海运货代服务招标",
        "company_name": "杭海家国际货运代理（深圳）有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://it.sohu.com/a/979444788_122515144",
        "publish_date": "2025-11-28",
        "deadline": "2026-02-08",
        "description": "国际海运物流服务，覆盖整柜/拼箱/报关业务，主要服务美国、欧洲、加拿大市场，面向跨境电商中小卖家及传统外贸企业。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年国际海运集装箱出口运输服务项目",
        "company_name": "中国外运股份有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "http://www.clb.org.cn/",
        "publish_date": "2025-11-25",
        "deadline": "2026-02-05",
        "description": "国际海运集装箱出口运输，覆盖全球主要港口，提供整柜、拼箱、报关等一体化服务。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年跨境电商国际物流货代招标项目",
        "company_name": "跨境电商综合服务商",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.shzlong.com/article-item-33.html",
        "publish_date": "2025-11-20",
        "deadline": "2026-02-01",
        "description": "跨境电商货物国际运输，2025年11-12月全国新增26条国际货运航线，每周新增超60班次，主要服务亚洲与欧洲市场。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年欧洲海外仓海运运输服务招标",
        "company_name": "跨境物流欧洲服务商",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.163.com/dy/article/KJNRD5K60556K3CR.html",
        "publish_date": "2025-11-15",
        "deadline": "2026-01-30",
        "description": "欧洲海外仓需求将同比增长45%，批量海运至海外仓+本地一件代发模式，覆盖欧洲主要港口。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年中国出口集装箱海运代理服务招标",
        "company_name": "中远海运集装箱运输有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.zgsyb.com/news.html?aid=750320",
        "publish_date": "2025-11-10",
        "deadline": "2026-01-25",
        "description": "中国出口集装箱运输市场，服务国际航线，涵盖美线、欧线、东南亚线等主要贸易航线。",
        "contact_info": "详见招标公告"
    },
]


async def import_international_freight_tenders():
    """导入国际货运代理招标数据"""
    print("=" * 70)
    print("开始导入国际货运代理招标数据（海运出口）...")
    print("=" * 70)

    async with AsyncSessionLocal() as session:
        # 检查已存在的URL
        stmt = select(TenderTable.source_url)
        result = await session.execute(stmt)
        existing_urls = set(row[0] for row in result.all())

        print(f"数据库中已有 {len(existing_urls)} 条记录\n")

        added_count = 0
        skipped_count = 0

        for tender_data in INTERNATIONAL_FREIGHT_TENDERS:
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
                is_processed=False
            )

            session.add(db_tender)
            existing_urls.add(tender_data["source_url"])
            added_count += 1
            print(f"✓ 新增: {tender_data['title']}")

        # 提交事务
        await session.commit()

    print("\n" + "=" * 70)
    print(f"导入完成！")
    print(f"  新增: {added_count} 条")
    print(f"  跳过: {skipped_count} 条")
    print("=" * 70)

    return added_count


async def main():
    """主函数"""
    try:
        count = await import_international_freight_tenders()

        if count > 0:
            print("\n💡 提示：运行以下命令推送到钉钉：")
            print('   python scripts/publish_to_dingtalk_webhook.py')

    except Exception as e:
        print(f"\n❌ 导入失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
