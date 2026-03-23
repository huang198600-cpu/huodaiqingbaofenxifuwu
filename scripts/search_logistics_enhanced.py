#!/usr/bin/env python3
"""
增强版物流招标搜索

使用增强版采集器，专门搜索物流、海运、货运相关的招标信息
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime

from src.collectors.enhanced_bid_collector import EnhancedBidCollector, collect_logistics_tenders


async def search_enhanced():
    """增强版搜索"""
    print("=" * 70)
    print("🚢 增强版物流招标搜索")
    print("=" * 70)
    print("专为货代公司设计，搜索有物流需求的甲方企业")
    print(f"搜索时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    # 配置
    max_pages = 3  # 每个平台最多采集3页

    print(f"\n配置:")
    print(f"  支持平台: 千里马招标网、采招网")
    print(f"  每平台页数: {max_pages}")
    print(f"  关键词: 物流、货运、海运、集装箱、报关等")

    print("\n【第1步】采集招标信息...")
    print("-" * 70)

    try:
        collector = EnhancedBidCollector(max_pages=max_pages)
        tenders = await collector.collect()

        if not tenders:
            print("\n⚠️ 未采集到任何招标信息")
            return

        print(f"\n✅ 采集完成！")
        print(f"   总计: {len(tenders)} 条物流相关招标信息")

        # 按来源分组
        from collections import defaultdict
        source_stats = defaultdict(list)
        for tender in tenders:
            source_stats[tender.source_type.value].append(tender)

        print(f"\n📊 来源分布:")
        for source, source_tenders in source_stats.items():
            print(f"   {source}: {len(source_tenders)} 条")

        # 显示结果
        print("\n" + "=" * 70)
        print("【搜索结果】")
        print("=" * 70)

        # 按相关性排序（包含更多物流关键词的排前面）
        from src.processors.logistics_filter import LogisticsKeywordFilter

        results_with_scores = []
        for tender in tenders:
            # 计算匹配的关键词数量
            matches, keywords = LogisticsKeywordFilter.matches_logistics(tender)
            keyword_count = len(keywords.split(', ')) if matches else 0

            results_with_scores.append({
                'tender': tender,
                'keyword_count': keyword_count,
                'keywords': keywords if matches else ''
            })

        # 按关键词数量排序
        results_with_scores.sort(key=lambda x: x['keyword_count'], reverse=True)

        # 分组显示
        high_match = [r for r in results_with_scores if r['keyword_count'] >= 3]
        medium_match = [r for r in results_with_scores if 1 <= r['keyword_count'] < 3]

        if high_match:
            print(f"\n🔥 高度匹配 ({len(high_match)} 条):")
            print("-" * 70)
            for i, result in enumerate(high_match[:15], 1):
                tender = result['tender']
                print(f"\n{i}. {tender.title}")
                print(f"   关键词: {result['keywords']}")
                print(f"   公司: {tender.company_name}")
                print(f"   行业: {tender.industry.value}")
                print(f"   时间: {tender.publish_date}")
                print(f"   链接: {tender.source_url}")

            if len(high_match) > 15:
                print(f"\n   ... 还有 {len(high_match) - 15} 条")

        if medium_match:
            print(f"\n⚡ 中度匹配 ({len(medium_match)} 条):")
            print("-" * 70)
            for i, result in enumerate(medium_match[:10], 1):
                tender = result['tender']
                print(f"\n{i}. {tender.title}")
                print(f"   关键词: {result['keywords']}")
                print(f"   链接: {tender.source_url[:80]}...")

            if len(medium_match) > 10:
                print(f"\n   ... 还有 {len(medium_match) - 10} 条")

        # 关键词统计
        print("\n" + "=" * 70)
        print("【关键词统计】")
        print("=" * 70)

        keyword_stats = {}
        for result in results_with_scores:
            for kw in result['keywords'].split(', '):
                if kw:
                    keyword_stats[kw] = keyword_stats.get(kw, 0) + 1

        if keyword_stats:
            for kw, count in sorted(keyword_stats.items(), key=lambda x: x[1], reverse=True)[:15]:
                print(f"  {kw}: {count}次")
        else:
            print("  未统计到关键词")

        print("\n" + "=" * 70)
        print("✅ 搜索完成！")
        print(f"   共找到 {len(tenders)} 条物流相关招标信息")
        print("=" * 70)

    except Exception as e:
        print(f"\n❌ 搜索失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(search_enhanced())
