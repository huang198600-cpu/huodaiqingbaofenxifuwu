#!/usr/bin/env python3
"""
测试过滤器：验证船司和集装箱业务是否被正确过滤
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime
from src.models.tender import TenderInfo, IndustryType, SourceType
from src.processors.filters import TenderFilter


def test_filter():
    """测试过滤器"""
    print("=" * 70)
    print("🧪 测试招标信息过滤器")
    print("=" * 70)

    # 创建测试数据
    test_tenders = [
        # ❌ 应该被过滤的（船司、集装箱业务）
        TenderInfo(
            title="中国远洋海运 - 招标项目",
            company_name="中国远洋海运集团有限公司",
            industry=IndustryType.OTHER,
            source_type=SourceType.BIDCENTER,
            source_url="https://example.com/1",
            publish_date=datetime.now(),
        ),
        TenderInfo(
            title="中海集装箱运输服务招标",
            company_name="中海集装箱运输股份有限公司",
            industry=IndustryType.LOGISTICS,
            source_type=SourceType.BIDCENTER,
            source_url="https://example.com/2",
            publish_date=datetime.now(),
        ),
        TenderInfo(
            title="集装箱租赁服务采购",
            company_name="中集集团集装箱服务有限公司",
            industry=IndustryType.OTHER,
            source_type=SourceType.BIDCENTER,
            source_url="https://example.com/3",
            publish_date=datetime.now(),
        ),
        TenderInfo(
            title="马士基航运招标项目",
            company_name="马士基（中国）航运有限公司",
            industry=IndustryType.LOGISTICS,
            source_type=SourceType.BIDCENTER,
            source_url="https://example.com/4",
            publish_date=datetime.now(),
        ),

        # ✅ 应该被保留的（直客）
        TenderInfo(
            title="比亚迪国际物流服务采购招标",
            company_name="比亚迪股份有限公司",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.OFFICIAL,
            source_url="https://example.com/5",
            publish_date=datetime.now(),
        ),
        TenderInfo(
            title="华为出口运输服务招标",
            company_name="华为技术有限公司",
            industry=IndustryType.IT,
            source_type=SourceType.OFFICIAL,
            source_url="https://example.com/6",
            publish_date=datetime.now(),
        ),
        TenderInfo(
            title="格力电器2024年出口物流招标",
            company_name="珠海格力电器股份有限公司",
            industry=IndustryType.OTHER,
            source_type=SourceType.OFFICIAL,
            source_url="https://example.com/7",
            publish_date=datetime.now(),
        ),
    ]

    print(f"\n测试数据: {len(test_tenders)} 条")
    print("-" * 70)

    # 执行过滤
    filter_obj = TenderFilter(days_threshold=5)
    filtered = filter_obj.filter_tenders(test_tenders)

    print(f"\n过滤结果:")
    print("-" * 70)
    print(f"原始数据: {len(test_tenders)} 条")
    print(f"保留数据: {len(filtered)} 条")
    print(f"过滤数据: {len(test_tenders) - len(filtered)} 条")

    # 显示保留的数据
    print(f"\n✅ 保留的数据（直客）:")
    for tender in filtered:
        print(f"  - {tender.company_name}: {tender.title[:50]}...")

    # 显示被过滤的数据
    filtered_out = [t for t in test_tenders if t not in filtered]
    print(f"\n❌ 被过滤的数据（同行）:")
    for tender in filtered_out:
        print(f"  - {tender.company_name}: {tender.title[:50]}...")

    # 验证结果
    print(f"\n" + "=" * 70)
    print("验证结果:")
    print("-" * 70)

    success = True

    # 检查应该被过滤的船司/集装箱公司
    expected_filtered = ["中国远洋海运", "中海集装箱", "中集集团", "马士基"]
    actual_filtered = [t.company_name for t in filtered_out]

    for company in expected_filtered:
        found = any(company in name for name in actual_filtered)
        if found:
            print(f"✅ {company} - 正确过滤")
        else:
            print(f"❌ {company} - 应该过滤但未过滤")
            success = False

    # 检查应该被保留的直客公司
    expected_kept = ["比亚迪", "华为", "格力"]
    actual_kept = [t.company_name for t in filtered]

    for company in expected_kept:
        found = any(company in name for name in actual_kept)
        if found:
            print(f"✅ {company} - 正确保留")
        else:
            print(f"❌ {company} - 应该保留但未保留")
            success = False

    if success:
        print("\n✅ 所有测试通过！")
    else:
        print("\n❌ 部分测试失败，请检查")

    return success


if __name__ == "__main__":
    test_filter()
