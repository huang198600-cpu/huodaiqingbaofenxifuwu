#!/usr/bin/env python3
"""
测试 Webhook 接收服务
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
import json
import time


def test_webhook():
    """测试 Webhook 服务"""
    base_url = "http://localhost:8080"

    print("=" * 60)
    print("Webhook 服务测试")
    print("=" * 60)

    # 1. 检查服务状态
    print("\n1. 检查服务状态...")
    try:
        response = requests.get(f"{base_url}/", timeout=5)
        print(f"✅ 服务运行中")
        print(f"   {response.json()}")
    except requests.exceptions.ConnectionError:
        print("❌ 服务未运行")
        print("\n请先启动 Webhook 服务:")
        print("  python src/services/webhook_receiver.py --port 8080")
        return False

    # 2. 发送测试数据
    print("\n2. 发送测试数据...")
    test_data = {
        "title": "测试招标 - Webhook",
        "company_name": "比亚迪股份有限公司",
        "industry": "automotive",
        "publish_date": "2026-02-04",
        "description": "这是通过 Webhook 发送的测试数据"
    }

    try:
        response = requests.post(
            f"{base_url}/webhook/test",
            json=test_data,
            timeout=5
        )
        print(f"✅ 测试数据已发送")
        print(f"   {response.json()}")
    except Exception as e:
        print(f"❌ 发送失败: {e}")
        return False

    # 3. 查看接收的数据
    print("\n3. 查看接收的数据...")
    try:
        response = requests.get(f"{base_url}/webhook/received", timeout=5)
        data = response.json()
        print(f"✅ 已接收 {data['count']} 条数据")
        for i, item in enumerate(data['data'], 1):
            print(f"\n   数据 {i}:")
            print(f"   {json.dumps(item, indent=6, ensure_ascii=False)}")
    except Exception as e:
        print(f"❌ 获取失败: {e}")
        return False

    print("\n" + "=" * 60)
    print("✅ Webhook 服务测试完成！")
    print("=" * 60)
    return True


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="测试 Webhook 服务")
    parser.add_argument("--url", default="http://localhost:8080", help="Webhook 服务 URL")
    args = parser.parse_args()

    # 更新 base_url
    import sys
    if args.url != "http://localhost:8080":
        # 这里需要修改代码来使用自定义 URL
        pass

    test_webhook()
