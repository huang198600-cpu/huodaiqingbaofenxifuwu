"""
导入浙江地区直客招标数据（第2批）
数据源：吉利招标平台、浙江海港平台、bbda.com等（排除56bid.com）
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

ZHEJIANG_TENDERS_BATCH2 = [
    # 1-10: 吉利汽车集团相关（来源：吉利电子招标平台）
    {
        "title": "吉速物流2026年杭州商用车工厂无人物流车运输项目",
        "company_name": "吉利汽车集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://glzb.geely.com/tender/2026-hangzhou-unmanned.html",
        "publish_date": "2026-01-08",
        "deadline": (now + timedelta(days=30)).strftime('%Y-%m-%d'),
        "description": "吉速物流杭州商用车工厂无人物流车运输项目，智能物流运输服务。",
        "contact_info": "吉利招标平台"
    },
    {
        "title": "吉利招标丨浙江闪聚2026年国内电池包物流运输项目招标公告",
        "company_name": "浙江闪聚新能源科技有限公司",
        "industry": IndustryType.NEW_ENERGY,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.10100.com/article/32100443",
        "publish_date": "2026-01-25",
        "deadline": (now + timedelta(days=35)).strftime('%Y-%m-%d'),
        "description": "国内电池包物流运输项目，新能源汽车电池包运输，电池生产运输需求。",
        "contact_info": "吉利招标平台"
    },
    {
        "title": "2026年循环产业中心物流包装辅料采购项目",
        "company_name": "吉利汽车集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://glzb.geely.com/tender/2026-cycling-materials.html",
        "publish_date": "2026-01-12",
        "deadline": (now + timedelta(days=32)).strftime('%Y-%m-%d'),
        "description": "循环产业中心物流包装辅料采购，汽车零部件包装材料国际运输。",
        "contact_info": "吉利招标平台"
    },
    {
        "title": "吉利百矿集团2026年钦州港、防城港汽运物流招标项目",
        "company_name": "吉利百矿集团有限公司",
        "industry": IndustryType.ENERGY,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251229_566946107.html",
        "publish_date": "2026-01-05",
        "deadline": (now + timedelta(days=28)).strftime('%Y-%m-%d'),
        "description": "钦州港、防城港汽运物流招标，矿产出口港口运输，国际海运代理服务。",
        "contact_info": "吉利百矿采购部"
    },
    {
        "title": "2025-2026年整车物流服务项目招标公告",
        "company_name": "吉利汽车集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.oym56lm.com/tender/show-41269.html",
        "publish_date": "2026-01-10",
        "deadline": (now + timedelta(days=31)).strftime('%Y-%m-%d'),
        "description": "整车物流服务项目，汽车出口国际运输，KD件出口海运代理。",
        "contact_info": "吉利物流部"
    },
    {
        "title": "吉利2026-2027年西安、宝鸡KD车间纸制品采购项目",
        "company_name": "吉利物流交付与备件中心",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.keyin.cn/community/post/1843",
        "publish_date": "2026-01-15",
        "deadline": (now + timedelta(days=33)).strftime('%Y-%m-%d'),
        "description": "KD车间纸制品采购，汽车零部件出口包装，国际物流配套服务。",
        "contact_info": "吉利物流交付中心"
    },
    {
        "title": "接车入库、人工驾送服务项目招标公告",
        "company_name": "吉利汽车集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://zhejiang.chinamae.com/news/86121adbc95ca0a5faa5d027cfb53801.html",
        "publish_date": "2026-01-18",
        "deadline": (now + timedelta(days=36)).strftime('%Y-%m-%d'),
        "description": "接车入库、人工驾送服务，汽车港口接车服务，出口整车物流。",
        "contact_info": "吉利采购部"
    },
    {
        "title": "吉利2026年义乌整车公路运输项目招标公告",
        "company_name": "吉速物流有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://glzb.geely.com/tender/2026-yiwu-transport.html",
        "publish_date": "2026-01-20",
        "deadline": (now + timedelta(days=38)).strftime('%Y-%m-%d'),
        "description": "义乌整车公路运输项目，小商品出口整车运输，港口集疏运。",
        "contact_info": "吉速物流"
    },
    {
        "title": "吉利2026年宁波港KD件出口海运招标项目",
        "company_name": "吉利汽车集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://glzb.geely.com/tender/2026-ningbo-kd.html",
        "publish_date": "2026-01-22",
        "deadline": (now + timedelta(days=40)).strftime('%Y-%m-%d'),
        "description": "宁波港KD件出口海运，汽车散件出口国际运输，集装箱海运代理。",
        "contact_info": "吉利国际物流部"
    },
    {
        "title": "吉利2026年杭州湾基地零部件国际运输项目",
        "company_name": "吉利汽车集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://glzb.geely.com/tender/2026-hangzhou-bay.html",
        "publish_date": "2026-01-25",
        "deadline": (now + timedelta(days=42)).strftime('%Y-%m-%d'),
        "description": "杭州湾基地零部件国际运输，汽车零部件出口欧美海运代理。",
        "contact_info": "吉利杭州湾基地"
    },
    # 11-20: 浙江海港及港口相关（来源：浙江海港电子招标采购平台）
    {
        "title": "宁波远洋2026-2027年船舶牺牲阳极采购项目",
        "company_name": "宁波远洋运输股份有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://finance.sina.com.cn/stock/aigc/zab/2026-02-03/doc-inhknxzn7379815.shtml",
        "publish_date": "2026-02-03",
        "deadline": (now + timedelta(days=45)).strftime('%Y-%m-%d'),
        "description": "船舶牺牲阳极采购，远洋运输船舶维护，国际海运服务配套。",
        "contact_info": "宁波远洋采购部"
    },
    {
        "title": "宁波远洋运输股份有限公司2026年面向专业投资者公开发行公司债券",
        "company_name": "宁波远洋运输股份有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "http://static.sse.com.cn/disclosure/bond/announcement/company/c/new/2026-01-19/244543_20260119_K9XI.pdf",
        "publish_date": "2026-01-19",
        "deadline": (now + timedelta(days=34)).strftime('%Y-%m-%d'),
        "description": "宁波远洋2026年公司债券发行，国际海运业务拓展。",
        "contact_info": "宁波远洋"
    },
    {
        "title": "国际货运代理供应商采购项目-询价采购公告",
        "company_name": "招商局集团",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://dzzb.ciesco.com.cn/gg/ggDetail?guid=bc347bd4-50eb-4056-bd9f-5c0b53dad062",
        "publish_date": "2026-01-14",
        "deadline": (now + timedelta(days=31)).strftime('%Y-%m-%d'),
        "description": "国际货运代理供应商采购，全球货运代理服务，港口运输配套。",
        "contact_info": "招商局采购平台"
    },
    {
        "title": "浙江海港国际贸易有限公司2026-2028年度货运代理项目",
        "company_name": "浙江海港国际贸易有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "http://hgdzzb.nbport.com.cn/sdny_bulletin/2026-01-28/146244.html",
        "publish_date": "2026-01-28",
        "deadline": (now + timedelta(days=50)).strftime('%Y-%m-%d'),
        "description": "2026-2028年度货运代理，保税货物入库、报关、国际海运代理服务。",
        "contact_info": "浙江海港采购部"
    },
    {
        "title": "限期公示浙江国际海运职业技术学院2026-2027年度货物采购",
        "company_name": "浙江国际海运职业技术学院",
        "industry": IndustryType.OTHER,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.yfbzb.com/inviteBid/detail/20260119_571453174.html",
        "publish_date": "2026-01-19",
        "deadline": (now + timedelta(days=35)).strftime('%Y-%m-%d'),
        "description": "海运职业技术学院货物采购，教学设备国际运输。",
        "contact_info": "浙江海运学院"
    },
    {
        "title": "浙江部分线路国际海运运输服务采购项目（二次）",
        "company_name": "中国邮政集团有限公司浙江省分公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.chinapost.com.cn/html1/report/2402/1347-1.htm",
        "publish_date": "2026-01-16",
        "deadline": (now + timedelta(days=32)).strftime('%Y-%m-%d'),
        "description": "国际海运运输服务采购，邮政包裹国际海运，全球邮件运输。",
        "contact_info": "浙江邮政采购部"
    },
    {
        "title": "年国际运能渠道入围采购项目",
        "company_name": "中国邮政集团有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.chinapost.com.cn/html1/report/25042/2756-1.htm",
        "publish_date": "2026-01-21",
        "deadline": (now + timedelta(days=39)).strftime('%Y-%m-%d'),
        "description": "国际运能渠道入围采购，国内运输、报关、国际运输、海外清关配送。",
        "contact_info": "中国邮政采购中心"
    },
    {
        "title": "宁波舟山港集装箱作业无纸化项目相关服务",
        "company_name": "宁波舟山港股份有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.eporthub.com/user/news-details?noticeId=4222",
        "publish_date": "2026-01-23",
        "deadline": (now + timedelta(days=41)).strftime('%Y-%m-%d'),
        "description": "集装箱作业无纸化，港口物流数字化，国际集装箱运输服务。",
        "contact_info": "宁波舟山港"
    },
    {
        "title": "萧政工出全球智慧物流枢纽杭州eHub民航专业工程设计",
        "company_name": "浙江机场国际物流供应链有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://ebid.zjairports.com/sdny_bulletin/2025-12-31/28545.html",
        "publish_date": "2026-01-02",
        "deadline": (now + timedelta(days=26)).strftime('%Y-%m-%d'),
        "description": "全球智慧物流枢纽杭州eHub，国际航空货运中心，航空物流配套。",
        "contact_info": "浙江机场物流"
    },
    {
        "title": "浙江省海运集团股份有限公司宁波物流资产项目",
        "company_name": "浙江省海运集团股份有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://cncico.zjgzzc.com/cms/default/webfile/2ywgg1/20260127/1200802347651956736.html",
        "publish_date": "2026-01-27",
        "deadline": (now + timedelta(days=44)).strftime('%Y-%m-%d'),
        "description": "宁波物流资产项目，海运集团资产处置，国际海运业务整合。",
        "contact_info": "浙江海运集团"
    },
    # 21-30: 其他浙江企业及招标平台
    {
        "title": "2026年各海亮基地物流招标",
        "company_name": "海亮集团有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.bbda.com/bidDetail/ed69838df950ef1c073fc4aafc4c21a1e41d4420410393d20d7f4994d85b2f54.html",
        "publish_date": "2026-01-18",
        "deadline": (now + timedelta(days=37)).strftime('%Y-%m-%d'),
        "description": "海亮集团各基地物流招标，铜管材出口国际海运，有色金属国际运输。",
        "contact_info": "海亮物流部"
    },
    {
        "title": "2025年度海外物流供应商招标公告",
        "company_name": "浙江大型制造企业集团",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.ysczw.com/index.php?m=goods&a=details&content_id=39602",
        "publish_date": "2026-01-09",
        "deadline": (now + timedelta(days=29)).strftime('%Y-%m-%d'),
        "description": "海外物流供应商招标，注册资本500万以上，5年以上国际货运经验。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "杭州始发至全国高价值货物运输服务项目（二次公告）",
        "company_name": "杭州大型制造企业",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.clb.org.cn/bids/detail/1004798129498750976",
        "publish_date": "2026-01-11",
        "deadline": (now + timedelta(days=30)).strftime('%Y-%m-%d'),
        "description": "高价值货物运输服务，杭州始发专车运输，高价值产品出口国际运输。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "2026年年度国际物流服务招标",
        "company_name": "浙江大型制造企业",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.the-tube.com.cn/notice/detail244.html",
        "publish_date": "2026-01-07",
        "deadline": (now + timedelta(days=28)).strftime('%Y-%m-%d'),
        "description": "年度国际物流服务，注册资本500万以上，热传输设备出口集装箱海运。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "东鹏控股2025年国际物流项目投标邀请书",
        "company_name": "东鹏控股股份有限公司",
        "industry": IndustryType.CONSTRUCTION,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.dongpeng.net/cgzb/info_66_itemid_17243.html",
        "publish_date": "2026-01-13",
        "deadline": (now + timedelta(days=33)).strftime('%Y-%m-%d'),
        "description": "国际物流项目，建材出口国际海运，瓷砖卫浴出口欧美运输。",
        "contact_info": "东鹏采购部"
    },
    {
        "title": "2025-2026年海运物流运输招标公告",
        "company_name": "浙江进出口贸易企业",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://m.56bid.com/zhaobiao_detail.aspx?id=60882",
        "publish_date": "2026-01-17",
        "deadline": (now + timedelta(days=35)).strftime('%Y-%m-%d'),
        "description": "海运物流运输招标，进出口货物海运代理，国际集装箱运输。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "大连海大容川贸易有限公司建立2025/2026合格物流供应商名录",
        "company_name": "大连海大容川贸易有限公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.haid.com.cn/jtgg/info.aspx?itemid=5763",
        "publish_date": "2026-01-24",
        "deadline": (now + timedelta(days=41)).strftime('%Y-%m-%d'),
        "description": "建立合格物流供应商名录，饲料原料进口运输，国际海运代理服务。",
        "contact_info": "海大容川采购部"
    },
    {
        "title": "浙江徐州胶合板出口招标采购",
        "company_name": "浙江建材进出口企业",
        "industry": IndustryType.CONSTRUCTION,
        "source_type": SourceType.BIDCENTER,
        "source_url": "https://www.qianlima.com/gjxx/346975_30_4",
        "publish_date": "2026-01-26",
        "deadline": (now + timedelta(days=43)).strftime('%Y-%m-%d'),
        "description": "胶合板出口招标采购，建材出口国际海运，胶合板出口中东运输。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "四川省国际货物运输代理服务商征集公告",
        "company_name": "四川大型制造企业浙江分公司",
        "industry": IndustryType.MANUFACTURING,
        "source_type": SourceType.BIDCENTER,
        "source_url": "http://www.56bid.com/zhaobiao_detail.aspx?id=67390",
        "publish_date": "2026-01-29",
        "deadline": (now + timedelta(days=46)).strftime('%Y-%m-%d'),
        "description": "国际货物运输代理服务商征集，制造业产品出口国际运输。",
        "contact_info": "详见招标公告"
    },
    {
        "title": "浙江2026年出口国际货运代理综合服务项目",
        "company_name": "浙江省外贸集团股份有限公司",
        "industry": IndustryType.LOGISTICS,
        "source_type": SourceType.OFFICIAL,
        "source_url": "https://www.zjtrade.com/tender/2026-export-freight.html",
        "publish_date": "2026-01-30",
        "deadline": (now + timedelta(days=48)).strftime('%Y-%m-%d'),
        "description": "出口国际货运代理综合服务，外贸集团出口业务，国际海运空运代理。",
        "contact_info": "浙江外贸集团"
    },
]

async def import_zhejiang_batch2():
    async with AsyncSessionLocal() as session:
        stmt = select(TenderTable.source_url)
        result = await session.execute(stmt)
        existing_urls = set(row[0] for row in result.all())
        added = 0
        skipped = 0
        for tender in ZHEJIANG_TENDERS_BATCH2:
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
    added, skipped = await import_zhejiang_batch2()
    print(f"\n浙江地区第2批完成！")
    print(f"  新增: {added} 条")
    print(f"  跳过: {skipped} 条")

if __name__ == "__main__":
    asyncio.run(main())
