#!/usr/bin/env python3
"""
从数据库读取招标信息并推送到钉钉AI表格

使用方法：
python scripts/push_db_to_dingtalk.py 20  # 推送20条
python scripts/push_db_to_dingtalk.py 50  # 推送50条
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.services.publisher import DingTalkPublisher
from src.models.tender import TenderInfo, IndustryType, SourceType


async def push_tenders_to_dingtalk(limit: int = 20, offset: int = 0):
    """
    从数据库读取招标信息并推送到钉钉

    Args:
        limit: 推送条数
        offset: 起始偏移量
    """
    print("=" * 70)
    print("📤 从数据库推送招标信息到钉钉")
    print("=" * 70)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # 从数据库读取数据
    print(f"\n【第1步】从数据库读取招标信息...")
    print("-" * 70)

    async with AsyncSessionLocal() as session:
        # 查询未推送的招标信息（按发布日期降序）
        stmt = (
            select(TenderTable)
            .where(TenderTable.is_processed == False)
            .order_by(TenderTable.publish_date.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await session.execute(stmt)
        tenders_db = result.scalars().all()

        if not tenders_db:
            print("   ℹ️  数据库中没有未推送的招标信息")
            # 尝试读取所有数据
            stmt = select(TenderTable).order_by(TenderTable.publish_date.desc()).limit(limit)
            result = await session.execute(stmt)
            tenders_db = result.scalars().all()
            print(f"   📊 读取到 {len(tenders_db)} 条已有数据")

        print(f"   ✅ 从数据库读取到 {len(tenders_db)} 条招标信息")

        # 转换为TenderInfo对象
        tenders = []
        for t in tenders_db:
            # 处理行业类型
            try:
                industry = IndustryType(t.industry)
            except (ValueError, KeyError):
                # 如果不是有效的枚举值，使用默认值
                industry = IndustryType.OTHER

            # 处理数据源类型
            try:
                source_type = SourceType(t.source_type)
            except (ValueError, KeyError):
                # 如果是Tavily搜索，映射到BIDCENTER
                source_type = SourceType.BIDCENTER if 'tavily' in str(t.source_type).lower() else SourceType.OTHER

            tender = TenderInfo(
                title=t.title,
                company_name=t.company_name,
                industry=industry,
                source_type=source_type,
                source_url=t.source_url,
                publish_date=t.publish_date or datetime.now(),
                deadline=t.deadline,
                description=t.description,
                contact_info=t.contact_info,
                is_processed=t.is_processed
            )
            tenders.append(tender)

        # 显示前3条预览
        print(f"\n   数据预览（前3条）:")
        for i, t in enumerate(tenders[:3], 1):
            print(f"   {i}. {t.title[:40]}... | {t.company_name}")

    # 推送到钉钉
    print(f"\n【第2步】推送到钉钉AI表格...")
    print("-" * 70)

    publisher = DingTalkPublisher()

    # 批量推送（每批10条）
    batch_size = 10
    success_count = 0
    failed_count = 0

    for i in range(0, len(tenders), batch_size):
        batch = tenders[i:i + batch_size]
        batch_num = i // batch_size + 1
        total_batches = (len(tenders) + batch_size - 1) // batch_size

        print(f"\n   批次 {batch_num}/{total_batches} ({len(batch)} 条)...")

        result = publisher.publish_tenders_sync(batch)

        if result["success"]:
            success_count += result["count"]
            print(f"   ✅ 成功推送 {result['count']} 条")
        else:
            failed_count += len(batch)
            print(f"   ❌ 推送失败: {result['message']}")

    # 标记为已推送
    if success_count > 0:
        print(f"\n【第3步】标记已推送数据...")
        print("-" * 70)

        async with AsyncSessionLocal() as session:
            # 获取推送成功的URL列表
            pushed_urls = [t.source_url for t in tenders[:success_count]]

            # 更新数据库标记
            stmt = select(TenderTable).where(TenderTable.source_url.in_(pushed_urls))
            result = await session.execute(stmt)
            to_update = result.scalars().all()

            for t in to_update:
                t.is_processed = True

            await session.commit()
            print(f"   ✅ 已标记 {len(to_update)} 条数据为已推送")

    # 总结
    print("\n" + "=" * 70)
    print("【执行完成】")
    print("=" * 70)
    print(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"\n数据推送:")
    print(f"  总计: {len(tenders)} 条")
    print(f"  成功: {success_count} 条")
    print(f"  失败: {failed_count} 条")

    # 显示行业分布
    if tenders:
        print(f"\n行业分布:")
        industry_stats = {}
        for t in tenders:
            ind = t.industry.value
            industry_stats[ind] = industry_stats.get(ind, 0) + 1

        for ind, count in sorted(industry_stats.items(), key=lambda x: x[1], reverse=True):
            print(f"  {ind}: {count} 条")


async def main():
    """主函数"""
    # 解析参数
    limit = 20
    if len(sys.argv) > 1:
        try:
            limit = int(sys.argv[1])
        except ValueError:
            print("❌ 参数错误，请输入数字")
            print("用法: python scripts/push_db_to_dingtalk.py [数量]")
            return

    await push_tenders_to_dingtalk(limit=limit)


if __name__ == "__main__":
    asyncio.run(main())
