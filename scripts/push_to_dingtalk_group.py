#!/usr/bin/env python3
"""
推送招标信息到钉钉群
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import httpx
from datetime import datetime
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.models.tender import TenderInfo, IndustryType, SourceType
from src.processors.filters import TenderFilter

# 钉钉群机器人 Webhook URL
WEBHOOK_URL = "https://oapi.dingtalk.com/robot/send?access_token=db8efa925e18fb59fa4bd34434eed1de120c024e8bb3f9f5fb0cc8e7a334ed13"


async def get_latest_tenders(limit=20):
    """获取最新的招标信息（过滤船司和集装箱业务）"""
    async with AsyncSessionLocal() as session:
        # 多读取一些数据，因为过滤后会减少
        result = await session.execute(
            select(TenderTable)
            .order_by(TenderTable.publish_date.desc())
            .limit(limit * 3)  # 读取3倍数据，确保过滤后还有足够数据
        )
        tenders_db = result.scalars().all()

        # 转换为TenderInfo对象
        tenders = []
        for t in tenders_db:
            try:
                industry = IndustryType(t.industry)
            except (ValueError, KeyError):
                industry = IndustryType.OTHER

            try:
                source_type = SourceType(t.source_type)
            except (ValueError, KeyError):
                source_type = SourceType.BIDCENTER  # 默认使用采招网类型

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

        # 应用过滤器，过滤掉船司和集装箱业务
        filter_obj = TenderFilter(days_threshold=5)
        filtered_tenders = filter_obj.filter_tenders(tenders)

        # 只返回指定数量
        return list(filtered_tenders)[:limit]


async def push_one_tender(tender):
    """推送单条招标信息到钉钉群"""
    deadline_str = tender.deadline.strftime('%Y-%m-%d') if tender.deadline else '未设置'

    # 行业名称映射
    industry_names = {
        "manufacturing": "制造",
        "logistics": "物流",
        "furniture": "家具",
        "other": "其他",
        "energy": "能源",
        "automotive": "汽车",
        "construction": "建筑",
        "healthcare": "医疗",
        "new_energy": "新能源"
    }
    industry_name = industry_names.get(tender.industry.value if hasattr(tender.industry, 'value') else tender.industry, "其他")

    # 清理描述信息
    description = ""
    if tender.description:
        # 移除特殊字符和多余空格
        desc = tender.description.strip()
        # 移除常见的无用文本
        noise_patterns = ["点击查看详情", "更多信息", "详见附件", "null", "none"]
        for pattern in noise_patterns:
            desc = desc.replace(pattern, "")
        # 截取前150个字符
        description = desc[:150] + "..." if len(desc) > 150 else desc

    # 清理联系方式
    contact = ""
    if tender.contact_info and tender.contact_info.strip():
        contact = tender.contact_info.strip()[:100]  # 限制长度
    else:
        contact = "详见招标文件"

    # 构建单条消息
    content = f"""# 📋 {tender.title}

🏢 **公司**: {tender.company_name}
🏭 **行业**: {industry_name}
📅 **截止**: {deadline_str}"""

    if description:
        content += f"\n📝 **描述**: {description}"

    content += f"""
📞 **联系**: {contact}
🔗 **详情**: {tender.source_url}

---
💡 *货代招标情报 - {datetime.now().strftime('%Y-%m-%d %H:%M')}*
"""

    # 发送消息
    data = {
        "msgtype": "markdown",
        "markdown": {
            "title": f"招标 {tender.title}",
            "text": content
        }
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(WEBHOOK_URL, json=data)
            result = response.json()

            if result.get("errcode") == 0:
                return True, "发送成功"
            else:
                return False, result.get("errmsg", "未知错误")
    except Exception as e:
        return False, str(e)


async def push_to_dingtalk(tenders, title):
    """推送招标信息到钉钉群（每条独立发送）"""
    success_count = 0
    fail_count = 0

    for i, tender in enumerate(tenders, 1):
        print(f"\n发送第 {i}/{len(tenders)} 条: {tender.title[:40]}...")
        success, message = await push_one_tender(tender)

        if success:
            print(f"  ✅ 成功")
            success_count += 1
        else:
            print(f"  ❌ 失败: {message}")
            fail_count += 1

        # 避免发送过快，钉钉限制频率
        if i < len(tenders):
            await asyncio.sleep(1)

    return success_count > 0, f"成功 {success_count} 条，失败 {fail_count} 条"


async def push_latest_tenders(count=15):
    """推送最新的招标信息"""
    print("=" * 70)
    print("招标 推送到钉钉群")
    print("=" * 70)

    # 获取最新数据
    tenders = await get_latest_tenders(count)

    if not tenders:
        print("没有数据可推送")
        return

    print(f"\n准备推送 {len(tenders)} 条最新招标信息")
    print("推送内容预览:")

    # 显示前5条
    print("\n前5条数据:")
    for i, t in enumerate(tenders[:5], 1):
        deadline_str = t.deadline.strftime('%Y-%m-%d') if t.deadline else '未设置'
        print(f"  {i}. [{t.industry}] {t.title[:50]}...")
        print(f"     公司: {t.company_name}")
        print(f"     截止: {deadline_str}")

    if len(tenders) > 5:
        print(f"  ... 还有 {len(tenders) - 5} 条")

    # 推送
    print("\n正在推送到钉钉群...")
    print(f"准备发送 {len(tenders)} 条独立消息\n")

    success, message = await push_to_dingtalk(tenders, "最新招标信息")

    print("\n" + "=" * 70)
    if success:
        print(f"✅ 推送完成！{message}")
    else:
        print(f"❌ 推送失败: {message}")
    print("=" * 70)

    return success


async def push_by_industry():
    """按行业推送招标信息"""
    print("=" * 70)
    print("招标 按行业推送到钉钉群")
    print("=" * 70)

    # 获取最新数据
    tenders = await get_latest_tenders(50)

    if not tenders:
        print("没有数据可推送")
        return

    # 按行业分组
    industries = {}
    for tender in tenders:
        ind = tender.industry
        if ind not in industries:
            industries[ind] = []
        industries[ind].append(tender)

    print(f"\n准备推送 {len(tenders)} 条信息，涵盖 {len(industries)} 个行业")

    # 推送每个行业
    success_count = 0
    for ind, items in industries.items():
        print(f"\n推送 {ind} 行业 ({len(items)} 条)...")

        success, message = await push_to_dingtalk(items, f"{ind.upper()}行业招标信息")

        if success:
            print(f"  ✅ 成功")
            success_count += 1
        else:
            print(f"  ❌ 失败: {message}")

        # 避免发送过快
        await asyncio.sleep(2)

    print(f"\n推送完成: {success_count}/{len(industries)} 个行业")

    return success_count > 0


async def push_urgent_tenders():
    """推送即将截止的招标信息"""
    print("=" * 70)
    print("招标 推送即将截止的招标信息")
    print("=" * 70)

    async with AsyncSessionLocal() as session:
        # 查询7天内截止的招标
        from datetime import timedelta
        deadline_limit = datetime.now() + timedelta(days=7)

        result = await session.execute(
            select(TenderTable)
            .where(TenderTable.deadline <= deadline_limit)
            .where(TenderTable.deadline >= datetime.now())
            .order_by(TenderTable.deadline.asc())
        )
        tenders = result.scalars().all()

    if not tenders:
        print("\n没有即将截止的招标信息")
        return

    print(f"\n找到 {len(tenders)} 条即将截止的招标信息")

    # 显示预览
    print("\n即将截止的招标:")
    for i, t in enumerate(tenders[:5], 1):
        deadline_str = t.deadline.strftime('%Y-%m-%d') if t.deadline else '未设置'
        days_left = (t.deadline - datetime.now()).days if t.deadline else 0
        print(f"  {i}. [{t.industry}] {t.title[:45]}...")
        print(f"     截止: {deadline_str} (还有{days_left}天)")
        print(f"     公司: {t.company_name}")

    if len(tenders) > 5:
        print(f"  ... 还有 {len(tenders) - 5} 条")

    # 推送
    print("\n正在推送到钉钉群...")
    success, message = await push_to_dingtalk(tenders, "即将截止的招标信息")

    if success:
        print("✅ 推送成功！")
    else:
        print(f"❌ 推送失败: {message}")

    return success


async def push_new_tenders():
    """推送今日新增的招标信息"""
    print("=" * 70)
    print("招标 推送今日新增招标信息")
    print("=" * 70)

    async with AsyncSessionLocal() as session:
        # 查询今天新增的数据
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        result = await session.execute(
            select(TenderTable)
            .where(TenderTable.created_at >= today_start)
            .order_by(TenderTable.created_at.desc())
        )
        tenders = result.scalars().all()

    if not tenders:
        print("\n今天没有新增数据")
        return

    print(f"\n今日新增 {len(tenders)} 条招标信息")

    # 显示预览
    print("\n今日新增:")
    for i, t in enumerate(tenders[:5], 1):
        deadline_str = t.deadline.strftime('%Y-%m-%d') if t.deadline else '未设置'
        print(f"  {i}. {t.title[:50]}...")
        print(f"     公司: {t.company_name}")
        print(f"     截止: {deadline_str}")

    # 推送
    print("\n正在推送到钉钉群...")
    success, message = await push_to_dingtalk(tenders, "今日新增招标")

    if success:
        print("✅ 推送成功！")
    else:
        print(f"❌ 推送失败: {message}")

    return success


async def show_menu():
    """显示菜单"""
    print("\n" + "=" * 70)
    print("招标 钉钉群推送选项")
    print("=" * 70)
    print("请选择推送方式:")
    print("  1. 推送最新招标信息（前15条）")
    print("  2. 按行业推送招标信息")
    print("  3. 推送即将截止的招标（7天内）")
    print("  4. 推送今日新增招标")
    print("  5. 自定义推送数量")
    print("  0. 退出")
    print("=" * 70)


async def main():
    """主函数"""
    await show_menu()

    # 简化处理：直接推送最新15条
    choice = "1"  # 默认推送最新15条

    if choice == "1":
        await push_latest_tenders(10)
    elif choice == "2":
        await push_by_industry()
    elif choice == "3":
        await push_urgent_tenders()
    elif choice == "4":
        await push_new_tenders()

    print("\n" + "=" * 70)
    print("推送完成！")
    print("=" * 70)
    print("\n💡 提示:")
    print("  - 所有消息已包含'招标'关键词")
    print("  - 可以在钉钉群中查看完整信息")
    print("  - 如需查询更多数据，可访问 API 服务")
    print("=" * 70)


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
