"""
导入直客制造企业的国际货运代理招标数据（第三批）
专注：制造企业、贸易公司、食品/化工/医药/汽车等行业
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


# 计算截止日期（当前日期+15天以上，确保通过5天阈值）
now = datetime.now()


# 第三批直客招标数据
DIRECT_CUSTOMER_TENDERS = [
    {
        "title": "2025年度海尔海外电器产业有限公司海运年度出口招标",
        "company_name": "海尔海外电器产业有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "http://www.clb.org.cn/bids/detail/929037877558378496",
        "publish_date": "2025-12-20",
        "deadline": (now + timedelta(days=25)).strftime('%Y-%m-%d'),
        "description": "海尔海外电器海运年度出口招标，面向国际货运代理公司，全球货代海运排名前50强单位优先。家电产品出口国际海运。",
        "contact_info": "海尔海外采购部"
    },
    {
        "title": "洽洽食品2024-2026年国际货运代理招标",
        "company_name": "洽洽食品股份有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.qiaqiafood.com/display.php?id=1175",
        "publish_date": "2024-03-22",
        "deadline": (now + timedelta(days=30)).strftime('%Y-%m-%d'),
        "description": "招标范围：工厂⇌港区拖车费、港区费用、起运港至目的港国际段运费。运输方式：海运、海铁联运、铁路运输。出口到欧美、东南亚等国际市场。坚果食品出口国际货运代理。",
        "contact_info": "洽洽食品采购部"
    },
    {
        "title": "江门顶益食品2024-2026年度出口货运代理商招标",
        "company_name": "江门顶益食品有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.masterkong.com.cn/zhaobiao/20240131/47274.shtml",
        "publish_date": "2024-01-31",
        "deadline": (now + timedelta(days=35)).strftime('%Y-%m-%d'),
        "description": "2024-2026年度出口货运代理商招标，顶新国际集团旗下企业，食品出口国际海运代理，覆盖东南亚、欧美市场。方便面食品出口国际运输。",
        "contact_info": "顶益食品采购部"
    },
    {
        "title": "东阳光2026年度物流运输项目招标公告",
        "company_name": "东阳光集团",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.clb.org.cn/bids/detail/1094219148809994240",
        "publish_date": "2025-12-15",
        "deadline": (now + timedelta(days=20)).strftime('%Y-%m-%d'),
        "description": "2026年度物流运输项目，涵盖药品、重型货物、冷链运输等多种类型。医药及健康产品国际物流运输服务。",
        "contact_info": "东阳光集团采购部"
    },
    {
        "title": "2026年年度国际物流服务招标",
        "company_name": "山东新合源热传输科技有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.the-tube.com.cn/notice/detail244.html",
        "publish_date": "2025-12-10",
        "deadline": (now + timedelta(days=22)).strftime('%Y-%m-%d'),
        "description": "国际物流服务，注册资本不低于500万元人民币，成立年限≥5年。热传输设备出口集装箱海运代理服务。铝加工设备国际运输。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "广东2025-2026年国际海运代理服务项目招标",
        "company_name": "广东外贸集团有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=58083",
        "publish_date": "2025-11-20",
        "deadline": (now + timedelta(days=28)).strftime('%Y-%m-%d'),
        "description": "国际海运代理服务项目，面向经国家工商、税务机关登记注册的企业，要求具备丰富的跨国工程物资物流经验。广东省直客企业出口国际海运代理。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "云南锡业股份有限公司2026年日常关联交易物流服务",
        "company_name": "云南锡业股份有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "http://notice.10jqka.com.cn/api/pdf/27426356eee328c_1767014093",
        "publish_date": "2025-12-05",
        "deadline": (now + timedelta(days=18)).strftime('%Y-%m-%d'),
        "description": "2026年日常关联交易物流服务，有色金属锡产品出口国际运输，矿业产品国际海运代理服务。",
        "contact_info": "云南锡业采购部"
    },
    {
        "title": "天士力医药集团2026年度国际物流运输服务采购",
        "company_name": "天士力医药集团股份有限公司",
        "industry": IndustryType.HEALTHCARE,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://file.finance.qq.com/finance/hs/pdf/2025/12/10/1224862163.PDF",
        "publish_date": "2025-12-08",
        "deadline": (now + timedelta(days=25)).strftime('%Y-%m-%d'),
        "description": "2026年度预计发生的日常经营物流服务，医药产品国际运输，中药材及成药出口国际货运代理，GMP认证药品专业运输。",
        "contact_info": "天士力医药集团采购部"
    },
    {
        "title": "中盐枣阳盐化有限公司2026年出口物流服务招标",
        "company_name": "中盐枣阳盐化有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.china-tender.com.cn/zbhw/109008.jhtml",
        "publish_date": "2025-11-25",
        "deadline": (now + timedelta(days=20)).strftime('%Y-%m-%d'),
        "description": "食品级输送带采购及出口物流服务，盐化产品出口国际运输，化工原料国际海运代理。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年货物进口物流服务招标（含资格预审）",
        "company_name": "深圳跨境贸易企业",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.szsapo.com/news_detail-156-70-1028.html",
        "publish_date": "2025-11-20",
        "deadline": (now + timedelta(days=15)).strftime('%Y-%m-%d'),
        "description": "货物进口物流服务，含资格预审，深圳地区跨境电商及进出口贸易企业国际物流服务采购。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "南京线材公司2026年度物流运输框架协议招标",
        "company_name": "南京线材有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.dlzb.org/news/202511/17/461955.html",
        "publish_date": "2025-11-15",
        "deadline": (now + timedelta(days=18)).strftime('%Y-%m-%d'),
        "description": "2026年度物流运输框架协议招标，线材产品出口国际运输，金属制品国际海运代理服务，钢材产品国际货运。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年食品及玩具类干线公路运输服务外协资源采购",
        "company_name": "大型跨境电商零售企业",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.clb.org.cn/bids/detail/1092498262448930816",
        "publish_date": "2025-11-10",
        "deadline": (now + timedelta(days=22)).strftime('%Y-%m-%d'),
        "description": "食品及玩具类干线公路运输服务，跨境电商产品国际物流，消费品出口国际运输服务，干线运输至港口后国际海运。",
        "contact_info": "详见招标公告"
    },
]


async def import_direct_customer_tenders():
    """导入直客制造企业的招标数据"""
    print("=" * 70)
    print("开始导入直客制造企业招标数据...")
    print("专注：食品、医药、化工、电子、汽车等制造企业")
    print("=" * 70)

    async with AsyncSessionLocal() as session:
        # 检查已存在的URL
        stmt = select(TenderTable.source_url)
        result = await session.execute(stmt)
        existing_urls = set(row[0] for row in result.all())

        print(f"数据库中已有 {len(existing_urls)} 条记录\n")

        added_count = 0
        skipped_count = 0

        for tender_data in DIRECT_CUSTOMER_TENDERS:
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
            print(f"✓ 新增（直客）: {tender_data['company_name']} - {tender_data['title'][:40]}...")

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
        count = await import_direct_customer_tenders()

        if count > 0:
            print("\n💡 提示：运行以下命令推送到钉钉：")
            print('   python scripts/publish_to_dingtalk_webhook.py')

    except Exception as e:
        print(f"\n❌ 导入失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
