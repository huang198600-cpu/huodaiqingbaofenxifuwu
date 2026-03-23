#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时收集招标信息脚本
支持批量收集多个公司的招标信息，并推送到钉钉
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
from typing import List

from scripts.collect_with_tavily import TavilyCollectionPipeline


# 要收集的公司列表
TARGET_COMPANIES = [
    '比亚迪',
    '华为',
    '长安汽车',
    '东风汽车',
    '一汽集团',
    '顺丰',
    '中远海运',
    '京东物流',
    '茅台集团',
    '万科集团',
]


async def collect_company(pipeline: TavilyCollectionPipeline, company: str, push_dingtalk: bool = False) -> dict:
    """
    收集单个公司的招标信息

    Args:
        pipeline: 收集管道实例
        company: 公司名称
        push_dingtalk: 是否推送到钉钉

    Returns:
        收集结果字典
    """
    print("━" * 60)
    print("收集公司: {}".format(company))
    print("时间: {}".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    print("━" * 60)

    try:
        # 直接运行收集管道
        await pipeline.run(company_name=company, push_dingtalk=push_dingtalk)

        # 返回成功（管道会自动打印结果）
        return {
            'company': company,
            'success': True,
            'new_count': 0,  # 无法从输出中精确获取
            'message': '完成'
        }

    except Exception as e:
        print("❌ 收集失败: {}".format(e))
        return {
            'company': company,
            'success': False,
            'new_count': 0,
            'message': str(e)
        }


async def run_scheduled_collect(companies: List[str] = None, push_dingtalk: bool = False):
    """
    运行定时收集任务

    Args:
        companies: 要收集的公司列表
        push_dingtalk: 是否推送到钉钉
    """
    if companies is None:
        companies = TARGET_COMPANIES

    print("=" * 60)
    print("定时收集招标信息")
    print("=" * 60)
    print("开始时间: {}".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    print("收集公司数: {}".format(len(companies)))
    if push_dingtalk:
        print("钉钉推送: 已启用")
    print("=" * 60)
    print("")

    pipeline = TavilyCollectionPipeline()
    results = []
    total_new = 0
    success_count = 0
    failed_count = 0

    for i, company in enumerate(companies, 1):
        print("")
        print("[{}/{}] {}".format(i, len(companies), company))
        print("")

        result = await collect_company(pipeline, company, push_dingtalk)
        results.append(result)

        if result['success']:
            success_count += 1
            total_new += result['new_count']
            if result['new_count'] > 0:
                print("✅ {} - 收集到 {} 条新数据".format(company, result['new_count']))
            else:
                print("ℹ️  {} - 无新数据".format(company))
        else:
            failed_count += 1
            print("❌ {} - 收集失败: {}".format(company, result['message']))

        # 避免请求过快，暂停2秒
        if i < len(companies):
            import asyncio
            await asyncio.sleep(2)

    # 显示统计
    print("")
    print("=" * 60)
    print("收集完成统计")
    print("=" * 60)
    print("结束时间: {}".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    print("-" * 60)
    print("处理公司数: {}".format(len(companies)))
    print("成功: {}".format(success_count))
    print("失败: {}".format(failed_count))
    print("总新增数据: {} 条".format(total_new))
    print("=" * 60)
    print("")

    # 显示数据库统计
    from scripts.collect_with_tavily import show_stats
    await show_stats()


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(
        description='定时收集招标信息',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python scripts/scheduled_collect.py
  python scripts/scheduled_collect.py --companies "比亚迪,华为,顺丰"
  python scripts/scheduled_collect.py --push-dingtalk
        """
    )

    parser.add_argument(
        '--companies',
        type=str,
        help='要收集的公司列表（逗号分隔）'
    )

    parser.add_argument(
        '--push-dingtalk',
        action='store_true',
        help='推送到钉钉表格'
    )

    args = parser.parse_args()

    # 获取公司列表
    companies = TARGET_COMPANIES
    if args.companies:
        companies = [c.strip() for c in args.companies.split(',')]

    # 运行收集
    asyncio.run(run_scheduled_collect(companies, args.push_dingtalk))


if __name__ == '__main__':
    main()
