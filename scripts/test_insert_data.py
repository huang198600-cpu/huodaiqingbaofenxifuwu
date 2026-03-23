#!/usr/bin/env python3
"""
测试数据插入功能 - 手动添加一条测试招标信息
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime
from src.database import AsyncSessionLocal
from src.models.database import TenderTable


async def insert_test_data():
    """插入测试数据"""
    print("=" * 60)
    print("测试数据插入功能")
    print("=" * 60)

    test_data = {
        "title": "测试招标项目-国际货运代理服务采购",
        "company_name": "测试制造企业有限公司",
        "industry": "manufacturing",
        "source_type": "manual",
        "source_url": "https://test.example.com/tender/20260209",
        "publish_date": datetime.now(),
        "deadline": datetime(2026, 3, 15),
        "description": "这是一个测试招标信息，用于验证数据采集和存储功能。",
        "contact_info": "测试联系人 13800138000"
    }

    print(f"\n准备插入测试数据:")
    print(f"  标题: {test_data['title']}")
    print(f"  公司: {test_data['company_name']}")
    print(f"  行业: {test_data['industry']}")

    try:
        async with AsyncSessionLocal() as session:
            db_tender = TenderTable(**test_data)
            session.add(db_tender)
            await session.commit()

            # 获取插入的ID
            await session.refresh(db_tender)

            print(f"\n✅ 数据插入成功!")
            print(f"   ID: {db_tender.id}")
            print(f"   标题: {db_tender.title}")
            print(f"   创建时间: {db_tender.created_at}")

            return db_tender.id

    except Exception as e:
        print(f"\n❌ 数据插入失败: {e}")
        import traceback
        traceback.print_exc()
        return None


async def verify_inserted_data(tender_id):
    """验证插入的数据"""
    print(f"\n验证数据 (ID: {tender_id})...")

    from sqlalchemy import select

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(TenderTable).where(TenderTable.id == tender_id)
        )
        tender = result.scalar_one_or_none()

        if tender:
            print(f"✅ 数据验证成功:")
            print(f"   标题: {tender.title}")
            print(f"   公司: {tender.company_name}")
            print(f"   行业: {tender.industry}")
            print(f"   来源: {tender.source_type}")
            return True
        else:
            print(f"❌ 未找到 ID={tender_id} 的数据")
            return False


async def get_statistics():
    """获取数据库统计信息"""
    from sqlalchemy import func, select

    async with AsyncSessionLocal() as session:
        # 总数
        total = await session.scalar(select(func.count()).select_from(TenderTable))

        # 按行业统计
        result = await session.execute(
            select(TenderTable.industry, func.count())
            .group_by(TenderTable.industry)
        )
        by_industry = {row[0]: row[1] for row in result.all()}

        print(f"\n数据库统计:")
        print(f"  总计: {total} 条")
        print(f"  行业分布:")
        for industry, count in sorted(by_industry.items(), key=lambda x: x[1], reverse=True):
            print(f"    {industry}: {count} 条")


async def main():
    """主函数"""
    # 插入测试数据
    tender_id = await insert_test_data()

    if tender_id:
        # 验证数据
        await verify_inserted_data(tender_id)

        # 显示统计
        await get_statistics()

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


if __name__ == "__main__":
    # Python 3.6 兼容性写法
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
