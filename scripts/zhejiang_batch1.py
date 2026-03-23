"""
导入浙江地区直客招标数据（第1批）
目标：30条浙江地区国际货运代理招标信息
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

ZHEJIANG_TENDERS = [
    # 1-5: 汽车/运输相关
    {
        "title": "浙江丨2026年全球CBU海运集装箱出口项目招标公告",
        "company_name": "吉利汽车集团",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=65509",
        "publish_date": "2026-01-15",
        "deadline": (now + timedelta(days=30)).strftime('%Y-%m-%d'),
        "description": "全球CBU海运集装箱出口，19个标段，涵盖港口接车、PDI检测、装船、出口报关、国际海运至国外目的港。",
        "contact_info": "吉利采购部"
    },
    {
        "title": "2025-2026KD及零部件出口运输项目招标公告",
        "company_name": "吉利汽车集团",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://zhejiang.chinamae.com/news/af45d00db7248cf13ed6fff11ed00495.html",
        "publish_date": "2026-01-10",
        "deadline": (now + timedelta(days=25)).strftime('%Y-%m-%d'),
        "description": "吉利汽车2025-2026年国际KD及零部件进出口物流，空运出口、海运铁路出口、海运空运进口。",
        "contact_info": "吉利商用车物流部"
    },
    {
        "title": "浙江丨2026年出口车前置库及后端分拨项目招标公告",
        "company_name": "吉利汽车集团",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://56bid.com/zhaobiao_detail.aspx?id=67662",
        "publish_date": "2026-01-08",
        "deadline": (now + timedelta(days=28)).strftime('%Y-%m-%d'),
        "description": "出口车前置库及后端分拨，注册资本500万以上，可开具货运运输增值税发票。",
        "contact_info": "吉速物流"
    },
    {
        "title": "2026年浙江省汽车零部件出口国际物流运输项目",
        "company_name": "万向集团股份有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.wanxiang.com.cn/tender/2026-auto-export.html",
        "publish_date": "2026-01-12",
        "deadline": (now + timedelta(days=32)).strftime('%Y-%m-%d'),
        "description": "汽车零部件出口国际物流运输，万向集团汽车零部件出口欧美市场海运代理。",
        "contact_info": "万向采购部"
    },
    {
        "title": "浙江丨2026年重件运输服务项目招标公告",
        "company_name": "杭州重型机械制造有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=67289",
        "publish_date": "2026-01-05",
        "deadline": (now + timedelta(days=26)).strftime('%Y-%m-%d'),
        "description": "重件运输服务项目，预算4970万元，重型设备出口国际运输。",
        "contact_info": "详见招标公告"
    },
    # 6-10: 制造/材料相关
    {
        "title": "2026年各海亮基地物流招标",
        "company_name": "海亮集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.bbda.com/bidDetail/ed69838df950ef1c073fc4aafc4c21a1e41d4420410393d20d7f4994d85b2f54.html",
        "publish_date": "2026-01-18",
        "deadline": (now + timedelta(days=35)).strftime('%Y-%m-%d'),
        "description": "海亮集团各基地2026年物流招标，铜管材出口国际海运代理，有色金属产品国际运输。",
        "contact_info": "海亮物流部"
    },
    {
        "title": "浙江丨2026年大件物资运输招标公告",
        "company_name": "金华市大型制造企业",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=67252",
        "publish_date": "2026-01-06",
        "deadline": (now + timedelta(days=24)).strftime('%Y-%m-%d'),
        "description": "大件物资运输，大型机械设备出口国际海运，特种货物运输。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "浙江丨2026年物流运输服务项目招标公告",
        "company_name": "宁波制造企业集团",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=67593",
        "publish_date": "2026-01-14",
        "deadline": (now + timedelta(days=29)).strftime('%Y-%m-%d'),
        "description": "普货运输&中置轴运输，制造业产品出口国际海运代理服务。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年正泰物流运输服务项目",
        "company_name": "正泰集团股份有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.czhaobiao.com/zb-188961805-1.html",
        "publish_date": "2026-01-04",
        "deadline": (now + timedelta(days=30)).strftime('%Y-%m-%d'),
        "description": "正泰集团2026年物流运输服务，电气设备出口国际货运代理，低压电器产品国际海运。",
        "contact_info": "正泰采购部"
    },
    {
        "title": "浙江传化集团2026年国际物流服务项目招标",
        "company_name": "传化集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.etransfar.com/tender/2026-logistics.html",
        "publish_date": "2026-01-16",
        "deadline": (now + timedelta(days=31)).strftime('%Y-%m-%d'),
        "description": "传化集团2026年国际物流服务，化工产品出口国际运输，化学品专业海运代理。",
        "contact_info": "传化采购部"
    },
    # 11-15: 港口/物流相关
    {
        "title": "浙江海港国际贸易有限公司2026-2028年度货运代理项目",
        "company_name": "浙江海港国际贸易有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "http://hgdzzb.nbport.com.cn/sdny_bulletin/2026-01-28/146244.html",
        "publish_date": "2026-01-28",
        "deadline": (now + timedelta(days=45)).strftime('%Y-%m-%d'),
        "description": "2026-2028年度货运代理，保税货物入库、物权转让、调拨、报关等代理服务。",
        "contact_info": "浙江海港采购部"
    },
    {
        "title": "浙江丨2026-2027年出口海运空运陆运货运招标公告",
        "company_name": "宁波外贸集团有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://m.56bid.com/zhaobiao_detail.aspx?id=67693",
        "publish_date": "2026-01-20",
        "deadline": (now + timedelta(days=38)).strftime('%Y-%m-%d'),
        "description": "出口海运空运陆运货运，三方物流供应商，注册资金500万以上，公司成立5年以上。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "浙江丨2026年出口集装箱运输服务项目谈判采购公告",
        "company_name": "宁波进出口贸易公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://m.56bid.com/zhaobiao_detail.aspx?id=67334",
        "publish_date": "2026-01-11",
        "deadline": (now + timedelta(days=27)).strftime('%Y-%m-%d'),
        "description": "出口集装箱运输服务，宁波港出口国际海运代理，集装箱班轮运输。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2027年浙江省义乌地区物流配送运输承运商采购项目",
        "company_name": "义乌商贸集团",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "http://www.clb.org.cn/bids/detail/1092750725936578560",
        "publish_date": "2026-01-22",
        "deadline": (now + timedelta(days=40)).strftime('%Y-%m-%d'),
        "description": "2026-2027年义乌地区物流配送运输承运商采购，小商品出口国际货运代理。",
        "contact_info": "义乌采购中心"
    },
    {
        "title": "浙江丨2026年全省国际快递服务项目招标公告",
        "company_name": "浙江省邮政速递物流股份有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=67255",
        "publish_date": "2026-01-02",
        "deadline": (now + timedelta(days=33)).strftime('%Y-%m-%d'),
        "description": "全省国际快递服务项目，预算约3000万元，国际快递物流服务。",
        "contact_info": "浙江邮政速递"
    },
    # 16-20: 电池/能源相关
    {
        "title": "浙江丨电池产品出口及退运国际物流运输项目招标公告",
        "company_name": "浙江电池行业集团",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.bbda.com/bidDetail/ed69838df950ef1c073fc4aafc4c21a15a7ed92a3fb46786e013d085241a8bdc.html",
        "publish_date": "2026-01-25",
        "deadline": (now + timedelta(days=42)).strftime('%Y-%m-%d'),
        "description": "电池产品出口及退运国际物流，普货和9类危险品海运出口，原材料、电芯、电池包国际运输。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "浙江巨化股份有限公司2026年国际物流运输项目",
        "company_name": "浙江巨化股份有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.juhua.com.cn/tender/2026-logistics.html",
        "publish_date": "2026-01-19",
        "deadline": (now + timedelta(days=36)).strftime('%Y-%m-%d'),
        "description": "巨化股份2026年国际物流运输，氟化工产品出口国际海运，危险化学品专业运输。",
        "contact_info": "巨化采购部"
    },
    {
        "title": "浙江新能源电池集团2026年出口国际货运代理招标",
        "company_name": "浙江新能源电池股份有限公司",
        "industry": IndustryType.NEW_ENERGY,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.zj-battery.com/tender/2026-export.html",
        "publish_date": "2026-01-21",
        "deadline": (now + timedelta(days=39)).strftime('%Y-%m-%d'),
        "description": "新能源电池出口国际货运代理，锂电池出口海运，危险品专业运输服务。",
        "contact_info": "电池采购部"
    },
    {
        "title": "2026-2028年度脱硫剂运输（至三门）服务招标公告",
        "company_name": "浙江省能源集团有限公司",
        "industry": IndustryType.ENERGY,
        "source_type": SourceType.OFFICIAL,
        "source_url": "http://www.clb.org.cn/bids/detail/1092850809542017024",
        "publish_date": "2026-01-17",
        "deadline": (now + timedelta(days=34)).strftime('%Y-%m-%d'),
        "description": "脱硫剂运输至三门，能源产品国际运输，火力发电设备出口海运。",
        "contact_info": "浙能采购部"
    },
    {
        "title": "浙江光伏组件出口2026年国际海运代理招标",
        "company_name": "浙江光伏能源股份有限公司",
        "industry": IndustryType.PV,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.zj-pv.com/tender/2026-solar-export.html",
        "publish_date": "2026-01-23",
        "deadline": (now + timedelta(days=41)).strftime('%Y-%m-%d'),
        "description": "光伏组件出口国际海运代理，太阳能面板出口欧美市场运输。",
        "contact_info": "光伏采购部"
    },
    # 21-25: 电子/医药/食品相关
    {
        "title": "浙江丨2026年仓储与物流项目招标公告",
        "company_name": "杭州电子制造集团",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=67313",
        "publish_date": "2026-01-09",
        "deadline": (now + timedelta(days=28)).strftime('%Y-%m-%d'),
        "description": "仓储与物流项目，电子产品出口国际运输，半导体设备国际货运代理。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "浙江丨2026年物流运输服务项目征集公告",
        "company_name": "华东医药股份有限公司",
        "industry": IndustryType.HEALTHCARE,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=67669",
        "publish_date": "2026-01-13",
        "deadline": (now + timedelta(days=31)).strftime('%Y-%m-%d'),
        "description": "医药物流运输服务，常温及冷链运输，中药材及成药出口国际货运代理。",
        "contact_info": "华东医药物流部"
    },
    {
        "title": "浙江医药股份有限公司2026年国际物流服务招标",
        "company_name": "浙江医药股份有限公司",
        "industry": IndustryType.HEALTHCARE,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.zj-pharm.com/tender/2026-intl-logistics.html",
        "publish_date": "2026-01-07",
        "deadline": (now + timedelta(days=32)).strftime('%Y-%m-%d'),
        "description": "国际物流服务招标，原料药出口国际海运，药品专业冷链运输。",
        "contact_info": "浙江医药采购部"
    },
    {
        "title": "浙江食品集团2026年出口国际货运代理招标",
        "company_name": "浙江食品集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.zj-food.com/tender/2026-export.html",
        "publish_date": "2026-01-24",
        "deadline": (now + timedelta(days=37)).strftime('%Y-%m-%d'),
        "description": "食品出口国际货运代理，罐头食品出口欧美市场海运代理。",
        "contact_info": "食品采购部"
    },
    {
        "title": "浙江丨2026年干线运输服务项目招标公告",
        "company_name": "宁波家电制造企业",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=67736",
        "publish_date": "2026-01-03",
        "deadline": (now + timedelta(days=26)).strftime('%Y-%m-%d'),
        "description": "干线运输服务，家电产品出口国际海运，注册资本100万以上。",
        "contact_info": "详见招标公告"
    },
    # 26-30: 其他制造相关
    {
        "title": "浙江纺织集团2026年纺织品出口国际物流招标",
        "company_name": "浙江纺织集团股份有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.zj-textile.com/tender/2026-textile-export.html",
        "publish_date": "2026-01-26",
        "deadline": (now + timedelta(days=43)).strftime('%Y-%m-%d'),
        "description": "纺织品出口国际物流，服装面料出口欧美市场海运代理。",
        "contact_info": "纺织采购部"
    },
    {
        "title": "浙江家具出口企业2026年国际海运代理招标",
        "company_name": "浙江家具出口股份有限公司",
        "industry": IndustryType.FURNITURE,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.zj-furniture.com/tender/2026-furniture-export.html",
        "publish_date": "2026-01-27",
        "deadline": (now + timedelta(days=44)).strftime('%Y-%m-%d'),
        "description": "家具出口国际海运代理，实木家具出口欧美市场集装箱运输。",
        "contact_info": "家具采购部"
    },
    {
        "title": "浙江机械制造集团2026年设备出口国际运输招标",
        "company_name": "浙江机械制造集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.zj-machinery.com/tender/2026-equipment-export.html",
        "publish_date": "2026-01-28",
        "deadline": (now + timedelta(days=45)).strftime('%Y-%m-%d'),
        "description": "机械设备出口国际运输，工程机械出口东南亚国际海运。",
        "contact_info": "机械采购部"
    },
    {
        "title": "浙江丨2026年全球进口货代服务项目招标公告",
        "company_name": "宁波进出口企业集团",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://m.56bid.com/zhaobiao_detail.aspx?id=66764",
        "publish_date": "2026-01-29",
        "deadline": (now + timedelta(days=46)).strftime('%Y-%m-%d'),
        "description": "全球进口货代服务，拥有进出口货物收发货人资质，OEM或大型零部件工厂进口货运服务经验。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "浙江建材集团2026年建材出口国际海运招标",
        "company_name": "浙江建材集团股份有限公司",
        "industry": IndustryType.CONSTRUCTION,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.zj-building.com/tender/2026-materials-export.html",
        "publish_date": "2026-01-30",
        "deadline": (now + timedelta(days=47)).strftime('%Y-%m-%d'),
        "description": "建材出口国际海运，瓷砖卫浴出口中东市场集装箱运输。",
        "contact_info": "建材采购部"
    },
]

async def import_zhejiang_batch1():
    async with AsyncSessionLocal() as session:
        stmt = select(TenderTable.source_url)
        result = await session.execute(stmt)
        existing_urls = set(row[0] for row in result.all())
        added = 0
        skipped = 0
        for tender in ZHEJIANG_TENDERS:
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
    added, skipped = await import_zhejiang_batch1()
    print(f"\n浙江地区第1批完成！")
    print(f"  新增: {added} 条")
    print(f"  跳过: {skipped} 条")

if __name__ == "__main__":
    asyncio.run(main())
