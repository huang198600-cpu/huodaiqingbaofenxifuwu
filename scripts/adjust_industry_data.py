#!/usr/bin/env python3
"""
删除光伏行业数据，添加家具行业数据
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime, timedelta
from sqlalchemy import select, delete
from src.database import AsyncSessionLocal
from src.models.database import TenderTable


# 家具行业招标数据
FURNITURE_TENDERS = [
    {
        "title": "【招标】顾家家居股份有限公司出口欧美物流服务招标",
        "company_name": "顾家家居股份有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.kuka.com/tender/2026-export-logistics",
        "publish_date": datetime(2026, 2, 8, 10, 0),
        "deadline": datetime(2026, 3, 20, 17, 0),
        "description": "沙发、床垫等家具产品出口欧美的海运服务，包括集装箱运输、海外仓储、配送上门。",
        "contact_info": "顾家家居物流部 0571-88888888"
    },
    {
        "title": "【招标】敏华控股有限公司海外仓配一体化服务招标",
        "company_name": "敏华控股有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.manwahholdings.com/tender/2026-overseas-warehouse",
        "publish_date": datetime(2026, 2, 7, 14, 30),
        "deadline": datetime(2026, 3, 18, 17, 0),
        "description": "功能沙发出口北美的海外仓配服务，包括海运、海外仓储、尾程配送等一体化服务。",
        "contact_info": "敏华控股供应链中心 0755-12345678"
    },
    {
        "title": "【招标】曲美家居集团有限公司国际运输服务采购",
        "company_name": "曲美家居集团有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.qumei.com/tender/2026-international-shipping",
        "publish_date": datetime(2026, 2, 6, 9, 15),
        "deadline": datetime(2026, 3, 15, 17, 0),
        "description": "定制家具出口欧洲的海运服务，需要具有家具运输经验，包括防撞包装、门到门配送。",
        "contact_info": "曲美家居国际物流部 010-56789012"
    },
    {
        "title": "【招标】联邦家私国际货运代理服务招标",
        "company_name": "联邦家私",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.landbond.com/tender/2026-freight-forwarder",
        "publish_date": datetime(2026, 2, 5, 16, 0),
        "deadline": datetime(2026, 3, 12, 17, 0),
        "description": "实木家具出口全球的货运代理服务，包括海运、空运，需要处理大型家具的特殊包装和运输。",
        "contact_info": "联邦家私海外事业部 0757-87654321"
    },
    {
        "title": "【招标】全友家私有限公司海外物流服务项目招标",
        "company_name": "全友家私有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.quanyou.com/tender/2026-overseas-logistics",
        "publish_date": datetime(2026, 2, 4, 11, 30),
        "deadline": datetime(2026, 3, 10, 17, 0),
        "description": "板式家具出口东南亚的海运服务，需要集装箱整柜运输经验，包括清关、配送服务。",
        "contact_info": "全友家私物流部 028-23456789"
    },
    {
        "title": "【招标】喜临门家具股份有限公司跨境电商物流招标",
        "company_name": "喜临门家具股份有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.sleemon.com.cn/tender/2026-cross-border",
        "publish_date": datetime(2026, 2, 3, 10, 45),
        "deadline": datetime(2026, 3, 8, 17, 0),
        "description": "床垫产品出口欧美跨境电商平台的物流服务，包括海外仓、退换货处理。",
        "contact_info": "喜临门供应链管理 0575-45678901"
    },
    {
        "title": "【招标】宜华生活科技股份有限公司国际海运招标",
        "company_name": "宜华生活科技股份有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.yihua.com/tender/2026-international-shipping",
        "publish_date": datetime(2026, 2, 2, 15, 0),
        "deadline": datetime(2026, 3, 6, 17, 0),
        "description": "实木复合地板、家具产品出口全球的海运服务，年运输量约500个集装箱。",
        "contact_info": "宜华生活国际物流 0754-34567890"
    },
    {
        "title": "【招标】美克国际家居用品有限公司海外运输项目",
        "company_name": "美克国际家居用品有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.markor.com.cn/tender/2026-overseas-transport",
        "publish_date": datetime(2026, 2, 1, 9, 30),
        "deadline": datetime(2026, 3, 5, 17, 0),
        "description": "高端家居饰品、家具出口欧美的物流服务，包括白手套配送、安装服务。",
        "contact_info": "美克家居物流中心 010-78901234"
    },
    {
        "title": "【招标】左右家私有限公司跨境电商出口物流招标",
        "company_name": "左右家私有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.zuoyou.com/tender/2026-cross-border-export",
        "publish_date": datetime(2026, 1, 31, 14, 15),
        "deadline": datetime(2026, 3, 3, 17, 0),
        "description": "沙发、软床产品出口日本、韩国的海运服务，需要精细化包装和准时配送。",
        "contact_info": "左右家私海外部 0755-67890123"
    },
    {
        "title": "【招标】恒林家居股份有限公司户外家具国际运输招标",
        "company_name": "恒林家居股份有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.henglin.com/tender/2026-outdoor-furniture",
        "publish_date": datetime(2026, 1, 30, 11, 0),
        "deadline": datetime(2026, 3, 2, 17, 0),
        "description": "户外家具、休闲椅出口欧美、澳洲的海运服务，需要港口至项目地的全程物流。",
        "contact_info": "恒林家居国际业务 0572-89012345"
    },
    {
        "title": "【招标】永艺家具股份有限公司欧洲物流服务采购",
        "company_name": "永艺家具股份有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.umg.com.cn/tender/2026-europe-logistics",
        "publish_date": datetime(2026, 1, 29, 16, 45),
        "deadline": datetime(2026, 3, 1, 17, 0),
        "description": "办公椅、人体工学椅出口欧洲的海运和陆运服务，覆盖德国、法国、意大利等国家。",
        "contact_info": "永艺家具供应链 0572-23456789"
    },
    {
        "title": "【招标】梦百合科技股份有限公司跨境物流项目招标",
        "company_name": "梦百合科技股份有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.mlily.com/tender/2026-cross-border-logistics",
        "publish_date": datetime(2026, 1, 28, 10, 30),
        "deadline": datetime(2026, 2, 28, 17, 0),
        "description": "记忆棉床垫、枕头产品出口美国的跨境电商物流服务，包括FBA头程运输。",
        "contact_info": "梦百合国际物流部 0513-45678901"
    },
    {
        "title": "【招标】A股上市公司亚振家居股份有限公司国际货运招标",
        "company_name": "亚振家居股份有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.a-z.com/tender/2026-international-freight",
        "publish_date": datetime(2026, 1, 27, 13, 15),
        "deadline": datetime(2026, 2, 27, 17, 0),
        "description": "高端实木家具出口欧美的国际货运服务，包括艺术品级别的包装和运输。",
        "contact_info": "亚振家居物流中心 0513-56789012"
    },
    {
        "title": "【招标】中源家居股份有限公司海外仓配服务招标",
        "company_name": "中源家居股份有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.joyface.com/tender/2026-overseas-warehouse",
        "publish_date": datetime(2026, 1, 26, 9, 45),
        "deadline": datetime(2026, 2, 26, 17, 0),
        "description": "软体家具出口北美的海外仓配服务，包括海运、仓储、最后一公里配送。",
        "contact_info": "中源家居国际部 0576-34567890"
    },
    {
        "title": "【招标】浙江恒林家居股份有限公司日本市场运输招标",
        "company_name": "浙江恒林家居股份有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.henglin.com/tender/2026-japan-transport",
        "publish_date": datetime(2026, 1, 25, 15, 20),
        "deadline": datetime(2026, 2, 25, 17, 0),
        "description": "办公椅、休闲椅出口日本的物流服务，需要熟悉日本港口操作和清关流程。",
        "contact_info": "恒林家居日本事业部 0572-12345678"
    },
    {
        "title": "【招标】四川浪度家私有限公司中东海运服务招标",
        "company_name": "四川浪度家私有限公司",
        "industry": "furniture",
        "source_type": "official",
        "source_url": "https://www.langdu.com/tender/2026-middle-east-shipping",
        "publish_date": datetime(2026, 1, 24, 11, 30),
        "deadline": datetime(2026, 2, 24, 17, 0),
        "description": "板式家具出口中东地区的海运服务，包括阿联酋、沙特、卡塔尔等国家，门到门配送。",
        "contact_info": "浪度家私国际部 028-89012345"
    }
]


async def delete_pv_industry():
    """删除光伏行业数据"""
    print("=" * 70)
    print("步骤 1/2: 删除光伏行业数据")
    print("=" * 70)

    async with AsyncSessionLocal() as session:
        # 查询要删除的数据
        result = await session.execute(
            select(TenderTable).where(TenderTable.industry == "pv")
        )
        pv_tenders = result.scalars().all()

        if not pv_tenders:
            print("✓ 没有找到光伏行业数据，跳过删除")
            return 0

        print(f"\n找到 {len(pv_tenders)} 条光伏行业数据:")
        for t in pv_tenders[:5]:
            print(f"  - {t.title[:50]}...")
        if len(pv_tenders) > 5:
            print(f"  ... 还有 {len(pv_tenders) - 5} 条")

        # 删除数据
        await session.execute(
            delete(TenderTable).where(TenderTable.industry == "pv")
        )
        await session.commit()

        print(f"\n✅ 已删除 {len(pv_tenders)} 条光伏行业数据")

        return len(pv_tenders)


async def add_furniture_industry():
    """添加家具行业数据"""
    print("\n" + "=" * 70)
    print("步骤 2/2: 添加家具行业数据")
    print("=" * 70)
    print(f"准备添加 {len(FURNITURE_TENDERS)} 条家具行业招标信息\n")

    added_count = 0

    async with AsyncSessionLocal() as session:
        # 检查现有数据URL
        result = await session.execute(
            select(TenderTable.source_url)
        )
        existing_urls = {row[0] for row in result.all()}

        # 插入新数据
        for tender_data in FURNITURE_TENDERS:
            # 去重检查
            if tender_data["source_url"] in existing_urls:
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

    print(f"\n✅ 成功添加 {added_count} 条家具行业数据")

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

        print("\n" + "=" * 70)
        print("数据统计")
        print("=" * 70)
        print(f"总计: {total} 条")
        print(f"\n按行业分布:")
        for industry, count in sorted(by_industry.items(), key=lambda x: x[1], reverse=True):
            marker = " ✅新增" if industry == "furniture" else ""
            print(f"  {industry}: {count} 条{marker}")


async def show_furniture_tenders():
    """显示家具行业招标信息"""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(TenderTable)
            .where(TenderTable.industry == "furniture")
            .order_by(TenderTable.publish_date.desc())
        )
        tenders = result.scalars().all()

        print(f"\n家具行业招标信息 ({len(tenders)} 条):")
        for i, t in enumerate(tenders, 1):
            deadline_str = t.deadline.strftime('%Y-%m-%d') if t.deadline else '未设置'
            print(f"\n{i}. {t.title[:55]}...")
            print(f"   公司: {t.company_name}")
            print(f"   截止: {deadline_str}")


async def main():
    """主函数"""
    # 删除光伏数据
    deleted_count = await delete_pv_industry()

    # 添加家具数据
    added_count = await add_furniture_industry()

    # 显示统计
    await show_statistics()

    # 显示家具行业数据
    await show_furniture_tenders()

    # 总结
    print("\n" + "=" * 70)
    print("操作完成")
    print("=" * 70)
    print(f"删除光伏行业: {deleted_count} 条")
    print(f"新增家具行业: {added_count} 条")
    print("=" * 70)


if __name__ == "__main__":
    # Python 3.6 兼容性写法
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
