#!/usr/bin/env python3
"""
推送一条明显的测试记录，方便在钉钉中找到
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime
from src.services.publisher import DingTalkPublisher
from src.models.tender import TenderInfo, IndustryType, SourceType


def push_test_record():
    """推送一条明显的测试记录"""
    print("=" * 70)
    print("🧪 推送测试记录")
    print("=" * 70)

    # 创建一条明显的测试记录
    now = datetime.now()
    test_tender = TenderInfo(
        title=f"【测试数据】{now.strftime('%Y-%m-%d %H:%M')} - 请在钉钉中搜索这个标题",
        company_name="测试公司-请删除",
        industry=IndustryType.OTHER,
        source_type=SourceType.BIDCENTER,
        source_url="https://test.example.com",
        publish_date=now,
        deadline=None,
        description="这是一条测试记录，如果您看到这条说明推送成功了！",
        contact_info=""
    )

    print(f"\n测试数据:")
    print(f"  标题: {test_tender.title}")
    print(f"  公司: {test_tender.company_name}")
    print(f"  描述: {test_tender.description}")

    # 推送
    print(f"\n开始推送...")
    publisher = DingTalkPublisher()
    result = publisher.publish_tenders_sync([test_tender])

    print(f"\n结果:")
    print(f"  成功: {result['success']}")
    print(f"  消息: {result['message']}")

    if result['success']:
        print(f"\n✅ 推送成功！")
        print(f"\n📋 请在钉钉AI表格中查找:")
        print(f"  1. 搜索: 测试公司-请删除")
        print(f"  2. 搜索: {now.strftime('%Y-%m-%d')}")
        print(f"  3. 查看表格底部的最新数据")
        print(f"\n💡 如果找不到，请检查:")
        print(f"  - 是否打开了正确的表格 (BASE_ID: P7QG4Yx2Jp66oLwzHeNNd5oAW9dEq3XD)")
        print(f"  - 是否在正确的工作表 (SHEET_ID: fY79lPc)")
        print(f"  - 表格字段是否包含: 客户、所在行业、描述")


if __name__ == "__main__":
    push_test_record()
