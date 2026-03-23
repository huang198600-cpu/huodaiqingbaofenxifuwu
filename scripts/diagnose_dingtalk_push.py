#!/usr/bin/env python3
"""
诊断钉钉推送问题
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
from src.services.dingtalk import DingTalkClient


def test_dingtalk_connection():
    """测试钉钉连接和API响应"""
    print("=" * 70)
    print("🔍 钉钉API诊断")
    print("=" * 70)

    # 检查配置
    print("\n【配置检查】")
    print("-" * 70)
    print(f"APP_KEY: {os.getenv('DINGTALK_APP_KEY', '')[:10]}...")
    print(f"BASE_ID: {os.getenv('DINGTALK_SPREADSHEET_BASE_ID', '')}")
    print(f"SHEET_ID: {os.getenv('DINGTALK_SHEET_ID_OR_NAME', '')}")
    print(f"OPERATOR_ID: {os.getenv('DINGTALK_OPERATOR_ID', '')}")

    # 初始化客户端
    client = DingTalkClient()

    print(f"\n客户端初始化: {'✅' if client._sdk_client else '❌'}")
    print(f"SDK可用: {'✅' if client._sdk_client else '❌'}")

    # 测试获取token
    print("\n【测试获取Access Token】")
    print("-" * 70)
    try:
        token = client.get_access_token()
        print(f"✅ Token获取成功: {token[:20]}...")
    except Exception as e:
        print(f"❌ Token获取失败: {e}")
        return

    # 测试插入一条记录
    print("\n【测试插入单条记录】")
    print("-" * 70)

    test_row = {
        "客户": "测试公司",
        "所在行业": "汽车制造",
        "描述": "这是一条测试记录",
        "网址链接": "https://test.example.com"
    }

    print(f"测试数据:")
    print(json.dumps(test_row, ensure_ascii=False, indent=2))

    success, message, response = client.insert_records_sync([test_row])

    print(f"\n结果:")
    print(f"  成功: {success}")
    print(f"  消息: {message}")

    if response:
        print(f"\nAPI响应:")
        print("-" * 70)
        # 打印响应对象的所有属性
        if hasattr(response, 'body'):
            print(f"Body: {response.body}")
        if hasattr(response, 'status_code'):
            print(f"Status Code: {response.status_code}")
        if hasattr(response, 'headers'):
            print(f"Headers: {response.headers}")

        # 尝试转换为字典
        try:
            if hasattr(response, 'body'):
                body_dict = json.loads(response.body)
                print(f"\n响应内容（JSON）:")
                print(json.dumps(body_dict, ensure_ascii=False, indent=2))
        except:
            print(f"\n响应对象类型: {type(response)}")
            print(f"响应对象: {response}")

    # 测试获取表格信息
    print("\n【获取表格字段列表】")
    print("-" * 70)
    print(f"BASE_ID: {client.base_id}")
    print(f"SHEET_ID: {client.sheet_id}")
    print("\n提示: 请确认以下信息:")
    print("1. 钉钉表格是否已经创建")
    print("2. BASE_ID是否正确（从表格URL中获取）")
    print("3. SHEET_ID是否正确（工作表ID）")
    print("4. 表格中是否有以下字段: 客户、所在行业、描述、网址链接")


if __name__ == "__main__":
    test_dingtalk_connection()
