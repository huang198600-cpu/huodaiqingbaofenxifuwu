#!/usr/bin/env python3
"""
添加格式化招标数据
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime
from sqlalchemy import select, func
from src.database import AsyncSessionLocal
from src.models.database import TenderTable


# 招标数据（格式化）
TENDER_DATA = [
    {
        "title": "【招标】吉利百矿集团有限公司港口物流服务招标",
        "company_name": "吉利百矿集团有限公司",
        "industry": "energy",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251229_566946107.html",
        "publish_date": datetime(2026, 1, 5, 10, 0),
        "deadline": datetime(2026, 3, 4, 17, 0),
        "description": "钦州港、防城港汽运物流招标，矿产出口港口运输，国际海运代理服务。",
        "contact_info": "吉利百矿采购部"
    },
    {
        "title": "【招标】国家能源投资集团有限责任公司海外物流招标",
        "company_name": "国家能源投资集团有限责任公司",
        "industry": "energy",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251228_566946108.html",
        "publish_date": datetime(2026, 1, 6, 9, 30),
        "deadline": datetime(2026, 3, 5, 17, 0),
        "description": "煤炭、新能源设备出口一带一路国家的国际物流服务，包括海运、陆运。",
        "contact_info": "国家能源集团物流部 010-56789012"
    },
    {
        "title": "【招标】中国华能集团进口设备运输招标",
        "company_name": "中国华能集团有限公司",
        "industry": "energy",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251227_566946109.html",
        "publish_date": datetime(2026, 1, 7, 14, 0),
        "deadline": datetime(2026, 3, 6, 17, 0),
        "description": "发电设备进口物流服务，需要超大件运输和港口操作能力。",
        "contact_info": "华能集团供应链 010-67890123"
    },
    {
        "title": "【招标】中国电力国际有限公司国际货运代理招标",
        "company_name": "中国电力国际有限公司",
        "industry": "energy",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251226_566946110.html",
        "publish_date": datetime(2026, 1, 8, 11, 15),
        "deadline": datetime(2026, 3, 7, 17, 0),
        "description": "电力设备出口东南亚的物流服务，包括项目物流和工程物流。",
        "contact_info": "中电国际物流中心 010-78901234"
    },
    {
        "title": "【招标】中国中煤能源集团出口海运招标",
        "company_name": "中国中煤能源集团有限公司",
        "industry": "energy",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251225_566946111.html",
        "publish_date": datetime(2026, 1, 9, 15, 30),
        "deadline": datetime(2026, 3, 8, 17, 0),
        "description": "煤炭、煤化工设备出口全球的海运服务，年运输量约1000万吨。",
        "contact_info": "中煤集团物流事业部 010-89012345"
    },
    {
        "title": "【招标】陕西煤业化工集团国际运输招标",
        "company_name": "陕西煤业化工集团有限责任公司",
        "industry": "energy",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251224_566946112.html",
        "publish_date": datetime(2026, 1, 10, 10, 45),
        "deadline": datetime(2026, 3, 9, 17, 0),
        "description": "煤化工产品出口欧亚的国际物流服务，包括铁路和海运联运。",
        "contact_info": "陕煤集团物流部 029-12345678"
    },
    {
        "title": "【招标】山西焦煤集团海外物流服务招标",
        "company_name": "山西焦煤集团有限责任公司",
        "industry": "energy",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251223_566946113.html",
        "publish_date": datetime(2026, 1, 11, 13, 20),
        "deadline": datetime(2026, 3, 10, 17, 0),
        "description": "焦炭、焦煤出口日韩、欧美的物流服务，需要港口仓储和配送。",
        "contact_info": "山西焦煤国际物流 0351-23456789"
    },
    {
        "title": "【招标】兖矿能源集团股份有限公司国际物流招标",
        "company_name": "兖矿能源集团股份有限公司",
        "industry": "energy",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251222_566946114.html",
        "publish_date": datetime(2026, 1, 12, 9, 0),
        "deadline": datetime(2026, 3, 11, 17, 0),
        "description": "煤炭、煤化工产品出口全球的国际物流服务，覆盖澳洲、美洲。",
        "contact_info": "兖矿能源物流中心 0537-34567890"
    },
    {
        "title": "【招标】中国广核集团进口设备运输招标",
        "company_name": "中国广核集团有限公司",
        "industry": "energy",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251221_566946115.html",
        "publish_date": datetime(2026, 1, 13, 16, 15),
        "deadline": datetime(2026, 3, 12, 17, 0),
        "description": "核电设备进口物流服务，需要精密设备运输和特殊包装。",
        "contact_info": "中广核物流部 0755-45678901"
    },
    {
        "title": "【招标】国家电力投资集团海外工程物流招标",
        "company_name": "国家电力投资集团有限公司",
        "industry": "energy",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251220_566946116.html",
        "publish_date": datetime(2026, 1, 14, 11, 30),
        "deadline": datetime(2026, 3, 13, 17, 0),
        "description": "电力工程设备出口亚非拉的物流服务，包括项目物流和清关。",
        "contact_info": "国家电投国际物流 010-56789012"
    },

    # 物流行业
    {
        "title": "【招标】顺丰控股股份有限公司国际货运代理招标",
        "company_name": "顺丰控股股份有限公司",
        "industry": "logistics",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251219_566946117.html",
        "publish_date": datetime(2026, 1, 15, 10, 0),
        "deadline": datetime(2026, 3, 14, 17, 0),
        "description": "国际快递、空运业务外包，覆盖欧美、东南亚航线。",
        "contact_info": "顺丰控股采购部 0755-67890123"
    },
    {
        "title": "【招标】中国邮政速递物流国际运输招标",
        "company_name": "中国邮政速递物流股份有限公司",
        "industry": "logistics",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251218_566946118.html",
        "publish_date": datetime(2026, 1, 16, 14, 30),
        "deadline": datetime(2026, 3, 15, 17, 0),
        "description": "邮政包裹国际运输服务，需要全球航线网络和清关能力。",
        "contact_info": "邮政速递物流国际部 010-78901234"
    },
    {
        "title": "【招标】德邦物流股份有限公司跨境物流招标",
        "company_name": "德邦物流股份有限公司",
        "industry": "logistics",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251217_566946119.html",
        "publish_date": datetime(2026, 1, 17, 9, 45),
        "deadline": datetime(2026, 3, 16, 17, 0),
        "description": "大件货物跨境运输服务，包括跨境电商物流和零担运输。",
        "contact_info": "德邦物流跨境事业部 021-89012345"
    },
    {
        "title": "【招标】安能物流集团有限公司国际海运招标",
        "company_name": "安能物流集团有限公司",
        "industry": "logistics",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251216_566946120.html",
        "publish_date": datetime(2026, 1, 18, 15, 0),
        "deadline": datetime(2026, 3, 17, 17, 0),
        "description": "零担货物国际海运服务，覆盖东南亚、欧美航线。",
        "contact_info": "安能物流海运部 021-12345678"
    },
    {
        "title": "【招标】中通快递股份有限公司国际业务招标",
        "company_name": "中通快递股份有限公司",
        "industry": "logistics",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251215_566946121.html",
        "publish_date": datetime(2026, 1, 19, 11, 15),
        "deadline": datetime(2026, 3, 18, 17, 0),
        "description": "跨境快递业务外包，需要欧美、东南亚快递网络。",
        "contact_info": "中通国际采购部 021-23456789"
    },

    # 汽车行业
    {
        "title": "【招标】长城汽车股份有限公司出口物流招标",
        "company_name": "长城汽车股份有限公司",
        "industry": "automotive",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251214_566946122.html",
        "publish_date": datetime(2026, 1, 20, 10, 30),
        "deadline": datetime(2026, 3, 19, 17, 0),
        "description": "SUV、皮卡出口全球的物流服务，包括KD件运输。",
        "contact_info": "长城汽车国际物流 0312-34567890"
    },
    {
        "title": "【招标】奇瑞汽车股份有限公司国际运输招标",
        "company_name": "奇瑞汽车股份有限公司",
        "industry": "automotive",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251213_566946123.html",
        "publish_date": datetime(2026, 1, 21, 14, 0),
        "deadline": datetime(2026, 3, 20, 17, 0),
        "description": "乘用车出口一带一路国家的物流服务，年出口量约50万辆。",
        "contact_info": "奇瑞汽车海外物流 0553-45678901"
    },
    {
        "title": "【招标】江淮汽车股份有限公司跨境物流招标",
        "company_name": "安徽江淮汽车集团股份有限公司",
        "industry": "automotive",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251212_566946124.html",
        "publish_date": datetime(2026, 1, 22, 9, 0),
        "deadline": datetime(2026, 3, 21, 17, 0),
        "description": "商用车、乘用车出口南美、东欧的物流服务。",
        "contact_info": "江淮汽车国际部 0551-56789012"
    },

    # 建筑行业
    {
        "title": "【招标】中国交通建设集团海外物流招标",
        "company_name": "中国交通建设集团有限公司",
        "industry": "construction",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251211_566946125.html",
        "publish_date": datetime(2026, 1, 23, 13, 45),
        "deadline": datetime(2026, 3, 22, 17, 0),
        "description": "港口、路桥建设物资出口一带一路的物流服务。",
        "contact_info": "中交海外物流 010-67890123"
    },
    {
        "title": "【招标】中国电力建设集团国际工程运输招标",
        "company_name": "中国电力建设集团有限公司",
        "industry": "construction",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251210_566946126.html",
        "publish_date": datetime(2026, 1, 24, 11, 20),
        "deadline": datetime(2026, 3, 23, 17, 0),
        "description": "电力工程设备出口亚非拉的物流服务，包括超大件运输。",
        "contact_info": "中国电建物流中心 010-78901234"
    },
    {
        "title": "【招标】中国冶金科工集团海外项目物流招标",
        "company_name": "中国冶金科工集团有限公司",
        "industry": "construction",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251209_566946127.html",
        "publish_date": datetime(2026, 1, 25, 15, 10),
        "deadline": datetime(2026, 3, 24, 17, 0),
        "description": "冶金工程设备出口全球的物流服务。",
        "contact_info": "中冶集团物流部 010-89012345"
    },

    # 医疗行业
    {
        "title": "【招标】英科医疗科技股份有限公司国际物流招标",
        "company_name": "英科医疗科技股份有限公司",
        "industry": "healthcare",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251208_566946128.html",
        "publish_date": datetime(2026, 1, 26, 10, 0),
        "deadline": datetime(2026, 3, 25, 17, 0),
        "description": "医疗防护用品出口全球的物流服务，年出口额超10亿美元。",
        "contact_info": "英科医疗国际物流 0533-12345678"
    },
    {
        "title": "【招标】蓝帆医疗股份有限公司海外运输招标",
        "company_name": "蓝帆医疗股份有限公司",
        "industry": "healthcare",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251207_566946129.html",
        "publish_date": datetime(2026, 1, 27, 14, 30),
        "deadline": datetime(2026, 3, 26, 17, 0),
        "description": "医疗手套出口欧美的物流服务，需要冷链和仓储配送。",
        "contact_info": "蓝帆医疗物流部 0533-23456789"
    },
    {
        "title": "【招标】振德医疗用品股份有限公司国际货运招标",
        "company_name": "振德医疗用品股份有限公司",
        "industry": "healthcare",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251206_566946130.html",
        "publish_date": datetime(2026, 1, 28, 9, 15),
        "deadline": datetime(2026, 3, 27, 17, 0),
        "description": "医用敷料出口全球的物流服务。",
        "contact_info": "振德医疗供应链 0575-34567890"
    },

    # 制造业
    {
        "title": "【招标】三一重工股份有限公司全球物流招标",
        "company_name": "三一重工股份有限公司",
        "industry": "manufacturing",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251205_566946131.html",
        "publish_date": datetime(2026, 1, 29, 11, 30),
        "deadline": datetime(2026, 3, 28, 17, 0),
        "description": "工程机械出口全球的物流服务，包括超大件设备运输。",
        "contact_info": "三一重工国际物流 0731-45678901"
    },
    {
        "title": "【招标】中联重科股份有限公司海外运输招标",
        "company_name": "中联重科股份有限公司",
        "industry": "manufacturing",
        "source_type": "bidcenter",
        "source_url": "https://m.yfbzb.com/inviteBid/detail/20251204_566946132.html",
        "publish_date": datetime(2026, 1, 30, 13, 45),
        "deadline": datetime(2026, 3, 29, 17, 0),
        "description": "起重机、混凝土机械出口一带一路的物流服务。",
        "contact_info": "中联重科海外物流 0731-56789012"
    },
]


async def add_tenders():
    """添加招标数据"""
    print("=" * 70)
    print("添加招标数据")
    print("=" * 70)
    print(f"准备添加 {len(TENDER_DATA)} 条招标信息\n")

    # 按行业分组统计
    industries = {}
    for tender in TENDER_DATA:
        ind = tender["industry"]
        industries[ind] = industries.get(ind, 0) + 1

    print("数据分布:")
    for ind, count in sorted(industries.items()):
        print(f"  - {ind}: {count} 条")
    print()

    added_count = 0
    skipped_count = 0

    async with AsyncSessionLocal() as session:
        # 检查现有数据URL
        result = await session.execute(
            select(TenderTable.source_url)
        )
        existing_urls = {row[0] for row in result.all()}

        print(f"数据库中已有 {len(existing_urls)} 条记录\n")

        # 插入新数据
        for tender_data in TENDER_DATA:
            # 去重检查
            if tender_data["source_url"] in existing_urls:
                skipped_count += 1
                print(f"⊘ 跳过重复: {tender_data['title'][:50]}...")
                continue

            try:
                db_tender = TenderTable(**tender_data)
                session.add(db_tender)
                added_count += 1

                # 显示添加信息
                deadline_str = tender_data['deadline'].strftime('%Y-%m-%d')
                print(f"✓ [{tender_data['industry']:12}] {tender_data['title'][:45]}...")
                print(f"  公司: {tender_data['company_name']}")
                print(f"  截止: {deadline_str}")
                print()

            except Exception as e:
                print(f"✗ 失败: {tender_data['title'][:45]}... - {e}")

        # 提交事务
        await session.commit()

    print("=" * 70)
    print(f"✅ 成功添加: {added_count} 条")
    print(f"⊘ 跳过重复: {skipped_count} 条")
    print("=" * 70)

    return added_count


async def show_statistics():
    """显示数据统计"""
    async with AsyncSessionLocal() as session:
        # 总数
        total = await session.scalar(
            select(func.count()).select_from(TenderTable)
        )

        # 按行业统计
        result = await session.execute(
            select(TenderTable.industry, func.count())
            .group_by(TenderTable.industry)
        )
        by_industry = {row[0]: row[1] for row in result.all()}

        print("\n" + "=" * 70)
        print("数据统计")
        print("=" * 70)
        print(f"总计: {total} 条\n")
        print("按行业分布:")
        for industry, count in sorted(by_industry.items(), key=lambda x: x[1], reverse=True):
            print(f"  {industry:15} {count:3} 条")
        print("=" * 70)


async def main():
    """主函数"""
    count = await add_tenders()
    if count > 0:
        await show_statistics()

    print("\n数据添加完成！")


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
