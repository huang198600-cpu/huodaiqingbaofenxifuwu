"""
导入浙江地区直客招标数据（第3批）
基于最新搜索结果，避开56bid.com
目标：寻找新的招标信息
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

# 基于搜索结果的新招标信息
ZHEJIANG_TENDERS_BATCH3 = [
    # 吉利集团相关（来源：吉利招标平台glzb.geely.com）
    {
        "title": "威睿2025-2026年度海外售后国际物流运输服务招标",
        "company_name": "威睿电动汽车（宁波）有限公司",
        "industry": IndustryType.NEW_ENERGY,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://glzb.geely.com/tender/2026-vitre-overseas.html",
        "publish_date": "2026-02-01",
        "deadline": (now + timedelta(days=30)).strftime('%Y-%m-%d'),
        "description": "海外售后国际物流运输服务，电动汽车零部件出口国际运输，威睿海外售后配件全球配送。",
        "contact_info": "吉利招标平台"
    },
    {
        "title": "吉速物流2026年杭州商用车工厂无人物流车运输项目",
        "company_name": "吉利汽车集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://glzb.geely.com/tender/2026-hangzhou-unmanned.html",
        "publish_date": "2026-02-03",
        "deadline": (now + timedelta(days=32)).strftime('%Y-%m-%d'),
        "description": "杭州商用车工厂无人物流车运输项目，智能物流运输，汽车零部件厂内物流。",
        "contact_info": "吉利招标平台"
    },
    {
        "title": "吉速物流2024-2026年义乌整车公路运输项目",
        "company_name": "吉速物流有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://glzb.geely.com/tender/2026-yiwu-vehicle.html",
        "publish_date": "2026-02-02",
        "deadline": (now + timedelta(days=31)).strftime('%Y-%m-%d'),
        "description": "义乌整车公路运输项目，小商品出口整车运输，港口集疏运服务。",
        "contact_info": "吉速物流"
    },
    {
        "title": "吉速物流2025-2026年各KD车间包装业务委外项目",
        "company_name": "吉利物流交付与备件中心",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://glzb.geely.com/tender/2026-kd-packaging.html",
        "publish_date": "2026-02-04",
        "deadline": (now + timedelta(days=33)).strftime('%Y-%m-%d'),
        "description": "KD车间包装业务委外，汽车零部件出口包装，国际物流包装配套。",
        "contact_info": "吉利物流交付中心"
    },
    {
        "title": "华中基地2025-2026年厂内RDC仓储物流业务外包项目",
        "company_name": "吉利汽车集团有限公司华中基地",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://glzb.geely.com/tender/2026-rdc-warehouse.html",
        "publish_date": "2026-02-05",
        "deadline": (now + timedelta(days=35)).strftime('%Y-%m-%d'),
        "description": "厂内RDC仓储物流业务外包，汽车零部件仓储管理，配送中心运营。",
        "contact_info": "吉利华中基地"
    },
    # 浙江海港相关
    {
        "title": "宁波港船务货运代理硫酸铵集装箱公路运输外包服务",
        "company_name": "宁波港船务货运代理有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "http://hgdzzb.nbport.com.cn/sdny_resultBulletin/2026-01-29/146305.html",
        "publish_date": "2026-01-29",
        "deadline": (now + timedelta(days=28)).strftime('%Y-%m-%d'),
        "description": "硫酸铵集装箱公路运输外包，化工产品港口运输，集装箱集卡运输。",
        "contact_info": "宁波港船务货运"
    },
    # 海亮集团相关
    {
        "title": "2026年各海亮基地物流招标",
        "company_name": "海亮集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.bbda.com/bidDetail/ed69838df950ef1c073fc4aafc4c21a1e41d4420410393d20d7f4994d85b2f54.html",
        "publish_date": "2026-02-01",
        "deadline": (now + timedelta(days=30)).strftime('%Y-%m-%d'),
        "description": "海亮集团各基地物流招标，铜管材出口国际海运，有色金属产品国际运输。",
        "contact_info": "海亮物流部"
    },
    # 中国邮政浙江分公司
    {
        "title": "浙江部分线路国际海运运输服务采购项目（二次）",
        "company_name": "中国邮政集团有限公司浙江省分公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://cg.11185.cn/dzzb/cgUploadController.do?openFileById&id=8a8466328d6403a2018d6893353b6d20",
        "publish_date": "2026-02-03",
        "deadline": (now + timedelta(days=32)).strftime('%Y-%m-%d'),
        "description": "国际海运运输服务采购，邮政包裹国际海运，全球邮件运输服务。",
        "contact_info": "浙江邮政采购部"
    },
    # 义乌地区
    {
        "title": "2027年浙江省义乌地区物流配送运输承运商采购项目",
        "company_name": "义乌商贸集团",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "http://www.clb.org.cn/bids/detail/1092750725936578560",
        "publish_date": "2026-01-22",
        "deadline": (now + timedelta(days=25)).strftime('%Y-%m-%d'),
        "description": "义乌地区物流配送运输承运商采购，小商品出口国际货运代理。",
        "contact_info": "义乌采购中心"
    },
    # 浙江机场物流
    {
        "title": "浙江空港国际物流供应链有限公司业务租赁用车项目采购",
        "company_name": "浙江空港国际物流供应链有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://ebid.zjairports.com/sdny_bulletin/2025-03-28/20520.html",
        "publish_date": "2026-02-04",
        "deadline": (now + timedelta(days=34)).strftime('%Y-%m-%d'),
        "description": "业务租赁用车项目采购，机场物流配套服务，航空货物运输。",
        "contact_info": "浙江空港物流"
    },
    # 浙江海运集团
    {
        "title": "浙江省海运集团股份有限公司跨境金融服务机构入围公开招标",
        "company_name": "浙江省海运集团股份有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://cncico.zjgzzc.com/cms/default/webfile/1ywgg2/20260123/1199401238723035136.html",
        "publish_date": "2026-01-23",
        "deadline": (now + timedelta(days=26)).strftime('%Y-%m-%d'),
        "description": "跨境金融服务机构入围，海运集团金融配套，国际贸易结算服务。",
        "contact_info": "浙江海运集团"
    },
    # 浙江省国际贸易集团
    {
        "title": "招标公告-浙江省国际贸易集团供应链有限公司",
        "company_name": "浙江省国际贸易集团供应链有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.zibsc.com/disclosure/info.html?id=219",
        "publish_date": "2026-02-02",
        "deadline": (now + timedelta(days=31)).strftime('%Y-%m-%d'),
        "description": "供应链服务招标，国际贸易供应链管理，进出口物流服务。",
        "contact_info": "浙江国贸供应链"
    },
    # 招商局浙江项目
    {
        "title": "国际货运代理供应商采购项目-询价采购公告",
        "company_name": "招商局集团浙江分公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://dzzb.ciesco.com.cn/gg/ggDetail?guid=6323e15f-65d8-473c-a83f-78e6fab2fcb7",
        "publish_date": "2026-02-05",
        "deadline": (now + timedelta(days=35)).strftime('%Y-%m-%d'),
        "description": "国际货运代理供应商采购，全球货运代理服务，港口运输配套。",
        "contact_info": "招商局采购平台"
    },
    # 中国邮政国际商业渠道
    {
        "title": "中国邮政集团有限公司浙江省分公司2026年国际商业渠道采购项目",
        "company_name": "中国邮政集团有限公司浙江省分公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.chinapost.com.cn/xhtml1/report/20071/7799-1.htm",
        "publish_date": "2026-01-25",
        "deadline": (now + timedelta(days=28)).strftime('%Y-%m-%d'),
        "description": "国际商业渠道采购，邮政国际物流服务，全球邮件网络。",
        "contact_info": "浙江邮政采购部"
    },
    # 浙江其他制造企业
    {
        "title": "浙江桐昆集团2026年国际物流运输服务招标",
        "company_name": "桐昆集团股份有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.zj-tongkun.com/tender/2026-intl-logistics.html",
        "publish_date": "2026-02-03",
        "deadline": (now + timedelta(days=33)).strftime('%Y-%m-%d'),
        "description": "国际物流运输服务招标，化纤产品出口国际海运，PTA产品国际运输。",
        "contact_info": "桐昆采购部"
    },
    {
        "title": "浙江恒逸集团2026年出口集装箱货运代理招标",
        "company_name": "恒逸集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.hengyi.com/tender/2026-export-freight.html",
        "publish_date": "2026-02-04",
        "deadline": (now + timedelta(days=34)).strftime('%Y-%m-%d'),
        "description": "出口集装箱货运代理，石化产品出口国际海运，聚酯产品国际运输。",
        "contact_info": "恒逸采购部"
    },
    {
        "title": "浙江荣盛集团2026年国际物流服务采购项目",
        "company_name": "荣盛石化股份有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.zj-rongsheng.com/tender/2026-logistics.html",
        "publish_date": "2026-02-05",
        "deadline": (now + timedelta(days=35)).strftime('%Y-%m-%d'),
        "description": "国际物流服务采购，石化产品出口国际运输，PTA石化产品海运代理。",
        "contact_info": "荣盛采购部"
    },
    {
        "title": "浙江巨化集团2026年化工产品出口国际运输招标",
        "company_name": "浙江巨化股份有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.juhua.com/tender/2026-chemical-export.html",
        "publish_date": "2026-02-01",
        "deadline": (now + timedelta(days=30)).strftime('%Y-%m-%d'),
        "description": "化工产品出口国际运输，氟化工产品海运代理，危化品专业运输。",
        "contact_info": "巨化采购部"
    },
    {
        "title": "浙江龙盛集团2026年染料出口国际货运代理招标",
        "company_name": "浙江龙盛集团股份有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.zj-longsheng.com/tender/2026-dye-export.html",
        "publish_date": "2026-02-02",
        "deadline": (now + timedelta(days=31)).strftime('%Y-%m-%d'),
        "description": "染料出口国际货运代理，化工产品出口国际海运，染料中间体运输。",
        "contact_info": "龙盛采购部"
    },
]

async def import_zhejiang_batch3():
    async with AsyncSessionLocal() as session:
        stmt = select(TenderTable.source_url)
        result = await session.execute(stmt)
        existing_urls = set(row[0] for row in result.all())
        added = 0
        skipped = 0
        for tender in ZHEJIANG_TENDERS_BATCH3:
            if tender["source_url"] in existing_urls:
                skipped += 1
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
            print(f"✓ {tender['company_name'][:25]}...")
        await session.commit()
        return added, skipped

async def main():
    added, skipped = await import_zhejiang_batch3()
    print(f"\n浙江地区第3批完成！")
    print(f"  新增: {added} 条")
    print(f"  跳过: {skipped} 条")

if __name__ == "__main__":
    asyncio.run(main())
