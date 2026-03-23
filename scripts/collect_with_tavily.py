#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
使用 Tavily Search API 收集招标信息

使用方法：
    python scripts/collect_with_tavily.py company 比亚迪
    python scripts/collect_with_tavily.py industry automotive
    python scripts/collect_with_tavily.py keywords "国际物流 招标 2026"
"""
import argparse
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv

# 添加项目根目录到路径 - 必须在导入 src 之前
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.services.company_classifier import classify_company
from src.services.dingtalk_webhook import get_webhook_publisher
from src.services.tavily_client import search_tenders
from src.services.tavily_publisher import get_publisher
from src.services.tender_extractor import get_extractor
from src.services.url_verifier import get_verifier
from src.models.database import TenderTable, async_session_maker
from sqlalchemy import select

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TavilyCollectionPipeline:
    """Tavily 招标数据收集管道"""

    def __init__(self):
        """初始化管道"""
        self.verifier = get_verifier()
        self.extractor = get_extractor()

    def search_tenders(self, company_name: str = None, industry: str = None, keywords: str = None) -> List[Dict[str, Any]]:
        """
        搜索招标信息

        Args:
            company_name: 公司名称
            industry: 行业
            keywords: 关键词

        Returns:
            搜索结果列表
        """
        print("🔍 搜索招标信息...")

        search_params = {}
        if company_name:
            search_params['company_name'] = company_name
            print(f"   按公司搜索: {company_name}")
        elif industry:
            search_params['industry'] = industry
            print(f"   按行业搜索: {industry}")
        elif keywords:
            search_params['keywords'] = keywords
            print(f"   按关键词搜索: {keywords}")
        else:
            print("   使用默认搜索词")
            search_params['keywords'] = "招标采购 国际物流 2026"

        results = search_tenders(**search_params)
        print(f"✅ 找到 {len(results)} 条搜索结果")

        return results

    async def verify_urls(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        验证网址可访问性

        Args:
            results: 搜索结果列表

        Returns:
            有效网址的结果列表
        """
        print("")
        print("🔗 验证网址可访问性...")

        valid_results = await self.verifier.filter_valid_urls_async(results)

        print(f"✅ {len(valid_results)}/{len(results)} 个网址有效")

        return valid_results

    def extract_info(self, results: List[Dict[str, Any]], search_query: str = '') -> List[Dict[str, Any]]:
        """
        提取结构化信息

        Args:
            results: 搜索结果列表
            search_query: 搜索关键词

        Returns:
            提取的数据列表
        """
        print("")
        print("📝 提取结构化信息...")

        extracted_data = []
        filtered_count = 0

        for i, result in enumerate(results, 1):
            print(f"   处理 {i}/{len(results)}...", end='\r')
            extracted = self.extractor.extract(result, search_query=search_query)

            if not extracted.get('is_valid_date', True):
                filtered_count += 1
                logger.info(f"⚠️  跳过早于 2026 年的数据: {extracted.get('title', '未知')[:50]} (日期: {extracted.get('publish_date', '未知')})")
                continue

            company_name = extracted.get('company_name', '')
            if company_name:
                industry = classify_company(company_name)
                extracted['industry'] = industry

            extracted_data.append(extracted)

        print("")
        print(f"✅ 提取了 {len(extracted_data)} 条记录")

        if filtered_count > 0:
            print(f"   📅 过滤了 {filtered_count} 条早于 2026 年的数据")

        industry_stats = {}
        for item in extracted_data:
            ind = item.get('industry', '未分类')
            industry_stats[ind] = industry_stats.get(ind, 0) + 1

        if industry_stats:
            distribution = ', '.join([f'{k}:{v}' for k, v in sorted(industry_stats.items())])
            print(f"   行业分布: {distribution}")

        return extracted_data

    async def check_duplicates(self, tenders: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        检查并去除重复数据

        Args:
            tenders: 招标信息列表

        Returns:
            去重后的列表
        """
        print("")
        print("🔍 检查重复数据...")

        async with async_session_maker() as session:
            stmt = select(TenderTable.source_url)
            result = await session.execute(stmt)
            existing_urls = set(row[0] for row in result.fetchall())

            print(f"   数据库中已有 {len(existing_urls)} 条记录")

            unique_tenders = []
            for tender in tenders:
                source_url = tender.get('source_url')
                if source_url and source_url not in existing_urls:
                    unique_tenders.append(tender)

        duplicates = len(tenders) - len(unique_tenders)
        print(f"✅ 过滤了 {duplicates} 条重复记录")

        return unique_tenders

    async def save_to_database(self, tenders: List[Dict[str, Any]]) -> int:
        """
        保存到数据库

        Args:
            tenders: 招标信息列表

        Returns:
            成功保存的数量
        """
        print("")
        print("💾 保存到数据库...")

        saved_count = 0

        async with async_session_maker() as session:
            for i, tender_data in enumerate(tenders, 1):
                try:
                    publish_date = tender_data.get('publish_date')
                    deadline = tender_data.get('deadline')

                    if isinstance(publish_date, str):
                        try:
                            publish_date = datetime.strptime(publish_date, '%Y-%m-%d')
                        except (ValueError, TypeError):
                            publish_date = None

                    if isinstance(deadline, str):
                        try:
                            deadline = datetime.strptime(deadline, '%Y-%m-%d')
                        except (ValueError, TypeError):
                            deadline = None

                    db_tender = TenderTable(
                        title=tender_data.get('title', ''),
                        company_name=tender_data.get('company_name', ''),
                        description=tender_data.get('description', ''),
                        publish_date=publish_date or datetime.now(),
                        deadline=deadline,
                        contact_info=tender_data.get('contact_info'),
                        source_url=tender_data.get('source_url', ''),
                        source_type=tender_data.get('source_type', 'Tavily搜索'),
                        industry=tender_data.get('industry', '未分类'),
                        is_processed=False,
                        created_at=datetime.now(),
                        updated_at=datetime.now()
                    )

                    session.add(db_tender)
                    saved_count += 1

                    print(f"   保存 {i}/{len(tenders)}...", end='\r')

                except Exception as e:
                    print("")
                    print(f"   ⚠️  保存第 {i} 条记录失败: {e}")

            await session.commit()

        print("")
        print(f"✅ 成功保存 {saved_count} 条招标信息")

        return saved_count

    async def run(self, company_name: str = None, industry: str = None, keywords: str = None, push_dingtalk: bool = False):
        """
        运行完整收集流程

        Args:
            company_name: 公司名称
            industry: 行业
            keywords: 关键词
        """
        print("=" * 60)
        print("Tavily 招标数据收集管道")
        print("=" * 60)
        print("")

        search_query = company_name or industry or keywords or ''

        try:
            results = self.search_tenders(company_name, industry, keywords)

            if not results:
                print("")
                print("⚠️  未找到任何搜索结果")
                return

            valid_results = await self.verify_urls(results)

            if not valid_results:
                print("")
                print("⚠️  没有有效的网址")
                return

            extracted_data = self.extract_info(valid_results, search_query)

            unique_data = await self.check_duplicates(extracted_data)

            if not unique_data:
                print("")
                print("ℹ️  所有数据都已存在，无需保存")
                return

            saved_count = await self.save_to_database(unique_data)

            if push_dingtalk and saved_count > 0:
                publisher = get_publisher()
                if publisher.is_enabled():
                    result = publisher.publish_tenders(unique_data)
                    if result.get('success'):
                        print("✅ 钉钉表格推送成功！")
                    else:
                        print(f"⚠️  钉钉表格推送失败: {result.get('message')}")
                else:
                    print("ℹ️  钉钉表格推送未启用")

                webhook_publisher = get_webhook_publisher()
                if webhook_publisher.webhook_url:
                    webhook_publisher.send_tenders_sync(unique_data)
                else:
                    print("ℹ️  钉钉群推送未启用")

            print("")
            print("=" * 60)
            print("✅ 收集完成！")
            print("=" * 60)
            print(f"原始结果: {len(results)} 条")
            print(f"有效网址: {len(valid_results)} 条")
            print(f"提取数据: {len(extracted_data)} 条")
            print(f"新增数据: {len(unique_data)} 条")
            print("=" * 60)

        except Exception as e:
            print("")
            print(f"❌ 收集过程出错: {e}")
            import traceback
            traceback.print_exc()


async def show_stats():
    """显示数据库统计信息"""
    from sqlalchemy import func, select

    async with async_session_maker() as session:
        stmt_total = select(func.count(TenderTable.id))
        result_total = await session.execute(stmt_total)
        total = result_total.scalar()

        stmt_by_source = select(
            TenderTable.source_type,
            func.count(TenderTable.id)
        ).group_by(TenderTable.source_type)
        result_by_source = await session.execute(stmt_by_source)
        by_source = dict(result_by_source.fetchall())

        stmt_by_company = select(
            TenderTable.company_name,
            func.count(TenderTable.id)
        ).group_by(TenderTable.company_name).order_by(
            func.count(TenderTable.id).desc()
        ).limit(5)
        result_by_company = await session.execute(stmt_by_company)
        by_company = result_by_company.fetchall()

    print("")
    print("=" * 60)
    print("数据库统计")
    print("=" * 60)
    print(f"总记录数: {total}")
    print("")
    print("按数据源统计:")
    for source, count in by_source.items():
        print(f"  {source}: {count} 条")
    print("")
    print("按公司统计 (TOP 5):")
    for company, count in by_company:
        print(f"  {company}: {count} 条")
    print("=" * 60)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='使用 Tavily Search API 收集招标信息',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python scripts/collect_with_tavily.py company 比亚迪
  python scripts/collect_with_tavily.py industry automotive
  python scripts/collect_with_tavily.py keywords "国际物流 招标 2026"
  python scripts/collect_with_tavily.py --stats
        """
    )

    parser.add_argument(
        'mode',
        choices=['company', 'industry', 'keywords'],
        nargs='?',
        help='搜索模式'
    )

    parser.add_argument(
        'query',
        nargs='?',
        help='搜索关键词'
    )

    parser.add_argument(
        '--stats',
        action='store_true',
        help='显示数据库统计信息'
    )

    parser.add_argument(
        '--push-dingtalk',
        action='store_true',
        help='推送到钉钉表格（需要配置钉钉相关环境变量）'
    )

    args = parser.parse_args()

    # 处理 --stats
    if args.stats:
        import asyncio
        asyncio.run(show_stats())
        return

    # 验证必需参数
    if not args.mode or not args.query:
        parser.print_help()
        return

    # 根据模式设置参数
    search_params = {
        'company': args.query,
        'industry': None,
        'keywords': None
    }

    if args.mode == 'industry':
        search_params['industry'] = args.query
        search_params['company'] = None
    elif args.mode == 'keywords':
        search_params['keywords'] = args.query
        search_params['company'] = None

    # 运行收集管道
    import asyncio
    pipeline = TavilyCollectionPipeline()
    asyncio.run(pipeline.run(
        search_params['company'],
        search_params['industry'],
        search_params['keywords'],
        push_dingtalk=args.push_dingtalk
    ))


if __name__ == '__main__':
    main()
