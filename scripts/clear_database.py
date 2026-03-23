#!/usr/bin/env python3
"""
清空数据库中的所有招标数据
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from sqlalchemy import delete, func
from src.database import AsyncSessionLocal
from src.models.database import TenderTable


async def clear_all_data():
    """清空所有招标数据"""
    print("=" * 80)
    print("清空数据库")
    print("=" * 80)

    async with AsyncSessionLocal() as session:
        # 查询数据量
        from sqlalchemy import select
        count_result = await session.execute(
            select(func.count()).select_from(TenderTable)
        )
        count = count_result.scalar()

        print(f"\n当前数据库有 {count} 条招标信息")
        print("\n⚠️  警告：即将删除所有数据，此操作不可逆！")

        # 确认删除
        print("\n正在删除...")

        # 删除所有数据
        await session.execute(
            delete(TenderTable)
        )
        await session.commit()

        # 验证删除结果
        remaining_result = await session.execute(
            select(func.count()).select_from(TenderTable)
        )
        remaining = remaining_result.scalar()

        print("\n" + "=" * 80)
        print(f"✅ 删除完成！")
        print(f"   原有数据: {count} 条")
        print(f"   剩余数据: {remaining} 条")
        print("=" * 80)

        return count


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(clear_all_data())
