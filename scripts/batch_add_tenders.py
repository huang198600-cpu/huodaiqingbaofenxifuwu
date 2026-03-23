#!/usr/bin/env python3
"""
批量添加招标测试数据
用于测试和演示系统功能
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime, timedelta
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable


# 模拟招标数据
SAMPLE_TENDERS = [
    {
        "title": "【招标】比亚迪股份有限公司2026年新能源汽车出口海运服务招标",
        "company_name": "比亚迪股份有限公司",
        "industry": "automotive",
        "source_type": "official",
        "source_url": "https://www.byd.com/tender/2026-export-shipping",
        "publish_date": datetime(2026, 2, 8, 10, 30),
        "deadline": datetime(2026, 3, 20, 17, 0),
        "description": "新能源汽车出口欧洲、东南亚的海运服务招标，需要具有汽车整车海运经验的物流供应商，包括滚装船运输、集装箱运输等。",
        "contact_info": "比亚迪采购部 0755-89888888"
    },
    {
        "title": "【招标】宁德时代新能源科技股份有限公司国际物流服务采购",
        "company_name": "宁德时代新能源科技股份有限公司",
        "industry": "new_energy",
        "source_type": "official",
        "source_url": "https://www.catl.com/tender/2026-international-logistics",
        "publish_date": datetime(2026, 2, 7, 14, 20),
        "deadline": datetime(2026, 3, 25, 17, 0),
        "description": "锂电池产品出口全球的国际物流服务，包括危险品运输资质要求，海运、空运多式联运。",
        "contact_info": "宁德时代供应链管理部 0593-12345678"
    },
    {
        "title": "【招标】三一重工股份有限公司海外工程设备货运代理招标",
        "company_name": "三一重工股份有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.sanygroup.com/tender/2026-overseas-freight",
        "publish_date": datetime(2026, 2, 6, 9, 15),
        "deadline": datetime(2026, 3, 18, 17, 0),
        "description": "工程机械出口全球的货运代理服务，包括超重、超大型设备运输，需要项目物流经验。",
        "contact_info": "三一重工国际采购部 0731-87654321"
    },
    {
        "title": "【招标】隆基绿能科技股份有限公司光伏组件出口欧洲海运招标",
        "company_name": "隆基绿能科技股份有限公司",
        "industry": "pv",
        "source_type": "official",
        "source_url": "https://www.longi.com/tender/2026-europe-shipping",
        "publish_date": datetime(2026, 2, 5, 16, 45),
        "deadline": datetime(2026, 3, 22, 17, 0),
        "description": "光伏组件出口欧洲的海运服务招标，年运输量约5GW，需要港口至项目门点的全程物流服务。",
        "contact_info": "隆基绿能物流部 029-88888888"
    },
    {
        "title": "【招标】浙江吉利汽车有限公司2026年KD件出口物流项目招标",
        "company_name": "浙江吉利汽车有限公司",
        "industry": "automotive",
        "source_type": "official",
        "source_url": "https://www.geely.com/tender/2026-kd-export",
        "publish_date": datetime(2026, 2, 4, 11, 0),
        "deadline": datetime(2026, 3, 15, 17, 0),
        "description": "汽车KD件出口海外工厂的物流服务，包括包装、海运、清关、配送等一体化服务。",
        "contact_info": "吉利汽车采购中心 0571-12345678"
    },
    {
        "title": "【招标】晶科能源有限公司组件出口美国货运代理招标",
        "company_name": "晶科能源有限公司",
        "industry": "pv",
        "source_type": "official",
        "source_url": "https://www.jinkosolar.com/tender/2026-usa-shipping",
        "publish_date": datetime(2026, 2, 3, 10, 30),
        "deadline": datetime(2026, 3, 12, 17, 0),
        "description": "光伏组件出口美国的海运服务，需要熟悉美国港口操作和清关流程的货代公司。",
        "contact_info": "晶科能源国际物流部 021-56789012"
    },
    {
        "title": "【招标】长城汽车股份有限公司俄罗斯出口运输项目招标",
        "company_name": "长城汽车股份有限公司",
        "industry": "automotive",
        "source_type": "official",
        "source_url": "https://www.gwm.com.cn/tender/2026-russia-export",
        "publish_date": datetime(2026, 2, 2, 15, 20),
        "deadline": datetime(2026, 3, 10, 17, 0),
        "description": "汽车整车及零部件出口俄罗斯的铁路、公路联运服务，需要中亚、俄罗斯运输经验。",
        "contact_info": "长城汽车国际物流部 0312-87654321"
    },
    {
        "title": "【招标】中联重科股份有限公司南美市场设备运输招标",
        "company_name": "中联重科股份有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.zoomlion.com/tender/2026-south-america",
        "publish_date": datetime(2026, 2, 1, 9, 0),
        "deadline": datetime(2026, 3, 8, 17, 0),
        "description": "工程机械设备出口南美的海运服务，包括巴西、阿根廷、智利等国家，需要门到门物流服务。",
        "contact_info": "中联重科海外事业部 0731-88888888"
    },
    {
        "title": "【招标】金风科技股份有限公司风电设备国际运输招标",
        "company_name": "金风科技股份有限公司",
        "industry": "energy",
        "source_type": "official",
        "source_url": "https://www.goldwind.com/tender/2026-international-shipping",
        "publish_date": datetime(2026, 1, 31, 14, 30),
        "deadline": datetime(2026, 3, 5, 17, 0),
        "description": "风力发电设备出口全球的国际运输服务，包括超长叶片、塔筒等特殊设备运输。",
        "contact_info": "金风科技物流部 010-12345678"
    },
    {
        "title": "【招标】晶澳太阳能科技股份有限公司澳洲市场海运服务招标",
        "company_name": "晶澳太阳能科技股份有限公司",
        "industry": "pv",
        "source_type": "official",
        "source_url": "https://www.jasolar.com/tender/2026-australia-shipping",
        "publish_date": datetime(2026, 1, 30, 11, 15),
        "deadline": datetime(2026, 3, 6, 17, 0),
        "description": "太阳能组件出口澳大利亚的海运服务，需要熟悉澳洲港口操作和清关流程。",
        "contact_info": "晶澳太阳能供应链部 0319-56789012"
    },
    {
        "title": "【招标】徐工集团进出口有限公司工程机械全球运输项目",
        "company_name": "徐工集团进出口有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.xcmg.com/tender/2026-global-transportation",
        "publish_date": datetime(2026, 1, 29, 10, 0),
        "deadline": datetime(2026, 3, 4, 17, 0),
        "description": "工程机械出口全球150多个国家的运输服务，包括海运、空运、铁路、多式联运等。",
        "contact_info": "徐工集团进出口部 0516-87654321"
    },
    {
        "title": "【招标】中国中车股份有限公司高铁设备出口欧洲物流招标",
        "company_name": "中国中车股份有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.crrcgc.cc/tender/2026-europe-logistics",
        "publish_date": datetime(2026, 1, 28, 16, 0),
        "deadline": datetime(2026, 3, 2, 17, 0),
        "description": "高铁及地铁车辆出口欧洲的物流服务，包括超限货物运输、港口操作、内陆运输等。",
        "contact_info": "中国中车物流中心 010-23456789"
    },
    {
        "title": "【招标】天合光能股份有限公司组件出口东南亚海运招标",
        "company_name": "天合光能股份有限公司",
        "industry": "pv",
        "source_type": "official",
        "source_url": "https://www.trinasolar.com/tender/2026-southeast-asia",
        "publish_date": datetime(2026, 1, 27, 13, 30),
        "deadline": datetime(2026, 3, 1, 17, 0),
        "description": "光伏组件出口东南亚的海运服务，覆盖泰国、越南、马来西亚等国家。",
        "contact_info": "天合光能国际物流部 0519-34567890"
    },
    {
        "title": "【招标】美的集团股份有限公司海外仓配一体化服务招标",
        "company_name": "美的集团股份有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.midea.com/tender/2026-overseas-warehouse",
        "publish_date": datetime(2026, 1, 26, 9, 45),
        "deadline": datetime(2026, 2, 28, 17, 0),
        "description": "家电产品出口的海外仓配一体化服务，包括头程运输、海外仓储、尾程配送。",
        "contact_info": "美的集团供应链管理部 0757-23456789"
    },
    {
        "title": "【招标】海尔智家股份有限公司跨境物流服务采购项目",
        "company_name": "海尔智家股份有限公司",
        "industry": "manufacturing",
        "source_type": "official",
        "source_url": "https://www.haier.com/tender/2026-cross-border-logistics",
        "publish_date": datetime(2026, 1, 25, 14, 0),
        "deadline": datetime(2026, 2, 27, 17, 0),
        "description": "智能家居产品出口全球的跨境物流服务，包括海运、空运、海外配送。",
        "contact_info": "海尔智家全球供应链 0532-87654321"
    },
    {
        "title": "【招标】阿特斯光伏技术有限公司组件出口中东海运招标",
        "company_name": "阿特斯光伏技术有限公司",
        "industry": "pv",
        "source_type": "official",
        "source_url": "https://www.canadiansolar.com/tender/2026-middle-east",
        "publish_date": datetime(2026, 1, 24, 11, 30),
        "deadline": datetime(2026, 2, 26, 17, 0),
        "description": "光伏组件出口中东地区的海运服务，包括阿联酋、沙特、卡塔尔等国家。",
        "contact_info": "阿特斯光伏物流部 0512-45678901"
    },
    {
        "title": "【招标】蔚来汽车海外出口物流服务项目招标",
        "company_name": "蔚来汽车",
        "industry": "automotive",
        "source_type": "official",
        "source_url": "https://www.nio.com/tender/2026-overseas-export",
        "publish_date": datetime(2026, 1, 23, 15, 30),
        "deadline": datetime(2026, 2, 25, 17, 0),
        "description": "高端电动汽车出口欧洲的物流服务，包括整车海运、零部件配送等。",
        "contact_info": "蔚来汽车供应链部 021-78901234"
    },
    {
        "title": "【招标】小鹏汽车技术有限公司国际运输服务招标",
        "company_name": "小鹏汽车技术有限公司",
        "industry": "automotive",
        "source_type": "official",
        "source_url": "https://www.xiaopeng.com/tender/2026-international-transport",
        "publish_date": datetime(2026, 1, 22, 10, 15),
        "deadline": datetime(2026, 2, 24, 17, 0),
        "description": "智能电动汽车出口欧洲的物流服务，需要具有新能源汽车运输经验。",
        "contact_info": "小鹏汽车物流部 020-89012345"
    },
    {
        "title": "【招标】理想汽车国际货运代理服务招标",
        "company_name": "理想汽车",
        "industry": "automotive",
        "source_type": "official",
        "source_url": "https://www.lixiang.com/tender/2026-freight-forwarder",
        "publish_date": datetime(2026, 1, 21, 9, 0),
        "deadline": datetime(2026, 2, 23, 17, 0),
        "description": "增程式电动汽车出口中亚、俄罗斯的运输服务，包括铁路、公路联运。",
        "contact_info": "理想汽车供应链 010-67890123"
    },
    {
        "title": "【招标】东方电气股份有限公司国际工程物流招标",
        "company_name": "东方电气股份有限公司",
        "industry": "energy",
        "source_type": "official",
        "source_url": "https://www.dongfang.com/tender/2026-international-project",
        "publish_date": datetime(2026, 1, 20, 16, 30),
        "deadline": datetime(2026, 2, 22, 17, 0),
        "description": "发电设备出口国际工程的物流服务，包括火力发电、水力发电设备运输。",
        "contact_info": "东方电气国际物流 028-87654321"
    }
]


async def insert_sample_tenders():
    """插入示例招标数据"""
    print("=" * 70)
    print("批量添加招标测试数据")
    print("=" * 70)
    print(f"准备添加 {len(SAMPLE_TENDERS)} 条招标信息\n")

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
        for tender_data in SAMPLE_TENDERS:
            # 去重检查
            if tender_data["source_url"] in existing_urls:
                skipped_count += 1
                print(f"⊘ 跳过重复: {tender_data['title'][:50]}...")
                continue

            try:
                db_tender = TenderTable(**tender_data)
                session.add(db_tender)
                added_count += 1
                print(f"✓ 添加: {tender_data['title'][:50]}...")

            except Exception as e:
                print(f"✗ 失败: {tender_data['title'][:50]}... - {e}")

        # 提交事务
        await session.commit()

    print("\n" + "=" * 70)
    print("插入完成")
    print("=" * 70)
    print(f"成功添加: {added_count} 条")
    print(f"跳过重复: {skipped_count} 条")
    print("=" * 70)

    return added_count


async def show_statistics():
    """显示数据统计"""
    from sqlalchemy import func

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

        # 按来源统计
        result = await session.execute(
            select(TenderTable.source_type, func.count())
            .group_by(TenderTable.source_type)
        )
        by_source = {row[0]: row[1] for row in result.all()}

        print("\n数据统计:")
        print(f"总计: {total} 条")
        print(f"\n按行业:")
        for industry, count in sorted(by_industry.items(), key=lambda x: x[1], reverse=True):
            print(f"  {industry}: {count} 条")

        print(f"\n按来源:")
        for source, count in sorted(by_source.items(), key=lambda x: x[1], reverse=True):
            print(f"  {source}: {count} 条")


async def show_latest_tenders(limit=10):
    """显示最新的招标信息"""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(TenderTable)
            .order_by(TenderTable.id.desc())
            .limit(limit)
        )
        tenders = result.scalars().all()

        print(f"\n最新 {len(tenders)} 条招标信息:")
        for i, t in enumerate(tenders, 1):
            deadline_str = t.deadline.strftime('%Y-%m-%d') if t.deadline else '未设置'
            print(f"\n{i}. [{t.industry}] {t.title[:40]}...")
            print(f"   公司: {t.company_name}")
            print(f"   截止: {deadline_str}")


async def main():
    """主函数"""
    # 插入数据
    count = await insert_sample_tenders()

    if count > 0:
        # 显示统计
        await show_statistics()

        # 显示最新数据
        await show_latest_tenders(5)

        print("\n" + "=" * 70)
        print("💡 提示:")
        print("  - 数据已添加到数据库")
        print("  - 可通过 API 查询: curl http://localhost:8000/api/tenders/")
        print("  - 可推送到钉钉: python scripts/publish_to_dingtalk_webhook.py")
        print("=" * 70)


if __name__ == "__main__":
    # Python 3.6 兼容性写法
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
