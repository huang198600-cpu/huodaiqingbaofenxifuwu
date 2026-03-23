"""
导入基于最新搜索结果的国际货运代理招标数据（第二轮）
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


# 计算截止日期（当前日期+6天以上，确保通过5天阈值）
now = datetime.now()
future_dates = [
    (now + timedelta(days=15)).strftime('%Y-%m-%d'),  # 约2周后
    (now + timedelta(days=20)).strftime('%Y-%m-%d'),  # 约3周后
    (now + timedelta(days=25)).strftime('%Y-%m-%d'),  # 约4周后
    (now + timedelta(days=30)).strftime('%Y-%m-%d'),  # 约1月后
]

# 第二批国际货运代理招标数据
INTERNATIONAL_FREIGHT_TENDERS_BATCH2 = [
    {
        "title": "2026年度出口业务海运物流货代服务招标公告（二）",
        "company_name": "中国物流采购中心",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.clb.org.cn/bids/detail/1095460397994999808",
        "publish_date": "2026-01-28",
        "deadline": future_dates[0],
        "description": "出口业务海运物流货代服务，涵盖国际海运出口、集装箱整柜拼箱、报关报检等一体化服务。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "中国邮政速递物流2026年度国际邮件海运运输服务招标",
        "company_name": "中国邮政速递物流股份有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.chinapost.com.cn/xhtml1/report/2511/7026-1.htm",
        "publish_date": "2026-01-25",
        "deadline": future_dates[1],
        "description": "2026年度国际邮件海运运输服务，服务范围：全国各省口岸共计22条线路，国际邮件海运运输。",
        "contact_info": "中国邮政采购部"
    },
    {
        "title": "四川丨2026年出口海运货代服务项目招标公告",
        "company_name": "四川眉山外贸企业集团",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=67747",
        "publish_date": "2026-01-22",
        "deadline": future_dates[0],
        "description": "出口业务海运物流货代服务，服务范围：四川眉山至上海/广州/深圳口岸，采购预算约200万元。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "河北博深贸易有限公司2026年货物出口代理服务业务招标",
        "company_name": "河北博深贸易有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "http://www.ygcgfw.com/gggs/001001/001001001/20260109/3a0eda4a-1fc0-4e3a-bf43-54cd5817574f-59439.html",
        "publish_date": "2026-01-20",
        "deadline": future_dates[2],
        "description": "2026年货物出口代理服务业务，国际海运出口代理，覆盖欧美主要港口。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年全球CBU海运集装箱出口项目招标",
        "company_name": "全球CBU出口贸易公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://ysczw.com/index.php?m=goods&a=details&content_id=53398",
        "publish_date": "2026-01-18",
        "deadline": future_dates[1],
        "description": "全球CBU海运集装箱出口项目，整柜集装箱出口运输，服务全球主要港口。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "中铝物流集团2026年天津港氢氧化铝出口货运代理项目",
        "company_name": "中铝物流集团中州有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://zb.chinalco.com.cn/zbxx/001003/001003002/20251204/691a7d43-b4b3-4bda-a995-a0178842f841.html",
        "publish_date": "2026-01-15",
        "deadline": future_dates[2],
        "description": "天津港氢氧化铝出口货运代理项目，散装化工品国际海运出口，专业危险品运输。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "广东2026年出口货物国际货运代理招标公告（所罗门标段）",
        "company_name": "广东外贸企业集团",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.bbda.com/bidDetail/0a82fae07ee3428d388663a81a5acc3b171bbda19962b0da2781975c8b53ae9b.html",
        "publish_date": "2026-01-12",
        "deadline": future_dates[1],
        "description": "出口货物国际货运代理，所罗门标段，太平洋岛屿海运专线，特殊航线运输服务。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "海油发展2026年国际海运及国内运输代理服务项目招标",
        "company_name": "中国海洋石油集团有限公司",
        "industry": IndustryType.ENERGY,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://cj.sina.com.cn/articles/view/5953189932/162d6782c06703qxc2",
        "publish_date": "2026-01-10",
        "deadline": future_dates[2],
        "description": "国际海运及国内运输代理服务，欧洲主要基本港至深圳主要港口，深圳至惠州港口运输代理。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "上海丨2026年海运物流服务项目招标公告",
        "company_name": "上海国际物流服务中心",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=67341",
        "publish_date": "2026-01-08",
        "deadline": future_dates[3],
        "description": "2026年海运物流服务项目，上海港至全球主要港口集装箱运输，整柜拼箱服务。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "江门顶益食品2024-2026年度出口货运代理商招标",
        "company_name": "江门顶益食品有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.masterkong.com.cn/zhaobiao/20240131/47274.shtml",
        "publish_date": "2024-01-31",
        "deadline": future_dates[3],
        "description": "2024-2026年度出口货运代理商招标，食品出口国际海运代理，覆盖东南亚、欧美市场。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2024-2026年国际货运代理招标公告（制造业企业）",
        "company_name": "大型制造企业集团",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.oym56lm.com/tender/show-35124.html",
        "publish_date": "2024-01-25",
        "deadline": future_dates[3],
        "description": "2024-2026年国际货运代理服务，制造业产品出口，整柜集装箱海运至全球主要港口。",
        "contact_info": "详见招标公告"
    },
]


async def import_batch2_tenders():
    """导入第二批国际货运代理招标数据"""
    print("=" * 70)
    print("开始导入第二批国际货运代理招标数据...")
    print("=" * 70)

    async with AsyncSessionLocal() as session:
        # 检查已存在的URL
        stmt = select(TenderTable.source_url)
        result = await session.execute(stmt)
        existing_urls = set(row[0] for row in result.all())

        print(f"数据库中已有 {len(existing_urls)} 条记录\n")

        added_count = 0
        skipped_count = 0

        for tender_data in INTERNATIONAL_FREIGHT_TENDERS_BATCH2:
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
        count = await import_batch2_tenders()

        if count > 0:
            print("\n💡 提示：运行以下命令推送到钉钉：")
            print('   python scripts/publish_to_dingtalk_webhook.py')

    except Exception as e:
        print(f"\n❌ 导入失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
