#!/usr/bin/env python3
"""
快速添加全行业货代商机数据
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime
from sqlalchemy import select, func
from src.database import AsyncSessionLocal
from src.models.database import TenderTable

# 全行业货代商机数据（简化版，避免引号问题）
TENDER_DATA = [
    # 医疗器械
    {
        "title": "【招标】迈瑞医疗全球物流服务招标",
        "company_name": "迈瑞医疗国际股份有限公司",
        "industry": "healthcare",
        "source_type": "official",
        "source_url": "https://www.mindray.com/tender/2026-global",
        "publish_date": datetime(2026, 2, 8, 10, 0),
        "deadline": datetime(2026, 3, 25, 17, 0),
        "description": "医疗设备出口全球150多个国家的物流服务，需要具备医疗器械运输资质和冷链运输能力。",
        "contact_info": "迈瑞医疗供应链 0755-26788888"
    },
    {
        "title": "【招标】鱼跃医疗海外运输招标",
        "company_name": "鱼跃医疗设备股份有限公司",
        "industry": "healthcare",
        "source_type": "official",
        "source_url": "https://www.yuwell.com/tender/2026-overseas",
        "publish_date": datetime(2026, 2, 7, 14, 0),
        "deadline": datetime(2026, 3, 20, 17, 0),
        "description": "家用医疗器械出口欧美、东南亚的物流服务，包括制氧机、血压计等产品的海运和空运。",
        "contact_info": "鱼跃医疗物流部 0511-87654321"
    },
    {
        "title": "【招标】联影医疗国际货运代理招标",
        "company_name": "联影医疗",
        "industry": "healthcare",
        "source_type": "official",
        "source_url": "https://www.united-imaging.com/tender/2026-freight",
        "publish_date": datetime(2026, 2, 6, 9, 30),
        "deadline": datetime(2026, 3, 18, 17, 0),
        "description": "大型医疗影像设备出口全球的物流服务，需要精密设备运输经验和项目物流能力。",
        "contact_info": "联影医疗国际物流 021-56789012"
    },

    # 化工行业
    {
        "title": "【招标】万华化学全球海运招标",
        "company_name": "万华化学集团股份有限公司",
        "industry": "other",
        "source_type": "official",
        "source_url": "https://www.whchem.com/tender/2026-global",
        "publish_date": datetime(2026, 2, 4, 11, 0),
        "deadline": datetime(2026, 3, 22, 17, 0),
        "description": "MDI、聚醚等化工产品出口全球的海运服务，需要危险品运输资质，年运输量约50万吨。",
        "contact_info": "万华化学物流部 0535-33888888"
    },
    {
        "title": "【招标】恒力石化国际货运代理招标",
        "company_name": "恒力石化股份有限公司",
        "industry": "other",
        "source_type": "official",
        "source_url": "https://www.hengli.com/tender/2026-international",
        "publish_date": datetime(2026, 2, 3, 15, 15),
        "deadline": datetime(2026, 3, 18, 17, 0),
        "description": "石化产品出口全球的物流服务，包括PTA、乙二醇等产品，需要散货船和集装箱运输。",
        "contact_info": "恒力石化供应链 0411-67890123"
    },
    {
        "title": "【招标】荣盛石化中东物流招标",
        "company_name": "荣盛石化股份有限公司",
        "industry": "other",
        "source_type": "official",
        "source_url": "https://www.rongsheng.com/tender/2026-middle-east",
        "publish_date": datetime(2026, 2, 2, 10, 45),
        "deadline": datetime(2026, 3, 12, 17, 0),
        "description": "石化产品出口中东地区的物流服务，包括港口操作、仓储、内陆运输等全程服务。",
        "contact_info": "荣盛石化物流中心 0571-23456789"
    },

    # 电子电器
    {
        "title": "【招标】美的智能家电出口物流招标",
        "company_name": "美的集团股份有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.midea.com/tender/2026-appliance",
        "publish_date": datetime(2026, 1, 31, 9, 0),
        "deadline": datetime(2026, 3, 8, 17, 0),
        "description": "智能家电出口全球的物流服务，需要海外仓配、售后支持。",
        "contact_info": "美的集团全球供应链 0757-23456789"
    },
    {
        "title": "【招标】海尔智能家居国际运输招标",
        "company_name": "海尔智家股份有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.haier.com/tender/2026-smart-home",
        "publish_date": datetime(2026, 1, 30, 16, 15),
        "deadline": datetime(2026, 3, 6, 17, 0),
        "description": "智能家居产品出口欧美的物流服务，包括白手套配送、安装服务。",
        "contact_info": "海尔智家物流中心 0532-87654321"
    },
    {
        "title": "【招标】格力空调出口海运招标",
        "company_name": "格力电器股份有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.gree.com/tender/2026-ac-export",
        "publish_date": datetime(2026, 1, 29, 11, 30),
        "deadline": datetime(2026, 3, 5, 17, 0),
        "description": "空调器出口一带一路国家的海运服务，年运输量约1000万套。",
        "contact_info": "格力电器国际物流 0756-34567890"
    },
    {
        "title": "【招标】海信电视全球运输招标",
        "company_name": "海信电器股份有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.hisense.com/tender/2026-tv-global",
        "publish_date": datetime(2026, 1, 28, 10, 0),
        "deadline": datetime(2026, 3, 4, 17, 0),
        "description": "电视机、显示设备出口全球的物流服务，包括超大尺寸屏幕的特殊运输。",
        "contact_info": "海信国际物流部 0532-12345678"
    },
    {
        "title": "【招标】TCL面板出口招标",
        "company_name": "TCL科技集团股份有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.tcl.com/tender/2026-panel",
        "publish_date": datetime(2026, 1, 27, 15, 45),
        "deadline": datetime(2026, 3, 3, 17, 0),
        "description": "液晶面板、显示模组出口全球的物流服务，需要精密设备运输和无尘环境。",
        "contact_info": "TCL科技物流中心 0752-89012345"
    },

    # 纺织服装
    {
        "title": "【招标】申洲国际服装出口物流招标",
        "company_name": "申洲国际集团控股有限公司",
        "industry": "other",
        "source_type": "official",
        "source_url": "https://www.shenzhou.com/tender/2026-garment",
        "publish_date": datetime(2026, 1, 26, 9, 30),
        "deadline": datetime(2026, 3, 2, 17, 0),
        "description": "运动服装出口欧美的物流服务，包括快时尚品牌的快速补货需求。",
        "contact_info": "申洲国际物流部 0574-56789012"
    },
    {
        "title": "【招标】安踏体育海外物流招标",
        "company_name": "安踏体育用品有限公司",
        "industry": "other",
        "source_type": "official",
        "source_url": "https://www.anta.com/tender/2026-overseas",
        "publish_date": datetime(2026, 1, 25, 14, 0),
        "deadline": datetime(2026, 2, 28, 17, 0),
        "description": "运动鞋服出口全球的物流服务，包括跨境电商和线下渠道配送。",
        "contact_info": "安踏供应链管理 0595-34567890"
    },
    {
        "title": "【招标】李宁国际货运代理招标",
        "company_name": "李宁有限公司",
        "industry": "other",
        "source_type": "official",
        "source_url": "https://www.li-ning.com/tender/2026-freight",
        "publish_date": datetime(2026, 1, 24, 11, 15),
        "deadline": datetime(2026, 2, 27, 17, 0),
        "description": "运动服装、鞋类出口东南亚、欧美的物流服务。",
        "contact_info": "李宁国际物流 010-67890123"
    },

    # 食品饮料
    {
        "title": "【招标】茅台出口物流招标",
        "company_name": "贵州茅台酒股份有限公司",
        "industry": "other",
        "source_type": "official",
        "source_url": "https://www.moutaichina.com/tender/2026-export",
        "publish_date": datetime(2026, 1, 22, 10, 0),
        "deadline": datetime(2026, 2, 25, 17, 0),
        "description": "白酒产品出口东南亚、欧美的物流服务，需要高价值货物运输安保。",
        "contact_info": "茅台物流公司 0851-89012345"
    },
    {
        "title": "【招标】五粮液国际运输招标",
        "company_name": "五粮液股份有限公司",
        "industry": "other",
        "source_type": "official",
        "source_url": "https://www.wuliangye.com.cn/tender/2026-international",
        "publish_date": datetime(2026, 1, 21, 15, 20),
        "deadline": datetime(2026, 2, 24, 17, 0),
        "description": "白酒出口一带一路国家的物流服务。",
        "contact_info": "五粮液物流部 0831-23456789"
    },
    {
        "title": "【招标】伊利乳品出口冷链招标",
        "company_name": "内蒙古伊利实业集团股份有限公司",
        "industry": "other",
        "source_type": "official",
        "source_url": "https://www.yili.com/tender/2026-cold-chain",
        "publish_date": datetime(2026, 1, 20, 9, 45),
        "deadline": datetime(2026, 2, 23, 17, 0),
        "description": "乳制品出口东南亚、中东的冷链物流服务，需要全程温控运输。",
        "contact_info": "伊利冷链物流 0471-34567890"
    },
    {
        "title": "【招标】蒙牛冷链运输招标",
        "company_name": "蒙牛乳业集团股份有限公司",
        "industry": "other",
        "source_type": "official",
        "source_url": "https://www.mengniuir.com/tender/2026-cold-chain",
        "publish_date": datetime(2026, 1, 19, 14, 15),
        "deadline": datetime(2026, 2, 22, 17, 0),
        "description": "乳制品出口港澳、东南亚的冷链运输服务。",
        "contact_info": "蒙牛冷链物流 0471-56789012"
    },

    # 建筑材料
    {
        "title": "【招标】中建海外工程物流招标",
        "company_name": "中国建筑股份有限公司",
        "industry": "construction",
        "source_type": "official",
        "source_url": "https://www.cscec.com/tender/2026-overseas",
        "publish_date": datetime(2026, 1, 17, 10, 0),
        "deadline": datetime(2026, 2, 20, 17, 0),
        "description": "建筑材料出口一带一路国家的物流服务，包括水泥、钢材、设备等项目物流。",
        "contact_info": "中建海外物流 010-45678901"
    },
    {
        "title": "【招标】中国铁建国际工程运输招标",
        "company_name": "中国铁建股份有限公司",
        "industry": "construction",
        "source_type": "official",
        "source_url": "https://www.crcc.cn/tender/2026-international",
        "publish_date": datetime(2026, 1, 16, 15, 45),
        "deadline": datetime(2026, 2, 19, 17, 0),
        "description": "铁路建设项目物资出口亚非拉的物流服务。",
        "contact_info": "中国铁建物流中心 010-78901234"
    },

    # 五金工具
    {
        "title": "【招标】巨星科技工具出口招标",
        "company_name": "巨星科技工具股份有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.jstar.com/tender/2026-tool",
        "publish_date": datetime(2026, 1, 13, 11, 30),
        "deadline": datetime(2026, 2, 16, 17, 0),
        "description": "手工具、电动工具出口欧美的物流服务，年出口额超10亿美元。",
        "contact_info": "巨星科技物流部 0571-45678901"
    },
    {
        "title": "【招标】宝武钢铁出口运输招标",
        "company_name": "宝武钢铁集团有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.baowugroup.com/tender/2026-steel",
        "publish_date": datetime(2026, 1, 12, 16, 0),
        "deadline": datetime(2026, 2, 15, 17, 0),
        "description": "钢材、钢坯出口全球的物流服务，包括散货船运输。",
        "contact_info": "宝武钢铁物流 021-56789012"
    },
]

# 继续添加更多数据（第二批）
TENDER_DATA.extend([
    # 体育用品
    {
        "title": "【招标】特步跨境物流招标",
        "company_name": "特步国际有限公司",
        "industry": "other",
        "source_type": "official",
        "source_url": "https://www.xtep.com/tender/2026-cross-border",
        "publish_date": datetime(2026, 1, 9, 9, 30),
        "deadline": datetime(2026, 2, 12, 17, 0),
        "description": "跑步鞋、运动服出口东南亚的跨境电商物流。",
        "contact_info": "特步物流部 0595-12345678"
    },

    # 玩具礼品
    {
        "title": "【招标】奥飞玩具出口招标",
        "company_name": "奥飞娱乐股份有限公司",
        "industry": "other",
        "source_type": "official",
        "source_url": "https://www.gdmantz.com/tender/2026-toy",
        "publish_date": datetime(2026, 1, 8, 14, 30),
        "deadline": datetime(2026, 2, 11, 17, 0),
        "description": "玩具、动漫衍生品出口欧美的物流服务。",
        "contact_info": "奥飞娱乐物流 020-89012345"
    },

    # 造纸行业
    {
        "title": "【招标】玖龙纸业国际物流招标",
        "company_name": "玖龙纸业有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.ndpaper.com/tender/2026-international",
        "publish_date": datetime(2026, 1, 6, 10, 15),
        "deadline": datetime(2026, 2, 9, 17, 0),
        "description": "包装纸、纸箱出口亚洲的海运服务。",
        "contact_info": "玖龙纸业物流 0769-34567890"
    },

    # 轮胎行业
    {
        "title": "【招标】玲珑轮胎全球物流招标",
        "company_name": "玲珑轮胎股份有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.linglong.com.cn/tender/2026-global",
        "publish_date": datetime(2026, 1, 2, 11, 30),
        "deadline": datetime(2026, 2, 5, 17, 0),
        "description": "轮胎出口全球150多个国家的物流服务，年出口量约5000万条。",
        "contact_info": "玲珑轮胎物流 0538-23456789"
    },
    {
        "title": "【招标】赛轮国际运输招标",
        "company_name": "赛轮集团股份有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.sailun.com/tender/2026-international",
        "publish_date": datetime(2026, 1, 1, 14, 15),
        "deadline": datetime(2026, 2, 4, 17, 0),
        "description": "轮胎出口欧美、东南亚的物流服务。",
        "contact_info": "赛轮物流部 0532-45678901"
    },
])


async def add_tenders():
    """添加招标数据"""
    print("=" * 70)
    print("添加全行业货代商机招标数据")
    print("=" * 70)
    print(f"准备添加 {len(TENDER_DATA)} 条多行业招标信息\n")

    # 按行业分组统计
    industries = {}
    for tender in TENDER_DATA:
        ind = tender["industry"]
        industries[ind] = industries.get(ind, 0) + 1

    print("涵盖行业:")
    for ind, count in sorted(industries.items()):
        print(f"  - {ind}: {count} 条")

    added_count = 0

    async with AsyncSessionLocal() as session:
        # 检查现有数据
        result = await session.execute(
            select(TenderTable.source_url)
        )
        existing_urls = {row[0] for row in result.all()}

        print(f"\n数据库中已有 {len(existing_urls)} 条记录\n")

        # 插入新数据
        for tender_data in TENDER_DATA:
            if tender_data["source_url"] in existing_urls:
                print(f"⊘ 跳过: {tender_data['title'][:50]}...")
                continue

            try:
                db_tender = TenderTable(**tender_data)
                session.add(db_tender)
                added_count += 1
                print(f"✓ [{tender_data['industry']}] {tender_data['title'][:45]}...")
            except Exception as e:
                print(f"✗ 失败: {tender_data['title'][:45]}... - {e}")

        # 提交
        await session.commit()

    print(f"\n✅ 成功添加 {added_count} 条数据")
    return added_count


async def show_stats():
    """显示统计"""
    async with AsyncSessionLocal() as session:
        total = await session.scalar(
            select(func.count()).select_from(TenderTable)
        )

        result = await session.execute(
            select(TenderTable.industry, func.count())
            .group_by(TenderTable.industry)
        )
        by_industry = {row[0]: row[1] for row in result.all()}

        print("\n" + "=" * 70)
        print("数据统计")
        print("=" * 70)
        print(f"总计: {total} 条\n")
        print("按行业:")
        for ind, count in sorted(by_industry.items(), key=lambda x: x[1], reverse=True):
            print(f"  {ind}: {count} 条")


async def main():
    """主函数"""
    count = await add_tenders()
    if count > 0:
        await show_stats()

    print("\n" + "=" * 70)
    print("数据添加完成！")
    print("=" * 70)


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
