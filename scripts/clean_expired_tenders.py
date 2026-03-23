"""
清理过期或即将过期的招标信息
只保留截止日期大于当前日期+5天的数据
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timedelta
from sqlalchemy import select, delete
from src.database import AsyncSessionLocal
from src.models.database import TenderTable


async def clean_expired_tenders():
    """清理过期的招标信息"""
    print("=" * 70)
    print("清理过期招标信息...")
    print("=" * 70)

    async with AsyncSessionLocal() as session:
        # 获取所有数据
        stmt = select(TenderTable)
        result = await session.execute(stmt)
        tenders = result.scalars().all()

        now = datetime.now()
        threshold = now + timedelta(days=5)

        print(f"\n当前时间: {now.strftime('%Y-%m-%d %H:%M')}")
        print(f"截止阈值: {threshold.strftime('%Y-%m-%d %H:%M')} (5天后)\n")

        # 找出要删除的过期数据
        expired_ids = []
        valid_tenders = []

        for t in tenders:
            if t.deadline and t.deadline <= threshold:
                expired_ids.append(t.id)
                print(f"✗ 删除 (ID={t.id}, 截止={t.deadline.date()}): {t.title[:50]}...")
            else:
                valid_tenders.append(t)

        # 删除过期数据
        if expired_ids:
            delete_stmt = delete(TenderTable).where(TenderTable.id.in_(expired_ids))
            await session.execute(delete_stmt)
            await session.commit()

        print("\n" + "=" * 70)
        print(f"清理完成！")
        print(f"  删除: {len(expired_ids)} 条 (过期或5天内到期)")
        print(f"  保留: {len(valid_tenders)} 条 (截止日期在5天之后)")
        print("=" * 70)

        # 显示保留的有效数据
        print(f"\n{'=' * 70}")
        print("保留的有效招标信息：")
        print('=' * 70)
        print(f'\n{"ID":<4} | {"截止日期":<12} | {"标题":<50}')
        print('-' * 75)

        for t in sorted(valid_tenders, key=lambda x: x.deadline or datetime.min):
            deadline_str = t.deadline.strftime('%Y-%m-%d') if t.deadline else '无截止日期'
            print(f'{t.id:<4} | {deadline_str:<12} | {t.title[:47]}...')

        print('-' * 75)
        print(f'\n总计保留 {len(valid_tenders)} 条有效招标信息\n')

        return len(expired_ids), len(valid_tenders)


async def main():
    """主函数"""
    try:
        deleted, kept = await clean_expired_tenders()

        if kept > 0:
            print("💡 提示：有效数据已保留，可以继续使用")

    except Exception as e:
        print(f"\n❌ 清理失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
