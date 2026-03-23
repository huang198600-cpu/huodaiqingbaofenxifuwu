#!/usr/bin/env python3
"""
真实招标数据收集工具 - 提供多种数据来源方案
方案1: 从公开招标网站采集（符合robot.txt）
方案2: 从CSV文件批量导入
方案3: 从企业官网采集（需要提供URL列表）
方案4: 手动输入（适合少量数据）
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import httpx
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from urllib import robotparser
from urllib.parse import urljoin, urlparse
import time
import csv
from sqlalchemy import select, func
from src.database import AsyncSessionLocal
from src.models.database import TenderTable


# 允许爬取的招标网站列表（需要遵守爬虫规范）
APPROVED_SOURCES = {
    "千里马招标网": "https://www.qianlima.com",
    "东方招标网": "https://www.cnbid.info",
}


class RobotsCompliantCollector:
    """遵守robot.txt规范的采集器"""

    def __init__(self):
        self.robots_cache = {}
        self.min_interval = 3  # 最小请求间隔3秒
        self.last_request = {}

    def check_robots_txt(self, base_url, user_agent='*'):
        """检查robot.txt"""
        if base_url in self.robots_cache:
            return self.robots_cache[base_url]

        robots_url = f"{base_url}/robots.txt"
        rp = robotparser.RobotFileParser()
        rp.set_url(robots_url)

        try:
            rp.read()
            self.robots_cache[base_url] = rp
            print(f"✓ 已加载 {base_url}/robots.txt")
            return rp
        except Exception as e:
            print(f"⚠️  无法获取 {robots_url}: {e}")
            self.robots_cache[base_url] = None
            return None

    async def fetch(self, url, headers=None):
        """获取页面"""
        parsed = urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"

        # 检查robot.txt
        rp = self.check_robots_txt(base_url)
        if rp and not rp.can_fetch('*', url):
            print(f"❌ robot.txt 禁止访问: {url}")
            return None

        # 限流
        if base_url in self.last_request:
            elapsed = time.time() - self.last_request[base_url]
            if elapsed < self.min_interval:
                await asyncio.sleep(self.min_interval - elapsed)

        # 请求
        default_headers = {
            'User-Agent': 'Mozilla/5.0 (compatible; TenderBot/1.0; +https://github.com/tender-bot)',
        }
        if headers:
            default_headers.update(headers)

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=default_headers, follow_redirects=True)
                self.last_request[base_url] = time.time()

                if response.status_code == 200:
                    return response.text
                else:
                    print(f"⚠️  HTTP {response.status_code}: {url}")
                    return None

        except Exception as e:
            print(f"❌ 请求失败 {url}: {e}")
            return None


async def collect_from_websites():
    """从允许的网站采集"""
    print("\n" + "="*70)
    print("方案1: 从招标网站采集")
    print("="*70)

    print("\n可用的数据源:")
    for name, url in APPROVED_SOURCES.items():
        print(f"  - {name}: {url}")

    print("\n⚠️  注意: 实际采集需要分析网站结构，可能需要调整解析逻辑")
    print("建议使用方案2（CSV导入）或方案3（手动输入）")

    return []


async def import_from_csv(csv_file=None):
    """从CSV文件导入"""
    print("\n" + "="*70)
    print("方案2: 从CSV文件导入")
    print("="*70)

    # 如果没有指定文件，创建示例文件
    if not csv_file:
        csv_file = "tenders_import_example.csv"
        print(f"\n创建示例文件: {csv_file}")
        print("请编辑此文件，填入真实招标数据后重新运行")

        # 创建示例CSV
        with open(csv_file, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow([
                '标题', '公司名称', '行业', '发布日期', '截止日期',
                '描述', '联系方式', '来源网址'
            ])

            # 示例数据
            writer.writerow([
                '【招标】比亚迪股份有限公司国际物流服务采购项目',
                '比亚迪股份有限公司',
                'automotive',
                '2026-02-09',
                '2026-03-15',
                '新能源汽车出口国际物流服务，包括海运、空运，年运输量约10万吨。',
                '比亚迪采购部 0755-89888888',
                'https://www.byd.com/tender/20260209'
            ])

            writer.writerow([
                '【招标】格力电器股份有限公司出口货运代理招标',
                '格力电器股份有限公司',
                'manufacturing',
                '2026-02-08',
                '2026-03-10',
                '空调器出口一带一路国家，需要海运服务，年运输量约5000个集装箱。',
                '格力国际物流 0756-34567890',
                'https://www.gree.com/tender/20260208'
            ])

        print("\nCSV文件格式说明:")
        print("  标题: 招标项目标题")
        print("  公司名称: 招标单位全称")
        print("  行业: automotive/manufacturing/logistics/furniture/healthcare/energy/construction/other")
        print("  发布日期: YYYY-MM-DD")
        print("  截止日期: YYYY-MM-DD")
        print("  描述: 招标项目详细描述")
        print("  联系方式: 联系人电话")
        print("  来源网址: 招标公告详情页URL")

        print(f"\n✓ 示例文件已创建: {csv_file}")
        print("  请编辑此文件填入真实数据后，运行:")
        print(f"  python3 scripts/collect_real_tenders_v2.py csv {csv_file}")

        return 0

    # 导入CSV
    print(f"\n正在导入: {csv_file}")

    tenders = []
    try:
        with open(csv_file, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    # 解析日期
                    publish_date = datetime.strptime(row['发布日期'], '%Y-%m-%d') if row.get('发布日期') else datetime.now()
                    deadline = datetime.strptime(row['截止日期'], '%Y-%m-%d') if row.get('截止日期') else None

                    tender_data = {
                        "title": row['标题'],
                        "company_name": row['公司名称'],
                        "industry": row['行业'],
                        "source_type": "manual",
                        "source_url": row['来源网址'],
                        "publish_date": publish_date,
                        "deadline": deadline,
                        "description": row['描述'],
                        "contact_info": row['联系方式']
                    }
                    tenders.append(tender_data)

                except Exception as e:
                    print(f"⚠️  跳过无效行: {e}")
                    continue

    except FileNotFoundError:
        print(f"❌ 文件不存在: {csv_file}")
        return 0

    if not tenders:
        print("❌ 没有有效数据")
        return 0

    # 保存到数据库
    return await save_tenders(tenders)


async def manual_input():
    """手动输入"""
    print("\n" + "="*70)
    print("方案3: 手动输入招标信息")
    print("="*70)

    print("\n请输入招标信息（留空跳过）:")

    tender_data = {
        "title": input("标题: ").strip() or None,
        "company_name": input("公司名称: ").strip() or None,
        "industry": input("行业(automotive/manufacturing/logistics/other): ").strip() or "other",
        "source_url": input("来源网址: ").strip() or "https://manual.example.com",
        "description": input("描述: ").strip() or "招标项目",
        "contact_info": input("联系方式: ").strip() or "详见招标文件",
    }

    if not tender_data["title"] or not tender_data["company_name"]:
        print("❌ 标题和公司名称为必填项")
        return 0

    # 设置日期
    tender_data["publish_date"] = datetime.now()
    deadline_str = input("截止日期(YYYY-MM-DD, 留空为30天后): ").strip()
    if deadline_str:
        try:
            tender_data["deadline"] = datetime.strptime(deadline_str, '%Y-%m-%d')
        except:
            print("⚠️  日期格式错误，设为30天后")
            tender_data["deadline"] = datetime.now() + timedelta(days=30)
    else:
        tender_data["deadline"] = datetime.now() + timedelta(days=30)

    tender_data["source_type"] = "manual"

    # 保存
    return await save_tenders([tender_data])


async def save_tenders(tenders):
    """保存招标数据"""
    if not tenders:
        return 0

    print(f"\n{'='*70}")
    print(f"保存 {len(tenders)} 条招标信息")
    print(f"{'='*70}")

    saved_count = 0

    async with AsyncSessionLocal() as session:
        # 检查重复
        result = await session.execute(
            select(TenderTable.source_url)
        )
        existing_urls = {row[0] for row in result.all()}

        for tender_data in tenders:
            if tender_data["source_url"] in existing_urls:
                print(f"⊘ 跳过重复: {tender_data['title'][:50]}...")
                continue

            try:
                db_tender = TenderTable(**tender_data)
                session.add(db_tender)
                saved_count += 1
                deadline_str = tender_data['deadline'].strftime('%Y-%m-%d') if tender_data.get('deadline') else '未设置'
                print(f"✓ [{tender_data['industry']:12}] {tender_data['title'][:45]}...")
                print(f"  公司: {tender_data['company_name']}")
                print(f"  截止: {deadline_str}")

            except Exception as e:
                print(f"✗ 保存失败: {e}")

        await session.commit()

    print(f"\n✅ 成功保存 {saved_count} 条数据")
    return saved_count


async def show_statistics():
    """显示统计"""
    async with AsyncSessionLocal() as session:
        total = await session.scalar(
            select(func.count()).select_from(TenderTable)
        )

        result = await session.execute(
            select(TenderTable.industry, func.count())
            .group_by(TenderTable.industry)
        )
        by_industry = {row[0]: row[1] for row in result.all()}

        print(f"\n{'='*70}")
        print(f"数据库统计: 共 {total} 条")
        print(f"{'='*70}")
        if by_industry:
            print("\n按行业:")
            for ind, count in sorted(by_industry.items(), key=lambda x: x[1], reverse=True):
                print(f"  {ind:15} {count:3} 条")


async def main():
    """主函数"""
    import sys

    print("\n" + "="*70)
    print("真实招标数据收集工具")
    print("="*70)

    # 检查命令行参数
    if len(sys.argv) > 1:
        mode = sys.argv[1]

        if mode == "csv" and len(sys.argv) > 2:
            # 导入CSV
            count = await import_from_csv(sys.argv[2])
        elif mode == "manual":
            # 手动输入
            count = await manual_input()
        elif mode == "web":
            # 网站采集
            await collect_from_websites()
            count = 0
        else:
            print(f"\n未知模式: {mode}")
            print("\n用法:")
            print("  python3 scripts/collect_real_tenders_v2.py csv [文件名]")
            print("  python3 scripts/collect_real_tenders_v2.py manual")
            print("  python3 scripts/collect_real_tenders_v2.py web")
            count = 0
    else:
        # 显示菜单
        print("\n请选择数据收集方式:")
        print("  1. 从CSV文件导入（推荐）")
        print("  2. 手动输入")
        print("  3. 从网站采集（需要遵守robot.txt）")
        print("  0. 退出")

        choice = input("\n请选择 (0-3): ").strip()

        if choice == "1":
            await import_from_csv()
            count = 0
        elif choice == "2":
            count = await manual_input()
        elif choice == "3":
            await collect_from_websites()
            count = 0
        else:
            print("退出")
            count = 0

    # 显示统计
    await show_statistics()

    print("\n" + "="*70)
    print("操作完成")
    print("="*70)


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
