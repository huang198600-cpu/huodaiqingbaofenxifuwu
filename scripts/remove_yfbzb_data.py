#!/usr/bin/env python3
"""
删除 yfbzb.com 网站的数据
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from sqlalchemy import select, delete, func
from src.database import AsyncSessionLocal
from src.models.database import TenderTable


async def remove_yfbzb_data():
    """删除 yfbzb.com 网站的数据"""
    print("=" * 80)
    print("删除 yfbzb.com 网站的数据")
    print("=" * 80)

    async with AsyncSessionLocal() as session:
        # 查询 yfbzb.com 的数据
        result = await session.execute(
            select(TenderTable).where(
                TenderTable.source_url.like('%yfbzb.com%')
            )
        )
        yfbzb_tenders = result.scalars().all()

        if not yfbzb_tenders:
            print("\n✓ 没有找到 yfbzb.com 的数据")
            return 0

        print(f"\n找到 {len(yfbzb_tenders)} 条 yfbzb.com 数据:")
        print("\n将删除以下数据:")
        for i, tender in enumerate(yfbzb_tenders, 1):
            deadline_str = tender.deadline.strftime('%Y-%m-%d') if tender.deadline else '未设置'
            print(f"\n{i}. {tender.title}")
            print(f"   公司: {tender.company_name}")
            print(f"   行业: {tender.industry}")
            print(f"   截止: {deadline_str}")
            print(f"   来源: {tender.source_url}")

        # 收集ID，然后批量删除
        yfbzb_ids = [t.id for t in yfbzb_tenders]

        # 删除数据
        print("\n正在删除...")
        await session.execute(
            delete(TenderTable).where(TenderTable.id.in_(yfbzb_ids))
        )
        await session.commit()

        print(f"\n✅ 已删除 {len(yfbzb_tenders)} 条 yfbzb.com 数据")

        return len(yfbzb_tenders)


async def show_remaining_data():
    """显示剩余数据统计"""
    from sqlalchemy import func

    async with AsyncSessionLocal() as session:
        # 总数
        total = await session.scalar(
            select(func.count()).select_from(TenderTable)
        )

        if total == 0:
            print("\n数据库为空")
            return

        # 按行业统计
        result = await session.execute(
            select(TenderTable.industry, func.count())
            .group_by(TenderTable.industry)
        )
        by_industry = {row[0]: row[1] for row in result.all()}

        print("\n" + "=" * 80)
        print("剩余数据统计")
        print("=" * 80)
        print(f"总计: {total} 条\n")
        print("按行业:")
        for industry, count in sorted(by_industry.items(), key=lambda x: x[1], reverse=True):
            print(f"  {industry:15} {count:3} 条")

        # 显示最新数据
        result = await session.execute(
            select(TenderTable)
            .order_by(TenderTable.publish_date.desc())
            .limit(5)
        )
        latest = result.scalars().all()

        print("\n最新5条数据:")
        for i, tender in enumerate(latest, 1):
            deadline_str = tender.deadline.strftime('%Y-%m-%d') if tender.deadline else '未设置'
            print(f"\n{i}. {tender.title}")
            print(f"   公司: {tender.company_name}")
            print(f"   截止: {deadline_str}")
            print(f"   来源: {tender.source_url[:60]}...")


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(remove_yfbzb_data())
    loop.run_until_complete(show_remaining_data())
