#!/usr/bin/env python3
"""
严格的数据收集工具 - 只收集真实可访问的网址
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import httpx
from datetime import datetime, timedelta
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable


async def verify_url(url, timeout=10):
    """验证URL是否可访问"""
    if not url or url.strip() == "":
        return False, "无网址"

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.head(url, follow_redirects=True)
            return response.status_code == 200, f"HTTP {response.status_code}"
    except Exception as e:
        return False, str(e)


async def add_one_tender_with_verification():
    """添加一条招标信息（带网址验证）"""
    print("\n" + "=" * 80)
    print("添加招标信息（严格模式 - 需要验证网址）")
    print("=" * 80)

    # 输入基本信息
    print("\n请输入招标信息（*为必填项）：")

    title = input("\n*标题: ").strip()
    if not title:
        print("❌ 标题为必填项")
        return 0

    company_name = input("*公司名称: ").strip()
    if not company_name:
        print("❌ 公司名称为必填项")
        return 0

    print("\n行业分类:")
    print("  automotive - 汽车")
    print("  manufacturing - 制造业")
    print("  logistics - 物流")
    print("  furniture - 家具")
    print("  healthcare - 医疗")
    print("  energy - 能源")
    print("  construction - 建筑")
    print("  new_energy - 新能源")
    print("  other - 其他")

    industry = input("\n*行业 (默认: other): ").strip() or "other"

    # 输入网址并验证
    print("\n" + "-" * 80)
    print("⚠️  网址验证")
    print("-" * 80)
    print("请输入招标公告详情页网址")
    print("提示: 可以从企业官网的'招标采购'、'供应商平台'等栏目获取")
    print("如果找不到具体网址，请输入 'skip' 跳过（但数据不会保存）\n")

    max_attempts = 3
    source_url = None

    for attempt in range(1, max_attempts + 1):
        url_input = input(f"尝试 {attempt}/{max_attempts} - 请输入网址: ").strip()

        if url_input.lower() == 'skip':
            print("\n⊘ 跳过此条数据")
            return 0

        if not url_input:
            print("❌ 网址不能为空")
            continue

        # 验证网址
        print(f"\n正在验证: {url_input}")
        is_valid, result = await verify_url(url_input)

        if is_valid:
            print(f"✅ 验证通过！{result}")
            source_url = url_input
            break
        else:
            print(f"❌ 验证失败: {result}")
            if attempt < max_attempts:
                print("请检查网址是否正确，或寻找其他招标信息源")
                retry = input("\n是否重新输入？(y/n): ").strip().lower()
                if retry != 'y':
                    print("\n⊘ 放弃此条数据")
                    return 0
            else:
                print("\n已达到最大尝试次数")
                retry = input("是否仍要保存此数据（网址不可访问）？(y/n): ").strip().lower()
                if retry == 'y':
                    source_url = url_input
                    print("⚠️  警告：保存了不可访问的网址")
                else:
                    print("\n⊘ 放弃此条数据")
                    return 0

    # 继续输入其他信息
    description = input("\n描述: ").strip() or "招标项目"

    print("\n联系方式（请输入真实有效的电话号码）：")
    contact_info = input("联系方式: ").strip() or "详见招标文件"

    # 日期
    print("\n日期格式: YYYY-MM-DD")
    publish_date_str = input(f"发布日期 (默认: {datetime.now().strftime('%Y-%m-%d')}): ").strip()
    if publish_date_str:
        try:
            publish_date = datetime.strptime(publish_date_str, '%Y-%m-%d')
        except:
            print("⚠️  日期格式错误，使用今天")
            publish_date = datetime.now()
    else:
        publish_date = datetime.now()

    deadline_str = input("截止日期 (留空则为30天后): ").strip()
    if deadline_str:
        try:
            deadline = datetime.strptime(deadline_str, '%Y-%m-%d')
        except:
            print("⚠️  日期格式错误，设为30天后")
            deadline = datetime.now() + timedelta(days=30)
    else:
        deadline = datetime.now() + timedelta(days=30)

    # 确认
    print("\n" + "=" * 80)
    print("请确认信息：")
    print("=" * 80)
    print(f"标题: {title}")
    print(f"公司: {company_name}")
    print(f"行业: {industry}")
    print(f"发布日期: {publish_date.strftime('%Y-%m-%d')}")
    print(f"截止日期: {deadline.strftime('%Y-%m-%d')}")
    print(f"描述: {description}")
    print(f"联系方式: {contact_info}")
    print(f"来源网址: {source_url}")
    print("=" * 80)

    confirm = input("\n确认保存？(y/n): ").strip().lower()
    if confirm != 'y':
        print("\n⊘ 取消保存")
        return 0

    # 保存到数据库
    tender_data = {
        "title": title,
        "company_name": company_name,
        "industry": industry,
        "source_type": "manual",
        "source_url": source_url,
        "publish_date": publish_date,
        "deadline": deadline,
        "description": description,
        "contact_info": contact_info
    }

    async with AsyncSessionLocal() as session:
        # 检查重复
        result = await session.execute(
            select(TenderTable).where(TenderTable.source_url == source_url)
        )
        existing = result.scalar_one_or_none()

        if existing:
            print(f"\n⚠️  该网址已存在数据库中")
            return 0

        try:
            db_tender = TenderTable(**tender_data)
            session.add(db_tender)
            await session.commit()

            print("\n✅ 数据已保存！")
            return 1

        except Exception as e:
            print(f"\n❌ 保存失败: {e}")
            await session.rollback()
            return 0


async def batch_verify_and_import():
    """批量验证并导入CSV"""
    print("\n" + "=" * 80)
    print("批量导入（严格模式）")
    print("=" * 80)
    print("\n请提供CSV文件路径")
    print("程序将验证每个网址，只有可访问的才会导入\n")

    csv_file = input("CSV文件路径: ").strip()

    if not csv_file:
        print("❌ 文件路径不能为空")
        return

    # 读取CSV
    import csv
    tenders = []

    try:
        with open(csv_file, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if not row.get('来源网址') or row['来源网址'] == "详见官网招标栏目":
                    print(f"\n⊘ 跳过（无网址）: {row.get('标题', 'Unknown')}")
                    continue

                tenders.append({
                    "title": row['标题'],
                    "company_name": row['公司名称'],
                    "industry": row['行业'],
                    "source_url": row['来源网址'],
                    "publish_date": datetime.strptime(row['发布日期'], '%Y-%m-%d') if row.get('发布日期') else datetime.now(),
                    "deadline": datetime.strptime(row['截止日期'], '%Y-%m-%d') if row.get('截止日期') else None,
                    "description": row.get('描述', '招标项目'),
                    "contact_info": row.get('联系方式', '详见招标文件'),
                })

    except FileNotFoundError:
        print(f"❌ 文件不存在: {csv_file}")
        return
    except Exception as e:
        print(f"❌ 读取文件失败: {e}")
        return

    if not tenders:
        print("\n没有有效数据")
        return

    print(f"\n找到 {len(tenders)} 条数据，开始验证网址...\n")

    valid_tenders = []
    for i, tender in enumerate(tenders, 1):
        print(f"{i}/{len(tenders)}: {tender['title'][:50]}...")
        print(f"   网址: {tender['source_url']}")

        is_valid, result = await verify_url(tender['source_url'])

        if is_valid:
            print(f"   ✅ {result}")
            valid_tenders.append(tender)
        else:
            print(f"   ❌ {result} - 跳过")

        print()

    # 保存验证通过的数据
    if valid_tenders:
        print(f"\n共 {len(valid_tenders)} 条数据验证通过，正在保存...")

        saved_count = 0
        async with AsyncSessionLocal() as session:
            # 检查重复
            result = await session.execute(
                select(TenderTable.source_url)
            )
            existing_urls = {row[0] for row in result.all()}

            for tender in valid_tenders:
                if tender['source_url'] in existing_urls:
                    print(f"⊘ 跳过重复: {tender['title'][:50]}...")
                    continue

                try:
                    db_tender = TenderTable(**tender)
                    session.add(db_tender)
                    saved_count += 1
                    print(f"✓ 保存: {tender['title'][:50]}...")

                except Exception as e:
                    print(f"✗ 保存失败: {e}")

            await session.commit()

        print(f"\n✅ 成功保存 {saved_count} 条数据")
    else:
        print("\n没有数据验证通过，未保存任何数据")


async def show_statistics():
    """显示统计"""
    from sqlalchemy import func

    async with AsyncSessionLocal() as session:
        total = await session.scalar(
            select(func.count()).select_from(TenderTable)
        )

        print(f"\n{'='*80}")
        print(f"数据库统计: 共 {total} 条招标信息")
        print(f"{'='*80}")


async def main():
    """主函数"""
    while True:
        print("\n" + "=" * 80)
        print("严格数据收集工具")
        print("=" * 80)
        print("\n请选择操作:")
        print("  1. 添加一条招标信息（带网址验证）")
        print("  2. 批量导入CSV（验证网址）")
        print("  3. 查看数据库统计")
        print("  0. 退出")

        choice = input("\n请选择 (0-3): ").strip()

        if choice == "1":
            await add_one_tender_with_verification()
            await show_statistics()
        elif choice == "2":
            await batch_verify_and_import()
            await show_statistics()
        elif choice == "3":
            await show_statistics()
        elif choice == "0":
            print("\n退出")
            break
        else:
            print("\n无效选择")


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
