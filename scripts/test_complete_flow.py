#!/usr/bin/env python3
"""
完整的钉钉 API 测试脚本
1. 获取 access_token
2. 获取用户 unionid
3. 测试插入记录
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import get_settings
from src.services.dingtalk import DingTalkClient, get_first_user_unionid
from src.services.publisher import DingTalkPublisher
from src.models.tender import TenderInfo, SourceType, IndustryType
from datetime import datetime


def test_get_unionid():
    """测试获取用户 unionid"""
    print("=" * 60)
    print("步骤 1: 获取用户 unionid")
    print("=" * 60)

    client = DingTalkClient()
    token = client.get_access_token()
    print(f"✅ 获取 Token: {token[:20]}...")

    unionid = get_first_user_unionid(token)
    if unionid:
        print(f"✅ 获取到用户 unionid: {unionid}")
        print(f"\n请将以下配置添加到 .env 文件:")
        print(f"DINGTALK_OPERATOR_ID={unionid}")
        return unionid
    else:
        print("❌ 获取用户 unionid 失败")
        return None


def test_insert_record():
    """测试插入记录"""
    print("\n" + "=" * 60)
    print("步骤 2: 测试插入记录")
    print("=" * 60)

    settings = get_settings()

    # 检查配置
    if not settings.dingtalk_operator_id:
        print("❌ 未配置 DINGTALK_OPERATOR_ID")
        print("请先运行 test_get_unionid() 获取 unionid")
        return False

    print(f"Base ID: {settings.dingtalk_spreadsheet_base_id}")
    print(f"Sheet ID: {settings.dingtalk_sheet_id_or_name}")
    print(f"Operator ID: {settings.dingtalk_operator_id}")

    # 创建测试数据
    test_tender = TenderInfo(
        title="测试招标 - 完整流程验证",
        company_name="比亚迪股份有限公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.MANUAL,
        source_url="https://test.example.com/tender/001",
        publish_date=datetime.now(),
        deadline=datetime(2024, 12, 31),
        description="这是一个完整的测试流程验证",
        contact_info="测试联系人 13800138000"
    )

    # 使用 Publisher 推送
    publisher = DingTalkPublisher()
    result = publisher.publish_tenders_sync([test_tender])

    if result["success"]:
        print(f"\n✅✅✅ 成功插入记录！ ✅✅✅")
        print(f"响应: {result.get('response')}")
        return True
    else:
        print(f"\n❌ 插入失败: {result['message']}")
        return False


def test_batch_insert():
    """测试批量插入"""
    print("\n" + "=" * 60)
    print("步骤 3: 测试批量插入")
    print("=" * 60)

    settings = get_settings()

    if not settings.dingtalk_operator_id:
        print("❌ 未配置 DINGTALK_OPERATOR_ID")
        return False

    # 创建多条测试数据
    test_tenders = [
        TenderInfo(
            title=f"测试招标 {i+1} - 批量验证",
            company_name="测试公司",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.MANUAL,
            source_url=f"https://test.example.com/tender/{i:03d}",
            publish_date=datetime.now(),
            description=f"批量测试记录 {i+1}"
        )
        for i in range(3)
    ]

    publisher = DingTalkPublisher()
    result = publisher.publish_tenders_sync(test_tenders)

    if result["success"]:
        print(f"\n✅ 成功批量插入 {result['count']} 条记录！")
        return True
    else:
        print(f"\n❌ 批量插入失败: {result['message']}")
        return False


def main():
    """主测试流程"""
    print("╔════════════════════════════════════════════════════════════╗")
    print("║       钉钉 AI 表格 API 完整测试流程                        ║")
    print("╚════════════════════════════════════════════════════════════╝")

    import argparse
    parser = argparse.ArgumentParser(description="钉钉 API 测试")
    parser.add_argument("--get-unionid", action="store_true", help="获取用户 unionid")
    parser.add_argument("--test-insert", action="store_true", help="测试插入记录")
    parser.add_argument("--test-batch", action="store_true", help="测试批量插入")
    parser.add_argument("--all", action="store_true", help="运行所有测试")
    args = parser.parse_args()

    if args.get_unionid or args.all:
        test_get_unionid()

    if args.test_insert or args.all:
        test_insert_record()

    if args.test_batch or args.all:
        test_batch_insert()

    if not any([args.get_unionid, args.test_insert, args.test_batch, args.all]):
        print("\n使用方法:")
        print("  python scripts/test_complete_flow.py --get-unionid   # 获取用户 unionid")
        print("  python scripts/test_complete_flow.py --test-insert   # 测试插入单条记录")
        print("  python scripts/test_complete_flow.py --test-batch    # 测试批量插入")
        print("  python scripts/test_complete_flow.py --all           # 运行所有测试")


if __name__ == "__main__":
    main()
