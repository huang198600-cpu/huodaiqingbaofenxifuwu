#!/usr/bin/env python3
"""
交互式招标数据收集助手
引导用户逐步收集真实招标数据
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import httpx
from datetime import datetime, timedelta
from sqlalchemy import select, func
from src.database import AsyncSessionLocal
from src.models.database import TenderTable


class TenderCollectionAssistant:
    """招标数据收集助手"""

    def __init__(self):
        self.collected_count = 0

    def show_welcome(self):
        """显示欢迎信息"""
        print("\n" + "=" * 80)
        print("📢 招标数据收集助手")
        print("=" * 80)
        print("\n我们将一起收集真实的招标数据！")
        print("\n工作流程：")
        print("  1️⃣  我提供查找招标信息的途径")
        print("  2️⃣  您找到招标公告网页")
        print("  3️⃣  粘贴网址，我自动验证")
        print("  4️⃣  填写招标信息")
        print("  5️⃣  保存到数据库")
        print("\n💡 提示: 您可以随时输入 'quit' 退出")
        print("=" * 80)

    def show_search_tips(self):
        """显示搜索技巧"""
        print("\n" + "=" * 80)
        print("🔍 查找招标信息的途径")
        print("=" * 80)
        print("\n【方法 1】企业官网（推荐）")
        print("  搜索关键词: 公司名称 + '招标采购' 或 '供应商平台'")
        print("  示例:")
        print("    - '比亚迪 招标采购'")
        print("    - '格力 供应商平台'")
        print("    - '三一重工 招标公告'")
        print("\n【方法 2】政府招标平台")
        print("  中国政府采购网: http://www.ccgp.gov.cn")
        print("  千里马招标网: https://www.qianlima.com")
        print("\n【方法 3】直接联系企业")
        print("  拨打企业采购部电话")
        print("  询问是否有招标信息")
        print("\n【常见招标栏目名称】")
        print("  - 招标采购")
        print("  - 供应商平台")
        print("  - 采购信息")
        print("  - 招标公告")
        print("  - 供应商门户")
        print("=" * 80)

    async def verify_url(self, url, timeout=10):
        """验证网址"""
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.head(url, follow_redirects=True)
                return response.status_code == 200, f"HTTP {response.status_code}"
        except Exception as e:
            return False, str(e)

    async def collect_one(self):
        """收集一条招标信息"""
        print("\n" + "▶" * 40)
        print("开始收集第 {} 条招标信息".format(self.collected_count + 1))
        print("▶" * 40)

        # 步骤 1：询问用户是否已找到网址
        print("\n📍 步骤 1/6: 查找招标信息")
        print("-" * 80)

        ready = input("\n您是否已找到招标公告网页？(y/n/search): ").strip().lower()

        if ready == 'n':
            print("\n没关系，让我帮您！")
            self.show_search_tips()
            print("\n请先去查找，找到了再回来继续。")
            print("输入 'quit' 退出，或按回车继续...")
            choice = input("\n> ").strip()
            if choice.lower() == 'quit':
                return False
        elif ready == 'search':
            self.show_search_tips()
            print("\n请先去查找，找到了再回来继续。")
            print("按回车继续...")
            input("\n> ")

        # 步骤 2：获取网址并验证
        print("\n📍 步骤 2/6: 验证网址")
        print("-" * 80)

        max_attempts = 5
        source_url = None

        for attempt in range(1, max_attempts + 1):
            print(f"\n请粘贴招标公告网址（尝试 {attempt}/{max_attempts}）:")
            url = input("> ").strip()

            if url.lower() == 'quit':
                return False

            if not url:
                print("❌ 网址不能为空")
                continue

            print(f"\n正在验证: {url}")
            is_valid, result = await self.verify_url(url)

            if is_valid:
                print(f"✅ 验证通过！({result})")
                source_url = url
                break
            else:
                print(f"❌ 验证失败: {result}")
                if attempt < max_attempts:
                    retry = input("\n是否重新输入？(y/n/quit): ").strip().lower()
                    if retry == 'quit':
                        return False
                    elif retry == 'n':
                        print("\n跳过这条数据")
                        return True
                else:
                    print("\n已达到最大尝试次数")
                    force = input("\n是否仍要保存？(y/n): ").strip().lower()
                    if force == 'y':
                        source_url = url
                        print("⚠️  警告：保存了可能不可访问的网址")
                    else:
                        return True

        # 步骤 3：输入标题
        print("\n📍 步骤 3/6: 输入招标信息")
        print("-" * 80)

        title = input("\n招标标题: ").strip()
        if not title or title.lower() == 'quit':
            return False

        if not title.startswith("【招标】"):
            title = f"【招标】{title}"

        # 步骤 4：输入公司信息
        company_name = input("\n公司名称: ").strip()
        if not company_name or company_name.lower() == 'quit':
            return False

        print("\n行业分类:")
        print("  1. automotive (汽车)")
        print("  2. manufacturing (制造业)")
        print("  3. logistics (物流)")
        print("  4. furniture (家具)")
        print("  5. healthcare (医疗)")
        print("  6. energy (能源)")
        print("  7. construction (建筑)")
        print("  8. new_energy (新能源)")
        print("  9. other (其他)")

        industry_map = {
            '1': 'automotive',
            '2': 'manufacturing',
            '3': 'logistics',
            '4': 'furniture',
            '5': 'healthcare',
            '6': 'energy',
            '7': 'construction',
            '8': 'new_energy',
            '9': 'other'
        }

        industry_choice = input("\n请选择行业编号 (1-9, 默认9): ").strip() or '9'
        industry = industry_map.get(industry_choice, 'other')

        # 步骤 5：输入详细信息
        description = input("\n项目描述: ").strip() or "招标项目"
        contact_info = input("\n联系方式 (电话): ").strip() or "详见招标文件"

        print("\n日期格式: YYYY-MM-DD (直接回车使用默认值)")
        publish_date_str = input(f"发布日期 (默认今天): ").strip()
        try:
            publish_date = datetime.strptime(publish_date_str, '%Y-%m-%d') if publish_date_str else datetime.now()
        except:
            publish_date = datetime.now()

        deadline_str = input("截止日期 (默认30天后): ").strip()
        try:
            deadline = datetime.strptime(deadline_str, '%Y-%m-%d') if deadline_str else datetime.now() + timedelta(days=30)
        except:
            deadline = datetime.now() + timedelta(days=30)

        # 步骤 6：确认并保存
        print("\n📍 步骤 6/6: 确认并保存")
        print("-" * 80)
        print("\n请确认信息：")
        print(f"  标题: {title}")
        print(f"  公司: {company_name}")
        print(f"  行业: {industry}")
        print(f"  网址: {source_url}")
        print(f"  描述: {description}")
        print(f"  联系: {contact_info}")
        print(f"  发布: {publish_date.strftime('%Y-%m-%d')}")
        print(f"  截止: {deadline.strftime('%Y-%m-%d')}")
        print("-" * 80)

        confirm = input("\n确认保存？(y/n): ").strip().lower()
        if confirm != 'y':
            print("\n⊘ 已取消")
            return True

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
                print(f"\n⚠️  该网址已存在于数据库中")
                return True

            try:
                db_tender = TenderTable(**tender_data)
                session.add(db_tender)
                await session.commit()

                self.collected_count += 1
                print(f"\n✅ 第 {self.collected_count} 条数据已保存！")
                return True

            except Exception as e:
                print(f"\n❌ 保存失败: {e}")
                await session.rollback()
                return False

    async def show_statistics(self):
        """显示统计"""
        async with AsyncSessionLocal() as session:
            total = await session.scalar(
                select(func.count()).select_from(TenderTable)
            )

            if total == 0:
                print("\n📊 数据库为空，开始收集吧！")
                return

            result = await session.execute(
                select(TenderTable.industry, func.count())
                .group_by(TenderTable.industry)
            )
            by_industry = {row[0]: row[1] for row in result.all()}

            print(f"\n📊 数据库统计: 共 {total} 条")
            print("-" * 40)
            for industry, count in sorted(by_industry.items(), key=lambda x: x[1], reverse=True):
                print(f"  {industry:15} {count:3} 条")

    async def run(self):
        """运行收集助手"""
        self.show_welcome()

        # 显示当前统计
        await self.show_statistics()

        while True:
            print("\n" + "=" * 80)
            print("菜单:")
            print("  1. 收集一条招标信息")
            print("  2. 查看统计")
            print("  3. 查看搜索技巧")
            print("  0. 退出")
            print("=" * 80)

            choice = input("\n请选择 (0-3): ").strip()

            if choice == '1':
                success = await self.collect_one()
                if not success:
                    print("\n👋 收集已停止")
                    break
                await self.show_statistics()

                # 询问是否继续
                continue_choice = input("\n是否继续收集？(y/n): ").strip().lower()
                if continue_choice != 'y':
                    print("\n👋 收集已完成")
                    break

            elif choice == '2':
                await self.show_statistics()

            elif choice == '3':
                self.show_search_tips()

            elif choice == '0':
                print("\n👋 感谢使用！")
                break

            else:
                print("\n❌ 无效选择")

        # 最终统计
        print("\n" + "=" * 80)
        print("📊 本次收集统计")
        print("=" * 80)
        await self.show_statistics()
        print("\n✅ 数据收集完成！")
        print("\n💡 下一步:")
        print("   - 推送到钉钉群: python3 scripts/push_to_dingtalk_group.py")
        print("   - 验证网址: python3 scripts/verify_url.py")
        print("=" * 80)


async def main():
    """主函数"""
    assistant = TenderCollectionAssistant()
    await assistant.run()


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
