#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
收集制造业出口企业海运集装箱招标信息

专门针对货代公司业务：
- FOB/CIF/D条款
- 海运集装箱出口
- 国际物流服务

使用方法：
    python scripts/collect_export_tenders.py company 比亚迪
    python scripts/collect_export_tenders.py batch --batch-mode
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
load_dotenv()

import asyncio
from datetime import datetime
from typing import Dict, Any, List

from src.services.tavily_client import search_tenders
from src.services.url_verifier import get_verifier
from src.services.tender_extractor import get_extractor
from src.services.company_classifier import classify_company
from src.services.dingtalk_webhook import get_webhook_publisher
from src.models.database import async_session_maker, TenderTable
from sqlalchemy import select


# 重点关注的出口制造企业
EXPORT_MANUFACTURING_COMPANIES = [
    # 汽车制造（出口量大）
    '比亚迪', '上汽集团', '吉利汽车', '长城汽车', '奇瑞汽车',
    '长安汽车', '东风汽车', '一汽集团', '广汽集团', '北汽集团',

    # 电子制造（出口量大）
    '华为', '小米', 'OPPO', 'VIVO', '联想', 'TCL', '海信', '创维',
    '格力', '美的', '海尔集团', '科龙', '格兰仕',

    # 机械装备
    '三一重工', '中联重科', '徐工集团', '柳工', '山河智能',
    '沈阳机床', '大连机床', '济南二机床',

    # 化工/建材
    '万华化学', '恒力石化', '荣盛石化', '桐昆集团',
    '海螺水泥', '华新水泥', '中国建材',

    # 家居/日用
    '顾家家居', '敏华控股', '慕思', '喜临门',
    '老板电器', '方太', '九阳股份', '苏泊尔',

    # 纺织/鞋服
    '申洲国际', '安踏体育', '李宁', '特步国际',
    '海澜之家', '雅戈尔', '七匹狼', '森马',
]

# 国际贸易术语
INCOTERMS = ['FOB', 'CIF', 'CFR', 'DAP', 'DDP', 'DAP', 'EXW', 'FCA']


class ExportTenderCollector:
    """出口企业海运招标信息收集器"""

    def __init__(self):
        """初始化收集器"""
        self.verifier = get_verifier()
        self.extractor = get_extractor()
        self.webhook_publisher = get_webhook_publisher()

    def search_export_tenders(self, company_name: str = None) -> List[Dict[str, Any]]:
        """
        搜索出口企业海运招标信息

        Args:
            company_name: 公司名称

        Returns:
            搜索结果列表
        """
        print("🔍 搜索海运集装箱出口招标信息...")
        print("   公司: {}".format(company_name))

        # 构建针对海运出口的搜索查询（简化版）
        query_parts = []

        if company_name:
            # 简化的搜索查询
            query_parts.extend([
                u'{} 国际物流 招标 海运'.format(company_name),
                u'{} 出口 物流 外包'.format(company_name),
                u'{} 海运 运输 招标'.format(company_name),
                u'{} 集装箱 出口'.format(company_name),
            ])

        # 合并查询（限制数量）
        query = u" OR ".join(query_parts[:3])  # 最多3个查询

        try:
            results = search_tenders(keywords=query)
            print("✅ 找到 {} 条相关结果".format(len(results)))
            return results.get("results", []) if isinstance(results, dict) else results
        except Exception as e:
            print("❌ 搜索失败: {}".format(e))
            return []

    async def verify_urls(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """验证网址可访问性"""
        print("")
        print("🔗 验证网址可访问性...")

        valid_results = await self.verifier.filter_valid_urls_async(results)

        print("✅ {}/{} 个网址有效".format(len(valid_results), len(results)))

        return valid_results

    def extract_info(self, results: List[Dict[str, Any]], search_query: str = '') -> List[Dict[str, Any]]:
        """提取结构化信息"""
        print("")
        print("📝 提取招标信息...")

        extracted_data = []
        for i, result in enumerate(results, 1):
            print("   处理 {}/{}...".format(i, len(results)), end='\r')
            extracted = self.extractor.extract(result, search_query=search_query)

            # 自动分类行业
            company_name = extracted.get('company_name', '')
            if company_name:
                industry = classify_company(company_name)
                extracted['industry'] = industry

            # 标记为出口业务
            extracted['business_type'] = '海运集装箱出口'

            extracted_data.append(extracted)

        print("")
        print("✅ 提取了 {} 条记录".format(len(extracted_data)))

        # 显示行业分类统计
        industry_stats = {}
        for item in extracted_data:
            ind = item.get('industry', '未分类')
            industry_stats[ind] = industry_stats.get(ind, 0) + 1

        if industry_stats:
            print("   行业分布: {}".format(', '.join(['{}:{}'.format(k, v) for k, v in sorted(industry_stats.items())])))

        return extracted_data

    def filter_by_date(self, tenders: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        过滤掉2026年之前的数据

        Args:
            tenders: 招标信息列表

        Returns:
            过滤后的列表
        """
        print("")
        print("📅 过滤2026年及以后的数据...")

        filtered_tenders = []
        filtered_count = 0

        for tender in tenders:
            is_valid = tender.get('is_valid_date', True)

            if is_valid:
                filtered_tenders.append(tender)
            else:
                filtered_count += 1
                publish_date = tender.get('publish_date', '未知')
                print("   ⚠️  过滤掉：{} (日期: {})".format(
                    tender.get('title', '未知标题')[:50],
                    publish_date
                ))

        if filtered_count > 0:
            print("   ✅ 过滤了 {} 条2026年之前的数据".format(filtered_count))
        else:
            print("   ✅ 所有数据都是2026年及以后的")

        print("   保留：{} 条数据".format(len(filtered_tenders)))

        return filtered_tenders

    async def check_duplicates(self, tenders: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """检查并去除重复数据"""
        print("")
        print("🔍 检查重复数据...")

        async with async_session_maker() as session:
            # 获取所有已存在的 URL
            stmt = select(TenderTable.source_url)
            result = await session.execute(stmt)
            existing_urls = set(row[0] for row in result.fetchall())

            print("   数据库中已有 {} 条记录".format(len(existing_urls)))

            # 过滤重复
            unique_tenders = []
            for tender in tenders:
                source_url = tender.get('source_url')
                if source_url and source_url not in existing_urls:
                    unique_tenders.append(tender)

        duplicates = len(tenders) - len(unique_tenders)
        print("✅ 过滤了 {} 条重复记录".format(duplicates))

        return unique_tenders

    async def save_to_database(self, tenders: List[Dict[str, Any]]) -> int:
        """保存到数据库"""
        print("")
        print("💾 保存到数据库...")

        saved_count = 0

        async with async_session_maker() as session:
            for i, tender_data in enumerate(tenders, 1):
                try:
                    # 处理日期字段
                    publish_date = tender_data.get('publish_date')
                    deadline = tender_data.get('deadline')

                    # 转换字符串日期为 datetime 对象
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

                    # 创建数据库记录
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

                    print("   保存 {}/{}...".format(i, len(tenders)), end='\r')

                except Exception as e:
                    print("")
                    print("   ⚠️  保存第 {} 条记录失败: {}".format(i, e))

            # 提交所有更改
            await session.commit()

        print("")
        print("✅ 成功保存 {} 条招标信息".format(saved_count))

        return saved_count

    async def run(self, company_name: str = None, push_dingtalk: bool = True):
        """
        运行完整收集流程

        Args:
            company_name: 公司名称
            push_dingtalk: 是否推送到钉钉群
        """
        print("=" * 60)
        print("海运集装箱出口招标信息收集")
        print("=" * 60)
        print("")
        print("🎯 业务类型：货代直客（制造业出口企业）")
        print("📦 贸易术语：FOB、CIF、D条款")
        print("🚢 运输方式：海运集装箱")
        print("=" * 60)
        print("")

        try:
            # 步骤 1：搜索
            results = self.search_export_tenders(company_name)

            if not results:
                print("")
                print("⚠️  未找到任何搜索结果")
                return

            # 步骤 2：验证 URL
            valid_results = await self.verify_urls(results)

            if not valid_results:
                print("")
                print("⚠️  没有有效的网址")
                return

            # 步骤 3：提取信息
            extracted_data = self.extract_info(valid_results, company_name)

            # 步骤 3.5：过滤2026年及以后的数据
            extracted_data = self.filter_by_date(extracted_data)

            if not extracted_data:
                print("")
                print("⚠️  没有符合2026年要求的数据")
                return

            # 步骤 4：去重
            unique_data = await self.check_duplicates(extracted_data)

            if not unique_data:
                print("")
                print("ℹ️  所有数据都已存在，无需保存")
                return

            # 步骤 5：保存
            saved_count = await self.save_to_database(unique_data)

            # 步骤 6：推送到钉钉群
            if push_dingtalk and saved_count > 0:
                print("")
                self.webhook_publisher.send_tenders_sync(unique_data)

            print("")
            print("=" * 60)
            print("✅ 收集完成！")
            print("=" * 60)
            print("公司: {}".format(company_name))
            print("原始结果: {} 条".format(len(results)))
            print("有效网址: {} 条".format(len(valid_results)))
            print("提取数据: {} 条".format(len(extracted_data)))
            print("新增数据: {} 条".format(len(unique_data)))
            print("=" * 60)

        except Exception as e:
            print("")
            print("❌ 收集过程出错: {}".format(e))
            import traceback
            traceback.print_exc()

    async def run_batch(self, companies: List[str] = None, push_dingtalk: bool = True):
        """
        批量收集多个公司

        Args:
            companies: 公司列表，默认使用EXPORT_MANUFACTURING_COMPANIES
            push_dingtalk: 是否推送到钉钉群
        """
        if companies is None:
            companies = EXPORT_MANUFACTURING_COMPANIES

        print("=" * 60)
        print("批量收集制造业出口企业海运招标")
        print("=" * 60)
        print("开始时间: {}".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        print("公司数量: {}".format(len(companies)))
        print("=" * 60)
        print("")

        total_collected = 0
        total_new = 0

        for i, company in enumerate(companies, 1):
            print("")
            print("[{}/{}] {}".format(i, len(companies), company))
            print("")

            try:
                results = self.search_export_tenders(company)

                if results:
                    valid_results = await self.verify_urls(results)
                    extracted_data = self.extract_info(valid_results, company)
                    # 过滤2026年及以后的数据
                    extracted_data = self.filter_by_date(extracted_data)

                    if not extracted_data:
                        print("ℹ️  {} - 无2026年符合要求的数据".format(company))
                        total_collected += 1
                        continue

                    unique_data = await self.check_duplicates(extracted_data)

                    if unique_data:
                        saved_count = await self.save_to_database(unique_data)

                        # 推送到钉钉群
                        if push_dingtalk and saved_count > 0:
                            self.webhook_publisher.send_tenders_sync(unique_data)

                        total_new += saved_count
                        total_collected += 1
                        print("✅ {} - 收集到 {} 条新数据".format(company, saved_count))
                    else:
                        print("ℹ️  {} - 无新数据".format(company))
                        total_collected += 1
                else:
                    print("⚠️  {} - 未找到搜索结果".format(company))

            except Exception as e:
                print("❌ {} - 收集失败: {}".format(company, e))

            # 避免请求过快
            if i < len(companies):
                import asyncio
                await asyncio.sleep(2)

        # 显示统计
        print("")
        print("=" * 60)
        print("批量收集完成")
        print("=" * 60)
        print("结束时间: {}".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        print("-" * 60)
        print("处理公司数: {}".format(len(companies)))
        print("成功收集: {}".format(total_collected))
        print("总新增数据: {} 条".format(total_new))
        print("=" * 60)


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(
        description='收集制造业出口企业海运集装箱招标信息',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  # 收集单个公司
  python scripts/collect_export_tenders.py company 比亚迪

  # 批量收集所有出口制造企业
  python scripts/collect_export_tenders.py batch --batch-mode

  # 批量收集指定公司
  python scripts/collect_export_tenders.py batch --batch-mode --companies "比亚迪,华为,格力"
        """
    )

    parser.add_argument(
        'mode',
        choices=['company', 'batch'],
        nargs='?',
        default='company',
        help='收集模式: company(单公司) 或 batch(批量)'
    )

    parser.add_argument(
        'query',
        nargs='?',
        help='公司名称（company模式）'
    )

    parser.add_argument(
        '--batch-mode',
        action='store_true',
        help='批量收集模式'
    )

    parser.add_argument(
        '--companies',
        type=str,
        help='公司列表（逗号分隔）'
    )

    parser.add_argument(
        '--no-push',
        action='store_true',
        help='不推送到钉钉群'
    )

    args = parser.parse_args()

    # 运行收集
    collector = ExportTenderCollector()

    if args.mode == 'batch' or args.batch_mode:
        companies = EXPORT_MANUFACTURING_COMPANIES
        if args.companies:
            companies = [c.strip() for c in args.companies.split(',')]
        asyncio.run(collector.run_batch(companies, push_dingtalk=not args.no_push))
    else:
        company_name = args.query or '比亚迪'
        asyncio.run(collector.run(company_name, push_dingtalk=not args.no_push))


if __name__ == '__main__':
    main()
